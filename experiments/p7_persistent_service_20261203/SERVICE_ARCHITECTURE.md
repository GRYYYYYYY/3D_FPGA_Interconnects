# P7 服务边界与复现

VPR 每次从固化的放置、网表和原生 RR 图启动。客户进程转换图、构造 Compact 表或 Geometric 描述符并按完整源顺序分批。Unix socket 将图、映射和源发给同机 CUDA 服务。服务按连接顺序独占当前工作区，执行精确计数、分配或划分空间、H2D、相同的 frontier kernel、D2H 和解码。VPR 合并整对 FP32 成本，完成原生 map、布线和 STA。每次路由使用私有输出和网表副本。

| 模式 | 生命周期 | 请求处理 |
|---|---|---|
| A | 每请求创建 VPR 和 CUDA 服务，返回前释放服务 | 首次 cudaMalloc 包含 CUDA 隐式首次使用 |
| B | 会话预热一个 CUDA context，逐批申请和释放空间 | 请求重建完整映射、执行搜索 |
| C | 会话预热 context 并预留 64 MiB | 单服务串行借用同一 arena，重新生成数据、计数和搜索 |
| D | 同 C，每会话从空缓存启动 | 缺失时执行 C 并校验后发布；命中时验证输入与制品、使用 VPR 原生读入 map 并重新布线 |

实验固定八个 CPU 核的亲和性。burst2 最多有两个 VPR 客户同时运行；C/D 在 GPU 上串行处理每个批次，CPU 准备和路由允许重叠；A 可同时创建两个独立 context。会话之间重新创建进程、workspace 和缓存。模式 A、B 使用 Geometric；C、D 具有两组配对映射。block 内固定随机交错，四种请求表各自重复五个独立会话。

会话计时自第一个请求的计划到达开始，包括启动、排队及最后请求交付。独立 Stock 回读在计时结束后逐项执行。请求时钟包含 VPR 启动、路由、输出及正确性校验。输入已在研究文件系统，使用热文件缓存；没有模拟网络客户端、远程上传或落盘耐久性。缓存身份以内容为准，软件在 worker 注册时绑定；D 每次重新哈希输入。按注册输入分配互斥锁，覆盖查条目、布线校验和发布；同一输入不同 batch 也会串行等待，目录 rename 后其他请求才可读取。

原生构建与缓存读回共享 VPR 计时上下文，列名 construction_or_load_s 按 hit 区分。graph_s 计 CSR 转换，native_index_s 计原生索引阶段，mapping_s 计 MECH_HOST.source_map_s；backend_prepare_s 单列后端准备；精确计数位于服务端。本地 CUDA events 给出 H2D 和 kernel 执行区间；最终输出 D2H 用同步拷贝墙钟，搜索内控制拷贝归在搜索内。重建时 final_s 合计 native group write/fill 和 post-wire；命中时 final_s 为原生 map 读函数总耗时扣去反序列化。分量包含嵌套计时，完整计时单独采集。

复现时先在同一共享工作区恢复 P4–P6 的冻结依赖。依次运行 python3 sources.py、python3 inventory.py、python3 build.py 和 python3 preflight.py。GPU 内运行 bash worker.sh 加唯一尝试名。sources.py 将历史配置解析成请求表，build.py 在冻结源码上加请求号和时间戳。worker.sh 重编 sm_90 服务。service_trial.py 输出每次调用的命令、语义环境、独立结果、服务端日志和单调时钟。归档分析使用 reduce.py 和 report.py。

服务沿用 P5 的本地受信客户协议，每批至多 8 个源、最多 100,000 个 RR 节点、2,000,000 条边，输出每源至多 4,096 个 cell。这些是本实现的准入范围。正式输入以只读注册文件提供，要求从验键到 VPR 完成期间内容固定；缓存采用会话私有目录与进程内锁，评价范围限于单机、单服务、同一研究账户。不同进程崩溃后的恢复和跨主机缓存一致性未实测。

离线检查执行 python3 verify.py，重算 SHA256、索引内所有对象摘要并将 720 项请求逐项对到 Stock 制品和独立读回。可用可选参数 --unpack-worker 加一个尚不存在的目录恢复逐会话文件。raw/ 中每份 ZIP 的 index.json 把逻辑路径对应到 sha256/ 内的原始文件内容；qualified-inputs 保存图、放置、网表、电路、完整样本参考和 Stock 制品。重新计算统计时先运行 report.py，随后运行 interpretation.py。binary_binding.json 中 ldd 为 CPU 预检环境，worker 的软件 SHA、GPU UUID 和驱动版本位于 worker 档案的 environment.json。
