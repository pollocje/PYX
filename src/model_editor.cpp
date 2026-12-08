#include "model_editor.h"
#include "map.h"  // yawPitchDir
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
constexpr int VIEW_W = SCREEN_W, VIEW_H = SCREEN_H;
const float GRIDS[] = {0.0625f, 0.125f, 0.25f, 0.5f};
constexpr float TIME_STEP = 0.05f;  // keyframe time snapping (seconds)
float snapTo(float v, float g) { return std::round(v / g) * g; }

void drawWires(Matrix mt, Color c) {
    Vector3 k[8];
    for (int i = 0; i < 8; i++)
        k[i] = Vector3Transform({(i & 1) ? 0.51f : -0.51f, (i & 2) ? 0.51f : -0.51f, (i & 4) ? 0.51f : -0.51f}, mt);
    const int e[12][2] = {{0, 1}, {2, 3}, {4, 5}, {6, 7}, {0, 2}, {1, 3}, {4, 6}, {5, 7}, {0, 4}, {1, 5}, {2, 6}, {3, 7}};
    for (auto& ed : e) DrawLine3D(k[ed[0]], k[ed[1]], c);
}

void drawPivot(Vector3 p) {
    const float s = 0.18f;
    DrawLine3D({p.x - s, p.y, p.z}, {p.x + s, p.y, p.z}, hex(0xff5a6e));
    DrawLine3D({p.x, p.y - s, p.z}, {p.x, p.y + s, p.z}, hex(0x5fd38d));
    DrawLine3D({p.x, p.y, p.z - s}, {p.x, p.y, p.z + s}, hex(0x6ec8ff));
}

std::string cleanName(const std::string& s) {
    std::string out;
    for (char c : s)
        if (std::isalnum((unsigned char)c) || c == '_' || c == '-') out += c;
    return out;
}
}  // namespace

// ---------- setup ----------
void ModelEditor::init(Renderer* r) {
    R = r;
    ui.onBegin = [this](const void* key) { pushUndo(key); };
    ui.onChange = [this]() { changed(); };
    refreshNames();
    if (!names.empty()) {
        switchTo(names[0]);
    } else {
        // Empty disc: start an unsaved model; it's written to disk on the first edit + save.
        name = nameEdit = "model1";
        model.parts = {Part{}};
        frameModel();
    }
}

void ModelEditor::refreshNames() {
    names.clear();
    if (!DirectoryExists("models")) return;
    FilePathList files = LoadDirectoryFiles("models");
    for (unsigned i = 0; i < files.count; i++)
        if (IsFileExtension(files.paths[i], ".txt")) names.push_back(GetFileNameWithoutExt(files.paths[i]));
    UnloadDirectoryFiles(files);
    std::sort(names.begin(), names.end());
}

void ModelEditor::open(const std::string& n) { switchTo(n); }

void ModelEditor::debugAnimate(const std::string& a, float t, int g) {
    animMode = true;
    for (size_t i = 0; i < model.anims.size(); i++)
        if (model.anims[i].name == a) curAnim = (int)i;
    animTime = t;
    selGroup = g < (int)model.groups.size() ? g : -1;
}

void ModelEditor::switchTo(const std::string& n) {
    if (dirty_) save();
    name = nameEdit = n;
    model.load(modelPath(n));
    sel = selGroup = -1;
    curAnim = 0;
    animTime = 0;
    playing = false;
    dirty_ = false;
    undoStack.clear();
    redoStack.clear();
    ui.unfocus();
    frameModel();
}

void ModelEditor::newModel() {
    if (dirty_) save();
    int i = 1;
    while (FileExists(modelPath("model" + std::to_string(i)).c_str())) i++;
    name = nameEdit = "model" + std::to_string(i);
    model = PyxModel{};
    model.parts.push_back(Part{});
    sel = 0;
    selGroup = -1;
    curAnim = 0;
    animTime = 0;
    undoStack.clear();
    redoStack.clear();
    save();
    refreshNames();
    frameModel();
}

void ModelEditor::commitRename() {
    std::string clean = cleanName(nameEdit);
    if (clean.empty() || clean == name) { nameEdit = name; return; }
    if (FileExists(modelPath(clean).c_str())) {
        setStatus("a model named '" + clean + "' already exists");
        nameEdit = name;
        return;
    }
    std::string old = modelPath(name);
    name = nameEdit = clean;
    save();
    if (FileExists(old.c_str())) std::remove(old.c_str());
    refreshNames();
    setStatus("renamed - in Python: model(\"" + name + "\", x, y, z)");
}

void ModelEditor::commitAnimRename() {
    Anim* a = anim();
    if (!a) return;
    std::string clean = cleanName(animNameEdit);
    if (clean.empty() || clean == a->name) return;
    if (model.anim(clean)) { setStatus("there's already an animation called '" + clean + "'"); return; }
    pushUndo();
    model.anim(a->name)->name = clean;
    changed();
}

void ModelEditor::commitGroupRename() {
    if (selGroup < 0) return;
    std::string clean = cleanName(groupNameEdit);
    const std::string old = model.groups[selGroup].name;
    if (clean.empty() || clean == old) return;
    if (model.groupIndex(clean) >= 0) { setStatus("there's already a group called '" + clean + "'"); return; }
    pushUndo();
    model.renameGroup(old, clean);
    changed();
}

bool ModelEditor::save() {
    if (!model.save(modelPath(name))) { setStatus("could not save " + modelPath(name)); return false; }
    dirty_ = false;
    setStatus("saved " + modelPath(name));
    return true;
}

float ModelEditor::grid() const { return GRIDS[gridIdx]; }
void ModelEditor::changed() { dirty_ = true; }
void ModelEditor::setStatus(const std::string& s) { status = s; statusTime = GetTime(); }
Anim* ModelEditor::anim() { return curAnim >= 0 && curAnim < (int)model.anims.size() ? &model.anims[curAnim] : nullptr; }

// ---------- undo ----------
ModelEditor::Snap ModelEditor::snap() const { return {model.parts, model.groups, model.anims, sel, selGroup}; }

void ModelEditor::restore(const Snap& s) {
    model.parts = s.parts;
    model.groups = s.groups;
    model.anims = s.anims;
    sel = s.sel;
    selGroup = s.selGroup;
    if (curAnim >= (int)model.anims.size()) curAnim = 0;
}

void ModelEditor::pushUndo(const void* key) {
    double now = GetTime();
    if (key && key == lastUndoKey && now - lastUndoTime < 0.6) { lastUndoTime = now; return; }
    undoStack.push_back(snap());
    if (undoStack.size() > 200) undoStack.erase(undoStack.begin());
    redoStack.clear();
    lastUndoKey = key;
    lastUndoTime = now;
}

void ModelEditor::undo() {
    if (undoStack.empty()) return;
    redoStack.push_back(snap());
    restore(undoStack.back());
    undoStack.pop_back();
    lastUndoKey = nullptr;
    ui.unfocus();
    changed();
}

void ModelEditor::redo() {
    if (redoStack.empty()) return;
    undoStack.push_back(snap());
    restore(redoStack.back());
    redoStack.pop_back();
    lastUndoKey = nullptr;
    ui.unfocus();
    changed();
}

// ---------- part operations ----------
void ModelEditor::addPart(Shape s) {
    pushUndo();
    Part p = lastPart;
    p.shape = s;
    p.rot = {0, 0, 0};
    if (sel >= 0) {
        const Part& from = model.parts[sel];
        p.pos = {from.pos.x, from.pos.y + (from.size.y + p.size.y) / 2, from.pos.z};  // stack on top
    } else {
        p.pos = {0, p.size.y / 2, 0};
        p.group.clear();
    }
    model.parts.push_back(p);
    sel = (int)model.parts.size() - 1;
    changed();
}

void ModelEditor::deleteSel() {
    if (sel < 0) return;
    pushUndo();
    model.parts.erase(model.parts.begin() + sel);
    sel = -1;
    changed();
}

void ModelEditor::duplicateSel(bool mirror) {
    if (sel < 0) return;
    pushUndo();
    Part p = model.parts[sel];
    if (mirror) {
        p.pos.x = -p.pos.x;
        p.rot.y = -p.rot.y;
        p.rot.z = -p.rot.z;
        if (p.pos.x == model.parts[sel].pos.x) p.pos.x += p.size.x;  // centered part: put the copy beside it
        // mirrored copy of an "_l" group goes into the matching "_r" group (and vice versa) if it exists
        std::string g = p.group;
        if (g.size() > 2 && (g.substr(g.size() - 2) == "_l" || g.substr(g.size() - 2) == "_r")) {
            std::string other = g.substr(0, g.size() - 1) + (g.back() == 'l' ? "r" : "l");
            if (model.groupIndex(other) >= 0) p.group = other;
        }
    } else {
        p.pos.x += grid() * 2;
    }
    model.parts.push_back(p);
    sel = (int)model.parts.size() - 1;
    changed();
}

void ModelEditor::nudge(float dx, float dy, float dz) {
    if (sel < 0) return;
    pushUndo(&sel);
    Vector3& p = model.parts[sel].pos;
    p.x += dx; p.y += dy; p.z += dz;
    changed();
}

void ModelEditor::newGroupFromPart() {
    if (sel < 0) return;
    pushUndo();
    Part& p = model.parts[sel];
    int i = 1;
    while (model.groupIndex("group" + std::to_string(i)) >= 0) i++;
    Group g;
    g.name = "group" + std::to_string(i);
    g.pivot = {p.pos.x, p.pos.y + p.size.y / 2, p.pos.z};  // top of the part: a shoulder / hip
    g.parent = p.group;
    model.groups.push_back(g);
    p.group = g.name;
    selGroup = (int)model.groups.size() - 1;
    changed();
    setStatus("made " + g.name + " - rename it and set its pivot in ANIMATE");
}

// ---------- animation helpers ----------
void ModelEditor::newAnim() {
    pushUndo();
    int i = 1;
    while (model.anim("anim" + std::to_string(i))) i++;
    Anim a;
    a.name = "anim" + std::to_string(i);
    model.anims.push_back(a);
    curAnim = (int)model.anims.size() - 1;
    animTime = 0;
    changed();
}

Key ModelEditor::currentKey() const {
    if (selGroup < 0 || curAnim >= (int)model.anims.size()) return Key{};
    const Anim& a = model.anims[curAnim];
    const Track* tr = a.track(model.groups[selGroup].name);
    Key k = tr ? sampleTrack(*tr, animTime, a.length, a.loop) : Key{};
    k.time = animTime;
    return k;
}

bool ModelEditor::keyAtTime() const {
    if (selGroup < 0 || curAnim >= (int)model.anims.size()) return false;
    const Track* tr = model.anims[curAnim].track(model.groups[selGroup].name);
    if (!tr) return false;
    for (const Key& k : tr->keys)
        if (std::fabs(k.time - animTime) < 0.001f) return true;
    return false;
}

// Auto-key: editing a value creates (or updates) a key at the playhead.
void ModelEditor::setKey(const Key& k) {
    Anim* a = anim();
    if (!a || selGroup < 0) return;
    Track* tr = a->track(model.groups[selGroup].name, true);
    for (Key& e : tr->keys)
        if (std::fabs(e.time - animTime) < 0.001f) {
            e.rot = k.rot;
            e.offset = k.offset;
            changed();
            return;
        }
    Key nk = k;
    nk.time = animTime;
    tr->keys.push_back(nk);
    std::sort(tr->keys.begin(), tr->keys.end(), [](const Key& x, const Key& y) { return x.time < y.time; });
    changed();
}

void ModelEditor::deleteKeyAtTime() {
    Anim* a = anim();
    if (!a || selGroup < 0) return;
    Track* tr = a->track(model.groups[selGroup].name, false);
    if (!tr) return;
    for (size_t i = 0; i < tr->keys.size(); i++)
        if (std::fabs(tr->keys[i].time - animTime) < 0.001f) {
            pushUndo();
            tr->keys.erase(tr->keys.begin() + i);
            changed();
            return;
        }
}

// ---------- camera / picking ----------
void ModelEditor::frameModel() {
    Vector3 lo{1e9f, 1e9f, 1e9f}, hi{-1e9f, -1e9f, -1e9f};
    for (const Part& p : model.parts) {
        Vector3 h = Vector3Scale(p.size, 0.5f);
        lo = Vector3Min(lo, Vector3Subtract(p.pos, h));
        hi = Vector3Max(hi, Vector3Add(p.pos, h));
    }
    if (lo.x > hi.x) { target = {0, 0.5f, 0}; dist = 4; return; }
    target = Vector3Scale(Vector3Add(lo, hi), 0.5f);
    dist = std::clamp(Vector3Distance(lo, hi) * 1.3f + 1.0f, 2.0f, 60.0f);
}

Camera3D ModelEditor::camera() const {
    Camera3D c{};
    c.target = target;
    c.position = Vector3Subtract(target, Vector3Scale(yawPitchDir(yaw, pitch), dist));
    c.up = {0, 1, 0};
    c.fovy = 50;
    c.projection = CAMERA_PERSPECTIVE;
    return c;
}

Ray ModelEditor::mouseRay() const {
    return GetScreenToWorldRayEx({m.x - viewR.x, m.y - viewR.y}, camera(), (int)viewR.width, (int)viewR.height);
}

std::vector<Matrix> ModelEditor::posedParts() const {
    const Anim* a = animMode && curAnim < (int)model.anims.size() ? &model.anims[curAnim] : nullptr;
    return model.partMatrices(a, animTime);
}

int ModelEditor::pickPart(const std::vector<Matrix>& mats) const {
    Ray ray = mouseRay();
    float best = 1e30f;
    int hit = -1;
    for (size_t i = 0; i < mats.size(); i++) {
        Matrix inv = MatrixInvert(mats[i]);
        Vector3 o = Vector3Transform(ray.position, inv);
        Vector3 dir = Vector3Normalize(Vector3Subtract(Vector3Transform(Vector3Add(ray.position, ray.direction), inv), o));
        RayCollision hc = GetRayCollisionBox({o, dir}, {{-0.5f, -0.5f, -0.5f}, {0.5f, 0.5f, 0.5f}});
        if (!hc.hit) continue;
        float d = Vector3Distance(ray.position, Vector3Transform(hc.point, mats[i]));
        if (d < best) { best = d; hit = (int)i; }
    }
    return hit;
}

// ---------- 3D view ----------
void ModelEditor::prerender() {
    if (playing) {
        if (Anim* a = anim()) {
            animTime += GetFrameTime();
            if (animTime > a->length) {
                if (a->loop) animTime = std::fmod(animTime, std::max(a->length, 0.001f));
                else { animTime = a->length; playing = false; }
            }
        } else {
            playing = false;
        }
    }

    Camera3D cam = camera();
    R->clearColor = hex(0x2a2d3a);
    R->fogColor = R->clearColor;
    R->fogNear = 1000;
    R->fogFar = 2000;
    R->ambient = 0.45f;
    R->lightDir = yawPitchDir(yaw + 40, -55);  // light follows the view so the front is lit
    R->camera = cam;
    const Anim* a = animMode ? anim() : nullptr;
    model.draw(*R, MatrixIdentity(), WHITE, a, animTime);
    R->flush();

    std::vector<Matrix> mats = posedParts();
    BeginTextureMode(R->rt());
    BeginMode3D(cam);
    for (int i = -4; i <= 4; i++) {
        if (i == 0) continue;
        DrawLine3D({(float)i, 0, -4}, {(float)i, 0, 4}, hex(0x3a3e50));
        DrawLine3D({-4, 0, (float)i}, {4, 0, (float)i}, hex(0x3a3e50));
    }
    DrawLine3D({-4, 0, 0}, {4, 0, 0}, hex(0x8a3a4a));  // X axis (red)
    DrawLine3D({0, 0, -4}, {0, 0, 4}, hex(0x3a5a8a));  // Z axis (blue)
    DrawLine3D({0, 0, -4}, {-0.3f, 0, -3.6f}, col::green);  // "front" arrow: models face -Z
    DrawLine3D({0, 0, -4}, {0.3f, 0, -3.6f}, col::green);

    int showGroup = animMode ? selGroup : (sel >= 0 ? model.groupIndex(model.parts[sel].group) : -1);
    if (animMode && showGroup >= 0) {
        for (size_t i = 0; i < model.parts.size(); i++)
            if (model.parts[i].group == model.groups[showGroup].name) drawWires(mats[i], col::accent);
    } else if (!animMode && sel >= 0 && sel < (int)mats.size()) {
        drawWires(mats[sel], col::accent);
    }
    if (showGroup >= 0) {
        std::vector<Matrix> gm = model.groupMatrices(a, animTime);
        drawPivot(Vector3Transform(model.groups[showGroup].pivot, gm[showGroup]));
    }
    EndMode3D();
    EndTextureMode();
}

void ModelEditor::frame(Rectangle ar) {
    area = ar;
    lastM = m;
    m = mouse(EDIT_W, EDIT_H);
    const float vw = (float)(VIEW_W * viewScale()), vh = (float)(VIEW_H * viewScale());
    viewR = {ar.x, ar.y + TOOLBAR_H, vw, vh};
    listR = {ar.x + vw, ar.y + TOOLBAR_H, ar.width - vw, ar.height - TOOLBAR_H};
    panelR = {ar.x, viewR.y + vh, vw, ar.height - TOOLBAR_H - vh};
    if (sel >= (int)model.parts.size()) sel = -1;
    if (selGroup >= (int)model.groups.size()) selGroup = -1;
    if (curAnim >= (int)model.anims.size()) curAnim = 0;

    // text boxes show the live names unless you're typing in them
    if (ui.focused() != &nameEdit) nameEdit = name;
    if (ui.focused() != &animNameEdit) animNameEdit = anim() ? anim()->name : "";
    if (ui.focused() != &groupNameEdit) groupNameEdit = selGroup >= 0 ? model.groups[selGroup].name : "";

    ui.begin(m, drag != D_NONE);
    DrawRectangleRec(ar, col::bg);
    handleKeys();
    viewport();
    toolbar();
    sidePanel();
    if (animMode) animProperties();
    else properties();
    ui.end();
}

void ModelEditor::handleKeys() {
    if (ui.typing()) {
        const std::string* f = ui.focused();
        if (ui.textInput()) {
            if (f == &nameEdit) commitRename();
            else if (f == &animNameEdit) commitAnimRename();
            else if (f == &groupNameEdit) commitGroupRename();
        }
        return;
    }
    while (GetCharPressed()) {}
    if (modDown()) {
        if (keyRep(KEY_Z)) shiftDown() ? redo() : undo();
        if (keyRep(KEY_Y)) redo();
        if (IsKeyPressed(KEY_D) && !animMode) duplicateSel(false);
        return;
    }
    if (IsKeyPressed(KEY_F)) frameModel();
    if (animMode) {
        if (IsKeyPressed(KEY_SPACE)) playing = !playing;
        if (IsKeyPressed(KEY_DELETE) || IsKeyPressed(KEY_BACKSPACE)) deleteKeyAtTime();
        if (IsKeyPressed(KEY_ESCAPE)) selGroup = -1;
        if (Anim* a = anim()) {
            if (keyRep(KEY_LEFT)) { playing = false; animTime = std::max(0.0f, snapTo(animTime - TIME_STEP, TIME_STEP)); }
            if (keyRep(KEY_RIGHT)) { playing = false; animTime = std::min(a->length, snapTo(animTime + TIME_STEP, TIME_STEP)); }
        }
        return;
    }
    if (IsKeyPressed(KEY_DELETE) || IsKeyPressed(KEY_BACKSPACE)) deleteSel();
    if (IsKeyPressed(KEY_M)) duplicateSel(true);
    if (IsKeyPressed(KEY_G)) gridIdx = (gridIdx + 1) % 4;
    if (IsKeyPressed(KEY_ESCAPE)) sel = -1;
    float g = grid();
    if (shiftDown()) {
        if (keyRep(KEY_UP)) nudge(0, g, 0);
        if (keyRep(KEY_DOWN)) nudge(0, -g, 0);
    } else {
        if (keyRep(KEY_UP)) nudge(0, 0, -g);
        if (keyRep(KEY_DOWN)) nudge(0, 0, g);
    }
    if (keyRep(KEY_LEFT)) nudge(-g, 0, 0);
    if (keyRep(KEY_RIGHT)) nudge(g, 0, 0);
}

void ModelEditor::viewport() {
    bool inView = CheckCollisionPointRec(m, viewR);
    Vector2 d{m.x - lastM.x, m.y - lastM.y};

    float wheel = GetMouseWheelMove();
    if (inView && wheel != 0 && drag == D_NONE) dist = std::clamp(dist * (wheel > 0 ? 0.85f : 1.18f), 1.0f, 80.0f);

    if (inView && drag == D_NONE && !ui.busy()) {
        if (IsMouseButtonPressed(MOUSE_BUTTON_RIGHT)) drag = shiftDown() ? D_PAN : D_ORBIT;
        if (IsMouseButtonPressed(MOUSE_BUTTON_MIDDLE)) drag = D_PAN;
        if (IsMouseButtonPressed(MOUSE_BUTTON_LEFT)) {
            ui.unfocus();
            int hit = pickPart(posedParts());
            if (animMode) {
                // in ANIMATE, clicking a part selects its group
                if (hit >= 0) {
                    int g = model.groupIndex(model.parts[hit].group);
                    if (g >= 0) selGroup = g;
                    else setStatus("that part isn't in a group (set one in BUILD)");
                }
                if (hit < 0) drag = D_ORBIT;
            } else if (hit >= 0) {
                sel = hit;
                lastPart = model.parts[hit];
                pushUndo();
                drag = D_MOVE;
                startPos = model.parts[hit].pos;
                startM = m;
                Ray ray = mouseRay();
                hasStartHit = std::fabs(ray.direction.y) > 1e-4f;
                if (hasStartHit) {
                    float t = (startPos.y - ray.position.y) / ray.direction.y;
                    startHit = Vector3Add(ray.position, Vector3Scale(ray.direction, t));
                }
            } else {
                sel = -1;
                drag = D_ORBIT;  // drag on empty space orbits
            }
        }
    }

    if (drag == D_ORBIT) {
        yaw += d.x * 0.5f / resScale();
        pitch = std::clamp(pitch - d.y * 0.5f / resScale(), -89.0f, 89.0f);
    } else if (drag == D_PAN) {
        Vector3 fwd = yawPitchDir(yaw, pitch);
        Vector3 right = Vector3Normalize(Vector3CrossProduct(fwd, {0, 1, 0}));
        Vector3 up = Vector3CrossProduct(right, fwd);
        float k = dist * 0.004f / viewScale();
        target = Vector3Add(target, Vector3Add(Vector3Scale(right, -d.x * k), Vector3Scale(up, d.y * k)));
    } else if (drag == D_MOVE && sel >= 0) {
        Part& p = model.parts[sel];
        Vector3 np = p.pos;
        float g = grid();
        if (shiftDown()) {
            np.y = snapTo(startPos.y + (startM.y - m.y) * dist * 0.004f / viewScale(), g);  // shift-drag: up/down
        } else if (hasStartHit) {
            Ray ray = mouseRay();
            if (std::fabs(ray.direction.y) > 1e-4f) {
                float t = (startPos.y - ray.position.y) / ray.direction.y;
                if (t > 0) {
                    Vector3 h = Vector3Add(ray.position, Vector3Scale(ray.direction, t));
                    np.x = snapTo(startPos.x + h.x - startHit.x, g);
                    np.z = snapTo(startPos.z + h.z - startHit.z, g);
                }
            }
        }
        if (np.x != p.pos.x || np.y != p.pos.y || np.z != p.pos.z) { p.pos = np; changed(); }
    } else if (drag == D_SCRUB) {
        if (Anim* a = anim())
            animTime = std::clamp(snapTo((m.x - timelineR.x) / timelineR.width * a->length, TIME_STEP), 0.0f, a->length);
    }
    if (drag != D_NONE && !IsMouseButtonDown(MOUSE_BUTTON_LEFT) && !IsMouseButtonDown(MOUSE_BUTTON_RIGHT) &&
        !IsMouseButtonDown(MOUSE_BUTTON_MIDDLE))
        drag = D_NONE;

    DrawTexturePro(R->output(), {0, 0, (float)VIEW_W, -(float)VIEW_H}, viewR, {0, 0}, 0, WHITE);
    bool showStatus = !status.empty() && GetTime() - statusTime < 3.0;
    const char* hint = animMode   ? "click: pick group  SPACE play  arrows step"
                       : sel >= 0 ? "drag move  shift-drag up/down  M mirror"
                                  : "click part  drag orbit  wheel zoom  F frame";
    DrawRectangle((int)viewR.x, (int)(viewR.y + viewR.height) - 12, (int)viewR.width, 12, Color{0, 0, 0, 150});
    mono(showStatus ? status : hint, (int)viewR.x + 4, (int)(viewR.y + viewR.height) - 10,
         showStatus ? col::green : col::dim);
}

// ---------- toolbar / side panel ----------
void ModelEditor::toolbar() {
    int x = (int)area.x, y = (int)area.y;
    DrawRectangle(x, y, (int)area.width, TOOLBAR_H, col::panel);
    DrawRectangle(x, y + TOOLBAR_H - 1, (int)area.width, 1, col::line);
    int idx = (int)(std::find(names.begin(), names.end(), name) - names.begin());
    int n = (int)names.size();
    if (ui.button("<", x + 3, y + 2, false, 11) && n > 0) switchTo(names[(idx - 1 + n) % n]);
    ui.textField(nameEdit, x + 16, y + 2, 78);
    if (ui.button(">", x + 96, y + 2, false, 11) && n > 0) switchTo(names[(idx + 1) % n]);
    if (dirty_) mono("*", x + 108, y + 3, col::accent);
    if (ui.button("NEW", x + 116, y + 2)) newModel();
    std::string gl = "GRID " + fmtNum(grid());
    if (ui.button(gl, x + 148, y + 2)) gridIdx = (gridIdx + 1) % 4;
    int bx = (int)(area.x + area.width) - 104;
    if (ui.button("BUILD", bx, y + 2, !animMode, 44)) { animMode = false; playing = false; }
    if (ui.button("ANIMATE", bx + 46, y + 2, animMode, 56)) {
        animMode = true;
        if (sel >= 0 && selGroup < 0) selGroup = model.groupIndex(model.parts[sel].group);
    }
}

void ModelEditor::sidePanel() {
    DrawRectangleRec(listR, col::panel);
    DrawRectangle((int)listR.x, (int)listR.y, 1, (int)listR.height, col::line);
    int x = (int)listR.x + 4, y = (int)listR.y + 4;

    int rowsY, total;
    if (animMode) {
        mono("GROUPS " + std::to_string(model.groups.size()), x, y, col::faint);
        rowsY = y + 12;
        total = (int)model.groups.size();
        if (total == 0) {
            mono("none yet:", x, rowsY, col::dim);
            mono("in BUILD,", x, rowsY + 12, col::dim);
            mono("pick a part", x, rowsY + 24, col::dim);
            mono("then GROUP", x, rowsY + 36, col::dim);
            mono("> NEW", x, rowsY + 48, col::dim);
            return;
        }
    } else {
        mono("ADD SHAPE", x, y, col::faint);
        y += 12;
        const char* labels[SH_COUNT] = {"BOX", "WEDGE", "CYL", "CONE", "PYR", "BALL", "TUBE", "ORB"};
        for (int i = 0; i < SH_COUNT; i++) {
            int bx = x + (i % 2) * 44, by = y + (i / 2) * 13;
            if (ui.button(labels[i], bx, by, false, 42)) addPart((Shape)i);
        }
        y += (SH_COUNT + 1) / 2 * 13 + 6;
        mono("PARTS " + std::to_string(model.parts.size()), x, y, col::faint);
        rowsY = y + 12;
        total = (int)model.parts.size();
    }

    int rows = ((int)(listR.y + listR.height) - rowsY - 2) / LH;
    if (CheckCollisionPointRec(m, listR)) {
        float wheel = GetMouseWheelMove();
        if (wheel != 0) listScroll -= (int)wheel * 2;
    }
    listScroll = std::clamp(listScroll, 0, std::max(0, total - rows));
    const size_t maxLabel = (size_t)((listR.width - 14) / CW);
    for (int r = 0; r < rows && listScroll + r < total; r++) {
        int i = listScroll + r;
        int ry = rowsY + r * LH;
        Rectangle rr{listR.x + 1, (float)ry - 1, listR.width - 1, (float)LH};
        bool hov = CheckCollisionPointRec(m, rr) && drag == D_NONE && !ui.busy();
        bool selected = animMode ? i == selGroup : i == sel;
        if (selected) DrawRectangleRec(rr, col::sel);
        else if (hov) DrawRectangleRec(rr, col::panelHi);
        if (animMode) {
            const Group& g = model.groups[i];
            std::string label = (g.parent.empty() ? "" : " ") + g.name;
            if (label.size() > maxLabel + 1) label = label.substr(0, maxLabel) + ".";
            mono(label, x, ry, selected ? col::text : col::dim);
            if (hov && IsMouseButtonPressed(MOUSE_BUTTON_LEFT)) { selGroup = i; ui.unfocus(); }
        } else {
            const Part& p = model.parts[i];
            DrawRectangle(x, ry + 2, 5, 5, hex(p.color));
            std::string label = std::to_string(i + 1) + " " + SHAPE_NAMES[p.shape];
            if (!p.group.empty()) label += " " + p.group;
            if (label.size() > maxLabel) label = label.substr(0, maxLabel - 1) + ".";
            mono(label, x + 8, ry, selected ? col::text : col::dim);
            if (hov && IsMouseButtonPressed(MOUSE_BUTTON_LEFT)) { sel = i; lastPart = p; ui.unfocus(); }
        }
    }
}

// ---------- BUILD properties ----------
void ModelEditor::properties() {
    DrawRectangleRec(panelR, col::panel);
    DrawRectangle((int)panelR.x, (int)panelR.y, (int)panelR.width, 1, col::line);
    int x = (int)panelR.x + 5, y = (int)panelR.y + 5;
    const int RH = 15;
    float g = grid();

    if (sel < 0) {
        mono("MODEL", x, y + 2, col::accent);
        mono(name + "  -  " + std::to_string(model.parts.size()) + " parts", x + 42, y + 2, col::text);
        y += RH + 2;
        mono("add shapes from the panel on the right, then", x, y, col::faint);
        mono("click a part to move / resize / color it.", x, y + 12, col::faint);
        mono("models face -Z (the green arrow).", x, y + 24, col::faint);
        mono("in Python:", x, y + 42, col::faint);
        mono("model(\"" + name + "\", x, y, z, ry=yaw)", x + 76, y + 42, col::api);
        return;
    }

    Part& p = model.parts[sel];
    mono("PART " + std::to_string(sel + 1), x, y + 2, col::accent);
    mono("SHAPE", x + 54, y + 1, col::dim);
    if (ui.button(SHAPE_NAMES[p.shape], x + 92, y, false, 42)) {
        pushUndo();
        p.shape = (Shape)((p.shape + 1) % SH_COUNT);
        changed();
    }
    ui.texPicker(*R, p.tex, x + 142, y);
    y += RH;
    ui.numField("X", p.pos.x, g, x, y);
    ui.numField("Y", p.pos.y, g, x + 64, y);
    ui.numField("Z", p.pos.z, g, x + 128, y);
    y += RH;
    ui.numField("W", p.size.x, g, x, y);
    ui.numField("H", p.size.y, g, x + 64, y);
    ui.numField("D", p.size.z, g, x + 128, y);
    p.size.x = std::max(p.size.x, 0.02f);
    p.size.y = std::max(p.size.y, 0.02f);
    p.size.z = std::max(p.size.z, 0.02f);
    y += RH;
    ui.numField("RX", p.rot.x, 15, x, y);
    ui.numField("RY", p.rot.y, 15, x + 64, y);
    ui.numField("RZ", p.rot.z, 15, x + 128, y);
    y += RH;
    mono("COLOR", x, y + 2, col::dim);
    ui.swatches(p.color, x + 42, y);
    y += RH;
    // group (for animation): cycle through none + every group, or make a new one
    mono("GROUP", x, y + 1, col::dim);
    int gi = model.groupIndex(p.group);
    int count = (int)model.groups.size() + 1;
    int cur = gi + 1, next = cur;
    if (ui.button("<", x + 40, y, false, 11)) next = (cur + count - 1) % count;
    std::string glabel = p.group.empty() ? "none" : p.group;
    if (glabel.size() > 9) glabel = glabel.substr(0, 9);
    mono(glabel, x + 55, y + 1, p.group.empty() ? col::faint : col::text);
    if (ui.button(">", x + 122, y, false, 11)) next = (cur + 1) % count;
    if (next != cur) {
        pushUndo();
        p.group = next == 0 ? "" : model.groups[next - 1].name;
        changed();
    }
    if (ui.button("NEW GROUP", x + 138, y)) newGroupFromPart();
    lastPart = p;
}

// ---------- ANIMATE properties ----------
void ModelEditor::animProperties() {
    DrawRectangleRec(panelR, col::panel);
    DrawRectangle((int)panelR.x, (int)panelR.y, (int)panelR.width, 1, col::line);
    int x = (int)panelR.x + 5, y = (int)panelR.y + 4;
    const int RH = 15;
    Anim* a = anim();

    // row 1: which animation
    mono("ANIM", x, y + 1, col::accent);
    int n = (int)model.anims.size();
    if (a) {
        if (ui.button("<", x + 32, y, false, 11)) { curAnim = (curAnim - 1 + n) % n; animTime = 0; }
        ui.textField(animNameEdit, x + 45, y, 64);
        if (ui.button(">", x + 111, y, false, 11)) { curAnim = (curAnim + 1) % n; animTime = 0; }
    } else {
        mono("no animations yet", x + 32, y + 1, col::faint);
    }
    if (ui.button("NEW", x + 126, y)) newAnim();
    a = anim();
    if (a) {
        if (ui.numField("LEN", a->length, 0.05f, x + 160, y, 34)) a->length = std::max(a->length, 0.1f);
        if (ui.button("LOOP", x + 222, y, a->loop)) { pushUndo(); a->loop = !a->loop; changed(); }
        if (ui.button(playing ? "STOP" : "PLAY", x + 262, y, playing, 40)) playing = !playing;
        animTime = std::min(animTime, a->length);
    }
    y += RH;

    // row 2: timeline
    timelineR = {(float)x, (float)y, panelR.width - 58, 11};
    DrawRectangleRec(timelineR, hex(0x111218));
    if (a) {
        float len = std::max(a->length, 0.001f);
        auto tx = [&](float t) { return (int)(timelineR.x + t / len * timelineR.width); };
        for (float t = 0; t <= len + 0.0001f; t += 0.1f) {
            bool major = std::fabs(std::fmod(t + 0.0001f, 0.5f)) < 0.002f;
            DrawRectangle(tx(t), y + (major ? 0 : 7), 1, major ? 11 : 4, major ? col::faint : hex(0x2a2d3a));
        }
        for (const Track& tr : a->tracks) {
            bool mine = selGroup >= 0 && tr.group == model.groups[selGroup].name;
            for (const Key& k : tr.keys) {
                if (mine) DrawRectangle(tx(k.time) - 2, y + 3, 5, 5, col::accent);
                else DrawRectangle(tx(k.time), y + 4, 1, 3, col::dim);
            }
        }
        DrawRectangle(tx(animTime), y - 1, 1, 13, col::red);
        if (CheckCollisionPointRec(m, timelineR) && IsMouseButtonPressed(MOUSE_BUTTON_LEFT) && drag == D_NONE && !ui.busy()) {
            drag = D_SCRUB;
            playing = false;
        }
        char tbuf[32];
        std::snprintf(tbuf, sizeof tbuf, "%.2fs", animTime);
        mono(tbuf, (int)(timelineR.x + timelineR.width) + 6, y + 1, col::text);
    }
    y += RH;

    if (model.groups.empty()) {
        mono("no groups yet - in BUILD, select a part and", x, y + 2, col::faint);
        mono("press NEW GROUP (e.g. an arm or a leg).", x, y + 14, col::faint);
        return;
    }
    if (selGroup < 0) {
        mono("pick a group: click a part, or use the list", x, y + 2, col::faint);
        mono("in Python: model(\"" + name + "\", x, y, z,", x, y + 22, col::faint);
        mono("anim=\"" + (a ? a->name : std::string("walk")) + "\", t=t())", x + 21, y + 35, col::api);
        return;
    }

    // row 3: group name + pivot
    Group& g = model.groups[selGroup];
    mono("GROUP", x, y + 1, col::dim);
    ui.textField(groupNameEdit, x + 40, y, 64);
    mono("PIVOT", x + 110, y + 1, col::dim);
    ui.numField("", g.pivot.x, grid(), x + 148, y, 36);
    ui.numField("", g.pivot.y, grid(), x + 190, y, 36);
    ui.numField("", g.pivot.z, grid(), x + 232, y, 36);
    y += RH;

    // row 4: parent + key status
    mono("PARENT", x, y + 1, col::dim);
    std::vector<int> options{-1};
    for (int i = 0; i < (int)model.groups.size(); i++)
        if (i != selGroup) options.push_back(i);
    int pi = model.groupIndex(g.parent);
    int cur = (int)(std::find(options.begin(), options.end(), pi) - options.begin());
    if (cur >= (int)options.size()) cur = 0;
    std::string plabel = g.parent.empty() ? "none" : g.parent;
    if (plabel.size() > 9) plabel = plabel.substr(0, 9);
    if (ui.button(plabel, x + 46, y, false, 62)) {
        pushUndo();
        int nx = options[(cur + 1) % options.size()];
        model.groups[selGroup].parent = nx < 0 ? "" : model.groups[nx].name;
        changed();
    }
    if (a) {
        bool hasKey = keyAtTime();
        mono(hasKey ? "KEY HERE" : "no key here", x + 114, y + 1, hasKey ? col::accent : col::faint);
        if (hasKey && ui.button("DEL KEY", x + 196, y)) deleteKeyAtTime();
    }
    y += RH;

    // rows 5-6: the pose at the playhead (editing makes a key)
    if (!a) {
        mono("make an animation (NEW) to start posing", x, y + 2, col::faint);
        return;
    }
    editKey = currentKey();
    bool edit = false;
    mono("TURN", x, y + 1, col::dim);
    edit |= ui.numField("X", editKey.rot.x, 5, x + 34, y, 36);
    edit |= ui.numField("Y", editKey.rot.y, 5, x + 84, y, 36);
    edit |= ui.numField("Z", editKey.rot.z, 5, x + 134, y, 36);
    mono("drag = set key", x + 188, y + 1, col::faint);
    y += RH;
    mono("MOVE", x, y + 1, col::dim);
    edit |= ui.numField("X", editKey.offset.x, grid(), x + 34, y, 36);
    edit |= ui.numField("Y", editKey.offset.y, grid(), x + 84, y, 36);
    edit |= ui.numField("Z", editKey.offset.z, grid(), x + 134, y, 36);
    if (edit) setKey(editKey);
}
