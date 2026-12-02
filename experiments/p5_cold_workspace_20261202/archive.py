from inputs import *
import zipfile,json
from hashlib import sha256
def archive(folder, paths):
    manifest={};seen={};name=P/'raw'/(folder.name+'.zip')
    with zipfile.ZipFile(name,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for p in sorted(paths):
            key=str(p.relative_to(folder));sha=digest(p)
            if sha not in seen:seen[sha]=key;z.write(p,key)
            manifest[key]=dict(sha256=sha,entry=seen[sha])
        z.writestr('FILE_MANIFEST.json',json.dumps(manifest,indent=1))
    with zipfile.ZipFile(name) as z:
        assert z.testzip() is None
        for sha,entry in seen.items():assert sha256(z.read(entry)).hexdigest()==sha
if __name__=='__main__':
    for arg in sys.argv[1:]:
        root=P/arg
        keep={'packed.net','fixed.place','rr_graph.xml','routed.route','wire_map.bin','capture.bin','samples.bin','process.log','service.log'}
        archive(root,[f for f in root.rglob('*') if f.is_file() and (root.name=='build' or f.name in keep or f.suffix=='.json')])
