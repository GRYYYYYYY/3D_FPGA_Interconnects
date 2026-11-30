"""Copy only manuscript data fields into the anonymous paper worktree."""
from run_native import here,root
from close_analysis import close, formal
import csv,json,shutil,subprocess,sys
dest=root/'LA_unified_paper/paper/dac2027_unified_v3'
def export(include_capacity=True):
    names=['selection.json','BASELINE_MANIFEST.json']
    if include_capacity:
        close()
        names.extend(['batch_capacity.csv','full_size_memory.csv'])
    else:
        formal()
    for name in names:
        shutil.copyfile(here/name,dest/'data'/name)
    for name in ['formal_raw.csv','formal_paired.csv','formal_summary.csv','strong_comparisons.csv']:
        with (here/name).open() as f,(dest/'data'/name).open('w') as out:
            rows=csv.DictReader(f)
            fields=[k for k in rows.fieldnames if k!='host' and not k.endswith('_sha256')]
            writer=csv.DictWriter(out,fieldnames=fields,extrasaction='ignore',lineterminator='\n');writer.writeheader()
            writer.writerows(rows)
    matched_phases=[]
    with (here/'phase_breakdown.csv').open() as f:
        for row in csv.DictReader(f):
            fields=row['invocation'].split('/')
            if len(fields)!=4 or fields[0]!='formal' or fields[1] not in ('gemm','bnn','lstm') or fields[3]!='alt_cuda':
                continue
            matched_phases.append(dict(case=fields[1],repeat=int(fields[2]),build_s=float(row['construction_s']),
                                       **{k:float(row[k]) for k in ('conversion_s','prepare_s','resident_s')}))
    assert len(matched_phases)==9
    (dest/'data/matched_dense_phases.json').write_text(json.dumps(matched_phases,indent=2)+'\n')
    subprocess.run(['python3','construction_figures.py'],cwd=dest,check=True)
    subprocess.run(['python3','publish_results.py'],cwd=dest,check=True)
    paper=dest/'sections/native_results.tex';s=paper.read_text()
    include=r'\input{sections/matched_results}'
    if include not in s:
        anchor=r'\subsection{Activity and sharing opportunities}'
        assert s.count(anchor)==1
        paper.write_text(s.replace(anchor,include+'\n'+anchor))
if __name__=='__main__':export('--formal-only' not in sys.argv[1:])
