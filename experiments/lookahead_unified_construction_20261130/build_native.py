"""Rebuild only the changed TU against the exact V3 timed archive."""
from pathlib import Path
import hashlib,json,shutil,subprocess,sys
here=Path(__file__).resolve().parent
repo=here.parents[1]
src=repo/'accel/lookahead/gemm_bnn_native_completion/source'
old=repo.parent/'3D_FPGA_Interconnects_R6_1/results/lookahead_accel_round6_1_20261109T160000Z/native_build/commands.json'
timed=repo.parent/'3D_FPGA_Interconnects_EXPERIMENT_V3/experiments/dac2027_unified_v3/build/candidate'
profile='--profile' in sys.argv[1:]
build=here/'build'
if profile:build=build/'profile'
build.mkdir(parents=True,exist_ok=True)
commands=json.loads(old.read_text())
cwd,compile=commands[1]
obj=build/'router_lookahead_map_utils.cpp.o'
compile[-1]=str(src/'native_outer/router_lookahead_map_utils.cpp')
compile[compile.index('-o')+1]=str(obj)
if profile:compile.insert(1,'-DLA_PROFILE_PREPARATION')
subprocess.run(compile,cwd=cwd,check=True)
archive=build/'libvpr.a'
shutil.copyfile(timed/'libvpr.a',archive)
subprocess.run(['ar','r',archive,obj],check=True)
cwd,link=commands[-1]
link[link.index(str(old.parent/'libvpr.a'))]=str(archive)
link[link.index('-o')+1]=str(build/'vpr')
subprocess.run(link,cwd=cwd,check=True)
(here/('profile_native_commands.json' if profile else 'native_commands.json')).write_text(json.dumps([compile,link],indent=2)+'\n')
