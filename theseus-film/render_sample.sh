#!/bin/bash
# renders T0..T1 (default: the sample, 0..84s) in parallel chunks -> build/raw_<name>.mp4
V=/tmp/claude-0/s/455383610716/scratchpad/venv/bin
M=/tmp/claude-0/s/455383610716/scratchpad/media/th
A=${1:-0}; Z=${2:-84}; NAME=${3:-sample}; N=${4:-8}
mkdir -p build
CH=$($V/python -c "import math;print(math.ceil(($Z-$A)*30/$N)/30)")
seq 0 $((N-1)) | xargs -P 4 -I{} bash -c "T0=\$($V/python -c 'print($A+{}*$CH)') T1=\$($V/python -c 'print(min($A+({}+1)*$CH,$Z))') $V/manim -qh --frame_rate 30 --disable_caching -o chunk{} --media_dir $M/$NAME{} theseus.py Theseus > build/$NAME{}.log 2>&1; echo chunk {} done"
rm -f build/list_$NAME.txt
for i in $(seq 0 $((N-1))); do echo "file '$M/$NAME$i/videos/theseus/1080p30/chunk$i.mp4'" >> build/list_$NAME.txt; done
ffmpeg -y -v error -f concat -safe 0 -i build/list_$NAME.txt -c copy build/raw_$NAME.mp4
echo ALL DONE
