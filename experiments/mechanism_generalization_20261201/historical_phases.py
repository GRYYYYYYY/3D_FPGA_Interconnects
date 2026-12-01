"""Keep production and diagnostic observations in separate files and scopes."""
import statistics
from evidence import HERE, OLD, read, table, write_table
source=table(OLD/'phase_breakdown.csv')
formal=[]
profiles=[]
cpu=[]
for case in ('gemm','bnn'):
    for arm in ('generic','GPU_M1','GPU_M2'):
        cells=[r for r in source if r['invocation'].startswith('formal/'+case+'/') and r['invocation'].endswith('/'+arm)]
        assert len(cells)==3
        for r in cells:
            formal.append(dict(case=case,arm=arm,**{k:v for k,v in r.items() if v}))
        key=('gemm_capacity' if case=='gemm' else 'batches')+'/40/'+arm
        r=next(r for r in source if r['invocation']==key)
        rec=read(OLD/'runs'/key/'receipt.json')
        assert rec['map_equal'] and rec['samples_equal']
        profiles.append(dict(case=case,arm=arm,**r))
for case in ('gemm','bnn','lstm'):
    for rep in ('0','1','2'):
        rows={r['arm']:r for r in table(OLD/'formal_raw.csv') if r['case']==case and r['repeat']==rep}
        a,b=rows['M1'],rows['M2']
        assert a['host']==b['host'] and a['map_sha256']==b['map_sha256']
        cpu.append(dict(case=case,repeat=rep,worker=a['host'],compact_s=a['construction_s'],geometric_s=b['construction_s'],
                        compact_over_geometry=float(a['construction_s'])/float(b['construction_s'])))
write_table(HERE/'audit/historical_formal_phases.csv',formal)
write_table(HERE/'audit/historical_diagnostics.csv',profiles)
write_table(HERE/'audit/historical_cpu_pairs.csv',cpu)
