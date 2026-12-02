#include "sound_editor.h"
#include "audio.h"
#include "ui.h"
#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdio>

using namespace ui;

namespace {
constexpr int TOOLBAR_H = 16;
constexpr int KEYS_W = 22;
constexpr int PANEL_H = 116;  // least room the synth controls need
constexpr int LOW_PITCH = 24, HIGH_PITCH = 96;  // C1 .. C7

bool isBlack(int pitch) {
    int k = ((pitch % 12) + 12) % 12;
    return k == 1 || k == 3 || k == 6 || k == 8 || k == 10;
}

std::string cleanName(const std::string& s) {
    std::string out;
    for (char c : s)
        if (std::isalnum((unsigned char)c) || c == '_' || c == '-') out += c;
    return out;
}
}  // namespace

// ---------- setup ----------
void SoundEditor::init() {
    ui.onBegin = [this](const void* key) { pushUndo(key); };
    ui.onChange = [this]() { changed(); };
    refreshNames();
    if (!names.empty()) {
        switchTo(names[0]);
    } else {
        name = nameEdit = "sound1";  // unsaved until the first edit + save
        snd = SoundDef{};
    }
}

void SoundEditor::refreshNames() {
    names.clear();
    if (!DirectoryExists("sounds")) return;
    FilePathList files = LoadDirectoryFiles("sounds");
    for (unsigned i = 0; i < files.count; i++)
        if (IsFileExtension(files.paths[i], ".txt")) names.push_back(GetFileNameWithoutExt(files.paths[i]));
    UnloadDirectoryFiles(files);
    std::sort(names.begin(), names.end());
}

void SoundEditor::open(const std::string& n) { switchTo(n); }

void SoundEditor::switchTo(const std::string& n) {
    stopPlayback();
    if (dirty_) save();
    name = nameEdit = n;
    snd.load(soundPath(n));
    selNote = -1;
    dirty_ = false;
    undoStack.clear();
    redoStack.clear();
    ui.unfocus();
    scrollToNotes();
}

// Scroll so the notes are in view.
void SoundEditor::scrollToNotes() {
    if (!snd.notes.empty()) {
        int hi = 0;
        for (const Note& note : snd.notes) hi = std::max(hi, note.pitch);
        topPitch = std::clamp(hi + 4, LOW_PITCH + rows - 1, HIGH_PITCH);
    }
}

void SoundEditor::newSound() {
    stopPlayback();
    if (dirty_) save();
    int i = 1;
    while (FileExists(soundPath("sound" + std::to_string(i)).c_str())) i++;
    name = nameEdit = "sound" + std::to_string(i);
    snd = SoundDef{};
    selNote = -1;
    undoStack.clear();
    redoStack.clear();
    save();
    refreshNames();
}

void SoundEditor::commitRename() {
    std::string clean = cleanName(nameEdit);
    if (clean.empty() || clean == name) { nameEdit = name; return; }
    if (FileExists(soundPath(clean).c_str())) {
        setStatus("a sound named '" + clean + "' already exists");
        nameEdit = name;
        return;
    }
    std::string old = soundPath(name);
    name = nameEdit = clean;
    save();
    if (FileExists(old.c_str())) std::remove(old.c_str());
    refreshNames();
    setStatus("renamed - in Python: sfx(\"" + name + "\")");
}

bool SoundEditor::save() {
    if (!snd.save(soundPath(name))) { setStatus("could not save " + soundPath(name)); return false; }
    dirty_ = false;
    setStatus("saved " + soundPath(name));
    return true;
}

void SoundEditor::changed() {
    dirty_ = true;
    rerender = true;
}

void SoundEditor::setStatus(const std::string& s) {
    status = s;
    statusTime = GetTime();
}

void SoundEditor::pushUndo(const void* key) {
    double now = GetTime();
    if (key && key == lastUndoKey && now - lastUndoTime < 0.6) { lastUndoTime = now; return; }
    undoStack.push_back(snd);
    if (undoStack.size() > 200) undoStack.erase(undoStack.begin());
    redoStack.clear();
    lastUndoKey = key;
    lastUndoTime = now;
}

void SoundEditor::undo() {
    if (undoStack.empty()) return;
    redoStack.push_back(snd);
    snd = undoStack.back();
    undoStack.pop_back();
    selNote = -1;
    lastUndoKey = nullptr;
    changed();
}

void SoundEditor::redo() {
    if (redoStack.empty()) return;
    undoStack.push_back(snd);
    snd = redoStack.back();
    redoStack.pop_back();
    selNote = -1;
    lastUndoKey = nullptr;
    changed();
}

// ---------- playback ----------
void SoundEditor::stopPlayback() {
    if (playId) audio::stop(playId);
    playId = 0;
}

void SoundEditor::togglePlay() {
    if (playId && audio::isPlaying(playId)) { stopPlayback(); return; }
    auto buf = std::make_shared<const std::vector<float>>(snd.render(loop));
    playId = audio::play(buf, loop);
    rerender = false;
}

void SoundEditor::preview(int pitch) {
    if (pitch == lastPreview) return;
    lastPreview = pitch;
    auto buf = std::make_shared<const std::vector<float>>(snd.renderSingle(pitch, std::min(0.25f, snd.stepSeconds() * 2)));
    audio::play(buf, false);
}

// ---------- grid helpers ----------
int SoundEditor::pitchAt(float y) const { return topPitch - (int)std::floor((y - gridR.y) / rowH); }
int SoundEditor::stepAt(float x) const { return (int)std::floor((x - gridR.x) / cellW); }

int SoundEditor::hitNote(int step, int pitch) const {
    for (int i = (int)snd.notes.size() - 1; i >= 0; i--) {
        const Note& n = snd.notes[i];
        if (n.pitch == pitch && step >= n.step && step < n.step + n.len) return i;
    }
    return -1;
}

// ---------- frame ----------
void SoundEditor::frame(Rectangle a) {
    area = a;
    m = mouse(EDIT_W, EDIT_H);
    cellW = std::max(4, (int)(a.width - KEYS_W - 4) / std::max(1, snd.steps));
    // 1X: 38 rows, scrollable. 2X: every pitch fits at once, in taller rows.
    const int newRows = resScale() > 1 ? HIGH_PITCH - LOW_PITCH + 1 : 38;
    rowH = resScale() > 1 ? ((int)a.height - TOOLBAR_H - PANEL_H) / newRows : 6;
    const bool shrunk = newRows < rows;
    rows = newRows;
    if (shrunk) scrollToNotes();  // back from 2X, where there was no scroll position to keep
    const int gridH = rows * rowH;
    topPitch = std::clamp(topPitch, LOW_PITCH + rows - 1, HIGH_PITCH);
    keysR = {a.x, a.y + TOOLBAR_H, (float)KEYS_W, (float)(rows * rowH)};
    gridR = {a.x + KEYS_W, a.y + TOOLBAR_H, (float)(cellW * snd.steps), (float)(rows * rowH)};
    panelR = {a.x, a.y + TOOLBAR_H + gridH, a.width, a.height - TOOLBAR_H - gridH};
    if (selNote >= (int)snd.notes.size()) selNote = -1;
    if (ui.focused() != &nameEdit) nameEdit = name;
    if (playId && !audio::isPlaying(playId)) playId = 0;

    ui.begin(m, drag != D_NONE);
    DrawRectangleRec(a, col::bg);
    handleKeys();
    grid();
    toolbar();
    panel();
    ui.end();

    // after an edit, update what's playing (once the mouse is released)
    if (rerender && drag == D_NONE && !ui.busy()) {
        rerender = false;
        if (playId) {
            double pos = audio::position(playId);
            audio::stop(playId);
            auto buf = std::make_shared<const std::vector<float>>(snd.render(loop));
            playId = audio::play(buf, loop, false, 1.0f, std::max(0.0, pos));
        }
    }
}

void SoundEditor::handleKeys() {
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
    if (IsKeyPressed(KEY_SPACE)) togglePlay();
    if (IsKeyPressed(KEY_L)) loop = !loop;
    if ((IsKeyPressed(KEY_DELETE) || IsKeyPressed(KEY_BACKSPACE)) && selNote >= 0) {
        pushUndo();
        snd.notes.erase(snd.notes.begin() + selNote);
        selNote = -1;
        changed();
    }
    if (selNote >= 0) {
        Note& n = snd.notes[selNote];
        int dp = (keyRep(KEY_UP) ? 1 : 0) - (keyRep(KEY_DOWN) ? 1 : 0);
        int ds = (keyRep(KEY_RIGHT) ? 1 : 0) - (keyRep(KEY_LEFT) ? 1 : 0);
        if (shiftDown()) dp *= 12;  // octave
        if (dp || ds) {
            pushUndo(&selNote);
            n.pitch = std::clamp(n.pitch + dp, LOW_PITCH, HIGH_PITCH);
            n.step = std::clamp(n.step + ds, 0, snd.steps - 1);
            if (dp) { lastPreview = -1; preview(n.pitch); }
            changed();
        }
    }
}

void SoundEditor::toolbar() {
    int x = (int)area.x, y = (int)area.y;
    DrawRectangle(x, y, (int)area.width, TOOLBAR_H, col::panel);
    DrawRectangle(x, y + TOOLBAR_H - 1, (int)area.width, 1, col::line);
    int idx = (int)(std::find(names.begin(), names.end(), name) - names.begin());
    int n = (int)names.size();
    if (ui.button("<", x + 3, y + 2, false, 11) && n > 0) switchTo(names[(idx - 1 + n) % n]);
    ui.textField(nameEdit, x + 16, y + 2, 78);
    if (ui.button(">", x + 96, y + 2, false, 11) && n > 0) switchTo(names[(idx + 1) % n]);
    if (dirty_) mono("*", x + 108, y + 3, col::accent);
    if (ui.button("NEW", x + 116, y + 2)) newSound();
    bool playing = playId != 0;
    if (ui.button(playing ? "STOP" : "PLAY", x + 156, y + 2, playing, 34)) togglePlay();
    if (ui.button("LOOP", x + 192, y + 2, loop)) loop = !loop;
    bool showStatus = !status.empty() && GetTime() - statusTime < 3.0;
    std::string right = showStatus ? status : "SPACE play  L loop";
    if ((int)right.size() > 26) right = right.substr(0, 25) + ".";
    mono(right, (int)(area.x + area.width) - monoWidth(right) - 4, y + 4, showStatus ? col::green : col::faint);
}

void SoundEditor::grid() {
    DrawRectangleRec({area.x, gridR.y, area.width, gridR.height}, hex(0x121319));

    // scroll pitches
    if (CheckCollisionPointRec(m, {area.x, gridR.y, area.width, gridR.height})) {
        float wheel = GetMouseWheelMove();
        if (wheel != 0) topPitch = std::clamp(topPitch + (wheel > 0 ? 3 : -3), LOW_PITCH + rows - 1, HIGH_PITCH);
    }

    // rows + keyboard
    for (int r = 0; r < rows; r++) {
        int p = topPitch - r;
        int y = (int)gridR.y + r * rowH;
        bool black = isBlack(p);
        DrawRectangle((int)gridR.x, y, (int)gridR.width, rowH, black ? hex(0x16171e) : hex(0x1d1f27));
        if (p % 12 == 0) DrawRectangle((int)gridR.x, y + rowH - 1, (int)gridR.width, 1, hex(0x30333f));
        DrawRectangle((int)keysR.x, y, KEYS_W - 1, rowH - (black ? 1 : 0), black ? hex(0x2a2d3a) : hex(0xc0cbdc));
        if (p % 12 == 0) mono(noteName(p), (int)keysR.x + 1, y - 2, hex(0x3a4466));
    }
    // step lines (brighter every beat and bar)
    for (int s = 0; s <= snd.steps; s++) {
        int x = (int)gridR.x + s * cellW;
        Color c = s % 16 == 0 ? hex(0x4a4f5e) : s % 4 == 0 ? hex(0x34374a) : hex(0x23252f);
        DrawRectangle(x, (int)gridR.y, 1, (int)gridR.height, c);
    }

    // notes
    for (size_t i = 0; i < snd.notes.size(); i++) {
        const Note& n = snd.notes[i];
        int r = topPitch - n.pitch;
        if (r < 0 || r >= rows) continue;
        Rectangle nr{gridR.x + n.step * cellW + 1, gridR.y + r * rowH, (float)(n.len * cellW - 1), (float)rowH - 1};
        bool s = (int)i == selNote;
        DrawRectangleRec(nr, s ? hex(0xffe58a) : col::accent);
        DrawRectangle((int)(nr.x + nr.width) - 2, (int)nr.y, 2, (int)nr.height, s ? col::text : hex(0xc89a20));
    }

    // playhead
    if (playId) {
        double pos = audio::position(playId);
        if (pos >= 0) {
            float step = (float)(pos / snd.stepSeconds());
            if (step <= snd.steps) DrawRectangle((int)(gridR.x + step * cellW), (int)gridR.y, 1, (int)gridR.height, col::red);
        }
    }

    // ---- mouse ----
    bool inGrid = CheckCollisionPointRec(m, gridR) && !ui.typing();
    int step = stepAt(m.x), pitch = pitchAt(m.y);
    if (inGrid && drag == D_NONE) {
        int hit = hitNote(step, pitch);
        if (IsMouseButtonPressed(MOUSE_BUTTON_RIGHT) && hit >= 0) {
            pushUndo();
            snd.notes.erase(snd.notes.begin() + hit);
            selNote = -1;
            changed();
        } else if (IsMouseButtonPressed(MOUSE_BUTTON_LEFT)) {
            pushUndo();
            lastPreview = -1;
            if (hit >= 0) {
                selNote = hit;
                const Note& n = snd.notes[hit];
                float endX = gridR.x + (n.step + n.len) * cellW;
                if (m.x > endX - 4) {
                    drag = D_RESIZE;
                } else {
                    drag = D_MOVE;
                    grabOffset = step - n.step;
                }
                preview(n.pitch);
            } else {
                snd.notes.push_back({step, pitch, 1});
                selNote = (int)snd.notes.size() - 1;
                drag = D_CREATE;
                preview(pitch);
                changed();
            }
        }
    }
    if (drag != D_NONE && selNote >= 0) {
        Note& n = snd.notes[selNote];
        if (drag == D_CREATE || drag == D_RESIZE) {
            int len = std::clamp(step - n.step + 1, 1, snd.steps - n.step);
            if (len != n.len) { n.len = len; changed(); }
        } else if (drag == D_MOVE) {
            int ns = std::clamp(step - grabOffset, 0, snd.steps - n.len);
            int np = std::clamp(pitch, LOW_PITCH, HIGH_PITCH);
            if (ns != n.step || np != n.pitch) {
                if (np != n.pitch) preview(np);
                n.step = ns;
                n.pitch = np;
                changed();
            }
        }
        if (!IsMouseButtonDown(MOUSE_BUTTON_LEFT)) { drag = D_NONE; lastPreview = -1; }
    }
    // click the keyboard to hear a pitch
    if (CheckCollisionPointRec(m, keysR) && IsMouseButtonDown(MOUSE_BUTTON_LEFT) && drag == D_NONE) preview(pitch);
    if (!IsMouseButtonDown(MOUSE_BUTTON_LEFT) && drag == D_NONE) lastPreview = -1;

    // hover readout
    if (inGrid) {
        std::string info = noteName(pitch) + "  step " + std::to_string(step + 1);
        DrawRectangle((int)(gridR.x + gridR.width) - monoWidth(info) - 6, (int)gridR.y + 1, monoWidth(info) + 4, 10,
                      Color{0, 0, 0, 160});
        mono(info, (int)(gridR.x + gridR.width) - monoWidth(info) - 4, (int)gridR.y + 1, col::dim);
    }
}

void SoundEditor::panel() {
    DrawRectangleRec(panelR, col::panel);
    DrawRectangle((int)panelR.x, (int)panelR.y, (int)panelR.width, 1, col::line);
    int x = (int)panelR.x + 6, y = (int)panelR.y + 6;
    const int RH = 15;

    mono("WAVE", x, y + 1, col::accent);
    const char* labels[W_COUNT] = {"SQR", "PULSE", "TRI", "SAW", "SINE", "NOISE"};
    int bx = x + 34;
    for (int i = 0; i < W_COUNT; i++) {
        int w = monoWidth(labels[i]) + 8;
        if (ui.button(labels[i], bx, y, snd.wave == i, w) && snd.wave != i) {
            pushUndo();
            snd.wave = i;
            changed();
            lastPreview = -1;
            preview(selNote >= 0 ? snd.notes[selNote].pitch : 60);
        }
        bx += w + 2;
    }
    y += RH + 2;

    // envelope
    mono("ENVELOPE", x, y + 1, col::accent);
    y += 12;
    ui.numField("ATK", snd.attack, 0.01f, x, y, 34);
    ui.numField("DEC", snd.decay, 0.01f, x + 64, y, 34);
    ui.numField("SUS", snd.sustain, 0.05f, x + 128, y, 34);
    ui.numField("REL", snd.release, 0.01f, x + 192, y, 34);
    snd.attack = std::clamp(snd.attack, 0.0f, 2.0f);
    snd.decay = std::clamp(snd.decay, 0.0f, 2.0f);
    snd.sustain = std::clamp(snd.sustain, 0.0f, 1.0f);
    snd.release = std::clamp(snd.release, 0.0f, 3.0f);
    y += RH;
    ui.numField("VIBRATO", snd.vibrato, 0.05f, x, y, 34);
    ui.numField("BRIGHT", snd.cutoff, 0.05f, x + 92, y, 34);
    ui.numField("VOL", snd.vol, 0.05f, x + 178, y, 34);
    snd.vol = std::clamp(snd.vol, 0.0f, 1.0f);
    snd.vibrato = std::clamp(snd.vibrato, 0.0f, 1.0f);
    snd.cutoff = std::clamp(snd.cutoff, 0.0f, 1.0f);
    y += RH + 2;

    // pattern
    mono("PATTERN", x, y + 1, col::accent);
    float steps = (float)snd.steps;
    if (ui.numField("STEPS", steps, 1, x + 54, y, 30)) {
        snd.steps = std::clamp((int)steps, 1, 64);
        for (Note& n : snd.notes) n.len = std::max(1, std::min(n.len, snd.steps - n.step));
        snd.notes.erase(std::remove_if(snd.notes.begin(), snd.notes.end(),
                                       [&](const Note& n) { return n.step >= snd.steps; }),
                        snd.notes.end());
        selNote = -1;
    }
    ui.numField("BPM", snd.bpm, 5, x + 128, y, 34);
    snd.bpm = std::clamp(snd.bpm, 20.0f, 600.0f);
    char len[32];
    std::snprintf(len, sizeof len, "%.2fs", snd.steps * snd.stepSeconds());
    mono(len, x + 192, y + 1, col::dim);

    // envelope picture
    Rectangle er{panelR.x + panelR.width - 118, panelR.y + 24, 110, 44};
    DrawRectangleRec(er, hex(0x111218));
    float total = snd.attack + snd.decay + 0.3f + snd.release;
    auto ex = [&](float t) { return er.x + 2 + t / total * (er.width - 4); };
    auto ey = [&](float lvl) { return er.y + er.height - 3 - lvl * (er.height - 6); };
    Vector2 p0{ex(0), ey(0)}, p1{ex(snd.attack), ey(1)}, p2{ex(snd.attack + snd.decay), ey(snd.sustain)};
    Vector2 p3{ex(snd.attack + snd.decay + 0.3f), ey(snd.sustain)}, p4{ex(total), ey(0)};
    DrawLineV(p0, p1, col::green);
    DrawLineV(p1, p2, col::green);
    DrawLineV(p2, p3, col::green);
    DrawLineV(p3, p4, col::green);
    mono("A D  S  R", (int)er.x + 2, (int)(er.y + er.height) + 2, col::faint);

    // help
    int hy = (int)(panelR.y + panelR.height) - 13;
    mono("click add  drag length/move  right-click delete", x, hy - 11, col::faint);
    mono("in Python: sfx(\"" + name + "\")  music(\"" + name + "\")", x, hy, col::faint);
}
