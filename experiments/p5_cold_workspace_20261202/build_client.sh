#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
inc=../../accel/lookahead/gemm_bnn_native_completion/source/include
g++ -std=c++17 -O3 -shared -fPIC -I"$inc" client.cpp -o build/client.so
cc -shared -fPIC -O2 startup.c -o build/startup.so
