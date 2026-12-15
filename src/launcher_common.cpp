#include "launcher_common.h"
#include "renderer.h"
#include "script.h"
#include "ui.h"
#include <algorithm>
#include <cstdlib>
#include <cstring>
#include <system_error>

namespace fs = std::filesystem;
using namespace ui;

namespace launcher {

std::string firstDisc(const fs::path& dir) {
    std::error_code ec;
    if (fs::is_regular_file(dir / "demo" / MAIN_PY, ec)) return (dir / "demo").string();
    std::vector<std::string> names;
    for (fs::directory_iterator it(dir, ec), end; !ec && it != end; it.increment(ec))
        if (it->is_directory(ec) && fs::is_regular_file(it->path() / MAIN_PY, ec))
            names.push_back(it->path().filename().string());
    if (names.empty()) return {};
    std::sort(names.begin(), names.end());
    return (dir / names[0]).string();
}

std::string findDefaultDisc() {
    std::error_code ec;
    std::string d = firstDisc("discs");
    if (!d.empty()) return d;
#ifdef PYX_DEV_DISCS
    d = firstDisc(fs::path(PYX_DEV_DISCS));
    if (!d.empty()) return d;
#endif
    fs::path exeDir = GetApplicationDirectory();
    for (const fs::path& dir : {exeDir / "discs", exeDir / "carts", exeDir / ".." / "discs"}) {
        d = firstDisc(dir);
        if (!d.empty()) return d;
    }

    const char* home = std::getenv("HOME");
    if (!home) home = std::getenv("USERPROFILE");
    if (!home) return "discs/demo";
    fs::path userDiscs = fs::path(home) / "Documents" / "PYX" / "discs";
    fs::path oldDiscs = fs::path(home) / "Documents" / "PYX" / "carts";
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

std::string findNamedDisc(const std::string& name) {
    std::error_code ec;
    fs::path exeDir = GetApplicationDirectory();
    std::vector<fs::path> candidates = {
        fs::path(name),
        fs::path("discs") / name,
        exeDir / name,
        exeDir / "discs" / name,
        exeDir / ".." / "discs" / name,
        exeDir / ".." / "Resources" / "discs" / name,
    };
#ifdef PYX_DEV_DISCS
    candidates.push_back(fs::path(PYX_DEV_DISCS) / name);
#endif
    const char* home = std::getenv("HOME");
    if (!home) home = std::getenv("USERPROFILE");
    if (home) candidates.push_back(fs::path(home) / "Documents" / "PYX" / "discs" / name);

    for (const fs::path& p : candidates) {
        if (fs::is_regular_file(p / MAIN_PY, ec)) return p.string();
    }
    if (fs::is_regular_file(fs::path(MAIN_PY), ec)) return ".";
    return (fs::path("discs") / name).string();
}

std::vector<std::string> findDiscs() {
    std::vector<std::string> discs;
    FilePathList list = LoadDirectoryFiles("..");
    for (unsigned i = 0; i < list.count; i++) {
        std::string p = list.paths[i];
        if (DirectoryExists(p.c_str()) && FileExists((p + "/" + MAIN_PY).c_str()))
            discs.push_back(GetFileName(p.c_str()));
    }
    UnloadDirectoryFiles(list);
    std::sort(discs.begin(), discs.end());
    return discs;
}

namespace {
Rectangle quitButton(bool yes) { return {yes ? 104.0f : 172.0f, 128, 44, 16}; }

int quitAnswer(bool& yesSelected, Vector2 m) {
    bool left = IsKeyPressed(KEY_LEFT) || IsKeyPressed(KEY_A) || IsGamepadButtonPressed(0, GAMEPAD_BUTTON_LEFT_FACE_LEFT);
    bool right = IsKeyPressed(KEY_RIGHT) || IsKeyPressed(KEY_D) || IsGamepadButtonPressed(0, GAMEPAD_BUTTON_LEFT_FACE_RIGHT);
    if (left || right || IsKeyPressed(KEY_TAB)) yesSelected = left ? true : right ? false : !yesSelected;
    if (IsKeyPressed(KEY_Y)) return 1;
    if (IsKeyPressed(KEY_N) || IsKeyPressed(KEY_ESCAPE) || IsGamepadButtonPressed(0, GAMEPAD_BUTTON_RIGHT_FACE_RIGHT) ||
        (modDown() && IsKeyPressed(KEY_Q)))
        return 2;
    for (int yes = 0; yes < 2; yes++) {
        if (!CheckCollisionPointRec(m, quitButton(yes))) continue;
        if (GetMouseDelta().x || GetMouseDelta().y) yesSelected = yes;
        if (IsMouseButtonReleased(MOUSE_BUTTON_LEFT)) return yes ? 1 : 2;
    }
    if (IsKeyPressed(KEY_ENTER) || IsKeyPressed(KEY_SPACE) || IsKeyPressed(KEY_Z) ||
        IsGamepadButtonPressed(0, GAMEPAD_BUTTON_RIGHT_FACE_DOWN))
        return yesSelected ? 1 : 2;
    return 0;
}
}  // namespace

void QuitPrompt::open(Renderer& renderer) {
    active = true;
    yesSelected = false;
    script::pause(true);
    if (!frozen.id) frozen = LoadRenderTexture(SCREEN_W, SCREEN_H);
    BeginTextureMode(frozen);
    DrawTextureRec(renderer.output(), {0, 0, (float)SCREEN_W, -(float)SCREEN_H}, {0, 0}, WHITE);
    EndTextureMode();
}

void QuitPrompt::reset() {
    active = false;
    yesSelected = false;
}

void QuitPrompt::unload() {
    if (frozen.id) {
        UnloadRenderTexture(frozen);
        frozen = {};
    }
}

int QuitPrompt::frame(Renderer& renderer, bool justOpened) {
    Vector2 m = mouse(SCREEN_W, SCREEN_H);
    int answer = justOpened ? 0 : quitAnswer(yesSelected, m);
    BeginTextureMode(renderer.rt());
    DrawTextureRec(frozen.texture, {0, 0, (float)SCREEN_W, -(float)SCREEN_H}, {0, 0}, WHITE);
    if (answer == 0) {
        DrawRectangle(0, 0, SCREEN_W, SCREEN_H, {0, 0, 0, 150});
        DrawRectangle(36, 82, 248, 76, {20, 22, 28, 255});
        DrawRectangleLines(36, 82, 248, 76, {200, 196, 170, 255});
        const char* q = "Would you like to quit this game?";
        DrawTextEx(font(), q, {(float)(SCREEN_W / 2 - (int)std::strlen(q) * 7 / 2), 100}, FONT_SIZE, 0, {230, 226, 210, 255});
        for (int yes = 1; yes >= 0; yes--) {
            Rectangle b = quitButton(yes);
            bool on = yesSelected == (bool)yes;
            DrawRectangleRec(b, on ? Color{200, 196, 170, 255} : Color{44, 48, 58, 255});
            const char* s = yes ? "YES" : "NO";
            DrawTextEx(font(), s, {b.x + b.width / 2 - (float)std::strlen(s) * 7 / 2, b.y + 2}, FONT_SIZE, 0,
                       on ? Color{20, 22, 28, 255} : Color{170, 174, 184, 255});
        }
        DrawRectangle((int)m.x, (int)m.y, 1, 7, WHITE);
        DrawRectangle((int)m.x, (int)m.y, 5, 1, WHITE);
        DrawRectangle((int)m.x + 1, (int)m.y + 1, 1, 4, WHITE);
    }
    EndTextureMode();
    present(renderer.output(), SCREEN_W, SCREEN_H);
    if (answer == 2) {
        active = false;
        script::pause(false);
    }
    return answer;
}

void drawErrorScreen(Renderer& renderer, const std::string& err, const char* hint) {
    renderer.setResolution(SCREEN_W, SCREEN_H);
    BeginTextureMode(renderer.rt());
    ClearBackground(Color{18, 12, 16, 255});
    DrawRectangle(12, 16, SCREEN_W - 24, SCREEN_H - 32, Color{28, 16, 22, 255});
    DrawRectangleLines(12, 16, SCREEN_W - 24, SCREEN_H - 32, hex(0xe05a68));
    mono("SCRIPT ERROR", 22, 24, hex(0xff7a86));
    int y = 44;
    size_t pos = 0;
    while (pos < err.size() && y < SCREEN_H - 42) {
        size_t nl = err.find('\n', pos);
        std::string line = (nl == std::string::npos) ? err.substr(pos) : err.substr(pos, nl - pos);
        if (line.size() > 38) line = line.substr(0, 37) + ".";
        mono(line, 22, y, hex(0xe6dce0));
        y += 13;
        if (nl == std::string::npos) break;
        pos = nl + 1;
    }
    if (hint && *hint) mono(hint, 22, SCREEN_H - 32, hex(0xffd040));
    EndTextureMode();
    present(renderer.output(), SCREEN_W, SCREEN_H);
}

}  // namespace launcher
