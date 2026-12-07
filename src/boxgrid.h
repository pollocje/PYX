// A flat grid over x/z that remembers which boxes touch each cell, so collision and ray tests only look at
// the boxes nearby instead of every box in the map. A box can sit in several cells, so a query may hand the
// same box over more than once: callers only take the best answer, so that does no harm.
#pragma once
#include <cmath>
#include <cstdint>
#include <unordered_map>
#include <vector>

struct BoxGrid {
    float cell = 4;
    std::unordered_map<int64_t, std::vector<int>> cells;
    std::vector<int> big;  // boxes too big to file cell by cell (ground planes): always looked at
    bool dirty = true;

    static int64_t key(int i, int j) { return ((int64_t)i << 32) ^ (int64_t)(uint32_t)j; }
    int at(float v) const { return (int)std::floor(v / cell); }

    void clear() { cells.clear(); big.clear(); dirty = false; }

    void add(int id, float x0, float z0, float x1, float z1) {
        int i0 = at(x0), i1 = at(x1), j0 = at(z0), j1 = at(z1);
        if ((int64_t)(i1 - i0 + 1) * (j1 - j0 + 1) > 2048) { big.push_back(id); return; }
        for (int i = i0; i <= i1; i++)
            for (int j = j0; j <= j1; j++) cells[key(i, j)].push_back(id);
    }

    // f(id) for every box that may touch the rectangle
    template <class F> void query(float x0, float z0, float x1, float z1, F f) const {
        for (int id : big) f(id);
        int i0 = at(x0), i1 = at(x1), j0 = at(z0), j1 = at(z1);
        if ((int64_t)(i1 - i0 + 1) * (j1 - j0 + 1) > 4096) {  // a huge area: everything
            for (const auto& c : cells) for (int id : c.second) f(id);
            return;
        }
        for (int i = i0; i <= i1; i++)
            for (int j = j0; j <= j1; j++) {
                auto it = cells.find(key(i, j));
                if (it != cells.end()) for (int id : it->second) f(id);
            }
    }

    // Walks the cells a ray passes through, nearest first. f(id) returns the nearest hit so far, and the walk
    // stops once the next cell starts further away than that. d must be normalized.
    template <class F> void ray(float ox, float oz, float dx, float dz, float maxT, F f) const {
        float best = maxT;
        for (int id : big) best = std::fmin(best, f(id));
        int i = at(ox), j = at(oz);
        int si = dx > 0 ? 1 : -1, sj = dz > 0 ? 1 : -1;
        const float INF = 1e30f;
        float tdx = std::fabs(dx) > 1e-9f ? cell / std::fabs(dx) : INF;
        float tdz = std::fabs(dz) > 1e-9f ? cell / std::fabs(dz) : INF;
        float tx = std::fabs(dx) > 1e-9f ? ((si > 0 ? (i + 1) * cell : i * cell) - ox) / dx : INF;
        float tz = std::fabs(dz) > 1e-9f ? ((sj > 0 ? (j + 1) * cell : j * cell) - oz) / dz : INF;
        float enter = 0;
        for (int n = 0; n < 100000 && enter <= best; n++) {
            auto it = cells.find(key(i, j));
            if (it != cells.end())
                for (int id : it->second) best = std::fmin(best, f(id));
            if (tx < tz) { enter = tx; tx += tdx; i += si; }
            else { enter = tz; tz += tdz; j += sj; }
            if (enter > maxT) break;
        }
    }
};
