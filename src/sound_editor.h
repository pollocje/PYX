// Sound editor: piano-roll note grid + simple synth controls.
#pragma once
#include "raylib.h"
#include "sound.h"
#include "widgets.h"
#include <string>
#include <vector>

class SoundEditor {
public:
    void init();
    bool save();
    bool dirty() const { return dirty_; }
    void open(const std::string& name);  // for --sound <name> screenshots
    void stopPlayback();

    void frame(Rectangle area);  // input + drawing, call inside the editor canvas

private:
    enum Drag { D_NONE, D_CREATE, D_RESIZE, D_MOVE };

    Widgets ui;
    std::vector<std::string> names;
    std::string name, nameEdit;
    SoundDef snd;
    bool dirty_ = false;
    bool loop = false;
    int playId = 0;
    bool rerender = false;
    int topPitch = 79;  // highest visible row
    int selNote = -1;
    int lastPreview = -1;

    Drag drag = D_NONE;
    int grabOffset = 0;
    Vector2 m{};

    std::vector<SoundDef> undoStack, redoStack;
    const void* lastUndoKey = nullptr;
    double lastUndoTime = 0;

    std::string status;
    double statusTime = 0;
    Rectangle area{}, gridR{}, keysR{}, panelR{};
    int cellW = 8, rowH = 6, rows = 38;

    void refreshNames();
    void switchTo(const std::string& n);
    void newSound();
    void commitRename();
    void changed();
    void pushUndo(const void* key = nullptr);
    void undo();
    void redo();
    void setStatus(const std::string& s);
    void togglePlay();
    void scrollToNotes();
    void preview(int pitch);
    int hitNote(int step, int pitch) const;
    int pitchAt(float y) const;
    int stepAt(float x) const;

    void handleKeys();
    void toolbar();
    void grid();
    void panel();
};
