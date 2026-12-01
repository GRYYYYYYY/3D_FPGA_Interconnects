# 本轮证据完成度

| 项目 | 已核验的观测 | 证据位置 |
|---|---|---|
| P2 新架构 GPU | Hecate 40 个完整样本、L1 18 个完整样本；各 5 对，共 20 次独立冷构建及独立 FULL/STA | [正式配对与原始归档](P2_GPU_CROSS_ARCH_REPORT.md) |
| P3 批处理 | BNN/GEMM × Dense/Compact/Geometric × batch 4/8/16/40 × 5 次，合计 120 次正式计时及独立 FULL/STA | [时间、内存与 Pareto](P3_BATCH_RESOURCE_REPORT.md) |
| P3 分配与传输 | 570 个实际批次逐项核对 ordinal、请求字节和 H2D；100 ms 显存样本，RSS、请求与采样分别列出 | [逐批记录](results/p3-bnn-gemm-complete/per_slice_bytes.csv) |
| P4 | 原生三层错误复现，查询层 0、节点覆盖 1–2；两层图逐次输出与路线通过，定向 FP32/映射和分批测试归档 | [正确性补充](P4_CORRECTNESS_SUPPLEMENT.md) |
| 失败与恢复 | 初始作业 4904 秒，GEMM 采集因两路日志拼接失败；恢复作业 10793 秒，完整 GEMM 队列成功。两作业依次进入终态 | [初始终态](cross_arch_resource_20261201/staged_terminal.json) · [恢复终态](cross_arch_resource_20261201/gemm_terminal.json) |
| 保护 | 冻结论文、历史原始证据受保护；FPGA 保持原用户暂停。本轮只运行软件资源 | 研究分支的新增实验目录 |

本轮两次单 H100 分配按平台回执累计 15697 秒（4.3603 小时），含失败和恢复。财务实际扣款以平台账单为准。三层性能无合法输入，未计入任何统计；物理 DRAM 流量与精确瞬时显存峰值无实测值。
