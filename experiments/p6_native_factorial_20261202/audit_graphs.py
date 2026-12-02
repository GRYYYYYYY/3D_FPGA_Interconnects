from study import *
from xml.etree import ElementTree as ET
from collections import Counter
import mmap,re,hashlib,struct
def sha(data):return hashlib.sha256(data).hexdigest()
def dimensions(path):
    data=path.read_bytes()
    segments,=struct.unpack_from('<I',data); count=segments+1
    base=((count+2)//2)*8
    def word(i):return struct.unpack_from('<Q',data,base+i*8)[0]
    def target(i):return i+1+(word(i)>>2 & 0x3fffffff)
    root=target(0);matrix=target(root)
    ptr=word(matrix);assert (ptr&3)==1 and (ptr>>32 & 7)==5 and (ptr>>35)==6
    return list(struct.unpack_from('<6q',data,base+target(matrix)*8))
def topology(c):
    root=P/'runs/input'/c;ref=P/'runs/qualification'/c
    m=read(ref/'samples.json');kinds=[];channels={};pin_locs=[];indeg=0;chan_indeg=0
    with (root/'rr_graph.xml').open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as buf:
        for node in re.finditer(rb'<node ([^>]+)><loc ([^>]+)/>(.*?)</node>',buf,re.S):
            attr=dict(re.findall(rb'(\w+)="([^"]+)"',node[1]+b' '+node[2]))
            n=int(attr[b'id']);assert n==len(kinds)
            kind=attr[b'type'].decode();kinds.append(kind)
            assert attr[b'layer_low']==attr[b'layer_high']==b'0'
            if kind=='IPIN':pin_locs.append(node[2])
            if kind.startswith('CHAN'):
                seg=int(re.search(rb'segment_id="(\d+)"',node[3])[1])
                coords=tuple(int(attr[k]) for k in (b'xlow',b'ylow',b'xhigh',b'yhigh',b'ptc'))
                assert max(coords[:4])<256 and coords[4]<65536
                channels[n]=struct.pack('>BBBBHBBB',*coords,{'CHANX':0,'CHANY':1}[kind],int(attr[b'direction']==b'INC_DIR'),seg)
        edges=[];num_edges=0
        switches={int(i):name for i,name in re.findall(rb'<switch id="(\d+)" name="([^"]+)"',buf)}
        for edge in re.finditer(rb'<edge sink_node="(\d+)" src_node="(\d+)" switch_id="(\d+)"',buf):
            dst,src,sw=map(int,edge.groups());num_edges+=1
            if kinds[dst]=='IPIN':
                indeg+=1
                if src in channels:chan_indeg+=1
            if src in channels and dst in channels:edges.append(channels[src]+channels[dst]+switches[sw]+b'\0')
    kinds=Counter(kinds);pins=kinds['IPIN']
    assert num_edges==m['edges'] and sum(kinds.values())==m['nodes']
    placement=(root/'fixed.place').read_bytes().split(b'\n',1)[1]
    net=re.sub(rb'architecture_id="SHA256:[a-f0-9]{64}"',b'',(root/'packed.net').read_bytes(),count=1)
    dims=dimensions(ref/'ref/wire_map.bin')
    arch=ET.parse(P/'architectures'/f'{c}.xml')
    hashes={k:(sha(ET.tostring(arch.find(k))) if arch.find(k) is not None else None) for k in ('tiles','complexblocklist','segmentlist','switchblocklist','layout','device')}
    counts=dict(case=c,sources=m['samples'],ipins=pins,source_ipin=m['samples']*pins,distinct_sum=sum(m['distinct_targets']),
                nodes=m['nodes'],edges=num_edges,chanx=kinds['CHANX'],chany=kinds['CHANY'],chanz=kinds['CHANZ'],avg_ipin_indegree=indeg/pins,
                chan_ipin_edges=chan_indeg,channel_edges=len(edges),map_dimensions='x'.join(map(str,dims)),placement_sha=sha(placement))
    binds=dict(**hashes,packed_payload_sha=sha(net),ipin_locations_sha=sha(b'\n'.join(sorted(pin_locs))),
               channel_geometry_sha=sha(b''.join(sorted(channels.values()))),channel_edges_sha=sha(b''.join(sorted(edges))),
               sample_channel_geometry=[channels[j[0]].hex() for j in m['jobs']],distinct_per_source=m['distinct_targets'])
    return counts,binds,Counter(edges)
if __name__=='__main__':
    rows=[];controls={};links={}
    for c in CASES:
        row,controls[c],links[c]=topology(c);rows.append(row)
    diffs=[]
    for a,b in [('A','B'),('C','D'),('A','C'),('B','D')]:
        diffs.append(dict(first=a,second=b,channel_edges_only_first=sum((links[a]-links[b]).values()),channel_edges_only_second=sum((links[b]-links[a]).values())))
    write_table(P/'factor_cells.csv',rows);write_table(P/'edge_differences.csv',diffs);save(P/'graph_controls.json',controls)
