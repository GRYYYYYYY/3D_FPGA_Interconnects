"""Summarize P1 allocation/telemetry evidence and preserve independent native tests."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import csv
import sys
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent))
from evidence import HERE,read,write_table,table,digest
from p2_cpu import save

rows=[]
p1=HERE/'runs/p1/p1-1201-b'
for row in table(HERE/'results/p1-1201-b/cold_phases.csv'):
    case,arm,rep=(row[k] for k in ('case','arm','rep'))
    if case not in ('density3','density12') or arm not in ('B1','B2'):continue
    path=p1/case/'primary'/rep/arm/'memory.csv'
    with path.open() as f:
        mib=[int(r[1]) for r in csv.reader(f) if len(r)==3]
    delta=[v-mib[0] for v in mib]
    peak=max(delta)
    rows.append(dict(case=case,arm=arm,rep=rep,requested_bytes=row['requested_device_bytes'],
                     h2d_bytes=row['h2d_bytes'],search_s=row['search_s'],board_peak_delta_mib=peak,
                     observations_at_peak=delta.count(peak),total_observations=len(delta),
                     memory_csv_sha256=digest(path)))
write_table(BASE/'density_memory_audit.csv',rows)
runs=HERE/'runs/cross-arch-resource'
assert read(runs/'observer-cpu-a/complete.json')['verified_processes']==4
assert len(table(BASE/'offline_batch_checks.csv'))==8
with ZipFile(BASE/'offline_raw.zip','w',ZIP_DEFLATED) as z:
    for attempt in ['observer-cpu-a','three-layer-index-a','offline-batch-a','offline-batch-b']:
        for path in sorted((runs/attempt).rglob('*')):
            if path.is_file() and (path.suffix=='.json' or path.name=='process.log'):
                z.write(path,path.relative_to(runs))
save(BASE/'offline_receipt.json',dict(archive=digest(BASE/'offline_raw.zip'),p1_source=digest(HERE/'results/p1-1201-b-raw.zip'),
                                    cpu_observer_runs=4,cpu_batch_checks=8,three_layer_qualified=False))
