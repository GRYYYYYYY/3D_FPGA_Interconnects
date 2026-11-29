from run_native import b,here,sha,sample_tail
import json,struct,subprocess
from pathlib import Path
from array import array
def extract(case,cap):
    with cap.open('rb') as f:
        magic,n,e,j,k,c,g=struct.unpack('=7Q',f.read(56))
        f.seek(8*(n+1)+16*n+8*e+8*k,1)
        jobs=[list(struct.unpack('=6I',f.read(24))) for _ in range(j)]
        counts=[]
        for q in range(j):
            items=array('i');items.fromfile(f,n)
            counts.append(len(set(items)-{-1}))
    return dict(nodes=n,edges=e,samples=j,distinct_targets=counts,output_cells=c,groups=g,
                job_fields=['source','group','ordinal','layer','segment','channel'],jobs=jobs,capture_sha256=sha(cap),
                output_sha256=sample_tail(cap))
data={}
for case in ['bnn','gemm','lstm','density3','density12']:
    path=(here/'runs/qual'/case/'0/ref' if case.startswith('density') else b/'qualification'/case/'0/alt_cpu')/'capture.bin'
    data[case]=extract(case,path)
    if case.startswith('density'):
        topo=here.parents[2]/'3D_FPGA_Interconnects_EXPERIMENT_V3/experiments/dac2027_unified_v3/build/topology'
        vals=subprocess.check_output([topo,here/'runs'/case/'rr_graph.xml'],text=True).strip().split(',')
        data[case]['topology']=dict(zip(['layers','nodes','edges','intra_edges','spanning_edges','disjoint_edges','chanz_nodes'],map(int,vals)))
(here/'samples.json').write_text(json.dumps(data,indent=2)+'\n')
