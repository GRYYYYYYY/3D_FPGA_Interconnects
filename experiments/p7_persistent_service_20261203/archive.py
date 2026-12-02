"""SHA-256 addressed archives may be extracted independently of the shared working trees."""
from sources import *
import zipfile,os
from collections import Counter
RAW=D/'raw'
def pack(name,files):
    RAW.mkdir(exist_ok=True)
    dest=RAW/(name+'.zip');tmp=dest.with_suffix('.partial')
    unique=set();index={}
    with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for label,path in files:
            data=path.read_bytes();sha=hashlib.sha256(data).hexdigest()
            index[label]=sha
            if sha not in unique:
                z.writestr('sha256/'+sha,data);unique.add(sha)
        z.writestr('index.json',json.dumps(index,indent=1)+'\n')
    with zipfile.ZipFile(tmp) as z:
        assert not z.testzip()
        for sha in unique:assert hashlib.sha256(z.read('sha256/'+sha)).hexdigest()==sha
    tmp.replace(dest)
def subtree(root,base=None):
    return [(str(f.relative_to(base or root)),f) for f in sorted(root.rglob('*')) if f.is_file()]
def inputs():
    found={}
    for c in DSET:
        found.update({f'{c}/'+n:DSET[c]/n for n in ('rr_graph.xml','packed.net','fixed.place')})
        found[c+'/arch.xml']=XML[c]
        for n in ('samples.json','stock/wire_map.bin','stock/routed.route','stock/receipt.json','ref/capture.bin'):
            found[c+'/'+n]=GOLD[c]/n
    found['circuit.blif']=CIRCUIT
    pack('qualified-inputs',found.items())
def delivery(root):
    files={f.name:f for f in [D/'build'/n for n in ('vpr','client.cpp','client.so','service.cu','service.inc','service','router_lookahead_map.cpp','nvcc.log')]}
    for f in (P5/'build/startup.so',P5/'ipc.hpp',P5/'gpu_timing.hpp',OLDST/'build/dispatcher.so',READER,OLD/'build/cpu_profile.so'):
        files['dependencies/'+f.name]=f
    pack('software',files.items())
    for block in range(5):
        p=root/str(block);assert len(list(p.glob('*/*/session.json')))==24
        assert len(list(p.glob('*/*/*/native/readback/receipt.json')))==144
        if not (RAW/f'block-{block}.zip').exists():pack(f'block-{block}',subtree(p,root))
    pack('worker',[(str(f.relative_to(root)),f) for f in sorted(root.rglob('*')) if f.is_file() and not f.relative_to(root).parts[0].isdigit()])
    pre=D/'runs'
    pack('local-qualification',sum((subtree(p,pre) for p in sorted(pre.iterdir()) if p.is_dir() and p.name!=root.name and not p.name.startswith('h100')),[]))
if __name__=='__main__':
    if sys.argv[1]=='inputs':inputs()
    elif sys.argv[1]=='block':
        root=D/'runs'/sys.argv[2];block=sys.argv[3];p=root/block
        assert len(list(p.glob('*/*/*/native/readback/receipt.json')))==144
        pack('block-'+block,subtree(p,root))
    else:delivery(D/'runs'/sys.argv[1])
