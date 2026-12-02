#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
src=../../accel/lookahead/gemm_bnn_native_completion/source
nvcc -std=c++17 -O3 -arch=sm_90 --ftz=false --fmad=false -DLA_PROFILE_PREPARATION -Ibuild -I../p5_cold_workspace_20261202 -I"$src/include" -I"$src/round6_1" build/service.cu -lcuda -o build/service >build/nvcc.log 2>&1
python3 -c 'import psutil,pynvml'
python3 -Bu service_trial.py "$1" > "runs/$1.log" 2>&1
