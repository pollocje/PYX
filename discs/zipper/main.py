# ZIPPER
import math
from pyx_ui import ui_verb_flash
from pyx_score import quick_score, fmt_detail

CAM_X = 0.0
CAM_Y = 0.2
CAM_Z = 13.5
FOV = 48.0
TAN_HALF_FOV = math.tan(math.radians(FOV * 0.5))

Y_TOP = 3.45
TOTAL_LEN = 5.70
N_SEGS = 10
N_NODES = N_SEGS + 1
SEG_LEN = TOTAL_LEN / N_SEGS
PIN_LEN = 0.68
PIN_R = 0.07
OUTER_HW = 0.42
LOCK_RY = -0.18
MAX_TIME = 90.0

GARMENTS = [
    {
        "name": "WINDBREAKER",
        "fabric": 0x1a7f91,
        "shade": 0x135d6b,
        "accent": 0xe85a47,
        "trim": 0xf2c14e,
        "metal": 0xf4cc5c,
        "shirt": 0x262936,
        "teeth": 14,
        "flare": 1.05,
        "stiff": 36.0,
        "damp": 6.5,
        "wind": 0.30,
        "slot_hw": 0.17,
        "max_ang": 0.28,
        "snag_dx": 1.05,
        "snag_dy": 1.65,
        "puffy": False,
        "hoodie": False,
    },
    {
        "name": "TIGHT HOODIE",
        "fabric": 0xb8283c,
        "shade": 0x871b2a,
        "accent": 0x2e323d,
        "trim": 0xe3e6ed,
        "metal": 0xd8dfe8,
        "shirt": 0x1f222b,
        "teeth": 18,
        "flare": 1.40,
        "stiff": 42.0,
        "damp": 5.8,
        "wind": 0.42,
        "slot_hw": 0.14,
        "max_ang": 0.22,
        "snag_dx": 0.88,
        "snag_dy": 1.40,
        "puffy": False,
        "hoodie": True,
    },
    {
        "name": "WINTER PARKA",
        "fabric": 0xd48a1c,
        "shade": 0xa66910,
        "accent": 0x1f2f52,
        "trim": 0xf0e6d2,
        "metal": 0xdbe2ec,
        "shirt": 0x232834,
        "teeth": 22,
        "flare": 1.20,
        "stiff": 24.0,
        "damp": 4.2,
        "wind": 0.65,
        "slot_hw": 0.115,
        "max_ang": 0.17,
        "snag_dx": 0.78,
        "snag_dy": 1.25,
        "puffy": True,
        "hoodie": False,
    },
]

class Obj:
    pass

g = Obj()
g.best = 0
g.state = "title"
g.submitted = False

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)

def lerp(a, b, f):
    return a + (b - a) * f

def hypot(a, b):
    return math.sqrt(a * a + b * b)

def wrap_angle(a):
    while a > math.pi:
        a -= 2.0 * math.pi
    while a < -math.pi:
        a += 2.0 * math.pi
    return a

def world_to_screen(wx, wy, wz=0.0):
    d = CAM_Z - wz
    if d < 0.1:
        d = 0.1
    hh = d * TAN_HALF_FOV
    hw = hh * (320.0 / 240.0)
    sx = 160.0 + ((wx - CAM_X) / hw) * 160.0
    sy = 120.0 - ((wy - CAM_Y) / hh) * 120.0
    return sx, sy

def screen_to_world(sx, sy, wz=0.0):
    d = CAM_Z - wz
    hh = d * TAN_HALF_FOV
    hw = hh * (320.0 / 240.0)
    wx = CAM_X + ((sx - 160.0) / 160.0) * hw
    wy = CAM_Y + ((120.0 - sy) / 120.0) * hh
    return wx, wy

def ctext(s, y, col, small=False):
    cw = 4 if small else 7
    x = int(160 - len(s) * cw * 0.5)
    text(s, x + 1, y + 1, 0x080a10, small=small)
    text(s, x, y, col, small=small)

def stext(s, x, y, col, small=False):
    text(s, x + 1, y + 1, 0x080a10, small=small)
    text(s, x, y, col, small=small)

def add_popup(msg, wx, wy, col=0xffffff):
    g.popups.append([msg, wx, wy, 0.95, col])

def spawn_sparks(wx, wy, col, count=8):
    for _ in range(count):
        ang = rnd(math.pi * 2.0)
        spd = 1.5 + rnd(3.5)
        g.sparks.append([wx, wy, math.cos(ang) * spd, math.sin(ang) * spd + 1.0, 0.35 + rnd(0.2), col])

def init_garment(idx):
    g.stage = idx
    cfg = GARMENTS[idx]
    flare = cfg["flare"]

    # Left & Right inner cloth chains: N_NODES (11) pivot points -> N_SEGS (10) articulated cloth panels
    g.l_pts = []
    g.l_vels = []
    g.r_pts = []
    g.r_vels = []
    for i in range(N_NODES):
        f = i / N_SEGS
        curve = f ** 1.15
        y = Y_TOP - i * SEG_LEN
        g.l_pts.append([-0.45 - flare * curve, y])
        g.l_vels.append([0.0, 0.0])
        g.r_pts.append([0.45 + flare * curve, y])
        g.r_vels.append([0.0, 0.0])

    g.pin_ang = 0.0
    g.pin_ang_v = 0.0
    g.pin_tilt = (0.0, -0.22, 0.28)[idx] if idx < 3 else 0.0
    g.box_ang = 0.10
    g.prev_l2vx = 0.0
    g.rmb_prev_x = 0.0

    g.phase = "thread"
    g.grab = None
    g.zip_prog = 0.0
    g.last_tooth = -1
    g.snagged = False
    g.unjam_pull = 0.0
    g.snag_wiggle = 0.0
    g.lock_flash = 0.0
    g.bounce_cd = 0.0
    g.was_outside = True
    g.stage_done_t = 0.0
    g.shake = 0.0
    g.drop_y = 6.5

def start_run():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "intro"
    g.intro_t = 1.05
    g.submitted = False
    g.score = 0
    g.over_t = 0.0
    g.total_time = 0.0
    g.bounces = 0
    g.snags = 0
    g.garments_done = 0
    g.popups = []
    g.sparks = []
    init_garment(0)

def compute_score(completed_all):
    if not completed_all:
        partial = (g.zip_prog * 0.08) if g.phase == "zip" else 0.0
        raw_norm = (g.garments_done * 0.16 + partial) - (g.bounces * 20 + g.snags * 35) / 6000.0
        return quick_score(clamp(raw_norm, 0.0, 0.49))
    time_frac = clamp((MAX_TIME - g.total_time) / MAX_TIME, 0.0, 1.0)
    raw_norm = 0.50 + 0.50 * time_frac - (g.bounces * 25 + g.snags * 40) / 6000.0
    return max(500, quick_score(raw_norm))

def end_run(completed_all):
    g.state = "over"
    g.over_t = t()
    g.completed_all = completed_all
    g.score = compute_score(completed_all)
    if g.score > g.best:
        g.best = g.score
    if not g.submitted:
        g.submitted = True
        detail = fmt_detail(f"{g.garments_done}/3 {g.total_time:.1f}S")
        challenge_submit(g.score, detail)

def _init():
    psx(1, 1)
    g.state = "title"
    g.verb_t = 0.0
    g.over_t = 0.0
    g.submitted = False
    g.total_time = 0.0
    g.bounces = 0
    g.snags = 0
    g.garments_done = 0
    g.completed_all = False
    g.popups = []
    g.sparks = []
    init_garment(0)
    g.drop_y = 0.0
    if challenge_mode():
        start_run()
        g.drop_y = 0.0
        g.state = "verb"
        g.verb_t = 0.0

def sample_chain(pts, f_from_bot):
    # f_from_bot=0 at bottom hem (pts[-1]), 1 at top collar (pts[0])
    pos = clamp(1.0 - f_from_bot, 0.0, 1.0) * N_SEGS
    idx = int(pos)
    if idx >= N_SEGS:
        return pts[N_SEGS][0], pts[N_SEGS][1]
    frac = pos - idx
    return lerp(pts[idx][0], pts[idx + 1][0], frac), lerp(pts[idx][1], pts[idx + 1][1], frac)

def step_cloth_side(pts, vels, side, cfg, sub_dt, grab_pos, is_grabbed, hold_strength=1.0):
    flare = cfg["flare"]
    stiff = cfg["stiff"]
    damp = cfg["damp"]
    wind = cfg["wind"]
    now = t()
    inv_dt = 1.0 / max(sub_dt, 0.0001)

    prev_x = [p[0] for p in pts]
    prev_y = [p[1] for p in pts]

    # Integrate forces on all non-pinned pivot points (1..N_NODES-1)
    for i in range(1, N_NODES):
        f = i / N_SEGS
        tx = pts[0][0] + side * flare * (f ** 1.15)
        breeze = (math.sin(now * 2.3 + i * 0.45 + side * 1.4) * wind * (0.35 + 0.95 * f)
                  + math.cos(now * 4.1 + i * 0.32) * wind * 0.35 * f)
        k_flare = stiff * lerp(0.55, 0.22, f)

        fx = (tx - pts[i][0]) * k_flare + breeze - vels[i][0] * damp
        fy = -17.5 - vels[i][1] * damp

        # Gentle bending smoothness so the 10-segment cloth drapes without kinking
        if i < N_NODES - 1:
            mx = (pts[i - 1][0] + pts[i + 1][0]) * 0.5
            my = (pts[i - 1][1] + pts[i + 1][1]) * 0.5
            bend_k = stiff * 0.45
            fx += (mx - pts[i][0]) * bend_k
            fy += (my - pts[i][1]) * bend_k

        # Responsive cursor spring on bottom hem (plus gentle assistive pull on neighbor)
        if is_grabbed and grab_pos is not None:
            if i == N_NODES - 1:
                fx += ((grab_pos[0] - pts[i][0]) * 135.0 - vels[i][0] * 5.2) * hold_strength
                fy += ((grab_pos[1] - pts[i][1]) * 135.0 - vels[i][1] * 5.2) * hold_strength
            elif i == N_NODES - 2:
                fx += ((grab_pos[0] - pts[i][0]) * 22.0 - vels[i][0] * 1.5) * hold_strength
                fy += ((grab_pos[1] + SEG_LEN - pts[i][1]) * 22.0 - vels[i][1] * 1.5) * hold_strength

        vels[i][0] = clamp(vels[i][0] + fx * sub_dt, -22.0, 22.0)
        vels[i][1] = clamp(vels[i][1] + fy * sub_dt, -22.0, 22.0)
        pts[i][0] += vels[i][0] * sub_dt
        pts[i][1] += vels[i][1] * sub_dt

    # PBD distance constraints (8 alternating passes for rock-solid 10-segment inextensibility)
    for it in range(8):
        if it % 2 == 0:
            rng = range(N_SEGS)
        else:
            rng = range(N_SEGS - 1, -1, -1)
        for i in rng:
            a = pts[i]
            b = pts[i + 1]
            dx = b[0] - a[0]
            dy = b[1] - a[1]
            dist = hypot(dx, dy)
            if dist > 0.0001:
                diff = (dist - SEG_LEN) / dist
                if i == 0:
                    b[0] -= dx * diff
                    b[1] -= dy * diff
                else:
                    wa = 0.5
                    wb = 0.5
                    if is_grabbed and i + 1 == N_NODES - 1:
                        wa = 0.62
                        wb = 0.38
                    a[0] += dx * diff * wa
                    a[1] += dy * diff * wa
                    b[0] -= dx * diff * wb
                    b[1] -= dy * diff * wb

    # Sync velocities with constrained positions (zero jitter, buttery damping)
    for i in range(1, N_NODES):
        vx_c = (pts[i][0] - prev_x[i]) * inv_dt
        vy_c = (pts[i][1] - prev_y[i]) * inv_dt
        vels[i][0] = clamp(lerp(vels[i][0], vx_c, 0.70), -22.0, 22.0)
        vels[i][1] = clamp(lerp(vels[i][1], vy_c, 0.70), -22.0, 22.0)

def update_pin_angle_input(d):
    tilt_in = 0.0
    if btn(0) or key("a") or key("left") or key("q"):
        tilt_in -= 1.0
    if btn(1) or key("d") or key("right") or key("e"):
        tilt_in += 1.0
    if tilt_in != 0.0:
        g.pin_tilt = clamp(g.pin_tilt + tilt_in * 2.2 * d, -1.05, 1.05)
    if mouse_btnp(1):
        g.rmb_prev_x = mouse_x()
    elif mouse_btn(1):
        rmb_dx = mouse_x() - g.rmb_prev_x
        g.rmb_prev_x = mouse_x()
        g.pin_tilt = clamp(g.pin_tilt + rmb_dx * 0.015, -1.05, 1.05)

def check_pin_slot_collision(cfg, sub_dt, l_bot, l_bot_v, r_bot, r_bot_v):
    bx, by = r_bot[0], r_bot[1]
    ca = math.cos(g.box_ang)
    sa = math.sin(g.box_ang)
    ux_x, ux_y = ca, sa
    uy_x, uy_y = -sa, ca

    tip_x = l_bot[0] + math.sin(g.pin_ang) * PIN_LEN
    tip_y = l_bot[1] - math.cos(g.pin_ang) * PIN_LEN
    dx = tip_x - bx
    dy = tip_y - by
    rx = dx * ux_x + dy * ux_y
    ry = dx * uy_x + dy * uy_y

    rvx = l_bot_v[0] - r_bot_v[0]
    rvy = l_bot_v[1] - r_bot_v[1]
    vrx = rvx * ux_x + rvy * ux_y
    vry = rvx * uy_x + rvy * uy_y

    rel_ang = wrap_angle(g.pin_ang - g.box_ang)
    slot_hw = cfg["slot_hw"]
    max_ang = cfg["max_ang"]

    if abs(rx) < (OUTER_HW + PIN_R) and (-0.40 < ry < 0.58):
        mouth_hw = (slot_hw + 0.045) if ry > 0.26 else slot_hw
        if abs(rx) <= mouth_hw and (not g.was_outside or ry > 0.24):
            if abs(rel_ang) > max_ang:
                push_dir = -1.0 if rel_ang > 0.0 else 1.0
                l_bot[0] += ux_x * push_dir * 0.11 + uy_x * 0.14
                l_bot[1] += ux_y * push_dir * 0.11 + uy_y * 0.14
                l_bot_v[0] = ux_x * push_dir * 2.1 + uy_x * 1.6
                l_bot_v[1] = ux_y * push_dir * 2.1 + uy_y * 1.6
                r_bot_v[0] -= ux_x * push_dir * 0.6
                r_bot_v[1] -= ux_y * push_dir * 0.6
                g.was_outside = True
                if g.bounce_cd <= 0.0:
                    g.bounce_cd = 0.28
                    g.bounces += 1
                    g.shake = 0.10
                    sfx("clink")
                    spawn_sparks(tip_x, tip_y, 0xffe066, 6)
                    add_popup("ANGLE IT! (A/D)", tip_x, tip_y + 0.4, 0xffaa44)
            elif g.was_outside and (abs(vrx) > 3.2 or vry < -7.5):
                push_dir = -1.0 if rx < 0.0 else 1.0
                l_bot[0] += ux_x * push_dir * 0.08 + uy_x * 0.14
                l_bot[1] += ux_y * push_dir * 0.08 + uy_y * 0.14
                l_bot_v[0] = ux_x * push_dir * 1.9 + uy_x * 1.8
                l_bot_v[1] = ux_y * push_dir * 1.9 + uy_y * 1.8
                r_bot_v[0] -= ux_x * push_dir * 0.7
                r_bot_v[1] -= ux_y * push_dir * 0.7
                g.was_outside = True
                if g.bounce_cd <= 0.0:
                    g.bounce_cd = 0.28
                    g.bounces += 1
                    g.shake = 0.10
                    sfx("clink")
                    spawn_sparks(tip_x, tip_y, 0xffe066, 6)
                    msg = "TOO FAST!" if vry < -7.5 else "SLIPPED!"
                    add_popup(msg, tip_x, tip_y + 0.4, 0xffaa44)
            else:
                # Gentle wall guidance only when brushing slot edges (no auto-suction)
                l_bot_v[0] -= ux_x * vrx * 0.28
                l_bot_v[1] -= ux_y * vrx * 0.28
                if abs(rx) > slot_hw * 0.65:
                    l_bot[0] -= ux_x * rx * 0.08
                    l_bot[1] -= ux_y * rx * 0.08
                g.pin_ang_v -= rel_ang * 8.0 * sub_dt

                if ry <= LOCK_RY:
                    g.phase = "zip"
                    g.grab = None
                    g.zip_prog = 0.0
                    g.last_tooth = -1
                    g.snagged = False
                    g.unjam_pull = 0.0
                    g.lock_flash = 0.55
                    g.shake = 0.18
                    mid_x = (l_bot[0] + r_bot[0]) * 0.5
                    mid_y = (l_bot[1] + r_bot[1]) * 0.5
                    l_bot[0] = mid_x - 0.10
                    r_bot[0] = mid_x + 0.10
                    l_bot[1] = mid_y
                    r_bot[1] = mid_y
                    l_bot_v[0] = 0.0
                    l_bot_v[1] = 0.0
                    r_bot_v[0] = 0.0
                    r_bot_v[1] = 0.0
                    sfx("lock")
                    spawn_sparks(mid_x, mid_y, 0x7df9ff, 14)
                    add_popup("CLICK! LOCKED!", mid_x, mid_y + 0.65, 0x6effa0)
                    return True
                g.was_outside = False
        else:
            pen_l = rx + (OUTER_HW + PIN_R)
            pen_r = (OUTER_HW + PIN_R) - rx
            pen_t = 0.58 - ry
            pen_b = ry + 0.40
            min_p = min(pen_l, pen_r, pen_t, pen_b)
            nx_l, ny_l = 0.0, 0.0
            if min_p == pen_l:
                nx_l = -1.0
            elif min_p == pen_r:
                nx_l = 1.0
            elif min_p == pen_t:
                ny_l = 1.0
            else:
                ny_l = -1.0
            nx = nx_l * ux_x + ny_l * uy_x
            ny = nx_l * ux_y + ny_l * uy_y
            l_bot[0] += nx * (min_p + 0.03)
            l_bot[1] += ny * (min_p + 0.03)
            vn = rvx * nx + rvy * ny
            if vn < 0.0:
                imp = -0.68 * vn + 0.70
                l_bot_v[0] += nx * imp
                l_bot_v[1] += ny * imp
                r_bot_v[0] -= nx * imp * 0.42
                r_bot_v[1] -= ny * imp * 0.42
            if g.bounce_cd <= 0.0:
                g.bounce_cd = 0.28
                g.bounces += 1
                g.shake = 0.08
                sfx("clink")
                spawn_sparks(tip_x, tip_y, 0xffe066, 6)
                add_popup("CLINK!", tip_x, tip_y + 0.35, 0xffd166)
            g.was_outside = True
    else:
        g.was_outside = abs(rx) > (slot_hw + 0.04) or ry > 0.58
    return False

def step_thread_physics(d, mx_w, my_w):
    cfg = GARMENTS[g.stage]
    n_sub = 6
    sub_dt = d / n_sub
    if g.bounce_cd > 0.0:
        g.bounce_cd = max(0.0, g.bounce_cd - d)

    l_bot = g.l_pts[-1]
    l_bot_v = g.l_vels[-1]
    r_bot = g.r_pts[-1]
    r_bot_v = g.r_vels[-1]

    if mouse_btnp(0):
        tab_x = l_bot[0] - 0.25
        tab_y = l_bot[1] - 0.15
        l_near = g.l_pts[-2]
        if (hypot(mx_w - tab_x, my_w - tab_y) < 1.45
                or hypot(mx_w - l_bot[0], my_w - l_bot[1]) < 1.35
                or hypot(mx_w - l_near[0], my_w - l_near[1]) < 1.10):
            g.grab = "pin"
    if not mouse_btn(0):
        g.grab = None

    grab_pos = (mx_w + 0.15, my_w + 0.20) if g.grab == "pin" else None
    update_pin_angle_input(d)

    pin_near_box = (g.grab == "pin") and (hypot(l_bot[0] - r_bot[0], l_bot[1] - r_bot[1]) < 2.6)
    r_hold_pos = (r_bot[0] * 0.96 + 0.55 * 0.04, Y_TOP - TOTAL_LEN + 0.20) if pin_near_box else None

    for _ in range(n_sub):
        prev_vx = l_bot_v[0]
        step_cloth_side(g.l_pts, g.l_vels, -1.0, cfg, sub_dt, grab_pos, g.grab == "pin")
        step_cloth_side(g.r_pts, g.r_vels, 1.0, cfg, sub_dt, r_hold_pos, pin_near_box, hold_strength=0.22)

        g.box_ang = clamp(math.atan2(r_bot[0] - g.r_pts[-3][0], -(r_bot[1] - g.r_pts[-3][1])) * 0.65, -0.45, 0.45)

        flap_ang = clamp(math.atan2(l_bot[0] - g.l_pts[-3][0], -(l_bot[1] - g.l_pts[-3][1])), -0.85, 0.85)
        target_ang = clamp(g.pin_tilt + flap_ang * 0.42, -1.15, 1.15)
        ax = (l_bot_v[0] - prev_vx) / max(sub_dt, 0.0001)
        torque = (target_ang - g.pin_ang) * 56.0 - ax * 0.020 - g.pin_ang_v * 7.5
        g.pin_ang_v = clamp(g.pin_ang_v + torque * sub_dt, -10.0, 10.0)
        g.pin_ang = clamp(g.pin_ang + g.pin_ang_v * sub_dt, -1.15, 1.15)

        if check_pin_slot_collision(cfg, sub_dt, l_bot, l_bot_v, r_bot, r_bot_v):
            return

def step_zip_physics(d, mx_w, my_w):
    cfg = GARMENTS[g.stage]
    now = t()
    if g.lock_flash > 0.0:
        g.lock_flash = max(0.0, g.lock_flash - d)

    # All 11 pivot points smoothly zip shut below the slider and flare open above it!
    seam_sway = math.sin(now * 2.0) * cfg["wind"] * 0.22
    bot_x = lerp(g.l_pts[-1][0] + g.r_pts[-1][0], seam_sway * 2.0, 0.04) * 0.5
    bot_y = Y_TOP - TOTAL_LEN + 0.15
    blend = min(1.0, d * 11.0)

    for i in range(1, N_NODES):
        f_from_bot = (N_SEGS - i) / N_SEGS  # 0 at bottom hem, 1 at collar
        ty = lerp(bot_y, Y_TOP, f_from_bot)
        center_x = lerp(bot_x, seam_sway * 0.25, f_from_bot)
        if f_from_bot <= g.zip_prog + 0.02:
            # Zipped shut along center seam
            half_gap = 0.11
        else:
            # Open curved V-flare above the zipper slider
            above = (f_from_bot - g.zip_prog) / max(0.18, 1.0 - g.zip_prog)
            # Peak flare mid-way above slider, narrowing slightly back to collar width
            collar_taper = 1.0 - 0.55 * (f_from_bot ** 2.2)
            half_gap = 0.12 + cfg["flare"] * 0.58 * (above ** 0.78) * collar_taper
        sway_i = math.sin(now * 2.2 + i * 0.35) * cfg["wind"] * 0.12 * (1.0 - f_from_bot)
        g.l_pts[i][0] = lerp(g.l_pts[i][0], center_x - half_gap + sway_i, blend)
        g.r_pts[i][0] = lerp(g.r_pts[i][0], center_x + half_gap + sway_i, blend)
        g.l_pts[i][1] = lerp(g.l_pts[i][1], ty, blend)
        g.r_pts[i][1] = lerp(g.r_pts[i][1], ty, blend)

    # Current slider position along seam
    sx_pos = lerp(bot_x, seam_sway * 0.25, g.zip_prog)
    sy_pos = lerp(bot_y + 0.15, Y_TOP - 0.15, g.zip_prog)
    tab_y = sy_pos - 0.38

    if mouse_btnp(0):
        if hypot(mx_w - sx_pos, my_w - tab_y) < 1.35 or hypot(mx_w - sx_pos, my_w - sy_pos) < 1.25:
            g.grab = "pull"
    if not mouse_btn(0):
        g.grab = None

    if g.grab == "pull":
        dx = mx_w - sx_pos
        dy = my_w - tab_y
        if not g.snagged:
            if dy > 0.06:
                if g.zip_prog > 0.07 and (abs(dx) > cfg["snag_dx"] or dy > cfg["snag_dy"]):
                    g.snagged = True
                    g.unjam_pull = 0.0
                    g.snags += 1
                    g.shake = 0.16
                    sfx("snag")
                    spawn_sparks(sx_pos, sy_pos, 0xff5964, 9)
                    add_popup("SNAG! PULL DOWN!", sx_pos, sy_pos + 0.45, 0xff5964)
                else:
                    rate = clamp(dy * 0.42, 0.0, 0.58)
                    g.zip_prog = clamp(g.zip_prog + rate * d, 0.0, 1.0)
            elif dy < -0.12:
                # Allow gentle backing down
                g.zip_prog = clamp(g.zip_prog + dy * 0.15 * d, 0.0, 1.0)
        else:
            g.snag_wiggle += d * 28.0
            if dy < -0.10:
                pull_amt = clamp(-dy * 0.25 * d, 0.0, 0.2 * d)
                g.unjam_pull += pull_amt
                g.zip_prog = clamp(g.zip_prog - pull_amt * 0.45, 0.02, 1.0)
                if g.unjam_pull >= 0.032:
                    g.snagged = False
                    g.unjam_pull = 0.0
                    sfx("clink")
                    add_popup("UNJAMMED!", sx_pos, sy_pos + 0.45, 0x6effa0)
    else:
        if g.snagged:
            g.snag_wiggle += d * 10.0

    # Tooth tick SFX
    tooth_idx = int(g.zip_prog * cfg["teeth"])
    if tooth_idx > g.last_tooth:
        g.last_tooth = tooth_idx
        if tooth_idx > 0 and g.zip_prog < 0.99:
            sfx("zip")
            spawn_sparks(sx_pos, sy_pos, cfg["metal"], 2)

    # Completion check
    if g.zip_prog >= 0.995:
        g.zip_prog = 1.0
        g.grab = None
        g.garments_done += 1
        sfx("win")
        spawn_sparks(sx_pos, Y_TOP - 0.1, 0xffe066, 18)
        add_popup("ZIPPED!", 0.0, 1.2, 0x6effa0)
        g.phase = "done"
        g.stage_done_t = 1.15

def _update():
    d = min(dt(), 0.05)

    # Update popups & sparks in all states
    new_pops = []
    for p in g.popups:
        p[2] += d * 0.75
        p[3] -= d
        if p[3] > 0.0:
            new_pops.append(p)
    g.popups = new_pops

    new_sparks = []
    for sp in g.sparks:
        sp[0] += sp[2] * d
        sp[1] += sp[3] * d
        sp[3] -= 9.0 * d
        sp[4] -= d
        if sp[4] > 0.0:
            new_sparks.append(sp)
    g.sparks = new_sparks

    if g.shake > 0.0:
        g.shake = max(0.0, g.shake - d)

    if g.state == "title":
        # Idle breeze animation on Windbreaker
        cfg = GARMENTS[0]
        step_cloth_side(g.l_pts, g.l_vels, -1.0, cfg, d * 0.5, None, False)
        step_cloth_side(g.r_pts, g.r_vels, 1.0, cfg, d * 0.5, None, False)
        step_cloth_side(g.l_pts, g.l_vels, -1.0, cfg, d * 0.5, None, False)
        step_cloth_side(g.r_pts, g.r_vels, 1.0, cfg, d * 0.5, None, False)
        g.pin_ang = math.sin(t() * 2.2) * 0.16
        g.box_ang = math.sin(t() * 1.9 + 1.0) * 0.10
        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            start_run()
        return

    if g.state == "verb":
        g.verb_t += d
        cfg = GARMENTS[0]
        step_cloth_side(g.l_pts, g.l_vels, -1.0, cfg, d * 0.5, None, False)
        step_cloth_side(g.r_pts, g.r_vels, 1.0, cfg, d * 0.5, None, False)
        if g.verb_t >= 0.9:
            g.state = "play"
        return

    if g.state == "over":
        if not challenge_mode() and (t() - g.over_t) > 0.55:
            if btnp(4) or keyp("r") or keyp("space") or keyp("enter") or mouse_btnp(0):
                start_run()
        return

    if not challenge_mode() and keyp("r"):
        start_run()
        return

    if g.state == "intro":
        g.intro_t -= d
        g.drop_y = max(0.0, lerp(g.drop_y, 0.0, min(1.0, d * 7.5)))
        if g.intro_t <= 0.0:
            g.drop_y = 0.0
            g.state = "play"
        return

    # State == "play"
    g.total_time += d
    if g.total_time >= MAX_TIME:
        g.total_time = MAX_TIME
        sfx("snag")
        end_run(False)
        return

    mx_w, my_w = screen_to_world(mouse_x(), mouse_y(), 0.2)

    if g.phase == "thread":
        step_thread_physics(d, mx_w, my_w)
    elif g.phase == "zip":
        step_zip_physics(d, mx_w, my_w)
    elif g.phase == "done":
        g.stage_done_t -= d
        if g.stage_done_t <= 0.0:
            if g.stage + 1 < len(GARMENTS):
                init_garment(g.stage + 1)
                g.state = "intro"
                g.intro_t = 0.95
            else:
                end_run(True)

def draw_garment_3d():
    cfg = GARMENTS[g.stage]
    dy_off = g.drop_y

    # Coat hanger bar & hook at top
    tube(-3.8, 4.15 + dy_off, -0.35, 3.8, 4.15 + dy_off, -0.35, 0.10, 0x8d5b34)
    tube(-3.8, 4.15 + dy_off, -0.35, 0.0, 4.85 + dy_off, -0.35, 0.10, 0x8d5b34)
    tube(3.8, 4.15 + dy_off, -0.35, 0.0, 4.85 + dy_off, -0.35, 0.10, 0x8d5b34)
    cyl(0.0, 4.85 + dy_off, -0.35, 0.07, 0.65, 0xc8d0dc)

    # Undershirt behind the jacket
    cube(0.0, 0.55 + dy_off, -0.55, 5.2, 5.8, 0.25, cfg["shirt"])
    # Subtle shirt collar
    cube(0.0, 3.35 + dy_off, -0.45, 2.2, 0.45, 0.28, 0x3b4054)

    # Draw Left & Right garment halves (10 articulated rectangular cloth segments per side!)
    sides = [
        (-1.0, g.l_pts),
        (1.0, g.r_pts),
    ]
    for side, pts in sides:
        # Outer sleeve / shoulder drape
        sh_x = side * 3.55
        sh_y = 3.25 + dy_off
        cube(sh_x, sh_y - 1.5, -0.15, 1.25, 4.5, 0.55, cfg["shade"], rz=math.degrees(side * 0.10))
        cube(sh_x - side * 0.22, sh_y - 3.65, -0.15, 1.15, 0.40, 0.58, cfg["accent"], rz=math.degrees(side * 0.10))

        # Continuous seamless jacket half: 24 overlapping horizontal cloth bands
        # bridging smoothly from the fixed outer sleeve seam to the live inner zipper edge
        n_bands = 24
        band_h = (TOTAL_LEN / n_bands) + 0.09
        for k in range(n_bands):
            f_top = (k + 0.5) / n_bands  # 0 at collar, 1 at bottom hem
            ix, iy = sample_chain(pts, 1.0 - f_top)
            outer_x = side * lerp(3.22, 2.95, f_top)
            if side < 0.0:
                x0 = min(outer_x, ix - 0.35)
                x1 = ix
            else:
                x0 = ix
                x1 = max(outer_x, ix + 0.35)
            bw = max(0.35, x1 - x0)
            cx = (x0 + x1) * 0.5
            cy = iy + dy_off
            pz = 0.0 + (k % 2) * 0.004
            cube(cx, cy, pz, bw, band_h, 0.42, cfg["fabric"])

            if cfg["puffy"]:
                # Parka quilted puffy baffles (every 3 bands has a subtle stitched seam)
                if k % 3 != 2:
                    cube(cx, cy, 0.21, max(0.25, bw - 0.16), band_h * 0.85, 0.22, cfg["fabric"])
                else:
                    cube(cx, cy, 0.18, max(0.25, bw - 0.10), band_h * 0.45, 0.16, cfg["shade"])
            elif cfg["hoodie"]:
                # Hoodie kangaroo pocket on lower torso
                if 14 <= k <= 20:
                    pw = max(0.25, bw * 0.62)
                    pcx = ix + side * (pw * 0.5 + 0.14)
                    cube(pcx, cy, 0.24, pw, band_h, 0.14, cfg["accent"])
                # Ribbed waistband on bottom
                if k >= 21:
                    cube(cx, cy, 0.06, bw + 0.04, band_h, 0.46, cfg["accent"])
            else:
                # Windbreaker retro chest stripes
                if 5 <= k <= 8:
                    cube(cx, cy, 0.23, bw, band_h, 0.10, cfg["accent"])
                elif k == 9:
                    cube(cx, cy, 0.23, bw, band_h * 0.65, 0.10, cfg["trim"])

        # Smooth zipper fabric tape along the live inner edge
        for i in range(N_SEGS):
            pa = pts[i]
            pb = pts[i + 1]
            tube(pa[0], pa[1] + dy_off, 0.22, pb[0], pb[1] + dy_off, 0.22, 0.085, 0x161922)

        # Collar / top trim details anchored at pts[0]
        p0 = pts[0]
        if cfg["puffy"]:
            cube(p0[0] + side * 1.05, p0[1] + 0.32 + dy_off, 0.18, 2.05, 0.56, 0.55, cfg["trim"], rz=math.degrees(side * 0.12))
        elif cfg["hoodie"]:
            tube(p0[0] + side * 0.45, p0[1] + 0.1 + dy_off, 0.32,
                 p0[0] + side * 0.55, p0[1] - 1.35 + dy_off, 0.34, 0.045, cfg["trim"])
        else:
            cube(p0[0] + side * 0.95, p0[1] + 0.28 + dy_off, 0.16, 1.9, 0.48, 0.46, cfg["accent"], rz=math.degrees(side * 0.10))

    # Metallic zipper teeth along both 10-segment edges
    n_teeth = cfg["teeth"]
    for i in range(n_teeth):
        f = (i + 0.5) / n_teeth
        # f=0 at bottom (pts[-1]), f=1 at top (pts[0])
        is_zipped = (g.phase in ("zip", "done")) and (f <= g.zip_prog)
        for side, pts in sides:
            tx, ty = sample_chain(pts, f)
            ty += dy_off
            inward = -side * (0.04 if is_zipped else 0.10)
            y_jit = (0.04 if side < 0 else -0.04) if is_zipped else 0.0
            cube(tx + inward, ty + y_jit, 0.26, 0.16, 0.12, 0.12, cfg["metal"])

    # Phase 1 vs Phase 2 zipper hardware
    l_bot = g.l_pts[-1]
    r_bot = g.r_pts[-1]
    l_top = g.l_pts[0]
    r_top = g.r_pts[0]
    if g.phase == "thread":
        # Left Insertion Pin at bottom hem
        lx, ly = l_bot[0], l_bot[1] + dy_off
        tip_x = lx + math.sin(g.pin_ang) * PIN_LEN
        tip_y = ly - math.cos(g.pin_ang) * PIN_LEN

        # Grab tab on left hem
        tab_col = 0x7df9ff if g.grab == "pin" else cfg["accent"]
        cube(lx - 0.34, ly - 0.08, 0.26, 0.42, 0.34, 0.16, tab_col)
        # Insertion pin collar + stiff tongue
        cube(lx, ly, 0.28, 0.18, 0.22, 0.16, cfg["metal"], rz=math.degrees(g.pin_ang))
        tube(lx, ly, 0.28, tip_x, tip_y, 0.28, 0.075, cfg["metal"])
        sphere(tip_x, tip_y, 0.28, 0.07, 0xffffff)

        # Right Retainer Box + Slider at bottom hem
        rx, ry = r_bot[0], r_bot[1] + dy_off
        ca = math.cos(g.box_ang)
        sa = math.sin(g.box_ang)
        ux_x, ux_y = ca, sa
        uy_x, uy_y = -sa, ca

        # Retainer box bottom stop & side walls (matching the wider forgiving slot)
        box_col = 0xb8c2d0
        wall_col = cfg["metal"]
        bdeg = math.degrees(g.box_ang)
        wall_off = cfg["slot_hw"] + 0.09
        # Bottom base of box
        cube(rx - uy_x * 0.28, ry - uy_y * 0.28, 0.26, wall_off * 2.0 + 0.20, 0.18, 0.24, box_col, rz=bdeg)
        # Left wall of retainer/slider
        cube(rx - ux_x * wall_off + uy_x * 0.12, ry - ux_y * wall_off + uy_y * 0.12, 0.28, 0.15, 0.72, 0.26, wall_col, rz=bdeg)
        # Right wall of retainer/slider
        cube(rx + ux_x * wall_off + uy_x * 0.12, ry + ux_y * wall_off + uy_y * 0.12, 0.28, 0.15, 0.72, 0.26, wall_col, rz=bdeg)
        # Dark slot interior
        cube(rx + uy_x * 0.10, ry + uy_y * 0.10, 0.20, cfg["slot_hw"] * 1.9, 0.62, 0.12, 0x0a0d14, rz=bdeg)
        # Slider pull tab hanging from right box
        cube(rx + ux_x * 0.05 - uy_x * 0.56, ry + ux_y * 0.05 - uy_y * 0.56, 0.34, 0.20, 0.44, 0.10, cfg["metal"], rz=bdeg)
    else:
        # Phase 2 / Done: Slider & Pull Tab traveling up seam
        bot_x = (l_bot[0] + r_bot[0]) * 0.5
        bot_y = (l_bot[1] + r_bot[1]) * 0.5 + dy_off
        top_x = (l_top[0] + r_top[0]) * 0.5
        top_y = (l_top[1] + r_top[1]) * 0.5 + dy_off

        # Locked retainer box at bottom
        cube(bot_x, bot_y - 0.10, 0.30, 0.56, 0.44, 0.26, cfg["metal"])

        sx_pos = lerp(bot_x, top_x, g.zip_prog)
        sy_pos = lerp(bot_y + 0.15, top_y - 0.15, g.zip_prog)
        wob = math.sin(g.snag_wiggle) * 0.24 if g.snagged else 0.0
        slider_col = 0xff5964 if g.snagged else cfg["metal"]
        tab_col = 0xff858d if g.snagged else (0x7df9ff if g.grab == "pull" else cfg["metal"])

        # Slider body
        cube(sx_pos, sy_pos, 0.34, 0.48, 0.48, 0.28, slider_col, rz=math.degrees(wob))
        # Pull tab hanging below slider
        cube(sx_pos + math.sin(wob) * 0.15, sy_pos - 0.42, 0.38, 0.22, 0.48, 0.10, tab_col, rz=math.degrees(wob * 1.4))
        cube(sx_pos + math.sin(wob) * 0.15, sy_pos - 0.46, 0.41, 0.10, 0.22, 0.06, 0x161922, rz=math.degrees(wob * 1.4))

    # 3D metallic sparks
    for sp in g.sparks:
        sphere(sp[0], sp[1] + dy_off, 0.45, 0.06, sp[5])

def draw_guides_2d():
    if g.state != "play":
        return
    cfg = GARMENTS[g.stage]

    l_bot = g.l_pts[-1]
    r_bot = g.r_pts[-1]
    l_top = g.l_pts[0]
    r_top = g.r_pts[0]

    if g.phase == "thread":
        # Highlight left grab tab
        tab_sx, tab_sy = world_to_screen(l_bot[0] - 0.34, l_bot[1] - 0.08, 0.26)
        pulse = 1.0 + 0.25 * math.sin(t() * 6.0)
        if g.grab != "pin":
            r = int(11 * pulse)
            x0, y0 = int(tab_sx - r), int(tab_sy - r)
            rect(x0, y0, r * 2, 1, 0x7df9ff)
            rect(x0, y0 + r * 2, r * 2, 1, 0x7df9ff)
            rect(x0, y0, 1, r * 2, 0x7df9ff)
            rect(x0 + r * 2, y0, 1, r * 2, 0x7df9ff)
            stext("DRAG", int(tab_sx - 10), int(tab_sy - r - 10), 0x7df9ff, small=True)

        # Subtle slot alignment guide above retainer box
        ca = math.cos(g.box_ang)
        sa = math.sin(g.box_ang)
        uy_x, uy_y = -sa, ca
        slot_top_x = r_bot[0] + uy_x * 0.55
        slot_top_y = r_bot[1] + uy_y * 0.55
        guide_x = r_bot[0] + uy_x * 1.35
        guide_y = r_bot[1] + uy_y * 1.35

        tip_x = l_bot[0] + math.sin(g.pin_ang) * PIN_LEN
        tip_y = l_bot[1] - math.cos(g.pin_ang) * PIN_LEN
        near = hypot(tip_x - slot_top_x, tip_y - slot_top_y) < 2.2
        aligned = abs(wrap_angle(g.pin_ang - g.box_ang)) <= cfg["max_ang"]
        gcol = (0x6effa0 if aligned else 0xff6b5a) if near else 0xffe066

        for k in range(4):
            f = (k + 0.5) / 4.0
            px, py = world_to_screen(lerp(slot_top_x, guide_x, f), lerp(slot_top_y, guide_y, f), 0.28)
            rect(int(px) - 1, int(py) - 1, 2, 2, gcol)
        stext("SLOT", int(world_to_screen(guide_x, guide_y, 0.28)[0]) - 8,
              int(world_to_screen(guide_x, guide_y, 0.28)[1]) - 9, gcol, small=True)

    elif g.phase == "zip":
        bot_x = (l_bot[0] + r_bot[0]) * 0.5
        bot_y = (l_bot[1] + r_bot[1]) * 0.5
        top_x = (l_top[0] + r_top[0]) * 0.5
        top_y = (l_top[1] + r_top[1]) * 0.5
        sx_pos = lerp(bot_x, top_x, g.zip_prog)
        sy_pos = lerp(bot_y + 0.15, top_y - 0.15, g.zip_prog)
        tab_sx, tab_sy = world_to_screen(sx_pos, sy_pos - 0.42, 0.38)

        if g.snagged:
            rect(int(tab_sx - 14), int(tab_sy - 14), 28, 28, 0x44ff3344)
            stext("PULL DOWN!", int(tab_sx + 16), int(tab_sy - 4), 0xff5964, small=True)
        elif g.grab != "pull":
            r = 10 + int(2 * math.sin(t() * 6.0))
            x0, y0 = int(tab_sx - r), int(tab_sy - r)
            rect(x0, y0, r * 2, 1, 0x6effa0)
            rect(x0, y0 + r * 2, r * 2, 1, 0x6effa0)
            rect(x0, y0, 1, r * 2, 0x6effa0)
            rect(x0 + r * 2, y0, 1, r * 2, 0x6effa0)
            stext("PULL UP", int(tab_sx + 14), int(tab_sy - 4), 0x6effa0, small=True)

def draw_popups_2d():
    for p in g.popups:
        sx, sy = world_to_screen(p[1], p[2], 0.4)
        stext(p[0], int(sx - len(p[0]) * 2.0), int(sy), p[4], small=True)

def draw_hud():
    cfg = GARMENTS[g.stage]
    # Top translucent bar
    rect(0, 0, 320, 22, 0xb80b0e16)
    rect(0, 22, 320, 1, 0x304058)

    stext(f"{g.stage + 1}/3 {cfg['name']}", 6, 4, 0xffe066, small=True)
    rem = max(0.0, MAX_TIME - g.total_time)
    t_col = 0xff5964 if rem < 15.0 else 0xe6edf7
    stext(f"TIME {rem:4.1f}s", 252, 4, t_col, small=True)

    # Center phase / progress
    if g.phase == "thread":
        stext("PHASE 1: THREAD PIN", 110, 4, 0x7df9ff, small=True)
    elif g.phase == "zip":
        if g.snagged:
            stext("SNAGGED! PULL DOWN!", 108, 4, 0xff5964, small=True)
        else:
            pct = int(g.zip_prog * 100)
            stext(f"PHASE 2: ZIP UP {pct}%", 112, 4, 0x6effa0, small=True)
    else:
        stext("ZIPPED! 100%", 128, 4, 0x6effa0, small=True)

    # Second mini stats line
    stext(f"CLINK:{g.bounces}  SNAG:{g.snags}", 6, 13, 0x9aa8be, small=True)
    if g.best > 0:
        stext(f"BEST:{g.best}", 252, 13, 0x9aa8be, small=True)

    # Bottom control hint bar
    rect(0, 225, 320, 15, 0xb80b0e16)
    rect(0, 224, 320, 1, 0x304058)
    if g.phase == "thread":
        ctext("LMB: DRAG PIN   A/D OR Q/E/RMB: ANGLE PIN   R: RESTART", 229, 0xc7d4e8, small=True)
    elif g.phase == "zip":
        ctext("LMB DRAG PULL UP STRAIGHT (PULL DOWN IF SNAGGED) | R:RESTART", 229, 0xc7d4e8, small=True)
    else:
        ctext("GARMENT COMPLETE!", 229, 0x6effa0, small=True)

def _draw():
    cls(0x161a26)
    shx = (rnd(2.0) - 1.0) * g.shake if g.shake > 0.0 else 0.0
    shy = (rnd(2.0) - 1.0) * g.shake if g.shake > 0.0 else 0.0
    cam(CAM_X + shx, CAM_Y + shy, CAM_Z, CAM_X, CAM_Y, 0.0, FOV)
    light(0.35, 0.65, 1.0, 0.45)

    # Subtle closet wall panel behind garment
    cube(0.0, 0.2, -3.5, 24.0, 18.0, 0.2, 0x1a2030)
    draw_garment_3d()

    if g.state == "title":
        rect(24, 24, 272, 62, 0xc80b0e16)
        rect(24, 24, 272, 1, 0xf2c14e)
        rect(24, 85, 272, 1, 0xf2c14e)
        ctext("ZIPPER", 32, 0xf2c14e)
        ctext("THREAD THE PIN. DON'T SNAG.", 50, 0xd8e2f0, small=True)
        ctext("3 GARMENTS: WINDBREAKER -> HOODIE -> PARKA", 64, 0x8ea4c4, small=True)

        rect(48, 188, 224, 36, 0xc80b0e16)
        if int(t() * 2.5) % 2 == 0:
            ctext("CLICK OR PRESS SPACE TO START", 196, 0x6effa0, small=True)
        else:
            ctext("CLICK OR PRESS SPACE TO START", 196, 0xffffff, small=True)
        if g.best > 0:
            ctext(f"HIGH SCORE: {g.best}", 210, 0xffe066, small=True)
        else:
            ctext("CONTROLS: LEFT CLICK & DRAG", 210, 0x9aa8be, small=True)
        return

    if g.state == "verb":
        ui_verb_flash("ZIP IT!", "THREAD PIN & ZIP UP WITHOUT SNAGGING", g.verb_t / 0.9)
        return

    if g.state == "intro":
        cfg = GARMENTS[g.stage]
        rect(36, 94, 248, 46, 0xd80b0e16)
        rect(36, 94, 248, 1, cfg["metal"])
        rect(36, 139, 248, 1, cfg["metal"])
        ctext(f"GARMENT {g.stage + 1} OF 3", 103, 0x7df9ff, small=True)
        ctext(cfg["name"], 116, 0xffe066)
        return

    if g.state == "play":
        draw_guides_2d()
        draw_popups_2d()
        draw_hud()
        # Custom crisp mouse cursor dot
        mx, my = int(mouse_x()), int(mouse_y())
        ccol = 0x7df9ff if mouse_btn(0) else 0xffffff
        rect(mx - 2, my - 2, 4, 4, ccol)
        return

    if g.state == "over":
        rect(28, 36, 264, 166, 0xe00b0e16)
        rect(28, 36, 264, 1, 0xf2c14e)
        rect(28, 201, 264, 1, 0xf2c14e)
        if g.completed_all:
            ctext("ALL ZIPPED UP!", 48, 0x6effa0)
        else:
            ctext("TIME UP!", 48, 0xff5964)
        ctext(f"SCORE: {g.score}", 74, 0xffe066)
        ctext(f"BEST:  {g.best}", 92, 0xd8e2f0, small=True)
        ctext(f"GARMENTS: {g.garments_done}/3   TIME: {g.total_time:.1f}s", 114, 0x9aa8be, small=True)
        ctext(f"BOUNCES: {g.bounces}   SNAGS: {g.snags}", 130, 0x9aa8be, small=True)
        if not challenge_mode():
            ctext("CLICK, SPACE, OR R TO PLAY AGAIN", 168, 0x7df9ff, small=True)
