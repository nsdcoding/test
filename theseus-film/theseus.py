"""The Ship of Theseus - a single-shot motion film (manim).

A ship rebuilt plank by plank, and a self rebuilt piece by piece. Same engine as river-film / cave-film: every frame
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


# ------------------------------------------------------------- the ship
L = 2.4
def y_top(x):
    u = x / L
    return 0.30 * u * u + (0.30 if x > 0 else 0.14) * u ** 6
def depth(x):
    return 1.0 * max(0.0, 1 - (x / L) ** 2) ** 0.6

SPLIT = [[-L, -1.2, 0.0, 1.2, L], [-L, -0.7, 0.5, 1.7, L]]
LP, LC = [], []          # local polygon of each plank (relative to its centre), and its centre
for r in range(4):
    sp = SPLIT[r % 2]
    for c in range(4):
        x0, x1 = sp[c], sp[c + 1]
        xs = np.linspace(x0, x1, 9)
        f0, f1 = r / 4, (r + 1) / 4
        top = [p3(x, y_top(x) - f0 * depth(x)) for x in xs]
        bot = [p3(x, y_top(x) - f1 * depth(x)) for x in xs[::-1]]
        pts = np.array(top + bot)
        cen = pts.mean(0)
        pts = cen + (pts - cen) * np.array([0.965, 0.9, 1])
        LP.append(pts - cen); LC.append(cen)
NPL = len(LP)
HULL = np.array([p3(x, y_top(x)) for x in np.linspace(-L, L, 40)] +
                [p3(x, y_top(x) - depth(x)) for x in np.linspace(L, -L, 40)])

def rot(v, a):
    c, s = np.cos(a), np.sin(a)
    return np.stack([v[..., 0] * c - v[..., 1] * s, v[..., 0] * s + v[..., 1] * c, v[..., 2] * 0], -1)

OLDC, ROT, NEW, NEWER = "#C69560", "#5A4639", "#EADFC6", "#F6E2B0"
SEAM = "#22190F"
PR = np.random.default_rng(3)
ORDER = list(PR.permutation(NPL))            # the order planks are replaced
RANK = {k: i for i, k in enumerate(ORDER)}
ROTF = PR.uniform(0.55, 1.0, NPL)            # how badly each plank rots
HAR = p3(24, 0)
SHIPB = p3(33.6, 0)
FLOAT = []
while len(FLOAT) < NPL:
    q = p3(PR.uniform(25.6, 31.8), PR.uniform(-2.9, -1.55))
    if all(np.linalg.norm(q - o) > 0.75 for o in FLOAT):
        FLOAT.append(q)
FROT = PR.uniform(-0.35, 0.35, NPL)
YC = p3(61, 9.0)                             # you, among the stars
VER = [YC] + [p3(61 + 5.2 * k, 9.0 - 0.18 * k) for k in range(1, 7)]
VHUE = [YOU, "#E8C9A0", "#D9B3A8", "#BFC7A8", "#A9C4C8", "#C9B6D8", "#E9D2B0"]

# when each plank is replaced: the first two on the words, then faster and faster
def _rt():
    ts = [B[3] + 2.8]
    a, b = B[3] + 6.0, B[4] + 3.6
    for i in range(1, NPL):
        u = (i - 1) / (NPL - 2)
        ts.append(a + (b - a) * (1 - (1 - u) ** 1.6))
    return ts
TR = _rt()                                   # TR[i] = time the i-th plank in ORDER leaves

def shipA_x(t):
    return float(keys([(0, -2.0), (B[1] + 0.3, -2.0), (B[1] + 7.9, 24.0), (B[11] + 1.0, 24.0),
                       (B[15] + 8.0, 104.0), (B[16] + 3.3, 110.6), (END, 123.0)], t, ease=sm))

def shipA_pose(t):
    x = shipA_x(t)
    docked = 1 - 0.6 * env(t, B[1] + 8.5, B[11] + 1.0, 1.5, 1.0)
    return p3(x, -0.45 + 0.05 * docked * np.sin(t * 1.3)), 0.03 * docked * np.sin(t * 0.9 + 0.4)

def shipB_pose(t):
    return SHIPB + p3(0, -0.45 + 0.03 * np.sin(t * 1.2 + 2)), 0.015 * np.sin(t * 0.8 + 1)

def slot(k, pose):
    P, a = pose
    return P + rot(LC[k], a), a


# ------------------------------------------------------------- camera
CAM = [
    (0, (-1.2, 0.5, 9.5)), (B[0] + 3.6, (-0.8, 0.5, 11.5)),
    (B[1] + 0.3, (-0.5, 0.5, 12)), (B[1] + 4.0, (12, 0.6, 13)), (B[1] + 8.2, (22.6, 0.7, 15)),
    (B[2] + 4.5, (23.6, 0.6, 15.5)), (B[3] + 1.5, (24.2, 0.2, 10.5)), (B[4] + 4.4, (24.4, 0.2, 10)),
    (B[5] + 0.5, (24.2, 0.4, 11.5)), (B[6] + 0.8, (24, 0.3, 10)), (B[7] + 0.6, (24, -0.4, 12)),
    (B[8] + 0.3, (24.5, -0.4, 12.5)), (B[8] + 4.5, (27.5, -0.5, 15.5)), (B[9] + 5.8, (29, 0.0, 19)),
    (B[10] + 3.5, (28.8, 0.4, 22.5)), (B[11] + 0.5, (28.8, 0.5, 23)), (B[11] + 4.2, (58.5, 8.6, 15)),
    (B[12] + 1.0, (61, 9.0, 9.5)), (B[12] + 8.0, (61, 9.1, 11.5)), (B[13] + 1.5, (58.6, 9.4, 12)),
    (B[13] + 8.0, (59.2, 9.3, 12)), (B[14] + 1.0, (61, 9.0, 10.5)), (B[14] + 4.6, (61.4, 9.0, 11)),
    (B[14] + 9.6, (72, 8.7, 19)), (B[15] + 1.6, (77, 8.6, 22)), (B[15] + 8.0, (78.5, 8.6, 23)),
    (B[16] + 0.4, (82, 8.0, 23)), (B[16] + 3.4, (108.4, 0.8, 15)), (B[17] + 2.6, (111.5, 0.7, 13.5)),
    (B[17] + 4.4, (112.5, 0.9, 14.5)), (END - 1.0, (98, 3.0, 84)), (END, (98, 3.0, 85)),
]

YA0, YA1, YPER = B[2] + 0.3, B[2] + 5.0, 0.94
def sky_light(t):
    """(day, moon): how much the racing sun lights the world, and how deep the moonlit night is"""
    if not (YA0 < t < YA1):
        return 0.0, 0.0
    k = (t - YA0) / YPER
    f = k % 1
    e = env(t, YA0, YA1, 0.35, 0.5)
    lift = np.sin(PI * f) ** 0.6 * e
    return (lift, 0.0) if int(k) % 2 == 0 else (0.0, lift)

def camera_state(t):
    cx, cy, lw = keys([(a, np.array([v[0], v[1], np.log(v[2])])) for a, v in CAM], t)
    w = float(np.exp(lw))
    c = p3(cx, cy) + 0.04 * p3(np.sin(t * 0.31), np.cos(t * 0.23)) * (w / 14)
    return c, w, w / FW0

BG = [(0, "#0A1020"), (B[11], "#0A1122"), (B[11] + 4, "#080C1C"), (B[16], "#0A0E1E"),
      (B[17] + 1.0, "#1A1626"), (END - 3, "#2A1E26"), (END, "#2C1F26")]
SEA = [(0, "#0E1C2E"), (B[17], "#0E1C2E"), (END - 3, "#2A2230"), (END, "#2C2330")]
RNG = np.random.default_rng(11)


# =================================================================== SCENE
class Theseus(MovingCameraScene):
    def construct(self):
        T0 = float(os.environ.get("T0", 0))
        T1 = float(os.environ.get("T1", END))
        self.actors = []
        def A(f, box=None):
            self.actors.append((f, box))
        frame = self.camera.frame
        self.bg = Rectangle(width=1, height=1, stroke_width=0, fill_opacity=1).set_z_index(-100)
        self.add(self.bg)

        # ---------------- stars and drifting dust
        layers = []
        for (n, par, rmin, rmax, opmax, colors) in [
            (10, 0.08, 0.5, 1.8, 0.035, ["#7E9AA8", "#C9A36A", "#8E86B8"]),
            (70, 0.12, 0.008, 0.02, 0.6, [CREAM, "#CFE0EC"]),
            (30, 0.45, 0.014, 0.028, 0.3, [CREAM]),
        ]:
            soft = rmax > 0.3
            dots = [[circle(-90) for _ in range(4)] if soft else circle(-20) for _ in range(n)]
            for d in dots:
                self.add(*(d if soft else [d]))
            layers.append(dict(dots=dots, par=par, base=RNG.uniform(0, 1, (n, 2)), r=RNG.uniform(rmin, rmax, n),
                               op=RNG.uniform(0.3, 1, n) * opmax, ph=RNG.uniform(0, 6.28, n),
                               col=[colors[i % len(colors)] for i in range(n)],
                               drift=RNG.uniform(-0.003, 0.003, (n, 2))))

        def atmos(t, cam):
            c, w, z = cam
            for L_ in layers:
                Wb, Hb = w * 1.15, w * 9 / 16 * 1.15
                for i, d in enumerate(L_["dots"]):
                    u = (L_["base"][i, 0] - c[0] * L_["par"] / (FW0 * 1.15) + L_["drift"][i, 0] * t) % 1
                    v = (L_["base"][i, 1] - c[1] * L_["par"] / (FW0 * 9 / 16 * 1.15) + L_["drift"][i, 1] * t) % 1
                    pos = c + p3((u - 0.5) * Wb, (v - 0.5) * Hb)
                    edge = min(u, 1 - u, v, 1 - v) * 12
                    under = 1.0 if isinstance(d, list) else sm((pos[1] + 0.9) / 0.6)   # no stars under the sea line
                    o = (1 - sky_light(t)[0]) * L_["op"][i] * (0.65 + 0.35 * np.sin(t * 0.9 + L_["ph"][i])) * min(1, edge) * under
                    if isinstance(d, list):
                        for q, dd in enumerate(d):
                            place_circle(dd, pos, L_["r"][i] * z * (1 - 0.22 * q), L_["col"][i], o * 0.4)
                    else:
                        place_circle(d, pos, L_["r"][i] * z, L_["col"][i], o)
        A(atmos)

        # ---------------- the sea
        bands = []
        for j, (y0, y1, op) in enumerate([(-1.0, -1.6, 0.62), (-1.6, -2.6, 0.72), (-2.6, -4.5, 0.82), (-4.5, -40, 0.9)]):
            b = Polygon(p3(-60, y0), p3(220, y0), p3(220, y1), p3(-60, y1)).set_z_index(24 + 0.01 * j)
            b.set_stroke(width=0)
            self.add(b); bands.append((b, op))
        horizon = Line(p3(-60, -1.0), p3(220, -1.0)).set_z_index(25); self.add(horizon)
        waves = [VMobject().set_z_index(26) for _ in range(8)]
        WD = [0.12, 0.3, 0.55, 0.9, 1.35, 1.95, 2.8, 4.0]
        for m in waves:
            m.set_fill(opacity=0)
        self.add(*waves)
        moon = Glow(self, z=-30, rmax=5, core=1.0, gop=0.07, n=24)
        moonglint = [circle(26) for _ in range(9)]
        self.add(*moonglint)
        sun = Glow(self, z=-30, rmax=34, core=0.0, gop=0.055, n=44)
        years = Glow(self, z=-29, rmax=6, core=1.0, gop=0.12, n=16)

        def sea(t, cam):
            c, w, z = cam
            zs = z ** 0.8
            sc = keys(SEA, t, sm)
            day, mn = sky_light(t)
            sc = mix(mix(sc, "#3F6F96", 0.75 * day), "#04070E", 0.4 * mn)
            for j, (b, op) in enumerate(bands):
                b.set_fill(mix(sc, mix("#1E3550", "#8DB4D2", day), 0.35 - 0.1 * j) if j == 0 else mix(sc, "#060A12", 0.15 * j * (1 - day)), op)
            dawn = sm(seg(t, B[17] + 0.5, END - 2))
            horizon.set_stroke(mix(mix("#3A5878", "#E8B486", dawn), "#DCEBF5", day), 1.4 * zs, opacity=0.6 + 0.3 * day)
            x0, x1 = c[0] - w * 0.6, c[0] + w * 0.6
            xs = np.linspace(x0, x1, 70)
            for j, m in enumerate(waves):
                d = WD[j]
                y = -1.0 - d + 0.04 * (1 + d) * np.sin(xs * (2.2 / (1 + d)) + t * (0.9 - 0.06 * j) + j * 1.7) \
                    + 0.02 * (1 + d) * np.sin(xs * (5.1 / (1 + d)) - t * 1.3 + j)
                m.set_points_smoothly([p3(x, yy) for x, yy in zip(xs, y)])
                m.set_stroke(mix(mix("#5E7E9E", "#E8B486", dawn * 0.6), "#D6E8F4", 0.8 * day), (0.8 + 0.5 * d) * zs, opacity=0.16 + 0.03 * j + 0.2 * day)
            mo = (1 - sm(seg(t, B[16], B[17] + 2))) * (1 - env(t, YA0 - 0.3, YA1 + 0.3, 0.4, 0.5))
            mp = p3(11.5, 3.4)
            moon.set(mp, 0.42, "#EAE6DA", 0.9 * mo, "#9FB4CC")
            for q, g in enumerate(moonglint):
                gx = mp[0] + 0.25 * np.sin(t * 1.7 + q * 2.1)
                place_circle(g, p3(gx, -1.25 - 0.32 * q), 0.05 + 0.012 * q, "#DDE6EE", 0.35 * mo * (0.6 + 0.4 * np.sin(t * 3 + q)))
            sun.set(p3(141, -1.0 + 1.0 * sm(seg(t, B[17] + 1, END))), 1.0, "#F2B27A",
                    sm(seg(t, B[17] + 0.5, END - 1.0)), "#E8945E")
            # over the years: suns and moons race across the sky
            if YA0 < t < YA1:
                k = (t - YA0) / YPER
                f = k % 1
                isun = int(k) % 2 == 0
                pos = HAR + p3(-10 + 20 * f, 0.6 + 4.6 * np.sin(PI * f))
                e = min(1.0, 4 * np.sin(PI * f)) * env(t, YA0, YA1, 0.35, 0.5)
                years.set(pos, 0.42 if isun else 0.32, "#FFF1CF" if isun else "#E6E9EF", e,
                          "#F6C978" if isun else "#9FB4CC")
            else:
                years.set(HAR, 0.01, CREAM, 0)
        A(sea)

        # ---------------- the harbour of Athens
        hill = Polygon(*[p3(x, -1.0 + 0.75 * np.exp(-((x - 18.6) / 3.2) ** 2) + 0.12 * np.sin(x * 1.3)) for x in np.linspace(9, 29, 40)],
                       p3(29, -1.0), p3(9, -1.0)).set_z_index(-10)
        hill.set_stroke(width=0); self.add(hill)
        temple = VGroup()
        tx, ty = 18.6, -0.24
        temple.add(Line(p3(tx - 1.15, ty), p3(tx + 1.15, ty)), Line(p3(tx - 1.25, ty - 0.07), p3(tx + 1.25, ty - 0.07)))
        for q in range(6):
            x = tx - 0.95 + q * 0.38
            temple.add(Line(p3(x, ty), p3(x, ty + 0.7)))
        temple.add(Line(p3(tx - 1.1, ty + 0.72), p3(tx + 1.1, ty + 0.72)), Line(p3(tx - 1.1, ty + 0.8), p3(tx + 1.1, ty + 0.8)))
        temple.add(Polygon(p3(tx - 1.15, ty + 0.82), p3(tx + 1.15, ty + 0.82), p3(tx, ty + 1.15)))
        temple.set_z_index(-9); temple.set_fill(opacity=0)
        self.add(temple)
        lights = [circle(-8) for _ in range(14)]
        LPOS = [p3(RNG.uniform(11, 27), 0) for _ in lights]
        for k_, q in enumerate(LPOS):
            q[1] = -1.0 + 0.75 * np.exp(-((q[0] - 18.6) / 3.2) ** 2) + 0.12 * np.sin(q[0] * 1.3) - RNG.uniform(0.08, 0.35)
        self.add(*lights)
        pier = VGroup(Line(p3(17.0, -0.72), p3(21.6, -0.72)), Line(p3(17.0, -0.8), p3(21.6, -0.8)))
        for q in range(7):
            pier.add(Line(p3(17.2 + q * 0.72, -0.72), p3(17.2 + q * 0.72, -1.35)))
        pier.set_z_index(27); self.add(pier)

        def harbour(t, cam):
            c, w, z = cam
            zs = z ** 0.8
            day, mn = sky_light(t)
            hill.set_fill(mix(mix("#0F1729", "#2A2230", sm(seg(t, B[17], END))), "#4F6A7A", 0.8 * day), 1)
            temple.set_stroke(mix("#D9CFB8", "#FFFFFF", day), 1.2 * zs, opacity=0.4 + 0.4 * day)
            for q, (l, p) in enumerate(zip(lights, LPOS)):
                place_circle(l, p, 0.035, "#F0C98A", 0.6 * (0.7 + 0.3 * np.sin(t * 1.3 + q * 1.7)))
            pier.set_stroke("#8A7A66", 1.8 * zs, opacity=0.75)
        A(harbour, (8, 30, -4, 4))

        # =========================================================== the ships
        def poly(z):
            m = VMobject().set_z_index(z); return m
        oldp = [poly(21) for _ in range(NPL)]
        newp = [poly(21.5) for _ in range(NPL)]
        self.add(*oldp, *newp)

        def put_plank(m, cen, ang, k, col, op, zs, glow=0.0):
            pts = cen + rot(LP[k], ang)
            m.set_points_as_corners(list(pts) + [pts[0]])
            m.set_fill(col, op)
            m.set_stroke(mix(SEAM, "#FFF4D8", glow), (1.1 + 1.6 * glow) * zs, opacity=min(1.0, op * (0.8 + 0.2 * glow)))

        def make_rig(z):
            r = dict(mast=Line(ORIGIN, UP).set_z_index(z - 1), yard=Line(ORIGIN, RIGHT).set_z_index(z - 1),
                     sail=VMobject().set_z_index(z - 2), r1=Line(ORIGIN, UP).set_z_index(z - 2),
                     r2=Line(ORIGIN, UP).set_z_index(z - 2), curl=VMobject().set_z_index(z),
                     lamp=Glow(self, z=z + 2, rmax=4.0, core=1.0, gop=0.16, n=10),
                     hull=Glow(self, z=z - 3, rmax=3.6, core=0.0, gop=0.022, n=16))
            r["curl"].set_fill(opacity=0)
            self.add(r["mast"], r["yard"], r["sail"], r["r1"], r["r2"], r["curl"])
            return r

        def set_rig(r, pose, op, t, zs, lamp=1.0):
            P, a = pose
            T = lambda q: P + rot(np.asarray(q, dtype=float), a)
            top = T(p3(0.1, 3.0))
            r["mast"].put_start_and_end_on(T(p3(0.1, y_top(0.1))), top)
            r["mast"].set_stroke("#B99A72", 2.6 * zs, opacity=op)
            r["yard"].put_start_and_end_on(T(p3(-1.25, 2.62)), T(p3(1.45, 2.62)))
            r["yard"].set_stroke("#B99A72", 2.0 * zs, opacity=op)
            wind = 0.14 + 0.03 * np.sin(t * 1.1)
            vs = np.linspace(0, 1, 10)
            pts = [p3(-1.15 + 2.5 * u, 2.56) for u in vs]
            pts += [p3(1.35 + wind * np.sin(PI * v), 2.56 - 1.7 * v) for v in vs[1:]]
            pts += [p3(1.25 - 2.3 * u, 0.86 - 0.12 * np.sin(PI * u)) for u in vs[1:]]
            pts += [p3(-1.05 + wind * 0.7 * np.sin(PI * v), 0.86 + 1.7 * v) for v in vs[1:]]
            r["sail"].set_points_as_corners([T(q) for q in pts])
            r["sail"].set_fill("#E8DCC2", 0.42 * op).set_stroke("#F2E8D2", 1.0 * zs, opacity=0.6 * op)
            r["r1"].put_start_and_end_on(top, T(p3(L, y_top(L))))
            r["r2"].put_start_and_end_on(top, T(p3(-L, y_top(-L))))
            for rr in (r["r1"], r["r2"]):
                rr.set_stroke("#9C8A72", 0.9 * zs, opacity=0.7 * op)
            cs = [p3(-L + 0.18 * np.cos(th) - 0.05, y_top(-L) + 0.18 + 0.18 * np.sin(th)) * 1 for th in np.linspace(-PI / 2, PI * 1.2, 12)]
            r["curl"].set_points_smoothly([T(q) for q in cs])
            r["curl"].set_stroke("#B99A72", 2.0 * zs, opacity=op)
            r["lamp"].set(T(p3(-1.95, y_top(-1.95) + 0.32)), 0.06, "#FFE2A8", op * lamp * (0.85 + 0.15 * np.sin(t * 5)), "#F2B870")
            r["hull"].set(T(p3(0.0, -0.3)), 1.0, "#D9A870", op * 0.9, "#D9A870")

        rigA, rigB = make_rig(20), make_rig(20)

        def scrub(t):
            return float(keys([(B[7] + 0.3, 16.0), (B[7] + 3.7, 0.0), (B[7] + 4.6, 6.0), (B[7] + 5.4, 9.5),
                               (B[7] + 6.2, 8.0), (B[7] + 8.4, 16.0)], t, ease=sm))

        def ships(t, cam):
            c, w, z = cam
            zs = z ** 0.8
            pA, pB = shipA_pose(t), shipB_pose(t)
            draw_on = sm(seg(t, 0.3, B[0] + 2.2))
            age = sm(seg(t, B[2] + 0.5, B[2] + 5.0))
            expl = env(t, B[6] + 2.8, B[6] + 5.8, 0.5, 0.8)
            scr = (B[7] < t < B[7] + 8.5)
            m_ = scrub(t)
            xs_rank = sorted(range(NPL), key=lambda k: LC[k][0])
            for k in range(NPL):
                i = RANK[k]
                tr = TR[i]
                sA = slot(k, pA)
                oc = mix(OLDC, ROT, ROTF[k] * age)
                # --- the old plank: in the ship, lifted out, floating, then rebuilt into a second ship
                if t < tr:
                    cen, ang = sA[0], sA[1]
                    op = sm(seg(t, 0.3 + 0.12 * k, 1.3 + 0.12 * k))
                else:
                    sg = 1 if LC[k][0] >= 0 else -1
                    lift = sA[0] + p3(0.4 * sg, 1.5)
                    u1, u2 = seg(t, tr, tr + 0.6), seg(t, tr + 0.6, tr + 1.8)
                    h = B[9] + 0.6 + 0.32 * i
                    u3 = seg(t, h, h + 1.3)
                    fl = FLOAT[k] + p3(0.05 * np.sin(t * 0.9 + k), 0.035 * np.sin(t * 1.4 + 2 * k))
                    if u2 <= 0:
                        cen = sA[0] + (lift - sA[0]) * eout(u1); ang = sA[1] + 0.5 * sg * u1
                    elif u3 <= 0:
                        cen = lift + (fl - lift) * io(u2) + p3(0, 0.7 * np.sin(PI * u2)); ang = 0.5 * sg + (FROT[k] - 0.5 * sg) * io(u2)
                    else:
                        sB = slot(k, pB)
                        cen = fl + (sB[0] - fl) * io(u3) + p3(0, 1.1 * np.sin(PI * u3)); ang = FROT[k] + (sB[1] - FROT[k]) * io(u3)
                    op = 1.0
                oldp[k].set_z_index(21 if (t < tr or seg(t, B[9] + 0.6 + 0.32 * i, B[9] + 1.9 + 0.32 * i) >= 1) else 30)
                put_plank(oldp[k], cen, ang, k, oc, op, zs, glow=0.6 * env(t, B[9] + 1.7 + 0.32 * i, B[9] + 2.6 + 0.32 * i, 0.1, 0.7))
                # --- the new plank
                u = seg(t, tr + 0.45, tr + 1.25)
                if u <= 0:
                    newp[k].set_fill(opacity=0).set_stroke(opacity=0)
                    continue
                cen = sA[0] + p3(0, 2.4 * (1 - eout(u)))
                if expl > 0:
                    dv = LC[k] - p3(0, -0.45)
                    cen = cen + rot(dv / (np.linalg.norm(dv) + 1e-9), pA[1]) * 0.55 * expl
                col = NEW
                if scr:
                    col = mix(NEW, mix(OLDC, ROT, ROTF[k] * 0.6), cl(i + 1 - m_))
                for ts_, kk in ((B[16] + 1.0, ORDER[2]), (B[16] + 2.3, ORDER[9]), (B[17] + 4.2, ORDER[13])):
                    if k == kk:
                        col = mix(col, NEWER, sm(seg(t, ts_, ts_ + 0.6)))
                fl_ = env(t, tr + 1.1, tr + 2.0, 0.1, 0.8)
                for ts_, kk in ((B[16] + 1.0, ORDER[2]), (B[16] + 2.3, ORDER[9]), (B[17] + 4.2, ORDER[13])):
                    if k == kk:
                        fl_ = max(fl_, env(t, ts_, ts_ + 1.2, 0.2, 0.8))
                rk = xs_rank.index(k)
                fl_ = max(fl_, env(t, B[17] + 0.3 + 0.07 * rk, B[17] + 1.2 + 0.07 * rk, 0.15, 0.6))
                put_plank(newp[k], cen, pA[1], k, col, sm(u * 2), zs, glow=fl_)
            set_rig(rigA, pA, draw_on, t, zs)
            set_rig(rigB, pB, sm(seg(t, B[9] + 6.0, B[9] + 7.4)), t, zs, lamp=0.6)
        A(ships)

        # ---------------- counting what is left, and asking
        counters = [Text(f"original planks   {n} / {NPL}", font="Caladea", color=CREAM).set_z_index(60) for n in range(NPL + 1)]
        for ct in counters:
            ct.set_opacity(0); self.add(ct)
        qmark = Text("?", font="Caladea", slant=ITALIC, color=CREAM).set_z_index(60).set_height(1.3).move_to(p3(28.0, 2.0))
        self.add(qmark)
        outline = DashedVMobject(VMobject().set_points_as_corners(list(HULL) + [HULL[0]]), num_dashes=60).set_z_index(31)
        self.add(outline)
        OUT0 = outline.get_center()
        tl_base = Line(p3(21.0, -3.15), p3(27.0, -3.15)).set_z_index(30)
        ticks = [Line(p3(21.0 + 6 * q / 15, -3.05), p3(21.0 + 6 * q / 15, -3.25)).set_z_index(30) for q in range(16)]
        marker = circle(31)
        tq = Text("?", font="Caladea", slant=ITALIC, color=CREAM).set_z_index(32).set_height(0.42)
        self.add(tl_base, *ticks, marker, tq)
        hob = Text("Thomas Hobbes, 1655", font="Caladea", slant=ITALIC, color=CREAM).set_z_index(60).scale(0.4).move_to(p3(30.5, 2.9))
        labA = Text("every piece replaced", font="Caladea", slant=ITALIC, color=CREAM).set_z_index(60).scale(0.62).move_to(p3(24.0, -2.3))
        labB = Text("every original piece", font="Caladea", slant=ITALIC, color=CREAM).set_z_index(60).scale(0.62).move_to(p3(33.6, -2.3))
        self.add(hob, labA, labB)

        def notes(t, cam):
            c, w, z = cam
            zs = z ** 0.8
            gone = sum(1 for i in range(NPL) if t > TR[i] + 0.35)
            cv = env(t, B[3] + 0.3, B[5] + 2.2, 0.6, 0.8)
            for n, ct in enumerate(counters):
                on = (n == NPL - gone)
                ct.set_height(w * 0.017).move_to(c + p3(w * 0.36, w * 9 / 16 * 0.41))
                ct.set_opacity(0.8 * cv * on)
            qmark.set_opacity(0.85 * env(t, B[5] + 2.0, B[6] + 0.6, 0.5, 0.6))
            ex = env(t, B[6] + 2.8, B[6] + 5.8, 0.5, 0.8)
            P, a = shipA_pose(t)
            outline.move_to(P + OUT0).set_stroke("#F2E8D2", 1.8 * zs, opacity=0.85 * ex)
            tv = env(t, B[7] + 0.1, B[7] + 8.6, 0.5, 0.8)
            m_ = scrub(t)
            tl_base.set_stroke(CREAM, 1.2 * zs, opacity=0.5 * tv)
            for q, tk in enumerate(ticks):
                hot = (q == 8) * env(t, B[7] + 4.4, B[7] + 6.6, 0.3, 0.5)
                tk.set_stroke(mix(CREAM, "#F2C27A", hot), (1.2 + 1.5 * hot) * zs, opacity=(0.5 + 0.5 * hot) * tv)
            mx = 21.0 + 6 * cl((m_ - 0.5) / 15)
            place_circle(marker, p3(mx, -3.15), 0.09, "#F2C27A", 0.95 * tv)
            tq.move_to(p3(21.0 + 6 * 8 / 15, -2.65)).set_opacity(0.9 * env(t, B[7] + 4.5, B[7] + 6.6, 0.3, 0.5))
            hob.set_opacity(0.8 * env(t, B[8] + 2.3, B[9] + 3.0, 0.6, 0.8))
            lv = env(t, B[10] + 0.3, B[11] + 1.6, 0.6, 0.8)
            labA.set_opacity(0.8 * lv); labB.set_opacity(0.8 * lv)
        A(notes, (18, 40, -5, 5))

        # =========================================================== you, rebuilt piece by piece
        HS = 0.205
        cells = []
        for q in range(-9, 10):
            for r in range(-9, 10):
                pos = YC + p3(HS * np.sqrt(3) * (q + r / 2), HS * 1.5 * r)
                if np.linalg.norm(pos - YC) < 1.72:
                    cells.append(pos)
        CD = [np.linalg.norm(p - YC) for p in cells]
        WARM = ["#F2D9A6", "#E8C48E", "#EBCFA0", "#DDB98A", "#F0DDB6"]
        LATER = ["#A9C4C8", "#C9B6D8", "#BFC7A8", "#D9B3A8", "#9DB7D5", "#D4A5B8"]
        CH0 = [WARM[RNG.integers(0, 5)] for _ in cells]
        CH1 = [LATER[RNG.integers(0, 6)] for _ in cells]
        CT = RNG.uniform(B[12] + 0.4, B[12] + 3.4, len(cells))
        CDIR = [(p - YC) / (np.linalg.norm(p - YC) + 1e-6) + p3(*RNG.normal(0, 0.35, 2)) for p in cells]
        hexes = [RegularPolygon(n=6, radius=HS * 0.93, start_angle=PI / 6).set_z_index(40) for _ in cells]
        HEX0 = hexes[0].copy()
        self.add(*hexes)
        yglow = Glow(self, z=38, rmax=3.6, core=0.0, gop=0.07, n=14)
        shape = Circle(radius=1.86).set_z_index(41); shape.set_fill(opacity=0); self.add(shape)

        # what changes: thoughts, tastes, friends, dreams
        def squig(pts, z=42):
            m = VMobject().set_z_index(z); m.set_fill(opacity=0); m.set_points_smoothly(pts); self.add(m); return m
        SYMP = [YC + p3(2.7 * np.cos(a), 2.2 * np.sin(a)) for a in np.radians([150, 30, -30, -150])]
        spiral = squig([p3(0.32 * th / 12 * np.cos(th), 0.32 * th / 12 * np.sin(th)) for th in np.linspace(0.3, 12, 30)])
        wave2 = squig([p3(-0.35 + 0.7 * u, 0.14 * np.sin(u * 3 * TAU)) for u in np.linspace(0, 1, 30)])
        noteA = [circle(42), Line(ORIGIN, UP).set_z_index(42)]
        noteB = [circle(42), Line(ORIGIN, UP).set_z_index(42)]
        self.add(*noteA, *noteB)
        fr = [circle(42) for _ in range(6)]
        self.add(*fr)
        def star(n, r1, r2):
            return [p3((r1 if q % 2 == 0 else r2) * np.cos(PI / 2 + q * PI / n), (r1 if q % 2 == 0 else r2) * np.sin(PI / 2 + q * PI / n)) for q in range(2 * n)]
        starA = Polygon(*star(5, 0.36, 0.15)).set_z_index(42)
        starB = Polygon(*star(4, 0.34, 0.1)).set_z_index(42)
        self.add(starA, starB)
        symt = [B[12] + 3.85, B[12] + 4.6, B[12] + 5.35, B[12] + 6.1]
        tchg = B[12] + 7.2
        photo = Rectangle(width=1.7, height=2.0).set_z_index(43)
        photo_in = Square(side_length=1.42).set_z_index(44)
        PH = p3(55.8, 10.3)
        self.add(photo, photo_in)
        kid = [RegularPolygon(n=6, radius=0.11, start_angle=PI / 6).set_z_index(45) for _ in range(7)]
        KP = [PH + p3(0, 0.22)] + [PH + p3(0, 0.22) + p3(0.2 * np.cos(a), 0.2 * np.sin(a)) for a in np.linspace(0, TAU, 6, endpoint=False) + PI / 6]
        KH = ["#F0C0B0", "#EFC8A8", "#F4D0B4", "#E9B8A8", "#F2CDB0", "#EEC2B6", "#F5D6BC"]
        self.add(*kid)
        pdots = [circle(42) for _ in range(12)]
        self.add(*pdots)
        metxt = Text("me", font="Caladea", slant=ITALIC, color=CREAM).set_z_index(60).scale(0.36).move_to(YC + p3(-1.3, 2.05))
        self.add(metxt)
        AV = [B[14] + 5.6] + [B[14] + 6.6 + 0.55 * k for k in range(6)]
        HV = 0.13
        VR = [0.95 + 0.07 * k for k in range(7)]
        VPAL = [["#F2D9A6", "#E8C48E", "#EBCFA0", "#DDB98A"], ["#E8C9A0", "#F0D2AE", "#D9B39A"], ["#D9B3A8", "#E4BFB6", "#C9A0A6"],
                ["#BFC7A8", "#CFD6B4", "#A9BE8F"], ["#A9C4C8", "#9DB7D5", "#B8D0D2"], ["#C9B6D8", "#B7A6CE", "#D4A5B8"],
                ["#E9D2B0", "#F2DFC0", "#DCC59E"]]
        VC = []          # every cell of every version: target, colour, start, delay
        for k, P in enumerate(VER):
            prev = [c_ for c_ in VC if c_["v"] == k - 1]
            for q in range(-9, 10):
                for r in range(-9, 10):
                    off = p3(HV * np.sqrt(3) * (q + r / 2), HV * 1.5 * r)
                    if np.linalg.norm(off) >= VR[k]:
                        continue
                    if k > 0 and RNG.uniform() < 0.62:                      # carried over from the version before
                        src = prev[RNG.integers(0, len(prev))]
                        col, start, kind = src["col"], src["tgt"], 1
                    else:                                                    # something new
                        d_ = RNG.normal(0, 1, 2); d_ = d_ / np.linalg.norm(d_)
                        col = VPAL[k][RNG.integers(0, len(VPAL[k]))]
                        start, kind = P + p3(*(d_ * RNG.uniform(1.8, 3.0))), 0
                    VC.append(dict(v=k, tgt=P + off, col=col, start=start, kind=kind,
                                   dl=RNG.uniform(0, 0.55), ph=RNG.uniform(0, 6.28), m=RegularPolygon(n=6, radius=HV * 0.92, start_angle=PI / 6).set_z_index(40)))
        self.add(*[c_["m"] for c_ in VC])
        vhalo = [Glow(self, z=37, rmax=3.0, core=0.0, gop=0.07, n=12) for _ in VER]
        vring = [Circle(radius=1).set_z_index(41) for _ in VER]
        vpulse = [Circle(radius=1).set_z_index(41) for _ in VER]
        for r_ in vring + vpulse:
            r_.set_fill(opacity=0)
        self.add(*vring, *vpulse)
        vth = [Thread(self, z=36, bend=0.06) for _ in VER[1:]]
        braid = [VMobject().set_z_index(36) for _ in range(12)]
        for b_ in braid:
            b_.set_fill(opacity=0)
        self.add(*braid)
        flow = [circle(39) for _ in range(6 * 4)]
        self.add(*flow)
        locke = Text("John Locke, 1694", font="Caladea", slant=ITALIC, color=CREAM).set_z_index(60).scale(0.62).move_to(p3(76.5, 11.0))
        self.add(locke)
        mem = Glow(self, z=43, rmax=4, core=1.0, gop=0.2, n=10)

        def you(t, cam):
            c, w, z = cam
            zs = z ** 0.8
            scat = seg(t, B[14] + 2.2, B[14] + 3.8)
            for k, (hx, p) in enumerate(zip(hexes, cells)):
                ap = sm(seg(t, B[11] + 2.6 + CD[k] * 0.7, B[11] + 3.2 + CD[k] * 0.7))
                fl = env(t, CT[k], CT[k] + 0.6, 0.1, 0.5)
                col = mix(CH0[k], CH1[k], sm(seg(t, CT[k], CT[k] + 0.25)))
                pos = p + CDIR[k] * 2.6 * eout(scat) + p3(0, 0.02 * np.sin(t * 1.5 + k))
                hx.become(HEX0).rotate(0.8 * scat * (1 if k % 2 else -1)).move_to(pos).set_z_index(40)
                hx.set_fill(mix(col, "#FFFFFF", 0.4 * fl), 0.9 * ap * (1 - scat))
                hx.set_stroke("#1A1420", 0.8 * zs, opacity=0.6 * ap * (1 - scat))
            yo = sm(seg(t, B[11] + 2.6, B[11] + 4.0)) * (1 - 0.7 * sm(scat))
            yglow.set(YC, 1.0, "#F2D9A6", 0.8 * yo, "#E8C090")
            sh = sm(seg(t, B[14] + 2.6, B[14] + 3.6)) * (1 - sm(seg(t, B[14] + 6.0, B[14] + 7.0)))
            shape.move_to(YC).set_stroke("#F2E8D2", (1.4 + 1.6 * env(t, B[14] + 3.8, B[14] + 5.4, 0.3, 0.8)) * zs, opacity=0.8 * sh)
            # symbols
            sv = sm(seg(t, B[12] + 3.6, B[12] + 4.2)) * (1 - sm(seg(t, B[13] + 0.5, B[13] + 1.5)))
            ch = sm(seg(t, tchg, tchg + 0.8))
            on = [sm(seg(t, s_, s_ + 0.5)) * sv for s_ in symt]
            spiral.move_to(SYMP[0]).set_stroke("#9DB7D5", 2.0 * zs, opacity=on[0] * (1 - ch))
            wave2.move_to(SYMP[0]).set_stroke("#D4A5B8", 2.0 * zs, opacity=on[0] * ch)
            for (dot, stem), cc, op_, tilt in ((noteA, "#D8B07A", 1 - ch, 0.0), (noteB, "#8FB8B4", ch, 0.4)):
                bp = SYMP[1] + p3(-0.12, -0.18)
                place_circle(dot, bp, 0.12, cc, on[1] * op_)
                stem.put_start_and_end_on(bp + p3(0.11, 0.02), bp + p3(0.11 + 0.15 * tilt, 0.55))
                stem.set_stroke(cc, 2.2 * zs, opacity=on[1] * op_)
            for q, d in enumerate(fr):
                grp = q // 3
                a = q % 3 * TAU / 3 + (0.6 if grp else 0) + 0.3 * t
                hue = ["#D9A39A", "#A9BE8F", "#A99BC4", "#C98B6E", "#9DB7D5", "#D4A5B8"][q]
                place_circle(d, SYMP[2] + p3(0.24 * np.cos(a), 0.24 * np.sin(a)), 0.09, hue, on[2] * ((1 - ch) if grp == 0 else ch))
            starA.move_to(SYMP[3]).set_fill("#F2D9A6", 0.85 * on[3] * (1 - ch)).set_stroke(width=0)
            starB.move_to(SYMP[3]).rotate(0.0).set_fill("#C9B6D8", 0.85 * on[3] * ch).set_stroke(width=0)
            # the child in the photograph
            pv = sm(seg(t, B[13] + 0.6, B[13] + 1.6)) * (1 - sm(seg(t, B[14] + 1.0, B[14] + 2.2)))
            photo.move_to(PH).set_fill("#E8E0CC", 0.9 * pv).set_stroke("#FFFFFF", 0.8 * zs, opacity=0.5 * pv)
            photo_in.move_to(PH + p3(0, 0.16)).set_fill("#141826", 0.95 * pv).set_stroke(width=0)
            for k, (hx, p) in enumerate(zip(kid, KP)):
                hx.move_to(p).set_fill(KH[k], 0.95 * pv).set_stroke("#141826", 0.6 * zs, opacity=pv)
            dg = sm(seg(t, B[13] + 5.3, B[13] + 6.4))
            for q, d in enumerate(pdots):
                u = (q + 1) / 13
                a_, b_ = PH + p3(0.95, -0.2), YC + p3(-1.75, 0.35)
                place_circle(d, a_ + (b_ - a_) * u, 0.03, CREAM, 0.75 * pv * seg(dg * 12 - q, 0, 1))
            metxt.set_opacity(0.9 * env(t, B[13] + 7.9, B[14] + 1.6, 0.4, 0.6))
            # the story: each new version joined to the last
            MK = [memk(t, k) for k in range(7)]
            for c_ in VC:
                k = c_["v"]
                st = AV[k] - (0.75 if c_["kind"] else 0.35) + c_["dl"]
                u = seg(t, st, st + (1.0 if c_["kind"] else 0.7))
                m = c_["m"]
                if u <= 0:
                    m.set_fill(opacity=0).set_stroke(opacity=0); continue
                a_, b_ = c_["start"], c_["tgt"]
                arc = p3(0, (0.9 if c_["kind"] else 0.0) * np.sin(PI * u) * (1 if c_["ph"] > 3.14 else -1))
                br = 0.03 * np.sin(t * 1.3 + c_["ph"])
                pos = a_ + (b_ - a_) * io(u) + arc + (b_ - VER[k]) * br
                m.move_to(pos)
                m.set_fill(mix(c_["col"], "#FFFFFF", 0.25 * (1 - u) + 0.45 * MK[k]), 0.92 * sm(u * 2.5))
                m.set_stroke("#141020", 0.7 * zs, opacity=0.6 * sm(u * 2.5))
            for k, P in enumerate(VER):
                ap = sm(seg(t, AV[k] + 0.2, AV[k] + 1.0))
                vhalo[k].set(P, VR[k], VHUE[k], (0.8 + 0.6 * MK[k]) * ap, VHUE[k])
                vring[k].set_width(2 * (VR[k] + 0.14)).move_to(P)
                vring[k].set_stroke("#F2E8D2", (1.1 + 1.2 * MK[k]) * zs, opacity=0.45 * ap)
                kk = seg(t, AV[k] + 0.6, AV[k] + 1.8)
                kp = seg(t, B[15] + 4.0 + (6 - k) * 2.8 / 6 - 0.1, B[15] + 5.4 + (6 - k) * 2.8 / 6)
                for rr_, uu, amp in ((vpulse[k], max(kk, kp) if kp > 0 else kk, 1.2),):
                    rr_.set_width(max(0.1, 2 * (VR[k] + 0.2 + amp * eout(uu)))).move_to(P)
                    rr_.set_stroke(VHUE[k], 1.6 * zs, opacity=0.6 * (1 - uu) * (uu > 0))
            for k, th in enumerate(vth):
                g = sm(seg(t, AV[k + 1] - 0.9, AV[k + 1] + 0.2))
                a_ = VER[k] + p3(VR[k] + 0.15, 0); b_ = VER[k + 1] - p3(VR[k + 1] + 0.15, 0)
                th.set(a_, b_, mix(VHUE[k], VHUE[k + 1], 0.5), (0.55 + 0.4 * MK[k]) * g, (1.8 + 1.4 * MK[k]) * zs, t, 0, g, k)
                d_ = b_ - a_; nrm = p3(-d_[1], d_[0]) / np.linalg.norm(d_)
                for q in range(2):
                    st_ = braid[2 * k + q]
                    if g < 0.02:
                        st_.set_stroke(opacity=0); continue
                    ss = np.linspace(0, g, 30)
                    st_.set_points_smoothly([a_ + d_ * s2 + nrm * 0.12 * np.sin(PI * s2) * np.sin(2.5 * TAU * s2 + q * PI + t * 1.4) for s2 in ss])
                    st_.set_stroke(mix(VHUE[k], VHUE[k + 1], q), 1.2 * zs, opacity=0.55 * g)
                for q in range(4):
                    fm = flow[4 * k + q]
                    ph_ = (t * 0.45 + q / 4 + k * 0.13) % 1
                    on_ = g * sm(seg(t, AV[k + 1] + 0.3, AV[k + 1] + 1.0)) * np.sin(PI * ph_)
                    place_circle(fm, a_ + d_ * ph_ + nrm * 0.06 * np.sin(ph_ * 9 + t), 0.045, "#FFF0CC", 0.9 * on_)
            locke.set_opacity(0.85 * env(t, B[15] + 0.4, B[15] + 8.6, 0.6, 0.8))
            u = seg(t, B[15] + 4.0, B[15] + 6.8)
            s_ = (1 - io(u)) * 6
            k0 = min(5, int(s_))
            mp = VER[k0] + (VER[k0 + 1] - VER[k0]) * (s_ - k0)
            mem.set(mp, 0.1, "#FFF0CC", 0.95 * (u > 0) * (u < 1), "#F2C890")
        def memk(t, k):
            u = seg(t, B[15] + 4.0, B[15] + 6.8)
            s_ = (1 - io(u)) * 6
            return env(t, B[15] + 3.8, B[15] + 9.0, 0.3, 1.5) * max(0.0, 1 - abs(s_ - k) * 0.6) + 0.35 * sm(seg(t, B[15] + 6.6, B[15] + 7.6))
        A(you, (50, 96, 3, 15))

        # =========================================================== the voyage
        voyage = VMobject().set_z_index(27); voyage.set_fill(opacity=0); self.add(voyage)
        vglow = VMobject().set_z_index(26.5); vglow.set_fill(opacity=0); self.add(vglow)
        V6 = VER[-1]

        def voyage_pts(t):
            P, a = shipA_pose(t)
            stern = P[0] - L + 0.1
            cub = np.array([V6 + p3(1.55, 0), V6 + p3(8, 0), p3(98, -1.12), p3(106, -1.12)])
            out = []
            for u in np.linspace(0, 1, 40):
                out.append((1 - u) ** 3 * cub[0] + 3 * (1 - u) ** 2 * u * cub[1] + 3 * (1 - u) * u * u * cub[2] + u ** 3 * cub[3])
            for x in np.linspace(106, max(106.1, stern), 20)[1:]:
                out.append(p3(x, -1.12 + 0.03 * np.sin(x * 2 - t * 2)))
            return out

        def voy(t, cam):
            c, w, z = cam
            zs = z ** 0.8
            g = sm(seg(t, B[16] + 0.3, B[16] + 3.4))
            if g <= 0.005:
                voyage.set_stroke(opacity=0); vglow.set_stroke(opacity=0); return
            pts = voyage_pts(t)
            n = max(2, int(len(pts) * g))
            pts = pts[:n]
            voyage.set_points_smoothly(pts); vglow.set_points_smoothly(pts)
            br = env(t, B[17] + 2.1, END, 0.6, 3.0)
            voyage.set_stroke(mix("#F2D9A6", "#FFF0CC", br), (2.0 + 1.0 * br) * zs, opacity=0.85)
            vglow.set_stroke("#F2C890", (7 + 6 * br) * zs, opacity=0.12 + 0.12 * br)
        A(voy)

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
            day, mn = sky_light(t)
            self.bg.set_fill(mix(mix(keys(BG, t, sm), "#7FA6CC", 0.85 * day), "#03050B", 0.45 * mn), 1)
            hw, hh = w * 0.56, w * 9 / 32 * 1.12
            for f, box in self.actors:
                if box is not None and not force and (box[1] < c[0] - hw or box[0] > c[0] + hw or
                                                      box[3] < c[1] - hh or box[2] > c[1] + hh):
                    continue
                f(t, cam)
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
                elif isinstance(m, Text):
                    if m.submobjects[0].fill_rgbas[:, 3].max() < 0.004:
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
