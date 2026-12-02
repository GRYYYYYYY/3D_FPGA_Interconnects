from pathlib import Path
from zipfile import ZipFile
import subprocess,json,hashlib,csv,re
import os,sys
root=Path(__file__).resolve().parent.parent/'mechanism_generalization_20261201'
os.chdir(root)
sha='3b59dd40d4c6cf5649459b9797195c1e400ee03e'
def h(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest() if hasattr(hashlib,'file_digest') else hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def tab(p):return list(csv.DictReader(open(p)))
res=Path('results')
# Bind each archived input to the immutable evidence commit.
hashes={}
for p in sorted([*res.rglob('*.zip'),Path('cross_arch_resource_20261201/offline_raw.zip')]):
 with ZipFile(p) as z:assert z.testzip() is None
 assert subprocess.check_output(['git','hash-object',p],text=True).strip()==subprocess.check_output(['git','rev-parse',sha+':experiments/mechanism_generalization_20261201/'+str(p)],text=True).strip()
 hashes[str(p)]=h(p)
d=res/'p3-bnn-gemm-complete'
delivery=read(d/'delivery.json')
assert h(d/'cohorts.json')==delivery['cohorts_sha256']
assert h(res/'p2-h100-1201-c-raw.zip')==delivery['p2_raw_sha256']
p1=read(res/'p1-1201-b/delivery.json');assert h(res/'p1-1201-b-raw.zip')==p1['raw_archive_sha256'] and h(res/'p1-1201-b/P1_RESULTS.md')==p1['rendered_report_sha256']
assert h(Path('cross_arch_resource_20261201/offline_raw.zip'))==read('cross_arch_resource_20261201/offline_receipt.json')['archive']
slices=tab(d/'per_slice_bytes.csv'); formal=tab(d/'full_sta_and_measurements.csv');assert len(slices)==570 and len(formal)==120
for c,v in read(d/'cohorts.json').items():
 p=res/v['raw_archive'];assert hashes[str(p)]==v['raw_sha256']
 with ZipFile(p) as z:
  for i in range(5):
   for n in (4,8,16,40):
    for a in ('B0','B1','B2'):
     k=f'{c}/{i}/{n}/{a}/'
     r,rr,m=[json.loads(z.read(k+x)) for x in ('receipt.json','readback/receipt.json','measured.json')]
     assert r['full'] and rr['full'] and rr['exit']==r['exit']==0 and (rr['cpd'],rr['wirelength'],rr['route'])==(r['cpd'],r['wirelength'],r['routed.route'])
     t=next(x for x in formal if (x['case'],x['arm'],int(x['size']),int(x['rep']))==(c,a,n,i))
     assert t['route_sha256']==rr['route'] and t['sample_sha256']==m['sample_sha256']
     sl=[x for x in slices if (x['case'],x['arm'],int(x['size']),int(x['rep']))==(c,a,n,i)]
     assert [(int(x['first']),int(x['samples'])) for x in sl]==[(j,min(n,40-j)) for j in range(0,40,n)]
     log=z.read(k+'process.log').decode(errors='replace')
     counters=re.findall(r'LA_FRONTIER waves=\d+ device_alloc_bytes=(\d+) h2d_bytes=(\d+)',log)
     assert counters==[(x['cuda_requested_bytes'],x['cuda_h2d_bytes']) for x in sl]
for gpu in (True,False):
 p=res/('p2-h100-1201-c-raw.zip' if gpu else 'p2-cpu/raw.zip')
 with ZipFile(p) as z:
  for c in ('hecate','l1'):
   for i in range(5):
    for a in (('M1','M2') if gpu else ('compact','geometry')):
     k=f'{c}/{i}/{a}/' if gpu else f'{c}/cold/{i}/{a}/'
     r,rr=[json.loads(z.read(k+x)) for x in ('receipt.json','readback/receipt.json')]
     assert r['full'] and rr['full'] and r['exit']==rr['exit']==0 and (r['cpd'],r['wirelength'])==(rr['cpd'],rr['wirelength'])
     if gpu:
      o=json.loads(z.read(k+'output_check.json'));assert o['samples']==(40 if c=='hecate' else 18) and all(o[t] for t in ('missing_mask_equal','array_equal','map_equal'))
terminals=[read(p) for p in ['audit/p1-1201-b-terminal.json','cross_arch_resource_20261201/staged_terminal.json','cross_arch_resource_20261201/gemm_terminal.json']]
assert all('finished' in x['timeline'] and x['status'] in ('job_succeeded','job_failed') for x in terminals)
assert sum(int(x['running_time_ms']) for x in terminals[1:])==delivery['platform_ms']
assert read('audit/DEC02_ARCHIVE_RECHECK.json')==dict(anchor=sha,raw_sha256=hashes,P2_cpu=20,P2_gpu=20,P3_cold=120,P3_slices=570,GEMM_independent_routes=60,terminal_receipts=terminals)
