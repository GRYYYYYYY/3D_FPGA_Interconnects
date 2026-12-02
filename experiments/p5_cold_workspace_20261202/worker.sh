#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
src=../../accel/lookahead/gemm_bnn_native_completion/source
python3 generate_gpu.py
nvcc --version > build/nvcc.txt
nvcc -std=c++17 -O3 -arch=sm_90 --ftz=false --fmad=false -DLA_PROFILE_PREPARATION -I. -I"$src/include" -I"$src/round6_1" build/service.cu -lcuda -o build/service >build/nvcc.log 2>&1
python3 -Bu run.py "$1"
