# 规模和并发证据范围

真实图的结构计数由 audit_graphs.py 核验。历史 GPU 三臂只有 GEMM、BNN 满并发有正式配对，两个样本点不足以区分图大小、IPIN 密度、拓扑、代价面和电路的影响。两份卷积电路图提供受控的垂直密度差异，但没有历史正式 GPU Compact 时间。全五图均为完整原生输入，此处未通过复制节点或缩减样本来扩充规模范围。

冻结的 BNN/GEMM 满并发设备显存见旧 full_size_memory.csv；各臂请求的设备图、搜索状态、源映射、队列、输出字节见 storage_ledger.csv。历史观测支持在同一 frontier 上减少占用；旧 dense traversal 的峰值在两图上都更低。完整主机 RSS 未见随 GPU Compact→Geometric 一致下降。不能以映射描述符的渐近大小代表全进程峰值。

并发和 RRG 大小须分别控制。有限批处理现有观测详见 BATCH_MEMORY_REPORT.md。P1 完成后才能确定本轮新增规模证据；当前不拟合规模律或提出部署阈值。

## P1 满并发、真实图规模对照

五个图有 90.0 万至 959.6 万 RR nodes，所有样本完整。D3/D12 具有相同 IPIN 数与逐源不同目标格数，B1 至 B2 的映射时间均节省约 71 ms。BNN/LSTM 约 363–378 ms，GEMM 约 1000 ms。图规模、IPIN 数和目标格数协变，每份图的源数保持 40，无法从这些点单独识别自变量的贡献。所有结构计数、准备、转换、搜索、最终化、进程资源的对应关系在 [逐图逐臂数据](results/p1-1201-b/graph_phase_resources.csv)。
