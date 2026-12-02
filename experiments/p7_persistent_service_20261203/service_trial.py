"""Native clients, validated cache and one serial GPU arena per resident session."""
from sources import *
from contextlib import ExitStack,contextmanager
from concurrent.futures import ThreadPoolExecutor

import os,socket,subprocess,tempfile,threading,time,random,math,re
from collections import defaultdict

now=time.monotonic_ns
B=D/'build'
INPUT=read(D/'inputs.json')
REQUESTS=read(D/'requests.json')
BIND={}
GOLD_BYTES={}
for c,meta in INPUT.items():
    with (GOLD[c]/'ref/capture.bin').open('rb') as f:
        f.seek(-meta['sources']*meta['cells']*8,2);GOLD_BYTES[c]=f.read()
    assert hashlib.sha256(GOLD_BYTES[c]).hexdigest()==meta['expected_samples']

def cache_key(c,arm,batch):
    live=input_data(c)
    assert live==INPUT[c],c
    return dict(**{k:live[k] for k in ('architecture','rr_graph','placement','packed_net','circuit','routing_configuration','sample_manifest')},
                software=BIND,algorithm='ALT_BUCKET_FP32_V1',contexts=8,bucket_shift=20,parallel='flat',mapping=arm,batch=batch)

def valid(entry,key,c):
    try:
        return (read(entry/'key.json')==key and digest(entry/'wire_map.bin')==INPUT[c]['expected_map']
                and digest(entry/'samples.bin')==INPUT[c]['expected_samples'])
    except (OSError,ValueError):return False

def publish(entry,key,p,samples):
    with tempfile.TemporaryDirectory(dir=entry.parent) as td:
        stage=Path(td)/'publish';stage.mkdir()
        shutil.copyfile(p/'wire_map.bin',stage/'wire_map.bin')
        (stage/'samples.bin').write_bytes(samples);save(stage/'key.json',key);stage.rename(entry)

@contextmanager
def server(mode,path):
    with tempfile.TemporaryDirectory() as td,(path/'service.log').open('w') as f:
        sock=str(Path(td)/'s')
        t=now()
        cmd=[B/'service',mode,'0']
        if os.environ.get('P7_NCU'):
            cmd=['ncu','--csv','--log-file',str(path/'occupancy.csv'),'--kernel-name','regex:expand','--launch-count','1','--metrics','sm__warps_active.avg.pct_of_peak_sustained_active']+cmd
        proc=subprocess.Popen(cmd,env=dict(os.environ,P5_SOCKET=sock),stdout=f,stderr=subprocess.STDOUT)
        try:
            while not Path(sock).is_socket():
                if proc.poll() is not None:raise RuntimeError(path)
                time.sleep(.001)
            ready=now()
            yield sock
            with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
                s.connect(sock);s.sendall(struct.pack('=Q',0))
            assert proc.wait()==0,path
        finally:
            if proc.poll() is None:proc.terminate();proc.wait()
            save(path/'service_clock.json',dict(pid=proc.pid,start=t,ready=locals().get('ready'),end=now()))

def native_process(p,args,env):
    p.mkdir()
    save(p/'invocation.json',dict(command=args,environment=env))
    child={k:v for k,v in os.environ.items() if not k.startswith(('VPR_','LA_','R61_'))}
    child.update(env)
    with (p/'process.log').open('w') as f:
        start=now();rc=subprocess.run(args,cwd=p,env=child,stdout=f,stderr=subprocess.STDOUT).returncode;end=now()
    assert rc==0,p
    log=(p/'process.log').read_text(errors='replace')
    def last(pattern):return re.findall(pattern,log)[-1]
    rec=dict(exit=rc,start_ns=start,end_ns=end,process_ns=end-start,
        full='Completed routing consistency check successfully' in log,
        cpd=float(last(r'Final critical path delay [(]least slack[)]:\s*([\d.]+)')),
        wirelength=int(last(r'Total wirelength:\s*(\d+)')),construction_ns=int(last(r'V3_COMPUTE_NS (\d+)')))
    for name in ('wire_map.bin','routed.route'):rec[name]=digest(p/name)
    save(p/'receipt.json',rec);return rec

def native_call(p,row,arm,sock,entry=None):
    c=row['case'];args,env=args_for(c,p)
    args[0]=str(B/'vpr')
    args[args.index('--net_file')+1]=str(p.parent/'packed.net')
    env.pop('LA_CHECK_MAPPING');env.pop('LA_SAMPLE_OUTPUT')
    env.update(VPR_LA_BACKEND=str(OLDST/'build/dispatcher.so'),LA_FRONTIER_LIBRARY=str(B/'client.so'),
               VPR_LA_MAPPING=arm,LA_BATCH_SIZE=str(row['batch']),P5_SOCKET=sock,P7_REQUEST=str(row['request_id']),LD_PRELOAD=str(P5/'build/startup.so'))
    if sock=='cpu':
        env['VPR_LA_BACKEND']=str(OLD/'build/cpu_profile.so')
    actual_args=args.copy()
    if entry:actual_args+=['--read_router_lookahead',str(entry/'wire_map.bin')]
    with tempfile.NamedTemporaryFile(dir='/dev/shm') as buf:
        gold=GOLD_BYTES[c];buf.truncate(len(gold));buf.flush()
        env['LA_OBSERVED_RESULT']=buf.name
        rec=native_process(p,actual_args,env)
        buf.seek(0);actual=(entry/'samples.bin').read_bytes() if entry else buf.read()
    stock=read(GOLD[c]/'stock/receipt.json')
    mask=lambda b:bytes(math.isnan(d) for d,_ in struct.iter_unpack('=ff',b))
    checks=dict(array=actual==gold,missing=mask(actual)==mask(gold),map=rec['wire_map.bin']==stock['wire_map.bin'],
                route=rec['routed.route']==stock['routed.route'],timing=rec['cpd']==stock['cpd'],length=rec['wirelength']==stock['wirelength'],full=rec['full'])
    save(p/'check.json',dict(checks=checks,sha=hashlib.sha256(actual).hexdigest(),missing=sum(mask(actual))))
    assert all(checks.values()),(p,checks)
    return actual,(p,args,rec)

def session(path,profile,mode,arm):
    rows=REQUESTS[profile];path.mkdir(parents=True)
    cache=path/'cache';cache.mkdir()
    for row in rows:
        q=path/str(row['request_id']);q.mkdir()
        shutil.copyfile(DSET[row['case']]/'packed.net',q/'packed.net')
    locks={c:threading.Lock() for c in INPUT}
    def request(row,shared,arrival,enqueued):
        rid=row['request_id'];c=row['case'];q=path/str(rid);p=q/'native'
        start=now();lookup=lock_wait=publishing=0;hit=False;key=None
        with ExitStack() as stack:
            sock=shared if shared else stack.enter_context(server('A',q))
            if mode=='D':
                t=now();key=cache_key(c,arm,row['batch']);entry=cache/hvalue(key)
                lookup=now()-t;t=now();stack.enter_context(locks[c]);lock_wait=now()-t
                t=now();hit=valid(entry,key,c);lookup+=now()-t
                if entry.exists() and not hit:raise ValueError('invalid cache entry')
            samples,check=native_call(p,row,arm,sock,entry if hit else None)
            if mode=='D' and not hit:
                t=now();publish(entry,key,p,samples);publishing=now()-t
        finished=now()
        save(q/'request.json',dict(id=rid,case=c,mode=mode,arm=arm,batch=row['batch'],arrival=arrival,enqueued=enqueued,
             start=start,end=finished,hit=hit,lookup_ns=lookup,lock_ns=lock_wait,publish_ns=publishing,key=hvalue(key) if key else None))
        return check
    begin=now()
    with ExitStack() as s:
        shared=s.enter_context(server(mode,path)) if mode!='A' else None
        pool=s.enter_context(ThreadPoolExecutor(max_workers=2 if profile=='burst2' else 1))
        futures=[]
        for row in rows:
            arrival=begin+row['arrival_ns'];time.sleep(max(0,(arrival-now())/1e9))
            futures.append(pool.submit(request,row,shared,arrival,now()))
        checks=[f.result() for f in futures];last=now()
    save(path/'session.json',dict(begin=begin,last=last,end=now(),profile=profile,mode=mode,arm=arm,
         cache_bytes=sum(f.stat().st_size for f in cache.rglob('*') if f.is_file())))
    for p,args,rec in checks:validate(p,args,rec)

def worker(attempt):
    root=D/'runs'/attempt;root.mkdir(parents=True,exist_ok=False)
    gpu=subprocess.check_output(['nvidia-smi','--query-gpu=name,uuid,driver_version','--format=csv,noheader'],text=True).strip()
    assert 'H100' in gpu and len(gpu.splitlines())==1
    os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:8])
    BIND.update({str(p):digest(p) for p in (B/'vpr',B/'service',B/'client.so',P5/'build/startup.so',OLDST/'build/dispatcher.so',READER)})
    save(root/'environment.json',dict(device=gpu,bindings=BIND,host=socket.gethostname(),affinity=sorted(os.sched_getaffinity(0))))
    for c in INPUT:assert input_data(c)==INPUT[c]
    rng=random.Random(20261203);order=[]
    for block in range(5):
        plans=[(str(block),profile,mode,arm) for profile in REQUESTS for mode,arm in [('A','M2'),('B','M2'),('C','M1'),('C','M2'),('D','M1'),('D','M2')]]
        rng.shuffle(plans);order.extend(plans)
    save(root/'order.json',order)
    sampler=subprocess.Popen([sys.executable,'-u',str(D/'sample.py'),str(os.getpid()),str(root/'telemetry.csv')])
    try:
        for i,(block,profile,mode,arm) in enumerate(order):
            session(root/block/profile/(mode+arm),profile,mode,arm)
            print(i+1,block,profile,mode,arm,flush=True)
    finally:sampler.terminate();sampler.wait()
    for row in (REQUESTS['replay'][0],REQUESTS['replay'][1],REQUESTS['burst1'][1],REQUESTS['sweep'][-1]):
        for rep in range(5):
            q=root/'cpu'/row['case']/str(rep);q.mkdir(parents=True)
            shutil.copyfile(DSET[row['case']]/'packed.net',q/'packed.net')
            _,check=native_call(q/'native',dict(row,batch=8),'M2','cpu');validate(*check)
    if shutil.which('ncu'):
        q=root/'counter';q.mkdir();row=REQUESTS['replay'][0]
        shutil.copyfile(DSET[row['case']]/'packed.net',q/'packed.net');os.environ['P7_NCU']='1'
        try:
            with server('C',q) as sock:_,check=native_call(q/'native',row,'M2',sock)
            validate(*check)
        except Exception as exc:save(q/'counter_failure.json',dict(reason=str(exc)))
        finally:del os.environ['P7_NCU']
    save(root/'complete.json',dict(sessions=len(order),requests=6*len(order)))
if __name__=='__main__':worker(sys.argv[1])
