# 可用的架构证据

当前清点五份原生 RR 图。GEMM、BNN、LSTM 是三种不同电路，D3 和 D12 是同一卷积电路的两个垂直连线密度。两者的 CPU 完整代价数组一致，节点和边不同。不能将两个密度当作两个新电路家族。audit_graphs.py 从冻结的 rr_nodes 区段读取节点类型、IPIN 比例、跨层范围，与 samples.json 的节点总数和源列表交叉核对。目标数逐源去重后求和，保留跨源身份。各图对应的转换、搜索、完整时间在冻结 phase_breakdown.csv；部分分项没有测量。

旧三层失败位于 verify_rr_node_indices。该函数按 (layer,x,y,type) 查询空间索引，每个枚举出的节点必须覆盖该 layer，即 node_layer_low ≤ layer ≤ node_layer_high。CHANZ 在 x 和 y 上各固定一个坐标，层方向是区间。失败记录的节点 615444 位于 (0,0,1) 到 (0,0,2)，检查报告其索引层越界。原日志未打印实际查询层。对 IPIN，vpr_live.cpp 使用原始低端坐标作象限检查，get_xy_deltas 确定带方向/边界修正的偏移，目标层取 node_layer_low。逐样本 cell 为 (目标层 × 宽度 + |dx|) × 高度 + |dy|。最终原生表另外保留源层、目标层、通道和 segment 维度。几何映射的一致性无法使非法的输入图通过资格。旧三层失败与 GPU 性能无关。源码位置为冻结源码的 vpr/src/route/rr_graph_generation/rr_node_indices.cpp 和 native_outer/vpr_live.cpp，失败详情在旧 evidence/three_layer_failure.txt。

此处是 P0 资产审计。须先完成 P1 的三臂同 worker 比较，才能按结果选择 P2 的新增输入。目前尚无新增 planar topology 或合法三层性能观测。

新清点结果在 [native_graphs.csv](audit/native_graphs.csv)。D3→D12 的 CHANX 与 CHANY 均保持各 154,820，IPIN 保持 247,452，跨层 CHANZ 从 8,427 增至 33,708。因此该受控变化增加了边数，并使 IPIN/node 比例从 27.48% 下降到 26.73%，不能独立估计“更多 IPIN”的效应。原三电路的 IPIN/node 范围为 27.73%–29.58%。五个输入均有 40 个真实样本；新增的独立平面拓扑证据仍是开放问题。
