// Small rigid-body engine: tumbling boxes, balls and upright characters against box-shaped map brushes.
// Sequential impulses with warm starting, fixed 120 Hz steps, sleeping.
#pragma once
#include "raylib.h"
#include "boxgrid.h"
#include <cstdint>
#include <string>
#include <unordered_map>
#include <vector>

namespace phys {

enum Kind { BOX, BALL, CHAR };

struct Hit { int other; float speed; };  // other = body id, 0 = the map

struct Body {
    bool used = false;
    int id = 0;
    Kind kind = BOX;
    Vector3 half{0.5f, 0.5f, 0.5f};  // box half size; ball/char: x = radius, y = half height
    Vector3 pos{0, 0, 0}, vel{0, 0, 0}, w{0, 0, 0};
    Quaternion q{0, 0, 0, 1};
    float mass = 1, im = 1;  // im 0 = only moves when told to
    Vector3 ii{0, 0, 0};     // inverse inertia (local diagonal)
    float bounce = 0.2f, friction = 0.6f;
    bool asleep = false, ground = false, following = false;
    int nocollide = 0;  // bodies sharing a nonzero tag pass through each other (the parts of one ragdoll)
    float still = 0;  // seconds without moving
    std::vector<Hit> hits;
    // looks (used by draw_bodies)
    Color color = WHITE;
    std::string tex, model;
    int brush = -1;  // map brush this came from
    bool off = false;  // a wall that has been taken away (map_show)

    Matrix rotation() const;
    Matrix transform() const;
};

struct RayHit { int id = 0; float dist = 0; Vector3 point{}, normal{}; };

class World {
public:
    static constexpr int MAX = 512;
    float gravity = 20;

    void clear();
    void addStatic(Vector3 min, Vector3 max, int brush = -1);
    void setBrushOff(int brush, bool off);  // turns the walls made from a map brush off and on
    int spawn(Kind k, Vector3 pos, Vector3 half, float mass);  // returns an id, 0 if full
    Body* get(int id);
    void remove(int id);
    const std::vector<Body>& bodies() const { return bs; }
    int count() const;

    void wake(Body& b);
    void teleport(Body& b, Vector3 p);       // also wakes whatever was resting on it
    void follow(Body& b, Vector3 p);         // move there over the next frame, pushing things
    void impulse(Body& b, Vector3 j, Vector3 at);
    void explode(Vector3 p, float radius, float power);
    bool raycast(Vector3 o, Vector3 dir, float dist, int skip, RayHit& out) const;

    int joint(int a, int b, Vector3 p);  // pins two bodies together at p (b = 0 pins to the world)
    void unjoint(int id);

    void update(float dt);  // call once per frame
    void step(float dt);

private:
    struct Point { Vector3 p; float pen; float jn = 0, j1 = 0, j2 = 0, mn, m1, m2, bias; Vector3 ra, rb; };
    struct Manifold {
        Body *a, *b;  // b may be a static
        Vector3 n, t1, t2;  // n points from a to b
        int count = 0;
        Point pts[8];
    };
    struct Joint { int id, a, b; Vector3 la, lb, acc{0, 0, 0}; Vector3 ra, rb, bias; float k[9]; };
    struct Aabb { Vector3 lo, hi; };

    std::vector<Body> bs, statics;
    mutable BoxGrid staticGrid;
    void gridStatics() const;
    std::vector<Joint> joints;
    std::unordered_map<uint64_t, Manifold> prev, cur;
    float acc = 0, lastDt = 1.0f / 60;
    int gen = 0, nextJoint = 1;

    static Aabb bounds(const Body& b);
    void collide(Body& a, Body& b, int ia, int ib);
    void addManifold(Body& a, Body& b, Vector3 n, const Vector3* pts, const float* pens, int count, uint64_t key);
    void prepare(Manifold& m, float dt);
    void wakeNear(const Body& b);
};

}  // namespace phys
