# KANGAMILK DELIVERY
# Lunar third-person kangaroo milk delivery!
#   Ground:  A/D (or Left/Right) to aim, HOLD SPACE to charge jump, RELEASE to leap!
#   Mid-Air: WASD / Arrows to keep the milk crate level!
# Short jumps = ~2s light balance. Max jumps = ~10s heavy sway!
# Reach the Moon House with milk left before time runs out.
# Score = Remaining Milk x Time Left.
import math
from pyx_ui import ui_verb_flash
from pyx_score import fmt_detail

TIME_LIMIT = 46.0
HOUSE_Z = -84.0
PAD_RADIUS = 4.6
SAFE_TILT = 0.28
HEAVY_TILT = 0.50
JUG_OFFSETS = [
    (-0.33, -0.18), (0.0, -0.18), (0.33, -0.18),
    (-0.33,  0.18), (0.0,  0.18), (0.33,  0.18),
]
SPILL_QUIPS = [
    "WATCH THE 2%!",
    "MOON MILK GUSHING!",
    "WHOA! DAIRY CRISIS!",
    "IT'S SLOSHING OVER!",
    "NOT THE CALCIUM!",
    "HOLD THAT CRATE!",
]


class Game:
    pass


g = Game()


def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def lerp(a, b, k):
    return a + (b - a) * k


def fmt1(v):
    n = int(round(max(0.0, v) * 10.0))
    return str(n // 10) + "." + str(n % 10)


def ctext(s, y, col, small=False):
    cw = 4 if small else 7
    x = int(160 - len(s) * cw // 2)
    text(s, x + 1, int(y) + 1, 0x090c18, small=small)
    text(s, x, int(y), col, small=small)


def banner(s, y, col):
    w = len(s) * 7 + 20
    bx = int(160 - w // 2)
    by = int(y) - 4
    rect(bx, by, w, 20, 0xd010182b)
    rect(bx, by + 18, w, 2, col)
    ctext(s, y, col)


def _init():
    g.state = "title"
    g.best_score = getattr(g, "best_score", 0)
    g.score = 0
    g.won = False
    g.fail_reason = ""
    g.timer = 0.0
    g.over_t = 0.0
    g.verb_t = 0.0
    g.submitted = False
    if challenge_mode():
        setup_world(True)
        g.state = "verb"
        g.verb_t = 0.0
    else:
        setup_world(False)


def setup_world(use_challenge_seed):
    if use_challenge_seed and challenge_mode():
        seed_rnd(challenge_seed())

    g.time_left = TIME_LIMIT
    g.milk = 100.0
    g.hops = 0
    g.crater_hits = 0

    # Kangaroo state
    g.kx = 0.0
    g.ky = 0.0
    g.kz = 0.0
    g.yaw = 0.0
    g.charging = False
    g.charge = 0.0
    g.charge_tick = 0.0

    # Jump arc state
    g.air_t = 0.0
    g.air_dur = 2.0
    g.jump_charge = 0.0
    g.j_sx = 0.0
    g.j_sz = 0.0
    g.j_ex = 0.0
    g.j_ez = 0.0
    g.j_peak = 4.0

    # Crate balance & liquid slosh state
    g.tx = 0.0
    g.ty = 0.0
    g.vtx = 0.0
    g.vty = 0.0
    g.slx = 0.0
    g.sly = 0.0
    g.vslx = 0.0
    g.vsly = 0.0
    g.spill_lvl = 0.0
    g.rattle = 0.0
    g.gust_x = 0.0
    g.gust_y = 0.0
    g.gust_t = 0.0
    g.spilling = False
    g.spill_snd_t = 0.0
    g.drops = []       # [x, y, z, vx, vy, vz, life, size]
    g.dust = []        # landing puffs

    # Camera & feedback
    g.cam_pos = [0.0, 5.2, 9.5]
    g.cam_tgt = [0.0, 1.4, -4.0]
    g.cam_fov = 60.0
    g.shake = 0.0
    g.toast = ""
    g.toast_t = 0.0
    g.toast_col = 0xffffff
    g.land_bounce = 0.0

    # Moon House location (wider lateral offset so aiming matters)
    g.house_x = (rnd(1.0) - 0.5) * 26.0
    g.house_z = HOUSE_Z
    g.pad_x = g.house_x
    g.pad_z = g.house_z + 5.2

    # Generate dense crater field between start (0,0) and house
    g.craters = []
    zones = [
        (-10.0, -18.0), (-18.0, -27.0), (-27.0, -36.0),
        (-36.0, -45.0), (-45.0, -54.0), (-54.0, -64.0),
        (-64.0, -73.0),
    ]
    for z_hi, z_lo in zones:
        for side in range(3):
            for _ in range(14):
                if side == 0:
                    cx = -24.0 + rnd(18.0)
                elif side == 1:
                    cx = -8.0 + rnd(16.0)
                else:
                    cx = 6.0 + rnd(18.0)
                cz = z_lo + rnd(z_hi - z_lo)
                cr = 3.0 + rnd(3.5)
                # Keep start and delivery pad clear
                if math.sqrt(cx * cx + cz * cz) < cr + 4.8:
                    continue
                if math.sqrt((cx - g.pad_x) ** 2 + (cz - g.pad_z) ** 2) < cr + PAD_RADIUS + 1.8:
                    continue
                ok = True
                for ox, oz, orad in g.craters:
                    if math.sqrt((cx - ox) ** 2 + (cz - oz) ** 2) < cr + orad + 1.0:
                        ok = False
                        break
                if ok:
                    g.craters.append((cx, cz, cr))
                    break

    # Decorative lunar rocks and background stars
    g.rocks = []
    for _ in range(34):
        rx = (rnd(1.0) - 0.5) * 76.0
        rz = 6.0 - rnd(104.0)
        if math.sqrt(rx * rx + rz * rz) < 5.5:
            continue
        if math.sqrt((rx - g.pad_x) ** 2 + (rz - g.pad_z) ** 2) < 7.5:
            continue
        g.rocks.append((rx, rz, 0.35 + rnd(0.95), rnd(360.0)))

    g.stars = []
    for _ in range(55):
        ang = rnd(6.283)
        dist = 90.0 + rnd(40.0)
        sy = 16.0 + rnd(58.0)
        sx = math.sin(ang) * dist
        sz = -35.0 - abs(math.cos(ang) * dist)
        g.stars.append((sx, sy, sz, 0.25 + rnd(0.35), rnd(6.283)))


def show_toast(msg, col=0xffe066, dur=1.5):
    g.toast = msg
    g.toast_col = col
    g.toast_t = dur


def fwd_vec(yaw):
    r = math.radians(yaw)
    return (math.sin(r), -math.cos(r))


def right_vec(yaw):
    r = math.radians(yaw)
    return (math.cos(r), math.sin(r))


def jump_params(ch):
    # Short jump ~2.1s tense balance, max jump ~10s extreme slosh gauntlet!
    c = clamp(ch, 0.0, 1.0)
    dur = 2.1 + c * 7.9
    dist = 10.5 + c * 36.5
    peak = 3.8 + c * 16.2
    return (dur, dist, peak)


def in_crater(x, z):
    for cx, cz, cr in g.craters:
        dx = x - cx
        dz = z - cz
        if dx * dx + dz * dz < (cr - 0.35) ** 2:
            return (cx, cz, cr)
    return None


def on_delivery_pad(x, z):
    dx = x - g.pad_x
    dz = z - g.pad_z
    return (dx * dx + dz * dz) <= PAD_RADIUS * PAD_RADIUS


def launch_jump():
    dur, dist, peak = jump_params(g.charge)
    fx, fz = fwd_vec(g.yaw)
    g.jump_charge = g.charge
    g.air_dur = dur
    g.air_t = 0.0
    g.j_sx = g.kx
    g.j_sz = g.kz
    g.j_ex = clamp(g.kx + fx * dist, -34.0, 34.0)
    g.j_ez = clamp(g.kz + fz * dist, g.house_z + 1.0, 10.0)
    g.j_peak = peak
    g.charging = False
    g.charge = 0.0
    g.hops += 1

    # Initial takeoff jolt scales sharply with jump power
    jolt = 0.22 + g.jump_charge * 0.42
    ang = rnd(6.283)
    g.tx = math.cos(ang) * jolt * 0.65
    g.ty = math.sin(ang) * jolt * 0.65
    g.vtx = math.cos(ang) * jolt * 1.55
    g.vty = math.sin(ang) * jolt * 1.55
    # Liquid sloshes sharply on takeoff acceleration!
    g.slx = g.tx * 0.75
    g.sly = g.ty * 0.75
    g.vslx = g.vtx * 1.25
    g.vsly = g.vty * 1.25
    g.spill_lvl = 0.0
    g.rattle = 0.35 + g.jump_charge * 0.35
    g.gust_t = 0.28
    g.gust_x = 0.0
    g.gust_y = 0.0
    g.spilling = False

    # Launch moon dust
    for _ in range(10):
        a = rnd(6.283)
        sp = 1.5 + rnd(3.0)
        g.dust.append([g.kx, 0.2, g.kz, math.cos(a) * sp, 1.0 + rnd(2.2), math.sin(a) * sp, 0.45 + rnd(0.35)])

    g.state = "air"
    sfx("jump", 0.75 + 0.25 * g.jump_charge)
    if g.jump_charge > 0.72:
        show_toast("MEGA MOON LEAP! HANG ON!", 0xff6b57, 1.4)
    elif g.jump_charge < 0.25:
        show_toast("SHORT HOP! KEEP STEADY!", 0x80e5ff, 1.0)


def finish_run(won, reason=""):
    g.won = won
    g.fail_reason = reason
    g.state = "over"
    g.over_t = 0.0
    if won:
        g.score = int(clamp(round(g.milk * g.time_left), 1, 6000))
        if g.score > g.best_score:
            g.best_score = g.score
        sfx("deliver")
        show_toast("MILK DELIVERED!", 0x6bff8c, 3.0)
    else:
        g.score = 0
        sfx("fail")
        show_toast(reason, 0xff5a5a, 3.0)

    if challenge_mode() and not g.submitted:
        g.submitted = True
        if won:
            detail = str(int(round(g.milk))) + "% " + fmt1(g.time_left) + "S"
        else:
            detail = "SPILLED" if g.milk <= 0.0 else "TIME UP"
        challenge_submit(g.score, fmt_detail(detail))


def update_particles(d):
    alive = []
    for p in g.drops:
        p[6] -= d
        if p[6] > 0.0:
            p[0] += p[3] * d
            p[1] += p[4] * d
            p[2] += p[5] * d
            p[4] -= 6.8 * d
            alive.append(p)
    g.drops = alive

    alive_d = []
    for p in g.dust:
        p[6] -= d
        if p[6] > 0.0:
            p[0] += p[3] * d
            p[1] = max(0.05, p[1] + p[4] * d)
            p[2] += p[5] * d
            p[4] -= 4.5 * d
            alive_d.append(p)
    g.dust = alive_d


def update_ground(d):
    turn = (1.0 if btn(1) else 0.0) - (1.0 if btn(0) else 0.0)
    turn_spd = 75.0 if g.charging else 115.0
    g.yaw = (g.yaw + turn * turn_spd * d) % 360.0

    if btn(4):
        if not g.charging:
            g.charging = True
            g.charge = 0.02
            g.charge_tick = 0.0
            sfx("charge", 0.45)
        else:
            g.charge = min(1.0, g.charge + d * 0.90)
            g.charge_tick += d
            if g.charge_tick >= 0.18 and g.charge < 0.99:
                g.charge_tick = 0.0
                sfx("charge", 0.3 + 0.35 * g.charge)
    elif g.charging:
        launch_jump()


def spawn_spill_drops(spill_lvl):
    fx, fz = fwd_vec(g.yaw)
    rx, rz = right_vec(g.yaw)
    sc = 1.38
    crate_cx = g.kx + fx * 0.88
    crate_cy = g.ky + 1.18
    crate_cz = g.kz + fz * 0.88
    roll_r = math.radians(g.tx * 42.0)
    pitch_r = math.radians(-g.ty * 38.0)
    cr_a, sr_a = math.cos(roll_r), math.sin(roll_r)
    cp_a, sp_a = math.cos(pitch_r), math.sin(pitch_r)
    n_spawn = 3 if spill_lvl > HEAVY_TILT else 1
    px_dir = g.tx * 0.65 + g.slx * 0.55
    pf_dir = g.ty * 0.65 + g.sly * 0.55
    spd = 1.6 + spill_lvl * 2.2
    for _ in range(n_spawn):
        jx, jf = JUG_OFFSETS[int(rnd(len(JUG_OFFSETS)))]
        lx, ly, lf = jx * sc, 0.44 * sc, jf * sc
        x1 = lx * cr_a + ly * sr_a
        y1 = -lx * sr_a + ly * cr_a
        y2 = y1 * cp_a - lf * sp_a
        f2 = y1 * sp_a + lf * cp_a
        wx = crate_cx + x1 * rx + f2 * fx
        wy = crate_cy + y2
        wz = crate_cz + x1 * rz + f2 * fz
        vx = (rx * px_dir + fx * pf_dir) * spd + (rnd(1.0) - 0.5) * 0.7
        vy = 0.35 + rnd(0.95) - spill_lvl * 0.4
        vz = (rz * px_dir + fz * pf_dir) * spd + (rnd(1.0) - 0.5) * 0.7
        dsz = 0.042 + rnd(0.034) * (1.20 if spill_lvl > HEAVY_TILT else 0.85)
        g.drops.append([wx, wy, wz, vx, vy, vz, 0.45 + rnd(0.32), dsz])


def handle_touchdown(spill_lvl):
    g.ky = 0.0
    g.land_bounce = 1.0
    g.spilling = False
    for _ in range(14):
        a = rnd(6.283)
        sp = 1.8 + rnd(3.4)
        g.dust.append([g.kx, 0.15, g.kz, math.cos(a) * sp, 0.9 + rnd(1.8), math.sin(a) * sp, 0.5 + rnd(0.3)])

    if on_delivery_pad(g.kx, g.kz):
        finish_run(True)
        return

    hit = in_crater(g.kx, g.kz)
    if hit is not None:
        g.crater_hits += 1
        g.milk = max(0.0, g.milk - 25.0)
        g.shake = 0.85
        sfx("crater")
        show_toast("CRATER CRASH! -25% MILK!", 0xff4c4c, 1.7)
        cx, cz, cr = hit
        dx = g.kx - cx
        dz = g.kz - cz
        dl = math.sqrt(dx * dx + dz * dz) + 0.001
        g.kx = cx + dx / dl * (cr * 0.62)
        g.kz = cz + dz / dl * (cr * 0.62)
        if g.milk <= 0.0:
            g.milk = 0.0
            finish_run(False, "CRATER SMASHED THE MILK!")
            return
    else:
        if spill_lvl > 0.52:
            loss = 14.0 + int((spill_lvl - 0.52) * 18.0)
            g.milk = max(0.0, g.milk - loss)
            g.shake = 0.50
            sfx("spill", 0.8)
            show_toast("ROUGH LANDING! -" + str(int(loss)) + "% MILK!", 0xff6b57, 1.4)
            if g.milk <= 0.0:
                g.milk = 0.0
                finish_run(False, "ROUGH LANDING SPILLED ALL!")
                return
        elif spill_lvl > 0.32:
            g.milk = max(0.0, g.milk - 6.0)
            g.shake = 0.24
            sfx("spill", 0.45)
            show_toast("SLOPPY LANDING! -6% MILK", 0xffd040, 1.1)
            if g.milk <= 0.0:
                g.milk = 0.0
                finish_run(False, "SLOPPY LANDING SPILLED ALL!")
                return
        else:
            sfx("land")
            show_toast("CLEAN LUNAR LANDING!", 0x6bff8c, 1.0)

    g.tx = 0.0
    g.ty = 0.0
    g.vtx = 0.0
    g.vty = 0.0
    g.slx = 0.0
    g.sly = 0.0
    g.vslx = 0.0
    g.vsly = 0.0
    g.spill_lvl = 0.0
    g.rattle = 0.0
    g.state = "ground"


def update_air(d):
    g.air_t += d
    u = clamp(g.air_t / g.air_dur, 0.0, 1.0)
    g.kx = lerp(g.j_sx, g.j_ex, u)
    g.kz = lerp(g.j_sz, g.j_ez, u)
    g.ky = 4.0 * g.j_peak * u * (1.0 - u)

    c = g.jump_charge

    # Sharp lunar turbulence / solar wind gusts
    g.gust_t -= d
    if g.gust_t <= 0.0:
        g.gust_t = lerp(0.78, 0.32, c) + rnd(0.26)
        ang = rnd(6.283)
        mag = (0.95 + c * 3.15) * (0.80 + rnd(0.55))
        g.gust_x = math.cos(ang) * mag
        g.gust_y = math.sin(ang) * mag
        if rnd(1.0) < (0.28 + c * 0.35):
            kick = 0.35 + c * 0.65
            g.vtx += math.cos(ang) * kick
            g.vty += math.sin(ang) * kick
            g.vslx += math.cos(ang) * kick * 1.4
            g.vsly += math.sin(ang) * kick * 1.4

    # Compound multi-frequency lunar wobble
    wob_x = (
        math.sin(g.timer * (3.3 + c * 2.6)) * (0.42 + c * 1.35)
        + math.cos(g.timer * (5.9 + c * 3.1) + 0.7) * (0.18 + c * 0.55)
    )
    wob_y = (
        math.cos(g.timer * (2.8 + c * 2.9) + 1.1) * (0.42 + c * 1.35)
        + math.sin(g.timer * (5.3 + c * 2.7) + 2.1) * (0.18 + c * 0.55)
    )

    ix = (1.0 if btn(1) else 0.0) - (1.0 if btn(0) else 0.0)
    iy = (1.0 if btn(3) else 0.0) - (1.0 if btn(2) else 0.0)
    ctrl = 4.6 + c * 2.25
    instab = 1.25 + c * 2.10
    slosh_pull = 1.15 + c * 1.35

    ax = ix * ctrl + g.gust_x + wob_x + g.tx * instab + g.slx * slosh_pull
    ay = iy * ctrl + g.gust_y + wob_y + g.ty * instab + g.sly * slosh_pull

    damp = max(0.0, 1.0 - (1.65 - c * 0.45) * d)
    g.vtx = (g.vtx + ax * d) * damp
    g.vty = (g.vty + ay * d) * damp
    g.tx += g.vtx * d
    g.ty += g.vty * d

    tilt_mag = math.sqrt(g.tx * g.tx + g.ty * g.ty)
    if tilt_mag > 1.0:
        g.tx /= tilt_mag
        g.ty /= tilt_mag
        g.vslx += g.vtx * 0.65
        g.vsly += g.vty * 0.65
        g.vtx *= -0.18
        g.vty *= -0.18
        tilt_mag = 1.0

    # Coupled liquid slosh oscillator inside the glass bottles
    sl_spring = 14.0 + c * 4.0
    sl_damp = max(0.0, 1.0 - (2.4 - c * 0.45) * d)
    g.vslx = (g.vslx + ((g.tx * 1.25 - g.slx) * sl_spring - ax * 0.42) * d) * sl_damp
    g.vsly = (g.vsly + ((g.ty * 1.25 - g.sly) * sl_spring - ay * 0.42) * d) * sl_damp
    g.slx = clamp(g.slx + g.vslx * d, -1.35, 1.35)
    g.sly = clamp(g.sly + g.vsly * d, -1.35, 1.35)
    slosh_mag = math.sqrt(g.slx * g.slx + g.sly * g.sly)

    spill_lvl = max(tilt_mag, slosh_mag * 0.88)
    g.spill_lvl = spill_lvl

    vel_mag = math.sqrt(g.vtx * g.vtx + g.vty * g.vty)
    g.rattle = lerp(g.rattle, clamp((spill_lvl - 0.14) * 1.45 + vel_mag * 0.22, 0.08, 1.0), min(1.0, d * 12.0))

    g.spilling = spill_lvl > SAFE_TILT
    if g.spilling:
        if spill_lvl > HEAVY_TILT:
            rate = 18.0 + (spill_lvl - HEAVY_TILT) * 52.0
            g.shake = max(g.shake, 0.22 + (spill_lvl - HEAVY_TILT) * 0.35)
        else:
            rate = 6.0 + (spill_lvl - SAFE_TILT) * 32.0
            g.shake = max(g.shake, 0.08)
        g.milk = max(0.0, g.milk - rate * d)
        g.spill_snd_t -= d
        if g.spill_snd_t <= 0.0:
            g.spill_snd_t = 0.18 if spill_lvl > HEAVY_TILT else 0.34
            sfx("spill", 0.62 if spill_lvl > HEAVY_TILT else 0.35)
            if spill_lvl > 0.56 and g.toast_t <= 0.0:
                show_toast(SPILL_QUIPS[int(rnd(len(SPILL_QUIPS)))], 0xff5a5a, 0.85)
        spawn_spill_drops(spill_lvl)
        if g.milk <= 0.0:
            g.milk = 0.0
            finish_run(False, "ALL MILK SPILLED!")
            return

    if u >= 1.0:
        handle_touchdown(spill_lvl)


def _update():
    d = min(0.05, dt())
    g.timer += d
    g.shake = max(0.0, g.shake - d * 2.8)
    g.land_bounce = max(0.0, g.land_bounce - d * 4.0)
    if g.toast_t > 0.0:
        g.toast_t = max(0.0, g.toast_t - d)

    update_particles(d)

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "ground"
        return

    if g.state == "title":
        if btnp(4):
            setup_world(True)
            g.state = "ground"
            sfx("jump", 0.6)
        return

    if g.state == "over":
        g.over_t += d
        if not challenge_mode() and g.over_t > 0.55 and (btnp(4) or keyp("space") or keyp("enter") or mouse_btnp(0)):
            setup_world(False)
            g.state = "ground"
            sfx("jump", 0.6)
        return

    g.time_left -= d
    if g.time_left <= 0.0:
        g.time_left = 0.0
        finish_run(False, "TIME UP! MILK SPOILED!")
        return

    if g.state == "ground":
        update_ground(d)
    elif g.state == "air":
        update_air(d)


# ============================================================================
# 3D DRAWING HELPERS
# ============================================================================

def draw_moon_world():
    # Deep starry lunar sky
    cls(0x090d1c)
    fog(0x090d1c, 68, 175)
    light(-0.35, -0.95, -0.45, 0.48)

    # Stars in the void
    now = t()
    for sx, sy, sz, sr, ph in g.stars:
        tw = 0.75 + 0.35 * math.sin(now * 2.5 + ph)
        col = 0xffffff if tw > 0.92 else 0xb8c8e8
        cube(sx, sy, sz, sr * tw, sr * tw, sr * tw, col)

    # Giant Earth hanging over the moon horizon
    ex, ey, ez = 26.0, 26.0, -112.0
    sphere(ex, ey, ez, 9.5, 0x2674d6)
    sphere(ex - 2.4, ey + 1.8, ez + 7.2, 3.6, 0x3da85c)
    sphere(ex + 3.1, ey - 1.2, ez + 6.9, 3.1, 0x45b064)
    sphere(ex + 0.4, ey + 4.4, ez + 7.0, 2.5, 0xeef6ff)
    sphere(ex - 3.6, ey - 3.2, ez + 7.1, 2.1, 0xe8f2ff)

    # Lunar ground plane
    plane(0.0, 0.0, -42.0, 120.0, 145.0, 0x9aa0ad, tex=True, uv=4)

    # Starting pad ring
    cyl(0.0, 0.04, 0.0, 2.6, 0.10, 0x626c7d)
    cyl(0.0, 0.10, 0.0, 2.0, 0.08, 0x8692a6)

    # Craters (dark sunken pit + ring of raised rocky rim blocks)
    for cx, cz, cr in g.craters:
        cyl(cx, 0.04, cz, cr, 0.08, 0x4a4f5c)
        cyl(cx, 0.09, cz, cr * 0.74, 0.06, 0x2b2f3a)
        segs = 10
        for i in range(segs):
            a = i * (6.283 / segs)
            rx = cx + math.cos(a) * cr
            rz = cz + math.sin(a) * cr
            cube(rx, 0.24, rz, cr * 0.44, 0.48, 0.55, 0xb8becb, ry=math.degrees(a))

    # Moon rocks
    for rx, rz, rs, rrot in g.rocks:
        cube(rx, rs * 0.4, rz, rs * 1.15, rs * 0.8, rs * 0.95, 0x7c8290, ry=rrot)

    # Moon House & Delivery Landing Pad
    draw_moon_house()


def draw_moon_house():
    hx = g.house_x
    hz = g.house_z
    px = g.pad_x
    pz = g.pad_z
    pulse = 0.5 + 0.5 * math.sin(t() * 5.0)

    # Glowing lunar delivery landing pad
    cyl(px, 0.02, pz, PAD_RADIUS, 0.12, 0x243a4d)
    cyl(px, 0.10, pz, PAD_RADIUS - 0.8, 0.08, 0x2ed47a if pulse > 0.5 else 0x22a862)
    cyl(px, 0.14, pz, PAD_RADIUS - 2.0, 0.06, 0x1b2b3a)
    # Giant "M" / milk target center
    cube(px, 0.18, pz, 2.4, 0.06, 2.4, 0xf8fbff)
    # 4 corner beacon posts
    for bx in (-PAD_RADIUS + 0.8, PAD_RADIUS - 0.8):
        for bz in (-PAD_RADIUS + 0.8, PAD_RADIUS - 0.8):
            cyl(px + bx, 0.0, pz + bz, 0.14, 1.3, 0x5c6b7e)
            bcol = 0x5eff9a if pulse > 0.4 else 0xffd040
            sphere(px + bx, 1.45, pz + bz, 0.28, bcol)

    # Cozy Moon House behind the pad
    # Foundation & walls
    cube(hx, 2.3, hz - 2.5, 9.0, 4.6, 7.0, 0xf2e7d5)
    # Red pitched roof (stacked tiers)
    cube(hx, 5.0, hz - 2.5, 9.8, 0.9, 7.8, 0xc83e3e)
    cube(hx, 5.8, hz - 2.5, 7.6, 0.9, 6.2, 0xd94848)
    cube(hx, 6.5, hz - 2.5, 4.8, 0.8, 4.4, 0xe85656)
    # Chimney
    cube(hx + 2.8, 6.6, hz - 3.8, 1.1, 2.4, 1.1, 0x8a4438)
    # Front door & porch
    cube(hx, 1.5, hz + 1.05, 1.8, 3.0, 0.25, 0x6b3f24)
    sphere(hx + 0.55, 1.45, hz + 1.22, 0.12, 0xffd24d)
    # Warm glowing windows
    cube(hx - 2.6, 2.3, hz + 1.05, 1.8, 1.5, 0.2, 0xffe875)
    cube(hx + 2.6, 2.3, hz + 1.05, 1.8, 1.5, 0.2, 0xffe875)
    # Giant rooftop MILK JUG beacon so player can spot house from across the moon!
    cyl(hx, 6.9, hz - 2.5, 1.15, 2.4, 0xffffff)
    cyl(hx, 9.3, hz - 2.5, 0.52, 0.65, 0xff3b3b)
    # Blue label stripe around giant milk jug
    cyl(hx, 7.55, hz - 2.5, 1.22, 0.85, 0x3b8cff)


def draw_bottle_spill_stream(xform, bx_l, base_y, bf_l, bw, bh, sc, b_rx, yaw, b_rz):
    dir_x = g.tx * 0.65 + g.slx * 0.55
    dir_f = g.ty * 0.65 + g.sly * 0.55
    d_len = math.sqrt(dir_x * dir_x + dir_f * dir_f) + 0.001
    nx_d = dir_x / d_len
    nf_d = dir_f / d_len
    steps = 4 if g.spill_lvl > HEAVY_TILT else 2
    for s_i in range(steps):
        st = (s_i + 1) * 0.085 * sc
        drop_y = base_y + bh + 0.17 * sc - (s_i * s_i) * 0.032 * sc
        px_s, py_s, pz_s = xform(bx_l + nx_d * (bw * 0.25 + st), drop_y, bf_l + nf_d * (bw * 0.25 + st))
        sw = (0.068 - s_i * 0.008) * sc
        cube(px_s, py_s, pz_s, sw, sw * 1.35, sw, 0xffffff, rx=b_rx, ry=yaw, rz=b_rz)


def draw_close_bottle(xform, i, jx, jf, fill, sc, yaw, roll_deg, pitch_deg, now):
    rat = g.rattle
    if rat > 0.02:
        sh = rat * (0.038 if g.spilling else 0.018) * sc
        jit_x = math.sin(now * 44.0 + i * 2.3) * sh
        jit_y = abs(math.sin(now * 36.0 + i * 1.7)) * sh * 1.45
        jit_f = math.cos(now * 39.0 + i * 1.9) * sh * 0.65
        b_rx = pitch_deg + math.cos(now * 35.0 + i * 1.3) * rat * (9.0 if g.spilling else 4.0)
        b_rz = -roll_deg + math.sin(now * 41.0 + i * 2.9) * rat * (12.0 if g.spilling else 5.5)
    else:
        jit_x, jit_y, jit_f = 0.0, 0.0, 0.0
        b_rx, b_rz = pitch_deg, -roll_deg

    bw = 0.21 * sc
    bh = 0.44 * sc
    base_y = -0.17 * sc + jit_y
    bx_l = jx * sc + jit_x
    bf_l = jf * sc + jit_f

    # Empty glass upper shell + icy-blue highlight edges
    gx, gy, gz = xform(bx_l, base_y + bh * 0.5, bf_l)
    cube(gx, gy, gz, bw * 0.88, bh, bw * 0.88, 0x3b5370, rx=b_rx, ry=yaw, rz=b_rz)
    for edge_x in (-bw * 0.44, bw * 0.44):
        ex, ey, ez = xform(bx_l + edge_x, base_y + bh * 0.5, bf_l)
        cube(ex, ey, ez, 0.022 * sc, bh * 0.96, bw * 0.22, 0x9ec6eb, rx=b_rx, ry=yaw, rz=b_rz)

    # Sloshing white milk liquid column inside glass bottle
    if fill > 0.03:
        sl_x = clamp(g.slx * 0.85 + g.tx * 0.35, -1.2, 1.2)
        sl_y = clamp(g.sly * 0.85 + g.ty * 0.35, -1.2, 1.2)
        mh = bh * (0.14 + 0.80 * fill)
        mx, my, mz = xform(bx_l + sl_x * 0.015 * sc, base_y + mh * 0.5, bf_l + sl_y * 0.012 * sc)
        cube(mx, my, mz, bw * 0.94, mh, bw * 0.94, 0xf8fbff, rx=b_rx, ry=yaw, rz=b_rz)

        # Tilted sloshing surface crest
        sl_roll = clamp(roll_deg + g.slx * 36.0, -68.0, 68.0)
        sl_pitch = clamp(pitch_deg - g.sly * 32.0, -64.0, 64.0)
        wy_l = base_y + mh + math.sin(now * 16.0 + i * 1.4) * 0.012 * sc
        wx, wy, wz = xform(bx_l + sl_x * 0.025 * sc, wy_l, bf_l + sl_y * 0.020 * sc)
        cube(wx, wy, wz, bw * 0.98, 0.055 * sc, bw * 0.98, 0xffffff, rx=sl_pitch, ry=yaw, rz=-sl_roll)

        if fill > 0.22:
            lx_p, ly_p, lz_p = xform(bx_l, base_y + bh * 0.38, bf_l)
            cube(lx_p, ly_p, lz_p, bw * 0.99, 0.065 * sc, bw * 0.99, 0x2f82ff, rx=b_rx, ry=yaw, rz=b_rz)

    # Tapered glass shoulder & neck
    sx, sy, sz = xform(bx_l, base_y + bh + 0.045 * sc, bf_l)
    cube(sx, sy, sz, bw * 0.66, 0.09 * sc, bw * 0.66, 0x8db6db if fill <= 0.03 else 0xdce9f7, rx=b_rx, ry=yaw, rz=b_rz)
    nx, ny, nz = xform(bx_l, base_y + bh + 0.13 * sc, bf_l)
    cube(nx, ny, nz, bw * 0.42, 0.11 * sc, bw * 0.42, 0x6e92b5 if fill <= 0.03 else 0xf2f7ff, rx=b_rx, ry=yaw, rz=b_rz)

    # Rattling / popping red cap
    cap_pop = 0.0
    cap_sh = 0.0
    cap_t = 0.0
    if g.spilling and fill > 0.04:
        cap_pop = (0.04 + 0.05 * abs(math.sin(now * 26.0 + i * 1.9))) * sc
        cap_sh = (0.045 if (g.tx + g.slx) >= 0.0 else -0.045) * sc
        cap_t = 28.0 if (g.tx + g.slx) >= 0.0 else -28.0
    cx_p, cy_p, cz_p = xform(bx_l + cap_sh, base_y + bh + 0.20 * sc + cap_pop, bf_l)
    cube(cx_p, cy_p, cz_p, bw * 0.48, 0.055 * sc, bw * 0.48, 0xff3838 if fill > 0.04 else 0x7a3438, rx=b_rx, ry=yaw, rz=b_rz + cap_t)

    if g.spilling and fill > 0.05:
        draw_bottle_spill_stream(xform, bx_l, base_y, bf_l, bw, bh, sc, b_rx, yaw, b_rz)


def draw_milk_crate(cx, cy, cz, yaw, tx, ty, close_mode=False):
    fx, fz = fwd_vec(yaw)
    rx, rz = right_vec(yaw)
    now = t()

    roll_deg = tx * 42.0
    pitch_deg = -ty * 38.0
    rr = math.radians(roll_deg)
    pr = math.radians(pitch_deg)
    cr, sr = math.cos(rr), math.sin(rr)
    cp, sp = math.cos(pr), math.sin(pr)

    def xform(lx, ly, lf):
        x1 = lx * cr + ly * sr
        y1 = -lx * sr + ly * cr
        y2 = y1 * cp - lf * sp
        f2 = y1 * sp + lf * cp
        return (cx + x1 * rx + f2 * fx, cy + y2, cz + x1 * rz + f2 * fz)

    sc = 1.38 if close_mode else 0.92
    crate_col = 0xd9483b if (g.spilling and int(now * 16) % 2 == 0) else 0xb87b3d
    rail_col = 0xe85a4a if (g.spilling and int(now * 16) % 2 == 0) else 0x9c642d

    # Crate floor
    bx, by, bz = xform(0.0, -0.22 * sc, 0.0)
    cube(bx, by, bz, 1.12 * sc, 0.08 * sc, 0.74 * sc, crate_col, rx=pitch_deg, ry=yaw, rz=-roll_deg)

    if close_mode:
        # Open-frame side-profile crate so full glass bottles are crystal clear
        for sx in (-0.53 * sc, 0.53 * sc):
            for sf in (-0.34 * sc, 0.34 * sc):
                px, py, pz = xform(sx, 0.02 * sc, sf)
                cube(px, py, pz, 0.065 * sc, 0.48 * sc, 0.065 * sc, rail_col, rx=pitch_deg, ry=yaw, rz=-roll_deg)
        for sf in (-0.34 * sc, 0.34 * sc):
            for ry_h in (-0.12 * sc, 0.08 * sc):
                wx, wy, wz = xform(0.0, ry_h, sf)
                cube(wx, wy, wz, 1.12 * sc, 0.045 * sc, 0.045 * sc, crate_col, rx=pitch_deg, ry=yaw, rz=-roll_deg)
        for sx in (-0.53 * sc, 0.53 * sc):
            for ry_h in (-0.12 * sc, 0.14 * sc):
                wx, wy, wz = xform(sx, ry_h, 0.0)
                cube(wx, wy, wz, 0.055 * sc, 0.06 * sc, 0.72 * sc, rail_col, rx=pitch_deg, ry=yaw, rz=-roll_deg)
    else:
        for side_f in (-0.34 * sc, 0.34 * sc):
            wx, wy, wz = xform(0.0, 0.02 * sc, side_f)
            cube(wx, wy, wz, 1.10 * sc, 0.34 * sc, 0.07 * sc, crate_col, rx=pitch_deg, ry=yaw, rz=-roll_deg)
        for side_x in (-0.52 * sc, 0.52 * sc):
            wx, wy, wz = xform(side_x, 0.02 * sc, 0.0)
            cube(wx, wy, wz, 0.07 * sc, 0.34 * sc, 0.72 * sc, rail_col, rx=pitch_deg, ry=yaw, rz=-roll_deg)

    jugs_equiv = g.milk / (100.0 / 6.0)
    for i, off in enumerate(JUG_OFFSETS):
        jx, jf = off
        fill = clamp(jugs_equiv - i, 0.0, 1.0)
        if close_mode:
            draw_close_bottle(xform, i, jx, jf, fill, sc, yaw, roll_deg, pitch_deg, now)
        else:
            px, py, pz = xform(jx * sc, -0.14 * sc, jf * sc)
            if fill > 0.04:
                mh = (0.14 + 0.34 * fill) * sc
                cube(px, py + mh * 0.5, pz, 0.21 * sc, mh, 0.21 * sc, 0xf8fbff, rx=pitch_deg, ry=yaw, rz=-roll_deg)
                if fill > 0.35:
                    lx_p, ly_p, lz_p = xform(jx * sc, 0.05 * sc, jf * sc)
                    cube(lx_p, ly_p, lz_p, 0.22 * sc, 0.08 * sc, 0.22 * sc, 0x3b8cff, rx=pitch_deg, ry=yaw, rz=-roll_deg)
                cap_x, cap_y, cap_z = xform(jx * sc, 0.40 * sc, jf * sc)
                cube(cap_x, cap_y, cap_z, 0.12 * sc, 0.07 * sc, 0.12 * sc, 0xe83838, rx=pitch_deg, ry=yaw, rz=-roll_deg)
            else:
                cube(px, py + 0.16 * sc, pz, 0.19 * sc, 0.32 * sc, 0.19 * sc, 0x6c7585, rx=pitch_deg, ry=yaw, rz=-roll_deg)

    if close_mode:
        for side_x in (-0.62 * sc, 0.62 * sc):
            hx, hy, hz = xform(side_x, 0.06 * sc, -0.02 * sc)
            cube(hx, hy, hz, 0.16 * sc, 0.19 * sc, 0.30 * sc, 0xc98a4b, rx=pitch_deg, ry=yaw, rz=-roll_deg)
            fx_p, fy_p, fz_p = xform(side_x * 0.88, 0.17 * sc, -0.02 * sc)
            cube(fx_p, fy_p, fz_p, 0.12 * sc, 0.06 * sc, 0.22 * sc, 0x5c3a1e, rx=pitch_deg, ry=yaw, rz=-roll_deg)


def draw_kangaroo():
    fx, fz = fwd_vec(g.yaw)
    rx, rz = right_vec(g.yaw)

    def part(lr, lu, lf):
        return (
            g.kx + lr * rx + lf * fx,
            g.ky + lu,
            g.kz + lr * rz + lf * fz,
        )

    crouch = g.charge * 0.42 if g.charging else 0.0
    bounce = math.sin(g.land_bounce * 3.14159) * 0.22
    y_off = -crouch - bounce

    fur = 0xc98a4b
    belly = 0xe8c496
    dark = 0x5c3a1e

    # Shadow on lunar ground
    sh_r = clamp(0.95 - g.ky * 0.035, 0.3, 0.95)
    cyl(g.kx, 0.03, g.kz, sh_r, 0.02, 0x202432)

    # When mid-air zoomed into the close-up side-profile view of the milk bottles,
    # skip drawing the kangaroo's torso/head behind the crate so the view is 100% unobstructed!
    if g.state == "air":
        cx, cy, cz = part(0.0, 1.18 + y_off, 0.88)
        draw_milk_crate(cx, cy, cz, g.yaw, g.tx, g.ty, close_mode=True)
        return

    # Strong hind feet & thighs
    for sx in (-0.36, 0.36):
        x, y, z = part(sx, 0.14, 0.18)
        cube(x, y, z, 0.26, 0.18, 0.82, dark, ry=g.yaw)
        x, y, z = part(sx, 0.56 + y_off * 0.5, -0.05)
        cube(x, y, z, 0.34, 0.66 - crouch * 0.4, 0.44, fur, rx=-20.0 * g.charge, ry=g.yaw)

    # Thick kangaroo tail for lunar counterweight
    x, y, z = part(0.0, 0.44 + y_off * 0.6, -0.82)
    cube(x, y, z, 0.26, 0.24, 1.35, fur, rx=-22.0 + g.charge * 15.0, ry=g.yaw)
    x, y, z = part(0.0, 0.24 + y_off * 0.4, -1.55)
    cube(x, y, z, 0.18, 0.18, 0.72, dark, rx=-10.0, ry=g.yaw)

    # Torso & pouch
    x, y, z = part(0.0, 1.12 + y_off, 0.05)
    cube(x, y, z, 0.76, 1.05, 0.64, fur, rx=12.0 + g.charge * 18.0, ry=g.yaw)
    x, y, z = part(0.0, 0.98 + y_off, 0.34)
    cube(x, y, z, 0.56, 0.62, 0.24, belly, rx=12.0 + g.charge * 18.0, ry=g.yaw)

    # Head, snout, ears & space helmet visor!
    x, y, z = part(0.0, 1.88 + y_off, 0.22)
    cube(x, y, z, 0.48, 0.46, 0.56, fur, ry=g.yaw)
    x, y, z = part(0.0, 1.80 + y_off, 0.54)
    cube(x, y, z, 0.30, 0.24, 0.32, belly, ry=g.yaw)
    x, y, z = part(0.0, 1.86 + y_off, 0.70)
    cube(x, y, z, 0.12, 0.10, 0.08, 0x1a1412, ry=g.yaw)
    # Eyes
    for sx in (-0.16, 0.16):
        x, y, z = part(sx, 1.94 + y_off, 0.48)
        cube(x, y, z, 0.08, 0.09, 0.08, 0x111111, ry=g.yaw)
    # Long kangaroo ears
    ear_w = math.sin(t() * 6.0) * 6.0 if g.state == "air" else 0.0
    for sx in (-0.16, 0.16):
        x, y, z = part(sx, 2.34 + y_off, 0.12)
        cube(x, y, z, 0.12, 0.52, 0.14, fur, rx=-14.0 + ear_w, ry=g.yaw, rz=sx * 35.0)
    # Retro space collar ring
    x, y, z = part(0.0, 1.62 + y_off, 0.14)
    cyl(x, y, z, 0.34, 0.10, 0xd8e2f0)

    # Arms holding the milk crate in front!
    for sx in (-0.44, 0.44):
        x, y, z = part(sx, 1.24 + y_off, 0.48)
        cube(x, y, z, 0.16, 0.18, 0.62, fur, ry=g.yaw)

    # Milk crate in front of kangaroo
    cx, cy, cz = part(0.0, 1.18 + y_off, 0.88)
    draw_milk_crate(cx, cy, cz, g.yaw, g.tx, g.ty, close_mode=(g.state == "air"))


def draw_jump_preview():
    if g.state != "ground" or not g.charging:
        return
    dur, dist, peak = jump_params(g.charge)
    fx, fz = fwd_vec(g.yaw)
    ex = clamp(g.kx + fx * dist, -34.0, 34.0)
    ez = clamp(g.kz + fz * dist, g.house_z + 1.0, 10.0)

    # Dotted trajectory arc
    steps = 12
    for i in range(1, steps):
        u = i / float(steps)
        ax = lerp(g.kx, ex, u)
        az = lerp(g.kz, ez, u)
        ay = 0.6 + 4.0 * peak * u * (1.0 - u)
        col = 0xffe066 if g.charge > 0.7 else 0x8be9ff
        cube(ax, ay, az, 0.22, 0.22, 0.22, col)

    # Landing zone indicator ring
    if on_delivery_pad(ex, ez):
        rcol = 0x5eff9a
    elif in_crater(ex, ez) is not None:
        rcol = 0xff4c4c
    else:
        rcol = 0x8be9ff
    cyl(ex, 0.08, ez, 1.5, 0.08, rcol)
    cyl(ex, 0.12, ez, 0.9, 0.08, 0x090d1c)


def draw_particles():
    for p in g.drops:
        ds = p[7] if len(p) > 7 else 0.12
        cube(p[0], p[1], p[2], ds, ds * 1.15, ds, 0xffffff)
    for p in g.dust:
        s = 0.16 + p[6] * 0.35
        cube(p[0], p[1], p[2], s, s, s, 0xc4cad6)


def update_camera():
    d_cam = min(0.05, dt())
    fx, fz = fwd_vec(g.yaw)
    rx, rz = right_vec(g.yaw)
    shx = (rnd(1.0) - 0.5) * g.shake * 0.45
    shy = (rnd(1.0) - 0.5) * g.shake * 0.45

    if g.state == "title":
        ang = t() * 0.35
        cx = math.sin(ang) * 9.5
        cz = 6.5 + math.cos(ang) * 4.5
        cam(cx, 5.4, cz, 0.0, 1.4, -14.0, 58.0)
        return

    if g.state == "air":
        # CRISP ZOOMED-IN SIDE-PROFILE CLOSE-UP OF THE MILK BOTTLES!
        # Eye-level horizontal framing so all 6 shaking bottles, sloshing milk, and spill streams fit cleanly
        crate_x = g.kx + fx * 0.88
        crate_y = g.ky + 1.18
        crate_z = g.kz + fz * 0.88
        want_pos = [
            crate_x - fx * 2.75 + rx * 0.28,
            crate_y + 0.42,
            crate_z - fz * 2.75 + rz * 0.28,
        ]
        want_tgt = [
            crate_x + rx * 0.24,
            crate_y + 0.22,
            crate_z + rz * 0.24,
        ]
        want_fov = 44.0
        k = min(1.0, d_cam * 14.0)
    elif g.state == "over" and g.won:
        ang = g.over_t * 0.7
        want_pos = [g.pad_x + math.sin(ang) * 9.0, 4.8, g.pad_z + math.cos(ang) * 9.0]
        want_tgt = [g.pad_x, 2.2, g.pad_z - 2.0]
        want_fov = 58.0
        k = min(1.0, d_cam * 5.0)
    else:
        # Third-person kangaroo camera behind & slightly elevated to read craters ahead
        back = 7.4 + g.charge * 1.8
        up = 4.6 + g.charge * 0.9
        want_pos = [g.kx - fx * back, g.ky + up, g.kz - fz * back]
        want_tgt = [g.kx + fx * 7.5, g.ky + 1.2, g.kz + fz * 7.5]
        want_fov = 60.0 + g.charge * 4.0
        k = min(1.0, d_cam * 8.0)

    for i in range(3):
        g.cam_pos[i] += (want_pos[i] - g.cam_pos[i]) * k
        g.cam_tgt[i] += (want_tgt[i] - g.cam_tgt[i]) * k
    g.cam_fov += (want_fov - g.cam_fov) * k

    cam(
        g.cam_pos[0] + shx, g.cam_pos[1] + shy, g.cam_pos[2],
        g.cam_tgt[0], g.cam_tgt[1], g.cam_tgt[2],
        g.cam_fov,
    )


def draw_hud():
    if g.state == "verb":
        ui_verb_flash("DELIVER!", "HOP TO THE MOON HOUSE!", g.verb_t / 0.9)
        return

    if g.state == "title":
        banner("KANGAMILK DELIVERY", 36, 0xffe066)
        rect(24, 66, 272, 88, 0xb80e1628)
        rect(24, 66, 272, 2, 0xff5a5a)
        ctext("EXTREME LUNAR MILK RUN!", 74, 0xff7b6b)
        ctext("A/D: AIM   HOLD SPACE: CHARGE JUMP", 92, 0xffffff, small=True)
        ctext("MID-AIR: WASD / ARROWS TO BALANCE!", 104, 0xffe066, small=True)
        ctext("TIGHT BALANCE - WILD SLOSH - FAST SPILL!", 116, 0xffb84d, small=True)
        ctext("DODGE CRATERS! LAND LEVEL ON THE PAD!", 128, 0x6bff8c, small=True)
        if g.best_score > 0:
            ctext("BEST SCORE: " + str(g.best_score), 162, 0xffd040)
        if int(t() * 2.5) % 2 == 0:
            banner("PRESS SPACE TO HOP!", 188, 0x6bff8c)
        return

    # Top-left: MILK bar
    rect(4, 4, 118, 24, 0xc00d1424)
    mcol = 0x6bff8c if g.milk > 50 else (0xffd040 if g.milk > 25 else 0xff4c4c)
    text("MILK " + str(int(round(g.milk))) + "%", 8, 6, mcol, small=True)
    rect(8, 15, 110, 9, 0x222c42)
    mw = int(108 * clamp(g.milk / 100.0, 0.0, 1.0))
    if mw > 0:
        rect(9, 16, mw, 7, 0xf8fbff if not g.spilling else 0xff6b6b)

    # Top-center: Distance to Moon House
    dist_h = max(0, int(math.sqrt((g.kx - g.pad_x) ** 2 + (g.kz - g.pad_z) ** 2) - PAD_RADIUS))
    rect(126, 4, 72, 24, 0xc00d1424)
    text("HOUSE", 148, 6, 0x8be9ff, small=True)
    dstr = str(dist_h) + "M"
    text(dstr, int(162 - len(dstr) * 3.5), 14, 0xffffff)

    # Top-right: Time Left
    rect(202, 4, 114, 24, 0xc00d1424)
    tcol = 0xffffff if g.time_left > 12.0 else (0xff4c4c if int(t() * 6) % 2 == 0 else 0xffd040)
    tstr = "TIME " + fmt1(g.time_left) + "S"
    text(tstr, 208, 10, tcol)

    # Direction arrow toward Moon House (ground mode)
    if g.state == "ground":
        dx = g.pad_x - g.kx
        dz = g.pad_z - g.kz
        want_yaw = math.degrees(math.atan2(dx, -dz)) % 360.0
        diff = ((want_yaw - g.yaw + 540.0) % 360.0) - 180.0
        if abs(diff) > 14.0:
            dir_s = "HOUSE <<< TURN LEFT" if diff < 0 else "TURN RIGHT >>> HOUSE"
            rect(86, 32, 148, 12, 0xb010182a)
            ctext(dir_s, 35, 0xffe066, small=True)
        else:
            rect(114, 32, 92, 12, 0xb010281c)
            ctext("LINED UP! ^", 35, 0x6bff8c, small=True)

        # Jump Charge Meter at bottom
        if g.charging:
            dur, dist, _ = jump_params(g.charge)
            rect(56, 198, 208, 34, 0xd00d1424)
            text("JUMP POWER  (" + fmt1(dur) + "S BALANCE)", 68, 202, 0xffe066, small=True)
            rect(64, 212, 192, 12, 0x222c42)
            cw = int(190 * g.charge)
            ccol = 0x5eff9a if g.charge < 0.4 else (0xffd040 if g.charge < 0.78 else 0xff5a5a)
            if cw > 0:
                rect(65, 213, cw, 10, ccol)
            # Tick marks
            rect(128, 212, 1, 12, 0x0d1424)
            rect(192, 212, 1, 12, 0x0d1424)
        else:
            rect(44, 218, 232, 16, 0xb00d1424)
            ctext("A/D: TURN   HOLD SPACE: CHARGE JUMP", 223, 0xc8d8f0, small=True)

    # Mid-Air Crate Balance Bubble Reticle + Airtime Bar!
    if g.state == "air":
        # 2D Tilt & Slosh Level on right side
        bx, by, br = 272, 152, 34
        rect(bx - br - 6, by - br - 16, br * 2 + 12, br * 2 + 24, 0xc80d1424)
        text("SLOSH LEVEL", bx - 22, by - br - 12, 0x8be9ff, small=True)
        # Outer red danger box, mid yellow box (HEAVY_TILT), tight inner green safe zone (SAFE_TILT)
        rect(bx - br, by - br, br * 2, br * 2, 0x4a1d24)
        ym = int(br * HEAVY_TILT)
        rect(bx - ym, by - ym, ym * 2, ym * 2, 0x52481a)
        gm = int(br * SAFE_TILT)
        rect(bx - gm, by - gm, gm * 2, gm * 2, 0x1c4a2e)
        # Crosshairs
        rect(bx - br, by, br * 2, 1, 0x506080)
        rect(bx, by - br, 1, br * 2, 0x506080)
        # Gust direction pip on outer edge so skilled players can read & counter gusts
        gmag = math.sqrt(g.gust_x * g.gust_x + g.gust_y * g.gust_y)
        if gmag > 0.35:
            gx_p = int(bx + (g.gust_x / gmag) * (br - 1))
            gy_p = int(by + (g.gust_y / gmag) * (br - 1))
            rect(gx_p - 2, gy_p - 2, 5, 5, 0xffb84d)
        # Live liquid slosh indicator (cyan)
        sx = int(bx + clamp(g.slx, -1.0, 1.0) * (br - 4))
        sy = int(by + clamp(g.sly, -1.0, 1.0) * (br - 4))
        rect(sx - 3, sy - 3, 7, 7, 0x4de8ff)
        # Live crate tilt dot (white / flashing red when spilling)
        px = int(bx + g.tx * (br - 4))
        py = int(by + g.ty * (br - 4))
        dot_col = 0xff3b3b if g.spilling else 0xffffff
        rect(px - 4, py - 4, 9, 9, 0x090c18)
        rect(px - 3, py - 3, 7, 7, dot_col)

        # Bottom airtime & balance prompt
        rem_air = max(0.0, g.air_dur - g.air_t)
        u = clamp(g.air_t / g.air_dur, 0.0, 1.0)
        rect(14, 198, 204, 34, 0xc80d1424)
        ac = 0xff5a5a if g.spilling else 0xffe066
        if g.spill_lvl > HEAVY_TILT:
            lbl = "GUSHING MILK! COUNTER WASD!"
        elif g.spilling:
            lbl = "SPILLING! STEADY WASD!"
        else:
            lbl = "BALANCE CRATE! (WASD / ARROWS)"
        text(lbl, 22, 202, ac, small=True)
        rect(22, 213, 188, 10, 0x222c42)
        rect(23, 214, int(186 * u), 8, 0xff5a5a if g.spilling else 0x3b8cff)
        text("LAND IN " + fmt1(rem_air) + "S", 22, 225, 0xc8d8f0, small=True)

    # Toast banner
    if g.toast_t > 0.0 and g.state != "over":
        banner(g.toast, 52, g.toast_col)

    # Game Over / Victory Summary
    if g.state == "over":
        rect(30, 44, 260, 148, 0xe00c1324)
        rect(30, 44, 260, 3, 0x6bff8c if g.won else 0xff5a5a)
        if g.won:
            ctext("MOON MILK DELIVERED!", 54, 0x6bff8c)
            ctext("MILK LEFT: " + str(int(round(g.milk))) + "%", 80, 0xffffff)
            ctext("TIME LEFT: " + fmt1(g.time_left) + "S", 98, 0x8be9ff)
            ctext("HOPS: " + str(g.hops) + "  CRATERS: " + str(g.crater_hits), 116, 0xc8d8f0, small=True)
            ctext("SCORE: " + str(g.score), 134, 0xffe066)
        else:
            ctext("DELIVERY FAILED!", 54, 0xff5a5a)
            ctext(g.fail_reason, 84, 0xffd040)
            ctext("SCORE: 0", 116, 0xc8d8f0)
            ctext("TIP: SHORT HOPS ARE STEADIER!", 136, 0x8be9ff, small=True)

        if not challenge_mode() and int(t() * 2.5) % 2 == 0:
            ctext("PRESS SPACE TO PLAY AGAIN", 168, 0xffe066)


def _draw():
    draw_moon_world()
    update_camera()
    draw_jump_preview()
    draw_kangaroo()
    draw_particles()
    draw_hud()
