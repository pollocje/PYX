# NEIGHBOR SUCKS
# Scoop snow from your yard and fling it onto your annoying neighbor's freshly shoveled driveway!
#   WASD / Arrows: Move around your yard (blocked at the property line!)
#   SPACE / Z:     Press to SCOOP snow, then HOLD & RELEASE to charge power and THROW!
# First scoop onto his driveway wakes him up -> he glares through the window ->
# his house SHAKES with every stomp to the front door! Bury his driveway before he opens it!
import math

FRENZY_TIME = 18.0
GLARE_DUR = 1.9
CAUGHT_DUR = 2.1

# Neighbor's pristine driveway bounds (right of property line x=0)
NDRV_X0 = 1.0
NDRV_X1 = 8.4
NDRV_Z0 = -3.8
NDRV_Z1 = 7.4

# Neighbor's shiny parked red car on back of driveway
CAR_X = 5.4
CAR_Z = -2.2

STOMP_WORDS = ["STOMP!", "THUD!", "GRRR!", "BOOM!", "HEY!!"]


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
    text(s, x + 1, int(y) + 1, 0x0b1020, small=small)
    text(s, x, int(y), col, small=small)


def banner(s, y, col):
    w = len(s) * 7 + 20
    bx = int(160 - w // 2)
    by = int(y) - 4
    rect(bx, by, w, 20, 0xd8121a2e)
    rect(bx, by + 18, w, 2, col)
    ctext(s, y, col)


def _init():
    g.state = "title"
    g.best_score = getattr(g, "best_score", 0)
    g.submitted = False
    setup_round(False)


def setup_round(use_challenge_seed):
    if use_challenge_seed and challenge_mode():
        seed_rnd(challenge_seed())

    g.timer = 0.0
    g.phase_t = 0.0
    g.time_left = FRENZY_TIME
    g.score = 0            # total lbs of snow landed on neighbor's driveway
    g.scoops_hit = 0
    g.throws_made = 0
    g.car_hits = 0
    g.best_throw = 0
    g.submitted = False

    # Player state (strictly on left side x <= -0.7)
    g.px = -4.2
    g.pz = 2.4
    g.pyaw = 90.0
    g.walk_t = 0.0
    g.has_snow = False
    g.snow_lbs = 0
    g.scoop_anim = 0.0
    g.throw_anim = 0.0
    g.charging = False
    g.power = 0.0
    g.power_dir = 1.0
    g.aim_z = 0.0          # subtle W/S throw angle tweak while charging
    g.bump_cd = 0.0

    # Neighbor & house stomp shake state
    g.neighbor_awake = False
    g.stomp_cd = 0.85
    g.stomp_count = 0
    g.house_sy = 0.0       # vertical hop offset on stomp
    g.house_sx = 0.0       # lateral jolt on stomp
    g.house_rz = 0.0       # house tilt wobble on stomp
    g.stomp_word = ""
    g.stomp_word_t = 0.0
    g.door_open = 0.0

    # Camera state (zoomed-out 3rd person street view)
    g.cam_pos = [-0.5, 11.2, 17.8]
    g.cam_tgt = [0.6, 1.4, -0.8]
    g.cam_fov = 52.0
    g.cam_shake = 0.0

    # Toast popup
    g.toast = ""
    g.toast_col = 0xffffff
    g.toast_t = 0.0

    # Scoopable snowdrifts on YOUR side (left side: x in [-9.8, -1.2], z in [-2.8, 6.4])
    # Each drift: [x, z, size (0.5..1.45), is_mega]
    g.drifts = [
        [-2.0, 5.2, 1.35, True],
        [-2.2, 1.8, 1.25, True],
        [-2.1, -1.4, 1.30, True],
        [-5.0, 5.5, 1.20, False],
        [-5.4, 2.2, 1.10, False],
        [-5.2, -1.2, 1.25, True],
        [-8.2, 4.6, 1.35, True],
        [-8.4, 0.8, 1.15, False],
        [-8.0, -2.0, 1.20, False],
        [-3.5, 3.6, 1.05, False],
        [-3.6, 0.2, 1.10, False],
    ]

    # Flying snowballs in mid-air: [sx, sy, sz, ex, ez, peak, t, dur, lbs]
    g.flying = []
    # Persistent snow mounds landed on neighbor's driveway (or misses): [x, y, z, r, h, on_drv]
    g.piles = []
    # Snow splash & roof-shake particles: [x, y, z, vx, vy, vz, life, size]
    g.parts = []
    # Ambient falling snow
    g.flakes = []
    for _ in range(42):
        g.flakes.append([
            (rnd(1.0) - 0.5) * 32.0,
            rnd(14.0),
            -10.0 + rnd(24.0),
            0.9 + rnd(1.0),
            rnd(6.283),
        ])


def show_toast(msg, col=0xffe066, dur=1.25):
    g.toast = msg
    g.toast_col = col
    g.toast_t = dur


def throw_target(power):
    # Power 0..1 throws across property line from player's position into neighbor's side!
    # Minimum throw ~3.5 units, max throw ~16.5 units rightwards (+X)
    dist = 3.2 + power * 13.8
    ex = g.px + dist
    ez = clamp(g.pz + g.aim_z * 3.8, -4.6, 8.2)
    peak = 2.0 + power * 4.4
    dur = 0.42 + power * 0.42
    return (ex, ez, peak, dur)


def do_scoop():
    # Find closest snowdrift on player's side
    best_i = -1
    best_d2 = 999.0
    for i, dr in enumerate(g.drifts):
        if dr[2] < 0.35:
            continue
        dx = dr[0] - g.px
        dz = dr[1] - g.pz
        d2 = dx * dx + dz * dz
        if d2 < best_d2:
            best_d2 = d2
            best_i = i

    mega = False
    if best_i >= 0 and best_d2 < 6.2:
        dr = g.drifts[best_i]
        mega = dr[3] and dr[2] > 0.95
        dr[2] = max(0.28, dr[2] - 0.34)
        lbs = int(16 + rnd(5)) if mega else int(11 + rnd(4))
    else:
        # Always allow scooping loose snow from your snowy lawn/driveway so you never stall
        lbs = int(8 + rnd(4))

    g.has_snow = True
    g.snow_lbs = lbs
    g.scoop_anim = 0.22
    g.aim_z = 0.0
    sfx("scoop", 0.85 if mega else 0.65)
    for _ in range(7):
        g.parts.append([
            g.px + 0.5, 0.35, g.pz,
            (rnd(1.0) - 0.5) * 2.4, 1.4 + rnd(1.8), (rnd(1.0) - 0.5) * 2.4,
            0.35 + rnd(0.2), 0.14,
        ])
    if mega:
        show_toast("MEGA SCOOP! (" + str(lbs) + " LBS)", 0x8be9ff, 0.85)


def launch_throw():
    ex, ez, peak, dur = throw_target(g.power)
    lbs = g.snow_lbs
    g.flying.append([g.px + 0.65, 1.15, g.pz, ex, ez, peak, 0.0, dur, lbs])
    g.has_snow = False
    g.snow_lbs = 0
    g.charging = False
    g.power = 0.0
    g.power_dir = 1.0
    g.throw_anim = 0.26
    g.throws_made += 1
    sfx("throw", 0.75)


def land_snow(x, z, lbs):
    on_drv = (NDRV_X0 <= x <= NDRV_X1) and (NDRV_Z0 <= z <= NDRV_Z1)
    hit_car = abs(x - CAR_X) < 1.55 and abs(z - CAR_Z) < 2.25

    # Stack taller if landing on an existing pile!
    base_y = 0.0
    for p in g.piles:
        dx = p[0] - x
        dz = p[2] - z
        if dx * dx + dz * dz < 1.35:
            base_y = max(base_y, p[1] + p[4] * 0.55)
    if hit_car:
        base_y = max(base_y, 1.25)

    r = 0.52 + (lbs / 20.0) * 0.42
    h = 0.36 + (lbs / 20.0) * 0.38
    g.piles.append([x, base_y, z, r, h, on_drv])
    if len(g.piles) > 75:
        g.piles.pop(0)

    # Burst snow particles
    for _ in range(14):
        a = rnd(6.283)
        sp = 1.2 + rnd(3.4)
        g.parts.append([
            x, base_y + 0.3, z,
            math.cos(a) * sp, 1.2 + rnd(2.8), math.sin(a) * sp,
            0.45 + rnd(0.3), 0.14 + rnd(0.12),
        ])

    sfx("splat", 0.9 if on_drv else 0.5)

    if on_drv:
        pts = lbs + (6 if hit_car else 0)
        g.score += pts
        g.scoops_hit += 1
        if pts > g.best_throw:
            g.best_throw = pts
        if hit_car:
            g.car_hits += 1
            show_toast("CAR SPLAT! +" + str(pts) + " LBS!", 0xff70a6, 1.1)
        else:
            show_toast("+" + str(pts) + " LBS ON HIS DRIVEWAY!", 0x6bff8c, 0.95)

        # FIRST HIT triggers the hilarious Neighbor Glare Zoom-In!
        if g.state == "pre":
            g.state = "glare"
            g.phase_t = 0.0
            g.neighbor_awake = True
            g.cam_shake = 0.8
            g.charging = False
            g.power = 0.0
            sfx("glare")
            show_toast("HEY!! MY DRIVEWAY!!", 0xff4c4c, 1.8)
    else:
        if x < NDRV_X0:
            show_toast("TOO SHORT! HOLD SPACE LONGER!", 0xffd040, 0.95)
        else:
            show_toast("OVERSHOT HIS DRIVEWAY!", 0xffb84d, 0.95)


def trigger_stomp():
    g.stomp_count += 1
    prog = 1.0 - clamp(g.time_left / FRENZY_TIME, 0.0, 1.0)
    # House visibly jumps, shakes sideways, and tilts with every step!
    intensity = 0.48 + prog * 0.72
    g.house_sy = 0.42 * intensity
    g.house_sx = (0.34 if (g.stomp_count % 2 == 0) else -0.34) * intensity
    g.house_rz = (4.2 if (g.stomp_count % 2 == 0) else -4.2) * intensity
    g.cam_shake = max(g.cam_shake, 0.14 + prog * 0.24)

    g.stomp_word = STOMP_WORDS[g.stomp_count % len(STOMP_WORDS)]
    g.stomp_word_t = 0.42
    sfx("stomp", 0.55 + prog * 0.45)

    # Snow shakes loose off the neighbor's roof!
    for _ in range(7):
        g.parts.append([
            2.2 + rnd(8.6), 4.6, -5.0 + (rnd(1.0) - 0.5) * 1.4,
            (rnd(1.0) - 0.5) * 1.4, -0.4, 0.6 + rnd(1.0),
            0.75 + rnd(0.35), 0.18 + rnd(0.1),
        ])


def fury_rating(score):
    if score >= 220:
        return "MOVING OUT OF STATE!"
    if score >= 160:
        return "CALLING THE MAYOR!"
    if score >= 110:
        return "HOA LAWSUIT FILED!"
    if score >= 65:
        return "STEAMING MAD!"
    return "MILDLY ANNOYED"


def update_ambient(d):
    # Slowly replenish scooped drifts so your yard never runs dry
    for dr in g.drifts:
        if dr[2] < 1.25:
            dr[2] = min(1.25, dr[2] + d * 0.04)

    # Falling snowflakes
    for fl in g.flakes:
        fl[1] -= fl[3] * d
        fl[0] += math.sin(g.timer * 1.4 + fl[4]) * 0.55 * d
        if fl[1] < 0.05:
            fl[1] = 12.0 + rnd(3.0)
            fl[0] = (rnd(1.0) - 0.5) * 32.0
            fl[2] = -10.0 + rnd(24.0)

    # Particles
    alive = []
    for p in g.parts:
        p[6] -= d
        if p[6] > 0.0:
            p[0] += p[3] * d
            p[1] = max(0.05, p[1] + p[4] * d)
            p[2] += p[5] * d
            p[4] -= 9.5 * d
            alive.append(p)
    g.parts = alive

    # Flying snowballs
    still_flying = []
    for fb in g.flying:
        fb[6] += d
        if fb[6] >= fb[7]:
            land_snow(fb[3], fb[4], fb[8])
        else:
            still_flying.append(fb)
    g.flying = still_flying

    # Decay house shake back to rest
    g.house_sy = lerp(g.house_sy, 0.0, min(1.0, d * 14.0))
    g.house_sx = lerp(g.house_sx, 0.0, min(1.0, d * 12.0))
    g.house_rz = lerp(g.house_rz, 0.0, min(1.0, d * 12.0))


def update_player(d):
    g.scoop_anim = max(0.0, g.scoop_anim - d)
    g.throw_anim = max(0.0, g.throw_anim - d)
    g.bump_cd = max(0.0, g.bump_cd - d)

    mx = (1.0 if btn(1) else 0.0) - (1.0 if btn(0) else 0.0)
    mz = (1.0 if btn(3) else 0.0) - (1.0 if btn(2) else 0.0)

    if g.charging:
        # While charging throw: W/S steers throw aim along Z, player plants feet facing neighbor!
        g.aim_z = clamp(g.aim_z + mz * 1.45 * d, -1.0, 1.0)
        g.pyaw = 90.0 + g.aim_z * 26.0
        g.power += g.power_dir * 1.25 * d
        if g.power >= 1.0:
            g.power = 1.0
            g.power_dir = -1.0
        elif g.power <= 0.06:
            g.power = 0.06
            g.power_dir = 1.0
        if not btn(4):
            launch_throw()
        return

    # Move around YOUR side of the property
    if mx != 0.0 or mz != 0.0:
        ln = math.sqrt(mx * mx + mz * mz)
        mx /= ln
        mz /= ln
        spd = 5.4 if g.has_snow else 6.6
        nx = g.px + mx * spd * d
        nz = clamp(g.pz + mz * spd * d, -3.5, 6.8)

        # Strictly blocked from crossing onto neighbor's driveway (x = 0)!
        if nx > -0.72:
            nx = -0.72
            if g.bump_cd <= 0.0:
                g.bump_cd = 0.55
                sfx("bump", 0.5)
                show_toast("PROPERTY LINE! STAY ON YOUR SIDE!", 0xff7070, 0.9)
        if nx < -10.5:
            nx = -10.5

        g.px = nx
        g.pz = nz
        g.walk_t += d * 9.0
        g.pyaw = math.degrees(math.atan2(mx, -mz)) % 360.0
    elif g.has_snow:
        # Gently turn toward neighbor's driveway when stopped with a full shovel
        g.pyaw = 90.0

    # SPACE / Z: Scoop when empty, Hold & Release to throw when holding snow!
    if not g.has_snow:
        if btnp(4):
            do_scoop()
    else:
        if btn(4) and g.scoop_anim <= 0.08:
            g.charging = True
            g.power = 0.10
            g.power_dir = 1.0


def _update():
    d = min(0.05, dt())
    g.timer += d
    g.phase_t += d
    g.cam_shake = max(0.0, g.cam_shake - d * 2.6)
    if g.toast_t > 0.0:
        g.toast_t = max(0.0, g.toast_t - d)
    if g.stomp_word_t > 0.0:
        g.stomp_word_t = max(0.0, g.stomp_word_t - d)

    update_ambient(d)

    if g.state == "title":
        if btnp(4):
            setup_round(True)
            g.state = "pre"
            sfx("scoop", 0.6)
        return

    if g.state == "pre":
        update_player(d)
        return

    if g.state == "glare":
        # Quick dramatic zoom-in on neighbor glaring through the window!
        if g.phase_t >= GLARE_DUR:
            g.state = "frenzy"
            g.phase_t = 0.0
            g.stomp_cd = 0.25
            show_toast("HE'S STOMPING TO THE DOOR! BURY IT!", 0xffe066, 1.6)
        return

    if g.state == "frenzy":
        update_player(d)
        g.time_left -= d

        # Accelerating house-shaking stomps as he storms to the front door!
        g.stomp_cd -= d
        if g.stomp_cd <= 0.0 and g.time_left > 0.0:
            trigger_stomp()
            prog = 1.0 - clamp(g.time_left / FRENZY_TIME, 0.0, 1.0)
            g.stomp_cd = lerp(0.92, 0.36, prog)

        if g.time_left <= 0.0:
            g.time_left = 0.0
            g.charging = False
            g.state = "caught"
            g.phase_t = 0.0
            g.cam_shake = 0.9
            sfx("door")
            show_toast("I JUST SHOVELED THAT!!", 0xff4c4c, 2.2)
            # Final massive door-slam house shake
            g.house_sy = 0.55
            g.house_rz = -5.5
        return

    if g.state == "caught":
        g.door_open = min(1.0, g.phase_t * 4.5)
        if g.phase_t >= CAUGHT_DUR:
            g.state = "over"
            g.phase_t = 0.0
            if g.score > g.best_score:
                g.best_score = g.score
            if challenge_mode() and not g.submitted:
                g.submitted = True
                challenge_submit(g.score, str(g.score) + " LBS")
        return

    if g.state == "over":
        if not challenge_mode() and g.phase_t > 0.6 and btnp(4):
            setup_round(False)
            g.state = "pre"
            sfx("scoop", 0.6)


# ============================================================================
# 3D SCENE RENDERING
# ============================================================================

def draw_world():
    cls(0x9ec5e8)
    fog(0x9ec5e8, 40, 96)
    light(-0.35, -0.95, -0.55, 0.50)

    # Snowy ground base
    plane(0.0, 0.0, 0.0, 60.0, 50.0, 0xeef5fc, tex=False)

    # Winter street across the front (thick slab to avoid any Z-fighting)
    cube(0.0, 0.05, 10.6, 56.0, 0.10, 6.4, 0x454c59)
    # Dashed yellow street lines
    for sx in (-12, -7, -2, 3, 8, 13):
        cube(sx, 0.12, 10.6, 2.4, 0.04, 0.28, 0xffe066)
    # Snow curb
    cube(0.0, 0.16, 7.55, 42.0, 0.32, 0.44, 0xd4e2f0)

    # YOUR DRIVEWAY (snow-covered pale blue-white on left)
    cube(-6.5, 0.05, 1.8, 6.2, 0.10, 11.4, 0xd4e4f7)
    # NEIGHBOR'S PRISTINE SHOVELED DRIVEWAY (freshly cleared crisp dark asphalt!)
    cube(4.7, 0.05, 1.8, 7.4, 0.10, 11.4, 0x353b47)
    # Crisp clean white border edges on his driveway
    cube(1.0, 0.12, 1.8, 0.22, 0.16, 11.4, 0xcfdce8)
    cube(8.4, 0.12, 1.8, 0.22, 0.16, 11.4, 0xcfdce8)

    # PROPERTY LINE BARRIER (x = 0.0) — impossible to miss!
    for i in range(9):
        sz = -3.8 + i * 1.4
        # Alternating red/yellow surveyor curb strips
        scol = 0xff4444 if i % 2 == 0 else 0xffd040
        cube(0.0, 0.07, sz, 0.24, 0.10, 1.25, scol)
        # Small wooden stakes with red tops
        if i % 2 == 0:
            cyl(0.0, 0.0, sz, 0.08, 0.85, 0x7c5432)
            cube(0.0, 0.88, sz, 0.22, 0.14, 0.22, 0xff3b3b)
    # Property mailbox near curb
    cyl(-0.35, 0.0, 6.8, 0.09, 1.15, 0x5c3c24)
    cube(-0.35, 1.25, 6.8, 0.45, 0.34, 0.65, 0x3866a8)

    # YOUR HOUSE (left background, calm & cozy)
    cube(-6.6, 2.4, -8.5, 8.6, 4.8, 6.4, 0x5c82a8)
    cube(-6.6, 5.2, -8.5, 9.4, 0.85, 7.2, 0xf2f7fc)   # snow roof
    cube(-6.6, 6.0, -8.5, 6.8, 0.85, 5.4, 0xffffff)
    cube(-8.8, 6.2, -9.2, 1.0, 2.2, 1.0, 0x8a4840)    # chimney
    cube(-6.6, 1.45, -5.22, 1.5, 2.9, 0.2, 0x7c4828)  # door
    cube(-4.2, 2.5, -5.22, 1.7, 1.4, 0.2, 0xffeaa0)   # warm windows
    cube(-9.0, 2.5, -5.22, 1.7, 1.4, 0.2, 0xffeaa0)

    # NEIGHBOR'S HOUSE (SHAKES VIOLENTLY WITH EVERY STOMP!)
    draw_neighbor_house()

    # NEIGHBOR'S SHINY RED SEDAN parked at top of his driveway
    draw_neighbor_car()

    # Scoopable snowdrifts on YOUR side
    for dr in g.drifts:
        dx, dz, sz, mega = dr
        col = 0xffffff if mega else 0xeef5fc
        sphere(dx, sz * 0.28, dz, sz * 0.68, col)
        sphere(dx + 0.32, sz * 0.18, dz + 0.22, sz * 0.46, 0xe4effa)
        if mega and sz > 0.95:
            # Tiny sparkle indicator on tall mega drifts
            sp = 0.09 + 0.04 * math.sin(t() * 6.0 + dx)
            cube(dx, sz * 0.88, dz, sp, sp, sp, 0x8be9ff)

    # Persistent snow mounds piled onto neighbor's driveway!
    for p in g.piles:
        px, py, pz, pr, ph, on_drv = p
        sphere(px, py + ph * 0.42, pz, pr, 0xffffff if on_drv else 0xdde8f2)
        sphere(px + pr * 0.35, py + ph * 0.24, pz - pr * 0.2, pr * 0.65, 0xf2f8ff)


def draw_neighbor_car():
    cx, cz = CAR_X, CAR_Z
    # Lower body
    cube(cx, 0.62, cz, 2.2, 0.72, 4.1, 0xd92e2e)
    # Cabin top
    cube(cx, 1.24, cz - 0.15, 1.85, 0.62, 2.1, 0xe83b3b)
    # Windshield & back window
    cube(cx, 1.24, cz + 0.92, 1.65, 0.48, 0.08, 0x9cd6f5)
    cube(cx, 1.24, cz - 1.22, 1.65, 0.48, 0.08, 0x9cd6f5)
    # Headlights
    cube(cx - 0.72, 0.66, cz + 2.08, 0.42, 0.24, 0.08, 0xfff0a0)
    cube(cx + 0.72, 0.66, cz + 2.08, 0.42, 0.24, 0.08, 0xfff0a0)
    # Wheels
    for wx in (-1.08, 1.08):
        for wz in (-1.25, 1.25):
            cube(cx + wx, 0.34, cz + wz, 0.24, 0.64, 0.64, 0x1e222b)


def draw_neighbor_face(fx, fy, fz, rage=1.0, on_porch=False):
    # Hilarious furious neighbor model (glaring through window OR storming out on porch!)
    shake_x = math.sin(t() * 44.0) * 0.04 * rage
    shake_y = abs(math.sin(t() * 26.0)) * 0.06 * rage
    x = fx + shake_x
    y = fy + shake_y
    z = fz

    # Body (angry plaid/maroon bathrobe or sweater)
    cube(x, y - 0.62, z, 0.95, 1.1, 0.55, 0x7c2230)
    # Head
    cube(x, y + 0.22, z, 0.72, 0.72, 0.62, 0xf2c2a2)
    # Balding hairline + side tufts
    cube(x - 0.34, y + 0.44, z - 0.02, 0.12, 0.26, 0.56, 0x5c4638)
    cube(x + 0.34, y + 0.44, z - 0.02, 0.12, 0.26, 0.56, 0x5c4638)
    cube(x, y + 0.56, z - 0.14, 0.66, 0.12, 0.34, 0x5c4638)
    # Glowing furious eyes!
    cube(x - 0.16, y + 0.26, z + 0.31, 0.16, 0.14, 0.06, 0xffffff)
    cube(x + 0.16, y + 0.26, z + 0.31, 0.16, 0.14, 0.06, 0xffffff)
    cube(x - 0.15, y + 0.25, z + 0.34, 0.08, 0.09, 0.04, 0x140a0a)
    cube(x + 0.15, y + 0.25, z + 0.34, 0.08, 0.09, 0.04, 0x140a0a)
    # HUGE FURROWED V-EYEBROWS!
    cube(x - 0.17, y + 0.38, z + 0.35, 0.26, 0.09, 0.08, 0x3b2618, rz=-26.0)
    cube(x + 0.17, y + 0.38, z + 0.35, 0.26, 0.09, 0.08, 0x3b2618, rz=26.0)
    # Red angry nose & mustache
    cube(x, y + 0.14, z + 0.35, 0.14, 0.14, 0.12, 0xe87a70)
    cube(x, y + 0.03, z + 0.34, 0.44, 0.11, 0.08, 0x4a3222)
    # Yelling open mouth
    mh = 0.18 if on_porch else 0.09
    cube(x, y - 0.08, z + 0.33, 0.26, mh, 0.07, 0x2a0c0c)

    if on_porch:
        # Legs + furiously waving arms + shaking fist/shovel!
        wave = math.sin(t() * 22.0) * 35.0
        cube(x - 0.22, y - 1.45, z, 0.28, 0.72, 0.32, 0x2b364a)
        cube(x + 0.22, y - 1.45, z, 0.28, 0.72, 0.32, 0x2b364a)
        cube(x - 0.62, y - 0.15, z + 0.2, 0.24, 0.75, 0.24, 0x7c2230, rx=-55.0 + wave, rz=22.0)
        cube(x + 0.62, y - 0.15, z + 0.2, 0.24, 0.75, 0.24, 0x7c2230, rx=-75.0 - wave, rz=-22.0)
        # Fist / broomstick shaking at you!
        cyl(x + 0.72, y - 0.1, z + 0.55, 0.06, 1.4, 0xc89a5a)
        cube(x + 0.72, y + 1.35, z + 0.55, 0.45, 0.22, 0.14, 0xd8a840)
    else:
        # Coffee mug shaking in window!
        cube(x + 0.50, y - 0.25, z + 0.28, 0.22, 0.26, 0.22, 0xffe066)


def draw_neighbor_house():
    # Entire neighbor house visibly shakes, jumps & tilts on every stomp!
    hx = 6.4 + g.house_sx
    hy = g.house_sy
    hz = -8.5
    rz = g.house_rz

    # Main brick/beige house body
    cube(hx, 2.5 + hy, hz, 9.2, 5.0, 6.6, 0xc99c72, rz=rz)
    # Snow-covered roof (shakes too!)
    cube(hx, 5.4 + hy, hz, 10.0, 0.9, 7.4, 0xf4f8fc, rz=rz)
    cube(hx, 6.2 + hy, hz, 7.4, 0.9, 5.6, 0xffffff, rz=rz)
    cube(hx + 2.8, 6.4 + hy, hz - 1.0, 1.1, 2.3, 1.1, 0x804238, rz=rz)

    # Front porch steps & mat
    cube(hx + 1.6, 0.25 + hy * 0.3, hz + 4.1, 2.8, 0.5, 1.8, 0x7c6a58)
    cube(hx + 1.6, 0.52 + hy * 0.3, hz + 4.3, 1.2, 0.04, 0.7, 0x5c3622)

    # FRONT WINDOW (x ~ hx - 2.1, facing street/driveway at z = hz + 3.35)
    wx = hx - 2.1
    wy = 2.75 + hy
    wz = hz + 3.34
    # Window frame
    cube(wx, wy, wz, 2.6, 2.0, 0.24, 0x4a3424, rz=rz)
    # Lit interior room behind glass
    win_col = 0xffe07d if g.neighbor_awake else 0x5d7694
    cube(wx, wy, wz + 0.04, 2.25, 1.68, 0.16, win_col, rz=rz)
    # Curtains (pull apart dramatically when he wakes up & glares!)
    curt_w = 0.26 if g.neighbor_awake else 0.92
    cube(wx - 1.08 + curt_w * 0.5, wy, wz + 0.12, curt_w, 1.68, 0.08, 0x8f2c38, rz=rz)
    cube(wx + 1.08 - curt_w * 0.5, wy, wz + 0.12, curt_w, 1.68, 0.08, 0x8f2c38, rz=rz)

    # Draw angry neighbor glaring right in the window during "glare" (and briefly early frenzy)!
    if g.state == "glare" or (g.state == "frenzy" and g.time_left > FRENZY_TIME - 1.2):
        draw_neighbor_face(wx, wy + 0.05, wz + 0.06, rage=1.5 if g.state == "glare" else 1.0, on_porch=False)

    # FRONT DOOR (x ~ hx + 1.6, z = hz + 3.34)
    dx = hx + 1.6
    dy = 1.85 + hy
    dz = hz + 3.35
    # Door frame & dark interior hallway
    cube(dx, dy, dz, 1.9, 3.1, 0.22, 0x3b281c, rz=rz)
    cube(dx, dy, dz + 0.05, 1.55, 2.85, 0.16, 0x1a1418, rz=rz)
    # Swinging red front door!
    if g.door_open > 0.02:
        ang = g.door_open * 105.0
        rad = math.radians(ang)
        # Pivot on right hinge
        hinge_x = dx + 0.78
        door_cx = hinge_x - math.cos(rad) * 0.78
        door_cz = dz + 0.12 + math.sin(rad) * 0.78
        cube(door_cx, dy, door_cz, 1.54, 2.84, 0.14, 0xb82e2e, ry=-ang)
    else:
        # Door rattles red when he gets close!
        dcol = 0xd93838 if (g.state == "frenzy" and g.time_left < 5.0 and int(t() * 12) % 2 == 0) else 0xb82e2e
        cube(dx, dy, dz + 0.12, 1.54, 2.84, 0.14, dcol, rz=rz)
        sphere(dx - 0.52, dy - 0.1, dz + 0.24, 0.10, 0xffd24d)

    # Porch light above door (flashes red during frenzy!)
    lcol = 0xff4444 if (g.state == "frenzy" and int(t() * 8) % 2 == 0) else 0xfff0a0
    sphere(dx, dy + 1.75, dz + 0.28, 0.22, lcol)

    # Angry Neighbor storming out on the porch at the end!
    if g.state in ("caught", "over"):
        step_out = min(1.0, g.door_open) * 1.15
        draw_neighbor_face(dx, 2.15, dz + 0.35 + step_out, rage=1.8, on_porch=True)


def draw_player():
    rad = math.radians(g.pyaw)
    fx, fz = math.sin(rad), -math.cos(rad)
    rx, rz = math.cos(rad), math.sin(rad)

    def pt(lr, lu, lf):
        return (g.px + lr * rx + lf * fx, lu, g.pz + lr * rz + lf * fz)

    bob = abs(math.sin(g.walk_t)) * 0.12
    lean = -16.0 if g.scoop_anim > 0.0 else (18.0 if g.throw_anim > 0.0 else (10.0 * g.power if g.charging else 0.0))

    # Shadow
    cyl(g.px, 0.04, g.pz, 0.55, 0.02, 0x8ea4bc)

    # Boots & legs
    step = math.sin(g.walk_t) * 0.22
    for side, sdir in ((-0.20, 1.0), (0.20, -1.0)):
        x, y, z = pt(side, 0.34, step * sdir)
        cube(x, y, z, 0.24, 0.68, 0.26, 0x26344a, ry=g.pyaw)

    # Bright winter parka (orange-yellow so super readable on white snow!)
    x, y, z = pt(0.0, 1.04 + bob, 0.0)
    cube(x, y, z, 0.72, 0.88, 0.46, 0xf27d24, rx=lean, ry=g.pyaw)

    # Head & knit beanie with pom-pom
    x, y, z = pt(0.0, 1.72 + bob, 0.02)
    cube(x, y, z, 0.46, 0.46, 0.46, 0xf2c6a6, ry=g.pyaw)
    x, y, z = pt(0.0, 1.98 + bob, 0.0)
    cube(x, y, z, 0.50, 0.22, 0.50, 0x2868c8, ry=g.pyaw)
    x, y, z = pt(0.0, 2.16 + bob, 0.0)
    sphere(x, y, z, 0.14, 0xffffff)

    # Snow shovel held in front!
    sh_up = 0.65 if g.scoop_anim > 0.0 else (1.35 if g.throw_anim > 0.0 else 0.92 - g.power * 0.25)
    sh_fwd = 0.95 if g.throw_anim > 0.0 else 0.78
    # Handle
    x, y, z = pt(0.24, sh_up + 0.22 + bob, sh_fwd * 0.62)
    cube(x, y, z, 0.09, 0.09, 1.15, 0x8a582e, rx=20.0 - g.power * 28.0, ry=g.pyaw)
    # Shovel blade (bright red plastic)
    x, y, z = pt(0.24, sh_up + bob, sh_fwd + 0.32)
    cube(x, y, z, 0.64, 0.10, 0.54, 0xd93636, rx=-15.0 + g.power * 20.0, ry=g.pyaw)

    # Big chunky mound of snow on the shovel when holding snow!
    if g.has_snow:
        sx, sy, sz = pt(0.24, sh_up + 0.24 + bob, sh_fwd + 0.34)
        sr = 0.30 + (g.snow_lbs / 20.0) * 0.14
        sphere(sx, sy, sz, sr, 0xffffff)


def draw_throw_preview():
    if not g.charging or not g.has_snow:
        return
    ex, ez, peak, dur = throw_target(g.power)
    sx, sy, sz = g.px + 0.65, 1.15, g.pz

    # Parabolic arc dots
    on_drv = (NDRV_X0 <= ex <= NDRV_X1) and (NDRV_Z0 <= ez <= NDRV_Z1)
    acol = 0x5eff9a if on_drv else 0xffd040
    for i in range(1, 10):
        u = i / 10.0
        ax = lerp(sx, ex, u)
        az = lerp(sz, ez, u)
        ay = lerp(sy, 0.2, u) + 4.0 * peak * u * (1.0 - u)
        cube(ax, ay, az, 0.18, 0.18, 0.18, acol)

    # Landing ring reticle on ground
    cyl(ex, 0.07, ez, 0.95, 0.06, acol)
    cyl(ex, 0.10, ez, 0.55, 0.06, 0x202636)


def draw_flying_and_particles():
    for fb in g.flying:
        sx, sy, sz, ex, ez, peak, ft, dur, lbs = fb
        u = clamp(ft / dur, 0.0, 1.0)
        x = lerp(sx, ex, u)
        z = lerp(sz, ez, u)
        y = lerp(sy, 0.25, u) + 4.0 * peak * u * (1.0 - u)
        r = 0.34 + (lbs / 20.0) * 0.16
        sphere(x, y, z, r, 0xffffff)
        # Shadow on ground underneath flying snow
        cyl(x, 0.06, z, r * 0.75, 0.02, 0x222834)

    for p in g.parts:
        s = p[7]
        cube(p[0], p[1], p[2], s, s, s, 0xffffff)

    for fl in g.flakes:
        cube(fl[0], fl[1], fl[2], 0.09, 0.09, 0.09, 0xffffff)


def update_camera():
    shx = (rnd(1.0) - 0.5) * g.cam_shake * 0.55
    shy = (rnd(1.0) - 0.5) * g.cam_shake * 0.55

    if g.state == "glare":
        # PUNCHY ZOOM-IN right on the neighbor glaring through his front window!
        wx = 6.4 - 2.1 + g.house_sx
        wy = 2.85 + g.house_sy
        wz = -8.5 + 3.34
        want_pos = [wx - 0.25, wy + 0.08, wz + 2.55]
        want_tgt = [wx, wy + 0.05, wz]
        want_fov = 40.0
        k = min(1.0, dt() * 14.0)
    elif g.state in ("caught", "over"):
        # Zoom onto the front porch as he storms out the door!
        dx = 6.4 + 1.6
        dz = -8.5 + 3.35
        want_pos = [dx - 2.2, 3.2, dz + 5.8]
        want_tgt = [dx, 2.0, dz + 0.6]
        want_fov = 46.0
        k = min(1.0, dt() * 7.5)
    else:
        # Zoomed-out third-person suburban street view showing both driveways & neighbor's house!
        want_pos = [-0.4 + g.px * 0.12, 11.4, 17.6]
        want_tgt = [0.6 + g.px * 0.10, 1.3, -1.0]
        want_fov = 52.0
        k = min(1.0, dt() * 9.0)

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
        banner("NEIGHBOR SUCKS", 30, 0xffe066)
        rect(22, 58, 276, 94, 0xd410182b)
        rect(22, 58, 276, 2, 0xff5a5a)
        ctext("BURY HIS CLEAN DRIVEWAY IN SNOW!", 66, 0x8be9ff)
        ctext("WASD / ARROWS: MOVE (STAY ON YOUR SIDE!)", 84, 0xffffff, small=True)
        ctext("SPACE: SCOOP SNOW -> HOLD & RELEASE TO THROW!", 96, 0xffe066, small=True)
        ctext("FIRST SCOOP WAKES HIM UP! WATCH HIS HOUSE SHAKE", 108, 0xffb8b8, small=True)
        ctext("AS HE STOMPS TO THE FRONT DOOR!", 120, 0xffb8b8, small=True)
        ctext("BIG SNOWDRIFTS = MEGA SCOOPS! HIT HIS CAR FOR BONUS!", 134, 0x6bff8c, small=True)
        if g.best_score > 0:
            ctext("BEST: " + str(g.best_score) + " LBS", 164, 0xffd040)
        if int(t() * 2.5) % 2 == 0:
            banner("PRESS SPACE TO SHOVEL!", 190, 0x6bff8c)
        return

    # Top-left: Total Snow Landed
    rect(4, 4, 136, 24, 0xcc10182b)
    text("SNOW ON DRIVEWAY", 9, 6, 0x8be9ff, small=True)
    text(str(g.score) + " LBS", 9, 14, 0x6bff8c)

    # Top-right: Neighbor status / Stomp Countdown
    rect(152, 4, 164, 24, 0xcc10182b)
    if g.state == "pre":
        text("NEIGHBOR: INSIDE", 158, 6, 0xc8d8f0, small=True)
        text("THROW 1ST SCOOP!", 158, 15, 0xffe066, small=True)
    elif g.state == "glare":
        text("!!! HE SAW YOU !!!", 162, 10, 0xff4444)
    elif g.state == "frenzy":
        prog = 1.0 - clamp(g.time_left / FRENZY_TIME, 0.0, 1.0)
        tcol = 0xff4444 if g.time_left < 5.0 else 0xffe066
        text("STOMPING TO DOOR  " + fmt1(g.time_left) + "S", 157, 6, tcol, small=True)
        # Progress bar: WINDOW ---> DOOR
        rect(157, 16, 152, 8, 0x262d40)
        pw = int(150 * prog)
        if pw > 0:
            rect(158, 17, pw, 6, 0xff4444 if prog > 0.72 else 0xff9838)
        # Little angry face dot sliding toward door
        rect(156 + pw, 15, 4, 10, 0xffffff)
    else:
        text("DOOR OPEN! BUSTED!", 162, 10, 0xff4c4c)

    # Comic "STOMP!" indicator over the shaking house!
    if g.state == "frenzy" and g.stomp_word_t > 0.0:
        sx = 228 + int(g.house_sx * 16)
        sy = 42 - int(g.house_sy * 18)
        rect(sx - 4, sy - 2, len(g.stomp_word) * 7 + 8, 15, 0xd83a1014)
        text(g.stomp_word, sx, sy, 0xffe066)

    # Glare zoom-in comic bars (cinematic letterbox + rage line)
    if g.state == "glare":
        rect(0, 0, 320, 26, 0xff090c14)
        rect(0, 206, 320, 34, 0xff090c14)
        banner("HEY!! MY DRIVEWAY!!", 214, 0xff4444)
        return

    if g.state == "caught":
        rect(0, 206, 320, 34, 0xd8090c14)
        banner("I JUST SHOVELED THAT!!", 214, 0xff4444)
        return

    # Bottom HUD during active play: Shovel state + Throw Power Meter!
    if g.state in ("pre", "frenzy"):
        if g.charging:
            rect(64, 198, 192, 34, 0xd810182b)
            text("THROW POWER (RELEASE SPACE!)", 76, 202, 0xffe066, small=True)
            rect(72, 212, 176, 12, 0x222c42)
            pw = int(174 * g.power)
            ex, ez, _, _ = throw_target(g.power)
            on_drv = (NDRV_X0 <= ex <= NDRV_X1) and (NDRV_Z0 <= ez <= NDRV_Z1)
            pcol = 0x5eff9a if on_drv else 0xffa63b
            if pw > 0:
                rect(73, 213, pw, 10, pcol)
            text("HOLD W/S TO AIM UP/DOWN", 98, 226, 0xc8d8f0, small=True)
        elif g.has_snow:
            rect(56, 214, 208, 20, 0xc810281c)
            ctext("SHOVEL FULL (" + str(g.snow_lbs) + " LBS) - HOLD SPACE TO THROW!", 221, 0x6bff8c, small=True)
        else:
            rect(66, 214, 188, 20, 0xc810182b)
            ctext("SHOVEL EMPTY - PRESS SPACE TO SCOOP!", 221, 0xffe066, small=True)

    # Toast banner
    if g.toast_t > 0.0 and g.state not in ("over", "glare", "caught"):
        banner(g.toast, 44, g.toast_col)

    # Final Score Screen
    if g.state == "over":
        rect(28, 42, 264, 154, 0xe40d1424)
        rect(28, 42, 264, 3, 0xffd040)
        ctext("NEIGHBOR REACHED THE DOOR!", 52, 0xff6b57)
        ctext("TOTAL SNOW: " + str(g.score) + " LBS", 78, 0x6bff8c)
        ctext("SCOOPS LANDED: " + str(g.scoops_hit) + "  CAR HITS: " + str(g.car_hits), 100, 0xffffff, small=True)
        ctext("BEST THROW: " + str(g.best_throw) + " LBS", 114, 0x8be9ff, small=True)
        ctext("RATING: " + fury_rating(g.score), 132, 0xffe066)
        if g.best_score > 0:
            ctext("HIGH SCORE: " + str(g.best_score) + " LBS", 152, 0xc8d8f0, small=True)
        if not challenge_mode() and int(t() * 2.5) % 2 == 0:
            ctext("PRESS SPACE TO SHOVEL AGAIN", 174, 0xffe066)


def _draw():
    draw_world()
    update_camera()
    draw_throw_preview()
    draw_player()
    draw_flying_and_particles()
    draw_hud()
