"""Narration + pads + wind + stone sounds + chimes -> build/audio.wav"""
import json, wave, numpy as np
TL = json.load(open("web/tl.json")); B, D, END = TL["B"], TL["D"], TL["END"]
SR = 48000; n = int(END * SR); t = np.arange(n) / SR; rng = np.random.default_rng(4)
def wt(i, s, occ=0):
    L = TL["L"][i]; p = -1
    for _ in range(occ + 1): p = L.index(s, p + 1)
    A = TL["A"][i]
    for k in range(len(A) - 1):
        if A[k][0] <= p <= A[k + 1][0]:
            u = (p - A[k][0]) / max(1, A[k + 1][0] - A[k][0]); return B[i] + A[k][1] + (A[k + 1][1] - A[k][1]) * u
    return B[i] + A[-1][1]
def en(i): return B[i] + TL["S"][i][-1][1]
def load(p):
    w = wave.open(p); sr = w.getframerate(); a = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768
    return np.interp(np.arange(int(len(a) * SR / sr)) / SR, np.arange(len(a)) / sr, a)
ramp = lambda a, b: np.clip((t - a) / (b - a), 0, 1)
voice = np.zeros(n)
for i in range(len(D)):
    a = load(f"audio/l{i:02d}.wav") * .95; s = int(B[i] * SR); voice[s:s + len(a)] += a[:n - s]
def pad(fr):
    o = np.zeros(n)
    for f in fr:
        for det in (-.35, .35):
            ph = rng.uniform(0, 6.28); lfo = .55 + .45 * np.sin(2 * np.pi * t * rng.uniform(.03, .07) + ph)
            o += np.sin(2 * np.pi * (f + det) * t + ph) * lfo / (1 + f / 110)
    return o / np.abs(o).max()
minor = pad([55, 82.41, 110, 130.81, 164.81]); major = pad([55, 82.41, 110, 138.59, 164.81, 220])
S8 = B[30] - .8; S7 = B[28] - .8
w = np.maximum(ramp(S7, S7 + 4) * .6, ramp(S8, B[32] + 2))
envl = np.clip(t / 3, 0, 1) * np.clip((END - t) / 4, 0, 1)
bed = (minor * (1 - w) + major * w) * .06 * envl
noise = rng.normal(0, 1, n)
wind = np.convolve(noise, np.ones(700) / 700, "same"); wind /= np.abs(wind).max()
bed += wind * .045 * (.6 + .4 * np.sin(2 * np.pi * t / 9)) ** 2 * envl
out = np.zeros(n)
def put(at, x):
    s = int(at * SR); e = min(n, s + len(x))
    if 0 <= s < n: out[s:e] += x[:e - s]
def chime(at, f, g=.03, dec=2.4):
    tt = np.arange(int(3 * SR)) / SR; put(at, (np.sin(2 * np.pi * f * tt) + .3 * np.sin(2 * np.pi * f * 2.01 * tt)) * np.exp(-tt * dec) * g * np.clip(tt / .01, 0, 1))
def boom(at, g=.12, f=48):
    tt = np.arange(int(2.5 * SR)) / SR; put(at, np.sin(2 * np.pi * f * tt * (1 - .15 * tt)) * np.exp(-tt * 2.2) * g)
def rumble(a, b, g=.06):     # rolling stone
    m = (t > a) & (t < b); r = np.convolve(noise, np.ones(240) / 240, "same") * 14
    e = np.clip((t - a) / .3, 0, 1) * np.clip((b - t) / .8, 0, 1); out[m] += (r * e * g)[m]
def grind(a, b, g=.025):     # stone pushed uphill, in pulses
    m = (t > a) & (t < b); r = np.convolve(noise, np.ones(90) / 90, "same") * 8
    e = (.5 + .5 * np.sin(2 * np.pi * t * .51)) ** 3 * np.clip((t - a) / 1, 0, 1) * np.clip((b - t) / 1, 0, 1); out[m] += (r * e * g)[m]
def clink(at, g=.02):
    tt = np.arange(int(.6 * SR)) / SR
    for f in (2400, 3170, 4300): put(at, np.sin(2 * np.pi * f * tt) * np.exp(-tt * 18) * g)
sc = [220, 246.94, 261.63, 293.66, 329.63, 392, 440]
# hook
grind(0, wt(2, "top")); chime(wt(2, "top"), 440, .03)
rumble(wt(2, "And the stone"), wt(2, "And the stone") + 3.8, .07); boom(wt(2, "And the stone") + 3.6, .08)
chime(B[4] + .3, 220, .035, 1.4); chime(B[4] + .45, 329.63, .03, 1.4)
rumble(B[5] - 1, B[5] + 3.6, .04)
for k in range(8): chime(wt(5, "king") - .5 + k * .08, sc[k % 7] * 2, .008, 5)
for k in range(10): clink(wt(6, "Death") + k * .14)
chime(wt(7, "Pointless"), 196, .035, 1.2)
rumble(B[8] - .8, B[8] + 3.2, .04)
boom(wt(8, "nineteen"), .1, 42)
rumble(wt(9, "A gap"), wt(9, "sooner") + 1.2, .05)
for k, s_ in enumerate(["why", "Why am", "What is"]): chime(wt(10, s_), [392, 440, 523.25][k], .022, 1.6)
chime(wt(12, "The absurd"), 261.63, .03, 1.1); chime(wt(12, "The absurd") + .1, 311.13, .025, 1.1)
rumble(B[13] - .8, B[13] + 3.6, .04)
for k in range(3): chime(B[14] + .4 + k * .5, sc[k + 1] * 2, .018, 3)
boom(wt(15, "rejected"), .05, 60); chime(wt(17, "looks"), 329.63, .02, 2)
chime(B[19] + .2, 220, .04, 1); chime(B[19] + .32, 277.18, .035, 1); chime(B[19] + .44, 329.63, .03, 1)
rumble(wt(19, "revolt") - .2, B[20] + 2, .04)
chime(wt(23, "stronger"), 440, .03, 1.2); chime(wt(23, "stronger") + .12, 554.37, .025, 1.2)
# routine: ticking clock
for k in range(int((B[28] - B[24] + 1) / .5)):
    at = B[24] - .8 + k * .5; tt = np.arange(int(.05 * SR)) / SR; put(at, np.sin(2 * np.pi * 1800 * tt) * np.exp(-tt * 120) * .012 * (1 if k % 2 else .7))
for li, ws in [(24, ["Wake", "Commute", "Work", "Eat", "Sleep"]), (25, ["Emails", "Dishes", "laundry", "bills"])]:
    for j, s_ in enumerate(ws): chime(wt(li, s_), sc[j % 7] * 2, .014, 4)
chime(wt(26, "why"), 659.25, .02, 1.6)
for k in range(5): chime(wt(27, "awake") - .2 + k * .1, sc[k + 2] * 2, .015, 2.5)
for k in range(14): clink(wt(28, "Freedom") + k * .07 + rng.uniform(0, .05), .016)
for k in range(24): chime(wt(28, "passion") + k * .14 + rng.uniform(0, .06), sc[rng.integers(0, 7)] * 4, .005, 6)
grind(S8, en(31) + .2, .02)
for k, f in enumerate([220, 277.18, 329.63, 440]): chime(B[32] + .2 + k * .12, f, .035, .9)
rumble(wt(33, "rolls") - .2, wt(33, "rolls") + 3.8, .05)
venv = np.convolve(np.abs(voice), np.ones(4800) / 4800, "same"); duck = 1 - .35 * np.clip(venv * 12, 0, 1)
mx = np.tanh((voice + (bed + out) * duck) * 1.1) * .9
st = (np.stack([mx, mx], 1) * 32767).astype(np.int16)
wv = wave.open("build/audio.wav", "wb"); wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes(st.tobytes()); wv.close()
print("audio", END)
