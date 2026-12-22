# The Ship of Theseus — a one-shot motion film (manim)

A 2:16 narrated explainer of the Ship of Theseus, the old puzzle about identity through change. It uses the same engine as `river-film`, `cave-film` and `ubuntu-film`: one continuous camera journey, and every frame is a pure function of the clock.

1. **At sea.** Theseus's ship is drawn plank by plank and sails into the harbour of Athens.
2. **The harbour.** Suns and moons race overhead and the planks rot. Each old plank is lifted out and floats away, and a new one drops in. A counter in the corner falls from 16 to 0.
3. **The question.** The hull explodes apart, leaving only its dashed shape. A timeline scrubs back and forth asking which plank was one too many.
4. **Hobbes.** The floating old planks fly together into a second ship, so there are now two ships.
5. **You.** The camera rises into the stars. You are a mosaic of cells that change colour, surrounded by thoughts, tastes, friends and dreams that change too. A child appears in a photograph. The cells scatter, leaving only the shape, and new versions of you form one after another, each joined to the last (Locke's thread of memory).
6. **The voyage.** The thread descends into the sea and becomes the wake of the ship, which keeps being rebuilt as it sails into the sunrise.

Files: `theseus.py` (scene), `timeline.py`, `tts.py` (Chirp 3 HD "Achernar", rate 0.88), `mix.py`, `subs.py`, `render_sample.sh`, `post.sh`, `still.sh`, `sheet.py`.

Rebuild: `python tts.py && python mix.py && python subs.py && ./render_sample.sh 0 <END> full 8 && ./post.sh build/raw_full.mp4 the_ship.mp4`.
