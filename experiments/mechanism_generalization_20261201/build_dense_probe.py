"""Add allocation and H2D timers to the qualified dense-traversal comparison, keeping its kernels intact."""
import json
import subprocess
from evidence import HERE, WORK, OLD, digest, read

src=WORK/'accel/lookahead/gemm_bnn_native_completion/source'
build=HERE/'build/diagnostic'
build.mkdir(parents=True,exist_ok=True)
source=src/'round6_1/dense_mapped.cu'
text=source.read_text()
def replace(old,new):
    global text
    assert text.count(old)==1,old
    text=text.replace(old,new)
replace('    std::vector<void*> items;', '''    std::vector<void*> items;
    double allocate_s=0,transfer_s=0;
    size_t requested=0,h2d=0;''')
replace('        T* p=alloc<T>(count);','''        auto begin=Clock::now();
        T* p=alloc<T>(count);
        allocate_s+=seconds(begin);
        requested+=count*sizeof(T);''')
replace('        if(src&&count)CK(cudaMemcpy(p,src,count*sizeof(T),cudaMemcpyHostToDevice));','''        if(src&&count){
            begin=Clock::now();
            CK(cudaMemcpy(p,src,count*sizeof(T),cudaMemcpyHostToDevice));
            transfer_s+=seconds(begin);
            h2d+=count*sizeof(T);
        }''')
replace('        std::vector<U> packed(cells);','''        std::printf("LA_DEVICE_PREP allocation_s=%.9f h2d_wall_s=%.9f\\n",buffers.allocate_s,buffers.transfer_s);
        std::printf("LA_DENSE waves=%u device_alloc_bytes=%zu h2d_bytes=%zu\\n",waves,buffers.requested,buffers.h2d);
        std::vector<U> packed(cells);''')
# Print after measurements; diagnostics must not charge the log IO to readback.
prefix=text.index('        std::printf("LA_DEVICE_PREP')
end=text.index('        std::vector<U> packed',prefix)
lines=text[prefix:end]
text=text[:prefix]+text[end:]
insert='        if(auto path=std::getenv("LA_SAMPLE_OUTPUT"))'
replace(insert,lines+insert)
unit=build/'dense_profile.cu';unit.write_text(text)
cmd=read(OLD/'runs/dense_mapped_build/receipt.json')['command'].copy()
cmd[1:1]=['-DLA_PROFILE_PREPARATION','-I'+str(src/'round6_1')]
cmd[cmd.index('-o')-1]=str(unit)
out=build/'dense_profile.so';cmd[-1]=str(out)
subprocess.run(cmd,check=True)
(HERE/'audit/dense_probe_build.json').write_text(json.dumps(dict(command=cmd,input_source=digest(source),instrumented_source=digest(unit),binary=digest(out)),indent=2)+'\n')
