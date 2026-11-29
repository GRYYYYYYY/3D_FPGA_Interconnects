"""Build anonymous PDF and reproduce it from the exact archive in a clean directory."""
import argparse
import hashlib,json,os,re,shutil,subprocess,tempfile,zipfile
from pathlib import Path
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--check-submission-pages', action='store_true',
                    help='Check the six body pages and one reference page before submission.')
options = parser.parse_args()
here=Path(__file__).resolve().parent
review=here/'review';review.mkdir(exist_ok=True)
def run(args,cwd):
    return subprocess.check_output(args,cwd=cwd,text=True,stderr=subprocess.STDOUT)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
files=[here/p for p in ['main.tex','references.bib','IEEEtran.cls','IEEEtran.bst','algorithm2e.sty','ifoddpage.sty','relsize.sty']]
pending=[here/'main.tex']
while pending:
    parent=pending.pop()
    for name in re.findall(r'\\(?:input|tableinput)\{([^{}]+)\}',parent.read_text()):
        child=here/(name if name.endswith('.tex') else name+'.tex')
        if child not in files:
            files.append(child)
            pending.append(child)
for path in files:
    assert not any(s in path.read_text(errors='replace') for s in ['/inspire/','guoruiyuan','GRYYYYYYY']),path
args=['latexmk','-g','-pdf','-interaction=nonstopmode','-halt-on-error','main.tex']
archive=here/'anonymous_source.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for p in files:
        info=zipfile.ZipInfo(p.relative_to(here).as_posix(),date_time=(2026,11,18,0,0,0))
        info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,p.read_bytes())
    extras=[here/'anonymous_backend.zip',here/'construction_figures.py',here/'publish_results.py',*sorted((here/'data').glob('*'))]
    for p in extras:
        if p.suffix!='.zip':
            assert not any(s in p.read_text() for s in ['/inspire/','guoruiyuan','GRYYYYYYY']),p
        info=zipfile.ZipInfo(p.relative_to(here).as_posix(),date_time=(2026,11,30,0,0,0))
        info.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(info,p.read_bytes())
    z.writestr(zipfile.ZipInfo('BUILD.txt', date_time=(2026,11,18,0,0,0)),'Use TeX Live 2026 with TikZ, PGFPlots and Latin Modern fonts. Regenerate the phase figure with python3 construction_figures.py and the matched figures and tables with python3 publish_results.py when formal_raw.csv is present in data/. Then run SOURCE_DATE_EPOCH=1794960000 FORCE_SOURCE_DATE=1 latexmk -pdf main.tex. The IEEEtran and algorithm packages are included. The independent implementation and bounded tests are in anonymous_backend.zip. Run sh BUILD.sh in its extracted directory. On an H100 with CUDA 12.8, RUN_GPU_TESTS=1 sh BUILD.sh also executes the bounded device differential tests.\n')
os.environ['SOURCE_DATE_EPOCH']='1794960000'
os.environ['FORCE_SOURCE_DATE']='1'
run(args,here)
with tempfile.TemporaryDirectory() as tmp:
    clean=Path(tmp)
    with zipfile.ZipFile(archive) as z:z.extractall(clean)
    run(['python3','construction_figures.py'],clean)
    if (clean/'data/formal_raw.csv').is_file():
        run(['python3','publish_results.py'],clean)
    assert all(sha(clean/p.relative_to(here))==sha(p) for p in files)
    run(args,clean)
    text=run(['pdftotext','-layout','main.pdf','-'],clean)
    assert text==run(['pdftotext','-layout','main.pdf','-'],here)
    info=run(['pdfinfo','main.pdf'],clean)
    fonts=run(['pdffonts','main.pdf'],clean)
    log=(clean/'main.log').read_text(errors='replace')
    assert not re.search(r'Overfull \\[hv]box|LaTeX Warning: (Reference|Citation).*undefined',log)
    assert not re.search(r'^Author:[ \t]*\S',info,re.M)
    assert not re.search(r'\bAnonymous\s+Authors?\b',text,re.I)
    assert not any(s in text for s in ['??','/inspire/','guoruiyuan','GRYYYYYYY'])
    assert all(l.split()[-5]=='yes' for l in fonts.splitlines()[2:]) and 'Type 3' not in fonts
    receipt=dict(compiler=run(['pdflatex','--version'],clean).splitlines()[0],complete_anonymous_source=True,
                 pages=int(re.search(r'Pages:\s+(\d+)',info)[1]),clean_text_identical=True,regenerated_figure_sources_identical=True,embedded_fonts=True,
                 overfull_boxes=0,unresolved_references=0,sha256_pdf=sha(here/'main.pdf'),
                 sha256_clean_pdf=sha(clean/'main.pdf'),sha256_zip=sha(archive),files={p.relative_to(here).as_posix():sha(p) for p in files})
    if options.check_submission_pages:
        assert receipt['pages'] == 7
        references = run(['pdftotext','-raw','-f','7','-l','7','main.pdf','-'],clean)
        assert references.lstrip().startswith('REFERENCES')
    assert receipt['sha256_pdf']==receipt['sha256_clean_pdf']
    (review/'rebuild.json').write_text(json.dumps(receipt,indent=2)+'\n')
    (review/'fonts.txt').write_text(fonts)
    print({k:v for k,v in receipt.items() if k!='files'})
run(['pdftoppm','-scale-to','1100','-png','main.pdf','review/page'],here)
