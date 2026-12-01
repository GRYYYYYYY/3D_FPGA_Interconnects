# 阶段判断 · KEEP_WITH_NARROWER_SCOPE

P1 已完成。在一张 H100 的同一 worker 上，几何映射在五份原生图的全部 25 个独立配对块均快于显式 Compact。映射准备是增量的主要来源，精确计数抵消部分收益，驻留搜索均值变化低于 2 ms。五图的 Compact/Geometric 构建加速为 1.078–1.174×；端到端进程比值为 0.994–1.016×。设备传输字节下降；两张小图的 100 ms 采样显存峰反而升高。完整进程 RSS 接近。五图均有 B3 正式遍历对照，详见 [P1 数据及阶段归因](results/p1-1201-b/P1_RESULTS.md)。

适用范围限定为已测原生图、同一 FP32 规则、当前单 H100 和满并发。CPU 对照中 D12 的构建均值出现逆转。D3/D12 共享逻辑电路。额外架构、批处理和一般三层性能仍需各自的测试。P2 独立 diffeq 电路在两种平面拓扑上验证了 CPU 映射准备收益。两组各五对，完整构建均为 4/5 次有利；低 IPIN 密度 L1 图的映射与计数净节省仅约 0.27 ms。P2 新架构 GPU 消融、P3 批处理和 P4 全矩阵仍开放。

平台作业 job-df8c1f70-498c-408f-9ca0-50c6f1318502 成功终止。运行 2.533 小时，资源就绪至结束 2.536 小时；初次提交的参数错误未生成分配。财务实扣金额以平台账单为准。论文与 FPGA 均保持保护状态。

| 证据 | 定位 |
|---|---|
| 旧三臂逐块增量和历史范围 | audit/PHASE_A_EXISTING_EVIDENCE.md、audit/historical_triplets.csv |
| 新 CPU 三种层级的观测（资格、计时、回读） | results/cpu_phases.csv、results/cpu_pairs.csv、results/cpu_raw_records.zip |
| 新计时器与绑定 | audit/diagnostic_build.json、audit/five_input_binding.json、P1_PROTOCOL.md |
| 新主表的开放项 | EXPERIMENT_COMPLETENESS_MATRIX.md |
