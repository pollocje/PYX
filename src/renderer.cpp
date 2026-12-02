#include "renderer.h"
#include "raymath.h"
#include "rlgl.h"
#include "ui.h"
#include <algorithm>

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

noperspective out vec2 fragTexCoord;   // affine texture mapping (no perspective correction)
out vec4 fragColor;
out float fogAmt;

void main() {
    vec4 world = matModel * vec4(vertexPosition, 1.0);
    vec4 clip = mvp * vec4(vertexPosition, 1.0);

    // Vertex snapping: lock vertices to the low-res pixel grid (the PSX "wobble").
    if (clip.w > 0.0) {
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
    fogAmt = clamp((distance(world.xyz, viewPos) - fogNear) / max(fogFar - fogNear, 0.001), 0.0, 1.0);
}
)";

static const char* FS = R"(#version 330
noperspective in vec2 fragTexCoord;
in vec4 fragColor;
in float fogAmt;

uniform sampler2D texture0;
uniform vec3 fogColor;

out vec4 finalColor;

const float bayer[16] = float[](0., 8., 2., 10., 12., 4., 14., 6., 3., 11., 1., 9., 15., 7., 13., 5.);

void main() {
    vec4 tex = texture(texture0, fragTexCoord);
    if (tex.a < 0.5) discard;
    vec3 c = tex.rgb * fragColor.rgb;
    c = mix(c, fogColor, fogAmt);

    // Ordered dither, then quantize to 5 bits per channel (15-bit color).
    ivec2 p = ivec2(gl_FragCoord.xy) & 3;
    c += (bayer[p.y * 4 + p.x] / 16.0 - 0.5) / 31.0;
    c = floor(clamp(c, 0.0, 1.0) * 31.0 + 0.5) / 31.0;
    finalColor = vec4(c, 1.0);
}
)";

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
    locUvScale = GetShaderLocation(shader, "uvScale");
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
    meshes[(int)Prim::Cylinder] = GenMeshCylinder(0.5f, 1, 8);
    for (int i = 0; i < SH_COUNT; i++) shapeMeshes[i] = buildShape((Shape)i);

    resetFrameState();
}

void Renderer::shutdown() {
    for (auto& [_, m] : models) UnloadModel(m);
    for (auto& m : meshes) UnloadMesh(m);
    for (auto& m : shapeMeshes) UnloadMesh(m);
    for (auto& t : textures) UnloadTexture(t);  // includes checker
    UnloadShader(shader);
    UnloadRenderTexture(target);
}

void Renderer::loadTextures() {
    for (size_t i = 1; i < textures.size(); i++) UnloadTexture(textures[i]);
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

void Renderer::resetFrameState() {
    clearColor = {0, 0, 0, 255};
    fogColor = {0, 0, 0, 255};
    fogNear = 10;
    fogFar = 40;
    lightDir = {-0.4f, -1.0f, -0.3f};
    ambient = 0.35f;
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
    q3d.push_back(d);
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
    q3d.push_back(d);
}

void Renderer::prim(Prim p, Vector3 pos, Vector3 size, Vector3 rotDeg, Color c, int tex) {
    Draw3D d;
    d.mesh = &meshes[(int)p];
    d.transform = trs(pos, size, rotDeg);
    d.color = c;
    d.tex = tex;
    // Tile textures roughly once per 2 world units on planes.
    if (p == Prim::Plane) d.uvScale = {size.x / 2.0f, size.z / 2.0f};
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
    q3d.push_back(d);
}

void Renderer::rect(int x, int y, int w, int h, Color c) { q2d.push_back({Draw2D::Rect, x, y, w, h, c, {}}); }
void Renderer::text(const std::string& s, int x, int y, Color c) { q2d.push_back({Draw2D::Text, x, y, 0, 0, c, s}); }

void Renderer::flush() {
    Vector3 fc{fogColor.r / 255.0f, fogColor.g / 255.0f, fogColor.b / 255.0f};
    SetShaderValue(shader, locFogColor, &fc, SHADER_UNIFORM_VEC3);
    SetShaderValue(shader, locFogNear, &fogNear, SHADER_UNIFORM_FLOAT);
    SetShaderValue(shader, locFogFar, &fogFar, SHADER_UNIFORM_FLOAT);
    SetShaderValue(shader, locLightDir, &lightDir, SHADER_UNIFORM_VEC3);
    SetShaderValue(shader, locAmbient, &ambient, SHADER_UNIFORM_FLOAT);
    SetShaderValue(shader, locViewPos, &camera.position, SHADER_UNIFORM_VEC3);

    BeginTextureMode(target);
    ClearBackground(clearColor);
    BeginMode3D(camera);
    for (auto& d : q3d) {
        SetShaderValue(shader, locUvScale, &d.uvScale, SHADER_UNIFORM_VEC2);
        if (d.mesh) {
            material.maps[MATERIAL_MAP_DIFFUSE].color = d.color;
            material.maps[MATERIAL_MAP_DIFFUSE].texture = d.hasCustom ? d.custom : textureFor(d.tex);
            DrawMesh(*d.mesh, material, d.transform);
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
    EndMode3D();
    for (auto& d : q2d) {
        if (d.kind == Draw2D::Rect) DrawRectangle(d.x, d.y, d.w, d.h, d.color);
        else DrawTextEx(ui::font(), d.text.c_str(), {(float)d.x, (float)d.y}, ui::FONT_SIZE, 0, d.color);
    }
    EndTextureMode();
    q3d.clear();
    q2d.clear();
}
