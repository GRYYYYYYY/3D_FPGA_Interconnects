#include "reference.hpp"
#include "prepare_v2.hpp"
#include <random>
#include <iostream>
#include <cassert>

struct SmallGraph {
    la::Header h{};
    std::vector<uint64_t> row{0};
    std::vector<la::Node> node;
    std::vector<la::Edge> edge;
    std::vector<la::Cost> cost;
    std::vector<la::Job> job;
    std::vector<int> cell;
};
int main() {
    std::mt19937 rng(20261130);
    float b=std::nextafter(1.f,2.f);
    assert(la61::less({1,100},{b,1}));
    assert(la61::less({b+4,2},{1.f+4,101}));
    assert(!la::numeric(-0.f) && !la::numeric(std::nextafter(0.f,1.f)));
    for(unsigned trial=0;trial<1024;++trial) {
        SmallGraph w;
        unsigned n=2+rng()%30, nc=1+rng()%6;
        w.h={la::MAGIC,n,0,1,6,nc,1};
        w.cost={{0,0},{1,1},{b,1},{4,1},{1,100},{0,1}};
        for(unsigned u=0;u<n;++u) {
            uint32_t type=rng()%3;
            w.node.push_back({type,uint32_t(rng()%6),uint32_t(rng()%5!=0),int(rng()%3)-1});
            w.cell.push_back(type!=1 || rng()%4==0 ? -1 : int(rng()%nc));
            unsigned degree=rng()%12;
            for(unsigned i=0;i<degree;++i) w.edge.push_back({uint32_t(rng()%n),0});
            w.row.push_back(w.edge.size());
        }
        w.h.edges=w.edge.size();
        w.job.push_back({uint32_t(rng()%n),0,0,0,0,0});
        struct Snapshot {
            unsigned key;
            std::vector<la::Cost> labels,out;
            std::vector<unsigned> pending;
            std::vector<bool> expanded;
        };
        std::vector<Snapshot> history;
        auto oracle=unified::reference(w,0,[&](auto key,const auto& labels,const auto& pending,
                                               const auto& expanded,const auto& out) {
            history.push_back({key,labels,out,pending,expanded});
        });
        la61::Prepared prep(w);
        la61::ScratchT<std::map<uint32_t,std::vector<uint32_t>>> scratch(n);
        std::vector<la::Cost> actual(nc);
        unsigned wave=0;
        auto observe=[&](unsigned key,const auto& state){
            const auto& ref=history.at(wave++);
            assert(key==ref.key && state.pending==ref.pending);
            assert(!std::memcmp(state.label.data(),ref.labels.data(),n*sizeof(la::Cost)));
            assert(!std::memcmp(actual.data(),ref.out.data(),nc*sizeof(la::Cost)));
            for(unsigned u=0;u<n;++u) assert(bool(state.in_closed[u])==ref.expanded[u]);
        };
        auto result=la61::search<false>(w,0,prep.targets[0],20,scratch,actual.data(),false,500000000,0,observe);
        assert(wave==history.size());
        assert(result.status==0 && !std::memcmp(oracle.data(),actual.data(),nc*sizeof(la::Cost)));
    }
    std::cout<<"1024 deterministic per-wave logical-state cases and RN32 order reversal passed\n";
}
