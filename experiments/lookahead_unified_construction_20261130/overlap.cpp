// Replay qualified BNN work. Align one nonempty frontier per live source per
// global expand launch, as in the dense backend. No synchronization of keys.
#define LA_OBSERVE_WAVES
#include "bucket61.hpp"
#include <iostream>
#include <unordered_map>
struct Row {unsigned node, count;};
using Round=std::vector<Row>;
int main(int argc,char** argv) {
    bool probe = argc==3 && std::string(argv[2])=="--source-masks";
    if(argc!=2 && !probe) return 1;
    la::Workload w(argv[1]);
    la61::Prepared prep(w);
    std::vector<std::vector<Round>> waves(w.h.jobs);
    size_t repeats=0,logical=0,unique=0,nonempty=0,pending_slots=0,commits=0;
    la61::ScratchT<std::map<uint32_t,std::vector<uint32_t>>> scratch(w.h.nodes);
    std::vector<la::Cost> output(w.h.cells);
    std::vector<unsigned> prefix(w.h.nodes);
    for(unsigned u=0; u<w.h.nodes; ++u)
        for(size_t i=w.row[u];i<w.row[u+1];++i) {
            ++prefix[u];
            if(la::eligible(w.node[u],w.node[w.edge[i].dst])<0) break;
        }
    std::map<unsigned,uint64_t> degree_active;
    for(size_t q=0;q<w.h.jobs;++q) {
        std::vector<bool> ever(w.h.nodes);
        auto observe=[&](uint32_t,const auto& s) {
            auto& wave=waves[q].emplace_back();wave.reserve(s.active.size());
            pending_slots+=s.active.size()+std::count_if(s.pending.begin(),s.pending.end(),
                                                         [](unsigned k){return k!=UINT32_MAX;});
            for(auto u:s.active) {
                repeats+=ever[u];ever[u]=true;
                wave.push_back({u,prefix[u]});
                ++degree_active[prefix[u]];
            }
        };
        auto p=la61::search<false>(w,q,prep.targets[q],20,scratch,output.data(),false,500000000,0,observe);
        commits+=p.updates;
        if(p.status || std::memcmp(w.golden.data()+q*w.h.cells,output.data(),8*w.h.cells))
            throw std::runtime_error("replay differs from qualified output");
    }
    if(probe && w.h.jobs>64) throw std::invalid_argument("single-word source mask");
    std::vector<unsigned> multiplicity(w.h.nodes);
    std::vector<uint64_t> hist(w.h.jobs+1);
    size_t rounds=0,active=0,scan=0;
    for(const auto& v:waves) rounds=std::max(rounds,v.size());
    for(size_t t=0;t<rounds;++t) {
        std::vector<unsigned> touched;
        for(const auto& job:waves) if(t<job.size()){
            scan+=w.h.nodes;active+=job[t].size();++nonempty;
            for(auto r:job[t]){
                if(!multiplicity[r.node]++) touched.push_back(r.node);
                logical+=8*r.count;
            }
        }
        for(auto u:touched){unique+=8*prefix[u];++hist[multiplicity[u]];multiplicity[u]=0;}
    }
    // Host-only direct-address grouping on the captured active windows.
    // No waiting or grouped GPU traversal is performed in this diagnostic.
    using Clock=std::chrono::steady_clock;
    double grouping_s=0;
    uint64_t live_lane_slots=0, useful_prefixes=0, mask_entries=0;
    if(probe) {
        auto start=Clock::now();
        std::vector<uint64_t> masks(w.h.nodes);
        std::vector<unsigned> used_rows;
        for(size_t t=0;t<rounds;++t) {
            uint64_t largest=0, live=0;
            for(size_t q=0;q<waves.size();++q) {
                if(t>=waves[q].size()) continue;
                ++live;
                uint64_t entries=0;
                for(auto r:waves[q][t]) {
                    if(!masks[r.node]) used_rows.push_back(r.node);
                    masks[r.node]|=uint64_t(1)<<q;
                    entries+=r.count;
                }
                useful_prefixes+=entries;
                largest=std::max(largest,entries);
            }
            live_lane_slots+=live*largest;
            for(auto u:used_rows) {
                mask_entries+=__builtin_popcountll(masks[u]);
                masks[u]=0;
            }
            used_rows.clear();
        }
        grouping_s=std::chrono::duration<double>(Clock::now()-start).count();
        if(mask_entries!=active || 8*useful_prefixes!=logical) throw std::runtime_error("source-mask coverage mismatch");
    }
    std::cout<<"{\n\"global_rounds\":"<<rounds<<",\"nonempty_source_rounds\":"<<nonempty
             <<",\"pending_list_inspections\":"<<pending_slots<<",\"touched_commits\":"<<commits
             <<",\"active_nodes\":"<<active<<",\"live_dense_scan_slots\":"<<scan
             <<",\"same_source_reexpansions\":"<<repeats<<",\"prefix_edge_bytes\":"<<logical
             <<",\"union_prefix_edge_bytes\":"<<unique<<",\"rows_by_source_count\":[";
    for(unsigned q=0;q<hist.size();++q)std::cout<<(q?",":"")<<hist[q];
    std::cout<<"]";
    if(probe) std::cout<<",\"host_grouping_s\":"<<grouping_s
        <<",\"mask_bytes\":"<<8*w.h.nodes<<",\"active_memberships\":"<<mask_entries
        <<",\"sum_synchronous_max_prefix_entries\":"<<live_lane_slots;
    std::cout<<",\"active_prefix_length_histogram\":{";
    bool first=true; for (auto [degree,count]:degree_active) {
        std::cout<<(first?"":",")<<'\"'<<degree<<"\":"<<count;first=false;
    }
    std::cout<<"}}\n";
}
