#include "prepare_v2.hpp"
#include <cuda_runtime.h>
#include <cstdio>
#include <cstdlib>
#include <string>
#ifdef LA_CHECK_DEVICE_WAVES
#include "reference.hpp"
#endif

namespace {
using Pair=unsigned long long;
using Clock=std::chrono::steady_clock;
constexpr Pair infinity_pair=0x7f8000007f800000ull;
struct Wave {
    unsigned key, next_key, size, next_size, touched, closed, recorded, target, done;
};
struct State {
    Pair *label,*proposal,*output;
    unsigned *pending,*touched,*closed;
    unsigned char* in_closed;
};
struct Graph {
    const uint64_t* row;
    const la::Node* nodes;
    const la::Edge* edges;
    const la::Cost* costs;
    const int* dense_cells;
    la::MapV2 map;
    unsigned n,nc;
};
void check(cudaError_t e) {
    if(e!=cudaSuccess) throw std::runtime_error(cudaGetErrorString(e));
}
struct DeviceMemory {
    std::vector<void*> buffers;
    uint64_t bytes=0,h2d=0;
#ifdef LA_PROFILE_PREPARATION
    double allocate_s=0,transfer_s=0;
#endif
    ~DeviceMemory(){release();}
    void release(){for(auto p:buffers) cudaFree(p); buffers.clear();}
    template<class T> T* allocate(size_t n,const T* data=nullptr) {
        if(!n) return nullptr;
#ifdef LA_PROFILE_PREPARATION
        auto begin=Clock::now();
#endif
        T* p; check(cudaMalloc(&p,n*sizeof(T)));
#ifdef LA_PROFILE_PREPARATION
        allocate_s+=std::chrono::duration<double>(Clock::now()-begin).count();
        begin=Clock::now();
#endif
        buffers.push_back(p); bytes+=n*sizeof(T);
        if(data){check(cudaMemcpy(p,data,n*sizeof(T),cudaMemcpyHostToDevice));h2d+=n*sizeof(T);}
#ifdef LA_PROFILE_PREPARATION
        if(data)transfer_s+=std::chrono::duration<double>(Clock::now()-begin).count();
#endif
        return p;
    }
};
__global__ void init(State s, Wave* w, unsigned* queue, unsigned n, unsigned nc,
                     const unsigned* targets,const la::Job* jobs) {
    unsigned q=blockIdx.y,src=jobs[q].source;
    unsigned u=blockIdx.x*blockDim.x+threadIdx.x;
    size_t i=size_t(q)*n+u;
    if(u<n){
        s.label[i]=s.proposal[i]=(u==src?0:infinity_pair);
        s.pending[i]=u==src?0:~0u;
        s.in_closed[i]=0;
    }
    for(size_t cell=u;cell<nc;cell+=gridDim.x*blockDim.x)
        s.output[size_t(q)*nc+cell]=infinity_pair;
    if(!u){
        w[q]={0,~0u,1,0,0,0,0,targets[q],unsigned(!targets[q])};
        queue[size_t(q)*n]=src;
    }
}
// Current pending entries are unique. Keep survivors, then append newly
// pending vertices during commit. Both lists therefore fit in n slots.
__global__ void expand(Graph g,State s,Wave* waves,const unsigned* queue,unsigned* next,unsigned* error) {
    unsigned q=blockIdx.y;
    auto& w=waves[q];
    if(w.done) return;
    size_t base=size_t(q)*g.n;
    for(unsigned k=blockIdx.x*blockDim.x+threadIdx.x;k<w.size;k+=gridDim.x*blockDim.x){
        unsigned u=queue[base+k], key=s.pending[base+u];
        if(key!=w.key){
            next[base+atomicAdd(&w.next_size,1u)]=u;
            atomicMin(&w.next_key,key);
            continue;
        }
        s.pending[base+u]=~0u;
        if(!s.in_closed[base+u]){
            s.in_closed[base+u]=1;
            s.closed[base+atomicAdd(&w.closed,1u)]=u;
        }
        Pair label=s.label[base+u];
        float d=__uint_as_float(unsigned(label>>32)),c=__uint_as_float(unsigned(label));
        for(uint64_t e=g.row[u];e<g.row[u+1];++e){
            unsigned v=g.edges[e].dst;
            auto dest=g.nodes[v];
            int allowed=la::eligible(g.nodes[u],dest);
            if(allowed<0)break;
            if(!allowed)continue;
            auto cost=g.costs[dest.cost];
            float nd=__fadd_rn(d,cost.delay),nc=__fadd_rn(c,cost.congestion);
            if(!la::numeric(nd)||!la::numeric(nc)){atomicExch(error,3u);continue;}
            Pair pair=(Pair(__float_as_uint(nd))<<32)|__float_as_uint(nc);
            if(pair>=s.label[base+v])continue;
            Pair old=atomicMin(s.proposal+base+v,pair);
            if(old==s.label[base+v]) s.touched[base+atomicAdd(&w.touched,1u)]=v;
        }
    }
}
__global__ void commit(State s,Wave* waves,unsigned* next,unsigned n){
    unsigned q=blockIdx.y; auto& w=waves[q];
    if(w.done)return;
    size_t base=size_t(q)*n;
    for(unsigned k=blockIdx.x*blockDim.x+threadIdx.x;k<w.touched;k+=gridDim.x*blockDim.x){
        unsigned v=s.touched[base+k]; Pair p=s.proposal[base+v];
        unsigned key=unsigned(p>>32)>>20;
        s.label[base+v]=p;
        if(s.pending[base+v]==~0u) next[base+atomicAdd(&w.next_size,1u)]=v;
        s.pending[base+v]=key;atomicMin(&w.next_key,key);
    }
}
__global__ void confirm(Graph g,State s,Wave* waves){
    unsigned q=blockIdx.y;auto& w=waves[q];
    if(w.done||w.next_key==w.key)return;
    size_t base=size_t(q)*g.n;
    for(unsigned k=blockIdx.x*blockDim.x+threadIdx.x;k<w.closed;k+=gridDim.x*blockDim.x){
        unsigned u=s.closed[base+k];s.in_closed[base+u]=0;
        if(g.nodes[u].type!=1)continue;
        int cell=g.dense_cells?g.dense_cells[base+u]:la::pin_cell(g.map,q,g.map.rr_to_pin[u]);
        if(cell>=0 && atomicMin(s.output+size_t(q)*g.nc+cell,s.label[base+u])==infinity_pair)
            atomicAdd(&w.recorded,1u);
    }
}
__global__ void advance(Wave* waves,unsigned j,unsigned* done) {
    unsigned q=blockIdx.x*blockDim.x+threadIdx.x;
    if(q>=j)return;
    auto& w=waves[q];
    if(!w.done){
        if(w.key!=w.next_key){
            w.closed=0;
            w.done=w.recorded==w.target || w.next_size==0;
        }
        w.size=w.next_size;w.next_size=w.touched=0;
        w.key=w.next_key;w.next_key=~0u;
    }
    if(w.done)atomicAdd(done,1u);
}

#ifdef LA_CHECK_DEVICE_WAVES
#include "check_device_waves.hpp"
#endif
int solve(const la::BackendInput& a,const la::InputV2* in,la::Cost* output,
          la::Stats* stats,la::BackendMetrics* metrics,char* error,uint32_t cap){
    try {
        auto start=Clock::now();
        auto seconds=[](auto from){return std::chrono::duration<double>(Clock::now()-from).count();};
        if(!a.n || !a.nj || a.nj>65535)throw std::invalid_argument("unsupported grid");
        std::vector<unsigned> targets;
        if(in)targets=unified::prepare(*in);
        else {
            if(a.version!=1||!a.cells)throw std::invalid_argument("dense ABI required");
            targets=la61::Prepared(la61::view(a)).targets;
        }
#ifdef LA_CHECK_DEVICE_WAVES
        DeviceWaveCheck trace;
        if(in)trace.prepare(unified::MappedView(*in));else trace.prepare(la61::view(a));
#endif
        DeviceMemory mem;
        Graph g{};
        g.n=a.n;g.nc=a.nc;
        size_t total=size_t(a.n)*a.nj,cells=size_t(a.nc)*a.nj;
        g.row=mem.allocate(size_t(a.n)+1,a.row);g.nodes=mem.allocate(a.n,a.nodes);
        g.edges=mem.allocate(a.ne,a.edges);g.costs=mem.allocate(a.nk,a.costs);
        if(in){
            g.map=in->map; auto& m=g.map;
            m.rr_to_pin=mem.allocate(a.n,m.rr_to_pin);
            if(m.kind==la::Mapping::compact)
                m.compact_cells=mem.allocate(size_t(m.count)*a.nj,m.compact_cells);
            else {
                m.wires=mem.allocate(a.nj,m.wires);
                m.pins=mem.allocate(m.count,m.pins);
            }
        }else g.dense_cells=mem.allocate(total,a.cells);
        auto jobs=mem.allocate(a.nj,a.jobs);
        auto target=mem.allocate(a.nj,targets.data());
        State s{mem.allocate<Pair>(total),mem.allocate<Pair>(total),mem.allocate<Pair>(cells),
                mem.allocate<unsigned>(total),mem.allocate<unsigned>(total),
                mem.allocate<unsigned>(total),mem.allocate<unsigned char>(total)};
        auto queue=mem.allocate<unsigned>(total),next=mem.allocate<unsigned>(total);
        auto waves=mem.allocate<Wave>(a.nj);
        auto done=mem.allocate<unsigned>(1),err=mem.allocate<unsigned>(1);
        check(cudaMemset(err,0,4));
        check(cudaDeviceSynchronize());
        *metrics={in?2u:1u,2,seconds(start),0,0,0,0};
        auto t=Clock::now();
        init<<<dim3((a.n+255)/256,a.nj),256>>>(s,waves,queue,a.n,a.nc,target,jobs);
        dim3 grid(std::min(64u,(a.n+127)/128),a.nj);
        unsigned completed=0,iterations=0;
        while(completed<a.nj){
            if(++iterations>100000||seconds(t)>180)throw std::runtime_error("wave budget exhausted");
            expand<<<grid,128>>>(g,s,waves,queue,next,err);
#ifdef LA_CHECK_DEVICE_WAVES
            trace.verify(iterations-1,s,waves,a.n,a.nc);
#endif
            commit<<<grid,128>>>(s,waves,next,a.n);
            confirm<<<grid,128>>>(g,s,waves);
            check(cudaMemset(done,0,4));
            advance<<<(a.nj+127)/128,128>>>(waves,a.nj,done);
            check(cudaMemcpy(&completed,done,4,cudaMemcpyDeviceToHost));
            std::swap(queue,next);
        }
#ifdef LA_PROFILE_PREPARATION
        std::printf("LA_DEVICE_PREP allocation_s=%.9f h2d_wall_s=%.9f\n",mem.allocate_s,mem.transfer_s);
#endif
        metrics->resident_s=seconds(t);t=Clock::now();
        unsigned bad;check(cudaMemcpy(&bad,err,4,cudaMemcpyDeviceToHost));
        if(bad)throw std::domain_error("unsupported numeric");
        std::vector<Pair> packed(cells);
        check(cudaMemcpy(packed.data(),s.output,cells*sizeof(Pair),cudaMemcpyDeviceToHost));
        for(size_t i=0;i<cells;++i){
            if(packed[i]==infinity_pair){output[i]={la::missing(),la::missing()};continue;}
            unsigned bits[2]={unsigned(packed[i]>>32),unsigned(packed[i])};
            std::memcpy(output+i,bits,8);
        }
        metrics->readback_s=seconds(t);t=Clock::now();mem.release();
        metrics->release_s=seconds(t);metrics->service_s=seconds(start);
        std::fill_n(stats,a.nj,la::Stats{});
        std::printf("LA_FRONTIER waves=%u device_alloc_bytes=%llu h2d_bytes=%llu\n",iterations,
                    (unsigned long long)mem.bytes,(unsigned long long)mem.h2d);
        if(auto path=std::getenv("LA_SAMPLE_OUTPUT")){
            std::ofstream f(path,std::ios::binary);la::write(f,output,cells);
        }
        return 0;
    }catch(const std::exception& e){if(cap)std::snprintf(error,cap,"%s",e.what());return 1;}
}
}
extern "C" int la_backend_v1(const la::BackendInput* a,la::Cost* o,la::Stats* s,la::BackendMetrics* m,char* e,uint32_t c){
    return solve(*a,nullptr,o,s,m,e,c);
}
extern "C" int la_backend_v2(const la::InputV2* a,la::Cost* o,la::Stats* s,la::BackendMetrics* m,char* e,uint32_t c){
    return solve(a->graph,a,o,s,m,e,c);
}
