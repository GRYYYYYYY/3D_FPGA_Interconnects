"""Generate full native inputs in a private directory. Run once per architecture."""
from pathlib import Path
import json, os, subprocess, sys
here = Path(__file__).resolve().parent
root = here.parents[2]
arch = here / 'architectures' / (sys.argv[1] + '.xml')
run = here / 'runs' / arch.stem
run.mkdir(parents=True, exist_ok=False)
vtr = root / '3D_FPGA_routing'
cmd = [vtr/'artifacts/bin/baseline/vpr', arch, vtr/'benchmarks/downloads/beyond_flatland/conv_layer_hls.blif',
       '--num_workers','8','--seed','1','--route_chan_width','120','--target_utilization','0.6',
       '--router_algorithm','parallel','--pack','--place','--net_file','packed.net','--place_file','fixed.place',
       '--write_rr_graph','rr_graph.xml']
env = dict(os.environ, LD_LIBRARY_PATH=str(root/'3D_FPGA_Interconnects/data/vpr_runtime_20261025'))
(run/'command.json').write_text(json.dumps(list(map(str,cmd)),indent=2))
with (run/'prepare.log').open('w') as log:
    result = subprocess.run(cmd,cwd=run,env=env,stdout=log,stderr=subprocess.STDOUT)
(run/'exit').write_text(str(result.returncode))
sys.exit(result.returncode)
