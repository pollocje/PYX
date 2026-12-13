// PYX - a tiny PSX-style 3D fantasy console with Python scripting.
//
// usage: pyx [disc_dir] [--run] [--shot out.png]
//   Editor:  Cmd/Ctrl+R run   Cmd/Ctrl+S save   Cmd/Ctrl+1..4 switch tab
//   Game:    Esc back to editor
//   Editor:  F10 switch editor resolution (1X / 2X)   Anywhere: F11 fullscreen
#include "code_editor.h"
#include "map_editor.h"
#include "model_editor.h"
#include "sound_editor.h"
#include "paint_editor.h"
#include "fx_editor.h"
#include "disc_case.h"
#include "highscore.h"
#include "highscore_pc.h"
#include "hub2.h"
#include "boot.h"
#include "splash.h"
#include "sound.h"
#include <algorithm>
#include "audio.h"
#include "discfile.h"
#include "raylib.h"
#include "renderer.h"
#include "script.h"
#include "ui.h"
#include <cstdlib>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <string>
#include <system_error>

using namespace ui;

namespace {

enum class Mode { Editor, Game, Discs, Boot, Splash, Hub, Hub2, PC };
enum Tab { TAB_CODE, TAB_MAP, TAB_MODEL, TAB_SOUND, TAB_PAINT, TAB_FX, TAB_COUNT };
const char* TAB_NAMES[TAB_COUNT] = {"CODE", "MAP", "MODEL", "SOUND", "PAINT", "FX"};
const char* TAB_BLURB[TAB_COUNT] = {"", "", "", "", "", ""};

constexpr int SIDEBAR_W = 64;
const char* MAIN_PY = "main.py";
const char* MAP_FILE = "map.txt";

// The chosen editor resolution is remembered in Documents/PYX/settings.txt.
std::filesystem::path settingsPath() {
    const char* home = std::getenv("HOME");
    if (!home) home = std::getenv("USERPROFILE");
    if (!home) return {};
    return std::filesystem::path(home) / "Documents" / "PYX" / "settings.txt";
}

int loadResSetting() {
    std::ifstream in(settingsPath());
    std::string key;
    int v = 1;
    return (in >> key >> v) && key == "res" && v == 2 ? 2 : 1;
}

void saveResSetting(int scale) {
    std::filesystem::path p = settingsPath();
    if (p.empty()) return;
    std::error_code ec;
    std::filesystem::create_directories(p.parent_path(), ec);
    std::ofstream(p) << "res " << scale << "\n";
}

struct App {
    Renderer renderer;
    CodeEditor code;
    MapEditor mapEd;
    ModelEditor modelEd;
    SoundEditor soundEd;
    PaintEditor paintEd;
    FxEditor fxEd;
    DiscCase discCase;
    HighScoreHub hub;
    HighScorePC pc;
    Hub2 hub2;
    RenderTexture2D crtPreviewRt{};
    bool hub2PreviewLoaded = false;
    BootScreen boot;
    StudioSplash splash;
    bool fromDiscs = false;     // Esc in the game goes back to the disc case
    bool fromHub = false;       // closing the disc case returns to the 3D desk
    bool fromHub2 = false;      // exiting a game zooms back out of CRT into Hub 2.0
    bool inChallenge = false;   // running a disc in High Score Challenge
    bool inPcChallenge = false; // challenge belongs to Computer High Score Mode (HighScorePC)
    bool challengePaused = false;
    int pauseSel = 0;
    float challengeDoneTimer = 0;
    RenderTexture2D canvas{};
    Mode mode = Mode::Editor;
    int tab = TAB_CODE;
    std::string discName;
    long mtime = 0;
    float pollTimer = 0;
    bool quitArmed = false;
    bool discMenu = false;
    bool wantDiscs = false;     // applied between frames
    bool wantHub = false;       // applied between frames
    bool wantHub2 = false;      // applied between frames
    bool wantPc = false;        // applied between frames
    bool wantCrt = false;       // open directly into the CRT screen
    bool wantResToggle = false; // applied between frames
    std::vector<std::string> discs;
    std::string toastMsg;
    bool toastBad = false;
    double toastTime = -100;

    void toast(const std::string& msg, bool bad = false) {
        toastMsg = msg;
        toastBad = bad;
        toastTime = GetTime();
    }

    void drawToast() {
        double age = GetTime() - toastTime;
        if (age > 4.0 || toastMsg.empty()) return;
        std::string msg = toastMsg.size() > 56 ? toastMsg.substr(0, 55) + "." : toastMsg;
        int w = monoWidth(msg) + 16, x = SIDEBAR_W + (EDIT_W - SIDEBAR_W - w) / 2, y = EDIT_H - 40;
        DrawRectangle(x, y, w, 18, toastBad ? hex(0x7a2434) : hex(0x1f5a3a));
        mono(msg, x + 8, y + 3, WHITE);
    }

    // ---- editor resolution ----
    void setRes(int scale) {
        int mon = GetCurrentMonitor();
        Vector2 mp = GetMonitorPosition(mon);
        int mw = GetMonitorWidth(mon), mh = GetMonitorHeight(mon);
        const int chrome = 110;  // menu bar / title bar / taskbar
        bool big = scale == 2 && mw >= BIG_W && mh >= BIG_H + chrome;
        EDIT_W = big ? BIG_W : BASE_W * scale;
        EDIT_H = big ? BIG_H : BASE_H * scale;

        // 1X is shown doubled, 2X pixel for pixel; grow/shrink the window around its center
        int ww = big ? BIG_W : BASE_W * 2, wh = big ? BIG_H : BASE_H * 2;
        bool fixedSize = IsWindowState(FLAG_BORDERLESS_WINDOWED_MODE) || IsWindowFullscreen() || IsWindowMaximized();
        if (!fixedSize && (ww != GetScreenWidth() || wh != GetScreenHeight())) {
            Vector2 p = GetWindowPosition();
            int x = (int)p.x + (GetScreenWidth() - ww) / 2, y = (int)p.y + (GetScreenHeight() - wh) / 2;
            x = std::clamp(x, (int)mp.x, std::max((int)mp.x, (int)mp.x + mw - ww));
            y = std::clamp(y, (int)mp.y + 66, std::max((int)mp.y + 66, (int)mp.y + mh - wh));
            SetWindowSize(ww, wh);
            SetWindowPosition(x, y);
        }
        if (canvas.id) UnloadRenderTexture(canvas);
        canvas = LoadRenderTexture(EDIT_W, EDIT_H);
        SetTextureFilter(canvas.texture, TEXTURE_FILTER_POINT);
    }

    void applyResToggle() {
        if (!wantResToggle) return;
        wantResToggle = false;
        setRes(resScale() == 1 ? 2 : 1);
        saveResSetting(resScale());
    }

    // ---- export / import (.pyxdisc) ----
    void exportCurrentDisc() {
        saveAll();
        std::filesystem::path discDir = GetWorkingDirectory();
        std::filesystem::path out = discfile::exportDir(discDir.parent_path()) / (discName + ".pyxdisc");
        std::string err;
        if (discfile::exportDisc(discDir, out, err)) {
            toast("exported " + out.filename().string() + " to " + out.parent_path().filename().string());
            discfile::reveal(out);
        } else {
            toast("export failed: " + err, true);
        }
    }

    void importDiscFile(const std::string& file) {
        std::string name, err;
        std::filesystem::path discsDir = std::filesystem::path(GetWorkingDirectory()).parent_path();
        if (!discfile::importDisc(file, discsDir, name, err)) { toast("import failed: " + err, true); return; }
        switchDisc(name);
        toast("imported " + name);
    }

    void handleDroppedFiles() {
        if (!IsFileDropped()) return;
        FilePathList dropped = LoadDroppedFiles();
        std::vector<std::string> paths;
        for (unsigned i = 0; i < dropped.count; i++) paths.push_back(dropped.paths[i]);
        UnloadDroppedFiles(dropped);
        for (const std::string& p : paths) {
            if (IsFileExtension(p.c_str(), ".pyxdisc;.pyxcart")) importDiscFile(p);  // .pyxcart = the old name
            else toast("drop a .pyxdisc file to import a disc", true);
        }
    }

    // ---- discs ----
    // (Re)load every editor from the disc in the current directory.
    void loadDisc() {
        discName = GetFileName(GetWorkingDirectory());
        SetWindowTitle(("PYX - " + discName).c_str());
        renderer.loadTextures();
        code = CodeEditor{};
        code.load(MAIN_PY);
        mtime = GetFileModTime(MAIN_PY);
        mapEd.unload();
        mapEd = MapEditor{};
        mapEd.init(&renderer, MAP_FILE);
        modelEd = ModelEditor{};
        modelEd.init(&renderer);
        soundEd.stopPlayback();
        soundEd = SoundEditor{};
        soundEd.init();
        paintEd.unload();
        paintEd = PaintEditor{};
        paintEd.init(&renderer);
        fxEd = FxEditor{};
        fxEd.init(&renderer);
        tab = TAB_CODE;
        quitArmed = false;
    }

    // Discs are the folders next to this one that contain a main.py.
    void findDiscs() {
        discs.clear();
        FilePathList list = LoadDirectoryFiles("..");
        for (unsigned i = 0; i < list.count; i++) {
            std::string p = list.paths[i];
            if (DirectoryExists(p.c_str()) && FileExists((p + "/" + MAIN_PY).c_str())) {
                std::string name = GetFileName(p.c_str());
                discs.push_back(name);
            }
        }
        UnloadDirectoryFiles(list);
        std::sort(discs.begin(), discs.end());
    }

    void openDiscMenu() {
        findDiscs();
        discMenu = true;
    }

    // ---- Hub 2.0 (CD Changer + Live CRT Launch) & Computer High Score Mode ----
    void openHub2(bool zoomOutFromCrt = false) {
        findDiscs();
        discMenu = false;
        inChallenge = false;
        inPcChallenge = false;
        challengePaused = false;
        hub2PreviewLoaded = false;
        script::setChallenge(false, 0);
        soundEd.stopPlayback();
        audio::stopAll();
        mode = Mode::Hub2;
        hub2.open(&renderer, discs, zoomOutFromCrt);
        hub2.setLiveGameTexture({});
    }

    void hub2Frame() {
        if (hub2.consumePreviewLoad()) {
            switchDisc(hub2.chosen());
            audio::stopAll();
            renderer.setResolution(SCREEN_W, SCREEN_H);
            hub2PreviewLoaded = script::load(MAIN_PY);
            if (!hub2PreviewLoaded) {
                showError();
                return;
            }
            script::releaseMouse();
            if (!crtPreviewRt.id) {
                crtPreviewRt = LoadRenderTexture(SCREEN_W, SCREEN_H);
                SetTextureFilter(crtPreviewRt.texture, TEXTURE_FILTER_POINT);
            }
        }
        if (hub2.isPreviewingGame() && hub2PreviewLoaded) {
            renderer.setResolution(SCREEN_W, SCREEN_H);
            if (!script::update() || !script::draw()) {
                hub2PreviewLoaded = false;
                showError();
                return;
            }
            script::releaseMouse();
            renderer.flush();
            BeginTextureMode(crtPreviewRt);
            ClearBackground(BLACK);
            DrawTextureRec(renderer.output(), {0, 0, (float)SCREEN_W, -(float)SCREEN_H}, {0, 0}, WHITE);
            EndTextureMode();
            hub2.setLiveGameTexture(crtPreviewRt.texture);
            renderer.setResolution(640, 480);
        }

        Hub2::Result r = hub2.frame();
        present(renderer.output(), SCREEN_W, SCREEN_H);
        if (r == Hub2::NONE) return;
        if (r == Hub2::OPEN_PC) {
            hub2PreviewLoaded = false;
            openPC();
        } else if (r == Hub2::OPEN_CLASSIC) {
            hub2PreviewLoaded = false;
            openHub(false);
        } else if (r == Hub2::OPEN_EDITOR) {
            hub2PreviewLoaded = false;
            mode = Mode::Editor;
        } else if (r == Hub2::PLAY_DISC) {
            if (hub2PreviewLoaded) {
                hub2PreviewLoaded = false;
                fromDiscs = false;
                fromHub2 = true;
                inChallenge = false;
                inPcChallenge = false;
                challengePaused = false;
                mode = Mode::Game;
                renderer.setResolution(SCREEN_W, SCREEN_H);
            } else {
                switchDisc(hub2.chosen());
                runGame(false);
                fromHub2 = (mode == Mode::Game);
            }
        }
    }

    void openPC() {
        findDiscs();
        discMenu = false;
        inChallenge = false;
        inPcChallenge = false;
        challengePaused = false;
        script::setChallenge(false, 0);
        soundEd.stopPlayback();
        audio::stopAll();
        mode = Mode::PC;
        pc.open(&renderer, discs);
    }

    void pcFrame() {
        HighScorePC::Result r = pc.frame();
        present(renderer.output(), SCREEN_W, SCREEN_H);
        if (r == HighScorePC::NONE) return;
        if (r == HighScorePC::EXIT_PC) {
            openHub2(false);
        } else if (r == HighScorePC::LAUNCH_DISC) {
            const PcSlot& slot = pc.currentSlot();
            switchDisc(slot.folder);
            script::setChallenge(true, slot.discSeed);
            inPcChallenge = true;
            runGame(true);
            if (mode != Mode::Game) {
                inChallenge = false;
                inPcChallenge = false;
                script::setChallenge(false, 0);
                pc.abortRun();
            }
        }
    }

    // ---- disc case & classic tabletop hub (preserved!) ----
    void openHub(bool openCrt = false) {
        findDiscs();
        discMenu = false;
        inChallenge = false;
        challengePaused = false;
        script::setChallenge(false, 0);
        soundEd.stopPlayback();
        audio::stopAll();
        mode = Mode::Hub;
        hub.open(&renderer, discs, openCrt);
    }

    void hubFrame() {
        HighScoreHub::Result r = hub.frame();
        present(renderer.output(), SCREEN_W, SCREEN_H);
        if (r == HighScoreHub::NONE) return;
        if (r == HighScoreHub::OPEN_DISCS) {
            fromHub = true;
            openDiscs();
        } else if (r == HighScoreHub::OPEN_EDITOR) {
            mode = Mode::Editor;
        } else if (r == HighScoreHub::LAUNCH_DISC) {
            const ChallengeSlot& slot = hub.currentSlot();
            switchDisc(slot.folder);
            script::setChallenge(true, slot.discSeed);
            runGame(true);
            if (mode != Mode::Game) {
                // Script error while launching a challenge disc: cancel cleanly
                inChallenge = false;
                script::setChallenge(false, 0);
                hub.abortChallenge();
            }
        }
    }

    void openDiscs() {
        findDiscs();
        discMenu = false;
        soundEd.stopPlayback();
        audio::stopAll();
        mode = Mode::Discs;
        if (fromHub) discCase.open(&renderer, discs, discName, [this] { hub.drawDeskForCase(); });
        else discCase.open(&renderer, discs, discName);
    }

    void discFrame() {
        DiscCase::Result r = discCase.frame();
        present(renderer.output(), SCREEN_W, SCREEN_H);
        if (r == DiscCase::NONE) return;
        if (r == DiscCase::CLOSE) {
            if (fromHub) { fromHub = false; openHub(false); }
            else mode = Mode::Editor;
            return;
        }
        fromHub = false;
        mode = Mode::Editor;
        switchDisc(discCase.chosen());
        if (r == DiscCase::PLAY) startBoot();
    }

    // The logo plays, then the game starts.
    void startBoot() {
        audio::stopAll();
        mode = Mode::Boot;
        boot.start(&renderer);
    }

    // Studio name, once, when PYX opens.
    void startSplash() {
        mode = Mode::Splash;
        splash.start(&renderer);
    }

    void splashFrame() {
        bool done = splash.frame();
        present(renderer.output(), SCREEN_W, SCREEN_H);
        if (done) openHub2(false);  // launch into Hub 2.0 (Blockbuster Room); Classic Hub stays accessible via prop / F8
    }

    void bootFrame() {
        BootScreen::Result r = boot.frame();
        present(renderer.output(), SCREEN_W, SCREEN_H);
        if (r == BootScreen::CANCEL) openDiscs();
        if (r != BootScreen::DONE) return;
        runGame();
        fromDiscs = mode == Mode::Game;
    }

    void switchDisc(const std::string& name) {
        discMenu = false;
        if (name == discName) return;
        saveAll();
        audio::stopAll();
        if (!ChangeDirectory(("../" + name).c_str())) return;
        loadDisc();
    }

    void drawDiscMenu(Vector2 m) {
        DrawRectangle(SIDEBAR_W, 0, EDIT_W - SIDEBAR_W, EDIT_H, Color{0, 0, 0, 160});
        int w = 240, rowH = 16, h = 78 + (int)discs.size() * rowH;
        int x = SIDEBAR_W + 40, y = std::max(20, EDIT_H - 40 - h);
        Rectangle box{(float)x, (float)y, (float)w, (float)h};
        DrawRectangleRec(box, col::panel);
        DrawRectangleLinesEx(box, 1, col::faint);
        mono("OPEN DISC", x + 8, y + 8, col::accent);
        bool clicked = IsMouseButtonPressed(MOUSE_BUTTON_LEFT);
        for (size_t i = 0; i < discs.size(); i++) {
            Rectangle r{(float)x + 4, (float)(y + 26 + i * rowH), (float)w - 8, (float)rowH - 2};
            bool hov = CheckCollisionPointRec(m, r), cur = discs[i] == discName;
            if (hov) DrawRectangleRec(r, col::sel);
            mono((cur ? "> " : "  ") + discs[i], (int)r.x + 4, (int)r.y + 3, cur ? col::accent : col::text);
            if (hov && clicked) { switchDisc(discs[i]); return; }
        }
        // export the current disc / how to import
        Rectangle ex{(float)x + 8, (float)(y + h - 48), (float)w - 16, 15};
        bool exHov = CheckCollisionPointRec(m, ex);
        DrawRectangleRec(ex, exHov ? hex(0x2f8f57) : col::panelHi);
        std::string exLabel = "EXPORT " + discName + ".pyxdisc";
        mono(exLabel, (int)(ex.x + (ex.width - monoWidth(exLabel)) / 2), (int)ex.y + 2, exHov ? WHITE : col::text);
        if (exHov && clicked) { discMenu = false; exportCurrentDisc(); return; }
        mono("import: drop a .pyxdisc here", x + 8, y + h - 28, col::dim);
        mono("Esc to close", x + 8, y + h - 14, col::faint);
        if (IsKeyPressed(KEY_ESCAPE) || (clicked && !CheckCollisionPointRec(m, box))) discMenu = false;
    }

    // ---- run / stop ----
    bool dirty() const { return code.dirty() || mapEd.dirty() || modelEd.dirty() || soundEd.dirty() || paintEd.dirty() || fxEd.dirty(); }

    void saveAll() {
        if (code.dirty() || tab == TAB_CODE) {
            code.save();
            mtime = GetFileModTime(MAIN_PY);
        }
        if (mapEd.dirty()) mapEd.save();
        if (modelEd.dirty()) modelEd.save();
        if (soundEd.dirty()) soundEd.save();
        if (paintEd.dirty()) paintEd.save();
        if (fxEd.dirty()) fxEd.save();
    }

    void runGame(bool challenge = false) {
        quitAsk = false;
        if (code.dirty()) {
            code.save();
            mtime = GetFileModTime(MAIN_PY);
        }
        if (mapEd.dirty()) mapEd.save();
        if (modelEd.dirty()) modelEd.save();
        if (soundEd.dirty()) soundEd.save();
        if (paintEd.dirty()) paintEd.save();
        if (fxEd.dirty()) fxEd.save();
        soundEd.stopPlayback();
        audio::stopAll();
        fromDiscs = false;
        fromHub2 = false;
        inChallenge = challenge;
        if (!challenge) inPcChallenge = false;
        challengePaused = false;
        pauseSel = 0;
        challengeDoneTimer = 0;
        if (!challenge) script::setChallenge(false, 0);
        mode = Mode::Game;
        if (!script::load(MAIN_PY)) showError();
    }

    void stopGame() {
        quitAsk = false;
        script::pause(false);
        audio::stopAll();
        inChallenge = false;
        inPcChallenge = false;
        challengePaused = false;
        script::setChallenge(false, 0);
        mode = Mode::Editor;
        if (fromHub2) { fromHub2 = false; openHub2(true); return; }
        if (fromDiscs) openDiscs();
        fromDiscs = false;
    }

    void finishChallengeDisc(int score, const std::string& detail) {
        quitAsk = false;
        script::pause(false);
        audio::stopAll();
        script::releaseMouse();
        inChallenge = false;
        challengePaused = false;
        script::setChallenge(false, 0);
        if (inPcChallenge) {
            pc.recordDiscScore(score, detail);
            inPcChallenge = pc.runActive();
            mode = Mode::PC;
        } else {
            hub.recordDiscScore(score, detail);
            mode = Mode::Hub;
        }
    }

    // Jump back to the code with the failing line highlighted.
    void showError() {
        const std::string& tb = script::error();
        int line = -1;
        const std::string key = std::string("File \"") + MAIN_PY + "\", line ";
        for (size_t p = tb.find(key); p != std::string::npos; p = tb.find(key, p)) {
            p += key.size();
            line = std::atoi(tb.c_str() + p);
        }
        std::string msg = tb;
        while (!msg.empty() && (msg.back() == '\n' || msg.back() == ' ')) msg.pop_back();
        size_t nl = msg.rfind('\n');
        if (nl != std::string::npos) msg = msg.substr(nl + 1);
        if (line > 0) msg = "line " + std::to_string(line) + ": " + msg;
        mode = Mode::Editor;
        tab = TAB_CODE;
        code.setError(line - 1, msg);
    }

    // ---- hot reload from external editors ----
    void pollDisk() {
        pollTimer += GetFrameTime();
        if (pollTimer < 0.5f) return;
        pollTimer = 0;
        long m = GetFileModTime(MAIN_PY);
        if (m == mtime) return;
        mtime = m;
        if (!code.dirty()) code.reloadFromDisk();
        else code.setStatus("main.py changed on disk (you have unsaved edits)");
        if (mode == Mode::Game && !script::load(MAIN_PY)) showError();
    }

    // ---- editor UI ----
    bool button(Rectangle r, Vector2 m) {
        return CheckCollisionPointRec(m, r) && IsMouseButtonPressed(MOUSE_BUTTON_LEFT);
    }

    void drawSidebar(Vector2 m) {
        DrawRectangle(0, 0, SIDEBAR_W, EDIT_H, col::panel);
        DrawRectangle(SIDEBAR_W - 1, 0, 1, EDIT_H, col::line);
        mono("PYX", 8, 8, col::accent);
        DrawRectangle(8, 19, 17, 1, col::accent);

        // RUN button
        Rectangle run{6, 28, SIDEBAR_W - 12, 18};
        bool hov = CheckCollisionPointRec(m, run);
        DrawRectangleRec(run, hov ? hex(0x4bc27c) : hex(0x2f8f57));
        DrawTriangle({run.x + 8, run.y + 4}, {run.x + 8, run.y + 14}, {run.x + 15, run.y + 9}, WHITE);
        mono("RUN", (int)run.x + 21, (int)run.y + 5, WHITE);

        for (int i = 0; i < TAB_COUNT; i++) {
            Rectangle r{0, 58.0f + i * 22, (float)SIDEBAR_W - 1, 20};
            bool active = tab == i;
            bool h = CheckCollisionPointRec(m, r);
            if (active) DrawRectangleRec(r, col::panelHi);
            else if (h) DrawRectangleRec(r, hex(0x1d1f27));
            if (active) DrawRectangle(0, (int)r.y, 2, (int)r.height, col::accent);
            mono(TAB_NAMES[i], 9, (int)r.y + 6, active ? col::text : col::dim);
            mono(std::to_string(i + 1), SIDEBAR_W - 13, (int)r.y + 6, col::faint);
        }

        Rectangle scoreR{0, (float)EDIT_H - 96, (float)SIDEBAR_W - 1, 18};
        if (CheckCollisionPointRec(m, scoreR)) DrawRectangleRec(scoreR, hex(0x1d1f27));
        DrawRectangle(8, EDIT_H - 92, 12, 10, hex(0x8b9bb4));
        DrawRectangle(10, EDIT_H - 90, 8, 6, hex(0x184f36));
        DrawRectangle(11, EDIT_H - 88, 6, 2, hex(0x62f09a));
        mono("SCORE", 24, EDIT_H - 92, col::green);

        Rectangle discR{0, (float)EDIT_H - 76, (float)SIDEBAR_W - 1, 18};
        if (CheckCollisionPointRec(m, discR)) DrawRectangleRec(discR, hex(0x1d1f27));
        DrawCircle(14, EDIT_H - 67, 6, hex(0x8b9bb4));
        DrawCircle(14, EDIT_H - 67, 2, col::panel);
        mono("DISCS", 24, EDIT_H - 72, col::dim);

        Rectangle resR{0, (float)EDIT_H - 56, (float)SIDEBAR_W - 1, 18};
        if (CheckCollisionPointRec(m, resR)) DrawRectangleRec(resR, hex(0x1d1f27));
        mono("RES", 8, EDIT_H - 53, col::faint);
        mono(resScale() == 1 ? "1X" : "2X", SIDEBAR_W - 20, EDIT_H - 53, col::dim);

        Rectangle driveR{0, (float)EDIT_H - 34, (float)SIDEBAR_W - 1, 32};
        if (CheckCollisionPointRec(m, driveR)) DrawRectangleRec(driveR, hex(0x1d1f27));
        mono("DRIVE", 8, EDIT_H - 30, col::faint);
        mono("^O", SIDEBAR_W - 16, EDIT_H - 30, col::faint);
        std::string name = discName.size() > 8 ? discName.substr(0, 7) + "." : discName;
        mono(name, 8, EDIT_H - 18, col::dim);
    }

    void drawPlaceholder(Rectangle r) {
        DrawRectangleRec(r, col::bg);
        std::string title = std::string(TAB_NAMES[tab]) + " EDITOR";
        std::string sub = TAB_BLURB[tab];
        int cx = (int)(r.x + r.width / 2);
        int cy = (int)(r.y + r.height / 2);
        mono(title, cx - monoWidth(title) / 2, cy - 16, col::accent);
        mono(sub, cx - monoWidth(sub) / 2, cy, col::dim);
        mono("coming soon", cx - monoWidth("coming soon") / 2, cy + 16, col::faint);
    }

    void editorFrame() {
        Vector2 m = mouse(EDIT_W, EDIT_H);
        bool mod = modDown();

        // global shortcuts
        if (IsKeyPressed(KEY_F10) && !IsMouseButtonDown(MOUSE_BUTTON_LEFT) && !IsMouseButtonDown(MOUSE_BUTTON_RIGHT))
            wantResToggle = true;
        if (mod && IsKeyPressed(KEY_R)) { runGame(); return; }
        if (mod && IsKeyPressed(KEY_S)) saveAll();
        for (int i = 0; i < TAB_COUNT; i++)
            if (mod && IsKeyPressed(KEY_ONE + i)) tab = i;
        if (mod && IsKeyPressed(KEY_O)) openDiscMenu();
        if (IsKeyPressed(KEY_F8)) wantPc = true;
        if (IsKeyPressed(KEY_F9)) wantHub2 = true;

        // the disc menu sits on top of everything and takes the mouse while it's open
        if (discMenu) {
            while (GetCharPressed()) {}
            soundEd.stopPlayback();
            BeginTextureMode(canvas);
            ClearBackground(col::bg);
            drawSidebar(m);
            drawDiscMenu(m);
            drawToast();
            EndTextureMode();
            present(canvas.texture, EDIT_W, EDIT_H);
            return;
        }

        // sidebar clicks
        if (button({6, 28, SIDEBAR_W - 12, 18}, m)) { runGame(); return; }
        // (don't return early here: skipping the frame would leave this click "pressed" next frame,
        // and the menu would read it as a click outside itself and close immediately)
        if (button({0, (float)EDIT_H - 34, (float)SIDEBAR_W - 1, 32}, m)) openDiscMenu();
        if (button({0, (float)EDIT_H - 96, (float)SIDEBAR_W - 1, 18}, m)) wantPc = true;
        if (button({0, (float)EDIT_H - 76, (float)SIDEBAR_W - 1, 18}, m)) wantHub2 = true;
        if (button({0, (float)EDIT_H - 56, (float)SIDEBAR_W - 1, 18}, m)) wantResToggle = true;
        for (int i = 0; i < TAB_COUNT; i++)
            if (button({0, 58.0f + i * 22, (float)SIDEBAR_W - 1, 20}, m)) tab = i;

        Rectangle content{(float)SIDEBAR_W, 0, (float)(EDIT_W - SIDEBAR_W), (float)EDIT_H};
        if (tab == TAB_CODE) code.update(content, true);
        if (tab != TAB_SOUND) soundEd.stopPlayback();
        if (tab == TAB_MAP) mapEd.prerender();
        if (tab == TAB_MODEL) modelEd.prerender();
        if (tab == TAB_PAINT) paintEd.prerender();
        if (tab == TAB_FX) fxEd.prerender();

        BeginTextureMode(canvas);
        ClearBackground(col::bg);
        if (tab == TAB_CODE) code.draw(content);
        else if (tab == TAB_MAP) mapEd.frame(content);
        else if (tab == TAB_MODEL) modelEd.frame(content);
        else if (tab == TAB_SOUND) soundEd.frame(content);
        else if (tab == TAB_PAINT) paintEd.frame(content);
        else fxEd.frame(content);
        drawSidebar(m);
        drawToast();
        EndTextureMode();
        present(canvas.texture, EDIT_W, EDIT_H);
    }

    // ---- Ctrl+Q: "Would you like to quit this game?" ----
    // The game freezes (time, sound, its picture) under the question until you pick YES or NO.
    bool quitAsk = false;
    bool quitYes = false;           // which answer is picked; NO to start with
    RenderTexture2D frozen{};       // the game's last frame, drawn under the question

    Rectangle quitButton(bool yes) const { return {yes ? 104.0f : 172.0f, 128, 44, 16}; }

    void openQuitPrompt() {
        quitAsk = true;
        quitYes = false;
        script::pause(true);
        if (!frozen.id) frozen = LoadRenderTexture(SCREEN_W, SCREEN_H);
        BeginTextureMode(frozen);  // render textures are stored upside down: flip on the way in, and on the way out
        DrawTextureRec(renderer.output(), {0, 0, (float)SCREEN_W, -(float)SCREEN_H}, {0, 0}, WHITE);
        EndTextureMode();
    }

    // What was answered this frame: 0 nothing yet, 1 YES, 2 NO.
    int quitAnswer(Vector2 m) {
        bool left = IsKeyPressed(KEY_LEFT) || IsKeyPressed(KEY_A) || IsGamepadButtonPressed(0, GAMEPAD_BUTTON_LEFT_FACE_LEFT);
        bool right = IsKeyPressed(KEY_RIGHT) || IsKeyPressed(KEY_D) || IsGamepadButtonPressed(0, GAMEPAD_BUTTON_LEFT_FACE_RIGHT);
        if (left || right || IsKeyPressed(KEY_TAB)) quitYes = left ? true : right ? false : !quitYes;
        if (IsKeyPressed(KEY_Y)) return 1;
        if (IsKeyPressed(KEY_N) || IsKeyPressed(KEY_ESCAPE) || IsGamepadButtonPressed(0, GAMEPAD_BUTTON_RIGHT_FACE_RIGHT) ||
            (modDown() && IsKeyPressed(KEY_Q)))
            return 2;
        for (int yes = 0; yes < 2; yes++) {
            if (!CheckCollisionPointRec(m, quitButton(yes))) continue;
            if (GetMouseDelta().x || GetMouseDelta().y) quitYes = yes;
            // on release, so the click doesn't carry on into the game as a held button
            if (IsMouseButtonReleased(MOUSE_BUTTON_LEFT)) return yes ? 1 : 2;
        }
        if (IsKeyPressed(KEY_ENTER) || IsKeyPressed(KEY_SPACE) || IsKeyPressed(KEY_Z) ||
            IsGamepadButtonPressed(0, GAMEPAD_BUTTON_RIGHT_FACE_DOWN))
            return quitYes ? 1 : 2;
        return 0;
    }

    // One frame of the prompt. Every frame presents, whatever happens: presenting is also what reads the
    // next input, so skipping it would leave the key that was just pressed "pressed" forever.
    void quitPromptFrame(bool justOpened) {
        Vector2 m = mouse(SCREEN_W, SCREEN_H);
        int answer = justOpened ? 0 : quitAnswer(m);
        BeginTextureMode(renderer.rt());
        DrawTextureRec(frozen.texture, {0, 0, (float)SCREEN_W, -(float)SCREEN_H}, {0, 0}, WHITE);
        if (answer == 0) {  // the frozen game, dimmed, with the question on a panel
            DrawRectangle(0, 0, SCREEN_W, SCREEN_H, {0, 0, 0, 150});
            DrawRectangle(36, 82, 248, 76, {20, 22, 28, 255});
            DrawRectangleLines(36, 82, 248, 76, {200, 196, 170, 255});
            const char* q = "Would you like to quit this game?";
            DrawTextEx(font(), q, {(float)(SCREEN_W / 2 - (int)strlen(q) * 7 / 2), 100}, FONT_SIZE, 0, {230, 226, 210, 255});
            for (int yes = 1; yes >= 0; yes--) {
                Rectangle b = quitButton(yes);
                bool on = quitYes == (bool)yes;
                DrawRectangleRec(b, on ? Color{200, 196, 170, 255} : Color{44, 48, 58, 255});
                const char* s = yes ? "YES" : "NO";
                DrawTextEx(font(), s, {b.x + b.width / 2 - (float)strlen(s) * 7 / 2, b.y + 2}, FONT_SIZE, 0,
                           on ? Color{20, 22, 28, 255} : Color{170, 174, 184, 255});
            }
            // a cursor of its own: the game's may have been hidden
            DrawRectangle((int)m.x, (int)m.y, 1, 7, WHITE);
            DrawRectangle((int)m.x, (int)m.y, 5, 1, WHITE);
            DrawRectangle((int)m.x + 1, (int)m.y + 1, 1, 4, WHITE);
        }
        EndTextureMode();
        present(renderer.output(), SCREEN_W, SCREEN_H);
        if (answer == 1) stopGame();
        if (answer == 2) {
            quitAsk = false;
            script::pause(false);
        }
    }

    int askQuitAt = 0;  // --ask-quit N: open the prompt by itself on frame N (screenshot tests)

    void gameFrame() {
        if (inChallenge) {
            auto pad = [](int b) { return IsGamepadAvailable(0) && IsGamepadButtonPressed(0, b); };
            if (script::challengeSubmitted()) {
                script::releaseMouse();
                challengeDoneTimer += std::min(GetFrameTime(), 0.05f);
                bool ok = script::update() && script::draw();
                if (!ok) {
                    inChallenge = false;
                    script::setChallenge(false, 0);
                    if (inPcChallenge) { pc.abortRun(); inPcChallenge = false; }
                    else hub.abortChallenge();
                    showError();
                    return;
                }
                // Overlay bottom CRT bar showing submitted challenge score & next-disc prompt
                renderer.rect(0, 206, SCREEN_W, 34, Color{6, 22, 16, 232});
                renderer.rect(0, 206, SCREEN_W, 2, hex(0x62f09a));
                std::string scLine = "CHALLENGE SCORE: " + std::to_string(script::challengeScore());
                if (!script::challengeDetail().empty()) scLine += "  (" + script::challengeDetail() + ")";
                if (scLine.size() > 43) scLine = scLine.substr(0, 42) + ".";
                renderer.text(scLine, 160 - monoWidth(scLine) / 2, 211, hex(0xffd040));
                bool lastDisc = inPcChallenge ? (pc.currentIndex() + 1 >= pc.totalCount()) : (hub.currentDiscIndex() >= 2);
                std::string goLine = lastDisc ? "PRESS SPACE / ENTER FOR FINAL SCORE" : "PRESS SPACE / ENTER FOR NEXT DISC";
                renderer.text(goLine, 160 - monoWidth(goLine) / 2, 224, challengeDoneTimer > 0.65f ? hex(0x62f09a) : hex(0x2f7d57));
                renderer.flush();
                present(renderer.output(), SCREEN_W, SCREEN_H);

                if (challengeDoneTimer > 0.65f &&
                    (IsKeyPressed(KEY_SPACE) || IsKeyPressed(KEY_ENTER) || IsKeyPressed(KEY_Z) ||
                     IsMouseButtonPressed(MOUSE_BUTTON_LEFT) || pad(GAMEPAD_BUTTON_RIGHT_FACE_DOWN))) {
                    finishChallengeDisc(script::challengeScore(), script::challengeDetail());
                }
                return;
            }

            if (challengePaused) {
                script::releaseMouse();
                Vector2 m = mouse(SCREEN_W, SCREEN_H);
                if (IsKeyPressed(KEY_ESCAPE) || pad(GAMEPAD_BUTTON_RIGHT_FACE_RIGHT)) { challengePaused = false; return; }
                if (keyRep(KEY_UP) || keyRep(KEY_W) || pad(GAMEPAD_BUTTON_LEFT_FACE_UP)) pauseSel = (pauseSel + 2) % 3;
                if (keyRep(KEY_DOWN) || keyRep(KEY_S) || pad(GAMEPAD_BUTTON_LEFT_FACE_DOWN)) pauseSel = (pauseSel + 1) % 3;
                int chosen = -1;
                if (IsKeyPressed(KEY_ENTER) || IsKeyPressed(KEY_SPACE) || IsKeyPressed(KEY_Z) || pad(GAMEPAD_BUTTON_RIGHT_FACE_DOWN)) chosen = pauseSel;
                for (int i = 0; i < 3; i++) {
                    if (m.x >= 70 && m.x < 250 && m.y >= 100 + i * 24 && m.y < 120 + i * 24) {
                        pauseSel = i;
                        if (IsMouseButtonPressed(MOUSE_BUTTON_LEFT)) chosen = i;
                    }
                }
                if (chosen == 0) { challengePaused = false; return; }
                if (chosen == 1) { finishChallengeDisc(0, "SKIPPED"); return; }
                if (chosen == 2) {
                    audio::stopAll();
                    inChallenge = false;
                    challengePaused = false;
                    script::setChallenge(false, 0);
                    if (inPcChallenge) {
                        pc.abortRun();
                        inPcChallenge = false;
                        mode = Mode::PC;
                    } else {
                        hub.abortChallenge();
                        mode = Mode::Hub;
                    }
                    return;
                }

                // Draw frozen game frame behind pause menu
                script::draw();
                renderer.rect(0, 0, SCREEN_W, SCREEN_H, Color{0, 0, 0, 175});
                renderer.rect(54, 62, 212, 118, Color{7, 22, 17, 245});
                renderer.rect(54, 62, 212, 2, hex(0x62f09a));
                renderer.rect(54, 178, 212, 2, hex(0x62f09a));
                int curI = inPcChallenge ? (pc.currentIndex() + 1) : (hub.currentDiscIndex() + 1);
                int totI = inPcChallenge ? pc.totalCount() : 3;
                std::string hdr = "CHALLENGE PAUSED  (DISC " + std::to_string(curI) + "/" + std::to_string(totI) + ")";
                renderer.text(hdr, 160 - monoWidth(hdr) / 2, 72, hex(0xffd040));
                const char* opts[3] = {"RESUME DISC", "SKIP DISC (0 PTS)", "QUIT TO CRT"};
                for (int i = 0; i < 3; i++) {
                    int y = 100 + i * 24;
                    bool sel = (i == pauseSel);
                    renderer.rect(70, y, 180, 20, sel ? (i == 2 ? hex(0x7a2b38) : hex(0x1f6b47)) : hex(0x0f2e22));
                    renderer.text(opts[i], 160 - monoWidth(opts[i]) / 2, y + 4, sel ? WHITE : hex(0x62f09a));
                }
                renderer.flush();
                present(renderer.output(), SCREEN_W, SCREEN_H);
                return;
            }

            if (IsKeyPressed(KEY_ESCAPE) || (modDown() && IsKeyPressed(KEY_Q))) {
                challengePaused = true;
                pauseSel = 0;
                script::releaseMouse();
                return;
            }
            bool ok = script::update() && script::draw();
            renderer.flush();
            if (!ok) {
                inChallenge = false;
                script::setChallenge(false, 0);
                if (inPcChallenge) { pc.abortRun(); inPcChallenge = false; }
                else hub.abortChallenge();
                showError();
                return;
            }
            present(renderer.output(), SCREEN_W, SCREEN_H);
            return;
        }

        if (quitAsk) { quitPromptFrame(false); return; }
        if ((modDown() && IsKeyPressed(KEY_Q)) || (askQuitAt && --askQuitAt == 0)) { openQuitPrompt(); quitPromptFrame(true); return; }
        if (modDown() && IsKeyPressed(KEY_R)) {  // restart
            bool keep = fromDiscs;
            runGame();
            fromDiscs = keep && mode == Mode::Game;
            return;
        }
        bool ok = script::update() && script::draw();
        renderer.flush();
        if (!ok) { showError(); return; }
        present(renderer.output(), SCREEN_W, SCREEN_H);
    }
};

}  // namespace

namespace fs = std::filesystem;

// Which disc in a discs folder to start in: "demo" if there is one, otherwise the first disc by name
// (a disc is a folder with a main.py). Empty if the folder has none.
static std::string firstDisc(const fs::path& dir) {
    std::error_code ec;
    if (fs::is_regular_file(dir / "demo" / "main.py", ec)) return (dir / "demo").string();
    std::vector<std::string> names;
    for (fs::directory_iterator it(dir, ec), end; !ec && it != end; it.increment(ec))
        if (it->is_directory(ec) && fs::is_regular_file(it->path() / "main.py", ec)) names.push_back(it->path().filename().string());
    if (names.empty()) return {};
    std::sort(names.begin(), names.end());
    return (dir / names[0]).string();
}

// Where to find the disc when none is given on the command line, looking for a discs folder:
//   1. discs/ in the current folder (running from the project while developing)
//   2. discs/ next to the executable (the Windows zip: PYX.exe + discs/)
//   3. discs/ next to the executable's parent folder (a plain `cmake --build build`:
//      PYX.exe sits in build/, discs/ is one level up in the project root)
//   4. Documents/PYX/discs, copied there on first run from the app bundle (macOS PYX.app,
//      which may be read-only after downloading)
std::string findDefaultDisc() {
    std::error_code ec;
    std::string d = firstDisc("discs");
    if (!d.empty()) return d;
#ifdef PYX_DEV_DISCS
    // personal build (tools/dev-app.sh): always work on the project's own discs
    d = firstDisc(fs::path(PYX_DEV_DISCS));
    if (!d.empty()) return d;
#endif
    fs::path exeDir = GetApplicationDirectory();
    for (const fs::path& dir : {exeDir / "discs", exeDir / "carts" /* the old name */, exeDir / ".." / "discs"}) {
        d = firstDisc(dir);
        if (!d.empty()) return d;
    }

    const char* home = std::getenv("HOME");
    if (!home) home = std::getenv("USERPROFILE");
    if (!home) return "discs/demo";
    fs::path userDiscs = fs::path(home) / "Documents" / "PYX" / "discs";
    fs::path oldDiscs = fs::path(home) / "Documents" / "PYX" / "carts";  // what the folder used to be called
    if (!fs::exists(userDiscs, ec) && fs::is_directory(oldDiscs, ec)) {
        fs::rename(oldDiscs, userDiscs, ec);
        if (ec) return firstDisc(oldDiscs);
    }
    fs::path bundled = exeDir / ".." / "Resources" / "discs";
    if (firstDisc(userDiscs).empty() && fs::is_directory(bundled, ec)) {
        fs::create_directories(userDiscs, ec);
        fs::copy(bundled, userDiscs, fs::copy_options::recursive | fs::copy_options::skip_existing, ec);
    }
    d = firstDisc(userDiscs);
    return d.empty() ? (userDiscs / "demo").string() : d;
}

int main(int argc, char** argv) {
    std::string disc;
    std::string shotPath;
    int shotFrames = 120;  // --shot out.png : run ~2s, save a screenshot, quit (for testing)
    bool startRunning = false;
    int askQuit = 0;
    int res = 0;  // 0 = remembered setting; --res 1|2 overrides (testing)
    for (int i = 1; i < argc; i++) {
        std::string a = argv[i];
        if (a == "--shot" && i + 1 < argc) shotPath = argv[++i];
        else if (a == "--frames" && i + 1 < argc) shotFrames = std::atoi(argv[++i]);  // how long --shot runs
        else if (a == "--res" && i + 1 < argc) res = std::atoi(argv[++i]) == 2 ? 2 : 1;
        else if (a == "--run") startRunning = true;
        else if (a == "--ask-quit" && i + 1 < argc) askQuit = std::atoi(argv[++i]);  // open the quit prompt on frame N
        else if (a == "--model" || a == "--sound" || a == "--paint" || a == "--fx" || a == "--discs" || a == "--hub" || a == "--hub-classic" || a == "--hub2" || a == "--pc" || a == "--boot" || a == "--splash" || a == "--export-disc" || a == "--import-disc" || a == "--export-boot-chime" || a == "--export-splash-riff" || a == "--check-discs") i++;  // handled later
        else if (a == "--export-sound") i += 2;
        else if (a == "--anim") i += 3;
        else if (a.rfind("--", 0) == 0) {}  // other flags handled later
        else disc = a;
    }

    unsigned flags = FLAG_WINDOW_RESIZABLE | FLAG_VSYNC_HINT;
    if (disc.empty()) disc = findDefaultDisc();
    if (!shotPath.empty()) flags |= FLAG_WINDOW_UNFOCUSED;  // test runs shouldn't steal keyboard focus
    SetConfigFlags(flags);
    SetTraceLogLevel(LOG_WARNING);
    InitWindow(BASE_W * 2, BASE_H * 2, "PYX");
    SetExitKey(KEY_NULL);  // Esc is used by the editor/game, not for quitting
    SetTargetFPS(60);
    audio::init();
    ui::initFont();
    if (!shotPath.empty()) audio::setMuted(true);  // test runs stay silent

    if (!ChangeDirectory(disc.c_str())) {
        TraceLog(LOG_ERROR, "disc directory not found: %s", disc.c_str());
        CloseWindow();
        return 1;
    }

    App app;
    app.discName = GetFileName(GetWorkingDirectory());
    SetWindowTitle(("PYX - " + app.discName).c_str());
    app.renderer.init();
    if (res == 0) res = shotPath.empty() ? loadResSetting() : 1;  // screenshots don't depend on user settings
    app.setRes(res);
    script::init(&app.renderer);
    app.loadDisc();
    app.mtime = GetFileModTime(MAIN_PY);
    for (int i = 1; i < argc; i++)
        if (std::string(argv[i]) == "--map") app.tab = TAB_MAP;
        else if (std::string(argv[i]) == "--map3d") { app.tab = TAB_MAP; app.mapEd.debugView3D(); }
        else if (std::string(argv[i]) == "--model" && i + 1 < argc) { app.tab = TAB_MODEL; app.modelEd.open(argv[++i]); }
        else if (std::string(argv[i]) == "--sound" && i + 1 < argc) { app.tab = TAB_SOUND; app.soundEd.open(argv[++i]); }
        else if (std::string(argv[i]) == "--paint" && i + 1 < argc) { app.tab = TAB_PAINT; app.paintEd.open(argv[++i]); }
        else if (std::string(argv[i]) == "--discs" && i + 1 < argc) { app.openDiscs(); app.discCase.debugState(argv[++i]); }
        else if (std::string(argv[i]) == "--hub" && i + 1 < argc) { app.openHub(false); app.hub.debugState(argv[++i]); }
        else if (std::string(argv[i]) == "--hub-classic" && i + 1 < argc) { app.openHub(false); app.hub.debugState(argv[++i]); }
        else if (std::string(argv[i]) == "--hub2" && i + 1 < argc) { app.openHub2(false); app.hub2.debugState(argv[++i]); }
        else if (std::string(argv[i]) == "--pc" && i + 1 < argc) { app.openPC(); app.pc.debugState(argv[++i]); }
        else if (std::string(argv[i]) == "--hub-discs") { app.fromHub = true; app.openDiscs(); }  // the case, opened from the desk
        else if (std::string(argv[i]) == "--boot" && i + 1 < argc) { app.startBoot(); app.boot.debugTime((float)std::atof(argv[++i])); }
        else if (std::string(argv[i]) == "--splash" && i + 1 < argc) { app.startSplash(); app.splash.debugTime((float)std::atof(argv[++i])); }
        else if (std::string(argv[i]) == "--fx" && i + 1 < argc) { app.tab = TAB_FX; app.fxEd.open(argv[++i]); }
        else if (std::string(argv[i]) == "--export-disc" && i + 1 < argc) {  // --export-disc out.pyxdisc (testing)
            std::string err;
            if (!discfile::exportDisc(GetWorkingDirectory(), argv[++i], err)) TraceLog(LOG_ERROR, "export: %s", err.c_str());
        } else if (std::string(argv[i]) == "--import-disc" && i + 1 < argc) {  // --import-disc file.pyxdisc (testing)
            app.importDiscFile(argv[++i]);
            TraceLog(LOG_WARNING, "import: %s", app.toastMsg.c_str());
        }
        else if (std::string(argv[i]) == "--export-splash-riff" && i + 1 < argc) {  // --export-splash-riff out.wav (testing)
            exportSplashRiff(argv[++i]);
        }
        else if (std::string(argv[i]) == "--export-boot-chime" && i + 1 < argc) {  // --export-boot-chime out.wav (testing)
            exportBootChime(argv[++i]);
        }
        else if (std::string(argv[i]) == "--export-sound" && i + 2 < argc) {  // --export-sound <name> <out.wav>
            SoundDef s;
            if (s.load(soundPath(argv[i + 1]))) {
                std::vector<float> pcm = s.render(false);
                std::vector<short> pcm16(pcm.size());
                for (size_t k = 0; k < pcm.size(); k++) pcm16[k] = (short)(std::clamp(pcm[k], -1.0f, 1.0f) * 32767);
                Wave w{(unsigned)pcm16.size(), audio::SAMPLE_RATE, 16, 1, pcm16.data()};
                ExportWave(w, argv[i + 2]);
            }
            i += 2;
        }
        else if (std::string(argv[i]) == "--check-discs" && i + 1 < argc) {
            std::ofstream report(argv[++i]);
            app.findDiscs();
            int bad = 0;
            for (const std::string& d : app.discs) {
                app.switchDisc(d);
                bool ok = script::load(MAIN_PY);
                if (ok) ok = script::update();
                if (ok) ok = script::draw();
                if (!ok) {
                    bad++;
                    report << "FAIL " << d << "\n" << script::error() << "\n---\n";
                }
                script::quit();
            }
            report << "DONE total=" << app.discs.size() << " fail=" << bad << "\n";
            report.close();
            audio::shutdown(); ui::unloadFont(); script::shutdown();
            UnloadRenderTexture(app.canvas); app.renderer.shutdown(); CloseWindow();
            return bad ? 1 : 0;
        }
        else if (std::string(argv[i]) == "--anim" && i + 3 < argc) {  // --anim <anim> <time> <group index>
            app.modelEd.debugAnimate(argv[i + 1], (float)std::atof(argv[i + 2]), std::atoi(argv[i + 3]));
            i += 3;
        }
    if (startRunning) app.runGame();
    else if (shotPath.empty()) app.startSplash();  // test runs go straight to the editor
    app.askQuitAt = askQuit;

    int frame = 0;
    while (true) {
        if (WindowShouldClose()) {
            // Don't silently lose work: first close attempt with unsaved edits just warns.
            if (!app.dirty() || app.quitArmed) break;
            app.quitArmed = true;
            app.mode = Mode::Editor;
            app.tab = TAB_CODE;
            app.code.setError(-1, "unsaved code/map changes! Cmd+S saves, close again discards");
        }
        if (IsKeyPressed(KEY_F11)) ToggleBorderlessWindowed();
        if (app.mode == Mode::Editor) app.handleDroppedFiles();
        app.applyResToggle();
        if (app.wantHub) { app.wantHub = false; app.openHub(app.wantCrt); app.wantCrt = false; }
        if (app.wantHub2) { app.wantHub2 = false; app.openHub2(false); }
        if (app.wantPc) { app.wantPc = false; app.openPC(); }
        if (app.wantDiscs) { app.wantDiscs = false; app.openDiscs(); }
        app.pollDisk();
        if (app.mode != Mode::Game) script::releaseMouse();
        if (app.mode != Mode::Game && !(app.mode == Mode::Hub2 && app.hub2PreviewLoaded)) script::quit();  // just left the game: let it save
        if (app.mode == Mode::Hub2 || app.mode == Mode::PC) app.renderer.setResolution(640, 480);
        else app.renderer.setResolution(SCREEN_W, SCREEN_H);
        if (app.mode == Mode::Game) app.gameFrame();
        else if (app.mode == Mode::Hub) app.hubFrame();
        else if (app.mode == Mode::Hub2) app.hub2Frame();
        else if (app.mode == Mode::PC) app.pcFrame();
        else if (app.mode == Mode::Discs) app.discFrame();
        else if (app.mode == Mode::Boot) app.bootFrame();
        else if (app.mode == Mode::Splash) app.splashFrame();
        else app.editorFrame();

        if (!shotPath.empty() && ++frame == shotFrames) {
            Image img = LoadImageFromScreen();
            ExportImage(img, shotPath.c_str());
            UnloadImage(img);
            break;
        }
    }

    audio::shutdown();
    ui::unloadFont();
    script::shutdown();
    UnloadRenderTexture(app.canvas);
    if (app.frozen.id) UnloadRenderTexture(app.frozen);
    if (app.crtPreviewRt.id) UnloadRenderTexture(app.crtPreviewRt);
    app.discCase.unload();
    app.hub.unload();
    app.hub2.unload();
    app.pc.unload();
    app.boot.unload();
    app.renderer.shutdown();
    CloseWindow();
    return 0;
}
