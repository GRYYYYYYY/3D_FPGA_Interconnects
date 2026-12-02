# Congestion 位差的定位

P6 C、D 的最早可直接比较的分歧位于**逐源搜索输出的 IPIN 标签**。此时源顺序已经对齐，cell 归约、跨源合并和补全还未执行。P8 在两个 CPU 诊断中记录 Stock 的原生回调，以及 fixed-rule 在桶关闭时的候选。两份诊断 Stock map 和路线都复现 P6 的字节摘要，独立读回复核了 CPD、线长和 FULL。fixed-rule 重放逐字节复现两份完整参考样本数组。诊断没有进入任何性能表。[原始事件、回读和绑定](cpu_diagnostic.zip) · [Stock 插桩](trace_stock.py) · [固定规则重放](trace_fixed.cpp)

| 可比较边界 | C | D |
|---|---:|---:|
| 完整原生源，按 source、segment、channel 的实际顺序一致 | 16/16 | 16/16 |
| Stock 合格 IPIN 回调 / fixed-rule 关闭事件 | 154,420 / 137,928 | 237,400 / 210,247 |
| 两侧均有记录、同源同 IPIN 的不同标签 | 2,939 | 4,837 |
| 其中 delay 位相同、congestion 位不同 | 2,939 | 4,837 |
| 逐源 cell 二元组不同，全部 delay 位相同 | 18 | 26 |
| 最终不同项 / 完整 map | 19 / 2,304 | 30 / 2,304 |
| 其中有直接采样值 / 经原生补全传播 | 5 / 14 | 6 / 24 |

对共有 IPIN，两边的目标 cell 编号一致；两边相应源的有效 cell 集合相同。固定规则可在全部目标 cell 获得结果后结束，事件数本身没有一一对应关系。按各自归约规则和共同的原生组顺序重放，再以原生 x/y 扫描、邻域 FP32 加法、平均与回退补全，两个配置、两种算法的全部 2,304 项各自与序列化 map 位相同。[逐项来源](p6_cell_lineage.csv) · [复算](compare_trace.py) · [汇总](trace_summary.json)

**FP32 与前驱见证。** 从 C 的源 54738 到 IPIN 30414、D 的源 78288 到 IPIN 44186，各取一个同节点异值例。对冻结 CSR 的 Stock 堆重放分别复现该源 17,620 和 27,040 条原生回调的完整顺序与位值。两条 fixed-rule 前驱链来自带版本的 proposal 见证。沿各路径逐边以 RN32 累加子节点 T_linear 和 base_cost，所有中间字段均通过位检查。两个例子各有六个 congestion 加数，两种路径有相同加数多重集，第 3、4 项的累加顺序互换，最终 congestion 位型分别为 819762766 和 819762764（十进制无符号位型）；两端 delay 完全相同。这给出了两例可重放的舍入顺序效应。Stock 前驱为通过完整回调序列核验的堆重放见证，历史二进制没有导出堆内每一项的父指针。[前驱、逐步位型和加数](path_witnesses.json) · [重放代码](path_probe.cpp)

**Whole-pair 与聚合。** Stock 优先级由 delay 决定；相同 delay 的候选可以入堆，已展开的节点跳过，原生 SMALLEST 在更小 delay 时替换整对，平局时保留先到者。固定规则对同一波的 proposal 按 (delay, congestion) 字典序选取整对，然后提交；其逐源 IPIN→cell 归约也在相同 delay 时取较小 congestion。两边均没有独立拼接来自不同候选的两个最小字段。跨源按原生序仅以严格较小 delay 替换组内整对。

保持 Stock IPIN 事件、顺序和其余步骤，仅把逐源 cell 归约替换成整对字典序，C 的 18 个逐源差异中 17 个、D 的 26 个中 23 个恢复为对应固定规则值。经过原生跨源合并和补全，两张反事实最终 map 均与固定规则完全一致。该结果证明这个局部替换足以在这两张图上再现最终差异；搜索路径本身仍有已观测差异。没有把两条前驱见证当作全部节点首次松弛的逐波证明。外部 H 的 42 个有限 congestion 位差保留 P6 的最终 map 级定位，本轮诊断只覆盖 C/D。[P6 原始六配置解码](../p6_native_factorial_20261202/stock_map_comparison.csv)

论文应分别列出 fixed-rule CPU/GPU 全数组等价、Stock map 等价、最终 route 与独立 STA。C/D 的最终路线与 Stock 字节相同支持该输入上的下游一致性；只有通过逐项 Stock 比对的输入才能标注 Stock map 等价。
