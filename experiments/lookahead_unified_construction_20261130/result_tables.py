"""Summarize paired measurements without pooling inputs, GPUs or repeats."""
import csv
from collections import defaultdict
from statistics import mean, stdev
from run_native import here
from summarize_matrix import write_csv

def read_csv(name):
    with (here/name).open() as source:
        return list(csv.DictReader(source))

def summarize():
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
