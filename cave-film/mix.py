"""Narration + a quiet ambient bed + fire, chain and daylight accents -> build/audio.wav"""
import numpy as np, wave
from timeline import B, D, END

SR = 48000
n = int(END * SR)
t = np.arange(n) / SR
rng = np.random.default_rng(3)

def load(path):
    w = wave.open(path); sr = w.getframerate()
    a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float) / 32768
    x = np.arange(len(a)) / sr
    xs = np.arange(int(len(a) * SR / sr)) / SR
    return np.interp(xs, x, a)

def ramp(a, b):
    return np.clip((t - a) / (b - a), 0, 1)

def W(i, s):
    return B[i] + s

voice = np.zeros(n)
for i in range(len(D)):
    a = load(f"audio/l{i:02d}.wav") * 0.95
    s = int(B[i] * SR); voice[s:s + len(a)] += a[: n - s]

# a low, dark pad in the cave; a brighter chord opens when the sun appears
def pad(freqs, amp):
    out = np.zeros(n)
    for f in freqs:
        for det in (-0.5, 0.5):
            ph = rng.uniform(0, 6.28)
            lfo = 0.55 + 0.45 * np.sin(2 * np.pi * t * rng.uniform(0.03, 0.08) + ph)
            out += np.sin(2 * np.pi * (f + det) * t + ph) * lfo / (1 + f / 110)
    return out / np.abs(out).max() * amp

dark = pad([55.0, 82.41, 110.0, 130.81, 164.81], 1.0)
light = pad([220.0, 277.18, 329.63, 440.0, 554.37], 1.0)
day = ramp(W(7, 4.5), W(7, 8.5)) * (1 - ramp(B[9], W(9, 2.5))) + 0.5 * ramp(W(10, 3.5), W(10, 8))
envl = np.clip(t / 5, 0, 1) * np.clip((END - t) / 4, 0, 1)
bed = (dark * 0.075 * (1 - 0.5 * day) + light * 0.06 * day) * envl

# fire: soft crackle (sparse clicks + filtered noise) whenever the fire is lit and near
fire_on = ramp(W(2, 0.4), W(2, 1.6)) * (1 - ramp(W(6, 1.5), W(6, 4))) + ramp(W(9, 1.8), W(9, 3)) * (1 - ramp(W(10, 2), W(10, 6)))
noise = rng.normal(0, 1, n)
roar = np.convolve(noise, np.ones(120) / 120, mode="same")
roar = roar / np.abs(roar).max() * 0.05
clicks = np.zeros(n)
for _ in range(int(END * 9)):
    s = rng.integers(0, n - 2000); L = rng.integers(200, 900)
    clicks[s:s + L] += rng.normal(0, 1, L) * np.exp(-np.arange(L) / (L / 5)) * rng.uniform(0.02, 0.09)
fire = (roar + clicks) * fire_on
flare = ramp(W(5, 4.3), W(5, 4.8)) * (1 - ramp(W(5, 4.9), W(5, 7.2)))
fire += roar * 3 * flare
bed += fire * envl

# daylight: gentle wind
wind = np.convolve(rng.normal(0, 1, n), np.ones(900) / 900, mode="same")
wind = wind / np.abs(wind).max() * 0.05 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.09 * t))
bed += wind * day

out = np.zeros(n)
def clink(at, gain=0.12):
    s = int(at * SR); L = int(0.7 * SR); tt = np.arange(L) / SR
    x = sum(np.sin(2 * np.pi * f * tt) for f in (2350, 3120, 4410)) * np.exp(-tt * 9) * gain / 3
    out[s:s + L] += x[: max(0, min(L, n - s))]
for k in range(4):
    clink(W(5, 1.6) + k * 0.09, 0.14 - 0.025 * k)

venv = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode="same")
duck = 1 - 0.35 * np.clip(venv * 12, 0, 1)
mixd = np.tanh((voice + bed * duck + out) * 1.1) * 0.9
st = (np.stack([mixd, mixd], 1) * 32767).astype(np.int16)
w = wave.open("build/audio.wav", "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes(st.tobytes()); w.close()
print("audio", END)
