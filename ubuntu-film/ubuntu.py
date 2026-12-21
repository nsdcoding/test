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
        r = r * br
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


# ------------------------------------------------------------- the camera
CAM = [  # (time, (cx, cy, width))
    (0, (0, 0.2, 7)), (W(0, 1.2), (0, 0.2, 8)), (W(0, 3.2), (0, 0.2, 14.5)),
    (B[2], (0, 0.2, 14)), (W(2, 3.2), (0, 0.2, 10.5)), (W(2, 5.4), (0, 0.2, 12)),
    (B[3] - 0.4, (17, 0.2, 17)), (W(3, 1.8), (34, 0.3, 12)), (B[4], (34, 0.1, 12.5)),
    (W(4, 5.0), (34, 0.0, 12)), (W(4, 8.4), (34, 0.0, 8.5)), (B[5] + 1.2, (34, 0.0, 9.5)),
    (W(5, 5.6), (34, 0.4, 16)), (B[6] + 0.3, (34, 0.4, 16)), (W(6, 3.4), (40, 0, 56)),
    (W(6, 11.8), (40, 0, 59)), (W(7, 0.6), (44, 0, 57)), (W(7, 4.8), (63, 0, 30)),
    (W(7, 7.5), (68, 0, 26)), (END, (68, 0, 26)),
]

def camera_state(t):
    cx, cy, w = keys([(a, np.array(v)) for a, v in CAM], t)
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
        A = self.actors.append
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
            return sm(seg(t, W(2, 4.4), W(2, 6.6)))

        def you_level(t):
            steps = [W(1, 0.2), W(1, 1.4), W(1, 2.8), W(1, 4.0), W(1, 5.8)]
            lv = 1.0 - 0.13 * sum(sm(seg(t, s, s + 0.7)) for s in steps)
            lv -= 0.2 * sm(seg(t, W(2, 0.3), W(2, 1.8)))
            lv -= 0.2 * sm(seg(t, W(2, 2.5), W(2, 4.0)))
            return lv + (1.0 - lv) * rewind(t)

        def region_a(t, cam):
            c, w, z = cam
            appear = sm(seg(t, 0.6, 2.4))
            lv = you_level(t)
            flick = 1 - 0.35 * env(t, W(2, 2.4), W(2, 4.6), 0.3, 0.4) * (0.5 + 0.5 * np.sin(t * 19))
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
        A(region_a)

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
        cogito.move_to(DC + DOWN * 1.95)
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
            cert = sm(seg(t, W(4, 7.7), W(4, 8.4)))
            mind.set(DC, 0.33 * (1 + 0.25 * cert), "#DDE6EE", on, t, 1.0, glow=0.7 + 0.8 * cert,
                     halo_hue="#BFD3E6")
            k = seg(t, W(4, 7.9), W(4, 9.3))
            pulse.set_width(max(0.1, 2 * 1.3 * eout(k))).move_to(DC)
            pulse.set_stroke("#FFFFFF", 2.4, opacity=0.8 * (1 - k) * (k > 0))
            cogito.set_opacity(env(t, W(4, 7.8), W(5, 3.0), 0.6, 0.8))
            for o, pos, hue, gaze, kk in others:
                ap = sm(seg(t, W(5, 5.6) + 0.12 * kk, W(5, 6.8) + 0.12 * kk))
                o.set(pos, 0.24, hue, ap * 0.8 * (1 - sm(seg(t, W(6, 1.5), W(6, 3.2)))), t, kk)
                g = sm(seg(t, W(5, 6.0), W(5, 7.2)))
                end = DC + (pos - DC) / np.linalg.norm(pos - DC) * 1.35
                gaze.put_start_and_end_on(DC, end)
                gaze.set_stroke("#DDE6EE", 1.4, opacity=0.5 * g * (1 - sm(seg(t, W(6, 1.5), W(6, 3.0)))))
        A(descartes)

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
                indep = env(t, W(6, 6.6), W(6, 8.4), 0.2, 0.6) * (0.5 + 0.5 * np.sin(t * 6 + C["ph"] * 3))
                selfm = env(t, W(6, 8.4), W(6, 10.5), 0.4, 0.8)
                sep = sm(seg(t, W(6, 10.6), W(6, 11.8))) * (1 - sm(seg(t, W(7, 1.0), W(7, 6.5))))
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
            dawn.set(EAST, 1.0, "#E8B97A", sm(seg(t, W(7, 0.0), W(7, 4.0))), "#D89A5E")
        A(city)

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
            self.bg.set_fill(keys(BG, t, sm), 1)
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
