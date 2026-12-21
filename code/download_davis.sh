#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DATA_DIR="$ROOT/data"
DATASET_DIR="$DATA_DIR/DAVIS"
ARCHIVE="$DATA_DIR/DAVIS-2017-trainval-480p.zip"
URL="https://data.vision.ee.ethz.ch/csergi/share/davis/DAVIS-2017-trainval-480p.zip"
SEQUENCES=(hike lucia parkour dance-twirl breakdance)

ready=true
for sequence in "${SEQUENCES[@]}"; do
  if ! compgen -G "$DATASET_DIR/JPEGImages/480p/$sequence/*.jpg" >/dev/null ||
     ! compgen -G "$DATASET_DIR/Annotations/480p/$sequence/*.png" >/dev/null; then
    ready=false
    break
  fi
done
if [[ "$ready" == true ]]; then
  echo "The selected DAVIS sequences are already extracted."
  exit 0
fi

mkdir -p "$DATA_DIR"
curl --location --fail --retry 3 --output "$ARCHIVE" "$URL"

python3 - "$ARCHIVE" "$DATASET_DIR" <<'PY'
from pathlib import Path, PurePosixPath
import sys
from zipfile import ZipFile

archive_path = Path(sys.argv[1])
dataset_root = Path(sys.argv[2]).resolve()
sequences = {"hike", "lucia", "parkour", "dance-twirl", "breakdance"}

with ZipFile(archive_path) as archive:
    for entry in archive.infolist():
        parts = PurePosixPath(entry.filename).parts
        if not parts or ".." in parts or PurePosixPath(entry.filename).is_absolute():
            raise ValueError(f"Unexpected path in archive: {entry.filename}")

        for category in ("JPEGImages", "Annotations"):
            try:
                category_index = parts.index(category)
            except ValueError:
                continue
            if category_index + 2 >= len(parts):
                continue
            if parts[category_index + 1] != "480p":
                continue
            if parts[category_index + 2] not in sequences:
                continue

            relative_path = Path(*parts[category_index:])
            destination = (dataset_root / relative_path).resolve()
            destination.relative_to(dataset_root)
            if entry.is_dir():
                destination.mkdir(parents=True, exist_ok=True)
            else:
                destination.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(entry) as source, destination.open("wb") as target:
                    target.write(source.read())
            break
PY

rm "$ARCHIVE"
echo "Extracted selected DAVIS sequences to $DATASET_DIR"
