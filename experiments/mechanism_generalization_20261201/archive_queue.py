"""Build a small immutable archive per attempt and preserve failed invocations as well."""
import argparse
from pathlib import Path
import zipfile
from evidence import HERE
def archive(attempt):
    out=HERE/'results';out.mkdir(exist_ok=True)
    name=out/(attempt.name+'-raw.zip')
    with zipfile.ZipFile(name.with_suffix('.tmp'),'w',compression=zipfile.ZIP_DEFLATED) as z:
        for p in sorted(attempt.rglob('*')):
            if p.is_file() and (p.suffix in ('.json','.csv') or p.name in ('process.log','dense_compile.log')):
                z.write(p,p.relative_to(attempt))
    name.with_suffix('.tmp').replace(name)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('attempt',type=Path)
    archive(p.parse_args().attempt)
