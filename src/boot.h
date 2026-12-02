// The startup screen shown when a disc is loaded: a spinning disc slows down and
// turns out to be an eye, which blinks once as the name appears.
#pragma once
#include "raylib.h"
#include <vector>

class Renderer;

class BootScreen {
public:
    enum Result { RUNNING, DONE, CANCEL };
    void start(Renderer* r);
    Result frame();  // any key skips, Esc cancels
    void unload();
    void debugTime(float t) { time = t; }

    // The emblem as flat 2D shapes (wallet cover).
    static void drawEmblem2D(Vector2 center, float radius);

private:
    struct Piece { Mesh mesh{}; Vector2 center{}; };
    Renderer* R = nullptr;
    bool made = false;
    float time = 0;
    int voice = -1;
    Piece letters[4];  // P is two pieces
    Mesh disc{};       // rebuilt every frame
    Mesh quad{};
    Texture2D shade{}, halo{};
    void makeAssets();
    void buildDisc(float spin, float slit, float lid);
    void drawScene();
};
