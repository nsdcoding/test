"""Narration + a quiet ambient bed + tiny sound accents -> build/audio.wav"""
import subprocess, numpy as np, wave
from timeline import B, D, END

SR = 48000
n = int(END * SR)
t = np.arange(n) / SR
out = np.zeros(n)

def load(path):
    w = wave.open(path); sr = w.getframerate()
    a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float) / 32768
    if w.getnchannels() == 2: a = a[::2]
    # resample to SR
    x = np.arange(len(a)) / sr
    xs = np.arange(int(len(a) * SR / sr)) / SR
    return np.interp(xs, x, a)

# narration
voice = np.zeros(n)
for i, d in enumerate(D):
    a = load(f"audio/l{i:02d}.wav") * 0.95
    s = int(B[i] * SR); voice[s:s + len(a)] += a[: n - s]

# ambient pad: slow, soft chord that drifts; swells with the journey
rng = np.random.default_rng(3)
freqs = [55.0, 82.41, 110.0, 164.81, 220.0, 246.94, 329.63]
pad = np.zeros(n)
for f in freqs:
    for det in (-0.6, 0.6):
        ph = rng.uniform(0, 6.28)
        lfo = 0.55 + 0.45 * np.sin(2 * np.pi * t * rng.uniform(0.03, 0.08) + ph)
        pad += np.sin(2 * np.pi * (f + det) * t + ph) * lfo / (1 + f / 110)
pad /= np.abs(pad).max()
# gentle brightness: second layer an octave up appears for the sea and the end
shim = sum(np.sin(2 * np.pi * f * 2 * t + k) for k, f in enumerate((329.63, 440.0, 493.88)))
shim *= 0.12 * np.clip((t - B[9]) / 6, 0, 1) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.05 * t))
envl = np.clip(t / 6, 0, 1) * np.clip((END - t) / 4, 0, 1)
bed = (pad * 0.075 + shim * 0.09) * envl

# soft water texture: filtered noise
noise = rng.normal(0, 1, n)
k = np.ones(400) / 400
water = np.convolve(noise, k, mode="same")
water = water / np.abs(water).max() * 0.05 * envl * (0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * t))
bed += water

# accents
def plip(at, gain=0.25, f0=700, f1=2400):
    s = int(at * SR); L = int(0.35 * SR)
    tt = np.arange(L) / SR
    x = np.sin(2 * np.pi * (f0 * tt + (f1 - f0) * tt * tt / 0.35 / 2 * 3)) * np.exp(-tt * 18) * gain
    out[s:s + L] += x[: max(0, min(L, n - s))]

def thud(at, gain=0.35):
    s = int(at * SR); L = int(0.9 * SR)
    tt = np.arange(L) / SR
    x = np.sin(2 * np.pi * (48 + 30 * np.exp(-tt * 10)) * tt) * np.exp(-tt * 6) * gain
    out[s:s + L] += x[: max(0, min(L, n - s))]

plip(B[0] + 9.25, 0.22)
for x, d0 in [(2.2, 0.0), (4.4, 0.35), (6.3, 0.7), (8.4, 0.95), (10.2, 1.25), (5.3, 1.5), (11.3, 1.75)]:
    plip(B[1] + d0 + 1.0, 0.08, 900 + x * 40, 2800)
for s in (1.5, 2.9, 4.2, 5.5):
    thud(B[3] + s, 0.3)
plip(END - 2.2 + 0.6, 0.2)

# duck the bed under the voice a little
venv = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode="same")
duck = 1 - 0.35 * np.clip(venv * 12, 0, 1)
mixd = voice + bed * duck + out
mixd = np.tanh(mixd * 1.1) * 0.9
st = np.stack([mixd, mixd], 1)
st = (st * 32767).astype(np.int16)
w = wave.open("build/audio.wav", "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes(st.tobytes()); w.close()
print("audio", END)
