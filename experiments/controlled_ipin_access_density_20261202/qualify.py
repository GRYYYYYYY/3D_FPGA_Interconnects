from common import *
import re
import os

def configuration(level, arm, p):
    inputs=D/'runs/prepare03'/level
    inv=read(PREV/'runs/p2/p2-01/l1'/arm/'invocation.json')
    args=inv['command']
    args[1:3]=[str(D/'architectures-planar'/f'{level}.xml'),str(CIRCUIT)]
    for opt, val in {'--net_file':inputs/'packed.net','--place_file':inputs/'fixed.place','--read_rr_graph':inputs/'rr_graph.xml','--route_file':p/'routed.route','--write_router_lookahead':p/'wire_map.bin'}.items():
        args[args.index(opt)+1]=str(val)
    env=inv['environment']
    if arm=='ref':env['R61_CAPTURE']=str(p/'capture')
    if 'LA_SAMPLE_OUTPUT' in env:env['LA_SAMPLE_OUTPUT']=str(p/'samples.bin')
    return args,env

def validate(p,args,rec):
    assert rec['full'] and rec['cpd'] and rec['wirelength'],p
    reader=args.copy()
    reader[0]=str(READER)
    reader.remove('--route')
    i=reader.index('--write_router_lookahead')
    del reader[i:i+2]
    rr=invoke(p/'readback',reader,dict(LD_LIBRARY_PATH=LIBPATH,OMP_NUM_THREADS='8'))
    assert rr['full'] and rr['cpd']==rec['cpd'] and rr['wirelength']==rec['wirelength'],p
    for sub in (p,p/'readback'):
        assert not re.search(r'(?im)^Error(?:\s+\d+)?\s*:',(sub/'process.log').read_text()),sub

def run():
    for level in LEVELS:
        root=D/'runs/qual01'/level
        for arm in ('stock','ref','compact','geometry'):
            p=root/arm
            args,env=configuration(level,arm,p)
            rec=invoke(p,args,env)
            validate(p,args,rec)
            if arm=='ref':save(root/'samples.json',capture(p/'capture.bin'))
            if arm in ('geometry','compact'):
                assert rec['samples.bin']==read(root/'samples.json')['output_sha256']
                assert rec['wire_map.bin']==read(root/'ref/receipt.json')['wire_map.bin']
        save(root/'qualified.json',dict(level=level,arms=4,readbacks=4))
if __name__=='__main__':run()
