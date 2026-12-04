#include "boot.h"
#include "audio.h"
#include "raymath.h"
#include "renderer.h"
#include "ui.h"
#include <algorithm>
#include <cmath>
#include <cstring>

namespace {
constexpr float LENGTH = 6.4f;
constexpr float NOTES[3] = {0.8f, 1.25f, 1.7f};  // soft bells while it slows down
constexpr float STOP = 1.9f;                     // the disc has stopped
constexpr float BLINK = 2.45f;
constexpr float NAME = 2.65f;                    // name and chord
constexpr float EMBLEM_Y = 1.0f, EMBLEM_R = 1.75f;
constexpr int FACETS = 24;
constexpr int DISC_VERTS = 24 * 140;             // room for the rebuilt mesh

using Poly = std::vector<Vector2>;

float ease(float t) { t = Clamp(t, 0, 1); return t * t * (3 - 2 * t); }
float easeOut(float t) { t = 1 - Clamp(t, 0, 1); return 1 - t * t * t; }
float overshoot(float t) {
    t = Clamp(t, 0, 1) - 1;
    return 1 + t * t * (2.4f * t + 1.4f);
}
Vector2 polar(float deg, float r) { return {std::cos(deg * DEG2RAD) * r, std::sin(deg * DEG2RAD) * r}; }

// Color of the facet whose middle is at `deg`: silver with two rainbow streaks. The light stays
// put, so the colors run through the facets while the disc turns.
Color facetColor(float deg) {
    float m = 0.5f + 0.5f * std::cos(2 * (deg - 65) * DEG2RAD);
    Color c = ColorLerp(ui::hex(0xa4b0cc), ui::hex(0xf2f5ff), m);
    const unsigned stops[5] = {0xff5a4a, 0xffc830, 0x4fd68a, 0x3c8cff, 0x9a6cff};
    float t = std::fmod(std::fmod(deg - 15, 180) + 180, 180) / 75;
    return t < 1 ? ColorLerp(c, ui::hex(stops[(int)(t * 5)]), 0.82f) : c;
}

// The pupil: a chunky pixel blob (a 5x5 block grid with the corners knocked out), as a fraction of
// the disc's radius (counter-clockwise).
const Vector2 PUPIL[12] = {{0.25f, -0.15f}, {0.25f, 0.15f}, {0.15f, 0.15f}, {0.15f, 0.25f},
                           {-0.15f, 0.25f}, {-0.15f, 0.15f}, {-0.25f, 0.15f}, {-0.25f, -0.15f},
                           {-0.15f, -0.15f}, {-0.15f, -0.25f}, {0.15f, -0.25f}, {0.15f, -0.15f}};
constexpr int PUPIL_N = sizeof PUPIL / sizeof PUPIL[0];
// One block of the grid, up and right of the middle, is a white glint.
const Rectangle GLINT{0.05f, 0.05f, 0.1f, 0.1f};

// How far the pupil reaches in a direction: slit 0 = round hole, 1 = pixel pupil.
float pupilAt(float deg, float slit) {
    Vector2 d{std::cos(deg * DEG2RAD), std::sin(deg * DEG2RAD)};
    float r = 0.2f;
    for (int i = 0; i < PUPIL_N; i++) {
        Vector2 a = PUPIL[i], e = Vector2Subtract(PUPIL[(i + 1) % PUPIL_N], a);
        float den = d.x * e.y - d.y * e.x;
        if (std::fabs(den) < 1e-6f) continue;
        float t = (a.x * e.y - a.y * e.x) / den, u = (a.x * d.y - a.y * d.x) / den;
        if (t > 0 && u >= -1e-4f && u <= 1.0001f) r = t;
    }
    return 0.2f + (r - 0.2f) * slit;
}

// Every angle where the disc's outline bends, for a disc turned by `spin`.
std::vector<float> discAngles(float spin) {
    std::vector<float> a;
    for (int i = 0; i < FACETS; i++) a.push_back(std::fmod(std::fmod(spin + i * 360.0f / FACETS, 360) + 360, 360));
    for (int i = 0; i < 36; i++) a.push_back(i * 10.0f);
    for (Vector2 p : PUPIL) a.push_back(std::fmod(std::atan2(p.y, p.x) * RAD2DEG + 360, 360));
    std::sort(a.begin(), a.end());
    std::vector<float> out;
    for (float x : a)
        if (out.empty() || x - out.back() > 0.02f) out.push_back(x);
    if (360 - out.back() + out[0] < 0.02f) out.pop_back();
    out.push_back(out[0] + 360);
    return out;
}

// Outer edge: straight across each facet.
float rimAt(float deg, float spin) {
    float w = 360.0f / FACETS, o = std::fmod(std::fmod(deg - spin, w) + w, w) - w / 2;
    return std::cos(w / 2 * DEG2RAD) / std::cos(o * DEG2RAD);
}

float facetMiddle(float deg, float spin) {
    float w = 360.0f / FACETS;
    return (std::floor((deg - spin) / w) + 0.5f) * w + spin;
}

float cross(Vector2 a, Vector2 b, Vector2 c) { return (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x); }

std::vector<int> earClip(const Poly& p) {
    std::vector<int> idx(p.size()), out;
    for (size_t i = 0; i < p.size(); i++) idx[i] = (int)i;
    while (idx.size() > 3) {
        bool found = false;
        for (size_t i = 0; i < idx.size() && !found; i++) {
            int a = idx[(i + idx.size() - 1) % idx.size()], b = idx[i], c = idx[(i + 1) % idx.size()];
            if (cross(p[a], p[b], p[c]) <= 0) continue;
            bool clear = true;
            for (int k : idx)
                if (k != a && k != b && k != c && cross(p[a], p[b], p[k]) >= 0 && cross(p[b], p[c], p[k]) >= 0 && cross(p[c], p[a], p[k]) >= 0) clear = false;
            if (!clear) continue;
            out.insert(out.end(), {a, b, c});
            idx.erase(idx.begin() + i);
            found = true;
        }
        if (!found) break;  // degenerate outline
    }
    if (idx.size() == 3) out.insert(out.end(), idx.begin(), idx.end());
    return out;
}

// Moves every edge inward by d (mitered corners).
Poly inset(const Poly& p, float d) {
    Poly o;
    size_t n = p.size();
    for (size_t i = 0; i < n; i++) {
        Vector2 a = Vector2Normalize(Vector2Subtract(p[i], p[(i + n - 1) % n]));
        Vector2 b = Vector2Normalize(Vector2Subtract(p[(i + 1) % n], p[i]));
        Vector2 na{-a.y, a.x}, nb{-b.y, b.x}, m = Vector2Add(na, nb);
        float k = d / std::max(0.25f, 1 + Vector2DotProduct(na, nb));
        o.push_back(Vector2Add(p[i], Vector2Scale(m, k)));
    }
    return o;
}

struct Builder {
    std::vector<float> v, n, t;
    void tri(Vector3 a, Vector3 b, Vector3 c, Vector3 nn, Vector2 ua, Vector2 ub, Vector2 uc) {
        if (Vector3DotProduct(Vector3CrossProduct(Vector3Subtract(b, a), Vector3Subtract(c, a)), nn) < 0) {
            std::swap(b, c);
            std::swap(ub, uc);
        }
        const Vector3 ps[3] = {a, b, c};
        const Vector2 us[3] = {ua, ub, uc};
        for (int i = 0; i < 3; i++) {
            v.insert(v.end(), {ps[i].x, ps[i].y, ps[i].z});
            n.insert(n.end(), {nn.x, nn.y, nn.z});
            t.insert(t.end(), {us[i].x, us[i].y});
        }
    }
    Mesh build() {
        Mesh m{};
        m.vertexCount = (int)v.size() / 3;
        m.triangleCount = m.vertexCount / 3;
        auto copy = [](const std::vector<float>& s) {
            float* d = (float*)MemAlloc((unsigned)(s.size() * sizeof(float)));
            std::memcpy(d, s.data(), s.size() * sizeof(float));
            return d;
        };
        m.vertices = copy(v);
        m.normals = copy(n);
        m.texcoords = copy(t);
        UploadMesh(&m, false);
        return m;
    }
};

// A thick shape with beveled edges, centered on its own middle.
// A bevelled slab. `contours` are its edges: the outline counter-clockwise, then any holes
// clockwise. The flat faces are filled from `fills`: counter-clockwise pieces without holes that
// may overlap (a letter with a hole, like P, is filled as two overlapping pieces).
Mesh bevel(std::vector<Poly> contours, std::vector<Poly> fills, float depth, float edge, Vector2& center) {
    float lo = 1e9f, hi = -1e9f, l = 1e9f, r = -1e9f;
    for (Vector2 q : contours[0]) { lo = std::min(lo, q.y); hi = std::max(hi, q.y); l = std::min(l, q.x); r = std::max(r, q.x); }
    center = {(l + r) / 2, (lo + hi) / 2};
    for (auto* group : {&contours, &fills})
        for (Poly& p : *group)
            for (Vector2& q : p) q = Vector2Subtract(q, center);
    float half = (hi - lo) / 2;
    auto uv = [&](float y) { return Vector2{0.5f, 0.02f + 0.96f * (0.5f - 0.5f * y / half)}; };  // light on top
    Builder b;
    for (float s : {1.0f, -1.0f}) {
        auto at = [&](Vector2 q, float z) { return Vector3{q.x, q.y, z * s}; };
        for (const Poly& f : fills) {
            Poly in = inset(f, edge);
            std::vector<int> ear = earClip(in);
            for (size_t i = 0; i + 2 < ear.size(); i += 3) {
                Vector2 x = in[ear[i]], y = in[ear[i + 1]], z = in[ear[i + 2]];
                b.tri(at(x, depth), at(y, depth), at(z, depth), {0, 0, s}, uv(x.y), uv(y.y), uv(z.y));
            }
        }
        for (const Poly& p : contours) {
            Poly in = inset(p, edge);
            for (size_t i = 0; i < p.size(); i++) {
                size_t j = (i + 1) % p.size();
                Vector2 e = Vector2Normalize(Vector2Subtract(p[j], p[i])), out{e.y, -e.x};
                Vector3 nn = Vector3Normalize({out.x, out.y, s * 0.8f});
                float z = depth - edge;
                b.tri(at(p[i], z), at(p[j], z), at(in[j], depth), nn, uv(p[i].y), uv(p[j].y), uv(in[j].y));
                b.tri(at(p[i], z), at(in[j], depth), at(in[i], depth), nn, uv(p[i].y), uv(in[j].y), uv(in[i].y));
                if (s > 0) {
                    Vector3 side{out.x, out.y, 0};
                    b.tri(at(p[i], -z), at(p[j], -z), at(p[j], z), side, uv(p[i].y), uv(p[j].y), uv(p[j].y));
                    b.tri(at(p[i], -z), at(p[j], z), at(p[i], z), side, uv(p[i].y), uv(p[j].y), uv(p[i].y));
                }
            }
        }
    }
    return b.build();
}

Texture2D fromImage(Image img) {
    Texture2D t = LoadTextureFromImage(img);
    UnloadImage(img);
    SetTextureFilter(t, TEXTURE_FILTER_POINT);
    return t;
}

// The startup chime: melody and shimmer, with a layer of sharp crackle running through it and a
// low rumble underneath instead of wind - a sub-bass drone, cold metallic clanks as each slab
// lands, an open unresolved chord blooming into a long diffuse reverb, and a detuned high shimmer.
audio::Buffer chime() {
    static audio::Buffer cached;
    if (cached) return cached;
    const int sr = audio::SAMPLE_RATE, n = (int)(LENGTH * sr);
    std::vector<float> dry(n, 0.0f), crackleDry(n, 0.0f);
    auto hz = [](float midi) { return 440.0f * std::pow(2.0f, (midi - 69) / 12); };

    std::vector<float> noise(n);  // one shared grain of white noise, shaped differently by each layer
    for (float& s : noise) s = (float)rand() / RAND_MAX * 2 - 1;

    // a struck, slightly inharmonic tone with a short noisy transient - metal, not a clean bell
    auto clank = [&](float at, float midi, float vol, float decay) {
        float f = hz(midi), lp = 0;
        int ni = (int)(at * sr);
        for (int i = ni; i < n && i < ni + (int)(0.04f * sr); i++) {
            float t = (float)i / sr - at;
            lp += (noise[i] - lp) * 0.7f;
            dry[i] += lp * std::exp(-t * 70) * vol * 0.5f;
        }
        for (int i = ni; i < n; i++) {
            float t = (float)i / sr - at;
            float e = std::min(1.0f, t * 300) * std::exp(-t / decay);
            float s = std::sin(2 * PI * f * t) + 0.5f * std::sin(2 * PI * f * 2.76f * t) +
                      0.28f * std::sin(2 * PI * f * 4.2f * t);
            dry[i] += s * e * vol * 0.5f;
        }
    };
    // a slow, breathing pad/chord that swells and never quite settles - the melody's harmony
    auto pad = [&](float at, float end, float midi, float vol, float rise) {
        float f = hz(midi), ph = 0, lp = 0;
        for (int i = (int)(at * sr); i < (int)(end * sr) && i < n; i++) {
            float t = (float)i / sr;
            ph += f / sr;
            float saw = 2 * (ph - std::floor(ph)) - 1;
            float breathe = 0.75f + 0.25f * std::sin(2 * PI * 0.08f * t);
            float e = ease((t - at) / rise) * ease((end - t) / 1.6f) * breathe;
            lp += (saw - lp) * 0.05f;  // dull and spacious, not a bright buzz
            dry[i] += lp * e * vol;
        }
    };
    // thin, detuned high partials that fade in slowly - the ethereal shimmer on top of the chord
    auto shimmer = [&](float at, float end, float midi, float vol) {
        for (int k = -2; k <= 2; k++) {
            if (k == 0) continue;
            float f = hz(midi) * std::pow(2.0f, k * 0.015f), ph = k * 0.37f;
            for (int i = (int)(at * sr); i < (int)(end * sr) && i < n; i++) {
                float t = (float)i / sr;
                ph += f / sr;
                float e = ease((t - at) / 2.0f) * ease((end - t) / 1.2f);
                dry[i] += std::sin(2 * PI * ph) * e * vol;
            }
        }
    };
    // a soft, felt low pulse
    auto pulse = [&](float at, float vol) {
        for (int i = (int)(at * sr); i < n && i < (int)((at + 1.0f) * sr); i++) {
            float t = (float)i / sr - at;
            dry[i] += std::sin(2 * PI * 36 * t) * std::exp(-t * 3.2f) * vol;
        }
    };
    // a heavily damped low rumble, breathing slowly - weight without the hiss of real wind
    auto rumble = [&](float at, float end, float vol) {
        float lp = 0;
        for (int i = (int)(at * sr); i < (int)(end * sr) && i < n; i++) {
            float t = (float)i / sr;
            lp += (noise[i] - lp) * 0.012f;
            float breathe = 0.7f + 0.3f * std::sin(2 * PI * 0.1f * t);
            float e = ease((t - at) / 2.5f) * ease((end - t) / 1.6f) * breathe;
            dry[i] += lp * e * vol;
        }
    };
    // scattered sharp ticks and pops - kept crisp (not just smeared into the reverb below)
    auto crackle = [&](float at, float spread, float end, float vol) {
        int i0 = std::max(0, (int)((at - spread) * sr)), i1 = std::min(n, (int)(end * sr));
        for (int i = i0; i < i1; i++) {
            float dist = std::fabs((float)i / sr - at);
            float local = std::max(0.08f, 1.0f - dist / spread);
            if (((float)rand() / RAND_MAX) < local * local * 11.0f / sr) {
                float amp = ((float)rand() / RAND_MAX) * vol * (0.5f + local);
                int len = 2 + rand() % 12;  // short and sharp, a tick not a tone
                for (int k = 0; k < len && i + k < i1; k++) {
                    float burst = noise[i + k] * amp * (1.0f - (float)k / len);
                    dry[i + k] += burst;
                    crackleDry[i + k] += burst;
                }
            }
        }
    };

    rumble(0.0f, LENGTH - 0.1f, 1.0f);
    const float notes[3] = {57, 50, 64};  // A3, D3, E4 - open, unresolved, out of order
    for (int i = 0; i < 3; i++) clank(NOTES[i], notes[i], 0.16f, 1.1f);
    crackle(STOP, 1.0f, LENGTH - 0.05f, 0.55f);  // crackle through the spin-down
    pad(0.05f, NAME + 1.0f, 26, 0.12f, 2.6f);    // sub-bass under everything
    pulse(NAME, 0.3f);
    const float chord[5] = {26, 38, 45, 57, 62};  // D, A and octaves/ninth - no third, left open
    for (float c : chord) pad(NAME, LENGTH - 0.05f, c, 0.05f, 0.9f);
    shimmer(NAME + 0.2f, LENGTH - 0.05f, 86, 0.05f);
    crackle(NAME + 0.6f, 2.2f, LENGTH - 0.05f, 0.95f);  // crackle through the chord/shimmer tail

    std::vector<float> wet = dry;
    for (float d : {0.09f, 0.17f, 0.29f, 0.43f, 0.61f}) {  // a long, diffuse hall
        int k = (int)(d * sr);
        std::vector<float> echo(n, 0.0f);
        float lp = 0;
        for (int i = k; i < n; i++) {
            float in = dry[i - k] * 0.42f + echo[i - k] * 0.52f;
            lp += (in - lp) * 0.35f;  // soften each repeat so the tail washes out, not pings
            echo[i] = lp;
            wet[i] += echo[i] * 0.35f;
        }
    }
    for (int i = 0; i < n; i++) wet[i] += crackleDry[i] * 0.6f;  // keep some crackle crisp and present

    float peak = 0.001f;
    for (int i = 0; i < n; i++) {
        wet[i] *= ease((LENGTH - 0.05f - (float)i / sr) / 0.8f);
        peak = std::max(peak, std::fabs(wet[i]));
    }
    for (float& s : wet) s *= 0.7f / peak;
    cached = std::make_shared<const std::vector<float>>(std::move(wet));
    return cached;
}
}  // namespace

void exportBootChime(const std::string& wavPath) {
    audio::Buffer buf = chime();
    std::vector<short> pcm(buf->size());
    for (size_t i = 0; i < buf->size(); i++) pcm[i] = (short)(std::clamp((*buf)[i], -1.0f, 1.0f) * 32767);
    Wave w{(unsigned)pcm.size(), audio::SAMPLE_RATE, 16, 1, pcm.data()};
    ExportWave(w, wavPath.c_str());
}

void BootScreen::makeAssets() {
    if (made) return;
    made = true;
    // block letters, 2 tall, 1.6 wide, on a 2-wide pitch
    const Poly pOutline = {{0, 0}, {0.44f, 0}, {0.44f, 0.66f}, {1.27f, 0.66f}, {1.62f, 1.01f}, {1.62f, 1.65f}, {1.27f, 2}, {0, 2}};
    const Poly pHole = {{0.44f, 1.58f}, {1.07f, 1.58f}, {1.18f, 1.47f}, {1.18f, 1.19f}, {1.07f, 1.08f}, {0.44f, 1.08f}};  // clockwise
    const Poly pFills[2] = {
        {{0, 0}, {0.44f, 0}, {0.44f, 2}, {0, 2}},  // stem
        {{0.2f, 0.66f}, {1.27f, 0.66f}, {1.62f, 1.01f}, {1.62f, 1.65f}, {1.27f, 2}, {0.2f, 2},  // bowl, overlapping the stem
         {0.2f, 1.58f}, {1.07f, 1.58f}, {1.18f, 1.47f}, {1.18f, 1.19f}, {1.07f, 1.08f}, {0.2f, 1.08f}},
    };
    const Poly outlines[3] = {
        pOutline,
        {{0, 2}, {0.59f, 0.95f}, {0.59f, 0}, {1.03f, 0}, {1.03f, 0.95f}, {1.62f, 2}, {1.12f, 2}, {0.81f, 1.42f}, {0.5f, 2}},
        {{0, 0}, {0.5f, 0}, {0.81f, 0.6f}, {1.12f, 0}, {1.62f, 0}, {1.07f, 1}, {1.62f, 2}, {1.12f, 2}, {0.81f, 1.4f}, {0.5f, 2}, {0, 2}, {0.55f, 1}},
    };
    for (int i = 0; i < 3; i++) {
        auto place = [&](Poly p) {
            for (Vector2& q : p) q = {q.x + i * 2 - 2.81f, q.y - 1};
            return p;
        };
        std::vector<Poly> contours{place(outlines[i])}, fills{place(outlines[i])};
        if (i == 0) {
            contours.push_back(place(pHole));
            fills = {place(pFills[0]), place(pFills[1])};
        }
        letters[i].mesh = bevel(contours, fills, 0.26f, 0.07f, letters[i].center);
    }

    disc.vertexCount = DISC_VERTS;
    disc.triangleCount = DISC_VERTS / 3;
    disc.vertices = (float*)MemAlloc(DISC_VERTS * 3 * sizeof(float));
    disc.normals = (float*)MemAlloc(DISC_VERTS * 3 * sizeof(float));
    disc.texcoords = (float*)MemAlloc(DISC_VERTS * 2 * sizeof(float));
    disc.colors = (unsigned char*)MemAlloc(DISC_VERTS * 4);
    UploadMesh(&disc, true);
    {
        Builder b;
        b.tri({-1, -1, 0}, {1, -1, 0}, {1, 1, 0}, {0, 0, 1}, {0, 1}, {1, 1}, {1, 0});
        b.tri({-1, -1, 0}, {1, 1, 0}, {-1, 1, 0}, {0, 0, 1}, {0, 1}, {1, 0}, {0, 0});
        quad = b.build();
    }

    Image sh = GenImageColor(4, 64, WHITE);
    for (int y = 0; y < 64; y++) {
        unsigned char c = (unsigned char)(255 - 60 * y / 63);
        ImageDrawRectangle(&sh, 0, y, 4, 1, Color{c, c, c, 255});
    }
    shade = fromImage(sh);
    Image hl = GenImageColor(128, 128, BLACK);
    for (int y = 0; y < 128; y++)
        for (int x = 0; x < 128; x++) {
            float d = std::sqrt((x - 63.5f) * (x - 63.5f) + (y - 63.5f) * (y - 63.5f)) / 64, k = std::max(0.0f, 1 - d);
            unsigned char c = (unsigned char)(255 * k * k);
            ImageDrawPixel(&hl, x, y, Color{c, c, c, 255});
        }
    halo = fromImage(hl);
}

void BootScreen::start(Renderer* r) {
    R = r;
    makeAssets();
    time = 0;
    voice = audio::play(chime(), false);
}

void BootScreen::unload() {
    if (!made) return;
    made = false;
    for (Piece& p : letters) UnloadMesh(p.mesh);
    for (Mesh* m : {&disc, &quad}) UnloadMesh(*m);
    for (Texture2D* t : {&shade, &halo}) UnloadTexture(*t);
}

BootScreen::Result BootScreen::frame() {
    while (GetCharPressed()) {}
    float dt = std::min(GetFrameTime(), 0.05f);
    time += dt;
    drawScene();
    R->flush();

    Result res = time >= LENGTH ? DONE : RUNNING;
    if (time > 0.15f && res == RUNNING) {  // not the key press that started it
        if (IsKeyPressed(KEY_ESCAPE)) res = CANCEL;
        else {
            bool skip = IsMouseButtonPressed(MOUSE_BUTTON_LEFT) || IsKeyPressed(KEY_SPACE) || IsKeyPressed(KEY_ENTER) ||
                        IsKeyPressed(KEY_Z) || IsKeyPressed(KEY_X);
            if (IsGamepadAvailable(0))
                skip = skip || IsGamepadButtonPressed(0, GAMEPAD_BUTTON_RIGHT_FACE_DOWN) || IsGamepadButtonPressed(0, GAMEPAD_BUTTON_MIDDLE_RIGHT);
            if (skip) res = DONE;
        }
    }
    if (res != RUNNING) audio::stop(voice);
    return res;
}

void BootScreen::buildDisc(float spin, float slit, float lid) {
    const float R0 = EMBLEM_R, depth = 0.16f, edge = 0.1f;
    int n = 0;
    auto vert = [&](Vector3 p, Vector3 nn, Color c) {
        p.y = Clamp(p.y, -lid * R0, lid * R0);  // eyelids
        const float ps[3] = {p.x, p.y, p.z}, ns[3] = {nn.x, nn.y, nn.z};
        const unsigned char cs[4] = {c.r, c.g, c.b, 255};
        std::memcpy(disc.vertices + n * 3, ps, sizeof ps);
        std::memcpy(disc.normals + n * 3, ns, sizeof ns);
        std::memcpy(disc.colors + n * 4, cs, sizeof cs);
        n++;
    };
    auto face = [&](Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector3 nn, Color col) {
        if (n + 6 > DISC_VERTS) return;
        if (Vector3DotProduct(Vector3CrossProduct(Vector3Subtract(b, a), Vector3Subtract(c, a)), nn) < 0) std::swap(b, d);
        for (Vector3 p : {a, b, c, a, c, d}) vert(p, nn, col);
    };
    std::vector<float> ang = discAngles(spin);
    for (size_t i = 0; i + 1 < ang.size(); i++) {
        float a = ang[i], b = ang[i + 1], mid = (a + b) / 2;
        auto at = [&](float deg, float r, float z) { Vector2 q = polar(deg, r * R0); return Vector3{q.x, q.y, z}; };
        float oa = rimAt(a, spin), ob = rimAt(b, spin), ia = pupilAt(a, slit), ib = pupilAt(b, slit);
        Color c = facetColor(facetMiddle(mid, spin)), rim = ColorLerp(c, ui::hex(0x2a3050), 0.45f);
        Vector2 out = polar(mid, 1);
        Vector3 side{out.x, out.y, 0}, slope = Vector3Normalize({out.x, out.y, 0.9f}), in = Vector3Scale(side, -1);
        float e = edge / R0;
        face(at(a, ia + 0.035f, depth), at(b, ib + 0.035f, depth), at(b, ob - e, depth), at(a, oa - e, depth), {0, 0, 1}, c);
        face(at(a, oa - e, depth), at(b, ob - e, depth), at(b, ob, depth - edge), at(a, oa, depth - edge), slope, rim);
        face(at(a, oa, depth - edge), at(b, ob, depth - edge), at(b, ob, -depth), at(a, oa, -depth), side, rim);
        face(at(a, ia, depth - 0.06f), at(b, ib, depth - 0.06f), at(b, ib + 0.035f, depth), at(a, ia + 0.035f, depth), Vector3Normalize({-out.x, -out.y, 0.9f}), rim);
        face(at(a, ia, -depth), at(b, ib, -depth), at(b, ib, depth - 0.06f), at(a, ia, depth - 0.06f), in, rim);
    }
    disc.triangleCount = n / 3;
    UpdateMeshBuffer(disc, 0, disc.vertices, n * 3 * sizeof(float), 0);
    UpdateMeshBuffer(disc, 2, disc.normals, n * 3 * sizeof(float), 0);
    UpdateMeshBuffer(disc, 3, disc.colors, n * 4, 0);
}

void BootScreen::drawScene() {
    const float t = time;
    R->clearColor = R->fogColor = ui::hex(0x04050c);
    R->fogNear = 900;
    R->fogFar = 1000;
    R->ambient = 0.5f;
    R->lightDir = Vector3Normalize({0.3f, -0.6f, -1.15f});
    R->camera.position = {0, 0, 10.6f - 0.6f * easeOut(t / LENGTH)};
    R->camera.target = {0, 0, 0};
    R->camera.up = {0, 1, 0};
    R->camera.fovy = 40;
    R->camera.projection = CAMERA_PERSPECTIVE;

    float after = t - NAME;

    // a soft glow behind everything, stronger once the logo is whole
    float g = 0.3f * ease(t / 1.2f) + 0.35f * ease((t - STOP) / 0.8f);
    Color hc{(unsigned char)(60 * std::min(g, 1.0f)), (unsigned char)(80 * std::min(g, 1.0f)), (unsigned char)(190 * std::min(g, 1.0f)), 255};
    R->meshTex(&quad, MatrixMultiply(MatrixScale(7.5f, 6.5f, 1), MatrixTranslate(0, EMBLEM_Y * 0.6f, -3)), hc, halo, true);

    // the disc: spins down, its hole squares up into a pixel pupil, then it blinks
    float left = 1 - Clamp(t / STOP, 0, 1);
    float spin = 900 * left * left * left;
    float slit = ease((t - (STOP - 0.25f)) / 0.55f);
    float b = (t - BLINK) / 0.13f;  // -1..1 around the blink
    float lid = std::fabs(b) < 1 ? 0.03f + 0.97f * ease(std::fabs(b)) : 1.0f;
    float sway = t > NAME ? std::sin((t - NAME) * 1.5f) * 0.25f * ease((t - NAME) / 0.8f) : 0;
    float size = 0.85f + 0.15f * easeOut(t / STOP);
    buildDisc(spin, slit, lid);
    Matrix m = MatrixMultiply(MatrixScale(size, size, size), MatrixRotateX(-0.7f * ease(left)));
    m = MatrixMultiply(m, MatrixMultiply(MatrixRotateY(sway), MatrixTranslate(0, EMBLEM_Y, 0)));
    R->meshTex(&disc, m, WHITE, shade);
    // darkness behind the hole, so the pupil stays dark
    R->meshTex(&quad, MatrixMultiply(MatrixScale(0.28f * EMBLEM_R, std::min(0.28f, lid) * EMBLEM_R, 1), MatrixMultiply(MatrixTranslate(0, 0, -0.15f), m)), ui::hex(0x06070f), shade);
    // the glint block appears as the pupil forms, and hides behind the lids
    float gh = GLINT.height / 2 * slit, gy = GLINT.y + GLINT.height / 2;
    if (gh > 0 && lid > gy + gh)
        R->meshTex(&quad, MatrixMultiply(MatrixScale(GLINT.width / 2 * slit * EMBLEM_R, gh * EMBLEM_R, 1), MatrixMultiply(MatrixTranslate((GLINT.x + GLINT.width / 2) * EMBLEM_R, gy * EMBLEM_R, -0.1f), m)), ui::hex(0xf5f7ff), shade);

    // the name
    for (int i = 0; i < 3; i++) {
        float at = after - i * 0.14f;
        if (at <= 0) continue;
        float k = overshoot(at / 0.5f), s = 0.68f;
        float ang = (1 - ease(at / 0.5f)) * -PI * 0.5f;
        Matrix m = MatrixMultiply(MatrixTranslate(letters[i].center.x, letters[i].center.y, 0), MatrixRotateX(ang));
        m = MatrixMultiply(m, MatrixScale(s, s, s));
        // a shine runs across once everything is in place
        float shine = std::exp(-std::pow((after - 1.0f - (letters[i].center.x + 2.8f) * 0.1f) * 7, 2.0f));
        Color c = ColorLerp(ui::hex(0xe4eaf8), WHITE, shine);
        R->meshTex(&letters[i].mesh, MatrixMultiply(m, MatrixTranslate(0, -1.83f - (1 - k) * 1.6f, 0)), c, shade);
    }

    const std::string tag = "FANTASY CONSOLE";
    float tk = after - 0.75f;
    if (tk > 0) {
        int w = 10, x = 160 - ((int)tag.size() * w) / 2;  // spaced out
        for (size_t i = 0; i < tag.size(); i++) {
            float a = Clamp((tk - i * 0.025f) / 0.2f, 0, 1);
            R->text(std::string(1, tag[i]), x + (int)i * w + 1, 214, ui::hex(0x9aa8cc, (unsigned char)(255 * a)));
        }
    }
    float black = std::max(1 - t / 0.4f, (t - (LENGTH - 0.45f)) / 0.4f);
    if (black > 0) R->rect(0, 0, 320, 240, Color{0, 0, 0, (unsigned char)(255 * Clamp(black, 0, 1))});
}

void BootScreen::drawEmblem2D(Vector2 center, float radius) {
    std::vector<float> ang = discAngles(0);
    for (size_t i = 0; i + 1 < ang.size(); i++) {
        float a = ang[i], b = ang[i + 1];
        auto at = [&](float deg, float r) { Vector2 q = polar(deg, r * radius); return Vector2{center.x + q.x, center.y - q.y}; };
        auto ringPart = [&](float a0, float b0, float a1, float b1, Color c) {
            DrawTriangle(at(a, a0), at(a, a1), at(b, b1), c);
            DrawTriangle(at(a, a0), at(b, b1), at(b, b0), c);
        };
        Color c = facetColor(facetMiddle((a + b) / 2, 0));
        float oa = rimAt(a, 0), ob = rimAt(b, 0);
        ringPart(pupilAt(a, 1), pupilAt(b, 1), oa, ob, c);
        ringPart(oa * 0.92f, ob * 0.92f, oa, ob, ColorLerp(c, ui::hex(0x2a3050), 0.45f));
    }
    DrawRectangleRec({center.x + GLINT.x * radius, center.y - (GLINT.y + GLINT.height) * radius, GLINT.width * radius, GLINT.height * radius},
                     ui::hex(0xf5f7ff));
}
