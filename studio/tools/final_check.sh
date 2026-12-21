#!/usr/bin/env bash
# Final check of a finished render, run on the user's Mac (device_bash), so the big MP4 never leaves the Mac.
# Usage: bash final_check.sh <film> [video.mp4]
#   video: defaults to the newest ~/mnt/Downloads/<film>-*.mp4 that the render page downloaded.
# Does: stream/duration check, loudness (-14 to -15 LUFS wanted), clipping and dropout scan, ONE contact sheet
# (a frame every few seconds, from keyframes only, so it is fast), a one-frame glitch scan, and copies the video to
# Movies/roblox-anim/finished/<film>-final.mp4 (-v2, -v3... if that name is taken). Look only at the sheet.
set -uo pipefail
FILM=$1; M=$HOME/mnt
V=${2:-$(ls -t "$M"/Downloads/"$FILM"-*.mp4 2>/dev/null | head -1)}
[ -f "$V" ] || { echo "No $FILM-*.mp4 in Downloads yet"; exit 1; }
OUT=$M/Movies/roblox-anim; mkdir -p "$OUT/finished" "$OUT/checks"
echo "video: $V ($(du -m "$V" | cut -f1) MB)"
ffprobe -v error -show_entries stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,duration -of compact=p=0:nk=0 "$V"
DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V"); DUR=${DUR%.*}
# loudness + true peak, clipping, dropouts (2 s or more of near-silence after the start)
ffmpeg -nostdin -v info -i "$V" -vn -af "ebur128=peak=true,astats=measure_overall=Peak_level+Number_of_samples:measure_perchannel=0,silencedetect=n=-50dB:d=2" -f null - 2>&1 \
  | grep -E "^\s+(I:|LRA:|Peak:)|Peak level dB|silence_(start|duration)" | sed 's/^ *//' | awk '{print "  " $0}'
# contact sheet: one keyframe every EVERY seconds (the render puts a keyframe on every second)
EVERY=$(( DUR > 120 ? 4 : 3 )); N=$(( DUR / EVERY + 1 )); COLS=8; ROWS=$(( (N + COLS - 1) / COLS ))
FONT=$(ls /usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf 2>/dev/null | head -1)
LABEL=""; [ -n "$FONT" ] && LABEL=",drawtext=fontfile=$FONT:text='%{eif\:n*$EVERY\:d}s':x=6:y=6:fontsize=22:fontcolor=yellow:borderw=2"
SHEET=$OUT/checks/$FILM-final-sheet.jpg
ffmpeg -nostdin -v error -y -skip_frame nokey -i "$V" -an -vf "select='not(mod(n\,$EVERY))',scale=180:320$LABEL,tile=${COLS}x${ROWS}:padding=2" \
  -fps_mode vfr -frames:v 1 -q:v 4 "$SHEET" 2>/dev/null || \
ffmpeg -nostdin -v error -y -skip_frame nokey -i "$V" -an -vf "select='not(mod(n\,$EVERY))',scale=180:320$LABEL,tile=${COLS}x${ROWS}:padding=2" \
  -vsync vfr -frames:v 1 -q:v 4 "$SHEET"
echo "sheet: $SHEET (a frame every ${EVERY}s, left to right, top to bottom)"
# one-frame glitch scan (camera snaps, objects flashing, z-fighting, ghost frames): rate + worst moments as a strip
PS=$(dirname "$0")/pop_scan.py
[ -f "$PS" ] && python3 "$PS" "$V" "$OUT/checks/$FILM-pops.jpg"
[ -n "${NOCOPY:-}" ] && exit 0      # NOCOPY=1: check only
DEST=$OUT/finished/$FILM-final.mp4; k=2
while [ -e "$DEST" ] && ! cmp -s "$V" "$DEST"; do DEST=$OUT/finished/$FILM-final-v$k.mp4; k=$((k+1)); done
[ -e "$DEST" ] || cp "$V" "$DEST"
echo "final: $DEST"
