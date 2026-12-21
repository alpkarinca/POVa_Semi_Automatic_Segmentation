#!/usr/bin/env bash
# Install SAM 2 (no CUDA; runs on Apple MPS) and the Hiera-B+ checkpoint.
# The repo and checkpoints live outside this project, in $SAM2_DIR (default ~/sam2).
# Tested with Python 3.14, torch 2.15 (MPS).
set -euo pipefail

SAM2_DIR="${SAM2_DIR:-$HOME/sam2}"

if [ ! -d "$SAM2_DIR" ]; then
  git clone https://github.com/facebookresearch/sam2.git "$SAM2_DIR"
fi

SAM2_BUILD_CUDA=0 pip3 install -e "$SAM2_DIR"

CKPT="$SAM2_DIR/checkpoints/sam2.1_hiera_base_plus.pt"
if [ ! -f "$CKPT" ]; then
  curl -L -o "$CKPT" \
    https://dl.fbaipublicfiles.com/segment_anything_2/092824/sam2.1_hiera_base_plus.pt
fi

python3 -c "import torch; assert torch.backends.mps.is_available(), 'MPS not available'; print('MPS ok')"
echo "SAM 2 ready, checkpoint: $CKPT"
