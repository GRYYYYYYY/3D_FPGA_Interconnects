from study import *
from xml.etree import ElementTree as E
import hashlib,copy
def xmlsha(x):
    return hashlib.sha256(E.tostring(x)).hexdigest()
def audit():
    data={}
    for name,path in CANDIDATES.items():
        root=E.parse(path)
        data[name]=dict(file=str(path),sha256=digest(path),tiles=[t.get('name') for t in root.findall('tiles/tile')],
            tile_sha=xmlsha(root.find('tiles')),segments=[s.attrib for s in root.findall('segmentlist/segment')],
            switch_block=root.find('device/switch_block').attrib)
    save(P/'candidate_audit.json',data)
def architecture(name,holes):
    tree=E.parse(CANDIDATES['COFFE']);r=tree.getroot()
    layout=r.find('layout');auto=copy.deepcopy(layout.find('auto_layout'))
    layout.clear();auto.tag='fixed_layout';auto.attrib=dict(name='p6',width='24',height='24');layout.append(auto)
    for x,y in holes:E.SubElement(auto,'single',dict(type='EMPTY',priority='110',x=str(x),y=str(y)))
    if name in 'AB':
        segs=r.find('segmentlist');segs.remove(segs.find("segment[@name='L16']"))
        for parent in r.iter():
            for child in list(parent):
                if any(child.get(k)=='L16' for k in ('from_type','to_type','segment_name')) or (child.tag in ('from','to') and child.get('type')=='L16'):
                    parent.remove(child)
    dest=P/'architectures'/f'{name}.xml';dest.parent.mkdir(exist_ok=True)
    tree.write(dest,encoding='utf-8',xml_declaration=True)
    return dest
def generate(name,holes=(),constraints=False):
    arch=architecture(name,holes)
    cmd=[READER,arch,CIRCUIT,'--device','p6','--device_width','0','--route_chan_width','300','--target_utilization','0.6','--seed','1','--num_workers','1','--place_algorithm','bounding_box','--pack','--place','--net_file','packed.net','--place_file','fixed.place','--write_rr_graph','rr_graph.xml']
    if constraints:cmd+=['--fix_clusters',P/'anchor.constraints']
    invoke(P/'runs/input'/name,cmd,dict(LD_LIBRARY_PATH=LIBPATH))
def main():
    audit();generate('D')
    baseline=P/'runs/input/D'
    body=[l for l in (baseline/'fixed.place').read_text().splitlines() if l and not l.startswith(('#','Netlist_File','Array size'))]
    (P/'anchor.constraints').write_text('\n'.join(body)+'\n')
    occupied={(int(t[1]),int(t[2])) for l in body if (t:=l.split())}
    # Change only alternating, unused, single-tile CLB sites selected before measuring performance.
    ids={};sites=[]
    for _,el in E.iterparse(baseline/'rr_graph.xml',events=['end']):
        if el.tag=='block_type':ids[el.get('id')]=el.get('name')
        if el.tag=='grid_loc':
            x,y=int(el.get('x')),int(el.get('y'))
            if ids[el.get('block_type_id')]=='clb' and (x,y) not in occupied and (x+y)%2==0:sites.append((x,y))
        el.clear()
    assert sites
    save(P/'vacant_sites.json',sorted(sites))
    for name in 'BAC':generate(name,sites if name in 'AC' else [],True)
if __name__=='__main__':main()
