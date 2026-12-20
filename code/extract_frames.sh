#!/bin/bash
# Usage: run from the project folder: bash code/extract_frames.sh
# Keeps only the action: skips the first START and the last TAIL seconds of each video.
set -euo pipefail

FPS=30    # recording frame rate of the videos
START=3   # seconds before the action starts
TAIL=3    # extra seconds recorded at the end

extract () {  # name
  local in="videos/$1.MOV" out="frames/$1" dur len
  if [ ! -f "$in" ]; then
    echo "$1: $in not found, skipped"
    return
  fi
  dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$in")
  len=$(awk -v d="$dur" -v s="$START" -v t="$TAIL" 'BEGIN { printf "%.3f", d - s - t }')

  mkdir -p "$out"
  rm -f "$out"/*.jpg   # no leftovers from an earlier, longer run
  ffmpeg -v error -nostdin -y -ss "$START" -i "$in" -t "$len" \
    -vf "fps=$FPS,scale=854:480" -q:v 2 -start_number 0 "$out/%05d.jpg"
  echo "$1: $(ls "$out" | wc -l | tr -d ' ') frames (${START}s + ${len}s of ${dur}s)"
}

for v in C V1 V2 V3; do
  extract "$v"
done
