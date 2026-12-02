from common import *
from collections import Counter
from hashlib import sha256
from xml.etree import ElementTree as ET
import re
def hashbytes(b):return sha256(b).hexdigest()
def inspect(level):
    root=D/'runs/prepare03'/level
    doc=ET.parse(root/'rr_graph.xml')
    nodes=doc.find('rr_nodes')
    types=[];counts=Counter()
    for node in nodes:
        assert int(node.get('id'))==len(types)
        t=node.get('type');types.append(t);counts[t]+=1
        a=node.find('loc').attrib
        assert a['layer_low']==a['layer_high']=='0'
        if t=='IPIN':
            assert a['xlow']==a['xhigh'] and a['ylow']==a['yhigh'] and a['side'] in ('LEFT','RIGHT','TOP','BOTTOM')
    nonaccess=[];access=[];indegree=0
    for e in doc.find('rr_edges'):
        src,dst,sw=map(int,(e.get('src_node'),e.get('sink_node'),e.get('switch_id')))
        if types[dst]=='IPIN':indegree+=1
        target=access if types[src].startswith('CHAN') and types[dst]=='IPIN' else nonaccess
        target.append((src,dst,sw))
    import struct
    def edgehash(edges):return hashbytes(b''.join(struct.pack('III',*e) for e in sorted(edges)))
    meta=read(D/'runs/qual01'/level/'samples.json')
    n=len(nodes);s=meta['samples'];p=counts['IPIN'];a=len(access)
    assert n==meta['nodes'] and a+len(nonaccess)==meta['edges']
    binds={f:digest(root/f) for f in ('rr_graph.xml','fixed.place','packed.net')}
    binds.update(xml=digest(D/'architectures-planar'/f'{level}.xml'),blif=digest(CIRCUIT),
                 node_records=hashbytes(ET.tostring(nodes)),nonaccess_edges=edgehash(nonaccess),access_edges=edgehash(access),
                 netlist_without_arch_id=hashbytes(re.sub(rb'architecture_id="SHA256:[0-9a-f]{64}"',b'',(root/'packed.net').read_bytes(),count=1)),
                 placement_after_digest=hashbytes((root/'fixed.place').read_bytes().split(b'\n',1)[1]),jobs=meta['jobs'],distinct_per_source=meta['distinct_targets'])
    for node in nodes:
        node.remove(node.find('timing'))
    binds['node_identity_geometry']=hashbytes(ET.tostring(nodes))
    return binds,dict(level=level,clb_fc=LEVELS[level],nodes=n,edges=a+len(nonaccess),ipins=p,chan_to_ipin=a,
                      average_ipin_indegree=indegree/p,access_edges_per_ipin=a/p,ipin_node_ratio=p/n,
                      sampled_sources=s,source_ipin_pairs=s*p,distinct_target_cells_sum=sum(meta['distinct_targets']),
                      chanx=counts['CHANX'],chany=counts['CHANY'],chanz=counts['CHANZ'])
if __name__=='__main__':
    bindings={};rows=[]
    for lev in LEVELS:bindings[lev],row=inspect(lev);rows.append(row)
    save(D/'architecture_bindings.json',bindings)
    write_table(D/'IPIN_ACCESS_STATISTICS.csv',rows)
    for lev in LEVELS:
        for key in ('node_identity_geometry','nonaccess_edges','netlist_without_arch_id','placement_after_digest','jobs','distinct_per_source'):
            assert bindings[lev][key]==bindings['I0'][key],(lev,key)
