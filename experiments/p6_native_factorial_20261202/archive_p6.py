from study import *
import zipfile,json,hashlib
def archive(name):
    start=P/'runs'/name
    paths=[p for p in start.rglob('*') if p.is_file() and (p.suffix=='.json' or p.name in
           ('rr_graph.xml','packed.net','fixed.place','process.log','routed.route','wire_map.bin','capture.bin','samples.bin','failure.bin'))]
    raw=P/'raw';raw.mkdir(exist_ok=True)
    manifest={};seen={};out=raw/(name.replace('/','-')+'.zip')
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
        for f in sorted(paths):
            sha=digest(f);key=str(f.relative_to(start))
            if sha not in seen:seen[sha]=key;z.write(f,key)
            manifest[key]=dict(sha256=sha,entry=seen[sha])
        z.writestr('FILE_MANIFEST.json',json.dumps(manifest,indent=1))
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        for sha,entry in seen.items():assert hashlib.sha256(z.read(entry)).hexdigest()==sha
if __name__=='__main__':
    for name in sys.argv[1:]:archive(name)
