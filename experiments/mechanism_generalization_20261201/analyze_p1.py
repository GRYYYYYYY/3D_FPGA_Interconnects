"""Require complete matched cohorts, confirmed outputs and independent readbacks before aggregation."""
import argparse
import csv
import json
from pathlib import Path
import re
import statistics
from evidence import HERE, read, write_table
from reread import ensure

def extract(receipt, expected_samples=40):
    metrics=receipt['metrics']
    def lines(tag):
        return [s for s in metrics if s.startswith(tag+' ')]
    def fields(tag):
        return {key:float(value) for s in lines(tag) for key,value in re.findall(r'(\w+)=([\d.]+)',s)}
    total=int(lines('V3_COMPUTE_NS')[0].split()[1])/1e9
    host=fields('MECH_HOST')
    live=fields('LA_LIVE')
    prepare=fields('LA_DEVICE_PREP')
    final=fields('MECH_FINAL')
    graph=fields('LA_PREPARATION')
    counting=fields('LA_TARGETS')['count_s']
    mem=fields('LA_FRONTIER') or fields('LA_DENSE')
    if not receipt['ok'] or live['samples']!=expected_samples or live['contexts']!=8:
        raise ValueError('unqualified process')
    phases=dict(graph_s=graph['csr_s'],index_s=host['index_s'],source_map_s=host['source_map_s'],
                host_result_alloc_init_s=host['result_alloc_init_s'],count_s=counting,
                device_alloc_s=prepare['allocation_s'],h2d_s=prepare['h2d_wall_s'],
                other_prepare_s=live['prepare_s']-counting-prepare['allocation_s']-prepare['h2d_wall_s'],
                search_s=live['resident_s'],read_decode_s=live['readback_s'],release_s=live['release_s'],
                merge_s=live['merge_s'],group_write_fill_s=final['group_write_fill_s'],post_wire_s=final['post_wire_s'])
    phases['other_native_s']=total-sum(phases.values())
    if min(phases.values()) < -1.e-6:
        raise ValueError(('overlapping phase timers',phases))
    return dict(**phases,construction_s=total,process_s=receipt['process_ns']*1e-9,
                conversion_inclusive_s=live['conversion_s'],peak_host_rss_kib=receipt['peak_host_rss_kib'],
                requested_device_bytes=int(mem['device_alloc_bytes']),h2d_bytes=int(mem['h2d_bytes']))

def summarize(out):
    design=read(HERE/'p1_design.json')
    raw=[]
    paired=[]
    for case in design['blocks']:
        casepath=out/case
        if not casepath.exists():continue
        done=read(casepath/'complete.json')
        arms=['B0','B1','B2']+(['B3'] if done['b3_complete'] else [])
        bindings={}
        environment=read(out/'environment.json')
        for rep in range(5):
            obs={}
            for arm in arms:
                q=read(casepath/'qual/0'/arm/'receipt.json')
                path=casepath/'primary'/str(rep)/arm
                r=read(path/'receipt.json')
                rr=ensure(path)
                if not (q['samples_equal'] and q['map_equal'] and rr['full'] and rr['exit']==0 and r['map']==q['map'] and float(r['cpd'][0])==float(rr['cpd']) and int(r['wirelength'][0])==rr['wirelength']):
                    raise ValueError(('qualification/readback',path))
                if r['gpu']!=environment['gpu'].split(',')[0] or r['host']!=environment['host'] or r['cpus']!=environment['cpus']:
                    raise ValueError(('resource mismatch',path))
                key='core' if arm!='B3' else 'dense'
                binding=(r['binary'],r['backend'])
                if binding!=bindings.setdefault(key,binding) or binding!=(q['binary'],q['backend']):
                    raise ValueError(('binary mismatch',path))
                vals=extract(r)
                mem=[int(l.split(',')[1]) for l in (path/'memory.csv').read_text().splitlines() if l.count(',')==2]
                if not mem:raise ValueError(('memory sampling failed',path))
                vals.update(peak_gpu_mib=max(mem),initial_gpu_mib=mem[0])
                raw.append(dict(case=case,rep=rep,arm=arm,**vals))
                obs[arm]=vals['construction_s']
            d,c,g=[obs[a] for a in ('B0','B1','B2')]
            paired.append(dict(case=case,rep=rep,dense_over_compact=d/c,compact_over_geometry=c/g,
                               dense_to_geometry_reduction=(d-g)/d))
    output=HERE/'results'/out.name
    output.mkdir(parents=True,exist_ok=True)
    write_table(output/'cold_phases.csv',raw)
    write_table(output/'paired.csv',paired)
    group=[]
    for case in sorted({r['case'] for r in paired}):
        for metric in ('dense_over_compact','compact_over_geometry','dense_to_geometry_reduction'):
            v=[r[metric] for r in paired if r['case']==case]
            group.append(dict(case=case,metric=metric,n=len(v),mean=statistics.mean(v),sample_sd=statistics.stdev(v),min=min(v),max=max(v)))
    write_table(output/'summary.csv',group)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('attempt',type=Path)
    summarize(p.parse_args().attempt.resolve())
