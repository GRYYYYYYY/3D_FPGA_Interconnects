"""Create the P7 tables from checked per-request records."""
from reduce import *
import itertools
PROFILES=['replay','sweep','burst1','burst2']
CONFIG=[('A','M2'),('B','M2'),('C','M1'),('C','M2'),('D','M1'),('D','M2')]
def md(cols,rows):
    return '\n'.join(['| '+' | '.join(map(str,cols))+' |','|'+'---|'*len(cols)]+['| '+' | '.join(map(str,row))+' |' for row in rows])+'\n'
def write(name,parts): (D/(name+'.md')).write_text('\n\n'.join(parts)+'\n')
def sub(rows,**keys):return [r for r in rows if all(r[k]==v for k,v in keys.items())]
def med(rows,k):return median([r[k] for r in rows])
def fmt(x,n=3):return f'{x:.{n}f}'
def ms(x):return fmt(1000*x,2)
def compare(rows,profile,left,right,metric):
    a=sub(rows,profile=profile,mode=left[0],arm=left[1]);b=sub(rows,profile=profile,mode=right[0],arm=right[1])
    return [med(sub(a,block=i),metric)/med(sub(b,block=i),metric) for i in range(5)]
def ratio_summary(vals):return f'{median(vals):.3f}× ({sum(v>1 for v in vals)}/5)'
def report(root):
    R,S,U=reduce(root);assert len(S)==120 and len(R)==720
    def groups():
        for profile in PROFILES:
            for m,a in CONFIG:yield profile,m,a,sub(R,profile=profile,mode=m,arm=a),sub(S,profile=profile,mode=m,arm=a)
    cpub=[]
    for f in sorted((root/'cpu').glob('*/*/native/receipt.json')):
        val=read(f);p=f.parent
        assert all(read(p/'check.json')['checks'].values()) and read(p/'readback/receipt.json')['cpd']==val['cpd']
        cpub.append(dict(case=p.parents[1].name,rep=p.parent.name,process_s=val['process_ns']*1e-9,construction_s=val['construction_ns']*1e-9))
    assert len(cpub)==20;tableout('cpu_controls.csv',cpub)
    totals=[];prefix=[];ws=[];oneshot=[]
    for pr in PROFILES:
        c=compare(S,pr,('A','M2'),('C','M2'),'makespan_s')
        b=compare(S,pr,('A','M2'),('B','M2'),'makespan_s')
        w=compare(S,pr,('B','M2'),('C','M2'),'makespan_s');ws.extend(w)
        totals.append([pr,ratio_summary(b),ratio_summary(c),ratio_summary(w),ratio_summary(compare(R,pr,('B','M2'),('C','M2'),'construction_or_load_s'))])
        for other in ('B','C'):
            kk=[]
            for i in range(5):
                ab=lambda mode: sorted(sub(R,block=i,profile=pr,mode=mode,arm='M2'),key=lambda u:u['id'])
                cold,warm=ab('A'),ab(other)
                faster=[max(z['finish_s'] for z in warm[:k])<max(z['finish_s'] for z in cold[:k]) for k in range(1,7)]
                kk.append(next((str(k) for k in range(1,7) if all(faster[k-1:])), '未达到'))
            prefix.append([pr,other,', '.join(kk)])
    for c in sorted(INPUT_CASES:=set(t['case'] for t in cpub)):
        cpu=sub(cpub,case=c);gpu=sub(R,case=c,mode='A',batch=8)
        oneshot.append([c,len(cpu),len(gpu),ms(med(cpu,'construction_s')),ms(med(gpu,'construction_or_load_s')),fmt(med(cpu,'process_s')),fmt(med(gpu,'process_s')),fmt(med(gpu,'handling_s'))])
    start_table=[]
    for m in 'ABCD':
        u=sub(U,mode=m)
        start_table.append([m,len(u),ms(med(u,'startup_s')),ms(med(u,'exec_to_main_s')),
            *[ms(med(u,k)) if m!='A' else '隐式首次调用' for k in ('driver_s','retain_s','runtime_attach_s')],ms(med(u,'workspace_init_s'))])
    write('COLD_VS_WARM_RESULTS',['# 冷进程、热 context 和 workspace',md(['请求表','A/B 会话','A/C 会话','B/C 会话','B/C 构建'],totals),
        '每行给出五个配对块比值的中位数及右侧更快的块数。会话取末次交付，构建取各会话六次原生计时的中位数。末次独立读回与持久服务退出另有原始时钟。',md(['服务','进程数','启动至就绪 ms','exec 至 main ms','cuInit ms','primary retain ms','runtime attach ms','池初始化 ms'],start_table),
        'A 的就绪时刻只表示 socket 可接入；随后首次 cudaMalloc 隐式承担 CUDA 首次使用。独立进程的创建与回收都计入 A 请求响应。',md(['请求表','相对 A','五个块首次持续领先的请求序号'],prefix),
        '摊销序号逐块比较相同前 k 个已完成响应的最晚交付时刻，要求从 k 到末项都领先。它依赖请求间隔、排队、路由和比较对象。',md(['输入','CPU n','A n','CPU 构建 ms','A 构建 ms','CPU 原生进程 s','A 原生进程 s','A 完整处理 s'],oneshot),
        '额外 CPU 组在同一 worker 上使用原生紧耦合的 M2 后端、8 个完整源与相同 FULL/STA 要求。GPU A 汇总相同输入 batch 8 的正式观测，含并发环境，CPU 对照为串行冷调用。上述比较限于这四个小图。[请求](per_request.csv) · [启动](startup.csv) · [CPU](cpu_controls.csv)'])
    latency=[]; resource=[]; cache=[];arms=[]; stages=[]
    for pr,m,a,r,s in groups():
        conf=m+'/'+a
        latency.append([pr,conf,fmt(med(s,'throughput_hz')),fmt(med(s,'first_latency_s')),fmt(med(r,'response_s')),fmt(quant([x['response_s'] for x in r],.95)),fmt(med(r,'queue_s')),fmt(med(r,'handling_s')),fmt(med(s,'makespan_s'))])
        resource.append([pr,conf,s[0]['reserved_MiB'],fmt(med(s,'active_MiB'),1),fmt(med(s,'sampled_device_peak_MiB'),0),fmt(med(s,'sampled_tree_RSS_MiB'),0),fmt(med(s,'sampled_gpu_util_pct'),1),fmt(100*med(s,'sampled_zero_fraction'),1),fmt(med(s,'sampled_zero_s')),fmt(med(s,'service_outside_request_s'))])
        miss=sub(r,hit=0)
        stages.append([pr,conf,*[ms(med(miss,k)) for k in ['graph_s','native_index_s','mapping_s','count_s','h2d_s','kernel_s','d2h_output_wall_s','final_s','construction_or_load_s']]])
        if m=='D':
            hit=sub(r,hit=1);cache.append([pr,a,f'{len(hit)}/{len(r)}',ms(med(hit,'cache_validate_s')),ms(med(hit,'map_read_s')),ms(med(hit,'construction_or_load_s')),ms(med(miss,'construction_or_load_s')),ms(med(miss,'cache_publish_s')),int(med(s,'cache_bytes')),ratio_summary(compare(S,pr,('C',a),('D',a),'makespan_s'))])
    gains=[]
    for pr in PROFILES:
        for m in 'CD':
            miss=sub(R,hit=0);comp=lambda met:compare(miss,pr,(m,'M1'),(m,'M2'),met)
            gain=comp('construction_or_load_s')
            if m=='C':gains.extend(gain)
            arms.append([pr,m,ratio_summary(comp('mapping_s')),ratio_summary(comp('count_s')),ratio_summary(gain),
                ratio_summary(compare(S,pr,(m,'M1'),(m,'M2'),'makespan_s'))])
    write('COMPACT_GEOMETRIC_SERVICE_COMPARISON',['# 长驻服务下的增量收益',md(['请求表','模式','源映射准备 M1/M2','精确计数 M1/M2','重建 M1/M2','完整会话 M1/M2'],arms),
        'M1 为 Compact，M2 为 Geometric。构建、映射和计数对照只用 cache miss；完整会话包含命中、等待、读图、布线等。每块先取请求中位数，表中为块间比值中位数及 M2 胜出的块数。',md(['请求表','模式','CSR','IPIN 索引','源映射','计数','H2D','kernel','输出 D2H','原生收尾','完整构建'],stages),
        '阶段单位为 ms，每格取该配置全部重建请求的中位数。不同阶段中位数不具可加性。保留负向块及所有输入和批次。[逐批 CUDA 测量](per_slice.csv) · [逐请求](per_request.csv)'])
    conc=[]
    for m,a in CONFIG:
        a1=sub(R,profile='burst1',mode=m,arm=a);a2=sub(R,profile='burst2',mode=m,arm=a)
        s1=sub(S,profile='burst1',mode=m,arm=a);s2=sub(S,profile='burst2',mode=m,arm=a)
        conc.append([m+'/'+a,fmt(med(s2,'throughput_hz')/med(s1,'throughput_hz')),fmt(quant([v['response_s'] for v in a2],.95)/quant([v['response_s'] for v in a1],.95)),fmt(med(a1,'queue_s')),fmt(med(a2,'queue_s'))])
    write('REQUEST_LATENCY_REPORT',['# 请求交付、排队与吞吐',md(['请求表','模式','请求/s','首请求 s','响应 P50 s','响应 P95 s','排队 P50 s','处理 P50 s','会话 s'],latency),
       '吞吐和首请求取五个独立会话中位数。响应从计划到达到完成校验，排队包括启动未就绪、派发迟滞和 CPU 客户槽等待。每行 30 次响应、仅五个独立会话，P95 为最近秩描述量；P99 的独立尾部样本不足。相同到达时刻的请求保留 manifest 接纳顺序。',md(['模式','双客户/单客户吞吐','双客户/单客户 P95','单客户排队 s','双客户排队 s'],conc),
       '这两张 burst 表只改变允许同时活跃的客户数。replay 复用研究进程间隔，sweep 使用真实跨架构顺序与预就绪队列。负载间请求组合也有差别。[会话记录](per_session.csv) · [请求时钟](per_request.csv)'])
    write('CACHE_VALIDATION',['# 合法 map 缓存与失效验证',md(['请求表','映射','命中/请求','命中校验 ms','文件反序列化 ms','含原生收尾读入 ms','缺失构建 ms','发布 ms','会话缓存 bytes','完整会话 C/D'],cache),
        '命中校验包含重新哈希 XML、RR 图、原始放置、网表、电路和样本身份，以及核实制品的两个摘要。cache_lock_s 单列等待。每个空缓存从独立会话自然填充。存储字节含元数据、样本 sidecar 和原生 wire map。',
        '键保守包含原生软件/服务/后端 SHA、配置和精度、批大小与映射方法。只有精确匹配且内容完好的条目可用于 VPR 原生 read。缺失时在完成原生 FULL、路线/输出/时序比对后以目录 rename 发布。锁粒度为注册输入，同一输入不同 batch 也串行，等待另计。命中会重新布线、序列化 map 并校验完整样本 sidecar。所有请求另用 Stock 读回路线和 STA。',
        f'提交前逐项变更键及破坏同长度制品，共 {len(read(D/"cache_preflight.json")["negative"])} 个拒绝测试通过。摘要不符的已存在条目会停止请求，保留失败；不会作为命中返回。命中率仅适用于给定序列。[拒绝测试](cache_preflight.json) · [键定义和验证](service_trial.py)'])
    counter=root/'counter/occupancy.csv';counter_text=counter.read_text(errors='replace') if counter.exists() else ''
    counter_lines=[l for l in counter_text.splitlines() if 'sm__warps_active' in l and 'ERR' not in l]
    hardware='代表性 expand kernel 的 Nsight Compute 计数器原始记录见 raw/worker.zip 中 counter/occupancy.csv。' if counter_lines else '本次未取得可用的 achieved SM occupancy 计数器。'+(' Nsight Compute 返回 ERR_NVGPUCTRPERM。' if 'ERR_NVGPUCTRPERM' in counter_text else ' 工具可用性及探测结果随 worker 档案保存。')
    terminal=read(D/'platform/terminal.json') if (D/'platform/terminal.json').exists() else {}
    stamps=terminal.get('timeline',{})
    span=(max(map(int,stamps.values()))-int(stamps['resource_prepared']))/1000 if 'resource_prepared' in stamps else None
    write('MEMORY_AND_CONCURRENCY_REPORT',['# 内存、并发与占用',md(['请求表','模式','固定 arena MiB','活跃上限 MiB','板卡峰值 MiB','主机 RSS MiB','GPU 利用率 %','零利用采样 %','零利用估计 s','服务窗口外 s'],resource),
       '每行取五个会话中位数。活跃空间为单服务单批最大跨度；并发 A 服务的实际设备用量另由板卡采样覆盖。单批跨度来自带对齐的实际设备分配布局并逐批与 manifest 比对；固定 arena 是代码请求量。板卡已用、进程树 RSS、GPU 利用率约每 100 ms 采一次。RSS 相加可能重复计共享页，峰值会漏掉瞬态，NVML 的利用率自带采样窗口。零利用估计秒数在会话首尾两个采样点之间按零阶保持积分，零利用采样比例估计设备空闲比例，短 kernel 的精确空闲时间无法由该采样重建。服务窗口外时间为交付时长扣去 GPU 服务处理各批次窗口的并集，含原生 CPU 和间隔。',
       hardware,'双客户共享单 arena 的服务按 socket 接纳顺序串行执行 GPU 批次，成功复用了不同尺寸及不同映射状态；它支持 CPU 工作重叠。真正同时执行两个可变搜索需要隔离工作区或分区，本轮未测并行 kernel 工作区。A 双客户允许两个独立 CUDA context。',
       f'本次单卡作业平台运行记录为 {terminal.get("running_time_ms","待结算")} ms；资源就绪至平台最后时间点为 {span} s，平台计费账单没有单独确认；terminal 状态另行核对。会话吞吐只使用请求窗口。[平台回执](platform/terminal.json) · [会话](per_session.csv)'])
    one=all(med(sub(cpub,case=c),'construction_s')<med(sub(R,case=c,mode='A',batch=8),'construction_or_load_s') for c in INPUT_CASES)
    gainwins=sum(x>1 for x in gains)
    wsprep=[x for pr in PROFILES for x in compare(R,pr,('B','M2'),('C','M2'),'construction_or_load_s')]
    dom=[x for pr in PROFILES for a in ('M1','M2') for x in compare(S,pr,('C',a),('D',a),'makespan_s')]
    decision=[['ONE_SHOT_GPU_NOT_BENEFICIAL','支持，限于四个合格小图' if one else '未普遍成立','同机 CPU 对照与冷 A 的原生构建时间见冷/热表。'],
        ['PERSISTENT_WORKSPACE_BENEFICIAL',f'构建 {sum(x>1 for x in wsprep)}/20 块受益',f'移除每批设备申请后，B/C 构建比中位数 {median(wsprep):.3f}×，完整会话 {sum(x>1 for x in ws)}/20 块受益。'],
        ['GEOMETRIC_INCREMENTAL_GAIN_PERSISTS',f'准备阶段成立，C 完整重建 {gainwins}/20 块受益',f'同请求序列的 C 构建比中位数 {median(gains):.3f}×。作用范围以各请求表的配对结果为准。'],
        ['LEGAL_MAP_CACHE_DOMINATES_REBUILD',f'整会话主导收益未成立，{sum(x>1 for x in dom)}/40 块受益',f'C/D 完整会话比中位数 {median(dom):.3f}×。原生读入节省与整图哈希及发布成本分列。'],
        ['INSUFFICIENT_REAL_WORKLOAD_EVIDENCE','成立','历史科研重建真实存在，独立客户队列、实际缓存命中和长空闲占卡分布仍缺失。'],
        ['SERVICE_DEPLOYMENT_NOT_JUSTIFIED','当前证据不足以支持预留专用常驻 H100','已验证的会话只覆盖 diffeq、四个小型图及至多两个并发原生客户。']]
    write('FINAL_SERVICE_DECISION',['# P7 服务研究判定',md(['判定','结果','解释'],decision),
       f'同一 H100 上完成 {len(S)} 个独立会话、{len(R)} 项完整原生请求，包含 {sum(x["hit"] for x in R)} 次合法命中和 {sum(1-x["hit"] for x in R)} 次 GPU 重建。每项与对应 Stock 的 map、最终 route 字节、关键路径和线长对照，并获独立 FULL/STA。重建端逐样本逐字节比对 fixed-rule 数组与 missing mask；命中端核实等价样本 sidecar 并经原生读入与收尾。另有 20 次同机 CPU 冷对照。全程保留所有配对，实验中没有生产请求到达数据。',
       '最关键的外部证据是多设计用户在同一工作流的连续到达记录，能重建每个请求的合法缓存身份并覆盖真实空闲期。当前研究只支持在给定负载下评价机制与资源交换；是否值得长期预留取决于这些到达、成本和可复用条件。',
       '[请求来源](REAL_WORKLOAD_MANIFEST.md) · [冷启动与摊销](COLD_VS_WARM_RESULTS.md) · [映射对照](COMPACT_GEOMETRIC_SERVICE_COMPARISON.md) · [缓存](CACHE_VALIDATION.md) · [延迟](REQUEST_LATENCY_REPORT.md) · [资源](MEMORY_AND_CONCURRENCY_REPORT.md)'])
if __name__=='__main__':report(D/'runs'/sys.argv[1])
