# The Cave — Plato's allegory as a one-shot motion film (manim)

A 1:41 narrated explainer of Plato's Allegory of the Cave (*Republic*, Book VII).
It uses the same engine and style as `river-film`: one continuous camera move through a single drawn world.

- The cave is a "theatre": the shadow wall is at the top, the prisoners are seen from behind, and the fire and carriers are below them.
- The shadows are real projections from the fire: each carried object is scaled about the fire's position onto the wall.
- A freed prisoner climbs the tunnel into daylight, sees the real tree, birds and sun, then returns to the others.
- In the ending the camera pulls back to show that the whole cave sits inside a human head, with the cave mouth at the eye.

Files: `cave.py` (scene), `timeline.py`, `tts.py` (Chirp 3 HD "Achernar"), `mix.py`, `subs.py`, `render.sh`, `post.sh`.
Rebuild: `python mix.py && python subs.py && ./render.sh && ./post.sh` → `the_cave.mp4`.
