"""Check whether a frontier based on mean sampled memory survives a different memory metric."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import mean,median
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from evidence import HERE,table,write_table


def compute(result):
    raw=table(result/'full_sta_and_measurements.csv')
    rows=[]
    for case in ('bnn','gemm'):
        points=[]
        for arm in ('B0','B1','B2'):
            for size in (4,8,16,40):
                group=[r for r in raw if (r['case'],r['arm'],int(r['size']))==(case,arm,size)]
                assert len(group)==5
                mib=[float(r['board_peak_delta_mib']) for r in group]
                req={int(r['peak_slice_requested_bytes']) for r in group}
                assert len(req)==1
                points.append(dict(case=case,arm=arm,size=size,
                                   time_s=mean(float(r['construction_s']) for r in group),
                                   sample_mean=mean(mib),sample_median=median(mib),
                                   sample_min=min(mib),sample_max=max(mib),requested_mib=req.pop()/2**20))
        for x in points:
            for key in ('sample_mean','sample_median','sample_max','requested_mib'):
                dominated=any(y['time_s']<=x['time_s'] and y[key]<=x[key]
                              and (y['time_s']<x['time_s'] or y[key]<x[key]) for y in points)
                x['pareto_'+key]=not dominated
        rows.extend(points)
    write_table(result/'pareto_sensitivity.csv',rows)
    return rows

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('attempt')
    compute(HERE/'results'/p.parse_args().attempt)
