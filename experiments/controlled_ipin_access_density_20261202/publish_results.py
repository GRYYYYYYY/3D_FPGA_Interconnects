from common import *
from collections import Counter
import subprocess
sys.path.insert(0,str(D.parents[1]/'scripts'))
from report_native_joint import log_evidence
rows=table(D/'STAGE_BREAKDOWN.csv');totals=Counter(x['backend'] for x in rows)
checks=[]
for r in rows:
    p=D/r['raw'];base=D/'runs/qual01'/r['level']/'stock'
    rec=read(p/'receipt.json');rr=read(p/'readback/receipt.json');stock=read(base/'receipt.json')
    assert rr['full'] and rr['cpd']==rec['cpd'] and rr['wirelength']==rec['wirelength']
    assert log_evidence(p)['last_observed_overused_nodes']==0
    checks.append(dict(raw=r['raw'],array_equal=read(p/'check.json')['array_equal'],map_equal_stock=rec['wire_map.bin']==stock['wire_map.bin'],
                       route_equal_stock=rec['routed.route']==stock['routed.route'],full_readback=rr['full'],cpd_ns=rr['cpd'],wirelength=rr['wirelength'],final_overuse=0))
write_table(D/'route_audit.csv',checks)
lines=['# Independent route and timing validation','',
       'Native Stock, dense CPU reference, audited Compact and audited Geometric each completed a cold route and independent FULL/STA at each level. The separate reader loaded the original route file. The eight-job complete output arrays and missing cells are checked against the per-level reference. Each native wire map is additionally compared to Stock.','',
       '| Level | Stock CPD (ns) | Stock wirelength | Formal maps matching Stock | Formal routes matching Stock | Independent FULL/STA |','|---|---:|---:|---:|---:|---:|']
for lev in LEVELS:
    stock=read(D/'runs/qual01'/lev/'stock/receipt.json')
    cohort=[c for c in checks if '/'+lev+'/' in c['raw']]
    lines.append(f"| {lev} | {stock['cpd']} | {stock['wirelength']} | {sum(c['map_equal_stock'] for c in cohort)}/{len(cohort)} | {sum(c['route_equal_stock'] for c in cohort)}/{len(cohort)} | {len(cohort)}/{len(cohort)} |")
lines+=['','Each formal run reached zero final routing overuse. These comparisons establish Stock output-map and route agreement on these four inputs. Stock intermediate sample arrays were not captured. Original routes, output maps, logs, invocations, receipts and reference capture are archived by content digest.','', '[Per-route checks](route_audit.csv) · [Raw records](raw/)']
(D/'FULL_STA_VALIDATION.md').write_text('\n'.join(lines)+'\n')
