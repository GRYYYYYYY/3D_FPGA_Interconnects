"""Run one immutable native invocation in an exclusively new output directory."""
import argparse
import json
import os
from pathlib import Path
import re
import resource
import socket
import subprocess
import time
from evidence import ARMS, CASES, HERE, OLD, digest, read

def run(case,arm,phase,out):
    template=read(OLD/'runs/formal'/case/'0/generic/invocation.json')
    cmd=template['command'].copy()
    env=template['environment'].copy()
    production=phase=='production'
    cpu=phase in ('cpu_probe','cpu_primary')
    diagnostic=HERE/'build/diagnostic/vpr'
    cmd[0]=str(OLD/'build/vpr' if production else diagnostic)
    backend=OLD/'build'/('cpu_profile.so' if cpu else 'gpu.so' if production else 'gpu_profile.so')
    if cpu and arm=='B0':
        backend=Path(read(OLD/'runs/profile/bnn/0/alt_cpu/invocation.json')['environment']['VPR_LA_BACKEND'])
    if arm=='B3':
        backend=HERE/'build/diagnostic/dense_profile.so'
    env['VPR_LA_BACKEND']=str(backend)
    if arm!='B0':
        env['VPR_LA_MAPPING']='M1' if arm=='B1' else 'M2'
    out.mkdir(parents=True,exist_ok=False)
    if phase=='qual' or (phase=='cpu_probe' and arm!='B0'):
        env['LA_SAMPLE_OUTPUT']=str(out/'samples.bin')
        if arm!='B0':
            env['LA_CHECK_MAPPING']='1'
    for flag,name in [('--route_file','routed.route'),('--write_router_lookahead','wire_map.bin')]:
        cmd[cmd.index(flag)+1]=str(out/name)
    inputs=[Path(cmd[1]),Path(cmd[2])]
    for flag in ('--net_file','--place_file','--read_rr_graph'):
        i=cmd.index(flag)+1
        cmd[i]=str(Path(cmd[i]).resolve(strict=True))
        inputs.append(Path(cmd[i]))
    for path in inputs:
        with path.open('rb') as f:
            while f.read(8<<20): pass
    rec=dict(case=case,arm=arm,phase=phase,host=socket.gethostname(),gpu=os.environ.get('CUDA_VISIBLE_DEVICES'),
             cpus=sorted(os.sched_getaffinity(0)),binary=digest(Path(cmd[0])),backend=digest(backend))
    (out/'invocation.json').write_text(json.dumps(dict(command=cmd,environment=env,**rec),indent=2)+'\n')
    flags=('VPR_LA_','LA_','R61_','VPR_CPU_','VPR_HYBRID_')
    proc_env={k:v for k,v in os.environ.items() if not k.startswith(flags)}
    proc_env.update(env)
    with (out/'process.log').open('w') as log,(out/'memory.csv').open('w') as memory:
        mon=None
        if not cpu:
            mon=subprocess.Popen(['nvidia-smi','--query-gpu=timestamp,memory.used,memory.free','--format=csv,noheader,nounits','-lms','100'],stdout=memory)
        try:
            start=time.monotonic_ns()
            proc=subprocess.Popen(cmd,cwd=out,env=proc_env,stdout=log,stderr=subprocess.STDOUT)
            if phase=='qual':
                loaded=set()
                while True:
                    pid,status,usage=os.wait4(proc.pid,os.WNOHANG)
                    if pid:break
                    try:
                        for line in Path(f'/proc/{proc.pid}/maps').read_text().splitlines():
                            path=line.split()[-1]
                            if path==str(backend) or path==cmd[0]: loaded.add(path)
                    except FileNotFoundError:
                        pass
                    time.sleep(.1)
                rec['observed_loaded_paths']=sorted(loaded)
            else:
                _,status,usage=os.wait4(proc.pid,0)
            proc.returncode=os.waitstatus_to_exitcode(status)
            rec.update(exit=proc.returncode,process_ns=time.monotonic_ns()-start,peak_host_rss_kib=usage.ru_maxrss)
        finally:
            if mon:
                mon.terminate()
                mon.wait()
    logs=(out/'process.log').read_text(errors='replace')
    rec['metrics']=[s for s in logs.splitlines() if s.startswith(('V3_COMPUTE_NS','LA_','MECH_'))]
    qual=read(OLD/'runs/qual'/case/'0/GPU_M2/receipt.json')
    rec['map']=digest(out/'wire_map.bin') if (out/'wire_map.bin').exists() else None
    rec['map_equal']=rec['map']==qual['map']
    if 'LA_SAMPLE_OUTPUT' in env:
        rec['samples_equal']=(out/'samples.bin').is_file() and digest(out/'samples.bin')==read(OLD/'samples.json')[case]['output_sha256']
    rec['native_full']='Completed routing consistency check successfully' in logs
    rec['cpd']=re.findall(r'Final critical path delay \(least slack\):\s*([\d.]+)',logs)[-1:]
    rec['wirelength']=re.findall(r'Total wirelength:\s*(\d+)',logs)[-1:]
    rec['ok']=not rec['exit'] and rec['map_equal'] and rec.get('samples_equal',True) and rec['native_full'] and bool(rec['cpd'] and rec['wirelength'])
    (out/'receipt.json').write_text(json.dumps(rec,indent=2)+'\n')
    if phase=='qual' and set(rec['observed_loaded_paths'])!={cmd[0],str(backend)}:
        raise RuntimeError(f'loader binding failed, see {out}')
    if not rec['ok']:
        raise RuntimeError(f'failed native invocation, see {out}')
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('case',choices=CASES)
    parser.add_argument('arm',choices=ARMS)
    parser.add_argument('phase',choices=('qual','primary','production','cpu_probe','cpu_primary'))
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    run(args.case,args.arm,args.phase,args.out.resolve())
