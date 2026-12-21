#!/bin/bash
# bloom + film grain + vignette + subtitles + audio -> the_river_shorts.mp4
set -e
cd "$(dirname "$0")"
END=$(/tmp/claude-0/s/455383610716/scratchpad/venv/bin/python -c "from timeline import END; print(END)")
FO=$(python3 -c "print($END-1.4)")
ffmpeg -y -v error -stats -i build/film_raw_v.mp4 -i build/audio.wav -filter_complex "
[0:v]format=gbrp,split[a][b];[b]scale=270:480,gblur=sigma=6,scale=1080:1920:flags=bicubic[bb];[a][bb]blend=all_mode=screen:all_opacity=0.42,format=yuv420p,
eq=saturation=0.94:gamma=1.04,
noise=alls=4:allf=t,vignette=angle=PI/4.6,
subtitles=build/subs_v.ass,
fade=t=in:st=0:d=1.2,fade=t=out:st=$FO:d=1.4,trim=duration=$END[v];
[1:a]loudnorm=I=-16:TP=-1.5:LRA=11,afade=t=out:st=$FO:d=1.4[au]" \
 -map "[v]" -map "[au]" -c:v libx264 -preset medium -crf 21 -maxrate 12M -bufsize 24M -pix_fmt yuv420p -c:a aac -b:a 192k -ar 48000 -movflags +faststart the_river_shorts.mp4
echo POST DONE
