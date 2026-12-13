# MAN FISHER
# A reverse fishing game by Dingle!
# You are a fish with a human fishing rod in the pond, casting hotdogs onto
# the park bank to hook humans and reel them SPLASH into the water!
#
# Controls (WASD and Arrow Keys work identically):
#   CAST:  LEFT/RIGHT swim to aim  |  Hold & release SPACE to cast hotdog
#   LURE:  Tap SPACE to twitch dog |  DOWN reels closer  |  Hold SPACE to re-cast
#   BITE:  Wait for the real CHOMP, then tap SPACE to set the hook!
#   REEL:  MASH / HOLD SPACE to swim & pull when line is calm (WHITE/CYAN)
#          RELEASE SPACE when human pulls back hard (RED LINE!)
#          LEFT/RIGHT steer opposite the human to tire them out faster!
import math
from pyx_ui import ui_verb_flash
from pyx_score import endurance_score, fmt_detail

MAX_HOTDOGS = 3
BANK_Y = 0.45
WATER_Y = 0.0
EDGE_Z = -0.35
ESCAPE_Z = -7.4

# Archetypes:
# (name, model, min_lb, max_lb, tier, walk_spd, z_min, z_max, pull_back, fight_cd, fight_dur, nibbles, pts)
ARCHETYPES = [
    ("JOGGER TIM",   "human_jogger", 130, 152, 1, 1.35, -1.4, -2.8, 0.42, 3.6, 1.15, 1, 150),
    ("PICNIC DAVE",  "human_dad",    175, 208, 1, 1.00, -1.7, -3.2, 0.52, 3.3, 1.30, 1, 220),
    ("SKATER KYLE",  "human_jogger", 142, 168, 2, 1.65, -2.4, -4.2, 0.62, 2.8, 1.35, 2, 300),
    ("TOURIST BARB", "human_dad",    155, 182, 2, 1.15, -2.6, -4.6, 0.66, 2.7, 1.55, 2, 330),
    ("GYM BRO CHAD", "human_bro",    230, 270, 3, 1.10, -3.4, -5.4, 0.78, 2.4, 1.65, 2, 460),
    ("MAYOR GUS",    "human_sumo",   260, 298, 3, 0.90, -4.0, -6.0, 0.86, 2.3, 1.75, 2, 580),
    ("SUMO PHIL",    "human_sumo",   330, 390, 4, 0.80, -4.4, -6.4, 0.96, 2.0, 1.90, 3, 820),
]

CATCH_QUOTES = [
    "WHAT A LANDLUBBER!",
    "FRESH OFF THE LAWN!",
    "HOOK, LINE & MUSTARD!",
    "SPLASHDOWN! KEEPER!",
    "THEY FELL FOR THE DOG!",
    "TROPHY PARK-GOER!",
]

TRACKED_KEYS = ("w", "a", "s", "d", "q", "e", "up", "down", "left", "right", "space", "enter")


class Obj:
    pass


g = Obj()
g.best_score = 0
g.best_lb = 0


def clamp(v, lo, hi):
    if v < lo:
        return lo
    if v > hi:
        return hi
    return v


def lerp(a, b, f):
    return a + (b - a) * f


def hypot(a, b):
    return math.sqrt(a * a + b * b)


def mix_hex(c1, c2, f):
    f = clamp(f, 0.0, 1.0)
    r1, g1, b1 = (c1 >> 16) & 255, (c1 >> 8) & 255, c1 & 255
    r2, g2, b2 = (c2 >> 16) & 255, (c2 >> 8) & 255, c2 & 255
    r = int(r1 + (r2 - r1) * f)
    gr = int(g1 + (g2 - g1) * f)
    b = int(b1 + (b2 - b1) * f)
    return (r << 16) | (gr << 8) | b


# ---------- Unified Input (WASD == Arrows + SPACE) ----------

def update_keys():
    for k in TRACKED_KEYS:
        g.prev_keys[k] = g.now_keys[k]
        g.now_keys[k] = key(k)


def kd(k):
    return g.now_keys[k]


def kp(k):
    return g.now_keys[k] and not g.prev_keys[k]


def move_x():
    r = 1.0 if (kd("d") or kd("right")) else 0.0
    l = 1.0 if (kd("a") or kd("left")) else 0.0
    return r - l


def move_y():
    u = 1.0 if (kd("w") or kd("up")) else 0.0
    d = 1.0 if (kd("s") or kd("down")) else 0.0
    return u - d


def act_down():
    return kd("space")


def act_tap():
    return kp("space") or kp("q") or kp("e")


# ---------- Spawning & Resetting ----------

def pick_archetype(slot=None):
    c = g.caught
    if slot == 0:
        pool = [0, 1] if c < 3 else [0, 1, 2]
    elif slot == 1:
        pool = [1, 2, 3] if c < 2 else [2, 3, 4]
    elif slot == 2:
        pool = [2, 3, 4] if c == 0 else ([3, 4, 5] if c < 3 else [4, 5, 6])
    else:
        if c == 0:
            pool = [0, 1, 2]
        elif c <= 2:
            pool = [0, 1, 2, 3, 4]
        else:
            pool = [1, 2, 3, 4, 5, 6]
    idx = pool[int(rnd(len(pool))) % len(pool)]
    return ARCHETYPES[idx]


def make_human(x_pos=None, slot=None):
    arch = pick_archetype(slot)
    h = Obj()
    h.name = arch[0]
    h.model = arch[1]
    h.weight = int(arch[2] + rnd(arch[3] - arch[2] + 1))
    h.tier = arch[4]
    h.walk_spd = arch[5]
    h.z_min = arch[6]
    h.z_max = arch[7]
    h.pull_back = arch[8]
    h.fight_cd = arch[9]
    h.fight_dur = arch[10]
    h.nibbles_need = arch[11]
    h.pts = arch[12]
    if x_pos is None:
        side = -1 if rnd(1.0) < 0.5 else 1
        h.x = side * (7.5 + rnd(1.8))
        h.dir = -side
    else:
        h.x = x_pos
        h.dir = 1 if rnd(1.0) < 0.5 else -1
    h.z = lerp(h.z_min, h.z_max, rnd(1.0))
    h.y = BANK_Y
    h.yaw = 90.0 if h.dir > 0 else -90.0
    h.state = "patrol"  # patrol, curious, nibble, biting, hooked, splashing, leaving
    h.interest = 0.0
    h.nibble_count = 0
    h.nibble_t = 0.0
    h.walk_t = rnd(6.0)
    h.pause_t = rnd(1.4)
    h.flail_t = 0.0
    h.alert_sfx = False
    return h


def reset_fish():
    g.fx = 0.0
    g.fy = -0.18
    g.fz = 2.3
    g.fyaw = 0.0
    g.rod_pitch = 0.0


def reset_bait():
    g.bx = 0.0
    g.by = BANK_Y + 0.16
    g.bz = -2.4
    g.bait_out = False
    g.bait_hop = 0.0
    g.aroma_r = 0.0
    g.aroma_t = 0.0
    g.space_hold = 0.0


def reset_reel_state():
    g.hooked = None
    g.tension = 15.0
    g.swim_boost = 0.0
    # Classic fishing fight states: "slide" (calm - pull!), "warn" (about to resist), "fight" (red - ease off!)
    g.h_phase = "slide"
    g.h_phase_t = 2.4
    g.h_drift = 0          # -1 human scrambles left, +1 scrambles right, 0 straight back
    g.h_drift_t = 1.8
    g.counter_ok = False
    g.stroke_sfx_cd = 0.0
    g.tension_sfx_cd = 0.0
    g.drag_dust_t = 0.0
    g.combo_t = 0.0


def show_toast(msg, col, dur=1.2):
    g.toast_msg = msg
    g.toast_col = col
    g.toast_t = dur


def start_run():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.mode = "cast"
    g.submitted = False
    g.over_t = 0.0
    g.hotdogs = MAX_HOTDOGS
    g.score = 0
    g.caught = 0
    g.total_lb = 0
    g.biggest_lb = 0
    g.biggest_name = "-"
    g.cast_charging = False
    g.cast_power = 0.0
    g.bite_timer = 0.0
    g.bite_max = 1.35
    g.banner_t = 0.0
    g.banner_title = ""
    g.banner_sub = ""
    g.banner_col = 0xffd040
    g.toast_msg = ""
    g.toast_col = 0xffe44c
    g.toast_t = 0.0
    g.shake = 0.0
    g.flash = 0.0
    g.flash_col = 0xffffff
    reset_fish()
    reset_bait()
    reset_reel_state()
    g.humans = [make_human(-3.4, 0), make_human(0.4, 1), make_human(3.8, 2)]
    g.scenery_benches = map_things("bench")
    g.scenery_trees = map_things("tree")
    g.scenery_signs = map_things("sign")
    if challenge_mode():
        start_run()
        g.mode = "verb"
        g.verb_t = 0.0
    clear_fx()
    music("ocean_bgm", 0.34)


def _init():
    g.now_keys = {}
    g.prev_keys = {}
    for k in TRACKED_KEYS:
        g.now_keys[k] = False
        g.prev_keys[k] = False
    g.mode = "title"
    g.verb_t = 0.0
    g.submitted = False
    g.over_t = 0.0
    g.time = 0.0
    g.cam_x = 0.0
    g.cam_y = 3.5
    g.cam_z = 5.8
    g.cam_tx = 0.0
    g.cam_ty = 0.55
    g.cam_tz = -1.6
    g.hotdogs = MAX_HOTDOGS
    g.score = 0
    g.caught = 0
    g.total_lb = 0
    g.biggest_lb = 0
    g.biggest_name = "-"
    g.cast_charging = False
    g.cast_power = 0.0
    g.bite_timer = 0.0
    g.bite_max = 1.35
    g.banner_t = 0.0
    g.banner_title = ""
    g.banner_sub = ""
    g.banner_col = 0xffd040
    g.toast_msg = ""
    g.toast_col = 0xffe44c
    g.toast_t = 0.0
    g.shake = 0.0
    g.flash = 0.0
    g.flash_col = 0xffffff
    reset_fish()
    reset_bait()
    reset_reel_state()
    g.humans = [make_human(-3.4, 0), make_human(0.4, 1), make_human(3.8, 2)]
    g.scenery_benches = map_things("bench")
    g.scenery_trees = map_things("tree")
    g.scenery_signs = map_things("sign")
    if challenge_mode():
        start_run()
        g.mode = "verb"
        g.verb_t = 0.0
    music("ocean_bgm", 0.28)


# ---------- Rod Tip ----------

def fish_rod_tip():
    yaw_r = math.radians(g.fyaw)
    rp_r = math.radians(g.rod_pitch)
    ly = 1.44 * math.cos(rp_r) - (-1.72) * math.sin(rp_r)
    lz = 1.44 * math.sin(rp_r) + (-1.72) * math.cos(rp_r)
    lx = 0.36
    ly += 0.44
    lz -= 0.22
    cy = math.cos(yaw_r)
    sy = math.sin(yaw_r)
    wx = g.fx + (lx * cy - lz * sy)
    wy = g.fy + ly
    wz = g.fz + (lx * sy + lz * cy)
    return (wx, wy, wz)


# ---------- Park Humans AI (Approach -> Nibble -> Real Bite!) ----------

def maintain_humans():
    alive = []
    for h in g.humans:
        if h.state == "leaving" and abs(h.x) > 11.5:
            continue
        if h.state == "splashing" and h.z > 7.5:
            continue
        alive.append(h)
    g.humans = alive
    while len(g.humans) < 3:
        g.humans.append(make_human(None, len(g.humans)))


def update_humans(d):
    maintain_humans()
    someone_biting = (g.mode == "bite")
    for h in g.humans:
        if h is g.hooked:
            continue
        if h.state == "splashing":
            h.flail_t += d * 11.0
            h.y = lerp(h.y, -0.45 + math.sin(h.flail_t * 0.7) * 0.10, clamp(d * 6.0, 0.0, 1.0))
            h.z += d * 1.3
            h.yaw += d * 95.0
            continue
        if h.state == "leaving":
            h.walk_t += d * 7.0
            h.x += h.dir * h.walk_spd * 1.7 * d
            h.yaw = 90.0 if h.dir > 0 else -90.0
            continue

        dist_bait = hypot(h.x - g.bx, h.z - g.bz) if g.bait_out else 99.0

        # Nibble state: standing right over the hotdog sniffing & tapping it before biting!
        if h.state == "nibble" and g.mode == "lure" and g.bait_out and not someone_biting:
            if dist_bait > 1.35:
                # Player dragged it away -> they chase it again!
                h.state = "curious"
                continue
            h.nibble_t -= d
            dx = g.bx - h.x
            dz = g.bz - h.z
            h.yaw = math.degrees(math.atan2(dx, -dz))
            if h.nibble_t <= 0.0:
                if h.nibble_count < h.nibbles_need:
                    # Playful nibble! Hotdog hops slightly; wait for the real CHOMP!
                    h.nibble_count += 1
                    h.nibble_t = 0.65 + rnd(0.45)
                    g.bait_hop = 0.28
                    sfx("wiggle", 0.50)
                    burst("aroma", g.bx, g.by + 0.2, g.bz, 0.6, 0)
                    show_toast("NIBBLE... WAIT FOR THE BITE!", 0xffe488, 0.75)
                else:
                    trigger_bite(h)
                    someone_biting = True
            continue

        in_ring = (g.aroma_t > 0.0 and dist_bait <= g.aroma_r + 0.45)
        noticing = (g.mode == "lure" and g.bait_out and not someone_biting and (in_ring or dist_bait < 2.6 or h.interest > 0.18))

        if noticing and dist_bait < 4.8:
            gain = 0.68 if in_ring else (0.30 if dist_bait < 2.2 else 0.16)
            gain /= (0.85 + 0.12 * h.tier)
            h.interest = clamp(h.interest + gain * d, 0.0, 1.0)
            if not h.alert_sfx and h.interest > 0.22:
                h.alert_sfx = True
                sfx("curious", 0.58)
            dx = g.bx - h.x
            dz = g.bz - h.z
            h.yaw = math.degrees(math.atan2(dx, -dz))
            if h.interest > 0.20:
                h.state = "curious"
                step_spd = h.walk_spd * (0.72 + h.interest * 0.60)
                if dist_bait > 0.58:
                    h.x += (dx / dist_bait) * step_spd * d
                    h.z += (dz / dist_bait) * step_spd * d
                    h.z = clamp(h.z, -7.0, -0.75)
                    h.walk_t += d * 6.2
                else:
                    h.state = "nibble"
                    h.nibble_count = 0
                    h.nibble_t = 0.55 + rnd(0.35)
        else:
            h.interest = max(0.0, h.interest - d * 0.28)
            if h.interest < 0.1:
                h.alert_sfx = False
            h.state = "patrol"
            if h.pause_t > 0.0:
                h.pause_t -= d
            else:
                h.x += h.dir * h.walk_spd * d
                h.yaw = 90.0 if h.dir > 0 else -90.0
                h.walk_t += d * 5.0
                if h.x > 6.4:
                    h.dir = -1
                    h.pause_t = 0.6 + rnd(1.2)
                elif h.x < -6.4:
                    h.dir = 1
                    h.pause_t = 0.6 + rnd(1.2)
                elif rnd(1.0) < d * 0.22:
                    h.pause_t = 0.7 + rnd(1.1)
                    if rnd(1.0) < 0.35:
                        h.dir = -h.dir


def trigger_bite(h):
    g.mode = "bite"
    g.hooked = h
    h.state = "biting"
    g.bite_max = 1.38 if h.tier <= 1 else (1.24 if h.tier == 2 else 1.12)
    g.bite_timer = g.bite_max
    g.bx = h.x
    g.bz = h.z
    g.by = BANK_Y + 0.95
    g.shake = 0.22
    g.flash = 0.18
    g.flash_col = 0xffe44c
    sfx("bite", 0.92)
    burst("spark", h.x, BANK_Y + 1.35, h.z, 1.1, 0)


# ---------- Classic Opposite-Fishing Fight ----------

def enter_reel(h):
    g.mode = "reel"
    reset_reel_state()
    g.hooked = h
    h.state = "hooked"
    h.flail_t = 0.0
    # Center nicely near the pond shore so BOTH fish & human stay big and clear!
    h.x = clamp(h.x, -2.5, 2.5)
    h.z = clamp(h.z, -5.6, -1.8)
    g.fx = h.x
    g.fy = -0.18
    g.fz = 2.4
    g.fyaw = 180.0
    g.h_phase = "slide"
    g.h_phase_t = 1.6
    g.h_drift = -1 if rnd(1.0) < 0.5 else 1
    g.h_drift_t = 2.2
    g.shake = 0.28
    g.flash = 0.20
    g.flash_col = 0x58f0ff
    sfx("hook_set", 0.95)
    burst("splash", g.fx, WATER_Y + 0.1, g.fz, 1.2, 0)
    burst("grass", h.x, BANK_Y + 0.2, h.z, 1.1, 0)


def lose_hotdog(reason, quote):
    g.hotdogs -= 1
    g.bait_out = False
    if g.hooked is not None:
        g.hooked.state = "leaving"
        g.hooked.dir = 1 if g.hooked.x >= 0 else -1
        g.hooked = None
    g.shake = 0.30
    g.flash = 0.22
    g.flash_col = 0xff4852
    g.banner_title = reason
    g.banner_sub = quote
    g.banner_col = 0xff5a68
    g.banner_t = 1.9
    if g.hotdogs <= 0:
        g.mode = "gameover"
        g.over_t = t()
        g.score = endurance_score(g.score, 2600.0)
        if g.score > g.best_score:
            g.best_score = g.score
        if g.biggest_lb > g.best_lb:
            g.best_lb = g.biggest_lb
        if not g.submitted:
            g.submitted = True
            challenge_submit(g.score, fmt_detail(str(g.caught) + " CAUGHT"))
        music(None)
        sfx("gameover", 0.90)
    else:
        g.mode = "lost_dog"
        sfx("lose_dog", 0.88)


def catch_human(h):
    g.mode = "catch"
    g.bait_out = False
    h.state = "splashing"
    h.y = WATER_Y + 0.1
    h.z = 1.2
    g.caught += 1
    g.total_lb += h.weight
    if h.weight > g.biggest_lb:
        g.biggest_lb = h.weight
        g.biggest_name = h.name
    bonus = int(g.combo_t * 15)
    pts = h.pts + bonus
    g.score += pts
    if g.score > g.best_score:
        g.best_score = g.score
    if g.biggest_lb > g.best_lb:
        g.best_lb = g.biggest_lb
    g.banner_title = "CAUGHT " + h.name + "!"
    q = CATCH_QUOTES[int(rnd(len(CATCH_QUOTES))) % len(CATCH_QUOTES)]
    g.banner_sub = str(h.weight) + " LBS  +" + str(pts) + " PTS  " + q
    g.banner_col = 0xffe44c
    g.banner_t = 2.4
    g.shake = 0.40
    g.flash = 0.24
    g.flash_col = 0x98f4ff
    g.hooked = None
    sfx("catch", 0.95)
    burst("splash", h.x, WATER_Y + 0.25, 0.7, 1.8, 0)
    burst("splash", h.x - 0.5, WATER_Y + 0.2, 1.1, 1.3, 0)
    burst("splash", h.x + 0.5, WATER_Y + 0.2, 1.1, 1.3, 0)
    burst("spark", h.x, WATER_Y + 0.9, 0.9, 1.5, 0)


# ---------- Phase Updates ----------

def update_cast(d):
    mx = move_x()
    g.fx = clamp(g.fx + mx * 5.0 * d, -5.5, 5.5)
    g.fy = lerp(g.fy, -0.18 + math.sin(g.time * 2.5) * 0.06, clamp(d * 6.0, 0.0, 1.0))
    g.fz = lerp(g.fz, 2.3, clamp(d * 6.0, 0.0, 1.0))
    g.fyaw = lerp(g.fyaw, clamp(mx * 24.0, -32.0, 32.0), clamp(d * 9.0, 0.0, 1.0))

    if act_down():
        if not g.cast_charging:
            g.cast_charging = True
            g.cast_power = 0.0
        g.cast_power = min(1.0, g.cast_power + d * 1.15)
        g.rod_pitch = lerp(g.rod_pitch, -42.0 * g.cast_power, clamp(d * 12.0, 0.0, 1.0))
    elif g.cast_charging:
        g.cast_charging = False
        tx = clamp(g.fx, -6.0, 6.0)
        tz = -1.2 - g.cast_power * 5.4
        tip = fish_rod_tip()
        g.bx, g.by, g.bz = tip[0], tip[1], tip[2]
        flight_t = 0.36 + g.cast_power * 0.20
        g.cast_flight = flight_t
        g.cast_flight_max = flight_t
        g.cast_sx, g.cast_sy, g.cast_sz = g.bx, g.by, g.bz
        g.cast_tx, g.cast_ty, g.cast_tz = tx, BANK_Y + 0.16, tz
        g.bait_out = True
        g.space_hold = 0.0
        g.rod_pitch = 38.0
        g.mode = "casting"
        sfx("cast", 0.85)
    else:
        g.rod_pitch = lerp(g.rod_pitch, 0.0, clamp(d * 7.0, 0.0, 1.0))

    if abs(mx) > 0.1:
        emit("bubbles", g.fx, g.fy + 0.15, g.fz + 0.35, 0.65, 0)


def update_casting(d):
    g.cast_flight -= d
    p = clamp(1.0 - g.cast_flight / max(g.cast_flight_max, 0.01), 0.0, 1.0)
    arc = math.sin(p * math.pi) * (1.6 + g.cast_power * 1.2)
    g.bx = lerp(g.cast_sx, g.cast_tx, p)
    g.bz = lerp(g.cast_sz, g.cast_tz, p)
    g.by = lerp(g.cast_sy, g.cast_ty, p) + arc
    g.rod_pitch = lerp(g.rod_pitch, 14.0, clamp(d * 8.0, 0.0, 1.0))
    if g.cast_flight <= 0.0:
        g.bx, g.by, g.bz = g.cast_tx, g.cast_ty, g.cast_tz
        g.mode = "lure"
        g.aroma_r = 0.45
        g.aroma_t = 0.85
        g.space_hold = 0.0
        sfx("plop", 0.78)
        burst("aroma", g.bx, g.by + 0.22, g.bz, 0.85, 0)


def quick_reel_in(start_charge=False):
    g.bait_out = False
    g.mode = "cast"
    g.cast_charging = start_charge
    g.cast_power = 0.0
    g.space_hold = 0.0
    sfx("plop", 0.55)


def trigger_twitch():
    g.bait_hop = 0.48
    g.aroma_r = 0.35
    g.aroma_t = 0.90
    g.rod_pitch = -20.0
    sfx("wiggle", 0.52)
    burst("aroma", g.bx, g.by + 0.22, g.bz, 0.90, 0)


def update_lure(d):
    # Tap SPACE -> twitch hotdog (expands aroma ring); Hold SPACE (0.32s) -> reel back in!
    if act_down():
        if g.space_hold == 0.0:
            trigger_twitch()
        g.space_hold += d
        if g.space_hold >= 0.32:
            quick_reel_in(start_charge=True)
            return
    else:
        g.space_hold = 0.0
        if kp("q") or kp("e"):
            trigger_twitch()

    mx = move_x()
    my = move_y()
    g.bx = clamp(g.bx + mx * 2.4 * d, -6.2, 6.2)
    g.bz = clamp(g.bz - my * 2.4 * d, -6.8, -0.55)
    if my < -0.1 and g.bz >= -0.78:
        quick_reel_in(start_charge=False)
        return

    g.fx = lerp(g.fx, clamp(g.bx, -5.2, 5.2), clamp(d * 3.5, 0.0, 1.0))
    g.fyaw = lerp(g.fyaw, clamp((g.bx - g.fx) * 9.0, -38.0, 38.0), clamp(d * 7.0, 0.0, 1.0))
    g.rod_pitch = lerp(g.rod_pitch, 6.0, clamp(d * 7.0, 0.0, 1.0))

    if g.aroma_t > 0.0:
        g.aroma_t = max(0.0, g.aroma_t - d)
        g.aroma_r += d * 3.4
    g.bait_hop = max(0.0, g.bait_hop - d * 2.5)
    hop_y = math.sin(clamp(g.bait_hop / 0.48, 0.0, 1.0) * math.pi) * 0.52
    g.by = BANK_Y + 0.16 + hop_y


def update_bite(d):
    h = g.hooked
    g.bite_timer -= d
    h.flail_t += d * 18.0
    g.rod_pitch = 24.0 + math.sin(g.time * 42.0) * 14.0
    g.bx = h.x + math.sin(g.time * 36.0) * 0.10
    g.by = BANK_Y + 0.95 + math.sin(g.time * 28.0) * 0.08
    g.bz = h.z

    if act_tap() or kp("s") or kp("down"):
        enter_reel(h)
        return

    if g.bite_timer <= 0.0:
        lose_hotdog("HOTDOG EATEN!", "TAP [SPACE] QUICK ON THE CHOMP!")


def update_reel(d):
    # PURE OPPOSITE-FISHING FIGHT!
    # 1) SPACE (tap fast or hold): Swim & pull human toward the pond when line is calm!
    # 2) RELEASE SPACE when human digs heels in (RED LINE!) so the line doesn't snap!
    # 3) LEFT/RIGHT (A/D or Arrows): Swim opposite the human's scramble to tire them out faster!
    h = g.hooked

    # Fight cadence: "slide" (pull!) -> "warn" (0.65s yellow warning) -> "fight" (red! ease off!) -> "slide"
    g.h_phase_t -= d
    if g.h_phase_t <= 0.0:
        if g.h_phase == "slide":
            g.h_phase = "warn"
            g.h_phase_t = 0.72 if h.tier <= 1 else (0.64 if h.tier == 2 else 0.56)
            sfx("brace_warn", 0.70)
        elif g.h_phase == "warn":
            g.h_phase = "fight"
            g.h_phase_t = h.fight_dur
            g.shake = max(g.shake, 0.14)
            burst("grass", h.x, BANK_Y + 0.15, h.z, 1.1, 0)
            sfx("tension", 0.55)
        else:
            g.h_phase = "slide"
            g.h_phase_t = h.fight_cd * (0.85 + rnd(0.35))
            sfx("combo_tick", 0.55)

    # Human side-to-side scramble direction (so you counter-steer opposite them like real fishing!)
    g.h_drift_t -= d
    if g.h_drift_t <= 0.0:
        g.h_drift = -1 if g.h_drift >= 0 else 1
        g.h_drift_t = 2.0 + rnd(1.2)

    # Player steering & swimming
    mx = move_x()
    # Counter-steering: human scrambles RIGHT (+1) -> swim LEFT (-1) to yank them off-balance!
    g.counter_ok = (g.h_drift != 0 and ((mx < -0.1 and g.h_drift > 0) or (mx > 0.1 and g.h_drift < 0)))

    pulling_now = False
    if act_tap():
        g.swim_boost = min(1.0, g.swim_boost + 0.42)
        pulling_now = True
        emit("bubbles", g.fx, g.fy + 0.15, g.fz - 0.35, 0.9, 0)
        if g.stroke_sfx_cd <= 0.0:
            sfx("stroke", 0.44)
            g.stroke_sfx_cd = 0.09
    elif act_down():
        g.swim_boost = min(0.68, g.swim_boost + d * 1.8)
        pulling_now = True
    g.swim_boost = max(0.0, g.swim_boost - d * 1.4)
    g.stroke_sfx_cd = max(0.0, g.stroke_sfx_cd - d)

    # Line tension & drag physics
    counter_mult = 1.35 if g.counter_ok else 1.0
    if g.h_phase == "fight":
        # Human is digging heels in & pulling back!
        if act_down() or pulling_now:
            g.tension = min(100.0, g.tension + d * (56.0 if not g.counter_ok else 38.0))
            pull_vz = 0.10
            g.shake = max(g.shake, 0.08)
            if g.tension_sfx_cd <= 0.0:
                sfx("tension", 0.58)
                g.tension_sfx_cd = 0.24
        else:
            # Easing off cools tension fast; counter-steering wears out their fight even faster!
            g.tension = max(4.0, g.tension - d * (44.0 if g.counter_ok else 34.0))
            g.h_phase_t -= d * (0.65 if g.counter_ok else 0.30)
            pull_vz = 0.0
        resist_vz = h.pull_back * (0.55 if g.counter_ok else 0.95)
    else:
        # Human is sliding/flopping -> SWIM & PULL!
        if g.swim_boost > 0.15:
            pull_vz = (0.55 + g.swim_boost * 1.55) * counter_mult
            g.combo_t += d
        else:
            pull_vz = 0.0
        resist_vz = h.pull_back * 0.55
        # Gentle tension rise only if pulling hard at wrong angle; steady otherwise
        if g.counter_ok:
            g.tension = max(6.0, g.tension - d * 24.0)
        else:
            g.tension = max(6.0, g.tension - d * 14.0)

    g.tension_sfx_cd = max(0.0, g.tension_sfx_cd - d)

    # Move human across the grass!
    net_vz = pull_vz - resist_vz
    h.z += net_vz * d
    # Lateral scramble vs player counter-pull
    h.x = clamp(h.x + (g.h_drift * 0.85 + mx * 0.95) * d, -4.4, 4.4)
    h.y = BANK_Y
    h.yaw = math.degrees(math.atan2(g.fx - h.x, -(g.fz - h.z)))
    h.flail_t += d * (10.0 + g.swim_boost * 12.0)

    # Move fish visibly in the open foreground pond!
    g.fx = clamp(g.fx + mx * 4.2 * d, -4.8, 4.8)
    g.fz = lerp(g.fz, 2.3 + g.swim_boost * 1.1, clamp(d * 6.0, 0.0, 1.0))
    g.fy = -0.18 + math.sin(g.time * (8.0 + g.swim_boost * 12.0)) * 0.08
    g.fyaw = lerp(g.fyaw, 180.0 - mx * 38.0, clamp(d * 9.0, 0.0, 1.0))
    g.rod_pitch = -18.0 - g.tension * 0.25

    # Hotdog clamped in human's mouth/hands
    hr = math.radians(h.yaw)
    hx_f, hz_f = math.sin(hr), -math.cos(hr)
    g.bx = h.x + hx_f * (0.40 if g.h_phase == "fight" else 0.82)
    g.by = BANK_Y + (0.98 if g.h_phase == "fight" else 0.34)
    g.bz = h.z + hz_f * (0.40 if g.h_phase == "fight" else 0.82)

    # Grass & splash feedback
    if net_vz > 0.25:
        g.drag_dust_t -= d
        if g.drag_dust_t <= 0.0:
            burst("grass", h.x, BANK_Y + 0.14, h.z, 0.85, 0)
            g.drag_dust_t = 0.16

    if h.z >= EDGE_Z:
        catch_human(h)
        return
    if g.tension >= 100.0:
        lose_hotdog("LINE SNAPPED!", "EASE OFF [SPACE] WHEN THE LINE TURNS RED!")
        return
    if h.z <= ESCAPE_Z:
        lose_hotdog("HUMAN ESCAPED!", "SWIM FAST WITH [SPACE] WHEN LINE IS CALM!")
        return


def update_camera(d):
    if g.mode == "title":
        ang = g.time * 0.30
        tx, ty, tz = math.sin(ang) * 4.5, 3.4, 6.2 + math.cos(ang) * 0.8
        lx, ly, lz = 0.0, 0.65, -2.0
    elif g.mode in ("cast", "casting", "lure"):
        # Clean close elevated 3/4 view over foreground pond -> park lawn!
        tx = g.fx * 0.45
        ty = 3.55
        tz = 5.75
        lx = lerp(g.fx, g.bx if g.bait_out else g.fx, 0.50)
        ly = 0.55
        lz = -2.2 if not g.bait_out else lerp(0.0, g.bz, 0.72)
    elif g.mode == "bite":
        h = g.hooked
        tx = lerp(g.fx, h.x, 0.4) + 1.6
        ty = 3.1
        tz = 4.6
        lx, ly, lz = h.x, BANK_Y + 0.8, h.z
    elif g.mode == "reel":
        # CRYSTAL-CLEAR ELEVATED 3/4 OPEN-WATER FISHING VIEW!
        # Looks cleanly DOWN over open blue pond -> green shoreline with ZERO walls in the way!
        h = g.hooked
        mid_x = (g.fx + h.x) * 0.5
        tx = mid_x + 3.4
        ty = 3.55
        tz = 4.95
        lx = mid_x
        ly = 0.40
        lz = lerp(g.fz, h.z, 0.55)
    else:
        tx = g.fx * 0.4
        ty = 3.5
        tz = 6.0
        lx = 0.0
        ly = 0.6
        lz = -1.4

    f = clamp(d * 6.0, 0.0, 1.0)
    g.cam_x = lerp(g.cam_x, tx, f)
    g.cam_y = lerp(g.cam_y, ty, f)
    g.cam_z = lerp(g.cam_z, tz, f)
    g.cam_tx = lerp(g.cam_tx, lx, f)
    g.cam_ty = lerp(g.cam_ty, ly, f)
    g.cam_tz = lerp(g.cam_tz, lz, f)


def _update():
    d = min(dt(), 0.05)
    g.time += d
    update_keys()
    g.shake = max(0.0, g.shake - d * 1.4)
    g.flash = max(0.0, g.flash - d * 2.2)
    g.toast_t = max(0.0, g.toast_t - d)

    if g.mode == "verb":
        g.verb_t += d
        update_humans(d)
        if g.verb_t >= 0.9:
            g.mode = "cast"
    elif g.mode == "title":
        g.fx = math.sin(g.time * 0.9) * 2.0
        g.fy = -0.18 + math.sin(g.time * 2.4) * 0.08
        g.fz = 2.3 + math.cos(g.time * 0.7) * 0.3
        g.fyaw = math.cos(g.time * 0.9) * 18.0
        g.bait_out = True
        g.bx = math.sin(g.time * 1.1) * 1.5
        g.by = BANK_Y + 0.42 + math.sin(g.time * 3.8) * 0.20
        g.bz = -2.2
        update_humans(d)
        if kp("space") or kp("enter"):
            start_run()
    elif g.mode == "cast":
        update_cast(d)
        update_humans(d)
    elif g.mode == "casting":
        update_casting(d)
        update_humans(d)
    elif g.mode == "lure":
        update_lure(d)
        update_humans(d)
    elif g.mode == "bite":
        update_bite(d)
        update_humans(d)
    elif g.mode == "reel":
        update_reel(d)
        update_humans(d)
    elif g.mode in ("catch", "lost_dog"):
        g.banner_t -= d
        if g.mode == "catch":
            g.fy = -0.05 + abs(math.sin(g.time * 7.5)) * 0.55
            g.fyaw += d * 220.0
        else:
            g.fy = lerp(g.fy, -0.25, clamp(d * 4.0, 0.0, 1.0))
        update_humans(d)
        if g.banner_t <= 0.0 or kp("space") or kp("enter"):
            reset_fish()
            reset_bait()
            reset_reel_state()
            g.mode = "cast"
    elif g.mode == "gameover":
        update_humans(d)
        if not challenge_mode() and (t() - g.over_t) > 0.55:
            if kp("space") or kp("enter"):
                start_run()

    update_camera(d)


# ---------- 3D Drawing ----------

def draw_water_surface():
    for i in range(6):
        z0 = 0.8 + i * 2.4
        wave_y = WATER_Y + math.sin(g.time * 2.4 + i * 0.9) * 0.04
        col = mix_hex(0x36a2d4, 0x1c70a4, i / 5.0)
        plane(0.0, wave_y, z0, 40.0, 2.45, col, tex="water")
    for i in range(-8, 9):
        fx = i * 1.4
        foam_z = 0.24 + math.sin(g.time * 3.1 + i * 0.8) * 0.07
        cube(fx, WATER_Y + 0.04, foam_z, 1.25, 0.04, 0.20, 0xdcf4ff)


def draw_aroma_ring():
    if g.mode != "lure" or g.aroma_t <= 0.0:
        return
    r = g.aroma_r
    for i in range(12):
        a = (i / 12.0) * 6.28318
        rx = g.bx + math.cos(a) * r
        rz = g.bz + math.sin(a) * r
        cube(rx, BANK_Y + 0.06, rz, 0.18, 0.05, 0.18, 0xffe44c, ry=g.time * 90.0)


def draw_fishing_line(p0, p1, col, sag, thick=0.036):
    segs = 11
    px, py, pz = p0
    qx, qy, qz = p1
    vib = 0.0
    if g.mode == "reel":
        vib = (0.015 + (g.tension / 100.0) * 0.065) * math.sin(g.time * 72.0)
    prev = p0
    for i in range(1, segs + 1):
        u = i / float(segs)
        drop = math.sin(u * math.pi) * sag
        nx = lerp(px, qx, u) + vib * math.sin(u * math.pi)
        ny = lerp(py, qy, u) - drop
        nz = lerp(pz, qz, u)
        mx = (prev[0] + nx) * 0.5
        my = (prev[1] + ny) * 0.5
        mz = (prev[2] + nz) * 0.5
        dx = nx - prev[0]
        dy = ny - prev[1]
        dz = nz - prev[2]
        seg_len = math.sqrt(dx * dx + dy * dy + dz * dz)
        if seg_len > 0.001:
            yaw = math.degrees(math.atan2(dx, -dz))
            horiz = hypot(dx, dz)
            pitch = math.degrees(math.atan2(dy, max(horiz, 0.001)))
            cube(mx, my, mz, thick, thick, seg_len + 0.02, col, rx=pitch, ry=yaw, rz=0)
        prev = (nx, ny, nz)


def draw_cast_arc():
    tip = fish_rod_tip()
    tx = clamp(g.fx, -6.0, 6.0)
    tz = -1.2 - g.cast_power * 5.4
    ty = BANK_Y + 0.16
    for i in range(1, 9):
        u = i / 9.0
        ax = lerp(tip[0], tx, u)
        az = lerp(tip[2], tz, u)
        ay = lerp(tip[1], ty, u) + math.sin(u * math.pi) * (1.6 + g.cast_power * 1.2)
        cube(ax, ay, az, 0.10, 0.10, 0.10, 0xffe44c)
    pulse = 0.44 + math.sin(g.time * 12.0) * 0.08
    cube(tx, BANK_Y + 0.05, tz, pulse, 0.05, 0.10, 0xffe44c, ry=g.time * 90.0)
    cube(tx, BANK_Y + 0.05, tz, 0.10, 0.05, pulse, 0xffe44c, ry=g.time * 90.0)


def draw_cooler():
    cx = -6.2
    cz = 2.4
    cy = WATER_Y - 0.14 + math.sin(g.time * 2.6) * 0.06
    model("cooler", cx, cy, cz, s=1.0, ry=24.0 + math.sin(g.time * 1.4) * 5.0)
    for i in range(g.hotdogs):
        hx = cx - 0.30 + i * 0.30
        model("hotdog", hx, cy + 0.62, cz, s=0.45, ry=90.0 + i * 14.0)


def draw_fish():
    if g.mode == "cast" and g.cast_charging:
        an = "charge"
        at = g.cast_power * 0.5
    elif g.mode == "reel":
        an = "thrash" if g.swim_boost > 0.2 else "swim"
        at = g.time * (1.0 + g.swim_boost * 2.2)
    else:
        an = "swim"
        at = g.time
    model("fish", g.fx, g.fy, g.fz, s=1.18, ry=g.fyaw, anim=an, t=at)
    # Crisp white surface ripples around your swimming fish
    r = 0.72 + math.sin(g.time * 9.0) * 0.14
    cube(g.fx, WATER_Y + 0.05, g.fz, r * 1.5, 0.03, 0.10, 0xe4f8ff, ry=g.fyaw)
    cube(g.fx, WATER_Y + 0.05, g.fz, 0.10, 0.03, r * 1.5, 0xe4f8ff, ry=g.fyaw)


def draw_humans():
    for h in g.humans:
        if h.state == "hooked":
            if g.h_phase == "fight":
                # Digging heels in upright! Red flash + red X overhead!
                col = 0xff9a9a if int(g.time * 14.0) % 2 == 0 else 0xffffff
                model(h.model, h.x, h.y, h.z, s=1.0, ry=h.yaw, color=col, anim="idle", t=g.time * 3.0)
                cube(h.x, h.y + 2.30, h.z, 0.16, 0.55, 0.16, 0xff343c, rz=45.0)
                cube(h.x, h.y + 2.30, h.z, 0.16, 0.55, 0.16, 0xff343c, rz=-45.0)
            elif g.h_phase == "warn":
                col = 0xfff090 if int(g.time * 16.0) % 2 == 0 else 0xffffff
                model(h.model, h.x, h.y, h.z, s=1.0, ry=h.yaw, color=col, anim="bite", t=g.time * 4.0)
                cube(h.x, h.y + 2.32, h.z, 0.16, 0.44, 0.16, 0xffe44c)
                cube(h.x, h.y + 1.96, h.z, 0.16, 0.14, 0.16, 0xffe44c)
            else:
                model(h.model, h.x, h.y, h.z, s=1.0, ry=h.yaw, anim="dragged", t=h.flail_t * 0.12)
        elif h.state == "biting":
            model(h.model, h.x, h.y, h.z, s=1.0, ry=h.yaw, anim="bite", t=h.flail_t * 0.08)
            cube(h.x, h.y + 2.32, h.z, 0.18, 0.50, 0.18, 0xff4048)
            cube(h.x, h.y + 1.94, h.z, 0.18, 0.15, 0.18, 0xffe44c)
        elif h.state == "splashing":
            model(h.model, h.x, h.y, h.z, s=1.0, ry=h.yaw, anim="splash", t=h.flail_t * 0.12)
        else:
            if h.state == "nibble":
                an = "bite"
                at = g.time * 1.4
            elif h.state == "curious":
                an = "approach"
                at = h.walk_t * 0.14
            elif h.pause_t > 0.0:
                an = "idle"
                at = g.time
            else:
                an = "walk"
                at = h.walk_t * 0.14
            model(h.model, h.x, h.y, h.z, s=1.0, ry=h.yaw, anim=an, t=at)
            if h.interest > 0.05 and h.state != "nibble":
                my = h.y + 2.10
                cube(h.x, my, h.z, 0.86, 0.13, 0.08, 0x1a2232)
                fw = 0.80 * h.interest
                col = mix_hex(0xffe44c, 0xff4838, h.interest)
                cube(h.x - (0.80 - fw) * 0.5, my, h.z + 0.03, max(fw, 0.04), 0.09, 0.09, col)


def draw_scenery():
    for th in g.scenery_benches:
        model("bench", th.x, th.y, th.z, s=1.0, ry=th.yaw)
    for th in g.scenery_trees:
        model("tree", th.x, th.y, th.z, s=1.0, ry=th.yaw)
    for th in g.scenery_signs:
        model("sign", th.x, th.y, th.z, s=1.0, ry=th.yaw)
    for rx in (-8.0, -7.4, -5.6, 5.8, 6.4):
        sway = math.sin(g.time * 2.2 + rx) * 6.0
        cube(rx, 0.52, -0.35, 0.08, 1.05, 0.08, 0x4e963e, rz=sway)
        cube(rx, 1.02, -0.35, 0.13, 0.26, 0.13, 0x6c4228, rz=sway)


# ---------- Clean Classic Fishing HUD ----------

def ctext(s, cx, y, col, shadow=True):
    x = int(cx - len(s) * 3.5)
    if shadow:
        text(s, x + 1, y + 1, 0x101624)
    text(s, x, y, col)


def draw_pixel_hotdog(x, y, alive):
    if alive:
        rect(x + 2, y + 1, 14, 7, 0xe8ae58)
        rect(x + 0, y + 3, 18, 3, 0xcc442e)
        rect(x + 3, y + 4, 3, 1, 0xffe438)
        rect(x + 7, y + 3, 3, 1, 0xffe438)
        rect(x + 11, y + 4, 3, 1, 0xffe438)
    else:
        rect(x + 2, y + 2, 14, 5, 0x2a3242)
        rect(x + 5, y + 4, 8, 1, 0x4a5468)


def draw_top_hud():
    rect(0, 0, 320, 18, 0xc8101826)
    for i in range(MAX_HOTDOGS):
        draw_pixel_hotdog(6 + i * 21, 5, i < g.hotdogs)
    if g.mode == "reel" and g.hooked is not None:
        ctext(g.hooked.name + " " + str(g.hooked.weight) + "LB", 160, 3, 0xffe45c)
    else:
        ctext("CAUGHT " + str(g.caught), 160, 3, 0x8ef0ff)
    sc = str(g.score) + "P"
    text(sc, 314 - len(sc) * 7, 3, 0xffffff)


def draw_reel_hud():
    h = g.hooked
    # Clean bottom fishing strip (32px tall): Tension bar + Distance bar + Counter-steer cue
    rect(0, 206, 320, 34, 0xd80e1624)
    rect(0, 205, 320, 1, 0x486488)

    # Left: LINE TENSION bar
    text("LINE", 8, 210, 0xc8d4e6)
    rect(40, 212, 108, 9, 0x202c40)
    t_col = 0x58e288 if g.tension < 50.0 else (0xffc838 if g.tension < 75.0 else 0xff343c)
    rect(41, 213, int(106 * clamp(g.tension / 100.0, 0.0, 1.0)), 7, t_col)

    # Left-bottom: DISTANCE TO POND bar
    text("POND", 8, 224, 0x62d4ff)
    rect(40, 226, 108, 9, 0x202c40)
    prog = clamp((h.z - ESCAPE_Z) / (EDGE_Z - ESCAPE_Z), 0.0, 1.0)
    rect(41, 227, int(106 * prog), 7, 0x58f0ff)

    # Right side: Clear Pull/Ease badge + Counter-steer arrow!
    blink = int(g.time * 12.0) % 2 == 0
    if g.h_phase == "fight":
        bg = 0xff343c if blink else 0xa81822
        fg = 0xffffff
        txt = "RED! LET GO!"
    elif g.h_phase == "warn":
        bg = 0xffe44c
        fg = 0x101824
        txt = "WATCH LINE!"
    else:
        bg = 0x48e8ff if act_down() else 0x246e98
        fg = 0x101824 if act_down() else 0xffffff
        txt = "PULL! [SPACE]"
    rect(160, 209, 152, 14, bg)
    ctext(txt, 236, 210, fg, shadow=False)

    # Simple counter-steer hint right underneath
    if g.h_drift > 0:
        scol = 0x58ff9c if g.counter_ok else 0xffe45c
        ctext("<< SWIM LEFT [A/LT]", 236, 225, scol)
    else:
        scol = 0x58ff9c if g.counter_ok else 0xffe45c
        ctext("SWIM RIGHT [D/RT] >>", 236, 225, scol)


def draw_hud():
    if g.flash > 0.01:
        a = int(clamp(g.flash, 0.0, 0.30) * 255)
        rect(0, 0, 320, 240, (a << 24) | (g.flash_col & 0xffffff))

    if g.mode == "verb":
        ui_verb_flash("FISH HIM!", "CAST HOTDOGS & REEL!", g.verb_t / 0.9, 0xffe44c)
        return

    if g.mode == "title":
        rect(28, 22, 264, 68, 0xd8101c30)
        rect(28, 22, 264, 2, 0xffd040)
        rect(28, 88, 264, 2, 0x48d8ff)
        ctext("MAN FISHER", 160, 32, 0xffe44c)
        ctext("A REVERSE FISHING GAME BY DINGLE", 160, 50, 0x98ecff)
        ctext("CAST HOTDOGS. HOOK HUMANS. REEL EM IN!", 160, 68, 0xffffff)

        rect(22, 154, 276, 44, 0xcc101a2a)
        ctext("WASD / ARROWS: SWIM & COUNTER-STEER", 160, 160, 0x8ef0ff)
        ctext("SPACE: CAST, TWITCH, HOOK & PULL!", 160, 176, 0xffe464)

        if int(g.time * 2.5) % 2 == 0:
            rect(82, 208, 156, 20, 0xe0ffe44c)
            ctext("PRESS SPACE TO FISH", 160, 212, 0x101824, shadow=False)
        return

    draw_top_hud()

    if g.toast_t > 0.0 and g.mode in ("cast", "casting", "lure"):
        rect(38, 22, 244, 16, 0xd0101a2c)
        ctext(g.toast_msg, 160, 24, g.toast_col)

    if g.mode == "cast":
        rect(0, 220, 320, 20, 0xd00e1624)
        if g.cast_charging:
            rect(46, 225, 228, 10, 0x243248)
            rect(47, 226, int(226 * g.cast_power), 8, mix_hex(0x58ff9c, 0xff5a48, g.cast_power))
            ctext("RELEASE [SPACE]!", 160, 223, 0xffffff)
        else:
            ctext("[LEFT/RIGHT] AIM   HOLD [SPACE] CAST", 160, 224, 0xffe45c)

    elif g.mode == "lure":
        rect(0, 220, 320, 20, 0xd00e1624)
        ctext("TAP [SPACE] TWITCH   DOWN/HOLD [SPACE] REEL", 160, 224, 0x98ecff)

    elif g.mode == "bite":
        blink = int(g.time * 14.0) % 2 == 0
        bg = 0xe8ff4838 if blink else 0xe8ffe44c
        fg = 0xffffff if blink else 0x101824
        rect(54, 88, 212, 42, bg)
        ctext("BITE!! TAP [SPACE]!", 160, 96, fg, shadow=False)
        frac = clamp(g.bite_timer / max(g.bite_max, 0.01), 0.0, 1.0)
        rect(70, 118, 180, 6, 0x141c2a)
        rect(71, 119, int(178 * frac), 4, 0xffffff)

    elif g.mode == "reel":
        draw_reel_hud()

    elif g.mode in ("catch", "lost_dog"):
        rect(22, 86, 276, 54, 0xdc101a2c)
        rect(22, 86, 276, 2, g.banner_col)
        rect(22, 138, 276, 2, g.banner_col)
        ctext(g.banner_title, 160, 95, g.banner_col)
        ctext(g.banner_sub, 160, 115, 0xffffff)

    elif g.mode == "gameover":
        rect(24, 46, 272, 146, 0xe4101a2c)
        rect(24, 46, 272, 2, 0xff5a68)
        rect(24, 190, 272, 2, 0xffe44c)
        ctext("OUT OF HOTDOGS!", 160, 56, 0xff6870)
        ctext("HUMANS CAUGHT: " + str(g.caught), 160, 80, 0xffffff)
        ctext("TOTAL WEIGHT:  " + str(g.total_lb) + " LBS", 160, 98, 0x98ecff)
        ctext("BIGGEST: " + g.biggest_name + " (" + str(g.biggest_lb) + "LB)", 160, 116, 0xffe44c)
        ctext("SCORE: " + str(g.score) + "   BEST: " + str(g.best_score), 160, 138, 0x98ffba)
        if not challenge_mode() and int(g.time * 2.5) % 2 == 0:
            rect(74, 162, 172, 20, 0xe8ffe44c)
            ctext("PRESS SPACE TO RETRY", 160, 166, 0x101824, shadow=False)


def _draw():
    cls(0x7ec2ee)
    sx = (rnd(2.0) - 1.0) * g.shake * 0.35
    sy = (rnd(2.0) - 1.0) * g.shake * 0.25
    cam(g.cam_x + sx, g.cam_y + sy, g.cam_z, g.cam_tx, g.cam_ty, g.cam_tz, 55)
    map_draw()
    draw_scenery()
    draw_water_surface()
    draw_cooler()
    draw_aroma_ring()
    draw_fish()
    draw_humans()

    tip = fish_rod_tip()
    if g.mode == "cast" and g.cast_charging:
        draw_cast_arc()
    if g.bait_out:
        if g.mode == "reel":
            if g.h_phase == "fight":
                lcol = 0xff343c
                lthick = 0.080
            elif g.h_phase == "warn":
                lcol = 0xffe44c
                lthick = 0.056
            else:
                lcol = 0x8ef4ff if g.counter_ok else 0xf2f8ff
                lthick = 0.048
            draw_fishing_line(tip, (g.bx, g.by, g.bz), lcol, 0.04, lthick)
        else:
            draw_fishing_line(tip, (g.bx, g.by + 0.25, g.bz), 0xf0f6ff, 0.32, 0.032)
        rot_y = g.time * 55.0
        model("hotdog", g.bx, g.by, g.bz, s=0.92, ry=rot_y)
    elif g.mode == "cast":
        model("hotdog", tip[0], tip[1] - 0.38, tip[2], s=0.78, ry=g.time * 40.0)

    draw_hud()
