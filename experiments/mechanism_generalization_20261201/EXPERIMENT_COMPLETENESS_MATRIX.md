# 本轮证据完成度

| 项目 | 冻结或本轮已核对 | 本轮完成条件 |
|---|---|---|
| P0 软件绑定、原生输入、Compact 范围 | 生产与诊断摘要，102 条旧进程与独立路线，6 个历史三臂配对；见 audit/PHASE_A_EXISTING_EVIDENCE.md | 已完成 |
| P1 GPU 核心 B0/B1/B2 | 五输入资格/次序、二进制准入和阶段提取已登记。已有三次记录独立归档 | 已完成 25/25 个新配对块；100 个正式进程和 15 个生产库进程均有独立 FULL/STA |
| P1 B3 | 旧 BNN dense_mapped 的有序样本与 map 已资格，新增计时源码保留原 dense 内核 | 五输入均通过新 H100 的 B3 完整资格并各有五次独立冷时间 |
| P1 同规则 CPU 对照 | 原三电路可复用历史三次；新 D3/D12 在同一 Xeon Gold 6530 上执行 Compact 和 Geometric | results/cpu_pairs.csv 与 cpu_raw_records.zip 记录独立回读后的完整配对 |
| P2 泛化 | diffeq 两图各有 CPU 和 GPU 五个 Compact/Geometric 配对；GPU 20 个冷进程均逐次核对样本、map、FULL/STA | 已完成 |
| P3 规模和并发 | BNN、GEMM 各 60 次，四档 batch 为 4/8/16/40；共 570 批，全部核对源切片、H2D 和分配。GEMM 主表仅含恢复作业完整 cohort | 最终约定矩阵已完成 |
| P4 正确性 | 三层查询错误已定位；两层 CPU/GPU、批次有序输出及 Stock FULL/STA 均有归档 | 已完成约定覆盖，三层性能未获资格 |

2026-12-02 已从冻结提交再次解包核对正式路线、计时回执和逐批字节。P1、P2/P3 首次及恢复作业均有终态；财务账单未核实。[复查摘要及 SHA256](audit/DEC02_ARCHIVE_RECHECK.json) · [最终覆盖矩阵](UPDATED_EXPERIMENT_COMPLETENESS_MATRIX.md)
