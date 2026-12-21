import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, "durations.json")))
INTRO = 2.5
GAPS = [1.3, 1.4, 1.4, 1.4, 1.6, 1.4, 1.0, 2.4, 1.8, 1.8]
OUTRO = 7.5
B = []
t = INTRO
for i, d in enumerate(D):
    B.append(t)
    t += d + (GAPS[i] if i < len(GAPS) else 0)
END = B[-1] + D[-1] + OUTRO
