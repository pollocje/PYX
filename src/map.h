// Map data shared by the map editor and the game runtime.
//   Brushes: axis-aligned boxes (floors, walls, platforms) with color/texture/solid.
//   Things:  typed markers (player_start, camera, coin, ...) that scripts interpret.
#pragma once
#include "boxgrid.h"
#include "raylib.h"
#include <string>
#include <vector>

class Renderer;

struct Brush {
    Vector3 min{0, 0, 0};
    Vector3 size{1, 1, 1};
    unsigned color = 0xffffff;
    std::string tex = "checker";  // texture name, "" = none
    bool solid = true;
    float mass = 0;  // > 0 = a physics object in the game
    // Game only: a physics brush that's now a moving body (or gone).
    bool live = false, hidden = false;
    Matrix xf{};  // moves the mesh from where it was built to where the body is
    Vector3 max() const { return {min.x + size.x, min.y + size.y, min.z + size.z}; }
};

struct Thing {
    std::string type = "thing";
    std::string name;
    Vector3 pos{0, 0, 0};
    float yaw = 0, pitch = 0;  // degrees; yaw 0 faces -Z (forward), 90 faces +X
};

struct World {
    unsigned sky = 0x1c2238;  // also the fog color
    float fogNear = 8, fogFar = 30;
    float ambient = 0.35f;
    float lightYaw = 30, lightPitch = -60;
};

// Direction for a yaw/pitch pair in degrees (yaw 0 = -Z, yaw 90 = +X, positive pitch = up).
Vector3 yawPitchDir(float yawDeg, float pitchDeg);

class Map {
public:
    World world;
    std::vector<Brush> brushes;
    std::vector<Thing> things;

    bool load(const std::string& path);  // false if missing (map is reset to defaults)
    bool save(const std::string& path) const;
    void reset();

    void markDirty() { meshesDirty = true; grid.dirty = true; }
    void applyWorld(Renderer& r) const;
    void draw(Renderer& r);  // applies world settings + queues all brushes
    void unloadMeshes();

    // Collision helpers (solid brushes only).
    bool floorAt(float x, float z, float y, float* out) const;  // highest top at/below y+step
    bool blocked(float x, float y, float z, float radius, float height) const;

private:
    std::vector<Mesh> meshes;
    mutable BoxGrid grid;  // brushes by where they are, for the collision helpers
    void gridBrushes() const;
    bool meshesDirty = true;
    void rebuild();
};
