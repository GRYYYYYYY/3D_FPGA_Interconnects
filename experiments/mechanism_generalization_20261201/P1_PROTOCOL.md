# 核心机制配对协议

历史 cohort 保持独立。五个原生输入中每个输入的四臂在同一 H100 UUID 和 worker 上完成，不将同一进程的内部阶段当作重复。p1_design.json 给出在计时前冻结的顺序。前四块平衡臂位置，第五块随机排列。每臂先独立验证所有 40 个规范输出和 native map。核心三臂共用同一 VPR 与 frontier 库，B3 单独使用已资格的 dense 搜索源码与独立的计时探针。正式进程关闭捕获和映射在线校验。每输入另设一组三臂的旧生产二进制冷时间用于观察诊断扰动。估算进程占用约 2.43 H100 小时，未含按实际发生核算的启动、输入散列和释放开销。

主指标逐块计算 T0/T1、T1/T2、(T0−T2)/T0，报告五个原始值、均值、样本标准差和范围。重复单位为进程。资格、历史三次和生产二进制观测单列。初始预读架构、网表、放置、图，CUDA 上下文和输出状态每进程重建。独立路线回读使用冻结的 Stock FULL/STA 入口，进程外执行。

MECH_HOST 将 source-specific mapping 与共有 IPIN 编号/几何收集分开。主机输出与 stats 缓冲分配及初始化单列；CSR 和 mapping 容器内部的动态增长计入各自的阶段。LA_TARGETS 含精确目标计数及所需的位图。LA_DEVICE_PREP 区分设备分配、同步 H2D；其他准备开销取同次 prepare 残差。readback 包含 D2H 和 pair 解码，merge 是原顺序输出重建。MECH_FINAL 分别测最后的分组写入/插值以及 SOURCE/OPIN 和派生代价。二者与样本枚举分开。总账户保留验证、释放、入口开销等残差，并检查各非重叠阶段之和。

原有任务均为终态。新的 GPU 执行限已获准使用的资源；历史剩余时数不能当成本轮现场资源。每个 attempt 使用独立输出目录，原始失败进程保留。

首选单一独占 worker 按 GEMM、BNN、LSTM、D3、D12 顺次跑完整 P1，入口为 python3 p1_worker.py ATTEMPT gemm bnn lstm density3 density12。冻结数据和空闲目录应保持独立。worker 仅执行 P1 并退出；之后在 CPU 节点运行 python3 analyze_p1.py runs/p1/ATTEMPT 做独立回读并输出配对结果，再用 archive_queue.py 归档。若平台回收，保留失败 attempt；不能跨 UUID 或 worker 补成同一五次 cohort。

D3/D12 上的辅助 CPU 实验由 cpu_pairs.py 运行，独立回读和归档用 collect_support.py。该脚本保留编辑节点的环境标签。cpu_pairs.py 不会启动 GPU，也不提交作业。旧二进制仅以只读方式使用，本轮所有运行输出在本目录的 runs；可归档小文件在 results。
