// Model editor: build low-poly models from shaped parts (Blockbench / Asset Forge style),
// group parts around pivots, and keyframe animations for those groups.
#pragma once
#include "model.h"
#include "raylib.h"
#include "widgets.h"
#include <string>
#include <vector>

class Renderer;

class ModelEditor {
public:
    void init(Renderer* r);
    bool save();
    bool dirty() const { return dirty_; }
    void open(const std::string& name);                         // for --model <name> screenshots
    void debugAnimate(const std::string& anim, float t, int g);  // for --anim screenshots

    void prerender();            // renders the 3D view; call outside any texture mode
    void frame(Rectangle area);  // input + drawing, call inside the editor canvas

private:
    enum Drag { D_NONE, D_ORBIT, D_PAN, D_MOVE, D_SCRUB };
    struct Snap {
        std::vector<Part> parts;
        std::vector<Group> groups;
        std::vector<Anim> anims;
        int sel, selGroup;
    };

    Renderer* R = nullptr;
    Widgets ui;
    std::vector<std::string> names;
    std::string name, nameEdit;
    PyxModel model;
    bool dirty_ = false;
    int sel = -1;  // selected part (BUILD)
    Part lastPart;
    int gridIdx = 1;

    // animation
    bool animMode = false;
    int selGroup = -1;
    int curAnim = 0;
    float animTime = 0;
    bool playing = false;
    std::string animNameEdit, groupNameEdit;
    Key editKey;

    Vector3 target{0, 0.75f, 0};
    float yaw = 200, pitch = -20, dist = 5;

    Drag drag = D_NONE;
    Vector2 m{}, lastM{}, startM{};
    Vector3 startPos{}, startHit{};
    bool hasStartHit = false;
    int listScroll = 0;
    Rectangle timelineR{};

    std::vector<Snap> undoStack, redoStack;
    const void* lastUndoKey = nullptr;
    double lastUndoTime = 0;

    std::string status;
    double statusTime = 0;
    Rectangle area{}, viewR{}, listR{}, panelR{};

    float grid() const;
    Camera3D camera() const;
    Ray mouseRay() const;
    Anim* anim();
    std::vector<Matrix> posedParts() const;
    int pickPart(const std::vector<Matrix>& mats) const;
    void refreshNames();
    void switchTo(const std::string& n);
    void newModel();
    void commitRename();
    void commitAnimRename();
    void commitGroupRename();
    void changed();
    void pushUndo(const void* key = nullptr);
    void restore(const Snap& s);
    Snap snap() const;
    void undo();
    void redo();
    void addPart(Shape s);
    void deleteSel();
    void duplicateSel(bool mirror);
    void nudge(float dx, float dy, float dz);
    void frameModel();
    void setStatus(const std::string& s);
    void newGroupFromPart();
    void newAnim();
    Key currentKey() const;
    void setKey(const Key& k);
    bool keyAtTime() const;
    void deleteKeyAtTime();

    void handleKeys();
    void viewport();
    void toolbar();
    void sidePanel();
    void properties();
    void animProperties();
};
