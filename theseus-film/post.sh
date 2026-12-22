#!/bin/bash
# bloom + grain + vignette + subtitles + audio.  usage: post.sh <raw.mp4> <out.mp4> <duration>
set -e
cd "$(dirname "$0")"
RAW=${1:-build/raw_full.mp4}; OUT=${2:-the_ship.mp4}
END=${3:-$(/tmp/claude-0/s/455383610716/scratchpad/venv/bin/python -c "from timeline import END; print(END)")}
FO=$(python3 -c "print($END-1.4)")
ffmpeg -y -v error -stats -i "$RAW" -i build/audio.wav -filter_complex "
[0:v]format=gbrp,split[a][b];[b]scale=480:270,gblur=sigma=6,scale=1920:1080:flags=bicubic[bb];[a][bb]blend=all_mode=screen:all_opacity=0.36,format=yuv420p,
eq=saturation=0.95:gamma=1.03,
noise=alls=4:allf=t,vignette=angle=PI/4.6,
subtitles=build/subs.ass,
fade=t=in:st=0:d=1.2,fade=t=out:st=$FO:d=1.4,trim=duration=$END[v];
[1:a]atrim=duration=$END,loudnorm=I=-16:TP=-1.5:LRA=11,afade=t=out:st=$FO:d=1.4[au]" \
 -map "[v]" -map "[au]" -c:v libx264 -preset medium -crf 21 -maxrate 12M -bufsize 24M -pix_fmt yuv420p -c:a aac -b:a 192k -ar 48000 -movflags +faststart "$OUT"
echo POST DONE
