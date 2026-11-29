#pragma once
#include <cstddef>
namespace la {
enum class Mapping : unsigned { compact = 1, geometry = 2 };
struct Wire {
    int xlo, xhi, ylo, yhi, layer;
    unsigned axis;  // X, Y, Z = 0, 1, 2
    int direction;  // INC = 1, DEC = -1, other = 0
};
struct Pin {
    int x, y, layer, adjusted_x, adjusted_y;
};
struct MapV2 {
    Mapping kind;
    unsigned width, height, count;
    const int* rr_to_pin;
    const int* compact_cells;
    const Wire* wires;
    const Pin* pins;
};
LA_HD inline int phi(Wire s, Pin t, unsigned width, unsigned height) {
    if (t.x < (s.direction < 0 ? s.xhi : s.xlo) ||
        t.y < (s.direction < 0 ? s.yhi : s.ylo)) return -1;
    int dx, dy;
    if (s.axis == 2) {
        dx = t.adjusted_x - s.xlo;
        dy = t.adjusted_y - s.ylo;
        if (dx < 0) dx = -dx;
        if (dy < 0) dy = -dy;
    } else {
        bool vertical = s.axis == 1;
        int lo = vertical ? s.ylo : s.xlo, hi = vertical ? s.yhi : s.xhi;
        int end = vertical ? t.y : t.x, side = vertical ? t.x : t.y;
        int start = vertical ? s.xlo : s.ylo;
        int cross = side > start+1 ? side-start : side < start ? start-side+1 : 0;
        int along = end > hi ? end-hi-(cross!=0) : end < lo ? lo-end-(cross!=0) : 0;
        int last = int(vertical ? height : width)-1;
        if (((end < lo && s.direction == 1) || (end > hi && s.direction == -1))
            && !(lo == 0 && s.direction == -1) && !(lo == last && s.direction == 1)) ++along;
        dx = vertical ? cross : along;
        dy = vertical ? along : cross;
    }
    return (t.layer*int(width) + dx)*int(height) + dy;
}
LA_HD inline int pin_cell(MapV2 m, unsigned q, unsigned i) {
    return m.kind == Mapping::compact ? m.compact_cells[size_t(q)*m.count+i]
                                      : phi(m.wires[q], m.pins[i], m.width, m.height);
}
struct InputV2 {
    unsigned version;
    BackendInput graph; // version 2; cells must be null
    MapV2 map;
};
using BackendV2 = int(*)(const InputV2*, Cost*, Stats*, BackendMetrics*, char*, uint32_t);
}
