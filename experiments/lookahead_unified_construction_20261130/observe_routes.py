from run_native import here
from concurrent.futures import ThreadPoolExecutor
import os,json,time,subprocess,sys
import itertools
from pathlib import Path
slots=iter(())
groups=['24-31','32-39','40-47']
pending={}
seen=set()
def run(p,group):
    return subprocess.call(['taskset','-c',group,sys.executable,str(here/'readback.py'),str(p)])
with ThreadPoolExecutor(max_workers=3) as pool:
    while True:
        for f in list(pending):
            if f.done(): groups.append(pending.pop(f)); f.result()
        paths=sorted((here/'runs/formal').glob('*/*/*/receipt.json'))
        candidates=[p.parent for p in paths if p.parent not in seen and not (p.parent/'readback').exists() and json.loads(p.read_text())['exit']==0]
        for p in candidates[:len(groups)]:
            group=groups.pop();seen.add(p);pending[pool.submit(run,p,group)]=group
        if (here/'runs/queue-ended.json').exists() and not candidates and not pending:break
        time.sleep(15)
