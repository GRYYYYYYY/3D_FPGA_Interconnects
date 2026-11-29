#include "compact61.hpp"
#include <dlfcn.h>
#include <iostream>
int main(int argc,char** argv) {
    if(argc!=3) return 2;
    la::Workload w(argv[1]);
    const auto& h=w.h;
    la::BackendInput a{1,8,unsigned(h.nodes),unsigned(h.jobs),unsigned(h.cells),unsigned(h.costs),h.edges,
        w.row.data(),w.node.data(),w.edge.data(),w.cost.data(),w.job.data(),w.cell.data()};
    auto handle=dlopen(argv[2],RTLD_NOW|RTLD_LOCAL);
    if(!handle)throw std::runtime_error(dlerror());
    auto solve=reinterpret_cast<la::Backend>(dlsym(handle,"la_backend_v1"));
    if(!solve)throw std::runtime_error(dlerror());
    std::vector<la::Cost> output(h.jobs*h.cells);
    std::vector<la::Stats> stats(h.jobs);
    la::BackendMetrics m{};char error[512]{};
    if(solve(&a,output.data(),stats.data(),&m,error,sizeof(error)))throw std::runtime_error(error);
    if(std::memcmp(output.data(),w.golden.data(),output.size()*sizeof(la::Cost)))
        throw std::runtime_error("sample difference in profiler");
    std::cout<<"complete verified profiling invocation\n";
    return 0;
}
