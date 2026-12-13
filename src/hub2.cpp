#include "hub2.h"
#include "audio.h"
#include "boot.h"
#include "renderer.h"
#include "sound.h"
#include "ui.h"
#include "raymath.h"
#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <functional>

using namespace ui;

namespace {
constexpr float CRT_H = 0.56f;
constexpr float CRT_W = CRT_H * (4.0f / 3.0f);  // exact 4:3 aspect ratio matching 320x240 viewport
constexpr float CRT_X = 2.64f;
constexpr float CRT_Y = 1.61f;
constexpr float CRT_Z = -0.35f;
constexpr float CRT_FINAL_FOV = 36.0f;

float smooth01(float x) {
    float t = std::clamp(x, 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

Vector3 vlerp(Vector3 a, Vector3 b, float t) {
    return {a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t, a.z + (b.z - a.z) * t};
}

Color fadeCol(Color c, float a, Color bg) {
    a = std::clamp(a, 0.0f, 1.0f);
    return Color{
        (unsigned char)(bg.r + (c.r - bg.r) * a),
        (unsigned char)(bg.g + (c.g - bg.g) * a),
        (unsigned char)(bg.b + (c.b - bg.b) * a),
        c.a
    };
}

bool hitRect(Vector2 m, float x, float y, float w, float h) {
    return m.x >= x && m.x < x + w && m.y >= y && m.y < y + h;
}

std::string toLowerStr(const std::string& s) {
    std::string out = s;
    for (char& c : out) c = (char)std::tolower((unsigned char)c);
    return out;
}

struct MeshBuilder {
    std::vector<float> v, n, t;
    void vert(Vector3 p, Vector3 nn, float u, float w) {
        v.insert(v.end(), {p.x, p.y, p.z});
        n.insert(n.end(), {nn.x, nn.y, nn.z});
        t.insert(t.end(), {u, w});
    }
    void tri(Vector3 a, Vector3 b, Vector3 c, Vector3 nn, const std::function<Vector2(Vector3)>& uv) {
        Vector3 cr = Vector3CrossProduct(Vector3Subtract(b, a), Vector3Subtract(c, a));
        if (Vector3DotProduct(cr, nn) < 0) std::swap(b, c);
        for (Vector3 p : {a, b, c}) { Vector2 w = uv(p); vert(p, nn, w.x, w.y); }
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

Texture2D paintTex(int w, int h, const std::function<void()>& drawFn, bool linear = false) {
    RenderTexture2D rt = LoadRenderTexture(w, h);
    BeginTextureMode(rt);
    ClearBackground(BLACK);
    drawFn();
    EndTextureMode();
    Image img = LoadImageFromTexture(rt.texture);
    ImageFlipVertical(&img);
    Texture2D tex = LoadTextureFromImage(img);
    UnloadImage(img);
    UnloadRenderTexture(rt);
    SetTextureFilter(tex, linear ? TEXTURE_FILTER_BILINEAR : TEXTURE_FILTER_POINT);
    SetTextureWrap(tex, TEXTURE_WRAP_REPEAT);
    return tex;
}

std::vector<std::string> wrapLines(const std::string& s, size_t maxChars, int maxLines) {
    std::vector<std::string> out;
    size_t pos = 0;
    while (pos < s.size() && (int)out.size() < maxLines) {
        while (pos < s.size() && s[pos] == ' ') pos++;
        if (pos >= s.size()) break;
        size_t len = std::min(maxChars, s.size() - pos);
        if (pos + len < s.size()) {
            size_t sp = s.rfind(' ', pos + len);
            if (sp != std::string::npos && sp > pos) len = sp - pos;
        }
        out.push_back(s.substr(pos, len));
        pos += len;
    }
    return out;
}

std::string trimTitle(const std::string& s, size_t maxLen) {
    if (s.size() <= maxLen) return s;
    return s.substr(0, maxLen - 1) + ".";
}

std::string defaultTagline(const DiscMeta& m) {
    if (!m.tagline.empty()) return m.tagline;
    return m.highscore ? "High-score arcade microgame. Beat the clock!" : "Full-scale PYX 3D disc adventure.";
}
}  // namespace

void Hub2::makeAssets() {
    if (made) return;
    boxMesh = GenMeshCube(1.0f, 1.0f, 1.0f);
    quadMesh = GenMeshPlane(1.0f, 1.0f, 1, 1);
    cylMesh = GenMeshCylinder(0.5f, 1.0f, 24);

    // Subtle CRT glass mesh whose 4 outer edges sit at exact z = 0 (zero edge overhang on zoom!)
    {
        MeshBuilder b;
        const int gx = 6, gy = 6;
        for (int y = 0; y < gy; y++) {
            for (int x = 0; x < gx; x++) {
                float x0 = -0.5f + (float)x / gx, x1 = -0.5f + (float)(x + 1) / gx;
                float y0 = -0.5f + (float)y / gy, y1 = -0.5f + (float)(y + 1) / gy;
                auto bulge = [](float px, float py) {
                    float ex = std::max(0.0f, 1.0f - 4.0f * px * px);
                    float ey = std::max(0.0f, 1.0f - 4.0f * py * py);
                    return 0.018f * ex * ey;
                };
                Vector3 p00{x0, y0, bulge(x0, y0)}, p10{x1, y0, bulge(x1, y0)};
                Vector3 p11{x1, y1, bulge(x1, y1)}, p01{x0, y1, bulge(x0, y1)};
                auto uv = [](Vector3 p) { return Vector2{p.x + 0.5f, p.y + 0.5f}; };
                b.tri(p00, p10, p11, {0, 0, 1}, uv);
                b.tri(p00, p11, p01, {0, 0, 1}, uv);
            }
        }
        crtQuadMesh = b.build();
    }

    // Flat optical CD disc mesh with center hole (radius 0.24)
    {
        MeshBuilder b;
        const int seg = 32;
        const float rr[5] = {0.036f, 0.09f, 0.145f, 0.195f, 0.24f};
        auto uv = [](Vector3 p) { return Vector2{0.5f + p.x / 0.48f, 0.5f + p.z / 0.48f}; };
        for (int i = 0; i < seg; i++) {
            for (int k = 0; k < 4; k++) {
                float a0 = i * 2.0f * PI / seg, a1 = (i + 1) * 2.0f * PI / seg;
                auto p = [&](float a, float r) { return Vector3{std::cos(a) * r, 0.0f, std::sin(a) * r}; };
                b.tri(p(a0, rr[k]), p(a1, rr[k]), p(a1, rr[k + 1]), {0, 1, 0}, uv);
                b.tri(p(a0, rr[k]), p(a1, rr[k + 1]), p(a0, rr[k + 1]), {0, 1, 0}, uv);
            }
        }
        discMesh = b.build();
    }

    // Optical CD underside & rainbow holographic sheen
    {
        constexpr int ART = 128;
        Image sheen = GenImageColor(ART, ART, BLACK), data = GenImageColor(ART, ART, BLACK);
        for (int y = 0; y < ART; y++) {
            for (int x = 0; x < ART; x++) {
                float dx = x - 63.5f, dy = y - 63.5f, r = std::sqrt(dx * dx + dy * dy) / 64.0f, a = std::atan2(dy, dx);
                float band = std::max(0.0f, std::cos(a * 2.0f)), k = std::pow(band, 6.0f);
                Color rb = ColorFromHSV(std::fmod((r * 300.0f + a * RAD2DEG * 1.5f) + 720.0f, 360.0f), 0.75f, 1.0f);
                if (r < 1.0f && r > 0.2f) {
                    ImageDrawPixel(&sheen, x, y, Color{
                        (unsigned char)(rb.r * k * 0.55f),
                        (unsigned char)(rb.g * k * 0.55f),
                        (unsigned char)(rb.b * k * 0.55f), 255});
                }
                float g = 0.45f + 0.25f * band;
                Color base{
                    (unsigned char)(150 * g + rb.r * k * 0.5f),
                    (unsigned char)(155 * g + rb.g * k * 0.5f),
                    (unsigned char)(175 * g + rb.b * k * 0.5f), 255};
                if (r < 0.3f) base = hex(r < 0.22f ? 0xa8b0c0 : 0x5a6070);
                ImageDrawPixel(&data, x, y, base);
            }
        }
        sheenTex = LoadTextureFromImage(sheen);
        dataTex = LoadTextureFromImage(data);
        UnloadImage(sheen);
        UnloadImage(data);
    }

    // Dark walnut desk grain for PSX + CRT station
    woodTex = paintTex(64, 64, [] {
        ClearBackground(hex(0x3a281d));
        for (int i = 0; i < 4; i++) {
            DrawRectangle(0, i * 16, 64, 1, hex(0x271a12));
            for (int k = 0; k < 10; k++) {
                DrawRectangle((k * 23 + i * 17) % 64, i * 16 + 2 + (k * 5) % 12,
                              9 + k % 6, 1, hex(k % 2 ? 0x312117 : 0x473123));
            }
        }
    });

    // Subtle matte charcoal slate floor for CD Changer
    slateTex = paintTex(64, 64, [] {
        ClearBackground(hex(0x161a24));
        for (int y = 0; y < 64; y += 4) {
            for (int x = 0; x < 64; x += 4) {
                if (((x + y) / 4) % 2 == 0) DrawRectangle(x, y, 4, 4, hex(0x1a1f2b));
            }
        }
        DrawRectangle(0, 0, 64, 1, hex(0x212838));
    });

    // Full native 320x240 CRT render texture so the live game looks razor-sharp on the TV
    crtBootRt = LoadRenderTexture(SCREEN_W, SCREEN_H);
    SetTextureFilter(crtBootRt.texture, TEXTURE_FILTER_POINT);

    made = true;
}

void Hub2::unload() {
    for (GameItem& it : items) {
        if (it.discTex.id) UnloadTexture(it.discTex);
    }
    items.clear();
    filtered.clear();
    if (made) {
        UnloadMesh(boxMesh);
        UnloadMesh(quadMesh);
        UnloadMesh(crtQuadMesh);
        UnloadMesh(discMesh);
        UnloadMesh(cylMesh);
        UnloadRenderTexture(crtBootRt);
        UnloadTexture(woodTex);
        UnloadTexture(slateTex);
        UnloadTexture(dataTex);
        UnloadTexture(sheenTex);
        made = false;
    }
}

void Hub2::playSfx(int kind) {
    static audio::Buffer sClick, sFlip, sPop, sBoot, sClunk;
    if (!sClick) {
        SoundDef s; s.wave = W_PULSE; s.vol = 0.20f; s.attack = 0.002f; s.decay = 0.028f; s.sustain = 0.08f; s.release = 0.025f;
        s.steps = 4; s.bpm = 520; s.notes.push_back({0, 74, 1});
        sClick = std::make_shared<const std::vector<float>>(s.render(false));
    }
    if (!sFlip) {
        SoundDef s; s.wave = W_NOISE; s.vol = 0.16f; s.attack = 0.008f; s.decay = 0.09f; s.sustain = 0.08f; s.release = 0.08f;
        s.steps = 6; s.bpm = 340; s.notes.push_back({0, 62, 3});
        sFlip = std::make_shared<const std::vector<float>>(s.render(false));
    }
    if (!sPop) {
        SoundDef s; s.wave = W_TRI; s.vol = 0.25f; s.attack = 0.003f; s.decay = 0.055f; s.sustain = 0.18f; s.release = 0.07f;
        s.steps = 6; s.bpm = 440; s.notes.push_back({0, 62, 2}); s.notes.push_back({2, 74, 2});
        sPop = std::make_shared<const std::vector<float>>(s.render(false));
    }
    if (!sBoot) {
        SoundDef s; s.wave = W_SINE; s.vol = 0.28f; s.attack = 0.05f; s.decay = 0.35f; s.sustain = 0.45f; s.release = 0.6f;
        s.steps = 12; s.bpm = 180; s.notes.push_back({0, 57, 4}); s.notes.push_back({4, 64, 4}); s.notes.push_back({8, 69, 4});
        sBoot = std::make_shared<const std::vector<float>>(s.render(false));
    }
    if (!sClunk) {
        SoundDef s; s.wave = W_TRI; s.vol = 0.30f; s.attack = 0.002f; s.decay = 0.07f; s.sustain = 0.05f; s.release = 0.05f;
        s.steps = 4; s.bpm = 420; s.notes.push_back({0, 45, 2});
        sClunk = std::make_shared<const std::vector<float>>(s.render(false));
    }
    audio::Buffer b = kind == 1 ? sFlip : (kind == 2 ? sPop : (kind == 3 ? sBoot : (kind == 4 ? sClunk : sClick)));
    audio::play(b, false, false, 0.72f);
}

void Hub2::open(Renderer* r, const std::vector<std::string>& discFolders, bool zoomOutFromCrt) {
    R = r;
    if (R) R->resetFrameState();
    makeAssets();
    for (GameItem& it : items) {
        if (it.discTex.id) UnloadTexture(it.discTex);
    }
    items.clear();

    for (const std::string& f : discFolders) {
        GameItem it;
        it.meta = readDiscMeta(f);
        it.discTex = makeDiscLabel(f);
        it.accent = it.meta.highscore ? hex(0xffd040) : hex(0x5ce0ff);
        items.push_back(it);
    }
    std::sort(items.begin(), items.end(), [](const GameItem& a, const GameItem& b) {
        return a.meta.title < b.meta.title;
    });

    searchFocused = false;
    hasLiveGameTex = false;
    needPreviewLoad = false;
    rebuildFilter(true);

    state = zoomOutFromCrt ? ZOOM_OUT : BROWSE;
    stateT = 0.0f;
    time = 0.0f;
}

void Hub2::rebuildFilter(bool keepSelection) {
    std::string prevFolder;
    if (keepSelection && selIdx >= 0 && selIdx < (int)filtered.size()) {
        prevFolder = items[filtered[selIdx]].meta.folder;
    }
    std::string q = toLowerStr(searchQuery);
    filtered.clear();
    for (int i = 0; i < (int)items.size(); i++) {
        if (!q.empty()) {
            std::string t = toLowerStr(items[i].meta.title);
            std::string f = toLowerStr(items[i].meta.folder);
            if (t.find(q) == std::string::npos && f.find(q) == std::string::npos) continue;
        }
        filtered.push_back(i);
    }
    int nextSel = 0;
    if (!prevFolder.empty()) {
        for (int i = 0; i < (int)filtered.size(); i++) {
            if (items[filtered[i]].meta.folder == prevFolder) { nextSel = i; break; }
        }
    }
    selIdx = filtered.empty() ? 0 : std::clamp(nextSel, 0, (int)filtered.size() - 1);
    changerPos = (float)selIdx;
}

void Hub2::selectIndex(int idx) {
    if (filtered.empty()) return;
    int n = (int)filtered.size();
    idx = (idx % n + n) % n;
    if (idx != selIdx) {
        selIdx = idx;
        playSfx(0);
    }
}

void Hub2::startLaunch(int filteredIndex) {
    if (filteredIndex < 0 || filteredIndex >= (int)filtered.size()) return;
    selIdx = filteredIndex;
    launchItemIdx = filtered[filteredIndex];
    pickedFolder = items[launchItemIdx].meta.folder;
    searchFocused = false;
    hasLiveGameTex = false;
    needPreviewLoad = false;
    state = INSERT_FADE;
    stateT = 0.0f;
    playSfx(2);
}

Camera3D Hub2::browseCamera() const {
    Camera3D c{};
    c.up = {0.0f, 1.0f, 0.0f};
    c.projection = CAMERA_PERSPECTIVE;
    c.position = {0.0f, 0.68f, 2.52f};
    c.target   = {0.0f, 0.24f, -0.05f};
    c.fovy     = 44.0f;
    return c;
}

Camera3D Hub2::currentCamera() const {
    Camera3D base = browseCamera();
    if (state == BROWSE || state == INSERT_FADE) return base;

    Camera3D c = base;
    Vector3 psxPos    = {1.48f, 1.72f, 1.05f};
    Vector3 psxTgt    = {2.78f, 1.26f, 0.16f};
    Vector3 psxEndPos = {1.50f, 1.68f, 0.92f};

    // Exact mathematical distance where the 4:3 CRT glass fills 100.0% of the viewport with ZERO overshoot
    float exactDist = (CRT_H * 0.5f) / std::tan(CRT_FINAL_FOV * 0.5f * DEG2RAD);
    Vector3 crtShowPos  = {CRT_X - 1.22f, CRT_Y, CRT_Z};
    Vector3 crtExactPos = {CRT_X - exactDist, CRT_Y, CRT_Z};
    Vector3 crtTgt      = {CRT_X, CRT_Y, CRT_Z};

    if (state == INSERT_TURN) {
        float k = smooth01(stateT / 1.05f);
        c.position = vlerp({1.42f, 1.74f, 1.12f}, psxPos, k);
        c.target   = vlerp({2.76f, 1.28f, 0.22f}, psxTgt, k);
        c.fovy     = 48.0f;
    } else if (state == INSERT_DROP) {
        float k = smooth01(stateT / 1.15f);
        c.position = vlerp(psxPos, psxEndPos, k);
        c.target   = vlerp(psxTgt, {2.76f, 1.28f, 0.12f}, k);
        c.fovy     = 48.0f;
    } else if (state == ZOOM_CRT) {
        if (stateT < 0.80f) {
            float k = smooth01(stateT / 0.80f);
            c.position = vlerp(psxEndPos, crtShowPos, k);
            c.target   = vlerp({2.76f, 1.28f, 0.12f}, crtTgt, k);
            c.fovy     = 48.0f + (40.0f - 48.0f) * k;
        } else {
            float k = smooth01((stateT - 0.80f) / 1.30f);
            c.position = vlerp(crtShowPos, crtExactPos, k);
            c.target   = crtTgt;
            c.fovy     = 40.0f + (CRT_FINAL_FOV - 40.0f) * k;
        }
    } else if (state == ZOOM_OUT) {
        float k = smooth01(stateT / 0.90f);
        c.position = vlerp(crtExactPos, crtShowPos, k);
        c.target   = crtTgt;
        c.fovy     = CRT_FINAL_FOV + (40.0f - CRT_FINAL_FOV) * k;
    }
    return c;
}

void Hub2::debugState(const std::string& s) {
    if (s == "browse" || s == "changer") { state = BROWSE; stateT = 0.0f; }
    else if (s == "fade" && !filtered.empty()) {
        launchItemIdx = filtered[0];
        state = INSERT_FADE;
        stateT = 0.35f;
    } else if (s == "insert" && !filtered.empty()) {
        launchItemIdx = filtered[0];
        state = INSERT_DROP;
        stateT = 0.35f;
    } else if (s == "boot" && !filtered.empty()) {
        launchItemIdx = filtered[0];
        pickedFolder = items[launchItemIdx].meta.folder;
        needPreviewLoad = true;
        state = ZOOM_CRT;
        stateT = 1.05f;
    } else if (s == "crt_end" && !filtered.empty()) {
        launchItemIdx = filtered[0];
        pickedFolder = items[launchItemIdx].meta.folder;
        needPreviewLoad = true;
        state = ZOOM_CRT;
        stateT = 2.09f;
    }
}

void Hub2::renderCrtBootTex(float bt) {
    BeginTextureMode(crtBootRt);
    ClearBackground(hex(0x050810));

    if (bt <= 0.001f) {
        DrawRectangle(6, 6, SCREEN_W - 12, SCREEN_H - 12, hex(0x0b1220));
        EndTextureMode();
        return;
    }

    // Crisp CRT horizontal-line power-on bloom (0.0 -> 0.22s)
    if (bt < 0.22f) {
        float u = bt / 0.22f;
        int hh = std::max(2, (int)(u * u * SCREEN_H));
        int ww = (int)(std::min(1.0f, u * 2.4f) * SCREEN_W);
        DrawRectangle((SCREEN_W - ww) / 2, (SCREEN_H - hh) / 2, ww, hh, hex(0xdaf4ff));
        EndTextureMode();
        return;
    }

    if (hasLiveGameTex && liveGameTex.id != 0) {
        // Draw the ACTUAL LIVE GAME playing inside the CRT TV!
        // liveGameTex is a RenderTexture2D texture (OpenGL Y-flipped), so negative height flips it upright.
        DrawTexturePro(liveGameTex,
                       {0, 0, (float)liveGameTex.width, -(float)liveGameTex.height},
                       {0, 0, (float)SCREEN_W, (float)SCREEN_H},
                       {0, 0}, 0.0f, WHITE);
        // Brief white CRT power-on flash fading smoothly into the live game
        float flash = std::max(0.0f, 1.0f - (bt - 0.22f) / 0.20f);
        if (flash > 0.0f) {
            DrawRectangle(0, 0, SCREEN_W, SCREEN_H, Color{220, 244, 255, (unsigned char)(flash * 210)});
        }
        EndTextureMode();
        return;
    }

    // Fallback boot emblem if no live game texture is attached (e.g., --hub2 boot)
    float t = bt - 0.22f;
    DrawRectangleGradientV(0, 0, SCREEN_W, SCREEN_H, hex(0x0a1428), hex(0x040812));
    for (int y = 0; y < SCREEN_H; y += 3) DrawRectangle(0, y, SCREEN_W, 1, Color{24, 52, 92, 45});

    float pulse = 1.0f + 0.06f * std::sin(t * 6.0f);
    BootScreen::drawEmblem2D({SCREEN_W * 0.5f, 92.0f}, 44.0f * pulse);
    const Font& f = font();
    const char* p = "P Y X";
    Vector2 sz = MeasureTextEx(f, p, 26.0f, 2.0f);
    DrawTextEx(f, p, {SCREEN_W * 0.5f - sz.x * 0.5f, 152.0f}, 26.0f, 2.0f, hex(0xffe058));
    if (launchItemIdx >= 0 && launchItemIdx < (int)items.size()) {
        std::string nm = trimTitle(items[launchItemIdx].meta.title, 22);
        Vector2 ns = MeasureTextEx(f, nm.c_str(), 13.0f, 0.0f);
        DrawTextEx(f, nm.c_str(), {SCREEN_W * 0.5f - ns.x * 0.5f, 192.0f}, 13.0f, 0.0f, hex(0x62f29c));
    }
    EndTextureMode();
}

void Hub2::drawDisc3D(Texture2D labelTex, Matrix m, float shine, float alpha) {
    Color bg = hex(0x090c14);
    Color tint = fadeCol(WHITE, alpha, bg);
    R->meshTex(&discMesh, m, tint, labelTex);
    R->meshTex(&discMesh, MatrixMultiply(MatrixMultiply(MatrixRotateZ(PI), MatrixTranslate(0.0f, -0.005f, 0.0f)), m),
               tint, dataTex);
    if (shine > 0.0f && alpha > 0.05f) {
        unsigned char s = (unsigned char)(255 * std::min(shine, 1.0f) * alpha);
        R->meshTex(&discMesh,
                   MatrixMultiply(MatrixMultiply(MatrixRotateY(std::sin(time * 1.6f) * 0.6f),
                                                 MatrixTranslate(0.0f, 0.006f, 0.0f)), m),
                   Color{s, s, s, 255}, sheenTex, true);
    }
}

void Hub2::drawChanger3D(float bgAlpha, bool onlyChosen) {
    Color bg = hex(0x090c14);
    auto drawBox = [&](Vector3 pos, Vector3 sz, Color c) {
        R->mesh(&boxMesh, MatrixMultiply(MatrixScale(sz.x, sz.y, sz.z), MatrixTranslate(pos.x, pos.y, pos.z)),
                fadeCol(c, bgAlpha, bg), 0);
    };

    if (!onlyChosen && bgAlpha > 0.02f) {
        R->primCustom(Prim::Plane, {0.0f, -0.34f, 0.0f}, {12.0f, 1.0f, 12.0f}, {0, 0, 0}, fadeCol(WHITE, bgAlpha, bg), slateTex);
        drawBox({0.0f, -0.22f, 0.18f}, {3.80f, 0.24f, 1.45f}, hex(0x181e2a));
        drawBox({0.0f, -0.09f, 0.22f}, {3.62f, 0.03f, 0.96f}, hex(0x0d1118));
        drawBox({0.0f, -0.06f, 0.78f}, {3.68f, 0.03f, 0.04f}, hex(0x8894a8));
        Color accent = (!filtered.empty()) ? items[filtered[selIdx]].accent : hex(0xffd040);
        drawBox({0.0f, -0.08f, 0.56f}, {0.62f, 0.025f, 0.08f}, accent);
    }

    if (filtered.empty()) return;
    int n = (int)filtered.size();
    int center = (int)std::round(changerPos);

    for (int dist = 4; dist >= 0; dist--) {
        for (int side = -1; side <= 1; side += 2) {
            if (dist == 0 && side == 1) continue;
            if (n <= 1 && dist > 0) continue;
            int rawIdx = center + side * dist;
            int fi = (rawIdx % n + n) % n;
            bool isChosen = (dist == 0);
            if (onlyChosen && !isChosen) continue;
            float discAlpha = isChosen ? 1.0f : bgAlpha;
            if (discAlpha <= 0.02f) continue;

            float d = (float)rawIdx - changerPos;
            float ad = std::abs(d);
            float focus = std::max(0.0f, 1.0f - ad);

            float x = (ad < 0.001f) ? 0.0f : (d > 0 ? 1.0f : -1.0f) * (0.34f * std::min(1.0f, ad) + ad * 0.36f);
            float z = 0.54f - std::min(1.0f, ad) * 0.26f - ad * 0.14f;
            float y = 0.34f + focus * 0.08f + (focus > 0.5f ? std::sin(time * 2.2f) * 0.02f : 0.0f);
            float sc = 1.32f + focus * 0.50f;
            float yaw = -(d > 0 ? 1.0f : (d < 0 ? -1.0f : 0.0f)) * std::min(1.0f, ad) * 52.0f;

            // During INSERT_FADE, gently lift & spin the chosen disc in isolation
            float extraSpin = 0.0f;
            if (state == INSERT_FADE && isChosen) {
                float u = smooth01(stateT / 0.55f);
                y += u * 0.08f;
                z += u * 0.10f;
                extraSpin = u * 2.2f;
            }

            Matrix m = MatrixScale(sc, 1.0f, sc);
            m = MatrixMultiply(m, MatrixRotateY((focus > 0.6f ? time * 0.75f : 0.0f) + extraSpin));
            m = MatrixMultiply(m, MatrixRotateX(82.0f * DEG2RAD));
            m = MatrixMultiply(m, MatrixRotateY(yaw * DEG2RAD));
            m = MatrixMultiply(m, MatrixTranslate(x, y, z));
            drawDisc3D(items[filtered[fi]].discTex, m, 0.35f + focus * 0.60f, discAlpha);
        }
    }
}

void Hub2::drawPsxAndCrt(float psxAlpha, float psxLidDeg, bool psxPowerOn, bool showDiscInHand,
                         Vector3 discWorldPos, float discTiltDeg, float discSpin) {
    Color bg = hex(0x090c14);
    auto drawBox = [&](Vector3 pos, Vector3 sz, Color c) {
        R->mesh(&boxMesh, MatrixMultiply(MatrixScale(sz.x, sz.y, sz.z), MatrixTranslate(pos.x, pos.y, pos.z)),
                fadeCol(c, psxAlpha, bg), 0);
    };
    auto drawBoxTex = [&](Vector3 pos, Vector3 sz, Color c, Texture2D tex) {
        R->meshTex(&boxMesh, MatrixMultiply(MatrixScale(sz.x, sz.y, sz.z), MatrixTranslate(pos.x, pos.y, pos.z)),
                   fadeCol(c, psxAlpha, bg), tex);
    };

    if (psxAlpha > 0.02f) {
        // Dark walnut desk + studio floor
        R->primCustom(Prim::Plane, {2.0f, 0.0f, 0.0f}, {12.0f, 1.0f, 12.0f}, {0, 0, 0},
                      fadeCol(hex(0x505a6e), psxAlpha, bg), slateTex);
        drawBoxTex({2.92f, 1.06f, -0.02f}, {1.16f, 0.08f, 1.82f}, WHITE, woodTex);
        drawBoxTex({2.92f, 0.56f, -0.02f}, {1.06f, 0.06f, 1.68f}, WHITE, woodTex);
        drawBoxTex({2.92f, 0.56f, -0.82f}, {1.06f, 1.04f, 0.07f}, WHITE, woodTex);
        drawBoxTex({2.92f, 0.56f,  0.78f}, {1.06f, 1.04f, 0.07f}, WHITE, woodTex);
        drawBox({3.44f, 0.56f, -0.02f}, {0.06f, 1.00f, 1.62f}, hex(0x161210));

        // Retro 3D CRT TV
        drawBox({3.04f, 1.56f, CRT_Z}, {0.72f, 0.84f, 0.94f}, hex(0x282d38));
        drawBox({3.52f, 1.58f, CRT_Z}, {0.32f, 0.62f, 0.68f}, hex(0x1d212a));
        drawBox({2.67f, 1.60f, CRT_Z}, {0.05f, 0.66f, 0.82f}, hex(0x12151c));
        drawBox({2.67f, 1.20f, -0.66f}, {0.04f, 0.10f, 0.16f}, hex(0x171a22));
        drawBox({2.67f, 1.20f, -0.04f}, {0.04f, 0.10f, 0.16f}, hex(0x171a22));
        drawBox({2.66f, 1.20f, -0.22f}, {0.03f, 0.03f, 0.03f}, psxPowerOn ? hex(0x52ff8a) : hex(0xd83232));

        // Exact 4:3 CRT screen quad matching 320x240 viewport
        Matrix crtFace = MatrixMultiply(
            MatrixMultiply(MatrixScale(CRT_W, CRT_H, 1.0f), MatrixRotateY(-90.0f * DEG2RAD)),
            MatrixTranslate(CRT_X, CRT_Y, CRT_Z));
        R->meshTex(&crtQuadMesh, crtFace, fadeCol(WHITE, psxAlpha, bg), crtBootRt.texture,
                   state == ZOOM_CRT || state == ZOOM_OUT);

        // PlayStation (PSX) Console
        Vector3 psx{2.78f, 1.17f, 0.34f};
        drawBox(psx, {0.56f, 0.11f, 0.46f}, hex(0xc2c7d0));
        drawBox({psx.x, psx.y + 0.01f, psx.z - 0.22f}, {0.48f, 0.06f, 0.03f}, hex(0x888f9c));
        drawBox({psx.x, psx.y + 0.01f, psx.z + 0.22f}, {0.48f, 0.06f, 0.03f}, hex(0x888f9c));
        drawBox({psx.x - 0.285f, psx.y - 0.01f, psx.z - 0.11f}, {0.02f, 0.05f, 0.13f}, hex(0x646b78));
        drawBox({psx.x - 0.285f, psx.y - 0.01f, psx.z + 0.11f}, {0.02f, 0.05f, 0.13f}, hex(0x646b78));
        R->mesh(&cylMesh, MatrixMultiply(MatrixScale(0.065f, 0.025f, 0.065f), MatrixTranslate(psx.x - 0.19f, psx.y + 0.062f, psx.z - 0.16f)), fadeCol(hex(0x9ca2ae), psxAlpha, bg), 0);
        R->mesh(&cylMesh, MatrixMultiply(MatrixScale(0.035f, 0.022f, 0.035f), MatrixTranslate(psx.x - 0.19f, psx.y + 0.060f, psx.z - 0.08f)), fadeCol(hex(0x888f9c), psxAlpha, bg), 0);
        R->mesh(&cylMesh, MatrixMultiply(MatrixScale(0.065f, 0.025f, 0.065f), MatrixTranslate(psx.x - 0.19f, psx.y + 0.062f, psx.z + 0.16f)), fadeCol(hex(0x9ca2ae), psxAlpha, bg), 0);
        drawBox({psx.x - 0.23f, psx.y + 0.062f, psx.z - 0.16f}, {0.025f, 0.015f, 0.025f}, psxPowerOn ? hex(0x4aff84) : hex(0x1f4c2e));
        R->mesh(&cylMesh, MatrixMultiply(MatrixScale(0.38f, 0.014f, 0.38f), MatrixTranslate(psx.x + 0.03f, psx.y + 0.052f, psx.z)), fadeCol(hex(0x1a1e26), psxAlpha, bg), 0);
        R->mesh(&cylMesh, MatrixMultiply(MatrixScale(0.07f, 0.036f, 0.07f), MatrixTranslate(psx.x + 0.03f, psx.y + 0.066f, psx.z)), fadeCol(hex(0x525866), psxAlpha, bg), 0);

        // Seated disc spinning inside bay after drop
        if (!showDiscInHand && (state == INSERT_DROP || state == ZOOM_CRT) && launchItemIdx >= 0 && launchItemIdx < (int)items.size()) {
            Matrix seated = MatrixMultiply(
                MatrixMultiply(MatrixScale(0.74f, 1.0f, 0.74f), MatrixRotateY(discSpin)),
                MatrixTranslate(psx.x + 0.03f, psx.y + 0.068f, psx.z));
            drawDisc3D(items[launchItemIdx].discTex, seated, 0.85f, psxAlpha);
        }

        // Circular hinged PSX lid
        Matrix lidPivot = MatrixMultiply(
            MatrixMultiply(MatrixTranslate(-0.18f, 0.0f, 0.0f), MatrixRotateZ(-psxLidDeg * DEG2RAD)),
            MatrixTranslate(psx.x + 0.21f, psx.y + 0.068f, psx.z));
        R->mesh(&cylMesh, MatrixMultiply(MatrixScale(0.39f, 0.018f, 0.39f), lidPivot), fadeCol(hex(0xb0b6c2), psxAlpha, bg), 0);
        R->mesh(&cylMesh, MatrixMultiply(MatrixScale(0.14f, 0.022f, 0.14f), lidPivot), fadeCol(hex(0x8c93a2), psxAlpha, bg), 0);
    }

    // Flying chosen optical CD (always 100% bright during fade-in & insert!)
    if (showDiscInHand && launchItemIdx >= 0 && launchItemIdx < (int)items.size()) {
        Matrix dm = MatrixScale(0.76f, 1.0f, 0.76f);
        dm = MatrixMultiply(dm, MatrixRotateY(discSpin));
        dm = MatrixMultiply(dm, MatrixRotateX(discTiltDeg * DEG2RAD));
        dm = MatrixMultiply(dm, MatrixTranslate(discWorldPos.x, discWorldPos.y, discWorldPos.z));
        drawDisc3D(items[launchItemIdx].discTex, dm, 0.9f, 1.0f);
    }
}

void Hub2::updateBrowseInput(Vector2 m, Result& out) {
    if (IsKeyPressed(KEY_F8)) { playSfx(0); out = OPEN_CLASSIC; return; }
    if (IsKeyPressed(KEY_F7)) { playSfx(0); out = OPEN_PC; return; }

    if (IsKeyPressed(KEY_ESCAPE)) {
        if (!searchQuery.empty()) {
            searchQuery.clear();
            searchFocused = false;
            rebuildFilter(true);
            playSfx(0);
            return;
        }
        if (searchFocused) {
            searchFocused = false;
            return;
        }
        out = OPEN_EDITOR;
        return;
    }

    bool click = IsMouseButtonPressed(MOUSE_BUTTON_LEFT);
    if (click) {
        // Top-left: CD CASE (Classic Wallet) button
        if (hitRect(m, 6, 3, 52, 14)) {
            playSfx(0);
            out = OPEN_CLASSIC;
            return;
        }
        // Top-right: Search box + clear [X]
        if (!searchQuery.empty() && hitRect(m, 300, 3, 14, 14)) {
            searchQuery.clear();
            searchFocused = false;
            rebuildFilter(true);
            playSfx(0);
            return;
        }
        if (hitRect(m, 198, 3, 116, 14)) {
            searchFocused = true;
            while (GetCharPressed()) {}
            playSfx(0);
            return;
        }
        searchFocused = false;
    }

    // Search input only when the top-right search box is focused
    if (searchFocused) {
        bool queryChanged = false;
        while (int ch = GetCharPressed()) {
            if (ch >= 32 && ch < 127 && searchQuery.size() < 18) {
                searchQuery.push_back((char)ch);
                queryChanged = true;
            }
        }
        if (keyRep(KEY_BACKSPACE) && !searchQuery.empty()) {
            searchQuery.pop_back();
            queryChanged = true;
        }
        if (queryChanged) {
            rebuildFilter(false);
            playSfx(0);
        }
    } else {
        while (GetCharPressed()) {}
    }

    if (filtered.empty()) return;

    if (keyRep(KEY_RIGHT) || (!searchFocused && keyRep(KEY_D))) selectIndex(selIdx + 1);
    if (keyRep(KEY_LEFT)  || (!searchFocused && keyRep(KEY_A))) selectIndex(selIdx - 1);

    float wheel = GetMouseWheelMove();
    if (wheel < -0.1f) selectIndex(selIdx + 1);
    if (wheel >  0.1f) selectIndex(selIdx - 1);

    if (click) {
        if (hitRect(m, 14, 198, 28, 24)) { selectIndex(selIdx - 1); return; }
        if (hitRect(m, 278, 198, 28, 24)) { selectIndex(selIdx + 1); return; }
        if (hitRect(m, 198, 204, 68, 18)) { startLaunch(selIdx); return; }

        if (m.y >= 30 && m.y < 182) {
            if (m.x >= 112 && m.x <= 208) {
                startLaunch(selIdx);
            } else if (m.x < 112) {
                selectIndex(selIdx - 1);
            } else if (m.x > 208) {
                selectIndex(selIdx + 1);
            }
        }
    }

    if (IsKeyPressed(KEY_ENTER) || (IsKeyPressed(KEY_SPACE) && !searchFocused)) {
        startLaunch(selIdx);
    }
}

void Hub2::drawHud(Vector2 m) {
    // Minimal clean top bar: ONLY CD CASE button (left) + Search box (right)
    R->rect(0, 0, 320, 20, Color{9, 13, 22, 224});
    R->rect(0, 19, 320, 1, hex(0x22304a));

    // Top-left: CD CASE selector
    bool hovWallet = hitRect(m, 6, 3, 52, 14);
    R->rect(6, 3, 52, 14, hovWallet ? hex(0x263858) : hex(0x131b2c));
    R->rect(6, 16, 52, 1, hovWallet ? hex(0xffd040) : hex(0x3a4c6e));
    R->text("CD CASE", 18, 8, hovWallet ? hex(0xffe058) : hex(0xc4d0e4), true, 1);

    // Top-right: Disc Search box
    bool hovSearch = hitRect(m, 198, 3, 116, 14);
    R->rect(198, 3, 116, 14, searchFocused ? hex(0x162238) : hex(0x0e1422));
    R->rect(198, 16, 116, 1, searchFocused ? hex(0x5ce0ff) : (hovSearch ? hex(0x4c6894) : hex(0x283854)));
    if (searchQuery.empty() && !searchFocused) {
        R->text("SEARCH DISC...", 204, 8, hex(0x5a6c8c), true, 1);
    } else {
        std::string disp = searchQuery;
        if (searchFocused && std::fmod(time, 0.9f) < 0.45f) disp.push_back('_');
        queueCrispText(disp, 203.0f, 7.0f, 4.4f, WHITE, false);
        if (!searchQuery.empty()) {
            bool hovX = hitRect(m, 300, 3, 14, 14);
            R->text("X", 305, 8, hovX ? hex(0xff6b7a) : hex(0x889ab8), true, 1);
        }
    }

    if (filtered.empty()) {
        R->rect(72, 102, 176, 36, Color{9, 13, 22, 232});
        R->rect(72, 102, 176, 2, hex(0xff6b7a));
        queueCrispText("NO MATCHING DISCS", 160.0f, 110.0f, 7.5f, hex(0xff9aa6), true);
        R->text("ESC TO CLEAR SEARCH", 122, 126, hex(0x8fa2c0), true, 1);
        return;
    }

    const GameItem& cur = items[filtered[selIdx]];

    // Left / Right mechanical carousel arrows
    bool hL = hitRect(m, 14, 198, 28, 24);
    bool hR = hitRect(m, 278, 198, 28, 24);
    R->rect(14, 198, 28, 24, hL ? hex(0x284068) : Color{14, 20, 34, 220});
    R->rect(14, 198, 28, 1, hL ? hex(0xffe058) : hex(0x364a6c));
    queueCrispText("<", 28.0f, 205.0f, 8.2f, hL ? hex(0xffe058) : WHITE, true);

    R->rect(278, 198, 28, 24, hR ? hex(0x284068) : Color{14, 20, 34, 220});
    R->rect(278, 198, 28, 1, hR ? hex(0xffe058) : hex(0x364a6c));
    queueCrispText(">", 292.0f, 205.0f, 8.2f, hR ? hex(0xffe058) : WHITE, true);

    // Clean floating center nameplate card
    R->rect(48, 186, 224, 46, Color{9, 13, 22, 235});
    R->rect(48, 186, 224, 2, cur.accent);

    queueCrispText(trimTitle(cur.meta.title, 20), 56.0f, 191.0f, 8.2f, hex(0xffe058), false);
    char idxBuf[32];
    std::snprintf(idxBuf, sizeof(idxBuf), "%02d/%02d %s", selIdx + 1, (int)filtered.size(),
                  cur.meta.highscore ? "QUICK" : "REAL");
    R->text(idxBuf, 202, 193, cur.accent, true, 1);

    auto lines = wrapLines(defaultTagline(cur.meta), 32, 2);
    for (size_t i = 0; i < lines.size(); i++) {
        queueCrispText(lines[i], 56.0f, 207.0f + (float)i * 8.5f, 4.4f, hex(0xc4d0e4), false);
    }

    bool hPlay = hitRect(m, 198, 204, 68, 18);
    R->rect(198, 204, 68, 18, hPlay ? hex(0xffe058) : hex(0x1a5c3a));
    R->rect(198, 204, 68, 1, hPlay ? WHITE : hex(0x52e098));
    queueCrispText("PLAY", 232.0f, 209.0f, 7.6f, hPlay ? hex(0x0c1018) : hex(0xffe058), true);
}

Hub2::Result Hub2::frame() {
    float dt = std::min(GetFrameTime(), 0.05f);
    time += dt;
    stateT += dt;
    Vector2 m = ui::mouse(SCREEN_W, SCREEN_H);

    // Circular shortest-path carousel glide
    if (!filtered.empty()) {
        float fn = (float)filtered.size();
        float delta = (float)selIdx - changerPos;
        while (delta >  fn * 0.5f) delta -= fn;
        while (delta < -fn * 0.5f) delta += fn;
        changerPos += delta * std::min(1.0f, dt * 11.0f);
        while (changerPos < 0.0f) changerPos += fn;
        while (changerPos >= fn)  changerPos -= fn;
    }

    Result out = NONE;
    float bgAlpha = 1.0f;
    float psxAlpha = 1.0f;
    float psxLidDeg = 0.0f;
    bool psxPowerOn = (state == ZOOM_CRT || state == ZOOM_OUT);
    bool showDiscHand = false;
    Vector3 discWorldPos = {1.90f, 1.56f, 0.78f};
    float discTiltDeg = 0.0f;
    float discSpin = time * 1.4f;

    Vector3 psxDiscStart = {1.90f, 1.56f, 0.78f};
    Vector3 psxHoverP    = {2.35f, 1.60f, 0.56f};
    Vector3 psxSpindleP  = {2.81f, 1.242f, 0.34f};

    if (state == BROWSE) {
        updateBrowseInput(m, out);
        if (out != NONE) return out;
    } else if (state == INSERT_FADE) {
        // Fade everything except the chosen CD to black
        float u = std::clamp(stateT / 0.55f, 0.0f, 1.0f);
        bgAlpha = 1.0f - smooth01(u);
        if (u >= 1.0f) {
            state = INSERT_TURN;
            stateT = 0.0f;
        }
    } else if (state == INSERT_TURN) {
        // Fade PSX + CRT desk in while chosen CD glides cleanly to open PSX lid
        float u = std::clamp(stateT / 1.05f, 0.0f, 1.0f);
        float k = smooth01(u);
        psxAlpha = smooth01(stateT / 0.45f);
        showDiscHand = true;
        discWorldPos = vlerp(psxDiscStart, psxHoverP, k);
        discWorldPos.y += std::sin(k * PI) * 0.14f;
        discTiltDeg = (1.0f - k) * 72.0f;
        discSpin = time * (2.6f + k * 4.2f);
        float lidU = std::clamp((stateT - 0.25f) / 0.75f, 0.0f, 1.0f);
        psxLidDeg = smooth01(lidU) * 74.0f;
        if (u >= 1.0f) { state = INSERT_DROP; stateT = 0.0f; playSfx(0); }
    } else if (state == INSERT_DROP) {
        float u = std::clamp(stateT / 1.15f, 0.0f, 1.0f);
        if (u < 0.56f) {
            float k = smooth01(u / 0.56f);
            showDiscHand = true;
            discWorldPos = vlerp(psxHoverP, psxSpindleP, k);
            discWorldPos.y += std::sin(k * PI) * 0.14f;
            discTiltDeg = (1.0f - k) * 14.0f;
            psxLidDeg = 74.0f;
        } else {
            showDiscHand = false;
            float closeU = (u - 0.56f) / 0.44f;
            psxLidDeg = 74.0f * (1.0f - smooth01(closeU));
            if (closeU > 0.70f) psxPowerOn = true;
            discSpin = time * (2.0f + closeU * 16.0f);
        }
        if (u >= 1.0f) {
            state = ZOOM_CRT;
            stateT = 0.0f;
            needPreviewLoad = true;
            playSfx(4);
            playSfx(3);
        }
    } else if (state == ZOOM_CRT) {
        psxPowerOn = true;
        discSpin = time * 18.0f;
        renderCrtBootTex(stateT);
        if (stateT >= 2.10f || IsKeyPressed(KEY_SPACE) || IsKeyPressed(KEY_ENTER)) {
            out = PLAY_DISC;
        }
    } else if (state == ZOOM_OUT) {
        psxPowerOn = true;
        psxAlpha = 1.0f - smooth01(std::max(0.0f, (stateT - 0.45f) / 0.45f));
        renderCrtBootTex(0.5f);
        if (stateT >= 0.90f) {
            state = BROWSE;
            stateT = 0.0f;
            hasLiveGameTex = false;
        }
    }

    if (state != ZOOM_CRT && state != ZOOM_OUT) renderCrtBootTex(0.0f);

    Color bg = hex(0x090c14);
    R->clearColor = bg;
    R->fogColor = bg;
    R->fogNear = 6.5f;
    R->fogFar = 16.0f;
    R->lightDir = {-0.25f, -0.92f, -0.30f};
    R->ambient = 0.74f;
    R->warp = 0.0f;
    R->wobble = 0.0f;
    R->camera = currentCamera();

    if (state == BROWSE || state == INSERT_FADE) {
        drawChanger3D(bgAlpha, false);
    } else {
        drawPsxAndCrt(psxAlpha, psxLidDeg, psxPowerOn, showDiscHand, discWorldPos, discTiltDeg, discSpin);
    }

    if (state == BROWSE) {
        drawHud(m);
    }

    R->flush();
    return out;
}
