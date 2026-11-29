"""One serial comparison block on a resource-qualified worker."""
from run_native import here,b,sha,sample_tail
from pathlib import Path
import json,os,subprocess,sys,statistics
def read(p):return json.loads(p.read_text())
def record(case,arm,r,phase):
    return here/'runs'/phase/case/str(r)/arm/'receipt.json'
def build_s(rec):
    return int(next(x.split()[1] for x in rec['metrics'] if 'V3_COMPUTE_NS' in x))/1e9
def once(case,arm,r,phase):
    receipt=record(case,arm,r,phase)
    if not receipt.exists():
        cmd=[sys.executable,str(here/'run_native.py'),case,arm,str(r),phase]
        subprocess.run(cmd,check=True)
    rec=read(receipt)
    assert rec['exit']==0 and any('Completed routing consistency check' in x for x in rec['metrics']),receipt
    if phase=='qual':
        assert rec.get('samples_equal') and rec.get('map_equal'),receipt
    else:
        native=arm in ('stock','group','flat','pipeline')
        if case.startswith('density'):
            expected=(None if native else read(record(case,'ref',0,'qual'))['map'])
        else:
            ref=b/'qualification'/case/'0'/('stock' if native else 'alt_cpu')/'wire_map.bin'
            expected=sha(ref)
        assert rec.get('map') and (expected is None or rec['map']==expected),receipt
    return rec
def execute(case,repeat):
    native=read(here/'BASELINE_MANIFEST.json')['native_arm']
    if case=='bnn':
        arms=['stock',native[case],'alt_cpu','M1','M2','alt_cuda','generic','GPU_M1','GPU_M2']
    else:
        selected=read(here/'selection.json')
        arms=['stock','alt_cuda','generic',selected['mapped']]
        if case in native:arms[1:1]=[native[case],selected['rule_cpu'],'alt_cpu','M1','M2']
        if case=='gemm':arms+=['GPU_M1','GPU_M2']
        arms=list(dict.fromkeys(arms))
    for arm in arms:
        if arm in ('generic','GPU_M1','GPU_M2','M1','M2') or (case.startswith('density') and arm=='alt_cuda'):once(case,arm,0,'qual')
    r=int(repeat)
    for arm in arms[r:]+arms[:r]:once(case,arm,r,'formal')
    if case=='bnn' and r==2:
        means={arm:statistics.mean(build_s(read(record(case,arm,i,'formal'))) for i in range(3)) for arm in arms}
        selected=dict(bnn_mean_construction_s=means,
                      deployable_generic=min(('alt_cuda','generic'),key=means.get),
                      mapped=min(('GPU_M1','GPU_M2'),key=means.get),
                      rule_cpu=min(('alt_cpu','M1','M2'),key=means.get))
        (here/'selection.json').write_text(json.dumps(selected,indent=2)+'\n')
