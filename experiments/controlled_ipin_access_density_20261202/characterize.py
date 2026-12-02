from common import *
from xml.etree import ElementTree as ET
from collections import Counter
import hashlib
def capacitances(level):
    doc=ET.parse(D/'runs/prepare03'/level/'rr_graph.xml')
    nodes=[(n.get('type'),float(n.find('timing').get('C')),float(n.find('timing').get('R'))) for n in doc.find('rr_nodes')]
    rest={k:hashlib.sha256(ET.tostring(doc.find(k))).hexdigest() for k in ('switches','segments','block_types','grid','channels')}
    return nodes,rest
base,rest=capacitances('I0');rows=[]
for lev in LEVELS:
    data,other=capacitances(lev)
    delta=Counter(a[0] for a,b in zip(base,data) if a[1]!=b[1])
    resist=sum(a[2]!=b[2] for a,b in zip(base,data))
    rows.append(dict(level=lev,changed_C_vs_I0=dict(delta),changed_R=resist,xml_sections_same={k:v==rest[k] for k,v in other.items()}))
save(D/'electrical_controls.json',rows)
