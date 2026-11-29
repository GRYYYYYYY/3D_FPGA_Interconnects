"""Snapshot small immutable raw records and logs. Leave large bound inputs in place."""
from run_native import here,sha
import json,zipfile
from pathlib import Path
include={'receipt.json','invocation.json','environment.json','loader.json','command.json','done.json','memory.csv','process.log','device_tests.txt','prepare.log','compile.log','trace_compile.log','profile_compile.log','exit','queue-ended.json','capacity-ended.json'}
def archive():
    out=here/'raw_records.zip'
    with zipfile.ZipFile(out.with_suffix('.tmp'),'w',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        for p in sorted((here/'runs').rglob('*')):
            if not p.is_symlink() and p.is_file() and p.name in include:
                z.write(p,p.relative_to(here/'runs'))
    out.with_suffix('.tmp').replace(out)
if __name__=='__main__':archive()
