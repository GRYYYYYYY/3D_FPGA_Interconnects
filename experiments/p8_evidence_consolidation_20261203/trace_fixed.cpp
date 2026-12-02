#include <cstdio>
static FILE* trace_stream;
#include "bucket61.hpp"
int main(int argc,char** argv) {
    if (argc!=2) return 1;
    la::Workload data(argv[1]);
    la61::Prepared prepared(data);
    trace_stream=fopen("fixed-events.bin","wb");
    if (!trace_stream) return 2;
    for (size_t q=0;q<data.job.size();++q) {
        auto job=data.job[q];
        uint32_t header[]={UINT32_MAX,job.source,job.segment,job.channel};
        fwrite(header,sizeof(header),1,trace_stream);
        la61::ScratchT<std::map<uint32_t,std::vector<uint32_t>>> scratch(data.h.nodes);
        std::vector<la::Cost> output(data.h.cells);
        auto result=la61::search<false>(data,q,prepared.targets[q],20,scratch,output.data());
        if (result.status || memcmp(output.data(),data.golden.data()+q*data.h.cells,8*data.h.cells)) return 3;
    }
    return fclose(trace_stream);
}
