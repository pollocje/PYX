#include "code_editor.h"
#include "ui.h"
#include <algorithm>
#include <cctype>
#include <cmath>
#include <fstream>
#include <sstream>
#include <unordered_set>

using namespace ui;

namespace {
constexpr int STATUS_H = 13;
constexpr int GUTTER = 5 * CW;

bool isWord(char c) { return std::isalnum((unsigned char)c) || c == '_'; }

// ---------- syntax highlighting ----------
enum Tok : unsigned char { T_TEXT, T_KW, T_STR, T_COM, T_NUM, T_API };

const std::unordered_set<std::string> KEYWORDS = {
    "def", "class", "if", "elif", "else", "for", "while", "return", "import", "from", "as",
    "in", "not", "and", "or", "is", "None", "True", "False", "global", "nonlocal", "pass",
    "break", "continue", "lambda", "try", "except", "finally", "raise", "with", "yield",
    "del", "assert"};
const std::unordered_set<std::string> API = {
    "cls", "cam", "fog", "psx", "light", "cube", "sphere", "plane", "cyl", "shape", "tube", "canvas", "paint", "model", "rect", "text",
    "btn", "btnp", "t", "dt", "rnd", "_init", "_update", "_draw", "print", "range", "len",
    "str", "int", "float", "abs", "min", "max", "math", "list", "dict", "self", "map_draw",
    "map_things", "map_thing", "map_floor", "map_blocked", "cam_thing", "Thing", "anim_length", "sfx", "music", "stop_sounds", "burst", "emit", "clear_fx",
    "box_body", "ball_body", "char_body", "map_bodies", "bodies", "draw_bodies", "clear_bodies", "gravity", "joint", "unjoint", "raycast", "explode"};

// state: 0 = normal, 1 = inside """, 2 = inside '''. Returns the state at end of line.
int highlight(const std::string& s, int state, std::vector<unsigned char>& out) {
    size_t n = s.size(), i = 0;
    out.assign(n, T_TEXT);
    auto markTo = [&](size_t from, size_t to, Tok t) {
        for (size_t k = from; k < to && k < n; k++) out[k] = t;
    };
    if (state) {
        const char* close = state == 1 ? "\"\"\"" : "'''";
        size_t e = s.find(close);
        if (e == std::string::npos) { markTo(0, n, T_STR); return state; }
        markTo(0, e + 3, T_STR);
        i = e + 3;
        state = 0;
    }
    while (i < n) {
        char c = s[i];
        if (c == '#') { markTo(i, n, T_COM); break; }
        if (c == '"' || c == '\'') {
            if (s.compare(i, 3, std::string(3, c)) == 0) {
                size_t e = s.find(std::string(3, c), i + 3);
                if (e == std::string::npos) { markTo(i, n, T_STR); return c == '"' ? 1 : 2; }
                markTo(i, e + 3, T_STR);
                i = e + 3;
                continue;
            }
            size_t j = i + 1;
            while (j < n && s[j] != c) j += (s[j] == '\\') ? 2 : 1;
            markTo(i, j + 1, T_STR);
            i = j + 1;
            continue;
        }
        if (std::isdigit((unsigned char)c) && (i == 0 || !isWord(s[i - 1]))) {
            size_t j = i;
            while (j < n && (isWord(s[j]) || s[j] == '.')) j++;
            markTo(i, j, T_NUM);
            i = j;
            continue;
        }
        if (isWord(c)) {
            size_t j = i;
            while (j < n && isWord(s[j])) j++;
            std::string w = s.substr(i, j - i);
            bool attr = i > 0 && s[i - 1] == '.';
            if (KEYWORDS.count(w)) markTo(i, j, T_KW);
            else if (!attr && API.count(w)) markTo(i, j, T_API);
            i = j;
            continue;
        }
        i++;
    }
    return state;
}

Color tokColor(unsigned char t) {
    switch (t) {
        case T_KW: return col::kw;
        case T_STR: return col::str;
        case T_COM: return col::com;
        case T_NUM: return col::num;
        case T_API: return col::api;
        default: return col::text;
    }
}

int leadingSpaces(const std::string& s) {
    int k = 0;
    while (k < (int)s.size() && s[k] == ' ') k++;
    return k;
}
}  // namespace

// ---------- file I/O ----------
void CodeEditor::setText(const std::string& s) {
    lines.clear();
    std::string line;
    for (char ch : s) {
        if (ch == '\r') continue;
        if (ch == '\n') { lines.push_back(line); line.clear(); }
        else if (ch == '\t') line += "    ";
        else line += ch;
    }
    lines.push_back(line);
}

std::string CodeEditor::text() const {
    std::string out;
    for (size_t i = 0; i < lines.size(); i++) {
        out += lines[i];
        if (i + 1 < lines.size()) out += '\n';
    }
    return out;
}

bool CodeEditor::load(const std::string& path) {
    path_ = path;
    std::ifstream f(path, std::ios::binary);
    if (f) {
        std::stringstream ss;
        ss << f.rdbuf();
        setText(ss.str());
    } else {
        setText("def _init():\n    pass\n\ndef _update():\n    pass\n\ndef _draw():\n    cls(0x203040)\n");
    }
    cur = anchor = {};
    scrollX = scrollY = 0;
    undoStack.clear();
    redoStack.clear();
    dirty_ = !f;
    errorLine = -1;
    return (bool)f;
}

bool CodeEditor::save() {
    std::ofstream f(path_, std::ios::binary);
    if (!f) { setError(-1, "could not save " + path_); return false; }
    f << text();
    dirty_ = false;
    setStatus("saved " + path_);
    return true;
}

void CodeEditor::reloadFromDisk() {
    TextPos c = cur;
    int sy = scrollY;
    auto undoKeep = std::move(undoStack);
    load(path_);
    undoStack = std::move(undoKeep);
    cur = anchor = clamp(c);
    scrollY = std::min(sy, (int)lines.size() - 1);
    setStatus("reloaded from disk");
}

void CodeEditor::setError(int line0, const std::string& msg) {
    errorLine = line0;
    status = msg;
    statusIsError = true;
    statusTime = GetTime();
    if (line0 >= 0 && line0 < (int)lines.size()) {
        cur = anchor = {line0, leadingSpaces(lines[line0])};
        wantVisible = true;
    }
}

void CodeEditor::setStatus(const std::string& msg) {
    status = msg;
    statusIsError = false;
    statusTime = GetTime();
}

// ---------- editing primitives ----------
TextPos CodeEditor::clamp(TextPos p) const {
    p.line = std::max(0, std::min(p.line, (int)lines.size() - 1));
    p.col = std::max(0, std::min(p.col, (int)lines[p.line].size()));
    return p;
}

void CodeEditor::selRange(TextPos& a, TextPos& b) const {
    a = cur;
    b = anchor;
    if (b < a) std::swap(a, b);
}

std::string CodeEditor::getRange(TextPos a, TextPos b) const {
    if (a.line == b.line) return lines[a.line].substr(a.col, b.col - a.col);
    std::string out = lines[a.line].substr(a.col) + "\n";
    for (int l = a.line + 1; l < b.line; l++) out += lines[l] + "\n";
    return out + lines[b.line].substr(0, b.col);
}

void CodeEditor::eraseRange(TextPos a, TextPos b) {
    if (a.line == b.line) {
        lines[a.line].erase(a.col, b.col - a.col);
    } else {
        lines[a.line] = lines[a.line].substr(0, a.col) + lines[b.line].substr(b.col);
        lines.erase(lines.begin() + a.line + 1, lines.begin() + b.line + 1);
    }
    cur = anchor = a;
    edited();
}

void CodeEditor::deleteSel() {
    if (!hasSel()) return;
    TextPos a, b;
    selRange(a, b);
    eraseRange(a, b);
}

void CodeEditor::insert(const std::string& s) {
    deleteSel();
    std::string tail = lines[cur.line].substr(cur.col);
    lines[cur.line].erase(cur.col);
    for (char ch : s) {
        if (ch == '\n') {
            lines.insert(lines.begin() + cur.line + 1, "");
            cur.line++;
            cur.col = 0;
        } else {
            lines[cur.line].push_back(ch);
            cur.col++;
        }
    }
    lines[cur.line] += tail;
    anchor = cur;
    prefCol = cur.col;
    edited();
}

void CodeEditor::edited() {
    dirty_ = true;
    wantVisible = true;
    blinkStart = GetTime();
    if (errorLine >= 0) { errorLine = -1; status.clear(); }
}

void CodeEditor::snapshot(int kind) {
    double now = GetTime();
    if (kind != 2 && kind == lastKind && now - lastEditTime < 1.0) { lastEditTime = now; return; }
    undoStack.push_back({lines, cur, anchor});
    if (undoStack.size() > 300) undoStack.erase(undoStack.begin());
    redoStack.clear();
    lastKind = kind;
    lastEditTime = now;
}

void CodeEditor::undo() {
    if (undoStack.empty()) return;
    redoStack.push_back({lines, cur, anchor});
    Snap s = undoStack.back();
    undoStack.pop_back();
    lines = s.lines; cur = s.cur; anchor = s.anchor;
    lastKind = 0;
    edited();
}

void CodeEditor::redo() {
    if (redoStack.empty()) return;
    undoStack.push_back({lines, cur, anchor});
    Snap s = redoStack.back();
    redoStack.pop_back();
    lines = s.lines; cur = s.cur; anchor = s.anchor;
    lastKind = 0;
    edited();
}

void CodeEditor::moveTo(TextPos p, bool shift, bool keepPref) {
    cur = clamp(p);
    if (!shift) anchor = cur;
    if (!keepPref) prefCol = cur.col;
    lastKind = 0;
    wantVisible = true;
    blinkStart = GetTime();
}

TextPos CodeEditor::wordLeft(TextPos p) const {
    if (p.col == 0) return p.line > 0 ? TextPos{p.line - 1, (int)lines[p.line - 1].size()} : p;
    const std::string& s = lines[p.line];
    int c = p.col;
    while (c > 0 && !isWord(s[c - 1])) c--;
    while (c > 0 && isWord(s[c - 1])) c--;
    return {p.line, c};
}

TextPos CodeEditor::wordRight(TextPos p) const {
    const std::string& s = lines[p.line];
    if (p.col >= (int)s.size()) return p.line + 1 < (int)lines.size() ? TextPos{p.line + 1, 0} : p;
    int c = p.col;
    while (c < (int)s.size() && !isWord(s[c])) c++;
    while (c < (int)s.size() && isWord(s[c])) c++;
    return {p.line, c};
}

void CodeEditor::indentLines(bool dedent) {
    TextPos a, b;
    selRange(a, b);
    int last = (b.line > a.line && b.col == 0) ? b.line - 1 : b.line;
    for (int l = a.line; l <= last; l++) {
        if (dedent) {
            int k = std::min(4, leadingSpaces(lines[l]));
            lines[l].erase(0, k);
            if (cur.line == l) cur.col = std::max(0, cur.col - k);
            if (anchor.line == l) anchor.col = std::max(0, anchor.col - k);
        } else {
            lines[l].insert(0, "    ");
            if (cur.line == l) cur.col += 4;
            if (anchor.line == l) anchor.col += 4;
        }
    }
    edited();
}

void CodeEditor::toggleComment() {
    TextPos a, b;
    selRange(a, b);
    int last = (b.line > a.line && b.col == 0) ? b.line - 1 : b.line;
    bool allCommented = true;
    int minIndent = 1 << 30;
    for (int l = a.line; l <= last; l++) {
        const std::string& s = lines[l];
        int k = leadingSpaces(s);
        if (k == (int)s.size()) continue;  // blank
        minIndent = std::min(minIndent, k);
        if (s[k] != '#') allCommented = false;
    }
    if (minIndent == (1 << 30)) return;
    for (int l = a.line; l <= last; l++) {
        std::string& s = lines[l];
        int k = leadingSpaces(s);
        if (k == (int)s.size()) continue;
        if (allCommented) s.erase(k, s.compare(k, 2, "# ") == 0 ? 2 : 1);
        else s.insert(minIndent, "# ");
    }
    cur = clamp(cur);
    anchor = clamp(anchor);
    edited();
}

// ---------- layout / mouse ----------
void CodeEditor::computeLayout(Rectangle r) {
    textX = (int)r.x + GUTTER + 6;
    textY = (int)r.y + 3;
    rows = std::max(1, ((int)r.height - STATUS_H - 3) / LH);
    cols = std::max(1, ((int)(r.x + r.width) - textX - 3) / CW);
}

TextPos CodeEditor::posFromMouse(Vector2 m) const {
    int line = scrollY + (int)std::floor((m.y - textY) / LH);
    int c = scrollX + (int)std::lround((m.x - textX) / CW);
    return clamp({line, c});
}

void CodeEditor::ensureVisible() {
    if (cur.line < scrollY) scrollY = cur.line;
    if (cur.line >= scrollY + rows) scrollY = cur.line - rows + 1;
    if (cur.col < scrollX) scrollX = std::max(0, cur.col - 4);
    if (cur.col >= scrollX + cols) scrollX = cur.col - cols + 4;
}

// ---------- input ----------
void CodeEditor::update(Rectangle area, bool active) {
    computeLayout(area);
    if (!active) return;
    std::string typed;
    for (int c = GetCharPressed(); c; c = GetCharPressed())
        if (c >= 32 && c < 127) typed += (char)c;

    bool mod = modDown(), sh = shiftDown(), alt = altDown();

    // Mouse
    Vector2 m = mouse(EDIT_W, EDIT_H);
    bool inText = CheckCollisionPointRec(m, {area.x, area.y, area.width, area.height - STATUS_H});
    float wheel = GetMouseWheelMove();
    if (inText && wheel != 0) {
        scrollY = std::max(0, std::min((int)lines.size() - 1, scrollY - (int)(wheel * 3)));
    }
    if (inText && IsMouseButtonPressed(MOUSE_BUTTON_LEFT)) {
        TextPos p = posFromMouse(m);
        double now = GetTime();
        if (now - lastClick < 0.35 && p == lastClickPos) {
            // double click: select word
            const std::string& s = lines[p.line];
            int a = p.col, b = p.col;
            while (a > 0 && isWord(s[a - 1])) a--;
            while (b < (int)s.size() && isWord(s[b])) b++;
            anchor = {p.line, a};
            cur = {p.line, b};
            lastClick = 0;
        } else {
            moveTo(p, sh);
            dragging = true;
            lastClick = now;
            lastClickPos = p;
        }
    }
    if (dragging) {
        if (IsMouseButtonDown(MOUSE_BUTTON_LEFT)) {
            TextPos p = posFromMouse(m);
            if (p != cur) { cur = p; prefCol = cur.col; wantVisible = true; }
        } else {
            dragging = false;
        }
    }

    // Shortcuts
    if (mod) {
        if (IsKeyPressed(KEY_A)) { anchor = {0, 0}; cur = clamp({(int)lines.size() - 1, 1 << 30}); }
        if (IsKeyPressed(KEY_C) && hasSel()) { TextPos a, b; selRange(a, b); SetClipboardText(getRange(a, b).c_str()); }
        if (IsKeyPressed(KEY_X) && hasSel()) {
            TextPos a, b;
            selRange(a, b);
            SetClipboardText(getRange(a, b).c_str());
            snapshot(2);
            deleteSel();
        }
        if (keyRep(KEY_V)) {
            const char* clip = GetClipboardText();
            if (clip && *clip) {
                std::string s;
                for (const char* p = clip; *p; p++) {
                    if (*p == '\r') continue;
                    if (*p == '\t') s += "    ";
                    else if (*p == '\n' || ((unsigned char)*p >= 32 && (unsigned char)*p < 127)) s += *p;
                }
                snapshot(2);
                insert(s);
            }
        }
        if (keyRep(KEY_Z)) { sh ? redo() : undo(); }
        if (keyRep(KEY_Y)) redo();
        if (IsKeyPressed(KEY_SLASH)) { snapshot(2); toggleComment(); }
    }

    // Navigation
    if (keyRep(KEY_LEFT)) {
        if (hasSel() && !sh) { TextPos a, b; selRange(a, b); moveTo(a, false); }
        else if (mod) moveTo({cur.line, 0}, sh);
        else if (alt) moveTo(wordLeft(cur), sh);
        else if (cur.col > 0) moveTo({cur.line, cur.col - 1}, sh);
        else if (cur.line > 0) moveTo({cur.line - 1, (int)lines[cur.line - 1].size()}, sh);
    }
    if (keyRep(KEY_RIGHT)) {
        if (hasSel() && !sh) { TextPos a, b; selRange(a, b); moveTo(b, false); }
        else if (mod) moveTo({cur.line, (int)lines[cur.line].size()}, sh);
        else if (alt) moveTo(wordRight(cur), sh);
        else if (cur.col < (int)lines[cur.line].size()) moveTo({cur.line, cur.col + 1}, sh);
        else if (cur.line + 1 < (int)lines.size()) moveTo({cur.line + 1, 0}, sh);
    }
    if (keyRep(KEY_UP)) {
        if (mod) moveTo({0, 0}, sh);
        else if (cur.line > 0) moveTo({cur.line - 1, prefCol}, sh, true);
        else moveTo({0, 0}, sh);
    }
    if (keyRep(KEY_DOWN)) {
        int last = (int)lines.size() - 1;
        if (mod) moveTo({last, (int)lines[last].size()}, sh);
        else if (cur.line < last) moveTo({cur.line + 1, prefCol}, sh, true);
        else moveTo({last, (int)lines[last].size()}, sh);
    }
    if (keyRep(KEY_PAGE_UP)) moveTo({cur.line - rows, prefCol}, sh, true);
    if (keyRep(KEY_PAGE_DOWN)) moveTo({cur.line + rows, prefCol}, sh, true);
    if (keyRep(KEY_HOME)) {
        int k = leadingSpaces(lines[cur.line]);
        moveTo({cur.line, cur.col == k ? 0 : k}, sh);
    }
    if (keyRep(KEY_END)) moveTo({cur.line, (int)lines[cur.line].size()}, sh);
    if (IsKeyPressed(KEY_ESCAPE)) anchor = cur;

    // Editing
    if (!mod && !typed.empty()) { snapshot(1); insert(typed); }
    if (keyRep(KEY_ENTER) || keyRep(KEY_KP_ENTER)) {
        snapshot(2);
        deleteSel();
        const std::string& s = lines[cur.line];
        int indent = std::min(leadingSpaces(s), cur.col);
        std::string before = s.substr(0, cur.col);
        while (!before.empty() && before.back() == ' ') before.pop_back();
        if (!before.empty() && before.back() == ':') indent += 4;
        insert("\n" + std::string(indent, ' '));
    }
    if (keyRep(KEY_BACKSPACE)) {
        snapshot(3);
        if (hasSel()) deleteSel();
        else if (mod) eraseRange({cur.line, 0}, cur);
        else if (alt) eraseRange(wordLeft(cur), cur);
        else if (cur.col > 0) {
            const std::string& s = lines[cur.line];
            bool softTab = cur.col % 4 == 0 && leadingSpaces(s) >= cur.col;
            eraseRange({cur.line, softTab ? cur.col - 4 : cur.col - 1}, cur);
        } else if (cur.line > 0) {
            eraseRange({cur.line - 1, (int)lines[cur.line - 1].size()}, cur);
        }
    }
    if (keyRep(KEY_DELETE)) {
        snapshot(3);
        if (hasSel()) deleteSel();
        else if (cur.col < (int)lines[cur.line].size()) eraseRange(cur, {cur.line, cur.col + 1});
        else if (cur.line + 1 < (int)lines.size()) eraseRange(cur, {cur.line + 1, 0});
    }
    if (keyRep(KEY_TAB)) {
        snapshot(2);
        if (sh) indentLines(true);
        else if (hasSel() && cur.line != anchor.line) indentLines(false);
        else insert(std::string(4 - cur.col % 4, ' '));
    }

    if (wantVisible) { ensureVisible(); wantVisible = false; }
}

// ---------- drawing ----------
void CodeEditor::draw(Rectangle r) {
    computeLayout(r);
    DrawRectangleRec(r, col::bg);
    DrawRectangle((int)r.x, (int)r.y, GUTTER + 2, (int)r.height - STATUS_H, col::panel);

    TextPos sa, sb;
    selRange(sa, sb);
    bool sel = hasSel();

    int lastVisible = std::min((int)lines.size(), scrollY + rows);
    std::vector<unsigned char> toks;
    int state = 0;
    for (int i = 0; i < lastVisible; i++) {
        int next = highlight(lines[i], state, toks);
        if (i >= scrollY) {
            int y = textY + (i - scrollY) * LH;
            if (i == errorLine) DrawRectangle((int)r.x, y - 1, (int)r.width, LH, hex(0x5a1e2a));
            else if (i == cur.line && !sel) DrawRectangle(textX - 2, y - 1, cols * CW + 4, LH, col::line);

            if (sel && i >= sa.line && i <= sb.line) {
                int c0 = i == sa.line ? sa.col : 0;
                int c1 = i == sb.line ? sb.col : (int)lines[i].size() + 1;
                c0 = std::max(c0 - scrollX, 0);
                c1 = std::min(c1 - scrollX, cols);
                if (c1 > c0) DrawRectangle(textX + c0 * CW, y - 1, (c1 - c0) * CW, LH, col::sel);
            }

            std::string num = std::to_string(i + 1);
            mono(num, (int)r.x + GUTTER - 2 - monoWidth(num), y, i == cur.line ? col::text : col::faint);

            const std::string& s = lines[i];
            int end = std::min((int)s.size(), scrollX + cols);
            for (int c = scrollX; c < end; c++) monoChar(s[c], textX + (c - scrollX) * CW, y, tokColor(toks[c]));
        }
        state = next;
    }

    // cursor
    bool blinkOn = std::fmod(GetTime() - blinkStart, 1.0) < 0.6;
    if (blinkOn && cur.line >= scrollY && cur.line < scrollY + rows && cur.col >= scrollX && cur.col <= scrollX + cols)
        DrawRectangle(textX + (cur.col - scrollX) * CW - 1, textY + (cur.line - scrollY) * LH - 1, 1, LH, col::accent);

    // status bar
    int sy = (int)(r.y + r.height) - STATUS_H;
    DrawRectangle((int)r.x, sy, (int)r.width, STATUS_H, statusIsError && !status.empty() ? hex(0x7a2434) : col::panel);
    std::string left = path_ + (dirty_ ? "*" : "");
    std::string pos = "LN " + std::to_string(cur.line + 1) + "  COL " + std::to_string(cur.col + 1);
    bool showStatus = !status.empty() && (statusIsError || GetTime() - statusTime < 3.0);
    if (showStatus) {
        int maxChars = (int)r.width / CW - 2;
        std::string msg = status.size() > (size_t)maxChars ? status.substr(0, maxChars - 2) + ".." : status;
        mono(msg, (int)r.x + 4, sy + 2, statusIsError ? WHITE : col::green);
    } else {
        mono(left, (int)r.x + 4, sy + 2, dirty_ ? col::accent : col::dim);
        mono(pos, (int)(r.x + r.width) - monoWidth(pos) - 4, sy + 2, col::dim);
    }
}
