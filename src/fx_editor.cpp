#include "fx_editor.h"
#include "map.h"
#include "raymath.h"
#include "renderer.h"
#include "ui.h"
#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdio>

using namespace ui;

namespace {
constexpr int TOOLBAR_H = 16;

std::string cleanName(const std::string& s) {
    std::string out;
    for (char c : s)
        if (std::isalnum((unsigned char)c) || c == '_' || c == '-') out += c;
    return out;
}
}  // namespace

// ---------- setup ----------
void FxEditor::init(Renderer* r) {
    R = r;
    ui.onBegin = [this](const void* key) { pushUndo(key); };
    ui.onChange = [this]() { changed(); };
    refreshNames();
    if (!names.empty()) {
        switchTo(names[0]);
    } else {
        name = nameEdit = "fx1";  // unsaved until the first edit + save
        fx = fxPresets()[0].def;
        syncRgb();
    }
}

void FxEditor::refreshNames() {
    names.clear();
    if (!DirectoryExists("particles")) return;
    FilePathList files = LoadDirectoryFiles("particles");
    for (unsigned i = 0; i < files.count; i++)
        if (IsFileExtension(files.paths[i], ".txt")) names.push_back(GetFileNameWithoutExt(files.paths[i]));
    UnloadDirectoryFiles(files);
    std::sort(names.begin(), names.end());
}

void FxEditor::open(const std::string& n) { switchTo(n); }

void FxEditor::switchTo(const std::string& n) {
    if (dirty_) save();
    refreshNames();
    name = nameEdit = n;
    fx = EffectDef{};
    fx.load(fxPath(n));
    dirty_ = false;
    undoStack.clear();
    redoStack.clear();
    ui.unfocus();
    syncRgb();
    restart();
}

void FxEditor::newEffect() {
    if (dirty_) save();
    int i = 1;
    while (FileExists(fxPath("fx" + std::to_string(i)).c_str())) i++;
    name = nameEdit = "fx" + std::to_string(i);
    fx = fxPresets()[0].def;
    undoStack.clear();
    redoStack.clear();
    save();
    refreshNames();
    syncRgb();
    restart();
}

void FxEditor::commitRename() {
    std::string clean = cleanName(nameEdit);
    if (clean.empty() || clean == name) { nameEdit = name; return; }
    if (FileExists(fxPath(clean).c_str())) {
        setStatus("an effect named '" + clean + "' already exists");
        nameEdit = name;
        return;
    }
    std::string old = fxPath(name);
    name = nameEdit = clean;
    if (save() && FileExists(old.c_str())) std::remove(old.c_str());
    refreshNames();
}

bool FxEditor::save() {
    if (!fx.save(fxPath(name))) { setStatus("could not save " + fxPath(name)); return false; }
    dirty_ = false;
    refreshNames();
    setStatus("saved " + fxPath(name));
    return true;
}

void FxEditor::changed() { dirty_ = true; }

void FxEditor::setStatus(const std::string& s) {
    status = s;
    statusTime = GetTime();
}

void FxEditor::pushUndo(const void* key) {
    double now = GetTime();
    if (key && key == lastUndoKey && now - lastUndoTime < 0.6) { lastUndoTime = now; return; }
    undoStack.push_back(fx);
    if (undoStack.size() > 200) undoStack.erase(undoStack.begin());
    redoStack.clear();
    lastUndoKey = key;
    lastUndoTime = now;
}

void FxEditor::undo() {
    if (undoStack.empty()) return;
    redoStack.push_back(fx);
    fx = undoStack.back();
    undoStack.pop_back();
    lastUndoKey = nullptr;
    syncRgb();
    changed();
}

void FxEditor::redo() {
    if (redoStack.empty()) return;
    undoStack.push_back(fx);
    fx = redoStack.back();
    redoStack.pop_back();
    lastUndoKey = nullptr;
    syncRgb();
    changed();
}

void FxEditor::syncRgb() {
    for (int i = 0; i < 3; i++) rgb[i] = (float)((fx.color[colorIdx] >> (16 - i * 8)) & 255);
}

void FxEditor::restart() {
    system.clear();
    wait = 0;
}

// ---------- preview ----------
// Falling effects (snow, rain) start up high.
Vector3 FxEditor::emitPos() const { return {0, fx.aim < 0 ? 3.0f : 0.4f, 0}; }

void FxEditor::prerender() {
    float dt = std::min(GetFrameTime(), 0.1f);
    auto def = std::make_shared<const EffectDef>(fx);
    if (streaming) {
        system.stream(def, dt, emitPos());
    } else {
        wait -= dt;
        if (wait <= 0) {
            system.spawn(def, (int)fx.count, emitPos());
            wait = fx.life * (1 + fx.vary) + 0.4f;
        }
    }
    system.update(dt, [](float, float, float, float* out) { *out = 0; return true; });

    R->clearColor = hex(0x1c2030);
    R->fogColor = R->clearColor;
    R->fogNear = 1000;
    R->fogFar = 2000;
    R->ambient = 0.45f;
    R->lightDir = {-0.5f, -1, -0.4f};
    R->camera.target = {0, 1.1f, 0};
    R->camera.position = Vector3Subtract(R->camera.target, Vector3Scale(yawPitchDir(yaw, pitch), dist));
    R->camera.up = {0, 1, 0};
    R->camera.fovy = 50;
    R->camera.projection = CAMERA_PERSPECTIVE;
    R->prim(Prim::Plane, {0, 0, 0}, {8, 1, 8}, {0, 0, 0}, hex(0x3a4466), 1);
    system.draw(*R);
    R->flush();
}

// ---------- frame ----------
void FxEditor::frame(Rectangle a) {
    area = a;
    lastM = m;
    m = mouse(EDIT_W, EDIT_H);
    const float vw = (float)(SCREEN_W * viewScale()), vh = (float)(SCREEN_H * viewScale());
    viewR = {a.x, a.y + TOOLBAR_H, vw, vh};
    listR = {a.x + vw, a.y + TOOLBAR_H, a.width - vw, a.height - TOOLBAR_H};
    panelR = {a.x, viewR.y + vh, vw, a.height - TOOLBAR_H - vh};
    if (ui.focused() != &nameEdit) nameEdit = name;

    ui.begin(m, orbiting);
    DrawRectangleRec(a, col::bg);
    handleKeys();
    viewport();
    toolbar();
    sidePanel();
    panel();
    ui.end();
}

void FxEditor::handleKeys() {
    if (ui.typing()) {
        if (ui.textInput()) commitRename();
        return;
    }
    while (GetCharPressed()) {}
    if (modDown()) {
        if (keyRep(KEY_Z)) shiftDown() ? redo() : undo();
        if (keyRep(KEY_Y)) redo();
        return;
    }
    if (IsKeyPressed(KEY_SPACE)) {
        if (streaming) restart();
        else wait = 0;
    }
    if (IsKeyPressed(KEY_E)) { streaming = !streaming; restart(); }
}

void FxEditor::viewport() {
    bool inView = CheckCollisionPointRec(m, viewR);
    float wheel = GetMouseWheelMove();
    if (inView && wheel != 0 && !ui.busy()) dist = std::clamp(dist * (wheel > 0 ? 0.85f : 1.18f), 1.5f, 25.0f);
    bool down = IsMouseButtonDown(MOUSE_BUTTON_LEFT) || IsMouseButtonDown(MOUSE_BUTTON_RIGHT);
    if (inView && !ui.busy() && (IsMouseButtonPressed(MOUSE_BUTTON_LEFT) || IsMouseButtonPressed(MOUSE_BUTTON_RIGHT))) {
        orbiting = true;
        ui.unfocus();
    }
    if (!down) orbiting = false;
    if (orbiting) {
        yaw += (m.x - lastM.x) * 0.5f / resScale();
        pitch = std::clamp(pitch - (m.y - lastM.y) * 0.5f / resScale(), -89.0f, 5.0f);
    }
    DrawTexturePro(R->output(), {0, 0, (float)SCREEN_W, -(float)SCREEN_H}, viewR, {0, 0}, 0, WHITE);
    bool showStatus = !status.empty() && GetTime() - statusTime < 3.0;
    DrawRectangle((int)viewR.x, (int)(viewR.y + viewR.height) - 12, (int)viewR.width, 12, Color{0, 0, 0, 150});
    mono(showStatus ? status : "drag orbit  wheel zoom  SPACE again  E mode", (int)viewR.x + 4,
         (int)(viewR.y + viewR.height) - 10, showStatus ? col::green : col::dim);
    std::string n = std::to_string(system.alive());
    mono(n, (int)(viewR.x + viewR.width) - monoWidth(n) - 4, (int)viewR.y + 3, col::dim);
    mono(std::string(streaming ? "emit" : "burst") + "(\"" + name + "\", x, y, z)", (int)viewR.x + 4, (int)viewR.y + 3, col::api);
}

void FxEditor::toolbar() {
    int x = (int)area.x, y = (int)area.y;
    DrawRectangle(x, y, (int)area.width, TOOLBAR_H, col::panel);
    DrawRectangle(x, y + TOOLBAR_H - 1, (int)area.width, 1, col::line);
    int idx = (int)(std::find(names.begin(), names.end(), name) - names.begin());
    int n = (int)names.size();
    if (ui.button("<", x + 3, y + 2, false, 11) && n > 0) switchTo(names[(idx - 1 + n) % n]);
    ui.textField(nameEdit, x + 16, y + 2, 78);
    if (ui.button(">", x + 96, y + 2, false, 11) && n > 0) switchTo(names[(idx + 1) % n]);
    if (dirty_) mono("*", x + 108, y + 3, col::accent);
    if (ui.button("NEW", x + 116, y + 2)) newEffect();
    int bx = (int)(area.x + area.width) - 104;
    if (ui.button("BURST", bx, y + 2, !streaming, 50) && streaming) { streaming = false; restart(); }
    if (ui.button("STREAM", bx + 52, y + 2, streaming, 50) && !streaming) { streaming = true; restart(); }
}

void FxEditor::sidePanel() {
    DrawRectangleRec(listR, col::panel);
    DrawRectangle((int)listR.x, (int)listR.y, 1, (int)listR.height, col::line);
    int x = (int)listR.x + 4, y = (int)listR.y + 4;
    mono("START FROM", x, y, col::faint);
    y += 13;
    const auto& presets = fxPresets();
    for (size_t i = 0; i < presets.size(); i++)
        if (ui.button(presets[i].name, x + (int)(i % 2) * 44, y + (int)(i / 2) * 13, false, 42)) {
            pushUndo();
            fx = presets[i].def;
            syncRgb();
            changed();
            restart();
        }
    y += (int)(presets.size() + 1) / 2 * 13 + 6;

    mono("EFFECTS", x, y, col::faint);
    int rowsY = y + 13;
    int rows = ((int)(listR.y + listR.height) - rowsY - 2) / LH;
    if (CheckCollisionPointRec(m, listR)) listScroll -= (int)GetMouseWheelMove() * 2;
    listScroll = std::clamp(listScroll, 0, std::max(0, (int)names.size() - rows));
    const size_t maxLabel = (size_t)((listR.width - 8) / CW);
    for (int r = 0; r < rows && listScroll + r < (int)names.size(); r++) {
        std::string n = names[listScroll + r];
        Rectangle rr{listR.x + 1, (float)(rowsY + r * LH - 1), listR.width - 1, (float)LH};
        bool hov = CheckCollisionPointRec(m, rr) && !orbiting && !ui.busy();
        if (n == name) DrawRectangleRec(rr, col::sel);
        else if (hov) DrawRectangleRec(rr, col::panelHi);
        mono(n.size() > maxLabel ? n.substr(0, maxLabel - 1) + "." : n, x, rowsY + r * LH, n == name ? col::text : col::dim);
        if (hov && IsMouseButtonPressed(MOUSE_BUTTON_LEFT) && n != name) { switchTo(n); break; }
    }
}

// ---------- settings ----------
void FxEditor::panel() {
    DrawRectangleRec(panelR, col::panel);
    DrawRectangle((int)panelR.x, (int)panelR.y, (int)panelR.width, 1, col::line);
    const int x = (int)panelR.x + 5, RH = 16, CX = 79;
    int y = (int)panelR.y + 6;

    ui.numField("COUNT", fx.count, 1, x, y, 34);
    ui.numField("RATE", fx.rate, 1, x + CX, y, 36);
    ui.numField("LIFE", fx.life, 0.05f, x + CX * 2, y, 36);
    ui.numField("VARY", fx.vary, 0.05f, x + CX * 3, y, 36);
    y += RH;
    ui.numField("SPEED", fx.speed, 0.1f, x, y, 34);
    ui.numField("CONE", fx.cone, 5, x + CX, y, 36);
    ui.numField("AIM", fx.aim, 5, x + CX * 2, y, 36);
    ui.numField("DRAG", fx.drag, 0.1f, x + CX * 3, y, 36);
    y += RH;
    ui.numField("GRAV", fx.gravity, 0.5f, x, y, 36);
    ui.numField("AREA", fx.area, 0.05f, x + CX, y, 36);
    ui.numField("SPIN", fx.spin, 15, x + CX * 2, y, 36);
    if (ui.button("HIT", x + CX * 3, y, fx.collide, 30)) { pushUndo(); fx.collide = !fx.collide; changed(); }
    ui.numField("", fx.bounce, 0.05f, x + CX * 3 + 31, y, 36);
    y += RH;
    ui.numField("SIZE", fx.size, 0.02f, x, y, 36);
    ui.numField("TO", fx.sizeEnd, 0.02f, x + CX, y, 36);
    std::string shape = FX_SHAPE_NAMES[fx.shape];
    if (ui.button(shape, x + CX * 2 - 10, y, false, 50)) { pushUndo(); fx.shape = (fx.shape + 1) % FX_SHAPE_COUNT; changed(); }
    if (ui.button("GLOW", x + CX * 2 + 46, y, fx.glow, 46)) { pushUndo(); fx.glow = !fx.glow; changed(); }
    if (ui.button("FADE", x + CX * 2 + 98, y, fx.fade, 46)) { pushUndo(); fx.fade = !fx.fade; changed(); }
    y += RH;

    // colors: start > middle > end
    mono("COLOR", x, y + 1, col::dim);
    for (int i = 0; i < 3; i++) {
        Rectangle r{(float)(x + 42 + i * 24), (float)y, 20, 11};
        DrawRectangleRec(r, hex(fx.color[i]));
        if (i == colorIdx) DrawRectangleLinesEx({r.x - 1, r.y - 1, r.width + 2, r.height + 2}, 1, WHITE);
        if (CheckCollisionPointRec(m, r) && IsMouseButtonPressed(MOUSE_BUTTON_LEFT) && !orbiting && !ui.busy()) {
            colorIdx = i;
            syncRgb();
        }
    }
    if (ui.swatches(fx.color[colorIdx], x + 126, y)) syncRgb();
    y += RH;
    bool edit = false;
    const char* chan[3] = {"R", "G", "B"};
    for (int i = 0; i < 3; i++) edit |= ui.numField(chan[i], rgb[i], 5, x + i * 45, y, 28);
    if (edit) {
        unsigned c = 0;
        for (float& v : rgb) {
            v = std::clamp(v, 0.0f, 255.0f);
            c = (c << 8) | (unsigned)v;
        }
        fx.color[colorIdx] = c;
    }
    ui.texPicker(*R, fx.tex, x + 146, y);
    fx.clamp();
}
