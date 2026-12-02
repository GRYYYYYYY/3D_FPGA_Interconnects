# P5 研究判定

**MIXED_COST。两个平面原生输入的冷构建由 CUDA 首次使用主导，可分别观察到 driver 初始化和 primary context 首次取得的成本。** 同一 H100 上，未经服务封装的直接冷构建中位数为 511.8 ms；采用共同服务通道的 A 为 497.2 ms，其中首个 cudaMalloc 为 479.2 ms。B 在构建前完成初始化后，首个 cudaMalloc 为 0.331 ms，后续全部 malloc 为 0.824 ms，全部普通 free 为 0.928 ms。B 单独测得 cuInit 239.2 ms、首次取得未激活的 primary context 167.4 ms、已有 context 上的首次 runtime 接入 1.41 ms。A 的内部惰性初始化顺序没有被直接追踪，不能给出精确的嵌套时间归属。[冷启动分解](P5_COLD_START_BREAKDOWN.md)

**持久化适合反复构建的进程。** B 完整构建中位数为 20.94 ms。C 复用同一图时第二次为 15.24 ms，D 更换合法输入时第二次为 15.04 ms，保留完整输入和独立输出检查。在 D 上 CSR 转换中位数为 4.96 ms，原生 post-wire 阶段 3.05 ms，kernel 事件合计 1.02 ms，H2D 调用墙钟 0.46 ms。热路径仍有显著的主机准备和收尾成本。C/D 的第二次还复用了已加载模块等进程状态，无法把整个 B→C 差值都归给 workspace。池预留与同步约 6.94 ms，需由调用序列承担。[workspace 结果](P5_PERSISTENT_WORKSPACE_RESULTS.md)

**一次性调用应看含设置的时间。** A、B 的单构建完整会话中位数分别为 1.150、1.116 s，包含启动、必要预热、输入准备、VPR 进程和外部输出校验。把初始化移出构建时钟显著改变 Lookahead Construction Time，单次会话并未获得相应数量级的改善。双构建会话中位数为 C 1.885 s、D 1.787 s。会话时间与原生 End-to-End Process Time 均有独立原始记录。[会话账](sessions.csv)

Geometric 持续减少映射准备和全批 H2D。D 的 X/Y 构建中位配对比为 1.012/1.058，原生完整进程配对比为 1.003/1.013，均为五个块。C 的小图 X 仅 2/5 胜，保留此前范围受限的研究结论。[配对结果](P5_COMPACT_GEOMETRIC_COMPARISON.md)

已完成单卡软件测量和 P6 设计。P6 的源数与 IPIN 数需在真实架构中分别取得独立变化；乘积不能作为第三个独立因子。P5 的 148 次结果、分批脏内存验证和局限见 [正确性](P5_CORRECTNESS.md)。[P6 设计](P6_FACTORIAL_EXPERIMENT_DESIGN.md) · [平台终态](platform/terminal.json)
