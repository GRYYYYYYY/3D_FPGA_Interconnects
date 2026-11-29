from run_native import here,root,sha,v3
import json,os,subprocess
from pathlib import Path
src=here.parents[1]/'accel/lookahead/gemm_bnn_native_completion/source'
paths=[here/'build'/x for x in ['vpr','cpu.so','gpu.so','batch.so']]
files=[src/'include/mapping_v2.hpp',src/'native_outer/router_lookahead_map_utils.cpp',src/'native_outer/vpr_live.cpp',
       *[src/'round6_1'/x for x in ['frontier_gpu.cu','backend_v2.cpp','batch_backend.cpp','prepare_v2.hpp','bucket61.hpp']]]
runtime=root/'3D_FPGA_Interconnects/data/vpr_runtime_20261025'
def cmd(*args,**kw):return subprocess.check_output(args,text=True,**kw)
record=dict(compiler=cmd('g++','--version').splitlines()[0],native_link_root=sha(v3/'build/candidate/libvpr.a'),
            cuda_build=json.loads((here/'runs/workers/dev-1130-b/environment.json').read_text()),
            software_head=cmd('git','-C',here,'rev-parse','HEAD').strip(),
            sources={str(p.relative_to(here.parents[1])):sha(p) for p in files},
            binaries={str(p.name):dict(sha256=sha(p),ldd=cmd('ldd',p,env=dict(os.environ,LD_LIBRARY_PATH=str(runtime)))) for p in paths})
(here/'CANDIDATE_BINDING.json').write_text(json.dumps(record,indent=2)+'\n')
