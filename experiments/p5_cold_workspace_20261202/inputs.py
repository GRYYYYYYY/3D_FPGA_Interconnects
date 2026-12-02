from pathlib import Path
import sys, shutil
P=Path(__file__).resolve().parent
OLDST=P.parent/'controlled_ipin_access_density_20261202'
sys.path.insert(0,str(OLDST))
from qualify import configuration, validate, invoke, LIBPATH, READER, CIRCUIT, capture, read, save, digest, PREV, OLD
ARCH=OLDST/'architectures-planar/I1.xml'
DATA={'X':OLDST/'runs/prepare03/I1','Y':P/'runs/inputY'}
REF={'X':OLDST/'runs/qual01/I1','Y':P/'runs/refY'}

def native(case,arm,p):
    args,env=configuration('I1',arm,p)
    for flag,name in [('--read_rr_graph','rr_graph.xml'),('--net_file','packed.net'),('--place_file','fixed.place')]:
        args[args.index(flag)+1]=str(DATA[case]/name)
    if case=='Y':args[args.index('--target_utilization')+1]='0.40'
    return args,env

if __name__=='__main__':
    cmd=[READER,ARCH,CIRCUIT,'--device_width','0','--route_chan_width','100','--target_utilization','0.40','--seed','1','--num_workers','1','--place_algorithm','bounding_box','--pack','--place','--net_file','packed.net','--place_file','fixed.place','--write_rr_graph','rr_graph.xml']
    invoke(DATA['Y'],cmd,dict(LD_LIBRARY_PATH=LIBPATH))
    for arm in ('stock','ref','compact','geometry'):
        p=REF['Y']/arm
        args,env=native('Y',arm,p)
        rec=invoke(p,args,env);validate(p,args,rec)
        if arm=='ref':save(REF['Y']/'samples.json',capture(p/'capture.bin'))
        if arm in ('compact','geometry'):
            assert rec['samples.bin']==read(REF['Y']/'samples.json')['output_sha256']
            assert rec['wire_map.bin']==read(REF['Y']/'ref/receipt.json')['wire_map.bin']
    save(P/'input_binding.json',{k:dict(files={str(f):digest(f) for f in [ARCH,CIRCUIT,*(v/n for n in ['rr_graph.xml','packed.net','fixed.place'])]},samples=read(REF[k]/'samples.json')) for k,v in DATA.items()})
