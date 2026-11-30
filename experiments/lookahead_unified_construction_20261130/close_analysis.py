"""Require complete formal evidence before emitting final quantitative tables."""
from run_native import here
from summarize_matrix import analyze,write_csv
from collections import defaultdict
import json,statistics,re
def read(path):return json.loads(path.read_text())
def formal():
    raw,paired,summary=analyze();s=read(here/'selection.json')
    na=read(here/'BASELINE_MANIFEST.json')['native_arm']
    scope=['gemm','bnn','lstm','density3','density12']
    expected=set()
    for case in scope:
        arms={'stock','generic','alt_cuda',s['mapped']}
        if case in na:arms.update([na[case],'alt_cpu','M1','M2'])
        if case in ('gemm','bnn'):arms.update(['GPU_M1','GPU_M2'])
        expected.update((case,arm,str(i)) for arm in arms for i in range(3))
    actual={(r['case'],r['arm'],r['repeat']) for r in raw}
    if actual!=expected:raise RuntimeError(f'missing={expected-actual}, extra={actual-expected}')
    if not all(r['route_readback'] for r in raw):raise RuntimeError('incomplete native readbacks')
    by={(r['case'],r['arm'],int(r['repeat'])):r for r in raw}
    gates={(r['case'],r['arm'],int(r['repeat'])):r['qor_pass'] for r in paired}
    means={(r['case'],r['arm']):r for r in summary}
    comparisons=[]
    for case in scope:
        def fastest(arms):return min(arms,key=lambda a:means[case,a]['construction_s_mean'])
        conservative=fastest(['generic','alt_cuda'])
        options=[('fastest_general',conservative),('deployable_general',s['deployable_generic']),('stock','stock')]
        if case in na:options.extend([('strongest_rule_cpu',fastest(['alt_cpu','M1','M2'])),('native_cpu',na[case])])
        for role,arm in options:
            for i in range(3):
                f=by[case,s['mapped'],i];r=by[case,arm,i]
                comparisons.append(dict(case=case,repeat=i,comparator_role=role,comparator=arm,candidate=s['mapped'],
                    construction_ratio=r['construction_s']/f['construction_s'],process_ratio=r['process_s']/f['process_s'],
                    full_qor=gates[case,arm,i] and gates[case,s['mapped'],i]))
    write_csv('strong_comparisons.csv',comparisons)
    return raw,paired,s

def close():
    raw,paired,s=formal()
    capacity=[]
    for size in (4,16,40):
        for arm in ('generic','GPU_M2'):
            p=here/'runs/batches'/str(size)/arm/'receipt.json';r=read(p)
            assert r['exit']==0 and r['samples_equal'] and r['map_equal']
            timed_dir=here/'runs/batch_timing/bnn'/str(size)/arm
            timed=read(timed_dir/'receipt.json')
            env=read(timed_dir/'invocation.json')['environment']
            assert timed['exit']==0 and timed['map']==read(here/'runs/qual/bnn/0'/arm/'receipt.json')['map']
            assert 'LA_SAMPLE_OUTPUT' not in env and 'LA_CHECK_MAPPING' not in env
            def build_s(row):
                return int(next(x.split()[1] for x in row['metrics'] if x.startswith('V3_COMPUTE_NS')))/1e9
            cap=dict(batch=size,arm=arm,device_used_mib=r['max_used_mib'],idle_mib=r['baseline_mib'],
                     process_s=timed['process_ns']/1e9,construction_s=build_s(timed),
                     capture_profile_construction_s=build_s(r))
            cap['total_h2d']=sum(int(re.search(r'h2d_bytes=(\d+)',x)[1]) for x in r['metrics'] if x.startswith('LA_FRONTIER'))
            capacity.append(cap)
    write_csv('batch_capacity.csv',capacity)
    full_size=[]
    for case,directory in [('bnn','batches'),('gemm','gemm_capacity')]:
        base=here/'runs'/directory
        for arm in ('alt_cuda','generic','GPU_M1','GPU_M2'):
            path=base/'legacy_dense' if arm=='alt_cuda' else base/'40'/arm
            rec=read(path/'receipt.json')
            assert rec['exit']==0
            if arm!='alt_cuda':assert rec['samples_equal'] and rec['map_equal']
            points=[line.split(',') for line in (path/'memory.csv').read_text().splitlines() if line.count(',')==2]
            used=[int(row[1]) for row in points]
            assert max(used)==rec['max_used_mib']
            full_size.append(dict(case=case,arm=arm,sample_period_ms=100,snapshot_count=len(points),
                                  idle_mib=used[0],sampled_peak_mib=max(used),additional_mib=max(used)-used[0],
                                  min_observed_free_mib=min(int(row[2]) for row in points)))
    write_csv('full_size_memory.csv',full_size)
    totals=dict(formal_processes=len(raw),full_readbacks=sum(r['route_readback'] for r in raw),
                paired_quality_failures=[r for r in paired if not r['qor_pass']],selection=s,
                legacy_dense_peak=read(here/'runs/batches/legacy_dense/receipt.json'),
                budget=read(here/'ALLOCATION_LEDGER.json'))
    (here/'analysis_receipt.json').write_text(json.dumps(totals,indent=2)+'\n')
if __name__=='__main__':close()
