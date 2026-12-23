#include "script.h"
#include "map.h"
#include "model.h"
#include "audio.h"
#include "particles.h"
#include "physics.h"
#include "ground.h"
#include "profile.h"
#include <filesystem>
#include <fstream>
#include <sstream>
#include "sound.h"
#include "raymath.h"
#include <unordered_map>
#include "renderer.h"
#include "ui.h"
#include "pocketpy.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <memory>
#include <cstdlib>

namespace {
std::string findLibFile(const std::string& rel) {
    namespace fs = std::filesystem;
    const char* appDir = GetApplicationDirectory();
    fs::path exe = appDir ? fs::path(appDir) : fs::path();
    fs::path candidates[] = {
        fs::path("..") / ".." / "lib" / rel,
        fs::path("..") / "lib" / rel,
        fs::path("lib") / rel,
        exe / "lib" / rel,
        exe / ".." / "lib" / rel,
        exe / ".." / ".." / "lib" / rel,
    };
    for (const auto& p : candidates) {
        std::error_code ec;
        if (!p.empty() && fs::exists(p, ec) && fs::is_regular_file(p, ec))
            return p.string();
    }
    return {};
}

char* pyxImportFile(const char* path, int* data_size) {
    auto readFile = [&](const std::string& p) -> char* {
        FILE* f = std::fopen(p.c_str(), "rb");
        if (!f) return nullptr;
        std::fseek(f, 0, SEEK_END);
        long size = std::ftell(f);
        std::fseek(f, 0, SEEK_SET);
        if (size < 0) { std::fclose(f); return nullptr; }
        char* buf = (char*)std::malloc((size_t)size + 1);
        if (!buf) { std::fclose(f); return nullptr; }
        size = (long)std::fread(buf, 1, (size_t)size, f);
        buf[size] = 0;
        std::fclose(f);
        if (data_size) *data_size = (int)size;
        return buf;
    };
    if (char* local = readFile(path)) return local;
    std::string libPath = findLibFile(path);
    if (!libPath.empty()) return readFile(libPath);
    return nullptr;
}

Renderer* R = nullptr;
Map gameMap;
std::unordered_map<std::string, PyxModel> pyxModels;
std::unordered_map<std::string, audio::Buffer> soundCache;  // "name" (one-shot) / "name@loop"  // models/<name>.txt, loaded on first use
ParticleSystem particles;
phys::World world;
std::unordered_map<std::string, std::shared_ptr<const EffectDef>> fxCache;  // particles/<name>.txt
std::string lastError;

// ---------- argument helpers ----------
bool F(int i, py_StackRef argv, float* out) { return py_castfloat32(py_arg(i), out); }

bool C(int i, py_StackRef argv, Color* out) {
    if (!py_checktype(py_arg(i), tp_int)) return false;
    unsigned v = (unsigned)py_toint(py_arg(i));
    // 0xRRGGBB is solid; anything bigger is 0xAARRGGBB, so 0x80000000 is half-see-through black
    unsigned char a = v > 0xffffff ? (unsigned char)(v >> 24) : 255;
    *out = Color{(unsigned char)(v >> 16), (unsigned char)(v >> 8), (unsigned char)v, a};
    return true;
}

// tex= accepts True/False, a texture id, or a texture name ("brick" -> textures/brick.png)
bool TEX(int i, py_StackRef argv, int* out) {
    py_Ref a = py_arg(i);
    if (py_isbool(a)) *out = py_tobool(a) ? 1 : 0;
    else if (py_isint(a)) *out = (int)py_toint(a);
    else if (py_isstr(a)) *out = R->texId(py_tostr(a));
    else if (py_isnone(a)) *out = 0;
    else return TypeError("tex must be True/False, an int, or a texture name");
    return true;
}

#define GETF(i, name) float name; if (!F(i, argv, &name)) return false
#define GETT(i, name) int name; if (!TEX(i, argv, &name)) return false
#define GETC(i, name) Color name; if (!C(i, argv, &name)) return false
#define RET_NONE() do { py_newnone(py_retval()); return true; } while (0)

// ---------- input ----------
// 0 left, 1 right, 2 up, 3 down, 4 O (Z/J), 5 X (X/K)
bool btnState(int i, bool pressed) {
    static const int keys[6][3] = {{KEY_LEFT, KEY_A, 0}, {KEY_RIGHT, KEY_D, 0}, {KEY_UP, KEY_W, 0},
                                   {KEY_DOWN, KEY_S, 0}, {KEY_Z, KEY_J, KEY_SPACE}, {KEY_X, KEY_K, 0}};
    static const int pad[6] = {GAMEPAD_BUTTON_LEFT_FACE_LEFT, GAMEPAD_BUTTON_LEFT_FACE_RIGHT,
                               GAMEPAD_BUTTON_LEFT_FACE_UP,   GAMEPAD_BUTTON_LEFT_FACE_DOWN,
                               GAMEPAD_BUTTON_RIGHT_FACE_DOWN, GAMEPAD_BUTTON_RIGHT_FACE_RIGHT};
    if (i < 0 || i > 5) return false;
    auto k = pressed ? IsKeyPressed : IsKeyDown;
    auto g = pressed ? IsGamepadButtonPressed : IsGamepadButtonDown;
    for (int key : keys[i])
        if (key && k(key)) return true;
    return IsGamepadAvailable(0) && g(0, pad[i]);
}

bool f_btn(int argc, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_int);
    py_newbool(py_retval(), btnState((int)py_toint(py_arg(0)), false));
    return true;
}
bool f_btnp(int argc, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_int);
    py_newbool(py_retval(), btnState((int)py_toint(py_arg(0)), true));
    return true;
}

bool f_mouse_x(int, py_StackRef) {
    py_newfloat(py_retval(), ui::mouse(SCREEN_W, SCREEN_H).x);
    return true;
}
bool f_mouse_y(int, py_StackRef) {
    py_newfloat(py_retval(), ui::mouse(SCREEN_W, SCREEN_H).y);
    return true;
}
bool f_mouse_btn(int argc, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_int);
    int b = (int)py_toint(py_arg(0));
    py_newbool(py_retval(), b >= 0 && b <= 2 && IsMouseButtonDown(b));
    return true;
}
bool f_mouse_btnp(int argc, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_int);
    int b = (int)py_toint(py_arg(0));
    py_newbool(py_retval(), b >= 0 && b <= 2 && IsMouseButtonPressed(b));
    return true;
}
bool f_mouse_wheel(int, py_StackRef) {
    py_newfloat(py_retval(), GetMouseWheelMove());
    return true;
}

// ---------- mouse lock (mouse-look) ----------
// mouse_lock() hides the cursor and keeps it in the window; mouse_dx()/mouse_dy() then say how far
// the mouse moved this frame, in screen pixels (320x240), so turning speed doesn't depend on the
// window size. The lock is dropped whenever the game stops or restarts, and Esc always drops it.
bool mouseLocked = false;
int lockSettle = 0;   // frames to ignore after locking: the cursor warp shows up as one big jump
Vector2 mouseDelta{};

void readMouseDelta() {
    mouseDelta = {0, 0};
    if (!mouseLocked) return;
    if (lockSettle > 0) { lockSettle--; return; }
    float s = ui::layout(SCREEN_W, SCREEN_H).scale;
    Vector2 d = GetMouseDelta();
    mouseDelta = {d.x / s, d.y / s};
}

bool f_mouse_lock(int argc, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_bool);
    bool on = py_tobool(py_arg(0));
    if (on && !mouseLocked) { DisableCursor(); lockSettle = 2; }
    if (!on && mouseLocked) EnableCursor();
    mouseLocked = on;
    py_newnone(py_retval());
    return true;
}
bool f_mouse_locked(int, py_StackRef) {
    py_newbool(py_retval(), mouseLocked);
    return true;
}
bool f_mouse_dx(int, py_StackRef) {
    py_newfloat(py_retval(), mouseDelta.x);
    return true;
}
bool f_mouse_dy(int, py_StackRef) {
    py_newfloat(py_retval(), mouseDelta.y);
    return true;
}

// ---------- keyboard text input ----------
// For games that want a real keyboard (an in-game terminal, a name entry screen) rather than the
// 6-button pad above. `keyChars` is drained from raylib's char queue once per frame (in update(),
// below) so every call this frame sees the same text, the same way t()/dt() do.
std::string keyChars;

void captureKeyChars() {
    keyChars.clear();
    for (int c = GetCharPressed(); c; c = GetCharPressed())
        if (c >= 32 && c < 127) keyChars += (char)c;  // ASCII only: the in-game font has no other glyphs
}

// A key name to raylib key codes: "a".."z", "0".."9", or a named key. Modifiers ("shift", "ctrl",
// "alt") match either side of the keyboard, so they give two codes.
bool keyCode(const std::string& name, int* out, int* out2 = nullptr) {
    static const std::unordered_map<std::string, int> names = {
        {"escape", KEY_ESCAPE}, {"esc", KEY_ESCAPE},
        {"enter", KEY_ENTER}, {"return", KEY_ENTER}, {"backspace", KEY_BACKSPACE}, {"delete", KEY_DELETE},
        {"tab", KEY_TAB},     {"space", KEY_SPACE},  {"left", KEY_LEFT},           {"right", KEY_RIGHT},
        {"up", KEY_UP},       {"down", KEY_DOWN},    {"home", KEY_HOME},          {"end", KEY_END},
    };
    static const std::unordered_map<std::string, std::pair<int, int>> mods = {
        {"shift", {KEY_LEFT_SHIFT, KEY_RIGHT_SHIFT}},
        {"ctrl", {KEY_LEFT_CONTROL, KEY_RIGHT_CONTROL}},
        {"alt", {KEY_LEFT_ALT, KEY_RIGHT_ALT}},
    };
    if (out2) *out2 = -1;
    if (name.size() == 1 && name[0] >= 'a' && name[0] <= 'z') { *out = KEY_A + (name[0] - 'a'); return true; }
    if (name.size() == 1 && name[0] >= '0' && name[0] <= '9') { *out = KEY_ZERO + (name[0] - '0'); return true; }
    if (auto m = mods.find(name); m != mods.end()) {
        *out = m->second.first;
        if (out2) *out2 = m->second.second;
        return true;
    }
    auto it = names.find(name);
    if (it == names.end()) return false;
    *out = it->second;
    return true;
}

bool f_key(int argc, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_str);
    int code, code2;
    py_newbool(py_retval(), keyCode(py_tostr(py_arg(0)), &code, &code2) && (IsKeyDown(code) || (code2 >= 0 && IsKeyDown(code2))));
    return true;
}
bool f_keyp(int argc, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_str);
    int code, code2;
    // auto-repeats while held, like typing - not a single edge-triggered press
    auto pressed = [](int c) { return c >= 0 && (IsKeyPressed(c) || IsKeyPressedRepeat(c)); };
    py_newbool(py_retval(), keyCode(py_tostr(py_arg(0)), &code, &code2) && (pressed(code) || pressed(code2)));
    return true;
}
bool f_key_chars(int, py_StackRef) {
    py_newstr(py_retval(), keyChars.c_str());
    return true;
}

// ---------- time / random / challenge ----------
// Game time stands still while the quit prompt is up (pause()), so cooldowns and timers don't jump.
double clockOffset = 0, pausedAt = -1;
double gameTime() { return (pausedAt >= 0 ? pausedAt : GetTime()) - clockOffset; }

uint64_t rngState = 0x853c49e6748fea9bull;
bool gChallengeActive = false;
uint32_t gChallengeSeed = 0;
bool gChallengeSubmitted = false;
int gChallengeScore = 0;
std::string gChallengeDetail;

void seedRng(uint64_t s) {
    // SplitMix64 mixer so even small integer seeds like 0 or 1 produce well-distributed state
    s += 0x9e3779b97f4a7c15ull;
    s = (s ^ (s >> 30)) * 0xbf58476d1ce4e5b9ull;
    s = (s ^ (s >> 27)) * 0x94d049bb133111ebull;
    rngState = s ^ (s >> 31);
    if (rngState == 0) rngState = 0x853c49e6748fea9bull;
}

double nextRng01() {
    uint64_t x = rngState;
    x ^= x >> 12;
    x ^= x << 25;
    x ^= x >> 27;
    rngState = x;
    return (double)((x * 0x2545f4914f6cdd1dull) >> 11) * (1.0 / 9007199254740992.0);
}

bool f_t(int, py_StackRef) { py_newfloat(py_retval(), gameTime()); return true; }
bool f_dt(int, py_StackRef) { py_newfloat(py_retval(), GetFrameTime()); return true; }
bool f_rnd(int argc, py_StackRef argv) {
    GETF(0, n);
    py_newfloat(py_retval(), nextRng01() * n);
    return true;
}
bool f_seed_rnd(int argc, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_int);
    seedRng((uint64_t)py_toint(py_arg(0)));
    RET_NONE();
}
bool f_challenge_mode(int, py_StackRef) {
    py_newbool(py_retval(), gChallengeActive);
    return true;
}
bool f_challenge_seed(int, py_StackRef) {
    py_newint(py_retval(), (py_i64)gChallengeSeed);
    return true;
}
bool f_challenge_submit(int argc, py_StackRef argv) {
    float raw = 0;
    if (!F(0, argv, &raw)) return false;
    std::string detail;
    if (!py_isnone(py_arg(1))) {
        PY_CHECK_ARG_TYPE(1, tp_str);
        detail = py_tostr(py_arg(1));
    }
    if (gChallengeActive && !gChallengeSubmitted) {
        gChallengeSubmitted = true;
        gChallengeScore = std::max(0, (int)std::lround(raw));
        gChallengeDetail = detail;
    }
    RET_NONE();
}

// ---------- scene state ----------
bool f_cls(int argc, py_StackRef argv) { GETC(0, c); R->clearColor = c; RET_NONE(); }

bool f_cam(int argc, py_StackRef argv) {
    GETF(0, x); GETF(1, y); GETF(2, z); GETF(3, tx); GETF(4, ty); GETF(5, tz); GETF(6, fov); GETF(7, roll);
    R->camera.position = {x, y, z};
    R->camera.target = {tx, ty, tz};
    R->camera.fovy = fov;
    // roll tips the picture sideways (degrees, positive = clockwise), e.g. leaning into a wall run
    Vector3 fwd = Vector3Subtract(R->camera.target, R->camera.position);
    R->camera.up = (roll == 0 || Vector3Length(fwd) < 1e-6f)
                       ? Vector3{0, 1, 0}
                       : Vector3RotateByAxisAngle({0, 1, 0}, Vector3Normalize(fwd), roll * DEG2RAD);
    RET_NONE();
}

bool f_sky(int argc, py_StackRef argv) {
    GETC(0, top); GETC(1, horizon); GETC(2, glow); GETC(3, sun);
    GETF(4, yaw); GETF(5, h); GETF(6, r);
    R->sky.on = true;
    R->sky.top = top; R->sky.horizon = horizon; R->sky.glow = glow; R->sky.sun = sun;
    R->sky.sunYaw = yaw; R->sky.sunH = h; R->sky.sunR = r;
    RET_NONE();
}

bool f_unlit(int argc, py_StackRef argv) {
    R->unlitNow = py_tobool(py_arg(0));
    RET_NONE();
}

bool f_fog(int argc, py_StackRef argv) {
    GETC(0, c); GETF(1, n); GETF(2, f);
    R->fogColor = c; R->fogNear = n; R->fogFar = f;
    RET_NONE();
}

bool f_psx(int argc, py_StackRef argv) {
    GETF(0, warp); GETF(1, wobble);
    R->warp = std::clamp(warp, 0.0f, 1.0f);
    R->wobble = std::clamp(wobble, 0.0f, 1.0f);
    RET_NONE();
}

bool f_light(int argc, py_StackRef argv) {
    GETF(0, x); GETF(1, y); GETF(2, z); GETF(3, amb);
    R->lightDir = {x, y, z}; R->ambient = amb;
    RET_NONE();
}

// ---------- 3D primitives ----------
bool f_cube(int argc, py_StackRef argv) {
    GETF(0, x); GETF(1, y); GETF(2, z); GETF(3, sx); GETF(4, sy); GETF(5, sz);
    GETC(6, c); GETF(7, rx); GETF(8, ry); GETF(9, rz);
    GETT(10, tx);
    R->prim(Prim::Cube, {x, y, z}, {sx, sy, sz}, {rx, -ry, rz}, c, tx);
    RET_NONE();
}

bool f_sphere(int argc, py_StackRef argv) {
    GETF(0, x); GETF(1, y); GETF(2, z); GETF(3, r); GETC(4, c);
    GETT(5, tx);
    R->prim(Prim::Sphere, {x, y, z}, {r * 2, r * 2, r * 2}, {0, 0, 0}, c, tx);
    RET_NONE();
}

bool f_plane(int argc, py_StackRef argv) {
    GETF(0, x); GETF(1, y); GETF(2, z); GETF(3, w); GETF(4, d); GETC(5, c);
    GETT(6, tx);
    GETF(7, uv);
    R->prim(Prim::Plane, {x, y, z}, {w, 1, d}, {0, 0, 0}, c, tx, uv > 0 ? uv : 2);
    RET_NONE();
}

bool f_cyl(int argc, py_StackRef argv) {
    GETF(0, x); GETF(1, y); GETF(2, z); GETF(3, r); GETF(4, h); GETC(5, c);
    GETT(6, tx);
    R->prim(Prim::Cylinder, {x, y, z}, {r * 2, h, r * 2}, {0, 0, 0}, c, tx);
    RET_NONE();
}

// A model-part shape ("box", "wedge", "cyl", "cone", "pyr", "ball", "tube", "orb") drawn on its own,
// placed and turned the way the MODEL tab does it.
bool f_shape(int argc, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_str);
    int kind = shapeFromName(py_tostr(py_arg(0)));
    if (kind < 0) return ValueError("no shape named '%s' (box, wedge, cyl, cone, pyr, ball, tube, orb)", py_tostr(py_arg(0)));
    GETF(1, x); GETF(2, y); GETF(3, z); GETF(4, sx); GETF(5, sy); GETF(6, sz);
    GETC(7, c); GETF(8, rx); GETF(9, ry); GETF(10, rz);
    GETT(11, tx);
    Matrix m = MatrixMultiply(MatrixMultiply(MatrixScale(sx, sy, sz), MatrixRotateXYZ({rx * DEG2RAD, ry * DEG2RAD, rz * DEG2RAD})),
                              MatrixTranslate(x, y, z));
    R->shape(kind, m, c, tx);
    RET_NONE();
}

// A smooth round tube from one point to another: arms, legs, pipes, ropes. Its texture runs along
// it (left edge at the first point) and wraps around it, with the middle of the texture facing
// (ux, uy, uz) as far as it can.
bool f_tube(int argc, py_StackRef argv) {
    GETF(0, x1); GETF(1, y1); GETF(2, z1); GETF(3, x2); GETF(4, y2); GETF(5, z2); GETF(6, r);
    GETC(7, c);
    GETT(8, tx);
    GETF(9, ux); GETF(10, uy); GETF(11, uz);
    Vector3 a{x1, y1, z1}, b{x2, y2, z2};
    Vector3 d = Vector3Subtract(b, a);
    float len = Vector3Length(d);
    if (len < 1e-5f) RET_NONE();
    Vector3 ax = Vector3Scale(d, 1 / len);
    Vector3 face{ux, uy, uz};
    face = Vector3Subtract(face, Vector3Scale(ax, Vector3DotProduct(face, ax)));
    if (Vector3Length(face) < 1e-4f) {  // facing along the tube: any side will do
        face = std::fabs(ax.y) < 0.9f ? Vector3{0, 1, 0} : Vector3{1, 0, 0};
        face = Vector3Subtract(face, Vector3Scale(ax, Vector3DotProduct(face, ax)));
    }
    face = Vector3Normalize(face);
    Vector3 side = Vector3CrossProduct(face, ax);
    Vector3 mid = Vector3Scale(Vector3Add(a, b), 0.5f);
    float w = r * 2;
    Matrix m{};
    m.m0 = face.x * w;  m.m1 = face.y * w;  m.m2 = face.z * w;
    m.m4 = ax.x * len;  m.m5 = ax.y * len;  m.m6 = ax.z * len;
    m.m8 = side.x * w;  m.m9 = side.y * w;  m.m10 = side.z * w;
    m.m12 = mid.x;      m.m13 = mid.y;      m.m14 = mid.z;  m.m15 = 1;
    R->shape(SH_TUBE, m, c, tx);
    RET_NONE();
}

// ---------- canvases: textures painted while the game runs ----------
bool f_canvas(int argc, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_str);
    PY_CHECK_ARG_TYPE(1, tp_int);
    PY_CHECK_ARG_TYPE(2, tp_int);
    GETC(3, c);
    int id = R->canvas(py_tostr(py_arg(0)), (int)py_toint(py_arg(1)), (int)py_toint(py_arg(2)), c);
    py_newint(py_retval(), id);
    return true;
}

bool f_paint(int argc, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_str);
    GETF(1, x); GETF(2, y); GETF(3, r); GETC(4, c);
    if (!R->paint(py_tostr(py_arg(0)), x, y, r, c))
        return ValueError("no canvas named '%s': make it with canvas() first", py_tostr(py_arg(0)));
    RET_NONE();
}

// ---------- ground: a diggable heightfield with sliding loose dirt ----------
bool f_ground(int argc, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_int);
    PY_CHECK_ARG_TYPE(1, tp_int);
    GETF(2, cell); GETF(3, x); GETF(4, z); GETF(5, h); GETF(6, floor); GETF(7, angle);
    ground::make((int)py_toint(py_arg(0)), (int)py_toint(py_arg(1)), cell, x, z, h, floor, angle);
    RET_NONE();
}
bool f_ground_colors(int argc, py_StackRef argv) {
    GETC(0, top); GETC(1, loose);
    ground::setColors(top, loose);
    RET_NONE();
}
bool f_ground_layer(int argc, py_StackRef argv) {
    GETF(0, depth); GETC(1, c);
    ground::addLayer(depth, c);
    RET_NONE();
}
bool f_ground_h(int argc, py_StackRef argv) {
    GETF(0, x); GETF(1, z);
    py_newfloat(py_retval(), ground::height(x, z));
    return true;
}
bool f_ground_solid(int argc, py_StackRef argv) {
    GETF(0, x); GETF(1, z);
    py_newfloat(py_retval(), ground::solid(x, z));
    return true;
}
bool f_ground_loose(int argc, py_StackRef argv) {
    GETF(0, x); GETF(1, z);
    py_newfloat(py_retval(), ground::loose(x, z));
    return true;
}
bool f_ground_dig(int argc, py_StackRef argv) {
    GETF(0, x); GETF(1, y); GETF(2, z); GETF(3, r); GETF(4, vol);
    float bank, loose;
    ground::dig(x, y, z, r, vol, &bank, &loose);
    py_newtuple(py_retval(), 2);
    py_newfloat(py_r0(), bank);
    py_tuple_setitem(py_retval(), 0, py_r0());
    py_newfloat(py_r0(), loose);
    py_tuple_setitem(py_retval(), 1, py_r0());
    return true;
}
bool f_ground_dump(int argc, py_StackRef argv) {
    GETF(0, x); GETF(1, z); GETF(2, vol); GETF(3, r);
    py_newfloat(py_retval(), ground::dump(x, z, r, vol));
    return true;
}
bool f_ground_settle(int argc, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_int);
    py_newint(py_retval(), ground::settle((int)py_toint(py_arg(0))));
    return true;
}
bool f_ground_ray(int argc, py_StackRef argv) {
    GETF(0, x); GETF(1, y); GETF(2, z); GETF(3, dx); GETF(4, dy); GETF(5, dz); GETF(6, dist);
    Vector3 h;
    if (!ground::ray({x, y, z}, {dx, dy, dz}, dist, &h)) RET_NONE();
    py_newtuple(py_retval(), 3);
    const float v[3] = {h.x, h.y, h.z};
    for (int i = 0; i < 3; i++) {
        py_newfloat(py_r0(), v[i]);
        py_tuple_setitem(py_retval(), i, py_r0());
    }
    return true;
}
bool f_ground_pile(int argc, py_StackRef argv) {
    GETF(0, mn);
    ground::Pile p = ground::pile(mn);
    const float v[5] = {p.height, p.x, p.z, p.width, p.volume};
    py_newtuple(py_retval(), 5);
    for (int i = 0; i < 5; i++) {
        py_newfloat(py_r0(), v[i]);
        py_tuple_setitem(py_retval(), i, py_r0());
    }
    return true;
}
bool f_ground_hole(int, py_StackRef) {
    float d, v;
    ground::hole(&d, &v);
    py_newtuple(py_retval(), 2);
    py_newfloat(py_r0(), d);
    py_tuple_setitem(py_retval(), 0, py_r0());
    py_newfloat(py_r0(), v);
    py_tuple_setitem(py_retval(), 1, py_r0());
    return true;
}
bool f_ground_slides(int, py_StackRef) {
    std::vector<ground::Slide> sl = ground::slides();
    py_newlistn(py_retval(), (int)sl.size());
    for (int i = 0; i < (int)sl.size(); i++) {
        const float v[6] = {sl[i].x, sl[i].y, sl[i].z, sl[i].dx, sl[i].dz, sl[i].amount};
        py_Ref t = py_list_getitem(py_retval(), i);
        py_newtuple(t, 6);
        for (int j = 0; j < 6; j++) {
            py_newfloat(py_r0(), v[j]);
            py_tuple_setitem(t, j, py_r0());
        }
    }
    return true;
}
bool f_ground_draw(int argc, py_StackRef argv) {
    GETT(0, tx);
    ground::draw(*R, tx);
    RET_NONE();
}

// ---------- saved games: kept in your profile (Documents/PYX/profiles/default/saves/<disc>/), never in the disc ----------
bool saveNameOk(const std::string& n) {
    if (n.empty() || n.size() > 40) return false;
    for (char c : n)
        if (!(std::isalnum((unsigned char)c) || c == '_' || c == '-')) return false;
    return true;
}
std::filesystem::path saveDir() {
    std::filesystem::path d = profile::dir();
    if (d.empty()) return d;
    return d / "saves" / std::filesystem::path(GetWorkingDirectory()).filename();
}
std::filesystem::path savePath(const std::string& name, const char* ext) {
    std::filesystem::path d = saveDir();
    if (d.empty()) return d;
    return d / (name + ext);
}
bool f_save_write(int argc, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_str);
    PY_CHECK_ARG_TYPE(1, tp_str);
    std::string name = py_tostr(py_arg(0));
    if (!saveNameOk(name)) return ValueError("save names are letters, digits, _ and - (got '%s')", name.c_str());
    std::filesystem::path p = savePath(name, ".txt");
    bool ok = false;
    if (!p.empty()) {
        std::error_code ec;
        std::filesystem::create_directories(p.parent_path(), ec);
        std::filesystem::path tmp = p;
        tmp += ".tmp";
        {
            std::ofstream out(tmp, std::ios::binary);
            out << py_tostr(py_arg(1));
            ok = (bool)out;
        }
        // written whole first, then swapped in: a crash mid-save never leaves half a save
        if (ok) {
            std::filesystem::rename(tmp, p, ec);
            ok = !ec;
        }
    }
    py_newbool(py_retval(), ok);
    return true;
}
bool f_save_read(int argc, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_str);
    std::string name = py_tostr(py_arg(0));
    if (!saveNameOk(name)) return ValueError("save names are letters, digits, _ and - (got '%s')", name.c_str());
    std::filesystem::path p = savePath(name, ".txt");
    std::ifstream in(p, std::ios::binary);
    if (p.empty() || !in) RET_NONE();
    std::stringstream ss;
    ss << in.rdbuf();
    py_newstr(py_retval(), ss.str().c_str());
    return true;
}
bool f_save_exists(int argc, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_str);
    std::string name = py_tostr(py_arg(0));
    std::error_code ec;
    bool ok = saveNameOk(name) && !saveDir().empty() && std::filesystem::exists(savePath(name, ".txt"), ec);
    py_newbool(py_retval(), ok);
    return true;
}
bool f_save_delete(int argc, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_str);
    std::string name = py_tostr(py_arg(0));
    if (!saveNameOk(name)) return ValueError("save names are letters, digits, _ and - (got '%s')", name.c_str());
    std::error_code ec;
    if (!saveDir().empty()) {
        std::filesystem::remove(savePath(name, ".txt"), ec);
        std::filesystem::remove(savePath(name, ".ground"), ec);
    }
    RET_NONE();
}
bool f_ground_save(int argc, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_str);
    std::string name = py_tostr(py_arg(0));
    if (!saveNameOk(name)) return ValueError("save names are letters, digits, _ and - (got '%s')", name.c_str());
    std::filesystem::path p = savePath(name, ".ground");
    bool ok = false;
    if (!p.empty()) {
        std::error_code ec;
        std::filesystem::create_directories(p.parent_path(), ec);
        ok = ground::saveTo(p.string());
    }
    py_newbool(py_retval(), ok);
    return true;
}
bool f_ground_load(int argc, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_str);
    std::string name = py_tostr(py_arg(0));
    if (!saveNameOk(name)) return ValueError("save names are letters, digits, _ and - (got '%s')", name.c_str());
    std::filesystem::path p = savePath(name, ".ground");
    py_newbool(py_retval(), !p.empty() && ground::loadFrom(p.string()));
    return true;
}

// ---------- sound ----------
audio::Buffer getSound(const std::string& name, bool loop) {
    std::string key = loop ? name + "@loop" : name;
    auto it = soundCache.find(key);
    if (it != soundCache.end()) return it->second;
    std::error_code ec;
    std::string wavPath = "sounds/" + name + ".wav";
    if (!std::filesystem::exists(wavPath, ec)) {
        std::string libWav = findLibFile("sounds/" + name + ".wav");
        wavPath = libWav;
    }
    if (!wavPath.empty()) {
        if (auto buf = audio::loadWav(wavPath)) {
            soundCache[key] = buf;
            return buf;
        }
    }
    SoundDef s;
    bool loaded = s.load(soundPath(name));
    if (!loaded) {
        std::string libSfx = findLibFile("sounds/" + name + ".txt");
        if (!libSfx.empty()) loaded = s.load(libSfx);
    }
    if (!loaded) return nullptr;
    auto buf = std::make_shared<const std::vector<float>>(s.render(loop));
    soundCache[key] = buf;
    return buf;
}

bool f_sfx(int argc, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_str);
    GETF(1, vol);
    audio::Buffer b = getSound(py_tostr(py_arg(0)), false);
    if (!b) return ValueError("no sound named '%s' (sounds/%s.txt)", py_tostr(py_arg(0)), py_tostr(py_arg(0)));
    audio::play(b, false, false, vol);
    RET_NONE();
}

bool f_music(int argc, py_StackRef argv) {
    bool anyLayer = py_isnone(py_arg(2));
    int layer = 0;
    if (!anyLayer) { PY_CHECK_ARG_TYPE(2, tp_int); layer = (int)py_toint(py_arg(2)); }
    if (py_isnone(py_arg(0))) {
        if (anyLayer) audio::stopMusic();
        else audio::stopLayer(layer);
        RET_NONE();
    }
    PY_CHECK_ARG_TYPE(0, tp_str);
    GETF(1, vol);
    audio::Buffer b = getSound(py_tostr(py_arg(0)), true);
    if (!b) return ValueError("no sound named '%s' (sounds/%s.txt)", py_tostr(py_arg(0)), py_tostr(py_arg(0)));
    audio::playLayer(b, layer, vol);
    RET_NONE();
}

bool f_music_vol(int argc, py_StackRef argv) {
    GETF(0, vol);
    PY_CHECK_ARG_TYPE(1, tp_int);
    audio::layerVolume((int)py_toint(py_arg(1)), vol);
    RET_NONE();
}

bool f_music_time(int, py_StackRef) {
    py_newfloat(py_retval(), audio::musicTime());
    return true;
}

bool f_stop_sounds(int, py_StackRef) { audio::stopAll(); RET_NONE(); }

// ---------- particles ----------
// burst = a puff of COUNT particles; emit = RATE per second, called every frame
bool spawnFx(py_StackRef argv, bool stream) {
    PY_CHECK_ARG_TYPE(0, tp_str);
    GETF(1, x); GETF(2, y); GETF(3, z); GETF(4, s); GETF(5, yaw);
    std::string name = py_tostr(py_arg(0));
    auto it = fxCache.find(name);
    if (it == fxCache.end()) {
        auto d = std::make_shared<EffectDef>();
        if (!d->load(fxPath(name))) return ValueError("no effect named '%s' (particles/%s.txt)", name.c_str(), name.c_str());
        it = fxCache.emplace(name, d).first;
    }
    if (stream) particles.stream(it->second, std::min(GetFrameTime(), 0.1f), {x, y, z}, s, yaw);
    else particles.spawn(it->second, (int)it->second->count, {x, y, z}, s, yaw);
    RET_NONE();
}
bool f_burst(int, py_StackRef argv) { return spawnFx(argv, false); }
bool f_emit(int, py_StackRef argv) { return spawnFx(argv, true); }
bool f_clear_fx(int, py_StackRef) { particles.clear(); RET_NONE(); }

const PyxModel* getModel(const std::string& name) {
    auto it = pyxModels.find(name);
    if (it == pyxModels.end()) {
        PyxModel pm;
        if (!pm.load(modelPath(name))) return nullptr;
        it = pyxModels.emplace(name, std::move(pm)).first;
    }
    return &it->second;
}

// ---------- physics ----------
// The map's solid brushes become walls, and its PHYSICS brushes become bodies.
void loadPhysics() {
    world.clear();
    for (size_t i = 0; i < gameMap.brushes.size(); i++) {
        Brush& b = gameMap.brushes[i];
        b.live = b.hidden = false;
        if (b.mass <= 0) {
            if (b.solid) world.addStatic(b.min, b.max(), (int)i);
            continue;
        }
        Vector3 half = Vector3Scale(b.size, 0.5f);
        int id = world.spawn(phys::BOX, Vector3Add(b.min, half), half, b.mass);
        if (!id) continue;
        phys::Body* p = world.get(id);
        p->brush = (int)i;
        b.live = true;
        b.xf = MatrixIdentity();
    }
}

void syncBrushes() {
    for (Brush& b : gameMap.brushes)
        if (b.live) b.hidden = true;  // unless a body still owns it
    for (const phys::Body& p : world.bodies()) {
        if (!p.used || p.brush < 0) continue;
        Brush& b = gameMap.brushes[p.brush];
        Vector3 c = Vector3Add(b.min, Vector3Scale(b.size, 0.5f));
        b.xf = MatrixMultiply(MatrixTranslate(-c.x, -c.y, -c.z), p.transform());
        b.hidden = false;
    }
}

phys::Body* bodyArg(py_StackRef argv, int i) {
    if (!py_checktype(py_arg(i), tp_int)) return nullptr;
    phys::Body* b = world.get((int)py_toint(py_arg(i)));
    if (!b) ValueError("that body was removed");
    return b;
}
#define GETB(i, name) phys::Body* name = bodyArg(argv, i); if (!name) return false

bool finite(std::initializer_list<float> v) {
    for (float f : v)
        if (!std::isfinite(f) || std::fabs(f) > 1e6f) return false;
    return true;
}
#define CHECK_FINITE(...) if (!finite({__VA_ARGS__})) return ValueError("physics numbers must be finite and reasonable")

// _body_new(kind, x, y, z, hx, hy, hz, mass, color, tex, model, bounce, friction)
bool f_body_new(int, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_int);
    int kind = (int)py_toint(py_arg(0));
    GETF(1, x); GETF(2, y); GETF(3, z); GETF(4, hx); GETF(5, hy); GETF(6, hz); GETF(7, mass); GETC(8, c);
    GETF(11, bounce); GETF(12, friction);
    CHECK_FINITE(x, y, z, hx, hy, hz, mass, bounce, friction);
    if (hx <= 0 || hy <= 0 || hz <= 0) return ValueError("a body's size must be more than 0");
    if (mass < 0) return ValueError("mass can't be negative (0 = doesn't move)");
    std::string tex, model;
    if (py_isstr(py_arg(9))) tex = py_tostr(py_arg(9));
    if (py_isstr(py_arg(10))) {
        model = py_tostr(py_arg(10));
        if (!getModel(model)) return ValueError("no model named '%s' (models/%s.txt)", model.c_str(), model.c_str());
    }
    int id = world.spawn((phys::Kind)kind, {x, y, z}, {hx, hy, hz}, mass);
    if (!id) return ValueError("too many bodies (the most is %d)", phys::World::MAX);
    phys::Body* b = world.get(id);
    b->color = c;
    b->tex = tex;
    b->model = model;
    b->bounce = std::clamp(bounce, 0.0f, 1.0f);
    b->friction = std::max(friction, 0.0f);
    py_newint(py_retval(), id);
    return true;
}

// a character's position is its feet; everything else is the center
float footOffset(const phys::Body& b) { return b.kind == phys::CHAR ? b.half.y : 0; }

// 0-2 position, 3-5 velocity, 6-8 spin (degrees/s), 9 yaw, 10 mass, 11 bounce, 12 friction, 13-15 up direction
bool f_body_get(int, py_StackRef argv) {
    GETB(0, b);
    PY_CHECK_ARG_TYPE(1, tp_int);
    float v = 0;
    Vector3 fwd = Vector3RotateByQuaternion({0, 0, -1}, b->q), up = Vector3RotateByQuaternion({0, 1, 0}, b->q);
    switch ((int)py_toint(py_arg(1))) {
        case 0: v = b->pos.x; break;
        case 1: v = b->pos.y - footOffset(*b); break;
        case 2: v = b->pos.z; break;
        case 3: v = b->vel.x; break;
        case 4: v = b->vel.y; break;
        case 5: v = b->vel.z; break;
        case 6: v = b->w.x * RAD2DEG; break;
        case 7: v = b->w.y * RAD2DEG; break;
        case 8: v = b->w.z * RAD2DEG; break;
        case 9: v = std::atan2(fwd.x, -fwd.z) * RAD2DEG; break;
        case 10: v = b->mass; break;
        case 11: v = b->bounce; break;
        case 12: v = b->friction; break;
        case 13: v = up.x; break;
        case 14: v = up.y; break;
        case 15: v = up.z; break;
    }
    py_newfloat(py_retval(), v);
    return true;
}

bool f_body_set(int, py_StackRef argv) {
    GETB(0, b);
    PY_CHECK_ARG_TYPE(1, tp_int);
    GETF(2, v);
    CHECK_FINITE(v);
    Vector3 p = b->pos;
    switch ((int)py_toint(py_arg(1))) {
        case 0: world.teleport(*b, {v, p.y, p.z}); break;
        case 1: world.teleport(*b, {p.x, v + footOffset(*b), p.z}); break;
        case 2: world.teleport(*b, {p.x, p.y, v}); break;
        case 3: b->vel.x = v; world.wake(*b); break;
        case 4: b->vel.y = v; world.wake(*b); break;
        case 5: b->vel.z = v; world.wake(*b); break;
        case 6: if (b->kind != phys::CHAR) { b->w.x = v * DEG2RAD; world.wake(*b); } break;
        case 7: if (b->kind != phys::CHAR) { b->w.y = v * DEG2RAD; world.wake(*b); } break;
        case 8: if (b->kind != phys::CHAR) { b->w.z = v * DEG2RAD; world.wake(*b); } break;
        case 9:
            if (b->kind != phys::CHAR) { b->q = QuaternionFromAxisAngle({0, 1, 0}, -v * DEG2RAD); world.wake(*b); }
            break;
        case 11: b->bounce = std::clamp(v, 0.0f, 1.0f); break;
        case 12: b->friction = std::max(v, 0.0f); break;
    }
    RET_NONE();
}

bool f_body_flag(int, py_StackRef argv) {  // 0 exists, 1 on ground, 2 asleep
    PY_CHECK_ARG_TYPE(0, tp_int);
    PY_CHECK_ARG_TYPE(1, tp_int);
    phys::Body* b = world.get((int)py_toint(py_arg(0)));
    int k = (int)py_toint(py_arg(1));
    py_newbool(py_retval(), b && (k == 0 || (k == 1 ? b->ground : b->asleep)));
    return true;
}

bool f_body_push(int, py_StackRef argv) {
    GETB(0, b);
    GETF(1, x); GETF(2, y); GETF(3, z);
    CHECK_FINITE(x, y, z);
    Vector3 at = b->pos;
    if (!py_isnone(py_arg(4))) {
        GETF(4, ax); GETF(5, ay); GETF(6, az);
        CHECK_FINITE(ax, ay, az);
        at = {ax, ay, az};
    }
    world.impulse(*b, {x, y, z}, at);
    RET_NONE();
}

bool f_body_move(int, py_StackRef argv) {  // follow = glide there this frame, pushing things
    GETB(0, b);
    GETF(1, x); GETF(2, y); GETF(3, z);
    CHECK_FINITE(x, y, z);
    Vector3 p{x, y + footOffset(*b), z};
    if (py_tobool(py_arg(4))) world.follow(*b, p);
    else world.teleport(*b, p);
    RET_NONE();
}

bool f_body_color(int, py_StackRef argv) { GETB(0, b); GETC(1, c); b->color = c; RET_NONE(); }

bool f_body_remove(int, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_int);
    world.remove((int)py_toint(py_arg(0)));
    RET_NONE();
}

bool f_body_hits(int, py_StackRef argv) {  // [(other id or 0, speed), ...]
    GETB(0, b);
    py_newlist(py_retval());
    for (const phys::Hit& h : b->hits) {
        py_newtuple(py_r0(), 2);
        py_newint(py_r1(), h.other); py_tuple_setitem(py_r0(), 0, py_r1());
        py_newfloat(py_r1(), h.speed); py_tuple_setitem(py_r0(), 1, py_r1());
        py_list_append(py_retval(), py_r0());
    }
    return true;
}

bool f_body_ids(int, py_StackRef argv) {  // True = only the map's PHYSICS brushes
    bool mapOnly = py_tobool(py_arg(0));
    py_newlist(py_retval());
    for (const phys::Body& b : world.bodies()) {
        if (!b.used || (mapOnly && b.brush < 0)) continue;
        py_newint(py_r0(), b.id);
        py_list_append(py_retval(), py_r0());
    }
    return true;
}

void drawBody(const phys::Body& b) {
    if (b.brush >= 0) return;  // map_draw() draws these
    Matrix mt = b.transform();
    if (!b.model.empty()) {  // models stand on their origin
        if (const PyxModel* pm = getModel(b.model))
            pm->draw(*R, MatrixMultiply(MatrixTranslate(0, -(b.kind == phys::BALL ? b.half.x : b.half.y), 0), mt), b.color);
        return;
    }
    Vector3 s = Vector3Scale(b.half, 2);
    if (b.kind != phys::BOX) s = {b.half.x * 2, (b.kind == phys::CHAR ? b.half.y : b.half.x) * 2, b.half.x * 2};
    int shape = b.kind == phys::BOX ? SH_BOX : b.kind == phys::BALL ? SH_BALL : SH_CYL;
    R->shape(shape, MatrixMultiply(MatrixScale(s.x, s.y, s.z), mt), b.color, R->texId(b.tex));
}

bool f_body_draw(int, py_StackRef argv) { GETB(0, b); drawBody(*b); RET_NONE(); }
bool f_draw_bodies(int, py_StackRef) {
    for (const phys::Body& b : world.bodies())
        if (b.used && (b.kind != phys::CHAR || !b.model.empty())) drawBody(b);  // you draw your own characters
    RET_NONE();
}

void clearRagdolls();
bool f_clear_bodies(int, py_StackRef) {
    float g = world.gravity;
    clearRagdolls();
    loadPhysics();
    world.gravity = g;
    RET_NONE();
}
bool f_gravity(int, py_StackRef argv) {
    GETF(0, g);
    CHECK_FINITE(g);
    world.gravity = g;
    for (phys::Body& b : const_cast<std::vector<phys::Body>&>(world.bodies()))
        if (b.used) world.wake(b);
    RET_NONE();
}

// ---------- ragdolls ----------
// A posed PYX model turned into loose bodies: one box per group that has parts, pinned to its parent's box at
// the group's pivot. Small groups (hands) and empty ones ride along rigidly on their parent's box. Boxes of
// the same ragdoll don't collide with each other (they start overlapping at the joints), only with the map
// and other bodies. Drawing puts every part back on its group's box.
struct RagGroup {
    int owner;      // the group whose body carries this one
    Matrix rel;     // this group's matrix relative to the owner's (identity for owners)
    Vector3 center; // owners: the box center in the model's rest space
    int body = 0;   // owners: the body id
};
struct Ragdoll {
    std::string model;
    float scale = 1;
    std::vector<RagGroup> groups;
    std::vector<int> bodies;  // ids, the root's first
};
std::unordered_map<int, Ragdoll> ragdolls;
int nextRagdoll = 1;
void clearRagdolls() { ragdolls.clear(); }  // their bodies go with the world

// rotation part of a matrix with uniform scale s
Matrix rotationOf(Matrix m, float s) {
    Matrix r = MatrixIdentity();
    r.m0 = m.m0 / s; r.m1 = m.m1 / s; r.m2 = m.m2 / s;
    r.m4 = m.m4 / s; r.m5 = m.m5 / s; r.m6 = m.m6 / s;
    r.m8 = m.m8 / s; r.m9 = m.m9 / s; r.m10 = m.m10 / s;
    return r;
}

// _ragdoll_new(model, x, y, z, s, ry, anim, t, mass, vx, vy, vz, stiff) -> id
bool f_ragdoll_new(int, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_str);
    GETF(1, x); GETF(2, y); GETF(3, z); GETF(4, s); GETF(5, ry);
    GETF(7, at); GETF(8, mass); GETF(9, vx); GETF(10, vy); GETF(11, vz);
    CHECK_FINITE(x, y, z, s, ry, at, mass, vx, vy, vz);
    if (s <= 0 || mass <= 0) return ValueError("a ragdoll needs a size and a mass above 0");
    std::string name = py_tostr(py_arg(0));
    const PyxModel* pm = getModel(name);
    if (!pm) return ValueError("no model named '%s' (models/%s.txt)", name.c_str(), name.c_str());
    if (pm->groups.empty()) return ValueError("model '%s' has no groups to make a ragdoll from", name.c_str());
    const Anim* anim = nullptr;
    if (!py_isnone(py_arg(6))) {
        PY_CHECK_ARG_TYPE(6, tp_str);
        anim = pm->anim(py_tostr(py_arg(6)));
        if (!anim) return ValueError("model '%s' has no animation '%s'", name.c_str(), py_tostr(py_arg(6)));
    }
    Matrix base = MatrixMultiply(MatrixMultiply(MatrixScale(s, s, s), MatrixRotateY(-ry * DEG2RAD)), MatrixTranslate(x, y, z));
    std::vector<Matrix> gm = pm->groupMatrices(anim, at);
    size_t n = pm->groups.size();
    int root = -1;
    for (size_t i = 0; i < n; i++)
        if (pm->groupIndex(pm->groups[i].parent) < 0) { root = (int)i; break; }
    if (root < 0) root = 0;

    // stiff=[group names]: joints that don't bend (knees, elbows); those groups ride rigidly on their parent
    std::vector<bool> stiff(n, false);
    if (!py_isnone(py_arg(12))) {
        if (!py_islist(py_arg(12)) && !py_istuple(py_arg(12))) return TypeError("stiff must be a list of group names");
        bool tup = py_istuple(py_arg(12));
        int len = tup ? py_tuple_len(py_arg(12)) : py_list_len(py_arg(12));
        for (int i = 0; i < len; i++) {
            py_Ref v = tup ? py_tuple_getitem(py_arg(12), i) : py_list_getitem(py_arg(12), i);
            if (!py_isstr(v)) return TypeError("stiff must be a list of group names");
            int g = pm->groupIndex(py_tostr(v));
            if (g < 0) return ValueError("stiff: model '%s' has no group '%s'", name.c_str(), py_tostr(v));
            stiff[g] = true;
        }
    }
    // each group's parts in the rest pose: a box around them
    auto corners = [&](int g, Matrix extra, Vector3& l, Vector3& h) {
        for (const Part& p : pm->parts) {
            int pg = pm->groupIndex(p.group);
            if ((pg < 0 ? root : pg) != g) continue;  // loose parts ride on the root
            Matrix m = MatrixMultiply(partMatrix(p), extra);
            for (int c = 0; c < 8; c++) {
                Vector3 v = Vector3Transform({c & 1 ? 0.5f : -0.5f, c & 2 ? 0.5f : -0.5f, c & 4 ? 0.5f : -0.5f}, m);
                l = Vector3Min(l, v);
                h = Vector3Max(h, v);
            }
        }
    };
    std::vector<Vector3> lo(n, {1e9f, 1e9f, 1e9f}), hi(n, {-1e9f, -1e9f, -1e9f});
    for (size_t i = 0; i < n; i++) corners((int)i, MatrixIdentity(), lo[i], hi[i]);
    std::vector<bool> owns(n, false);
    for (size_t i = 0; i < n; i++) {
        if (lo[i].x > hi[i].x) continue;
        Vector3 d = Vector3Scale(Vector3Subtract(hi[i], lo[i]), s);
        // too small to be worth a body of its own (a hand), or stiff: it rides on its parent
        owns[i] = (int)i == root || (d.x * d.y * d.z > 0.0025f && !stiff[i]);
    }
    Ragdoll rd;
    rd.model = name;
    rd.scale = s;
    rd.groups.resize(n);
    for (size_t i = 0; i < n; i++) {
        rd.groups[i].owner = (int)i;
        rd.groups[i].rel = MatrixIdentity();
    }
    // riders: on the nearest owner above them, as they are in this pose; their parts widen the owner's box
    for (size_t i = 0; i < n; i++) {
        if (owns[i]) continue;
        int o = pm->groupIndex(pm->groups[i].parent);
        for (int guard = 0; o >= 0 && !owns[o] && guard < (int)n; guard++) o = pm->groupIndex(pm->groups[o].parent);
        if (o < 0) o = root;
        rd.groups[i].owner = o;
        rd.groups[i].rel = MatrixMultiply(gm[i], MatrixInvert(gm[o]));
    }
    for (size_t i = 0; i < n; i++)
        if (!owns[i]) corners((int)i, rd.groups[i].rel, lo[rd.groups[i].owner], hi[rd.groups[i].owner]);
    float vol = 0;
    for (size_t i = 0; i < n; i++)
        if (owns[i]) {
            Vector3 d = Vector3Scale(Vector3Subtract(hi[i], lo[i]), s);
            vol += d.x * d.y * d.z;
        }
    int tag = nextRagdoll;  // the bodies of one ragdoll don't collide with each other
    // owners first: make their bodies
    for (size_t i = 0; i < n; i++) {
        RagGroup& g = rd.groups[i];
        if (!owns[i]) continue;
        g.center = Vector3Scale(Vector3Add(lo[i], hi[i]), 0.5f);
        Vector3 half = Vector3Scale(Vector3Subtract(hi[i], lo[i]), 0.5f * s);
        half = Vector3Max(half, {0.03f, 0.03f, 0.03f});
        Matrix w = MatrixMultiply(gm[i], base);  // rest-space part -> world
        Vector3 pos = Vector3Transform(g.center, w);
        Vector3 d = Vector3Scale(Vector3Subtract(hi[i], lo[i]), s);
        int id = world.spawn(phys::BOX, pos, half, std::max(0.5f, mass * d.x * d.y * d.z / vol));
        if (!id) {
            for (int b : rd.bodies) world.remove(b);
            return ValueError("too many bodies for a ragdoll (the most is %d)", phys::World::MAX);
        }
        phys::Body* b = world.get(id);
        b->q = QuaternionNormalize(QuaternionFromMatrix(rotationOf(w, s)));
        b->vel = {vx, vy, vz};
        b->nocollide = tag;
        b->friction = 0.8f;
        b->bounce = 0.05f;
        g.body = id;
        if ((int)i == root) rd.bodies.insert(rd.bodies.begin(), id);
        else rd.bodies.push_back(id);
    }
    // pins: each owner to its parent's owner, at its pivot
    for (size_t i = 0; i < n; i++) {
        if (!owns[i] || (int)i == root) continue;
        int p = pm->groupIndex(pm->groups[i].parent);
        if (p < 0) continue;
        int o = rd.groups[p].owner;
        Vector3 pv = Vector3Transform(pm->groups[i].pivot, MatrixMultiply(gm[i], base));
        world.joint(rd.groups[i].body, rd.groups[o].body, pv);
    }
    int id = nextRagdoll++;
    ragdolls[id] = std::move(rd);
    py_newint(py_retval(), id);
    return true;
}

Ragdoll* ragdollArg(py_StackRef argv) {
    if (!py_checktype(py_arg(0), tp_int)) return nullptr;
    auto it = ragdolls.find((int)py_toint(py_arg(0)));
    if (it == ragdolls.end()) { ValueError("that ragdoll was removed"); return nullptr; }
    return &it->second;
}
#define GETRAG(name) Ragdoll* name = ragdollArg(argv); if (!name) return false

bool f_ragdoll_draw(int, py_StackRef argv) {
    GETRAG(rd); GETC(1, c);
    const PyxModel* pm = getModel(rd->model);
    if (!pm) RET_NONE();
    float s = rd->scale;
    std::vector<Matrix> gm(rd->groups.size());
    for (size_t i = 0; i < rd->groups.size(); i++) {  // owners: rest space -> their box, wherever it is now
        const RagGroup& g = rd->groups[i];
        if (g.owner != (int)i) continue;
        const phys::Body* b = world.get(g.body);
        if (!b) RET_NONE();
        gm[i] = MatrixMultiply(MatrixMultiply(MatrixTranslate(-g.center.x, -g.center.y, -g.center.z), MatrixScale(s, s, s)),
                               b->transform());
    }
    for (size_t i = 0; i < rd->groups.size(); i++) {
        const RagGroup& g = rd->groups[i];
        if (g.owner != (int)i) gm[i] = MatrixMultiply(g.rel, gm[g.owner]);
    }
    pm->drawPosed(*R, MatrixIdentity(), c, gm);
    RET_NONE();
}

bool f_ragdoll_bodies(int, py_StackRef argv) {  // [ids], the root's first
    GETRAG(rd);
    py_newlist(py_retval());
    for (int b : rd->bodies) {
        py_newint(py_r0(), b);
        py_list_append(py_retval(), py_r0());
    }
    return true;
}

bool f_ragdoll_of(int, py_StackRef argv) {  // the ragdoll a body belongs to, or 0
    PY_CHECK_ARG_TYPE(0, tp_int);
    int b = (int)py_toint(py_arg(0));
    for (auto& [id, rd] : ragdolls)
        for (int x : rd.bodies)
            if (x == b) { py_newint(py_retval(), id); return true; }
    py_newint(py_retval(), 0);
    return true;
}

bool f_ragdoll_remove(int, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_int);
    auto it = ragdolls.find((int)py_toint(py_arg(0)));
    if (it == ragdolls.end()) RET_NONE();
    for (int b : it->second.bodies) world.remove(b);
    ragdolls.erase(it);
    RET_NONE();
}

bool f_joint(int, py_StackRef argv) {
    GETB(0, a);
    PY_CHECK_ARG_TYPE(1, tp_int);
    int other = (int)py_toint(py_arg(1));
    if (other && !bodyArg(argv, 1)) return false;
    GETF(2, x); GETF(3, y); GETF(4, z);
    CHECK_FINITE(x, y, z);
    int id = world.joint(a->id, other, {x, y, z});
    if (!id) return ValueError("can't join a body to itself");
    py_newint(py_retval(), id);
    return true;
}
bool f_unjoint(int, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_int);
    world.unjoint((int)py_toint(py_arg(0)));
    RET_NONE();
}

bool f_explode(int, py_StackRef argv) {
    GETF(0, x); GETF(1, y); GETF(2, z); GETF(3, r); GETF(4, p);
    CHECK_FINITE(x, y, z, r, p);
    world.explode({x, y, z}, r, p);
    RET_NONE();
}

bool f_raycast(int, py_StackRef argv) {  // None or (id, dist, x, y, z, nx, ny, nz)
    GETF(0, x); GETF(1, y); GETF(2, z); GETF(3, dx); GETF(4, dy); GETF(5, dz); GETF(6, dist);
    PY_CHECK_ARG_TYPE(7, tp_int);
    phys::RayHit h;
    if (!world.raycast({x, y, z}, {dx, dy, dz}, dist, (int)py_toint(py_arg(7)), h)) RET_NONE();
    const float v[7] = {h.dist, h.point.x, h.point.y, h.point.z, h.normal.x, h.normal.y, h.normal.z};
    py_newtuple(py_retval(), 8);
    py_newint(py_r0(), h.id);
    py_tuple_setitem(py_retval(), 0, py_r0());
    for (int i = 0; i < 7; i++) {
        py_newfloat(py_r0(), v[i]);
        py_tuple_setitem(py_retval(), i + 1, py_r0());
    }
    return true;
}

bool f_anim_length(int argc, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_str);
    PY_CHECK_ARG_TYPE(1, tp_str);
    const PyxModel* pm = getModel(py_tostr(py_arg(0)));
    if (!pm) return ValueError("no model named '%s'", py_tostr(py_arg(0)));
    const Anim* a = pm->anim(py_tostr(py_arg(1)));
    if (!a) return ValueError("model '%s' has no animation '%s'", py_tostr(py_arg(0)), py_tostr(py_arg(1)));
    py_newfloat(py_retval(), a->length);
    return true;
}

bool f_model(int argc, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_str);
    GETF(1, x); GETF(2, y); GETF(3, z); GETF(4, s); GETF(5, ry); GETC(6, c);
    std::string name = py_tostr(py_arg(0));
    if (name.find('.') == std::string::npos) {
        // A PYX model made in the MODEL tab
        const PyxModel* pm = getModel(name);
        if (!pm) return ValueError("no model named '%s' (models/%s.txt)", name.c_str(), name.c_str());
        const Anim* anim = nullptr;
        if (!py_isnone(py_arg(7))) {
            PY_CHECK_ARG_TYPE(7, tp_str);
            anim = pm->anim(py_tostr(py_arg(7)));
            if (!anim) return ValueError("model '%s' has no animation '%s'", name.c_str(), py_tostr(py_arg(7)));
        }
        GETF(8, at);
        // layer=: a second animation for the groups it has keys for (legs walk, arms aim)
        const Anim* layer = nullptr;
        if (!py_isnone(py_arg(9))) {
            PY_CHECK_ARG_TYPE(9, tp_str);
            layer = pm->anim(py_tostr(py_arg(9)));
            if (!layer) return ValueError("model '%s' has no animation '%s'", name.c_str(), py_tostr(py_arg(9)));
        }
        GETF(10, lt);
        // pose={"group": (rx, ry, rz)}: extra turns on top of the animation, in degrees
        struct PoseCtx { const PyxModel* m; std::vector<PyxModel::PoseTurn> turns; std::string err; } pc{pm, {}, {}};
        if (!py_isnone(py_arg(11))) {
            PY_CHECK_ARG_TYPE(11, tp_dict);
            bool ok = py_dict_apply(py_arg(11), [](py_Ref k, py_Ref v, void* ctx) -> bool {
                auto* p = (PoseCtx*)ctx;
                if (!py_isstr(k)) return TypeError("pose keys must be group names");
                int g = p->m->groupIndex(py_tostr(k));
                if (g < 0) return ValueError("pose: no group named '%s'", py_tostr(k));
                if (!py_istuple(v) && !py_islist(v)) return TypeError("pose values must be (rx, ry, rz)");
                int len = py_istuple(v) ? py_tuple_len(v) : py_list_len(v);
                float r[3] = {0, 0, 0};
                for (int i = 0; i < 3 && i < len; i++) {
                    py_Ref item = py_istuple(v) ? py_tuple_getitem(v, i) : py_list_getitem(v, i);
                    if (!py_castfloat32(item, &r[i])) return false;
                }
                p->turns.push_back({g, {r[0], r[1], r[2]}});
                return true;
            }, &pc);
            if (!ok) return false;
        }
        Matrix base = MatrixMultiply(MatrixMultiply(MatrixScale(s, s, s), MatrixRotateY(-ry * DEG2RAD)), MatrixTranslate(x, y, z));
        std::vector<Matrix> gm = pm->groupMatrices(anim, at, layer, lt, pc.turns.empty() ? nullptr : &pc.turns);
        pm->drawPosed(*R, base, c, gm);
        // attach={"group": "model"}: another model drawn at that group's pivot, following it (a gun in a hand).
        // The value can also be a list of model names, all drawn on that group (layers of clothing).
        if (!py_isnone(py_arg(12))) {
            PY_CHECK_ARG_TYPE(12, tp_dict);
            struct AttachCtx { const PyxModel* m; const std::vector<Matrix>* gm; Matrix base; Color c; } ac{pm, &gm, base, c};
            bool ok = py_dict_apply(py_arg(12), [](py_Ref k, py_Ref v, void* ctx) -> bool {
                auto* a = (AttachCtx*)ctx;
                if (!py_isstr(k)) return TypeError("attach must map group names to model names");
                int g = a->m->groupIndex(py_tostr(k));
                if (g < 0) return ValueError("attach: no group named '%s'", py_tostr(k));
                Vector3 pv = a->m->groups[g].pivot;
                Matrix at = MatrixMultiply(MatrixMultiply(MatrixTranslate(pv.x, pv.y, pv.z), (*a->gm)[g]), a->base);
                int n = py_islist(v) ? py_list_len(v) : (py_istuple(v) ? py_tuple_len(v) : 1);
                for (int i = 0; i < n; i++) {
                    py_Ref item = py_islist(v) ? py_list_getitem(v, i) : (py_istuple(v) ? py_tuple_getitem(v, i) : v);
                    if (!py_isstr(item)) return TypeError("attach values must be model names (or lists of them)");
                    const PyxModel* held = getModel(py_tostr(item));
                    if (!held) return ValueError("attach: no model named '%s'", py_tostr(item));
                    held->draw(*R, at, a->c);
                }
                return true;
            }, &ac);
            if (!ok) return false;
        }
    } else {
        R->model(name, {x, y, z}, s, -ry, c);  // .obj / .gltf / .iqm file
    }
    RET_NONE();
}

// ---------- 2D overlay ----------
bool f_rect(int argc, py_StackRef argv) {
    GETF(0, x); GETF(1, y); GETF(2, w); GETF(3, h); GETC(4, c);
    R->rect((int)x, (int)y, (int)w, (int)h, c);
    RET_NONE();
}

bool f_circ(int argc, py_StackRef argv) {
    GETF(0, x); GETF(1, y); GETF(2, r); GETC(3, c);
    R->circ(x, y, r, c);
    RET_NONE();
}

bool f_line(int argc, py_StackRef argv) {
    GETF(0, x1); GETF(1, y1); GETF(2, x2); GETF(3, y2); GETC(4, c); GETF(5, thick);
    R->line(x1, y1, x2, y2, thick, c);
    RET_NONE();
}

bool f_tri(int argc, py_StackRef argv) {
    GETF(0, x1); GETF(1, y1); GETF(2, x2); GETF(3, y2); GETF(4, x3); GETF(5, y3); GETC(6, c);
    R->tri(x1, y1, x2, y2, x3, y3, c);
    RET_NONE();
}

bool f_image(int argc, py_StackRef argv) {
    GETT(0, tx); GETF(1, x); GETF(2, y); GETF(3, w); GETF(4, h);
    GETF(5, sx); GETF(6, sy); GETF(7, sw); GETF(8, sh); GETC(9, c);
    Texture2D t = R->textureFor(tx);
    if (sw == 0) sw = (float)t.width;   // whole texture unless told otherwise
    if (sh == 0) sh = (float)t.height;
    if (w == 0) w = std::fabs(sw);      // at its own size unless told otherwise
    if (h == 0) h = std::fabs(sh);
    R->image(tx, {sx, sy, sw, sh}, (int)x, (int)y, (int)w, (int)h, c);
    RET_NONE();
}

int measureTextWidth(const std::string& s, bool small, int sc) {
    int cw = (small ? 4 : ui::CW) * (sc < 1 ? 1 : sc);
    int best = 0, cur = 0;
    for (char ch : s) {
        if (ch == '\n') { if (cur > best) best = cur; cur = 0; }
        else cur += cw;
    }
    return cur > best ? cur : best;
}

bool f_text_width(int argc, py_StackRef argv) {
    if (!py_str(py_arg(0))) return false;
    std::string s = py_tostr(py_retval());
    PY_CHECK_ARG_TYPE(1, tp_bool);
    GETF(2, scaleF);
    int sc = std::max(1, (int)std::lround(scaleF));
    py_newint(py_retval(), measureTextWidth(s, py_tobool(py_arg(1)), sc));
    return true;
}

bool f_text(int argc, py_StackRef argv) {
    // Accept any value; convert with str()
    if (!py_str(py_arg(0))) return false;
    std::string s = py_tostr(py_retval());
    GETF(1, x); GETF(2, y); GETC(3, c);
    PY_CHECK_ARG_TYPE(4, tp_bool);
    bool small = py_tobool(py_arg(4));
    GETF(5, scaleF);
    int sc = std::max(1, (int)std::lround(scaleF));
    PY_CHECK_ARG_TYPE(6, tp_bool);
    bool center = py_tobool(py_arg(6));
    PY_CHECK_ARG_TYPE(7, tp_bool);
    bool shadow = py_tobool(py_arg(7));
    int ix = (int)std::lround(x);
    int iy = (int)std::lround(y);
    if (center) ix -= measureTextWidth(s, small, sc) / 2;
    if (shadow) R->text(s, ix + sc, iy + sc, Color{8, 12, 20, 220}, small, sc);
    R->text(s, ix, iy, c, small, sc);
    RET_NONE();
}

bool f_screen_ray(int argc, py_StackRef argv) {
    GETF(0, sx); GETF(1, sy);
    Ray ray = GetScreenToWorldRayEx({sx, sy}, R->camera, SCREEN_W, SCREEN_H);
    py_Ref tup = py_newtuple(py_retval(), 6);
    py_newfloat(&tup[0], ray.position.x);
    py_newfloat(&tup[1], ray.position.y);
    py_newfloat(&tup[2], ray.position.z);
    py_newfloat(&tup[3], ray.direction.x);
    py_newfloat(&tup[4], ray.direction.y);
    py_newfloat(&tup[5], ray.direction.z);
    return true;
}

bool f_world_to_screen(int argc, py_StackRef argv) {
    GETF(0, x); GETF(1, y); GETF(2, z);
    Vector3 fwd = Vector3Normalize(Vector3Subtract(R->camera.target, R->camera.position));
    Vector3 rel = Vector3Subtract({x, y, z}, R->camera.position);
    bool front = Vector3DotProduct(rel, fwd) > 0.01f;
    Vector2 sc = GetWorldToScreenEx({x, y, z}, R->camera, SCREEN_W, SCREEN_H);
    py_Ref tup = py_newtuple(py_retval(), 3);
    py_newfloat(&tup[0], sc.x);
    py_newfloat(&tup[1], sc.y);
    py_newbool(&tup[2], front);
    return true;
}

bool f_crisp_text(int argc, py_StackRef argv) {
    if (!py_str(py_arg(0))) return false;
    std::string s = py_tostr(py_retval());
    GETF(1, x); GETF(2, y); GETC(3, c); GETF(4, size);
    PY_CHECK_ARG_TYPE(5, tp_bool);
    ui::queueCrispText(s, x, y, size, c, py_tobool(py_arg(5)));
    RET_NONE();
}

// ---------- map ----------
bool f_map_draw(int, py_StackRef) { syncBrushes(); gameMap.draw(*R); RET_NONE(); }

bool f_map_things_raw(int, py_StackRef) {
    py_newlist(py_retval());
    for (const Thing& t : gameMap.things) {
        py_newtuple(py_r0(), 7);
        py_newstr(py_r1(), t.type.c_str()); py_tuple_setitem(py_r0(), 0, py_r1());
        py_newstr(py_r1(), t.name.c_str()); py_tuple_setitem(py_r0(), 1, py_r1());
        py_newfloat(py_r1(), t.pos.x); py_tuple_setitem(py_r0(), 2, py_r1());
        py_newfloat(py_r1(), t.pos.y); py_tuple_setitem(py_r0(), 3, py_r1());
        py_newfloat(py_r1(), t.pos.z); py_tuple_setitem(py_r0(), 4, py_r1());
        py_newfloat(py_r1(), t.yaw); py_tuple_setitem(py_r0(), 5, py_r1());
        py_newfloat(py_r1(), t.pitch); py_tuple_setitem(py_r0(), 6, py_r1());
        py_list_append(py_retval(), py_r0());
    }
    return true;
}

// Every brush as (x0, y0, z0, x1, y1, z1, solid, tex, index, color), for games that do their own collision.
bool f_map_boxes(int, py_StackRef) {
    py_newlist(py_retval());
    for (size_t i = 0; i < gameMap.brushes.size(); i++) {
        const Brush& b = gameMap.brushes[i];
        Vector3 mx = b.max();
        float v[6] = {b.min.x, b.min.y, b.min.z, mx.x, mx.y, mx.z};
        py_newtuple(py_r0(), 10);
        for (int k = 0; k < 6; k++) { py_newfloat(py_r1(), v[k]); py_tuple_setitem(py_r0(), k, py_r1()); }
        py_newbool(py_r1(), b.solid && b.mass <= 0); py_tuple_setitem(py_r0(), 6, py_r1());
        py_newstr(py_r1(), b.tex.c_str()); py_tuple_setitem(py_r0(), 7, py_r1());
        py_newint(py_r1(), (py_i64)i); py_tuple_setitem(py_r0(), 8, py_r1());
        py_newint(py_r1(), (py_i64)b.color); py_tuple_setitem(py_r0(), 9, py_r1());
        py_list_append(py_retval(), py_r0());
    }
    return true;
}

bool f_map_floor(int argc, py_StackRef argv) {
    GETF(0, x); GETF(1, z); GETF(2, y);
    float out;
    if (gameMap.floorAt(x, z, y, &out)) py_newfloat(py_retval(), out);
    else py_newnone(py_retval());
    return true;
}

bool f_map_show(int argc, py_StackRef argv) {
    PY_CHECK_ARG_TYPE(0, tp_int);
    int i = (int)py_toint(py_arg(0));
    if (i < 0 || i >= (int)gameMap.brushes.size()) return ValueError("no brush %d", i);
    Brush& b = gameMap.brushes[i];
    bool on = py_tobool(py_arg(1));
    if (!b.live) {  // a loose physics brush belongs to its body
        b.hidden = !on;
        world.setBrushOff(i, !on);
    }
    RET_NONE();
}

bool f_map_blocked(int argc, py_StackRef argv) {
    GETF(0, x); GETF(1, y); GETF(2, z); GETF(3, r); GETF(4, h);
    py_newbool(py_retval(), gameMap.blocked(x, y, z, r, h));
    return true;
}

// Helpers written in Python, added to the pyx module.
const char* PRELUDE = R"(
import math

class Thing:
    def __init__(self, r):
        self.type = r[0]
        self.name = r[1]
        self.x = r[2]
        self.y = r[3]
        self.z = r[4]
        self.yaw = r[5]
        self.pitch = r[6]
    def __repr__(self):
        return '<' + self.type + ' ' + self.name + '>'

def map_things(type=None):
    return [Thing(r) for r in _map_things_raw() if type is None or r[0] == type]

def map_thing(key):
    for th in map_things():
        if th.name == key:
            return th
    for th in map_things():
        if th.type == key:
            return th
    return None

_bodies = {}

def _wrap(id):
    if id == 0:
        return None
    b = _bodies.get(id)
    if b is None:
        b = Body(id)
        _bodies[id] = b
    return b

def _prop(k):
    return property(lambda self: _body_get(self._id, k), lambda self, v: _body_set(self._id, k, v))

class Body:
    def __init__(self, id):
        self._id = id
    x = _prop(0)
    y = _prop(1)
    z = _prop(2)
    vx = _prop(3)
    vy = _prop(4)
    vz = _prop(5)
    wx = _prop(6)
    wy = _prop(7)
    wz = _prop(8)
    yaw = _prop(9)
    mass = property(lambda self: _body_get(self._id, 10))
    bounce = _prop(11)
    friction = _prop(12)
    up = property(lambda self: (_body_get(self._id, 13), _body_get(self._id, 14), _body_get(self._id, 15)))
    alive = property(lambda self: _body_flag(self._id, 0))
    on_ground = property(lambda self: _body_flag(self._id, 1))
    asleep = property(lambda self: _body_flag(self._id, 2))
    hits = property(lambda self: [(_wrap(h[0]), h[1]) for h in _body_hits(self._id)])
    def push(self, x, y, z, at=None):
        if at is None:
            _body_push(self._id, x, y, z, None, 0, 0)
        else:
            _body_push(self._id, x, y, z, at[0], at[1], at[2])
    def move(self, x, y, z):
        _body_move(self._id, x, y, z, False)
    def follow(self, x, y, z):
        _body_move(self._id, x, y, z, True)
    def stop(self):
        self.vx = 0
        self.vy = 0
        self.vz = 0
        self.wx = 0
        self.wy = 0
        self.wz = 0
    def color(self, c):
        _body_color(self._id, c)
    def draw(self):
        _body_draw(self._id)
    def remove(self):
        _body_remove(self._id)
        if self._id in _bodies:
            del _bodies[self._id]

class RayHit:
    def __init__(self, r):
        self.body = _wrap(r[0])
        self.dist = r[1]
        self.x = r[2]
        self.y = r[3]
        self.z = r[4]
        self.nx = r[5]
        self.ny = r[6]
        self.nz = r[7]

def box_body(x, y, z, sx=1, sy=1, sz=1, mass=1, color=0xffffff, tex=None, model=None, bounce=0.2, friction=0.6):
    return _wrap(_body_new(0, x, y, z, sx / 2, sy / 2, sz / 2, mass, color, tex, model, bounce, friction))

def ball_body(x, y, z, r=0.5, mass=1, color=0xffffff, tex=None, model=None, bounce=0.5, friction=0.6):
    return _wrap(_body_new(1, x, y, z, r, r, r, mass, color, tex, model, bounce, friction))

def char_body(x, y, z, r=0.4, h=1.6, mass=1, color=0xffffff, model=None):
    h = max(h, r * 2)
    return _wrap(_body_new(2, x, y + h / 2, z, r, h / 2, r, mass, color, None, model, 0, 0))

def map_bodies():
    return [_wrap(i) for i in _body_ids(True)]

def bodies():
    return [_wrap(i) for i in _body_ids(False)]

def clear_bodies():
    _bodies.clear()
    _clear_bodies()

class Ragdoll:
    """A model gone limp: one box per group, pinned at the pivots. See ragdoll()."""
    def __init__(self, id):
        self._id = id
        self._alive = True
    @property
    def bodies(self):
        return [_wrap(i) for i in _ragdoll_bodies(self._id)] if self._alive else []
    @property
    def x(self):
        return _body_get(_ragdoll_bodies(self._id)[0], 0)
    @property
    def y(self):
        return _body_get(_ragdoll_bodies(self._id)[0], 1)
    @property
    def z(self):
        return _body_get(_ragdoll_bodies(self._id)[0], 2)
    @property
    def asleep(self):
        for i in _ragdoll_bodies(self._id):
            if not _body_flag(i, 2):
                return False
        return True
    alive = property(lambda self: self._alive)
    def push(self, x, y, z, at=None):
        """A shove on the part nearest `at` (the root part if None)."""
        ids = _ragdoll_bodies(self._id)
        best = ids[0]
        if at is not None:
            bd = 1e18
            for i in ids:
                d = (_body_get(i, 0) - at[0]) ** 2 + (_body_get(i, 1) - at[1]) ** 2 + (_body_get(i, 2) - at[2]) ** 2
                if d < bd:
                    best, bd = i, d
            _body_push(best, x, y, z, at[0], at[1], at[2])
        else:
            _body_push(best, x, y, z, None, 0, 0)
    def draw(self, color=0xffffff):
        _ragdoll_draw(self._id, color)
    def remove(self):
        if self._alive:
            for i in _ragdoll_bodies(self._id):
                if i in _bodies:
                    del _bodies[i]
            _ragdoll_remove(self._id)
            self._alive = False

def ragdoll(model, x=0, y=0, z=0, s=1, ry=0, anim=None, t=0, mass=70, vx=0, vy=0, vz=0, stiff=None):
    return Ragdoll(_ragdoll_new(model, x, y, z, s, ry, anim, t, mass, vx, vy, vz, stiff))

def ragdoll_of(body):
    """The ragdoll a body belongs to (a raycast hit, say), as its id, or 0."""
    return _ragdoll_of(body._id) if body is not None else 0

def joint(a, b, x, y, z):
    return _joint(a._id, 0 if b is None else b._id, x, y, z)

def save(data, name='game'):
    """Keeps data (numbers, strings, True/False/None, and lists, tuples and dicts of them) for next time.
    Returns True if it was written."""
    return _save_write(name, repr(data))

def load(name='game'):
    """What save() kept under this name, or None if there's nothing (or it can't be read)."""
    s = _save_read(name)
    if s is None:
        return None
    try:
        return eval(s, {})
    except Exception:
        return None

def raycast(x, y, z, dx, dy, dz, dist=100, skip=None):
    r = _raycast(x, y, z, dx, dy, dz, dist, 0 if skip is None else skip._id)
    return None if r is None else RayHit(r)

def cam_thing(th, fov=60):
    y = math.radians(th.yaw)
    p = math.radians(th.pitch)
    cam(th.x, th.y, th.z,
        th.x + math.cos(p) * math.sin(y), th.y + math.sin(p), th.z - math.cos(p) * math.cos(y), fov)
)";

void registerApi() {
    py_GlobalRef m = py_newmodule("pyx");
    py_bind(m, "btn(i)", f_btn);
    py_bind(m, "btnp(i)", f_btnp);
    py_bind(m, "mouse_x()", f_mouse_x);
    py_bind(m, "mouse_y()", f_mouse_y);
    py_bind(m, "mouse_btn(i=0)", f_mouse_btn);
    py_bind(m, "mouse_btnp(i=0)", f_mouse_btnp);
    py_bind(m, "mouse_wheel()", f_mouse_wheel);
    py_bind(m, "mouse_lock(on=True)", f_mouse_lock);
    py_bind(m, "mouse_locked()", f_mouse_locked);
    py_bind(m, "mouse_dx()", f_mouse_dx);
    py_bind(m, "mouse_dy()", f_mouse_dy);
    py_bind(m, "key(name)", f_key);
    py_bind(m, "keyp(name)", f_keyp);
    py_bind(m, "key_chars()", f_key_chars);
    py_bind(m, "t()", f_t);
    py_bind(m, "dt()", f_dt);
    py_bind(m, "rnd(n=1)", f_rnd);
    py_bind(m, "seed_rnd(seed)", f_seed_rnd);
    py_bind(m, "challenge_mode()", f_challenge_mode);
    py_bind(m, "challenge_seed()", f_challenge_seed);
    py_bind(m, "challenge_submit(score, detail='')", f_challenge_submit);
    py_bind(m, "cls(color=0)", f_cls);
    py_bind(m, "cam(x, y, z, tx=0, ty=0, tz=0, fov=60, roll=0)", f_cam);
    py_bind(m, "unlit(on=True)", f_unlit);
    py_bind(m, "sky(top, horizon, glow=0, sun=0, sun_yaw=0, sun_h=5, sun_r=0)", f_sky);
    py_bind(m, "fog(color, near=10, far=40)", f_fog);
    py_bind(m, "psx(warp=1, wobble=1)", f_psx);
    py_bind(m, "light(dx, dy, dz, ambient=0.35)", f_light);
    py_bind(m, "cube(x, y, z, sx=1, sy=1, sz=1, color=0xffffff, rx=0, ry=0, rz=0, tex=False)", f_cube);
    py_bind(m, "sphere(x, y, z, r=0.5, color=0xffffff, tex=False)", f_sphere);
    py_bind(m, "plane(x, y, z, w=10, d=10, color=0xffffff, tex=True, uv=2)", f_plane);
    py_bind(m, "cyl(x, y, z, r=0.5, h=1, color=0xffffff, tex=False)", f_cyl);
    py_bind(m, "shape(kind, x, y, z, sx=1, sy=1, sz=1, color=0xffffff, rx=0, ry=0, rz=0, tex=False)", f_shape);
    py_bind(m, "tube(x1, y1, z1, x2, y2, z2, r=0.1, color=0xffffff, tex=False, ux=0, uy=1, uz=0)", f_tube);
    py_bind(m, "canvas(name, w, h, color=0xffffff)", f_canvas);
    py_bind(m, "paint(name, x, y, r=1, color=0)", f_paint);
    py_bind(m, "ground(w, d, cell=0.25, x=0, z=0, h=0, floor=-30, angle=34)", f_ground);
    py_bind(m, "ground_colors(top, loose)", f_ground_colors);
    py_bind(m, "ground_layer(depth, color)", f_ground_layer);
    py_bind(m, "ground_h(x, z)", f_ground_h);
    py_bind(m, "ground_solid(x, z)", f_ground_solid);
    py_bind(m, "ground_loose(x, z)", f_ground_loose);
    py_bind(m, "ground_dig(x, y, z, r=0.3, vol=0.05)", f_ground_dig);
    py_bind(m, "ground_dump(x, z, vol, r=0.3)", f_ground_dump);
    py_bind(m, "ground_settle(steps=8)", f_ground_settle);
    py_bind(m, "ground_ray(x, y, z, dx, dy, dz, dist=50)", f_ground_ray);
    py_bind(m, "ground_pile(min=0.1)", f_ground_pile);
    py_bind(m, "ground_hole()", f_ground_hole);
    py_bind(m, "ground_slides()", f_ground_slides);
    py_bind(m, "ground_draw(tex=False)", f_ground_draw);
    py_bind(m, "ground_save(name='game')", f_ground_save);
    py_bind(m, "ground_load(name='game')", f_ground_load);
    py_bind(m, "_save_write(name, text)", f_save_write);
    py_bind(m, "_save_read(name)", f_save_read);
    py_bind(m, "save_exists(name='game')", f_save_exists);
    py_bind(m, "save_delete(name='game')", f_save_delete);
    py_bind(m, "model(path, x=0, y=0, z=0, s=1, ry=0, color=0xffffff, anim=None, t=0, layer=None, layer_t=0, pose=None, attach=None)", f_model);
    py_bind(m, "anim_length(model, anim)", f_anim_length);
    py_bind(m, "sfx(name, vol=1)", f_sfx);
    py_bind(m, "music(name=None, vol=0.6, layer=None)", f_music);
    py_bind(m, "music_vol(vol, layer=0)", f_music_vol);
    py_bind(m, "music_time()", f_music_time);
    py_bind(m, "stop_sounds()", f_stop_sounds);
    py_bind(m, "burst(name, x, y, z, s=1, yaw=0)", f_burst);
    py_bind(m, "emit(name, x, y, z, s=1, yaw=0)", f_emit);
    py_bind(m, "clear_fx()", f_clear_fx);
    py_bind(m, "_body_new(kind, x, y, z, hx, hy, hz, mass, color, tex, model, bounce, friction)", f_body_new);
    py_bind(m, "_body_get(id, k)", f_body_get);
    py_bind(m, "_body_set(id, k, v)", f_body_set);
    py_bind(m, "_body_flag(id, k)", f_body_flag);
    py_bind(m, "_body_push(id, x, y, z, ax, ay, az)", f_body_push);
    py_bind(m, "_body_move(id, x, y, z, follow)", f_body_move);
    py_bind(m, "_body_color(id, c)", f_body_color);
    py_bind(m, "_body_remove(id)", f_body_remove);
    py_bind(m, "_body_hits(id)", f_body_hits);
    py_bind(m, "_body_ids(map_only)", f_body_ids);
    py_bind(m, "_body_draw(id)", f_body_draw);
    py_bind(m, "draw_bodies()", f_draw_bodies);
    py_bind(m, "_clear_bodies()", f_clear_bodies);
    py_bind(m, "gravity(g=20)", f_gravity);
    py_bind(m, "_joint(a, b, x, y, z)", f_joint);
    py_bind(m, "_ragdoll_new(model, x, y, z, s, ry, anim, t, mass, vx, vy, vz, stiff)", f_ragdoll_new);
    py_bind(m, "_ragdoll_draw(r, color)", f_ragdoll_draw);
    py_bind(m, "_ragdoll_bodies(r)", f_ragdoll_bodies);
    py_bind(m, "_ragdoll_of(b)", f_ragdoll_of);
    py_bind(m, "_ragdoll_remove(r)", f_ragdoll_remove);
    py_bind(m, "unjoint(j)", f_unjoint);
    py_bind(m, "explode(x, y, z, radius=5, power=10)", f_explode);
    py_bind(m, "_raycast(x, y, z, dx, dy, dz, dist, skip)", f_raycast);
    py_bind(m, "rect(x, y, w, h, color=0xffffff)", f_rect);
    py_bind(m, "circ(x, y, r, color=0xffffff)", f_circ);
    py_bind(m, "line(x1, y1, x2, y2, color=0xffffff, thick=1)", f_line);
    py_bind(m, "tri(x1, y1, x2, y2, x3, y3, color=0xffffff)", f_tri);
    py_bind(m, "image(tex, x, y, w=0, h=0, sx=0, sy=0, sw=0, sh=0, color=0xffffff)", f_image);
    py_bind(m, "text(s, x=0, y=0, color=0xffffff, small=False, scale=1, center=False, shadow=False)", f_text);
    py_bind(m, "text_width(s, small=False, scale=1)", f_text_width);
    py_bind(m, "screen_ray(sx, sy)", f_screen_ray);
    py_bind(m, "world_to_screen(x, y, z)", f_world_to_screen);
    py_bind(m, "crisp_text(s, x=0, y=0, color=0xffffff, size=8, center=False)", f_crisp_text);
    py_bind(m, "map_draw()", f_map_draw);
    py_bind(m, "_map_things_raw()", f_map_things_raw);
    py_bind(m, "map_floor(x, z, y=1000)", f_map_floor);
    py_bind(m, "map_boxes()", f_map_boxes);
    py_bind(m, "map_blocked(x, y, z, r=0.4, h=1.6)", f_map_blocked);
    py_bind(m, "map_show(i, on=True)", f_map_show);
}

void captureError() {
    ui::clearCrispText();
    char* msg = py_formatexc();
    lastError = msg ? msg : "unknown error";
    if (msg) py_free(msg);
    py_clearexc(NULL);
    TraceLog(LOG_WARNING, "script error:\n%s", lastError.c_str());
}

bool callGlobal(const char* name) {
    if (!lastError.empty()) return false;
    py_ItemRef f = py_getglobal(py_name(name));
    if (!f) return true;
    if (!py_call(f, 0, NULL)) { captureError(); return false; }
    return true;
}
}  // namespace

namespace script {
void init(Renderer* r) {
    R = r;
    py_initialize();
}

bool lockBeforePause = false;

void pause(bool on) {
    if (on == (pausedAt >= 0)) return;
    audio::setPaused(on);
    if (on) {
        pausedAt = GetTime();
        lockBeforePause = mouseLocked;
        if (mouseLocked) { EnableCursor(); mouseLocked = false; }
    } else {
        clockOffset += GetTime() - pausedAt;
        pausedAt = -1;
        if (lockBeforePause) { DisableCursor(); mouseLocked = true; lockSettle = 2; }
        lockBeforePause = false;
    }
    mouseDelta = {0, 0};
}

void releaseMouse() {
    if (mouseLocked) EnableCursor();
    mouseLocked = false;
    mouseDelta = {0, 0};
}

bool running = false;  // a game's _init ran and it hasn't been quit yet

void quit() {
    if (!running) return;
    running = false;
    bool locked = mouseLocked;
    callGlobal("_quit");
    if (!locked) releaseMouse();
}

bool load(const std::string& path) {
    quit();
    lastError.clear();
    pause(false);
    gChallengeSubmitted = false;
    gChallengeScore = 0;
    gChallengeDetail.clear();
    if (gChallengeActive) seedRng(gChallengeSeed);
    else seedRng((uint64_t)(GetTime() * 1e6) ^ (uint64_t)std::rand());
    releaseMouse();
    ui::clearCrispText();
    py_resetvm();
    py_callbacks()->importfile = pyxImportFile;
    registerApi();
    if (!py_exec(PRELUDE, "<pyx prelude>", EXEC_MODE, py_getmodule("pyx"))) { captureError(); return false; }
    R->resetFrameState();
    R->loadTextures();
    gameMap.load("map.txt");
    clearRagdolls();
    loadPhysics();
    pyxModels.clear();
    soundCache.clear();
    fxCache.clear();
    particles.clear();
    ground::clear();
    audio::stopAll();

    char* src = LoadFileText(path.c_str());
    if (!src) { lastError = "could not read " + path; return false; }
    bool ok = py_exec("from pyx import *", "<pyx>", EXEC_MODE, NULL) &&
              py_exec(src, path.c_str(), EXEC_MODE, NULL);
    UnloadFileText(src);
    if (!ok) { captureError(); return false; }
    running = callGlobal("_init");
    return running;
}

bool update() {
    captureKeyChars();
    if (IsKeyPressed(KEY_ESCAPE)) releaseMouse();  // never stuck without a cursor; the game sees "escape" too
    readMouseDelta();
    if (!callGlobal("_update")) return false;
    world.update(GetFrameTime());
    ground::settle(24);  // loose dirt keeps sliding by itself
    return true;
}
bool draw() {
    if (!callGlobal("_draw")) return false;
    // live particles move and draw by themselves, with the camera _draw() chose
    particles.update(GetFrameTime(), [](float x, float z, float y, float* out) { return gameMap.floorAt(x, z, y, out); });
    particles.draw(*R);
    return true;
}
const std::string& error() { return lastError; }
void shutdown() {
    quit();
    gameMap.unloadMeshes();
    ground::clear();
    py_finalize();
}

void setChallenge(bool active, uint32_t seed) {
    gChallengeActive = active;
    gChallengeSeed = seed;
    gChallengeSubmitted = false;
    gChallengeScore = 0;
    gChallengeDetail.clear();
}
bool challengeActive() { return gChallengeActive; }
bool challengeSubmitted() { return gChallengeSubmitted; }
int challengeScore() { return gChallengeScore; }
const std::string& challengeDetail() { return gChallengeDetail; }
}  // namespace script
