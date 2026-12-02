from common import *
import csv,re,statistics as st
from itertools import groupby
def metrics(p):
    rec=read(p/'receipt.json');rr=read(p/'readback/receipt.json');good=read(p/'check.json')
    assert all(good[k] for k in ('array_equal','map_equal','missing_mask_equal'))
    assert rec['full'] and rr['full'] and (rr['cpd'],rr['wirelength'])==(rec['cpd'],rec['wirelength'])
    log=(p/'process.log').read_text()
    pattern=r'V3_COMPUTE_NS (\d+)\r?\n'
    timing,=re.findall(pattern,log)
    lines=re.sub(pattern,'',log).splitlines()
    def collect(tag):return [dict(re.findall(r'(\w+)=([0-9.]+)',line)) for line in lines if line.startswith(tag+' ')]
    live,=collect('LA_LIVE');host,=collect('MECH_HOST');conversion,=collect('LA_PREPARATION')
    slices=collect('LA_BATCH_SLICE');b=int(p.parent.name)
    assert [(int(x['first']),int(x['count'])) for x in slices]==[(q,b) for q in range(0,8,b)]
    targets=collect('LA_TARGETS');devices=collect('LA_FRONTIER');prep=collect('LA_DEVICE_PREP')
    assert len(slices)==len(targets) and (int(live['kind'])==1 or len(devices)==len(prep)==len(slices))
    final={k:v for row in collect('MECH_FINAL') for k,v in row.items()}
    return dict(csr_s=float(conversion['csr_s']),index_s=float(host['index_s']),source_map_s=float(host['source_map_s']),
        mapping_s=float(conversion['mapping_s']),exact_count_s=sum(float(x['count_s']) for x in targets),
        host_result_alloc_s=float(host['result_alloc_init_s']),device_allocation_s=sum(float(x['allocation_s']) for x in prep),
        h2d_s=sum(float(x['h2d_wall_s']) for x in prep),h2d_bytes=sum(int(x['h2d_bytes']) for x in devices),
        search_s=float(live['resident_s']),read_decode_s=float(live['readback_s']),merge_s=float(live['merge_s']),
        group_fill_s=float(final['group_write_fill_s']),post_wire_s=float(final['post_wire_s']),
        construction_s=int(timing)/1e9,process_s=rec['process_ns']/1e9,cpd_ns=rr['cpd'],wirelength=rr['wirelength'])
def output(path,rows,fields):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
def analyze():
    results=[];pairs=[];summ=[]
    for backend in ('cpu','gpu'):
        root=D/'runs'/(backend+'01')
        if not (root/'complete.json').exists():continue
        rows=[]
        for trial in read(root/'order.json'):
            p=root/trial['level']/str(trial['rep'])/str(trial['batch'])/trial['arm']
            rec=dict(backend=backend,**trial,**metrics(p),raw=str(p.relative_to(D)))
            rows.append(rec)
        assert len(rows)==len(set(x['raw'] for x in rows))==100
        results.extend(rows)
        for level in LEVELS:
            for batch in (8,4):
                cohort=[]
                for rep in range(5):
                    by_arm={x['arm']:x for x in rows if (x['rep'],x['level'],x['batch'])==(rep,level,batch)}
                    c,g=by_arm['compact'],by_arm['geometry']
                    row=dict(backend=backend,level=level,batch=batch,rep=rep,
                             construction_ratio=c['construction_s']/g['construction_s'],process_ratio=c['process_s']/g['process_s'],
                             **{k+'_saved':c[k]-g[k] for k in ('mapping_s','exact_count_s','search_s','construction_s','h2d_bytes')})
                    cohort.append(row);pairs.append(row)
                v=[r['construction_ratio'] for r in cohort]
                summ.append(dict(backend=backend,level=level,batch=batch,mean_ratio=st.mean(v),median_ratio=st.median(v),min_ratio=min(v),max_ratio=max(v),
                    wins=sum(x>1 for x in v),mean_process_ratio=st.mean(r['process_ratio'] for r in cohort),
                    **{k:st.mean(r[k] for r in cohort) for k in cohort[0] if k.endswith('_saved')}))
    assert results
    for backend in ('cpu','gpu'):
        output(D/(backend.upper()+'_MAPPING_RESULTS.csv'),[x for x in results if x['backend']==backend],list(results[0]))
    write_table(D/'STAGE_BREAKDOWN.csv',results);write_table(D/'paired_blocks.csv',pairs);write_table(D/'paired_summary.csv',summ)
if __name__=='__main__':analyze()
