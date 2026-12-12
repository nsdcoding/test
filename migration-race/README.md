# Migration Race

A bird racing game for the browser. You fly the Manim blackbird (`../manim_bird/bird.py`) against three rival species rendered from the same model: Thistle the thrush, Ember the robin and Spark the starling.

Open `index.html` through any web server, for example `python3 -m http.server` from the repo root, then visit `/migration-race/`.

## How it plays

- **Hold** Space, ↑, W, the mouse or a finger to flap and climb. **Let go** to glide.
- **Speed is energy.** Gliding downhill builds speed, and climbing costs it. Flapping costs stamina, and gliding restores it.
- **Tailwind bands** (bright streaks) push you faster. Outside them there's usually a headwind. **Thermals** (rising swirls of leaves) lift you without flapping and restore stamina faster.
- **Golden rings** give a speed and stamina boost. Missing one costs about a quarter of your speed.
- **Hazards** stun you and cost speed: trees, sea stacks, pines, circling hawks, the ground and the sea. **Berries** refill stamina.
- **Tour:** three legs (Meadow Morning, Sea Cliffs, Mountain Pass) scored 10/6/4/2 points, with a champion at the end.
- **Quick race:** any single leg. Your best run on each leg is saved as a ghost that races alongside you.
- **Rival difficulty:** Relaxed, Normal or Hard. P or Esc pauses, M mutes.

## Under the hood

- One HTML file with no libraries. Canvas 2D, fixed 120 Hz physics step, responsive from phones to wide screens, Web Audio sound synthesised in the page.
- Each leg is generated from a fixed seed, so every racer and your ghost fly the identical course. Obstacles are always kept below the neighbouring rings, so a clean line always exists.
- All four birds share the same physics. Rivals are driven by a controller with a skill value that sets reaction time, aim accuracy, look-ahead and how often they misjudge an obstacle. They get no speed bonus on Relaxed or Normal and a 3% bonus on Hard.
- Best times and ghosts are kept in the browser's localStorage.
- `?debug` exposes `window.__race` for automated testing. `&speed=8` fast-forwards time.

## Sprites

```bash
python -m venv venv && venv/bin/pip install manim
venv/bin/python tools/render_species.py
```

This renders the four racers' 16-frame flap cycles on transparent backgrounds, adding species markings: the thrush's spotted breast, the robin's orange breast, and the starling's speckles and iridescent sheen. `hawk.png` and `berries.png` are copied from `../blackbird-game/assets/`.
