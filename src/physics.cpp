#include "physics.h"
#include "raymath.h"
#include <algorithm>
#include <cmath>
#include <numeric>

namespace phys {
namespace {
constexpr float STEP = 1.0f / 120;
constexpr int ITERATIONS = 12;
constexpr float SLOP = 0.005f;
constexpr float SLEEP_V = 0.03f, SLEEP_W = 0.06f;  // squared speeds

float dot(Vector3 a, Vector3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
Vector3 cross(Vector3 a, Vector3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
Vector3 mul(Vector3 a, float s) { return {a.x * s, a.y * s, a.z * s}; }
Vector3 add(Vector3 a, Vector3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
Vector3 sub(Vector3 a, Vector3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
Vector3 neg(Vector3 a) { return {-a.x, -a.y, -a.z}; }
float len(Vector3 a) { return std::sqrt(dot(a, a)); }
float comp(Vector3 v, int i) { return i == 0 ? v.x : i == 1 ? v.y : v.z; }

struct Obb { Vector3 c, ax[3]; float h[3]; };
Obb obb(const Body& b) {
    Obb o;
    o.c = b.pos;
    o.ax[0] = Vector3RotateByQuaternion({1, 0, 0}, b.q);
    o.ax[1] = Vector3RotateByQuaternion({0, 1, 0}, b.q);
    o.ax[2] = Vector3RotateByQuaternion({0, 0, 1}, b.q);
    o.h[0] = b.half.x; o.h[1] = b.half.y; o.h[2] = b.half.z;
    return o;
}

// inverse inertia (world) * v
Vector3 invI(const Body& b, Vector3 v) {
    if (b.ii.x == 0 && b.ii.y == 0 && b.ii.z == 0) return {0, 0, 0};
    Vector3 l = Vector3RotateByQuaternion(v, QuaternionInvert(b.q));
    return Vector3RotateByQuaternion({l.x * b.ii.x, l.y * b.ii.y, l.z * b.ii.z}, b.q);
}

Vector3 velAt(const Body& b, Vector3 r) { return add(b.vel, cross(b.w, r)); }
void apply(Body& b, Vector3 j, Vector3 r) {
    if (b.im == 0) return;
    b.vel = add(b.vel, mul(j, b.im));
    b.w = add(b.w, invI(b, cross(r, j)));
}
float effMass(const Body& a, const Body& b, Vector3 ra, Vector3 rb, Vector3 n) {
    float k = a.im + b.im + dot(cross(invI(a, cross(ra, n)), ra), n) + dot(cross(invI(b, cross(rb, n)), rb), n);
    return k > 1e-9f ? 1 / k : 0;
}

int spheres(const Body& b, Vector3* out) {  // returns how many; radius = half.x
    if (b.kind == BALL) { out[0] = b.pos; return 1; }
    float r = b.half.x, span = std::max(0.0f, b.half.y - r);
    int n = std::clamp((int)std::ceil(span * 2 / std::max(r * 0.8f, 0.01f)) + 1, 1, 8);
    for (int i = 0; i < n; i++) out[i] = {b.pos.x, b.pos.y - span + (n > 1 ? span * 2 * i / (n - 1) : span), b.pos.z};
    return n;
}

// Sphere against a box. n points from the box to the sphere.
bool sphereBox(Vector3 c, float r, const Obb& o, Vector3& n, float& pen, Vector3& p) {
    Vector3 d = sub(c, o.c), q = o.c;
    float l[3];
    bool inside = true;
    for (int i = 0; i < 3; i++) {
        l[i] = dot(d, o.ax[i]);
        float k = std::clamp(l[i], -o.h[i], o.h[i]);
        if (k != l[i]) inside = false;
        q = add(q, mul(o.ax[i], k));
    }
    if (inside) {
        int best = 0;
        float depth = 1e30f;
        for (int i = 0; i < 3; i++)
            if (o.h[i] - std::fabs(l[i]) < depth) { depth = o.h[i] - std::fabs(l[i]); best = i; }
        n = mul(o.ax[best], l[best] < 0 ? -1.0f : 1.0f);
        pen = depth + r;
        p = c;
        return true;
    }
    Vector3 v = sub(c, q);
    float dist = len(v);
    if (dist >= r || dist < 1e-7f) return false;
    n = mul(v, 1 / dist);
    pen = r - dist;
    p = q;
    return true;
}

// Box against box: separating axis test, then face clipping or edge-edge. n points from a to b.
int boxBox(const Obb& a, const Obb& b, Vector3& n, Vector3* outP, float* outPen) {
    Vector3 d = sub(b.c, a.c);
    float R[3][3], AR[3][3];
    for (int i = 0; i < 3; i++)
        for (int j = 0; j < 3; j++) {
            R[i][j] = dot(a.ax[i], b.ax[j]);
            AR[i][j] = std::fabs(R[i][j]) + 1e-6f;
        }
    float best = 1e30f;
    int axis = -1;
    Vector3 bn{};
    for (int i = 0; i < 3; i++) {  // a's faces
        float dist = dot(d, a.ax[i]);
        float pen = a.h[i] + b.h[0] * AR[i][0] + b.h[1] * AR[i][1] + b.h[2] * AR[i][2] - std::fabs(dist);
        if (pen < 0) return 0;
        if (pen < best) { best = pen; axis = i; bn = mul(a.ax[i], dist < 0 ? -1.0f : 1.0f); }
    }
    for (int i = 0; i < 3; i++) {  // b's faces
        float dist = dot(d, b.ax[i]);
        float pen = b.h[i] + a.h[0] * AR[0][i] + a.h[1] * AR[1][i] + a.h[2] * AR[2][i] - std::fabs(dist);
        if (pen < 0) return 0;
        if (pen < best * 0.98f - 0.002f) { best = pen; axis = 3 + i; bn = mul(b.ax[i], dist < 0 ? -1.0f : 1.0f); }
    }
    for (int i = 0; i < 3; i++)  // edge pairs
        for (int j = 0; j < 3; j++) {
            Vector3 x = cross(a.ax[i], b.ax[j]);
            float l = len(x);
            if (l < 0.05f) continue;  // nearly parallel: the faces cover it
            x = mul(x, 1 / l);
            float ra = 0, rb = 0;
            for (int k = 0; k < 3; k++) {
                ra += a.h[k] * std::fabs(dot(a.ax[k], x));
                rb += b.h[k] * std::fabs(dot(b.ax[k], x));
            }
            float dist = dot(d, x), pen = ra + rb - std::fabs(dist);
            if (pen < 0) return 0;
            if (pen < best * 0.95f - 0.005f) { best = pen; axis = 6 + i * 3 + j; bn = mul(x, dist < 0 ? -1.0f : 1.0f); }
        }
    n = bn;

    if (axis >= 6) {
        int i = (axis - 6) / 3, j = (axis - 6) % 3;
        Vector3 pa = a.c, pb = b.c;
        for (int k = 0; k < 3; k++) {
            if (k != i) pa = add(pa, mul(a.ax[k], dot(a.ax[k], n) > 0 ? a.h[k] : -a.h[k]));
            if (k != j) pb = add(pb, mul(b.ax[k], dot(b.ax[k], n) < 0 ? b.h[k] : -b.h[k]));
        }
        Vector3 w = sub(pa, pb);
        float B = dot(a.ax[i], b.ax[j]), D = dot(a.ax[i], w), E = dot(b.ax[j], w), den = 1 - B * B;
        float s = den > 1e-6f ? (B * E - D) / den : 0, t = den > 1e-6f ? (E - B * D) / den : 0;
        outP[0] = mul(add(add(pa, mul(a.ax[i], s)), add(pb, mul(b.ax[j], t))), 0.5f);
        outPen[0] = best;
        return 1;
    }

    // reference face + incident face
    bool aRef = axis < 3;
    const Obb& ref = aRef ? a : b;
    const Obb& inc = aRef ? b : a;
    int ri = axis % 3;
    Vector3 rn = aRef ? n : neg(n);  // out of the reference box
    int ii = 0;
    float most = 1e30f, sgn = 1;
    for (int k = 0; k < 3; k++) {
        float dd = dot(inc.ax[k], rn);
        if (-std::fabs(dd) < most) { most = -std::fabs(dd); ii = k; sgn = dd > 0 ? -1.0f : 1.0f; }
    }
    Vector3 ic = add(inc.c, mul(inc.ax[ii], sgn * inc.h[ii]));
    Vector3 iu = mul(inc.ax[(ii + 1) % 3], inc.h[(ii + 1) % 3]), iv = mul(inc.ax[(ii + 2) % 3], inc.h[(ii + 2) % 3]);
    Vector3 poly[16] = {add(add(ic, iu), iv), add(sub(ic, iu), iv), sub(sub(ic, iu), iv), sub(add(ic, iu), iv)};
    int np = 4;
    for (int s = 1; s <= 2; s++)
        for (float side : {-1.0f, 1.0f}) {
            Vector3 pn = mul(ref.ax[(ri + s) % 3], side);
            float off = dot(pn, ref.c) + ref.h[(ri + s) % 3];
            Vector3 out[16];
            int no = 0;
            for (int k = 0; k < np; k++) {
                Vector3 p0 = poly[k], p1 = poly[(k + 1) % np];
                float d0 = dot(pn, p0) - off, d1 = dot(pn, p1) - off;
                if (d0 <= 0 && no < 16) out[no++] = p0;
                if ((d0 < 0) != (d1 < 0) && std::fabs(d0 - d1) > 1e-9f && no < 16)
                    out[no++] = add(p0, mul(sub(p1, p0), d0 / (d0 - d1)));
            }
            np = no;
            for (int k = 0; k < np; k++) poly[k] = out[k];
        }
    float face = dot(rn, ref.c) + ref.h[ri];
    int cnt = 0;
    for (int k = 0; k < np && cnt < 8; k++) {
        float pen = face - dot(rn, poly[k]);
        if (pen < 0) continue;
        outP[cnt] = add(poly[k], mul(rn, pen * 0.5f));
        outPen[cnt++] = pen;
    }
    return cnt;
}

bool rayBox(Vector3 o, Vector3 d, const Obb& b, float maxT, float& t, Vector3& n) {
    float t0 = -1e30f, t1 = maxT;
    int face = -1;
    float s = 1;
    for (int i = 0; i < 3; i++) {
        float p = dot(sub(b.c, o), b.ax[i]), v = dot(d, b.ax[i]);
        if (std::fabs(v) < 1e-8f) {
            if (std::fabs(p) > b.h[i]) return false;
            continue;
        }
        float a = (p - b.h[i]) / v, c = (p + b.h[i]) / v, sg = -1;
        if (a > c) { std::swap(a, c); sg = 1; }
        if (a > t0) { t0 = a; face = i; s = sg; }
        t1 = std::min(t1, c);
        if (t0 > t1) return false;
    }
    if (t0 < 0 || face < 0) return false;
    t = t0;
    n = mul(b.ax[face], s);
    return true;
}

bool raySphere(Vector3 o, Vector3 d, Vector3 c, float r, float maxT, float& t) {
    Vector3 m = sub(o, c);
    float b = dot(m, d), q = dot(m, m) - r * r;
    if (q < 0 || b > 0) return false;
    float disc = b * b - q;
    if (disc < 0) return false;
    t = -b - std::sqrt(disc);
    return t >= 0 && t <= maxT;
}
}  // namespace

Matrix Body::rotation() const { return QuaternionToMatrix(q); }
Matrix Body::transform() const { return MatrixMultiply(rotation(), MatrixTranslate(pos.x, pos.y, pos.z)); }

// ---------- bodies ----------
void World::clear() {
    bs.clear();
    statics.clear();
    staticGrid.clear();
    staticGrid.dirty = true;
    joints.clear();
    prev.clear();
    cur.clear();
    acc = 0;
    gravity = 20;
    bs.reserve(MAX);  // bodies never move in memory
}

void World::gridStatics() const {
    if (!staticGrid.dirty) return;
    staticGrid.clear();
    for (size_t i = 0; i < statics.size(); i++) {
        const Body& s = statics[i];
        staticGrid.add((int)i, s.pos.x - s.half.x, s.pos.z - s.half.z, s.pos.x + s.half.x, s.pos.z + s.half.z);
    }
}

void World::setBrushOff(int brush, bool off) {
    for (Body& s : statics)
        if (s.brush == brush) s.off = off;
    if (!off) return;
    for (Body& b : bs)  // whatever was resting on it falls
        if (b.used && b.asleep) wake(b);
}

void World::addStatic(Vector3 lo, Vector3 hi, int brush) {
    Body b;
    b.used = true;
    b.brush = brush;
    staticGrid.dirty = true;
    b.pos = mul(add(lo, hi), 0.5f);
    b.half = mul(sub(hi, lo), 0.5f);
    b.mass = b.im = 0;
    b.bounce = 0;
    statics.push_back(b);
}

int World::spawn(Kind k, Vector3 pos, Vector3 half, float mass) {
    int i = 0;
    while (i < (int)bs.size() && bs[i].used) i++;
    if (i >= MAX) return 0;
    if (bs.capacity() < (size_t)MAX) bs.reserve(MAX);
    if (i == (int)bs.size()) bs.emplace_back();
    Body& b = bs[i];
    b = Body{};
    b.used = true;
    b.id = ++gen * MAX + i;
    b.kind = k;
    b.pos = pos;
    b.half = half;
    b.mass = mass;
    b.im = mass > 0 ? 1 / mass : 0;
    if (mass > 0 && k == BOX) {
        Vector3 s = mul(half, 2);
        b.ii = {12 / (mass * (s.y * s.y + s.z * s.z)), 12 / (mass * (s.x * s.x + s.z * s.z)), 12 / (mass * (s.x * s.x + s.y * s.y))};
    } else if (mass > 0 && k == BALL) {
        float v = 2.5f / (mass * half.x * half.x);
        b.ii = {v, v, v};
    }
    return b.id;
}

Body* World::get(int id) {
    if (id <= 0) return nullptr;
    size_t i = (size_t)(id % MAX);
    return i < bs.size() && bs[i].used && bs[i].id == id ? &bs[i] : nullptr;
}

int World::count() const {
    return (int)std::count_if(bs.begin(), bs.end(), [](const Body& b) { return b.used; });
}

void World::remove(int id) {
    Body* b = get(id);
    if (!b) return;
    wakeNear(*b);
    for (const Joint& j : joints) {
        if (j.a == id) if (Body* o = get(j.b)) wake(*o);
        if (j.b == id) if (Body* o = get(j.a)) wake(*o);
    }
    joints.erase(std::remove_if(joints.begin(), joints.end(), [&](const Joint& j) { return j.a == id || j.b == id; }), joints.end());
    for (auto it = prev.begin(); it != prev.end();)
        it = it->second.a == b || it->second.b == b ? prev.erase(it) : std::next(it);
    b->used = false;
}

// Waking a body wakes everything asleep that touches it or is joined to it.
void World::wake(Body& b) {
    b.still = 0;
    if (!b.asleep) return;
    b.asleep = false;
    wakeNear(b);
    for (const Joint& j : joints) {
        Body* o = j.a == b.id ? get(j.b) : j.b == b.id ? get(j.a) : nullptr;
        if (o && o->asleep) wake(*o);
    }
}

World::Aabb World::bounds(const Body& b) {
    Vector3 e{b.half.x, b.half.y, b.half.x};
    if (b.kind == BALL) e = {b.half.x, b.half.x, b.half.x};
    if (b.kind == BOX) {
        Obb o = obb(b);
        auto ext = [&](int k) { return std::fabs(comp(o.ax[0], k)) * o.h[0] + std::fabs(comp(o.ax[1], k)) * o.h[1] + std::fabs(comp(o.ax[2], k)) * o.h[2]; };
        e = {ext(0), ext(1), ext(2)};
    }
    return {sub(b.pos, e), add(b.pos, e)};
}

static bool overlap(Vector3 alo, Vector3 ahi, Vector3 blo, Vector3 bhi) {
    return alo.x <= bhi.x && ahi.x >= blo.x && alo.y <= bhi.y && ahi.y >= blo.y && alo.z <= bhi.z && ahi.z >= blo.z;
}

void World::wakeNear(const Body& b) {
    Aabb q = bounds(b);
    q.lo = sub(q.lo, {0.03f, 0.03f, 0.03f});
    q.hi = add(q.hi, {0.03f, 0.03f, 0.03f});
    for (Body& o : bs)
        if (o.used && o.asleep) {
            Aabb x = bounds(o);
            if (overlap(q.lo, q.hi, x.lo, x.hi)) wake(o);
        }
}

void World::teleport(Body& b, Vector3 p) {
    wakeNear(b);
    b.pos = p;
    wake(b);
}

void World::follow(Body& b, Vector3 p) {
    b.vel = mul(sub(p, b.pos), 1 / std::max(lastDt, 0.001f));
    b.following = true;
    wake(b);
}

void World::impulse(Body& b, Vector3 j, Vector3 at) {
    apply(b, j, sub(at, b.pos));
    wake(b);
}

void World::explode(Vector3 p, float radius, float power) {
    if (radius <= 0) return;
    for (Body& b : bs) {
        if (!b.used || b.im == 0) continue;
        Vector3 d = sub(b.pos, p);
        float l = len(d);
        if (l > radius) continue;
        Vector3 dir = l > 0.01f ? mul(d, 1 / l) : Vector3{0, 1, 0};
        dir.y += 0.4f;  // a little lift looks better than sliding along the floor
        Vector3 j = mul(dir, power * (1 - l / radius));
        // push slightly off center so boxes tumble
        impulse(b, j, add(b.pos, {b.half.x * 0.3f, -b.half.y * 0.3f, b.half.z * 0.2f}));
    }
}

bool World::raycast(Vector3 o, Vector3 dir, float dist, int skip, RayHit& out) const {
    float l = len(dir);
    if (l < 1e-6f) return false;
    dir = mul(dir, 1 / l);
    bool hit = false;
    float best = dist, t;
    Vector3 n;
    gridStatics();
    staticGrid.ray(o.x, o.z, dir.x, dir.z, best, [&](int i) {
        const Body& s = statics[i];
        if (!s.off && rayBox(o, dir, obb(s), best, t, n)) { best = t; out.id = 0; out.normal = n; hit = true; }
        return best;
    });
    for (const Body& b : bs) {
        if (!b.used || b.id == skip) continue;
        if (b.kind == BOX) {
            if (rayBox(o, dir, obb(b), best, t, n)) { best = t; out.id = b.id; out.normal = n; hit = true; }
            continue;
        }
        Vector3 c[8];
        int k = spheres(b, c);
        for (int i = 0; i < k; i++)
            if (raySphere(o, dir, c[i], b.half.x, best, t)) {
                best = t;
                out.id = b.id;
                out.normal = mul(sub(add(o, mul(dir, t)), c[i]), 1 / b.half.x);
                hit = true;
            }
    }
    out.dist = best;
    out.point = add(o, mul(dir, best));
    return hit;
}

int World::joint(int a, int b, Vector3 p) {
    Body *A = get(a), *B = get(b);
    if (!A || A == B) return 0;
    Joint j{};
    j.id = nextJoint++;
    j.a = a;
    j.b = B ? b : 0;
    j.la = Vector3RotateByQuaternion(sub(p, A->pos), QuaternionInvert(A->q));
    j.lb = B ? Vector3RotateByQuaternion(sub(p, B->pos), QuaternionInvert(B->q)) : p;
    joints.push_back(j);
    wake(*A);
    if (B) wake(*B);
    return j.id;
}

void World::unjoint(int id) {
    for (const Joint& j : joints)
        if (j.id == id) {
            if (Body* a = get(j.a)) wake(*a);
            if (Body* b = get(j.b)) wake(*b);
        }
    joints.erase(std::remove_if(joints.begin(), joints.end(), [&](const Joint& j) { return j.id == id; }), joints.end());
}

// ---------- contacts ----------
void World::addManifold(Body& a, Body& b, Vector3 n, const Vector3* pts, const float* pens, int count, uint64_t key) {
    Manifold m;
    m.a = &a;
    m.b = &b;
    m.n = n;
    m.t1 = std::fabs(n.y) > 0.7f ? cross(n, {1, 0, 0}) : cross(n, {0, 1, 0});
    m.t1 = mul(m.t1, 1 / len(m.t1));
    m.t2 = cross(n, m.t1);
    m.count = count;
    auto old = prev.find(key);
    for (int i = 0; i < count; i++) {
        Point& p = m.pts[i];
        p.p = pts[i];
        p.pen = pens[i];
        if (old == prev.end() || dot(old->second.n, n) < 0.9f) continue;
        for (int k = 0; k < old->second.count; k++) {
            Point& q = old->second.pts[k];
            Vector3 d = sub(q.p, p.p);
            if (q.jn > 0 && dot(d, d) < 0.01f) {
                p.jn = q.jn; p.j1 = q.j1; p.j2 = q.j2;
                q.jn = 0;  // used
                break;
            }
        }
    }
    cur[key] = m;
}

void World::collide(Body& a, Body& b, int ia, int ib) {
    uint64_t key = ((uint64_t)ia << 34) | ((uint64_t)ib << 8);  // low bits: sub-shape
    if (a.kind == BOX && b.kind == BOX) {
        Vector3 n, p[8];
        float pen[8];
        int c = boxBox(obb(a), obb(b), n, p, pen);
        if (c) addManifold(a, b, n, p, pen, c, key);
        return;
    }
    Vector3 sa[8], sb[8];
    int na = a.kind == BOX ? 0 : spheres(a, sa), nb = b.kind == BOX ? 0 : spheres(b, sb);
    if (na && nb) {
        for (int i = 0; i < na; i++)
            for (int j = 0; j < nb; j++) {
                Vector3 d = sub(sb[j], sa[i]);
                float l = len(d), pen = a.half.x + b.half.x - l;
                if (pen <= 0) continue;
                Vector3 n = l > 1e-5f ? mul(d, 1 / l) : Vector3{0, 1, 0};
                Vector3 p = add(sa[i], mul(n, a.half.x - pen * 0.5f));
                addManifold(a, b, n, &p, &pen, 1, key | (uint64_t)(i * 8 + j));
            }
        return;
    }
    const Obb box = obb(na ? b : a);
    const Body& s = na ? a : b;
    for (int i = 0; i < na + nb; i++) {
        Vector3 n, p;
        float pen;
        if (!sphereBox(na ? sa[i] : sb[i], s.half.x, box, n, pen, p)) continue;
        if (s.kind == CHAR && i > 0 && n.y > 0.3f && pen < s.half.x * 0.5f) continue;  // only the feet stand on things
        addManifold(a, b, na ? neg(n) : n, &p, &pen, 1, key | (uint64_t)i);
    }
}

void World::prepare(Manifold& m, float dt) {
    Body &a = *m.a, &b = *m.b;
    float e = std::max(a.bounce, b.bounce);
    for (int i = 0; i < m.count; i++) {
        Point& p = m.pts[i];
        p.ra = sub(p.p, a.pos);
        p.rb = sub(p.p, b.pos);
        p.mn = effMass(a, b, p.ra, p.rb, m.n);
        p.m1 = effMass(a, b, p.ra, p.rb, m.t1);
        p.m2 = effMass(a, b, p.ra, p.rb, m.t2);
        float vn = dot(sub(velAt(b, p.rb), velAt(a, p.ra)), m.n);
        p.bias = std::min(0.15f / dt * std::max(0.0f, p.pen - SLOP), 3.0f);
        if (vn < -1.0f) p.bias = std::max(p.bias, -e * vn);
    }
}

// ---------- stepping ----------
void World::update(float dt) {
    dt = std::clamp(dt, 0.0f, 1.0f / 15);
    for (Body& b : bs) b.hits.clear();
    if (count() == 0) { acc = 0; return; }
    lastDt = dt;
    // Whole steps only. A frame that's within 10% of a step boundary rounds, so 60 fps is always 2 steps.
    acc += dt;
    int n = std::min((int)(acc / STEP + 0.1f), 8);
    acc = std::clamp(acc - n * STEP, -STEP * 0.1f, STEP);
    float followT = n > 0 ? dt / (n * STEP) : 1;
    for (Body& b : bs)
        if (b.used && b.following) b.vel = mul(b.vel, followT);  // arrive exactly, however many steps ran
    for (int i = 0; i < n; i++) step(STEP);
    if (n > 0)
        for (Body& b : bs)
            if (b.following) { b.following = false; b.vel = {0, 0, 0}; }
}

void World::step(float dt) {
    // forces
    for (Body& b : bs) {
        if (!b.used || b.asleep) continue;
        b.ground = false;
        if (b.im == 0) continue;
        b.vel.y -= gravity * dt;
        b.vel = mul(b.vel, 1 - 0.05f * dt);
        b.w = mul(b.w, 1 - (b.kind == BALL ? 0.6f : 0.4f) * dt);
        float ws = len(b.w);
        if (ws > 40) b.w = mul(b.w, 40 / ws);
    }

    // find contacts
    gridStatics();
    cur.clear();
    std::vector<Aabb> boxes(bs.size());
    for (size_t i = 0; i < bs.size(); i++)
        if (bs[i].used) boxes[i] = bounds(bs[i]);
    static std::vector<std::pair<int, int>> jointed;
    jointed.clear();
    for (const Joint& j : joints) {
        Body *a = get(j.a), *b = get(j.b);
        if (a && b) jointed.push_back({(int)std::min(a - bs.data(), b - bs.data()), (int)std::max(a - bs.data(), b - bs.data())});
    }
    std::sort(jointed.begin(), jointed.end());
    for (size_t i = 0; i < bs.size(); i++) {
        Body& a = bs[i];
        if (!a.used) continue;
        if (!a.asleep && a.im > 0)
        {
            static std::vector<int> near;  // a wall can sit in several cells: each one once
            near.clear();
            staticGrid.query(boxes[i].lo.x, boxes[i].lo.z, boxes[i].hi.x, boxes[i].hi.z, [&](int s) {
                const Body& st = statics[s];
                if (!st.off && overlap(boxes[i].lo, boxes[i].hi, sub(st.pos, st.half), add(st.pos, st.half))) near.push_back(s);
            });
            std::sort(near.begin(), near.end());
            near.erase(std::unique(near.begin(), near.end()), near.end());
            for (int s : near) collide(a, statics[s], (int)i, MAX + s);
        }
        for (size_t k = i + 1; k < bs.size(); k++) {
            Body& b = bs[k];
            if (!b.used || (a.im == 0 && b.im == 0)) continue;
            if (a.nocollide && a.nocollide == b.nocollide) continue;
            bool activeA = !a.asleep && (a.im > 0 || dot(a.vel, a.vel) > 0), activeB = !b.asleep && (b.im > 0 || dot(b.vel, b.vel) > 0);
            if (!activeA && !activeB) continue;
            if (!overlap(boxes[i].lo, boxes[i].hi, boxes[k].lo, boxes[k].hi)) continue;
            if (!jointed.empty() && std::binary_search(jointed.begin(), jointed.end(), std::make_pair((int)i, (int)k))) continue;
            collide(a, b, (int)i, (int)k);
        }
    }

    // wake sleepers that something moving touched; note new impacts
    for (auto& [key, m] : cur) {
        Body &a = *m.a, &b = *m.b;
        auto moving = [](const Body& x) { return dot(x.vel, x.vel) > 0.15f || dot(x.w, x.w) > 0.15f; };
        if (a.asleep && moving(b)) wake(a);
        if (b.asleep && moving(a)) wake(b);
        if (prev.find(key) == prev.end()) {
            float v = 0;
            for (int i = 0; i < m.count; i++)
                v = std::max(v, -dot(sub(velAt(b, sub(m.pts[i].p, b.pos)), velAt(a, sub(m.pts[i].p, a.pos))), m.n));
            if (v > 0.6f) {
                auto note = [&](Body& x, int other) {
                    for (Hit& h : x.hits)
                        if (h.other == other) { h.speed = std::max(h.speed, v); return; }
                    if (x.hits.size() < 16) x.hits.push_back({other, v});
                };
                note(a, b.id);
                if (b.id) note(b, a.id);
            }
        }
        if (m.n.y < -0.6f) a.ground = true;  // b is underneath a
        if (m.n.y > 0.6f) b.ground = true;
    }

    // prepare (restitution uses the speeds before any impulses), then warm start
    std::vector<Manifold*> order;
    order.reserve(cur.size());
    for (auto& [key, m] : cur) order.push_back(&m);
    std::sort(order.begin(), order.end(), [](const Manifold* x, const Manifold* y) {  // lowest first: stacks settle faster
        return x->pts[0].p.y != y->pts[0].p.y ? x->pts[0].p.y < y->pts[0].p.y : x->pts[0].p.x < y->pts[0].p.x;
    });
    for (Manifold* m : order) prepare(*m, dt);
    for (Manifold* m : order)
        for (int i = 0; i < m->count; i++) {
            Point& p = m->pts[i];
            Vector3 j = add(mul(m->n, p.jn), add(mul(m->t1, p.j1), mul(m->t2, p.j2)));
            apply(*m->a, neg(j), p.ra);
            apply(*m->b, j, p.rb);
        }
    static Body ground;  // the far end of joints pinned to the world
    ground.mass = ground.im = 0;
    ground.ii = ground.vel = ground.w = {0, 0, 0};
    for (Joint& j : joints) {
        Body* A = get(j.a);
        Body* B = j.b ? get(j.b) : &ground;
        if (!A || !B) continue;
        if (A->asleep != B->asleep && B != &ground) { wake(*A); wake(*B); }
        j.ra = Vector3RotateByQuaternion(j.la, A->q);
        j.rb = j.b ? Vector3RotateByQuaternion(j.lb, B->q) : Vector3{0, 0, 0};
        Vector3 pb = j.b ? add(B->pos, j.rb) : j.lb;
        j.bias = mul(sub(pb, add(A->pos, j.ra)), 0.2f / dt);
        // K matrix columns: response at the anchor to a unit impulse
        float K[9];
        for (int c = 0; c < 3; c++) {
            Vector3 u{c == 0 ? 1.0f : 0, c == 1 ? 1.0f : 0, c == 2 ? 1.0f : 0};
            Vector3 r = add(mul(u, A->im + B->im), add(cross(invI(*A, cross(j.ra, u)), j.ra), cross(invI(*B, cross(j.rb, u)), j.rb)));
            K[c] = r.x; K[3 + c] = r.y; K[6 + c] = r.z;
        }
        float det = K[0] * (K[4] * K[8] - K[5] * K[7]) - K[1] * (K[3] * K[8] - K[5] * K[6]) + K[2] * (K[3] * K[7] - K[4] * K[6]);
        float id = std::fabs(det) > 1e-12f ? 1 / det : 0;
        const float inv[9] = {(K[4] * K[8] - K[5] * K[7]) * id, (K[2] * K[7] - K[1] * K[8]) * id, (K[1] * K[5] - K[2] * K[4]) * id,
                              (K[5] * K[6] - K[3] * K[8]) * id, (K[0] * K[8] - K[2] * K[6]) * id, (K[2] * K[3] - K[0] * K[5]) * id,
                              (K[3] * K[7] - K[4] * K[6]) * id, (K[1] * K[6] - K[0] * K[7]) * id, (K[0] * K[4] - K[1] * K[3]) * id};
        for (int k = 0; k < 9; k++) j.k[k] = inv[k];
        apply(*A, neg(j.acc), j.ra);
        apply(*B, j.acc, j.rb);
    }

    // solve
    for (int it = 0; it < ITERATIONS; it++) {
        for (Joint& j : joints) {
            Body* A = get(j.a);
            Body* B = j.b ? get(j.b) : &ground;
            if (!A || !B) continue;
            Vector3 v = add(sub(velAt(*B, j.rb), velAt(*A, j.ra)), j.bias);
            Vector3 imp{-(j.k[0] * v.x + j.k[1] * v.y + j.k[2] * v.z), -(j.k[3] * v.x + j.k[4] * v.y + j.k[5] * v.z),
                        -(j.k[6] * v.x + j.k[7] * v.y + j.k[8] * v.z)};
            j.acc = add(j.acc, imp);
            apply(*A, neg(imp), j.ra);
            apply(*B, imp, j.rb);
        }
        for (Manifold* m : order) {
            Body &a = *m->a, &b = *m->b;
            float mu = std::sqrt(a.friction * b.friction);
            if (a.kind == CHAR || b.kind == CHAR) mu = std::min(a.friction, b.friction);
            for (int i = 0; i < m->count; i++) {
                Point& p = m->pts[i];
                auto tangent = [&](Vector3 t, float mass, float& acc) {
                    float old = acc, lim = mu * p.jn;
                    acc = std::clamp(old - dot(sub(velAt(b, p.rb), velAt(a, p.ra)), t) * mass, -lim, lim);
                    Vector3 j = mul(t, acc - old);
                    apply(a, neg(j), p.ra);
                    apply(b, j, p.rb);
                };
                tangent(m->t1, p.m1, p.j1);
                tangent(m->t2, p.m2, p.j2);
                float vn = dot(sub(velAt(b, p.rb), velAt(a, p.ra)), m->n);
                float old = p.jn;
                p.jn = std::max(old + (p.bias - vn) * p.mn, 0.0f);
                Vector3 j = mul(m->n, p.jn - old);
                apply(a, neg(j), p.ra);
                apply(b, j, p.rb);
            }
        }
    }

    // move
    for (Body& b : bs) {
        if (!b.used) continue;
        if (b.asleep) {
            b.vel = b.w = {0, 0, 0};
            continue;
        }
        if (!std::isfinite(dot(b.vel, b.vel) + dot(b.w, b.w))) b.vel = b.w = {0, 0, 0};
        Vector3 move = mul(b.vel, dt);
        float dist = len(move), thin = b.kind == BOX ? std::min({b.half.x, b.half.y, b.half.z}) : b.half.x;
        if (b.im > 0 && dist > thin * 0.5f) {  // fast: don't skip through walls
            float best = 1, t;
            Vector3 n, dir = mul(move, 1 / dist);
            float reach = dist + thin * 0.5f;
            staticGrid.query(std::min(b.pos.x, b.pos.x + dir.x * reach), std::min(b.pos.z, b.pos.z + dir.z * reach),
                             std::max(b.pos.x, b.pos.x + dir.x * reach), std::max(b.pos.z, b.pos.z + dir.z * reach), [&](int i) {
                const Body& s = statics[i];
                if (!s.off && rayBox(b.pos, dir, obb(s), reach, t, n)) best = std::min(best, std::max(0.0f, t - thin * 0.5f) / dist);
            });
            move = mul(move, best);
        }
        b.pos = add(b.pos, move);
        if (b.w.x != 0 || b.w.y != 0 || b.w.z != 0) {
            Quaternion dq = QuaternionMultiply({b.w.x, b.w.y, b.w.z, 0}, b.q);
            b.q = QuaternionNormalize({b.q.x + dq.x * 0.5f * dt, b.q.y + dq.y * 0.5f * dt, b.q.z + dq.z * 0.5f * dt, b.q.w + dq.w * 0.5f * dt});
        }
        if (b.pos.y < -500) { b.vel = b.w = {0, 0, 0}; b.asleep = true; }  // fell out of the world
    }

    // sleep: a pile rests only when everything in it is still
    std::vector<int> root(bs.size());
    std::iota(root.begin(), root.end(), 0);
    auto find = [&](int x) {
        while (root[x] != x) x = root[x] = root[root[x]];
        return x;
    };
    auto link = [&](Body* a, Body* b) {
        if (a->im == 0 || b->im == 0 || a->kind == CHAR || b->kind == CHAR) return;
        root[find((int)(a - bs.data()))] = find((int)(b - bs.data()));
    };
    for (Manifold* m : order) link(m->a, m->b);
    for (const Joint& j : joints) {
        Body *a = get(j.a), *b = get(j.b);
        if (a && b) link(a, b);
    }
    std::vector<float> still(bs.size(), 1e9f);
    for (size_t i = 0; i < bs.size(); i++) {
        Body& b = bs[i];
        if (!b.used || b.im == 0 || b.kind == CHAR) continue;
        if (!b.asleep) b.still = dot(b.vel, b.vel) < SLEEP_V && dot(b.w, b.w) < SLEEP_W ? b.still + dt : 0;
        int r = find((int)i);
        still[r] = std::min(still[r], b.still);
    }
    for (size_t i = 0; i < bs.size(); i++) {
        Body& b = bs[i];
        if (!b.used || b.im == 0 || b.kind == CHAR || b.asleep) continue;
        if (still[find((int)i)] > 0.5f) { b.asleep = true; b.vel = b.w = {0, 0, 0}; }
    }
    std::swap(prev, cur);
}

}  // namespace phys
