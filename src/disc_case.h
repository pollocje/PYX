// The disc case: your games as CDs in a round zip-up wallet. Flip through the sleeves and pull one out.
#pragma once
#include "particles.h"
#include "raylib.h"
#include <string>
#include <vector>

class Renderer;

class DiscCase {
public:
    enum Result { NONE, CLOSE, PLAY, EDIT };

    // Discs are the folders next to the current one; opens at `current`.
    void open(Renderer* r, const std::vector<std::string>& names, const std::string& current);
    Result frame();  // input + queues and renders the whole screen into the renderer's output
    const std::string& chosen() const { return picked; }
    void unload();
    void debugState(const std::string& s);  // "open", "browse", "flip", "held", "play" for --discs screenshots

private:
    enum State { OPENING, BROWSE, LIFT, HELD, BACK, INSERT, CLOSING, MOVE };
    struct Disc { std::string folder, title, creator; bool highscore = false; bool simple = false; Texture2D tex{}; };

    Renderer* R = nullptr;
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
    float pageAngle(int face) const;
    Matrix pageMatrix(int face, float up, float out, float z) const;
    Matrix slotMatrix(int slot) const;
    int slotUnder(Vector2 m) const;
    void browseInput();
    void drawScene();
    void drawDisc(int i, Matrix m, float shine);
    void drawHud();
};
