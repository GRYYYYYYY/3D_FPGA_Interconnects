from inputs import P
src=P.parents[1]/'accel/lookahead/gemm_bnn_native_completion/source/round6_1/frontier_gpu.cu'
s=src.read_text()
s='#include <cuda.h>\n#include "ipc.hpp"\n'+s
s=s[:s.index('struct DeviceMemory {')]+'#include "gpu_timing.hpp"\n'+s[s.index('__global__ void init'):]
s=s.replace('auto t=Clock::now();\n        init<<<','Events kernels;\n        auto t=Clock::now();\n        init<<<')
for fn in ('init','expand','commit','confirm','advance'):
    import re
    s,count=re.subn(r'^(\s*)('+fn+r'<<<[^\n]+?;)$',r'\1kernels.interval([&](){\2});',s,flags=re.M)
    assert count==1
tag='std::fill_n(stats,a.nj,la::Stats{});'
s=s.replace(tag,tag+'''
        const double kernel_events=kernels.finish(),h2d_events=mem.copies.finish();
        printf("TIMING first_s=%.9f later_s=%.9f free_s=%.9f suballoc_s=%.9f h2d_wall_s=%.9f h2d_event_s=%.9f kernel_event_s=%.9f search_wall_s=%.9f decode_s=%.9f allocations=%u active_bytes=%llu\\n",
          mem.first_alloc_s,mem.allocate_s-mem.first_alloc_s,mem.free_s,mem.suballoc_s,mem.transfer_s,h2d_events,kernel_events,metrics->resident_s,metrics->readback_s,mem.allocations,(unsigned long long)mem.cursor);''')
(P/'build').mkdir(exist_ok=True)
(P/'build/service.cu').write_text(s+'\n#include "service.inc"\n')
