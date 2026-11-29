#include "prepare_v2.hpp"
#include <cassert>
int main() {
    const la::Wire east{2,5,2,2,0,0,1};
    const la::Pin turn{7,4,1,6,4};
    // One across the far end after turning, two perpendicular, second layer.
    assert(la::phi(east,turn,10,8)==(10+1)*8+2);
    auto west=east; west.direction=-1;
    assert(la::phi(west,turn,10,8)==(10+2)*8+2);
    assert(la::phi(west,{4,4,1,4,3},10,8)==-1);
    west.xlo=0;
    assert(la::phi(west,turn,10,8)==(10+1)*8+2);
    const la::Wire north{2,2,2,5,0,1,1};
    assert(la::phi(north,{4,7,1,4,6},10,8)==(10+2)*8+1);
    const la::Wire z{0,0,0,0,0,2,1};
    assert(la::phi(z,{0,0,1,0,0},10,8)==80);
    assert(la::phi(z,{4,3,1,3,3},10,8)==107);
    assert(la::phi(z,{4,3,1,4,2},10,8)==114);

    la::Node nodes[]={{0,0,1,-1},{1,0,1,-1},{1,0,1,-1}};
    uint64_t rows[]={0,2,2,2};
    la::Edge edges[]={{1,0},{2,0}};
    la::Cost costs[]={{1,0}};
    la::Job jobs[]={{0,0,0,0,0,0}};
    int dense[]={-1,2,2},ord[]={-1,0,1},compact[]={2,2};
    la::BackendInput a{1,1,3,1,4,1,2,rows,nodes,edges,costs,jobs,dense};
    auto w=la61::view(a);
    la61::ScratchT<std::map<uint32_t,std::vector<uint32_t>>> s(3);
    la::Cost out[4];
    auto p=la61::search<false>(w,0,1,20,s,out,false,20,1);
    assert(p.status==la::QUEUE_OVERFLOW);
    p=la61::search<false>(w,0,1,20,s,out,false,1,10);
    assert(p.status==la::BUDGET_EXCEEDED);
    p=la61::search<false>(w,0,1,20,s,out);
    assert(!p.status && p.recorded==1 && out[2].delay==1);
    a.version=2;a.cells=nullptr;
    la::InputV2 v2{2,a,{la::Mapping::compact,2,2,2,ord,compact,nullptr,nullptr}};
    assert(unified::prepare(v2)==std::vector<unsigned>{1});
    ord[2]=0;bool rejected=false;
    try{unified::prepare(v2);}catch(const std::invalid_argument&){rejected=true;}
    assert(rejected);
}
