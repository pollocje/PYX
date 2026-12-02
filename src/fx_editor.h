// Particle editor: sliders for one effect with a live preview in the real PSX renderer.
#pragma once
#include "particles.h"
#include "raylib.h"
#include "widgets.h"
#include <string>
#include <vector>

class FxEditor {
public:
    void init(Renderer* r);
    bool save();
    bool dirty() const { return dirty_; }
    void open(const std::string& name);  // for --fx <name> screenshots

    void prerender();            // runs + renders the preview; call outside any texture mode
    void frame(Rectangle area);  // input + drawing, call inside the editor canvas

private:
    Renderer* R = nullptr;
    Widgets ui;
    std::vector<std::string> names;
    std::string name, nameEdit;
    EffectDef fx;
    bool dirty_ = false;

    ParticleSystem system;
    bool streaming = false;  // preview emit() instead of burst()
    float wait = 0;          // time until the next preview burst
    float yaw = 25, pitch = -14, dist = 5;
    bool orbiting = false;

    int colorIdx = 0;
    float rgb[3] = {0, 0, 0};

    std::vector<EffectDef> undoStack, redoStack;
    const void* lastUndoKey = nullptr;
    double lastUndoTime = 0;

    std::string status;
    double statusTime = 0;
    Vector2 m{}, lastM{};
    Rectangle area{}, viewR{}, listR{}, panelR{};
    int listScroll = 0;

    void refreshNames();
    void switchTo(const std::string& n);
    void newEffect();
    void commitRename();
    void changed();
    void pushUndo(const void* key = nullptr);
    void undo();
    void redo();
    void setStatus(const std::string& s);
    void syncRgb();
    void restart();
    Vector3 emitPos() const;

    void handleKeys();
    void toolbar();
    void viewport();
    void sidePanel();
    void panel();
};
