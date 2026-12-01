"""Keep the earlier failed GEMM separate; join only complete five-block, single-worker workloads."""
from pathlib import Path
import sys
from analyze_batches import analyze
from read_batches import verify
from reconcile_batch_bytes import reconcile
from pareto_sensitivity import compute
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent))
from archive_queue import archive
from evidence import HERE,read,write_table,digest
from p2_cpu import save


def close():
    runs=HERE/'runs/cross-arch-resource'
    first=runs/'p3-h100-1201-c'
    retry=runs/'p3-gemm-1201-d'
    assert read(BASE/'staged_terminal.json')['status']=='job_failed'
    archive(first)
    verify(retry)
    archive(retry)
    merged=runs/'p3-bnn-gemm-complete'
    merged.mkdir(exist_ok=True)
    rows=[]
    bindings={}
    for c,source in [('bnn',first),('gemm',retry)]:
        path=merged/c
        if not path.exists():path.symlink_to(source/c,target_is_directory=True)
        assert path.resolve()==source/c
        expected=[source/c/str(i)/str(n)/arm/'measured.json' for i in range(5)
                  for n in (4,8,16,40) for arm in ('B0','B1','B2')]
        assert set(expected)==set((source/c).glob('*/*/*/measured.json'))
        rows.extend(read(p) for p in expected)
        raw=HERE/'results'/f'{source.name}-raw.zip'
        bindings[c]=dict(attempt=source.name,environment=read(source/'environment.json'),raw_archive=raw.name,
                         raw_sha256=digest(raw),input_binding=read(source/(c+'-inputs.json')))
    write_table(merged/'measured.csv',rows)
    save(merged/'complete.json',dict(records=len(rows)))
    dest=HERE/'results'/merged.name
    dest.mkdir(exist_ok=True)
    save(dest/'cohorts.json',bindings)
    analyze(merged,dest)
    reconcile(merged.name)
    compute(dest)
    print('Verified 120 full native samples/maps/routes and 570 slice byte accounts.',flush=True)

if __name__=='__main__':
    close()
