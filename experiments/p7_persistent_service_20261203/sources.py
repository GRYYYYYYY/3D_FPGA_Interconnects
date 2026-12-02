from pathlib import Path
import sys,json,hashlib,shutil,struct
D=Path(__file__).resolve().parent
P5=D.parent/'p5_cold_workspace_20261202'
sys.path.insert(0,str(P5))
from inputs import ARCH,CIRCUIT,OLDST,DATA,REF,native,read,save,digest,PREV,OLD,READER,LIBPATH,configuration,invoke,validate
DSET=dict(DATA,Z=OLDST/'runs/prepare03/I0')
GOLD=dict(REF,Z=OLDST/'runs/qual01/I0')
XML=dict(X=ARCH,Y=ARCH,Z=OLDST/'architectures-planar/I0.xml')
DSET['W']=OLDST/'runs/prepare03/I3'
GOLD['W']=OLDST/'runs/qual01/I3'
XML['W']=OLDST/'architectures-planar/I3.xml'
OBS=PREV/'build/cross-arch-v1/observed-vpr'
def args_for(case,p):
    return configuration({'Z':'I0','W':'I3'}[case],'compact',p) if case in ('Z','W') else native(case,'compact',p)
def hvalue(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def canonical(case):
    args,_=args_for(case,D/'placeholder');args=args[3:]
    for k in ('--net_file','--place_file','--read_rr_graph','--route_file','--write_router_lookahead'):
        args[args.index(k)+1]='@'+k[2:]
    return args
def input_data(case):
    r=GOLD[case];root=DSET[case];meta=read(r/'samples.json')
    fields=dict(architecture=digest(XML[case]),rr_graph=digest(root/'rr_graph.xml'),placement=digest(root/'fixed.place'),
        packed_net=digest(root/'packed.net'),circuit=digest(CIRCUIT),routing_configuration=hvalue(canonical(case)),
        sample_manifest=hvalue({k:meta[k] for k in ('jobs','cells','groups','distinct_targets')}))
    target=read(r/'stock/receipt.json')
    assert target['wire_map.bin']==read(r/'ref/receipt.json')['wire_map.bin']
    return dict(**fields,sources=meta['samples'],ipins={'X':11520,'Y':17680,'Z':11520,'W':11520}[case],cells=meta['cells'],nodes=meta['nodes'],edges=meta['edges'],
                expected_map=target['wire_map.bin'],expected_route=target['routed.route'],expected_samples=meta['output_sha256'])
def space(case,batch,arm):
    with (GOLD[case]/'ref/capture.bin').open('rb') as f:_,n,e,j,k,c,_=struct.unpack('=7Q',f.read(56))
    pins={'X':11520,'Y':17680,'Z':11520,'W':11520}[case];total=n*batch
    widths=[(n+1)*8,n*16,e*8,k*8,4*n]+([4*pins*batch] if arm=='M1' else [28*batch,20*pins])+[24*batch,4*batch,8*total,8*total,8*batch*c,4*total,4*total,4*total,total,4*total,4*total,36*batch,4,4]
    cursor=0
    for size in widths:cursor=((cursor+255)//256)*256+size
    return cursor
if __name__=='__main__':
    cases={c:input_data(c) for c in DSET}
    hist=P5/'runs/h100-a';sequence=[]
    for c,m,a in read(hist/'block-0.json'):
        p=hist/'formal/0'/c/m/a
        for i,case in enumerate(read(p/'design.json')['cases']):
            f=p/str(i)/'receipt.json';sequence.append((case,read(f)['start_ns'],str(f.relative_to(P5))))
        if len(sequence)>=6:break
    seq={}
    for name in ('replay','burst1','burst2'):
        rows=[]
        items=sequence[:6] if name=='replay' else list(zip(('X','Z','Y','X','Y','Z'),(0,0,100000000,1200000000,1200000000,1400000000),['synthetic']*6))
        for i,(case,stamp,src) in enumerate(items):
            batch=8 if name=='replay' or i%2==0 else 4
            rows.append(dict(request_id=i+1,case=case,arrival_ns=stamp-items[0][1],historical_dispatch_ns=stamp if name=='replay' else None,origin=src,batch=batch,
                        cache_eligible=True,workspace_bytes={a:space(case,batch,a) for a in ('M1','M2')},**cases[case]))
        seq[name]=rows
    sweep=[]
    for i,old in enumerate(read(OLDST/'runs/cpu01/order.json')[:6]):
        case={'I0':'Z','I3':'W'}[old['level']]
        sweep.append(dict(request_id=i+1,case=case,batch=old['batch'],arrival_ns=0,historical_dispatch_ns=None,
            origin='controlled_ipin_access_density_20261202/runs/cpu01/order.json#'+str(i),cache_eligible=True,
            workspace_bytes={a:space(case,old['batch'],a) for a in ('M1','M2')},**cases[case]))
    seq['sweep']=sweep
    save(D/'requests.json',seq);save(D/'inputs.json',cases)
