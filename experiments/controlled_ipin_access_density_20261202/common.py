from pathlib import Path
import sys
D=Path(__file__).resolve().parent
PREV=D.parent/'mechanism_generalization_20261201'
sys.path.insert(0,str(PREV))
from evidence import OLD, digest, read, write_table, table
from p2_cpu import VTR, LIBPATH, invoke, save, capture
VENDOR=VTR/'vendor/vtr'
CIRCUIT=VENDOR/'vtr_flow/benchmarks/blif/diffeq.blif'
BASE=VENDOR/'vtr_flow/arch/timing/k6_N10_40nm.xml'
READER=VTR/'artifacts/bin/baseline/vpr'
LEVELS={'I0':'0.10','I1':'0.20','I2':'0.30','I3':'0.40'}
