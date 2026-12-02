#include "paint_editor.h"
#include "renderer.h"
#include "ui.h"
#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdio>
#include <filesystem>

using namespace ui;

namespace {
constexpr int TOOLBAR_H = 16;
constexpr int SIDE_W = 146;
const Color CLEAR{0, 0, 0, 0};
const char* TOOL_NAMES[] = {"PEN", "ERASE", "FILL", "LINE", "RECT", "PICK"};
const int TOOL_KEYS[] = {KEY_P, KEY_E, KEY_F, KEY_L, KEY_R, KEY_I};
const unsigned PAINT_PALETTE[32] = {
    0x000000, 0x1c2238, 0x3a4466, 0x5a6988, 0x8b9bb4, 0xc0cbdc, 0xe8eef5, 0xffffff,
    0x5a3a2a, 0x8a6a4a, 0xb0a090, 0xe8c09a, 0xffe0c0, 0xc84a3a, 0xe86040, 0xff8a7a,
    0xe8a040, 0xffd040, 0xfff0a0, 0x2a5a3a, 0x3e7a4a, 0x5fae5a, 0x7a9a6a, 0xa8e07a,
    0x1a4a8a, 0x40a0ff, 0x6ec8ff, 0xb0e8ff, 0x9a5ac8, 0xd080e0, 0xff7a90, 0x6a2a4a};

bool same(Color a, Color b) {
    if (a.a < 128 && b.a < 128) return true;  // all transparent pixels count as the same
    return a.r == b.r && a.g == b.g && a.b == b.b && a.a == b.a;
}

std::string texPath(const std::string& name) { return "textures/" + name + ".png"; }

std::string cleanName(const std::string& s) {
    std::string out;
    for (char c : s)
        if (std::isalnum((unsigned char)c) || c == '_' || c == '-') out += c;
    return out;
}

std::string hexStr(Color c) {
    char b[16];
    std::snprintf(b, sizeof b, "%02x%02x%02x", c.r, c.g, c.b);
    return b;
}
}  // namespace

// ---------- setup / files ----------
void PaintEditor::init(Renderer* r) {
    R = r;
    ui.onBegin = [](const void*) {};
    ui.onChange = []() {};
    refreshNames();
    if (!names.empty()) {
        switchTo(names[0]);
    } else {
        // empty cart: an unsaved blank texture, written on the first save
        name = nameEdit = "tex1";
        w = h = 32;
        px.assign(w * h, Color{192, 203, 220, 255});
        previewDirty = true;
    }
}

void PaintEditor::unload() {
    if (preview.id) UnloadTexture(preview);
    preview = Texture2D{};
}

void PaintEditor::refreshNames() {
    names.clear();
    if (!DirectoryExists("textures")) return;
    FilePathList files = LoadDirectoryFiles("textures");
    for (unsigned i = 0; i < files.count; i++)
        if (IsFileExtension(files.paths[i], ".png")) names.push_back(GetFileNameWithoutExt(files.paths[i]));
    UnloadDirectoryFiles(files);
    std::sort(names.begin(), names.end());
}

void PaintEditor::open(const std::string& n) { switchTo(n); }

void PaintEditor::switchTo(const std::string& n) {
    if (dirty_) save();
    name = nameEdit = n;
    Image img = LoadImage(texPath(n).c_str());
    if (img.data) {
        ImageFormat(&img, PIXELFORMAT_UNCOMPRESSED_R8G8B8A8);
        w = std::min(img.width, 128);
        h = std::min(img.height, 128);
        px.assign(w * h, CLEAR);
        Color* src = (Color*)img.data;
        for (int y = 0; y < h; y++)
            for (int x = 0; x < w; x++) px[y * w + x] = src[y * img.width + x];
        UnloadImage(img);
    } else {
        w = h = 32;
        px.assign(w * h, Color{192, 203, 220, 255});
    }
    dirty_ = false;
    undoStack.clear();
    redoStack.clear();
    previewDirty = true;
    ui.unfocus();
}

void PaintEditor::newTexture() {
    if (dirty_) save();
    int i = 1;
    while (FileExists(texPath("tex" + std::to_string(i)).c_str())) i++;
    name = nameEdit = "tex" + std::to_string(i);
    w = h = newSize;
    px.assign(w * h, Color{192, 203, 220, 255});
    undoStack.clear();
    redoStack.clear();
    previewDirty = true;
    save();
    refreshNames();
}

void PaintEditor::commitRename() {
    std::string clean = cleanName(nameEdit);
    if (clean.empty() || clean == name) { nameEdit = name; return; }
    if (FileExists(texPath(clean).c_str()) || clean == "checker") {
        setStatus("a texture called '" + clean + "' already exists");
        nameEdit = name;
        return;
    }
    std::string old = texPath(name);
    name = nameEdit = clean;
    save();
    if (FileExists(old.c_str())) std::remove(old.c_str());
    refreshNames();
    R->loadTextures();
    setStatus("renamed - boxes/parts using the old name need re-picking");
}

bool PaintEditor::save() {
    std::error_code ec;
    std::filesystem::create_directories("textures", ec);
    Image img{px.data(), w, h, 1, PIXELFORMAT_UNCOMPRESSED_R8G8B8A8};
    if (!ExportImage(img, texPath(name).c_str())) { setStatus("could not save " + texPath(name)); return false; }
    dirty_ = false;
    R->loadTextures();  // the map, models and game see the new pixels right away
    setStatus("saved " + texPath(name));
    return true;
}

void PaintEditor::setStatus(const std::string& s) {
    status = s;
    statusTime = GetTime();
}

// ---------- undo ----------
void PaintEditor::pushUndo() {
    undoStack.push_back({w, h, px});
    if (undoStack.size() > 100) undoStack.erase(undoStack.begin());
    redoStack.clear();
}

void PaintEditor::undo() {
    if (undoStack.empty()) return;
    redoStack.push_back({w, h, px});
    w = undoStack.back().w; h = undoStack.back().h; px = undoStack.back().px;
    undoStack.pop_back();
    changed();
}

void PaintEditor::redo() {
    if (redoStack.empty()) return;
    undoStack.push_back({w, h, px});
    w = redoStack.back().w; h = redoStack.back().h; px = redoStack.back().px;
    redoStack.pop_back();
    changed();
}

void PaintEditor::changed() {
    dirty_ = true;
    previewDirty = true;
}

void PaintEditor::setColor(Color c) {
    if (c.a < 128) { tool = ERASE; return; }  // picked a transparent pixel
    color = c;
    color.a = 255;
    fr = c.r; fg = c.g; fb = c.b;
}

// ---------- pixel operations ----------
void PaintEditor::put(int x, int y, Color c) {
    if (x < 0 || y < 0 || x >= w || y >= h) return;
    px[y * w + x] = c;
}

void PaintEditor::plot(int x, int y, Color c) {
    put(x, y, c);
    if (mirror) put(w - 1 - x, y, c);
}

void PaintEditor::line(int x0, int y0, int x1, int y1, Color c) {
    int dx = std::abs(x1 - x0), dy = -std::abs(y1 - y0);
    int sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1, err = dx + dy;
    while (true) {
        plot(x0, y0, c);
        if (x0 == x1 && y0 == y1) break;
        int e2 = 2 * err;
        if (e2 >= dy) { err += dy; x0 += sx; }
        if (e2 <= dx) { err += dx; y0 += sy; }
    }
}

void PaintEditor::rect(int x0, int y0, int x1, int y1, Color c) {
    if (x0 > x1) std::swap(x0, x1);
    if (y0 > y1) std::swap(y0, y1);
    for (int x = x0; x <= x1; x++) { plot(x, y0, c); plot(x, y1, c); }
    for (int y = y0; y <= y1; y++) { plot(x0, y, c); plot(x1, y, c); }
}

void PaintEditor::fill(int x, int y, Color c) {
    Color target = get(x, y);
    if (same(target, c)) return;
    std::vector<std::pair<int, int>> stack{{x, y}};
    while (!stack.empty()) {
        auto [cx, cy] = stack.back();
        stack.pop_back();
        if (cx < 0 || cy < 0 || cx >= w || cy >= h || !same(get(cx, cy), target)) continue;
        px[cy * w + cx] = c;
        stack.push_back({cx + 1, cy});
        stack.push_back({cx - 1, cy});
        stack.push_back({cx, cy + 1});
        stack.push_back({cx, cy - 1});
    }
    if (mirror) {
        int mx = w - 1 - x;
        if (mx != x && same(get(mx, y), target)) {
            bool keep = mirror;
            mirror = false;
            fill(mx, y, c);
            mirror = keep;
        }
    }
}

// Which texture pixel is under a point (tile view wraps around).
bool PaintEditor::cellAt(Vector2 p, int& x, int& y) const {
    if (!CheckCollisionPointRec(p, canvasR)) return false;
    int cx = (int)std::floor((p.x - canvasR.x) / scale), cy = (int)std::floor((p.y - canvasR.y) / scale);
    x = ((cx % w) + w) % w;
    y = ((cy % h) + h) % h;
    return true;
}

// ---------- 3D preview (the real PSX renderer) ----------
void PaintEditor::prerender() {
    if (previewDirty) {
        Image img{px.data(), w, h, 1, PIXELFORMAT_UNCOMPRESSED_R8G8B8A8};
        if (!preview.id || preview.width != w || preview.height != h) {
            unload();
            preview = LoadTextureFromImage(img);
            SetTextureFilter(preview, TEXTURE_FILTER_POINT);
            SetTextureWrap(preview, TEXTURE_WRAP_REPEAT);
        } else {
            UpdateTexture(preview, px.data());
        }
        previewDirty = false;
    }
    spin += GetFrameTime() * 40;
    R->clearColor = hex(0x2a2d3a);
    R->fogColor = R->clearColor;
    R->fogNear = 1000;
    R->fogFar = 2000;
    R->ambient = 0.45f;
    R->lightDir = {-0.5f, -1, -0.4f};
    R->camera.position = {0, 1.9f, 3.0f};
    R->camera.target = {0, 0.55f, 0};
    R->camera.up = {0, 1, 0};
    R->camera.fovy = 50;
    R->camera.projection = CAMERA_PERSPECTIVE;
    R->primCustom(Prim::Plane, {0, 0, 0}, {6, 1, 6}, {0, 0, 0}, WHITE, preview);
    R->primCustom(Prim::Cube, {0, 0.6f, 0}, {1.1f, 1.1f, 1.1f}, {0, spin, 0}, WHITE, preview);
    R->flush();
}

// ---------- frame ----------
void PaintEditor::frame(Rectangle a) {
    area = a;
    m = mouse(EDIT_W, EDIT_H);
    const int CANVAS_PX = EDIT_W >= BIG_W ? 832 : resScale() > 1 ? 640 : 256;  // the canvas fits in this many editor pixels
    int maxDim = std::max(w, h);
    scale = std::max(1, (tileView ? CANVAS_PX / (maxDim * 3) : CANVAS_PX / maxDim));
    int cw = w * scale * (tileView ? 3 : 1), ch = h * scale * (tileView ? 3 : 1);
    float leftW = a.width - SIDE_W;
    canvasR = {a.x + (leftW - cw) / 2, a.y + TOOLBAR_H + 8 + (CANVAS_PX - ch) / 2.0f, (float)cw, (float)ch};
    sideR = {a.x + leftW, a.y + TOOLBAR_H, (float)SIDE_W, a.height - TOOLBAR_H};
    if (ui.focused() != &nameEdit) nameEdit = name;

    ui.begin(m, painting || shapeDrag);
    DrawRectangleRec(a, col::bg);
    handleKeys();
    canvas();
    toolbar();
    sidePanel();
    ui.end();
}

void PaintEditor::handleKeys() {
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
    for (int i = 0; i < TOOL_COUNT; i++)
        if (IsKeyPressed(TOOL_KEYS[i])) tool = (Tool)i;
    if (IsKeyPressed(KEY_G)) showGrid = !showGrid;
    if (IsKeyPressed(KEY_M)) mirror = !mirror;
    if (IsKeyPressed(KEY_T)) tileView = !tileView;
}

void PaintEditor::toolbar() {
    int x = (int)area.x, y = (int)area.y;
    DrawRectangle(x, y, (int)area.width, TOOLBAR_H, col::panel);
    DrawRectangle(x, y + TOOLBAR_H - 1, (int)area.width, 1, col::line);
    int idx = (int)(std::find(names.begin(), names.end(), name) - names.begin());
    int n = (int)names.size();
    if (ui.button("<", x + 3, y + 2, false, 11) && n > 0) switchTo(names[(idx - 1 + n) % n]);
    ui.textField(nameEdit, x + 16, y + 2, 78);
    if (ui.button(">", x + 96, y + 2, false, 11) && n > 0) switchTo(names[(idx + 1) % n]);
    if (dirty_) mono("*", x + 108, y + 3, col::accent);
    if (ui.button("NEW", x + 116, y + 2)) newTexture();
    std::string sz = std::to_string(newSize) + "x" + std::to_string(newSize);
    if (ui.button(sz, x + 148, y + 2)) newSize = newSize == 16 ? 32 : newSize == 32 ? 64 : 16;
    std::string info = std::to_string(w) + "x" + std::to_string(h);
    bool showStatus = !status.empty() && GetTime() - statusTime < 3.0;
    std::string right = showStatus ? status : info;
    if ((int)right.size() > 30) right = right.substr(0, 29) + ".";
    mono(right, (int)(area.x + area.width) - monoWidth(right) - 4, y + 4, showStatus ? col::green : col::faint);
}

void PaintEditor::canvas() {
    // checkerboard shows transparent pixels
    for (int cy = 0; cy < canvasR.height; cy += 8)
        for (int cx = 0; cx < canvasR.width; cx += 8)
            DrawRectangle((int)canvasR.x + cx, (int)canvasR.y + cy, std::min(8, (int)canvasR.width - cx),
                          std::min(8, (int)canvasR.height - cy),
                          ((cx + cy) / 8) % 2 ? hex(0x3a3d4a) : hex(0x2e3140));
    int reps = tileView ? 3 : 1;
    for (int ty = 0; ty < reps; ty++)
        for (int tx = 0; tx < reps; tx++)
            for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++) {
                    Color c = get(x, y);
                    if (c.a < 128) continue;
                    DrawRectangle((int)canvasR.x + (tx * w + x) * scale, (int)canvasR.y + (ty * h + y) * scale, scale, scale, c);
                }

    // ---- input ----
    int cx, cy;
    bool over = cellAt(m, cx, cy) && !ui.typing();
    Color paint = tool == ERASE ? CLEAR : color;
    if (over && IsMouseButtonPressed(MOUSE_BUTTON_RIGHT)) setColor(get(cx, cy));  // right-click = pick
    if (over && IsMouseButtonPressed(MOUSE_BUTTON_LEFT) && !ui.busy()) {
        if (tool == PICK || altDown()) {
            setColor(get(cx, cy));
            if (tool == PICK) tool = PEN;
        } else if (tool == FILL) {
            pushUndo();
            fill(cx, cy, paint);
            changed();
        } else if (tool == LINE || tool == RECT) {
            pushUndo();
            shapeDrag = true;
            startX = curX = cx;
            startY = curY = cy;
        } else {
            pushUndo();
            painting = true;
            lastX = cx;
            lastY = cy;
            plot(cx, cy, paint);
            changed();
        }
    }
    if (painting) {
        if (over && (cx != lastX || cy != lastY)) {
            // connect fast strokes (but not across a tile-view wrap)
            if (std::abs(cx - lastX) <= w / 2 && std::abs(cy - lastY) <= h / 2) line(lastX, lastY, cx, cy, paint);
            else plot(cx, cy, paint);
            lastX = cx;
            lastY = cy;
            changed();
        }
        if (!IsMouseButtonDown(MOUSE_BUTTON_LEFT)) painting = false;
    }
    if (shapeDrag) {
        if (over) { curX = cx; curY = cy; }
        if (!IsMouseButtonDown(MOUSE_BUTTON_LEFT)) {
            if (tool == LINE) line(startX, startY, curX, curY, paint);
            else rect(startX, startY, curX, curY, paint);
            shapeDrag = false;
            changed();
        } else {
            // preview the shape
            auto mark = [&](int x, int y) {
                for (int k = 0; k < (mirror ? 2 : 1); k++) {
                    int xx = k ? w - 1 - x : x;
                    DrawRectangle((int)canvasR.x + xx * scale, (int)canvasR.y + y * scale, scale, scale,
                                  tool == ERASE ? hex(0x2e3140) : color);
                }
            };
            int x0 = startX, y0 = startY, x1 = curX, y1 = curY;
            if (tool == LINE) {
                int dx = std::abs(x1 - x0), dy = -std::abs(y1 - y0), sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1, err = dx + dy;
                while (true) {
                    mark(x0, y0);
                    if (x0 == x1 && y0 == y1) break;
                    int e2 = 2 * err;
                    if (e2 >= dy) { err += dy; x0 += sx; }
                    if (e2 <= dx) { err += dx; y0 += sy; }
                }
            } else {
                for (int x = std::min(x0, x1); x <= std::max(x0, x1); x++) { mark(x, y0); mark(x, y1); }
                for (int y = std::min(y0, y1); y <= std::max(y0, y1); y++) { mark(x0, y); mark(x1, y); }
            }
        }
    }

    // grid, tile borders, mirror line, hover
    if (showGrid && scale >= 4)
        for (int i = 1; i < w * reps; i++)
            DrawRectangle((int)canvasR.x + i * scale, (int)canvasR.y, 1, (int)canvasR.height, Color{0, 0, 0, 50});
    if (showGrid && scale >= 4)
        for (int i = 1; i < h * reps; i++)
            DrawRectangle((int)canvasR.x, (int)canvasR.y + i * scale, (int)canvasR.width, 1, Color{0, 0, 0, 50});
    if (tileView)
        DrawRectangleLinesEx({canvasR.x + w * scale, canvasR.y + h * scale, (float)w * scale, (float)h * scale}, 1, col::accent);
    if (mirror) DrawRectangle((int)(canvasR.x + canvasR.width / reps / 2), (int)canvasR.y, 1, (int)canvasR.height, Color{110, 200, 255, 140});
    DrawRectangleLinesEx({canvasR.x - 1, canvasR.y - 1, canvasR.width + 2, canvasR.height + 2}, 1, col::faint);
    if (over) {
        DrawRectangleLinesEx({canvasR.x + (float)(cx + (tileView ? w : 0)) * scale, canvasR.y + (float)(cy + (tileView ? h : 0)) * scale,
                              (float)scale, (float)scale}, 1, WHITE);
    }

    // hints under the canvas
    int hy = (int)(area.y + area.height) - 30;
    std::string pos = over ? std::to_string(cx) + "," + std::to_string(cy) : "";
    mono(pos, (int)(area.x + area.width - SIDE_W) - monoWidth(pos) - 8, hy + 13, col::dim);
    mono("right-click picks a color", (int)area.x + 8, hy + 13, col::faint);
    mono("G grid  M mirror  T tile", (int)area.x + 8, hy - 13, col::faint);
}

void PaintEditor::sidePanel() {
    DrawRectangleRec(sideR, col::panel);
    DrawRectangle((int)sideR.x, (int)sideR.y, 1, (int)sideR.height, col::line);
    int x = (int)sideR.x + 6, y = (int)sideR.y + 5;

    mono("TOOLS", x, y, col::faint);
    y += 13;
    for (int i = 0; i < TOOL_COUNT; i++) {
        int bx = x + (i % 2) * 68, by = y + (i / 2) * 14;
        std::string label = std::string(TOOL_NAMES[i]) + " " + (char)TOOL_KEYS[i];
        if (ui.button(label, bx, by, tool == i, 66)) tool = (Tool)i;
    }
    y += 3 * 14 + 2;
    if (ui.button(std::string("GRID"), x, y, showGrid, 38)) showGrid = !showGrid;
    if (ui.button(std::string("MIRROR"), x + 41, y, mirror, 52)) mirror = !mirror;
    if (ui.button(std::string("TILE"), x + 96, y, tileView, 38)) tileView = !tileView;
    y += 18;

    // current color
    DrawRectangle(x, y, 22, 22, tool == ERASE ? hex(0x2e3140) : color);
    DrawRectangleLines(x, y, 22, 22, col::faint);
    mono(tool == ERASE ? "transparent" : "#" + hexStr(color), x + 28, y + 6, col::text);
    y += 27;

    // palette
    for (int i = 0; i < 32; i++) {
        Rectangle r{(float)(x + (i % 8) * 17), (float)(y + (i / 8) * 17), 16, 16};
        Color c = hex(PAINT_PALETTE[i]);
        DrawRectangleRec(r, c);
        if (tool != ERASE && c.r == color.r && c.g == color.g && c.b == color.b)
            DrawRectangleLinesEx({r.x - 1, r.y - 1, 18, 18}, 1, col::accent);
        if (CheckCollisionPointRec(m, r) && IsMouseButtonPressed(MOUSE_BUTTON_LEFT) && !ui.busy() && !painting) {
            setColor(c);
            if (tool == ERASE || tool == PICK) tool = PEN;
        }
    }
    y += 4 * 17 + 4;

    // exact RGB
    bool edit = false;
    edit |= ui.numField("R", fr, 1, x, y, 26);
    edit |= ui.numField("G", fg, 1, x + 46, y, 26);
    edit |= ui.numField("B", fb, 1, x + 92, y, 26);
    if (edit) {
        fr = std::clamp(fr, 0.0f, 255.0f);
        fg = std::clamp(fg, 0.0f, 255.0f);
        fb = std::clamp(fb, 0.0f, 255.0f);
        color = Color{(unsigned char)fr, (unsigned char)fg, (unsigned char)fb, 255};
        if (tool == ERASE) tool = PEN;
    }
    y += 17;

    // live PSX preview: the middle of the game-resolution render, 1:1
    mono("PREVIEW", x, y, col::faint);
    y += 12;
    Rectangle dst{(float)x, (float)y, 134, 100};
    DrawTexturePro(R->output(), {(SCREEN_W - 134) / 2.0f, (SCREEN_H - 100) / 2.0f, 134, -100}, dst, {0, 0}, 0, WHITE);
    DrawRectangleLinesEx({dst.x - 1, dst.y - 1, dst.width + 2, dst.height + 2}, 1, col::faint);
}
