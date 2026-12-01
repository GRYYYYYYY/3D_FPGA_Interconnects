"""Execute only P1, serially, on one allocated worker. Each process writes its own receipt."""
import argparse
import ctypes
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from evidence import ARMS, CASES, HERE, OLD, WORK, digest, read

def worker_env():
    gpu=subprocess.check_output(['nvidia-smi','--query-gpu=uuid,name,memory.total,driver_version,power.limit','--format=csv,noheader,nounits'],text=True).strip()
    if len(gpu.splitlines())!=1 or 'H100' not in gpu or int(gpu.split(',')[2])<79000:
        raise RuntimeError('requires one H100 80 GB')
    quota,period=map(int,Path('/sys/fs/cgroup/cpu.max').read_text().split())
    memory=int(Path('/sys/fs/cgroup/memory.max').read_text())
    model=next(l for l in Path('/proc/cpuinfo').read_text().splitlines() if l.startswith('model name'))
    if '8462Y+' not in model or quota!=10*period or memory!=200<<30:
        raise RuntimeError((model,quota,period,memory))
    cpus=[];seen=set()
    for cpu in sorted(os.sched_getaffinity(0)):
        base=Path(f'/sys/devices/system/cpu/cpu{cpu}')
        key=tuple((base/'topology'/k).read_text().strip() for k in ('physical_package_id','core_id'))
        if (base/'node0').exists() and key not in seen:
            seen.add(key);cpus.append(cpu)
        if len(cpus)==8:break
    if len(cpus)!=8:raise RuntimeError('eight local physical cores required')
    os.sched_setaffinity(0,cpus)
    mask=ctypes.c_ulong(1)
    if ctypes.CDLL(None).syscall(238,2,ctypes.byref(mask),64)!=0: raise RuntimeError('NUMA policy failed')
    os.environ['CUDA_VISIBLE_DEVICES']=gpu.split(',')[0]
    return dict(gpu=gpu,host=socket.gethostname(),cpus=cpus,cpu=model,quota=[quota,period],memory=memory,
                revision=subprocess.check_output(['git','-C',WORK,'rev-parse','HEAD'],text=True).strip())

def validate_inputs(case):
    inv=read(OLD/'runs/formal'/case/'0/generic/invocation.json')
    cmd=inv['command']
    files={'architecture':cmd[1],'circuit':cmd[2]}
    for k,flag in [('packed_netlist','--net_file'),('placement','--place_file'),('rr_graph','--read_rr_graph')]:
        files[k]=cmd[cmd.index(flag)+1]
    manifest=read(OLD/'INPUT_MANIFEST.json')[case]
    result={}
    for k,v in files.items():
        p=Path(v).resolve(strict=True)
        expected=manifest['inputs'][k]['sha256'] if 'inputs' in manifest else manifest[str(p)]
        result[k]=dict(path=str(p),sha256=digest(p))
        if result[k]['sha256']!=expected:raise RuntimeError((case,k))
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument('attempt')
    p.add_argument('cases',nargs='+',choices=CASES)
    args=p.parse_args()
    if not args.attempt.replace('-','').isalnum():raise ValueError('invalid attempt ID')
    out=HERE/'runs/p1'/args.attempt
    out.mkdir(parents=True,exist_ok=False)
    (out/'environment.json').write_text(json.dumps(worker_env(),indent=2)+'\n')
    diag=read(OLD/'DIAGNOSTIC_BINDING.json')
    for key,sha in {**{'build/'+k:v for k,v in diag['protected_binaries'].items()},'build/gpu_profile.so':diag['conditional_builds']['build/gpu_profile.so']}.items():
        if digest(OLD/key)!=sha:raise RuntimeError(key)
    if digest(HERE/'build/diagnostic/vpr')!=read(HERE/'audit/diagnostic_build.json')['binary']:
        raise RuntimeError('native probe binary changed')
    with (out/'dense_compile.log').open('w') as f:
        dense_build=subprocess.run([sys.executable,HERE/'build_dense_probe.py'],check=False,stdout=f,stderr=subprocess.STDOUT)
    design=read(HERE/'p1_design.json')
    def invoke(case,arm,phase,repeat):
        path=out/case/phase/str(repeat)/arm
        return subprocess.run([sys.executable,HERE/'invocation.py',case,arm,phase,path]).returncode
    for case in args.cases:
        cd=out/case;cd.mkdir()
        (cd/'input_binding.json').write_text(json.dumps(validate_inputs(case),indent=2)+'\n')
        for arm in ('B0','B1','B2'):
            if invoke(case,arm,'qual',0): raise RuntimeError((case,arm,'qualification'))
        optional_ok=dense_build.returncode==0 and invoke(case,'B3','qual',0)==0
        for i,order in enumerate(design['blocks'][case]):
            for arm in order:
                if arm=='B3' and not optional_ok:continue
                if invoke(case,arm,'primary',i):
                    if arm=='B3':
                        optional_ok=False
                    else: raise RuntimeError((case,arm,i))
        for arm in design['capture_free_production_checks']:
            if invoke(case,arm,'production',0):raise RuntimeError((case,arm,'production'))
        (cd/'complete.json').write_text(json.dumps(dict(core_blocks=5,b3_complete=optional_ok))+'\n')
if __name__=='__main__':
    main()
