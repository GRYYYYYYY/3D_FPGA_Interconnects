"""Publish P2 summaries only when the original arrays, independent reads and paired times exist."""
import argparse
from pathlib import Path
from statistics import mean,stdev
import shutil
import sys

BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent))
from evidence import HERE,table,write_table,read
from archive_queue import archive

def report(attempt):
    root=HERE/'runs/cross-arch-resource'/attempt
    assert read(root/'complete.json')['verified_processes']==20
    archive(root)
    results=HERE/'results'/attempt
    results.mkdir(exist_ok=True)
    for name in ('cold.csv','paired.csv','summary.csv','environment.json','complete.json'):
        shutil.copyfile(root/name,results/name)
    cpu=table(HERE/'results/p2-cpu/cold.csv')
    gpu=table(root/'cold.csv')
    paired=table(root/'summary.csv')
    lines=['# diffeq 跨架构与后端配对结果','',
           'Hecate L4/L16 保留 40 个原生样本，VTR L1 保留 18 个。每图两臂五个独立冷进程。GPU 同一 worker、同一 FP32 frontier 库。独立 FULL/STA 和输出检查均在原生计时边界外。','',
           '| 架构 | 后端 | Compact 构建 s | Geometric 构建 s | 配对构建比 ± SD | Geometric 更快 | 映射准备节省 ms | 计数额外开销 ms | 搜索节省 ms |',
           '|---|---|---:|---:|---:|---:|---:|---:|---:|']
    stats=[]
    for case in ('hecate','l1'):
        for device,rows,arms in [('CPU',cpu,('compact','geometry')),('GPU',gpu,('M1','M2'))]:
            sets=[sorted((r for r in rows if r['case']==case and r['arm']==arm),key=lambda r:int(r['rep'])) for arm in arms]
            c,g=sets
            assert len(c)==len(g)==5 and [r['rep'] for r in c]==[r['rep'] for r in g]
            def avg(rs,key):return mean(float(r[key]) for r in rs)
            ratio=[float(a['construction_s'])/float(b['construction_s']) for a,b in zip(c,g)]
            mapping=lambda rs: avg(rs,'mapping_s') if device=='CPU' else avg(rs,'index_s')+avg(rs,'source_map_s')
            saved=(mapping(c)-mapping(g))*1000
            counting=(avg(g,'count_s')-avg(c,'count_s'))*1000
            search=(avg(c,'search_s')-avg(g,'search_s'))*1000
            stats.append(dict(case=case,backend=device,compact_s=avg(c,'construction_s'),geometry_s=avg(g,'construction_s'),
                              ratio=mean(ratio),sd=stdev(ratio),wins=sum(v>1 for v in ratio),mapping_saved_ms=saved,
                              counting_extra_ms=counting,search_saved_ms=search))
            lines.append(f"| {case} | {device} | {avg(c,'construction_s'):.4f} | {avg(g,'construction_s'):.4f} | {mean(ratio):.3f} ± {stdev(ratio):.3f} | {sum(v>1 for v in ratio)}/5 | {saved:+.2f} | {counting:+.2f} | {search:+.2f} |")
    lines+=['','| 架构 | GPU 配对进程比 | H2D 节省 ms | 完整构建节省 ms |','|---|---:|---:|---:|']
    for x in paired:
        lines.append(f"| {x['case']} | {float(x['process_ratio']):.4f} | {1000*float(x['h2d_saved_s']):+.2f} | {1000*float(x['construction_saved_s']):+.2f} |")
    lines+=['','两图还在平面连线、跨层连接、IPIN 密度、原生样本数以及目标格数上不同。二者的差异不能唯一归因于 IPIN 密度。GPU 观察版沿用 P1 构建时钟，改用可在进程退出后读取的主机缓冲；CPU 对比取先前独立配对队列。逐项阶段在 cold.csv，有序缺失掩码、数组、map 和路线检查在对应 raw.zip。','']
    write_table(results/'backend_comparison.csv',stats)
    (results/'P2_RESULTS.md').write_text('\n'.join(lines))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('attempt')
    report(parser.parse_args().attempt)
