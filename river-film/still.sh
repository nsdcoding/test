#!/bin/bash
# usage: still.sh t1 t2 ...   -> stills/t_<t>.png
V=/tmp/claude-0/s/455383610716/scratchpad/venv/bin
mkdir -p stills
for t in "$@"; do
  ( STILL=1 T0=$t $V/manim -ql -s --disable_caching -o s_$t --media_dir /tmp/claude-0/s/455383610716/scratchpad/media film.py Film >/tmp/claude-0/s/455383610716/scratchpad/still_$t.log 2>&1 && cp /tmp/claude-0/s/455383610716/scratchpad/media/images/film/s_$t*.png stills/t_$t.png || tail -20 /tmp/claude-0/s/455383610716/scratchpad/still_$t.log ) &
done
wait
