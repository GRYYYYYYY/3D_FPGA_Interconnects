"""Count valid final sample cells by actual target layer, before native fill."""
import json,struct
from run_native import here,b
data=json.loads((here/'samples.json').read_text())
result={}
for case,meta in data.items():
    ref=(here/'runs/qual'/case/'0/ref' if case.startswith('density') else b/'qualification'/case/'0/alt_cpu')
    cells=meta['output_cells']
    assert cells%2==0
    with (ref/'capture.bin').open('rb') as f:
        f.seek(-8*cells*meta['samples'],2)
        counts=[]
        for job in meta['jobs']:
            by_layer=[0,0]
            for i,(d,c) in enumerate(struct.iter_unpack('=2I',f.read(8*cells))):
                if d!=0x7fc00000:by_layer[i//(cells//2)]+=1
            counts.append(dict(source=job[0],source_layer=job[3],native_channel=job[5],recorded_cells_by_target_layer=by_layer))
    result[case]=counts
(here/'reached_layers.json').write_text(json.dumps(result,indent=2)+'\n')
