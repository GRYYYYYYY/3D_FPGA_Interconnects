# 持久 workspace 的状态隔离与原生资格

**148/148 次完整构建通过独立输出比较与独立 Stock FULL/STA 回读。** 正式组共 140 次，另有 8 次脏内存与分批资格运行。X、Y 各 74 次。按各自输入比较，完整 FP32 二元组数组逐字节一致，逐位置 missing mask 一致，最终 native map 与 Stock 路线摘要一致，末次路由 overuse 为零，独立回读复现 CPD 和线长。[逐次记录](processes.csv) · [原始日志、回执及输出](raw/h100-a.zip)

| 检查 | 证据 |
|---|---|
| 多源可变状态 | 保留冻结 frontier 的 init、expand、commit、confirm、advance 内核。每源节点状态以 q×n 分区，输出以 q×nc 分区，wave 使用 w[q]。每次 init 重置 label、proposal、pending、in_closed、全部输出、源队列头及所有 wave 长度和标志位。 |
| Touched、closed、展开队列 | 底层列表尾部可以保留之前的字节。每次只消费当前长度以内由本轮写入的元素，初始 touched、closed、next_size 均为零，起始队列只有本轮的源。每次分配布局独立从 arena 的起点重算，游标不会跨请求累加。 |
| 脏内存检查 | 对两种映射分别在同一 arena 中按 Y→X→Y→X、批大小 8→4→4→8 运行；每次后端请求前在计时外用 0xa5 覆盖全部 64 MiB 并同步。12 个 slice 均通过，八次输出分别匹配按完整八源生成的独立参考。正式 C/D 的相邻请求间无填毒，另外覆盖真实遗留数据。 |
| 变量映射与 missing | Y 的目标利用率从 X 的 0.60 改成 0.40，得到不同合法网格、放置与源几何。X/Y 的 native dense mapping 摘要分别为 d59a5c6e251703bcf48a38a72d80096116c77a42d481bd39a1492ab8838f7f0a 和 05d7ba93b4813e3a6993b9bf345ed51861d154714dcd4f95e4098ad6e46387f0。各自 2,592/3,872 个输出位置中有 1,212/1,532 个 missing；按复用缓冲的公共前缀平铺位置比较有 1,281 处 missing 标志不同。交替测试覆盖了旧有效值进入新缺失位置以及反向转换。 |
| 资格与绑定 | X 复用前次已经过 Stock、CPU 与 FULL/STA 的 I1。Y 重新原生生成并执行 Stock、参考 CPU、穷举映射比较的 Compact 和 Geometric 资格。所有正式运行重建主机 mapping，发送真实 CSR、目标索引以及源描述或全源表，按每个 slice 重新计数和传输。 |
| 适用范围 | 本实现的服务串行处理请求；GPU kernel 内并发处理多个源。上述检查覆盖可观察的结果、失效槽位与代码中的有效列表边界。未采集每波完整内部状态快照，也未验证并发客户端或多 GPU 服务。 |

复核输入与参考见 [输入绑定](input_binding.json)、[Y 原生输入](raw/inputY.zip)、[Y 原生资格](raw/refY.zip) 和 [X 原始归档](../controlled_ipin_access_density_20261202/raw/)。
