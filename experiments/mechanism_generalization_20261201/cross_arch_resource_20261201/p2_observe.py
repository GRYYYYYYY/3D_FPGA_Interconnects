"""Run matched cold constructions and verify each original result array after process exit."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import os
import random
import resource
import struct
import subprocess
import sys
import tempfile

BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent))
from evidence import HERE, OLD, WORK, digest, read, write_table
from p2_cpu import invoke, save
from p1_worker import worker_env
from analyze_p1 import extract
sys.path.insert(0,str(WORK/'scripts'))
from report_native_joint import log_evidence

def one(root,case,arm,rep,gpu):
    ref=HERE/'runs/p2/p2-01'/case
    meta=read(ref/'samples.json')
    count=meta['samples']*meta['cells']
    assert meta['samples']=={'hecate':40,'l1':18}[case]
    p=root/case/str(rep)/arm
    q=ref/'compact'
    inv=read(q/'invocation.json')
    args=[s.replace(str(q)+'/',str(p)+'/') for s in inv['command']]
    args[0]=str(HERE/'build/cross-arch-v1/observed-vpr')
    assert digest(Path(args[0]))==read(BASE/'build_binding.json')['binaries']['observed-vpr']
    env=inv['environment']
    env.pop('LA_CHECK_MAPPING')
    env.pop('LA_SAMPLE_OUTPUT')
    expected=read(HERE/'runs/p1/p1-1201-b/gemm/qual/0/B1/receipt.json')['backend'] if gpu else read(q/'invocation.json')['backend']
    env['VPR_LA_BACKEND']=str(OLD/('build/gpu_profile.so' if gpu else 'build/cpu_profile.so'))
    assert digest(Path(env['VPR_LA_BACKEND']))==expected
    env['VPR_LA_MAPPING']=arm
    for inp in read(ref/'inputs.json'):
        with Path(inp['path']).open('rb') as stream:
            while stream.read(8<<20):pass
    with tempfile.NamedTemporaryFile(dir='/dev/shm') as buf:
        buf.truncate(count*8)
        buf.flush()
        env['LA_OBSERVED_RESULT']=buf.name
        rec=invoke(p,args,env)
        buf.seek(0)
        actual=buf.read()
    # Use the original dense CPU capture, independently of the old Compact qualification.
    with (ref/'ref/capture.bin').open('rb') as f:
        f.seek(-count*8,2)
        golden=f.read()
    def missing_mask(data):
        return bytes(math.isnan(d) for d,c in struct.iter_unpack('=ff',data))
    observed,reference=missing_mask(actual),missing_mask(golden)
    check=dict(sample_bytes=len(actual),samples=meta['samples'],output_cells=meta['cells'],
               missing=sum(observed),missing_mask_equal=observed==reference,array_equal=actual==golden,
               output_sha256=hashlib.sha256(actual).hexdigest(),expected_sha256=meta['output_sha256'],
               map_equal=rec['wire_map.bin']==read(ref/'ref/receipt.json')['wire_map.bin'])
    save(p/'output_check.json',check)
    if not (check['array_equal'] and check['missing_mask_equal'] and check['map_equal']):
        (p/'failed-samples.bin').write_bytes(actual)
        raise RuntimeError(f'output mismatch at {p}')
    reader=read(q/'readback/invocation.json')
    args=[s.replace(str(q)+'/',str(p)+'/') for s in reader['command']]
    rr=invoke(p/'readback',args,reader['environment'])
    assert rec['full'] and rr['full'] and rr['cpd']==rec['cpd'] and rr['wirelength']==rec['wirelength']
    assert log_evidence(p)['last_observed_overused_nodes']==0
    if gpu:
        # extract excludes the validation process and partitions the original V3 clock.
        metrics=extract(dict(rec,ok=True,peak_host_rss_kib=0),meta['samples'])
        del metrics['peak_host_rss_kib']
        return dict(case=case,rep=rep,arm=arm,**metrics)

def run(attempt,gpu):
    root=HERE/'runs/cross-arch-resource'/attempt
    root.mkdir(parents=True,exist_ok=False)
    env=worker_env() if gpu else dict(backend='CPU qualification')
    save(root/'environment.json',env)
    rng=random.Random(20261203)
    rows=[]
    for case in ('hecate','l1'):
        ref=HERE/'runs/p2/p2-01'/case
        for inp in read(ref/'inputs.json'):
            assert digest(Path(inp['path']))==inp['sha256']
        ordered=['M1','M2']
        rng.shuffle(ordered)
        for rep in range(5 if gpu else 1):
            for arm in (ordered if rep%2==0 else ordered[::-1]):
                result=one(root,case,arm,rep,gpu)
                if result:rows.append(result)
    if gpu: write_table(root/'cold.csv',rows)
    save(root/'complete.json',dict(gpu=gpu,verified_processes=20 if gpu else 4))

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('attempt')
    a.add_argument('--cpu-check',action='store_true')
    args=a.parse_args()
    run(args.attempt,not args.cpu_check)
