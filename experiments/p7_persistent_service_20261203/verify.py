"""Verify P7 evidence on a CPU. Optional unpack recreates only the worker evidence tree."""
import argparse,csv,hashlib,json,zipfile
from pathlib import Path
from collections import Counter
D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
def main(unpack):
    if unpack:unpack.mkdir(parents=True,exist_ok=False)
    sums=(D/'SHA256SUMS').read_text().splitlines()
    for line in sums:
        want,name=line.split('  ',1);assert sha((D/name).read_bytes())==want,name
    with (D/'per_request.csv').open() as stream:rows=list(csv.DictReader(stream))
    assert len(rows)==720 and len(set((r['profile'],r['mode'],r['arm'],r['block'],r['id']) for r in rows))==720
    design=read(D/'requests.json');ins=read(D/'inputs.json');counts=Counter()
    for file in sorted((D/'raw').glob('*.zip')):
        with zipfile.ZipFile(file) as z:
            index=json.loads(z.read('index.json'))
            for h in set(index.values()):assert sha(z.read('sha256/'+h))==h
            def get(name):return json.loads(z.read('sha256/'+index[name]))
            if file.stem.startswith('block-'):
                block=file.stem.split('-')[-1]
                for r in rows:
                    if r['block']!=block:continue
                    q='/'.join((block,r['profile'],r['mode']+r['arm'],r['id']));n=q+'/native'
                    case=r['case'];inp=ins[case];f=get(n+'/receipt.json');rb=get(n+'/readback/receipt.json')
                    assert f['full'] and rb['full'] and f['cpd']==rb['cpd'] and f['wirelength']==rb['wirelength']
                    assert f['wire_map.bin']==inp['expected_map']==index[n+'/wire_map.bin']
                    assert f['routed.route']==inp['expected_route']==index[n+'/routed.route']
                    assert index[q+'/packed.net']==inp['packed_net']
                    ck=get(n+'/check.json');assert all(ck['checks'].values()) and ck['sha']==inp['expected_samples']
                    req=get(q+'/request.json');d=design[r['profile']][int(r['id'])-1]
                    assert req['case']==d['case'] and req['batch']==d['batch'] and req['hit']==bool(int(r['hit']))
                    counts['full_sta']+=1;counts['hits']+=req['hit']
            if unpack and (file.stem.startswith('block-') or file.stem=='worker'):
                for label,h in index.items():
                    rel=Path(label);assert not rel.is_absolute() and '..' not in rel.parts
                    p=unpack/rel;p.parent.mkdir(parents=True,exist_ok=True)
                    with p.open('xb') as out:out.write(z.read('sha256/'+h))
    assert counts['full_sta']==720 and counts['hits']==sum(int(r['hit']) for r in rows)
    assert read(D/'platform/terminal.json')['status']=='job_succeeded'
    print(f'{len(sums)} file digests; 120 sessions; {counts["full_sta"]} independently checked requests; {counts["hits"]} legal hits')
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--unpack-worker',type=Path);main(ap.parse_args().unpack_worker)
