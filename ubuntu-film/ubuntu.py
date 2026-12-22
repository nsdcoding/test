"""Ubuntu - "I am because we are" as a single-shot motion film (manim).

People are orbs of light. Same engine as river-film / cave-film: every frame
is a pure function of the clock T, so the film renders in parallel chunks.
"""
import os
import numpy as np
from manim import *
from manim.utils.bezier import partial_bezier_points

from timeline import B, D, END

FW0 = 14.222
_Z = [1.0]   # current zoom, so that people stay visible from far away

# ------------------------------------------------------------------ helpers
def cl(x): return float(min(1.0, max(0.0, x)))
def sm(x): x = cl(x); return x * x * (3 - 2 * x)
def io(x): x = cl(x); return x * x * x * (x * (6 * x - 15) + 10)
def eout(x): x = cl(x); return 1 - (1 - x) ** 3
def ein(x): x = cl(x); return x * x
def seg(t, a, b): return cl((t - a) / (b - a)) if b > a else float(t >= a)
def env(t, a, b, fi=0.6, fo=0.6): return min(seg(t, a, a + fi), 1 - seg(t, b - fo, b))
def W(i, s): return B[i] + s
def p3(x, y): return np.array([x, y, 0.0])

def hexrgb(h):
    h = h.lstrip("#"); return np.array([int(h[k:k + 2], 16) / 255 for k in (0, 2, 4)])
def rgbhex(c):
    c = np.clip(c, 0, 1); return "#%02X%02X%02X" % tuple(int(round(v * 255)) for v in c)
def mix(a, b, k): return rgbhex(hexrgb(a) * (1 - k) + hexrgb(b) * k)

def keys(kv, t, ease=io):
    if t <= kv[0][0]:
        return kv[0][1]
    for (t0, v0), (t1, v1) in zip(kv, kv[1:]):
        if t <= t1:
            k = ease((t - t0) / (t1 - t0)) if t1 > t0 else 1
            if isinstance(v0, str):
                return mix(v0, v1, k)
            return np.asarray(v0, dtype=float) * (1 - k) + np.asarray(v1, dtype=float) * k
    return kv[-1][1]

def circle(z=0):
    c = Circle(radius=1, stroke_width=0, fill_opacity=1); c.set_z_index(z); return c

def place_circle(c, p, r, color, op):
    c.set_width(max(2 * r, 1e-4)); c.move_to(p); c.set_fill(color, op)

class Glow:
    def __init__(self, scene, z=10, rmax=4.5, core=1.0, gop=0.22, n=9):
        self.radii = [1] + list(np.geomspace(1.35, rmax, n))
        self.ops = [core] + [gop * 0.42] * n
        self.c = [circle(z - (0 if i == 0 else 1)) for i in range(len(self.radii))]
        scene.add(*self.c)

    def set(self, p, r, color, op, glowcolor=None):
        for i, c in enumerate(self.c):
            col = color if i == 0 or glowcolor is None else glowcolor
            place_circle(c, p, r * self.radii[i], col, op * self.ops[i])


# ------------------------------------------------------------- people
YOU = "#F2D9A6"
HUES = ["#D9A39A", "#A9BE8F", "#8FB8B4", "#A99BC4", "#D8B07A", "#9DB7D5", "#C98B6E", "#B7C79A", "#D4A5B8"]
CREAM = "#EDE6D3"

class Orb:
    """a person: a small luminous pearl with a soft halo"""
    def __init__(self, scene, z=10, halo=4.5, n=10, gop=0.2):
        self.glow = Glow(scene, z=z - 1, rmax=halo, core=0.0, gop=gop, n=n)
        self.body = circle(z)
        self.hi = circle(z + 1)
        self.rim = Circle(radius=1).set_z_index(z + 1)
        self.rim.set_fill(opacity=0)
        scene.add(self.body, self.hi, self.rim)

    def set(self, p, r, hue, op, t=0.0, ph=0.0, glow=1.0, halo_hue=None):
        br = 1 + 0.045 * np.sin(t * 1.7 + ph)
        r = r * br * (1 + 0.3 * max(0.0, np.log(_Z[0] / 5)))
        self.glow.set(p, r, hue, op * glow, halo_hue or hue)
        place_circle(self.body, p, r, hue, op * 0.95)
        place_circle(self.hi, p + p3(-0.28 * r, 0.3 * r), r * 0.45, mix(hue, "#FFFFFF", 0.55), op * 0.55)
        self.rim.set_width(max(2 * r, 1e-4)).move_to(p)
        self.rim.set_stroke(mix(hue, "#FFFFFF", 0.4), max(0.5, 26 * r) * 0.12, opacity=op * 0.6)

class Thread:
    """a soft curved thread of light between two people"""
    def __init__(self, scene, z=4, bend=0.18):
        self.m = VMobject().set_z_index(z)
        self.m.set_fill(opacity=0)
        self.bend = bend
        scene.add(self.m)

    def set(self, a, b, color, op, width, t=0.0, a0=0.0, a1=1.0, ph=0.0):
        if op <= 0.002 or a1 - a0 <= 0.002:
            self.m.set_stroke(opacity=0); return
        d = b - a
        n = p3(-d[1], d[0])
        wob = self.bend + 0.04 * np.sin(t * 0.9 + ph)
        pts = np.array([a, a + d / 3 + n * wob, a + 2 * d / 3 + n * wob, b])
        if a0 > 0 or a1 < 1:
            pts = partial_bezier_points(pts, a0, a1)
        self.m.set_points(pts)
        self.m.set_stroke(color, width, opacity=op)

class DotCloud:
    """a shape drawn as fine dots - so that doubt can dissolve it"""
    def __init__(self, scene, pts, z=3, r=0.035, seed=0):
        g = np.random.default_rng(seed)
        self.p = np.array(pts)
        self.v = g.normal(0, 1, (len(pts), 3)) * np.array([1, 1, 0])
        self.v = self.v / (np.linalg.norm(self.v, axis=1, keepdims=True) + 1e-9) * g.uniform(0.6, 2.2, (len(pts), 1))
        self.ph = g.uniform(0, 6.28, len(pts))
        self.r = r
        self.dots = [circle(z) for _ in pts]
        scene.add(*self.dots)

    def set(self, t, color, op, t_dis=1e9, dur=2.5, appear=1.0):
        k = max(0.0, t - t_dis)
        f = 1 - seg(k, 0.2, dur)
        for i, d in enumerate(self.dots):
            pos = self.p[i] + self.v[i] * (k * 0.9 + 0.4 * k * k) + p3(0, 0.25 * k * k)
            on = seg(appear * len(self.dots) - i, 0, 1)
            place_circle(d, pos, self.r * (1 - 0.5 * seg(k, 0, dur)), color, op * f * on * (0.75 + 0.25 * np.sin(t * 2 + self.ph[i])))

def sample_line(a, b, step=0.12):
    n = max(2, int(np.linalg.norm(b - a) / step))
    return [a + (b - a) * k for k in np.linspace(0, 1, n)]

def sample_circle(c, r, step=0.12, rx=1.0):
    n = max(8, int(TAU * r / step))
    return [c + p3(r * rx * np.cos(a), r * np.sin(a)) for a in np.linspace(0, TAU, n, endpoint=False)]


# ------------------------------------------------------------- layout of the second half
LR = np.random.default_rng(77)
G = p3(92, 0)                        # the gathering circle
D2 = p3(83.3, 0)                     # a small replay of Descartes' order
RING = [G + p3(2.9 * np.cos(a), 2.3 * np.sin(a)) for a in np.linspace(0, TAU, 7, endpoint=False) + 1.35]
PAR = p3(112.0, 0.3)                 # the one who held you
BABY = p3(112.55, -0.25)
M = p3(140.0, 0.0)                   # you, a meeting place
NEWB = p3(144.2, -2.6)               # someone becoming, because of you
TA, TB = B[14] + 7.8, B[16] + 0.6    # you travel through a life

from scipy.interpolate import PchipInterpolator
_PX = [(TA - 0.6, 112.55), (TA, 112.6), (B[15] + 0.3, 117.5), (B[15] + 1.3, 121.0), (B[15] + 2.5, 125.0),
       (B[15] + 3.95, 128.5), (B[15] + 5.0, 131.5), (B[15] + 6.35, 135.0), (TB, 140.0), (TB + 0.6, 140.0)]
_PI = PchipInterpolator([a for a, _ in _PX], [b for _, b in _PX])
def path_u(t): return cl((t - TA) / (TB - TA))
def path_pos(t):
    x = float(_PI(min(max(t, TA), TB)))
    v = (x - BABY[0]) / (M[0] - BABY[0])
    return p3(x, BABY[1] * (1 - v) + 0.6 * np.sin(3 * PI * v) * np.sin(PI * v))

MET_T = [B[15] + 0.3, B[15] + 1.3, B[15] + 2.5, B[15] + 3.95, B[15] + 5.0, B[15] + 6.35]
MET_KIND = ["dot", "dot", "dot", "habit", "phrase", "laugh"]
MET = [path_pos(tk) + p3(0.35, 1.75 * (1 if k % 2 == 0 else -1)) for k, tk in enumerate(MET_T)]
MET_HUE = ["#9DB7D5", "#C98B6E", "#A9BE8F", "#8FB8B4", "#A99BC4", "#E0B86E"]
Q = 5                                # the thread that will be pulled: the one who taught you to laugh
NEAR = []                            # people around the meeting place
for k in range(10):
    a = -1.25 + k * 0.43 + LR.uniform(-0.1, 0.1)
    if k >= 7:
        a = PI * 0.62 + (k - 7) * 0.4 + (PI * 0.3 if k == 9 else 0)
    r = LR.uniform(4.0, 7.0)
    NEAR.append(M + p3(r * np.cos(a), 0.8 * r * np.sin(a)))
NEAR = [p for p in NEAR if np.linalg.norm(p - NEWB) > 2.0]
LATE = [M + p3(2.6 * np.cos(a), 2.2 * np.sin(a)) for a in (0.9, 2.3, 3.7, 5.3)]   # new people, still becoming

# the community web
WEB = []
for i in range(10):
    for j in range(5):
        x = 165.5 + i * 3.35 + (1.6 if j % 2 else 0) + LR.uniform(-0.9, 0.9)
        y = -6.4 + j * 3.2 + LR.uniform(-0.8, 0.8)
        WEB.append(p3(x, y))
WC = p3(181, 0)
def nearest(p, pts, skip=()):
    best = min((k for k in range(len(pts)) if k not in skip), key=lambda k: np.linalg.norm(pts[k] - p))
    return best
WEB_E = [(i, j) for i in range(len(WEB)) for j in range(i + 1, len(WEB)) if np.linalg.norm(WEB[i] - WEB[j]) < 4.7]
I1 = nearest(p3(178.2, 0.2), WEB)
def nbrs(k): return [j for i, j in WEB_E if i == k] + [i for i, j in WEB_E if j == k]
I2 = max(nbrs(I1), key=lambda j: WEB[j][0] - 0.5 * abs(WEB[j][1] - WEB[I1][1]))
IMID = (WEB[I1] + WEB[I2]) / 2
HUM = nearest(p3(185.0, 2.5), WEB)
LIFT = nearest(p3(174.0, -3.5), WEB)
F1 = nearest(p3(189.5, -1.0), WEB, (I1, I2))
F2 = max(nbrs(F1), key=lambda j: WEB[j][0])
SHARE = nearest(p3(186.0, -4.8), WEB, (F1, F2))
S0, S1 = p3(206.0, 2.2), p3(201.4, 1.2)   # the stranger, before and after welcome
SE = sorted(range(len(WEB)), key=lambda k: np.linalg.norm(WEB[k] - S1))[:3]

# the commission: two wounded halves and a rift
TC = p3(232, 0)
CL = []
for side, cx in ((-1, 225.6), (1, 238.4)):
    pts = []
    while len(pts) < 10:
        q = p3(cx + LR.uniform(-3.3, 3.3), LR.uniform(-4.4, 4.4))
        if ((q[0] - cx) / 3.6) ** 2 + (q[1] / 4.6) ** 2 < 1 and all(np.linalg.norm(q - o) > 1.7 for o in pts):
            pts.append(q)
    CL.append(pts)
CL_E = []
for side in (0, 1):
    P = CL[side]
    CL_E += [(side, i, side, j) for i in range(10) for j in range(i + 1, 10) if np.linalg.norm(P[i] - P[j]) < 3.3]
STITCH = []
for y in (-3.4, -1.7, 0.0, 1.7, 3.4):
    a = nearest(p3(229.5, y), CL[0]); b = nearest(p3(234.5, y), CL[1])
    if (a, b) not in STITCH:
        STITCH.append((a, b))
TRING = [TC + p3(1.05 * np.cos(a), 1.05 * np.sin(a)) for a in np.linspace(0, TAU, 6, endpoint=False) + 0.5]
FOC = nearest(p3(230.0, 0.6), CL[0])
FOCP = CL[0][FOC]

# ------------------------------------------------------------- the camera
CAM = [  # (time, (cx, cy, width))
    (0, (0, 0.2, 7)), (W(0, 1.2), (0, 0.2, 8)), (W(0, 3.2), (0, 0.2, 14.5)),
    (B[2], (0, 0.2, 14)), (W(2, 3.2), (0, 0.2, 10.5)), (W(2, 5.4), (0, 0.2, 12)),
    (B[3] - 0.4, (17, 0.2, 17)), (W(3, 1.8), (34, 0.3, 12)), (B[4], (34, 0.1, 12.5)),
    (W(4, 5.0), (34, 0.0, 12)), (W(4, 9.0), (34, 0.0, 8.5)), (B[5] + 1.2, (34, 0.0, 9.5)),
    (W(5, 5.6), (34, 0.4, 16)), (B[6] + 0.3, (34, 0.4, 16)), (W(6, 3.4), (40, 0, 56)),
    (W(6, 10.5), (40, 0, 59)), (W(7, 0.6), (44, 0, 57)), (W(7, 4.8), (63, 0, 30)),
    (W(7, 7.5), (68, 0, 26)),
    (W(8, 0.6), (70, 0, 25)), (W(8, 3.0), (92, 0.3, 13)), (W(9, 0.5), (92, 0.2, 12)), (W(9, 5.2), (92, 0.2, 10.5)),
    (W(10, 0.4), (92, 0.2, 10.8)), (W(10, 2.4), (88.3, 0, 19)), (W(10, 12.6), (88.6, 0, 18.5)),
    (W(10, 13.6), (89, 0, 18)), (W(11, 2.2), (112.2, 0.15, 8.5)), (W(11, 6.0), (112.25, 0.1, 7.5)),
    (W(12, 2.0), (112.3, 0.05, 6.8)), (W(12, 7.4), (112.35, 0, 6.2)), (W(13, 1.8), (112.55, -0.25, 2.4)),
    (W(13, 4.0), (112.55, -0.25, 2.6)), (W(14, 0.6), (112.8, 0, 6.5)), (W(14, 7.4), (112.9, 0, 6.8)),
] + [(tt, (path_pos(tt)[0] + 1.1 * sm((tt - TA) / 2), 0.2 * path_pos(tt)[1], 6.8 + 4.2 * sm((tt - TA) / 2.5)))
     for tt in np.arange(TA, TB + 0.01, 0.5)] + [
    (W(16, 1.0), (139.8, 0, 11.5)), (W(16, 3.6), (130, 0, 34)), (W(16, 5.0), (130, 0, 34.5)),
    (W(17, 1.2), (138.5, 0, 17)), (W(17, 5.0), (138.5, 0, 17.5)), (W(18, 5.0), (138, 0, 22)),
    (W(18, 6.6), (141, 0, 23)), (W(19, 3.4), (180, 0, 31)), (W(20, 0.0), (180, 0, 30)),
    (W(20, 1.4), (IMID[0], IMID[1], 9)), (W(21, 2.5), (IMID[0], IMID[1], 9.5)), (W(21, 6.0), (IMID[0], IMID[1], 10.5)),
    (W(22, 1.0), (181, 0, 36)), (W(22, 8.6), (181, 0.3, 37)), (W(23, 1.6), (194.5, 0, 30)), (W(24, 10.2), (195, 0, 30.5)),
    (W(25, 2.0), (232, 0, 26)), (W(25, 11.4), (232, 0, 25)), (W(26, 1.0), (232, 0, 13)), (W(26, 7.2), (232, 0, 12.5)),
    (W(27, 1.5), (FOCP[0] + 0.3, FOCP[1], 6.2)), (W(27, 5.8), (FOCP[0] + 0.3, FOCP[1], 6.8)),
    (W(28, 3.2), (200, 0, 110)), (W(28, 6.4), (200, 0, 112)), (W(29, 2.4), (140, 0, 7)), (W(30, 3.0), (140, 0, 7.5)),
    (W(31, 0.4), (170, 0, 160)), (W(31, 7.0), (170, 0, 166)), (W(32, 2.2), (128, 0, 300)), (W(33, 0.4), (128, 0, 305)),
    (W(33, 4.8), (142.0, -1.2, 9)), (END, (141.8, -1.0, 13)),
]

def camera_state(t):
    cx, cy, lw = keys([(a, np.array([v[0], v[1], np.log(v[2])])) for a, v in CAM], t)
    w = np.exp(lw)
    c = p3(cx, cy) + 0.04 * p3(np.sin(t * 0.31), np.cos(t * 0.23)) * (w / 14)
    return c, float(w), float(w) / FW0

BG = [
    (0, "#0C0E15"), (B[3], "#0C0E15"), (W(3, 2.5), "#0B1018"), (B[6], "#0A0D13"),
    (W(6, 10), "#090B10"), (W(7, 0.5), "#0E0C10"), (W(7, 5), "#1A1210"), (END, "#1A1210"),
]

RNG = np.random.default_rng(21)


# =================================================================== SCENE
class Ubuntu(MovingCameraScene):
    def construct(self):
        T0 = float(os.environ.get("T0", 0))
        T1 = float(os.environ.get("T1", END))
        self.actors = []
        def A(f, box=None):
            self.actors.append((f, box))
        frame = self.camera.frame

        self.bg = Rectangle(width=1, height=1, stroke_width=0, fill_opacity=1).set_z_index(-100)
        self.add(self.bg)

        # ---------------- atmosphere: parallax dust + soft bokeh
        layers = []
        for (n, par, rmin, rmax, opmax, colors) in [
            (10, 0.10, 0.5, 1.8, 0.04, ["#C9A36A", "#C98B7E", "#7E9AA8"]),
            (50, 0.25, 0.010, 0.022, 0.32, [CREAM]),
            (36, 0.55, 0.015, 0.03, 0.35, [CREAM, "#CFE0DC"]),
        ]:
            soft = rmax > 0.3
            dots = [[circle(-90) for _ in range(4)] if soft else circle(-20) for _ in range(n)]
            for d in dots:
                self.add(*(d if soft else [d]))
            layers.append(dict(dots=dots, par=par, base=RNG.uniform(0, 1, (n, 2)), r=RNG.uniform(rmin, rmax, n),
                               op=RNG.uniform(0.3, 1, n) * opmax, ph=RNG.uniform(0, 6.28, n),
                               col=[colors[i % len(colors)] for i in range(n)],
                               drift=RNG.uniform(-0.004, 0.004, (n, 2)) + np.array([0, 0.003])))

        def atmos(t, cam):
            c, w, z = cam
            fh = w * 9 / 16
            for L in layers:
                Wb, Hb = w * 1.15, fh * 1.15
                for i, d in enumerate(L["dots"]):
                    u = (L["base"][i, 0] - c[0] * L["par"] / (FW0 * 1.15) + L["drift"][i, 0] * t) % 1
                    v = (L["base"][i, 1] - c[1] * L["par"] / (FW0 * 9 / 16 * 1.15) + L["drift"][i, 1] * t) % 1
                    edge = min(u, 1 - u, v, 1 - v) * 12
                    tw = 0.65 + 0.35 * np.sin(t * 0.9 + L["ph"][i])
                    pos = c + p3((u - 0.5) * Wb, (v - 0.5) * Hb)
                    o = L["op"][i] * tw * min(1, edge)
                    if isinstance(d, list):
                        for q, dd in enumerate(d):
                            place_circle(dd, pos, L["r"][i] * z * (1 - 0.22 * q), L["col"][i], o * 0.4)
                    else:
                        place_circle(d, pos, L["r"][i] * z, L["col"][i], o)
        A(atmos)

        # ======================= 0-2. who are you, without anyone else?
        Y = p3(0, 0)
        you = Orb(self, z=30, halo=6, n=32, gop=0.16)
        groups = {  # name: (radius, count, angle offset, removal time)
            "family": (2.0, 4, 0.5, W(1, 0.2)),
            "friends": (3.2, 6, 0.1, W(1, 1.4)),
            "teachers": (4.4, 3, 1.1, W(1, 2.8)),
        }
        people = []
        for gi, (g, (R, n, off, tr)) in enumerate(groups.items()):
            for k in range(n):
                ang = off + k * TAU / n + RNG.uniform(-0.25, 0.25)
                pos = p3(1.45 * R * np.cos(ang), 0.78 * R * np.sin(ang))
                o = Orb(self, z=20, halo=4, n=9, gop=0.18)
                th = Thread(self, z=5, bend=RNG.uniform(-0.15, 0.15))
                people.append(dict(o=o, th=th, pos=pos, hue=HUES[(gi * 3 + k) % len(HUES)], tr=tr, k=k,
                                   ph=RNG.uniform(0, 6), drift=RNG.normal(0, 1, 3) * np.array([1, 1, 0])))
        glyphs = []
        for k in range(11):
            m = VMobject().set_z_index(25); m.set_fill(opacity=0)
            shape = RNG.integers(0, 3)
            if shape == 0:
                pts = [p3(-0.09, -0.06), p3(-0.03, 0.08), p3(0.04, -0.05), p3(0.1, 0.07)]
            elif shape == 1:
                pts = [p3(-0.08, 0.05), p3(0.0, -0.08), p3(0.08, 0.05)]
            else:
                pts = [p3(-0.07, 0.0), p3(0.0, 0.08), p3(0.07, 0.0), p3(0.0, -0.08), p3(-0.05, -0.02)]
            m.set_points_smoothly(pts)
            glyphs.append((m, m.copy(), k * TAU / 11, RNG.uniform(1.0, 1.35), RNG.uniform(0, 6)))
            self.add(m)
        name_ring = Circle(radius=0.62).set_z_index(26); name_ring.set_fill(opacity=0)
        name_bead = circle(27)
        self.add(name_ring, name_bead)

        def rewind(t):
            """the others come back after 'maybe, it is impossible'"""
            return sm(seg(t, W(2, 3.9), W(2, 5.6)))

        def you_level(t):
            steps = [W(1, 0.2), W(1, 1.4), W(1, 2.8), W(1, 4.0), W(1, 5.8)]
            lv = 1.0 - 0.13 * sum(sm(seg(t, s, s + 0.7)) for s in steps)
            lv -= 0.2 * sm(seg(t, W(2, 0.3), W(2, 1.8)))
            lv -= 0.2 * sm(seg(t, W(2, 2.0), W(2, 3.5)))
            return lv + (1.0 - lv) * rewind(t)

        def region_a(t, cam):
            c, w, z = cam
            appear = sm(seg(t, 0.6, 2.4))
            lv = you_level(t)
            flick = 1 - 0.35 * env(t, W(2, 2.0), W(2, 4.0), 0.3, 0.4) * (0.5 + 0.5 * np.sin(t * 19))
            you.set(Y, 0.36 * (0.6 + 0.4 * lv), YOU, appear * max(lv, 0.08) * flick, t, 0.0, glow=0.6 + 0.6 * lv)
            net = sm(seg(t, W(0, 1.3), W(0, 3.4)))
            rw = rewind(t)
            for P in people:
                gone = sm(seg(t, P["tr"] + 0.05 * P["k"], P["tr"] + 0.9 + 0.05 * P["k"])) * (1 - rw)
                pos = P["pos"] + P["drift"] * 1.6 * gone + p3(0.05 * np.sin(t * 0.7 + P["ph"]), 0.05 * np.cos(t * 0.6 + P["ph"]))
                stg = net * seg(t, W(0, 1.3) + 0.12 * P["k"], W(0, 2.4) + 0.12 * P["k"])
                P["o"].set(pos, 0.2, P["hue"], stg * (1 - gone), t, P["ph"])
                brk = 1 - sm(seg(t, P["tr"], P["tr"] + 0.5)) * (1 - rw)
                P["th"].set(Y, pos, mix(P["hue"], YOU, 0.4), 0.55 * stg * brk, 2.2, t, 0, max(brk, 0.0), P["ph"])
            lang = net * (1 - sm(seg(t, W(1, 4.0), W(1, 4.9))) * (1 - rw))
            for m, base, a0, rr, ph in glyphs:
                ang = a0 + t * 0.25
                spread = 1 + 1.5 * sm(seg(t, W(1, 4.0), W(1, 5.0))) * (1 - rw)
                m.become(base).rotate(t * 0.3 + ph).move_to(Y + p3(rr * spread * 1.15 * np.cos(ang), rr * spread * 0.8 * np.sin(ang)))
                m.set_stroke(CREAM, 1.8, opacity=0.75 * lang)
            nm = net * (1 - sm(seg(t, W(1, 5.8), W(1, 6.6))) * (1 - rw))
            rr = 0.62 * (1 + 0.5 * sm(seg(t, W(1, 5.8), W(1, 6.6))) * (1 - rw))
            name_ring.set_width(2 * rr).move_to(Y).set_stroke(YOU, 1.4, opacity=0.6 * nm)
            place_circle(name_bead, Y + rr * p3(np.cos(t * 0.6), np.sin(t * 0.6)), 0.045, YOU, 0.9 * nm)
        A(region_a, (-14, 14, -10, 10))

        # ======================= 3-5. Descartes: the sealed mind
        DC = p3(34, 0)
        shell = Circle(radius=1.35).set_z_index(40); shell.set_fill(opacity=0)
        shell_fill = circle(28)
        shine = Arc(radius=1.18, start_angle=1.9, angle=0.9).set_z_index(41)
        self.add(shell, shine)
        mind = Orb(self, z=36, halo=3.2, n=26, gop=0.18)
        horizon = DotCloud(self, sample_line(p3(27.5, -2.2), p3(40.5, -2.2), 0.13), seed=1)
        tree_pts = sample_line(p3(38.6, -2.2), p3(38.6, -0.9), 0.1) + sample_circle(p3(38.6, -0.35), 0.6, 0.11)
        tree = DotCloud(self, tree_pts, seed=2)
        moon = DotCloud(self, sample_circle(p3(29.6, 2.4), 0.5, 0.1) + sample_circle(p3(29.6, 2.4), 0.25, 0.1), seed=3)
        body = DotCloud(self, sample_circle(DC, 2.0, 0.13, rx=0.72), seed=4)
        senses = [DashedLine(DC, q, dash_length=0.12, dashed_ratio=0.5).set_z_index(2) for q in
                  (p3(38.6, -0.35), p3(29.6, 2.4), p3(31, -2.2), p3(37, -2.2), p3(34, -2.2))]
        self.add(*senses)
        cogito = Text("cogito, ergo sum", font="Caladea", slant=ITALIC, color=CREAM).scale(0.32).set_z_index(45)
        cogito.move_to(DC + UP * 1.75)
        self.add(cogito)
        pulse = Circle(radius=1).set_z_index(39); pulse.set_fill(opacity=0)
        self.add(pulse)
        others = []
        for k in range(7):
            ang = k * TAU / 7 + 0.3
            pos = DC + p3(5.2 * np.cos(ang) * 1.25, 3.0 * np.sin(ang))
            others.append((Orb(self, z=20, halo=4, n=8, gop=0.16), pos, HUES[k % len(HUES)],
                           DashedLine(DC, pos, dash_length=0.1, dashed_ratio=0.4).set_z_index(3), k))
            self.add(others[-1][3])

        def descartes(t, cam):
            c, w, z = cam
            on = sm(seg(t, W(3, 0.4), W(3, 2.4)))
            grid_fade = 1 - 0.0 * sm(seg(t, W(6, 2), W(6, 4)))
            # the world, as the senses report it
            world = sm(seg(t, W(3, 2.0), W(3, 4.5)))
            horizon.set(t, "#9DB7D5", 0.7 * world, t_dis=W(4, 1.9))
            tree.set(t, "#A9BE8F", 0.8 * world, t_dis=W(4, 2.2))
            moon.set(t, "#E8E1D0", 0.8 * world, t_dis=W(4, 2.6))
            body.set(t, "#D9A39A", 0.55 * sm(seg(t, W(3, 3.5), W(3, 5.5))), t_dis=W(4, 3.4))
            for k, sl in enumerate(senses):
                doubt = seg(t, W(4, 0.4), W(4, 1.4))
                flick = (0.5 + 0.5 * np.sin(t * 23 + k * 2)) * doubt
                sl.set_stroke("#9DB7D5", 1.4, opacity=0.45 * world * (1 - doubt) + 0.3 * flick * (1 - seg(t, W(4, 1.4), W(4, 1.9))))
            shell.move_to(DC).set_stroke("#CFE0E8", 2.2, opacity=0.75 * on)
            glint = W(5, 4.3)
            ga = 1.9 + 5.5 * sm(seg(t, glint, glint + 1.2))
            shine.become(Arc(radius=1.18, start_angle=ga, angle=0.9, arc_center=DC)).set_z_index(41)
            shine.set_stroke("#FFFFFF", 2.6, opacity=0.45 * on + 0.4 * env(t, glint, glint + 1.4, 0.3, 0.5))
            cert = sm(seg(t, W(4, 8.2), W(4, 8.9)))
            mind.set(DC, 0.33 * (1 + 0.25 * cert), "#DDE6EE", on, t, 1.0, glow=0.7 + 0.8 * cert,
                     halo_hue="#BFD3E6")
            k = seg(t, W(4, 8.4), W(4, 9.8))
            pulse.set_width(max(0.1, 2 * 1.3 * eout(k))).move_to(DC)
            pulse.set_stroke("#FFFFFF", 2.4, opacity=0.8 * (1 - k) * (k > 0))
            cogito.set_opacity(env(t, W(4, 8.3), W(5, 3.0), 0.6, 0.8))
            for o, pos, hue, gaze, kk in others:
                ap = sm(seg(t, W(5, 5.6) + 0.12 * kk, W(5, 6.8) + 0.12 * kk))
                o.set(pos, 0.24, hue, ap * 0.8 * (1 - sm(seg(t, W(6, 1.5), W(6, 3.2)))), t, kk)
                g = sm(seg(t, W(5, 6.0), W(5, 7.2)))
                end = DC + (pos - DC) / np.linalg.norm(pos - DC) * 1.35
                gaze.put_start_and_end_on(DC, end)
                gaze.set_stroke("#DDE6EE", 1.4, opacity=0.5 * g * (1 - sm(seg(t, W(6, 1.5), W(6, 3.0)))))
        A(descartes, (22, 46, -9, 9))

        # ======================= 6-7. a world of sealed bubbles ... and Ubuntu
        cells = []
        for row in range(-4, 5):
            for col in range(0, 17):
                x = 14 + col * 3.25 + (1.6 if row % 2 else 0)
                y = row * 2.85
                if abs(x - DC[0]) < 1.0 and abs(y) < 1.0:
                    continue
                cells.append(dict(pos=p3(x, y) + p3(*RNG.uniform(-0.25, 0.25, 2)), hue=HUES[RNG.integers(0, len(HUES))],
                                  ph=RNG.uniform(0, 6.28), shell=Circle(radius=1).set_z_index(15), arcs=None,
                                  orb=Orb(self, z=12, halo=2.6, n=4, gop=0.22), d=0.0))
        for C in cells:
            C["shell"].set_fill(opacity=0)
            C["d"] = np.linalg.norm(C["pos"] - DC)
            C["shards"] = [Arc(radius=0.95, start_angle=a, angle=1.1).set_z_index(15) for a in np.linspace(0, TAU, 5, endpoint=False)]
            self.add(C["shell"], *C["shards"])
        bonds = []
        for i, Ci in enumerate(cells):
            for j, Cj in enumerate(cells):
                if j <= i:
                    continue
                if np.linalg.norm(Ci["pos"] - Cj["pos"]) < 3.7:
                    bonds.append((Ci, Cj, Thread(self, z=8, bend=RNG.uniform(-0.12, 0.12)), RNG.uniform(0, 6)))
        dawn = Glow(self, z=-50, rmax=30, core=0.0, gop=0.12, n=24)
        EAST = p3(78, 0)

        def city(t, cam):
            c, w, z = cam
            for C in cells:
                ap = sm(seg(t, W(6, 1.6) + C["d"] * 0.09, W(6, 2.8) + C["d"] * 0.09))
                if ap <= 0:
                    C["orb"].set(C["pos"], 0.01, C["hue"], 0, t)
                    C["shell"].set_stroke(opacity=0)
                    for s in C["shards"]:
                        s.set_stroke(opacity=0)
                    continue
                indep = env(t, W(6, 6.3), W(6, 7.6), 0.2, 0.5) * (0.5 + 0.5 * np.sin(t * 6 + C["ph"] * 3))
                selfm = env(t, W(6, 7.6), W(6, 9.2), 0.4, 0.6)
                sep = sm(seg(t, W(6, 9.2), W(6, 10.4))) * (1 - sm(seg(t, W(7, 1.0), W(7, 6.5))))
                pos = C["pos"] + (C["pos"] - p3(40, 0)) * 0.05 * sep
                # Ubuntu arrives from the east: shells crack, neighbours connect
                crack_t = W(7, 3.0) + max(0.0, (EAST[0] - C["pos"][0])) * 0.065
                cr = seg(t, crack_t, crack_t + 1.4)
                br = 0.75 + 0.25 * np.sin(t * 0.8 + C["ph"]) + 0.6 * indep + 0.5 * selfm + 0.6 * cr
                C["orb"].set(pos, 0.24, C["hue"], ap * min(1.0, 0.55 + 0.3 * br), t, C["ph"], glow=br)
                C["shell"].set_width(1.9).move_to(pos)
                C["shell"].set_stroke("#BFD3E6", 1.6 * z ** 0.5, opacity=0.6 * ap * (1 - seg(cr, 0, 0.05)) * (1 + 0.6 * sep))
                for q, s in enumerate(C["shards"]):
                    if cr <= 0.0:
                        s.set_stroke(opacity=0); continue
                    a = q * TAU / 5
                    out = p3(np.cos(a + 0.55), np.sin(a + 0.55))
                    s.become(Arc(radius=0.95, start_angle=a + 0.15 * cr, angle=1.1 * (1 - 0.4 * cr),
                                 arc_center=pos + out * 1.6 * eout(cr) + p3(0, -0.8 * cr * cr))).set_z_index(15)
                    s.set_stroke("#BFD3E6", 1.6 * z ** 0.5, opacity=0.6 * (1 - cr))
            for Ci, Cj, th, ph in bonds:
                tc = max(W(7, 3.0) + max(0.0, EAST[0] - Ci["pos"][0]) * 0.065, W(7, 3.0) + max(0.0, EAST[0] - Cj["pos"][0]) * 0.065) + 0.8
                a = sm(seg(t, tc, tc + 1.2))
                th.set(Ci["pos"], Cj["pos"], mix(Ci["hue"], Cj["hue"], 0.5), 0.5 * a, 1.8 * z ** 0.5, t, 0, a, ph)
            dawn.set(EAST, 1.0, "#E8B97A", sm(seg(t, W(7, 0.0), W(7, 4.0))) * (1 - 0.8 * sm(seg(t, W(8, 0.5), W(9, 2.0)))), "#D89A5E")
        A(city, (8, 112, -34, 34))

        # =========================================================== second half
        def ZS(z): return z ** 0.8

        # ======================= 8-10. a person is a person through other people
        center = Orb(self, z=30, halo=4.5, n=16, gop=0.12)
        ring = [Orb(self, z=22, halo=4, n=10, gop=0.18) for _ in RING]
        RH = ["#D9A39A", "#A9BE8F", "#8FB8B4", "#A99BC4", "#D8B07A", "#9DB7D5", "#C98B6E"]
        rth = [Thread(self, z=6, bend=0.08) for _ in RING]
        cth = [Thread(self, z=6, bend=-0.1) for _ in RING]
        zulu = Text("umuntu ngumuntu ngabantu", font="Caladea", slant=ITALIC, color=CREAM).scale(0.36).set_z_index(45)
        zulu.move_to(G + DOWN * 3.55)
        self.add(zulu)
        gpulse = Circle(radius=1).set_z_index(29); gpulse.set_fill(opacity=0); self.add(gpulse)
        gm = [(circle(33), LR.uniform(0, TAU), LR.uniform(0.9, 2.4), k % 7, LR.uniform(0, 1)) for k in range(42)]
        for c_ in gm:
            self.add(c_[0])
        dshell = Circle(radius=0.78).set_z_index(25); dshell.set_fill(opacity=0); self.add(dshell)
        dmind = Orb(self, z=24, halo=3, n=14, gop=0.18)
        dpulse = Circle(radius=1).set_z_index(26); dpulse.set_fill(opacity=0); self.add(dpulse)
        dothers = []
        for k in range(4):
            a = 0.6 + k * TAU / 4
            pos = D2 + p3(2.1 * np.cos(a), 1.8 * np.sin(a))
            gz = DashedLine(D2 + (pos - D2) / np.linalg.norm(pos - D2) * 0.8, pos - (pos - D2) / np.linalg.norm(pos - D2) * 0.3,
                            dash_length=0.09, dashed_ratio=0.45).set_z_index(3)
            self.add(gz)
            dothers.append((Orb(self, z=20, halo=3.2, n=8, gop=0.16), pos, HUES[(k * 2 + 1) % 9], gz))

        def gather(t, cam):
            c, w, z = cam
            zs = ZS(z)
            c_on = sm(seg(t, W(8, 0.5), W(8, 1.8)))
            grow = []
            for k, P in enumerate(RING):
                ap = sm(seg(t, W(8, 2.9) + 0.18 * k, W(8, 3.7) + 0.18 * k))
                g = sm(seg(t, W(8, 3.3) + 0.2 * k, W(8, 4.2) + 0.2 * k))
                grow.append(g)
                first = env(t, W(10, 7.9) + 0.15 * k, W(10, 9.6) + 0.15 * k, 0.3, 0.9)
                ring[k].set(P, 0.22, RH[k], ap, t, k * 0.9, glow=1.0 + 0.9 * first)
                rth[k].set(P, G, mix(RH[k], YOU, 0.4), 0.5 * ap, 1.8 * zs, t, 0, g, k)
                cl_ = sm(seg(t, W(9, 3.3) + 0.12 * k, W(9, 4.2) + 0.12 * k))
                Pn = RING[(k + 1) % 7]
                cth[k].set(P, Pn, mix(RH[k], RH[(k + 1) % 7], 0.5), 0.45 * cl_, 1.6 * zs, t, 0, cl_, k + 3)
            level = 0.38 + 0.62 * float(np.mean(grow))
            dis = sm(seg(t, W(10, 6.4), W(10, 7.4)))
            ref = sm(seg(t, W(10, 10.9), W(10, 12.9)))
            alive = 1 - dis * (1 - ref)
            pu = env(t, W(9, 3.9), W(9, 6.0), 0.3, 1.2)
            center.set(G, 0.3 * (0.75 + 0.25 * level) * (0.5 + 0.5 * alive), YOU, c_on * level * max(alive, 0.0), t, 0.3,
                       glow=0.55 + 0.4 * level + 0.35 * pu)
            k = seg(t, W(9, 3.9), W(9, 5.6))
            gpulse.set_width(max(0.1, 2 * (0.4 + 3.4 * eout(k)))).move_to(G)
            gpulse.set_stroke(YOU, 2.0 * zs, opacity=0.55 * (1 - k) * (k > 0))
            for i, (m, a, r, rk, ph) in enumerate(gm):
                u1 = seg(t, W(10, 6.4), W(10, 8.0))
                p1 = G + p3(r * np.cos(a + 0.2 * t), 0.8 * r * np.sin(a + 0.2 * t)) * eout(u1)
                o1 = env(t, W(10, 6.4), W(10, 8.3), 0.2, 0.9) * 0.8
                st = W(10, 10.8) + 0.045 * i
                u2 = seg(t, st, st + 1.3)
                src = RING[rk]
                p2 = src + (G - src) * io(u2) + p3(0, 0.25 * np.sin(PI * u2) * (1 if i % 2 else -1))
                o2 = (u2 > 0) * (u2 < 1) * 0.9
                if o2 > 0:
                    place_circle(m, p2, 0.04, mix(RH[rk], YOU, 0.5), o2)
                else:
                    place_circle(m, p1, 0.035, YOU, o1)
            zulu.set_opacity(0.85 * env(t, W(8, 2.6), W(9, 0.8), 0.9, 0.9))
            # Descartes' order, replayed small
            dap = sm(seg(t, W(10, 2.3), W(10, 3.3))) * (1 - sm(seg(t, W(10, 13.2), W(10, 14.6))))
            first = env(t, W(10, 3.9), W(10, 5.4), 0.3, 0.8)
            dshell.move_to(D2).set_stroke("#CFE0E8", 1.8 * zs, opacity=0.7 * dap)
            dmind.set(D2, 0.24 * (1 + 0.25 * first), "#DDE6EE", dap, t, 2.0, glow=0.8 + 0.8 * first, halo_hue="#BFD3E6")
            kk = seg(t, W(10, 4.0), W(10, 5.2))
            dpulse.set_width(max(0.1, 1.6 * eout(kk) + 0.1)).move_to(D2)
            dpulse.set_stroke("#FFFFFF", 1.8 * zs, opacity=0.7 * (1 - kk) * (kk > 0) * dap)
            for j, (o, pos, hue, gz) in enumerate(dothers):
                ap = sm(seg(t, W(10, 5.7) + 0.3 * j, W(10, 6.5) + 0.3 * j)) * dap
                o.set(pos, 0.18, hue, ap * 0.8, t, j)
                gz.set_stroke("#DDE6EE", 1.2 * zs, opacity=0.45 * ap)
        A(gather, (76, 100, -7, 7))

        # ======================= 11-18. a life: held, fed, spoken to, named ... a meeting place
        PARH = "#D8B07A"
        par = Orb(self, z=28, halo=3.2, n=12, gop=0.09)
        cradle = Glow(self, z=26, rmax=2.2, core=0.0, gop=0.05, n=12)
        you2 = Orb(self, z=34, halo=4.2, n=14, gop=0.12)
        feed = [circle(35) for _ in range(9)]
        self.add(*feed)
        speech = [Arc(radius=0.5, angle=1.0).set_z_index(27) for _ in range(6)]
        for a_ in speech:
            a_.set_fill(opacity=0)
        self.add(*speech)
        glyph2 = []
        for k in range(7):
            m = VMobject().set_z_index(36); m.set_fill(opacity=0)
            sh = k % 3
            if sh == 0:
                pts = [p3(-0.09, -0.06), p3(-0.03, 0.08), p3(0.04, -0.05), p3(0.1, 0.07)]
            elif sh == 1:
                pts = [p3(-0.08, 0.05), p3(0.0, -0.08), p3(0.08, 0.05)]
            else:
                pts = [p3(-0.07, 0.0), p3(0.0, 0.08), p3(0.07, 0.0), p3(0.0, -0.08), p3(-0.05, -0.02)]
            m.set_points_smoothly(pts)
            glyph2.append((m, m.copy(), k * TAU / 7, LR.uniform(0, 6)))
            self.add(m)
        ITXT = Text("I", font="Caladea", slant=ITALIC, color="#3A2A1A").scale(0.11).set_z_index(38)
        self.add(ITXT)
        nring2 = Circle(radius=1).set_z_index(33); nring2.set_fill(opacity=0)
        nbead2 = circle(36)
        self.add(nring2, nbead2)
        kpulse = [Circle(radius=1).set_z_index(30) for _ in range(2)]
        for kp in kpulse:
            kp.set_fill(opacity=0)
        self.add(*kpulse)
        lrip = [Circle(radius=1).set_z_index(30) for _ in range(4)]
        for kp in lrip:
            kp.set_fill(opacity=0)
        self.add(*lrip)
        met = [Orb(self, z=20, halo=4, n=9, gop=0.18) for _ in MET]
        near = [Orb(self, z=20, halo=4, n=8, gop=0.18) for _ in NEAR]
        late = [Orb(self, z=20, halo=4, n=8, gop=0.18) for _ in LATE]
        NEARH = [HUES[(k * 4 + 2) % 9] for k in range(len(NEAR))]
        LATEH = ["#C9B27E", "#9FC2B0", "#C7A0B9", "#A8B6D8"]
        th_par = Thread(self, z=7, bend=0.12)
        th_met = [Thread(self, z=7, bend=LR.uniform(-0.15, 0.15)) for _ in MET]
        th_near = [Thread(self, z=7, bend=LR.uniform(-0.15, 0.15)) for _ in NEAR]
        th_late = [Thread(self, z=7, bend=LR.uniform(-0.2, 0.2)) for _ in LATE]
        th_q2 = Thread(self, z=7, bend=0.1)
        # what each person leaves in you
        SAT = [("#56607A", B[14] + 3.6, 1.55, 0.9, 0.0, "fear"), ("#E8A0A8", B[14] + 6.0, 1.9, -0.7, 2.0, "kind")]
        for k, tk in enumerate(MET_T):
            SAT.append((MET_HUE[k], tk + 0.5, 1.7 + 0.22 * (k % 3), (1.4 if MET_KIND[k] == "habit" else 0.8) * (1 if k % 2 else -1),
                        k * 1.3, MET_KIND[k]))
        satc = [(circle(37), circle(36)) for _ in SAT]
        for a_, b_ in satc:
            self.add(a_, b_)
        sat_glyph = VMobject().set_z_index(37); sat_glyph.set_fill(opacity=0)
        sat_glyph_base = VMobject().set_points_smoothly([p3(-0.07, 0.0), p3(0.0, 0.07), p3(0.07, 0.0), p3(0.0, -0.07)])
        self.add(sat_glyph)

        def you_r(t):
            return (0.12 + 0.03 * sm(seg(t, W(12, 0.4), W(12, 2.4))) + 0.07 * sm(seg(t, W(14, 0.0), W(14, 7.5)))
                    + 0.08 * sm(seg(t, TA, TB)))

        def you_pos(t):
            if t < TA:
                return BABY + p3(0.03 * np.sin(t * 0.8), 0.03 * np.cos(t * 0.7))
            p = path_pos(t)
            lb = env(t, W(15, 6.2), W(15, 7.6), 0.2, 0.4)
            return p + p3(0, 0.12 * lb * abs(np.sin(t * 9)))

        def pulled(t):
            return sm(seg(t, W(17, 0.4), W(17, 1.7))) * (1 - sm(seg(t, W(18, 0.6), W(18, 2.2))))

        def you_hue(t):
            hs = sm(seg(t, W(17, 1.6), W(17, 3.4))) * (1 - sm(seg(t, W(18, 0.8), W(18, 2.4))))
            h = mix(YOU, "#A9C4C8", 0.6 * hs)
            bc = sm(seg(t, W(18, 3.0), W(18, 4.6)))
            if bc > 0:
                h = mix(h, "#B7D0A8", 0.16 * bc * (0.5 + 0.5 * np.sin(t * 0.55)))
                h = mix(h, "#E0A9B6", 0.14 * bc * (0.5 + 0.5 * np.sin(t * 0.41 + 2)))
            return h

        def q_pos(t):
            d = MET[Q] - M
            return MET[Q] + d / np.linalg.norm(d) * 3.0 * pulled(t)

        def life(t, cam):
            c, w, z = cam
            zs = ZS(z)
            pa = sm(seg(t, W(10, 14.0), W(11, 1.5)))
            yp = you_pos(t)
            yr = you_r(t)
            yap = sm(seg(t, W(11, 4.7), W(11, 5.9)))
            held = yap * (1 - sm(seg(t, TA, TA + 3.0)))
            par.set(PAR, 0.42, PARH, pa, t, 0.5, glow=0.9 + 0.4 * held)
            cradle.set((PAR + yp) / 2, 0.7, "#E8C08A", 0.9 * held, "#E8C08A")
            meet = env(t, W(16, 1.6), W(16, 4.2), 0.5, 1.2)
            flick = 1 - 0.3 * env(t, W(14, 3.4), W(14, 4.4), 0.2, 0.4) * (0.5 + 0.5 * np.sin(t * 21))
            you2.set(yp, yr, you_hue(t), yap * flick, t, 0.0, glow=0.9 + 0.6 * meet)
            # fed
            for i, m in enumerate(feed):
                u = seg(t, W(12, 0.3) + 0.17 * i, W(12, 1.2) + 0.17 * i)
                pos = PAR + (yp - PAR) * eout(u) + p3(0, 0.12 * np.sin(PI * u))
                place_circle(m, pos, 0.03, "#F4D9A8", 0.9 * (u > 0) * (u < 1))
            # spoken to, again and again
            ang = np.arctan2(*(yp - PAR)[[1, 0]])
            for j, a_ in enumerate(speech):
                u = seg(t, W(12, 2.1) + 0.62 * j, W(12, 3.5) + 0.62 * j)
                a_.become(Arc(radius=0.48 + 0.32 * u, start_angle=ang - 0.45, angle=0.9, arc_center=PAR)).set_z_index(27)
                a_.set_stroke(CREAM, 1.5 * zs, opacity=0.7 * (1 - u) * (u > 0))
            # ... until the sounds became words; then they go inside
            inside = sm(seg(t, W(13, 2.3), W(13, 3.8)))
            gl = (1 - sm(seg(t, TA - 0.5, TA + 1.0)))
            for k, (m, base, a0, ph) in enumerate(glyph2):
                ap = sm(seg(t, W(12, 5.2) + 0.25 * k, W(12, 6.0) + 0.25 * k))
                rr = yr * (2.4 - 1.9 * inside) + 0.05 * np.sin(t + ph)
                a = a0 + t * (0.5 + 0.4 * inside)
                m.become(base).scale(0.45 * (1 - 0.45 * inside)).rotate(t * 0.4 + ph).move_to(yp + p3(rr * np.cos(a), rr * np.sin(a)))
                m.set_stroke("#5A4630" if inside > 0.5 else CREAM, 1.3 * zs * (1 - 0.5 * inside), opacity=0.8 * ap * gl)
            ITXT.move_to(yp + p3(0.004, -0.004)).set_opacity(0.85 * env(t, W(13, 1.4), W(14, 0.3), 0.6, 0.8))
            # a name, a fear, a kindness
            u = seg(t, W(14, 0.8), W(14, 1.9))
            nr = (0.6 * (1 - eout(u)) + 2.0 * yr * eout(u))
            npos = PAR + (yp - PAR) * eout(u)
            non = (u > 0) * (0.7 * (1 - 0.5 * sm(seg(t, TA, TA + 2))))
            nring2.set_width(2 * nr).move_to(npos).set_stroke(YOU, 1.2 * zs, opacity=0.6 * non)
            place_circle(nbead2, npos + nr * p3(np.cos(t * 0.9), np.sin(t * 0.9)), 0.03 + 0.1 * yr, YOU, 0.9 * non)
            for i, kp in enumerate(kpulse):
                a0, cen, r0, r1 = (W(14, 5.0), PAR, 0.3, 1.0) if i == 0 else (W(14, 6.4), yp, yr, 1.4)
                uu = seg(t, a0, a0 + 1.1)
                kp.set_width(max(0.05, 2 * (r0 + (r1 - r0) * eout(uu)))).move_to(cen)
                kp.set_stroke("#E8A0A8", 2.2 * zs, opacity=0.75 * (1 - uu) * (uu > 0))
            # people met along the way
            for k, P in enumerate(MET):
                tk = MET_T[k]
                ap = sm(seg(t, tk - 2.8, tk - 1.6))
                pos = q_pos(t) if k == Q else P
                lg = env(t, tk - 0.3, tk + 1.2, 0.2, 0.8)
                met[k].set(pos + p3(0.05 * np.sin(t * 0.6 + k), 0.05 * np.cos(t * 0.5 + k)), 0.21, MET_HUE[k], ap, t, k,
                           glow=1 + 0.8 * lg)
                g = sm(seg(t, tk - 0.2, tk + 0.8))
                op = 0.42 * ap
                if k == Q:
                    pl = pulled(t)
                    if pl > 0.02:
                        th_met[k].set(pos, yp, mix(MET_HUE[k], YOU, 0.4), op * (1 - pl), 1.6 * zs, t, 0, 0.45 * (1 - pl), k)
                        th_q2.set(pos, yp, mix(MET_HUE[k], YOU, 0.4), op * (1 - pl), 1.6 * zs, t, 1 - 0.45 * (1 - pl), 1, k)
                        continue
                    th_q2.set(pos, yp, CREAM, 0, 1)
                th_met[k].set(pos, yp, mix(MET_HUE[k], YOU, 0.4), op, 1.6 * zs, t, 0, g, k)
            for j, kp in enumerate(lrip):
                cen = MET[Q] if j < 2 else yp
                uu = seg(t, MET_T[Q] - 0.2 + 0.4 * (j % 2), MET_T[Q] + 0.9 + 0.4 * (j % 2))
                kp.set_width(max(0.05, 2 * (0.25 + 0.7 * eout(uu)))).move_to(cen)
                kp.set_stroke(MET_HUE[Q], 1.6 * zs, opacity=0.7 * (1 - uu) * (uu > 0))
            th_par.set(PAR, yp, mix(PARH, YOU, 0.4), (0.25 + 0.3 * sm(seg(t, W(13, 3.4), W(13, 5.2)))) * yap, 1.6 * zs, t, 0, 1, 0.2)
            # what they leave in you
            for i, (hue, tj, rf, sp, ph, kind) in enumerate(SAT):
                core, soft = satc[i]
                if kind == "fear":
                    src = PAR
                elif kind == "kind":
                    src = PAR
                else:
                    src = q_pos(t) if i - 2 == Q else MET[i - 2]
                orbit = yp + p3(yr * rf * np.cos(ph + sp * t), yr * rf * 0.85 * np.sin(ph + sp * t))
                u = seg(t, tj - 0.9, tj)
                pos = src + (orbit - src) * eout(u)
                if kind == "laugh":
                    pl = pulled(t)
                    pos = pos + (q_pos(t) - pos) * pl
                vis = (u > 0) * 1.0
                rr = 0.025 + 0.06 * yr
                if kind == "phrase":
                    sat_glyph.become(sat_glyph_base).scale(0.3 + yr).rotate(t).move_to(pos)
                    sat_glyph.set_stroke(hue, 1.4 * zs, opacity=0.9 * vis)
                    place_circle(core, pos, 1e-3, hue, 0); place_circle(soft, pos, 1e-3, hue, 0)
                    continue
                place_circle(core, pos, rr, mix(hue, "#FFFFFF", 0.2), 0.95 * vis)
                place_circle(soft, pos, rr * 2.6, hue, 0.22 * vis)
            # a meeting place of many
            for k, P in enumerate(NEAR):
                ap = sm(seg(t, W(16, 0.8) + 0.12 * k, W(16, 1.8) + 0.12 * k))
                near[k].set(P + p3(0.05 * np.sin(t * 0.5 + k), 0.04 * np.cos(t * 0.6 + k)), 0.21, NEARH[k], ap, t, k + 2)
                g = sm(seg(t, W(16, 1.6) + 0.1 * k, W(16, 2.6) + 0.1 * k))
                th_near[k].set(yp, P, mix(NEARH[k], YOU, 0.4), 0.42 * ap, 1.6 * zs, t, 0, g, k)
            for k, P in enumerate(LATE):
                ap = sm(seg(t, W(18, 3.0) + 0.55 * k, W(18, 4.0) + 0.55 * k))
                late[k].set(P, 0.17, LATEH[k], ap, t, k + 5)
                g = sm(seg(t, W(18, 3.4) + 0.55 * k, W(18, 4.4) + 0.55 * k))
                th_late[k].set(yp, P, mix(LATEH[k], YOU, 0.4), 0.42 * ap, 1.5 * zs, t, 0, g, k)
        A(life, (100, 156, -14, 14))

        # ======================= 19-24. a way to live: the web
        webo = [Orb(self, z=18, halo=4, n=8, gop=0.18) for _ in WEB]
        WH = [HUES[LR.integers(0, 9)] for _ in WEB]
        WPH = LR.uniform(0, 6.28, len(WEB))
        web_t = [Thread(self, z=6, bend=LR.uniform(-0.12, 0.12)) for _ in WEB_E]
        braid = [VMobject().set_z_index(9) for _ in range(2)]
        for b_ in braid:
            b_.set_fill(opacity=0)
        self.add(*braid)
        smote = circle(20); self.add(smote)
        stranger = Orb(self, z=19, halo=4.4, n=10, gop=0.18)
        sdots = [circle(8) for _ in range(16)]
        self.add(*sdots)
        sth = [Thread(self, z=6, bend=0.1) for _ in SE]
        fa, fb, ff = Thread(self, z=6, bend=0.1), Thread(self, z=6, bend=0.1), Thread(self, z=6, bend=0.1)
        fflash = Glow(self, z=12, rmax=3, core=0.0, gop=0.3, n=10)
        SH_N = [j if i == SHARE else i for i, j in WEB_E if SHARE in (i, j)]
        shm = [circle(21) for _ in range(2 * len(SH_N))]
        self.add(*shm)
        shp = Circle(radius=1).set_z_index(9); shp.set_fill(opacity=0); self.add(shp)
        dH = [np.linalg.norm(p - WEB[HUM]) for p in WEB]
        dL = [np.linalg.norm(p - WEB[LIFT]) for p in WEB]
        nbI = {j for i, j in WEB_E if i in (I1, I2)} | {i for i, j in WEB_E if j in (I1, I2)}

        def web_state(k, t):
            """radius factor, brightness, lift, hue for web orb k"""
            ap = sm(seg(t, W(18, 6.0) + (WEB[k][0] - 160) * 0.06, W(18, 7.4) + (WEB[k][0] - 160) * 0.06))
            rec = 1 - sm(seg(t, W(21, 1.2), W(21, 3.6)))
            s = 0.0
            if k == I2:
                s = sm(seg(t, W(20, 2.3), W(20, 3.3))) * rec
            elif k == I1:
                s = sm(seg(t, W(20, 3.8), W(20, 4.6))) * rec
            elif k in nbI:
                s = 0.3 * sm(seg(t, W(20, 4.2), W(20, 5.2))) * rec
            hue = mix(WH[k], "#5E6A80", 0.6 * s)
            lum = 1 - 0.6 * s
            rf = 1 - 0.22 * s
            small = sm(seg(t, W(22, 3.1) + 0.09 * dH[k], W(22, 3.9) + 0.09 * dH[k]))
            if k == HUM:
                small = max(small, sm(seg(t, W(22, 1.0), W(22, 2.3))))
            up = sm(seg(t, W(22, 6.6) + 0.07 * dL[k], W(22, 7.6) + 0.07 * dL[k]))
            if k == LIFT:
                up = max(up, sm(seg(t, W(22, 5.3), W(22, 6.2))))
            small *= 1 - up
            up *= 1 - 0.75 * sm(seg(t, W(23, 0.0), W(23, 3.0)))
            rf *= 1 - 0.42 * small + 0.15 * up
            lum *= 1 - 0.55 * small + 0.4 * up
            share = 0.0
            if k == SHARE:
                share = sm(seg(t, W(24, 3.5), W(24, 4.2))) * (1 - 0.5 * sm(seg(t, W(25, 0), W(25, 3))))
            elif k in SH_N:
                share = 0.6 * env(t, W(24, 4.6), W(24, 10.0), 0.6, 2.0)
            lum *= 1 + 0.5 * share
            return ap, rf, lum, 0.35 * up, hue

        def web(t, cam):
            c, w, z = cam
            zs = ZS(z)
            ST = [web_state(k, t) for k in range(len(WEB))]
            PP = [WEB[k] + p3(0.05 * np.sin(t * 0.5 + WPH[k]), ST[k][3] + 0.05 * np.cos(t * 0.45 + WPH[k])) for k in range(len(WEB))]
            for k, o in enumerate(webo):
                ap, rf, lum, dy, hue = ST[k]
                o.set(PP[k], 0.22 * rf, hue, ap * min(1.0, 0.8 * lum), t, WPH[k], glow=lum)
            for e, (i, j) in enumerate(WEB_E):
                if (i, j) == (min(F1, F2), max(F1, F2)):
                    web_t[e].set(PP[i], PP[j], CREAM, 0, 1)
                    continue
                a = min(ST[i][0], ST[j][0])
                g = sm(seg(t, W(18, 6.6) + (max(WEB[i][0], WEB[j][0]) - 160) * 0.06, W(18, 7.8) + (max(WEB[i][0], WEB[j][0]) - 160) * 0.06))
                web_t[e].set(PP[i], PP[j], mix(WH[i], WH[j], 0.5), 0.42 * a * min(ST[i][2], ST[j][2], 1.2), 1.6 * zs, t, 0, g, e)
            # suffering travels along the thread
            u = seg(t, W(20, 2.9), W(20, 3.9))
            place_circle(smote, PP[I2] + (PP[I1] - PP[I2]) * io(u), 0.07, "#7D8CA8", 0.85 * (u > 0) * (u < 1))
            # bound up: two strands braid around the thread
            bg_ = sm(seg(t, W(21, 3.9), W(21, 5.6)))
            a_, b_ = PP[I1], PP[I2]
            d = b_ - a_
            n = p3(-d[1], d[0]) / (np.linalg.norm(d) + 1e-9)
            for q, st in enumerate(braid):
                if bg_ <= 0.01:
                    st.set_stroke(opacity=0); continue
                ss = np.linspace(0, bg_, 40)
                pts = [a_ + d * s_ + n * 0.16 * np.sin(PI * s_) * np.sin(3 * TAU * s_ + q * PI + t * 1.2) for s_ in ss]
                st.set_points_smoothly(pts)
                st.set_stroke("#EBC787", 1.7 * zs, opacity=0.8 * (1 - 0.5 * sm(seg(t, W(22, 0.5), W(22, 3.0)))))
            # the stranger
            sap = sm(seg(t, W(23, 0.3), W(23, 1.6)))
            sp_ = S0 + (S1 - S0) * sm(seg(t, W(24, 0.5), W(24, 2.6))) + p3(0.05 * np.sin(t * 0.7), 0.05 * np.cos(t * 0.6))
            stranger.set(sp_, 0.22, "#B9A6E0", sap, t, 1.1)
            e0 = PP[SE[0]]
            dg = sm(seg(t, W(23, 4.8), W(23, 6.4)))
            wl = sm(seg(t, W(24, 0.35), W(24, 1.3)))
            for q, m in enumerate(sdots):
                s_ = (q + 0.5) / len(sdots)
                place_circle(m, e0 + (sp_ - e0) * s_, 0.035, CREAM, 0.7 * seg(dg * len(sdots) - q, 0, 1) * (1 - wl))
            for q, th in enumerate(sth):
                g = wl if q == 0 else sm(seg(t, W(24, 1.1) + 0.4 * q, W(24, 2.2) + 0.4 * q))
                th.set(PP[SE[q]], sp_, mix(WH[SE[q]], "#B9A6E0", 0.5), 0.45 * g, 1.6 * zs, t, 0, max(g, 0.0), q)
            # forgiveness: a broken thread rejoins
            fg = sm(seg(t, W(24, 1.9), W(24, 2.6)))
            fap = min(ST[F1][0], ST[F2][0])
            if fg < 1:
                fa.set(PP[F1], PP[F2], "#8FA0B8", 0.38 * fap, 1.5 * zs, t, 0, 0.36 + 0.14 * fg, 7)
                fb.set(PP[F1], PP[F2], "#8FA0B8", 0.38 * fap, 1.5 * zs, t, 0.64 - 0.14 * fg, 1, 7)
                ff.set(PP[F1], PP[F2], CREAM, 0, 1)
            else:
                fa.set(PP[F1], PP[F2], CREAM, 0, 1); fb.set(PP[F1], PP[F2], CREAM, 0, 1)
                ff.set(PP[F1], PP[F2], mix(WH[F1], WH[F2], 0.5), 0.45, 1.6 * zs, t, 0, 1, 7)
            fflash.set((PP[F1] + PP[F2]) / 2, 0.15, "#F2D9A6", env(t, W(24, 2.4), W(24, 3.6), 0.2, 0.9), "#F2D9A6")
            # sharing: light goes out, and comes back
            for q, j in enumerate(SH_N):
                u1 = seg(t, W(24, 3.8) + 0.1 * q, W(24, 4.8) + 0.1 * q)
                place_circle(shm[2 * q], PP[SHARE] + (PP[j] - PP[SHARE]) * eout(u1), 0.05, "#F4D9A8", 0.9 * (u1 > 0) * (u1 < 1))
                u2 = seg(t, W(24, 7.3) + 0.1 * q, W(24, 8.3) + 0.1 * q)
                place_circle(shm[2 * q + 1], PP[j] + (PP[SHARE] - PP[j]) * io(u2), 0.045, "#F4D9A8", 0.8 * (u2 > 0) * (u2 < 1))
            u = seg(t, W(24, 8.5), W(24, 10.5))
            shp.set_width(max(0.1, 2 * (0.3 + 9 * eout(u)))).move_to(PP[SHARE])
            shp.set_stroke("#F4D9A8", 1.8 * zs, opacity=0.5 * (1 - u) * (u > 0))
        A(web, (158, 214, -12, 12))

        # ======================= 25-27. a wounded people heal together; each light its own colour
        clo = [[Orb(self, z=18, halo=4, n=8, gop=0.18) for _ in CL[s]] for s in (0, 1)]
        CH = [[HUES[LR.integers(0, 9)] for _ in CL[s]] for s in (0, 1)]
        CPH = LR.uniform(0, 6.28, 20)
        cl_t = [Thread(self, z=6, bend=LR.uniform(-0.12, 0.12)) for _ in CL_E]
        stitch = [(Thread(self, z=7, bend=0.06), Thread(self, z=7, bend=0.06)) for _ in STITCH]
        ys = np.linspace(-7.5, 7.5, 26)
        jit = LR.uniform(-0.28, 0.28, 26)
        rift = VMobject().set_z_index(2)
        self.add(rift)
        rift_edge = [VMobject().set_z_index(3) for _ in range(2)]
        for r_ in rift_edge:
            r_.set_fill(opacity=0)
        self.add(*rift_edge)
        trc = [Orb(self, z=19, halo=3.5, n=8, gop=0.18) for _ in TRING]
        TRH = ["#D9A39A", "#8FB8B4", "#D8B07A", "#A99BC4", "#A9BE8F", "#9DB7D5"]
        TSRC = [CL[0][nearest(p3(229, y), CL[0])] if k % 2 == 0 else CL[1][nearest(p3(235, y), CL[1])]
                for k, y in enumerate([2.5, 2.5, 0, 0, -2.5, -2.5])]
        heart = Glow(self, z=8, rmax=4.2, core=0.0, gop=0.1, n=14)
        FN = [(0, j) for j in range(10) if j != FOC and np.linalg.norm(CL[0][j] - FOCP) < 4.2] + [(2, k) for k in range(6)]
        fglow = [Glow(self, z=17, rmax=4.5, core=0.0, gop=0.2, n=10) for _ in FN]
        fmote = [circle(21) for _ in FN]
        self.add(*fmote)

        def cl_pos(s, i, t):
            heal = sm(seg(t, W(25, 8.5), W(25, 11.8)))
            return CL[s][i] + p3((0.8 if s == 0 else -0.8) * heal + 0.05 * np.sin(t * 0.5 + CPH[s * 10 + i]),
                                 0.05 * np.cos(t * 0.45 + CPH[s * 10 + i]))

        def trc_pos(k, t):
            u = sm(seg(t, W(25, 3.9) + 0.15 * k, W(25, 5.9) + 0.15 * k))
            heal = sm(seg(t, W(25, 8.5), W(25, 11.8)))
            return TSRC[k] + (TRING[k] - TSRC[k]) * u + p3(0, 0.03 * np.sin(t + k)), u

        def commission(t, cam):
            c, w, z = cam
            zs = ZS(z)
            ap = sm(seg(t, W(24, 9.0), W(25, 1.0)))
            heal = sm(seg(t, W(25, 8.5), W(25, 11.8)))
            wound = 1 - heal
            erase = env(t, W(26, 0.6), W(26, 3.4), 1.0, 1.0)
            own = sm(seg(t, W(26, 3.8), W(26, 5.0)))
            alone = env(t, W(27, 0.4), W(27, 3.2), 0.8, 0.6)
            PP = {}
            for s in (0, 1):
                for i, o in enumerate(clo[s]):
                    p = cl_pos(s, i, t)
                    PP[(s, i)] = p
                    hue = mix(CH[s][i], "#D9D2C4", 0.85 * erase)
                    lum = (0.72 + 0.28 * heal) * (1 + 0.25 * own)
                    if (s, i) != (0, FOC):
                        lum *= 1 - 0.6 * alone
                    else:
                        lum *= 1 - 0.3 * alone
                    o.set(p, 0.22, hue, ap * min(1.0, 0.85 * lum), t, CPH[s * 10 + i], glow=lum)
            for e, (s, i, s2, j) in enumerate(CL_E):
                cl_t[e].set(PP[(s, i)], PP[(s2, j)], mix(CH[s][i], CH[s2][j], 0.5), 0.4 * ap * (1 - 0.6 * alone), 1.6 * zs, t, 0, 1, e)
            for k, (a, b) in enumerate(STITCH):
                pa_, pb_ = PP[(0, a)], PP[(1, b)]
                st = sm(seg(t, W(25, 7.8) + 0.45 * k, W(25, 8.9) + 0.45 * k))
                col = mix("#8FA0B8", mix(CH[0][a], CH[1][b], 0.5), st)
                L1, L2 = stitch[k]
                if st < 0.999:
                    L1.set(pa_, pb_, col, 0.38 * ap, 1.5 * zs, t, 0, 0.3 + 0.2 * st, k)
                    L2.set(pa_, pb_, col, 0.38 * ap, 1.5 * zs, t, 0.7 - 0.2 * st, 1, k)
                else:
                    L1.set(pa_, pb_, col, 0.45 * ap, 1.6 * zs, t, 0, 1, k)
                    L2.set(pa_, pb_, col, 0, 1)
            # the rift
            xm = TC[0]
            narrow = 1 - 0.75 * heal
            left = [p3(xm - 0.38 * narrow + jit[q] * narrow, y) for q, y in enumerate(ys)]
            right = [p3(xm + 0.38 * narrow + jit[q] * narrow, y) for q, y in enumerate(ys)]
            rift.set_points_as_corners(left + right[::-1] + [left[0]])
            ro = ap * wound * (1 - sm(seg(t, W(25, 11.0), W(25, 12.5))))
            rift.set_fill("#07060A", 0.6 * ro).set_stroke(width=0)
            for q, edge in enumerate(rift_edge):
                edge.set_points_as_corners(left if q == 0 else right)
                edge.set_stroke("#8A93A8", 1.2 * zs, opacity=0.4 * ro * (1 + 0.5 * env(t, W(25, 0.3), W(25, 3.5), 0.6, 0.8)))
            # the commission gathers in the gap
            for k, o in enumerate(trc):
                p, u = trc_pos(k, t)
                o.set(p, 0.15, mix(TRH[k], "#D9D2C4", 0.85 * erase), ap * seg(t, W(25, 3.7), W(25, 4.3)), t, k, glow=1 + 0.5 * u)
                PP[(2, k)] = p
            heart.set(TC, 0.5, "#E8B97A", 0.8 * sm(seg(t, W(25, 5.5), W(25, 7.5))) * (1 - 0.5 * sm(seg(t, W(26, 6.0), W(27, 1.0)))), "#E8B97A")
            # its glow is made of every light around it
            for q, (s, i) in enumerate(FN):
                src = PP[(s, i)]
                kq = sm(seg(t, W(27, 3.3) + 0.15 * q, W(27, 4.4) + 0.15 * q))
                hue = TRH[i] if s == 2 else CH[s][i]
                dvec = (src - FOCP) / (np.linalg.norm(src - FOCP) + 1e-9)
                fglow[q].set(PP[(0, FOC)] + dvec * 0.12, 0.24, hue, 0.3 * kq * (1 - 0.6 * sm(seg(t, W(28, 1.0), W(28, 4.0)))), hue)
                u = seg(t, W(27, 3.1) + 0.15 * q, W(27, 4.2) + 0.15 * q)
                place_circle(fmote[q], src + (PP[(0, FOC)] - src) * io(u), 0.045, hue, 0.9 * (u > 0) * (u < 1))
        A(commission, (216, 250, -10, 10))

        # ======================= 28. a world that keeps telling us to stand alone
        BAND = []
        for i, x in enumerate(np.arange(147, 257, 6.2)):
            for j, y in enumerate(np.arange(-30, 31, 5.4)):
                q = p3(x + (3.1 if j % 2 else 0) + LR.uniform(-1.7, 1.7), y + LR.uniform(-1.4, 1.4))
                if ((q[0] - 203) / 60) ** 2 + (q[1] / 12.5) ** 2 < 1:
                    continue
                BAND.append(q)
        bando = [Orb(self, z=12, halo=2.6, n=3, gop=0.22) for _ in BAND]
        bandsh = [Circle(radius=1).set_z_index(14) for _ in BAND]
        for s_ in bandsh:
            s_.set_fill(opacity=0)
        self.add(*bandsh)
        BH = [HUES[LR.integers(0, 9)] for _ in BAND]
        BPH = LR.uniform(0, 6.28, len(BAND))
        def dseg(q):
            x = min(max(q[0], 170), 236)
            return np.linalg.norm(q - p3(x, 0))
        BD = [dseg(q) for q in BAND]
        BMAX = max(BD)
        band_e = [(i, j) for i in range(len(BAND)) for j in range(i + 1, len(BAND)) if np.linalg.norm(BAND[i] - BAND[j]) < 7.0]
        band_t = [Thread(self, z=8, bend=LR.uniform(-0.1, 0.1)) for _ in band_e]

        def band(t, cam):
            c, w, z = cam
            zs = ZS(z)
            if t < W(28, 0) - 0.5:
                for k in range(len(BAND)):
                    bando[k].set(BAND[k], 0.01, CREAM, 0, t)
                    bandsh[k].set_stroke(opacity=0)
                for th in band_t:
                    th.set(BAND[0], BAND[1], CREAM, 0, 1)
                return
            CR = []
            for k, q in enumerate(BAND):
                ap = sm(seg(t, W(28, 0.2) + (BMAX - BD[k]) * 0.05, W(28, 1.4) + (BMAX - BD[k]) * 0.05))
                cr = seg(t, W(28, 3.0) + BD[k] * 0.06, W(28, 4.4) + BD[k] * 0.06)
                CR.append(cr)
                bando[k].set(q, 0.26, BH[k], ap * (0.6 + 0.4 * cr), t, BPH[k], glow=0.8 + 0.6 * cr)
                bandsh[k].set_width(2.2 * (1 + 0.6 * eout(cr))).move_to(q)
                bandsh[k].set_stroke("#BFD3E6", 1.6 * zs, opacity=0.6 * ap * (1 - cr))
            for e, (i, j) in enumerate(band_e):
                a = sm(seg(t, W(28, 4.0) + max(BD[i], BD[j]) * 0.06, W(28, 5.2) + max(BD[i], BD[j]) * 0.06))
                band_t[e].set(BAND[i], BAND[j], mix(BH[i], BH[j], 0.5), 0.45 * a, 1.6 * zs, t, 0, a, e)
        A(band, (140, 266, -34, 34))

        # ======================= 29-33. who are you? a long list of names.
        NAMES = [P["pos"] for P in people[:4]] + [PAR] + list(MET) + list(NEAR) + list(LATE) + list(RING) + \
            [WEB[k] for k in range(len(WEB)) if k % 2 == 0] + [S1] + [CL[0][k] for k in range(0, 10, 2)] + \
            [CL[1][k] for k in range(1, 10, 3)] + [P["pos"] for P in people[4:]]
        ND = [np.linalg.norm(p - M) for p in NAMES]
        fin_t = [Thread(self, z=5, bend=LR.uniform(-0.1, 0.1)) for _ in NAMES]
        FL = {  # who flares when they are named
            "raised": ([P["pos"] for P in people[:4]] + [PAR], B[31] + 0.0, "#F2D9A6"),
            "hurt": ([MET[Q]], B[31] + 2.0, "#9FB3D9"),
            "healed": ([WEB[F1], WEB[F2], WEB[I2]], B[31] + 3.4, "#E8A0A8"),
            "kind": ([S1], B[31] + 5.2, "#C8B6EA"),
        }
        flares = {k: [Glow(self, z=40, rmax=5, core=0.0, gop=0.3, n=12) for _ in v[0]] for k, v in FL.items()}
        wave = Circle(radius=1).set_z_index(4); wave.set_fill(opacity=0); self.add(wave)
        newb = Orb(self, z=33, halo=5, n=20, gop=0.17)
        newth = Thread(self, z=9, bend=0.15)

        def finale(t, cam):
            c, w, z = cam
            zs = ZS(z)
            if t < W(30, 2.0):
                for th in fin_t:
                    th.set(M, M, CREAM, 0, 1)
                for k, gl_ in flares.items():
                    for g_ in gl_:
                        g_.set(M, 0.01, CREAM, 0)
                place_circle(wave.set_stroke(opacity=0), M, 0.1, CREAM, 0)
                newb.set(NEWB, 0.01, CREAM, 0, t); newth.set(M, NEWB, CREAM, 0, 1)
                return
            yp = M
            sync = env(t, W(32, 0.6), W(32, 2.8), 0.3, 1.6)
            for k, p in enumerate(NAMES):
                st = W(30, 3.1) + 0.01 * ND[k]
                g = sm(seg(t, st, st + 0.7 + 0.006 * ND[k]))
                th = fin_t[k]
                th.set(yp, p, mix(YOU, "#E8C08A", 0.3), (0.3 + 0.25 * sync) * g * (1 - 0.35 * sm(seg(t, W(33, 3.0), END))),
                       1.4 * zs, t, 0, g, k)
            for name, (pts, t0, col) in FL.items():
                for g_, p in zip(flares[name], pts):
                    g_.set(p, 0.28 * max(1.0, z ** 0.35), col, env(t, t0, t0 + 2.2, 0.3, 1.2), col)
            u = seg(t, W(32, 0.6), W(32, 3.6))
            wave.set_width(max(0.1, 2 * (1 + 170 * eout(u)))).move_to(M)
            wave.set_stroke("#F2D9A6", 2.4 * zs, opacity=0.4 * (1 - u) * (u > 0))
            # someone becoming, because of you
            fl = sm(seg(t, W(33, 2.2), W(33, 4.0)))
            fg = sm(seg(t, W(33, 5.0), W(33, 6.8)))
            ng = sm(seg(t, W(33, 4.2), W(33, 5.3)))
            newb.set(NEWB, 0.055 + 0.08 * fg, "#F0CFA0", (0.35 * fl * (0.7 + 0.3 * np.sin(t * 7))) * (1 - fg) + fg, t, 1.7,
                     glow=0.6 + 0.8 * fg)
            newth.set(yp, NEWB, mix(YOU, "#F0CFA0", 0.5), 0.6 * ng, 1.7 * zs, t, 0, ng, 3)
        A(finale)

        # ---------------- master clock
        state = {"t": T0}

        def master(_m, dt, force=False):
            state["t"] += dt
            t = state["t"]
            cam = camera_state(t)
            c, w, z = cam
            _Z[0] = z
            frame.set_width(w)
            frame.move_to(c)
            self.bg.stretch_to_fit_width(w * 1.2).stretch_to_fit_height(w * 9 / 16 * 1.2).move_to(c)
            self.bg.set_fill(keys(BG, t, sm), 1)
            hw, hh = w * 0.56, w * 9 / 32 * 1.12
            for f, box in self.actors:
                if box is not None and not force and (box[1] < c[0] - hw or box[0] > c[0] + hw or
                                                      box[3] < c[1] - hh or box[2] > c[1] + hh):
                    continue
                f(t, cam)
            # draw only what can be seen
            vis = []
            for m in self.mobjects:
                if isinstance(m, VMobject) and not m.submobjects:
                    if len(m.points) == 0:
                        continue
                    op = m.fill_rgbas[:, 3].max() if len(m.fill_rgbas) else 0
                    if m.stroke_width > 0 and len(m.stroke_rgbas):
                        op = max(op, m.stroke_rgbas[:, 3].max())
                    if op < 0.004:
                        continue
                    lo = m.points.min(0); hi = m.points.max(0)
                    pad = m.stroke_width * 0.01
                    if hi[0] + pad < c[0] - hw or lo[0] - pad > c[0] + hw or hi[1] + pad < c[1] - hh or lo[1] - pad > c[1] + hh:
                        continue
                vis.append(m)
            self.moving_mobjects = vis

        clock = Mobject()
        clock.add_updater(master)
        frame.add_updater(lambda m, dt: None)
        self.add(frame, clock)
        master(clock, 0, force=True)
        if os.environ.get("STILL"):
            self.wait(1 / config.frame_rate)
        else:
            self.wait(T1 - T0)
