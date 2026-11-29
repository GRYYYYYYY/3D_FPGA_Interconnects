from run_native import here, root, v3,b,c,sha
import json,csv,statistics,re,subprocess
from pathlib import Path
def save(name,data): (here/name).write_text(json.dumps(data,indent=2)+'\n')
def rows(path): return list(csv.DictReader(path.open()))
src=rows(v3/'audit/bindings.csv')
timer=json.loads((v3/'audit/timer_build.json').read_text())
for p,d in timer.items(): src.append({'role':'timed_build','file':p,'expected':d})
seen={}
for r in src:
    p=Path(r['file'])
    if str(p) not in seen: seen[str(p)]=sha(p)
    assert seen[str(p)]==r['expected'],str(p)
save('SOURCE_BINDING.json',{'parent':'11c3911bbe54332fb5d32198511ce1ae1775f9b4','verified_sha256':seen,
    'new_binary':sha(here/'build/vpr'),'cpu_so':sha(here/'build/cpu.so'),'vtr':'0b912334fdd83bb754b302146ac0d1ec9edc9a0e'})
manifest=json.loads((v3/'cases.json').read_text())
for name in ['density3','density12']:
    run=here/'runs'/name
    manifest[name]={str(p):sha(p) for p in [here/'architectures'/f'{name}.xml',run/'rr_graph.xml',run/'packed.net',run/'fixed.place',root/'3D_FPGA_routing/benchmarks/downloads/beyond_flatland/conv_layer_hls.blif']}
save('INPUT_MANIFEST.json',manifest)
phases=[];est={};cpu={};native={}
for case,tree in [('bnn',b),('gemm',b),('lstm',c)]:
    vals={}
    for arm in ('alt_cpu','alt_cuda','stock','flat','group','pipeline'):
        records=[json.loads(p.read_text()) for p in (tree/'formal'/case).glob(f'*/{arm}/record.json')]
        vals[arm]=statistics.mean(r['elapsed_to_exit_ns']*1e-9 if 'elapsed_to_exit_ns' in r else (r['end_ns']-r['begin_ns'])*1e-9 for r in records)
        if arm=='alt_cuda':
            for r in records:
                live=next(x for x in r['dispatch'] if x.startswith('LA_LIVE'))
                phases.append(dict(case=case,repeat=r['repeat'],build_s=r['e2_ns']/1e9,**dict(re.findall(r'(\w+_s)=([\d.]+)',live))))
    opts=['flat','group','pipeline']
    native[case]=min(opts,key=lambda a:statistics.mean(json.loads(p.read_text())['e2_ns'] for p in (tree/'formal'/case).glob(f'*/{a}/record.json')))
    est[case]=vals
    cpu[case]=statistics.mean(json.loads(p.read_text())['wall_ns']/1e9 for p in (tree/'formal'/case).glob('*/*/readback/record.json'))
save('baseline_phases.json',phases)
save('BASELINE_MANIFEST.json',dict(native_arm=native,mean_process_s=est))
main=sum(3*(v['stock']+v[native[k]]+v['alt_cpu']+2*v['alt_cuda']) for k,v in est.items())
extra=3*sum(est[k]['alt_cuda']*2 for k in ('bnn','gemm'))
save('BUDGET.json',dict(max_allocation_s=43200,max_h100=1,original_main_estimate_s=main,
    extra_ablation_estimate_s=extra,holdout_estimate_s=18*30,qualification_and_profiles_reserve_s=5400,
    additional_strong_cpu_s=6*(est['gemm']['alt_cpu']+est['lstm']['alt_cpu']),capacity_and_dense_regression_estimate_s=700,
    basis='Original process means. GPU candidates provisionally cost as dense; holdout proxy 30 s/process. Independent readbacks assigned to CPU.',
    readback_mean_by_input_s=cpu,allocation_receipts=[]))
