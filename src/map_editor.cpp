#include "map_editor.h"
#include "raymath.h"
#include "renderer.h"
#include "ui.h"
#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdio>
#include <cstring>

using namespace ui;

namespace {
constexpr int TOOLBAR_H = 16;
constexpr int VIEW_W = SCREEN_W, VIEW_H = SCREEN_H;  // 3D view = exact game resolution
const float GRIDS[] = {0.25f, 0.5f, 1, 2};
const unsigned PALETTE[16] = {0x1c2238, 0x3a4466, 0x5a6988, 0x8b9bb4, 0xc0cbdc, 0xffffff, 0x7a9a6a, 0x3e7a4a,
                              0xb0a090, 0x8a6a4a, 0x5a3a2a, 0xc84a3a, 0xe8a040, 0xffd040, 0x40a0ff, 0x9a5ac8};
const char* THING_PRESETS[] = {"player_start", "camera", "coin", "light"};

std::string fmtNum(float v) {
    char b[32];
    std::snprintf(b, sizeof b, "%.2f", v);
    std::string s = b;
    while (s.back() == '0') s.pop_back();
    if (s.back() == '.') s.pop_back();
    if (s == "-0") s = "0";
    return s;
}

float snapTo(float v, float g) { return std::round(v / g) * g; }

Color thingColor(const std::string& type) {
    if (type == "player_start") return col::green;
    if (type == "camera") return col::api;
    if (type == "light") return col::accent;
    return col::kw;
}
}  // namespace

// ---------- setup / state ----------
void MapEditor::init(Renderer* r, const std::string& p) {
    R = r;
    path = p;
    if (!map.load(path)) {
        // New cart: start with a floor so there's something to stand on.
        Brush floor;
        floor.min = {-8, -1, -8};
        floor.size = {16, 1, 16};
        floor.color = 0x7a9a6a;
        map.brushes.push_back(floor);
    }
    brushTemplate.min = {0, 0, 0};
    brushTemplate.size = {1, 2, 1};

    // Frame the whole map in both views.
    Vector3 lo{1e9f, 1e9f, 1e9f}, hi{-1e9f, -1e9f, -1e9f};
    for (const Brush& b : map.brushes) { lo = Vector3Min(lo, b.min); hi = Vector3Max(hi, b.max()); }
    for (const Thing& t : map.things) { lo = Vector3Min(lo, t.pos); hi = Vector3Max(hi, t.pos); }
    if (lo.x <= hi.x) {
        panX = (lo.x + hi.x) / 2;
        panZ = (lo.z + hi.z) / 2;
        zoom = std::clamp(std::min(VIEW_W * viewScale() / (hi.x - lo.x + 4), (VIEW_H * viewScale() - 16) / (hi.z - lo.z + 4)), 3.0f, 32.0f);
        float span = std::max(hi.x - lo.x, hi.z - lo.z);
        camYaw = 0;  // looking forward (-Z), from the +Z side of the map
        camPitch = -35;
        camPos = Vector3Subtract({panX, (lo.y + hi.y) / 2, panZ}, Vector3Scale(yawPitchDir(camYaw, camPitch), span * 0.6f + 3));
    }
}

bool MapEditor::save() {
    if (!map.save(path)) { setStatus("could not save " + path); return false; }
    dirty_ = false;
    setStatus("saved " + path);
    return true;
}

float MapEditor::grid() const { return GRIDS[gridIdx]; }
Brush* MapEditor::selBrush() { return sel.kind == S_BRUSH ? &map.brushes[sel.idx] : nullptr; }
Thing* MapEditor::selThing() { return sel.kind == S_THING ? &map.things[sel.idx] : nullptr; }

void MapEditor::select(SelKind k, int idx) {
    sel = {k, idx};
    if (k == S_NONE) sel.idx = -1;
    textFocus = nullptr;
    lookThrough = false;
    if (k == S_BRUSH) {
        const Brush& b = map.brushes[idx];
        brushTemplate.min.y = b.min.y;
        brushTemplate.size.y = b.size.y;
        brushTemplate.color = b.color;
        brushTemplate.tex = b.tex;
        brushTemplate.solid = b.solid;
    }
}

void MapEditor::changed() {
    dirty_ = true;
    map.markDirty();
}

void MapEditor::setStatus(const std::string& s) {
    status = s;
    statusTime = GetTime();
}

void MapEditor::pushUndo(const void* key) {
    double now = GetTime();
    if (key && key == lastUndoKey && now - lastUndoTime < 0.6) { lastUndoTime = now; return; }
    undoStack.push_back({map.world, map.brushes, map.things, sel});
    if (undoStack.size() > 200) undoStack.erase(undoStack.begin());
    redoStack.clear();
    lastUndoKey = key;
    lastUndoTime = now;
}

void MapEditor::undo() {
    if (undoStack.empty()) return;
    redoStack.push_back({map.world, map.brushes, map.things, sel});
    Snap s = undoStack.back();
    undoStack.pop_back();
    map.world = s.w; map.brushes = s.b; map.things = s.t; sel = s.s;
    textFocus = nullptr;
    lastUndoKey = nullptr;
    changed();
}

void MapEditor::redo() {
    if (redoStack.empty()) return;
    undoStack.push_back({map.world, map.brushes, map.things, sel});
    Snap s = redoStack.back();
    redoStack.pop_back();
    map.world = s.w; map.brushes = s.b; map.things = s.t; sel = s.s;
    textFocus = nullptr;
    lastUndoKey = nullptr;
    changed();
}

void MapEditor::deleteSelection() {
    if (sel.kind == S_NONE) return;
    pushUndo();
    if (sel.kind == S_BRUSH) map.brushes.erase(map.brushes.begin() + sel.idx);
    else map.things.erase(map.things.begin() + sel.idx);
    select(S_NONE, -1);
    changed();
}

void MapEditor::duplicateSelection() {
    float g = grid();
    if (Brush* b = selBrush()) {
        pushUndo();
        Brush copy = *b;
        copy.min.x += g;
        copy.min.z += g;
        map.brushes.push_back(copy);
        select(S_BRUSH, (int)map.brushes.size() - 1);
    } else if (Thing* t = selThing()) {
        pushUndo();
        Thing copy = *t;
        copy.pos.x += g;
        copy.pos.z += g;
        map.things.push_back(copy);
        select(S_THING, (int)map.things.size() - 1);
    } else {
        return;
    }
    changed();
}

void MapEditor::nudge(float dx, float dy, float dz) {
    if (sel.kind == S_NONE) return;
    pushUndo(&sel);  // consecutive nudges merge into one undo step
    Vector3& p = sel.kind == S_BRUSH ? map.brushes[sel.idx].min : map.things[sel.idx].pos;
    p.x += dx; p.y += dy; p.z += dz;
    changed();
}

void MapEditor::focusSelection() {
    Vector3 c{0, 0, 0};
    if (Brush* b = selBrush()) c = Vector3Add(b->min, Vector3Scale(b->size, 0.5f));
    else if (Thing* t = selThing()) c = t->pos;
    panX = c.x;
    panZ = c.z;
    camPos = Vector3Subtract(c, Vector3Scale(yawPitchDir(camYaw, camPitch), 10));
}

Camera3D MapEditor::viewCamera() const {
    Camera3D cam{};
    cam.up = {0, 1, 0};
    cam.projection = CAMERA_PERSPECTIVE;
    cam.fovy = 60;
    Vector3 pos = camPos;
    float yaw = camYaw, pitch = camPitch;
    if (lookThrough && sel.kind == S_THING) {
        const Thing& t = map.things[sel.idx];
        pos = t.pos; yaw = t.yaw; pitch = t.pitch;
    }
    cam.position = pos;
    cam.target = Vector3Add(pos, yawPitchDir(yaw, pitch));
    return cam;
}

// ---------- coordinate helpers (top view: x right, z down) ----------
Vector2 MapEditor::toScreen(float x, float z) const {
    return {viewR.x + viewR.width / 2 + (x - panX) * zoom, viewR.y + viewR.height / 2 + (z - panZ) * zoom};
}
Vector2 MapEditor::toWorld(Vector2 s) const {
    return {panX + (s.x - viewR.x - viewR.width / 2) / zoom, panZ + (s.y - viewR.y - viewR.height / 2) / zoom};
}
// Screen rectangle for a world-space x/z box (x right, -Z/forward up).
Rectangle MapEditor::screenRect(float x0, float z0, float x1, float z1) const {
    Vector2 a = toScreen(x0, z0), b = toScreen(x1, z1);  // a = top-left, b = bottom-right
    return {a.x, a.y, b.x - a.x, b.y - a.y};
}

// ---------- 3D preview (rendered with the real game renderer) ----------
void MapEditor::prerender() {
    if (!view3D) return;
    Camera3D cam = viewCamera();
    map.draw(*R);
    for (size_t i = 0; i < map.things.size(); i++) {
        const Thing& t = map.things[i];
        if (lookThrough && sel.kind == S_THING && sel.idx == (int)i) continue;
        Color c = thingColor(t.type);
        if (t.type == "player_start") R->prim(Prim::Cylinder, t.pos, {0.6f, 1.6f, 0.6f}, {0, 0, 0}, c, 0);
        else if (t.type == "light") R->prim(Prim::Sphere, Vector3Add(t.pos, {0, 0.3f, 0}), {0.4f, 0.4f, 0.4f}, {0, 0, 0}, c, 0);
        else R->prim(Prim::Cube, Vector3Add(t.pos, {0, 0.25f, 0}), {0.5f, 0.5f, 0.5f}, {0, -t.yaw, 0}, c, 0);
    }
    R->camera = cam;
    R->flush();

    // Overlays: facing arrows, camera frustums, selection box.
    BeginTextureMode(R->rt());
    BeginMode3D(cam);
    for (size_t i = 0; i < map.things.size(); i++) {
        const Thing& t = map.things[i];
        if (lookThrough && sel.kind == S_THING && sel.idx == (int)i) continue;
        Color c = thingColor(t.type);
        Vector3 base = Vector3Add(t.pos, {0, 0.25f, 0});
        if (t.type == "camera") {
            for (int k = 0; k < 4; k++) {
                float dy = (k & 1) ? 18.0f : -18.0f, dp = (k & 2) ? 14.0f : -14.0f;
                DrawLine3D(base, Vector3Add(base, Vector3Scale(yawPitchDir(t.yaw + dy, t.pitch + dp), 1.5f)), c);
            }
        } else {
            DrawLine3D(base, Vector3Add(base, Vector3Scale(yawPitchDir(t.yaw, 0), 1.0f)), c);
        }
    }
    if (Brush* b = selBrush()) {
        Vector3 c = Vector3Add(b->min, Vector3Scale(b->size, 0.5f));
        DrawCubeWires(c, b->size.x + 0.04f, b->size.y + 0.04f, b->size.z + 0.04f, col::accent);
    } else if (Thing* t = selThing()) {
        if (!lookThrough) DrawCubeWires(Vector3Add(t->pos, {0, 0.4f, 0}), 0.8f, 0.8f, 0.8f, col::accent);
    }
    EndMode3D();
    EndTextureMode();
}

// ---------- frame ----------
void MapEditor::frame(Rectangle a) {
    area = a;
    lastM = m;
    m = mouse(EDIT_W, EDIT_H);
    const float vw = (float)(VIEW_W * viewScale()), vh = (float)(VIEW_H * viewScale());
    viewR = {a.x, a.y + TOOLBAR_H, vw, vh};
    listR = {a.x + vw, a.y + TOOLBAR_H, a.width - vw, a.height - TOOLBAR_H};
    panelR = {a.x, viewR.y + vh, vw, a.height - TOOLBAR_H - vh};

    DrawRectangleRec(a, col::bg);
    handleKeys();
    if (view3D) view3DFrame();
    else topView();
    toolbar();
    objectList();
    properties();

    if (drag == D_FIELD && !IsMouseButtonDown(MOUSE_BUTTON_LEFT)) { drag = D_NONE; fieldId = nullptr; }
}

void MapEditor::handleKeys() {
    if (textFocus) {
        for (int c = GetCharPressed(); c; c = GetCharPressed())
            if ((std::isalnum(c) || c == '_') && textFocus->size() < 24) { *textFocus += (char)c; changed(); }
        if (keyRep(KEY_BACKSPACE) && !textFocus->empty()) { textFocus->pop_back(); changed(); }
        if (IsKeyPressed(KEY_ENTER) || IsKeyPressed(KEY_ESCAPE) || IsKeyPressed(KEY_TAB)) textFocus = nullptr;
        return;
    }
    while (GetCharPressed()) {}

    if (modDown()) {
        if (keyRep(KEY_Z)) shiftDown() ? redo() : undo();
        if (keyRep(KEY_Y)) redo();
        if (IsKeyPressed(KEY_D)) duplicateSelection();
        return;
    }
    if (drag == D_FLY) return;  // WASD is flying

    if (IsKeyPressed(KEY_V)) tool = SELECT;
    if (IsKeyPressed(KEY_B)) tool = BRUSH;
    if (IsKeyPressed(KEY_T)) tool = THING;
    if (IsKeyPressed(KEY_TAB)) view3D = !view3D;
    if (IsKeyPressed(KEY_G)) gridIdx = (gridIdx + 1) % 4;
    if (IsKeyPressed(KEY_F)) focusSelection();
    if (IsKeyPressed(KEY_ESCAPE)) { select(S_NONE, -1); tool = SELECT; }
    if (IsKeyPressed(KEY_DELETE) || IsKeyPressed(KEY_BACKSPACE)) deleteSelection();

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
    if (keyRep(KEY_PAGE_UP)) nudge(0, g, 0);
    if (keyRep(KEY_PAGE_DOWN)) nudge(0, -g, 0);
}

// ---------- top view ----------
void MapEditor::topView() {
    bool inView = CheckCollisionPointRec(m, viewR);
    float g = grid();
    Vector2 w = toWorld(m);
    Vector2 ws{snapTo(w.x, g), snapTo(w.y, g)};

    // zoom around the mouse, pan with right/middle drag
    float wheel = GetMouseWheelMove();
    if (inView && wheel != 0 && drag == D_NONE) {
        zoom = std::clamp(zoom * (wheel > 0 ? 1.25f : 0.8f), 3.0f, 96.0f);
        Vector2 w2 = toWorld(m);
        panX += w.x - w2.x;
        panZ += w.y - w2.y;
    }
    if (inView && drag == D_NONE &&
        (IsMouseButtonPressed(MOUSE_BUTTON_RIGHT) || IsMouseButtonPressed(MOUSE_BUTTON_MIDDLE)))
        drag = D_PAN;
    if (drag == D_PAN) {
        panX -= (m.x - lastM.x) / zoom;
        panZ -= (m.y - lastM.y) / zoom;
        if (!IsMouseButtonDown(MOUSE_BUTTON_RIGHT) && !IsMouseButtonDown(MOUSE_BUTTON_MIDDLE)) drag = D_NONE;
    }

    // left click
    if (inView && drag == D_NONE && IsMouseButtonPressed(MOUSE_BUTTON_LEFT)) {
        textFocus = nullptr;
        if (tool == BRUSH) {
            drag = D_CREATE;
            dragStart = ws;
        } else if (tool == THING) {
            pushUndo();
            Thing t;
            t.type = thingType;
            float fy = 0;
            t.pos = {ws.x, map.floorAt(ws.x, ws.y, 1000, &fy) ? fy : 0.0f, ws.y};
            if (t.type == "camera") { t.pos.y += 3; t.pitch = -20; }
            map.things.push_back(t);
            select(S_THING, (int)map.things.size() - 1);
            changed();
        } else {
            resizeEdges = 0;
            if (Brush* b = selBrush()) {
                Rectangle r = screenRect(b->min.x, b->min.z, b->max().x, b->max().z);
                float left = r.x, right = r.x + r.width, top = r.y, bottom = r.y + r.height;
                const float tol = 3.0f * resScale();  // same grab distance on screen at either resolution
                bool inY = m.y > top - tol && m.y < bottom + tol, inX = m.x > left - tol && m.x < right + tol;
                if (inY && std::fabs(m.x - left) <= tol) resizeEdges |= 1;    // min x
                if (inY && std::fabs(m.x - right) <= tol) resizeEdges |= 2;   // max x
                if (inX && std::fabs(m.y - top) <= tol) resizeEdges |= 4;     // min z
                if (inX && std::fabs(m.y - bottom) <= tol) resizeEdges |= 8;  // max z
            }
            if (resizeEdges) {
                pushUndo();
                drag = D_RESIZE;
                origMin = map.brushes[sel.idx].min;
                origSize = map.brushes[sel.idx].size;
            } else {
                // things first (they're small), then the highest brush under the mouse
                int hitThing = -1, hitBrush = -1;
                float bestTop = -1e30f;
                for (int i = (int)map.things.size() - 1; i >= 0 && hitThing < 0; i--)
                    if (Vector2Distance(toScreen(map.things[i].pos.x, map.things[i].pos.z), m) <= 6 * resScale()) hitThing = i;
                if (hitThing < 0)
                    for (int i = 0; i < (int)map.brushes.size(); i++) {
                        const Brush& b = map.brushes[i];
                        if (w.x >= b.min.x && w.x <= b.max().x && w.y >= b.min.z && w.y <= b.max().z &&
                            b.max().y >= bestTop) { bestTop = b.max().y; hitBrush = i; }
                    }
                if (hitThing >= 0) select(S_THING, hitThing);
                else if (hitBrush >= 0) select(S_BRUSH, hitBrush);
                else select(S_NONE, -1);
                if (sel.kind != S_NONE) {
                    pushUndo();
                    drag = D_MOVE;
                    dragStart = w;
                    origMin = sel.kind == S_BRUSH ? map.brushes[sel.idx].min : map.things[sel.idx].pos;
                }
            }
        }
    }

    // dragging
    if (drag == D_MOVE || drag == D_RESIZE || drag == D_CREATE) {
        if (drag == D_MOVE) {
            Vector3& p = sel.kind == S_BRUSH ? map.brushes[sel.idx].min : map.things[sel.idx].pos;
            Vector3 np{snapTo(origMin.x + w.x - dragStart.x, g), p.y, snapTo(origMin.z + w.y - dragStart.y, g)};
            if (np.x != p.x || np.z != p.z) { p = np; changed(); }
        } else if (drag == D_RESIZE) {
            Brush& b = map.brushes[sel.idx];
            float x0 = origMin.x, x1 = origMin.x + origSize.x, z0 = origMin.z, z1 = origMin.z + origSize.z;
            if (resizeEdges & 1) x0 = std::min(ws.x, x1 - g);
            if (resizeEdges & 2) x1 = std::max(ws.x, x0 + g);
            if (resizeEdges & 4) z0 = std::min(ws.y, z1 - g);
            if (resizeEdges & 8) z1 = std::max(ws.y, z0 + g);
            if (x0 != b.min.x || z0 != b.min.z || x1 - x0 != b.size.x || z1 - z0 != b.size.z) {
                b.min.x = x0; b.min.z = z0; b.size.x = x1 - x0; b.size.z = z1 - z0;
                changed();
            }
        }
        if (!IsMouseButtonDown(MOUSE_BUTTON_LEFT)) {
            if (drag == D_CREATE) {
                float x0 = std::min(dragStart.x, ws.x), x1 = std::max(dragStart.x, ws.x);
                float z0 = std::min(dragStart.y, ws.y), z1 = std::max(dragStart.y, ws.y);
                if (x1 > x0 && z1 > z0) {
                    pushUndo();
                    Brush b = brushTemplate;
                    b.min = {x0, brushTemplate.min.y, z0};
                    b.size = {x1 - x0, brushTemplate.size.y, z1 - z0};
                    map.brushes.push_back(b);
                    select(S_BRUSH, (int)map.brushes.size() - 1);
                    changed();
                }
            }
            drag = D_NONE;
        }
    }

    // ----- draw -----
    BeginScissorMode((int)viewR.x, (int)viewR.y, (int)viewR.width, (int)viewR.height);
    DrawRectangleRec(viewR, hex(0x121319));

    // grid
    float step = g;
    while (step * zoom < 5) step *= 2;
    Vector2 c0 = toWorld({viewR.x, viewR.y}), c1 = toWorld({viewR.x + viewR.width, viewR.y + viewR.height});
    Vector2 tl{std::min(c0.x, c1.x), std::min(c0.y, c1.y)}, br{std::max(c0.x, c1.x), std::max(c0.y, c1.y)};
    for (float x = std::floor(tl.x / step) * step; x <= br.x; x += step) {
        int sx = (int)toScreen(x, 0).x;
        bool major = std::fmod(std::fabs(x), 4.0f) < 0.001f;
        DrawRectangle(sx, (int)viewR.y, 1, (int)viewR.height, x == 0 ? hex(0x3a3050) : major ? hex(0x262836) : hex(0x1a1c24));
    }
    for (float z = std::floor(tl.y / step) * step; z <= br.y; z += step) {
        int sy = (int)toScreen(0, z).y;
        bool major = std::fmod(std::fabs(z), 4.0f) < 0.001f;
        DrawRectangle((int)viewR.x, sy, (int)viewR.width, 1, z == 0 ? hex(0x30503a) : major ? hex(0x262836) : hex(0x1a1c24));
    }

    // brushes, lowest first so higher ones draw on top
    std::vector<int> order(map.brushes.size());
    for (size_t i = 0; i < order.size(); i++) order[i] = (int)i;
    std::stable_sort(order.begin(), order.end(),
                     [&](int a, int b) { return map.brushes[a].max().y < map.brushes[b].max().y; });
    for (int i : order) {
        const Brush& b = map.brushes[i];
        Rectangle r = screenRect(b.min.x, b.min.z, b.max().x, b.max().z);
        Color c = hex(b.color);
        // shade by height so stacked boxes read clearly
        float shade = std::clamp(0.55f + b.max().y * 0.06f, 0.35f, 1.0f);
        DrawRectangleRec(r, Color{(unsigned char)(c.r * shade), (unsigned char)(c.g * shade), (unsigned char)(c.b * shade), 255});
        if (b.mass > 0) {  // physics objects get a cross
            DrawLineV({r.x, r.y}, {r.x + r.width, r.y + r.height}, Color{0, 0, 0, 120});
            DrawLineV({r.x + r.width, r.y}, {r.x, r.y + r.height}, Color{0, 0, 0, 120});
        }
        DrawRectangleLinesEx(r, 1, b.solid ? Color{0, 0, 0, 140} : Color{255, 255, 255, 90});
    }
    if (Brush* b = selBrush()) {
        Rectangle r = screenRect(b->min.x, b->min.z, b->max().x, b->max().z);
        DrawRectangleLinesEx({r.x - 1, r.y - 1, r.width + 2, r.height + 2}, 1, col::accent);
        float mx = r.x + r.width / 2, mz = r.y + r.height / 2;
        for (Vector2 h : {Vector2{r.x, mz}, Vector2{r.x + r.width, mz}, Vector2{mx, r.y}, Vector2{mx, r.y + r.height}})
            DrawRectangle((int)h.x - 2, (int)h.y - 2, 4, 4, col::accent);
    }

    // things
    for (size_t i = 0; i < map.things.size(); i++) {
        const Thing& t = map.things[i];
        Vector2 p = toScreen(t.pos.x, t.pos.z);
        Color c = thingColor(t.type);
        bool s = sel.kind == S_THING && sel.idx == (int)i;
        float yr = t.yaw * DEG2RAD;
        if (t.type == "camera") {
            float a0 = yr - 0.45f, a1 = yr + 0.45f;
            Vector2 e0{p.x + std::sin(a0) * 14, p.y - std::cos(a0) * 14}, e1{p.x + std::sin(a1) * 14, p.y - std::cos(a1) * 14};
            DrawLineV(p, e0, c);
            DrawLineV(p, e1, c);
            DrawLineV(e0, e1, c);
        } else {
            DrawLineV(p, {p.x + std::sin(yr) * 8, p.y - std::cos(yr) * 8}, c);
        }
        DrawCircleV(p, 3.5f, s ? col::accent : c);
        DrawCircleLinesV(p, 3.5f, BLACK);
        if (zoom >= 10) mono(t.name.empty() ? t.type : t.name, (int)p.x + 6, (int)p.y - 4, s ? col::accent : col::dim);
    }

    // brush being drawn
    if (drag == D_CREATE) {
        Rectangle r = screenRect(std::min(dragStart.x, ws.x), std::min(dragStart.y, ws.y),
                                 std::max(dragStart.x, ws.x), std::max(dragStart.y, ws.y));
        DrawRectangleRec(r, Color{255, 208, 64, 60});
        DrawRectangleLinesEx(r, 1, col::accent);
        std::string dim = fmtNum(std::fabs(ws.x - dragStart.x)) + " x " + fmtNum(std::fabs(ws.y - dragStart.y));
        mono(dim, (int)(r.x + r.width) + 4, (int)(r.y + r.height) + 2, col::accent);
    } else if (inView && tool != SELECT) {
        Vector2 p = toScreen(ws.x, ws.y);
        DrawRectangle((int)p.x - 1, (int)p.y - 1, 3, 3, col::accent);  // snap cursor
    }

    // hint strip
    const char* hint = tool == BRUSH   ? "drag to draw a box (height/color below)"
                       : tool == THING ? "click to place (pick the type below)"
                                       : "click select  drag move/resize  RMB pan";
    bool showStatus = !status.empty() && GetTime() - statusTime < 2.5;
    DrawRectangle((int)viewR.x, (int)(viewR.y + viewR.height) - 12, (int)viewR.width, 12, Color{0, 0, 0, 150});
    mono(showStatus ? status : hint, (int)viewR.x + 4, (int)(viewR.y + viewR.height) - 10,
         showStatus ? col::green : col::dim);
    if (inView) {
        std::string coords = fmtNum(ws.x) + "," + fmtNum(ws.y);
        mono(coords, (int)(viewR.x + viewR.width) - monoWidth(coords) - 4, (int)viewR.y + 3, col::dim);
    }
    EndScissorMode();
}

// ---------- 3D view ----------
void MapEditor::view3DFrame() {
    bool inView = CheckCollisionPointRec(m, viewR);

    if (inView && drag == D_NONE && IsMouseButtonPressed(MOUSE_BUTTON_RIGHT)) {
        drag = D_FLY;
        if (lookThrough) {  // take over from the camera thing's view
            Camera3D c = viewCamera();
            camPos = c.position;
            const Thing& t = map.things[sel.idx];
            camYaw = t.yaw;
            camPitch = t.pitch;
            lookThrough = false;
        }
    }
    if (drag == D_FLY) {
        Vector2 d = GetMouseDelta();
        camYaw += d.x * 0.25f;
        camPitch = std::clamp(camPitch - d.y * 0.25f, -89.0f, 89.0f);
        Vector3 fwd = yawPitchDir(camYaw, camPitch);
        Vector3 right = Vector3Normalize(Vector3CrossProduct(fwd, {0, 1, 0}));
        float spd = (shiftDown() ? 20.0f : 8.0f) * GetFrameTime();
        if (IsKeyDown(KEY_W)) camPos = Vector3Add(camPos, Vector3Scale(fwd, spd));
        if (IsKeyDown(KEY_S)) camPos = Vector3Subtract(camPos, Vector3Scale(fwd, spd));
        if (IsKeyDown(KEY_D)) camPos = Vector3Add(camPos, Vector3Scale(right, spd));
        if (IsKeyDown(KEY_A)) camPos = Vector3Subtract(camPos, Vector3Scale(right, spd));
        if (IsKeyDown(KEY_E)) camPos.y += spd;
        if (IsKeyDown(KEY_Q)) camPos.y -= spd;
        if (!IsMouseButtonDown(MOUSE_BUTTON_RIGHT)) drag = D_NONE;
    }
    float wheel = GetMouseWheelMove();
    if (inView && wheel != 0 && !lookThrough)
        camPos = Vector3Add(camPos, Vector3Scale(yawPitchDir(camYaw, camPitch), wheel * 1.5f));

    // click to pick
    if (inView && drag == D_NONE && IsMouseButtonPressed(MOUSE_BUTTON_LEFT)) {
        textFocus = nullptr;
        Ray ray = GetScreenToWorldRayEx({m.x - viewR.x, m.y - viewR.y}, viewCamera(), (int)viewR.width, (int)viewR.height);
        float best = 1e30f;
        SelKind kind = S_NONE;
        int idx = -1;
        for (size_t i = 0; i < map.things.size(); i++) {
            RayCollision hc = GetRayCollisionSphere(ray, Vector3Add(map.things[i].pos, {0, 0.4f, 0}), 0.5f);
            if (hc.hit && hc.distance < best) { best = hc.distance; kind = S_THING; idx = (int)i; }
        }
        for (size_t i = 0; i < map.brushes.size(); i++) {
            RayCollision hc = GetRayCollisionBox(ray, {map.brushes[i].min, map.brushes[i].max()});
            if (hc.hit && hc.distance < best) { best = hc.distance; kind = S_BRUSH; idx = (int)i; }
        }
        select(kind, idx);
    }

    DrawTexturePro(R->output(), {0, 0, (float)VIEW_W, -(float)VIEW_H}, viewR, {0, 0}, 0, WHITE);

    bool showStatus = !status.empty() && GetTime() - statusTime < 2.5;
    const char* hint = lookThrough ? "viewing through camera - RMB flies away"
                                   : "RMB+WASD fly  wheel move  click select";
    DrawRectangle((int)viewR.x, (int)(viewR.y + viewR.height) - 12, (int)viewR.width, 12, Color{0, 0, 0, 150});
    mono(showStatus ? status : hint, (int)viewR.x + 4, (int)(viewR.y + viewR.height) - 10,
         showStatus ? col::green : col::dim);
}

// ---------- toolbar / object list ----------
void MapEditor::toolbar() {
    int x = (int)area.x, y = (int)area.y;
    DrawRectangle(x, y, (int)area.width, TOOLBAR_H, col::panel);
    DrawRectangle(x, y + TOOLBAR_H - 1, (int)area.width, 1, col::line);
    int bx = x + 3;
    auto tb = [&](const char* label, bool active) {
        bool c = button(label, bx, y + 2, active);
        bx += monoWidth(label) + 10;
        return c;
    };
    if (tb("SELECT", tool == SELECT)) tool = SELECT;
    if (tb("BRUSH", tool == BRUSH)) tool = BRUSH;
    if (tb("THING", tool == THING)) tool = THING;
    bx += 6;
    if (tb("TOP", !view3D)) view3D = false;
    if (tb("3D", view3D)) view3D = true;
    bx += 6;
    std::string gl = "GRID " + fmtNum(grid());
    if (tb(gl.c_str(), false)) gridIdx = (gridIdx + 1) % 4;
    std::string name = path + (dirty_ ? "*" : "");
    mono(name, (int)(area.x + area.width) - monoWidth(name) - 4, y + 4, dirty_ ? col::accent : col::faint);
}

void MapEditor::objectList() {
    DrawRectangleRec(listR, col::panel);
    DrawRectangle((int)listR.x, (int)listR.y, 1, (int)listR.height, col::line);
    int x = (int)listR.x + 4, y = (int)listR.y + 4;
    mono("OBJECTS", x, y, col::faint);
    int rowsY = y + 13;
    int rows = ((int)(listR.y + listR.height) - rowsY - 2) / LH;
    int total = (int)(map.brushes.size() + map.things.size());

    if (CheckCollisionPointRec(m, listR)) {
        float wheel = GetMouseWheelMove();
        if (wheel != 0) listScroll -= (int)wheel * 2;
    }
    listScroll = std::clamp(listScroll, 0, std::max(0, total - rows));

    const size_t maxLabel = (size_t)((listR.width - 14) / CW);
    for (int r = 0; r < rows && listScroll + r < total; r++) {
        int i = listScroll + r;
        bool isBrush = i < (int)map.brushes.size();
        int idx = isBrush ? i : i - (int)map.brushes.size();
        bool s = sel.kind == (isBrush ? S_BRUSH : S_THING) && sel.idx == idx;
        int ry = rowsY + r * LH;
        Rectangle rr{listR.x + 1, (float)ry - 1, listR.width - 1, (float)LH};
        bool hov = CheckCollisionPointRec(m, rr);
        if (s) DrawRectangleRec(rr, col::sel);
        else if (hov) DrawRectangleRec(rr, col::panelHi);
        std::string label;
        Color chip;
        if (isBrush) {
            const Brush& b = map.brushes[idx];
            label = "box " + fmtNum(b.size.x) + "x" + fmtNum(b.size.z);
            chip = hex(b.color);
        } else {
            const Thing& t = map.things[idx];
            label = t.name.empty() ? t.type : t.name;
            chip = thingColor(t.type);
        }
        if (label.size() > maxLabel) label = label.substr(0, maxLabel - 1) + ".";
        DrawRectangle(x, ry + 2, 5, 5, chip);
        mono(label, x + 8, ry, s ? col::text : col::dim);
        if (hov && IsMouseButtonPressed(MOUSE_BUTTON_LEFT)) {
            select(isBrush ? S_BRUSH : S_THING, idx);
            focusSelection();
        }
    }
}

// ---------- properties panel ----------
void MapEditor::properties() {
    DrawRectangleRec(panelR, col::panel);
    DrawRectangle((int)panelR.x, (int)panelR.y, (int)panelR.width, 1, col::line);
    int x = (int)panelR.x + 5, y = (int)panelR.y + 5;
    const int RH = 15;
    float g = grid();

    if (Brush* b = selBrush()) {
        mono("BRUSH", x, y + 2, col::accent);
        texPicker(b->tex, x + 44, y);
        toggle("SOLID", b->solid, x + 250, y);
        y += RH;
        bool physics = b->mass > 0;
        if (toggle("PHYSICS", physics, x + 190, y))  // a crate-sized box weighs 1
            b->mass = physics ? std::clamp(std::round(b->size.x * b->size.y * b->size.z * 10) / 10, 0.1f, 50.0f) : 0;
        numField("X", b->min.x, g, x, y);
        numField("Y", b->min.y, g, x + 60, y);
        numField("Z", b->min.z, g, x + 120, y);
        y += RH;
        numField("W", b->size.x, g, x, y);
        numField("H", b->size.y, g, x + 60, y);
        numField("D", b->size.z, g, x + 120, y);
        if (b->mass > 0) {
            numField("MASS", b->mass, 0.1f, x + 190, y);
            b->mass = std::max(b->mass, 0.1f);
        }
        b->size.x = std::max(b->size.x, 0.25f);
        b->size.y = std::max(b->size.y, 0.25f);
        b->size.z = std::max(b->size.z, 0.25f);
        y += RH;
        mono("COLOR", x, y + 2, col::dim);
        if (swatches(b->color, x + 42, y)) brushTemplate.color = b->color;
        y += RH + 4;
        mono("drag/scroll fields  DEL delete  CMD+D copy", x, y, col::faint);
        brushTemplate.min.y = b->min.y;
        brushTemplate.size.y = b->size.y;
        brushTemplate.tex = b->tex;
        brushTemplate.solid = b->solid;
    } else if (Thing* t = selThing()) {
        mono("THING", x, y + 2, col::accent);
        mono("TYPE", x + 42, y + 2, col::dim);
        textField(t->type, x + 72, y, 84);
        mono("NAME", x + 162, y + 2, col::dim);
        textField(t->name, x + 194, y, 84);
        y += RH;
        int bx = x;
        for (const char* p : THING_PRESETS) {
            if (button(p, bx, y, t->type == p)) { pushUndo(); t->type = p; thingType = p; changed(); }
            bx += monoWidth(p) + 12;
        }
        y += RH;
        numField("X", t->pos.x, g, x, y);
        numField("Y", t->pos.y, g, x + 60, y);
        numField("Z", t->pos.z, g, x + 120, y);
        y += RH;
        numField("YAW", t->yaw, 15, x, y);
        numField("PITCH", t->pitch, 5, x + 72, y);
        t->pitch = std::clamp(t->pitch, -89.0f, 89.0f);
        if (t->type == "camera" && button(lookThrough ? "STOP VIEW" : "VIEW", x + 170, y, lookThrough)) {
            lookThrough = !lookThrough;
            if (lookThrough) view3D = true;
        }
        y += RH + 4;
        mono("your Python code decides what each type does", x, y, col::faint);
    } else if (tool == BRUSH) {
        mono("NEW BRUSH", x, y + 2, col::accent);
        texPicker(brushTemplate.tex, x + 68, y, false);
        y += RH;
        numField("BOTTOM Y", brushTemplate.min.y, g, x, y, 40, false);
        numField("HEIGHT", brushTemplate.size.y, g, x + 108, y, 40, false);
        brushTemplate.size.y = std::max(brushTemplate.size.y, 0.25f);
        y += RH;
        mono("COLOR", x, y + 2, col::dim);
        swatches(brushTemplate.color, x + 42, y, false);
        y += RH + 4;
        mono("floor: Y -1 H 1    wall: Y 0 H 3", x, y, col::faint);
    } else if (tool == THING) {
        mono("NEW THING", x, y + 2, col::accent);
        mono("TYPE", x + 70, y + 2, col::dim);
        textField(thingType, x + 100, y, 100);
        y += RH;
        int bx = x;
        for (const char* p : THING_PRESETS) {
            if (button(p, bx, y, thingType == p)) thingType = p;
            bx += monoWidth(p) + 12;
        }
        y += RH + 4;
        mono("player_start: where the player spawns", x, y, col::faint);
        mono("camera: a view your code can switch to", x, y + 12, col::faint);
        mono("anything else: your own (coin, enemy...)", x, y + 24, col::faint);
    } else {
        World& wd = map.world;
        mono("WORLD", x, y + 2, col::accent);
        mono("nothing selected", x + 44, y + 2, col::faint);
        y += RH;
        mono("SKY", x, y + 2, col::dim);
        swatches(wd.sky, x + 36, y);
        y += RH;
        numField("FOG", wd.fogNear, 1, x, y);
        numField("TO", wd.fogFar, 1, x + 66, y);
        numField("AMBIENT", wd.ambient, 0.05f, x + 132, y);
        wd.ambient = std::clamp(wd.ambient, 0.0f, 1.0f);
        y += RH;
        numField("SUN YAW", wd.lightYaw, 15, x, y);
        numField("SUN PITCH", wd.lightPitch, 5, x + 100, y);
        wd.lightPitch = std::clamp(wd.lightPitch, -90.0f, 0.0f);
    }
}

// ---------- widgets ----------
bool MapEditor::button(const std::string& label, int x, int y, bool active, int w) {
    if (w == 0) w = monoWidth(label) + 8;
    Rectangle r{(float)x, (float)y, (float)w, 11};
    bool hov = CheckCollisionPointRec(m, r) && drag == D_NONE;
    DrawRectangleRec(r, active ? col::sel : hov ? hex(0x30333f) : col::panelHi);
    mono(label, x + 4, y + 1, active ? col::text : hov ? col::text : col::dim);
    return hov && IsMouseButtonPressed(MOUSE_BUTTON_LEFT);
}

bool MapEditor::numField(const char* label, float& v, float step, int x, int y, int w, bool isMap) {
    int lw = (int)std::strlen(label) * CW;
    mono(label, x, y + 1, col::dim);
    Rectangle r{(float)(x + lw + 3), (float)y, (float)w, 11};
    bool hov = CheckCollisionPointRec(m, r);
    bool active = drag == D_FIELD && fieldId == &v;
    float old = v;
    if (hov && drag == D_NONE && IsMouseButtonPressed(MOUSE_BUTTON_LEFT)) {
        if (isMap) pushUndo();
        drag = D_FIELD;
        fieldId = &v;
        fieldStartV = v;
        fieldStartX = m.x;
        active = true;
    }
    if (active) v = fieldStartV + std::round((m.x - fieldStartX) / 3.0f) * step;
    if (hov && drag == D_NONE) {
        float wheel = GetMouseWheelMove();
        if (wheel != 0) {
            if (isMap) pushUndo(&v);
            v += (wheel > 0 ? 1 : -1) * step;
        }
    }
    DrawRectangleRec(r, active ? col::sel : hov ? hex(0x30333f) : col::panelHi);
    mono(fmtNum(v), (int)r.x + 3, y + 1, col::text);
    if (v != old) {
        if (isMap) changed();
        return true;
    }
    return false;
}

bool MapEditor::swatches(unsigned& c, int x, int y, bool isMap) {
    bool changedAny = false;
    for (int i = 0; i < 16; i++) {
        Rectangle r{(float)(x + i * 11), (float)y, 10, 10};
        DrawRectangleRec(r, hex(PALETTE[i]));
        if (c == PALETTE[i]) DrawRectangleLinesEx({r.x - 1, r.y - 1, 12, 12}, 1, col::accent);
        if (CheckCollisionPointRec(m, r) && IsMouseButtonPressed(MOUSE_BUTTON_LEFT) && drag == D_NONE && c != PALETTE[i]) {
            if (isMap) pushUndo();
            c = PALETTE[i];
            if (isMap) changed();
            changedAny = true;
        }
    }
    return changedAny;
}

bool MapEditor::toggle(const char* label, bool& v, int x, int y) {
    Rectangle r{(float)x, (float)y, 10, 10};
    bool hov = CheckCollisionPointRec(m, {r.x, r.y, 14.0f + monoWidth(label), 10});
    DrawRectangleRec(r, hov ? hex(0x30333f) : col::panelHi);
    if (v) DrawRectangle(x + 2, y + 2, 6, 6, col::green);
    mono(label, x + 14, y + 1, v ? col::text : col::dim);
    if (hov && IsMouseButtonPressed(MOUSE_BUTTON_LEFT) && drag == D_NONE) {
        pushUndo();
        v = !v;
        changed();
        return true;
    }
    return false;
}

void MapEditor::textField(std::string& s, int x, int y, int w) {
    Rectangle r{(float)x, (float)y, (float)w, 11};
    bool hov = CheckCollisionPointRec(m, r);
    bool focused = textFocus == &s;
    if (hov && IsMouseButtonPressed(MOUSE_BUTTON_LEFT) && drag == D_NONE) {
        pushUndo();
        textFocus = &s;
        focused = true;
    }
    DrawRectangleRec(r, focused ? col::sel : hov ? hex(0x30333f) : col::panelHi);
    int maxChars = (w - 6) / CW;
    std::string shown = (int)s.size() > maxChars ? s.substr(s.size() - maxChars) : s;
    mono(shown, x + 3, y + 1, col::text);
    if (focused && std::fmod(GetTime(), 1.0) < 0.6)
        DrawRectangle(x + 3 + monoWidth(shown), y + 1, 1, 9, col::accent);
}

bool MapEditor::texPicker(std::string& tex, int x, int y, bool isMap) {
    // options: "" (none), then every texture the renderer knows
    std::vector<std::string> opts{""};
    for (auto& n : R->texNames()) opts.push_back(n);
    int cur = 0;
    for (size_t i = 0; i < opts.size(); i++)
        if (opts[i] == tex) cur = (int)i;
    mono("TEX", x, y + 1, col::dim);
    int bx = x + 24;
    int next = cur;
    if (button("<", bx, y, false, 11)) next = (cur + (int)opts.size() - 1) % (int)opts.size();
    Rectangle prev{(float)bx + 13, (float)y, 11, 11};
    Texture2D t = R->textureFor(R->texId(tex));
    if (tex.empty()) DrawRectangleRec(prev, col::panelHi);
    else DrawTexturePro(t, {0, 0, (float)t.width, (float)t.height}, prev, {0, 0}, 0, WHITE);
    std::string label = tex.empty() ? "none" : tex;
    if (label.size() > 8) label = label.substr(0, 8);
    mono(label, bx + 27, y + 1, col::text);
    if (button(">", bx + 27 + 58, y, false, 11)) next = (cur + 1) % (int)opts.size();
    if (next != cur) {
        if (isMap) pushUndo();
        tex = opts[next];
        if (isMap) changed();
        return true;
    }
    return false;
}
