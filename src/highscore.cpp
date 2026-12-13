#include "highscore.h"
#include "audio.h"
#include "boot.h"
#include "disc_case.h"
#include "raymath.h"
#include "renderer.h"
#include "sound.h"
#include "ui.h"
#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <filesystem>
#include <fstream>
#include <functional>
#include <sstream>

namespace {
constexpr int ART = 128;
constexpr int CRT_W = 160;
constexpr int CRT_H = 120;
constexpr float PAGE_X = 1.34f;
constexpr float SHELL_R = 1.36f, SHELL_H = 2.56f;
constexpr float ZOOM_WALLET_TIME = 0.75f;  // the camera's glide from the desk to over the wallet
// Where the wallet rests on the desk (with the mouse on it, minus the lift): scale, turn, spot.
constexpr float WALLET_SCALE = 0.76f, WALLET_YAW = 11.0f;
constexpr Vector3 WALLET_AT{-1.68f, 0.08f, 0.35f};

float ease(float t) { t = Clamp(t, 0.0f, 1.0f); return t * t * (3.0f - 2.0f * t); }
float easeOutBack(float t) {
    t = Clamp(t, 0.0f, 1.0f) - 1.0f;
    return 1.0f + t * t * (2.5f * t + 1.5f);
}

Color modeColor(ChallengeType t) {
    switch (t) {
        case ChallengeType::DAILY: return ui::hex(0xffc838);      // warm arcade gold
        case ChallengeType::MIX: return ui::hex(0x38f29c);        // electric green/cyan
        case ChallengeType::QUICK: return ui::hex(0xff5a3c);      // hot blitz orange-red
        case ChallengeType::ENDURANCE: return ui::hex(0xc85aff);  // neon violet
        case ChallengeType::SIMPLE: return ui::hex(0x46c8ff);     // crisp sky cyan-blue
        default: return ui::hex(0x38f29c);
    }
}

Color lerpColor(Color a, Color b, float k) {
    k = Clamp(k, 0.0f, 1.0f);
    return Color{
        (unsigned char)(a.r + (b.r - a.r) * k),
        (unsigned char)(a.g + (b.g - a.g) * k),
        (unsigned char)(a.b + (b.b - a.b) * k),
        255
    };
}

Color scaleCol(Color c, float s, unsigned char a = 255) {
    return Color{
        (unsigned char)Clamp(c.r * s, 0.0f, 255.0f),
        (unsigned char)Clamp(c.g * s, 0.0f, 255.0f),
        (unsigned char)Clamp(c.b * s, 0.0f, 255.0f),
        a
    };
}

struct Builder {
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

std::vector<Vector2> walletOutline(float r, float h, float cr) {
    std::vector<Vector2> o{{0.03f, h}, {0.03f, -h}};
    auto corner = [&](float cx, float cz, float a0) {
        for (int i = 0; i <= 5; i++) {
            float a = (a0 + 90.0f * i / 5) * DEG2RAD;
            o.push_back({cx + std::cos(a) * cr, cz + std::sin(a) * cr});
        }
    };
    corner(PAGE_X + r - cr, -h + cr, -90);
    corner(PAGE_X + r - cr, h - cr, 0);
    return o;
}

void fillWalletFace(Builder& b, const std::vector<Vector2>& o, float y, float ny, float r, float h) {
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

Texture2D finishTex(RenderTexture2D rt) {
    Image img = LoadImageFromTexture(rt.texture);
    ImageFlipVertical(&img);
    Texture2D t = LoadTextureFromImage(img);
    UnloadImage(img);
    UnloadRenderTexture(rt);
    SetTextureFilter(t, TEXTURE_FILTER_POINT);
    SetTextureWrap(t, TEXTURE_WRAP_REPEAT);
    return t;
}

Texture2D paintTex(int w, int h, const std::function<void()>& draw) {
    RenderTexture2D rt = LoadRenderTexture(w, h);
    BeginTextureMode(rt);
    ClearBackground(BLACK);
    draw();
    EndTextureMode();
    return finishTex(rt);
}

uint32_t fnv1a(const std::string& s) {
    uint32_t h = 2166136261u;
    for (unsigned char c : s) h = (h ^ c) * 16777619u;
    h ^= h >> 13;
    h *= 0x5bd1e995u;
    h ^= h >> 15;
    return h;
}

uint32_t xorshift32(uint32_t& state) {
    if (state == 0) state = 0x6d2b79f5u;
    state ^= state << 13;
    state ^= state >> 17;
    state ^= state << 5;
    return state;
}

std::string todayDateStr() {
    std::time_t now = std::time(nullptr);
    std::tm tmBuf{};
#ifdef _WIN32
    localtime_s(&tmBuf, &now);
#else
    localtime_r(&now, &tmBuf);
#endif
    char buf[32];
    std::snprintf(buf, sizeof(buf), "%04d-%02d-%02d", tmBuf.tm_year + 1900, tmBuf.tm_mon + 1, tmBuf.tm_mday);
    return buf;
}

std::string todayShortLabel() {
    static const char* MON[12] = {"JAN","FEB","MAR","APR","MAY","JUN","JUL","AUG","SEP","OCT","NOV","DEC"};
    std::time_t now = std::time(nullptr);
    std::tm tmBuf{};
#ifdef _WIN32
    localtime_s(&tmBuf, &now);
#else
    localtime_r(&now, &tmBuf);
#endif
    char buf[16];
    std::snprintf(buf, sizeof(buf), "%s %02d", MON[tmBuf.tm_mon % 12], tmBuf.tm_mday);
    return buf;
}

std::string todaySeedCode() {
    std::time_t now = std::time(nullptr);
    std::tm tmBuf{};
#ifdef _WIN32
    localtime_s(&tmBuf, &now);
#else
    localtime_r(&now, &tmBuf);
#endif
    char buf[16];
    std::snprintf(buf, sizeof(buf), "%04d%02d%02d", tmBuf.tm_year + 1900, tmBuf.tm_mon + 1, tmBuf.tm_mday);
    return buf;
}

std::string rollRandomSeed() {
    static const char* ALPH = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
    static uint32_t rng = 0;
    if (rng == 0) rng = (uint32_t)std::time(nullptr) ^ (uint32_t)(GetTime() * 100000.0) ^ 0x9e3779b9u;
    std::string out;
    for (int i = 0; i < 6; i++) out += ALPH[xorshift32(rng) % 32];
    return out;
}

std::string formatScore(int n) {
    std::string s = std::to_string(std::max(0, n));
    std::string out;
    int cnt = 0;
    for (int i = (int)s.size() - 1; i >= 0; i--) {
        if (cnt > 0 && cnt % 3 == 0) out += ',';
        out += s[i];
        cnt++;
    }
    std::reverse(out.begin(), out.end());
    return out;
}

std::string fitText(const std::string& s, size_t maxChars) {
    if (s.size() <= maxChars) return s;
    if (maxChars <= 1) return s.substr(0, maxChars);
    return s.substr(0, maxChars - 1) + ".";
}

std::string sanitizeField(std::string s) {
    for (char& c : s) {
        if (c == '\t' || c == '\r' || c == '\n') c = ' ';
    }
    return s;
}

std::filesystem::path leaderboardPath() {
    std::error_code ec;
    // Prefer highscores.txt right in the PYX project/app folder (next to PYX.exe and discs/)
    // so it is the clear, shared source of high scores across runs.
    std::filesystem::path exeDir = GetApplicationDirectory();
    if (!exeDir.empty()) {
        if (std::filesystem::is_directory(exeDir / "discs", ec)) {
            return exeDir / "highscores.txt";
        }
        if (std::filesystem::is_directory(exeDir / ".." / "discs", ec)) {
            return std::filesystem::weakly_canonical(exeDir / "..", ec) / "highscores.txt";
        }
    }
    if (std::filesystem::is_directory("../baseball", ec)) {
        return std::filesystem::weakly_canonical("../..", ec) / "highscores.txt";
    }
    const char* home = std::getenv("HOME");
    if (!home) home = std::getenv("USERPROFILE");
    if (!home) return "highscores.txt";
    return std::filesystem::path(home) / "Documents" / "PYX" / "highscores.txt";
}

constexpr const char* FIXED_LINEUP[3] = {
    "baseball",
    "beardtrimmer",
    "spotodd",
};

int centerX(const std::string& s) { return 160 - ui::monoWidth(s) / 2; }

bool hitRect(Vector2 m, int x, int y, int w, int h) {
    return m.x >= x && m.x < x + w && m.y >= y && m.y < y + h;
}

// Order the 5 THPS-style modes cleanly: DAILY -> SEED -> BLITZ -> MARATHON -> SIMPLE
constexpr int MODE_COUNT = 5;
const ChallengeType MODE_ORDER[MODE_COUNT] = {
    ChallengeType::DAILY,
    ChallengeType::MIX,
    ChallengeType::QUICK,
    ChallengeType::ENDURANCE,
    ChallengeType::SIMPLE,
};

int modeOrderIndex(ChallengeType t) {
    for (int i = 0; i < MODE_COUNT; i++)
        if (MODE_ORDER[i] == t) return i;
    return 0;
}
}  // namespace

const char* challengeTypeName(ChallengeType t) {
    switch (t) {
        case ChallengeType::DAILY: return "DAILY";
        case ChallengeType::MIX: return "SEED";
        case ChallengeType::QUICK: return "BLITZ";
        case ChallengeType::ENDURANCE: return "MARATHON";
        case ChallengeType::SIMPLE: return "SIMPLE";
        default: return "SEED";
    }
}

const char* challengeTypeShort(ChallengeType t) {
    switch (t) {
        case ChallengeType::DAILY: return "DAY";
        case ChallengeType::MIX: return "MIX";
        case ChallengeType::QUICK: return "BLZ";
        case ChallengeType::ENDURANCE: return "MAR";
        case ChallengeType::SIMPLE: return "SMP";
        default: return "MIX";
    }
}

// ---------- assets ----------
void HighScoreHub::makeAssets() {
    if (made) return;
    made = true;

    {  // CD disc mesh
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
    {  // Closed CD wallet shell
        Builder b;
        const float r = SHELL_R, h = 0.24f;
        auto o = walletOutline(r, SHELL_H, 0.6f);
        fillWalletFace(b, o, h, 1, r, SHELL_H);
        fillWalletFace(b, o, -h, -1, r, SHELL_H);
        for (size_t i = 0; i < o.size(); i++) {
            Vector2 p = o[i], q = o[(i + 1) % o.size()];
            Vector3 nn = Vector3Normalize({(p.x + q.x) / 2 - PAGE_X, 0, (p.y + q.y) / 2});
            auto uv = [](Vector3) { return Vector2{0.5f, 0.02f}; };
            b.tri({p.x, -h, p.y}, {q.x, -h, q.y}, {q.x, h, q.y}, nn, uv);
            b.tri({p.x, -h, p.y}, {q.x, h, q.y}, {p.x, h, p.y}, nn, uv);
        }
        shellMesh = b.build();
    }
    {  // Gently curved CRT glass screen quad
        Builder b;
        const int gx = 4, gy = 4;
        for (int y = 0; y < gy; y++) {
            for (int x = 0; x < gx; x++) {
                float x0 = -0.5f + (float)x / gx, x1 = -0.5f + (float)(x + 1) / gx;
                float y0 = -0.5f + (float)y / gy, y1 = -0.5f + (float)(y + 1) / gy;
                auto bulge = [](float px, float py) {
                    float d2 = px * px + py * py;
                    return 0.08f * std::max(0.0f, 1.0f - d2 * 2.2f);
                };
                Vector3 p00{x0, y0, bulge(x0, y0)}, p10{x1, y0, bulge(x1, y0)};
                Vector3 p11{x1, y1, bulge(x1, y1)}, p01{x0, y1, bulge(x0, y1)};
                auto uv = [](Vector3 p) { return Vector2{p.x + 0.5f, p.y + 0.5f}; };
                b.tri(p00, p10, p11, {0, 0, 1}, uv);
                b.tri(p00, p11, p01, {0, 0, 1}, uv);
            }
        }
        quadMesh = b.build();
    }

    coverTex = paintTex(ART, 2 * ART, [] {
        ClearBackground(ui::hex(0x17181f));
        for (int y = 0; y < 2 * ART; y++)
            for (int x = 0; x < ART; x++)
                if ((x * 7 + y * 13 + x * y) % 11 == 0) DrawPixel(x, y, ui::hex(0x22242e));
        DrawRectangle(0, 0, ART, 12, ui::hex(0x4a4f5e));
        DrawRectangleLines(10, 22, ART - 20, 2 * ART - 44, ui::hex(0x3a3d4a));
        DrawRectangleLines(12, 24, ART - 24, 2 * ART - 48, ui::hex(0x262833));
        BootScreen::drawEmblem2D({64, 112}, 46);
        std::string name = "P Y X";
        for (int dy = 0; dy < 2; dy++)
            for (int dx = 0; dx < 2; dx++) ui::mono(name, 64 - ui::monoWidth(name) / 2 + dx, 176 + dy, ui::hex(0xd8dce6));
    });

    tableTex = paintTex(64, 64, [] {
        ClearBackground(ui::hex(0x6a4630));
        for (int i = 0; i < 4; i++) {
            DrawRectangle(0, i * 16, 64, 1, ui::hex(0x3e271a));
            for (int k = 0; k < 9; k++)
                DrawRectangle((k * 23 + i * 17) % 64, i * 16 + 3 + (k * 5) % 12, 9 + k % 5, 1, ui::hex(k % 2 ? 0x5c3b27 : 0x77523a));
        }
    });

    // Dark skate-shop / PSX warehouse tile floor for the 3D High Score showcase
    floorTex = paintTex(64, 64, [] {
        ClearBackground(ui::hex(0x1b1e28));
        for (int y = 0; y < 64; y += 16)
            for (int x = 0; x < 64; x += 16) {
                bool alt = ((x / 16 + y / 16) % 2) == 0;
                DrawRectangle(x, y, 16, 16, alt ? ui::hex(0x212533) : ui::hex(0x181b24));
                DrawRectangleLines(x, y, 16, 16, ui::hex(0x13151d));
            }
        for (int i = 0; i < 40; i++)
            DrawPixel((i * 19) % 64, (i * 37) % 64, ui::hex(0x2e3447));
    });

    Image sheen = GenImageColor(ART, ART, BLACK), data = GenImageColor(ART, ART, BLACK);
    for (int y = 0; y < ART; y++)
        for (int x = 0; x < ART; x++) {
            float dx = x - 63.5f, dy = y - 63.5f, r = std::sqrt(dx * dx + dy * dy) / 64, a = std::atan2(dy, dx);
            float band = std::max(0.0f, std::cos(a * 2)), k = std::pow(band, 6.0f);
            Color rb = ColorFromHSV(std::fmod((r * 300 + a * RAD2DEG * 1.5f) + 720, 360), 0.75f, 1);
            if (r < 1 && r > 0.2f)
                ImageDrawPixel(&sheen, x, y, Color{(unsigned char)(rb.r * k * 0.5f), (unsigned char)(rb.g * k * 0.5f), (unsigned char)(rb.b * k * 0.5f), 255});
            float g = 0.45f + 0.25f * band;
            Color base{(unsigned char)(150 * g + rb.r * k * 0.5f), (unsigned char)(155 * g + rb.g * k * 0.5f), (unsigned char)(175 * g + rb.b * k * 0.5f), 255};
            if (r < 0.3f) base = ui::hex(r < 0.22f ? 0xa8b0c0 : 0x5a6070);
            ImageDrawPixel(&data, x, y, base);
        }
    sheenTex = LoadTextureFromImage(sheen);
    dataTex = LoadTextureFromImage(data);
    UnloadImage(sheen);
    UnloadImage(data);

    crtPreviewRt = LoadRenderTexture(CRT_W, CRT_H);
    SetTextureFilter(crtPreviewRt.texture, TEXTURE_FILTER_POINT);
}

void HighScoreHub::unload() {
    for (DiscItem& d : allDiscs)
        if (d.tex.id) UnloadTexture(d.tex);
    allDiscs.clear();
    hsIndices.clear();
    if (!made) return;
    made = false;
    for (Mesh* m : {&discMesh, &shellMesh, &quadMesh}) UnloadMesh(*m);
    for (Texture2D* t : {&coverTex, &sheenTex, &dataTex, &tableTex, &floorTex}) UnloadTexture(*t);
    if (crtPreviewRt.id) UnloadRenderTexture(crtPreviewRt);
}

void HighScoreHub::sound(int kind) {
    SoundDef s;
    s.sustain = 0;
    float len = 0.12f;
    int pitch = 72;
    if (kind == 0) {  // subtle tick
        s.wave = W_TRI; s.vol = 0.16f; s.attack = 0.004f; s.decay = 0.05f; pitch = 76; len = 0.06f;
    } else if (kind == 1) {  // chunky skate-menu swoosh/confirm
        s.wave = W_SQUARE; s.vol = 0.28f; s.attack = 0.005f; s.decay = 0.14f; pitch = 84; len = 0.16f;
    } else if (kind == 2) {  // CRT zoom hum
        s.wave = W_TRI; s.vol = 0.30f; s.attack = 0.08f; s.decay = 0.32f; s.vibrato = 0.25f; pitch = 60; len = 0.42f;
    } else if (kind == 3) {  // Disc spin launch
        s.wave = W_SINE; s.vol = 0.40f; s.attack = 0.22f; s.decay = 0.32f; s.vibrato = 0.5f; pitch = 57; len = 0.60f;
    } else if (kind == 4) {  // Fanfare chime
        s.wave = W_TRI; s.vol = 0.42f; s.attack = 0.01f; s.decay = 0.42f; pitch = 91; len = 0.48f;
    } else if (kind == 5) {  // Back
        s.wave = W_TRI; s.vol = 0.22f; s.attack = 0.005f; s.decay = 0.11f; pitch = 64; len = 0.13f;
    } else if (kind == 6) {  // Whip flip whoosh (mode/seed swap)
        s.wave = W_NOISE; s.vol = 0.28f; s.attack = 0.01f; s.decay = 0.14f; s.cutoff = 0.7f; pitch = 86; len = 0.16f;
    }
    audio::play(std::make_shared<const std::vector<float>>(s.renderSingle(pitch, len)), false);
}

// ---------- leaderboard persistence ----------
void HighScoreHub::loadLeaderboard() {
    entries.clear();
    std::ifstream in(leaderboardPath());
    if (!in) return;
    std::string line;
    while (std::getline(in, line)) {
        if (line.empty() || line[0] == '#') continue;
        std::vector<std::string> cols;
        std::stringstream ss(line);
        std::string item;
        while (std::getline(ss, item, '\t')) cols.push_back(item);
        if (cols.size() < 14) continue;
        LeaderboardEntry e;
        int ti = std::atoi(cols[0].c_str());
        if (ti < 0 || ti >= (int)ChallengeType::COUNT) ti = 0;
        e.type = (ChallengeType)ti;
        e.seed = cols[1];
        e.name = cols[2];
        e.totalScore = std::atoi(cols[3].c_str());
        e.date = cols[4];
        for (int i = 0; i < 3; i++) {
            e.discFolder[i] = cols[5 + i * 3];
            e.discTitle[i] = cols[6 + i * 3];
            e.discScore[i] = std::atoi(cols[7 + i * 3].c_str());
            if (cols.size() >= 17) e.discDetail[i] = cols[14 + i];
        }
        entries.push_back(std::move(e));
    }
    std::sort(entries.begin(), entries.end(), [](const LeaderboardEntry& a, const LeaderboardEntry& b) {
        if (a.totalScore != b.totalScore) return a.totalScore > b.totalScore;
        return a.date > b.date;
    });
}

void HighScoreHub::saveLeaderboard() const {
    std::filesystem::path p = leaderboardPath();
    std::error_code ec;
    if (p.has_parent_path()) std::filesystem::create_directories(p.parent_path(), ec);
    std::ofstream out(p);
    if (!out) return;
    out << "# PYX High Score Leaderboard (source of truth)\n";
    out << "# type\tseed\tplayer_name\ttotal_score\tdate\tgame1\ttitle1\tscore1\tgame2\ttitle2\tscore2\tgame3\ttitle3\tscore3\tdetail1\tdetail2\tdetail3\n";
    for (const auto& e : entries) {
        out << (int)e.type << '\t'
            << sanitizeField(e.seed) << '\t'
            << sanitizeField(e.name) << '\t'
            << e.totalScore << '\t'
            << sanitizeField(e.date);
        for (int i = 0; i < 3; i++) {
            out << '\t' << sanitizeField(e.discFolder[i])
                << '\t' << sanitizeField(e.discTitle[i])
                << '\t' << e.discScore[i];
        }
        for (int i = 0; i < 3; i++) {
            out << '\t' << sanitizeField(e.discDetail[i]);
        }
        out << '\n';
    }
}

std::vector<int> HighScoreHub::filteredEntries() const {
    std::vector<int> idx;
    idx.reserve(entries.size());
    for (int i = 0; i < (int)entries.size(); i++) idx.push_back(i);
    return idx;
}

int HighScoreHub::bestForCurrentSeed(std::string* outName, int* outRuns) const {
    int best = -1, runs = (int)entries.size();
    std::string who;
    for (const auto& e : entries) {
        if (e.totalScore > best) {
            best = e.totalScore;
            who = e.name;
        }
    }
    if (outName) *outName = who;
    if (outRuns) *outRuns = runs;
    return best;
}

// ---------- fixed 3-game High Score lineup ----------
void HighScoreHub::rollRunSeeds() {
    uint32_t st = (uint32_t)std::time(nullptr) ^ (uint32_t)(GetTime() * 100000.0) ^ 0x9e3779b9u;
    for (int k = 0; k < 3; k++) {
        lineup[k].discSeed = xorshift32(st) ^ fnv1a(lineup[k].folder + "#" + std::to_string(k));
    }
}

void HighScoreHub::rebuildLineup(bool animate, int dir) {
    type = ChallengeType::DAILY;
    seedText = "STANDARD";
    customSeed = "STANDARD";

    auto findDisc = [&](const char* folder) -> int {
        for (int i = 0; i < (int)allDiscs.size(); i++) {
            if (allDiscs[i].meta.folder == folder) return i;
        }
        return -1;
    };

    for (int k = 0; k < 3; k++) {
        lineup[k] = ChallengeSlot{};
        lineupDiscIdx[k] = -1;
        int chosen = findDisc(FIXED_LINEUP[k]);
        if (chosen < 0 && !hsIndices.empty()) chosen = hsIndices[k % (int)hsIndices.size()];
        if (chosen < 0 && !allDiscs.empty()) chosen = k % (int)allDiscs.size();
        if (chosen < 0) continue;
        lineupDiscIdx[k] = chosen;
        lineup[k].folder = allDiscs[chosen].meta.folder;
        lineup[k].title = allDiscs[chosen].meta.title;
    }
    rollRunSeeds();

    if (animate) {
        swapAnim = 0.0f;
        swapDir = dir;
        static const auto fx = std::make_shared<const EffectDef>(fxPresets()[1].def);
        sparkle.spawn(fx, 14, {0.0f, 1.25f, 0.2f}, 0.35f);
    }
}

void HighScoreHub::open(Renderer* r, const std::vector<std::string>& discFolders, bool openCrt) {
    R = r;
    if (R) R->resetFrameState();
    makeAssets();
    for (DiscItem& d : allDiscs)
        if (d.tex.id) UnloadTexture(d.tex);
    allDiscs.clear();
    hsIndices.clear();
    for (const std::string& folder : discFolders) {
        DiscItem item;
        item.meta = readDiscMeta(folder);
        item.tex = makeDiscLabel(folder);
        int idx = (int)allDiscs.size();
        if (item.meta.highscore) hsIndices.push_back(idx);
        allDiscs.push_back(item);
    }
    loadLeaderboard();
    if (customSeed.empty()) customSeed = rollRandomSeed();
    rebuildLineup(false);
    themeCol = modeColor(type);
    runActive = false;
    runIndex = 0;
    editingSeed = false;
    resultSaved = false;
    deskSel = openCrt ? 1 : 0;
    deskBlend = openCrt ? 1.0f : 0.0f;
    walletLift = openCrt ? 0.0f : 1.0f;
    crtGlow = openCrt ? 1.0f : 0.0f;
    swapAnim = 1.0f;
    for (int k = 0; k < 3; k++) { discHover[k] = 0; discSpinBoost[k] = 0; }
    lastMouse = GetMousePosition();
    sparkle.clear();
    refreshCrtPreview();
    set(openCrt ? CRT_SETUP : DESK);
}

int HighScoreHub::combinedScore() const {
    return lineup[0].score + lineup[1].score + lineup[2].score;
}

void HighScoreHub::recordDiscScore(int score, const std::string& detail) {
    if (!runActive || runIndex < 0 || runIndex >= 3) return;
    lineup[runIndex].played = true;
    lineup[runIndex].score = std::max(0, score);
    lineup[runIndex].detail = detail;
    runIndex++;
    if (runIndex >= 3) {
        runActive = false;
        resultSaved = false;
        playerName.clear();
        int prevBest = bestForCurrentSeed();
        isNewRecord = combinedScore() > prevBest;
        savedRank = -1;
        set(RESULTS);
        sound(4);
        static const auto fx = std::make_shared<const EffectDef>(fxPresets()[1].def);
        sparkle.spawn(fx, 26, {0.0f, 1.3f, 0.2f}, 0.55f);
    } else {
        set(INTERMISSION);
        sound(1);
    }
}

void HighScoreHub::abortChallenge() {
    runActive = false;
    runIndex = 0;
    set(CRT_SETUP);
    sound(5);
}

void HighScoreHub::debugState(const std::string& s) {
    if (s.rfind("zoom:", 0) == 0) {  // zoom:0.4 = 0.4 s into the glide onto the wallet
        beginZoom(ZOOM_WALLET);
        time = (float)std::atof(s.c_str() + 5);
    } else if (s == "desk") {
        deskSel = 1; deskBlend = 1.0f; walletLift = 0.0f; crtGlow = 1.0f;
        set(DESK);
    } else if (s == "crt") {
        swapAnim = 1.0f;
        themeCol = modeColor(type);
        set(CRT_SETUP);
    } else if (s == "crt_blitz") {
        type = ChallengeType::QUICK;
        rebuildLineup(false);
        swapAnim = 1.0f;
        themeCol = modeColor(type);
        set(CRT_SETUP);
    } else if (s == "crt_simple") {
        type = ChallengeType::SIMPLE;
        rebuildLineup(false);
        swapAnim = 1.0f;
        themeCol = modeColor(type);
        set(CRT_SETUP);
    } else if (s == "board") {
        if (entries.empty()) {
            LeaderboardEntry e;
            e.type = type;
            e.seed = seedText;
            e.name = "RLY";
            e.date = todayDateStr();
            e.totalScore = 9420;
            for (int i = 0; i < 3; i++) {
                e.discFolder[i] = lineup[i].folder;
                e.discTitle[i] = lineup[i].title;
                e.discScore[i] = 2800 + i * 340;
                e.discDetail[i] = "GREAT RUN";
            }
            entries.push_back(e);
        }
        boardSeedOnly = false;
        themeCol = modeColor(type);
        set(CRT_BOARD);
    } else if (s == "inter") {
        runActive = true;
        runIndex = 1;
        lineup[0].played = true;
        lineup[0].score = 3140;
        lineup[0].detail = "9 WATCHES";
        themeCol = modeColor(type);
        set(INTERMISSION);
    } else if (s == "results") {
        runActive = false;
        lineup[0].played = lineup[1].played = lineup[2].played = true;
        lineup[0].score = 2240; lineup[0].detail = "5 HR 448FT";
        lineup[1].score = 3140; lineup[1].detail = "2617 RAW";
        lineup[2].score = 2860; lineup[2].detail = "9 SCENES";
        playerName.clear();
        resultSaved = false;
        isNewRecord = true;
        themeCol = modeColor(type);
        set(RESULTS);
    }
    refreshCrtPreview();
}

// ---------- live CRT preview texture on the 3D monitor ----------
void HighScoreHub::refreshCrtPreview() {
    if (!crtPreviewRt.id) return;
    BeginTextureMode(crtPreviewRt);
    ClearBackground(ui::hex(0x071610));

    for (int y = 0; y < CRT_H; y += 2) {
        DrawRectangle(0, y, CRT_W, 1, Color{0, 0, 0, 50});
    }
    DrawRectangleLines(3, 3, CRT_W - 6, CRT_H - 6, ui::hex(0x1f6246));

    DrawRectangle(5, 5, CRT_W - 10, 16, ui::hex(0x103626));
    std::string hdr = "HIGH SCORES";
    ui::mono(hdr, (CRT_W - ui::monoWidth(hdr)) / 2, 7, ui::hex(0xffd040));

    if (entries.empty()) {
        std::string a = "1. ---  0000";
        std::string b = "2. ---  0000";
        std::string c = "3. ---  0000";
        ui::mono(a, (CRT_W - ui::monoWidth(a)) / 2, 34, ui::hex(0x62f09a));
        ui::mono(b, (CRT_W - ui::monoWidth(b)) / 2, 52, ui::hex(0x3a9e68));
        ui::mono(c, (CRT_W - ui::monoWidth(c)) / 2, 70, ui::hex(0x286b47));
    } else {
        int show = std::min(5, (int)entries.size());
        for (int i = 0; i < show; i++) {
            const auto& e = entries[i];
            int y = 26 + i * 15;
            Color col = i == 0 ? ui::hex(0xffd040) : ui::hex(0x62f09a);
            std::string left = std::to_string(i + 1) + "." + fitText(e.name, 7);
            std::string sc = formatScore(e.totalScore);
            ui::mono(left, 10, y, col);
            ui::mono(sc, CRT_W - 10 - ui::monoWidth(sc), y, col);
        }
    }

    DrawRectangle(5, CRT_H - 18, CRT_W - 10, 13, ui::hex(0x0d281d));
    std::string bot = "3-GAME HIGH SCORE";
    ui::mono(bot, (CRT_W - ui::monoWidth(bot)) / 2, CRT_H - 17, ui::hex(0x6ec8ff));

    EndTextureMode();
}

// ---------- smooth 3D Desk Camera & Scene (ZERO 2D UI overlays!) ----------
Camera3D HighScoreHub::liveDeskCamera() const {
    Camera3D c{};
    // Gentle, silky camera drift between wallet (deskBlend=0) and CRT (deskBlend=1)
    float s = ease(deskBlend);
    Vector3 posL{-0.32f, 4.10f, 5.85f};
    Vector3 tgtL{-0.30f, 0.72f, 0.12f};
    Vector3 posR{0.34f, 3.72f, 5.72f};
    Vector3 tgtR{0.36f, 1.05f, -0.10f};
    c.position = Vector3Lerp(posL, posR, s);
    c.target = Vector3Lerp(tgtL, tgtR, s);
    c.up = {0, 1, 0};
    c.fovy = 45.0f;
    c.projection = CAMERA_PERSPECTIVE;
    return c;
}

Camera3D HighScoreHub::zoomDeskCamera(bool toCrt, float k) const {
    Camera3D c{};
    float e = ease(k);
    Vector3 destPos, destTgt;
    float destFov;
    if (!toCrt) {
        // ends exactly where the disc case's camera starts, so the case can take over without a cut
        Camera3D c0 = DiscCase::closedCamera();
        Matrix m = caseToDesk();
        destPos = Vector3Transform(c0.position, m);
        destTgt = Vector3Transform(c0.target, m);
        destFov = c0.fovy;
    } else {
        float crtYaw = -16.0f * DEG2RAD;
        Vector3 crtCenter{1.58f, 1.54f, -0.18f};
        Vector3 crtFwd{std::sin(crtYaw), 0.0f, std::cos(crtYaw)};
        destPos = Vector3Add(crtCenter, Vector3Scale(crtFwd, 1.65f));
        destTgt = crtCenter;
        destFov = 35.0f;
    }
    c.position = Vector3Lerp(zoomFromPos, destPos, e);
    c.target = Vector3Lerp(zoomFromTgt, destTgt, e);
    c.up = {0, 1, 0};
    c.fovy = Lerp(zoomFromFov, destFov, e);
    c.projection = CAMERA_PERSPECTIVE;
    return c;
}

void HighScoreHub::beginZoom(State target) {
    Camera3D cur = liveDeskCamera();
    zoomFromPos = cur.position;
    zoomFromTgt = cur.target;
    zoomFromFov = cur.fovy;
    set(target);
}

void HighScoreHub::drawDisc3D(int allIdx, Matrix m, float shine) {
    if (allIdx < 0 || allIdx >= (int)allDiscs.size()) return;
    R->meshTex(&discMesh, m, WHITE, allDiscs[allIdx].tex);
    R->meshTex(&discMesh, MatrixMultiply(MatrixMultiply(MatrixRotateZ(PI), MatrixTranslate(0, -0.012f, 0)), m), WHITE, dataTex);
    if (shine > 0) {
        unsigned char s = (unsigned char)(255 * std::min(shine, 1.0f));
        R->meshTex(&discMesh, MatrixMultiply(MatrixMultiply(MatrixRotateY(std::sin(GetTime() * 0.9f + allIdx) * 0.5f), MatrixTranslate(0, 0.014f, 0)), m), Color{s, s, s, 255}, sheenTex, true);
    }
}

// The disc case's own space, placed on the desk: its closed shell lands exactly on the wallet,
// and its table (y = -0.12) on the desk's.
Matrix HighScoreHub::caseToDesk() {
    Matrix m = MatrixTranslate(-PAGE_X, 0, 0);
    m = MatrixMultiply(m, MatrixScale(WALLET_SCALE, WALLET_SCALE, WALLET_SCALE));
    m = MatrixMultiply(m, MatrixRotateY(WALLET_YAW * DEG2RAD));
    return MatrixMultiply(m, MatrixTranslate(WALLET_AT.x, -0.12f + 0.12f * WALLET_SCALE, WALLET_AT.z));
}

// The desk around the open case (everything but the wallet), so leaving the desk for the case is one shot.
void HighScoreHub::drawDeskForCase() {
    if (!R || !made) return;
    Camera3D cam = R->camera;  // the case's camera, in the case's space
    size_t from = R->mark();
    drawDesk3D(cam, false);
    R->camera = cam;
    R->transformSince(from, MatrixInvert(caseToDesk()));
    // distances in the case's space are bigger by 1/scale, and its axes are turned the other way
    R->fogNear /= WALLET_SCALE;
    R->fogFar /= WALLET_SCALE;
    R->lightDir = Vector3Transform(R->lightDir, MatrixRotateY(-WALLET_YAW * DEG2RAD));
}

void HighScoreHub::drawDesk3D(const Camera3D& cam, bool wallet) {
    R->clearColor = R->fogColor = ui::hex(0x0c0e14);
    R->fogNear = 9.0f;
    R->fogFar = 18.0f;
    R->ambient = 0.48f;
    R->lightDir = {-0.35f, -1.0f, -0.55f};
    R->camera = cam;

    // Wooden desk surface + cozy dark back wall
    R->primCustom(Prim::Plane, {0, -0.12f, 0}, {18, 1, 14}, {0, 0, 0}, WHITE, tableTex);
    R->prim(Prim::Cube, {0, 3.2f, -3.4f}, {18, 7.0f, 0.2f}, {0, 0, 0}, ui::hex(0x161922), 0);

    // ---- LEFT: PYX CD Wallet (smoothly lifts & tilts on hover, ZERO UI overlays!) ----
    if (wallet) {
        float w = ease(walletLift);
        Color tint = lerpColor(Color{205, 208, 218, 255}, WHITE, w);
        // zooming in, it settles flat and takes the closed disc case's shape, which takes over from it
        float k = state == ZOOM_WALLET ? ease(time / (ZOOM_WALLET_TIME * 0.8f)) : 0.0f;
        float yaw = Lerp(WALLET_YAW + 3.0f * (1 - w), WALLET_YAW, k);
        w *= 1 - k;
        float bob = w * (0.11f + 0.03f * std::sin(time * 3.0f));
        float top = DiscCase::closedTop((int)allDiscs.size()), shellH = 0.24f;
        Matrix m = MatrixMultiply(MatrixScale(1, Lerp(1, (top + 0.1f) / (2 * shellH), k), 1), MatrixTranslate(0, Lerp(0, (top - 0.1f) / 2, k), 0));
        m = MatrixMultiply(m, MatrixTranslate(-PAGE_X, 0, 0));
        m = MatrixMultiply(m, MatrixScale(WALLET_SCALE, WALLET_SCALE, WALLET_SCALE));
        m = MatrixMultiply(m, MatrixRotateX(-0.075f * w));
        m = MatrixMultiply(m, MatrixRotateY(yaw * DEG2RAD));
        float rest = -0.12f + 0.12f * WALLET_SCALE;  // where caseToDesk puts it
        m = MatrixMultiply(m, MatrixTranslate(WALLET_AT.x, Lerp(WALLET_AT.y + bob, rest, k), WALLET_AT.z));
        R->meshTex(&shellMesh, m, tint, coverTex);
    }

    // ---- RIGHT: Chunky 90s CRT Monitor with live glowing leaderboard (ZERO UI overlays!) ----
    {
        float g = ease(crtGlow);
        float yaw = -16.0f + 2.5f * g;
        float rad = yaw * DEG2RAD;
        Vector3 base{1.58f, -0.12f, -0.18f};
        auto place = [&](Vector3 localPos, Vector3 size, Color col) {
            float rx = localPos.x * std::cos(rad) + localPos.z * std::sin(rad);
            float rz = -localPos.x * std::sin(rad) + localPos.z * std::cos(rad);
            R->prim(Prim::Cube, {base.x + rx, base.y + localPos.y, base.z + rz}, size, {0, yaw, 0}, col, 0);
        };

        Color beige = lerpColor(ui::hex(0xbcb6a8), ui::hex(0xdad4c3), g);
        Color beigeDark = lerpColor(ui::hex(0x989284), ui::hex(0xb5ae9b), g);
        Color bezelCol = ui::hex(0x282b33);
        Color ventCol = ui::hex(0x7c776b);

        // Swivel base + neck
        place({0.0f, 0.08f, 0.0f}, {1.65f, 0.16f, 1.35f}, beigeDark);
        place({0.0f, 0.25f, -0.04f}, {0.95f, 0.24f, 0.85f}, ventCol);

        // Main CRT cabinet + rear tube
        place({0.0f, 1.56f, -0.12f}, {2.65f, 2.38f, 1.45f}, beige);
        place({0.0f, 1.60f, -1.10f}, {1.90f, 1.72f, 0.95f}, beigeDark);
        place({0.0f, 1.60f, -1.72f}, {1.20f, 1.15f, 0.45f}, ventCol);
        for (int i = -2; i <= 2; i++) {
            place({i * 0.34f, 2.76f, -0.35f}, {0.18f, 0.04f, 0.85f}, ventCol);
        }

        // Front bezel + lower chin controls + green power LED
        place({0.0f, 1.66f, 0.62f}, {2.34f, 1.82f, 0.10f}, bezelCol);
        place({-0.78f, 0.54f, 0.62f}, {0.58f, 0.14f, 0.05f}, ui::hex(0x3a3e4a));
        place({0.58f, 0.54f, 0.63f}, {0.14f, 0.12f, 0.06f}, ventCol);
        place({0.78f, 0.54f, 0.63f}, {0.14f, 0.12f, 0.06f}, ventCol);
        Color ledCol = lerpColor(ui::hex(0x289950), ui::hex(0x55ff99), 0.5f + 0.5f * g);
        place({1.02f, 0.54f, 0.64f}, {0.09f, 0.09f, 0.06f}, ledCol);

        // Glowing CRT Glass Screen
        Matrix scr = MatrixScale(2.08f, 1.56f, 1.0f);
        scr = MatrixMultiply(scr, MatrixTranslate(0.0f, 1.66f, 0.685f));
        scr = MatrixMultiply(scr, MatrixRotateY(rad));
        scr = MatrixMultiply(scr, MatrixTranslate(base.x, base.y, base.z));
        Color screenTint = lerpColor(Color{205, 220, 210, 255}, WHITE, g);
        R->meshTex(&quadMesh, scr, screenTint, crtPreviewRt.texture, false);
        if (g > 0.02f) {
            Matrix glowM = MatrixMultiply(MatrixTranslate(0, 0, 0.01f), scr);
            unsigned char ga = (unsigned char)(95 * g);
            R->meshTex(&quadMesh, glowM, Color{(unsigned char)(ga * 0.7f), ga, (unsigned char)(ga * 0.8f), 255}, crtPreviewRt.texture, true);
        }
    }
}

// ---------- Tony Hawk-Style 3D Showroom Stage ----------
void HighScoreHub::drawStage3D(bool showDiscs, bool intermissionMode) {
    Color bg = scaleCol(themeCol, 0.07f);
    R->clearColor = R->fogColor = Color{(unsigned char)(bg.r + 8), (unsigned char)(bg.g + 9), (unsigned char)(bg.b + 14), 255};
    R->fogNear = 8.5f;
    R->fogFar = 19.0f;
    R->ambient = 0.55f;
    R->lightDir = {-0.25f, -0.85f, -0.55f};

    // Dynamic slightly-low hero angle like THPS skater select!
    Camera3D cam{};
    float sway = std::sin(time * 0.55f) * 0.22f;
    cam.position = {sway, 2.05f, 6.75f};
    cam.target = {0.0f, 1.08f, 0.0f};
    cam.up = {0, 1, 0};
    cam.fovy = 42.0f;
    cam.projection = CAMERA_PERSPECTIVE;
    R->camera = cam;

    // Skate-shop / arcade basement tiled floor
    R->primCustom(Prim::Plane, {0, 0.0f, 0}, {22, 1, 18}, {0, 0, 0}, Color{165, 175, 195, 255}, floorTex);

    // Moody backdrop wall + glowing neon light strips in the current mode's color
    R->prim(Prim::Cube, {0, 2.6f, -3.6f}, {16.0f, 5.6f, 0.25f}, {0, 0, 0}, ui::hex(0x13161f), 0);
    // Vertical neon accent pillars flanking the stage
    Color neonDim = scaleCol(themeCol, 0.35f);
    R->prim(Prim::Cube, {-4.1f, 2.2f, -3.35f}, {0.14f, 4.4f, 0.14f}, {0, 0, 0}, themeCol, 0);
    R->prim(Prim::Cube, {4.1f, 2.2f, -3.35f}, {0.14f, 4.4f, 0.14f}, {0, 0, 0}, themeCol, 0);
    R->prim(Prim::Cube, {0.0f, 3.65f, -3.38f}, {8.34f, 0.10f, 0.10f}, {0, 0, 0}, neonDim, 0);
    // Horizontal stage riser / deck platform
    R->prim(Prim::Cube, {0.0f, 0.12f, -0.2f}, {7.4f, 0.24f, 3.4f}, {0, 0, 0}, ui::hex(0x1d212d), 0);
    R->prim(Prim::Cube, {0.0f, 0.245f, 1.48f}, {7.4f, 0.04f, 0.06f}, {0, 0, 0}, themeCol, 0);

    // 3 Circular Turntable Pedestals (hero V-formation: center disc slightly forward!)
    const float pedX[3] = {-2.25f, 0.0f, 2.25f};
    const float pedZ[3] = {-0.25f, 0.42f, -0.25f};
    for (int k = 0; k < 3; k++) {
        bool active = intermissionMode ? (k == runIndex) : (discHover[k] > 0.2f);
        Color ringCol = active ? themeCol : neonDim;
        R->prim(Prim::Cylinder, {pedX[k], 0.28f, pedZ[k]}, {1.55f, 0.10f, 1.55f}, {0, 0, 0}, ui::hex(0x282d3d), 0);
        R->prim(Prim::Cylinder, {pedX[k], 0.335f, pedZ[k]}, {1.62f, 0.03f, 1.62f}, {0, 0, 0}, ringCol, 0);
    }

    if (showDiscs) {
        float whip = easeOutBack(swapAnim);
        float slideOff = (1.0f - whip) * 7.5f * (float)swapDir;
        float whipSpin = (1.0f - ease(swapAnim)) * 420.0f * (float)swapDir;
        bool launching = (state == SPIN_LAUNCH);

        for (int k = 0; k < 3; k++) {
            bool cur = intermissionMode && (k == runIndex);
            bool done = intermissionMode && lineup[k].played;
            float hov = ease(discHover[k]);

            float x = pedX[k] + slideOff;
            float z = pedZ[k] + (cur ? 0.55f : 0.0f) + hov * 0.25f;
            float baseY = (k == 1 ? 1.42f : 1.36f) + (cur ? 0.16f : 0.0f);
            float bob = std::sin(time * 2.6f + k * 1.35f) * 0.07f;
            float y = baseY + bob + hov * 0.18f;
            float sc = (k == 1 ? 0.96f : 0.86f);
            if (intermissionMode) sc = cur ? 1.02f : 0.74f;
            sc += hov * 0.08f;

            float rotY = (spin * (cur && launching ? 7.0f : (cur ? 1.4f : 0.65f)) + k * 42.0f + whipSpin + discSpinBoost[k]) * DEG2RAD;
            float tiltX = (74.0f - hov * 6.0f) * DEG2RAD + std::sin(time * 1.8f + k) * 0.09f;
            float yawIn = (k == 0 ? 16.0f : k == 2 ? -16.0f : 0.0f) * DEG2RAD;

            if (cur && launching) {
                float lt = ease(time / 0.62f);
                z += lt * 4.2f;
                y += lt * 0.25f;
            }

            Matrix m = MatrixScale(sc, sc, sc);
            m = MatrixMultiply(m, MatrixRotateY(rotY));
            m = MatrixMultiply(m, MatrixRotateX(tiltX));
            m = MatrixMultiply(m, MatrixRotateY(yawIn));
            m = MatrixMultiply(m, MatrixTranslate(x, y, z));
            drawDisc3D(lineupDiscIdx[k], m, done ? 0.25f : (cur || hov > 0.3f ? 1.0f : 0.85f));
        }
    }

    sparkle.draw(*R);
}

// ---------- High Score 3-Game Showcase HUD ----------
void HighScoreHub::drawShowcaseHud() {
    Vector2 m = ui::mouse(SCREEN_W, SCREEN_H);
    Color accent = themeCol;
    Color darkGlass = Color{10, 12, 18, 195};

    // ---- TOP-LEFT: Bold HIGH SCORE Mode Banner ----
    R->rect(10, 10, 4, 24, accent);
    R->rect(14, 10, 138, 24, darkGlass);
    std::string modeName = "HIGH SCORE";
    int mx = 83 - ui::monoWidth(modeName) / 2;
    R->text(modeName, mx + 1, 16, scaleCol(accent, 0.5f));
    R->text(modeName, mx, 16, WHITE);

    // ---- TOP-RIGHT: 3-Game Challenge tag ----
    std::string tag = "3-GAME RUN";
    int bw = ui::monoWidth(tag) + 18;
    int bx = SCREEN_W - 10 - bw;
    R->rect(bx, 10, bw, 24, darkGlass);
    R->rect(bx + bw - 3, 10, 3, 24, accent);
    R->text(tag, bx + 8, 16, accent);

    // ---- 3 Game Titles cleanly floating under each big 3D CD ----
    const int discCx[3] = {58, 160, 262};
    const int discTy[3] = {168, 178, 168};
    for (int k = 0; k < 3; k++) {
        std::string title = fitText(lineup[k].title, 14);
        int tx = discCx[k] - ui::monoWidth(title) / 2;
        R->text(title, tx + 1, discTy[k] + 1, BLACK);
        R->text(title, tx, discTy[k], discHover[k] > 0.3f ? accent : WHITE);
    }

    // ---- BOTTOM-LEFT: Crown Record + Top Scores pill ----
    std::string bestWho;
    int runs = 0;
    int best = bestForCurrentSeed(&bestWho, &runs);
    bool rankHov = hitRect(m, 10, 204, 174, 26);
    R->rect(10, 204, 174, 26, rankHov ? Color{28, 34, 48, 230} : darkGlass);
    R->rect(10, 204, 3, 26, ui::hex(0xffd040));
    if (best >= 0) {
        std::string rec = "#1 " + fitText(bestWho, 8) + " " + formatScore(best);
        R->text(rec, 19, 211, ui::hex(0xffd040));
    } else {
        R->text("TOP SCORES", 19, 211, rankHov ? WHITE : ui::hex(0x9fb0cc));
    }
    R->text(">", 171, 211, rankHov ? WHITE : ui::hex(0x6b7892));

    // ---- BOTTOM-RIGHT: Big punchy PLAY button ----
    bool playHov = hitRect(m, 196, 202, 114, 28);
    Color playBg = playHov ? accent : scaleCol(accent, 0.78f);
    R->rect(196, 202, 114, 28, playBg);
    R->rect(196, 228, 114, 2, scaleCol(accent, 0.35f));
    std::string playLbl = "PLAY";
    int px = 196 + (114 - ui::monoWidth(playLbl)) / 2;
    R->text(playLbl, px + 1, 210, Color{0, 0, 0, 140});
    R->text(playLbl, px, 209, playHov ? BLACK : WHITE);
}

// ---------- Full Leaderboard Flip (source of high scores: highscores.txt) ----------
void HighScoreHub::drawBoardHud() {
    Vector2 m = ui::mouse(SCREEN_W, SCREEN_H);
    Color accent = themeCol;

    // Translucent dark glass backdrop over the 3D spinning stage
    R->rect(0, 0, SCREEN_W, SCREEN_H, Color{8, 10, 16, 190});
    R->rect(10, 10, 300, 220, Color{12, 15, 22, 225});
    R->rect(10, 10, 300, 3, accent);

    // Header
    R->text("HIGH SCORES", 18, 18, ui::hex(0xffd040));
    std::string countTag = std::to_string(entries.size()) + (entries.size() == 1 ? " RUN" : " RUNS");
    R->text(countTag, 302 - ui::monoWidth(countTag), 18, ui::hex(0x8899b8));

    std::vector<int> list = filteredEntries();
    if (boardSel >= (int)list.size()) boardSel = std::max(0, (int)list.size() - 1);
    if (boardSel < boardScroll) boardScroll = boardSel;
    if (boardSel >= boardScroll + 8) boardScroll = boardSel - 7;

    if (list.empty()) {
        std::string msg = "NO SCORES YET";
        R->text(msg, centerX(msg), 96, ui::hex(0x7c8aa6));
    } else {
        for (int row = 0; row < 8; row++) {
            int pos = boardScroll + row;
            if (pos >= (int)list.size()) break;
            const auto& e = entries[list[pos]];
            int y = 40 + row * 15;
            bool sel = (pos == boardSel);
            bool hov = hitRect(m, 14, y, 292, 14);
            if (sel) R->rect(14, y, 292, 14, scaleCol(accent, 0.28f));
            else if (hov) R->rect(14, y, 292, 14, Color{255, 255, 255, 18});
            Color c = pos == 0 ? ui::hex(0xffd040) : (sel ? WHITE : ui::hex(0xc8d2e6));
            R->text("#" + std::to_string(pos + 1), 18, y + 1, c);
            R->text(fitText(e.name, 12), 46, y + 1, c);
            R->text(fitText(e.date, 10), 146, y + 1, sel ? ui::hex(0xb8c8e2) : ui::hex(0x7685a2));
            std::string sc = formatScore(e.totalScore);
            R->text(sc, 300 - ui::monoWidth(sc), y + 1, pos == 0 ? ui::hex(0xffd040) : c);
        }
    }

    // Selected entry 3-disc compact strip
    if (!list.empty() && boardSel < (int)list.size()) {
        const auto& e = entries[list[boardSel]];
        R->rect(14, 165, 292, 28, Color{18, 22, 32, 220});
        std::string l1 = fitText(e.discTitle[0], 10) + ":" + formatScore(e.discScore[0]) +
                         "  " + fitText(e.discTitle[1], 10) + ":" + formatScore(e.discScore[1]);
        std::string l2 = fitText(e.discTitle[2], 12) + ":" + formatScore(e.discScore[2]) + "  " + e.date;
        R->text(fitText(l1, 40), 20, 167, ui::hex(0xd0daee));
        R->text(fitText(l2, 40), 20, 180, ui::hex(0x8899b8));
    }

    // Bottom buttons: PLAY / BACK
    bool playHov = hitRect(m, 14, 198, 178, 24);
    R->rect(14, 198, 178, 24, playHov ? accent : scaleCol(accent, 0.72f));
    std::string pLbl = "PLAY CHALLENGE";
    R->text(pLbl, 14 + (178 - ui::monoWidth(pLbl)) / 2, 204, playHov ? BLACK : WHITE);

    bool backHov = hitRect(m, 198, 198, 108, 24);
    R->rect(198, 198, 108, 24, backHov ? ui::hex(0x3a4258) : ui::hex(0x1e2330));
    R->text("BACK", 238, 204, backHov ? WHITE : ui::hex(0xb0bed6));
}

// ---------- Intermission HUD (clean & punchy!) ----------
void HighScoreHub::drawIntermissionHud() {
    Vector2 m = ui::mouse(SCREEN_W, SCREEN_H);
    Color accent = themeCol;
    bool launching = (state == SPIN_LAUNCH);

    // Top bar: DISC X/3 + running combined score
    R->rect(10, 10, 4, 24, accent);
    R->rect(14, 10, 126, 24, Color{10, 12, 18, 200});
    std::string step = "DISC " + std::to_string(runIndex + 1) + " / 3";
    R->text(step, 24, 16, accent);

    std::string tot = formatScore(combinedScore());
    int tw = ui::monoWidth(tot) + 22;
    R->rect(SCREEN_W - 10 - tw, 10, tw, 24, Color{10, 12, 18, 200});
    R->text(tot, SCREEN_W - 10 - tw + 11, 16, ui::hex(0xffd040));

    // Per-disc titles & scores
    const int discCx[3] = {58, 160, 262};
    const int discTy[3] = {164, 174, 164};
    for (int k = 0; k < 3; k++) {
        bool cur = (k == runIndex);
        bool done = lineup[k].played;
        std::string gTitle = fitText(lineup[k].title, 13);
        int tx = discCx[k] - ui::monoWidth(gTitle) / 2;
        R->text(gTitle, tx + 1, discTy[k] + 1, BLACK);
        R->text(gTitle, tx, discTy[k], cur ? accent : (done ? WHITE : ui::hex(0x6e7b94)));

        if (done) {
            std::string sc = formatScore(lineup[k].score);
            int sx = discCx[k] - ui::monoWidth(sc) / 2;
            R->text(sc, sx + 1, discTy[k] + 14, BLACK);
            R->text(sc, sx, discTy[k] + 13, ui::hex(0xffd040));
        }
    }

    if (!launching) {
        bool goHov = hitRect(m, 92, 202, 136, 28);
        R->rect(92, 202, 136, 28, goHov ? accent : scaleCol(accent, 0.78f));
        std::string goLbl = "GO!";
        R->text(goLbl, centerX(goLbl), 210, goHov ? BLACK : WHITE);

        bool qHov = hitRect(m, 236, 204, 74, 24);
        R->rect(236, 204, 74, 24, qHov ? ui::hex(0x6b2834) : Color{16, 18, 26, 200});
        R->text("BACK", 259, 210, qHov ? WHITE : ui::hex(0x9fb0cc));
    } else {
        float k = Clamp((time - 0.30f) / 0.35f, 0.0f, 1.0f);
        R->rect(0, 0, SCREEN_W, SCREEN_H, Color{0, 0, 0, (unsigned char)(255 * k)});
    }
}

// ---------- Results HUD (over the 3 spinning victory CDs!) ----------
void HighScoreHub::drawResultsHud() {
    Vector2 m = ui::mouse(SCREEN_W, SCREEN_H);
    Color accent = themeCol;

    R->rect(0, 0, SCREEN_W, SCREEN_H, Color{8, 10, 16, 175});
    R->rect(14, 14, 292, 212, Color{12, 15, 22, 228});
    R->rect(14, 14, 292, 3, isNewRecord ? ui::hex(0xffd040) : accent);

    bool flash = ((int)(time * 4.0f) % 2 == 0);
    std::string hdr = isNewRecord ? (flash ? "* NEW RECORD! *" : "  NEW RECORD!  ") : "FINAL SCORE";
    R->text(hdr, centerX(hdr), 24, isNewRecord ? ui::hex(0xffd040) : accent);

    std::string sub = "3-GAME HIGH SCORE";
    R->text(sub, centerX(sub), 39, ui::hex(0x8899b8));

    // 3-Disc Scorecard
    for (int k = 0; k < 3; k++) {
        int y = 58 + k * 17;
        R->text(fitText(lineup[k].title, 14), 24, y, WHITE);
        if (!lineup[k].detail.empty()) {
            R->text(fitText(lineup[k].detail, 12), 134, y, ui::hex(0x7c8aa6));
        }
        std::string sc = formatScore(lineup[k].score);
        R->text(sc, 296 - ui::monoWidth(sc), y, accent);
    }

    // Big Combined Total
    R->rect(22, 114, 276, 24, scaleCol(accent, 0.22f));
    R->text("TOTAL", 30, 120, ui::hex(0xffd040));
    std::string tot = formatScore(combinedScore());
    int tx = 290 - ui::monoWidth(tot);
    R->text(tot, tx + 1, 120, ui::hex(0xffd040));
    R->text(tot, tx, 120, WHITE);

    if (!resultSaved) {
        R->text("ENTER PLAYER NAME", centerX("ENTER PLAYER NAME"), 145, ui::hex(0x9fb0cc));
        R->rect(68, 160, 184, 22, ui::hex(0x0b0e15));
        R->rect(68, 180, 184, 2, accent);
        std::string disp = playerName + (((int)(time * 3.0f) % 2 == 0) ? "_" : "");
        R->text(disp, 160 - ui::monoWidth(disp) / 2, 165, ui::hex(0xffd040));

        bool saveHov = hitRect(m, 88, 192, 144, 26);
        R->rect(88, 192, 144, 26, saveHov ? accent : scaleCol(accent, 0.78f));
        std::string sLbl = "SAVE SCORE";
        R->text(sLbl, centerX(sLbl), 199, saveHov ? BLACK : WHITE);
    } else {
        // Mini Top 3 from highscores.txt
        std::vector<int> list = filteredEntries();
        int show = std::min(3, (int)list.size());
        for (int i = 0; i < show; i++) {
            const auto& e = entries[list[i]];
            int y = 144 + i * 14;
            Color c = i == 0 ? ui::hex(0xffd040) : ui::hex(0xc8d2e6);
            R->text("#" + std::to_string(i + 1) + " " + fitText(e.name, 12), 34, y, c);
            std::string sc = formatScore(e.totalScore);
            R->text(sc, 286 - ui::monoWidth(sc), y, c);
        }

        bool remHov = hitRect(m, 22, 192, 92, 26);
        R->rect(22, 192, 92, 26, remHov ? accent : scaleCol(accent, 0.78f));
        R->text("PLAY AGAIN", 33, 199, remHov ? BLACK : WHITE);

        bool newHov = hitRect(m, 120, 192, 86, 26);
        R->rect(120, 192, 86, 26, newHov ? ui::hex(0x344666) : ui::hex(0x1d2434));
        R->text("SCORES", 142, 199, newHov ? WHITE : ui::hex(0xb0bed6));

        bool deskHov = hitRect(m, 212, 192, 86, 26);
        R->rect(212, 192, 86, 26, deskHov ? ui::hex(0x52343e) : ui::hex(0x1d202a));
        R->text("DESK", 241, 199, deskHov ? WHITE : ui::hex(0x9fb0cc));
    }
}

// ---------- input handlers ----------
HighScoreHub::Result HighScoreHub::deskInput() {
    while (GetCharPressed()) {}
    Vector2 m = ui::mouse(SCREEN_W, SCREEN_H);
    bool moved = Vector2Distance(GetMousePosition(), lastMouse) > 2.0f;
    lastMouse = GetMousePosition();
    auto pad = [](int b) { return IsGamepadAvailable(0) && IsGamepadButtonPressed(0, b); };

    // Deadzone around center so hovering doesn't jitter
    if (moved) {
        if (m.x < 146 && deskSel != 0) { deskSel = 0; sound(0); }
        else if (m.x > 174 && deskSel != 1) { deskSel = 1; sound(0); }
    }
    if (IsKeyPressed(KEY_LEFT) || IsKeyPressed(KEY_A) || pad(GAMEPAD_BUTTON_LEFT_FACE_LEFT)) {
        if (deskSel != 0) { deskSel = 0; sound(0); }
    }
    if (IsKeyPressed(KEY_RIGHT) || IsKeyPressed(KEY_D) || pad(GAMEPAD_BUTTON_LEFT_FACE_RIGHT)) {
        if (deskSel != 1) { deskSel = 1; sound(0); }
    }

    if (IsMouseButtonPressed(MOUSE_BUTTON_LEFT)) {
        deskSel = m.x < 160 ? 0 : 1;
        if (deskSel == 0) { sound(1); beginZoom(ZOOM_WALLET); }
        else { sound(2); beginZoom(ZOOM_CRT); }
        return NONE;
    }
    if (IsKeyPressed(KEY_ENTER) || IsKeyPressed(KEY_SPACE) || IsKeyPressed(KEY_Z) || pad(GAMEPAD_BUTTON_RIGHT_FACE_DOWN)) {
        if (deskSel == 0) { sound(1); beginZoom(ZOOM_WALLET); }
        else { sound(2); beginZoom(ZOOM_CRT); }
        return NONE;
    }
    if (IsKeyPressed(KEY_ESCAPE) || pad(GAMEPAD_BUTTON_RIGHT_FACE_RIGHT)) {
        sound(5);
        return OPEN_EDITOR;
    }
    return NONE;
}

HighScoreHub::Result HighScoreHub::showcaseInput() {
    while (GetCharPressed()) {}
    Vector2 m = ui::mouse(SCREEN_W, SCREEN_H);
    auto pad = [](int b) { return IsGamepadAvailable(0) && IsGamepadButtonPressed(0, b); };

    auto startRun = [&]() {
        editingSeed = false;
        rebuildLineup(false);
        runActive = true;
        runIndex = 0;
        for (int k = 0; k < 3; k++) { lineup[k].played = false; lineup[k].score = 0; lineup[k].detail.clear(); }
        sound(1);
        set(INTERMISSION);
    };

    // Hover feedback for the 3 big 3D CDs!
    float dt = std::min(GetFrameTime(), 0.05f);
    const int discCx[3] = {58, 160, 262};
    for (int k = 0; k < 3; k++) {
        bool hov = (m.y >= 52 && m.y <= 185 && std::fabs(m.x - discCx[k]) < 46);
        float want = hov ? 1.0f : 0.0f;
        discHover[k] += (want - discHover[k]) * (1.0f - std::exp(-dt * 10.0f));
        discSpinBoost[k] *= std::exp(-dt * 4.5f);
    }

    if (IsKeyPressed(KEY_ESCAPE) || pad(GAMEPAD_BUTTON_RIGHT_FACE_RIGHT)) {
        refreshCrtPreview();
        sound(5);
        deskSel = 1;
        deskBlend = 1.0f;
        walletLift = 0.0f;
        crtGlow = 1.0f;
        Camera3D cur = liveDeskCamera();
        zoomFromPos = cur.position;
        zoomFromTgt = cur.target;
        zoomFromFov = cur.fovy;
        set(UNZOOM_CRT);
        return NONE;
    }
    if (IsKeyPressed(KEY_TAB)) {
        boardSel = boardScroll = 0;
        sound(0);
        set(CRT_BOARD);
        return NONE;
    }
    if (IsKeyPressed(KEY_ENTER) || IsKeyPressed(KEY_SPACE) || IsKeyPressed(KEY_Z) || pad(GAMEPAD_BUTTON_RIGHT_FACE_DOWN)) {
        startRun();
        return NONE;
    }

    if (IsMouseButtonPressed(MOUSE_BUTTON_LEFT)) {
        if (hitRect(m, 10, 204, 174, 26)) {
            boardSel = boardScroll = 0;
            sound(0);
            set(CRT_BOARD);
            return NONE;
        }
        if (hitRect(m, 196, 202, 114, 28)) { startRun(); return NONE; }

        // Clicking a 3D CD gives it a playful whip-spin + sparkles!
        for (int k = 0; k < 3; k++) {
            if (m.y >= 52 && m.y <= 185 && std::fabs(m.x - discCx[k]) < 46) {
                discSpinBoost[k] = 360.0f;
                sound(0);
                static const auto fx = std::make_shared<const EffectDef>(fxPresets()[1].def);
                sparkle.spawn(fx, 10, {(k - 1) * 2.25f, 1.4f, k == 1 ? 0.42f : -0.25f}, 0.25f);
                return NONE;
            }
        }
    }

    return NONE;
}

HighScoreHub::Result HighScoreHub::boardInput() {
    while (GetCharPressed()) {}
    Vector2 m = ui::mouse(SCREEN_W, SCREEN_H);
    auto pad = [](int b) { return IsGamepadAvailable(0) && IsGamepadButtonPressed(0, b); };
    std::vector<int> list = filteredEntries();

    if (IsKeyPressed(KEY_ESCAPE) || IsKeyPressed(KEY_TAB) || pad(GAMEPAD_BUTTON_RIGHT_FACE_RIGHT)) {
        sound(5);
        set(CRT_SETUP);
        return NONE;
    }
    if (!list.empty()) {
        if (ui::keyRep(KEY_UP) || ui::keyRep(KEY_W) || pad(GAMEPAD_BUTTON_LEFT_FACE_UP)) {
            boardSel = std::max(0, boardSel - 1);
            sound(0);
        }
        if (ui::keyRep(KEY_DOWN) || ui::keyRep(KEY_S) || pad(GAMEPAD_BUTTON_LEFT_FACE_DOWN)) {
            boardSel = std::min((int)list.size() - 1, boardSel + 1);
            sound(0);
        }
        float wh = GetMouseWheelMove();
        if (wh > 0.2f) boardSel = std::max(0, boardSel - 1);
        if (wh < -0.2f) boardSel = std::min((int)list.size() - 1, boardSel + 1);
    }

    auto startFromBoard = [&]() {
        rebuildLineup(false);
        runActive = true;
        runIndex = 0;
        for (int k = 0; k < 3; k++) { lineup[k].played = false; lineup[k].score = 0; lineup[k].detail.clear(); }
        sound(1);
        set(INTERMISSION);
    };

    if (IsMouseButtonPressed(MOUSE_BUTTON_LEFT)) {
        if (hitRect(m, 14, 198, 178, 24)) { startFromBoard(); }
        else if (hitRect(m, 198, 198, 108, 24)) { sound(5); set(CRT_SETUP); }
        else if (!list.empty() && m.x >= 14 && m.x < 306 && m.y >= 40 && m.y < 160) {
            int row = (int)((m.y - 40) / 15);
            int pos = boardScroll + row;
            if (pos >= 0 && pos < (int)list.size()) {
                boardSel = pos;
                sound(0);
            }
        }
        return NONE;
    }

    if (IsKeyPressed(KEY_ENTER) || IsKeyPressed(KEY_SPACE) || pad(GAMEPAD_BUTTON_RIGHT_FACE_DOWN)) {
        startFromBoard();
    }
    return NONE;
}

HighScoreHub::Result HighScoreHub::intermissionInput() {
    while (GetCharPressed()) {}
    Vector2 m = ui::mouse(SCREEN_W, SCREEN_H);
    auto pad = [](int b) { return IsGamepadAvailable(0) && IsGamepadButtonPressed(0, b); };

    if (time < 0.25f) return NONE;
    bool launch = IsKeyPressed(KEY_ENTER) || IsKeyPressed(KEY_SPACE) || IsKeyPressed(KEY_Z) ||
                  pad(GAMEPAD_BUTTON_RIGHT_FACE_DOWN) ||
                  (IsMouseButtonPressed(MOUSE_BUTTON_LEFT) && hitRect(m, 92, 202, 136, 28));
    if (launch) {
        sound(3);
        set(SPIN_LAUNCH);
        return NONE;
    }
    bool abort = IsKeyPressed(KEY_ESCAPE) || pad(GAMEPAD_BUTTON_RIGHT_FACE_RIGHT) ||
                 (IsMouseButtonPressed(MOUSE_BUTTON_LEFT) && hitRect(m, 236, 204, 74, 24));
    if (abort) {
        abortChallenge();
        return NONE;
    }
    return NONE;
}

HighScoreHub::Result HighScoreHub::resultsInput() {
    Vector2 m = ui::mouse(SCREEN_W, SCREEN_H);
    auto pad = [](int b) { return IsGamepadAvailable(0) && IsGamepadButtonPressed(0, b); };

    if (!resultSaved) {
        for (int ch = GetCharPressed(); ch; ch = GetCharPressed()) {
            if (std::isalnum(ch) || ch == '-' || ch == '_' || (ch == ' ' && !playerName.empty())) {
                if (playerName.size() < 12) {
                    playerName += (char)std::toupper(ch);
                    sound(0);
                }
            }
        }
        if (ui::keyRep(KEY_BACKSPACE) && !playerName.empty()) {
            playerName.pop_back();
            sound(0);
        }
        bool save = IsKeyPressed(KEY_ENTER) || pad(GAMEPAD_BUTTON_RIGHT_FACE_DOWN) ||
                    (IsMouseButtonPressed(MOUSE_BUTTON_LEFT) && hitRect(m, 88, 192, 144, 26));
        if (save && time > 0.3f) {
            while (!playerName.empty() && playerName.back() == ' ') playerName.pop_back();
            if (playerName.empty()) playerName = "PLAYER";
            LeaderboardEntry e;
            e.type = type;
            e.seed = seedText;
            e.name = playerName;
            e.date = todayDateStr();
            e.totalScore = combinedScore();
            for (int k = 0; k < 3; k++) {
                e.discFolder[k] = lineup[k].folder;
                e.discTitle[k] = lineup[k].title;
                e.discScore[k] = lineup[k].score;
                e.discDetail[k] = lineup[k].detail;
            }
            entries.push_back(e);
            std::sort(entries.begin(), entries.end(), [](const LeaderboardEntry& a, const LeaderboardEntry& b) {
                if (a.totalScore != b.totalScore) return a.totalScore > b.totalScore;
                return a.date > b.date;
            });
            saveLeaderboard();
            refreshCrtPreview();

            savedRank = 1;
            for (const auto& item : entries) {
                if (item.totalScore == e.totalScore && item.name == e.name && item.date == e.date) break;
                savedRank++;
            }
            resultSaved = true;
            sound(4);
        }
        return NONE;
    }

    while (GetCharPressed()) {}
    if (IsMouseButtonPressed(MOUSE_BUTTON_LEFT)) {
        if (hitRect(m, 22, 192, 92, 26)) {
            rebuildLineup(false);
            runActive = true;
            runIndex = 0;
            for (int k = 0; k < 3; k++) { lineup[k].played = false; lineup[k].score = 0; lineup[k].detail.clear(); }
            sound(1);
            set(INTERMISSION);
        } else if (hitRect(m, 120, 192, 86, 26)) {
            boardSel = boardScroll = 0;
            sound(1);
            set(CRT_BOARD);
        } else if (hitRect(m, 212, 192, 86, 26)) {
            sound(5);
            deskSel = 1; deskBlend = 1.0f; walletLift = 0.0f; crtGlow = 1.0f;
            set(DESK);
        }
        return NONE;
    }
    if (IsKeyPressed(KEY_ENTER) || IsKeyPressed(KEY_SPACE) || pad(GAMEPAD_BUTTON_RIGHT_FACE_DOWN)) {
        rebuildLineup(false);
        runActive = true;
        runIndex = 0;
        for (int k = 0; k < 3; k++) { lineup[k].played = false; lineup[k].score = 0; lineup[k].detail.clear(); }
        sound(1);
        set(INTERMISSION);
    } else if (IsKeyPressed(KEY_ESCAPE) || pad(GAMEPAD_BUTTON_RIGHT_FACE_RIGHT)) {
        sound(5);
        set(CRT_SETUP);
    }
    return NONE;
}

// ---------- main frame ----------
HighScoreHub::Result HighScoreHub::frame() {
    float dt = std::min(GetFrameTime(), 0.05f);
    time += dt;
    spin += dt * 65.0f;
    sparkle.update(dt, nullptr);

    // Smooth exponential damping for desk hover & theme colors
    float kDesk = 1.0f - std::exp(-dt * 6.5f);
    deskBlend += ((deskSel == 1 ? 1.0f : 0.0f) - deskBlend) * kDesk;
    walletLift += ((deskSel == 0 ? 1.0f : 0.0f) - walletLift) * kDesk;
    crtGlow += ((deskSel == 1 ? 1.0f : 0.0f) - crtGlow) * kDesk;

    float kTheme = 1.0f - std::exp(-dt * 8.0f);
    themeCol = lerpColor(themeCol, modeColor(type), kTheme);
    if (swapAnim < 1.0f) swapAnim = std::min(1.0f, swapAnim + dt / 0.42f);

    Result res = NONE;
    switch (state) {
        case DESK:
            res = deskInput();
            drawDesk3D(liveDeskCamera());
            // ZERO 2D UI overlays on the desk view!
            break;
        case ZOOM_WALLET:
            while (GetCharPressed()) {}
            drawDesk3D(zoomDeskCamera(false, time / ZOOM_WALLET_TIME));
            if (time >= ZOOM_WALLET_TIME) res = OPEN_DISCS;
            break;
        case ZOOM_CRT:
            while (GetCharPressed()) {}
            drawDesk3D(zoomDeskCamera(true, time / 0.48f));
            if (time > 0.26f) {
                float k = Clamp((time - 0.26f) / 0.22f, 0.0f, 1.0f);
                R->rect(0, 0, SCREEN_W, SCREEN_H, Color{8, 10, 15, (unsigned char)(255 * k)});
            }
            if (time >= 0.48f) {
                swapAnim = 0.0f;
                swapDir = 1;
                set(CRT_SETUP);
            }
            break;
        case UNZOOM_CRT:
            while (GetCharPressed()) {}
            drawDesk3D(zoomDeskCamera(true, 1.0f - time / 0.42f));
            if (time < 0.16f) {
                float k = 1.0f - Clamp(time / 0.16f, 0.0f, 1.0f);
                R->rect(0, 0, SCREEN_W, SCREEN_H, Color{8, 10, 15, (unsigned char)(255 * k)});
            }
            if (time >= 0.42f) set(DESK);
            break;
        case CRT_SETUP:
            res = showcaseInput();
            drawStage3D(true, false);
            drawShowcaseHud();
            break;
        case CRT_BOARD:
            res = boardInput();
            drawStage3D(true, false);
            drawBoardHud();
            break;
        case INTERMISSION:
            res = intermissionInput();
            drawStage3D(true, true);
            drawIntermissionHud();
            break;
        case SPIN_LAUNCH:
            while (GetCharPressed()) {}
            drawStage3D(true, true);
            drawIntermissionHud();
            if (time >= 0.68f) res = LAUNCH_DISC;
            break;
        case RESULTS:
            res = resultsInput();
            drawStage3D(true, false);
            drawResultsHud();
            break;
    }

    R->flush();
    return res;
}
