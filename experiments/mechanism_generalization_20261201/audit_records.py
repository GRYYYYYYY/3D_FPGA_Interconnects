"""Read immutable artifacts and join raw native invocations to the CPU output and independent route checks."""
import json
import statistics
import subprocess
import zipfile
from evidence import ARMS, BASE, CASES, HERE, OLD, SOFTWARE, digest, read, table, write_table

audit = HERE/'audit'
audit.mkdir(exist_ok=True)
samples = read(OLD/'samples.json')
binding = read(OLD/'DIAGNOSTIC_BINDING.json')
blocks = read(OLD/'MATCHED_INPUT_BINDING.json')['blocks']
records = table(OLD/'formal_raw.csv')
protected = binding['protected_binaries']
assert subprocess.check_output(['git','-C',BASE,'rev-parse','HEAD'],text=True).strip()==SOFTWARE
for name, expected in protected.items():
    assert digest(OLD/'build'/name)==expected, name
for name, expected in binding['conditional_builds'].items():
    assert digest(OLD/name)==expected, name
def git_bytes(name):
    return subprocess.check_output(['git','-C',BASE,'show',SOFTWARE+':experiments/lookahead_unified_construction_20261130/'+name])
assert (OLD/'raw_records.zip').read_bytes()==git_bytes('raw_records.zip')
for name in ['formal_raw.csv','samples.json','MATCHED_INPUT_BINDING.json','DIAGNOSTIC_BINDING.json']:
    assert (OLD/name).read_bytes()==git_bytes(name)
coverage=[]
paired=[]
with zipfile.ZipFile(OLD/'raw_records.zip') as archive:
    assert archive.testzip() is None
    def get(key):
        return json.loads(archive.read(key+'.json'))
    for case in CASES:
        for arm in sorted({r['arm'] for r in records}|set(ARMS.values())):
            rows=[r for r in records if r['case']==case and r['arm']==arm]
            q='qual/'+case+'/0/'+arm
            qual=get(q+'/receipt') if q+'/receipt.json' in archive.namelist() else {}
            if qual.get('samples_equal'):
                assert qual['samples']==samples[case]['output_sha256'] and qual['map_equal']
            for r in rows:
                k='/'.join(('formal',case,r['repeat'],arm))
                inv=get(k+'/invocation')
                rec=get(k+'/receipt')
                rr=get(k+'/readback/receipt')
                assert rec['exit']==rr['exit']==0 and rr['full'] and r['overuse']=='0'
                assert rr['route']==r['route_sha256'] and float(rr['wirelength'])==float(r['wirelength'])
                assert float(rr['cpd'])==float(r['cpd_ns'])
                assert rec['map']==r['map_sha256']
                assert int(next(line.split()[1] for line in rec['metrics'] if line.startswith('V3_COMPUTE_NS')))==round(float(r['construction_s'])*1e9)
                if arm in list(ARMS.values())[:3]:
                    assert rec['map']==qual['map'] and qual['samples_equal']
                    assert rec['binary']==protected['vpr'] and rec['backend']==protected['gpu.so']
                    env=inv['environment']
                    assert env['VPR_LA_BUCKET_SHIFT']=='20' and env['VPR_LA_MODE']=='ALT_BUCKET_FP32_V1'
                    assert env.get('VPR_LA_MAPPING')=={'generic':None,'GPU_M1':'M1','GPU_M2':'M2'}[arm]
                    assert not set(env)&{'LA_SAMPLE_OUTPUT','LA_CHECK_MAPPING','LA_BATCH_SIZE'}
                    assert any('samples=40 contexts=8 ' in s and 'cold_service=1' in s for s in rec['metrics'])
                    assert r['host']==blocks[case+'/'+r['repeat']]['host']
            if rows or qual:
                coverage.append(dict(case=case,arm=arm,formal_n=len(rows),workers=len({r['host'] for r in rows}),qualified_sample_map_in_this_archive=qual.get('samples_equal',''),full_sta=len(rows),mean_s=statistics.mean(float(r['construction_s']) for r in rows) if rows else ''))
        for rep in ('0','1','2'):
            group={r['arm']:r for r in records if r['repeat']==rep and r['case']==case}
            if 'GPU_M1' not in group: continue
            rows=[group[a] for a in ('generic','GPU_M1','GPU_M2')]
            assert len({r['host'] for r in rows})==len({r['binary_sha256'] for r in rows})==len({r['backend_sha256'] for r in rows})==len({r['map_sha256'] for r in rows})==1
            t0,t1,t2=[float(r['construction_s']) for r in rows]
            paired.append(dict(case=case,rep=rep,host=rows[0]['host'],b0_s=t0,b1_s=t1,b2_s=t2,dense_over_compact=t0/t1,compact_over_geometry=t1/t2,dense_to_geometry_reduction=(t0-t2)/t0))
write_table(audit/'coverage.csv',coverage)
write_table(audit/'historical_triplets.csv',paired)
print('audited',len(records),'raw processes;',len(paired),'matched historical triplets')
for case in ('gemm','bnn'):
    rows=[r for r in paired if r['case']==case]
    print(case,{k:round(statistics.mean(r[k] for r in rows),5) for k in list(rows[0])[3:]})
