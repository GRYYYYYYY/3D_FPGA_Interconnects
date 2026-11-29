"""Exact requested CUDA allocation sizes, separate from sampled device occupancy."""
from run_native import here,b
from summarize_matrix import write_csv
import json,re,struct
def make():
    rows=[]
    for case in ('bnn','gemm','lstm','density3','density12'):
        src=(here/'runs/qual'/case/'0/ref' if case.startswith('density') else b/'qualification'/case/'0/alt_cpu')/'capture.bin'
        with src.open('rb') as f:magic,n,e,j,k,c,groups=struct.unpack('=7Q',f.read(56))
        qual=here/'runs/qual'/case/'0/M2'
        line=next(s for s in (qual/'process.log').read_text().splitlines() if s.startswith('LA_MAPPING'))
        ipin=int(re.search(r'pins=(\d+)',line)[1])
        for arm in ('alt_cuda','generic','GPU_M1','GPU_M2'):
            mapped=arm in ('GPU_M1','GPU_M2');frontier=arm!='alt_cuda'
            r=dict(case=case,arm=arm,graph_csr=8*(n+1)+16*n+8*e+8*k,jobs_and_targets=28*j,
                   mapping=4*n*j if not mapped else 4*n+(4*ipin*j if arm=='GPU_M1' else 20*ipin+28*j),
                   labels=8*n*j,proposals=8*n*j,pending=4*n*j,expanded_flag=n*j,
                   pending_lists=8*n*j*frontier,closed_and_touched_lists=8*n*j*frontier,
                   device_output=8*j*c,control=(36 if frontier else 16)*j+8)
            r['device_allocation_bytes']=sum(v for key,v in r.items() if key not in ('case','arm'))
            r['h2d_graph_jobs_targets_and_map']=r['graph_csr']+r['jobs_and_targets']+r['mapping']
            r['host_target_bitmap_bytes']=8*((c+63)//64)
            path=here/'runs/formal'/case/'0'/arm/'process.log'
            if frontier and path.exists():
                match=re.search(r'LA_FRONTIER waves=\d+ device_alloc_bytes=(\d+) h2d_bytes=(\d+)',path.read_text())
                if match:
                    assert tuple(map(int,match.groups()))==(r['device_allocation_bytes'],r['h2d_graph_jobs_targets_and_map'])
            rows.append(r)
    write_csv('storage_ledger.csv',rows)
if __name__=='__main__':make()
