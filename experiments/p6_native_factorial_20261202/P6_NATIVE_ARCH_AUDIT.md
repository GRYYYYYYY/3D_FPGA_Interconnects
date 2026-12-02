# 原生架构候选审计

输入固定为 VTR diffeq。源自研究提交 573bddc557d8d1de7b5c2bc22b1e0f2c98f38c56。对比 XML、实际 VPR 图生成器和冻结观察程序的原生 select_wire_samples。选择依据在测量前确定。

| 原生候选 | 段与平面布线 | 本轮用途 |
|---|---|---|
| VTR timing/k6_N10_40nm | L4，Wilton，IO/CLB | P5 证明放大网格可以增加 IPIN 并维持八源，但网格和放置也变化；与多段母架构直接拼表还会引入 tile 与工艺差异。 |
| VTR COFFE 22 nm | 正频率 L4/L16，自定义交换块 | 选作唯一母架构。使用原生多段交换规则、引脚和逻辑定义构造四个可读 XML，单次生成真实 RRG。 |
| VTR Hecate 2D | 正频率 L4/L16，自定义交换块 | 具备同类多段候选条件。作为不同工艺与器件定义的外部候选保留，没有拼入主矩阵。 |

在母架构自动布局的 tile 排布规则上固定 24×24 网格。先在完整资源、多段配置 D 上用 seed 1 和 bounding-box 原生放置。把全部 183 个 block 的真实坐标、subtile、layer 交给 VPR 的 fix_clusters，另外三格原生重新 pack/place。文件仍携带各自真正的 packed-netlist/architecture digest；所有实际放置记录逐字节相同。

低 IPIN 配置将参考放置未使用且 (x+y) 为偶数的单格 CLB 站点以原生 single layout 规则置 EMPTY。高 IPIN 保留母架构完整布局。tile/pin 类型定义没有改变，但逻辑资源容量、接入与引出边、目标坐标可达性都可能改变。低源配置移除 L16 及明确依赖 L16 的交换规则；保留 L4 的电气、开关、CB/SB 定义和分配规则。高源配置保留 L4/L16。四格总通道宽均为 300，层数为 1，垂直通道数为 0。

原生枚举逐层、逐段、逐方向选取合法 RR 起始节点，参考位置取决于最长活动段。每格均完整使用该实现的输出。即使保持相同 placement 和 pin 位置，替换活动段族也会改变轨道分配、源方向/位置、通道互联和 native map 的段维度。观察到的源数差异本身不能提供单变量因果识别。

[厂商 XML 标识和组件摘要](candidate_audit.json) · [生成实现](design.py) · [选定的空闲坐标](vacant_sites.json) · [全部物理控制摘要](graph_controls.json)

另为 k6_N10（K）与 Hecate 2D（H）在同样 24×24、W=300 的原生布局上完成 pack/place、建图、Stock 和两种 mapping 资格及五对独立冷 CPU 构建。K 实际枚举 8 源、21,252 个 IPIN；H 枚举 16 源、26,180 个 IPIN。它们具有各自独立的放置 payload、tile 定义和交换块，故仅作候选验证。VTR 源码锚点为 0b912334fdd83bb754b302146ac0d1ec9edc9a0e。[候选图统计](external_native_candidates.csv) · [独立 CPU 配对记录](external_cpu_processes.csv)
