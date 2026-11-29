// Bounded in-flight batches use the same qualified frontier library. CSR setup
// and transfer repeat for each batch and are included in native construction.
#include "backend.hpp"
#include "../include/mapping_v2.hpp"
#include "io.hpp"
#include <algorithm>
#include <chrono>
#include <cstdlib>
#include <cstdio>
#include <dlfcn.h>
#include <string>
namespace {
int batch(const la::BackendInput& graph,const la::InputV2* input,la::Cost* out,
          la::Stats* stats,la::BackendMetrics* metrics,char* error,unsigned cap) {
    const auto start=std::chrono::steady_clock::now();
    try {
        auto param=std::getenv("LA_BATCH_SIZE");
        if(!param || !graph.nj)throw std::invalid_argument("missing batch size or samples");
        auto count=std::stoul(param);
        if(count!=4 && count!=16 && count!=graph.nj)throw std::invalid_argument("unexpected batch size");
        auto path=std::getenv("LA_FRONTIER_LIBRARY");
        if(!path)throw std::invalid_argument("missing frontier library");
        struct Handle {void* p;~Handle(){if(p)dlclose(p);}} handle{dlopen(path,RTLD_NOW|RTLD_LOCAL|RTLD_NODELETE)};
        if(!handle.p)throw std::runtime_error(dlerror());
        auto dense=reinterpret_cast<la::Backend>(dlsym(handle.p,"la_backend_v1"));
        auto mapped=reinterpret_cast<la::BackendV2>(dlsym(handle.p,"la_backend_v2"));
        if(!dense||!mapped)throw std::runtime_error("incompatible frontier ABI");
        *metrics={input?2u:1u,2,0,0,0,0,0};
        for(size_t q=0;q<graph.nj;q+=count){
            auto a=graph;
            a.jobs+=q;
            a.nj=std::min<size_t>(count,graph.nj-q);
            auto dest=out+q*a.nc;
            la::BackendMetrics m{};
            int rc;
            if(input){
                auto v=*input;
                v.graph=a;
                if(v.map.kind==la::Mapping::compact)v.map.compact_cells+=q*v.map.count;
                else v.map.wires+=q;
                rc=mapped(&v,dest,stats+q,&m,error,cap);
            }else{
                a.cells+=q*a.n;
                rc=dense(&a,dest,stats+q,&m,error,cap);
            }
            if(rc)return rc;
            metrics->prepare_s+=m.prepare_s;metrics->resident_s+=m.resident_s;
            metrics->release_s+=m.release_s;metrics->readback_s+=m.readback_s;
        }
        metrics->service_s=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
        if(auto file=std::getenv("LA_SAMPLE_OUTPUT")){
            std::ofstream f(file,std::ios::binary);la::write(f,out,size_t(graph.nj)*graph.nc);
        }
        return 0;
    }catch(const std::exception& e){if(cap)std::snprintf(error,cap,"%s",e.what());return 1;}
}
}
extern "C" int la_backend_v1(const la::BackendInput* a,la::Cost* o,la::Stats* s,la::BackendMetrics* m,char* e,uint32_t c){
    return batch(*a,nullptr,o,s,m,e,c);
}
extern "C" int la_backend_v2(const la::InputV2* a,la::Cost* o,la::Stats* s,la::BackendMetrics* m,char* e,uint32_t c){
    return batch(a->graph,a,o,s,m,e,c);
}
