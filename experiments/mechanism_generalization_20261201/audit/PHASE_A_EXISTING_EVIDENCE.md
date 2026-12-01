# P0 现有证据审计

实现与实验账本从软件提交 `4e9f85d315cda60aacaea430b6c368e67aca9a4b` 接续。新工作树 LA_mechanism_20261201 位于独立研究分支。入口工作树为 `480ba6d5cc2b9d73696a44315777c0e658d8a7b4`，冻结论文为 `bdabc4608e1d8684143f748b4d5238b8eed947d1`。两个锚点的本地、远端 SHA 一致。生产组件的源码摘要对应 `69eecdd1f41fe5166b4a85e724b81a72b97a2a3a`。本轮重新散列了四个生产二进制和六个诊断二进制，匹配 DIAGNOSTIC_BINDING.json。复算命令为本目录上一级的 `python3 audit_records.py`。

## Compact 的可用范围

| 核查项 | GEMM 和 BNN 的证据 |
|---|---|
| FP32 规则 | 归档 invocation 的 ALT_BUCKET_FP32_V1、shift=20、8 contexts 一致。源内快照、完整代价对、提交与桶关闭使用相同代码。 |
| Frontier | 三臂执行同一个 VPR 和 gpu.so。v1 与 v2 入口都进 frontier_gpu.cu 的 solve，使用同一套 expand、commit、confirm，confirm 按表示取 cell。 |
| 样本 | 每个 LA_LIVE 回执为 40，独立资格输出与 samples.json 中的规范 CPU 完整有序结果摘要相同。 |
| Mapping preparation | vpr_live.cpp 中，稠密按 source × RR 遍历，Compact 按 source × IPIN 物化，Geometric 构造描述符，均在外层计时内。 |
| Target counting | prepare_v2.hpp 的验证和逐源精确去重在 backend prepare 内，稠密使用 la61::Prepared。 |
| H2D、输出重建 | 完整计时包住 prepare 内 CUDA 分配、同步复制，resident、读回、pair 解码、原序归并、fill 和 SOURCE/OPIN 最终化。 |
| 计时边界 | 三者使用同一生产 V3_COMPUTE_NS，进入 MapLookahead::compute 到返回。正式运行无捕获和在线参考。独立进程，输入采用同一预读策略。 |
| 重复 | 两个输入各 3 个完整三臂配对块，按重复轮换顺序。BNN 三组为同一 worker，GEMM 前两组同 worker、第三组另一 worker；每组内严格匹配。 |
| 资格与 map | 两个输入上三臂分别有 sample-array 和 map 对规范 CPU 的通过回执。每次正式 map 摘要与资格 map 相符。 |
| 路线 | 每个正式进程有独立 FULL/STA 回执。已核对路由摘要、线长、关键路径和零 overuse，所有 102 条历史正式记录均可关联。 |

| 历史完整三臂配对 | B0 秒 | B1 秒 | B2 秒 | B0/B1 | B1/B2 | (B0−B2)/B0 |
|---|---:|---:|---:|---:|---:|---:|
| GEMM | 6.853 | 5.197 | 4.460 | 1.319 | 1.165 | 34.91% |
| BNN | 3.147 | 2.476 | 2.199 | 1.271 | 1.126 | 30.11% |

时间列为进程均值，末三列为逐块比值再平均。原始归档键为 formal/输入/重复/{generic,GPU_M1,GPU_M2} 下的 invocation、receipt、process.log 和 readback，资格在 qual/输入/0/臂。逐块数据见 [historical_triplets.csv](historical_triplets.csv)，逐臂覆盖见 [coverage.csv](coverage.csv)。

## 其他可用对照

五输入有旧 Dense GPU、General Frontier、Geometric 三次完整计时。原三电路另有 same-rule CPU 的 dense、compact、geometry；在同一进程边界下，CPU Compact/Geometry 的配对构建比在 GEMM、BNN、LSTM 分别为 1.020、1.039、1.033。此结果给出跨后端线索。两架构留出上的 CPU 映射为资格比较。旧 Dense GPU 扫描 dense slots，而 B0 是用 dense 映射的 frontier，二者不能互换。

Group、Flat、Pipeline 是保留原生搜索的 CPU 调度；native_selection_ablation.csv 保留旧两套实验提交的各臂原始三次观测。冻结协议在 GEMM/BNN 选 Pipeline、LSTM 选 Flat，与本轮三个 GPU 映射独立。B3 已有单独的 dense_mapped.so，使用原 dense expand/commit/advance 和改写的 confirm。BNN 与 CPU 的完整样本/map 资格通过；旧 B3 没有正式时间。两个 Stock LSTM 崩溃块保留在旧归档 failed_blocks，排除于上述数据。

## 缺口和不可恢复项

LSTM、D3、D12 没有 GPU Compact 正式观测；不能用 CPU、诊断或其他工作负载补齐。历史正式进程仅存大阶段计时。capacity worker 上的 BNN/GEMM 满批诊断各有一条每臂的 CSR、映射、计数、设备分配、H2D 细分；这些带捕获、带 dispatcher 的测量与正式时间分开。旧 allocation_s 是设备分配耗时。共享索引与逐源准备未拆开；外层残差含采样等，不能称为原生最终化。旧进程的更细主机分配时间、短于 100 ms 的实际峰值和物理 DRAM 流量均无法追溯。历史资格与正式进程用途不同。

旧 worker 已释放。旧三次可用于独立历史佐证，不能与新 worker 的两次合称五次同 worker 重复。本轮主表须从一个新获准使用的 worker 上获取同输入五个完整交错块。旧编译产物、输入、参考样本和 map 可重用。B3 在目标输入上重新通过资格后单列 dense traversal 对照，不能把其资格用时作为正式时间。
