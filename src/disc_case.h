// The disc case: your games as CDs in a round zip-up wallet. Flip through the sleeves and pull one out.
#pragma once
#include "particles.h"
#include "raylib.h"
#include <functional>
#include <string>
#include <vector>

class Renderer;

class DiscCase {
public:
    enum Result { NONE, CLOSE, PLAY, EDIT };

    // Discs are the folders next to the current one; opens at `current`.
    // With a backdrop (the hub's desk, drawn in the case's coordinates) the case opens straight away,
    // with no fade: the hub has already moved its camera to where this one starts.
    void open(Renderer* r, const std::vector<std::string>& names, const std::string& current,
              std::function<void()> backdrop = nullptr);
    Result frame();  // input + queues and renders the whole screen into the renderer's output
    const std::string& chosen() const { return picked; }
    void unload();
    void debugState(const std::string& s);  // "open", "browse", "flip", "held", "play" for --discs screenshots

    // The closed case, for the hub to line its zoom up with: the camera the case opens from,
    // and the height of the closed lid's top for that many discs.
    static Camera3D closedCamera();
    static float closedTop(int discCount);

private:
    enum State { OPENING, BROWSE, LIFT, HELD, BACK, INSERT, CLOSING, MOVE };
    struct Disc {
        std::string folder, title, creator, created;
        bool highscore = false;
        bool simple = false;
        bool isNew = false;
        Texture2D tex{}, spine{};
    };

    Renderer* R = nullptr;
    std::function<void()> backdrop;  // set: drawn instead of the case's own table
    std::vector<Disc> discs;
    std::string current, picked;
    Mesh discMesh{}, leafMesh{}, shellMesh{}, stitchMesh{};
    Texture2D leafTex{}, coverTex{}, sheenTex{}, dataTex{}, tableTex{}, filmTex{};
    bool made = false;

    State state = OPENING;
    float time = 0;           // in this state
    int spreads = 1, spread = 0, side = 0, row = 0;  // side: left/right page; row: top/bottom pocket
    std::vector<float> angle;  // each leaf: 0 = lying right, PI = turned left
    float lid = 0;             // 0 closed, PI open
    std::vector<float> lift;   // how far each disc peeks out of its sleeve
    float spin = 0;
    int held = -1;
    bool toEdit = false;
    Result after = NONE;

    bool pressing = false, dragging = false;
    float pressX = 0;
    int dragLeaf = -1;
    Vector2 lastMouse{};

    ParticleSystem sparkle;

    // moving a disc to another pocket: it hovers over where it would go and the others shift along
    std::vector<Disc> before;  // the order when the move started (ESC puts it back)
    Vector3 movePos{};         // where the hovering disc is drawn (glides after the pocket it's over)
    void moveTo(int slot);
    void moveInput();
    void endMove(bool keep);
    Matrix liftedMatrix(int slot, float l) const;

    void makeAssets();
    void makeLabel(Disc& d);
    // A face is one side of a page (face 0 is inside the lid, the last inside the base); each holds two discs.
    int faces() const { return spreads * 2; }
    int slots() const { return faces() * 2; }
    int slotAt(int s) const { return (spread * 2 + s) * 2 + row; }
    bool hasDisc(int slot) const { return slot >= 0 && slot < (int)discs.size(); }
    void turn(int dir, bool keepSide);
    void pick(int slot);
    void set(State s) { state = s; time = 0; }
    void sound(int kind);
    Camera3D camera() const;
    static Camera3D cameraAt(float k);  // k: 0 closed .. 1 open
    static int spreadsFor(int discCount) { return discCount + 3 > 12 ? (discCount + 3) / 4 : 3; }
    float pageAngle(int face) const;
    Matrix pageMatrix(int face, float up, float out, float z) const;
    Matrix slotMatrix(int slot) const;
    int slotUnder(Vector2 m) const;
    void browseInput();
    void drawScene();
    void drawDisc(int i, Matrix m, float shine);
    void drawHud();

    // ---- the rack ("list view"): every disc in a jewel case, lying flat in a tall rack, spines out.
    // Hover pokes one out; choosing it slides it out, turns it to face you and opens it, disc in the tray.
    bool rack = false;
    float liftFreeze = -1;         // testing (--discs rack-lift:0.5): stop the take-out at this moment
    // The rack is A to Z by title, whatever order the case is in: rackOrder[slot] is a disc (an index into
    // discs), rackPos[disc] its slot. rackSel is a slot.
    std::vector<int> rackOrder, rackPos, rackFiltered;
    std::string searchQuery;
    bool searchFocused = false;
    void sortRack();
    void rebuildRackFilter();
    int rackSel = 0;               // the slot you're on
    float rackCam = 0, rackAim = 0;  // camera height, and where it's heading
    std::vector<float> poke;       // how far each case sticks out
    Mesh boxMesh{};
    Texture2D woodTex{}, wallTex{};
    void setView(bool toRack);
    void makeSpine(Disc& d);
    Camera3D rackCamera() const;
    Matrix rackMatrix(int i) const;    // a case in the rack (case space: cover faces +z, spine on the left)
    Matrix presentMatrix() const;      // a case held up in front of you
    Matrix heldCaseMatrix(float t) const;  // between the two: t 0 = in the rack, 1 = in front of you
    int caseUnder(Vector2 m) const;    // the slot under the mouse, or -1
    void rackInput();
    void drawRackScene();
    void drawCase(int i, Matrix m, float lidOpen, bool disc);
    void box(Matrix m, Vector3 size, Vector3 at, Color c, Texture2D* t = nullptr, bool glow = false);
    void rackHud();
};
