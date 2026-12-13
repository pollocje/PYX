# BOTTOM FEEDER
import math
from pyx_ui import ui_verb_flash
from pyx_score import quick_score, fmt_detail

class Obj:
    pass

g = Obj()
g.best = 0

CAM_X = -0.24
CAM_Y = 0.40
CAM_Z = 3.65
CAM_TX = 0.06
CAM_TY = -0.05
CAM_TZ = 0.0
CAM_FOV = 44.0

def hypot(a, b):
    return math.sqrt(a * a + b * b)

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)

def lerp(a, b, f):
    return a + (b - a) * f

def ctext(s, y, col, small=False):
    cw = 4 if small else 7
    x = int(160 - len(s) * cw * 0.5)
    text(s, x + 1, y + 1, 0x09050a, small=small)
    text(s, x, y, col, small=small)

def project_point(wx, wy, wz):
    # Camera basis for 320x240 projection
    fx = CAM_TX - CAM_X
    fy = CAM_TY - CAM_Y
    fz = CAM_TZ - CAM_Z
    flen = math.sqrt(fx * fx + fy * fy + fz * fz)
    fx /= flen
    fy /= flen
    fz /= flen
    # right = normalize(cross(forward, (0,1,0))) = (-fz, 0, fx)
    rx = -fz
    rz = fx
    rlen = math.sqrt(rx * rx + rz * rz)
    rx /= rlen
    rz /= rlen
    # up = cross(right, forward)
    ux = -rz * fy
    uy = rz * fx - rx * fz
    uz = rx * fy

    dx = wx - CAM_X
    dy = wy - CAM_Y
    dz = wz - CAM_Z
    cx = dx * rx + dz * rz
    cy = dx * ux + dy * uy + dz * uz
    cz = dx * fx + dy * fy + dz * fz
    if cz <= 0.1:
        return 160, 120
    half_h = math.tan(CAM_FOV * 0.5 * 3.14159265 / 180.0)
    half_w = half_h * (320.0 / 240.0)
    sx = 160.0 + (cx / (cz * half_w)) * 160.0
    sy = 120.0 - (cy / (cz * half_h)) * 120.0
    return int(sx), int(sy)

def make_toes():
    # Lateral-side LEFT foot: Pinky in front (+Z, shortest) stepping back to Big Toe (-Z, longest)
    # (name, base_x, tip_x, ty, tz, r_base, r_tip, overhang, twitch_amp, twitch_freq)
    specs = [
        ("BIG TOE",    0.72, 0.16, -0.22, -0.29, 0.128, 0.124, 0.145, 0.022, 1.4),
        ("INDEX TOE",  0.72, 0.15, -0.26, -0.14, 0.088, 0.086, 0.130, 0.046, 2.2),
        ("MIDDLE TOE", 0.74, 0.24, -0.29,  0.00, 0.080, 0.078, 0.115, 0.072, 3.0),
        ("RING TOE",   0.75, 0.33, -0.32,  0.14, 0.072, 0.070, 0.100, 0.098, 3.8),
        ("PINKY TOE",  0.77, 0.42, -0.35,  0.28, 0.065, 0.064, 0.085, 0.125, 4.7),
    ]
    toes = []
    for i in range(len(specs)):
        sp = specs[i]
        toe = Obj()
        toe.idx = i
        toe.name = sp[0]
        toe.base_x = sp[1]
        toe.tip_x = sp[2]
        toe.ty = sp[3]
        toe.tz = sp[4]
        toe.r_base = sp[5]
        toe.r_tip = sp[6]
        toe.overhang = sp[7]
        toe.twitch_amp = sp[8]
        toe.twitch_freq = sp[9]
        toe.clipped = False
        toe.phase = i * 1.43 + rnd(3.14)
        toes.append(toe)
    return toes

def toe_nail_target(toe):
    # Target point is right on the overhanging nail edge (left of fleshy toe tip)
    nx = toe.tip_x - toe.overhang * 0.52
    ny = toe.ty + toe.r_tip * 0.64
    return nx, ny

def spawn_wisp(prewarm=False):
    w = Obj()
    w.x = 0.18 + rnd(0.56)
    w.y = -0.08 + (rnd(0.82) if prewarm else 0.0)
    w.z = -0.26 + rnd(0.54)
    w.vy = 0.25 + rnd(0.16)
    w.r = 0.016 + rnd(0.016)
    w.phase = rnd(6.28)
    w.max_life = 2.2 + rnd(1.0)
    w.life = w.max_life * (0.2 + rnd(0.8)) if prewarm else w.max_life
    c = rnd(1.0)
    w.col = 0x5c9638 if c < 0.35 else (0x76b848 if c < 0.75 else 0x8fd458)
    g.wisps.append(w)

def spawn_nail_shard(wx, wy, wz, r_tip, overhang):
    s = Obj()
    s.x = wx
    s.y = wy
    s.z = wz
    s.vx = -0.85 - rnd(0.75)
    s.vy = 1.75 + rnd(0.85)
    s.vz = (rnd(2.0) - 1.0) * 0.65
    s.rx = 0.0
    s.ry = 0.0
    s.rz = 0.0
    s.vrx = 7.0 + rnd(6.0)
    s.vry = (rnd(2.0) - 1.0) * 8.0
    s.vrz = 8.0 + rnd(5.0)
    s.d = overhang
    s.w = r_tip * 1.35
    s.life = 1.6
    g.shards.append(s)

def seed_wisps():
    g.wisps = []
    for _ in range(14):
        spawn_wisp(prewarm=True)

def start_run():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "play"
    g.submitted = False
    g.won = False
    g.score = 0
    g.timer = 0.0
    g.toe_timer = 0.0
    g.strikes = 0
    g.max_strikes = 3
    g.toes = make_toes()
    g.toe_idx = 0
    g.clipped = 0

    # Bite point starts safely back on the left, aligned near toe 0 height
    g.bite_x = -0.78
    g.bite_y = -0.16
    g.vx = 0.0
    g.vy = 0.0
    g.head_z = g.toes[0].tz

    # Wobble & feedback state
    g.wobble = 0.0
    g.wobble_x = 0.0
    g.wobble_y = 0.0
    g.shake = 0.0
    g.chomp_t = 0.0
    g.ew_t = 0.0
    g.flash_t = 0.0
    g.flash_col = 0x60ffffff
    g.popup_text = ""
    g.popup_col = 0xffffff
    g.popup_t = 0.0

    g.last_mx = mouse_x()
    g.last_my = mouse_y()
    g.mouse_active_t = 0.0

    g.locked = False
    g.skin_warn = False
    g.shards = []
    seed_wisps()

def end_run(score, detail, won):
    g.state = "over"
    g.over_t = t()
    g.won = won
    if won:
        norm = 0.50 + 0.50 * clamp((float(score) - 1000.0) / 2400.0, 0.0, 1.0)
    else:
        norm = clamp((g.clipped / 5.0) * 0.44, 0.0, 0.48)
    g.score = quick_score(norm)
    det = fmt_detail(detail)
    if g.score > g.best:
        g.best = g.score
    if not g.submitted:
        g.submitted = True
        challenge_submit(g.score, det)

def trigger_popup(msg, col, dur=0.95):
    g.popup_text = msg
    g.popup_col = col
    g.popup_t = dur

def trigger_ew(reason="EW! TOE SKIN!"):
    if g.ew_t > 0.15:
        return
    g.strikes += 1
    g.ew_t = 0.90
    g.shake = 0.42
    g.flash_t = 0.40
    g.flash_col = 0x6c58c838
    g.bite_x = min(g.bite_x - 0.55, -0.58)
    g.vx = -0.6
    g.vy = 0.0
    g.wobble = 0.0
    trigger_popup(reason, 0x8ef768, 1.05)
    sfx("ew", 1.0)
    if g.strikes >= g.max_strikes:
        sfx("fail", 1.0)
        end_run(g.score, f"{g.clipped}/5 TOES", False)

def get_toe_twitch(toe, now):
    amp = toe.twitch_amp
    freq = toe.twitch_freq
    tx = math.sin(now * freq * 0.85 + toe.phase) * amp * 0.45
    ty = math.cos(now * freq + toe.phase * 1.2) * amp * 0.65
    if toe.idx >= 2:
        jerk = math.sin(now * freq * 2.1 + toe.phase)
        if jerk > 0.84:
            tx -= (jerk - 0.84) * amp * 1.8
            ty += (jerk - 0.84) * amp * 2.6
    return tx, ty

def _init():
    psx(1, 1)
    g.over_t = 0.0
    g.verb_t = 0.0
    if challenge_mode():
        start_run()
        g.state = "verb"
        g.verb_t = 0.0
    else:
        g.state = "title"
        g.submitted = False
        g.won = False
        g.score = 0
        g.timer = 0.0
        g.toe_timer = 0.0
        g.strikes = 0
        g.max_strikes = 3
        g.toes = make_toes()
        g.toe_idx = 0
        g.clipped = 0
        g.bite_x = -0.32
        g.bite_y = -0.17
        g.vx = 0.0
        g.vy = 0.0
        g.head_z = g.toes[0].tz
        g.wobble = 0.0
        g.wobble_x = 0.0
        g.wobble_y = 0.0
        g.shake = 0.0
        g.chomp_t = 0.0
        g.ew_t = 0.0
        g.flash_t = 0.0
        g.flash_col = 0x60ffffff
        g.popup_text = ""
        g.popup_col = 0xffffff
        g.popup_t = 0.0
        g.locked = False
        g.skin_warn = False
        g.shards = []
        g.last_mx = mouse_x()
        g.last_my = mouse_y()
        g.mouse_active_t = 0.0
        seed_wisps()

def update_particles(d, now):
    alive_s = []
    for s in g.shards:
        s.life -= d
        if s.life > 0:
            s.x += s.vx * d
            s.y += s.vy * d
            s.z += s.vz * d
            s.vy -= 5.6 * d
            s.rx += s.vrx * d
            s.ry += s.vry * d
            s.rz += s.vrz * d
            alive_s.append(s)
    g.shards = alive_s

    alive_w = []
    for w in g.wisps:
        w.life -= d
        if w.life > 0:
            w.y += w.vy * d
            w.x += math.sin(now * 2.4 + w.phase) * 0.08 * d
            alive_w.append(w)
    g.wisps = alive_w
    while len(g.wisps) < 14:
        spawn_wisp(prewarm=False)

def _update():
    d = min(dt(), 0.05)
    now = t()
    update_particles(d, now)

    if g.shake > 0:
        g.shake = max(0.0, g.shake - d * 1.5)
    if g.chomp_t > 0:
        g.chomp_t = max(0.0, g.chomp_t - d)
    if g.flash_t > 0:
        g.flash_t = max(0.0, g.flash_t - d)
    if g.popup_t > 0:
        g.popup_t = max(0.0, g.popup_t - d)

    if g.state == "title":
        # Creeping idle sniff/lean preview toward the big toenail
        g.bite_x = -0.34 + math.sin(now * 1.4) * 0.14
        g.bite_y = -0.17 + math.sin(now * 2.1) * 0.03
        g.head_z = g.toes[0].tz
        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            start_run()
        return

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "play"
        return

    if g.state == "over":
        g.bite_x = lerp(g.bite_x, -0.78, d * 3.0)
        if not challenge_mode() and (t() - g.over_t > 0.55):
            if btnp(4) or keyp("r") or keyp("space") or keyp("enter") or mouse_btnp(0):
                start_run()
        return

    # Play state
    g.timer += d
    g.toe_timer += d

    toe = g.toes[g.toe_idx]
    g.head_z = lerp(g.head_z, toe.tz, min(1.0, d * 6.5))

    if g.ew_t > 0:
        g.ew_t = max(0.0, g.ew_t - d)
        return

    nx, ny = toe_nail_target(toe)
    tw_x, tw_y = get_toe_twitch(toe, now)
    cur_nx = nx + tw_x
    cur_ny = ny + tw_y
    cur_tip_x = toe.tip_x + tw_x

    # Mouse motion detection
    mx = mouse_x()
    my = mouse_y()
    dmx = mx - g.last_mx
    dmy = my - g.last_my
    g.last_mx = mx
    g.last_my = my
    if abs(dmx) > 0.8 or abs(dmy) > 0.8:
        g.mouse_active_t = 3.0
    elif g.mouse_active_t > 0:
        g.mouse_active_t = max(0.0, g.mouse_active_t - d)

    # Keyboard directional movement (WASD / Arrows)
    kx = 0.0
    ky = 0.0
    if btn(0) or key("a") or key("left"):
        kx -= 1.0
    if btn(1) or key("d") or key("right"):
        kx += 1.0
    if btn(2) or key("w") or key("up"):
        ky += 1.0
    if btn(3) or key("s") or key("down"):
        ky -= 1.0

    if abs(kx) > 0.01 or abs(ky) > 0.01:
        g.mouse_active_t = 0.0

    prev_bx = g.bite_x
    prev_by = g.bite_y

    if g.mouse_active_t > 0.0:
        # Map screen cursor directly into world XY plane around the mouth/toes
        target_x = -1.15 + (mx / 320.0) * 1.70
        target_y = 0.42 - (my / 240.0) * 1.15
        g.vx = lerp(g.vx, (target_x - g.bite_x) * 6.5, min(1.0, d * 10.0))
        g.vy = lerp(g.vy, (target_y - g.bite_y) * 6.5, min(1.0, d * 10.0))
        g.bite_x += g.vx * d
        g.bite_y += g.vy * d
    else:
        g.vx = lerp(g.vx, kx * 1.05, min(1.0, d * 9.0))
        g.vy = lerp(g.vy, ky * 0.90, min(1.0, d * 9.0))
        g.bite_x += g.vx * d
        g.bite_y += g.vy * d

    g.bite_x = clamp(g.bite_x, -1.15, 0.56)
    g.bite_y = clamp(g.bite_y, -0.72, 0.36)

    # Movement speed -> head tremor / wobble!
    actual_vx = (g.bite_x - prev_bx) / max(d, 0.001)
    actual_vy = (g.bite_y - prev_by) / max(d, 0.001)
    move_spd = hypot(actual_vx, actual_vy)

    safe_spd = 0.62
    if move_spd > safe_spd:
        g.wobble = min(1.0, g.wobble + (move_spd - safe_spd) * d * 0.95)
    else:
        g.wobble = max(0.0, g.wobble - d * 1.05)

    w_amp = g.wobble * g.wobble * 0.14
    g.wobble_x = math.sin(now * 19.0) * w_amp
    g.wobble_y = math.cos(now * 15.5) * w_amp

    eff_x = g.bite_x + g.wobble_x
    eff_y = g.bite_y + g.wobble_y

    err_x = eff_x - cur_nx
    err_y = eff_y - cur_ny

    nail_tol_x = toe.overhang * 0.58 + 0.025
    nail_tol_y = 0.088

    aligned = (abs(err_x) <= nail_tol_x and abs(err_y) <= nail_tol_y)
    g.locked = aligned and g.wobble < 0.78

    # Danger warning when lips drift close to toe skin or too deep
    in_toe_zone = eff_x >= (cur_nx - nail_tol_x - 0.04)
    g.skin_warn = in_toe_zone and (err_y < -nail_tol_y * 0.72 or eff_x > cur_tip_x - 0.03)

    # Lip-to-skin collision checks!
    if eff_x > cur_tip_x + 0.025 and abs(eff_y - (toe.ty + tw_y)) < toe.r_tip * 1.45:
        trigger_ew("EW! TOO DEEP!")
        return

    if eff_x > (cur_nx - 0.02):
        # Lower lip hits sweaty fleshy toe pad below the nail
        if err_y < -0.105 and err_y > -0.30:
            trigger_ew("EW! TOE SKIN!")
            return
        # Upper lip rubs top toe knuckle / cuticle skin
        if err_y > 0.135 and eff_x > cur_tip_x - 0.02 and err_y < 0.28:
            trigger_ew("EW! KNUCKLE!")
            return

    # Chomp input (Space / Click / X / Enter)
    if btnp(4) or btnp(5) or keyp("space") or keyp("x") or keyp("enter") or mouse_btnp(0):
        g.chomp_t = 0.24
        if g.locked:
            toe.clipped = True
            g.clipped += 1
            sfx("clip", 1.0)
            g.flash_t = 0.20
            g.flash_col = 0x55a8ff98
            g.shake = 0.14

            spawn_nail_shard(cur_nx, cur_ny, toe.tz, toe.r_tip, toe.overhang)

            prec = max(0.0, 1.0 - hypot(err_x / nail_tol_x, err_y / nail_tol_y) * 0.6)
            prec_bonus = int(prec * 160)
            spd_bonus = max(0, int((8.0 - g.toe_timer) * 22))
            pts = 200 + prec_bonus + spd_bonus
            g.score += pts
            trigger_popup(f"SNIP! +{pts}", 0x9ef7b0, 1.0)

            if g.clipped >= len(g.toes):
                clean_bonus = (g.max_strikes - g.strikes) * 250
                time_bonus = max(0, int((40.0 - g.timer) * 15))
                g.score += clean_bonus + time_bonus
                sfx("win", 1.0)
                end_run(g.score, f"5/5 {g.timer:.1f}S", True)
                return
            else:
                g.toe_idx += 1
                g.toe_timer = 0.0
                g.bite_x = -0.58
                g.vx = -0.25
                g.wobble = 0.0
        elif eff_x > (cur_nx - 0.06) and err_y < -0.075 and err_y > -0.32:
            sfx("chomp", 0.9)
            trigger_ew("EW! BIT SKIN!")
            return
        else:
            sfx("chomp", 0.85)
            g.shake = 0.08
            g.wobble = min(1.0, g.wobble + 0.16)
            if eff_x < cur_nx - nail_tol_x:
                trigger_popup("LEAN CLOSER!", 0xffe07d, 0.55)
            else:
                trigger_popup("MISSED NAIL!", 0xffb36b, 0.55)

def draw_environment():
    # Wooden floor
    plane(0, -1.45, -1.5, 16, 12, 0x261c1a, tex=True, uv=4)
    # Grimy living room back wall & baseboard
    cube(0.0, 0.8, -3.2, 12.0, 5.2, 0.2, 0x25242e)
    cube(0.0, -1.30, -3.08, 12.0, 0.28, 0.08, 0x362b26)
    # Dim moonlight window high on back-left wall (keeps behind-head dark for crisp silhouette)
    cube(-1.55, 1.05, -3.06, 0.92, 0.74, 0.05, 0x17151c)
    cube(-1.55, 1.05, -3.03, 0.78, 0.60, 0.04, 0x2f3b4a)
    cube(-1.55, 1.05, -3.01, 0.04, 0.60, 0.04, 0x17151c)
    cube(-1.55, 1.05, -3.01, 0.78, 0.04, 0.04, 0x17151c)

    # Worn footstool / ottoman on the right supporting the stranger's foot
    # Cushion top sits at y = -0.46
    ox = 1.28
    oz = 0.0
    # Wooden legs
    cyl(ox - 0.62, -1.45, oz + 0.36, 0.07, 0.52, 0x3b2418)
    cyl(ox + 0.62, -1.45, oz + 0.36, 0.07, 0.52, 0x3b2418)
    cyl(ox - 0.62, -1.45, oz - 0.36, 0.07, 0.52, 0x311e14)
    cyl(ox + 0.62, -1.45, oz - 0.36, 0.07, 0.52, 0x311e14)
    # Wood trim frame
    cube(ox, -0.88, oz, 1.56, 0.16, 0.96, 0x452b1c)
    # Upholstered stained cushion (main + rounded pillow top)
    cube(ox, -0.64, oz, 1.50, 0.34, 0.92, 0x5d3430)
    cube(ox, -0.50, oz, 1.44, 0.10, 0.86, 0x6c3e39)
    # Cushion seam / piping
    cube(ox, -0.54, oz + 0.45, 1.48, 0.03, 0.04, 0x482522)

def draw_foot_3d():
    now = t()

    # Gross sickly skin & nail palette
    skin_main   = 0xd8a382
    skin_hi     = 0xe5b797
    skin_sweat  = 0xeec6a6
    skin_shadow = 0xb67b5e
    skin_bruise = 0xb9746f
    grime_col   = 0x7e5f45
    callus_col  = 0xc1936b
    vein_col    = 0x5c7c74
    nail_bed    = 0xc46b6c
    nail_yellow = 0xdfd17c
    nail_crust  = 0xc5b256
    nail_lock   = 0xf5f59c
    nail_dirt   = 0x4d3927

    # --- LOWER LEG / SHIN / SOCK / ANKLE ---
    # Rolled-up frayed jeans cuff entering upper-right
    cube(1.86, 1.32, 0.02, 0.62, 0.58, 0.60, 0x32435c, rz=-7.0)
    cube(1.81, 1.04, 0.02, 0.66, 0.16, 0.64, 0x465a78, rz=-7.0)
    # Bare calf/shin
    cyl(1.72, 0.48, 0.0, 0.24, 0.64, skin_shadow)
    # Saggy pushed-down dirty tube sock bunched above ankle
    cyl(1.66, 0.18, 0.0, 0.25, 0.14, 0xc7c2b0)
    cyl(1.68, 0.30, 0.0, 0.265, 0.07, 0x7e3737)
    cyl(1.69, 0.37, 0.0, 0.255, 0.12, 0xbab49f)
    cyl(1.71, 0.47, 0.0, 0.27, 0.06, 0x385575)
    # Sweat stain on sock
    sphere(1.46, 0.30, 0.10, 0.10, 0xa89b72)

    # Ankle & smooth Achilles contour
    cyl(1.58, -0.22, 0.0, 0.19, 0.44, skin_main)
    sphere(1.60, -0.14, 0.0, 0.17, skin_shadow)
    sphere(1.46, -0.09, 0.0, 0.16, skin_main)
    # Lateral malleolus (outer ankle bone knob toward camera)
    sphere(1.53, -0.12, 0.19, 0.10, skin_hi)

    # --- HEEL (smooth rounded calcaneus resting on cushion top y=-0.46) ---
    sphere(1.58, -0.27, 0.0, 0.20, skin_main)
    sphere(1.57, -0.34, 0.07, 0.16, skin_shadow)
    # Dry cracked callus pad on heel
    sphere(1.55, -0.38, 0.02, 0.13, callus_col)
    cube(1.54, -0.44, 0.04, 0.18, 0.04, 0.20, grime_col)

    # --- INSTEP / DORSUM (smooth curved slope from ankle down to toe knuckles) ---
    cube(1.28, -0.17, 0.0, 0.56, 0.24, 0.46, skin_main, rz=22.0)
    cube(0.98, -0.29, 0.0, 0.56, 0.22, 0.52, skin_main, rz=13.0)
    sphere(1.30, -0.17, 0.02, 0.14, skin_hi)
    sphere(1.04, -0.26, 0.02, 0.15, skin_hi)
    sphere(0.84, -0.32, 0.0, 0.17, skin_main)

    # Subtle bluish-green veins meandering down the instep
    cube(1.18, -0.08, 0.17, 0.34, 0.018, 0.022, vein_col, rz=22.0)
    cube(0.96, -0.20, 0.18, 0.24, 0.016, 0.020, vein_col, rz=13.0)

    # --- RAISED ARCH & BALL OF FOOT ---
    # Arch curves visibly UP (bottom around y=-0.31) above cushion (y=-0.46)
    cube(1.24, -0.23, -0.02, 0.46, 0.13, 0.40, skin_shadow, rz=-5.0)
    cube(0.94, -0.33, 0.12, 0.38, 0.14, 0.24, skin_shadow, rz=-7.0)
    # Ball of foot resting on cushion (y = -0.46)
    sphere(0.78, -0.33, -0.16, 0.18, skin_main)
    sphere(0.78, -0.34, 0.02, 0.17, skin_main)
    sphere(0.80, -0.36, 0.20, 0.15, skin_shadow)
    # Dirty grime & callus smudge under ball of foot
    cube(0.80, -0.44, 0.02, 0.24, 0.04, 0.44, grime_col)
    sphere(0.76, -0.40, -0.12, 0.10, callus_col)

    # --- 5 DISTINCT SEGMENTED TOES ---
    for it in g.toes:
        is_active = (g.state == "play" and it.idx == g.toe_idx and not it.clipped)
        tw_x = 0.0
        tw_y = 0.0
        if is_active:
            tw_x, tw_y = get_toe_twitch(it, now)
        elif g.state == "play":
            tw_y = math.sin(now * 1.8 + it.phase) * 0.008
        elif g.state == "title" and it.idx == 0:
            tw_y = math.sin(now * 2.2) * 0.015

        bx = it.base_x + tw_x * 0.35
        by = it.ty + tw_y * 0.35
        tx = it.tip_x + tw_x
        ty = it.ty + tw_y
        tz = it.tz

        mid_x = lerp(bx, tx, 0.48)
        mid_y = lerp(by, ty, 0.48) + it.r_tip * 0.16
        seg_len = abs(bx - tx)

        # 1) Base phalanx connecting ball to knuckle (rounded & tapered)
        cube(lerp(bx, mid_x, 0.5), lerp(by, mid_y, 0.5), tz, seg_len * 0.58, it.r_base * 1.48, it.r_base * 1.46, skin_main)
        # 2) Swollen middle knuckle joint + dark skin wrinkle + toe hairs
        sphere(mid_x, mid_y, tz, it.r_base * 0.90, skin_bruise)
        cube(mid_x, mid_y + it.r_base * 0.80, tz, 0.045, 0.020, it.r_base * 1.2, skin_shadow)
        if it.idx <= 2:
            cube(mid_x + 0.01, mid_y + it.r_base * 0.98, tz + 0.01, 0.010, 0.038, 0.010, 0x261812, rz=-20.0)
            cube(mid_x - 0.02, mid_y + it.r_base * 0.95, tz - 0.02, 0.009, 0.032, 0.009, 0x261812, rz=15.0)

        # 3) Distal toe shaft & plump fleshy rounded toe pad (TOE SKIN!)
        cube(lerp(mid_x, tx, 0.55), lerp(mid_y, ty, 0.55), tz, seg_len * 0.52, it.r_tip * 1.48, it.r_tip * 1.46, skin_main)
        sphere(tx, ty, tz, it.r_tip, skin_hi)
        # Plump sweaty underside toe pad clearly visible below the nail!
        sphere(tx + 0.01, ty - it.r_tip * 0.34, tz, it.r_tip * 0.86, skin_sweat)

        # 4) Recessed pink-purple nail bed + crusty cuticle on top of tip
        bed_x = tx + it.r_tip * 0.44
        bed_y = ty + it.r_tip * 0.70
        cube(bed_x, bed_y, tz, it.r_tip * 1.15, 0.032, it.r_tip * 1.24, nail_bed)
        cube(bed_x + it.r_tip * 0.58, bed_y + 0.006, tz, 0.032, 0.024, it.r_tip * 1.22, callus_col)

        # 5) Thick yellowed/crusty protruding toenail + dark grime underneath!
        if not it.clipped:
            ncol = nail_lock if (is_active and g.locked) else nail_yellow
            plate_w = it.r_tip * 0.78 + it.overhang
            plate_cx = (tx + it.r_tip * 0.76) - plate_w * 0.5
            ny = ty + it.r_tip * 0.78
            # Main thick yellow nail plate curving slightly down at tip
            cube(plate_cx, ny, tz, plate_w, 0.032, it.r_tip * 1.20, ncol, rz=4.0)
            ov_x = tx - it.overhang * 0.52
            cube(ov_x, ny - 0.008, tz, it.overhang * 0.88, 0.036, it.r_tip * 1.14, nail_crust, rz=9.0)
            # Dark dirt/toe-jam tucked under the nail overhang
            cube(ov_x + 0.015, ny - 0.028, tz, it.overhang * 0.72, 0.020, it.r_tip * 0.96, nail_dirt)

            if is_active:
                pulse = 0.5 + 0.5 * math.sin(now * 7.5)
                mcol = 0x7eff9b if g.locked else (0xff5c5c if g.skin_warn else 0xffe266)
                cube(ov_x, ny + 0.13 + pulse * 0.03, tz, 0.045, 0.045, 0.045, mcol, ry=now * 160.0)
        else:
            cube(tx + it.r_tip * 0.12, bed_y + 0.008, tz, 0.042, 0.026, it.r_tip * 1.12, 0xeee5be)

    # --- GREEN STINK-WISP PARTICLES ---
    for w in g.wisps:
        f = clamp(w.life / w.max_life, 0.0, 1.0)
        sphere(w.x, w.y, w.z, w.r * (0.45 + f * 0.75), w.col)

    # --- FLYING CLIPPED NAIL SHARDS ---
    for s in g.shards:
        cube(s.x, s.y, s.z, s.d, 0.035, s.w, 0xf2e49a, rx=s.rx, ry=s.ry, rz=s.rz)

def draw_player_3d():
    now = t()
    bx = g.bite_x + g.wobble_x
    by = g.bite_y + g.wobble_y
    bz = g.head_z

    # Head center closely tracks the mouth so face/jaw/skull form one cohesive profile
    hx = bx - 0.36
    hy = by + 0.13

    # Jaw opening height (half-gap from mouth center)
    jaw_open = 0.11
    if g.chomp_t > 0.0:
        p = g.chomp_t / 0.24
        jaw_open = 0.11 * abs(math.cos(p * 3.14159)) * 0.22
    elif g.ew_t > 0.0:
        jaw_open = 0.16
    elif bx > -0.38:
        jaw_open = 0.13 + math.sin(now * 3.5) * 0.012
    else:
        jaw_open = 0.10 + math.sin(now * 2.5) * 0.010

    p_skin   = 0xdca586
    p_shade  = 0xb87e64
    p_bag    = 0x9b6b64
    hair_col = 0x221915
    lip_col  = 0xc74458 if g.ew_t > 0 else 0xb84c5e
    lip_wet  = 0xf07e90
    tooth_y  = 0xb8ffc4 if (g.state == "play" and g.locked) else (0xffb2b2 if g.skin_warn else 0xf4ebaa)

    # --- HUNCHED SHOULDER, HOODIE COLLAR & NECK ---
    sphere(hx - 0.68, hy - 0.84, bz, 0.54, 0x2a3545)
    cube(hx - 0.74, hy - 1.15, bz, 1.02, 0.70, 0.78, 0x263040)
    sphere(hx - 0.36, hy - 0.50, bz, 0.26, 0x3b485c)
    # Forward-leaning neck connecting shoulder up into skull
    cube(hx - 0.20, hy - 0.26, bz, 0.30, 0.42, 0.34, p_shade, rz=-24.0)

    # --- HEAD / CRANIUM ---
    sphere(hx - 0.06, hy + 0.08, bz, 0.39, p_skin)
    # Messy greasy dark hair on crown, back, and scruffy bangs
    sphere(hx - 0.12, hy + 0.20, bz, 0.37, hair_col)
    cube(hx + 0.06, hy + 0.40, bz, 0.32, 0.12, 0.44, hair_col, rz=-10.0)
    cube(hx - 0.32, hy + 0.12, bz, 0.22, 0.38, 0.42, hair_col, rz=12.0)
    cube(hx + 0.20, hy + 0.33, bz + 0.06, 0.16, 0.09, 0.24, hair_col, rz=-24.0)

    # Ear on camera-facing side of head
    sphere(hx - 0.14, hy + 0.04, bz + 0.36, 0.09, p_shade)

    # --- FOREHEAD, CHEEK, NOSE & INTENSE CREEPING EYE ---
    cube(hx + 0.14, hy + 0.11, bz, 0.24, 0.26, 0.40, p_skin)
    # Nose jutting clearly out ABOVE the upper lip
    cube(bx - 0.04, hy + 0.08, bz, 0.18, 0.080, 0.12, p_skin, rz=-22.0)
    sphere(bx + 0.04, hy + 0.045, bz, 0.044, p_skin)

    # Camera-side eye & furrowed brow staring straight at the toenail
    eye_x = hx + 0.19
    eye_y = hy + 0.18
    eye_z = bz + 0.21
    cube(eye_x, eye_y - 0.052, eye_z + 0.01, 0.12, 0.036, 0.07, p_bag)
    cube(eye_x + 0.01, eye_y + 0.058, eye_z + 0.03, 0.14, 0.030, 0.07, hair_col, rz=-12.0)
    if g.ew_t > 0.0:
        cube(eye_x + 0.02, eye_y, eye_z + 0.03, 0.11, 0.024, 0.06, 0x3b221e, rz=10.0)
    else:
        sphere(eye_x, eye_y, eye_z, 0.058, 0xf2eee4)
        sphere(eye_x + 0.042, eye_y - 0.005, eye_z + 0.025, 0.026, 0x181416)

    if g.wobble > 0.38:
        sphere(hx + 0.06, hy + 0.27, bz + 0.30, 0.030, 0x9ce2ff)

    # --- OPEN MOUTH CAVITY & JAW SIDE CHEEK ---
    # Rear cheek bridge behind the open mouth (keeps side profile of mouth wide open!)
    cube(bx - 0.18, by - 0.03, bz, 0.16, 0.22, 0.34, p_skin)
    # Recessed dark mouth interior
    cube(bx - 0.07, by, bz, 0.11, jaw_open * 1.40 + 0.04, 0.18, 0x380b14)
    # Pink tongue visible inside open mouth
    cube(bx - 0.05, by - jaw_open * 0.26, bz, 0.09, 0.038, 0.13, 0xd46a7a)

    # --- UPPER LIP & YELLOWING UPPER TEETH (clearly visible from the side!) ---
    up_lip_y = by + jaw_open * 0.65 + 0.032
    up_tooth_y = up_lip_y - 0.042
    # Upper incisors jutting down right at bite point
    cube(bx - 0.005, up_tooth_y, bz, 0.042, 0.055, 0.18, tooth_y)
    cube(bx + 0.010, up_tooth_y, bz + 0.04, 0.018, 0.054, 0.015, 0x9c8c56)
    cube(bx + 0.010, up_tooth_y, bz - 0.04, 0.018, 0.054, 0.015, 0x9c8c56)
    # Wet upper lip sitting neatly above upper teeth
    cube(bx - 0.03, up_lip_y + 0.012, bz, 0.11, 0.042, 0.22, p_skin)
    cube(bx - 0.005, up_lip_y - 0.004, bz, 0.065, 0.036, 0.21, lip_col, rz=-6.0)
    cube(bx + 0.012, up_lip_y + 0.004, bz + 0.05, 0.036, 0.016, 0.12, lip_wet)

    # --- HINGED LOWER LIP, YELLOWING LOWER TEETH & ROUNDED CHIN ---
    lo_lip_y = by - jaw_open * 0.65 - 0.032
    lo_tooth_y = lo_lip_y + 0.040
    # Lower teeth jutting up
    cube(bx - 0.008, lo_tooth_y, bz, 0.038, 0.050, 0.16, tooth_y)
    # Wet lower lip sitting neatly below lower teeth
    cube(bx - 0.005, lo_lip_y + 0.004, bz, 0.065, 0.036, 0.20, lip_col, rz=7.0)
    cube(bx + 0.012, lo_lip_y - 0.002, bz + 0.05, 0.034, 0.016, 0.11, lip_wet)
    # Rounded chin & sloped jawline connecting back cleanly to neck
    sphere(bx - 0.05, lo_lip_y - 0.045, bz, 0.082, p_skin)
    cube(bx - 0.17, lo_lip_y - 0.048, bz, 0.23, 0.085, 0.30, p_skin, rz=-15.0)
    cube(bx - 0.14, lo_lip_y - 0.066, bz, 0.19, 0.045, 0.31, 0x9c725c, rz=-15.0)

def draw_hud():
    # Subtle bite-point alignment ticks projected at the player's teeth
    if g.state == "play":
        sx, sy = project_point(g.bite_x + g.wobble_x, g.bite_y + g.wobble_y, g.head_z)
        rc = 0x7eff9b if g.locked else (0xff5c5c if g.skin_warn else 0xc8d2e0)
        d = 9 if g.locked else 12
        rect(sx - d, sy - d, 4, 1, rc)
        rect(sx - d, sy - d, 1, 4, rc)
        rect(sx + d - 4, sy - d, 4, 1, rc)
        rect(sx + d, sy - d, 1, 4, rc)
        rect(sx - d, sy + d, 4, 1, rc)
        rect(sx - d, sy + d - 3, 1, 4, rc)
        rect(sx + d - 4, sy + d, 4, 1, rc)
        rect(sx + d, sy + d - 3, 1, 4, rc)

    # Top-left HUD pill: Toe progress & score
    rect(6, 4, 118, 22, 0xb8120814)
    toe = g.toes[g.toe_idx] if g.toe_idx < len(g.toes) else g.toes[-1]
    text(f"TOE {g.toe_idx + 1}/5 {toe.name}", 10, 7, 0xffe484, small=True)
    text(f"SCORE {g.score}", 10, 16, 0xffffff, small=True)

    # Top-center status pill: LOCKED / CAREFUL / STEADY WOBBLE bar
    rect(130, 4, 62, 22, 0xb8120814)
    text("WOBBLE", 134, 6, 0xd0d6e4, small=True)
    rect(134, 15, 54, 7, 0x1c1824)
    wf = int(clamp(g.wobble, 0.0, 1.0) * 52)
    wcol = 0x54d878 if g.wobble < 0.4 else (0xffc84a if g.wobble < 0.72 else 0xff4654)
    if wf > 0:
        rect(135, 16, wf, 5, wcol)

    # Top-right HUD pill: Strikes (EW meter) & timer
    rect(198, 4, 116, 22, 0xb8120814)
    text("EW:", 202, 7, 0x9ef784, small=True)
    for i in range(g.max_strikes):
        bx = 218 + i * 14
        filled = i < g.strikes
        rect(bx, 7, 11, 8, 0x261a26)
        if filled:
            rect(bx + 1, 8, 9, 6, 0x62e04a)
            text("X", bx + 4, 7, 0x101810, small=True)
        else:
            rect(bx + 1, 8, 9, 6, 0x3b2c3b)
    text(f"{g.timer:.1f}s", 268, 7, 0xd8dce8, small=True)
    text(f"CLIPPED {g.clipped}/5", 202, 16, 0xb8f0c8, small=True)

    if g.state == "play":
        if g.locked:
            ctext("CHOMP! [SPACE / CLICK]", 31, 0x8ef7a8, small=True)
        elif g.skin_warn:
            ctext("WATCH THE SKIN!", 31, 0xff6e6e, small=True)

    # Floating popup feedback
    if g.popup_t > 0.0 and g.popup_text:
        ctext(g.popup_text, 48, g.popup_col, small=False)

    # Bottom control hint bar
    if g.state == "play":
        rect(0, 229, 320, 11, 0xb8100810)
        ctext("MOUSE/WASD:AIM & LEAN   SPACE/CLICK:CHOMP", 231, 0xdcd4e0, small=True)

def draw_title_overlay():
    # Compact top & bottom strips so the entire side-view face & foot scene stays unobstructed!
    rect(26, 6, 268, 34, 0xb0120a16)
    rect(26, 6, 268, 2, 0xe86b7d)
    ctext("BOTTOM FEEDER", 12, 0xffea8a, small=False)
    ctext("BITE THE STRANGER'S NAILS. DON'T TOUCH TOE SKIN.", 28, 0xff9eab, small=True)

    rect(26, 200, 268, 34, 0xb0120a16)
    rect(26, 232, 268, 2, 0xe86b7d)
    ctext("MOUSE/WASD:AIM & LEAN   SPACE/CLICK:CHOMP", 205, 0xc8dcf4, small=True)
    pulse_col = 0x9ef7b0 if (int(t() * 4.0) % 2 == 0) else 0xffe47a
    ctext("PRESS SPACE OR CLICK TO START", 218, pulse_col, small=False)

def draw_over_overlay():
    rect(28, 52, 264, 136, 0xd4120a16)
    border = 0x7eff9b if g.won else 0xff5a66
    rect(30, 54, 260, 2, border)
    rect(30, 184, 260, 2, border)
    if g.won:
        ctext("PEDICURE COMPLETE!", 64, 0x8ef7a8, small=False)
        ctext("ALL 5 TOENAILS CLEANLY CLIPPED!", 84, 0xfff0a0, small=True)
    else:
        ctext("GROSS OUT!", 64, 0xff6b78, small=False)
        ctext("TOO MUCH TOE SKIN ON YOUR LIPS!", 84, 0x9ef784, small=True)
    if not challenge_mode():
        ctext(f"SCORE: {g.score}   BEST: {g.best}", 106, 0xffffff, small=False)
    else:
        ctext(f"SCORE: {g.score}", 106, 0xffffff, small=False)
    ctext(f"TOES CLIPPED: {g.clipped}/5   TIME: {g.timer:.1f}s", 126, 0xd6d2e0, small=True)
    ctext(f"SKIN STRIKES: {g.strikes}/{g.max_strikes}", 138, 0xffb3b3, small=True)
    if not challenge_mode():
        pulse_col = 0xffe47a if (int(t() * 4.0) % 2 == 0) else 0x9ef7b0
        ctext("PRESS SPACE OR R TO PLAY AGAIN", 162, pulse_col, small=True)

def _draw():
    cls(0x1b171f)
    fog(0x1b171f, 8, 20)
    light(-0.35, 0.72, 0.68, ambient=0.56)

    sx = (rnd(2.0) - 1.0) * g.shake * 0.22 if g.shake > 0 else 0.0
    sy = (rnd(2.0) - 1.0) * g.shake * 0.22 if g.shake > 0 else 0.0
    cam(CAM_X + sx, CAM_Y + sy, CAM_Z, CAM_TX + sx, CAM_TY + sy, CAM_TZ, CAM_FOV)

    draw_environment()
    draw_foot_3d()
    draw_player_3d()

    if g.flash_t > 0.0:
        rect(0, 0, 320, 240, g.flash_col)

    if g.state == "title":
        draw_title_overlay()
    elif g.state == "verb":
        ui_verb_flash("EAT IT!", "CHOMP THE TOENAILS, AVOID SKIN!", g.verb_t / 0.9)
    elif g.state == "play":
        draw_hud()
    elif g.state == "over":
        draw_hud()
        draw_over_overlay()
