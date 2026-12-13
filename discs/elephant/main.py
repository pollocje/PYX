# ELEPHANT
import math
from pyx_ui import ui_verb_flash
from pyx_score import quick_score, fmt_detail

class Obj:
    pass

g = Obj()
g.best = 0

CITY_STEP = 8.0
FLOOR_H = 1.2
PLANE_Y = 23.5
ROAD_LINES = (-12.0, -4.0, 4.0, 12.0)
CITY_BOUND = 20.5

BLDG_COLORS = (
    0x4e7aa8,
    0xb85d43,
    0x3e8e8b,
    0x6a7384,
    0xc29346,
    0x9e4444,
    0x5c8d76,
    0x765c96,
)

CAR_COLORS = (0xf4c430, 0xd93838, 0x3b7dd8, 0xe8edf2, 0x45a86b)

RAD2DEG = 57.295779513

def deg(r):
    return r * RAD2DEG

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)

def lerp(a, b, f):
    return a + (b - a) * f

def hypot(a, b):
    return math.sqrt(a * a + b * b)

def wrap_angle(a):
    while a > math.pi:
        a -= math.pi * 2.0
    while a < -math.pi:
        a += math.pi * 2.0
    return a

def ctext(s, y, col, small=False):
    cw = 4 if small else 7
    x = int(160 - len(s) * cw * 0.5)
    text(s, x + 1, y + 1, 0x080a12, small=small)
    text(s, x, y, col, small=small)

def ltext(s, x, y, col, small=False):
    text(s, x + 1, y + 1, 0x080a12, small=small)
    text(s, x, y, col, small=small)

def rtext(s, rx, y, col, small=False):
    cw = 4 if small else 7
    x = int(rx - len(s) * cw)
    text(s, x + 1, y + 1, 0x080a12, small=small)
    text(s, x, y, col, small=small)

def rot_xyz(lx, ly, lz, rx, ry, rz):
    cz = math.cos(rz)
    sz = math.sin(rz)
    x1 = lx * cz - ly * sz
    y1 = lx * sz + ly * cz
    z1 = lz

    cx = math.cos(rx)
    sx = math.sin(rx)
    y2 = y1 * cx - z1 * sx
    z2 = y1 * sx + z1 * cx
    x2 = x1

    cy = math.cos(ry)
    sy = math.sin(ry)
    x3 = x2 * cy - z2 * sy
    z3 = x2 * sy + z2 * cy
    return x3, y2, z3

def build_city():
    g.buildings = []
    idx = 0
    for bz in range(-2, 3):
        for bx in range(-2, 3):
            b = Obj()
            b.idx = idx
            idx += 1
            b.x = bx * CITY_STEP
            b.z = bz * CITY_STEP
            if bx == 0 and bz == 0:
                b.special = "statue"
                b.w = 4.2
                b.d = 4.2
                b.max_floors = 3
                b.floors_alive = 3
                b.statue_alive = True
                b.color = 0xd6cdb8
            else:
                b.special = "normal"
                b.w = 3.8 + rnd(1.0)
                b.d = 3.8 + rnd(1.0)
                dist_center = abs(bx) + abs(bz)
                base_f = 7 if dist_center <= 2 else 5
                b.max_floors = base_f + int(rnd(4))
                b.floors_alive = b.max_floors
                b.statue_alive = False
                b.color = BLDG_COLORS[int(rnd(len(BLDG_COLORS)))]
            b.state = "standing"   # "standing", "toppling", "collapsed"
            b.tilt = 0.0
            b.tilt_vel = 0.0
            b.fall_dx = 1.0
            b.fall_dz = 0.0
            b.fall_ry = 0.0
            b.hit_targets = []
            b.hit_cd = 0.0
            b.crack_lvl = 0.0
            b.dust_cd = 0.0
            b.chain_depth = 0
            g.buildings.append(b)

    g.cars = []
    for i in range(18):
        c = Obj()
        c.is_tanker = (i < 4)
        c.axis = i % 2
        road_idx = int(rnd(len(ROAD_LINES)))
        lane = 0.65 if (i % 4 < 2) else -0.65
        c.dir = 1.0 if lane > 0 else -1.0
        if c.axis == 0:
            c.z = ROAD_LINES[road_idx] + lane
            c.x = -19.0 + rnd(38.0)
        else:
            c.x = ROAD_LINES[road_idx] + lane
            c.z = -19.0 + rnd(38.0)
        c.speed = (4.2 + rnd(1.8)) if c.is_tanker else (5.5 + rnd(4.0))
        c.color = 0xd92b2b if c.is_tanker else CAR_COLORS[int(rnd(len(CAR_COLORS)))]
        c.alive = True
        g.cars.append(c)

    g.peds = []
    for i in range(28):
        p = Obj()
        bx = int(rnd(5)) - 2
        bz = int(rnd(5)) - 2
        side = i % 4
        off = 2.55
        p.x = bx * CITY_STEP + (off if side == 0 else (-off if side == 1 else rnd(4.4) - 2.2))
        p.z = bz * CITY_STEP + (off if side == 2 else (-off if side == 3 else rnd(4.4) - 2.2))
        ang = rnd(math.pi * 2.0)
        p.vx = math.cos(ang) * 1.1
        p.vz = math.sin(ang) * 1.1
        p.color = CAR_COLORS[int(rnd(len(CAR_COLORS)))]
        p.alive = True
        p.phase = rnd(6.28)
        g.peds.append(p)

    g.rubble = []
    g.slabs = []
    g.particles = []
    g.dust = []
    g.splats = []
    g.rings = []
    g.chunks = []
    g.popups = []

def reset_plane():
    g.plane = Obj()
    g.plane.x = -8.0
    g.plane.y = PLANE_Y
    g.plane.z = 15.0
    g.plane.yaw = 0.45
    g.plane.roll = 0.0
    g.plane.speed = 10.5

def start_run():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "play"
    g.phase = "fly"
    g.submitted = False
    g.score = 0
    g.raw_dmg = 0
    g.drops_left = 3
    g.drop_num = 1
    g.drop_score = 0
    g.combo = 0
    g.max_combo = 0
    g.floors_smashed = 0
    g.buildings_toppled = 0
    g.chain_reactions = 0
    g.cars_crushed = 0
    g.peds_splatted = 0
    g.shake = 0.0
    g.combo_timer = 0.0
    g.combo_label = ""
    g.phase_timer = 0.0
    g.flash = 0.0
    build_city()
    reset_plane()
    g.cam_x = g.plane.x - 9.0
    g.cam_y = g.plane.y + 6.0
    g.cam_z = g.plane.z + 10.0
    g.cam_tx = g.plane.x
    g.cam_ty = 3.0
    g.cam_tz = g.plane.z
    g.cam_fov = 62.0
    sfx("ui", 0.7)

def end_run():
    g.state = "over"
    g.over_t = t()
    g.raw_dmg = int(g.score)
    g.score = quick_score(clamp(g.raw_dmg / 12000.0, 0.0, 1.0))
    if g.score > g.best:
        g.best = g.score
    if not g.submitted:
        g.submitted = True
        challenge_submit(g.score, fmt_detail(f"${g.raw_dmg}K {g.buildings_toppled}T"))
    sfx("ui", 0.8)

def add_popup(txt, x, y, z, col=0xffe04a):
    p = Obj()
    p.txt = txt
    p.x = x
    p.y = y
    p.z = z
    p.life = 1.4
    p.col = col
    g.popups.append(p)

def add_combo(pts, label_hint, x, y, z, col=0xffe04a):
    g.combo += 1
    if g.combo > g.max_combo:
        g.max_combo = g.combo
    mult = min(g.combo, 10)
    gained = int(pts * mult)
    g.score += gained
    g.drop_score += gained
    g.combo_timer = 2.1
    if label_hint in ("DOMINO COLLAPSE!", "TANKER KABOOM!", "GOLDEN STATUE!", "PIECE SMASH!"):
        g.combo_label = f"{label_hint} x{g.combo}"
    elif g.combo >= 8:
        g.combo_label = f"CITY APOCALYPSE! x{g.combo}"
    elif g.combo >= 5:
        g.combo_label = f"CHAIN DESTRUCTION! x{g.combo}"
    elif g.combo >= 3:
        g.combo_label = f"MEGA COLLAPSE! x{g.combo}"
    elif g.combo == 2:
        g.combo_label = "DOUBLE CRUNCH! x2"
    else:
        g.combo_label = label_hint
    add_popup(f"+${gained}K", x, y + 1.2, z, col)

def spawn_dust(x, y, z, count=8, scale=1.0, spread=2.4):
    for i in range(count):
        if len(g.dust) > 85:
            g.dust.pop(0)
        du = Obj()
        ang = rnd(math.pi * 2.0)
        spd = (1.2 + rnd(4.2)) * scale
        du.x = x + (rnd(spread) - spread * 0.5)
        du.y = max(0.3, y + rnd(1.0))
        du.z = z + (rnd(spread) - spread * 0.5)
        du.vx = math.cos(ang) * spd
        du.vy = (1.2 + rnd(2.8)) * scale
        du.vz = math.sin(ang) * spd
        du.r = (0.45 + rnd(0.55)) * scale
        du.grow = (1.1 + rnd(0.9)) * scale
        du.col = 0xc8c2b6 if i % 2 == 0 else 0xa6a096
        du.life = 1.0 + rnd(0.9)
        g.dust.append(du)

def spawn_rubble(x, y, z, col, count=8):
    for i in range(count):
        if len(g.rubble) > 110:
            g.rubble.pop(0)
        r = Obj()
        ang = rnd(math.pi * 2.0)
        spd = 2.5 + rnd(8.5)
        r.x = x + (rnd(2.2) - 1.1)
        r.y = y + rnd(0.9)
        r.z = z + (rnd(2.2) - 1.1)
        r.vx = math.cos(ang) * spd
        r.vy = 3.0 + rnd(7.5)
        r.vz = math.sin(ang) * spd
        r.sz = 0.35 + rnd(0.5)
        r.rx = rnd(6.28)
        r.ry = rnd(6.28)
        r.col = col
        r.settled = False
        g.rubble.append(r)

def spawn_building_slabs(x, y, z, col, dir_x, dir_z, count=4, speed_mult=1.0):
    for i in range(count):
        if len(g.slabs) > 42:
            g.slabs.pop(0)
        sl = Obj()
        ang = rnd(math.pi * 2.0)
        sl.x = x + (rnd(2.0) - 1.0)
        sl.y = max(0.6, y + (rnd(1.2) - 0.4))
        sl.z = z + (rnd(2.0) - 1.0)
        sl.vx = (dir_x * (4.5 + rnd(5.5)) + math.cos(ang) * (2.0 + rnd(3.5))) * speed_mult
        sl.vy = (3.5 + rnd(6.5)) * speed_mult
        sl.vz = (dir_z * (4.5 + rnd(5.5)) + math.sin(ang) * (2.0 + rnd(3.5))) * speed_mult
        sl.sx = 1.2 + rnd(1.1)
        sl.sy = 0.55 + rnd(0.45)
        sl.sz = 1.2 + rnd(1.1)
        sl.rx = rnd(6.28)
        sl.ry = rnd(6.28)
        sl.rz = rnd(6.28)
        sl.vrx = rnd(8.0) - 4.0
        sl.vry = rnd(8.0) - 4.0
        sl.vrz = rnd(8.0) - 4.0
        sl.col = col if i % 2 == 0 else 0x525a68
        sl.bounces = 0
        sl.settled = False
        sl.hit_cd = 0.1
        g.slabs.append(sl)

def spawn_gore(x, y, z, count=14):
    for i in range(count):
        if len(g.particles) > 140:
            g.particles.pop(0)
        p = Obj()
        ang = rnd(math.pi * 2.0)
        spd = 2.5 + rnd(10.0)
        p.x = x
        p.y = y + 0.3
        p.z = z
        p.vx = math.cos(ang) * spd
        p.vy = 3.0 + rnd(9.0)
        p.vz = math.sin(ang) * spd
        p.r = 0.14 + rnd(0.24)
        p.col = 0xd91c24 if i % 3 != 0 else 0xff343e
        p.life = 1.5 + rnd(1.0)
        p.kind = "blood"
        g.particles.append(p)

def spawn_fire(x, y, z, count=18):
    for i in range(count):
        if len(g.particles) > 140:
            g.particles.pop(0)
        p = Obj()
        ang = rnd(math.pi * 2.0)
        spd = 2.0 + rnd(11.5)
        p.x = x
        p.y = y + 0.4
        p.z = z
        p.vx = math.cos(ang) * spd
        p.vy = 4.0 + rnd(10.0)
        p.vz = math.sin(ang) * spd
        p.r = 0.35 + rnd(0.6)
        p.col = 0xff7b1c if i % 2 == 0 else 0xffe04a
        p.life = 0.65 + rnd(0.55)
        p.kind = "fire"
        g.particles.append(p)

def add_splat(x, z, r):
    if len(g.splats) > 80:
        g.splats.pop(0)
    s = Obj()
    s.x = x
    s.z = z
    s.r = r
    s.col = 0xb8141c if rnd(2.0) < 1.0 else 0xd91e28
    g.splats.append(s)

def add_ring(x, y, z, max_r, col=0xffa834):
    r = Obj()
    r.x = x
    r.y = y
    r.z = z
    r.r = 0.5
    r.max_r = max_r
    r.col = col
    r.life = 0.48
    r.max_life = 0.48
    g.rings.append(r)

def pick_fall_direction(b, dx, dz):
    # Normalize impact vector; if weak/vertical, aim toward nearest standing neighbor for awesome dominoes!
    dl = hypot(dx, dz)
    if dl > 0.25:
        nx = dx / dl
        nz = dz / dl
        # Slight magnetism toward a standing neighbor in the same general half-plane
        best_nb = None
        best_score = 0.35
        for nb in g.buildings:
            if nb is not b and nb.state == "standing" and nb.floors_alive > 0:
                tx = nb.x - b.x
                tz = nb.z - b.z
                td = hypot(tx, tz)
                if 0.5 < td < CITY_STEP * 1.55:
                    dot = (tx * nx + tz * nz) / td
                    if dot > best_score:
                        best_score = dot
                        best_nb = nb
        if best_nb is not None:
            tx = best_nb.x - b.x
            tz = best_nb.z - b.z
            td = hypot(tx, tz)
            nx = lerp(nx, tx / td, 0.25)
            nz = lerp(nz, tz / td, 0.25)
            nl = max(0.01, hypot(nx, nz))
            return nx / nl, nz / nl
        return nx, nz

    # No strong horizontal direction -> fall toward closest standing neighbor!
    best_nb = None
    best_dist = 999.0
    for nb in g.buildings:
        if nb is not b and nb.state == "standing" and nb.floors_alive > 0:
            td = hypot(nb.x - b.x, nb.z - b.z)
            if td < best_dist:
                best_dist = td
                best_nb = nb
    if best_nb is not None and best_dist > 0.1:
        return (best_nb.x - b.x) / best_dist, (best_nb.z - b.z) / best_dist
    ang = rnd(math.pi * 2.0)
    return math.cos(ang), math.sin(ang)

def start_topple(b, dir_x, dir_z, impulse=1.0, label="TOWER TOPPLED!", is_chain=False, depth=0):
    if b.state != "standing" or b.floors_alive <= 0:
        return False
    if b.statue_alive:
        b.statue_alive = False
        spawn_rubble(b.x, 3.8, b.z, 0xffd700, 14)
        spawn_fire(b.x, 3.6, b.z, 12)
        add_combo(250, "GOLDEN STATUE!", b.x, 4.0, b.z, 0xffea4a)

    fx, fz = pick_fall_direction(b, dir_x, dir_z)
    b.state = "toppling"
    b.fall_dx = fx
    b.fall_dz = fz
    b.fall_ry = math.atan2(-fx, fz)
    b.tilt = 0.08
    b.tilt_vel = clamp(impulse, 0.65, 2.3)
    b.hit_targets = []
    b.dust_cd = 0.0
    b.chain_depth = depth

    g.buildings_toppled += 1
    if is_chain:
        g.chain_reactions += 1

    spawn_dust(b.x, 0.9, b.z, 10, 1.15, b.w * 0.9)
    spawn_rubble(b.x, 1.2, b.z, b.color, 9)
    add_ring(b.x, 0.22, b.z, 4.8, 0xd8c8a8)
    g.shake = max(g.shake, 0.85)
    sfx("crash", 0.95)
    add_combo(85 if is_chain else 55, label, b.x, b.floors_alive * FLOOR_H * 0.7, b.z, 0xffb347 if is_chain else 0xffe04a)
    return True

def damage_building(b, floors_to_break, src_x, src_z, push_vx=0.0, push_vz=0.0, force_topple=False, label="TIMBER!", allow_topple=True, depth=0):
    if b.statue_alive:
        b.statue_alive = False
        spawn_rubble(b.x, 3.6, b.z, 0xffd700, 12)
        spawn_fire(b.x, 3.4, b.z, 10)
        add_combo(250, "GOLDEN STATUE!", b.x, 3.8, b.z, 0xffea4a)
        g.shake = max(g.shake, 0.85)
        sfx("boom", 0.9)

    if b.state == "collapsed" or b.floors_alive <= 0:
        return 0

    broken = min(b.floors_alive, floors_to_break)
    dx = push_vx if hypot(push_vx, push_vz) > 0.5 else (b.x - src_x)
    dz = push_vz if hypot(push_vx, push_vz) > 0.5 else (b.z - src_z)
    dl = max(0.01, hypot(dx, dz))
    ndx = dx / dl
    ndz = dz / dl

    for _ in range(broken):
        top_y = 0.16 + (b.floors_alive - 0.5) * FLOOR_H
        b.floors_alive -= 1
        g.floors_smashed += 1
        spawn_rubble(b.x, top_y, b.z, b.color, 6)
        spawn_dust(b.x, top_y, b.z, 4, 0.85, b.w * 0.7)
        add_combo(22, label, b.x, top_y, b.z, 0xffe04a)

    if broken > 0:
        spawn_building_slabs(b.x, 0.16 + b.floors_alive * FLOOR_H + 0.6, b.z, b.color, ndx, ndz, 2, 0.95)

    b.crack_lvl += broken * 0.5
    b.hit_cd = 0.14

    if b.floors_alive <= 0:
        b.state = "collapsed"
    elif b.state == "standing" and allow_topple and (force_topple or b.crack_lvl >= 2.5):
        start_topple(b, ndx, ndz, 1.15, label, is_chain=(label in ("DOMINO COLLAPSE!", "PIECE SMASH!")), depth=depth)
    return broken

def shatter_toppled_building(b):
    b.state = "collapsed"
    fl = max(1, b.floors_alive)
    b.floors_alive = 0
    g.floors_smashed += fl
    total_h = fl * FLOOR_H

    # Spawn slabs & billowing dust along the fallen skyscraper's length!
    slab_count = min(9, max(4, fl))
    for i in range(slab_count):
        frac = (i + 0.5) / slab_count
        sx = b.x + b.fall_dx * total_h * frac
        sz = b.z + b.fall_dz * total_h * frac
        spawn_building_slabs(sx, 0.7 + rnd(0.8), sz, b.color, b.fall_dx, b.fall_dz, 1, 0.85)
        spawn_dust(sx, 0.6, sz, 4, 1.25, 2.2)
        spawn_rubble(sx, 0.6, sz, b.color, 3)

    mid_x = b.x + b.fall_dx * total_h * 0.55
    mid_z = b.z + b.fall_dz * total_h * 0.55
    add_ring(mid_x, 0.2, mid_z, 6.2, 0xd4c8b4)
    g.shake = max(g.shake, 0.95)
    sfx("boom", 0.78)
    add_combo(fl * 18, "SKYSCRAPER CRASH!", mid_x, 1.8, mid_z, 0xffd066)

    # Ground-slam shockwave crushes cars/peds and shakes nearby buildings
    shockwave(mid_x, mid_z, 4.2, 1, b.fall_dx, b.fall_dz, allow_topple=False, chain_label="CRASH WAVE!")

def destroy_car(c, from_explosion=False):
    if not c.alive:
        return
    c.alive = False
    g.cars_crushed += 1
    if c.is_tanker:
        spawn_fire(c.x, 0.6, c.z, 26)
        spawn_dust(c.x, 0.8, c.z, 10, 1.3, 3.0)
        spawn_rubble(c.x, 0.5, c.z, 0x333842, 12)
        add_ring(c.x, 0.2, c.z, 9.2, 0xff5a1f)
        add_combo(160, "TANKER KABOOM!", c.x, 1.6, c.z, 0xff7733)
        g.shake = max(g.shake, 1.25)
        g.flash = 0.28
        sfx("boom", 1.0)
        if not from_explosion:
            shockwave(c.x, c.z, 5.2, 1, 0.0, 0.0, allow_topple=True, chain_label="TANKER KABOOM!")
    else:
        spawn_fire(c.x, 0.4, c.z, 9)
        spawn_rubble(c.x, 0.4, c.z, c.color, 6)
        add_combo(25, "CAR CRUSHED!", c.x, 1.0, c.z, 0xffaa33)
        sfx("crash", 0.7)

def shockwave(cx, cz, radius, bldg_dmg=1, push_dx=0.0, push_dz=0.0, allow_topple=True, chain_label="SHOCKWAVE!"):
    for b in g.buildings:
        if b.state == "standing" and (b.floors_alive > 0 or b.statue_alive):
            dx = b.x - cx
            dz = b.z - cz
            dist = hypot(dx, dz)
            if dist < radius + b.w * 0.42:
                px = push_dx if hypot(push_dx, push_dz) > 0.2 else dx
                pz = push_dz if hypot(push_dx, push_dz) > 0.2 else dz
                damage_building(b, bldg_dmg, cx, cz, px, pz, force_topple=allow_topple, label=chain_label, allow_topple=allow_topple)
    for c in g.cars:
        if c.alive and hypot(c.x - cx, c.z - cz) < radius:
            destroy_car(c, True)
    for p in g.peds:
        if p.alive and hypot(p.x - cx, p.z - cz) < radius:
            p.alive = False
            g.peds_splatted += 1
            spawn_gore(p.x, 0.2, p.z, 6)
            add_splat(p.x, p.z, 0.6 + rnd(0.4))
            add_combo(10, "PED SPLAT!", p.x, 0.6, p.z, 0xff4d5a)

def spawn_elephant_chunks(x, y, z, vx, vz):
    # Break apart into 11 physical body pieces with distinct mass, speed & shape!
    parts = [
        ("torso",  1.15, 0.90, 1.35, 0x8b93a0, 6.2, 5.0),
        ("head",   0.82, 0.82, 0.82, 0x98a0ae, 7.2, 3.5),
        ("trunk",  0.28, 0.28, 1.15, 0x8b93a0, 8.4, 1.6),
        ("ear_l",  0.65, 0.70, 0.16, 0x7d8594, 8.0, 1.3),
        ("ear_r",  0.65, 0.70, 0.16, 0x7d8594, 8.0, 1.3),
        ("leg1",   0.36, 0.72, 0.36, 0x7c8492, 6.8, 2.2),
        ("leg2",   0.36, 0.72, 0.36, 0x7c8492, 6.8, 2.2),
        ("leg3",   0.36, 0.72, 0.36, 0x7c8492, 7.4, 2.2),
        ("leg4",   0.36, 0.72, 0.36, 0x7c8492, 7.4, 2.2),
        ("tusk_l", 0.15, 0.15, 0.75, 0xfaf3dc, 9.2, 1.5),
        ("tusk_r", 0.15, 0.15, 0.75, 0xfaf3dc, 9.2, 1.5),
    ]
    g.chunks = []
    n = len(parts)
    for idx, pdef in enumerate(parts):
        kind, sx, sy, sz, col, spd_base, mass = pdef
        ch = Obj()
        ch.kind = kind
        ch.sx = sx
        ch.sy = sy
        ch.sz = sz
        ch.col = col
        ch.mass = mass
        ang = (idx / float(n)) * math.pi * 2.0 + rnd(0.35)
        spd = spd_base + rnd(2.8)
        ch.x = x + math.cos(ang) * 0.5
        ch.y = max(y, 1.0)
        ch.z = z + math.sin(ang) * 0.5
        ch.vx = vx * 0.30 + math.cos(ang) * spd
        ch.vy = 4.5 + rnd(4.5)
        ch.vz = vz * 0.30 + math.sin(ang) * spd
        ch.rx = rnd(6.28)
        ch.ry = rnd(6.28)
        ch.rz = rnd(6.28)
        ch.vrx = rnd(15.0) - 7.5
        ch.vry = rnd(15.0) - 7.5
        ch.vrz = rnd(15.0) - 7.5
        ch.splat_cd = 0.0
        ch.trail_cd = 0.0
        ch.bldg_hits = 0
        g.chunks.append(ch)

def trigger_break_apart(ix, iy, iz):
    g.phase = "carnage"
    g.phase_timer = 0.0
    g.shake = max(g.shake, 1.35)
    g.flash = 0.24
    sfx("splat", 1.0)
    sfx("boom", 0.85)
    add_ring(ix, max(iy, 0.25), iz, 8.2, 0xff2a38)
    spawn_gore(ix, max(iy, 0.5), iz, 32)
    spawn_dust(ix, max(iy, 0.5), iz, 14, 1.3, 3.2)
    add_splat(ix, iz, 2.4)
    shockwave(ix, iz, 3.6, 1, g.ele.vx, g.ele.vz, allow_topple=False, chain_label="MEGA IMPACT!")
    spawn_elephant_chunks(ix, iy, iz, g.ele.vx, g.ele.vz)

def drop_elephant():
    g.phase = "fall"
    g.drop_score = 0
    g.combo = 0
    g.combo_timer = 0.0
    p = g.plane
    fx = math.sin(p.yaw)
    fz = -math.cos(p.yaw)
    g.ele = Obj()
    g.ele.x = p.x - fx * 1.6
    g.ele.y = p.y - 0.8
    g.ele.z = p.z - fz * 1.6
    g.ele.vx = fx * p.speed * 0.65
    g.ele.vy = -4.5
    g.ele.vz = fz * p.speed * 0.65
    g.ele.rx = 0.2
    g.ele.ry = p.yaw
    g.ele.rz = 0.0
    g.ele.smashed_floors = 0
    g.ele.slammed = False
    sfx("drop", 0.9)

def get_ground_target(tx, tz):
    for c in g.cars:
        if c.alive and c.is_tanker and hypot(c.x - tx, c.z - tz) < 2.2:
            return 1.0, "FUEL TANKER!", None, c
    for b in g.buildings:
        if b.state == "standing" and abs(tx - b.x) <= b.w * 0.55 and abs(tz - b.z) <= b.d * 0.55:
            if b.statue_alive:
                return 0.16 + b.floors_alive * FLOOR_H + 1.4, "GOLDEN STATUE!", b, None
            if b.floors_alive > 0:
                return 0.16 + b.floors_alive * FLOOR_H, f"{b.floors_alive}-FLR TOWER", b, None
    return 0.18, "STREET", None, None

def update_traffic_and_peds(d):
    for c in g.cars:
        if not c.alive:
            continue
        if c.axis == 0:
            c.x += c.dir * c.speed * d
            if c.x > 21.0:
                c.x = -21.0
            elif c.x < -21.0:
                c.x = 21.0
        else:
            c.z += c.dir * c.speed * d
            if c.z > 21.0:
                c.z = -21.0
            elif c.z < -21.0:
                c.z = 21.0

    danger_on = (g.state == "play" and g.phase in ("fall", "carnage"))
    dx_src = g.ele.x if danger_on else 999.0
    dz_src = g.ele.z if danger_on else 999.0
    for p in g.peds:
        if not p.alive:
            continue
        p.phase += d * 10.0
        spd_mult = 1.0
        if danger_on:
            dx = p.x - dx_src
            dz = p.z - dz_src
            dist = hypot(dx, dz)
            if dist < 12.0 and dist > 0.1:
                spd_mult = 3.2
                p.vx = (dx / dist) * 1.3
                p.vz = (dz / dist) * 1.3
        p.x += p.vx * spd_mult * d
        p.z += p.vz * spd_mult * d
        if p.x > 20.0 or p.x < -20.0:
            p.vx = -p.vx
            p.x = clamp(p.x, -20.0, 20.0)
        if p.z > 20.0 or p.z < -20.0:
            p.vz = -p.vz
            p.z = clamp(p.z, -20.0, 20.0)

def update_buildings_and_slabs(d):
    active_topples = 0
    for b in g.buildings:
        if b.hit_cd > 0.0:
            b.hit_cd = max(0.0, b.hit_cd - d)

        if b.state == "toppling":
            active_topples += 1
            # Gravity torque accelerates the skyscraper fall!
            b.tilt_vel += (math.sin(b.tilt) * 4.5 + 0.85) * d
            b.tilt += b.tilt_vel * d

            # Creaking dust pouring out of the fracture base
            b.dust_cd -= d
            if b.dust_cd <= 0.0:
                b.dust_cd = 0.09
                spawn_dust(b.x, 0.7, b.z, 2, 0.9, b.w * 0.7)

            total_h = b.floors_alive * FLOOR_H
            sin_t = math.sin(b.tilt)
            cos_t = math.cos(b.tilt)
            ux = b.fall_dx * sin_t
            uy = cos_t
            uz = b.fall_dz * sin_t

            # Swept collision of the falling tower against neighboring standing buildings!
            for frac in (0.4, 0.65, 0.88, 1.0):
                h = total_h * frac
                px = b.x + ux * h
                py = 0.16 + uy * h
                pz = b.z + uz * h

                for nb in g.buildings:
                    if nb is b or nb.state != "standing" or nb.floors_alive <= 0:
                        continue
                    if nb.idx in b.hit_targets:
                        continue
                    if abs(px - nb.x) < (nb.w * 0.55 + b.w * 0.35) and abs(pz - nb.z) < (nb.d * 0.55 + b.d * 0.35):
                        nb_top = 0.16 + nb.floors_alive * FLOOR_H + 0.8
                        if py <= nb_top:
                            b.hit_targets.append(nb.idx)
                            # DOMINO COLLISION! Smash floors + knock neighbor into a topple!
                            spawn_dust(px, py, pz, 12, 1.35, 3.0)
                            spawn_fire(px, py, pz, 8)
                            spawn_building_slabs(px, py, pz, nb.color, b.fall_dx, b.fall_dz, 3, 1.15)
                            add_ring(px, max(0.3, py * 0.4), pz, 6.0, 0xffaa44)
                            g.shake = max(g.shake, 1.1)
                            g.flash = max(g.flash, 0.16)
                            sfx("boom", 0.92)
                            # Shear 1 floor off neighbor and start its own topple!
                            damage_building(nb, 1, b.x, b.z, b.fall_dx, b.fall_dz, force_topple=False, label="DOMINO COLLAPSE!", allow_topple=False)
                            if nb.state == "standing" and nb.floors_alive > 0 and b.chain_depth < 1:
                                start_topple(nb, b.fall_dx, b.fall_dz, 1.15 + b.tilt_vel * 0.4, "DOMINO COLLAPSE!", is_chain=True, depth=b.chain_depth + 1)
                            # Toppling tower loses a couple floors from the violent collision
                            if b.floors_alive > 2:
                                b.floors_alive -= 1
                                g.floors_smashed += 1
                            b.tilt_vel = max(b.tilt_vel * 0.72, 0.85)

                # Crush cars & peds under the falling tower
                if py < 2.2:
                    for c in g.cars:
                        if c.alive and hypot(px - c.x, pz - c.z) < b.w * 0.52:
                            destroy_car(c, False)
                    for p in g.peds:
                        if p.alive and hypot(px - p.x, pz - p.z) < b.w * 0.48:
                            p.alive = False
                            g.peds_splatted += 1
                            spawn_gore(p.x, 0.2, p.z, 5)
                            add_splat(p.x, p.z, 0.6)
                            add_combo(10, "CRUSHED!", p.x, 0.6, p.z, 0xff4d5a)

            if b.tilt >= 1.42:
                shatter_toppled_building(b)

    # Update tumbling 3D building slabs
    for sl in g.slabs:
        if sl.settled:
            continue
        sl.hit_cd = max(0.0, sl.hit_cd - d)
        sl.vy -= 26.0 * d
        sl.x += sl.vx * d
        sl.y += sl.vy * d
        sl.z += sl.vz * d
        sl.rx += sl.vrx * d
        sl.ry += sl.vry * d
        sl.rz += sl.vrz * d

        if sl.x < -21.5 or sl.x > 21.5:
            sl.vx = -sl.vx * 0.5
            sl.x = clamp(sl.x, -21.5, 21.5)
        if sl.z < -21.5 or sl.z > 21.5:
            sl.vz = -sl.vz * 0.5
            sl.z = clamp(sl.z, -21.5, 21.5)

        if sl.y <= sl.sy * 0.5:
            sl.y = sl.sy * 0.5
            if abs(sl.vy) > 2.4:
                sl.vy = -sl.vy * 0.38
                sl.vx *= 0.68
                sl.vz *= 0.68
                sl.bounces += 1
                spawn_dust(sl.x, 0.35, sl.z, 2, 0.75, 1.2)
            else:
                sl.vy = 0.0
                sl.vx *= 0.8
                sl.vz *= 0.8
                sl.vrx *= 0.7
                sl.vry *= 0.7
                sl.vrz *= 0.7
                if hypot(sl.vx, sl.vz) < 0.4:
                    sl.settled = True

        spd = hypot(sl.vx, sl.vz)
        if spd > 2.2:
            # Flying heavy building slabs can smash cars, peds, AND knock into standing buildings!
            if sl.hit_cd <= 0.0:
                for b in g.buildings:
                    if b.state == "standing" and b.floors_alive > 0 and b.hit_cd <= 0.0:
                        if abs(sl.x - b.x) < b.w * 0.55 + 0.6 and abs(sl.z - b.z) < b.d * 0.55 + 0.6:
                            if sl.y <= 0.16 + b.floors_alive * FLOOR_H + 0.6:
                                damage_building(b, 1, sl.x, sl.z, sl.vx, sl.vz, force_topple=False, label="DEBRIS SMASH!", allow_topple=False, depth=2)
                                sl.vx = -sl.vx * 0.45
                                sl.vz = -sl.vz * 0.45
                                sl.hit_cd = 0.35
                                break
            for c in g.cars:
                if c.alive and sl.y < 1.8 and hypot(sl.x - c.x, sl.z - c.z) < 1.8:
                    destroy_car(c, False)
            for p in g.peds:
                if p.alive and sl.y < 1.6 and hypot(sl.x - p.x, sl.z - p.z) < 1.2:
                    p.alive = False
                    g.peds_splatted += 1
                    spawn_gore(p.x, 0.2, p.z, 4)
                    add_splat(p.x, p.z, 0.55)
                    add_combo(10, "DEBRIS SPLAT!", p.x, 0.5, p.z, 0xff4d5a)

    return active_topples

def update_fx(d):
    for r in g.rubble:
        if r.settled:
            continue
        r.vy -= 26.0 * d
        r.x += r.vx * d
        r.y += r.vy * d
        r.z += r.vz * d
        r.rx += 5.0 * d
        r.ry += 4.0 * d
        if r.y <= r.sz * 0.5:
            r.y = r.sz * 0.5
            r.vy = -r.vy * 0.35
            r.vx *= 0.6
            r.vz *= 0.6
            if abs(r.vy) < 1.2:
                r.vy = 0.0
                r.vx = 0.0
                r.vz = 0.0
                r.settled = True

    alive_dust = []
    for du in g.dust:
        du.life -= d
        if du.life <= 0.0:
            continue
        du.x += du.vx * d
        du.y += du.vy * d
        du.z += du.vz * d
        du.vx *= 0.94
        du.vz *= 0.94
        du.vy = max(0.3, du.vy * 0.95)
        du.r += du.grow * d
        alive_dust.append(du)
    g.dust = alive_dust

    alive_parts = []
    for p in g.particles:
        p.life -= d
        if p.life <= 0.0:
            continue
        if p.kind == "blood":
            p.vy -= 24.0 * d
        else:
            p.vy += 2.0 * d
            p.vx *= 0.96
            p.vz *= 0.96
        p.x += p.vx * d
        p.y += p.vy * d
        p.z += p.vz * d
        if p.y <= 0.08:
            if p.kind == "blood":
                add_splat(p.x, p.z, 0.32 + rnd(0.35))
                continue
            p.y = 0.08
        alive_parts.append(p)
    g.particles = alive_parts

    alive_rings = []
    for r in g.rings:
        r.life -= d
        if r.life <= 0.0:
            continue
        prog = 1.0 - (r.life / r.max_life)
        r.r = lerp(0.5, r.max_r, prog)
        alive_rings.append(r)
    g.rings = alive_rings

    alive_pop = []
    for pop in g.popups:
        pop.life -= d
        pop.y += 2.2 * d
        if pop.life > 0.0:
            alive_pop.append(pop)
    g.popups = alive_pop

    if g.combo_timer > 0.0:
        g.combo_timer = max(0.0, g.combo_timer - d)
    if g.shake > 0.0:
        g.shake = max(0.0, g.shake - d * 2.2)
    if g.flash > 0.0:
        g.flash = max(0.0, g.flash - d * 1.8)

def _init():
    psx(1, 1)
    g.over_t = 0.0
    g.verb_t = 0.0
    g.raw_dmg = 0
    if challenge_mode():
        start_run()
        g.state = "verb"
        g.verb_t = 0.0
    else:
        g.state = "title"
        g.phase = "fly"
        g.submitted = False
        g.score = 0
        g.drops_left = 3
        g.drop_num = 1
        g.drop_score = 0
        g.combo = 0
        g.max_combo = 0
        g.combo_timer = 0.0
        g.combo_label = ""
        g.shake = 0.0
        g.flash = 0.0
        g.floors_smashed = 0
        g.buildings_toppled = 0
        g.chain_reactions = 0
        g.cars_crushed = 0
        g.peds_splatted = 0
        build_city()
        reset_plane()
        g.cam_x = -14.0
        g.cam_y = 26.5
        g.cam_z = 22.0
        g.cam_tx = 0.0
        g.cam_ty = 4.0
        g.cam_tz = 0.0
        g.cam_fov = 60.0

def _update():
    d = min(dt(), 0.05)
    update_traffic_and_peds(d)
    active_topples = update_buildings_and_slabs(d)
    update_fx(d)

    if g.state == "title":
        ang = t() * 0.32
        p = g.plane
        p.x = math.sin(ang) * 12.5
        p.z = math.cos(ang) * 12.5
        p.y = PLANE_Y + math.sin(t() * 1.8) * 0.35
        p.yaw = wrap_angle(math.pi * 0.5 - ang)
        p.roll = 0.0
        fx = math.sin(p.yaw)
        fz = -math.cos(p.yaw)
        g.cam_x = p.x - fx * 9.8 - math.cos(p.yaw) * 3.4
        g.cam_y = p.y + 3.6
        g.cam_z = p.z - fz * 9.8 - math.sin(p.yaw) * 3.4
        g.cam_tx = p.x + fx * 2.4
        g.cam_ty = p.y - 4.6
        g.cam_tz = p.z + fz * 2.4
        g.cam_fov = 62.0
        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            start_run()
        return

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "play"
        return

    if g.state == "over":
        ang = t() * 0.18
        g.cam_x = math.sin(ang) * 28.0
        g.cam_y = 19.5
        g.cam_z = math.cos(ang) * 28.0
        g.cam_tx = 0.0
        g.cam_ty = 2.0
        g.cam_tz = 0.0
        g.cam_fov = 58.0
        if not challenge_mode() and (t() - g.over_t > 0.55):
            if btnp(4) or keyp("r") or keyp("space") or keyp("enter") or mouse_btnp(0):
                start_run()
        return

    if g.phase == "fly":
        p = g.plane
        ix = 0.0
        iz = 0.0
        if btn(0) or key("left") or key("a"):
            ix -= 1.0
        if btn(1) or key("right") or key("d"):
            ix += 1.0
        if btn(2) or key("up") or key("w"):
            iz -= 1.0
        if btn(3) or key("down") or key("s"):
            iz += 1.0

        if ix != 0.0 or iz != 0.0:
            desired_yaw = math.atan2(ix, -iz)
            diff = wrap_angle(desired_yaw - p.yaw)
            turn = clamp(diff * 4.5, -2.8, 2.8)
            p.yaw = wrap_angle(p.yaw + turn * d)
            p.speed = lerp(p.speed, 12.2, d * 4.0)
        else:
            p.speed = lerp(p.speed, 9.2, d * 3.0)

        if abs(p.x) > CITY_BOUND or abs(p.z) > CITY_BOUND:
            to_center = math.atan2(-p.x, p.z)
            diff_c = wrap_angle(to_center - p.yaw)
            p.yaw = wrap_angle(p.yaw + clamp(diff_c * 3.5, -2.5, 2.5) * d)

        p.roll = 0.0
        fx = math.sin(p.yaw)
        fz = -math.cos(p.yaw)
        p.x = clamp(p.x + fx * p.speed * d, -23.5, 23.5)
        p.z = clamp(p.z + fz * p.speed * d, -23.5, 23.5)
        p.y = PLANE_Y + math.sin(t() * 2.4) * 0.25

        des_cx = p.x - fx * 9.5
        des_cy = p.y + 5.8
        des_cz = p.z - fz * 9.5
        g.cam_x = lerp(g.cam_x, des_cx, d * 6.0)
        g.cam_y = lerp(g.cam_y, des_cy, d * 6.0)
        g.cam_z = lerp(g.cam_z, des_cz, d * 6.0)
        g.cam_tx = lerp(g.cam_tx, p.x + fx * 3.5, d * 8.0)
        g.cam_ty = lerp(g.cam_ty, 3.0, d * 6.0)
        g.cam_tz = lerp(g.cam_tz, p.z + fz * 3.5, d * 8.0)
        g.cam_fov = lerp(g.cam_fov, 62.0, d * 5.0)

        if btnp(4) or mouse_btnp(0) or keyp("space"):
            drop_elephant()

    elif g.phase == "fall":
        e = g.ele
        nx = 0.0
        nz = 0.0
        if btn(0) or key("left") or key("a"):
            nx -= 1.0
        if btn(1) or key("right") or key("d"):
            nx += 1.0
        if btn(2) or key("up") or key("w"):
            nz -= 1.0
        if btn(3) or key("down") or key("s"):
            nz += 1.0

        # Mid-air Power Slam / Detonate trigger!
        if (not e.slammed) and (btnp(4) or mouse_btnp(0) or keyp("space")):
            e.slammed = True
            e.vy = min(e.vy, -24.0)
            g.shake = max(g.shake, 0.35)
            sfx("drop", 1.0)
            add_popup("METEOR SLAM!", e.x, e.y, e.z, 0xff5a5a)

        e.vx = lerp(e.vx, e.vx + nx * 14.0 * d, 0.85)
        e.vz = lerp(e.vz, e.vz + nz * 14.0 * d, 0.85)
        e.vx = clamp(e.vx, -13.0, 13.0)
        e.vz = clamp(e.vz, -13.0, 13.0)
        e.vy -= (34.0 if e.slammed else 26.0) * d
        e.x = clamp(e.x + e.vx * d, -21.0, 21.0)
        e.y += e.vy * d
        e.z = clamp(e.z + e.vz * d, -21.0, 21.0)
        e.rx += (9.5 if e.slammed else 5.8) * d
        e.ry += 4.5 * d
        e.rz += 6.8 * d

        g.cam_x = lerp(g.cam_x, e.x + 2.5, d * 8.0)
        g.cam_y = lerp(g.cam_y, e.y + 7.5, d * 8.0)
        g.cam_z = lerp(g.cam_z, e.z + 6.8, d * 8.0)
        g.cam_tx = lerp(g.cam_tx, e.x, d * 12.0)
        g.cam_ty = lerp(g.cam_ty, max(0.5, e.y - 3.5), d * 12.0)
        g.cam_tz = lerp(g.cam_tz, e.z, d * 12.0)
        g.cam_fov = lerp(g.cam_fov, 70.0 if e.slammed else 66.0, d * 5.0)

        # Collide with standing buildings -> topple & break apart!
        for b in g.buildings:
            if b.state == "standing" and (b.floors_alive > 0 or b.statue_alive) and b.hit_cd <= 0.0:
                if abs(e.x - b.x) < b.w * 0.56 + 0.8 and abs(e.z - b.z) < b.d * 0.56 + 0.8:
                    top_y = 0.16 + b.floors_alive * FLOOR_H + (1.4 if b.statue_alive else 0.0)
                    if e.y <= top_y + 0.7:
                        damage_building(b, 2, e.x, e.z, e.vx, e.vz, force_topple=True, label="TOWER SMASH!")
                        e.smashed_floors += 2
                        e.vy *= 0.72
                        g.shake = max(g.shake, 0.75)
                        sfx("crash", 0.9)
                        # Break apart on high-impact hit so pieces fly into neighboring buildings!
                        if b.floors_alive <= 0 or e.smashed_floors >= 2 or e.slammed:
                            trigger_break_apart(e.x, max(e.y, 1.2), e.z)
                            return

        for c in g.cars:
            if c.alive and e.y <= 1.6 and hypot(e.x - c.x, e.z - c.z) < 2.3:
                destroy_car(c, False)
                trigger_break_apart(e.x, 1.0, e.z)
                return

        if e.y <= 0.8:
            trigger_break_apart(e.x, 0.8, e.z)

    elif g.phase == "carnage":
        g.phase_timer += d
        active_chunks = 0
        sum_x = 0.0
        sum_z = 0.0
        focus_cnt = 0

        for ch in g.chunks:
            ch.splat_cd = max(0.0, ch.splat_cd - d)
            ch.trail_cd = max(0.0, ch.trail_cd - d)
            ch.vy -= 24.0 * d
            ch.x += ch.vx * d
            ch.y += ch.vy * d
            ch.z += ch.vz * d
            ch.rx += ch.vrx * d
            ch.ry += ch.vry * d
            ch.rz += ch.vrz * d

            if ch.x < -21.0 or ch.x > 21.0:
                ch.vx = -ch.vx * 0.72
                ch.x = clamp(ch.x, -21.0, 21.0)
            if ch.z < -21.0 or ch.z > 21.0:
                ch.vz = -ch.vz * 0.72
                ch.z = clamp(ch.z, -21.0, 21.0)

            if ch.y <= 0.35:
                ch.y = 0.35
                if abs(ch.vy) > 2.0:
                    ch.vy = -ch.vy * 0.42
                    ch.vx *= 0.72
                    ch.vz *= 0.72
                    if ch.splat_cd <= 0.0:
                        add_splat(ch.x, ch.z, 0.48 + rnd(0.35))
                        spawn_gore(ch.x, 0.35, ch.z, 3)
                        spawn_dust(ch.x, 0.35, ch.z, 2, 0.7, 1.0)
                        ch.splat_cd = 0.15
                else:
                    ch.vy = 0.0
                    ch.vx *= 0.9
                    ch.vz *= 0.9
                    ch.vrx *= 0.82
                    ch.vry *= 0.82
                    ch.vrz *= 0.82

            spd = hypot(ch.vx, ch.vz)
            if spd > 1.5 or ch.y > 0.55:
                active_chunks += 1
                sum_x += ch.x
                sum_z += ch.z
                focus_cnt += 1

                # Airborne blood/dust trail so player can track flying elephant pieces!
                if spd > 5.0 and ch.trail_cd <= 0.0:
                    ch.trail_cd = 0.08
                    spawn_gore(ch.x, ch.y, ch.z, 1)

                # Flying elephant piece smashes into standing buildings
                if ch.bldg_hits < 2:
                    for b in g.buildings:
                        if b.state == "standing" and (b.floors_alive > 0 or b.statue_alive) and b.hit_cd <= 0.0:
                            if abs(ch.x - b.x) < b.w * 0.55 + 0.65 and abs(ch.z - b.z) < b.d * 0.55 + 0.65:
                                top_y = 0.16 + b.floors_alive * FLOOR_H + 1.5
                                if ch.y <= top_y:
                                    heavy = (ch.mass >= 3.5) and (spd > 6.5) and (ch.bldg_hits == 0)
                                    dmg = 2 if heavy else 1
                                    damage_building(b, dmg, ch.x, ch.z, ch.vx, ch.vz, force_topple=heavy, label="PIECE SMASH!", allow_topple=heavy)
                                    spawn_gore(ch.x, ch.y, ch.z, 6)
                                    spawn_dust(ch.x, ch.y, ch.z, 6, 1.1, 2.0)
                                    add_ring(ch.x, max(0.3, ch.y * 0.5), ch.z, 4.0, 0xff4444)
                                    ch.vx = -ch.vx * 0.35 + (rnd(2.0) - 1.0)
                                    ch.vz = -ch.vz * 0.35 + (rnd(2.0) - 1.0)
                                    ch.vy = max(ch.vy, 2.5)
                                    ch.bldg_hits += 1
                                    g.shake = max(g.shake, 0.55)
                                    sfx("crash", 0.78)
                                    break

                for c in g.cars:
                    if c.alive and ch.y < 1.9 and hypot(ch.x - c.x, ch.z - c.z) < 1.9:
                        destroy_car(c, False)
                for p in g.peds:
                    if p.alive and ch.y < 1.6 and hypot(ch.x - p.x, ch.z - p.z) < 1.2:
                        p.alive = False
                        g.peds_splatted += 1
                        spawn_gore(p.x, 0.2, p.z, 5)
                        add_splat(p.x, p.z, 0.6)
                        add_combo(10, "PED SPLAT!", p.x, 0.6, p.z, 0xff4d5a)

        # Also include actively toppling buildings in camera framing!
        for b in g.buildings:
            if b.state == "toppling":
                sum_x += b.x + b.fall_dx * 3.0
                sum_z += b.z + b.fall_dz * 3.0
                focus_cnt += 1

        if focus_cnt > 0:
            cx = sum_x / focus_cnt
            cz = sum_z / focus_cnt
        else:
            cx = g.ele.x
            cz = g.ele.z

        # Pull camera out wider during big chain reactions so you see the dominoes!
        cam_dist = 15.5 + min(7.5, active_topples * 2.2)
        g.cam_x = lerp(g.cam_x, cx + cam_dist * 0.78, d * 3.5)
        g.cam_y = lerp(g.cam_y, 15.0 + min(6.0, active_topples * 1.6), d * 3.5)
        g.cam_z = lerp(g.cam_z, cz + cam_dist * 0.92, d * 3.5)
        g.cam_tx = lerp(g.cam_tx, cx, d * 4.5)
        g.cam_ty = lerp(g.cam_ty, 2.2, d * 4.5)
        g.cam_tz = lerp(g.cam_tz, cz, d * 4.5)
        g.cam_fov = lerp(g.cam_fov, 62.0, d * 4.0)

        done_bouncing = (active_chunks == 0 and active_topples == 0 and g.phase_timer > 1.5) or g.phase_timer > 6.8
        skip_now = g.phase_timer > 1.8 and (btnp(4) or mouse_btnp(0) or keyp("space"))
        if done_bouncing or skip_now:
            g.phase = "summary"
            g.phase_timer = 0.0
            sfx("ui", 0.65)

    elif g.phase == "summary":
        g.phase_timer += d
        if g.phase_timer > 1.4 or btnp(4) or mouse_btnp(0) or keyp("space"):
            g.drops_left -= 1
            if g.drops_left <= 0:
                end_run()
            else:
                g.drop_num += 1
                g.phase = "fly"
                g.combo = 0
                reset_plane()
                sfx("ui", 0.6)

def draw_elephant_model(x, y, z, rx, ry, rz, s=1.0, wiggle=True):
    def part(lx, ly, lz, sx, sy, sz, col, kind="cube"):
        wx, wy, wz = rot_xyz(lx * s, ly * s, lz * s, rx, ry, rz)
        if kind == "sphere":
            sphere(x + wx, y + wy, z + wz, sx * s, col)
        else:
            cube(x + wx, y + wy, z + wz, sx * s, sy * s, sz * s, col, rx=deg(rx), ry=deg(ry), rz=deg(rz))

    part(0.0, 0.05, 0.1, 1.05, 0.85, 1.3, 0x8b93a0)
    part(-0.33, -0.48, -0.35, 0.28, 0.45, 0.28, 0x7a8290)
    part(0.33, -0.48, -0.35, 0.28, 0.45, 0.28, 0x7a8290)
    part(-0.33, -0.48, 0.45, 0.28, 0.45, 0.28, 0x7a8290)
    part(0.33, -0.48, 0.45, 0.28, 0.45, 0.28, 0x7a8290)
    part(0.0, 0.25, -0.68, 0.46, 0.46, 0.46, 0x969ead, kind="sphere")
    flap = math.sin(t() * 14.0) * 0.12 if wiggle else 0.0
    part(-0.56, 0.28 + flap, -0.62, 0.42, 0.56, 0.12, 0x7d8594)
    part(0.56, 0.28 + flap, -0.62, 0.42, 0.56, 0.12, 0x7d8594)
    part(-0.2, 0.05, -1.06, 0.1, 0.1, 0.42, 0xfaf3dc)
    part(0.2, 0.05, -1.06, 0.1, 0.1, 0.42, 0xfaf3dc)
    sway = math.sin(t() * 12.0) * 0.18 if wiggle else 0.0
    tx1, ty1, tz1 = rot_xyz(0.0, 0.14 * s, -1.05 * s, rx, ry, rz)
    tx2, ty2, tz2 = rot_xyz(sway * s, -0.38 * s, -1.38 * s, rx, ry, rz)
    tube(x + tx1, y + ty1, z + tz1, x + tx2, y + ty2, z + tz2, 0.13 * s, 0x8b93a0)
    bx1, by1, bz1 = rot_xyz(0.0, 0.15 * s, 0.72 * s, rx, ry, rz)
    bx2, by2, bz2 = rot_xyz(0.0, -0.15 * s, 0.96 * s, rx, ry, rz)
    tube(x + bx1, y + by1, z + bz1, x + bx2, y + by2, z + bz2, 0.06 * s, 0x727a88)

def draw_cargo_plane(p, show_elephant):
    def pp(lx, ly, lz, sx, sy, sz, col):
        wx, wy, wz = rot_xyz(lx, ly, lz, 0.0, p.yaw, 0.0)
        cube(p.x + wx, p.y + wy, p.z + wz, sx, sy, sz, col, rx=0.0, ry=deg(p.yaw), rz=0.0)

    pp(0.0, 0.15, 0.0, 2.2, 1.75, 4.2, 0xe4ebf2)
    pp(0.0, -0.1, 0.0, 2.36, 0.34, 4.0, 0xe86a24)
    pp(0.0, 0.05, 1.95, 1.65, 1.25, 0.45, 0x1a1e28)
    wx, wy, wz = rot_xyz(0.0, -0.58, 2.7, 0.0, p.yaw, 0.0)
    cube(p.x + wx, p.y + wy, p.z + wz, 1.55, 0.16, 1.5, 0x8a929e, rx=22.0, ry=deg(p.yaw), rz=0.0)
    pp(0.0, 0.05, -2.55, 1.65, 1.3, 1.2, 0xd8e0e8)
    pp(0.0, 0.35, -2.5, 1.25, 0.5, 0.75, 0x1e3552)
    pp(0.0, 0.95, -0.2, 8.6, 0.24, 1.7, 0xd0dae5)
    pp(-4.15, 0.98, -0.2, 0.65, 0.3, 1.72, 0xd93838)
    pp(4.15, 0.98, -0.2, 0.65, 0.3, 1.72, 0xd93838)
    spin_deg = (t() * 720.0) % 360.0
    for side in (-2.2, 2.2):
        pp(side, 0.55, -0.65, 0.65, 0.65, 1.25, 0x5c6675)
        wx, wy, wz = rot_xyz(side, 0.55, -1.35, 0.0, p.yaw, 0.0)
        cube(p.x + wx, p.y + wy, p.z + wz, 1.35, 0.14, 0.08, 0x262c36, rx=0.0, ry=deg(p.yaw), rz=spin_deg)
    pp(0.0, 1.55, 1.75, 0.24, 1.5, 1.1, 0xe86a24)
    pp(0.0, 2.2, 1.85, 3.0, 0.2, 0.85, 0xd0dae5)

    if show_elephant:
        bob = math.sin(t() * 6.0) * 0.06
        ex, ey, ez = rot_xyz(0.0, -0.05 + bob, 1.9, 0.0, p.yaw, 0.0)
        draw_elephant_model(p.x + ex, p.y + ey, p.z + ez, 0.0, wrap_angle(p.yaw + math.pi), 0.0, s=0.72, wiggle=True)

def draw_city():
    plane(0, 0, 0, 82, 82, 0x222731, tex=False)

    for r in ROAD_LINES:
        for seg in (-16, -8, 0, 8, 16):
            cube(r, 0.02, seg, 0.16, 0.03, 3.0, 0xc8a432)
            cube(seg, 0.02, r, 3.0, 0.03, 0.16, 0xc8a432)

    for s in g.splats:
        cube(s.x, 0.04, s.z, s.r * 1.5, 0.03, s.r * 1.3, s.col)

    for b in g.buildings:
        cube(b.x, 0.08, b.z, 5.4, 0.16, 5.4, 0x454d5c)
        if b.state == "standing" and b.floors_alive > 0:
            for f in range(b.floors_alive):
                fy = 0.16 + f * FLOOR_H + FLOOR_H * 0.5
                tint = b.color if (f % 2 == 0) else (b.color - 0x0a0a0a if b.color > 0x101010 else b.color)
                cube(b.x, fy, b.z, b.w, FLOOR_H * 0.86, b.d, tint)
            total_h = b.floors_alive * FLOOR_H - 0.14
            mid_y = 0.16 + total_h * 0.5
            win_col = 0x23384d if b.special == "normal" else 0x8d826e
            cube(b.x, mid_y, b.z, b.w + 0.14, total_h, b.d * 0.58, win_col)
            cube(b.x, mid_y, b.z, b.w * 0.58, total_h, b.d + 0.14, win_col)
            top_y = 0.16 + b.floors_alive * FLOOR_H
            if b.special == "normal":
                cube(b.x, top_y + 0.18, b.z, b.w * 0.35, 0.36, b.d * 0.35, 0x38404d)
        elif b.state == "toppling" and b.floors_alive > 0:
            # Render the tilting skyscraper floor-by-floor along its exact fall axis!
            sin_t = math.sin(b.tilt)
            cos_t = math.cos(b.tilt)
            rx_deg = deg(b.tilt)
            ry_deg = deg(b.fall_ry)
            for f in range(b.floors_alive):
                h = f * FLOOR_H + FLOOR_H * 0.5
                fx = b.x + b.fall_dx * sin_t * h
                fy = 0.16 + cos_t * h
                fz = b.z + b.fall_dz * sin_t * h
                tint = b.color if (f % 2 == 0) else (b.color - 0x0a0a0a if b.color > 0x101010 else b.color)
                cube(fx, fy, fz, b.w, FLOOR_H * 0.88, b.d, tint, rx=rx_deg, ry=ry_deg, rz=0.0)
            # Tilted rooftop cap
            top_h = b.floors_alive * FLOOR_H + 0.18
            cube(
                b.x + b.fall_dx * sin_t * top_h,
                0.16 + cos_t * top_h,
                b.z + b.fall_dz * sin_t * top_h,
                b.w * 0.35, 0.36, b.d * 0.35, 0x38404d,
                rx=rx_deg, ry=ry_deg, rz=0.0,
            )

        if b.statue_alive and b.state == "standing":
            top_y = 0.16 + b.floors_alive * FLOOR_H
            cube(b.x, top_y + 0.35, b.z, 2.2, 0.7, 2.2, 0xffd230)
            cube(b.x, top_y + 1.15, b.z, 1.2, 1.1, 1.4, 0xffea55)
            sphere(b.x, top_y + 1.95, b.z, 0.55, 0xfff07a)
            cube(b.x, top_y + 1.85, b.z - 0.65, 0.25, 0.6, 0.3, 0xffd230)

    for c in g.cars:
        if not c.alive:
            continue
        ry_deg = 90.0 if c.axis == 0 else 0.0
        if c.is_tanker:
            cube(c.x, 0.48, c.z, 1.05, 0.72, 2.35, 0xf2f4f8, ry=ry_deg)
            cube(c.x, 0.52, c.z, 1.1, 0.25, 2.38, 0xd92b2b, ry=ry_deg)
            fx = c.dir if c.axis == 0 else 0.0
            fz = c.dir if c.axis == 1 else 0.0
            cube(c.x + fx * 1.1, 0.45, c.z + fz * 1.1, 0.95, 0.68, 0.7, 0xff6b24, ry=ry_deg)
        else:
            cube(c.x, 0.28, c.z, 0.72, 0.36, 1.3, c.color, ry=ry_deg)
            cube(c.x, 0.5, c.z, 0.58, 0.26, 0.65, 0x243447, ry=ry_deg)

    for p in g.peds:
        if not p.alive:
            continue
        bob = abs(math.sin(p.phase)) * 0.14
        cube(p.x, 0.32 + bob, p.z, 0.24, 0.42, 0.24, p.color)
        sphere(p.x, 0.62 + bob, p.z, 0.13, 0xf2c6a0)

    # Tumbling 3D building slabs!
    for sl in g.slabs:
        cube(sl.x, sl.y, sl.z, sl.sx, sl.sy, sl.sz, sl.col, rx=deg(sl.rx), ry=deg(sl.ry), rz=deg(sl.rz))

    for r in g.rubble:
        cube(r.x, r.y, r.z, r.sz, r.sz * 0.75, r.sz, r.col, rx=deg(r.rx), ry=deg(r.ry))

    for r in g.rings:
        cyl(r.x, r.y, r.z, r.r, 0.12, r.col)

    # Billowing dust clouds
    for du in g.dust:
        sphere(du.x, du.y, du.z, du.r, du.col)

    for p in g.particles:
        sphere(p.x, p.y, p.z, p.r, p.col)

def draw_aim_reticle():
    p = g.plane
    fx = math.sin(p.yaw)
    fz = -math.cos(p.yaw)
    tx = clamp(p.x + fx * 3.8, -20.5, 20.5)
    tz = clamp(p.z + fz * 3.8, -20.5, 20.5)
    sy, lbl, _, _ = get_ground_target(tx, tz)
    pulse = 1.0 + math.sin(t() * 10.0) * 0.15
    col = 0xff3838 if lbl != "STREET" else 0xffe04a
    cube(tx, sy + 0.08, tz, 2.2 * pulse, 0.08, 0.28, col)
    cube(tx, sy + 0.08, tz, 0.28, 0.08, 2.2 * pulse, col)
    tube(p.x - fx * 1.4, p.y - 1.0, p.z - fz * 1.4, tx, sy + 0.2, tz, 0.06, col)
    return lbl

def _draw():
    cls(0x64a8e8)
    fog(0x7cc0f2, 36, 86)
    light(0.45, -0.82, 0.35, 0.42)

    sx = (rnd(2.0) - 1.0) * g.shake * 0.48 if g.shake > 0.01 else 0.0
    sy = (rnd(2.0) - 1.0) * g.shake * 0.48 if g.shake > 0.01 else 0.0
    cam(g.cam_x + sx, g.cam_y + sy, g.cam_z, g.cam_tx, g.cam_ty, g.cam_tz, g.cam_fov)

    draw_city()

    target_lbl = ""
    if g.state in ("title", "verb"):
        draw_cargo_plane(g.plane, True)
    elif g.state == "play":
        if g.phase == "fly":
            target_lbl = draw_aim_reticle()
            draw_cargo_plane(g.plane, True)
        elif g.phase == "fall":
            draw_cargo_plane(g.plane, False)
            e = g.ele
            draw_elephant_model(e.x, e.y, e.z, e.rx, e.ry, e.rz, s=1.08, wiggle=True)
            gy, _, _, _ = get_ground_target(e.x, e.z)
            cube(e.x, gy + 0.06, e.z, 1.9, 0.06, 1.9, 0xff2e38)
        elif g.phase in ("carnage", "summary"):
            for ch in g.chunks:
                if ch.kind == "head":
                    sphere(ch.x, ch.y, ch.z, 0.48, ch.col)
                    tx1, ty1, tz1 = rot_xyz(-0.22, -0.05, -0.46, ch.rx, ch.ry, ch.rz)
                    cube(ch.x + tx1, ch.y + ty1, ch.z + tz1, 0.12, 0.12, 0.35, 0xfaf3dc, rx=deg(ch.rx), ry=deg(ch.ry), rz=deg(ch.rz))
                elif ch.kind == "trunk":
                    tx1, ty1, tz1 = rot_xyz(0.0, 0.0, -0.55, ch.rx, ch.ry, ch.rz)
                    tx2, ty2, tz2 = rot_xyz(0.0, 0.0, 0.55, ch.rx, ch.ry, ch.rz)
                    tube(ch.x + tx1, ch.y + ty1, ch.z + tz1, ch.x + tx2, ch.y + ty2, ch.z + tz2, 0.15, ch.col)
                else:
                    cube(ch.x, ch.y, ch.z, ch.sx, ch.sy, ch.sz, ch.col, rx=deg(ch.rx), ry=deg(ch.ry), rz=deg(ch.rz))

    if g.flash > 0.01:
        alpha = int(clamp(g.flash, 0.0, 0.45) * 255)
        rect(0, 0, 320, 240, (alpha << 24) | 0xffd0a0)

    if g.state == "title":
        rect(36, 8, 248, 46, 0xc40b101a)
        rect(36, 8, 248, 2, 0xffb830)
        rect(36, 52, 248, 2, 0xffb830)
        ctext("ELEPHANT", 14, 0xffe04a)
        ctext("DOMINO PHYSICS AIRDROP RAMPAGE", 30, 0xf0f4fa, small=True)
        if g.best > 0:
            ctext(f"BEST: ${g.best}K DMG", 42, 0x80ff9e, small=True)

        rect(12, 196, 296, 36, 0xc40b101a)
        ctext("PRESS SPACE OR CLICK TO FLY", 202, 0xffe04a)
        ctext("WASD: STEER  SPACE: DROP / METEOR SLAM!", 219, 0xc8d4e8, small=True)
        return

    if g.state == "verb":
        ui_verb_flash("SMASH IT!", "AIRDROP ELEPHANTS ON SKYSCRAPERS!", g.verb_t / 0.9)
        return

    if g.state == "play":
        rect(6, 6, 136, 26, 0xb40a0e18)
        ltext(f"DMG: ${g.score}K", 11, 10, 0xffe04a)
        ltext(f"TOPPLED:{g.buildings_toppled} CHAIN:{g.chain_reactions}", 11, 22, 0x99e0ff, small=True)

        rect(206, 6, 108, 26, 0xb40a0e18)
        rtext(f"DROP {g.drop_num}/3", 309, 10, 0xffffff)
        for i in range(3):
            dx = 216 + i * 14
            col = 0x7cff8a if i < g.drops_left else 0x3b4454
            rect(dx, 22, 10, 6, col)

        if g.phase == "fly" and target_lbl != "":
            tcol = 0xff6b52 if target_lbl != "STREET" else 0xc8d4e8
            rect(96, 36, 128, 14, 0x9c0a0e18)
            ctext(f"AIM: {target_lbl}", 39, tcol, small=True)

        if g.combo_timer > 0.0 and g.combo_label != "":
            rect(56, 38, 208, 18, 0xc87a0c12)
            ctext(g.combo_label, 42, 0xffe04a)

        for idx, pop in enumerate(g.popups):
            if idx >= 4:
                break
            py = 64 + idx * 11 - int((1.4 - pop.life) * 14)
            ctext(pop.txt, py, pop.col, small=True)

        if g.phase == "summary":
            rect(54, 86, 212, 48, 0xd00b101a)
            rect(54, 86, 212, 2, 0xffe04a)
            ctext(f"DROP {g.drop_num} DAMAGE!", 94, 0xffffff)
            ctext(f"+${g.drop_score}K", 112, 0xffe04a)

        rect(0, 224, 320, 16, 0xc4080c14)
        if g.phase == "fly":
            ctext("WASD/ARROWS: STEER   SPACE/CLICK: DROP ELEPHANT!", 228, 0xdce6f5, small=True)
        elif g.phase == "fall":
            ctext("WASD: AIR STEER   SPACE/CLICK: METEOR SLAM!", 228, 0xffe04a, small=True)
        elif g.phase == "carnage":
            ctext("DOMINO CARNAGE! PIECES & TOWERS SMASHING!", 228, 0xff7070, small=True)
        else:
            ctext("SPACE/CLICK: NEXT DROP", 228, 0x80ff9e, small=True)
        return

    if g.state == "over":
        rect(30, 22, 260, 176, 0xd80a0e18)
        rect(30, 22, 260, 3, 0xff4444)
        rect(30, 195, 260, 3, 0xff4444)
        ctext("CARNAGE REPORT", 31, 0xff5a5a)
        ctext(f"SCORE: {g.score}  (${g.raw_dmg}K)", 50, 0xffe04a)
        if not challenge_mode():
            ctext(f"BEST:  {g.best}", 67, 0x80ff9e, small=True)
        ctext(f"TOWERS TOPPLED:  {g.buildings_toppled}", 85, 0xffb347, small=True)
        ctext(f"DOMINO CHAINS:   {g.chain_reactions}", 97, 0xff806b, small=True)
        ctext(f"FLOORS SMASHED:  {g.floors_smashed}", 109, 0xe4ebf5, small=True)
        ctext(f"CARS CRUSHED:    {g.cars_crushed}", 121, 0xe4ebf5, small=True)
        ctext(f"PEDS SPLATTED:   {g.peds_splatted}", 133, 0xe4ebf5, small=True)
        ctext(f"MAX COMBO:       x{max(1, g.max_combo)}", 145, 0xffe04a, small=True)
        if not challenge_mode():
            ctext("SPACE / R / CLICK : FLY AGAIN", 171, 0xffe04a, small=True)
