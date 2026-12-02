#include "widgets.h"
#include "renderer.h"
#include "ui.h"
#include <cctype>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <vector>

using namespace ui;

std::string ui::fmtNum(float v) {
    char b[32];
    std::snprintf(b, sizeof b, "%.3f", v);
    std::string s = b;
    while (s.back() == '0') s.pop_back();
    if (s.back() == '.') s.pop_back();
    if (s == "-0") s = "0";
    return s;
}

void Widgets::begin(Vector2 mouse, bool callerBusy) {
    m = mouse;
    blocked = callerBusy || fieldId != nullptr;
}

void Widgets::end() {
    if (fieldId && !IsMouseButtonDown(MOUSE_BUTTON_LEFT)) fieldId = nullptr;
}

bool Widgets::textInput() {
    if (!textFocus) return false;
    for (int c = GetCharPressed(); c; c = GetCharPressed())
        if ((std::isalnum(c) || c == '_' || c == '-') && textFocus->size() < 24) { *textFocus += (char)c; changed(); }
    if (keyRep(KEY_BACKSPACE) && !textFocus->empty()) { textFocus->pop_back(); changed(); }
    if (IsKeyPressed(KEY_ENTER) || IsKeyPressed(KEY_KP_ENTER)) { textFocus = nullptr; return true; }
    if (IsKeyPressed(KEY_ESCAPE) || IsKeyPressed(KEY_TAB)) textFocus = nullptr;
    return false;
}

bool Widgets::button(const std::string& label, int x, int y, bool active, int w) {
    if (w == 0) w = monoWidth(label) + 8;
    Rectangle r{(float)x, (float)y, (float)w, 11};
    bool hov = CheckCollisionPointRec(m, r) && !blocked;
    DrawRectangleRec(r, active ? col::sel : hov ? hex(0x30333f) : col::panelHi);
    mono(label, x + (w - monoWidth(label)) / 2, y + 1, active || hov ? col::text : col::dim);
    return hov && IsMouseButtonPressed(MOUSE_BUTTON_LEFT);
}

bool Widgets::numField(const char* label, float& v, float step, int x, int y, int w) {
    int lw = (int)std::strlen(label) * CW;
    mono(label, x, y + 1, col::dim);
    Rectangle r{(float)(x + lw + 3), (float)y, (float)w, 11};
    bool hov = CheckCollisionPointRec(m, r);
    bool active = fieldId == &v;
    float old = v;
    if (hov && !blocked && IsMouseButtonPressed(MOUSE_BUTTON_LEFT)) {
        began(nullptr);
        fieldId = &v;
        startV = v;
        startX = m.x;
        active = true;
    }
    if (active) v = startV + std::round((m.x - startX) / 3.0f) * step;  // drag sideways to scrub
    if (hov && !blocked) {
        float wheel = GetMouseWheelMove();
        if (wheel != 0) {
            began(&v);
            v += (wheel > 0 ? 1 : -1) * step;
        }
    }
    DrawRectangleRec(r, active ? col::sel : hov ? hex(0x30333f) : col::panelHi);
    mono(fmtNum(v), (int)r.x + 3, y + 1, col::text);
    if (v != old) { changed(); return true; }
    return false;
}

bool Widgets::swatches(unsigned& c, int x, int y) {
    bool any = false;
    for (int i = 0; i < 16; i++) {
        Rectangle r{(float)(x + i * 11), (float)y, 10, 10};
        DrawRectangleRec(r, hex(PALETTE[i]));
        if (c == PALETTE[i]) DrawRectangleLinesEx({r.x - 1, r.y - 1, 12, 12}, 1, col::accent);
        if (!blocked && CheckCollisionPointRec(m, r) && IsMouseButtonPressed(MOUSE_BUTTON_LEFT) && c != PALETTE[i]) {
            began(nullptr);
            c = PALETTE[i];
            changed();
            any = true;
        }
    }
    return any;
}

void Widgets::textField(std::string& s, int x, int y, int w) {
    Rectangle r{(float)x, (float)y, (float)w, 11};
    bool hov = CheckCollisionPointRec(m, r);
    if (hov && !blocked && IsMouseButtonPressed(MOUSE_BUTTON_LEFT)) {
        began(nullptr);
        textFocus = &s;
    }
    bool focused = textFocus == &s;
    DrawRectangleRec(r, focused ? col::sel : hov ? hex(0x30333f) : col::panelHi);
    int maxChars = (w - 6) / CW;
    std::string shown = (int)s.size() > maxChars ? s.substr(s.size() - maxChars) : s;
    mono(shown, x + 3, y + 1, col::text);
    if (focused && std::fmod(GetTime(), 1.0) < 0.6) DrawRectangle(x + 3 + monoWidth(shown), y + 1, 1, 9, col::accent);
}

bool Widgets::texPicker(Renderer& r, std::string& tex, int x, int y) {
    std::vector<std::string> opts{""};
    for (auto& n : r.texNames()) opts.push_back(n);
    int cur = 0;
    for (size_t i = 0; i < opts.size(); i++)
        if (opts[i] == tex) cur = (int)i;
    mono("TEX", x, y + 1, col::dim);
    int bx = x + 24, next = cur;
    if (button("<", bx, y, false, 11)) next = (cur + (int)opts.size() - 1) % (int)opts.size();
    Rectangle prev{(float)bx + 13, (float)y, 11, 11};
    Texture2D t = r.textureFor(r.texId(tex));
    if (tex.empty()) DrawRectangleRec(prev, col::panelHi);
    else DrawTexturePro(t, {0, 0, (float)t.width, (float)t.height}, prev, {0, 0}, 0, WHITE);
    std::string label = tex.empty() ? "none" : tex;
    if (label.size() > 8) label = label.substr(0, 8);
    mono(label, bx + 27, y + 1, col::text);
    if (button(">", bx + 27 + 58, y, false, 11)) next = (cur + 1) % (int)opts.size();
    if (next != cur) {
        began(nullptr);
        tex = opts[next];
        changed();
        return true;
    }
    return false;
}
