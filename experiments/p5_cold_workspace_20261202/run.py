"""Paired native VPR builds; a private Unix-domain service owns the CUDA context."""
from inputs import *
import hashlib,json,os,random,re,socket,struct,subprocess,tempfile,time
from contextlib import ExitStack
from math import isnan

def native_process(p,args,env):
    p.mkdir(parents=True,exist_ok=False)
    base={k:v for k,v in os.environ.items() if not k.startswith(('VPR_','LA_','R61_'))}
    child=dict(base,**env)
    save(p/'invocation.json',dict(command=args,environment=env,binary=digest(Path(args[0])),host=socket.gethostname(),affinity=sorted(os.sched_getaffinity(0))))
    with (p/'process.log').open('w') as f:
        start=time.monotonic_ns()
        proc=subprocess.run(args,env=child,cwd=p,stdout=f,stderr=subprocess.STDOUT)
        end=time.monotonic_ns()
    log=(p/'process.log').read_text(errors='replace')
    def number(pattern):return re.findall(pattern,log)[-1]
    rec=dict(exit=proc.returncode,start_ns=start,end_ns=end,process_ns=end-start)
    save(p/'receipt.json',rec);proc.check_returncode()
    rec.update(full='Completed routing consistency check successfully' in log,
               cpd=float(number(r'Final critical path delay \(least slack\):\s*([\d.]+)')),
               wirelength=int(number(r'Total wirelength:\s*(\d+)')),
               native_startup_s=(int(number(r'P5_NATIVE_LOADED_NS (\d+)'))-start)/1e9,
               construction_ns=int(number(r'V3_COMPUTE_NS (\d+)')))
    for filename in ('wire_map.bin','routed.route'):
        rec[filename]=digest(p/filename)
    save(p/'receipt.json',rec);return rec

def build_case(case,arm,p,batch,service_socket,direct):
    args,env=native(case,'compact',p)
    args[0]=str(PREV/'build/cross-arch-v1/observed-vpr')
    env.pop('LA_CHECK_MAPPING');env.pop('LA_SAMPLE_OUTPUT')
    frontier=OLD/'build/gpu_profile.so' if direct else P/'build/client.so'
    env.update(LA_FRONTIER_LIBRARY=str(frontier),VPR_LA_BACKEND=str(OLDST/'build/dispatcher.so'),
               LA_BATCH_SIZE=str(batch),VPR_LA_MAPPING=arm,P5_SOCKET=service_socket,LD_PRELOAD=str(P/'build/startup.so'))
    meta=read(REF[case]/'samples.json');n=meta['samples']*meta['cells']*8
    with (REF[case]/'ref/capture.bin').open('rb') as f:f.seek(-n,2);gold=f.read()
    for file in read(P/'input_binding.json')[case]['files']:
        with open(file,'rb') as f:
            while f.read(8<<20):pass
    with tempfile.NamedTemporaryFile(dir='/dev/shm') as buf:
        buf.truncate(n);buf.flush();env['LA_OBSERVED_RESULT']=buf.name
        rec=native_process(p,args,env);buf.seek(0);actual=buf.read()
    mask=lambda data:bytes(isnan(d) for d,c in struct.iter_unpack('=ff',data))
    check=dict(case=case,arm=arm,batch=batch,array=actual==gold,missing_mask=mask(actual)==mask(gold),
               missing=sum(mask(gold)),expected_sha=meta['output_sha256'],actual_sha=hashlib.sha256(actual).hexdigest(),
               native_map=rec['wire_map.bin']==read(REF[case]/'ref/receipt.json')['wire_map.bin'])
    save(p/'check.json',check)
    if not (check['array'] and check['missing_mask'] and check['native_map']):
        (p/'failed.bin').write_bytes(actual);raise ValueError(p)
    return p,args,rec

def session(path,mode,arm,cases,batches,poison=False):
    path.mkdir(parents=True,exist_ok=False)
    save(path/'design.json',dict(mode=mode,arm=arm,cases=cases,batches=batches,poison=poison))
    with tempfile.TemporaryDirectory() as td,(path/'service.log').open('w') as log:
        sock=str(Path(td)/'s');proc=None;checks=[]
        start=time.monotonic_ns()
        if mode!='direct':
            env=dict(os.environ,P5_SOCKET=sock)
            if poison:env['P5_POISON']='1'
            requests=sum(8//b for b in batches)
            proc=subprocess.Popen([P/'build/service',mode,str(requests)],env=env,stdout=log,stderr=subprocess.STDOUT)
            while not Path(sock).is_socket():
                if proc.poll() is not None:raise RuntimeError(f'service startup failed at {path}')
                time.sleep(.001)
        ready=time.monotonic_ns()
        try:
            for ordinal,(case,batch) in enumerate(zip(cases,batches)):
                checks.append(build_case(case,arm,path/str(ordinal),batch,sock,mode=='direct'))
            if proc and proc.wait()!=0:raise RuntimeError(f'service failed at {path}')
        finally:
            if proc and proc.poll() is None:proc.terminate();proc.wait()
        save(path/'session.json',dict(start_ns=start,ready_ns=ready,end_ns=time.monotonic_ns()))
    for p,args,rec in checks:validate(p,args,rec)

def execute(attempt):
    root=P/'runs'/attempt;root.mkdir(parents=True,exist_ok=False)
    info=subprocess.check_output(['nvidia-smi','--query-gpu=name,uuid,driver_version','--format=csv,noheader'],text=True).strip()
    assert 'H100' in info and len(info.splitlines())==1
    os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:8])
    binaries=[P/'build/service',P/'build/client.so',P/'build/startup.so',P/'build/service.cu',OLDST/'build/dispatcher.so',OLD/'build/gpu_profile.so',PREV/'build/cross-arch-v1/observed-vpr',READER]
    save(root/'environment.json',dict(device=info,host=socket.gethostname(),affinity=sorted(os.sched_getaffinity(0)),bindings={str(p):digest(p) for p in binaries}))
    for v in read(P/'input_binding.json').values():
        for name,sha in v['files'].items():assert digest(Path(name))==sha
    rng=random.Random(202612025)
    # Test both full and fragmented launches with maximum size changes and dirty scratch.
    for arm in ('M1','M2'):
        session(root/'qualification'/arm,'D',arm,['Y','X','Y','X'],[8,4,4,8],True)
    for rep in range(5):
        plans=[(c,m,a) for c in ('X','Y') for m in ('A','B','C','D','direct') for a in ('M1','M2')]
        rng.shuffle(plans);save(root/f'block-{rep}.json',plans)
        for case,mode,arm in plans:
            other='Y' if case=='X' else 'X'
            cases=[case] if mode in ('A','B','direct') else [case,case] if mode=='C' else [other,case]
            session(root/'formal'/str(rep)/case/mode/arm,mode,arm,cases,[8]*len(cases))
    save(root/'complete.json',dict(blocks=5,formal_processes=140,qualification_processes=8))
if __name__=='__main__':execute(sys.argv[1])
