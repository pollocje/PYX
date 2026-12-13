# GET FRYIN
# First-person restaurant line cook pan greaser — by Dingle!
#   Z / SPACE (btn 4): Drop a slab of butter into the pan
#   ARROWS / WASD:     Tilt the frying pan with real physics to coat it fully
#   X / K (btn 5) x2:  Press TWICE to crack an egg in & slide pan to the Chef!
import math
from pyx_ui import ui_verb_flash
from pyx_score import endurance_score, fmt_detail

MAX_STRIKES = 3
PAN_HOME_X = 0.0
PAN_HOME_Z = 0.22
PAN_BASE_Y = 0.24
CHEF_PAN_X = 2.02
INCOMING_X = -2.85

# Order specs: (code, label, shape, radius, heat_rate, start_heat, want_brown, eggs_needed, rim_col, rim_tex, tip_hint)
ORDER_SPECS = [
    ("CLASSIC",  "CLASSIC SKILLET",  "round",  0.94, 0.058, 0.52, False, 1, 0x262a34, "iron",   "COAT ALL IRON IN GOLDEN BUTTER"),
    ("BRISK",    "HOT LINE SKILLET", "round",  0.94, 0.072, 0.62, False, 1, 0x262a34, "iron",   "SIZZLING BURNER - SWIRL FAST!"),
    ("COPPER",   "COPPER SAUTE",     "round",  0.90, 0.095, 0.72, False, 1, 0xd47e48, "copper", "FAST HEAT! DON'T SCORCH IT!"),
    ("SQUARE",   "TAMAGO GRIDDLE",   "square", 0.84, 0.066, 0.56, False, 1, 0x242832, "iron",   "GET BUTTER INTO ALL 4 CORNERS!"),
    ("NOISETTE", "BROWN BUTTER!",    "round",  0.94, 0.088, 0.64, True,  1, 0xd47e48, "copper", "TOAST BUTTER TO NUTTY AMBER!"),
    ("WIDE",     "FAMILY SKILLET",   "round",  1.08, 0.064, 0.58, False, 1, 0x282d38, "iron",   "EXTRA WIDE - USE 2 PATS IF NEEDED"),
    ("CHILLED",  "COLD STEEL PAN",   "round",  0.94, 0.078, 0.18, False, 1, 0x5c6878, "steel",  "STARTS COLD - LET BURNER WARM IT"),
    ("DOUBLE",   "DOUBLE EGG RUSH!", "round",  0.98, 0.074, 0.60, False, 2, 0x262a34, "iron",   "COAT WELL, THEN CRACK 2 EGGS!"),
]

HAPPY_QUOTES = [
    "SILKY! YES CHEF!",
    "SLIDES LIKE ICE!",
    "BEAUTIFUL GLOSS!",
    "ORDER UP! MAGNIFIQUE!",
    "PURE BUTTER MAGIC!",
    "NOW THAT'S A SKILLET!",
]

OK_QUOTES = [
    "PASSABLE! WATCH THE RIM!",
    "A LITTLE PATCHY, KID!",
    "NOT BAD - TIGHTEN IT UP!",
    "BARELY SLIDES! MORE SWIRL!",
]

DRY_QUOTES = [
    "DRY SPOT! EGG'S WELDED!",
    "IT'S STUCK TO THE IRON!!",
    "YOU CALL THAT GREASED?!",
    "BARE IRON! SCRAPE CITY!",
]

NOBUTTER_QUOTES = [
    "NO BUTTER?! ARE YOU MAD?!",
    "BONE DRY PAN! DISASTER!",
]

BURNT_QUOTES = [
    "YOU TORCHED THE BUTTER!!",
    "BLACK SMOKE ON MY LINE!!",
    "CHARCOAL EGGS?! GET OUT!",
]


class Obj:
    pass


g = Obj()
g.best_score = 0
g.best_pans = 0


def hypot(a, b):
    return math.sqrt(a * a + b * b)


def clamp(v, lo, hi):
    if v < lo:
        return lo
    if v > hi:
        return hi
    return v


def lerp(a, b, f):
    return a + (b - a) * f


def smoothstep(f):
    f = clamp(f, 0.0, 1.0)
    return f * f * (3.0 - 2.0 * f)


def mix_hex(c1, c2, f):
    f = clamp(f, 0.0, 1.0)
    r1, g1, b1 = (c1 >> 16) & 255, (c1 >> 8) & 255, c1 & 255
    r2, g2, b2 = (c2 >> 16) & 255, (c2 >> 8) & 255, c2 & 255
    r = int(r1 + (r2 - r1) * f)
    gr = int(g1 + (g2 - g1) * f)
    b = int(b1 + (b2 - b1) * f)
    return (r << 16) | (gr << 8) | b


# ---------- Exact 3D Pan Rotation Math (matches raylib MatrixRotateXYZ) ----------

def make_pan_basis(rx_deg, rz_deg):
    ax = math.radians(rx_deg)
    az = math.radians(rz_deg)
    cx = math.cos(-ax)
    sx = math.sin(-ax)
    cz = math.cos(-az)
    sz = math.sin(-az)
    # Columns of R_pan = MatrixRotateXYZ({ax, 0, az})
    # X = (cz, -sz*cx, sz*sx), Y = (sz, cz*cx, -cz*sx), Z = (0, sx, cx)
    return (
        (cz, -sz * cx, sz * sx),
        (sz, cz * cx, -cz * sx),
        (0.0, sx, cx),
    )


def pan_to_world(px, py, pz, basis, lx, ly, lz):
    X, Y, Z = basis
    return (
        px + X[0] * lx + Y[0] * ly + Z[0] * lz,
        py + X[1] * lx + Y[1] * ly + Z[1] * lz,
        pz + X[2] * lx + Y[2] * ly + Z[2] * lz,
    )


def pan_rot_y_euler(basis, yaw_deg):
    # Compute exact cube(rx, ry, rz) angles for R_pan * R_local_y(yaw_deg)
    ay = math.radians(-yaw_deg)
    cy = math.cos(-ay)
    sy = math.sin(-ay)
    X, Y, Z = basis
    # R_pan columns: X, Y, Z; R_y columns: (cy,0,sy), (0,1,0), (-sy,0,cy)
    m0 = X[0] * cy + Z[0] * sy
    m4 = Y[0]
    m8 = -X[0] * sy + Z[0] * cy
    m9 = -X[1] * sy + Z[1] * cy
    m10 = -X[2] * sy + Z[2] * cy
    m8c = clamp(m8, -0.99995, 0.99995)
    ry = -math.degrees(math.asin(m8c))
    rx = -math.degrees(math.atan2(m9, m10))
    rz = -math.degrees(math.atan2(m4, m0))
    return rx, ry, rz


def pan_rot_xyz_euler(basis, lrx_deg, lry_deg, lrz_deg):
    # Full local rotation inside tilted pan space
    ax = math.radians(lrx_deg)
    ay = math.radians(-lry_deg)
    az = math.radians(lrz_deg)
    cz, sz = math.cos(-az), math.sin(-az)
    cy, sy = math.cos(-ay), math.sin(-ay)
    cx, sx = math.cos(-ax), math.sin(-ax)
    L0 = (cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx)
    L1 = (sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx)
    L2 = (-sy, cy * sx, cy * cx)
    X, Y, Z = basis
    m0 = X[0] * L0[0] + Y[0] * L0[1] + Z[0] * L0[2]
    m4 = X[0] * L1[0] + Y[0] * L1[1] + Z[0] * L1[2]
    m8 = X[0] * L2[0] + Y[0] * L2[1] + Z[0] * L2[2]
    m9 = X[1] * L2[0] + Y[1] * L2[1] + Z[1] * L2[2]
    m10 = X[2] * L2[0] + Y[2] * L2[1] + Z[2] * L2[2]
    m8c = clamp(m8, -0.99995, 0.99995)
    ry = -math.degrees(math.asin(m8c))
    rx = -math.degrees(math.atan2(m9, m10))
    rz = -math.degrees(math.atan2(m4, m0))
    return rx, ry, rz


# ---------- Pan & Butter Surface Creation ----------

def pick_order_spec(order_num):
    if order_num <= len(ORDER_SPECS):
        return ORDER_SPECS[order_num - 1]
    # After introducing every specialty, mix energetically with rush heat!
    pool = [0, 1, 2, 3, 4, 5, 6, 7]
    idx = pool[int(rnd(len(pool)))]
    if order_num % 4 == 0:
        idx = 4  # frequent Brown Butter / Michelin moments
    elif order_num % 5 == 0:
        idx = 7  # Double Egg Rush
    return ORDER_SPECS[idx]


def make_pan(order_num):
    spec = pick_order_spec(order_num)
    p = Obj()
    p.order_num = order_num
    p.code = spec[0]
    p.label = spec[1]
    p.shape = spec[2]
    p.radius = spec[3]
    p.inner_r = p.radius - 0.08
    # Escalate burner speed gently as shift goes deeper
    rush_mult = 1.0 + min(0.45, (order_num - 1) * 0.035)
    p.heat_rate = spec[4] * rush_mult
    p.heat = spec[5]
    p.want_brown = spec[6]
    p.eggs_needed = spec[7]
    p.rim_col = spec[8]
    p.rim_tex = spec[9]
    p.tip_hint = spec[10]

    p.x = INCOMING_X
    p.y = PAN_BASE_Y
    p.z = PAN_HOME_Z
    p.rx = 0.0
    p.rz = 0.0
    p.vrx = 0.0
    p.vrz = 0.0
    p.arx = 0.0
    p.arz = 0.0

    # Build interior coverage grid (9x9 filtered to inside the pan)
    p.grid_n = 9
    span = p.inner_r * 1.92
    p.cell_step = span / p.grid_n
    p.cells = []
    p.cell_map = {}
    for gz in range(p.grid_n):
        for gx in range(p.grid_n):
            lx = (gx - (p.grid_n - 1) * 0.5) * p.cell_step
            lz = (gz - (p.grid_n - 1) * 0.5) * p.cell_step
            inside = False
            if p.shape == "square":
                lim = p.inner_r - p.cell_step * 0.35
                inside = abs(lx) <= lim and abs(lz) <= lim
            else:
                inside = hypot(lx, lz) <= p.inner_r - p.cell_step * 0.38
            if inside:
                c = Obj()
                c.gx = gx
                c.gz = gz
                c.lx = lx
                c.lz = lz
                c.coat = 0.0     # 0.0 bare iron -> 1.0 rich buttered film
                c.cook = 0.0     # 0.0 fresh gold -> 0.55..0.95 nutty brown -> >1.05 burnt
                c.temp = p.heat
                c.shimmer = rnd(6.28)
                p.cells.append(c)
                p.cell_map[(gx, gz)] = c

    p.pats = []         # active butter slabs in/over this pan
    p.lost_pats = []    # butter slabs flung over the rim!
    p.pats_used = 0
    p.eggs = []         # dropped fried eggs inside this pan
    p.egg_stage = 0     # 0 = idle, 1 = tapped on rim & hovering cracked!
    p.egg_anim_t = 0.0
    p.shell_halves = []
    p.start_t = t()
    p.burn_warn_t = -10.0
    p.show_bare_flash = 0.0
    p.egg_slide_x = 0.0
    p.egg_flip_y = 0.0
    p.egg_flip_rot = 0.0
    return p


def spawn_butter_pat(pan):
    pat = Obj()
    pat.lx = (rnd(1) - 0.5) * 0.24
    pat.lz = (rnd(1) - 0.5) * 0.24
    pat.ly = 1.45        # drops cleanly into the pan from above!
    pat.vx = (rnd(1) - 0.5) * 0.35
    pat.vz = (rnd(1) - 0.5) * 0.35
    pat.vy = -1.6
    pat.yaw = rnd(360.0)
    pat.wy = (rnd(1) - 0.5) * 140.0
    pat.mass = 1.0       # melts down to 0.0
    pat.warmth = 0.0     # cold slab warms on contact before hydroplaning
    pat.landed = False
    pan.pats.append(pat)
    pan.pats_used += 1
    g.butter_hand_t = t()
    g.kick = max(g.kick, 0.08)


def drop_egg_into_pan(pan):
    e = Obj()
    idx = len(pan.eggs)
    off = 0.0
    if pan.eggs_needed == 2:
        off = -0.26 if idx == 0 else 0.26
    e.lx = off + (rnd(1) - 0.5) * 0.12
    e.lz = (rnd(1) - 0.5) * 0.14
    e.ly = 0.92
    e.vy = -1.2
    e.landed = False
    e.spread = 0.0
    e.cook = 0.0
    e.seed = rnd(6.28)
    pan.eggs.append(e)

    # Spawn two animated cracked eggshell halves pulling away!
    for side in (-1.0, 1.0):
        sh = Obj()
        sh.lx = off + side * 0.08
        sh.ly = 0.96
        sh.lz = 0.0
        sh.vx = side * 1.45
        sh.vy = 0.65
        sh.vz = -0.35
        sh.rot = side * 25.0
        sh.vrot = side * 210.0
        sh.life = 0.42
        pan.shell_halves.append(sh)

    pan.egg_stage = 0
    g.shake = max(g.shake, 0.12)
    sfx("egg_crack2", 0.92)
    basis = make_pan_basis(pan.rx, pan.rz)
    wx, wy, wz = pan_to_world(pan.x, pan.y, pan.z, basis, e.lx, 0.12, e.lz)
    burst("shell", wx, wy + 0.55, wz, s=0.95)
    burst("sizzle", wx, wy + 0.06, wz, s=1.15)


# ---------- Coverage Evaluation (Revealed by the Chef!) ----------

def evaluate_pan(pan):
    total = len(pan.cells)
    if total == 0:
        return 0.0, 0.0, 0.0
    coated = 0.0
    cook_sum = 0.0
    cook_cnt = 0
    burnt_cnt = 0
    for c in pan.cells:
        if c.coat >= 0.50:
            coated += 1.0
        elif c.coat >= 0.24:
            coated += 0.42 * (c.coat - 0.24) / 0.26
        if c.coat >= 0.28:
            cook_sum += c.cook
            cook_cnt += 1
            if c.cook >= 1.05:
                burnt_cnt += 1
    cov = clamp(coated / total, 0.0, 1.0)
    avg_cook = (cook_sum / cook_cnt) if cook_cnt > 0 else 0.0
    burnt_frac = burnt_cnt / total
    return cov, avg_cook, burnt_frac


# ---------- Game State & Lifecycle ----------

def set_chef(anim, quote="", col=0xffffff, dur=1.25):
    g.chef_anim = anim
    g.chef_anim_t = t()
    g.chef_anim_dur = dur
    if quote:
        g.chef_quote = quote
        g.chef_quote_col = col
        g.chef_quote_t = t()


def show_banner(title, sub, col):
    g.banner = title
    g.banner_sub = sub
    g.banner_col = col
    g.banner_t = t()


def _init():
    clear_fx()
    stop_sounds()
    g.state = "title"     # title / slide_in / play / egg_settle / slide_chef / judge / over
    g.chef = map_thing("chef")
    g.butter_dish = map_thing("butter_dish")
    g.egg_carton = map_thing("egg_carton")
    g.plates = map_things("plate_stack")
    g.bell = map_thing("bell")
    g.lamps = map_things("heat_lamp")

    g.score = 0
    g.pans_served = 0
    g.perfect_pans = 0
    g.streak = 0
    g.best_streak = 0
    g.strikes = 0
    g.cov_sum = 0.0
    g.order_num = 1
    g.over_t = 0.0
    g.verb_t = 0.0

    g.shake = 0.0
    g.kick = 0.0
    g.cam_focus_x = 0.0
    g.butter_hand_t = -10.0
    g.sizzle_sfx_t = -10.0
    g.clink_sfx_t = -10.0
    g.phase_t = 0.0
    g.call_msg = ""
    g.call_col = 0xffd040
    g.call_t = -10.0

    g.chef_anim = "idle"
    g.chef_anim_t = -10.0
    g.chef_anim_dur = 1.0
    g.chef_quote = ""
    g.chef_quote_col = 0xffffff
    g.chef_quote_t = -10.0

    g.banner = ""
    g.banner_sub = ""
    g.banner_col = 0xffd040
    g.banner_t = -10.0

    g.judge_verdict = ""
    g.judge_cov_pct = 0
    g.judge_pts = 0
    g.judge_ok = True
    g.judge_bonus = ""

    # Title screen live demo pan with butter swirling on its own!
    g.pan = make_pan(1)
    g.pan.x = PAN_HOME_X
    spawn_butter_pat(g.pan)
    g.pan.pats[0].ly = 0.06
    g.pan.pats[0].landed = True
    g.pan.pats[0].vx = 1.4
    g.pan.pats[0].vz = 0.6

    music("kitchen_bgm", 0.42)
    if challenge_mode():
        start_shift()
        g.state = "verb"
        g.verb_t = 0.0


def start_shift():
    if challenge_mode():
        seed_rnd(challenge_seed())
    clear_fx()
    g.score = 0
    g.pans_served = 0
    g.perfect_pans = 0
    g.streak = 0
    g.best_streak = 0
    g.strikes = 0
    g.cov_sum = 0.0
    g.order_num = 1
    g.cam_focus_x = 0.0
    g.chef_quote = ""
    g.banner = ""
    g.call_msg = ""
    g.pan = make_pan(g.order_num)
    g.state = "slide_in"
    g.phase_t = 0.0
    set_chef("idle")
    sfx("pan_slide", 0.72)
    music("kitchen_bgm", 0.56)


def next_order():
    g.order_num += 1
    g.pan = make_pan(g.order_num)
    g.state = "slide_in"
    g.phase_t = 0.0
    sfx("pan_slide", 0.70)


def show_callout(msg, col):
    g.call_msg = msg
    g.call_col = col
    g.call_t = t()


# ---------- Real Butter & Pan Physics Step ----------

def step_pan_tilt(pan, dt_sec, demo):
    if demo:
        a = t() * 1.65
        target_rx = math.sin(a) * 16.0
        target_rz = math.cos(a) * 16.0
    else:
        in_x = (1.0 if btn(1) else 0.0) - (1.0 if btn(0) else 0.0)
        in_z = (1.0 if btn(3) else 0.0) - (1.0 if btn(2) else 0.0)
        target_rx = in_z * 27.0
        target_rz = -in_x * 27.0

    prev_vrx = pan.vrx
    prev_vrz = pan.vrz
    pan.vrx += ((target_rx - pan.rx) * 96.0 - pan.vrx * 13.5) * dt_sec
    pan.vrz += ((target_rz - pan.rz) * 96.0 - pan.vrz * 13.5) * dt_sec
    pan.rx = clamp(pan.rx + pan.vrx * dt_sec, -32.0, 32.0)
    pan.rz = clamp(pan.rz + pan.vrz * dt_sec, -32.0, 32.0)
    pan.arx = (pan.vrx - prev_vrx) / max(dt_sec, 0.001)
    pan.arz = (pan.vrz - prev_vrz) / max(dt_sec, 0.001)
    pan.y = PAN_BASE_Y + (abs(pan.rx) + abs(pan.rz)) * 0.0125

    basis = make_pan_basis(pan.rx, pan.rz)
    g_lx = -14.5 * basis[0][1] - pan.arz * 0.0014
    g_lz = -14.5 * basis[2][1] + pan.arx * 0.0014
    return basis, g_lx, g_lz


def step_pan_heat_and_flow(pan, dt_sec, g_lx, g_lz, demo):
    if not demo:
        pan.heat = clamp(pan.heat + pan.heat_rate * 0.55 * dt_sec, 0.15, 1.35)
    else:
        pan.heat = 0.65

    any_burning = False
    for c in pan.cells:
        dist_r = hypot(c.lx, c.lz) / max(pan.inner_r, 0.1)
        target_t = pan.heat * (1.18 - dist_r * 0.36)
        c.temp = lerp(c.temp, target_t, clamp(dt_sec * 1.4, 0.0, 1.0))
        if c.coat > 0.25 and not demo:
            heat_excess = max(0.0, c.temp - 0.36)
            cook_speed = pan.heat_rate * (0.42 + heat_excess * 1.15)
            if c.coat < 0.55:
                cook_speed *= 1.15
            c.cook += cook_speed * dt_sec
            if c.cook > 1.02:
                any_burning = True

    if any_burning and not demo and t() - pan.burn_warn_t > 1.4:
        pan.burn_warn_t = t()
        sfx("butter_burn", 0.55)
        show_callout("CAREFUL! BUTTER SCORCHING!", 0xff7040)

    tilt_mag = hypot(g_lx, g_lz)
    if tilt_mag > 1.8:
        flow_x = g_lx / tilt_mag
        flow_z = g_lz / tilt_mag
        flow_s = clamp((tilt_mag - 1.5) * 0.065, 0.0, 0.45) * dt_sec
        deltas = {}
        for c in pan.cells:
            if c.coat < 0.48:
                continue
            nx = c.gx + (1 if flow_x > 0.38 else (-1 if flow_x < -0.38 else 0))
            nz = c.gz + (1 if flow_z > 0.38 else (-1 if flow_z < -0.38 else 0))
            nb = pan.cell_map.get((nx, nz))
            if nb is not None and nb.coat < c.coat - 0.06:
                amt = (c.coat - nb.coat) * flow_s
                deltas[c] = deltas.get(c, 0.0) - amt * 0.35
                deltas[nb] = deltas.get(nb, 0.0) + amt
        for cell, dv in deltas.items():
            cell.coat = clamp(cell.coat + dv, 0.0, 1.0)


def deposit_butter_from_pat(pan, pat, pat_r, local_temp, sub_dt):
    spd = hypot(pat.vx, pat.vz)
    melt_rate = (0.040 + spd * 0.048) * (0.45 + local_temp * 0.95)
    pat.mass = max(0.0, pat.mass - melt_rate * sub_dt)
    dep_r = pat_r + pan.cell_step * 0.62
    dep_s = (1.65 + spd * 1.95) * (0.55 + local_temp * 0.85) * sub_dt
    for c in pan.cells:
        d = hypot(c.lx - pat.lx, c.lz - pat.lz)
        if d < dep_r:
            w = 1.0 - (d / dep_r)
            gain = dep_s * (0.55 + 0.75 * w)
            c.coat = clamp(c.coat + gain, 0.0, 1.0)
            c.cook = max(0.0, c.cook - gain * 0.28)
            c.temp = max(0.25, c.temp - gain * 0.08)
    return (0.35 + spd * 0.55) * local_temp


def collide_pat_rim(pan, pat, pat_r, sub_dt, demo):
    hit_rim = False
    impact = 0.0
    if pan.shape == "square":
        lim = pan.inner_r - pat_r * 0.85
        if abs(pat.lx) > lim:
            sgn = 1.0 if pat.lx > 0 else -1.0
            impact = abs(pat.vx)
            if not demo and impact > 3.55 and abs(pan.rz) > 23.0:
                return True, hit_rim, impact
            pat.lx = sgn * lim
            pat.vx = -pat.vx * 0.24
            pat.vz *= 0.94
            hit_rim = True
        if abs(pat.lz) > lim:
            sgn = 1.0 if pat.lz > 0 else -1.0
            impact = max(impact, abs(pat.vz))
            if not demo and impact > 3.55 and abs(pan.rx) > 23.0:
                return True, hit_rim, impact
            pat.lz = sgn * lim
            pat.vz = -pat.vz * 0.24
            pat.vx *= 0.94
            hit_rim = True
        return False, hit_rim, impact

    r = hypot(pat.lx, pat.lz)
    lim = pan.inner_r - pat_r * 0.82
    if r > lim and r > 1e-5:
        nx = pat.lx / r
        nz = pat.lz / r
        v_rad = pat.vx * nx + pat.vz * nz
        if v_rad > 0.0:
            impact = v_rad
            if not demo and v_rad > 3.65 and (abs(pan.rx) > 23.5 or abs(pan.rz) > 23.5):
                return True, False, impact
            pat.lx = nx * lim
            pat.lz = nz * lim
            pat.vx -= 1.22 * v_rad * nx
            pat.vz -= 1.22 * v_rad * nz
            pat.wy += (pat.vx * nz - pat.vz * nx) * 45.0 * sub_dt
            hit_rim = True
    return False, hit_rim, impact


def step_single_pat(pan, pat, basis, g_lx, g_lz, dt_sec, demo):
    if demo and pat.mass < 0.35:
        pat.mass = 0.95
    pat_r = 0.10 + 0.11 * math.sqrt(max(pat.mass, 0.04))
    sub_dt = dt_sec * 0.25
    sizzle = 0.0

    for _ in range(4):
        if not pat.landed:
            pat.vy -= 13.5 * sub_dt
            pat.ly += pat.vy * sub_dt
            pat.lx += pat.vx * sub_dt
            pat.lz += pat.vz * sub_dt
            pat.yaw += pat.wy * sub_dt
            if pat.ly <= 0.04:
                pat.ly = 0.04
                pat.vy = 0.0
                pat.landed = True
                if not demo:
                    sfx("butter_drop", 0.88)
                    sfx("sizzle", 0.65)
                    g.shake = max(g.shake, 0.08)
                wx, wy, wz = pan_to_world(pan.x, pan.y, pan.z, basis, pat.lx, 0.08, pat.lz)
                burst("sizzle", wx, wy, wz, s=1.05)
            continue

        cgx = int(round(pat.lx / pan.cell_step + (pan.grid_n - 1) * 0.5))
        cgz = int(round(pat.lz / pan.cell_step + (pan.grid_n - 1) * 0.5))
        under = pan.cell_map.get((cgx, cgz))
        local_coat = under.coat if under is not None else 0.0
        local_temp = under.temp if under is not None else pan.heat

        pat.warmth = clamp(pat.warmth + (0.6 + local_temp * 1.5) * sub_dt, 0.0, 1.0)
        grip = lerp(3.4, 0.65, clamp(local_coat * 0.75 + pat.warmth * 0.45, 0.0, 1.0))
        if local_temp < 0.35:
            grip += 1.6

        pat.vx += g_lx * sub_dt
        pat.vz += g_lz * sub_dt
        drag = max(0.0, 1.0 - grip * sub_dt)
        pat.vx *= drag
        pat.vz *= drag
        pat.lx += pat.vx * sub_dt
        pat.lz += pat.vz * sub_dt
        pat.yaw += (pat.wy + (pat.vx * 18.0 - pat.vz * 18.0)) * sub_dt
        pat.wy *= max(0.0, 1.0 - 2.5 * sub_dt)

        flung, hit_rim, impact = collide_pat_rim(pan, pat, pat_r, sub_dt, demo)
        if flung:
            return True, sizzle
        if hit_rim and impact > 1.25 and not demo and t() - g.clink_sfx_t > 0.22:
            g.clink_sfx_t = t()
            sfx("rim_clink", clamp(impact * 0.22, 0.25, 0.72))

        sp = deposit_butter_from_pat(pan, pat, pat_r, local_temp, sub_dt)
        if sp > sizzle:
            sizzle = sp

    return False, sizzle


def step_pan_physics(pan, dt_sec, demo=False):
    basis, g_lx, g_lz = step_pan_tilt(pan, dt_sec, demo)
    step_pan_heat_and_flow(pan, dt_sec, g_lx, g_lz, demo)

    keep_pats = []
    sizzle_power = 0.0
    for pat in pan.pats:
        flung, sp = step_single_pat(pan, pat, basis, g_lx, g_lz, dt_sec, demo)
        if sp > sizzle_power:
            sizzle_power = sp
        if flung:
            wx, wy, wz = pan_to_world(pan.x, pan.y, pan.z, basis, pat.lx, 0.22, pat.lz)
            lp = Obj()
            lp.x, lp.y, lp.z = wx, wy, wz
            lp.vx = pat.vx * 1.05
            lp.vy = 1.65
            lp.vz = pat.vz * 1.05
            lp.mass = pat.mass
            lp.life = 1.2
            pan.lost_pats.append(lp)
            sfx("butter_burn", 0.82)
            burst("flame", wx, 0.14, wz, s=1.3)
            show_callout("WHOA! BUTTER OVERBOARD! PRESS Z!", 0xff8040)
            g.shake = max(g.shake, 0.18)
        elif pat.mass > 0.015:
            keep_pats.append(pat)
            if pat.landed and pat.mass > 0.03 and sp > 0.35:
                wx, wy, wz = pan_to_world(pan.x, pan.y, pan.z, basis, pat.lx, 0.05, pat.lz)
                emit("sizzle", wx, wy, wz, s=clamp(0.55 + sp * 0.35, 0.5, 1.15))

    pan.pats = keep_pats
    if not demo and sizzle_power > 0.42 and t() - g.sizzle_sfx_t > 0.34:
        g.sizzle_sfx_t = t()
        sfx("sizzle", clamp(0.24 + sizzle_power * 0.26, 0.22, 0.62))

    keep_lost = []
    for lp in pan.lost_pats:
        lp.life -= dt_sec
        lp.vy -= 12.0 * dt_sec
        lp.x += lp.vx * dt_sec
        lp.y += lp.vy * dt_sec
        lp.z += lp.vz * dt_sec
        if lp.y < 0.07:
            lp.y = 0.07
            lp.vy = -lp.vy * 0.2
            lp.vx *= 0.75
            lp.vz *= 0.75
        if lp.life > 0.0:
            keep_lost.append(lp)
    pan.lost_pats = keep_lost


def step_eggs_and_shells(pan, dt_sec):
    basis = make_pan_basis(pan.rx, pan.rz)
    for e in pan.eggs:
        if not e.landed:
            e.vy -= 13.0 * dt_sec
            e.ly += e.vy * dt_sec
            if e.ly <= 0.035:
                e.ly = 0.035
                e.vy = 0.0
                e.landed = True
                wx, wy, wz = pan_to_world(pan.x, pan.y, pan.z, basis, e.lx, 0.08, e.lz)
                burst("sizzle", wx, wy, wz, s=1.2)
                burst("steam", wx, wy + 0.06, wz, s=0.9)
        else:
            e.spread = clamp(e.spread + dt_sec * 3.8, 0.0, 1.0)
            e.cook = clamp(e.cook + dt_sec * 0.9, 0.0, 1.0)

    keep_sh = []
    for sh in pan.shell_halves:
        sh.life -= dt_sec
        sh.vy -= 8.0 * dt_sec
        sh.lx += sh.vx * dt_sec
        sh.ly += sh.vy * dt_sec
        sh.lz += sh.vz * dt_sec
        sh.rot += sh.vrot * dt_sec
        if sh.life > 0.0:
            keep_sh.append(sh)
    pan.shell_halves = keep_sh


# ---------- Main Update ----------

def _update():
    d = min(dt(), 0.05)
    g.shake = max(0.0, g.shake - d * 1.9)
    g.kick = max(0.0, g.kick - d * 2.2)

    # Constant live gas burner flame particles beneath your station!
    emit("flame", PAN_HOME_X, 0.08, PAN_HOME_Z, s=0.75)

    # Subtle ambient steam/smoke rising from hot coated pan
    pan = g.pan
    if pan is not None and g.state in ("title", "play", "egg_settle", "slide_chef", "judge"):
        _, avg_cook, burnt_frac = evaluate_pan(pan)
        if burnt_frac > 0.08:
            emit("smoke", pan.x, pan.y + 0.14, pan.z, s=0.9 + burnt_frac * 0.8)
        elif pan.pats_used > 0 and pan.heat > 0.48:
            if rnd(1) < 0.45:
                emit("steam", pan.x, pan.y + 0.10, pan.z, s=0.65)

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "slide_in"
            g.phase_t = 0.0
        return

    if g.state == "title":
        step_pan_physics(pan, d, demo=True)
        g.cam_focus_x = lerp(g.cam_focus_x, math.sin(t() * 0.55) * 0.22, d * 3.0)
        if btnp(4) or btnp(5):
            sfx("order_bell", 0.78)
            start_shift()
        return

    if g.state == "over":
        g.cam_focus_x = lerp(g.cam_focus_x, 0.35, d * 2.5)
        if not challenge_mode() and (btnp(4) or btnp(5)) and t() - g.over_t > 0.6:
            sfx("order_bell", 0.75)
            start_shift()
        return

    if g.state == "slide_in":
        g.phase_t += d
        f = smoothstep(g.phase_t / 0.48)
        pan.x = lerp(INCOMING_X, PAN_HOME_X, f)
        pan.y = PAN_BASE_Y + math.sin(f * math.pi) * 0.06
        pan.rx = 0.0
        pan.rz = (1.0 - f) * -8.0
        g.cam_focus_x = lerp(g.cam_focus_x, 0.0, d * 6.5)
        if g.phase_t >= 0.48:
            pan.x = PAN_HOME_X
            pan.rz = 0.0
            pan.start_t = t()
            g.state = "play"
            show_banner("ORDER #" + str(pan.order_num) + " - " + pan.label, pan.tip_hint, 0xffd040)
        return

    if g.state == "play":
        g.cam_focus_x = lerp(g.cam_focus_x, 0.0, d * 5.0)
        step_pan_physics(pan, d, demo=False)
        step_eggs_and_shells(pan, d)

        # Chef gets impatient if you stall too long on one order
        elapsed = t() - pan.start_t
        if elapsed > 16.0 and g.chef_anim == "idle":
            set_chef("impatient", "HURRY IT UP ON THE LINE!", 0xffc050, dur=2.5)

        # Button 1 (Z / SPACE): Add a slab of butter to the frying pan!
        if btnp(4):
            if len(pan.pats) < 3:
                spawn_butter_pat(pan)
                if pan.pats_used == 1:
                    show_callout("TILT ARROWS TO COAT THE PAN!", 0xffe46b)
                else:
                    show_callout("EXTRA BUTTER SLAB #" + str(pan.pats_used) + "!", 0xffe46b)
            else:
                show_callout("PAN'S FULL OF BUTTER ALREADY!", 0xffa040)

        # Button 2 (X / K): Press TWICE to crack an egg in, then slide to the Chef!
        if btnp(5):
            if pan.egg_stage == 0:
                # Press #1: Tap egg smartly on the rim!
                pan.egg_stage = 1
                pan.egg_anim_t = t()
                g.shake = max(g.shake, 0.09)
                sfx("egg_crack1", 0.95)
                basis = make_pan_basis(pan.rx, pan.rz)
                wx, wy, wz = pan_to_world(pan.x, pan.y, pan.z, basis, pan.inner_r * 0.95, 0.28, 0.05)
                burst("shell", wx, wy, wz, s=0.72)
                show_callout("CRACK! PRESS X AGAIN TO DROP!", 0x76f0ff)
            else:
                # Press #2: Split shell & drop the egg straight into the pan!
                drop_egg_into_pan(pan)
                if len(pan.eggs) >= pan.eggs_needed:
                    g.state = "egg_settle"
                    g.phase_t = 0.0
                    show_callout("SLIDING TO THE CHEF!", 0x76e896)
                else:
                    show_callout("1 DOWN! CRACK 1 MORE EGG (X x2)!", 0xffd040)
        return

    if g.state == "egg_settle":
        g.phase_t += d
        # Pan smoothly levels out while the egg spreads & sizzles!
        pan.rx = lerp(pan.rx, 0.0, d * 8.0)
        pan.rz = lerp(pan.rz, 0.0, d * 8.0)
        pan.y = PAN_BASE_Y + 0.04
        step_eggs_and_shells(pan, d)
        if g.phase_t >= 0.42:
            g.state = "slide_chef"
            g.phase_t = 0.0
            sfx("pan_slide", 0.90)
        return

    if g.state == "slide_chef":
        g.phase_t += d
        f = smoothstep(g.phase_t / 0.56)
        pan.x = lerp(PAN_HOME_X, CHEF_PAN_X, f)
        pan.y = PAN_BASE_Y + math.sin(f * math.pi) * 0.04
        pan.rx = 0.0
        pan.rz = -math.sin(f * math.pi) * 5.0
        g.cam_focus_x = lerp(g.cam_focus_x, 0.72, d * 4.8)
        step_eggs_and_shells(pan, d)
        if g.phase_t >= 0.56:
            pan.x = CHEF_PAN_X
            pan.rz = 0.0
            begin_chef_verdict(pan)
        return

    if g.state == "judge":
        g.phase_t += d
        g.cam_focus_x = lerp(g.cam_focus_x, 0.82, d * 4.2)
        step_eggs_and_shells(pan, d)

        # Chef physically tests the pan!
        if g.judge_ok:
            # Egg glides cleanly & flips high into the air!
            if g.phase_t < 0.45:
                pan.rz = math.sin(g.phase_t * 14.0) * 11.0
                pan.egg_slide_x = math.sin(g.phase_t * 14.0) * 0.24
            else:
                pan.rz = lerp(pan.rz, 0.0, d * 8.0)
                ff = clamp((g.phase_t - 0.45) / 0.65, 0.0, 1.0)
                pan.egg_flip_y = math.sin(ff * math.pi) * 1.15
                pan.egg_flip_rot = ff * 360.0
        else:
            # Egg stays stubbornly stuck to bare iron while pan shakes angrily!
            pan.rz = math.sin(g.phase_t * 28.0) * 7.0 * max(0.0, 1.0 - g.phase_t * 0.7)
            pan.show_bare_flash = 0.5 + 0.5 * math.sin(g.phase_t * 18.0)

        # Clear pan off to the far right at the tail end of judge
        if g.phase_t > 1.55:
            ef = smoothstep((g.phase_t - 1.55) / 0.35)
            pan.x = lerp(CHEF_PAN_X, 5.2, ef)

        if g.phase_t >= 1.92:
            if g.strikes >= MAX_STRIKES:
                g.state = "over"
                g.over_t = t()
                if g.score > g.best_score:
                    g.best_score = g.score
                if g.pans_served > g.best_pans:
                    g.best_pans = g.pans_served
                music(None)
                sfx("gameover", 0.88)
                if challenge_mode():
                    sc = endurance_score(g.score, 6500)
                    challenge_submit(sc, fmt_detail(str(g.pans_served) + " PANS"))
            else:
                next_order()
        return


def begin_chef_verdict(pan):
    g.state = "judge"
    g.phase_t = 0.0
    cov, avg_cook, burnt_frac = evaluate_pan(pan)
    pct = int(round(cov * 100.0))
    g.judge_cov_pct = pct
    g.cov_sum += pct
    g.judge_bonus = ""

    # Determine pass / perfect / fail
    if pan.pats_used == 0 or pct < 15:
        g.judge_ok = False
        g.judge_pts = 0
        g.judge_verdict = "ZERO BUTTER!"
        g.strikes += 1
        g.streak = 0
        q = NOBUTTER_QUOTES[int(rnd(len(NOBUTTER_QUOTES)))]
        set_chef("angry", q, 0xff5a52, dur=1.8)
        sfx("chef_angry", 0.95)
        burst("angry_puff", CHEF_PAN_X, 0.55, PAN_HOME_Z, s=1.2)
        g.shake = 0.25
    elif burnt_frac > 0.24:
        g.judge_ok = False
        g.judge_pts = 0
        g.judge_verdict = "SCORCHED BUTTER!"
        g.strikes += 1
        g.streak = 0
        q = BURNT_QUOTES[int(rnd(len(BURNT_QUOTES)))]
        set_chef("angry", q, 0xff5a52, dur=1.8)
        sfx("chef_angry", 0.95)
        burst("smoke", CHEF_PAN_X, 0.45, PAN_HOME_Z, s=1.5)
        burst("angry_puff", CHEF_PAN_X, 0.65, PAN_HOME_Z, s=1.1)
        g.shake = 0.26
    elif pct < 74:
        g.judge_ok = False
        g.judge_pts = 0
        g.judge_verdict = str(pct) + "% - EGG STUCK!"
        g.strikes += 1
        g.streak = 0
        q = DRY_QUOTES[int(rnd(len(DRY_QUOTES)))]
        set_chef("angry", q, 0xff5a52, dur=1.8)
        sfx("chef_angry", 0.92)
        burst("angry_puff", CHEF_PAN_X, 0.45, PAN_HOME_Z, s=1.15)
        g.shake = 0.22
    elif pct < 84:
        # Passable — no strike, small score, streak resets
        g.judge_ok = True
        pts = 60
        g.judge_pts = pts
        g.score += pts
        g.pans_served += 1
        g.streak = 0
        g.judge_verdict = str(pct) + "% - PASSABLE"
        q = OK_QUOTES[int(rnd(len(OK_QUOTES)))]
        set_chef("idle", q, 0xffd868, dur=1.6)
        sfx("order_bell", 0.65)
    else:
        # Great or Perfect!
        g.judge_ok = True
        g.pans_served += 1
        g.streak += 1
        if g.streak > g.best_streak:
            g.best_streak = g.streak
        mult = 1 + min(4, (g.streak - 1) // 2)

        is_perfect = pct >= 95
        if is_perfect:
            base = 240
            g.perfect_pans += 1
            g.judge_verdict = str(pct) + "% MIRROR COAT!"
        else:
            base = 140
            g.judge_verdict = str(pct) + "% SILKY GLIDE!"

        bonuses = []
        if pan.pats_used == 1:
            base += 50
            bonuses.append("1-PAT +50")
        elapsed = t() - pan.start_t
        if elapsed < 9.5:
            base += 40
            bonuses.append("FAST +40")
        if pan.want_brown:
            if avg_cook >= 0.36 and burnt_frac <= 0.14:
                base += 150
                bonuses.append("BEURRE NOISETTE +150!")
                q = "BEURRE NOISETTE! MAGNIFIQUE!"
            else:
                bonuses.append("UNDER-BROWNED")
                q = HAPPY_QUOTES[int(rnd(len(HAPPY_QUOTES)))]
        else:
            q = HAPPY_QUOTES[int(rnd(len(HAPPY_QUOTES)))]

        pts = base * mult
        if mult > 1:
            bonuses.append("x" + str(mult) + " STREAK")
        g.judge_pts = pts
        g.score += pts
        g.judge_bonus = "  ".join(bonuses)
        if g.score > g.best_score:
            g.best_score = g.score
        if g.pans_served > g.best_pans:
            g.best_pans = g.pans_served

        set_chef("happy", q, 0x76f098 if not is_perfect else 0xffdf58, dur=1.6)
        sfx("order_bell", 0.90)
        if is_perfect:
            sfx("chef_perfect", 0.85)
        else:
            sfx("chef_happy", 0.80)
        burst("gold_burst", CHEF_PAN_X, 0.45, PAN_HOME_Z, s=1.15 if is_perfect else 0.85)


# ---------- 3D Rendering: Kitchen Props, Burner, Tilted Pan, Butter, Egg ----------

def draw_burner_and_knobs():
    # Glowing blue-orange commercial gas burner rings under YOUR station & CHEF station
    fl = 0.5 + 0.5 * math.sin(t() * 24.0)
    fl2 = 0.5 + 0.5 * math.cos(t() * 19.0)

    # Center burner grate bars
    for bx in (-0.62, -0.22, 0.22, 0.62):
        cube(PAN_HOME_X + bx, 0.085, PAN_HOME_Z, 0.055, 0.055, 1.55, 0x1a1e26, tex="iron")
    for bz in (-0.52, 0.52):
        cube(PAN_HOME_X, 0.085, PAN_HOME_Z + bz, 1.50, 0.055, 0.055, 0x1a1e26, tex="iron")

    # Chef burner grate bars on right
    for bx in (-0.55, 0.0, 0.55):
        cube(CHEF_PAN_X + bx, 0.085, PAN_HOME_Z, 0.055, 0.055, 1.48, 0x1a1e26, tex="iron")

    # Live flickering gas flame jets around your burner ring!
    heat_boost = g.pan.heat if g.pan is not None else 0.6
    for i in range(10):
        ang = i * (math.pi * 2.0 / 10.0) + t() * 0.6
        r = 0.50
        fx = PAN_HOME_X + math.cos(ang) * r
        fz = PAN_HOME_Z + math.sin(ang) * r
        fh = 0.045 + 0.025 * heat_boost + 0.015 * math.sin(t() * 32.0 + i * 1.7)
        col = 0x58c8ff if (i % 2 == 0) else (0xff9c30 if fl > 0.4 else 0x70d8ff)
        cube(fx, 0.065 + fh * 0.5, fz, 0.085, fh, 0.085, col, ry=i * 36.0)

    # Subtle pilot glow on Chef's burner
    for i in range(6):
        ang = i * (math.pi * 2.0 / 6.0)
        fx = CHEF_PAN_X + math.cos(ang) * 0.36
        fz = PAN_HOME_Z + math.sin(ang) * 0.36
        cube(fx, 0.08, fz, 0.07, 0.05 + fl2 * 0.02, 0.07, 0x4cb4f0)

    # Stove front brass/red control knobs along z = 1.76
    for kx in (-1.3, -0.5, 0.3, 1.1, 1.9, 2.7):
        cyl(kx, -0.08, 1.78, 0.11, 0.08, 0x20242c)
        cube(kx, -0.06, 1.84, 0.14, 0.04, 0.05, 0xe04838 if abs(kx - 0.3) < 0.5 else 0xd8dce4)


def draw_ticket_rail_and_stack():
    # Hanging cream paper order tickets on the overhead pass rail (z = -1.48, y = 1.64)
    tickets = [(-1.35, 0.44), (-0.72, 0.52), (-0.05, 0.48), (0.62, 0.46), (1.28, 0.54)]
    for idx in range(len(tickets)):
        tx, th = tickets[idx]
        sway = math.sin(t() * 2.1 + idx * 1.3) * 5.0
        is_cur = (idx == 2)
        tcol = 0xfff2a8 if is_cur else 0xf4eee0
        cube(tx, 1.60 - th * 0.5, -1.46, 0.34, th, 0.02, tcol, rx=sway)
        # Printed red/blue order lines on each ticket
        cube(tx, 1.60 - 0.11, -1.445, 0.24, 0.03, 0.01, 0xd8483c if is_cur else 0x5c7292, rx=sway)
        cube(tx, 1.60 - 0.21, -1.445, 0.20, 0.025, 0.01, 0x3a4456, rx=sway)
        cube(tx, 1.60 - 0.30, -1.445, 0.22, 0.025, 0.01, 0x3a4456, rx=sway)

    # Stack of clean waiting skillets on the far left of the line (so you see where new pans come from!)
    for i in range(4):
        sy = 0.10 + i * 0.085
        cyl(-2.75, sy, -0.10, 0.62, 0.065, 0x282d38, tex="iron")
        cube(-2.75, sy + 0.03, 0.72, 0.14, 0.04, 0.72, 0x222630, ry=i * 6.0 - 8.0)


def draw_pan_body(pan, basis):
    px, py, pz = pan.x, pan.y, pan.z
    R = pan.radius
    wall_h = 0.17

    if pan.shape == "square":
        fx, fy, fz = pan_to_world(px, py, pz, basis, 0.0, 0.0, 0.0)
        cube(fx, fy, fz, R * 1.92, 0.055, R * 1.92, 0x242832, rx=pan.rx, ry=0, rz=pan.rz, tex="iron")
        hw = R * 0.94
        for wl in [
            (0.0, 0.08, -hw, R * 1.96, wall_h, 0.10),
            (0.0, 0.08, hw, R * 1.96, wall_h, 0.10),
            (-hw, 0.08, 0.0, 0.10, wall_h, R * 1.96),
            (hw, 0.08, 0.0, 0.10, wall_h, R * 1.96),
        ]:
            wx, wy, wz = pan_to_world(px, py, pz, basis, wl[0], wl[1], wl[2])
            cube(wx, wy, wz, wl[3], wl[4], wl[5], pan.rim_col, rx=pan.rx, ry=0, rz=pan.rz, tex=pan.rim_tex)
        for wl in [
            (0.0, 0.165, -hw, R * 1.98, 0.024, 0.11),
            (0.0, 0.165, hw, R * 1.98, 0.024, 0.11),
            (-hw, 0.165, 0.0, 0.11, 0.024, R * 1.98),
            (hw, 0.165, 0.0, 0.11, 0.024, R * 1.98),
        ]:
            wx, wy, wz = pan_to_world(px, py, pz, basis, wl[0], wl[1], wl[2])
            cube(wx, wy, wz, wl[3], wl[4], wl[5], 0x5c6474, rx=pan.rx, ry=0, rz=pan.rz)
        return

    for ang in (0.0, 45.0):
        erx, ery, erz = pan_rot_y_euler(basis, ang)
        fx, fy, fz = pan_to_world(px, py, pz, basis, 0.0, 0.0, 0.0)
        cube(fx, fy, fz, R * 1.84, 0.052, R * 1.32, 0x242832, rx=erx, ry=ery, rz=erz, tex="iron")
    for ang in (22.5, 67.5):
        erx, ery, erz = pan_rot_y_euler(basis, ang)
        fx, fy, fz = pan_to_world(px, py, pz, basis, 0.0, -0.002, 0.0)
        cube(fx, fy, fz, R * 1.84, 0.050, R * 1.32, 0x242832, rx=erx, ry=ery, rz=erz, tex="iron")

    segs = 16
    seg_w = (2.0 * math.pi * R / segs) * 1.22
    rim_col_top = 0xf0ae72 if pan.rim_tex == "copper" else (0xa4b2c4 if pan.rim_tex == "steel" else 0x6e788a)
    for i in range(segs):
        a = i * (2.0 * math.pi / segs)
        ca, sa = math.cos(a), math.sin(a)
        erx, ery, erz = pan_rot_y_euler(basis, math.degrees(a) + 90.0)
        wx, wy, wz = pan_to_world(px, py, pz, basis, ca * (R - 0.02), 0.085, sa * (R - 0.02))
        cube(wx, wy, wz, seg_w, wall_h, 0.10, pan.rim_col, rx=erx, ry=ery, rz=erz, tex=pan.rim_tex)
        wx2, wy2, wz2 = pan_to_world(px, py, pz, basis, ca * (R + 0.01), 0.172, sa * (R + 0.01))
        cube(wx2, wy2, wz2, seg_w * 1.04, 0.028, 0.11, rim_col_top, rx=erx, ry=ery, rz=erz)


def draw_pan_handle(pan, basis):
    px, py, pz = pan.x, pan.y, pan.z
    R = pan.radius
    h_yaw = -14.0
    hrx, hry, hrz = pan_rot_y_euler(basis, h_yaw)
    hx = math.sin(math.radians(h_yaw))
    hz = math.cos(math.radians(h_yaw))
    bx, by, bz = pan_to_world(px, py, pz, basis, hx * (R + 0.06), 0.12, hz * (R + 0.06))
    cube(bx, by, bz, 0.22, 0.06, 0.20, 0x4c5464, rx=hrx, ry=hry, rz=hrz, tex="steel")
    sx, sy, sz = pan_to_world(px, py, pz, basis, hx * (R + 0.56), 0.19, hz * (R + 0.56))
    cube(sx, sy, sz, 0.16, 0.065, 0.96, 0x262a34, rx=hrx, ry=hry, rz=hrz, tex="iron")
    if g.state in ("title", "play", "egg_settle"):
        tx, ty, tz = pan_to_world(px, py, pz, basis, hx * (R + 0.72), 0.205, hz * (R + 0.72))
        cube(tx, ty, tz, 0.25, 0.12, 0.54, 0xf2eee4, rx=hrx, ry=hry, rz=hrz, tex="apron")
        tx2, ty2, tz2 = pan_to_world(px, py, pz, basis, hx * (R + 0.72), 0.268, hz * (R + 0.72))
        cube(tx2, ty2, tz2, 0.255, 0.012, 0.10, 0x3b6ea5, rx=hrx, ry=hry, rz=hrz)


def draw_pan_butter(pan, basis):
    px, py, pz = pan.x, pan.y, pan.z
    step = pan.cell_step
    for c in pan.cells:
        if c.coat < 0.14:
            if pan.show_bare_flash > 0.15:
                wx, wy, wz = pan_to_world(px, py, pz, basis, c.lx, 0.036, c.lz)
                cube(wx, wy, wz, step * 0.85, 0.014, step * 0.85, 0xe84238, rx=pan.rx, ry=0, rz=pan.rz)
            continue

        if c.cook < 0.35:
            col = mix_hex(0xf6df78, 0xffd23a, c.cook / 0.35)
        elif c.cook < 0.82:
            col = mix_hex(0xffd23a, 0xc8741e, (c.cook - 0.35) / 0.47)
        else:
            col = mix_hex(0xc8741e, 0x3e2214, (c.cook - 0.82) / 0.40)

        if c.coat >= 0.50 and c.cook < 0.95:
            if 0.5 + 0.5 * math.sin(t() * 8.5 + c.shimmer) > 0.75:
                col = mix_hex(col, 0xfff8b8, 0.28)

        if c.coat < 0.50:
            sz_k = lerp(0.42, 0.82, (c.coat - 0.14) / 0.36)
            h_k = 0.010
        else:
            sz_k = lerp(0.96, 1.12, (c.coat - 0.50) / 0.50)
            h_k = 0.020

        wx, wy, wz = pan_to_world(px, py, pz, basis, c.lx, 0.028 + h_k * 0.5, c.lz)
        cube(wx, wy, wz, step * sz_k, h_k, step * sz_k, col, rx=pan.rx, ry=0, rz=pan.rz, tex="butter")

    for pat in pan.pats:
        s = math.sqrt(max(pat.mass, 0.04))
        bw = 0.28 * (0.45 + 0.55 * s)
        bh = 0.16 * (0.28 + 0.72 * pat.mass)
        bd = 0.24 * (0.45 + 0.55 * s)
        prx, pry, prz = pan_rot_y_euler(basis, pat.yaw)
        wx, wy, wz = pan_to_world(px, py, pz, basis, pat.lx, pat.ly + bh * 0.5, pat.lz)
        cube(wx, wy, wz, bw, bh, bd, 0xffe870, rx=prx, ry=pry, rz=prz, tex="butter")
        if pat.landed:
            wx0, wy0, wz0 = pan_to_world(px, py, pz, basis, pat.lx, 0.042, pat.lz)
            cube(wx0, wy0, wz0, bw * 1.42, 0.018, bd * 1.42, 0xfff4b0, rx=prx, ry=pry, rz=prz)

    for lp in pan.lost_pats:
        s = max(0.25, math.sqrt(max(lp.mass, 0.05)))
        cube(lp.x, lp.y, lp.z, 0.22 * s, 0.10 * s, 0.18 * s, 0xffe060, ry=t() * 180.0, tex="butter")


def draw_pan_eggs(pan, basis):
    px, py, pz = pan.x, pan.y, pan.z
    if pan.egg_stage == 1:
        tap_f = clamp((t() - pan.egg_anim_t) / 0.16, 0.0, 1.0)
        ex_l = lerp(pan.inner_r * 0.92, 0.0, smoothstep(tap_f))
        ey_l = lerp(0.28, 0.92, smoothstep(tap_f)) + math.sin(t() * 11.0) * 0.035
        ez_l = lerp(0.06, 0.0, smoothstep(tap_f))
        wx, wy, wz = pan_to_world(px, py, pz, basis, ex_l, ey_l, ez_l)
        sphere(wx, wy, wz, 0.18, 0xf6ead6)
        cube(wx, wy, wz, 0.035, 0.34, 0.34, 0x26201c, rx=12, ry=15, rz=6)
        sx, sy, sz = pan_to_world(px, py, pz, basis, ex_l, 0.045, ez_l)
        cube(sx, sy, sz, 0.24, 0.012, 0.24, 0x161820, rx=pan.rx, ry=0, rz=pan.rz)

    for sh in pan.shell_halves:
        wx, wy, wz = pan_to_world(px, py, pz, basis, sh.lx, sh.ly, sh.lz)
        cube(wx, wy, wz, 0.14, 0.16, 0.16, 0xf6ead6, rx=sh.rot, ry=20, rz=sh.rot * 0.6)

    for e in pan.eggs:
        elx = e.lx + pan.egg_slide_x
        ely = e.ly + pan.egg_flip_y
        elz = e.lz
        if not e.landed:
            wx, wy, wz = pan_to_world(px, py, pz, basis, elx, ely, elz)
            sphere(wx, wy, wz, 0.14, 0xf8f4e8)
            sphere(wx, wy + 0.03, wz, 0.09, 0xffb018)
        else:
            sp = 0.45 + 0.55 * smoothstep(e.spread)
            white_col = mix_hex(0xecead8, 0xffffff, e.cook)
            lace_col = mix_hex(0xffe070, 0xd8a84c, e.cook)
            erx, ery, erz = pan_rot_xyz_euler(basis, pan.egg_flip_rot, 0.0, 0.0)
            wx, wy, wz = pan_to_world(px, py, pz, basis, elx, ely + 0.012, elz)
            cube(wx, wy, wz, 0.56 * sp, 0.028, 0.48 * sp, white_col, rx=erx, ry=ery, rz=erz)
            erx2, ery2, erz2 = pan_rot_xyz_euler(basis, pan.egg_flip_rot, 38.0, 0.0)
            wx2, wy2, wz2 = pan_to_world(px, py, pz, basis, elx + 0.06 * sp, ely + 0.011, elz - 0.04 * sp)
            cube(wx2, wy2, wz2, 0.46 * sp, 0.026, 0.52 * sp, white_col, rx=erx2, ry=ery2, rz=erz2)
            wx3, wy3, wz3 = pan_to_world(px, py, pz, basis, elx, ely + 0.006, elz)
            cube(wx3, wy3, wz3, 0.60 * sp, 0.014, 0.52 * sp, lace_col, rx=erx, ry=ery, rz=erz)
            yx, yy, yz = pan_to_world(px, py, pz, basis, elx - 0.03, ely + 0.055, elz + 0.02)
            sphere(yx, yy, yz, 0.135 * (0.75 + 0.25 * sp), 0xffaa14)
            hx, hy, hz = pan_to_world(px, py, pz, basis, elx - 0.07, ely + 0.145, elz - 0.02)
            sphere(hx, hy, hz, 0.036, 0xfff6c4)


def draw_tilted_pan(pan):
    basis = make_pan_basis(pan.rx, pan.rz)
    draw_pan_body(pan, basis)
    draw_pan_handle(pan, basis)
    draw_pan_butter(pan, basis)
    draw_pan_eggs(pan, basis)


# ---------- 2D HUD & Overlays ----------

def ctext(s, y, col):
    x = 160 - len(s) * 7 // 2
    text(s, x + 1, y + 1, 0x101218)
    text(s, x, y, col)


def banner_box(s, y, col, sub=""):
    w = max(len(s), len(sub)) * 7 + 20
    h = 30 if sub else 19
    rect(160 - w // 2, y - 3, w, h, 0x141722)
    rect(160 - w // 2, y + h - 4, w, 2, col)
    ctext(s, y, col)
    if sub:
        ctext(sub, y + 13, 0xe8eef6)


def draw_hud():
    pan = g.pan

    # Top-Left: Active Order Ticket & Burner Heat Meter (NO coverage % — judge by eye!)
    rect(4, 4, 154, 34, 0x141824)
    accent = 0xffb838 if pan.want_brown else 0xffd040
    rect(4, 37, 154, 2, accent)
    text("#" + str(pan.order_num) + " " + pan.label, 8, 6, accent)

    # Pan heat thermometer bar (shows burner temperature & browning danger)
    text("HEAT", 8, 20, 0xb8c4d4)
    rect(40, 22, 68, 8, 0x222836)
    hf = clamp((pan.heat - 0.15) / 1.05, 0.0, 1.0)
    hw = int(hf * 66)
    hcol = 0x58b8ff if hf < 0.30 else (0xffe050 if hf < 0.68 else (0xff8c28 if hf < 0.88 else 0xff4238))
    rect(41, 23, hw, 6, hcol)
    if pan.want_brown:
        text("BROWN!", 112, 20, 0xffa838)
    elif pan.eggs_needed == 2:
        text("2 EGGS", 112, 20, 0x76f0ff)
    else:
        text("PATS:" + str(pan.pats_used), 112, 20, 0xffe478)

    # Top-Right: Score, Streak & Chef Strikes
    rect(198, 4, 118, 34, 0x141824)
    rect(198, 37, 118, 2, 0xe2463a if g.strikes > 0 else 0x5ae88a)
    text("SCORE " + str(g.score), 203, 6, 0xffd040)
    st_col = 0x70f0ff if g.streak >= 2 else 0xb8c4d4
    text("x" + str(g.streak), 292, 6, st_col)
    text("STRIKES", 203, 20, 0xc0cbdc)
    for i in range(MAX_STRIKES):
        bx = 258 + i * 18
        by = 19
        if i < g.strikes:
            rect(bx, by, 14, 14, 0x7a2028)
            text("X", bx + 4, by + 1, 0xff6b63)
        else:
            rect(bx, by, 14, 14, 0x223044)
            text("O", bx + 4, by + 1, 0x6ee898)

    # Chef speech bubble on the right when Chef reacts!
    if g.chef_quote and t() - g.chef_quote_t < 2.2:
        qw = len(g.chef_quote) * 7 + 14
        qx = clamp(248 - qw // 2, 6, 314 - qw)
        rect(qx, 44, qw, 18, 0x141722)
        rect(qx, 61, qw, 2, g.chef_quote_col)
        text(g.chef_quote, qx + 7, 47, g.chef_quote_col)

    # Big Chef Inspection Verdict Reveal!
    if g.state == "judge":
        vcol = 0x76f098 if g.judge_ok else 0xff5a52
        if g.judge_ok and g.judge_cov_pct >= 95:
            vcol = 0xffdf48
        sub = ("+" + str(g.judge_pts) + "  " + g.judge_bonus) if g.judge_ok else "CHEF REJECTED PAN! (-1 LIFE)"
        banner_box(g.judge_verdict, 176, vcol, sub)
        return

    # Order Banner at start of each pan
    if g.banner and t() - g.banner_t < 2.25 and g.state == "play":
        banner_box(g.banner, 44, g.banner_col, g.banner_sub)

    # Mid-play callout (e.g. "CRACK! PRESS X AGAIN!", "BUTTER OVERBOARD!", "SCORCHING!")
    if g.call_msg and t() - g.call_t < 1.65 and g.state == "play":
        ctext(g.call_msg, 198, g.call_col)

    # Bottom Control Prompt Bar (clean, contextual!)
    rect(4, 218, 312, 18, 0x121622)
    if pan.egg_stage == 1:
        rect(4, 218, 312, 2, 0x76f0ff)
        if int(t() * 6.0) % 2 == 0:
            ctext("EGG CRACKED! PRESS [X / K] AGAIN TO DROP!", 222, 0x76f0ff)
        else:
            ctext("EGG CRACKED! PRESS [X / K] AGAIN TO DROP!", 222, 0xffffff)
    elif pan.pats_used == 0:
        rect(4, 218, 312, 2, 0xffd040)
        ctext("PRESS [Z / SPACE] TO DROP BUTTER IN THE PAN!", 222, 0xffd040)
    else:
        rect(4, 218, 312, 2, 0x4a566e)
        ctext("[ARROWS] TILT   [Z] +BUTTER   [X x2] CRACK EGG", 222, 0xd4dce8)


# ---------- Main Draw ----------

def _draw():
    map_draw()

    # First-person camera looking down onto your frying pan & the restaurant line!
    sx = (rnd(1) - 0.5) * g.shake * 0.42
    sy = (rnd(1) - 0.5) * g.shake * 0.25 - g.kick * 0.22
    if g.state == "title":
        cam(0.26 + g.cam_focus_x, 3.04, 2.92, 0.56, 0.34, -0.34, 56)
    else:
        fx = g.cam_focus_x
        cam(0.16 + fx * 0.48 + sx, 3.12 + sy, 2.68, 0.42 + fx * 0.85 + sx * 0.3, 0.26, -0.24, 56)

    draw_burner_and_knobs()
    draw_ticket_rail_and_stack()

    # Kitchen line props from map.txt
    if g.butter_dish is not None:
        model("butter_dish", g.butter_dish.x, g.butter_dish.y, g.butter_dish.z, ry=g.butter_dish.yaw)
    if g.egg_carton is not None:
        model("egg_carton", g.egg_carton.x, g.egg_carton.y, g.egg_carton.z, ry=g.egg_carton.yaw)
    for pl in g.plates:
        model("plate_stack", pl.x, pl.y, pl.z, ry=pl.yaw)
    if g.bell is not None:
        model("bell", g.bell.x, g.bell.y, g.bell.z, ry=g.bell.yaw)
    for lm in g.lamps:
        model("heat_lamp", lm.x, lm.y, lm.z, ry=lm.yaw)

    # Animated Head Chef on the right side of the line!
    if g.chef is not None:
        since_c = t() - g.chef_anim_t
        if g.chef_anim in ("happy", "angry") and since_c < g.chef_anim_dur:
            model("chef", g.chef.x, g.chef.y, g.chef.z, ry=g.chef.yaw, anim=g.chef_anim, t=since_c)
        elif g.chef_anim == "impatient" and since_c < g.chef_anim_dur:
            model("chef", g.chef.x, g.chef.y, g.chef.z, ry=g.chef.yaw, anim="impatient", t=t())
        else:
            model("chef", g.chef.x, g.chef.y, g.chef.z, ry=g.chef.yaw, anim="idle", t=t())

    # Active frying pan + melted butter + sliding butter pats + egg!
    if g.pan is not None:
        draw_tilted_pan(g.pan)

    # Title Overlay
    if g.state == "title":
        banner_box("GET FRYIN", 8, 0xffd040, "LINE COOK PAN GREASER  -  BY DINGLE")
        rect(12, 162, 296, 70, 0x111520)
        rect(12, 162, 296, 2, 0xffd040)
        ctext("Z / SPACE: Drop a slab of butter", 169, 0xffe870)
        ctext("ARROWS / WASD: Tilt pan to coat it", 182, 0xffffff)
        ctext("X / K (x2): Crack egg & slide to Chef!", 195, 0x76f098)
        if g.best_score > 0:
            ctext("BEST: " + str(g.best_score) + " (" + str(g.best_pans) + " PANS)", 146, 0x70f0ff)
        if int(t() * 2.5) % 2 == 0:
            ctext("PRESS SPACE OR Z TO CLOCK IN", 214, 0xffd040)
        return

    if g.state == "verb":
        ui_verb_flash("FRY IT!", "GREASE THE PAN & SERVE THE CHEF!", g.verb_t / 0.9, 0xffe058)
        return

    draw_hud()

    # Game Over Overlay
    if g.state == "over":
        avg = int(round(g.cov_sum / max(1, g.order_num)))
        rect(40, 44, 240, 146, 0x10141f)
        rect(40, 44, 240, 2, 0xe2463a)
        rect(40, 188, 240, 2, 0xe2463a)
        ctext("86'D! BACK TO THE DISH PIT!", 54, 0xff5a52)
        ctext("SCORE: " + str(g.score), 78, 0xffd040)
        ctext("PANS SERVED: " + str(g.pans_served) + "   PERFECTS: " + str(g.perfect_pans), 96, 0xffffff)
        ctext("AVG COVERAGE: " + str(avg) + "%   BEST STREAK: " + str(g.best_streak), 114, 0x76e896)
        if not challenge_mode():
            ctext("HIGH SCORE: " + str(g.best_score), 134, 0x70f0ff)
            if t() - g.over_t > 0.6 and int(t() * 2.4) % 2 == 0:
                ctext("PRESS SPACE OR Z FOR NEXT SHIFT", 162, 0xffd040)
