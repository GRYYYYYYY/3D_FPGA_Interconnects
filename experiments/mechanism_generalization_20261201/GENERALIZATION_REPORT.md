# 可用的架构证据

当前清点五份原生 RR 图。GEMM、BNN、LSTM 是三种不同电路，D3 和 D12 是同一卷积电路的两个垂直连线密度。两者的 CPU 完整代价数组一致，节点和边不同。不能将两个密度当作两个新电路家族。audit_graphs.py 从冻结的 rr_nodes 区段读取节点类型、IPIN 比例、跨层范围，与 samples.json 的节点总数和源列表交叉核对。目标数逐源去重后求和，保留跨源身份。各图对应的转换、搜索、完整时间在冻结 phase_breakdown.csv；部分分项没有测量。

旧三层失败位于 verify_rr_node_indices。该函数按 (layer,x,y,type) 查询空间索引，每个枚举出的节点必须覆盖该 layer，即 node_layer_low ≤ layer ≤ node_layer_high。CHANZ 在 x 和 y 上各固定一个坐标，层方向是区间。失败记录的节点 615444 位于 (0,0,1) 到 (0,0,2)，检查报告其索引层越界。原日志未打印实际查询层。对 IPIN，vpr_live.cpp 使用原始低端坐标作象限检查，get_xy_deltas 确定带方向/边界修正的偏移，目标层取 node_layer_low。逐样本 cell 为 (目标层 × 宽度 + |dx|) × 高度 + |dy|。最终原生表另外保留源层、目标层、通道和 segment 维度。几何映射的一致性无法使非法的输入图通过资格。旧三层失败与 GPU 性能无关。源码位置为冻结源码的 vpr/src/route/rr_graph_generation/rr_node_indices.cpp 和 native_outer/vpr_live.cpp，失败详情在旧 evidence/three_layer_failure.txt。

此处是 P0 资产审计。须先完成 P1 的三臂同 worker 比较，才能按结果选择 P2 的新增输入。目前尚无新增 planar topology 或合法三层性能观测。

新清点结果在 [native_graphs.csv](audit/native_graphs.csv)。D3→D12 的 CHANX 与 CHANY 均保持各 154,820，IPIN 保持 247,452，跨层 CHANZ 从 8,427 增至 33,708。因此该受控变化增加了边数，并使 IPIN/node 比例从 27.48% 下降到 26.73%，不能独立估计“更多 IPIN”的效应。原三电路的 IPIN/node 范围为 27.73%–29.58%。五个输入均有 40 个真实样本；新增的独立平面拓扑证据仍是开放问题。

## P2 独立 diffeq 电路的两份原生架构

选型在提交 efd89206b 后固定。两图的节点数相差不足 3%，IPIN 比例、平面线长、跨层资源及原生样本数差异大。diffeq 仅计一个新增电路。Hecate 的平面段为 L4/L16；VTR simple_arch 采用 L1。Stock 从完整架构、网表和放置生成或读入 RR 图，两图均成功路由并独立回读。Xeon Gold 6530 上每臂五个新进程关闭捕获与在线映射校验，每对使用同一输入和固定亲和性。下表为 Lookahead Construction Time，增益逐块计算。

| diffeq 架构 | RR nodes | IPIN/node | 完整样本 | 逐源目标数之和 | CPU Compact 秒 | CPU Geometric 秒 | 配对增益均值 ± SD | Geometric 更快 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Hecate L4/L16 | 264994 | 28.80% | 40 | 28844 | 0.4215 | 0.4060 | 1.041 ± 0.080 | 4/5 |
| L1 | 257730 | 2.08% | 18 | 7326 | 0.1376 | 0.1322 | 1.041 ± 0.054 | 4/5 |

Hecate 的映射准备由 21.84 降至 1.36 ms，计数由 6.40 升至 12.49 ms。L1 的映射准备由 1.08 降至 0.48 ms，计数由 0.20 升至 0.53 ms。L1 上准备和计数的净变化约 0.27 ms，远小于完整构建均值的 5.41 ms 差值。小图 CPU 的完整时间包含搜索、图转换、最终化和进程噪声。两种拓扑支持映射准备节省；样本数、IPIN 密度和连接规则同时变化，不能将两图之差归因于单一因素。当前两表中 GPU 和 CPU 的数据分别来自 P1 和 P2，新增架构的 GPU 数据尚未取得。

原始命令、版本和输入散列、Stock/readback、固定规则样本摘要与逐臂资格在 [原始记录](results/p2-cpu/raw.zip)。五次独立冷进程与 CPD、线长见 [逐进程记录](results/p2-cpu/cold.csv)，完整 RR 边、节点类型、IPIN 层计数和目标数见 [架构清单](results/p2-cpu/graphs.csv)。
