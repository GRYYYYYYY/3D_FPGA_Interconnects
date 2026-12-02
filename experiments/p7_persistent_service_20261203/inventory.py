from sources import *
from collections import Counter
v=D.parents[2]/'3D_FPGA_routing';src=v/'results/sweep_prepare_v4.json'
out=[]
for job in read(src)['jobs']:
    path=Path(job['output'])/'manifest.json';m=read(path)
    out.append(dict(circuit=job['circuit'],status=job['state'],process_created_utc=m['utc'],path=str(path),sha256=digest(path),
             arch_sha=digest(Path(job['arch'])),writes_graph='--write_rr_graph' in m['command'],uses_cache='--read_router_lookahead' in m['command'],
             file_digests_disabled='--verify_file_digests' in m['command'] and m['command'][m['command'].index('--verify_file_digests')+1]=='off'))
save(D/'research_sweep_inventory.json',dict(source=str(src),sha=digest(src),requests=out))
