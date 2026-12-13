#include "highscore_pc.h"
#include "audio.h"
#include "renderer.h"
#include "sound.h"
#include "ui.h"
#include "raymath.h"
#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdio>
#include <ctime>
#include <filesystem>
#include <fstream>
#include <sstream>

using namespace ui;

namespace {
constexpr const char* SEED_CHARS = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ";

uint32_t fnv1a(const std::string& s) {
    uint32_t h = 2166136261u;
    for (unsigned char c : s) {
        h ^= c;
        h *= 16777619u;
    }
    return h ? h : 1u;
}

uint32_t xorshift32(uint32_t& s) {
    s ^= s << 13;
    s ^= s >> 17;
    s ^= s << 5;
    return s;
}

std::string todayDate() {
    std::time_t now = std::time(nullptr);
    std::tm lt{};
#ifdef _WIN32
    localtime_s(&lt, &now);
#else
    localtime_r(&now, &lt);
#endif
    char buf[16];
    std::snprintf(buf, sizeof(buf), "%04d-%02d-%02d", lt.tm_year + 1900, lt.tm_mon + 1, lt.tm_mday);
    return buf;
}

std::string sanitizeField(std::string s) {
    for (char& c : s)
        if (c == '\t' || c == '\r' || c == '\n' || c == '|') c = ' ';
    return s;
}

std::string scoresFilePath() {
    namespace fs = std::filesystem;
    const char* appDir = GetApplicationDirectory();
    if (appDir && *appDir) {
        fs::path exe(appDir);
        if (fs::is_directory(exe / "discs")) return (exe / "highscores.txt").string();
        if (fs::is_directory(exe.parent_path() / "discs")) return (exe.parent_path() / "highscores.txt").string();
    }
    if (fs::is_directory("../baseball") || fs::is_directory("../beardtrimmer")) return "../../highscores.txt";
    return "highscores.txt";
}

std::string fitStr(const std::string& s, size_t n) {
    return s.size() <= n ? s : s.substr(0, n);
}

bool hitRect(Vector2 m, int x, int y, int w, int h) {
    return m.x >= x && m.x < x + w && m.y >= y && m.y < y + h;
}
}  // namespace

void HighScorePC::makeAssets() {
    if (made) return;
    boxMesh = GenMeshCube(1.0f, 1.0f, 1.0f);

    auto paintTex = [](int w, int h, auto drawFn) {
        RenderTexture2D rt = LoadRenderTexture(w, h);
        BeginTextureMode(rt);
        ClearBackground(BLACK);
        drawFn();
        EndTextureMode();
        Image img = LoadImageFromTexture(rt.texture);
        ImageFlipVertical(&img);
        Texture2D t = LoadTextureFromImage(img);
        UnloadImage(img);
        UnloadRenderTexture(rt);
        SetTextureFilter(t, TEXTURE_FILTER_POINT);
        SetTextureWrap(t, TEXTURE_WRAP_REPEAT);
        return t;
    };

    deskTex = paintTex(64, 64, [] {
        ClearBackground(hex(0x63432b));
        for (int i = 0; i < 4; i++) {
            DrawRectangle(0, i * 16, 64, 1, hex(0x3f2919));
            for (int k = 0; k < 10; k++) {
                DrawRectangle((k * 23 + i * 17) % 64, i * 16 + 2 + (k * 5) % 12,
                              8 + k % 6, 1, hex(k % 2 ? 0x543823 : 0x735036));
            }
        }
    });

    wallTex = paintTex(64, 64, [] {
        ClearBackground(hex(0x182238));
        for (int x = 0; x < 64; x += 16) {
            DrawRectangle(x, 0, 1, 64, hex(0x121a2c));
            DrawRectangle(x + 1, 0, 1, 64, hex(0x202d48));
        }
        DrawRectangle(0, 46, 64, 3, hex(0x303c58));
    });

    kbdTex = paintTex(128, 48, [] {
        ClearBackground(hex(0xd6d0c0));
        DrawRectangleLines(1, 1, 126, 46, hex(0x9a9484));
        // Function row
        for (int i = 0; i < 12; i++)
            DrawRectangle(6 + i * 9, 5, 7, 5, hex(0xb8b2a2));
        // Main typing rows
        for (int r = 0; r < 3; r++) {
            for (int c = 0; c < 13; c++) {
                DrawRectangle(6 + c * 9, 13 + r * 8, 7, 6, hex(0xe8e3d6));
                DrawRectangle(6 + c * 9, 18 + r * 8, 7, 1, hex(0xa8a292));
            }
        }
        // Spacebar row
        DrawRectangle(6, 37, 20, 6, hex(0xc8c2b2));
        DrawRectangle(30, 37, 58, 6, hex(0xe8e3d6));
        DrawRectangle(92, 37, 28, 6, hex(0xc8c2b2));
    });

    made = true;
}

void HighScorePC::unload() {
    if (made) {
        UnloadMesh(boxMesh);
        UnloadTexture(deskTex);
        UnloadTexture(wallTex);
        UnloadTexture(kbdTex);
        made = false;
    }
}

void HighScorePC::playClick(bool good) {
    static audio::Buffer bClick, bBad;
    if (!bClick) {
        SoundDef s;
        s.wave = W_PULSE;
        s.vol = 0.22f; s.attack = 0.002f; s.decay = 0.03f; s.sustain = 0.1f; s.release = 0.04f;
        s.steps = 4; s.bpm = 480;
        s.notes.push_back({0, 76, 1});
        bClick = std::make_shared<const std::vector<float>>(s.render(false));
    }
    if (!bBad) {
        SoundDef s;
        s.wave = W_SAW;
        s.vol = 0.22f; s.attack = 0.004f; s.decay = 0.08f; s.sustain = 0.2f; s.release = 0.1f;
        s.steps = 4; s.bpm = 320;
        s.notes.push_back({0, 48, 2});
        bBad = std::make_shared<const std::vector<float>>(s.render(false));
    }
    audio::play(good ? bClick : bBad, false, false, 0.7f);
}

std::string HighScorePC::rollFreshSeed(int n) const {
    uint32_t st = (uint32_t)std::time(nullptr) ^ (uint32_t)(GetTime() * 100000.0) ^ (uint32_t)(n * 2654435761u);
    if (!st) st = 1337u;
    std::string code = std::to_string(n) + "-";
    for (int i = 0; i < 5; i++) code.push_back(SEED_CHARS[xorshift32(st) % 32]);
    return code;
}

void HighScorePC::buildLineup(const std::string& seedStr) {
    lineup.clear();
    if (quickIndices.empty()) return;

    // Parse optional leading "<N>-" prefix from seed string
    int n = gameCount;
    size_t dash = seedStr.find('-');
    if (dash != std::string::npos && dash > 0 && dash <= 2) {
        int parsed = std::atoi(seedStr.substr(0, dash).c_str());
        if (parsed >= 1 && parsed <= 10) n = parsed;
    }
    int maxN = std::min(10, (int)quickIndices.size());
    n = std::clamp(n, 1, std::max(1, maxN));
    gameCount = n;
    runSeed = seedStr;

    // Deterministic Fisher-Yates shuffle seeded by runSeed
    std::vector<int> pool = quickIndices;
    uint32_t rng = fnv1a("PYX-PC:" + runSeed);
    for (int i = (int)pool.size() - 1; i > 0; i--) {
        int j = (int)(xorshift32(rng) % (uint32_t)(i + 1));
        std::swap(pool[i], pool[j]);
    }
    for (int k = 0; k < n && k < (int)pool.size(); k++) {
        const DiscMeta& dm = allDiscs[pool[k]];
        PcSlot slot;
        slot.folder = dm.folder;
        slot.title = dm.title;
        slot.discSeed = xorshift32(rng);
        if (slot.discSeed == 0) slot.discSeed = 1u;
        lineup.push_back(slot);
    }
}

void HighScorePC::loadScores() {
    entries.clear();
    std::ifstream in(scoresFilePath());
    std::string line;
    while (std::getline(in, line)) {
        if (line.empty() || line[0] == '#') continue;
        std::vector<std::string> cols;
        std::stringstream ss(line);
        std::string tok;
        while (std::getline(ss, tok, '\t')) cols.push_back(tok);

        if (!cols.empty() && cols[0] == "v2" && cols.size() >= 7) {
            PcScoreEntry e;
            e.seed = cols[1];
            e.count = std::atoi(cols[2].c_str());
            e.name = cols[3];
            e.totalScore = std::atoi(cols[4].c_str());
            e.date = cols[5];
            for (size_t i = 6; i < cols.size(); i++) {
                std::vector<std::string> p;
                std::stringstream ps(cols[i]);
                std::string t2;
                while (std::getline(ps, t2, '|')) p.push_back(t2);
                if (p.size() >= 3) {
                    PcSlot s;
                    s.folder = p[0];
                    s.title = p[1];
                    s.score = std::atoi(p[2].c_str());
                    if (p.size() >= 4) s.detail = p[3];
                    s.played = true;
                    e.slots.push_back(s);
                }
            }
            if (e.count <= 0) e.count = (int)e.slots.size();
            entries.push_back(e);
        } else if (cols.size() >= 14) {
            // Backwards-compatible load of legacy 3-game rows
            PcScoreEntry e;
            e.seed = cols[1];
            e.count = 3;
            e.name = cols[2];
            e.totalScore = std::atoi(cols[3].c_str());
            e.date = cols[4];
            for (int k = 0; k < 3; k++) {
                PcSlot s;
                s.folder = cols[5 + k * 3];
                s.title = cols[6 + k * 3];
                s.score = std::atoi(cols[7 + k * 3].c_str());
                if (cols.size() > (size_t)(14 + k)) s.detail = cols[14 + k];
                s.played = true;
                e.slots.push_back(s);
            }
            entries.push_back(e);
        }
    }
    std::sort(entries.begin(), entries.end(), [](const PcScoreEntry& a, const PcScoreEntry& b) {
        if (a.totalScore != b.totalScore) return a.totalScore > b.totalScore;
        return a.date > b.date;
    });
}

void HighScorePC::saveScore(const PcScoreEntry& e) {
    entries.push_back(e);
    std::sort(entries.begin(), entries.end(), [](const PcScoreEntry& a, const PcScoreEntry& b) {
        if (a.totalScore != b.totalScore) return a.totalScore > b.totalScore;
        return a.date > b.date;
    });
    std::ofstream out(scoresFilePath(), std::ios::app);
    if (!out) return;
    out << "v2\t" << sanitizeField(e.seed) << "\t" << e.count << "\t"
        << sanitizeField(e.name) << "\t" << e.totalScore << "\t" << e.date;
    for (const PcSlot& s : e.slots) {
        out << "\t" << sanitizeField(s.folder) << "|" << sanitizeField(s.title)
            << "|" << s.score << "|" << sanitizeField(s.detail);
    }
    out << "\n";
}

std::vector<int> HighScorePC::filteredEntries() const {
    std::vector<int> idx;
    for (int i = 0; i < (int)entries.size(); i++) {
        if (boardFilter == 0 && entries[i].count != gameCount) continue;
        if (boardFilter == 1 && !runSeed.empty() && entries[i].seed != runSeed) continue;
        idx.push_back(i);
    }
    return idx;
}

void HighScorePC::open(Renderer* r, const std::vector<std::string>& discFolders) {
    R = r;
    if (R) R->resetFrameState();
    makeAssets();
    allDiscs.clear();
    quickIndices.clear();
    for (const std::string& f : discFolders) {
        DiscMeta m = readDiscMeta(f);
        int idx = (int)allDiscs.size();
        if (m.highscore) quickIndices.push_back(idx);
        allDiscs.push_back(m);
    }
    loadScores();
    active = false;
    runIdx = 0;
    seedFocused = false;
    resultSaved = false;
    savedRank = -1;
    boardScroll = 0;
    state = SIT_IN;
    time = 0.0f;
}

int HighScorePC::combinedScore() const {
    int sum = 0;
    for (const PcSlot& s : lineup) sum += s.score;
    return sum;
}

void HighScorePC::recordDiscScore(int score, const std::string& detail) {
    if (!active || runIdx < 0 || runIdx >= (int)lineup.size()) return;
    lineup[runIdx].played = true;
    lineup[runIdx].score = std::max(0, score);
    lineup[runIdx].detail = detail;
    runIdx++;
    if (runIdx >= (int)lineup.size()) {
        active = false;
        resultSaved = false;
        savedRank = -1;
        state = RESULTS;
        time = 0.0f;
        playClick(true);
    } else {
        state = INTERMISSION;
        time = 0.0f;
        playClick(true);
    }
}

void HighScorePC::abortRun() {
    active = false;
    runIdx = 0;
    state = SETUP;
    time = 0.0f;
}

void HighScorePC::debugState(const std::string& s) {
    if (s == "setup") { state = SETUP; time = 1.0f; }
    else if (s == "board") { state = BOARD; time = 1.0f; }
    else if (s == "results") {
        buildLineup(rollFreshSeed(3));
        for (auto& sl : lineup) { sl.played = true; sl.score = 4200; sl.detail = "CLEAR"; }
        state = RESULTS; time = 1.0f;
    }
}

void HighScorePC::drawDesk3D() {
    R->clearColor = hex(0x0d121d);
    R->fogColor = hex(0x0d121d);
    R->fogNear = 7.0f;
    R->fogFar = 16.0f;
    R->lightDir = {-0.30f, -0.92f, -0.42f};
    R->ambient = 0.56f;
    R->warp = 0.0f;
    R->wobble = 0.0f;

    float k = state == SIT_IN ? std::clamp(time / 0.40f, 0.0f, 1.0f) : 1.0f;
    float s = k * k * (3.0f - 2.0f * k);
    R->camera.position = {0.0f, 1.56f - 0.18f * s, 3.05f - 0.67f * s};
    R->camera.target = {0.0f, 1.24f, 0.0f};
    R->camera.up = {0.0f, 1.0f, 0.0f};
    R->camera.fovy = 52.0f - 4.0f * s;
    R->camera.projection = CAMERA_PERSPECTIVE;

    auto drawBox = [&](Vector3 pos, Vector3 sz, Color c) {
        Matrix m = MatrixMultiply(MatrixScale(sz.x, sz.y, sz.z), MatrixTranslate(pos.x, pos.y, pos.z));
        R->mesh(&boxMesh, m, c, 0);
    };
    auto drawBoxTex = [&](Vector3 pos, Vector3 sz, Color c, Texture2D tex) {
        Matrix m = MatrixMultiply(MatrixScale(sz.x, sz.y, sz.z), MatrixTranslate(pos.x, pos.y, pos.z));
        R->meshTex(&boxMesh, m, c, tex);
    };

    // Wood-grain computer desk & paneled backdrop wall
    drawBoxTex({0.0f, 0.62f, 0.45f}, {5.2f, 0.14f, 2.4f}, WHITE, deskTex);
    drawBoxTex({0.0f, 1.95f, -0.95f}, {6.4f, 3.4f, 0.16f}, WHITE, wallTex);

    // Chunky 90s beige CRT monitor swivel stand & neck
    drawBox({0.0f, 0.72f, -0.10f}, {1.20f, 0.09f, 0.80f}, hex(0xb5afa0));
    drawBox({0.0f, 0.80f, -0.14f}, {0.68f, 0.12f, 0.56f}, hex(0x8c8678));

    // Main beige CRT cabinet + rear cathode tube + top vents
    drawBox({0.0f, 1.46f, -0.20f}, {2.04f, 1.48f, 0.76f}, hex(0xd8d2c0));
    drawBox({0.0f, 1.48f, -0.78f}, {1.46f, 1.12f, 0.46f}, hex(0xbcb6a6));
    for (int i = -2; i <= 2; i++)
        drawBox({i * 0.28f, 2.21f, -0.24f}, {0.16f, 0.02f, 0.44f}, hex(0x888274));

    // Recessed dark bezel & chin controls
    drawBox({0.0f, 1.50f, 0.16f}, {1.88f, 1.30f, 0.06f}, hex(0x22262e));
    // Lower beige chin bar with brand badge, dials & glowing green power LED
    drawBox({0.0f, 0.81f, 0.17f}, {1.98f, 0.16f, 0.06f}, hex(0xccc6b4));
    drawBox({-0.66f, 0.81f, 0.21f}, {0.36f, 0.06f, 0.02f}, hex(0x363b46));
    drawBox({0.46f, 0.81f, 0.21f}, {0.07f, 0.06f, 0.03f}, hex(0x888274));
    drawBox({0.60f, 0.81f, 0.21f}, {0.07f, 0.06f, 0.03f}, hex(0x888274));
    drawBox({0.78f, 0.81f, 0.21f}, {0.06f, 0.05f, 0.03f}, hex(0x4aff84));

    // Beige PC tower to the right (floppy drive, CD-ROM, power button, LEDs)
    drawBox({1.46f, 1.24f, -0.18f}, {0.58f, 1.10f, 0.86f}, hex(0xcac4b2));
    drawBox({1.46f, 1.58f, 0.26f}, {0.46f, 0.12f, 0.03f}, hex(0x9e9888));  // CD drive
    drawBox({1.46f, 1.41f, 0.26f}, {0.38f, 0.05f, 0.03f}, hex(0x282c34));  // 3.5" floppy slot
    drawBox({1.34f, 1.12f, 0.26f}, {0.08f, 0.08f, 0.03f}, hex(0x8a8474));  // power btn
    drawBox({1.54f, 1.12f, 0.26f}, {0.04f, 0.04f, 0.03f}, hex(0x4aff84));  // green LED

    // Detailed mechanical keyboard + mousepad + mouse on foreground desk
    drawBoxTex({-0.08f, 0.72f, 0.82f}, {1.26f, 0.06f, 0.44f}, WHITE, kbdTex);
    drawBox({0.92f, 0.695f, 0.84f}, {0.42f, 0.01f, 0.42f}, hex(0x1f3458));  // blue mousepad
    drawBox({0.92f, 0.725f, 0.82f}, {0.16f, 0.05f, 0.24f}, hex(0xd4cebe));  // beige mouse
}

// Shared CRT glass screen bounds inside the 3D beige monitor bezel
namespace {
constexpr int SCR_X = 52;
constexpr int SCR_Y = 20;
constexpr int SCR_W = 216;
constexpr int SCR_H = 146;

void drawCrtGlassBackdrop(Renderer* R) {
    // Inner monitor glass shadow + phosphor-green CRT screen
    R->rect(SCR_X - 2, SCR_Y - 2, SCR_W + 4, SCR_H + 4, hex(0x14181e));
    R->rect(SCR_X, SCR_Y, SCR_W, SCR_H, hex(0x07140e));
    for (int y = SCR_Y; y < SCR_Y + SCR_H; y += 3) {
        R->rect(SCR_X, y, SCR_W, 1, Color{24, 64, 44, 24});
    }
    R->rect(SCR_X, SCR_Y, SCR_W, 1, hex(0x1e4a34));
    R->rect(SCR_X, SCR_Y + SCR_H - 1, SCR_W, 1, hex(0x1e4a34));
}
}  // namespace

void HighScorePC::drawSetupUI(Vector2 m) {
    drawCrtGlassBackdrop(R);

    // Minimal DOS/PC prompt header
    R->rect(SCR_X, SCR_Y, SCR_W, 18, hex(0x0e2a1d));
    R->rect(SCR_X, SCR_Y + 17, SCR_W, 1, hex(0x2e7854));
    queueCrispText("C:\\PYX> HIGHSCORE", (float)(SCR_X + 7), (float)(SCR_Y + 4), 10.0f, hex(0x62f29c), false);

    // Subtle [SCORES] button top-right of terminal
    bool hovBoard = hitRect(m, SCR_X + SCR_W - 56, SCR_Y + 2, 52, 13);
    R->rect(SCR_X + SCR_W - 56, SCR_Y + 2, 52, 13, hovBoard ? hex(0x286e4e) : hex(0x143828));
    queueCrispText("SCORES", (float)(SCR_X + SCR_W - 30), (float)(SCR_Y + 4), 8.5f, hovBoard ? hex(0xffe058) : hex(0x9ce6bd), true);

    // Field 1: GAMES (number of games)
    int y1 = SCR_Y + 34;
    queueCrispText("GAMES:", (float)(SCR_X + 14), (float)(y1 + 4), 11.0f, hex(0x88e6b4), false);

    bool hovMinus = hitRect(m, SCR_X + 86, y1, 24, 22);
    bool hovPlus = hitRect(m, SCR_X + 162, y1, 24, 22);
    R->rect(SCR_X + 86, y1, 24, 22, hovMinus ? hex(0x2e7856) : hex(0x123224));
    R->rect(SCR_X + 114, y1, 44, 22, hex(0x040b08));
    R->rect(SCR_X + 114, y1, 44, 1, hex(0x2c6648));
    R->rect(SCR_X + 114, y1 + 21, 44, 1, hex(0x2c6648));
    R->rect(SCR_X + 162, y1, 24, 22, hovPlus ? hex(0x2e7856) : hex(0x123224));

    queueCrispText("-", (float)(SCR_X + 98), (float)(y1 + 3), 13.0f, WHITE, true);
    queueCrispText(std::to_string(gameCount), (float)(SCR_X + 136), (float)(y1 + 4), 13.0f, hex(0xffe058), true);
    queueCrispText("+", (float)(SCR_X + 174), (float)(y1 + 3), 13.0f, WHITE, true);

    // Field 2: SEED
    int y2 = SCR_Y + 70;
    queueCrispText("SEED:", (float)(SCR_X + 14), (float)(y2 + 4), 11.0f, hex(0x88e6b4), false);

    bool hovSeed = hitRect(m, SCR_X + 68, y2, 134, 22);
    R->rect(SCR_X + 68, y2, 134, 22, seedFocused ? hex(0x102c20) : (hovSeed ? hex(0x0c2218) : hex(0x040b08)));
    Color sb = seedFocused ? hex(0xffe058) : hex(0x2c6648);
    R->rect(SCR_X + 68, y2, 134, 1, sb);
    R->rect(SCR_X + 68, y2 + 21, 134, 1, sb);
    R->rect(SCR_X + 68, y2, 1, 22, sb);
    R->rect(SCR_X + 201, y2, 1, 22, sb);

    bool blink = ((int)(time * 2.5f) % 2 == 0);
    std::string disp = seedInput.empty()
        ? (seedFocused ? (blink ? "_" : "") : "RANDOM")
        : (seedInput + (seedFocused && blink ? "_" : ""));
    queueCrispText(disp, (float)(SCR_X + 75), (float)(y2 + 5), 11.0f,
                   seedInput.empty() ? (seedFocused ? hex(0xffe058) : hex(0x4b7a60)) : hex(0xffe058), false);

    // START button
    int y3 = SCR_Y + 106;
    bool hovStart = hitRect(m, SCR_X + 36, y3, 144, 24);
    R->rect(SCR_X + 36, y3, 144, 24, hovStart ? hex(0x36a068) : hex(0x1d6842));
    R->rect(SCR_X + 36, y3, 144, 2, hex(0xffe058));
    queueCrispText("START RUN  [ENTER]", (float)(SCR_X + 108), (float)(y3 + 6), 10.5f, WHITE, true);

    // Subtle ESC hint at bottom of terminal
    queueCrispText("ESC: STAND UP", 160.0f, 154.0f, 7.5f, hex(0x4b7a60), true);
}

void HighScorePC::drawBoardUI(Vector2 m) {
    drawCrtGlassBackdrop(R);

    R->rect(SCR_X, SCR_Y, SCR_W, 18, hex(0x0e2a1d));
    R->rect(SCR_X, SCR_Y + 17, SCR_W, 1, hex(0x2e7854));
    queueCrispText("C:\\PYX> SCORES", (float)(SCR_X + 7), (float)(SCR_Y + 4), 10.0f, hex(0xffe058), false);

    bool hovBack = hitRect(m, SCR_X + SCR_W - 44, SCR_Y + 2, 40, 13);
    R->rect(SCR_X + SCR_W - 44, SCR_Y + 2, 40, 13, hovBack ? hex(0x286e4e) : hex(0x143828));
    queueCrispText("BACK", (float)(SCR_X + SCR_W - 24), (float)(SCR_Y + 4), 8.5f, WHITE, true);

    // Filter pills
    const char* flbls[3] = {"SAME N", "SEED", "ALL"};
    for (int i = 0; i < 3; i++) {
        int bx = SCR_X + 8 + i * 68;
        bool on = (boardFilter == i);
        bool hov = hitRect(m, bx, SCR_Y + 22, 64, 14);
        R->rect(bx, SCR_Y + 22, 64, 14, on ? hex(0x246848) : (hov ? hex(0x16402c) : hex(0x0c2018)));
        queueCrispText(flbls[i], (float)(bx + 32), (float)(SCR_Y + 24), 8.5f, on ? hex(0xffe058) : hex(0x88caa6), true);
    }

    auto list = filteredEntries();
    R->rect(SCR_X + 6, SCR_Y + 40, SCR_W - 12, 1, hex(0x224c38));
    if (list.empty()) {
        queueCrispText("NO SAVED RUNS YET", (float)(SCR_X + SCR_W / 2), (float)(SCR_Y + 80), 10.5f, hex(0x6ca486), true);
    } else {
        int maxRows = 6;
        boardScroll = std::clamp(boardScroll, 0, std::max(0, (int)list.size() - maxRows));
        for (int r = 0; r < maxRows && boardScroll + r < (int)list.size(); r++) {
            const PcScoreEntry& e = entries[list[boardScroll + r]];
            int ry = SCR_Y + 44 + r * 15;
            bool hov = hitRect(m, SCR_X + 6, ry, SCR_W - 12, 14);
            if (hov) R->rect(SCR_X + 6, ry, SCR_W - 12, 14, hex(0x16382a));
            Color col = (boardScroll + r == 0) ? hex(0xffe058) : hex(0xd4f4e2);
            std::string left = std::to_string(boardScroll + r + 1) + ". " + fitStr(e.name, 8);
            std::string mid = std::to_string(e.totalScore);
            std::string right = fitStr(e.seed, 8);
            queueCrispText(left, (float)(SCR_X + 10), (float)(ry + 2), 9.0f, col, false);
            queueCrispText(mid, (float)(SCR_X + 114), (float)(ry + 2), 9.0f, hex(0x62f29c), true);
            queueCrispText(right, (float)(SCR_X + 178), (float)(ry + 2), 8.5f, hex(0x58d8ff), true);
        }
    }
    queueCrispText("CLICK A ROW TO LOAD SEED", 160.0f, 173.0f, 8.0f, hex(0x8ea4be), true);
}

void HighScorePC::drawIntermissionUI(Vector2 m) {
    drawCrtGlassBackdrop(R);
    R->rect(SCR_X, SCR_Y, SCR_W, 18, hex(0x0e2a1d));
    std::string hdr = "SEED " + runSeed + "  (" + std::to_string(runIdx) + "/" + std::to_string(lineup.size()) + ")";
    queueCrispText(hdr, (float)(SCR_X + SCR_W / 2), (float)(SCR_Y + 4), 9.5f, hex(0x58d8ff), true);

    std::string tot = "SCORE: " + std::to_string(combinedScore());
    queueCrispText(tot, (float)(SCR_X + SCR_W / 2), (float)(SCR_Y + 26), 13.0f, hex(0xffe058), true);

    if (runIdx > 0) {
        const PcSlot& prev = lineup[runIdx - 1];
        std::string p = "LAST: " + fitStr(prev.title, 14) + "  +" + std::to_string(prev.score);
        queueCrispText(p, (float)(SCR_X + SCR_W / 2), (float)(SCR_Y + 46), 9.0f, hex(0x62f29c), true);
    }

    const PcSlot& next = lineup[runIdx];
    R->rect(SCR_X + 14, SCR_Y + 64, SCR_W - 28, 38, hex(0x10281e));
    R->rect(SCR_X + 14, SCR_Y + 64, SCR_W - 28, 1, hex(0x2e7854));
    queueCrispText("NEXT GAME (" + std::to_string(runIdx + 1) + "/" + std::to_string(lineup.size()) + ")",
                   (float)(SCR_X + SCR_W / 2), (float)(SCR_Y + 68), 8.5f, hex(0x9ce6bd), true);
    queueCrispText(fitStr(next.title, 20), (float)(SCR_X + SCR_W / 2), (float)(SCR_Y + 82), 11.5f, hex(0xffe058), true);

    bool hovGo = hitRect(m, SCR_X + 36, SCR_Y + 112, 144, 24);
    R->rect(SCR_X + 36, SCR_Y + 112, 144, 24, hovGo ? hex(0x36a068) : hex(0x1d6842));
    queueCrispText("PLAY NEXT  [ENTER]", (float)(SCR_X + 108), (float)(SCR_Y + 118), 10.0f, WHITE, true);
}

void HighScorePC::drawResultsUI(Vector2 m) {
    drawCrtGlassBackdrop(R);
    R->rect(SCR_X, SCR_Y, SCR_W, 18, hex(0x0e2a1d));
    queueCrispText("RUN COMPLETE  //  SEED " + runSeed, (float)(SCR_X + SCR_W / 2), (float)(SCR_Y + 4), 9.0f, hex(0x58d8ff), true);

    std::string sc = std::to_string(combinedScore()) + " PTS";
    queueCrispText(sc, (float)(SCR_X + SCR_W / 2), (float)(SCR_Y + 22), 15.0f, hex(0xffe058), true);

    int showN = std::min(4, (int)lineup.size());
    for (int i = 0; i < showN; i++) {
        const PcSlot& sl = lineup[i];
        int ry = SCR_Y + 44 + i * 13;
        queueCrispText(fitStr(sl.title, 15), (float)(SCR_X + 12), (float)ry, 8.5f, hex(0xd4f4e2), false);
        queueCrispText(std::to_string(sl.score), (float)(SCR_X + SCR_W - 26), (float)ry, 8.5f, hex(0xffe058), true);
    }

    if (!resultSaved) {
        int ny = SCR_Y + 98;
        queueCrispText("NAME:", (float)(SCR_X + 10), (float)(ny + 3), 9.0f, hex(0x9ce6bd), false);
        R->rect(SCR_X + 48, ny, 96, 16, hex(0x040b08));
        R->rect(SCR_X + 48, ny, 96, 1, hex(0xffe058));
        std::string nm = playerName + (((int)(time * 3) % 2 == 0) ? "_" : "");
        queueCrispText(nm, (float)(SCR_X + 52), (float)(ny + 3), 9.5f, WHITE, false);
        bool hovSave = hitRect(m, SCR_X + 150, ny, 56, 16);
        R->rect(SCR_X + 150, ny, 56, 16, hovSave ? hex(0x36a068) : hex(0x1d6842));
        queueCrispText("SAVE", (float)(SCR_X + 178), (float)(ny + 3), 9.0f, WHITE, true);
    } else {
        queueCrispText("SAVED!", (float)(SCR_X + SCR_W / 2), (float)(SCR_Y + 100), 10.0f, hex(0x62f29c), true);
    }

    int by = SCR_Y + 120;
    bool hovReplay = hitRect(m, SCR_X + 12, by, 92, 20);
    bool hovMenu = hitRect(m, SCR_X + 112, by, 92, 20);
    R->rect(SCR_X + 12, by, 92, 20, hovReplay ? hex(0x2e7856) : hex(0x184230));
    queueCrispText("REPLAY", (float)(SCR_X + 58), (float)(by + 5), 9.5f, hex(0xffe058), true);
    R->rect(SCR_X + 112, by, 92, 20, hovMenu ? hex(0x2e5878) : hex(0x183044));
    queueCrispText("NEW RUN", (float)(SCR_X + 158), (float)(by + 5), 9.5f, WHITE, true);
}

HighScorePC::Result HighScorePC::handleSetupInput(Vector2 m) {
    if (IsKeyPressed(KEY_ESCAPE)) return EXIT_PC;
    bool click = IsMouseButtonPressed(MOUSE_BUTTON_LEFT);

    if (click && hitRect(m, SCR_X + SCR_W - 56, SCR_Y + 2, 52, 13)) {
        playClick(true); seedFocused = false; state = BOARD; return NONE;
    }

    int y1 = SCR_Y + 34;
    int y2 = SCR_Y + 70;
    int y3 = SCR_Y + 106;
    int maxN = std::min(10, std::max(1, (int)quickIndices.size()));

    if ((click && hitRect(m, SCR_X + 86, y1, 24, 22)) || (!seedFocused && keyRep(KEY_LEFT))) {
        gameCount = std::max(1, gameCount - 1);
        playClick(true);
    }
    if ((click && hitRect(m, SCR_X + 162, y1, 24, 22)) || (!seedFocused && keyRep(KEY_RIGHT))) {
        gameCount = std::min(maxN, gameCount + 1);
        playClick(true);
    }
    if (IsKeyPressed(KEY_TAB)) {
        seedFocused = !seedFocused;
        playClick(true);
    }

    if (click) {
        if (hitRect(m, SCR_X + 68, y2, 134, 22)) { seedFocused = true; playClick(true); }
        else seedFocused = false;
    }

    if (seedFocused) {
        int ch = GetCharPressed();
        while (ch > 0) {
            if ((ch >= '0' && ch <= '9') || (ch >= 'a' && ch <= 'z') || (ch >= 'A' && ch <= 'Z') || ch == '-') {
                if (seedInput.size() < 12) seedInput.push_back((char)std::toupper(ch));
            }
            ch = GetCharPressed();
        }
        if (keyRep(KEY_BACKSPACE) && !seedInput.empty()) seedInput.pop_back();
    }

    bool go = (click && hitRect(m, SCR_X + 36, y3, 144, 24)) || IsKeyPressed(KEY_ENTER);
    if (go && !quickIndices.empty()) {
        std::string sd = seedInput.empty() ? rollFreshSeed(gameCount) : seedInput;
        buildLineup(sd);
        if (!lineup.empty()) {
            active = true;
            runIdx = 0;
            playClick(true);
            return LAUNCH_DISC;
        }
    }
    return NONE;
}

HighScorePC::Result HighScorePC::handleBoardInput(Vector2 m) {
    if (IsKeyPressed(KEY_ESCAPE)) { state = SETUP; return NONE; }
    bool click = IsMouseButtonPressed(MOUSE_BUTTON_LEFT);
    if (click && hitRect(m, SCR_X + SCR_W - 44, SCR_Y + 2, 40, 13)) { playClick(true); state = SETUP; return NONE; }
    for (int i = 0; i < 3; i++) {
        int bx = SCR_X + 8 + i * 68;
        if (click && hitRect(m, bx, SCR_Y + 22, 64, 14)) {
            boardFilter = i;
            boardScroll = 0;
            playClick(true);
        }
    }
    float wheel = GetMouseWheelMove();
    if (wheel < 0) boardScroll++;
    if (wheel > 0 && boardScroll > 0) boardScroll--;

    auto list = filteredEntries();
    if (click) {
        for (int r = 0; r < 6 && boardScroll + r < (int)list.size(); r++) {
            int ry = SCR_Y + 44 + r * 15;
            if (hitRect(m, SCR_X + 6, ry, SCR_W - 12, 14)) {
                const PcScoreEntry& e = entries[list[boardScroll + r]];
                seedInput = e.seed;
                gameCount = std::clamp(e.count, 1, 10);
                state = SETUP;
                playClick(true);
                break;
            }
        }
    }
    return NONE;
}

HighScorePC::Result HighScorePC::handleIntermissionInput(Vector2 m) {
    if (IsKeyPressed(KEY_ESCAPE)) { abortRun(); return NONE; }
    bool click = IsMouseButtonPressed(MOUSE_BUTTON_LEFT);
    if (time > 0.35f && ((click && hitRect(m, SCR_X + 36, SCR_Y + 112, 144, 24)) || IsKeyPressed(KEY_SPACE) || IsKeyPressed(KEY_ENTER))) {
        playClick(true);
        return LAUNCH_DISC;
    }
    return NONE;
}

HighScorePC::Result HighScorePC::handleResultsInput(Vector2 m) {
    if (IsKeyPressed(KEY_ESCAPE)) { state = SETUP; return NONE; }
    bool click = IsMouseButtonPressed(MOUSE_BUTTON_LEFT);
    int ny = SCR_Y + 98;
    int by = SCR_Y + 120;

    if (!resultSaved) {
        int ch = GetCharPressed();
        while (ch > 0) {
            if ((ch >= '0' && ch <= '9') || (ch >= 'a' && ch <= 'z') || (ch >= 'A' && ch <= 'Z') || ch == '_' || ch == '-' || ch == ' ') {
                if (playerName.size() < 12) playerName.push_back((char)std::toupper(ch));
            }
            ch = GetCharPressed();
        }
        if (keyRep(KEY_BACKSPACE) && !playerName.empty()) playerName.pop_back();
        if ((click && hitRect(m, SCR_X + 150, ny, 56, 16)) || IsKeyPressed(KEY_ENTER)) {
            PcScoreEntry e;
            e.seed = runSeed;
            e.count = (int)lineup.size();
            e.name = playerName.empty() ? "PLAYER" : playerName;
            e.totalScore = combinedScore();
            e.date = todayDate();
            e.slots = lineup;
            saveScore(e);
            resultSaved = true;
            playClick(true);
        }
    }

    if (click && hitRect(m, SCR_X + 12, by, 92, 20)) {
        buildLineup(runSeed);
        if (!lineup.empty()) {
            active = true;
            runIdx = 0;
            playClick(true);
            return LAUNCH_DISC;
        }
    }
    if (click && hitRect(m, SCR_X + 112, by, 92, 20)) {
        seedInput.clear();
        state = SETUP;
        playClick(true);
    }
    return NONE;
}

HighScorePC::Result HighScorePC::frame() {
    float dt = std::min(GetFrameTime(), 0.05f);
    time += dt;
    Vector2 m = ui::mouse(SCREEN_W, SCREEN_H);

    Result res = NONE;
    if (state == SIT_IN) {
        if (time >= 0.45f) { state = SETUP; time = 0.0f; }
    } else if (state == SETUP) {
        res = handleSetupInput(m);
    } else if (state == BOARD) {
        res = handleBoardInput(m);
    } else if (state == INTERMISSION) {
        res = handleIntermissionInput(m);
    } else if (state == RESULTS) {
        res = handleResultsInput(m);
    }

    drawDesk3D();
    if (state == SETUP) drawSetupUI(m);
    else if (state == BOARD) drawBoardUI(m);
    else if (state == INTERMISSION) drawIntermissionUI(m);
    else if (state == RESULTS) drawResultsUI(m);
    R->flush();
    return res;
}
