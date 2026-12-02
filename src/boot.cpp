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

// The slit pupil, as a fraction of the disc's radius (counter-clockwise).
const Vector2 SLIT[6] = {{0.17f, -0.24f}, {0.17f, 0.24f}, {0, 0.68f}, {-0.17f, 0.24f}, {-0.17f, -0.24f}, {0, -0.68f}};

// How far the pupil reaches in a direction: slit 0 = round hole, 1 = slit.
float pupilAt(float deg, float slit) {
    Vector2 d{std::cos(deg * DEG2RAD), std::sin(deg * DEG2RAD)};
    float r = 0.2f;
    for (int i = 0; i < 6; i++) {
        Vector2 a = SLIT[i], e = Vector2Subtract(SLIT[(i + 1) % 6], a);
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
    for (Vector2 p : SLIT) a.push_back(std::fmod(std::atan2(p.y, p.x) * RAD2DEG + 360, 360));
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
Mesh bevel(Poly p, float depth, float edge, Vector2& center) {
    float lo = 1e9f, hi = -1e9f, l = 1e9f, r = -1e9f;
    for (Vector2 q : p) { lo = std::min(lo, q.y); hi = std::max(hi, q.y); l = std::min(l, q.x); r = std::max(r, q.x); }
    center = {(l + r) / 2, (lo + hi) / 2};
    for (Vector2& q : p) q = Vector2Subtract(q, center);
    float half = (hi - lo) / 2;
    Poly in = inset(p, edge);
    auto uv = [&](float y) { return Vector2{0.5f, 0.02f + 0.96f * (0.5f - 0.5f * y / half)}; };  // light on top
    Builder b;
    std::vector<int> ear = earClip(in);
    for (float s : {1.0f, -1.0f}) {
        auto at = [&](Vector2 q, float z) { return Vector3{q.x, q.y, z * s}; };
        for (size_t i = 0; i + 2 < ear.size(); i += 3) {
            Vector2 x = in[ear[i]], y = in[ear[i + 1]], z = in[ear[i + 2]];
            b.tri(at(x, depth), at(y, depth), at(z, depth), {0, 0, s}, uv(x.y), uv(y.y), uv(z.y));
        }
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
    return b.build();
}

Texture2D fromImage(Image img) {
    Texture2D t = LoadTextureFromImage(img);
    UnloadImage(img);
    SetTextureFilter(t, TEXTURE_FILTER_POINT);
    return t;
}

// The startup chime: a low swell, one note as each slab lands, then a wide bright chord with echoes.
audio::Buffer chime() {
    static audio::Buffer cached;
    if (cached) return cached;
    const int sr = audio::SAMPLE_RATE, n = (int)(LENGTH * sr);
    std::vector<float> dry(n, 0.0f);
    auto hz = [](float midi) { return 440.0f * std::pow(2.0f, (midi - 69) / 12); };
    auto bell = [&](float at, float midi, float vol, float decay) {
        float f = hz(midi);
        for (int i = (int)(at * sr); i < n; i++) {
            float t = (float)i / sr - at, e = std::min(1.0f, t * 250) * std::exp(-t / decay);
            float mod = std::sin(2 * PI * f * 2 * t) * 1.6f * std::exp(-t * 5);
            dry[i] += std::sin(2 * PI * f * t + mod) * e * vol;
        }
    };
    auto pad = [&](float at, float end, float midi, float vol, float rise) {
        for (int k = -1; k <= 1; k++) {
            float f = hz(midi + k * 0.07f), low = 0, ph = 0.3f * k;
            for (int i = (int)(at * sr); i < (int)(end * sr) && i < n; i++) {
                float t = (float)i / sr;
                ph += f / sr;
                float saw = 2 * (ph - std::floor(ph)) - 1;
                float e = ease((t - at) / rise) * ease((end - t) / 1.3f);
                low += (saw - low) * (0.02f + 0.1f * e);
                dry[i] += low * e * vol;
            }
        }
    };
    auto thump = [&](float at, float vol) {
        for (int i = (int)(at * sr); i < n && i < (int)((at + 0.6f) * sr); i++) {
            float t = (float)i / sr - at;
            dry[i] += std::sin(2 * PI * (42 * t + 4.5f * (1 - std::exp(-t * 18)))) * std::exp(-t * 7) * vol;
        }
    };
    pad(0.05f, NAME + 0.5f, 38, 0.08f, 2.2f);
    const float notes[3] = {62, 69, 74};
    for (int i = 0; i < 3; i++) bell(NOTES[i], notes[i], 0.15f, 0.6f);
    thump(NAME, 0.3f);
    const float chord[5] = {38, 50, 57, 64, 66};  // D major, add 9
    for (float c : chord) pad(NAME, LENGTH - 0.05f, c, 0.06f, 0.4f);
    const float run[4] = {74, 78, 81, 86};
    for (int i = 0; i < 4; i++) bell(NAME + 0.1f + i * 0.16f, run[i], 0.1f, 0.8f);

    std::vector<float> wet = dry;
    for (float d : {0.137f, 0.211f, 0.293f}) {  // a little hall
        int k = (int)(d * sr);
        std::vector<float> echo(n, 0.0f);
        for (int i = k; i < n; i++) {
            echo[i] = dry[i - k] * 0.5f + echo[i - k] * 0.45f;
            wet[i] += echo[i] * 0.4f;
        }
    }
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

void BootScreen::makeAssets() {
    if (made) return;
    made = true;
    // stencil letters, 2 tall, 1.6 wide, on a 2-wide pitch
    const Poly outlines[4] = {
        {{0, 0}, {0.44f, 0}, {0.44f, 2}, {0, 2}},
        {{0.56f, 0.66f}, {1.27f, 0.66f}, {1.62f, 1.01f}, {1.62f, 1.65f}, {1.27f, 2}, {0.56f, 2},
         {0.56f, 1.58f}, {1.07f, 1.58f}, {1.18f, 1.47f}, {1.18f, 1.19f}, {1.07f, 1.08f}, {0.56f, 1.08f}},
        {{0, 2}, {0.59f, 0.95f}, {0.59f, 0}, {1.03f, 0}, {1.03f, 0.95f}, {1.62f, 2}, {1.12f, 2}, {0.81f, 1.42f}, {0.5f, 2}},
        {{0, 0}, {0.5f, 0}, {0.81f, 0.6f}, {1.12f, 0}, {1.62f, 0}, {1.07f, 1}, {1.62f, 2}, {1.12f, 2}, {0.81f, 1.4f}, {0.5f, 2}, {0, 2}, {0.55f, 1}},
    };
    const float at[4] = {0, 0, 2, 4};
    for (int i = 0; i < 4; i++) {
        Poly p = outlines[i];
        for (Vector2& q : p) q = {q.x + at[i] - 2.81f, q.y - 1};
        letters[i].mesh = bevel(p, 0.26f, 0.07f, letters[i].center);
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

    // the disc: spins down, its hole narrows into a slit, then it blinks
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
    float pup = 0.27f + 0.45f * slit;
    R->meshTex(&quad, MatrixMultiply(MatrixScale(0.28f * EMBLEM_R, std::min(pup, lid) * EMBLEM_R, 1), MatrixMultiply(MatrixTranslate(0, 0, -0.15f), m)), ui::hex(0x06070f), shade);

    // the name
    for (int i = 0; i < 4; i++) {
        int letter = std::max(0, i - 1);
        float at = after - letter * 0.14f;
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
}
