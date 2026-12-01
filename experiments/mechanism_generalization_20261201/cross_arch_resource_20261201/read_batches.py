"""Independently check the native route on the editor CPU as each P3 cold process completes."""
import argparse
import fcntl
from pathlib import Path
import subprocess
import sys
import time

BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent))
from evidence import HERE,OLD,WORK,read
sys.path.insert(0,str(WORK/'scripts'))
from report_native_joint import log_evidence

def verify(root):
    seen=set()
    lockfile=HERE/'runs/cross-arch-resource'/(root.name+'-readback.lock')
    with lockfile.open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        while True:
            paths=sorted(root.glob('*/*/*/*/measured.json'))
            for item in paths:
                if item in seen:continue
                path=item.parent
                measured=read(item)
                record=read(path/'receipt.json')
                receipt=path/'readback/receipt.json'
                if not receipt.exists():
                    subprocess.run([sys.executable,'-B',OLD/'readback.py',path],check=True)
                check=read(receipt)
                assert check['exit']==0 and check['full'] and check['route']==record['routed.route']
                assert (check['cpd'],check['wirelength'])==(record['cpd'],record['wirelength'])
                assert log_evidence(path)['last_observed_overused_nodes']==0
                seen.add(item)
                print(len(seen),path.relative_to(root),flush=True)
            if (root/'complete.json').exists() and len(seen)==read(root/'complete.json')['records']:return
            time.sleep(30)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('attempt')
    a=p.parse_args()
    verify(HERE/'runs/cross-arch-resource'/a.attempt)
