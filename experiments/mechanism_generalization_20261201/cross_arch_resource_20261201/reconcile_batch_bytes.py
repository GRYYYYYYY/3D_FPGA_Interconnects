"""Reconcile each batch's logical arrays against successful CUDA allocation and H2D counters."""
import argparse
from pathlib import Path
import re
import sys
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent))
from evidence import HERE,OLD,read,table,write_table

def reconcile(attempt, complete=True):
    root=HERE/'runs/cross-arch-resource'/attempt
    ledger=table(OLD/'storage_ledger.csv')
    structures={r['case']:r for r in table(HERE/'audit/native_graphs.csv')}
    arm_keys={'B0':'generic','B1':'GPU_M1','B2':'GPU_M2'}
    src_only=('labels','proposals','pending','expanded_flag','pending_lists','closed_and_touched_lists','device_output')
    rows=[]
    for file in sorted(root.glob('*/*/*/*/measured.json')):
        process=read(file)
        case,arm,size=(process[k] for k in ('case','arm','size'))
        n=int(structures[case]['nodes'])
        pins=int(structures[case]['ipins'])
        full=next(r for r in ledger if r['case']==case and r['arm']==arm_keys[arm])
        graph=int(full['graph_csr'])
        frozen_state=sum(int(full[key]) for key in src_only)
        assert frozen_state%40==0
        metrics=read(file.parent/'receipt.json')['metrics']
        counters=[tuple(map(int,m.groups())) for line in metrics
                  if (m:=re.match(r'LA_FRONTIER .*device_alloc_bytes=(\d+) h2d_bytes=(\d+)',line))]
        slices=[tuple(map(int,m.groups())) for line in metrics
                if (m:=re.match(r'LA_BATCH_SLICE first=(\d+) count=(\d+)',line))]
        assert slices==[(i,min(size,40-i)) for i in range(0,40,size)] and len(slices)==len(counters)
        for (q,b),(allocated,h2d) in zip(slices,counters):
            shared_map={'B0':0,'B1':4*n,'B2':4*n+20*pins}[arm]
            per_source_map={'B0':4*n,'B1':4*pins,'B2':28}[arm]
            logical_input=graph+shared_map+b*(per_source_map+28)
            logical_device=logical_input+b*(frozen_state//40+36)+8
            if (logical_device,logical_input)!=(allocated,h2d):
                raise ValueError((file,q,logical_device,allocated,logical_input,h2d))
            rows.append(dict(case=case,rep=process['rep'],size=size,arm=arm,first=q,samples=b,
                             graph_csr_bytes=graph,source_independent_map_bytes=shared_map,
                             source_map_bytes=b*per_source_map,jobs_and_targets_bytes=b*28,
                             repeated_graph_csr_bytes=graph if q else 0,
                             repeated_shared_map_bytes=shared_map if q else 0,
                             cuda_requested_bytes=allocated,cuda_h2d_bytes=h2d))
    if complete:
        assert len(rows)==2*3*5*(10+5+3+1)
        write_table(HERE/'results'/attempt/'per_slice_bytes.csv',rows)
    return rows

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('attempt')
    print(len(reconcile(p.parse_args().attempt)), 'slices reconciled')
