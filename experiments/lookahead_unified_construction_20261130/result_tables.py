"""Summarize paired measurements without pooling inputs, GPUs or repeats."""
import csv
import json
from collections import defaultdict
from statistics import mean, stdev
from run_native import here, b, c
from summarize_matrix import write_csv

def read_csv(name):
    with (here/name).open() as source:
        return list(csv.DictReader(source))

def native_selection():
    selected=json.loads((here/'BASELINE_MANIFEST.json').read_text())['native_arm']
    rows=[]
    for case,archive in [('gemm',b),('bnn',b),('lstm',c)]:
        means={}
        for arm in ('group','flat','pipeline'):
            times=[]
            for path in sorted((archive/'formal'/case).glob(f'*/{arm}/record.json')):
                record=json.loads(path.read_text())
                build=record['e2_ns']*1e-9
                elapsed=record['elapsed_to_exit_ns'] if 'elapsed_to_exit_ns' in record else record['end_ns']-record['begin_ns']
                times.append(build)
                rows.append(dict(case=case,arm=arm,repeat=record['repeat'],construction_s=build,
                                 process_s=elapsed*1e-9,selected=selected[case]==arm,
                                 source_commit='11c3911bbe54332fb5d32198511ce1ae1775f9b4' if case=='lstm' else '671a31e1c9fd18d2242a5c32c4d53ac5f50ec992'))
            assert len(times)==3
            means[arm]=mean(times)
        assert min(means,key=means.get)==selected[case]
    write_csv('native_selection_ablation.csv',rows)

def summarize():
    native_selection()
    paired=read_csv('strong_comparisons.csv')
    groups=defaultdict(list)
    for row in paired:
        groups[row['case'],row['comparator_role'],row['comparator'],row['candidate']].append(row)
    out=[]
    for (case,role,control,candidate), rows in groups.items():
        assert sorted(int(r['repeat']) for r in rows)==[0,1,2]
        summary=dict(case=case,comparator_role=role,comparator=control,candidate=candidate)
        for k in ('construction_ratio','process_ratio'):
            values=[float(r[k]) for r in rows]
            summary[k+'_mean']=mean(values)
            summary[k+'_sd']=stdev(values)
            summary[k+'_min']=min(values)
            summary[k+'_max']=max(values)
        summary['all_qor']=all(r['full_qor']=='True' for r in rows)
        out.append(summary)
    write_csv('strong_summary.csv',out)
    raw=read_csv('formal_raw.csv')
    qualities=read_csv('formal_paired.csv')
    groups.clear()
    for row in raw:
        groups[row['case'],row['arm']].append(row)
    out=[]
    for (case,arm),rows in groups.items():
        qs=[q for q in qualities if (q['case'],q['arm'])==(case,arm)]
        values=[int(r['peak_rss_kib']) for r in rows]
        out.append(dict(case=case,arm=arm,samples=len(rows),peak_rss_kib_max=max(values),
                        peak_rss_kib_mean=mean(values),max_cpd_delta_pct=max(float(q['cpd_delta_pct']) for q in qs),
                        max_wl_delta_pct=max(float(q['wl_delta_pct']) for q in qs),
                        same_map_as_stock=all(r['map_sha256']==next(x['map_sha256'] for x in raw
                            if x['case']==case and x['arm']=='stock' and x['repeat']==r['repeat']) for r in rows),
                        all_readbacks=all(r['route_readback']=='True' for r in rows)))
    write_csv('resources_and_quality.csv',out)

if __name__=='__main__':
    summarize()
