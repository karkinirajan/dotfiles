#!/usr/bin/env bash
set -euo pipefail

# AMD RDNA2 (RX 6700 XT, gfx1031 -> gfx1030) ROCm + AOTriton Flash Attention tuning
export HSA_OVERRIDE_GFX_VERSION=10.3.0
export TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL=1
export TORCH_BLAS_PREFER_HIPBLASLT=0

cd /home/kneeraazon/ComfyUI
exec /home/kneeraazon/ComfyUI/.venv/bin/python main.py \
  --use-pytorch-cross-attention \
  --reserve-vram 1.2 \
  "$@"
