// Reproduce the Stock delay heap on the frozen CSR and verify its callback stream.
// Compare a predecessor chain with a versioned witness from the frozen pair-wave solver.
#include "bucket61.hpp"
#include <queue>
#include <iostream>
struct Item {
    unsigned node, parent;
    la::Cost cost;
    bool operator<(const Item& other) const { return cost.delay>other.cost.delay; }
};
int main(int argc,char** argv) {
    if(argc!=5) return 1;
    la::Workload w(argv[1]);
    const unsigned q=std::stoul(argv[2]), target=std::stoul(argv[3]), src=w.job.at(q).source;
    std::priority_queue<Item> heap;
    std::vector<float> visited(w.h.nodes,-1);
    std::vector<bool> closed(w.h.nodes,false);
    std::vector<Item> labels(w.h.nodes);
    std::ofstream callbacks(argv[4],std::ios::binary);
    heap.push({src,UINT32_MAX,{0,0}});
    while(!heap.empty()){
        auto item=heap.top();heap.pop();
        unsigned u=item.node;
        if(closed[u]) continue;
        closed[u]=true;labels[u]=item;
        int cell=w.cell[q*w.h.nodes+u];
        if(w.node[u].type==1 && cell>=0){
            uint32_t row[]={u,(unsigned)cell,la61::bits(item.cost.delay),la61::bits(item.cost.congestion)};
            la::write(callbacks,row,4);
        }
        for(auto i=w.row[u];i<w.row[u+1];++i){
            unsigned v=w.edge[i].dst;int eligible=la::eligible(w.node[u],w.node[v]);
            if(eligible<0)break;
            if(!eligible || closed[v])continue;
            auto c=w.cost[w.node[v].cost];
            la::Cost pair={item.cost.delay+c.delay,item.cost.congestion+c.congestion};
            if(visited[v]>=0 && visited[v]<pair.delay)continue;
            visited[v]=pair.delay;heap.push({v,u,pair});
        }
    }
    la61::ScratchT<std::map<uint32_t,std::vector<uint32_t>>> scratch(w.h.nodes);
    la61::Prepared prep(w);std::vector<la::Cost> output(w.h.cells);
    auto r=la61::search<false>(w,q,prep.targets[q],20,scratch,output.data(),true);
    if(r.status || memcmp(output.data(),w.golden.data()+q*w.h.cells,w.h.cells*8) || !closed[target])return 2;
    auto show=[&](const char* arm,unsigned u,la::Cost a){
        auto c=w.cost[w.node[u].cost];
        std::cout<<arm<<','<<u<<','<<la61::bits(a.delay)<<','<<la61::bits(a.congestion)<<','<<la61::bits(c.delay)<<','<<la61::bits(c.congestion)<<'\n';
    };
    for(auto u=target;u!=UINT32_MAX;u=labels[u].parent)show("stock",u,labels[u].cost);
    uint64_t j=scratch.version[target];
    for(;;){auto a=r.witness.at(j);show("fixed",a.dst,a.pair);if(!j)break;j=a.parent;}
}
