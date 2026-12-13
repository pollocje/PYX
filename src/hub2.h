// Hub 2.0: 50-Disc CD Changer carousel with live search, Classic CD Wallet switch,
// background-fade PSX disc-insert transition, and seamless live-game CRT zoom.
#pragma once
#include "disc_meta.h"
#include "raylib.h"
#include <string>
#include <vector>

class Renderer;

class Hub2 {
public:
    enum Result {
        NONE,
        PLAY_DISC,      // Seamless handoff to Mode::Game (already loaded & previewing on CRT)
        OPEN_PC,        // User pressed F7
        OPEN_CLASSIC,   // User clicked CD CASE button or pressed F8
        OPEN_EDITOR,    // User pressed Esc (when search is empty)
    };

    void open(Renderer* r, const std::vector<std::string>& discFolders, bool zoomOutFromCrt = false);
    Result frame();
    const std::string& chosen() const { return pickedFolder; }
    void unload();
    void debugState(const std::string& s);

    // Live game preview hooks for rendering the actual game onto the CRT TV during ZOOM_CRT
    bool isPreviewingGame() const { return state == ZOOM_CRT; }
    bool consumePreviewLoad() {
        bool v = needPreviewLoad;
        needPreviewLoad = false;
        return v;
    }
    void setLiveGameTexture(Texture2D tex) { liveGameTex = tex; hasLiveGameTex = (tex.id != 0); }

private:
    enum State {
        BROWSE,
        INSERT_FADE,    // Fade background (deck + other discs + HUD) to black, keeping only chosen CD
        INSERT_TURN,    // Fade PSX + CRT desk in as chosen CD glides over to open PSX lid
        INSERT_DROP,    // CD arcs onto PSX spindle & circular lid snaps shut
        ZOOM_CRT,       // Live game powers on inside CRT TV & camera zooms seamlessly to exact screen bounds
        ZOOM_OUT,       // Exiting a game: smooth zoom out from CRT back to CD Changer
    };

    struct GameItem {
        DiscMeta meta;
        Texture2D discTex{};
        Color accent{};
    };

    Renderer* R = nullptr;
    std::vector<GameItem> items;
    std::vector<int> filtered;

    Mesh boxMesh{}, quadMesh{}, crtQuadMesh{}, discMesh{}, cylMesh{};
    Texture2D woodTex{}, slateTex{}, dataTex{}, sheenTex{};
    RenderTexture2D crtBootRt{};
    Texture2D liveGameTex{};
    bool hasLiveGameTex = false;
    bool needPreviewLoad = false;
    bool made = false;

    State state = BROWSE;
    float stateT = 0.0f;
    float time = 0.0f;

    // CD Changer & live search state
    int selIdx = 0;
    float changerPos = 0.0f;
    std::string searchQuery;
    bool searchFocused = false;

    int launchItemIdx = -1;
    std::string pickedFolder;

    void makeAssets();
    void rebuildFilter(bool keepSelection = true);
    void selectIndex(int idx);
    void startLaunch(int filteredIndex);

    Camera3D browseCamera() const;
    Camera3D currentCamera() const;

    void playSfx(int kind);
    void renderCrtBootTex(float bt);

    void updateBrowseInput(Vector2 m, Result& out);
    void drawDisc3D(Texture2D labelTex, Matrix m, float shine, float alpha = 1.0f);
    void drawChanger3D(float bgAlpha, bool onlyChosen);
    void drawPsxAndCrt(float psxAlpha, float psxLidDeg, bool psxPowerOn, bool showDiscInHand,
                       Vector3 discWorldPos, float discTiltDeg, float discSpin);
    void drawHud(Vector2 m);
};
