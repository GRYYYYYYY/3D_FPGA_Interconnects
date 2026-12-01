"""Verify full CPU batch output and slice coverage on the qualified 40-source diffeq graph."""
from pathlib import Path
import re
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from evidence import HERE, OLD, read, write_table
from p2_cpu import invoke
root=HERE/'runs/cross-arch-resource/offline-batch-b'
ref=HERE/'runs/p2/p2-01/hecate'
rows=[]
for size in (4,8,16,40):
    for arm in ('compact','geometry'):
        q=ref/arm
        path=root/str(size)/arm
        inv=read(q/'invocation.json')
        args=[s.replace(str(q)+'/',str(path)+'/') for s in inv['command']]
        env=inv['environment']
        env.update(LA_SAMPLE_OUTPUT=str(path/'samples.bin'),LA_BATCH_SIZE=str(size),
                   LA_FRONTIER_LIBRARY=str(OLD/'build/cpu_profile.so'),
                   VPR_LA_BACKEND=str(HERE/'build/cross-arch-v1/batch8b.so'))
        rec=invoke(path,args,env)
        slices=[tuple(map(int,m.groups())) for l in rec['metrics'] if (m:=re.match(r'LA_BATCH_SLICE first=(\d+) count=(\d+)',l))]
        assert slices==[(i,min(size,40-i)) for i in range(0,40,size)]
        assert rec['full'] and rec['samples.bin']==read(ref/'samples.json')['output_sha256']
        assert rec['wire_map.bin']==read(ref/'ref/receipt.json')['wire_map.bin']
        rows.append(dict(size=size,arm=arm,slices=slices,samples=rec['samples.bin'],map=rec['wire_map.bin']))
write_table(Path(__file__).parent/'offline_batch_checks.csv',rows)
