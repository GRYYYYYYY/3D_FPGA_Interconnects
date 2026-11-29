from run_native import here,sha
import csv,json,os,re,statistics,sys
from pathlib import Path
sys.path.insert(0,str(here.parents[1]/'scripts'))
from report_native_joint import log_evidence
def write_csv(name,rows):
    if not rows:return
    with (here/name).open('w') as f:
        wr=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");wr.writeheader();wr.writerows(rows)
def read(p):return json.loads(p.read_text())
def val(lines,pattern):
    matches=re.findall(pattern,'\n'.join(lines))
    return float(matches[-1]) if matches else None
def analyze():
    raw=[];paired=[];summary=[]
    for p in sorted((here/'runs/formal').glob('*/*/*/receipt.json')):
        case,r,arm=p.parent.parts[-3:]
        rec=read(p);inv=read(p.parent/'invocation.json');log=rec['metrics']
        rb=p.parent/'readback/receipt.json'
        check=read(rb) if rb.is_file() else {}
        native=log_evidence(p.parent)
        cpd=val(log,r'Final critical path delay \(least slack\): ([\d.]+)')
        wl=val(log,r'Total wirelength:\s*(\d+)')
        construction=val(log,r'V3_COMPUTE_NS (\d+)')
        full_valid=bool(check.get('exit')==0 and check.get('full') and check.get('cpd')==cpd and check.get('wirelength')==wl
                        and native['last_observed_overused_nodes']==0 and rec['exit']==0)
        raw.append(dict(case=case,repeat=r,arm=arm,host=inv.get('host','see worker receipt'),
                        construction_s=construction/1e9 if construction else None,process_s=rec['process_ns']/1e9,
                        peak_rss_kib=rec['maxrss_kib'],cpd_ns=cpd,wirelength=wl,overuse=native['last_observed_overused_nodes'],
                        route_readback=full_valid,map_sha256=rec.get('map'),route_sha256=check.get('route'),
                        binary_sha256=rec['binary'],backend_sha256=rec['backend']))
    write_csv('formal_raw.csv',raw)
    for row in raw:
        base=next((x for x in raw if (x['case'],x['repeat'],x['arm'])==(row['case'],row['repeat'],'stock')),None)
        if not base or not row['construction_s'] or not row['cpd_ns'] or not base['cpd_ns']:continue
        record=dict(case=row['case'],repeat=row['repeat'],arm=row['arm'],
                    stock_build_ratio=base['construction_s']/row['construction_s'],stock_process_ratio=base['process_s']/row['process_s'],
                    cpd_delta_pct=100*(row['cpd_ns']/base['cpd_ns']-1),wl_delta_pct=100*(row['wirelength']/base['wirelength']-1),
                    max_process_gain_if_free=row['process_s']/(row['process_s']-row['construction_s']),
                    readback_pass=row['route_readback'] and base['route_readback'])
        record['qor_pass']=record['readback_pass'] and max(record['cpd_delta_pct'],record['wl_delta_pct'])<=5
        paired.append(record)
    write_csv('formal_paired.csv',paired)
    for case,arm in sorted({(x['case'],x['arm']) for x in raw}):
        rows=[x for x in raw if x['case']==case and x['arm']==arm]
        if len(rows)!=3 or any(not x['construction_s'] for x in rows):continue
        p=[x for x in paired if x['case']==case and x['arm']==arm]
        entry=dict(case=case,arm=arm,n=len(rows),all_qor=len(p)==3 and all(x['qor_pass'] for x in p))
        for k in ['construction_s','process_s','stock_build_ratio','stock_process_ratio','max_process_gain_if_free']:
            values=[r[k] for r in (rows if k in rows[0] else p)]
            entry[k+'_mean']=statistics.mean(values) if values else None
            entry[k+'_sd']=statistics.stdev(values) if len(values)>1 else None
        summary.append(entry)
    write_csv('formal_summary.csv',summary)
    return raw,paired,summary
if __name__=='__main__':analyze()
