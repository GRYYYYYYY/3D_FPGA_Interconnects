from pathlib import Path
import ctypes,json,os,platform,socket,subprocess,sys,time
from run_native import here,run,sha
case=sys.argv[1]
attempt=sys.argv[2]
folder=here/'runs'/'workers'/attempt
folder.mkdir(parents=True,exist_ok=False)
read=lambda p:Path(p).read_text().strip()
def query(*args):return subprocess.check_output(args,text=True).strip()
cores=set(); cpus=[]
for cpu in sorted(os.sched_getaffinity(0)):
    p=Path(f'/sys/devices/system/cpu/cpu{cpu}')
    key=(read(p/'topology/physical_package_id'),read(p/'topology/core_id'))
    if (p/'node0').exists() and key not in cores:
        cpus.append(cpu);cores.add(key)
    if len(cpus)==8:break
gpu=query('nvidia-smi','--query-gpu=uuid,name,memory.total,driver_version,power.limit,clocks.sm,clocks.mem','--format=csv,noheader,nounits')
env=dict(host=socket.gethostname(),cpu=next(x for x in read('/proc/cpuinfo').splitlines() if x.startswith('model name')),gpu=gpu,
         cpus=cpus,quota=read('/sys/fs/cgroup/cpu.max'),memory=read('/sys/fs/cgroup/memory.max'),cuda=query('nvcc','--version'),
         start=time.time(),case=case)
(folder/'environment.json').write_text(json.dumps(env,indent=2))
assert len(gpu.splitlines())==1 and 'H100' in gpu and len(cpus)==8 and '8462Y+' in env['cpu']
quota,period=map(int,env['quota'].split());assert quota==10*period and int(env['memory'])==200*(1<<30)
os.sched_setaffinity(0,cpus)
mask=ctypes.c_ulong(1)
assert ctypes.CDLL(None).syscall(238,2,ctypes.byref(mask),64)==0
os.environ['CUDA_VISIBLE_DEVICES']=gpu.split(',')[0]
src=here.parents[1]/'accel/lookahead/gemm_bnn_native_completion/source'
if case=='dev':
    cmd=['nvcc','-std=c++17','-O3','-arch=sm_90','--ftz=false','--fmad=false','--shared','-Xcompiler','-fPIC',
         '-I'+str(src/'include'),str(src/'round6_1/frontier_gpu.cu'),'-o',str(here/'build/gpu.so')]
    with (folder/'compile.log').open('w') as f: subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
    env['gpu_so']=sha(here/'build/gpu.so');env['compile']=cmd
    (folder/'environment.json').write_text(json.dumps(env,indent=2))
    for arm in ['generic','GPU_M1','GPU_M2']:
        if run('bnn',arm,0,'qual'):raise RuntimeError('BNN qualification failed '+arm)
elif case=='capacity':
    from batch_profile import execute
    execute()
else:
    os.environ['LA_SOFTWARE_ATTEMPT']=attempt
    from matrix import execute
    which, first, last = case.split('-')
    for repeat in range(int(first),int(last)+1):
        execute(which,repeat)
(folder/'done.json').write_text(json.dumps(dict(end=time.time())))
