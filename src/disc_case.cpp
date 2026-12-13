#include "disc_case.h"
#include <algorithm>
#include <cctype>
#include "profile.h"
#include "audio.h"
#include "boot.h"
#include "disc_meta.h"
#include "raymath.h"
#include "renderer.h"
#include "rlgl.h"
#include "sound.h"
#include "ui.h"
#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <ctime>
#include <fstream>
#include <functional>

namespace {
constexpr float PAGE_X = 1.34f;   // page center, from the spine
constexpr float PAGE_R = 1.2f;    // half the page's width
constexpr float PAGE_H = 2.4f;    // half the page's height: two pockets, one above the other
constexpr float SLOT_Z = 1.15f;   // pocket centers, above and below the page's middle
constexpr float DISC_S = 0.95f;   // discs in their pockets, a touch smaller than in your hand
constexpr float BASE_Y = 0.2f;    // where the stack of sleeves starts
constexpr float LEAF_GAP = 0.03f;
constexpr int ART = 128;
constexpr float SHELL_R = 1.36f, SHELL_H = 2.56f;
// the rack: jewel cases 142 x 125 x 10.4 mm, so 1 unit = 10 cm; they lie flat, spines out, one above the other
constexpr float CASE_W = 1.42f, CASE_H = 1.25f, CASE_T = 0.104f;  // across (spine to opening), along the spine, thick
constexpr float RACK_P = 0.118f;   // one case to the next, going down
constexpr int SPINE_W = 168, SPINE_H = 14;
bool lastRack = false;
constexpr float TEXT_MID = 5.0f;  // from the top of a line of ui text to the middle of its capitals            // the view you last used, for next time the case opens

float ease(float t) { t = Clamp(t, 0, 1); return t * t * (3 - 2 * t); }

struct Builder {
    std::vector<float> v, n, t;
    void vert(Vector3 p, Vector3 nn, float u, float w) {
        v.insert(v.end(), {p.x, p.y, p.z});
        n.insert(n.end(), {nn.x, nn.y, nn.z});
        t.insert(t.end(), {u, w});
    }
    // wound so it faces nn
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

// A sleeve / shell outline: a tall page with rounded outer corners and a straight edge along the spine (x = 0).
// `r` is half the width (from PAGE_X), `h` half the height, `cr` the corner radius. Points go round from the
// spine's +z end, so the shape is a star around (PAGE_X, 0) for fillFace.
std::vector<Vector2> outline(float r, float h, float cr) {
    std::vector<Vector2> o{{0.03f, h}, {0.03f, -h}};
    auto corner = [&](float cx, float cz, float a0) {
        for (int i = 0; i <= 5; i++) {
            float a = (a0 + 90.0f * i / 5) * DEG2RAD;
            o.push_back({cx + std::cos(a) * cr, cz + std::sin(a) * cr});
        }
    };
    corner(PAGE_X + r - cr, -h + cr, -90);  // far outer corner
    corner(PAGE_X + r - cr, h - cr, 0);     // near outer corner
    return o;
}

// The outline filled in, in a few rings so textures don't warp much.
void fillFace(Builder& b, const std::vector<Vector2>& o, float y, float ny, float r, float h) {
    auto uv = [&](Vector3 p) { return Vector2{0.5f + (p.x - PAGE_X) / (2 * r) * (ny > 0 ? 1.0f : -1.0f), 0.5f + p.z / (2 * h)}; };
    const int rings = 4;
    auto at = [&](size_t i, int k) {
        Vector2 q = o[i % o.size()];
        float f = (float)k / rings;
        return Vector3{PAGE_X + (q.x - PAGE_X) * f, y, q.y * f};
    };
    for (size_t i = 0; i < o.size(); i++)
        for (int k = 0; k < rings; k++) {
            if (k > 0) b.tri(at(i, k), at(i + 1, k), at(i + 1, k + 1), {0, ny, 0}, uv);
            b.tri(at(i, k), at(i + 1, k + 1), at(i, k + 1), {0, ny, 0}, uv);
        }
}

Texture2D finish(RenderTexture2D rt) {  // render texture -> plain texture, right way up
    Image img = LoadImageFromTexture(rt.texture);
    ImageFlipVertical(&img);
    Texture2D t = LoadTextureFromImage(img);
    UnloadImage(img);
    UnloadRenderTexture(rt);
    SetTextureFilter(t, TEXTURE_FILTER_POINT);
    SetTextureWrap(t, TEXTURE_WRAP_REPEAT);
    return t;
}

Texture2D paint(int w, int h, const std::function<void()>& draw) {
    RenderTexture2D rt = LoadRenderTexture(w, h);
    BeginTextureMode(rt);
    ClearBackground(BLACK);
    draw();
    EndTextureMode();
    return finish(rt);
}

unsigned hashName(const std::string& s) {
    unsigned h = 2166136261u;
    for (char c : s) h = (h ^ (unsigned char)c) * 16777619u;
    return h ^ (h >> 13);
}

// The title is main.py's first line if that's a short comment, else the folder name.
std::string discTitle(const std::string& disc) {
    std::ifstream in("../" + disc + "/main.py");
    std::string line;
    std::getline(in, line);
    while (!line.empty() && (line.back() == '\r' || line.back() == ' ')) line.pop_back();
    if (!line.empty() && line[0] == '#') {
        size_t i = line.find_first_not_of("# ");
        if (i != std::string::npos) {
            std::string t = line.substr(i);
            for (char& c : t) c = (unsigned char)c < 128 ? (char)std::toupper((unsigned char)c) : ' ';
            if (t.size() <= 24) return t;
        }
    }
    std::string t = disc;
    for (char& c : t) c = (char)std::toupper((unsigned char)c);
    return t;
}

// The stitching round each pocket says who made the disc in it.
Color stitchColor(const std::string& creator) {
    std::string c = creator;
    for (char& ch : c) ch = (char)std::tolower((unsigned char)ch);
    if (c == "venty") return ui::hex(0xff78c8);   // pink
    if (c == "dingle") return ui::hex(0x4a9cff);  // blue
    return ui::hex(0x8b9bb4);                     // anyone else, or an empty pocket
}

// Optional creator metadata stored in disc.txt (`creator <name>` or `author <name>`).
std::string discCreator(const std::string& disc) {
    std::ifstream in("../" + disc + "/disc.txt");
    std::string line;
    while (std::getline(in, line)) {
        while (!line.empty() && (line.back() == '\r' || line.back() == ' ')) line.pop_back();
        if (line.empty() || line[0] == '#') continue;
        size_t sp = line.find(' ');
        if (sp == std::string::npos) continue;
        std::string key = line.substr(0, sp);
        if (key == "creator" || key == "author") {
            size_t i = line.find_first_not_of(' ', sp);
            if (i != std::string::npos) return line.substr(i);
        }
    }
    return {};
}
int centerX(const std::string& s) { return 160 - ui::monoWidth(s) / 2; }

void drawTextOutlined(Renderer* R, const std::string& s, int x, int y, Color c, Color outline = Color{0, 0, 0, 220}) {
    R->text(s, x - 1, y, outline);
    R->text(s, x + 1, y, outline);
    R->text(s, x, y - 1, outline);
    R->text(s, x, y + 1, outline);
    R->text(s, x + 1, y + 1, outline);
    R->text(s, x, y, c);
}

// Rad 90s neon starburst sticker badge for newest games!
void drawNewBadge90s(Renderer* R, int cx, int cy, double t, bool compact) {
    float pulse = 0.5f + 0.5f * (float)std::sin(t * 7.0);
    Color bg = pulse > 0.5f ? ui::hex(0xffe629) : ui::hex(0x38f7ff);
    Color border = pulse > 0.5f ? ui::hex(0xff2a9d) : ui::hex(0xff3864);
    Color shadow = ui::hex(0x160824);
    if (compact) {
        int w = 21, h = 9;
        int x = cx, y = cy;
        R->rect(x + 1, y + 1, w, h, shadow);
        R->rect(x, y, w, h, border);
        R->rect(x + 1, y + 1, w - 2, h - 2, bg);
        R->rect(x - 1, y - 1, 2, 2, ui::hex(0xffffff));
        R->rect(x + w - 1, y + h - 1, 2, 2, ui::hex(0x38f7ff));
        R->text("NEW!", x + 3, y + 2, ui::hex(0x140820), true);
        return;
    }
    int bob = (int)std::lround(std::sin(t * 5.0 + cx * 0.1) * 1.5);
    int w = 34, h = 13;
    int x = cx - w / 2, y = cy - h / 2 + bob;
    R->rect(x + 2, y + 2, w, h, shadow);
    R->rect(x - 2, y + 3, w + 4, h - 6, border);
    R->rect(x + 3, y - 2, w - 6, h + 4, border);
    R->rect(x, y, w, h, border);
    R->rect(x + 1, y + 1, w - 2, h - 2, bg);
    R->rect(x - 2, y - 1, 2, 2, ui::hex(0x38f7ff));
    R->rect(x + w, y + h - 1, 2, 2, ui::hex(0xffe629));
    R->rect(x + w, y - 1, 2, 2, ui::hex(0xffffff));
    R->text("NEW!", x + 4, y + 1, ui::hex(0x140820));
}
}  // namespace

// ---------- assets ----------
void DiscCase::makeAssets() {
    if (made) return;
    made = true;

    {  // disc: label on +Y (drawn again, flipped, for the data side)
        Builder b;
        const int seg = 32;
        const float rr[5] = {0.14f, 0.36f, 0.58f, 0.8f, 1.0f};
        auto uv = [](Vector3 p) { return Vector2{0.5f + p.x * 0.5f, 0.5f + p.z * 0.5f}; };
        for (int i = 0; i < seg; i++)
            for (int k = 0; k < 4; k++) {
                float a0 = i * 2 * PI / seg, a1 = (i + 1) * 2 * PI / seg;
                auto p = [&](float a, float r) { return Vector3{std::cos(a) * r, 0, std::sin(a) * r}; };
                b.tri(p(a0, rr[k]), p(a1, rr[k]), p(a1, rr[k + 1]), {0, 1, 0}, uv);
                b.tri(p(a0, rr[k]), p(a1, rr[k + 1]), p(a0, rr[k + 1]), {0, 1, 0}, uv);
            }
        discMesh = b.build();
    }
    {  // stitching round a pocket: 36 short dashes (drawn per pocket, so each can have its creator's colour)
        Builder b;
        float px = ART / (2 * PAGE_R);  // page texture pixels per unit
        float r = (DISC_S * px + 7) / px, w = 0.022f;
        auto uv = [](Vector3) { return Vector2{0.5f, 0.5f}; };
        for (int i = 0; i < 36; i++) {
            float a0 = (i * 10 - 2.5f) * DEG2RAD, a1 = (i * 10 + 2.5f) * DEG2RAD;
            auto p = [&](float a, float rr) { return Vector3{std::cos(a) * rr, 0, std::sin(a) * rr}; };
            b.tri(p(a0, r - w), p(a1, r - w), p(a1, r + w), {0, 1, 0}, uv);
            b.tri(p(a0, r - w), p(a1, r + w), p(a0, r + w), {0, 1, 0}, uv);
        }
        stitchMesh = b.build();
    }
    {
        Builder b;
        auto o = outline(PAGE_R, PAGE_H, 0.45f);
        fillFace(b, o, 0.004f, 1, PAGE_R, PAGE_H);
        fillFace(b, o, -0.004f, -1, PAGE_R, PAGE_H);
        leafMesh = b.build();
    }
    {  // shell: a thick half with a rim
        Builder b;
        const float r = SHELL_R, h = 0.1f;
        auto o = outline(r, SHELL_H, 0.6f);
        fillFace(b, o, h, 1, r, SHELL_H);
        fillFace(b, o, -h, -1, r, SHELL_H);
        for (size_t i = 0; i < o.size(); i++) {
            Vector2 p = o[i], q = o[(i + 1) % o.size()];
            Vector3 nn = Vector3Normalize({(p.x + q.x) / 2 - PAGE_X, 0, (p.y + q.y) / 2});
            auto uv = [](Vector3) { return Vector2{0.5f, 0.02f}; };  // rim color
            b.tri({p.x, -h, p.y}, {q.x, -h, q.y}, {q.x, h, q.y}, nn, uv);
            b.tri({p.x, -h, p.y}, {q.x, h, q.y}, {p.x, h, p.y}, nn, uv);
        }
        shellMesh = b.build();
    }

    {  // a unit box with each face's texture the right way up, for the jewel cases and the rack
        Builder b;
        struct F { Vector3 n, u, v; };
        const F fs[6] = {{{0, 0, 1}, {1, 0, 0}, {0, -1, 0}}, {{0, 0, -1}, {-1, 0, 0}, {0, -1, 0}},
                         {{1, 0, 0}, {0, 0, -1}, {0, -1, 0}}, {{-1, 0, 0}, {0, 0, 1}, {0, -1, 0}},
                         {{0, 1, 0}, {1, 0, 0}, {0, 0, 1}},   {{0, -1, 0}, {1, 0, 0}, {0, 0, -1}}};
        for (const F& f : fs) {
            Vector3 c = Vector3Scale(f.n, 0.5f), u = Vector3Scale(f.u, 0.5f), v = Vector3Scale(f.v, 0.5f);
            Vector3 p00 = Vector3Subtract(Vector3Subtract(c, u), v), p10 = Vector3Subtract(Vector3Add(c, u), v);
            Vector3 p11 = Vector3Add(Vector3Add(c, u), v), p01 = Vector3Add(Vector3Subtract(c, u), v);
            auto uv = [f](Vector3 p) { return Vector2{0.5f + Vector3DotProduct(p, f.u), 0.5f + Vector3DotProduct(p, f.v)}; };
            b.tri(p00, p10, p11, f.n, uv);
            b.tri(p00, p11, p01, f.n, uv);
        }
        boxMesh = b.build();
    }
    woodTex = paint(64, 64, [] {  // sleek dark walnut/slate rack frame
        ClearBackground(ui::hex(0x282a36));
        for (int i = 0; i < 64; i += 4) DrawRectangle(0, i, 64, 1, ui::hex(i % 8 ? 0x242632 : 0x303342));
        DrawRectangle(0, 0, 2, 64, ui::hex(0x3a3e52));
        DrawRectangle(62, 0, 2, 64, ui::hex(0x1c1e28));
    });
    wallTex = paint(64, 64, [] {  // clean dark studio backdrop behind the rack
        ClearBackground(ui::hex(0x14161f));
        for (int y = 0; y < 64; y += 4)
            DrawRectangle(0, y, 64, 1, ui::hex(0x171a24));
    });
    leafTex = paint(ART, 2 * ART, [] {  // a page: two pockets, one above the other
        ClearBackground(ui::hex(0x23242c));
        for (int y = 0; y < 2 * ART; y += 2)
            for (int x = (y / 2) % 2; x < ART; x += 4) DrawPixel(x, y, ui::hex(0x2b2d37));
        float px = ART / (2 * PAGE_R);  // texture pixels per unit, across and down (near enough the same)
        for (int k = 0; k < 2; k++) {
            float cy = ART + (k ? 1 : -1) * SLOT_Z * (2 * ART) / (2 * PAGE_H);
            float pr = DISC_S * px + 4;
            DrawCircle(ART / 2, (int)cy, pr, ui::hex(0x32343f));  // the pocket (its stitching is stitchMesh)
        }
    });
    coverTex = paint(ART, 2 * ART, [] {  // the case is taller than wide, and so is this
        ClearBackground(ui::hex(0x17181f));
        for (int y = 0; y < 2 * ART; y++)
            for (int x = 0; x < ART; x++)
                if ((x * 7 + y * 13 + x * y) % 11 == 0) DrawPixel(x, y, ui::hex(0x22242e));  // nylon
        DrawRectangle(0, 0, ART, 12, ui::hex(0x4a4f5e));  // rim / zipper color
        DrawRectangleLines(10, 22, ART - 20, 2 * ART - 44, ui::hex(0x3a3d4a));  // stitched panel
        DrawRectangleLines(12, 24, ART - 24, 2 * ART - 48, ui::hex(0x262833));
        BootScreen::drawEmblem2D({64, 112}, 46);
        std::string name = "P Y X";
        for (int dy = 0; dy < 2; dy++)  // doubled up, so it's bold
            for (int dx = 0; dx < 2; dx++) ui::mono(name, 64 - ui::monoWidth(name) / 2 + dx, 176 + dy, ui::hex(0xd8dce6));
    });
    tableTex = paint(64, 64, [] {
        ClearBackground(ui::hex(0x6a4630));
        for (int i = 0; i < 4; i++) {
            DrawRectangle(0, i * 16, 64, 1, ui::hex(0x3e271a));
            for (int k = 0; k < 9; k++) DrawRectangle((k * 23 + i * 17) % 64, i * 16 + 3 + (k * 5) % 12, 9 + k % 5, 1, ui::hex(k % 2 ? 0x5c3b27 : 0x77523a));
        }
    });
    filmTex = paint(64, 64, [] {  // glare on the clear plastic (added on top)
        ClearBackground(ui::hex(0x0b0c10));
        for (int i = 0; i < 64; i++) {
            DrawRectangle(52 - i / 2, i, 7, 1, ui::hex(0x2a2e38));
            DrawRectangle(62 - i / 2, i, 2, 1, ui::hex(0x2a2e38));
        }
    });
    // conic streaks of rainbow, drawn additively on top of the label
    Image sheen = GenImageColor(ART, ART, BLACK), data = GenImageColor(ART, ART, BLACK);
    for (int y = 0; y < ART; y++)
        for (int x = 0; x < ART; x++) {
            float dx = x - 63.5f, dy = y - 63.5f, r = std::sqrt(dx * dx + dy * dy) / 64, a = std::atan2(dy, dx);
            float band = std::max(0.0f, std::cos(a * 2)), k = std::pow(band, 6.0f);
            Color rb = ColorFromHSV(std::fmod((r * 300 + a * RAD2DEG * 1.5f) + 720, 360), 0.75f, 1);
            if (r < 1 && r > 0.2f) ImageDrawPixel(&sheen, x, y, Color{(unsigned char)(rb.r * k * 0.5f), (unsigned char)(rb.g * k * 0.5f), (unsigned char)(rb.b * k * 0.5f), 255});
            float g = 0.45f + 0.25f * band;
            Color base{(unsigned char)(150 * g + rb.r * k * 0.5f), (unsigned char)(155 * g + rb.g * k * 0.5f), (unsigned char)(175 * g + rb.b * k * 0.5f), 255};
            if (r < 0.3f) base = ui::hex(r < 0.22f ? 0xa8b0c0 : 0x5a6070);
            ImageDrawPixel(&data, x, y, base);
        }
    sheenTex = LoadTextureFromImage(sheen);
    dataTex = LoadTextureFromImage(data);
    UnloadImage(sheen);
    UnloadImage(data);
}

void DiscCase::makeLabel(Disc& d) {
    d.tex = makeDiscLabel(d.folder);
    makeSpine(d);
}

// The spine: the label's colour, a stamp of its art, the title, and a stripe in the maker's colour. Painted
// lying down, then turned, because the spine runs down the case's left edge (the rack lays it on its side).
void DiscCase::makeSpine(Disc& d) {
    unsigned h = hashName(d.folder);
    Color bg = ColorFromHSV((float)(h % 360), 0.35f, 0.19f);
    Texture2D label = d.tex;
    std::string creator = d.creator;
    RenderTexture2D rt = LoadRenderTexture(SPINE_W, SPINE_H);
    BeginTextureMode(rt);
    ClearBackground(bg);
    DrawRectangle(0, 0, SPINE_W, 1, ColorBrightness(bg, 0.35f));
    DrawRectangle(0, SPINE_H - 1, SPINE_W, 1, ui::hex(0x0c0e14));
    DrawRectangle(2, 0, 14, SPINE_H, ui::hex(0x10121a));
    DrawTexturePro(label, {24, 24, 80, 80}, {3, 1, 12, 12}, {0, 0}, 0, WHITE);
    DrawRectangle(SPINE_W - 7, 2, 4, SPINE_H - 4, stitchColor(creator));
    EndTextureMode();
    Image img = LoadImageFromTexture(rt.texture);
    ImageFlipVertical(&img);
    ImageRotateCW(&img);
    d.spine = LoadTextureFromImage(img);
    SetTextureFilter(d.spine, TEXTURE_FILTER_POINT);
    UnloadImage(img);
    UnloadRenderTexture(rt);
}

void DiscCase::open(Renderer* r, const std::vector<std::string>& names, const std::string& cur, std::function<void()> bd) {
    R = r;
    if (R) R->resetFrameState();
    backdrop = std::move(bd);
    makeAssets();
    for (Disc& d : discs) { UnloadTexture(d.tex); UnloadTexture(d.spine); }
    discs.clear();
    current = cur;
    // in the order your profile remembers; discs it doesn't know yet go after those, A to Z
    std::vector<std::string> order;
    for (const std::string& f : profile::discOrder())
        if (std::find(names.begin(), names.end(), f) != names.end() && std::find(order.begin(), order.end(), f) == order.end())
            order.push_back(f);
    for (const std::string& f : names)
        if (std::find(order.begin(), order.end(), f) == order.end()) order.push_back(f);
    int at = 0;
    auto parseDateDays = [](const std::string& s, int& outDays) -> bool {
        int y = 0, mo = 0, da = 0;
        if (std::sscanf(s.c_str(), "%d-%d-%d", &y, &mo, &da) != 3) return false;
        if (y < 1970 || mo < 1 || mo > 12 || da < 1 || da > 31) return false;
        // Howard Hinnant's civil-from-days algorithm (UTC/local date independent)
        y -= mo <= 2;
        int era = (y >= 0 ? y : y - 399) / 400;
        unsigned yoe = (unsigned)(y - era * 400);
        unsigned doy = (153 * (mo + (mo > 2 ? -3 : 9)) + 2) / 5 + da - 1;
        unsigned doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
        outDays = era * 146097 + (int)doe - 719468;
        return true;
    };
    int todayDays = 0;
    {
        std::time_t now = std::time(nullptr);
        std::tm lt{};
#ifdef _WIN32
        localtime_s(&lt, &now);
#else
        localtime_r(&now, &lt);
#endif
        char buf[16];
        std::snprintf(buf, sizeof(buf), "%04d-%02d-%02d", lt.tm_year + 1900, lt.tm_mon + 1, lt.tm_mday);
        parseDateDays(buf, todayDays);
    }
    int maxDays = -1;
    for (const std::string& c : order) {
        DiscMeta meta = readDiscMeta(c);
        Disc d;
        d.folder = c;
        d.title = meta.title;
        d.creator = meta.creator;
        d.created = meta.created;
        d.highscore = meta.highscore;
        d.simple = meta.simple;
        int days = 0;
        if (parseDateDays(d.created, days) && days > maxDays) maxDays = days;
        makeLabel(d);
        discs.push_back(d);
    }
    for (Disc& d : discs) {
        int days = 0;
        if (!parseDateDays(d.created, days)) {
            d.isNew = false;
        } else if (maxDays >= todayDays) {
            // Games made today (the newest date) get the NEW badge
            d.isNew = (days >= todayDays);
        } else {
            // Otherwise, games made within the last 1 day get the NEW badge
            d.isNew = (todayDays - days <= 1);
        }
    }
    std::stable_sort(discs.begin(), discs.end(), [](const Disc& a, const Disc& b) {
        if (a.created != b.created) return a.created > b.created;
        return false;
    });
    for (int i = 0; i < (int)discs.size(); i++)
        if (discs[i].folder == cur) { at = i; break; }
    searchQuery.clear();
    searchFocused = false;
    poke.assign(discs.size(), 0);
    sortRack();
    rack = lastRack;
    rackSel = rackFiltered.empty() ? 0 : (rackPos[at] >= 0 ? rackPos[at] : 0);
    rackCam = rackAim = -rackSel * RACK_P;
    spreads = spreadsFor((int)discs.size());
    // Always start on the leftmost page (spread 0), where the newest games are
    spread = 0;
    side = 0;
    row = 0;
    angle.assign(spreads - 1, 0);
    lift.assign(slots(), 0);
    lid = 0;
    held = -1;
    pressing = dragging = false;
    after = NONE;
    sparkle.clear();
    lastMouse = GetMousePosition();
    set(OPENING);
    if (backdrop) time = 0.25f;  // arriving from the desk: already in view, so the lid starts sooner
    sound(3);
}

void DiscCase::unload() {
    for (Disc& d : discs) { UnloadTexture(d.tex); UnloadTexture(d.spine); }
    discs.clear();
    if (!made) return;
    made = false;
    for (Mesh* m : {&discMesh, &leafMesh, &shellMesh, &stitchMesh, &boxMesh}) UnloadMesh(*m);
    for (Texture2D* t : {&leafTex, &coverTex, &sheenTex, &dataTex, &tableTex, &filmTex, &woodTex, &wallTex}) UnloadTexture(*t);
}

void DiscCase::debugState(const std::string& s) {
    if (s == "open") return;
    if (s.rfind("rack", 0) == 0) {  // rack, rack-poke, rack-held, rack-lift:0.5
        lid = PI;
        setView(true);
        set(BROWSE);
        if (rackFiltered.empty()) return;
        int d = rackFiltered[rackSel];
        if (s == "rack-poke") poke[d] = 1;
        if (s == "rack-held") { pick(d); set(HELD); }
        if (s.rfind("rack-play:", 0) == 0) { pick(d); after = PLAY; set(INSERT); time = (float)std::atof(s.c_str() + 10); }
        if (s.rfind("rack-lift:", 0) == 0) { pick(d); liftFreeze = (float)std::atof(s.c_str() + 10); }
        return;
    }
    if (s.rfind("opening:", 0) == 0) { time = (float)std::atof(s.c_str() + 8); return; }  // opening:0.6 = 0.6 s in
    lid = PI;
    set(BROWSE);
    if (s == "flip" && spread < spreads - 1) {
        dragging = true;
        dragLeaf = spread;
        angle[spread] = 1.1f;
        state = OPENING;  // frozen: frame() leaves the pages alone
        time = -1e6f;
    }
    if (s == "held" || s == "play") pick(slotAt(side));
    if (s == "play") { after = PLAY; set(INSERT); }
    if (s == "move") {  // moved one pocket on, so the shuffle shows
        pick(slotAt(side));
        set(MOVE);
        before = discs;
        Matrix h = liftedMatrix(held, 2.2f);
        movePos = {h.m12, h.m13, h.m14};
        if (hasDisc(held + 1)) moveTo(held + 1);
        time = 10;
    }
}

// 0 page flip, 1 disc slides out, 2 spin up, 3 zipper
void DiscCase::sound(int kind) {
    SoundDef s;
    s.sustain = 0;
    float len = 0.2f;
    int pitch = 70;
    if (kind == 0) { s.wave = W_NOISE; s.vol = 0.35f; s.attack = 0.04f; s.decay = 0.14f; s.cutoff = 0.6f; pitch = 88; }
    if (kind == 1) { s.wave = W_TRI; s.vol = 0.5f; s.decay = 0.3f; pitch = 84; len = 0.3f; }
    if (kind == 2) { s.wave = W_SINE; s.vol = 0.5f; s.attack = 0.5f; s.decay = 0.5f; s.vibrato = 0.6f; pitch = 57; len = 1.0f; }
    if (kind == 3) { s.wave = W_NOISE; s.vol = 0.3f; s.attack = 0.25f; s.decay = 0.3f; s.cutoff = 0.8f; pitch = 60; len = 0.55f; }
    audio::play(std::make_shared<const std::vector<float>>(s.renderSingle(pitch, len)), false);
}

// ---------- layout ----------
Camera3D DiscCase::camera() const { return cameraAt(ease(lid / PI)); }

Camera3D DiscCase::closedCamera() { return cameraAt(0); }

float DiscCase::closedTop(int discCount) {
    // the lid's shell is 0.2 thick, sitting on the stack of sleeves (see drawScene)
    return BASE_Y + (spreadsFor(discCount) - 1) * LEAF_GAP + 0.14f + 0.1f;
}

Camera3D DiscCase::cameraAt(float k) {
    Camera3D c{};
    // closed: look at the lid; open: centered over both pages
    // open, the case sits between the title bar and the bottom bar, so aim a little below its middle
    float dz = k * 0.4f;
    c.target = {(1 - k) * PAGE_X, 0.1f, 0.08f + dz};
    c.position = {(1 - k) * PAGE_X, 7.6f + k * 0.4f - (1 - k) * 0.9f, 2.7f + dz};  // high enough for two rows of discs
    c.up = {0, 1, 0};
    c.fovy = 45;
    c.projection = CAMERA_PERSPECTIVE;
    return c;
}

// face 0 is inside the lid, the last one inside the base; leaf j holds faces 2j+1 (front) and 2j+2 (back).
// Slot s sits on face s / 2: the top pocket when s is even, the bottom one when odd.
float DiscCase::pageAngle(int face) const {
    if (face == 0) return lid;
    if (face == faces() - 1) return 0;
    return std::min(angle[(face - 1) / 2], lid);
}

// A point on a face: `up` off the page, `out` towards its outer edge, `z` down the page.
Matrix DiscCase::pageMatrix(int face, float up, float out, float z) const {
    bool leftFace = face % 2 == 0;  // faces up when its page lies on the left
    float a = pageAngle(face), f = a / PI;
    int leaf = face == 0 ? -1 : face == faces() - 1 ? spreads - 1 : (face - 1) / 2;
    int n = spreads - 1;
    float right = BASE_Y + (n - 1 - leaf) * LEAF_GAP, left = BASE_Y + (leaf + 1) * LEAF_GAP;
    if (leaf == -1) { right = BASE_Y + n * LEAF_GAP + 0.1f; left = BASE_Y - LEAF_GAP * 0.5f; }
    if (leaf == n) right = BASE_Y - LEAF_GAP * 0.5f;
    float y = right + (left - right) * f + std::sin(a) * 0.06f;
    Matrix m = MatrixTranslate(0, 0, 0);
    if (leftFace) m = MatrixRotateZ(PI);  // label on the page's underside
    m = MatrixMultiply(m, MatrixTranslate(PAGE_X + out, leftFace ? -up : up, z));
    m = MatrixMultiply(m, MatrixRotateZ(a));
    return MatrixMultiply(m, MatrixTranslate(0, y, 0));
}

Matrix DiscCase::liftedMatrix(int slot, float l) const {
    float z = slot % 2 ? SLOT_Z : -SLOT_Z;
    Matrix page = pageMatrix(slot / 2, 0.014f + l * 0.22f, l * 0.1f, z);
    return MatrixMultiply(MatrixScale(DISC_S, DISC_S, DISC_S), page);
}

Matrix DiscCase::slotMatrix(int slot) const {
    float z = slot % 2 ? SLOT_Z : -SLOT_Z;
    Matrix page = pageMatrix(slot / 2, 0.014f + lift[slot] * 0.22f, lift[slot] * 0.1f, z);
    return MatrixMultiply(MatrixScale(DISC_S, DISC_S, DISC_S), page);
}

int DiscCase::slotUnder(Vector2 m) const {
    Ray ray = GetScreenToWorldRayEx(m, camera(), SCREEN_W, SCREEN_H);
    if (ray.direction.y > -0.01f) return -1;
    float t = (BASE_Y + 0.05f - ray.position.y) / ray.direction.y;
    Vector3 p = Vector3Add(ray.position, Vector3Scale(ray.direction, t));
    for (int s = 0; s < 2; s++)
        for (int r = 0; r < 2; r++) {
            float dx = p.x - (s ? PAGE_X : -PAGE_X), dz = p.z - (r ? SLOT_Z : -SLOT_Z);
            if (dx * dx + dz * dz < DISC_S * DISC_S * 1.1f) return (spread * 2 + s) * 2 + r;
        }
    return -1;
}

// ---------- input ----------
void DiscCase::turn(int dir, bool keepSide) {
    int to = spread + dir;
    if (to < 0 || to >= spreads) return;
    spread = to;
    if (!keepSide) side = dir > 0 ? 0 : 1;
    sound(0);
}

void DiscCase::pick(int slot) {
    if (!hasDisc(slot)) return;
    held = slot;
    side = (slot / 2) % 2;
    row = slot % 2;
    picked = discs[slot].folder;
    sound(1);
    set(LIFT);
}

void DiscCase::browseInput() {
    Vector2 m = ui::mouse(SCREEN_W, SCREEN_H);
    if (IsKeyPressed(KEY_TAB) || (IsMouseButtonPressed(MOUSE_BUTTON_LEFT) && m.y < 18 && m.x < 78)) {
        setView(true);
        return;
    }
    bool moved = Vector2Distance(GetMousePosition(), lastMouse) > 1;
    lastMouse = GetMousePosition();
    auto pad = [](int b) { return IsGamepadAvailable(0) && IsGamepadButtonPressed(0, b); };

    if (ui::keyRep(KEY_RIGHT) || ui::keyRep(KEY_D) || pad(GAMEPAD_BUTTON_LEFT_FACE_RIGHT)) {
        if (side == 0) side = 1;
        else turn(1, false);
    }
    if (ui::keyRep(KEY_LEFT) || ui::keyRep(KEY_A) || pad(GAMEPAD_BUTTON_LEFT_FACE_LEFT)) {
        if (side == 1) side = 0;
        else turn(-1, false);
    }
    if (ui::keyRep(KEY_UP) || ui::keyRep(KEY_W) || pad(GAMEPAD_BUTTON_LEFT_FACE_UP)) row = 0;
    if (ui::keyRep(KEY_DOWN) || ui::keyRep(KEY_S) || pad(GAMEPAD_BUTTON_LEFT_FACE_DOWN)) row = 1;
    if (ui::keyRep(KEY_PAGE_DOWN) || pad(GAMEPAD_BUTTON_RIGHT_TRIGGER_1)) turn(1, true);
    if (ui::keyRep(KEY_PAGE_UP) || pad(GAMEPAD_BUTTON_LEFT_TRIGGER_1)) turn(-1, true);
    static float wheelAcc = 0;  // trackpads send many tiny steps
    wheelAcc += GetMouseWheelMove();
    if (std::fabs(wheelAcc) >= 1) {
        turn(wheelAcc > 0 ? -1 : 1, true);
        wheelAcc = 0;
    }

    // hover selects; drag turns the page; a click without dragging pulls the disc out
    int under = slotUnder(m);
    if (moved && !pressing && under >= 0) {
        side = (under / 2) % 2;
        row = under % 2;
    }
    if (IsMouseButtonPressed(MOUSE_BUTTON_LEFT)) { pressing = true; dragging = false; dragLeaf = -1; pressX = m.x; }
    if (pressing && !dragging && std::fabs(m.x - pressX) > 7) {
        if (m.x < pressX && pressX > 160 && spread < spreads - 1) dragLeaf = spread;
        if (m.x > pressX && pressX < 160 && spread > 0) dragLeaf = spread - 1;
        if (dragLeaf >= 0) { dragging = true; sound(0); }
    }
    if (dragging) {
        bool fromRight = dragLeaf == spread;
        float k = Clamp((fromRight ? pressX - m.x : m.x - pressX) / 150, 0, 1);
        angle[dragLeaf] = (fromRight ? k : 1 - k) * PI;
        if (!IsMouseButtonDown(MOUSE_BUTTON_LEFT) && k > 0.35f) spread += fromRight ? 1 : -1;
    }
    if (pressing && !IsMouseButtonDown(MOUSE_BUTTON_LEFT)) {
        bool click = !dragging && std::fabs(m.x - pressX) <= 7;
        pressing = dragging = false;
        dragLeaf = -1;
        if (click && under >= 0) { pick(under); return; }
    }
    if (IsKeyPressed(KEY_ENTER) || IsKeyPressed(KEY_SPACE) || IsKeyPressed(KEY_Z) || pad(GAMEPAD_BUTTON_RIGHT_FACE_DOWN)) pick(slotAt(side));
    else if (IsKeyPressed(KEY_ESCAPE) || IsKeyPressed(KEY_F9) || pad(GAMEPAD_BUTTON_RIGHT_FACE_RIGHT)) {
        pressing = dragging = false;
        dragLeaf = -1;
        sound(3);
        set(CLOSING);
    }
}

// ---------- moving a disc ----------
// The order runs top left, bottom left, top right, bottom right, then on to the next pages. Taking a disc
// out of its place and putting it in at another shifts the ones between along by one.
void DiscCase::moveTo(int slot) {
    slot = std::max(0, std::min(slot, (int)discs.size() - 1));  // no gaps: the last disc is as far as it goes
    if (slot != held) {
        Disc d = discs[held];
        discs.erase(discs.begin() + held);
        discs.insert(discs.begin() + slot, d);
        held = slot;
        sound(0);
    }
    spread = slot / 4;
    side = (slot / 2) % 2;
    row = slot % 2;
}

void DiscCase::moveInput() {
    Vector2 m = ui::mouse(SCREEN_W, SCREEN_H);
    bool moved = Vector2Distance(GetMousePosition(), lastMouse) > 1;
    lastMouse = GetMousePosition();
    auto pad = [](int b) { return IsGamepadAvailable(0) && IsGamepadButtonPressed(0, b); };
    int to = held;
    if (ui::keyRep(KEY_RIGHT) || ui::keyRep(KEY_D) || pad(GAMEPAD_BUTTON_LEFT_FACE_RIGHT)) to = held + 2;
    if (ui::keyRep(KEY_LEFT) || ui::keyRep(KEY_A) || pad(GAMEPAD_BUTTON_LEFT_FACE_LEFT)) to = held - 2;
    if (ui::keyRep(KEY_UP) || ui::keyRep(KEY_W) || pad(GAMEPAD_BUTTON_LEFT_FACE_UP)) to = held % 2 ? held - 1 : held;
    if (ui::keyRep(KEY_DOWN) || ui::keyRep(KEY_S) || pad(GAMEPAD_BUTTON_LEFT_FACE_DOWN)) to = held % 2 ? held : held + 1;
    if (ui::keyRep(KEY_PAGE_DOWN) || pad(GAMEPAD_BUTTON_RIGHT_TRIGGER_1)) to = held + 4;
    if (ui::keyRep(KEY_PAGE_UP) || pad(GAMEPAD_BUTTON_LEFT_TRIGGER_1)) to = held - 4;
    static float wheelAcc = 0;
    wheelAcc += GetMouseWheelMove();
    if (std::fabs(wheelAcc) >= 1) {
        to = held + (wheelAcc > 0 ? -4 : 4);
        wheelAcc = 0;
    }
    int under = slotUnder(m);
    if (moved && under >= 0) to = under;  // point at a pocket to move it there
    if (to < 0) to = 0;
    if (to != held) moveTo(to);

    if (IsMouseButtonPressed(MOUSE_BUTTON_LEFT) || IsKeyPressed(KEY_ENTER) || IsKeyPressed(KEY_SPACE) || IsKeyPressed(KEY_Z) ||
        pad(GAMEPAD_BUTTON_RIGHT_FACE_DOWN))
        endMove(true);
    else if (IsKeyPressed(KEY_ESCAPE) || pad(GAMEPAD_BUTTON_RIGHT_FACE_RIGHT))
        endMove(false);
}

// Put it down: keep the new order (and remember it in your profile), or put everything back how it was.
void DiscCase::endMove(bool keep) {
    if (!keep) {
        std::string f = discs[held].folder;
        discs = before;
        for (int i = 0; i < (int)discs.size(); i++)
            if (discs[i].folder == f) held = i;
        moveTo(held);
    } else {
        std::vector<std::string> order;
        for (const Disc& d : discs) order.push_back(d.folder);
        profile::saveDiscOrder(order);
    }
    before.clear();
    for (float& l : lift) l = 0;
    lift[held] = 2.2f;  // it settles from where it was hovering
    held = -1;
    sound(keep ? 2 : 1);
    set(BROWSE);
}

// ---------- frame ----------
DiscCase::Result DiscCase::frame() {
    if (!(rack && state == BROWSE && searchFocused)) {
        while (GetCharPressed()) {}
    }
    float dt = std::min(GetFrameTime(), 0.05f);
    time += dt;
    auto pad = [](int b) { return IsGamepadAvailable(0) && IsGamepadButtonPressed(0, b); };
    Result result = NONE;

    switch (state) {
        case OPENING:
            if (rack) {
                lid = PI;
                if (time > 0.3f) set(BROWSE);
                break;
            }
            lid = time < 0 ? PI : ease((time - 0.35f) / 0.75f) * PI;
            if (time > 1.1f) { lid = PI; set(BROWSE); }
            break;
        case BROWSE: if (rack) rackInput(); else browseInput(); break;
        case LIFT:
            if (liftFreeze >= 0) time = liftFreeze;  // testing: hold this moment
            if (time > 0.75f && liftFreeze < 0) {
                set(HELD);
                static const auto fx = std::make_shared<const EffectDef>(fxPresets()[1].def);
                sparkle.spawn(fx, 14, {0, 2.7f, 1.8f}, 0.35f);
            }
            break;
        case HELD: {
            Vector2 m = ui::mouse(SCREEN_W, SCREEN_H);
            bool click = IsMouseButtonPressed(MOUSE_BUTTON_LEFT) && m.y >= 210;
            int which = click ? std::min(3, (int)m.x / 80) : -1;
            if (which == 0 || IsKeyPressed(KEY_ENTER) || IsKeyPressed(KEY_SPACE) || IsKeyPressed(KEY_Z) || pad(GAMEPAD_BUTTON_RIGHT_FACE_DOWN)) {
                after = PLAY;
                sound(2);
                set(INSERT);
            } else if (which == 1 || IsKeyPressed(KEY_E) || pad(GAMEPAD_BUTTON_RIGHT_FACE_LEFT)) {
                after = EDIT;
                sound(2);
                set(INSERT);
            } else if (which == 2 || IsKeyPressed(KEY_M) || pad(GAMEPAD_BUTTON_RIGHT_FACE_UP)) {
                if (rack) {  // the rack is A to Z, so moving happens in the case: open it at this disc's page
                    int d = held;
                    rackSel = rackPos[d];
                    setView(false);
                    held = d;
                    picked = discs[d].folder;
                    side = (d / 2) % 2;
                    row = d % 2;
                }
                before = discs;
                movePos = {};  // glides down from in front of you
                sound(1);
                set(MOVE);
            } else if (which == 3 || IsKeyPressed(KEY_ESCAPE) || pad(GAMEPAD_BUTTON_RIGHT_FACE_RIGHT)) {
                sound(1);
                set(BACK);
            }
            break;
        }
        case BACK:
            if (time > 0.5f) { held = -1; set(BROWSE); }
            break;
        case MOVE: moveInput(); break;
        case INSERT:
            if (time > 1.1f) result = after;
            break;
        case CLOSING:
            if (rack) {
                if (time > 0.4f) result = CLOSE;
                break;
            }
            lid = (1 - ease(time / 0.6f)) * PI;
            if (time > 0.75f) result = CLOSE;
            break;
    }

    // pages settle toward where they belong
    for (int i = 0; i < (int)angle.size(); i++) {
        if (i == dragLeaf) continue;
        float want = i < spread ? PI : 0, step = PI / 0.38f * dt;
        angle[i] = want > angle[i] ? std::min(want, angle[i] + step) : std::max(want, angle[i] - step);
    }
    for (int i = 0; i < slots(); i++) {
        float want = state == BROWSE && i == slotAt(side) && hasDisc(i) && !dragging ? 1.0f : 0.0f;
        if (state == MOVE) want = 0;
        lift[i] += (want - lift[i]) * std::min(1.0f, dt * 12);
    }
    for (int i = 0; i < (int)poke.size(); i++) {  // rack: the one you're on sticks out
        float want = 0;
        if (rack && !rackFiltered.empty() && rackSel >= 0 && rackSel < (int)rackFiltered.size() &&
            i == rackFiltered[rackSel] && (state == BROWSE || state == OPENING))
            want = 1;
        poke[i] += (want - poke[i]) * std::min(1.0f, dt * 14);
    }
    if (rack) {  // the camera follows the one you're on, gently
        int fn = (int)rackFiltered.size();
        float lo = -(std::max(1, fn) - 1) * RACK_P + 0.55f, hi = -0.55f;
        float y = -rackSel * RACK_P;
        if (y > rackAim + 0.5f) rackAim = y - 0.5f;
        if (y < rackAim - 0.5f) rackAim = y + 0.5f;
        rackAim = lo < hi ? Clamp(rackAim, lo, hi) : (lo + hi) / 2;
        rackCam += (rackAim - rackCam) * std::min(1.0f, dt * 8);
    }
    spin += dt * (state == INSERT ? 60 + time * 1500 : 60);
    sparkle.update(dt, nullptr);

    if (rack) { drawRackScene(); rackHud(); }
    else { drawScene(); drawHud(); }
    R->flush();
    return result;
}

// ---------- drawing ----------
void DiscCase::drawDisc(int i, Matrix m, float shine) {
    R->meshTex(&discMesh, m, WHITE, discs[i].tex);
    // the data side, facing the other way
    R->meshTex(&discMesh, MatrixMultiply(MatrixMultiply(MatrixRotateZ(PI), MatrixTranslate(0, -0.012f, 0)), m), WHITE, dataTex);
    if (shine > 0) {
        unsigned char s = (unsigned char)(255 * std::min(shine, 1.0f));
        // streaks stay put while the disc turns under them, like real light
        R->meshTex(&discMesh, MatrixMultiply(MatrixMultiply(MatrixRotateY(std::sin(GetTime() * 0.7 + i) * 0.5f), MatrixTranslate(0, 0.012f, 0)), m), Color{s, s, s, 255}, sheenTex, true);
    }
}

void DiscCase::drawScene() {
    R->camera = camera();
    if (backdrop) {
        backdrop();  // the hub's desk, CRT and lighting
    } else {
        R->clearColor = R->fogColor = ui::hex(0x0c0d12);
        R->fogNear = 7;
        R->fogFar = 14;
        R->ambient = 0.45f;
        R->lightDir = {-0.35f, -1, -0.5f};
        R->primCustom(Prim::Plane, {0, -0.12f, 0}, {16, 1, 16}, {0, 0, 0}, WHITE, tableTex);
    }

    // the two halves of the case
    float k = lid / PI;
    int n = spreads - 1;
    R->meshTex(&shellMesh, MatrixTranslate(0, 0, 0), WHITE, coverTex);
    Matrix top = MatrixMultiply(MatrixRotateZ(lid), MatrixTranslate(0, (1 - k) * (BASE_Y + n * LEAF_GAP + 0.14f) + std::sin(lid) * 0.2f, 0));
    R->meshTex(&shellMesh, top, WHITE, coverTex);
    R->prim(Prim::Cube, {0, 0.02f, 0}, {0.2f, 0.2f, 1.8f}, {0, 0, 0}, ui::hex(0x17181f), 0);
    // linings, so the insides look like sleeves too
    float inner = BASE_Y - LEAF_GAP * 0.5f - 0.02f;
    R->meshTex(&leafMesh, MatrixTranslate(0, inner, 0), WHITE, leafTex);
    Matrix lining = MatrixMultiply(MatrixRotateZ(lid), MatrixTranslate(0, k * inner + (1 - k) * (BASE_Y + n * LEAF_GAP + 0.02f), 0));
    R->meshTex(&leafMesh, lining, WHITE, leafTex);

    for (int j = 0; j < n; j++) {
        float a = std::min(angle[j], lid), f = a / PI;
        float right = BASE_Y + (n - 1 - j) * LEAF_GAP, left = BASE_Y + (j + 1) * LEAF_GAP;
        Matrix m = MatrixMultiply(MatrixRotateZ(a), MatrixTranslate(0, right + (left - right) * f + std::sin(a) * 0.06f, 0));
        R->meshTex(&leafMesh, m, WHITE, leafTex);
    }

    // stitching round every pocket on pages that can be seen, in the colour of whoever made the disc in it
    for (int s = 0; s < slots(); s++) {
        int f = s / 2;
        float a = pageAngle(f);
        bool moving = a > 0.02f && a < PI - 0.02f;
        bool near = std::abs(f / 2 - spread) <= 1 || std::abs((f + 1) / 2 - spread) <= 1;
        if (!near && !moving) continue;
        Color c = stitchColor(hasDisc(s) ? discs[s].creator : "");
        R->mesh(&stitchMesh, pageMatrix(f, 0.009f, 0, s % 2 ? SLOT_Z : -SLOT_Z), c, 0);
    }
    // discs on pages that can be seen
    for (int s = 0; s < slots(); s++) {
        if (!hasDisc(s) || s == held) continue;
        int f = s / 2;
        float a = pageAngle(f);
        bool moving = a > 0.02f && a < PI - 0.02f;
        bool near = std::abs(f / 2 - spread) <= 1 || std::abs((f + 1) / 2 - spread) <= 1;
        if (!near && !moving) continue;
        Matrix m = slotMatrix(s);
        bool peek = lift[s] > 0.02f;
        drawDisc(s, peek ? MatrixMultiply(MatrixRotateY(lift[s] * 0.12f * (float)std::sin(GetTime() * 2)), m) : m, 0.5f + lift[s] * 0.5f);
    }

    // clear plastic over the sleeves facing you (a disc sliding out is in front of it)
    for (int f = 0; f < faces(); f++) {
        bool flat = f / 2 == spread && (f % 2 ? pageAngle(f) < 0.02f : pageAngle(f) > PI - 0.02f);
        if (!flat) continue;
        Matrix m = MatrixMultiply(MatrixMultiply(MatrixTranslate(-PAGE_X, 0.03f, 0), MatrixRotateY(f % 2 ? 0 : PI)), pageMatrix(f, 0.014f, 0, 0));
        R->meshTex(&leafMesh, m, WHITE, filmTex, true);
    }

    // moving: it hovers over the pocket it would go in, gliding after it
    if (held >= 0 && state == MOVE) {
        Matrix h = liftedMatrix(held, 2.2f);
        Vector3 want{h.m12, h.m13, h.m14};
        if (movePos.x == 0 && movePos.y == 0 && movePos.z == 0) {  // just started: from in front of you
            Camera3D cam = camera();
            Vector3 fwd = Vector3Normalize(Vector3Subtract(cam.target, cam.position));
            movePos = Vector3Add(cam.position, Vector3Add(Vector3Scale(fwd, 3.7f), {0, 0.12f, 0}));
        }
        movePos = Vector3Lerp(movePos, want, std::min(1.0f, GetFrameTime() * 12));
        h.m12 = movePos.x;
        h.m13 = movePos.y + 0.04f * (float)std::sin(GetTime() * 3);
        h.m14 = movePos.z;
        drawDisc(held, MatrixMultiply(MatrixRotateY(0.15f * (float)std::sin(GetTime() * 2)), h), 1);
    }
    // the disc in your hand: slides out of the sleeve, then floats up to face you
    if (held >= 0 && state != MOVE) {
        Matrix from = slotMatrix(held);
        Vector3 p0{from.m12, from.m13, from.m14};
        Camera3D cam = camera();
        Vector3 fwd = Vector3Normalize(Vector3Subtract(cam.target, cam.position));
        Vector3 p1 = Vector3Add(cam.position, Vector3Add(Vector3Scale(fwd, 3.7f), {0, 0.12f, 0}));
        float t = state == LIFT ? ease(time / 0.75f) : state == BACK ? 1 - ease(time / 0.5f) : 1.0f;
        float slide = std::sin(std::min(t * 1.6f, 1.0f) * PI) * 0.5f;
        Vector3 p = Vector3Add(Vector3Lerp(p0, p1, t), {((held / 2) % 2 ? 1.0f : -1.0f) * slide, 0, 0});
        float tilt = std::atan2(-fwd.z, -fwd.y);  // from lying flat to facing the camera
        Matrix m = MatrixRotateY(state == LIFT || state == BACK ? t * 2 * PI : 0);
        if (state == INSERT) {
            m = MatrixRotateY(spin * DEG2RAD);
            p = Vector3Add(p, Vector3Scale(fwd, -ease(time / 1.1f) * 1.4f));
        }
        float wob = t * (state == INSERT ? 0.0f : 1.0f);
        m = MatrixMultiply(m, MatrixRotateX(tilt * t + wob * 0.16f * (float)std::sin(GetTime() * 1.7)));
        m = MatrixMultiply(m, MatrixRotateY(wob * 0.3f * (float)std::sin(GetTime() * 1.1)));
        drawDisc(held, MatrixMultiply(m, MatrixTranslate(p.x, p.y, p.z)), 1);
    }
    sparkle.draw(*R);
}

void DiscCase::drawHud() {
    auto label = [&](const std::string& s, int y, Color c) {
        drawTextOutlined(R, s, centerX(s), y, c);
    };
    Vector2 m = ui::mouse(SCREEN_W, SCREEN_H);
    auto viewButton = [&](const std::string& s) {  // top left: switch between the case and the rack
        bool hov = m.y < 18 && m.x < 78;
        R->rect(2, 2, 74, 14, hov ? ui::hex(0x3b4f7a) : ui::hex(0x1b1e29));
        R->rect(2, 2, 74, 1, hov ? ui::hex(0x78a8ff) : ui::hex(0x3a4054));
        R->rect(2, 15, 74, 1, ui::hex(0x101218));
        drawTextOutlined(R, s, 39 - ui::monoWidth(s) / 2, 3, hov ? WHITE : ui::hex(0xc4d0e4));
    };
    if (state == BROWSE) {
        if (!dragging) {
            Camera3D cam = camera();
            for (int s = spread * 4; s < spread * 4 + 4; s++) {
                if (!hasDisc(s) || !discs[s].isNew) continue;
                Matrix sm = slotMatrix(s);
                Vector3 corner = Vector3Transform({0.78f, 0.06f, -0.78f}, sm);
                Vector2 sc = GetWorldToScreenEx(corner, cam, SCREEN_W, SCREEN_H);
                int bx = (int)Clamp(sc.x, 22.0f, 298.0f);
                int by = (int)Clamp(sc.y, 26.0f, 198.0f);
                drawNewBadge90s(R, bx, by, GetTime(), false);
            }
        }
        int s = slotAt(side);
        R->rect(0, 0, 320, 18, Color{10, 12, 18, 215});
        R->rect(0, 18, 320, 1, ui::hex(0x363c50));
        label(discs.empty() ? "NO DISCS" : "CHOOSE A DISC", 3, ui::hex(0xffd646));
        viewButton("LIST VIEW");
        std::string page = std::to_string(spread + 1) + "/" + std::to_string(spreads);
        drawTextOutlined(R, page, 316 - ui::monoWidth(page), 3, ui::hex(0xb8c4da));
        R->rect(0, 205, 320, 1, ui::hex(0x363c50));
        R->rect(0, 206, 320, 34, Color{10, 12, 18, 220});
        if (hasDisc(s)) {
            std::string titleLine = discs[s].title;
            if (discs[s].simple) titleLine += " [SIMPLE]";
            if (discs[s].highscore) titleLine += " [HS]";
            label(titleLine, 209, WHITE);
            if (discs[s].isNew) {
                int nx = centerX(titleLine) + ui::monoWidth(titleLine) + 5;
                if (nx + 30 < 318) drawNewBadge90s(R, nx, 209, GetTime(), true);
            }
            label(discs[s].folder == current ? "(in the drive)  SPACE take out" : "SPACE take out   drag to flip   ESC back", 223, ui::hex(0xa4b2cc));
        } else {
            label("empty sleeve", 209, ui::hex(0x9aa8c2));
            label("drag, scroll or arrows to flip   ESC back", 223, ui::hex(0x78849b));
        }
        if (spread > 0) drawTextOutlined(R, "<", 6, 112, ui::hex(0xffd646));
        if (spread < spreads - 1) drawTextOutlined(R, ">", 307, 112, ui::hex(0xffd646));
    } else if (state == HELD) {
        R->rect(0, 0, 320, 18, Color{0, 0, 0, 170});
        std::string heldTitle = discs[held].title;
        if (discs[held].simple) heldTitle += " [SIMPLE]";
        if (discs[held].highscore) heldTitle += " [HS]";
        label(heldTitle, 3, ui::hex(0xffd040));
        const char* opt[4] = {"PLAY", "EDIT", "MOVE", "PUT BACK"};
        for (int i = 0; i < 4; i++) {
            bool hov = m.y >= 210 && m.x >= i * 80 && m.x < (i + 1) * 80;
            R->rect(i * 80 + 2, 212, 76, 22, hov ? ui::hex(i == 0 ? 0x2f8f57 : 0x34446a) : Color{0, 0, 0, 190});
            R->text(opt[i], i * 80 + 40 - ui::monoWidth(opt[i]) / 2, 217, hov || i == 0 ? WHITE : ui::hex(0xc0cbdc));
        }
    } else if (state == MOVE) {
        R->rect(0, 0, 320, 18, Color{0, 0, 0, 170});
        label("MOVE " + discs[held].title, 3, ui::hex(0xffd040));
        std::string page = std::to_string(spread + 1) + "/" + std::to_string(spreads);
        R->text(page, 316 - ui::monoWidth(page), 3, ui::hex(0x8b9bb4));
        R->rect(0, 206, 320, 34, Color{0, 0, 0, 170});
        label("arrows / point to move it", 209, WHITE);
        label("SPACE or click: put it here   ESC cancel", 223, ui::hex(0x8b9bb4));
        if (spread > 0) R->text("<", 6, 112, ui::hex(0xffd040));
        if (spread < spreads - 1) R->text(">", 307, 112, ui::hex(0xffd040));
    } else if (state == INSERT) {
        float k = Clamp((time - 0.55f) / 0.5f, 0, 1);
        R->rect(0, 0, 320, 240, Color{0, 0, 0, (unsigned char)(255 * k)});
    }
    if (state == OPENING && !backdrop && time >= 0 && time < 0.25f) R->rect(0, 0, 320, 240, Color{0, 0, 0, (unsigned char)(255 * (1 - time / 0.25f))});
    if (state == CLOSING && time > 0.5f) R->rect(0, 0, 320, 240, Color{0, 0, 0, (unsigned char)(255 * Clamp((time - 0.5f) / 0.25f, 0, 1))});
}

// ---------- the rack (list view) ----------
void DiscCase::sortRack() {
    int n = (int)discs.size();
    rackOrder.resize(n);
    for (int i = 0; i < n; i++) rackOrder[i] = i;
    auto key = [&](int i) {
        std::string k = discs[i].title + '' + discs[i].folder;
        for (char& c : k) c = (char)std::tolower((unsigned char)c);
        return k;
    };
    std::stable_sort(rackOrder.begin(), rackOrder.end(), [&](int a, int b) { return key(a) < key(b); });
    rebuildRackFilter();
}

void DiscCase::rebuildRackFilter() {
    int n = (int)discs.size();
    std::string q = searchQuery;
    for (char& c : q) c = (char)std::tolower((unsigned char)c);
    rackFiltered.clear();
    rackPos.assign(n, -1);
    for (int idx : rackOrder) {
        if (!q.empty()) {
            std::string hay = discs[idx].title + " " + discs[idx].folder;
            for (char& c : hay) c = (char)std::tolower((unsigned char)c);
            if (hay.find(q) == std::string::npos) continue;
        }
        rackPos[idx] = (int)rackFiltered.size();
        rackFiltered.push_back(idx);
    }
    int fn = (int)rackFiltered.size();
    if (fn == 0) {
        rackSel = 0;
        rackAim = 0;
    } else {
        rackSel = std::max(0, std::min(rackSel, fn - 1));
        rackAim = -rackSel * RACK_P;
    }
}

void DiscCase::setView(bool toRack) {
    if (toRack == rack) return;
    sound(0);
    if (toRack) {
        searchQuery.clear();
        searchFocused = false;
        sortRack();
        int s = slotAt(side);
        int clamped = std::max(0, std::min(s, (int)discs.size() - 1));
        rackSel = (discs.empty() || rackPos[clamped] < 0) ? 0 : rackPos[clamped];
        rackCam = rackAim = -rackSel * RACK_P;
        for (float& p : poke) p = 0;
    } else {  // back to the case, open at the page with the disc you were on
        searchFocused = false;
        int d = rackFiltered.empty() ? 0 : rackFiltered[std::max(0, std::min(rackSel, (int)rackFiltered.size() - 1))];
        spread = d / 4;
        side = (d / 2) % 2;
        row = d % 2;
        for (int i = 0; i < (int)angle.size(); i++) angle[i] = i < spread ? PI : 0;
        lid = PI;
    }
    rack = lastRack = toRack;
    held = -1;
    pressing = dragging = false;
    dragLeaf = -1;
    set(BROWSE);
}

// how far into holding a case you are: 0 browsing .. 1 holding it up
static float holdAmount(int state, float time, int held) {
    if (held < 0) return 0;
    if (state == 2) return ease(time / 0.75f);       // LIFT
    if (state == 3 || state == 5) return 1;          // HELD, INSERT
    if (state == 4) return 1 - ease(time / 0.5f);    // BACK
    return 0;
}

Camera3D DiscCase::rackCamera() const {
    Camera3D c{};
    float k = holdAmount(state, time, held);  // holding one: step back from the rack to look at it
    // straight on, so every spine runs level and its title fits inside it; just a touch above for depth
    c.target = {0, rackCam - 0.02f, -0.35f};
    c.position = {k * 0.3f, rackCam + 0.14f, 2.2f + k * 1.3f};  // a little above and to the right, so the cases have depth
    c.up = {0, 1, 0};
    c.fovy = 40;
    c.projection = CAMERA_PERSPECTIVE;
    return c;
}

// Case space: the cover faces +z, the spine runs down the left edge (x = -CASE_W / 2). In the rack the case
// lies on its back with the spine towards you: case x -> -z, case y -> -x, case z (the cover) -> +y.
Matrix DiscCase::rackMatrix(int i) const {
    Matrix m = MatrixIdentity();
    m.m0 = 0; m.m1 = 0; m.m2 = -1;
    m.m4 = -1; m.m5 = 0; m.m6 = 0;
    m.m8 = 0; m.m9 = 1; m.m10 = 0;
    float out = i < (int)poke.size() ? poke[i] : 0;
    m.m12 = 0;
    m.m13 = -(i < (int)rackPos.size() ? rackPos[i] : i) * RACK_P;
    m.m14 = -CASE_W / 2 + 0.03f + out * 0.28f;
    return m;
}

Matrix DiscCase::presentMatrix() const {
    Camera3D c = rackCamera();
    Vector3 fwd = Vector3Normalize(Vector3Subtract(c.target, c.position));
    Vector3 z = Vector3Negate(fwd), x = Vector3Normalize(Vector3CrossProduct({0, 1, 0}, z)), y = Vector3CrossProduct(z, x);
    // held up in front of you, a bit to the right so the open lid swings into view on the left
    Vector3 p = Vector3Add(c.position, Vector3Add(Vector3Scale(fwd, 3.2f), Vector3Add(Vector3Scale(x, 0.8f), Vector3Scale(y, 0.02f))));
    Matrix m = MatrixIdentity();
    m.m0 = x.x; m.m1 = x.y; m.m2 = x.z;
    m.m4 = y.x; m.m5 = y.y; m.m6 = y.z;
    m.m8 = z.x; m.m9 = z.y; m.m10 = z.z;
    m.m12 = p.x; m.m13 = p.y; m.m14 = p.z;
    return m;
}

Matrix DiscCase::heldCaseMatrix(float t) const {
    // slides out of the rack first, then lifts and turns to face you
    Matrix a = rackMatrix(held);
    float out = ease(std::min(1.0f, t * 2.5f));
    a.m14 += out * 0.7f;
    float k = ease((t - 0.3f) / 0.7f);
    Matrix b = presentMatrix();
    Quaternion qa = QuaternionFromMatrix(a), qb = QuaternionFromMatrix(b);
    Matrix m = QuaternionToMatrix(QuaternionSlerp(qa, qb, k));
    Vector3 pa{a.m12, a.m13, a.m14}, pb{b.m12, b.m13, b.m14};
    Vector3 p = Vector3Lerp(pa, pb, k);
    p.y += std::sin(k * PI) * 0.15f;  // a little arc
    m.m12 = p.x; m.m13 = p.y; m.m14 = p.z;
    return m;
}

int DiscCase::caseUnder(Vector2 m) const {
    if (m.y <= 18 || m.y >= 205) return -1;
    Ray ray = GetScreenToWorldRayEx(m, rackCamera(), SCREEN_W, SCREEN_H);
    int best = -1;
    float bestD = 1e9f;
    for (int i = 0; i < (int)rackFiltered.size(); i++) {
        float y = -i * RACK_P;
        if (std::fabs(y - rackCam) > 1.4f) continue;
        Matrix r = rackMatrix(rackFiltered[i]);
        BoundingBox bb{{-CASE_H / 2, y - RACK_P / 2, r.m14 - CASE_W / 2}, {CASE_H / 2, y + RACK_P / 2, r.m14 + CASE_W / 2}};
        RayCollision hit = GetRayCollisionBox(ray, bb);
        if (hit.hit && hit.distance < bestD) { bestD = hit.distance; best = i; }
    }
    return best;
}

void DiscCase::rackInput() {
    Vector2 m = ui::mouse(SCREEN_W, SCREEN_H);
    bool moved = Vector2Distance(GetMousePosition(), lastMouse) > 1;
    lastMouse = GetMousePosition();
    auto pad = [](int b) { return IsGamepadAvailable(0) && IsGamepadButtonPressed(0, b); };
    int n = (int)rackFiltered.size();

    if (IsKeyPressed(KEY_TAB) || (IsMouseButtonPressed(MOUSE_BUTTON_LEFT) && m.y < 18 && m.x < 78)) {
        searchFocused = false;
        setView(false);
        return;
    }

    bool inSearch = (m.y < 18 && m.x >= 192 && m.x <= 318);
    if (IsMouseButtonPressed(MOUSE_BUTTON_LEFT)) {
        if (inSearch) {
            if (!searchQuery.empty() && m.x >= 303) {
                searchQuery.clear();
                rebuildRackFilter();
                n = (int)rackFiltered.size();
            }
            searchFocused = true;
            return;
        } else {
            searchFocused = false;
        }
    }
    if (!searchFocused && (IsKeyPressed(KEY_SLASH) || (ui::modDown() && IsKeyPressed(KEY_F)))) {
        searchFocused = true;
        while (GetCharPressed()) {}
        return;
    }

    if (searchFocused) {
        bool changed = false;
        int ch = 0;
        while ((ch = GetCharPressed()) != 0) {
            if (ch >= 32 && ch <= 126 && searchQuery.size() < 14) {
                searchQuery.push_back((char)ch);
                changed = true;
            }
        }
        if (ui::keyRep(KEY_BACKSPACE) && !searchQuery.empty()) {
            searchQuery.pop_back();
            changed = true;
        }
        if (changed) {
            rebuildRackFilter();
            n = (int)rackFiltered.size();
        }
        if (IsKeyPressed(KEY_ESCAPE)) {
            if (!searchQuery.empty()) {
                searchQuery.clear();
                rebuildRackFilter();
            } else {
                searchFocused = false;
            }
            return;
        }
    }

    int was = rackSel;
    if (ui::keyRep(KEY_UP) || (!searchFocused && ui::keyRep(KEY_W)) || pad(GAMEPAD_BUTTON_LEFT_FACE_UP)) rackSel--;
    if (ui::keyRep(KEY_DOWN) || (!searchFocused && ui::keyRep(KEY_S)) || pad(GAMEPAD_BUTTON_LEFT_FACE_DOWN)) rackSel++;
    if (ui::keyRep(KEY_PAGE_UP) || pad(GAMEPAD_BUTTON_LEFT_TRIGGER_1)) rackSel -= 8;
    if (ui::keyRep(KEY_PAGE_DOWN) || pad(GAMEPAD_BUTTON_RIGHT_TRIGGER_1)) rackSel += 8;
    if (IsKeyPressed(KEY_HOME)) rackSel = 0;
    if (IsKeyPressed(KEY_END)) rackSel = n - 1;
    float wheel = GetMouseWheelMove();  // the wheel scrolls the rack; the mouse picks
    if (wheel != 0 && n > 0) {
        rackAim += wheel * RACK_P * 2;  // wheel up goes up the rack
        float lo = -(n - 1) * RACK_P + 0.55f, hi = -0.55f;
        rackAim = lo < hi ? Clamp(rackAim, lo, hi) : (lo + hi) / 2;
        int top = (int)std::ceil((-rackAim - 0.5f) / RACK_P), bottom = (int)((-rackAim + 0.5f) / RACK_P);
        rackSel = std::max(top, std::min(bottom, rackSel));
    }
    int under = caseUnder(m);
    if ((moved || wheel != 0) && under >= 0) rackSel = under;
    rackSel = n ? std::max(0, std::min(rackSel, n - 1)) : 0;
    if (rackSel != was) {  // a soft clack, case on case
        SoundDef sd;
        sd.wave = W_NOISE; sd.vol = 0.18f; sd.attack = 0; sd.decay = 0.05f; sd.sustain = 0; sd.cutoff = 0.5f;
        audio::play(std::make_shared<const std::vector<float>>(sd.renderSingle(70, 0.06f)), false);
    }
    bool click = IsMouseButtonPressed(MOUSE_BUTTON_LEFT) && under >= 0;
    bool confirmKey = IsKeyPressed(KEY_ENTER) || (!searchFocused && (IsKeyPressed(KEY_SPACE) || IsKeyPressed(KEY_Z))) || pad(GAMEPAD_BUTTON_RIGHT_FACE_DOWN);
    if (n && (click || confirmKey)) {
        if (click) rackSel = under;
        searchFocused = false;
        pick(rackFiltered[rackSel]);
        return;
    }
    if (!searchFocused && (IsKeyPressed(KEY_ESCAPE) || IsKeyPressed(KEY_F9) || pad(GAMEPAD_BUTTON_RIGHT_FACE_RIGHT))) {
        sound(3);
        set(CLOSING);
    }
}

void DiscCase::box(Matrix m, Vector3 size, Vector3 at, Color c, Texture2D* t, bool glow) {
    Matrix x = MatrixMultiply(MatrixMultiply(MatrixScale(size.x, size.y, size.z), MatrixTranslate(at.x, at.y, at.z)), m);
    if (t) R->meshTex(&boxMesh, x, c, *t, glow);
    else R->mesh(&boxMesh, x, c, 0);
}

// A jewel case in case space (see rackMatrix): a smoky black tray, the disc in it, a clear lid hinged on the
// spine with the label's art behind it as the booklet. lidOpen: 0 shut .. 1 open.
void DiscCase::drawCase(int i, Matrix m, float lidOpen, bool disc) {
    const float W = CASE_W, H = CASE_H, T = CASE_T;
    const float in = 0.03f;  // everything but the spine starts just in from it, so nothing shares its face
    box(m, {W - in, H, T * 0.45f}, {in / 2, 0, -T * 0.275f}, ui::hex(0x16171c));       // the tray
    box(m, {0.02f, H, T}, {-W / 2 + 0.01f, 0, 0}, WHITE, &discs[i].spine);               // the spine (the hinge side)
    box(m, {W - in, 0.02f, T * 0.45f}, {in / 2, H / 2 - 0.01f, -T * 0.275f}, ui::hex(0x0e0f12));  // edges
    box(m, {W - in, 0.02f, T * 0.45f}, {in / 2, -H / 2 + 0.01f, -T * 0.275f}, ui::hex(0x0e0f12));
    if (disc) {
        Matrix d = MatrixMultiply(MatrixMultiply(MatrixRotateX(PI / 2), MatrixScale(0.56f, 0.56f, 0.56f)),
                                  MatrixMultiply(MatrixTranslate(0.06f, 0, -T * 0.04f), m));
        drawDisc(i, d, 0.7f);
    }
    if (lidOpen < 0) {  // on the shelf: only the spine and the edges show, so just a dark lid
        box(m, {W - in, H * 0.98f, T * 0.5f}, {in / 2, 0, T * 0.25f}, ui::hex(0x22242c));
        return;
    }
    // the lid turns on the spine: open, it swings out towards you and round to the left
    float a = -ease(lidOpen) * 2.5f;
    Matrix lid = MatrixMultiply(MatrixMultiply(MatrixRotateY(a), MatrixTranslate(-W / 2, 0, 0)), m);
    box(lid, {W * 0.84f, H * 0.96f, 0.006f}, {W / 2 + 0.06f, 0, T * 0.12f}, WHITE, &discs[i].tex);  // the booklet
    box(lid, {W - 0.02f, H, T * 0.5f}, {W / 2, 0, T * 0.25f}, ui::hex(0x3a3e48), &filmTex, true);  // clear plastic
}

void DiscCase::drawRackScene() {
    R->wobble = 0.0f;
    R->warp = 0.0f;
    R->camera = rackCamera();
    R->clearColor = R->fogColor = ui::hex(0x11131b);
    float hk = holdAmount(state, time, held);  // holding one: the rack goes dim behind it
    R->fogNear = 4.2f - hk * 1.4f;
    R->fogFar = 9.5f - hk * 4.6f;
    R->ambient = 0.58f;
    R->lightDir = {0.35f, -0.65f, -0.65f};
    int fn = (int)rackFiltered.size();
    int shelfSlots = std::max(fn, 1);
    float top = 0.4f, bottom = -(shelfSlots - 1) * RACK_P - 0.4f, mid = (top + bottom) / 2, tall = top - bottom;
    Matrix I = MatrixIdentity();
    box(I, {8, 30, 0.1f}, {0, mid, -CASE_W - 0.3f}, WHITE, &wallTex);                                       // the wall
    box(I, {0.06f, tall, CASE_W + 0.04f}, {-CASE_H / 2 - 0.05f, mid, -CASE_W / 2 + 0.02f}, WHITE, &woodTex);  // sides
    box(I, {0.06f, tall, CASE_W + 0.04f}, {CASE_H / 2 + 0.05f, mid, -CASE_W / 2 + 0.02f}, WHITE, &woodTex);
    box(I, {CASE_H + 0.16f, tall, 0.03f}, {0, mid, -CASE_W - 0.01f}, ui::hex(0x1c1e2a), &woodTex);           // back
    box(I, {CASE_H + 0.16f, 0.06f, CASE_W + 0.04f}, {0, top + 0.03f, -CASE_W / 2 + 0.02f}, WHITE, &woodTex);  // top, bottom
    box(I, {CASE_H + 0.16f, 0.06f, CASE_W + 0.04f}, {0, bottom - 0.03f, -CASE_W / 2 + 0.02f}, WHITE, &woodTex);
    for (int slot = 0; slot < fn; slot++) {
        int i = rackFiltered[slot];
        if (std::fabs(-slot * RACK_P - rackCam) > 1.6f) continue;
        if (i == held && state != MOVE) continue;
        drawCase(i, rackMatrix(i), -1, false);
    }
    float hold = holdAmount(state, time, held);
    if (hold < 0.05f) {
        Camera3D cam = rackCamera();
        auto spineAt = [&](int i, Vector2& a, Vector2& b) {
            Matrix m = rackMatrix(i);
            a = GetWorldToScreenEx(Vector3Transform({-CASE_W / 2, CASE_H / 2, 0}, m), cam, SCREEN_W, SCREEN_H);
            b = GetWorldToScreenEx(Vector3Transform({-CASE_W / 2, -CASE_H / 2, 0}, m), cam, SCREEN_W, SCREEN_H);
        };
        float pokedY = -1000;
        for (int slot = 0; slot < fn; slot++) {
            int i = rackFiltered[slot];
            if (poke[i] > 0.3f) {
                Vector2 a, b;
                spineAt(i, a, b);
                pokedY = (a.y + b.y) / 2;
            }
        }
        for (int slot = 0; slot < fn; slot++) {
            int i = rackFiltered[slot];
            if (std::fabs(-slot * RACK_P - rackCam) > 1.2f) continue;
            Vector2 a, b;
            spineAt(i, a, b);
            float cx = (a.x + b.x) / 2, cy = (a.y + b.y) / 2;
            if (cy < 24 || cy > 199) continue;
            if (poke[i] <= 0.3f && std::fabs(cy - pokedY) < 12) continue;
            bool sel = (slot == rackSel);
            if (sel) {
                int lx = (int)std::min(a.x, b.x), rx = (int)std::max(a.x, b.x);
                int ty = (int)std::lround(cy - 8);
                R->rect(lx, ty, rx - lx, 1, ui::hex(0xffd646));
                R->rect(lx, ty + 16, rx - lx, 1, ui::hex(0xffd646));
            }
            int room = (int)(std::fabs(b.x - a.x) - (discs[i].isNew ? 68 : 42)) / ui::CW;
            std::string t = discs[i].title;
            if ((int)t.size() > room) t = t.substr(0, std::max(0, room - 1)) + ".";
            Color ink = sel ? WHITE : ui::hex(0xdce2f0);
            int x = (int)std::lround(cx - ui::monoWidth(t) / 2.0f), y = (int)std::lround(cy - TEXT_MID);
            drawTextOutlined(R, t, x, y, ink, Color{0, 0, 0, 235});
            if (discs[i].isNew) {
                int rx = (int)std::max(a.x, b.x) - 34;
                drawNewBadge90s(R, rx, (int)std::lround(cy - 4), GetTime(), true);
            }
        }
    }
    if (held >= 0 && state != MOVE) {
        float t = state == LIFT ? Clamp(time / 0.75f, 0, 1) : state == BACK ? 1 - Clamp(time / 0.5f, 0, 1) : 1.0f;
        Matrix cm = heldCaseMatrix(t);
        float open = state == LIFT ? Clamp((time - 0.45f) / 0.3f, 0, 1) : state == BACK ? 1 - Clamp(time / 0.25f, 0, 1) : 1.0f;
        drawCase(held, cm, open, state != INSERT);
        if (state == INSERT) {
            Matrix d = MatrixMultiply(MatrixRotateY(spin * DEG2RAD), MatrixRotateX(PI / 2));
            d = MatrixMultiply(MatrixMultiply(d, MatrixScale(0.56f, 0.56f, 0.56f)),
                               MatrixMultiply(MatrixTranslate(0.06f, 0, ease(time / 1.1f) * 1.6f), cm));
            drawDisc(held, d, 1);
        }
    }
    sparkle.draw(*R);
}

void DiscCase::rackHud() {
    auto label = [&](const std::string& s, int y, Color c) {
        drawTextOutlined(R, s, centerX(s), y, c);
    };
    Vector2 m = ui::mouse(SCREEN_W, SCREEN_H);
    int n = (int)rackFiltered.size();
    if (state == BROWSE || state == OPENING || state == CLOSING) {
        R->rect(0, 0, 320, 18, Color{10, 12, 18, 225});
        R->rect(0, 18, 320, 1, ui::hex(0x363c50));
        bool hov = m.y < 18 && m.x < 78;
        R->rect(2, 2, 74, 14, hov ? ui::hex(0x3b4f7a) : ui::hex(0x1b1e29));
        R->rect(2, 2, 74, 1, hov ? ui::hex(0x78a8ff) : ui::hex(0x3a4054));
        drawTextOutlined(R, "CASE VIEW", 39 - ui::monoWidth("CASE VIEW") / 2, 3, hov ? WHITE : ui::hex(0xc4d0e4));

        std::string hdr = n ? (std::to_string(rackSel + 1) + "/" + std::to_string(n)) : "0 MATCHES";
        drawTextOutlined(R, hdr, 134 - ui::monoWidth(hdr) / 2, 3, n ? ui::hex(0xffd646) : ui::hex(0xff6b7a));

        bool sHov = m.y < 18 && m.x >= 192 && m.x <= 318;
        Color sBorder = searchFocused ? ui::hex(0x4de6ff) : (sHov ? ui::hex(0x7b8bb0) : ui::hex(0x3c435a));
        R->rect(192, 2, 126, 14, sBorder);
        R->rect(193, 3, 124, 12, searchFocused ? ui::hex(0x121828) : ui::hex(0x161924));
        if (searchQuery.empty() && !searchFocused) {
            R->text("SEARCH...", 197, 3, ui::hex(0x6e7b96));
        } else {
            std::string shown = searchQuery;
            if (shown.size() > 14) shown = shown.substr(shown.size() - 14);
            R->text(shown, 197, 3, WHITE);
            if (searchFocused && ((int)(GetTime() * 2.5) % 2 == 0)) {
                int cx = 197 + ui::monoWidth(shown);
                if (cx < 302) R->rect(cx, 4, 2, 9, ui::hex(0x4de6ff));
            }
            if (!searchQuery.empty()) {
                bool xHov = sHov && m.x >= 303;
                R->rect(304, 3, 13, 12, xHov ? ui::hex(0x5a2432) : ui::hex(0x232736));
                R->text("x", 307, 3, xHov ? WHITE : ui::hex(0xb8c4da));
            }
        }

        if (n == 0) {
            R->rect(74, 98, 172, 28, Color{12, 14, 22, 220});
            R->rect(74, 98, 172, 1, ui::hex(0x3c435a));
            label("NO MATCHING GAMES", 106, ui::hex(0xff8a96));
        }

        R->rect(0, 205, 320, 1, ui::hex(0x363c50));
        R->rect(0, 206, 320, 34, Color{10, 12, 18, 225});
        if (n) {
            const Disc& d = discs[rackFiltered[rackSel]];
            std::string t = d.title;
            if (d.simple) t += " [SIMPLE]";
            if (d.highscore) t += " [HS]";
            label(t, 209, WHITE);
            if (d.isNew) {
                int nx = centerX(t) + ui::monoWidth(t) + 5;
                if (nx + 30 < 318) drawNewBadge90s(R, nx, 209, GetTime(), true);
            }
            label(d.folder == current ? "(in the drive)  ENTER take out" : "ENTER take out  / search  TAB case", 223, ui::hex(0xa4b2cc));
        } else {
            label("ESC clear search   TAB case view", 216, ui::hex(0xa4b2cc));
        }
        if (n > 1) {
            R->rect(313, 24, 3, 174, Color{255, 255, 255, 24});
            R->rect(312, 24 + (int)(166.0f * rackSel / (n - 1)), 5, 8, ui::hex(0xffd646));
        }
    } else {
        drawHud();
    }
    if (state == OPENING && time < 0.3f) R->rect(0, 0, 320, 240, Color{0, 0, 0, (unsigned char)(255 * (1 - time / 0.3f))});
    if (state == CLOSING) R->rect(0, 0, 320, 240, Color{0, 0, 0, (unsigned char)(255 * Clamp(time / 0.4f, 0, 1))});
}
