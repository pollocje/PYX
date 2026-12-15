// PYX Wall - Standalone Hub 2.0 (3D CD Changer + PSX/CRT launch) launcher.
#include "audio.h"
#include "hub2.h"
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

enum class Mode { Splash, Wall, Game, Error };

struct WallApp {
    Renderer renderer;
    Hub2 hub2;
    StudioSplash splash;
    launcher::QuitPrompt quitPrompt;
    RenderTexture2D crtPreviewRt{};
    bool previewLoaded = false;
    Mode mode = Mode::Splash;
    std::string discName;
    std::vector<std::string> discs;
    std::string errorMsg;
    int askQuitAt = 0;

    void switchDisc(const std::string& name) {
        if (name == discName) return;
        audio::stopAll();
        if (!ChangeDirectory(("../" + name).c_str())) return;
        discName = GetFileName(GetWorkingDirectory());
        SetWindowTitle(("PYX - " + discName).c_str());
        renderer.loadTextures();
    }

    void startSplash() {
        mode = Mode::Splash;
        splash.start(&renderer);
    }

    void openWall(bool zoomOutFromCrt = false) {
        discs = launcher::findDiscs();
        previewLoaded = false;
        script::setChallenge(false, 0);
        audio::stopAll();
        mode = Mode::Wall;
        hub2.open(&renderer, discs, zoomOutFromCrt);
        hub2.setLiveGameTexture({});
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
        openWall(true);
    }

    void splashFrame() {
        bool done = splash.frame();
        present(renderer.output(), SCREEN_W, SCREEN_H);
        if (done) openWall(false);
    }

    void wallFrame() {
        if (hub2.consumePreviewLoad()) {
            switchDisc(hub2.chosen());
            audio::stopAll();
            renderer.setResolution(SCREEN_W, SCREEN_H);
            previewLoaded = script::load(launcher::MAIN_PY);
            if (!previewLoaded) {
                errorMsg = script::error();
                mode = Mode::Error;
                return;
            }
            script::releaseMouse();
            if (!crtPreviewRt.id) {
                crtPreviewRt = LoadRenderTexture(SCREEN_W, SCREEN_H);
                SetTextureFilter(crtPreviewRt.texture, TEXTURE_FILTER_POINT);
            }
        }
        if (hub2.isPreviewingGame() && previewLoaded) {
            renderer.setResolution(SCREEN_W, SCREEN_H);
            if (!script::update() || !script::draw()) {
                previewLoaded = false;
                errorMsg = script::error();
                mode = Mode::Error;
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
        if (r == Hub2::PLAY_DISC) {
            if (previewLoaded) {
                previewLoaded = false;
                quitPrompt.reset();
                mode = Mode::Game;
                renderer.setResolution(SCREEN_W, SCREEN_H);
            } else {
                switchDisc(hub2.chosen());
                runGame();
            }
        }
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
        launcher::drawErrorScreen(renderer, errorMsg, "PRESS SPACE / ESC TO RETURN");
        if (IsKeyPressed(KEY_SPACE) || IsKeyPressed(KEY_ENTER) || IsKeyPressed(KEY_ESCAPE)) {
            openWall(false);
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
    std::string hub2Debug, splashDebug;

    for (int i = 1; i < argc; i++) {
        std::string a = argv[i];
        if (a == "--shot" && i + 1 < argc) shotPath = argv[++i];
        else if (a == "--frames" && i + 1 < argc) shotFrames = std::atoi(argv[++i]);
        else if (a == "--run") startRunning = true;
        else if (a == "--ask-quit" && i + 1 < argc) askQuit = std::atoi(argv[++i]);
        else if (a == "--hub2" && i + 1 < argc) hub2Debug = argv[++i];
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

    WallApp app;
    app.discName = GetFileName(GetWorkingDirectory());
    SetWindowTitle(("PYX - " + app.discName).c_str());
    app.renderer.init();
    app.renderer.loadTextures();
    script::init(&app.renderer);
    app.askQuitAt = askQuit;

    if (!hub2Debug.empty()) { app.openWall(false); app.hub2.debugState(hub2Debug); }
    else if (!splashDebug.empty()) { app.startSplash(); app.splash.debugTime((float)std::atof(splashDebug.c_str())); }
    else if (startRunning) app.runGame();
    else if (shotPath.empty()) app.startSplash();
    else app.openWall(false);

    int frame = 0;
    while (!WindowShouldClose()) {
        if (IsKeyPressed(KEY_F11)) ToggleBorderlessWindowed();
        if (app.mode != Mode::Game) script::releaseMouse();
        if (app.mode != Mode::Game && !(app.mode == Mode::Wall && app.previewLoaded)) script::quit();

        if (app.mode == Mode::Wall) app.renderer.setResolution(640, 480);
        else app.renderer.setResolution(SCREEN_W, SCREEN_H);

        if (app.mode == Mode::Game) app.gameFrame();
        else if (app.mode == Mode::Wall) app.wallFrame();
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
    if (app.crtPreviewRt.id) UnloadRenderTexture(app.crtPreviewRt);
    app.hub2.unload();
    app.renderer.shutdown();
    CloseWindow();
    return 0;
}
