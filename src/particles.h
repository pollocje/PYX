// PYX particle effects: adjustable recipes stored as particles/<name>.txt, plus the system that runs them.
#pragma once
#include "raylib.h"
#include <functional>
#include <memory>
#include <string>
#include <vector>

class Renderer;

enum FxShape { FX_SQUARE, FX_ROUND, FX_SPARK, FX_CUBE, FX_SHAPE_COUNT };
inline const char* FX_SHAPE_NAMES[FX_SHAPE_COUNT] = {"square", "round", "spark", "cube"};

struct EffectDef {
    float count = 16;    // particles per burst()
    float rate = 30;     // particles per second with emit()
    float life = 0.6f;   // seconds
    float vary = 0.3f;   // 0..1 randomness of life, speed and size
    float speed = 3;     // units per second
    float cone = 40;     // degrees around the aim direction (180 = every direction)
    float aim = 90;      // 90 = up, 0 = forward, -90 = down
    float drag = 0;      // how quickly they slow down
    float gravity = 6;   // pulls down (negative floats up)
    float area = 0.1f;   // radius of the flat disc they start in
    float spin = 0;      // degrees per second
    bool collide = false;  // hit the map's floors
    float bounce = 0.4f;   // 0..1
    float size = 0.2f, sizeEnd = 0.05f;
    int shape = FX_SQUARE;
    bool glow = false;  // additive light
    bool fade = true;   // dissolve over the second half of life
    unsigned color[3] = {0xffffff, 0xffd040, 0xc84a3a};  // start, middle, end
    std::string tex;

    bool load(const std::string& path);
    bool save(const std::string& path) const;
    void clamp();
};

struct FxPreset { const char* name; EffectDef def; };
const std::vector<FxPreset>& fxPresets();
std::string fxPath(const std::string& name);  // "particles/<name>.txt"

class ParticleSystem {
public:
    static constexpr size_t MAX = 1024;
    using Floor = std::function<bool(float x, float z, float y, float* out)>;
    void spawn(const std::shared_ptr<const EffectDef>& def, int n, Vector3 pos, float scale = 1, float yaw = 0);
    // Spawns rate * dt particles (call every frame).
    void stream(const std::shared_ptr<const EffectDef>& def, float dt, Vector3 pos, float scale = 1, float yaw = 0);
    void update(float dt, const Floor& floor);
    void draw(Renderer& r) const;
    void clear() { ps.clear(); }
    size_t alive() const { return ps.size(); }

private:
    struct P {
        std::shared_ptr<const EffectDef> def;
        Vector3 pos, vel;
        float age, life, scale, rot, spin;
    };
    std::vector<P> ps;
};
