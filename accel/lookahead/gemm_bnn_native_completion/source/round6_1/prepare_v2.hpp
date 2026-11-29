#pragma once
#include "bucket61.hpp"
#include "../include/mapping_v2.hpp"
namespace unified {
struct IndexedCells {
    la::MapV2 m;
    size_t n;
    int operator[](size_t flat) const {
        int i = m.rr_to_pin[flat % n];
        return i < 0 ? -1 : la::pin_cell(m, flat/n, unsigned(i));
    }
};
struct MappedView : la61::View {
    IndexedCells cell;
    explicit MappedView(const la::InputV2& a)
        : la61::View(la61::view(a.graph)), cell{a.map, a.graph.n} {}
};

inline std::vector<unsigned> prepare(const la::InputV2& input) {
    const auto& a = input.graph;
    const auto& m = input.map;
    if (input.version != 2 || a.version != 2 || a.cells || !a.n || !a.nj || !a.nc ||
        !a.contexts || a.contexts > 16 || !a.row || !a.nodes || !a.jobs || !a.costs ||
        (a.ne && !a.edges) || !m.rr_to_pin || m.count > a.n || !m.width || !m.height ||
        a.nc > INT32_MAX || a.nc % (uint64_t(m.width)*m.height))
        throw std::invalid_argument("invalid v2 graph/geometry");
    if (m.kind == la::Mapping::compact) {
        if (m.count && !m.compact_cells) throw std::invalid_argument("missing compact cells");
    } else if (m.kind != la::Mapping::geometry || !m.wires || (m.count && !m.pins))
        throw std::invalid_argument("invalid mapping kind or geometry");
    if (a.row[0] || a.row[a.n] != a.ne) throw std::invalid_argument("bad CSR endpoints");
    unsigned ipin = 0;
    for (unsigned u = 0; u < a.n; ++u) {
        auto node = a.nodes[u];
        if (a.row[u] > a.row[u+1] || node.cost >= a.nk ||
            m.rr_to_pin[u] != (node.type==1 ? int(ipin++) : -1))
            throw std::invalid_argument("bad CSR, cost or IPIN ordinal");
        if (node.inter && node.type!=2 &&
            (!la::numeric(a.costs[node.cost].delay) || !la::numeric(a.costs[node.cost].congestion)))
            throw std::domain_error("cost outside numeric domain");
    }
    if (ipin != m.count) throw std::invalid_argument("IPIN count mismatch");
    for (size_t e=0; e<a.ne; ++e)
        if (a.edges[e].dst>=a.n) throw std::invalid_argument("invalid edge");
#ifdef LA_PROFILE_PREPARATION
    auto count_start=std::chrono::steady_clock::now();
#endif
    std::vector<bool> seen(a.nc);
    std::vector<unsigned> targets(a.nj);
    for (unsigned q=0; q<a.nj; ++q) {
        if (a.jobs[q].source >= a.n) throw std::invalid_argument("invalid source");
        std::fill(seen.begin(),seen.end(),false);
        for (unsigned i=0; i<m.count; ++i) {
            int c=la::pin_cell(m,q,i);
            if (c < -1 || c >= int64_t(a.nc)) throw std::invalid_argument("invalid cell");
            if (c >= 0 && !seen[c]) { seen[c]=true; ++targets[q]; }
        }
    }
#ifdef LA_PROFILE_PREPARATION
    std::fprintf(stdout,"LA_TARGETS ipins=%u samples=%u count_s=%.9f\n",m.count,a.nj,
                 std::chrono::duration<double>(std::chrono::steady_clock::now()-count_start).count());
#endif
    return targets;
}
}
