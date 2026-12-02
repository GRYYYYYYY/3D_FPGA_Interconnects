from study import *
import csv,re,statistics as st,sys
sys.path.insert(0,str(P.parents[1]/'scripts'))
from report_native_joint import log_evidence
def one(lines,tag):
    record,=[l for l in lines if l.startswith(tag+' ')]
    return {k:float(v) for k,v in re.findall(r'(\w+)=([\d.]+)',record)}
def summarize():
    rows=[];pairs=[];contrasts=[];cells={r['case']:r for r in table(P/'factor_cells.csv')}
    for cohort in ('cpu01','worker01'):
        root=P/'runs'/cohort
        if not (root/'complete.json').exists():continue
        for r in read(root/'order.json'):
            c,arm,b,rep=(r[k] for k in ('case','arm','backend','rep'))
            p=root/str(rep)/c/b/arm
            ck=read(p/'check.json');rec=read(p/'receipt.json');rb=read(p/'readback/receipt.json')
            assert rec['full'] and rb['full'] and (rec['cpd'],rec['wirelength'])==(rb['cpd'],rb['wirelength'])
            assert all(ck[k] for k in ('array_equal','missing_equal','map_equal'))
            assert log_evidence(p)['last_observed_overused_nodes']==0
            log=(p/'process.log').read_text();pattern=r'V3_COMPUTE_NS (\d+)\r?\n';timer,=re.findall(pattern,log);lines=re.sub(pattern,'',log).splitlines()
            prep=one(lines,'LA_PREPARATION');src=one(lines,'MECH_HOST');live=one(lines,'LA_LIVE');count=one(lines,'LA_TARGETS')
            final=dict(re.findall(r'(?m)^MECH_FINAL (\w+)=([\d.]+)',log))
            gpu=one(lines,'LA_DEVICE_PREP') if b=='gpu' else {}
            assert int(prep['samples'])==int(cells[c]['sources']) and int(count['ipins'])==int(cells[c]['ipins'])
            stock=read(P/'runs/qualification'/c/'stock/receipt.json')
            rows.append(dict(cohort=cohort,**r,index_s=src['index_s'],source_map_s=src['source_map_s'],mapping_s=prep['mapping_s'],
                csr_s=prep['csr_s'],count_s=count['count_s'],search_s=live['resident_s'],merge_s=live['merge_s'],group_fill_s=float(final['group_write_fill_s']),
                post_wire_s=float(final['post_wire_s']),device_allocate_s=gpu.get('allocation_s',''),h2d_s=gpu.get('h2d_wall_s',''),
                construction_s=int(timer)/1e9,process_s=rec['process_ns']/1e9,wirelength=rb['wirelength'],cpd_ns=rb['cpd'],
                missing=ck['missing'],stock_map_equal=stock['wire_map.bin']==rec['wire_map.bin'],stock_route_equal=stock['routed.route']==rec['routed.route'],
                sample_sha=ck['sample_sha256'],map_sha=ck['map_sha256'],raw=str(p.relative_to(P))))
        for b in sorted(set(r['backend'] for r in rows if r['cohort']==cohort)):
            for rep in range(5):
                grid={}
                for c in CASES:
                    group={r['arm']:r for r in rows if (r['cohort'],r['backend'],r['rep'],r['case'])==(cohort,b,rep,c)}
                    x,y=group['compact'],group['geometry']
                    pair=dict(cohort=cohort,backend=b,rep=rep,case=c,
                        construction_ratio=x['construction_s']/y['construction_s'],process_ratio=x['process_s']/y['process_s'])
                    for field in ('mapping_s','source_map_s','index_s','count_s','search_s','post_wire_s','construction_s'):
                        pair[field+'_saved']=x[field]-y[field]
                    grid[c]=pair;pairs.append(pair)
                for field in ('mapping_s_saved','source_map_s_saved','construction_s_saved','post_wire_s_saved'):
                    a,bv,cv,d=[grid[c][field]*1000 for c in CASES]
                    delta_s=int(cells['C']['sources'])-int(cells['A']['sources'])
                    delta_p=int(cells['B']['ipins'])-int(cells['A']['ipins'])
                    contrasts.append(dict(cohort=cohort,backend=b,rep=rep,response=field,source_low_p_ms_per_source=(cv-a)/delta_s,source_high_p_ms_per_source=(d-bv)/delta_s,
                        ipin_low_s_ms_per_1000=1000*(bv-a)/delta_p,ipin_high_s_ms_per_1000=1000*(d-cv)/delta_p,
                        difference_of_differences_ms=(d-bv)-(cv-a),interaction_ns_per_pair=1e6*((d-bv)-(cv-a))/(delta_s*delta_p)))
    write_table(P/'cold_processes.csv',rows);write_table(P/'paired_blocks.csv',pairs);write_table(P/'marginal_contrasts.csv',contrasts)
if __name__=='__main__':summarize()
