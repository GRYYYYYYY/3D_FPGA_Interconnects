#include "prepare_v2.hpp"
#include <omp.h>
#include <cfenv>
#include <cstdio>
#include <cstdlib>
extern "C" int la_backend_v2(const la::InputV2* input, la::Cost* out, la::Stats* stats,
                             la::BackendMetrics* metrics, char* error, uint32_t error_size) {
    using Clock=std::chrono::steady_clock;
    auto elapsed=[](auto t){return std::chrono::duration<double>(Clock::now()-t).count();};
    try {
        if (!input || !out || !stats || !metrics) throw std::invalid_argument("null v2 buffer");
        auto begin=Clock::now();
        auto targets=unified::prepare(*input);
        unified::MappedView w(*input);
        const auto& a=input->graph;
        using Scratch=la61::ScratchT<std::map<uint32_t,std::vector<uint32_t>>>;
        std::vector<Scratch> scratch;
        for (unsigned i=0; i<a.contexts; ++i) scratch.emplace_back(a.n);
        *metrics={2,1,elapsed(begin),0,0,0,0};
        auto search_start=Clock::now();
        unsigned failed=0;
        #pragma omp parallel for schedule(dynamic) num_threads(a.contexts) reduction(max:failed)
        for (unsigned q=0; q<a.nj; ++q) {
            try {
                std::fesetround(FE_TONEAREST);
                auto p=la61::search<false>(w,q,targets[q],20,scratch[omp_get_thread_num()],out+size_t(q)*a.nc);
                stats[q]={p.updates,p.processed,p.raw,p.processed,p.pending_peak,p.status};
                failed=std::max(failed,p.status);
            } catch (...) { stats[q].status=la::INVALID_INPUT; failed=la::INVALID_INPUT; }
        }
        metrics->resident_s=elapsed(search_start);
        auto release=Clock::now();
        scratch.clear();
        metrics->release_s=elapsed(release);
        metrics->service_s=elapsed(begin);
        if (failed) throw std::runtime_error("incomplete v2 sample");
        if (auto path=std::getenv("LA_SAMPLE_OUTPUT")) {
            std::ofstream f(path,std::ios::binary);
            la::write(f,out,size_t(a.nj)*a.nc);
        }
        return 0;
    } catch (const std::exception& e) {
        if (error_size) std::snprintf(error,error_size,"%s",e.what());
        return 1;
    }
}
