#include "ipc.hpp"
#include <cstdio>
extern "C" int la_backend_v2(const la::InputV2* in,la::Cost* out,la::Stats* stats,
                             la::BackendMetrics* metrics,char* error,uint32_t cap){
    using namespace p5;
    try {
        Fd fd{socket(AF_UNIX,SOCK_STREAM,0)};auto addr=address();
        if(connect(fd.v,reinterpret_cast<sockaddr*>(&addr),sizeof(addr)))throw std::runtime_error(strerror(errno));
        const auto &a=in->graph;const auto &m=in->map;
        Shape s{a.contexts,a.n,a.nj,a.nc,a.nk,m.count,m.width,m.height,m.kind==la::Mapping::compact,a.ne};
        put(fd.v,&s,1);put(fd.v,a.row,a.n+1);put(fd.v,a.nodes,a.n);put(fd.v,a.edges,a.ne);
        put(fd.v,a.costs,a.nk);put(fd.v,a.jobs,a.nj);put(fd.v,m.rr_to_pin,a.n);
        if(s.compact)put(fd.v,m.compact_cells,size_t(a.nj)*m.count);
        else {put(fd.v,m.wires,a.nj);put(fd.v,m.pins,m.count);}
        get(fd.v,metrics,1);get(fd.v,out,size_t(a.nj)*a.nc);get(fd.v,stats,a.nj);return 0;
    }catch(const std::exception& ex){if(cap)snprintf(error,cap,"%s",ex.what());return 1;}
}
