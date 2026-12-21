#!/bin/bash
V=/tmp/claude-0/s/455383610716/scratchpad/venv/bin
mkdir -p stills
for t in "$@"; do
  ( VERT=1 STILL=1 T0=$t $V/manim -r 360,640 -s --disable_caching -o v_$t --media_dir /tmp/claude-0/s/455383610716/scratchpad/mv film.py Film >/tmp/claude-0/s/455383610716/scratchpad/sv_$t.log 2>&1 && cp $(find /tmp/claude-0/s/455383610716/scratchpad/mv -name "v_$t*.png" | head -1) stills/v_$t.png || tail -5 /tmp/claude-0/s/455383610716/scratchpad/sv_$t.log ) &
done
wait
