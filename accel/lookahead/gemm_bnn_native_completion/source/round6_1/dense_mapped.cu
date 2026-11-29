// Regression path for alternate maps on the original dense expansion and
// commit kernels. Only confirmation needs to interpret the new mapping.
#include "cuda_solver61.cuh"
#include "prepare_v2.hpp"
__global__ void confirm_mapped(la::MapV2 map,const U* labels,unsigned char* settled,
                               U* output,const Meta* meta,unsigned n,unsigned nc){
    unsigned q=blockIdx.y,u=blockIdx.x*blockDim.x+threadIdx.x;
    if(u>=n || meta[q].done || meta[q].current==meta[q].next)return;
    size_t idx=size_t(q)*n+u;
    if(!settled[idx])return;
    settled[idx]=0;
    int pin=map.rr_to_pin[u];
    if(pin<0)return;
    int c=la::pin_cell(map,q,pin);
    if(c>=0)atomicMin(output+size_t(q)*nc+c,labels[idx]);
}
struct DenseBuffers {
    std::vector<void*> items;
    template<class T>T* get(size_t count,const T* src=nullptr){
        T* p=alloc<T>(count);
        if(p)items.push_back(p);
        if(src&&count)CK(cudaMemcpy(p,src,count*sizeof(T),cudaMemcpyHostToDevice));
        return p;
    }
    void release(){for(auto p:items)cudaFree(p);items.clear();}
    ~DenseBuffers(){release();}
};
extern "C" int la_backend_v2(const la::InputV2* input,la::Cost* output,la::Stats* stats,
                            la::BackendMetrics* metrics,char* error,unsigned error_size){
    try{
        const auto start=Clock::now();
        auto targets=unified::prepare(*input);
        const auto& a=input->graph;
        DenseBuffers buffers;
        size_t total=size_t(a.n)*a.nj,cells=size_t(a.nc)*a.nj;
        auto map=input->map;
        map.rr_to_pin=buffers.get(a.n,map.rr_to_pin);
        if(map.kind==la::Mapping::compact)map.compact_cells=buffers.get(size_t(a.nj)*map.count,map.compact_cells);
        else{
            map.wires=buffers.get(a.nj,map.wires);
            map.pins=buffers.get(map.count,map.pins);
        }
        auto row=buffers.get(size_t(a.n)+1,a.row);
        auto nodes=buffers.get(a.n,a.nodes);auto edges=buffers.get(a.ne,a.edges);
        auto costs=buffers.get(a.nk,a.costs);auto jobs=buffers.get(a.nj,a.jobs);
        auto target=buffers.get(a.nj,targets.data());
        auto label=buffers.get<U>(total),proposal=buffers.get<U>(total),out=buffers.get<U>(cells);
        auto pending=buffers.get<unsigned>(total);
        auto settled=buffers.get<unsigned char>(total);
        auto meta=buffers.get<Meta>(a.nj);
        auto done=buffers.get<unsigned>(1),err=buffers.get<unsigned>(1);
        CK(cudaDeviceSynchronize());
        *metrics={2,2,seconds(start),0,0,0,0};
        auto t=Clock::now();CK(cudaMemset(err,0,4));
        dim3 grid((a.n+255)/256,a.nj);
        initialize<<<grid,256>>>(label,proposal,pending,settled,out,meta,jobs,target,a.n,a.nc,a.nj);
        unsigned complete=0,waves=0;
        while(complete<a.nj){
            if(++waves>100000||seconds(t)>180)throw std::runtime_error("dense wave budget");
            expand<<<grid,256>>>(row,nodes,edges,costs,label,proposal,pending,settled,meta,a.n,20,err);
            commit<<<grid,256>>>(label,proposal,pending,meta,a.n,20);
            confirm_mapped<<<grid,256>>>(map,label,settled,out,meta,a.n,a.nc);
            CK(cudaMemset(done,0,4));advance<<<(a.nj+127)/128,128>>>(meta,out,a.nc,a.nj,done);
            CK(cudaMemcpy(&complete,done,4,cudaMemcpyDeviceToHost));
        }
        metrics->resident_s=seconds(t);t=Clock::now();unsigned bad;
        CK(cudaMemcpy(&bad,err,4,cudaMemcpyDeviceToHost));if(bad)throw std::domain_error("numeric domain");
        std::vector<U> packed(cells);
        CK(cudaMemcpy(packed.data(),out,cells*8,cudaMemcpyDeviceToHost));
        for(size_t i=0;i<cells;++i){
            if(packed[i]==INF)output[i]={la::missing(),la::missing()};
            else{unsigned words[]={unsigned(packed[i]>>32),unsigned(packed[i])};std::memcpy(output+i,words,8);}
        }
        metrics->readback_s=seconds(t);t=Clock::now();buffers.release();
        metrics->release_s=seconds(t);metrics->service_s=seconds(start);
        std::fill_n(stats,a.nj,la::Stats{});
        if(auto path=std::getenv("LA_SAMPLE_OUTPUT")){
            std::ofstream f(path,std::ios::binary);la::write(f,output,cells);
        }
        return 0;
    }catch(const std::exception& e){if(error_size)std::snprintf(error,error_size,"%s",e.what());return 1;}
}
