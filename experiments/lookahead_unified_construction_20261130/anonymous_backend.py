"""Package the exact CPU/GPU backend sources and independent bounded tests."""
import hashlib,json,re,sys,tempfile,zipfile,subprocess
from pathlib import Path
here=Path(__file__).resolve().parent
src=here.parents[1]/'accel/lookahead/gemm_bnn_native_completion/source'
contents={}
for rel in ['include/backend.hpp','include/mapping_v2.hpp','include/workload.hpp','include/io.hpp',
            'round6_1/compact61.hpp','round6_1/directory61.hpp','round6_1/bucket61.hpp','round6_1/identity61.hpp',
            'round6_1/prepare_v2.hpp','round6_1/backend_v2.cpp','round6_1/frontier_gpu.cu','round6_1/batch_backend.cpp',
            'round6_1/cuda_solver61.cuh','round6_1/dense_mapped.cu','native_outer/vpr_live.cpp']:
    contents[rel]=(src/rel).read_bytes()
# Include the actual native high-resolution outer timer and sampler translation units.
installation=here.parents[2]
timed=installation/'3D_FPGA_Interconnects_EXPERIMENT_V3/experiments/dac2027_unified_v3'
for name in ('router_lookahead_map_utils.cpp','vpr_bridge.cpp','native_stage_memory.h','io.hpp','backend.hpp','workload.hpp'):
    contents['native_outer/'+name]=(src/'native_outer'/name).read_bytes()
contents['native_outer/router_lookahead_map.cpp']=(timed/'build/candidate/router_lookahead_map.cpp').read_bytes()
contents['native_outer/e2_timer.hpp']=(timed/'e2_timer.hpp').read_bytes()
contents['native_outer/native_cpu_trace.h']=(installation/'3D_FPGA_Interconnects/vendor/vtr_cpu_slices/vpr/src/util/native_cpu_trace.h').read_bytes()
for name in ['reference.hpp','reference_test.cpp','mapping_test.cpp','backend_test.cpp','check_device_waves.hpp','SEMANTIC_CONTRACT.md']:
    contents[name]=(here/name).read_bytes()
contents['BUILD.sh']=b'''#!/bin/sh
set -eu
cxx=${CXX:-g++}
flags="-O3 -std=c++17 -ffp-contract=off -fno-fast-math -Iinclude -Iround6_1"
$cxx $flags reference_test.cpp -o reference_test
$cxx $flags mapping_test.cpp -o mapping_test
./reference_test
./mapping_test
$cxx $flags -fPIC -shared -fopenmp round6_1/backend_v2.cpp -o cpu.so
$cxx $flags -fPIC -shared round6_1/batch_backend.cpp -ldl -o batch.so
$cxx $flags backend_test.cpp -ldl -o backend_test
./backend_test ./cpu.so
if command -v nvcc >/dev/null 2>&1; then
  for backend in frontier_gpu dense_mapped; do
    nvcc -O3 -std=c++17 -arch=sm_90 --ftz=false --fmad=false --shared -Xcompiler -fPIC -Iinclude round6_1/$backend.cu -o $backend.so
  done
  nvcc -O3 -std=c++17 -arch=sm_90 --ftz=false --fmad=false --shared -Xcompiler -fPIC -DLA_CHECK_DEVICE_WAVES -I. -Iinclude round6_1/frontier_gpu.cu -o trace.so
  if [ "${RUN_GPU_TESTS:-0}" = 1 ]; then
    ./backend_test ./trace.so
    ./backend_test ./frontier_gpu.so
    ./backend_test ./dense_mapped.so
  fi
fi
'''
contents['README.txt']=b'''The fixed rule is h=20 with pairwise FP32 RN additions and per-source snapshot waves. Run sh BUILD.sh in a clean extraction to compile and exercise the independent bounded CPU tests. A CUDA 12.8 toolkit with sm_90 support enables the device builds. The native_outer directory includes both complete compiled VPR translation units, their timing and diagnostics headers and the sampler bridge. The sampler includes vpr_bridge.cpp, which includes vpr_live.cpp. Keep the sibling include directory and its mapping header in the same relative position. Compile the native units with the include paths and configuration of the matched native VPR build. Full router builds and large FPGA benchmark inputs require the bound VTR installation described in the research artifact. No accelerator is required for the CPU tests.
'''
for path,body in contents.items():
    assert not re.search(rb'/inspire/|guoruiyuan|GRYYYYYYY|/root/',body),path
contents['SHA256.json']=json.dumps({p:hashlib.sha256(v).hexdigest() for p,v in contents.items()},indent=2).encode()
out=here/'anonymous_backend.zip'
with zipfile.ZipFile(out,'w') as z:
    for path,body in sorted(contents.items()):
        entry=zipfile.ZipInfo(path,date_time=(2026,11,30,0,0,0));entry.compress_type=zipfile.ZIP_DEFLATED;z.writestr(entry,body)
with tempfile.TemporaryDirectory() as tmp:
    with zipfile.ZipFile(out) as z:z.extractall(tmp)
    subprocess.run(['sh','BUILD.sh'],cwd=tmp,check=True)
