// PYX PC - Standalone retro computer minigame gauntlet launcher.
#include "audio.h"
#include "highscore_pc.h"
#include "launcher_common.h"
#include "raylib.h"
#include "renderer.h"
#include "script.h"
#include "ui.h"
#include <algorithm>
#include <cstdlib>
#include <string>
#include <vector>

using namespace ui;

namespace {

enum class Mode { PC, Game, Error };

struct PcApp {
    Renderer renderer;
    HighScorePC pc;
    Mode mode = Mode::PC;
    std::string discName;
    std::vector<std::string> discs;
    bool challengePaused = false;
    int pauseSel = 0;
    float challengeDoneTimer = 0;
    std::string errorMsg;
    bool exitRequested = false;

    void switchDisc(const std::string& name) {
        if (name == discName) return;
        audio::stopAll();
        if (!ChangeDirectory(("../" + name).c_str())) return;
        discName = GetFileName(GetWorkingDirectory());
        renderer.loadTextures();
    }

    void openPC() {
        discs = launcher::findDiscs();
        challengePaused = false;
        script::setChallenge(false, 0);
        audio::stopAll();
        mode = Mode::PC;
        pc.open(&renderer, discs);
    }

    void finishChallengeDisc(int score, const std::string& detail) {
        script::pause(false);
        audio::stopAll();
        script::releaseMouse();
        challengePaused = false;
        script::setChallenge(false, 0);
        pc.recordDiscScore(score, detail);
        mode = Mode::PC;
    }

    void pcFrame() {
        HighScorePC::Result r = pc.frame();
        present(renderer.output(), SCREEN_W, SCREEN_H);
        if (r == HighScorePC::NONE) return;
        if (r == HighScorePC::EXIT_PC) {
            exitRequested = true;
            return;
        }
        if (r == HighScorePC::LAUNCH_DISC) {
            const PcSlot& slot = pc.currentSlot();
            switchDisc(slot.folder);
            audio::stopAll();
            challengePaused = false;
            pauseSel = 0;
            challengeDoneTimer = 0;
            script::setChallenge(true, slot.discSeed);
            mode = Mode::Game;
            if (!script::load(launcher::MAIN_PY)) {
                script::setChallenge(false, 0);
                pc.abortRun();
                errorMsg = script::error();
                mode = Mode::Error;
            }
        }
    }

    void gameFrame() {
        auto pad = [](int b) { return IsGamepadAvailable(0) && IsGamepadButtonPressed(0, b); };
        if (script::challengeSubmitted()) {
            script::releaseMouse();
            challengeDoneTimer += std::min(GetFrameTime(), 0.05f);
            bool ok = script::update() && script::draw();
            if (!ok) {
                script::setChallenge(false, 0);
                pc.abortRun();
                errorMsg = script::error();
                mode = Mode::Error;
                return;
            }
            renderer.rect(0, 206, SCREEN_W, 34, Color{6, 22, 16, 232});
            renderer.rect(0, 206, SCREEN_W, 2, hex(0x62f09a));
            std::string scLine = "CHALLENGE SCORE: " + std::to_string(script::challengeScore());
            if (!script::challengeDetail().empty()) scLine += "  (" + script::challengeDetail() + ")";
            if (scLine.size() > 43) scLine = scLine.substr(0, 42) + ".";
            renderer.text(scLine, 160 - monoWidth(scLine) / 2, 211, hex(0xffd040));
            bool lastDisc = pc.currentIndex() + 1 >= pc.totalCount();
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

        if (!challengePaused && (IsKeyPressed(KEY_ESCAPE) || (modDown() && IsKeyPressed(KEY_Q)))) {
            challengePaused = true;
            pauseSel = 0;
            script::releaseMouse();
            // Draw the pause overlay on this same frame so present()/EndDrawing() is always called.
            script::draw();
            renderer.rect(0, 0, SCREEN_W, SCREEN_H, Color{0, 0, 0, 175});
            renderer.rect(54, 62, 212, 118, Color{7, 22, 17, 245});
            renderer.rect(54, 62, 212, 2, hex(0x62f09a));
            renderer.rect(54, 178, 212, 2, hex(0x62f09a));
            std::string hdr = "CHALLENGE PAUSED  (DISC " + std::to_string(pc.currentIndex() + 1) + "/" + std::to_string(pc.totalCount()) + ")";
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

        if (challengePaused) {
            script::releaseMouse();
            Vector2 m = mouse(SCREEN_W, SCREEN_H);
            if (IsKeyPressed(KEY_ESCAPE) || pad(GAMEPAD_BUTTON_RIGHT_FACE_RIGHT)) {
                challengePaused = false;
            } else {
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
                if (chosen == 0) {
                    challengePaused = false;
                } else if (chosen == 1) {
                    finishChallengeDisc(0, "SKIPPED");
                    present(renderer.output(), SCREEN_W, SCREEN_H);
                    return;
                } else if (chosen == 2) {
                    audio::stopAll();
                    challengePaused = false;
                    script::setChallenge(false, 0);
                    pc.abortRun();
                    mode = Mode::PC;
                    present(renderer.output(), SCREEN_W, SCREEN_H);
                    return;
                } else {
                    script::draw();
                    renderer.rect(0, 0, SCREEN_W, SCREEN_H, Color{0, 0, 0, 175});
                    renderer.rect(54, 62, 212, 118, Color{7, 22, 17, 245});
                    renderer.rect(54, 62, 212, 2, hex(0x62f09a));
                    renderer.rect(54, 178, 212, 2, hex(0x62f09a));
                    std::string hdr = "CHALLENGE PAUSED  (DISC " + std::to_string(pc.currentIndex() + 1) + "/" + std::to_string(pc.totalCount()) + ")";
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
            }
        }
        bool ok = script::update() && script::draw();
        renderer.flush();
        if (!ok) {
            script::setChallenge(false, 0);
            pc.abortRun();
            errorMsg = script::error();
            mode = Mode::Error;
            return;
        }
        present(renderer.output(), SCREEN_W, SCREEN_H);
    }

    void errorFrame() {
        launcher::drawErrorScreen(renderer, errorMsg, "PRESS SPACE / ESC TO RETURN TO PC");
        if (IsKeyPressed(KEY_SPACE) || IsKeyPressed(KEY_ENTER) || IsKeyPressed(KEY_ESCAPE)) {
            mode = Mode::PC;
        }
    }
};

}  // namespace

int main(int argc, char** argv) {
    std::string disc;
    std::string shotPath;
    int shotFrames = 120;
    std::string pcDebug;

    for (int i = 1; i < argc; i++) {
        std::string a = argv[i];
        if (a == "--shot" && i + 1 < argc) shotPath = argv[++i];
        else if (a == "--frames" && i + 1 < argc) shotFrames = std::atoi(argv[++i]);
        else if (a == "--pc" && i + 1 < argc) pcDebug = argv[++i];
        else if (a.rfind("--", 0) == 0) {}
        else disc = a;
    }

    unsigned flags = FLAG_WINDOW_RESIZABLE | FLAG_VSYNC_HINT;
    if (disc.empty()) disc = launcher::findDefaultDisc();
    if (!shotPath.empty()) flags |= FLAG_WINDOW_UNFOCUSED;
    SetConfigFlags(flags);
    SetTraceLogLevel(LOG_WARNING);
    InitWindow(BASE_W * 2, BASE_H * 2, "PYX PC");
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

    PcApp app;
    app.discName = GetFileName(GetWorkingDirectory());
    app.renderer.init();
    app.renderer.loadTextures();
    script::init(&app.renderer);
    app.openPC();
    if (!pcDebug.empty()) app.pc.debugState(pcDebug);

    int frame = 0;
    while (!WindowShouldClose() && !app.exitRequested) {
        if (IsKeyPressed(KEY_F11)) ToggleBorderlessWindowed();
        if (app.mode != Mode::Game) {
            script::releaseMouse();
            script::quit();
        }
        if (app.mode == Mode::PC) app.renderer.setResolution(640, 480);
        else app.renderer.setResolution(SCREEN_W, SCREEN_H);

        if (app.mode == Mode::Game) app.gameFrame();
        else if (app.mode == Mode::PC) app.pcFrame();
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
    app.pc.unload();
    app.renderer.shutdown();
    CloseWindow();
    return 0;
}
