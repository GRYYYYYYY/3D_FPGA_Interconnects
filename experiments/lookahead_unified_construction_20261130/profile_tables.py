"""Extract nested phase timers and compare only intervals in a single process."""
import json
import re
from run_native import here
from summarize_matrix import write_csv

STAGES = ('conversion_s','prepare_s','resident_s','readback_s','release_s','service_s','merge_s','total_s')
DETAIL = ('csr_s','mapping_s','count_s','allocation_s','h2d_wall_s')
def fields(line):
    return {k:float(v) for k,v in re.findall(r'(\w+)=(-?[\d.]+)(?= |$)',line)}

def parse(path):
    text = path.read_text(errors='replace').splitlines()
    construction = [int(line.split()[1])/1e9 for line in text if line.startswith('V3_COMPUTE_NS ')]
    calls = [fields(line) for line in text if line.startswith('LA_LIVE ')]
    if not calls or len(construction)!=1:
        return None
    if len(calls)!=1:
        raise ValueError(f'expected one native workload in {path}')
    stages = {k:calls[0][k] for k in STAGES}
    detail = {k:[] for k in DETAIL}
    for line in text:
        if line.startswith(('LA_PREPARATION ','LA_TARGETS ','LA_DEVICE_PREP ')):
            for k,v in fields(line).items():
                if k in detail:
                    detail[k].append(v)
    return dict(construction_s=construction[0],**stages,
                outer_remainder_s=construction[0]-stages['total_s'],
                service_remainder_s=stages['service_s']-sum(stages[k] for k in ('prepare_s','resident_s','readback_s','release_s')),
                **{k:sum(v) if v else None for k,v in detail.items()})

def make():
    rows=[]
    for kind in ('formal','profile','batches','gemm_capacity'):
        for p in sorted((here/'runs'/kind).rglob('process.log')):
            if not (p.parent/'receipt.json').exists() or p.parent.name=='readback':
                continue
            v=parse(p)
            if v is not None:
                rows.append(dict(invocation=p.parent.relative_to(here/'runs'),scope=kind,**v))
    write_csv('phase_breakdown.csv',rows)

if __name__=='__main__':
    make()
