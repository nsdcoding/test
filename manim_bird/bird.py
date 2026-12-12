"""
A realistic-looking blackbird drawn and animated with Manim.

The bird is built entirely from vector shapes: individual tapered feathers with
colour gradients, a glossy body with scalloped feather texture, a yellow-orange
beak, an eye with a golden ring and orange feet. The wings are modelled in 3D
(each feather lives in the wing plane, which rotates about the body axis) and
projected with a little perspective, so the flapping foreshortens naturally.

Render:
    manim -pqh bird.py BlackbirdFlight          # 1080p
    manim -pql bird.py BlackbirdFlight          # quick preview
    manim -s  -qh bird.py BlackbirdPortrait     # single still frame
"""

from manim import *
import numpy as np

# --------------------------------------------------------------------------- #
#  Palette (sampled to match a common blackbird in flight)
# --------------------------------------------------------------------------- #
FEATHER_BASE = "#0c0c0e"
FEATHER_MID = "#1d1d21"
NEAR_TIP = "#9a8b7c"        # pale grey-brown tips on the near wing
FAR_TIP = "#8792a3"         # bluish grey underside of the far wing
TAIL_TIP = "#6f6760"
BODY_DARK = "#060607"
BODY_MID = "#121216"
BODY_GLOSS = "#2f3540"
BEAK_LIGHT = "#ffc61f"
BEAK_DARK = "#f08a00"
FOOT = "#e9962a"
FOOT_DARK = "#b9681a"

FLAP_PERIOD = 0.75           # seconds per wing beat
PITCH = 27 * DEGREES         # body tilted nose-up, as in the photo


# --------------------------------------------------------------------------- #
#  Small geometry helpers
# --------------------------------------------------------------------------- #
def unit(angle):
    return np.array([np.cos(angle), np.sin(angle)])


def rot2(v, angle):
    c, s = np.cos(angle), np.sin(angle)
    return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1]])


def to3(p):
    return np.array([p[0], p[1], 0.0])


def feather_outline(base, angle, length, width, curve=0.0, asym=0.15,
                    pointed=False, n=12):
    """Outline of a single tapered feather, in 2D, as a closed list of points."""
    d = unit(angle)
    nrm = np.array([-d[1], d[0]])
    left, right = [], []
    for u in np.linspace(0, 1, n):
        c = base + u * length * d + curve * (u ** 2) * length * nrm
        if u < 0.18:                         # quill end
            prof = 0.35 + 0.65 * (u / 0.18)
        elif u < 0.6:
            prof = 1.0
        else:                                # rounded or pointed tip
            t = (u - 0.6) / 0.4
            prof = (1 - t) ** 0.8 if pointed else np.sqrt(max(1 - t * t, 0))
        hw = width * prof
        left.append(c + hw * (1 + asym) * nrm)
        right.append(c - hw * (1 - asym) * nrm)
    return left + right[::-1]


def smooth_shape(points2d, colors, direction, stroke=None, stroke_w=0.6,
                 stroke_op=0.6, smooth=True):
    pts = [to3(p) for p in points2d]
    m = VMobject()
    if smooth:
        m.set_points_smoothly(pts + [pts[0]])
    else:
        m.set_points_as_corners(pts + [pts[0]])
    m.set_fill(colors, opacity=1)
    d = np.asarray(direction, dtype=float)[:2]
    nd = np.linalg.norm(d)
    m.set_sheen_direction(to3(d / nd) if nd > 1e-6 else RIGHT)
    if stroke:
        m.set_stroke(stroke, width=stroke_w, opacity=stroke_op)
    else:
        m.set_stroke(width=0)
    return m


def point_in_poly(p, poly):
    x, y = p
    inside = False
    for i in range(len(poly)):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % len(poly)]
        if (y1 > y) != (y2 > y):
            if x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
                inside = not inside
    return inside


# --------------------------------------------------------------------------- #
#  Wings (pseudo-3D)
# --------------------------------------------------------------------------- #
class WingModel:
    """
    A wing described in its own plane: a = along the body (+ forward),
    s = span (outwards from the shoulder). Elevation rotates that plane about
    the body axis; the result is projected with a small camera yaw/tilt and
    perspective, then pitched with the body.
    """

    def __init__(self, shoulder2d, shoulder_z, side, tip_color, scale=1.0):
        self.shoulder = np.array(shoulder2d)
        self.sz = shoulder_z
        self.side = side            # +1 near wing (towards camera), -1 far wing
        self.tip = tip_color
        self.k = scale

    def project(self, p, elev):
        a, s = p[0] * self.k, p[1] * self.k
        x = a
        y = s * np.sin(elev)
        z = self.side * s * np.cos(elev)
        # camera: small tilt (looking slightly down) and yaw
        tilt, yaw = 12 * DEGREES, 30 * DEGREES
        y, z = y * np.cos(tilt) - z * np.sin(tilt), y * np.sin(tilt) + z * np.cos(tilt)
        x, z = x * np.cos(yaw) - z * np.sin(yaw), x * np.sin(yaw) + z * np.cos(yaw)
        persp = 9.0 / (9.0 - (z + self.sz))
        v = rot2(np.array([x, y]) * persp, PITCH)
        return self.shoulder + v

    def build(self, elev, fold, spread):
        P = lambda q: self.project(q, elev)
        g = VGroup()
        wrist = np.array([0.18, 1.35])

        def hand(q):  # fold the hand about the wrist (backwards = CCW)
            return wrist + rot2(np.array(q) - wrist, fold)

        def add_feather(base, ang, L, W, colors, curve=0.0, pointed=False,
                        shaft=True, asym=0.15):
            loc = feather_outline(np.array(base), ang, L, W, curve, asym, pointed)
            pts = [P(q) for q in loc]
            b2 = P(base)
            t2 = P(np.array(base) + L * unit(ang))
            g.add(smooth_shape(pts, colors, t2 - b2, stroke="#050505",
                               stroke_w=0.6, stroke_op=0.4))
            if shaft:
                sh = Line(to3(P(np.array(base) + 0.05 * L * unit(ang))),
                          to3(P(np.array(base) + 0.85 * L * unit(ang))))
                sh.set_stroke("#b9b2aa", width=0.8, opacity=0.35)
                g.add(sh)

        prim_cols = [FEATHER_BASE, FEATHER_MID, FEATHER_MID, self.tip]
        sec_cols = [FEATHER_BASE, FEATHER_MID, interpolate_color(
            ManimColor(FEATHER_MID), ManimColor(self.tip), 0.75)]

        # --- primaries (outermost drawn first so inner ones overlap) -------
        n_p = 10
        for i in reversed(range(n_p)):
            t = i / (n_p - 1)                       # 0 inner .. 1 outer
            anchor = hand(wrist + t * np.array([-0.18, 0.85]))
            ang = (168 - 78 * t * spread) * DEGREES + fold
            L = 1.55 + 0.55 * np.sin(np.pi * (0.25 + 0.6 * t))
            add_feather(anchor, ang, L, 0.15, prim_cols, curve=0.05,
                        pointed=True, asym=0.25)

        # --- secondaries -----------------------------------------------------
        n_s = 11
        for i in reversed(range(n_s)):
            t = i / (n_s - 1)
            anchor = np.array([0.05 + 0.1 * t, 0.05 + 1.3 * t])
            ang = (183 - 12 * t) * DEGREES + 0.3 * fold * t
            add_feather(anchor, ang, 1.32 - 0.1 * t, 0.17, sec_cols,
                        curve=-0.04, asym=0.1)

        # --- greater coverts -------------------------------------------------
        cov_cols = [FEATHER_BASE, "#141417", "#26262a"]
        for i in reversed(range(12)):
            t = i / 11
            anchor = np.array([0.12, 0.1 + 1.25 * t]) if t < 0.85 else \
                hand(wrist + (t - 0.85) / 0.15 * np.array([-0.1, 0.5]))
            ang = (180 - 15 * t) * DEGREES + (fold if t >= 0.85 else 0)
            add_feather(anchor, ang, 0.85 - 0.1 * t, 0.17, cov_cols,
                        shaft=False, asym=0.0)

        # --- median / lesser coverts ----------------------------------------
        for i in reversed(range(10)):
            t = i / 9
            anchor = np.array([0.2, 0.1 + 1.2 * t])
            add_feather(anchor, (182 - 10 * t) * DEGREES, 0.55, 0.16,
                        [BODY_DARK, "#121215", "#1d1e22"], shaft=False, asym=0.0)

        # --- leading edge / marginal coverts (solid dark) --------------------
        edge = [np.array([0.3, -0.05]), np.array([0.32, 0.7]), wrist + [0.08, 0.02],
                hand(wrist + np.array([0.0, 0.55])),
                hand(wrist + np.array([-0.16, 0.6])),
                hand(wrist + np.array([-0.2, 0.05])),
                np.array([0.0, 1.0]), np.array([-0.05, 0.1])]
        pts = [P(q) for q in edge]
        g.add(smooth_shape(pts, [BODY_DARK, BODY_MID, "#272b33"],
                           P(np.array([0.3, 0.6])) - P(np.array([-0.05, 0.6]))))
        return g


# --------------------------------------------------------------------------- #
#  Static parts: tail, body, head, beak, eye, feet
# --------------------------------------------------------------------------- #
TAIL_BASE = np.array([-1.0, -0.52])


def build_tail(spread=1.0):
    g = VGroup()
    n = 13
    order = sorted(range(n), key=lambda i: -abs(i - (n - 1) / 2))  # outer first
    for i in order:
        t = i / (n - 1)
        ang = (178 + 70 * (t - 0.5) * spread + 35) * DEGREES
        L = 2.25 - 0.35 * abs(t - 0.5) * 2 + 0.08 * np.sin(i * 1.7)
        base = TAIL_BASE + 0.12 * unit(ang + PI / 2) * (t - 0.5)
        loc = feather_outline(base, ang, L, 0.2, curve=0.02 * (t - 0.5),
                              asym=0.05)
        cols = [FEATHER_BASE, FEATHER_MID, "#2a2a2c", TAIL_TIP]
        g.add(smooth_shape(loc, cols, unit(ang), stroke="#030303",
                           stroke_w=0.8, stroke_op=0.6))
        sh = Line(to3(base + 0.05 * L * unit(ang)), to3(base + 0.9 * L * unit(ang)))
        sh.set_stroke("#a79f96", width=0.8, opacity=0.3)
        g.add(sh)
    # upper tail coverts
    for i in range(7):
        t = i / 6
        ang = (213 + 40 * (t - 0.5)) * DEGREES
        loc = feather_outline(TAIL_BASE + [0.25, 0.08], ang, 0.9, 0.2)
        g.add(smooth_shape(loc, [BODY_DARK, BODY_DARK, "#16171b"], unit(ang)))
    return g


BODY_PTS = [
    (1.3, 1.22), (0.75, 1.0), (0.2, 0.68), (-0.35, 0.38), (-0.85, -0.02),
    (-1.22, -0.33), (-1.18, -0.68), (-0.75, -0.86), (-0.2, -0.88),
    (0.35, -0.7), (0.85, -0.36), (1.25, 0.06), (1.6, 0.45), (1.78, 0.78),
]
HEAD_C = np.array([1.48, 0.84])
HEAD_R = 0.44


def build_feet():
    g = VGroup()
    for dx, dy, s in [(0.0, 0.0, 1.0), (0.18, 0.06, 0.9)]:
        hip = np.array([-0.05 + dx, -0.7 + dy])
        knee = hip + np.array([0.18, -0.22]) * s
        leg = Line(to3(hip), to3(knee)).set_stroke(FOOT, width=7)
        g.add(leg)
        for ang, L in [(-20, 0.32), (10, 0.3), (-55, 0.26), (160, 0.2)]:
            a = ang * DEGREES
            p1 = knee + L * 0.55 * unit(a)
            p2 = p1 + L * 0.45 * unit(a - 70 * DEGREES)
            toe = VMobject().set_points_smoothly([to3(knee), to3(p1), to3(p2)])
            toe.set_stroke(FOOT, width=4.5)
            claw = Line(to3(p2), to3(p2 + 0.07 * unit(a - 120 * DEGREES)))
            claw.set_stroke("#2a1a0a", width=2.5)
            g.add(toe, claw)
        g.add(Dot(to3(knee), radius=0.04, color=FOOT_DARK))
    return g


def build_body():
    g = VGroup()
    body = smooth_shape(BODY_PTS, [BODY_DARK, BODY_MID, BODY_GLOSS], UP + 0.4 * RIGHT)
    head = Circle(radius=HEAD_R).move_to(to3(HEAD_C))
    head.set_fill([BODY_DARK, BODY_MID, "#363c48"], opacity=1).set_stroke(width=0)
    head.set_sheen_direction(UP + 0.3 * RIGHT)
    g.add(head, body)

    # glossy rim light along the back and crown
    rim = VMobject().set_points_smoothly([to3(p) for p in
                                          [(-0.8, 0.05), (-0.3, 0.42), (0.3, 0.75),
                                           (0.9, 1.08), (1.3, 1.29), (1.7, 1.17)]])
    rim.set_stroke("#6d7a90", width=3, opacity=0.25)
    g.add(rim)

    # feather texture: scattered scallops, lighter mottling on belly/flank
    rng = np.random.default_rng(7)
    poly = BODY_PTS
    count = 0
    while count < 170:
        p = np.array([rng.uniform(-1.2, 1.7), rng.uniform(-0.9, 1.1)])
        if not point_in_poly(p, poly) and np.linalg.norm(p - HEAD_C) > HEAD_R * 0.9:
            continue
        count += 1
        belly = p[1] < -0.25 and -1.0 < p[0] < 0.4
        col = "#7d7a77" if belly and rng.random() < 0.35 else "#333740"
        op = 0.3 if col == "#7d7a77" else 0.22
        r = rng.uniform(0.04, 0.08)
        arc = Arc(radius=r, start_angle=200 * DEGREES, angle=140 * DEGREES)
        arc.rotate(PITCH + PI, about_point=ORIGIN).move_to(to3(p))
        arc.set_stroke(col, width=1.0, opacity=op)
        g.add(arc)

    # --- beak ---------------------------------------------------------------
    upper = [(1.82, 1.0), (2.15, 0.96), (2.5, 0.87), (2.18, 0.84), (1.86, 0.8)]
    lower = [(1.86, 0.8), (2.18, 0.82), (2.38, 0.8), (2.1, 0.72), (1.84, 0.7)]
    g.add(smooth_shape(lower, [BEAK_DARK, "#e57d00"], RIGHT))
    g.add(smooth_shape(upper, [BEAK_DARK, BEAK_LIGHT, "#ffd75a"], UP + RIGHT))
    gape = VMobject().set_points_smoothly([to3(p) for p in
                                           [(1.84, 0.8), (2.15, 0.83), (2.42, 0.85)]])
    gape.set_stroke("#7a3c00", width=1.4)
    g.add(gape, Dot(to3((2.0, 0.92)), radius=0.018, color="#7a3c00"))

    # --- eye ------------------------------------------------------------------
    ec = to3((1.66, 0.93))
    g.add(Circle(radius=0.085).move_to(ec).set_fill("#e2a23a", 1).set_stroke(width=0))
    g.add(Circle(radius=0.064).move_to(ec).set_fill("#5a2a12", 1).set_stroke(width=0))
    g.add(Circle(radius=0.034).move_to(ec).set_fill("#050302", 1).set_stroke(width=0))
    g.add(Dot(ec + np.array([0.022, 0.022, 0]), radius=0.014, color=WHITE))
    return g


# --------------------------------------------------------------------------- #
#  The bird
# --------------------------------------------------------------------------- #
NEAR = WingModel((0.25, 0.5), 0.35, +1, NEAR_TIP, scale=1.15)
FAR = WingModel((0.75, 0.72), -0.35, -1, FAR_TIP, scale=0.95)

_STATIC = {}


def flap_state(t):
    """Elevation, hand fold and primary spread at time t (seconds)."""
    ph = (t / FLAP_PERIOD) % 1.0
    # quicker, powerful downstroke (first 45%), slower recovery
    if ph < 0.45:
        u = ph / 0.45
        elev = 78 - 118 * (0.5 - 0.5 * np.cos(np.pi * u))
        fold = 0.0
    else:
        u = (ph - 0.45) / 0.55
        elev = -40 + 118 * (0.5 - 0.5 * np.cos(np.pi * u))
        fold = 28 * np.sin(np.pi * u)
    spread = 1.0 - 0.25 * np.sin(np.pi * max(0, (ph - 0.45) / 0.55))
    return elev * DEGREES, fold * DEGREES, spread


def build_bird(t=None, elev=None, fold=0.0, spread=1.0):
    if t is not None:
        elev, fold, spread = flap_state(t)
    if "body" not in _STATIC:
        _STATIC["body"] = build_body()
        _STATIC["feet"] = build_feet()
    tail_spread = 1.0 + (0.08 * np.sin(2 * PI * t / FLAP_PERIOD) if t is not None else 0)
    return VGroup(
        FAR.build(elev, fold, spread),
        build_tail(tail_spread),
        _STATIC["feet"].copy(),
        _STATIC["body"].copy(),
        NEAR.build(elev, fold, spread),
    )


# --------------------------------------------------------------------------- #
#  Scenery
# --------------------------------------------------------------------------- #
def sky():
    bg = Rectangle(width=config.frame_width + 1, height=config.frame_height + 1)
    bg.set_fill(["#f3efe6", "#cfe3f1", "#8fbde3"], opacity=1).set_stroke(width=0)
    bg.set_sheen_direction(UP)
    return bg


def cloud(width, seed, opacity=0.5):
    rng = np.random.default_rng(seed)
    g = VGroup()
    for _ in range(9):
        r = rng.uniform(0.25, 0.55) * width / 3
        x = rng.uniform(-width / 2, width / 2) * 0.8
        y = rng.uniform(0, 0.25) * width / 3 - abs(x) * 0.15
        for k, s in enumerate([1.0, 0.8, 0.6]):
            e = Ellipse(width=2 * r * s * 1.4, height=2 * r * s)
            e.move_to([x, y, 0]).set_fill(WHITE, opacity * (0.25 + 0.2 * k))
            e.set_stroke(width=0)
            g.add(e)
    return g


# --------------------------------------------------------------------------- #
#  Scenes
# --------------------------------------------------------------------------- #
class BlackbirdPortrait(Scene):
    """Still frame in the pose of the reference photo."""

    def construct(self):
        self.add(sky())
        self.add(build_bird(elev=72 * DEGREES, fold=6 * DEGREES).move_to(ORIGIN))


class BlackbirdFlight(Scene):
    def construct(self):
        self.add(sky())

        # drifting clouds at two depths
        clouds = VGroup()
        for i, (x, y, w, sp, op) in enumerate([
            (-5, 2.6, 4.0, 0.6, 0.55), (3, 3.1, 3.0, 0.6, 0.5),
            (6, -2.6, 5.0, 1.4, 0.6), (-2, -3.2, 4.5, 1.4, 0.55),
            (9, 1.0, 3.5, 0.9, 0.45),
        ]):
            c = cloud(w, i, op).move_to([x, y, 0])
            c.speed = sp
            clouds.add(c)

        def drift(group, dt):
            if not getattr(self, "flying", False):
                return
            for c in group:
                c.shift(LEFT * c.speed * dt)
                if c.get_right()[0] < -config.frame_width / 2 - 0.5:
                    c.shift(RIGHT * (config.frame_width + c.width + 1))

        clouds.add_updater(drift)
        self.add(clouds)

        # ---------------------------------------------------------------- #
        # 1) Draw the bird: outlines first, then the plumage fills in
        # ---------------------------------------------------------------- #
        pose = build_bird(elev=72 * DEGREES, fold=6 * DEGREES)
        pose.move_to(ORIGIN)
        offset = pose.get_center() - build_bird(elev=72 * DEGREES,
                                                fold=6 * DEGREES).get_center()
        sketch = pose.copy()
        for m in sketch.family_members_with_points():
            m.set_fill(opacity=0).set_stroke("#1b1b1b", width=1.2, opacity=0.9)
        self.play(Create(sketch, lag_ratio=0.02), run_time=4)
        self.play(FadeIn(pose), FadeOut(sketch), run_time=1.5)
        self.wait(0.3)

        # ---------------------------------------------------------------- #
        # 2) Flight: flapping wings, body bob, clouds streaming past
        # ---------------------------------------------------------------- #
        clock = ValueTracker(0)
        # start the cycle at the raised-wing pose so the hand-off is seamless
        t0 = 0.0
        travel = ValueTracker(0)  # 0 = hovering in place, 1 = flown away

        def live_bird():
            t = clock.get_value() + t0
            ph = 2 * PI * t / FLAP_PERIOD
            b = build_bird(t)
            b.shift(offset + np.array([0, 0.12 * np.sin(ph - 0.6), 0]))
            b.rotate(2.5 * DEGREES * np.sin(ph - 1.0) + 3 * DEGREES * np.sin(t * 0.7))
            b.shift(np.array([0.35 * np.sin(t * 0.5), 0.25 * np.sin(t * 0.37), 0]))
            k = travel.get_value()
            if k > 0:
                b.scale(1 - 0.75 * k)
                b.shift(np.array([9 * k ** 1.6, 5 * k ** 1.6, 0]))
            return b

        bird = always_redraw(live_bird)
        self.remove(pose)
        self.add(bird)
        self.flying = True
        self.play(clock.animate.set_value(12), run_time=12, rate_func=linear)

        # ---------------------------------------------------------------- #
        # 3) Fly away into the sky
        # ---------------------------------------------------------------- #
        self.play(clock.animate.set_value(15), travel.animate.set_value(1),
                  run_time=3, rate_func=linear)
        self.wait(0.5)
