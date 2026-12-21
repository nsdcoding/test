#!/bin/bash
# renders the 9:16 shorts film in parallel chunks and concatenates them -> build/film_raw_v.mp4
V=/tmp/claude-0/s/455383610716/scratchpad/venv/bin
M=/tmp/claude-0/s/455383610716/scratchpad/media
mkdir -p build
END=$($V/python -c "from timeline import END; print(END)")
N=8
CH=$($V/python -c "import math;print(math.ceil($END*30/$N)/30)")
seq 0 $((N-1)) | xargs -P 4 -I{} bash -c "T0=\$($V/python -c 'print({}*$CH)') T1=\$($V/python -c 'print(min(({}+1)*$CH,$END))') VERT=1 $V/manim -qh -r 1080,1920 --frame_rate 30 --disable_caching -o chunk{} --media_dir $M/v{} film.py Film > build/vchunk{}.log 2>&1; echo chunk {} done"
rm -f build/vlist.txt
for i in $(seq 0 $((N-1))); do echo "file '$(ls $M/v$i/videos/film/*/chunk$i.mp4)'" >> build/vlist.txt; done
ffmpeg -y -v error -f concat -safe 0 -i build/vlist.txt -c copy build/film_raw_v.mp4
echo ALL DONE
