"""One private, receipt-producing native invocation."""
from pathlib import Path
import socket,hashlib,json,os,resource,struct,subprocess,sys,time
here=Path(__file__).resolve().parent
root=here.parents[2]
v3=root/'3D_FPGA_Interconnects_EXPERIMENT_V3/experiments/dac2027_unified_v3'
b=v3/'allocation_b/run'
c=root/'3D_FPGA_Interconnects_EXPERIMENT_V3_LSTM_RESUME/experiments/dac2027_unified_v3/allocation_c/run'
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(4<<20),b''): h.update(block)
    return h.hexdigest()
def sample_tail(path):
    with path.open('rb') as f:
        magic,n,e,j,k,nc,g=struct.unpack('=7Q',f.read(56))
        f.seek(-8*j*nc,2)
        return hashlib.sha256(f.read()).hexdigest()
def run(case,arm,rep,phase):
    hold=case.startswith('density')
    backend={'M1':'cpu','M2':'cpu','GPU_M1':'gpu','GPU_M2':'gpu','generic':'gpu','DENSE_M1':'dense_mapped','DENSE_M2':'dense_mapped'}
    basearm=arm if arm in ('stock','pipeline','flat','group','alt_cuda') else 'alt_cpu'
    allocation=c if case=='lstm' else b
    template=allocation/'formal'/('bnn' if hold else case)/'0'/basearm/'invocation.json'
    inv=json.loads(template.read_text())
    cmd=inv['command'][:]
    out=here/'runs'/phase/case/str(rep)/arm
    out.mkdir(parents=True,exist_ok=False)
    env=inv['environment'].copy()
    env.pop('CUDA_VISIBLE_DEVICES',None)
    if hold:
        cmd[1:3]=[str(here/'architectures'/f'{case}.xml'),str(root/'3D_FPGA_routing/benchmarks/downloads/beyond_flatland/conv_layer_hls.blif')]
    for opt,name in [('--net_file','packed.net'),('--place_file','fixed.place'),('--read_rr_graph','rr_graph.xml')]:
        i=cmd.index(opt)+1
        source=(here/'runs'/case/name if hold else Path(cmd[i])).resolve(strict=True)
        (out/name).symlink_to(source);cmd[i]=str(out/name)
    for opt,name in [('--route_file','routed.route'),('--write_router_lookahead','wire_map.bin')]:
        cmd[cmd.index(opt)+1]=str(out/name)
    if arm in backend:
        cmd[0]=str(here/'build/vpr')
        env['VPR_LA_BACKEND']=str(here/'build'/f'{backend[arm]}.so')
        if arm!='generic': env['VPR_LA_MAPPING']=arm.split('_')[-1]
        if phase=='qual':
            env['LA_SAMPLE_OUTPUT']=str(out/'samples.bin')
            if arm!='generic': env['LA_CHECK_MAPPING']='1'
    if phase=='batch_timing':
        if case!='bnn' or arm not in ('generic','GPU_M2') or int(rep) not in (4,16,40):
            raise ValueError('unregistered bounded-batch timing')
        env.update(VPR_LA_BACKEND=str(here/'build/batch.so'),
                   LA_FRONTIER_LIBRARY=str(here/'build/gpu.so'),LA_BATCH_SIZE=str(rep))
    if phase=='profile':
        cmd[0]=str(here/'build/profile/vpr')
        if arm in ('M1','M2'):env['VPR_LA_BACKEND']=str(here/'build/cpu_profile.so')
    if arm=='alt_cuda' and hold and phase=='qual':
        env['R61_CAPTURE']=str(out/'capture')
        env['R61_VERIFY_CPU']='1'
    if arm=='ref' and hold: env['R61_CAPTURE']=str(out/'capture')
    (out/'invocation.json').write_text(json.dumps(dict(command=cmd,environment=env,host=socket.gethostname(),affinity=sorted(os.sched_getaffinity(0)),gpu=os.environ.get("CUDA_VISIBLE_DEVICES")),indent=2))
    env=dict(os.environ,**env)
    if phase in ('formal','batch_timing'):
        for f in [Path(cmd[1]),Path(cmd[2]),out/'packed.net',out/'fixed.place',out/'rr_graph.xml']:
            with f.open('rb') as stream:
                while stream.read(8<<20): pass
    loaded=set()
    start=time.monotonic_ns()
    with (out/'process.log').open('w') as log:
        result=subprocess.Popen(cmd,env=env,cwd=out,stdout=log,stderr=subprocess.STDOUT)
        if phase=='qual' and 'VPR_LA_BACKEND' in env:
            maps=Path(f'/proc/{result.pid}/maps')
            while result.poll() is None:
                try:
                    for line in maps.read_text().splitlines():
                        path=line.split()[-1]
                        if path.startswith('/') and ('.so' in path or path==cmd[0]):loaded.add(path)
                except FileNotFoundError:break
                time.sleep(0.1)
        result.wait()
    duration=time.monotonic_ns()-start
    record=dict(exit=result.returncode,process_ns=duration,maxrss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
                binary=sha(Path(cmd[0])),backend=sha(Path(env['VPR_LA_BACKEND'])) if 'VPR_LA_BACKEND' in env else None)
    if loaded:
        record['loaded_backend_observed']=env['VPR_LA_BACKEND'] in loaded
        (out/'loader.json').write_text(json.dumps(sorted(loaded),indent=2))
    if (out/'wire_map.bin').exists(): record['map']=sha(out/'wire_map.bin')
    if (out/'samples.bin').exists(): record['samples']=sha(out/'samples.bin')
    lines=(out/'process.log').read_text(errors='replace').splitlines()
    record['metrics']=[line for line in lines if any(x in line for x in ('LA_LIVE','LA_MAPPING','LA_PREPARATION','LA_TARGETS','LA_DEVICE_PREP','V3_COMPUTE_NS','LA_FRONTIER','Final critical path','Total wirelength','Successfully routed','Completed routing consistency','overused RR nodes'))]
    if arm=='alt_cuda' and phase=='qual' and (out/'capture.bin').exists():
        record['samples']=sample_tail(out/'capture.bin')
    if phase=='qual' and (arm in backend or (arm=='alt_cuda' and hold)):
        ref=(here/'runs/qual'/case/'0/ref' if hold else b/'qualification'/case/'0/alt_cpu')
        record['map_equal']=record.get('map')==sha(ref/'wire_map.bin')
        record['samples_equal']=record.get('samples')==sample_tail(ref/'capture.bin')
    (out/'receipt.json').write_text(json.dumps(record,indent=2)+'\n')
    return result.returncode or int(any(record.get(k) is False for k in ('map_equal','samples_equal')))
if __name__=='__main__': sys.exit(run(*sys.argv[1:]))
