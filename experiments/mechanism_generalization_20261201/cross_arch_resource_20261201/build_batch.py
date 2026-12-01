"""Extend the frozen batch-size allowlist and record the actual disjoint slices."""
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from evidence import HERE,WORK,digest
from p2_cpu import save

base=Path(__file__).resolve().parent
build=HERE/'build/cross-arch-v1'
src=WORK/'accel/lookahead/gemm_bnn_native_completion/source/round6_1'
original=src/'batch_backend.cpp'
s=original.read_text()
old='count!=4 && count!=16 && count!=graph.nj'
tag='if(rc)return rc;'
assert s.count(old)==s.count(tag)==1
s=s.replace(old,'count!=4 && count!=8 && count!=16 && count!=graph.nj').replace(tag,tag+'''
            std::printf("LA_BATCH_SLICE first=%zu count=%u prepare_s=%.9f readback_s=%.9f\\n",
                        q,a.nj,m.prepare_s,m.readback_s);''')
assert s.count('if(!dense||!mapped)')==1
s=s.replace('if(!dense||!mapped)','if(input ? !mapped : !dense)')
unit=build/'batch8b.cpp'
unit.write_text(s)
library=build/'batch8b.so'
cmd=['g++','-O3','-std=c++17','-fPIC','-shared','-I'+str(src),'-I'+str(src.parent/'include'),
     str(unit),'-ldl','-o',str(library)]
subprocess.run(cmd,check=True)
save(base/'batch_binding.json',dict(original=digest(original),source=digest(unit),binary=digest(library),command=cmd))
