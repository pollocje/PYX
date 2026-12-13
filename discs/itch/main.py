# ITCH
import math
from pyx_ui import ui_verb_flash
from pyx_score import quick_score, fmt_detail

class Obj:
    pass

g = Obj()
g.best = 0

BACK_X_MIN = -0.88
BACK_X_MAX = 0.88
BACK_Y_MIN = -0.56
BACK_Y_MAX = 0.82
CAM_Z = 2.35
CAM_Y = 0.14
CAM_FOV = 55.0

WALK_DUR = 1.35
GLARE_DUR = 1.40
SWING_DUR = 0.70
INTRO_TOTAL = WALK_DUR + GLARE_DUR + SWING_DUR

COLD_CUES = {
    "up": [
        "HIGHER! MY SHOULDER UP!",
        "NORTH! LIKE ON A COMPASS!",
        "UP! NO, MY UPPER UP!",
        "TOWARD MY NECK, PAL!"
    ],
    "down": [
        "LOWER! NEAR THE BELT!",
        "SOUTH! DOWN THE SPINE!",
        "MY OTHER UP! (GO DOWN!)",
        "BELOW THE WEIRD FRECKLE!"
    ],
    "right": [
        "EAST! GO EAST-ISH!",
        "MY RIGHT! NO YOUR RIGHT!",
        "TOWARD THE RIGHT ELBOW!",
        "OTHER LEFT! THAT WAY ->"
    ],
    "left": [
        "WEST! LEFT SIDE, PAL!",
        "MY LEFT! WAIT-YEAH LEFT!",
        "TOWARD MY LEFT SHOULDER!",
        "NOT EAST! GO LEFT!"
    ]
}

WARM_CUES = [
    "WARMER! RIGHT AROUND THERE!",
    "OH! CLOSE! KEEP LOOKING!",
    "MY SKIN IS TINGLING...",
    "ALMOST! JUST A HAIR OVER!"
]

HOT_CUES = [
    "OH YEAH RIGHT THERE!!",
    "AAAAH! THAT'S THE SPOT!",
    "DIG IN PAL! DON'T STOP!",
    "OH SWEET RELIEF!! YES!"
]

HOVER_HOT_CUES = [
    "RIGHT THERE! SCRATCH IT!",
    "HOLD CLICK OR SPACE! DIG IN!",
    "YES! RIGHT UNDER YOUR HAND!"
]

MOLE_CUES = [
    "OW!! NOT THE MOLE!!",
    "MY CRUSTY SCAB!! STOP!!",
    "DON'T PICK THAT, MAN!!",
    "YOWCH! HANDS OFF THE MOLE!"
]

PED_COLORS = [0x1c2430, 0x28212b, 0x1b2a29, 0x2b2620, 0x1e2130]

def hypot(a, b):
    return math.sqrt(a * a + b * b)

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)

def lerp(a, b, f):
    return a + (b - a) * f

def smoothstep(u):
    u = clamp(u, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)

def rrange(lo, hi):
    return lo + (hi - lo) * rnd()

def rpick(seq):
    idx = int(rnd() * len(seq))
    if idx >= len(seq):
        idx = len(seq) - 1
    return seq[idx]

def fmt1(v):
    iv = int(v * 10.0 + 0.5)
    return f"{iv // 10}.{iv % 10}"

def ctext(s, y, col, small=False):
    cw = 4 if small else 7
    x = int(160 - len(s) * cw * 0.5)
    text(s, x + 1, y + 1, 0x080a10, small=small)
    text(s, x, y, col, small=small)

def draw_bubble(s, y, border_col, fill_col, text_col, tail_x=160, shake_px=0):
    cw = 7
    bw = len(s) * cw + 14
    if bw > 306:
        bw = 306
    ox = shake_px
    bx = int(160 - bw * 0.5) + ox
    bh = 18
    rect(bx - 1, y - 1, bw + 2, bh + 2, border_col)
    rect(bx, y, bw, bh, fill_col)
    tx = int(clamp(tail_x + ox, bx + 10, bx + bw - 10))
    rect(tx - 3, y + bh, 6, 4, border_col)
    rect(tx - 2, y + bh, 4, 3, fill_col)
    tx_s = int(160 - len(s) * cw * 0.5) + ox
    text(s, tx_s, y + 3, text_col, small=False)

def make_street():
    g.peds = []
    for i in range(5):
        p = Obj()
        p.x = 5.6 + (i % 2) * 1.1
        p.z = 2.0 - i * 3.6
        p.spd = (0.9 + rnd() * 0.55) * (1.0 if i % 2 == 0 else -1.0)
        p.col = PED_COLORS[i % len(PED_COLORS)]
        p.phase = rnd() * 6.28
        g.peds.append(p)

    g.flies = []
    for i in range(6):
        fl = Obj()
        fl.ax = -1.15 + rrange(-0.45, 0.35)
        fl.ay = 1.35 + rrange(-0.25, 0.35)
        fl.az = -2.35 + rrange(-0.7, 0.4)
        fl.rx = rrange(0.14, 0.28)
        fl.ry = rrange(0.08, 0.18)
        fl.rz = rrange(0.12, 0.24)
        fl.spd = rrange(4.5, 8.0)
        fl.ph = rnd() * 6.28
        g.flies.append(fl)

    g.wisps = []
    for i in range(6):
        w = Obj()
        w.x = -1.35 + rrange(-0.55, 0.4)
        w.z = -2.45 + rrange(-0.9, 0.35)
        w.ph = i * 0.35
        w.spd = rrange(0.45, 0.72)
        g.wisps.append(w)

def place_points_far(count, min_dist, avoid, avoid_dist):
    pts = []
    tries = 0
    while len(pts) < count and tries < 250:
        tries += 1
        x = rrange(BACK_X_MIN + 0.16, BACK_X_MAX - 0.16)
        y = rrange(BACK_Y_MIN + 0.14, BACK_Y_MAX - 0.14)
        ok = True
        for pt in pts:
            if hypot(x - pt[0], y - pt[1]) < min_dist:
                ok = False
                break
        if ok:
            for av in avoid:
                if hypot(x - av[0], y - av[1]) < avoid_dist:
                    ok = False
                    break
        if ok:
            pts.append((x, y))
    while len(pts) < count:
        pts.append((rrange(-0.45, 0.45), rrange(-0.25, 0.45)))
    return pts

def build_back():
    mole_pts = place_points_far(5, 0.34, [], 0.0)
    g.moles = []
    for i in range(len(mole_pts)):
        mx, my = mole_pts[i]
        m = Obj()
        m.x = mx
        m.y = my
        m.is_scab = (i % 2 == 1)
        m.r = 0.068 if m.is_scab else 0.056
        g.moles.append(m)

    spot_pts = place_points_far(3, 0.44, mole_pts, 0.25)
    g.spots = []
    for sp_pt in spot_pts:
        sp = Obj()
        sp.x = sp_pt[0]
        sp.y = sp_pt[1]
        sp.relief = 0.0
        g.spots.append(sp)

    g.freckles = []
    for _ in range(20):
        g.freckles.append((
            rrange(BACK_X_MIN + 0.06, BACK_X_MAX - 0.06),
            rrange(BACK_Y_MIN + 0.06, BACK_Y_MAX - 0.06),
            rrange(0.015, 0.032)
        ))

    g.hairs = []
    for _ in range(15):
        g.hairs.append((
            rrange(BACK_X_MIN + 0.08, BACK_X_MAX - 0.08),
            rrange(BACK_Y_MIN + 0.08, BACK_Y_MAX - 0.08),
            rrange(-1.1, 1.1)
        ))

    g.rashes = []
    for _ in range(6):
        g.rashes.append((
            rrange(BACK_X_MIN + 0.14, BACK_X_MAX - 0.14),
            rrange(BACK_Y_MIN + 0.14, BACK_Y_MAX - 0.14),
            rrange(0.12, 0.21),
            rrange(0.08, 0.14)
        ))

    g.grime = []
    for _ in range(9):
        g.grime.append((
            rrange(BACK_X_MIN + 0.08, BACK_X_MAX - 0.08),
            rrange(BACK_Y_MIN + 0.06, BACK_Y_MAX - 0.06),
            rrange(0.11, 0.22),
            rrange(0.07, 0.15),
            rrange(-0.4, 0.4)
        ))

def start_run():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "intro"
    g.submitted = False
    g.intro_t = 0.0
    g.glared = False
    g.step_cd = 0.18
    g.elapsed = 0.0
    g.score = 0
    g.won = False
    g.tolerance = 100.0
    g.spot_idx = 0
    g.hx = 0.0
    g.hy = 0.12
    g.prev_mx = mouse_x()
    g.prev_my = mouse_y()
    g.scratching = False
    g.sfx_cd = 0.0
    g.hurt_cd = 0.0
    g.shake = 0.0
    g.wiggle = 0.0
    g.cue_text = "ALRIGHT PAL... DIG IN!"
    g.cue_kind = "normal"
    g.cue_lock = 0.8
    g.cue_timer = 0.0
    g.last_dir = ""
    g.marks = []
    g.flakes = []
    make_street()
    build_back()

def end_run(won):
    g.state = "over"
    g.over_t = t()
    g.won = won
    done = g.spot_idx
    if won:
        tol_f = clamp(g.tolerance / 100.0, 0.0, 1.0)
        time_f = clamp((45.0 - g.elapsed) / 35.0, 0.0, 1.0)
        g.score = quick_score(0.55 + 0.45 * (0.55 * tol_f + 0.45 * time_f))
        detail = fmt_detail(f"3/3 IN {fmt1(g.elapsed)}S")
        sfx("win")
    else:
        cur = g.spots[g.spot_idx].relief if g.spot_idx < 3 else 0.0
        g.score = quick_score(clamp(((done + cur) / 3.0) * 0.48, 0.0, 0.48))
        detail = fmt_detail(f"{done}/3 {fmt1(g.elapsed)}S")
        sfx("fail")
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
        g.won = False
        g.intro_t = 0.0
        g.glared = False
        g.step_cd = 0.0
        g.elapsed = 0.0
        g.tolerance = 100.0
        g.spot_idx = 0
        g.hx = 0.0
        g.hy = 0.12
        g.prev_mx = mouse_x()
        g.prev_my = mouse_y()
        g.scratching = False
        g.shake = 0.0
        g.wiggle = 0.0
        g.marks = []
        g.flakes = []
        g.moles = []
        g.spots = []
        g.freckles = []
        g.hairs = []
        g.rashes = []
        g.grime = []
        make_street()

def update_street(d):
    for p in g.peds:
        p.z += p.spd * d
        if p.z > 4.5:
            p.z = -14.0
        elif p.z < -15.0:
            p.z = 4.0

def spawn_flakes(x, y, col, count):
    for _ in range(count):
        fl = Obj()
        fl.x = x + rrange(-0.06, 0.06)
        fl.y = y + rrange(-0.06, 0.06)
        fl.z = 0.06
        fl.vx = rrange(-0.9, 0.9)
        fl.vy = rrange(0.2, 1.1)
        fl.vz = rrange(0.3, 0.9)
        fl.life = rrange(0.22, 0.42)
        fl.col = col
        g.flakes.append(fl)

def pick_direction_cue(dx, dy):
    if abs(dy) >= abs(dx):
        dkey = "up" if dy > 0 else "down"
    else:
        dkey = "right" if dx > 0 else "left"
    if dkey != g.last_dir or g.cue_timer <= 0.0:
        g.last_dir = dkey
        g.cue_text = rpick(COLD_CUES[dkey])
        g.cue_timer = 1.15
        g.cue_kind = "normal"

def update_play(d):
    g.elapsed += d
    g.sfx_cd = max(0.0, g.sfx_cd - d)
    g.hurt_cd = max(0.0, g.hurt_cd - d)
    g.shake = max(0.0, g.shake - d * 2.4)
    g.wiggle = max(0.0, g.wiggle - d * 2.0)
    g.cue_lock = max(0.0, g.cue_lock - d)
    g.cue_timer = max(0.0, g.cue_timer - d)

    kx = (1.0 if btn(1) else 0.0) - (1.0 if btn(0) else 0.0)
    ky = (1.0 if btn(2) else 0.0) - (1.0 if btn(3) else 0.0)
    mx = mouse_x()
    my = mouse_y()
    if kx != 0.0 or ky != 0.0:
        spd = 1.45
        if kx != 0.0 and ky != 0.0:
            spd *= 0.7071
        g.hx = clamp(g.hx + kx * spd * d, BACK_X_MIN, BACK_X_MAX)
        g.hy = clamp(g.hy + ky * spd * d, BACK_Y_MIN, BACK_Y_MAX)
    elif abs(mx - g.prev_mx) > 0.6 or abs(my - g.prev_my) > 0.6:
        half_v = CAM_Z * math.tan((CAM_FOV * 0.5) * math.pi / 180.0)
        half_h = half_v * (320.0 / 240.0)
        wx = ((mx - 160.0) / 160.0) * half_h
        wy = CAM_Y - ((my - 120.0) / 120.0) * half_v
        g.hx = clamp(wx, BACK_X_MIN, BACK_X_MAX)
        g.hy = clamp(wy, BACK_Y_MIN, BACK_Y_MAX)
    g.prev_mx = mx
    g.prev_my = my

    g.scratching = mouse_btn(0) or btn(4) or key("space")

    alive_marks = []
    for mk in g.marks:
        mk[2] -= d
        if mk[2] > 0.0:
            alive_marks.append(mk)
    g.marks = alive_marks

    alive_fl = []
    for fl in g.flakes:
        fl.life -= d
        if fl.life > 0.0:
            fl.x += fl.vx * d
            fl.y += fl.vy * d
            fl.z += fl.vz * d
            fl.vy -= 2.4 * d
            alive_fl.append(fl)
    g.flakes = alive_fl

    sp = g.spots[g.spot_idx]
    dx = sp.x - g.hx
    dy = sp.y - g.hy
    dist = hypot(dx, dy)

    hit_mole = False
    if g.scratching:
        if g.sfx_cd <= 0.0:
            sfx("scratch", 0.7)
            g.sfx_cd = 0.12
            if len(g.marks) < 18:
                g.marks.append([g.hx + rrange(-0.04, 0.04), g.hy + rrange(-0.04, 0.04), 0.75])
            spawn_flakes(g.hx, g.hy, 0xf2d0b6, 2)

        for m in g.moles:
            if hypot(g.hx - m.x, g.hy - m.y) < m.r + 0.075:
                hit_mole = True
                if g.hurt_cd <= 0.0:
                    g.hurt_cd = 0.48
                    g.tolerance -= 14.0
                    g.shake = 0.35
                    sfx("ow", 0.9)
                    g.cue_text = rpick(MOLE_CUES)
                    g.cue_kind = "ow"
                    g.cue_lock = 0.85
                    spawn_flakes(m.x, m.y, 0xd93838, 5)
                break

    if not hit_mole:
        if dist <= 0.22:
            if g.scratching:
                sp.relief = min(1.0, sp.relief + 0.58 * d)
                g.tolerance = min(100.0, g.tolerance + 2.2 * d)
                g.wiggle = 0.2
                if g.cue_lock <= 0.0 or g.cue_kind != "hot":
                    g.cue_text = rpick(HOT_CUES)
                    g.cue_kind = "hot"
                    g.cue_lock = 0.65
                if sp.relief >= 1.0:
                    g.spot_idx += 1
                    g.tolerance = min(100.0, g.tolerance + 14.0)
                    spawn_flakes(sp.x, sp.y, 0x70e070, 10)
                    if g.spot_idx >= 3:
                        end_run(True)
                        return
                    sfx("relief", 0.9)
                    g.cue_text = f"AAAAH! SPOT {g.spot_idx} SOOTHED!"
                    g.cue_kind = "hot"
                    g.cue_lock = 1.1
                    g.last_dir = ""
                    return
            else:
                g.tolerance -= 1.5 * d
                if g.cue_lock <= 0.0:
                    g.cue_text = rpick(HOVER_HOT_CUES)
                    g.cue_kind = "warm"
                    g.cue_lock = 0.6
        elif dist <= 0.42:
            g.tolerance -= (2.2 if g.scratching else 1.7) * d
            if g.cue_lock <= 0.0 and g.cue_timer <= 0.0:
                g.cue_text = rpick(WARM_CUES)
                g.cue_kind = "warm"
                g.cue_timer = 0.9
        else:
            g.tolerance -= (3.6 if g.scratching else 1.8) * d
            if g.cue_lock <= 0.0:
                if g.scratching and g.cue_timer <= 0.0:
                    g.cue_text = "WRONG PATCH! MOVE IT!"
                    g.cue_kind = "normal"
                    g.cue_timer = 0.75
                elif not g.scratching:
                    pick_direction_cue(dx, dy)

    if g.tolerance <= 0.0:
        g.tolerance = 0.0
        end_run(False)

def _update():
    d = min(dt(), 0.05)
    g.shake = max(0.0, g.shake - d * 1.45)

    if g.state == "title":
        update_street(d)
        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            start_run()
        return

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "play"
        return

    if g.state == "intro":
        g.intro_t += d
        update_street(d)
        if g.intro_t < WALK_DUR:
            g.step_cd -= d
            if g.step_cd <= 0.0:
                sfx("step", 0.55)
                g.step_cd = 0.42
        elif not g.glared:
            g.glared = True
            g.shake = 0.92
            sfx("glare", 0.95)
        if g.intro_t > 0.65 and (btnp(4) or mouse_btnp(0) or keyp("space")):
            g.shake = 0.0
            g.state = "play"
            return
        if g.intro_t >= INTRO_TOTAL:
            g.shake = 0.0
            g.state = "play"
        return

    if g.state == "over":
        if not challenge_mode() and (t() - g.over_t > 0.55):
            if btnp(4) or mouse_btnp(0) or keyp("r") or keyp("space") or keyp("enter"):
                start_run()
        return

    update_play(d)

def lp_rot(x, y, z, s_r, c_r, lx, ly, lz):
    return (x + lx * c_r + lz * s_r, y + ly, z - lx * s_r + lz * c_r)

def draw_guy_body(x, y, z, ry, s_r, c_r, pose):
    skin = 0xc99679
    skin_d = 0x9b6d55
    grime = 0x694d3a
    coat = 0x4b3b2d
    coat_t = 0x362a20
    flannel = 0x6b3a30

    # Mismatched worn boots
    p = lp_rot(x, y, z, s_r, c_r, -0.15, 0.07, 0.04)
    cube(p[0], p[1], p[2], 0.16, 0.14, 0.25, 0x261c15, ry=ry + 0.08)
    p = lp_rot(x, y, z, s_r, c_r, 0.15, 0.07, 0.02)
    cube(p[0], p[1], p[2], 0.16, 0.14, 0.24, 0x32251d, ry=ry - 0.10)

    # Baggy dirty patched trousers
    p = lp_rot(x, y, z, s_r, c_r, -0.14, 0.42, 0.0)
    cube(p[0], p[1], p[2], 0.21, 0.62, 0.23, 0x2b333b, ry=ry)
    p = lp_rot(x, y, z, s_r, c_r, -0.15, 0.44, 0.12)
    cube(p[0], p[1], p[2], 0.11, 0.13, 0.03, 0x524436, ry=ry)
    p = lp_rot(x, y, z, s_r, c_r, 0.14, 0.42, 0.0)
    cube(p[0], p[1], p[2], 0.21, 0.62, 0.23, 0x252c33, ry=ry)

    # Hunched bare grimy torso + grime & rash patches
    lean = 0.22 if pose != "glare" else 0.14
    p = lp_rot(x, y, z, s_r, c_r, 0.0, 0.98, 0.03)
    cube(p[0], p[1], p[2], 0.56, 0.66, 0.34, skin, rx=lean, ry=ry)
    for g_pt in (
        (-0.11, 1.02, 0.20, 0.18, 0.14, 0.04, grime, 0.2),
        (0.13, 0.89, 0.19, 0.16, 0.13, 0.04, 0x7a5943, -0.3),
        (0.03, 1.12, 0.19, 0.15, 0.09, 0.03, 0xb55e55, 0.0),
        (-0.12, 1.06, -0.15, 0.20, 0.16, 0.04, grime, 0.0),
        (0.14, 0.92, -0.14, 0.18, 0.14, 0.04, 0x7d5d48, 0.0),
    ):
        p = lp_rot(x, y, z, s_r, c_r, g_pt[0], g_pt[1], g_pt[2])
        cube(p[0], p[1], p[2], g_pt[3], g_pt[4], g_pt[5], g_pt[6], ry=ry, rz=g_pt[7])

    # Bare hunched shoulders
    for sx in (-0.24, 0.24):
        p = lp_rot(x, y, z, s_r, c_r, sx, 1.23, 0.05)
        sphere(p[0], p[1], p[2], 0.15, skin)

    # Tattered oversized coat/flannel dragged down off his shoulders
    p = lp_rot(x, y, z, s_r, c_r, 0.0, 0.80, -0.02)
    cube(p[0], p[1], p[2], 0.66, 0.38, 0.40, coat, rx=0.10, ry=ry)
    p = lp_rot(x, y, z, s_r, c_r, -0.28, 0.94, 0.05)
    cube(p[0], p[1], p[2], 0.15, 0.42, 0.34, flannel, ry=ry, rz=0.22)
    p = lp_rot(x, y, z, s_r, c_r, 0.28, 0.94, 0.05)
    cube(p[0], p[1], p[2], 0.15, 0.42, 0.34, coat_t, ry=ry, rz=-0.22)
    p = lp_rot(x, y, z, s_r, c_r, 0.0, 0.65, -0.12)
    cube(p[0], p[1], p[2], 0.64, 0.24, 0.22, coat_t, ry=ry)
    p = lp_rot(x, y, z, s_r, c_r, 0.14, 0.64, -0.22)
    cube(p[0], p[1], p[2], 0.18, 0.18, 0.04, 0x261c14, ry=ry)

    # Arms + torn fingerless gloves with exposed grimy fingertips
    tw = math.sin(t() * 14.0) * 0.04 if pose == "idle" else 0.0
    for side in (-1.0, 1.0):
        dy = tw if side < 0 else -tw
        p = lp_rot(x, y, z, s_r, c_r, side * 0.34, 0.94 + dy, 0.09)
        cube(p[0], p[1], p[2], 0.16, 0.38, 0.16, coat if side < 0 else flannel, rx=-0.38, ry=ry, rz=side * -0.15)
        p = lp_rot(x, y, z, s_r, c_r, side * 0.35, 0.76 + dy, 0.23)
        cube(p[0], p[1], p[2], 0.11, 0.11, 0.12, 0x24201e, ry=ry)
        p = lp_rot(x, y, z, s_r, c_r, side * 0.35, 0.72 + dy, 0.30)
        cube(p[0], p[1], p[2], 0.09, 0.06, 0.06, skin_d, ry=ry)

def draw_guy_head(x, y, z, ry, s_r, c_r, pose):
    skin = 0xc99679
    skin_d = 0x9b6d55
    hair_c = 0x241913
    hair_h = 0x36271e

    # Neck, head, face smudges & crooked ears
    p = lp_rot(x, y, z, s_r, c_r, 0.0, 1.33, 0.08)
    cyl(p[0], p[1], p[2], 0.12, 0.16, skin_d)
    p = lp_rot(x, y, z, s_r, c_r, 0.0, 1.54, 0.11)
    sphere(p[0], p[1], p[2], 0.21, skin)
    p = lp_rot(x, y, z, s_r, c_r, -0.11, 1.59, 0.28)
    cube(p[0], p[1], p[2], 0.09, 0.06, 0.03, 0x694d3a, ry=ry, rz=0.25)
    p = lp_rot(x, y, z, s_r, c_r, 0.10, 1.50, 0.29)
    cube(p[0], p[1], p[2], 0.08, 0.05, 0.03, 0x694d3a, ry=ry, rz=-0.2)
    for sx in (-0.21, 0.21):
        p = lp_rot(x, y, z, s_r, c_r, sx, 1.53, 0.10)
        sphere(p[0], p[1], p[2], 0.05, skin_d)

    # Matted tangled greasy hair chunks
    hair_parts = (
        (0.0, 1.72, 0.09, 0.34, 0.14, 0.34, 0.0, 0.1),
        (-0.13, 1.68, 0.15, 0.16, 0.18, 0.20, 0.2, 0.32),
        (0.14, 1.69, 0.13, 0.17, 0.17, 0.20, -0.15, -0.35),
        (0.02, 1.70, 0.22, 0.14, 0.12, 0.11, 0.35, 0.22),
        (-0.08, 1.67, 0.24, 0.11, 0.14, 0.08, 0.4, -0.3),
        (0.0, 1.56, -0.08, 0.34, 0.30, 0.16, 0.15, 0.0),
        (-0.14, 1.48, -0.05, 0.14, 0.22, 0.12, 0.0, 0.25),
        (0.14, 1.47, -0.05, 0.14, 0.24, 0.12, 0.0, -0.25),
    )
    for i in range(len(hair_parts)):
        hp = hair_parts[i]
        p = lp_rot(x, y, z, s_r, c_r, hp[0], hp[1], hp[2])
        cube(p[0], p[1], p[2], hp[3], hp[4], hp[5], hair_c if i % 2 == 0 else hair_h, rx=hp[6], ry=ry, rz=hp[7])

    # Sunken dark eye sockets + bloodshot eyes + jittering pupils
    jit = math.sin(t() * 29.0) * 0.008 if pose == "glare" else 0.0
    for side in (-1.0, 1.0):
        ox = side * 0.078
        p = lp_rot(x, y, z, s_r, c_r, ox, 1.565, 0.275)
        cube(p[0], p[1], p[2], 0.085, 0.068, 0.04, 0x452d23, ry=ry)
        p = lp_rot(x, y, z, s_r, c_r, ox, 1.568, 0.292)
        cube(p[0], p[1], p[2], 0.064, 0.046, 0.025, 0xe8cece, ry=ry)
        p = lp_rot(x, y, z, s_r, c_r, ox + side * 0.02, 1.566, 0.298)
        cube(p[0], p[1], p[2], 0.024, 0.022, 0.022, 0xc23c3c, ry=ry)
        p = lp_rot(x, y, z, s_r, c_r, ox + jit, 1.566, 0.304)
        ps = 0.022 if side < 0 else 0.030
        cube(p[0], p[1], p[2], ps, ps, 0.022, 0x0e0e10, ry=ry)
        p = lp_rot(x, y, z, s_r, c_r, ox, 1.615, 0.295)
        cube(p[0], p[1], p[2], 0.08, 0.024, 0.03, hair_c, ry=ry, rz=side * -0.28)

    # Crooked nose + scruffy overgrown beard & patchy mustache
    p = lp_rot(x, y, z, s_r, c_r, 0.008, 1.515, 0.315)
    cube(p[0], p[1], p[2], 0.055, 0.075, 0.065, 0xb8755d, ry=ry, rz=0.14)
    beard = (
        (0.0, 1.38, 0.21, 0.24, 0.14, 0.18),
        (-0.12, 1.43, 0.19, 0.12, 0.15, 0.16),
        (0.12, 1.43, 0.19, 0.12, 0.15, 0.16),
        (0.0, 1.33, 0.24, 0.16, 0.11, 0.13),
        (-0.07, 1.36, 0.26, 0.09, 0.12, 0.09),
        (0.08, 1.35, 0.25, 0.09, 0.13, 0.09),
        (0.0, 1.475, 0.28, 0.17, 0.04, 0.05),
    )
    for i in range(len(beard)):
        bp = beard[i]
        p = lp_rot(x, y, z, s_r, c_r, bp[0], bp[1], bp[2])
        cube(p[0], p[1], p[2], bp[3], bp[4], bp[5], hair_h if i % 2 == 0 else hair_c, ry=ry)

    # Gaping mouth with crooked yellowed teeth
    p = lp_rot(x, y, z, s_r, c_r, 0.0, 1.435, 0.288)
    cube(p[0], p[1], p[2], 0.125, 0.068 if pose == "glare" else 0.038, 0.04, 0x220a0d, ry=ry)
    teeth = ((-0.042, 0.014), (-0.010, 0.018), (0.022, 0.012), (0.044, -0.016))
    for ti in range(len(teeth)):
        p = lp_rot(x, y, z, s_r, c_r, teeth[ti][0], 1.435 + teeth[ti][1], 0.305)
        cube(p[0], p[1], p[2], 0.022, 0.024, 0.022, 0xe0d29b if ti % 2 == 0 else 0xc9b879, ry=ry, rz=(ti - 1.5) * 0.15)

def draw_unhomed_guy(x, y, z, ry, pose="idle"):
    s_r = math.sin(ry)
    c_r = math.cos(ry)
    draw_guy_body(x, y, z, ry, s_r, c_r, pose)
    draw_guy_head(x, y, z, ry, s_r, c_r, pose)

def draw_street_buildings():
    bcols = (0x6e3d35, 0x4d5b6b, 0x5c4638, 0x48544b)
    acols = (0x8f2929, 0x2c5c75, 0x7a5926, 0x365c42)
    for i in range(5):
        bz = 2.8 - i * 4.3
        bh = 4.4 + (i % 2) * 1.3
        cube(-4.8, 2.2, bz - 2.15, 2.2, 4.4, 1.1, 0x0b0e14)
        cube(-4.3, bh * 0.5, bz, 3.1, bh, 3.2, bcols[i % 4], tex=True)
        cube(-2.72, 0.95, bz + 0.75, 0.14, 1.9, 0.76, 0x1e222b)
        cube(-2.70, 0.95, bz + 0.75, 0.05, 1.75, 0.62, 0x3b2d26)
        cube(-2.73, 1.45, bz - 0.55, 0.09, 1.15, 1.3, 0xe8b054 if i % 2 == 0 else 0x6ea8c9)
        cube(-2.45, 2.15, bz - 0.55, 0.65, 0.22, 1.45, acols[i % 4], rz=0.22)
        cube(-2.73, 3.15, bz + 0.55, 0.08, 0.75, 0.65, 0x3b4859 if i != 1 else 0xd9a857)
        cube(-2.73, 3.15, bz - 0.65, 0.08, 0.75, 0.65, 0xd9a857 if i % 2 == 0 else 0x262e3a)
        if i == 1:
            cube(-2.68, 2.52, bz + 0.65, 0.06, 0.22, 0.85, 0xf74d6f)

def draw_street_props(lamp_on):
    # Flickering Streetlight near the dumpster/shelter
    cyl(1.08, 0.0, -2.85, 0.055, 2.95, 0x2c323d)
    cube(0.62, 2.90, -2.85, 0.95, 0.08, 0.08, 0x2c323d)
    cube(0.22, 2.80, -2.85, 0.26, 0.10, 0.18, 0x1f242c)
    cube(0.22, 2.73, -2.85, 0.18, 0.06, 0.14, 0xffe48f if lamp_on else 0x665432)
    if lamp_on:
        cube(0.15, 0.005, -2.85, 2.2, 0.005, 2.0, 0x7d7258)

    # Trash cans & garbage bags along sidewalk
    for tz in (1.35, -5.45):
        cyl(-2.18, 0.0, tz, 0.26, 0.72, 0x4b545e)
        cyl(-2.18, 0.70, tz, 0.28, 0.07, 0x5c6673)
        sphere(-1.76, 0.20, tz + 0.22, 0.24, 0x161920)
        sphere(-1.82, 0.18, tz - 0.18, 0.20, 0x1c2029)

    # Green metal dumpster behind the unhomed guy
    cube(-1.92, 0.56, -3.72, 1.38, 1.12, 1.18, 0x2a4733, tex=True)
    cube(-1.92, 1.15, -3.74, 1.42, 0.10, 1.22, 0x18211c, rx=0.14)
    cube(-1.21, 0.60, -3.72, 0.06, 0.85, 0.95, 0x223b2a)
    sphere(-1.62, 1.18, -3.65, 0.26, 0x14171d)
    sphere(-1.95, 1.20, -3.55, 0.24, 0x1b1f26)

    # Cardboard shelter, sleeping roll, sign & bottles/cans
    cube(-2.22, 0.45, -2.25, 0.95, 0.92, 1.28, 0x876443, rz=-0.14)
    cube(-2.05, 0.92, -2.25, 1.10, 0.07, 1.32, 0x99734f, rz=0.28)
    cube(-1.92, 0.08, -2.28, 0.75, 0.12, 1.05, 0x3b4452)
    cube(-1.68, 0.24, -1.55, 0.05, 0.46, 0.42, 0x9c7853, ry=0.55, rx=-0.18)
    cube(-1.63, 0.28, -1.53, 0.02, 0.04, 0.26, 0x261d17, ry=0.55)
    cube(-1.63, 0.19, -1.53, 0.02, 0.04, 0.20, 0x261d17, ry=0.55)
    cyl(-1.42, 0.0, -1.48, 0.045, 0.12, 0x9aa3ad)
    cyl(-1.32, 0.0, -1.58, 0.042, 0.19, 0x2b6b3e)

def draw_street_scene(cam_x, cam_y, cam_z, tx, ty, tz, fov, guy_x, guy_z, guy_ry, pose="idle"):
    cls(0x161d2b)
    fog(0x161d2b, 11, 30)
    lamp_on = (math.sin(t() * 39.0) * math.sin(t() * 14.3) < 0.78)
    light(0.32, 0.85, 0.55, 0.49 if lamp_on else 0.35)
    cam(cam_x, cam_y, cam_z, tx=tx, ty=ty, tz=tz, fov=fov)

    plane(-1.0, 0.0, -5.0, w=4.6, d=28.0, color=0x5f6670, tex=True, uv=6)
    cube(1.32, 0.01, -5.0, 0.16, 0.10, 28.0, 0x777f8a)
    plane(4.5, -0.06, -5.0, w=6.4, d=28.0, color=0x222630, tex=True, uv=5)

    for i in range(13):
        cube(-1.0, 0.002, 4.6 - i * 1.65, 4.4, 0.005, 0.04, 0x424852)
    for i in range(10):
        cube(4.4, -0.055, 4.0 - i * 2.2, 0.14, 0.01, 1.0, 0xc99d34)

    for pd in (
        (0.35, 0.004, 0.55, 0.95, 0.65, 0x263a52),
        (-0.15, 0.004, -1.95, 1.15, 0.85, 0x2c3c4f),
        (1.65, -0.054, -2.5, 0.85, 1.5, 0x213247),
        (0.45, 0.004, -5.2, 0.9, 0.7, 0x24364a),
    ):
        cube(pd[0], pd[1], pd[2], pd[3], 0.006, pd[4], pd[5])
    if lamp_on:
        cube(0.18, 0.006, -1.98, 0.55, 0.006, 0.42, 0x806a3f)

    draw_street_buildings()
    draw_street_props(lamp_on)

    for p in g.peds:
        sway = math.sin(t() * 6.5 + p.phase) * 0.09
        cube(p.x - 0.10, 0.35, p.z + sway, 0.14, 0.70, 0.16, 0x151922)
        cube(p.x + 0.10, 0.35, p.z - sway, 0.14, 0.70, 0.16, 0x151922)
        cube(p.x, 0.98, p.z, 0.44, 0.66, 0.26, p.col)
        sphere(p.x, 1.46, p.z, 0.17, 0x6b5446)

    bob = abs(math.sin(t() * 5.0)) * 0.025 if pose == "idle" else 0.0
    draw_unhomed_guy(guy_x, bob, guy_z, guy_ry, pose=pose)

    for fl in g.flies:
        cube(
            guy_x + (fl.ax + 1.15) + math.sin(t() * fl.spd + fl.ph) * fl.rx,
            fl.ay + math.cos(t() * (fl.spd * 1.3) + fl.ph) * fl.ry,
            guy_z + (fl.az + 2.35) + math.cos(t() * (fl.spd * 0.9) + fl.ph) * fl.rz,
            0.032, 0.024, 0.032, 0x101012
        )

    for w in g.wisps:
        age = (t() * w.spd + w.ph) % 1.0
        sz = (1.0 - age * 0.65) * 0.09
        cube(
            w.x + math.sin(t() * 3.2 + w.ph * 5.0) * 0.12,
            0.75 + age * 1.45,
            w.z + math.cos(t() * 2.7 + w.ph * 4.0) * 0.08,
            sz, sz * 1.4, sz, 0x5c7a36 if age < 0.5 else 0x455c2b
        )

def draw_back_details(wig_x, wig_y):
    for gr in g.grime:
        cube(gr[0] + wig_x, gr[1] + wig_y, -0.024, gr[2], gr[3], 0.014, 0x876049, rz=gr[4])
        cube(gr[0] + 0.04 + wig_x, gr[1] - 0.02 + wig_y, -0.020, gr[2] * 0.65, gr[3] * 0.65, 0.014, 0x6e4e3a, rz=-gr[4])

    for r in g.rashes:
        cube(r[0] + wig_x, r[1] + wig_y, -0.018, r[2], r[3], 0.015, 0xd46860)
        cube(r[0] + wig_x, r[1] + wig_y, -0.016, r[2] * 0.6, r[3] * 0.6, 0.015, 0xc24d46)

    if g.state == "play" and g.spot_idx < 3:
        sp = g.spots[g.spot_idx]
        if hypot(g.hx - sp.x, g.hy - sp.y) < 0.30:
            pulse = 0.075 + 0.03 * math.sin(t() * 14.0)
            cube(sp.x + wig_x, sp.y + wig_y, -0.015, pulse * 2.4, pulse * 2.4, 0.016, 0xe8645e)

    for fr in g.freckles:
        cube(fr[0] + wig_x, fr[1] + wig_y, -0.014, fr[2], fr[2], 0.01, 0x804f38)

    for hr in g.hairs:
        cube(hr[0] + wig_x, hr[1] + wig_y, -0.009, 0.013, 0.068, 0.012, 0x261912, rz=hr[2])
        cube(hr[0] + 0.02 + wig_x, hr[1] + 0.01 + wig_y, -0.009, 0.011, 0.052, 0.012, 0x33231a, rz=-hr[2] * 0.7)

    for m in g.moles:
        mx = m.x + wig_x
        my = m.y + wig_y
        if m.is_scab:
            sphere(mx, my, 0.004, m.r, 0xa82828)
            cube(mx, my, 0.038, m.r * 1.1, m.r * 0.75, 0.026, 0x6b2618, rz=0.4)
            cube(mx - 0.015, my + 0.012, 0.044, m.r * 0.55, m.r * 0.45, 0.02, 0x99693b, rz=-0.3)
        else:
            sphere(mx, my, 0.006, m.r, 0x382218)
            sphere(mx + 0.015, my - 0.01, 0.012, m.r * 0.65, 0x291810)
            cube(mx + 0.01, my + 0.03, 0.035, 0.009, 0.055, 0.009, 0x1a110b, rz=0.35)

    for mk in g.marks:
        cube(mk[0] + wig_x, mk[1] + wig_y, -0.01, 0.024, 0.14, 0.01, 0xe85656, rz=0.14)

    for fl in g.flakes:
        cube(fl.x, fl.y, fl.z, 0.028, 0.028, 0.028, fl.col)

    cube(0.85 + math.sin(t() * 6.2) * 0.25, 0.76 + math.cos(t() * 8.4) * 0.14, 0.25, 0.032, 0.022, 0.032, 0x101014)

def draw_scratch_hand():
    hy_off = math.sin(t() * 34.0) * 0.075 if g.scratching else 0.0
    hz = 0.055 if g.scratching else 0.18
    hcol = 0xf0bea2
    hcol_sh = 0xd9a184

    cube(g.hx + 0.16, g.hy - 0.46 + hy_off, hz + 0.20, 0.18, 0.30, 0.11, 0x2f4e6e, rx=-0.38, rz=-0.22)
    cube(g.hx + 0.11, g.hy - 0.30 + hy_off, hz + 0.13, 0.14, 0.20, 0.085, hcol_sh, rx=-0.32, rz=-0.18)
    cube(g.hx + 0.035, g.hy - 0.12 + hy_off, hz + 0.06, 0.21, 0.21, 0.075, hcol, rx=-0.22)
    cube(g.hx + 0.025, g.hy - 0.03 + hy_off, hz + 0.04, 0.19, 0.055, 0.075, hcol_sh, rx=-0.15)
    cube(g.hx - 0.09, g.hy - 0.10 + hy_off, hz + 0.06, 0.046, 0.11, 0.046, hcol, rx=0.15, rz=0.55)
    cube(g.hx - 0.13, g.hy - 0.04 + hy_off, hz + 0.04, 0.040, 0.075, 0.040, hcol_sh, rx=0.35, rz=0.45)

    curl1 = 0.45 if g.scratching else 0.18
    curl2 = 0.92 if g.scratching else 0.38
    dy_tip = 0.052 if g.scratching else 0.068
    dz_tip = -0.028 if g.scratching else -0.012
    for fi in range(4):
        fx = g.hx - 0.055 + fi * 0.044
        fy = g.hy + 0.015 + hy_off - (0.022 if fi in (0, 3) else 0.0)
        cube(fx, fy + 0.03, hz + 0.02, 0.035, 0.075, 0.038, hcol, rx=curl1)
        cube(fx, fy + dy_tip, hz + dz_tip, 0.031, 0.065, 0.034, hcol_sh, rx=curl2)
        cube(fx, fy + dy_tip + 0.022, hz + dz_tip - 0.018, 0.025, 0.026, 0.016, 0xfaf0e6, rx=curl2)

def draw_back_scene():
    bg = 0x291818 if (g.state == "over" and not g.won) else 0x1a202b
    cls(bg)
    fog(bg, 8, 24)
    light(0.32, 0.80, 0.85, 0.46)

    sx = math.sin(t() * 48.0) * g.shake * 0.09
    sy = math.cos(t() * 53.0) * g.shake * 0.07
    cam(sx, CAM_Y + sy, CAM_Z, tx=0.0, ty=CAM_Y, tz=0.0, fov=CAM_FOV)

    cube(-1.8, 0.4, -2.5, 2.2, 3.5, 0.5, 0x261d1c)
    cube(1.8, 0.4, -2.6, 2.2, 3.5, 0.5, 0x202730)

    wig_x = math.sin(t() * 24.0) * g.wiggle * 0.03
    wig_y = math.cos(t() * 19.0) * g.wiggle * 0.02
    skin = 0xd99278 if (g.state == "over" and not g.won) else 0xcf977a
    skin_hi = 0xdead90
    skin_mid = 0xbe866b
    skin_sh = 0xa87057

    cube(wig_x, 0.42 + wig_y, -0.35, 2.06, 1.05, 0.62, skin)
    cube(wig_x, -0.22 + wig_y, -0.35, 1.82, 0.82, 0.60, skin_mid)
    cube(-0.98 + wig_x, 0.36 + wig_y, -0.28, 0.16, 1.15, 0.44, skin_sh, rz=-0.06)
    cube(0.98 + wig_x, 0.36 + wig_y, -0.28, 0.16, 1.15, 0.44, skin_sh, rz=0.06)
    cube(-0.42 + wig_x, 0.94 + wig_y, -0.28, 0.72, 0.24, 0.40, skin_mid, rz=0.30)
    cube(0.42 + wig_x, 0.94 + wig_y, -0.28, 0.72, 0.24, 0.40, skin_mid, rz=-0.30)

    for side in (-1.0, 1.0):
        cube(side * 0.45 + wig_x, 0.54 + wig_y, -0.08, 0.46, 0.48, 0.14, skin_hi, rz=side * -0.18)
        sphere(side * 0.44 + wig_x, 0.58 + wig_y, -0.11, 0.24, skin_hi)
        cube(side * 0.56 + wig_x, 0.40 + wig_y, -0.05, 0.22, 0.38, 0.08, skin_sh, rz=side * 0.22)
        sphere(side * 0.88 + wig_x, 0.72 + wig_y, -0.25, 0.32, skin)

    cube(-0.15 + wig_x, 0.15 + wig_y, -0.04, 0.17, 1.48, 0.055, skin_hi)
    cube(0.15 + wig_x, 0.15 + wig_y, -0.04, 0.17, 1.48, 0.055, skin_hi)
    cube(wig_x, 0.14 + wig_y, -0.045, 0.13, 1.48, 0.035, skin_sh)
    for i in range(7):
        sphere(wig_x, -0.44 + i * 0.20 + wig_y, -0.036, 0.052, skin_mid)

    cyl(wig_x, 0.96 + wig_y, -0.26, 0.26, 0.32, skin_mid)
    cube(wig_x, 1.06 + wig_y, -0.04, 0.38, 0.03, 0.04, 0x8a5b44)
    cube(wig_x, 1.16 + wig_y, -0.04, 0.34, 0.03, 0.04, 0x8a5b44)
    sphere(wig_x, 1.38 + wig_y, -0.24, 0.33, skin_mid)
    sphere(-0.34 + wig_x, 1.34 + wig_y, -0.22, 0.08, skin_sh)
    sphere(0.34 + wig_x, 1.33 + wig_y, -0.22, 0.08, skin_sh)

    for lk in (
        (0.0, 1.44, -0.18, 0.62, 0.32, 0.48, 0.0, 0x221812),
        (-0.22, 1.24, -0.04, 0.16, 0.36, 0.12, 0.18, 0x2e2119),
        (-0.08, 1.18, -0.03, 0.14, 0.42, 0.12, -0.08, 0x1c140f),
        (0.08, 1.20, -0.03, 0.16, 0.38, 0.12, 0.12, 0x2b1e16),
        (0.23, 1.22, -0.04, 0.15, 0.34, 0.12, -0.22, 0x221812),
        (-0.31, 1.30, -0.08, 0.13, 0.26, 0.14, 0.30, 0x1c140f),
        (0.31, 1.28, -0.08, 0.13, 0.28, 0.14, -0.28, 0x2e2119),
    ):
        cube(lk[0] + wig_x, lk[1] + wig_y, lk[2], lk[3], lk[4], lk[5], lk[7], rz=lk[6])

    cube(-1.04 + wig_x, -0.18 + wig_y, -0.14, 0.24, 1.18, 0.44, 0x4b3b2d, rz=0.14)
    cube(-0.98 + wig_x, -0.34 + wig_y, -0.05, 0.18, 0.68, 0.22, 0x6b3a30, rz=0.22)
    cube(1.04 + wig_x, -0.18 + wig_y, -0.14, 0.24, 1.18, 0.44, 0x3b2e23, rz=-0.14)
    cube(0.98 + wig_x, -0.34 + wig_y, -0.05, 0.18, 0.68, 0.22, 0x5c3228, rz=-0.22)
    cube(wig_x, -0.68 + wig_y, -0.10, 1.96, 0.18, 0.26, 0x4b3b2d)
    cube(-0.35 + wig_x, -0.62 + wig_y, -0.02, 0.68, 0.10, 0.10, 0x6b3a30, rz=-0.06)
    cube(0.38 + wig_x, -0.63 + wig_y, -0.02, 0.66, 0.10, 0.10, 0x362a20, rz=0.05)
    cube(wig_x, -0.84 + wig_y, -0.32, 1.98, 0.34, 0.66, 0x263447)
    cube(wig_x, -0.75 + wig_y, -0.01, 1.94, 0.06, 0.06, 0x47392b)

    draw_back_details(wig_x, wig_y)
    if g.state == "play":
        draw_scratch_hand()

def draw_title_ui():
    rect(0, 0, 320, 44, 0xc80b0f18)
    rect(0, 44, 320, 2, 0xffd166)
    ctext("ITCH", 8, 0xffd166)
    ctext("SCRATCH A STRANGER'S BACK", 27, 0xf4f1de, small=True)

    rect(18, 186, 284, 48, 0xd00b0f18)
    rect(18, 186, 284, 1, 0x57cc99)
    ctext("MOUSE + CLICK  OR  WASD + SPACE", 192, 0x98c1d9, small=True)
    ctext("DECODE HIS SHOUTS & AVOID MOLES!", 203, 0xe0fbfc, small=True)
    ctext("CLICK OR PRESS SPACE TO WALK", 218, 0x70e070, small=True)
    if g.best > 0:
        text(f"BEST {g.best}", 250, 8, 0xffd166, small=True)

def draw_intro_ui():
    if g.intro_t >= WALK_DUR + 0.10 and g.intro_t < WALK_DUR + GLARE_DUR + 0.05:
        sh = int(math.sin(t() * 58.0) * g.shake * 5.0)
        draw_bubble("HEY PAL... SCRATCH MY BACK!", 22, 0xe63946, 0xfff8e7, 0x101420, 160, shake_px=sh)
    ctext("SPACE / CLICK TO SKIP", 226, 0xd8dee9, small=True)

def draw_play_ui():
    rect(0, 0, 320, 24, 0xb80d121c)
    text(f"SPOTS {g.spot_idx}/3", 6, 3, 0xf4f1de, small=False)
    for i in range(3):
        px = 78 + i * 14
        col = 0x57cc99 if i < g.spot_idx else (0xffd166 if i == g.spot_idx else 0x4a5568)
        rect(px, 6, 10, 8, col)
    text(f"TIME {fmt1(g.elapsed)}S", 6, 15, 0xa8dadc, small=True)

    text("TOLERANCE", 214, 3, 0xf4f1de, small=True)
    text(f"{int(g.tolerance)}%", 292, 3, 0xffd166, small=True)
    rect(214, 13, 100, 8, 0x2a3140)
    tw = int(clamp(g.tolerance, 0.0, 100.0))
    tcol = 0x57cc99 if g.tolerance > 55 else (0xffbe0b if g.tolerance > 25 else 0xe63946)
    if tw > 0:
        rect(215, 14, max(1, tw - 2), 6, tcol)

    bcol = 0xfff8e7
    tcol_b = 0x141824
    border = 0x141824
    if g.cue_kind == "ow":
        bcol = 0xffccd5
        tcol_b = 0x9b0014
        border = 0xe63946
    elif g.cue_kind == "hot":
        bcol = 0xd8f3dc
        tcol_b = 0x1b4332
        border = 0x40916c
    elif g.cue_kind == "warm":
        bcol = 0xfff3b0
        tcol_b = 0x543800
    draw_bubble(g.cue_text, 29, border, bcol, tcol_b, 160)

    sp = g.spots[g.spot_idx] if g.spot_idx < 3 else None
    rel = sp.relief if sp is not None else 1.0
    rect(78, 206, 164, 15, 0xb80d121c)
    text("RELIEF", 82, 210, 0xd8f3dc, small=True)
    rect(112, 210, 124, 7, 0x2a3140)
    rw = int(clamp(rel, 0.0, 1.0) * 122)
    if rw > 0:
        rect(113, 211, rw, 5, 0x57cc99)

    rect(0, 224, 320, 16, 0xc00d121c)
    ctext("MOUSE+LMB OR WASD+SPACE: SCRATCH | AVOID MOLES!", 228, 0xcbd5e1, small=True)

def draw_over_ui():
    rect(26, 36, 268, 166, 0xdc0e1320)
    rect(26, 36, 268, 2, 0x57cc99 if g.won else 0xe63946)
    rect(26, 200, 268, 2, 0x57cc99 if g.won else 0xe63946)

    if g.won:
        ctext("ALL ITCHES SOOTHED!", 48, 0x57cc99)
        ctext("\"BLESS YOU PAL. SAME TIME TOMORROW?\"", 68, 0xfff3b0, small=True)
    else:
        ctext("HE RAN AWAY!", 48, 0xe63946)
        ctext("\"GET YOUR CLAWS OFF MY MOLES!!\"", 68, 0xffccd5, small=True)

    ctext(f"SCORE: {g.score}", 96, 0xffd166)
    if not challenge_mode():
        ctext(f"BEST: {g.best}", 114, 0xa8dadc)
    done = 3 if g.won else g.spot_idx
    ctext(f"SPOTS: {done}/3   TIME: {fmt1(g.elapsed)}S", 136, 0xf4f1de, small=True)
    if not challenge_mode():
        ctext("PRESS SPACE, R, OR CLICK TO REPLAY", 174, 0x70e070, small=True)

def _draw():
    if g.state == "title":
        drift = math.sin(t() * 0.7) * 0.14
        draw_street_scene(
            0.35 + drift, 1.44, 0.75,
            -0.85, 1.24, -2.35, 58.0,
            -1.02, -2.28, 0.65, pose="idle"
        )
        draw_title_ui()
        return

    if g.state == "intro":
        if g.intro_t < WALK_DUR:
            f = g.intro_t / WALK_DUR
            stride = g.intro_t * 7.4
            bob_y = abs(math.sin(stride)) * 0.068
            sway_x = math.cos(stride) * 0.038
            cx = 0.25 + sway_x
            cy = 1.46 + bob_y
            cz = lerp(4.5, -0.35, f)
            tx = lerp(-0.15, -0.45, f) + sway_x * 0.5
            ty = 1.32 + bob_y * 0.5
            tz = lerp(-3.0, -2.2, f)
            draw_street_scene(cx, cy, cz, tx, ty, tz, 62.0, -1.08, -2.25, 1.15, pose="idle")
        elif g.intro_t < WALK_DUR + GLARE_DUR:
            u = clamp((g.intro_t - WALK_DUR) / 0.26, 0.0, 1.0)
            e = 1.0 - (1.0 - u) * (1.0 - u) * (1.0 - u)
            guy_x = lerp(-1.08, -0.32, e)
            guy_z = lerp(-2.25, -2.12, e)
            guy_ry = lerp(1.15, 0.04, e)
            sh_x = math.sin(t() * 54.0) * g.shake * 0.08
            sh_y = math.cos(t() * 61.0) * g.shake * 0.06
            cx = lerp(0.25, guy_x, e) + sh_x
            cy = lerp(1.46, 1.54, e) + sh_y
            cz = lerp(-0.35, -1.16, e)
            overshoot = math.sin(clamp(u, 0.0, 1.0) * math.pi) * -3.5
            fov = lerp(62.0, 31.0, e) + overshoot
            draw_street_scene(cx, cy, cz, guy_x + sh_x * 0.4, 1.50 + sh_y * 0.4, guy_z + 0.15, fov, guy_x, guy_z, guy_ry, pose="glare")
        else:
            u = (g.intro_t - WALK_DUR - GLARE_DUR) / SWING_DUR
            s = smoothstep(u)
            guy_x = lerp(-0.32, 0.0, s)
            guy_z = lerp(-2.12, -1.95, s)
            guy_ry = lerp(0.04, math.pi, s)
            cx = lerp(-0.32, 0.0, s)
            cy = lerp(1.54, 1.38, s)
            cz = lerp(-1.16, -0.55, s)
            fov = lerp(31.0, 55.0, s)
            draw_street_scene(cx, cy, cz, guy_x, 1.24, guy_z, fov, guy_x, guy_z, guy_ry, pose="glare")
        draw_intro_ui()
        return

    draw_back_scene()
    if g.state == "verb":
        ui_verb_flash("SCRATCH!", "SOOTHE 3 ITCHES, AVOID MOLES!", g.verb_t / 0.9)
    elif g.state == "play":
        draw_play_ui()
    else:
        draw_over_ui()
