import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, "durations.json")))
INTRO = 3.0
# pause after each line: ~1.5 s, a little longer where a chapter turns
GAPS = [1.8, 1.6, 2.6, 1.4, 1.6, 1.5, 2.6, 1.4, 1.5, 2.2,
        2.6, 1.4, 1.5, 1.5, 1.5, 1.6, 1.8, 1.6, 2.6, 1.5,
        1.5, 1.6, 1.6, 1.6, 1.8, 2.0, 1.5, 1.8, 2.6, 1.8,
        1.6, 2.0, 2.0]
OUTRO = 9.0
B = []
t = INTRO
for i, d in enumerate(D):
    B.append(t)
    t += d + (GAPS[i] if i < len(GAPS) else 0)
END = B[-1] + D[-1] + OUTRO
