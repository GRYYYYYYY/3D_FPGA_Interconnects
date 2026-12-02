from qualify_cases import *
import random,os,tempfile,socket,subprocess,sys
def trial(c,arm,backend,p):
    args,env=args_for(c,arm,p)
    args[0]=str(PREV/'build/cross-arch-v1/observed-vpr')
    env.pop('LA_CHECK_MAPPING');env.pop('LA_SAMPLE_OUTPUT')
    env['VPR_LA_BACKEND']=str(OLD/'build'/f'{backend}_profile.so')
    meta=read(P/'runs/qualification'/c/'samples.json')
    for file in [args[1],args[2],*(args[args.index(k)+1] for k in ('--net_file','--place_file','--read_rr_graph'))]:
        with open(file,'rb') as f:
            while f.read(8<<20):pass
    with tempfile.NamedTemporaryFile(dir='/dev/shm') as buf:
        buf.truncate(meta['samples']*meta['cells']*8);buf.flush()
        env['LA_OBSERVED_RESULT']=buf.name
        rec=invoke(p,args,env);buf.seek(0);data=buf.read()
    result=check(c,data,rec);save(p/'check.json',result)
    if not all(result[k] for k in ('array_equal','missing_equal','map_equal')):
        (p/'failure.bin').write_bytes(data);raise RuntimeError(f'output mismatch: {p}')
    validate(p,args,rec)
def run(cohort):
    root=P/'runs'/cohort;root.mkdir(parents=True,exist_ok=False)
    os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:8])
    backends=['cpu'] if cohort=='cpu01' else ['cpu','gpu']
    gpu=subprocess.check_output(['nvidia-smi','--query-gpu=name,uuid,driver_version','--format=csv,noheader'],text=True).strip() if 'gpu' in backends else ''
    if gpu:assert len(gpu.splitlines())==1 and 'H100' in gpu
    assert all((P/'runs/qualification'/c/'complete.json').is_file() for c in CASES)
    files=[READER,PREV/'build/cross-arch-v1/observed-vpr',CIRCUIT,*(OLD/'build'/f'{b}_profile.so' for b in backends)]
    for c in CASES:files.extend([P/'architectures'/f'{c}.xml',*(P/'runs/input'/c/n for n in ('rr_graph.xml','packed.net','fixed.place'))])
    bindings={str(f):digest(f) for f in files}
    if gpu:
        expected=read(P/'runs/cpu01/runtime.json')['bindings']
        assert all(bindings[k]==v for k,v in expected.items())
    save(root/'runtime.json',dict(host=socket.gethostname(),cpuinfo=next(l.strip() for l in Path('/proc/cpuinfo').read_text().splitlines() if l.startswith('model name')),gpu=gpu,affinity=sorted(os.sched_getaffinity(0)),bindings=bindings))
    rng=random.Random(202612026);order=[]
    for rep in range(5):
        cases=list(CASES);rng.shuffle(cases)
        for c in cases:
            arms=[(b,a) for b in backends for a in ('compact','geometry')];rng.shuffle(arms)
            order.extend(dict(rep=rep,case=c,arm=a,backend=b) for b,a in arms)
    save(root/'order.json',order)
    for r in order:
        trial(r['case'],r['arm'],r['backend'],root/str(r['rep'])/r['case']/r['backend']/r['arm'])
    save(root/'complete.json',dict(trials=len(order)))
if __name__=='__main__':run(sys.argv[1])
