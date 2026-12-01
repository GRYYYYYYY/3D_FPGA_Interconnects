"""Qualify two preselected native diffeq architectures with the frozen Stock and FP32 engines."""
import argparse
from array import array
import json
import os
from pathlib import Path
import re
import shutil
import socket
import struct
import subprocess
import sys
import time

from evidence import HERE, OLD, digest, read
sys.path.insert(0, str(OLD))
from run_native import sample_tail

VTR = HERE.parents[2] / '3D_FPGA_routing'
ORIGINAL = VTR / 'results/runs/baseline_diffeq_w100_seed1'
SMALL = VTR / 'vendor/vtr/vtr_flow/arch/multi_die/simple_arch/3d_k4_N4_90nm_opin_per_side.xml'
LIBPATH = read(OLD/'runs/qual/density3/0/ref/invocation.json')['environment']['LD_LIBRARY_PATH']


def save(path, obj):
    path.write_text(json.dumps(obj, indent=2) + '\n')


def invoke(path, cmd, env):
    path.mkdir(parents=True, exist_ok=False)
    args = list(map(str, cmd))
    base = {k:v for k,v in os.environ.items() if not k.startswith(('VPR_', 'LA_', 'R61_'))}
    binding = dict(binary=digest(Path(args[0])), host=socket.gethostname(),
                   affinity=sorted(os.sched_getaffinity(0)))
    if 'VPR_LA_BACKEND' in env:
        binding['backend'] = digest(Path(env['VPR_LA_BACKEND']))
    save(path/'invocation.json', dict(command=args,environment=env,**binding))
    start = time.monotonic_ns()
    with (path/'process.log').open('w') as stream:
        proc = subprocess.run(args,env=dict(base,**env),cwd=path,stdout=stream,stderr=subprocess.STDOUT)
    elapsed = time.monotonic_ns()-start
    log = (path/'process.log').read_text(errors='replace')
    cpds = re.findall(r'Final critical path delay \(least slack\):\s*([\d.]+)',log)
    lengths = re.findall(r'Total wirelength:\s*(\d+)',log)
    rec = dict(exit=proc.returncode,process_ns=elapsed,full='Completed routing consistency check successfully' in log,
               cpd=float(cpds[-1]) if cpds else None,wirelength=int(lengths[-1]) if lengths else None,
               metrics=[s for s in log.splitlines() if s.startswith(('V3_COMPUTE_NS','MECH_','LA_'))])
    for file in ('routed.route','wire_map.bin','samples.bin'):
        if (path/file).is_file():
            rec[file]=digest(path/file)
    save(path/'receipt.json',rec)
    proc.check_returncode()
    return rec


def capture(path):
    with path.open('rb') as f:
        magic,n,e,j,k,c,g = struct.unpack('=7Q',f.read(56))
        f.seek(8*(n+1)+16*n+8*e+8*k,1)
        jobs = [struct.unpack('=6I',f.read(24)) for _ in range(j)]
        targets=[]
        for job in jobs:
            mapped=array('i')
            mapped.fromfile(f,n)
            targets.append(len(set(mapped)-{-1}))
    return dict(nodes=n,edges=e,samples=j,cells=c,groups=g,jobs=jobs,distinct_targets=targets,
                output_sha256=sample_tail(path),capture_sha256=digest(path))


def run(case, attempt):
    root = HERE/'runs/p2'/attempt/case
    root.mkdir(parents=True,exist_ok=False)
    src=read(ORIGINAL/'manifest.json')['command']
    arch=Path(src[1]) if case=='hecate' else SMALL
    inputs=root/'input'
    if case=='hecate':
        inputs.mkdir()
        for name in ('fixed.place','packed.net'):
            shutil.copyfile(ORIGINAL/name,inputs/name)
        (inputs/'rr_graph.xml').symlink_to(ORIGINAL/'rr_graph.xml')
        width,util='30','0.1'
    else:
        width,util='0','0.6'
        cmd=[src[0],arch,src[2],'--seed','1','--num_workers','8','--route_chan_width','100',
             '--target_utilization',util,'--pack','--place','--net_file','packed.net','--place_file','fixed.place',
             '--write_rr_graph','rr_graph.xml']
        invoke(inputs,cmd,dict(LD_LIBRARY_PATH=LIBPATH))
    files=[arch,Path(src[2]),*(inputs/n for n in ('packed.net','fixed.place','rr_graph.xml'))]
    save(root/'inputs.json',[dict(path=str(p),sha256=digest(p)) for p in files])
    for arm in ('stock','ref','compact','geometry'):
        template=OLD/('runs/formal/density3/0/stock/invocation.json' if arm=='stock' else 'runs/qual/density3/0/ref/invocation.json')
        inv=read(template)
        cmd=inv['command']
        cmd[1:3]=[str(arch),src[2]]
        env=inv['environment']
        p=root/arm
        if arm=='ref':
            env['R61_CAPTURE']=str(p/'capture')
        if arm in ('geometry','compact'):
            cmd[0]=str(HERE/'build/diagnostic/vpr')
            del env['R61_CAPTURE']
            env.update(VPR_LA_BACKEND=str(OLD/'build/cpu_profile.so'),VPR_LA_MAPPING='M1' if arm=='compact' else 'M2',
                       LA_CHECK_MAPPING='1',LA_SAMPLE_OUTPUT=str(p/'samples.bin'))
        for opt,value in {'--device_width':width,'--target_utilization':util,'--route_chan_width':'100',
                          '--router_algorithm':'timing_driven','--net_file':inputs/'packed.net','--place_file':inputs/'fixed.place',
                          '--read_rr_graph':inputs/'rr_graph.xml','--route_file':p/'routed.route',
                          '--write_router_lookahead':p/'wire_map.bin'}.items():
            cmd[cmd.index(opt)+1]=str(value)
        rec=invoke(p,cmd,env)
        assert rec['full'] and rec['cpd'] and rec['wirelength']
        reader=cmd[:]
        reader[0]=src[0]
        reader.remove('--route')
        i=reader.index('--write_router_lookahead')
        del reader[i:i+2]
        rr=invoke(p/'readback',reader,dict(LD_LIBRARY_PATH=LIBPATH,OMP_NUM_THREADS='8'))
        assert rr['full'] and rr['cpd']==rec['cpd'] and rr['wirelength']==rec['wirelength']
        if arm=='ref':
            save(root/'samples.json',capture(p/'capture.bin'))
        if arm in ('compact','geometry'):
            assert rec['samples.bin']==read(root/'samples.json')['output_sha256']
            assert rec['wire_map.bin']==read(root/'ref/receipt.json')['wire_map.bin']
    save(root/'qualified.json',dict(case=case,arms=['stock','ref','compact','geometry'],independent_readbacks=4))


if __name__=='__main__':
    arg=argparse.ArgumentParser()
    arg.add_argument('case',choices=('hecate','l1'))
    arg.add_argument('attempt')
    a=arg.parse_args()
    run(a.case,a.attempt)
