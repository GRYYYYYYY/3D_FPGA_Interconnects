"""Attribute observed job time and keep conservative setup and retention charges."""
import json
from run_native import here
from summarize_matrix import write_csv

def read(p):
    return json.loads(p.read_text())

def account():
    ledger=read(here/'ALLOCATION_LEDGER.json')
    assert (here/'runs/capacity-ended.json').exists()
    rows=[]
    for job in ledger['jobs']:
        attempt=job['name'].removeprefix('la-unified-')
        worker=here/'runs/workers'/attempt
        env=read(worker/'environment.json')
        block=env['case']
        formal_s=0
        if block not in ('dev','capacity'):
            case,first,last=block.split('-')
            repeats=range(int(first),int(last)+1)
            if attempt=='lstm-1130-a':
                repeats=read(here/'evidence/lstm_stock_failure.json')['accepted_repeats']
            for repeat in repeats:
                formal_s+=sum(read(p)['process_ns']*1e-9 for p in (here/'runs/formal'/case/str(repeat)).glob('*/receipt.json'))
        abandoned_s=sum(read(p)['process_ns']*1e-9 for p in (here/'runs/failed_blocks'/attempt).glob('*/*/*/receipt.json'))
        observed=float(job['running_time_ms'])/1000
        reserve=job['conservative_allocated_s']-observed
        rows.append(dict(attempt=attempt,job_id=job['job_id'],block=block,terminal=job['status'],
                         platform_runtime_s=observed,formal_process_s=formal_s,
                         excluded_incomplete_block_process_s=abandoned_s,
                         setup_qualification_diagnostics_and_gaps_s=observed-formal_s-abandoned_s,
                         extra_conservative_charge_s=reserve,charged_upper_s=job['conservative_allocated_s']))
    upper=sum(row['charged_upper_s'] for row in rows)
    assert upper==ledger['allocated_upper_s'] and upper<=43200
    write_csv('allocation_cost.csv',rows)
    budget=read(here/'BUDGET.json')
    budget.update(allocation_receipts=[row['job_id'] for row in rows],allocated_upper_s=upper,
                  platform_runtime_s=sum(r['platform_runtime_s'] for r in rows),
                  unmatched_submit='dev-1130-a rejected before resource allocation',
                  available_after_release_s=43200-upper)
    (here/'BUDGET.json').write_text(json.dumps(budget,indent=2)+'\n')

if __name__=='__main__':
    account()
