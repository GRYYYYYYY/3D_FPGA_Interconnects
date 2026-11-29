"""Matched serialization-free component diagnostic for VTR's separable estimator."""
from run_native import here,v3,b,root,sha
from pathlib import Path
import json,os,shlex,shutil,subprocess,time
src=root/'3D_FPGA_routing/vendor/vtr'
branch='0b912334fdd83bb754b302146ac0d1ec9edc9a0e'
rel=Path('vpr/src/route/router_lookahead/router_lookahead_separable.cpp')
build=here/'build/separable'
build.mkdir(exist_ok=True)
stock=src/'build/vpr'
cfg=stock/'CMakeFiles/libvpr.dir'
cfgs={k:shlex.split(v) for k,v in (line.split(' = ',1) for line in (cfg/'flags.make').read_text().splitlines() if ' = ' in line)}
text=subprocess.check_output(['git','-C',src,'show',f'{branch}:{rel}'],text=True)
key='void SeparableLookahead::compute(const std::vector<t_segment_inf>& segment_inf) {'
assert text.count(key)==1
(build/rel.name).write_text('#include "sep_timer.hpp"\n'+text.replace(key,key+'\nSepTimer total_elapsed;'))
(build/'sep_timer.hpp').write_text((v3/'e2_timer.hpp').read_text().replace('V3ComputeTimer','SepTimer').replace('V3_COMPUTE_NS','SEP_COMPUTE_NS'))
flags=sum([cfgs[k] for k in ['CXX_DEFINES','CXX_INCLUDES','CXX_FLAGS']],[])
tbb=root/'3D_FPGA_Interconnects/results/lookahead_accel_20261108T125500Z/deps/tbb/usr/include'
obj=build/(rel.name+'.o')
subprocess.run(['g++-11',*flags,'-I'+str(src/rel.parent),'-I'+str(tbb),'-c',build/rel.name,'-o',obj],cwd=stock,check=True)
archive=build/'libvpr.a';shutil.copyfile(v3/'build/stock/libvpr.a',archive)
subprocess.run(['ar','r',archive,obj],check=True)
runtime=root/'3D_FPGA_Interconnects/data/vpr_runtime_20261025'
cmd=shlex.split((stock/'CMakeFiles/vpr.dir/link.txt').read_text())
cmd[cmd.index('libvpr.a')]=str(archive);cmd[cmd.index('-o')+1]=str(build/'vpr')
for i,a in enumerate(cmd):
    if a.startswith('/usr/lib/') and 'libtbb' in a:cmd[i]=str(runtime/Path(a).name.replace('.12.5','.12').replace('.2.5','.2'))
cmd.insert(1,'-Wl,-rpath-link,'+str(runtime))
subprocess.run(cmd,cwd=stock,check=True)
for arm in ['map','separable']:
    out=here/'runs/separable'/arm;out.mkdir(parents=True,exist_ok=False)
    inv=json.loads((b/'formal/bnn/0/stock/invocation.json').read_text())
    cmd=inv['command'];cmd[0]=str(build/'vpr')
    idx=cmd.index('--write_router_lookahead');del cmd[idx:idx+2]
    cmd[cmd.index('--router_lookahead')+1]=arm
    for opt,name in [('--net_file','packed.net'),('--place_file','fixed.place')]:
        i=cmd.index(opt)+1;(out/name).symlink_to(Path(cmd[i]).resolve(strict=True));cmd[i]=str(out/name)
    cmd[cmd.index('--route_file')+1]=str(out/'routed.route')
    with (out/'process.log').open('w') as log:
        start=time.monotonic_ns();r=subprocess.run(cmd,cwd=out,env=dict(os.environ,LD_LIBRARY_PATH=str(runtime)),stdout=log,stderr=subprocess.STDOUT)
        wall=time.monotonic_ns()-start
    (out/'receipt.json').write_text(json.dumps(dict(cmd=cmd,binary=sha(build/'vpr'),wall_ns=wall,exit=r.returncode,
        metrics=[line for line in (out/'process.log').read_text().splitlines() if any(k in line for k in ['COMPUTE_NS','Final critical path delay','Total wirelength','Completed routing consistency'])]),indent=2))
