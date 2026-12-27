#!/bin/bash
# Render the whole film: 4 workers over 8 chunks, then mux the mixed audio.
set -e; cd "$(dirname "$0")"; mkdir -p build/seg; rm -f build/seg/*
END=$(python3 -c "import json;print(json.load(open('web/tl.json'))['END'])")
python3 - $END <<'E' > build/seg/jobs
import sys, math
n = math.ceil(float(sys.argv[1]) * 30); k = 8; e = [round(i * n / k) for i in range(k + 1)]
for i in range(k): print(e[i], e[i + 1], f"build/seg/{i:02d}.mp4")
E
xargs -P 4 -L 1 node shot.js render < build/seg/jobs
for i in 00 01 02 03 04 05 06 07; do echo "file '$i.mp4'"; done > build/seg/list
ffmpeg -v error -y -f concat -safe 0 -i build/seg/list -i build/audio.wav -map 0:v -map 1:a -c:v libx264 -preset medium -crf 19 -maxrate 14M -bufsize 28M -pix_fmt yuv420p \
  -af "loudnorm=I=-16:TP=-1.2:LRA=11" -c:a aac -b:a 192k -ar 48000 -t $END -movflags +faststart build/the_myth_of_sisyphus_hq.mp4
echo RENDER DONE
