# 正确性覆盖和证据等级

| 检查 | 已有可定位证据 | 尚未覆盖 |
|---|---|---|
| CHANX、CHANY、CHANZ，INC/DEC、边界、象限、目标层 | 旧 mapping_test.cpp 的定向例；小图测试与原生 qual 中对每一 source-node 的 LA_CHECK_MAPPING；samples.json 的原序源字段、reached_layers.json 的各层结果 | 合法三层图；不能从两层推出三层 |
| 重复 cell、缺失/不可达目标 | mapping_test.cpp 对同一 cell 的只计一次与参考，reference_test.cpp 的缺失哨兵与无效边前缀；完整 CPU 样本数组含缺失位置 | 新架构仍需独立 CPU 输出 |
| 同桶重开、pending 迁移、过期项、等 delay tie、整对归并 | reference.hpp/reference_test.cpp 的规范状态差分与定向图；check_device_waves.hpp、旧 dense_mapped_build/device_tests.txt | 新 GPU 资格须绑定本轮运行的库 |
| 原序归并和最终化 | 每个资格样本按 native source ordinal 对齐，独立比对最终 map 摘要；归并时保持原生组/ordinal | 不能把合并后 map 身份当成样本检查 |
| 不同在途数 | 旧 BNN General/Geometric 的 4、16、40 资格，与完整 CPU 样本和 map 相符 | Compact 的多批身份与 1/2/8 配置 |

1. 固定规则 CPU/GPU 等价由完整有序样本和最终 map 验证。B3 历史资格只有 BNN；其他输入须独立通过。
2. 原生 Stock 等价仅在满足原生访问、并列处理和有序写入条件的 STRICT 调度核对 Stock map 时成立。固定 FP32 波次没有普遍 Stock 字节身份主张。
3. 路线合法性使用独立 Stock FULL，绑定 route 摘要与零 overuse。102 次冻结正式观测均有回读。
4. 下游 STA 核对独立回读的 CPD 和线长，对 Stock 的 +5% 是质量界。通过质量界和字节等价是不同的要求。

新 CPU 探针的 ABI 选择失败和恢复记录见 audit/CPU_PROBE.md。当前为证据审计矩阵；新的 GPU 配置只在取得对应资格、正式路由和独立 FULL/STA 后登记。

## P1 实测覆盖

五个输入各通过四臂有序 sample-array 和 native map 资格；正式 100 个进程及 15 个生产库交叉进程均通过原生 FULL 和独立 Stock FULL/STA。每条路线摘要、独立 CPD 和线长见 [逐路线核验](results/p1-1201-b/full_sta.csv)。与各自历史 Stock 三次中位数比较，CPD 变化均为 0%，线长变化范围为 −0.094% 至 +0.153%。固定规则样本与 map 一致，重复路由仍可产生不同线长。Stock map 一致性须另行证明。

P2 的两个 diffeq 架构各有 Stock、规范 CPU、Compact、Geometric 四个资格进程和十个正式进程。28 条路线均通过独立 FULL/STA 和最终零 overuse。Compact/Geometric 的有序样本及最终 map 在两图均与规范参考相同。Hecate 上 Stock map 与规范 map 的 SHA 不同，L1 上两者 SHA 相同。实例上的相等仅描述该输入。逐条摘要和 readback 位于 [P2 原始记录](results/p2-cpu/raw.zip)。
