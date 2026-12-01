# 显存采样与批处理资源证据

## D3/D12 峰值反转的来源

下表列出冻结 P1 五个独立进程各自的最高板级显存采样值（MiB，已减进程启动基线）。每 100 ms 读取一次。最后两列分别为每个进程成功的 cudaMalloc 请求字节总和和 H2D 请求字节。

| 图 | 映射 | 五次采样峰值 | 设备申请 B | H2D B |
|---|---|---|---:|---:|
| D3 | Compact | 1933, 1933, 1933, 525, 1933 | 1464630588 | 130110620 |
| D3 | Geometric | 1901, 1901, 1901, 1901, 1901 | 1429988428 | 95468460 |
| D12 | Compact | 1983, 1983, 1983, 953, 525 | 1515214368 | 143278520 |
| D12 | Geometric | 1951, 1951, 1951, 1951, 1951 | 1480572208 | 108636360 |

Geometric 每图均少申请、少传输 34642160 字节。比较各臂五次中最大的已观测值，两图均是 Compact 高 32 MiB。比较五次采样峰值的均值时，D3 的一个 Compact 进程和 D12 的两个 Compact 进程只记录到较低占用，造成均值次序反转。高占用的读数通常仅出现一个采样点，驻留搜索约 39–43 ms。较低的读数与采样错过短高占用窗口相符；原始数据没有那些采样点之间的瞬时占用值。不能由此判断三个进程的真实峰值降低了相同幅度。[逐次采样证据](cross_arch_resource_20261201/density_memory_audit.csv)

板级显存采样含上下文和驱动开销。源码计数累加成功的分配请求，本身不能测量驱动实际保留页数。一个 batch 内设备缓冲同时存活至 release，批间释放；跨批请求字节总和与一次存活的请求字节峰值分别报告。H2D 是复制 payload。四种量各自有计量边界。

## BNN/GEMM 正式批处理矩阵

三个映射、四档 batch、两图、每配置五个全新进程，共 120 次完整冷构建及独立 FULL/STA。所有进程保留各自的全部 40 个有序原生样本。BNN 的全部配对来自首个 worker。该作业随后在 GEMM 的第四次运行中完成了原生 VPR，但采集器未识别与 stdout 文本拼接的 stderr 计时标记，作业失败。原始输出已保留。修复仅涉及退出后的日志解析，复用相同原生二进制、内核和冻结顺序，在新作业同一 worker 上重做完整 GEMM。两次分配所得 H100 的物理 UUID 相同。BNN 和 GEMM 各自的比较均在单一分配内完成。[队列与输入绑定](results/p3-bnn-gemm-complete/cohorts.json)

Geometric 在 40 个 Compact/Geometric 交错配对块中均有更低的 Lookahead Construction Time。按电路和 batch 汇总，配对增益范围为 1.062–1.134×，End-to-End Process Time 配对比值为 0.9918–1.0057。GEMM 的 batch 4 在构建加快的同时，其完整进程均值略慢。三臂完整数据见 [实测主表](results/p3-bnn-gemm-complete/P3_RESULTS.md)。读回解码与输出归并、全进程峰值 RSS、累计请求和单批请求峰值均在 [逐进程表](results/p3-bnn-gemm-complete/full_sta_and_measurements.csv)。

| 电路 | 完整构建最快（s / 采样 GiB） | 采样显存最省（s / 采样 GiB） | Geometric batch 4 第二批起准备成本 |
|---|---|---|---:|
| BNN | Geometric 40，2.196 / 6.618 | Compact 4，3.649 / 1.511 | 1.136 s |
| GEMM | Geometric 40，4.804 / 14.712 | Compact 4，7.703 / 2.774 | 2.564 s |

batch 4 运行十批，完整 CSR 和逐节点共享索引每批传输。Compact 传本批源各自的 IPIN 表，每个 IPIN、每源为 4 字节；Geometric 每批传一份 20 字节/IPIN 的共享坐标以及 28 字节/源的描述符。对四源批，前者为 16 字节/IPIN，因此两图在该档均由 Compact 使用更少的设备请求字节与 H2D。batch 8、16、40 的最大批恰好反过来。重复传输的 CSR 和共享部分、每批逻辑字节与 CUDA 请求已对全部 570 批逐项核对。batch 16 的尾批有 8 个样本。[逐批字节账](results/p3-bnn-gemm-complete/per_slice_bytes.csv)

按五次平均构建时间和五次采样峰值的平均数计算，GEMM 的 Pareto 前沿包括 Compact 4 和全部四档 Geometric；BNN 另含 Compact 8。BNN Compact 8 的五个采样峰值为 2143、2143、923、2143、2143 MiB，而 Geometric 8 均为 2129 MiB。按采样中位数、最大观测峰值或单批请求峰值重算，BNN Compact 8 均离开前沿。两个电路的 Dense 均被支配。限制显存时选择保留更多时间代价的配置有实际意义。[Pareto 敏感性](results/p3-bnn-gemm-complete/pareto_sensitivity.csv)
