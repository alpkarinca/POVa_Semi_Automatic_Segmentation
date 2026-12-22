#!/bin/bash
# Usage: run from the project folder: bash code/make_zip.sh
# Builds the IS BUT submission zip from the last commit (HEAD), so the zip
# contains exactly what is on GitHub. Uncommitted changes are NOT included.
#
# IS BUT limit: 5 MB. Inside: README, source code, report (PDF only; the LaTeX
# source is on GitHub), poster (PDF), proposal, roadmap and hypotheses, our 78
# reference masks, result tables, and example frames (the first two reference
# frames of each video).
# Not inside (all on GitHub): videos, all other frames, predicted masks, figures.

set -euo pipefail

OUT="POVa_Karinca_Orru.zip"
PREFIX="POVa_Karinca_Orru/"

CONTENT=(
  README.md
  code
  docs/report/report.pdf
  "docs/Project Proposal - 18.11.26.pdf"
  docs/roadmap.md
  docs/hypotheses.md
  docs/hypothesis_results.md
  poster_draft_3/poster.pdf
  masks
  results/tables
  results/measurements.csv
  results/flow_magnitude.csv
  results/calibration.csv
  frames/C/00000.jpg frames/C/00020.jpg
  frames/V1/00000.jpg frames/V1/00020.jpg
  frames/V2/00000.jpg frames/V2/00016.jpg
  frames/V3/00000.jpg frames/V3/00020.jpg
)

if [ -n "$(git status --porcelain -- "${CONTENT[@]}")" ]; then
  echo "Warning: uncommitted changes in the zip content; they are NOT in the zip:"
  git status --short -- "${CONTENT[@]}"
fi

rm -f "$OUT"
git archive --format=zip --prefix="$PREFIX" -o "$OUT" HEAD "${CONTENT[@]}"
echo "$OUT: $(du -h "$OUT" | cut -f1), $(unzip -l "$OUT" | tail -1 | awk '{print $2}') files"
if [ "$(stat -f%z "$OUT" 2>/dev/null || stat -c%s "$OUT")" -gt 5000000 ]; then
  echo "Warning: larger than the 5 MB IS BUT limit"
fi
