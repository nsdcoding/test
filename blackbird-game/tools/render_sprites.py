"""
Render the game's sprites from the Manim bird model (../../manim_bird/bird.py).

Outputs (in ../assets/):
  blackbird.png  - player flap cycle, 4x4 grid of 16 frames, transparent
  hawk.png       - enemy flap cycle (re-coloured raptor), 4x4 grid, transparent
  berries.png    - collectible berry cluster
  feather.png    - golden feather power-up
  sprites.json   - frame size, frame count and hitbox info

Run with the Manim virtualenv:
  python render_sprites.py
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "manim_bird"))

from manim import (Camera, VGroup, Circle, Line, VMobject, DEGREES, ORIGIN,
                   config)
import bird as B

OUT = os.path.join(HERE, "..", "assets")
os.makedirs(OUT, exist_ok=True)

FRAMES = 16
CELL = 256          # pixels per frame cell
SS = 2              # supersample factor
config.background_opacity = 0


def snapshot(mob, center, size, px):
    cam = Camera(pixel_width=px * SS, pixel_height=px * SS,
                 frame_width=size, frame_height=size,
                 frame_center=np.array([center[0], center[1], 0.0]),
                 background_opacity=0)
    cam.capture_mobjects([mob])
    img = cam.get_image()
    return img.resize((px, px), Image.LANCZOS)


def flap_frames():
    ts = [i * B.FLAP_PERIOD / FRAMES for i in range(FRAMES)]
    return [B.build_bird(t) for t in ts]


def bounds(mobs):
    lo = np.min([m.get_corner([-1, -1, 0]) for m in mobs], axis=0)
    hi = np.max([m.get_corner([1, 1, 0]) for m in mobs], axis=0)
    return lo, hi


def sheet(mobs, name, flip=False):
    lo, hi = bounds(mobs)
    center = (lo + hi) / 2
    size = max(hi[0] - lo[0], hi[1] - lo[1]) * 1.04
    grid = Image.new("RGBA", (CELL * 4, CELL * 4), (0, 0, 0, 0))
    for i, m in enumerate(mobs):
        im = snapshot(m, center, size, CELL)
        if flip:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        grid.paste(im, ((i % 4) * CELL, (i // 4) * CELL))
        print(f"  {name} frame {i + 1}/{len(mobs)}")
    grid.save(os.path.join(OUT, name + ".png"), optimize=True)
    # body hitbox (ellipse around the body + head) in cell-relative units
    body = B.BODY_PTS
    bx = [p[0] for p in body] + [B.HEAD_C[0] + B.HEAD_R]
    by = [p[1] for p in body]
    to_u = lambda x, y: ((x - center[0]) / size + 0.5,
                         0.5 - (y - center[1]) / size)
    x0, y0 = to_u(min(bx), max(by))
    x1, y1 = to_u(max(bx), min(by))
    if flip:
        x0, x1 = 1 - x1, 1 - x0
    return {"cell": CELL, "frames": len(mobs), "cols": 4,
            "body": [round(x0, 4), round(y0, 4), round(x1, 4), round(y1, 4)],
            "worldSize": round(float(size), 4)}


def recolour_as_hawk():
    B.FEATHER_BASE, B.FEATHER_MID = "#2a1a10", "#5a3a22"
    B.NEAR_TIP, B.FAR_TIP, B.TAIL_TIP = "#e8d2a8", "#d9c4a0", "#c9a77a"
    B.BODY_DARK, B.BODY_MID, B.BODY_GLOSS = "#3a2414", "#6b4428", "#a8784a"
    B.BEAK_LIGHT, B.BEAK_DARK = "#4a4a50", "#202024"
    B.NEAR.tip, B.FAR.tip = B.NEAR_TIP, B.FAR_TIP
    B._STATIC.clear()


def berries():
    g = VGroup()
    stem = VMobject().set_points_smoothly(
        [np.array(p + (0,)) for p in [(0, 0.9), (0.05, 0.5), (-0.1, 0.1)]])
    stem.set_stroke("#4b3a1c", width=6)
    leaf = B.smooth_shape(B.feather_outline(np.array([0.02, 0.75]), 20 * DEGREES,
                                            0.7, 0.2, pointed=True),
                          ["#2f6b2a", "#5fa84a"], np.array([1, 0.3]))
    g.add(stem, leaf)
    for (x, y, r) in [(-0.32, -0.05, 0.3), (0.3, -0.12, 0.3), (0.0, -0.48, 0.32)]:
        c = Circle(radius=r).move_to([x, y, 0])
        c.set_fill(["#2a0a1e", "#7d1440", "#d63a6a"], 1).set_stroke("#1a0410", 1.5)
        c.set_sheen_direction(np.array([0.5, 1, 0]))
        hl = Circle(radius=r * 0.22).move_to([x + r * 0.35, y + r * 0.4, 0])
        hl.set_fill("#ffffff", 0.75).set_stroke(width=0)
        g.add(c, hl)
    return g


def golden_feather():
    g = VGroup()
    pts = B.feather_outline(np.array([-0.2, -1.0]), 78 * DEGREES, 2.2, 0.38,
                            curve=0.08, asym=0.2)
    g.add(B.smooth_shape(pts, ["#8a5a00", "#e7a91c", "#ffe27a"],
                         np.array([0.2, 1]), stroke="#5a3a00", stroke_w=1.5,
                         stroke_op=0.8))
    shaft = Line(np.array([-0.2, -1.1, 0]), np.array([0.25, 1.05, 0]))
    shaft.set_stroke("#fff3c4", width=3, opacity=0.9)
    g.add(shaft)
    return g


def single(mob, name, px=128):
    lo, hi = bounds([mob])
    size = max(hi[0] - lo[0], hi[1] - lo[1]) * 1.1
    snapshot(mob, (lo + hi) / 2, size, px).save(os.path.join(OUT, name + ".png"),
                                                 optimize=True)


if __name__ == "__main__":
    meta = {"flapPeriod": B.FLAP_PERIOD}
    print("player")
    meta["blackbird"] = sheet(flap_frames(), "blackbird")
    print("hawk")
    recolour_as_hawk()
    meta["hawk"] = sheet(flap_frames(), "hawk", flip=True)
    print("pickups")
    single(berries(), "berries")
    single(golden_feather(), "feather")
    with open(os.path.join(OUT, "sprites.json"), "w") as f:
        json.dump(meta, f, indent=2)
    print(json.dumps(meta, indent=2))
