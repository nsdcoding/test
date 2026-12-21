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
chime(W(4, 7.9), 523.25, 0.05, 1.5)
# shells crack open, threads connect
for k in range(10):
    chime(W(7, 3.0) + 0.35 * k + rng.uniform(0, 0.15), scale[rng.integers(0, 6)] * 2, 0.022, 4)

venv = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode="same")
duck = 1 - 0.35 * np.clip(venv * 12, 0, 1)
mixd = np.tanh((voice + (bed + out) * duck) * 1.1) * 0.9
st = (np.stack([mixd, mixd], 1) * 32767).astype(np.int16)
wv = wave.open("build/audio.wav", "wb"); wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR)
wv.writeframes(st.tobytes()); wv.close()
print("audio", END)
