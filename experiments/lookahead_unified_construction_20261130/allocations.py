"""Serial one-H100 allocation owner; service receipts determine cumulative charge."""
from run_native import here
import fcntl,json,subprocess,sys,time
from pathlib import Path
helper=here.parents[3]/'codex/home/skills/inspire-gpu-submit/scripts/inspire_gpu.py'
queue=here/'runs/queue'
queue.mkdir(parents=True,exist_ok=True)
lock=(queue/'owner.lock').open('w')
fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
def write(p,data):
    tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(data,indent=2)+'\n');tmp.replace(p)
def query(job):
    cmd=[sys.executable,helper,'status',job]
    while True:
        answer=subprocess.run(cmd,text=True,capture_output=True)
        if answer.returncode==0:
            break
        if 'invalid_grant' not in answer.stderr:
            raise RuntimeError(answer.stderr.strip())
        marker=queue/'authentication-needed.json'
        if not marker.exists():
            write(marker,dict(job=job,observed_at=time.time(),reason='invalid_grant'))
        time.sleep(45)
    marker=queue/'authentication-needed.json'
    if marker.exists():
        marker.rename(queue/f'authentication-restored-{int(time.time())}.json')
    val=json.loads(answer.stdout)['Result']
    return {k:val.get(k) for k in ['job_id','name','status','timeline','running_time_ms','stop_reason']}
def observe(job,attempt):
    while True:
        s=query(job);write(queue/f'{attempt}.json',s)
        if s['status'] in ['job_succeeded','job_success','job_failed','job_stopped','job_terminated','job_completed']:
            break
        time.sleep(35)
    return s
def charge(s):
    line=s.get('timeline') or {}
    # Count at least running time plus worker setup/retention reserve.
    start=int(line.get('resource_prepared') or line.get('run') or line['created'])
    end=max([int(v) for v in line.values() if v])
    return max((end-start)/1000,int(s.get('running_time_ms') or 0)/1000)+120
def submit(case,attempt):
    previous=queue/f'submit-{attempt}.json'
    if previous.exists():
        return json.loads(previous.read_text())['submission']['Result']['job_id']
    subprocess.run([sys.executable,here/'job.py',case,attempt],check=True)
    spec=here/f'job-{attempt}.json'
    for action in ('validate','submit'):
        p=queue/f'{action}-{attempt}.json'
        if action=='submit' and p.exists():
            # A missing ID in an earlier receipt needs manual reconciliation.
            return json.loads(p.read_text())['submission']['Result']['job_id']
        with p.open('x' if action=='submit' else 'w') as f:
            subprocess.run([sys.executable,helper,action,spec,*(['--confirm'] if action=='submit' else [])],stdout=f,check=True)
    return json.loads(p.read_text())['submission']['Result']['job_id']
def main():
    ledger_path=here/'ALLOCATION_LEDGER.json'
    saved=json.loads(ledger_path.read_text()) if ledger_path.is_file() else dict(allocated_upper_s=0,jobs=[])
    spent=saved['allocated_upper_s']
    ledger=saved['jobs']
    if sum(j['conservative_allocated_s'] for j in ledger)!=spent:
        raise RuntimeError('inconsistent cumulative allocation receipt')
    completed={j['name']:j for j in ledger}
    for case,attempt in [('dev','dev-1130-b'),('bnn-0-2','bnn-1130-a'),('gemm-0-1','gemm01-1130-a'),
        ('gemm-2-2','gemm2-1130-a'),('lstm-0-2','lstm-1130-a'),('lstm-1-2','lstm12-1130-b'),('lstm-2-2','lstm2-1130-c'),('density3-0-2','density3-1130-a'),('density12-0-2','density12-1130-a')]:
        if 'la-unified-'+attempt in completed:
            if completed['la-unified-'+attempt]['status']=='job_failed':
                failures=list((here/'runs/failed_blocks'/attempt).glob('lstm/*/stock/receipt.json'))
                if failures and all(json.loads(f.read_text())['exit']==-11 for f in failures):
                    continue
            if not (here/'runs/workers'/attempt/'done.json').exists():
                raise RuntimeError('previously charged block incomplete: '+attempt)
            continue
        if case=='dev':job='job-2774e664-efd7-4a02-adf0-ec8be2cb1398'
        else:
            if spent+7220>43200:raise RuntimeError('allocation cap; shorten the next genuine block')
            job=submit(case,attempt)
        s=observe(job,attempt)
        spent+=charge(s);ledger.append(dict(**s,conservative_allocated_s=charge(s)))
        write(here/'ALLOCATION_LEDGER.json',dict(allocated_upper_s=spent,jobs=ledger))
        if not (here/'runs/workers'/attempt/'done.json').exists():
            if attempt=='lstm2-1130-c':
                write(here/'runs/incomplete-lstm-final.json',s)
                continue
            raise RuntimeError(f'worker incomplete: {s}')
    write(here/'runs/queue-ended.json',dict(ended=time.time()))
if __name__=='__main__':main()
