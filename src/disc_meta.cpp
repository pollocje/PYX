#include "disc_meta.h"
#include "ui.h"
#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdio>
#include <ctime>
#include <fstream>
#include <vector>

namespace {
constexpr int ART = 128;

unsigned hashName(const std::string& s) {
    unsigned h = 2166136261u;
    for (char c : s) h = (h ^ (unsigned char)c) * 16777619u;
    return h ^ (h >> 13);
}

std::string trim(const std::string& s) {
    size_t a = s.find_first_not_of(" \t\r\n");
    if (a == std::string::npos) return {};
    size_t b = s.find_last_not_of(" \t\r\n");
    return s.substr(a, b - a + 1);
}

std::string lowerStr(std::string s) {
    for (char& c : s) c = (char)std::tolower((unsigned char)c);
    return s;
}

std::string readTitle(const std::string& disc) {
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
}  // namespace

DiscMeta readDiscMeta(const std::string& folder) {
    DiscMeta m;
    m.folder = folder;
    m.title = readTitle(folder);
    std::ifstream in("../" + folder + "/disc.txt");
    std::string line;
    while (std::getline(in, line)) {
        line = trim(line);
        if (line.empty() || line[0] == '#') continue;
        size_t sp = line.find_first_of(" \t=:");
        if (sp == std::string::npos) continue;
        std::string key = lowerStr(line.substr(0, sp));
        std::string val = trim(line.substr(sp + 1));
        if (val.empty()) continue;
        if (key == "creator" || key == "author") {
            m.creator = val;
        } else if (key == "highscore" || key == "high_score") {
            std::string lv = lowerStr(val);
            m.highscore = (lv == "true" || lv == "1" || lv == "yes" || lv == "on");
        } else if (key == "simple") {
            std::string lv = lowerStr(val);
            m.simple = (lv == "true" || lv == "1" || lv == "yes" || lv == "on");
        } else if (key == "classification" || key == "category" || key == "class") {
            std::string lv = lowerStr(val);
            if (lv.find("simple") != std::string::npos) m.simple = true;
        } else if (key == "challenge_type" || key == "type" || key == "pace") {
            m.challengeType = lowerStr(val);
            if (m.challengeType == "simple") m.simple = true;
        } else if (key == "archetype" || key == "genre") {
            m.archetype = lowerStr(val);
        } else if (key == "verb") {
            m.verb = val;
        } else if (key == "tagline" || key == "desc" || key == "description") {
            m.tagline = val;
        } else if (key == "created" || key == "date_created" || key == "date") {
            m.created = val;
        }
    }
    if (m.created.empty()) {
        std::string mainPath = "../" + folder + "/main.py";
        long mod = FileExists(mainPath.c_str()) ? GetFileModTime(mainPath.c_str()) : 0;
        if (mod > 0) {
            std::time_t tt = (std::time_t)mod;
            std::tm lt{};
#ifdef _WIN32
            localtime_s(&lt, &tt);
#else
            localtime_r(&tt, &lt);
#endif
            char buf[16];
            std::snprintf(buf, sizeof(buf), "%04d-%02d-%02d", lt.tm_year + 1900, lt.tm_mon + 1, lt.tm_mday);
            m.created = buf;
        }
    }
    return m;
}

Texture2D makeDiscLabel(const std::string& folder) {
    std::string dir = "../" + folder + "/textures";
    Texture2D art{};
    bool own = false;
    if (FileExists((dir + "/disc.png").c_str())) {
        art = LoadTexture((dir + "/disc.png").c_str());
        own = art.id != 0;
    }
    unsigned h = hashName(folder);
    if (!own && DirectoryExists(dir.c_str())) {
        FilePathList files = LoadDirectoryFiles(dir.c_str());
        std::vector<std::string> png;
        for (unsigned i = 0; i < files.count; i++)
            if (IsFileExtension(files.paths[i], ".png")) png.push_back(files.paths[i]);
        UnloadDirectoryFiles(files);
        std::sort(png.begin(), png.end());
        if (!png.empty()) art = LoadTexture(png[h % png.size()].c_str());
    }
    if (art.id) SetTextureFilter(art, TEXTURE_FILTER_POINT);

    RenderTexture2D rt = LoadRenderTexture(ART, ART);
    BeginTextureMode(rt);
    Color main = ColorFromHSV((float)(h % 360), 0.65f, 0.85f);
    Color dark = ColorFromHSV((float)(h % 360), 0.7f, 0.35f);
    ClearBackground(main);
    if (own) {
        DrawTexturePro(art, {0, 0, (float)art.width, (float)art.height}, {0, 0, ART, ART}, {0, 0}, 0, WHITE);
    } else {
        if (art.id) {
            for (int y = 0; y < ART; y += 32)
                for (int x = 0; x < ART; x += 32)
                    DrawTexturePro(art, {0, 0, (float)art.width, (float)art.height}, {(float)x, (float)y, 32, 32}, {0, 0}, 0, ColorLerp(WHITE, main, 0.35f));
        } else {
            for (int i = 0; i < 12; i += 2) DrawCircleSector({64, 64}, 90, i * 30.0f, i * 30.0f + 30, 8, dark);
        }
    }
    DrawRing({64, 64}, 8, 20, 0, 360, 32, ui::hex(0xb8c0d0));
    DrawRing({64, 64}, 14, 15, 0, 360, 32, ui::hex(0x8b93a4));
    DrawRing({64, 64}, 61, 66, 0, 360, 48, ui::hex(0xd0d6e2));
    EndTextureMode();

    if (art.id) UnloadTexture(art);
    Image img = LoadImageFromTexture(rt.texture);
    ImageFlipVertical(&img);
    Texture2D tex = LoadTextureFromImage(img);
    UnloadImage(img);
    UnloadRenderTexture(rt);
    SetTextureFilter(tex, TEXTURE_FILTER_POINT);
    SetTextureWrap(tex, TEXTURE_WRAP_REPEAT);
    return tex;
}

static void drawWrappedBoxText(const std::string& s, int x, int y, int maxW, int maxLines, float fontSize, Color c) {
    const Font& f = ui::crispFont();
    std::string up = s;
    for (char& ch : up) ch = (unsigned char)ch < 128 ? (char)std::toupper((unsigned char)ch) : ' ';
    int line = 0;
    size_t pos = 0;
    while (pos < up.size() && line < maxLines) {
        while (pos < up.size() && up[pos] == ' ') pos++;
        if (pos >= up.size()) break;
        size_t end = pos;
        size_t lastGood = pos;
        while (end < up.size()) {
            size_t nextSp = up.find(' ', end);
            if (nextSp == std::string::npos) nextSp = up.size();
            std::string cand = up.substr(pos, nextSp - pos);
            Vector2 sz = MeasureTextEx(f, cand.c_str(), fontSize, 1.0f);
            if (sz.x <= (float)maxW || lastGood == pos) {
                lastGood = nextSp;
                end = (nextSp < up.size()) ? nextSp + 1 : up.size();
                if (sz.x > (float)maxW) break;
            } else {
                break;
            }
        }
        std::string sub = up.substr(pos, lastGood - pos);
        DrawTextEx(f, sub.c_str(), {(float)x, (float)(y + line * (int)(fontSize + 4))}, fontSize, 1.0f, c);
        pos = lastGood;
        line++;
    }
}

Texture2D makeCoverFront(const DiscMeta& m, Texture2D /*discLabel*/) {
    constexpr int W = 256, H = 360;
    std::string dir = "../" + m.folder + "/textures";
    Texture2D ownCover{};
    if (FileExists((dir + "/cover.png").c_str())) ownCover = LoadTexture((dir + "/cover.png").c_str());

    // Load clean raw disc artwork (WITHOUT the grey CD center hole & metallic rim!)
    Texture2D rawArt{};
    if (!ownCover.id && FileExists((dir + "/disc.png").c_str())) {
        rawArt = LoadTexture((dir + "/disc.png").c_str());
    }
    if (rawArt.id) SetTextureFilter(rawArt, TEXTURE_FILTER_POINT);

    unsigned h = hashName(m.folder);
    Color base = ColorFromHSV((float)(h % 360), 0.62f, 0.52f);
    Color baseDark = ColorFromHSV((float)(h % 360), 0.68f, 0.24f);
    Color accent = m.highscore ? ui::hex(0xffd23f) : ui::hex(0x5ce0ff);
    const Font& f = ui::font();

    RenderTexture2D rt = LoadRenderTexture(W, H);
    BeginTextureMode(rt);
    if (ownCover.id) {
        DrawTexturePro(ownCover, {0, 0, (float)ownCover.width, (float)ownCover.height},
                       {0, 0, (float)W, (float)H}, {0, 0}, 0, WHITE);
    } else {
        // Full-bleed vibrant game box background
        DrawRectangleGradientV(0, 0, W, H, base, baseDark);

        // Full-bleed rectangular artwork filling the entire upper cover (clean, NO CD hole!)
        if (rawArt.id) {
            DrawTexturePro(rawArt, {0, 0, (float)rawArt.width, (float)rawArt.height},
                           {0, 34, (float)W, 244.0f}, {0, 0}, 0, WHITE);
        } else {
            // Clean retro geometric cover graphic if no texture exists
            for (int i = 0; i < 8; i += 2) {
                DrawCircleSector({W * 0.5f, 156.0f}, 170.0f, i * 45.0f, i * 45.0f + 45.0f, 8, Color{0, 0, 0, 36});
            }
        }

        // Classic PlayStation-style top header strip
        DrawRectangle(0, 0, W, 34, ui::hex(0x0c111e));
        DrawRectangle(0, 32, W, 4, accent);
        const char* badge = m.highscore ? "PYX  QUICK" : "PYX  REAL";
        DrawTextEx(f, badge, {12, 5}, 26.0f, 0.0f, accent);

        // Big, bold, ultra-readable title plate at bottom (39px = 3x ProggyClean with thick strokes!)
        DrawRectangle(0, 272, W, 88, ui::hex(0x090e1a));
        DrawRectangle(0, 272, W, 4, accent);
        std::string t = m.title.size() > 11 ? m.title.substr(0, 11) : m.title;
        float tSize = (t.size() <= 8) ? 39.0f : 26.0f;
        Vector2 tSz = MeasureTextEx(f, t.c_str(), tSize, 0.0f);
        float tx = std::floor((W - tSz.x) * 0.5f);
        float ty = (tSize > 30.0f) ? 296.0f : 302.0f;
        // Thick 2px faux-bold + crisp shadow so every letter stays 100% solid at shelf distance
        DrawTextEx(f, t.c_str(), {tx + 3, ty + 3}, tSize, 0.0f, ui::hex(0x02040a));
        for (int dy = 0; dy <= 1; dy++) {
            for (int dx = 0; dx <= 2; dx++) {
                DrawTextEx(f, t.c_str(), {tx + dx, ty + dy}, tSize, 0.0f, WHITE);
            }
        }
    }
    DrawRectangleLinesEx({0, 0, (float)W, (float)H}, 3.0f, Color{255, 255, 255, 70});
    EndTextureMode();

    if (ownCover.id) UnloadTexture(ownCover);
    if (rawArt.id) UnloadTexture(rawArt);
    Image img = LoadImageFromTexture(rt.texture);
    ImageFlipVertical(&img);
    Texture2D tex = LoadTextureFromImage(img);
    UnloadImage(img);
    UnloadRenderTexture(rt);
    SetTextureFilter(tex, TEXTURE_FILTER_BILINEAR);
    return tex;
}

Texture2D makeCoverBack(const DiscMeta& m, int bestScore) {
    constexpr int W = 256, H = 360;
    Color accent = m.highscore ? ui::hex(0xffd040) : ui::hex(0x62d8ff);
    const Font& f = ui::crispFont();

    RenderTexture2D rt = LoadRenderTexture(W, H);
    BeginTextureMode(rt);
    ClearBackground(ui::hex(0x101624));
    DrawRectangle(0, 0, W, 46, ui::hex(0x090d16));
    DrawRectangle(0, 42, W, 4, accent);
    std::string t = m.title.size() > 16 ? m.title.substr(0, 16) : m.title;
    DrawTextEx(f, t.c_str(), {12, 11}, 24.0f, 1.0f, accent);

    // Tagline / description box
    std::string blurb = !m.tagline.empty() ? m.tagline
        : (m.highscore ? "HIGH-SCORE PSX MICROGAME. BEAT THE CLOCK!" : "FULL-SCALE PYX 3D ADVENTURE DISC.");
    drawWrappedBoxText(blurb, 14, 58, W - 28, 4, 20.0f, ui::hex(0xeaf0f8));

    // Specs divider
    DrawRectangle(14, 174, W - 28, 2, ui::hex(0x364d6e));
    std::string cat = m.highscore ? "MODE: QUICK HS" : "MODE: REAL GAME";
    DrawTextEx(f, cat.c_str(), {14, 186}, 20.0f, 1.0f, ui::hex(0x62f29c));
    if (!m.verb.empty()) {
        std::string v = "GOAL: " + m.verb;
        for (char& ch : v) ch = (char)std::toupper((unsigned char)ch);
        if (v.size() > 18) v = v.substr(0, 18);
        DrawTextEx(f, v.c_str(), {14, 214}, 20.0f, 1.0f, accent);
    }
    if (m.highscore && bestScore > 0) {
        std::string bs = "BEST: " + std::to_string(bestScore);
        DrawTextEx(f, bs.c_str(), {14, 242}, 20.0f, 1.0f, ui::hex(0x58d8ff));
    } else {
        std::string cr = "DEV: " + (m.creator.empty() ? std::string("PYX") : m.creator);
        for (char& ch : cr) ch = (char)std::toupper((unsigned char)ch);
        DrawTextEx(f, cr.c_str(), {14, 242}, 20.0f, 1.0f, ui::hex(0xa8bdd8));
    }

    // Retro barcode at bottom
    DrawRectangle(20, 290, W - 40, 48, ui::hex(0xeef2f8));
    unsigned h = hashName(m.folder);
    for (int x = 28; x < W - 28; x += 4) {
        h = h * 1664525u + 1013904223u;
        if ((h >> 24) & 1) DrawRectangle(x, 296, (h & 2) ? 4 : 2, 36, ui::hex(0x10141c));
    }
    DrawRectangleLinesEx({0, 0, (float)W, (float)H}, 2.0f, Color{255, 255, 255, 50});
    EndTextureMode();

    Image img = LoadImageFromTexture(rt.texture);
    ImageFlipVertical(&img);
    Texture2D tex = LoadTextureFromImage(img);
    UnloadImage(img);
    UnloadRenderTexture(rt);
    SetTextureFilter(tex, TEXTURE_FILTER_BILINEAR);
    return tex;
}
