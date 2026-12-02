// In-engine Python code editor.
#pragma once
#include "raylib.h"
#include <string>
#include <vector>

struct TextPos {
    int line = 0, col = 0;
    bool operator==(const TextPos& o) const { return line == o.line && col == o.col; }
    bool operator!=(const TextPos& o) const { return !(*this == o); }
    bool operator<(const TextPos& o) const { return line < o.line || (line == o.line && col < o.col); }
};

class CodeEditor {
public:
    bool load(const std::string& path);
    bool save();
    void reloadFromDisk();  // keeps cursor where possible
    std::string text() const;

    void update(Rectangle area, bool active);
    void draw(Rectangle area);

    void setError(int line0, const std::string& msg);  // line0 is 0-based, -1 = unknown
    void setStatus(const std::string& msg);
    bool dirty() const { return dirty_; }
    const std::string& path() const { return path_; }

private:
    struct Snap {
        std::vector<std::string> lines;
        TextPos cur, anchor;
    };

    std::string path_;
    std::vector<std::string> lines{""};
    TextPos cur, anchor;   // anchor != cur means a selection
    int prefCol = 0;       // column remembered for up/down movement
    int scrollY = 0, scrollX = 0;
    bool dirty_ = false;
    bool wantVisible = false;
    bool dragging = false;
    double lastClick = 0;
    TextPos lastClickPos;
    double blinkStart = 0;

    std::vector<Snap> undoStack, redoStack;
    int lastKind = 0;
    double lastEditTime = 0;

    int errorLine = -1;
    std::string status;
    bool statusIsError = false;
    double statusTime = 0;

    // geometry (computed from the area each frame)
    int textX = 0, textY = 0, rows = 1, cols = 1;
    void computeLayout(Rectangle area);

    void setText(const std::string& s);
    TextPos clamp(TextPos p) const;
    bool hasSel() const { return cur != anchor; }
    void selRange(TextPos& a, TextPos& b) const;
    std::string getRange(TextPos a, TextPos b) const;
    void eraseRange(TextPos a, TextPos b);
    void deleteSel();
    void insert(const std::string& s);
    void snapshot(int kind);  // kind 1 = typing, 3 = deleting (merged), 2 = other
    void undo();
    void redo();
    void moveTo(TextPos p, bool shift, bool keepPref = false);
    TextPos wordLeft(TextPos p) const;
    TextPos wordRight(TextPos p) const;
    TextPos posFromMouse(Vector2 m) const;
    void indentLines(bool dedent);
    void toggleComment();
    void ensureVisible();
    void edited();
};
