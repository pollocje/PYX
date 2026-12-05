#include "map.h"
#include "raymath.h"
#include "renderer.h"
#include <algorithm>
#include <cmath>
#include <cstring>
#include <fstream>
#include <sstream>

constexpr float STEP_HEIGHT = 0.35f;  // how high you can step up without being blocked

Vector3 yawPitchDir(float yawDeg, float pitchDeg) {
    float y = yawDeg * DEG2RAD, p = pitchDeg * DEG2RAD;
    return {std::cos(p) * std::sin(y), std::sin(p), -std::cos(p) * std::cos(y)};
}

void Map::reset() {
    world = World{};
    brushes.clear();
    things.clear();
    meshesDirty = true;
    grid.dirty = true;
}

// ---------- file format (plain text, one object per line) ----------
//   pyxmap 1
//   world <sky hex> <fogNear> <fogFar> <ambient> <lightYaw> <lightPitch>
//   brush <minx> <miny> <minz> <w> <h> <d> <color hex> <tex|-> <solid 0/1> [mass, physics brushes only]
//   thing <type> <name|-> <x> <y> <z> <yaw> <pitch>
bool Map::load(const std::string& path) {
    reset();
    std::ifstream f(path, std::ios::binary);
    if (!f) return false;
    std::string line;
    while (std::getline(f, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();  // files edited on Windows
        std::istringstream ss(line);
        std::string kind;
        ss >> kind;
        if (kind == "world") {
            ss >> std::hex >> world.sky >> std::dec >> world.fogNear >> world.fogFar >> world.ambient >>
                world.lightYaw >> world.lightPitch;
        } else if (kind == "brush") {
            Brush b;
            int solid = 1;
            ss >> b.min.x >> b.min.y >> b.min.z >> b.size.x >> b.size.y >> b.size.z >> std::hex >> b.color >>
                std::dec >> b.tex >> solid;
            if (!(ss >> b.mass) || !(b.mass > 0)) b.mass = 0;
            if (b.tex == "-") b.tex.clear();
            b.solid = solid != 0;
            brushes.push_back(b);
        } else if (kind == "thing") {
            Thing t;
            ss >> t.type >> t.name >> t.pos.x >> t.pos.y >> t.pos.z >> t.yaw >> t.pitch;
            if (t.name == "-") t.name.clear();
            things.push_back(t);
        }
    }
    return true;
}

static std::string word(const std::string& s, const char* fallback) {
    std::string out;
    for (char c : s)
        if (c != ' ' && c != '\t' && c != '\n') out += c;
    return out.empty() ? fallback : out;
}

bool Map::save(const std::string& path) const {
    std::ofstream f(path, std::ios::binary);
    if (!f) return false;
    char buf[256];
    f << "pyxmap 1\n";
    std::snprintf(buf, sizeof buf, "world %06x %g %g %g %g %g\n", world.sky, world.fogNear, world.fogFar,
                  world.ambient, world.lightYaw, world.lightPitch);
    f << buf;
    for (const Brush& b : brushes) {
        std::snprintf(buf, sizeof buf, "brush %g %g %g %g %g %g %06x %s %d", b.min.x, b.min.y, b.min.z,
                      b.size.x, b.size.y, b.size.z, b.color, word(b.tex, "-").c_str(), b.solid ? 1 : 0);
        f << buf;
        if (b.mass > 0) f << " " << b.mass;
        f << "\n";
    }
    for (const Thing& t : things) {
        std::snprintf(buf, sizeof buf, "thing %s %s %g %g %g %g %g\n", word(t.type, "thing").c_str(),
                      word(t.name, "-").c_str(), t.pos.x, t.pos.y, t.pos.z, t.yaw, t.pitch);
        f << buf;
    }
    return true;
}

// ---------- rendering ----------
namespace {
struct MeshBuf {
    std::vector<float> v, n, t;
};

// One box face, subdivided into ~2-unit cells (tames PSX affine warping),
// with UVs tiling once per 2 world units. cross(U, V) must equal the normal.
void addFace(MeshBuf& mb, Vector3 o, Vector3 U, Vector3 V, Vector3 N) {
    float lu = Vector3Length(U), lv = Vector3Length(V);
    int su = std::clamp((int)std::ceil(lu / 2.0f), 1, 16);
    int sv = std::clamp((int)std::ceil(lv / 2.0f), 1, 16);
    auto vert = [&](float a, float b) {
        Vector3 p = Vector3Add(o, Vector3Add(Vector3Scale(U, a), Vector3Scale(V, b)));
        mb.v.insert(mb.v.end(), {p.x, p.y, p.z});
        mb.n.insert(mb.n.end(), {N.x, N.y, N.z});
        mb.t.insert(mb.t.end(), {a * lu / 2.0f, -b * lv / 2.0f});
    };
    for (int i = 0; i < su; i++)
        for (int j = 0; j < sv; j++) {
            float a0 = (float)i / su, a1 = (float)(i + 1) / su;
            float b0 = (float)j / sv, b1 = (float)(j + 1) / sv;
            vert(a0, b0); vert(a1, b0); vert(a1, b1);
            vert(a0, b0); vert(a1, b1); vert(a0, b1);
        }
}

Mesh buildBox(const Brush& b) {
    MeshBuf mb;
    Vector3 m = b.min, s = b.size;
    addFace(mb, {m.x + s.x, m.y, m.z + s.z}, {0, 0, -s.z}, {0, s.y, 0}, {1, 0, 0});   // +X
    addFace(mb, {m.x, m.y, m.z}, {0, 0, s.z}, {0, s.y, 0}, {-1, 0, 0});              // -X
    addFace(mb, {m.x, m.y + s.y, m.z}, {0, 0, s.z}, {s.x, 0, 0}, {0, 1, 0});         // +Y
    addFace(mb, {m.x, m.y, m.z}, {s.x, 0, 0}, {0, 0, s.z}, {0, -1, 0});              // -Y
    addFace(mb, {m.x, m.y, m.z + s.z}, {s.x, 0, 0}, {0, s.y, 0}, {0, 0, 1});         // +Z
    addFace(mb, {m.x + s.x, m.y, m.z}, {-s.x, 0, 0}, {0, s.y, 0}, {0, 0, -1});       // -Z

    Mesh mesh{};
    mesh.vertexCount = (int)mb.v.size() / 3;
    mesh.triangleCount = mesh.vertexCount / 3;
    auto copy = [](const std::vector<float>& src) {
        float* dst = (float*)MemAlloc((unsigned)(src.size() * sizeof(float)));
        std::memcpy(dst, src.data(), src.size() * sizeof(float));
        return dst;
    };
    mesh.vertices = copy(mb.v);
    mesh.normals = copy(mb.n);
    mesh.texcoords = copy(mb.t);
    UploadMesh(&mesh, false);
    return mesh;
}
}  // namespace

void Map::unloadMeshes() {
    for (Mesh& m : meshes) UnloadMesh(m);
    meshes.clear();
    meshesDirty = true;
    grid.dirty = true;
}

void Map::rebuild() {
    unloadMeshes();
    for (const Brush& b : brushes) meshes.push_back(buildBox(b));
    meshesDirty = false;
}

void Map::applyWorld(Renderer& r) const {
    Color sky{(unsigned char)(world.sky >> 16), (unsigned char)(world.sky >> 8), (unsigned char)world.sky, 255};
    r.clearColor = sky;
    r.fogColor = sky;
    r.fogNear = world.fogNear;
    r.fogFar = world.fogFar;
    r.ambient = world.ambient;
    r.lightDir = yawPitchDir(world.lightYaw, world.lightPitch);
}

void Map::draw(Renderer& r) {
    if (meshesDirty) rebuild();
    applyWorld(r);
    for (size_t i = 0; i < brushes.size(); i++) {
        const Brush& b = brushes[i];
        Color c{(unsigned char)(b.color >> 16), (unsigned char)(b.color >> 8), (unsigned char)b.color, 255};
        if (b.hidden) continue;
        if (b.live) r.mesh(&meshes[i], b.xf, c, r.texId(b.tex));
        else {
            r.mesh(&meshes[i], c, r.texId(b.tex));
            r.cullSphere(Vector3Add(b.min, Vector3Scale(b.size, 0.5f)), Vector3Length(b.size) * 0.5f);
        }
    }
}

// ---------- collision ----------
void Map::gridBrushes() const {
    if (!grid.dirty) return;
    grid.clear();
    for (size_t i = 0; i < brushes.size(); i++) {
        const Brush& b = brushes[i];
        if (!b.solid) continue;  // mass brushes are filed where they were built; once loose they're skipped
        Vector3 mx = b.max();
        grid.add((int)i, b.min.x, b.min.z, mx.x, mx.z);
    }
}

bool Map::floorAt(float x, float z, float y, float* out) const {
    gridBrushes();
    bool found = false;
    float best = -1e30f;
    grid.query(x, z, x, z, [&](int i) {
        const Brush& b = brushes[i];
        if (!b.solid || b.live || b.hidden) return;
        Vector3 mx = b.max();
        if (x < b.min.x || x > mx.x || z < b.min.z || z > mx.z) return;
        if (mx.y <= y + STEP_HEIGHT && mx.y > best) { best = mx.y; found = true; }
    });
    if (found) *out = best;
    return found;
}

bool Map::blocked(float x, float y, float z, float radius, float height) const {
    gridBrushes();
    bool hit = false;
    grid.query(x - radius, z - radius, x + radius, z + radius, [&](int i) {
        if (hit) return;
        const Brush& b = brushes[i];
        if (!b.solid || b.live || b.hidden) return;
        Vector3 mx = b.max();
        if (mx.y <= y + STEP_HEIGHT || b.min.y >= y + height) return;  // steppable or overhead
        float cx = std::clamp(x, b.min.x, mx.x), cz = std::clamp(z, b.min.z, mx.z);
        float dx = x - cx, dz = z - cz;
        if (dx * dx + dz * dz < radius * radius) hit = true;
    });
    return hit;
}
