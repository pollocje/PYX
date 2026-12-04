// PYX models: shaped, colored, textured parts, optionally grouped into
// animatable groups ("bones") with keyframed animations. Stored as models/<name>.txt.
#pragma once
#include "raylib.h"
#include "shapes.h"
#include <string>
#include <vector>

class Renderer;

struct Part {
    Shape shape = SH_BOX;
    Vector3 pos{0, 0.5f, 0};
    Vector3 size{1, 1, 1};
    Vector3 rot{0, 0, 0};  // degrees
    unsigned color = 0xc0cbdc;
    std::string tex;    // texture name, "" = none
    std::string group;  // group name, "" = not animated
};

// A group of parts that rotates around a pivot (a shoulder, a hip...).
struct Group {
    std::string name;
    Vector3 pivot{0, 0, 0};
    std::string parent;  // moves along with this group, "" = none
};

struct Key {
    float time = 0;
    Vector3 rot{0, 0, 0};     // degrees around the pivot
    Vector3 offset{0, 0, 0};  // extra movement
};

struct Track {
    std::string group;
    std::vector<Key> keys;  // sorted by time
};

struct Anim {
    std::string name;
    float length = 1;
    bool loop = true;
    std::vector<Track> tracks;
    Track* track(const std::string& group, bool create);
    const Track* track(const std::string& group) const;
};

Matrix partMatrix(const Part& p);
std::string modelPath(const std::string& name);  // "models/<name>.txt"
Key sampleTrack(const Track& tr, float t, float length, bool loop);

struct PyxModel {
    std::vector<Part> parts;
    std::vector<Group> groups;
    std::vector<Anim> anims;

    bool load(const std::string& path);
    bool save(const std::string& path) const;
    int groupIndex(const std::string& name) const;
    Anim* anim(const std::string& name);
    const Anim* anim(const std::string& name) const;

    // Extra turn for one group, on top of its animation (degrees): for aiming, looking around.
    struct PoseTurn { int group; Vector3 rot; };

    // Model-space matrix for each group (index-aligned with `groups`) at time t of `a` (nullptr = rest pose).
    // `layer` (at time `lt`) overrides `a` for the groups it has keys for: legs walk while arms aim.
    std::vector<Matrix> groupMatrices(const Anim* a, float t, const Anim* layer = nullptr, float lt = 0,
                                      const std::vector<PoseTurn>* pose = nullptr) const;
    // Model-space matrix for each part.
    std::vector<Matrix> partMatrices(const Anim* a, float t) const;
    void draw(Renderer& r, Matrix base, Color tint, const Anim* a = nullptr, float t = 0) const;
    // Draw with group matrices already worked out (from groupMatrices).
    void drawPosed(Renderer& r, Matrix base, Color tint, const std::vector<Matrix>& gm) const;
    void renameGroup(const std::string& from, const std::string& to);
};
