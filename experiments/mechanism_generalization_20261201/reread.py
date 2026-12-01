"""Independently validate new routes with the pinned Stock reader outside the measured process."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from evidence import OLD, WORK, digest, read
sys.path.insert(0,str(WORK/'scripts'))
from report_native_joint import log_evidence

def ensure(path):
    r=read(path/'receipt.json')
    if not r['ok']:raise ValueError(('incomplete process',path))
    rr=path/'readback/receipt.json'
    if not rr.exists():
        subprocess.run([sys.executable,'-B',OLD/'readback.py',path],check=True)
    result=read(rr)
    assert result['exit']==0 and result['full'] and result['route']==digest(path/'routed.route')
    assert result['cpd']==float(r['cpd'][0]) and result['wirelength']==int(r['wirelength'][0])
    if log_evidence(path)['last_observed_overused_nodes']!=0:
        raise ValueError(('native routing overuse',path))
    return result
if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('directories',nargs='+',type=Path)
    for directory in args.parse_args().directories:
        ensure(directory.resolve())
