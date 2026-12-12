# Blackbird: Dawn Flight

An endless side-scrolling flying game for the browser, starring the realistic blackbird drawn in Manim (`../manim_bird/bird.py`).

Open `index.html` through any web server, for example `python3 -m http.server`, then visit http://localhost:8000.

## How it plays

- **Hold** Space, ↑, W, the mouse or a finger to flap and climb. **Let go** to glide.
- Flapping drains **stamina** and gliding slowly restores it. If you run out you're too tired to flap until you've rested a little.
- **Berries** refill stamina. Collect them in quick succession for a score multiplier (up to x5).
- A **golden feather** gives a shield that blocks one hit.
- Dodge **trees**, **hanging vines**, **hawks** (a red marker warns you before one arrives), **lightning** (the dashed line and glow show how far the bolt will reach, so fly under it) and the **ground**.
- Three lives. The game speeds up over about 6 km, and the sky cycles from dawn through day and dusk to night.
- P or Esc pauses, M mutes. The game also pauses itself when the tab is hidden. Your best score is saved in the browser.

## Under the hood

- One HTML file, no libraries, no build step. Canvas 2D rendering with a fixed 120 Hz physics step, device-pixel-ratio scaling and responsive letterboxing from phones to ultrawide screens.
- All sound is synthesised live with Web Audio (flaps, berries, hits, thunder, hawk screeches, wind and a gentle generative melody), so there are no audio files.
- **Fair level generation:** the generator tracks which heights the bird can reach in the time before the next obstacle, and adjusts the obstacle so there's always a way through. Hawks lock their line about half a second before reaching you.
- `?debug` exposes the game state on `window.__blackbird` for automated testing. `?debug&god` makes the bird invulnerable.

## Sprites

`assets/` is generated from the Manim bird model:

```bash
python -m venv venv && venv/bin/pip install manim
venv/bin/python tools/render_sprites.py
```

This renders a 16-frame flap cycle for the blackbird, a recoloured hawk flipped to face left, and the berry and feather pickups, all on transparent backgrounds. If you change the bird in `bird.py`, rerun it to update the game.
