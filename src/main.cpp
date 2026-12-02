// PYX - a tiny PSX-style 3D fantasy console with Python scripting.
//
// usage: pyx [cart_dir] [--run] [--shot out.png]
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
#include "boot.h"
#include "sound.h"
#include <algorithm>
#include "audio.h"
#include "cartfile.h"
#include "raylib.h"
#include "renderer.h"
#include "script.h"
#include "ui.h"
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <string>
#include <system_error>

using namespace ui;

namespace {

enum class Mode { Editor, Game, Discs, Boot };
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
    BootScreen boot;
    bool fromDiscs = false;  // Esc in the game goes back to the disc case
    RenderTexture2D canvas{};
    Mode mode = Mode::Editor;
    int tab = TAB_CODE;
    std::string cartName;
    long mtime = 0;
    float pollTimer = 0;
    bool quitArmed = false;
    bool cartMenu = false;
    bool wantDiscs = false;  // applied between frames
    bool wantResToggle = false;  // applied between frames
    std::vector<std::string> carts;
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

    // ---- export / import (.pyxcart) ----
    void exportCurrentCart() {
        saveAll();
        std::filesystem::path cartDir = GetWorkingDirectory();
        std::filesystem::path out = cartfile::exportDir(cartDir.parent_path()) / (cartName + ".pyxcart");
        std::string err;
        if (cartfile::exportCart(cartDir, out, err)) {
            toast("exported " + out.filename().string() + " to " + out.parent_path().filename().string());
            cartfile::reveal(out);
        } else {
            toast("export failed: " + err, true);
        }
    }

    void importCartFile(const std::string& file) {
        std::string name, err;
        std::filesystem::path cartsDir = std::filesystem::path(GetWorkingDirectory()).parent_path();
        if (!cartfile::importCart(file, cartsDir, name, err)) { toast("import failed: " + err, true); return; }
        switchCart(name);
        toast("imported " + name);
    }

    void handleDroppedFiles() {
        if (!IsFileDropped()) return;
        FilePathList dropped = LoadDroppedFiles();
        std::vector<std::string> paths;
        for (unsigned i = 0; i < dropped.count; i++) paths.push_back(dropped.paths[i]);
        UnloadDroppedFiles(dropped);
        for (const std::string& p : paths) {
            if (IsFileExtension(p.c_str(), ".pyxcart")) importCartFile(p);
            else toast("drop a .pyxcart file to import a cart", true);
        }
    }

    // ---- carts ----
    // (Re)load every editor from the cart in the current directory.
    void loadCart() {
        cartName = GetFileName(GetWorkingDirectory());
        SetWindowTitle(("PYX - " + cartName).c_str());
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

    // Carts are the folders next to this one that contain a main.py.
    void findCarts() {
        carts.clear();
        FilePathList list = LoadDirectoryFiles("..");
        for (unsigned i = 0; i < list.count; i++) {
            std::string p = list.paths[i];
            if (DirectoryExists(p.c_str()) && FileExists((p + "/" + MAIN_PY).c_str())) carts.push_back(GetFileName(p.c_str()));
        }
        UnloadDirectoryFiles(list);
        std::sort(carts.begin(), carts.end());
    }

    void openCartMenu() {
        findCarts();
        cartMenu = true;
    }

    // ---- disc case ----
    void openDiscs() {
        findCarts();
        cartMenu = false;
        soundEd.stopPlayback();
        audio::stopAll();
        mode = Mode::Discs;
        discCase.open(&renderer, carts, cartName);
    }

    void discFrame() {
        DiscCase::Result r = discCase.frame();
        present(renderer.output(), SCREEN_W, SCREEN_H);
        if (r == DiscCase::NONE) return;
        mode = Mode::Editor;
        if (r == DiscCase::CLOSE) return;
        switchCart(discCase.chosen());
        if (r == DiscCase::PLAY) startBoot();
    }

    // The logo plays, then the game starts.
    void startBoot() {
        audio::stopAll();
        mode = Mode::Boot;
        boot.start(&renderer);
    }

    void bootFrame() {
        BootScreen::Result r = boot.frame();
        present(renderer.output(), SCREEN_W, SCREEN_H);
        if (r == BootScreen::CANCEL) openDiscs();
        if (r != BootScreen::DONE) return;
        runGame();
        fromDiscs = mode == Mode::Game;
    }

    void switchCart(const std::string& name) {
        cartMenu = false;
        if (name == cartName) return;
        saveAll();
        audio::stopAll();
        if (!ChangeDirectory(("../" + name).c_str())) return;
        loadCart();
    }

    void drawCartMenu(Vector2 m) {
        DrawRectangle(SIDEBAR_W, 0, EDIT_W - SIDEBAR_W, EDIT_H, Color{0, 0, 0, 160});
        int w = 240, rowH = 16, h = 78 + (int)carts.size() * rowH;
        int x = SIDEBAR_W + 40, y = std::max(20, EDIT_H - 40 - h);
        Rectangle box{(float)x, (float)y, (float)w, (float)h};
        DrawRectangleRec(box, col::panel);
        DrawRectangleLinesEx(box, 1, col::faint);
        mono("OPEN CART", x + 8, y + 8, col::accent);
        bool clicked = IsMouseButtonPressed(MOUSE_BUTTON_LEFT);
        for (size_t i = 0; i < carts.size(); i++) {
            Rectangle r{(float)x + 4, (float)(y + 26 + i * rowH), (float)w - 8, (float)rowH - 2};
            bool hov = CheckCollisionPointRec(m, r), cur = carts[i] == cartName;
            if (hov) DrawRectangleRec(r, col::sel);
            mono((cur ? "> " : "  ") + carts[i], (int)r.x + 4, (int)r.y + 3, cur ? col::accent : col::text);
            if (hov && clicked) { switchCart(carts[i]); return; }
        }
        // export the current cart / how to import
        Rectangle ex{(float)x + 8, (float)(y + h - 48), (float)w - 16, 15};
        bool exHov = CheckCollisionPointRec(m, ex);
        DrawRectangleRec(ex, exHov ? hex(0x2f8f57) : col::panelHi);
        std::string exLabel = "EXPORT " + cartName + ".pyxcart";
        mono(exLabel, (int)(ex.x + (ex.width - monoWidth(exLabel)) / 2), (int)ex.y + 2, exHov ? WHITE : col::text);
        if (exHov && clicked) { cartMenu = false; exportCurrentCart(); return; }
        mono("import: drop a .pyxcart here", x + 8, y + h - 28, col::dim);
        mono("Esc to close", x + 8, y + h - 14, col::faint);
        if (IsKeyPressed(KEY_ESCAPE) || (clicked && !CheckCollisionPointRec(m, box))) cartMenu = false;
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

    void runGame() {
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
        mode = Mode::Game;
        if (!script::load(MAIN_PY)) showError();
    }

    void stopGame() {
        audio::stopAll();
        mode = Mode::Editor;
        if (fromDiscs) openDiscs();
        fromDiscs = false;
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

        Rectangle discR{0, (float)EDIT_H - 76, (float)SIDEBAR_W - 1, 18};
        if (CheckCollisionPointRec(m, discR)) DrawRectangleRec(discR, hex(0x1d1f27));
        DrawCircle(14, EDIT_H - 67, 6, hex(0x8b9bb4));
        DrawCircle(14, EDIT_H - 67, 2, col::panel);
        mono("DISCS", 24, EDIT_H - 72, col::dim);

        Rectangle resR{0, (float)EDIT_H - 56, (float)SIDEBAR_W - 1, 18};
        if (CheckCollisionPointRec(m, resR)) DrawRectangleRec(resR, hex(0x1d1f27));
        mono("RES", 8, EDIT_H - 53, col::faint);
        mono(resScale() == 1 ? "1X" : "2X", SIDEBAR_W - 20, EDIT_H - 53, col::dim);

        Rectangle cartR{0, (float)EDIT_H - 34, (float)SIDEBAR_W - 1, 32};
        if (CheckCollisionPointRec(m, cartR)) DrawRectangleRec(cartR, hex(0x1d1f27));
        mono("CART", 8, EDIT_H - 30, col::faint);
        mono("^O", SIDEBAR_W - 20, EDIT_H - 30, col::faint);
        std::string name = cartName.size() > 8 ? cartName.substr(0, 7) + "." : cartName;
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
        if (mod && IsKeyPressed(KEY_O)) openCartMenu();
        if (IsKeyPressed(KEY_F9)) wantDiscs = true;

        // the cart menu sits on top of everything and takes the mouse while it's open
        if (cartMenu) {
            while (GetCharPressed()) {}
            soundEd.stopPlayback();
            BeginTextureMode(canvas);
            ClearBackground(col::bg);
            drawSidebar(m);
            drawCartMenu(m);
            drawToast();
            EndTextureMode();
            present(canvas.texture, EDIT_W, EDIT_H);
            return;
        }

        // sidebar clicks
        if (button({6, 28, SIDEBAR_W - 12, 18}, m)) { runGame(); return; }
        // (don't return early here: skipping the frame would leave this click "pressed" next frame,
        // and the menu would read it as a click outside itself and close immediately)
        if (button({0, (float)EDIT_H - 34, (float)SIDEBAR_W - 1, 32}, m)) openCartMenu();
        if (button({0, (float)EDIT_H - 76, (float)SIDEBAR_W - 1, 18}, m)) wantDiscs = true;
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

    void gameFrame() {
        if (IsKeyPressed(KEY_ESCAPE)) { stopGame(); return; }
        if (modDown() && IsKeyPressed(KEY_R)) {  // restart
            bool keep = fromDiscs;
            runGame();
            fromDiscs = keep && mode == Mode::Game;
            return;
        }
        GetCharPressed();  // keep the text queue from filling up
        bool ok = script::update() && script::draw();
        renderer.flush();
        if (!ok) { showError(); return; }
        present(renderer.output(), SCREEN_W, SCREEN_H);
    }
};

}  // namespace

namespace fs = std::filesystem;

// Where to find the cart when none is given on the command line:
//   1. carts/demo in the current folder (running from the project while developing)
//   2. carts/demo next to the executable (the Windows zip: PYX.exe + carts/)
//   3. Documents/PYX/carts/demo, copied there on first run from the app bundle (macOS PYX.app,
//      which may be read-only after downloading)
std::string findDefaultCart() {
    std::error_code ec;
    if (fs::is_directory("carts/demo", ec)) return "carts/demo";
#ifdef PYX_DEV_CARTS
    // personal build (tools/dev-app.sh): always work on the project's own carts
    if (fs::is_directory(fs::path(PYX_DEV_CARTS) / "demo", ec)) return (fs::path(PYX_DEV_CARTS) / "demo").string();
#endif
    fs::path exeDir = GetApplicationDirectory();
    if (fs::is_directory(exeDir / "carts" / "demo", ec)) return (exeDir / "carts" / "demo").string();

    const char* home = std::getenv("HOME");
    if (!home) home = std::getenv("USERPROFILE");
    if (!home) return "carts/demo";
    fs::path userCarts = fs::path(home) / "Documents" / "PYX" / "carts";
    fs::path bundled = exeDir / ".." / "Resources" / "carts";
    if (!fs::is_directory(userCarts / "demo", ec) && fs::is_directory(bundled, ec)) {
        fs::create_directories(userCarts, ec);
        fs::copy(bundled, userCarts, fs::copy_options::recursive | fs::copy_options::skip_existing, ec);
    }
    return (userCarts / "demo").string();
}

int main(int argc, char** argv) {
    std::string cart;
    std::string shotPath;
    int shotFrames = 120;  // --shot out.png : run ~2s, save a screenshot, quit (for testing)
    bool startRunning = false;
    int res = 0;  // 0 = remembered setting; --res 1|2 overrides (testing)
    for (int i = 1; i < argc; i++) {
        std::string a = argv[i];
        if (a == "--shot" && i + 1 < argc) shotPath = argv[++i];
        else if (a == "--frames" && i + 1 < argc) shotFrames = std::atoi(argv[++i]);  // how long --shot runs
        else if (a == "--res" && i + 1 < argc) res = std::atoi(argv[++i]) == 2 ? 2 : 1;
        else if (a == "--run") startRunning = true;
        else if (a == "--model" || a == "--sound" || a == "--paint" || a == "--fx" || a == "--discs" || a == "--boot" || a == "--export-cart" || a == "--import-cart") i++;  // handled later
        else if (a == "--export-sound") i += 2;
        else if (a == "--anim") i += 3;
        else if (a.rfind("--", 0) == 0) {}  // other flags handled later
        else cart = a;
    }

    unsigned flags = FLAG_WINDOW_RESIZABLE | FLAG_VSYNC_HINT;
    if (cart.empty()) cart = findDefaultCart();
    if (!shotPath.empty()) flags |= FLAG_WINDOW_UNFOCUSED;  // test runs shouldn't steal keyboard focus
    SetConfigFlags(flags);
    SetTraceLogLevel(LOG_WARNING);
    InitWindow(BASE_W * 2, BASE_H * 2, "PYX");
    SetExitKey(KEY_NULL);  // Esc is used by the editor/game, not for quitting
    SetTargetFPS(60);
    audio::init();
    ui::initFont();
    if (!shotPath.empty()) audio::setMuted(true);  // test runs stay silent

    if (!ChangeDirectory(cart.c_str())) {
        TraceLog(LOG_ERROR, "cart directory not found: %s", cart.c_str());
        CloseWindow();
        return 1;
    }

    App app;
    app.cartName = GetFileName(GetWorkingDirectory());
    SetWindowTitle(("PYX - " + app.cartName).c_str());
    app.renderer.init();
    if (res == 0) res = shotPath.empty() ? loadResSetting() : 1;  // screenshots don't depend on user settings
    app.setRes(res);
    script::init(&app.renderer);
    app.loadCart();
    app.mtime = GetFileModTime(MAIN_PY);
    for (int i = 1; i < argc; i++)
        if (std::string(argv[i]) == "--map") app.tab = TAB_MAP;
        else if (std::string(argv[i]) == "--map3d") { app.tab = TAB_MAP; app.mapEd.debugView3D(); }
        else if (std::string(argv[i]) == "--model" && i + 1 < argc) { app.tab = TAB_MODEL; app.modelEd.open(argv[++i]); }
        else if (std::string(argv[i]) == "--sound" && i + 1 < argc) { app.tab = TAB_SOUND; app.soundEd.open(argv[++i]); }
        else if (std::string(argv[i]) == "--paint" && i + 1 < argc) { app.tab = TAB_PAINT; app.paintEd.open(argv[++i]); }
        else if (std::string(argv[i]) == "--discs" && i + 1 < argc) { app.openDiscs(); app.discCase.debugState(argv[++i]); }
        else if (std::string(argv[i]) == "--boot" && i + 1 < argc) { app.startBoot(); app.boot.debugTime((float)std::atof(argv[++i])); }
        else if (std::string(argv[i]) == "--fx" && i + 1 < argc) { app.tab = TAB_FX; app.fxEd.open(argv[++i]); }
        else if (std::string(argv[i]) == "--export-cart" && i + 1 < argc) {  // --export-cart out.pyxcart (testing)
            std::string err;
            if (!cartfile::exportCart(GetWorkingDirectory(), argv[++i], err)) TraceLog(LOG_ERROR, "export: %s", err.c_str());
        } else if (std::string(argv[i]) == "--import-cart" && i + 1 < argc) {  // --import-cart file.pyxcart (testing)
            app.importCartFile(argv[++i]);
            TraceLog(LOG_WARNING, "import: %s", app.toastMsg.c_str());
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
        else if (std::string(argv[i]) == "--anim" && i + 3 < argc) {  // --anim <anim> <time> <group index>
            app.modelEd.debugAnimate(argv[i + 1], (float)std::atof(argv[i + 2]), std::atoi(argv[i + 3]));
            i += 3;
        }
    if (startRunning) app.runGame();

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
        if (app.wantDiscs) { app.wantDiscs = false; app.openDiscs(); }
        app.pollDisk();
        if (app.mode == Mode::Game) app.gameFrame();
        else if (app.mode == Mode::Discs) app.discFrame();
        else if (app.mode == Mode::Boot) app.bootFrame();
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
    app.discCase.unload();
    app.boot.unload();
    app.renderer.shutdown();
    CloseWindow();
    return 0;
}
