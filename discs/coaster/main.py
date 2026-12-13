# COASTER
import math
from pyx_ui import ui_verb_flash
from pyx_score import endurance_score, fmt_detail

class Obj:
    pass

g = Obj()
g.best = 0

TABLE_W = 8.4
TABLE_D = 5.8
HALF_W = 4.2
HALF_D = 2.9
CAM_X = 0.0
CAM_Y = 12.0
CAM_Z = 11.2
CAM_FOV = 45.0

GUEST_SPOTS = [
    (-3.0, -3.55, 0.0, 0xff4b6e, 0xf2c6a0, 0x2d1d14),
    (0.0, -3.65, 0.0, 0x3b9eff, 0xd8a378, 0x4b2f1d),
    (3.0, -3.55, 0.0, 0x4be08a, 0xf5cfb0, 0xc77b30),
    (-4.85, -0.55, 1.57, 0xffbe3b, 0x8f5938, 0x181518),
    (4.85, -0.55, -1.57, 0xb566ff, 0xe8b994, 0x5c2c16),
    (-3.1, 3.45, 3.14, 0xff7043, 0xf3c9a4, 0x22222a),
    (3.1, 3.45, 3.14, 0x2de0d6, 0xc68c64, 0x1a1412),
    (-4.85, 1.55, 1.57, 0xff66c4, 0xf1c29b, 0x3d2415),
]

BG_DANCERS = [
    (-7.2, -5.2, 0xff44aa, 0xf2c6a0, 0x1e1824, 0.4),
    (-3.6, -6.4, 0x44e0ff, 0xc68c64, 0x2a1a12, 1.8),
    (3.8, -6.2, 0xffe044, 0xe8b994, 0x6b3018, 3.1),
    (7.1, -4.9, 0x66ff7a, 0x8f5938, 0x121218, 4.7),
]

# Beer varieties: (liquid_color, foam_color, puddle_color)
BEER_STYLES = [
    (0xe8a425, 0xfff5dc, 0xc47e18),  # Golden lager
    (0xd6681e, 0xffeacc, 0xb04d12),  # Amber ale
    (0xf2c83b, 0xfffbe6, 0xc99c22),  # Pale IPA
    (0x4f2616, 0xe6d2b8, 0x3a1a0d),  # Dark stout
    (0xe04868, 0xffdce4, 0xb5324e),  # Berry sour
]

PARTY_SHOUTS = [
    "WOOHOO!!",
    "PARTY TIME!!",
    "TURN IT UP!!",
    "OOPS! SPILLED!",
    "CHEERS!!",
    "MY JAM!!",
]

PARTY_LIGHTS = [0xff2e93, 0x2ee6ff, 0xffe033, 0x52ff7a, 0xb84dff]

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)

def lerp(a, b, f):
    return a + (b - a) * f

def hypot(a, b):
    return math.sqrt(a * a + b * b)

def ctext(s, y, col, small=False):
    cw = 4 if small else 7
    x = int(160 - len(s) * cw * 0.5)
    text(s, x + 1, y + 1, 0x080a10, small=small)
    text(s, x, y, col, small=small)

def otext(s, x, y, col, small=False):
    text(s, x + 1, y + 1, 0x080a10, small=small)
    text(s, x, y, col, small=small)

def screen_to_table(mx, my, target_y=0.0):
    fx = -CAM_X
    fy = -CAM_Y
    fz = -CAM_Z
    fl = math.sqrt(fx * fx + fy * fy + fz * fz)
    fx /= fl
    fy /= fl
    fz /= fl
    rx = 1.0
    ry = 0.0
    rz = 0.0
    ux = ry * fz - rz * fy
    uy = rz * fx - rx * fz
    uz = rx * fy - ry * fx

    half_h = math.tan(CAM_FOV * 0.5 * math.pi / 180.0)
    half_w = half_h * (320.0 / 240.0)

    ndc_x = (mx / 160.0) - 1.0
    ndc_y = 1.0 - (my / 120.0)

    dx = fx + rx * (ndc_x * half_w) + ux * (ndc_y * half_h)
    dy = fy + ry * (ndc_x * half_w) + uy * (ndc_y * half_h)
    dz = fz + rz * (ndc_x * half_w) + uz * (ndc_y * half_h)

    if abs(dy) < 0.0001:
        return 0.0, 0.0
    t_hit = (target_y - CAM_Y) / dy
    wx = CAM_X + dx * t_hit
    wz = CAM_Z + dz * t_hit
    return wx, wz

def world_to_screen(wx, wy, wz):
    fx = -CAM_X
    fy = -CAM_Y
    fz = -CAM_Z
    fl = math.sqrt(fx * fx + fy * fy + fz * fz)
    fx /= fl
    fy /= fl
    fz /= fl
    rx = 1.0
    ry = 0.0
    rz = 0.0
    ux = 0.0
    uy = -fz
    uz = fy

    dx = wx - CAM_X
    dy = wy - CAM_Y
    dz = wz - CAM_Z

    vx = dx * rx + dy * ry + dz * rz
    vy = dx * ux + dy * uy + dz * uz
    vz = dx * fx + dy * fy + dz * fz
    if vz <= 0.1:
        return -100, -100

    half_h = math.tan(CAM_FOV * 0.5 * math.pi / 180.0)
    half_w = half_h * (320.0 / 240.0)
    sx = 160.0 + (vx / (vz * half_w)) * 160.0
    sy = 120.0 - (vy / (vz * half_h)) * 120.0
    return int(sx), int(sy)

def spawn_particle(x, y, z, vx, vy, vz, r, col, life):
    if len(g.particles) > 120:
        g.particles.pop(0)
    p = Obj()
    p.x = x
    p.y = y
    p.z = z
    p.vx = vx
    p.vy = vy
    p.vz = vz
    p.r = r
    p.col = col
    p.life = life
    p.max_life = life
    g.particles.append(p)

def spawn_popup(wx, wy, wz, msg, col, life=1.25):
    pp = Obj()
    pp.x = wx
    pp.y = wy
    pp.z = wz
    pp.msg = msg
    pp.col = col
    pp.life = life
    pp.max_life = life
    g.popups.append(pp)

def add_spill(x, z, r=0.38, col=0xc47e18, is_beer=True):
    x = clamp(x, -HALF_W + 0.35, HALF_W - 0.35)
    z = clamp(z, -HALF_D + 0.35, HALF_D - 0.35)
    # Merge into nearby spill of same kind to keep table clean and legible
    for sp in g.spills:
        if hypot(sp.x - x, sp.z - z) < 0.52:
            sp.r = min(1.05, max(sp.r, r) + 0.12)
            if is_beer:
                sp.col = col
                sp.is_beer = True
            return sp
    if len(g.spills) >= 24:
        g.spills.pop(0)
    sp = Obj()
    sp.x = x
    sp.z = z
    sp.r = r
    sp.col = col
    sp.is_beer = is_beer
    sp.wobble = rnd(6.28)
    g.spills.append(sp)
    return sp

def setup_world():
    g.guests = []
    for i in range(len(GUEST_SPOTS)):
        gx, gz, rot, shirt, skin, hair = GUEST_SPOTS[i]
        gst = Obj()
        gst.idx = i
        gst.x = gx
        gst.z = gz
        gst.base_x = gx
        gst.base_z = gz
        gst.rot = rot
        gst.shirt = shirt
        gst.skin = skin
        gst.hair = hair
        gst.phase = rnd(6.28)
        gst.dance_style = i % 3
        gst.reach = 0.0
        gst.anger_t = 0.0
        gst.hype_t = 0.0
        gst.shout = ""
        gst.shout_t = 0.0
        gst.shout_col = 0xff7575
        gst.has_hat = (i % 2 == 0)
        g.guests.append(gst)

    g.drinks = []
    g.free_coasters = []
    g.spills = []
    g.particles = []
    g.popups = []
    g.bolts = []

    g.stain = 0.0
    g.anger = 0.0
    g.drinks_ok = 0
    g.spills_wiped = 0
    g.score = 0
    g.timer = 0.0
    g.spawn_cd = 1.2
    g.bump_cd = 3.8
    g.held = None
    g.mode = "hand"  # "hand" or "rag"
    g.wiping = False
    g.wipe_sound_cd = 0.0
    g.prev_lmb = False
    g.drag_dist = 0.0
    g.cursor_x = 0.0
    g.cursor_z = 0.0
    g.prev_cx = 0.0
    g.prev_cz = 0.0
    g.cursor_spd = 0.0
    g.slosh_drip_cd = 0.0
    g.host_x = 0.0
    g.host_z = 4.25
    g.sweat_t = 0.0
    g.shake = 0.0
    g.warn_msg = ""
    g.warn_t = 0.0
    g.lose_reason = ""
    g.cut_t = 0.0
    g.pile_count = 8

def start_intro():
    if challenge_mode():
        seed_rnd(challenge_seed())
    setup_world()
    g.state = "intro"
    g.submitted = False
    g.cut_t = 0.0
    add_drink_for_guest(1, 0.4, -1.65)
    g.guests[1].reach = 1.0
    add_spill(-1.4, -0.7, 0.48, 0xc47e18, True)

def start_play_now():
    if g.state != "intro":
        if challenge_mode():
            seed_rnd(challenge_seed())
        setup_world()
        add_drink_for_guest(1, 0.4, -1.65)
        add_spill(-1.4, -0.7, 0.48, 0xc47e18, True)
    g.state = "play"
    g.submitted = False
    g.spawn_cd = 1.8
    g.bump_cd = 3.5

def spot_clear(tx, tz, min_dist=1.0, ignore_drink=None):
    if hypot(tx, tz) < 1.15:
        return False
    for d in g.drinks:
        if d is not ignore_drink and not d.held and hypot(tx - d.x, tz - d.z) < min_dist:
            return False
    return True

def add_drink_for_guest(guest_idx, fx=None, fz=None):
    gst = g.guests[guest_idx]
    tx = fx
    tz = fz
    if tx is None:
        for _ in range(14):
            bx = clamp(gst.base_x * 0.62 + (rnd(2.2) - 1.1), -3.55, 3.55)
            bz = clamp(gst.base_z * 0.58 + (rnd(1.4) - 0.7), -2.25, 2.25)
            if spot_clear(bx, bz):
                tx = bx
                tz = bz
                break
        if tx is None:
            return False

    style = BEER_STYLES[int(rnd(len(BEER_STYLES)))]
    d = Obj()
    d.x = tx
    d.z = tz
    d.orig_x = tx
    d.orig_z = tz
    d.guest_idx = guest_idx
    d.has_coaster = False
    d.scored = False
    d.held = False
    d.hold_t = 0.0
    d.warned_hold = False
    d.sip_t = 13.0 + rnd(5.0)
    d.col = style[0]
    d.foam_col = style[1]
    d.puddle_col = style[2]
    d.drip_t = 0.35
    d.slosh = 0.0
    d.wobble_t = 0.45

    add_spill(tx, tz, 0.36, 0xb8d4e6, False)
    g.drinks.append(d)
    gst.reach = 0.9
    return True

def trigger_lose(mode):
    g.state = mode
    g.cut_t = 0.0
    g.held = None
    g.wiping = False
    g.shake = 0.35
    raw = g.drinks_ok * 100 + g.spills_wiped * 35 + int(g.timer) * 10
    g.score = endurance_score(raw, 2000.0)
    if g.score > g.best:
        g.best = g.score
    if mode == "lose_anger":
        g.lose_reason = "JUMPED AT YOUR OWN PARTY"
    else:
        g.lose_reason = "MAHOGANY RUINED BY BEER SPILLS"
    detail = fmt_detail(f"{g.drinks_ok}B {g.spills_wiped}W {int(g.timer)}S")
    if not g.submitted:
        g.submitted = True
        challenge_submit(g.score, detail)
    sfx("chaos", 0.9)

def pick_nearest_drink(wx, wz):
    best_d = None
    best_dist = 0.95
    for d in g.drinks:
        if not d.held:
            dist = hypot(wx - d.x, wz - d.z)
            if dist < best_dist:
                best_dist = dist
                best_d = d
    return best_d

def pick_nearest_free_coaster(wx, wz):
    best_c = None
    best_dist = 0.85
    for c in g.free_coasters:
        dist = hypot(wx - c.x, wz - c.z)
        if dist < best_dist:
            best_dist = dist
            best_c = c
    return best_c

def try_attach_coaster_to_held(wx, wz):
    if g.held is None or g.held.has_coaster:
        return False
    if hypot(wx, wz) < 1.05:
        g.held.has_coaster = True
        g.pile_count = max(3, g.pile_count - 1)
        if g.pile_count <= 3:
            g.pile_count = 8
        sfx("coaster", 0.9)
        spawn_popup(0.0, 0.95, 0.0, "COASTER ON!", 0xffe07d, 0.75)
        for _ in range(6):
            a = rnd(6.28)
            spawn_particle(0.0, 0.4, 0.0, math.cos(a) * 1.6, 1.8 + rnd(1.0), math.sin(a) * 1.6, 0.05, 0xffe07d, 0.35)
        return True
    fc = pick_nearest_free_coaster(wx, wz)
    if fc is not None:
        g.held.has_coaster = True
        g.free_coasters.remove(fc)
        sfx("coaster", 0.9)
        spawn_popup(fc.x, 0.95, fc.z, "COASTER ON!", 0xffe07d, 0.75)
        return True
    return False

def place_held_drink(wx, wz):
    d = g.held
    if d is None:
        return
    tx = clamp(wx, -HALF_W + 0.42, HALF_W - 0.42)
    tz = clamp(wz, -HALF_D + 0.42, HALF_D - 0.42)

    # Push out of center coaster pile if dropped right on it
    dist_c = hypot(tx, tz)
    if dist_c < 0.95:
        ang = math.atan2(tz, tx) if dist_c > 0.05 else 0.7
        tx = clamp(math.cos(ang) * 1.05, -HALF_W + 0.42, HALF_W - 0.42)
        tz = clamp(math.sin(ang) * 1.05, -HALF_D + 0.42, HALF_D - 0.42)

    # Nudge gently away from overlapping drinks
    for other in g.drinks:
        if other is not d and not other.held:
            dd = hypot(tx - other.x, tz - other.z)
            if dd < 0.62:
                ang = math.atan2(tz - other.z, tx - other.x) if dd > 0.02 else rnd(6.28)
                tx = clamp(other.x + math.cos(ang) * 0.66, -HALF_W + 0.42, HALF_W - 0.42)
                tz = clamp(other.z + math.sin(ang) * 0.66, -HALF_D + 0.42, HALF_D - 0.42)

    d.held = False
    d.x = tx
    d.z = tz
    d.slosh = min(1.0, d.slosh + 0.25)
    g.held = None

    spot_err = hypot(tx - d.orig_x, tz - d.orig_z)
    gst = g.guests[d.guest_idx]

    if d.has_coaster:
        if not d.scored:
            if spot_err <= 1.55:
                d.scored = True
                g.drinks_ok += 1
                g.anger = max(0.0, g.anger - 5.0)
                sfx("place", 0.9)
                spawn_popup(tx, 1.05, tz, "SAVED! +100", 0x7df78a, 1.1)
                for _ in range(8):
                    a = rnd(6.28)
                    sp = 0.8 + rnd(1.5)
                    spawn_particle(tx, 0.35, tz, math.cos(a) * sp, 1.8 + rnd(1.5), math.sin(a) * sp, 0.06, 0x9bff9e, 0.45)
            else:
                g.anger = min(100.0, g.anger + 14.0)
                gst.anger_t = 1.6
                gst.shout = "HEY WHERE'S MY BEER?!"
                gst.shout_col = 0xff7575
                gst.shout_t = 1.9
                g.shake = 0.16
                sfx("anger", 0.8)
                spawn_popup(tx, 1.05, tz, "MOVE NEAR OWNER!", 0xff806b, 1.1)
        else:
            # Moving an already-coaster-saved beer!
            if spot_err <= 1.75:
                sfx("place", 0.7)
                spawn_popup(tx, 0.95, tz, "MOVED!", 0x99e8ff, 0.7)
            else:
                g.anger = min(100.0, g.anger + 10.0)
                gst.anger_t = 1.4
                gst.shout = "YO DON'T TAKE MY BEER!"
                gst.shout_col = 0xff7575
                gst.shout_t = 1.8
                sfx("anger", 0.7)
                spawn_popup(tx, 0.95, tz, "TOO FAR!", 0xff806b, 0.9)
    else:
        # Placed a bare beer (allowed! e.g. moving it away from a spill)
        sfx("place", 0.6)
        spawn_popup(tx, 0.95, tz, "NEEDS COASTER!", 0xffe07d, 0.85)

    if g.anger >= 100.0:
        trigger_lose("lose_anger")

def trigger_party_bump():
    if len(g.guests) == 0:
        return
    gi = int(rnd(len(g.guests)))
    gst = g.guests[gi]
    gst.hype_t = 1.6
    gst.shout = PARTY_SHOUTS[int(rnd(len(PARTY_SHOUTS)))]
    gst.shout_col = 0xffe066
    gst.shout_t = 1.5
    g.shake = max(g.shake, 0.14)

    # Splash beer from a random table drink or near the hyped guest!
    spilled_any = False
    for dr in g.drinks:
        if not dr.held:
            dist = hypot(dr.x - gst.base_x * 0.6, dr.z - gst.base_z * 0.6)
            if dist < 2.8 or rnd(1.0) < 0.25:
                dr.wobble_t = 1.0
                dr.slosh = 1.0
                a = rnd(6.28)
                sx = dr.x + math.cos(a) * (0.45 + rnd(0.55))
                sz = dr.z + math.sin(a) * (0.45 + rnd(0.55))
                add_spill(sx, sz, 0.42 + rnd(0.22), dr.puddle_col, True)
                for _ in range(7):
                    pa = rnd(6.28)
                    ps = 1.0 + rnd(2.2)
                    spawn_particle(dr.x, 0.55, dr.z, math.cos(pa) * ps, 1.5 + rnd(1.8), math.sin(pa) * ps, 0.055, dr.col, 0.48)
                spilled_any = True

    if not spilled_any:
        # Guest splashes their own drink onto the edge of the table!
        sx = clamp(gst.base_x * 0.65 + (rnd(1.4) - 0.7), -HALF_W + 0.5, HALF_W - 0.5)
        sz = clamp(gst.base_z * 0.62 + (rnd(1.0) - 0.5), -HALF_D + 0.5, HALF_D - 0.5)
        style = BEER_STYLES[int(rnd(len(BEER_STYLES)))]
        add_spill(sx, sz, 0.48 + rnd(0.2), style[2], True)
        for _ in range(9):
            pa = rnd(6.28)
            ps = 1.2 + rnd(2.0)
            spawn_particle(sx, 0.45, sz, math.cos(pa) * ps, 1.6 + rnd(1.6), math.sin(pa) * ps, 0.055, style[0], 0.5)

    spawn_popup(clamp(gst.base_x * 0.65, -3.2, 3.2), 1.1, clamp(gst.base_z * 0.6, -2.0, 2.0), "SPILL!!", 0xffb347, 0.95)
    sfx("pickup", 0.45)

def update_wiping(d):
    g.wipe_sound_cd = max(0.0, g.wipe_sound_cd - d)
    scrub_power = 0.75 + min(2.6, g.cursor_spd * 0.24)
    kept_spills = []
    scrubbed_any = False

    for sp in g.spills:
        dist = hypot(g.cursor_x - sp.x, g.cursor_z - sp.z)
        if dist < sp.r + 0.58:
            scrubbed_any = True
            sp.r -= scrub_power * d
            g.stain = max(0.0, g.stain - 7.5 * d)
            if rnd(1.0) < 0.45:
                a = rnd(6.28)
                spawn_particle(
                    g.cursor_x + (rnd(0.4) - 0.2),
                    0.12,
                    g.cursor_z + (rnd(0.4) - 0.2),
                    math.cos(a) * 1.4,
                    0.9 + rnd(1.0),
                    math.sin(a) * 1.4,
                    0.045,
                    0xeef9ff if rnd(1.0) < 0.6 else 0x80f5ff,
                    0.35,
                )
            if sp.r <= 0.13:
                g.spills_wiped += 1
                g.stain = max(0.0, g.stain - 4.5)
                spawn_popup(sp.x, 0.85, sp.z, "WIPED! +35", 0x7ef7ff, 0.9)
                for _ in range(7):
                    a = rnd(6.28)
                    spawn_particle(sp.x, 0.15, sp.z, math.cos(a) * 1.8, 1.5 + rnd(1.2), math.sin(a) * 1.8, 0.05, 0x99f5ff, 0.4)
                sfx("place", 0.55)
                continue
        kept_spills.append(sp)

    g.spills = kept_spills
    if scrubbed_any and g.wipe_sound_cd <= 0.0:
        g.wipe_sound_cd = 0.22
        sfx("coaster", 0.3)

def update_particles(dt_s):
    alive = []
    for p in g.particles:
        p.life -= dt_s
        if p.life > 0:
            p.x += p.vx * dt_s
            p.y += p.vy * dt_s
            p.z += p.vz * dt_s
            p.vy -= 5.8 * dt_s
            if p.y < 0.03:
                p.y = 0.03
                p.vx *= 0.45
                p.vz *= 0.45
            alive.append(p)
    g.particles = alive

    pop_alive = []
    for pp in g.popups:
        pp.life -= dt_s
        if pp.life > 0:
            pp.y += 0.72 * dt_s
            pop_alive.append(pp)
    g.popups = pop_alive

def _init():
    psx(1, 1)
    g.over_t = 0.0
    g.verb_t = 0.0
    if challenge_mode():
        g.state = "title"
        start_play_now()
        g.state = "verb"
        g.verb_t = 0.0
    else:
        g.state = "title"
        g.submitted = False
        setup_world()
        add_drink_for_guest(0, -1.9, -1.5)
        add_drink_for_guest(5, -1.6, 1.4)
        add_drink_for_guest(2, 2.0, -1.3)
        g.drinks[0].has_coaster = True
        g.drinks[0].scored = True
        add_spill(1.2, 0.9, 0.55, 0xc47e18, True)

def _update():
    d = min(dt(), 0.05)
    update_particles(d)

    if g.shake > 0:
        g.shake = max(0.0, g.shake - d)
    if g.warn_t > 0:
        g.warn_t = max(0.0, g.warn_t - d)

    if g.state == "title":
        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            start_intro()
        return

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "play"
        return

    if g.state == "verb":
        ui_verb_flash("COAST IT!", "COASTERS UNDER BEERS, WIPE SPILLS!", g.verb_t / 0.9)
        return

    if g.state == "intro":
        g.cut_t += d
        g.sweat_t -= d
        if g.sweat_t <= 0:
            g.sweat_t = 0.14
            spawn_particle(
                g.host_x + (rnd(0.5) - 0.25),
                1.65,
                g.host_z,
                (rnd(2.4) - 1.2),
                1.2 + rnd(1.0),
                (rnd(2.4) - 1.2),
                0.055,
                0x7ce6ff,
                0.55,
            )
        if g.cut_t > 0.9 and g.cut_t < 1.95:
            if len(g.spills) > 0:
                g.spills[0].r = min(0.75, g.spills[0].r + 0.35 * d)
        if g.cut_t >= 2.5 or btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            start_play_now()
        return

    if g.state == "play":
        g.timer += d
        wx, wz = screen_to_table(mouse_x(), mouse_y(), 0.0)
        g.prev_cx = g.cursor_x
        g.prev_cz = g.cursor_z
        g.cursor_x = clamp(wx, -HALF_W, HALF_W)
        g.cursor_z = clamp(wz, -HALF_D, HALF_D)
        move_step = hypot(g.cursor_x - g.prev_cx, g.cursor_z - g.prev_cz)
        g.cursor_spd = move_step / max(d, 0.001)

        # Toggle RAG / HAND mode with Space, E, or W
        if keyp("space") or keyp("e") or keyp("w"):
            if g.mode == "hand":
                if g.held is not None:
                    place_held_drink(g.cursor_x, g.cursor_z)
                g.mode = "rag"
                sfx("coaster", 0.45)
            else:
                g.mode = "hand"
                sfx("pickup", 0.45)

        # Determine if actively wiping (RMB always wipes, or LMB in RAG mode)
        rmb = mouse_btn(1)
        lmb = mouse_btn(0)
        lmb_p = mouse_btnp(0)

        if rmb and g.held is not None:
            place_held_drink(g.cursor_x, g.cursor_z)

        g.wiping = rmb or (g.mode == "rag" and lmb)
        if g.wiping:
            update_wiping(d)
        elif g.mode == "hand":
            # Pick up or place beers (supports both click-click and drag-and-drop!)
            if lmb_p:
                if g.held is None:
                    dr = pick_nearest_drink(g.cursor_x, g.cursor_z)
                    if dr is not None:
                        dr.held = True
                        dr.hold_t = 0.0
                        dr.warned_hold = False
                        g.held = dr
                        g.drag_dist = 0.0
                        sfx("pickup", 0.85)
                else:
                    if not g.held.has_coaster and try_attach_coaster_to_held(g.cursor_x, g.cursor_z):
                        g.drag_dist = 0.0
                    else:
                        place_held_drink(g.cursor_x, g.cursor_z)

            if g.held is not None:
                if lmb:
                    g.drag_dist += move_step
                # Auto-attach coaster when sweeping a bare beer over center pile or free coaster!
                if not g.held.has_coaster:
                    try_attach_coaster_to_held(g.cursor_x, g.cursor_z)
                # Slosh when whipping a held beer around fast!
                g.slosh_drip_cd = max(0.0, g.slosh_drip_cd - d)
                g.held.slosh = lerp(g.held.slosh, clamp(g.cursor_spd * 0.08, 0.0, 1.0), min(1.0, d * 10.0))
                if g.cursor_spd > 15.5 and g.slosh_drip_cd <= 0.0:
                    g.slosh_drip_cd = 0.28
                    add_spill(g.cursor_x, g.cursor_z, 0.28, g.held.puddle_col, True)
                    spawn_particle(g.cursor_x, 0.9, g.cursor_z, (rnd(2.0) - 1.0), 1.4, (rnd(2.0) - 1.0), 0.045, g.held.foam_col, 0.38)
                # Release LMB after dragging drops the beer right there
                if (not lmb) and g.prev_lmb and g.drag_dist > 0.35:
                    if hypot(g.cursor_x, g.cursor_z) > 0.95:
                        place_held_drink(g.cursor_x, g.cursor_z)

        g.prev_lmb = lmb

        # Host scurries around the front edge toward cursor
        target_hx = clamp(g.cursor_x * 0.9, -3.9, 3.9)
        target_hz = 4.2 if g.cursor_z > -1.5 else 3.75
        g.host_x = lerp(g.host_x, target_hx, min(1.0, d * 8.5))
        g.host_z = lerp(g.host_z, target_hz, min(1.0, d * 6.5))

        # Host sweat beads scale with panic
        panic = max(g.stain, g.anger) / 100.0
        g.sweat_t -= d
        if g.sweat_t <= 0:
            g.sweat_t = lerp(0.55, 0.09, panic)
            spawn_particle(
                g.host_x + (rnd(0.4) - 0.2),
                1.72,
                g.host_z,
                (rnd(2.6) - 1.3),
                1.1 + rnd(1.0),
                (rnd(2.0) - 1.0),
                0.05,
                0x7ce6ff,
                0.5,
            )

        # Guests animate
        for gst in g.guests:
            if gst.reach > 0:
                gst.reach = max(0.0, gst.reach - d * 1.4)
            if gst.anger_t > 0:
                gst.anger_t = max(0.0, gst.anger_t - d)
            if gst.hype_t > 0:
                gst.hype_t = max(0.0, gst.hype_t - d)
            if gst.shout_t > 0:
                gst.shout_t = max(0.0, gst.shout_t - d)

        # Spawn new beers
        g.spawn_cd -= d
        bare_count = 0
        for dr in g.drinks:
            if not dr.has_coaster:
                bare_count += 1
        if g.spawn_cd <= 0 and len(g.drinks) < 10 and bare_count < 6:
            gi = int(rnd(len(GUEST_SPOTS)))
            if add_drink_for_guest(gi):
                sfx("pickup", 0.35)
            interval = max(1.3, 2.9 - g.timer * 0.022)
            g.spawn_cd = interval * (0.8 + rnd(0.4))

        # Party dancers occasionally bump the table and splash beer!
        g.bump_cd -= d
        if g.bump_cd <= 0.0:
            trigger_party_bump()
            g.bump_cd = max(2.8, 6.2 - g.timer * 0.03) * (0.8 + rnd(0.4))

        # Update spills -> slowly stain the mahogany until wiped!
        spill_stain_rate = 0.0
        for sp in g.spills:
            spill_stain_rate += (1.15 if sp.is_beer else 0.75) * sp.r
        g.stain = min(100.0, g.stain + spill_stain_rate * d)

        # Update drinks
        kept_drinks = []
        for dr in g.drinks:
            if dr.wobble_t > 0:
                dr.wobble_t = max(0.0, dr.wobble_t - d)
            if not dr.held:
                dr.slosh = max(0.0, dr.slosh - d * 1.4)

            if dr.held:
                dr.hold_t += d
                if dr.hold_t > 4.8:
                    gst = g.guests[dr.guest_idx]
                    g.anger = min(100.0, g.anger + 7.5 * d)
                    gst.anger_t = 0.5
                    if not dr.warned_hold:
                        dr.warned_hold = True
                        gst.shout = "HEY WHERE'S MY BEER?!"
                        gst.shout_col = 0xff7575
                        gst.shout_t = 1.9
                        sfx("anger", 0.7)
                kept_drinks.append(dr)
            elif not dr.has_coaster:
                # Bare sweating beer grows spills underneath it!
                g.stain = min(100.0, g.stain + (1.2 + min(1.2, g.timer * 0.015)) * d)
                dr.drip_t -= d
                if dr.drip_t <= 0:
                    dr.drip_t = 0.55 + rnd(0.35)
                    add_spill(dr.x, dr.z, 0.42, 0xb8d4e6, False)
                    a = rnd(6.28)
                    spawn_particle(
                        dr.x + math.cos(a) * 0.24,
                        0.45,
                        dr.z + math.sin(a) * 0.24,
                        math.cos(a) * 0.25,
                        -0.1,
                        math.sin(a) * 0.25,
                        0.035,
                        0x99e9ff,
                        0.35,
                    )
                kept_drinks.append(dr)
            else:
                dr.sip_t -= d
                if dr.sip_t <= 0:
                    if len(g.free_coasters) < 4:
                        fc = Obj()
                        fc.x = dr.x
                        fc.z = dr.z
                        g.free_coasters.append(fc)
                else:
                    kept_drinks.append(dr)
        g.drinks = kept_drinks

        g.score = g.drinks_ok * 100 + g.spills_wiped * 35 + int(g.timer) * 10
        if g.stain >= 100.0:
            trigger_lose("lose_stain")
            return
        if g.anger >= 100.0:
            trigger_lose("lose_anger")
            return
        return

    if g.state == "lose_anger":
        g.cut_t += d
        for gst in g.guests:
            gst.x = lerp(gst.x, g.host_x + (rnd(0.6) - 0.3), d * 3.2)
            gst.z = lerp(gst.z, g.host_z + (rnd(0.6) - 0.3), d * 3.2)
        if rnd(1.0) < 0.45:
            a = rnd(6.28)
            spawn_particle(
                g.host_x + (rnd(1.2) - 0.6),
                0.8 + rnd(0.8),
                g.host_z + (rnd(1.2) - 0.6),
                math.cos(a) * 3.5,
                2.5 + rnd(2.0),
                math.sin(a) * 3.5,
                0.08,
                0xffe066 if rnd(1) < 0.5 else 0xff5555,
                0.45,
            )
        if g.cut_t >= 2.7 or (g.cut_t > 0.9 and (btnp(4) or mouse_btnp(0) or keyp("space"))):
            g.state = "over"
            g.over_t = t()
        return

    if g.state == "lose_stain":
        g.cut_t += d
        if g.cut_t < 1.1:
            for side in (-0.16, 0.16):
                spawn_particle(
                    g.host_x + side,
                    1.62,
                    g.host_z - 0.25,
                    side * 1.4,
                    0.8,
                    -1.2 - rnd(0.6),
                    0.075,
                    0x5ecfff,
                    0.55,
                )
        else:
            if int(g.cut_t * 14) != int((g.cut_t - d) * 14):
                ang = rnd(6.28)
                b = Obj()
                b.x = g.host_x
                b.y = 1.2
                b.z = g.host_z - 0.3
                b.vx = math.cos(ang) * 18.0
                b.vy = (rnd(4.0) - 1.0)
                b.vz = math.sin(ang) * 18.0
                b.life = 0.7
                b.col = 0xff4560 if rnd(1) < 0.5 else 0x55ffaa
                g.bolts.append(b)
                g.shake = 0.08
                sfx("coaster", 0.5)
            for gst in g.guests:
                dx = gst.x - g.host_x
                dz = gst.z - g.host_z
                dl = max(0.2, hypot(dx, dz))
                gst.x += (dx / dl) * 2.5 * d
                gst.z += (dz / dl) * 2.5 * d

        alive_b = []
        for b in g.bolts:
            b.life -= d
            if b.life > 0:
                b.x += b.vx * d
                b.y += b.vy * d
                b.z += b.vz * d
                alive_b.append(b)
        g.bolts = alive_b

        if g.cut_t >= 2.9 or (g.cut_t > 1.0 and (btnp(4) or mouse_btnp(0) or keyp("space"))):
            g.state = "over"
            g.over_t = t()
        return

    if g.state == "over":
        if not challenge_mode() and (t() - g.over_t > 0.55):
            if btnp(4) or keyp("r") or keyp("space") or keyp("enter") or mouse_btnp(0):
                start_intro()

def draw_dancing_person(gx, gz, shirt, skin, hair, phase, style, tm, anger_t=0.0, hype_t=0.0, reach=0.0, has_hat=False):
    # 128 BPM dance beat!
    beat = tm * 13.4 + phase
    bounce = abs(math.sin(beat * 0.5)) * (0.28 if hype_t > 0 else 0.16)
    sway_x = math.sin(beat * 0.5) * (0.22 if hype_t > 0 else 0.13)
    sway_z = math.cos(beat * 0.5) * 0.08
    if anger_t > 0:
        sway_x += math.sin(tm * 34.0 + phase) * 0.1

    px = gx + sway_x
    pz = gz + sway_z

    # Dancing legs
    l_lift = max(0.0, math.sin(beat * 0.5)) * 0.18
    r_lift = max(0.0, -math.sin(beat * 0.5)) * 0.18
    cyl(px - 0.17, -1.4 + l_lift, pz, 0.12, 0.9, 0x22273a)
    cyl(px + 0.17, -1.4 + r_lift, pz, 0.12, 0.9, 0x22273a)

    # Torso
    shirt_col = 0xff4a4a if anger_t > 0 else shirt
    cyl(px, -0.5 + bounce, pz, 0.36, 1.05, shirt_col)

    # Head + hair + optional party hat
    hy = 0.85 + bounce + math.sin(beat) * 0.04
    sphere(px, hy, pz, 0.3, skin)
    sphere(px, hy + 0.11, pz, 0.28, hair)
    if has_hat:
        shape("cone", px, hy + 0.42, pz, 0.34, 0.42, 0.34, PARTY_LIGHTS[int(phase * 3) % len(PARTY_LIGHTS)])

    # Animated pumping arms!
    if style == 0:
        # Both hands in the air pumping!
        la_y = 0.95 + bounce + math.sin(beat) * 0.28
        ra_y = 0.95 + bounce - math.sin(beat) * 0.28
        tube(px - 0.32, 0.38 + bounce, pz, px - 0.58, la_y, pz, 0.085, skin)
        tube(px + 0.32, 0.38 + bounce, pz, px + 0.58, ra_y, pz, 0.085, skin)
    elif style == 1:
        # Disco point!
        p_y = 1.05 + bounce + math.sin(beat * 0.5) * 0.35
        tube(px - 0.32, 0.38 + bounce, pz, px - 0.55, 0.15 + bounce, pz, 0.085, skin)
        tube(px + 0.32, 0.38 + bounce, pz, px + 0.62, p_y, pz - 0.15, 0.085, skin)
    else:
        # Side-to-side wave!
        w_off = math.sin(beat * 0.5) * 0.3
        tube(px - 0.32, 0.38 + bounce, pz, px - 0.62 + w_off, 0.72 + bounce, pz, 0.085, skin)
        tube(px + 0.32, 0.38 + bounce, pz, px + 0.62 + w_off, 0.72 + bounce, pz, 0.085, skin)

    # Reaching arm toward table when setting down a beer
    if reach > 0:
        tx = lerp(px, px * 0.52, reach)
        tz = lerp(pz, pz * 0.52, reach)
        tube(px, 0.32 + bounce, pz, tx, 0.38, tz, 0.09, skin)

def draw_host(tm):
    hx = g.host_x
    hz = g.host_z
    bob = math.sin(tm * 10.0) * 0.06
    cyl(hx, -0.5 + bob, hz, 0.34, 1.1, 0x1c2130)
    cube(hx, 0.2 + bob, hz - 0.28, 0.22, 0.55, 0.08, 0xf2f4fa)
    cube(hx, 0.42 + bob, hz - 0.33, 0.18, 0.09, 0.06, 0xd63649)
    head_col = 0xffb3a7 if (g.stain > 60 or g.anger > 60) else 0xf5cfb0
    sphere(hx, 0.92 + bob, hz, 0.31, head_col)
    sphere(hx, 1.04 + bob, hz + 0.04, 0.28, 0x2b1e16)
    if g.state == "play":
        ax = lerp(hx, g.cursor_x, 0.44)
        az = lerp(hz, g.cursor_z, 0.44)
        tube(hx + 0.2, 0.3 + bob, hz - 0.15, ax, 0.55, az, 0.075, 0x1c2130)
    if g.state == "lose_stain" and g.cut_t >= 1.1:
        cube(hx + 0.28, 0.72, hz - 0.42, 0.16, 0.18, 0.48, 0x454f66)
        cube(hx + 0.28, 0.76, hz - 0.66, 0.12, 0.12, 0.18, 0xff4560)

def draw_drink(d, x, y, z, hover=False, tm=0.0):
    if d.has_coaster:
        cyl(x, y, z, 0.4, 0.055, 0xd19a5e)
        cyl(x, y + 0.05, z, 0.35, 0.015, 0xa1703e)
        cup_y = y + 0.06
    else:
        cup_y = y

    # Slosh wobble offset
    wob = 0.0
    if d.wobble_t > 0 or d.slosh > 0.05:
        wob = math.sin(tm * 26.0 + d.guest_idx) * (0.045 * max(d.slosh, d.wobble_t))

    # Beer mug body (amber/gold beer + thick frothy foam head + mug handle)
    cyl(x + wob, cup_y, z, 0.24, 0.54, d.col)
    # Mug glass base rim
    cyl(x, cup_y, z, 0.26, 0.06, 0xd8eef8)
    # Frothy beer foam overflowing top!
    cyl(x + wob * 1.4, cup_y + 0.5, z, 0.27, 0.12, d.foam_col)
    sphere(x + wob * 1.5 + 0.08, cup_y + 0.62, z - 0.04, 0.11, d.foam_col)
    sphere(x + wob * 1.5 - 0.07, cup_y + 0.61, z + 0.05, 0.1, d.foam_col)
    # Mug handle
    cube(x + wob + 0.26, cup_y + 0.28, z, 0.12, 0.28, 0.07, 0xd8eef8)

    if hover:
        ring_col = 0xffe875 if not d.has_coaster else 0x80f2ff
        cyl(x, 0.014, z, 0.44, 0.015, ring_col)

def draw_rag(x, z, tm, active):
    scrub = math.sin(tm * 28.0) * (0.14 if active else 0.03)
    ry_deg = math.sin(tm * 18.0) * (18.0 if active else 4.0)
    y = 0.06 if active else 0.22
    # White bar towel with red stripe
    cube(x + scrub, y, z, 0.62, 0.06, 0.46, 0xf2f6ff, ry=ry_deg)
    cube(x + scrub, y + 0.035, z, 0.62, 0.02, 0.12, 0xe84358, ry=ry_deg)
    if active:
        cyl(x, 0.014, z, 0.56, 0.01, 0x80f2ff)

def draw_party_environment(tm):
    beat_pulse = 0.5 + 0.5 * math.sin(tm * 13.4)
    light_idx = int(tm * 2.2) % len(PARTY_LIGHTS)
    pcol1 = PARTY_LIGHTS[light_idx]
    pcol2 = PARTY_LIGHTS[(light_idx + 2) % len(PARTY_LIGHTS)]

    # Pulsing light
    light(0.45 * math.cos(tm * 0.8), 0.85, 0.35, 0.40 + beat_pulse * 0.12)
    fog(0x180e24, 18, 42)

    # Party floor
    plane(0, -1.45, 0, 28, 28, 0x22172e, tex=True, uv=4)

    # Sweeping colored disco spotlight pools on the floor!
    for si in range(5):
        ang = tm * (0.9 + si * 0.18) + si * 1.25
        rad = 6.2 + math.sin(tm * 1.7 + si) * 1.6
        sx = math.cos(ang) * rad
        sz = math.sin(ang) * rad * 0.72 - 0.8
        cyl(sx, -1.43, sz, 1.45 + beat_pulse * 0.25, 0.03, PARTY_LIGHTS[si])

    # Overhead disco ball & party string lights (far back)
    sphere(0, 4.6, -2.5, 0.65, 0xeef6ff)
    for fi in range(6):
        fa = tm * 2.4 + fi * 1.047
        cube(math.cos(fa) * 0.66, 4.6 + math.sin(fa * 2.0) * 0.25, -2.5 + math.sin(fa) * 0.66, 0.16, 0.16, 0.16, PARTY_LIGHTS[fi % len(PARTY_LIGHTS)])

    # Corner party speakers thumping to the beat!
    woofer = 0.38 + beat_pulse * 0.1
    for spx in (-6.8, 6.8):
        cube(spx, -0.1, -4.6, 1.35, 2.6, 1.2, 0x1a1c28)
        cyl(spx, 0.35, -3.95, woofer, 0.08, pcol1)
        cyl(spx, -0.55, -3.95, woofer * 1.15, 0.08, pcol2)

    # Background dancers partying on the dancefloor!
    for bdx, bdz, bshirt, bskin, bhair, bph in BG_DANCERS:
        draw_dancing_person(bdx, bdz, bshirt, bskin, bhair, bph, int(bph) % 3, tm, 0.0, 0.5, 0.0, True)

def draw_scene():
    tm = t()
    draw_party_environment(tm)

    # Mahogany table legs
    for lx in (-3.6, 3.6):
        for lz in (-2.4, 2.4):
            cube(lx, -0.82, lz, 0.32, 1.25, 0.32, 0x3b1b12)

    # Mahogany table rim + glossy tabletop (top surface at y = 0.0)
    cube(0, -0.22, 0, TABLE_W + 0.3, 0.32, TABLE_D + 0.3, 0x421d13)
    cube(0, -0.14, 0, TABLE_W, 0.28, TABLE_D, 0x6b2f1f)
    cube(0, -0.02, 0, TABLE_W - 0.25, 0.04, TABLE_D - 0.25, 0x7a3825)

    # Wipeable beer spills & condensation rings on the mahogany
    for sp in g.spills:
        if sp.is_beer:
            # Shiny beer puddle + foam highlight dot
            cyl(sp.x, 0.005, sp.z, sp.r, 0.012, sp.col)
            cyl(sp.x + sp.r * 0.28, 0.009, sp.z - sp.r * 0.2, sp.r * 0.32, 0.012, 0xffe8b0)
        else:
            cyl(sp.x, 0.004, sp.z, sp.r, 0.01, sp.col)
            cyl(sp.x, 0.008, sp.z, max(0.06, sp.r - 0.08), 0.012, 0x7a3825)

    # Center coaster pile (glows when holding a bare beer!)
    need_coaster = (g.held is not None and not g.held.has_coaster)
    if need_coaster:
        pulse = 0.56 + 0.09 * math.sin(tm * 10.0)
        cyl(0, 0.01, 0, pulse, 0.02, 0xffe875)
    for ci in range(g.pile_count):
        c_col = 0xd49c62 if (ci % 2 == 0) else 0xba834b
        cyl(0, 0.01 + ci * 0.05, 0, 0.42, 0.045, c_col)

    # Free coasters on table
    for fc in g.free_coasters:
        if need_coaster:
            cyl(fc.x, 0.01, fc.z, 0.48, 0.015, 0xffe875)
        cyl(fc.x, 0.015, fc.z, 0.38, 0.045, 0xc9935b)

    # Ghost target ring for held beer's owner zone
    if g.held is not None:
        ox = g.held.orig_x
        oz = g.held.orig_z
        dist_ok = hypot(g.cursor_x - ox, g.cursor_z - oz) <= 1.55
        ghost_col = 0x6eff8b if (g.held.has_coaster and dist_ok) else (0xff6b6b if g.held.has_coaster else 0x99e0ff)
        cyl(ox, 0.012, oz, 0.48 + 0.06 * math.sin(tm * 8.0), 0.015, ghost_col)
        cyl(ox, 0.016, oz, 0.34, 0.018, 0x7a3825)
        if g.held.has_coaster:
            tube(ox, 0.05, oz, g.cursor_x, 0.05, g.cursor_z, 0.03, ghost_col)

    # Dancing guests around the table
    for gst in g.guests:
        draw_dancing_person(
            gst.x, gst.z, gst.shirt, gst.skin, gst.hair,
            gst.phase, gst.dance_style, tm,
            gst.anger_t, gst.hype_t, gst.reach, gst.has_hat,
        )

    # Host
    draw_host(tm)

    # Beers on table
    near_dr = None
    if g.state == "play" and g.held is None and g.mode == "hand" and not g.wiping:
        near_dr = pick_nearest_drink(g.cursor_x, g.cursor_z)
    for dr in g.drinks:
        if not dr.held:
            draw_drink(dr, dr.x, 0.015, dr.z, hover=(dr == near_dr), tm=tm)

    # Held beer floating at cursor
    if g.held is not None:
        draw_drink(g.held, g.cursor_x, 0.82 + 0.06 * math.sin(tm * 9.0), g.cursor_z, hover=False, tm=tm)
        cyl(g.cursor_x, 0.012, g.cursor_z, 0.25, 0.01, 0x2b120c)

    # Wiping rag when wiping or in RAG mode
    if g.state == "play" and (g.wiping or g.mode == "rag"):
        draw_rag(g.cursor_x, g.cursor_z, tm, g.wiping)
    elif g.state == "play" and g.held is None and near_dr is None:
        cyl(g.cursor_x, 0.012, g.cursor_z, 0.16, 0.01, 0xfff0aa)

    # Lose-anger brawl dust cloud
    if g.state == "lose_anger":
        for bi in range(9):
            ang = tm * 6.0 + bi * 0.7
            rad = 0.65 + 0.35 * math.sin(tm * 11.0 + bi)
            bx = g.host_x + math.cos(ang) * rad
            bz = g.host_z + math.sin(ang) * rad
            by = 0.55 + abs(math.sin(tm * 9.0 + bi * 1.3)) * 0.85
            sphere(bx, by, bz, 0.55 + 0.15 * math.sin(tm * 7.0 + bi), 0xe6e0d5 if bi % 2 == 0 else 0xc4bcb0)

    # Blaster bolts during lose_stain
    for b in g.bolts:
        tube(b.x, b.y, b.z, b.x - b.vx * 0.07, b.y - b.vy * 0.07, b.z - b.vz * 0.07, 0.09, b.col)

    # Particles
    for p in g.particles:
        sphere(p.x, p.y, p.z, p.r, p.col)

def draw_bar(x, y, w, h, pct, col, label):
    rect(x, y, w, h, 0xc010131c)
    rect(x + 1, y + 1, w - 2, h - 2, 0xff222638)
    fill = int((w - 4) * clamp(pct / 100.0, 0.0, 1.0))
    if fill > 0:
        rect(x + 2, y + 2, fill, h - 4, col)
    otext(f"{label} {int(pct)}%", x + 4, y + 2, 0xffffff, small=True)

def _draw():
    cls(0x180e24)
    tm = t()

    if g.state == "title":
        cam(math.sin(tm * 0.38) * 2.2, 10.6, 11.8, 0, 0, 0, 45)
    elif g.state == "intro":
        if g.cut_t < 0.9:
            cam(1.5, 5.2, 6.2, 0.4, 0.5, -1.2, 42)
        elif g.cut_t < 1.95:
            f = clamp((g.cut_t - 0.9) / 0.6, 0.0, 1.0)
            cam(lerp(1.5, 0.9, f), lerp(5.2, 1.65, f), lerp(6.2, -0.1, f), 0.4, 0.25, -1.65, 38)
        else:
            f = clamp((g.cut_t - 1.95) / 0.55, 0.0, 1.0)
            cam(lerp(0.9, CAM_X, f), lerp(1.65, CAM_Y, f), lerp(-0.1, CAM_Z, f), lerp(0.4, 0.0, f), lerp(0.25, 0.0, f), lerp(-1.65, 0.0, f), lerp(38, CAM_FOV, f))
    elif g.state == "lose_stain":
        cam(g.host_x * 0.5, 4.2, 7.8, g.host_x * 0.6, 0.9, g.host_z - 0.8, 42)
    else:
        sx = (rnd(0.35) - 0.175) * (g.shake / 0.35) if g.shake > 0 else 0.0
        sy = (rnd(0.35) - 0.175) * (g.shake / 0.35) if g.shake > 0 else 0.0
        cam(CAM_X + sx, CAM_Y + sy, CAM_Z, 0, 0, 0, CAM_FOV)

    draw_scene()

    if g.state == "title":
        rect(0, 14, 320, 66, 0xb8100d1e)
        ctext("COASTER", 20, 0xffe07d)
        ctext("HOUSE PARTY CHAOS! SAVE THE MAHOGANY!", 37, 0xff80d5, small=True)
        ctext("LMB DRAG: MOVE BEERS & GRAB COASTERS", 49, 0x99e8ff, small=True)
        ctext("RMB DRAG (OR SPACE): WIPE BEER SPILLS!", 61, 0x7df78a, small=True)
        rect(44, 186, 232, 34, 0xc0100d1e)
        ctext("CLICK OR PRESS SPACE TO PARTY", 193, 0x7df78a, small=True)
        if g.best > 0:
            ctext(f"BEST SCORE: {g.best}", 206, 0xffe07d, small=True)
        return

    if g.state == "verb":
        ui_verb_flash("COAST IT!", "COASTERS UNDER BEERS, WIPE SPILLS!", g.verb_t / 0.9)
        return

    if g.state == "intro":
        rect(0, 198, 320, 32, 0xb00e1018)
        if g.cut_t < 0.95:
            ctext("THE PARTY IS WILD AND BEERS ARE SPILLING...", 204, 0xffffff, small=True)
        elif g.cut_t < 1.95:
            ctext("*SPLASH!* BEER PUDDLES ON BARE WOOD!!", 204, 0xffcf70, small=True)
        else:
            ctext("MY MAHOGANY!!", 204, 0xff6b6b)
        otext("SPACE/CLICK SKIP", 246, 6, 0xb0b8cc, small=True)
        return

    if g.state == "play":
        # Top HUD bar
        rect(0, 0, 320, 26, 0xc80e0c18)
        otext(f"SCORE {g.score}", 5, 4, 0xffe07d, small=True)
        otext(f"OK:{g.drinks_ok} WIPED:{g.spills_wiped}", 5, 15, 0xd0e8ff, small=True)

        # Tool mode pill
        is_rag = g.wiping or (g.mode == "rag")
        pill_col = 0xff226677 if is_rag else 0xff3b2a54
        rect(98, 4, 40, 18, pill_col)
        otext("RAG" if is_rag else "HAND", 104, 10, 0x80f8ff if is_rag else 0xffe07d, small=True)

        stain_col = 0xff4f5e if g.stain > 70 else (0xffb347 if g.stain > 40 else 0x67d2ff)
        anger_col = 0xff4f5e if g.anger > 70 else (0xff9f43 if g.anger > 40 else 0x6ee787)
        draw_bar(142, 6, 84, 13, g.stain, stain_col, "STAIN")
        draw_bar(230, 6, 84, 13, g.anger, anger_col, "ANGER")

        # Guest shouts
        for gst in g.guests:
            if gst.shout_t > 0:
                sx, sy = world_to_screen(gst.x, 1.55, gst.z)
                sx = clamp(sx - len(gst.shout) * 2, 4, 316 - len(gst.shout) * 4)
                sy = clamp(sy, 28, 206)
                rect(sx - 3, sy - 2, len(gst.shout) * 4 + 6, 12, 0xd818080c)
                otext(gst.shout, sx, sy, gst.shout_col, small=True)

        # Floating popups
        for pp in g.popups:
            sx, sy = world_to_screen(pp.x, pp.y, pp.z)
            if 0 < sx < 320 and 20 < sy < 220:
                px = clamp(sx - len(pp.msg) * 2, 4, 316 - len(pp.msg) * 4)
                otext(pp.msg, px, sy, pp.col, small=True)

        if g.warn_t > 0:
            rect(52, 30, 216, 14, 0xd0381014)
            ctext(g.warn_msg, 33, 0xffcf70, small=True)

        # Bottom control hint bar
        rect(0, 224, 320, 16, 0xc80e0c18)
        if g.wiping or g.mode == "rag":
            ctext("SCRUB OVER SPILLS TO WIPE!  (SPACE: HAND MODE)", 228, 0x80f8ff, small=True)
        elif g.held is None:
            ctext("LMB DRAG: MOVE ANY BEER   RMB/SPACE: WIPE SPILLS", 228, 0x99e0ff, small=True)
        elif not g.held.has_coaster:
            ctext("SWEEP OVER CENTER COASTER PILE, THEN SET DOWN", 228, 0xffe07d, small=True)
        else:
            ctext("DROP NEAR GREEN RING (OR MOVE OUT OF SPILLS)", 228, 0x7df78a, small=True)
        return

    if g.state == "lose_anger":
        rect(0, 12, 320, 26, 0xd020080a)
        ctext("JUMPED AT YOUR OWN PARTY!", 19, 0xff6b6b)
        if int(tm * 8) % 2 == 0:
            otext("POW!", 92, 132, 0xffe066)
            otext("BAM!", 192, 114, 0xff6b6b)
        else:
            otext("WHACK!", 138, 102, 0xffffff)
        return

    if g.state == "lose_stain":
        rect(0, 12, 320, 26, 0xd0180c24)
        ctext("MAHOGANY RUINED BY SPILLS!", 19, 0x7ce6ff)
        if g.cut_t >= 1.1:
            ctext("*PEW PEW PEW!*", 44, 0xff5577, small=True)
        return

    if g.state == "over":
        rect(34, 36, 252, 168, 0xe20e101a)
        ctext("PARTY OVER", 46, 0xff6b6b)
        ctext(g.lose_reason, 64, 0xffe07d, small=True)
        ctext(f"FINAL SCORE: {g.score}", 86, 0xffffff)
        ctext(f"BEERS SAVED:  {g.drinks_ok} x 100 = {g.drinks_ok * 100}", 108, 0x99e0ff, small=True)
        ctext(f"SPILLS WIPED: {g.spills_wiped} x 35 = {g.spills_wiped * 35}", 120, 0x80f8ff, small=True)
        ctext(f"SURVIVED:     {int(g.timer)}S x 10 = {int(g.timer) * 10}", 132, 0x99e0ff, small=True)
        if not challenge_mode():
            ctext(f"BEST SCORE:   {g.best}", 150, 0x7df78a, small=True)
            ctext("CLICK, SPACE, OR R TO HOST AGAIN", 178, 0xd0d8ea, small=True)
