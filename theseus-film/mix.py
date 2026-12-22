"""Narration + sea + pad + wooden knocks and chimes -> build/audio.wav"""
import numpy as np, wave
from timeline import B, D, END
import theseus as T

SR = 48000
n = int(END * SR)
t = np.arange(n) / SR
rng = np.random.default_rng(9)

def load(path):
    w = wave.open(path); sr = w.getframerate()
    a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float) / 32768
    return np.interp(np.arange(int(len(a) * SR / sr)) / SR, np.arange(len(a)) / sr, a)

def ramp(a, b): return np.clip((t - a) / (b - a), 0, 1)
def W(i, s): return B[i] + s

voice = np.zeros(n)
for i in range(len(D)):
    a = load(f"audio/l{i:02d}.wav") * 0.95
    s = int(B[i] * SR); voice[s:s + len(a)] += a[: n - s]

def pad(freqs):
    out = np.zeros(n)
    for f in freqs:
        for det in (-0.4, 0.4):
            ph = rng.uniform(0, 6.28)
            lfo = 0.55 + 0.45 * np.sin(2 * np.pi * t * rng.uniform(0.03, 0.07) + ph)
            out += np.sin(2 * np.pi * (f + det) * t + ph) * lfo / (1 + f / 110)
    return out / np.abs(out).max()

night = pad([55.0, 82.41, 110.0, 130.81, 164.81])          # A minor: the puzzle
dawn = pad([55.0, 82.41, 110.0, 138.59, 164.81, 220.0])    # A major: the voyage
w = ramp(W(16, 0.0), W(17, 3.0))
envl = np.clip(t / 4, 0, 1) * np.clip((END - t) / 5, 0, 1)
sky = 1 - 0.6 * (ramp(W(11, 0.5), W(11, 4)) * (1 - ramp(W(16, 0.5), W(16, 3.4))))   # quieter sea up among the stars
bed = (night * (1 - w) + dawn * w) * 0.065 * envl
noise = rng.normal(0, 1, n)
sea = np.convolve(noise, np.ones(900) / 900, mode="same")
sea = sea / np.abs(sea).max() * (0.55 + 0.45 * np.sin(2 * np.pi * t / 7.5)) ** 2
bed += sea * 0.05 * envl * sky

out = np.zeros(n)
def chime(at, f, gain=0.04, dec=2.5):
    s = int(at * SR); Ln = int(3.0 * SR); tt = np.arange(Ln) / SR
    x = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * f * 2.01 * tt)) * np.exp(-tt * dec) * gain
    x *= np.clip(tt / 0.01, 0, 1)
    out[s:s + Ln] += x[: max(0, min(Ln, n - s))]

def knock(at, gain=0.07, f=150):
    s = int(at * SR); Ln = int(0.4 * SR); tt = np.arange(Ln) / SR
    x = np.sin(2 * np.pi * f * tt * (1 - 0.3 * tt)) * np.exp(-tt * 28) * gain
    x += np.convolve(rng.normal(0, 1, Ln), np.ones(12) / 12, mode="same") * np.exp(-tt * 70) * gain * 0.8
    out[s:s + Ln] += x[: max(0, min(Ln, n - s))]

scale = [220.0, 246.94, 261.63, 293.66, 329.63, 392.0, 440.0]
for i, tr in enumerate(T.TR):
    knock(tr + 0.05, 0.06, 140 + 8 * (i % 4))                 # an old plank out
    chime(tr + 1.2, scale[i % 7] * 2, 0.018, 4)               # a new plank in
for i in range(T.NPL):                                        # Hobbes rebuilds the old ship
    knock(B[9] + 1.85 + 0.32 * i, 0.045, 120 + 6 * (i % 5))
chime(W(5, 2.2), 329.63, 0.03, 2.0)
chime(W(6, 2.9), 261.63, 0.025, 2.0)
chime(W(7, 4.6), 293.66, 0.03, 1.6)
for k in range(8):                                            # cells, replaced
    chime(W(12, 0.5) + 0.35 * k + rng.uniform(0, 0.1), scale[rng.integers(0, 7)] * 2, 0.012, 5)
for k, s_ in enumerate([3.85, 4.6, 5.35, 6.1]):
    chime(W(12, s_), scale[k + 2] * 2, 0.02, 3)
chime(W(13, 8.0), 440.0, 0.03, 1.5)                          # "me"
AVs = [B[14] + 5.6] + [B[14] + 6.6 + 0.55 * k for k in range(6)]
for k, av in enumerate(AVs):                                  # each version assembles, joined to the last
    chime(av + 0.15, scale[k] * 2, 0.022, 3)
    for q in range(5):
        chime(av - 0.3 + 0.12 * q + rng.uniform(0, 0.05), scale[(k + q * 2) % 7] * 4, 0.006, 6)
# over the years: each sunrise swells, each moon settles
for j in range(int((T.YA1 - T.YA0) / T.YPER) + 1):
    t0 = T.YA0 + j * T.YPER
    if j % 2 == 0:
        chime(t0 + 0.25, 440.0, 0.016, 1.8); chime(t0 + 0.32, 554.37, 0.012, 1.8)
    else:
        chime(t0 + 0.3, 220.0, 0.014, 2.0)
for k in range(5):                                            # memory runs back along the thread
    chime(W(15, 4.0) + 0.5 * k, scale[6 - k] * 2, 0.016, 3)
for k, f in enumerate([220.0, 277.18, 329.63, 440.0]):        # the voyage
    chime(W(17, 2.2) + 0.12 * k, f, 0.035, 0.9)

venv = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode="same")
duck = 1 - 0.35 * np.clip(venv * 12, 0, 1)
mixd = np.tanh((voice + (bed + out) * duck) * 1.1) * 0.9
st = (np.stack([mixd, mixd], 1) * 32767).astype(np.int16)
wv = wave.open("build/audio.wav", "wb"); wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR)
wv.writeframes(st.tobytes()); wv.close()
print("audio", END)
