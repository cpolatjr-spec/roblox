#!/usr/bin/env bash
# LEGACY: renders now include the soundtrack (shared/render.js). Only for an old silent render:
# add the soundtrack to the silent video rendered on the Mac and compress it for delivery.
# Usage: bash finish.sh <film> <silent_video.mp4> <output.mp4>
set -euo pipefail
cd "$(dirname "$0")"
ffmpeg -nostdin -loglevel error -y -i "$2" -i "films/$1/audio.wav" -map 0:v -map 1:a -c:v libx264 -preset veryfast -crf 20 \
  -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart "$3"
ffprobe -v error -show_entries format=duration:stream=codec_type -of compact "$3"
