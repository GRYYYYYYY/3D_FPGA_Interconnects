from run_native import here,sha,sample_tail,b
import json,os,subprocess,time
from pathlib import Path
def execute():
    for size in (4,16,40):
        for arm in ('generic','GPU_M2'):
            reference=here/'runs/qual/bnn/0'/arm
            frozen=json.loads((reference/'invocation.json').read_text())
            out=here/'runs/batches'/str(size)/arm;out.mkdir(parents=True,exist_ok=False)
            cmd=[s.replace(str(reference),str(out)) for s in frozen['command']]
            for name in ('rr_graph.xml','fixed.place','packed.net'):
                (out/name).symlink_to((reference/name).resolve(strict=True))
            env=frozen['environment'].copy()
            env.pop('LA_CHECK_MAPPING',None)
            env.update(LA_SAMPLE_OUTPUT=str(out/'samples.bin'),LA_BATCH_SIZE=str(size),
                       LA_FRONTIER_LIBRARY=str(here/'build/gpu.so'),VPR_LA_BACKEND=str(here/'build/batch.so'))
            (out/'invocation.json').write_text(json.dumps(dict(command=cmd,environment=env),indent=2))
            env=dict(os.environ,**env)
            with (out/'process.log').open('w') as log,(out/'memory.csv').open('w') as mem:
                monitor=subprocess.Popen(['nvidia-smi','--query-gpu=timestamp,memory.used,memory.free','--format=csv,noheader,nounits','-lms','100'],stdout=mem)
                try:
                    start=time.monotonic_ns()
                    res=subprocess.run(cmd,cwd=out,env=env,stdout=log,stderr=subprocess.STDOUT)
                    elapsed=time.monotonic_ns()-start
                finally:monitor.terminate();monitor.wait()
            measured=[int(s.split(',')[1]) for s in (out/'memory.csv').read_text().splitlines() if s.count(',')==2]
            ref=b/'qualification/bnn/0/alt_cpu'
            lines=(out/'process.log').read_text().splitlines()
            rec=dict(exit=res.returncode,process_ns=elapsed,sampling_period_ms=100,baseline_mib=measured[0],
                     max_used_mib=max(measured),map_equal=sha(out/'wire_map.bin')==sha(ref/'wire_map.bin'),
                     samples_equal=sha(out/'samples.bin')==sample_tail(ref/'capture.bin'),
                     metrics=[s for s in lines if s.startswith(('LA_FRONTIER','V3_COMPUTE_NS','LA_LIVE'))])
            (out/'receipt.json').write_text(json.dumps(rec,indent=2)+'\n')
            assert rec['exit']==0 and rec['map_equal'] and rec['samples_equal']
    # Separate hardware-counter replay; lack of profiler permission is retained.
    import shutil
    profile=here/'runs/hardware_counters'
    profile.mkdir(exist_ok=False)
    ncu=shutil.which('ncu')
    if ncu:
        capture=b/'qualification/bnn/0/alt_cpu/capture.bin'
        cmd=[ncu,'--csv','--page','raw','--metrics','dram__bytes_read.sum,dram__bytes_write.sum',
             '--kernel-name','regex:.*expand.*','--launch-skip','20','--launch-count','1',
             str(here/'build/device_profile'),str(capture),str(here/'build/gpu.so')]
        with (profile/'process.log').open('w') as log:
            res=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
        result=dict(command=cmd,exit=res.returncode,scope='21st BNN expand launch only')
    else:
        result=dict(reason='Nsight Compute executable unavailable in matched image')
    (profile/'receipt.json').write_text(json.dumps(result,indent=2))
