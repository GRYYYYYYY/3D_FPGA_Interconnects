#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
src=../../accel/lookahead/gemm_bnn_native_completion/source
mkdir -p build
g++ -O3 -ffp-contract=off -fno-fast-math -shared -fPIC -fopenmp -std=c++17 -I"$src/include" "$src/round6_1/backend_v2.cpp" -o build/cpu.so
g++ -O2 -ffp-contract=off -fno-fast-math -std=c++17 -I"$src/include" -I"$src/round6_1" reference_test.cpp -o build/reference_test
build/reference_test
