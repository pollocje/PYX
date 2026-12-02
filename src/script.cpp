#include "script.h"
#include "map.h"
#include "model.h"
#include "audio.h"
#include "sound.h"
#include "raymath.h"
#include <unordered_map>
#include "renderer.h"
#include "pocketpy.h"
#include <cmath>
#include <cstdlib>

namespace {
Renderer* R = nullptr;
Map gameMap;
std::unordered_map<std::string, PyxModel> pyxModels;
std::unordered_map<std::string, audio::Buffer> soundCache;  // "name" (one-shot) / "name@loop"  // models/<name>.txt, loaded on first use
std::string lastError;

// ---------- argument helpers ----------
bool F(int i, py_StackRef argv, float* out) { return py_castfloat32(py_arg(i), out); }

bool C(int i, py_StackRef argv, Color* out) {
    if (!py_checktype(py_arg(i), tp_int)) return false;
    unsigned v = (unsigned)py_toint(py_arg(i));
    *out = Color{(unsigned char)(v >> 16), (unsigned char)(v >> 8), (unsigned char)v, 255};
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

// ---------- time / random ----------
bool f_t(int, py_StackRef) { py_newfloat(py_retval(), GetTime()); return true; }
bool f_dt(int, py_StackRef) { py_newfloat(py_retval(), GetFrameTime()); return true; }
bool f_rnd(int argc, py_StackRef argv) {
    GETF(0, n);
    py_newfloat(py_retval(), (double)rand() / ((double)RAND_MAX + 1.0) * n);
    return true;
}

// ---------- scene state ----------
bool f_cls(int argc, py_StackRef argv) { GETC(0, c); R->clearColor = c; RET_NONE(); }

bool f_cam(int argc, py_StackRef argv) {
    GETF(0, x); GETF(1, y); GETF(2, z); GETF(3, tx); GETF(4, ty); GETF(5, tz); GETF(6, fov);
    R->camera.position = {x, y, z};
    R->camera.target = {tx, ty, tz};
    R->camera.fovy = fov;
    RET_NONE();
}

bool f_fog(int argc, py_StackRef argv) {
    GETC(0, c); GETF(1, n); GETF(2, f);
    R->fogColor = c; R->fogNear = n; R->fogFar = f;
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
    R->prim(Prim::Plane, {x, y, z}, {w, 1, d}, {0, 0, 0}, c, tx);
    RET_NONE();
}

bool f_cyl(int argc, py_StackRef argv) {
    GETF(0, x); GETF(1, y); GETF(2, z); GETF(3, r); GETF(4, h); GETC(5, c);
    GETT(6, tx);
    R->prim(Prim::Cylinder, {x, y, z}, {r * 2, h, r * 2}, {0, 0, 0}, c, tx);
    RET_NONE();
}

// ---------- sound ----------
audio::Buffer getSound(const std::string& name, bool loop) {
    std::string key = loop ? name + "@loop" : name;
    auto it = soundCache.find(key);
    if (it != soundCache.end()) return it->second;
    SoundDef s;
    if (!s.load(soundPath(name))) return nullptr;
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
    if (py_isnone(py_arg(0))) { audio::stopMusic(); RET_NONE(); }
    PY_CHECK_ARG_TYPE(0, tp_str);
    GETF(1, vol);
    audio::Buffer b = getSound(py_tostr(py_arg(0)), true);
    if (!b) return ValueError("no sound named '%s' (sounds/%s.txt)", py_tostr(py_arg(0)), py_tostr(py_arg(0)));
    audio::play(b, true, true, vol);
    RET_NONE();
}

bool f_stop_sounds(int, py_StackRef) { audio::stopAll(); RET_NONE(); }

const PyxModel* getModel(const std::string& name) {
    auto it = pyxModels.find(name);
    if (it == pyxModels.end()) {
        PyxModel pm;
        if (!pm.load(modelPath(name))) return nullptr;
        it = pyxModels.emplace(name, std::move(pm)).first;
    }
    return &it->second;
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
        Matrix base = MatrixMultiply(MatrixMultiply(MatrixScale(s, s, s), MatrixRotateY(-ry * DEG2RAD)), MatrixTranslate(x, y, z));
        pm->draw(*R, base, c, anim, at);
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

bool f_text(int argc, py_StackRef argv) {
    // Accept any value; convert with str()
    if (!py_str(py_arg(0))) return false;
    std::string s = py_tostr(py_retval());
    GETF(1, x); GETF(2, y); GETC(3, c);
    R->text(s, (int)x, (int)y, c);
    RET_NONE();
}

// ---------- map ----------
bool f_map_draw(int, py_StackRef) { gameMap.draw(*R); RET_NONE(); }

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

bool f_map_floor(int argc, py_StackRef argv) {
    GETF(0, x); GETF(1, z); GETF(2, y);
    float out;
    if (gameMap.floorAt(x, z, y, &out)) py_newfloat(py_retval(), out);
    else py_newnone(py_retval());
    return true;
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
    py_bind(m, "t()", f_t);
    py_bind(m, "dt()", f_dt);
    py_bind(m, "rnd(n=1)", f_rnd);
    py_bind(m, "cls(color=0)", f_cls);
    py_bind(m, "cam(x, y, z, tx=0, ty=0, tz=0, fov=60)", f_cam);
    py_bind(m, "fog(color, near=10, far=40)", f_fog);
    py_bind(m, "light(dx, dy, dz, ambient=0.35)", f_light);
    py_bind(m, "cube(x, y, z, sx=1, sy=1, sz=1, color=0xffffff, rx=0, ry=0, rz=0, tex=False)", f_cube);
    py_bind(m, "sphere(x, y, z, r=0.5, color=0xffffff, tex=False)", f_sphere);
    py_bind(m, "plane(x, y, z, w=10, d=10, color=0xffffff, tex=True)", f_plane);
    py_bind(m, "cyl(x, y, z, r=0.5, h=1, color=0xffffff, tex=False)", f_cyl);
    py_bind(m, "model(path, x=0, y=0, z=0, s=1, ry=0, color=0xffffff, anim=None, t=0)", f_model);
    py_bind(m, "anim_length(model, anim)", f_anim_length);
    py_bind(m, "sfx(name, vol=1)", f_sfx);
    py_bind(m, "music(name=None, vol=0.6)", f_music);
    py_bind(m, "stop_sounds()", f_stop_sounds);
    py_bind(m, "rect(x, y, w, h, color=0xffffff)", f_rect);
    py_bind(m, "text(s, x=0, y=0, color=0xffffff)", f_text);
    py_bind(m, "map_draw()", f_map_draw);
    py_bind(m, "_map_things_raw()", f_map_things_raw);
    py_bind(m, "map_floor(x, z, y=1000)", f_map_floor);
    py_bind(m, "map_blocked(x, y, z, r=0.4, h=1.6)", f_map_blocked);
}

void captureError() {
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

bool load(const std::string& path) {
    lastError.clear();
    py_resetvm();
    registerApi();
    if (!py_exec(PRELUDE, "<pyx prelude>", EXEC_MODE, py_getmodule("pyx"))) { captureError(); return false; }
    R->resetFrameState();
    R->loadTextures();
    gameMap.load("map.txt");
    pyxModels.clear();
    soundCache.clear();
    audio::stopAll();

    char* src = LoadFileText(path.c_str());
    if (!src) { lastError = "could not read " + path; return false; }
    bool ok = py_exec("from pyx import *", "<pyx>", EXEC_MODE, NULL) &&
              py_exec(src, path.c_str(), EXEC_MODE, NULL);
    UnloadFileText(src);
    if (!ok) { captureError(); return false; }
    return callGlobal("_init");
}

bool update() { return callGlobal("_update"); }
bool draw() { return callGlobal("_draw"); }
const std::string& error() { return lastError; }
void shutdown() {
    gameMap.unloadMeshes();
    py_finalize();
}
}  // namespace script
