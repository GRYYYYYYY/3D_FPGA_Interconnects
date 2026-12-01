"""Inventory node types and layer extents in the five frozen native inputs, without running the router."""
import mmap
import re
from collections import Counter
from evidence import CASES, HERE, OLD, read, write_table

node=re.compile(rb'<node\s+([^>]+)>\s*<loc\s+([^>]+)>')
attrs=re.compile(rb'(type|layer_low|layer_high)="([^"]+)"')
rows=[]
for case in CASES:
    filename=OLD/'runs/formal'/case/'0/generic/rr_graph.xml'
    sample=read(OLD/'samples.json')[case]
    with filename.open('rb') as stream,mmap.mmap(stream.fileno(),0,access=mmap.ACCESS_READ) as data:
        start=data.find(b'<rr_nodes>')
        end=data.find(b'</rr_nodes>',start)
        assert start>=0 and end>start
        types=Counter()
        spans=Counter()
        for m in node.finditer(data,start,end):
            d=dict(attrs.findall(m[1])+attrs.findall(m[2]))
            kind=d[b'type'].decode()
            types[kind]+=1
            if d[b'layer_high']!=d[b'layer_low']: spans[kind]+=1
    assert sum(types.values())==sample['nodes']
    rows.append(dict(case=case,nodes=sample['nodes'],edges=sample['edges'],ipins=types['IPIN'],ipin_ratio=types['IPIN']/sample['nodes'],
                     chanx=types['CHANX'],chany=types['CHANY'],chanz=types['CHANZ'],spanning=sum(spans.values()),spanning_chanz=spans['CHANZ'],
                     native_samples=sample['samples'],distinct_cells_sum=sum(sample['distinct_targets']),
                     distinct_cells_min=min(sample['distinct_targets']),distinct_cells_max=max(sample['distinct_targets'])))
write_table(HERE/'audit/native_graphs.csv',rows)
