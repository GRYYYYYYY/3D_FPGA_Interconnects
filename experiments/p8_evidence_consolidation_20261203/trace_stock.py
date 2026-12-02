"""Recompile only the pristine Stock sampling translation unit, adding append-only observations."""
from pathlib import Path
import json,subprocess,sys,shlex,shutil,os,hashlib,tarfile
D=Path(__file__).resolve().parent
P6=next(D.parent.glob('p6_native*'))
sys.path.insert(0,str(P6))
from study import validate,read
w=D.parents[1];base=w.parent;b=D/'build';b.mkdir(exist_ok=True)
historical=base/'3D_FPGA_Interconnects_EXPERIMENT_V3/experiments/dac2027_unified_v3'
stock=historical/'build/stock';vendor=base/'3D_FPGA_routing/vendor/vtr'
build=vendor/'build/vpr';cfg=build/'CMakeFiles/libvpr.dir'
flags={k:shlex.split(v) for k,v in (l.split(' = ',1) for l in (cfg/'flags.make').read_text().splitlines() if ' = ' in l)}
flags=[v.replace(str(vendor/'vpr/src'),str(stock/'vpr/src')) for k in ('CXX_DEFINES','CXX_INCLUDES','CXX_FLAGS') for v in flags[k]]
src=stock/'vpr/src/route/router_lookahead/router_lookahead_map_utils.cpp'
with tarfile.open(stock/'pristine.tar') as t:assert t.extractfile(str(src.relative_to(stock))).read()==src.read_bytes()
s=src.read_text().replace('for (RRNodeId sample_node : sample_nodes) {','''for (RRNodeId sample_node : sample_nodes) {
            FILE* observed=fopen("stock-events.bin","ab"); if(!observed) abort();
            const uint32_t tag[]={UINT32_MAX,(uint32_t)size_t(sample_node),(uint32_t)segment_inf.seg_index,(uint32_t)chan_type}; fwrite(tag,sizeof(tag),1,observed);''').replace('                    routing_cost_map[ipin_layer]', '''                    uint32_t row[4]={(uint32_t)size_t(curr_node),(uint32_t)(delta_x*device_ctx.grid.height()+delta_y),0,0};
                    memcpy(row+2,&current.delay,4);memcpy(row+3,&current.congestion_upstream,4);fwrite(row,sizeof(row),1,observed);
                    routing_cost_map[ipin_layer]''').replace('full_device_bb, map_lookahead_add_sample_route_to_table);','full_device_bb, map_lookahead_add_sample_route_to_table); fclose(observed);')
assert s.count('fwrite(')==2
(b/src.name).write_text('#include <cstring>\n'+s)
def run(cmd,cwd=build):subprocess.run(list(map(str,cmd)),cwd=cwd,check=True)
obj=b/(src.name+'.o')
run(['/usr/bin/g++-11',*flags,'-I'+str(src.parent),'-I'+str(base/'3D_FPGA_Interconnects/results/lookahead_accel_20261108T125500Z/deps/tbb/usr/include'),'-c',b/src.name,'-o',obj])
lib=b/'libvpr.a';shutil.copyfile(stock/'libvpr.a',lib);run(['ar','r',lib,obj])
link=shlex.split((build/'CMakeFiles/vpr.dir/link.txt').read_text())
link[link.index('libvpr.a')]=str(lib);link[link.index('-o')+1]=str(b/'vpr')
runtime=base/'3D_FPGA_Interconnects/data/vpr_runtime_20261025'
for i,a in enumerate(link):
    if a.startswith('/usr/lib/') and 'libtbb' in a:link[i]=str(runtime/Path(a).name.replace('.12.5','.12').replace('.2.5','.2'))
link.insert(1,'-Wl,-rpath-link,'+str(runtime));run(link)
source=w/'accel/lookahead/gemm_bnn_native_completion/source';head=(source/'round6_1/bucket61.hpp').read_text()
needle='bool first=std::isnan(out[c].delay);';assert head.count(needle)==1
(b/'bucket61.hpp').write_text(head.replace(needle,'uint32_t row[]={u,(uint32_t)c,bits(s.label[u].delay),bits(s.label[u].congestion)}; fwrite(row,sizeof(row),1,trace_stream);'+needle))
run(['g++','-std=c++17','-O2','-ffp-contract=off','-I'+str(b),'-I'+str(source/'round6_1'),'-I'+str(source/'include'),D/'trace_fixed.cpp','-o',b/'fixed'])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for case in 'CD':
    p=D/'scratch'/case;p.mkdir(parents=True,exist_ok=False)
    hist=P6/'runs/qualification'/case
    args=read(hist/'stock/invocation.json')['command'];env=read(hist/'stock/invocation.json')['environment'];args[0]=str(b/'vpr')
    for k,n in [('--write_router_lookahead','wire_map.bin'),('--route_file','routed.route'),('--net_file','packed.net')]:
        idx=args.index(k)+1
        if k=='--net_file':shutil.copyfile(args[idx],p/n)
        args[idx]=str(p/n)
    with (p/'process.log').open('w') as f:subprocess.run(args,cwd=p,env=dict(os.environ,**env),stdout=f,stderr=subprocess.STDOUT,check=True)
    rec=read(hist/'stock/receipt.json')
    for n in ['routed.route','wire_map.bin']:assert sha(p/n)==rec[n]
    validate(p,args,rec)
    run([b/'fixed',hist/'ref/capture.bin'],p)
    (p/'binding.json').write_text(json.dumps(dict(command=args,environment=env,stock=sha(stock/'vpr_stock'),probe=sha(b/'vpr'),pristine_unit=sha(src),fixed_probe=sha(b/'fixed'),capture=sha(hist/'ref/capture.bin'),route=rec['routed.route'],map=rec['wire_map.bin']),indent=2))
