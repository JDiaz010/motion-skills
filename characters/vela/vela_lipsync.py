"""
Audio-driven lip sync for VELA (no external binaries).

Inputs: the narration audio (WAV/MP3 via ffmpeg) + word timings (whisper/ElevenLabs alignment,
[{t, e, w}...] seconds). Output: Rhubarb-compatible mouth cues (X, A-H) that map 1:1 onto the
rig's `mouth` control.

How it works
  1. phonemes per word from the CMU pronouncing dictionary (letter rules for unknown words)
  2. phonemes are spread across each word's measured duration (vowels longer, plosives shorter)
  3. the audio loudness envelope gates and scales the shapes:
       silence -> closed/rest, quiet vowels are downgraded (D->C->B), only strong stressed
       vowels open fully (D) -> no exaggerated "flapping"
  4. cues lead the audio by ~1 frame, are merged to a 2-frame minimum hold, and repeated
     identical shapes are collapsed (no flicker)
`load_rhubarb_json()` accepts real Rhubarb output too, if that tool is allowed later.
"""
import json, re, subprocess
import numpy as np

try:
    import cmudict
    CMU = cmudict.dict()
except Exception:      # pragma: no cover
    CMU = {}

VOWELS = {"AA", "AE", "AH", "AO", "AW", "AY", "EH", "ER", "EY", "IH", "IY", "OW", "OY", "UH", "UW"}
PH2SHAPE = {
    "P": "A", "B": "A", "M": "A",
    "F": "G", "V": "G",
    "L": "H",
    "W": "F", "UW": "F", "UH": "F", "OW": "F", "OY": "F",
    "AO": "E", "ER": "E", "R": "E",
    "AA": "D", "AY": "D", "AW": "D",
    "AE": "C", "EH": "C", "EY": "C", "AH": "C", "IH": "B", "IY": "B",
}   # everything else (K S T D N G Y Z TH DH NG HH CH JH SH ZH) -> B
OPEN_RANK = {"X": 0, "A": 0, "B": 1, "G": 1, "H": 2, "F": 1, "E": 2, "C": 2, "D": 3}
DOWNGRADE = {"D": "C", "C": "B", "E": "F", "H": "B"}


def letters_to_phones(word):
    """Tiny fallback G2P for words missing from CMU."""
    w = word.lower()
    out = []
    rules = [("th", "TH"), ("sh", "SH"), ("ch", "CH"), ("ph", "F"), ("oo", "UW"), ("ee", "IY"), ("ea", "IY"),
             ("ou", "AW"), ("ow", "OW"), ("ai", "EY"), ("ay", "EY"), ("igh", "AY")]
    i = 0
    single = {"a": "AE", "e": "EH", "i": "IH", "o": "AA", "u": "AH", "y": "IY", "b": "B", "c": "K", "d": "D",
              "f": "F", "g": "G", "h": "HH", "j": "JH", "k": "K", "l": "L", "m": "M", "n": "N", "p": "P", "q": "K",
              "r": "R", "s": "S", "t": "T", "v": "V", "w": "W", "x": "K", "z": "Z"}
    while i < len(w):
        for pat, ph in rules:
            if w.startswith(pat, i):
                out.append(ph + ("1" if ph in VOWELS else ""))
                i += len(pat)
                break
        else:
            if w[i] in single:
                ph = single[w[i]]
                out.append(ph + ("1" if ph in VOWELS else ""))
            i += 1
    return out


def word_phones(word):
    key = re.sub(r"[^a-z']", "", word.lower())
    if key.endswith("'s") and key not in CMU:
        base = CMU.get(key[:-2])
        if base:
            return base[0] + ["Z"]
    if key in CMU:
        return CMU[key][0]
    return letters_to_phones(key)


def envelope(audio_path, rate=100):
    """RMS loudness at `rate` Hz, normalised 0..1 (via ffmpeg -> mono 16k PCM)."""
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", audio_path, "-ac", "1", "-ar", "16000",
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    hop = 16000 // rate
    n = len(x) // hop
    rms = np.sqrt(np.mean(x[: n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
    rms = np.convolve(rms, np.ones(3) / 3, mode="same")
    ref = np.percentile(rms[rms > 1e-4], 95) if np.any(rms > 1e-4) else 1.0
    return np.clip(rms / ref, 0, 1.2), rate


def analyse(audio_path, words, openness=1.0, lead_s=0.035):
    """Return cues [(start_s, end_s, shape)] in Rhubarb vocabulary."""
    env, rate = envelope(audio_path)
    loud = lambda t0, t1: float(np.max(env[int(t0 * rate): max(int(t0 * rate) + 1, int(t1 * rate))])) \
        if int(t0 * rate) < len(env) else 0.0
    cues = []
    for w in words:
        phs = word_phones(w["w"])
        if not phs:
            continue
        wt = []
        for p in phs:
            base = re.sub(r"\d", "", p)
            stress = p[-1] if p[-1].isdigit() else None
            wt.append(1.7 if base in VOWELS else (0.6 if base in "PBTDKG" else 1.0))
        tot = sum(wt)
        t = w["t"]
        dur = max(0.06, w["e"] - w["t"])
        for p, k in zip(phs, wt):
            base = re.sub(r"\d", "", p)
            stress = p[-1] if p[-1].isdigit() else "0"
            d = dur * k / tot
            shape = PH2SHAPE.get(base, "B")
            lv = loud(t, t + d)
            if lv < 0.06:
                shape = "A" if base in ("P", "B", "M") else "X"
            elif base in VOWELS:
                # openness gate: full open only for stressed + loud vowels, scaled by delivery
                if shape == "D" and (stress != "1" or lv < 0.55 / max(0.2, openness)):
                    shape = "C"
                if shape == "C" and lv < 0.3 / max(0.2, openness):
                    shape = "B"
                if openness < 0.75 and shape in DOWNGRADE and stress != "1":
                    shape = DOWNGRADE[shape]
            cues.append([t - lead_s, t + d - lead_s, shape])
            t += d
    # gaps -> rest
    out = []
    for c in cues:
        if out and c[0] - out[-1][1] > 0.12:
            out.append([out[-1][1], c[0], "X"])
        elif out:
            c[0] = out[-1][1]
        out.append(c)
    if out and out[0][0] > 0:
        out.insert(0, [0.0, out[0][0], "X"])
    if out:
        out.append([out[-1][1], out[-1][1] + 0.5, "X"])
    return out


def to_frames(cues, fps, min_hold=2):
    """Quantise to frames, merge short cues into the stronger neighbour, collapse repeats."""
    fr = []
    for a, b, s in cues:
        fa, fb = int(round(a * fps)), int(round(b * fps))
        if fb <= fa:
            fb = fa + 1
        fr.append([max(0, fa), fb, s])
    for i in range(1, len(fr)):          # strictly contiguous after rounding
        fr[i][0] = fr[i - 1][1]
        fr[i][1] = max(fr[i][1], fr[i][0] + 1)
    changed = True
    while changed:
        changed = False
        for i, (a, b, s) in enumerate(fr):
            if b - a < min_hold and len(fr) > 1:
                j = i - 1 if i > 0 and (i == len(fr) - 1 or OPEN_RANK[fr[i - 1][2]] >= OPEN_RANK[fr[i + 1][2]]) else i + 1
                lo, hi = min(i, j), max(i, j)
                keep = fr[j][2]
                fr[lo:hi + 1] = [[fr[lo][0], fr[hi][1], keep]]
                changed = True
                break
    merged = []
    for c in fr:
        if merged and merged[-1][2] == c[2]:
            merged[-1][1] = c[1]
        else:
            merged.append(c)
    return merged


def load_rhubarb_json(path):
    d = json.load(open(path))
    return [[c["start"], c["end"], c["value"]] for c in d["mouthCues"]]


def save_rhubarb_json(cues, path, source="vela_lipsync"):
    json.dump({"metadata": {"source": source}, "mouthCues": [{"start": round(a, 3), "end": round(b, 3), "value": s}
                                                              for a, b, s in cues]}, open(path, "w"), indent=1)


RIG_NAME = {"X": "X_rest", "A": "A_mbp", "B": "B_teeth", "C": "C_open", "D": "D_wide", "E": "E_round",
            "F": "F_pucker", "G": "G_fv", "H": "H_l"}
