# ROID RAGE
import math
from pyx_ui import ui_verb_flash, ui_text, ui_rtext
from pyx_score import quick_score, fmt_detail
from pyx_char import draw_face

class Obj:
    pass

g = Obj()
g.best = 0

WALL_DEFS = [
    ("PAPER", 0.85, 0xf2eee4, 0.14, "paper"),
    ("CARDBOARD", 1.80, 0xb8844c, 0.34, "cardboard"),
    ("DUCT TAPE", 3.00, 0xa8b2bd, 0.44, "tape"),
    ("WOOD", 4.30, 0x8b562b, 0.56, "wood"),
    ("BRICK", 5.80, 0xb84333, 0.72, "brick"),
    ("CEMENT", 7.40, 0x7a808a, 0.90, "cement"),
    ("METAL", 9.10, 0x4b5666, 1.05, "metal"),
    ("DIAMOND", 11.00, 0x62f2ff, 1.25, "diamond"),
]

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)

def lerp(a, b, f):
    return a + (b - a) * f

def lerp_col(c1, c2, f):
    f = clamp(f, 0.0, 1.0)
    r1 = (c1 >> 16) & 0xff
    g1 = (c1 >> 8) & 0xff
    b1 = c1 & 0xff
    r2 = (c2 >> 16) & 0xff
    g2 = (c2 >> 8) & 0xff
    b2 = c2 & 0xff
    r = int(r1 + (r2 - r1) * f)
    gr = int(g1 + (g2 - g1) * f)
    b = int(b1 + (b2 - b1) * f)
    return (r << 16) | (gr << 8) | b

def ctext(s, y, col, small=False):
    cw = 4 if small else 7
    x = int(160 - len(s) * cw * 0.5)
    text(s, x + 1, y + 1, 0x080a10, small=small)
    text(s, x, y, col, small=small)

def reset_scene():
    g.rx = 0.0
    g.ry = 0.0
    g.vx = 0.0
    g.vy = 0.0
    g.run_speed = 0.0
    g.spin = 0.0
    g.run_phase = 0.0
    g.muscle = 0.0
    g.vis_muscle = 0.0
    g.heart_stress = 0.0
    g.hb_timer = 0.0
    g.doses = 0
    g.walls_broken = 0
    g.next_wall = 0
    g.shake = 0.0
    g.hitstop = 0.0
    g.pump_flash = 0.0
    g.bag_x = -0.55
    g.fail_kind = ""
    g.won = False
    g.over_timer = 0.0
    g.intro_t = 0.0
    g.popups = []
    g.boluses = []
    g.debris = []
    g.walls = []
    for i in range(len(WALL_DEFS)):
        w = Obj()
        name, req, col, thick, kind = WALL_DEFS[i]
        w.idx = i
        w.name = name
        w.req = req
        w.col = col
        w.thick = thick
        w.kind = kind
        w.x = 11.0 + i * 15.5
        w.broken = False
        g.walls.append(w)

def start_run():
    if challenge_mode():
        seed_rnd(challenge_seed())
    reset_scene()
    g.state = "intro"
    g.submitted = False
    g.score = 0
    g.over_t = 0.0
    sfx("pump", 0.7)

def end_run(raw_score, detail):
    g.state = "over"
    g.over_t = t()
    g.score = quick_score(raw_score / 1600.0)
    if g.score > g.best:
        g.best = g.score
    if not g.submitted:
        g.submitted = True
        challenge_submit(g.score, fmt_detail(detail))

def add_popup(txt, col):
    p = Obj()
    p.txt = txt
    p.col = col
    p.y = 74.0
    p.t = 0.9
    g.popups.append(p)

def spawn_debris(x, y, col, count, speed_scale=1.0, kind="chunk"):
    for i in range(count):
        p = Obj()
        p.x = x + (rnd(0.6) - 0.3)
        p.y = y + rnd(2.2)
        p.z = rnd(2.2) - 1.1
        p.vx = (1.5 + rnd(6.5)) * speed_scale
        if kind == "heart":
            p.vx = (rnd(8.0) - 4.0) * speed_scale
        p.vy = (1.2 + rnd(5.5)) * speed_scale
        p.vz = (rnd(5.0) - 2.5) * speed_scale
        p.rx = rnd(6.28)
        p.ry = rnd(6.28)
        p.vrx = rnd(10.0) - 5.0
        p.vry = rnd(10.0) - 5.0
        p.sz = 0.16 + rnd(0.26)
        p.col = col
        p.kind = kind
        p.life = 1.6 + rnd(1.0)
        g.debris.append(p)

def do_pump():
    g.doses += 1
    g.muscle += 1.0
    g.pump_flash = 0.25
    req = WALL_DEFS[g.next_wall][1] if g.next_wall < len(WALL_DEFS) else 11.0
    excess = max(0.0, g.muscle - (req + 1.4))
    g.heart_stress += 1.0 + excess * 0.30
    b = Obj()
    b.u = 0.0
    g.boluses.append(b)
    sfx("pump", 0.9)
    if g.heart_stress >= 4.0:
        trigger_heart_explode()

def trigger_heart_explode():
    g.fail_kind = "heart"
    g.shake = 0.55
    g.vx = -1.2
    g.vy = 2.0
    sfx("splat", 1.0)
    spawn_debris(g.rx, 1.4, 0xff2848, 16, 1.1, "heart")
    spawn_debris(g.rx, 1.4, 0xff90a8, 10, 0.9, "heart")
    wall_name = WALL_DEFS[g.next_wall][0] if g.next_wall < len(WALL_DEFS) else "FINISH"
    score = g.walls_broken * 150
    short_wall = wall_name[:4]
    end_run(score, f"{g.walls_broken}/8 OD {short_wall}")

def trigger_splat(w):
    g.fail_kind = "splat"
    g.shake = 0.45
    g.vx = -4.0
    g.vy = 2.8
    sfx("splat", 1.0)
    add_popup("TOO WEAK!", 0xff5a5a)
    score = g.walls_broken * 150
    short_w = w.name[:8]
    end_run(score, f"{g.walls_broken}/8 {short_w}")

def trigger_smash(w):
    w.broken = True
    g.walls_broken += 1
    g.next_wall += 1
    g.hitstop = 0.055
    g.shake = 0.28 + w.idx * 0.03
    g.run_speed += 0.9  # Adrenaline burst after smashing a wall!
    sfx("smash", 0.95)
    spawn_debris(w.x, 0.4, w.col, 18, 0.9 + w.idx * 0.08, w.kind)
    add_popup(f"{w.name} SMASHED!", 0x55ff88)
    if g.walls_broken >= len(WALL_DEFS):
        g.won = True
        sfx("win", 1.0)
        spawn_debris(w.x + 1.0, 0.8, 0x88ffff, 24, 1.15, "diamond")
        wasted = max(0, g.doses - 11)
        bonus = max(0, 400 - wasted * 60)
        score = g.walls_broken * 150 + bonus
        end_run(score, f"8/8 {g.doses} DOSE")

def update_particles(d):
    alive_d = []
    for p in g.debris:
        p.life -= d
        if p.life <= 0.0:
            continue
        p.vy -= 14.0 * d
        p.x += p.vx * d
        p.y += p.vy * d
        p.z += p.vz * d
        if p.y < p.sz * 0.5:
            p.y = p.sz * 0.5
            p.vy = abs(p.vy) * 0.42
            p.vx *= 0.78
            p.vz *= 0.78
        p.rx += p.vrx * d
        p.ry += p.vry * d
        alive_d.append(p)
    g.debris = alive_d

    alive_p = []
    for p in g.popups:
        p.t -= d
        p.y -= 18.0 * d
        if p.t > 0.0:
            alive_p.append(p)
    g.popups = alive_p

    alive_b = []
    for b in g.boluses:
        b.u += d * 4.4
        if b.u < 1.0:
            alive_b.append(b)
    g.boluses = alive_b

def _init():
    psx(1, 1)
    g.state = "title"
    g.verb_t = 0.0
    g.over_t = 0.0
    g.submitted = False
    g.score = 0
    reset_scene()
    if challenge_mode():
        start_run()
        g.state = "verb"
        g.verb_t = 0.0
        g.run_speed = 3.5

def _update():
    d = min(dt(), 0.05)
    g.shake = max(0.0, g.shake - d * 1.4)
    g.pump_flash = max(0.0, g.pump_flash - d)
    update_particles(d)

    if g.state == "title":
        g.run_phase += d * 11.5
        g.bag_x = lerp(g.bag_x, -0.55, d * 8.0)
        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            start_run()
        return

    if g.state == "verb":
        g.verb_t += d
        g.run_phase += d * 12.5
        g.bag_x = lerp(g.bag_x, g.rx - 0.55, d * 10.0)
        if g.verb_t >= 0.9:
            g.state = "play"
            g.run_speed = 3.5
        return

    if g.state == "intro":
        g.intro_t += d
        g.run_phase += d * 12.5
        g.bag_x = lerp(g.bag_x, g.rx - 0.55, d * 10.0)
        if g.intro_t >= 0.75 or btnp(4) or mouse_btnp(0) or keyp("space"):
            g.state = "play"
            g.run_speed = 3.5
        return

    if g.state == "over":
        g.over_timer += d
        if g.fail_kind in ("splat", "heart"):
            g.vy -= 14.0 * d
            g.rx += g.vx * d
            g.ry += g.vy * d
            if g.ry < 0.0:
                g.ry = 0.0
                g.vy = 0.0
                g.vx *= 0.72
            g.spin = min(1.55, g.spin + d * 4.5)
        else:
            g.run_phase += d * 3.0
        g.bag_x = lerp(g.bag_x, g.rx - 0.55, d * 8.0)
        if not challenge_mode() and (t() - g.over_t) > 0.55:
            if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("r") or keyp("enter"):
                start_run()
        return

    if not challenge_mode() and keyp("r"):
        start_run()
        return

    # Play state
    if g.hitstop > 0.0:
        g.hitstop -= d
        return

    # Muscle smooth visual interpolation
    g.vis_muscle = lerp(g.vis_muscle, g.muscle, min(1.0, d * 7.5))

    # Pump input (single combined check so Space doesn't double-fire)
    if btnp(4) or mouse_btnp(0) or keyp("space"):
        do_pump()
        if g.state != "play":
            return

    # Heart stress decay & heartbeat audio/visual warning
    g.heart_stress = max(0.0, g.heart_stress - d * 0.95)
    if g.heart_stress > 2.2:
        frac = clamp((g.heart_stress - 2.2) / 1.8, 0.0, 1.0)
        interval = lerp(0.55, 0.17, frac)
        g.hb_timer -= d
        if g.hb_timer <= 0.0:
            g.hb_timer = interval
            sfx("heartbeat", 0.55 + 0.45 * frac)

    # Fast, snappy auto-sprint forward
    target_speed = 6.2 + g.walls_broken * 0.26 + clamp(g.vis_muscle * 0.08, 0.0, 0.95)
    g.run_speed = lerp(g.run_speed, target_speed, min(1.0, d * 8.5))
    g.rx += g.run_speed * d
    stride_rate = 12.0 + g.run_speed * 0.58 + clamp(g.vis_muscle * 0.22, 0.0, 2.2)
    g.run_phase += d * stride_rate
    g.bag_x = lerp(g.bag_x, g.rx - 0.58, d * 12.0)

    # Check wall collision
    if g.next_wall < len(g.walls):
        w = g.walls[g.next_wall]
        m_norm = clamp(g.vis_muscle / 11.2, 0.0, 1.15)
        reach = lerp(0.42, 0.85, m_norm) + w.thick * 0.5
        if g.rx + reach >= w.x:
            if g.muscle >= w.req:
                trigger_smash(w)
            else:
                trigger_splat(w)

def iv_curve_point(bag_x, shoulder_x, shoulder_y, u):
    # Quadratic bezier sag from IV bag nozzle to runner's back/shoulder
    x0, y0 = bag_x, 3.45
    x2, y2 = shoulder_x, shoulder_y
    xm = (x0 + x2) * 0.5 - 0.15
    ym = min(y0, y2) - 0.45
    inv = 1.0 - u
    px = inv * inv * x0 + 2.0 * inv * u * xm + u * u * x2
    py = inv * inv * y0 + 2.0 * inv * u * ym + u * u * y2
    return px, py

def draw_corridor(cam_x):
    # Floor & side walls along corridor
    plane(cam_x + 6.0, 0.0, 0.0, 56.0, 9.0, 0x222938, True, 8)
    # Neon floor lane stripes
    base_seg = int(math.floor((cam_x - 10.0) / 4.0))
    for i in range(14):
        sx = (base_seg + i) * 4.0
        cube(sx, 0.01, 1.65, 2.4, 0.02, 0.10, 0x385278)
        cube(sx, 0.01, -1.65, 2.4, 0.02, 0.10, 0x385278)
    # Back lab wall panels & overhead pillars
    base_p = int(math.floor((cam_x - 12.0) / 8.0))
    for i in range(8):
        px = (base_p + i) * 8.0
        cube(px, 2.4, -3.6, 0.35, 4.8, 0.35, 0x2c364a)
        cube(px, 4.5, -1.8, 0.22, 0.22, 3.6, 0x354258)
        cube(px + 4.0, 2.2, -3.85, 7.6, 4.4, 0.1, 0x181f2e)
        # Background lab window accent
        cube(px + 4.0, 2.6, -3.78, 3.2, 1.3, 0.05, 0x203248)
    # Continuous ceiling track rail at y=4.68
    cube(cam_x + 4.0, 4.68, 0.0, 46.0, 0.16, 0.28, 0x5c6b82)
    cube(cam_x + 4.0, 4.56, 0.0, 46.0, 0.05, 0.12, 0x2ee66b)

def draw_wall(w):
    if w.broken:
        return
    x = w.x
    t = w.thick
    c = w.col
    # Side steel frame posts for every wall
    cube(x, 1.6, -1.75, 0.25, 3.2, 0.25, 0x343d4d)
    cube(x, 1.6, 1.75, 0.25, 3.2, 0.25, 0x343d4d)

    if w.kind == "paper":
        cube(x, 1.55, 0.0, t, 3.0, 3.1, c)
        for ry in (0.6, 1.2, 1.8, 2.4):
            cube(x - 0.01, ry, 0.0, t + 0.02, 0.04, 3.05, 0xb8cde0)
    elif w.kind == "cardboard":
        cube(x, 1.55, 0.0, t, 3.05, 3.1, c)
        cube(x, 1.55, 0.0, t + 0.03, 0.24, 3.12, 0xd8be8a)
        cube(x, 0.85, 0.0, t + 0.02, 0.06, 3.1, 0x8f6234)
        cube(x, 2.25, 0.0, t + 0.02, 0.06, 3.1, 0x8f6234)
    elif w.kind == "tape":
        cube(x, 1.55, 0.0, t * 0.7, 3.0, 3.0, 0x7e8894)
        for ry in (0.4, 0.95, 1.5, 2.05, 2.6):
            cube(x, ry, 0.0, t + 0.05, 0.22, 3.2, c)
        cube(x, 1.55, 0.0, t + 0.08, 3.1, 0.25, 0xd4dde6, rx=0.45)
        cube(x, 1.55, 0.0, t + 0.08, 3.1, 0.25, 0xc2ccd6, rx=-0.45)
    elif w.kind == "wood":
        for pz in (-1.1, -0.37, 0.37, 1.1):
            cube(x, 1.55, pz, t, 3.1, 0.66, c)
        cube(x, 0.75, 0.0, t + 0.08, 0.24, 3.2, 0x6b3e1d)
        cube(x, 2.35, 0.0, t + 0.08, 0.24, 3.2, 0x6b3e1d)
    elif w.kind == "brick":
        cube(x, 1.55, 0.0, t * 0.88, 3.1, 3.1, 0x8c8782)
        for row in range(6):
            ry = 0.28 + row * 0.50
            off = 0.35 if (row % 2 == 1) else 0.0
            for col_i in range(4):
                rz = -1.2 + col_i * 0.78 + off * 0.45
                if abs(rz) < 1.45:
                    cube(x, ry, rz, t + 0.04, 0.40, 0.68, c)
    elif w.kind == "cement":
        cube(x, 1.60, 0.0, t, 3.2, 3.2, c)
        cube(x, 0.22, 0.0, t + 0.06, 0.42, 3.24, 0xe8b824)
        for rz in (-1.0, 0.0, 1.0):
            cube(x, 0.22, rz, t + 0.08, 0.44, 0.25, 0x20242c)
            cube(x, 3.25, rz, 0.08, 0.35, 0.08, 0x454b54)
    elif w.kind == "metal":
        cube(x, 1.62, 0.0, t, 3.25, 3.2, c)
        cube(x, 1.62, 0.0, t + 0.06, 2.8, 0.26, 0x6f7d90, rx=0.65)
        cube(x, 1.62, 0.0, t + 0.06, 2.8, 0.26, 0x6f7d90, rx=-0.65)
        for ry in (0.35, 2.85):
            for rz in (-1.2, 0.0, 1.2):
                sphere(x - t * 0.52, ry, rz, 0.09, 0xb8c5d6)
    elif w.kind == "diamond":
        cube(x, 1.65, 0.0, t, 3.3, 3.2, 0x3bc8e8)
        cube(x, 1.65, 0.0, t * 0.85, 2.6, 2.4, 0xa8ffff, rx=0.78)
        cube(x - t * 0.35, 2.2, -0.7, 0.25, 0.9, 0.9, 0xffffff, rx=0.5, rz=0.3)
        cube(x - t * 0.35, 1.0, 0.8, 0.25, 0.8, 0.8, 0xd8ffff, rx=-0.4, rz=0.2)

def draw_runner_legs(rx, pelvis_y, hip_y, m, leg_r, skin, shade_skin):
    leg_z = lerp(0.16, 0.40, m)
    for side in (-1, 1):
        ph = g.run_phase + (0.0 if side == 1 else math.pi)
        swing = math.sin(ph) * 0.92 if g.fail_kind == "" else (0.3 * side)
        if g.won:
            swing = 0.0
        lz = side * leg_z
        thigh_len = hip_y * 0.52
        kx = rx + math.sin(swing) * thigh_len
        ky = pelvis_y - math.cos(swing) * thigh_len
        tube(rx, pelvis_y, lz, kx, ky, lz, leg_r * 0.84, skin)
        sphere((rx + kx) * 0.5 + math.cos(swing) * (leg_r * 0.34), (pelvis_y + ky) * 0.5 + math.sin(swing) * (leg_r * 0.12), lz, leg_r * 1.06, skin)
        sphere((rx + kx) * 0.5 - math.cos(swing) * (leg_r * 0.18), (pelvis_y + ky) * 0.5, lz, leg_r * 0.82, shade_skin)
        knee_bend = max(0.0, -math.cos(ph)) * 0.82 if g.fail_kind == "" else 0.2
        fx = kx + math.sin(swing - knee_bend) * thigh_len
        fy = ky - math.cos(swing - knee_bend) * thigh_len
        tube(kx, ky, lz, fx, fy, lz, leg_r * 0.64, skin)
        sphere(lerp(kx, fx, 0.36) - math.cos(swing - knee_bend) * (leg_r * 0.26), lerp(ky, fy, 0.36), lz, leg_r * 0.80, skin)
        cube(fx + 0.08, fy - 0.05, lz, 0.34 + m * 0.15, 0.14 + m * 0.04, leg_r * 1.35, 0xf2f4f8)
        cube(fx + 0.10, fy - 0.11, lz, 0.36 + m * 0.15, 0.04, leg_r * 1.40, 0x222836)

def draw_runner_arms(chest_x, shoulder_y, chest_d, arm_r, m, stress_frac, pulse, skin, shade_skin):
    arm_z = chest_d * 0.52 + arm_r * 0.55
    for side in (-1, 1):
        ph = g.run_phase + (math.pi if side == 1 else 0.0)
        swing = math.sin(ph) * 0.96 if g.fail_kind == "" else (0.5 * side)
        if g.won:
            swing = 1.65
        az = side * arm_z
        sphere(chest_x, shoulder_y + 0.03, az, arm_r * 1.42, skin)
        upper_len = lerp(0.38, 0.48, m)
        ex = chest_x + math.sin(swing) * upper_len
        ey = shoulder_y - math.cos(swing) * upper_len
        tube(chest_x, shoulder_y, az, ex, ey, az, arm_r * 0.88, skin)
        bx_mid = (chest_x + ex) * 0.5
        by_mid = (shoulder_y + ey) * 0.5
        sphere(bx_mid + math.cos(swing) * (arm_r * 0.34), by_mid + math.sin(swing) * (arm_r * 0.20), az, arm_r * 1.24, skin)
        sphere(bx_mid - math.cos(swing) * (arm_r * 0.24), by_mid, az, arm_r * 0.95, shade_skin)
        fore_len = lerp(0.32, 0.42, m)
        fx = ex + (0.0 if g.won else fore_len * 0.92)
        fy = ey + (0.40 if g.won else 0.14 + math.sin(ph) * 0.14)
        tube(ex, ey, az, fx, fy, az, arm_r * 0.78, skin)
        sphere(lerp(ex, fx, 0.35), lerp(ey, fy, 0.35), az, arm_r * 0.94, skin)
        sphere(fx, fy, az, arm_r * 1.02, skin)
        if m > 0.12:
            vcol = 0x701638 if stress_frac < 0.3 else 0xb8102c
            if g.pump_flash > 0.0:
                vcol = lerp_col(vcol, 0x38ff7a, g.pump_flash * 1.5)
            vr_arm = lerp(0.018, 0.052, m) * (1.0 + 0.3 * pulse)
            tube(chest_x, shoulder_y, az + side * arm_r * 0.62, ex, ey, az + side * arm_r * 0.62, vr_arm, vcol)
            tube(ex, ey, az + side * arm_r * 0.52, fx, fy, az + side * arm_r * 0.46, vr_arm * 0.85, vcol)

def draw_iv_rig(chest_x, chest_w, shoulder_y):
    bx = g.bag_x
    cube(bx, 4.46, 0.0, 0.56, 0.24, 0.36, 0x62738c)
    sphere(bx - 0.18, 4.58, 0.0, 0.09, 0xc8d4e6)
    sphere(bx + 0.18, 4.58, 0.0, 0.09, 0xc8d4e6)
    tube(bx, 4.35, 0.0, bx, 4.10, 0.0, 0.03, 0x9aa9bf)
    cube(bx, 3.82, 0.0, 0.32, 0.54, 0.16, 0xa8e8c8)
    juice_col = 0x38ff7a if g.pump_flash <= 0.0 else 0xb8ffd0
    cube(bx, 3.78, 0.0, 0.24, 0.42, 0.19, juice_col)
    cube(bx, 3.50, 0.0, 0.10, 0.12, 0.10, 0xd8e4f0)

    target_x = chest_x - chest_w * 0.25
    target_y = shoulder_y
    prev_x, prev_y = iv_curve_point(bx, target_x, target_y, 0.0)
    for seg in range(1, 5):
        nx, ny = iv_curve_point(bx, target_x, target_y, seg * 0.25)
        tube(prev_x, prev_y, 0.04, nx, ny, 0.04, 0.036, 0x45ff88)
        prev_x, prev_y = nx, ny
    for b in g.boluses:
        px, py = iv_curve_point(bx, target_x, target_y, b.u)
        sphere(px, py, 0.04, 0.095, 0xa8ffbe)

def draw_runner_and_iv():
    m = clamp(g.vis_muscle / 11.2, 0.0, 1.18)
    stress_frac = clamp((g.heart_stress - 2.0) / 2.0, 0.0, 1.0)
    pulse = 0.0
    if g.heart_stress > 2.2:
        pulse = 0.5 + 0.5 * math.sin(t() * lerp(10.0, 26.0, stress_frac))

    if m < 0.5:
        skin = lerp_col(0xeab58e, 0xe47b5f, m * 2.0)
    else:
        skin = lerp_col(0xe47b5f, 0xd9322c, (m - 0.5) * 1.6)
    if pulse > 0.0:
        skin = lerp_col(skin, 0xff1a2a, pulse * 0.65 * stress_frac)
    if g.pump_flash > 0.0:
        skin = lerp_col(skin, 0x70ff98, g.pump_flash * 1.3)
    shade_skin = lerp_col(skin, 0x4a1414, 0.26)

    pump_swell = 1.0 + g.pump_flash * 0.28
    waist_w = lerp(0.32, 0.76, m) * pump_swell
    waist_d = lerp(0.38, 0.92, m) * pump_swell
    chest_w = lerp(0.50, 1.38, m) * pump_swell
    chest_d = lerp(0.62, 1.68, m) * pump_swell
    torso_h = lerp(0.84, 1.10, m)
    chest_bulge = 1.0 + pulse * 0.14 * stress_frac
    arm_r = lerp(0.14, 0.44, m) * pump_swell
    leg_r = lerp(0.15, 0.42, m) * pump_swell
    neck_r = lerp(0.13, 0.40, m) * pump_swell
    hip_y = lerp(0.84, 0.98, m)

    bob = abs(math.sin(g.run_phase)) * lerp(0.07, 0.16, m)
    lean = -0.24 if g.fail_kind == "" else g.spin
    if g.won:
        lean = 0.08
        bob = abs(math.sin(t() * 4.0)) * 0.05

    rx = g.rx
    pelvis_y = g.ry + bob + hip_y

    draw_runner_legs(rx, pelvis_y, hip_y, m, leg_r, skin, shade_skin)

    # Athletic compression shorts / pelvis
    cube(rx, pelvis_y + 0.04, 0.0, waist_w * 1.06, 0.28 + m * 0.12, waist_d * 1.02, 0x2c2864)
    cube(rx, pelvis_y + 0.04, waist_d * 0.52, waist_w * 0.30, 0.26 + m * 0.10, 0.04, 0x4aff8a)
    cube(rx, pelvis_y + 0.04, -waist_d * 0.52, waist_w * 0.30, 0.26 + m * 0.10, 0.04, 0x4aff8a)

    sin_l = math.sin(-lean)
    cos_l = math.cos(-lean)
    waist_x = rx + sin_l * (torso_h * 0.28)
    waist_y = pelvis_y + cos_l * (torso_h * 0.28)
    chest_x = rx + sin_l * (torso_h * 0.64)
    chest_y = pelvis_y + cos_l * (torso_h * 0.64)
    if g.fail_kind != "heart":
        cube(waist_x, waist_y, 0.0, waist_w, torso_h * 0.52, waist_d, shade_skin, rz=lean)
        ab_r = lerp(0.055, 0.13, m) * pump_swell
        for row in range(3):
            f_row = (row - 1.0) * (torso_h * 0.14)
            ax_b = waist_x + sin_l * f_row + cos_l * (waist_w * 0.46)
            ay_b = waist_y + cos_l * f_row - sin_l * (waist_w * 0.46)
            for s_ab in (-1, 1):
                sphere(ax_b, ay_b, s_ab * (waist_d * 0.20), ab_r, skin)

        cube(chest_x, chest_y, 0.0, chest_w * chest_bulge, torso_h * 0.58, chest_d * chest_bulge, skin, rz=lean)
        lat_r = lerp(0.16, 0.46, m) * pump_swell
        sphere(chest_x - cos_l * (chest_w * 0.22), chest_y - torso_h * 0.06, -chest_d * 0.44, lat_r, shade_skin)
        sphere(chest_x - cos_l * (chest_w * 0.22), chest_y - torso_h * 0.06, chest_d * 0.44, lat_r, shade_skin)

        pec_r = lerp(0.18, 0.52, m) * chest_bulge * pump_swell
        pec_x = chest_x + cos_l * (chest_w * 0.34)
        pec_y = chest_y + torso_h * 0.06
        sphere(pec_x, pec_y, -chest_d * 0.24, pec_r, skin)
        sphere(pec_x, pec_y, chest_d * 0.24, pec_r, skin)
        cube(pec_x - 0.02, pec_y - pec_r * 0.65, 0.0, pec_r * 0.7, 0.05, chest_d * 0.75, shade_skin, rz=lean)

        trap_r = lerp(0.16, 0.44, m) * pump_swell
        sphere(chest_x - 0.05, chest_y + torso_h * 0.34, -chest_d * 0.24, trap_r, skin)
        sphere(chest_x - 0.05, chest_y + torso_h * 0.34, chest_d * 0.24, trap_r, skin)
        sphere(chest_x - 0.08, chest_y + torso_h * 0.38, 0.0, trap_r * 0.88, shade_skin)

        if m > 0.10:
            vr = lerp(0.018, 0.060, m) * (1.0 + 0.35 * pulse)
            vcol = 0x701638 if stress_frac < 0.3 else 0xb80c28
            if g.pump_flash > 0.0:
                vcol = lerp_col(vcol, 0x38ff7a, g.pump_flash * 1.5)
            tube(pec_x + pec_r * 0.35, pec_y - 0.04, -chest_d * 0.22, chest_x + chest_w * 0.36, chest_y + torso_h * 0.24, -chest_d * 0.06, vr, vcol)
            tube(pec_x + pec_r * 0.35, pec_y - 0.04, chest_d * 0.22, chest_x + chest_w * 0.36, chest_y + torso_h * 0.24, chest_d * 0.06, vr, vcol)

    # Thick Muscular Neck & Expressive Phase-4 Head
    shoulder_y = chest_y + torso_h * 0.26
    cyl(chest_x, shoulder_y - 0.04, 0.0, neck_r, 0.28, skin)
    head_sc = lerp(0.68, 0.94, m) * (1.0 + g.pump_flash * 0.14)
    head_x = chest_x + sin_l * (torso_h * 0.32 + 0.24 * head_sc) + 0.06
    head_y = chest_y + cos_l * (torso_h * 0.32 + 0.24 * head_sc) + 0.18 * head_sc
    face_expr = "happy" if g.won else ("shock" if g.fail_kind == "splat" else "strain")
    face_yaw = 22.0 if g.won else 74.0
    face_flush = clamp(m * 0.65 + stress_frac * 0.55 + g.pump_flash * 0.6, 0.0, 1.0)
    draw_face(
        head_x, head_y, 0.0,
        yaw=face_yaw,
        scale=head_sc,
        style="organic",
        expr=face_expr,
        skin=0xf0be97,
        hair=0x2c1c16,
        hair_style="tuft",
        flush=face_flush,
        look_x=0.35 if not g.won else 0.0,
    )
    cyl(head_x - 0.02 * head_sc, head_y + 0.21 * head_sc, 0.0, 0.365 * head_sc, 0.07 * head_sc, 0xff3658)

    draw_runner_arms(chest_x, shoulder_y, chest_d, arm_r, m, stress_frac, pulse, skin, shade_skin)

    if g.fail_kind == "splat":
        for i in range(3):
            ang = t() * 5.0 + i * 2.09
            sphere(head_x + math.cos(ang) * 0.35, head_y + 0.34, math.sin(ang) * 0.35, 0.06, 0xffe44d)

    draw_iv_rig(chest_x, chest_w, shoulder_y)

def draw_debris():
    for p in g.debris:
        if p.kind in ("heart", "diamond"):
            sphere(p.x, p.y, p.z, p.sz * 0.75, p.col)
        else:
            cube(p.x, p.y, p.z, p.sz, p.sz * 0.85, p.sz * 1.1, p.col, rx=p.rx, ry=p.ry)

def draw_hud():
    # Top bar
    rect(0, 0, 320, 18, 0x990c101a)
    if g.next_wall < len(WALL_DEFS):
        wname = WALL_DEFS[g.next_wall][0]
        wall_label = f"WALL {g.next_wall + 1}/8: {wname}"
    else:
        wall_label = "ALL 8 WALLS CLEARED!"
    ui_text(wall_label, 6, 5, 0x88f7b0, small=True)
    ui_rtext(f"SCORE {quick_score((g.walls_broken * 150) / 1600.0)}", 314, 5, 0xffe478, small=True)

    # Heart stress red pulse vignette (purely visual/audio feedback, NO strength bar!)
    if g.state == "play" and g.heart_stress > 2.2:
        frac = clamp((g.heart_stress - 2.2) / 1.8, 0.0, 1.0)
        pulse = 0.5 + 0.5 * math.sin(t() * lerp(10.0, 26.0, frac))
        alpha = int(lerp(28, 125, frac * (0.4 + 0.6 * pulse)))
        vcol = (alpha << 24) | 0xff1428
        rect(0, 18, 320, 4, vcol)
        rect(0, 218, 320, 4, vcol)
        rect(0, 22, 4, 196, vcol)
        rect(316, 22, 4, 196, vcol)

    # Floating popups
    for p in g.popups:
        ctext(p.txt, int(p.y), p.col, False)

    # Bottom control hint bar (NO numeric strength / required meter!)
    rect(0, 222, 320, 18, 0x990c101a)
    ctext("SPACE/CLICK: PUMP DOSE   R: RESTART", 227, 0xb8c8dc, True)

def _draw():
    cls(0x0f1522)
    fog(0x0f1522, 16, 48)
    light(0.4, 0.85, 0.55, 0.58)

    sx = 0.0
    sy = 0.0
    if g.shake > 0.0:
        sx = (rnd(2.0) - 1.0) * g.shake * 0.45
        sy = (rnd(2.0) - 1.0) * g.shake * 0.35

    cam_x = 4.0 if g.state == "title" else g.rx + 3.2
    cam(cam_x + sx, 2.38 + sy, 9.5, cam_x + 0.3, 1.85, 0.0, 55)

    draw_corridor(cam_x)
    for w in g.walls:
        if abs(w.x - cam_x) < 26.0:
            draw_wall(w)
    draw_runner_and_iv()
    draw_debris()

    if g.state == "title":
        rect(22, 18, 276, 62, 0xb80b101c)
        rect(22, 18, 276, 2, 0x38ff7a)
        rect(22, 78, 276, 2, 0x38ff7a)
        ctext("ROID RAGE", 26, 0x4aff8a, False)
        ctext("JUDGE GAINS BY EYE - SMASH 8 WALLS!", 44, 0xe8eef8, True)
        ctext("PUMP TOO FAST AND YOUR HEART EXPLODES!", 55, 0xff7070, True)
        if g.best > 0:
            ctext(f"BEST: {g.best}", 66, 0xffe478, True)
        rect(62, 200, 196, 22, 0xb80b101c)
        ctext("SPACE OR CLICK TO START", 207, 0xffffff, True)
        return

    if g.state == "verb":
        ui_verb_flash("PUMP IT!", "SMASH 8 WALLS - DON'T OVERDOSE!", g.verb_t / 0.9)
        return

    if g.state == "intro":
        draw_hud()
        ctext("IV HOOKED UP! PUMP TO GROW!", 92, 0x55ff88, False)
        return

    if g.state == "play":
        draw_hud()
        return

    if g.state == "over":
        rect(30, 34, 260, 134, 0xc80b101c)
        border = 0x4aff8a if g.won else 0xff4858
        rect(30, 34, 260, 2, border)
        rect(30, 166, 260, 2, border)

        if g.won:
            ctext("DIAMOND SMASHED!", 46, 0x62f2ff, False)
            ctext(f"ALL 8 WALLS CLEARED IN {g.doses} DOSES", 66, 0xc8f8ff, True)
        elif g.fail_kind == "heart":
            ctext("HEART EXPLODED!", 46, 0xff4858, False)
            wname = WALL_DEFS[g.next_wall][0] if g.next_wall < len(WALL_DEFS) else "FINISH"
            ctext(f"OVERDOSED BEFORE {wname}", 66, 0xffb0b8, True)
        else:
            ctext("WALL SPLAT!", 46, 0xff6a55, False)
            wname = WALL_DEFS[g.next_wall][0] if g.next_wall < len(WALL_DEFS) else "FINISH"
            ctext(f"NEEDED MORE MUSCLE FOR {wname}", 66, 0xffd0c4, True)

        ctext(f"WALLS BROKEN: {g.walls_broken} / 8", 88, 0xe8eef8, True)
        ctext(f"SCORE: {g.score}", 104, 0xffe478, False)
        ctext(f"BEST: {g.best}", 122, 0xb8c8dc, True)
        if not challenge_mode():
            ctext("SPACE / CLICK / R TO PLAY AGAIN", 146, 0x55ff88, True)
