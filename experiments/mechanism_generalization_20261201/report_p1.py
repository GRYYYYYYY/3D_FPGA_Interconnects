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
    graphs = {row['case']: row for row in table(HERE/'audit/native_graphs.csv')}
    resources = []
    lines.extend(['', '## 完整路由进程与源表规模', '',
                  'End-to-End Process Time 包含图读取、构建、路由和分析。每项比值先在同一重复块内计算，独立回读在测量之外。', '',
                  '| 输入 | RR nodes | IPIN 数 | 逐源不同目标格数之和 | B1 进程秒 | B2 进程秒 | 配对进程 B1/B2 均值 ± SD |',
                  '|---|---:|---:|---:|---:|---:|---:|'])
    for case in CASES:
        graph = graphs[case]
        compact = {r['rep']: float(r['process_s']) for r in groups[case, 'B1']}
        geometric = {r['rep']: float(r['process_s']) for r in groups[case, 'B2']}
        proc_ratios = [compact[i] / geometric[i] for i in sorted(compact)]
        lines.append(f"| {case} | {graph['nodes']} | {graph['ipins']} | {graph['distinct_cells_sum']} | {mean(compact.values()):.3f} | {mean(geometric.values()):.3f} | {mean(proc_ratios):.4f} ± {stdev(proc_ratios):.4f} |")
        for row in summary:
            if row['case'] != case:
                continue
            mapping = row['index_s'] + row['source_map_s']
            preparation = sum(row[k] for k in ('host_result_alloc_init_s', 'device_alloc_s', 'h2d_s', 'other_prepare_s'))
            finalize = sum(row[k] for k in ('read_decode_s', 'release_s', 'merge_s', 'group_write_fill_s', 'post_wire_s'))
            accounted = sum((row['graph_s'], mapping, row['count_s'], preparation, row['search_s'], finalize, row['other_native_s']))
            if abs(accounted - row['construction_s']) > 1e-6:
                raise ValueError(('stage account differs from measured construction', case, row['arm']))
            resources.append(dict(**graph, arm=row['arm'], graph_s=row['graph_s'], mapping_s=mapping,
                                  counting_s=row['count_s'], preparation_s=preparation, search_s=row['search_s'],
                                  output_release_finalize_s=finalize, other_native_s=row['other_native_s'],
                                  construction_s=row['construction_s'], process_s=row['process_s'],
                                  requested_device_bytes=row['requested_device_bytes'],
                                  peak_device_delta_mib=row['peak_gpu_mib'] - row['initial_gpu_mib'],
                                  peak_host_rss_kib=row['peak_host_rss_kib'], h2d_bytes=row['h2d_bytes']))
    write_table(result/'graph_phase_resources.csv',resources)
    lines.extend(['', 'graph_phase_resources.csv 把每份真实图的结构与同一臂的构建阶段、设备分配请求、采样占用、传输字节和 RSS 逐行对应。各阶段按墙钟相加闭合，准备列包含分配和传输，余项保留未单独计时的原生操作。每次均为 40 个源，当前对照不能识别独立的源数量效应。', ''])
    paired_phases = []
    rows_by_key = {(r['case'],r['rep'],r['arm']): r for r in phases}
    metrics = ('construction_s','index_s','source_map_s','count_s','h2d_s','search_s','process_s')
    for block in paired:
        case, rep = block['case'], block['rep']
        b1, b2 = (rows_by_key[case,rep,arm] for arm in ('B1','B2'))
        delta = {key: float(b1[key])-float(b2[key]) for key in metrics}
        delta['mapping_s'] = delta['index_s'] + delta['source_map_s']
        delta['remaining_construction_s'] = delta['construction_s'] - sum(
            delta[key] for key in ('mapping_s','count_s','h2d_s','search_s'))
        paired_phases.append(dict(case=case, rep=rep, **delta))
    write_table(result/'compact_minus_geometry.csv',paired_phases)
    lines.extend(['', '## 阶段差值在独立重复间的变化', '',
                  '下列范围为同一输入五对 Compact 减 Geometric 的最小、最大毫秒数。完整差值和其余阶段的合计在 compact_minus_geometry.csv。Resident search 包含整个驻留搜索，现有时钟无法分离单次几何求值。', '',
                  '| 输入 | 映射 | 目标计数 | H2D | Resident search | 其他构建阶段合计 |',
                  '|---|---:|---:|---:|---:|---:|'])
    for case in CASES:
        records = [r for r in paired_phases if r['case']==case]
        ranges = []
        for key in ('mapping_s','count_s','h2d_s','search_s','remaining_construction_s'):
            times = [1000*r[key] for r in records]
            ranges.append(f'{min(times):+.1f} 至 {max(times):+.1f}')
        lines.append('| '+case+' | '+' | '.join(ranges)+' |')
    lines.append('')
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
