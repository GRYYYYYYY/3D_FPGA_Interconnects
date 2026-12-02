from pathlib import Path
import sys
P=Path(__file__).resolve().parent
PRIOR=P.parent/'controlled_ipin_access_density_20261202'
sys.path.insert(0,str(PRIOR))
from qualify import configuration,validate
from common import READER,LIBPATH,CIRCUIT,VENDOR,PREV,OLD,invoke,save,read,capture,digest,write_table,table
ARCH=VENDOR/'vtr_flow/arch'
CANDIDATES={'k6_N10':ARCH/'timing/k6_N10_40nm.xml','COFFE':ARCH/'COFFE_22nm/k6FracN10LB_mem20K_complexDSP_customSB_22nm.xml','Hecate2D':ARCH/'multi_die/hecate/2d/hecate_2d_k6FracN10LB_mem20K_complexDSP_customSB_7nm.xml'}
CASES='ABCD'
def args_for(c,arm,p):
    args,env=configuration('I1',arm,p)
    args[1]=str(P/'architectures'/f'{c}.xml')
    for flag,name in [('--net_file','packed.net'),('--place_file','fixed.place'),('--read_rr_graph','rr_graph.xml')]:
        args[args.index(flag)+1]=str(P/'runs/input'/c/name)
    args[args.index('--route_chan_width')+1]='300'
    args+=['--device','p6']
    return args,env
