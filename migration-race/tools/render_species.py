"""
Render the racers for Migration Race from the Manim bird model
(../../manim_bird/bird.py): the blackbird plus three recoloured species.

Outputs in ../assets/: <species>.png (4x4 grid of 16 flap frames, 256 px cells,
transparent) and species.json (hitbox + palette swatches for the UI).

    python render_species.py        # run with the Manim virtualenv
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "manim_bird"))

from manim import Camera, VGroup, Ellipse, Dot, DEGREES, config  # noqa: E402
import bird as B  # noqa: E402

OUT = os.path.join(HERE, "..", "assets")
os.makedirs(OUT, exist_ok=True)
FRAMES, CELL, SS = 16, 256, 2
config.background_opacity = 0

DEFAULT = {k: getattr(B, k) for k in [
    "FEATHER_BASE", "FEATHER_MID", "NEAR_TIP", "FAR_TIP", "TAIL_TIP",
    "BODY_DARK", "BODY_MID", "BODY_GLOSS", "BEAK_LIGHT", "BEAK_DARK"]}

# chest/belly region, inside the body outline
BREAST = [(1.72, 0.72), (1.5, 0.58), (1.05, 0.36), (0.5, 0.02), (0.05, -0.42),
          (-0.3, -0.72), (0.2, -0.84), (0.7, -0.6), (1.1, -0.2), (1.42, 0.2),
          (1.66, 0.5)]

SPECIES = {
    "blackbird": {"name": "Blackbird", "colors": {}, "swatch": "#1b1b1f", "accent": "#ffb21a"},
    "thrush": {
        "name": "Thrush", "swatch": "#8a6a4a", "accent": "#f1e2c4",
        "colors": dict(FEATHER_BASE="#2e2116", FEATHER_MID="#5e4630", NEAR_TIP="#c9a77a",
                       FAR_TIP="#d8c3a0", TAIL_TIP="#a8885e", BODY_DARK="#4a3726",
                       BODY_MID="#7a5d40", BODY_GLOSS="#a8875f", BEAK_LIGHT="#6e5c48",
                       BEAK_DARK="#3a3028"),
        "breast": ["#d9c49a", "#efe2c2", "#fbf3df"], "spots": "#3a2a1a",
    },
    "robin": {
        "name": "Robin", "swatch": "#e2652a", "accent": "#ff9a4d",
        "colors": dict(FEATHER_BASE="#33281c", FEATHER_MID="#5f4c36", NEAR_TIP="#b8a07e",
                       FAR_TIP="#c9b494", TAIL_TIP="#8e7858", BODY_DARK="#4a3c2c",
                       BODY_MID="#6e5a44", BODY_GLOSS="#9a8466", BEAK_LIGHT="#4a4038",
                       BEAK_DARK="#2a241e"),
        "breast": ["#b8441a", "#e2652a", "#f6903e"],
    },
    "starling": {
        "name": "Starling", "swatch": "#2f4f5f", "accent": "#7ee0c4",
        "colors": dict(FEATHER_BASE="#0b0b12", FEATHER_MID="#1c1f2e", NEAR_TIP="#c8b48a",
                       FAR_TIP="#b8a882", TAIL_TIP="#8c7c62", BODY_DARK="#0a0a12",
                       BODY_MID="#1c2a34", BODY_GLOSS="#3f6e64", BEAK_LIGHT="#ffd84a",
                       BEAK_DARK="#e0a800"),
        "speckle": "#f2ead8", "sheen": "#6a3f7a",
    },
}


def apply_palette(colors):
    for k, v in {**DEFAULT, **colors}.items():
        setattr(B, k, v)
    B.NEAR.tip, B.FAR.tip = B.NEAR_TIP, B.FAR_TIP
    B._STATIC.clear()


def scatter(rng, poly, n, extra_ok=lambda p: True):
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    pts = []
    while len(pts) < n:
        p = np.array([rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys))])
        if B.point_in_poly(p, poly) and extra_ok(p):
            pts.append(p)
    return pts


def custom_body(spec):
    """Build the shared body, then layer species markings on top."""
    body = B.build_body()
    rng = np.random.default_rng(11)
    overlay = VGroup()
    if "breast" in spec:
        patch = B.smooth_shape(BREAST, spec["breast"], np.array([0.4, 1.0]))
        patch.set_fill(opacity=0.95)
        overlay.add(patch)
    if "spots" in spec:
        for p in scatter(rng, BREAST, 42, lambda p: p[0] < 1.55):
            e = Ellipse(width=0.07, height=0.1).move_to([p[0], p[1], 0])
            e.rotate(B.PITCH).set_fill(spec["spots"], 0.85).set_stroke(width=0)
            overlay.add(e)
    if "speckle" in spec:
        far = lambda p: np.linalg.norm(p - B.HEAD_C) > 0.12 and p[0] < 1.75
        for p in scatter(rng, B.BODY_PTS, 90, far):
            overlay.add(Dot([p[0], p[1], 0], radius=rng.uniform(0.012, 0.024),
                            color=spec["speckle"]).set_opacity(0.85))
        # purple-green iridescent sheen on the back
        sheen = B.smooth_shape([(-0.6, 0.15), (0.2, 0.62), (0.9, 0.98), (1.2, 1.12),
                                (0.9, 0.82), (0.2, 0.42), (-0.5, 0.0)],
                               [spec["sheen"], "#2f7a6a"], np.array([1, 0.4]))
        sheen.set_fill(opacity=0.45)
        overlay.add(sheen)
    # overlays sit under the beak and eye, which are the last 8 parts of the body
    head_parts = body[-8:]
    rest = body[:-8]
    return VGroup(*rest, overlay, *head_parts)


def snapshot(mob, center, size, px):
    cam = Camera(pixel_width=px * SS, pixel_height=px * SS, frame_width=size,
                 frame_height=size, frame_center=np.array([center[0], center[1], 0.0]),
                 background_opacity=0)
    cam.capture_mobjects([mob])
    return cam.get_image().resize((px, px), Image.LANCZOS)


def render(key, spec):
    apply_palette(spec["colors"])
    B._STATIC["body"] = custom_body(spec)
    B._STATIC["feet"] = B.build_feet()
    mobs = [B.build_bird(i * B.FLAP_PERIOD / FRAMES) for i in range(FRAMES)]
    lo = np.min([m.get_corner([-1, -1, 0]) for m in mobs], axis=0)
    hi = np.max([m.get_corner([1, 1, 0]) for m in mobs], axis=0)
    center, size = (lo + hi) / 2, max(hi[0] - lo[0], hi[1] - lo[1]) * 1.04
    sheet = Image.new("RGBA", (CELL * 4, CELL * 4), (0, 0, 0, 0))
    for i, m in enumerate(mobs):
        sheet.paste(snapshot(m, center, size, CELL), ((i % 4) * CELL, (i // 4) * CELL))
    sheet.save(os.path.join(OUT, key + ".png"), optimize=True)
    bx = [p[0] for p in B.BODY_PTS] + [B.HEAD_C[0] + B.HEAD_R]
    by = [p[1] for p in B.BODY_PTS]
    u = lambda x, y: (round((x - center[0]) / size + 0.5, 4), round(0.5 - (y - center[1]) / size, 4))
    return {"name": spec["name"], "swatch": spec["swatch"], "accent": spec["accent"],
            "body": [*u(min(bx), max(by)), *u(max(bx), min(by))]}


if __name__ == "__main__":
    meta = {"cell": CELL, "frames": FRAMES, "cols": 4, "flapPeriod": B.FLAP_PERIOD, "species": {}}
    for key, spec in SPECIES.items():
        print("rendering", key)
        meta["species"][key] = render(key, spec)
    with open(os.path.join(OUT, "species.json"), "w") as f:
        json.dump(meta, f, indent=2)
    print(json.dumps(meta, indent=2))
