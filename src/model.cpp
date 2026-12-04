#include "model.h"
#include "raymath.h"
#include "renderer.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <sstream>

std::string modelPath(const std::string& name) { return "models/" + name + ".txt"; }

Matrix partMatrix(const Part& p) {
    Matrix s = MatrixScale(p.size.x, p.size.y, p.size.z);
    Matrix r = MatrixRotateXYZ(Vector3Scale(p.rot, DEG2RAD));
    return MatrixMultiply(MatrixMultiply(s, r), MatrixTranslate(p.pos.x, p.pos.y, p.pos.z));
}

// ---------- animation ----------
Track* Anim::track(const std::string& group, bool create) {
    for (Track& t : tracks)
        if (t.group == group) return &t;
    if (!create) return nullptr;
    tracks.push_back({group, {}});
    return &tracks.back();
}

const Track* Anim::track(const std::string& group) const {
    for (const Track& t : tracks)
        if (t.group == group) return &t;
    return nullptr;
}

static Key lerpKey(const Key& a, const Key& b, float f) {
    Key k;
    k.rot = Vector3Lerp(a.rot, b.rot, f);
    k.offset = Vector3Lerp(a.offset, b.offset, f);
    return k;
}

// Linear blend between keys. Looping animations also blend from the last key back to the first.
Key sampleTrack(const Track& tr, float t, float length, bool loop) {
    const auto& k = tr.keys;
    if (k.empty()) return Key{};
    if (k.size() == 1) return k[0];
    if (t <= k.front().time || t >= k.back().time) {
        if (!loop) return t <= k.front().time ? k.front() : k.back();
        const Key& a = k.back();
        const Key& b = k.front();
        float span = (b.time + length) - a.time;
        float into = t >= a.time ? t - a.time : t + length - a.time;
        return span > 1e-5f ? lerpKey(a, b, std::clamp(into / span, 0.0f, 1.0f)) : a;
    }
    for (size_t i = 0; i + 1 < k.size(); i++) {
        if (t >= k[i].time && t <= k[i + 1].time) {
            float span = k[i + 1].time - k[i].time;
            return span > 1e-5f ? lerpKey(k[i], k[i + 1], (t - k[i].time) / span) : k[i];
        }
    }
    return k.back();
}

int PyxModel::groupIndex(const std::string& name) const {
    for (size_t i = 0; i < groups.size(); i++)
        if (groups[i].name == name) return (int)i;
    return -1;
}

Anim* PyxModel::anim(const std::string& name) {
    for (Anim& a : anims)
        if (a.name == name) return &a;
    return nullptr;
}
const Anim* PyxModel::anim(const std::string& name) const {
    for (const Anim& a : anims)
        if (a.name == name) return &a;
    return nullptr;
}

std::vector<Matrix> PyxModel::groupMatrices(const Anim* a, float t, const Anim* layer, float lt,
                                            const std::vector<PoseTurn>* pose) const {
    size_t n = groups.size();
    std::vector<Matrix> local(n), world(n);
    std::vector<int> state(n, 0);  // 0 = todo, 1 = in progress, 2 = done
    auto wrap = [](const Anim* an, float time) {
        if (!an || an->length <= 0) return time;
        return an->loop ? std::fmod(std::fmod(time, an->length) + an->length, an->length) : std::clamp(time, 0.0f, an->length);
    };
    float tt = wrap(a, t), ltt = wrap(layer, lt);
    for (size_t i = 0; i < n; i++) {
        const Group& g = groups[i];
        Key k;
        const Track* lay = layer ? layer->track(g.name) : nullptr;
        if (lay) k = sampleTrack(*lay, ltt, layer->length, layer->loop);
        else if (a)
            if (const Track* tr = a->track(g.name)) k = sampleTrack(*tr, tt, a->length, a->loop);
        Matrix m = MatrixTranslate(-g.pivot.x, -g.pivot.y, -g.pivot.z);
        m = MatrixMultiply(m, MatrixRotateXYZ(Vector3Scale(k.rot, DEG2RAD)));
        if (pose)
            for (const PoseTurn& pt : *pose)
                if (pt.group == (int)i) m = MatrixMultiply(m, MatrixRotateXYZ(Vector3Scale(pt.rot, DEG2RAD)));
        m = MatrixMultiply(m, MatrixTranslate(g.pivot.x + k.offset.x, g.pivot.y + k.offset.y, g.pivot.z + k.offset.z));
        local[i] = m;
    }
    // world = local * parent's world (parents resolved recursively, cycles ignored)
    auto resolve = [&](auto&& self, int i) -> Matrix {
        if (state[i] == 2) return world[i];
        if (state[i] == 1) return MatrixIdentity();  // cycle
        state[i] = 1;
        int p = groupIndex(groups[i].parent);
        world[i] = p >= 0 && p != i ? MatrixMultiply(local[i], self(self, p)) : local[i];
        state[i] = 2;
        return world[i];
    };
    for (size_t i = 0; i < n; i++) resolve(resolve, (int)i);
    return world;
}

std::vector<Matrix> PyxModel::partMatrices(const Anim* a, float t) const {
    std::vector<Matrix> gm = groupMatrices(a, t);
    std::vector<Matrix> out;
    out.reserve(parts.size());
    for (const Part& p : parts) {
        int g = groupIndex(p.group);
        out.push_back(g >= 0 ? MatrixMultiply(partMatrix(p), gm[g]) : partMatrix(p));
    }
    return out;
}

void PyxModel::draw(Renderer& r, Matrix base, Color tint, const Anim* a, float t) const {
    drawPosed(r, base, tint, groupMatrices(a, t));
}

void PyxModel::drawPosed(Renderer& r, Matrix base, Color tint, const std::vector<Matrix>& gm) const {
    for (const Part& p : parts) {
        int g = groupIndex(p.group);
        Matrix m = g >= 0 ? MatrixMultiply(partMatrix(p), gm[g]) : partMatrix(p);
        Color c{(unsigned char)(p.color >> 16), (unsigned char)(p.color >> 8), (unsigned char)p.color, 255};
        r.shape(p.shape, MatrixMultiply(m, base), ColorTint(c, tint), r.texId(p.tex));
    }
}

void PyxModel::renameGroup(const std::string& from, const std::string& to) {
    for (Group& g : groups) {
        if (g.name == from) g.name = to;
        if (g.parent == from) g.parent = to;
    }
    for (Part& p : parts)
        if (p.group == from) p.group = to;
    for (Anim& a : anims)
        for (Track& t : a.tracks)
            if (t.group == from) t.group = to;
}

// ---------- file format (plain text) ----------
//   pyxmodel 1
//   part  <shape> <x> <y> <z> <w> <h> <d> <rx> <ry> <rz> <color hex> <tex|-> <group|->
//   group <name> <pivot x> <pivot y> <pivot z> <parent|->
//   anim  <name> <length seconds> <loop 0/1>
//   key   <anim> <group> <time> <rx> <ry> <rz> <ox> <oy> <oz>
static std::string orDash(const std::string& s) { return s.empty() ? "-" : s; }
static std::string unDash(const std::string& s) { return s == "-" ? "" : s; }

bool PyxModel::load(const std::string& path) {
    parts.clear();
    groups.clear();
    anims.clear();
    std::ifstream f(path, std::ios::binary);
    if (!f) return false;
    std::string line;
    while (std::getline(f, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();  // files edited on Windows
        std::istringstream ss(line);
        std::string kind;
        ss >> kind;
        if (kind == "part") {
            Part p;
            std::string shape, tex, group;
            ss >> shape >> p.pos.x >> p.pos.y >> p.pos.z >> p.size.x >> p.size.y >> p.size.z >> p.rot.x >> p.rot.y >>
                p.rot.z >> std::hex >> p.color >> std::dec >> tex >> group;
            int s = shapeFromName(shape.c_str());
            p.shape = s < 0 ? SH_BOX : (Shape)s;
            p.tex = unDash(tex);
            p.group = unDash(group);
            parts.push_back(p);
        } else if (kind == "group") {
            Group g;
            std::string parent;
            ss >> g.name >> g.pivot.x >> g.pivot.y >> g.pivot.z >> parent;
            g.parent = unDash(parent);
            groups.push_back(g);
        } else if (kind == "anim") {
            Anim a;
            int loop = 1;
            ss >> a.name >> a.length >> loop;
            a.loop = loop != 0;
            anims.push_back(a);
        } else if (kind == "key") {
            std::string an, gr;
            Key k;
            ss >> an >> gr >> k.time >> k.rot.x >> k.rot.y >> k.rot.z >> k.offset.x >> k.offset.y >> k.offset.z;
            if (Anim* a = anim(an)) a->track(gr, true)->keys.push_back(k);
        }
    }
    for (Anim& a : anims)
        for (Track& t : a.tracks)
            std::sort(t.keys.begin(), t.keys.end(), [](const Key& x, const Key& y) { return x.time < y.time; });
    return true;
}

bool PyxModel::save(const std::string& path) const {
    std::filesystem::create_directories(std::filesystem::path(path).parent_path());
    std::ofstream f(path, std::ios::binary);
    if (!f) return false;
    f << "pyxmodel 1\n";
    char buf[320];
    for (const Part& p : parts) {
        std::snprintf(buf, sizeof buf, "part %s %g %g %g %g %g %g %g %g %g %06x %s %s\n", SHAPE_NAMES[p.shape],
                      p.pos.x, p.pos.y, p.pos.z, p.size.x, p.size.y, p.size.z, p.rot.x, p.rot.y, p.rot.z, p.color,
                      orDash(p.tex).c_str(), orDash(p.group).c_str());
        f << buf;
    }
    for (const Group& g : groups) {
        std::snprintf(buf, sizeof buf, "group %s %g %g %g %s\n", g.name.c_str(), g.pivot.x, g.pivot.y, g.pivot.z,
                      orDash(g.parent).c_str());
        f << buf;
    }
    for (const Anim& a : anims) {
        std::snprintf(buf, sizeof buf, "anim %s %g %d\n", a.name.c_str(), a.length, a.loop ? 1 : 0);
        f << buf;
        for (const Track& t : a.tracks)
            for (const Key& k : t.keys) {
                std::snprintf(buf, sizeof buf, "key %s %s %g %g %g %g %g %g %g\n", a.name.c_str(), t.group.c_str(),
                              k.time, k.rot.x, k.rot.y, k.rot.z, k.offset.x, k.offset.y, k.offset.z);
                f << buf;
            }
    }
    return true;
}
