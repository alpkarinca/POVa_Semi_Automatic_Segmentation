#!/bin/bash
# Usage: run from the project folder: bash code/extract_frames.sh [video ...]
#   e.g. "bash code/extract_frames.sh V2"; without arguments all videos are processed.
# Keeps only the action: skips the first START and the last TAIL seconds of each video.
# Frames are taken at the native frame rate, so none are duplicated or dropped
# (C, V1 and V3 are 30 fps, V2 is 24 fps).
# Giulia
set -euo pipefail

START=3   # seconds before the action starts
TAIL=3    # extra seconds recorded at the end

extract () {  # name
  local in="videos/$1.MOV" out="frames/$1" dur len fps
  if [ ! -f "$in" ]; then
    echo "$1: $in not found, skipped"
    return
  fi
  dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$in")
  fps=$(ffprobe -v error -select_streams v:0 -show_entries stream=r_frame_rate -of csv=p=0 "$in")
  len=$(awk -v d="$dur" -v s="$START" -v t="$TAIL" 'BEGIN { printf "%.3f", d - s - t }')

  mkdir -p "$out"
  rm -f "$out"/*.jpg   # no leftovers from an earlier, longer run
  ffmpeg -v error -nostdin -y -ss "$START" -i "$in" -t "$len" \
    -vf "fps=$fps,scale=854:480" -q:v 2 -start_number 0 "$out/%05d.jpg"
  echo "$1: $(ls "$out" | wc -l | tr -d ' ') frames (${START}s + ${len}s of ${dur}s, $fps fps)"
}

[ $# -gt 0 ] || set -- C V1 V2 V3
for v in "$@"; do
  extract "$v"
done
