from study import *
from collections import Counter
from statistics import median
rows=table(P/'cold_processes.csv');screen=table(P/'external_cpu_processes.csv');stock={r['case']:r for r in table(P/'stock_map_comparison.csv')}
out=['# 原生与固定规则资格','',
'六个配置均由原生 pack/place 生成 RRG，分别运行 Stock、独立 dense fixed-rule CPU 参考、带逐源/逐节点 mapping 审计的 Compact 和 Geometric。24 条资格路线均由独立基线可执行文件回读。建图与加载路径保留 verify_rr_node_indices 和 do_check_rr_graph；24×24 单层图无 CHANZ。每个候选另有至少五对独立冷进程，正式时间中关闭穷举诊断；在进程返回后逐字节检查完整二元组、逐格检查 missing mask，然后独立 FULL 和 STA。','',
'| 配置 | 原生源数 | 输出数/构建 | missing | 每图 Stock CPD ns | Stock 线长 | 最终 map 不同条目 / 总条目 | CPU 正式进程 | GPU 正式进程 |',
'|---|---:|---:|---:|---:|---:|---|---:|---:|']
for c in [*CASES,'K','H']:
    root=P/'runs/qualification'/c;meta=read(root/'samples.json');ref=read(root/'stock/receipt.json')
    qr=[r for r in rows if r['case']==c];sr=[r for r in screen if r['case']==c]
    o=stock[c]
    out.append(f"| {c} | {meta['samples']} | {meta['samples']*meta['cells']} | {(qr or sr)[0]['missing']} | {ref['cpd']} | {ref['wirelength']} | {o['different_pairs']} / {o['entries']} | {sum(r['backend']=='cpu' for r in qr)+len(sr)} | {sum(r['backend']=='gpu' for r in qr)} |")
out+=['','**等价范围。** 所有正式进程都复现相应 fixed-rule 参考的样本和最终 map。另对照 Stock：逐条解码原生 Cap’n Proto 六维矩阵，A、B 和外部 K 全部 bit 相同。C 有 19 条、D 有 30 条、外部 H 有 42 条的 congestion 字段不同；对应 delay 全部相同，均为有限值。C、D 差异最大分别为 2 和 4 ULP。此处未定位最早分歧波次；不能仅凭等 delay 即断言差异原因。Stock 中间样本未捕获。','',
f"主矩阵 {len(rows)} 条正式路线均通过 fixed-rule 全数组、missing、map、独立 FULL、STA、末次 overuse=0。与 Stock 路线文件 bit 相同的为 {sum(r['stock_route_equal']=='True' for r in rows)}/{len(rows)}。另两种候选共 {len(screen)} 条 CPU 正式运行均有自身独立参考与回读。每次 invocations 记录实际二进制、库、输入路径和 CPU affinity；主机身份及输入哈希在各 cohort 的 runtime.json。",'',
'[逐位置 Stock 差异](stock_map_differences.csv) · [独立解码检查](compare_maps.py) · [主表](cold_processes.csv) · [外部家族 CPU 记录](external_cpu_processes.csv) · [原始日志、输入与路线](raw/)']
(P/'P6_CPU_QUALIFICATION.md').write_text('\n'.join(out)+'\n')
