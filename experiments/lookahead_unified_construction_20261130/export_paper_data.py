"""Copy only manuscript data fields into the anonymous paper worktree."""
from run_native import here,root
from close_analysis import close
import csv,json,shutil,subprocess
dest=root/'LA_unified_paper/paper/dac2027_unified_v3'
def export():
    close()
    for name in ['selection.json','batch_capacity.csv','full_size_memory.csv','BASELINE_MANIFEST.json']:
        shutil.copyfile(here/name,dest/'data'/name)
    for name in ['formal_raw.csv','formal_paired.csv','formal_summary.csv','strong_comparisons.csv']:
        with (here/name).open() as f,(dest/'data'/name).open('w') as out:
            rows=csv.DictReader(f)
            fields=[k for k in rows.fieldnames if k!='host' and not k.endswith('_sha256')]
            writer=csv.DictWriter(out,fieldnames=fields,extrasaction='ignore',lineterminator='\n');writer.writeheader()
            writer.writerows(rows)
    subprocess.run(['python3','construction_figures.py'],cwd=dest,check=True)
    subprocess.run(['python3','publish_results.py'],cwd=dest,check=True)
    paper=dest/'sections/native_results.tex';s=paper.read_text()
    include=r'\input{sections/matched_results}'
    if include not in s:
        anchor=r'\subsection{Activity and sharing opportunities}'
        assert s.count(anchor)==1
        paper.write_text(s.replace(anchor,include+'\n'+anchor))
if __name__=='__main__':export()
