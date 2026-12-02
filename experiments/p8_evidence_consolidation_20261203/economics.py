"""Reclassify all measured requests; model serial delivery and reservation in seconds."""
from audit import D,P7,read,rows,dump
from statistics import median
import csv,itertools
def write(name,data):
    with (D/name).open('w') as f:
        w=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n');w.writeheader();w.writerows(data)
def tab(cols,data):return '\n'.join(['| '+' | '.join(cols)+' |','|'+'---|'*len(cols)]+['| '+' | '.join(map(str,x))+' |' for x in data])
def select(rs,**where):return [r for r in rs if all(r[k]==v for k,v in where.items())]
def med(rs,k):return median(float(r[k]) for r in rs)
R,S,U=[rows(P7/n) for n in ('per_request.csv','per_session.csv','startup.csv')]
Q=read(P7/'requests.json');out=[]
for r in R:
    prof=r['profile'];i=int(r['id'])-1;q=Q[prof][i];assert q['case']==r['case']
    old=Q[prof][:i];prev=old[-1] if old else None
    out.append(dict(block=r['block'],mode=r['mode'],arm=r['arm'],profile=prof,id=i+1,case=r['case'],origin=q['origin'],
        architecture=q['architecture'],rr_graph=q['rr_graph'],placement=q['placement'],batch=q['batch'],
        repeat_xml=int(any(x['architecture']==q['architecture'] for x in old)),repeat_input=int(any(x['case']==q['case'] for x in old)),
        xml_transition='first' if not prev else 'same' if prev['architecture']==q['architecture'] else 'changed',
        graph_transition='first' if not prev else 'same' if prev['rr_graph']==q['rr_graph'] else 'changed',
        arrival_offset_s=q['arrival_ns']/1e9,same_time_peers=sum(x['arrival_ns']==q['arrival_ns'] for x in Q[prof])-1,
        historical_process_clock=q.get('historical_dispatch_ns'),historical_order=int(prof in ('replay','sweep')),external_arrival_known=0,
        cache_hit=int(r['hit']),gpu_rebuild=1-int(r['hit'])))
assert len(out)==720 and sum(r['cache_hit'] for r in out)==110
write('request_provenance.csv',out)
counts=[]
for profile in Q:
    g=select(out,profile=profile);counts.append([profile,len(g),sum(r['repeat_xml'] for r in g),sum(r['repeat_input'] for r in g),sum(r['xml_transition']=='changed' for r in g),sum(r['graph_transition']=='changed' for r in g),sum(r['same_time_peers']>0 for r in g),sum(r['cache_hit'] for r in g),sum(r['gpu_rebuild'] for r in g)])
(D/'P8_REAL_WORKLOAD_ASSESSMENT.md').write_text('''# 请求真实性与外部适用范围

720 项都是 P7 实际执行的研究请求。原始来源中有真实历史科研作业，720 项中独立设计用户的现场请求为 **0**。下表的重复均按同一会话内先前出现过计算；切换以紧前项为准。缓存命中、输入重复与 GPU 重建是不同维度。

'''+tab(['请求表','项数','重复 XML','重复完整输入¹','切换 XML','切换 RR 图','同一到达时刻有同伴','合法命中','GPU 重建'],counts)+'''

¹ 完整输入指相同电路、图、放置、路由配置和样本，不计批大小；合法键还包括批大小、映射和软件语义。

- replay 取 P5 首六次真实 VPR 进程发起时刻和输入顺序 X,Y,X,X,Y,X。每个模式和块重新执行。已知的是历史研究进程发起间隔，客户到达间隔未知。X/Y 同 XML，图与 placement 不同。
- sweep 取历史 Fc 研究前六项的真实输入和批序 I0,I0,I0,I0,I0,I3。相对到达时刻全部置零，是历史顺序配合合成同时就绪条件。
- burst1/2 的 X,Z,Y,X,Y,Z 顺序、到达和载荷组合为压力测试。只有部分请求同时就绪；两张表只改变最多活跃客户数。四张表共有 24 个请求位置，每表六项，每项被六种配置和五个块使用。不能把 720 当作 720 个独立设计用户样本。
- 另有 16 个真实架构探索作业（两个电路、八个 Z 架构），有进程创建时间和建图调用。历史命令关闭文件摘要检查，缺逐项合格的 Stock map。这 16 项只证明科研工作流中确有重建，与正式 720 项无重叠计数。

四份正式输入均为 diffeq。外部证据缺少真实租户到达、长空闲、跨设计键重复率和线上缓存策略。无法从实验顺序估计上述分布。[720 项逐条标签](request_provenance.csv) · [原始请求表](../p7_persistent_service_20261203/requests.json) · [历史 sweep 清单](../p7_persistent_service_20261203/research_sweep_inventory.json)
''')
# Calibrate on X, batch 8, one client. Keep the original cold startup inside A handling.
v=select(R,profile='replay',case='X',arm='M2')
def rmode(m):return select(v,mode=m)
param={}
for m in 'ABCD':
    data=rmode(m);ss=select(S,profile='replay',mode=m,arm='M2')
    param[m]=dict(start=0 if m=='A' else med(select(U,profile='replay',mode=m,arm='M2'),'startup_s'),
                  first=med(select(data,id='1'),'handling_s'),tail=med(ss,'shutdown_tail_s'),
                  next=med([r for r in data if r['id']!='1'],'handling_s') if m!='D' else med(select(data,hit='0'),'handling_s'),
                  hit=med(select(data,hit='1'),'handling_s') if m=='D' else None)
cpu=med(select(rows(P7/'cpu_controls.csv'),case='X'),'process_s')
over=median(float(r['handling_s'])-float(r['process_s']) for r in rmode('C'))
param['CPU']=dict(start=0,first=cpu+over,next=cpu+over,hit=None,tail=0)
dump('service_model_inputs.json',dict(seconds=param,cpu_native_s=cpu,assumed_cpu_external_wrapper_s=over,calibration='replay, X, batch=8, M2, one client; independent-session medians'))
gaps=[(b['arrival_ns']-a['arrival_ns'])*1e-9 for a,b in zip(Q['replay'],Q['replay'][1:])]
def model(m,n,gap,h,idle):
    p=param[m];a=p['first'];v=p['next'] if m!='D' else (1-h)*p['next']+h*p['hit']
    f=p['start']+a
    if n>1:f=max(f+(n-1)*v,gap+(n-1)*v,(n-1)*gap+v)
    lifetime=f+p['tail'];busy=a+(n-1)*v
    held=busy if m in ('A','CPU') else lifetime+idle
    return lifetime,f,held
cases=[];samples=[];active=range(1,513)
for gap,h,idle in itertools.product((0,median(gaps),max(gaps)),(0,.5,1),(0,60,3600)):
    for m in ('B','C','D'):
        def thresholds(i):
            good=[model(m,n,gap,h,idle)[i]<model('A',n,gap,h,idle)[i] for n in active]
            return next((k+1 for k in range(len(good)) if good[k] and all(good[k:])),None)
        a6=model('A',6,gap,h,idle);t6=model(m,6,gap,h,idle);c6=model('CPU',6,gap,h,idle)
        cases.append(dict(mode=m,interval_s=gap,h_after_first=h,idle_tail_s=idle,lifetime_break_even_N=thresholds(0),reservation_break_even_N=thresholds(2),
            n6_response_last_s=t6[1],n6_lifetime_s=t6[0],n6_gpu_s=t6[2],n6_cold_gpu_s=a6[2],n6_cpu_active_s=c6[2],
            n6_gpu_to_cpu_rate_ceiling=c6[2]/t6[2]))
write('break_even_sensitivity.csv',cases)
actual=[]
for p in Q:
    for m in 'ABCD':
        g=select(S,profile=p,mode=m,arm='M2');r=select(R,profile=p,mode=m,arm='M2')
        actual.append([p,m,*[f'{med(g,k):.3f}' for k in ('makespan_s','lifetime_s','sampled_zero_s')],f"{med(r,'queue_s'):.3f}",f"{med(g,'sampled_tree_RSS_MiB'):.0f}",f"{med(g,'sampled_device_peak_MiB'):.0f}"])
sens=[]
for x in cases:
    if x['mode'] in ('C','D') and (x['idle_tail_s']==0 or x['interval_s']==0 and x['h_after_first'] in (0,1)) and (x['mode']=='D' or x['h_after_first']==0):
        sens.append([x['mode'],f"{x['interval_s']:.3f}",x['h_after_first'],x['idle_tail_s'],x['lifetime_break_even_N'] or '>512',x['reservation_break_even_N'] or '>512',f"{x['n6_gpu_to_cpu_rate_ceiling']:.3f}"])
(D/'P8_SERVICE_ECONOMICS.md').write_text('''# 完整交付与预留成本

P7 直接测量的是同一台 H100 上的六请求会话；实际作业从资源就绪至结束为 1,127 s，平台运行 1,117 s。作业包含读回和探针。各模式共享该分配，不能把整张账单分摊成实测的逐模式费用。下表固定 Geometric，各格为五会话中位数，排队为逐请求中位数。

'''+tab(['序列','模式','末次交付 s','含退出 s','零利用估计 s','等待 s','RSS 峰 MiB','板卡峰 MiB'],actual)+'''

每个 worker 分配十核，实验亲和性为八核；RSS 是进程树采样和，板卡峰与零利用时间来自约 100 ms 采样。C/D 请求预留 64 MiB arena，样本与图决定活跃字节。A/B 逐批申请空间。独立 FULL/STA 在各模式交付计时后执行。P7 D 的各配置命中校验中位为 25.09–36.70 ms，原生含收尾读入仅 2.87–4.14 ms。缓存发布中位 2.18–2.47 ms，已计入 miss 处理。P7 C 的 Geometric 启动至就绪与 D 同协议；汇总 C 的启动中位为 555.03 ms，其中池初始化中位为 7.78 ms。缓存命中仍执行身份验证、加载、原生收尾、布线和结果检查。窗口内等待、GPU 空闲和 kernel 是嵌套区间，不额外加至生命周期。CPU 原生冷进程在四个输入上均快于 A；缺同队列 CPU 服务、独立 CPU 计费及 CPU 利用率实测。硬件计数器拒绝了 achieved SM occupancy 采集。

## 单客户盈亏平衡模型

使用 X、batch 8 的 P7 逐请求完整处理墙钟。首项为冷缓存。令 S 为就绪成本，a 为首请求处理，v 为后续处理，E 为退出。D 的 v 取 (1−h)×miss+h×hit，h 是首项后的假设命中率。A 的逐请求处理含各自启动和退出。完全相同 X 且缓存无驱逐时，首项之后 h=1。h<1 描述含不同合法键、成本按 X 近似的请求，或条目被驱逐的情景；P7 没有实测驱逐。D 的 X 缺失只在首项实际出现，将其用于后续缺失是模型假设。合成混合比例代表平均服务需求，不预测随机队列尾部。

'''+tab(['模式','S s','a s','后续或 miss s','hit s','E s'],[[m,*[f"{p[k]:.4f}" if p[k] is not None else '—' for k in ('start','first','next','hit','tail')]] for m,p in param.items()])+f'''

CPU 采用同机 X 的五次冷原生进程中位 {cpu:.4f} s，加上从 C 借用的封装/检查差值 {over:.4f} s（假设）。模型从计划到达开始，以 F₁=S+a、Fᵢ=max(Fᵢ₋₁,(i−1)Δ)+v 计算等待与交付，完整生命周期为 Fₙ+E。表中含退出时间采用最后交付就退出的基准口径。若交付后继续预留再退出，实际释放时间与长驻专卡占用都应再加空闲 I；这不改变请求交付时刻。A 与 CPU 的按需资源占用假定逐请求立即取得、用完释放，忽略平台重新调度，取各请求处理时间之和。P7 正式 A 在同一分配内发起进程，平台逐请求开卡费用未知。固定间隔分别为 0 和历史研究 dispatch 间隔中位/最大值，重复这些间隔与 I=60/3600 s 均属情景假设。

'''+tab(['模式','Δ s','h','I s','含退出时间持续领先 A 的 N','占卡持续少于按需 A 的 N','N=6 GPU/CPU 单位费率上界'],sens)+'''

阈值在 N=1…512 内枚举，要求此后直至 512 均成立，>512 表示该范围未见。费率上界 = 按需 CPU worker 秒 / 长驻 GPU worker 秒；只有 GPU 整机每秒价格与 CPU 整机每秒价格之比低于该值，才可能在本模型中更便宜。未取得可比独立 CPU/GPU 结算单价，表中没有货币收益预测。若改为始终按会话占卡，A 的资源秒数也含请求间隔，须使用其完整生命周期；这会弱化按需释放的优势。双客户实测仅解释给定 burst，到达分布和长空闲占比不能外推。

[全部 81 组敏感性](break_even_sensitivity.csv) · [参数](service_model_inputs.json) · [原始会话](../p7_persistent_service_20261203/per_session.csv) · [CPU 对照](../p7_persistent_service_20261203/cpu_controls.csv)
''')
# Compare full six-request delivery and hypothetical rent under identical intervals.
lookup=[]
for gap in (0,median(gaps)):
    for m in ('A','B','C','D','CPU'):
        life,last,held=model(m,6,gap,.5,0)
        lookup.append([f'{gap:.3f}',m,f'{last:.3f}',f'{life:.3f}',f'{held:.3f}',f'{max(0,last-5*gap):.3f}'])
with (D/'P8_SERVICE_ECONOMICS.md').open('a') as f:
    f.write('\n六次 X 成本规模请求的模型对照如下，D 的后续命中率假设为 50%，交付后立即释放。GPU 秒与 CPU 秒分别是各自 worker 的资源占用，计费时需乘以各自费率。末项响应从第六项计划到达起计。\n\n'+tab(['固定间隔 s','模式','末次交付 s','含退出 s','worker 占用 s','末项响应 s'],lookup)+'\n')
    f.write('\n从到达至退出，C 相对 A 的实测配对中位在 P5 时间重放为 1.105×，跨 XML 历史顺序为 1.691×，合成单/双客户分别为 1.614× 和 1.670×。模型给出的请求数仅适用于固定 X 和所列成本；早期交付领先还受 A 每次回收服务的影响。[实测摊销序号及生命周期](../p7_persistent_service_20261203/COLD_VS_WARM_RESULTS.md)\n')
