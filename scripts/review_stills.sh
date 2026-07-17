#!/usr/bin/env bash
# cutting-room review: extract frames at named times for eyeball QA.
# Usage: review_stills.sh <master.mp4> <t1> [t2 ...]
# Stills land beside the master in review/. A render nobody looked at is
# not finished; it is merely rendered.
set -euo pipefail
M="$1"; shift
DIR="$(dirname "$M")/review"
mkdir -p "$DIR"
for t in "$@"; do
  ffmpeg -y -v error -nostdin -ss "$t" -i "$M" -frames:v 1 \
    "$DIR/still_$(echo "$t" | tr '.' '_').png"
done
ls "$DIR"
