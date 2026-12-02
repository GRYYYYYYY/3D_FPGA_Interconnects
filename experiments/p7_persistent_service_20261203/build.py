from sources import *
import subprocess
b=D/'build';b.mkdir(exist_ok=True)
def rep(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)
def run(args,cwd=D):subprocess.run(list(map(str,args)),cwd=cwd,check=True)
native=PREV/'build/cross-arch-v1/native_outer'
unit=b/'router_lookahead_map.cpp'
s=(native/unit.name).read_text()
s=rep(s,'    read_router_lookahead(file);','''    V3ComputeTimer load_total;
    auto p7_start=std::chrono::steady_clock::now();
    read_router_lookahead(file);
    fprintf(stderr,"P7_MAP_IO_NS %lld\\n",(long long)std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-p7_start).count());''')
unit.write_text(s)
cwd,cmd=read(PREV/'audit/diagnostic_build.json')['commands'][1]
obj=b/(unit.name+'.o');cmd[-1]=str(unit);cmd[cmd.index('-o')+1]=str(obj);cmd.insert(1,'-I'+str(native))
run(cmd,cwd)
archive=b/'observed.a';shutil.copyfile(PREV/'build/cross-arch-v1/observed-vpr.a',archive);run(['ar','r',archive,obj])
cwd,cmd=read(PREV/'cross_arch_resource_20261201/build_binding.json')['commands'][2]
cmd[cmd.index(str(PREV/'build/cross-arch-v1/observed-vpr.a'))]=str(archive)
cmd[cmd.index('-o')+1]=str(b/'vpr');run(cmd,cwd)
client=(P5/'client.cpp').read_text()
client=rep(client,'put(fd.v,&s,1);','uint64_t request=std::stoull(std::getenv("P7_REQUEST")); put(fd.v,&request,1);put(fd.v,&s,1);')
(b/'client.cpp').write_text(client)
inc=D.parents[1]/'accel/lookahead/gemm_bnn_native_completion/source/include'
run(['g++','-std=c++17','-O3','-shared','-fPIC','-I'+str(inc),'-I'+str(P5),b/'client.cpp','-o',b/'client.so'])
svc=(P5/'service.inc').read_text()
svc=rep(svc,'for(int i=0;i<std::stoi(argv[2]);++i){','for(int i=0;;++i){')
svc=rep(svc,'if(arena && std::getenv("P5_POISON"))','uint64_t id; p5::get(client.v,&id,1); if(!id) break; auto accepted=Clock::now();\n            if(arena && std::getenv("P5_POISON"))')
svc=rep(svc,'printf("REQUEST ordinal=%d\\n",i);serve(client.v);fflush(stdout);','''printf("REQUEST ordinal=%d id=%llu\\n",i,(unsigned long long)id);serve(client.v);
            printf("WINDOW start_ns=%lld end_ns=%lld\\n",(long long)std::chrono::duration_cast<std::chrono::nanoseconds>(accepted.time_since_epoch()).count(),(long long)std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now().time_since_epoch()).count());fflush(stdout);''')
(b/'service.inc').write_text(svc)
s=(P5/'build/service.cu').read_text()
s=rep(s,'check(cudaMemcpy(packed.data(),s.output,cells*sizeof(Pair),cudaMemcpyDeviceToHost));','''auto d2h_start=Clock::now();
        check(cudaMemcpy(packed.data(),s.output,cells*sizeof(Pair),cudaMemcpyDeviceToHost));
        printf("D2H output_copy_s=%.9f\\n",wall(d2h_start));''')
(b/'service.cu').write_text(s)
