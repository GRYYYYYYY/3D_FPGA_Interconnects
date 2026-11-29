"""Index the reviewed manuscript, numerical sources and independently verified software revision."""
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

here=Path(__file__).resolve().parent
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def freeze(implementation):
    if not re.fullmatch(r'[0-9a-f]{40}',implementation):
        raise ValueError('pass the full verified implementation commit')
    rebuild=json.loads((here/'review/rebuild.json').read_text())
    if rebuild['pages']!=7 or not rebuild.get('regenerated_figure_sources_identical'):
        raise ValueError('final clean rebuild required')
    assert rebuild['sha256_pdf']==rebuild['sha256_clean_pdf']==sha(here/'main.pdf')
    assert rebuild['sha256_zip']==sha(here/'anonymous_source.zip')
    with zipfile.ZipFile(here/'anonymous_source.zip') as z:
        reachable=[name for name in z.namelist() if (here/name).is_file()]
    extras=['main.pdf','anonymous_source.zip','package.py','freeze_paper.py','AUTHOR_REVIEW.md',
            'review/CLAIM_EVIDENCE.md','review/VISUAL_REVIEW.md','review/rebuild.json','review/fonts.txt']
    extras += [f'review/page-{i}.png' for i in range(1,8)]
    files={name:sha(here/name) for name in sorted(set(reachable+extras))}
    record=dict(status='awaiting_author_final_review',externally_submitted=False,
                parent_paper='a9a2b1c2598a9b779ac539e6e53a18af55794d49',evidence_commit=implementation,
                body_pages=6,reference_pages=1,files=files)
    manifest=here/'paper_freeze.json'
    manifest.write_text(json.dumps(record,indent=2)+'\n')
    files[manifest.name]=sha(manifest)
    (here/'SHA256SUMS').write_text(''.join(f'{digest}  {name}\n' for name,digest in sorted(files.items())))

if __name__=='__main__':
    freeze(sys.argv[1])
