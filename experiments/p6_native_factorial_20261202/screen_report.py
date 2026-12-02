from study import *
sys.path.insert(0,str(P))
from audit_graphs import topology
from summarize import one,log_evidence
import re
rows=[];screen=[]
for c in ('K','H'):
    source=P/'runs/family_screen'/c
    graph,binding,edges=topology(c);screen.append(graph);del edges
    for rep,arm in read(source/'order.json'):
        p=source/str(rep)/arm;rec=read(p/'receipt.json');rr=read(p/'readback/receipt.json');ck=read(p/'check.json')
        assert all(ck[k] for k in ('array_equal','missing_equal','map_equal'))
        assert rec['full'] and rr['full'] and (rec['cpd'],rec['wirelength'])==(rr['cpd'],rr['wirelength'])
        assert log_evidence(p)['last_observed_overused_nodes']==0
        log=(p/'process.log').read_text();pat=r'V3_COMPUTE_NS (\d+)\r?\n';timer,=re.findall(pat,log)
        rows.append(dict(case=c,rep=rep,arm=arm,mapping_s=one(re.sub(pat,'',log).splitlines(),'LA_PREPARATION')['mapping_s'],
            construction_s=int(timer)/1e9,process_s=rec['process_ns']/1e9,cpd_ns=rr['cpd'],wirelength=rr['wirelength'],
            missing=ck['missing'],sample_sha=ck['sample_sha256'],map_sha=ck['map_sha256'],raw=str(p.relative_to(P))))
write_table(P/'external_native_candidates.csv',screen)
write_table(P/'external_cpu_processes.csv',rows)
