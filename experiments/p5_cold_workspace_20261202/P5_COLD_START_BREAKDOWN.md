# P5 冷启动成本分解

同一 H100、CUDA 12.8、同一 FP32 pair-wave frontier。每个输入和映射有五个独立配对块；下表合并 X/Y 与两种映射，每个模式有 20 个主观测。单位为毫秒，各列为逐次中位数。C/D 使用每个独立服务进程的第二次完整构建。破折号表示直接生产库没有该项探针。

| 模式 | Lookahead Construction Time | 原生 End-to-End Process Time | VPR 启动至构造器 | 首个 malloc | 后续 malloc 合计 | 普通 free 合计 | H2D wall | H2D event | kernel events | 搜索 wall | 读回解码 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| direct | 511.806 | 1271.504 | 3.394 | — | — | — | 0.638 | — | — | 1.227 | 0.043 |
| A | 497.224 | 1113.181 | 3.291 | 479.159 | 0.792 | 0.912 | 0.722 | 0.782 | 1.173 | 1.667 | 0.042 |
| B | 20.938 | 659.011 | 3.410 | 0.331 | 0.824 | 0.928 | 0.454 | 0.510 | 1.216 | 1.703 | 0.043 |
| C | 15.243 | 680.948 | 3.369 | 0.000 | 0.000 | 0.000 | 0.454 | 0.470 | 1.015 | 1.496 | 0.034 |
| D | 15.040 | 642.944 | 3.382 | 0.000 | 0.000 | 0.000 | 0.455 | 0.473 | 1.021 | 1.492 | 0.033 |

direct 是同 worker 上用冻结 GPU 库、原生进程内调用得到的完整冷构建对照。A 的 VPR 和 GPU 服务均为新进程，服务在首次请求前未显式调用 CUDA。B 在原生计时前依次执行下列 API，未预留构建空间。C/D 另行预留同等上限的空间。A–D 均走相同本机 Unix socket、重新生成并发送全部输入。各模式原生计时范围及重建逻辑一致。

| B 预热步骤 | 中位耗时 ms |
|---|---:|
| GPU 服务进程 launch 至 main | 3.6813 |
| cuInit | 239.1707 |
| 设备和 context 状态查询 | 0.0019 |
| 首次 cuDevicePrimaryCtxRetain | 167.4157 |
| cuCtxSetCurrent | 0.0009 |
| 已绑定 context 后 cudaFree(nullptr) | 1.4066 |
| 服务启动至可接收请求（含以上步骤） | 420.6769 |

20/20 个 B 服务在 retain 前 primary context 均为 inactive。冷首分配中位数 479.2 ms，预热后 0.331 ms。cuInit 墙钟包含驱动内部启动；首次 retain 包含创建及驱动管理；cudaFree(nullptr) 测量已有 context 的 runtime 首次接入。没有可比的、完全独立于驱动和 context 的冷 cudart 初始化时间。不同进程的中位数不可相减来精确还原 A 内部调用树。

CUDA events 对每个 H2D 和每次 init/expand/commit/confirm/advance 发射单独记录起止，结束事件同步后读取。kernel 列为这些同流区间之和，包含可能的流空隙及探针效应；不等同于硬件活跃周期。搜索墙钟另含每波完成检查、标志 memset、D2H、同步和发射。H2D 墙钟为同步复制调用，不等于设备 DRAM 流量。读回解码、原生 merge、原生最后填表另记。CUDA 内部 module lazy load 和 API 内部子阶段未单独测量。

End-to-End Process Time 是每个原生 VPR 子进程启动至退出。服务的创建、预热、池设置与退出单独计时；sessions.csv 的 session_wall_s 从启动服务之前计到服务结束及所有原生进程返回，含输入预读、输出核验与编排，不含随后独立 FULL/STA。原生子进程中的请求包括序列化、重新分配主机接收数组和本机传输。单独的 V3 构建时钟不包含进程外预热。

[每次原生进程及阶段](processes.csv) · [各次 CUDA 调用组](slices.csv) · [服务设置和完整会话时间](sessions.csv) · [真实冷构建的前序归档](../controlled_ipin_access_density_20261202/FINAL_IPIN_DENSITY_STUDY.md)
