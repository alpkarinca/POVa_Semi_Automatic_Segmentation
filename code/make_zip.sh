#!/bin/bash
# Usage: run from the project folder: bash code/make_zip.sh
# Builds the IS BUT submission zip from the last commit (HEAD), so the zip
# contains exactly what is on GitHub. Uncommitted changes are NOT included.
#
# Inside: README, source code, report (PDF + LaTeX), poster (PDF), proposal and
# hypotheses, our 78 reference masks, result tables, and one example video as
# frames (V2, 274 frames, 14 MB), so the code runs without ffmpeg.
# Not inside (all on GitHub): videos, frames of C/V1/V3, predicted masks, figures.

set -euo pipefail

OUT="POVa_Karinca_Orru.zip"
PREFIX="POVa_Karinca_Orru/"

CONTENT=(
  README.md
  code
  docs
  poster_draft_3/poster.pdf
  masks
  results/tables
  results/measurements.csv
  results/flow_magnitude.csv
  results/calibration.csv
  frames/V2
)

if [ -n "$(git status --porcelain -- "${CONTENT[@]}")" ]; then
  echo "Warning: uncommitted changes in the zip content; they are NOT in the zip:"
  git status --short -- "${CONTENT[@]}"
fi

rm -f "$OUT"
git archive --format=zip --prefix="$PREFIX" -o "$OUT" HEAD "${CONTENT[@]}"
echo "$OUT: $(du -h "$OUT" | cut -f1), $(unzip -l "$OUT" | tail -1 | awk '{print $2}') files"
