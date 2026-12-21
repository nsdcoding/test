"""The River - a single-shot motion film about life, rendered with manim.

Everything on screen is a pure function of the global clock T, so the film
can be rendered in parallel chunks (env T0/T1) and stitched together.
"""
import os
import numpy as np
from manim import *
from scipy.interpolate import CubicSpline, PchipInterpolator

from timeline import B, D, END

FW0 = 14.222  # default frame width
VERT = os.environ.get("VERT") == "1"   # 9:16 shorts version
ASP = 16 / 9 if VERT else 9 / 16       # frame height / frame width

# ------------------------------------------------------------------ helpers
def cl(x):
    return float(min(1.0, max(0.0, x)))

def sm(x):
    x = cl(x); return x * x * (3 - 2 * x)

def io(x):
    x = cl(x); return x * x * x * (x * (6 * x - 15) + 10)

def eout(x):
    x = cl(x); return 1 - (1 - x) ** 3

def ein(x):
    x = cl(x); return x * x

def seg(t, a, b):
    return cl((t - a) / (b - a)) if b > a else float(t >= a)

def env(t, a, b, fi=0.6, fo=0.6):
    """1 between a and b with soft edges (fade-in starts at a, fade-out ends at b)."""
    return min(seg(t, a, a + fi), 1 - seg(t, b - fo, b))

def W(i, s):
    """time of second s inside narration line i"""
    return B[i] + s

def hexrgb(h):
    h = h.lstrip("#"); return np.array([int(h[k:k + 2], 16) / 255 for k in (0, 2, 4)])

def rgbhex(c):
    c = np.clip(c, 0, 1); return "#%02X%02X%02X" % tuple(int(round(v * 255)) for v in c)

def mix(a, b, k):
    return rgbhex(hexrgb(a) * (1 - k) + hexrgb(b) * k)

def keys(kv, t, ease=io):
    """interpolate between (time, value) keys with easing; values float/np/hex color"""
    if t <= kv[0][0]:
        return kv[0][1]
    for (t0, v0), (t1, v1) in zip(kv, kv[1:]):
        if t <= t1:
            k = ease((t - t0) / (t1 - t0)) if t1 > t0 else 1
            if isinstance(v0, str):
                return mix(v0, v1, k)
            return np.asarray(v0) * (1 - k) + np.asarray(v1) * k
    return kv[-1][1]

def p3(x, y):
    return np.array([x, y, 0.0])

# --------------------------------------------------------------- the river
P = np.array([
    (0, 0),                                                     # 0 first drop
    (3, -0.4), (6, 0.2), (9, -0.3), (12, 0),                    # 1-4 stream
    (14, -0.5), (16, 0.6), (18, -0.7), (20, 0.7), (22, -0.6), (24, 0.6),
    (26, -0.5), (28, 0.5), (30, -0.4), (32, 0.4), (34, -0.3), (36, 0.25),
    (39, 0), (42, 0),                                           # 5-18 rush
    (45, 0), (49, 0),                                           # 19-20 meets stone
    (50.2, -0.75), (51.5, -1.4), (52.6, -1.15), (53.3, -0.2), (54.4, 0.45),
    (56, 0.2), (58, 0), (60, 0),                                # 21-28 around
    (62, 1.5), (63.5, 4), (66, 5), (68, 3.5), (68.5, 0), (68, -3.5), (70, -5),
    (72.5, -4), (73.5, -1), (74, 2.5), (76, 4.5), (78.5, 3.5), (79.5, 0),
    (80.5, -3), (83, -3.5), (86, -1.5), (88, 0), (92, 0),       # 29-46 meander
    (96, 0.3), (100, -0.3), (104, 0.3), (108, 0),               # 47-50 seasons
    (112, -0.3), (116, 0.3), (120, 0), (122, 0),                # 51-54 nothing stays
    (126, 0.2), (130, -0.2), (134, 0.2), (138, -0.1), (142, 0), # 55-59 giving
    (146, 0), (150, 0),                                         # 60-61 the sea
], dtype=float)

_u = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
_cx, _cy = CubicSpline(_u, P[:, 0]), CubicSpline(_u, P[:, 1])
_uu = np.linspace(0, _u[-1], int(_u[-1] / 0.005))
_pts = np.stack([_cx(_uu), _cy(_uu)], 1)
_arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(_pts, axis=0), axis=1))])
STEP = 0.04
S = np.arange(0, _arc[-1], STEP)
RX = np.interp(S, _arc, _pts[:, 0])
RY = np.interp(S, _arc, _pts[:, 1])
R3 = np.stack([RX, RY, np.zeros_like(RX)], 1)
LC = np.interp(_u, _uu, _arc)  # arc length at each control point
LTOT = S[-1]

def at(l):
    return p3(np.interp(l, S, RX), np.interp(l, S, RY))

def ypath(x, lo=LC[54], hi=LC[61]):
    m = (S >= lo) & (S <= hi)
    return float(np.interp(x, RX[m], RY[m]))

# head (the traveller) arc-length over time: monotone smooth curve through keys
_HK = [
    (0, 0), (W(1, 2.0), 0), (W(1, 4.4), 3.2), (B[2], LC[4]),
    (W(2, 2.0), LC[6]), (B[3] - 0.3, LC[18]),
    (W(3, 2.0), LC[20]), (W(4, 0.4), LC[20]), (B[5] - 0.2, LC[28]),
    (B[6] - 0.6, LC[46]), (W(6, 3.6), LC[48]), (B[7], LC[50]),
    (B[8], LC[54]), (B[9], LC[59]), (W(9, 3.2), LC[61]), (END, LC[61]),
]
_hk_t = np.array([k[0] for k in _HK]); _hk_l = np.array([k[1] for k in _HK])
_hk_t, _idx = np.unique(_hk_t, return_index=True); _hk_l = _hk_l[_idx]
_HEAD = PchipInterpolator(_hk_t, _hk_l)

def headL(t):
    return float(_HEAD(min(max(t, 0), END)))

def head(t):
    return at(headL(t))

_tg = np.linspace(0, END, 6000)
_lg = np.array([headL(x) for x in _tg])
_xg = np.interp(_lg, S, RX)

def t_reach_x(x):
    """first time the head's x reaches x (giving section only)"""
    m = _tg > B[7]
    i = np.argmax(_xg[m] >= x)
    return float(_tg[m][i])

# ------------------------------------------------------------- the camera
OFF = [
    (0, (0, 1.4)), (W(0, 9.0), (0, 1.4)), (W(1, 3.0), (2.4, 0.4)), (B[2] + 2, (2.4, 0.2)),
    (B[3], (1.8, 0.2)), (W(3, 2), (1.6, 0.3)), (B[5], (1.5, 0.3)),
    (B[7], (2.0, 0.6)), (B[8] - 0.5, (2.0, 0.8)), (W(8, 4), (2.0, 1.6)),
    (B[9], (2.2, 1.0)),
]
OVR = [  # (time, weight, center)
    (0, 0, (0, 0)), (B[5] + 0.2, 0, (76, 0)), (W(5, 2.6), 1, (76, 0)),
    (B[6] - 1.2, 1, (76, 0)), (B[6] + 0.8, 0, (76, 0)),
    (W(8, 4.6), 0, (132.8, 1.75)), (W(8, 6.0), 1, (132.8, 1.75)), (W(8, 10.4), 1, (133.5, 1.75)),
    (W(9, 1.2), 0, (134, 1.5)),
    (W(9, 1.6), 0, (165, -1)), (W(9, 5.4), 1, (165, -1.0)),
    (W(10, 1.8), 1, (165, -1.0)), (W(10, 3.9), 1, (86, 1.5)), (END, 1, (85, 1.5)),
]
WID = [
    (0, 8.0), (W(0, 6.6), 8.0), (W(0, 10.2), 10.5), (W(1, 3), 12.0), (W(2, 2), 12.5),
    (B[3], 12.0), (W(3, 2.2), 11.0), (W(4, 1), 12.0), (B[5] + 0.2, 12.5),
    (W(5, 2.6), 34), (B[6] - 1.2, 34), (B[6] + 1.2, 14), (B[8], 14),
    (W(8, 3), 14.5), (W(9, 2.0), 15), (W(9, 5.4), 32), (W(10, 1.8), 32),
    (W(10, 3.9), 182), (END, 188),
]

def camera_state(t):
    # follow the head with a soft lag (weighted average over the recent past)
    ws = np.exp(-np.arange(8) * 0.45)
    f = sum(w * head(t - k * 0.16) for k, w in enumerate(ws)) / ws.sum()
    off = keys([(a, np.array([*b, 0.0])) for a, b in OFF], t, sm)
    if VERT:
        kv = float(keys(VK, t))
        off = off * np.array([kv, 1, 0])
    follow = f + off
    wt = float(keys([(a, b) for a, b, _ in OVR], t))
    oc = keys([(a, np.array([*c, 0.0])) for a, _, c in OVR], t)
    c = follow * (1 - wt) + oc * wt
    fw = float(keys(WID, t))
    z = fw / FW0
    if VERT:
        # narrower, taller frame; sizes stay pixel-consistent with the wide film
        fw = fw * kv
        z = fw / (FW0 * 9 / 16)
        if wt < 0.999:
            c = c - p3(0, 0.07 * fw * ASP * (1 - wt))  # keep the river a little above the captions
    # restless shake while rushing, thuds when stones land
    sh = 0.05 * env(t, W(2, 1.8), B[3] - 0.2, 1.0, 1.0)
    c = c + z * sh * p3(np.sin(t * 31) + np.sin(t * 17 + 2), np.cos(t * 27) + np.sin(t * 13))
    for ts in STONE_T:
        k = seg(t, ts, ts + 0.6)
        if 0 < k < 1:
            c = c + p3(0, 0.09 * (1 - k) ** 2 * np.sin(k * 40))
    return c, fw, z

# vertical frame width as a fraction of the wide frame's width
VK = [
    (0, 0.52), (B[5] + 0.2, 0.52), (W(5, 2.6), 0.76), (B[6] - 1.2, 0.76), (B[6] + 1.2, 0.52),
    (B[8], 0.52), (W(8, 4.6), 0.64), (W(9, 1.6), 0.62), (W(9, 5.4), 0.64), (W(10, 1.8), 0.64),
    (W(10, 3.9), 1.0), (END, 1.0),
]
if VERT:
    OVR = [(a, w, (x, y + (1.5 if x > 150 else 0))) for a, w, (x, y) in OVR]

STONE_T = [W(3, 1.5), W(3, 2.9), W(3, 4.2), W(3, 5.5)]

# ---------------------------------------------------------------- palette
BG = [
    (0, "#0F131B"), (B[1], "#111921"), (B[2], "#131C1F"), (B[3], "#1A1917"),
    (B[4], "#161C1B"), (B[5], "#131A23"), (W(6, 1.6), "#1A2431"), (W(6, 3.4), "#1F2A37"),
    (W(6, 5.0), "#2D2419"), (B[7] + 1, "#2A211B"), (B[8], "#17201A"), (B[9], "#1E1924"),
    (W(9, 5), "#2A1F2B"), (B[10], "#1C1622"), (END - 1, "#0E0C12"),
]
CORE = [
    (0, "#EDE6D3"), (W(6, 1.6), "#EDE6D3"), (W(6, 2.4), "#DCE8EF"), (W(6, 3.8), "#DCE8EF"),
    (W(6, 4.8), "#F3DBA8"), (B[7] + 2, "#F3DBA8"), (B[8], "#EDE6D3"), (B[9], "#F0DCCB"),
]
GLOW = [
    (0, "#9DBDB6"), (B[3], "#A7A39A"), (B[4], "#9DBDB6"), (W(6, 1.6), "#9DBDB6"),
    (W(6, 2.4), "#8EA8C2"), (W(6, 3.8), "#8EA8C2"), (W(6, 4.8), "#C9A36A"),
    (B[7] + 2, "#C9A36A"), (B[8], "#A9BE8F"), (B[9], "#C98B7E"),
]
CREAM = "#EDE6D3"
STONE = "#4A4641"
SAGE = ["#8FA27F", "#7D9277", "#A3B08A", "#6E8468"]
ROSE = "#C98B7E"
OCHRE = "#C9A36A"

RNG = np.random.default_rng(11)


def circle(z=0):
    c = Circle(radius=1, stroke_width=0, fill_opacity=1)
    c.set_z_index(z)
    return c


def place_circle(c, p, r, color, op):
    c.set_width(max(2 * r, 1e-4))
    c.move_to(p)
    c.set_fill(color, op)


class Glow:
    """a soft light: a solid core plus many faint discs whose overlap fades smoothly"""
    def __init__(self, scene, z=10, radii=(1, 2.2, 4.5), ops=(1, 0.22, 0.07), n=7):
        self.core_op = ops[0]
        rmax = radii[-1]
        self.gop = max(ops[1:]) if len(ops) > 1 else 0
        self.radii = [1] + list(np.geomspace(1.35, rmax, n))
        self.ops = [ops[0]] + [self.gop * 0.42] * n
        self.c = [circle(z - (0 if i == 0 else 1)) for i in range(len(self.radii))]
        scene.add(*self.c)

    def set(self, p, r, color, op, glowcolor=None):
        for i, c in enumerate(self.c):
            col = color if i == 0 or glowcolor is None else glowcolor
            place_circle(c, p, r * self.radii[i], col, op * self.ops[i])


class Ripple:
    def __init__(self, scene, center, t0, dur=3.2, w1=5.0, ratio=0.26, sw=2.2, op=0.6, color=CREAM, z=3):
        self.m = Circle(radius=1, stroke_width=sw, stroke_color=color).set_z_index(z)
        self.base = self.m.points.copy()
        self.center, self.t0, self.dur, self.w1, self.ratio, self.op = center, t0, dur, w1, ratio, op
        self.sw = sw
        scene.add(self.m)

    def update(self, t, cam):
        a = seg(t, self.t0, self.t0 + self.dur)
        if a <= 0 or a >= 1:
            self.m.set_stroke(opacity=0); return
        c = self.center(t) if callable(self.center) else self.center
        w = 0.1 + (self.w1 - 0.1) * eout(a)
        pts = self.base * np.array([w / 2, w / 2 * self.ratio, 0]) + c
        self.m.set_points(pts)
        self.m.set_stroke(opacity=self.op * (1 - a) ** 1.4, width=self.sw * (1 + 0.4 * (1 - a)))


def blob(r, n=11, jitter=0.13, seed=0):
    g = np.random.default_rng(seed)
    ang = np.linspace(0, 2 * np.pi, n, endpoint=False)
    rad = r * (1 + jitter * g.uniform(-1, 1, n))
    pts = [p3(np.cos(a) * q * 1.12, np.sin(a) * q * 0.88) for a, q in zip(ang, rad)]
    m = VMobject()
    m.set_points_smoothly(pts + [pts[0]])
    return m


def teardrop(s):
    tt = np.linspace(0, 2 * np.pi, 80)
    x = 0.62 * np.sin(tt) * np.sin(tt / 2) ** 1.3
    y = np.cos(tt) * 0.9
    m = VMobject()
    m.set_points_smoothly([p3(a * s, b * s) for a, b in zip(x, y)])
    return m


def cubic_pts(a, b, c, d):
    return np.array([a, b, c, d])


# =================================================================== SCENE
class Film(MovingCameraScene):
    def construct(self):
        T0 = float(os.environ.get("T0", 0))
        T1 = float(os.environ.get("T1", END))
        self.actors = []
        A = self.actors.append

        frame = self.camera.frame
        self.bg = Rectangle(width=1, height=1, stroke_width=0, fill_opacity=1).set_z_index(-100)
        self.add(self.bg)

        # ---------------- atmosphere: parallax dust + soft bokeh
        layers = []
        for (n, par, rmin, rmax, opmax, colors) in [
            (10, 0.10, 0.5, 1.8, 0.05, [OCHRE, ROSE, "#7E9AA8"]),
            (45, 0.25, 0.010, 0.022, 0.35, [CREAM]),
            (35, 0.55, 0.015, 0.03, 0.40, [CREAM, "#CFE0DC"]),
            (14, 1.6, 0.03, 0.05, 0.25, [CREAM]),
        ]:
            soft = rmax > 0.3
            dots = [[circle(-90) for _ in range(4)] if soft else circle(-20) for _ in range(n)]
            for d in dots:
                self.add(*(d if soft else [d]))
            layers.append(dict(dots=dots, par=par, base=RNG.uniform(0, 1, (n, 2)),
                               r=RNG.uniform(rmin, rmax, n), op=RNG.uniform(0.3, 1, n) * opmax,
                               ph=RNG.uniform(0, 6.28, n), col=[colors[i % len(colors)] for i in range(n)],
                               drift=RNG.uniform(-0.004, 0.004, (n, 2)) + np.array([0, 0.003])))

        def atmos(t, cam):
            c, fw, z = cam
            fh = fw * ASP
            fade_far = 1 - 0.85 * seg(fw, 20, 60)
            for L in layers:
                Wb, Hb = fw * 1.15, fh * 1.15
                for i, d in enumerate(L["dots"]):
                    u = (L["base"][i, 0] - c[0] * L["par"] / (FW0 * 1.15) + L["drift"][i, 0] * t) % 1
                    v = (L["base"][i, 1] - c[1] * L["par"] / (FW0 * 9 / 16 * 1.15) + L["drift"][i, 1] * t) % 1
                    edge = min(u, 1 - u, v, 1 - v) * 12
                    tw = 0.65 + 0.35 * np.sin(t * 0.9 + L["ph"][i])
                    pos = c + p3((u - 0.5) * Wb, (v - 0.5) * Hb)
                    o = L["op"][i] * tw * min(1, edge) * fade_far
                    if isinstance(d, list):
                        for q, dd in enumerate(d):
                            place_circle(dd, pos, L["r"][i] * z * (1 - 0.22 * q), L["col"][i], o * 0.4)
                    else:
                        place_circle(d, pos, L["r"][i] * z, L["col"][i], o)
        A(atmos)

        # ---------------- the river itself (three layered strokes)
        riv = [VMobject().set_z_index(z) for z in (1, 2, 3)]
        for r in riv:
            r.set_fill(opacity=0)
        self.add(*riv)

        def river(t, cam):
            c, fw, z = cam
            l = headL(t)
            n = int(l / STEP)
            sz = z ** 0.82
            if n < 2:
                for r in riv: r.set_stroke(opacity=0)
                return
            pts = np.vstack([R3[:n], at(l)[None]])
            core, glow = keys(CORE, t, sm), keys(GLOW, t, sm)
            widen = 1 + 0.6 * seg(t, B[8], B[9] + 3)
            for r, sw, op, col in zip(riv, (30, 10, 2.6), (0.10, 0.30, 0.95), (glow, glow, core)):
                r.set_points_as_corners(pts)
                r.set_stroke(col, width=sw * sz * widen, opacity=op)
        A(river)

        # ---------------- the traveller (head light)
        hg = Glow(self, z=12, radii=(1, 2.6, 6), ops=(1, 0.28, 0.08))

        def head_light(t, cam):
            c, fw, z = cam
            vis = seg(t, W(0, 9.1), W(0, 9.4)) * (1 - seg(t, W(9, 3.0), W(9, 4.2)))
            press = 1 + 0.35 * env(t, W(3, 5.4), W(4, 0.6), 0.3, 0.4) * (0.5 + 0.5 * np.sin(t * 9))
            breathe = 1 + 0.08 * np.sin(t * 2.1)
            hg.set(head(t), 0.07 * z ** 0.82 * press * breathe, keys(CORE, t, sm), vis, keys(GLOW, t, sm))
        A(head_light)

        # ======================= 0. a single drop
        drop = teardrop(0.16).set_stroke(width=0).set_fill(CREAM, 1).set_z_index(14)
        drop_base = drop.points.copy()
        dg = Glow(self, z=13, radii=(1, 2.4, 5), ops=(0, 0.25, 0.08))
        self.add(drop)

        def drop0(t, cam):
            form = eout(seg(t, W(0, 0.6), W(0, 2.2)))
            fall = seg(t, W(0, 6.9), W(0, 9.2))
            y = 2.2 + 0.06 * np.sin(t * 2.0) - 2.2 * ein(fall)
            x = 0.05 * np.sin(t * 1.3) * (1 - fall)
            wob = env(t, W(0, 3.9), W(0, 6.3), 0.3, 0.5)
            sx = 1 + 0.12 * wob * np.sin(t * 13)
            sy = (1 - 0.12 * wob * np.sin(t * 13)) * (1 + 0.35 * fall ** 2)
            alive = form * (1 - seg(t, W(0, 9.15), W(0, 9.35)))
            drop.set_points(drop_base * np.array([sx * form, sy * form, 1]) + p3(x, y))
            drop.set_fill(CREAM, alive)
            flick = 1 - 0.35 * env(t, W(0, 5.2), W(0, 6.3), 0.2, 0.3) * (0.5 + 0.5 * np.sin(t * 23))
            dg.set(p3(x, y - 0.04), 0.13 * max(form, 1e-3), CREAM, alive * flick, "#9DBDB6")
        A(drop0)
        for k, dt_ in enumerate((0, 0.45, 1.0, 1.7, 2.6)):
            A(Ripple(self, p3(0, 0), W(0, 9.25) + dt_, dur=3.8, w1=3.2 + 1.3 * k, op=0.55 - 0.07 * k).update)

        # ======================= 1. others - a stream
        others = [(2.2, 0.0), (4.4, 0.35), (6.3, 0.7), (8.4, 0.95), (10.2, 1.25), (5.3, 1.5), (11.3, 1.75)]
        for j, (x, d0) in enumerate(others):
            l_here = S[np.argmin(np.abs(RX[: int(LC[4] / STEP)] - x))]
            y_land = float(np.interp(l_here, S, RY))
            t_fall0, t_land = W(1, d0), W(1, d0 + 1.0)
            dm = teardrop(0.09).set_stroke(width=0).set_fill(CREAM, 1).set_z_index(9)
            base = dm.points.copy()
            gl = Glow(self, z=8, radii=(1, 3, 6), ops=(1, 0.25, 0.07))
            self.add(dm)

            def other(t, cam, dm=dm, base=base, gl=gl, x=x, y_land=y_land, t0=t_fall0, t1=t_land, l_here=l_here):
                f = seg(t, t0, t1)
                vis = seg(t, t0, t0 + 0.3) * (1 - seg(t, t1, t1 + 0.12))
                y = y_land + 4.5 * (1 - ein(f))
                dm.set_points(base * np.array([1, 1 + 0.5 * f, 1]) + p3(x, y))
                dm.set_fill(CREAM, vis)
                # a little pool of light waits for the stream, then joins it
                pool = seg(t, t1, t1 + 0.2) * (1 - seg(headL(t), l_here - 0.4, l_here + 0.6))
                gl.set(p3(x, y_land), 0.045, CREAM, pool * (0.8 + 0.2 * np.sin(t * 3 + x)), "#9DBDB6")
            A(other)
            A(Ripple(self, p3(x, y_land), t_land, dur=2.2, w1=1.8, op=0.45).update)

        # ======================= 2. rushing
        NL = 28
        sl = [Line(ORIGIN, RIGHT, stroke_color=CREAM).set_z_index(5) for _ in range(NL)]
        self.add(*sl)
        sl_y = RNG.uniform(-0.42, 0.42, NL); sl_len = RNG.uniform(0.5, 2.4, NL)
        sl_sp = RNG.uniform(22, 44, NL); sl_ph = RNG.uniform(0, 100, NL)

        def speed(t, cam):
            c, fw, z = cam
            fh = fw * ASP
            e = env(t, W(2, 1.9), B[3] - 0.2, 1.2, 1.4) * (1 + 0.6 * env(t, W(2, 6.5), W(2, 9.4), 0.3, 0.5))
            for i, ln in enumerate(sl):
                span = fw + 2 * sl_len[i] * z
                x = c[0] + fw / 2 + sl_len[i] * z - ((t * sl_sp[i] * z + sl_ph[i]) % span)
                y = c[1] + sl_y[i] * fh
                ln.put_start_and_end_on(p3(x, y), p3(x + sl_len[i] * z, y))
                ln.set_stroke(width=1.4 * z, opacity=0.22 * min(e, 1.6))
        A(speed)
        for ts in (6.65, 7.45, 8.6):
            A(Ripple(self, lambda t, ts=ts: head(W(2, ts)), W(2, ts), dur=1.6, w1=4.5, ratio=1, op=0.5, sw=2.5).update)

        # ======================= 3. stones
        stones = [  # (center, r, seed, land time)
            (p3(51.5, 0.3), 1.3, 1, STONE_T[0]),
            (p3(54.6, 2.05), 0.8, 2, STONE_T[1]),
            (p3(48.0, -1.75), 0.55, 3, STONE_T[2]),
        ]
        stone_mobs = []
        for (cen, r, seed, tl) in stones:
            body = blob(r, seed=seed).set_fill(STONE, 1).set_stroke("#6F6962", 2).set_z_index(6)
            hi = blob(r * 0.55, seed=seed + 9).set_fill("#8A8278", 0.18).set_stroke(width=0).set_z_index(7)
            hi.shift(p3(-0.22 * r, 0.25 * r))
            g = VGroup(body, hi)
            stone_mobs.append((g, g.get_center().copy(), cen, tl))
        door = VGroup(
            RoundedRectangle(corner_radius=0.16, width=1.1, height=2.2).set_fill(STONE, 1).set_stroke("#6F6962", 2),
            RoundedRectangle(corner_radius=0.1, width=0.7, height=0.75).set_fill(opacity=0).set_stroke("#6F6962", 1.5).shift(UP * 0.5),
            RoundedRectangle(corner_radius=0.1, width=0.7, height=0.75).set_fill(opacity=0).set_stroke("#6F6962", 1.5).shift(DOWN * 0.45),
            Circle(radius=0.06).set_fill("#9A9184", 1).set_stroke(width=0).shift(RIGHT * 0.36),
        ).set_z_index(6)
        stone_mobs.append((door, door.get_center().copy(), p3(54.5, -1.75), STONE_T[3]))
        for g, _, cen, tl in stone_mobs:
            g.move_to(cen + UP * 30)
            self.add(g)

        def stones_upd(t, cam):
            for g, _, cen, tl in stone_mobs:
                f = ein(seg(t, tl - 0.45, tl))
                bounce = 0.06 * np.sin(seg(t, tl, tl + 0.5) * np.pi) * (1 - seg(t, tl, tl + 0.5))
                soften = 1 - 0.06 * sm(seg(t, B[4], B[6]))  # water slowly rounds the stone
                g.move_to(cen + UP * (9 * (1 - f) + bounce))
                g.scale_to_fit_width(g.get_width() if not hasattr(g, "_w0") else g._w0 * soften)
        for g, *_ in stone_mobs:
            g._w0 = g.get_width()
        A(stones_upd)
        for (g, _, cen, tl) in stone_mobs:
            bottom = cen + DOWN * (g.get_height() / 2 * 0.95)
            A(Ripple(self, bottom, tl, dur=1.4, w1=g.get_width() * 2.2, ratio=0.22, op=0.4, color="#A7A39A").update)

        # ======================= 4. finding another way - wake lines curve around stones
        wakes = []
        for (cen, r, a0, a1, k) in [
            (p3(51.5, 0.3), 1.75, 1.15 * np.pi, 1.95 * np.pi, 0),
            (p3(51.5, 0.3), 2.1, 1.2 * np.pi, 1.9 * np.pi, 1),
            (p3(51.5, 0.3), 2.45, 1.25 * np.pi, 1.85 * np.pi, 2),
            (p3(54.6, 2.05), 1.2, 1.15 * np.pi, 1.75 * np.pi, 3),
            (p3(54.5, -1.75), 1.6, 0.25 * np.pi, 0.8 * np.pi, 4),
        ]:
            arc = Arc(radius=r, start_angle=a0, angle=a1 - a0, arc_center=cen,
                      stroke_color="#9DBDB6", stroke_width=2).set_z_index(4)
            base = arc.copy()
            wakes.append((arc, base, k))
            self.add(arc)

        def wake(t, cam):
            for arc, base, k in wakes:
                t0 = W(4, 1.4 + 0.35 * k)
                a = sm(seg(t, t0, t0 + 1.8))
                if a <= 0.001:
                    arc.set_stroke(opacity=0); continue
                shift = 0.12 * sm(seg(t, t0 + 1.8, t0 + 6)) * 0
                arc.pointwise_become_partial(base, max(0, (1 - a) * 0.0), a)
                fl = 0.55 + 0.25 * np.sin(t * 2.3 + k)
                arc.set_stroke(opacity=fl * (1 - 0.6 * seg(t, B[5] + 1, B[6])))
        A(wake)

        # ======================= 5. the bend is the path
        ghost = DashedLine(p3(60, 0), p3(92, 0), dash_length=0.5, dashed_ratio=0.45,
                           stroke_color="#A7A39A").set_z_index(2)
        self.add(ghost)

        def ghost_upd(t, cam):
            c, fw, z = cam
            e = env(t, W(5, 2.7), W(5, 4.9), 0.6, 1.2)
            ghost.set_stroke(width=2.4 * z, opacity=0.55 * e)
        A(ghost_upd)

        spark_tr = VMobject().set_z_index(11)
        spark_tr.set_fill(opacity=0)
        self.add(spark_tr)
        sg = Glow(self, z=15, radii=(1, 2.6, 6), ops=(1, 0.35, 0.1))

        def spark(t, cam):
            c, fw, z = cam
            a = seg(t, W(5, 4.5), B[6] - 0.2)
            vis = env(t, W(5, 4.5), B[6] + 0.3, 0.3, 0.6)
            l = LC[28] + (LC[46] - LC[28]) * io(a)
            lo = max(LC[28], l - 14)
            i0, i1 = int(lo / STEP), max(int(l / STEP), int(lo / STEP) + 2)
            spark_tr.set_points_as_corners(R3[i0:i1])
            spark_tr.set_stroke(OCHRE, width=9 * z ** 0.82, opacity=0.55 * vis)
            sg.set(at(l), 0.08 * z ** 0.82, "#F6E7C4", vis, OCHRE)
        A(spark)

        # ======================= 6. seasons - frost, then light
        NS = 55
        flakes = []
        for i in range(NS):
            s = RNG.uniform(0.05, 0.12)
            f = VGroup(*[Line(p3(-s, 0), p3(s, 0)).rotate(k * PI / 3) for k in range(3)])
            f.set_stroke("#DCE8EF", 1.6).set_z_index(16)
            flakes.append((f, f.copy(), RNG.uniform(92, 114), RNG.uniform(0, 1), RNG.uniform(0.35, 0.8),
                           RNG.uniform(0, 6.28), s))
            self.add(f)

        def snow(t, cam):
            c, fw, z = cam
            fh = fw * ASP
            e = env(t, W(6, 1.4), W(6, 4.4), 0.8, 1.0)
            for f, base, x0, ph, sp, rot, s in flakes:
                if e <= 0:
                    f.set_stroke(opacity=0); continue
                y = c[1] + fh / 2 + 0.3 - ((t * sp + ph * (fh + 0.6)) % (fh + 0.6))
                x = x0 + 0.3 * np.sin(t * 0.8 + rot)
                f.become(base).rotate(t * 0.5 + rot).move_to(p3(x, y))
                f.scale(0.4 + 0.6 * (1 - seg(t, W(6, 3.8), W(6, 4.6))))
                f.set_stroke(opacity=0.75 * e)
        A(snow)

        sun_discs = Glow(self, z=-6, radii=(1, 1.5, 2.6, 4.6), ops=(0.92, 0.16), n=16)
        rays = [Line(ORIGIN, RIGHT).set_z_index(-7) for _ in range(18)]
        self.add(*rays)

        def sun(t, cam):
            rise = eout(seg(t, W(6, 3.7), W(6, 6.0)))
            sett = sm(seg(t, W(7, 0.5), W(7, 6.5)))
            y = -1.2 + 4.0 * rise - 4.0 * sett
            vis = seg(t, W(6, 3.7), W(6, 4.4)) * (1 - seg(t, W(7, 4.5), W(7, 6.6)))
            cen = p3(106.5, y)
            col = mix("#E8B978", "#D9876E", sett)
            sun_discs.set(cen, 0.75, col, vis, col)
            for k, r in enumerate(rays):
                a = t * 0.08 + k * TAU / len(rays)
                L1, L2 = 1.3, 3.2 + 0.6 * np.sin(t * 0.7 + k * 1.7)
                r.put_start_and_end_on(cen + L1 * p3(np.cos(a), np.sin(a)), cen + L2 * p3(np.cos(a), np.sin(a)))
                r.set_stroke(col, 2.2, opacity=0.14 * vis)
        A(sun)

        # ======================= 7. nothing stays - a cloud of pain, flowers of joy
        cloud = []
        for k in range(7):
            cc = circle(-3)
            cloud.append((cc, p3(112.3 + RNG.uniform(-1.1, 1.1), 3.05 + RNG.uniform(-0.2, 0.3)),
                          RNG.uniform(0.38, 0.62), RNG.uniform(0, 6.28)))
            self.add(cc)
        rain = [Line(ORIGIN, DOWN * 0.3).set_z_index(-4) for _ in range(16)]
        self.add(*rain)
        rain_x = RNG.uniform(111.0, 113.6, 16); rain_ph = RNG.uniform(0, 1, 16)

        def pain(t, cam):
            form = sm(seg(t, B[7] - 1.6, B[7] + 0.2))
            go = sm(seg(t, W(7, 1.5), W(7, 2.9)))
            for cc, p, r, ph in cloud:
                d = p - p3(112.3, 3.1)
                pos = p + d * 1.6 * go + p3(0.6 * go, 0.3 * go + 0.05 * np.sin(t + ph))
                place_circle(cc, pos, r * (0.6 + 0.4 * form) * (1 - 0.5 * go), "#3E4048", 0.85 * form * (1 - go))
            for i, ln in enumerate(rain):
                k = (t * 1.6 + rain_ph[i]) % 1
                y = 2.6 - 2.3 * k
                ln.put_start_and_end_on(p3(rain_x[i] - 0.05 * k, y), p3(rain_x[i] - 0.08 * k, y - 0.28))
                ln.set_stroke("#8EA8C2", 1.5, opacity=0.45 * form * (1 - seg(t, W(7, 1.3), W(7, 2.4))) * (1 - k))
        A(pain)

        flowers = []
        for j, (x, h) in enumerate([(114.2, 1.05), (115.4, 0.75), (117.1, 1.25), (118.6, 0.85)]):
            yb = ypath(x, LC[50], LC[54]) + 0.3
            stem = VMobject().set_z_index(5); stem.set_fill(opacity=0)
            petals = [blob(0.13, n=7, jitter=0.05, seed=j * 10 + q).set_stroke(width=0).set_z_index(6) for q in range(6)]
            ctr = circle(7)
            self.add(stem, *petals, ctr)
            flowers.append((x, yb, h, stem, petals, ctr, j))

        def joy(t, cam):
            for x, yb, h, stem, petals, ctr, j in flowers:
                g = eout(seg(t, B[7] - 0.8 + 0.35 * j, B[7] + 0.6 + 0.35 * j))
                bloom = eout(seg(t, B[7] + 0.4 + 0.35 * j, B[7] + 1.5 + 0.35 * j))
                ts = W(7, 2.9) + 0.18 * j
                fly = t - ts
                wilt = sm(seg(t, W(7, 3.2), B[8] + 1))
                sway = 0.06 * np.sin(t * 1.4 + j)
                top = p3(x + sway + 0.25 * wilt, yb + h * g * (1 - 0.35 * wilt))
                stem.set_points(cubic_pts(p3(x, yb), p3(x, yb + h * g * 0.4), top + p3(-sway, -0.3 * h * g), top))
                stem.set_stroke(SAGE[j % 4], 2.4, opacity=0.9 * seg(t, B[7] - 0.8, B[7] - 0.5) * (1 - 0.7 * wilt))
                for q, pm in enumerate(petals):
                    ang = q * TAU / 6 + j
                    home = top + 0.16 * bloom * p3(np.cos(ang), np.sin(ang))
                    if fly > 0:
                        v = p3(0.9 + 0.25 * np.cos(ang + q), 0.45 + 0.2 * np.sin(q * 2.1))
                        pos = home + v * fly + p3(0, 0.12 * np.sin(fly * 3 + q))
                        rise = sm(seg(t, W(7, 4.2), W(7, 6.2)))
                        pos = pos + p3(0, 1.4 * rise * (1 + 0.3 * q) * fly / 4)
                        pm.move_to(pos)
                        shrink = 1 - 0.75 * seg(fly, 0.4, 2.2)
                        pm.set_width(0.26 * bloom * shrink)
                        col = mix(ROSE, "#F6E7C4", seg(fly, 0.8, 2.4))
                        pm.set_fill(col, 0.9 * (1 - seg(fly, 2.6, 4.6)))
                    else:
                        pm.move_to(home)
                        pm.set_width(max(0.26 * bloom, 1e-3))
                        pm.set_fill(ROSE, 0.85 * bloom)
                place_circle(ctr, top, 0.06 * bloom, OCHRE, bloom * (1 - seg(fly, 0, 1.2)) if fly > 0 else bloom)
        A(joy)

        # ======================= 8. giving - a field, a tree, a stranger
        blades = []
        for x in np.arange(122.6, 143.5, 0.13):
            x = x + RNG.uniform(-0.05, 0.05)
            yb = ypath(x)
            for side in (1, -1):
                m = VMobject().set_z_index(4 if side > 0 else 0)
                m.set_fill(opacity=0)
                self.add(m)
                blades.append((m, x, yb, side, RNG.uniform(0.22, 0.75), RNG.uniform(-0.25, 0.25),
                               RNG.choice(SAGE), RNG.uniform(0, 6.28), t_reach_x(x)))

        def field(t, cam):
            for m, x, yb, side, h, lean, col, ph, tr in blades:
                g = eout(seg(t, tr, tr + 0.9))
                if g <= 0:
                    m.set_stroke(opacity=0); continue
                b = p3(x, yb + 0.26 * side)
                sway = 0.08 * np.sin(t * 1.3 + ph + x * 0.6)
                tip = b + p3((lean + sway) * g, side * h * g)
                m.set_points(cubic_pts(b, b + p3(0, side * h * g * 0.45), tip + p3(-0.4 * (lean + sway) * g, -side * 0.2 * h * g), tip))
                op = 0.85 if side > 0 else 0.2
                glow_wave = 0.3 * env(t, tr + 0.2, tr + 1.6, 0.3, 0.9)
                m.set_stroke(mix(col, "#E1E8C8", glow_wave), 2.2, opacity=op * g)
        A(field)

        tree_x = 131.2
        tree_b = p3(tree_x, ypath(tree_x) + 0.3)
        branches = []
        trng = np.random.default_rng(5)

        def grow(p, ang, ln, d):
            if d > 6:
                return
            e = p + ln * p3(np.cos(ang), np.sin(ang))
            branches.append((p, e, d))
            n = 2 if d < 2 else trng.choice([2, 3])
            for k in range(n):
                spread = (k - (n - 1) / 2) * trng.uniform(0.42, 0.62)
                grow(e, ang + spread + trng.uniform(-0.12, 0.12), ln * trng.uniform(0.68, 0.8), d + 1)
        grow(tree_b, PI / 2, 1.05, 0)
        T_TREE = W(8, 5.6)
        br_mobs = []
        for (p, e, d) in branches:
            ln = Line(p, e, stroke_color="#BBAA8E", stroke_width=max(7 - d * 0.95, 1.1)).set_z_index(5)
            br_mobs.append((ln, p, e, d))
            self.add(ln)
        leaves = []
        for (p, e, d) in branches:
            if d >= 5:
                for k in range(2):
                    lc = circle(6)
                    leaves.append((lc, e + p3(*trng.uniform(-0.16, 0.16, 2)), trng.uniform(0.05, 0.1),
                                   trng.choice(SAGE + [OCHRE, ROSE]), trng.uniform(0, 0.8)))
                    self.add(lc)
        canopy = Glow(self, z=-2, radii=(1, 1.9), ops=(0, 0.05), n=10)

        def tree(t, cam):
            for ln, p, e, d in br_mobs:
                a = sm(seg(t, T_TREE + d * 0.22, T_TREE + d * 0.22 + 0.4))
                if a <= 0:
                    ln.set_stroke(opacity=0); continue
                ln.put_start_and_end_on(p, p + (e - p) * max(a, 0.01))
                ln.set_stroke(opacity=0.9)
            for lc, pos, r, col, dl in leaves:
                a = eout(seg(t, T_TREE + 1.3 + dl, T_TREE + 1.8 + dl))
                place_circle(lc, pos + p3(0.02 * np.sin(t * 1.5 + dl * 9), 0), r * a, col, 0.85 * a)
            canopy.set(tree_b + UP * 2.4, 1.6 * sm(seg(t, T_TREE + 1.2, T_TREE + 2.5)), "#C9D1A6", 1.0)
        A(tree)

        roots = []
        for k, (dx, dy) in enumerate([(-0.9, -1.2), (-0.4, -1.5), (0.15, -1.6), (0.6, -1.35), (1.0, -1.05)]):
            rm = VMobject().set_z_index(3); rm.set_fill(opacity=0)
            pts = cubic_pts(tree_b, tree_b + p3(dx * 0.2, dy * 0.4), tree_b + p3(dx * 0.8, dy * 0.6), tree_b + p3(dx, dy))
            base = rm.set_points(pts).copy()
            pulse = circle(4)
            self.add(rm, pulse)
            roots.append((rm, base, pts, pulse, k))

        def drink(t, cam):
            for rm, base, pts, pulse, k in roots:
                a = sm(seg(t, W(8, 6.3) + 0.1 * k, W(8, 7.2) + 0.1 * k))
                if a <= 0:
                    rm.set_stroke(opacity=0); pulse.set_fill(opacity=0); continue
                rm.pointwise_become_partial(base, 0, a)
                rm.set_stroke("#9DBDB6", 2.0, opacity=0.7 * (1 - 0.5 * seg(t, B[9], B[9] + 2)))
                # light travelling up the root
                q = (1 - ((t - W(8, 7.0)) * 0.7 + k * 0.2) % 1)
                b = bezier(pts)(q)
                place_circle(pulse, b, 0.04, "#DDEBE6", 0.8 * seg(t, W(8, 7.0), W(8, 7.3)) * (1 - seg(t, B[9] + 1, B[9] + 2.5)))
        A(drink)

        fx, fy = tree_x + 1.55, tree_b[1] - 0.02
        figure_parts = [
            [p3(fx - 0.02, fy + 0.78), p3(fx - 0.14, fy + 0.55), p3(fx - 0.2, fy + 0.38)],                  # back
            [p3(fx - 0.2, fy + 0.36), p3(fx + 0.2, fy + 0.62), p3(fx + 0.42, fy + 0.02)],                  # leg
            [p3(fx - 0.04, fy + 0.66), p3(fx + 0.12, fy + 0.5), p3(fx + 0.24, fy + 0.56)],                 # arm
            [p3(fx - 0.36, fy + 0.02), p3(fx + 0.62, fy + 0.02)],                                         # ground
        ]
        fig = []
        for pts in figure_parts:
            m = VMobject().set_z_index(8); m.set_fill(opacity=0)
            m.set_points_smoothly(pts)
            fig.append((m, m.copy()))
            self.add(m)
        fhead = Circle(radius=0.13, stroke_color=CREAM, stroke_width=2.6).set_z_index(8).move_to(p3(fx + 0.05, fy + 0.95))
        fhead_base = fhead.copy()
        self.add(fhead)
        fglow = Glow(self, z=-1, radii=(1, 1.8), ops=(0, 0.05), n=8)

        def stranger(t, cam):
            for k, (m, base) in enumerate(fig):
                a = sm(seg(t, W(8, 8.3) + 0.2 * k, W(8, 9.2) + 0.2 * k))
                if a <= 0:
                    m.set_stroke(opacity=0); continue
                m.pointwise_become_partial(base, 0, a)
                m.set_stroke(CREAM, 2.6, opacity=0.9 if k < 3 else 0.35)
            a = sm(seg(t, W(8, 8.2), W(8, 8.8)))
            fhead.pointwise_become_partial(fhead_base, 0, max(a, 1e-3))
            fhead.set_stroke(opacity=0.9 * (a > 0.002))
            fglow.set(p3(fx, fy + 0.6), 0.9 * a, OCHRE, a)
        A(stranger)

        # ======================= 9. the sea
        SEAL = [(k, VMobject().set_z_index(-1)) for k in (0.08, 0.16, 0.28, 0.45, 0.7, 1.0)]
        for _, m in SEAL:
            self.add(m)
        X0 = 144.0

        def depth(x):
            return 16 * sm((x - X0) / 26)

        sun2 = Glow(self, z=-5, radii=(1, 1.4, 2.4, 4.4), ops=(0.92, 0.16), n=16)
        glints = []
        for k in range(70):
            g = Line(ORIGIN, RIGHT).set_z_index(1)
            gx = RNG.uniform(150, 215); gy = -RNG.uniform(0.15, 7.5) ** 1.0
            glints.append((g, gx, gy, RNG.uniform(0, 6.28), RNG.uniform(0.15, 0.6)))
            self.add(g)
        refl = []
        for k in range(16):
            g = Line(ORIGIN, RIGHT).set_z_index(1)
            refl.append((g, -0.25 - k * 0.42, RNG.uniform(0, 6.28)))
            self.add(g)

        def sea_upd(t, cam):
            c, fw, z = cam
            xr = X0 + 130 * eout(seg(t, W(9, 3.3), W(9, 7.5)))
            xs = np.linspace(X0 - 1, max(xr, X0 - 0.9), 120)
            for k, m in SEAL:
                if xr <= X0 + 0.05:
                    m.set_fill(opacity=0); m.set_stroke(opacity=0); continue
                top = [p3(x, 0.02 + 0.03 * np.sin(x * 2 + t * 2)) for x in xs]
                bot = [p3(x, -depth(x) * k - 0.05) for x in xs[::-1]]
                m.set_points_as_corners(top + bot + [top[0]])
                m.set_fill(mix("#5A5B78", "#2A3044", k), 0.3).set_stroke(width=0)
            sy = 4.6 - 3.4 * sm(seg(t, B[9], END))
            sc = mix("#E7B47F", "#D9826E", seg(t, B[9], END))
            vis = seg(t, W(9, 3.0), W(9, 5.0))
            sun2.set(p3(172, sy), 1.0, sc, vis, sc)
            for g, gx, gy, ph, ln in glints:
                on = 1.0 if gx < xr and -gy < depth(gx) - 0.2 else 0.0
                w = ln * (1 - (-gy) / 9)
                g.put_start_and_end_on(p3(gx - w / 2, gy), p3(gx + w / 2, gy))
                g.set_stroke("#E9D6C2", 1.8, opacity=on * 0.35 * (0.5 + 0.5 * np.sin(t * 1.7 + ph)) * (1 - (-gy) / 9))
            for g, gy, ph in refl:
                on = 1.0 if xr > 175 else 0.0
                w = (1.5 - 0.06 * -gy * 2) * (0.6 + 0.4 * np.sin(t * 2.2 + ph))
                g.put_start_and_end_on(p3(172 - w / 2, gy), p3(172 + w / 2, gy))
                g.set_stroke(sc, 2.6, opacity=on * vis * 0.5 * (1 - (-gy) / 7.5))
        A(sea_upd)
        A(Ripple(self, p3(150, 0), W(9, 3.6), dur=5, w1=22, ratio=0.12, op=0.25).update)
        A(Ripple(self, p3(150, 0), W(9, 4.6), dur=5, w1=30, ratio=0.12, op=0.3).update)

        # ======================= 10. don't hold too tightly
        NR = 240
        ring = VMobject().set_z_index(18); ring.set_fill(opacity=0)
        self.add(ring)
        rg = Glow(self, z=19, radii=(1, 2.6, 6), ops=(1, 0.3, 0.08))
        RC = p3(165, 4.6)

        def ring_upd(t, cam):
            c, fw, z = cam
            vis = seg(t, W(10, 0.0), W(10, 0.6)) * (1 - seg(t, W(10, 3.0), W(10, 4.2)))
            if vis <= 0:
                ring.set_stroke(opacity=0); rg.set(RC, 0.01, CREAM, 0); return
            tight = sm(seg(t, W(10, 0.3), W(10, 2.0)))
            r = 2.4 - 1.65 * tight + 0.03 * np.sin(t * 25) * tight
            op = sm(seg(t, W(10, 2.0), W(10, 3.4)))
            th = np.linspace(0, TAU, NR)
            circ = np.stack([RC[0] + r * np.cos(th + PI), RC[1] + r * np.sin(th + PI), 0 * th], 1)
            xs = np.linspace(-6, 6, NR)
            wave = np.stack([RC[0] + xs * (1 + 0.6 * op), RC[1] + 0.35 * np.sin(xs * 1.2 - t * 3) * (1 - 0.3 * op), 0 * xs], 1)
            pts = circ * (1 - op) + wave * op
            ring.set_points_smoothly(pts[::3])
            ring.set_stroke(CREAM, 3.0 * z ** 0.8, opacity=0.85 * vis)
            free = sm(seg(t, W(10, 2.0), W(10, 4.0)))
            rg.set(RC + p3(2.5 * free, 2.5 * free), 0.09 * z ** 0.8 * (1 + 0.6 * tight), "#F6E7C4", vis, OCHRE)
        A(ring_upd)

        # Flow. Bend. Give. - the whole journey lights up
        hls = []
        for (l0, l1, tw, col) in [(LC[0], LC[18], W(10, 2.45), "#CFE0DC"), (LC[28], LC[46], W(10, 3.8), OCHRE),
                                  (LC[54], LC[59], W(10, 4.7), "#A9BE8F")]:
            m = VMobject().set_z_index(0); m.set_fill(opacity=0)
            i0, i1 = int(l0 / STEP), int(l1 / STEP)
            m.set_points_as_corners(R3[i0:i1])
            self.add(m)
            hls.append((m, tw, col))

        def journey(t, cam):
            c, fw, z = cam
            for m, tw, col in hls:
                e = seg(t, tw, tw + 0.5) * (1 - 0.6 * seg(t, tw + 0.6, tw + 2.5)) * (1 - seg(t, END - 2.5, END - 0.5))
                m.set_stroke(col, 34 * z ** 0.82, opacity=0.4 * e)
        A(journey)

        # the cycle: a little vapour rises from the sea and returns as rain to where it all began
        vg = Glow(self, z=20, radii=(1, 2.6, 6), ops=(1, 0.3, 0.08))
        vtr = VMobject().set_z_index(17); vtr.set_fill(opacity=0)
        self.add(vtr)
        BZ = [p3(168, 0.2), p3(150, 70), p3(20, 70), p3(0, 2.4)]
        bz = bezier(np.array(BZ))
        TV0, TV1 = W(10, 5.6), END - 2.2

        def vapour(t, cam):
            c, fw, z = cam
            a = io(seg(t, TV0, TV1))
            vis = seg(t, TV0, TV0 + 0.6) * (1 - seg(t, END - 1.4, END - 0.9))
            if vis <= 0:
                vtr.set_stroke(opacity=0); vg.set(BZ[0], 0.01, CREAM, 0); return
            if a < 1:
                p = bz(a)
            else:
                p = p3(0, 2.4 - 2.4 * ein(seg(t, TV1, TV1 + 0.6)))
            ss = np.linspace(max(0, a - 0.25), a, 60)
            vtr.set_points_smoothly([bz(s) for s in ss])
            vtr.set_stroke("#F6E7C4", 5 * z ** 0.82, opacity=0.35 * vis * (1 - seg(t, TV1 - 0.5, TV1 + 0.5)))
            vg.set(p, 0.09 * z ** 0.82, "#F6E7C4", vis, OCHRE)
        A(vapour)
        A(Ripple(self, p3(0, 0), TV1 + 0.6, dur=2.5, w1=60, ratio=0.3, op=0.5, sw=30).update)

        # ---------------- master clock
        state = {"t": T0}

        def master(_m, dt):
            state["t"] += dt
            t = state["t"]
            cam = camera_state(t)
            c, fw, z = cam
            frame.set_width(fw)
            frame.move_to(c)
            self.bg.stretch_to_fit_width(fw * 1.2).stretch_to_fit_height(fw * ASP * 1.2).move_to(c)
            self.bg.set_fill(keys(BG, t, sm), 1)
            for f in self.actors:
                f(t, cam)

        clock = Mobject()
        clock.add_updater(master)
        # the frame must count as "moving" so manim redraws every layer each frame
        frame.add_updater(lambda m, dt: None)
        self.add(frame, clock)
        master(clock, 0)
        if os.environ.get("STILL"):
            self.wait(1 / config.frame_rate)
        else:
            self.wait(T1 - T0)
