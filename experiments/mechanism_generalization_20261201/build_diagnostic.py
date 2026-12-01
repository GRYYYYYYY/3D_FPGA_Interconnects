"""Compile the two native timer probes in a private copy of the verified native archive."""
import json
from pathlib import Path
import shutil
import subprocess
from evidence import HERE, OLD, WORK, digest, read

build=HERE/'build/diagnostic'
build.mkdir(parents=True,exist_ok=True)
outer=build/'native_outer'
src=WORK/'accel/lookahead/gemm_bnn_native_completion/source'
shutil.copytree(src/'native_outer',outer,dirs_exist_ok=True)
shutil.copytree(src/'include',build/'include',dirs_exist_ok=True)
v3=WORK.parent/'3D_FPGA_Interconnects_EXPERIMENT_V3/experiments/dac2027_unified_v3'
archive_dir=v3/'build/candidate'
shutil.copyfile(archive_dir/'router_lookahead_map.cpp',outer/'router_lookahead_map.cpp')
shutil.copyfile(v3/'e2_timer.hpp',outer/'e2_timer.hpp')
def insert(name,old,new):
    path=outer/name
    text=path.read_text()
    if text.count(old)!=1:
        raise ValueError((name,old))
    path.write_text(text.replace(old,new))
name='vpr_live.cpp'
insert(name,' if(format) {\n  rr_to_pin.assign',' auto index_start=Clock::now();\n if(format) {\n  rr_to_pin.assign')
insert(name,' mapping.reserve(',''' double index_s=format?seconds(index_start):0.;
 auto source_start=Clock::now();
 mapping.reserve(''')
insert(name,' VTR_LOG("LA_PREPARATION',' double source_s=seconds(source_start);\n VTR_LOG("LA_PREPARATION')
insert(name,' std::vector<la::Cost> out',' auto host_result_start=Clock::now();\n std::vector<la::Cost> out')
insert(name,' unsigned contexts=',''' const double host_result_s=seconds(host_result_start);
 VTR_LOG("MECH_HOST index_s=%.9f source_map_s=%.9f result_alloc_init_s=%.9f\\n",index_s,source_s,host_result_s);
 unsigned contexts=''')
name='router_lookahead_map.cpp'
anchor='    compute_router_wire_lookahead(segment_inf, route_verbosity_, device_model_warnings_);'
insert(name,anchor,anchor+'\n    const auto post_wire=std::chrono::steady_clock::now();')
insert(name,'\n}\n\nvoid MapLookahead::compute_intra_tile()', '''
    VTR_LOG("MECH_FINAL post_wire_s=%.9f\\n",std::chrono::duration<double>(std::chrono::steady_clock::now()-post_wire).count());
}

void MapLookahead::compute_intra_tile()''')
insert(name,'    for (size_t i = 0; i < groups.size(); ++i) {\n        const auto& group = groups[i];\n        util::t_routing_cost_map costs;', '''    const auto post_samples=std::chrono::steady_clock::now();
    for (size_t i = 0; i < groups.size(); ++i) {
        const auto& group = groups[i];
        util::t_routing_cost_map costs;''')
insert(name,'\n}\n\nstatic void set_lookahead_map_costs(unsigned from_layer_num,\n', '''
    VTR_LOG("MECH_FINAL group_write_fill_s=%.9f\\n",std::chrono::duration<double>(std::chrono::steady_clock::now()-post_samples).count());
}

static void set_lookahead_map_costs(unsigned from_layer_num,
''')
old_commands=read(WORK.parent/'3D_FPGA_Interconnects_R6_1/results/lookahead_accel_round6_1_20261109T160000Z/native_build/commands.json')
compile,link=read(OLD/'profile_native_commands.json')
commands=[]
def run(cmd,cwd):
    commands.append([str(cwd),cmd])
    subprocess.run(cmd,cwd=cwd,check=True)
objects=[]
for stem in ['router_lookahead_map_utils.cpp','router_lookahead_map.cpp']:
    obj=str(build/(stem+'.o'))
    cmd=compile.copy()
    cmd[-1]=str(outer/stem)
    cmd[cmd.index('-o')+1]=obj
    run(cmd,old_commands[1][0])
    objects.append(obj)
archive=build/'libvpr.a'
shutil.copyfile(archive_dir/'libvpr.a',archive)
run(['ar','r',str(archive),*objects],build)
link[link.index(str(OLD/'build/profile/libvpr.a'))]=str(archive)
link[link.index('-o')+1]=str(build/'vpr')
run(link,old_commands[-1][0])
data=dict(commands=commands,original_archive=digest(archive_dir/'libvpr.a'),changed_sources={p.name:digest(p) for p in outer.glob('*.cpp')},binary=digest(build/'vpr'))
(HERE/'audit/diagnostic_build.json').write_text(json.dumps(data,indent=2)+'\n')
