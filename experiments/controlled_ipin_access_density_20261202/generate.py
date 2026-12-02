from common import *
import re
from xml.etree import ElementTree as ET
base=BASE.read_bytes()
block=re.compile(rb'(<sub_tile name="clb">.*?<fc in_type="frac" in_val=")(0\.15)(")',re.S)
assert len(block.findall(base))==1
out=D/'architectures-planar';out.mkdir(exist_ok=True)
for level,val in LEVELS.items():
    p=out/f'{level}.xml'
    data=block.sub(lambda m:m[1]+val.encode()+m[3],base)
    if p.exists(): assert p.read_bytes()==data
    else:p.write_bytes(data)
    doc=ET.fromstring(data)
    assert doc.find(".//sub_tile[@name='clb']/fc").get('in_val')==val
    run=D/'runs/prepare03'/level
    cmd=[READER,p,CIRCUIT,'--device_width','0','--route_chan_width','100','--target_utilization','0.6',
         '--seed','1','--num_workers','1','--place_algorithm','bounding_box','--pack','--place',
         '--net_file','packed.net','--place_file','fixed.place','--write_rr_graph','rr_graph.xml']
    invoke(run,cmd,dict(LD_LIBRARY_PATH=LIBPATH))
