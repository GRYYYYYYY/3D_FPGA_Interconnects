"""Render measured P1 tables after all five matched cohorts have passed analysis."""
import argparse
from collections import defaultdict
from pathlib import Path
from statistics import mean, stdev
from evidence import CASES, HERE, OLD, read, table, write_table


def render(attempt):
    result=HERE/'results'/attempt
    out=HERE/'runs/p1'/attempt
    phases=table(result/'cold_phases.csv')
    paired=table(result/'paired.csv')
    groups=defaultdict(list)
    for row in phases:
        groups[row['case'],row['arm']].append(row)
    env=read(out/'environment.json')
    lines=['# P1 单 worker GPU 冷构建消融','',
           f"实测硬件为 {env['gpu'].split(',')[1].strip()}，worker 为 {env['host']}。原始输入、设备 UUID、亲和性、VPR 和库摘要见本目录所属 attempt 的原始归档。每个正式单元是一条独立进程，计时阶段在同一进程内闭合。", '',
           '| 输入 | B0 秒 | B1 秒 | B2 秒 | B3 秒 | B0/B1 | B1/B2 均值 ± SD | (B0−B2)/B0 | B2 优于 B1 的配对数 |',
           '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    summary=[]
    checks=[]
    def avg(case,arm,key):
        rows=groups[case,arm]
        assert len(rows)==5
        return mean(float(row[key]) for row in rows)
    for case in CASES:
        rows=[r for r in paired if r['case']==case]
        assert len(rows)==5 and {int(r['rep']) for r in rows}==set(range(5))
        ratios=[float(r['compact_over_geometry']) for r in rows]
        b3=groups.get((case,'B3'))
        dense_time=f"{avg(case,'B3','construction_s'):.3f}" if b3 else '—'
        ts=[avg(case,a,'construction_s') for a in ('B0','B1','B2')]
        both=mean(float(r['dense_over_compact']) for r in rows)
        reduction=100*mean(float(r['dense_to_geometry_reduction']) for r in rows)
        lines.append(f'| {case} | {ts[0]:.3f} | {ts[1]:.3f} | {ts[2]:.3f} | {dense_time} | {both:.3f} | {mean(ratios):.3f} ± {stdev(ratios):.3f} | {reduction:.2f}% | {sum(x>1 for x in ratios)}/5 |')
        for arm in ('B0','B1','B2'):
            r=read(out/case/'production/0'/arm/'receipt.json')
            rr=read(out/case/'production/0'/arm/'readback/receipt.json')
            assert r['ok'] and r['map_equal'] and rr['full'] and rr['exit']==0
            assert r['gpu']==env['gpu'].split(',')[0] and r['host']==env['host']
            t=int(next(x.split()[1] for x in r['metrics'] if x.startswith('V3_COMPUTE_NS ')))/1e9
            checks.append(dict(case=case,arm=arm,production_s=t,instrumented_mean_s=avg(case,arm,'construction_s'),
                               process_s=r['process_ns']/1e9,binary=r['binary'],backend=r['backend'],map=r['map']))
        for arm in ('B0','B1','B2','B3'):
            if not groups.get((case,arm)):continue
            metrics={k:avg(case,arm,k) for k in phases[0] if k not in ('case','arm','rep')}
            summary.append(dict(case=case,arm=arm,**metrics))
    lines.extend(['','B0/B1、B1/B2 和缩短比例均先按重复配对再平均。B3 仅在完整资格且五次均成功时进入表格。三臂生产二进制各一条独立交叉观测，见 production_checks.csv。','',
                  '## 几何映射的增量来自哪些阶段','',
                  '以下为 Compact 减 Geometric 的平均时间差（毫秒）。正值表示几何方案在该阶段用时更少。映射列包括共享 IPIN 编号和逐源准备；计数、H2D 与搜索单独列出。','',
                  '| 输入 | 完整构建 | 映射 | 精确计数 | H2D | Resident search |','|---|---:|---:|---:|---:|---:|'])
    def diff(case,key):
        return avg(case,'B1',key)-avg(case,'B2',key)
    for c in CASES:
        values=[diff(c,'construction_s'),diff(c,'index_s')+diff(c,'source_map_s'),diff(c,'count_s'),diff(c,'h2d_s'),diff(c,'search_s')]
        lines.append('| '+c+' | '+' | '.join(f'{v*1000:+.1f}' for v in values)+' |')
    lines.extend(['','## 资源与遍历','',
                  '下表为五次均值，采样显存为每次峰值减该次首样，采样周期 100 ms。RSS 是完整进程峰值。H2D 为实际成功调用的请求字节。','',
                  '| 输入 | B1→B2 显存 GiB | B1→B2 RSS GiB | B1→B2 H2D GB | B2/B3 构建时间比 |','|---|---:|---:|---:|---:|'])
    for c in CASES:
        gpu=[(avg(c,a,'peak_gpu_mib')-avg(c,a,'initial_gpu_mib'))/1024 for a in ('B1','B2')]
        rss=[avg(c,a,'peak_host_rss_kib')/2**20 for a in ('B1','B2')]
        h2d=[avg(c,a,'h2d_bytes')/1e9 for a in ('B1','B2')]
        if groups.get((c,'B3')):
            b2={r['rep']:float(r['construction_s']) for r in groups[c,'B2']}
            ratio=mean(b2[r['rep']]/float(r['construction_s']) for r in groups[c,'B3'])
            cmp=f'{ratio:.3f}'
        else:cmp='—'
        values=[' → '.join(f'{v:.3f}' for v in col) for col in (gpu,rss,h2d)]
        lines.append('| '+c+' | '+' | '.join(values+[cmp])+' |')
    lines.extend(['','五个配对是同一个输入的进程重复。B3/B2 的遍历比较仅适用于几何表示，不能从这一列推导完整的表示与遍历交互项。D3 和 D12 共享电路。主机构建 RSS 涵盖全路由进程，分配请求字节与设备占用采样的范围不同。',''])
    terminal=read(HERE/'audit'/f'{attempt}-terminal.json')
    timeline=terminal['timeline']
    runtime=float(terminal['running_time_ms'])/3600000
    elapsed=(int(timeline['finished'])-int(timeline['resource_prepared']))/3600000
    lines.append(f"作业 {terminal['job_id']} 已进入 {terminal['status']}。平台报告运行 {runtime:.3f} 小时，资源就绪至结束 {elapsed:.3f} 小时。申请清单另列 1 分钟结束保留；这些时长不是财务结算凭证。")
    assert len(checks)==15 and len(paired)==25
    write_table(result/'stage_means.csv',summary)
    write_table(result/'production_checks.csv',checks)
    (result/'P1_RESULTS.md').write_text('\n'.join(lines)+'\n')
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('attempt');render(parser.parse_args().attempt)
