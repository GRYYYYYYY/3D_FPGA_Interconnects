"""Archive the original inputs and outputs once per SHA, and every invocation and log."""
from common import *
import json,zipfile
from hashlib import sha256
def pack(root):
    selected={'invocation.json','process.log','receipt.json','qualified.json','samples.json','check.json',
              'order.json','complete.json','environment.json','packed.net','fixed.place','rr_graph.xml',
              'routed.route','wire_map.bin','samples.bin','capture.bin'}
    files=[p for p in sorted(root.rglob('*')) if p.is_file() and p.name in selected]
    manifest={};seen={}
    path=D/'raw'/(root.name+'.zip')
    path.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for p in files:
            key=str(p.relative_to(root));sha=digest(p)
            if sha not in seen:
                seen[sha]=key;z.write(p,key)
            manifest[key]=dict(sha256=sha,entry=seen[sha])
        z.writestr('FILE_MANIFEST.json',json.dumps(manifest,indent=1))
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        for sha,entry in seen.items():assert sha256(z.read(entry)).hexdigest()==sha
    print(path.name,len(files),len(seen),digest(path))
if __name__=='__main__':
    for arg in sys.argv[1:]:pack(D/'runs'/arg)
