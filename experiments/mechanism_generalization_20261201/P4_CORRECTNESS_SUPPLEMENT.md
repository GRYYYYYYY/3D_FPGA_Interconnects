# 原生空间索引与输出正确性

原生三层失败已在原始架构、BLIF、seed、通道宽度和 pack/place 命令下重现。只在原报错分支打印查询坐标，保留原生边界判定和抛错。记录为 `INDEX_QUERY layer=0 x=0 y=0 low=1 high=2 node=615444`。verify_rr_node_indices 以 tile_loc.layer_num 查询，返回 CHANZ 必须覆盖该层且保持固定 x/y。构造器 alloc_and_load_inter_die_rr_node_indices 将同一 track 候选登记到遍历的各层，实际节点的范围只覆盖 1–2；查询 0 已在区间之外。这确认了该输入与当前生成器组合的非法索引。三层架构未进入性能实验。命令、退出状态和完整错误日志保存在 [原始归档](cross_arch_resource_20261201/offline_raw.zip)。

| 覆盖项 | 本轮证据及范围 |
|---|---|
| 跨层 IPIN、源方向、原生 side-adjusted 坐标、边界/象限修正 | 重新执行 mapping_test，覆盖 CHANX/CHANY/CHANZ、INC/DEC，比较保留 raw 坐标的象限过滤及 side-adjusted delta；两份真实图原有在线原生映射对照可追溯 |
| Duplicate mapping、missing cell | 重复相同 cell 仅计一次。两个新图的四次观察程序 CPU 完整结果另与 dense CPU 参考逐字节比较，并分别逐位置比较 delay 为 NaN 的缺失掩码 |
| Whole-pair、同桶 reopening、pending 迁移、stale、FP32 tie | 重新运行冻结 reference_test；1024 个逐波逻辑状态案例和 RN32 次序反转通过。新 H100 构建下的逐波状态尚无新增测量 |
| 多批输出 | 在 diffeq Hecate 上用本轮 batch dispatcher 与同规则 CPU 后端实际运行 Compact/Geometric × 4/8/16/40。八次逐批 ordinal 正好覆盖全部 40 个样本，完整数组和最终 map 通过。首个探针因映射 CPU 库仅提供 v2 入口失败；已保留失败记录并让分派器按所选模式检查入口。GPU 各档的正式样本与回读见下文 |
| Stock、路线和 STA | Hecate 的 fixed-rule map 与 Stock 摘要不同，L1 在该输入上相同。CPU 观察程序两臂均通过独立 Stock FULL/STA。Stock 日志在 Hecate 和 L1 分别报告 380 和 51243 个无扇入 CHANZ；程序继续并完成合法路线和 STA。这些图含无扇入资源，应在解释覆盖面时保留该条件 |

参考检查的二进制摘要、八条分批/摘要和架构绑定见 [验证记录](cross_arch_resource_20261201/)。

P2 两份图各有十次 GPU 正式运行。每次原生结果缓冲与 fixed-rule CPU 全数组逐字节相同，另逐格验证 missing mask；最终 map 一致。独立 Stock FULL 复核路由并重算 CPD 和线长，全部与对应 GPU 进程一致且最终 overuse 为零。[20 条逐次原始记录](results/p2-h100-1201-c-raw.zip)

P3 正式主表中的 120 个 GPU 进程均通过全样本输出摘要及最终 wire map 核对。逐批 ordinal 连续且合计 40，无重复或遗漏。每个进程的独立 Stock FULL、CPD、线长、路线摘要均与本次路由对应，最终 overuse 为零。BNN 的 CPD 均为 11.0943 ns，线长为 1537866；GEMM 的 CPD 均为 13.2667 ns，线长为 4091936–4092614。GEMM 的原始失败进程与第一次分配的三次计时单独归档。[正式核验清单](results/p3-bnn-gemm-complete/full_sta_and_measurements.csv) · [首个作业记录](results/p3-h100-1201-c-raw.zip) · [恢复作业记录](results/p3-gemm-1201-d-raw.zip)
