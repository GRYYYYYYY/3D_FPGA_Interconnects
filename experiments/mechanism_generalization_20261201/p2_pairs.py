"""Measure prequalified CPU mapping variants on both independent circuit/architecture inputs."""
from pathlib import Path
import os
import random
import re
from statistics import mean, stdev
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter

from evidence import HERE, read, write_table
from p2_cpu import invoke, save


def run():
    base = HERE/'runs/p2/p2-01'
    result = HERE/'results/p2-cpu'
    result.mkdir(exist_ok=False)
    cores=read(HERE/'runs/cpu-pairs-01/runtime.json')['cpus']
    os.sched_setaffinity(0,cores)
    rng=random.Random(20261201)
    design={}
    for case in ('hecate','l1'):
        initial=['compact','geometry'] if rng.randrange(2) else ['geometry','compact']
        design[case]=[initial if i%2==0 else initial[::-1] for i in range(5)]
    save(result/'order.json',dict(order=design,cores=cores,seed=20261201))
    raw=[]
    graphs=[]
    for case,blocks in design.items():
        root=base/case
        assert read(root/'qualified.json')['independent_readbacks']==4
        meta=read(root/'samples.json')
        # Parse the node section and discard each element as it is counted.
        kinds=Counter()
        spans=0
        node_type=None
        ipin_layers=Counter()
        for event,elem in ET.iterparse(root/'input/rr_graph.xml',events=('start','end')):
            if event=='start' and elem.tag=='node':
                node_type=elem.attrib['type']
                kinds[node_type]+=1
            if event=='start' and node_type and elem.tag=='loc':
                low,high=elem.attrib['layer_low'],elem.attrib['layer_high']
                spans+=low!=high
                if node_type=='IPIN': ipin_layers[low]+=1
            if event=='end':
                if elem.tag=='node': node_type=None
                if elem.tag=='rr_nodes':break
                elem.clear()
        assert sum(kinds.values())==meta['nodes']
        graphs.append(dict(case=case,nodes=meta['nodes'],edges=meta['edges'],ipins=kinds['IPIN'],
                           ipin_ratio=kinds['IPIN']/meta['nodes'],chanx=kinds['CHANX'],chany=kinds['CHANY'],
                           chanz=kinds['CHANZ'],spanning=spans,ipin_layers=dict(ipin_layers),
                           samples=meta['samples'],distinct_cells_sum=sum(meta['distinct_targets'])))
        for i,order in enumerate(blocks):
            for arm in order:
                q=root/arm
                p=root/'cold'/str(i)/arm
                orig=read(q/'invocation.json')
                cmd=[s.replace(str(q)+'/',str(p)+'/') for s in orig['command']]
                env=dict(orig['environment'])
                del env['LA_CHECK_MAPPING'],env['LA_SAMPLE_OUTPUT']
                for f in read(root/'inputs.json'):
                    with Path(f['path']).open('rb') as stream:
                        while stream.read(8<<20):pass
                rec=invoke(p,cmd,env)
                assert rec['full'] and rec['wire_map.bin']==read(q/'receipt.json')['wire_map.bin']
                reader=read(q/'readback/invocation.json')
                args=[s.replace(str(q)+'/',str(p)+'/') for s in reader['command']]
                rr=invoke(p/'readback',args,reader['environment'])
                assert rr['full'] and (rr['cpd'],rr['wirelength'])==(rec['cpd'],rec['wirelength'])
                fields=dict(re.findall(r'(\w+_s)=([\d.]+)',' '.join(rec['metrics'])))
                total=int(next(l.split()[1] for l in rec['metrics'] if l.startswith('V3_COMPUTE_NS')))/1e9
                raw.append(dict(case=case,rep=i,arm=arm,construction_s=total,graph_s=fields['csr_s'],
                                mapping_s=float(fields['index_s'])+float(fields['source_map_s']),count_s=fields['count_s'],
                                search_s=fields['resident_s'],cpd=rr['cpd'],wirelength=rr['wirelength'],route=rec['routed.route']))
    write_table(result/'graphs.csv',graphs)
    write_table(result/'cold.csv',raw)
    with zipfile.ZipFile(result/'raw.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
        for p in sorted(base.rglob('*')):
            if p.is_file() and (p.suffix=='.json' or p.name=='process.log'):
                z.write(p,p.relative_to(base))

if __name__=='__main__':
    run()
