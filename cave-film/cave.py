"""The Cave - Plato's allegory as a single-shot motion film (manim).

Same engine as river-film: every frame is a pure function of the clock T,
so the film renders in parallel chunks (env T0/T1).
"""
import os
import numpy as np
from manim import *
from scipy.interpolate import PchipInterpolator

from timeline import B, D, END

FW0 = 14.222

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

def poly(m, pts, closed=True):
    pts = [np.asarray(p, dtype=float) for p in pts]
    if closed:
        pts = pts + [pts[0]]
    m.set_points_as_corners(pts)
    return m

def smooth_closed(pts, n=6):
    """Chaikin-smoothed closed polygon"""
    P = np.array(pts, dtype=float)
    for _ in range(n):
        Q = 0.75 * P + 0.25 * np.roll(P, -1, 0)
        R = 0.25 * P + 0.75 * np.roll(P, -1, 0)
        P = np.empty((2 * len(Q), 2)); P[0::2] = Q; P[1::2] = R
    return [p3(*q) for q in P]

def smooth_open(pts, n=5):
    P = np.array(pts, dtype=float)
    for _ in range(n):
        Q = 0.75 * P[:-1] + 0.25 * P[1:]
        R = 0.25 * P[:-1] + 0.75 * P[1:]
        M = np.empty((2 * len(Q), 2)); M[0::2] = Q; M[1::2] = R
        P = np.vstack([P[:1], M, P[-1:]])
    return [p3(*q) for q in P]

def ellipse_pts(c, w, h, n=40, rot=0.0):
    th = np.linspace(0, TAU, n, endpoint=False)
    x, y = w / 2 * np.cos(th), h / 2 * np.sin(th)
    cr, sr = np.cos(rot), np.sin(rot)
    return [p3(c[0] + a * cr - b * sr, c[1] + a * sr + b * cr) for a, b in zip(x, y)]

def inside(pt, polyg):
    x, y = pt; n = len(polyg); res = False
    for i in range(n):
        x1, y1 = polyg[i][:2]; x2, y2 = polyg[(i + 1) % n][:2]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            res = not res
    return res

# ------------------------------------------------------------- the world
# the cave interior: a chamber (theatre view: wall at the top, fire at the bottom)
# and a tunnel climbing to the mouth on the right, which opens onto the day.
CAVE = smooth_closed([
    (46, 32), (41, 29), (37, 22), (34, 14), (30, 6), (25, 0), (19, -6), (12, -11),
    (4, -13.6), (-6, -13.9), (-13, -11.6), (-17, -6), (-18, 1), (-16, 7), (-11, 11.6),
    (-3, 13.2), (6, 12.6), (12, 9.6), (14.5, 4), (16.5, -1), (22, 2), (27, 8), (30, 15),
    (33, 23), (37, 30.5), (42, 35.5), (46, 37), (47.5, 34.5),
], 4)
SKY = smooth_closed([
    (46, 37), (44.5, 41), (38, 49), (24, 57), (6, 62), (-40, 66), (-260, 70), (-260, 260),
    (320, 260), (320, 32), (47, 32), (47.5, 34.5),
], 3)
GROUND = [p3(46.6, 32.05), p3(320, 32.05), p3(320, -200), p3(46.6, -200)]
FIRE = p3(0, -10.5)
KPROJ = 2.9            # how much the fire magnifies a carried object onto the wall
PRIS_X = [-12, -8, -4, 0, 4, 8]
FREED = 4
SUN_X = 86

# path of the freed prisoner (feet)
FPATH = np.array([
    (4, -1.3), (6.5, -4.5), (10, -7.2), (14, -7.6), (17.5, -5.5), (21, -1.6), (25, 1.2),
    (28, 4.8), (30.5, 8.5), (32.5, 13), (34.5, 17.5), (36.5, 22), (38.5, 26), (41, 29.5),
    (44, 31.6), (47, 32.2), (52, 32.2), (56, 32.2)], dtype=float)
_fd = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(FPATH, axis=0), axis=1))])
FL = lambda i: float(_fd[i])

def fpos(s):
    return p3(np.interp(s, _fd, FPATH[:, 0]), np.interp(s, _fd, FPATH[:, 1]))

_SK = [
    (0, 0), (W(5, 6.3), 0), (W(6, 2.4), FL(5)), (W(6, 5.0), FL(10)), (W(6, 6.6), FL(12)),
    (B[7] - 0.1, FL(14)), (W(7, 1.4), FL(15)), (W(7, 3.6), FL(16)), (W(9, 0.0), FL(16)),
    (W(9, 1.4), FL(11)), (W(9, 2.9), FL(1)), (END, FL(1)),
]
_FS = PchipInterpolator([k[0] for k in _SK], [k[1] for k in _SK])

def fig_s(t):
    return float(_FS(min(max(t, 0), END)))

# ------------------------------------------------------------- the camera
CAM = [  # (time, (cx, cy, width))
    (0, (56, 38, 36)), (W(0, 1.8), (52, 36, 30)), (W(0, 3.6), (47, 34, 20)),
    (W(0, 5.2), (34, 18, 18)), (B[1] - 0.2, (21, 2, 22)), (W(1, 1.4), (0, 0, 40)),
    (W(1, 4.6), (0, -0.5, 37)), (W(1, 6.6), (0, 6, 30)), (B[2] + 0.2, (0, 6, 30)),
    (W(2, 1.6), (0, -6.5, 24)), (W(2, 3.0), (0, -5, 28)), (W(2, 6.8), (0, -3, 36)),
    (B[3] + 0.3, (0, -3, 36)), (W(3, 2.6), (0, 5, 28)), (B[4] + 0.3, (0, 5, 28)),
    (W(4, 3.2), (0, 7, 19)), (W(4, 5.9), (0, 7, 18)), (B[5] + 0.2, (0, 6, 20)),
    (W(5, 1.6), (4, -0.6, 15)), (W(5, 3.9), (4, -1.2, 15)), (W(5, 5.2), (6, -5, 22)),
    (W(5, 6.6), (8, -5, 20)),
    (W(7, 1.0), (60, 38, 30)), (W(7, 4.6), (64, 39, 30)), (W(7, 6.2), (78, 43, 28)),
    (W(7, 8.6), (84, 45, 24)), (B[8] + 0.3, (84, 45, 24)), (W(8, 2.9), (42, 22, 72)),
    (W(8, 8.0), (44, 23, 70)), (B[9] - 0.2, (52, 33, 26)),
    (W(9, 3.0), (1, 1, 32)), (W(9, 6.8), (0, 3, 30)), (W(10, 0.6), (0, 3, 30)),
    (W(10, 3.4), (6, 5, 62)), (W(10, 7.0), (9, 26, 214)), (END, (9, 27, 220)),
]
FOLLOW = [  # weight for following the freed prisoner
    (0, 0), (W(5, 6.6), 0), (W(6, 0.8), 1), (B[7] + 0.2, 1), (W(7, 1.2), 0),
    (B[9] - 0.2, 0), (W(9, 0.4), 1), (W(9, 2.6), 1), (W(9, 3.4), 0), (END, 0),
]

def camera_state(t):
    cx, cy, w = keys([(a, np.array(v)) for a, v in CAM], t)
    wt = float(keys(FOLLOW, t, sm))
    if wt > 0:
        f = sum(fpos(fig_s(t - 0.15 * k)) for k in range(5)) / 5 + p3(2.0, 1.6)
        cx, cy = cx * (1 - wt) + f[0] * wt, cy * (1 - wt) + f[1] * wt
        w = w * (1 - wt) + 19 * wt
    c = p3(cx, cy)
    # fire flare shake
    k = env(t, W(5, 4.5), W(5, 6.0), 0.2, 1.0)
    c = c + 0.05 * k * p3(np.sin(t * 37), np.cos(t * 29))
    return c, float(w), float(w) / FW0

# ---------------------------------------------------------------- palette
ROCK = "#0B0807"
CREAM = "#EDE6D3"
EMBER = "#E8A65A"
DARK = "#2A231E"
SAGE = ["#8FA27F", "#7D9277", "#A3B08A", "#6E8468"]
OCHRE = "#C9A36A"
ROSE = "#C98B7E"
SKYK = [
    (0, "#141B26"), (B[1], "#141B26"), (B[7] - 0.6, "#5E6E78"), (W(7, 2.0), "#97A8AE"),
    (W(7, 7.2), "#D8D1BD"), (W(8, 3.0), "#CFCBBB"), (B[9] + 0.4, "#9EA4A6"),
    (B[10], "#3D3646"), (END, "#2A2432"),
]
AIRK = [
    (0, "#110C09"), (W(2, 0.4), "#140E0A"), (W(2, 1.8), "#241710"), (W(6, 4.0), "#2A1D14"),
    (B[7], "#3B2E22"), (W(8, 2), "#2D2117"), (W(9, 2.6), "#22160F"), (B[10], "#1E140E"),
]

def fire_level(t):
    lv = 0.12 + 0.88 * sm(seg(t, W(2, 0.4), W(2, 1.9)))
    flare = 3.2 * eout(seg(t, W(5, 4.4), W(5, 4.9))) * (1 - sm(seg(t, W(5, 4.9), W(5, 7.4))))
    return lv + flare

def daylight(t):
    """0 in the dark, 1 in full day (used to colour the freed prisoner)"""
    return sm(seg(t, W(6, 5.0), W(7, 1.6))) * (1 - sm(seg(t, W(9, 0.8), W(9, 2.2))))

RNG = np.random.default_rng(4)


# ------------------------------------------------------------ objects
def bird_polys(t, s=1.0, flap_rate=7.0):
    a = 0.55 * np.sin(t * flap_rate)
    body = ellipse_pts(p3(0, 0), 0.95 * s, 0.32 * s, 24)
    head = ellipse_pts(p3(0.5 * s, 0.1 * s), 0.3 * s, 0.26 * s, 16)
    beak = [p3(0.62 * s, 0.12 * s), p3(0.86 * s, 0.07 * s), p3(0.62 * s, 0.04 * s)]
    tail = [p3(-0.4 * s, 0.02 * s), p3(-0.78 * s, 0.2 * s), p3(-0.72 * s, -0.12 * s)]
    wing = [p3(-0.15 * s, 0.05 * s), p3(0.2 * s, 0.05 * s),
            p3(-0.25 * s + 0.1 * s * a, (0.15 + 0.6 * np.cos(a)) * s * np.sign(np.cos(a) + 0.3))]
    return [body, head, beak, tail, wing]

def tree_polys(t, s=1.0):
    sw = 0.04 * np.sin(t * 1.3)
    trunk = [p3(-0.07 * s, -0.55 * s), p3(0.07 * s, -0.55 * s), p3(0.05 * s, 0.2 * s), p3(-0.05 * s, 0.2 * s)]
    can = smooth_closed([(-0.55, 0.25), (-0.6, 0.6), (-0.35, 0.95), (0.05, 1.08), (0.42, 0.92),
                         (0.62, 0.58), (0.5, 0.25), (0.1, 0.12)], 3)
    can = [p3(q[0] * s + sw * (q[1] / s), q[1] * s) for q in can]
    return [trunk, can]

def flower_polys(t, s=1.0):
    stem = [p3(-0.03 * s, -0.55 * s), p3(0.03 * s, -0.55 * s), p3(0.03 * s, 0.45 * s), p3(-0.03 * s, 0.45 * s)]
    leaf = ellipse_pts(p3(0.14 * s, -0.1 * s), 0.3 * s, 0.1 * s, 14, rot=0.5)
    c = p3(0, 0.58 * s)
    out = [stem, leaf]
    for k in range(6):
        a = k * TAU / 6 + 0.2 * np.sin(t)
        out.append(ellipse_pts(c + 0.17 * s * p3(np.cos(a), np.sin(a)), 0.22 * s, 0.22 * s, 14))
    return out

OBJ = {"bird": bird_polys, "tree": tree_polys, "flower": flower_polys}
OBJ_COL = {"bird": "#8C7A64", "tree": "#6E7F5E", "flower": "#B98276"}


# =================================================================== SCENE
class Cave(MovingCameraScene):
    def construct(self):
        T0 = float(os.environ.get("T0", 0))
        T1 = float(os.environ.get("T1", END))
        self.actors = []
        A = self.actors.append
        frame = self.camera.frame

        self.bg = Rectangle(width=1, height=1, stroke_width=0, fill_opacity=1).set_z_index(-100)
        self.bg.set_fill(ROCK, 1)
        self.add(self.bg)

        # ---------------- sky, sun, hills, ground (the world outside)
        sky = VMobject().set_z_index(-60); poly(sky, SKY); sky.set_stroke(width=0)
        self.add(sky)
        sun = Glow(self, z=-50, rmax=7, core=1.0, gop=0.16, n=30)
        hills = []
        for k, (amp, base, col_k, z) in enumerate([(3.0, 38.5, 0.42, -45), (2.2, 35.5, 0.62, -44)]):
            xs = np.linspace(20, 320, 160)
            pts = [p3(x, base + amp * np.sin(x / (7 + 3 * k) + k) + 1.2 * np.sin(x / 2.3 + k)) for x in xs]
            m = VMobject().set_z_index(z)
            poly(m, pts + [p3(320, 31.5), p3(20, 31.5)])
            m.set_stroke(width=0)
            hills.append((m, col_k))
            self.add(m)
        hill = VMobject().set_z_index(-42)
        poly(hill, [p3(46, 37), p3(44.5, 41), p3(38, 49), p3(24, 57), p3(6, 62), p3(-40, 66), p3(-260, 70),
                    p3(-260, -300), p3(46.6, -300), p3(46.6, 32.05), p3(47.5, 34.5)])
        hill.set_fill(ROCK, 1).set_stroke(width=0)
        self.add(hill)
        ground = VMobject().set_z_index(-40); poly(ground, GROUND)
        ground.set_fill(ROCK, 1).set_stroke(width=0)
        self.add(ground)

        def outside(t, cam):
            c, w, z = cam
            sc = keys(SKYK, t, sm)
            sky.set_fill(sc, 1)
            sy = 24 + 22 * eout(seg(t, W(7, 5.4), W(7, 8.6))) - 6 * sm(seg(t, B[10] - 1, END))
            day = sm(seg(t, W(7, 5.4), W(7, 8.0)))
            sun.set(p3(SUN_X, sy), 2.0, "#FFF4DC", 1.0, mix("#E9B878", "#F2D49A", day))
            for m, k in hills:
                m.set_fill(mix(sc, ROCK, k), 1)
        A(outside)

        # ---------------- the cave interior (air) and rock texture
        air = VMobject().set_z_index(-30); poly(air, CAVE)
        air.set_stroke("#4A3526", 2)
        self.add(air)
        cracks = []
        bpts = CAVE[::6]
        for i, bp in enumerate(bpts):
            nb = CAVE[(i * 6 + 3) % len(CAVE)]
            tang = nb - bp
            tang = tang / (np.linalg.norm(tang) + 1e-9)
            nrm = p3(-tang[1], tang[0])
            for sgn in (1, -1):
                q = bp + nrm * sgn * 0.8
                if not inside(q[:2], CAVE) and not inside(q[:2], SKY):
                    for j in range(2):
                        d = RNG.uniform(0.7, 3.2)
                        st = bp + nrm * sgn * d + tang * RNG.uniform(-1, 1)
                        L = RNG.uniform(0.8, 2.6)
                        pts = [st, st + tang * L * 0.5 + nrm * RNG.uniform(-0.2, 0.2), st + tang * L]
                        m = VMobject().set_z_index(-35)
                        m.set_points_smoothly(pts); m.set_fill(opacity=0)
                        cracks.append(m)
                        self.add(m)
                    break

        def cave_air(t, cam):
            c, w, z = cam
            air.set_fill(keys(AIRK, t, sm), 1)
            air.set_stroke(width=2.4 * z ** 0.8)
            for m in cracks:
                m.set_stroke("#3A2A1F", 1.6 * z ** 0.8, opacity=0.6)
        A(cave_air)

        # ---------------- light: fire glow, wall glow, daylight from the mouth
        fire_glow = Glow(self, z=-20, rmax=16, core=0.0, gop=0.12, n=30)
        wall_glow = Glow(self, z=-21, rmax=11, core=0.0, gop=0.11, n=30)
        mouth_glow = Glow(self, z=-19, rmax=28, core=0.0, gop=0.075, n=34)
        flames = []
        for k, (dx, h, wd, col) in enumerate([(0, 2.4, 1.3, "#C9643A"), (-0.5, 1.7, 0.9, "#D9833F"),
                                              (0.55, 1.9, 0.9, "#D9833F"), (0, 1.6, 0.8, EMBER),
                                              (0.05, 0.9, 0.45, "#F6DDA0")]):
            m = VMobject().set_z_index(-8 + k)
            m.set_stroke(width=0)
            flames.append((m, dx, h, wd, col, RNG.uniform(0, 6)))
            self.add(m)
        logs = VGroup(
            Line(p3(-1.4, -11.2), p3(1.3, -10.6)), Line(p3(-1.2, -10.6), p3(1.4, -11.2)),
        ).set_stroke("#3A2A1F", 9).set_z_index(-9)
        self.add(logs)
        flare = Glow(self, z=40, rmax=26, core=0.0, gop=0.24, n=34)

        def light(t, cam):
            c, w, z = cam
            lv = fire_level(t)
            fl = 1 + 0.08 * np.sin(t * 9.3) + 0.05 * np.sin(t * 23.1)
            fire_glow.set(FIRE + UP * 0.6, 1.1 * fl, EMBER, min(1.0, lv) * 0.9, "#B5652F")
            wall_glow.set(p3(0, 6.8), 1.0, "#8A5A35", min(1.0, lv) * fl * 0.8, "#8A5A35")
            mday = sm(seg(t, W(6, 2.0), W(7, 0.5))) * (1 - 0.6 * sm(seg(t, W(7, 1.0), W(7, 3.0)))) * (1 - 0.6 * sm(seg(t, B[9], W(9, 2.5))))
            mouth_glow.set(p3(46, 34.5), 1.0, "#EDE3C8", mday, "#D8D0BA")
            for m, dx, h, wd, col, ph in flames:
                hh = h * min(1.3, 0.25 + 0.75 * min(lv, 1.6)) * (1 + 0.18 * np.sin(t * 8 + ph) + 0.1 * np.sin(t * 17 + ph))
                tip = FIRE + p3(dx + 0.25 * np.sin(t * 5 + ph), hh)
                b = FIRE + p3(dx, 0)
                pts = [b + p3(-wd / 2, 0.1), b + p3(-wd / 2.4, hh * 0.35), tip, b + p3(wd / 2.4, hh * 0.35),
                       b + p3(wd / 2, 0.1), b + p3(0, -0.15)]
                m.set_points_smoothly(pts + [pts[0]])
                m.set_fill(col, 0.92)
            fx = max(0.0, lv - 1.0) / 3.2
            flare.set(FIRE + UP * 2, 2.0, "#FFF1D6", fx * 1.0, "#FFE2B0")
        A(light)

        embers = [(circle(-7), RNG.uniform(-1.2, 1.2), RNG.uniform(0, 1), RNG.uniform(0.6, 1.4), RNG.uniform(0, 6)) for _ in range(36)]
        for e in embers:
            self.add(e[0])
        wall_tex = []
        for k in range(34):
            x0 = RNG.uniform(-15, 13); y0 = RNG.uniform(2.5, 12)
            if not inside((x0, y0), CAVE):
                continue
            L = RNG.uniform(1.0, 3.5)
            pts = [p3(x0, y0), p3(x0 + L * 0.5, y0 + RNG.uniform(-0.3, 0.3)), p3(x0 + L, y0 + RNG.uniform(-0.4, 0.4))]
            m = VMobject().set_z_index(-18); m.set_points_smoothly(pts); m.set_fill(opacity=0)
            wall_tex.append(m); self.add(m)

        def embers_upd(t, cam):
            c, w, z = cam
            lv = min(1.0, fire_level(t))
            for m, dx, ph, sp, wob in embers:
                k = (t * 0.35 * sp + ph) % 1
                pos = FIRE + p3(dx + 0.6 * np.sin(t * 1.5 + wob) * k, 0.5 + 7.5 * k)
                place_circle(m, pos, 0.05 * (1 - 0.5 * k), "#F3C27A", lv * 0.9 * (1 - k) * seg(k, 0, 0.1))
            for m in wall_tex:
                m.set_stroke("#6A4A31", 1.6 * z ** 0.7, opacity=0.15 + 0.35 * lv)
        A(embers_upd)

        # ---------------- prisoners (seen from behind, like a cinema audience)
        prisoners = []
        for i, x in enumerate(PRIS_X):
            sh = VMobject().set_z_index(5)
            poly(sh, smooth_closed([(x - 1.45, -2.6), (x - 1.35, -1.6), (x - 0.8, -0.95), (x, -0.85),
                                     (x + 0.8, -0.95), (x + 1.35, -1.6), (x + 1.45, -2.6)], 3))
            hd = circle(6)
            prisoners.append((sh, sh.points.copy(), hd, x, i))
            self.add(sh, hd)
        chain = []
        for x in np.arange(-14.5, 12.6, 0.42):
            lk = Circle(radius=1).set_z_index(7)
            lk.set_fill(opacity=0)
            chain.append((lk, x, -2.75, 0.0, RNG.uniform(-1, 1), RNG.uniform(0.5, 1.5)))
            self.add(lk)
        laugh = []
        for x in PRIS_X:
            if x == FREED:
                continue
            for sgn in (-1, 1):
                a = Arc(radius=0.5, start_angle=(-0.6 if sgn > 0 else PI - 0.6), angle=1.2).set_z_index(8)
                laugh.append((a, a.copy(), x, sgn))
                self.add(a)

        def prisoners_upd(t, cam):
            c, w, z = cam
            show = sm(seg(t, W(1, 0.3), W(1, 1.6)))
            lv = min(1.0, fire_level(t))
            rim = mix("#2A1D14", "#8A5D3A", lv)
            for sh, base, hd, x, i in prisoners:
                gone = sm(seg(t, W(5, 3.0), W(5, 3.6))) if x == FREED else 0.0
                bob = 0.13 * np.sin(t * 15 + i) * env(t, W(9, 3.1), W(9, 4.7), 0.2, 0.4)
                turn = 0.18 * np.sin(t * 0.7 + i * 1.3)  # tiny idle motion
                sh.set_points(base + p3(0, bob * 0.4))
                sh.set_fill("#070504", show * (1 - gone))
                sh.set_stroke(rim, 1.6 * z ** 0.7, opacity=0.55 * show * (1 - gone))
                place_circle(hd, p3(x + 0.05 * turn, -0.25 + bob), 0.72, "#070504", show * (1 - gone))
                hd.set_stroke(rim, 1.6 * z ** 0.7, opacity=0.55 * show * (1 - gone))
            cshow = sm(seg(t, W(1, 1.4), W(1, 2.6)))
            brk = W(5, 1.6)
            for lk, x, y, vert, r1, r2 in chain:
                near = abs(x - FREED) < 0.7
                k = max(0.0, t - brk) if near else 0.0
                pos = p3(x + r1 * 1.8 * k, y + (2.2 * k - 4.0 * k * k) * r2)
                op = cshow * (1 - seg(k, 0.3, 1.0)) * seg(cshow * 30 - (x + 15) * 0.0, 0, 1)
                w0 = 0.3 if not vert else 0.18
                lk.become(Circle(radius=1)).stretch_to_fit_width(w0).stretch_to_fit_height(0.18 if not vert else 0.34)
                lk.move_to(pos).rotate(k * 7 * r1)
                lk.set_stroke("#7C6A55", 1.5 * z ** 0.7, opacity=op * 0.9).set_fill(opacity=0).set_z_index(7)
            for a, base, x, sgn in laugh:
                e = env(t, W(9, 3.2), W(9, 4.8), 0.2, 0.4)
                if e <= 0:
                    a.set_stroke(opacity=0); continue
                a.become(base).move_to(p3(x + sgn * (1.05 + 0.15 * np.sin(t * 12)), -0.2))
                a.set_stroke(CREAM, 2 * z ** 0.7, opacity=0.7 * e)
        A(prisoners_upd)

        # parapet (low wall between the walkway and the prisoners)
        parapet = VMobject().set_z_index(9)
        poly(parapet, [p3(-15.2, -7.0), p3(-15.4, -5.7), p3(-5, -5.55), p3(5, -5.6), p3(14.1, -5.75), p3(14.3, -7.0), p3(0, -7.1)])
        joints = VGroup(*[Line(p3(x, -7.0), p3(x + 0.05, -5.65)) for x in np.arange(-13.5, 13.5, 1.9)]).set_z_index(9)
        self.add(parapet, joints)

        def parapet_upd(t, cam):
            c, w, z = cam
            lv = min(1.0, fire_level(t))
            parapet.set_fill("#1A120D", 1).set_stroke(mix("#2A1D14", "#7A5232", lv), 1.6 * z ** 0.7)
            joints.set_stroke(mix("#1A120D", "#4A3323", lv), 1.4 * z ** 0.7)
        A(parapet_upd)

        # ---------------- carriers, objects and their shadows on the wall
        tc = {"bird": W(3, 3.5), "tree": W(3, 4.85), "flower": W(3, 6.2)}
        passes = [(k, tc[k], 0.8) for k in ("bird", "tree", "flower")]
        passes += [("bird", W(4, 4.6), 0.8), ("tree", W(4, 7.6), 0.8)]
        passes += [("bird", W(9, 5.6), 0.8), ("flower", W(9, 8.2), 0.8)]
        carriers = []
        for kind, tcen, sp in passes:
            nparts = len(OBJ[kind](0))
            objm = [VMobject().set_z_index(12) for _ in range(nparts)]
            shad = [VMobject().set_z_index(-15) for _ in range(nparts)]
            pen = [VMobject().set_z_index(-16) for _ in range(nparts)]
            pole = Line(ORIGIN, UP).set_z_index(11)
            body = [VMobject().set_z_index(10) for _ in range(5)]
            hd = circle(10)
            for m in objm + shad + pen + body:
                m.set_stroke(width=0)
            for m in body:
                m.set_fill(opacity=0)
            self.add(*objm, *shad, *pen, pole, *body, hd)
            carriers.append(dict(kind=kind, tc=tcen, sp=sp, objm=objm, shad=shad, pen=pen, pole=pole, body=body, hd=hd))

        def carriers_upd(t, cam):
            c, w, z = cam
            lv = min(1.0, fire_level(t))
            for C in carriers:
                x = C["sp"] * (t - C["tc"])
                vis = seg(-abs(x), -16.5, -13.5) * seg(t, W(1, 0.0), W(1, 1.0)) * (1 - sm(seg(t, W(5, 0.5), W(5, 3.0)))) if t < W(9, 0) else seg(-abs(x), -16.5, -13.5)
                if vis <= 0:
                    for m in C["objm"] + C["shad"] + C["pen"]:
                        m.set_fill(opacity=0)
                    for m in C["body"]:
                        m.set_stroke(opacity=0)
                    C["pole"].set_stroke(opacity=0); C["hd"].set_fill(opacity=0)
                    continue
                ph = t * 4.2
                feet = p3(x, -9.2)
                # carrier silhouette (walking right, seen from behind the fire)
                hip = feet + p3(0, 1.05); neck = feet + p3(0.08, 1.85)
                legs = [[hip, hip + p3(0.42 * np.sin(ph + s), -0.55), hip + p3(0.55 * np.sin(ph + s) + 0.05, -1.05)] for s in (0, PI)]
                arm_up = [neck, neck + p3(0.3, 0.45), neck + p3(0.35, 1.05)]
                arm2 = [neck, neck + p3(-0.25 * np.sin(ph), -0.45), neck + p3(-0.3 * np.sin(ph), -0.9)]
                lines = [[neck, hip]] + legs + [arm_up, arm2]
                for m, pts in zip(C["body"], lines):
                    m.set_points_as_corners(pts)
                    m.set_stroke("#1C130D", 6 * 1.0, opacity=vis)
                place_circle(C["hd"], neck + p3(0.05, 0.32), 0.3, "#1C130D", vis)
                top = neck + p3(0.35, 2.6)
                C["pole"].put_start_and_end_on(neck + p3(0.35, 1.0), top)
                C["pole"].set_stroke("#3A2A1F", 3, opacity=vis)
                ocent = top + p3(0, 0.55)
                polys = OBJ[C["kind"]](t)
                col = mix("#2A1D14", OBJ_COL[C["kind"]], lv)
                for m, s, pn, pp in zip(C["objm"], C["shad"], C["pen"], polys):
                    P = np.array(pp) + ocent
                    poly(m, list(P)); m.set_fill(col, vis)
                    Sp = FIRE + (P - FIRE) * KPROJ
                    on_wall = seg(-abs(Sp[:, 0].mean()), -15.5, -12) * lv
                    poly(s, list(Sp)); s.set_fill("#0A0604", 0.88 * vis * on_wall)
                    Sq = FIRE + (P - FIRE) * KPROJ * 1.015 + p3(0, 0.05)
                    poly(pn, list(Sq)); pn.set_fill("#0A0604", 0.3 * vis * on_wall)
        A(carriers_upd)

        # ---------------- the freed prisoner
        limbs = [VMobject().set_z_index(20) for _ in range(5)]
        for m in limbs:
            m.set_fill(opacity=0)
        fhead = Circle(radius=1).set_z_index(21)
        eyes = [circle(22) for _ in range(2)]
        aura = Glow(self, z=18, rmax=5, core=0.0, gop=0.09, n=18)
        self.add(*limbs, fhead, *eyes)

        def figure(t, cam):
            c, w, z = cam
            vis = sm(seg(t, W(5, 3.0), W(5, 3.6)))
            if vis <= 0:
                for m in limbs: m.set_stroke(opacity=0)
                fhead.set_stroke(opacity=0); fhead.set_fill(opacity=0)
                for e in eyes: e.set_fill(opacity=0)
                aura.set(ORIGIN, 0.01, CREAM, 0)
                return
            s = fig_s(t)
            feet = fpos(s)
            v = fig_s(t + 0.05) - fig_s(t - 0.05)
            walking = cl(abs(v) * 8)
            facing = np.sign(v) if abs(v) > 0.004 else (1.0 if t > W(7, 0.5) and t < W(9, 0) else 0.0)
            if t > W(9, 3.0):
                facing = 0.0
            h = 2.4 if feet[1] < 0 or t > W(9, 2) else 2.6
            ph = s * 1.6
            a = 0.5 * np.sin(ph) * walking
            f = facing
            hip = feet + p3(0, 0.48 * h)
            neck = feet + p3(0.05 * f * h, 0.84 * h)
            hc = feet + p3(0.07 * f * h, 0.94 * h)
            if f == 0:
                legs = [[hip, hip + p3(-0.1 * h, -0.24 * h), feet + p3(-0.12 * h, 0)],
                        [hip, hip + p3(0.1 * h, -0.24 * h), feet + p3(0.12 * h, 0)]]
            else:
                legs = []
                for sgn in (1, -1):
                    aa = sgn * a
                    knee = hip + 0.26 * h * p3(f * np.sin(aa), -np.cos(aa))
                    foot = knee + 0.25 * h * p3(f * np.sin(aa * 0.5 - 0.15 * walking), -np.cos(aa * 0.5))
                    legs.append([hip, knee, foot])
            sh_ = neck + p3(0, -0.04 * h)
            shield = env(t, W(5, 4.4), W(5, 7.4), 0.3, 0.8)
            embrace = env(t, W(8, 5.6), W(9, 0.0), 0.8, 0.6)
            arms = []
            for sgn in (1, -1):
                if f == 0:
                    down = [sh_, sh_ + p3(sgn * 0.14 * h, -0.17 * h), sh_ + p3(sgn * 0.17 * h, -0.34 * h)]
                else:
                    aa = -sgn * a
                    down = [sh_, sh_ + 0.18 * h * p3(f * np.sin(aa), -np.cos(aa)), sh_ + 0.18 * h * p3(f * np.sin(aa), -np.cos(aa)) + 0.17 * h * p3(f * np.sin(aa + 0.4), -np.cos(aa + 0.4))]
                down = np.array(down)
                if sgn == 1 and shield > 0:
                    up = np.array([sh_, sh_ + p3(0.16 * h * (f if f else 1), 0.02 * h), hc + p3(0.1 * h * (f if f else 1), 0.04 * h)])
                    down = down * (1 - shield) + up * shield
                if embrace > 0:
                    ff = f if f else 1
                    up = np.array([sh_, sh_ + p3(ff * 0.12 * h + sgn * 0.08 * h, 0.14 * h), sh_ + p3(ff * 0.22 * h + sgn * 0.14 * h, 0.32 * h)])
                    down = down * (1 - embrace) + up * embrace
                arms.append(list(down))
            dl = daylight(t)
            col = mix(CREAM, "#2B2420", dl * 0.85)
            for m, pts in zip(limbs, [[neck, hip]] + legs + arms):
                m.set_points_as_corners(pts)
                m.set_stroke(col, 3.2 * min(z, 1.6) ** 0.7, opacity=vis)
            fhead.become(Circle(radius=0.08 * h)).move_to(hc).set_z_index(21)
            fhead.set_stroke(col, 3.2 * min(z, 1.6) ** 0.7, opacity=vis).set_fill(opacity=0)
            front = 1.0 if f == 0 else 0.0
            sq = shield
            for k, e in enumerate(eyes):
                place_circle(e, hc + p3((k - 0.5) * 0.07 * h, 0.005 * h), 0.012 * h * (1 - 0.7 * sq), col, vis * front)
            glow_on = sm(seg(t, W(7, 4.0), W(7, 7.0)))
            aura.set(hc + DOWN * 0.4 * h, 0.9, "#F2D49A", vis * glow_on * (0.5 + 0.5 * (1 - dl)))
        A(figure)

        # ---------------- outside: tree, flowers, grass, birds
        tree_b = p3(64, 32)
        branches = []
        trng = np.random.default_rng(9)

        def grow(p, ang, ln, d):
            if d > 6:
                return
            e = p + ln * p3(np.cos(ang), np.sin(ang))
            branches.append((p, e, d))
            n = 2 if d < 2 else trng.choice([2, 3])
            for k in range(n):
                spread = (k - (n - 1) / 2) * trng.uniform(0.4, 0.6)
                grow(e, ang + spread + trng.uniform(-0.12, 0.12), ln * trng.uniform(0.68, 0.8), d + 1)
        grow(tree_b, PI / 2, 2.5, 0)
        brs = []
        for (p, e, d) in branches:
            ln = Line(p, e).set_z_index(-38)
            brs.append((ln, d)); self.add(ln)
        leaves = []
        for (p, e, d) in branches:
            if d >= 5:
                for k in range(2):
                    lc = circle(-37)
                    leaves.append((lc, e + p3(*trng.uniform(-0.35, 0.35, 2)), trng.uniform(0.14, 0.26),
                                   trng.choice(SAGE + [OCHRE, ROSE]), trng.uniform(0, 0.9)))
                    self.add(lc)
        flowers = []
        for j, x in enumerate([54.5, 56.2, 70.5, 72.8, 76]):
            st = Line(p3(x, 32), p3(x + 0.1, 33.0 + 0.3 * (j % 2))).set_z_index(-38)
            pts = [circle(-37) for _ in range(6)]
            self.add(st, *pts)
            flowers.append((st, pts, x, j))
        blades = []
        for x in np.arange(47.5, 130, 0.32):
            m = VMobject().set_z_index(-39); m.set_fill(opacity=0)
            blades.append((m, x + RNG.uniform(-0.1, 0.1), RNG.uniform(0.3, 1.0), RNG.uniform(-0.3, 0.3), RNG.uniform(0, 6)))
            self.add(m)
        birds = []
        for k in range(5):
            m = VMobject().set_z_index(-36); m.set_fill(opacity=0)
            birds.append((m, k)); self.add(m)

        def world_out(t, cam):
            c, w, z = cam
            sc = keys(SKYK, t, sm)
            dark = mix(sc, "#1E1915", 0.85)
            for ln, d in brs:
                ln.set_stroke(dark, max(9 - d * 1.3, 1.5) * 1.0, opacity=1)
            pop = sm(seg(t, W(7, 3.5), W(7, 4.6)))
            for lc, pos, r, col, dl in leaves:
                a = eout(seg(t, W(7, 3.4) + dl, W(7, 3.9) + dl))
                place_circle(lc, pos + p3(0.06 * np.sin(t * 1.4 + dl * 7), 0), r * (0.55 + 0.45 * a),
                             mix(dark, col, a), 0.9)
            for st, pts, x, j in flowers:
                st.set_stroke(dark, 2.5)
                top = st.get_end()
                a = eout(seg(t, W(7, 3.8) + 0.15 * j, W(7, 4.6) + 0.15 * j))
                for k, pc in enumerate(pts):
                    ang = k * TAU / 6 + j
                    place_circle(pc, top + 0.2 * a * p3(np.cos(ang), np.sin(ang)), 0.15 * (0.4 + 0.6 * a),
                                 mix(dark, [ROSE, OCHRE, "#B98276", "#D8B07A", ROSE][j], a), 0.95)
            for m, x, h, lean, ph in blades:
                b = p3(x, 32)
                sw = 0.1 * np.sin(t * 1.3 + ph + x * 0.4)
                tip = b + p3(lean + sw, h)
                m.set_points(np.array([b, b + p3(0, h * 0.45), tip + p3(-0.4 * (lean + sw), -0.2 * h), tip]))
                m.set_stroke(dark, 2.0, opacity=0.9)
            for m, k in birds:
                tb = t - (W(7, 4.4) + 0.35 * k)
                e = env(t, W(7, 4.4) + 0.35 * k, W(8, 8.0), 0.4, 1.0)
                if tb <= 0 or e <= 0:
                    m.set_stroke(opacity=0); continue
                cen = p3(49 + 3.2 * tb + 1.5 * k, 39 + 0.9 * tb + 1.3 * k + 0.4 * np.sin(tb * 1.3 + k))
                fl = 0.6 * np.sin(t * 7 + k * 1.7)
                s = 0.55
                pts = [cen + s * p3(-1, 0.35 + fl), cen + s * p3(-0.45, 0.15 + 0.4 * fl), cen,
                       cen + s * p3(0.45, 0.15 + 0.4 * fl), cen + s * p3(1, 0.35 + fl)]
                m.set_points_smoothly(pts)
                m.set_stroke(dark, 3.0 * max(1, z ** 0.6), opacity=e)
        A(world_out)

        # ---------------- learning is turning: the journey glows; the empty cup
        jpts = [fpos(s) + p3(0, 1.0) for s in np.linspace(0, FL(16), 300)]
        jpts += [p3(56 + (SUN_X - 56) * k, 33.2 + (46 - 33.2) * sm(k)) for k in np.linspace(0, 1, 120)[1:]]
        JP = np.array(jpts)
        journey = VMobject().set_z_index(30); journey.set_fill(opacity=0)
        self.add(journey)
        spark = Glow(self, z=32, rmax=6, core=1.0, gop=0.16, n=16)

        def journey_upd(t, cam):
            c, w, z = cam
            a = io(seg(t, W(8, 0.6), W(8, 2.9)))
            if a <= 0.002:
                journey.set_stroke(opacity=0); spark.set(ORIGIN, 0.01, CREAM, 0); return
            n = max(2, int(len(JP) * a))
            journey.set_points_as_corners(JP[:n])
            fade = 1 - 0.75 * sm(seg(t, B[9] - 0.5, W(9, 1.0)))
            journey.set_stroke(OCHRE, 8 * z ** 0.8, opacity=0.55 * fade)
            k = io(seg(t, W(8, 5.6), W(8, 7.9)))
            e = env(t, W(8, 5.6), W(8, 8.6), 0.3, 0.7)
            p = JP[min(len(JP) - 1, int(k * (len(JP) - 1)))]
            spark.set(p, 0.16 * z ** 0.8, "#FFF4DC", e, OCHRE)
        A(journey_upd)

        cup = VGroup(
            Line(p3(14, 33), p3(14.8, 28.6)), Line(p3(18.6, 33), p3(17.8, 28.6)),
            Line(p3(14.8, 28.6), p3(15.8, 28.6)), Line(p3(16.8, 28.6), p3(17.8, 28.6)),
        ).set_z_index(30)
        self.add(cup)
        drops = []
        for k in range(16):
            d = circle(31)
            drops.append((d, RNG.uniform(15.4, 17.2), k * 0.13, RNG.uniform(0, 1)))
            self.add(d)

        def cup_upd(t, cam):
            c, w, z = cam
            e = env(t, W(8, 2.9), W(8, 5.9), 0.4, 0.6)
            cup.set_stroke(CREAM, 3 * z ** 0.8, opacity=0.85 * e)
            for d, x, dl, r in drops:
                tt = t - W(8, 3.1) - dl
                if tt <= 0 or e <= 0:
                    d.set_fill(opacity=0); continue
                y = 37 - 7 * tt * tt - 3 * tt
                op = e * (1 - seg(y, 29, 24))
                place_circle(d, p3(x + (16.3 - x) * seg(y, 33, 29) * 0.4, y), 0.22, CREAM, op * 0.9)
        A(cup_upd)

        # ---------------- the reveal: the cave was inside a head all along
        HEAD = [(-0.30, -0.80), (-0.30, -0.62), (-0.40, -0.40), (-0.43, -0.12), (-0.40, 0.12), (-0.30, 0.32),
                (-0.14, 0.46), (0.06, 0.51), (0.24, 0.45), (0.37, 0.30), (0.42, 0.14), (0.44, 0.04),
                (0.42, -0.005), (0.45, -0.05), (0.52, -0.13), (0.555, -0.18), (0.50, -0.215),
                (0.465, -0.225), (0.475, -0.265), (0.45, -0.30), (0.465, -0.33), (0.44, -0.37),
                (0.43, -0.42), (0.40, -0.47), (0.30, -0.52), (0.22, -0.58), (0.20, -0.80)]
        HS, HO = 110, p3(-0.2, 35.1)
        hpts = [HO + HS * p3(x - 0.42, y + 0.01) + p3(46.2, -1.1) - HO for x, y in HEAD]
        hpts = [p3(46 + HS * (x - 0.42), 34 + HS * (y + 0.005)) for x, y in HEAD]
        head = VMobject().set_z_index(35); head.set_fill(opacity=0)
        head.set_points_smoothly(hpts)
        head_base = head.copy()
        self.add(head)

        def head_upd(t, cam):
            c, w, z = cam
            a = io(seg(t, W(10, 3.0), W(10, 7.6)))
            if a <= 0.001:
                head.set_stroke(opacity=0); return
            head.pointwise_become_partial(head_base, 0, a)
            head.set_stroke(CREAM, 3.4 * z ** 0.85, opacity=0.85)
        A(head_upd)

        # ---------------- master clock
        state = {"t": T0}

        def master(_m, dt):
            state["t"] += dt
            t = state["t"]
            cam = camera_state(t)
            c, w, z = cam
            frame.set_width(w)
            frame.move_to(c)
            self.bg.stretch_to_fit_width(w * 1.2).stretch_to_fit_height(w * 9 / 16 * 1.2).move_to(c)
            for f in self.actors:
                f(t, cam)

        clock = Mobject()
        clock.add_updater(master)
        frame.add_updater(lambda m, dt: None)
        self.add(frame, clock)
        master(clock, 0)
        if os.environ.get("STILL"):
            self.wait(1 / config.frame_rate)
        else:
            self.wait(T1 - T0)
