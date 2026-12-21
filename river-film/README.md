# The River — a one-shot motion film (manim)

A ~1:45 narrated film about life as a river: one drop, a stream, rushing, stones,
the bend, seasons, letting go, giving, and the sea. It is one continuous camera
move through a single drawn world, with no cuts or slides.

- `film.py` is the manim scene. Every frame is a pure function of the clock, so it renders in parallel chunks.
- `timeline.py` sets narration timing (from `durations.json`).
- `tts.py` generates narration with Google Cloud TTS, Chirp 3 HD voice `en-US-Chirp3-HD-Achernar`.
- `mix.py` mixes voice, a soft ambient bed and drop and stone accents.
- `subs.py` writes the small subtitle strip (ASS).
- `render.sh` renders 8 chunks in parallel and joins them. `post.sh` adds bloom, grain, vignette, subtitles and loudness → `the_river.mp4`.

Rebuild: `python tts.py` (needs SA creds), then `python mix.py && python subs.py && ./render.sh && ./post.sh`.

## Vertical 9:16 (Shorts)

The same film, with the camera re-framed for a tall frame (`VERT=1` in `film.py`). The view is tighter on the river, wider for the bend and the finale, and the subtitles sit above the Shorts UI.

Rebuild: `VERT=1 python subs.py && ./render_v.sh && ./post_v.sh` → `the_river_shorts.mp4` (1080×1920).
