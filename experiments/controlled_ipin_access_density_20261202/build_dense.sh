#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
src=../../accel/lookahead/gemm_bnn_native_completion/source
mkdir -p build
g++ -shared -fPIC -O3 -std=c++17 -fopenmp -ffp-contract=off -fno-fast-math -DLA_PROFILE_PREPARATION -I"$src/include" "$src/round6_1/backend61.cpp" -o build/cpu_dense_count.so
sed 's/if(rc)return rc;/if(rc)return rc; metrics->kind=m.kind;/' ../mechanism_generalization_20261201/build/cross-arch-v1/batch8b.cpp > build/dispatcher.cpp
g++ -O3 -std=c++17 -fPIC -shared -I"$src/round6_1" -I"$src/include" build/dispatcher.cpp -ldl -o build/dispatcher.so
