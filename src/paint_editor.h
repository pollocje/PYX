// Texture painter: pixel-art editor for the PNGs in the cart's textures/ folder.
#pragma once
#include "raylib.h"
#include "widgets.h"
#include <string>
#include <vector>

class Renderer;

class PaintEditor {
public:
    void init(Renderer* r);
    void unload();  // free the preview texture (before switching carts)
    bool save();
    bool dirty() const { return dirty_; }
    void open(const std::string& name);  // for --paint <name> screenshots

    void prerender();            // 3D preview; call outside any texture mode
    void frame(Rectangle area);  // input + drawing, call inside the editor canvas

private:
    enum Tool { PEN, ERASE, FILL, LINE, RECT, PICK, TOOL_COUNT };
    struct Snap {
        int w, h;
        std::vector<Color> px;
    };

    Renderer* R = nullptr;
    Widgets ui;
    std::vector<std::string> names;
    std::string name, nameEdit;
    int w = 32, h = 32;
    std::vector<Color> px;
    bool dirty_ = false;
    Tool tool = PEN;
    Color color{200, 74, 58, 255};
    float fr = 200, fg = 74, fb = 58;  // RGB fields
    bool showGrid = true, mirror = false, tileView = false;
    int newSize = 32;

    // stroke state
    bool painting = false;
    int lastX = -1, lastY = -1;
    int startX = 0, startY = 0, curX = 0, curY = 0;
    bool shapeDrag = false;

    std::vector<Snap> undoStack, redoStack;
    Texture2D preview{};
    bool previewDirty = true;
    float spin = 0;

    std::string status;
    double statusTime = 0;
    Rectangle area{}, canvasR{}, sideR{};
    int scale = 8;
    Vector2 m{};

    void refreshNames();
    void switchTo(const std::string& n);
    void newTexture();
    void commitRename();
    void setStatus(const std::string& s);
    void pushUndo();
    void undo();
    void redo();
    void changed();
    void setColor(Color c);

    Color get(int x, int y) const { return px[y * w + x]; }
    void put(int x, int y, Color c);
    void plot(int x, int y, Color c);  // put + mirror
    void line(int x0, int y0, int x1, int y1, Color c);
    void rect(int x0, int y0, int x1, int y1, Color c);
    void fill(int x, int y, Color c);
    bool cellAt(Vector2 p, int& x, int& y) const;

    void handleKeys();
    void toolbar();
    void canvas();
    void sidePanel();
};
