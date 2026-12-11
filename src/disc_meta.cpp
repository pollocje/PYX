#include "disc_meta.h"
#include "ui.h"
#include <algorithm>
#include <cctype>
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
