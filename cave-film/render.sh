#!/bin/bash
# renders the cave film in parallel chunks and concatenates them -> build/film_raw.mp4
V=/tmp/claude-0/s/455383610716/scratchpad/venv/bin
M=/tmp/claude-0/s/455383610716/scratchpad/media
mkdir -p build
END=$($V/python -c "from timeline import END; print(END)")
N=8
CH=$($V/python -c "import math;print(math.ceil($END*30/$N)/30)")
seq 0 $((N-1)) | xargs -P 4 -I{} bash -c "T0=\$($V/python -c 'print({}*$CH)') T1=\$($V/python -c 'print(min(({}+1)*$CH,$END))') $V/manim -qh --frame_rate 30 --disable_caching -o chunk{} --media_dir $M/cave{} cave.py Cave > build/chunk{}.log 2>&1; echo chunk {} done"
rm -f build/list.txt
for i in $(seq 0 $((N-1))); do echo "file '$M/cave$i/videos/cave/1080p30/chunk$i.mp4'" >> build/list.txt; done
ffmpeg -y -v error -f concat -safe 0 -i build/list.txt -c copy build/film_raw.mp4
echo ALL DONE
