"""Run independent, interleaved batch processes with native workload and per-slice accounting."""
import argparse
import hashlib
import tempfile
from pathlib import Path
import random
import re
import resource
import subprocess
import sys
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent))
from evidence import HERE,OLD,read,digest,write_table
from p1_worker import validate_inputs,worker_env
from p2_cpu import invoke,save

def trial(root,case,rep,size,arm):
    p=root/case/str(rep)/str(size)/arm
    src=HERE/'runs/p1/p1-1201-b'/case/'primary/0'/arm
    record=read(src/'invocation.json')
    args=[s.replace(str(src)+'/',str(p)+'/') for s in record['command']]
    assert digest(Path(args[0]))==record['binary']
    args[0]=str(HERE/'build/cross-arch-v1/observed-vpr')
    assert digest(Path(args[0]))==read(BASE/'build_binding.json')['binaries']['observed-vpr']
    env=record['environment']
    frontier=Path(env['VPR_LA_BACKEND'])
    assert digest(frontier)==record['backend']
    dispatcher=HERE/'build/cross-arch-v1/batch8b.so'
    assert digest(dispatcher)==read(BASE/'batch_binding.json')['binary']
    env.update(LA_FRONTIER_LIBRARY=str(frontier),LA_BATCH_SIZE=str(size),VPR_LA_BACKEND=str(dispatcher))
    meta=read(OLD/'samples.json')[case]
    assert meta['samples']==40
    for filename in read(root/(case+'-inputs.json')).values():
        with Path(filename['path']).open('rb') as f:
            while f.read(8<<20):pass
    log=p.parent/(arm+'-device.csv')
    p.parent.mkdir(parents=True,exist_ok=True)
    with log.open('x') as stream, tempfile.NamedTemporaryFile(dir='/dev/shm') as samples:
        samples.truncate(meta['samples']*meta['output_cells']*8)
        samples.flush()
        env['LA_OBSERVED_RESULT']=samples.name
        monitor=subprocess.Popen(['nvidia-smi','--query-gpu=timestamp,memory.used,memory.free',
                                  '--format=csv,noheader,nounits','-lms','100'],stdout=stream)
        try:
            rec=invoke(p,args,env)
            rss=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        finally:
            monitor.terminate()
            monitor.wait()
        samples.seek(0)
        sample_hash=hashlib.sha256(samples.read()).hexdigest()
        if sample_hash!=meta['output_sha256']:
            samples.seek(0)
            (p/'failed-samples.bin').write_bytes(samples.read())
            raise RuntimeError(f'complete sample output differs at {p}')
    assert rec['full'] and rec['wire_map.bin']==read(src/'receipt.json')['map']
    def fields(line):
        return dict(re.findall(r'(\w+)=([\d.]+)',line))
    def metrics(prefix):
        return [fields(s) for s in rec['metrics'] if s.startswith(prefix+' ')]
    # The native compute timer uses stderr while VPR buffers stdout. The two
    # streams can meet inside a line when both are redirected to process.log.
    raw_log=(p/'process.log').read_text(errors='replace')
    timer_pattern=r'V3_COMPUTE_NS ([0-9]+)\r?\n'
    timers=re.findall(timer_pattern,raw_log)
    if len(timers)!=1:
        raise ValueError(f'expected exactly one native construction timer in {p}')
    rec['metrics']=re.sub(timer_pattern,'',raw_log).splitlines()
    slices=metrics('LA_BATCH_SLICE')
    assert [(int(r['first']),int(r['count'])) for r in slices]==[(i,min(size,40-i)) for i in range(0,40,size)]
    devices=metrics('LA_FRONTIER')
    assert len(devices)==len(slices)
    mem=[int(l.split(',')[1]) for l in log.read_text().splitlines() if l.count(',')==2]
    total=int(timers[0])/1e9
    live,=metrics('LA_LIVE')
    row=dict(case=case,rep=rep,size=size,arm=arm,sample_sha256=sample_hash,construction_s=total,process_s=rec['process_ns']/1e9,
             peak_host_rss_kib=rss,board_baseline_mib=mem[0],board_peak_mib=max(mem),
             board_peak_delta_mib=max(mem)-mem[0],sample_interval_ms=100,
             peak_slice_requested_bytes=max(int(r['device_alloc_bytes']) for r in devices),
             cumulative_requested_bytes=sum(int(r['device_alloc_bytes']) for r in devices),
             h2d_bytes=sum(int(r['h2d_bytes']) for r in devices),slice_count=len(slices),
             total_prepare_s=sum(float(r['prepare_s']) for r in slices),
             subsequent_prepare_s=sum(float(r['prepare_s']) for r in slices[1:]),
             read_decode_s=float(live['readback_s']),merge_s=float(live['merge_s']),search_s=float(live['resident_s']))
    assert abs(row['total_prepare_s']-float(live['prepare_s']))<1e-6
    save(p/'measured.json',row)

def run(attempt,arms):
    root=HERE/'runs/cross-arch-resource'/attempt
    root.mkdir(parents=True,exist_ok=False)
    save(root/'environment.json',worker_env())
    blocks={}
    rng=random.Random(20261204)
    for case in ('bnn','gemm'):
        save(root/(case+'-inputs.json'),validate_inputs(case))
        for rep in range(5):
            combos=[]
            sizes=[4,8,16,40]
            rng.shuffle(sizes)
            for size in sizes:
                ordered=arms.copy()
                rng.shuffle(ordered)
                combos.extend((size,arm) for arm in ordered)
            blocks[f'{case}/{rep}']=combos
    save(root/'design.json',blocks)
    rows=[]
    for block,combos in blocks.items():
        case,rep=block.split('/')
        for size,arm in combos:
            # One new Python process per trial isolates wait4/RUSAGE_CHILDREN.
            args=[sys.executable,'-B',__file__,attempt,'--trial',case,rep,str(size),arm]
            subprocess.run(args,check=True)
            rows.append(read(root/case/rep/str(size)/arm/'measured.json'))
    write_table(root/'measured.csv',rows)
    save(root/'complete.json',dict(records=len(rows),arms=arms))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('attempt')
    parser.add_argument('--dense',action='store_true')
    parser.add_argument('--trial',nargs=4)
    a=parser.parse_args()
    if a.trial:
        c,r,n,arm=a.trial
        trial(HERE/'runs/cross-arch-resource'/a.attempt,c,int(r),int(n),arm)
    else:run(a.attempt,['B0','B1','B2'] if a.dense else ['B1','B2'])
