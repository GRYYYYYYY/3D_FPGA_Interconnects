"""Observe one submitted Inspire job and independently read completed routes on the editor CPU."""
import argparse
import fcntl
import json
from pathlib import Path
import subprocess
import sys
import time

from archive_queue import archive
from evidence import CASES, HERE, read
from reread import ensure
from analyze_p1 import summarize

TERMINAL={'job_succeeded','job_success','job_failed','job_stopped','job_terminated','job_completed'}

def save(path, data):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,indent=2)+'\n')
    tmp.replace(path)

def observe(attempt,job):
    local=HERE/'runs/monitor'/attempt
    local.mkdir(parents=True,exist_ok=True)
    lock=(local/'owner.lock').open('w')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    out=HERE/'runs/p1'/attempt
    helper=HERE.parents[3]/'codex/home/skills/inspire-gpu-submit/scripts/inspire_gpu.py'
    seen=set()
    status=None
    next_check=0.
    while True:
        if time.monotonic()>=next_check:
            reply=subprocess.run([sys.executable,helper,'status',job],capture_output=True,text=True)
            if reply.returncode:
                print('Status query:',reply.stderr.strip(),flush=True)
            else:
                response=json.loads(reply.stdout)['Result']
                assert response['job_id']==job
                record={k:response.get(k) for k in ('job_id','name','status','timeline','running_time_ms','stop_reason','created_at')}
                save(local/'platform.json',record)
                if status!=record['status']:
                    status=record['status'];print(status,flush=True)
            next_check=time.monotonic()+120
        receipts=sorted(out.glob('*/primary/*/*/receipt.json'))+sorted(out.glob('*/production/*/*/receipt.json'))
        for p in receipts:
            if p in seen:continue
            try: data=read(p)
            except json.JSONDecodeError:continue
            if data['ok']:
                ensure(p.parent)
            seen.add(p)
            print('read',p.relative_to(out),flush=True)
            break
        else:
            if status in TERMINAL:
                archive(out)
                if status not in {'job_succeeded','job_success','job_completed'}:
                    raise RuntimeError(f'platform terminal state {status}')
                assert all((out/c/'complete.json').exists() for c in CASES)
                summarize(out)
                save(HERE/'audit'/f'{attempt}-terminal.json',read(local/'platform.json'))
                print('all five cases aggregated',flush=True)
                return
            time.sleep(30)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('attempt')
    p.add_argument('job')
    a=p.parse_args()
    observe(a.attempt,a.job)
