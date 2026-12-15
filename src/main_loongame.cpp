// Loon Game - Standalone launcher containing only the core PYX runtime.
#include "audio.h"
#include "launcher_common.h"
#include "raylib.h"
#include "renderer.h"
#include "script.h"
#include "ui.h"
#include <cstdlib>
#include <string>

using namespace ui;

int main(int argc, char** argv) {
    std::string disc;
    std::string shotPath;
    int shotFrames = 120;
    int askQuitAt = 0;

    for (int i = 1; i < argc; i++) {
        std::string a = argv[i];
        if (a == "--shot" && i + 1 < argc) shotPath = argv[++i];
        else if (a == "--frames" && i + 1 < argc) shotFrames = std::atoi(argv[++i]);
        else if (a == "--ask-quit" && i + 1 < argc) askQuitAt = std::atoi(argv[++i]);
        else if (a.rfind("--", 0) == 0) {}
        else disc = a;
    }

    if (disc.empty()) disc = launcher::findNamedDisc("loongame");

    unsigned flags = FLAG_WINDOW_RESIZABLE | FLAG_VSYNC_HINT;
    if (!shotPath.empty()) flags |= FLAG_WINDOW_UNFOCUSED;
    SetConfigFlags(flags);
    SetTraceLogLevel(LOG_WARNING);
    InitWindow(BASE_W * 2, BASE_H * 2, "LOON GAME");
    SetExitKey(KEY_NULL);
    SetTargetFPS(60);
    audio::init();
    ui::initFont();
    if (!shotPath.empty()) audio::setMuted(true);

    if (!ChangeDirectory(disc.c_str())) {
        TraceLog(LOG_ERROR, "loongame directory not found: %s", disc.c_str());
        CloseWindow();
        return 1;
    }

    Renderer renderer;
    renderer.init();
    renderer.loadTextures();
    renderer.setResolution(SCREEN_W, SCREEN_H);
    script::init(&renderer);
    script::setChallenge(false, 0);

    launcher::QuitPrompt quitPrompt;
    std::string errorMsg;
    bool running = script::load(launcher::MAIN_PY);
    if (!running) errorMsg = script::error();

    int frame = 0;
    bool exitRequested = false;
    while (!WindowShouldClose() && !exitRequested) {
        if (IsKeyPressed(KEY_F11)) ToggleBorderlessWindowed();

        if (!running) {
            script::releaseMouse();
            launcher::drawErrorScreen(renderer, errorMsg, "PRESS R TO RETRY  |  ESC TO QUIT");
            if (IsKeyPressed(KEY_R)) {
                audio::stopAll();
                running = script::load(launcher::MAIN_PY);
                if (!running) errorMsg = script::error();
            } else if (IsKeyPressed(KEY_ESCAPE)) {
                exitRequested = true;
            }
        } else if (quitPrompt.active) {
            if (quitPrompt.frame(renderer, false) == 1) {
                script::pause(false);
                exitRequested = true;
            }
        } else if ((modDown() && IsKeyPressed(KEY_Q)) || (askQuitAt && --askQuitAt == 0)) {
            quitPrompt.open(renderer);
            quitPrompt.frame(renderer, true);
        } else if (modDown() && IsKeyPressed(KEY_R)) {
            audio::stopAll();
            running = script::load(launcher::MAIN_PY);
            if (!running) errorMsg = script::error();
        } else {
            bool ok = script::update() && script::draw();
            renderer.flush();
            if (!ok) {
                running = false;
                errorMsg = script::error();
            } else {
                present(renderer.output(), SCREEN_W, SCREEN_H);
            }
        }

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
    quitPrompt.unload();
    renderer.shutdown();
    CloseWindow();
    return 0;
}
