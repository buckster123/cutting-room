#!/usr/bin/env bash
# Ship pass: two-pass loudnorm to -14 LUFS with true-peak limiting and AAC
# codec headroom (-2 dBTP). Video stream copies untouched. Re-measures the
# OUTPUT, because the filter's own report is not the file. (No `tail` on
# the measure: ffmpeg's trailer length varies and once ate the JSON's top.)
# Usage: finalize.sh <master.mp4> <ship.mp4>
set -euo pipefail
IN="$1"; OUT="$2"
J=$(ffmpeg -y -nostdin -i "$IN" -af loudnorm=I=-14:TP=-2.0:LRA=11:print_format=json -f null - 2>&1)
g() { echo "$J" | grep "\"$1\"" | grep -oE '[-0-9.]+' | head -1; }
ffmpeg -y -v error -nostdin -i "$IN" -af \
  "loudnorm=I=-14:TP=-2.0:LRA=11:measured_I=$(g input_i):measured_TP=$(g input_tp):measured_LRA=$(g input_lra):measured_thresh=$(g input_thresh):offset=$(g target_offset):linear=true,alimiter=limit=0.7943:attack=3:release=60:level=false" \
  -c:v copy -c:a aac -b:a 192k "$OUT"
ffmpeg -y -nostdin -i "$OUT" -af loudnorm=print_format=json -f null - 2>&1 | grep -E '"input_i"|"input_tp"'
echo "shipped: $OUT"
