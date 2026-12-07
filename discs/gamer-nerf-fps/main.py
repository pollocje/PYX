# NERF STREET FPS
# Gamer Mode Pt 2: Snatch Dad's Nerf Blaster & click heads down the block!
#   Mouse: Aim (click to lock) | Arrows: Alt-Aim
#   WASD: Move / Strafe down the street
#   Left-Click / Space: Shoot Nerf Dart
#   R / Right-Click: Reload 12-Dart Mag
import math

EYE_Y = 1.50
MAG_SIZE = 12
RELOAD_TIME = 0.92
FIRE_CD = 0.20
PLAYER_MAX_HP = 100
TIME_LIMIT = 90.0
SENS = 0.24
STREET_Z_MIN = -108.0
STREET_Z_MAX = 4.0
STREET_X_LIM = 6.6

KID_NAMES = (
    "TIMMY", "KYLE", "BRAD", "ZACH", "CODY",
    "CHAD", "TYLER", "DYLAN", "MASON", "JAKE",
    "BRYCE", "LOGAN", "DEVON", "ETHAN", "CAPTAIN MAX"
)


class State:
    pass


g = State()
g.best_score = 0


# ============================================================================
# MATH & HUD HELPERS
# ============================================================================

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def lerp(a, b, k):
    return a + (b - a) * k


def fmt_time(sec):
    s = max(0.0, sec)
    tenths = int(round(s * 10.0))
    return str(tenths // 10) + "." + str(tenths % 10)


def center_x(s, small=False):
    cw = 4 if small else 7
    return int(160 - (len(s) * cw) * 0.5)


def shadow_text(s, x, y, col, small=False):
    text(s, int(x) + 1, int(y) + 1, 0x0a0d14, small=small)
    text(s, int(x), int(y), col, small=small)


def center_text(s, y, col, small=False):
    shadow_text(s, center_x(s, small), y, col, small=small)


def safe_sfx(name, vol=0.8):
    try:
        sfx(name, vol)
    except Exception:
        pass


def submit_highscore(score, detail):
    if challenge_mode():
        challenge_submit(int(score), detail)


def add_popup(msg, x, y, col, life=0.85):
    g.popups.append([msg, float(x), float(y), col, 0.0, life])


def add_killfeed(name, hs):
    tag = "[HS] " if hs else "[TAG] "
    col = 0xffdf48 if hs else 0x80e8ff
    g.killfeed.insert(0, [tag + name, col, 3.2])
    if len(g.killfeed) > 4:
        g.killfeed.pop()


def spawn_fx(x, y, z, col, count=8, spd=3.5, size=0.11, life=0.45):
    for _ in range(count):
        ang = rnd(6.283)
        up = 1.4 + rnd(spd)
        hr = 0.5 + rnd(spd)
        g.fx.append([
            x, y, z,
            math.cos(ang) * hr, up, math.sin(ang) * hr,
            col, size * (0.7 + rnd(0.6)), 0.0, life * (0.7 + rnd(0.5))
        ])


# ============================================================================
# STREET LAYOUT: COVER OBJECTS, HOUSES & PEEKING KIDS
# ============================================================================

def build_street():
    # Cover items: dict with kind, x, y, z, sx, sy, sz, color, accent
    # Solid AABB is [x-sx/2, x+sx/2], [y, y+sy], [z-sz/2, z+sz/2]
    g.covers = [
        # Sector 1: Driveway & first parked cars
        {"kind": "car", "x": -3.1, "y": 0.0, "z": -14.0, "sx": 2.1, "sy": 1.42, "sz": 4.2, "col": 0xd83838},
        {"kind": "fence", "x": 3.8, "y": 0.0, "z": -19.5, "sx": 2.6, "sy": 1.25, "sz": 0.35, "col": 0xeae4d8},
        {"kind": "bins", "x": -4.6, "y": 0.0, "z": -25.0, "sx": 1.3, "sy": 1.15, "sz": 1.2, "col": 0x2c6eb8},
        {"kind": "car", "x": 2.8, "y": 0.0, "z": -29.0, "sx": 2.1, "sy": 1.45, "sz": 4.2, "col": 0x3884d8},

        # Sector 2: Mid-block minivans & crates
        {"kind": "crate", "x": -0.6, "y": 0.0, "z": -38.5, "sx": 1.7, "sy": 1.15, "sz": 1.5, "col": 0xb88244},
        {"kind": "car", "x": -3.5, "y": 0.0, "z": -45.0, "sx": 2.2, "sy": 1.52, "sz": 4.5, "col": 0x38a258},
        {"kind": "fence", "x": 4.1, "y": 0.0, "z": -49.5, "sx": 2.8, "sy": 1.28, "sz": 0.35, "col": 0xeae4d8},
        {"kind": "car", "x": 2.7, "y": 0.0, "z": -56.5, "sx": 2.1, "sy": 1.44, "sz": 4.3, "col": 0xe8b82e},

        # Sector 3: Crosswalk ambush
        {"kind": "car", "x": -0.4, "y": 0.0, "z": -66.5, "sx": 2.3, "sy": 1.55, "sz": 4.5, "col": 0x8a96a8},
        {"kind": "bins", "x": -4.7, "y": 0.0, "z": -71.5, "sx": 1.4, "sy": 1.15, "sz": 1.3, "col": 0x2d8a4e},
        {"kind": "crate", "x": 4.2, "y": 0.0, "z": -75.5, "sx": 1.7, "sy": 1.20, "sz": 1.6, "col": 0xb88244},
        {"kind": "car", "x": -3.1, "y": 0.0, "z": -82.5, "sx": 2.1, "sy": 1.46, "sz": 4.2, "col": 0xc84672},

        # Sector 4: Cul-de-sac final stand
        {"kind": "fence", "x": -3.4, "y": 0.0, "z": -92.0, "sx": 2.7, "sy": 1.25, "sz": 0.35, "col": 0xeae4d8},
        {"kind": "car", "x": 3.1, "y": 0.0, "z": -95.0, "sx": 2.2, "sy": 1.50, "sz": 4.4, "col": 0x3c5eb8},
        {"kind": "crate", "x": 0.0, "y": 0.0, "z": -102.0, "sx": 2.4, "sy": 1.18, "sz": 1.4, "col": 0xb88244},
    ]

    # Suburban houses flanking both sides of the street (visual backdrop)
    house_cols = (0xe8d8a8, 0xc2e2cc, 0xc4d8ee, 0xe8c4b8, 0xeee4d0, 0xd8cce8)
    roof_cols = (0x6e4838, 0x4a5260, 0x7c3e34, 0x525c4a)
    g.houses = []
    for i in range(7):
        hz = -8.0 - i * 16.0
        for side in (-1, 1):
            c_idx = (i * 2 + (0 if side < 0 else 1)) % len(house_cols)
            r_idx = (i + (0 if side < 0 else 2)) % len(roof_cols)
            g.houses.append((side * 12.2, hz, house_cols[c_idx], roof_cols[r_idx], side))

    # 15 Peeking Neighborhood Kids positioned behind the street cover!
    # Each tuple: (home_x, home_z, peek_dx, peek_dy, shirt_col, cap_col, is_boss)
    kid_specs = [
        # Sector 1 (3 kids)
        (-3.0, -16.8,  1.65, 0.0, 0xe04848, 0xffd238, False),
        ( 3.8, -20.5,  0.00, 0.42, 0x3898e8, 0xff6238, False),
        (-4.5, -26.2,  1.45, 0.0, 0x42b862, 0x38d8ff, False),
        # Sector 2 (4 kids)
        ( 2.8, -31.8, -1.60, 0.0, 0xe8882e, 0xe03868, False),
        (-0.6, -39.8,  0.00, 0.44, 0x8e52d8, 0xffe048, False),
        (-3.5, -47.8,  1.75, 0.0, 0x2ca8a8, 0xff5252, False),
        ( 4.1, -50.6, -1.55, 0.0, 0xd84688, 0x52f29c, False),
        # Sector 3 (4 kids)
        ( 2.7, -59.2, -1.65, 0.0, 0x4878e0, 0xffa828, False),
        (-0.4, -69.4,  1.75, 0.0, 0xe05838, 0x58e0ff, False),
        (-4.6, -72.8,  1.50, 0.0, 0x52b848, 0xffdf48, False),
        ( 4.2, -76.9, -1.45, 0.0, 0xa852c8, 0xff6890, False),
        # Sector 4 (4 kids, including Block Captain!)
        (-3.1, -85.2,  1.70, 0.0, 0xe04040, 0xffffff, False),
        (-3.4, -93.1,  0.00, 0.45, 0x2e88d8, 0xffe048, False),
        ( 3.1, -97.8, -1.75, 0.0, 0x38a862, 0xff7838, False),
        ( 0.0, -103.5, 0.00, 0.46, 0xff2838, 0xffdf48, True),
    ]

    g.kids = []
    for i, sp in enumerate(kid_specs):
        hx, hz, pdx, pdy, scol, ccol, boss = sp
        g.kids.append({
            "id": i,
            "name": KID_NAMES[i % len(KID_NAMES)],
            "hx": hx,
            "hz": hz,
            "pdx": pdx,
            "pdy": pdy,
            "x": hx,
            "y": 0.0,
            "z": hz,
            "shirt": scol,
            "cap": ccol,
            "boss": boss,
            "hp": 150 if boss else 100,
            "max_hp": 150 if boss else 100,
            "alive": True,
            "fall_t": 0.0,
            "flash": 0.0,
            "peek": 0.0,       # 0 = hidden behind cover, 1 = fully peeking out
            "ai": "hide",      # hide, out, aim, in
            "ai_t": 0.25 + rnd(0.85),
            "fired": False,
        })


# ============================================================================
# MODULAR GAME LIFECYCLE
# ============================================================================

def reset_run():
    g.elapsed = 0.0
    g.time_left = TIME_LIMIT
    g.score = 0
    g.won = False
    g.over_t = 0.0

    # Player first-person state (facing straight down street -Z!)
    g.px, g.py, g.pz = 0.0, 0.0, 1.5
    g.yaw = 0.0
    g.pitch = -1.5
    g.hp = PLAYER_MAX_HP
    g.ammo = MAG_SIZE
    g.reload_t = 0.0
    g.fire_cd = 0.0
    g.equip_t = 0.42      # quick grab-from-Dad raise animation!
    g.recoil = 0.0
    g.muzzle_t = 0.0
    g.walk_t = 0.0
    g.move_spd = 0.0
    g.hurt_flash = 0.0
    g.shake = 0.0

    # Stats
    g.shots = 0
    g.hits = 0
    g.kills = 0
    g.headshots = 0
    g.hs_streak = 0
    g.hitmarker_t = 0.0
    g.hitmarker_hs = False
    g.banner_msg = ""
    g.banner_col = 0xffdf48
    g.banner_t = 0.0

    # Projectiles, tracers, particles, UI popups
    g.tracers = []     # [x0,y0,z0, x1,y1,z1, col, age, life]
    g.edarts = []      # [x,y,z, vx,vy,vz, age]
    g.fx = []
    g.popups = []
    g.killfeed = []

    g.prev_r = False
    build_street()


def init_game():
    clear_fx()
    stop_sounds()
    mouse_lock(False)
    g.mode = "title"
    reset_run()


def start_run():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.mode = "play"
    reset_run()
    mouse_lock(True)
    g.banner_msg = "SNATCHED DAD'S NERF GUN! CLICK HEADS!"
    g.banner_col = 0x52f2ff
    g.banner_t = 1.9
    safe_sfx("reload", 0.85)


def compute_score(won):
    acc = (g.hits * 100.0 / g.shots) if g.shots > 0 else 0.0
    base = g.kills * 160 + g.headshots * 220 + int(acc * 8.0)
    if won:
        speed = max(0, int(g.time_left * 38.0))
        hp_b = g.hp * 8
        return base + 1500 + speed + hp_b
    return base


def finish_run(won):
    g.mode = "over"
    g.won = won
    g.over_t = t()
    mouse_lock(False)
    g.score = compute_score(won)
    if g.score > g.best_score:
        g.best_score = g.score
    if won:
        safe_sfx("victory", 0.9)
    else:
        safe_sfx("defeat", 0.9)
    hs_pct = int(round(g.headshots * 100.0 / max(1, g.kills)))
    detail = str(g.kills) + "/" + str(len(g.kids)) + " " + str(hs_pct) + "%HS"
    submit_highscore(g.score, detail)


# ============================================================================
# RAYCASTING: COVER AABB + KID HEADSHOT SPHERE / BODY AABB
# ============================================================================

def ray_aabb(ox, oy, oz, dx, dy, dz, x0, y0, z0, x1, y1, z1, max_t):
    tmin = 0.0
    tmax = max_t
    # X slab
    if abs(dx) < 1e-6:
        if ox < x0 or ox > x1:
            return None
    else:
        inv = 1.0 / dx
        t1 = (x0 - ox) * inv
        t2 = (x1 - ox) * inv
        if t1 > t2:
            t1, t2 = t2, t1
        tmin = max(tmin, t1)
        tmax = min(tmax, t2)
        if tmin > tmax:
            return None
    # Y slab
    if abs(dy) < 1e-6:
        if oy < y0 or oy > y1:
            return None
    else:
        inv = 1.0 / dy
        t1 = (y0 - oy) * inv
        t2 = (y1 - oy) * inv
        if t1 > t2:
            t1, t2 = t2, t1
        tmin = max(tmin, t1)
        tmax = min(tmax, t2)
        if tmin > tmax:
            return None
    # Z slab
    if abs(dz) < 1e-6:
        if oz < z0 or oz > z1:
            return None
    else:
        inv = 1.0 / dz
        t1 = (z0 - oz) * inv
        t2 = (z1 - oz) * inv
        if t1 > t2:
            t1, t2 = t2, t1
        tmin = max(tmin, t1)
        tmax = min(tmax, t2)
        if tmin > tmax:
            return None
    return tmin if tmin >= 0.0 else None


def ray_sphere(ox, oy, oz, dx, dy, dz, cx, cy, cz, rad, max_t):
    vx = ox - cx
    vy = oy - cy
    vz = oz - cz
    b = vx * dx + vy * dy + vz * dz
    c = vx * vx + vy * vy + vz * vz - rad * rad
    disc = b * b - c
    if disc < 0.0:
        return None
    sq = math.sqrt(disc)
    t1 = -b - sq
    if 0.0 <= t1 <= max_t:
        return t1
    t2 = -b + sq
    if 0.0 <= t2 <= max_t:
        return t2
    return None


def look_dir(yaw_deg, pitch_deg):
    yr = math.radians(yaw_deg)
    pr = math.radians(pitch_deg)
    cp = math.cos(pr)
    return math.sin(yr) * cp, math.sin(pr), -math.cos(yr) * cp


def fire_nerf():
    if g.equip_t > 0.0 or g.reload_t > 0.0 or g.fire_cd > 0.0:
        return
    if g.ammo <= 0:
        safe_sfx("empty", 0.7)
        start_reload()
        return

    g.ammo -= 1
    g.shots += 1
    g.fire_cd = FIRE_CD
    g.recoil = 1.0
    g.muzzle_t = 0.065
    safe_sfx("shoot", 0.85)

    # Counter-Strike accuracy: dead-accurate when standing still, tiny bloom while moving!
    spread = 0.0 if g.move_spd < 0.4 else 0.75
    sy = g.yaw + (rnd(2.0) - 1.0) * spread
    sp = g.pitch + (rnd(2.0) - 1.0) * spread
    dx, dy, dz = look_dir(sy, sp)
    ox, oy, oz = g.px, EYE_Y, g.pz
    max_d = 95.0

    # 1. Nearest cover hit
    best_cover_t = max_d
    for cv in g.covers:
        hx = cv["sx"] * 0.5
        hz = cv["sz"] * 0.5
        ht = ray_aabb(ox, oy, oz, dx, dy, dz,
                      cv["x"] - hx, cv["y"], cv["z"] - hz,
                      cv["x"] + hx, cv["y"] + cv["sy"], cv["z"] + hz,
                      best_cover_t)
        if ht is not None and ht < best_cover_t:
            best_cover_t = ht

    # Ground plane check
    if dy < -1e-4:
        gt = -oy / dy
        if 0.0 < gt < best_cover_t:
            best_cover_t = gt

    # 2. Check all alive kids (Headshot sphere checked FIRST with crisp generous radius!)
    hit_kid = None
    hit_hs = False
    best_kid_t = best_cover_t
    for k in g.kids:
        if not k["alive"]:
            continue
        kx, ky, kz = k["x"], k["y"], k["z"]
        sc = 1.12 if k["boss"] else 1.0
        head_y = ky + 1.24 * sc
        # Head sphere (radius 0.34m -> crisp, fair CS headshots at 320x240!)
        ht = ray_sphere(ox, oy, oz, dx, dy, dz, kx, head_y, kz, 0.35 * sc, best_kid_t)
        if ht is not None and ht < best_kid_t:
            best_kid_t = ht
            hit_kid = k
            hit_hs = True
            continue
        # Body AABB
        bt = ray_aabb(ox, oy, oz, dx, dy, dz,
                      kx - 0.33 * sc, ky, kz - 0.33 * sc,
                      kx + 0.33 * sc, ky + 1.02 * sc, kz + 0.33 * sc,
                      best_kid_t)
        if bt is not None and bt < best_kid_t:
            best_kid_t = bt
            hit_kid = k
            hit_hs = False

    # Compute impact point for orange foam dart tracer
    hit_t = best_kid_t if hit_kid is not None else best_cover_t
    ix = ox + dx * hit_t
    iy = oy + dy * hit_t
    iz = oz + dz * hit_t

    # Muzzle start slightly right & below eye
    yr = math.radians(g.yaw)
    rx, rz = math.cos(yr), math.sin(yr)
    mx = ox + dx * 0.45 + rx * 0.22
    my = oy + dy * 0.45 - 0.16
    mz = oz + dz * 0.45 + rz * 0.22
    g.tracers.append([mx, my, mz, ix, iy, iz, 0xff7818, 0.0, 0.10])

    # Apply hit
    if hit_kid is not None:
        g.hits += 1
        g.hitmarker_t = 0.20
        g.hitmarker_hs = hit_hs
        hit_kid["flash"] = 0.14
        if hit_hs:
            hit_kid["hp"] = 0
            g.headshots += 1
            g.hs_streak += 1
            safe_sfx("headshot", 0.95)
            spawn_fx(ix, iy, iz, 0xffdf48, 12, 4.4, 0.12, 0.5)
            spawn_fx(ix, iy + 0.15, iz, hit_kid["cap"], 5, 3.8, 0.14, 0.6)
            msg = "HEADSHOT! x" + str(g.hs_streak) if g.hs_streak >= 2 else "HEADSHOT!"
            add_popup(msg, 160, 96, 0xffdf48, 0.85)
        else:
            hit_kid["hp"] -= 55
            g.hs_streak = 0
            safe_sfx("bodyhit", 0.82)
            spawn_fx(ix, iy, iz, 0xff8828, 7, 3.0, 0.10, 0.35)
            add_popup("TAG!", 160, 102, 0xffffff, 0.55)

        if hit_kid["hp"] <= 0:
            hit_kid["alive"] = False
            hit_kid["fall_t"] = 0.0
            g.kills += 1
            add_killfeed(hit_kid["name"], hit_hs)
            if g.kills >= len(g.kids):
                finish_run(True)
    else:
        # Foam dart bounce puff on cover/ground
        spawn_fx(ix, iy, iz, 0xff8c24, 4, 2.2, 0.08, 0.28)

    # Slight visual upward kick
    g.pitch = clamp(g.pitch + 0.9, -45.0, 45.0)
    if g.ammo == 0:
        start_reload()


def start_reload():
    if g.reload_t > 0.0 or g.ammo >= MAG_SIZE:
        return
    g.reload_t = RELOAD_TIME
    safe_sfx("reload", 0.8)


# ============================================================================
# UPDATE LOOP: MOVEMENT, PEEKING KIDS, ENEMY DARTS
# ============================================================================

def blocked_by_cover(x, z, rad=0.45):
    if x < -STREET_X_LIM or x > STREET_X_LIM or z > STREET_Z_MAX or z < STREET_Z_MIN:
        return True
    for cv in g.covers:
        hx = cv["sx"] * 0.5 + rad
        hz = cv["sz"] * 0.5 + rad
        if abs(x - cv["x"]) < hx and abs(z - cv["z"]) < hz:
            return True
    return False


def update_player(d):
    g.fire_cd = max(0.0, g.fire_cd - d)
    g.equip_t = max(0.0, g.equip_t - d)
    g.recoil = max(0.0, g.recoil - d * 6.5)
    g.muzzle_t = max(0.0, g.muzzle_t - d)

    if g.reload_t > 0.0:
        g.reload_t -= d
        if g.reload_t <= 0.0:
            g.reload_t = 0.0
            g.ammo = MAG_SIZE

    # Mouse aim (lock on click!)
    clicked = mouse_btnp(0)
    if clicked and not mouse_locked():
        mouse_lock(True)
        clicked = False  # Don't accidentally waste dart on the lock click

    if mouse_locked():
        g.yaw += mouse_dx() * SENS
        g.pitch = clamp(g.pitch - mouse_dy() * SENS, -45.0, 45.0)

    # Arrow key look fallback (super handy if mouse isn't locked)
    turn_spd = 105.0 * d
    if key("left"):
        g.yaw -= turn_spd
    if key("right"):
        g.yaw += turn_spd
    if key("up"):
        g.pitch = clamp(g.pitch + 70.0 * d, -45.0, 45.0)
    if key("down"):
        g.pitch = clamp(g.pitch - 70.0 * d, -45.0, 45.0)

    # WASD street movement & strafing
    in_f = (1.0 if key("w") else 0.0) - (1.0 if key("s") else 0.0)
    in_r = (1.0 if key("d") else 0.0) - (1.0 if key("a") else 0.0)
    yr = math.radians(g.yaw)
    fx, fz = math.sin(yr), -math.cos(yr)
    rx, rz = math.cos(yr), math.sin(yr)
    mx = fx * in_f + rx * in_r
    mz = fz * in_f + rz * in_r
    ml = math.sqrt(mx * mx + mz * mz)
    spd = 7.2
    if ml > 0.01:
        mx = (mx / ml) * spd
        mz = (mz / ml) * spd
        g.move_spd = spd
        g.walk_t += d * 10.5
        if not blocked_by_cover(g.px + mx * d, g.pz):
            g.px += mx * d
        if not blocked_by_cover(g.px, g.pz + mz * d):
            g.pz += mz * d
    else:
        g.move_spd = 0.0

    # Reload
    r_now = key("r")
    if (r_now and not g.prev_r) or mouse_btnp(1):
        start_reload()
    g.prev_r = r_now

    # Shoot
    if clicked or keyp("space") or btnp(4):
        fire_nerf()


def update_kids(d):
    for k in g.kids:
        k["flash"] = max(0.0, k["flash"] - d)
        if not k["alive"]:
            k["fall_t"] = min(1.0, k["fall_t"] + d * 2.8)
            continue

        dist = math.sqrt((k["hx"] - g.px) ** 2 + (k["hz"] - g.pz) ** 2)
        if dist > 40.0:
            # Stay tucked behind cover until player advances into their sector
            k["peek"] = max(0.0, k["peek"] - d * 2.0)
            k["x"] = k["hx"] + k["pdx"] * k["peek"]
            k["y"] = -0.52 * (1.0 - k["peek"]) if k["pdy"] > 0.0 else 0.0
            continue

        k["ai_t"] -= d
        if k["ai"] == "hide":
            k["peek"] = max(0.0, k["peek"] - d * 3.8)
            if k["ai_t"] <= 0.0:
                k["ai"] = "out"
                k["ai_t"] = 0.45
                k["fired"] = False
        elif k["ai"] == "out":
            k["peek"] = min(1.0, k["peek"] + d * 3.2)
            if k["peek"] >= 0.99 or k["ai_t"] <= 0.0:
                k["peek"] = 1.0
                k["ai"] = "aim"
                k["ai_t"] = (1.10 if k["boss"] else 1.45) + rnd(0.45)
        elif k["ai"] == "aim":
            # Fire a dodgeable orange Nerf dart midway through peek!
            if not k["fired"] and k["ai_t"] < 0.55 and dist < 34.0:
                k["fired"] = True
                # Check line of sight isn't blocked by cover
                sx, sy, sz = k["x"], k["y"] + 1.05, k["z"]
                vx = g.px - sx
                vy = (EYE_Y - 0.25) - sy
                vz = g.pz - sz
                vl = math.sqrt(vx * vx + vy * vy + vz * vz)
                if vl > 0.5:
                    dx, dy, dz = vx / vl, vy / vl, vz / vl
                    # Slight inaccuracy so strafing dodges nicely!
                    dx += (rnd(2.0) - 1.0) * 0.045
                    dz += (rnd(2.0) - 1.0) * 0.045
                    d_spd = 17.5 if k["boss"] else 14.5
                    g.edarts.append([sx, sy, sz, dx * d_spd, dy * d_spd, dz * d_spd, 0.0])
            if k["ai_t"] <= 0.0:
                k["ai"] = "in"
                k["ai_t"] = 0.40
        elif k["ai"] == "in":
            k["peek"] = max(0.0, k["peek"] - d * 3.5)
            if k["peek"] <= 0.01 or k["ai_t"] <= 0.0:
                k["peek"] = 0.0
                k["ai"] = "hide"
                k["ai_t"] = (0.65 if k["boss"] else 0.95) + rnd(0.85)

        k["x"] = k["hx"] + k["pdx"] * k["peek"]
        k["y"] = -0.50 * (1.0 - k["peek"]) if k["pdy"] > 0.0 else 0.0
        k["z"] = k["hz"]


def update_projectiles(d):
    # Player dart tracers
    alive_tr = []
    for tr in g.tracers:
        tr[7] += d
        if tr[7] < tr[8]:
            alive_tr.append(tr)
    g.tracers = alive_tr

    # Enemy foam darts
    alive_ed = []
    for ed in g.edarts:
        ed[6] += d
        if ed[6] > 3.2:
            continue
        nx = ed[0] + ed[3] * d
        ny = ed[1] + ed[4] * d
        nz = ed[2] + ed[5] * d
        # Cover blocks enemy darts too!
        hit_cov = False
        for cv in g.covers:
            if (abs(nx - cv["x"]) < cv["sx"] * 0.5 and
                    abs(nz - cv["z"]) < cv["sz"] * 0.5 and
                    cv["y"] <= ny <= cv["y"] + cv["sy"]):
                hit_cov = True
                break
        if hit_cov or ny <= 0.05:
            spawn_fx(nx, max(0.1, ny), nz, 0xff7820, 3, 1.8, 0.07, 0.22)
            continue

        # Check player hit
        dd = math.sqrt((nx - g.px) ** 2 + (nz - g.pz) ** 2)
        if dd < 0.62 and 0.2 <= ny <= 1.9:
            g.hp = max(0, g.hp - 20)
            g.hurt_flash = 0.28
            g.shake = 0.35
            safe_sfx("hurt", 0.85)
            add_popup("NERFED! -20", 160, 148, 0xff5262, 0.75)
            if g.hp <= 0:
                finish_run(False)
            continue

        ed[0], ed[1], ed[2] = nx, ny, nz
        alive_ed.append(ed)
    g.edarts = alive_ed

    # Particles
    alive_fx = []
    for p in g.fx:
        p[8] += d
        if p[8] < p[9]:
            p[0] += p[3] * d
            p[1] += p[4] * d
            p[2] += p[5] * d
            p[4] -= 10.5 * d
            if p[1] < 0.05:
                p[1] = 0.05
                p[4] *= -0.25
            alive_fx.append(p)
    g.fx = alive_fx

    # Popups & killfeed
    alive_pop = []
    for p in g.popups:
        p[4] += d
        p[2] -= d * 24.0
        if p[4] < p[5]:
            alive_pop.append(p)
    g.popups = alive_pop

    alive_kf = []
    for kf in g.killfeed:
        kf[2] -= d
        if kf[2] > 0.0:
            alive_kf.append(kf)
    g.killfeed = alive_kf


def update_game(d):
    g.shake = max(0.0, g.shake - d * 2.5)
    g.hurt_flash = max(0.0, g.hurt_flash - d)
    g.hitmarker_t = max(0.0, g.hitmarker_t - d)
    if g.banner_t > 0.0:
        g.banner_t = max(0.0, g.banner_t - d)

    if g.mode == "title":
        # Gentle animated street preview on title screen
        update_kids(d * 0.6)
        if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
            start_run()
        return

    if g.mode == "over":
        update_projectiles(d)
        if not challenge_mode() and t() - g.over_t > 0.6:
            if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
                start_run()
        return

    g.elapsed += d
    g.time_left = max(0.0, TIME_LIMIT - g.elapsed)
    if g.time_left <= 0.0:
        finish_run(False)
        return

    update_player(d)
    update_kids(d)
    update_projectiles(d)


# ============================================================================
# 3D RENDERING: SUBURBAN STREET, DAD, COVER, PEEKING KIDS
# ============================================================================

def draw_street_env():
    # Bright crisp suburban afternoon sky
    cls(0x64b6f0)
    fog(0x88ccf6, 36.0, 92.0)
    light(-0.32, -1.0, -0.45, 0.50)

    # Lush grass lawns stretching down the block
    plane(0, -0.02, -54, 44, 134, 0x4ea84a, tex=False)
    # Asphalt street
    cube(0, 0.0, -54, 9.2, 0.06, 128, 0x3b404c)
    # Concrete sidewalks & curbs
    for side in (-1, 1):
        cube(side * 5.8, 0.07, -54, 2.4, 0.14, 128, 0xb8bec6)
        cube(side * 4.65, 0.09, -54, 0.22, 0.18, 128, 0xd0d6de)

    # Yellow dashed centerline + white crosswalks
    for i in range(28):
        dz = 0.0 - i * 4.0
        if abs(dz - g.pz) < 62.0:
            cube(0, 0.04, dz, 0.18, 0.02, 2.0, 0xf2c832)

    for cz in (-34.0, -62.0, -88.0):
        if abs(cz - g.pz) < 65.0:
            for sx in (-3.2, -1.6, 0.0, 1.6, 3.2):
                cube(sx, 0.045, cz, 0.85, 0.02, 1.8, 0xe8eef4)

    # Cul-de-sac end wooden fence + FINISH banner archway
    cube(0, 1.2, -110.5, 16.0, 2.4, 0.35, 0x9c6a3e)
    cube(-4.4, 2.2, -108.8, 0.35, 4.4, 0.35, 0x2678d8)
    cube(4.4, 2.2, -108.8, 0.35, 4.4, 0.35, 0x2678d8)
    cube(0.0, 4.0, -108.8, 9.2, 0.85, 0.28, 0xff7818)

    # Suburban houses & street trees (culled by distance for silky 60fps!)
    for hx, hz, hcol, rcol, side in g.houses:
        if abs(hz - g.pz) > 74.0:
            continue
        # Main house body + gable roof
        cube(hx, 2.5, hz, 6.2, 5.0, 7.6, hcol)
        cube(hx, 5.6, hz, 6.8, 1.4, 8.2, rcol)
        # Front door & windows facing the street
        fx = hx - side * 3.12
        cube(fx, 1.15, hz, 0.14, 2.2, 1.15, 0x6b3e24)
        cube(fx, 1.6, hz - 2.2, 0.14, 1.25, 1.25, 0x8cd4f8)
        cube(fx, 1.6, hz + 2.2, 0.14, 1.25, 1.25, 0x8cd4f8)
        cube(fx, 3.7, hz - 1.6, 0.14, 1.15, 1.15, 0x8cd4f8)
        cube(fx, 3.7, hz + 1.6, 0.14, 1.15, 1.15, 0x8cd4f8)
        # Yard tree between houses
        tz = hz - 7.8
        cyl(side * 8.2, 0.0, tz, 0.28, 2.2, 0x6b4528)
        sphere(side * 8.2, 2.9, tz, 1.35, 0x328a3a)

    # Dad cheering on the driveway near start! (holding out Nerf gun on title screen)
    if abs(2.0 - g.pz) < 42.0:
        draw_dad_npc(-2.6, 0.0, -4.6)


def draw_dad_npc(dx, dy, dz):
    # Recognizable Dad from Part 1 (polo, khaki shorts, short brown hair, black glasses!)
    cube(dx - 0.18, dy + 0.35, dz, 0.22, 0.70, 0.22, 0xc8ae82)
    cube(dx + 0.18, dy + 0.35, dz, 0.22, 0.70, 0.22, 0xc8ae82)
    cube(dx, dy + 1.15, dz, 0.72, 0.85, 0.44, 0x2c74a8)
    cube(dx, dy + 1.80, dz, 0.44, 0.44, 0.44, 0xf2c098)
    cube(dx, dy + 2.02, dz, 0.48, 0.14, 0.48, 0x5c3820)
    # Glasses facing street (+X)
    cube(dx + 0.23, dy + 1.83, dz - 0.10, 0.05, 0.11, 0.14, 0x181a20)
    cube(dx + 0.23, dy + 1.83, dz + 0.10, 0.05, 0.11, 0.14, 0x181a20)
    # Holding out bright Nerf blaster on title screen!
    if g.mode == "title":
        bob = math.sin(t() * 4.0) * 0.08
        cube(dx + 0.72, dy + 1.25 + bob, dz, 0.65, 0.22, 0.14, 0x1e66d8, ry=t() * 70.0)
        cube(dx + 0.98, dy + 1.28 + bob, dz, 0.26, 0.14, 0.12, 0xff7818, ry=t() * 70.0)


def draw_covers():
    for cv in g.covers:
        if abs(cv["z"] - g.pz) > 68.0:
            continue
        x, y, z = cv["x"], cv["y"], cv["z"]
        sx, sy, sz = cv["sx"], cv["sy"], cv["sz"]
        col = cv["col"]
        kind = cv["kind"]

        if kind == "car":
            # Boxy PS1 sedan / minivan!
            cube(x, y + 0.50, z, sx, 0.72, sz, col)
            cube(x, y + 1.10, z + 0.15, sx * 0.86, 0.56, sz * 0.54, col)
            # Windshield & rear window
            cube(x, y + 1.10, z + 0.15, sx * 0.88, 0.36, sz * 0.46, 0x7ec8e8)
            # 4 wheels
            for wx in (-sx * 0.46, sx * 0.46):
                for wz in (-sz * 0.32, sz * 0.32):
                    cube(x + wx, y + 0.26, z + wz, 0.24, 0.48, 0.48, 0x1c2028)
            # Headlights / taillights
            cube(x - sx * 0.30, y + 0.52, z + sz * 0.51, 0.36, 0.18, 0.05, 0xffe878)
            cube(x + sx * 0.30, y + 0.52, z + sz * 0.51, 0.36, 0.18, 0.05, 0xffe878)

        elif kind == "fence":
            # White suburban picket fence
            cube(x, y + 0.36, z, sx, 0.14, 0.16, col)
            cube(x, y + 0.94, z, sx, 0.14, 0.16, col)
            n_pick = 7
            for i in range(n_pick):
                px = x - sx * 0.46 + (sx * 0.92) * (i / float(n_pick - 1))
                cube(px, y + sy * 0.5, z, 0.20, sy, 0.14, col)

        elif kind == "bins":
            # Two chunky suburban recycling & trash bins
            cube(x - 0.32, y + sy * 0.5, z, 0.56, sy, 0.62, col)
            cube(x - 0.32, y + sy + 0.04, z, 0.62, 0.10, 0.68, 0x1e2630)
            cube(x + 0.32, y + sy * 0.45, z + 0.1, 0.54, sy * 0.9, 0.58, 0x3c9a4c)
            cube(x + 0.32, y + sy * 0.9 + 0.04, z + 0.1, 0.60, 0.10, 0.64, 0x1e2630)

        else:
            # Wooden neighborhood crate / ramp block
            cube(x, y + sy * 0.5, z, sx, sy, sz, col)
            cube(x, y + sy * 0.5, z, sx + 0.04, 0.14, sz + 0.04, 0x8a5c2c)
            cube(x, y + sy - 0.08, z, sx + 0.04, 0.14, sz + 0.04, 0x8a5c2c)


def draw_kids():
    now = t()
    for k in g.kids:
        if abs(k["z"] - g.pz) > 68.0:
            continue
        x, y, z = k["x"], k["y"], k["z"]
        sc = 1.12 if k["boss"] else 1.0

        if not k["alive"]:
            # Knocked-out kid sitting/fallen on ground
            ft = k["fall_t"]
            cube(x, 0.22, z, 0.55 * sc, 0.30 * sc, 0.85 * sc, k["shirt"])
            cube(x, 0.26, z - 0.45 * sc, 0.36 * sc, 0.32 * sc, 0.36 * sc, 0xf2c29b)
            continue

        hit_f = k["flash"] > 0.0
        shirt = 0xffffff if hit_f else k["shirt"]
        skin = 0xffffff if hit_f else 0xf2c29b
        cap = 0xffffff if hit_f else k["cap"]

        # Legs (shorts + sneakers)
        cube(x - 0.14 * sc, y + 0.25 * sc, z, 0.18 * sc, 0.50 * sc, 0.20 * sc, 0x324668)
        cube(x + 0.14 * sc, y + 0.25 * sc, z, 0.18 * sc, 0.50 * sc, 0.20 * sc, 0x324668)

        # Torso (bright colored hoodie/tee)
        cube(x, y + 0.74 * sc, z, 0.54 * sc, 0.52 * sc, 0.34 * sc, shirt)

        # CLEAR, READABLE HEAD + COLORFUL CAP (built for crisp CS headshot clicking!)
        hy = y + 1.24 * sc
        cube(x, hy, z, 0.44 * sc, 0.44 * sc, 0.42 * sc, skin)
        # Baseball cap + visor facing player (+Z)
        cube(x, hy + 0.20 * sc, z, 0.48 * sc, 0.16 * sc, 0.48 * sc, cap)
        cube(x, hy + 0.13 * sc, z + 0.26 * sc, 0.36 * sc, 0.06 * sc, 0.20 * sc, cap)
        # Eyes facing player (+Z)
        cube(x - 0.10 * sc, hy + 0.02 * sc, z + 0.22 * sc, 0.08 * sc, 0.08 * sc, 0.04, 0x181a20)
        cube(x + 0.10 * sc, hy + 0.02 * sc, z + 0.22 * sc, 0.08 * sc, 0.08 * sc, 0.04, 0x181a20)

        # Mini Nerf blaster held forward (+Z); orange tip glints when about to shoot!
        aiming = (k["ai"] == "aim")
        blaster_x = x + 0.34 * sc
        cube(blaster_x, y + 0.86 * sc, z + 0.28 * sc, 0.14 * sc, 0.16 * sc, 0.48 * sc, 0x2068d8)
        tip_col = 0xfff058 if (aiming and (int(now * 16) % 2 == 0)) else 0xff7818
        cube(blaster_x, y + 0.88 * sc, z + 0.54 * sc, 0.16 * sc, 0.16 * sc, 0.14 * sc, tip_col)


def draw_projectiles():
    # Fast Nerf dart tracer beams
    for tr in g.tracers:
        x0, y0, z0, x1, y1, z1, col, age, life = tr
        p = clamp(age / life, 0.0, 1.0)
        px = lerp(x0, x1, p)
        py = lerp(y0, y1, p)
        pz = lerp(z0, z1, p)
        cube(px, py, pz, 0.08, 0.08, 0.45, col, ry=g.yaw)
        # Bright orange tip
        px2 = lerp(x0, x1, min(1.0, p + 0.18))
        py2 = lerp(y0, y1, min(1.0, p + 0.18))
        pz2 = lerp(z0, z1, min(1.0, p + 0.18))
        cube(px2, py2, pz2, 0.09, 0.09, 0.16, 0xffe048)

    # Incoming enemy foam darts (high-visibility orange + blue body!)
    for ed in g.edarts:
        cube(ed[0], ed[1], ed[2], 0.12, 0.12, 0.38, 0x2478e8)
        cube(ed[0], ed[1], ed[2] + 0.20, 0.14, 0.14, 0.14, 0xff6818)

    # Impact & cap-pop particles
    for p in g.fx:
        s = p[7] * (1.0 - p[8] / p[9])
        if s > 0.02:
            cube(p[0], p[1], p[2], s, s, s, p[6], ry=p[8] * 260.0)


# ============================================================================
# 2D FIRST-PERSON NERF BLASTER VIEWMODEL & CS-STYLE HUD
# ============================================================================

def draw_nerf_viewmodel():
    bob_x = math.sin(g.walk_t) * 4.0 if g.move_spd > 0.5 else 0.0
    bob_y = abs(math.cos(g.walk_t)) * 3.5 if g.move_spd > 0.5 else math.sin(t() * 2.5) * 1.0
    rec_x = g.recoil * 7.0
    rec_y = g.recoil * 9.0
    rel_y = 0.0
    if g.reload_t > 0.0:
        prog = 1.0 - g.reload_t / RELOAD_TIME
        rel_y = math.sin(prog * 3.14159) * 34.0
    eq_y = (g.equip_t / 0.42) * 52.0

    bx = int(206 + bob_x + rec_x)
    by = int(156 + bob_y + rec_y + rel_y + eq_y)

    # Bright orange muzzle flash when firing!
    if g.muzzle_t > 0.0:
        rect(bx - 16, by - 14, 22, 22, 0xfff060)
        rect(bx - 11, by - 9, 12, 12, 0xff7818)

    # Barrel & bright safety-orange Nerf muzzle tip
    rect(bx - 10, by + 2, 20, 14, 0xff6e14)
    rect(bx - 12, by + 5, 6, 8, 0x241c18)
    # Main iconic royal-blue Nerf receiver body
    rect(bx + 8, by - 4, 72, 28, 0x1d5ec8)
    rect(bx + 10, by - 2, 68, 8, 0x3b84f0)  # Top highlight rail
    # Yellow tactical stripe + white "N-STRIKE" band
    rect(bx + 14, by + 10, 52, 6, 0xffd228)
    rect(bx + 26, by + 18, 22, 4, 0xeef4ff)
    # Top iron sight / orange priming slide
    rect(bx + 22, by - 10, 34, 7, 0xff7818)
    rect(bx + 26, by - 9, 26, 2, 0xffb858)
    # Orange magazine sticking out bottom (slides out during reload!)
    mag_drop = int(rel_y * 0.7)
    rect(bx + 24, by + 24 + mag_drop, 18, 24, 0xff6e14)
    rect(bx + 27, by + 27 + mag_drop, 12, 16, 0xd8520c)
    # Grip & gloved hand
    rect(bx + 54, by + 24, 20, 38, 0x222834)
    rect(bx + 48, by + 28, 26, 20, 0xf2c29b)


def draw_crosshair():
    cx, cy = 160, 120
    gap = 4 + int(g.recoil * 5.0) + (3 if g.move_spd > 0.5 else 0)
    col = 0x52ff72
    # Crisp dark outline + bright CS green bars
    rect(cx - gap - 6, cy - 1, 6, 3, 0xaa080c10)
    rect(cx + gap + 1, cy - 1, 6, 3, 0xaa080c10)
    rect(cx - 1, cy - gap - 6, 3, 6, 0xaa080c10)
    rect(cx - 1, cy + gap + 1, 3, 6, 0xaa080c10)

    rect(cx - gap - 5, cy, 5, 1, col)
    rect(cx + gap + 1, cy, 5, 1, col)
    rect(cx, cy - gap - 5, 1, 5, col)
    rect(cx, cy + gap + 1, 1, 5, col)
    rect(cx, cy, 1, 1, 0xffffff)

    # Hitmarker X (gold on headshot, white on bodyshot!)
    if g.hitmarker_t > 0.0:
        hcol = 0xffdf48 if g.hitmarker_hs else 0xffffff
        for off in (3, 4, 5, 6):
            rect(cx - off, cy - off, 2, 2, hcol)
            rect(cx + off - 1, cy - off, 2, 2, hcol)
            rect(cx - off, cy + off - 1, 2, 2, hcol)
            rect(cx + off - 1, cy + off - 1, 2, 2, hcol)


def draw_hud():
    now = t()

    if g.mode == "title":
        rect(0, 0, 320, 240, 0x2608101c)
        rect(22, 10, 276, 52, 0xd80c1422)
        rect(22, 10, 276, 3, 0xff7818)
        rect(22, 60, 276, 2, 0x2e5888)
        center_text("GAMER MODE - PART 2", 16, 0x52f2ff, small=True)
        ttl = "NERF STREET FPS"
        tx = center_x(ttl)
        text(ttl, tx + 1, 28, 0x161c28)
        text(ttl, tx, 27, 0xffdf48)
        center_text("SNATCH DAD'S BLASTER - CLICK HEADS DOWN THE BLOCK!", 47, 0xffc860, small=True)

        rect(16, 174, 288, 56, 0xd80c1422)
        rect(16, 174, 288, 2, 0x52f2ff)
        center_text("MOUSE: AIM (CLICK LOCKS)   WASD: MOVE/STRAFE", 180, 0xd8e8f8, small=True)
        center_text("LMB/SPACE: SHOOT  R/RMB: RELOAD  HS=1-TAP!", 190, 0x62f29c, small=True)
        pulse = (int(now * 3.0) % 2) == 0
        center_text("CLICK OR SPACE TO GRAB BLASTER", 204, 0xffdf48 if pulse else 0xd49a24)
        if g.best_score > 0:
            center_text("BEST: " + str(g.best_score), 220, 0x52f2ff, small=True)
        return

    # Hurt red flash border
    if g.hurt_flash > 0.0:
        rect(0, 0, 320, 6, 0xddff3244)
        rect(0, 234, 320, 6, 0xddff3244)
        rect(0, 0, 6, 240, 0xddff3244)
        rect(314, 0, 6, 240, 0xddff3244)

    # First-person Nerf blaster viewmodel & CS crosshair
    if g.mode == "play":
        draw_nerf_viewmodel()
        draw_crosshair()

    # Top-left HUD strip: HP, Kids remaining, Timer
    rect(4, 4, 152, 26, 0xba0a101a)
    rect(4, 4, 152, 2, 0xff7818)
    hp_col = 0x62f29c if g.hp > 40 else 0xff4858
    shadow_text("HP " + str(g.hp), 8, 8, hp_col, small=True)
    rem = len(g.kids) - g.kills
    shadow_text("KIDS:" + str(rem) + "/" + str(len(g.kids)), 54, 8, 0xffdf48, small=True)
    t_col = 0xff4858 if g.time_left <= 15.0 else 0xffffff
    shadow_text(fmt_time(g.time_left) + "s", 118, 8, t_col, small=True)
    hs_pct = int(round(g.headshots * 100.0 / max(1, g.kills)))
    shadow_text("HS:" + str(g.headshots) + " (" + str(hs_pct) + "%)", 8, 19, 0x52f2ff, small=True)
    # Direction cue if all remaining kids are behind or ahead
    if g.mode == "play" and rem > 0:
        min_z = 999.0
        max_z = -999.0
        for k in g.kids:
            if k["alive"]:
                if k["z"] < min_z:
                    min_z = k["z"]
                if k["z"] > max_z:
                    max_z = k["z"]
        if max_z > g.pz + 4.0 and min_z > g.pz + 1.0:
            shadow_text("BEHIND YOU!", 92, 19, 0xff626c, small=True)
        else:
            shadow_text("PUSH STREET!", 92, 19, 0x62f29c, small=True)

    # Top-right CS Kill Feed
    ky = 6
    for kf in g.killfeed:
        s_txt = kf[0]
        bw = len(s_txt) * 4 + 8
        rect(316 - bw, ky, bw, 10, 0xaa0a101a)
        shadow_text(s_txt, 320 - bw, ky + 2, kf[1], small=True)
        ky += 12

    # Unlock hint if mouse isn't locked during play
    if g.mode == "play" and not mouse_locked():
        rect(94, 34, 132, 11, 0xbb0a101a)
        center_text("CLICK SCREEN TO LOCK AIM", 37, 0xffdf48, small=True)

    # Center banner
    if g.banner_t > 0.0 and g.mode == "play":
        bw = min(296, len(g.banner_msg) * 4 + 20)
        bx = int(160 - bw * 0.5)
        rect(bx, 50, bw, 13, 0xcc0a101c)
        rect(bx, 50, bw, 2, g.banner_col)
        center_text(g.banner_msg, 54, g.banner_col, small=True)

    # Bottom-left Nerf Ammo counter & dart pips
    if g.mode == "play":
        rect(6, 210, 104, 24, 0xba0a101a)
        rect(6, 210, 104, 2, 0x2478e8)
        if g.reload_t > 0.0:
            shadow_text("RELOADING...", 12, 216, 0xffdf48, small=True)
            frac = 1.0 - g.reload_t / RELOAD_TIME
            rect(12, 225, int(90 * frac), 4, 0xff7818)
        else:
            acol = 0xff5258 if g.ammo <= 3 else 0xffffff
            shadow_text("DARTS " + str(g.ammo) + "/" + str(MAG_SIZE), 10, 215, acol, small=True)
            for i in range(MAG_SIZE):
                dc = 0xff7818 if i < g.ammo else 0x2a3444
                rect(10 + i * 8, 224, 5, 6, dc)

    # Floating popups
    for p in g.popups:
        msg, px, py, col, age, life = p
        shadow_text(msg, int(px - len(msg) * 3.5), int(py), col)

    # End screen
    if g.mode == "over":
        rect(0, 0, 320, 240, 0x99060a12)
        rect(24, 44, 272, 146, 0xe80d1422)
        bcol = 0x62f29c if g.won else 0xff4858
        rect(24, 44, 272, 3, bcol)
        rect(24, 188, 272, 2, bcol)
        center_text("STREET CLEARED!" if g.won else "TAGGED OUT!", 54, bcol)
        center_text("SCORE: " + str(g.score), 78, 0xffdf48)
        acc = int(round(g.hits * 100.0 / max(1, g.shots)))
        hs_pct = int(round(g.headshots * 100.0 / max(1, g.kills)))
        center_text("KIDS: " + str(g.kills) + "/" + str(len(g.kids)) + "   TIME: " + fmt_time(g.elapsed) + "s", 98, 0xffffff, small=True)
        center_text("HEADSHOTS: " + str(g.headshots) + " (" + str(hs_pct) + "%)   ACC: " + str(acc) + "%", 111, 0x52f2ff, small=True)
        if g.won:
            center_text("ONWARD TO THE GIANT ANT HILL!", 130, 0xffdf48, small=True)
        if not challenge_mode():
            pulse = (int(now * 3.0) % 2) == 0
            center_text("CLICK OR SPACE TO PLAY AGAIN", 156, 0x62f29c if pulse else 0x38a864)


def draw_game():
    if g.mode == "title":
        # Dramatic low-angle look down the suburban street past Dad & parked cars!
        sway = math.sin(t() * 0.6) * 1.2
        cam(sway, 2.0, 2.2, sway * 0.3 - 0.5, 1.35, -24.0, 62)
    else:
        bob_y = abs(math.sin(g.walk_t)) * 0.05 if g.move_spd > 0.5 else 0.0
        shx = (rnd(2.0) - 1.0) * g.shake * 0.14 if g.shake > 0.01 else 0.0
        shy = (rnd(2.0) - 1.0) * g.shake * 0.14 if g.shake > 0.01 else 0.0
        dx, dy, dz = look_dir(g.yaw, g.pitch)
        ex = g.px + shx
        ey = EYE_Y + bob_y + shy
        ez = g.pz
        cam(ex, ey, ez, ex + dx * 10.0, ey + dy * 10.0, ez + dz * 10.0, 65)

    draw_street_env()
    draw_covers()
    draw_kids()
    draw_projectiles()
    draw_hud()


# ============================================================================
# PYX ENTRY POINTS
# ============================================================================

def _init():
    init_game()


def _update():
    update_game(min(dt(), 0.05))


def _draw():
    draw_game()
