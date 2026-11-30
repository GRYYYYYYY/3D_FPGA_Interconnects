from run_native import here,sha,sample_tail,b
import json,os,subprocess,sys,time
from pathlib import Path
def profile_legacy(case,base):
    from run_native import run
    # B=40 references below use the same dispatcher as the smaller batches.
    baseline_dir=base/'legacy_dense'
    baseline_dir.mkdir(parents=True,exist_ok=False)
    with (baseline_dir/'memory.csv').open('w') as mem:
        monitor=subprocess.Popen(['nvidia-smi','--query-gpu=timestamp,memory.used,memory.free','--format=csv,noheader,nounits','-lms','100'],stdout=mem)
        try:
            rc=run(case,'alt_cuda',0,'memory')
        finally:
            monitor.terminate();monitor.wait()
    readings=[int(line.split(',')[1]) for line in (baseline_dir/'memory.csv').read_text().splitlines() if line.count(',')==2]
    legacy=here/'runs/memory'/case/'0/alt_cuda'
    expected=b/'qualification'/case/'0/alt_cpu/wire_map.bin'
    assert rc==0 and sha(legacy/'wire_map.bin')==sha(expected)
    (baseline_dir/'receipt.json').write_text(json.dumps(dict(exit=rc,max_used_mib=max(readings),baseline_mib=readings[0],sampling_period_ms=100)))

def profile_frontier(case,base,size,arm):
    reference=here/'runs/qual'/case/'0'/arm
    frozen=json.loads((reference/'invocation.json').read_text())
    out=base/str(size)/arm;out.mkdir(parents=True,exist_ok=False)
    cmd=[s.replace(str(reference),str(out)) for s in frozen['command']]
    cmd[0]=str(here/'build/profile/vpr')
    for name in ('rr_graph.xml','fixed.place','packed.net'):
        (out/name).symlink_to((reference/name).resolve(strict=True))
    env=frozen['environment'].copy()
    env.pop('LA_CHECK_MAPPING',None)
    env.update(LA_SAMPLE_OUTPUT=str(out/'samples.bin'),LA_BATCH_SIZE=str(size),
               LA_FRONTIER_LIBRARY=str(here/'build/gpu_profile.so'),VPR_LA_BACKEND=str(here/'build/batch.so'))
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
    ref=b/'qualification'/case/'0/alt_cpu'
    lines=(out/'process.log').read_text().splitlines()
    rec=dict(exit=res.returncode,process_ns=elapsed,sampling_period_ms=100,baseline_mib=measured[0],
             max_used_mib=max(measured),map_equal=sha(out/'wire_map.bin')==sha(ref/'wire_map.bin'),
             samples_equal=sha(out/'samples.bin')==sample_tail(ref/'capture.bin'),
             metrics=[s for s in lines if s.startswith(('LA_FRONTIER','V3_COMPUTE_NS','LA_LIVE','LA_PREPARATION','LA_TARGETS','LA_DEVICE_PREP'))])
    (out/'receipt.json').write_text(json.dumps(rec,indent=2)+'\n')
    assert rec['exit']==0 and rec['map_equal'] and rec['samples_equal']

def execute():
    from matrix import once
    src=here.parents[1]/'accel/lookahead/gemm_bnn_native_completion/source'
    cmd=['nvcc','-std=c++17','-O3','-arch=sm_90','--ftz=false','--fmad=false',
         '--shared','-Xcompiler','-fPIC','-I'+str(src/'include'),str(src/'round6_1/dense_mapped.cu'),
         '-o',str(here/'build/dense_mapped.so')]
    directory=here/'runs/dense_mapped_build';directory.mkdir(exist_ok=False)
    with (directory/'compile.log').open('w') as f:
        status=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
    (directory/'receipt.json').write_text(json.dumps(dict(command=cmd,exit=status.returncode)))
    status.check_returncode()
    testcmd=cmd.copy()
    testcmd[testcmd.index(str(src/'round6_1/dense_mapped.cu'))]=str(src/'round6_1/frontier_gpu.cu')
    testcmd[-1]=str(here/'build/gpu_trace.so')
    testcmd[1:1]=['-DLA_CHECK_DEVICE_WAVES','-I'+str(here)]
    with (directory/'trace_compile.log').open('w') as log:
        subprocess.run(testcmd,stdout=log,stderr=subprocess.STDOUT,check=True)
    profilecmd=testcmd.copy();profilecmd[1]='-DLA_PROFILE_PREPARATION'
    profilecmd[-1]=str(here/'build/gpu_profile.so')
    build_record=dict(command=cmd,exit=status.returncode,trace_command=testcmd,profile_command=profilecmd)
    (directory/'receipt.json').write_text(json.dumps(build_record,indent=2))
    with (directory/'profile_compile.log').open('w') as log:
        subprocess.run(profilecmd,stdout=log,stderr=subprocess.STDOUT,check=True)
    with (directory/'device_tests.txt').open('w') as log:
        subprocess.run([here/'build/backend_test',here/'build/gpu_trace.so'],stdout=log,stderr=subprocess.STDOUT,check=True)
        for library in ('gpu.so','dense_mapped.so'):
            subprocess.run([here/'build/backend_test',here/'build'/library],stdout=log,stderr=subprocess.STDOUT,check=True)
    for arm in ('DENSE_M1','DENSE_M2'):
        once('bnn',arm,0,'qual')
    for case in ('bnn','gemm'):
        base=here/'runs'/('batches' if case=='bnn' else 'gemm_capacity')
        profile_legacy(case,base)
        for size in ((4,16,40) if case=='bnn' else (40,)):
            for arm in (('generic','GPU_M1','GPU_M2') if size==40 else ('generic','GPU_M2')):
                profile_frontier(case,base,size,arm)
    # Measurement uses the frozen uninstrumented VPR, dispatcher and production GPU.
    # Separate native processes above retain the complete samples and device occupancy.
    for size in (4,16,40):
        for arm in ('generic','GPU_M2'):
            cmd=[sys.executable,here/'run_native.py','bnn',arm,str(size),'batch_timing']
            subprocess.run(cmd,check=True)
            actual=here/'runs/batch_timing/bnn'/str(size)/arm/'wire_map.bin'
            assert sha(actual)==sha(b/'qualification/bnn/0/alt_cpu/wire_map.bin')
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
