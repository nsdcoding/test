# The Myth of Sisyphus — a three.js film

A 4:16 narrated philosophy film on Albert Camus's *The Myth of Sisyphus* (1942). It is rendered entirely in three.js and uses the "Vivid" look: a rich colour field for each chapter, real objects drawn in 3D, calm Inter Display headlines, one gold accent, and a boulder that travels through the whole film with no cuts.

1. **The hook.** A faceless figure pushes the boulder up a faceted mountain at night. The stone reaches the top and rolls all the way back down. Title.
2. **Corinth.** A temple rises, and Death's hourglass is bound in chains. "Pointless work, without end": a light runs up the trail forever.
3. **1942.** Ash falls and a glowing crack opens in the ground.
4. **The absurd.** Question rings rise into a silent starfield under a passing moon. A warm orb ("the human need for meaning") meets a cold one ("the silent world").
5. **Three ways out.** Three paths fork. One leads into darkness, one is a stair into light that dissolves, and the gold path of revolt stays.
6. **The walk down.** At sunset the figure walks down, glowing: "stronger than his rock".
7. **Your boulder.** A clock-face track carries an alarm clock, a bus, a laptop, a meal, a bed, emails, dishes, laundry and bills, while the figure pushes the stone around it. Then "Live it awake."
8. **Freedom and passion.** Chains fall from the stone, and flowers bloom up the whole mountain.
9. **The end.** The summit at sunrise: "One must imagine Sisyphus happy." The stone rolls down, and he walks down after it.

Files:
- `script.json`, `tts.py`: Chirp 3 HD "Achernar" voice at rate 0.9.
- `timing.py`: line timing, caption chunks and word cue anchors, written to `web/tl.js`.
- `web/film.js`: the whole world. Every frame is a pure function of t.
- `shot.js`: headless Chromium renderer (`sheet`, `still`, `render`).
- `mix.py`: pads, wind, clock ticks, chain clinks and chimes (no stone sounds).
- Finishing pass: an HDR render target, bloom, depth of field, an ACES grade with a warm/cool split, chromatic fringe, a vignette and grain, plus far mountain ranges, clouds, grass and drifting dust.
- `render.sh`: 4 parallel workers, then mux and loudnorm.

Rebuild: `npm i && python tts.py && python timing.py && python mix.py && ./render.sh`
