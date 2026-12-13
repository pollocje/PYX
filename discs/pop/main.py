# POP
import math
from pyx_ui import ui_verb_flash
from pyx_score import quick_score, fmt_detail


class Obj:
    pass


g = Obj()
g.best = 0

# Victim pimple anchor on right cheek (facing pusher)
PIMP_X = -0.26
PIMP_Y = -0.22
PIMP_Z = 0.94

# Pusher target eye base position (leaning in from right)
EYE_BASE_X = 1.28
EYE_BASE_Y = 0.42
EYE_Z = 0.56
AIM_Z = EYE_Z + 0.32

EYE_RADIUS = 0.38
PUPIL_RADIUS = 0.18
BLOB_COUNT = 14


def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def lerp(a, b, t):
    return a + (b - a) * t


def hypot(a, b):
    return math.sqrt(a * a + b * b)


def lerp_col(c1, c2, t):
    t = clamp(t, 0.0, 1.0)
    r1, g1, b1 = (c1 >> 16) & 255, (c1 >> 8) & 255, c1 & 255
    r2, g2, b2 = (c2 >> 16) & 255, (c2 >> 8) & 255, c2 & 255
    r = int(r1 + (r2 - r1) * t)
    gr = int(g1 + (g2 - g1) * t)
    b = int(b1 + (b2 - b1) * t)
    return (r << 16) | (gr << 8) | b


def ctext(s, y, col, small=False):
    cw = 4 if small else 7
    x = int(160 - len(s) * cw * 0.5)
    text(s, x + 1, y + 1, 0x080a10, small=small)
    text(s, x, y, col, small=small)


def world_to_screen(wx, wy, wz, cx, cy, cz, fov):
    dz = cz - wz
    if dz < 0.1:
        dz = 0.1
    hh = dz * math.tan(fov * 0.5 * math.pi / 180.0)
    scale = 120.0 / hh
    sx = 160.0 + (wx - cx) * scale
    sy = 120.0 - (wy - cy) * scale
    return sx, sy


def screen_to_world_aim(mx, my):
    # Inverse projection at AIM_Z for play camera (0.0, 0.05, 4.95, fov=48)
    dz = 4.95 - AIM_Z
    hh = dz * math.tan(24.0 * math.pi / 180.0)
    scale = 120.0 / hh
    wx = (mx - 160.0) / scale
    wy = 0.05 + (120.0 - my) / scale
    return clamp(wx, 0.25, 2.30), clamp(wy, -0.55, 1.25)


def draw_crosshair(x, y, r, col):
    ix = int(x)
    iy = int(y)
    rect(ix - r, iy, r * 2 + 1, 1, col)
    rect(ix, iy - r, 1, r * 2 + 1, col)


def draw_box_outline(x, y, w, h, col):
    ix = int(x)
    iy = int(y)
    iw = int(w)
    ih = int(h)
    rect(ix, iy, iw, 1, col)
    rect(ix, iy + ih - 1, iw, 1, col)
    rect(ix, iy, 1, ih, col)
    rect(ix + iw - 1, iy, 1, ih, col)


def reset_play_vars():
    g.pressure = 0.0
    g.squeeze_amt = 0.0
    g.squeezing = False
    g.was_squeezing = False
    g.sq_sfx_t = 0.0

    # Pimple aim target on the right side near the pusher's eye
    g.aim_x = EYE_BASE_X - 0.35 + (rnd(1.0) - 0.5) * 0.40
    g.aim_y = EYE_BASE_Y - 0.12 + (rnd(1.0) - 0.5) * 0.30

    # Pusher's leaning/drifting eye offset
    g.eye_ox = 0.0
    g.eye_oy = 0.0
    g.drift_t = rnd(6.283)
    g.flinch_t = 0.0

    # Pusher blink cycle (fair squint telegraph before closing)
    g.blink_cd = 2.0 + rnd(1.0)
    g.blink_warn = 0.0
    g.blink_t = 0.0
    g.eye_blocked = False

    # Pre-pop ooze drip
    g.ooze_drop = 0.0

    # Cutscene / post-pop state
    g.cut_t = 0.0
    g.cut_dur = 3.10
    g.blobs = []
    g.bloods = []
    g.splats = []
    g.drips = []
    g.eye_hits = 0
    g.pupil_hits = 0
    g.lid_blocks = 0
    g.sweet_pop = False
    g.eyelid_twitch = 0.0
    g.eye_goo = 0.0
    g.popped = False

    g.last_mx = mouse_x()
    g.last_my = mouse_y()


def start_run():
    if challenge_mode():
        seed_rnd(challenge_seed())
    else:
        seed_rnd(int(t() * 1000) + 17)
    g.state = "play"
    g.submitted = False
    g.score = 0
    g.pct = 0
    g.timer = 0.0
    g.over_t = 0.0
    g.over_delay = 0.0
    g.detail = ""
    g.report_line = ""
    reset_play_vars()


def end_run(norm_score, pct, detail, report_line=""):
    g.state = "over"
    g.over_t = t()
    g.pct = int(clamp(pct, 0, 100))
    g.score = quick_score(norm_score)
    g.detail = fmt_detail(detail)
    g.report_line = report_line if report_line else g.detail
    g.over_delay = 0.55
    if g.score > g.best:
        g.best = g.score
    if not g.submitted:
        g.submitted = True
        challenge_submit(g.score, g.detail)
    sfx("fanfare", 0.8)


def trigger_pop(sweet):
    g.state = "cutscene"
    g.cut_t = 0.0
    g.popped = True
    g.sweet_pop = sweet
    g.blobs = []
    g.bloods = []
    g.splats = []
    g.drips = []
    g.eye_hits = 0
    g.pupil_hits = 0
    g.lid_blocks = 0
    g.eye_goo = 0.0

    ex = EYE_BASE_X + g.eye_ox
    ey = EYE_BASE_Y + g.eye_oy
    g.locked_ex = ex
    g.locked_ey = ey
    g.eye_blocked = g.blink_t > 0.04

    # Sweet spot fires a focused laser rope; 100% max blowout sprays wilder
    scatter = 0.065 if sweet else 0.22
    recoil_y = 0.0 if sweet else 0.07

    for i in range(BLOB_COUNT):
        b = Obj()
        b.delay = 0.08 + i * 0.048
        b.dur = 1.05 + (i % 3) * 0.05
        b.done = False
        ang = rnd(6.283)
        rad = rnd(1.0) * scatter
        b.lx = g.aim_x + math.cos(ang) * rad
        b.ly = g.aim_y + math.sin(ang) * rad + recoil_y
        b.r = 0.078 + (0.028 if i < 4 else 0.0) + rnd(0.032)
        b.arc_h = 0.44 + rnd(0.16)
        b.arc_z = 1.15 + rnd(0.30)
        b.col = 0xf6ef7c if (i % 3 != 0) else 0xe6f268
        b.hit_val = 0.0
        g.blobs.append(b)

    # Chunky crimson blood specks & watery serum droplets
    for i in range(10):
        bl = Obj()
        bl.delay = 0.06 + i * 0.055
        bl.dur = 0.92 + rnd(0.32)
        bl.done = False
        ang = rnd(6.283)
        rad = rnd(1.0) * (scatter + 0.14)
        bl.lx = g.aim_x + math.cos(ang) * rad
        bl.ly = g.aim_y + math.sin(ang) * rad + recoil_y
        bl.r = 0.032 + rnd(0.022)
        bl.arc_h = 0.38 + rnd(0.24)
        bl.arc_z = 1.10 + rnd(0.35)
        bl.is_blood = (i % 2 == 0)
        g.bloods.append(bl)

    sfx("pop", 1.0)


def _init():
    psx(1, 1)
    g.state = "title"
    g.verb_t = 0.0
    g.over_t = 0.0
    g.submitted = False
    g.score = 0
    g.pct = 0
    g.timer = 0.0
    g.over_delay = 0.0
    g.detail = ""
    g.report_line = ""
    reset_play_vars()
    if challenge_mode():
        start_run()
        g.state = "verb"
        g.verb_t = 0.0


def update_title(d):
    g.timer += d
    g.pressure = 42.0 + math.sin(g.timer * 3.0) * 20.0
    g.squeeze_amt = 0.55 + math.sin(g.timer * 3.0) * 0.25
    g.squeezing = True
    g.eye_ox = math.sin(g.timer * 1.3) * 0.10
    g.eye_oy = math.cos(g.timer * 1.7) * 0.08
    g.ooze_drop = (g.timer * 0.35) % 1.0

    g.blink_cd -= d
    if g.blink_cd <= 0.0:
        g.blink_t = 0.22
        g.blink_cd = 2.4
    if g.blink_t > 0.0:
        g.blink_t = max(0.0, g.blink_t - d)

    if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
        start_run()


def update_play(d):
    g.timer += d

    if g.timer >= 30.0:
        end_run(0.0, 0, "TIMED OUT", "Timed out before popping")
        return

    # 1. Squeeze input: Space / Z / J / Left Mouse
    sq = key("space") or key("z") or key("j") or mouse_btn(0)
    g.squeezing = sq

    if sq:
        g.squeeze_amt = min(1.0, g.squeeze_amt + d * 6.5)
        rate = 33.0 if g.pressure < 76.0 else 25.0
        g.pressure = min(100.0, g.pressure + rate * d)
        g.sq_sfx_t -= d
        if g.sq_sfx_t <= 0.0:
            sfx("squeeze", 0.45 + 0.35 * (g.pressure / 100.0))
            g.sq_sfx_t = 0.22 - 0.10 * (g.pressure / 100.0)
        if g.pressure >= 100.0:
            trigger_pop(False)
            return
    else:
        g.squeeze_amt = max(0.0, g.squeeze_amt - d * 5.0)
        if g.was_squeezing and g.pressure >= 78.0:
            trigger_pop(True)
            return
        g.pressure = max(0.0, g.pressure - 22.0 * d)
        g.sq_sfx_t = 0.0

    g.was_squeezing = sq

    # Pre-pop ooze drip when pressure climbs
    if g.pressure > 42.0:
        g.ooze_drop = (g.ooze_drop + d * (0.25 + 0.65 * (g.pressure / 100.0))) % 1.0
    else:
        g.ooze_drop = 0.0

    # 2. Aim squeeze angle: WASD / Arrows or Mouse
    ax_in = 0.0
    ay_in = 0.0
    if key("a") or key("left"):
        ax_in -= 1.0
    if key("d") or key("right"):
        ax_in += 1.0
    if key("w") or key("up"):
        ay_in += 1.0
    if key("s") or key("down"):
        ay_in -= 1.0

    aim_spd = 1.65
    g.aim_x = clamp(g.aim_x + ax_in * aim_spd * d, 0.25, 2.30)
    g.aim_y = clamp(g.aim_y + ay_in * aim_spd * d, -0.55, 1.25)

    mx = mouse_x()
    my = mouse_y()
    if abs(mx - g.last_mx) > 0.75 or abs(my - g.last_my) > 0.75:
        if ax_in == 0.0 and ay_in == 0.0:
            wx, wy = screen_to_world_aim(mx, my)
            g.aim_x = lerp(g.aim_x, wx, clamp(d * 16.0, 0.0, 1.0))
            g.aim_y = lerp(g.aim_y, wy, clamp(d * 16.0, 0.0, 1.0))
    g.last_mx = mx
    g.last_my = my

    # 3. Pusher's drifting, leaning, blinking eye
    p_norm = g.pressure / 100.0
    g.drift_t += d * (1.25 + p_norm * 0.95)
    target_ox = math.sin(g.drift_t * 1.1) * 0.22 + math.sin(g.drift_t * 2.3) * 0.06
    target_oy = math.cos(g.drift_t * 1.55) * 0.19 + math.sin(g.drift_t * 0.7) * 0.05

    if sq and g.pressure > 62.0 and rnd(1.0) < d * 1.3:
        g.flinch_t = 0.14
    if g.flinch_t > 0.0:
        g.flinch_t = max(0.0, g.flinch_t - d)
        target_ox += math.sin(g.timer * 38.0) * 0.06
        target_oy += math.cos(g.timer * 42.0) * 0.05

    g.eye_ox = lerp(g.eye_ox, target_ox, clamp(d * 6.0, 0.0, 1.0))
    g.eye_oy = lerp(g.eye_oy, target_oy, clamp(d * 6.0, 0.0, 1.0))

    # Fair blink cycle: countdown -> 0.30s squint warning -> 0.38s closed blink
    if g.blink_t > 0.0:
        g.blink_t = max(0.0, g.blink_t - d)
    elif g.blink_warn > 0.0:
        g.blink_warn = max(0.0, g.blink_warn - d)
        if g.blink_warn <= 0.0:
            g.blink_t = 0.38
            g.blink_cd = 2.0 - p_norm * 0.45 + rnd(1.1)
    else:
        g.blink_cd -= d
        if g.blink_cd <= 0.0:
            g.blink_warn = 0.30


def update_cutscene(d):
    g.cut_t += d
    g.eyelid_twitch = max(0.0, g.eyelid_twitch - d * 1.9)

    ex = g.locked_ex
    ey = g.locked_ey

    for b in g.blobs:
        if b.done:
            continue
        elapsed = g.cut_t - b.delay
        if elapsed >= b.dur:
            b.done = True
            dist = hypot(b.lx - ex, b.ly - ey)
            in_eye = dist <= EYE_RADIUS

            sp = Obj()
            sp.x = b.lx
            sp.y = b.ly
            sp.z = (EYE_Z + 0.38) if in_eye else (EYE_Z + 0.22)
            sp.r = b.r * 1.22
            sp.in_eye = in_eye and (not g.eye_blocked)
            sp.col = b.col
            g.splats.append(sp)

            dr = Obj()
            dr.x = b.lx
            dr.y = b.ly
            dr.z = sp.z + 0.03
            dr.r = b.r * 0.68
            dr.vy = -0.15 - rnd(0.14)
            dr.col = b.col
            g.drips.append(dr)

            if in_eye and not g.eye_blocked:
                if dist <= PUPIL_RADIUS:
                    b.hit_val = 1.0
                    g.pupil_hits += 1
                else:
                    b.hit_val = 0.88
                g.eye_hits += 1
                g.eyelid_twitch = 0.45
                g.eye_goo = min(1.0, g.eye_goo + 0.13)
                sfx("splat_eye", 0.9)
            elif in_eye and g.eye_blocked:
                b.hit_val = 0.25
                g.lid_blocks += 1
                g.eyelid_twitch = 0.30
                sfx("splat_miss", 0.7)
            else:
                b.hit_val = 0.0
                sfx("splat_miss", 0.55)

    for bl in g.bloods:
        if bl.done:
            continue
        elapsed = g.cut_t - bl.delay
        if elapsed >= bl.dur:
            bl.done = True
            dist = hypot(bl.lx - ex, bl.ly - ey)
            sp = Obj()
            sp.x = bl.lx
            sp.y = bl.ly
            sp.z = (EYE_Z + 0.39) if dist <= EYE_RADIUS else (EYE_Z + 0.23)
            sp.r = bl.r * 1.3
            sp.in_eye = dist <= EYE_RADIUS
            sp.col = 0xa8161e if bl.is_blood else 0xd9e060
            g.splats.append(sp)

    for dr in g.drips:
        dr.y += dr.vy * d
        dr.vy -= 0.10 * d

    if g.cut_t >= g.cut_dur:
        total_val = 0.0
        for b in g.blobs:
            total_val += b.hit_val
        norm_val = clamp(total_val / BLOB_COUNT, 0.0, 1.0)
        pct = int(round(norm_val * 100.0))
        mode_tag = "SWEET SPOT" if g.sweet_pop else "MAX BLOWOUT"
        short_tag = "SWT" if g.sweet_pop else "MAX"
        if g.eye_blocked and g.lid_blocks > 0:
            detail = f"{g.eye_hits}/{BLOB_COUNT} BLINK"
            report_line = f"{g.lid_blocks} blocked by blink! ({mode_tag})"
        else:
            detail = f"{g.eye_hits}/{BLOB_COUNT} {short_tag}"
            report_line = f"{g.eye_hits}/{BLOB_COUNT} globs in eye ({mode_tag})"
        end_run(norm_val, pct, detail, report_line)


def _update():
    d = min(dt(), 0.05)
    if g.state == "title":
        update_title(d)
        return
    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "play"
        return
    if g.state == "play":
        update_play(d)
        return
    if g.state == "cutscene":
        update_cutscene(d)
        return
    if g.state == "over":
        g.timer += d
        if g.over_delay > 0.0:
            g.over_delay = max(0.0, g.over_delay - d)
        if not challenge_mode() and (t() - g.over_t) > 0.55:
            if btnp(4) or mouse_btnp(0) or keyp("r") or keyp("space") or keyp("enter"):
                start_run()


def draw_bathroom_bg():
    # Tiled bathroom mirror wall behind both faces
    cube(0.0, 0.0, -3.4, 14.0, 10.0, 0.25, 0x1b2d3d)
    for ix in range(-5, 6):
        cube(ix * 1.1, 0.0, -3.24, 0.05, 9.0, 0.05, 0x284157)
    for iy in range(-4, 5):
        cube(0.0, iy * 1.1, -3.24, 13.0, 0.05, 0.05, 0x284157)
    # Mirror bevel frame on outer edges & vanity light bar at top
    cube(0.0, 2.55, -2.9, 10.0, 0.24, 0.22, 0x5c7082)
    cube(0.0, 2.38, -2.78, 8.2, 0.12, 0.14, 0xd8ecf8)
    cube(-3.45, 0.0, -2.9, 0.24, 6.0, 0.22, 0x5c7082)
    cube(3.45, 0.0, -2.9, 0.24, 6.0, 0.22, 0x5c7082)


def draw_victim_face(p_norm, squeeze_amt, shake_x, shake_y):
    vx = -1.14 + shake_x
    vy = -0.04 + shake_y - squeeze_amt * 0.04
    vz = -0.35

    skin_base = 0xf0be97
    skin_flush = 0xe87368
    head_col = lerp_col(skin_base, skin_flush, clamp(p_norm * 0.45 + squeeze_amt * 0.15, 0.0, 0.65))
    ear_col = lerp_col(0xe4aa80, 0xe85a50, clamp(p_norm * 0.55, 0.0, 0.7))
    skin_sh = lerp_col(head_col, 0xb87656, 0.35)
    hair_col = 0x4b2e1b

    # Neck & t-shirt collar
    cyl(vx - 0.08, vy - 2.35, vz - 0.15, 0.58, 1.35, skin_sh)
    cube(vx - 0.08, vy - 2.15, vz - 0.12, 2.50, 1.05, 0.92, 0x3b6ea5)
    cube(vx - 0.08, vy - 1.62, vz + 0.14, 1.24, 0.20, 0.64, 0xe8f0f8)

    # Sculpted rounded cranium + jaw/chin (blow-it-2 style)
    sphere(vx, vy + 0.08, vz, 1.32, head_col)
    sphere(vx + 0.08, vy - 0.62, vz + 0.32, 0.86, head_col)

    # Ears
    sphere(vx - 1.25, vy + 0.12, vz - 0.15, 0.30, ear_col)
    sphere(vx + 1.15, vy + 0.10, vz - 0.48, 0.24, ear_col)

    # Layered messy hair on top & sides
    sphere(vx - 0.04, vy + 1.18, vz - 0.04, 0.84, hair_col)
    sphere(vx - 0.78, vy + 0.94, vz - 0.02, 0.54, hair_col)
    sphere(vx + 0.68, vy + 0.95, vz - 0.12, 0.50, hair_col)
    cube(vx + 0.16, vy + 1.06, vz + 0.68, 0.98, 0.24, 0.34, hair_col, 0.10, 0.10, -0.16)
    cube(vx - 0.45, vy + 1.08, vz + 0.64, 0.55, 0.22, 0.30, hair_col, 0.08, -0.10, 0.18)

    # Sculpted Cheeks (right cheek swells around pimple)
    cheek_l_col = lerp_col(head_col, 0xf0887e, 0.22 + p_norm * 0.20)
    cheek_r_col = lerp_col(head_col, 0xe65c55, 0.25 + p_norm * 0.35)
    sphere(vx - 0.54, vy - 0.22, vz + 0.92, 0.42, cheek_l_col)
    sphere(vx + 0.72, vy - 0.22, vz + 0.92, 0.44 + p_norm * 0.04, cheek_r_col)

    # --- VICTIM WINCING EYES & FURROWED BROWS ---
    wince = clamp(0.24 + squeeze_amt * 0.52 + p_norm * 0.26, 0.0, 0.92)
    if g.popped:
        wince = 0.92
    for side in (-1, 1):
        ex = vx + (0.58 if side > 0 else -0.32)
        ey = vy + 0.42
        ez = vz + (1.12 if side > 0 else 1.20)
        er = 0.20 if side > 0 else 0.22

        # Eye socket + protruding eyeball
        sphere(ex, ey, ez - 0.06, er * 1.18, skin_sh)
        sphere(ex, ey, ez, er, 0xf7f5f0)
        # Iris + pupil glancing sideways nervously toward the pimple / pusher
        sphere(ex + 0.06, ey - 0.03, ez + er * 0.76, 0.105, 0x4b6e94)
        sphere(ex + 0.07, ey - 0.03, ez + er * 0.86, 0.058, 0x161a24)
        sphere(ex + 0.04, ey + 0.01, ez + er * 0.92, 0.022, 0xffffff)

        # Wincing eyelids (positioned cleanly over eyeball front)
        lid_drop = wince * 0.14
        cube(ex, ey + 0.17 - lid_drop, ez + er * 0.80, 0.40, 0.16, 0.14, head_col)
        cube(ex, ey - 0.17 + lid_drop * 0.65, ez + er * 0.80, 0.40, 0.13, 0.14, head_col)

        # Furrowed eyebrows
        brow_y = ey + 0.27 - wince * 0.08
        brow_rz = -side * (0.14 + wince * 0.22)
        cube(ex, brow_y, ez + 0.16, 0.42, 0.085, 0.12, hair_col, 0.0, 0.0, brow_rz)

    # --- VICTIM NOSE (angled 3/4 right, greasy pores & blackheads) ---
    nose_col = lerp_col(head_col, 0xeb8c7a, 0.28 + p_norm * 0.20)
    nx = vx + 0.22
    ny = vy + 0.02
    nz = vz + 1.32
    cube(nx, ny + 0.16, nz - 0.02, 0.28, 0.48, 0.34, nose_col, -0.18, 0.24, 0.0)
    sphere(nx + 0.08, ny - 0.08, nz + 0.16, 0.25, nose_col)
    sphere(nx - 0.10, ny - 0.14, nz + 0.08, 0.15, nose_col)
    sphere(nx + 0.22, ny - 0.14, nz + 0.06, 0.14, nose_col)
    # Nostril shadow + nose oil sheen + blackheads
    sphere(nx - 0.04, ny - 0.20, nz + 0.18, 0.07, 0x331214)
    sphere(nx + 0.18, ny - 0.20, nz + 0.16, 0.065, 0x331214)
    sphere(nx + 0.06, ny - 0.02, nz + 0.39, 0.045, 0xf7dac4)  # greasy nose sheen
    sphere(nx + 0.02, ny - 0.10, nz + 0.39, 0.018, 0x452820)  # blackhead
    sphere(nx + 0.14, ny - 0.06, nz + 0.38, 0.016, 0x452820)  # blackhead

    # --- VICTIM GRIMACING MOUTH ---
    my = vy - 0.58
    mz = vz + 1.12
    mx = vx + 0.14
    if g.popped:
        # Shocked open mouth on eruption
        sphere(mx, my - 0.02, mz, 0.22, 0x54121a)
        cube(mx, my + 0.08, mz + 0.14, 0.28, 0.06, 0.08, 0xf2eee8)
    else:
        # Gritting teeth in pain
        cube(mx, my, mz + 0.08, 0.48, 0.13, 0.09, 0xf2f4f8, 0.0, 0.18, -0.06)
        cube(mx, my, mz + 0.11, 0.50, 0.03, 0.05, 0x5c1e24, 0.0, 0.18, -0.06)
        cube(mx, my + 0.08, mz + 0.06, 0.52, 0.05, 0.10, 0xc4605c, 0.0, 0.18, -0.06)
        cube(mx, my - 0.08, mz + 0.06, 0.50, 0.05, 0.10, 0xc4605c, 0.0, 0.18, -0.06)

    # --- GROSS SKIN DETAILS: secondary pimples, pores, freckles, sweat ---
    # Forehead acne & blackheads
    sphere(vx - 0.22, vy + 0.80, vz + 1.08, 0.055, 0xd4423b)
    sphere(vx - 0.22, vy + 0.80, vz + 1.12, 0.026, 0xf2e47e)
    sphere(vx + 0.32, vy + 0.78, vz + 1.04, 0.045, 0xc94e46)
    # Cheek pores / blemishes
    sphere(vx - 0.42, vy - 0.36, vz + 1.24, 0.022, 0x9c5944)
    sphere(vx - 0.58, vy - 0.16, vz + 1.22, 0.020, 0x8c4e3b)
    sphere(vx + 0.18, vy - 0.85, vz + 1.04, 0.050, 0xd4463e)
    # Sweat drop when squeezing hard
    if p_norm > 0.45:
        sw_y = vy + 0.72 - ((g.timer * 0.18) % 0.35)
        sphere(vx - 0.52, sw_y, vz + 1.08, 0.038, 0xb8ecff)


def draw_gross_pimple(p_norm, squeeze_amt, shake_x, shake_y):
    px = PIMP_X + shake_x
    py = PIMP_Y + shake_y
    pz = PIMP_Z

    if g.popped:
        # Gaping erupted volcano crater with blood & leftover pus trickle!
        sphere(px, py, pz - 0.04, 0.36, 0x9c2028)
        sphere(px, py, pz + 0.08, 0.24, 0xc92c34)
        sphere(px, py, pz + 0.16, 0.13, 0x45090e)  # dark bloody cavity
        # Weeping blood & pus trickle down victim's cheek
        drip_len = clamp(g.cut_t * 0.25, 0.0, 0.45)
        sphere(px + 0.03, py - 0.12 - drip_len * 0.5, pz + 0.14, 0.042, 0xb81a22)
        sphere(px + 0.05, py - 0.16 - drip_len, pz + 0.12, 0.036, 0xe8dd68)
        return

    # Aim vector subtly tilts the bulging pustule toward the target!
    dx = clamp((g.aim_x - px) * 0.06, -0.08, 0.10)
    dy = clamp((g.aim_y - py) * 0.06, -0.06, 0.08)

    pulse = 1.0 + math.sin(g.timer * (8.0 + p_norm * 16.0)) * (0.04 + 0.06 * p_norm)

    # 1. Bruised purplish-crimson outer swollen base
    halo_r = (0.28 + 0.09 * p_norm) * pulse
    halo_col = lerp_col(0xc44848, 0xa81c28, p_norm)
    sphere(px, py, pz - 0.05, halo_r, halo_col)

    # 2. Thin organic radiating blood capillaries hugging the cheek
    vein_col = 0x941b26
    for ang_deg, vlen in ((22, 0.24), (128, 0.22), (218, 0.23), (308, 0.25)):
        rad = ang_deg * math.pi / 180.0
        vx = px + math.cos(rad) * 0.21
        vy = py + math.sin(rad) * 0.21
        cube(vx, vy, pz - 0.03, vlen, 0.016, 0.03, vein_col, 0.0, 0.0, rad)

    # 3. Bunched pinched skin folds where fingers press inward
    if squeeze_amt > 0.05:
        fold_col = lerp_col(0xe67a6e, 0xd64844, p_norm)
        fold_off = lerp(0.28, 0.18, squeeze_amt)
        sphere(px - fold_off, py - 0.02, pz + 0.04, 0.13 + squeeze_amt * 0.035, fold_col)
        sphere(px + fold_off, py - 0.02, pz + 0.04, 0.13 + squeeze_amt * 0.035, fold_col)

    # 4. Swollen angry red volcano mound
    mound_r = (0.21 + 0.07 * p_norm + squeeze_amt * 0.03) * pulse
    mound_col = lerp_col(0xd9443e, 0xef2626, p_norm)
    sphere(px + dx * 0.4, py + dy * 0.4, pz + 0.10, mound_r, mound_col)

    # 5. Taut stretched translucent pink-amber rim around pus cap
    rim_r = (0.15 + 0.06 * p_norm) * pulse
    sphere(px + dx * 0.7, py + dy * 0.7, pz + 0.19 + p_norm * 0.04, rim_r, 0xe88a64)

    # 6. Asymmetrical bulging glistening yellow-green-cream PUS HEAD
    pus_r = (0.105 + 0.095 * p_norm + squeeze_amt * 0.02) * pulse
    pus_col = lerp_col(0xf0e47a, 0xe8f768, p_norm)
    if p_norm > 0.78:
        pus_col = lerp_col(pus_col, 0xfff8b5, 0.5 + 0.5 * math.sin(g.timer * 20.0))
    pz_tip = pz + 0.24 + 0.09 * p_norm
    sphere(px + dx, py + dy, pz_tip, pus_r, pus_col)
    # Secondary lumpy whitehead lobe for organic gross texture
    sphere(px + dx + pus_r * 0.45, py + dy - pus_r * 0.25, pz_tip + 0.01, pus_r * 0.58, 0xf7f29e)

    # Glossy wet specular highlights + tiny off-center crusted pore speck
    sphere(px + dx - pus_r * 0.30, py + dy + pus_r * 0.34, pz_tip + pus_r * 0.84, pus_r * 0.24, 0xffffff)
    sphere(px + dx + pus_r * 0.22, py + dy + pus_r * 0.12, pz_tip + pus_r * 0.90, 0.016 + 0.014 * p_norm, 0xb8382e)

    # 7. Pre-pop oozing pus bead dripping down when pressure > 42%
    if g.ooze_drop > 0.02:
        oy = py + dy - pus_r * 0.6 - g.ooze_drop * 0.38
        oz = pz_tip + pus_r * 0.55 - g.ooze_drop * 0.06
        sphere(px + dx + 0.02, oy, oz, 0.036, 0xf2ed80)
        sphere(px + dx + 0.02, oy + 0.03, oz + 0.01, 0.022, 0xe6d865)


def draw_articulated_finger(x0, y0, z0, x1, y1, z1, x2, y2, z2, r_base, r_tip, side, sq_force):
    # Realistic multi-jointed 3D finger with knuckles, smooth skin shading, and outer-side fingernail
    skin = 0xebba95
    skin_mid = 0xe3ac86
    skin_knuckle = lerp_col(0xdc9674, 0xcf685c, sq_force * 0.30)
    tip_col = lerp_col(0xe8a888, 0xd85c54, sq_force * 0.55)
    nail_bed = 0xf2b8ac
    nail_plate = 0xf7e0d6
    nail_tip = 0xfdf9f6

    # Smooth interpolated proximal phalanx shaft
    for i in range(7):
        u = i / 6.0
        sx = lerp(x0, x1, u)
        sy = lerp(y0, y1, u)
        sz = lerp(z0, z1, u)
        r = lerp(r_base, r_base * 0.85, u)
        sphere(sx, sy, sz, r, lerp_col(skin_mid, skin, u))

    # Middle knuckle (PIP joint) + subtle knuckle skin crease
    sphere(x1, y1, z1, r_base * 0.90, skin_knuckle)
    sphere(x1 + side * 0.02, y1 + 0.02, z1 + r_base * 0.42, r_base * 0.52, skin_knuckle)

    # Distal phalanx shaft (PIP -> fingertip)
    for i in range(1, 7):
        u = i / 6.0
        sx = lerp(x1, x2, u)
        sy = lerp(y1, y2, u)
        sz = lerp(z1, z2, u)
        r = lerp(r_base * 0.83, r_tip, u)
        col = lerp_col(skin, tip_col, u * u * u)
        sphere(sx, sy, sz, r, col)

    # Rounded fingertip pad pressing against pimple flank
    sphere(x2, y2, z2, r_tip, tip_col)

    # Layered realistic fingernail positioned on the dorsal/outer face of the pinching finger
    dx = x2 - x1
    dy = y2 - y1
    ang = math.atan2(dy, dx)
    nx = lerp(x1, x2, 0.76) + side * (r_tip * 0.34)
    ny = lerp(y1, y2, 0.76) + 0.03
    nz = z2 + r_tip * 0.82
    ry_nail = side * 0.32
    # Cuticle rim
    cube(nx - math.cos(ang) * 0.035, ny - math.sin(ang) * 0.035, nz - 0.01, 0.05, r_tip * 1.15, 0.04, 0xd48e7c, 0.0, ry_nail, ang)
    # Pink nail bed
    cube(nx, ny, nz, 0.12, r_tip * 1.05, 0.045, nail_bed, 0.0, ry_nail, ang)
    # Glossy pale nail plate
    cube(nx + math.cos(ang) * 0.02, ny + math.sin(ang) * 0.02, nz + 0.012, 0.10, r_tip * 0.94, 0.035, nail_plate, 0.0, ry_nail, ang)
    # White free-edge tip
    cube(nx + math.cos(ang) * 0.065, ny + math.sin(ang) * 0.065, nz + 0.016, 0.038, r_tip * 0.90, 0.03, nail_tip, 0.0, ry_nail, ang)


def draw_pusher_fingers(squeeze_amt, p_norm, shake_x, shake_y):
    px = PIMP_X + shake_x
    py = PIMP_Y + shake_y
    pz = PIMP_Z

    aim_tilt = clamp((g.aim_y - py) * 0.14 - (g.aim_x - px) * 0.08, -0.25, 0.25)

    if g.popped:
        pinch = 0.22
        sq_f = 0.25
    else:
        pinch = lerp(0.22, 0.02, squeeze_amt) - p_norm * 0.02
        sq_f = squeeze_amt * (0.45 + 0.55 * p_norm)

    # Left-side pinching thumb/finger reaching in from lower-center-right
    lx2 = px - 0.14 - pinch
    ly2 = py - 0.03 - aim_tilt * 0.15
    lz2 = pz + 0.14
    lx1 = lx2 - 0.14 - squeeze_amt * 0.03
    ly1 = ly2 - 0.44 + squeeze_amt * 0.05
    lz1 = lz2 + 0.36
    lx0 = lx1 + 0.10
    ly0 = ly1 - 0.88
    lz0 = lz1 + 0.34
    draw_articulated_finger(lx0, ly0, lz0, lx1, ly1, lz1, lx2, ly2, lz2, 0.16, 0.12, -1.0, sq_f)

    # Right-side pinching index finger reaching in from lower-right
    rx2 = px + 0.14 + pinch
    ry2 = py - 0.03 + aim_tilt * 0.15
    rz2 = pz + 0.14
    rx1 = rx2 + 0.28 + squeeze_amt * 0.03
    ry1 = ry2 - 0.42 + squeeze_amt * 0.05
    rz1 = rz2 + 0.36
    rx0 = rx1 + 0.52
    ry0 = ry1 - 0.84
    rz0 = rz1 + 0.34
    draw_articulated_finger(rx0, ry0, rz0, rx1, ry1, rz1, rx2, ry2, rz2, 0.155, 0.118, 1.0, sq_f)


def draw_pusher_eye_face(ex, ey, p_norm, blink_amt):
    # Pusher leaning in close from the right side to inspect the pimple!
    ez = EYE_Z
    p_skin = 0xe7b28e
    p_skin_sh = 0xc98b6c
    p_hair = 0x2b1d19

    # Pusher shoulder / hoodie edge at bottom-right
    cube(ex + 1.05, ey - 2.05, ez - 0.42, 1.95, 1.45, 0.95, 0x4b355c, 0.0, 0.0, 0.12)

    # Pusher cranium / cheek / jaw extending smoothly to the right edge
    sphere(ex + 0.92, ey - 0.06, ez - 0.62, 1.32, p_skin)
    sphere(ex + 0.68, ey - 0.88, ez - 0.38, 0.84, p_skin)
    # Smooth brow ridge, cheekbone, & temple
    sphere(ex + 0.18, ey - 0.48, ez - 0.12, 0.44, lerp_col(p_skin, 0xe28f7e, 0.18 + g.eye_goo * 0.30))
    sphere(ex + 0.58, ey + 0.58, ez - 0.24, 0.64, p_skin)

    # Pusher rounded hair sweeping over forehead & right temple
    sphere(ex + 0.72, ey + 0.96, ez - 0.36, 0.92, p_hair)
    sphere(ex + 1.28, ey + 0.56, ez - 0.36, 0.70, p_hair)
    sphere(ex + 0.24, ey + 0.88, ez - 0.18, 0.46, p_hair)

    # Pusher nose profile leaning forward-left (below eye, smooth spheres)
    sphere(ex - 0.22, ey - 0.26, ez + 0.04, 0.22, p_skin)
    sphere(ex - 0.36, ey - 0.48, ez + 0.16, 0.20, p_skin)
    sphere(ex - 0.46, ey - 0.60, ez + 0.22, 0.16, p_skin)
    # Focused pursed lips below
    sphere(ex + 0.04, ey - 0.98, ez + 0.04, 0.12, 0xba5d59)
    sphere(ex + 0.18, ey - 0.98, ez + 0.02, 0.12, 0xba5d59)

    # --- PUSHER'S TARGET EYE ---
    # Smooth eye socket recess
    sphere(ex + 0.04, ey, ez - 0.10, 0.44, p_skin_sh)

    # Eyeball (protruding cleanly, turns yellowish & bloodshot as pus lands!)
    eye_col = 0xfaf7ef
    if g.eye_goo > 0.30:
        eye_col = 0xf2f0a8
    elif g.eye_goo > 0.05:
        eye_col = 0xf6f4d0
    sphere(ex, ey, ez, EYE_RADIUS, eye_col)

    # Bloodshot red veins on sclera when goo hits!
    if g.eye_goo > 0.05:
        v_col = 0xc9222a
        cube(ex + 0.20, ey + 0.06, ez + 0.28, 0.14, 0.02, 0.04, v_col, 0.0, 0.0, 0.35)
        cube(ex - 0.18, ey - 0.08, ez + 0.28, 0.12, 0.02, 0.04, v_col, 0.0, 0.0, -0.42)
        cube(ex + 0.14, ey - 0.14, ez + 0.28, 0.12, 0.02, 0.04, v_col, 0.0, 0.0, -0.25)

    # Iris & pupil staring intently down-left toward the pimple!
    gaze_x = -0.09 + math.sin(g.timer * 6.5) * 0.015 * p_norm
    gaze_y = -0.05 + math.cos(g.timer * 5.2) * 0.015 * p_norm
    iris_r = 0.185
    pupil_r = 0.092 - (0.025 * g.eye_goo)
    sphere(ex + gaze_x, ey + gaze_y, ez + 0.24, iris_r, 0x2e7ed6)
    sphere(ex + gaze_x * 1.06, ey + gaze_y * 1.06, ez + 0.29, iris_r * 0.76, 0x5caef7)
    sphere(ex + gaze_x * 1.14, ey + gaze_y * 1.14, ez + 0.34, pupil_r, 0x0b0e14)
    # Glossy wet cornea highlights
    sphere(ex + gaze_x - 0.045, ey + gaze_y + 0.055, ez + 0.39, 0.036, 0xffffff)
    sphere(ex + gaze_x + 0.045, ey + gaze_y - 0.045, ez + 0.38, 0.018, 0xffffff)

    # Clean curved upper & lower eyelids (zero rectangular poking!)
    twitch = math.sin(g.timer * 52.0) * 0.08 * g.eyelid_twitch
    lid_close = clamp(blink_amt + twitch, 0.0, 0.96)
    if lid_close > 0.04:
        up_y = ey + lerp(0.32, 0.04, lid_close)
        lo_y = ey - lerp(0.32, 0.04, lid_close)
        lid_h = 0.12 + lid_close * 0.24
        cube(ex, up_y, ez + 0.24, 0.56, lid_h, 0.20, 0xdba07e)
        cube(ex, up_y - lid_h * 0.45, ez + 0.32, 0.54, 0.035, 0.10, 0x221614)
        cube(ex, lo_y, ez + 0.24, 0.54, 0.10 + lid_close * 0.20, 0.18, 0xd49574)
    else:
        # Subtle upper lash arch rim above open eyeball
        cube(ex, ey + 0.34, ez + 0.18, 0.48, 0.05, 0.14, 0xdba07e, 0.0, 0.0, 0.08)
        cube(ex, ey + 0.31, ez + 0.23, 0.46, 0.03, 0.10, 0x221614, 0.0, 0.0, 0.08)

    # Pusher's eyebrow (arches slightly in focus, squints on blink/goo)
    brow_y = ey + 0.47 - lid_close * 0.08 + (0.04 if g.squeezing and lid_close < 0.2 else 0.0)
    brow_rz = 0.10 + lid_close * 0.14
    cube(ex + 0.06, brow_y, ez + 0.16, 0.56, 0.095, 0.14, p_hair, 0.0, 0.0, brow_rz)


def draw_aim_arc(ex, ey):
    sx, sy, sz = PIMP_X, PIMP_Y, PIMP_Z + 0.40
    tx, ty, tz = g.aim_x, g.aim_y, AIM_Z
    aligned = hypot(g.aim_x - ex, g.aim_y - ey) <= EYE_RADIUS
    col = 0x7bff5e if aligned else 0xf7e36a
    for i in range(1, 8):
        u = i / 8.0
        bx = lerp(sx, tx, u)
        by = lerp(sy, ty, u) + math.sin(u * math.pi) * 0.24
        bz = lerp(sz, tz, u) + math.sin(u * math.pi) * 0.32
        sphere(bx, by, bz, 0.026 + (0.014 if i == 7 else 0.0), col)


def draw_cutscene_goo():
    # Active flying chunky pus blobs + trailing viscous rope segments
    for b in g.blobs:
        if b.done:
            continue
        elapsed = g.cut_t - b.delay
        if elapsed < 0.0:
            continue
        u = clamp(elapsed / b.dur, 0.0, 1.0)
        bx = lerp(PIMP_X, b.lx, u)
        by = lerp(PIMP_Y, b.ly, u) + math.sin(u * math.pi) * b.arc_h
        bz = (PIMP_Z + 0.36) + math.sin(u * math.pi) * b.arc_z
        sphere(bx, by, bz, b.r, b.col)

        # Viscous trailing string spheres
        for k in (1, 2):
            uk = max(0.0, u - k * 0.055)
            tx = lerp(PIMP_X, b.lx, uk)
            ty = lerp(PIMP_Y, b.ly, uk) + math.sin(uk * math.pi) * b.arc_h
            tz = (PIMP_Z + 0.36) + math.sin(uk * math.pi) * b.arc_z
            sphere(tx, ty, tz, b.r * (0.72 - k * 0.16), b.col)

    # Flying blood specks & watery serum droplets
    for bl in g.bloods:
        if bl.done:
            continue
        elapsed = g.cut_t - bl.delay
        if elapsed < 0.0:
            continue
        u = clamp(elapsed / bl.dur, 0.0, 1.0)
        bx = lerp(PIMP_X, bl.lx, u)
        by = lerp(PIMP_Y, bl.ly, u) + math.sin(u * math.pi) * bl.arc_h
        bz = (PIMP_Z + 0.36) + math.sin(u * math.pi) * bl.arc_z
        sphere(bx, by, bz, bl.r, 0xb81a22 if bl.is_blood else 0xdee86a)

    # Landed splats on eyeball / eyelid / cheek
    for sp in g.splats:
        sphere(sp.x, sp.y, sp.z, sp.r, sp.col)

    # Thick dripping pus running down the eye & cheek
    for dr in g.drips:
        sphere(dr.x, dr.y, dr.z, dr.r, dr.col)


def draw_play_hud(cx, cy, cz, fov):
    ex = EYE_BASE_X + g.eye_ox
    ey = EYE_BASE_Y + g.eye_oy

    esx, esy = world_to_screen(ex, ey, AIM_Z, cx, cy, cz, fov)
    asx, asy = world_to_screen(g.aim_x, g.aim_y, AIM_Z, cx, cy, cz, fov)

    aim_dist = hypot(g.aim_x - ex, g.aim_y - ey)
    locked = aim_dist <= EYE_RADIUS
    blinking = g.blink_t > 0.04
    warning = g.blink_warn > 0.0

    # Eye status ring / box
    if blinking:
        eye_col = 0xff5252
        eye_tag = "BLINKING!"
    elif warning:
        eye_col = 0xffa63b
        eye_tag = "SQUINT..."
    else:
        eye_col = 0x62f584 if locked else 0x8ad4ff
        eye_tag = "LOCKED!" if locked else "PUSHER EYE"

    draw_box_outline(esx - 16, esy - 16, 32, 32, eye_col)
    text(eye_tag, int(esx) - len(eye_tag) * 2, int(esy) - 25, eye_col, small=True)

    # Aim crosshair
    aim_col = 0x62f584 if (locked and not blinking) else 0xfff059
    draw_crosshair(asx, asy, 6, aim_col)

    # Top HUD bar
    rect(0, 0, 320, 18, 0x980c1018)
    rem = max(0.0, 30.0 - g.timer)
    text(f"BEST:{g.best}", 6, 5, 0xf5d76e, small=True)
    text(f"TIME:{rem:.1f}s", 262, 5, 0xffffff if rem > 8.0 else 0xff6b6b, small=True)
    ctext("BLAST PUS INTO THE PUSHER'S EYE!", 5, 0xffc8d8, small=True)

    # Pressure gauge (right side)
    bx = 294
    by = 34
    bw = 16
    bh = 154
    rect(bx - 2, by - 2, bw + 4, bh + 4, 0xc80c1018)
    draw_box_outline(bx - 2, by - 2, bw + 4, bh + 4, 0x708090)

    # Sweet spot zone (78% to 99%)
    sw_top = by + int(bh * (1.0 - 0.99))
    sw_bot = by + int(bh * (1.0 - 0.78))
    rect(bx, sw_top, bw, sw_bot - sw_top, 0x6848f068)
    text("POP", bx - 16, sw_top + 6, 0x62f584, small=True)

    fill_h = int(bh * (g.pressure / 100.0))
    if fill_h > 0:
        p_col = 0xf5d742 if g.pressure < 78.0 else (0x62f584 if g.pressure < 99.5 else 0xff4545)
        rect(bx, by + bh - fill_h, bw, fill_h, p_col)

    text(f"{int(g.pressure)}%", bx - 2, by + bh + 6, 0xffffff, small=True)
    text("PSI", bx + 2, by - 11, 0xf5d76e, small=True)

    # Bottom control hints
    rect(0, 222, 320, 18, 0xa80c1018)
    ctext("WASD/ARROWS/MOUSE:AIM   HOLD SPACE/LMB:SQUEEZE   RELEASE IN POP!", 227, 0xd8e2f0, small=True)


def _draw():
    cls(0x16222e)

    p_norm = clamp(g.pressure / 100.0, 0.0, 1.0)
    shake_x = 0.0
    shake_y = 0.0
    if g.state == "play" and g.pressure > 55.0:
        amp = (g.pressure - 55.0) / 45.0 * 0.022
        shake_x = math.sin(g.timer * 53.0) * amp
        shake_y = math.cos(g.timer * 61.0) * amp

    # Camera setup per state
    if g.state == "cutscene":
        u = clamp(g.cut_t / g.cut_dur, 0.0, 1.0)
        if u < 0.22:
            # Close-up on erupting pimple crater!
            k = u / 0.22
            cx = lerp(0.15, 0.05, k)
            cy = lerp(-0.18, -0.10, k)
            cz = lerp(2.65, 2.95, k)
            tx = lerp(PIMP_X + 0.10, 0.25, k)
            ty = lerp(PIMP_Y, 0.05, k)
            tz = 0.70
        elif u < 0.62:
            # Tracking flying pus string toward the pusher's eye!
            k = (u - 0.22) / 0.40
            cx = lerp(0.05, g.locked_ex - 0.25, k)
            cy = lerp(-0.10, g.locked_ey - 0.04, k)
            cz = lerp(2.95, 2.55, k)
            tx = lerp(0.25, g.locked_ex, k)
            ty = lerp(0.05, g.locked_ey, k)
            tz = EYE_Z + 0.15
        else:
            # Extreme close-up on Pusher's goo-splattered twitching eye!
            k = (u - 0.62) / 0.38
            cx = lerp(g.locked_ex - 0.25, g.locked_ex - 0.18, k)
            cy = lerp(g.locked_ey - 0.04, g.locked_ey + 0.02, k)
            cz = lerp(2.55, 2.15, k)
            tx = g.locked_ex
            ty = g.locked_ey
            tz = EYE_Z + 0.15
        fov = 46
    else:
        cx, cy, cz = shake_x * 0.35, 0.05 + shake_y * 0.35, 4.95
        tx, ty, tz = cx, cy, 0.0
        fov = 48

    cam(cx, cy, cz, tx, ty, tz, fov)
    light(0.30, 0.55, 0.80, ambient=0.45)

    draw_bathroom_bg()

    if g.state == "cutscene" or g.state == "over":
        ex = g.locked_ex if hasattr(g, "locked_ex") else (EYE_BASE_X + g.eye_ox)
        ey = g.locked_ey if hasattr(g, "locked_ey") else (EYE_BASE_Y + g.eye_oy)
    else:
        ex = EYE_BASE_X + g.eye_ox
        ey = EYE_BASE_Y + g.eye_oy

    if g.state == "cutscene":
        blink_amt = 0.88 if g.eye_blocked else (0.04 + 0.38 * g.eyelid_twitch)
    elif g.state == "over":
        blink_amt = 0.88 if g.eye_blocked else 0.18
    else:
        if g.blink_t > 0.0:
            blink_amt = 0.94
        elif g.blink_warn > 0.0:
            blink_amt = 0.32
        elif g.flinch_t > 0.0:
            blink_amt = 0.24
        else:
            blink_amt = 0.0

    draw_victim_face(p_norm, g.squeeze_amt, shake_x, shake_y)
    draw_gross_pimple(p_norm, g.squeeze_amt, shake_x, shake_y)
    draw_pusher_fingers(g.squeeze_amt, p_norm, shake_x, shake_y)
    draw_pusher_eye_face(ex, ey, p_norm, blink_amt)

    if g.state == "play":
        draw_aim_arc(ex, ey)
    elif g.state == "cutscene" or g.state == "over":
        draw_cutscene_goo()

    # 2D Overlays
    if g.state == "title":
        rect(54, 4, 212, 30, 0xb80b1018)
        draw_box_outline(54, 4, 212, 30, 0xf5e064)
        ctext("P O P", 8, 0xf7ee78, small=False)
        ctext("SNIPE THE PUSHER'S EYE", 23, 0xff94a8, small=True)

        rect(20, 178, 280, 56, 0xc80b1018)
        draw_box_outline(20, 178, 280, 56, 0x607890)
        ctext("HOLD SPACE / LMB : SQUEEZE (RELEASE AT 78-99%)", 184, 0xe2ecf8, small=True)
        ctext("WASD / ARROWS / MOUSE : AIM AT THE PUSHER'S EYE", 195, 0xe2ecf8, small=True)
        ctext("TIME YOUR RELEASE WHEN THEIR EYE IS OPEN!", 206, 0xfff059, small=True)
        ctext("PRESS SPACE OR CLICK TO START", 218, 0x62f584, small=False)

    elif g.state == "verb":
        ui_verb_flash("POP IT!", "SQUEEZE & SNIPE THE PUSHER'S EYE", g.verb_t / 0.9)

    elif g.state == "play":
        draw_play_hud(cx, cy, cz, fov)

    elif g.state == "cutscene":
        rect(0, 0, 320, 22, 0xff000000)
        rect(0, 218, 320, 22, 0xff000000)
        tag = "SWEET SPOT ERUPTION!" if g.sweet_pop else "MAX PRESSURE BLOWOUT!"
        ctext(tag, 7, 0xf7ee78, small=True)
        ctext(f"SLOW-MO SPLAT  |  EYE HITS: {g.eye_hits}/{BLOB_COUNT}", 225, 0x62f584 if g.eye_hits > 0 else 0xffffff, small=True)

    elif g.state == "over":
        rect(30, 26, 260, 170, 0xd80c1018)
        draw_box_outline(30, 26, 260, 170, 0xf5e064)
        ctext("EYEWASH REPORT", 36, 0xff94a8, small=False)
        ctext(f"SCORE: {g.score} ({g.pct}% EYE)", 58, 0xf7ee78, small=False)

        if g.pct >= 90:
            grade = "DIRECT CORNEA BULLSEYE!"
            gcol = 0x62f584
        elif g.pct >= 60:
            grade = "GNARLY PINK-EYE SPLASH!"
            gcol = 0xa8ff5a
        elif g.pct >= 25:
            grade = "EYELID & CHEEK SPLATTER"
            gcol = 0xffa63b
        else:
            grade = "TOTAL PUS WASTAGE"
            gcol = 0xff6b6b

        ctext(grade, 82, gcol, small=True)
        ctext(g.report_line, 104, 0xd0dce8, small=True)
        ctext(f"PUPIL BULLSEYES: {g.pupil_hits}   BEST: {g.best}", 122, 0xf5d76e, small=True)
        if not challenge_mode():
            if (t() - g.over_t) > 0.55:
                ctext("SPACE / R / CLICK TO POP AGAIN", 164, 0x62f584, small=True)
            else:
                ctext("...", 164, 0x708090, small=True)
