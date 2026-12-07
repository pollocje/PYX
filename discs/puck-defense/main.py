# PUCK DEFENSE
# First-person comedy endurance game AS A URINAL PUCK looking straight up!
# Slide across the wet porcelain basin to stay centered under the wandering
# golden stream until the giant finishes — don't let the splash meter fill!
#
# Controls:
#   WASD / Arrows: Slide puck across the urinal basin
#   SPACE / ENTER: Start / Retry
import math

STREAM_DURATION = 45.0
BASIN_R = 1.45
HIT_R = 0.46        # Catch radius around puck center
PERFECT_R = 0.24    # Inner bullseye fizz zone

PHASES = [
    (0.0,  "STEADY FLOW",     "WARM UP THOSE MINTY EDGES!"),
    (8.0,  "CHECKING PHONE",  "HE'S SCROLLING - WATCH THE DRIFT!"),
    (16.0, "THE SHIVERS!",    "BRRR! COLD BATHROOM TILE!"),
    (24.0, "INCOMING SNEEZE", "HOLD ON TO YOUR PORCELAIN!"),
    (32.0, "TURBO VORTEX",    "MAXIMUM PRESSURE SWIRL!"),
    (39.0, "FINAL DRIBBLE!",  "SURVIVE THE LAST 6 SECONDS!"),
]

try:
    key("w")
    HAS_KEY = True
except NameError:
    HAS_KEY = False

try:
    challenge_mode()
    HAS_CHALLENGE = True
except NameError:
    HAS_CHALLENGE = False


class Obj:
    pass


g = Obj()
g.best_score = 0


def clamp(v, lo, hi):
    if v < lo:
        return lo
    if v > hi:
        return hi
    return v


def lerp(a, b, f):
    return a + (b - a) * f


def smoothstep(u):
    u = clamp(u, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


CUTSCENE_DUR = 6.4


def fmt1(v):
    n = int(round(max(0.0, v) * 10.0))
    return str(n // 10) + "." + str(n % 10)


def center_text(s, y, col, small=False):
    cw = 4 if small else 7
    x = 160 - (len(s) * cw) // 2
    text(s, x + 1, y + 1, 0x090d14, small=small)
    text(s, x, y, col, small=small)


def show_banner(msg, sub, col, dur=1.7):
    g.ban_msg = msg
    g.ban_sub = sub
    g.ban_col = col
    g.ban_t = t()
    g.ban_dur = dur


def reset_particles():
    g.bubbles = []   # [x, y, z, vx, vy, vz, life, max_life, col, r]


def spawn_bubble(x, y, z, vx, vy, vz, life, col, r):
    if len(g.bubbles) >= 70:
        g.bubbles.pop(0)
    g.bubbles.append([x, y, z, vx, vy, vz, life, life, col, r])


def start_game():
    if HAS_CHALLENGE and challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "play"
    g.elapsed = 0.0
    g.time_left = STREAM_DURATION
    g.phase_idx = 0
    g.phase_name = PHASES[0][1]

    # Puck physics on wet porcelain
    g.px = 0.0
    g.pz = 0.0
    g.vx = 0.0
    g.vz = 0.0

    # Stream landing target (tx, tz) and smoothed visual aim
    g.tx = 0.0
    g.tz = 0.0
    g.stream_seed = rnd(6.28)
    g.sneeze_fired = False
    g.sneeze_t = 0.0
    g.sneeze_dir = 1.0 if rnd(1.0) > 0.5 else -1.0
    g.stream_thick = 1.0

    # Catching, streak, splash & scoring
    g.catching = True
    g.perfect = False
    g.dist_err = 0.0
    g.caught_time = 0.0
    g.catch_pct = 100.0
    g.streak_time = 0.0
    g.streak_mult = 1.0
    g.best_mult = 1.0
    g.last_tier = 1
    g.splash_meter = 0.0   # 0..100 (100 = floor flooded -> fail!)
    g.score = 0
    g.live_pts = 0.0
    g.won = False
    g.submitted = False
    g.over_t = 0.0

    # Audio & juice timers
    g.fizz_acc = 0.0
    g.splash_acc = 0.0
    g.part_acc = 0.0
    g.shake = 0.0
    g.flash = 0.0
    g.flash_col = 0x70f8d8
    g.flush_t = 0.0
    reset_particles()

    music("bgm", 0.42)
    show_banner("PHASE 1: " + PHASES[0][1], PHASES[0][2], 0x70f8d8, 1.8)


def start_cutscene():
    g.state = "cutscene"
    g.cut_t = 0.0
    g.cut_whoosh = False
    g.px = 0.0
    g.pz = 0.0
    g.tx = 0.0
    g.tz = 0.0
    g.shake = 0.0
    g.flash = 0.0
    reset_particles()
    music("bgm", 0.30)


def finish_cutscene():
    g.state = "title"
    g.title_t = 0.0
    g.px = 0.0
    g.pz = 0.0
    g.tx = 0.0
    g.tz = 0.0
    music("bgm", 0.34)


def _init():
    stop_sounds()
    g.state = "cutscene"
    g.cut_t = 0.0
    g.cut_whoosh = False
    g.title_t = 0.0
    g.px = 0.0
    g.pz = 0.0
    g.tx = 0.0
    g.tz = 0.0
    g.stream_thick = 1.0
    g.catching = True
    g.perfect = True
    g.dist_err = 0.0
    g.elapsed = 0.0
    g.time_left = STREAM_DURATION
    g.phase_idx = 0
    g.phase_name = PHASES[0][1]
    g.sneeze_t = 0.0
    g.sneeze_dir = 1.0
    g.splash_meter = 0.0
    g.catch_pct = 100.0
    g.streak_mult = 1.0
    g.best_mult = 1.0
    g.score = 0
    g.won = False
    g.submitted = False
    g.over_t = 0.0
    g.shake = 0.0
    g.flash = 0.0
    g.flash_col = 0x70f8d8
    g.ban_msg = ""
    g.ban_sub = ""
    g.ban_col = 0xffffff
    g.ban_t = -10.0
    g.ban_dur = 1.0
    g.flush_t = 0.0
    reset_particles()
    music("bgm", 0.30)


def compute_score():
    # Scoring: Percentage of stream caught x streak multiplier (+ survival bonus)
    pct = g.catch_pct
    surv = clamp(g.elapsed / STREAM_DURATION, 0.0, 1.0)
    mult_score = pct * 10.0 * g.best_mult * (0.35 + 0.65 * surv)
    live_bonus = g.live_pts * 0.25
    win_bonus = 600.0 if g.won else 0.0
    return int(round(mult_score + live_bonus + win_bonus))


def finish_run(won):
    if g.state == "over":
        return
    g.state = "over"
    g.won = won
    g.over_t = t()
    music(None)
    if won:
        g.flush_t = 1.0
        sfx("flush", 0.95)
        g.flash = 0.45
        g.flash_col = 0x70f8d8
    else:
        sfx("fail", 0.95)
        g.shake = 0.45
        g.flash = 0.50
        g.flash_col = 0xff5248

    g.score = compute_score()
    if g.score > g.best_score:
        g.best_score = g.score

    if not g.submitted and HAS_CHALLENGE and challenge_mode():
        g.submitted = True
        detail = str(int(round(g.catch_pct))) + "% x" + fmt1(g.best_mult)
        challenge_submit(g.score, detail)


def update_stream_pattern(d):
    el = g.elapsed
    sd = g.stream_seed

    # Advance comedy phase announcements
    new_pi = 0
    for i in range(len(PHASES)):
        if el >= PHASES[i][0]:
            new_pi = i
    if new_pi != g.phase_idx:
        g.phase_idx = new_pi
        g.phase_name = PHASES[new_pi][1]
        sfx("phase", 0.72)
        pcol = 0xffe058 if new_pi < 4 else 0xff8858
        show_banner(PHASES[new_pi][1], PHASES[new_pi][2], pcol, 1.6)

    # Target trajectory per comedy phase (always inside BASIN_R * 0.85)
    g.stream_thick = 1.0
    if g.phase_idx == 0:
        # Gentle figure-8 warm-up
        u = el * 0.95 + sd
        wx = math.sin(u) * 0.82
        wz = math.sin(u * 2.0) * 0.48
        track_spd = 4.5
    elif g.phase_idx == 1:
        # Scrolling phone: wide lazy drift + periodic thumb-scroll bumps
        u = el * 1.15 + sd
        wx = math.sin(u * 0.85) * 1.02 + math.sin(el * 3.8) * 0.16
        wz = math.cos(u * 0.65) * 0.78 + math.sin(el * 2.9) * 0.14
        track_spd = 4.8
    elif g.phase_idx == 2:
        # The shivers: cold bathroom tile zig-zags!
        u = el * 1.35 + sd
        wx = math.sin(u) * 0.90 + math.sin(el * 7.5) * 0.28
        wz = math.cos(u * 1.2) * 0.72 + math.cos(el * 6.8) * 0.24
        track_spd = 6.2
    elif g.phase_idx == 3:
        # Incoming sneeze at 27.5s!
        if el < 26.8:
            # Leaning back inhaling ("AH... AH...")
            u = el * 1.25 + sd
            wx = math.sin(u) * 0.85
            wz = -0.35 + math.sin(el * 4.5) * 0.18
            track_spd = 5.0
        elif el < 28.4:
            if not g.sneeze_fired:
                g.sneeze_fired = True
                g.sneeze_t = 1.6
                sfx("sneeze", 0.95)
                g.shake = 0.26
                show_banner("A C H O O ! !", "HOLD THE LINE!!", 0xff6258, 1.3)
            # Violent sneeze whip across the basin!
            st = (el - 26.8) / 1.6
            wx = math.sin(st * math.pi * 2.5) * 1.16 * g.sneeze_dir
            wz = math.cos(st * math.pi * 2.0) * 0.85
            g.stream_thick = 1.28
            track_spd = 7.5
        else:
            u = el * 1.45 + sd
            wx = math.sin(u * 1.1) * 1.05
            wz = math.sin(u * 1.7) * 0.75
            track_spd = 5.8
    elif g.phase_idx == 4:
        # Turbo vortex spiral!
        g.stream_thick = 1.32
        rad = 0.62 + 0.48 * math.sin(el * 1.5)
        ang = el * 2.45 + sd
        wx = math.cos(ang) * rad
        wz = math.sin(ang) * rad * 0.88
        track_spd = 7.0
    else:
        # Final dribble: pulsing weak stream with cheeky last darts!
        pulse = 0.55 + 0.45 * math.sin(el * 5.2)
        g.stream_thick = 0.62 + 0.48 * pulse
        u = el * 1.85 + sd
        wx = math.sin(u) * 1.02 * (0.65 + 0.35 * math.cos(el * 3.1))
        wz = math.cos(u * 1.4) * 0.88
        track_spd = 6.5

    if g.sneeze_t > 0.0:
        g.sneeze_t = max(0.0, g.sneeze_t - d)

    # Keep stream inside circular basin rim
    rm = math.sqrt(wx * wx + wz * wz)
    max_r = BASIN_R * 0.84
    if rm > max_r:
        wx = wx * (max_r / rm)
        wz = wz * (max_r / rm)

    g.tx = lerp(g.tx, wx, min(1.0, d * track_spd))
    g.tz = lerp(g.tz, wz, min(1.0, d * track_spd))


def update_puck(d):
    # Smoothed controls matching upward-looking POV:
    #   Left/Right (A/D)  -> -X / +X
    #   Up/Down    (W/S)  -> -Z / +Z
    kx = 0.0
    kz = 0.0
    if HAS_KEY:
        if key("a") or key("left") or btn(0):
            kx -= 1.0
        if key("d") or key("right") or btn(1):
            kx += 1.0
        if key("w") or key("up") or btn(2):
            kz -= 1.0
        if key("s") or key("down") or btn(3):
            kz += 1.0
    else:
        kx = (1.0 if btn(1) else 0.0) - (1.0 if btn(0) else 0.0)
        kz = (1.0 if btn(3) else 0.0) - (1.0 if btn(2) else 0.0)

    if kx != 0.0 or kz != 0.0:
        kl = math.sqrt(kx * kx + kz * kz)
        kx /= kl
        kz /= kl
        # Smooth, controlled wet-porcelain glide (terminal speed = 42 / 10 = 4.2)
        accel = 42.0
        g.vx += kx * accel * d
        g.vz += kz * accel * d

    # Wet porcelain friction damping (crisp stop when keys released)
    damp = math.exp(-10.0 * d)
    g.vx *= damp
    g.vz *= damp

    # Clamp max slide speed
    sp = math.sqrt(g.vx * g.vx + g.vz * g.vz)
    max_sp = 4.2
    if sp > max_sp:
        g.vx *= max_sp / sp
        g.vz *= max_sp / sp

    g.px += g.vx * d
    g.pz += g.vz * d

    # Keep puck inside circular porcelain bowl (slide smoothly along rim!)
    r = math.sqrt(g.px * g.px + g.pz * g.pz)
    if r > BASIN_R:
        nx = g.px / r
        nz = g.pz / r
        g.px = nx * BASIN_R
        g.pz = nz * BASIN_R
        vn = g.vx * nx + g.vz * nz
        if vn > 0.0:
            g.vx -= vn * nx
            g.vz -= vn * nz


def update_particles(d):
    alive = []
    for b in g.bubbles:
        b[6] -= d
        if b[6] > 0.0:
            b[0] += b[3] * d
            b[1] += b[4] * d
            b[2] += b[5] * d
            b[4] -= 3.8 * d  # gravity on splash droplets (mint bubbles use lower grav)
            alive.append(b)
    g.bubbles = alive


def _update():
    d = min(dt(), 0.05)
    g.shake = max(0.0, g.shake - d * 2.0)
    g.flash = max(0.0, g.flash - d * 1.4)
    update_particles(d)

    if g.state == "cutscene":
        g.cut_t += d
        if g.cut_t >= 5.1 and not g.cut_whoosh:
            g.cut_whoosh = True
            sfx("phase", 0.42)
        if g.cut_t >= 0.45:
            if btnp(4) or (HAS_KEY and (keyp("space") or keyp("enter") or keyp("escape"))):
                finish_cutscene()
                return
        if g.cut_t >= CUTSCENE_DUR:
            finish_cutscene()
        return

    if g.state == "title":
        g.title_t += d
        # Demo gentle stream sway on title screen
        g.tx = math.sin(g.title_t * 1.1) * 0.55
        g.tz = math.sin(g.title_t * 2.2) * 0.30
        g.px = lerp(g.px, g.tx, min(1.0, d * 4.0))
        g.pz = lerp(g.pz, g.tz, min(1.0, d * 4.0))
        if HAS_KEY and keyp("i"):
            start_cutscene()
            return
        if btnp(4) or (HAS_KEY and (keyp("space") or keyp("enter"))):
            start_game()
        return

    if g.state == "over":
        if g.won:
            g.flush_t = max(0.0, g.flush_t - d * 0.45)
        if (not HAS_CHALLENGE or not challenge_mode()) and (t() - g.over_t > 0.65):
            if btnp(4) or (HAS_KEY and (keyp("space") or keyp("enter") or keyp("r"))):
                start_game()
        return

    # Active endurance run
    g.elapsed += d
    g.time_left = max(0.0, STREAM_DURATION - g.elapsed)

    update_stream_pattern(d)
    update_puck(d)

    # Check stream catch alignment!
    dx = g.px - g.tx
    dz = g.pz - g.tz
    dist = math.sqrt(dx * dx + dz * dz)
    g.dist_err = dist
    g.catching = (dist <= HIT_R)
    g.perfect = (dist <= PERFECT_R)

    if g.catching:
        g.caught_time += d
        g.streak_time += d
        # Escalating streak multiplier: 1.0x up to 5.0x!
        g.streak_mult = clamp(1.0 + g.streak_time * 0.32, 1.0, 5.0)
        if g.streak_mult > g.best_mult:
            g.best_mult = g.streak_mult
        tier = int(g.streak_mult)
        if tier > g.last_tier:
            g.last_tier = tier
            sfx("streak", 0.78)
            g.flash = 0.16
            g.flash_col = 0x70f8d8
            show_banner("STREAK x" + str(tier) + "!", "MINTY FRESH PRECISION!", 0x70f8d8, 0.95)

        # Slowly cool down splash meter while catching cleanly!
        cool = 11.5 if g.perfect else 7.5
        g.splash_meter = max(0.0, g.splash_meter - cool * d)
        g.live_pts += (130.0 if g.perfect else 90.0) * g.streak_mult * d

        # Pleasant minty fizz SFX & sparkling cyan/gold bubbles!
        g.fizz_acc += d
        if g.fizz_acc >= 0.16:
            g.fizz_acc = 0.0
            sfx("fizz", 0.28)
        g.part_acc += d
        if g.part_acc >= 0.045:
            g.part_acc = 0.0
            ang = rnd(6.28)
            spd = 0.7 + rnd(0.9)
            bcol = 0x78ffe8 if (rnd(1.0) < 0.65) else 0xfff088
            spawn_bubble(
                g.px + math.cos(ang) * 0.15,
                0.24,
                g.pz + math.sin(ang) * 0.15,
                math.cos(ang) * spd,
                1.9 + rnd(1.4),
                math.sin(ang) * spd,
                0.42 + rnd(0.22),
                bcol,
                0.055 + rnd(0.04),
            )
    else:
        # Missing! Splash meter rises & streak resets!
        g.streak_time = 0.0
        g.streak_mult = 1.0
        g.last_tier = 1
        miss_rate = 18.0 + g.phase_idx * 1.4
        g.splash_meter = min(100.0, g.splash_meter + miss_rate * d)
        g.shake = max(g.shake, 0.10)

        g.splash_acc += d
        if g.splash_acc >= 0.18:
            g.splash_acc = 0.0
            sfx("splash", 0.58)
        g.part_acc += d
        if g.part_acc >= 0.035:
            g.part_acc = 0.0
            ang = rnd(6.28)
            spd = 1.4 + rnd(1.8)
            spawn_bubble(
                g.tx,
                0.10,
                g.tz,
                math.cos(ang) * spd,
                2.2 + rnd(1.8),
                math.sin(ang) * spd,
                0.48 + rnd(0.20),
                0xffe040,
                0.07 + rnd(0.04),
            )

    g.catch_pct = clamp(100.0 * g.caught_time / max(0.01, g.elapsed), 0.0, 100.0)
    g.score = compute_score()

    if g.splash_meter >= 100.0:
        finish_run(False)
        return
    if g.time_left <= 0.0:
        finish_run(True)


# ============================================================================
# 3D UPWARD-POV URINAL & GIANT SILHOUETTE RENDERING
# ============================================================================

def draw_urinal_and_bathroom():
    # Bright clean fluorescent bathroom ceiling sky
    cls(0xc2dcd8)
    fog(0xd2e4e0, 9.5, 20.0)
    light(0.18, -1.0, 0.30, ambient=0.58)

    # Restroom tiled ceiling & humming bright fluorescent fixture overhead!
    cube(0.0, 8.6, -1.2, 12.0, 0.2, 12.0, 0xdce8e4)
    # Fluorescent light housing + bright white tubes
    cube(0.0, 8.38, -2.0, 3.6, 0.12, 1.15, 0x9aa8b0)
    cube(0.0, 8.28, -2.2, 3.3, 0.08, 0.24, 0xffffff)
    cube(0.0, 8.28, -1.8, 3.3, 0.08, 0.24, 0xffffff)

    # Greenish-teal restroom tile walls framing the upper view
    cube(-4.2, 5.2, -1.0, 0.3, 7.6, 10.0, 0x7cb0a8)
    cube(4.2, 5.2, -1.0, 0.3, 7.6, 10.0, 0x7cb0a8)
    cube(0.0, 5.2, -5.2, 9.0, 7.6, 0.3, 0x6ea29a)
    cube(0.0, 5.2, 2.55, 9.0, 7.6, 0.3, 0x88bab2)
    # Decorative tile accent stripe around the bathroom
    cube(-4.02, 5.0, -1.0, 0.06, 0.28, 9.6, 0x467670)
    cube(4.02, 5.0, -1.0, 0.06, 0.28, 9.6, 0x467670)
    cube(0.0, 5.0, -5.02, 8.4, 0.28, 0.06, 0x467670)

    # Urinal porcelain basin floor + stainless steel drain grate at (0, 0, 0)!
    plane(0.0, 0.0, 0.0, 4.4, 4.4, 0xf2f6f8, tex=False)
    cyl(0.0, 0.005, 0.0, 0.42, 0.02, 0x8a96a4)
    # Drain grate slots
    for gx in (-0.18, 0.0, 0.18):
        cube(gx, 0.025, 0.0, 0.045, 0.015, 0.56, 0x262e38)
    for gz in (-0.18, 0.0, 0.18):
        cube(0.0, 0.025, gz, 0.56, 0.015, 0.045, 0x262e38)

    # Curved porcelain urinal bowl walls (14 segments forming an unmistakable porcelain shell!)
    segs = 14
    for i in range(segs):
        ang = (i / float(segs)) * math.pi * 2.0
        wx = math.sin(ang) * 1.98
        wz = math.cos(ang) * 1.98
        ry = -math.degrees(ang)
        # Front lip (-Z) is lower so giant towers over it; back splash (+Z) rises higher!
        h = 2.65 if wz < -0.5 else (4.25 if wz > 0.6 else 3.35)
        pcol = 0xf4f8fc if (i % 2 == 0) else 0xe8eff6
        cube(wx, h * 0.5, wz, 1.04, h, 0.24, pcol, ry=ry)
        # Rounded porcelain rim lip on top
        cube(wx, h + 0.06, wz, 1.08, 0.14, 0.30, 0xffffff, ry=ry)

    # Chrome flushometer pipe & handle at top of the rear porcelain wall (+Z)
    cyl(0.0, 4.35, 1.92, 0.18, 1.35, 0xc8d4e0)
    cube(0.0, 5.20, 1.80, 0.42, 0.32, 0.36, 0xdce6f0)
    cube(0.45, 5.20, 1.78, 0.52, 0.09, 0.09, 0xe8f0f8)

    # Extra bathroom props visible during opening cutscene (floor, doorway, urinal drain pedestal)
    if g.state == "cutscene":
        # Checkered-style tiled restroom floor at y = -0.80
        plane(0.0, -0.80, -1.2, 9.0, 9.0, 0xb8ccc8, tex=True, uv=1.6)
        # Urinal underside porcelain base & chrome drain pipe to wall
        cyl(0.0, -0.80, 0.15, 0.85, 0.80, 0xdce6ee)
        cyl(0.0, -0.80, 1.50, 0.24, 0.80, 0xb8c4d0)
        # Restroom entrance doorway on the left-back wall
        cube(-4.04, 2.30, -3.70, 0.14, 6.20, 2.10, 0x26343c)
        # Door frame & slightly ajar wooden restroom door
        cube(-3.96, 5.38, -3.70, 0.24, 0.24, 2.36, 0x506864)
        cube(-3.96, 2.30, -4.78, 0.24, 6.20, 0.22, 0x506864)
        cube(-3.96, 2.30, -2.62, 0.24, 6.20, 0.22, 0x506864)
        cube(-3.52, 2.25, -4.55, 0.14, 6.00, 1.85, 0x7c583c, ry=28)
        # Brass door handle
        cube(-3.16, 2.15, -3.86, 0.18, 0.10, 0.10, 0xe8c858, ry=28)

    # Blue rushing swirl ring if victory flush is happening!
    if g.state == "over" and g.won and g.flush_t > 0.01:
        now = t()
        for k in range(8):
            a = now * 8.0 + k * 0.785
            rr = 0.6 + 0.8 * g.flush_t
            sphere(math.cos(a) * rr, 0.35 + (1.0 - g.flush_t) * 0.5, math.sin(a) * rr, 0.24, 0x64e0ff)


def draw_giant_silhouette():
    # Giant silhouetted person standing outside the front rim (z = -2.65), towering up to y = 7.4!
    now = t()
    sway_x = g.tx * 0.55
    bob_y = math.sin(now * 2.2) * 0.06
    shiver_x = 0.0
    head_tilt = 0.0
    sneeze_back = 0.0

    if g.phase_idx == 2 and g.state == "play":
        # Shivering wildly!
        shiver_x = math.sin(now * 28.0) * 0.10
    if g.phase_idx == 3 and g.state == "play":
        if g.elapsed < 26.8:
            # Tilting head way back inhaling ("AH... AH...")
            sneeze_back = -0.35
        elif g.sneeze_t > 0.8:
            # Lunging forward on ACHOO!
            sneeze_back = 0.45

    gx = sway_x + shiver_x
    gz = -2.55 + sneeze_back

    # Dramatic dark backlit silhouette with subtle cool dark-blue rim contrast
    sil = 0x161c28
    sil_hi = 0x242e40

    # Broad towering torso & shoulders
    cube(gx, 4.10 + bob_y, gz, 2.25, 2.55, 0.90, sil)
    # Shoulder pads / jacket collar silhouette
    cube(gx - 1.12, 5.15 + bob_y, gz + 0.05, 0.62, 0.62, 0.80, sil_hi, rz=12)
    cube(gx + 1.12, 5.15 + bob_y, gz + 0.05, 0.62, 0.62, 0.80, sil_hi, rz=-12)

    # Arms: during Phase 1 ("CHECKING PHONE"), right arm holds a glowing blue smartphone!
    if g.phase_idx == 1 and g.state == "play":
        # Raised forearm holding bright phone screen!
        cube(gx + 0.92, 4.55 + bob_y, gz + 0.65, 0.34, 0.90, 0.34, sil, rx=-35)
        # Glowing cyan smartphone rectangle illuminating silhouette!
        cube(gx + 0.56, 4.95 + bob_y, gz + 0.96, 0.28, 0.46, 0.06, 0x86e8ff, rx=22, ry=-20)
        cube(gx - 1.24, 3.95 + bob_y, gz + 0.12, 0.36, 1.50, 0.36, sil)
    else:
        # Relaxed arms at sides / hands on hips
        cube(gx - 1.24, 3.95 + bob_y, gz + 0.12, 0.36, 1.60, 0.36, sil, rz=-8)
        cube(gx + 1.24, 3.95 + bob_y, gz + 0.12, 0.36, 1.60, 0.36, sil, rz=8)

    # Neck & looming silhouette head looking down at you!
    hy = 6.00 + bob_y
    cyl(gx, 5.32 + bob_y, gz, 0.30, 0.50, sil)
    sphere(gx, hy, gz + 0.12, 0.64, sil)
    # Comedic tuft of silhouette hair & ears so head reads unmistakably as a person!
    cube(gx, hy + 0.54, gz + 0.02, 0.88, 0.30, 0.82, sil_hi)
    cube(gx - 0.62, hy - 0.02, gz + 0.12, 0.16, 0.26, 0.18, sil_hi)
    cube(gx + 0.62, hy - 0.02, gz + 0.12, 0.16, 0.26, 0.18, sil_hi)
    # Subtle glowing glasses rim glinting down from the darkness (hilarious!)
    if g.phase_idx == 1 and g.state == "play":
        gcol = 0x86e8ff
    else:
        gcol = 0x728aa4
    cube(gx - 0.22, hy - 0.08, gz + 0.70, 0.26, 0.14, 0.06, gcol)
    cube(gx + 0.22, hy - 0.08, gz + 0.70, 0.26, 0.14, 0.06, gcol)


def draw_cutscene_puck(cam_x, cam_y, cam_z):
    # Heroic mint urinal puck resting on the drain grate!
    # Hide once the camera gets right inside the puck's POV so it never clips the lens.
    dx = cam_x
    dy = cam_y - 0.12
    dz = cam_z
    if dx * dx + dy * dy + dz * dz < 0.52:
        return
    # Mint puck body + bright top bevel + subtle sparkle
    cyl(0.0, 0.03, 0.0, 0.38, 0.15, 0x38d8b8)
    cyl(0.0, 0.16, 0.0, 0.33, 0.05, 0x78ffe8)
    # Determined little eyes looking up toward the guy (-Z)!
    cube(-0.11, 0.22, -0.10, 0.07, 0.03, 0.09, 0x10242c)
    cube(0.11, 0.22, -0.10, 0.07, 0.03, 0.09, 0x10242c)
    cube(-0.11, 0.23, -0.11, 0.03, 0.03, 0.03, 0xffffff)
    cube(0.11, 0.23, -0.11, 0.03, 0.03, 0.03, 0xffffff)


def draw_cutscene_guy(ct):
    # Guy walks from restroom doorway (-3.25, -3.75) up to the urinal (0.0, -2.55)
    walk_u = smoothstep(ct / 2.2)
    gx = lerp(-3.25, 0.0, walk_u)
    gz = lerp(-3.75, -2.55, walk_u)
    walking = ct < 2.2
    step = math.sin(ct * 9.5) * (1.0 - smoothstep((ct - 1.9) / 0.35)) if ct < 2.25 else 0.0
    bob_y = abs(step) * 0.12 + math.sin(ct * 2.2) * 0.04

    # Head tilts down to peer into the urinal once he arrives
    look_down = smoothstep((ct - 2.0) / 0.8)

    sil = 0x161c28
    sil_hi = 0x242e40
    leg_col = 0x1e2636

    # Legs (walking stride -> standing stance at urinal)
    l_swing = step * 24.0
    r_swing = -step * 24.0
    cube(gx - 0.44, 1.02 + bob_y * 0.3, gz + step * 0.28, 0.48, 3.55, 0.50, leg_col, rx=l_swing)
    cube(gx + 0.44, 1.02 + bob_y * 0.3, gz - step * 0.28, 0.48, 3.55, 0.50, leg_col, rx=r_swing)
    # Shoes
    cube(gx - 0.44, -0.68, gz + 0.14 + step * 0.42, 0.48, 0.26, 0.72, sil)
    cube(gx + 0.44, -0.68, gz + 0.14 - step * 0.42, 0.48, 0.26, 0.72, sil)

    # Torso & shoulders (matches draw_giant_silhouette!)
    torso_lean = look_down * 10.0
    cube(gx, 4.10 + bob_y, gz + look_down * 0.08, 2.25, 2.55, 0.90, sil, rx=torso_lean)
    cube(gx - 1.12, 5.15 + bob_y, gz + 0.05 + look_down * 0.12, 0.62, 0.62, 0.80, sil_hi, rz=12)
    cube(gx + 1.12, 5.15 + bob_y, gz + 0.05 + look_down * 0.12, 0.62, 0.62, 0.80, sil_hi, rz=-12)

    # Swinging arms while walking -> relaxed at sides
    arm_sw = -step * 22.0
    cube(gx - 1.24, 3.95 + bob_y, gz + 0.12 - step * 0.18, 0.36, 1.60, 0.36, sil, rx=arm_sw, rz=-8)
    cube(gx + 1.24, 3.95 + bob_y, gz + 0.12 + step * 0.18, 0.36, 1.60, 0.36, sil, rx=-arm_sw, rz=8)

    # Neck & head leaning slightly forward/down as he looks at the puck!
    hy = 6.00 + bob_y - look_down * 0.14
    hz = gz + 0.12 + look_down * 0.26
    cyl(gx, 5.32 + bob_y, gz + look_down * 0.14, 0.30, 0.50, sil)
    sphere(gx, hy, hz, 0.64, sil)
    cube(gx, hy + 0.52, hz - 0.08, 0.88, 0.30, 0.82, sil_hi, rx=look_down * 22.0)
    cube(gx - 0.62, hy - 0.02, hz, 0.16, 0.26, 0.18, sil_hi)
    cube(gx + 0.62, hy - 0.02, hz, 0.16, 0.26, 0.18, sil_hi)
    # Glasses glinting down toward the urinal
    cube(gx - 0.22, hy - 0.14 - look_down * 0.12, hz + 0.58, 0.26, 0.14, 0.06, 0x728aa4)
    cube(gx + 0.22, hy - 0.14 - look_down * 0.12, hz + 0.58, 0.26, 0.14, 0.06, 0x728aa4)


def draw_golden_stream():
    if g.state == "over" and g.won:
        return  # Stream finished — flushing!

    now = t()
    # Stream emerges from front rim shadow and arcs gracefully down to (g.tx, 0.05, g.tz)!
    sx0 = g.tx * 0.42
    sy0 = 3.25
    sz0 = -1.78

    ex = g.tx
    ey = 0.06
    ez = g.tz

    segs = 18
    thick = g.stream_thick
    for i in range(segs):
        u = i / float(segs - 1)
        # Parabolic gravity arc from rim to basin impact point!
        x = lerp(sx0, ex, u) + math.sin(now * 16.0 - u * 10.0) * 0.020 * u
        z = lerp(sz0, ez, u) + math.cos(now * 14.0 - u * 9.0) * 0.020 * u
        # Parabolic vertical drop: starts arching forward then plunges steeply
        y = sy0 * (1.0 - u * u) + ey * (u * u)

        # Skip droplets too close to the camera eye so they never near-clip the screen!
        ddx = x - g.px
        ddy = y - 0.20
        ddz = z - g.pz
        cdist = math.sqrt(ddx * ddx + ddy * ddy + ddz * ddz)
        if cdist < 0.72:
            continue

        # Flowing pulse bands racing downward so stream motion feels super alive!
        pulse = math.sin(u * 16.0 - now * 26.0)
        taper = clamp((cdist - 0.72) / 0.65, 0.35, 1.0)
        r = (0.072 + 0.028 * (1.0 - u) + 0.012 * pulse) * thick * taper
        col = 0xfff070 if pulse > 0.15 else (0xffd430 if pulse > -0.45 else 0xeeb018)
        sphere(x, y, z, r, col)

    # Impact target ring on basin floor (drawn when slightly away from camera so it never clips lens)
    if g.dist_err > 0.52:
        ring_col = 0xff9828 if (int(now * 14.0) % 2 == 0) else 0xffe048
        cyl(ex, 0.03, ez, 0.36, 0.04, ring_col)
        cyl(ex, 0.05, ez, 0.18, 0.04, 0xffffff)

    # Draw lively 3D fizz bubbles & splash droplets (culled right next to camera eye)
    for b in g.bubbles:
        bdx = b[0] - g.px
        bdy = b[1] - 0.20
        bdz = b[2] - g.pz
        if bdx * bdx + bdy * bdy + bdz * bdz < 0.30:
            continue
        life_frac = clamp(b[6] / max(0.01, b[7]), 0.0, 1.0)
        sphere(b[0], max(0.05, b[1]), b[2], b[9] * (0.4 + 0.6 * life_frac), b[8])


def draw_basin_radar():
    # Compact crisp bottom-right urinal floor radar (56x56) for razor-sharp alignment!
    rx, ry, rw, rh = 256, 176, 58, 58
    cx, cy = rx + 29, ry + 29
    rad_px = 23.0

    rect(rx, ry, rw, rh, 0xd40c141c)
    rect(rx, ry, rw, 1, 0x70f8d8 if g.catching else 0xff6258)
    rect(rx, ry + rh - 1, rw, 1, 0x385060)
    rect(rx, ry, 1, rh, 0x385060)
    rect(rx + rw - 1, ry, 1, rh, 0x385060)

    # Drain grate crosshairs
    rect(cx - 18, cy, 37, 1, 0x263846)
    rect(cx, cy - 18, 1, 37, 0x263846)
    rect(cx - 3, cy - 3, 7, 7, 0x3c5264)

    # Label + subtle front-rim indicator at bottom matching 3D giant side (-Z)
    text("BASIN", rx + 18, ry + 2, 0x8ea8b8, small=True)
    rect(cx - 10, ry + rh - 3, 21, 2, 0x485868)

    # Golden stream landing spot on radar (+Z = UP on radar, matching 3D screen!)
    sx = int(cx + (g.tx / BASIN_R) * rad_px)
    sy = int(cy - (g.tz / BASIN_R) * rad_px)
    scol = 0xffe448 if (int(t() * 12.0) % 2 == 0) else 0xffa828
    rect(sx - 4, sy - 4, 9, 9, scol)
    rect(sx - 2, sy - 2, 5, 5, 0xffffff)

    # Your Mint Urinal Puck on radar!
    px_s = int(cx + (g.px / BASIN_R) * rad_px)
    py_s = int(cy - (g.pz / BASIN_R) * rad_px)
    pcol = 0x70ffe8 if g.catching else 0x38c8d8
    rect(px_s - 5, py_s - 5, 11, 11, 0x104048)
    rect(px_s - 4, py_s - 4, 9, 9, pcol)
    rect(px_s - 1, py_s - 1, 3, 3, 0xffffff)


def draw_hud():
    if g.state == "cutscene":
        ct = g.cut_t
        # Smooth cinema letterbox bars that retract right as POV locks in
        bar_h = 22
        if ct > CUTSCENE_DUR - 0.5:
            bar_h = int(22 * (1.0 - smoothstep((ct - (CUTSCENE_DUR - 0.5)) / 0.5)))
        if bar_h > 0:
            rect(0, 0, 320, bar_h, 0xf0080c12)
            rect(0, 240 - bar_h, 320, bar_h, 0xf0080c12)

        if ct < 2.2:
            cap = "JUST ANOTHER DAY AT THE RESTROOM..."
            ccol = 0xdce8f2
        elif ct < 3.7:
            cap = "DOWN IN THE URINAL, A MINTY HERO WAITS..."
            ccol = 0x70f8d8
        elif ct < 5.1:
            cap = "BRACE YOURSELF..."
            ccol = 0xffe466
        else:
            cap = "YOU ARE THE URINAL PUCK! DEFEND THE BASIN!"
            ccol = 0x70ffe0
        if bar_h >= 12:
            center_text(cap, 240 - bar_h + 7, ccol, small=True)
        if ct >= 0.45 and bar_h >= 12:
            text("SPACE / CLICK: SKIP", 232, 7, 0x8ea8b8, small=True)
        return

    if g.state == "title":
        rect(26, 16, 268, 52, 0xd80e1620)
        rect(26, 16, 268, 2, 0x70f8d8)
        rect(26, 66, 268, 2, 0x70f8d8)
        center_text("P U C K   D E F E N S E", 24, 0x70f8d8)
        center_text("FIRST-PERSON URINAL PUCK SIMULATOR", 44, 0xffe466, small=True)

        rect(18, 144, 284, 84, 0xd80e1620)
        rect(18, 144, 284, 1, 0xffe058)
        center_text("YOU ARE A HEROIC MINT URINAL PUCK!", 152, 0x70f8d8, small=True)
        center_text("WASD / ARROWS: SLIDE UNDER STREAM", 164, 0xe2eaf6, small=True)
        center_text("STAY CENTERED FOR FIZZ STREAKS - NO SPLASH!", 176, 0xffe058, small=True)
        center_text("SURVIVE ALL 45 SECONDS TO WIN!", 188, 0x9cd8f8, small=True)
        if int(t() * 2.6) % 2 == 0:
            center_text("PRESS SPACE TO DEFEND", 200, 0x70f8d8)
        center_text("PRESS I TO REPLAY INTRO", 218, 0x8ea8b8, small=True)
        if g.best_score > 0:
            center_text("BEST SCORE: " + str(g.best_score), 74, 0xffe058, small=True)
        return

    if g.state == "play":
        # Top-Left: CATCH % + STREAK MULTIPLIER
        rect(4, 4, 108, 28, 0xd00e1620)
        rect(4, 4, 108, 1, 0x70f8d8 if g.catching else 0xff8848)
        text("CATCH: " + str(int(round(g.catch_pct))) + "%", 9, 8, 0x70f8d8, small=True)
        mcol = 0xffe058 if g.streak_mult >= 2.0 else 0xc8dce8
        text("STREAK: x" + fmt1(g.streak_mult), 9, 19, mcol, small=True)

        # Top-Center: STREAM TIME LEFT + PHASE
        rect(118, 4, 84, 28, 0xd00e1620)
        rect(118, 4, 84, 1, 0xffe058)
        center_text(fmt1(g.time_left) + "s", 8, 0xffffff, small=True)
        center_text("SCORE " + str(g.score), 19, 0xffe058, small=True)

        # Top-Right: SPLASH / MISS METER!
        danger = g.splash_meter >= 68.0
        rect(208, 4, 108, 28, 0xd00e1620)
        rect(208, 4, 108, 1, 0xff4848 if danger else 0xffb848)
        sp_txt = "SPLASH! " + str(int(g.splash_meter)) + "%"
        sp_col = 0xff4848 if (danger and int(t() * 10.0) % 2 == 0) else 0xffb858
        text(sp_txt, 213, 8, sp_col, small=True)
        rect(213, 19, 98, 7, 0x26202a)
        sw = int(98 * clamp(g.splash_meter / 100.0, 0.0, 1.0))
        if sw > 0:
            rect(213, 19, sw, 7, 0xff3838 if danger else 0xffb838)

        # Current phase ticker
        rect(74, 35, 172, 11, 0xa80e1620)
        center_text(g.phase_name, 38, 0xffe466, small=True)

        # Bottom-Left status badge: MINTY LOCKED ON vs SPLASHING!!
        if g.catching:
            rect(6, 212, 134, 22, 0xd00c2624)
            rect(6, 212, 134, 2, 0x70ffe0)
            st = "PERFECT FIZZ!!" if g.perfect else "CATCHING STREAM!"
            text(st, 14, 219, 0x70ffe0, small=True)
        else:
            rect(6, 212, 134, 22, 0xd82c100e)
            rect(6, 212, 134, 2, 0xff4848)
            text("SPLASHING! SLIDE!", 14, 219, 0xff6258, small=True)

        # Mint-cyan lens ring aura at screen edges when perfectly centered, or yellow splash border when missing!
        if g.catching:
            ec = 0x6070ffe0 if g.perfect else 0x3070ffe0
            rect(0, 0, 320, 3, ec)
            rect(0, 237, 320, 3, ec)
            rect(0, 0, 3, 240, ec)
            rect(317, 0, 3, 240, ec)
        else:
            ec = 0xc0ff6238 if (int(t() * 12.0) % 2 == 0) else 0x80ffc838
            rect(0, 0, 320, 5, ec)
            rect(0, 235, 320, 5, ec)
            rect(0, 0, 5, 240, ec)
            rect(315, 0, 5, 240, ec)

        # Basin minimap radar in bottom-right!
        draw_basin_radar()

        # Center phase / streak banner
        if t() - g.ban_t < g.ban_dur and g.ban_msg:
            rect(50, 54, 220, 28, 0xd80e1620)
            rect(50, 54, 220, 2, g.ban_col)
            center_text(g.ban_msg, 59, g.ban_col, small=True)
            center_text(g.ban_sub, 70, 0xe2eaf6, small=True)
        return

    if g.state == "over":
        rect(28, 22, 264, 190, 0xe20e1620)
        top_c = 0x70ffe0 if g.won else 0xff5248
        rect(28, 22, 264, 2, top_c)
        rect(28, 210, 264, 2, top_c)

        if g.won:
            center_text("URINAL DEFENDED!!", 32, 0x70ffe0)
            center_text("FLUSH COMPLETE - 100% MINTY FRESH!", 50, 0xffe466, small=True)
        else:
            center_text("FLOOR FLOODED!!", 32, 0xff5248)
            center_text("TOO MUCH SPLASH - JANITOR CALLED!", 50, 0xffa878, small=True)

        center_text("FINAL SCORE: " + str(g.score), 74, 0xffe058)
        center_text("STREAM CAUGHT: " + str(int(round(g.catch_pct))) + "%", 98, 0x70f8d8, small=True)
        center_text("PEAK STREAK: x" + fmt1(g.best_mult) + "   TIME: " + fmt1(g.elapsed) + "s", 112, 0x9cd8f8, small=True)
        center_text("BEST SCORE: " + str(g.best_score), 128, 0xd0dae6, small=True)

        if g.won and g.catch_pct >= 88.0:
            rank = "RANK: PLATINUM FRESHNESS GUARDIAN"
            rcol = 0x70ffe0
        elif g.won:
            rank = "RANK: CERTIFIED DEODORIZER HERO"
            rcol = 0xffe058
        elif g.elapsed >= 25.0:
            rank = "RANK: BRAVE LITTLE PUCK"
            rcol = 0x9cd8f8
        else:
            rank = "RANK: SOGGY FLOOR HAZARD"
            rcol = 0xff7868
        center_text(rank, 150, rcol, small=True)

        if (not HAS_CHALLENGE or not challenge_mode()) and (t() - g.over_t > 0.65):
            if int(t() * 2.5) % 2 == 0:
                center_text("PRESS SPACE TO DEFEND AGAIN", 180, 0x70ffe0)


def _draw():
    if g.state == "cutscene":
        ct = g.cut_t
        if ct < 2.2:
            # Segment 1: Guy walks into bathroom toward the urinal
            u = smoothstep(ct / 2.2)
            guy_x = lerp(-3.25, 0.0, u)
            cx = lerp(3.45, 2.25, u)
            cy = lerp(4.75, 5.45, u)
            cz = lerp(-4.55, -2.75, u)
            tx = lerp(guy_x * 0.45 - 0.15, 0.0, u)
            ty = lerp(3.35, 2.75, u)
            tz = lerp(-1.85, -0.55, u)
            fov = lerp(68.0, 62.0, u)
        elif ct < 3.7:
            # Segment 2: Guy stops & looks down at the urinal puck in the basin
            u = smoothstep((ct - 2.2) / 1.05)
            cx = lerp(2.25, 0.32, u)
            cy = lerp(5.45, 5.15, u)
            cz = lerp(-2.75, -1.72, u)
            tx = 0.0
            ty = lerp(2.75, 0.14, u)
            tz = lerp(-0.55, 0.0, u)
            fov = lerp(62.0, 58.0, u)
        elif ct < 5.1:
            # Segment 3: Camera slowly descends down into the urinal toward the puck
            u = smoothstep((ct - 3.7) / 1.4)
            cx = lerp(0.32, 0.0, u)
            cy = lerp(5.15, 0.45, u)
            cz = lerp(-1.72, 0.15, u)
            tx = 0.0
            ty = lerp(0.14, 0.18, u)
            tz = lerp(0.0, -1.15, u)
            fov = lerp(58.0, 66.0, u)
        else:
            # Segment 4: Camera settles onto the puck and rotates UP into player POV!
            v = smoothstep((ct - 5.1) / 1.3)
            cx = 0.0
            cy = lerp(0.45, 0.20, v)
            cz = lerp(0.15, 0.0, v)
            tx = 0.0
            ty = lerp(0.18, 5.85, v)
            tz = lerp(-1.15, -2.35, v)
            fov = lerp(66.0, 74.0, v)

        cam(cx, cy, cz, tx, ty, tz, fov)
        draw_urinal_and_bathroom()
        draw_cutscene_guy(ct)
        draw_cutscene_puck(cx, cy, cz)
        draw_hud()
        return

    # First-person upward camera mounted right on top of the urinal puck!
    shx = (rnd(2.0) - 1.0) * g.shake * 0.14 if g.shake > 0.01 else 0.0
    shz = (rnd(2.0) - 1.0) * g.shake * 0.14 if g.shake > 0.01 else 0.0

    # Slight wobble when fizzing or sneezing
    cx = g.px + shx
    cy = 0.20
    cz = g.pz + shz
    # Always look steeply UP and slightly toward -Z (giant side) so screen axes match WASD 1:1!
    tx = g.px * 0.42
    ty = 5.85
    tz = g.pz * 0.42 - 2.35
    cam(cx, cy, cz, tx, ty, tz, 74.0)

    draw_urinal_and_bathroom()
    draw_giant_silhouette()
    draw_golden_stream()

    # Screen flash border on streak up / victory / fail
    if g.flash > 0.02:
        tb = int(3 + g.flash * 10)
        rect(0, 0, 320, tb, g.flash_col)
        rect(0, 240 - tb, 320, tb, g.flash_col)
        rect(0, 0, tb, 240, g.flash_col)
        rect(320 - tb, 0, tb, 240, g.flash_col)

    draw_hud()
