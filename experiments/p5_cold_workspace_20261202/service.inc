void serve(int fd){
    using namespace p5;
    Shape s{};get(fd,&s,1);
    if(!s.n || s.n>100000 || !s.j || s.j>8 || s.edges>2000000 || s.c>4096 || s.k>10000 || s.pins>s.n)throw std::runtime_error("invalid case shape");
    auto rows=input<uint64_t>(fd,s.n+1);auto nodes=input<la::Node>(fd,s.n);
    auto edges=input<la::Edge>(fd,s.edges);auto costs=input<la::Cost>(fd,s.k);auto jobs=input<la::Job>(fd,s.j);
    auto ids=input<int>(fd,s.n);std::vector<int> cells;std::vector<la::Wire> wires;std::vector<la::Pin> pins;
    if(s.compact)cells=input<int>(fd,size_t(s.pins)*s.j);
    else {wires=input<la::Wire>(fd,s.j);pins=input<la::Pin>(fd,s.pins);}
    la::BackendInput graph{2,s.contexts,s.n,s.j,s.c,s.k,s.edges,rows.data(),nodes.data(),edges.data(),costs.data(),jobs.data(),nullptr};
    la::InputV2 in{2,graph,{s.compact?la::Mapping::compact:la::Mapping::geometry,s.width,s.height,s.pins,ids.data(),cells.data(),wires.data(),pins.data()}};
    std::vector<la::Cost> out(size_t(s.j)*s.c);std::vector<la::Stats> stats(s.j);
    la::BackendMetrics metrics{};char error[1024]{};
    if(la_backend_v2(&in,out.data(),stats.data(),&metrics,error,sizeof(error)))throw std::runtime_error(error);
    put(fd,&metrics,1);put(fd,out.data(),out.size());put(fd,stats.data(),s.j);
}
int main(int argc,char** argv){
    try{
        if(argc!=3)return 2;
        timespec ts{};clock_gettime(CLOCK_MONOTONIC,&ts);
        printf("PROCESS main_ns=%llu\n",(unsigned long long)ts.tv_sec*1000000000+ts.tv_nsec);
        std::string mode=argv[1];
        if(mode!="A")warm();
        if(mode=="C" || mode=="D")reserve_workspace();
        p5::Fd fd{socket(AF_UNIX,SOCK_STREAM,0)};auto addr=p5::address();
        if(bind(fd.v,reinterpret_cast<sockaddr*>(&addr),sizeof(addr)) || listen(fd.v,1))throw std::runtime_error(strerror(errno));
        puts("READY");fflush(stdout);
        for(int i=0;i<std::stoi(argv[2]);++i){
            p5::Fd client{accept(fd.v,nullptr,nullptr)};if(client.v<0)throw std::runtime_error(strerror(errno));
            if(arena && std::getenv("P5_POISON")){check(cudaMemset(arena,0xa5,workspace_limit));check(cudaDeviceSynchronize());}
            printf("REQUEST ordinal=%d\n",i);serve(client.v);fflush(stdout);
        }
        shutdown_gpu();unlink(addr.sun_path);return 0;
    }catch(const std::exception& ex){fprintf(stderr,"GPU service: %s\n",ex.what());return 1;}
}
