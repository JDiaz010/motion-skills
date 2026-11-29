# Code-composed score for the Alexandria short: D Hijaz, drone + oud plucks + frame drum.
import numpy as np, json
from scipy.signal import butter, lfilter, fftconvolve
import soundfile as sf

SR = 48000
DUR = 51.6
N = int(SR * DUR)
rng = np.random.default_rng(3)
L = np.zeros(N); R = np.zeros(N)

def hz(m): return 440 * 2 ** ((m - 69) / 12)
def lp(x, fc, o=2): b, a = butter(o, fc / (SR / 2)); return lfilter(b, a, x)
def hp(x, fc, o=2): b, a = butter(o, fc / (SR / 2), 'high'); return lfilter(b, a, x)
def add(sig, t, pan=0.0, g=1.0):
    i = int(t * SR); j = min(N, i + len(sig)); s = sig[: j - i] * g
    L[i:j] += s * np.sqrt(0.5 * (1 - pan)); R[i:j] += s * np.sqrt(0.5 * (1 + pan))

# ---------- instruments ----------
def pad(notes, t0, t1, g=0.12, bright=900):
    n = int((t1 - t0) * SR); tt = np.arange(n) / SR
    x = np.zeros(n)
    for m in notes:
        for d in (-0.07, 0.0, 0.06):
            f = hz(m) * 2 ** (d / 12)
            ph = rng.random()
            x += 2 * ((tt * f + ph) % 1) - 1   # saw
    x = lp(x / (len(notes) * 3), bright, 2)
    env = np.minimum(1, np.minimum(tt / 1.2, (t1 - t0 - tt) / 1.0)).clip(0, 1)
    x *= env * (1 + 0.15 * np.sin(2 * np.pi * 0.17 * tt))
    add(x, t0, -0.25, g); add(np.roll(x, 900), t0, 0.25, g)

def oud(m, t, g=0.5, dur=1.6, pan=0.15):
    # Karplus-Strong, double course, with a little bend into the note
    f = hz(m); n = int(dur * SR); out = np.zeros(n)
    for det in (0.0, 0.08):
        p = int(SR / (f * 2 ** (det / 12)))
        buf = rng.uniform(-1, 1, p); buf = lp(buf, 3000, 1)
        y = np.zeros(n); y[:p] = buf
        for i in range(p, n): y[i] = 0.497 * (y[i - p] + y[i - p + 1]) if i - p + 1 < n else 0
        out += y
    out = hp(out, 120) * np.exp(-np.arange(n) / SR * 2.2)
    add(out * 0.5, t, pan, g)

def dum(t, g=0.6):
    n = int(0.5 * SR); tt = np.arange(n) / SR
    f = 62 + 70 * np.exp(-tt * 30)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 7)
    add(x, t, 0, g)

def tek(t, g=0.25, pan=0.2):
    n = int(0.12 * SR); tt = np.arange(n) / SR
    x = hp(rng.uniform(-1, 1, n), 1800) * np.exp(-tt * 45) + 0.5 * np.sin(2 * np.pi * 1150 * tt) * np.exp(-tt * 60)
    add(x, t, pan, g)

def boom(t, g=0.7):
    n = int(3.0 * SR); tt = np.arange(n) / SR
    x = np.sin(2 * np.pi * np.cumsum(38 + 40 * np.exp(-tt * 8)) / SR) * np.exp(-tt * 1.6)
    x += lp(rng.uniform(-1, 1, n), 300) * np.exp(-tt * 3) * 0.6
    add(x, t, 0, g)

def swell(t0, t1, g=0.12):
    n = int((t1 - t0) * SR); tt = np.arange(n) / SR
    x = lp(rng.uniform(-1, 1, n), 2500) * (tt / (t1 - t0)) ** 2
    add(x, t0, 0, g)

# ---------- harmony / sections (times from the voiceover word timings) ----------
D2, A2, D3, Eb3, F3s, G3, A3, Bb3, C4, D4 = 38, 45, 50, 51, 54, 55, 57, 58, 60, 62
pad([D2, A2, D3], 0.0, 4.3)                      # hook
pad([D2, Eb3, G3], 4.0, 6.9, g=0.13)             # "They're wrong" — Hijaz b2 tension
pad([D2, A2, D3, F3s], 6.6, 17.0)                # founding / golden age
pad([31, 46, Bb3 - 12], 16.8, 22.3, g=0.14, bright=600)   # "the real killer" — dark Bb
pad([33, 45, 52], 22.0, 25.5, g=0.14, bright=500)         # 391 AD — A, dominant
pad([D2, A2, D3, F3s, A3], 25.2, 35.0, bright=1300)       # discoveries — brighter
pad([34, 46, 50, 53], 34.7, 38.2, bright=1100)            # "now imagine" Bb →
pad([36, 48, 52, 55], 38.0, 41.9, bright=1400)            # C →
pad([D2, A2, D3, F3s, A3], 41.7, 45.2, g=0.14, bright=1800)  # D major-ish lift: industrial Rome
pad([D2, A2, G3 - 12], 45.0, 49.9, g=0.09, bright=700)    # the question — suspended, thin
pad([D2, A2, D3, F3s], 49.7, DUR, g=0.12)                # resolve

# ---------- frame drum: maqsum-ish at 96 bpm; out during the break ----------
beat = 60 / 96
def groove(t0, t1, full=True):
    t = t0
    while t < t1 - 0.05:
        for k, (o, kind) in enumerate([(0, 'D'), (0.5, 't'), (1.0, 't'), (1.5, 'D'), (2.0, 't'), (2.5, 'D'), (3.0, 't'), (3.5, 't')]):
            tt = t + o * beat
            if tt >= t1: break
            if kind == 'D': dum(tt, 0.55)
            elif full or o in (1.0, 3.0): tek(tt, 0.22, 0.25 if k % 2 else -0.25)
        t += 4 * beat
groove(0.0, 4.0, full=False)
groove(6.64, 16.7)
for t in np.arange(16.79, 22.0, 2 * beat): dum(t, 0.7)   # slow, heavy pulse for decline
boom(22.67, 0.8)                                       # columns fall
groove(25.25, 34.6, full=False)
groove(34.77, 44.9)
swell(43.0, 45.0)                                      # into the break
dum(49.78, 0.6); groove(49.78, 51.0, full=False)

# ---------- oud phrases (Hijaz: D Eb F# G A Bb C D) ----------
Hj = [50, 51, 54, 55, 57, 58, 60, 62, 63, 66, 67, 69]
def phrase(t0, idxs, step, g=0.45, pan=0.2):
    for k, i in enumerate(idxs):
        if i is not None: oud(Hj[i], t0 + k * step, g, pan=pan)
phrase(0.3, [4, 3, 2, 1, 0, None, 2, 1, 0], beat / 2)
phrase(6.8, [0, 2, 3, 4, None, 4, 5, 4, 3, 2], beat / 2)
phrase(11.8, [7, 6, 5, 4, 3, 2, 1, 2], beat / 2, pan=-0.2)
phrase(25.4, [0, 2, 4, 7, 9, 7, 4, 2], beat / 2)
phrase(30.4, [4, 5, 7, 8, 9, 10, 9, 7], beat / 2, pan=-0.2)
phrase(38.1, [7, 9, 10, 11, None, 11, 10, 9, 7], beat / 2)
phrase(45.2, [4, None, 3, None, 2, None, 1], beat)                     # sparse, questioning
phrase(49.9, [7, 4, 2, 0], beat / 2)

# ---------- room reverb ----------
irn = int(1.8 * SR); ir = rng.uniform(-1, 1, irn) * np.exp(-np.arange(irn) / SR * 3.2); ir = lp(ir, 5000)
irL, irR = ir, np.roll(ir, 211)
wetL = fftconvolve(L, irL)[:N] * 0.06; wetR = fftconvolve(R, irR)[:N] * 0.06
L2, R2 = L + wetL, R + wetR

# fades + normalise loudness to match the voice's speech RMS (Remotion then applies -18 dB)
fade = np.ones(N); fi = int(0.6 * SR); fo = int(1.8 * SR)
fade[:fi] = np.linspace(0, 1, fi); fade[-fo:] = np.linspace(1, 0, fo)
L2 *= fade; R2 *= fade
vo, vsr = sf.read('public/voiceover.mp3') if False else (None, None)
import librosa
v, _ = librosa.load('public/voiceover.mp3', sr=SR)
vr = librosa.feature.rms(y=v)[0]; voice_rms = np.sqrt(np.mean(vr[vr > 0.02] ** 2))
mix = np.stack([L2, R2], 1)
mr = np.sqrt(np.mean(mix ** 2))
mix *= voice_rms / mr
peak = np.abs(mix).max()
if peak > 0.98: mix *= 0.98 / peak
sf.write('music/score.wav', mix.astype(np.float32), SR)
print('voice rms', round(20*np.log10(voice_rms),1), 'dBFS; music rms', round(20*np.log10(np.sqrt(np.mean(mix**2))),1), 'peak', round(20*np.log10(np.abs(mix).max()),1))
