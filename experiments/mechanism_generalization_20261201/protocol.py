"""Freeze five complete randomized blocks and the non-overlapping timing definitions."""
import json
import random
from evidence import ARMS, CASES, HERE, OLD, read, table

def freeze():
    rng=random.Random(20261201)
    design={}
    for case in CASES:
        arms=list(ARMS)
        rng.shuffle(arms)
        offsets=list(range(4))
        rng.shuffle(offsets)
        blocks=[arms[i:]+arms[:i] for i in offsets]
        final=arms.copy()
        rng.shuffle(final)
        blocks.append(final)
        design[case]=blocks
    historical=table(OLD/'formal_raw.csv')
    process_estimate=0
    for case in CASES:
        times=[float(r['process_s']) for r in historical if r['case']==case and r['arm']=='GPU_M2']
        process_estimate+=sum(times)/len(times)*(4*5+4+3)
    return dict(seed=20261201,blocks=design,arms=ARMS,qualification_per_arm=1,
                capture_free_production_checks=['B0','B1','B2'],
                estimated_process_hours_including_qualification_and_checks=process_estimate/3600,
                unit='one freshly launched native VPR process; one exclusive GPU UUID and worker for all repetitions within each case')
if __name__=='__main__':
    (HERE/'p1_design.json').write_text(json.dumps(freeze(),indent=2)+'\n')
