// Map editor: draw box brushes on a grid, place things, fly around a live PSX preview.
#pragma once
#include "map.h"
#include "raylib.h"
#include <string>
#include <vector>

class Renderer;

class MapEditor {
public:
    void init(Renderer* r, const std::string& path);
    bool save();
    bool dirty() const { return dirty_; }

    void prerender();            // renders the 3D view; call outside any texture mode
    void frame(Rectangle area);  // input + drawing, call inside the editor canvas
    void debugView3D() { view3D = true; }  // for --map3d screenshots
    void unload() { map.unloadMeshes(); }  // free GPU meshes before switching carts

private:
    enum Tool { SELECT, BRUSH, THING };
    enum Drag { D_NONE, D_CREATE, D_MOVE, D_RESIZE, D_PAN, D_FIELD, D_FLY };
    enum SelKind { S_NONE, S_BRUSH, S_THING };
    struct Sel {
        SelKind kind = S_NONE;
        int idx = -1;
    };
    struct Snap {
        World w;
        std::vector<Brush> b;
        std::vector<Thing> t;
        Sel s;
    };

    Renderer* R = nullptr;
    std::string path;
    Map map;
    bool dirty_ = false;

    Tool tool = SELECT;
    bool view3D = false;
    int gridIdx = 2;
    Sel sel;
    Brush brushTemplate;
    std::string thingType = "coin";

    // top view
    float panX = 0, panZ = 0, zoom = 14;  // zoom = canvas pixels per world unit
    // 3D view
    Vector3 camPos{0, 7, -12};
    float camYaw = 0, camPitch = -25;
    bool lookThrough = false;  // preview through the selected camera thing

    // interaction
    Drag drag = D_NONE;
    Vector2 m{}, lastM{};
    Vector2 dragStart{};  // world x/z
    Vector3 origMin{}, origSize{};
    int resizeEdges = 0;
    const void* fieldId = nullptr;
    float fieldStartV = 0, fieldStartX = 0;
    std::string* textFocus = nullptr;
    int listScroll = 0;

    std::vector<Snap> undoStack, redoStack;
    const void* lastUndoKey = nullptr;
    double lastUndoTime = 0;

    std::string status;
    double statusTime = 0;
    Rectangle area{}, viewR{}, listR{}, panelR{};

    float grid() const;
    Brush* selBrush();
    Thing* selThing();
    void select(SelKind k, int idx);
    void changed();
    void pushUndo(const void* mergeKey = nullptr);
    void undo();
    void redo();
    void deleteSelection();
    void duplicateSelection();
    void focusSelection();
    void nudge(float dx, float dy, float dz);
    void setStatus(const std::string& s);
    Camera3D viewCamera() const;

    Vector2 toScreen(float x, float z) const;
    Vector2 toWorld(Vector2 s) const;
    Rectangle screenRect(float x0, float z0, float x1, float z1) const;

    void handleKeys();
    void topView();
    void view3DFrame();
    void toolbar();
    void objectList();
    void properties();

    // widgets
    bool button(const std::string& label, int x, int y, bool active = false, int w = 0);
    bool numField(const char* label, float& v, float step, int x, int y, int w = 40, bool isMap = true);
    bool swatches(unsigned& c, int x, int y, bool isMap = true);
    bool toggle(const char* label, bool& v, int x, int y);
    void textField(std::string& s, int x, int y, int w);
    bool texPicker(std::string& tex, int x, int y, bool isMap = true);
};
