#include "ground.h"
#include "renderer.h"
#include "raymath.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <fstream>

namespace ground {
namespace {

constexpr int CH = 32;  // cells per mesh chunk side

struct Chunk {
    Mesh mesh{};
    int i0 = 0, k0 = 0, nx = 0, nz = 0;  // first vertex column/row and counts
    bool dirty = true;
    Vector3 center{};
    float radius = 1;
};

struct Layer { float depth; Color c; };

struct Field {
    int w = 0, d = 0;
    float cell = 0.25f, x0 = 0, z0 = 0, h0 = 0, floor = -30;
    float tanA = 0.67f;
    std::vector<float> S, L, J, delta;  // solid, loose, per-cell repose (tan), settle scratch
    std::vector<Chunk> chunks;
    int ncx = 0, ncz = 0;
    // the part of the ground where dirt may still be sliding
    bool active = false;
    int ax0 = 0, az0 = 0, ax1 = -1, az1 = -1;
    unsigned version = 1, pileVer = 0, holeVer = 0;
    float pileMin = -1;
    Pile pileCache;
    float holeDepth = 0, holeVol = 0;
    Color top{74, 122, 48, 255}, looseC{138, 106, 68, 255};
    std::vector<Layer> layers;
    std::vector<Slide> slides;
    unsigned seen = 0;  // slides offered since the last read (for an even sample)
};

Field* F = nullptr;

inline int idx(int i, int k) { return k * F->w + i; }
inline float H(int i, int k) { int n = idx(i, k); return F->S[n] + F->L[n]; }

void touch(int i0, int k0, int i1, int k1) {
    i0 = std::max(i0 - 1, 0); k0 = std::max(k0 - 1, 0);
    i1 = std::min(i1 + 1, F->w - 1); k1 = std::min(k1 + 1, F->d - 1);
    if (i0 > i1 || k0 > k1) return;
    if (!F->active) { F->ax0 = i0; F->az0 = k0; F->ax1 = i1; F->az1 = k1; F->active = true; }
    else {
        F->ax0 = std::min(F->ax0, i0); F->az0 = std::min(F->az0, k0);
        F->ax1 = std::max(F->ax1, i1); F->az1 = std::max(F->az1, k1);
    }
    // mesh chunks: a cell moves its own vertex and its neighbours' normals
    for (auto& c : F->chunks)
        if (c.i0 <= i1 + 1 && c.i0 + c.nx - 1 >= i0 - 1 && c.k0 <= k1 + 1 && c.k0 + c.nz - 1 >= k0 - 1) c.dirty = true;
    F->version++;
}

float hash01(int i, int k) {
    unsigned h = (unsigned)i * 374761393u + (unsigned)k * 668265263u;
    h = (h ^ (h >> 13)) * 1274126177u;
    return ((h ^ (h >> 16)) & 0xffff) / 65535.0f;
}

void cellOf(float x, float z, float* fi, float* fk) {
    *fi = (x - F->x0) / F->cell - 0.5f;
    *fk = (z - F->z0) / F->cell - 0.5f;
}

int nearestCell(float x, float z, int* i, int* k) {
    *i = (int)std::floor((x - F->x0) / F->cell);
    *k = (int)std::floor((z - F->z0) / F->cell);
    return *i >= 0 && *k >= 0 && *i < F->w && *k < F->d;
}

float bilinear(const std::vector<float>* a, const std::vector<float>* b, float x, float z) {
    float fi, fk;
    cellOf(x, z, &fi, &fk);
    fi = std::clamp(fi, 0.0f, (float)(F->w - 1));
    fk = std::clamp(fk, 0.0f, (float)(F->d - 1));
    int i = std::min((int)fi, F->w - 2), k = std::min((int)fk, F->d - 2);
    float tx = fi - i, tz = fk - k;
    auto v = [&](int ii, int kk) { int n = idx(ii, kk); return (*a)[n] + (b ? (*b)[n] : 0.0f); };
    return (v(i, k) * (1 - tx) + v(i + 1, k) * tx) * (1 - tz) + (v(i, k + 1) * (1 - tx) + v(i + 1, k + 1) * tx) * tz;
}

Color mix(Color a, Color b, float t) {
    return Color{(unsigned char)(a.r + (b.r - a.r) * t), (unsigned char)(a.g + (b.g - a.g) * t),
                 (unsigned char)(a.b + (b.b - a.b) * t), 255};
}

Color colorAt(int i, int k) {
    int n = idx(i, k);
    float depth = F->h0 - F->S[n];
    // the lip of a hole is bare earth: it's the top of the wall below it
    float lowest = F->S[n];
    for (int dk = -1; dk <= 1; dk++)
        for (int di = -1; di <= 1; di++) {
            int ii = i + di, kk = k + dk;
            if (ii >= 0 && kk >= 0 && ii < F->w && kk < F->d) lowest = std::min(lowest, F->S[idx(ii, kk)]);
        }
    if (F->S[n] - lowest > 0.25f) depth = std::max(depth, 0.1f);
    Color c = F->top;
    if (depth > 0.03f) {
        c = F->layers.empty() ? F->looseC : F->layers[0].c;
        for (auto& l : F->layers)
            if (depth >= l.depth) c = l.c;
    }
    float t = std::clamp(F->L[n] / 0.06f, 0.0f, 1.0f);
    c = mix(c, F->looseC, t);
    float s = 0.9f + 0.1f * F->J[n] / std::max(F->tanA, 0.01f) * 0.5f + 0.05f * hash01(i * 7, k * 3);
    s = std::min(s, 1.05f);
    return Color{(unsigned char)std::min(255.0f, c.r * s), (unsigned char)std::min(255.0f, c.g * s),
                 (unsigned char)std::min(255.0f, c.b * s), 255};
}

void buildChunk(Chunk& c, bool first) {
    int nv = c.nx * c.nz;
    Mesh& m = c.mesh;
    if (first) {
        m.vertexCount = nv;
        m.triangleCount = (c.nx - 1) * (c.nz - 1) * 2;
        m.vertices = (float*)MemAlloc(nv * 3 * sizeof(float));
        m.normals = (float*)MemAlloc(nv * 3 * sizeof(float));
        m.texcoords = (float*)MemAlloc(nv * 2 * sizeof(float));
        m.colors = (unsigned char*)MemAlloc(nv * 4);
        m.indices = (unsigned short*)MemAlloc(m.triangleCount * 3 * sizeof(unsigned short));
        int t = 0;
        for (int k = 0; k < c.nz - 1; k++)
            for (int i = 0; i < c.nx - 1; i++) {
                unsigned short a = (unsigned short)(k * c.nx + i), b = a + 1, d = a + c.nx, e = d + 1;
                // split each quad along the diagonal that varies (looks less blocky on slopes)
                if ((i + k) & 1) {
                    m.indices[t++] = a; m.indices[t++] = d; m.indices[t++] = b;
                    m.indices[t++] = b; m.indices[t++] = d; m.indices[t++] = e;
                } else {
                    m.indices[t++] = a; m.indices[t++] = d; m.indices[t++] = e;
                    m.indices[t++] = a; m.indices[t++] = e; m.indices[t++] = b;
                }
            }
    }
    float lo = 1e9f, hi = -1e9f;
    for (int k = 0; k < c.nz; k++)
        for (int i = 0; i < c.nx; i++) {
            int gi = c.i0 + i, gk = c.k0 + k, v = k * c.nx + i;
            float x = F->x0 + (gi + 0.5f) * F->cell, z = F->z0 + (gk + 0.5f) * F->cell;
            float y = H(gi, gk);
            lo = std::min(lo, y); hi = std::max(hi, y);
            m.vertices[v * 3] = x; m.vertices[v * 3 + 1] = y; m.vertices[v * 3 + 2] = z;
            float hl = H(std::max(gi - 1, 0), gk), hr = H(std::min(gi + 1, F->w - 1), gk);
            float hd = H(gi, std::max(gk - 1, 0)), hu = H(gi, std::min(gk + 1, F->d - 1));
            Vector3 n = Vector3Normalize({hl - hr, 2 * F->cell, hd - hu});
            m.normals[v * 3] = n.x; m.normals[v * 3 + 1] = n.y; m.normals[v * 3 + 2] = n.z;
            m.texcoords[v * 2] = x * 0.5f; m.texcoords[v * 2 + 1] = z * 0.5f;
            Color col = colorAt(gi, gk);
            m.colors[v * 4] = col.r; m.colors[v * 4 + 1] = col.g; m.colors[v * 4 + 2] = col.b; m.colors[v * 4 + 3] = 255;
        }
    float sx = (c.nx - 1) * F->cell * 0.5f, sz = (c.nz - 1) * F->cell * 0.5f, sy = (hi - lo) * 0.5f;
    c.center = {F->x0 + (c.i0 + 0.5f) * F->cell + sx, (hi + lo) * 0.5f, F->z0 + (c.k0 + 0.5f) * F->cell + sz};
    c.radius = std::sqrt(sx * sx + sy * sy + sz * sz) + 0.5f;
    if (first) UploadMesh(&m, true);
    else {
        UpdateMeshBuffer(m, 0, m.vertices, nv * 3 * sizeof(float), 0);
        UpdateMeshBuffer(m, 2, m.normals, nv * 3 * sizeof(float), 0);
        UpdateMeshBuffer(m, 3, m.colors, nv * 4, 0);
    }
    c.dirty = false;
}

}  // namespace

void clear() {
    if (!F) return;
    for (auto& c : F->chunks)
        if (c.mesh.vaoId || c.mesh.vertices) UnloadMesh(c.mesh);
    delete F;
    F = nullptr;
}

bool exists() { return F != nullptr; }

void make(int w, int d, float cell, float x0, float z0, float h, float floor, float angle) {
    clear();
    F = new Field();
    F->w = std::max(w, 2); F->d = std::max(d, 2);
    F->cell = std::max(cell, 0.01f);
    F->x0 = x0; F->z0 = z0; F->h0 = h; F->floor = std::min(floor, h);
    F->tanA = std::tan(std::clamp(angle, 5.0f, 80.0f) * DEG2RAD);
    int n = F->w * F->d;
    F->S.assign(n, h);
    F->L.assign(n, 0);
    F->delta.assign(n, 0);
    F->J.resize(n);
    // each cell's angle varies a couple of degrees, so heaps aren't perfect octagons
    for (int k = 0; k < F->d; k++)
        for (int i = 0; i < F->w; i++)
            F->J[idx(i, k)] = std::tan(std::clamp(angle + (hash01(i, k) - 0.5f) * 5.0f, 5.0f, 80.0f) * DEG2RAD);
    F->ncx = (F->w - 2) / CH + 1;
    F->ncz = (F->d - 2) / CH + 1;
    for (int cz = 0; cz < F->ncz; cz++)
        for (int cx = 0; cx < F->ncx; cx++) {
            Chunk c;
            c.i0 = cx * CH; c.k0 = cz * CH;
            c.nx = std::min(CH, F->w - 1 - c.i0) + 1;
            c.nz = std::min(CH, F->d - 1 - c.k0) + 1;
            F->chunks.push_back(c);
        }
}

void setColors(Color top, Color loose) {
    if (!F) return;
    F->top = top; F->looseC = loose;
    for (auto& c : F->chunks) c.dirty = true;
}

void addLayer(float depth, Color c) {
    if (!F) return;
    F->layers.push_back({depth, c});
    std::sort(F->layers.begin(), F->layers.end(), [](const Layer& a, const Layer& b) { return a.depth < b.depth; });
    for (auto& ch : F->chunks) ch.dirty = true;
}

float height(float x, float z) { return F ? bilinear(&F->S, &F->L, x, z) : 0; }
float solid(float x, float z) {
    int i, k;
    if (!F) return 0;
    if (!nearestCell(x, z, &i, &k)) return F->h0;
    return F->S[idx(i, k)];
}
float loose(float x, float z) {
    int i, k;
    if (!F || !nearestCell(x, z, &i, &k)) return 0;
    return F->L[idx(i, k)];
}

void dig(float x, float y, float z, float r, float vol, float* bank, float* looseOut) {
    *bank = 0; *looseOut = 0;
    if (!F || r <= 0 || vol <= 0) return;
    float area = F->cell * F->cell;
    int i0 = (int)std::floor((x - r - F->x0) / F->cell), i1 = (int)std::floor((x + r - F->x0) / F->cell);
    int k0 = (int)std::floor((z - r - F->z0) / F->cell), k1 = (int)std::floor((z + r - F->z0) / F->cell);
    i0 = std::max(i0, 0); k0 = std::max(k0, 0); i1 = std::min(i1, F->w - 1); k1 = std::min(k1, F->d - 1);
    struct Take { int n; float amt; };
    std::vector<Take> takes;
    float total = 0;
    for (int k = k0; k <= k1; k++)
        for (int i = i0; i <= i1; i++) {
            float cx = F->x0 + (i + 0.5f) * F->cell - x, cz = F->z0 + (k + 0.5f) * F->cell - z;
            float dd = cx * cx + cz * cz;
            if (dd > r * r) continue;
            float s = std::sqrt(r * r - dd);
            int n = idx(i, k);
            float top = F->S[n] + F->L[n];
            float bottom = std::max(y - s, F->floor);
            float amt = std::min(top, y + s) - bottom;
            // the floor only stops solid earth; loose dirt can always be lifted off it
            amt = std::min(amt, top - std::min(F->floor, F->S[n]));
            if (amt <= 0) continue;
            takes.push_back({n, amt});
            total += amt * area;
        }
    if (total <= 0) return;
    float f = std::min(1.0f, vol / total);
    for (auto& t : takes) {
        float a = t.amt * f;
        float fromL = std::min(a, F->L[t.n]);
        F->L[t.n] -= fromL;
        a -= fromL;
        float fromS = std::min(a, std::max(0.0f, F->S[t.n] - F->floor));
        F->S[t.n] -= fromS;
        *looseOut += fromL * area;
        *bank += fromS * area;
    }
    touch(i0, k0, i1, k1);
}

float dump(float x, float z, float r, float vol) {
    if (!F || vol <= 0) return 0;
    r = std::max(r, F->cell * 0.75f);
    float area = F->cell * F->cell;
    int i0 = std::max(0, (int)std::floor((x - r - F->x0) / F->cell)), i1 = std::min(F->w - 1, (int)std::floor((x + r - F->x0) / F->cell));
    int k0 = std::max(0, (int)std::floor((z - r - F->z0) / F->cell)), k1 = std::min(F->d - 1, (int)std::floor((z + r - F->z0) / F->cell));
    float sum = 0;
    std::vector<std::pair<int, float>> ws;
    for (int k = k0; k <= k1; k++)
        for (int i = i0; i <= i1; i++) {
            float cx = F->x0 + (i + 0.5f) * F->cell - x, cz = F->z0 + (k + 0.5f) * F->cell - z;
            float w = 1 - (cx * cx + cz * cz) / (r * r);
            if (w <= 0) continue;
            ws.push_back({idx(i, k), w});
            sum += w;
        }
    if (sum <= 0) return 0;
    for (auto& p : ws) F->L[p.first] += vol * p.second / sum / area;
    touch(i0, k0, i1, k1);
    return vol;
}

int settle(int steps) {
    if (!F) return 0;
    static const int DI[8] = {1, -1, 0, 0, 1, 1, -1, -1};
    static const int DK[8] = {0, 0, 1, -1, 1, -1, 1, -1};
    const float DIST[8] = {1, 1, 1, 1, 1.41421f, 1.41421f, 1.41421f, 1.41421f};
    int moved = 0;
    for (int s = 0; s < steps && F->active; s++) {
        int x0 = F->ax0, z0 = F->az0, x1 = F->ax1, z1 = F->az1;
        int nx0 = F->w, nz0 = F->d, nx1 = -1, nz1 = -1;
        moved = 0;
        for (int k = std::max(z0 - 1, 0); k <= std::min(z1 + 1, F->d - 1); k++)
            for (int i = std::max(x0 - 1, 0); i <= std::min(x1 + 1, F->w - 1); i++) F->delta[idx(i, k)] = 0;
        for (int k = z0; k <= z1; k++)
            for (int i = x0; i <= x1; i++) {
                int n = idx(i, k);
                float l = F->L[n];
                if (l <= 1e-6f) continue;
                float h = F->S[n] + l;
                float q[8], sum = 0;
                for (int j = 0; j < 8; j++) {
                    q[j] = 0;
                    int ii = i + DI[j], kk = k + DK[j];
                    if (ii < 0 || kk < 0 || ii >= F->w || kk >= F->d) continue;
                    float drop = h - H(ii, kk) - F->J[n] * DIST[j] * F->cell;
                    // the shares must stay small: 8 neighbours all trading at once would otherwise
                    // overshoot, and a checkerboard ripple grows into spikes
                    if (drop > 0.0005f) { q[j] = drop * (j < 4 ? 0.1f : 0.05f); sum += q[j]; }
                }
                if (sum <= 0) continue;
                float scale = sum > l ? l / sum : 1.0f;
                for (int j = 0; j < 8; j++)
                    if (q[j] > 0) F->delta[idx(i + DI[j], k + DK[j])] += q[j] * scale;
                F->delta[n] -= sum * scale;
                moved++;
                float out = sum * scale;
                if (out > 0.0015f) {
                    float dx = 0, dz = 0;
                    for (int j = 0; j < 8; j++) { dx += DI[j] * q[j]; dz += DK[j] * q[j]; }
                    float dl = std::sqrt(dx * dx + dz * dz);
                    if (dl > 1e-6f) {
                        Slide sl{F->x0 + (i + 0.5f) * F->cell, h, F->z0 + (k + 0.5f) * F->cell, dx / dl, dz / dl, out};
                        // keep an even sample of up to 96 (reservoir sampling)
                        F->seen++;
                        if (F->slides.size() < 96) F->slides.push_back(sl);
                        else {
                            unsigned r = (unsigned)(hash01((int)F->seen, (int)F->version) * F->seen);
                            if (r < F->slides.size()) F->slides[r] = sl;
                        }
                    }
                }
                nx0 = std::min(nx0, i); nz0 = std::min(nz0, k); nx1 = std::max(nx1, i); nz1 = std::max(nz1, k);
            }
        if (!moved) { F->active = false; break; }
        for (int k = std::max(z0 - 1, 0); k <= std::min(z1 + 1, F->d - 1); k++)
            for (int i = std::max(x0 - 1, 0); i <= std::min(x1 + 1, F->w - 1); i++) {
                int n = idx(i, k);
                if (F->delta[n] != 0) F->L[n] = std::max(0.0f, F->L[n] + F->delta[n]);
            }
        F->active = false;
        touch(nx0, nz0, nx1, nz1);  // what slid, and where it landed
    }
    return moved;
}

bool ray(Vector3 o, Vector3 dir, float dist, Vector3* hit) {
    if (!F) return false;
    dir = Vector3Normalize(dir);
    float step = F->cell * 0.4f, prev = 0;
    float minX = F->x0, maxX = F->x0 + F->w * F->cell, minZ = F->z0, maxZ = F->z0 + F->d * F->cell;
    for (float t = 0; t <= dist; t += step) {
        Vector3 p = Vector3Add(o, Vector3Scale(dir, t));
        if (p.x < minX || p.x > maxX || p.z < minZ || p.z > maxZ) { prev = t; continue; }
        if (p.y <= height(p.x, p.z)) {
            float a = prev, b = t;
            for (int j = 0; j < 10; j++) {
                float m = (a + b) * 0.5f;
                Vector3 q = Vector3Add(o, Vector3Scale(dir, m));
                if (q.y <= height(q.x, q.z)) b = m; else a = m;
            }
            *hit = Vector3Add(o, Vector3Scale(dir, b));
            return true;
        }
        prev = t;
    }
    return false;
}

Pile pile(float min) {
    if (!F) return {};
    if (F->pileVer == F->version && F->pileMin == min) return F->pileCache;
    Pile p;
    int best = -1;
    float bh = min;
    for (int n = 0; n < F->w * F->d; n++) {
        float h = F->S[n] + F->L[n] - F->h0;
        if (h > bh) { bh = h; best = n; }
    }
    if (best >= 0) {
        std::vector<unsigned char> seen(F->w * F->d, 0);
        std::vector<int> stack{best};
        seen[best] = 1;
        int lo_i = F->w, hi_i = -1, lo_k = F->d, hi_k = -1;
        float vol = 0, area = F->cell * F->cell;
        while (!stack.empty()) {
            int n = stack.back();
            stack.pop_back();
            int i = n % F->w, k = n / F->w;
            vol += (F->S[n] + F->L[n] - F->h0) * area;
            lo_i = std::min(lo_i, i); hi_i = std::max(hi_i, i); lo_k = std::min(lo_k, k); hi_k = std::max(hi_k, k);
            const int di[4] = {1, -1, 0, 0}, dk[4] = {0, 0, 1, -1};
            for (int j = 0; j < 4; j++) {
                int ii = i + di[j], kk = k + dk[j];
                if (ii < 0 || kk < 0 || ii >= F->w || kk >= F->d) continue;
                int m = idx(ii, kk);
                if (seen[m] || F->S[m] + F->L[m] - F->h0 <= min) continue;
                seen[m] = 1;
                stack.push_back(m);
            }
        }
        p.height = bh;
        p.x = F->x0 + (best % F->w + 0.5f) * F->cell;
        p.z = F->z0 + (best / F->w + 0.5f) * F->cell;
        p.width = std::max(hi_i - lo_i + 1, hi_k - lo_k + 1) * F->cell;
        p.volume = vol;
    }
    F->pileCache = p;
    F->pileVer = F->version;
    F->pileMin = min;
    return p;
}

void hole(float* depth, float* volume) {
    *depth = 0; *volume = 0;
    if (!F) return;
    if (F->holeVer != F->version) {
        float lo = 0, vol = 0, area = F->cell * F->cell;
        for (int n = 0; n < F->w * F->d; n++) {
            lo = std::min(lo, F->S[n] + F->L[n] - F->h0);
            if (F->S[n] < F->h0) vol += (F->h0 - F->S[n]) * area;
        }
        F->holeDepth = -lo;
        F->holeVol = vol;
        F->holeVer = F->version;
    }
    *depth = F->holeDepth;
    *volume = F->holeVol;
}

std::vector<Slide> slides() {
    std::vector<Slide> out;
    if (!F) return out;
    out.swap(F->slides);
    F->seen = 0;
    return out;
}

void draw(Renderer& r, int tex) {
    if (!F) return;
    for (auto& c : F->chunks) {
        if (c.dirty) buildChunk(c, c.mesh.vaoId == 0);
        r.mesh(&c.mesh, MatrixIdentity(), WHITE, tex);
        r.cullSphere(c.center, c.radius);
    }
}

bool saveTo(const std::string& path) {
    if (!F) return false;
    std::string tmp = path + ".tmp";
    {
        std::ofstream out(tmp, std::ios::binary);
        if (!out) return false;
        int hdr[2] = {F->w, F->d};
        out.write((const char*)hdr, sizeof hdr);
        out.write((const char*)F->S.data(), F->S.size() * sizeof(float));
        out.write((const char*)F->L.data(), F->L.size() * sizeof(float));
        if (!out) return false;
    }
    std::remove(path.c_str());
    return std::rename(tmp.c_str(), path.c_str()) == 0;
}

bool loadFrom(const std::string& path) {
    if (!F) return false;
    std::ifstream in(path, std::ios::binary);
    int hdr[2] = {0, 0};
    if (!in.read((char*)hdr, sizeof hdr) || hdr[0] != F->w || hdr[1] != F->d) return false;
    std::vector<float> S(F->S.size()), L(F->L.size());
    if (!in.read((char*)S.data(), S.size() * sizeof(float)) || !in.read((char*)L.data(), L.size() * sizeof(float)))
        return false;
    F->S = S;
    F->L = L;
    F->active = false;
    touch(0, 0, F->w - 1, F->d - 1);
    for (auto& c : F->chunks) c.dirty = true;
    return true;
}

}  // namespace ground
