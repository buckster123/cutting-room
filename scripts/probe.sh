#!/usr/bin/env bash
# cutting-room intake: inventory a media folder and build contact sheets.
# Usage: probe.sh <media_dir> [out_dir]
# Prints one line per file (duration/res/fps/audio) and writes an 8-tile
# contact sheet per video to <out_dir>/sheets/. VIEW THE SHEETS — you
# cannot cut what you have not seen.
set -euo pipefail
DIR="$1"; OUT="${2:-$DIR/_probe}"
mkdir -p "$OUT/sheets"
shopt -s nullglob nocaseglob
for f in "$DIR"/*.{mp4,mov,mkv,webm,avi,m4v}; do
  base=$(basename "$f")
  d=$(ffprobe -v quiet -show_format "$f" | grep duration= | cut -d= -f2 | cut -d. -f1 || echo 0)
  res=$(ffprobe -v quiet -select_streams v:0 -show_entries stream=width,height,r_frame_rate -of csv=p=0 "$f" | head -1)
  aud=$(ffprobe -v quiet -select_streams a -show_entries stream=codec_name -of csv=p=0 "$f" | head -1)
  echo "$base | ${d}s | $res | audio:${aud:-none}"
  if [ "$d" -gt 0 ]; then
    step=$((d / 8)); [ "$step" -lt 1 ] && step=1
    ffmpeg -y -v error -nostdin -i "$f" \
      -vf "select='isnan(prev_selected_t)+gte(t-prev_selected_t\,$step)',scale=480:-1,tile=4x2" \
      -frames:v 1 "$OUT/sheets/${base%.*}.png" || echo "  (sheet failed: $base)"
  fi
done
echo "sheets: $OUT/sheets/"
