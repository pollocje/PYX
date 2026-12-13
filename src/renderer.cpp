#include "renderer.h"
#include "raymath.h"
#include "rlgl.h"
#include "ui.h"
#include <algorithm>
#include <cmath>

static const char* VS = R"(#version 330
in vec3 vertexPosition;
in vec2 vertexTexCoord;
in vec3 vertexNormal;
in vec4 vertexColor;

uniform mat4 mvp;
uniform mat4 matModel;
uniform mat4 matNormal;
uniform vec4 colDiffuse;
uniform vec2 resolution;
uniform vec3 lightDir;
uniform float ambient;
uniform vec3 viewPos;
uniform float fogNear;
uniform float fogFar;
uniform vec2 uvScale;
uniform float wobble;  // 1 = snap vertices to the pixel grid (PSX), 0 = smooth

noperspective out vec2 fragTexCoord;   // affine texture mapping (no perspective correction)
out vec2 fragTexCoordP;                // the same, perspective-correct (see "warp")
out vec4 fragColor;
out float fogAmt;

void main() {
    vec4 world = matModel * vec4(vertexPosition, 1.0);
    vec4 clip = mvp * vec4(vertexPosition, 1.0);

    // Vertex snapping: lock vertices to the low-res pixel grid (the PSX "wobble").
    if (clip.w > 0.0 && wobble > 0.5) {
        vec2 grid = resolution * 0.5;
        clip.xy = floor(clip.xy / clip.w * grid + 0.5) / grid * clip.w;
    }
    gl_Position = clip;

    // Per-vertex (gouraud) lighting.
    vec3 n = mat3(matNormal) * vertexNormal;
    float diff = dot(n, n) > 1e-6 ? max(dot(normalize(n), -normalize(lightDir)), 0.0) : 1.0;
    float l = ambient + (1.0 - ambient) * diff;

    fragColor = vertexColor * colDiffuse * vec4(vec3(l), 1.0);
    fragTexCoord = vertexTexCoord * uvScale;
    fragTexCoordP = fragTexCoord;
    fogAmt = clamp((distance(world.xyz, viewPos) - fogNear) / max(fogFar - fogNear, 0.001), 0.0, 1.0);
}
)";

static const char* FS = R"(#version 330
noperspective in vec2 fragTexCoord;
in vec2 fragTexCoordP;
in vec4 fragColor;
in float fogAmt;

uniform sampler2D texture0;
uniform vec3 fogColor;
uniform float glow;  // 1 = additive: fade to black instead of to the fog color
uniform float warp;  // 1 = affine textures (PSX warping), 0 = perspective-correct

out vec4 finalColor;

const float bayer[16] = float[](0., 8., 2., 10., 12., 4., 14., 6., 3., 11., 1., 9., 15., 7., 13., 5.);

void main() {
    vec4 tex = texture(texture0, mix(fragTexCoordP, fragTexCoord, warp));
    if (tex.a < 0.5) discard;
    vec3 c = tex.rgb * fragColor.rgb;
    ivec2 p = ivec2(gl_FragCoord.xy) & 3;
    // see-through pixels are dithered away (glow dims instead)
    if (glow > 0.5) c *= fragColor.a;
    else if (fragColor.a < (bayer[p.y * 4 + p.x] + 0.5) / 16.0) discard;
    c = mix(c, fogColor * (1.0 - glow), fogAmt);

    // Ordered dither, then quantize to 5 bits per channel (15-bit color).
    c += (bayer[p.y * 4 + p.x] / 16.0 - 0.5) / 31.0;
    c = floor(clamp(c, 0.0, 1.0) * 31.0 + 0.5) / 31.0;
    finalColor = vec4(c, 1.0);
}
)";

static constexpr int FX_VERTS = 36 * 512;  // one batch; bigger batches are split

void Renderer::init() {
    target = LoadRenderTexture(SCREEN_W, SCREEN_H);
    SetTextureFilter(target.texture, TEXTURE_FILTER_POINT);

    shader = LoadShaderFromMemory(VS, FS);
    shader.locs[SHADER_LOC_MATRIX_MODEL] = GetShaderLocation(shader, "matModel");
    shader.locs[SHADER_LOC_MATRIX_NORMAL] = GetShaderLocation(shader, "matNormal");
    locResolution = GetShaderLocation(shader, "resolution");
    locLightDir = GetShaderLocation(shader, "lightDir");
    locAmbient = GetShaderLocation(shader, "ambient");
    locViewPos = GetShaderLocation(shader, "viewPos");
    locFogColor = GetShaderLocation(shader, "fogColor");
    locFogNear = GetShaderLocation(shader, "fogNear");
    locFogFar = GetShaderLocation(shader, "fogFar");
    locGlow = GetShaderLocation(shader, "glow");
    locUvScale = GetShaderLocation(shader, "uvScale");
    locWarp = GetShaderLocation(shader, "warp");
    locWobble = GetShaderLocation(shader, "wobble");
    Vector2 res{(float)SCREEN_W, (float)SCREEN_H};
    SetShaderValue(shader, locResolution, &res, SHADER_UNIFORM_VEC2);

    material = LoadMaterialDefault();
    material.shader = shader;

    Image img = GenImageChecked(32, 32, 8, 8, Color{200, 200, 200, 255}, Color{140, 140, 140, 255});
    checker = LoadTextureFromImage(img);
    UnloadImage(img);
    SetTextureFilter(checker, TEXTURE_FILTER_POINT);
    SetTextureWrap(checker, TEXTURE_WRAP_REPEAT);
    loadTextures();

    // Unit-sized, deliberately low-poly primitives.
    meshes[(int)Prim::Cube] = GenMeshCube(1, 1, 1);
    meshes[(int)Prim::Sphere] = GenMeshSphere(0.5f, 8, 10);
    meshes[(int)Prim::Plane] = GenMeshPlane(1, 1, 8, 8);  // subdivided to tame affine warping
    planeFine = GenMeshPlane(1, 1, 64, 64);
    meshes[(int)Prim::Cylinder] = GenMeshCylinder(0.5f, 1, 8);
    for (int i = 0; i < SH_COUNT; i++) shapeMeshes[i] = buildShape((Shape)i);

    fxMesh.vertexCount = FX_VERTS;
    fxMesh.triangleCount = FX_VERTS / 3;
    fxMesh.vertices = (float*)MemAlloc(FX_VERTS * 3 * sizeof(float));
    fxMesh.texcoords = (float*)MemAlloc(FX_VERTS * 2 * sizeof(float));
    fxMesh.normals = (float*)MemAlloc(FX_VERTS * 3 * sizeof(float));
    fxMesh.colors = (unsigned char*)MemAlloc(FX_VERTS * 4);
    UploadMesh(&fxMesh, true);

    resetFrameState();
}

void Renderer::setResolution(int w, int h) {
    if (w <= 0 || h <= 0) return;
    if (target.id && target.texture.width == w && target.texture.height == h) return;
    if (target.id) UnloadRenderTexture(target);
    target = LoadRenderTexture(w, h);
    SetTextureFilter(target.texture, TEXTURE_FILTER_POINT);
    Vector2 res{(float)w, (float)h};
    SetShaderValue(shader, locResolution, &res, SHADER_UNIFORM_VEC2);
}

void Renderer::shutdown() {
    UnloadMesh(fxMesh);
    for (auto& [_, m] : models) UnloadModel(m);
    for (auto& m : meshes) UnloadMesh(m);
    UnloadMesh(planeFine);
    for (auto& m : shapeMeshes) UnloadMesh(m);
    for (auto& t : textures) UnloadTexture(t);  // includes checker and canvases
    for (auto& [_, cv] : canvases) UnloadImage(cv.img);
    canvases.clear();
    UnloadShader(shader);
    UnloadRenderTexture(target);
}

void Renderer::loadTextures() {
    for (size_t i = 1; i < textures.size(); i++) UnloadTexture(textures[i]);  // canvases too
    for (auto& [_, cv] : canvases) UnloadImage(cv.img);
    canvases.clear();
    textures = {checker};
    names = {"checker"};
    if (!DirectoryExists("textures")) return;
    FilePathList files = LoadDirectoryFiles("textures");
    std::vector<std::string> paths;
    for (unsigned i = 0; i < files.count; i++)
        if (IsFileExtension(files.paths[i], ".png")) paths.push_back(files.paths[i]);
    UnloadDirectoryFiles(files);
    std::sort(paths.begin(), paths.end());
    for (auto& p : paths) {
        Texture2D t = LoadTexture(p.c_str());
        SetTextureFilter(t, TEXTURE_FILTER_POINT);
        SetTextureWrap(t, TEXTURE_WRAP_REPEAT);
        textures.push_back(t);
        names.push_back(GetFileNameWithoutExt(p.c_str()));
    }
}

int Renderer::texId(const std::string& name) const {
    for (size_t i = 0; i < names.size(); i++)
        if (names[i] == name) return (int)i + 1;
    return 0;
}

Texture2D Renderer::textureFor(int id) const {
    if (id >= 1 && id <= (int)textures.size()) return textures[id - 1];
    return Texture2D{rlGetTextureIdDefault(), 1, 1, 1, PIXELFORMAT_UNCOMPRESSED_R8G8B8A8};
}

int Renderer::canvas(const std::string& name, int w, int h, Color fill) {
    w = std::clamp(w, 1, 1024);
    h = std::clamp(h, 1, 1024);
    auto it = canvases.find(name);
    if (it != canvases.end() && it->second.img.width == w && it->second.img.height == h) {
        ImageClearBackground(&it->second.img, fill);
        it->second.dirty = true;
        return it->second.id;
    }
    Image img = GenImageColor(w, h, fill);
    Texture2D t = LoadTextureFromImage(img);
    SetTextureFilter(t, TEXTURE_FILTER_POINT);
    SetTextureWrap(t, TEXTURE_WRAP_REPEAT);  // so a painted tile can floor a whole plane
    if (it != canvases.end()) {  // a new size: swap the texture in place, keeping its id
        UnloadImage(it->second.img);
        UnloadTexture(textures[it->second.id - 1]);
        textures[it->second.id - 1] = t;
        it->second.img = img;
        it->second.dirty = false;
        return it->second.id;
    }
    textures.push_back(t);
    names.push_back(name);
    Canvas cv;
    cv.id = (int)textures.size();
    cv.img = img;
    canvases[name] = cv;
    return cv.id;
}

bool Renderer::paint(const std::string& name, float x, float y, float r, Color c) {
    auto it = canvases.find(name);
    if (it == canvases.end()) return false;
    Image& img = it->second.img;
    Color* px = (Color*)img.data;
    float a = c.a / 255.0f;
    int x0 = std::max(0, (int)std::floor(x - r)), x1 = std::min(img.width - 1, (int)std::ceil(x + r));
    int y0 = std::max(0, (int)std::floor(y - r)), y1 = std::min(img.height - 1, (int)std::ceil(y + r));
    float r2 = std::max(r * r, 0.25f);
    for (int py = y0; py <= y1; py++)
        for (int qx = x0; qx <= x1; qx++) {
            float dx = qx + 0.5f - x, dy = py + 0.5f - y;
            if (dx * dx + dy * dy > r2) continue;
            Color& d = px[py * img.width + qx];
            d.r = (unsigned char)(d.r + (c.r - d.r) * a);
            d.g = (unsigned char)(d.g + (c.g - d.g) * a);
            d.b = (unsigned char)(d.b + (c.b - d.b) * a);
            d.a = 255;
        }
    it->second.dirty = true;
    return true;
}

void Renderer::uploadCanvases() {
    for (auto& [_, cv] : canvases)
        if (cv.dirty) {
            UpdateTexture(textures[cv.id - 1], cv.img.data);
            cv.dirty = false;
        }
}

void Renderer::resetFrameState() {
    clearColor = {0, 0, 0, 255};
    fogColor = {0, 0, 0, 255};
    fogNear = 10;
    fogFar = 40;
    lightDir = {-0.4f, -1.0f, -0.3f};
    ambient = 0.35f;
    warp = 1.0f;
    wobble = 1.0f;
    camera.position = {0, 2, 6};
    camera.target = {0, 0, 0};
    camera.up = {0, 1, 0};
    camera.fovy = 60;
    camera.projection = CAMERA_PERSPECTIVE;
}

static Matrix trs(Vector3 pos, Vector3 size, Vector3 rotDeg) {
    Matrix s = MatrixScale(size.x, size.y, size.z);
    Matrix r = MatrixRotateXYZ(Vector3Scale(rotDeg, DEG2RAD));
    return MatrixMultiply(MatrixMultiply(s, r), MatrixTranslate(pos.x, pos.y, pos.z));
}

void Renderer::mesh(Mesh* m, Color c, int tex) {
    Draw3D d;
    d.mesh = m;
    d.transform = MatrixIdentity();
    d.color = c;
    d.tex = tex;
    d.unlit = unlitNow;
    q3d.push_back(d);
}

void Renderer::cullSphere(Vector3 center, float radius) {
    if (q3d.empty()) return;
    q3d.back().cull = true;
    q3d.back().center = center;
    q3d.back().radius = radius;
}

void Renderer::mesh(Mesh* m, Matrix transform, Color c, int tex) {
    mesh(m, c, tex);
    q3d.back().transform = transform;
}

void Renderer::meshTex(Mesh* m, Matrix transform, Color c, Texture2D t, bool glow) {
    mesh(m, transform, c, 0);
    q3d.back().hasCustom = true;
    q3d.back().custom = t;
    q3d.back().glow = glow;
}

void Renderer::transformSince(size_t from, Matrix m) {
    for (size_t i = from; i < q3d.size(); i++) {
        q3d[i].transform = MatrixMultiply(q3d[i].transform, m);
        if (q3d[i].cull) q3d[i].cull = false;  // its sphere is in the old space
    }
}

void Renderer::primCustom(Prim p, Vector3 pos, Vector3 size, Vector3 rotDeg, Color c, Texture2D t) {
    prim(p, pos, size, rotDeg, c, 0);
    q3d.back().hasCustom = true;
    q3d.back().custom = t;
}

void Renderer::shape(int s, Matrix transform, Color c, int tex) {
    if (s < 0 || s >= SH_COUNT) return;
    Draw3D d;
    d.mesh = &shapeMeshes[s];
    d.transform = transform;
    d.color = c;
    d.tex = tex;
    d.unlit = unlitNow;
    q3d.push_back(d);
}

namespace {
Color mixc(Color a, Color b, float t) {
    t = std::clamp(t, 0.0f, 1.0f);
    return {(unsigned char)(a.r + (b.r - a.r) * t), (unsigned char)(a.g + (b.g - a.g) * t),
            (unsigned char)(a.b + (b.b - a.b) * t), 255};
}
}  // namespace

// The sky dome: drawn first, around the camera, without depth or fog, so everything else covers it.
void Renderer::drawSky() {
    if (!sky.on) return;
    const float R = 40.0f;  // well inside the far clip plane; depth is off, so size doesn't matter
    const int AZ = 32;
    static const float EL[] = {-90, -12, -3, 0, 2, 5, 9, 15, 24, 36, 52, 70, 90};
    const int NE = sizeof(EL) / sizeof(EL[0]);
    float sunAz = sky.sunYaw * DEG2RAD;
    Color bottom = mixc(sky.horizon, {0, 0, 0, 255}, 0.45f);
    auto colorAt = [&](float az, float el) {
        if (el < 0) return mixc(sky.horizon, bottom, -el / 12.0f);
        Color c = mixc(sky.horizon, sky.top, std::pow(el / 90.0f, 0.55f));
        float facing = std::max(0.0f, std::cos(az - sunAz));
        float w = std::pow(facing, 2.5f) * std::max(0.0f, 1.0f - el / 38.0f);
        return mixc(c, sky.glow, w);
    };
    auto dir = [&](float az, float el) {
        float e = el * DEG2RAD;  // az 0 = -Z (yaw 0), 90 = +X, like things' yaw
        return Vector3{camera.position.x + std::sin(az) * std::cos(e) * R, camera.position.y + std::sin(e) * R,
                       camera.position.z - std::cos(az) * std::cos(e) * R};
    };
    rlDrawRenderBatchActive();
    rlDisableDepthMask();
    rlDisableDepthTest();
    rlDisableBackfaceCulling();
    rlBegin(RL_TRIANGLES);
    auto vert = [&](float az, float el) {
        Color c = colorAt(az, el);
        Vector3 p = dir(az, el);
        rlColor4ub(c.r, c.g, c.b, 255);
        rlVertex3f(p.x, p.y, p.z);
    };
    for (int i = 0; i < AZ; i++) {
        float a0 = i * 2 * PI / AZ, a1 = (i + 1) * 2 * PI / AZ;
        for (int j = 0; j + 1 < NE; j++) {
            float e0 = EL[j], e1 = EL[j + 1];
            vert(a0, e0); vert(a1, e0); vert(a1, e1);
            vert(a0, e0); vert(a1, e1); vert(a0, e1);
        }
    }
    if (sky.sunR > 0) {  // the sun: a flat disc low on the horizon
        const int N = 24;
        float r = sky.sunR;
        for (int k = 0; k < N; k++) {
            float t0 = k * 2 * PI / N, t1 = (k + 1) * 2 * PI / N;
            Vector3 c = dir(sunAz, sky.sunH);
            Vector3 p0 = dir(sunAz + std::cos(t0) * r * DEG2RAD, sky.sunH + std::sin(t0) * r);
            Vector3 p1 = dir(sunAz + std::cos(t1) * r * DEG2RAD, sky.sunH + std::sin(t1) * r);
            rlColor4ub(sky.sun.r, sky.sun.g, sky.sun.b, 255);
            rlVertex3f(c.x, c.y, c.z); rlVertex3f(p0.x, p0.y, p0.z); rlVertex3f(p1.x, p1.y, p1.z);
        }
    }
    rlEnd();
    rlDrawRenderBatchActive();
    rlEnableBackfaceCulling();
    rlEnableDepthTest();
    rlEnableDepthMask();
}

void Renderer::prim(Prim p, Vector3 pos, Vector3 size, Vector3 rotDeg, Color c, int tex, float uvTile) {
    Draw3D d;
    d.mesh = &meshes[(int)p];
    d.transform = trs(pos, size, rotDeg);
    d.color = c;
    d.tex = tex;
    // Planes repeat their texture every `uvTile` world units (2 by default).
    if (p == Prim::Plane) d.uvScale = {size.x / uvTile, size.z / uvTile};
    // Big planes: keep each triangle within ~0.75 m (for a 48 m plane) so the PSX texture wobble stays subtle.
    if (p == Prim::Plane && std::max(size.x, size.z) > 12) d.mesh = &planeFine;
    d.unlit = unlitNow;
    q3d.push_back(d);
}

void Renderer::model(const std::string& path, Vector3 pos, float scale, float rotY, Color c) {
    auto it = models.find(path);
    if (it == models.end()) {
        Model m = LoadModel(path.c_str());
        for (int i = 0; i < m.materialCount; i++) {
            m.materials[i].shader = shader;
            SetTextureFilter(m.materials[i].maps[MATERIAL_MAP_DIFFUSE].texture, TEXTURE_FILTER_POINT);
        }
        it = models.emplace(path, m).first;
    }
    Draw3D d;
    d.model = &it->second;
    d.transform = trs(pos, {scale, scale, scale}, {0, rotY, 0});
    d.color = c;
    d.unlit = unlitNow;
    q3d.push_back(d);
}

void Renderer::rect(int x, int y, int w, int h, Color c) { q2d.push_back({Draw2D::Rect, x, y, w, h, c, {}}); }
void Renderer::circ(float x, float y, float r, Color c) {
    Draw2D d{Draw2D::Circ, 0, 0, 0, 0, c, {}};
    d.f[0] = x; d.f[1] = y; d.f[2] = r;
    q2d.push_back(d);
}
void Renderer::line(float x1, float y1, float x2, float y2, float thick, Color c) {
    Draw2D d{Draw2D::Line, 0, 0, 0, 0, c, {}};
    d.f[0] = x1; d.f[1] = y1; d.f[2] = x2; d.f[3] = y2; d.f[4] = thick;
    q2d.push_back(d);
}
void Renderer::tri(float x1, float y1, float x2, float y2, float x3, float y3, Color c) {
    Draw2D d{Draw2D::Tri, 0, 0, 0, 0, c, {}};
    // raylib only fills counter-clockwise triangles (on screen, y down), so put the corners in that order
    if ((x2 - x1) * (y3 - y1) - (y2 - y1) * (x3 - x1) > 0) { std::swap(x2, x3); std::swap(y2, y3); }
    d.f[0] = x1; d.f[1] = y1; d.f[2] = x2; d.f[3] = y2; d.f[4] = x3; d.f[5] = y3;
    q2d.push_back(d);
}
void Renderer::text(const std::string& s, int x, int y, Color c, bool small, int scale) {
    Draw2D d{Draw2D::Text, x, y, 0, 0, c, s};
    d.small = small;
    d.scale = scale < 1 ? 1 : scale;
    q2d.push_back(d);
}

// A tiny pixel font for HUD labels: 3x5 capitals, digits and common punctuation, 4 px a character.
// Each glyph is 5 rows of 3 pixels, top to bottom. Lower case is drawn as capitals; anything else as '?'.
namespace {
const char* smallGlyph(char ch) {
    static const std::unordered_map<char, const char*> g = {
        {'A', "010101111101101"}, {'B', "110101110101110"}, {'C', "011100100100011"}, {'D', "110101101101110"},
        {'E', "111100110100111"}, {'F', "111100110100100"}, {'G', "011100101101011"}, {'H', "101101111101101"},
        {'I', "111010010010111"}, {'J', "001001001101010"}, {'K', "101101110101101"}, {'L', "100100100100111"},
        {'M', "101111111101101"}, {'N', "101111111111101"}, {'O', "010101101101010"}, {'P', "110101110100100"},
        {'Q', "010101101110011"}, {'R', "110101110101101"}, {'S', "011100010001110"}, {'T', "111010010010010"},
        {'U', "101101101101111"}, {'V', "101101101101010"}, {'W', "101101111111101"}, {'X', "101101010101101"},
        {'Y', "101101010010010"}, {'Z', "111001010100111"}, {'0', "111101101101111"}, {'1', "010110010010111"},
        {'2', "110001010100111"}, {'3', "110001010001110"}, {'4', "101101111001001"}, {'5', "111100110001110"},
        {'6', "011100111101111"}, {'7', "111001010010010"}, {'8', "111101111101111"}, {'9', "111101111001110"},
        {' ', "000000000000000"}, {'.', "000000000000010"}, {',', "000000000010100"}, {'-', "000000111000000"},
        {'/', "001001010100100"}, {':', "000010000010000"}, {'\'', "010010000000000"}, {'!', "010010010000010"},
        {'?', "110001010000010"}, {'+', "000010111010000"}, {'(', "001010010010001"}, {')', "100010010010100"},
        {'%', "101001010100101"}, {'&', "010101010101011"}, {'#', "101111101111101"}, {'=', "000111000111000"},
        {'_', "000000000000111"}, {'"', "101101000000000"}, {'<', "001010100010001"}, {'>', "100010001010100"},
        {'*', "101010101000000"}, {'$', "011110010011110"},
    };
    if (ch >= 'a' && ch <= 'z') ch = (char)(ch - 'a' + 'A');
    auto it = g.find(ch);
    return it != g.end() ? it->second : g.at('?');
}

void drawSmallText(const std::string& s, int x, int y, Color c, int scale = 1) {
    int sc = scale < 1 ? 1 : scale;
    int cx = x;
    for (char ch : s) {
        if (ch == '\n') { cx = x; y += 6 * sc; continue; }
        const char* g = smallGlyph(ch);
        for (int i = 0; i < 15; i++)
            if (g[i] == '1') DrawRectangle(cx + (i % 3) * sc, y + (i / 3) * sc, sc, sc, c);
        cx += 4 * sc;
    }
}
}  // namespace
void Renderer::image(int tex, Rectangle src, int x, int y, int w, int h, Color c) {
    Draw2D d{Draw2D::Image, x, y, w, h, c, {}};
    d.tex = tex;
    d.src = src;
    q2d.push_back(d);
}

// Particles are batched by texture and glow. Solid ones first; glowing ones add light on top.
void Renderer::drawParticles() {
    if (qfx.empty()) return;
    std::stable_sort(qfx.begin(), qfx.end(), [](const Particle3D& a, const Particle3D& b) {
        return a.glow != b.glow ? b.glow : a.tex < b.tex;
    });
    Vector3 fwd = Vector3Normalize(Vector3Subtract(camera.target, camera.position));
    Vector3 right = Vector3CrossProduct(fwd, camera.up);
    right = Vector3Length(right) < 1e-4f ? Vector3{1, 0, 0} : Vector3Normalize(right);
    Vector3 up = Vector3CrossProduct(right, fwd);
    Vector2 uv{1, 1};
    SetShaderValue(shader, locUvScale, &uv, SHADER_UNIFORM_VEC2);
    material.maps[MATERIAL_MAP_DIFFUSE].color = WHITE;
    rlDisableBackfaceCulling();

    int n = 0;
    auto vert = [&](Vector3 p, float u, float v, Vector3 nrm, Color c) {
        float* P = fxMesh.vertices + n * 3;
        float* N = fxMesh.normals + n * 3;
        P[0] = p.x; P[1] = p.y; P[2] = p.z;
        N[0] = nrm.x; N[1] = nrm.y; N[2] = nrm.z;
        fxMesh.texcoords[n * 2] = u;
        fxMesh.texcoords[n * 2 + 1] = v;
        unsigned char* C = fxMesh.colors + n * 4;
        C[0] = c.r; C[1] = c.g; C[2] = c.b; C[3] = c.a;
        n++;
    };
    auto drawBatch = [&](bool glow, int tex) {
        if (n == 0) return;
        UpdateMeshBuffer(fxMesh, 0, fxMesh.vertices, n * 3 * (int)sizeof(float), 0);
        UpdateMeshBuffer(fxMesh, 1, fxMesh.texcoords, n * 2 * (int)sizeof(float), 0);
        UpdateMeshBuffer(fxMesh, 2, fxMesh.normals, n * 3 * (int)sizeof(float), 0);
        UpdateMeshBuffer(fxMesh, 3, fxMesh.colors, n * 4, 0);
        float g = glow ? 1.0f : 0.0f;
        SetShaderValue(shader, locGlow, &g, SHADER_UNIFORM_FLOAT);
        if (glow) { BeginBlendMode(BLEND_ADDITIVE); rlDisableDepthMask(); }
        material.maps[MATERIAL_MAP_DIFFUSE].texture = textureFor(tex);
        Mesh part = fxMesh;
        part.vertexCount = n;
        part.triangleCount = n / 3;
        DrawMesh(part, material, MatrixIdentity());
        if (glow) { rlEnableDepthMask(); EndBlendMode(); }
        n = 0;
    };

    const Vector3 flat{0, 0, 0};  // no normal = not shaded
    for (size_t i = 0; i < qfx.size(); i++) {
        const Particle3D& p = qfx[i];
        if (i > 0 && (p.glow != qfx[i - 1].glow || p.tex != qfx[i - 1].tex)) drawBatch(qfx[i - 1].glow, qfx[i - 1].tex);
        if (n + 36 > FX_VERTS) drawBatch(p.glow, p.tex);
        float h = p.size * 0.5f, a = p.rot * DEG2RAD;
        if (p.shape == 3) {  // cube
            Vector3 X = Vector3RotateByAxisAngle({h, 0, 0}, {0.6f, 0.8f, 0}, a);
            Vector3 Y = Vector3RotateByAxisAngle({0, h, 0}, {0.6f, 0.8f, 0}, a);
            Vector3 Z = Vector3RotateByAxisAngle({0, 0, h}, {0.6f, 0.8f, 0}, a);
            Vector3 ax[3] = {X, Y, Z};
            for (int k = 0; k < 3; k++)
                for (float s : {-1.0f, 1.0f}) {
                    Vector3 c = Vector3Add(p.pos, Vector3Scale(ax[k], s)), U = ax[(k + 1) % 3], V = ax[(k + 2) % 3];
                    Vector3 nrm = p.glow ? flat : Vector3Scale(ax[k], s / h);
                    Vector3 q[4] = {Vector3Subtract(Vector3Subtract(c, U), V), Vector3Subtract(Vector3Add(c, U), V),
                                    Vector3Add(Vector3Add(c, U), V), Vector3Add(Vector3Subtract(c, U), V)};
                    const float uu[4] = {0, 1, 1, 0}, vv[4] = {1, 1, 0, 0};
                    for (int t : {0, 1, 2, 0, 2, 3}) vert(q[t], uu[t], vv[t], nrm, p.color);
                }
            continue;
        }
        Vector3 rx = Vector3Scale(Vector3Add(Vector3Scale(right, std::cos(a)), Vector3Scale(up, std::sin(a))), h);
        Vector3 ry = Vector3Scale(Vector3Subtract(Vector3Scale(up, std::cos(a)), Vector3Scale(right, std::sin(a))), h);
        if (p.shape == 2) {  // spark: a streak along the way it's moving
            float sx = Vector3DotProduct(p.vel, right), sy = Vector3DotProduct(p.vel, up), len = std::sqrt(sx * sx + sy * sy);
            if (len > 0.01f) {
                Vector3 along = Vector3Scale(Vector3Add(Vector3Scale(right, sx / len), Vector3Scale(up, sy / len)), 1);
                Vector3 side = Vector3Scale(Vector3CrossProduct(along, fwd), 1);
                ry = Vector3Scale(along, h * (1 + std::min(len * 0.5f, 4.0f)));
                rx = Vector3Scale(side, h * 0.5f);
            }
        }
        if (p.shape == 1) {  // round: an octagon
            for (int k = 0; k < 8; k++) {
                float a0 = k * PI / 4, a1 = (k + 1) * PI / 4;
                auto rim = [&](float t) {
                    vert(Vector3Add(p.pos, Vector3Add(Vector3Scale(rx, std::cos(t)), Vector3Scale(ry, std::sin(t)))),
                         0.5f + std::cos(t) * 0.5f, 0.5f - std::sin(t) * 0.5f, flat, p.color);
                };
                vert(p.pos, 0.5f, 0.5f, flat, p.color);
                rim(a0);
                rim(a1);
            }
            continue;
        }
        Vector3 q[4] = {Vector3Subtract(Vector3Subtract(p.pos, rx), ry), Vector3Subtract(Vector3Add(p.pos, rx), ry),
                        Vector3Add(Vector3Add(p.pos, rx), ry), Vector3Add(Vector3Subtract(p.pos, rx), ry)};
        const float uu[4] = {0, 1, 1, 0}, vv[4] = {1, 1, 0, 0};
        for (int t : {0, 1, 2, 0, 2, 3}) vert(q[t], uu[t], vv[t], flat, p.color);
    }
    drawBatch(qfx.back().glow, qfx.back().tex);
    float g = 0;
    SetShaderValue(shader, locGlow, &g, SHADER_UNIFORM_FLOAT);
    rlEnableBackfaceCulling();
}

void Renderer::flush() {
    uploadCanvases();
    Vector3 fc{fogColor.r / 255.0f, fogColor.g / 255.0f, fogColor.b / 255.0f};
    SetShaderValue(shader, locFogColor, &fc, SHADER_UNIFORM_VEC3);
    SetShaderValue(shader, locFogNear, &fogNear, SHADER_UNIFORM_FLOAT);
    SetShaderValue(shader, locFogFar, &fogFar, SHADER_UNIFORM_FLOAT);
    SetShaderValue(shader, locLightDir, &lightDir, SHADER_UNIFORM_VEC3);
    SetShaderValue(shader, locAmbient, &ambient, SHADER_UNIFORM_FLOAT);
    SetShaderValue(shader, locViewPos, &camera.position, SHADER_UNIFORM_VEC3);

    // What the camera can see, for skipping draws that were given a bounding sphere: a perspective
    // view's four side planes, and nothing past the far edge of the fog (it's solid fog colour there).
    Vector3 fwd = Vector3Normalize(Vector3Subtract(camera.target, camera.position));
    Vector3 rgt = Vector3Normalize(Vector3CrossProduct(fwd, camera.up));
    Vector3 upv = Vector3CrossProduct(rgt, fwd);
    float tv = std::tan(camera.fovy * 0.5f * DEG2RAD), th = tv * (float)target.texture.width / target.texture.height;
    const Vector3 planes[4] = {
        Vector3Normalize(Vector3Subtract(Vector3Scale(fwd, th), rgt)), Vector3Normalize(Vector3Add(Vector3Scale(fwd, th), rgt)),
        Vector3Normalize(Vector3Subtract(Vector3Scale(fwd, tv), upv)), Vector3Normalize(Vector3Add(Vector3Scale(fwd, tv), upv)),
    };
    bool perspective = camera.projection == CAMERA_PERSPECTIVE;
    auto visible = [&](const Draw3D& d) {
        Vector3 v = Vector3Subtract(d.center, camera.position);
        if (Vector3Length(v) - d.radius > fogFar) return false;
        if (!perspective) return true;
        if (Vector3DotProduct(v, fwd) < -d.radius) return false;
        for (const Vector3& n : planes)
            if (Vector3DotProduct(v, n) < -d.radius) return false;
        return true;
    };

    SetShaderValue(shader, locWarp, &warp, SHADER_UNIFORM_FLOAT);
    SetShaderValue(shader, locWobble, &wobble, SHADER_UNIFORM_FLOAT);
    BeginTextureMode(target);
    ClearBackground(clearColor);
    BeginMode3D(camera);
    drawSky();
    const float fullLight = 1.0f;
    bool wasUnlit = false;
    for (auto& d : q3d) {
        if (d.cull && !visible(d)) continue;
        if (d.unlit != wasUnlit) {  // unlit things glow in the dark: full light, whatever faces the sun
            SetShaderValue(shader, locAmbient, d.unlit ? &fullLight : &ambient, SHADER_UNIFORM_FLOAT);
            wasUnlit = d.unlit;
        }
        SetShaderValue(shader, locUvScale, &d.uvScale, SHADER_UNIFORM_VEC2);
        if (d.mesh) {
            material.maps[MATERIAL_MAP_DIFFUSE].color = d.color;
            material.maps[MATERIAL_MAP_DIFFUSE].texture = d.hasCustom ? d.custom : textureFor(d.tex);
            if (d.glow) {
                float g = 1;
                SetShaderValue(shader, locGlow, &g, SHADER_UNIFORM_FLOAT);
                BeginBlendMode(BLEND_ADDITIVE);
                rlDisableDepthMask();
            }
            DrawMesh(*d.mesh, material, d.transform);
            if (d.glow) {
                float g = 0;
                SetShaderValue(shader, locGlow, &g, SHADER_UNIFORM_FLOAT);
                rlEnableDepthMask();
                EndBlendMode();
            }
        } else {
            Model& m = *d.model;
            for (int i = 0; i < m.meshCount; i++) {
                Material& mat = m.materials[m.meshMaterial[i]];
                Color base = mat.maps[MATERIAL_MAP_DIFFUSE].color;
                mat.maps[MATERIAL_MAP_DIFFUSE].color = ColorTint(base, d.color);
                DrawMesh(m.meshes[i], mat, MatrixMultiply(m.transform, d.transform));
                mat.maps[MATERIAL_MAP_DIFFUSE].color = base;
            }
        }
    }
    if (wasUnlit) SetShaderValue(shader, locAmbient, &ambient, SHADER_UNIFORM_FLOAT);
    drawParticles();
    EndMode3D();
    // See-through 2D blends its colour but leaves the screen opaque; plain alpha blending would also lower
    // the target's alpha, and those pixels then darken when the frame is shown over the black window.
    rlSetBlendFactorsSeparate(RL_SRC_ALPHA, RL_ONE_MINUS_SRC_ALPHA, RL_ZERO, RL_ONE, RL_FUNC_ADD, RL_FUNC_ADD);
    BeginBlendMode(BLEND_CUSTOM_SEPARATE);
    // Scale 2D virtual 320x240 coordinates cleanly to the active target resolution (e.g. 640x480 for crisp store)
    float s2x = (float)target.texture.width / (float)SCREEN_W;
    float s2y = (float)target.texture.height / (float)SCREEN_H;
    int s2i = std::max(1, (int)std::lround(s2x));
    for (auto& d : q2d) {
        if (d.kind == Draw2D::Rect)
            DrawRectangle((int)std::lround(d.x * s2x), (int)std::lround(d.y * s2y),
                          (int)std::lround(d.w * s2x), (int)std::lround(d.h * s2y), d.color);
        else if (d.kind == Draw2D::Circ) DrawCircleV({d.f[0] * s2x, d.f[1] * s2y}, d.f[2] * s2x, d.color);
        else if (d.kind == Draw2D::Line) {
            DrawLineEx({d.f[0] * s2x, d.f[1] * s2y}, {d.f[2] * s2x, d.f[3] * s2y}, d.f[4] * s2x, d.color);
            if (d.f[4] > 2) {
                DrawCircleV({d.f[0] * s2x, d.f[1] * s2y}, d.f[4] * 0.5f * s2x, d.color);
                DrawCircleV({d.f[2] * s2x, d.f[3] * s2y}, d.f[4] * 0.5f * s2x, d.color);
            }
        }
        else if (d.kind == Draw2D::Tri)
            DrawTriangle({d.f[0] * s2x, d.f[1] * s2y}, {d.f[2] * s2x, d.f[3] * s2y}, {d.f[4] * s2x, d.f[5] * s2y}, d.color);
        else if (d.kind == Draw2D::Image)
            DrawTexturePro(textureFor(d.tex), d.src, {d.x * s2x, d.y * s2y, d.w * s2x, d.h * s2y}, {0, 0}, 0, d.color);
        else if (d.small) drawSmallText(d.text, (int)std::lround(d.x * s2x), (int)std::lround(d.y * s2y), d.color, d.scale * s2i);
        else DrawTextEx(ui::font(), d.text.c_str(), {d.x * s2x, d.y * s2y}, (float)(ui::FONT_SIZE * d.scale * s2i), 0, d.color);
    }
    EndBlendMode();
    EndTextureMode();
    q3d.clear();
    q2d.clear();
    sky.on = false;
    unlitNow = false;
    qfx.clear();
}
