"""Reread fresh routes whose previous receipt directories were archived after a failed pair."""
import json
import subprocess
import sys
import time
from run_native import here

def reread():
    manifest=sys.argv[1] if len(sys.argv)>1 else 'lstm_stock_failure.json'
    failure=json.loads((here/'evidence'/manifest).read_text())
    pending=set()
    for archived in failure['excluded_runs']:
        directory=(here/'runs'/archived).parent
        if (directory/'readback/receipt.json').is_file():
            pending.add(here/'runs/formal/lstm'/str(failure['failed_repeat'])/directory.name)
    while pending:
        for path in list(pending):
            if not (path/'receipt.json').is_file():
                continue
            if not (path/'readback').exists():
                subprocess.run([sys.executable,here/'readback.py',path],check=True)
            if (path/'readback/receipt.json').exists():
                receipt=json.loads((path/'readback/receipt.json').read_text())
                if receipt['exit'] or not receipt['full']:
                    raise RuntimeError(path)
                pending.remove(path)
        if pending:
            time.sleep(15)

if __name__=='__main__':
    reread()
