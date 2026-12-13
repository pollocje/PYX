# ATTIC PATH
# Continuous 3D Sokoban puzzle: push furniture aside, dodge attic traps,
# and push each room's golden key to the locked door!
#   WASD / Arrows:  Walk & Push (no picking up!)
#   SPACE:          Forward nudge / shove
#   R:              Reset current room
import math
from pyx_char import draw_person
from pyx_ui import ui_verb_flash
from pyx_score import fmt_detail

TIME_LIMIT = 120.0
SCR_W = 320.0
SCR_H = 240.0
ASPECT = SCR_W / SCR_H

# Generous room dimensions so continuous 3D pushing feels fair and smooth
ROOM_X0 = -7.5
ROOM_X1 = 7.5
ROOM_Z0 = -6.0
ROOM_Z1 = 6.0

DOOR_X = 0.0
DOOR_Z = -5.75
DOOR_LOCK_Z = -4.95
DOOR_LOCK_RAD = 1.20
DOOR_EXIT_Z = -5.15
DOOR_HALF_W = 1.35


class Obj:
    pass


g = Obj()
g.best_score = 0
g.best_time = 999.0


# ============================================================================
# MATH, CAMERA & HELPERS
# ============================================================================

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def lerp(a, b, k):
    return a + (b - a) * k


def rrange(a, b):
    return a + rnd(b - a)


def fmt_time(sec):
    s = max(0.0, sec)
    tenths = int(round(s * 10.0))
    return str(tenths // 10) + "." + str(tenths % 10)


def center_x(s, small=False):
    cw = 4.0 if small else 7.0
    return int(160.0 - len(s) * cw * 0.5)


def shadow_text(s, x, y, col, small=False):
    text(s, int(x) + 1, int(y) + 1, 0x0a0d14, small=small)
    text(s, int(x), int(y), col, small=small)


def center_text(s, y, col, small=False):
    shadow_text(s, center_x(s, small), y, col, small=small)


def cam_basis(cam_tuple):
    cx, cy, cz, tx, ty, tz, fov = cam_tuple
    fx = tx - cx
    fy = ty - cy
    fz = tz - cz
    fl = math.sqrt(fx * fx + fy * fy + fz * fz)
    if fl < 1e-6:
        fx, fy, fz = 0.0, 0.0, -1.0
    else:
        fx /= fl
        fy /= fl
        fz /= fl
    rx = -fz
    ry = 0.0
    rz = fx
    rl = math.sqrt(rx * rx + rz * rz)
    if rl < 1e-6:
        rx, ry, rz = 1.0, 0.0, 0.0
    else:
        rx /= rl
        rz /= rl
    ux = ry * fz - rz * fy
    uy = rz * fx - rx * fz
    uz = rx * fy - ry * fx
    th = math.tan(math.radians(fov * 0.5))
    return (cx, cy, cz, fx, fy, fz, rx, ry, rz, ux, uy, uz, th)


def project_pt(basis, px, py, pz):
    cx, cy, cz, fx, fy, fz, rx, ry, rz, ux, uy, uz, th = basis
    dx = px - cx
    dy = py - cy
    dz = pz - cz
    z = dx * fx + dy * fy + dz * fz
    if z < 0.2:
        return None
    x = dx * rx + dy * ry + dz * rz
    y = dx * ux + dy * uy + dz * uz
    ndc_x = x / (z * th * ASPECT)
    ndc_y = y / (z * th)
    return (160.0 + ndc_x * 160.0, 120.0 - ndc_y * 120.0, z)


def resolve_circle_aabb(x, z, r, x0, x1, z0, z1):
    clx = clamp(x, x0, x1)
    clz = clamp(z, z0, z1)
    dx = x - clx
    dz = z - clz
    d2 = dx * dx + dz * dz
    if d2 >= r * r:
        return (x, z, False, False)
    if d2 > 1e-6:
        dist = math.sqrt(d2)
        push = r - dist
        nx = dx / dist
        nz = dz / dist
        return (x + nx * push, z + nz * push, abs(nx) > 0.5, abs(nz) > 0.5)
    dl = abs(x - x0)
    dr = abs(x1 - x)
    dt_ = abs(z - z0)
    db = abs(z1 - z)
    m = min(dl, dr, dt_, db)
    if m == dl:
        return (x0 - r, z, True, False)
    if m == dr:
        return (x1 + r, z, True, False)
    if m == dt_:
        return (x, z0 - r, False, True)
    return (x, z1 + r, False, True)


def pt_in_box(x, z, bx, bz, hw, hd):
    return abs(x - bx) <= hw and abs(z - bz) <= hd


# ============================================================================
# ENTITIES & ROOM DEFINITIONS
# ============================================================================

def make_furniture(kind, x, z, ry, col):
    f = Obj()
    f.kind = kind
    f.x = float(x)
    f.z = float(z)
    f.y = 0.0
    f.vx = 0.0
    f.vz = 0.0
    f.ry = float(ry)
    f.vry = 0.0
    f.tilt_x = 0.0
    f.tilt_z = 0.0
    f.vtilt_x = 0.0
    f.vtilt_z = 0.0
    f.col = col
    f.falling = 0.0
    f.gone = False

    if kind == "couch":
        f.rad = 1.15
        f.mass = 2.4
        f.bounce = 0.16
        f.drag = 6.2
    elif kind == "table":
        f.rad = 0.92
        f.mass = 1.6
        f.bounce = 0.20
        f.drag = 5.8
    elif kind == "armchair":
        f.rad = 0.80
        f.mass = 1.35
        f.bounce = 0.22
        f.drag = 6.0
    elif kind == "lamp":
        f.rad = 0.44
        f.mass = 0.65
        f.bounce = 0.30
        f.drag = 5.2
    elif kind == "ottoman":
        f.rad = 0.54
        f.mass = 0.75
        f.bounce = 0.35
        f.drag = 4.6
    elif kind == "bookshelf":
        f.rad = 1.00
        f.mass = 2.1
        f.bounce = 0.14
        f.drag = 6.4
    else:  # moving box
        f.rad = 0.60
        f.mass = 0.90
        f.bounce = 0.22
        f.drag = 5.6
    return f


def make_key(x, z):
    k = Obj()
    k.spawn_x = float(x)
    k.spawn_z = float(z)
    k.x = float(x)
    k.z = float(z)
    k.y = 0.0
    k.vx = 0.0
    k.vz = 0.0
    k.ry = 25.0
    k.vry = 0.0
    k.rad = 0.58
    k.mass = 0.80
    k.bounce = 0.22
    k.drag = 5.6
    k.falling = 0.0
    k.locked_in = False
    return k


def make_hole(x, z, hw, hd):
    h = Obj()
    h.x = float(x)
    h.z = float(z)
    h.hw = float(hw)
    h.hd = float(hd)
    return h


def make_rug(x, z, hw, hd, col1, col2):
    r = Obj()
    r.x = float(x)
    r.z = float(z)
    r.hw = float(hw)
    r.hd = float(hd)
    r.col1 = col1
    r.col2 = col2
    return r


def make_mousetrap(x, z, ry=0.0):
    m = Obj()
    m.x = float(x)
    m.z = float(z)
    m.ry = float(ry)
    m.rad = 0.55
    m.cd = 0.0
    m.snap_anim = 0.0
    return m


def make_cat(x, z, fur_col, accent_col):
    c = Obj()
    c.x = float(x)
    c.z = float(z)
    c.y = 0.0
    c.vx = 0.0
    c.vz = 0.0
    c.ry = 180.0
    c.rad = 0.52
    c.fur = fur_col
    c.accent = accent_col
    c.scare_t = 0.0
    c.cd = 0.0
    c.alert = False
    c.run_t = 0.0
    return c


ROOMS = [
    {
        "name": "LIVING ROOM",
        "floor_col": 0xb88450,
        "plank_col": 0x9c6c3c,
        "wall_col": 0xdccbb4,
        "sky_col": 0x1b2232,
        "player": (0.0, 4.7),
        "key": (-4.5, 2.2),
        "holes": [
            (-1.8, -1.6, 0.85, 0.85),
            (3.4, 0.6, 0.85, 0.85),
        ],
        "rugs": [
            # Slippery silk runner in the upper-right lane
            (3.2, -2.8, 1.8, 1.3, 0x3b7a8c, 0x8ad4e6),
        ],
        "mousetraps": [
            (-4.2, -1.2, 20.0),
        ],
        "cats": [
            # Orange tabby lounging on the right
            (4.4, 2.8, 0xe88632, 0xffe0b0),
        ],
        "walls": [
            # Short cozy hearth divider on the far left
            (-7.5, -5.8, -0.5, 0.4),
        ],
        "furn": [
            ("couch", -0.2, 1.0, 4.0, 0xb83c4c),
            ("table", 2.6, 3.3, -12.0, 0x9c6438),
            ("armchair", -4.8, -3.2, 28.0, 0xd8a63c),
            ("ottoman", -2.2, 3.6, 15.0, 0xe68838),
            ("lamp", 1.5, -2.5, 0.0, 0xffe484),
            ("box", 5.2, -2.8, -18.0, 0xc99c66),
        ],
    },
    {
        "name": "DUSTY PARLOR",
        "floor_col": 0x8f6642,
        "plank_col": 0x735032,
        "wall_col": 0xc8c2b4,
        "sky_col": 0x181f2c,
        "player": (0.0, 4.7),
        "key": (4.6, 2.7),
        "holes": [
            (-4.2, -0.4, 0.90, 0.90),
            (3.7, -2.3, 0.85, 0.85),
        ],
        "rugs": [
            # Big central slippery silk rug!
            (0.0, -0.3, 2.7, 1.7, 0x2e6c88, 0x78cce6),
        ],
        "mousetraps": [
            (1.9, 2.5, -15.0),
            (-1.9, -3.1, 30.0),
        ],
        "cats": [
            # Tuxedo cat guarding the left-center parlor
            (-2.4, 2.4, 0x2a2d36, 0xf2f2f2),
        ],
        "walls": [
            (5.8, 7.5, -0.8, 0.1),
        ],
        "furn": [
            ("bookshelf", 0.2, -3.1, 0.0, 0x7a4a2a),
            ("table", -4.8, 3.1, 14.0, 0x8a542e),
            ("armchair", 4.6, 0.1, -32.0, 0x4c9654),
            ("box", 0.2, 2.3, 8.0, 0xc2945e),
            ("lamp", -4.6, -3.5, 0.0, 0xffd272),
            ("ottoman", 2.8, 4.1, 0.0, 0xd4586a),
        ],
    },
    {
        "name": "CREAKY ATTIC",
        "floor_col": 0x7a5738,
        "plank_col": 0x5c3f26,
        "wall_col": 0xb8a388,
        "sky_col": 0x161824,
        "player": (0.0, 4.8),
        "key": (-4.8, -2.5),
        "holes": [
            (-2.1, 1.5, 0.85, 0.85),
            (2.2, 1.5, 0.85, 0.85),
            (0.0, -1.5, 0.90, 0.85),
        ],
        "rugs": [
            # Slick attic runner on the right side
            (4.4, -0.8, 1.7, 2.3, 0x6e3a5c, 0xd88eb8),
        ],
        "mousetraps": [
            (-4.6, 0.8, 10.0),
            (2.3, -3.4, -25.0),
        ],
        "cats": [
            # Two jumpy attic cats!
            (0.0, 1.5, 0xe88632, 0xfff0d4),
            (3.9, -2.6, 0x7c828e, 0xdce0e8),
        ],
        "walls": [],
        "furn": [
            ("box", -0.1, 3.1, 12.0, 0xc99c66),
            ("couch", -4.6, 3.4, 10.0, 0x2f7d86),
            ("bookshelf", 4.8, 3.2, -12.0, 0x7a4a2a),
            ("table", -2.1, -3.5, 8.0, 0x9c6438),
            ("ottoman", 0.2, -3.6, 0.0, 0xe68838),
            ("lamp", -5.5, -0.6, 0.0, 0xfff0a0),
        ],
    },
]


def add_dust(x, y, z, col=0xede2cf, count=5):
    for _ in range(count):
        ang = rnd(6.283)
        spd = 0.8 + rnd(2.2)
        g.dust.append([
            x + rrange(-0.2, 0.2), y + 0.15 + rnd(0.2), z + rrange(-0.2, 0.2),
            math.cos(ang) * spd, 1.0 + rnd(1.8), math.sin(ang) * spd,
            0.0, 0.28 + rnd(0.22), col,
        ])


def add_popup(msg, wx, wy, wz, col, life=1.1):
    g.popups.append([msg, float(wx), float(wy), float(wz), col, 0.0, life])


def load_room(idx):
    g.room_idx = idx
    rd = ROOMS[idx]
    g.room = rd

    g.px = float(rd["player"][0])
    g.py = 0.0
    g.pz = float(rd["player"][1])
    g.pvx = 0.0
    g.pvz = 0.0
    g.face = 0.0
    g.walk_t = 0.0
    g.player_fall = 0.0
    g.shove_anim = 0.0
    g.shove_cd = 0.0
    g.bump_cd = 0.0

    g.door_open = False
    g.door_anim = 0.0
    g.room_banner_t = 1.6

    g.key = make_key(rd["key"][0], rd["key"][1])
    g.holes = [make_hole(x, z, hw, hd) for x, z, hw, hd in rd["holes"]]
    g.rugs = [make_rug(x, z, hw, hd, c1, c2) for x, z, hw, hd, c1, c2 in rd["rugs"]]
    g.mousetraps = [make_mousetrap(x, z, ry) for x, z, ry in rd["mousetraps"]]
    g.cats = [make_cat(x, z, fc, ac) for x, z, fc, ac in rd["cats"]]
    g.walls = list(rd["walls"])
    g.furn = [make_furniture(k, x, z, ry, col) for k, x, z, ry, col in rd["furn"]]

    g.dust = []
    g.popups = []
    g.cam_x = 0.0
    g.cam_z = 2.0


def _init():
    stop_sounds()
    g.state = "title"
    g.elapsed = 0.0
    g.score = 0
    g.shake = 0.0
    g.won = False
    g.over_t = 0.0
    g.verb_t = 0.0
    g.resets = 0
    g.cat_scares = 0
    load_room(0)
    if challenge_mode():
        start_game()
        g.state = "verb"
        g.verb_t = 0.0


def start_game():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "play"
    g.elapsed = 0.0
    g.score = 0
    g.shake = 0.0
    g.won = False
    g.over_t = 0.0
    g.resets = 0
    g.cat_scares = 0
    load_room(0)
    sfx("grab", 0.7)


def finish_run(won):
    if g.state == "over":
        return
    g.state = "over"
    g.won = won
    g.over_t = t()
    if won:
        time_bonus = max(0.0, (TIME_LIMIT - g.elapsed) * 25.0)
        reset_pen = g.resets * 80
        g.score = int(clamp(round(3000.0 + time_bonus - reset_pen), 500, 6000))
        if g.score > g.best_score:
            g.best_score = g.score
        if g.elapsed < g.best_time:
            g.best_time = g.elapsed
        sfx("win", 0.9)
        if challenge_mode():
            challenge_submit(g.score, fmt_detail(fmt_time(g.elapsed) + "S"))
    else:
        prog = g.room_idx * 450
        if g.door_open:
            prog += 250
        g.score = int(clamp(prog, 0, 6000))
        sfx("fail", 0.85)
        if challenge_mode():
            challenge_submit(g.score, fmt_detail("ROOM " + str(g.room_idx + 1) + "/3"))


def get_cam_tuple():
    shx = (rnd(2.0) - 1.0) * g.shake * 0.22 if g.shake > 0.01 else 0.0
    shy = (rnd(2.0) - 1.0) * g.shake * 0.16 if g.shake > 0.01 else 0.0
    return (
        g.cam_x + shx,
        13.2 + shy,
        g.cam_z + 8.6,
        g.cam_x * 0.75,
        0.2,
        g.cam_z - 1.2,
        48.0,
    )


# ============================================================================
# CONTINUOUS 3D SOKOBAN PHYSICS & TRAPS
# ============================================================================

def on_slippery_rug(x, z):
    for r in g.rugs:
        if pt_in_box(x, z, r.x, r.z, r.hw, r.hd):
            return True
    return False


def over_hole(x, z, margin=0.0):
    for h in g.holes:
        if pt_in_box(x, z, h.x, h.z, max(0.15, h.hw - margin), max(0.15, h.hd - margin)):
            return h
    return None


def nudge_forward():
    # Controlled forward push impulse on objects directly in front of player (no picking up!)
    fx = math.sin(math.radians(g.face))
    fz = -math.cos(math.radians(g.face))
    hit_any = False

    targets = [g.key] + [f for f in g.furn if not f.gone and f.falling <= 0.0]
    for obj in targets:
        if obj is g.key and (g.key.falling > 0.0 or g.key.locked_in):
            continue
        dx = obj.x - g.px
        dz = obj.z - g.pz
        dist = math.sqrt(dx * dx + dz * dz)
        reach = obj.rad + 1.35
        if dist < reach and dist > 0.01:
            nx, nz = dx / dist, dz / dist
            dot = nx * fx + nz * fz
            if dot > 0.25:
                px_dir = nx * 0.55 + fx * 0.45
                pz_dir = nz * 0.55 + fz * 0.45
                pl = max(0.01, math.sqrt(px_dir * px_dir + pz_dir * pz_dir))
                px_dir /= pl
                pz_dir /= pl
                power = 11.5 / max(0.65, obj.mass)
                obj.vx += px_dir * power
                obj.vz += pz_dir * power
                if hasattr(obj, "vtilt_x"):
                    obj.vtilt_x += clamp(pz_dir * 14.0, -18.0, 18.0)
                    obj.vtilt_z -= clamp(px_dir * 14.0, -18.0, 18.0)
                add_dust(obj.x, 0.2, obj.z, 0xf2e8d4, 4)
                hit_any = True

    g.shove_anim = 0.20
    g.shove_cd = 0.22
    if hit_any:
        g.shake = max(g.shake, 0.18)
        sfx("shove", 0.78)
    else:
        sfx("grab", 0.30)


def collide_dynamic_pair(a, b, is_cat_a=False):
    dx = b.x - a.x
    dz = b.z - a.z
    min_d = a.rad + b.rad
    d2 = dx * dx + dz * dz
    if d2 >= min_d * min_d:
        return False
    dist = math.sqrt(d2) if d2 > 1e-6 else 0.01
    nx = dx / dist
    nz = dz / dist
    ov = min_d - dist

    if is_cat_a:
        # Panicked cat plows everything out of its way!
        b.x += nx * ov
        b.z += nz * ov
        push_spd = 10.5 / max(0.6, b.mass * 0.75)
        b.vx += nx * push_spd + a.vx * 0.45
        b.vz += nz * push_spd + a.vz * 0.45
        if hasattr(b, "vry"):
            b.vry += (140.0 if (nx * a.vz - nz * a.vx) >= 0 else -140.0)
        if hasattr(b, "vtilt_x"):
            b.vtilt_x += clamp(nz * 22.0, -24.0, 24.0)
            b.vtilt_z -= clamp(nx * 22.0, -24.0, 24.0)
        return True

    inv_a = 1.0 / a.mass
    inv_b = 1.0 / b.mass
    tot = inv_a + inv_b
    a.x -= nx * ov * (inv_a / tot)
    a.z -= nz * ov * (inv_a / tot)
    b.x += nx * ov * (inv_b / tot)
    b.z += nz * ov * (inv_b / tot)

    rvx = b.vx - a.vx
    rvz = b.vz - a.vz
    vn = rvx * nx + rvz * nz
    if vn < 0.0:
        rest = min(a.bounce, b.bounce)
        imp = -(1.0 + rest) * vn / tot
        a.vx -= imp * inv_a * nx
        a.vz -= imp * inv_a * nz
        b.vx += imp * inv_b * nx
        b.vz += imp * inv_b * nz
        if abs(vn) > 2.2 and g.bump_cd <= 0.0:
            sfx("bump", 0.52)
            g.bump_cd = 0.09
            add_dust((a.x + b.x) * 0.5, 0.22, (a.z + b.z) * 0.5, 0xf2e6d0, 3)
    return True


def keep_body_in_room(body, allow_door=False):
    hit = False
    r = body.rad
    if body.x < ROOM_X0 + r:
        body.x = ROOM_X0 + r
        body.vx = abs(body.vx) * body.bounce
        hit = True
    elif body.x > ROOM_X1 - r:
        body.x = ROOM_X1 - r
        body.vx = -abs(body.vx) * body.bounce
        hit = True

    if body.z > ROOM_Z1 - r:
        body.z = ROOM_Z1 - r
        body.vz = -abs(body.vz) * body.bounce
        hit = True
    elif body.z < ROOM_Z0 + r:
        if not (allow_door and abs(body.x - DOOR_X) < DOOR_HALF_W - r * 0.5):
            body.z = ROOM_Z0 + r
            body.vz = abs(body.vz) * body.bounce
            hit = True

    for x0, x1, z0, z1 in g.walls:
        nx, nz, hx, hz = resolve_circle_aabb(body.x, body.z, r, x0, x1, z0, z1)
        if hx:
            body.x = nx
            body.vx = -body.vx * body.bounce
            hit = True
        if hz:
            body.z = nz
            body.vz = -body.vz * body.bounce
            hit = True
    return hit


def update_physics(d):
    pr = 0.42

    # 0. Handle player falling into a broken floorboard hole
    if g.player_fall > 0.0:
        g.player_fall -= d
        g.py -= 7.5 * d
        if g.player_fall <= 0.0:
            # Respawn player at room entrance
            g.px = float(g.room["player"][0])
            g.pz = float(g.room["player"][1])
            g.py = 0.0
            g.pvx = 0.0
            g.pvz = 0.0
            add_dust(g.px, 0.2, g.pz, 0xffe058, 6)
        return

    # 1. Player movement (continuous, smooth, icy on slippery rugs)
    mx = (1.0 if (btn(1) or key("d") or key("right")) else 0.0) - (1.0 if (btn(0) or key("a") or key("left")) else 0.0)
    mz = (1.0 if (btn(3) or key("s") or key("down")) else 0.0) - (1.0 if (btn(2) or key("w") or key("up")) else 0.0)
    ml = math.sqrt(mx * mx + mz * mz)
    if ml > 0.01:
        mx /= ml
        mz /= ml
        g.face = math.degrees(math.atan2(mx, -mz))
        g.walk_t += d * 11.0

    p_slick = on_slippery_rug(g.px, g.pz)
    spd = 5.4
    accel = 3.2 if p_slick else 15.0
    g.pvx = lerp(g.pvx, mx * spd, min(1.0, d * accel))
    g.pvz = lerp(g.pvz, mz * spd, min(1.0, d * accel))
    g.px += g.pvx * d
    g.pz += g.pvz * d

    # Clamp player to room bounds (allow stepping into north doorway if unlocked)
    g.px = clamp(g.px, ROOM_X0 + pr, ROOM_X1 - pr)
    g.pz = clamp(g.pz, ROOM_Z0 - 0.6 if (g.door_open and abs(g.px) < DOOR_HALF_W - 0.2) else ROOM_Z0 + pr, ROOM_Z1 - pr)
    for x0, x1, z0, z1 in g.walls:
        g.px, g.pz, _, _ = resolve_circle_aabb(g.px, g.pz, pr, x0, x1, z0, z1)

    # Space: controlled forward nudge (no grabbing/picking up)
    if (btnp(4) or keyp("space") or keyp("e")) and g.shove_cd <= 0.0:
        nudge_forward()

    # 2. Update Key physics
    k = g.key
    if k.falling > 0.0:
        k.falling -= d
        k.y -= 6.5 * d
        k.ry += 320.0 * d
        if k.falling <= 0.0:
            # Respawn key at its room start position
            k.x = k.spawn_x
            k.z = k.spawn_z
            k.y = 0.0
            k.vx = 0.0
            k.vz = 0.0
            add_dust(k.x, 0.3, k.z, 0xffe058, 8)
            add_popup("KEY RESPAWNED", k.x, 1.2, k.z, 0xffe058, 1.0)
    elif not k.locked_in:
        k.x += k.vx * d
        k.z += k.vz * d
        k.ry = (k.ry + k.vry * d) % 360.0
        k_drag = 0.9 if on_slippery_rug(k.x, k.z) else k.drag
        damp = max(0.0, 1.0 - k_drag * d)
        k.vx *= damp
        k.vz *= damp
        k.vry *= max(0.0, 1.0 - 5.0 * d)
        if keep_body_in_room(k, allow_door=False) and g.bump_cd <= 0.0 and (abs(k.vx) + abs(k.vz)) > 1.4:
            sfx("bump", 0.45)
            g.bump_cd = 0.09

        # Check if key fell into a floorboard hole!
        kh = over_hole(k.x, k.z, margin=0.22)
        if kh is not None:
            k.falling = 0.55
            k.x = lerp(k.x, kh.x, 0.5)
            k.z = lerp(k.z, kh.z, 0.5)
            k.vx = 0.0
            k.vz = 0.0
            g.shake = max(g.shake, 0.28)
            sfx("fail", 0.72)
            add_dust(k.x, 0.15, k.z, 0x7c5a34, 8)
            add_popup("KEY FELL IN HOLE!", k.x, 1.1, k.z, 0xff6b6b, 1.2)

    # 3. Update Furniture physics
    for f in g.furn:
        if f.gone:
            continue
        if f.falling > 0.0:
            f.falling -= d
            f.y -= 6.0 * d
            f.tilt_x += 90.0 * d
            if f.falling <= 0.0:
                f.gone = True
            continue

        f.x += f.vx * d
        f.z += f.vz * d
        f.ry = (f.ry + f.vry * d) % 360.0
        f_drag = 0.95 if on_slippery_rug(f.x, f.z) else f.drag
        damp = max(0.0, 1.0 - f_drag * d)
        f.vx *= damp
        f.vz *= damp
        f.vry *= max(0.0, 1.0 - 4.5 * d)

        k_spring = 28.0 if f.kind == "lamp" else 40.0
        f.vtilt_x += (-f.tilt_x * k_spring - f.vtilt_x * 5.0) * d
        f.vtilt_z += (-f.tilt_z * k_spring - f.vtilt_z * 5.0) * d
        f.tilt_x = clamp(f.tilt_x + f.vtilt_x * d, -24.0, 24.0)
        f.tilt_z = clamp(f.tilt_z + f.vtilt_z * d, -24.0, 24.0)

        if keep_body_in_room(f, allow_door=False) and g.bump_cd <= 0.0 and (abs(f.vx) + abs(f.vz)) > 1.8:
            sfx("bump", 0.50)
            g.bump_cd = 0.09
            add_dust(f.x, 0.2, f.z, 0xe8dec8, 2)

        # Small/light furniture pushed squarely over a floorboard hole drops down!
        if f.mass <= 1.45:
            fh = over_hole(f.x, f.z, margin=0.28)
            if fh is not None:
                f.falling = 0.45
                f.vx = 0.0
                f.vz = 0.0
                sfx("bump", 0.70)
                add_dust(f.x, 0.15, f.z, 0x8c6438, 6)

    # 4. Update Scared Cats!
    active_bodies = []
    if k.falling <= 0.0 and not k.locked_in:
        active_bodies.append(k)
    for f in g.furn:
        if not f.gone and f.falling <= 0.0:
            active_bodies.append(f)

    for c in g.cats:
        c.cd = max(0.0, c.cd - d)
        dxp = c.x - g.px
        dzp = c.z - g.pz
        dp = math.sqrt(dxp * dxp + dzp * dzp)
        c.alert = (dp < 3.6 and c.scare_t <= 0.0 and c.cd <= 0.0)

        # Get close to cat -> spooked!
        if dp < 2.55 and c.scare_t <= 0.0 and c.cd <= 0.0:
            c.scare_t = 1.65
            c.cd = 2.6
            g.cat_scares += 1
            if dp > 0.01:
                nx, nz = dxp / dp, dzp / dp
            else:
                nx, nz = 1.0, 0.0
            # Bolt away with a slight chaotic angle so it tears across the room
            ang = math.atan2(nz, nx) + rrange(-0.32, 0.32)
            bolt_spd = 12.2
            c.vx = math.cos(ang) * bolt_spd
            c.vz = math.sin(ang) * bolt_spd
            c.ry = math.degrees(math.atan2(c.vx, -c.vz))
            g.shake = max(g.shake, 0.24)
            sfx("shove", 0.90)
            add_dust(c.x, 0.25, c.z, 0xffffff, 6)
            add_popup("MEOW!!", c.x, 1.3, c.z, 0xffaa44, 0.95)

        if c.scare_t > 0.0:
            c.scare_t -= d
            c.run_t += d * 24.0
            c.y = abs(math.sin(c.run_t)) * 0.42
            c.x += c.vx * d
            c.z += c.vz * d

            # Bounce off room walls while running wild!
            if c.x < ROOM_X0 + c.rad:
                c.x = ROOM_X0 + c.rad
                c.vx = abs(c.vx)
            elif c.x > ROOM_X1 - c.rad:
                c.x = ROOM_X1 - c.rad
                c.vx = -abs(c.vx)
            if c.z < ROOM_Z0 + c.rad:
                c.z = ROOM_Z0 + c.rad
                c.vz = abs(c.vz)
            elif c.z > ROOM_Z1 - c.rad:
                c.z = ROOM_Z1 - c.rad
                c.vz = -abs(c.vz)
            for x0, x1, z0, z1 in g.walls:
                nx, nz, hx, hz = resolve_circle_aabb(c.x, c.z, c.rad, x0, x1, z0, z1)
                if hx:
                    c.x = nx
                    c.vx = -c.vx
                if hz:
                    c.z = nz
                    c.vz = -c.vz

            c.ry = math.degrees(math.atan2(c.vx, -c.vz))
            if rnd(1.0) < 0.45:
                add_dust(c.x, 0.1, c.z, 0xede2cf, 1)

            # Plow through furniture & key!
            for b in active_bodies:
                if collide_dynamic_pair(c, b, is_cat_a=True):
                    if g.bump_cd <= 0.0:
                        sfx("bump", 0.65)
                        g.bump_cd = 0.07
                    add_dust(b.x, 0.25, b.z, 0xffe4b8, 3)

            # Also bump player if cat runs right into them
            dx_pl = g.px - c.x
            dz_pl = g.pz - c.z
            d_pl = math.sqrt(dx_pl * dx_pl + dz_pl * dz_pl)
            if d_pl < c.rad + pr and d_pl > 0.01:
                nx, nz = dx_pl / d_pl, dz_pl / d_pl
                g.pvx += nx * 7.0
                g.pvz += nz * 7.0
        else:
            c.vx *= max(0.0, 1.0 - 8.0 * d)
            c.vz *= max(0.0, 1.0 - 8.0 * d)
            c.y = lerp(c.y, 0.0, min(1.0, d * 12.0))

    # 5. Dynamic-to-dynamic collisions (Key + Furniture, 2 passes)
    n_b = len(active_bodies)
    for _pass in range(2):
        for i in range(n_b):
            for j in range(i + 1, n_b):
                collide_dynamic_pair(active_bodies[i], active_bodies[j], is_cat_a=False)

    # 6. Player-to-dynamic continuous pushing (Sokoban core!)
    for obj in active_bodies:
        dx = obj.x - g.px
        dz = obj.z - g.pz
        min_d = pr + obj.rad
        d2 = dx * dx + dz * dz
        if d2 < min_d * min_d:
            dist = math.sqrt(d2) if d2 > 1e-6 else 0.01
            nx = dx / dist
            nz = dz / dist
            ov = min_d - dist

            # Responsive Sokoban push: key & light props yield smoothly; heavy couches still push steadily!
            obj_share = clamp(0.82 / obj.mass, 0.30, 0.78)
            p_share = 1.0 - obj_share
            g.px -= nx * ov * p_share
            g.pz -= nz * ov * p_share
            obj.x += nx * ov * obj_share
            obj.z += nz * ov * obj_share

            # Transfer steady pushing velocity along contact normal
            p_into = g.pvx * nx + g.pvz * nz
            if p_into > 0.0:
                push_v = (p_into * 1.12) / max(0.75, obj.mass * 0.65)
                obj.vx += nx * push_v * min(1.0, d * 16.0)
                obj.vz += nz * push_v * min(1.0, d * 16.0)
            if hasattr(obj, "vtilt_x"):
                obj.vtilt_x += nz * 5.0 * d
                obj.vtilt_z -= nx * 5.0 * d
            keep_body_in_room(obj, allow_door=False)

    # Re-clamp player after pushes
    g.px = clamp(g.px, ROOM_X0 + pr, ROOM_X1 - pr)
    g.pz = clamp(g.pz, ROOM_Z0 - 0.6 if (g.door_open and abs(g.px) < DOOR_HALF_W - 0.2) else ROOM_Z0 + pr, ROOM_Z1 - pr)
    for x0, x1, z0, z1 in g.walls:
        g.px, g.pz, _, _ = resolve_circle_aabb(g.px, g.pz, pr, x0, x1, z0, z1)

    # 7. Mousetraps! (Snap on player, key, or furniture)
    for m in g.mousetraps:
        m.cd = max(0.0, m.cd - d)
        m.snap_anim = max(0.0, m.snap_anim - d)
        if m.cd > 0.0:
            continue

        # Check player
        dxp = g.px - m.x
        dzp = g.pz - m.z
        dp = math.sqrt(dxp * dxp + dzp * dzp)
        if dp < m.rad + pr * 0.75:
            m.cd = 1.8
            m.snap_anim = 0.5
            nx = dxp / dp if dp > 0.01 else 0.0
            nz = dzp / dp if dp > 0.01 else 1.0
            g.pvx = nx * 11.0
            g.pvz = nz * 11.0
            g.shake = max(g.shake, 0.26)
            sfx("bump", 0.90)
            add_dust(m.x, 0.2, m.z, 0xffe058, 7)
            add_popup("SNAP!", m.x, 1.1, m.z, 0xff5a66, 0.9)
            continue

        # Check key and furniture
        for obj in active_bodies:
            dxo = obj.x - m.x
            dzo = obj.z - m.z
            do_ = math.sqrt(dxo * dxo + dzo * dzo)
            if do_ < m.rad + obj.rad * 0.75:
                m.cd = 1.8
                m.snap_anim = 0.5
                nx = dxo / do_ if do_ > 0.01 else 0.0
                nz = dzo / do_ if do_ > 0.01 else 1.0
                imp = 13.0 / max(0.7, obj.mass)
                obj.vx += nx * imp
                obj.vz += nz * imp
                g.shake = max(g.shake, 0.22)
                sfx("bump", 0.85)
                add_dust(m.x, 0.2, m.z, 0xffe058, 7)
                add_popup("SNAP!", m.x, 1.1, m.z, 0xffa844, 0.9)
                break

    # 8. Check if Player walked into a broken floorboard hole!
    ph = over_hole(g.px, g.pz, margin=0.22)
    if ph is not None:
        g.player_fall = 0.55
        g.px = lerp(g.px, ph.x, 0.45)
        g.pz = lerp(g.pz, ph.z, 0.45)
        g.pvx = 0.0
        g.pvz = 0.0
        g.shake = max(g.shake, 0.30)
        sfx("fail", 0.80)
        add_dust(g.px, 0.15, g.pz, 0x7c5a34, 8)
        add_popup("FELL THROUGH FLOOR!", g.px, 1.1, g.pz, 0xff5a66, 1.1)
        return

    # 9. Check if Key reached the Locked Door!
    if not g.door_open and k.falling <= 0.0:
        dkx = k.x - DOOR_X
        dkz = k.z - DOOR_LOCK_Z
        if math.sqrt(dkx * dkx + dkz * dkz) <= DOOR_LOCK_RAD:
            g.door_open = True
            k.locked_in = True
            k.x = DOOR_X
            k.z = DOOR_Z + 0.25
            k.vx = 0.0
            k.vz = 0.0
            g.shake = max(g.shake, 0.25)
            sfx("win", 0.72)
            add_dust(DOOR_X, 0.8, DOOR_Z + 0.3, 0xffe868, 12)
            add_popup("DOOR UNLOCKED!", DOOR_X, 2.0, DOOR_Z + 0.5, 0x62f29c, 1.4)

    if g.door_open:
        g.door_anim = min(1.0, g.door_anim + d * 3.5)
        # Walk through open door to advance to next room (or finish on Room 3)!
        if g.pz <= DOOR_EXIT_Z and abs(g.px - DOOR_X) <= DOOR_HALF_W:
            if g.room_idx + 1 < len(ROOMS):
                sfx("grab", 0.85)
                load_room(g.room_idx + 1)
            else:
                finish_run(True)
            return

    # 10. Smooth camera tracking
    target_cx = clamp(g.px * 0.30, -2.2, 2.2)
    target_cz = clamp(g.pz * 0.35 + 1.0, -1.2, 3.2)
    g.cam_x = lerp(g.cam_x, target_cx, min(1.0, d * 5.5))
    g.cam_z = lerp(g.cam_z, target_cz, min(1.0, d * 5.5))


def _update():
    d = min(dt(), 0.05)
    g.shake = max(0.0, g.shake - d * 2.5)
    g.shove_anim = max(0.0, g.shove_anim - d)
    g.shove_cd = max(0.0, g.shove_cd - d)
    g.bump_cd = max(0.0, g.bump_cd - d)
    g.room_banner_t = max(0.0, g.room_banner_t - d)

    # Update dust puffs & world-space popups
    alive_d = []
    for pt in g.dust:
        pt[6] += d
        pt[0] += pt[3] * d
        pt[1] += pt[4] * d
        pt[2] += pt[5] * d
        pt[4] -= 4.5 * d
        if pt[6] < pt[7]:
            alive_d.append(pt)
    g.dust = alive_d

    alive_p = []
    for p in g.popups:
        p[5] += d
        p[2] += d * 0.9
        if p[5] < p[6]:
            alive_p.append(p)
    g.popups = alive_p

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "play"
        return

    if g.state == "title":
        g.cam_x = math.sin(t() * 0.45) * 1.6
        g.cam_z = 1.6 + math.cos(t() * 0.45) * 0.8
        if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
            start_game()
        return

    if g.state == "over":
        if not challenge_mode() and t() - g.over_t > 0.55:
            if btnp(4) or keyp("enter") or keyp("space") or keyp("r") or mouse_btnp(0):
                start_game()
        return

    # Quick reset current room (R) - allowed in both normal & challenge modes so players never softlock!
    if keyp("r"):
        g.resets += 1
        load_room(g.room_idx)
        sfx("grab", 0.65)
        add_popup("ROOM RESET", 0.0, 1.4, 2.0, 0xffe058, 0.9)
        return

    g.elapsed += d
    if g.elapsed >= TIME_LIMIT:
        g.elapsed = TIME_LIMIT
        finish_run(False)
        return

    update_physics(d)


# ============================================================================
# 3D RENDERING
# ============================================================================

def draw_room():
    rd = g.room
    cls(rd["sky_col"])
    fog(rd["sky_col"], 20.0, 46.0)
    light(-0.35, -1.0, -0.45, 0.56)

    # Main hardwood floor
    plane(0.0, 0.0, 0.0, 15.2, 12.2, rd["floor_col"], tex=False)
    for fx in (-6.0, -4.0, -2.0, 0.0, 2.0, 4.0, 6.0):
        cube(fx, 0.01, 0.0, 0.05, 0.02, 12.0, rd["plank_col"])

    # South entry doormat
    cube(0.0, 0.03, 5.4, 2.6, 0.04, 1.0, 0x6b4828)

    # Slippery silk rugs (shiny icy-sheen rugs!)
    shimmer = 0.5 + 0.5 * math.sin(t() * 4.0)
    for r in g.rugs:
        cube(r.x, 0.025, r.z, r.hw * 2.0, 0.03, r.hd * 2.0, r.col1)
        cube(r.x, 0.032, r.z, r.hw * 1.75, 0.03, r.hd * 1.75, r.col2)
        # Subtle glossy sheen strip
        sheen_col = 0xd8f6ff if shimmer > 0.5 else 0xb6e8f8
        cube(r.x, 0.04, r.z - r.hd * 0.25, r.hw * 1.4, 0.02, 0.16, sheen_col)
        cube(r.x, 0.04, r.z + r.hd * 0.25, r.hw * 1.4, 0.02, 0.16, sheen_col)

    # Broken floorboard holes (dark pit + splintered plank edges + subfloor beams)
    for h in g.holes:
        # Dark void pit
        cube(h.x, 0.025, h.z, h.hw * 2.0, 0.05, h.hd * 2.0, 0x0b090e)
        # Subfloor wooden joists visible inside hole
        cube(h.x, 0.03, h.z - h.hd * 0.35, h.hw * 1.85, 0.04, 0.12, 0x2a1d14)
        cube(h.x, 0.03, h.z + h.hd * 0.35, h.hw * 1.85, 0.04, 0.12, 0x2a1d14)
        # Jagged splintered rim boards
        rim_col = 0x6a4220
        cube(h.x, 0.04, h.z - h.hd - 0.06, h.hw * 2.15, 0.06, 0.14, rim_col)
        cube(h.x, 0.04, h.z + h.hd + 0.06, h.hw * 2.15, 0.06, 0.14, rim_col)
        cube(h.x - h.hw - 0.06, 0.04, h.z, 0.14, 0.06, h.hd * 2.15, rim_col)
        cube(h.x + h.hw + 0.06, 0.04, h.z, 0.14, 0.06, h.hd * 2.15, rim_col)
        # Caution corner splinters
        cube(h.x - h.hw * 0.7, 0.06, h.z - h.hd * 0.85, 0.35, 0.05, 0.16, 0x8e5c30, ry=18)
        cube(h.x + h.hw * 0.65, 0.06, h.z + h.hd * 0.85, 0.38, 0.05, 0.16, 0x8e5c30, ry=-22)

    # Outer walls
    wcol = rd["wall_col"]
    cube(-7.7, 1.35, 0.0, 0.4, 2.7, 12.6, wcol)
    cube(7.7, 1.35, 0.0, 0.4, 2.7, 12.6, wcol)
    # South low wall (kept short so camera never clips)
    cube(0.0, 0.42, 6.2, 15.8, 0.84, 0.4, 0xa89278)
    # North wall split around the central doorway (x from -1.35 to 1.35)
    cube(-4.55, 1.45, -6.2, 6.4, 2.9, 0.4, wcol)
    cube(4.55, 1.45, -6.2, 6.4, 2.9, 0.4, wcol)
    cube(0.0, 2.65, -6.2, 2.8, 0.5, 0.44, wcol)

    # Interior divider walls (if any)
    for x0, x1, z0, z1 in g.walls:
        cx = (x0 + x1) * 0.5
        cz = (z0 + z1) * 0.5
        cube(cx, 1.15, cz, x1 - x0, 2.3, z1 - z0, wcol)

    # Doorframe & Lock Zone on North Wall
    cube(-1.42, 1.3, -6.05, 0.22, 2.6, 0.55, 0x6a4020)
    cube(1.42, 1.3, -6.05, 0.22, 2.6, 0.55, 0x6a4020)
    cube(0.0, 2.52, -6.05, 3.05, 0.22, 0.55, 0x6a4020)

    # Glowing floor lock mat in front of door
    pulse = 0.5 + 0.5 * math.sin(t() * 5.0)
    if g.door_open:
        mat_col = 0x62f29c if pulse > 0.5 else 0x3ec478
    else:
        mat_col = 0xffe058 if pulse > 0.5 else 0xd8a832
    cube(DOOR_X, 0.035, DOOR_LOCK_Z, 2.3, 0.04, 1.5, mat_col)
    cube(DOOR_X, 0.045, DOOR_LOCK_Z, 1.8, 0.04, 1.0, 0x263244 if not g.door_open else 0xb8ffda)

    # Door panel (swings open into the doorway when unlocked!)
    if g.door_anim < 0.98:
        ang = g.door_anim * 85.0
        rad = math.radians(ang)
        # Pivot around left hinge (-1.3, -6.0)
        dx = 1.3 * math.cos(rad)
        dz = -1.3 * math.sin(rad)
        door_col = 0x8e562c if g.room_idx < 2 else 0xb88628
        cube(-1.3 + dx, 1.25, -6.0 + dz, 2.6, 2.45, 0.18, door_col, ry=ang)
        if not g.door_open:
            # Big golden padlock on the locked door
            cube(0.0, 1.25, -5.85, 0.55, 0.62, 0.16, 0xffd23c)
            cube(0.0, 1.20, -5.75, 0.14, 0.28, 0.06, 0x221810)

    # Beyond the doorway: warm corridor or Golden Attic Ladder on Room 3!
    if g.room_idx == len(ROOMS) - 1:
        # Glowing Attic Hatch & Ladder behind final door
        cube(0.0, 0.02, -7.2, 2.8, 0.05, 2.2, 0xffe878)
        cube(-0.52, 1.4, -7.3, 0.12, 2.8, 0.14, 0xc9924c, rx=-14)
        cube(0.52, 1.4, -7.3, 0.12, 2.8, 0.14, 0xc9924c, rx=-14)
        for ri in range(6):
            cube(0.0, 0.4 + ri * 0.42, -7.05 - ri * 0.1, 1.0, 0.09, 0.12, 0xe8b86a)
    else:
        cube(0.0, 0.02, -7.0, 2.8, 0.05, 1.8, 0xffe4a0 if g.door_open else 0x2a241e)


def draw_key():
    k = g.key
    if k.locked_in:
        return
    x, y, z, ry = k.x, k.y, k.z, k.ry
    rad = math.radians(ry)
    c_ry = math.cos(rad)
    s_ry = math.sin(rad)

    def loc(lx, ly, lz):
        return (x + lx * c_ry + lz * s_ry, y + ly, z - lx * s_ry + lz * c_ry)

    # Subtle glowing ring underneath key so it stands out immediately
    if k.falling <= 0.0:
        glow = 0xfff078 if (int(t() * 4.0) % 2 == 0) else 0xffcc30
        cyl(x, 0.03, z, k.rad + 0.12, 0.03, glow)

    # Oversized gleaming golden skeleton key resting horizontally on the floor!
    hover_y = 0.28 + (math.sin(t() * 4.5) * 0.04 if k.falling <= 0.0 else 0.0)
    # Key bow (handle ring)
    bx, by, bz = loc(-0.32, hover_y, 0.0)
    cyl(bx, by - 0.10, bz, 0.28, 0.18, 0xffd438)
    cyl(bx, by - 0.09, bz, 0.13, 0.20, 0x8a5e14)
    # Key shaft
    sx, sy, sz = loc(0.14, hover_y, 0.0)
    cube(sx, sy, sz, 0.68, 0.14, 0.14, 0xffe258, ry=ry)
    # Key teeth
    t1x, t1y, t1z = loc(0.32, hover_y, 0.16)
    cube(t1x, t1y, t1z, 0.12, 0.14, 0.22, 0xffc824, ry=ry)
    t2x, t2y, t2z = loc(0.46, hover_y, 0.18)
    cube(t2x, t2y, t2z, 0.12, 0.14, 0.26, 0xffc824, ry=ry)


def draw_mousetrap(m):
    x, z, ry = m.x, m.z, m.ry
    rad = math.radians(ry)
    c_ry = math.cos(rad)
    s_ry = math.sin(rad)

    def loc(lx, ly, lz):
        return (x + lx * c_ry + lz * s_ry, ly, z - lx * s_ry + lz * c_ry)

    # Wooden base
    cube(x, 0.07, z, 0.72, 0.10, 0.96, 0xd4a464, ry=ry)
    # Metal snap bar (flips forward when snapped!)
    bar_z = 0.25 if m.snap_anim > 0.0 else -0.22
    bx, by, bz = loc(0.0, 0.18, bar_z)
    cube(bx, by, bz, 0.58, 0.06, 0.08, 0xb8c4d4, ry=ry)
    # Spring coil in center
    cube(x, 0.15, z, 0.64, 0.08, 0.08, 0x8894a4, ry=ry)
    # Bright yellow cheese wedge on trigger plate
    if m.cd <= 0.0:
        cx, cy, cz = loc(0.0, 0.20, 0.24)
        cube(cx, cy, cz, 0.28, 0.16, 0.24, 0xffe03c, ry=ry + 20)


def draw_cat(c):
    x, y, z, ry = c.x, c.y, c.z, c.ry
    rad = math.radians(ry)
    c_ry = math.cos(rad)
    s_ry = math.sin(rad)

    def loc(lx, ly, lz):
        return (x + lx * c_ry + lz * s_ry, y + ly, z - lx * s_ry + lz * c_ry)

    # Soft shadow & warning ring when player gets near
    cyl(x, 0.03, z, 0.48, 0.03, 0x2e2218)
    if c.alert:
        cyl(x, 0.04, z, 0.72, 0.03, 0xffaa44)

    # Body
    cube(x, y + 0.34, z, 0.46, 0.34, 0.76, c.fur, ry=ry)
    # Chest patch
    cx, cy, cz = loc(0.0, 0.30, -0.34)
    cube(cx, cy, cz, 0.30, 0.24, 0.14, c.accent, ry=ry)

    # Head
    hx, hy, hz = loc(0.0, 0.56, -0.36)
    cube(hx, hy, hz, 0.38, 0.34, 0.36, c.fur, ry=ry)
    # Pointy ears
    for side in (-0.13, 0.13):
        ex, ey, ez = loc(side, 0.78, -0.34)
        cube(ex, ey, ez, 0.10, 0.16, 0.10, c.fur, ry=ry)
    # Glowing eyes
    eye_col = 0xffe844 if c.scare_t <= 0.0 else 0xffffff
    for side in (-0.09, 0.09):
        ex, ey, ez = loc(side, 0.58, -0.54)
        cube(ex, ey, ez, 0.07, 0.07, 0.05, eye_col, ry=ry)

    # Paws (animate fast when sprinting!)
    leg_s = math.sin(c.run_t) * 0.14 if c.scare_t > 0.0 else 0.0
    for sx in (-0.14, 0.14):
        for sz in (-0.24, 0.24):
            px, py, pz = loc(sx, 0.12, sz + (leg_s if sz < 0 else -leg_s))
            cube(px, py, pz, 0.12, 0.24, 0.14, c.accent, ry=ry)

    # Tail (wags gently when calm, sticks straight up puffed when scared!)
    tail_wag = 0.0 if c.scare_t > 0.0 else math.sin(t() * 3.5 + c.x) * 20.0
    tail_rx = 12.0 if c.scare_t > 0.0 else -25.0
    tx, ty, tz = loc(0.0, 0.62 if c.scare_t > 0.0 else 0.52, 0.44)
    cube(tx, ty, tz, 0.12 if c.scare_t > 0.0 else 0.09, 0.52, 0.12 if c.scare_t > 0.0 else 0.09, c.fur, rx=tail_rx, ry=ry + tail_wag)


def draw_furniture_item(f):
    if f.gone:
        return
    x, y, z, ry = f.x, f.y, f.z, f.ry
    tx, tz = f.tilt_x, f.tilt_z
    rad_ry = math.radians(ry)
    c_ry = math.cos(rad_ry)
    s_ry = math.sin(rad_ry)

    def loc(lx, ly, lz):
        wx = x + lx * c_ry + lz * s_ry
        wz = z - lx * s_ry + lz * c_ry
        return (wx, y + ly, wz)

    if f.kind == "couch":
        cube(x, y + 0.34, z, 2.2, 0.44, 1.0, f.col, rx=tx, ry=ry, rz=tz)
        bx, by, bz = loc(0.0, 0.72, -0.34)
        cube(bx, by, bz, 2.2, 0.60, 0.30, f.col, rx=tx, ry=ry, rz=tz)
        for side in (-0.98, 0.98):
            ax, ay, az = loc(side, 0.54, 0.04)
            cube(ax, ay, az, 0.26, 0.52, 1.0, 0x8e2c3a if f.col == 0xb83c4c else 0x226068, rx=tx, ry=ry, rz=tz)
        px1, py1, pz1 = loc(-0.62, 0.64, -0.04)
        cube(px1, py1, pz1, 0.40, 0.32, 0.22, 0xffd25a, rx=tx, ry=ry + 18, rz=tz)

    elif f.kind == "table":
        cube(x, y + 0.66, z, 1.65, 0.14, 1.10, f.col, rx=tx, ry=ry, rz=tz)
        for lx in (-0.68, 0.68):
            for lz in (-0.42, 0.42):
                px, py, pz = loc(lx, 0.32, lz)
                cube(px, py, pz, 0.14, 0.64, 0.14, 0x6a3e20, ry=ry)
        mx, my, mz = loc(0.30, 0.73, 0.10)
        cyl(mx, my, mz, 0.12, 0.22, 0x58c4e8)

    elif f.kind == "armchair":
        cube(x, y + 0.36, z, 1.30, 0.44, 1.12, f.col, rx=tx, ry=ry, rz=tz)
        bx, by, bz = loc(0.0, 0.74, -0.40)
        cube(bx, by, bz, 1.30, 0.64, 0.30, f.col, rx=tx, ry=ry, rz=tz)
        for side in (-0.54, 0.54):
            ax, ay, az = loc(side, 0.56, 0.02)
            cube(ax, ay, az, 0.24, 0.50, 1.10, 0xa87c24 if f.col == 0xd8a63c else 0x36723e, rx=tx, ry=ry, rz=tz)

    elif f.kind == "lamp":
        cyl(x, y, z, 0.34, 0.10, 0x7c5a28)
        lean_x = math.sin(math.radians(tz)) * 0.85
        lean_z = math.sin(math.radians(tx)) * 0.85
        cube(x - lean_x * 0.45, y + 0.90, z + lean_z * 0.45, 0.10, 1.60, 0.10, 0xd8b24c, rx=tx, ry=ry, rz=tz)
        cube(x - lean_x * 0.90, y + 1.68, z + lean_z * 0.90, 0.64, 0.48, 0.64, f.col, rx=tx, ry=ry, rz=tz)
        sphere(x - lean_x * 0.90, y + 1.64, z + lean_z * 0.90, 0.20, 0xfff8cc)

    elif f.kind == "ottoman":
        cyl(x, y + 0.06, z, 0.50, 0.42, f.col)
        cyl(x, y + 0.46, z, 0.46, 0.12, 0xffe4b8)

    elif f.kind == "bookshelf":
        cube(x, y + 0.92, z, 1.80, 1.80, 0.64, f.col, rx=tx, ry=ry, rz=tz)
        for shelf_y, bcol in ((0.44, 0xe84c4c), (0.92, 0x4ca8e8), (1.40, 0x62d26e)):
            bx, by, bz = loc(0.0, shelf_y, 0.28)
            cube(bx, by, bz, 1.48, 0.26, 0.16, bcol, rx=tx, ry=ry, rz=tz)

    else:  # moving box
        cube(x, y + 0.46, z, 0.96, 0.92, 0.96, f.col, rx=tx, ry=ry, rz=tz)
        cube(x, y + 0.94, z, 0.98, 0.04, 0.18, 0x8a6438, rx=tx, ry=ry, rz=tz)


def draw_player():
    x, y, z = g.px, g.py, g.pz
    moving = (abs(g.pvx) + abs(g.pvz)) > 0.3 and g.player_fall <= 0.0

    if g.player_fall <= 0.0:
        cyl(x, 0.03, z, 0.38, 0.03, 0x3b2a1c)

    if g.shove_anim > 0.0:
        pose = (-0.26, 1.18, 0.56, 0.26, 1.18, 0.56)
        expr = "strain"
    elif moving:
        pose = (-0.28, 1.12, 0.34, 0.28, 1.12, 0.34)
        expr = "strain"
    elif g.player_fall > 0.0:
        pose = (-0.42, 1.55, 0.15, 0.42, 1.55, 0.15)
        expr = "shock"
    else:
        pose = None
        expr = "neutral"

    draw_person(
        x, y, z,
        yaw=180.0 - g.face,
        scale=0.88,
        walk_t=g.walk_t,
        walk_amp=1.0 if moving else 0.0,
        expr=expr,
        skin=0xffd2a8,
        hair=0x5c381c,
        hair_style="tuft",
        shirt=0x3898e8,
        pants=0x2c4268,
        arm_pose=pose,
    )


def draw_hud():
    now = t()
    basis = cam_basis(get_cam_tuple())

    if g.state == "verb":
        ui_verb_flash("MOVE IT!", "PUSH THE KEY TO THE DOOR!", g.verb_t / 0.9, 0xffe058)
        return

    if g.state == "play":
        # Floating 2D Key marker so the golden key is always easy to spot
        if not g.key.locked_in and g.key.falling <= 0.0:
            kp = project_pt(basis, g.key.x, 1.05, g.key.z)
            if kp is not None:
                kx = clamp(int(kp[0]) - 8, 8, 300)
                ky = clamp(int(kp[1]) - 8, 24, 212)
                bob = int(math.sin(now * 6.0) * 2.0)
                shadow_text("KEY", kx, ky + bob, 0xffe858, small=True)

        # Floating Door status marker
        dp = project_pt(basis, DOOR_X, 2.55, DOOR_Z + 0.2)
        if dp is not None:
            dx = clamp(int(dp[0]), 36, 284)
            dy = clamp(int(dp[1]) - 6, 24, 210)
            bob = int(math.sin(now * 5.0) * 2.0)
            if g.door_open:
                lbl = "ATTIC!" if g.room_idx == len(ROOMS) - 1 else "NEXT ROOM!"
                shadow_text(lbl, dx - len(lbl) * 2, dy + bob, 0x62f29c, small=True)
            else:
                lbl = "PUSH KEY HERE"
                shadow_text(lbl, dx - len(lbl) * 2, dy + bob, 0xffe058, small=True)

        # Cat alert "?" or "!" indicator
        for c in g.cats:
            if c.scare_t > 0.0 or c.alert:
                cp = project_pt(basis, c.x, c.y + 1.25, c.z)
                if cp is not None:
                    sym = "!" if c.scare_t > 0.0 else "?"
                    col = 0xff5a66 if c.scare_t > 0.0 else 0xffd24c
                    shadow_text(sym, int(cp[0]) - 3, int(cp[1]) - 8, col)

        # World-space floating popups
        for p in g.popups:
            pp = project_pt(basis, p[1], p[2], p[3])
            if pp is not None:
                px = clamp(int(pp[0]) - len(p[0]) * 2, 6, 314 - len(p[0]) * 4)
                py = clamp(int(pp[1]), 24, 214)
                shadow_text(p[0], px, py, p[4], small=True)

        # Brief room name banner on room entry
        if g.room_banner_t > 0.0:
            rect(86, 32, 148, 22, 0xc80c1220)
            rect(86, 32, 148, 2, 0xffe058)
            center_text("ROOM " + str(g.room_idx + 1) + "/3: " + g.room["name"], 38, 0xffe058, small=True)

    # Top HUD bar
    rect(0, 0, 320, 20, 0xcc0c1220)
    rect(0, 19, 320, 1, 0x304868)
    rm_lbl = "RM " + str(g.room_idx + 1) + "/" + str(len(ROOMS))
    shadow_text(rm_lbl, 8, 4, 0x46c8ff)

    rem = max(0.0, TIME_LIMIT - g.elapsed)
    t_col = 0xff4858 if rem <= 15.0 else 0xffffff
    center_text("TIME " + fmt_time(g.elapsed) + "s", 4, t_col)

    st_str = "OPEN!" if g.door_open else "LOCKED"
    st_col = 0x62f29c if g.door_open else 0xffe058
    shadow_text(st_str, 312 - len(st_str) * 7, 4, st_col)

    frac = clamp(rem / TIME_LIMIT, 0.0, 1.0)
    rect(0, 18, int(320 * frac), 2, 0xff4858 if rem <= 15.0 else 0x62f29c)

    # Bottom controls strip
    if g.state == "play":
        rect(0, 226, 320, 14, 0xa80b101c)
        center_text("WASD:PUSH KEY & PROPS   SPACE:NUDGE   R:RESET ROOM", 230, 0xc8daf0, small=True)

    # Title Overlay
    if g.state == "title":
        rect(0, 0, 320, 240, 0x90080e18)
        rect(18, 26, 284, 184, 0xe8101828)
        rect(18, 26, 284, 3, 0xffe058)
        rect(18, 208, 284, 2, 0x304868)
        center_text("HOUSE GAUNTLET - 3D SOKOBAN", 36, 0x46c8ff, small=True)
        center_text("ATTIC PATH", 49, 0xffe058)
        center_text("FIND THE KEY IN EACH ROOM & PUSH IT TO THE DOOR!", 72, 0xffffff, small=True)
        center_text("NO PICKING UP - CONTINUOUS 3D PUSHING ONLY!", 83, 0xc8daf0, small=True)
        rect(30, 96, 260, 62, 0x18253a)
        center_text("WASD / ARROWS : WALK & PUSH", 102, 0x9ec8e8, small=True)
        center_text("SPACE : FORWARD NUDGE   -   R : RESET ROOM", 112, 0x9ec8e8, small=True)
        center_text("WATCH OUT FOR: BROKEN FLOORBOARD HOLES,", 125, 0xffb86c, small=True)
        center_text("JUMPY CATS, SLICK SILK RUGS & MOUSETRAPS!", 135, 0xffb86c, small=True)
        center_text("CLEAR ALL 3 ROOMS TO REACH THE ATTIC!", 146, 0x62f29c, small=True)
        pulse = (int(now * 3.0) % 2) == 0
        center_text("CLICK OR SPACE TO START", 170, 0x62f29c if pulse else 0x3ac272)
        if g.best_score > 0:
            center_text("BEST: " + str(g.best_score) + " (" + fmt_time(g.best_time) + "s)", 192, 0xffe058, small=True)

    # Game Over / Win Overlay
    elif g.state == "over":
        rect(0, 0, 320, 240, 0xb0080d16)
        rect(32, 34, 256, 168, 0xec101828)
        rect(32, 34, 256, 3, 0x62f29c if g.won else 0xff5a66)
        rect(32, 200, 256, 2, 0x304868)
        center_text("REACHED THE ATTIC!" if g.won else "LOCKED OUT!", 46, 0x62f29c if g.won else 0xff5a66)
        center_text("SCORE: " + str(g.score), 74, 0xffe058)
        center_text("TIME: " + fmt_time(g.elapsed) + "s", 96, 0xffffff)
        center_text("ROOMS CLEARED: " + str(len(ROOMS) if g.won else g.room_idx) + "/3", 114, 0x46c8ff)
        center_text("CATS SPOOKED: " + str(g.cat_scares) + "   RESETS: " + str(g.resets), 132, 0xc8daf0, small=True)
        if not challenge_mode():
            pulse = (int(now * 3.0) % 2) == 0
            center_text("CLICK OR SPACE TO PLAY AGAIN", 166, 0x62f29c if pulse else 0x3ac272)


def _draw():
    cx, cy, cz, tx, ty, tz, fov = get_cam_tuple()
    cam(cx, cy, cz, tx, ty, tz, fov)
    draw_room()
    for m in g.mousetraps:
        draw_mousetrap(m)
    for f in g.furn:
        draw_furniture_item(f)
    draw_key()
    for c in g.cats:
        draw_cat(c)
    draw_player()
    for pt in g.dust:
        s = max(0.05, 0.22 * (1.0 - pt[6] / pt[7]))
        cube(pt[0], pt[1], pt[2], s, s, s, pt[8])
    draw_hud()
