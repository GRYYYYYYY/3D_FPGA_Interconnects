#include "reference.hpp"
#include "prepare_v2.hpp"
#include <dlfcn.h>
#include <iostream>
#include <cassert>
int main(int argc,char** argv){
    if(argc!=2)return 2;
    void* handle=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL|RTLD_NODELETE);
    if(!handle)throw std::runtime_error(dlerror());
    auto f1=reinterpret_cast<la::Backend>(dlsym(handle,"la_backend_v1"));
    auto f2=reinterpret_cast<la::BackendV2>(dlsym(handle,"la_backend_v2"));
    assert(f2);
    uint64_t rows[]={0,2,3,4,5,6,7,9,9,9};
    la::Edge edges[]={{1,0},{2,0},{3,0},{4,0},{6,0},{5,0},{3,0},{7,0},{8,0}};
    la::Node nodes[]={{0,0,1,-1},{0,1,1,-1},{0,2,1,-1},{0,0,1,-1},{0,0,1,-1},{0,0,1,-1},
                      {1,0,1,-1},{2,0,1,-1},{1,0,1,-1}};
    la::Cost costs[]={{0,0},{1,4},{1,1}};
    int ordinal[]={-1,-1,-1,-1,-1,-1,0,-1,1};
    la::Pin pins[]={{5,2,0,5,2},{3,3,0,3,2}};
    la::Wire wires[]={{1,2,1,1,0,0,1},{3,3,1,1,0,2,-1}};
    la::Job jobs[]={{0,0,0,0,0,0},{1,0,1,0,0,0}};
    for(unsigned order=0;order<2;++order){
        if(order){std::swap(jobs[0],jobs[1]);std::swap(wires[0],wires[1]);}
        int dense[18],compact[4];
        for(unsigned q=0;q<2;++q){
            for(unsigned i=0;i<2;++i)compact[q*2+i]=la::phi(wires[q],pins[i],8,4);
            for(unsigned u=0;u<9;++u)dense[q*9+u]=ordinal[u]<0?-1:compact[q*2+ordinal[u]];
        }
        la::BackendInput a={1,2,9,2,32,3,9,rows,nodes,edges,costs,jobs,dense};
        auto w=la61::view(a);
        std::vector<la::Cost> gold;
        for(unsigned q=0;q<2;++q){auto y=unified::reference(w,q);gold.insert(gold.end(),y.begin(),y.end());}
        la::Cost out[64];la::Stats stats[2]{};la::BackendMetrics m{};char error[256]{};
        if(f1){
            if(f1(&a,out,stats,&m,error,sizeof(error)))throw std::runtime_error(error);
            assert(!std::memcmp(out,gold.data(),sizeof(out)));
        }
        a.version=2;a.cells=nullptr;
        la::InputV2 input{2,a,{la::Mapping::compact,8,4,2,ordinal,compact,wires,pins}};
        for(auto kind:{la::Mapping::compact,la::Mapping::geometry}){
            input.map.kind=kind;
            if(f2(&input,out,stats,&m,error,sizeof(error)))throw std::runtime_error(error);
            assert(!stats[0].status && !stats[1].status && !std::memcmp(out,gold.data(),sizeof(out)));
        }
        input.version=1;assert(f2(&input,out,stats,&m,error,sizeof(error))!=0);
    }
    std::cout<<"native ABI, source order, wave reopening, row prefix and complete pairs passed\n";
    dlclose(handle);
}
