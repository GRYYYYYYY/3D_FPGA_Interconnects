"""Finalize the five-input P1 artifact only after terminal, numerical and route receipts are available."""
import argparse
import json
from statistics import median
import zipfile

from evidence import CASES, HERE, OLD, digest, read, table, write_table
from report_p1 import render


def close(attempt):
    result=HERE/'results'/attempt
    terminal=read(HERE/'audit'/f'{attempt}-terminal.json')
    assert terminal['status'] in ('job_success','job_succeeded','job_completed')
    render(attempt)
    raw=result.parent/(attempt+'-raw.zip')
    stock = {}
    for case in CASES:
        runs = sorted((OLD/'runs/formal'/case).glob('*/stock/readback/receipt.json'))
        refs = [read(p) for p in runs]
        assert len(refs) == 3 and all(r['full'] and r['exit']==0 for r in refs)
        stock[case] = {metric: median(r[metric] for r in refs) for metric in ('cpd','wirelength')}
    routes = []
    with zipfile.ZipFile(raw) as z:
        if z.testzip() is not None:raise RuntimeError('corrupt archive')
        for r in table(result/'cold_phases.csv')+table(result/'production_checks.csv'):
            key=f"{r['case']}/primary/{r['rep']}" if 'rep' in r else f"{r['case']}/production/0"
            key+=f"/{r['arm']}"
            cmd=json.loads(z.read(key+'/invocation.json'))
            src=json.loads(z.read(key+'/receipt.json'))
            check=json.loads(z.read(key+'/readback/receipt.json'))
            assert check['full'] and check['exit']==0 and src['map_equal'] and src['ok']
            assert src['native_full'] and float(src['cpd'][0]) == check['cpd']
            assert int(src['wirelength'][0]) == check['wirelength']
            baseline = stock[r['case']]
            routes.append(dict(case=r['case'], arm=r['arm'], phase=src['phase'], rep=r.get('rep',0),
                               record_path=key, map_sha256=src['map'], route_sha256=check['route'],
                               independent_full=check['full'], cpd_ns=check['cpd'], wirelength=check['wirelength'],
                               stock_median_cpd_ns=baseline['cpd'], stock_median_wirelength=baseline['wirelength'],
                               cpd_vs_stock_pct=100*(check['cpd']/baseline['cpd']-1),
                               wirelength_vs_stock_pct=100*(check['wirelength']/baseline['wirelength']-1)))
            forbidden={'LA_SAMPLE_OUTPUT','LA_CHECK_MAPPING','R61_CAPTURE','R61_VERIFY_CPU'}
            assert not forbidden.intersection(cmd['environment'])
    write_table(result/'full_sta.csv',routes)
    receipt=dict(attempt=attempt,job=terminal['job_id'],terminal=terminal['status'],
                 core_paired_blocks=len(table(result/'paired.csv')),primary_processes=len(table(result/'cold_phases.csv')),
                 production_checks=len(table(result/'production_checks.csv')),raw_archive_sha256=digest(raw),
                 rendered_report_sha256=digest(result/'P1_RESULTS.md'))
    assert receipt['core_paired_blocks']==5*len(CASES)
    (result/'delivery.json').write_text(json.dumps(receipt,indent=2)+'\n')
    return receipt

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('attempt')
    print(close(parser.parse_args().attempt))
