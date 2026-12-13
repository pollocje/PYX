#include "ui.h"
#include <algorithm>
#include <cmath>
#include <vector>
#include "font_proggyclean.h"
#include <cstdlib>

namespace ui {

namespace {
Font gFont{};
bool gFontLoaded = false;
Font gCrispFont{};
bool gCrispFontLoaded = false;

struct CrispText {
    std::string text;
    float x, y, size;
    Color color;
    bool center;
};
std::vector<CrispText> gCrispQueue;
}  // namespace

const Font& crispFont() {
    // Use the authentic pixel-snapped ProggyClean font at exact integer multiples of 13px
    // so text is both 100% readable at native resolution AND matches PYX's retro pixel style!
    return font();
}

// ProggyClean is designed as a pixel font at exactly 13px: rasterize it there and snap every
// pixel to fully on/off so it stays crisp at any window scale.
void initFont() {
    int count = 95;  // printable ASCII
    GlyphInfo* glyphs = LoadFontData(PROGGYCLEAN_TTF, (int)PROGGYCLEAN_TTF_SIZE, FONT_SIZE, nullptr, count, FONT_DEFAULT);
    if (!glyphs) { gFont = GetFontDefault(); return; }
    for (int i = 0; i < count; i++) {
        Image& im = glyphs[i].image;
        unsigned char* px = (unsigned char*)im.data;
        for (int k = 0; k < im.width * im.height; k++) px[k] = px[k] >= 56 ? 255 : 0;
    }
    Rectangle* recs = nullptr;
    Image atlas = GenImageFontAtlas(glyphs, &recs, count, FONT_SIZE, 2, 0);
    gFont.baseSize = FONT_SIZE;
    gFont.glyphCount = count;
    gFont.glyphPadding = 2;
    gFont.glyphs = glyphs;
    gFont.recs = recs;
    gFont.texture = LoadTextureFromImage(atlas);
    UnloadImage(atlas);
    SetTextureFilter(gFont.texture, TEXTURE_FILTER_POINT);
    gFontLoaded = true;
}

void unloadFont() {
    if (gFontLoaded) UnloadFont(gFont);
    gFontLoaded = false;
    if (gCrispFontLoaded) UnloadFont(gCrispFont);
    gCrispFontLoaded = false;
    gCrispQueue.clear();
}

const Font& font() {
    if (!gFontLoaded && gFont.texture.id == 0) gFont = GetFontDefault();
    return gFont;
}

void monoChar(char ch, int x, int y, Color c) {
    if (ch == ' ') return;
    DrawTextCodepoint(font(), ch, Vector2{(float)x, (float)(y + FONT_Y_OFFSET)}, FONT_SIZE, c);
}

void mono(const std::string& s, int x, int y, Color c) {
    for (size_t i = 0; i < s.size(); i++) monoChar(s[i], x + (int)i * CW, y, c);
}

Layout layout(int w, int h) {
    int sw = GetScreenWidth(), sh = GetScreenHeight();
    float fit = std::min((float)sw / w, (float)sh / h);
    float s = fit >= 1 ? std::floor(fit) : std::max(fit, 0.1f);
    return {(int)((sw - w * s) / 2), (int)((sh - h * s) / 2), s};
}

void queueCrispText(const std::string& s, float x, float y, float size, Color c, bool center) {
    gCrispQueue.push_back({s, x, y, size, c, center});
}

void clearCrispText() {
    gCrispQueue.clear();
}

void present(const Texture2D& tex, int w, int h) {
    Layout l = layout(w, h);
    BeginDrawing();
    ClearBackground(BLACK);
    DrawTexturePro(tex, {0, 0, (float)tex.width, -(float)tex.height},
                   {(float)l.x, (float)l.y, (float)(w * l.scale), (float)(h * l.scale)}, {0, 0}, 0, WHITE);
    if (!gCrispQueue.empty()) {
        const Font& cf = crispFont();
        for (const auto& ct : gCrispQueue) {
            // Snap ProggyClean to exact integer multiples of FONT_SIZE (13px) for razor-sharp retro pixels
            int mult = std::max(1, (int)std::round((ct.size * l.scale) / (float)FONT_SIZE));
            float fs = (float)(FONT_SIZE * mult);
            float spacing = 0.0f;
            float px = l.x + ct.x * l.scale;
            float py = l.y + ct.y * l.scale;
            if (ct.center) {
                Vector2 m = MeasureTextEx(cf, ct.text.c_str(), fs, spacing);
                px -= m.x * 0.5f;
            }
            px = std::floor(px + 0.5f);
            py = std::floor(py + 0.5f);
            float sh = (float)mult;
            DrawTextEx(cf, ct.text.c_str(), {px + sh, py + sh}, fs, spacing, Color{5, 8, 14, 235});
            DrawTextEx(cf, ct.text.c_str(), {px, py}, fs, spacing, ct.color);
        }
        gCrispQueue.clear();
    }
    EndDrawing();
}

Vector2 mouse(int w, int h) {
    Layout l = layout(w, h);
    Vector2 m = GetMousePosition();
    return {(m.x - l.x) / l.scale, (m.y - l.y) / l.scale};
}

bool modDown() {
    return IsKeyDown(KEY_LEFT_SUPER) || IsKeyDown(KEY_RIGHT_SUPER) || IsKeyDown(KEY_LEFT_CONTROL) ||
           IsKeyDown(KEY_RIGHT_CONTROL);
}
bool shiftDown() { return IsKeyDown(KEY_LEFT_SHIFT) || IsKeyDown(KEY_RIGHT_SHIFT); }
bool altDown() { return IsKeyDown(KEY_LEFT_ALT) || IsKeyDown(KEY_RIGHT_ALT); }
bool keyRep(int key) { return IsKeyPressed(key) || IsKeyPressedRepeat(key); }

}  // namespace ui
