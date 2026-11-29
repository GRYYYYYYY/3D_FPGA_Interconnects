// Deliberately direct specification for differential testing on bounded graphs.
#pragma once
#include "workload.hpp"
#include <algorithm>
#include <cmath>
#include <cstring>
#include <stdexcept>
#include <type_traits>
#include <vector>

namespace unified {
struct NoObserver {};
inline bool precedes(la::Cost a, la::Cost b) {
    return a.delay == b.delay ? a.congestion < b.congestion : a.delay < b.delay;
}
inline unsigned bucket(float delay) {
    uint32_t word;
    std::memcpy(&word, &delay, sizeof(word));
    return word >> 20;
}
template<class Workload,class Observe=NoObserver>
std::vector<la::Cost> reference(const Workload& w, size_t sample,Observe observe={}) {
    const auto n = w.h.nodes;
    constexpr unsigned absent = UINT32_MAX;
    std::vector<la::Cost> labels(n, {INFINITY, INFINITY});
    std::vector<unsigned> pending(n, absent);
    std::vector<bool> expanded(n), wanted(w.h.cells);
    std::vector<la::Cost> output(w.h.cells, {la::missing(), la::missing()});
    size_t targets = 0, recorded = 0;
    for (size_t u = 0; u < n; ++u) {
        int cell = w.cell[sample*n + u];
        if (w.node[u].type == 1 && cell >= 0 && !wanted[cell]) {
            wanted[cell] = true;
            ++targets;
        }
    }
    auto src = w.job[sample].source;
    labels[src] = {0, 0};
    pending[src] = 0;
    while (recorded < targets) {
        unsigned key = *std::min_element(pending.begin(), pending.end());
        if (key == absent) break;
        std::vector<size_t> active;
        auto proposal = labels;
        for (size_t u = 0; u < n; ++u) {
            if (pending[u] != key) continue;
            pending[u] = absent;
            expanded[u] = true;
            active.push_back(u);
        }
        if constexpr (!std::is_same_v<Observe,NoObserver>)
            observe(key,labels,pending,expanded,output);
        for (auto u : active) {
            for (auto i = w.row[u]; i < w.row[u+1]; ++i) {
                auto v = w.edge[i].dst;
                int eligible = la::eligible(w.node[u], w.node[v]);
                if (eligible < 0) break;
                if (!eligible) continue;
                auto cost = w.cost[w.node[v].cost];
                la::Cost pair{labels[u].delay + cost.delay, labels[u].congestion + cost.congestion};
                if (!la::numeric(pair.delay) || !la::numeric(pair.congestion))
                    throw std::domain_error("candidate outside FP32 domain");
                if (precedes(pair, proposal[v])) proposal[v] = pair;
            }
        }
        for (size_t v = 0; v < n; ++v)
            if (precedes(proposal[v], labels[v])) pending[v] = bucket(proposal[v].delay);
        labels.swap(proposal);
        if (std::find(pending.begin(), pending.end(), key) != pending.end()) continue;
        for (size_t u = 0; u < n; ++u) {
            if (!expanded[u]) continue;
            expanded[u] = false;
            int cell = w.cell[sample*n + u];
            if (w.node[u].type != 1 || cell < 0) continue;
            bool first = std::isnan(output[cell].delay);
            if (first || precedes(labels[u], output[cell])) output[cell] = labels[u];
            recorded += first;
        }
    }
    return output;
}
}
