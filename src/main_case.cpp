// PYX Case - Standalone CD wallet & jewel-case rack launcher.
#include "audio.h"
#include "boot.h"
#include "disc_case.h"
#include "launcher_common.h"
#include "raylib.h"
#include "renderer.h"
#include "script.h"
#include "splash.h"
#include "ui.h"
#include <cstdlib>
#include <string>
#include <vector>

using namespace ui;

namespace {

enum class Mode { Splash, Discs, Boot, Game, Error };

struct CaseApp {
    Renderer renderer;
    DiscCase discCase;
    BootScreen boot;
    StudioSplash splash;
    launcher::QuitPrompt quitPrompt;
    Mode mode = Mode::Splash;
    std::string discName;
    std::vector<std::string> discs;
    std::string errorMsg;
    int askQuitAt = 0;
    bool exitRequested = false;

    void switchDisc(const std::string& name) {
        if (name == discName) return;
        audio::stopAll();
        if (!ChangeDirectory(("../" + name).c_str())) return;
        discName = GetFileName(GetWorkingDirectory());
        SetWindowTitle(("PYX - " + discName).c_str());
        renderer.loadTextures();
    }

    void openDiscs() {
        discs = launcher::findDiscs();
        audio::stopAll();
        mode = Mode::Discs;
        discCase.open(&renderer, discs, discName);
    }

    void startSplash() {
        mode = Mode::Splash;
        splash.start(&renderer);
    }

    void startBoot() {
        audio::stopAll();
        mode = Mode::Boot;
        boot.start(&renderer);
    }

    void runGame() {
        quitPrompt.reset();
        audio::stopAll();
        script::setChallenge(false, 0);
        mode = Mode::Game;
        if (!script::load(launcher::MAIN_PY)) {
            errorMsg = script::error();
            mode = Mode::Error;
        }
    }

    void stopGame() {
        quitPrompt.reset();
        script::pause(false);
        audio::stopAll();
        script::quit();
        openDiscs();
    }

    void splashFrame() {
        bool done = splash.frame();
        present(renderer.output(), SCREEN_W, SCREEN_H);
        if (done) openDiscs();
    }

    void discFrame() {
        DiscCase::Result r = discCase.frame();
        present(renderer.output(), SCREEN_W, SCREEN_H);
        if (r == DiscCase::NONE) return;
        if (r == DiscCase::CLOSE) {
            exitRequested = true;
            return;
        }
        switchDisc(discCase.chosen());
        if (r == DiscCase::PLAY) startBoot();
    }

    void bootFrame() {
        BootScreen::Result r = boot.frame();
        present(renderer.output(), SCREEN_W, SCREEN_H);
        if (r == BootScreen::CANCEL) openDiscs();
        if (r != BootScreen::DONE) return;
        runGame();
    }

    void gameFrame() {
        if (quitPrompt.active) {
            if (quitPrompt.frame(renderer, false) == 1) stopGame();
            return;
        }
        if ((modDown() && IsKeyPressed(KEY_Q)) || (askQuitAt && --askQuitAt == 0)) {
            quitPrompt.open(renderer);
            quitPrompt.frame(renderer, true);
            return;
        }
        if (modDown() && IsKeyPressed(KEY_R)) {
            runGame();
            if (mode != Mode::Game) { errorFrame(); return; }
        }
        bool ok = script::update() && script::draw();
        renderer.flush();
        if (!ok) {
            errorMsg = script::error();
            mode = Mode::Error;
            return;
        }
        present(renderer.output(), SCREEN_W, SCREEN_H);
    }

    void errorFrame() {
        launcher::drawErrorScreen(renderer, errorMsg, "PRESS SPACE / ESC TO RETURN TO CASE");
        if (IsKeyPressed(KEY_SPACE) || IsKeyPressed(KEY_ENTER) || IsKeyPressed(KEY_ESCAPE)) {
            openDiscs();
        }
    }
};

}  // namespace

int main(int argc, char** argv) {
    std::string disc;
    std::string shotPath;
    int shotFrames = 120;
    bool startRunning = false;
    int askQuit = 0;
    std::string discsDebug, bootDebug, splashDebug;

    for (int i = 1; i < argc; i++) {
        std::string a = argv[i];
        if (a == "--shot" && i + 1 < argc) shotPath = argv[++i];
        else if (a == "--frames" && i + 1 < argc) shotFrames = std::atoi(argv[++i]);
        else if (a == "--run") startRunning = true;
        else if (a == "--ask-quit" && i + 1 < argc) askQuit = std::atoi(argv[++i]);
        else if (a == "--discs" && i + 1 < argc) discsDebug = argv[++i];
        else if (a == "--boot" && i + 1 < argc) bootDebug = argv[++i];
        else if (a == "--splash" && i + 1 < argc) splashDebug = argv[++i];
        else if (a.rfind("--", 0) == 0) {}
        else disc = a;
    }

    unsigned flags = FLAG_WINDOW_RESIZABLE | FLAG_VSYNC_HINT;
    if (disc.empty()) disc = launcher::findDefaultDisc();
    if (!shotPath.empty()) flags |= FLAG_WINDOW_UNFOCUSED;
    SetConfigFlags(flags);
    SetTraceLogLevel(LOG_WARNING);
    InitWindow(BASE_W * 2, BASE_H * 2, "PYX");
    SetExitKey(KEY_NULL);
    SetTargetFPS(60);
    audio::init();
    ui::initFont();
    if (!shotPath.empty()) audio::setMuted(true);

    if (!ChangeDirectory(disc.c_str())) {
        TraceLog(LOG_ERROR, "disc directory not found: %s", disc.c_str());
        CloseWindow();
        return 1;
    }

    CaseApp app;
    app.discName = GetFileName(GetWorkingDirectory());
    SetWindowTitle(("PYX - " + app.discName).c_str());
    app.renderer.init();
    app.renderer.loadTextures();
    script::init(&app.renderer);
    app.askQuitAt = askQuit;

    if (!discsDebug.empty()) { app.openDiscs(); app.discCase.debugState(discsDebug); }
    else if (!bootDebug.empty()) { app.startBoot(); app.boot.debugTime((float)std::atof(bootDebug.c_str())); }
    else if (!splashDebug.empty()) { app.startSplash(); app.splash.debugTime((float)std::atof(splashDebug.c_str())); }
    else if (startRunning) app.runGame();
    else if (shotPath.empty()) app.startSplash();
    else app.openDiscs();

    int frame = 0;
    while (!WindowShouldClose() && !app.exitRequested) {
        if (IsKeyPressed(KEY_F11)) ToggleBorderlessWindowed();
        if (app.mode != Mode::Game) {
            script::releaseMouse();
            script::quit();
        }
        app.renderer.setResolution(SCREEN_W, SCREEN_H);
        if (app.mode == Mode::Game) app.gameFrame();
        else if (app.mode == Mode::Discs) app.discFrame();
        else if (app.mode == Mode::Boot) app.bootFrame();
        else if (app.mode == Mode::Splash) app.splashFrame();
        else app.errorFrame();

        if (!shotPath.empty() && ++frame == shotFrames) {
            Image img = LoadImageFromScreen();
            ExportImage(img, shotPath.c_str());
            UnloadImage(img);
            break;
        }
    }

    script::quit();
    audio::shutdown();
    ui::unloadFont();
    script::shutdown();
    app.quitPrompt.unload();
    app.discCase.unload();
    app.boot.unload();
    app.renderer.shutdown();
    CloseWindow();
    return 0;
}
