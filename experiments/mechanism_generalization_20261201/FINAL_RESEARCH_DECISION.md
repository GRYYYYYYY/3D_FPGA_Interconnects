# 阶段判断 · INSUFFICIENT_EVIDENCE

这是 P0 完成、P1 部分执行时的检查点。尚不能判定当前几何优化在五个输入、不同 GPU 遍历、并发限制和新架构上普遍有实际净收益。

两个旧 GPU 输入上的配对结果支持独立于显式 IPIN 压缩的增量，且主机逐源映射成本的下降远大于 H2D 时间的下降。新 CPU 配对也观察到映射准备缩短和目标计数变慢。在相同卷积电路的 D12 两层配置上，几何 CPU 的完整构建在五次中慢了三次，配对增益均值为 0.946。D3 为 1.031，方向也不一致。两者均复现规范输出并通过独立路线和时序检查。此处不能把全流程差异全部归因于映射计算。

用户已授权本次 P1 扣减公共科研项目余额。作业 job-df8c1f70-498c-408f-9ca0-50c6f1318502 已提交，资格、正式计时、生产二进制交叉检查及独立回读按 P1 协议执行。平台拒绝零保留时间的初始请求，未创建作业。接受的清单预留 1 分钟，最长运行 239 分钟。当前结论等待实测。恢复入口为 P1_PROTOCOL.md，先用现场可用且符合授权的资源完成 P1，分析后再选择 P2。P2–P4 报告仅标注历史证据、新 CPU 证据与待测项。本轮未改论文，未操作 FPGA。

| 证据 | 定位 |
|---|---|
| 旧三臂逐块增量和历史范围 | audit/PHASE_A_EXISTING_EVIDENCE.md、audit/historical_triplets.csv |
| 新 CPU 三种层级的观测（资格、计时、回读） | results/cpu_phases.csv、results/cpu_pairs.csv、results/cpu_raw_records.zip |
| 新计时器与绑定 | audit/diagnostic_build.json、audit/five_input_binding.json、P1_PROTOCOL.md |
| 新主表的开放项 | EXPERIMENT_COMPLETENESS_MATRIX.md |
