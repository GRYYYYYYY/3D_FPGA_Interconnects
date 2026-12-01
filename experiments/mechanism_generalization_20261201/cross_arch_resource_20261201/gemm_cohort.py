"""Repeat the complete GEMM crossover on one worker using the original frozen order."""
from pathlib import Path
import subprocess
import sys
from p3_batches import HERE, worker_env, read, save, write_table, validate_inputs
original=HERE/'runs/cross-arch-resource/p3-h100-1201-c'
attempt='p3-gemm-1201-d'
root=original.parent/attempt
root.mkdir(parents=True,exist_ok=False)
save(root/'environment.json',worker_env())
inputs=validate_inputs('gemm')
assert inputs==read(original/'gemm-inputs.json')
save(root/'gemm-inputs.json',inputs)
design={k:v for k,v in read(original/'design.json').items() if k.startswith('gemm/')}
assert len(design)==5 and all(len(v)==12 for v in design.values())
save(root/'design.json',design)
rows=[]
for block,combos in design.items():
    case,rep=block.split('/')
    for size,arm in combos:
        subprocess.run([sys.executable,'-B',Path(__file__).with_name('p3_batches.py'),attempt,
                        '--trial',case,rep,str(size),arm],check=True)
        rows.append(read(root/case/rep/str(size)/arm/'measured.json'))
write_table(root/'measured.csv',rows)
save(root/'complete.json',dict(records=len(rows),arms=['B0','B1','B2']))
