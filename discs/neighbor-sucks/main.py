# NEIGHBOR SUCKS
# Scoop snow from your yard and fling it onto your annoying neighbor's door & driveway!
#   WASD / Arrows: Move around your yard (blocked at the property line!)
#   SPACE / Z:     Press to SCOOP snow, then HOLD & RELEASE to charge power and THROW!
#                  Hold W / S while charging to aim up toward his front door or down his driveway!
# Pile snow against his front door to barricade him inside! When he reaches the door,
# he tries to force his way through the snow while you can KEEP SHOVELING!
import math
from pyx_ui import ui_verb_flash
from pyx_score import fmt_detail
from pyx_char import draw_person

FRENZY_TIME = 16.0
GLARE_DUR = 1.9
DOOR_CUT_DUR = 2.6
CAUGHT_DUR = 2.1

# Neighbor's pristine driveway bounds (right of property line x=0)
NDRV_X0 = 1.0
NDRV_X1 = 8.4
NDRV_Z0 = -3.8
NDRV_Z1 = 7.4

# Neighbor's front door & porch barricade zone
DOOR_X = 8.0
DOOR_WALL_Z = -5.15
DOOR_ZONE_X0 = 6.1
DOOR_ZONE_X1 = 9.9
DOOR_ZONE_Z0 = -5.10
DOOR_ZONE_Z1 = -2.65

# Neighbor's shiny parked red car on back-left of driveway (clear sightline to door)
CAR_X = 4.6
CAR_Z = -1.6

STOMP_WORDS = ["STOMP!", "THUD!", "GRRR!", "BOOM!", "HEY!!"]
PUSH_WORDS = ["UNNGH!", "MY DOOR!!", "GRRR!!", "MOVE!!", "HEAVE!", "ARGH!!"]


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


def is_door_zone(x, z):
    return (DOOR_ZONE_X0 <= x <= DOOR_ZONE_X1) and (DOOR_ZONE_Z0 <= z <= DOOR_ZONE_Z1)


def is_driveway(x, z):
    return (NDRV_X0 <= x <= NDRV_X1) and (NDRV_Z0 <= z <= NDRV_Z1)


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
    g.verb_t = 0.0
    g.best_score = getattr(g, "best_score", 0)
    g.submitted = False
    if challenge_mode():
        setup_round(True)
        g.state = "verb"
        g.verb_t = 0.0
    else:
        setup_round(False)


def setup_round(use_challenge_seed):
    if use_challenge_seed and challenge_mode():
        seed_rnd(challenge_seed())

    g.timer = 0.0
    g.phase_t = 0.0
    g.time_left = FRENZY_TIME
    g.score = 0            # total lbs of snow landed on neighbor's property
    g.door_snow = 0        # lbs of snow piled directly against his front door
    g.door_hits = 0
    g.scoops_hit = 0
    g.throws_made = 0
    g.car_hits = 0
    g.best_throw = 0
    g.submitted = False

    # Player state (strictly on left side x <= -0.72)
    g.px = -4.2
    g.pz = 1.6
    g.pyaw = 90.0
    g.walk_t = 0.0
    g.moving = False
    g.has_snow = False
    g.snow_lbs = 0
    g.scoop_anim = 0.0
    g.throw_anim = 0.0
    g.charging = False
    g.power = 0.0
    g.power_dir = 1.0
    g.aim_z = 0.0          # W/S throw angle tweak while charging
    g.bump_cd = 0.0

    # Neighbor, house stomp shake & door-pushing state
    g.neighbor_awake = False
    g.stomp_cd = 0.85
    g.stomp_count = 0
    g.house_sy = 0.0       # vertical hop offset on stomp
    g.house_sx = 0.0       # lateral jolt on stomp
    g.house_rz = 0.0       # house tilt wobble on stomp
    g.stomp_word = ""
    g.stomp_word_t = 0.0
    g.door_open = 0.0
    g.door_rattle = 0.0
    g.push_progress = 0.0
    g.push_elapsed = 0.0
    g.shove_cd = 0.45
    g.shove_count = 0
    g.shove_pulse = 0.0
    g.cut_thud2 = False

    # Camera state (zoomed-out 3rd person street view)
    g.cam_pos = [-0.5, 11.2, 17.8]
    g.cam_tgt = [0.6, 1.4, -0.8]
    g.cam_fov = 52.0
    g.cam_shake = 0.0

    # Toast popup
    g.toast = ""
    g.toast_col = 0xffffff
    g.toast_t = 0.0

    # Blocky scoopable snowdrifts on YOUR driveway & yard (left side)
    # Each drift: [x, z, size (0.5..1.45), is_mega, rot_deg]
    g.drifts = [
        [-2.0, 5.2, 1.35, True, 4.0],
        [-2.2, 1.8, 1.25, True, -6.0],
        [-2.1, -1.6, 1.30, True, 5.0],
        [-5.0, 5.4, 1.25, False, -3.0],
        [-5.4, 2.0, 1.18, False, 7.0],
        [-5.2, -1.4, 1.32, True, -5.0],
        [-8.0, 4.6, 1.35, True, 3.0],
        [-8.2, 0.8, 1.18, False, -4.0],
        [-7.8, -2.1, 1.24, False, 6.0],
        [-3.6, 3.6, 1.10, False, -7.0],
        [-3.6, 0.0, 1.15, False, 4.0],
    ]

    # Flying snowballs in mid-air: [sx, sy, sz, ex, ez, peak, t, dur, lbs]
    g.flying = []
    # Persistent blocky snow piles:
    # [x, y, z, sx, sy, sz, on_drv, on_door, part_side, ox, oz, base_y, push_base]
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
    # Power 0..1 throws across property line from player's position into neighbor's yard/door!
    dist = 2.8 + power * 15.2
    ex = g.px + dist
    ez = clamp(g.pz + g.aim_z * 6.5, -4.95, 7.8)
    peak = 2.2 + power * 4.5
    dur = 0.40 + power * 0.42
    return (ex, ez, peak, dur)


def spawn_snow_burst(x, y, z, count=12, spread=3.2):
    for _ in range(count):
        a = rnd(6.283)
        sp = 1.0 + rnd(spread)
        g.parts.append([
            x, y, z,
            math.cos(a) * sp, 1.1 + rnd(2.6), math.sin(a) * sp,
            0.42 + rnd(0.30), 0.14 + rnd(0.12),
        ])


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
    on_door = is_door_zone(x, z)
    on_drv = is_driveway(x, z)
    hit_car = abs(x - CAR_X) < 1.45 and abs(z - CAR_Z) < 2.20

    # Determine base height (porch slab is at y=0.50, ground is y=0.0)
    on_porch = (6.5 <= x <= 9.5) and (-5.2 <= z <= -3.4)
    base_y = 0.50 if on_porch else 0.0

    # Stack taller if landing on an existing pile!
    for p in g.piles:
        dx = p[0] - x
        dz = p[2] - z
        if dx * dx + dz * dz < 1.45:
            base_y = max(base_y, p[1] + p[4] * 0.62)
    if hit_car:
        base_y = max(base_y, 1.25)
    if on_door:
        base_y = min(base_y, 2.55)

    sx = 0.85 + (lbs / 20.0) * 0.65
    sy = 0.42 + (lbs / 20.0) * 0.42
    sz = 0.80 + (lbs / 20.0) * 0.58
    part_side = -1.0 if x < DOOR_X + 0.15 else 1.0
    push_base = g.door_open if g.state in ("door_cutscene", "pushing") else 0.0

    g.piles.append([
        x, base_y, z, sx, sy, sz,
        on_drv, on_door, part_side,
        x, z, base_y, push_base,
    ])
    if len(g.piles) > 85:
        # Prefer dropping oldest non-door pile so door barricade stays intact!
        drop_i = 0
        for i, p in enumerate(g.piles):
            if not p[7]:
                drop_i = i
                break
        g.piles.pop(drop_i)

    spawn_snow_burst(x, base_y + 0.35, z, count=14, spread=3.4)
    sfx("splat", 0.95 if (on_door or on_drv) else 0.5)

    if on_door or on_drv:
        pts = lbs + (10 if on_door else 0) + (6 if hit_car else 0)
        g.score += pts
        g.scoops_hit += 1
        if pts > g.best_throw:
            g.best_throw = pts

        if on_door:
            g.door_snow += lbs
            g.door_hits += 1
            if g.state == "pushing":
                # Packing fresh snow against the door shoves him back a bit!
                pushback = 0.07 if g.push_elapsed < 12.0 else 0.03
                g.push_progress = max(0.06, g.push_progress - pushback)
                g.door_rattle = 0.25
                show_toast("PACKED THE DOOR! +" + str(pts) + " LBS!", 0x5cf2ff, 1.1)
            else:
                show_toast("DOOR BARRICADE! +" + str(pts) + " LBS!", 0xffe066, 1.1)
        elif hit_car:
            g.car_hits += 1
            show_toast("CAR SPLAT! +" + str(pts) + " LBS!", 0xff70a6, 1.1)
        else:
            show_toast("+" + str(pts) + " LBS ON DRIVEWAY!", 0x6bff8c, 0.9)

        # FIRST HIT triggers the Neighbor Glare Zoom-In!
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
            show_toast("OVERSHOT! AIM AT HIS DOOR!", 0xffb84d, 0.95)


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


def trigger_door_shove(loud=False):
    g.shove_count += 1
    g.shove_pulse = 1.0
    g.door_rattle = 0.30
    g.house_sy = 0.22 if loud else 0.12
    g.house_sx = (0.18 if (g.shove_count % 2 == 0) else -0.18)
    g.house_rz = (1.8 if (g.shove_count % 2 == 0) else -1.8)
    g.cam_shake = max(g.cam_shake, 0.28 if loud else 0.12)
    g.stomp_word = PUSH_WORDS[g.shove_count % len(PUSH_WORDS)]
    g.stomp_word_t = 0.52
    sfx("stomp", 0.85 if loud else 0.55)

    # Snow parts & sprays outward from the doorway!
    for _ in range(10 if loud else 6):
        g.parts.append([
            DOOR_X + (rnd(1.0) - 0.5) * 1.7,
            0.7 + rnd(1.4),
            DOOR_WALL_Z + 0.5 + g.door_open * 1.1,
            (rnd(1.0) - 0.5) * 3.4,
            1.1 + rnd(2.2),
            1.4 + rnd(2.6),
            0.45 + rnd(0.35),
            0.16 + rnd(0.12),
        ])


def update_door_piles(d=0.0):
    # Smoothly move, part, and slowly settle snow piles in front of his door as he forces it open!
    for p in g.piles:
        if not p[7]:
            continue
        if d > 0.0:
            # Slowly sink/settle snow at his door so it doesn't float or look weird in the final cutscene
            sink_rate = 0.22 + 0.55 * g.door_open
            p[11] = max(0.0, p[11] - d * sink_rate)
            if p[11] <= 0.05:
                p[4] = max(0.16, p[4] - d * 0.14)
        ox, oz, base_y, push_base = p[9], p[10], p[11], p[12]
        part_side = p[8]
        # How much further the door has opened since this pile landed
        delta_open = max(0.0, g.door_open - push_base)
        # Proximity to door swing arc (centered around DOOR_X, DOOR_WALL_Z + 0.75)
        dist_x = abs(ox - DOOR_X)
        in_arc = clamp(1.0 - dist_x / 2.2, 0.15, 1.0)
        z_factor = clamp(1.0 - max(0.0, oz - (-3.6)) / 1.4, 0.2, 1.0)
        push = delta_open * in_arc * z_factor

        # Part sideways and push forward off the porch as the door swings out!
        jiggle = math.sin(g.timer * 38.0 + ox * 4.0) * 0.06 * g.door_rattle
        p[0] = ox + part_side * push * 1.35 + jiggle
        p[2] = oz + push * 1.75
        # Settle down if pushed off the porch edge (z > -3.4)
        drop = 0.42 * clamp((p[2] - (-3.5)) / 0.7, 0.0, 1.0) if base_y >= 0.48 else 0.0
        p[1] = max(0.0, base_y - drop)


def fury_rating(score, door_snow):
    total = score + door_snow // 2
    if total >= 280:
        return "SNOWED IN TIL JULY!"
    if total >= 210:
        return "MOVING OUT OF STATE!"
    if total >= 150:
        return "CALLING THE MAYOR!"
    if total >= 95:
        return "HOA LAWSUIT FILED!"
    if total >= 50:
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

    # Decay house shake & door rattle back to rest
    g.house_sy = lerp(g.house_sy, 0.0, min(1.0, d * 14.0))
    g.house_sx = lerp(g.house_sx, 0.0, min(1.0, d * 12.0))
    g.house_rz = lerp(g.house_rz, 0.0, min(1.0, d * 12.0))
    g.shove_pulse = max(0.0, g.shove_pulse - d * 3.8)
    g.door_rattle = max(0.0, g.door_rattle - d * 2.5)


def update_player(d):
    g.scoop_anim = max(0.0, g.scoop_anim - d)
    g.throw_anim = max(0.0, g.throw_anim - d)
    g.bump_cd = max(0.0, g.bump_cd - d)

    mx = (1.0 if btn(1) else 0.0) - (1.0 if btn(0) else 0.0)
    mz = (1.0 if btn(3) else 0.0) - (1.0 if btn(2) else 0.0)

    if g.charging:
        # While charging throw: W/S steers throw aim along Z (up toward his door, down his driveway!)
        g.aim_z = clamp(g.aim_z + mz * 1.75 * d, -1.0, 1.0)
        g.pyaw = 90.0 + g.aim_z * 32.0
        g.power += g.power_dir * 1.22 * d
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
    g.moving = False
    if mx != 0.0 or mz != 0.0:
        ln = math.sqrt(mx * mx + mz * mz)
        mx /= ln
        mz /= ln
        spd = 5.5 if g.has_snow else 6.8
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
        g.moving = True
        g.pyaw = math.degrees(math.atan2(mx, -mz)) % 360.0
    elif g.has_snow:
        # Gently turn toward neighbor's door/driveway when stopped with a full shovel
        g.pyaw = 78.0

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

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "pre"
            g.phase_t = 0.0
        return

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
            show_toast("HE'S STOMPING TO THE DOOR! BLOCK IT!", 0xffe066, 1.7)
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
            g.power = 0.0
            g.state = "door_cutscene"
            g.phase_t = 0.0
            g.cut_thud2 = False
            g.door_open = 0.04
            g.push_progress = 0.04
            g.push_elapsed = 0.0
            sfx("door")
            trigger_door_shove(loud=True)
        return

    if g.state == "door_cutscene":
        # Cutscene: he tries to open the door, gets furious it's full of snow,
        # and starts pushing so the snow begins to shift and part!
        has_barricade = g.door_snow > 0
        if g.phase_t < 1.15:
            # Rattling & trying to yank/push the door open against the snow
            if not g.cut_thud2 and g.phase_t >= 0.58:
                g.cut_thud2 = True
                trigger_door_shove(loud=True)
            max_crack = 0.09 if has_barricade else 0.22
            g.door_open = max_crack * (0.45 + 0.55 * abs(math.sin(g.phase_t * 11.0)))
        else:
            # Starts leaning into the door and forcing snow to part!
            u = clamp((g.phase_t - 1.15) / (DOOR_CUT_DUR - 1.15), 0.0, 1.0)
            target_open = lerp(0.08, 0.16 if g.door_snow >= 35 else (0.24 if has_barricade else 0.38), u)
            g.door_open = target_open
            g.shove_cd -= d
            if g.shove_cd <= 0.0:
                g.shove_cd = 0.55
                trigger_door_shove(loud=False)

        update_door_piles(d)

        if g.phase_t >= DOOR_CUT_DUR:
            g.state = "pushing"
            g.phase_t = 0.0
            g.push_progress = g.door_open
            g.shove_cd = 0.55
            show_toast("HE'S PUSHING THROUGH! KEEP SHOVELING!", 0xffe066, 1.8)
        return

    if g.state == "pushing":
        # Player can KEEP SHOVELING while neighbor forces his way out!
        update_player(d)
        g.push_elapsed += d

        # More snow at the door = much slower push, with gentle rage ramp so round always ends
        rage_ramp = 1.0 + g.push_elapsed * 0.065
        resistance = 1.0 + g.door_snow * 0.036
        push_rate = max(0.032, (0.32 / resistance) * rage_ramp)
        g.push_progress = clamp(g.push_progress + push_rate * d, 0.0, 1.0)

        g.shove_cd -= d
        if g.shove_cd <= 0.0 and g.push_progress < 0.98:
            g.shove_cd = lerp(0.78, 0.42, g.push_progress)
            trigger_door_shove(loud=False)

        g.door_open = clamp(g.push_progress + g.shove_pulse * 0.035, 0.0, 1.0)
        update_door_piles(d)

        if g.push_progress >= 1.0:
            g.door_open = 1.0
            update_door_piles()
            g.charging = False
            g.power = 0.0
            g.state = "caught"
            g.phase_t = 0.0
            g.cam_shake = 0.9
            sfx("door")
            show_toast("I JUST SHOVELED THAT!!", 0xff4c4c, 2.2)
            g.house_sy = 0.50
            g.house_rz = -5.0
            spawn_snow_burst(DOOR_X, 1.2, DOOR_WALL_Z + 1.4, count=22, spread=4.4)
        return

    if g.state == "caught":
        g.door_open = 1.0
        update_door_piles(d)
        if g.phase_t >= CAUGHT_DUR:
            g.state = "over"
            g.phase_t = 0.0
            g.score = int(clamp(g.score, 0, 6000))
            if g.score > g.best_score:
                g.best_score = g.score
            if challenge_mode() and not g.submitted:
                g.submitted = True
                challenge_submit(g.score, fmt_detail(str(g.score) + " LBS"))
        return

    if g.state == "over":
        update_door_piles(d)
        if not challenge_mode() and g.phase_t > 0.55 and (btnp(4) or keyp("space") or keyp("enter") or mouse_btnp(0)):
            setup_round(False)
            g.state = "pre"
            sfx("scoop", 0.6)


# ============================================================================
# 3D SCENE RENDERING
# ============================================================================

def draw_blocky_drift(dx, dz, sz, mega, rot_deg):
    # Square/blocky layered snowbank on YOUR driveway!
    base_w = sz * 1.42
    base_h = sz * 0.44
    base_d = sz * 1.32
    col_base = 0xe4effa if not mega else 0xedf6ff
    col_top = 0xf4f9ff if not mega else 0xffffff

    # Main square bottom block
    cube(dx, base_h * 0.5, dz, base_w, base_h, base_d, col_base, ry=rot_deg)
    # Stepped blocky upper layer
    top_w = base_w * 0.72
    top_h = sz * 0.34
    top_d = base_d * 0.72
    cube(dx - 0.08, base_h + top_h * 0.42, dz - 0.06, top_w, top_h, top_d, col_top, ry=rot_deg)
    # Small side snow block for chunky snowbank silhouette
    cube(dx + base_w * 0.36, base_h * 0.35, dz + base_d * 0.26, base_w * 0.42, base_h * 0.70, base_d * 0.46, 0xdce9f7, ry=rot_deg)

    if mega and sz > 0.95:
        # Chunky crown snow cube + sparkling ice crystal indicator on mega drifts
        cube(dx - 0.05, base_h + top_h + sz * 0.10, dz - 0.04, top_w * 0.52, sz * 0.22, top_d * 0.52, 0xffffff, ry=rot_deg)
        sp = 0.11 + 0.04 * math.sin(t() * 6.0 + dx)
        cube(dx - 0.05, base_h + top_h + sz * 0.36, dz - 0.04, sp, sp, sp, 0x8be9ff, ry=t() * 90.0)


def draw_door_target_beacon():
    if g.state not in ("pre", "frenzy", "pushing"):
        return
    pulse = 0.5 + 0.5 * math.sin(t() * 6.5)
    col = 0xffe066 if pulse > 0.5 else 0x5cf2ff
    # Glowing square target frame on his front porch so player knows to aim at his door!
    y = 0.54
    cx, cz = DOOR_X, -4.25
    cube(cx, y, cz + 0.95, 2.5, 0.05, 0.12, col)
    cube(cx, y, cz - 0.85, 2.5, 0.05, 0.12, col)
    cube(cx - 1.25, y, cz + 0.05, 0.12, 0.05, 1.85, col)
    cube(cx + 1.25, y, cz + 0.05, 0.12, 0.05, 1.85, col)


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
        scol = 0xff4444 if i % 2 == 0 else 0xffd040
        cube(0.0, 0.07, sz, 0.24, 0.10, 1.25, scol)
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

    # Porch target zone beacon
    draw_door_target_beacon()

    # NEIGHBOR'S SHINY RED SEDAN parked on his driveway
    draw_neighbor_car()

    # Blocky scoopable snowdrifts on YOUR side
    for dr in g.drifts:
        draw_blocky_drift(dr[0], dr[1], dr[2], dr[3], dr[4])

    # Persistent blocky snow mounds piled onto neighbor's door & driveway!
    for p in g.piles:
        px, py, pz, sx, sy, sz, on_drv, on_door = p[0], p[1], p[2], p[3], p[4], p[5], p[6], p[7]
        col1 = 0xffffff if (on_drv or on_door) else 0xdde8f2
        col2 = 0xeef6ff if (on_drv or on_door) else 0xd2dfec
        cube(px, py + sy * 0.5, pz, sx, sy, sz, col1)
        cube(px + sx * 0.16, py + sy + sy * 0.22, pz - sz * 0.10, sx * 0.68, sy * 0.48, sz * 0.68, col2)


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


def draw_neighbor_face(fx, fy, fz, rage=1.0, on_porch=False, pushing=False):
    # Furious neighbor model: glaring through window, straining to push door, or storming out!
    shake_x = math.sin(t() * 44.0) * 0.04 * rage
    shake_y = abs(math.sin(t() * 26.0)) * 0.05 * rage
    lean_z = 0.14 if pushing else 0.0
    x = fx + shake_x
    y = fy + shake_y
    z = fz + lean_z

    # Body (angry maroon bathrobe or sweater)
    body_rx = 18.0 if pushing else 0.0
    cube(x, y - 0.62, z - (0.08 if pushing else 0.0), 0.95, 1.1, 0.55, 0x7c2230, rx=body_rx)
    # Head (flushed redder when pushing hard!)
    head_col = 0xf4a892 if pushing else 0xf2c2a2
    cube(x, y + 0.22, z, 0.72, 0.72, 0.62, head_col)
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
    cube(x - 0.17, y + 0.38, z + 0.35, 0.26, 0.09, 0.08, 0x3b2618, rz=-28.0)
    cube(x + 0.17, y + 0.38, z + 0.35, 0.26, 0.09, 0.08, 0x3b2618, rz=28.0)
    # Red angry nose & mustache
    cube(x, y + 0.14, z + 0.35, 0.14, 0.14, 0.12, 0xe86a60)
    cube(x, y + 0.03, z + 0.34, 0.44, 0.11, 0.08, 0x4a3222)
    # Yelling / gritting mouth
    mh = 0.18 if (on_porch or pushing) else 0.09
    cube(x, y - 0.08, z + 0.33, 0.28, mh, 0.07, 0x2a0c0c)

    if pushing:
        # Legs braced + both arms thrust forward pushing the door & snow!
        heave = math.sin(t() * 14.0) * 0.08 + g.shove_pulse * 0.14
        cube(x - 0.24, y - 1.42, z - 0.18, 0.28, 0.72, 0.32, 0x2b364a)
        cube(x + 0.24, y - 1.42, z - 0.18, 0.28, 0.72, 0.32, 0x2b364a)
        # Forward pushing arms & hands
        cube(x - 0.48, y - 0.28, z + 0.38 + heave, 0.24, 0.24, 0.78, 0x7c2230)
        cube(x + 0.48, y - 0.28, z + 0.38 + heave, 0.24, 0.24, 0.78, 0x7c2230)
        cube(x - 0.48, y - 0.28, z + 0.80 + heave, 0.22, 0.22, 0.20, 0xf2c2a2)
        cube(x + 0.48, y - 0.28, z + 0.80 + heave, 0.22, 0.22, 0.20, 0xf2c2a2)
    elif on_porch:
        # Legs + furiously waving arms + shaking broomstick!
        wave = math.sin(t() * 22.0) * 35.0
        cube(x - 0.22, y - 1.45, z, 0.28, 0.72, 0.32, 0x2b364a)
        cube(x + 0.22, y - 1.45, z, 0.28, 0.72, 0.32, 0x2b364a)
        cube(x - 0.62, y - 0.15, z + 0.2, 0.24, 0.75, 0.24, 0x7c2230, rx=-55.0 + wave, rz=22.0)
        cube(x + 0.62, y - 0.15, z + 0.2, 0.24, 0.75, 0.24, 0x7c2230, rx=-75.0 - wave, rz=-22.0)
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
    cube(wx, wy, wz, 2.6, 2.0, 0.24, 0x4a3424, rz=rz)
    win_col = 0xffe07d if g.neighbor_awake else 0x5d7694
    cube(wx, wy, wz + 0.04, 2.25, 1.68, 0.16, win_col, rz=rz)
    curt_w = 0.26 if g.neighbor_awake else 0.92
    cube(wx - 1.08 + curt_w * 0.5, wy, wz + 0.12, curt_w, 1.68, 0.08, 0x8f2c38, rz=rz)
    cube(wx + 1.08 - curt_w * 0.5, wy, wz + 0.12, curt_w, 1.68, 0.08, 0x8f2c38, rz=rz)

    # Draw angry neighbor glaring right in the window during "glare" (and briefly early frenzy)!
    if g.state == "glare" or (g.state == "frenzy" and g.time_left > FRENZY_TIME - 1.2):
        draw_neighbor_face(wx, wy + 0.05, wz + 0.06, rage=1.5 if g.state == "glare" else 1.0, on_porch=False)

    # FRONT DOOR (x ~ hx + 1.6 = 8.0, z = hz + 3.35 = -5.15)
    dx = hx + 1.6
    dy = 1.85 + hy
    dz = hz + 3.35
    # Door frame & interior hallway
    cube(dx, dy, dz, 1.9, 3.1, 0.22, 0x3b281c, rz=rz)
    hall_col = 0x4a3c32 if g.state in ("door_cutscene", "pushing", "caught", "over") else 0x1a1418
    cube(dx, dy, dz + 0.05, 1.55, 2.85, 0.16, hall_col, rz=rz)

    # Swinging red front door!
    rattle_ang = math.sin(t() * 48.0) * 5.0 * g.door_rattle
    if g.door_open > 0.015:
        ang = g.door_open * 105.0 + rattle_ang
        rad = math.radians(ang)
        # Pivot on right hinge
        hinge_x = dx + 0.78
        door_cx = hinge_x - math.cos(rad) * 0.78
        door_cz = dz + 0.12 + math.sin(rad) * 0.78
        cube(door_cx, dy, door_cz, 1.54, 2.84, 0.14, 0xb82e2e, ry=-ang)
        # Gold doorknob swinging with door
        knob_x = hinge_x - math.cos(rad) * 1.30
        knob_z = dz + 0.12 + math.sin(rad) * 1.30 + 0.09
        sphere(knob_x, dy - 0.1, knob_z, 0.09, 0xffd24d)
    else:
        dcol = 0xd93838 if (g.state == "frenzy" and g.time_left < 5.0 and int(t() * 12) % 2 == 0) else 0xb82e2e
        cube(dx, dy, dz + 0.12, 1.54, 2.84, 0.14, dcol, rz=rz)
        sphere(dx - 0.52, dy - 0.1, dz + 0.24, 0.10, 0xffd24d)

    # Porch light above door (flashes red during frenzy & pushing!)
    flashing = g.state in ("frenzy", "door_cutscene", "pushing") and int(t() * 8) % 2 == 0
    lcol = 0xff4444 if flashing else 0xfff0a0
    sphere(dx, dy + 1.75, dz + 0.28, 0.22, lcol)

    # Neighbor pushing his way through the door & snow!
    if g.state in ("door_cutscene", "pushing"):
        emerge = lerp(-0.12, 1.05, g.door_open)
        draw_neighbor_face(
            dx - 0.18 + g.door_open * 0.16,
            2.12,
            dz + 0.22 + emerge,
            rage=1.7,
            on_porch=False,
            pushing=True,
        )
    elif g.state in ("caught", "over"):
        draw_neighbor_face(dx, 2.15, dz + 1.50, rage=1.8, on_porch=True)


def draw_player():
    rad = math.radians(g.pyaw)
    fx, fz = math.sin(rad), -math.cos(rad)
    rx, rz = math.cos(rad), math.sin(rad)

    def pt(lr, lu, lf):
        return (g.px + lr * rx + lf * fx, lu, g.pz + lr * rz + lf * fz)

    bob = abs(math.sin(g.walk_t)) * 0.06 if g.moving else 0.0

    # Shadow
    cyl(g.px, 0.04, g.pz, 0.55, 0.02, 0x8ea4bc)

    # Tier-2 articulated player rig facing g.pyaw (pyx_char uses yaw=180-g.pyaw)
    if g.scoop_anim > 0.0:
        arms = (-0.20, 0.72, 0.44, 0.22, 0.60, 0.62)
    elif g.throw_anim > 0.0:
        arms = (-0.20, 1.16, 0.52, 0.22, 1.24, 0.70)
    elif g.charging:
        drop = g.power * 0.18
        arms = (-0.20, 0.92 - drop, 0.36, 0.22, 0.78 - drop, 0.50)
    else:
        arms = (-0.20, 0.92, 0.42, 0.22, 0.82, 0.56)

    expr = "strain" if g.charging else ("happy" if g.throw_anim > 0.0 else ("shock" if g.state in ("caught", "over") else ("angry" if g.state in ("frenzy", "pushing") else "neutral")))
    draw_person(
        g.px, 0.0, g.pz,
        yaw=180.0 - g.pyaw,
        scale=1.16,
        walk_t=g.walk_t,
        walk_amp=0.85 if g.moving else 0.0,
        expr=expr,
        skin=0xf2c6a6,
        hair=0x2868c8,
        hair_style="beanie",
        shirt=0xf27d24,
        collar=0xe8eef6,
        pants=0x26344a,
        shoes=0x18202c,
        arm_pose=arms,
    )

    # Snow shovel held in front!
    sh_up = 0.65 if g.scoop_anim > 0.0 else (1.35 if g.throw_anim > 0.0 else 0.92 - g.power * 0.25)
    sh_fwd = 0.95 if g.throw_anim > 0.0 else 0.78
    # Handle
    x, y, z = pt(0.24, sh_up + 0.22 + bob, sh_fwd * 0.62)
    cube(x, y, z, 0.09, 0.09, 1.15, 0x8a582e, rx=20.0 - g.power * 28.0, ry=g.pyaw)
    # Shovel blade (bright red plastic)
    x, y, z = pt(0.24, sh_up + bob, sh_fwd + 0.32)
    cube(x, y, z, 0.64, 0.10, 0.54, 0xd93636, rx=-15.0 + g.power * 20.0, ry=g.pyaw)

    # Chunky square block of snow on the shovel when holding snow!
    if g.has_snow:
        sx, sy, sz = pt(0.24, sh_up + 0.24 + bob, sh_fwd + 0.34)
        sr = 0.46 + (g.snow_lbs / 20.0) * 0.22
        cube(sx, sy, sz, sr, sr * 0.78, sr, 0xffffff, ry=g.pyaw)


def draw_throw_preview():
    if not g.charging or not g.has_snow:
        return
    ex, ez, peak, dur = throw_target(g.power)
    sx, sy, sz = g.px + 0.65, 1.15, g.pz

    on_door = is_door_zone(ex, ez)
    on_drv = is_driveway(ex, ez)
    acol = 0x5cf2ff if on_door else (0x5eff9a if on_drv else 0xffa63b)

    # Parabolic arc dots
    for i in range(1, 10):
        u = i / 10.0
        ax = lerp(sx, ex, u)
        az = lerp(sz, ez, u)
        ay = lerp(sy, 0.45 if on_door else 0.2, u) + 4.0 * peak * u * (1.0 - u)
        cube(ax, ay, az, 0.20, 0.20, 0.20, acol)

    # Landing reticle on ground / porch
    ry = 0.54 if (on_door and ez < -3.4) else 0.08
    cube(ex, ry, ez, 1.45, 0.07, 1.45, acol)
    cube(ex, ry + 0.03, ez, 0.85, 0.07, 0.85, 0x202636)


def draw_flying_and_particles():
    for fb in g.flying:
        sx, sy, sz, ex, ez, peak, ft, dur, lbs = fb
        u = clamp(ft / dur, 0.0, 1.0)
        x = lerp(sx, ex, u)
        z = lerp(sz, ez, u)
        y = lerp(sy, 0.35, u) + 4.0 * peak * u * (1.0 - u)
        s = 0.52 + (lbs / 20.0) * 0.24
        cube(x, y, z, s, s * 0.82, s, 0xffffff, rx=u * 260.0, ry=u * 180.0)
        # Shadow on ground underneath flying snow
        cube(x, 0.06, z, s * 0.9, 0.02, s * 0.9, 0x222834)

    for p in g.parts:
        s = p[7]
        cube(p[0], p[1], p[2], s, s, s, 0xffffff)

    for fl in g.flakes:
        cube(fl[0], fl[1], fl[2], 0.09, 0.09, 0.09, 0xffffff)


def update_camera():
    d_cam = min(0.05, dt())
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
        k = min(1.0, d_cam * 14.0)
    elif g.state == "door_cutscene":
        # Close-up angled shot on his front door & snow barricade as he tries to force it open!
        want_pos = [DOOR_X - 2.6, 3.2, DOOR_WALL_Z + 5.5]
        want_tgt = [DOOR_X - 0.1, 1.75, DOOR_WALL_Z + 0.65]
        want_fov = 44.0
        k = min(1.0, d_cam * 9.5)
    elif g.state in ("caught", "over"):
        # Zoom onto the front porch as he storms out the door!
        want_pos = [DOOR_X - 2.2, 3.2, DOOR_WALL_Z + 5.8]
        want_tgt = [DOOR_X, 2.0, DOOR_WALL_Z + 0.7]
        want_fov = 46.0
        k = min(1.0, d_cam * 7.5)
    elif g.state == "pushing":
        # Street view shifted slightly right so you see BOTH your yard AND him pushing through the door!
        want_pos = [0.2 + g.px * 0.12, 11.2, 17.2]
        want_tgt = [1.3 + g.px * 0.10, 1.4, -1.5]
        want_fov = 52.0
        k = min(1.0, d_cam * 7.0)
    else:
        # Zoomed-out third-person suburban street view showing both driveways & neighbor's house!
        want_pos = [-0.4 + g.px * 0.12, 11.4, 17.6]
        want_tgt = [0.6 + g.px * 0.10, 1.3, -1.0]
        want_fov = 52.0
        k = min(1.0, d_cam * 9.0)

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
        ui_verb_flash("SCOOP IT!", "BURY THE NEIGHBOR'S DOOR!", g.verb_t / 0.9)
        return

    if g.state == "title":
        banner("NEIGHBOR SUCKS", 26, 0xffe066)
        rect(18, 54, 284, 102, 0xd410182b)
        rect(18, 54, 284, 2, 0xff5a5a)
        ctext("AIM SNOW AT HIS FRONT DOOR!", 62, 0x5cf2ff)
        ctext("WASD / ARROWS: MOVE (STAY ON YOUR SIDE!)", 80, 0xffffff, small=True)
        ctext("SPACE: SCOOP -> HOLD & RELEASE TO THROW!", 92, 0xffe066, small=True)
        ctext("HOLD W/S WHILE CHARGING TO AIM AT HIS DOOR!", 104, 0x5cf2ff, small=True)
        ctext("PILE SNOW ON HIS DOOR TO SLOW HIS ESCAPE!", 118, 0xffb8b8, small=True)
        ctext("KEEP SHOVELING WHILE HE PUSHES THROUGH!", 130, 0x6bff8c, small=True)
        ctext("MEGA SNOW BLOCKS = BIGGER SCOOPS!", 143, 0xffe066, small=True)
        if g.best_score > 0:
            ctext("BEST: " + str(g.best_score) + " LBS", 164, 0xffd040)
        if int(t() * 2.5) % 2 == 0:
            banner("PRESS SPACE TO SHOVEL!", 190, 0x6bff8c)
        return

    # Top-left: Total Snow Landed + Door Barricade Snow
    rect(4, 4, 144, 30, 0xcc10182b)
    text("SNOW: " + str(g.score) + " LBS", 9, 7, 0x6bff8c)
    dcol = 0x5cf2ff if g.door_snow > 0 else 0xc8d8f0
    text("AT DOOR: " + str(g.door_snow) + " LBS", 9, 21, dcol, small=True)

    # Top-right: Neighbor status / Stomp Countdown / Door Push Progress
    rect(152, 4, 164, 30, 0xcc10182b)
    if g.state == "pre":
        text("NEIGHBOR: INSIDE", 158, 8, 0xc8d8f0, small=True)
        text("AIM AT HIS DOOR!", 158, 19, 0xffe066, small=True)
    elif g.state == "glare":
        text("!!! HE SAW YOU !!!", 162, 13, 0xff4444)
    elif g.state == "frenzy":
        prog = 1.0 - clamp(g.time_left / FRENZY_TIME, 0.0, 1.0)
        tcol = 0xff4444 if g.time_left < 5.0 else 0xffe066
        text("STOMPING TO DOOR  " + fmt1(g.time_left) + "S", 157, 8, tcol, small=True)
        rect(157, 19, 152, 9, 0x262d40)
        pw = int(150 * prog)
        if pw > 0:
            rect(158, 20, pw, 7, 0xff4444 if prog > 0.72 else 0xff9838)
        rect(156 + pw, 18, 4, 11, 0xffffff)
    elif g.state == "door_cutscene":
        if g.door_snow > 0:
            text("DOOR SNOWED IN!!", 166, 13, 0x5cf2ff)
        else:
            text("AT THE FRONT DOOR!", 162, 13, 0xff6b57)
    elif g.state == "pushing":
        pct = int(clamp(g.push_progress, 0.0, 1.0) * 100)
        pcol = 0xff4444 if pct > 72 else 0xffe066
        text("PUSHING DOOR!  " + str(pct) + "%", 157, 8, pcol, small=True)
        rect(157, 19, 152, 9, 0x262d40)
        pw = int(150 * clamp(g.push_progress, 0.0, 1.0))
        if pw > 0:
            rect(158, 20, pw, 7, 0xff4444 if pct > 72 else 0x5cf2ff)
        rect(156 + pw, 18, 4, 11, 0xffffff)
    else:
        text("HE BROKE OUT! BUSTED!", 157, 13, 0xff4c4c, small=True)

    # Comic "STOMP!" / "UNNGH!" indicator over his house / door!
    if g.state in ("frenzy", "door_cutscene", "pushing") and g.stomp_word_t > 0.0:
        sx = 220 + int(g.house_sx * 16)
        sy = 46 - int(g.house_sy * 18)
        rect(sx - 4, sy - 2, len(g.stomp_word) * 7 + 8, 15, 0xd83a1014)
        text(g.stomp_word, sx, sy, 0xffe066)

    # Glare zoom-in comic bars
    if g.state == "glare":
        rect(0, 0, 320, 26, 0xff090c14)
        rect(0, 206, 320, 34, 0xff090c14)
        banner("HEY!! MY DRIVEWAY!!", 214, 0xff4444)
        return

    # Door Cutscene letterbox + dialogue!
    if g.state == "door_cutscene":
        rect(0, 0, 320, 24, 0xff090c14)
        rect(0, 204, 320, 36, 0xff090c14)
        if g.phase_t < 1.15:
            if g.door_snow > 0:
                banner("WHO BURIED MY DOOR?!", 212, 0xff5a5a)
            else:
                banner("I'M COMING OUT THERE!!", 212, 0xff5a5a)
        else:
            if g.door_snow > 0:
                banner("HE'S PUSHING! KEEP SHOVELING!", 212, 0x5cf2ff)
            else:
                banner("HE'S FORCING THE DOOR!", 212, 0xffe066)
        return

    if g.state == "caught":
        rect(0, 206, 320, 34, 0xd8090c14)
        banner("I JUST SHOVELED THAT!!", 214, 0xff4444)
        return

    # Bottom HUD during active play (including while he's pushing through!):
    if g.state in ("pre", "frenzy", "pushing"):
        if g.charging:
            rect(56, 196, 208, 36, 0xd810182b)
            ex, ez, _, _ = throw_target(g.power)
            on_door = is_door_zone(ex, ez)
            on_drv = is_driveway(ex, ez)
            if on_door:
                ctext("DOOR TARGET! RELEASE SPACE!", 200, 0x5cf2ff, small=True)
                pcol = 0x5cf2ff
            elif on_drv:
                ctext("ON DRIVEWAY! RELEASE SPACE!", 200, 0x5eff9a, small=True)
                pcol = 0x5eff9a
            else:
                ctext("THROW POWER (RELEASE SPACE!)", 200, 0xffe066, small=True)
                pcol = 0xffa63b
            rect(72, 211, 176, 11, 0x222c42)
            pw = int(174 * g.power)
            if pw > 0:
                rect(73, 212, pw, 9, pcol)
            ctext("HOLD W/S TO AIM UP AT DOOR", 225, 0xc8d8f0, small=True)
        elif g.has_snow:
            rect(48, 214, 224, 20, 0xc810281c)
            ctext("SHOVEL FULL (" + str(g.snow_lbs) + " LBS) - HOLD SPACE TO AIM!", 221, 0x6bff8c, small=True)
        else:
            rect(58, 214, 204, 20, 0xc810182b)
            msg = "KEEP SHOVELING! SPACE TO SCOOP!" if g.state == "pushing" else "SHOVEL EMPTY - PRESS SPACE TO SCOOP!"
            ctext(msg, 221, 0xffe066, small=True)

    # Toast banner
    if g.toast_t > 0.0 and g.state not in ("over", "glare", "door_cutscene", "caught"):
        banner(g.toast, 44, g.toast_col)

    # Final Score Screen
    if g.state == "over":
        rect(24, 38, 272, 162, 0xe40d1424)
        rect(24, 38, 272, 3, 0xffd040)
        ctext("NEIGHBOR BROKE OUT!", 48, 0xff6b57)
        ctext("TOTAL SNOW: " + str(g.score) + " LBS", 72, 0x6bff8c)
        ctext("DOOR BARRICADE: " + str(g.door_snow) + " LBS  HELD: " + fmt1(g.push_elapsed) + "S", 92, 0x5cf2ff, small=True)
        ctext("SCOOPS: " + str(g.scoops_hit) + "  DOOR HITS: " + str(g.door_hits) + "  CAR: " + str(g.car_hits), 106, 0xffffff, small=True)
        ctext("BEST THROW: " + str(g.best_throw) + " LBS", 120, 0x8be9ff, small=True)
        ctext("RATING: " + fury_rating(g.score, g.door_snow), 136, 0xffe066)
        if g.best_score > 0:
            ctext("HIGH SCORE: " + str(g.best_score) + " LBS", 156, 0xc8d8f0, small=True)
        if not challenge_mode() and int(t() * 2.5) % 2 == 0:
            ctext("PRESS SPACE TO SHOVEL AGAIN", 178, 0xffe066)


def _draw():
    draw_world()
    update_camera()
    draw_throw_preview()
    draw_player()
    draw_flying_and_particles()
    draw_hud()
