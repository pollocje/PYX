// PSX-style renderer: low-res target, vertex snapping, affine textures,
// gouraud lighting, distance fog, dithering + 15-bit color.
#pragma once
#include "raylib.h"
#include "shapes.h"
#include <string>
#include <unordered_map>
#include <vector>

constexpr int SCREEN_W = 320;
constexpr int SCREEN_H = 240;

enum class Prim { Cube, Sphere, Plane, Cylinder };

struct Draw3D {
    Mesh* mesh = nullptr;      // primitive mesh, or...
    Model* model = nullptr;    // ...a loaded model
    Matrix transform;
    Color color;
    int tex = 0;               // 0 = none, 1 = checker, 2+ = disc textures
    bool glow = false;         // additive; queue these after the solid things behind them
    bool hasCustom = false;    // use `custom` instead of `tex` (texture painter preview)
    Texture2D custom{};
    Vector2 uvScale{1, 1};
    bool cull = false;         // skip it when this bounding sphere is off screen or past the fog
    Vector3 center{};
    float radius = 0;
    bool unlit = false;        // ignores the light: full brightness (lamps, neon)
};

// One particle for this frame (see particles.h for shapes).
struct Particle3D {
    Vector3 pos{}, vel{};
    float size = 0.1f, rot = 0;  // rot in degrees
    Color color = WHITE;         // alpha = dithered see-through
    int shape = 0, tex = 0;
    bool glow = false;
};

struct Draw2D {
    enum Kind { Rect, Text, Image, Circ, Line, Tri } kind;
    int x, y, w, h;
    Color color;
    std::string text;
    int tex = 0;
    Rectangle src{};
    float f[6]{};        // Circ: x, y, r  Line: x1, y1, x2, y2, thick  Tri: three corners
    bool small = false;  // Text: the tiny 3x5 capitals instead of ProggyClean  // Image: the part of the texture to draw (w or h < 0 flips it)
    int scale = 1;       // Text: integer pixel scale (1 = normal, 2 = 2x retro title)
};

class Renderer {
public:
    void init();
    void shutdown();
    void setResolution(int w, int h);
    int width() const { return target.texture.width ? target.texture.width : SCREEN_W; }
    int height() const { return target.texture.height ? target.texture.height : SCREEN_H; }

    // Frame state set by scripts
    Color clearColor{0, 0, 0, 255};
    Camera3D camera{};
    Color fogColor{0, 0, 0, 255};
    float fogNear = 10.0f, fogFar = 40.0f;
    // Gradient sky (sky() in a script, set each frame): a dome behind everything, from `top` overhead
    // to `horizon` (match the fog to it), warmed toward `glow` on the sun's side, with an optional sun.
    struct Sky {
        bool on = false;
        Color top{}, horizon{}, glow{}, sun{};
        float sunYaw = 0, sunH = 5, sunR = 0;  // degrees; sunR 0 = no disc
    } sky;
    void drawSky();
    bool unlitNow = false;  // unlit() in a script: what's queued from now on ignores the light
    float warp = 1.0f, wobble = 1.0f;  // PSX texture warping and vertex wobble (0 = off), set by psx()
    Vector3 lightDir{-0.4f, -1.0f, -0.3f};
    float ambient = 0.35f;

    // Command submission (called from script bindings)
    // uvTile: world units per texture repeat on planes (2 = the usual tiling)
    void prim(Prim p, Vector3 pos, Vector3 size, Vector3 rotDeg, Color c, int tex, float uvTile = 2);
    void mesh(Mesh* m, Color c, int tex);
    // Gives the last queued draw a bounding sphere, so flush() can skip it when it can't be seen.
    void cullSphere(Vector3 center, float radius);  // world-space mesh (e.g. map brushes)
    void mesh(Mesh* m, Matrix transform, Color c, int tex);
    void meshTex(Mesh* m, Matrix transform, Color c, Texture2D t, bool glow = false);  // any texture
    void shape(int s, Matrix transform, Color c, int tex);  // model part
    // primitive drawn with a texture that isn't in the disc yet (painter preview)
    void primCustom(Prim p, Vector3 pos, Vector3 size, Vector3 rotDeg, Color c, Texture2D t);
    void model(const std::string& path, Vector3 pos, float scale, float rotY, Color c);
    void particle(const Particle3D& p) { qfx.push_back(p); }
    void rect(int x, int y, int w, int h, Color c);
    void image(int tex, Rectangle src, int x, int y, int w, int h, Color c);  // part of a texture, on screen
    void text(const std::string& s, int x, int y, Color c, bool small = false, int scale = 1);
    void circ(float x, float y, float r, Color c);
    void line(float x1, float y1, float x2, float y2, float thick, Color c);
    void tri(float x1, float y1, float x2, float y2, float x3, float y3, Color c);

    // Moves everything queued since mark() by `m` (applied after each draw's own transform),
    // e.g. to draw one scene's props inside another scene's coordinates.
    size_t mark() const { return q3d.size(); }
    void transformSince(size_t from, Matrix m);

    void resetFrameState();
    // Executes queued commands into the low-res target.
    void flush();
    const Texture2D& output() const { return target.texture; }
    RenderTexture2D& rt() { return target; }  // for editor overlays drawn after flush()

    // Textures: id 0 = none, 1 = built-in "checker", 2+ = PNGs in the disc's textures/ folder.
    void loadTextures();
    int texId(const std::string& name) const;
    const std::vector<std::string>& texNames() const { return names; }  // index = id - 1
    Texture2D textureFor(int id) const;

    // Canvases: textures a game paints while it runs (canvas() / paint() in scripts). They live
    // among the disc's textures, so tex="name" and image("name", ...) use them, and are gone
    // when the game restarts.
    int canvas(const std::string& name, int w, int h, Color fill);  // makes or clears one; its texture id
    bool paint(const std::string& name, float x, float y, float r, Color c);  // a dot; false = no such canvas
    void uploadCanvases();  // sends painted canvases to the GPU (flush() does this)

private:
    struct Canvas { int id = 0; Image img{}; bool dirty = false; };
    std::unordered_map<std::string, Canvas> canvases;
    RenderTexture2D target{};
    Shader shader{};
    Material material{};
    Texture2D checker{};
    std::vector<Texture2D> textures;  // [0] = checker
    std::vector<std::string> names;
    Mesh meshes[4]{};
    Mesh planeFine{};  // a much more finely cut plane for big ones (affine warping grows with triangle size)
    Mesh shapeMeshes[SH_COUNT]{};
    std::unordered_map<std::string, Model> models;
    std::vector<Draw3D> q3d;
    std::vector<Draw2D> q2d;
    std::vector<Particle3D> qfx;
    Mesh fxMesh{};  // refilled for every batch of particles
    void drawParticles();
    int locResolution, locLightDir, locAmbient, locViewPos, locFogColor, locFogNear, locFogFar, locUvScale, locGlow, locWarp, locWobble;
};
