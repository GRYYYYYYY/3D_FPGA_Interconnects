// Included in the anonymous namespace of the frozen frontier implementation.
double wall(Clock::time_point t){return std::chrono::duration<double>(Clock::now()-t).count();}
constexpr size_t workspace_limit=64ull<<20;
unsigned char* arena=nullptr;
cudaMemPool_t pool{};
CUcontext context{};
CUdevice device{};
void driver(CUresult r){if(r!=CUDA_SUCCESS){const char* m=nullptr;cuGetErrorString(r,&m);throw std::runtime_error(m?m:"CUDA driver");}}
void warm(){
    auto t=Clock::now();driver(cuInit(0));double init=wall(t);
    t=Clock::now();driver(cuDeviceGet(&device,0));unsigned flags=0;int active=0;
    driver(cuDevicePrimaryCtxGetState(device,&flags,&active));double inspect=wall(t);
    t=Clock::now();driver(cuDevicePrimaryCtxRetain(&context,device));double retain=wall(t);
    t=Clock::now();driver(cuCtxSetCurrent(context));double bind=wall(t);
    t=Clock::now();check(cudaFree(nullptr));double runtime=wall(t);
    printf("WARM driver_s=%.9f inspect_s=%.9f active=%d retain_s=%.9f bind_s=%.9f runtime_attach_s=%.9f\n",init,inspect,active,retain,bind,runtime);
}
void reserve_workspace(){
    cudaMemPoolProps props{};props.allocType=cudaMemAllocationTypePinned;
    props.location.type=cudaMemLocationTypeDevice;props.location.id=0;
    auto t=Clock::now();check(cudaMemPoolCreate(&pool,&props));double create=wall(t);
    t=Clock::now();check(cudaMallocFromPoolAsync(reinterpret_cast<void**>(&arena),workspace_limit,pool,0));check(cudaStreamSynchronize(0));
    printf("POOL create_s=%.9f reserve_sync_s=%.9f bytes=%zu\n",create,wall(t),workspace_limit);
}
void shutdown_gpu(){
    if(arena){auto t=Clock::now();check(cudaFreeAsync(arena,0));check(cudaStreamSynchronize(0));double free_s=wall(t);
        t=Clock::now();check(cudaMemPoolDestroy(pool));printf("POOL_END free_sync_s=%.9f destroy_s=%.9f\n",free_s,wall(t));arena=nullptr;}
    if(context){auto t=Clock::now();driver(cuCtxSetCurrent(nullptr));driver(cuDevicePrimaryCtxRelease(device));
        printf("CONTEXT_END release_s=%.9f\n",wall(t));}
}
struct Events {
    struct Interval{cudaEvent_t first,last;};
    std::vector<Interval> records;
    template<class F> void interval(F operation){
        Interval i{};check(cudaEventCreate(&i.first));check(cudaEventCreate(&i.last));
        check(cudaEventRecord(i.first));operation();check(cudaEventRecord(i.last));records.push_back(i);
    }
    double finish(){
        double seconds=0;
        for(auto i:records){float ms;check(cudaEventSynchronize(i.last));check(cudaEventElapsedTime(&ms,i.first,i.last));seconds+=ms*0.001;
            check(cudaEventDestroy(i.first));check(cudaEventDestroy(i.last));}
        return seconds;
    }
};
struct DeviceMemory {
    std::vector<void*> buffers;
    uint64_t bytes=0,h2d=0,cursor=0;
    double allocate_s=0,first_alloc_s=0,transfer_s=0,suballoc_s=0,free_s=0;
    unsigned allocations=0;Events copies;
    ~DeviceMemory(){for(auto ptr:buffers)cudaFree(ptr);}
    void release(){
        auto t=Clock::now();for(auto ptr:buffers)check(cudaFree(ptr));buffers.clear();
        if(!arena)free_s=wall(t);
    }
    template<class T> T* allocate(size_t n,const T* data=nullptr){
        if(!n)return nullptr;
        size_t extent=n*sizeof(T);T* p=nullptr;
        auto t=Clock::now();cursor=(cursor+255)&~uint64_t(255);
        if(cursor+extent>workspace_limit)throw std::runtime_error("equal workspace bound exceeded");
        if(arena){p=reinterpret_cast<T*>(arena+cursor);suballoc_s+=wall(t);}
        else {
            check(cudaMalloc(&p,extent));double duration=wall(t);allocate_s+=duration;
            if(!allocations)first_alloc_s=duration;
            buffers.push_back(p);++allocations;
        }
        cursor+=extent;bytes+=extent;
        if(data){copies.interval([&](){auto start=Clock::now();check(cudaMemcpy(p,data,extent,cudaMemcpyHostToDevice));transfer_s+=wall(start);});h2d+=extent;}
        return p;
    }
};
