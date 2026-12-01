"""Validate all P3 measurements, independent QoR and report within-case time/memory tradeoffs."""
import argparse
from collections import defaultdict
from pathlib import Path
from statistics import mean, stdev
import sys

BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent))
from evidence import HERE, read, table, write_table, OLD

def analyze(root, results):
    raw=table(root/'measured.csv')
    assert read(root/'complete.json')['records']==len(raw)==120
    groups=defaultdict(dict)
    data=[]
    workload=read(OLD/'samples.json')
    for row in raw:
        c,s,a,r=row['case'],int(row['size']),row['arm'],int(row['rep'])
        path=root/c/str(r)/str(s)/a
        assert read(path/'measured.json')['sample_sha256']==row['sample_sha256']==workload[c]['output_sha256']
        record=read(path/'receipt.json')
        check=read(path/'readback/receipt.json')
        assert record['full'] and check['full'] and check['exit']==0
        assert record['routed.route']==check['route'] and (record['cpd'],record['wirelength'])==(check['cpd'],check['wirelength'])
        assert r not in groups[c,s,a]
        groups[c,s,a][r]=row
        data.append(dict(**row,cpd_ns=check['cpd'],wirelength=check['wirelength'],route_sha256=check['route']))
    summary=[]
    paired=[]
    for case in ('bnn','gemm'):
        for size in (4,8,16,40):
            for arm in ('B0','B1','B2'):
                reps=groups[case,size,arm]
                assert set(reps)==set(range(5))
                metrics={k:mean(float(x[k]) for x in reps.values()) for k in raw[0]
                         if k not in ('case','arm','rep','size','sample_sha256')}
                summary.append(dict(case=case,size=size,arm=arm,**metrics))
            for r in range(5):
                b,g=[groups[case,size,a][r] for a in ('B1','B2')]
                paired.append(dict(case=case,size=size,rep=r,construction_ratio=float(b['construction_s'])/float(g['construction_s']),
                                   process_ratio=float(b['process_s'])/float(g['process_s']),
                                   sampled_mib_saved=float(b['board_peak_delta_mib'])-float(g['board_peak_delta_mib'])))
    for point in summary:
        competitors=(x for x in summary if x['case']==point['case'] and x is not point)
        def dominates(x):
            time=x['construction_s']-point['construction_s']
            memory=x['board_peak_delta_mib']-point['board_peak_delta_mib']
            return time<=0 and memory<=0 and (time<0 or memory<0)
        point['pareto']=not any(dominates(x) for x in competitors)
    results.mkdir(parents=True,exist_ok=True)
    write_table(results/'full_sta_and_measurements.csv',data)
    write_table(results/'batch_means.csv',summary)
    write_table(results/'batch_pairs.csv',paired)
    lines=['## BNN/GEMM 的正式批处理矩阵','',
           '同一 H100，每项包含全部 40 个原生样本。表中为五个独立进程均值。显存为 100 ms 板级采样峰值减首样；Pareto 点按同一电路所有 12 个配置的平均构建时间与平均采样显存判定。','',
           '| 电路 | batch | 映射 | 构建 s | 进程 s | 采样显存 GiB | H2D GB | 后续批次准备 s | Pareto |',
           '|---|---:|---|---:|---:|---:|---:|---:|---|']
    names={'B0':'Dense','B1':'Compact','B2':'Geometric'}
    for x in summary:
        lines.append(f"| {x['case']} | {x['size']} | {names[x['arm']]} | {x['construction_s']:.3f} | {x['process_s']:.2f} | {x['board_peak_delta_mib']/1024:.3f} | {x['h2d_bytes']/1e9:.3f} | {x['subsequent_prepare_s']:.3f} | {'是' if x['pareto'] else ''} |")
    lines+=['','| 电路 | batch | Compact/Geometric 构建比 ± SD | Geometric 更快 | 进程比 | 采样显存差 MiB（Compact − Geometric） |','|---|---:|---:|---:|---:|---:|']
    for c in ('bnn','gemm'):
        for size in (4,8,16,40):
            reps=[x for x in paired if (x['case'],x['size'])==(c,size)]
            v=[x['construction_ratio'] for x in reps]
            lines.append(f"| {c} | {size} | {mean(v):.3f} ± {stdev(v):.3f} | {sum(t>1 for t in v)}/5 | {mean(x['process_ratio'] for x in reps):.4f} | {mean(x['sampled_mib_saved'] for x in reps):+.1f} |")
    lines+=['','全部 120 条正式输出均与固定规则 CPU 的有序数组和最终 map 相符，且有独立 Stock FULL/STA。峰值申请、累计申请、全进程 RSS、读回与归并、配对原始时间在同目录 CSV。后续批次准备时间同时包括图与样本的准备。','']
    (results/'P3_RESULTS.md').write_text('\n'.join(lines))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('attempt')
    args=p.parse_args()
    analyze(HERE/'runs/cross-arch-resource'/args.attempt,HERE/'results'/args.attempt)
