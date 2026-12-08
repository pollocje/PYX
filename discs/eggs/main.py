# EGGS
import math


class Obj:
    pass


g = Obj()
g.best = 0

PAN_BASE_Y = 0.74
PLATE_X = 2.08
PLATE_Z = 0.14

CAM_X = 0.36
CAM_Y = 3.95
CAM_Z = 3.25
TGT_X = 0.36
TGT_Y = 0.34
TGT_Z = -0.10
CAM_FOV = 48.0


def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def lerp(a, b, k):
    return a + (b - a) * clamp(k, 0.0, 1.0)


def smoothstep(x):
    x = clamp(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def hypot(a, b):
    return math.sqrt(a * a + b * b)


def mix_hex(c1, c2, k):
    k = clamp(k, 0.0, 1.0)
    r1 = (c1 >> 16) & 255
    g1 = (c1 >> 8) & 255
    b1 = c1 & 255
    r2 = (c2 >> 16) & 255
    g2 = (c2 >> 8) & 255
    b2 = c2 & 255
    r = int(r1 + (r2 - r1) * k)
    gr = int(g1 + (g2 - g1) * k)
    b = int(b1 + (b2 - b1) * k)
    return (r << 16) | (gr << 8) | b


def ctext(s, y, col, small=False):
    cw = 4 if small else 7
    x = int(160 - len(s) * cw * 0.5)
    text(s, x + 1, y + 1, 0x0a0c12, small=small)
    text(s, x, y, col, small=small)


def otext(s, x, y, col, small=False):
    text(s, x + 1, y + 1, 0x0a0c12, small=small)
    text(s, x, y, col, small=small)


# ---------- Exact 3D Camera & Pan Basis Math ----------

def _norm3(x, y, z):
    l = math.sqrt(x * x + y * y + z * z)
    if l < 1e-6:
        return 0.0, 0.0, -1.0
    return x / l, y / l, z / l


def _cross3(ax, ay, az, bx, by, bz):
    return ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx


def get_cam_axes():
    fx, fy, fz = _norm3(TGT_X - CAM_X, TGT_Y - CAM_Y, TGT_Z - CAM_Z)
    rx, ry, rz = _cross3(fx, fy, fz, 0.0, 1.0, 0.0)
    rx, ry, rz = _norm3(rx, ry, rz)
    ux, uy, uz = _cross3(rx, ry, rz, fx, fy, fz)
    return (fx, fy, fz), (rx, ry, rz), (ux, uy, uz)


def world_to_screen(wx, wy, wz):
    F, R, U = get_cam_axes()
    dx = wx - CAM_X
    dy = wy - CAM_Y
    dz = wz - CAM_Z
    cx = dx * R[0] + dy * R[1] + dz * R[2]
    cy = dx * U[0] + dy * U[1] + dz * U[2]
    cz = dx * F[0] + dy * F[1] + dz * F[2]
    if cz <= 0.1:
        return None
    th = math.tan(math.radians(CAM_FOV * 0.5))
    aspect = 320.0 / 240.0
    ndc_x = cx / (cz * th * aspect)
    ndc_y = cy / (cz * th)
    return int((ndc_x + 1.0) * 160.0), int((1.0 - ndc_y) * 120.0)


def make_pan_basis(rx_deg, rz_deg):
    ax = math.radians(rx_deg)
    az = math.radians(rz_deg)
    cx = math.cos(-ax)
    sx = math.sin(-ax)
    cz = math.cos(-az)
    sz = math.sin(-az)
    return (
        (cz, -sz * cx, sz * sx),
        (sz, cz * cx, -cz * sx),
        (0.0, sx, cx),
    )


def pan_to_world(px, py, pz, basis, lx, ly, lz):
    X, Y, Z = basis
    return (
        px + X[0] * lx + Y[0] * ly + Z[0] * lz,
        py + X[1] * lx + Y[1] * ly + Z[1] * lz,
        pz + X[2] * lx + Y[2] * ly + Z[2] * lz,
    )


def world_to_pan_xyz(px, py, pz, basis, wx, wy, wz):
    dx = wx - px
    dy = wy - py
    dz = wz - pz
    X, Y, Z = basis
    lx = dx * X[0] + dy * X[1] + dz * X[2]
    ly = dx * Y[0] + dy * Y[1] + dz * Y[2]
    lz = dx * Z[0] + dy * Z[1] + dz * Z[2]
    return lx, ly, lz


def world_xz_on_pan(pan, basis, wx, wz):
    # Exact inverse of pan_to_world(..., lx, 0, lz) for world (wx, wz) since Z[0] == 0
    X, _, Z = basis
    lx = (wx - pan.x) / X[0]
    lz = ((wz - pan.z) - X[2] * lx) / Z[2]
    surf_y = pan.y + X[1] * lx + Z[1] * lz
    return lx, surf_y, lz


def mouse_to_world_target(mx, my, pan, basis):
    F, R, U = get_cam_axes()
    th = math.tan(math.radians(CAM_FOV * 0.5))
    aspect = 320.0 / 240.0
    ndc_x = mx / 160.0 - 1.0
    ndc_y = 1.0 - my / 120.0
    dx = F[0] + R[0] * (ndc_x * th * aspect) + U[0] * (ndc_y * th)
    dy = F[1] + R[1] * (ndc_x * th * aspect) + U[1] * (ndc_y * th)
    dz = F[2] + R[2] * (ndc_x * th * aspect) + U[2] * (ndc_y * th)
    dx, dy, dz = _norm3(dx, dy, dz)

    # Intersect ray with tilted pan plane
    N = basis[1]
    denom = dx * N[0] + dy * N[1] + dz * N[2]
    if abs(denom) > 0.01:
        num = (pan.x - CAM_X) * N[0] + (pan.y - CAM_Y) * N[1] + (pan.z - CAM_Z) * N[2]
        t_pan = num / denom
    else:
        t_pan = 4.0
    pwx = CAM_X + dx * t_pan
    pwy = CAM_Y + dy * t_pan
    pwz = CAM_Z + dz * t_pan
    plx, _, plz = world_to_pan_xyz(pan.x, pan.y, pan.z, basis, pwx, pwy, pwz)
    r_pan = hypot(plx, plz)

    # Intersect ray with plate/table plane y = 0.16
    t_tbl = (0.16 - CAM_Y) / min(dy, -0.05)
    twx = CAM_X + dx * t_tbl
    twz = CAM_Z + dz * t_tbl

    # Smooth transition between pan plane and table/plate plane so there is zero rim snap
    blend = smoothstep((r_pan - pan.inner_r * 1.12) / 0.65)
    wx = clamp(lerp(pwx, twx, blend), -1.85, 2.75)
    wz = clamp(lerp(pwz, twz, blend), -1.55, 1.55)
    return wx, wz


def pan_rot_y_euler(basis, yaw_deg):
    ay = math.radians(-yaw_deg)
    cy = math.cos(-ay)
    sy = math.sin(-ay)
    X, Y, Z = basis
    m0 = X[0] * cy + Z[0] * sy
    m4 = Y[0]
    m8 = -X[0] * sy + Z[0] * cy
    m9 = -X[1] * sy + Z[1] * cy
    m10 = -X[2] * sy + Z[2] * cy
    m8c = clamp(m8, -0.99995, 0.99995)
    ry = -math.degrees(math.asin(m8c))
    rx = -math.degrees(math.atan2(m9, m10))
    rz = -math.degrees(math.atan2(m4, m0))
    return rx, ry, rz


def pan_rot_xyz_euler(basis, lrx_deg, lry_deg, lrz_deg):
    ax = math.radians(lrx_deg)
    ay = math.radians(-lry_deg)
    az = math.radians(lrz_deg)
    cz, sz = math.cos(-az), math.sin(-az)
    cy, sy = math.cos(-ay), math.sin(-ay)
    cx, sx = math.cos(-ax), math.sin(-ax)
    L0 = (cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx)
    L1 = (sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx)
    L2 = (-sy, cy * sx, cy * cx)
    X, Y, Z = basis
    m0 = X[0] * L0[0] + Y[0] * L0[1] + Z[0] * L0[2]
    m4 = X[0] * L1[0] + Y[0] * L1[1] + Z[0] * L1[2]
    m8 = X[0] * L2[0] + Y[0] * L2[1] + Z[0] * L2[2]
    m9 = X[1] * L2[0] + Y[1] * L2[1] + Z[1] * L2[2]
    m10 = X[2] * L2[0] + Y[2] * L2[1] + Z[2] * L2[2]
    m8c = clamp(m8, -0.99995, 0.99995)
    ry = -math.degrees(math.asin(m8c))
    rx = -math.degrees(math.atan2(m9, m10))
    rz = -math.degrees(math.atan2(m4, m0))
    return rx, ry, rz


def step_pan_tilt(pan, dt_sec, demo):
    if demo:
        a = t() * 1.45
        target_rx = math.sin(a) * 11.0
        target_rz = math.cos(a) * 11.0
    else:
        in_x = (1.0 if btn(1) else 0.0) - (1.0 if btn(0) else 0.0)
        in_z = (1.0 if btn(3) else 0.0) - (1.0 if btn(2) else 0.0)
        target_rx = in_z * 26.0
        target_rz = -in_x * 26.0

    prev_vrx = pan.vrx
    prev_vrz = pan.vrz
    pan.vrx += ((target_rx - pan.rx) * 96.0 - pan.vrx * 13.5) * dt_sec
    pan.vrz += ((target_rz - pan.rz) * 96.0 - pan.vrz * 13.5) * dt_sec
    pan.rx = clamp(pan.rx + pan.vrx * dt_sec, -30.0, 30.0)
    pan.rz = clamp(pan.rz + pan.vrz * dt_sec, -30.0, 30.0)
    pan.arx = (pan.vrx - prev_vrx) / max(dt_sec, 0.001)
    pan.arz = (pan.vrz - prev_vrz) / max(dt_sec, 0.001)
    pan.x = -pan.rz * 0.011
    pan.z = pan.rx * 0.011
    pan.y = PAN_BASE_Y + (abs(pan.rx) + abs(pan.rz)) * 0.012

    basis = make_pan_basis(pan.rx, pan.rz)
    g_lx = -14.5 * basis[0][1] - pan.arz * 0.0018
    g_lz = -14.5 * basis[2][1] + pan.arx * 0.0018
    return basis, g_lx, g_lz


# ---------- Game State & Helpers ----------

ORDERS = ("FRIED", "OVER EASY", "SCRAMBLED")


def make_pan():
    p = Obj()
    p.x = 0.0
    p.y = PAN_BASE_Y
    p.z = 0.0
    p.rx = 0.0
    p.rz = 0.0
    p.vrx = 0.0
    p.vrz = 0.0
    p.arx = 0.0
    p.arz = 0.0
    p.radius = 1.32
    p.inner_r = 1.12
    p.rim_col = 0xb86634
    p.rim_tex = "copper"
    p.egg_stage = 0
    p.egg_anim_t = 0.0
    p.shell_halves = []
    p.eggs = []
    return p


def make_spatula():
    s = Obj()
    s.wx = 0.85
    s.wy = PAN_BASE_Y + 0.34
    s.wz = 0.45
    s.surf_y = PAN_BASE_Y
    s.slx = 0.85
    s.slz = 0.45
    s.in_pan = True
    s.over_plate = False
    s.vx = 0.0
    s.vz = 0.0
    s.speed = 0.0
    s.pressed = False
    s.holding = False
    s.touching = False
    s.drop_grace = 0.0
    return s


def make_egg(lx, lz, landed=True):
    e = Obj()
    e.lx = lx
    e.ly = 0.035 if landed else 0.68
    e.lz = lz
    e.vx = 0.0
    e.vz = 0.0
    e.wy = PAN_BASE_Y + 0.04
    e.wx = lx
    e.wz = lz
    e.wvx = 0.0
    e.wvy = 0.0
    e.wvz = 0.0
    e.landed = landed
    e.airborne = False
    e.on_spatula = False
    e.spread = 1.0 if landed else 0.0
    e.side_a = 0.40 if landed else 0.0
    e.side_b = 0.0
    e.flipped = False
    e.flip_rot = 0.0
    e.spin_target = 0.0
    e.yolk_broken = False
    e.scramble_prog = 0.0
    e.scramble_cook = 0.0
    e.ruined = False
    e.ruin_t = 0.0
    e.ruin_reason = ""
    e.cook = 0.0
    e.curds = []
    for i in range(9):
        ang = i * (2.0 * math.pi / 9.0) + rnd(0.35)
        rad = 0.10 + rnd(0.24)
        c = Obj()
        c.ox = math.cos(ang) * rad
        c.oz = math.sin(ang) * rad
        c.sz = 0.16 + rnd(0.11)
        c.yaw = rnd(180.0)
        e.curds.append(c)
    return e


def spawn_particles(wx, wy, wz, col, count, speed=1.2, life=0.45):
    for _ in range(count):
        pt = Obj()
        a = rnd(math.pi * 2.0)
        sp = (0.35 + rnd(0.65)) * speed
        pt.x = wx + (rnd(2.0) - 1.0) * 0.10
        pt.y = wy
        pt.z = wz + (rnd(2.0) - 1.0) * 0.10
        pt.vx = math.cos(a) * sp
        pt.vy = 0.55 + rnd(1.1)
        pt.vz = math.sin(a) * sp
        pt.col = col
        pt.life = life * (0.7 + rnd(0.6))
        pt.max_life = pt.life
        pt.sz = 0.032 + rnd(0.03)
        g.particles.append(pt)


def next_order():
    if g.orders_done == 0:
        idx = 0
    elif g.orders_done == 1:
        idx = 1
    elif g.orders_done == 2:
        idx = 2
    else:
        idx = int(rnd(len(ORDERS))) % len(ORDERS)
    g.order_type = ORDERS[idx]
    g.order_max_t = max(15.0, 26.0 - g.orders_done * 0.70)
    g.order_t = g.order_max_t
    g.pan.eggs = []
    g.pan.egg_stage = 0
    g.spatula.holding = False
    g.spatula.drop_grace = 0.0


def show_toast(msg, col=0xfff080, dur=1.4):
    g.toast = msg
    g.toast_col = col
    g.toast_t = dur


def trigger_strike(reason):
    sfx("fail")
    g.lives -= 1
    g.combo = 0
    g.shake_t = 0.28
    show_toast(reason, 0xff5448, 1.6)
    g.pan.eggs = []
    g.pan.egg_stage = 0
    g.spatula.holding = False
    g.spatula.drop_grace = 0.0
    if g.lives <= 0:
        detail = f"{g.orders_done} orders served ({reason})"
        end_run(g.score, detail)
    else:
        next_order()


def start_run():
    if challenge_mode():
        seed_rnd(challenge_seed())
    else:
        seed_rnd(int(t() * 1000) + 17)
    g.state = "play"
    g.submitted = False
    g.score = 0
    g.lives = 3
    g.orders_done = 0
    g.combo = 0
    g.timer = 0.0
    g.sizzle_cd = 0.0
    g.shake_t = 0.0
    g.toast = ""
    g.toast_t = 0.0
    g.served_flash_t = 0.0
    g.particles = []
    g.pan = make_pan()
    g.spatula = make_spatula()
    g.prev_lmb = mouse_btn(0)
    g.prev_rmb = mouse_btn(1)
    next_order()
    show_toast("PRESS SPACE OR E TO CRACK EGG!", 0xffe878, 2.2)


def end_run(score, detail):
    g.state = "over"
    g.score = int(score)
    if g.score > g.best:
        g.best = g.score
    if not g.submitted:
        g.submitted = True
        challenge_submit(g.score, detail)


def crack_egg():
    if len(g.pan.eggs) > 0 or g.pan.egg_stage != 0:
        return
    sfx("crack")
    g.pan.egg_stage = 1
    g.pan.egg_anim_t = t()
    g.pan.shell_halves = []
    for side in (-1.0, 1.0):
        sh = Obj()
        sh.lx = side * 0.14
        sh.ly = 0.72
        sh.lz = 0.04
        sh.vx = side * 1.45
        sh.vy = 1.65
        sh.vz = -0.35 + rnd(0.7)
        sh.rot = side * 25.0
        g.pan.shell_halves.append(sh)


def egg_setness(e):
    if g.order_type == "SCRAMBLED" and e.scramble_prog > 0.14:
        return e.scramble_cook
    return max(e.side_a, e.side_b)


def is_egg_ready():
    if len(g.pan.eggs) == 0:
        return False
    e = g.pan.eggs[0]
    if not e.landed or e.airborne or e.on_spatula or e.ruined:
        return False
    if g.order_type == "FRIED":
        return (not e.yolk_broken) and e.side_a >= 0.68 and e.side_a < 1.0 and e.side_b < 0.35
    if g.order_type == "OVER EASY":
        return (not e.yolk_broken) and e.side_a >= 0.60 and e.side_b >= 0.60 and e.side_a < 1.0 and e.side_b < 1.0
    return e.scramble_prog >= 0.80 and e.scramble_cook >= 0.70 and e.scramble_cook < 1.0


def egg_ready_for_plate(e):
    # Checks readiness regardless of airborne/on_spatula flag when landing on plate
    if not e.landed or e.ruined:
        return False
    if g.order_type == "FRIED":
        return (not e.yolk_broken) and e.side_a >= 0.68 and e.side_a < 1.0 and e.side_b < 0.35
    if g.order_type == "OVER EASY":
        return (not e.yolk_broken) and e.side_a >= 0.60 and e.side_b >= 0.60 and e.side_a < 1.0 and e.side_b < 1.0
    return e.scramble_prog >= 0.80 and e.scramble_cook >= 0.70 and e.scramble_cook < 1.0


def fail_plate_reason(e):
    if e.ruined:
        return e.ruin_reason or "RUINED EGG!"
    if g.order_type != "SCRAMBLED" and e.yolk_broken:
        return "YOLK BROKE!"
    if g.order_type == "FRIED":
        if e.side_b >= 0.35:
            return "FRIED IS 1 SIDE ONLY!"
        return "SIDE A UNDERCOOKED!"
    if g.order_type == "OVER EASY":
        if e.side_a < 0.60:
            return "SIDE A UNDERCOOKED!"
        return "FLIP & COOK SIDE B!"
    if e.scramble_prog < 0.80:
        return "NOT SCRAMBLED ENOUGH!"
    return "SCRAMBLE UNDERCOOKED!"


def attempt_serve(from_plate=False):
    if len(g.pan.eggs) == 0:
        show_toast("CRACK AN EGG FIRST (SPACE/E)!", 0xffd060, 1.2)
        return
    e = g.pan.eggs[0]
    if e.ruined:
        trigger_strike(e.ruin_reason or "RUINED EGG!")
        return
    ready = egg_ready_for_plate(e) if from_plate else is_egg_ready()
    if not ready:
        if from_plate:
            trigger_strike(fail_plate_reason(e))
        else:
            if e.on_spatula or e.airborne:
                show_toast("LAND EGG BEFORE SERVING!", 0xffd864, 1.0)
            else:
                show_toast(fail_plate_reason(e), 0xffd864, 1.1)
        return

    if g.order_type == "FRIED":
        sweet = 1.0 - abs(e.side_a - 0.82) * 3.0
    elif g.order_type == "OVER EASY":
        sweet = 1.0 - (abs(e.side_a - 0.78) + abs(e.side_b - 0.78)) * 1.8
    else:
        sweet = 1.0 - abs(e.scramble_cook - 0.84) * 3.0
    perfect_bonus = 50 if sweet >= 0.55 else 0
    time_bonus = int(max(0.0, g.order_t) * 5)
    combo_bonus = g.combo * 25
    pts = 100 + perfect_bonus + time_bonus + combo_bonus

    g.score += pts
    g.orders_done += 1
    g.combo += 1
    g.served_flash_t = 0.85
    g.served_type = g.order_type
    sfx("serve")
    spawn_particles(PLATE_X, 0.25, PLATE_Z, 0xfff080, 14, 2.2, 0.6)
    tag = "PERFECT! " if perfect_bonus > 0 else "SERVED! "
    show_toast(f"{tag}+{pts}", 0x70ff90, 1.45)
    next_order()


def ruin_yolk(e, reason):
    e.yolk_broken = True
    e.ruined = True
    e.ruin_t = 0.75
    e.ruin_reason = reason
    sfx("fail")
    show_toast(reason, 0xff5448, 1.1)
    ex, ey, ez = pan_to_world(g.pan.x, g.pan.y, g.pan.z, make_pan_basis(g.pan.rx, g.pan.rz), e.lx, 0.08, e.lz)
    spawn_particles(ex, ey, ez, 0xffb818, 10, 1.5, 0.45)


# ---------- Lifecycle ----------

def _init():
    psx(1, 1)
    g.state = "title"
    g.submitted = False
    g.score = 0
    g.lives = 3
    g.orders_done = 0
    g.combo = 0
    g.timer = 0.0
    g.sizzle_cd = 0.0
    g.shake_t = 0.0
    g.toast = ""
    g.toast_t = 0.0
    g.served_flash_t = 0.0
    g.served_type = "FRIED"
    g.order_type = "FRIED"
    g.order_max_t = 26.0
    g.order_t = 26.0
    g.particles = []
    g.pan = make_pan()
    g.pan.eggs.append(make_egg(0.0, 0.0, True))
    g.spatula = make_spatula()
    g.prev_lmb = False
    g.prev_rmb = False


def update_particles(d):
    alive = []
    for pt in g.particles:
        pt.life -= d
        if pt.life > 0.0:
            pt.x += pt.vx * d
            pt.y += pt.vy * d
            pt.z += pt.vz * d
            pt.vy += 0.35 * d
            alive.append(pt)
    g.particles = alive


def update_shells(d):
    alive = []
    for sh in g.pan.shell_halves:
        sh.lx += sh.vx * d
        sh.ly += sh.vy * d
        sh.lz += sh.vz * d
        sh.vy -= 7.5 * d
        sh.rot += 260.0 * d
        if sh.ly > -0.6:
            alive.append(sh)
    g.pan.shell_halves = alive


def _update():
    d = min(dt(), 0.05)
    update_particles(d)

    if g.state == "title":
        basis, g_lx, g_lz = step_pan_tilt(g.pan, d, True)
        if len(g.pan.eggs) > 0:
            e = g.pan.eggs[0]
            e.vx += g_lx * 0.35 * d
            e.vz += g_lz * 0.35 * d
            e.vx *= math.exp(-5.0 * d)
            e.vz *= math.exp(-5.0 * d)
            e.lx = clamp(e.lx + e.vx * d, -0.45, 0.45)
            e.lz = clamp(e.lz + e.vz * d, -0.45, 0.45)
            e.cook = 0.55 + 0.12 * math.sin(t() * 2.0)
        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            start_run()
        return

    if g.state == "over":
        step_pan_tilt(g.pan, d, True)
        if btnp(4) or keyp("r") or keyp("space") or keyp("enter"):
            start_run()
        return

    # --- PLAY STATE ---
    g.timer += d
    if g.toast_t > 0.0:
        g.toast_t = max(0.0, g.toast_t - d)
    if g.shake_t > 0.0:
        g.shake_t = max(0.0, g.shake_t - d)
    if g.served_flash_t > 0.0:
        g.served_flash_t = max(0.0, g.served_flash_t - d)
    if g.sizzle_cd > 0.0:
        g.sizzle_cd = max(0.0, g.sizzle_cd - d)

    update_shells(d)

    basis, g_lx, g_lz = step_pan_tilt(g.pan, d, False)

    # Order countdown
    g.order_t -= d
    if g.order_t <= 0.0:
        trigger_strike("ORDER TIMED OUT!")
        return

    # Crack egg input
    if keyp("space") or keyp("e"):
        crack_egg()

    # Serve shortcut
    if keyp("f") or keyp("enter"):
        attempt_serve(False)
        if g.state != "play":
            return

    # Crack animation stage -> spawn falling raw egg
    if g.pan.egg_stage == 1 and t() - g.pan.egg_anim_t >= 0.15:
        g.pan.egg_stage = 0
        g.pan.eggs.append(make_egg(0.0, 0.0, False))

    # Spatula tracking via exact 3D camera raycast
    sp = g.spatula
    tx, tz = mouse_to_world_target(mouse_x(), mouse_y(), g.pan, basis)
    prev_wx = sp.wx
    prev_wz = sp.wz
    follow = 1.0 - math.exp(-28.0 * d)
    sp.wx = lerp(sp.wx, tx, follow)
    sp.wz = lerp(sp.wz, tz, follow)
    sp.vx = (sp.wx - prev_wx) / max(d, 0.001)
    sp.vz = (sp.wz - prev_wz) / max(d, 0.001)
    sp.speed = hypot(sp.vx, sp.vz)

    lmb = mouse_btn(0)
    rmb = mouse_btn(1)
    sp.pressed = lmb

    slx, pan_surf_y, slz = world_xz_on_pan(g.pan, basis, sp.wx, sp.wz)
    sp.slx = slx
    sp.slz = slz
    sp.in_pan = hypot(slx, slz) <= g.pan.inner_r * 1.06
    sp.over_plate = hypot(sp.wx - PLATE_X, sp.wz - PLATE_Z) <= 0.85
    sp.surf_y = pan_surf_y if sp.in_pan else (0.14 if sp.over_plate else 0.27)

    if sp.holding:
        target_wy = max(sp.surf_y, PAN_BASE_Y) + 0.46
    elif lmb and sp.in_pan:
        target_wy = sp.surf_y + 0.042
    elif lmb:
        target_wy = sp.surf_y + 0.055
    else:
        target_wy = sp.surf_y + 0.32
    sp.wy = lerp(sp.wy, target_wy, 1.0 - math.exp(-24.0 * d))

    sp.touching = False

    # Active egg update
    if len(g.pan.eggs) > 0:
        e = g.pan.eggs[0]

        if e.ruined:
            e.ruin_t -= d
            if e.ruin_t <= 0.0:
                trigger_strike(e.ruin_reason)
                return

        elif not e.landed:
            e.ly -= 3.8 * d
            if e.ly <= 0.035:
                e.ly = 0.035
                e.landed = True
                sfx("sizzle")
                ex, ey, ez = pan_to_world(g.pan.x, g.pan.y, g.pan.z, basis, e.lx, 0.06, e.lz)
                spawn_particles(ex, ey, ez, 0xfff4c0, 7, 1.2, 0.35)

        elif e.on_spatula:
            sp.touching = True
            e.wx = lerp(e.wx, sp.wx, 1.0 - math.exp(-32.0 * d))
            e.wz = lerp(e.wz, sp.wz, 1.0 - math.exp(-32.0 * d))
            e.wy = sp.wy + 0.055

            # Release state machine:
            # 1) Both released -> Flip / Toss (or plate if dropped gently over Serve Plate)
            if (not lmb) and (not rmb):
                sp.holding = False
                sp.drop_grace = 0.0
                e.on_spatula = False
                if sp.over_plate and sp.speed < 2.2:
                    e.airborne = False
                    e.landed = True
                    attempt_serve(True)
                    return
                e.airborne = True
                e.wvy = 4.65
                e.wvx = clamp(sp.vx * 0.22, -1.25, 1.25)
                e.wvz = clamp(sp.vz * 0.22, -1.25, 1.25)
                if hypot(e.wx - g.pan.x, e.wz - g.pan.z) < 0.98 and sp.speed < 1.6:
                    e.wvx += (g.pan.x - e.wx) * 0.45
                    e.wvz += (g.pan.z - e.wz) * 0.45
                e.flipped = not e.flipped
                e.spin_target = e.flip_rot + 180.0
                sfx("flip")
            elif lmb and (not rmb):
                # Releasing RMB while holding LMB -> Drop (after 130ms chord buffer)
                sp.drop_grace += d
                if sp.drop_grace >= 0.13:
                    sp.holding = False
                    sp.drop_grace = 0.0
                    e.on_spatula = False
                    if sp.over_plate:
                        e.airborne = False
                        e.landed = True
                        attempt_serve(True)
                        return
                    dlx, _, dlz = world_xz_on_pan(g.pan, basis, sp.wx, sp.wz)
                    if hypot(dlx, dlz) <= g.pan.inner_r * 0.98:
                        e.lx = clamp(dlx, -g.pan.inner_r * 0.85, g.pan.inner_r * 0.85)
                        e.lz = clamp(dlz, -g.pan.inner_r * 0.85, g.pan.inner_r * 0.85)
                        e.ly = 0.035
                        e.vx = 0.0
                        e.vz = 0.0
                        sfx("sizzle")
                        ex, ey, ez = pan_to_world(g.pan.x, g.pan.y, g.pan.z, basis, e.lx, 0.06, e.lz)
                        spawn_particles(ex, ey, ez, 0xfff4c0, 5, 1.0, 0.30)
                    else:
                        trigger_strike("DROPPED EGG!")
                        return
            elif (not lmb) and rmb:
                # Grace window in case player lifts LMB slightly before RMB while flipping
                sp.drop_grace += d
                if sp.drop_grace >= 0.22:
                    sp.holding = False
                    sp.drop_grace = 0.0
                    e.on_spatula = False
                    if sp.over_plate:
                        e.airborne = False
                        e.landed = True
                        attempt_serve(True)
                        return
                    dlx, _, dlz = world_xz_on_pan(g.pan, basis, sp.wx, sp.wz)
                    if hypot(dlx, dlz) <= g.pan.inner_r * 0.98:
                        e.lx = clamp(dlx, -g.pan.inner_r * 0.85, g.pan.inner_r * 0.85)
                        e.lz = clamp(dlz, -g.pan.inner_r * 0.85, g.pan.inner_r * 0.85)
                        e.ly = 0.035
                        e.vx = 0.0
                        e.vz = 0.0
                        sfx("sizzle")
                    else:
                        trigger_strike("DROPPED EGG!")
                        return
            else:
                sp.drop_grace = 0.0

        elif e.airborne:
            e.wx += e.wvx * d
            e.wz += e.wvz * d
            e.wvy -= 11.2 * d
            e.wy += e.wvy * d
            if e.flip_rot < e.spin_target:
                e.flip_rot = min(e.spin_target, e.flip_rot + 280.0 * d)
            if e.wvy < 0.0:
                if hypot(e.wx - PLATE_X, e.wz - PLATE_Z) < 0.82 and e.wy <= 0.26:
                    e.airborne = False
                    e.landed = True
                    e.flip_rot = e.spin_target
                    attempt_serve(True)
                    return
                nlx, nly, nlz = world_to_pan_xyz(g.pan.x, g.pan.y, g.pan.z, basis, e.wx, e.wy, e.wz)
                if hypot(nlx, nlz) <= g.pan.inner_r * 1.05 and nly <= 0.065 and nly >= -0.35:
                    e.airborne = False
                    e.lx = clamp(nlx, -g.pan.inner_r * 0.85, g.pan.inner_r * 0.85)
                    e.lz = clamp(nlz, -g.pan.inner_r * 0.85, g.pan.inner_r * 0.85)
                    e.ly = 0.035
                    e.vx = 0.0
                    e.vz = 0.0
                    e.flip_rot = e.spin_target
                    sfx("sizzle")
                    ex, ey, ez = pan_to_world(g.pan.x, g.pan.y, g.pan.z, basis, e.lx, 0.08, e.lz)
                    spawn_particles(ex, ey, ez, 0xfff4c0, 7, 1.3, 0.35)
                elif e.wy <= 0.25:
                    trigger_strike("MISSED THE PAN!")
                    return

        else:
            # Landed in pan!
            e.spread = min(1.0, e.spread + d * 2.0)
            e.vx += g_lx * 0.95 * d
            e.vz += g_lz * 0.95 * d
            drag = math.exp(-4.2 * d)
            e.vx *= drag
            e.vz *= drag
            e.lx += e.vx * d
            e.lz += e.vz * d
            rad = hypot(e.lx, e.lz)
            max_r = g.pan.inner_r - 0.24
            if rad > max_r and rad > 0.001:
                nx = e.lx / rad
                nz = e.lz / rad
                e.lx = nx * max_r
                e.lz = nz * max_r
                e.vx *= -0.28
                e.vz *= -0.28

            # Spatula contact in pan
            dist = hypot(e.lx - slx, e.lz - slz)
            if sp.in_pan and dist < 0.62:
                sp.touching = True
                if lmb:
                    if rmb:
                        # Scoop attempt
                        if g.order_type != "SCRAMBLED" and egg_setness(e) < 0.35:
                            ruin_yolk(e, "YOLK BROKE! TOO RAW")
                        else:
                            sp.holding = True
                            sp.drop_grace = 0.0
                            e.on_spatula = True
                            e.wx = sp.wx
                            e.wz = sp.wz
                            e.wy = sp.wy + 0.055
                            sfx("scoop")
                            ex, ey, ez = pan_to_world(g.pan.x, g.pan.y, g.pan.z, basis, e.lx, 0.10, e.lz)
                            spawn_particles(ex, ey, ez, 0xf8f8f0, 4, 0.8, 0.26)
                    else:
                        # Press / Push / Scramble
                        if g.order_type == "SCRAMBLED":
                            if sp.speed > 0.35:
                                prev_p = e.scramble_prog
                                e.scramble_prog = min(1.0, e.scramble_prog + sp.speed * d * 0.34)
                                if e.scramble_prog > 0.14:
                                    if prev_p <= 0.14 and e.scramble_cook < e.side_a * 0.6:
                                        e.scramble_cook = e.side_a * 0.6
                                    e.yolk_broken = True
                                e.vx += clamp(sp.vx, -3.2, 3.2) * 1.4 * d
                                e.vz += clamp(sp.vz, -3.2, 3.2) * 1.4 * d
                                if g.sizzle_cd <= 0.0:
                                    sfx("sizzle")
                                    g.sizzle_cd = 0.35
                                    ex, ey, ez = pan_to_world(g.pan.x, g.pan.y, g.pan.z, basis, e.lx, 0.08, e.lz)
                                    spawn_particles(ex, ey, ez, 0xffe870, 3, 0.8, 0.28)
                        else:
                            if sp.speed > 7.2 or (egg_setness(e) < 0.26 and sp.speed > 4.6):
                                ruin_yolk(e, "YOLK BROKE!")
                            else:
                                # Gentle push/slide away from spatula blade + follow mouse velocity
                                if dist > 0.02 and dist < 0.50:
                                    px_dir = (e.lx - slx) / dist
                                    pz_dir = (e.lz - slz) / dist
                                    e.vx += px_dir * 2.2 * d
                                    e.vz += pz_dir * 2.2 * d
                                e.vx += clamp(sp.vx, -3.5, 3.5) * 2.8 * d
                                e.vz += clamp(sp.vz, -3.5, 3.5) * 2.8 * d

            # Burner cooking heat (only while resting in pan)
            if not e.on_spatula and not e.ruined:
                ex, ey, ez = pan_to_world(g.pan.x, g.pan.y, g.pan.z, basis, e.lx, 0.05, e.lz)
                heat_k = clamp(1.22 - hypot(ex, ez) * 0.45, 0.38, 1.22)
                rush_k = 1.0 + min(g.orders_done, 12) * 0.035
                rate = d * heat_k * rush_k

                if g.order_type == "SCRAMBLED":
                    if e.scramble_prog > 0.14:
                        cook_spd = 0.125 if e.scramble_prog >= 0.80 or e.scramble_cook < 0.80 else 0.070
                        e.scramble_cook += rate * cook_spd
                        e.cook = e.scramble_cook
                        if e.scramble_cook >= 1.0:
                            e.ruined = True
                            e.ruin_t = 0.55
                            e.ruin_reason = "BURNT SCRAMBLE!"
                            sfx("fail")
                            show_toast("BURNT SCRAMBLE!", 0xff5448, 1.0)
                    else:
                        e.side_a += rate * 0.135
                        e.scramble_cook = e.side_a * 0.6
                        e.cook = e.scramble_cook
                        if e.side_a >= 1.0:
                            e.ruined = True
                            e.ruin_t = 0.55
                            e.ruin_reason = "BURNT EGG!"
                            sfx("fail")
                            show_toast("BURNT EGG!", 0xff5448, 1.0)
                else:
                    if not e.flipped:
                        e.side_a += rate * 0.150
                        e.cook = e.side_a
                        if e.side_a >= 1.0:
                            e.ruined = True
                            e.ruin_t = 0.55
                            e.ruin_reason = "BURNT EGG!"
                            sfx("fail")
                            show_toast("BURNT EGG!", 0xff5448, 1.0)
                    else:
                        e.side_b += rate * 0.150
                        e.cook = e.side_b
                        if e.side_b >= 1.0:
                            e.ruined = True
                            e.ruin_t = 0.55
                            e.ruin_reason = "BURNT EGG!"
                            sfx("fail")
                            show_toast("BURNT EGG!", 0xff5448, 1.0)

                if (not e.ruined) and g.sizzle_cd <= 0.0 and rnd(1.0) < d * 4.5:
                    spawn_particles(ex, ey + 0.05, ez, 0xf6f6f0, 1, 0.45, 0.42)

    g.prev_lmb = lmb
    g.prev_rmb = rmb


# ---------- 3D Rendering ----------

def draw_pan_body(pan, basis):
    px, py, pz = pan.x, pan.y, pan.z
    R = pan.radius
    wall_h = 0.17

    for ang in (0.0, 45.0):
        erx, ery, erz = pan_rot_y_euler(basis, ang)
        fx, fy, fz = pan_to_world(px, py, pz, basis, 0.0, 0.0, 0.0)
        cube(fx, fy, fz, R * 1.84, 0.052, R * 1.32, 0x262b36, rx=erx, ry=ery, rz=erz, tex="iron")
    for ang in (22.5, 67.5):
        erx, ery, erz = pan_rot_y_euler(basis, ang)
        fx, fy, fz = pan_to_world(px, py, pz, basis, 0.0, -0.002, 0.0)
        cube(fx, fy, fz, R * 1.84, 0.050, R * 1.32, 0x262b36, rx=erx, ry=ery, rz=erz, tex="iron")

    # Subtle glossy oil/butter sheen inside pan center
    for ang in (0.0, 45.0):
        erx, ery, erz = pan_rot_y_euler(basis, ang)
        fx, fy, fz = pan_to_world(px, py, pz, basis, 0.0, 0.025, 0.0)
        cube(fx, fy, fz, 1.05, 0.006, 0.78, 0x2e333c, rx=erx, ry=ery, rz=erz)

    segs = 16
    seg_w = (2.0 * math.pi * R / segs) * 1.22
    rim_col_top = 0xf0ae72
    for i in range(segs):
        a = i * (2.0 * math.pi / segs)
        ca, sa = math.cos(a), math.sin(a)
        erx, ery, erz = pan_rot_y_euler(basis, math.degrees(a) + 90.0)
        wx, wy, wz = pan_to_world(px, py, pz, basis, ca * (R - 0.02), 0.085, sa * (R - 0.02))
        cube(wx, wy, wz, seg_w, wall_h, 0.10, pan.rim_col, rx=erx, ry=ery, rz=erz, tex=pan.rim_tex)
        wx2, wy2, wz2 = pan_to_world(px, py, pz, basis, ca * (R + 0.01), 0.172, sa * (R + 0.01))
        cube(wx2, wy2, wz2, seg_w * 1.04, 0.028, 0.11, rim_col_top, rx=erx, ry=ery, rz=erz)


def draw_pan_handle(pan, basis):
    px, py, pz = pan.x, pan.y, pan.z
    R = pan.radius
    h_yaw = -28.0
    hrx, hry, hrz = pan_rot_y_euler(basis, h_yaw)
    hx = math.sin(math.radians(h_yaw))
    hz = math.cos(math.radians(h_yaw))
    bx, by, bz = pan_to_world(px, py, pz, basis, hx * (R + 0.06), 0.12, hz * (R + 0.06))
    cube(bx, by, bz, 0.22, 0.06, 0.20, 0x4c5464, rx=hrx, ry=hry, rz=hrz, tex="steel")
    sx, sy, sz = pan_to_world(px, py, pz, basis, hx * (R + 0.54), 0.19, hz * (R + 0.54))
    cube(sx, sy, sz, 0.16, 0.065, 0.92, 0x262a34, rx=hrx, ry=hry, rz=hrz, tex="iron")
    tx, ty, tz = pan_to_world(px, py, pz, basis, hx * (R + 0.70), 0.205, hz * (R + 0.70))
    cube(tx, ty, tz, 0.24, 0.11, 0.50, 0xd84638, rx=hrx, ry=hry, rz=hrz)


def draw_egg_in_world(wx, wy, wz, flip_deg, e, basis=None):
    sp = 0.45 + 0.55 * smoothstep(e.spread)

    if g.order_type == "SCRAMBLED" and e.scramble_prog > 0.14:
        cc = e.scramble_cook
        if cc < 0.75:
            curd_col = mix_hex(0xffe87a, 0xffc428, cc / 0.75)
        else:
            curd_col = mix_hex(0xffc428, 0x4a2814, (cc - 0.75) / 0.25)
        k = 0.45 + 0.55 * e.scramble_prog
        for c in e.curds:
            if basis is not None:
                erx, ery, erz = pan_rot_y_euler(basis, c.yaw)
                cx, cy, cz = pan_to_world(g.pan.x, g.pan.y, g.pan.z, basis, e.lx + c.ox * k, e.ly + 0.018, e.lz + c.oz * k)
                cube(cx, cy, cz, c.sz, 0.085, c.sz * 0.85, curd_col, rx=erx, ry=ery, rz=erz)
            else:
                cube(wx + c.ox * k, wy + 0.022, wz + c.oz * k, c.sz, 0.085, c.sz * 0.85, curd_col, ry=c.yaw)
        return

    # Fried / Over Easy coloring
    # Top face reflects Side A when not flipped (or Side A cooked look when flipped upside down)
    c_top = e.side_a if not e.flipped else max(e.side_a, e.side_b * 0.6)
    if c_top < 0.38:
        white_col = mix_hex(0xd2d0be, 0xfaf8ee, c_top / 0.38)
    elif c_top < 0.88:
        white_col = mix_hex(0xfaf8ee, 0xfffdf6, (c_top - 0.38) / 0.50)
    else:
        white_col = mix_hex(0xfffdf6, 0x5c3a1e, (c_top - 0.88) / 0.12)

    lace_src = e.side_a if e.flipped else max(e.side_a, e.side_b)
    lace_col = mix_hex(0xf8e284, 0x462612, clamp((lace_src - 0.52) / 0.48, 0.0, 1.0))

    if basis is not None:
        rx1, ry1, rz1 = pan_rot_xyz_euler(basis, flip_deg, 0.0, 0.0)
        rx2, ry2, rz2 = pan_rot_xyz_euler(basis, flip_deg, 36.0, 0.0)
        w1x, w1y, w1z = pan_to_world(g.pan.x, g.pan.y, g.pan.z, basis, e.lx, e.ly + 0.015, e.lz)
        w2x, w2y, w2z = pan_to_world(g.pan.x, g.pan.y, g.pan.z, basis, e.lx + 0.05 * sp, e.ly + 0.013, e.lz - 0.04 * sp)
        w3x, w3y, w3z = pan_to_world(g.pan.x, g.pan.y, g.pan.z, basis, e.lx, e.ly + 0.004, e.lz)
        cube(w1x, w1y, w1z, 0.58 * sp, 0.030, 0.50 * sp, white_col, rx=rx1, ry=ry1, rz=rz1)
        cube(w2x, w2y, w2z, 0.48 * sp, 0.026, 0.54 * sp, white_col, rx=rx2, ry=ry2, rz=rz2)
        cube(w3x, w3y, w3z, 0.63 * sp, 0.014, 0.55 * sp, lace_col, rx=rx1, ry=ry1, rz=rz1)

        if e.yolk_broken:
            yolk_col = mix_hex(0xffb818, 0xc87a10, clamp((c_top - 0.7) / 0.3, 0.0, 1.0))
            yx, yy, yz = pan_to_world(g.pan.x, g.pan.y, g.pan.z, basis, e.lx - 0.02, e.ly + 0.026, e.lz + 0.02)
            cube(yx, yy, yz, 0.44 * sp, 0.020, 0.34 * sp, yolk_col, rx=rx2, ry=ry2, rz=rz2)
        elif not e.flipped:
            yx, yy, yz = pan_to_world(g.pan.x, g.pan.y, g.pan.z, basis, e.lx - 0.02, e.ly + 0.055, e.lz + 0.01)
            sphere(yx, yy, yz, 0.140 * (0.75 + 0.25 * sp), 0xffaa14)
            hx, hy, hz = pan_to_world(g.pan.x, g.pan.y, g.pan.z, basis, e.lx - 0.06, e.ly + 0.145, e.lz - 0.02)
            sphere(hx, hy, hz, 0.034, 0xfff6c4)
        else:
            # Flipped Over Easy: white dome covers yolk with warm golden center glow
            yx, yy, yz = pan_to_world(g.pan.x, g.pan.y, g.pan.z, basis, e.lx - 0.02, e.ly + 0.028, e.lz + 0.01)
            sphere(yx, yy, yz, 0.135, 0xffe488)
            cx, cy, cz = pan_to_world(g.pan.x, g.pan.y, g.pan.z, basis, e.lx, e.ly + 0.032, e.lz)
            cube(cx, cy, cz, 0.42 * sp, 0.014, 0.38 * sp, lace_col, rx=rx1, ry=ry1, rz=rz1)
    else:
        # On spatula or mid-air flipping
        cube(wx, wy + 0.015, wz, 0.58 * sp, 0.030, 0.50 * sp, white_col, rx=flip_deg, ry=0.0, rz=0.0)
        cube(wx + 0.04 * sp, wy + 0.013, wz - 0.03 * sp, 0.48 * sp, 0.026, 0.54 * sp, white_col, rx=flip_deg, ry=32.0, rz=0.0)
        cube(wx, wy + 0.004, wz, 0.63 * sp, 0.014, 0.55 * sp, lace_col, rx=flip_deg, ry=0.0, rz=0.0)

        if e.yolk_broken:
            cube(wx - 0.02, wy + 0.026, wz + 0.01, 0.44 * sp, 0.020, 0.34 * sp, 0xffb818, rx=flip_deg, ry=22.0, rz=0.0)
        else:
            rad_f = math.radians(flip_deg)
            up_y = math.cos(rad_f)
            up_z = math.sin(rad_f)
            yr = 0.135 * (0.75 + 0.25 * sp)
            sphere(wx - 0.02, wy + 0.015 + up_y * 0.045, wz + 0.01 + up_z * 0.045, yr, 0xffaa14)


def draw_pan_eggs(pan, basis):
    px, py, pz = pan.x, pan.y, pan.z
    if pan.egg_stage == 1:
        tap_f = clamp((t() - pan.egg_anim_t) / 0.15, 0.0, 1.0)
        ex_l = lerp(pan.inner_r * 0.82, 0.0, smoothstep(tap_f))
        ey_l = lerp(0.32, 0.82, smoothstep(tap_f))
        wx, wy, wz = pan_to_world(px, py, pz, basis, ex_l, ey_l, 0.0)
        sphere(wx, wy, wz, 0.17, 0xf6ead6)
        cube(wx, wy, wz, 0.03, 0.32, 0.32, 0x26201c, rx=12, ry=15, rz=6)

    for sh in pan.shell_halves:
        wx, wy, wz = pan_to_world(px, py, pz, basis, sh.lx, sh.ly, sh.lz)
        cube(wx, wy, wz, 0.13, 0.15, 0.15, 0xf6ead6, rx=sh.rot, ry=20, rz=sh.rot * 0.6)

    for e in pan.eggs:
        if e.on_spatula or e.airborne:
            draw_egg_in_world(e.wx, e.wy, e.wz, e.flip_rot, e, None)
        elif not e.landed:
            wx, wy, wz = pan_to_world(px, py, pz, basis, e.lx, e.ly, e.lz)
            sphere(wx, wy, wz, 0.14, 0xf8f4e8)
            sphere(wx, wy + 0.03, wz, 0.09, 0xffb018)
        else:
            wx, wy, wz = pan_to_world(px, py, pz, basis, e.lx, e.ly, e.lz)
            draw_egg_in_world(wx, wy, wz, e.flip_rot, e, basis)


def draw_tilted_pan(pan):
    basis = make_pan_basis(pan.rx, pan.rz)
    draw_pan_body(pan, basis)
    draw_pan_handle(pan, basis)
    draw_pan_eggs(pan, basis)
    return basis


def draw_kitchen_and_stove():
    plane(0.2, 0.0, 0.0, 14.0, 10.0, 0x2c323e, tex=True, uv=4)
    # Stainless stove deck
    cube(0.0, 0.12, 0.0, 3.3, 0.24, 3.1, 0x525a6c, tex="steel")
    cube(0.0, 0.25, 0.0, 2.9, 0.04, 2.7, 0x1e222c, tex="iron")
    # Back splash wall
    cube(0.4, 1.5, -2.1, 9.0, 3.0, 0.3, 0xd8cfc0)
    cube(0.4, 0.9, -1.92, 9.0, 0.12, 0.08, 0xb84638)

    # Gas burner ring & flame glow
    pulse = 0.5 + 0.5 * math.sin(t() * 14.0)
    flame_col = mix_hex(0x3a88ff, 0xff9a28, 0.35 + 0.35 * pulse)
    cyl(0.0, 0.27, 0.0, 0.74, 0.04, 0x262a34)
    for i in range(12):
        a = i * (2.0 * math.pi / 12.0)
        fx = math.cos(a) * 0.76
        fz = math.sin(a) * 0.76
        sphere(fx, 0.33, fz, 0.08 + 0.018 * pulse, flame_col)
    # Burner grate bars
    cube(0.0, 0.34, 0.0, 1.90, 0.05, 0.09, 0x222630, tex="iron")
    cube(0.0, 0.34, 0.0, 0.09, 0.05, 1.90, 0x222630, tex="iron")

    # Side Serving Plate
    ready = is_egg_ready() or (len(g.pan.eggs) > 0 and egg_ready_for_plate(g.pan.eggs[0]))
    board_col = 0x58a862 if (ready and int(t() * 5.0) % 2 == 0) else 0x8c5c34
    cube(PLATE_X, 0.03, PLATE_Z, 1.58, 0.06, 1.58, board_col)
    cyl(PLATE_X, 0.07, PLATE_Z, 0.68, 0.05, 0xf4f2ea)
    cyl(PLATE_X, 0.10, PLATE_Z, 0.52, 0.03, 0xe2dfd4)
    if g.served_flash_t > 0.0:
        if g.served_type == "SCRAMBLED":
            cube(PLATE_X, 0.14, PLATE_Z, 0.44, 0.06, 0.40, 0xffc82e)
        else:
            cube(PLATE_X, 0.14, PLATE_Z, 0.48, 0.03, 0.44, 0xfffaf0)
            sphere(PLATE_X, 0.18, PLATE_Z, 0.13, 0xffaa14)


def draw_spatula(sp, basis):
    # Subtle drop shadow + cursor reticle directly on the tilted pan surface or plate
    if sp.in_pan:
        prx, pry, prz = pan_rot_y_euler(basis, 8.0)
        sx, sy, sz = pan_to_world(g.pan.x, g.pan.y, g.pan.z, basis, sp.slx, 0.028, sp.slz)
        cube(sx, sy, sz, 0.44, 0.010, 0.48, 0x101218, rx=prx, ry=pry, rz=prz)

        # Pan-surface target ring so player always knows exact blade contact point
        ring_col = 0xffe850 if sp.pressed else (0x68ff88 if sp.touching else 0x70d4ff)
        for ox, oz, bw, bd in (
            (0.0, -0.25, 0.48, 0.028),
            (0.0, 0.25, 0.48, 0.028),
            (-0.24, 0.0, 0.028, 0.50),
            (0.24, 0.0, 0.028, 0.50),
        ):
            rx_p, ry_p, rz_p = pan_rot_y_euler(basis, 0.0)
            wx_r, wy_r, wz_r = pan_to_world(g.pan.x, g.pan.y, g.pan.z, basis, sp.slx + ox, 0.034, sp.slz + oz)
            cube(wx_r, wy_r, wz_r, bw, 0.012, bd, ring_col, rx=rx_p, ry=ry_p, rz=rz_p)
    elif sp.over_plate:
        ring_col = 0x68ff88 if sp.holding else 0x70d4ff
        cube(sp.wx, 0.145, sp.wz, 0.46, 0.012, 0.50, ring_col)
    else:
        cube(sp.wx, 0.265, sp.wz, 0.42, 0.010, 0.46, 0x12151e)

    # 3D Spatula Blade & Handle
    if sp.holding:
        blade_rx = 8.0
        blade_col = 0xe8f2ff
    elif sp.pressed:
        blade_rx = 4.0
        blade_col = 0xb8c4d4
    else:
        blade_rx = 18.0
        blade_col = 0xd4deec

    cube(sp.wx, sp.wy, sp.wz, 0.48, 0.024, 0.54, blade_col, rx=blade_rx, ry=8.0, tex="steel")
    cube(sp.wx - 0.10, sp.wy + 0.008, sp.wz, 0.05, 0.028, 0.36, 0x282e38, rx=blade_rx, ry=8.0)
    cube(sp.wx + 0.10, sp.wy + 0.008, sp.wz, 0.05, 0.028, 0.36, 0x282e38, rx=blade_rx, ry=8.0)
    # Angled neck & handle extending toward bottom-right
    cube(sp.wx + 0.05, sp.wy + 0.12, sp.wz + 0.46, 0.08, 0.03, 0.46, 0x9aa6b8, rx=-26.0, ry=10.0)
    cube(sp.wx + 0.13, sp.wy + 0.28, sp.wz + 0.92, 0.14, 0.08, 0.62, 0xc83a2e, rx=-26.0, ry=10.0)


def draw_particles():
    for pt in g.particles:
        k = clamp(pt.life / max(pt.max_life, 0.01), 0.0, 1.0)
        cube(pt.x, pt.y, pt.z, pt.sz * k, pt.sz * k, pt.sz * k, pt.col)


# ---------- 2D HUD & Overlays ----------

def draw_bar(x, y, w, h, val, col, bg=0x161a24):
    rect(x, y, w, h, bg)
    fw = int(clamp(val, 0.0, 1.0) * (w - 2))
    if fw > 0:
        rect(x + 1, y + 1, fw, h - 2, col)


def draw_hud():
    # Top-left Order Ticket
    rect(6, 6, 134, 52, 0xf2ead2)
    rect(6, 6, 134, 12, 0xd44030)
    otext(f"ORDER #{g.orders_done + 1}", 10, 8, 0xffffff, small=True)
    otext(g.order_type, 10, 21, 0x1a1e28, small=False)

    if g.order_type == "FRIED":
        rule = "1 SIDE ONLY - INTACT YOLK"
    elif g.order_type == "OVER EASY":
        rule = "COOK BOTH SIDES - FLIP!"
    else:
        rule = "HOLD LMB & STIR CURDS"
    otext(rule, 10, 36, 0x4c5260, small=True)

    t_frac = clamp(g.order_t / max(g.order_max_t, 1.0), 0.0, 1.0)
    t_col = 0x38b858 if t_frac > 0.45 else (0xe8a828 if t_frac > 0.22 else 0xe03830)
    draw_bar(10, 48, 126, 7, t_frac, t_col, 0x262a34)

    # Top-right Score & Lives
    rect(218, 6, 96, 38, 0xb0141822)
    otext(f"SCORE {g.score}", 224, 9, 0xffe470, small=True)
    otext(f"STREAK x{g.combo}", 224, 19, 0x90e8ff, small=True)
    hearts = ""
    for i in range(3):
        hearts += "O " if i < g.lives else "X "
    otext(f"LIVES {hearts}", 224, 30, 0xff7070, small=True)

    # Serve Plate Label projected directly over 3D Serve Plate
    ps = world_to_screen(PLATE_X, 0.42, PLATE_Z - 0.42)
    if ps is not None:
        ready_any = is_egg_ready() or (len(g.pan.eggs) > 0 and egg_ready_for_plate(g.pan.eggs[0]))
        lbl = "DROP TO SERVE!" if ready_any else "SERVE PLATE"
        lw = len(lbl) * 4 + 8
        lx = clamp(ps[0] - lw // 2, 160, 314 - lw)
        ly = clamp(ps[1] - 12, 50, 175)
        bg = 0xd01e4a24 if ready_any else 0xb0141822
        fg = 0x80ff98 if ready_any else 0xf2ead2
        rect(lx, ly, lw, 12, bg)
        otext(lbl, lx + 4, ly + 2, fg, small=True)

    # Active Egg Cook Meter
    if len(g.pan.eggs) > 0:
        e = g.pan.eggs[0]
        rect(6, 180, 158, 39, 0xc8121620)
        if g.order_type == "SCRAMBLED":
            otext("STIR", 10, 184, 0xffe878, small=True)
            draw_bar(42, 184, 114, 7, e.scramble_prog, 0xffc838)
            rect(42 + int(0.80 * 112), 183, 2, 9, 0xffffff)

            otext("COOK", 10, 195, 0xd8e0f0, small=True)
            ccol = 0x50e078 if e.scramble_cook >= 0.70 else 0xf0a830
            draw_bar(42, 195, 114, 7, e.scramble_cook, ccol)
            rect(42 + int(0.70 * 112), 194, 2, 9, 0xffffff)
        else:
            otext("SIDE A", 10, 184, 0xffe878, small=True)
            acol = 0x50e078 if e.side_a >= 0.60 else (0x60b8ff if e.side_a >= 0.35 else 0xf0a830)
            draw_bar(48, 184, 108, 7, e.side_a, acol)
            rect(48 + int(0.35 * 106), 183, 2, 9, 0x80d8ff)
            tgt_a = 0.68 if g.order_type == "FRIED" else 0.60
            rect(48 + int(tgt_a * 106), 183, 2, 9, 0xffffff)

            otext("SIDE B", 10, 195, 0xd8e0f0, small=True)
            bcol = 0x50e078 if e.side_b >= 0.60 else 0xf0a830
            draw_bar(48, 195, 108, 7, e.side_b, bcol)
            if g.order_type == "OVER EASY":
                rect(48 + int(0.60 * 106), 194, 2, 9, 0xffffff)

        if e.ruined:
            otext(e.ruin_reason or "RUINED!", 10, 207, 0xff5850, small=True)
        elif e.on_spatula:
            otext("REL BOTH:FLIP / REL RMB:DROP", 10, 207, 0x90e8ff, small=True)
        elif e.airborne:
            otext("FLIPPING!", 10, 207, 0xffe878, small=True)
        elif is_egg_ready():
            otext("READY! F/ENTER OR PLATE!", 10, 207, 0x70ff88, small=True)
        elif g.order_type == "OVER EASY" and (not e.flipped) and e.side_a >= 0.60:
            otext("LMB+RMB SCOOP, REL BOTH FLIP!", 10, 207, 0x90e8ff, small=True)
        elif g.order_type != "SCRAMBLED" and egg_setness(e) < 0.35:
            otext("WAIT FOR WHITE TO SET (35%)", 10, 207, 0xffc860, small=True)
        elif g.order_type == "SCRAMBLED" and e.scramble_prog < 0.80:
            otext("HOLD LMB & STIR FAST!", 10, 207, 0xffe878, small=True)
        else:
            otext("KEEP COOKING...", 10, 207, 0xc8d2e4, small=True)
    else:
        rect(6, 198, 158, 20, 0xc8121620)
        otext("PRESS SPACE OR E TO CRACK EGG", 10, 204, 0xffe878, small=True)

    # Toast callout
    if g.toast_t > 0.0:
        ctext(g.toast, 66, g.toast_col, small=False)

    # Bottom Control Hints Bar
    rect(0, 224, 320, 16, 0xd00c1018)
    otext("WASD:Tilt  SPC/E:Crack  LMB:Push/Stir  +RMB:Scoop  Rel.Both:Flip  F:Serve", 4, 228, 0xc8d2e4, small=True)


def draw_title_overlay():
    rect(24, 22, 272, 196, 0xb810141e)
    rect(26, 24, 268, 2, 0xffc83c)
    rect(26, 214, 268, 2, 0xffc83c)

    ctext("EGGS", 36, 0xffe048, small=False)
    ctext("SHORT-ORDER SKILLET ENDURANCE", 56, 0xf2f4f8, small=True)

    otext("CONTROLS:", 42, 78, 0xffb848, small=True)
    otext("WASD / ARROWS : TILT & MOVE PAN", 42, 92, 0xe4eaf4, small=True)
    otext("SPACE / E     : CRACK EGG INTO PAN", 42, 104, 0xe4eaf4, small=True)
    otext("HOLD LMB      : SLIDE OR SCRAMBLE", 42, 116, 0xe4eaf4, small=True)
    otext("LMB + RMB     : SCOOP (ONCE 35% SET)", 42, 128, 0xe4eaf4, small=True)
    otext("RELEASE RMB   : DROP ON PAN / PLATE", 42, 140, 0xe4eaf4, small=True)
    otext("RELEASE BOTH  : FLIP EGG IN MID-AIR!", 42, 152, 0x90e8ff, small=True)
    otext("F / ENTER     : SERVE FINISHED EGG", 42, 164, 0x70ff90, small=True)

    if g.best > 0:
        ctext(f"BEST SCORE: {g.best}", 182, 0xffe470, small=True)
    if int(t() * 2.5) % 2 == 0:
        ctext("PRESS SPACE OR CLICK TO COOK", 198, 0xffffff, small=False)


def draw_over_overlay():
    rect(34, 44, 252, 150, 0xd812141c)
    rect(36, 46, 248, 2, 0xff5448)
    ctext("SHIFT OVER!", 60, 0xff6458, small=False)
    ctext(f"ORDERS SERVED: {g.orders_done}", 86, 0xffffff, small=False)
    ctext(f"FINAL SCORE: {g.score}", 106, 0xffe470, small=False)
    ctext(f"BEST SCORE: {g.best}", 126, 0x90e8ff, small=True)
    if int(t() * 2.5) % 2 == 0:
        ctext("PRESS R OR SPACE TO RETRY", 158, 0xffffff, small=False)


def _draw():
    cls(0x161c28)
    light(0.4, -0.8, 0.35, 0.42)
    fog(0x161c28, 9.0, 22.0)

    sx = (rnd(2.0) - 1.0) * 0.08 * (g.shake_t / 0.28) if g.shake_t > 0.0 else 0.0
    sy = (rnd(2.0) - 1.0) * 0.06 * (g.shake_t / 0.28) if g.shake_t > 0.0 else 0.0
    cam(CAM_X + sx, CAM_Y + sy, CAM_Z, TGT_X, TGT_Y, TGT_Z, fov=CAM_FOV)

    draw_kitchen_and_stove()
    basis = draw_tilted_pan(g.pan)
    if g.state in ("title", "play"):
        draw_spatula(g.spatula, basis)
    draw_particles()

    if g.state == "title":
        draw_title_overlay()
    elif g.state == "play":
        draw_hud()
    elif g.state == "over":
        draw_hud()
        draw_over_overlay()
