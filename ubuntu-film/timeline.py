import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, "durations.json")))
INTRO = 4.0
GAPS = [2.6, 2.6, 4.4, 2.4, 2.8, 2.6, 4.6, 2.4, 2.6, 4.6,
        2.4, 2.4, 2.6, 2.6, 2.8, 2.4, 4.6, 2.4, 2.6, 2.8,
        2.8, 2.8, 3.0, 2.6, 4.6, 2.8, 2.6, 3.0, 3.6]
OUTRO = 10.0
B = []
t = INTRO
for i, d in enumerate(D):
    B.append(t)
    t += d + (GAPS[i] if i < len(GAPS) else 0)
END = B[-1] + D[-1] + OUTRO
