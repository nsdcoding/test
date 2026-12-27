"""Line timing, caption chunks and char->time anchors -> web/tl.js"""
import json, re, subprocess
L = json.load(open("script.json")); D = json.load(open("durations.json"))
INTRO, OUTRO = 2.6, 7.5
GAP = {4: 1.5, 7: 1.4, 9: 1.3, 12: 1.4, 13: 2.0, 19: 1.4, 23: 1.5, 27: 1.4, 29: 1.4, 31: 1.0, 32: 2.0}
def speech(i):
    out = subprocess.run(["ffmpeg", "-i", f"audio/l{i:02d}.wav", "-af", "silencedetect=noise=-38dB:d=0.16", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    ss = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", out)]
    se = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", out)]
    sil = []; j = 0
    for a in ss:
        b = se[j] if j < len(se) else D[i]; j += 1; sil.append((a, b))
    segs, cur = [], 0.0
    for a, b in sil:
        if a > cur + 0.05: segs.append((cur, a))
        cur = b
    if D[i] > cur + 0.05: segs.append((cur, D[i]))
    return segs
def chunks(t):
    parts = re.findall(r"[^.?!]+[.?!]+", t + ("" if t[-1] in ".?!" else "."))
    out = []
    for p in parts:
        p = p.strip()
        if len(p) > 62 and ", " in p:
            cs = [m.start() for m in re.finditer(", ", p)]
            c = min(cs, key=lambda k: abs(k - len(p) / 2))
            out += [p[:c + 1], p[c + 2:]]
        else: out.append(p)
    return out
B, t = [], INTRO
caps, anchors, segs_all = [], [], []
for i, txt in enumerate(L):
    B.append(t); sg = speech(i); segs_all.append(sg)
    s0, s1 = sg[0][0], sg[-1][1]
    gaps = [(sg[k][1] + sg[k + 1][0]) / 2 for k in range(len(sg) - 1)]
    ch = chunks(txt); tot = sum(len(c) for c in ch); acc = 0; bounds = [s0]
    for c in ch[:-1]:
        acc += len(c); est = s0 + (s1 - s0) * acc / tot
        if gaps:
            g = min(gaps, key=lambda x: abs(x - est))
            if abs(g - est) < 0.7: est = g
        bounds.append(est)
    bounds.append(s1)
    pos, an = 0, []
    for k, c in enumerate(ch):
        caps.append([round(t + bounds[k], 3), round(t + bounds[k + 1], 3), c])
        p = txt.find(c[:12], pos); p = pos if p < 0 else p
        an.append([p, round(bounds[k], 3)]); pos = p + len(c)
    an.append([len(txt), round(s1, 3)])
    anchors.append(an)
    t += D[i] + GAP.get(i, 0.85)
END = round(t - GAP.get(len(L) - 1, 0.85) + OUTRO, 2)
json.dump({"B": B, "D": D, "L": L, "A": anchors, "S": segs_all, "caps": caps, "END": END}, open("web/tl.json", "w"))
open("web/tl.js", "w").write("window.TL=" + json.dumps({"B": B, "D": D, "L": L, "A": anchors, "S": segs_all, "caps": caps, "END": END}) + ";\n")
print("END", END); print([round(b, 1) for b in B])
