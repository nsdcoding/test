#!/bin/bash
V=/tmp/claude-0/s/455383610716/scratchpad/venv/bin
mkdir -p stills
for t in "$@"; do
  ( STILL=1 T0=$t $V/manim -ql -s --disable_caching -o s_$t --media_dir /tmp/claude-0/s/455383610716/scratchpad/mu/$t theseus.py Theseus >/tmp/claude-0/s/455383610716/scratchpad/cs_$t.log 2>&1 && cp /tmp/claude-0/s/455383610716/scratchpad/mu/$t/images/theseus/s_$t*.png stills/t_$t.png || grep -E "Error|❱" /tmp/claude-0/s/455383610716/scratchpad/cs_$t.log | head -6 ) &
done
wait
