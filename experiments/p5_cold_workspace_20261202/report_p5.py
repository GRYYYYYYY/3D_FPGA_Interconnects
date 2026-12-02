from inputs import *
from evidence import table
from statistics import median
rows=table(P/'processes.csv');sessions=table(P/'sessions.csv');pairs=table(P/'pairs.csv')
formal=[r for r in rows if r['group']=='formal'];primary=[r for r in formal if r['primary']=='1']
setups=[r for r in sessions if r['group']=='formal']
def pick(rows,**criteria):
    return [r for r in rows if all(r[k]==str(v) for k,v in criteria.items())]
def ms(rows,key):return 1000*median(float(r[key]) for r in rows)
def save_report(name,lines):(P/(name+'.md')).write_text('\n'.join(lines)+'\n')
def mode_table(keys):
    lines=[]
    for mode in ('direct','A','B','C','D'):
        r=pick(primary,mode=mode)
        cells=['%.3f'%ms(r,k) if r[0].get(k) else '—' for k in keys]
        lines.append('| '+' | '.join([mode]+cells)+' |')
    return lines
B=pick(primary,mode='B');A=pick(primary,mode='A');C=pick(primary,mode='C');Dg=pick(primary,mode='D')
warm=pick(setups,mode='B');pools=[s for s in setups if s['mode'] in ('C','D')]
cold=['# P5 冷启动成本分解','',
'同一 H100、CUDA 12.8、同一 FP32 pair-wave frontier。每个输入和映射有五个独立配对块；下表合并 X/Y 与两种映射，每个模式有 20 个主观测。单位为毫秒，各列为逐次中位数。C/D 使用每个独立服务进程的第二次完整构建。破折号表示直接生产库没有该项探针。','',
'| 模式 | Lookahead Construction Time | 原生 End-to-End Process Time | VPR 启动至构造器 | 首个 malloc | 后续 malloc 合计 | 普通 free 合计 | H2D wall | H2D event | kernel events | 搜索 wall | 读回解码 |',
'|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
cold+=mode_table(['construction_s','native_process_s','native_startup_s','first_s','later_s','free_s','h2d_wall_s','h2d_event_s','kernel_event_s','resident_s','decode_s'])
cold+=['','direct 是同 worker 上用冻结 GPU 库、原生进程内调用得到的完整冷构建对照。A 的 VPR 和 GPU 服务均为新进程，服务在首次请求前未显式调用 CUDA。B 在原生计时前依次执行下列 API，未预留构建空间。C/D 另行预留同等上限的空间。A–D 均走相同本机 Unix socket、重新生成并发送全部输入。各模式原生计时范围及重建逻辑一致。','',
'| B 预热步骤 | 中位耗时 ms |','|---|---:|']
for label,key in [('GPU 服务进程 launch 至 main','service_process_start_s'),('cuInit','driver_s'),('设备和 context 状态查询','inspect_s'),('首次 cuDevicePrimaryCtxRetain','retain_s'),('cuCtxSetCurrent','bind_s'),('已绑定 context 后 cudaFree(nullptr)','runtime_attach_s'),('服务启动至可接收请求（含以上步骤）','service_ready_s')]:
    cold.append(f'| {label} | {ms(warm,key):.4f} |')
cold+=['',f"20/20 个 B 服务在 retain 前 primary context 均为 inactive。冷首分配中位数 {ms(A,'first_s'):.1f} ms，预热后 {ms(B,'first_s'):.3f} ms。cuInit 墙钟包含驱动内部启动；首次 retain 包含创建及驱动管理；cudaFree(nullptr) 测量已有 context 的 runtime 首次接入。没有可比的、完全独立于驱动和 context 的冷 cudart 初始化时间。不同进程的中位数不可相减来精确还原 A 内部调用树。",
'', 'CUDA events 对每个 H2D 和每次 init/expand/commit/confirm/advance 发射单独记录起止，结束事件同步后读取。kernel 列为这些同流区间之和，包含可能的流空隙及探针效应；不等同于硬件活跃周期。搜索墙钟另含每波完成检查、标志 memset、D2H、同步和发射。H2D 墙钟为同步复制调用，不等于设备 DRAM 流量。读回解码、原生 merge、原生最后填表另记。CUDA 内部 module lazy load 和 API 内部子阶段未单独测量。','',
'End-to-End Process Time 是每个原生 VPR 子进程启动至退出。服务的创建、预热、池设置与退出单独计时；sessions.csv 的 session_wall_s 从启动服务之前计到服务结束及所有原生进程返回，含输入预读、输出核验与编排，不含随后独立 FULL/STA。原生子进程中的请求包括序列化、重新分配主机接收数组和本机传输。单独的 V3 构建时钟不包含进程外预热。','',
'[每次原生进程及阶段](processes.csv) · [各次 CUDA 调用组](slices.csv) · [服务设置和完整会话时间](sessions.csv) · [真实冷构建的前序归档](../controlled_ipin_access_density_20261202/FINAL_IPIN_DENSITY_STUDY.md)']
save_report('P5_COLD_START_BREAKDOWN',cold)
workspace=['# 重复构建与持久设备 workspace','',
'每个 C 服务连续运行 X→X 或 Y→Y。每个 D 服务连续运行 Y→X 或 X→Y。每次由新的 VPR 进程按原生完整样本重新转换图、生成映射、计数、执行 H2D 和搜索、重建完整输出并完成路由。复用项是同一服务拥有的 CUDA context 与固定容量设备内存。每个序列均保存两次独立输出及路由。','',
'| 模式 | 输入 | 构建 1 中位 ms | 构建 2 中位 ms | 双构建完整会话中位 ms |','|---|---|---:|---:|---:|']
for mode in ('C','D'):
 for case in ('X','Y'):
    r=pick(formal,mode=mode,target=case)
    workspace.append(f"| {mode} | {r[0]['case']}→{case} | {ms(pick(r,ordinal='0'),'construction_s'):.3f} | {ms(pick(r,ordinal='1'),'construction_s'):.3f} | {ms(pick(setups,mode=mode,target=case),'session_wall_s'):.1f} |")
workspace+=['',f"40 个 C/D 独立服务各建一个显式 CUDA 内存池，预留 64 MiB 连续 arena。池创建中位 {ms(pools,'create_s'):.3f} ms，cudaMallocFromPoolAsync 加同步 {ms(pools,'reserve_sync_s'):.3f} ms，最终异步归还加同步 {ms(pools,'free_sync_s'):.3f} ms，销毁池 {ms(pools,'destroy_s'):.3f} ms。每次使用相同 256 字节对齐和 64 MiB 容量边界，每次调用从偏移零重新布局。A/B 受相同容量上限约束，按请求独立 malloc/free。C/D 请求中没有调用 cudaMalloc；API 内部池账本时间未单独暴露。",
'',f"相同后端通道下 B 构建中位 {ms(B,'construction_s'):.2f} ms，C 第二次 {ms(C,'construction_s'):.2f} ms，D 第二次 {ms(Dg,'construction_s'):.2f} ms。B 与 C 首次均在显式 context 预热后进入首次搜索；C 第二次还受服务主机分配器、已加载模块等复用影响。两次会话只支持短序列结论，未测长服务吞吐或多客户并行。主机编排仍为每次启动 VPR，不能把单次热构建耗时直接解释成整个工作流收益。",
'','[服务生命周期](sessions.csv) · [原始进程和服务日志](raw/h100-a.zip)']
save_report('P5_PERSISTENT_WORKSPACE_RESULTS',workspace)
comparison=['# Compact 与 Geometric 配对','',
'各行用同一模式、同一目标图、同一块的 Compact 耗时除以 Geometric 耗时。C/D 均比较第二次构建。每行五对，胜场表示 Geometric 更快；最后两列为主机映射准备时间和 H2D 字节的 Compact 减 Geometric 配对差值中位数。','',
'| 模式 | 输入 | 构建中位比 [最小, 最大] | 胜场 | 完整原生进程中位比 | 映射准备差 ms | H2D 差 B |','|---|---|---:|---:|---:|---:|---:|']
for mode in ('direct','A','B','C','D'):
 for case in ('X','Y'):
    ps=pick(pairs,case=case,mode=mode)
    v=[float(p['construction_ratio']) for p in ps]
    comparison.append(f"| {mode} | {case} | {median(v):.3f} [{min(v):.3f}, {max(v):.3f}] | {sum(x>1 for x in v)}/5 | {median(float(p['process_ratio']) for p in ps):.3f} | {ms(ps,'mapping_saved_s'):.3f} | {ps[0]['h2d_saved_bytes']} |")
comparison+=['','X/Y 均有八个原生源；H2D 差异等于 4×8×IPIN 数减去 20×IPIN 数和 28×8 字节。两种格式均重复传输共享图、重新构造源到目标的表示；全批 H2D 差值可预测。构建比同时受到冷启动、主机传输和原生 finalization 影响。每格五个块的范围保留在表中，不用热测量替换直接冷构建。','',
'[50 个独立配对](pairs.csv) · [完整原始时间](processes.csv)']
save_report('P5_COMPACT_GEOMETRIC_COMPARISON',comparison)
