"""Supporting same-rule experiment on the two density inputs lacking formal CPU observations."""
import json
import os
import subprocess
import sys
from pathlib import Path
from evidence import HERE, OLD, digest, read
from p1_worker import validate_inputs

def main():
    base=HERE/'runs/cpu-pairs-01'
    base.mkdir(parents=True,exist_ok=False)
    cpus=[];seen=set()
    for cpu in sorted(os.sched_getaffinity(0)):
        p=Path(f'/sys/devices/system/cpu/cpu{cpu}')
        key=tuple((p/'topology'/k).read_text().strip() for k in ('physical_package_id','core_id'))
        if (p/'node0').exists() and key not in seen: cpus.append(cpu);seen.add(key)
        if len(cpus)==8:break
    if len(cpus)!=8:raise RuntimeError('missing eight distinct NUMA0 cores')
    os.sched_setaffinity(0,cpus)
    env={'cpu':next(l for l in Path('/proc/cpuinfo').read_text().splitlines() if l.startswith('model name')),
         'cpus':cpus,'memory_policy':'editor default','task':'capture-free CPU incremental geometry over compact at native J=40'}
    (base/'runtime.json').write_text(json.dumps(env,indent=2)+'\n')
    for case in ('density3','density12'):
        directory=base/case;directory.mkdir()
        (directory/'binding.json').write_text(json.dumps(validate_inputs(case),indent=2)+'\n')
        for a in ('B1','B2'):
            qual=HERE/'runs/cpu-probe-02/density3'/a if case=='density3' else directory/'qual'/a
            if case!='density3':
                subprocess.run([sys.executable,HERE/'invocation.py',case,a,'cpu_probe',qual],check=True)
            r=read(qual/'receipt.json')
            assert r['map_equal'] and r['samples_equal'] and r['binary']==digest(HERE/'build/diagnostic/vpr')
        for rep,order in enumerate(read(HERE/'p1_design.json')['blocks'][case]):
            for a in order:
                if a in ('B1','B2'):
                    subprocess.run([sys.executable,HERE/'invocation.py',case,a,'cpu_primary',directory/str(rep)/a],check=True)
        (directory/'complete.json').write_text('{"paired_blocks":5}\n')
if __name__=='__main__':main()
