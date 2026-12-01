"""Run P2 on a single authorized H100 using the two already-qualified diffeq inputs."""
import argparse
from pathlib import Path
import random

from evidence import HERE, OLD, digest, read, write_table
from p1_worker import worker_env
from p2_cpu import invoke, save


def run(attempt):
    root=HERE/'runs/p2-gpu'/attempt
    root.mkdir(parents=True,exist_ok=False)
    env_record=worker_env()
    save(root/'environment.json',env_record)
    frozen=read(HERE/'runs/p1/p1-1201-b/gemm/qual/0/B1/receipt.json')
    binary=HERE/'build/diagnostic/vpr'
    library=OLD/'build/gpu_profile.so'
    assert digest(binary)==frozen['binary'] and digest(library)==frozen['backend']
    rng=random.Random(20261202)
    design={}
    for case in ('hecate','l1'):
        arms=['B0','B1','B2']
        rng.shuffle(arms)
        # Rotate a random permutation through the first three positions, then reverse two.
        design[case]=[arms[i:]+arms[:i] for i in range(3)]+[arms[::-1],arms[1::-1]+arms[2:]]
    save(root/'design.json',design)
    rows=[]
    for case,blocks in design.items():
        ref=HERE/'runs/p2/p2-01'/case
        assert read(ref/'qualified.json')['independent_readbacks']==4
        inputs=read(ref/'inputs.json')
        for item in inputs:
            assert digest(Path(item['path']))==item['sha256']
        samples=read(ref/'samples.json')
        expected=read(ref/'ref/receipt.json')['wire_map.bin']
        q=ref/'compact'
        for phase,idx,order in [('qual',0,['B0','B1','B2'])]+[('cold',i,a) for i,a in enumerate(blocks)]:
            for arm in order:
                p=root/case/phase/str(idx)/arm
                inv=read(q/'invocation.json')
                args=[s.replace(str(q)+'/',str(p)+'/') for s in inv['command']]
                env=inv['environment']
                env['VPR_LA_BACKEND']=str(library)
                for key in ('LA_SAMPLE_OUTPUT','LA_CHECK_MAPPING','VPR_LA_MAPPING'):
                    env.pop(key,None)
                if arm!='B0': env['VPR_LA_MAPPING']={'B1':'M1','B2':'M2'}[arm]
                if phase=='qual':
                    env['LA_SAMPLE_OUTPUT']=str(p/'samples.bin')
                    if arm!='B0':env['LA_CHECK_MAPPING']='1'
                for item in inputs:
                    with Path(item['path']).open('rb') as stream:
                        while stream.read(8<<20):pass
                rec=invoke(p,args,env)
                assert rec['full'] and rec['wire_map.bin']==expected
                if phase=='qual':assert rec['samples.bin']==samples['output_sha256']
                reader=read(q/'readback/invocation.json')
                args=[s.replace(str(q)+'/',str(p)+'/') for s in reader['command']]
                rr=invoke(p/'readback',args,reader['environment'])
                assert rr['full'] and rr['cpd']==rec['cpd'] and rr['wirelength']==rec['wirelength']
                t=int(next(s.split()[1] for s in rec['metrics'] if s.startswith('V3_COMPUTE_NS ')))/1e9
                rows.append(dict(case=case,phase=phase,rep=idx,arm=arm,construction_s=t,
                                 process_s=rec['process_ns']/1e9,cpd=rr['cpd'],wirelength=rr['wirelength']))
    write_table(root/'verified.csv',rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('attempt')
    run(parser.parse_args().attempt)
