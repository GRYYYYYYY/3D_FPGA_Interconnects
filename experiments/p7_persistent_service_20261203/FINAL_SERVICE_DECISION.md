# P7 服务研究判定

| 判定 | 结果 | 解释 |
|---|---|---|
| ONE_SHOT_GPU_NOT_BENEFICIAL | 支持，限于四个合格小图 | 同机 CPU 对照与冷 A 的原生构建时间见冷/热表。 |
| PERSISTENT_WORKSPACE_BENEFICIAL | 构建 19/20 块受益 | 移除每批设备申请后，B/C 构建比中位数 1.173×，完整会话 14/20 块受益。 |
| GEOMETRIC_INCREMENTAL_GAIN_PERSISTS | 准备阶段成立，C 完整重建 12/20 块受益 | 同请求序列的 C 构建比中位数 1.009×。作用范围以各请求表的配对结果为准。 |
| LEGAL_MAP_CACHE_DOMINATES_REBUILD | 整会话主导收益未成立，2/40 块受益 | C/D 完整会话比中位数 0.970×。原生读入节省与整图哈希及发布成本分列。 |
| INSUFFICIENT_REAL_WORKLOAD_EVIDENCE | 成立 | 历史科研重建真实存在，独立客户队列、实际缓存命中和长空闲占卡分布仍缺失。 |
| SERVICE_DEPLOYMENT_NOT_JUSTIFIED | 当前证据不足以支持预留专用常驻 H100 | 已验证的会话只覆盖 diffeq、四个小型图及至多两个并发原生客户。 |


同一 H100 上完成 120 个独立会话、720 项完整原生请求，包含 110 次合法命中和 610 次 GPU 重建。每项与对应 Stock 的 map、最终 route 字节、关键路径和线长对照，并获独立 FULL/STA。重建端逐样本逐字节比对 fixed-rule 数组与 missing mask；命中端核实等价样本 sidecar 并经原生读入与收尾。另有 20 次同机 CPU 冷对照。全程保留所有配对，实验中没有生产请求到达数据。

最关键的外部证据是多设计用户在同一工作流的连续到达记录，能重建每个请求的合法缓存身份并覆盖真实空闲期。当前研究只支持在给定负载下评价机制与资源交换；是否值得长期预留取决于这些到达、成本和可复用条件。

[请求来源](REAL_WORKLOAD_MANIFEST.md) · [冷启动与摊销](COLD_VS_WARM_RESULTS.md) · [映射对照](COMPACT_GEOMETRIC_SERVICE_COMPARISON.md) · [缓存](CACHE_VALIDATION.md) · [延迟](REQUEST_LATENCY_REPORT.md) · [资源](MEMORY_AND_CONCURRENCY_REPORT.md)

在相同序号的命中请求上，原生读入相对重建的配对块中位比为 4.44×，计入内容校验和 VPR 路由后的处理比为 0.961×，1/40 个块处理更快。这些小图上，命中读入节省与严格校验的费用决定缓存的实际效果。

在相同 burst 到达下，双客户 P95/单客户 P95 跨六种服务配置为 0.56–0.60。共享一个 workspace 在本轮全部交错请求上通过验证。C 模式下 Geometric 的配对构建比中位数 1.009×，完整会话比 1.000×。
