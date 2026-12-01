"""Finalize the five-input P1 artifact only after terminal, numerical and route receipts are available."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

from evidence import CASES, HERE, digest, read, table
from report_p1 import render


def close(attempt):
    result=HERE/'results'/attempt
    terminal=read(HERE/'audit'/f'{attempt}-terminal.json')
    assert terminal['status'] in ('job_success','job_succeeded','job_completed')
    render(attempt)
    raw=result.parent/(attempt+'-raw.zip')
    with zipfile.ZipFile(raw) as z:
        if z.testzip() is not None:raise RuntimeError('corrupt archive')
        for r in table(result/'cold_phases.csv')+table(result/'production_checks.csv'):
            key=f"{r['case']}/primary/{r['rep']}" if 'rep' in r else f"{r['case']}/production/0"
            key+=f"/{r['arm']}"
            cmd=json.loads(z.read(key+'/invocation.json'))
            src=json.loads(z.read(key+'/receipt.json'))
            check=json.loads(z.read(key+'/readback/receipt.json'))
            assert check['full'] and check['exit']==0 and src['map_equal'] and src['ok']
            forbidden={'LA_SAMPLE_OUTPUT','LA_CHECK_MAPPING','R61_CAPTURE','R61_VERIFY_CPU'}
            assert not forbidden.intersection(cmd['environment'])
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
