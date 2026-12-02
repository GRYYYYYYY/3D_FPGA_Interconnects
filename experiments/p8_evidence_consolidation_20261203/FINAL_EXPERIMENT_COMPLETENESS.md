# 最终实验完成度

| 工作项 | 已达到的可核验交付 | 仍受限的判断 |
|---|---|---|
| A 历次审计 | 完整提交链、工作树与远端、冻结稿、输入/库摘要、原始 ZIP、恢复、FULL/STA 和分配/H2D 复核；逐项主张分级 | GPU 终态和平台运行秒数可复核，现金账单未取得。[全局矩阵](P8_GLOBAL_EVIDENCE_AUDIT.md) |
| B 工作负载真实性 | 对 720 项逐条标注来源、图/XML 切换、重复、到达、命中；另核验 16 份真实科研探索清单、6 个 P5 时钟与 6 项 Fc 顺序 | 独立用户实时到达 0 项，360 项来自两种合成 burst，另 180 项 sweep 的同时就绪条件为合成。[工作负载审计](P8_REAL_WORKLOAD_ASSESSMENT.md) |
| C 部署经济性 | 五种执行方式的成本来源、实测会话开销、两种盈亏平衡准则，81 组间隔/命中/空闲情景 | 以单客户小图估计，CPU 封装、按需供给和长空闲明确作假设；无专卡部署承诺。[经济性](P8_SERVICE_ECONOMICS.md) |
| D 表示消融 | Dense→Compact 与 Compact→Geometric 分开，跨图、后端、batch、冷/热、计数与原生收尾拆解 | 普遍完整流程加速、独立密度因果和唯一阈值缺少支持。[几何审计](P8_GEOMETRIC_CONTRIBUTION_AUDIT.md) |
| E 正确性 | P6 C/D 两次 CPU 原生诊断，追到逐源同 IPIN 标签，逐位重建四张 map；49 项差异逐项分类，两条前驱证据核验 RN32 加数和次序 | 没有为全部事件建立唯一历史前驱；H 未作同级诊断，三层非法输入保留失败。[正确性审计](P8_CORRECTNESS_OPEN_ISSUES.md) |
| F 论文范围 | 三个候选按独立贡献、证据、泛化、交付时间、复现及风险比较，唯一主线 A | 服务与 cache 归入辅助系统证据。[方向决定](P8_FINAL_RESEARCH_SCOPE.md) |

**软件研究状态为 READY_WITH_NARROWED_CLAIMS。** 现有材料足以在明确边界内重构正式稿。P8 无 GPU 分配，新增 CPU 进程均已结束。P1–P7 原始数据及冻结论文受保护，FPGA 维持用户暂停。审计不依赖对硬件监督器的实时探测。

在共享工作区内，audit.py 核验历史归档，provenance_check.py 核验来源，economics.py 重算分类与模型。trace_stock.py 在独立 build 和全新 scratch 中采集 CPU 事件，compare_trace.py 重建地图，path_probe.py 复算两例路径；诊断程序使用历史准备好的源码与构建依赖。cpu_diagnostic.zip 保留本轮事件及原生回读，SHA256SUMS 覆盖交付文件。
