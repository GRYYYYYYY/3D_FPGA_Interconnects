# 映射机制消融（历史 cohort 与本轮资格）

## 已观察的独立增量

各源的有效输出坐标和有序结果相同。冻结 GPU 主表的 6 个完整历史三臂配对均满足 B0 > B1 > B2。GEMM 的 B1/B2 分别为 1.153、1.175、1.168，BNN 为 1.140、1.114、1.124。压缩到 IPIN 已经解释相当一部分改善；在这两个输入上进一步去掉逐源 IPIN 映射表仍有增量。GEMM 相对 B0 的配对总时间减少 34.91%，BNN 减少 30.11%。这些是历史 n=3 结果。见 audit/historical_triplets.csv。

| 单次诊断，Compact → Geometric（秒） | GEMM | BNN |
|---|---:|---:|
| 主机映射构造，包含 IPIN 编号 | 1.067 → 0.109 | 0.398 → 0.053 |
| 主机精确目标计数 | 0.247 → 0.555 | 0.097 → 0.216 |
| H2D 同步复制调用 | 0.147 → 0.107 | 0.065 → 0.049 |
| Resident search，另列历史正式三次均值 | 0.503 → 0.505 | 0.210 → 0.210 |

诊断在同一容量 worker、满并发和完整输入下完成，保留了样本捕获。上三行的差值都来自相同诊断口径。H2D 节省约 40 ms 和 16 ms，主机映射节省约 958 ms 和 345 ms。减少传输不能单独解释这两个输入的加速。精确计数时重新求几何位置，回吐约 308 ms 和 119 ms。绝对阶段记录见 audit/historical_diagnostics.csv。归并后的 resident 时间没有分离 GPU 闭桶时的 phi 计算，不能据此给出单次几何求值成本。历史正式三次及其独立原始项见 audit/historical_formal_phases.csv。

同规则 CPU 的 Compact/Geometry 配对比值均值依次为 GEMM 1.020、BNN 1.039、LSTM 1.033。逐组 CPU 证据见 audit/historical_cpu_pairs.csv。GPU 满并发采样显存，GEMM 的 Compact/Geometry 为 15.08/14.71 GiB，BNN 为 6.77/6.62 GiB。正式进程的主机峰值 RSS 在 GEMM 上两臂均约 15.638 GiB，在 BNN 上均约 7.093 GiB；每块差异均小于 0.5 MiB 且方向混合。此处没有可辨认的整进程主机峰值收益。两个图的排序不足以拟合规模趋势，单次显存采样也不等于显存使用的上限。

## 本轮同 worker 主比较

本轮协议、可执行入口及每次观测的定义在 P1_PROTOCOL.md、p1_design.json、p1_worker.py 和 analyze_p1.py。只有同一 worker 完成五个配对块、资格样本/map 一致且有独立路线回读的输入，才可进入本轮统计。旧三次、单次容量诊断和编辑节点的 CPU 计时器资格均保留各自的证据范围。

## 新增并独立回读的 CPU 配对

同一 Xeon Gold 6530、同一诊断 VPR 与 CPU 库、每次独立进程、每次均处理 40 个样本。D3 和 D12 各五个 Compact/Geometric 配对，均已独立回读并核对路线摘要、零 overuse、CPD 和线长。两种映射的规范资格样本摘要和 map 相同。计时中关闭捕获与在线差分。数据见 results/cpu_pairs.csv、cpu_phases.csv 和 cpu_raw_records.zip。

| 输入 | Compact 平均构建秒 | Geometric 平均构建秒 | 配对 Compact/Geometric 均值 ± 样本 SD | 配对范围 | Geometric 更快 |
|---|---:|---:|---:|---:|---:|
| D3 | 1.570 | 1.526 | 1.031 ± 0.064 | 0.954–1.119 | 3/5 |
| D12 | 1.690 | 1.792 | 0.946 ± 0.082 | 0.822–1.018 | 2/5 |

两个图的 Compact 逐源映射分别耗时 74.4 和 75.6 ms。Geometric 该步骤低于 0.1 ms，另需共享 IPIN 编号与几何收集约 7 ms（Compact 约 3–4 ms）。计数则由约 24 ms 增至约 49、58 ms。D12 的 resident 均值由 1.090 增至 1.114 s，post-wire 最终化均值由 0.162 增至 0.239 s，说明即使构造映射显著变快，进程其他部分的差异也能逆转完整构建比值。五对观测不能将最终化波动解释为几何描述符的固有成本。本轮 CPU 结果支持表示机制的局部收益，也限制了普遍整构建加速的主张。
