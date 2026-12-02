from pathlib import Path
import re,csv,hashlib,json,subprocess,zipfile,struct,os
from functools import lru_cache
D=Path(__file__).resolve().parent;E=D.parent;W=E.parent
def phase(prefix):return next(E.glob(prefix+'*'))
M,F,P5,P6,P7=map(phase,['mechanism','controlled','p5_','p6_','p7_'])
def read(p):return json.loads(p.read_text())
def rows(p):return list(csv.DictReader(p.open()))
def dump(name,x):(D/name).write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
@lru_cache(None)
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(4<<20),b''):h.update(b)
    return h.hexdigest()
def cmd(x,wd=W):return subprocess.check_output(x,cwd=wd,text=True,env=dict(os.environ,GIT_OPTIONAL_LOCKS='0',PYTHONDONTWRITEBYTECODE='1')).strip()
def git(*args,wd=W):return cmd(['git',*args],wd)
def check():
    state={};paper=W.parent/'LA_unified_paper';frozen='bdabc4608e1d8684143f748b4d5238b8eed947d1'
    assert git('rev-parse','HEAD',wd=paper)==frozen and not git('status','--short','--','paper/dac2027_unified_v3',wd=paper)
    state['paper']={p:sha(paper/'paper/dac2027_unified_v3'/p) for p in ('main.tex','main.pdf','anonymous_source.zip','anonymous_backend.zip')}
    remote={l.split()[1]:l.split()[0] for l in git('ls-remote','--heads','origin').splitlines()}
    trees=git('worktree','list','--porcelain').split('\n\n')
    state['worktrees']=[dict(l.split(' ',1) for l in x.splitlines() if ' ' in l) for x in trees]
    state['branches']=[dict(local=name,sha=h,remote=remote.get('refs/heads/'+name)) for name,h in (x.split() for x in git('for-each-ref','--format=%(refname:short) %(objectname)','refs/heads').splitlines())]
    anchor='b742e57218aceff252c7db8512593aaaa347828b'
    state['archive_anchor']=anchor;state['remote_research_at_audit']=remote['refs/heads/research/mechanism-generalization-20261201']
    assert remote['refs/heads/paper/dac2027-unified-construction-20261130']==frozen
    state['commits']=git('log','--format=%H %s','4e9f85d315cda60aacaea430b6c368e67aca9a4b..'+anchor).splitlines()
    state['manifests']={}
    for p in (F,P5,P6,P7):
        lines=(p/'SHA256SUMS').read_text().splitlines()
        for l in lines:
            h,n=l.split('  ',1);assert sha(p/n)==h,(p,n)
        state['manifests'][p.name]=len(lines)
    state['verifiers']={}
    for p in (F/'verify_prior_archive.py',P6/'verify_delivery.py',P7/'verify.py'):
        state['verifiers'][p.name]=cmd(['python3','-B',str(p)],p.parent) or 'passed'
    state['full_sta']={};state['raw']={}
    for p in [*M.glob('results/**/*.zip'),M/'cross_arch_resource_20261201/offline_raw.zip',*F.glob('raw/*.zip'),*P5.glob('raw/*.zip'),*P6.glob('raw/*.zip')]:
        with zipfile.ZipFile(p) as z:
            assert z.testzip() is None
            if 'FILE_MANIFEST.json' in z.namelist():
                manifest=json.loads(z.read('FILE_MANIFEST.json'))
                for entry,h in {(o['entry'],o['sha256']) for o in manifest.values()}:assert hashlib.sha256(z.read(entry)).hexdigest()==h
                path={k:v['entry'] for k,v in manifest.items()}
            else:path={n:n for n in z.namelist()}
            passed=0;other=0
            for n,e in path.items():
                if not n.endswith('/readback/receipt.json'):continue
                parent=n.replace('/readback/receipt.json','/receipt.json')
                if parent not in path:other+=1;continue
                a,b=[json.loads(z.read(x)) for x in (path[parent],e)]
                if 'native_full' in a:
                    assert a['native_full'] and a['ok'] and a['map_equal'] and b['full'] and a['exit']==b['exit']==0
                    assert (float(a['cpd'][-1]),int(a['wirelength'][-1]))==(b['cpd'],b['wirelength'])
                    assert len(b['route'])==64
                    passed+=1;continue
                if not all('full' in x and 'cpd' in x and 'wirelength' in x for x in (a,b)):other+=1;continue
                assert a['full'] and b['full'] and (a['cpd'],a['wirelength'])==(b['cpd'],b['wirelength']),(p,n)
                passed+=1
            name=str(p.relative_to(E));state['full_sta'][name]=dict(matched=passed,other_schema=other);state['raw'][name]=sha(p)
    state['bindings']={};checked={}
    def walk(obj):
        if isinstance(obj,dict):
            if 'path' in obj and 'sha256' in obj and isinstance(obj['path'],str):checked[obj['path']]=obj['sha256']
            for k,v in obj.items():
                if k.startswith('/') and isinstance(v,str) and len(v)==64:checked[k]=v
                elif isinstance(v,(list,dict)):walk(v)
        elif isinstance(obj,list):
            for v in obj:walk(v)
    for p in [M/'audit/five_input_binding.json',F/'cpu_runtime_binding.json',P5/'input_binding.json',P5/'runs/h100-a/environment.json',P6/'runs/worker01/runtime.json',P7/'binary_binding.json']:
        walk(read(p))
    for name,h in checked.items():
        p=Path(name);state['bindings'][name]=dict(expected=h,actual=sha(p) if p.is_file() else None)
    state['terminal']=[read(p) for p in [M/'audit/p1-1201-b-terminal.json',*sorted(M.glob('cross*/**/*terminal.json')),*(p/'platform/terminal.json' for p in (F,P5,P6,P7))]]
    state['byte_checks']={}
    for p in (F/'gpu_slice_bytes.csv',M/'results/p3-bnn-gemm-complete/per_slice_bytes.csv'):
        x=rows(p);state['byte_checks'][p.name]=len(x)
        if p.parent==F:assert all(int(r['expected_h2d'])==int(r['observed_h2d']) for r in x)
    for p in (P5,P7):
        slices=rows(p/('slices.csv' if p==P5 else 'per_slice.csv'));ins=read(P7/'inputs.json')
        req={(r['block'],r['profile'],r['mode'],r['arm'],r['id']):r['case'] for r in rows(P7/'per_request.csv')}
        count=0
        for r in slices:
            c=r['case'] if p==P5 else req[tuple(r[k] for k in ('block','profile','mode','arm','id'))]
            batch=int(float(r['samples']));v=ins[c];n,e,pins,cells=v['nodes'],v['edges'],v['ipins'],v['cells']
            qual={'X':F/'runs/qual01/I1','Y':P5/'runs/refY','Z':F/'runs/qual01/I0','W':F/'runs/qual01/I3'}[c]
            with (qual/'ref/capture.bin').open('rb') as f:k=struct.unpack('=7Q',f.read(56))[4]
            sizes=[8*(n+1),16*n,8*e,8*k,4*n]+([4*batch*pins] if r['arm']=='M1' else [28*batch,20*pins])+[24*batch,4*batch]
            assert sum(sizes)==int(float(r['h2d_bytes']))
            t=batch*n;sizes += [8*t,8*t,8*batch*cells,4*t,4*t,4*t,t,4*t,4*t,36*batch,4,4]
            assert sum(sizes)==int(float(r['device_alloc_bytes']))
            count+=1
        state['byte_checks'][p.name]=count
    for name,table,subdir in [('p1-1201-b','cold_phases.csv','primary/'),('p2-h100-1201-c','cold.csv','')]:
        cohort=rows(M/'results'/name/table)
        with zipfile.ZipFile(M/'results'/(name+'-raw.zip')) as z:
            for r in cohort:
                log=z.read(f"{r['case']}/{subdir}{r['rep']}/{r['arm']}/process.log").decode(errors='replace')
                log=re.sub(r'V3_COMPUTE_NS [0-9]+\r?\n','',log)
                actual=re.findall(r'device_alloc_bytes=(\d+) h2d_bytes=(\d+)',log)
                assert actual==[(r['requested_device_bytes'],r['h2d_bytes'])],(r,actual)
        state['byte_checks'][name]=len(cohort)
    count=0
    for c in 'ABCD':
        with (P6/'runs/qualification'/c/'ref/capture.bin').open('rb') as f:_,n,e,j,k,cells,_=struct.unpack('=7Q',f.read(56))
        pins=int(next(r for r in rows(P6/'factor_cells.csv') if r['case']==c)['ipins'])
        for path in (P6/'runs/worker01').glob('*/'+c+'/gpu/*/process.log'):
            mapped=4*n+(4*j*pins if path.parent.name=='compact' else 20*pins+28*j)
            tx=8*(n+1)+16*n+8*e+8*k+28*j+mapped
            alloc=tx+37*n*j+8*j*cells+36*j+8
            assert [(str(alloc),str(tx))]==re.findall(r'LA_FRONTIER waves=\d+ device_alloc_bytes=(\d+) h2d_bytes=(\d+)',path.read_text())
            count+=1
    assert count==40
    state['byte_checks']['P6_native_GPU']=count
    dump('audit_receipt.json',state)
if __name__=='__main__':check()
