"""Qualify the other two actual vendor families; keep their data outside the four-cell fit."""
from study import *
from qualify_cases import qualify
from measure_p6 import trial
import xml.etree.ElementTree as E
import random,os,copy
def run(c,family):
    tree=E.parse(CANDIDATES[family]);layout=tree.find('layout')
    fixed=copy.deepcopy(layout.find('auto_layout'));layout.clear()
    fixed.tag='fixed_layout';fixed.attrib=dict(name='p6',width='24',height='24');layout.append(fixed)
    xml=P/'architectures'/f'{c}.xml';tree.write(xml,encoding='utf-8',xml_declaration=True)
    cmd=[READER,xml,CIRCUIT,'--device','p6','--device_width','0','--route_chan_width','300','--target_utilization','0.6',
         '--seed','1','--num_workers','1','--place_algorithm','bounding_box','--pack','--place','--net_file','packed.net','--place_file','fixed.place','--write_rr_graph','rr_graph.xml']
    invoke(P/'runs/input'/c,cmd,dict(LD_LIBRARY_PATH=LIBPATH))
    qualify(c)
    root=P/'runs/family_screen'/c;root.mkdir(parents=True,exist_ok=False)
    rng=random.Random(202612026)
    order=[]
    for rep in range(5):
        arms=['compact','geometry'];rng.shuffle(arms)
        order.extend((rep,a) for a in arms)
    save(root/'order.json',order)
    for rep,a in order:trial(c,a,'cpu',root/str(rep)/a)
    save(root/'complete.json',dict(family=family,trials=len(order),placement='independent'))
if __name__=='__main__':
    os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:8])
    run(*sys.argv[1:])
