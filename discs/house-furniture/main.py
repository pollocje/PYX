# ATTIC PATH
# Shove goofy furniture out of the way and run upstairs to the attic ladder!
#   WASD / Arrows:  Move
#   SPACE:          Shove nearby furniture (or hold to grab & drag)
#   Mouse Drag:     Click & fling furniture directly out of your path!
import math

TIME_LIMIT = 45.0
SCR_W = 320.0
SCR_H = 240.0
ASPECT = SCR_W / SCR_H

ROOM_X0 = -5.8
ROOM_X1 = 5.8
ROOM_Z0 = -10.3
ROOM_Z1 = 8.2

# Solid interior walls as (x0, x1, z0, z1)
WALLS = [
    (-6.0, -2.15, -0.35, 0.35),   # Living room / den divider left
    (2.15, 6.0, -0.35, 0.35),     # Living room / den divider right
    (-6.0, -2.25, -10.5, -6.35),  # Stairwell left wall
    (2.25, 6.0, -10.5, -6.35),    # Stairwell right wall
]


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


def draw_outline(x, y, w, h, col, thick=1):
    x, y, w, h, thick = int(x), int(y), int(w), int(h), int(thick)
    rect(x, y, w, thick, col)
    rect(x, y + h - thick, w, thick, col)
    rect(x, y, thick, h, col)
    rect(x + w - thick, y, thick, h, col)


def stair_y(z):
    # Stairs rise from z=-6.35 (y=0.0) to z=-8.35 (y=1.25)
    if z >= -6.35:
        return 0.0
    if z <= -8.35:
        return 1.25
    u = (-6.35 - z) / 2.0
    return u * 1.25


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


def screen_to_floor(basis, mx, my, y_plane=0.55):
    cx, cy, cz, fx, fy, fz, rx, ry, rz, ux, uy, uz, th = basis
    ndc_x = (mx - 160.0) / 160.0
    ndc_y = (120.0 - my) / 120.0
    dx = fx + rx * (ndc_x * th * ASPECT) + ux * (ndc_y * th)
    dy = fy + ry * (ndc_x * th * ASPECT) + uy * (ndc_y * th)
    dz = fz + rz * (ndc_x * th * ASPECT) + uz * (ndc_y * th)
    if dy >= -1e-4:
        return None
    s = (y_plane - cy) / dy
    return (cx + dx * s, cz + dz * s)


def resolve_circle_aabb(x, z, r, x0, x1, z0, z1):
    # Push circle (x, z, r) outside box (x0..x1, z0..z1); return (nx, nz, hit_x, hit_z)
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
    # Center inside box: push out nearest edge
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


# ============================================================================
# FURNITURE & LEVEL SETUP
# ============================================================================

def make_furniture(kind, x, z, ry, col):
    f = Obj()
    f.kind = kind
    f.x = float(x)
    f.z = float(z)
    f.vx = 0.0
    f.vz = 0.0
    f.ry = float(ry)
    f.vry = 0.0
    f.tilt_x = 0.0
    f.tilt_z = 0.0
    f.vtilt_x = 0.0
    f.vtilt_z = 0.0
    f.col = col
    f.shoved = False

    if kind == "couch":
        f.rad = 1.25
        f.mass = 2.6
        f.bounce = 0.35
        f.drag = 4.2
    elif kind == "table":
        f.rad = 0.98
        f.mass = 1.7
        f.bounce = 0.42
        f.drag = 3.8
    elif kind == "armchair":
        f.rad = 0.85
        f.mass = 1.4
        f.bounce = 0.45
        f.drag = 4.0
    elif kind == "lamp":
        f.rad = 0.46
        f.mass = 0.65
        f.bounce = 0.62
        f.drag = 3.2
    elif kind == "ottoman":
        f.rad = 0.56
        f.mass = 0.72
        f.bounce = 0.78
        f.drag = 2.6
    elif kind == "bookshelf":
        f.rad = 1.05
        f.mass = 2.3
        f.bounce = 0.30
        f.drag = 4.5
    else:  # moving box
        f.rad = 0.62
        f.mass = 0.85
        f.bounce = 0.55
        f.drag = 3.4
    return f


def spawn_level():
    g.px = 0.0
    g.py = 0.0
    g.pz = 7.1
    g.pvx = 0.0
    g.pvz = 0.0
    g.face = 0.0
    g.walk_t = 0.0
    g.shove_anim = 0.0
    g.shove_cd = 0.0
    g.grab_idx = -1
    g.grab_mode = ""  # "mouse" or "key"
    g.hover_idx = -1
    g.last_wx = 0.0
    g.last_wz = 0.0
    g.shoves = 0
    g.bump_cd = 0.0
    g.dust = []  # [x, y, z, vx, vy, vz, age, life, col]
    g.popups = []

    # Jitter furniture slightly each run while guaranteeing dense hilarious barricades
    j = lambda s: rrange(-s, s)
    g.furn = [
        # Living room first wave (between player and central doorway)
        make_furniture("ottoman", -0.9 + j(0.3), 5.0 + j(0.2), rrange(0, 360), 0xe68838),
        make_furniture("table", 0.7 + j(0.3), 4.6 + j(0.2), rrange(-20, 20), 0x9c6438),
        make_furniture("lamp", -2.3 + j(0.3), 4.2 + j(0.2), 0.0, 0xffe484),
        make_furniture("couch", -0.3 + j(0.35), 2.7 + j(0.2), rrange(-12, 12), 0xb83c4c),
        make_furniture("armchair", 2.4 + j(0.3), 2.8 + j(0.2), rrange(-35, 35), 0xd8a63c),
        make_furniture("box", -2.6 + j(0.25), 2.2 + j(0.2), rrange(-25, 25), 0xc99c66),

        # Central doorway jam!
        make_furniture("table", -0.2 + j(0.25), 0.55 + j(0.15), rrange(-18, 18), 0x8a542e),
        make_furniture("lamp", 1.35 + j(0.15), 0.45 + j(0.15), 0.0, 0xffd272),

        # Upstairs den / hallway before the stairs
        make_furniture("couch", 0.5 + j(0.35), -2.2 + j(0.2), rrange(-15, 15), 0x2f7d86),
        make_furniture("armchair", -2.1 + j(0.25), -2.5 + j(0.2), rrange(20, 55), 0x4c9654),
        make_furniture("ottoman", 2.6 + j(0.25), -3.2 + j(0.2), rrange(0, 360), 0xd4586a),
        make_furniture("box", -0.6 + j(0.3), -4.1 + j(0.2), rrange(-30, 30), 0xc2945e),
        make_furniture("bookshelf", 0.1 + j(0.35), -5.3 + j(0.12), rrange(-8, 8), 0x7a4a2a),
        make_furniture("lamp", -1.6 + j(0.2), -5.0 + j(0.2), 0.0, 0xfff0a0),
    ]

    g.cam_x = 0.0
    g.cam_z = 4.6


def add_dust(x, y, z, col=0xede2cf, count=5):
    for _ in range(count):
        ang = rnd(6.283)
        spd = 0.8 + rnd(2.2)
        g.dust.append([
            x + rrange(-0.2, 0.2), y + 0.15 + rnd(0.2), z + rrange(-0.2, 0.2),
            math.cos(ang) * spd, 1.0 + rnd(1.8), math.sin(ang) * spd,
            0.0, 0.28 + rnd(0.22), col,
        ])


def add_popup(msg, sx, sy, col, life=0.8):
    g.popups.append([msg, float(sx), float(sy), col, 0.0, life])


def _init():
    stop_sounds()
    g.state = "title"
    g.elapsed = 0.0
    g.score = 0
    g.shake = 0.0
    g.won = False
    g.over_t = 0.0
    spawn_level()


def start_game():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "play"
    g.elapsed = 0.0
    g.score = 0
    g.shake = 0.0
    g.won = False
    g.over_t = 0.0
    spawn_level()
    sfx("grab", 0.7)


def finish_run(won):
    g.state = "over"
    g.won = won
    g.over_t = t()
    g.grab_idx = -1
    if won:
        g.score = max(100, int(round(3500.0 - g.elapsed * 75.0)))
        if g.score > g.best_score:
            g.best_score = g.score
        if g.elapsed < g.best_time:
            g.best_time = g.elapsed
        sfx("win", 0.9)
        if challenge_mode():
            challenge_submit(g.score, fmt_time(g.elapsed) + "s")
    else:
        prog = clamp((7.1 - g.pz) / 16.0, 0.0, 1.0)
        g.score = int(prog * 400.0)
        sfx("fail", 0.85)
        if challenge_mode():
            challenge_submit(g.score, "TIME UP")


def get_cam_tuple():
    shx = (rnd(2.0) - 1.0) * g.shake * 0.22 if g.shake > 0.01 else 0.0
    shy = (rnd(2.0) - 1.0) * g.shake * 0.16 if g.shake > 0.01 else 0.0
    return (
        g.cam_x + shx,
        11.6 + shy,
        g.cam_z + 7.2,
        g.cam_x * 0.85,
        0.35,
        g.cam_z - 0.8,
        50.0,
    )


def apply_shove(f, ix, iz, spin=120.0):
    inv_m = 1.0 / max(0.5, f.mass)
    f.vx += ix * inv_m
    f.vz += iz * inv_m
    f.vry += spin * inv_m * (1.0 if rnd(1.0) > 0.5 else -1.0)
    f.vtilt_x += clamp(iz * 4.0 * inv_m, -28.0, 28.0)
    f.vtilt_z -= clamp(ix * 4.0 * inv_m, -28.0, 28.0)
    f.shoved = True


def shove_nearby():
    fx = math.sin(math.radians(g.face))
    fz = -math.cos(math.radians(g.face))
    hit_any = False
    for f in g.furn:
        dx = f.x - g.px
        dz = f.z - g.pz
        dist = math.sqrt(dx * dx + dz * dz)
        reach = f.rad + 1.85
        if dist < reach:
            if dist < 0.01:
                nx, nz = fx, fz
            else:
                nx, nz = dx / dist, dz / dist
            # Blend radial direction with player facing for juicy forward shoves
            px_dir = nx * 0.65 + fx * 0.35
            pz_dir = nz * 0.65 + fz * 0.35
            pl = math.sqrt(px_dir * px_dir + pz_dir * pz_dir)
            if pl > 0.01:
                px_dir /= pl
                pz_dir /= pl
            power = 19.5
            apply_shove(f, px_dir * power, pz_dir * power, 210.0)
            add_dust(f.x, 0.2, f.z, 0xf2e8d4, 5)
            hit_any = True
    g.shove_anim = 0.24
    g.shove_cd = 0.20
    if hit_any:
        g.shoves += 1
        g.shake = max(g.shake, 0.28)
        sfx("shove", 0.85)
    else:
        sfx("grab", 0.35)


def pick_furniture_at(wx, wz):
    best_i = -1
    best_d = 1e9
    for i, f in enumerate(g.furn):
        dx = wx - f.x
        dz = wz - f.z
        dist = math.sqrt(dx * dx + dz * dz)
        if dist <= f.rad + 0.55 and dist < best_d:
            best_d = dist
            best_i = i
    return best_i


def update_physics(d):
    # 1. Player movement
    mx = (1.0 if (btn(1) or key("d") or key("right")) else 0.0) - (1.0 if (btn(0) or key("a") or key("left")) else 0.0)
    mz = (1.0 if (btn(3) or key("s") or key("down")) else 0.0) - (1.0 if (btn(2) or key("w") or key("up")) else 0.0)
    ml = math.sqrt(mx * mx + mz * mz)
    if ml > 0.01:
        mx /= ml
        mz /= ml
        g.face = math.degrees(math.atan2(mx, -mz))
        g.walk_t += d * 11.0
    spd = 5.4 if g.grab_mode != "key" else 3.8
    g.pvx = lerp(g.pvx, mx * spd, min(1.0, d * 14.0))
    g.pvz = lerp(g.pvz, mz * spd, min(1.0, d * 14.0))
    g.px += g.pvx * d
    g.pz += g.pvz * d

    # Clamp player to house bounds & interior walls
    pr = 0.42
    g.px = clamp(g.px, ROOM_X0 + pr, ROOM_X1 - pr)
    g.pz = clamp(g.pz, ROOM_Z0 + pr, ROOM_Z1 - pr)
    for x0, x1, z0, z1 in WALLS:
        g.px, g.pz, _, _ = resolve_circle_aabb(g.px, g.pz, pr, x0, x1, z0, z1)
    g.py = stair_y(g.pz)

    # 2. Active grab forces (mouse drag or Space-hold pull)
    basis = cam_basis(get_cam_tuple())
    wpt = screen_to_floor(basis, mouse_x(), mouse_y(), 0.55)
    if wpt is not None:
        g.hover_idx = pick_furniture_at(wpt[0], wpt[1])
    else:
        g.hover_idx = -1

    # Mouse click/drag furniture
    if mouse_btnp(0) and g.hover_idx >= 0 and wpt is not None:
        g.grab_idx = g.hover_idx
        g.grab_mode = "mouse"
        g.last_wx, g.last_wz = wpt[0], wpt[1]
        sfx("grab", 0.72)
        # Also give a tiny immediate pop so quick clicks feel snappy!
        f = g.furn[g.grab_idx]
        dx = f.x - g.px
        dz = f.z - g.pz
        dl = max(0.1, math.sqrt(dx * dx + dz * dz))
        apply_shove(f, (dx / dl) * 5.5, (dz / dl) * 5.5, 90.0)
        g.shoves += 1

    if g.grab_mode == "mouse":
        if mouse_btn(0) and g.grab_idx >= 0 and wpt is not None:
            f = g.furn[g.grab_idx]
            wx = clamp(wpt[0], ROOM_X0 + f.rad, ROOM_X1 - f.rad)
            wz = clamp(wpt[1], -5.9, ROOM_Z1 - f.rad)
            dx = wx - f.x
            dz = wz - f.z
            pull = 28.0 / max(0.7, f.mass * 0.65)
            f.vx += dx * pull * d
            f.vz += dz * pull * d
            # Add playful spin based on drag motion
            mvx = (wx - g.last_wx) / max(0.008, d)
            mvz = (wz - g.last_wz) / max(0.008, d)
            f.vry += clamp((mvx * 2.2 - mvz * 1.4), -220.0, 220.0) * d * 2.5
            f.vtilt_x += clamp(dz * 8.0, -20.0, 20.0) * d
            f.vtilt_z -= clamp(dx * 8.0, -20.0, 20.0) * d
            g.last_wx, g.last_wz = wx, wz
            if math.sqrt(f.vx * f.vx + f.vz * f.vz) > 4.5 and rnd(1.0) < 0.35:
                add_dust(f.x, 0.15, f.z, 0xe8dec8, 1)
        else:
            g.grab_idx = -1
            g.grab_mode = ""

    # Space shove (tap) & optional pull (hold if right beside furniture)
    if (btnp(4) or keyp("space") or keyp("e")) and g.shove_cd <= 0.0:
        shove_nearby()

    # 3. Integrate furniture velocities & goofy wobble springs
    for f in g.furn:
        f.x += f.vx * d
        f.z += f.vz * d
        f.ry = (f.ry + f.vry * d) % 360.0

        # Floor friction & angular damping
        damp = max(0.0, 1.0 - f.drag * d)
        f.vx *= damp
        f.vz *= damp
        f.vry *= max(0.0, 1.0 - 3.6 * d)

        # Goofy wobble spring (extra dramatic on lamps & tall shelves!)
        k_spring = 26.0 if f.kind == "lamp" else 38.0
        f.vtilt_x += (-f.tilt_x * k_spring - f.vtilt_x * 4.5) * d
        f.vtilt_z += (-f.tilt_z * k_spring - f.vtilt_z * 4.5) * d
        f.tilt_x = clamp(f.tilt_x + f.vtilt_x * d, -28.0, 28.0)
        f.tilt_z = clamp(f.tilt_z + f.vtilt_z * d, -28.0, 28.0)

        # Keep furniture inside main rooms (not jamming onto the stairs)
        hit_wall = False
        if f.x < ROOM_X0 + f.rad:
            f.x = ROOM_X0 + f.rad
            f.vx = abs(f.vx) * f.bounce
            hit_wall = True
        elif f.x > ROOM_X1 - f.rad:
            f.x = ROOM_X1 - f.rad
            f.vx = -abs(f.vx) * f.bounce
            hit_wall = True
        if f.z > ROOM_Z1 - f.rad:
            f.z = ROOM_Z1 - f.rad
            f.vz = -abs(f.vz) * f.bounce
            hit_wall = True
        elif f.z < -6.15 + f.rad * 0.45:
            f.z = -6.15 + f.rad * 0.45
            f.vz = abs(f.vz) * f.bounce
            hit_wall = True

        for x0, x1, z0, z1 in WALLS:
            nx, nz, hx, hz = resolve_circle_aabb(f.x, f.z, f.rad, x0, x1, z0, z1)
            if hx:
                f.x = nx
                f.vx = -f.vx * f.bounce
                hit_wall = True
            if hz:
                f.z = nz
                f.vz = -f.vz * f.bounce
                hit_wall = True

        if hit_wall and g.bump_cd <= 0.0 and (abs(f.vx) + abs(f.vz)) > 1.8:
            sfx("bump", 0.55)
            g.bump_cd = 0.09
            add_dust(f.x, 0.2, f.z, 0xe8dec8, 2)

    # 4. Furniture-to-furniture elastic collisions (2 passes for crispness)
    n_f = len(g.furn)
    for _pass in range(2):
        for i in range(n_f):
            a = g.furn[i]
            for j in range(i + 1, n_f):
                b = g.furn[j]
                dx = b.x - a.x
                dz = b.z - a.z
                min_d = a.rad + b.rad
                d2 = dx * dx + dz * dz
                if d2 < min_d * min_d:
                    dist = math.sqrt(d2) if d2 > 1e-6 else 0.01
                    nx = dx / dist
                    nz = dz / dist
                    ov = min_d - dist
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
                        rest = min(a.bounce, b.bounce) + 0.15
                        imp = -(1.0 + rest) * vn / tot
                        a.vx -= imp * inv_a * nx
                        a.vz -= imp * inv_a * nz
                        b.vx += imp * inv_b * nx
                        b.vz += imp * inv_b * nz
                        a.vry += clamp(imp * 22.0, -140.0, 140.0)
                        b.vry -= clamp(imp * 22.0, -140.0, 140.0)
                        if abs(vn) > 2.4 and g.bump_cd <= 0.0:
                            sfx("bump", 0.65)
                            g.bump_cd = 0.08
                            add_dust((a.x + b.x) * 0.5, 0.25, (a.z + b.z) * 0.5, 0xf2e6d0, 3)

    # 5. Player-to-furniture push & separation
    for f in g.furn:
        dx = f.x - g.px
        dz = f.z - g.pz
        min_d = pr + f.rad
        d2 = dx * dx + dz * dz
        if d2 < min_d * min_d:
            dist = math.sqrt(d2) if d2 > 1e-6 else 0.01
            nx = dx / dist
            nz = dz / dist
            ov = min_d - dist
            # Light furniture yields easily; heavy couches resist walking until shoved/dragged!
            f_share = clamp(0.65 / f.mass, 0.14, 0.62)
            p_share = 1.0 - f_share
            g.px -= nx * ov * p_share
            g.pz -= nz * ov * p_share
            f.x += nx * ov * f_share
            f.z += nz * ov * f_share
            push_v = (4.2 / f.mass)
            f.vx += nx * push_v * d * 12.0
            f.vz += nz * push_v * d * 12.0
            f.vtilt_x += nz * 6.0 * d
            f.vtilt_z -= nx * 6.0 * d

    # Re-clamp player after furniture push
    g.px = clamp(g.px, ROOM_X0 + pr, ROOM_X1 - pr)
    g.pz = clamp(g.pz, ROOM_Z0 + pr, ROOM_Z1 - pr)
    for x0, x1, z0, z1 in WALLS:
        g.px, g.pz, _, _ = resolve_circle_aabb(g.px, g.pz, pr, x0, x1, z0, z1)
    g.py = stair_y(g.pz)

    # Smooth camera tracking
    target_cx = clamp(g.px * 0.42, -2.4, 2.4)
    target_cz = clamp(g.pz - 0.8, -7.2, 4.8)
    g.cam_x = lerp(g.cam_x, target_cx, min(1.0, d * 6.0))
    g.cam_z = lerp(g.cam_z, target_cz, min(1.0, d * 6.0))


def _update():
    d = min(dt(), 0.05)
    g.shake = max(0.0, g.shake - d * 2.5)
    g.shove_anim = max(0.0, g.shove_anim - d)
    g.shove_cd = max(0.0, g.shove_cd - d)
    g.bump_cd = max(0.0, g.bump_cd - d)

    # Update dust puffs & popups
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
        p[4] += d
        p[2] -= d * 22.0
        if p[4] < p[5]:
            alive_p.append(p)
    g.popups = alive_p

    if g.state == "title":
        # Gentle idle pan on title screen
        g.cam_z = 2.0 + math.sin(t() * 0.55) * 3.5
        if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
            start_game()
        return

    if g.state == "over":
        if not challenge_mode() and t() - g.over_t > 0.5:
            if btnp(4) or keyp("enter") or keyp("space") or keyp("r") or mouse_btnp(0):
                start_game()
        return

    if not challenge_mode() and keyp("r"):
        start_game()
        return

    g.elapsed += d
    if g.elapsed >= TIME_LIMIT:
        g.elapsed = TIME_LIMIT
        finish_run(False)
        return

    update_physics(d)

    # Win condition: reach the glowing Attic Ladder on the upstairs landing!
    if g.pz <= -8.75 and abs(g.px) <= 1.55:
        finish_run(True)


# ============================================================================
# 3D HOUSE & FURNITURE RENDERING
# ============================================================================

def draw_house():
    cls(0x1b2232)
    fog(0x1b2232, 18.0, 42.0)
    light(-0.35, -1.0, -0.45, 0.54)

    # Main warm oak hardwood floor
    plane(0.0, 0.0, 1.0, 12.2, 15.2, 0xb88450, tex=False)
    # Subtle wood floor plank strips
    for fx in (-4.8, -3.2, -1.6, 0.0, 1.6, 3.2, 4.8):
        cube(fx, 0.01, 1.0, 0.05, 0.02, 14.8, 0x9c6c3c)

    # Cozy woven living room rug & den runner rug
    cube(0.0, 0.03, 3.8, 6.4, 0.04, 4.4, 0x7e303c)
    cube(0.0, 0.04, 3.8, 5.6, 0.04, 3.6, 0xd4a45a)
    cube(0.0, 0.05, 3.8, 4.9, 0.04, 2.9, 0x8f3a46)

    cube(0.0, 0.03, -3.2, 4.2, 0.04, 4.6, 0x2c566e)
    cube(0.0, 0.04, -3.2, 3.5, 0.04, 3.9, 0x4b8098)

    # Entry doormat at south door
    cube(0.0, 0.04, 7.6, 2.4, 0.05, 1.1, 0x6b4828)

    # Outer perimeter walls (warm cream plaster with baseboard trim)
    # Left & right walls
    cube(-6.0, 1.2, -1.0, 0.4, 2.4, 19.6, 0xdccbb4)
    cube(6.0, 1.2, -1.0, 0.4, 2.4, 19.6, 0xdccbb4)
    # North wall behind attic landing
    cube(0.0, 1.5, -10.55, 12.4, 3.0, 0.4, 0xcab89e)
    # South low wall (kept short so camera never clips!)
    cube(0.0, 0.45, 8.45, 12.4, 0.9, 0.4, 0xba9f82)

    # Interior Living Room / Den divider walls with brass doorframe posts
    cube(-4.08, 1.15, 0.0, 3.85, 2.3, 0.65, 0xd2be9e)
    cube(4.08, 1.15, 0.0, 3.85, 2.3, 0.65, 0xd2be9e)
    cube(-2.12, 1.2, 0.0, 0.16, 2.4, 0.76, 0x7a4e2c)
    cube(2.12, 1.2, 0.0, 0.16, 2.4, 0.76, 0x7a4e2c)

    # Stairwell side walls
    cube(-4.15, 1.35, -8.45, 3.8, 2.7, 4.2, 0xcab596)
    cube(4.15, 1.35, -8.45, 3.8, 2.7, 4.2, 0xcab596)

    # Wooden Staircase (5 risers from z=-6.35 to z=-8.35)
    for s in range(5):
        sz = -6.55 - s * 0.40
        sh = 0.25 * (s + 1)
        col = 0xa87442 if (s % 2 == 0) else 0x9c6838
        cube(0.0, sh * 0.5, sz, 4.4, sh, 0.42, col)
    # Upstairs Landing Platform
    cube(0.0, 0.625, -9.4, 4.4, 1.25, 2.2, 0xb88652)

    # Glowing Golden Attic Hatch & Pull-Down Wooden Ladder!
    pulse = 0.5 + 0.5 * math.sin(t() * 5.0)
    glow_col = 0xffe878 if pulse > 0.5 else 0xffcc42
    # Glowing landing zone mat under ladder
    cube(0.0, 1.28, -9.45, 2.4, 0.06, 1.6, glow_col)
    # Overhead attic hatch frame
    cube(0.0, 3.7, -9.75, 2.3, 0.18, 1.4, 0x6b4222)
    cube(0.0, 3.62, -9.75, 1.9, 0.08, 1.0, 0xfff2a8)
    # Slanted wooden pull-down ladder rails + 6 rungs
    cube(-0.55, 2.45, -9.55, 0.12, 2.6, 0.14, 0xc9924c, rx=-14)
    cube(0.55, 2.45, -9.55, 0.12, 2.6, 0.14, 0xc9924c, rx=-14)
    for r_i in range(6):
        ry_p = 1.45 + r_i * 0.38
        rz_p = -9.28 - r_i * 0.095
        cube(0.0, ry_p, rz_p, 1.05, 0.09, 0.12, 0xe8b86a)


def draw_furniture_item(f, is_hi):
    x, z, ry = f.x, f.z, f.ry
    tx, tz = f.tilt_x, f.tilt_z
    rad_ry = math.radians(ry)
    c_ry = math.cos(rad_ry)
    s_ry = math.sin(rad_ry)

    def loc(lx, ly, lz):
        wx = x + lx * c_ry + lz * s_ry
        wz = z - lx * s_ry + lz * c_ry
        return (wx, ly, wz)

    if is_hi:
        cyl(x, 0.04, z, f.rad + 0.14, 0.04, 0xffe058)

    if f.kind == "couch":
        # 3-seat goofy sofa with chunky back, seat cushions, and armrests
        cube(x, 0.34, z, 2.3, 0.44, 1.05, f.col, rx=tx, ry=ry, rz=tz)
        bx, by, bz = loc(0.0, 0.72, -0.36)
        cube(bx, by, bz, 2.3, 0.62, 0.32, f.col, rx=tx, ry=ry, rz=tz)
        for side in (-1.04, 1.04):
            ax, ay, az = loc(side, 0.56, 0.04)
            cube(ax, ay, az, 0.28, 0.54, 1.05, 0x8e2c3a if f.col == 0xb83c4c else 0x226068, rx=tx, ry=ry, rz=tz)
        # Toss pillows
        px1, py1, pz1 = loc(-0.65, 0.66, -0.05)
        cube(px1, py1, pz1, 0.42, 0.34, 0.24, 0xffd25a, rx=tx, ry=ry + 18, rz=tz)
        px2, py2, pz2 = loc(0.65, 0.66, -0.05)
        cube(px2, py2, pz2, 0.42, 0.34, 0.24, 0xf2e4cc, rx=tx, ry=ry - 14, rz=tz)

    elif f.kind == "table":
        # Wooden coffee/dining table with 4 legs + little ceramic mug on top
        cube(x, 0.66, z, 1.75, 0.14, 1.15, f.col, rx=tx, ry=ry, rz=tz)
        for lx in (-0.72, 0.72):
            for lz in (-0.44, 0.44):
                px, py, pz = loc(lx, 0.32, lz)
                cube(px, py, pz, 0.14, 0.64, 0.14, 0x6a3e20, ry=ry)
        mx, my, mz = loc(0.32, 0.73, 0.12)
        cyl(mx, my, mz, 0.13, 0.24, 0x58c4e8)

    elif f.kind == "armchair":
        cube(x, 0.36, z, 1.35, 0.44, 1.18, f.col, rx=tx, ry=ry, rz=tz)
        bx, by, bz = loc(0.0, 0.76, -0.42)
        cube(bx, by, bz, 1.35, 0.66, 0.32, f.col, rx=tx, ry=ry, rz=tz)
        for side in (-0.56, 0.56):
            ax, ay, az = loc(side, 0.58, 0.02)
            cube(ax, ay, az, 0.26, 0.52, 1.15, 0xa87c24 if f.col == 0xd8a63c else 0x36723e, rx=tx, ry=ry, rz=tz)

    elif f.kind == "lamp":
        # Tall brass floor lamp that leans hilariously with tilt_x / tilt_z!
        cyl(x, 0.0, z, 0.36, 0.10, 0x7c5a28)
        lean_x = math.sin(math.radians(tz)) * 0.9
        lean_z = math.sin(math.radians(tx)) * 0.9
        cube(x - lean_x * 0.45, 0.92, z + lean_z * 0.45, 0.10, 1.65, 0.10, 0xd8b24c, rx=tx, ry=ry, rz=tz)
        # Lampshade
        cube(x - lean_x * 0.95, 1.72, z + lean_z * 0.95, 0.68, 0.52, 0.68, f.col, rx=tx, ry=ry, rz=tz)
        sphere(x - lean_x * 0.95, 1.68, z + lean_z * 0.95, 0.22, 0xfff8cc)

    elif f.kind == "ottoman":
        cyl(x, 0.06, z, 0.52, 0.44, f.col)
        cyl(x, 0.48, z, 0.48, 0.12, 0xffe4b8)

    elif f.kind == "bookshelf":
        cube(x, 0.95, z, 1.85, 1.85, 0.65, f.col, rx=tx, ry=ry, rz=tz)
        # Colorful book rows on front face
        for shelf_y, bcol in ((0.45, 0xe84c4c), (0.95, 0x4ca8e8), (1.45, 0x62d26e)):
            bx, by, bz = loc(0.0, shelf_y, 0.28)
            cube(bx, by, bz, 1.52, 0.28, 0.16, bcol, rx=tx, ry=ry, rz=tz)

    else:  # moving box
        cube(x, 0.48, z, 1.0, 0.95, 1.0, f.col, rx=tx, ry=ry, rz=tz)
        cube(x, 0.97, z, 1.02, 0.04, 0.20, 0x8a6438, rx=tx, ry=ry, rz=tz)


def draw_player():
    x, y, z = g.px, g.py, g.pz
    bob = abs(math.sin(g.walk_t)) * 0.10 if (abs(g.pvx) + abs(g.pvz)) > 0.3 else 0.0
    rad = math.radians(g.face)
    fx = math.sin(rad)
    fz = -math.cos(rad)
    rx = math.cos(rad)
    rz = math.sin(rad)

    # Shadow disc
    cyl(x, y + 0.03, z, 0.38, 0.03, 0x3b2a1c)
    # Legs
    leg_s = math.sin(g.walk_t) * 0.14 if (abs(g.pvx) + abs(g.pvz)) > 0.3 else 0.0
    cube(x - rx * 0.14 + fx * leg_s, y + 0.28, z - rz * 0.14 + fz * leg_s, 0.18, 0.54, 0.20, 0x2c4268, ry=g.face)
    cube(x + rx * 0.14 - fx * leg_s, y + 0.28, z + rz * 0.14 - fz * leg_s, 0.18, 0.54, 0.20, 0x2c4268, ry=g.face)
    # Torso
    cube(x, y + 0.80 + bob, z, 0.52, 0.62, 0.32, 0x3898e8, ry=g.face)
    # Head + hair cap
    sphere(x, y + 1.32 + bob, z, 0.26, 0xffd2a8)
    cube(x - fx * 0.05, y + 1.48 + bob, z - fz * 0.05, 0.44, 0.18, 0.42, 0x5c381c, ry=g.face)
    # Arms (reach forward dramatically during shove!)
    reach = 0.45 if g.shove_anim > 0.0 else 0.16
    for side in (-0.34, 0.34):
        ax = x + rx * side + fx * reach
        az = z + rz * side + fz * reach
        cube(ax, y + 0.86 + bob, az, 0.16, 0.18, 0.42 if g.shove_anim > 0.0 else 0.26, 0xffd2a8, ry=g.face)


def draw_hud():
    now = t()
    basis = cam_basis(get_cam_tuple())

    # Draw tether line / drag cursor when grabbing with mouse
    if g.state == "play" and g.grab_mode == "mouse" and g.grab_idx >= 0:
        f = g.furn[g.grab_idx]
        p = project_pt(basis, f.x, 0.6, f.z)
        if p is not None:
            sx, sy = int(p[0]), int(p[1])
            mx, my = int(mouse_x()), int(mouse_y())
            # Dotted tether line between furniture and cursor
            steps = 8
            for i in range(steps + 1):
                u = i / float(steps)
                lx = int(sx + (mx - sx) * u)
                ly = int(sy + (my - sy) * u)
                rect(lx - 1, ly - 1, 3, 3, 0xffe058)

    # Attic Ladder floating 2D beacon indicator
    if g.state == "play":
        ap = project_pt(basis, 0.0, 2.8, -9.5)
        if ap is not None and ap[1] > 24:
            ax = clamp(int(ap[0]), 28, 292)
            ay = clamp(int(ap[1]) - 10, 24, 210)
            bob = int(math.sin(now * 6.0) * 3.0)
            shadow_text("ATTIC!", ax - 20, ay + bob, 0xffe058, small=True)
        else:
            # Ladder still north off-screen -> show top arrow!
            bob = int(math.sin(now * 6.0) * 2.0)
            rect(112, 23 + bob, 96, 11, 0xb8101828)
            center_text("^ ATTIC LADDER ^", 26 + bob, 0xffe058, small=True)

    # Top HUD bar
    rect(0, 0, 320, 20, 0xcc0c1220)
    rect(0, 19, 320, 1, 0x304868)
    shadow_text("ATTIC PATH", 8, 4, 0x46c8ff)

    rem = max(0.0, TIME_LIMIT - g.elapsed)
    t_col = 0xff4858 if rem <= 8.0 else 0xffffff
    center_text("TIME " + fmt_time(g.elapsed) + "s", 4, t_col)

    sh_str = "SHOVES:" + str(g.shoves)
    shadow_text(sh_str, 312 - len(sh_str) * 7, 4, 0xffe058)

    frac = clamp(rem / TIME_LIMIT, 0.0, 1.0)
    rect(0, 18, int(320 * frac), 2, 0xff4858 if rem <= 8.0 else 0x62f29c)

    # Subtle bottom controls strip during gameplay
    if g.state == "play":
        rect(0, 226, 320, 14, 0xa80b101c)
        center_text("WASD:RUN   SPACE:SHOVE   CLICK+DRAG:FLING FURNITURE", 230, 0xc8daf0, small=True)

    # Title Overlay
    if g.state == "title":
        rect(0, 0, 320, 240, 0x90080e18)
        rect(24, 34, 272, 166, 0xe8101828)
        rect(24, 34, 272, 3, 0xffe058)
        rect(24, 198, 272, 2, 0x304868)
        center_text("HOUSE GAUNTLET - STAGE 2", 44, 0x46c8ff, small=True)
        center_text("ATTIC PATH", 58, 0xffe058)
        center_text("SHOVE COUCHES, TABLES & LAMPS ASIDE", 84, 0xffffff, small=True)
        center_text("AND RUN UPSTAIRS TO THE ATTIC LADDER!", 96, 0xc8daf0, small=True)
        rect(38, 112, 244, 38, 0x18253a)
        center_text("WASD / ARROWS : RUN", 118, 0x9ec8e8, small=True)
        center_text("SPACE : SHOVE NEARBY FURNITURE", 128, 0x9ec8e8, small=True)
        center_text("CLICK & DRAG : FLING ANY FURNITURE", 138, 0x9ec8e8, small=True)
        pulse = (int(now * 3.0) % 2) == 0
        center_text("CLICK OR SPACE TO START", 164, 0x62f29c if pulse else 0x3ac272)
        if g.best_score > 0:
            center_text("BEST: " + str(g.best_score) + " (" + fmt_time(g.best_time) + "s)", 184, 0xffe058, small=True)

    # Game Over / Win Overlay
    elif g.state == "over":
        rect(0, 0, 320, 240, 0xb0080d16)
        rect(36, 36, 248, 162, 0xec101828)
        rect(36, 36, 248, 3, 0x62f29c if g.won else 0xff5a66)
        rect(36, 196, 248, 2, 0x304868)
        center_text("REACHED THE ATTIC!" if g.won else "STUCK IN CLUTTER!", 48, 0x62f29c if g.won else 0xff5a66)
        center_text("SCORE: " + str(g.score), 76, 0xffe058)
        center_text("TIME: " + fmt_time(g.elapsed) + "s", 98, 0xffffff)
        center_text("FURNITURE SHOVED: " + str(g.shoves), 116, 0x46c8ff)
        if not challenge_mode():
            pulse = (int(now * 3.0) % 2) == 0
            center_text("CLICK OR SPACE TO PLAY AGAIN", 162, 0x62f29c if pulse else 0x3ac272)


def _draw():
    cx, cy, cz, tx, ty, tz, fov = get_cam_tuple()
    cam(cx, cy, cz, tx, ty, tz, fov)
    draw_house()
    for i, f in enumerate(g.furn):
        is_hi = (g.state == "play") and (i == g.grab_idx or (g.grab_idx < 0 and i == g.hover_idx))
        draw_furniture_item(f, is_hi)
    draw_player()
    for pt in g.dust:
        s = max(0.05, 0.22 * (1.0 - pt[6] / pt[7]))
        cube(pt[0], pt[1], pt[2], s, s, s, pt[8])
    draw_hud()
