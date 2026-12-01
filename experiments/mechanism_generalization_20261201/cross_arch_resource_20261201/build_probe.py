"""Build private observation binaries from the qualified P1 archive and its recorded commands."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evidence import HERE, OLD, WORK, digest, read

BASE = Path(__file__).resolve().parent
BUILD = HERE/'build/cross-arch-v1'
BUILD.mkdir(parents=True,exist_ok=False)
old = HERE/'build/diagnostic'
commands = read(HERE/'audit/diagnostic_build.json')['commands']
source = BUILD/'native_outer'
shutil.copytree(old/'native_outer',source)
shutil.copytree(old/'include',BUILD/'include')
# Place all system declarations outside the namespace containing vpr_live.cpp.
impl=source/'router_lookahead_map_utils.cpp'
impl.write_text('#include <sys/mman.h>\n#include <sys/stat.h>\n#include <fcntl.h>\n#include <unistd.h>\n#include <memory>\n'+impl.read_text())
live=source/'vpr_live.cpp'
needle='std::vector<la::Cost> out(jobs.size()*nc);'
replacement=r'''const size_t output_count = jobs.size()*nc;
 const size_t output_bytes = output_count*sizeof(la::Cost);
 const char* sample_path = std::getenv("LA_OBSERVED_RESULT");
 if(!sample_path) throw std::runtime_error("missing shared result");
 const int fd = open(sample_path,O_RDWR|O_CLOEXEC);
 struct stat st;
 if(fd<0 || fstat(fd,&st) || size_t(st.st_size)!=output_bytes) throw std::runtime_error("invalid shared result size");
 void* address = mmap(nullptr,output_bytes,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
 close(fd);
 if(address==MAP_FAILED) throw std::runtime_error("shared result mmap failed");
 struct Mapping { void* address; size_t bytes; ~Mapping(){munmap(address,bytes);} } region{address,output_bytes};
 auto out = static_cast<la::Cost*>(address);
 std::uninitialized_value_construct_n(out,output_count);
 static_assert(std::is_trivially_destructible<la::Cost>::value,"result element must be trivially destructible");
 '''
s=live.read_text()
assert s.count(needle)==1 and s.count('out.data()')==2
live.write_text(s.replace(needle,replacement).replace('out.data()','out'))
vtr=WORK.parent/'3D_FPGA_routing/vendor/vtr'
idx=vtr/'vpr/src/route/rr_graph_generation/rr_node_indices.cpp'
tag='VPR_ERROR(VPR_ERROR_ROUTE, "RR node layer does not match'
assert idx.read_text().count(tag)==1
probe=BUILD/idx.name
probe.write_text(idx.read_text().replace(tag,
    'fprintf(stderr, "INDEX_QUERY layer=%d x=%d y=%d low=%d high=%d node=%zu\\n", tile_loc.layer_num, tile_loc.x, tile_loc.y, int(rr_graph.node_layer_low(inode)), int(rr_graph.node_layer_high(inode)), size_t(inode));\n                    '+tag))
history=[]
def execute(cmd,cwd):
    history.append([str(cwd),list(map(str,cmd))])
    subprocess.run(cmd,cwd=cwd,check=True)
for target, unit in [('observed-vpr',impl),('index-vpr',probe)]:
    cwd,cmd=commands[0]
    cmd=cmd.copy()
    cmd[-1]=str(unit)
    obj=BUILD/(unit.name+'.o')
    cmd[cmd.index('-o')+1]=str(obj)
    cmd.insert(1,'-I'+str(idx.parent))
    execute(cmd,cwd)
    archive=BUILD/(target+'.a')
    shutil.copyfile(old/'libvpr.a',archive)
    execute(['ar','r',archive,obj],BUILD)
    cwd,link=commands[-1]
    link=link.copy()
    link[link.index(str(old/'libvpr.a'))]=str(archive)
    link[link.index('-o')+1]=str(BUILD/target)
    execute(link,cwd)
(BASE/'build_binding.json').write_text(json.dumps(dict(commands=history,base=digest(old/'libvpr.a'),
    binaries={n:digest(BUILD/n) for n in ('observed-vpr','index-vpr')},
    sources={p.name:digest(p) for p in (idx,live,impl)}),indent=2)+'\n')
