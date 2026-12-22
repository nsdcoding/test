# Ubuntu — "I am because we are" as a one-shot motion film (manim)

A 4:52 narrated explainer of the African philosophy of Ubuntu, set against Descartes' "I think, therefore I am".
It uses the same engine as `river-film` and `cave-film`: one continuous camera journey through a single world, and every frame is a pure function of the clock.

People are drawn only as orbs of light with soft halos, and relationships are threads between them. There are no faces or figures.
The camera travels left to right through the world:

1. **You (x≈0).** You start surrounded by family, friends and teachers, and each one is taken away. Then they all come back.
2. **Descartes (x≈34).** The senses dissolve, leaving one sealed mind, *cogito, ergo sum*. The camera pulls back to a whole city of sealed bubbles.
3. **Ubuntu arrives (x≈78).** A warm dawn cracks the shells and neighbours connect.
4. **The gathering (x≈92).** A person brightens through the others ("umuntu ngumuntu ngabantu"). Beside it, Descartes' order is replayed: self first, others later. Then the ring shows the Ubuntu order: others first, and the self re-forms between them.
5. **A life (x 112–140).** You are held, fed, spoken to (the sounds become words inside you), named, taught a fear and shown kindness. You then travel past people who each leave a fleck in you. You arrive at a meeting place of many threads; one is pulled away, and it comes back.
6. **The web (x 165–200).** Suffering passes along a thread. Tutu's "bound up" appears as a braid. Everyone shrinks together, then everyone rises. A stranger is joined by a dotted line, then welcomed. A broken thread rejoins, and shared light returns.
7. **The commission (x≈232).** Two wounded halves sit on either side of a rift. A circle gathers in the gap, threads stitch across, and the rift closes. Colours briefly fade into one, then come back as each light's own. One orb's glow is shown to be made of its neighbours' light.
8. **Finale.** A band of sealed bubbles cracks open. Threads run from you to everyone you met. The camera pulls back to show the whole journey as one web, then a new light begins to glow because of you.

Files: `ubuntu.py` (scene), `timeline.py` (line starts with short pauses), `tts.py` (Chirp 3 HD "Achernar", `RATE=0.86`), `mix.py`, `subs.py`, `render_sample.sh`, `post.sh`, `still.sh`, `sheet.py`.

Rebuild: `python tts.py && python mix.py && python subs.py && ./render_sample.sh 0 <END> full 16 && ./post.sh build/raw_full.mp4 ubuntu.mp4` → `ubuntu.mp4`.

The renderer skips actors whose region is off-screen and draws only visible mobjects. Without this, the 290-second film would be several times slower.
