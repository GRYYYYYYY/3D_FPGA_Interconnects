"""Reduce the separately clocked native, dispatch, CUDA and sampler records."""
from sources import *
from collections import defaultdict
import csv,math,re
from statistics import median
def tableout(name,rows):
    with (D/name).open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def kv(line):
    return {k:float(v) for k,v in re.findall(r'(\w+)=(-?[0-9]+(?:\.[0-9]+)?)',line)}
def quant(vals,q):
    return sorted(vals)[math.ceil(len(vals)*q)-1]
def reduce(root):
    requests=[];sessions=[];slices=[];startups=[];telem=list(csv.DictReader((root/'telemetry.csv').open()))
    for block,profile,mode,arm in read(root/'order.json'):
        p=root/block/profile/(mode+arm);session=read(p/'session.json')
        ident=dict(block=int(block),profile=profile,mode=mode,arm=arm)
        intervals=[];parts=defaultdict(list);stats=[]
        for log in sorted(p.glob('*/service.log') if mode=='A' else p.glob('service.log')):
            stamp=read(log.parent/'service_clock.json');current=None;su=dict(driver_s=None,retain_s=None,runtime_attach_s=None,workspace_init_s=0)
            for line in log.read_text().splitlines():
                tag,_,line=line.partition(' ');k=kv(line)
                if tag=='PROCESS':su['exec_to_main_s']=(k['main_ns']-stamp['start'])*1e-9
                if tag=='WARM':su.update({k_:k[k_] for k_ in ('driver_s','retain_s','runtime_attach_s')})
                if tag=='POOL':su['workspace_init_s']=k['create_s']+k['reserve_sync_s']
                if tag=='REQUEST':
                    rid=int(k['id']);current=dict(**ident,id=rid,slice=len(parts[rid]));parts[rid].append(current)
                if tag in ('TIMING','D2H','LA_TARGETS','LA_FRONTIER'):current.update(k)
                if tag=='WINDOW':intervals.append((int(k['start_ns']),int(k['end_ns'])))
            startups.append(dict(**ident,service=log.parent.name,startup_s=(stamp['ready']-stamp['start'])*1e-9,**su))
        for row in read(D/'requests.json')[profile]:
            rid=row['request_id'];q=p/str(rid);n=q/'native';r=read(q/'request.json');a=read(n/'receipt.json');reader=read(n/'readback/receipt.json')
            assert all(read(n/'check.json')['checks'].values()) and reader['full'] and reader['cpd']==a['cpd'] and reader['wirelength']==a['wirelength']
            log=(n/'process.log').read_text()
            def metric(prefix):
                values={}
                for line in log.splitlines():
                    if line.startswith(prefix+' '):values.update(kv(line))
                return values
            cache_io=int(re.search(r'P7_MAP_IO_NS (\d+)',log)[1])*1e-9 if r['hit'] else 0
            x=parts[rid];chunks=re.findall(r'LA_BATCH_SLICE first=(\d+) count=(\d+)',log)
            if r['hit']:assert not x and not chunks
            else:
                assert len(x)==row['sources']//r['batch']
                assert [(int(a),int(b)) for a,b in chunks]==[(i,r['batch']) for i in range(0,row['sources'],r['batch'])]
                assert all(int(z['active_bytes'])==row['workspace_bytes'][arm] for z in x),(row['case'],x[0]['active_bytes'],row['workspace_bytes'][arm])
            slices.extend(x)
            def total(k):return sum(z[k] for z in x)
            ct=a['construction_ns']*1e-9
            record=dict(**ident,id=rid,case=r['case'],batch=r['batch'],hit=int(r['hit']),response_s=(r['end']-r['arrival'])*1e-9,
                queue_s=(r['start']-r['arrival'])*1e-9,release_jitter_s=(r['enqueued']-r['arrival'])*1e-9,
                handling_s=(r['end']-r['start'])*1e-9,finish_s=(r['end']-session['begin'])*1e-9,
                process_s=a['process_ns']*1e-9,construction_or_load_s=ct,map_read_s=cache_io,
                graph_s=metric('LA_PREPARATION').get('csr_s',0),mapping_s=metric('MECH_HOST').get('source_map_s',0),
                backend_prepare_s=metric('LA_LIVE').get('prepare_s',0),
                native_index_s=metric('MECH_HOST').get('index_s',0),count_s=total('count_s'),
                h2d_s=total('h2d_event_s'),h2d_bytes=int(total('h2d_bytes')),kernel_s=total('kernel_event_s'),
                d2h_output_wall_s=total('output_copy_s'),final_s=metric('MECH_FINAL').get('post_wire_s',ct-cache_io)+metric('MECH_FINAL').get('group_write_fill_s',0),
                cache_validate_s=r['lookup_ns']*1e-9,cache_lock_s=r['lock_ns']*1e-9,cache_publish_s=r['publish_ns']*1e-9,
                peak_active_bytes=max((z['active_bytes'] for z in x),default=0),missing=read(n/'check.json')['missing'],cpd=a['cpd'],wirelength=a['wirelength'])
            requests.append(record);stats.append(record)
        finish=max(z['finish_s'] for z in stats);begin=session['begin'];end=begin+finish*1e9
        tel=[i for i in telem if begin<=int(i['monotonic_ns'])<=end];assert tel
        def numbers(k):return list(map(int,(i[k] for i in tel)))
        merged=[]
        for a,b in sorted(intervals):
            if merged and merged[-1][1]>=a:merged[-1][1]=max(merged[-1][1],b)
            else:merged.append([a,b])
        util=numbers('gpu_util_pct')
        stamps=numbers('monotonic_ns')
        zero_s=sum((t1-t0)*1e-9 for t0,t1,u in zip(stamps,stamps[1:],util) if u==0)
        sessions.append(dict(**ident,makespan_s=finish,lifetime_s=(session["end"]-begin)*1e-9,shutdown_tail_s=(session["end"]-end)*1e-9,throughput_hz=6/finish,first_latency_s=stats[0]['response_s'],
            service_outside_request_s=finish-sum(b-a for a,b in merged)*1e-9,sampled_zero_fraction=util.count(0)/len(util),
            sampled_zero_s=zero_s,sampled_span_s=(stamps[-1]-stamps[0])*1e-9,sampled_gpu_util_pct=sum(util)/len(util),sampled_device_peak_MiB=max(numbers('board_bytes'))/2**20,
            sampled_tree_RSS_MiB=max(numbers('process_tree_rss_bytes'))/2**20,reserved_MiB=64 if mode in ('C','D') else 0,
            active_MiB=max(r['peak_active_bytes'] for r in stats)/2**20,cache_bytes=session['cache_bytes'],hits=sum(r['hit'] for r in stats)))
    for name,rows in [('per_request.csv',requests),('per_session.csv',sessions),('per_slice.csv',slices),('startup.csv',startups)]:tableout(name,rows)
    return requests,sessions,startups
if __name__=='__main__':reduce(D/'runs'/sys.argv[1])
