// Small shared UI helpers for the editors: palette, monospace text, scaling.
#pragma once
#include "raylib.h"
#include <string>

namespace ui {

// Editor canvas (pixel-scaled to the window like the game screen).
// Two resolutions: 480x360 (1X) or 1280x960 (2X: finer text, more workspace, bigger window;
// 960x720 on screens too small for that). Games always render at 320x240.
constexpr int BASE_W = 480, BASE_H = 360;
inline int EDIT_W = BASE_W;
inline int EDIT_H = BASE_H;
constexpr int BIG_W = 1280, BIG_H = 960;
inline int resScale() { return EDIT_W > BASE_W ? 2 : 1; }
// How much the 320x240 views in the MAP and MODEL tabs are enlarged on the canvas.
inline int viewScale() { return EDIT_W >= BIG_W ? 3 : resScale(); }

// Monospace cell size of the UI font (ProggyClean, 13px, every glyph 7px wide).
constexpr int CW = 7;
constexpr int LH = 13;
constexpr int FONT_SIZE = 13;
constexpr int FONT_Y_OFFSET = -2;  // lines up capitals with where the old font drew them

void initFont();     // call after the window exists
void unloadFont();
const Font& font();       // ProggyClean, also used by the game's text()
const Font& crispFont();  // High-res readable system font (Segoe UI / Arial Bold)

inline Color hex(unsigned v, unsigned char a = 255) {
    return Color{(unsigned char)(v >> 16), (unsigned char)(v >> 8), (unsigned char)v, a};
}

namespace col {
inline const Color bg = hex(0x1d1f27);
inline const Color panel = hex(0x15161c);
inline const Color panelHi = hex(0x262833);
inline const Color line = hex(0x23252f);
inline const Color text = hex(0xd8dce6);
inline const Color dim = hex(0x6b7385);
inline const Color faint = hex(0x454a59);
inline const Color accent = hex(0xffd040);
inline const Color green = hex(0x5fd38d);
inline const Color red = hex(0xff5a6e);
inline const Color sel = hex(0x34446a);
inline const Color kw = hex(0xff7a90);
inline const Color str = hex(0xa8e07a);
inline const Color num = hex(0xffb35c);
inline const Color api = hex(0x6ec8ff);
inline const Color com = hex(0x6b7385);
}  // namespace col

// Draw text on a fixed 6px grid (narrow glyphs centered in their cell).
void mono(const std::string& s, int x, int y, Color c);
void monoChar(char ch, int x, int y, Color c);
inline int monoWidth(const std::string& s) { return (int)s.size() * CW; }

// Integer-scaled, letterboxed placement of a w*h canvas in the window
// (shrinks by a fraction only if the window is smaller than the canvas).
struct Layout { int x, y; float scale; };
Layout layout(int w, int h);
void queueCrispText(const std::string& s, float x, float y, float size, Color c, bool center = false);
void clearCrispText();
void present(const Texture2D& tex, int w, int h);
Vector2 mouse(int w, int h);

bool modDown();    // Cmd on macOS, Ctrl elsewhere (either works)
bool shiftDown();
bool altDown();
bool keyRep(int key);  // pressed or auto-repeating

}  // namespace ui
