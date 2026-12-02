#include "shapes.h"
#include "raymath.h"
#include <cmath>
#include <cstring>
#include <utility>
#include <vector>

namespace {
// Collects flat-shaded triangles. Every shape is convex, so each triangle is
// automatically wound to face away from a point inside the shape.
struct Builder {
    std::vector<float> v, n, t;
    Vector3 inside{0, 0, 0};

    void tri(Vector3 a, Vector3 b, Vector3 c, Vector2 ta, Vector2 tb, Vector2 tc) {
        Vector3 cr = Vector3CrossProduct(Vector3Subtract(b, a), Vector3Subtract(c, a));
        if (Vector3Length(cr) < 1e-6f) return;  // degenerate (e.g. at a sphere pole)
        Vector3 nrm = Vector3Normalize(cr);
        Vector3 cen = Vector3Scale(Vector3Add(Vector3Add(a, b), c), 1.0f / 3.0f);
        if (Vector3DotProduct(nrm, Vector3Subtract(cen, inside)) < 0) {
            std::swap(b, c);
            std::swap(tb, tc);
            nrm = Vector3Negate(nrm);
        }
        for (auto [p, uv] : {std::pair{a, ta}, std::pair{b, tb}, std::pair{c, tc}}) {
            v.insert(v.end(), {p.x, p.y, p.z});
            n.insert(n.end(), {nrm.x, nrm.y, nrm.z});
            t.insert(t.end(), {uv.x, uv.y});
        }
    }
    // a=bottom-left, b=bottom-right, c=top-right, d=top-left (texture-wise)
    void quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d) {
        tri(a, b, c, {0, 1}, {1, 1}, {1, 0});
        tri(a, c, d, {0, 1}, {1, 0}, {0, 0});
    }

    Mesh build() {
        Mesh mesh{};
        mesh.vertexCount = (int)v.size() / 3;
        mesh.triangleCount = mesh.vertexCount / 3;
        auto copy = [](const std::vector<float>& src) {
            float* dst = (float*)MemAlloc((unsigned)(src.size() * sizeof(float)));
            std::memcpy(dst, src.data(), src.size() * sizeof(float));
            return dst;
        };
        mesh.vertices = copy(v);
        mesh.normals = copy(n);
        mesh.texcoords = copy(t);
        UploadMesh(&mesh, false);
        return mesh;
    }
};

constexpr float H = 0.5f;

void box(Builder& b) {
    b.quad({-H, -H, -H}, {H, -H, -H}, {H, H, -H}, {-H, H, -H});  // -z
    b.quad({H, -H, H}, {-H, -H, H}, {-H, H, H}, {H, H, H});      // +z
    b.quad({-H, -H, H}, {-H, -H, -H}, {-H, H, -H}, {-H, H, H});  // -x
    b.quad({H, -H, -H}, {H, -H, H}, {H, H, H}, {H, H, -H});      // +x
    b.quad({-H, H, -H}, {H, H, -H}, {H, H, H}, {-H, H, H});      // +y
    b.quad({-H, -H, H}, {H, -H, H}, {H, -H, -H}, {-H, -H, -H});  // -y
}

// Ramp: full height at the back (+z), sloping down to the front (-z, "forward").
void wedge(Builder& b) {
    b.inside = {0, -0.2f, 0.2f};
    b.quad({-H, -H, -H}, {H, -H, -H}, {H, -H, H}, {-H, -H, H});  // bottom
    b.quad({H, -H, H}, {-H, -H, H}, {-H, H, H}, {H, H, H});      // back
    b.quad({-H, -H, -H}, {H, -H, -H}, {H, H, H}, {-H, H, H});    // slope
    b.tri({-H, -H, -H}, {-H, -H, H}, {-H, H, H}, {1, 1}, {0, 1}, {0, 0});
    b.tri({H, -H, -H}, {H, -H, H}, {H, H, H}, {0, 1}, {1, 1}, {1, 0});
}

Vector3 ring(int i, int n, float y, float r, float offset = 0) {
    float a = (float)i / n * 2 * PI + offset;
    return {std::cos(a) * r, y, std::sin(a) * r};
}

void cylinder(Builder& b, int n = 8) {
    for (int i = 0; i < n; i++) {
        Vector3 b0 = ring(i, n, -H, H), b1 = ring(i + 1, n, -H, H);
        Vector3 t0 = ring(i, n, H, H), t1 = ring(i + 1, n, H, H);
        float u0 = (float)i / n, u1 = (float)(i + 1) / n;
        b.tri(b0, b1, t1, {u0, 1}, {u1, 1}, {u1, 0});
        b.tri(b0, t1, t0, {u0, 1}, {u1, 0}, {u0, 0});
        b.tri({0, H, 0}, t0, t1, {0.5f, 0.5f}, {t0.x + 0.5f, t0.z + 0.5f}, {t1.x + 0.5f, t1.z + 0.5f});
        b.tri({0, -H, 0}, b0, b1, {0.5f, 0.5f}, {b0.x + 0.5f, b0.z + 0.5f}, {b1.x + 0.5f, b1.z + 0.5f});
    }
}

void cone(Builder& b, int n, float radius, float offset) {
    b.inside = {0, -0.25f, 0};
    for (int i = 0; i < n; i++) {
        Vector3 b0 = ring(i, n, -H, radius, offset), b1 = ring(i + 1, n, -H, radius, offset);
        float u0 = (float)i / n, u1 = (float)(i + 1) / n;
        b.tri(b0, b1, {0, H, 0}, {u0, 1}, {u1, 1}, {(u0 + u1) / 2, 0});
        b.tri({0, -H, 0}, b0, b1, {0.5f, 0.5f}, {b0.x + 0.5f, b0.z + 0.5f}, {b1.x + 0.5f, b1.z + 0.5f});
    }
}

void ball(Builder& b, int rings = 6, int segs = 8) {
    auto pt = [&](int r, int s) {
        float lat = PI * r / rings - PI / 2, lon = 2 * PI * s / segs;
        return Vector3{std::cos(lat) * std::cos(lon) * H, std::sin(lat) * H, std::cos(lat) * std::sin(lon) * H};
    };
    for (int r = 0; r < rings; r++)
        for (int s = 0; s < segs; s++) b.quad(pt(r, s), pt(r, s + 1), pt(r + 1, s + 1), pt(r + 1, s));
}
}  // namespace

Mesh buildShape(Shape s) {
    Builder b;
    switch (s) {
        case SH_BOX: box(b); break;
        case SH_WEDGE: wedge(b); break;
        case SH_CYL: cylinder(b); break;
        case SH_CONE: cone(b, 8, H, 0); break;
        case SH_PYR: cone(b, 4, H * std::sqrt(2.0f), PI / 4); break;  // square base filling the box
        case SH_BALL: ball(b); break;
        default: box(b); break;
    }
    return b.build();
}

int shapeFromName(const char* name) {
    for (int i = 0; i < SH_COUNT; i++)
        if (std::strcmp(SHAPE_NAMES[i], name) == 0) return i;
    return -1;
}
