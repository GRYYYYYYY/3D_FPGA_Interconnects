from inputs import *
import csv,re
from statistics import median
from collections import defaultdict
from evidence import write_table
sys.path.insert(0,str(P.parents[1]/'scripts'))
from report_native_joint import log_evidence

def fields(text,prefix):
    return [dict((k,float(v)) for k,v in re.findall(r'(\w+)=([\d.]+)',s)) for s in text.splitlines() if s.startswith(prefix+' ')]
def one(text,prefix):
    row,=fields(text,prefix);return row
def collect(root):
    executions=[];setups=[];slices=[]
    for designfile in sorted(root.rglob('design.json')):
        path=designfile.parent;plan=read(designfile);mode=plan['mode'];group='qualification' if plan['poison'] else 'formal'
        rep=-1 if group=='qualification' else int(path.parts[-4])
        identity=dict(group=group,rep=rep,target=plan['cases'][-1],mode=mode,arm=plan['arm'],session=str(path.relative_to(root)))
        stamp=read(path/'session.json');service=(path/'service.log').read_text()
        setup=dict(**identity,process_count=len(plan['cases']),session_wall_s=(stamp['end_ns']-stamp['start_ns'])/1e9,
                   service_ready_s=(stamp['ready_ns']-stamp['start_ns'])/1e9 if mode!='direct' else 0)
        if mode!='direct':
            main=int(re.search(r'PROCESS main_ns=(\d+)',service)[1])
            setup['service_process_start_s']=(main-stamp['start_ns'])/1e9
        for tag in ('WARM','POOL','POOL_END','CONTEXT_END'):
            for data in fields(service,tag):setup.update(data)
        if mode in ('B','C','D'):assert setup['active']==0
        if mode in ('C','D'):assert setup['bytes']==64<<20
        sections=re.split(r'^REQUEST ordinal=\d+\n',service,flags=re.M)[1:]
        offset=0
        for ordinal,(case,batch) in enumerate(zip(plan['cases'],plan['batches'])):
            p=path/str(ordinal);rec=read(p/'receipt.json');rb=read(p/'readback/receipt.json');ck=read(p/'check.json')
            ref=read(REF[case]/'ref/receipt.json');stock=read(REF[case]/'stock/receipt.json')
            assert rec['full'] and rb['full'] and rb['cpd']==rec['cpd'] and rb['wirelength']==rec['wirelength']
            assert ck['array'] and ck['missing_mask'] and ck['native_map'] and ck['actual_sha']==read(REF[case]/'samples.json')['output_sha256']
            assert rec['wire_map.bin']==ref['wire_map.bin'] and log_evidence(p)['last_observed_overused_nodes']==0
            text=re.sub(r'V3_COMPUTE_NS [0-9]+\r?\n','',(p/'process.log').read_text())
            live=one(text,'LA_LIVE');host=one(text,'MECH_HOST');prep=one(text,'LA_PREPARATION')
            final={k:v for t in fields(text,'MECH_FINAL') for k,v in t.items()}
            row=dict(**identity,ordinal=ordinal,case=case,batch=batch,primary=int(ordinal==len(plan['cases'])-1),
                     native_startup_s=rec['native_startup_s'],construction_s=rec['construction_ns']/1e9,native_process_s=rec['process_ns']/1e9,
                     csr_s=prep['csr_s'],mapping_s=prep['mapping_s'],index_s=host['index_s'],source_map_s=host['source_map_s'],
                     result_alloc_s=host['result_alloc_init_s'],resident_s=live['resident_s'],decode_s=live['readback_s'],merge_s=live['merge_s'],
                     **final,cpd_ns=rb['cpd'],wirelength=rb['wirelength'],missing=ck['missing'],stock_map=int(rec['wire_map.bin']==stock['wire_map.bin']),
                     stock_route=int(rec['routed.route']==stock['routed.route']),output_sha=ck['actual_sha'])
            batch_log=fields(text,'LA_BATCH_SLICE')
            assert [(q['first'],q['count']) for q in batch_log]==[(j,batch) for j in range(0,8,batch)]
            for b in range(8//batch):
                log=text if mode=='direct' else sections[offset]
                if mode!='direct':offset+=1
                timing=one(log,'TIMING') if mode!='direct' else {}
                assert mode not in ('C','D') or timing['allocations']==0
                slice_row=dict(**identity,ordinal=ordinal,case=case,batch=batch,first=b*batch)
                for component in (timing,one(log,'LA_FRONTIER'),one(log,'LA_TARGETS'),one(log,'LA_DEVICE_PREP')):
                    for key,value in component.items():
                        assert key not in slice_row or slice_row[key]==value
                        slice_row[key]=value
                slices.append(slice_row)
                for key in ('first_s','later_s','free_s','suballoc_s','h2d_wall_s','h2d_event_s','kernel_event_s','allocation_s','h2d_bytes','count_s'):
                    if key in slice_row:row[key]=row.get(key,0)+slice_row[key]
            executions.append(row)
        assert offset==len(sections)
        setups.append(setup)
    def write(name,rows):
        keys=list(dict.fromkeys(k for r in rows for k in r))
        with (P/name).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=keys,lineterminator='\n');w.writeheader();w.writerows(rows)
    assert len(executions)==148 and len(slices)==152 and len(setups)==102
    write('processes.csv',executions);write('slices.csv',slices);write('sessions.csv',setups)
    pairs=[]
    for rep in range(5):
        for target in ('X','Y'):
            for mode in ('direct','A','B','C','D'):
                cohort=[r for r in executions if r['group']=='formal' and r['primary'] and r['rep']==rep and r['target']==target and r['mode']==mode]
                c,g=sorted(cohort,key=lambda r:r['arm'])
                pairs.append(dict(rep=rep,case=target,mode=mode,construction_ratio=c['construction_s']/g['construction_s'],
                         process_ratio=c['native_process_s']/g['native_process_s'],mapping_saved_s=c['mapping_s']-g['mapping_s'],
                         h2d_saved_bytes=int(c['h2d_bytes']-g['h2d_bytes'])))
    write('pairs.csv',pairs)
if __name__=='__main__':collect(P/'runs/h100-a')
