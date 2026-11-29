"""After formal blocks, run the prespecified bounded-batch diagnostic exactly once."""
import time
from run_native import here
while not (here/'runs/queue-ended.json').exists():time.sleep(45)
# Importing allocations takes the same single submitter lock.
import allocations as a
p=here/'ALLOCATION_LEDGER.json'
import json
ledger=json.loads(p.read_text())
if ledger['allocated_upper_s']+7220>43200:raise RuntimeError('insufficient allocation budget')
case='capacity';attempt='capacity-1130-a'
job=a.submit(case,attempt)
receipt=a.observe(job,attempt)
allocated=a.charge(receipt)
ledger['jobs'].append(dict(**receipt,conservative_allocated_s=allocated))
ledger['allocated_upper_s']+=allocated;a.write(p,ledger)
if not (here/'runs/workers'/attempt/'done.json').exists():raise RuntimeError(receipt)
a.write(here/'runs/capacity-ended.json',dict(ended=time.time()))
