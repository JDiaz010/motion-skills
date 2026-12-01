"""
synth — a small, dependency-light (numpy only) toolkit for original episode scores, ambience and sound effects.
Everything is generated from code, so there are no licensing questions. 44.1 kHz float stereo buffers.

    import synth as S
    mix = S.Mix(61.0)
    mix.add(S.celesta(S.note("A4"), 1.2), at=0.5, gain=0.3, pan=-0.2)
    mix.add(S.wind(10.0), at=0.0, gain=0.15)
    S.duck(mix.buf, S.voice_envelope("narration.mp3"), depth_db=8)
    S.write_wav("bed.wav", S.reverb(mix.buf, 2.4, 0.22))
"""
import math, subprocess, wave
import numpy as np

SR = 44100
A4 = 440.0
_NAMES = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "B": 2}


def note(n):
    """'A4', 'F#5', 'Bb3' -> Hz."""
    s = _NAMES[n[0]]
    i = 1
    while i < len(n) and n[i] in "#b":
        s += 1 if n[i] == "#" else -1
        i += 1
    octv = int(n[i:])
    return A4 * 2 ** ((s + 12 * (octv - 4)) / 12)


def t_(dur):
    return np.arange(int(dur * SR)) / SR


def env(n, a=0.01, d=0.1, s=0.7, r=0.3, hold=None):
    """ADSR over n samples (hold = sustain length in s; release fills the rest)."""
    a_n, d_n, r_n = int(a * SR), int(d * SR), int(r * SR)
    h_n = max(0, n - a_n - d_n - r_n) if hold is None else int(hold * SR)
    e = np.concatenate([np.linspace(0, 1, max(a_n, 1)), np.linspace(1, s, max(d_n, 1)), np.full(h_n, s),
                        np.linspace(s, 0, max(r_n, 1))])
    return np.pad(e, (0, max(0, n - len(e))))[:n]


def lowpass(x, cutoff):
    """One-pole low-pass (cheap, smooth)."""
    a = math.exp(-2 * math.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):          # numpy-free loop is fine for short buffers; long ones use fft_lowpass
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y


def fft_filter(x, lo=None, hi=None, soft=0.15):
    """Zero-phase band filter in the frequency domain (soft edges)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = np.ones_like(f)
    if hi:
        g *= 1 / (1 + (f / hi) ** (2 / soft * 0.1 + 2))
    if lo:
        g *= 1 / (1 + (lo / np.maximum(f, 1e-3)) ** (2 / soft * 0.1 + 2))
    return np.fft.irfft(X * g, len(x))


# ------------------------------------------------------------------------- instruments --
def celesta(f, dur=1.6, bright=1.0):
    t = t_(dur)
    x = (np.sin(2 * np.pi * f * t) + 0.35 * bright * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 6)
         + 0.18 * bright * np.sin(2 * np.pi * 4.01 * f * t) * np.exp(-t * 12))
    return x * np.exp(-t * 2.6) * env(len(t), 0.004, 0.05, 1.0, 0.05)


def bell(f, dur=4.0, bright=1.0):
    """Inharmonic church/hand bell (additive partials)."""
    t = t_(dur)
    parts = [(0.5, 1.0, 0.9), (1.0, 0.8, 1.3), (1.19, 0.45, 2.0), (1.56, 0.4, 2.4), (2.0, 0.35 * bright, 3.0),
             (2.51, 0.22 * bright, 4.0), (3.01, 0.15 * bright, 5.5)]
    x = sum(a * np.sin(2 * np.pi * f * m * t + m) * np.exp(-t * k) for m, a, k in parts)
    return x * env(len(t), 0.002, 0.02, 1.0, 0.1) / 2.5


def pluck(f, dur=2.0, damp=0.996, bright=0.6, seed=0):
    """Karplus-Strong plucked string (lyre / oud-like)."""
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    p = max(2, int(SR / f))
    buf = rng.uniform(-1, 1, p)
    buf = buf * bright + np.convolve(buf, [0.5, 0.5], "same") * (1 - bright)
    out = np.empty(n)
    for i in range(n):
        v = buf[i % p]
        out[i] = v
        buf[i % p] = damp * 0.5 * (v + buf[(i + 1) % p])
    return out * env(n, 0.002, 0.05, 1.0, 0.08)


def pad(freqs, dur, attack=1.2, release=1.6, cutoff=1800, detune=0.004, seed=0):
    """Warm, slow pad: detuned saw stacks, low-passed."""
    rng = np.random.default_rng(seed)
    t = t_(dur)
    x = np.zeros_like(t)
    for f in freqs:
        for d in (-detune, 0, detune):
            ph = rng.uniform(0, 1)
            x += 2 * (((f * (1 + d)) * t + ph) % 1) - 1
    x = fft_filter(x / (len(freqs) * 3), hi=cutoff)
    return x * env(len(t), attack, 0.2, 0.9, release)


def drone(f, dur, attack=2.0, release=2.0):
    t = t_(dur)
    x = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * 2 * f * t + 0.3) + 0.25 * np.sin(2 * np.pi * 3 * f * t + 0.7)
    x *= 1 + 0.08 * np.sin(2 * np.pi * 0.17 * t)
    return x * env(len(t), attack, 0.1, 0.9, release) / 1.8


def sleigh_bells(dur, rate=6.0, seed=1, dens=1.0):
    """Jingle bells: tiny metallic grains on a shaking rhythm."""
    rng = np.random.default_rng(seed)
    out = np.zeros(int(dur * SR))
    n = int(dur * rate * dens)
    for k in range(n):
        at = (k / rate + rng.normal(0, 0.012)) / dens
        if at < 0 or at > dur - 0.2:
            continue
        for j in range(rng.integers(2, 5)):
            f = rng.uniform(3500, 7500)
            tt = t_(0.18)
            g = np.sin(2 * np.pi * f * tt + rng.uniform(0, 6)) * np.exp(-tt * rng.uniform(25, 45))
            i0 = int((at + j * 0.004) * SR)
            seg = out[i0:i0 + len(g)]
            seg += g[:len(seg)] * rng.uniform(0.3, 0.6)
    return out


def noise(dur, seed=0):
    return np.random.default_rng(seed).normal(0, 1, int(dur * SR))


def wind(dur, seed=0, low=180, high=900, gust=0.12):
    """Soft winter wind: band-limited noise with slow swells."""
    x = fft_filter(noise(dur, seed), lo=low, hi=high)
    t = t_(dur)
    sw = 0.6 + 0.4 * np.sin(2 * np.pi * gust * t + seed) * np.sin(2 * np.pi * gust * 0.37 * t + 1.3)
    x = x * sw
    return x / (np.abs(x).max() + 1e-9)


def whoosh(dur=1.2, seed=3, up=True):
    t = t_(dur)
    x = noise(dur, seed)
    e = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2
    lo = fft_filter(x, lo=300, hi=1200)
    hi_ = fft_filter(x, lo=1200, hi=6000)
    k = t / dur if up else 1 - t / dur
    y = lo * (1 - k) + hi_ * k
    return y * e / (np.abs(y).max() + 1e-9)


def sparkle(dur=1.5, seed=4, dens=18, lo=2000, hi=5200):
    """Magical shimmer: a scatter of tiny high celesta grains."""
    rng = np.random.default_rng(seed)
    out = np.zeros(int(dur * SR))
    for _ in range(int(dens * dur)):
        at = rng.uniform(0, dur - 0.3)
        g = celesta(rng.uniform(lo, hi), 0.35, 0.4) * rng.uniform(0.15, 0.4)
        i0 = int(at * SR)
        out[i0:i0 + len(g)] += g[:len(out) - i0]
    return out


def coins(n=5, seed=6):
    """Small coin clinks."""
    rng = np.random.default_rng(seed)
    out = np.zeros(int(1.2 * SR))
    for k in range(n):
        at = 0.02 + k * rng.uniform(0.05, 0.12)
        tt = t_(0.25)
        g = sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt * rng.uniform(18, 30)) for f in rng.uniform(2800, 7200, 4))
        i0 = int(at * SR)
        out[i0:i0 + len(g)] += g[:len(out) - i0] * rng.uniform(0.2, 0.45) / (1 + k * 0.3)
    return out


def thump(dur=0.5, f=70):
    t = t_(dur)
    x = np.sin(2 * np.pi * f * t * (1 - 0.3 * t)) * np.exp(-t * 14) + 0.3 * noise(dur, 9) * np.exp(-t * 60)
    return x


def tick(f=2400):
    t = t_(0.08)
    return np.sin(2 * np.pi * f * t) * np.exp(-t * 90)


def crackle(dur, seed=7, rate=14):
    rng = np.random.default_rng(seed)
    out = fft_filter(noise(dur, seed), lo=120, hi=700) * 0.05
    for _ in range(int(dur * rate)):
        i0 = int(rng.uniform(0, dur - 0.05) * SR)
        g = fft_filter(rng.normal(0, 1, 400), lo=1500, hi=7000) * np.exp(-np.arange(400) / 60)
        out[i0:i0 + 400] += g * rng.uniform(0.1, 0.5)
    return out


# ------------------------------------------------------------------------------ mixing --
class Mix:
    def __init__(self, dur):
        self.buf = np.zeros((int(dur * SR), 2))

    def add(self, x, at, gain=1.0, pan=0.0, fade_in=0.0, fade_out=0.0):
        x = np.asarray(x, float) * gain
        n = len(x)
        if fade_in:
            k = int(fade_in * SR); x[:k] *= np.linspace(0, 1, min(k, n))[:min(k, n)]
        if fade_out:
            k = min(int(fade_out * SR), n); x[n - k:] *= np.linspace(1, 0, k)
        i0 = int(at * SR)
        if i0 >= len(self.buf):
            return
        x = x[:len(self.buf) - i0]
        l, r = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
        self.buf[i0:i0 + len(x), 0] += x * l * math.sqrt(2)
        self.buf[i0:i0 + len(x), 1] += x * r * math.sqrt(2)


def reverb(buf, seconds=2.2, wet=0.22, seed=11, predelay=0.02):
    """Stereo FFT convolution with a synthetic exponentially-decaying noise impulse (hall-like)."""
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    t = np.arange(n) / SR
    out = np.zeros_like(buf)
    for c in range(2):
        ir = rng.normal(0, 1, n) * np.exp(-t * 6.9 / seconds)
        ir = fft_filter(ir, hi=6000)
        ir = np.concatenate([np.zeros(int(predelay * SR)), ir])
        ir /= np.sqrt((ir ** 2).sum())
        L = len(buf) + len(ir)
        N = 1 << (L - 1).bit_length()
        y = np.fft.irfft(np.fft.rfft(buf[:, c], N) * np.fft.rfft(ir, N), N)[:len(buf)]
        out[:, c] = buf[:, c] * (1 - wet) + y * wet * 2.2
    return out


def load_audio(path):
    """Decode any audio with ffmpeg -> mono float at SR."""
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(pcm, np.float32).astype(float)


def voice_envelope(path, n, attack=0.06, release=0.45):
    """0..1 'voice active' envelope (smoothed RMS) for sidechain ducking, length n samples."""
    v = load_audio(path)
    hop = 441
    rms = np.sqrt(np.convolve(v ** 2, np.ones(hop * 4) / (hop * 4), "same"))[::hop]
    act = np.clip((20 * np.log10(rms + 1e-6) + 45) / 15, 0, 1)
    out = np.zeros_like(act)
    a, r = math.exp(-hop / (attack * SR)), math.exp(-hop / (release * SR))
    acc = 0.0
    for i, x in enumerate(act):
        acc = x + (acc - x) * (a if x > acc else r)
        out[i] = acc
    e = np.interp(np.arange(n), np.arange(len(out)) * hop, out)
    return e


def duck(buf, envelope, depth_db=8.0):
    g = 10 ** (-depth_db * envelope / 20)
    buf *= g[:, None]
    return buf


def normalize(buf, peak_db=-3.0):
    p = np.abs(buf).max() + 1e-9
    return buf * (10 ** (peak_db / 20) / p)


def write_wav(path, buf):
    b = np.clip(buf, -1, 1)
    pcm = (b * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


# ------------------------------------------------------------------------- recorded samples --
import os as _os, re as _re
SAMPLES = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "assets", "cache", "samples"))
_NOTE_RE = _re.compile(r"(?:^|_)([A-G]#?)(-?\d)(?=_|\.|$)")


def _midi(n, o):
    return 12 * (o + 1) + {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}[n]


def hz_to_midi(f):
    return 69 + 12 * math.log2(f / 440.0)


class Sampler:
    """A pitched or unpitched instrument from recorded samples in assets/cache/samples/<name>/ (CC0 sets
    recorded in assets/manifest.json). `available` is False if the cache is missing: callers fall back to synthesis."""

    def __init__(self, name, prefer=("v1", "vl2", "mf", "medium", "rr1")):
        self.name, self.dir = name, _os.path.join(SAMPLES, name)
        self.available = _os.path.isdir(self.dir) and any(f.endswith(".wav") for f in _os.listdir(self.dir))
        self.notes, self.hits, self._cache = {}, [], {}
        if not self.available:
            return
        for f in sorted(_os.listdir(self.dir)):
            if not f.lower().endswith(".wav"):
                continue
            m = _NOTE_RE.search(f)
            if m:
                k = _midi(m.group(1), int(m.group(2)))
                score = sum(p in f for p in prefer)
                if k not in self.notes or score > self.notes[k][0]:
                    self.notes[k] = (score, f)
            else:
                self.hits.append(f)

    def _load(self, f):
        if f not in self._cache:
            x = load_audio(_os.path.join(self.dir, f))
            thr = np.abs(x).max() * 10 ** (-45 / 20)
            i0 = max(0, int(np.argmax(np.abs(x) > thr)) - int(0.004 * SR))
            x = x[i0:]
            self._cache[f] = x / (np.abs(x).max() + 1e-9)
        return self._cache[f]

    def note(self, f_or_name, dur=None, release=0.5, gain=1.0):
        f = note(f_or_name) if isinstance(f_or_name, str) else f_or_name
        target = hz_to_midi(f)
        k = min(self.notes, key=lambda m: abs(m - target))
        x = self._load(self.notes[k][1])
        ratio = 2 ** ((target - k) / 12)
        y = np.interp(np.arange(0, len(x) - 1, ratio), np.arange(len(x)), x)
        if dur is not None:
            need = int((dur + release) * SR)
            if len(y) < need:                                   # crossfade-loop the steady middle of the note
                a, b = int(len(y) * 0.35), int(len(y) * 0.85)
                xf = min(int(0.25 * SR), (b - a) // 3)
                seg = y[a:b]
                out = y[:b].copy()
                ramp = np.linspace(0, 1, xf)
                while len(out) < need:
                    out[-xf:] = out[-xf:] * (1 - ramp) + seg[:xf] * ramp
                    out = np.concatenate([out, seg[xf:]])
                y = out
            y = y[:need].copy()
            r = int(release * SR)
            y[-r:] *= np.linspace(1, 0, r) ** 2
        return y * gain

    def hit(self, i=0, gain=1.0):
        return self._load(self.hits[i % len(self.hits)]) * gain
