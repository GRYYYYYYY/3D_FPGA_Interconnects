"""Locations and immutable identifiers shared by audit and next-round runners."""
import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1]
BASE = WORK.parent / 'LA_unified_sw'
OLD = BASE / 'experiments/lookahead_unified_construction_20261130'
SOFTWARE = '4e9f85d315cda60aacaea430b6c368e67aca9a4b'
PAPER = 'bdabc4608e1d8684143f748b4d5238b8eed947d1'
CASES = ('gemm', 'bnn', 'lstm', 'density3', 'density12')
ARMS = {'B0':'generic', 'B1':'GPU_M1', 'B2':'GPU_M2', 'B3':'DENSE_M2'}

def read(path):
    return json.loads(path.read_text())

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(4 << 20), b''):
            h.update(block)
    return h.hexdigest()

def table(path):
    with path.open() as f:
        return list(csv.DictReader(f))

def write_table(path, rows):
    with path.open('w') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
