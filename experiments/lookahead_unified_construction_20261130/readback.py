"""Independent stock VPR FULL route check and STA; save one receipt per route."""
from run_native import here,b,root,sha
import json,os,re,subprocess,sys,time
from pathlib import Path
def check(path):
    inv=json.loads((path/'invocation.json').read_text())
    cmd=inv['command'];template=json.loads((b/'formal/bnn/0/stock/readback/record.json').read_text())['command']
    template[1:3]=cmd[1:3]
    for opt in ['--net_file','--place_file','--read_rr_graph','--route_file','--seed','--route_chan_width','--target_utilization']:
        template[template.index(opt)+1]=cmd[cmd.index(opt)+1]
    wd=path/'readback'
    wd.mkdir(exist_ok=False)
    with (wd/'process.log').open('w') as log:
        t=time.monotonic_ns()
        result=subprocess.run(template,cwd=wd,env=dict(os.environ,LD_LIBRARY_PATH=inv['environment']['LD_LIBRARY_PATH']),stdout=log,stderr=subprocess.STDOUT)
        wall=time.monotonic_ns()-t
    text=(wd/'process.log').read_text(errors='replace')
    delay=re.findall(r'Final critical path delay \(least slack\):\s*([\d.]+)',text)
    wl=re.findall(r'Total wirelength:\s*(\d+)',text)
    full='Completed routing consistency check successfully' in text
    data=dict(command=template,exit=result.returncode,route=sha(path/'routed.route'),wall_ns=wall,full=full,
              cpd=float(delay[-1]) if delay else None,wirelength=int(wl[-1]) if wl else None)
    (wd/'receipt.json').write_text(json.dumps(data,indent=2)+'\n')
    return result.returncode==0 and full and bool(wl) and bool(delay)
if __name__=='__main__':sys.exit(0 if check(Path(sys.argv[1])) else 1)
