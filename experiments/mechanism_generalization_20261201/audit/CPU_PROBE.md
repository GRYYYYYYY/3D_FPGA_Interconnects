# CPU 计时器资格

使用同一生产源码另编仅增加诊断计时的 VPR，命令与二进制 SHA-256 在 diagnostic_build.json。D3 的 B0 初次探针选用了仅提供 v2 符号的 cpu_profile.so；VPR 在 v1 入口检查处中止。归档保存原进程和命令。更正为原 v1 CPU 库后，B0 完成原生 FULL、STA 并得到预期 map；该库未捕获样本。本轮 CPU Compact 和 Geometric 使用同一 cpu_profile.so，均另行捕获完整样本并与规范 CPU 摘要逐项对照。后续配对计时禁用捕获、在线映射检查。B0 的资格故障不属于原生三层 CHANZ 错误。

本轮额外 CPU 对照限 D3/D12（旧研究没有正式 CPU 时间）。同一编辑主机、NUMA0 八个不同物理核、默认内存策略，每输入五次配对，交错顺序来自冻结的 p1_design.json，两臂均包含完整 40-sample 任务。该对照可以检验几何相对紧凑映射的方向，不能替代 H100 主实验，也不能与 H100 worker 组成时间比。独立 Stock 回读另行执行。
