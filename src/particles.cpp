#include "particles.h"
#include "map.h"
#include "raymath.h"
#include "renderer.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <sstream>

std::string fxPath(const std::string& name) { return "particles/" + name + ".txt"; }

namespace {
float rnd() { return (float)rand() / ((float)RAND_MAX + 1.0f); }

struct Field { const char* key; float EffectDef::*v; float lo, hi; };
const Field FIELDS[] = {
    {"count", &EffectDef::count, 1, 500},        {"rate", &EffectDef::rate, 0, 500},
    {"life", &EffectDef::life, 0.05f, 10},       {"vary", &EffectDef::vary, 0, 1},
    {"speed", &EffectDef::speed, 0, 50},         {"cone", &EffectDef::cone, 0, 180},
    {"aim", &EffectDef::aim, -90, 90},           {"drag", &EffectDef::drag, 0, 20},
    {"gravity", &EffectDef::gravity, -50, 50},   {"area", &EffectDef::area, 0, 20},
    {"spin", &EffectDef::spin, -1440, 1440},     {"bounce", &EffectDef::bounce, 0, 1},
    {"size", &EffectDef::size, 0, 5},            {"size_end", &EffectDef::sizeEnd, 0, 5},
};

EffectDef make(std::initializer_list<float> f, int shape, bool collide, bool glow, unsigned a, unsigned b, unsigned c) {
    EffectDef d;
    size_t i = 0;
    for (float v : f) d.*(FIELDS[i++].v) = v;
    d.shape = shape;
    d.collide = collide;
    d.glow = glow;
    d.color[0] = a; d.color[1] = b; d.color[2] = c;
    return d;
}

Color mixColor(unsigned a, unsigned b, float k) {
    auto ch = [&](int sh) {
        float x = (float)((a >> sh) & 255), y = (float)((b >> sh) & 255);
        return (unsigned char)(x + (y - x) * k);
    };
    return Color{ch(16), ch(8), ch(0), 255};
}
}  // namespace

// ---------- presets ----------
const std::vector<FxPreset>& fxPresets() {
    //            count rate life  vary  speed cone aim drag grav  area  spin bounce size end
    static const std::vector<FxPreset> list = {
        {"SPARK", make({20, 40, 0.5f, 0.5f, 5, 70, 90, 0, 12, 0.05f, 0, 0.5f, 0.1f, 0.04f}, FX_SPARK, true, true, 0xffffff, 0xffd040, 0xc84a3a)},
        {"COIN", make({14, 30, 0.6f, 0.3f, 3, 180, 90, 2, 0, 0.1f, 180, 0.4f, 0.16f, 0.02f}, FX_SQUARE, false, true, 0xffffff, 0xffd040, 0xe8a040)},
        {"DUST", make({10, 20, 0.5f, 0.4f, 1.6f, 80, 90, 3, -0.5f, 0.3f, 90, 0, 0.14f, 0.35f}, FX_ROUND, false, false, 0xc0cbdc, 0xb0a090, 0x8a6a4a)},
        {"SMOKE", make({16, 14, 1.6f, 0.4f, 1, 25, 90, 0.4f, -0.6f, 0.12f, 40, 0, 0.2f, 0.7f}, FX_ROUND, false, false, 0x8b9bb4, 0x5a6988, 0x3a4466)},
        {"FIRE", make({24, 50, 0.7f, 0.4f, 1.4f, 20, 90, 0, -1.5f, 0.22f, 120, 0, 0.32f, 0.05f}, FX_SQUARE, false, true, 0xffd040, 0xe8702a, 0x7a2010)},
        {"BOOM", make({60, 80, 0.8f, 0.5f, 7, 180, 90, 4, 2, 0.2f, 200, 0, 0.5f, 0.1f}, FX_ROUND, false, true, 0xffffff, 0xffa030, 0x5a2010)},
        {"BITS", make({18, 20, 1.4f, 0.4f, 5, 60, 90, 0, 14, 0.2f, 360, 0.45f, 0.18f, 0.12f}, FX_CUBE, true, false, 0xb0a090, 0x8a6a4a, 0x5a3a2a)},
        {"SNOW", make({40, 25, 3, 0.3f, 1.2f, 25, -90, 0, 0, 2, 60, 0, 0.08f, 0.08f}, FX_SQUARE, true, false, 0xffffff, 0xffffff, 0xc0cbdc)},
    };
    return list;
}

// ---------- files ----------
void EffectDef::clamp() {
    for (const Field& f : FIELDS) {
        float& v = this->*f.v;
        if (!std::isfinite(v)) v = f.lo;
        v = std::clamp(v, f.lo, f.hi);
    }
}

bool EffectDef::load(const std::string& path) {
    std::ifstream in(path);
    if (!in) return false;
    *this = EffectDef{};
    std::string line;
    while (std::getline(in, line)) {
        std::istringstream ss(line);
        std::string key;
        if (!(ss >> key) || key[0] == '#') continue;
        for (const Field& f : FIELDS)
            if (key == f.key) { float v; if (ss >> v) this->*f.v = v; }
        int b;
        if (key == "collide" && ss >> b) collide = b != 0;
        else if (key == "glow" && ss >> b) glow = b != 0;
        else if (key == "fade" && ss >> b) fade = b != 0;
        else if (key == "tex") ss >> tex;
        else if (key == "shape") {
            std::string s;
            ss >> s;
            for (int i = 0; i < FX_SHAPE_COUNT; i++) if (s == FX_SHAPE_NAMES[i]) shape = i;
        } else if (key == "colors") {
            for (unsigned& c : color) { unsigned v; if (ss >> std::hex >> v) c = v & 0xffffff; }
        }
    }
    clamp();
    return true;
}

bool EffectDef::save(const std::string& path) const {
    std::error_code ec;
    std::filesystem::create_directories("particles", ec);
    std::ofstream out(path);
    if (!out) return false;
    out << "# PYX particle effect\n";
    for (const Field& f : FIELDS) out << f.key << " " << this->*f.v << "\n";
    out << "shape " << FX_SHAPE_NAMES[shape] << "\n";
    out << "collide " << collide << "\nglow " << glow << "\nfade " << fade << "\n";
    char b[64];
    std::snprintf(b, sizeof b, "colors %06x %06x %06x\n", color[0], color[1], color[2]);
    out << b;
    if (!tex.empty()) out << "tex " << tex << "\n";
    return (bool)out;
}

// ---------- system ----------
void ParticleSystem::spawn(const std::shared_ptr<const EffectDef>& def, int n, Vector3 pos, float scale, float yaw) {
    const EffectDef& d = *def;
    // a basis around the aim direction, to pick random directions inside the cone
    Vector3 dir = yawPitchDir(yaw, d.aim);
    Vector3 ref = std::fabs(dir.y) > 0.9f ? Vector3{1, 0, 0} : Vector3{0, 1, 0};
    Vector3 u = Vector3Normalize(Vector3CrossProduct(ref, dir)), v = Vector3CrossProduct(dir, u);
    float cosMax = std::cos(d.cone * DEG2RAD);
    for (int i = 0; i < n && ps.size() < MAX; i++) {
        auto vary = [&]() { return 1 + (rnd() * 2 - 1) * d.vary; };
        float ct = 1 - rnd() * (1 - cosMax), st = std::sqrt(std::max(0.0f, 1 - ct * ct)), ph = rnd() * 2 * PI;
        Vector3 w = Vector3Add(Vector3Scale(dir, ct), Vector3Add(Vector3Scale(u, st * std::cos(ph)), Vector3Scale(v, st * std::sin(ph))));
        float ar = std::sqrt(rnd()) * d.area * scale, aa = rnd() * 2 * PI;
        P p;
        p.def = def;
        p.pos = {pos.x + std::cos(aa) * ar, pos.y, pos.z + std::sin(aa) * ar};
        p.vel = Vector3Scale(w, d.speed * scale * vary());
        p.age = 0;
        p.life = std::max(0.03f, d.life * vary());
        p.scale = scale * vary();
        p.rot = d.spin != 0 ? rnd() * 360 : 0;
        p.spin = d.spin * (rnd() < 0.5f ? -1 : 1);
        ps.push_back(p);
    }
}

void ParticleSystem::stream(const std::shared_ptr<const EffectDef>& def, float dt, Vector3 pos, float scale, float yaw) {
    spawn(def, (int)(def->rate * dt + rnd()), pos, scale, yaw);  // random rounding keeps the average exact
}

void ParticleSystem::update(float dt, const Floor& floor) {
    dt = std::min(dt, 0.1f);
    for (P& p : ps) {
        const EffectDef& d = *p.def;
        p.age += dt;
        if (p.age >= p.life) continue;
        p.vel = Vector3Scale(p.vel, std::exp(-d.drag * dt));
        p.vel.y -= d.gravity * dt;
        float prevY = p.pos.y;
        p.pos = Vector3Add(p.pos, Vector3Scale(p.vel, dt));
        p.rot += p.spin * dt;
        float fy;
        if (d.collide && p.vel.y < 0 && floor && floor(p.pos.x, p.pos.z, prevY, &fy) && fy <= prevY + 0.05f && p.pos.y < fy) {
            p.pos.y = fy + 0.005f;
            p.vel.y *= -d.bounce;
            if (p.vel.y < 0.3f) p.vel.y = 0;
            p.vel.x *= 0.7f;
            p.vel.z *= 0.7f;
            p.spin *= 0.5f;
        }
    }
    ps.erase(std::remove_if(ps.begin(), ps.end(), [](const P& p) { return p.age >= p.life; }), ps.end());
}

void ParticleSystem::draw(Renderer& r) const {
    for (const P& p : ps) {
        const EffectDef& d = *p.def;
        float k = p.age / p.life;
        Particle3D o;
        o.pos = p.pos;
        o.vel = p.vel;
        o.size = (d.size + (d.sizeEnd - d.size) * k) * p.scale;
        if (o.size <= 0) continue;
        o.rot = p.rot;
        o.shape = d.shape;
        o.glow = d.glow;
        o.tex = r.texId(d.tex);
        o.color = k < 0.5f ? mixColor(d.color[0], d.color[1], k * 2) : mixColor(d.color[1], d.color[2], k * 2 - 1);
        if (d.fade && k > 0.5f) o.color.a = (unsigned char)(255 * (1 - k) * 2);
        r.particle(o);
    }
}
