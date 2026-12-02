from common import *
import os,re,subprocess
paths={p.name:p for p in [PREV/'build/cross-arch-v1/observed-vpr',D/'build/dispatcher.so',D/'build/cpu_dense_count.so',OLD/'build/cpu_profile.so',OLD/'build/gpu_profile.so',READER]}
records={}
for name,p in paths.items():
    ldd=subprocess.check_output(['ldd',p],text=True,env=dict(os.environ,LD_LIBRARY_PATH=LIBPATH))
    deps={}
    for path in re.findall(r'(?:=> |^\s*)(/[^\s]+) \(',ldd,re.M):
        f=Path(path)
        deps[path]=digest(f)
    records[name]=dict(path=str(p),sha256=digest(p),ldd=ldd,dependencies=deps)
sources=[BASE,CIRCUIT,VENDOR/'libs/libarchfpga/src/read_xml_arch_file.cpp',
         VENDOR/'vpr/src/route/rr_graph_generation/rr_graph.cpp',VENDOR/'vpr/src/route/rr_graph_generation/rr_graph_timing_params.cpp',
         PREV/'build/cross-arch-v1/native_outer/vpr_live.cpp',PREV/'build/cross-arch-v1/batch8b.cpp',D/'build/dispatcher.cpp']
unit=D.parents[1]/'accel/lookahead/gemm_bnn_native_completion/source'
sources+=list((unit/'round6_1').glob('*.hpp'))+[unit/'round6_1/backend61.cpp']
src={str(f):digest(f) for f in sources}
save(D/'cpu_runtime_binding.json',dict(binaries=records,sources=src,compiler=subprocess.check_output(['g++','--version'],text=True),runtime_path=LIBPATH))
