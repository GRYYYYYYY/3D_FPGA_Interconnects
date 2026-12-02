# Source-indexed geometric mapping 的独立贡献

可以归给几何表示的改动，是用共享引脚几何与每源线段描述符替代逐源 IPIN→cell 表，同时支付更多精确计数或几何求值成本。最有辨识力的对照是同 kernel、同 FP32 规则、同样本、同并发和边界的 Compact→Geometric；Dense→Compact 的改善另列。

| P1 原生输入 | Dense/Compact | Compact/Geometric | Dense→Geometric 完整构建缩短 | 映射节省 ms | 额外计数 ms |
|---|---:|---:|---:|---:|---:|
| GEMM | 1.293× | 1.174× | 34.11% | 999.6 | 319.7 |
| BNN | 1.257× | 1.131× | 29.63% | 377.9 | 120.6 |
| LSTM | 1.271× | 1.125× | 30.02% | 362.5 | 121.2 |
| D3 | 1.109× | 1.078× | 16.37% | 71.3 | 23.1 |
| D12 | 1.118× | 1.082× | 17.24% | 71.1 | 23.5 |

P1 是五图各五次冷进程，先做块内比值再取均值。25/25 块均为 Dense、Compact、Geometric 依次更快。相对 Compact，H2D 墙钟仅省 3.7–41.5 ms，驻留搜索的组均差在 2 ms 内。完整进程配对均值仅 0.994–1.016×。同一几何表示配 dense traversal 的 B3 也完成五图独立资格和五次冷测，另有生产库交叉检查。不能把 Dense→Geometric 的全部差额记到几何描述符，也不能据搜索总时钟推断一次 GPU 几何指令的成本。[P1 三臂与 B3](../mechanism_generalization_20261201/results/p1-1201-b/P1_RESULTS.md)

| 边界问题 | 支持的结论 | 不能提升为论文主张的观察 |
|---|---|---|
| 跨架构、跨后端 | P2 Hecate/L1 的 GPU 后端主机映射分别省 18.99/0.72 ms，CPU 省 20.48/0.60 ms。GPU 完整构建胜场为 5/5、3/5；CPU 均为 4/5。 | 两图同时改变拓扑、IPIN、样本数及连接，无法唯一归因于密度。P1 的 D12 同规则 CPU 完整构建比为 0.946×，仅 2/5 块受益。 |
| Fc 接入度 | 固定八源、11,520 IPIN、92,160 源–IPIN 对，平均接入度从 9.60 增至 36.27，四档均节省主机准备。 | 完整构建无单调趋势；Fc 同时改变轨道选择、电容等。IPIN/node 比例、接入边数和源–IPIN 映射工作量不可互换。 |
| Source × IPIN | P6 四配置三组后端共 60/60 配对节省准备；15 个块内准备时间交互对比均为正。 | 多段轴同时改变节点、通道互联、源位置和 map 维度。GPU 完整构建仅 10/20，同机 CPU 11/20，独立 CPU 7/20。没有可移植的工作量阈值。 |
| Batch、显存和传输 | P3 BNN/GEMM 在 4/8/16/40 下 40/40 个构建配对受益，均值 1.062–1.134×；完整 40 源不变。两图 Geometric 40 最快，Compact 4 的申请量和采样占用最低。 | Fc 实验 batch 8 几何少传 138,016 B，batch 4 多传 92,384 B。共享引脚数组按批重传；显存采样峰、逻辑空间与物理 DRAM 流量不可等同。 |
| 冷启动与热 workspace | P5 变输入热重建 X/Y 的构建比中位 1.012/1.058×，均 4/5 受益；同输入热重建为 0.999/1.041×。P7 C 的源映射准备 20/20 块受益。 | P7 C 的完整构建仅 12/20 块受益，中位 1.009×，完整会话为 1.000×。P5 的 D 表示变输入复用；P7 的 D 表示允许合法 cache。 |

精确计数在 P2 Hecate GPU 多耗 6.40 ms，在 L1 多耗 0.27 ms。P5 将 driver、primary context、runtime 接入从普通分配调用中分出，冷首个 cudaMalloc 的计时包含惰性初始化。P6 同机 CPU Compact 的 post-wire 随 IPIN 档从 21.11 增至 29.88 ms（低源组），可盖过准备节省。后处理共用实现，熟化、分配和收尾的波动不可直接算成几何的固有代价。[P2 跨后端数据](../mechanism_generalization_20261201/results/p2-h100-1201-c/backend_comparison.csv) · [P3 对照](../mechanism_generalization_20261201/P3_BATCH_RESOURCE_REPORT.md) · [Fc](../controlled_ipin_access_density_20261202/FINAL_IPIN_DENSITY_STUDY.md) · [P5](../p5_cold_workspace_20261202/P5_COMPACT_GEOMETRIC_COMPARISON.md) · [P6](../p6_native_factorial_20261202/P6_FACTORIAL_RESULTS.md) · [P7](../p7_persistent_service_20261203/COMPACT_GEOMETRIC_SERVICE_COMPARISON.md)
