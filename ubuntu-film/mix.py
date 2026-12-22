"""Narration + ambient bed + soft chimes -> build/audio.wav"""
import numpy as np, wave
from timeline import B, D, END

SR = 48000
n = int(END * SR)
t = np.arange(n) / SR
rng = np.random.default_rng(5)

def load(path):
    w = wave.open(path); sr = w.getframerate()
    a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float) / 32768
    x = np.arange(len(a)) / sr
    return np.interp(np.arange(int(len(a) * SR / sr)) / SR, x, a)

def ramp(a, b): return np.clip((t - a) / (b - a), 0, 1)
def W(i, s): return B[i] + s

voice = np.zeros(n)
for i in range(len(D)):
    a = load(f"audio/l{i:02d}.wav") * 0.95
    s = int(B[i] * SR); voice[s:s + len(a)] += a[: n - s]

def pad(freqs):
    out = np.zeros(n)
    for f in freqs:
        for det in (-0.45, 0.45):
            ph = rng.uniform(0, 6.28)
            lfo = 0.55 + 0.45 * np.sin(2 * np.pi * t * rng.uniform(0.03, 0.08) + ph)
            out += np.sin(2 * np.pi * (f + det) * t + ph) * lfo / (1 + f / 110)
    return out / np.abs(out).max()

cool = pad([65.41, 98.0, 130.81, 155.56, 196.0])        # C minor-ish: alone, sealed
warm = pad([73.42, 110.0, 146.83, 185.0, 220.0, 277.18])  # D major: ubuntu
w = ramp(W(7, 0.0), W(7, 6.0))
envl = np.clip(t / 5, 0, 1) * np.clip((END - t) / 6, 0, 1)
bed = (cool * 0.07 * (1 - w) + warm * 0.07 * w) * envl
air = np.convolve(rng.normal(0, 1, n), np.ones(700) / 700, mode="same")
bed += air / np.abs(air).max() * 0.025 * envl

out = np.zeros(n)
def chime(at, f, gain=0.05, dec=2.5):
    s = int(at * SR); L = int(3.0 * SR); tt = np.arange(L) / SR
    x = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * f * 2.01 * tt)) * np.exp(-tt * dec) * gain
    x *= np.clip(tt / 0.01, 0, 1)
    out[s:s + L] += x[: max(0, min(L, n - s))]

scale = [293.66, 329.63, 369.99, 440.0, 493.88, 587.33]
# the others appear around you
for k in range(8):
    chime(W(0, 1.4) + 0.25 * k, scale[k % 6], 0.03)
# each 'no' takes a tone away (descending, softer)
for k, s in enumerate([0.2, 1.4, 2.8, 4.0, 5.8]):
    chime(W(1, s), [392.0, 349.23, 311.13, 261.63, 233.08][k], 0.035, 3.5)
# everything comes back
for k in range(6):
    chime(W(2, 4.5) + 0.15 * k, scale[k], 0.035)
# cogito
chime(W(4, 8.4), 523.25, 0.05, 1.5)
# shells crack open, threads connect
for k in range(10):
    chime(W(7, 3.0) + 0.35 * k + rng.uniform(0, 0.15), scale[rng.integers(0, 6)] * 2, 0.022, 4)


hi = [587.33, 659.25, 739.99, 880.0, 987.77, 1174.66]
# a person through other people: the ring connects, then closes
for k in range(7):
    chime(W(8, 3.4) + 0.2 * k, scale[k % 6], 0.026)
for k in range(7):
    chime(W(9, 3.35) + 0.12 * k, hi[k % 6], 0.018, 4)
chime(W(9, 3.9), 146.83, 0.05, 1.2); chime(W(9, 3.9), 220.0, 0.035, 1.2)
chime(W(10, 4.0), 523.25, 0.03, 2.0)                 # Descartes' self, first
for k in range(7):
    chime(W(10, 8.0) + 0.15 * k, scale[k % 6], 0.02)   # others first
for k in range(5):
    chime(W(10, 11.2) + 0.35 * k, scale[k] * 2, 0.016, 3)
# a life
chime(W(11, 4.9), 293.66, 0.05, 1.0); chime(W(11, 4.9), 440.0, 0.03, 1.0)
for k in range(4):
    chime(W(12, 0.5) + 0.25 * k, hi[k], 0.014, 5)
chime(W(14, 1.6), 739.99, 0.03, 2.0)                  # a name
chime(W(14, 3.5), 277.18, 0.03, 2.5)                  # a fear
chime(W(14, 5.0), 587.33, 0.03, 2.0); chime(W(14, 6.4), 880.0, 0.025, 2.0)   # kindness, returned
for k, s_ in enumerate([B[15] + 0.3, B[15] + 1.3, B[15] + 2.5, B[15] + 3.95, B[15] + 5.0, B[15] + 6.35]):
    chime(s_ + 0.4, hi[k % 6], 0.02, 3)
for k in range(8):
    chime(W(16, 1.6) + 0.12 * k, scale[k % 6], 0.018, 3)
chime(W(17, 0.9), 233.08, 0.04, 2.0); chime(W(17, 0.9), 246.94, 0.03, 2.0)   # a thread pulled away
chime(W(18, 1.6), 440.0, 0.03, 2.0)                   # back again
for k in range(4):
    chime(W(18, 3.4) + 0.55 * k, hi[k], 0.016, 3)
# a way to live
chime(W(20, 3.0), 196.0, 0.04, 1.5); chime(W(20, 3.0), 233.08, 0.03, 1.5)
chime(W(21, 4.0), 587.33, 0.03, 1.5); chime(W(21, 4.25), 739.99, 0.025, 1.5)
chime(W(22, 3.3), 174.61, 0.035, 1.5)
for k in range(6):
    chime(W(22, 6.6) + 0.12 * k, scale[k], 0.022)
chime(W(24, 0.5), 659.25, 0.028, 2.0); chime(W(24, 2.2), 554.37, 0.028, 2.0); chime(W(24, 3.8), 880.0, 0.022, 2.0)
for k in range(5):
    chime(W(25, 8.6) + 0.45 * k, scale[k] * 2, 0.02, 3)
chime(W(25, 5.6), 146.83, 0.04, 1.0)
for k in range(8):
    chime(W(27, 3.3) + 0.15 * k, hi[k % 6], 0.014, 3)
for k in range(12):
    chime(W(28, 3.0) + 0.25 * k + rng.uniform(0, 0.15), scale[rng.integers(0, 6)] * 2, 0.016, 4)
# a long list of names
for k in range(16):
    chime(W(30, 3.2) + 0.11 * k + rng.uniform(0, 0.05), hi[rng.integers(0, 6)], 0.012, 4)
for k, s_ in enumerate([0.0, 2.0, 3.4, 5.2]):
    chime(W(31, s_), [440.0, 329.63, 587.33, 659.25][k], 0.03, 2.0)
chime(W(32, 0.6), 146.83, 0.05, 0.8); chime(W(32, 0.6), 220.0, 0.04, 0.8); chime(W(32, 0.6), 369.99, 0.03, 0.8)
chime(W(33, 5.0), 1174.66, 0.022, 1.2); chime(W(33, 5.3), 880.0, 0.02, 1.2)

venv = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode="same")
duck = 1 - 0.35 * np.clip(venv * 12, 0, 1)
mixd = np.tanh((voice + (bed + out) * duck) * 1.1) * 0.9
st = (np.stack([mixd, mixd], 1) * 32767).astype(np.int16)
wv = wave.open("build/audio.wav", "wb"); wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR)
wv.writeframes(st.tobytes()); wv.close()
print("audio", END)
