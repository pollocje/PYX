# CANDLE RACE
import math
from pyx_ui import ui_verb_flash
from pyx_score import quick_score, fmt_detail

class Obj:
    pass

g = Obj()
g.best = 0

PLACE_PTS = [500, 300, 150, 50, 0]
PLACE_NAMES = ["1ST", "2ND", "3RD", "4TH", "5TH"]
WAX_COLORS = [
    0xf4e8c1,  # cream
    0xd94848,  # crimson
    0x4ba662,  # forest
    0x4a7fd4,  # cobalt
    0xc968b8,  # plum
    0xe8a435,  # amber
    0x48b5ad,  # teal
]
SHAPES = ["pillar", "taper", "lumpy", "jar", "twisted"]
STANDARD_MODS = ["dynamite", "hollow", "blowtorch", "extra_wicks"]
RARE_MODS = ["plastic", "ice"]
WAX_TYPES = [
    ("SOY", 1.24),
    ("PARAFFIN", 1.00),
    ("BEESWAX", 0.76),
]
MOD_LABELS = {
    "normal": "PLAIN WAX",
    "dynamite": "DYNAMITE STICK!",
    "hollow": "HOLLOWED BACK!",
    "blowtorch": "MINI BLOWTORCH!",
    "plastic": "RARE 100% PLASTIC TRAP!",
    "ice": "RARE ICE CUBE ON WICK!",
    "extra_wicks": "SECRET BACK WICKS!",
}

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)

def lerp(a, b, f):
    return a + (b - a) * f

def hypot(a, b):
    return math.sqrt(a * a + b * b)

def ctext(s, y, col, small=False):
    cw = 4 if small else 7
    x = int(160 - len(s) * cw * 0.5)
    text(s, x + 1, y + 1, 0x08060c, small=small)
    text(s, x, y, col, small=small)

def btext(s, x, y, col, small=False):
    text(s, int(x) + 1, int(y) + 1, 0x08060c, small=small)
    text(s, int(x), int(y), col, small=small)

def rot_xz(lx, lz, ry):
    c = math.cos(ry)
    s = math.sin(ry)
    return lx * c - lz * s, lx * s + lz * c

def project(wx, wy, wz, cx, cy, cz, tx, ty, tz, fov):
    fx, fy, fz = tx - cx, ty - cy, tz - cz
    fl = math.sqrt(fx * fx + fy * fy + fz * fz)
    if fl < 0.0001:
        return 160.0, 120.0, False
    fx, fy, fz = fx / fl, fy / fl, fz / fl
    # R = normalize(F x (0,1,0)) = (-fz, 0, fx)
    rx, ry_v, rz = -fz, 0.0, fx
    rl = math.sqrt(rx * rx + rz * rz)
    if rl < 0.0001:
        rx, rz = 1.0, 0.0
    else:
        rx, rz = rx / rl, rz / rl
    # U = R x F
    ux = ry_v * fz - rz * fy
    uy = rz * fx - rx * fz
    uz = rx * fy - ry_v * fx
    px, py, pz = wx - cx, wy - cy, wz - cz
    vx = px * rx + py * ry_v + pz * rz
    vy = px * ux + py * uy + pz * uz
    vz = px * fx + py * fy + pz * fz
    if vz <= 0.1:
        return 160.0, 120.0, False
    th = math.tan(fov * 0.5 * 3.14159265 / 180.0)
    aspect = 320.0 / 240.0
    nx = vx / (vz * th * aspect)
    ny = vy / (vz * th)
    return (nx * 0.5 + 0.5) * 320.0, (0.5 - ny * 0.5) * 240.0, True

def spawn_fx(x, y, z, vx, vy, vz, col, r, life, grav=3.5):
    p = Obj()
    p.x, p.y, p.z = x, y, z
    p.vx, p.vy, p.vz = vx, vy, vz
    p.col = col
    p.r = r
    p.life = life
    p.max_life = life
    p.grav = grav
    g.fx.append(p)

def spawn_pop(x, y, z, txt, col):
    pop = Obj()
    pop.x, pop.y, pop.z = x, y, z
    pop.txt = txt
    pop.col = col
    pop.life = 1.4
    g.pops.append(pop)

def make_round():
    g.candles = []
    g.fx = []
    g.pops = []
    g.finish_order = []
    g.pick_idx = -1
    g.hover_idx = 2
    g.pick_timer = 9.0
    g.burn_timer = 0.0
    g.shake = 0.0
    g.flash = 0.0
    g.round_pts = 0
    g.round_place = 5

    # Shuffle shapes and colors
    shapes = list(SHAPES)
    colors = list(WAX_COLORS)
    for i in range(len(shapes) - 1, 0, -1):
        j = int(rnd(i + 1))
        shapes[i], shapes[j] = shapes[j], shapes[i]
    for i in range(len(colors) - 1, 0, -1):
        j = int(rnd(i + 1))
        colors[i], colors[j] = colors[j], colors[i]

    # Pick 1 or 2 standard back-side mods; plastic & ice are genuinely rare (~12% chance, max 1 per run)
    mods_pool = list(STANDARD_MODS)
    for i in range(len(mods_pool) - 1, 0, -1):
        j = int(rnd(i + 1))
        mods_pool[i], mods_pool[j] = mods_pool[j], mods_pool[i]
    num_mods = 1 if rnd(1.0) < 0.55 else 2
    slot_mods = ["normal"] * 5
    slots = [0, 1, 2, 3, 4]
    for i in range(4, 0, -1):
        j = int(rnd(i + 1))
        slots[i], slots[j] = slots[j], slots[i]
    for k in range(num_mods):
        slot_mods[slots[k]] = mods_pool[k]

    if (not g.rare_spawned) and rnd(1.0) < 0.13:
        rare_mod = RARE_MODS[int(rnd(len(RARE_MODS)))]
        slot_mods[slots[num_mods]] = rare_mod
        g.rare_spawned = True

    # Shuffle thickness tiers so every lineup has clear thin / medium / thick variety
    thick_tiers = [0, 0, 1, 2, 2]
    for i in range(4, 0, -1):
        j = int(rnd(i + 1))
        thick_tiers[i], thick_tiers[j] = thick_tiers[j], thick_tiers[i]

    for i in range(5):
        c = Obj()
        c.idx = i
        c.base_x = (i - 2) * 1.36
        c.x = c.base_x
        c.y = 0.0
        c.z = 0.0
        c.ry = 0.0
        c.shape = shapes[i]
        c.col = colors[i]
        c.mod = slot_mods[i]

        # Distinct thickness & height so physical properties are unmistakable
        tier = thick_tiers[i]
        if c.shape == "taper":
            tier = 0
        elif c.shape == "jar" and tier == 0:
            tier = 1

        if tier == 0:
            c.r = 0.14 + rnd(0.045)
            c.thick_lbl = "THIN"
        elif tier == 1:
            c.r = 0.24 + rnd(0.06)
            c.thick_lbl = "MED"
        else:
            c.r = 0.36 + rnd(0.08)
            c.thick_lbl = "THICK"

        if c.shape == "taper":
            c.h0 = 1.65 + rnd(0.55)
        elif c.shape == "jar":
            c.h0 = 0.95 + rnd(0.45)
        else:
            c.h0 = 0.95 + rnd(1.25)
        c.h = c.h0

        if c.h0 < 1.32:
            c.height_lbl = "SHORT"
        elif c.h0 < 1.82:
            c.height_lbl = "MID"
        else:
            c.height_lbl = "TALL"

        # Number of wicks scales realistically with thickness (1..4)
        if tier == 0:
            c.wicks = 1 if rnd(1.0) < 0.65 else 2
        elif tier == 1:
            c.wicks = 1 + int(rnd(3))
        else:
            c.wicks = 1 + int(rnd(4))

        # Wax type affects burn speed
        wt_name, wt_mul = WAX_TYPES[int(rnd(len(WAX_TYPES)))]
        c.wax_name = wt_name
        c.wax_mul = wt_mul

        c.lit = False
        c.done = False
        c.place = 0
        c.triggered = False
        c.drip_t = rnd(0.3)
        c.smoke_t = 0.0
        c.seed_off = rnd(10.0)

        # Physical burn rate: strongly driven by thickness (cross-section), wick count, and wax type!
        area_factor = (0.25 / c.r) ** 1.55
        wick_factor = 0.50 + 0.50 * c.wicks
        c.base_rate = 0.24 * area_factor * wick_factor * c.wax_mul
        c.sx = 160.0
        c.sy = 120.0
        c.base_sx = 160.0
        g.candles.append(c)

def start_run():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "pick"
    g.submitted = False
    g.score = 0
    g.round = 1
    g.round_results = []
    g.rare_spawned = False
    make_round()
    sfx("pick", 0.7)

def end_run():
    g.state = "over"
    g.over_t = t()
    g.score = quick_score(g.score / 1500.0)
    if g.score > g.best:
        g.best = g.score
    if not g.submitted:
        g.submitted = True
        detail = fmt_detail(" ".join([PLACE_NAMES[res - 1] for res in g.round_results]))
        challenge_submit(g.score, detail)

def lock_pick(idx):
    g.pick_idx = idx
    g.state = "burn"
    g.burn_timer = 0.0
    for c in g.candles:
        c.lit = True
    sfx("ignite", 0.9)

def finish_candle(c):
    if c.done:
        return
    c.done = True
    c.h = 0.05
    g.finish_order.append(c.idx)
    c.place = len(g.finish_order)
    col = 0xffdd55 if c.idx == g.pick_idx else 0xffffff
    spawn_pop(c.x, 0.7, c.z, PLACE_NAMES[c.place - 1] + "!", col)
    for k in range(6):
        ang = rnd(6.28)
        spawn_fx(
            c.x, 0.25, c.z,
            math.cos(ang) * (1.2 + rnd(1.0)),
            1.8 + rnd(1.5),
            math.sin(ang) * (1.2 + rnd(1.0)),
            col, 0.04, 0.55, 4.5
        )
    if c.idx == g.pick_idx:
        sfx("win" if c.place <= 2 else "pick", 0.85)

def resolve_round():
    # Rank any remaining unfinished candles by remaining height ascending
    rem = [c for c in g.candles if not c.done]
    rem.sort(key=lambda c: c.h / max(0.01, c.h0))
    for c in rem:
        c.done = True
        g.finish_order.append(c.idx)
        c.place = len(g.finish_order)

    picked = g.candles[g.pick_idx]
    g.round_place = picked.place
    g.round_pts = PLACE_PTS[picked.place - 1]
    g.score += g.round_pts
    g.round_results.append(picked.place)
    g.state = "round_end"
    g.round_end_t = 2.6
    if picked.place == 1:
        sfx("win", 1.0)
    elif picked.place >= 4:
        sfx("fizzle", 0.7)

def get_cam():
    if g.state == "title":
        return 0.0, 2.85, 8.7, 0.0, 1.05, 0.0, 52.0
    if g.state in ("pick", "verb"):
        return 0.0, 2.80, 8.9, 0.0, 1.12, 0.0, 52.0
    sx = (rnd(2.0) - 1.0) * g.shake
    sy = (rnd(2.0) - 1.0) * g.shake
    return sx, 2.90 + sy, 8.7, 0.0, 1.05, 0.0, 52.0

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
        g.last_mx = mouse_x()
        g.last_my = mouse_y()
        g.round = 1
        g.score = 0
        g.round_results = []
        g.rare_spawned = False
        make_round()
        for c in g.candles:
            c.lit = True

def update_fx(d):
    kept = []
    for p in g.fx:
        p.life -= d
        if p.life > 0:
            p.vy -= p.grav * d
            p.x += p.vx * d
            p.y += p.vy * d
            p.z += p.vz * d
            if p.y < 0.03:
                p.y = 0.03
                p.vx *= 0.4
                p.vz *= 0.4
                p.vy = 0.0
            kept.append(p)
    g.fx = kept

    kp = []
    for pop in g.pops:
        pop.life -= d
        if pop.life > 0:
            pop.y += 0.55 * d
            kp.append(pop)
    g.pops = kp

def _update():
    d = min(dt(), 0.05)
    g.shake = max(0.0, g.shake - d * 0.45)
    g.flash = max(0.0, g.flash - d * 2.5)
    update_fx(d)

    if g.state == "title":
        for c in g.candles:
            c.ry += d * 0.55
            c.drip_t -= d
            if c.drip_t <= 0:
                c.drip_t = 0.35 + rnd(0.5)
                ang = rnd(6.28)
                spawn_fx(
                    c.x + math.cos(ang) * c.r * 0.9,
                    c.h - 0.05,
                    c.z + math.sin(ang) * c.r * 0.9,
                    0.0, -0.3, 0.0, c.col, 0.035, 0.65, 1.8
                )
        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            start_run()
        return

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "pick"
        return

    if g.state == "pick":
        g.pick_timer -= d
        mx, my = mouse_x(), mouse_y()
        if abs(mx - g.last_mx) > 1.5 or abs(my - g.last_my) > 1.5:
            best_i = g.hover_idx
            best_d = 999.0
            for c in g.candles:
                dist = abs(mx - c.base_sx)
                if dist < best_d:
                    best_d = dist
                    best_i = c.idx
            if best_i != g.hover_idx:
                g.hover_idx = best_i
                sfx("pick", 0.35)
            g.last_mx = mx
            g.last_my = my

        if btnp(0) or keyp("left") or keyp("a"):
            g.hover_idx = (g.hover_idx - 1) % 5
            sfx("pick", 0.45)
        if btnp(1) or keyp("right") or keyp("d"):
            g.hover_idx = (g.hover_idx + 1) % 5
            sfx("pick", 0.45)

        for c in g.candles:
            if c.idx == g.hover_idx:
                c.x = lerp(c.x, c.base_x * 0.85, min(1.0, d * 10.0))
                c.z = lerp(c.z, 1.25, min(1.0, d * 10.0))
                c.y = lerp(c.y, 0.16, min(1.0, d * 10.0))
                c.ry += d * 2.45
            else:
                c.x = lerp(c.x, c.base_x, min(1.0, d * 10.0))
                c.z = lerp(c.z, 0.0, min(1.0, d * 10.0))
                c.y = lerp(c.y, 0.0, min(1.0, d * 10.0))
                # Gently return to front face
                c.ry = lerp(c.ry % 6.283185, 0.0, min(1.0, d * 6.0))

        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            lock_pick(g.hover_idx)
            return
        if g.pick_timer <= 0.0:
            lock_pick(g.hover_idx)
            return
        return

    if g.state == "burn":
        g.burn_timer += d
        for c in g.candles:
            c.x = lerp(c.x, c.base_x, min(1.0, d * 9.0))
            c.z = lerp(c.z, 0.0, min(1.0, d * 9.0))
            c.y = lerp(c.y, 0.0, min(1.0, d * 9.0))
            # Turn slightly so back-side gags are partially visible during race!
            target_ry = 0.75 if c.mod != "normal" else 0.0
            c.ry = lerp(c.ry % 6.283185, target_ry, min(1.0, d * 4.0))

            if c.done:
                continue

            rate = c.base_rate
            if c.mod == "hollow":
                rate = c.base_rate * 1.75
                if not c.triggered and c.h < c.h0 * 0.86:
                    c.triggered = True
                    spawn_pop(c.x, c.h + 0.5, c.z, "HOLLOW!", 0xffaa44)
            elif c.mod == "blowtorch":
                rate = c.base_rate * 1.70
                if not c.triggered and c.h < c.h0 * 0.88:
                    c.triggered = True
                    spawn_pop(c.x, c.h + 0.5, c.z, "TORCH!", 0x55ccff)
                # Blue flame jet particles
                bx, bz = rot_xz(0.0, -(c.r + 0.14), c.ry)
                if rnd(1.0) < 0.55:
                    spawn_fx(c.x + bx, min(c.h, 0.55) + 0.25, c.z + bz,
                             (rnd(1.0) - 0.5) * 0.4, 2.2 + rnd(1.2), (rnd(1.0) - 0.5) * 0.4,
                             0x44ccff, 0.045, 0.22, -1.0)
            elif c.mod == "extra_wicks":
                # Adds 2 real secret wicks to the wick multiplier
                wick_boost = (0.50 + 0.50 * (c.wicks + 2)) / (0.50 + 0.50 * c.wicks)
                rate = c.base_rate * wick_boost
                if not c.triggered and c.h < c.h0 * 0.88:
                    c.triggered = True
                    spawn_pop(c.x, c.h + 0.5, c.z, "+2 WICKS!", 0xffcc44)
            elif c.mod == "plastic":
                rate = c.base_rate * 0.16
                c.smoke_t -= d
                if c.smoke_t <= 0:
                    c.smoke_t = 0.18
                    spawn_fx(c.x, c.h + 0.2, c.z,
                             (rnd(1.0) - 0.5) * 0.35, 1.1 + rnd(0.5), (rnd(1.0) - 0.5) * 0.35,
                             0x3a3a42, 0.06, 0.55, -0.5)
                if not c.triggered and g.burn_timer > 1.3:
                    c.triggered = True
                    sfx("fizzle", 0.75)
                    spawn_pop(c.x, c.h + 0.5, c.z, "PLASTIC!", 0xff5555)
            elif c.mod == "ice":
                rate = c.base_rate * 0.22
                c.smoke_t -= d
                if c.smoke_t <= 0:
                    c.smoke_t = 0.22
                    spawn_fx(c.x, c.h + 0.1, c.z,
                             (rnd(1.0) - 0.5) * 0.6, 0.5 + rnd(0.4), (rnd(1.0) - 0.5) * 0.6,
                             0x88eeff, 0.045, 0.45, 2.5)
                if not c.triggered and g.burn_timer > 1.5:
                    c.triggered = True
                    sfx("fizzle", 0.7)
                    spawn_pop(c.x, c.h + 0.5, c.z, "ICE WET!", 0x77ddff)
            elif c.mod == "dynamite":
                rate = c.base_rate * 1.05
                if not c.triggered and c.h <= c.h0 * 0.62:
                    c.triggered = True
                    c.h = max(0.18, c.h - c.h0 * 0.42)
                    g.shake = 0.18
                    g.flash = 0.85
                    sfx("boom", 1.0)
                    spawn_pop(c.x, c.h + 0.65, c.z, "BOOM!!", 0xff6622)
                    for k in range(14):
                        ang = rnd(6.28)
                        spd = 1.6 + rnd(2.2)
                        spawn_fx(
                            c.x, c.h + 0.2, c.z,
                            math.cos(ang) * spd, 2.0 + rnd(2.2), math.sin(ang) * spd,
                            0xff5522 if k % 2 == 0 else 0xffcc33, 0.065, 0.65, 5.0
                        )
                elif c.triggered:
                    rate = c.base_rate * 1.55

            c.h -= rate * d
            c.drip_t -= d
            if c.drip_t <= 0 and c.mod != "plastic":
                c.drip_t = 0.14 + rnd(0.22)
                ang = rnd(6.28)
                spawn_fx(
                    c.x + math.cos(ang) * c.r * 0.92,
                    c.h - 0.04,
                    c.z + math.sin(ang) * c.r * 0.92,
                    math.cos(ang) * 0.25, -0.1, math.sin(ang) * 0.25,
                    c.col, 0.036, 0.55, 2.2
                )

            if c.h <= 0.06:
                finish_candle(c)

        done_count = len(g.finish_order)
        if done_count >= 5 or (g.burn_timer >= 7.8 and done_count >= 1):
            resolve_round()
        return

    if g.state == "round_end":
        g.round_end_t -= d
        if g.round_end_t <= 0.0 or btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            if g.round >= 3:
                end_run()
            else:
                g.round += 1
                make_round()
                g.state = "pick"
                sfx("pick", 0.7)
        return

    if g.state == "over":
        if not challenge_mode() and (t() - g.over_t > 0.55):
            if btnp(4) or mouse_btnp(0) or keyp("r") or keyp("space") or keyp("enter"):
                start_run()
        return

def draw_flame(wx, wy, wz, phase, scale=1.0, blue=False):
    flick = 1.0 + 0.18 * math.sin(t() * 19.0 + phase) + 0.08 * math.cos(t() * 31.0 + phase)
    sway_x = 0.015 * math.sin(t() * 14.0 + phase)
    r_out = 0.075 * scale * flick
    r_in = 0.042 * scale * flick
    c_out = 0x33aaff if blue else 0xff6a18
    c_mid = 0x99eeff if blue else 0xffcc33
    c_core = 0xffffff
    sphere(wx + sway_x, wy + r_out * 0.8, wz, r_out, c_out)
    sphere(wx + sway_x * 0.5, wy + r_out * 1.15, wz, r_in, c_mid)
    sphere(wx, wy + r_in * 0.65, wz, r_in * 0.55, c_core)

def draw_candle(c):
    x, y, z = c.x, c.y, c.z
    ry = c.ry
    r, h = c.r, max(0.05, c.h)

    # Brass saucer plate beneath candle
    cyl(x, y, z, r + 0.16, 0.04, 0xc89a38)
    cyl(x, y + 0.04, z, r + 0.09, 0.03, 0xe8bc52)
    if g.state == "pick" and c.idx == g.hover_idx:
        cyl(x, y - 0.01, z, r + 0.24, 0.02, 0xffe066)
    elif g.state in ("burn", "round_end") and c.idx == g.pick_idx:
        cyl(x, y - 0.01, z, r + 0.25, 0.025, 0xffd23f)

    by = y + 0.06
    # Draw wax body according to shape
    if c.shape == "pillar":
        cyl(x, by, z, r, h, c.col)
        cyl(x, by + h - 0.03, z, r * 0.92, 0.04, 0xfff5dc)
    elif c.shape == "taper":
        s1 = h * 0.40
        s2 = h * 0.35
        s3 = h * 0.25
        cyl(x, by, z, r * 1.12, s1, c.col)
        cyl(x, by + s1, z, r * 0.94, s2, c.col)
        cyl(x, by + s1 + s2, z, r * 0.78, s3, c.col)
    elif c.shape == "lumpy":
        cyl(x, by, z, r * 0.92, h, c.col)
        for k in range(4):
            ly = by + h * (0.22 + k * 0.20)
            if ly < by + h:
                lx, lz = rot_xz(math.cos(k * 2.1 + c.seed_off) * r * 0.65,
                                math.sin(k * 2.1 + c.seed_off) * r * 0.65, ry)
                sphere(x + lx, ly, z + lz, r * 0.36, c.col)
        # Wax drip along front-side
        dx, dz = rot_xz(r * 0.85, 0.12, ry)
        tube(x + dx, by + h * 0.92, z + dz, x + dx, by + h * 0.25, z + dz, r * 0.16, c.col)
    elif c.shape == "jar":
        # Glass jar outer wall + inner wax
        cyl(x, by, z, r * 1.06, min(c.h0 * 1.05, c.h0 + 0.08), 0x8eaabb)
        cyl(x, by + 0.03, z, r * 0.92, h * 0.96, c.col)
    elif c.shape == "twisted":
        segs = 6
        sh = h / segs
        for k in range(segs):
            cube(x, by + (k + 0.5) * sh, z, r * 1.55, sh * 1.05, r * 1.55, c.col, 0, ry + k * 0.38, 0)

    # Top wicks (clearly visible count & charred tips)
    w_spread = r * 0.46
    for wi in range(c.wicks):
        if c.wicks == 1:
            wlx, wlz = 0.0, 0.0
        else:
            ang = wi * 6.28318 / c.wicks
            wlx, wlz = math.cos(ang) * w_spread, math.sin(ang) * w_spread
        wx, wz = rot_xz(wlx, wlz, ry)
        wy = by + h
        tube(x + wx, wy - 0.02, z + wz, x + wx, wy + 0.17, z + wz, 0.024, 0x26201c)
        sphere(x + wx, wy + 0.175, z + wz, 0.028, 0x101014)
        if c.lit and not c.done:
            draw_flame(x + wx, wy + 0.16, z + wz, c.seed_off + wi * 1.7, 0.95)

    # Hidden back-side joke models (local -Z is the back face!)
    if c.mod == "dynamite" and (not c.triggered or c.h > 0.22):
        # Red dynamite stick + fuse taped to the back
        dx, dz = rot_xz(0.0, -(r + 0.09), ry)
        dh = min(0.55, h * 0.65)
        dy = by + h * 0.32
        cyl(x + dx, dy, z + dz, 0.085, dh, 0xd82828)
        cyl(x + dx, dy + dh * 0.35, z + dz, 0.092, 0.07, 0xeeeeee)
        # Black tape straps
        cyl(x + dx, dy + dh * 0.18, z + dz, 0.094, 0.04, 0x1e1e24)
        cyl(x + dx, dy + dh * 0.78, z + dz, 0.094, 0.04, 0x1e1e24)
        # Fuse
        fx, fz = rot_xz(0.0, -(r + 0.09), ry)
        tube(x + fx, dy + dh, z + fz, x + fx * 1.05, dy + dh + 0.18, z + fz * 1.05, 0.015, 0x998866)
        if c.lit and not c.triggered:
            draw_flame(x + fx * 1.05, dy + dh + 0.18, z + fz * 1.05, c.seed_off + 4.0, 0.65)

    elif c.mod == "hollow":
        # Dark hollowed-out wax cavity along the back
        hx, hz = rot_xz(0.0, -(r * 0.72), ry)
        ch = max(0.06, h * 0.85)
        cyl(x + hx, by + 0.05, z + hz, r * 0.56, ch, 0x261a1e)
        sphere(x + hx, by + ch * 0.5, z + hz, r * 0.48, 0x181014)

    elif c.mod == "blowtorch":
        # Mini blue fuel canister + brass nozzle aimed up at the back
        tx, tz = rot_xz(0.0, -(r + 0.12), ry)
        th = min(0.42, h * 0.55)
        cyl(x + tx, by + 0.04, z + tz, 0.09, th, 0x2277dd)
        cyl(x + tx, by + 0.04 + th, z + tz, 0.035, 0.14, 0xd4a438)
        if c.lit and not c.done:
            draw_flame(x + tx, by + 0.18 + th, z + tz, c.seed_off, 1.1, blue=True)

    elif c.mod == "plastic":
        # Bright yellow "100% PLASTIC" warning sticker on the back
        px, pz = rot_xz(0.0, -(r + 0.03), ry)
        sh = min(0.44, h * 0.55)
        sy = by + h * 0.35
        cube(x + px, sy, z + pz, r * 0.95, sh, 0.06, 0xf2d024, 0, ry, 0)
        cube(x + px, sy + sh * 0.25, z + pz, r * 0.80, 0.05, 0.08, 0xd82828, 0, ry, 0)
        cube(x + px, sy - sh * 0.22, z + pz, r * 0.80, 0.05, 0.08, 0x1c1c22, 0, ry, 0)

    elif c.mod == "ice":
        # Translucent cyan ice cube + wet blue puddle at the back
        ix, iz = rot_xz(0.0, -(r + 0.09), ry)
        cube(x + ix, by + h * 0.55, z + iz, 0.22, 0.22, 0.22, 0x77e6ff, 0.2, ry + 0.3, 0.15)
        cube(x + ix, by + h * 0.58, z + iz, 0.14, 0.14, 0.24, 0xc8f7ff, 0.2, ry + 0.3, 0.15)
        cyl(x + ix, y + 0.02, z + iz, 0.18, 0.02, 0x33aadd)

    elif c.mod == "extra_wicks":
        # Extra wax step & 2 secret wicks tucked behind
        ex1, ez1 = rot_xz(-r * 0.35, -(r + 0.06), ry)
        ex2, ez2 = rot_xz(r * 0.35, -(r + 0.06), ry)
        eh = max(0.05, h * 0.82)
        cyl(x + ex1, by, z + ez1, 0.05, eh, c.col)
        cyl(x + ex2, by, z + ez2, 0.05, eh, c.col)
        tube(x + ex1, by + eh, z + ez1, x + ex1, by + eh + 0.13, z + ez1, 0.016, 0x1e1916)
        tube(x + ex2, by + eh, z + ez2, x + ex2, by + eh + 0.13, z + ez2, 0.016, 0x1e1916)
        if c.lit and not c.done:
            draw_flame(x + ex1, by + eh + 0.13, z + ez1, c.seed_off + 2.1, 0.85)
            draw_flame(x + ex2, by + eh + 0.13, z + ez2, c.seed_off + 3.4, 0.85)

def _draw():
    cls(0x140e18)
    fog(0x140e18, 12, 28)
    light(0.35, 0.9, 0.65, 0.42)

    cx, cy, cz, tx, ty, tz, fov = get_cam()
    cam(cx, cy, cz, tx, ty, tz, fov)

    # Cozy wooden table & room backdrop
    plane(0, -0.02, 0, 18, 10, 0x4d2e1b, tex=True, uv=3)
    cube(0, -0.28, 3.2, 16, 0.5, 0.6, 0x382012)
    cube(0, 2.5, -5.2, 20, 7.0, 0.4, 0x221828)
    cube(0, 0.6, -4.9, 20, 1.4, 0.3, 0x2f2018)

    # Draw candles and record projected screen positions
    for c in g.candles:
        draw_candle(c)
        sx, sy, vis = project(c.x, c.y + c.h + 0.42, c.z, cx, cy, cz, tx, ty, tz, fov)
        c.sx = sx
        c.sy = sy
        bsx, _, _ = project(c.base_x, 0.8, 0.0, cx, cy, cz, tx, ty, tz, fov)
        c.base_sx = bsx

    # Draw particles
    for p in g.fx:
        sphere(p.x, p.y, p.z, p.r * (0.4 + 0.6 * (p.life / p.max_life)), p.col)

    # Flash overlay on dynamite boom
    if g.flash > 0.02:
        alpha = int(clamp(g.flash * 140, 0, 140))
        rect(0, 0, 320, 240, (alpha << 24) | 0xffdd99)

    # 2D Projected Labels over candles
    if g.state == "pick":
        for c in g.candles:
            lx = clamp(c.sx, 18.0, 302.0)
            if c.idx == g.hover_idx:
                btext("#" + str(c.idx + 1), lx - 6, max(28, c.sy - 14), 0xffe066, small=False)
                # Show "100% PLASTIC" text on sticker when spun toward camera
                if c.mod == "plastic" and math.cos(c.ry) < -0.25:
                    bx, bz = rot_xz(0.0, -(c.r + 0.10), c.ry)
                    px, py, pvis = project(c.x + bx, c.y + c.h * 0.45, c.z + bz, cx, cy, cz, tx, ty, tz, fov)
                    if pvis:
                        btext("100% PLASTIC", clamp(px - 24, 6.0, 260.0), clamp(py - 4, 28.0, 198.0), 0xff2222, small=True)
            else:
                btext("#" + str(c.idx + 1), lx - 4, max(30, c.sy - 6), 0xb8aec2, small=True)

    elif g.state in ("burn", "round_end"):
        for c in g.candles:
            if c.done:
                col = 0xffe066 if c.idx == g.pick_idx else 0xe6e0f0
                btext(PLACE_NAMES[c.place - 1], c.sx - 10, max(32, c.sy - 14), col, small=False)
            elif c.idx == g.pick_idx:
                btext("YOU", c.sx - 10, max(32, c.sy - 14), 0xffe066, small=False)

    # Floating popups
    for pop in g.pops:
        px, py, pvis = project(pop.x, pop.y, pop.z, cx, cy, cz, tx, ty, tz, fov)
        if pvis:
            btext(pop.txt, px - len(pop.txt) * 2, clamp(py, 26, 200), pop.col, small=True)

    # Screen HUD & Menus
    if g.state == "title":
        rect(0, 14, 320, 44, 0xb8100a16)
        ctext("CANDLE RACE", 20, 0xffe066, small=False)
        ctext("COMPARE SIZE, WICKS & WAX - SPOT THE FASTEST!", 38, 0xf2e4cf, small=True)
        rect(22, 184, 276, 46, 0xc8100a16)
        ctext("HOVER OR ARROWS: INSPECT & SPIN BACKS", 190, 0x99ddff, small=True)
        ctext("CLICK OR SPACE: START GAME", 204, 0xffe066, small=True)
        if g.best > 0:
            ctext("BEST SCORE: " + str(g.best), 217, 0x88ee99, small=True)
        return

    if g.state == "verb":
        ui_verb_flash("LIGHT IT!", "INSPECT & PICK THE FASTEST CANDLE!", g.verb_t / 0.9)
        return

    # Top bar during play
    rect(0, 0, 320, 22, 0xc0100a16)
    btext("RND " + str(g.round) + "/3", 6, 5, 0xf2e4cf, small=False)
    btext("PTS:" + str(g.score), 246, 5, 0x88ee99, small=False)

    if g.state == "pick":
        t_left = max(0.0, g.pick_timer)
        t_str = str(int(t_left * 10) / 10) + "S"
        t_col = 0xff5555 if t_left < 2.5 else 0xffe066
        ctext("PICK FASTEST: " + t_str, 5, t_col, small=False)
        hc = g.candles[g.hover_idx]
        w_lbl = "1 WICK" if hc.wicks == 1 else (str(hc.wicks) + " WICKS")
        spec_str = "#" + str(hc.idx + 1) + "  " + hc.thick_lbl + "  |  " + w_lbl + "  |  " + hc.height_lbl + "  |  " + hc.wax_name + " WAX"
        rect(0, 206, 320, 34, 0xcc100a16)
        rect(0, 206, 320, 1, 0x554238)
        ctext(spec_str, 211, 0xffe066, small=True)
        ctext("HOVER/ARROWS: SPIN & CHECK BACK   CLICK/SPACE: LOCK #" + str(g.hover_idx + 1), 225, 0xdcd4e6, small=True)

    elif g.state == "burn":
        ctext("BURN RACE! PICK #" + str(g.pick_idx + 1), 5, 0xffaa44, small=False)
        rect(0, 222, 320, 18, 0xc0100a16)
        ctext("WATCH THOSE SECRET BACK MODIFIERS!", 227, 0xdcd4e6, small=True)

    elif g.state == "round_end":
        ctext("ROUND " + str(g.round) + " FINISH", 5, 0xffe066, small=False)
        rect(36, 72, 248, 92, 0xd8120c1a)
        picked = g.candles[g.pick_idx]
        p_col = 0x88ee99 if g.round_place <= 2 else (0xffcc44 if g.round_place == 3 else 0xff6666)
        ctext("YOUR PICK #" + str(g.pick_idx + 1) + ": " + PLACE_NAMES[g.round_place - 1] + "!", 84, p_col, small=False)
        ctext("+" + str(g.round_pts) + " PTS", 104, 0xffe066, small=False)
        ctext("SECRET: " + MOD_LABELS[picked.mod], 126, 0x99ddff, small=True)
        nxt = "CLICK/SPACE: FINAL SCORE" if g.round >= 3 else "CLICK/SPACE: NEXT ROUND"
        ctext(nxt, 146, 0xf2e4cf, small=True)

    elif g.state == "over":
        rect(28, 46, 264, 148, 0xdc120c1a)
        ctext("RACE COMPLETE!", 58, 0xffe066, small=False)
        ctext("FINAL SCORE: " + str(g.score), 80, 0x88ee99, small=False)
        if not challenge_mode():
            ctext("BEST: " + str(g.best), 98, 0x99ddff, small=True)
        summary = ""
        for idx, pl in enumerate(g.round_results):
            if idx > 0:
                summary = summary + "   "
            summary = summary + "R" + str(idx + 1) + ":" + PLACE_NAMES[pl - 1]
        ctext(summary, 120, 0xf2e4cf, small=True)
        ctext("SCORE SUBMITTED!", 142, 0xffaa44, small=True)
        if not challenge_mode():
            ctext("CLICK / SPACE / R: PLAY AGAIN", 168, 0xffe066, small=True)
