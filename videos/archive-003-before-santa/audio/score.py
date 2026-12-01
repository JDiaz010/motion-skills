"""
Archive 003 — original score, ambience and sound effects (production/audio/synth.py).
v2: the instruments are CC0 recordings (VSCO 2 CE + VCSL, Versilian Studios; assets/manifest.json):
glockenspiel, piano, hand chimes, harp, flute, frame drum, string sections (sustain, tremolo, pizzicato),
horn, mark trees and bell tree. Ambience and effects without a licensed recording yet stay synthesised
(wind, sleigh bells, whooshes, coins, stamp, fire). If assets/cache/samples is missing the score falls back
to the synthesised instruments (v1 in score_synth_v1.py), so the build never breaks.
    python audio/score.py   -> public/bed.wav (stereo, ducked under the narration), audio/cues.txt

Musical idea: an original four-note "archive motif" (A–D–E–F) heard in a mysterious minor colour at the start,
modal and plucked in Myra, carried by a carillon in the Netherlands and by sleigh bells in New York, and resolved
in D major (F♯) for the gift and the finale: the turn from historical mystery to Christmas warmth.
Every cue is placed on narration seconds (src/data/words.json) or on the visual event it supports.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.normpath(os.path.join(EP, "..", "..", "production", "audio")))
import numpy as np  # noqa: E402
import synth as S  # noqa: E402

DUR = 61.0
_I = {k: S.Sampler(k) for k in ("glock", "piano", "chimes", "harp", "flute_sus", "framedrum", "violin_sus", "viola_sus",
                                "cello_sus", "cello_trem", "violin_pizz", "cello_pizz", "horn_sus", "marktrees", "belltree")}
REC = all(i.available for i in _I.values())


def fade_in(x, a):
    n = min(len(x), int(a * S.SR))
    x = x.copy(); x[:n] *= np.linspace(0, 1, n) ** 1.5
    return x


def glock(f, dur=1.8):
    return _I["glock"].note(f, None) * 0.9 if REC else S.celesta(f, dur)


def piano(f, dur=2.5):
    return _I["piano"].note(f, dur, 0.8) if REC else S.celesta(f, dur, 0.6)


def chime(f, dur=3.5, bright=1.0):
    return _I["chimes"].note(f, None) if REC else S.bell(f, dur, bright)


def harp(f, dur=1.6, damp=0.995, bright=0.55, seed=0):
    return _I["harp"].note(f, None) if REC else S.pluck(f, dur, damp, bright, seed)


def strings(freqs, dur, attack=1.2, release=1.6, cutoff=1800, detune=0.004, seed=0):
    """Chord on string sections: lowest note cello, middle viola, upper violins (sustain, looped)."""
    if not REC:
        return S.pad(freqs, dur, attack, release, cutoff, detune, seed)
    fs = sorted(freqs)
    out = np.zeros(int((dur + release) * S.SR))
    for i, f in enumerate(fs):
        m = S.hz_to_midi(f)
        inst = "cello_sus" if i == 0 or m < 48 else ("viola_sus" if m < 62 else "violin_sus")
        y = fade_in(_I[inst].note(f, dur, release), attack)[:len(out)]
        out[:len(y)] += y * (0.8 if inst == "cello_sus" else 0.6)
    return out / max(1, len(fs)) * 1.6


def drone(f, dur, attack=2.0, release=2.0):
    return fade_in(_I["cello_sus"].note(f, dur, release), attack) * 0.9 if REC else S.drone(f, dur, attack, release)


def sparkle(dur=1.5, seed=4, dens=18, lo=2000, hi=5200):
    if not REC:
        return S.sparkle(dur, seed, dens, lo, hi)
    x = _I["marktrees"].hit(seed) * 0.8
    return x[:int(max(dur, 1.0) * 2 * S.SR)]


def pizz(f, i):
    if not REC:
        return S.pluck(f, 0.35, 0.985, 0.8, seed=60 + i)
    return _I["cello_pizz" if S.hz_to_midi(f) < 55 else "violin_pizz"].note(f, None)

B = 60 / 72                      # beat at 72 bpm
N = S.note
mix = S.Mix(DUR)
cues = []


def cue(t, what):
    cues.append(f"{t:6.2f}  {what}")


def motif(at, notes, beats, gain=0.22, pan=0.0, inst=None, dur=1.8):
    inst = inst or glock
    for n, b in zip(notes, beats):
        mix.add(inst(N(n), dur), at + b * B, gain, pan)


# ---------------------------------------------------------------- A · village, mystery --
cue(0.0, "wind, D-minor pad, archive motif (minor) on celesta")
mix.add(S.wind(10.5, seed=1), 0.0, 0.07, -0.3, fade_in=1.5, fade_out=1.5)
mix.add(strings([N("D3"), N("A3"), N("F4")], 9.8, attack=2.0, release=1.4, cutoff=1400), 0.0, 0.26)
motif(0.35, ["A4", "D5", "E5", "F5", "E5", "D5"], [0, 0.5, 1, 1.5, 2.5, 3.5], 0.3, 0.15)
cue(0.7, "sleigh bells cross L->R with the silhouette")
for k in range(6):
    mix.add(S.sleigh_bells(0.6, rate=9, seed=k), 0.7 + k * 0.48, 0.09, -0.8 + k * 0.32)
cue(4.45, "hologram builds (sparkle)")
mix.add(sparkle(1.0, seed=2, dens=20), 4.45, 0.18, 0.2)
motif(4.8, ["A4", "D5", "E5", "F5", "G5", "A5"], [0, 0.5, 1, 1.5, 2.0, 3.0], 0.24, -0.1)
cue(7.6, "scan sweep (whoosh)")
mix.add(S.whoosh(1.0, seed=4), 7.55, 0.14, 0.0)
cue(8.42, "'there was Nicholas': bell on D")
mix.add(chime(N("D5"), 3.5), 8.42, 0.2, 0.0)
mix.add(chime(N("A4"), 3.5, 0.7), 8.44, 0.1, -0.3)
if REC:
    mix.add(_I["belltree"].hit(1), 8.3, 0.08, 0.2)
cue(8.95, "Index iris into Myra (rising whoosh)")
mix.add(S.whoosh(0.9, seed=5), 8.9, 0.16, 0.0)

# ---------------------------------------------------------------- B · Myra, ancient --
cue(9.1, "drone D/A, plucked lyre in D phrygian-dorian, crickets")
mix.add(drone(N("D2"), 16.6, attack=1.5, release=2.0), 9.1, 0.075)
mix.add(drone(N("A2"), 16.6, attack=2.5, release=2.0), 9.1, 0.04, 0.2)
lyre = ["D4", "E4", "F4", "A4", "G4", "F4", "E4", "D4", "A3", "D4", "Eb4", "F4", "G4", "F4", "Eb4", "D4"]
for i, n in enumerate(lyre * 2):
    at = 9.4 + i * 0.5 * B * 1.0
    if at > 17.0:
        break
    mix.add(harp(N(n), seed=i), at, 0.12 * (0.8 if i % 2 else 1.0), -0.25 + 0.5 * (i % 3) / 2)
if REC:                                             # ancient colour: a breathy flute line and a soft frame drum
    for n, at, d in (("A4", 10.1, 2.2), ("G4", 12.4, 1.6), ("F4", 14.2, 2.6)):
        mix.add(fade_in(_I["flute_sus"].note(N(n), d, 0.8), 0.4), at, 0.09, 0.3)
    for k in range(9):
        mix.add(_I["framedrum"].hit(k), 9.6 + k * 2 * B, 0.03 if k % 2 else 0.05, -0.15)
crick = np.zeros(int(8 * S.SR))
for k in range(60):
    i0 = int(np.random.default_rng(k).uniform(0, 7.8) * S.SR)
    tt = S.t_(0.06)
    g = np.sin(2 * np.pi * 4600 * tt) * (np.sin(2 * np.pi * 40 * tt) > 0) * np.exp(-tt * 30)
    crick[i0:i0 + len(g)] += g
mix.add(crick, 9.4, 0.02, 0.5, fade_in=1.0, fade_out=1.0)

# ---------------------------------------------------------------- C · the legend --
cue(17.2, "legend: low tension pad, soft footsteps")
mix.add(strings([N("D3"), N("F3"), N("A3"), N("E4")], 8.6, attack=1.5, release=1.5, cutoff=900, seed=3), 17.0, 0.13)
if REC:
    mix.add(fade_in(_I["cello_trem"].note(N("D2"), 5.4, 1.2), 1.0), 17.2, 0.08, -0.2)
for k in range(6):
    mix.add(S.fft_filter(S.thump(0.25, 90), hi=400), 17.4 + k * 0.42, 0.06, -0.2)
cue(19.6, "pouch tossed (whoosh), lands with coins at 20.3")
mix.add(S.whoosh(0.6, seed=7), 19.6, 0.12, 0.1)
mix.add(S.coins(5, seed=1), 20.28, 0.22, 0.15)
cue(23.9, "'nothing in return': first hint of the major (F#)")
motif(23.7, ["A4", "D5", "F#5"], [0, 0.5, 1.0], 0.16, 0.0)
mix.add(S.coins(2, seed=3), 23.3, 0.08, 0.2)

# ---------------------------------------------------------------- D · journey, the Dutch --
cue(25.4, "journey: Dm-Bb-F-C pad, plucked ostinato, map arcs")
prog = [(["D3", "A3", "F4"], 25.3), (["Bb2", "F3", "D4"], 26.3), (["F3", "C4", "A4"], 27.3), (["C3", "G3", "E4"], 28.3)]
for chord, at in prog:
    mix.add(strings([N(c) for c in chord], 1.6, attack=0.3, release=0.8, cutoff=1600), at, 0.14)
for i in range(16):
    mix.add(harp(N(["D4", "A4", "F4", "A4"][i % 4]), seed=40 + i), 25.4 + i * 0.25, 0.1, -0.3 + 0.6 * (i % 2))
mix.add(S.whoosh(0.8, seed=8), 25.9, 0.07, -0.3)
mix.add(S.whoosh(1.2, seed=9), 26.9, 0.06, 0.3)
cue(29.3, "Netherlands: carillon on the motif")
for i, (n, b) in enumerate(zip(["D5", "C5", "A4", "F4", "G4", "A4"], [0, 0.5, 1, 1.5, 2, 2.5])):
    mix.add(chime(N(n), 3.0, 0.8), 29.35 + b * 0.5, 0.13, -0.2 + 0.08 * i)
mix.add(S.wind(2.4, seed=3), 29.2, 0.05, 0.3, fade_in=0.4, fade_out=0.6)
cue(31.5, "Atlantic crossing: whoosh, sustained pad")
mix.add(S.whoosh(1.6, seed=10), 31.6, 0.1, 0.0)
mix.add(strings([N("F3"), N("C4"), N("A4")], 2.4, attack=0.5, release=1.0, cutoff=1800), 31.4, 0.13)

# ---------------------------------------------------------------- E · poems, magic --
cue(33.6, "poems: sleigh bells, sparkle, rising D-major arpeggio")
mix.add(S.sleigh_bells(2.8, rate=8, seed=12), 33.9, 0.1, -0.2, fade_in=0.4, fade_out=0.6)
mix.add(sparkle(2.4, seed=13, dens=16), 34.0, 0.14, 0.2)
for i, n in enumerate(["D5", "F#5", "A5", "D6", "F#6", "A6"]):
    mix.add(glock(N(n), 1.4), 34.1 + i * 0.33, 0.18, -0.4 + i * 0.16)
mix.add(strings([N("D3"), N("A3"), N("F#4")], 6.8, attack=0.8, release=1.2, cutoff=2000), 33.4, 0.22)
cue(36.5, "ink drawing (quill scratches), colour reveal shimmer at 38.9")
for k in range(10):
    g = S.fft_filter(S.noise(0.12, 20 + k), lo=2500, hi=7000) * np.exp(-S.t_(0.12) * 18)
    mix.add(g, 36.6 + k * 0.11, 0.02, 0.1)
    mix.add(g, 37.95 + k * 0.1, 0.02, 0.2)
mix.add(sparkle(1.2, seed=14, dens=22), 38.85, 0.14, 0.0)
mix.add(chime(N("F#5"), 2.5, 0.6), 38.9, 0.1, 0.1)

# ---------------------------------------------------------------- F · the timeline --
cue(40.2, "timeline: light plucked staccato on D, stamp at 41.95, ticks per entry")
for i in range(28):
    n = ["D4", "D4", "A4", "D4", "F#4", "D4", "E4", "A3"][i % 8]
    mix.add(pizz(N(n), i), 40.3 + i * 0.5 * B, 0.18, -0.2 + 0.4 * (i % 2))
mix.add(S.thump(0.6, 60), 41.95, 0.35, 0.0)
mix.add(S.fft_filter(S.noise(0.2, 33), lo=200, hi=2500) * np.exp(-S.t_(0.2) * 25), 41.95, 0.1)
for i in range(7):
    mix.add(S.tick(2200 + i * 80), 43.8 + i * 0.22, 0.12, -0.3 + i * 0.1)
mix.add(chime(N("A5"), 2.5, 0.7), 45.55, 0.12, 0.0)

# ---------------------------------------------------------------- G · pouch to gift --
cue(47.5, "emotional turn: D-Bm-G-A warm pad, motif in D major; fire crackle with the gift")
for chord, at, ln in ((["D3", "A3", "F#4", "D5"], 47.4, 2.0), (["B2", "F#3", "D4", "B4"], 49.2, 1.9),
                      (["G2", "D3", "B3", "G4"], 50.9, 1.8), (["A2", "E3", "C#4", "A4"], 52.5, 1.9)):
    mix.add(strings([N(c) for c in chord], ln + 0.6, attack=0.6, release=0.9, cutoff=2200, seed=5), at, 0.15)
motif(48.0, ["A4", "D5", "E5", "F#5", "E5", "D5"], [0, 0.5, 1, 1.5, 2.5, 3.5], 0.2, 0.1, inst=piano)
mix.add(S.crackle(3.4, seed=8), 50.8, 0.12, -0.4, fade_in=0.5, fade_out=0.6)
mix.add(sparkle(2.0, seed=15, dens=10, lo=1800, hi=3600), 51.4, 0.06, -0.3)

# ---------------------------------------------------------------- H · finale, resolution --
cue(54.0, "finale: full D major, motif resolves to D6, soft bells on the end card")
mix.add(strings([N("D3"), N("A3"), N("F#4"), N("D5")], 7.0, attack=0.8, release=2.4, cutoff=2400, seed=6), 54.0, 0.24)
if REC:
    mix.add(fade_in(_I["horn_sus"].note(N("A3"), 3.0, 1.6), 0.9), 55.2, 0.05, -0.25)
    mix.add(fade_in(_I["horn_sus"].note(N("D4"), 2.6, 1.8), 0.9), 57.6, 0.05, -0.25)
motif(54.4, ["A4", "D5", "E5", "F#5", "A5", "D6"], [0, 0.5, 1, 1.5, 2.25, 3.25], 0.28, 0.0)
mix.add(S.sleigh_bells(3.0, rate=5, seed=16, dens=0.8), 55.0, 0.05, 0.4, fade_in=0.6, fade_out=1.0)
mix.add(S.wind(7.0, seed=4), 54.0, 0.04, -0.3, fade_in=1.0, fade_out=2.0)
cue(57.9, "end card: bells D/A")
mix.add(chime(N("D5"), 3.0), 58.5, 0.16, -0.15)
mix.add(chime(N("A5"), 3.0, 0.7), 58.95, 0.1, 0.15)

# ---------------------------------------------------------------- mix --
buf = S.reverb(mix.buf, 2.6, 0.26)
buf = S.normalize(buf, -12.0)                                  # bed peak before ducking
env = S.voice_envelope(os.path.join(EP, "public", "narration.mp3"), len(buf))
buf = S.duck(buf, env, depth_db=7.0)                           # narration stays clearly on top
tail = int(1.2 * S.SR)
buf[-tail:] *= np.linspace(1, 0, tail)[:, None]
S.write_wav(os.path.join(EP, "public", "bed.wav"), buf)
open(os.path.join(HERE, "cues.txt"), "w").write("\n".join(cues) + "\n")
print("BED", os.path.join(EP, "public", "bed.wav"), "recorded instruments" if REC else "SYNTH FALLBACK", "peak dB", round(20 * np.log10(np.abs(buf).max()), 1))
