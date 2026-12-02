import argparse, os, random, tempfile, hashlib, math, struct, socket, subprocess
from qualify import *

def order():
    rng=random.Random(20261202);rows=[]
    for rep in range(5):
        levels=list(LEVELS);rng.shuffle(levels)
        for level in levels:
            conditions=[(8,'dense'),(8,'compact'),(8,'geometry'),(4,'compact'),(4,'geometry')]
            rng.shuffle(conditions)
            rows.extend(dict(rep=rep,level=level,batch=b,arm=a) for b,a in conditions)
    return rows

def run(backend,attempt):
    root=D/'runs'/attempt
    root.mkdir(parents=True,exist_ok=False)
    rows=order();save(root/'order.json',rows)
    device=''
    if backend=='gpu':
        device=subprocess.check_output(['nvidia-smi','--query-gpu=name,uuid,driver_version','--format=csv,noheader'],text=True).strip()
        assert len(device.splitlines())==1 and 'H100' in device
    save(root/'environment.json',dict(backend=backend,host=socket.gethostname(),device=device,
         cpu_quota=Path('/sys/fs/cgroup/cpu.max').read_text() if Path('/sys/fs/cgroup/cpu.max').exists() else None))
    os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:8])
    binding=read(D/'architecture_bindings.json')
    for lev in LEVELS:
        assert read(D/'runs/qual01'/lev/'qualified.json')['arms']==4
        for name in ('packed.net','fixed.place','rr_graph.xml'):
            assert digest(D/'runs/prepare03'/lev/name)==binding[lev][name]
        assert digest(D/'architectures-planar'/f'{lev}.xml')==binding[lev]['xml']
    for r in rows:
        lev=r['level'];arm=r['arm'];b=r['batch']
        p=root/lev/str(r['rep'])/str(b)/arm
        ref=D/'runs/qual01'/lev
        args,env=configuration(lev,'compact',p)
        args[0]=str(PREV/'build/cross-arch-v1/observed-vpr')
        assert digest(Path(args[0]))==read(PREV/'cross_arch_resource_20261201/build_binding.json')['binaries']['observed-vpr']
        for k in ('LA_CHECK_MAPPING','LA_SAMPLE_OUTPUT','VPR_LA_MAPPING'):env.pop(k,None)
        if arm!='dense': env['VPR_LA_MAPPING']='M1' if arm=='compact' else 'M2'
        lib=OLD/'build'/('gpu_profile.so' if backend=='gpu' else 'cpu_profile.so')
        if backend=='cpu' and arm=='dense':lib=D/'build/cpu_dense_count.so'
        env.update(VPR_LA_BACKEND=str(D/'build/dispatcher.so'),LA_BATCH_SIZE=str(b),LA_FRONTIER_LIBRARY=str(lib))
        meta=read(ref/'samples.json');n=meta['samples']*meta['cells']*8
        assert meta['samples']==8
        with (ref/'ref/capture.bin').open('rb') as f:f.seek(-n,2);gold=f.read()
        for filename in (args[1],args[2],*(args[args.index(k)+1] for k in ('--net_file','--place_file','--read_rr_graph'))):
            with open(filename,'rb') as f:
                while f.read(8<<20):pass
        with tempfile.NamedTemporaryFile(dir='/dev/shm') as buf:
            buf.truncate(n);buf.flush();env['LA_OBSERVED_RESULT']=buf.name
            rec=invoke(p,args,env)
            buf.seek(0);actual=buf.read()
        mask=lambda data:bytes(math.isnan(x) for x,y in struct.iter_unpack('=ff',data))
        good=dict(array_equal=actual==gold,missing_mask_equal=mask(actual)==mask(gold),map_equal=rec['wire_map.bin']==read(ref/'ref/receipt.json')['wire_map.bin'])
        save(p/'check.json',dict(**good,missing=sum(mask(actual)),output_sha256=hashlib.sha256(actual).hexdigest(),frontier_sha256=digest(lib)))
        if not all(good.values()):
            (p/'failed-samples.bin').write_bytes(actual)
            raise AssertionError(p)
        validate(p,args,rec)
    save(root/'complete.json',dict(trials=len(rows),backend=backend))
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('backend',choices=['cpu','gpu']);a.add_argument('attempt')
    v=a.parse_args();run(v.backend,v.attempt)
