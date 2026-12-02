from study import *
from statistics import median
rows=table(P/'cold_processes.csv');pairs=table(P/'paired_blocks.csv');con=table(P/'marginal_contrasts.csv')
def pick(data,**keys):return [r for r in data if all(r[k]==str(v) for k,v in keys.items())]
def values(data,key):return [float(r[key]) for r in data]
def med(data,key):return median(values(data,key))
labels={'cpu01':'独立 CPU','worker01':'H100 worker'}
lines=['# Source × IPIN 原生配对结果','',
'每格五个独立冷进程块，每个块的两种方法使用同一架构、完整原生样本和相同计时边界。比值为同块 Compact / Geometric；胜场表示 Geometric 的 Lookahead Construction Time 更短。所有块均保留。准备时间列分别为各臂五次中位数，差值列单独取五个块内差值中位数。','',
'| 主机 / 后端 | 格点 | Compact 准备 ms | Geometric 准备 ms | 配对准备节省 ms | 构建比中位数 [最小, 最大] | 胜场 | End-to-End Process Time 中位配对比 | post-wire 中位 ms（Compact / Geometric） |',
'|---|---|---:|---:|---:|---:|---:|---:|---:|']
cohorts=sorted({(r['cohort'],r['backend']) for r in rows})
for cohort,b in cohorts:
    for c in CASES:
        common=dict(cohort=cohort,backend=b,case=c);p=pick(pairs,**common);v=values(p,'construction_ratio')
        x=pick(rows,arm='compact',**common);y=pick(rows,arm='geometry',**common)
        lines.append(f"| {labels[cohort]} / {b} | {c} | {1000*med(x,'mapping_s'):.3f} | {1000*med(y,'mapping_s'):.3f} | {1000*med(p,'mapping_s_saved'):.3f} | {median(v):.3f} [{min(v):.3f}, {max(v):.3f}] | {sum(k>1 for k in v)}/5 | {med(p,'process_ratio'):.3f} | {1000*med(x,'post_wire_s'):.2f} / {1000*med(y,'post_wire_s'):.2f} |")
lines+=['','## 边际成本与交互','',
'下表响应为 Compact 减 Geometric 的准备时间（或完整构建时间）。按块计算 C−A、D−B 的每源差及 B−A、D−C 的每千 IPIN 差，再取中位数。交互为同块 (D−B)−(C−A)。每源步长 8，两档 IPIN 相差 9,734。','',
'| 主机 / 后端 | 响应 | 低/高 IPIN 每增一源 ms | 低/高源数每增千 IPIN ms | 交互 ms | 归一化交互 ns/对 |','|---|---|---:|---:|---:|---:|']
for cohort,b in cohorts:
    for key,name in [('mapping_s_saved','准备'),('construction_s_saved','完整构建')]:
        p=pick(con,cohort=cohort,backend=b,response=key)
        lines.append(f"| {labels[cohort]} / {b} | {name} | {med(p,'source_low_p_ms_per_source'):.3f} / {med(p,'source_high_p_ms_per_source'):.3f} | {med(p,'ipin_low_s_ms_per_1000'):.3f} / {med(p,'ipin_high_s_ms_per_1000'):.3f} | {med(p,'difference_of_differences_ms'):.3f} | {med(p,'interaction_ns_per_pair'):.2f} |")
lines+=['','这些斜率描述本架构族内固定另一计数时的有限差分。四格的截距、S、P、S×P 模型已饱和；进程重复可以揭示计时波动，不能提供独立的第五个拓扑或消除架构变化造成的混杂。Compact 构建逐源 IPIN 表；Geometric 生成共享 pin 索引/几何与逐源描述。两臂的主机准备都与 CSR 转换、后端计数和 resident search 分开记录。','']
if ('worker01','gpu') in cohorts:
    lines+=['## 同一 worker 上的后端交互','',
            '每个输入的比值之比为同块 GPU 构建配对比除以 CPU 构建配对比，准备交互为两后端绝对准备节省之差。两者在同一 H100 worker、相同绑定 CPU 核上交错运行。GPU 后端的 mapping preparation 仍由主机完成。','',
            '| 格点 | 构建比之比中位数 [范围] | 准备节省差中位 ms（GPU−CPU） |','|---|---:|---:|']
    interaction=[]
    for c in CASES:
        ratios=[];diff=[]
        for rep in range(5):
            common=dict(cohort='worker01',case=c,rep=rep)
            cpu,=pick(pairs,backend='cpu',**common);gpu,=pick(pairs,backend='gpu',**common)
            ratio=float(gpu['construction_ratio'])/float(cpu['construction_ratio'])
            delta=(float(gpu['mapping_s_saved'])-float(cpu['mapping_s_saved']))*1000
            ratios.append(ratio);diff.append(delta);interaction.append(dict(case=c,rep=rep,ratio_of_ratios=ratio,delta_mapping_saved_ms=delta))
        lines.append(f"| {c} | {median(ratios):.3f} [{min(ratios):.3f}, {max(ratios):.3f}] | {median(diff):.3f} |")
    write_table(P/'backend_interaction.csv',interaction)
lines+=['','完整构建使用 VPR 的原生 V3 计时，包括 CPU 或 GPU 冷后端和原生收尾。End-to-End Process Time 为真实进程墙钟，独立 FULL/STA 回读在该边界外。运行前逐文件预读，冷进程不等于清空操作系统页缓存。post-wire 包含原生 wire-map 之后的工作；源数轴的段类型变化同时改变了原生表维度。设备分配计时含冷启动，P5 已分离过的初始化成本在本轮同样保留。','',
'[全部冷进程](cold_processes.csv) · [配对差值](paired_blocks.csv) · [逐块边际成本](marginal_contrasts.csv) · [物理控制](P6_FACTORIAL_MATRIX.md)']
if ('worker01','gpu') in cohorts:
    savings=sum(float(p['mapping_s_saved'])>0 for p in pairs)
    lines[2:2]=[f'**映射准备在 {savings}/{len(pairs)} 个配对块中更快，完整构建没有稳定的增量优势。** 同一 worker 的 CPU 和 GPU 主机准备节省从 A 的约 0.9 ms 增至 D 的约 2.4 ms，GPU 完整构建仅 10/20 胜。D 与 A 的乘积和物理路由结构同时不同。','']
    lines+=['同一 worker 的 GPU 主机在低/高 IPIN 档每新增一源，映射准备增量节省中位数分别为 0.061/0.141 ms；低/高源数档每增加千个 IPIN，增量节省分别为 0.041/0.101 ms。15 个按块的准备时间交互对比（三个 cohort/后端组合各五个）都为正。较大的源和引脚组合与额外节省相关；这些对比同时包含配置变化对候选几何和内存访问的影响。','',
            '原生 post-wire 在同一 worker 上随引脚档明显变化：CPU Compact 从 A 的 21.11 ms 到 B 的 29.88 ms，C 到 D 从 19.15 ms 到 26.74 ms。两映射的下游处理共用实现；该阶段的规模和冷后端波动都能淹没亚毫秒至数毫秒的映射准备差。四格的后端构建比之比实测范围均跨过 1；这里没有稳定的后端放大效应。']
(P/'P6_FACTORIAL_RESULTS.md').write_text('\n'.join(lines)+'\n')
