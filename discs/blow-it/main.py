# BLOW IT
import math
from pyx_ui import ui_verb_flash
from pyx_score import quick_score, fmt_detail

class Obj:
    pass

g = Obj()
g.best = 0

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)

def lerp(a, b, f):
    return a + (b - a) * f

def hypot(a, b):
    return math.sqrt(a * a + b * b)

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

def reset_scene_visuals():
    g.snot_l = 100.0
    g.snot_r = 100.0
    g.heat = 0.0
    g.max_heat = 0.0
    g.pressure = 0.0
    g.pinch_l = 0.0
    g.pinch_r = 0.0
    g.blow_amt = 0.0
    g.cheek_puff = 0.0
    g.flare_l = 0.0
    g.flare_r = 0.0
    g.plate_x = 0.0
    g.plate_y = -1.06
    g.plate_z = 2.82
    g.plate_shake = 0.0
    g.lick_start_x = 0.0
    g.lick_start_y = -1.06
    g.lick_start_z = 2.82
    g.last_mx = mouse_x()
    g.last_my = mouse_y()
    g.use_mouse = False
    g.shake = 0.0
    g.blink_t = 2.0
    g.blink = 0.0
    g.drip_l = 0.0
    g.drip_r = 0.0
    g.snot_cd = 0.0
    g.air_cd = 0.0
    g.steam_cd = 0.0
    g.sfx_blow_cd = 0.0
    g.sfx_snot_cd = 0.0
    g.sfx_hurt_cd = 0.0
    g.need_pressure_hint = 0.0
    g.blobs = []
    g.puffs = []
    g.plate_globs = []
    g.chin_splats = []
    g.blood = []
    g.chunks = []
    g.caught_blobs = 0
    g.missed_blobs = 0
    g.catch_flash = 0.0
    g.miss_flash = 0.0
    g.win = False
    g.fail_reason = ""
    g.anim_t = 0.0
    g.anim_dur = 2.35
    g.pop_exploded = False

def start_run():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "play"
    g.submitted = False
    g.score = 0
    g.timer = 0.0
    reset_scene_visuals()

def start_fail_anim(reason):
    g.state = "fail_anim"
    g.win = False
    g.fail_reason = reason
    g.anim_dur = 2.35
    g.anim_t = g.anim_dur
    g.pop_exploded = False
    g.steam_cd = 0.0
    if reason == "NOSEBLEED":
        g.heat = 100.0
        g.shake = 1.05
        sfx("hurt", 0.95)
        for _ in range(14):
            spawn_blood(0, True)
            spawn_blood(1, True)
    else:
        g.pressure = 1.0
        g.shake = 0.9
        sfx("hurt", 0.9)

def start_win_lick():
    g.state = "win_lick"
    g.win = True
    g.fail_reason = "CLEAN CLEAR"
    g.snot_l = 0.0
    g.snot_r = 0.0
    g.anim_dur = 3.0
    g.anim_t = g.anim_dur
    g.lick_start_x = g.plate_x
    g.lick_start_y = g.plate_y
    g.lick_start_z = g.plate_z
    g.sfx_snot_cd = 0.0
    sfx("win", 0.55)

def end_run(win, reason=""):
    g.state = "over"
    g.over_t = t()
    g.win = win
    g.fail_reason = reason
    total_blobs = g.caught_blobs + g.missed_blobs
    clean_pct = 100.0 if total_blobs == 0 else (g.caught_blobs * 100.0 / total_blobs)
    cleared_pct = ((100.0 - g.snot_l) + (100.0 - g.snot_r)) * 0.5
    if win:
        time_f = clamp((30.0 - g.timer) / 22.0, 0.0, 1.0)
        clean_f = clamp(clean_pct / 100.0, 0.0, 1.0)
        cool_f = clamp((100.0 - g.max_heat) / 100.0, 0.0, 1.0)
        g.score = quick_score(0.55 + 0.45 * (0.50 * time_f + 0.35 * clean_f + 0.15 * cool_f))
        detail = fmt_detail(f"CLR {g.timer:.1f}S {int(clean_pct)}%")
        sfx("win", 0.9)
    else:
        g.score = quick_score(clamp((cleared_pct / 100.0) * 0.42 + (clean_pct / 100.0) * 0.06, 0.0, 0.48))
        tag = "POP" if reason == "HEAD POPPED" else "BLEED"
        detail = fmt_detail(f"{tag} {int(cleared_pct)}%")
        sfx("fail", 0.95)
    if g.score > g.best:
        g.best = g.score
    if not g.submitted:
        g.submitted = True
        challenge_submit(g.score, detail)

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
        g.score = 0
        g.timer = 0.0
        reset_scene_visuals()

def spawn_snot(side, power):
    nx = -0.26 if side == 0 else 0.26
    b = Obj()
    b.x = nx + (rnd(1.0) - 0.5) * 0.08
    b.y = -0.28
    b.z = 2.38
    spd = 1.25 + power * 1.35
    b.vx = (-0.34 if side == 0 else 0.34) * (0.45 + rnd(0.75)) + (rnd(1.0) - 0.5) * 0.24
    b.vy = -spd * (0.70 + rnd(0.42))
    b.vz = 1.05 + power * 0.45 + rnd(0.25)
    b.r = 0.068 + rnd(0.05) * (0.65 + power * 0.5)
    b.col = 0x9de635 if rnd(1.0) < 0.58 else 0xc8ee4a
    b.alive = True
    b.age = 0.0
    g.blobs.append(b)

def spawn_puff(x, y, z, vx, vy, vz, col, r, life):
    p = Obj()
    p.x = x
    p.y = y
    p.z = z
    p.vx = vx
    p.vy = vy
    p.vz = vz
    p.col = col
    p.r = r
    p.life = life
    p.max_life = life
    g.puffs.append(p)

def spawn_blood(side, heavy=False):
    nx = -0.26 if side == 0 else 0.26
    b = Obj()
    b.x = nx + (rnd(1.0) - 0.5) * (0.10 if heavy else 0.06)
    b.y = -0.28
    b.z = 2.40
    b.vx = (rnd(1.0) - 0.5) * (0.95 if heavy else 0.35) + (-0.25 if side == 0 else 0.25)
    b.vy = -0.9 - rnd(1.6 if heavy else 1.1)
    b.vz = 0.45 + rnd(0.85 if heavy else 0.30)
    b.r = 0.055 + rnd(0.055 if heavy else 0.04)
    b.age = 0.0
    g.blood.append(b)

def trigger_head_pop():
    g.pop_exploded = True
    g.shake = 1.75
    sfx("hurt", 1.0)
    sfx("blow", 1.0)
    sfx("fail", 0.85)
    # Two flying eyeballs
    for side in (-1, 1):
        eb = Obj()
        eb.x = side * 0.78
        eb.y = 0.76
        eb.z = 1.9
        eb.vx = side * (1.8 + rnd(1.4))
        eb.vy = 1.6 + rnd(1.4)
        eb.vz = 2.0 + rnd(1.5)
        eb.r = 0.34
        eb.col = 0xfafcff
        eb.is_eye = True
        eb.age = 0.0
        g.chunks.append(eb)
    # Exploding head, hair & gross chunks
    cols = (0xe85a4a, 0xf2c29b, 0x4b2e1b, 0xf27d92, 0xc82442, 0x9de635)
    for i in range(34):
        c = Obj()
        ang = rnd(math.pi * 2.0)
        elev = (rnd(1.0) - 0.25) * 2.2
        spd = 2.2 + rnd(4.2)
        c.x = math.cos(ang) * 0.45
        c.y = 0.15 + (rnd(1.0) - 0.5) * 0.65
        c.z = 0.3 + (rnd(1.0) - 0.5) * 0.5
        c.vx = math.cos(ang) * spd
        c.vy = 1.4 + elev * 1.4 + rnd(2.2)
        c.vz = math.sin(ang) * spd * 0.7 + rnd(1.8)
        c.r = 0.14 + rnd(0.32)
        c.col = cols[i % len(cols)]
        c.is_eye = False
        c.age = 0.0
        g.chunks.append(c)
    # Huge blast of steam & blood
    for _ in range(20):
        ang = rnd(math.pi * 2.0)
        spd = 1.5 + rnd(3.0)
        spawn_puff(0.0, 0.2, 0.5, math.cos(ang) * spd, 0.8 + rnd(2.5), math.sin(ang) * spd * 0.6, 0xffe4e4, 0.26, 0.55)
    for _ in range(18):
        b = Obj()
        ang = rnd(math.pi * 2.0)
        b.x = (rnd(1.0) - 0.5) * 0.5
        b.y = -0.5 + rnd(0.8)
        b.z = 0.4 + rnd(0.5)
        b.vx = math.cos(ang) * (1.2 + rnd(2.2))
        b.vy = 2.0 + rnd(3.0)
        b.vz = 0.8 + rnd(1.6)
        b.r = 0.08 + rnd(0.06)
        b.age = 0.0
        g.blood.append(b)

def update_blink(d):
    g.blink_t -= d
    if g.blink_t <= 0.0:
        g.blink_t = 2.2 + rnd(2.8)
    if g.blink_t < 0.14:
        g.blink = math.sin((g.blink_t / 0.14) * math.pi)
    else:
        g.blink = 0.0

def add_plate_glob(dx, dz, r, col):
    if len(g.plate_globs) >= 68:
        return
    # Slight radial clamp onto inner ceramic well
    dist = hypot(dx, dz)
    if dist > 0.60:
        scale = 0.60 / dist
        dx *= scale
        dz *= scale
    # Pile slightly higher when stacking near existing globs
    stack_y = 0.0
    for gl in g.plate_globs:
        if hypot(gl.ox - dx, gl.oz - dz) < (gl.r + r) * 0.85:
            stack_y = max(stack_y, gl.oy + r * 0.65)
    gl = Obj()
    gl.ox = dx
    gl.oy = min(0.24, stack_y)
    gl.oz = dz
    gl.r = r * 1.15
    gl.col = col
    g.plate_globs.append(gl)

def update_particles(d):
    # Snot blobs
    alive_blobs = []
    for b in g.blobs:
        b.age += d
        b.vy -= 5.2 * d
        b.x += b.vx * d
        b.y += b.vy * d
        b.z += b.vz * d
        # Check ceramic plate catch surface (horizontal disc at plate_y)
        if b.alive and b.y <= g.plate_y + 0.18 and b.y >= g.plate_y - 0.36:
            dx = b.x - g.plate_x
            dz = b.z - g.plate_z
            if (dx * dx + dz * dz) <= 0.88 * 0.88:
                b.alive = False
                g.caught_blobs += 1
                g.catch_flash = 0.18
                g.plate_shake = min(1.0, g.plate_shake + 0.45)
                add_plate_glob(dx, dz, b.r, b.col)
                if g.sfx_snot_cd <= 0.0:
                    sfx("snot", 0.65)
                    g.sfx_snot_cd = 0.14
        if b.alive and b.y < -1.92:
            b.alive = False
            g.missed_blobs += 1
            g.miss_flash = 0.22
            if len(g.chin_splats) < 18:
                sp = Obj()
                sp.x = clamp(b.x, -0.95, 0.95)
                sp.y = -1.25 - rnd(0.45)
                sp.z = 1.72
                sp.r = b.r * 0.95
                sp.col = b.col
                g.chin_splats.append(sp)
        if b.alive and b.age < 1.8:
            alive_blobs.append(b)
    g.blobs = alive_blobs

    # Air / steam puffs
    alive_puffs = []
    for p in g.puffs:
        p.life -= d
        if p.life > 0.0:
            p.x += p.vx * d
            p.y += p.vy * d
            p.z += p.vz * d
            p.r += 0.18 * d
            alive_puffs.append(p)
    g.puffs = alive_puffs

    # Nosebleed droplets
    alive_blood = []
    for b in g.blood:
        b.age += d
        b.vy -= 4.8 * d
        b.x += b.vx * d
        b.y += b.vy * d
        b.z += b.vz * d
        if b.y <= g.plate_y + 0.15 and b.y >= g.plate_y - 0.25:
            dx = b.x - g.plate_x
            dz = b.z - g.plate_z
            if (dx * dx + dz * dz) <= 0.84 * 0.84 and len(g.plate_globs) < 68:
                add_plate_glob(dx, dz, b.r * 0.9, 0xd81420)
                b.age = 9.9
        if b.age < 1.6 and b.y > -2.5:
            alive_blood.append(b)
    g.blood = alive_blood

    # Exploded head chunks
    alive_chunks = []
    for c in g.chunks:
        c.age += d
        c.vy -= 5.4 * d
        c.x += c.vx * d
        c.y += c.vy * d
        c.z += c.vz * d
        if c.age < 2.6 and c.y > -3.6:
            alive_chunks.append(c)
    g.chunks = alive_chunks

def _update():
    d = min(dt(), 0.05)
    update_blink(d)

    if g.state == "title":
        g.drip_l = 0.08 + 0.06 * math.sin(t() * 2.4)
        g.drip_r = 0.08 + 0.06 * math.sin(t() * 2.4 + 1.8)
        g.plate_x = 0.16 * math.sin(t() * 1.1)
        g.plate_y = -1.04 + 0.05 * math.cos(t() * 1.6)
        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            start_run()
        return

    if g.state == "verb":
        g.verb_t += d
        g.drip_l = (0.04 + 0.14 * (g.snot_l / 100.0)) * (1.0 + 0.25 * math.sin(t() * 5.0))
        g.drip_r = (0.04 + 0.14 * (g.snot_r / 100.0)) * (1.0 + 0.25 * math.sin(t() * 5.0 + 2.1))
        if g.verb_t >= 0.9:
            g.state = "play"
        return

    if g.state == "fail_anim":
        g.anim_t -= d
        g.pinch_l = max(0.0, g.pinch_l - d * 3.5)
        g.pinch_r = max(0.0, g.pinch_r - d * 3.5)
        g.blow_amt = max(0.0, g.blow_amt - d * 3.0)
        elapsed = g.anim_dur - g.anim_t
        if g.fail_reason == "HEAD POPPED":
            if not g.pop_exploded:
                # Rapid grotesque inflation right before the pop!
                g.pressure = 1.0 + clamp(elapsed / 0.35, 0.0, 1.0) * 1.45
                g.shake = 1.1 + (elapsed / 0.35) * 0.6
                if elapsed >= 0.35:
                    trigger_head_pop()
            else:
                g.shake = max(0.0, g.shake - d * 0.95)
                # Ragged neck stump sprays blood upward
                g.steam_cd -= d
                if g.steam_cd <= 0.0 and elapsed < 1.85:
                    b = Obj()
                    b.x = (rnd(1.0) - 0.5) * 0.35
                    b.y = -1.68
                    b.z = -0.18 + (rnd(1.0) - 0.5) * 0.25
                    b.vx = (rnd(1.0) - 0.5) * 1.4
                    b.vy = 2.2 + rnd(1.8)
                    b.vz = 0.6 + rnd(1.0)
                    b.r = 0.065 + rnd(0.05)
                    b.age = 0.0
                    g.blood.append(b)
                    g.steam_cd = 0.055
        else:
            # Massive gushing nosebleed animation
            g.shake = max(0.25, g.shake - d * 0.35)
            g.steam_cd -= d
            if g.steam_cd <= 0.0:
                spawn_blood(0, True)
                spawn_blood(1, True)
                g.steam_cd = 0.045
        update_particles(d)
        if g.anim_t <= 0.0:
            end_run(False, g.fail_reason)
        return

    if g.state == "win_lick":
        g.anim_t -= d
        g.shake = max(0.0, g.shake - d * 3.0)
        g.blow_amt = max(0.0, g.blow_amt - d * 4.5)
        g.cheek_puff = max(0.0, g.cheek_puff - d * 4.0)
        g.pinch_l = max(0.0, g.pinch_l - d * 5.0)
        g.pinch_r = max(0.0, g.pinch_r - d * 5.0)
        g.pressure = max(0.0, g.pressure - d * 2.5)
        g.sfx_snot_cd = max(0.0, g.sfx_snot_cd - d)

        prog = clamp(1.0 - g.anim_t / g.anim_dur, 0.0, 1.0)
        # Rise plate up to mouth in first 0.22 of cutscene
        rise_u = clamp(prog / 0.22, 0.0, 1.0)
        ease_u = rise_u * rise_u * (3.0 - 2.0 * rise_u)
        g.plate_x = lerp(g.lick_start_x, 0.0, ease_u)
        g.plate_y = lerp(g.lick_start_y, -1.16, ease_u)
        g.plate_z = lerp(g.lick_start_z, 2.58, ease_u)

        # Lick sweeps wipe globs off the plate cleanly
        if prog > 0.20 and prog < 0.86:
            lp = clamp((prog - 0.18) / 0.68, 0.0, 1.0)
            sweep_x = math.sin(lp * math.pi * 5.0) * 0.56
            sweep_z = 2.48 + math.cos(lp * math.pi * 2.5) * 0.22
            tz_loc = sweep_z - g.plate_z
            rem = []
            wiped = 0
            for gl in g.plate_globs:
                if hypot(gl.ox - sweep_x, gl.oz - tz_loc) <= 0.46:
                    wiped += 1
                    spawn_puff(g.plate_x + gl.ox, g.plate_y + 0.14, g.plate_z + gl.oz, (rnd(1.0) - 0.5) * 0.6, 0.7, 0.3, 0xffffff, 0.06, 0.24)
                else:
                    rem.append(gl)
            g.plate_globs = rem
            if wiped > 0 and g.sfx_snot_cd <= 0.0:
                sfx("snot", 0.52)
                g.sfx_snot_cd = 0.16
        elif prog >= 0.86:
            if len(g.plate_globs) > 0:
                g.plate_globs = []

        update_particles(d)
        if g.anim_t <= 0.0:
            end_run(True, "CLEAN CLEAR")
        return

    if g.state == "over":
        g.shake = max(0.0, g.shake - d * 2.5)
        g.blow_amt = max(0.0, g.blow_amt - d * 4.0)
        g.cheek_puff = max(0.0, g.cheek_puff - d * 3.5)
        g.pinch_l = max(0.0, g.pinch_l - d * 4.0)
        g.pinch_r = max(0.0, g.pinch_r - d * 4.0)
        g.pressure = max(0.0, g.pressure - d * 1.5)
        if not g.win and g.fail_reason == "NOSEBLEED":
            g.steam_cd -= d
            if g.steam_cd <= 0.0:
                spawn_blood(0, False)
                spawn_blood(1, False)
                g.steam_cd = 0.11
        update_particles(d)
        if not challenge_mode() and (t() - g.over_t > 0.55):
            if btnp(4) or keyp("r") or keyp("space") or keyp("enter") or mouse_btnp(0):
                start_run()
        return

    # --- PLAY STATE ---
    g.timer += d
    g.sfx_blow_cd = max(0.0, g.sfx_blow_cd - d)
    g.sfx_snot_cd = max(0.0, g.sfx_snot_cd - d)
    g.sfx_hurt_cd = max(0.0, g.sfx_hurt_cd - d)
    g.catch_flash = max(0.0, g.catch_flash - d)
    g.miss_flash = max(0.0, g.miss_flash - d)
    g.plate_shake = max(0.0, g.plate_shake - d * 3.2)
    g.need_pressure_hint = max(0.0, g.need_pressure_hint - d)

    # Controls: A/D pinch nostrils, Space blows, Mouse or W/S/Arrows moves ceramic plate
    blowing = key("space") or btn(4)
    pinch_l_in = key("a")
    pinch_r_in = key("d")
    left_in = key("left")
    right_in = key("right")
    up_in = key("w") or key("up")
    down_in = key("s") or key("down")

    # Smooth pinch & mouth animations
    g.pinch_l = lerp(g.pinch_l, 1.0 if pinch_l_in else 0.0, clamp(d * 14.0, 0.0, 1.0))
    g.pinch_r = lerp(g.pinch_r, 1.0 if pinch_r_in else 0.0, clamp(d * 14.0, 0.0, 1.0))
    g.blow_amt = lerp(g.blow_amt, 1.0 if blowing else 0.0, clamp(d * 12.0, 0.0, 1.0))

    # Plate positioning: Mouse OR W/S / Arrow keys
    mx = mouse_x()
    my = mouse_y()
    if abs(mx - g.last_mx) > 0.6 or abs(my - g.last_my) > 0.6:
        g.use_mouse = True
    g.last_mx = mx
    g.last_my = my

    if left_in or right_in or up_in or down_in:
        g.use_mouse = False
        if left_in:
            g.plate_x -= 2.4 * d
        if right_in:
            g.plate_x += 2.4 * d
        if up_in:
            g.plate_y += 1.8 * d
        if down_in:
            g.plate_y -= 1.8 * d
    elif g.use_mouse:
        target_px = ((mx / 320.0) - 0.5) * 2.65
        target_py = -0.78 - (clamp((my - 95.0) / 130.0, 0.0, 1.0)) * 0.72
        g.plate_x = lerp(g.plate_x, target_px, clamp(d * 14.0, 0.0, 1.0))
        g.plate_y = lerp(g.plate_y, target_py, clamp(d * 14.0, 0.0, 1.0))

    g.plate_x = clamp(g.plate_x, -1.25, 1.25)
    g.plate_y = clamp(g.plate_y, -1.50, -0.78)

    # Pressure-release airflow & snot clearing mechanics
    both_pinched = pinch_l_in and pinch_r_in
    one_pinched = (pinch_l_in and not pinch_r_in) or (pinch_r_in and not pinch_l_in)

    target_flare_l = 0.0
    target_flare_r = 0.0
    target_cheek = 0.0

    if blowing:
        if both_pinched:
            # BUILD INTERNAL NASAL PRESSURE! (Careful not to over-pressurize and pop!)
            g.pressure = clamp(g.pressure + 0.64 * d, 0.0, 1.05)
            g.heat += (12.0 + g.pressure * 14.0) * d
            target_cheek = 0.65 + g.pressure * 0.85
            g.shake = max(g.shake, 0.10 + g.pressure * 0.65)
            g.snot_cd = 0.0
            if g.pressure > 0.70 and g.sfx_hurt_cd <= 0.0:
                sfx("hurt", 0.75)
                g.sfx_hurt_cd = 0.24
            if g.pressure > 0.40:
                g.steam_cd -= d
                if g.steam_cd <= 0.0:
                    spawn_puff(-2.15, 0.25, 0.3, -1.8, 0.7, 0.2, 0xf2f6ff, 0.13, 0.36)
                    spawn_puff(2.15, 0.25, 0.3, 1.8, 0.7, 0.2, 0xf2f6ff, 0.13, 0.36)
                    g.steam_cd = 0.11 - g.pressure * 0.06
        elif g.pressure > 0.03:
            # PRESSURIZED RELEASE BLAST!
            power = clamp(0.42 + g.pressure * 0.90, 0.42, 1.32)
            if one_pinched:
                open_side = 1 if pinch_l_in else 0
                g.pressure = max(0.0, g.pressure - 0.68 * d)
                target_cheek = 0.45 + g.pressure * 0.65
                if open_side == 0:
                    target_flare_l = 1.0
                    if g.snot_l > 0.0:
                        g.snot_l = max(0.0, g.snot_l - 56.0 * power * d)
                else:
                    target_flare_r = 1.0
                    if g.snot_r > 0.0:
                        g.snot_r = max(0.0, g.snot_r - 56.0 * power * d)
                g.heat += 22.0 * d
                g.shake = max(g.shake, 0.16 + g.pressure * 0.32)
                g.plate_shake = min(1.0, g.plate_shake + d * 4.0)
                if g.sfx_blow_cd <= 0.0:
                    sfx("blow", 0.78)
                    g.sfx_blow_cd = 0.18
                has_snot = (g.snot_l > 0.0) if open_side == 0 else (g.snot_r > 0.0)
                g.snot_cd -= d
                if has_snot and g.snot_cd <= 0.0:
                    spawn_snot(open_side, power)
                    g.snot_cd = 0.085
                g.air_cd -= d
                if g.air_cd <= 0.0:
                    nx = -0.26 if open_side == 0 else 0.26
                    spawn_puff(nx, -0.29, 2.40, (rnd(1.0) - 0.5) * 0.4, -2.5, 1.2, 0xdff6ff, 0.085, 0.24)
                    g.air_cd = 0.045
            else:
                # Released both nostrils: double-barrel pressurized blast!
                g.pressure = max(0.0, g.pressure - 0.86 * d)
                target_cheek = 0.40 + g.pressure * 0.55
                target_flare_l = 0.85
                target_flare_r = 0.85
                if g.snot_l > 0.0:
                    g.snot_l = max(0.0, g.snot_l - 38.0 * power * d)
                if g.snot_r > 0.0:
                    g.snot_r = max(0.0, g.snot_r - 38.0 * power * d)
                g.heat += 20.0 * d
                g.shake = max(g.shake, 0.14 + g.pressure * 0.28)
                g.plate_shake = min(1.0, g.plate_shake + d * 3.5)
                if g.sfx_blow_cd <= 0.0:
                    sfx("blow", 0.72)
                    g.sfx_blow_cd = 0.20
                g.snot_cd -= d
                if g.snot_cd <= 0.0:
                    if g.snot_l > 0.0:
                        spawn_snot(0, power * 0.85)
                    if g.snot_r > 0.0:
                        spawn_snot(1, power * 0.85)
                    g.snot_cd = 0.10
                g.air_cd -= d
                if g.air_cd <= 0.0:
                    spawn_puff(-0.26, -0.29, 2.38, -0.25, -2.1, 1.0, 0xdff6ff, 0.075, 0.22)
                    spawn_puff(0.26, -0.29, 2.38, 0.25, -2.1, 1.0, 0xdff6ff, 0.075, 0.22)
                    g.air_cd = 0.055
        else:
            # NO BUILT-UP PRESSURE: Blowing one (or neither) nostril won't clear snot!
            g.need_pressure_hint = 0.45
            target_cheek = 0.24
            if one_pinched:
                if pinch_l_in:
                    target_flare_r = 0.32
                else:
                    target_flare_l = 0.32
            else:
                target_flare_l = 0.22
                target_flare_r = 0.22
            g.heat += 20.0 * d
            g.shake = max(g.shake, 0.05 + (g.heat / 100.0) * 0.16)
            if g.sfx_blow_cd <= 0.0:
                sfx("blow", 0.26)
                g.sfx_blow_cd = 0.32
            g.air_cd -= d
            if g.air_cd <= 0.0:
                if not pinch_l_in:
                    spawn_puff(-0.26, -0.29, 2.38, -0.15, -0.9, 0.5, 0xe8f4ff, 0.045, 0.18)
                if not pinch_r_in:
                    spawn_puff(0.26, -0.29, 2.38, 0.15, -0.9, 0.5, 0xe8f4ff, 0.045, 0.18)
                g.air_cd = 0.12
    else:
        # Cooling down when not blowing
        g.heat = max(0.0, g.heat - 38.0 * d)
        decay_rate = 0.35 if both_pinched else 0.78
        g.pressure = max(0.0, g.pressure - decay_rate * d)
        g.shake = max(0.0, g.shake - d * 3.0)

    g.cheek_puff = lerp(g.cheek_puff, target_cheek, clamp(d * 10.0, 0.0, 1.0))
    g.flare_l = lerp(g.flare_l, target_flare_l, clamp(d * 14.0, 0.0, 1.0))
    g.flare_r = lerp(g.flare_r, target_flare_r, clamp(d * 14.0, 0.0, 1.0))

    if g.heat > g.max_heat:
        g.max_heat = g.heat

    # Overheat nose steam & warning audio
    if g.heat > 65.0:
        g.steam_cd -= d
        if g.steam_cd <= 0.0:
            spawn_puff((rnd(1.0) - 0.5) * 0.45, 0.15, 2.35, (rnd(1.0) - 0.5) * 0.4, 1.15, 0.2, 0xffe4e4, 0.09, 0.35)
            g.steam_cd = 0.09
        if blowing and g.heat > 78.0 and g.sfx_hurt_cd <= 0.0:
            sfx("hurt", 0.55)
            g.sfx_hurt_cd = 0.30

    # Hanging snot wobble
    g.drip_l = (0.04 + 0.14 * (g.snot_l / 100.0)) * (1.0 + 0.25 * math.sin(t() * 5.0))
    g.drip_r = (0.04 + 0.14 * (g.snot_r / 100.0)) * (1.0 + 0.25 * math.sin(t() * 5.0 + 2.1))

    update_particles(d)

    # Check fail / win transitions (enter dramatic animations BEFORE scoreboard!)
    if g.pressure >= 1.0:
        start_fail_anim("HEAD POPPED")
        return

    if g.heat >= 100.0:
        start_fail_anim("NOSEBLEED")
        return

    if g.snot_l <= 0.0 and g.snot_r <= 0.0:
        start_win_lick()
        return

def draw_bathroom_bg():
    # Tiled bathroom mirror wall
    cube(0.0, 0.0, -4.6, 14.0, 10.0, 0.3, 0x89c4d1)
    for ix in range(-5, 6):
        cube(ix * 1.15, 0.0, -4.42, 0.06, 10.0, 0.06, 0x6ea9b8)
    for iy in range(-4, 5):
        cube(0.0, iy * 1.15, -4.42, 14.0, 0.06, 0.06, 0x6ea9b8)
    cube(-4.2, 0.0, -4.1, 0.45, 9.0, 0.2, 0xe8eef2)
    cube(4.2, 0.0, -4.1, 0.45, 9.0, 0.2, 0xe8eef2)

def draw_tongue(prog):
    lp = clamp((prog - 0.18) / 0.68, 0.0, 1.0)
    if lp <= 0.0 or lp >= 1.0:
        return
    ext = 1.0
    if lp < 0.12:
        ext = lp / 0.12
    elif lp > 0.88:
        ext = (1.0 - lp) / 0.12

    sweep_x = math.sin(lp * math.pi * 5.0) * 0.56 * ext
    sweep_z = 2.48 + math.cos(lp * math.pi * 2.5) * 0.22 * ext

    rx, ry, rz = 0.0, -0.96, 1.72
    tx, ty, tz = sweep_x, -1.06, lerp(1.92, sweep_z, ext)

    # Thick glossy pink 3D tongue curling from mouth onto plate
    segs = 7
    for i in range(1, segs + 1):
        u = i / float(segs)
        px = lerp(rx, tx, u * u * 0.85 + u * 0.15)
        py = lerp(ry, ty, u) + math.sin(u * math.pi) * 0.14 * ext
        pz = lerp(rz, tz, u)
        rad = lerp(0.24, 0.16, u)
        col = 0xf26b8a if i < segs else 0xff86a4
        sphere(px, py, pz, rad, col)
        if 2 <= i <= 5:
            sphere(px, py + rad * 0.42, pz + 0.02, rad * 0.55, 0xd4486a)

def draw_face():
    # Neck & pajama shirt always visible
    bob_y = math.sin(t() * 2.4) * 0.03 - g.blow_amt * 0.05
    if (g.state == "fail_anim" or g.state == "over") and not g.win:
        bob_y -= 0.08

    cyl(0.0, -3.4, -0.35, 0.88, 1.7, 0xdca880)
    cube(0.0, -3.15, -0.3, 4.2, 1.5, 1.3, 0x3b6ea5)
    cube(0.0, -2.38, 0.15, 1.75, 0.26, 0.9, 0xe8f0f8)

    # Exploded headless stump after head pop!
    if g.fail_reason == "HEAD POPPED" and g.pop_exploded:
        cyl(0.0, -1.85, -0.25, 0.72, 0.30, 0xb81822)
        for i in range(6):
            ang = i * (math.pi / 3.0)
            sphere(math.cos(ang) * 0.55, -1.62, -0.25 + math.sin(ang) * 0.45, 0.22, 0xd8222e)
        return

    heat_f = clamp(g.heat / 100.0, 0.0, 1.0)
    press_f = clamp(g.pressure, 0.0, 2.5)
    swell = 1.0 + press_f * 0.24
    flush = clamp(press_f * 0.85 + heat_f * 0.28, 0.0, 1.0)

    skin_base = 0xf2c29b
    skin_flush = 0xe84a42
    head_col = lerp_col(skin_base, skin_flush, flush)
    if g.state == "fail_anim" and g.fail_reason == "HEAD POPPED":
        head_col = lerp_col(head_col, 0xc82442, clamp(press_f - 1.0, 0.0, 1.0))
    ear_col = lerp_col(0xeab48b, 0xff2828, clamp(press_f * 1.15 + heat_f * 0.3, 0.0, 1.0))

    # Nose redness
    if heat_f < 0.5:
        nose_col = lerp_col(0xf0b892, 0xf26862, heat_f * 2.0)
    else:
        pulse = 0.5 + 0.5 * math.sin(t() * 24.0)
        nose_col = lerp_col(0xf26862, 0xff1616, (heat_f - 0.5) * 2.0)
        if heat_f > 0.78:
            nose_col = lerp_col(nose_col, 0xff5a4a, pulse * 0.35)

    # Main head sphere (swells on pressure!)
    sphere(0.0, 0.12 + bob_y, 0.0, 1.98 * swell, head_col)
    sphere(0.0, -0.95 + bob_y, 0.45, 1.25 * swell, head_col)

    # Ears (puff out & redden on pressure!)
    ear_x = 1.96 * swell + press_f * 0.22
    ear_r = 0.42 + press_f * 0.14
    sphere(-ear_x, 0.18 + bob_y, 0.12, ear_r, ear_col)
    sphere(ear_x, 0.18 + bob_y, 0.12, ear_r, ear_col)

    # Hair tuft on top
    hair_col = 0x4b2e1b
    sphere(0.0, 1.85 * swell + bob_y, 0.15, 1.15 * swell, hair_col)
    sphere(-1.05 * swell, 1.52 * swell + bob_y, 0.2, 0.78 * swell, hair_col)
    sphere(1.05 * swell, 1.52 * swell + bob_y, 0.2, 0.78 * swell, hair_col)
    cube(0.15, 1.65 * swell + bob_y, 1.05 * swell, 1.35 * swell, 0.35, 0.45, hair_col, 0.1, 0.0, -0.18)

    # Cheeks (puff outward when building pressure / blowing!)
    cheek_r = 0.56 + g.cheek_puff * 0.24
    cheek_x = 1.12 * swell + g.cheek_puff * 0.14
    cheek_col = lerp_col(head_col, 0xf27d78, clamp(0.18 + g.cheek_puff * 0.28 + heat_f * 0.25, 0.0, 0.8))
    sphere(-cheek_x, -0.35 + bob_y, 1.22 * swell + g.cheek_puff * 0.16, cheek_r, cheek_col)
    sphere(cheek_x, -0.35 + bob_y, 1.22 * swell + g.cheek_puff * 0.16, cheek_r, cheek_col)

    # --- EXPRESSIVE EYES & EYEBROWS ---
    win_happy = (g.state == "over" and g.win) or (g.state == "win_lick")
    fail_daze = (g.state == "over" and not g.win) or (g.state == "fail_anim" and g.fail_reason == "NOSEBLEED")

    eye_y = 0.76 + bob_y
    eye_z = 1.58 * swell
    for side in (-1, 1):
        ex = side * 0.76 * swell
        bulge = 1.0 + press_f * 0.44
        if fail_daze:
            bulge = 1.30
        er = 0.29 * bulge
        sphere(ex, eye_y, eye_z, er, 0xfafcff)

        px = ex + clamp(g.plate_x * 0.06, -0.06, 0.06)
        py = eye_y - 0.05
        pz = eye_z + er * 0.85
        pr = 0.11 * (0.65 if press_f > 0.3 else 1.0)
        if fail_daze:
            # Dizzy X eyes on nosebleed fail
            cube(ex, eye_y, eye_z + er * 0.92, 0.30, 0.07, 0.05, 0x181822, 0.0, 0.0, 0.78)
            cube(ex, eye_y, eye_z + er * 0.92, 0.30, 0.07, 0.05, 0x181822, 0.0, 0.0, -0.78)
        elif win_happy:
            # Happy crescent eyes on win / lick
            cube(ex, eye_y + 0.05, eye_z + er * 0.88, 0.36, 0.09, 0.08, 0x221a18, 0.0, 0.0, side * 0.15)
            cube(ex, eye_y - 0.12, eye_z + er * 0.78, 0.44, 0.24, 0.14, head_col)
        else:
            sphere(px, py, pz, pr, 0x161a24)
            squint = 0.0
            if press_f < 0.25:
                squint = max(g.blink, g.blow_amt * 0.75)
            if squint > 0.05:
                lid_drop = squint * 0.28
                cube(ex, eye_y + 0.26 - lid_drop, eye_z + er * 0.65, 0.60, 0.28, 0.22, head_col)
                cube(ex, eye_y - 0.28 + lid_drop * 0.55, eye_z + er * 0.65, 0.60, 0.22, 0.22, head_col)
            if heat_f > 0.65:
                sphere(ex - side * 0.18, eye_y - 0.14, eye_z + er * 0.85, 0.055, 0x8be4ff)

        brow_y = eye_y + 0.36 + press_f * 0.14 - g.blow_amt * (0.10 if press_f < 0.25 else 0.0)
        brow_rz = side * (0.28 * g.blow_amt - 0.25 * press_f)
        if win_happy:
            brow_y += 0.08
            brow_rz = -side * 0.12
        cube(ex, brow_y, eye_z + 0.16, 0.58, 0.12, 0.14, hair_col, 0.0, 0.0, brow_rz)

    # --- MOUTH ---
    my = -0.96 + bob_y
    mz = 1.70 * swell
    lick_prog = clamp(1.0 - g.anim_t / g.anim_dur, 0.0, 1.0) if g.state == "win_lick" else 0.0
    if g.state == "win_lick" and lick_prog > 0.12 and lick_prog < 0.88:
        # Wide open mouth for licking the plate!
        sphere(0.0, my - 0.04, mz + 0.04, 0.34, 0x5c141c)
        draw_tongue(lick_prog)
    elif win_happy:
        cube(0.0, my, mz, 0.78, 0.16, 0.12, 0x8c2832)
        cube(0.0, my + 0.04, mz + 0.03, 0.62, 0.07, 0.08, 0xffffff)
    elif fail_daze or (g.state == "fail_anim"):
        sphere(0.0, my - 0.04, mz, 0.28, 0x5c141c)
    elif press_f > 0.25:
        cube(0.0, my, mz + 0.08, 0.68, 0.18, 0.10, 0xf2f4f8)
        cube(0.0, my, mz + 0.12, 0.72, 0.04, 0.06, 0x5a1e24)
    elif g.blow_amt > 0.2:
        cube(0.0, my + 0.02, mz + 0.08, 0.44, 0.09, 0.12, 0xc46460)
    else:
        cube(0.0, my, mz + 0.04, 0.54, 0.08, 0.10, 0xb85e5a)

    # --- CHUNKY SNOTTY NOSE ---
    ny = 0.02 + bob_y
    nz = 2.04 * swell
    cube(0.0, ny + 0.28, nz - 0.06, 0.44, 0.68, 0.46, nose_col, -0.22, 0.0, 0.0)
    tip_scale = 0.43 + heat_f * 0.05 + g.blow_amt * 0.03
    sphere(0.0, ny - 0.06, nz + 0.24, tip_scale, nose_col)

    wl_x = -0.37 - g.flare_l * 0.10 + g.pinch_l * 0.14
    wr_x = 0.37 + g.flare_r * 0.10 - g.pinch_r * 0.14
    sphere(wl_x, ny - 0.15, nz + 0.12, 0.26 - g.pinch_l * 0.04, nose_col)
    sphere(wr_x, ny - 0.15, nz + 0.12, 0.26 - g.pinch_r * 0.04, nose_col)

    nl_x = -0.25 - g.flare_l * 0.06 + g.pinch_l * 0.10
    nr_x = 0.25 + g.flare_r * 0.06 - g.pinch_r * 0.10
    nl_r = max(0.04, 0.13 + g.flare_l * 0.05 - g.pinch_l * 0.08)
    nr_r = max(0.04, 0.13 + g.flare_r * 0.05 - g.pinch_r * 0.08)
    sphere(nl_x, ny - 0.24, nz + 0.33, nl_r, 0x240a0c)
    sphere(nr_x, ny - 0.24, nz + 0.33, nr_r, 0x240a0c)

    if g.snot_l > 0.5 and g.pinch_l < 0.7:
        sr = 0.06 + 0.09 * (g.snot_l / 100.0)
        sphere(nl_x, ny - 0.34 - g.drip_l * 0.5, nz + 0.34, sr, 0xa2e635)
        sphere(nl_x, ny - 0.38 - g.drip_l, nz + 0.36, sr * 0.75, 0xc8f04e)
    if g.snot_r > 0.5 and g.pinch_r < 0.7:
        sr = 0.06 + 0.09 * (g.snot_r / 100.0)
        sphere(nr_x, ny - 0.34 - g.drip_r * 0.5, nz + 0.34, sr, 0xa2e635)
        sphere(nr_x, ny - 0.38 - g.drip_r, nz + 0.36, sr * 0.75, 0xc8f04e)

    # --- 3D PINCHING FINGERS ---
    finger_col = 0xf0be96
    nail_col = 0xfad8c8
    if g.pinch_l > 0.02:
        fx = lerp(-2.35, -0.58, g.pinch_l)
        fy = ny - 0.18
        fz = nz + 0.30
        cube(fx - 0.55, fy, fz, 1.25, 0.34, 0.34, finger_col, 0.0, 0.0, 0.12)
        sphere(fx + 0.05, fy + 0.06, fz, 0.18, finger_col)
        cube(fx + 0.06, fy + 0.12, fz + 0.13, 0.18, 0.12, 0.06, nail_col)
    if g.pinch_r > 0.02:
        fx = lerp(2.35, 0.58, g.pinch_r)
        fy = ny - 0.18
        fz = nz + 0.30
        cube(fx + 0.55, fy, fz, 1.25, 0.34, 0.34, finger_col, 0.0, 0.0, -0.12)
        sphere(fx - 0.05, fy + 0.06, fz, 0.18, finger_col)
        cube(fx - 0.06, fy + 0.12, fz + 0.13, 0.18, 0.12, 0.06, nail_col)

    for sp in g.chin_splats:
        sphere(sp.x, sp.y + bob_y, sp.z, sp.r, sp.col)

def draw_plate():
    px = g.plate_x
    py = g.plate_y + math.sin(t() * 34.0) * 0.025 * g.plate_shake
    pz = g.plate_z

    well_col = 0xeaffdc if g.catch_flash > 0.0 else 0xffffff
    rim_col = 0x5898d8 if g.catch_flash <= 0.0 else 0x6ce868

    # Ceramic dinner plate (foot ring + outer rim + blue glaze ring + inner well)
    cyl(px, py - 0.03, pz, 0.58, 0.04, 0xc4d0dc)
    cyl(px, py, pz, 0.88, 0.055, 0xf2f6fa)
    cyl(px, py + 0.042, pz, 0.78, 0.022, rim_col)
    cyl(px, py + 0.055, pz, 0.67, 0.024, well_col)

    # Snot globs piled onto the plate!
    for gl in g.plate_globs:
        sphere(px + gl.ox, py + 0.08 + gl.oy, pz + gl.oz, gl.r, gl.col)

def draw_particles():
    for b in g.blobs:
        sphere(b.x, b.y, b.z, b.r, b.col)
    for p in g.puffs:
        sphere(p.x, p.y, p.z, p.r, p.col)
    for b in g.blood:
        sphere(b.x, b.y, b.z, b.r, 0xd81420)
    for c in g.chunks:
        sphere(c.x, c.y, c.z, c.r, c.col)
        if c.is_eye:
            sphere(c.x, c.y, c.z + c.r * 0.82, c.r * 0.42, 0x161a24)

def draw_bar(x, y, w, h, pct, fill_col, bg_col=0x141824):
    rect(x - 1, y - 1, w + 2, h + 2, 0x090c14)
    rect(x, y, w, h, bg_col)
    fw = int(w * clamp(pct, 0.0, 1.0))
    if fw > 0:
        rect(x, y, fw, h, fill_col)

def draw_hud():
    # Top translucent bar
    rect(0, 0, 320, 34, 0x980b101a)

    # Left Nostril Gauge
    l_pinch_col = 0xffe44d if g.pinch_l > 0.5 else 0x8aa0b8
    text("L NOSTRIL", 6, 4, 0xdff6ff, small=True)
    text("[A]" if g.pinch_l < 0.5 else "[A PINCH]", 52, 4, l_pinch_col, small=True)
    draw_bar(6, 15, 92, 9, g.snot_l / 100.0, 0x9de635 if g.snot_l > 0 else 0x445566)
    text(f"{int(math.ceil(g.snot_l))}%", 6, 25, 0xbef578, small=True)

    # Right Nostril Gauge
    r_pinch_col = 0xffe44d if g.pinch_r > 0.5 else 0x8aa0b8
    text("R NOSTRIL", 222, 4, 0xdff6ff, small=True)
    text("[D]" if g.pinch_r < 0.5 else "[D PINCH]", 268, 4, r_pinch_col, small=True)
    draw_bar(222, 15, 92, 9, g.snot_r / 100.0, 0x9de635 if g.snot_r > 0 else 0x445566)
    text(f"{int(math.ceil(g.snot_r))}%", 294, 25, 0xbef578, small=True)

    # Center Timer & Plate Catch %
    ctext(f"{g.timer:.1f}s", 4, 0xffffff, small=False)
    total_b = g.caught_blobs + g.missed_blobs
    clean_pct = 100 if total_b == 0 else int(g.caught_blobs * 100 / total_b)
    c_col = 0x88ff88 if g.catch_flash > 0 else (0xff8888 if g.miss_flash > 0 else 0xb8d4e8)
    ctext(f"PLATE {clean_pct}%", 20, c_col, small=True)

    # Bottom-Left: PRESSURE Meter | Bottom-Right: NOSE HEAT Meter
    press_f = clamp(g.pressure, 0.0, 1.0)
    if press_f < 0.25:
        p_col = 0x48b8f0
        p_tag = "LOW"
    elif press_f < 0.76:
        p_col = 0x9de635
        p_tag = "BLAST!"
    else:
        p_col = 0xff2c2c if (int(t() * 14) % 2 == 0) else 0xffa03b
        p_tag = "POP!!"

    rect(6, 199, 148, 23, 0x9c0b101a)
    text("PRESSURE", 10, 202, 0xdcf4ff, small=True)
    text(f"{int(press_f * 100)}% {p_tag}", 92, 202, p_col, small=True)
    draw_bar(10, 212, 140, 7, press_f, p_col)

    heat_f = clamp(g.heat / 100.0, 0.0, 1.0)
    if heat_f < 0.45:
        h_col = 0x56d879
    elif heat_f < 0.75:
        h_col = 0xf5c842
    else:
        h_col = 0xff2c2c if (int(t() * 14) % 2 == 0) else 0xff7a4d

    rect(166, 199, 148, 23, 0x9c0b101a)
    text("NOSE HEAT", 170, 202, 0xffd0d0 if heat_f > 0.7 else 0xdce6f2, small=True)
    text(f"{int(g.heat)}%", 288, 202, h_col, small=True)
    draw_bar(170, 212, 140, 7, heat_f, h_col)

    # Contextual center warnings / instructions
    both_pinched = g.pinch_l > 0.5 and g.pinch_r > 0.5
    if press_f >= 0.76:
        if int(t() * 12) % 2 == 0:
            ctext("MAX PRESSURE! RELEASE A OR D TO BLAST!", 39, 0xff3b3b, small=True)
    elif heat_f >= 0.76:
        if int(t() * 10) % 2 == 0:
            ctext("NOSE OVERHEATING! RELEASE SPACE!", 39, 0xff5242, small=True)
    elif g.need_pressure_hint > 0.0:
        ctext("HOLD A+D+SPACE TO BUILD PRESSURE, RELEASE TO BLAST!", 39, 0xffe44d, small=True)
    elif both_pinched and press_f >= 0.25:
        ctext("PRESSURE BUILT! RELEASE A OR D TO BLAST!", 39, 0x9de635, small=True)
    elif g.timer < 4.5 and press_f < 0.12:
        ctext("HOLD A+D+SPACE TO BUILD PRESSURE, RELEASE TO BLAST!", 39, 0xc8ecff, small=True)

    # Bottom Control Hints
    rect(0, 226, 320, 14, 0xb0080c14)
    ctext("A+D+SPACE:CHARGE  RELEASE A/D:BLAST  ARROWS/MOUSE:PLATE", 229, 0xc8dce8, small=True)

def draw_title_overlay():
    rect(0, 0, 320, 48, 0xa80a0e18)
    ctext("BLOW IT", 8, 0xbef542, small=False)
    ctext("HOLD A+D+SPACE TO BUILD PRESSURE, RELEASE TO BLAST!", 25, 0xe8f4ff, small=True)
    ctext("CATCH SNOT ON YOUR PLATE - DONT POP OR BLEED!", 35, 0x9ec4d8, small=True)

    rect(16, 194, 288, 36, 0xb40a0e18)
    ctext("A/D:PINCH  SPACE:BLOW  WASD/ARROWS/MOUSE:PLATE", 200, 0xd8e8f4, small=True)
    pcol = 0xffe44d if int(t() * 3.0) % 2 == 0 else 0xffffff
    ctext("PRESS SPACE OR CLICK TO START", 213, pcol, small=False)

def draw_over_overlay():
    rect(26, 46, 268, 148, 0xd80c101a)
    rect(28, 48, 264, 144, 0x30ffffff)
    rect(30, 50, 260, 140, 0xe60c101a)

    if g.win:
        ctext("PLATE LICKED CLEAN!", 62, 0x8ef552, small=False)
        ctext("SWEET, SWEET BREATHING RELIEF!", 80, 0xd8f4ff, small=True)
    else:
        title_s = "HEAD POPPED!" if g.fail_reason == "HEAD POPPED" else "NOSEBLEED!"
        ctext(title_s, 62, 0xff3b3b, small=False)
        sub_s = "RELEASE A/D BEFORE MAX PRESSURE!" if g.fail_reason == "HEAD POPPED" else "PAUSING COOLS YOUR NOSE DOWN!"
        ctext(sub_s, 80, 0xffc8c8, small=True)

    total_b = g.caught_blobs + g.missed_blobs
    clean_pct = 100 if total_b == 0 else int(g.caught_blobs * 100 / total_b)
    cleared_pct = int(((100.0 - g.snot_l) + (100.0 - g.snot_r)) * 0.5)

    ctext(f"TIME: {g.timer:.2f}s   CLEARED: {cleared_pct}%", 100, 0xe8f0ff, small=True)
    ctext(f"PLATE CATCH: {clean_pct}%  ({g.caught_blobs} BLOBS)", 112, 0xbef578, small=True)
    if not challenge_mode():
        ctext(f"SCORE: {g.score}   BEST: {g.best}", 130, 0xffe44d, small=False)
        pcol = 0xffffff if int(t() * 3.0) % 2 == 0 else 0xffe44d
        ctext("PRESS SPACE OR R TO RETRY", 162, pcol, small=True)
    else:
        ctext(f"SCORE: {g.score}", 134, 0xffe44d, small=False)

def _draw():
    cls(0x16222c)
    sx = (rnd(1.0) - 0.5) * 0.24 * g.shake
    sy = (rnd(1.0) - 0.5) * 0.24 * g.shake
    cam(sx, -0.04 + sy, 6.25, 0.0, -0.22, 0.0, 48)
    light(0.28, 0.55, 0.80, ambient=0.55)

    draw_bathroom_bg()
    draw_face()
    draw_plate()
    draw_particles()

    # Screen red pain vignette when overheating or max pressure
    if g.state == "play" and (g.heat > 65.0 or g.pressure > 0.72):
        hf = clamp((g.heat - 65.0) / 35.0, 0.0, 1.0)
        pf = clamp((g.pressure - 0.72) / 0.28, 0.0, 1.0)
        a = int(max(hf, pf) * 85)
        vcol = (a << 24) | 0xff1818
        rect(0, 0, 320, 10, vcol)
        rect(0, 230, 320, 10, vcol)
        rect(0, 10, 10, 220, vcol)
        rect(310, 10, 10, 220, vcol)

    if g.state == "title":
        draw_title_overlay()
    elif g.state == "verb":
        ui_verb_flash("BLOW IT!", "A+D+SPACE CHARGE, CATCH ON PLATE!", g.verb_t / 0.9)
    elif g.state == "play":
        draw_hud()
    elif g.state == "win_lick":
        prog = clamp(1.0 - g.anim_t / g.anim_dur, 0.0, 1.0)
        if prog > 0.84:
            ctext("ALL CLEAN! DELICIOUS!", 10, 0x8ef552, small=False)
        elif prog > 0.20:
            ctext("SLURP! DELICIOUS!", 10, 0xff9ec4, small=False)
    elif g.state == "fail_anim":
        # No scoreboard overlay! Let the head pop / nosebleed animation play cleanly.
        if g.fail_reason == "HEAD POPPED" and g.pop_exploded:
            ctext("KABOOM!!", 10, 0xff3b3b, small=False)
        elif g.fail_reason == "NOSEBLEED":
            ctext("NOSEBLEED!!", 10, 0xff3b3b, small=False)
    else:
        draw_over_overlay()
