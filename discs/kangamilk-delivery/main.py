# KANGAMILK DELIVERY
# Lunar third-person kangaroo milk delivery!
#   Ground:  A/D (or Left/Right) to aim, HOLD SPACE to charge jump, RELEASE to leap!
#   Mid-Air: WASD / Arrows to keep the milk crate level!
# Short jumps = ~2s light balance. Max jumps = ~10s heavy sway!
# Reach the Moon House with milk left before time runs out.
# Score = Remaining Milk x Time Left.
import math

TIME_LIMIT = 55.0
HOUSE_Z = -70.0
PAD_RADIUS = 6.8
JUG_OFFSETS = [
    (-0.32, -0.18), (0.0, -0.18), (0.32, -0.18),
    (-0.32,  0.18), (0.0,  0.18), (0.32,  0.18),
]
SPILL_QUIPS = [
    "WATCH THE 2%!",
    "MOON MILK LEAKING!",
    "WHOA! DAIRY ALERT!",
    "KEEP IT LEVEL!",
    "NOT THE CALCIUM!",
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
    g.submitted = False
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

    # Crate balance state
    g.tx = 0.0
    g.ty = 0.0
    g.vtx = 0.0
    g.vty = 0.0
    g.gust_x = 0.0
    g.gust_y = 0.0
    g.gust_t = 0.0
    g.spilling = False
    g.spill_snd_t = 0.0
    g.drops = []       # [x, y, z, vx, vy, vz, life]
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

    # Moon House location (slight lateral offset so aiming matters)
    g.house_x = (rnd(1.0) - 0.5) * 18.0
    g.house_z = HOUSE_Z
    g.pad_x = g.house_x
    g.pad_z = g.house_z + 5.2

    # Generate craters between start (0,0) and house
    g.craters = []
    # Guarantee a lively field of 10 craters across the lunar plain
    zones = [
        (-13.0, -21.0), (-22.0, -31.0), (-31.0, -40.0),
        (-40.0, -49.0), (-49.0, -58.0),
    ]
    for z_hi, z_lo in zones:
        for side in range(2):
            for _ in range(12):
                cx = (-18.0 + rnd(16.0)) if side == 0 else (2.0 + rnd(16.0))
                if rnd(1.0) < 0.35:
                    cx = (rnd(1.0) - 0.5) * 14.0
                cz = z_lo + rnd(z_hi - z_lo)
                cr = 3.2 + rnd(3.2)
                # Keep start and delivery pad clear
                if math.sqrt(cx * cx + cz * cz) < cr + 5.0:
                    continue
                if math.sqrt((cx - g.pad_x) ** 2 + (cz - g.pad_z) ** 2) < cr + PAD_RADIUS + 2.0:
                    continue
                ok = True
                for ox, oz, orad in g.craters:
                    if math.sqrt((cx - ox) ** 2 + (cz - oz) ** 2) < cr + orad + 1.4:
                        ok = False
                        break
                if ok:
                    g.craters.append((cx, cz, cr))
                    break

    # Decorative lunar rocks and background stars
    g.rocks = []
    for _ in range(28):
        rx = (rnd(1.0) - 0.5) * 70.0
        rz = 6.0 - rnd(92.0)
        if math.sqrt(rx * rx + rz * rz) < 5.5:
            continue
        if math.sqrt((rx - g.pad_x) ** 2 + (rz - g.pad_z) ** 2) < 9.0:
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
    # Spec: short jump ~2s light balancing, max jump ~10s heavy sway correction
    c = clamp(ch, 0.0, 1.0)
    dur = 2.0 + c * 8.0
    dist = 11.0 + c * 33.0
    peak = 3.6 + c * 15.4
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

    # Initial takeoff jolt scales with jump power
    jolt = 0.10 + g.jump_charge * 0.28
    ang = rnd(6.283)
    g.tx = math.cos(ang) * jolt * 0.65
    g.ty = math.sin(ang) * jolt * 0.65
    g.vtx = math.cos(ang) * jolt * 1.1
    g.vty = math.sin(ang) * jolt * 1.1
    g.gust_t = 0.45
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
        show_toast("MEGA MOON LEAP! BALANCE!", 0xffb84d, 1.4)
    elif g.jump_charge < 0.25:
        show_toast("SHORT HOP! STEADY!", 0x80e5ff, 1.1)


def finish_run(won, reason=""):
    g.won = won
    g.fail_reason = reason
    g.state = "over"
    g.over_t = 0.0
    if won:
        g.score = max(1, int(round(g.milk * g.time_left)))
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
            detail = str(int(round(g.milk))) + "% MILK " + fmt1(g.time_left) + "S"
        else:
            detail = "SPILLED" if g.milk <= 0.0 else "TIME UP"
        challenge_submit(g.score, detail)


def update_particles(d):
    alive = []
    for p in g.drops:
        p[6] -= d
        if p[6] > 0.0:
            p[0] += p[3] * d
            p[1] += p[4] * d
            p[2] += p[5] * d
            p[4] -= 5.0 * d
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


def _update():
    d = min(0.05, dt())
    g.timer += d
    g.shake = max(0.0, g.shake - d * 2.8)
    g.land_bounce = max(0.0, g.land_bounce - d * 4.0)
    if g.toast_t > 0.0:
        g.toast_t = max(0.0, g.toast_t - d)

    update_particles(d)

    if g.state == "title":
        if btnp(4):
            setup_world(True)
            g.state = "ground"
            sfx("jump", 0.6)
        return

    if g.state == "over":
        g.over_t += d
        if not challenge_mode() and g.over_t > 0.6 and btnp(4):
            setup_world(False)
            g.state = "ground"
            sfx("jump", 0.6)
        return

    # Active run timer
    g.time_left -= d
    if g.time_left <= 0.0:
        g.time_left = 0.0
        finish_run(False, "TIME UP! MILK SPOILED!")
        return

    if g.state == "ground":
        # A/D or Left/Right to turn kangaroo
        turn = (1.0 if btn(1) else 0.0) - (1.0 if btn(0) else 0.0)
        turn_spd = 75.0 if g.charging else 115.0
        g.yaw = (g.yaw + turn * turn_spd * d) % 360.0

        # Tiny shuffle step if pressing W/S slightly? Keep spec clean: A/D turn, Space charge jump
        if btn(4):
            if not g.charging:
                g.charging = True
                g.charge = 0.02
                g.charge_tick = 0.0
                sfx("charge", 0.45)
            else:
                g.charge = min(1.0, g.charge + d * 0.72)
                g.charge_tick += d
                if g.charge_tick >= 0.22 and g.charge < 0.99:
                    g.charge_tick = 0.0
                    sfx("charge", 0.3 + 0.35 * g.charge)
        elif g.charging:
            launch_jump()

    elif g.state == "air":
        g.air_t += d
        u = clamp(g.air_t / g.air_dur, 0.0, 1.0)
        g.kx = lerp(g.j_sx, g.j_ex, u)
        g.kz = lerp(g.j_sz, g.j_ez, u)
        g.ky = 4.0 * g.j_peak * u * (1.0 - u)

        # Mid-air milk crate balance physics
        c = g.jump_charge
        # Gust / sway turbulence scales heavily with jump power
        g.gust_t -= d
        if g.gust_t <= 0.0:
            g.gust_t = lerp(1.15, 0.55, c) + rnd(0.45)
            ang = rnd(6.283)
            mag = (0.30 + c * 1.95) * (0.75 + rnd(0.5))
            g.gust_x = math.cos(ang) * mag
            g.gust_y = math.sin(ang) * mag

        # Continuous lunar wobble + top-heavy milk slosh
        wob_x = math.sin(g.timer * (2.6 + c * 2.2)) * (0.18 + c * 0.85)
        wob_y = math.cos(g.timer * (2.1 + c * 2.5) + 1.1) * (0.18 + c * 0.85)

        # Player WASD / Arrow counter-tilt
        ix = (1.0 if btn(1) else 0.0) - (1.0 if btn(0) else 0.0)
        iy = (1.0 if btn(3) else 0.0) - (1.0 if btn(2) else 0.0)
        ctrl = 3.2 + c * 1.65

        # Top-heavy instability makes tilted milk want to lean further!
        instab = 0.55 + c * 1.35
        ax = ix * ctrl + g.gust_x + wob_x + g.tx * instab
        ay = iy * ctrl + g.gust_y + wob_y + g.ty * instab

        g.vtx += ax * d
        g.vty += ay * d
        # Gentle damping so control feels crisp and fair
        damp = max(0.0, 1.0 - (2.6 - c * 0.45) * d)
        g.vtx *= damp
        g.vty *= damp

        g.tx += g.vtx * d
        g.ty += g.vty * d
        tilt_mag = math.sqrt(g.tx * g.tx + g.ty * g.ty)
        if tilt_mag > 1.0:
            g.tx /= tilt_mag
            g.ty /= tilt_mag
            g.vtx *= 0.4
            g.vty *= 0.4
            tilt_mag = 1.0

        # Spill check
        g.spilling = tilt_mag > 0.44
        if g.spilling:
            if tilt_mag > 0.68:
                rate = 10.5 + (tilt_mag - 0.68) * 28.0
                g.shake = max(g.shake, 0.18)
            else:
                rate = (tilt_mag - 0.44) * 14.0
            g.milk = max(0.0, g.milk - rate * d)
            g.spill_snd_t -= d
            if g.spill_snd_t <= 0.0:
                g.spill_snd_t = 0.24 if tilt_mag > 0.68 else 0.42
                sfx("spill", 0.5 if tilt_mag > 0.68 else 0.28)
                if tilt_mag > 0.72 and g.toast_t <= 0.0:
                    show_toast(SPILL_QUIPS[int(rnd(len(SPILL_QUIPS)))], 0xff7070, 0.9)
            # Spawn white milk droplets flying off tilted side
            if rnd(1.0) < (0.85 if tilt_mag > 0.68 else 0.35):
                fx, fz = fwd_vec(g.yaw)
                rx, rz = right_vec(g.yaw)
                cx = g.kx + fx * 0.72 + rx * (g.tx * 0.45)
                cy = g.ky + 1.28
                cz = g.kz + fz * 0.72 + rz * (g.tx * 0.45)
                g.drops.append([
                    cx, cy, cz,
                    rx * g.tx * 2.5 + (rnd(1.0) - 0.5) * 1.2,
                    0.8 + rnd(1.4),
                    rz * g.tx * 2.5 + (rnd(1.0) - 0.5) * 1.2,
                    0.55 + rnd(0.35),
                ])

            if g.milk <= 0.0:
                g.milk = 0.0
                finish_run(False, "ALL MILK SPILLED!")
                return

        # Touchdown!
        if u >= 1.0:
            g.ky = 0.0
            g.land_bounce = 1.0
            g.spilling = False
            for _ in range(12):
                a = rnd(6.283)
                sp = 1.8 + rnd(3.2)
                g.dust.append([g.kx, 0.15, g.kz, math.cos(a) * sp, 0.9 + rnd(1.8), math.sin(a) * sp, 0.5 + rnd(0.3)])

            if on_delivery_pad(g.kx, g.kz):
                finish_run(True)
                return

            hit = in_crater(g.kx, g.kz)
            if hit is not None:
                g.crater_hits += 1
                loss = 12.0
                g.milk = max(0.0, g.milk - loss)
                g.shake = 0.65
                sfx("crater")
                show_toast("CRATER BUMP! -12% MILK!", 0xff6b57, 1.6)
                # Nudge out toward crater rim slightly so you can see clearly
                cx, cz, cr = hit
                dx = g.kx - cx
                dz = g.kz - cz
                dl = math.sqrt(dx * dx + dz * dz) + 0.001
                g.kx = cx + dx / dl * (cr * 0.55)
                g.kz = cz + dz / dl * (cr * 0.55)
                if g.milk <= 0.0:
                    g.milk = 0.0
                    finish_run(False, "CRATER SMASHED THE MILK!")
                    return
            else:
                # Hard tilt landing penalty if wildly tilted at touchdown
                if tilt_mag > 0.72:
                    g.milk = max(0.0, g.milk - 6.0)
                    g.shake = 0.35
                    sfx("spill", 0.7)
                    show_toast("ROUGH LANDING! -6% MILK", 0xffb84d, 1.3)
                    if g.milk <= 0.0:
                        g.milk = 0.0
                        finish_run(False, "ROUGH LANDING SPILLED ALL!")
                        return
                else:
                    sfx("land")
                    show_toast("NICE LUNAR HOP!", 0x80ffb0, 1.0)

            g.tx = 0.0
            g.ty = 0.0
            g.vtx = 0.0
            g.vty = 0.0
            g.state = "ground"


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
    plane(0.0, 0.0, -35.0, 110.0, 130.0, 0x9aa0ad, tex=True, uv=4)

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


def draw_milk_crate(cx, cy, cz, yaw, tx, ty, close_mode=False):
    # Draw wooden crate + 6 milk jugs tilted in 3D by (tx, ty)
    fx, fz = fwd_vec(yaw)
    rx, rz = right_vec(yaw)

    roll_deg = tx * 38.0
    pitch_deg = -ty * 34.0
    rr = math.radians(roll_deg)
    pr = math.radians(pitch_deg)
    cr, sr = math.cos(rr), math.sin(rr)
    cp, sp = math.cos(pr), math.sin(pr)

    def xform(lx, ly, lf):
        # Apply roll around forward axis, then pitch around right axis
        x1 = lx * cr - ly * sr
        y1 = lx * sr + ly * cr
        y2 = y1 * cp - lf * sp
        f2 = y1 * sp + lf * cp
        wx = cx + x1 * rx + f2 * fx
        wy = cy + y2
        wz = cz + x1 * rz + f2 * fz
        return (wx, wy, wz)

    sc = 1.28 if close_mode else 0.92
    # Crate floor & frame slats
    bx, by, bz = xform(0.0, -0.18 * sc, 0.0)
    crate_col = 0xd9483b if (g.spilling and int(t() * 14) % 2 == 0) else 0xb87b3d
    cube(bx, by, bz, 1.08 * sc, 0.10 * sc, 0.74 * sc, crate_col, rx=pitch_deg, ry=yaw, rz=-roll_deg)

    # 4 wooden crate walls (slats)
    for side_f in (-0.34 * sc, 0.34 * sc):
        wx, wy, wz = xform(0.0, 0.04 * sc, side_f)
        cube(wx, wy, wz, 1.08 * sc, 0.36 * sc, 0.07 * sc, crate_col, rx=pitch_deg, ry=yaw, rz=-roll_deg)
    for side_x in (-0.51 * sc, 0.51 * sc):
        wx, wy, wz = xform(side_x, 0.04 * sc, 0.0)
        cube(wx, wy, wz, 0.07 * sc, 0.36 * sc, 0.72 * sc, 0x9c642d, rx=pitch_deg, ry=yaw, rz=-roll_deg)

    # 6 milk jugs inside crate (reflecting remaining milk!)
    jugs_equiv = g.milk / (100.0 / 6.0)
    for i, off in enumerate(JUG_OFFSETS):
        jx, jf = off
        fill = clamp(jugs_equiv - i, 0.0, 1.0)
        rattle = 0.0
        if g.spilling and fill > 0.0:
            rattle = math.sin(t() * 28.0 + i * 1.7) * 0.04 * sc
        px, py, pz = xform(jx * sc, (-0.12 + rattle) * sc, jf * sc)
        # Translucent/empty jug shell + white milk body
        if fill > 0.04:
            # Milk body height scales with fill
            mh = (0.14 + 0.34 * fill) * sc
            cyl(px, py, pz, 0.12 * sc, mh, 0xf8fbff)
            # Blue dairy stripe
            if fill > 0.35:
                cyl(px, py + mh * 0.38, pz, 0.126 * sc, 0.09 * sc, 0x3b8cff)
            # Jug neck & red cap
            nx, ny, nz = xform(jx * sc, (0.34 + rattle) * sc, jf * sc)
            cyl(nx, ny, nz, 0.065 * sc, 0.09 * sc, 0xe8eff8)
            cap_x, cap_y, cap_z = xform(jx * sc, (0.43 + rattle) * sc, jf * sc)
            cyl(cap_x, cap_y, cap_z, 0.072 * sc, 0.06 * sc, 0xe83838)
        else:
            # Empty dull jug
            cyl(px, py, pz, 0.11 * sc, 0.34 * sc, 0x6c7585)
            cap_x, cap_y, cap_z = xform(jx * sc, 0.24 * sc, jf * sc)
            cyl(cap_x, cap_y, cap_z, 0.065 * sc, 0.05 * sc, 0x803838)

    # Kangaroo paws gripping crate handles when zoomed in!
    if close_mode:
        for side_x in (-0.60 * sc, 0.60 * sc):
            hx, hy, hz = xform(side_x, 0.12 * sc, -0.04 * sc)
            cube(hx, hy, hz, 0.18 * sc, 0.20 * sc, 0.32 * sc, 0xc98a4b, rx=pitch_deg, ry=yaw, rz=-roll_deg)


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
        cube(p[0], p[1], p[2], 0.14, 0.14, 0.14, 0xffffff)
    for p in g.dust:
        s = 0.16 + p[6] * 0.35
        cube(p[0], p[1], p[2], s, s, s, 0xc4cad6)


def update_camera():
    fx, fz = fwd_vec(g.yaw)
    shx = (rnd(1.0) - 0.5) * g.shake * 0.45
    shy = (rnd(1.0) - 0.5) * g.shake * 0.45

    if g.state == "title":
        ang = t() * 0.35
        cx = math.sin(ang) * 9.5
        cz = 6.5 + math.cos(ang) * 4.5
        cam(cx, 5.4, cz, 0.0, 1.4, -14.0, 58.0)
        return

    if g.state == "air":
        # ZOOMED-IN 3D MILK CRATE BALANCE VIEW!
        # Camera sits tightly behind & above the milk crate so the tilting crate & 6 jugs fill center screen
        crate_x = g.kx + fx * 0.88
        crate_y = g.ky + 1.18
        crate_z = g.kz + fz * 0.88
        want_pos = [crate_x - fx * 1.45, crate_y + 1.25, crate_z - fz * 1.45]
        want_tgt = [crate_x + fx * 0.22, crate_y + 0.05, crate_z + fz * 0.22]
        want_fov = 52.0
        k = min(1.0, dt() * 11.0)
    elif g.state == "over" and g.won:
        ang = g.over_t * 0.7
        want_pos = [g.pad_x + math.sin(ang) * 9.0, 4.8, g.pad_z + math.cos(ang) * 9.0]
        want_tgt = [g.pad_x, 2.2, g.pad_z - 2.0]
        want_fov = 58.0
        k = min(1.0, dt() * 5.0)
    else:
        # Third-person kangaroo camera behind & slightly elevated to read craters ahead
        back = 7.4 + g.charge * 1.8
        up = 4.6 + g.charge * 0.9
        want_pos = [g.kx - fx * back, g.ky + up, g.kz - fz * back]
        want_tgt = [g.kx + fx * 7.5, g.ky + 1.2, g.kz + fz * 7.5]
        want_fov = 60.0 + g.charge * 4.0
        k = min(1.0, dt() * 8.0)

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
    if g.state == "title":
        banner("KANGAMILK DELIVERY", 36, 0xffe066)
        rect(28, 66, 264, 86, 0xb80e1628)
        rect(28, 66, 264, 2, 0x3b8cff)
        ctext("MOON KANGAROO MILK RUN!", 74, 0x8be9ff)
        ctext("A/D: AIM   HOLD SPACE: CHARGE JUMP", 92, 0xffffff, small=True)
        ctext("MID-AIR: WASD / ARROWS TO BALANCE CRATE!", 104, 0xffe066, small=True)
        ctext("SHORT HOP = 2S EASY - MAX LEAP = 10S WILD!", 116, 0xc8d8f0, small=True)
        ctext("AVOID CRATERS! DELIVER TO THE MOON HOUSE!", 128, 0x6bff8c, small=True)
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
        # 2D Tilt Bubble Level on right side
        bx, by, br = 268, 152, 34
        rect(bx - br - 6, by - br - 16, br * 2 + 12, br * 2 + 24, 0xc80d1424)
        text("CRATE LEVEL", bx - 22, by - br - 12, 0x8be9ff, small=True)
        # Outer red danger box, mid yellow box, inner green safe zone
        rect(bx - br, by - br, br * 2, br * 2, 0x4a1d24)
        ym = int(br * 0.68)
        rect(bx - ym, by - ym, ym * 2, ym * 2, 0x52481a)
        gm = int(br * 0.44)
        rect(bx - gm, by - gm, gm * 2, gm * 2, 0x1c4a2e)
        # Crosshairs
        rect(bx - br, by, br * 2, 1, 0x506080)
        rect(bx, by - br, 1, br * 2, 0x506080)
        # Live milk bubble dot
        px = int(bx + g.tx * (br - 4))
        py = int(by + g.ty * (br - 4))
        dot_col = 0xff4444 if g.spilling else 0xffffff
        rect(px - 4, py - 4, 9, 9, 0x090c18)
        rect(px - 3, py - 3, 7, 7, dot_col)

        # Bottom airtime & balance prompt
        rem_air = max(0.0, g.air_dur - g.air_t)
        u = clamp(g.air_t / g.air_dur, 0.0, 1.0)
        rect(14, 198, 204, 34, 0xc80d1424)
        ac = 0xff6b6b if g.spilling else 0xffe066
        lbl = "SPILLING! STEER WASD!" if g.spilling else "BALANCE CRATE! (WASD / ARROWS)"
        text(lbl, 22, 202, ac, small=True)
        rect(22, 213, 188, 10, 0x222c42)
        rect(23, 214, int(186 * u), 8, 0x3b8cff)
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
