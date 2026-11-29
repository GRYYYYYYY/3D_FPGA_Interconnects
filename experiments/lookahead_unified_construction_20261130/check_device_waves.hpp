// Included only by the bounded differential-test build. One row per live
// sample just after extraction and expansion, before committing proposals.
struct ExpectedWave {
    unsigned key;
    std::vector<la::Cost> label,output;
    std::vector<unsigned> pending;
    std::vector<bool> closed;
};
struct DeviceWaveCheck {
    std::vector<std::vector<ExpectedWave>> traces;
    template<class W> void prepare(const W& w) {
        if(w.h.nodes>64 || w.h.jobs>8 || w.h.cells>256)
            throw std::invalid_argument("test capture requires bounded graph");
        traces.resize(w.h.jobs);
        for(unsigned q=0;q<w.h.jobs;++q)
            unified::reference(w,q,[&](unsigned key,const auto& label,const auto& pending,
                                       const auto& closed,const auto& out){
                traces[q].push_back({key,label,out,pending,closed});
            });
    }
    template<class T> static std::vector<T> get(T* p,size_t count) {
        std::vector<T> h(count);check(cudaMemcpy(h.data(),p,count*sizeof(T),cudaMemcpyDeviceToHost));return h;
    }
    static Pair pack(la::Cost p) {
        return std::isnan(p.delay)?infinity_pair:(Pair(la61::bits(p.delay))<<32)|la61::bits(p.congestion);
    }
    void verify(unsigned t,State s,Wave* waves,unsigned n,unsigned nc) const {
        auto m=get(waves,traces.size());
        for(size_t q=0;q<traces.size();++q){
            if(m[q].done){
                if(t<traces[q].size())throw std::runtime_error("premature sample completion");
                continue;
            }
            const auto& ref=traces[q].at(t);
            auto pending=get(s.pending+q*n,n);
            auto closed=get(s.in_closed+q*n,n);
            auto labels=get(s.label+q*n,n);
            auto out=get(s.output+q*nc,nc);
            if(m[q].key!=ref.key || pending!=ref.pending)
                throw std::runtime_error("key or pending difference");
            for(unsigned u=0;u<n;++u)
                if(bool(closed[u])!=ref.closed[u] || labels[u]!=pack(ref.label[u]))
                    throw std::runtime_error("closure or committed label difference");
            for(unsigned i=0;i<nc;++i)
                if(out[i]!=pack(ref.output[i]))throw std::runtime_error("wave output difference");
        }
    }
};
