from report import *
def add(doc,text):
    with (D/(doc+'.md')).open('a') as f:f.write('\n'+text.rstrip()+'\n')
def run():
    def number_rows(file):
        with (D/file).open() as f:
            rows=[]
            for row in csv.DictReader(f):
                rows.append({k:(float(v) if k not in ('profile','mode','arm','case') else v) for k,v in row.items()})
            return rows
    R=number_rows('per_request.csv');S=number_rows('per_session.csv')
    by={(r['profile'],r['block'],r['mode'],r['arm'],r['id']):r for r in R}
    matched=[];hit_table=[];threshold=[]
    def block_ratio(rows,k):
        return [median([r[k] for r in rows if r['block']==i]) for i in range(5)]
    for p in PROFILES:
        for a in ('M1','M2'):
            for x in sub(R,profile=p,mode='D',arm=a):
                counterpart=by[p,x['block'],'C',a,x['id']]
                matched.append(dict(profile=p,block=int(x['block']),arm=a,id=int(x['id']),case=x['case'],hit=int(x['hit']),
                    native_ratio=counterpart['construction_or_load_s']/x['construction_or_load_s'],
                    handling_ratio=counterpart['handling_s']/x['handling_s'],
                    response_ratio=counterpart['response_s']/x['response_s'],
                    read_minus_rebuild_ms=1000*(x['construction_or_load_s']-counterpart['construction_or_load_s']),
                    validation_ms=1000*x['cache_validate_s']))
            h=sub(matched,profile=p,arm=a,hit=1);miss=sub(matched,profile=p,arm=a,hit=0)
            hit_table.append([p,a,ratio_summary(block_ratio(h,'native_ratio')),ratio_summary(block_ratio(h,'handling_ratio')),
                              ratio_summary(block_ratio(miss,'handling_ratio')),ms(median([v['read_minus_rebuild_ms'] for v in h])/1000)])
        for mode in ('B','C'):
            first=[];steady=[]
            for i in range(5):
                cold=[by[p,i,'A','M2',j]['finish_s'] for j in range(1,7)]
                hot=[by[p,i,mode,'M2',j]['finish_s'] for j in range(1,7)]
                cs=[max(cold[:j]) for j in range(1,7)];hs=[max(hot[:j]) for j in range(1,7)]
                fast=[y<x for x,y in zip(cs,hs)]
                first.append(next((i+1 for i in range(6) if fast[i]),None))
                steady.append(next((i+1 for i in range(6) if all(fast[i:])),None))
            threshold.append(dict(profile=p,mode=mode,first=first,sustained=steady))
    tableout('matched_cache.csv',matched)
    add('CACHE_VALIDATION','同一块、同一请求序号的 C 重建与 D 对照如下。每个块先取逐项比值中位数；处理时间自取得 VPR 客户槽起算，含严格内容校验和布线。最后一列为命中原生读入时间减去配对原生重建时间。\n\n'+md(['请求表','映射','命中原生 C/D','命中处理 C/D','缺失处理 C/D','命中原生差 ms'],hit_table)+'\n[配对记录](matched_cache.csv)')
    d=sub(matched,hit=1)
    all_blocks=[x for p in PROFILES for a in ('M1','M2') for x in block_ratio(sub(d,profile=p,arm=a),'handling_ratio')]
    native=[x for p in PROFILES for a in ('M1','M2') for x in block_ratio(sub(d,profile=p,arm=a),'native_ratio')]
    ct=[x for p in PROFILES for x in compare(R,p,('B','M2'),('C','M2'),'construction_or_load_s')]
    geo=[x for p in PROFILES for x in compare(R,p,('C','M1'),('C','M2'),'construction_or_load_s')]
    gx=[x for p in PROFILES for x in compare(S,p,('C','M1'),('C','M2'),'makespan_s')]
    p95=[quant([x['response_s'] for x in sub(R,profile='burst2',mode=m,arm=a)],.95)/quant([x['response_s'] for x in sub(R,profile='burst1',mode=m,arm=a)],.95) for m,a in CONFIG]
    note=(f'在相同序号的命中请求上，原生读入相对重建的配对块中位比为 {median(native):.2f}×，'
          f'计入内容校验和 VPR 路由后的处理比为 {median(all_blocks):.3f}×，{sum(x>1 for x in all_blocks)}/40 个块处理更快。'
          f'这些小图上，命中读入节省与严格校验的费用决定缓存的实际效果。')
    add('FINAL_SERVICE_DECISION',note)
    add('FINAL_SERVICE_DECISION',f'在相同 burst 到达下，双客户 P95/单客户 P95 跨六种服务配置为 {min(p95):.2f}–{max(p95):.2f}。'
        f'共享一个 workspace 在本轮全部交错请求上通过验证。C 模式下 Geometric 的配对构建比中位数 {median(geo):.3f}×，完整会话比 {median(gx):.3f}×。')
    add('COLD_VS_WARM_RESULTS','A/B 包含显式前置初始化与惰性首次使用的位置变化；B/C 使用同一预热协议，区别为每批重新分配、释放或会话开始时预留 arena。后一比较也计入 arena 管理、内存布局及同步差异。')
    quality=[]
    ref=read(D/'inputs.json')
    for case in ('X','Y','Z','W'):
        rr=sub(R,case=case);cpd={r['cpd'] for r in rr};wl={int(r['wirelength']) for r in rr}
        assert len(cpd)==len(wl)==1
        quality.append([case,ref[case]['nodes'],ref[case]['ipins'],len(rr),sum(int(r['hit']) for r in rr),int(rr[0]['missing']),next(iter(wl)),next(iter(cpd))])
    add('CACHE_VALIDATION','四份输入的布线质量和样本覆盖如下。missing 为完整八源数组中缺失的 cell 数。每个请求使用对应输入的 Stock 路线与时序参考。\n\n'+md(['输入','RR nodes','IPIN','请求','命中','missing','总线长','CPD ns'],quality))
    lifetime=[]
    for prof in PROFILES:
        lifetime.append([prof,*[ratio_summary(compare(S,prof,('A','M2'),(mode,'M2'),'lifetime_s')) for mode in ('B','C')],
            ms(med(sub(S,profile=prof,mode='C',arm='M2'),'shutdown_tail_s'))])
    add('COLD_VS_WARM_RESULTS','A 在每个响应前回收服务，长驻模式在最后响应后才释放。首请求领先仅表示本服务协议中的可交付时刻。下表把持久服务退出也计入六请求生命周期，以复核整个会话的收益。\n\n'+md(['请求表','含退出 A/B','含退出 A/C','C 末次交付至退出 ms'],lifetime))
    add('COLD_VS_WARM_RESULTS','![前 k 项全部交付时冷服务与长驻服务的差值](amortization.png)\n\n每个点为五个配对块的中位数，阴影为全部五块的范围。')
    save(D/'amortization_prefix.json',threshold)
if __name__=='__main__':run()
