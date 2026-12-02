# P1–P7 证据审计与主张矩阵

**可进入主文的最强结论是同规则对照下源索引几何表示节省主机映射准备，在所测一组实际规模工作负载上转化为完整构建收益。** 完整进程、Stock 等价、显存优势和专用 GPU 部署分别判定。所有历史文件只读，P8 的额外实测限于两份 P6 输入的 CPU 正确性追踪。

## 版本与归档

研究分支为 research/mechanism-generalization-20261201。下列 SHA 用于重现证据，归档提交与运行二进制分开绑定。提交链、57 个本地分支与对应远端头、32 个工作树路径和 HEAD 均保存在审计回执中。P1–P7 为同一研究分支的连续工作。[审计回执](audit_receipt.json)

| 阶段 | 可检出的完整证据提交 | 主要原始记录或对照 |
|---|---|---|
| 统一方法实现基线 | 4e9f85d315cda60aacaea430b6c368e67aca9a4b | LA_unified_sw 的软件基线与生产库 |
| P1 | 1c44a8894a04931f0ede0fe907c6eeb84b4f8900 | [五输入 H100 原始日志](../mechanism_generalization_20261201/results/p1-1201-b-raw.zip)，另有 20 条 D3/D12 冷 CPU 与读回 |
| P2 | 81d9c527589e59ef04d1a204b930aed2382dbb80（CPU）；e7e704517627e6b6cb6e89479c4c46f35835810e（GPU） | [两份 diffeq 原生图、两后端结果](../mechanism_generalization_20261201/results/p2-h100-1201-c/P2_RESULTS.md) |
| P3 | 3b59dd40d4c6cf5649459b9797195c1e400ee03e | [两个完整 cohort 与失败保留](../mechanism_generalization_20261201/results/p3-bnn-gemm-complete/cohorts.json) |
| P4 | 32cdc3fe859074a63c895092433998d2f652f0ae（离线诊断）；3b59dd40d4c6cf5649459b9797195c1e400ee03e（关闭）；8b223b6ddd559820deb3c112c23a39a963223e65（修正归档矩阵） | [原生检查报错和资格](../mechanism_generalization_20261201/P4_CORRECTNESS_SUPPLEMENT.md) |
| 受控 Fc 研究 | 1daf38a57a945e7faa2ff34618afa348efbd6fad | [四档 Fc 与 200 项独立路线](../controlled_ipin_access_density_20261202/route_audit.csv) |
| P5 | 573bddc557d8d1de7b5c2bc22b1e0f2c98f38c56 | [148 次正式及资格构建](../p5_cold_workspace_20261202/raw/h100-a.zip) |
| P6 | 19ef45554bcd12c5e0467e0bdd74a1862bd07c07 | [原生资格、独立 CPU 和同机 CPU/GPU](../p6_native_factorial_20261202/raw/) |
| P7 | b742e57218aceff252c7db8512593aaaa347828b | [真实输入与历史顺序、120 个新会话、20 次 CPU 对照](../p7_persistent_service_20261203/raw/) |
| 论文冻结 | bdabc4608e1d8684143f748b4d5238b8eed947d1 | 在独立 LA_unified_paper 核验本地 HEAD、远端分支及稿件目录的工作树状态，另记 main.tex、main.pdf、两份匿名包的 SHA-256 |

Fc、P5、P6、P7 的既有 SHA256SUMS 分别复核 51、33、57、50 项。P8 重开 P1–P6 共 27 个原始 ZIP，检查 CRC，带逐对象 manifest 的归档另验证每一唯一对象 SHA。P7 的独立 verifier 重算归档内所有对象并逐项连接 720 份 route、map 和 FULL/STA。跨轮可解析的 84 个登记输入、库、程序或源码路径均重新计算摘要，无不符项。历史环境、实际 invocation 与原始命令保留原有记录；没有据此推断 CUDA 动态库跨 worker 完全相同。[审计程序](audit.py)

**字节与计时。** P1 的 100 条、P2 GPU 的 20 条原始分配/H2D 计数与正式表相符。P3 的 120 个完整进程、570 批，源区间、申请和传输逐批对应。Fc 的 140 批按已有源码核算的期望与实测字节相等。P8 另按原生图、IPIN 数、批大小、数据结构尺寸复算 P5 的 152 批、P6 的 40 个 GPU 调用及 P7 的 820 批，H2D 与 CUDA 逻辑申请字节均匹配。逻辑载荷、对齐后活跃跨度、arena 预留、板卡已用采样、物理 DRAM 流量是不同量。[字节核验程序](audit.py) · [P3 逐批计数](../mechanism_generalization_20261201/results/p3-bnn-gemm-complete/per_slice_bytes.csv)

**失败与恢复。** P1-a 的保留时间参数被平台拒绝，回执记录未创建作业；P1-b 完成。早期 D3 CPU 探针误用 v2 库的 v1 入口，纠正绑定后留存资格。P2/P3 共用的首次 H100 分配在 GEMM 中断，历史 BNN 完整保留，GEMM 正式比较只用同一恢复 worker 的全部 60 项与独立读回，不拼接失败作业的三项。保留交错计时器输出及解析调整。P4 三层查询 layer 0 命中范围 1–2 的 CHANZ，原生抛错，未取得三层性能资格；Fc 的跨层 OPIN 候选也在原生资格淘汰。P7 探针因 ERR_NVGPUCTRPERM 无 SM occupancy 计数，正式请求全部通过。七份已创建 GPU 作业终态合计平台运行 7.4475 卡时，含失败和成功保留期，不作账单解释。P8 使用本机 CPU；FPGA 暂停依据用户指令及既有保护记录，未访问硬件计算组、锁、预算或恢复入口。[P3 最终归档](../mechanism_generalization_20261201/UPDATED_EXPERIMENT_COMPLETENESS_MATRIX.md) · [失败原始日志](../mechanism_generalization_20261201/cross_arch_resource_20261201/staged_failure_log.json)

## 主张与证据

A 为在指定测量对象上直接验证；B 为有直接证据、但外推受限；C 为机制或情景解释、缺直接识别；D 为普遍主张被反例否定或缺乏支持。

| 论文候选主张 | 等级 | 对照、边界与可复核证据 |
|---|---|---|
| 在五个指定 H100 输入上，去掉逐源 IPIN 表独立缩短构建 | A | P1 同一 frontier，B1/B2 的 25/25 配对，均值 1.078–1.174×。[P1](../mechanism_generalization_20261201/results/p1-1201-b/P1_RESULTS.md) |
| Dense→Geometric 的全部收益来自几何 | D | 仅 Dense→Compact 已有 1.109–1.293×，另有保持几何的 dense traversal 对照。[归因](P8_GEOMETRIC_CONTRIBUTION_AUDIT.md) |
| 主机逐源映射准备改善可跨 CPU/GPU 后端观察 | A | P2 新图、Fc 与 P6 三组后端，P6 主矩阵 60/60 配对。[P6](../p6_native_factorial_20261202/P6_FACTORIAL_RESULTS.md) |
| 完整构建或完整进程普遍加速 | D | P1 进程比 0.994–1.016×，D12 CPU 与 P6、P7 有反例。[阶段审计](P8_GEOMETRIC_CONTRIBUTION_AUDIT.md) |
| 接入度单调解释收益 | D | Fc 固定源与 IPIN，四档均省准备，构建排序不单调。[Fc](../controlled_ipin_access_density_20261202/FINAL_IPIN_DENSITY_STUDY.md) |
| 源–IPIN 对数能解释工作项数和部分准备时间变化 | B | Compact 明确枚举该乘积，P6 正交计数的准备交互为正，但源轴同时改变段与拓扑。[控制矩阵](../p6_native_factorial_20261202/P6_FACTORIAL_MATRIX.md) |
| 存在已识别的通用工作量阈值或单次 GPU 几何求值成本 | C | P6 不能独立识别全部因素，P1 驻留搜索内没有独立 phi 指令计时。 |
| 完整源集下的 batch 存在时间/空间取舍 | A | P3 两图各 60 个进程，Fc 逐批传输方向反转。[P3](../mechanism_generalization_20261201/P3_BATCH_RESOURCE_REPORT.md) |
| 每次更少 H2D 就有更低峰值显存或 DRAM 流量 | D | 采样、请求载荷及物理流量口径不同，小批有传输反例。[P3 资源数据](../mechanism_generalization_20261201/cross_arch_resource_20261201/density_memory_audit.csv) |
| CUDA 首次使用主导所测小图的冷构建 | B | P5 独立 driver/primary-context/runtime 调用时钟；A 的隐式首次分配不能精确分摊。[P5](../p5_cold_workspace_20261202/P5_COLD_START_BREAKDOWN.md) |
| 热 workspace 可处理不同合格映射、避免重复分配 | A | P5 填毒及变输入；P7 B/C 构建 19/20 块改善。[P5 正确性](../p5_cold_workspace_20261202/P5_CORRECTNESS.md) |
| 长驻处理在指定六请求回放上缩短完整生命周期 | B | P7 四序列各五块，含退出；跨 XML 序列无实测到达时钟。[经济性](P8_SERVICE_ECONOMICS.md) |
| 合法 cache 主导完整处理 | D | 匹配的原生读入 4.44×，计入内容校验、布线后处理比 0.961×。[P7](../p7_persistent_service_20261203/CACHE_VALIDATION.md) |
| 双客户在指定合成 burst 压低尾延迟 | B | P95 降至单客户的 0.56–0.60，六种配置均观测到改善。[请求标签](P8_REAL_WORKLOAD_ASSESSMENT.md) |
| 生产 SLA 得到验证 | D | 正式会话没有独立租户的实际到达和 P99 样本。[真实性](P8_REAL_WORKLOAD_ASSESSMENT.md) |
| 已测得独立用户需求、现金回报和长期预留盈亏平衡点 | D | 到达与价格数据不足。按模型求出的条件阈值属于 C。[模型](P8_SERVICE_ECONOMICS.md) |
| Fixed-rule 全数组跨后端一致，即可标记全面 Stock 等价 | D | P2 Hecate、P6 C/D/H 的 Stock map 有差异；P8 C/D 可逐位置重建。[追踪](P8_CORRECTNESS_OPEN_ISSUES.md) |
| C/D 结果可由等延迟标签选择和原生补全解释 | A | 两边全部输出位复现，49 个最终不同项及两条逐步 FP32 前驱见证。普遍到其他架构的逐波根因未建立。[逐位置](p6_cell_lineage.csv) |

P1–P4 的 Lookahead Construction Time 含原生调用与收尾；End-to-End Process Time 是每一 VPR 进程墙钟。P5 热值的启动位置依模式而变，P6 冷进程预读输入，P7 另有进程、请求响应、最后交付、含退出生命周期及整卡作业五种尺度。独立读回不加进正式构建。本文只在各阶段的匹配配对内计算比值，均值、中位数与会话内观测分别标注。
