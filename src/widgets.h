// Immediate-mode editor widgets shared by the tool tabs.
#pragma once
#include "raylib.h"
#include <functional>
#include <string>

class Renderer;

namespace ui {
inline const unsigned PALETTE[16] = {0x1c2238, 0x3a4466, 0x5a6988, 0x8b9bb4, 0xc0cbdc, 0xffffff,
                                     0x7a9a6a, 0x3e7a4a, 0xb0a090, 0x8a6a4a, 0x5a3a2a, 0xc84a3a,
                                     0xe8a040, 0xffd040, 0x40a0ff, 0x9a5ac8};
std::string fmtNum(float v);
}  // namespace ui

struct Widgets {
    // Called before a value is edited (record undo; key lets repeated edits merge) and after it changes.
    std::function<void(const void* mergeKey)> onBegin;
    std::function<void()> onChange;

    void begin(Vector2 mouse, bool callerBusy);  // call once per frame before any widget
    void end();                                  // call once per frame after all widgets
    bool busy() const { return fieldId != nullptr; }
    bool typing() const { return textFocus != nullptr; }
    void unfocus() { textFocus = nullptr; }
    const std::string* focused() const { return textFocus; }
    // Feeds keyboard text into the focused text field. Returns true when Enter commits it.
    bool textInput();

    bool button(const std::string& label, int x, int y, bool active = false, int w = 0);
    bool numField(const char* label, float& v, float step, int x, int y, int w = 40);
    bool swatches(unsigned& c, int x, int y);
    void textField(std::string& s, int x, int y, int w);
    bool texPicker(Renderer& r, std::string& tex, int x, int y);

private:
    Vector2 m{};
    bool blocked = false;
    const void* fieldId = nullptr;
    float startV = 0, startX = 0;
    std::string* textFocus = nullptr;
    void began(const void* key) { if (onBegin) onBegin(key); }
    void changed() { if (onChange) onChange(); }
};
