# AIRPLANE
import math
from pyx_ui import ui_verb_flash
from pyx_score import quick_score, fmt_detail

class Obj:
    pass

g = Obj()
g.best = 0

ZONES = ("torso", "larm", "rarm", "legs")
ZONE_LABELS = {
    "torso": "TORSO",
    "larm": "L-ARM",
    "rarm": "R-ARM",
    "legs": "LEGS",
}

# Hero passenger sits in row 0, aisle-right seat (x = 0.14, z = 0.0)
SEAT_X = 0.14
SEAT_Z = 0.0
AISLE_X = -0.84

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)

def lerp(a, b, t_val):
    return a + (b - a) * t_val

def hypot(a, b):
    return math.sqrt(a * a + b * b)

def hypot3(a, b, c):
    return math.sqrt(a * a + b * b + c * c)

def v_add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])

def v_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])

def v_scale(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)

def v_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

def v_cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )

def v_norm(a):
    l = hypot3(a[0], a[1], a[2])
    if l < 1e-6:
        return (0.0, 0.0, -1.0)
    return (a[0] / l, a[1] / l, a[2] / l)

def ctext(s, y, col, small=False):
    cw = 4 if small else 7
    x = int(160 - len(s) * cw * 0.5)
    text(s, x + 1, y + 1, 0x060912, small=small)
    text(s, x, y, col, small=small)

def btext(s, x, y, col, small=False):
    text(s, x + 1, y + 1, 0x060912, small=small)
    text(s, x, y, col, small=small)

# --- Live 3D Camera Basis & Raycasting ---
def get_camera_state(now):
    # Subtle flight sway + turbulence + surge jolt
    turb = g.turb_power if hasattr(g, "turb_power") else 0.15
    sway_x = 0.022 * math.sin(now * 1.35) + turb * 0.032 * math.sin(now * 7.4)
    sway_y = 0.018 * math.cos(now * 1.85) + turb * 0.028 * math.cos(now * 9.1)
    jx = (rnd(1) - 0.5) * g.shake if g.shake > 0.0 else 0.0
    jy = (rnd(1) - 0.5) * g.shake if g.shake > 0.0 else 0.0

    eye = (-0.50 + sway_x + jx, 1.22 + sway_y + jy, 2.58)
    tgt = (0.10 + sway_x * 0.35 + jx * 0.5, 0.94 + sway_y * 0.35 + jy * 0.5, -0.25)
    fov = 54.0

    fwd = v_norm(v_sub(tgt, eye))
    right = v_norm(v_cross(fwd, (0.0, 1.0, 0.0)))
    up = v_cross(right, fwd)
    return eye, tgt, fov, fwd, right, up

def screen_to_ray(mx, my, cam_st):
    eye, tgt, fov, fwd, right, up = cam_st
    half_h = math.tan(math.radians(fov * 0.5))
    half_w = half_h * (320.0 / 240.0)
    nx = (mx - 160.0) / 160.0
    ny = (120.0 - my) / 120.0
    d = v_norm(v_add(fwd, v_add(v_scale(right, nx * half_w), v_scale(up, ny * half_h))))
    return eye, d

def world_to_screen(pt, cam_st):
    eye, tgt, fov, fwd, right, up = cam_st
    rel = v_sub(pt, eye)
    zc = v_dot(rel, fwd)
    if zc <= 0.08:
        return 160.0, 120.0
    half_h = math.tan(math.radians(fov * 0.5))
    half_w = half_h * (320.0 / 240.0)
    xc = v_dot(rel, right)
    yc = v_dot(rel, up)
    sx = 160.0 + (xc / (zc * half_w)) * 160.0
    sy = 120.0 - (yc / (zc * half_h)) * 120.0
    return sx, sy

def ray_sphere_t(ro, rd, center, radius):
    oc = v_sub(ro, center)
    b = v_dot(oc, rd)
    c = v_dot(oc, oc) - radius * radius
    disc = b * b - c
    if disc < 0.0:
        return None
    sq = math.sqrt(disc)
    t1 = -b - sq
    if t1 > 0.1:
        return t1
    t2 = -b + sq
    if t2 > 0.1:
        return t2
    return None

def ray_plane_z(ro, rd, z_val):
    if abs(rd[2]) < 1e-5:
        return None
    t_val = (z_val - ro[2]) / rd[2]
    if t_val <= 0.1:
        return None
    return t_val

# --- Articulated 3D Passenger Pose & Anchors ---
def compute_pose(now):
    p = Obj()
    zt = g.zones["torso"]
    zl = g.zones["larm"]
    zr = g.zones["rarm"]
    zg = g.zones["legs"]

    ft = 0.08 if zt.locked else (1.0 - clamp(zt.strength / 100.0, 0.0, 0.92))
    fl = 0.08 if zl.locked else (1.0 - clamp(zl.strength / 100.0, 0.0, 0.92))
    fr = 0.08 if zr.locked else (1.0 - clamp(zr.strength / 100.0, 0.0, 0.92))
    fg = 0.08 if zg.locked else (1.0 - clamp(zg.strength / 100.0, 0.0, 0.92))

    # Anticipation windup when surging
    t_wind = -0.10 if (g.surge_warn and g.surge_target == "torso") else 0.0
    t_surge = 1.0 + (2.6 if zt.surge_anim > 0.0 else 0.0)
    rage_mul = 1.0 + 0.55 * (g.rage / 100.0)

    lunge_z = t_wind + (0.04 + 0.28 * ft) * (0.5 + 0.5 * math.sin(now * 6.8 * t_surge * rage_mul))
    if zt.surge_anim > 0.0:
        lunge_z += 0.16 * math.sin(zt.surge_anim * 18.0)

    sway_x = 0.15 * ft * math.sin(now * 5.4 * rage_mul)
    twist_y = 18.0 * ft * math.sin(now * 4.5)
    lean_z = 14.0 * ft * math.sin(now * 5.4 * rage_mul)
    lean_x = 20.0 * ft * (0.4 + 0.6 * math.sin(now * 6.8 * t_surge))

    # Rip-reach override when a free arm reaches across to tear tape!
    rip_l = g.rip_anim_l if hasattr(g, "rip_anim_l") else 0.0
    rip_r = g.rip_anim_r if hasattr(g, "rip_anim_r") else 0.0

    pelvis_x = SEAT_X + sway_x * 0.25
    pelvis_y = 0.58 + 0.02 * abs(math.sin(now * 8.0)) * ft
    pelvis_z = SEAT_Z + 0.06 + lunge_z * 0.25
    p.pelvis = (pelvis_x, pelvis_y, pelvis_z)

    tx = SEAT_X + sway_x
    ty = 0.95 + 0.03 * math.sin(now * 9.0) * ft
    tz = SEAT_Z + 0.07 + lunge_z * 0.78
    p.torso_c = (tx, ty, tz)
    p.torso_rx = lean_x
    p.torso_ry = twist_y
    p.torso_rz = lean_z

    # Head
    h_shake = (0.03 + 0.055 * (g.chaos / 100.0)) * math.sin(now * 21.0)
    hx = tx * 1.02 - SEAT_X * 0.02 + h_shake
    hy = ty + 0.44 + 0.03 * math.sin(now * 11.0) * ft
    hz = tz + 0.07
    p.head = (hx, hy, hz)
    p.h_shake = h_shake

    # Left Arm (viewer left, -X toward aisle!)
    ls = (tx - 0.24, ty + 0.18, tz + 0.02)
    l_spd = (9.5 if zl.surge_anim <= 0.0 else 20.0) * rage_mul
    l_ang = now * l_spd
    if rip_l > 0.0:
        # Arm swipes inward across torso/legs to rip tape!
        le = (tx - 0.16, ty + 0.05, tz + 0.28)
        lh = (tx + 0.06 * math.sin(rip_l * 24.0), ty - 0.06, tz + 0.34)
    elif g.surge_warn and g.surge_target == "larm":
        le = (ls[0] - 0.18, ls[1] - 0.08, ls[2] - 0.14)
        lh = (le[0] - 0.08, le[1] + 0.14, le[2] + 0.05)
    else:
        el_x = ls[0] - (0.12 + 0.15 * fl * (0.5 + 0.5 * math.sin(l_ang)))
        el_y = ls[1] - 0.16 + 0.18 * fl * abs(math.cos(l_ang * 0.7))
        el_z = ls[2] + 0.08 + 0.18 * fl * (0.5 + 0.5 * math.cos(l_ang))
        le = (el_x, el_y, el_z)
        ha_x = el_x - 0.08 - 0.16 * fl * math.sin(l_ang * 1.25)
        ha_y = el_y + 0.12 + 0.24 * fl * math.sin(l_ang * 0.9)
        ha_z = el_z + 0.14 + 0.20 * fl * (0.5 + 0.5 * math.sin(l_ang * 1.4))
        lh = (ha_x, ha_y, ha_z)
    p.l_sh = ls
    p.l_el = le
    p.l_ha = lh

    # Right Arm (viewer right, +X toward neighbor seat)
    rs = (tx + 0.24, ty + 0.18, tz + 0.02)
    r_spd = (10.2 if zr.surge_anim <= 0.0 else 21.0) * rage_mul
    r_ang = now * r_spd + 1.1
    if rip_r > 0.0:
        re = (tx + 0.16, ty + 0.05, tz + 0.28)
        rh = (tx - 0.06 * math.sin(rip_r * 24.0), ty - 0.06, tz + 0.34)
    elif g.surge_warn and g.surge_target == "rarm":
        re = (rs[0] + 0.18, rs[1] - 0.08, rs[2] - 0.14)
        rh = (re[0] + 0.08, re[1] + 0.14, re[2] + 0.05)
    else:
        el_x = rs[0] + (0.12 + 0.15 * fr * (0.5 + 0.5 * math.cos(r_ang)))
        el_y = rs[1] - 0.16 + 0.18 * fr * abs(math.sin(r_ang * 0.7))
        el_z = rs[2] + 0.08 + 0.18 * fr * (0.5 + 0.5 * math.sin(r_ang))
        re = (el_x, el_y, el_z)
        ha_x = el_x + 0.08 + 0.16 * fr * math.cos(r_ang * 1.25)
        ha_y = el_y + 0.12 + 0.24 * fr * math.cos(r_ang * 0.9)
        ha_z = el_z + 0.14 + 0.20 * fr * (0.5 + 0.5 * math.cos(r_ang * 1.4))
        rh = (ha_x, ha_y, ha_z)
    p.r_sh = rs
    p.r_el = re
    p.r_ha = rh

    # Legs (hip -> knee -> ankle/foot)
    leg_spd = (9.8 if zg.surge_anim <= 0.0 else 19.0) * rage_mul
    lk = max(0.0, math.sin(now * leg_spd)) * fg
    rk = max(0.0, -math.sin(now * leg_spd)) * fg
    if g.surge_warn and g.surge_target == "legs":
        lk = 0.08 * fg
        rk = 0.08 * fg

    p.l_hip = (pelvis_x - 0.14, 0.53, pelvis_z + 0.06)
    p.r_hip = (pelvis_x + 0.14, 0.53, pelvis_z + 0.06)
    p.l_knee = (p.l_hip[0] - 0.05 * lk, 0.50 + 0.18 * lk, pelvis_z + 0.30 + 0.08 * lk)
    p.r_knee = (p.r_hip[0] + 0.05 * rk, 0.50 + 0.18 * rk, pelvis_z + 0.30 + 0.08 * rk)
    p.l_foot = (p.l_knee[0] - 0.04 * lk, 0.15 + 0.26 * lk, p.l_knee[2] + 0.04 + 0.28 * lk)
    p.r_foot = (p.r_knee[0] + 0.04 * rk, 0.15 + 0.26 * rk, p.r_knee[2] + 0.04 + 0.28 * rk)

    # Named attachment nodes for 3D tape anchors
    p.nodes = {
        "torso": (tx, ty + 0.04, tz + 0.16),
        "larm_u": lerp_pt(ls, le, 0.55),
        "larm_f": lerp_pt(le, lh, 0.55),
        "rarm_u": lerp_pt(rs, re, 0.55),
        "rarm_f": lerp_pt(re, rh, 0.55),
        "legs_l": lerp_pt(p.l_hip, p.l_knee, 0.65),
        "legs_r": lerp_pt(p.r_hip, p.r_knee, 0.65),
        "legs_c": ((p.l_knee[0] + p.r_knee[0]) * 0.5, (p.l_knee[1] + p.r_knee[1]) * 0.5, (p.l_knee[2] + p.r_knee[2]) * 0.5 + 0.04),
        "seat": (SEAT_X, 0.72, SEAT_Z),
    }
    return p

def lerp_pt(a, b, t_val):
    return (
        a[0] + (b[0] - a[0]) * t_val,
        a[1] + (b[1] - a[1]) * t_val,
        a[2] + (b[2] - a[2]) * t_val,
    )

def resolve_anchor_pt(pose, node_id, offset):
    base = pose.nodes.get(node_id, pose.nodes["seat"])
    return v_add(base, offset)

# --- 3D Hit Testing for Tape Dragging ---
def raycast_tape_target(ro, rd, pose):
    best_t = 999.0
    best_pt = None
    best_node = "seat"
    best_zone = None

    # 1. Test live 3D passenger zones
    targets = [
        ("torso", "torso", pose.nodes["torso"], 0.32),
        ("larm", "larm_u", pose.l_el, 0.24),
        ("larm", "larm_f", pose.nodes["larm_f"], 0.24),
        ("rarm", "rarm_u", pose.r_el, 0.24),
        ("rarm", "rarm_f", pose.nodes["rarm_f"], 0.24),
        ("legs", "legs_l", pose.l_knee, 0.26),
        ("legs", "legs_r", pose.r_knee, 0.26),
        ("legs", "legs_c", pose.nodes["legs_c"], 0.26),
    ]
    for zname, node_id, center, rad in targets:
        ht = ray_sphere_t(ro, rd, center, rad)
        if ht is not None and ht < best_t:
            best_t = ht
            best_pt = v_add(ro, v_scale(rd, ht))
            best_node = node_id
            best_zone = zname

    # 2. Check seat anchors (seatback shoulders/edges & armrests)
    seat_anchors = [
        (SEAT_X - 0.38, 1.24, SEAT_Z - 0.14, 0.24),
        (SEAT_X + 0.38, 1.24, SEAT_Z - 0.14, 0.24),
        (SEAT_X - 0.42, 0.74, SEAT_Z + 0.10, 0.24),
        (SEAT_X + 0.42, 0.74, SEAT_Z + 0.10, 0.24),
        (SEAT_X - 0.36, 0.42, SEAT_Z + 0.14, 0.22),
        (SEAT_X + 0.36, 0.42, SEAT_Z + 0.14, 0.22),
    ]
    near_anchor = False
    for ax, ay, az, ar in seat_anchors:
        ht = ray_sphere_t(ro, rd, (ax, ay, az), ar)
        if ht is not None:
            near_anchor = True
            if best_zone is None and ht < best_t:
                best_t = ht
                best_pt = v_add(ro, v_scale(rd, ht))
                best_node = "seat"

    # 3. Fallback projection onto seat plane z = 0.14
    if best_pt is None:
        pt_t = ray_plane_z(ro, rd, SEAT_Z + 0.14)
        if pt_t is None:
            pt_t = 2.4
        best_pt = v_add(ro, v_scale(rd, pt_t))
        best_pt = (
            clamp(best_pt[0], SEAT_X - 0.95, SEAT_X + 0.95),
            clamp(best_pt[1], 0.12, 1.72),
            clamp(best_pt[2], -0.24, 0.55),
        )
        best_node = "seat"

    # Also treat outer seat bounds as valid anchor points
    px, py, pz = best_pt
    if abs(px - SEAT_X) >= 0.32 and 0.24 <= py <= 1.48:
        near_anchor = True
    if py <= 0.46 and abs(px - SEAT_X) <= 0.54:
        near_anchor = True

    return best_pt, best_node, best_zone, near_anchor

# --- Game State ---
def make_zone(name, wx, wy, wz):
    z = Obj()
    z.name = name
    z.wx = wx
    z.wy = wy
    z.wz = wz
    z.strength = 0.0
    z.locked = False
    z.crosses = 0
    z.last_dir = None
    z.surge_anim = 0.0
    z.flash = 0.0
    return z

def make_seg(n1, o1, n2, o2, zone, anchored, crossed):
    s = Obj()
    s.n1 = n1
    s.o1 = o1
    s.n2 = n2
    s.o2 = o2
    s.zone = zone
    s.anchored = anchored
    s.crossed = crossed
    s.strain = 0.0
    s.shade = 0xe2eaf4 if crossed else (0xc9d3e0 if rnd(1) > 0.4 else 0xb7c2d0)
    return s

def make_scrap(p1, p2):
    sc = Obj()
    sc.p1 = p1
    sc.p2 = p2
    sc.vx = (rnd(1) - 0.5) * 1.9
    sc.vy = 0.6 + rnd(0.9)
    sc.vz = 0.4 + rnd(0.8)
    sc.rot = 0.0
    sc.vrot = (rnd(1) - 0.5) * 380.0
    sc.life = 0.95
    return sc

def add_callout(txt, world_pt, col=0xffffff):
    c = Obj()
    c.txt = txt
    c.pt = world_pt
    c.dy = 0.0
    c.col = col
    c.t = 1.15
    g.callouts.append(c)

def reset_passenger():
    g.zones = {
        "torso": make_zone("torso", SEAT_X, 1.02, 0.22),
        "larm": make_zone("larm", SEAT_X - 0.36, 0.94, 0.22),
        "rarm": make_zone("rarm", SEAT_X + 0.36, 0.94, 0.22),
        "legs": make_zone("legs", SEAT_X, 0.42, 0.30),
    }
    g.segs = []
    g.falling = []
    g.callouts = []
    g.chaos = 14.0
    g.rage = 20.0
    g.max_tape = 19.0
    g.tape = g.max_tape
    g.drawing = False
    g.last_hit = None
    g.ribbon_anchored = False
    g.ribbon_hit_body = False
    g.ribbon_waste = 0.0
    g.stroke_start_side = 0
    g.stroke_zones = {}
    g.stroke_start_pt = None
    g.surge_cd = 1.60
    g.surge_target = "torso"
    g.surge_warn = False
    g.turb_cd = 5.5
    g.turb_timer = 0.0
    g.turb_power = 0.15
    g.shake = 0.0
    g.sfx_cd = 0.0
    g.rip_anim_l = 0.0
    g.rip_anim_r = 0.0
    g.total_crosses = 0
    g.snaps = 0
    g.empty_grace = 0.0
    g.won = False
    g.end_reason = ""
    g.over_delay = 0.0

def start_run():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "play"
    g.submitted = False
    g.score = 0
    g.timer = 0.0
    reset_passenger()

def end_run(score, detail, won=False):
    g.state = "over"
    g.over_t = t()
    g.won = won
    g.end_reason = fmt_detail(detail)
    g.over_delay = 0.70
    g.score = int(score)
    if g.score > g.best:
        g.best = g.score
    if not g.submitted:
        g.submitted = True
        challenge_submit(g.score, g.end_reason)

def secured_percent():
    total = 0.0
    for k in ZONES:
        z = g.zones[k]
        total += 1.0 if z.locked else clamp(z.strength / 100.0, 0.0, 0.99)
    return (total / 4.0) * 100.0

def check_cross(pt1, pt2, zone_name, pose):
    d1 = v_sub(pt2, pt1)
    l1 = hypot3(d1[0], d1[1], d1[2])
    if l1 < 0.002:
        return False
    u1 = v_scale(d1, 1.0 / l1)
    mid = lerp_pt(pt1, pt2, 0.5)
    for s in g.segs:
        if s.zone != zone_name:
            continue
        sp1 = resolve_anchor_pt(pose, s.n1, s.o1)
        sp2 = resolve_anchor_pt(pose, s.n2, s.o2)
        smid = lerp_pt(sp1, sp2, 0.5)
        if hypot3(mid[0] - smid[0], mid[1] - smid[1], mid[2] - smid[2]) <= 0.24:
            d2 = v_sub(sp2, sp1)
            l2 = hypot3(d2[0], d2[1], d2[2])
            if l2 > 0.002:
                dot = abs(v_dot(u1, v_scale(d2, 1.0 / l2)))
                if dot < 0.78:
                    return True
    return False

def snap_zone_strips(pose, zone_name, frac, chaos_hit, msg, col):
    z = g.zones[zone_name]
    kept = []
    snapped = 0
    for s in g.segs:
        if s.zone == zone_name and rnd(1) < frac:
            p1 = resolve_anchor_pt(pose, s.n1, s.o1)
            p2 = resolve_anchor_pt(pose, s.n2, s.o2)
            g.falling.append(make_scrap(p1, p2))
            snapped += 1
        else:
            kept.append(s)
    g.segs = kept
    if snapped > 0:
        g.snaps += snapped
        sfx("rip", 0.95)
        g.shake = max(g.shake, 0.16)
    z.flash = 0.42
    g.chaos = clamp(g.chaos + chaos_hit, 0.0, 100.0)
    add_callout(msg, (z.wx, z.wy + 0.18, z.wz), col)
    return snapped

def pick_surge_target():
    # Bias aggressively toward weakest/partially-taped zones, or strained locked zones at high rage
    weakest = None
    weak_score = 999.0
    candidates = []
    for k in ZONES:
        z = g.zones[k]
        eff = z.strength + (35.0 if z.locked else 0.0)
        if not z.locked:
            candidates.append(k)
        if eff < weak_score:
            weak_score = eff
            weakest = k
    if candidates and rnd(1) < 0.45:
        return candidates[int(rnd(len(candidates)))]
    return weakest if weakest else ZONES[int(rnd(4))]

def execute_surge_on(zname, pose):
    z = g.zones[zname]
    z.surge_anim = 0.58
    g.shake = max(g.shake, 0.14)
    g.rage = clamp(g.rage + 5.5, 0.0, 100.0)

    # Check if an arm is free to rip neighboring tape!
    free_larm = not g.zones["larm"].locked and g.zones["larm"].strength < 55.0
    free_rarm = not g.zones["rarm"].locked and g.zones["rarm"].strength < 55.0

    if z.locked:
        # High rage & turbulence can wear down locked zones!
        wear = 5.0 + (8.0 if g.rage > 60.0 else 0.0) + (6.0 if g.turb_timer > 0.0 else 0.0)
        if z.crosses >= 3:
            wear *= 0.5
        z.strength = max(68.0, z.strength - wear)
        for s in g.segs:
            if s.zone == z.name:
                s.strain = 0.85
        if z.strength < 85.0:
            z.locked = False
            snap_zone_strips(pose, z.name, 0.35, 8.0, ZONE_LABELS[z.name] + " LOOSENED!", 0xff9a52)
        else:
            g.chaos = max(0.0, g.chaos - 2.5)
            add_callout("HELD!", (z.wx, z.wy + 0.18, z.wz), 0x7eff9a)
        return

    if z.strength > 0.0:
        # Weakly taped or uncrossed strip snaps immediately!
        if z.crosses < 1 or z.strength < 56.0:
            z.strength = max(0.0, z.strength - 42.0)
            z.crosses = max(0, z.crosses - 1)
            snap_zone_strips(pose, z.name, 0.76, 12.5, "SNAP! ANCHOR+CROSS!", 0xff5555)
        else:
            # Braced but not locked: strains hard and loses some grip
            for s in g.segs:
                if s.zone == z.name:
                    s.strain = 1.0
            z.strength = max(0.0, z.strength - (18.0 + (8.0 if g.rage > 65.0 else 0.0)))
            z.flash = 0.25
            g.chaos = clamp(g.chaos + 5.5, 0.0, 100.0)
            add_callout("STRAINING!", (z.wx, z.wy + 0.18, z.wz), 0xffd25a)
    else:
        g.chaos = clamp(g.chaos + 13.5, 0.0, 100.0)
        z.flash = 0.35
        add_callout("THRASHING!", (z.wx, z.wy + 0.18, z.wz), 0xff7043)

    # Free arms actively rip tape off Torso or Legs!
    if (free_larm or free_rarm) and zname in ("larm", "rarm", "torso") and rnd(1) < (0.45 + 0.35 * (g.rage / 100.0)):
        if free_larm and (not free_rarm or rnd(1) < 0.5):
            g.rip_anim_l = 0.55
        else:
            g.rip_anim_r = 0.55
        victim = "torso" if g.zones["torso"].strength > g.zones["legs"].strength else "legs"
        vz = g.zones[victim]
        if vz.strength > 10.0:
            vz.strength = max(0.0, vz.strength - 26.0)
            if vz.strength < 85.0:
                vz.locked = False
            snap_zone_strips(pose, victim, 0.48, 9.0, "RIPPED " + ZONE_LABELS[victim] + "!", 0xff4060)

def trigger_surge(pose):
    sfx("grunt", 0.9)
    execute_surge_on(g.surge_target, pose)

    # At high rage, occasional double surge on a second zone!
    if g.rage >= 60.0 and rnd(1) < 0.38:
        alt = pick_surge_target()
        if alt != g.surge_target:
            execute_surge_on(alt, pose)

    g.surge_warn = False
    pace = 1.0 - 0.36 * (g.rage / 100.0)
    g.surge_cd = clamp((1.25 + rnd(0.75)) * pace, 0.85, 2.0)

def get_anchor_side(pt, near_anchor):
    if not near_anchor:
        return 0
    dx = pt[0] - SEAT_X
    if dx <= -0.26:
        return -1
    if dx >= 0.26:
        return 1
    return 0

def snap_active_ribbon(pt1, pt2, msg, chaos_hit):
    g.drawing = False
    g.last_hit = None
    g.stroke_start_side = 0
    g.stroke_zones = {}
    g.stroke_start_pt = None
    g.falling.append(make_scrap(pt1, pt2))
    g.tape = max(0.0, g.tape - 0.35)
    g.chaos = clamp(g.chaos + chaos_hit, 0.0, 100.0)
    g.shake = max(g.shake, 0.14)
    sfx("rip", 0.9)
    add_callout(msg, lerp_pt(pt1, pt2, 0.5), 0xff5555)

def update_tape_drawing(d, cam_st, pose):
    mx = clamp(mouse_x(), 0.0, 320.0)
    my = clamp(mouse_y(), 0.0, 240.0)
    ro, rd = screen_to_ray(mx, my, cam_st)
    hit_pt, node_id, zone_hit, near_anchor = raycast_tape_target(ro, rd, pose)
    aside = get_anchor_side(hit_pt, near_anchor)

    if mouse_btnp(0) and g.tape > 0.0:
        g.drawing = True
        g.last_hit = (hit_pt, node_id, zone_hit, near_anchor)
        g.ribbon_anchored = aside != 0
        g.ribbon_hit_body = zone_hit is not None
        g.ribbon_waste = 0.0
        g.stroke_start_side = aside
        g.stroke_zones = {}
        g.stroke_start_pt = hit_pt if aside != 0 else None

    if g.drawing and mouse_btn(0) and g.tape > 0.0 and g.last_hit is not None:
        lpt, lnode, lzone, lanch = g.last_hit
        dist = hypot3(hit_pt[0] - lpt[0], hit_pt[1] - lpt[1], hit_pt[2] - lpt[2])

        # Anti-spam: whipping the mouse violently snaps the tape mid-pull
        drag_spd = dist / max(d, 0.016)
        if drag_spd > 6.4 and dist > 0.22:
            snap_active_ribbon(lpt, hit_pt, "TOO FAST! SNAPPED!", 4.5)
            return

        if dist >= 0.075:
            steps = int(dist / 0.12) + 1
            if steps > 10:
                steps = 10
            prev_pt = lpt
            prev_node = lnode
            for i in range(1, steps + 1):
                if g.tape <= 0.0:
                    break
                frac = i / steps
                cur_pt = lerp_pt(lpt, hit_pt, frac)
                seg_len = hypot3(cur_pt[0] - prev_pt[0], cur_pt[1] - prev_pt[1], cur_pt[2] - prev_pt[2])
                if seg_len <= 0.002:
                    continue

                g.tape = max(0.0, g.tape - seg_len)

                # Interpolate world hit along drag to pick body zone & node
                mid_pt = lerp_pt(prev_pt, cur_pt, 0.5)
                cur_node = node_id if i == steps else (lnode if lnode != "seat" else node_id)
                cur_zone = zone_hit if zone_hit is not None else lzone

                # Double-check proximity to live 3D zones
                if cur_zone is None:
                    best_d = 99.0
                    for zname, nid, rad in (
                        ("torso", "torso", 0.30),
                        ("larm", "larm_u", 0.22),
                        ("larm", "larm_f", 0.22),
                        ("rarm", "rarm_u", 0.22),
                        ("rarm", "rarm_f", 0.22),
                        ("legs", "legs_l", 0.25),
                        ("legs", "legs_r", 0.25),
                    ):
                        np = pose.nodes[nid]
                        dd = hypot3(mid_pt[0] - np[0], mid_pt[1] - np[1], mid_pt[2] - np[2])
                        if dd < rad and dd < best_d:
                            best_d = dd
                            cur_zone = zname
                            cur_node = nid

                if cur_zone is not None:
                    z = g.zones[cur_zone]
                    # Actively surging limb swats tape out of your hand!
                    if z.surge_anim > 0.12 and not z.locked:
                        snap_active_ribbon(prev_pt, cur_pt, "SWATTED AWAY!", 5.5)
                        return

                    g.ribbon_hit_body = True
                    if cur_zone not in g.stroke_zones:
                        g.stroke_zones[cur_zone] = [prev_pt, cur_pt]
                    else:
                        g.stroke_zones[cur_zone][1] = cur_pt

                    # Unanchored scribbling gives almost no hold (capped at 25%)
                    if not z.locked and z.strength < 25.0:
                        z.strength = min(25.0, z.strength + 0.65)
                else:
                    if aside == 0:
                        g.ribbon_waste += seg_len
                        if g.ribbon_waste >= 0.45:
                            g.ribbon_waste = 0.0
                            add_callout("WASTED TAPE!", mid_pt, 0xff8080)

                off1 = v_sub(prev_pt, pose.nodes.get(prev_node, pose.nodes["seat"]))
                off2 = v_sub(cur_pt, pose.nodes.get(cur_node, pose.nodes["seat"]))
                if len(g.segs) >= 130:
                    g.segs.pop(0)
                g.segs.append(make_seg(prev_node, off1, cur_node, off2, cur_zone if cur_zone else "seat", g.stroke_start_side != 0, False))
                prev_pt = cur_pt
                prev_node = cur_node

            # Check if player reached an anchor side!
            if aside != 0:
                if g.stroke_start_side == 0:
                    # Picked up a starting anchor
                    g.stroke_start_side = aside
                    g.stroke_start_pt = hit_pt
                    g.ribbon_anchored = True
                    g.stroke_zones = {}
                elif aside == -g.stroke_start_side and len(g.stroke_zones) > 0:
                    # Completed a true SEAT -> BODY -> OPPOSITE SEAT wrap!
                    p_start = g.stroke_start_pt if g.stroke_start_pt is not None else lpt
                    wrap_dir = v_norm(v_sub(hit_pt, p_start))
                    cinched_any = False
                    for zname, pts in g.stroke_zones.items():
                        z = g.zones[zname]
                        crossed = False
                        if z.last_dir is not None:
                            dot = abs(v_dot(wrap_dir, z.last_dir))
                            if dot < 0.80:
                                crossed = True
                        z.last_dir = wrap_dir

                        gain = 32.0
                        if crossed:
                            gain += 16.0
                            z.crosses += 1
                            g.total_crosses += 1
                            add_callout("X-BRACED!", (z.wx, z.wy + 0.14, z.wz), 0x80f0ff)
                        else:
                            add_callout("ANCHORED!", (z.wx, z.wy + 0.14, z.wz), 0xd8f0ff)

                        was_locked = z.locked
                        cap = 100.0 if z.crosses >= 2 else 92.0
                        z.strength = min(cap, z.strength + gain)
                        if z.strength >= 92.0 and z.crosses < 2 and not z.locked:
                            add_callout("ANGLE X TO LOCK!", (z.wx, z.wy + 0.22, z.wz), 0xffdc64)
                        if not was_locked and z.strength >= 100.0 and z.crosses >= 2:
                            z.locked = True
                            z.strength = 100.0
                            g.score += 200
                            g.chaos = max(0.0, g.chaos - 10.0)
                            sfx("secure", 0.9)
                            add_callout(ZONE_LABELS[z.name] + " LOCKED!", (z.wx, z.wy + 0.24, z.wz), 0x66ff99)
                        g.score += 35
                        cinched_any = True
                    if cinched_any:
                        sfx("tape", 0.8)
                    # Pivot from this new anchor so player can crisscross back across!
                    g.stroke_start_side = aside
                    g.stroke_start_pt = hit_pt
                    g.stroke_zones = {}

            g.last_hit = (hit_pt, node_id, zone_hit, near_anchor)
            if g.sfx_cd <= 0.0:
                sfx("tape", 0.55)
                g.sfx_cd = 0.07

    if not mouse_btn(0):
        if g.drawing and len(g.stroke_zones) > 0:
            add_callout("ANCHOR BOTH SIDES!", (SEAT_X, 1.38, 0.2), 0xffc060)
        g.drawing = False
        g.last_hit = None
        g.stroke_start_side = 0
        g.stroke_zones = {}
        g.stroke_start_pt = None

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
        g.timer = 0.0
        reset_passenger()

def _update():
    d = min(dt(), 0.05)
    now = t()
    g.shake = max(0.0, g.shake - d * 0.45)
    g.sfx_cd = max(0.0, g.sfx_cd - d)
    g.rip_anim_l = max(0.0, g.rip_anim_l - d)
    g.rip_anim_r = max(0.0, g.rip_anim_r - d)

    for k in ZONES:
        z = g.zones[k]
        z.surge_anim = max(0.0, z.surge_anim - d)
        z.flash = max(0.0, z.flash - d)

    for s in g.segs:
        s.strain = max(0.0, s.strain - d * 1.4)

    # Update snapped 3D tape scraps
    next_falling = []
    for sc in g.falling:
        sc.life -= d
        if sc.life > 0.0:
            sc.vy -= 4.2 * d
            dv = (sc.vx * d, sc.vy * d, sc.vz * d)
            sc.p1 = v_add(sc.p1, dv)
            sc.p2 = v_add(sc.p2, dv)
            sc.rot += sc.vrot * d
            next_falling.append(sc)
    g.falling = next_falling

    next_callouts = []
    for c in g.callouts:
        c.t -= d
        c.dy += 0.25 * d
        if c.t > 0.0:
            next_callouts.append(c)
    g.callouts = next_callouts

    if g.state == "title":
        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            sfx("tape", 0.7)
            start_run()
        return

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "play"
        return

    if g.state == "over":
        g.over_delay = max(0.0, g.over_delay - d)
        if not challenge_mode() and (t() - g.over_t > 0.55):
            if keyp("r") or keyp("space") or keyp("enter") or btnp(4) or mouse_btnp(0):
                start_run()
        return

    if not challenge_mode() and keyp("r"):
        start_run()
        return

    g.timer += d
    cam_st = get_camera_state(now)
    pose = compute_pose(now)
    update_tape_drawing(d, cam_st, pose)

    # Turbulence gusts
    g.turb_cd -= d
    if g.turb_cd <= 0.0:
        g.turb_timer = 2.4
        g.turb_cd = 5.5 + rnd(3.5)
        add_callout("TURBULENCE!", (SEAT_X, 1.56, 0.1), 0x70d8ff)
    if g.turb_timer > 0.0:
        g.turb_timer = max(0.0, g.turb_timer - d)
        g.turb_power = lerp(g.turb_power, 0.95, d * 5.0)
        g.shake = max(g.shake, 0.025)
    else:
        g.turb_power = lerp(g.turb_power, 0.15, d * 2.5)

    # Escalating Rage & Cabin Chaos
    free_count = 0
    locked_count = 0
    for k in ZONES:
        z = g.zones[k]
        if z.locked:
            locked_count += 1
        elif z.strength < 40.0:
            free_count += 1

    g.rage = clamp(g.rage + (2.4 + (4 - locked_count) * 0.45) * d, 0.0, 100.0)
    turb_chaos = 2.2 if g.turb_timer > 0.0 else 0.0
    chaos_rate = 1.65 + free_count * 1.45 - locked_count * 0.75 + turb_chaos + (g.rage / 100.0) * 1.2
    g.chaos = clamp(g.chaos + chaos_rate * d, 0.0, 100.0)

    # Aggressive targeted surges
    g.surge_cd -= d
    if g.surge_cd <= 0.55 and not g.surge_warn:
        g.surge_warn = True
        g.surge_target = pick_surge_target()
    if g.surge_cd <= 0.0:
        trigger_surge(pose)

    # Win check: all 4 zones simultaneously 100% locked
    if locked_count == 4:
        sfx("secure", 1.0)
        tape_f = clamp(g.tape / g.max_tape, 0.0, 1.0)
        calm_f = clamp((100.0 - g.chaos) / 100.0, 0.0, 1.0)
        speed_f = clamp((45.0 - g.timer) / 38.0, 0.0, 1.0)
        final_score = quick_score(0.55 + 0.45 * (tape_f * 0.30 + calm_f * 0.35 + speed_f * 0.35))
        end_run(final_score, f"LOCKED {g.timer:.1f}S", won=True)
        return

    # Loss checks
    if g.chaos >= 100.0:
        sfx("fail", 1.0)
        pct = int(secured_percent())
        end_run(quick_score((pct / 100.0) * 0.45), f"CHAOS {pct}%", won=False)
        return

    if g.tape <= 0.05 and not g.drawing:
        g.empty_grace += d
        if g.empty_grace >= 0.55:
            sfx("fail", 1.0)
            pct = int(secured_percent())
            end_run(quick_score((pct / 100.0) * 0.45), f"NO TAPE {pct}%", won=False)
            return
    else:
        g.empty_grace = 0.0

# --- 3D Rendering Helpers ---
def draw_seg_3d(p1, p2, thick_y, thick_z, col):
    d = v_sub(p2, p1)
    length = hypot3(d[0], d[1], d[2])
    if length < 0.005:
        return
    mid = lerp_pt(p1, p2, 0.5)
    # Local +X aligned cube: first pitch in XY with rz, then yaw in XZ with ry
    xz = hypot(d[0], d[2])
    rz = math.degrees(math.atan2(d[1], xz if xz > 1e-5 else 1e-5))
    ry = -math.degrees(math.atan2(d[2], d[0])) if xz > 1e-5 else 0.0
    cube(mid[0], mid[1], mid[2], sx=length + 0.03, sy=thick_y, sz=thick_z, color=col, ry=ry, rz=rz)

def draw_limb_3d(p1, p2, w, col, joint_r=0.0):
    draw_seg_3d(p1, p2, w, w, col)
    if joint_r > 0.0:
        sphere(p2[0], p2[1], p2[2], r=joint_r, color=col)

def draw_cabin(now):
    # Cabin floor + navy aisle carpet runner + glowing floor emergency strips
    plane(0.0, 0.0, -2.5, w=5.6, d=12.0, color=0x1b2434, tex=True, uv=6)
    cube(AISLE_X, 0.012, -2.2, sx=0.68, sy=0.02, sz=10.5, color=0x234678)
    cube(AISLE_X - 0.36, 0.02, -2.2, sx=0.035, sy=0.018, sz=10.5, color=0x38f2c8)
    cube(AISLE_X + 0.36, 0.02, -2.2, sx=0.035, sy=0.018, sz=10.5, color=0x38f2c8)

    # Curved cabin fuselage shell (lower dado + mid window wall with real cutouts + upper curved shoulder + ceiling)
    # Right side (+X at x=1.58 so windows sit cleanly in view)
    cube(1.56, 0.52, -2.2, sx=0.14, sy=1.04, sz=10.8, color=0xd0dae6)
    cube(1.52, 1.72, -2.2, sx=0.14, sy=0.38, sz=10.8, color=0xe4ebf4, rz=14)
    cube(1.36, 2.08, -2.2, sx=0.18, sy=0.58, sz=10.8, color=0xdbe4ef, rz=34)
    # Left side (-X)
    cube(-2.72, 0.52, -2.2, sx=0.14, sy=1.04, sz=10.8, color=0xbec8d6)
    cube(-2.70, 1.72, -2.2, sx=0.14, sy=0.38, sz=10.8, color=0xd2dce8, rz=-14)
    cube(-2.52, 2.08, -2.2, sx=0.18, sy=0.58, sz=10.8, color=0xc8d2df, rz=-34)

    # Overhead stowage bins & PSU light strip (both sides)
    cube(0.92, 2.20, -2.2, sx=1.04, sy=0.40, sz=10.0, color=0xecf1f8, rz=14)
    cube(-1.98, 2.20, -2.2, sx=1.04, sy=0.40, sz=10.0, color=0xdce4f0, rz=-14)
    # Bin lower lip + warm reading light glow strip
    cube(0.54, 2.00, -2.2, sx=0.22, sy=0.055, sz=10.0, color=0xffeab8)
    cube(-1.60, 2.00, -2.2, sx=0.22, sy=0.055, sz=10.0, color=0xffeab8)
    # Cabin ceiling cove & mood light
    cube(-0.52, 2.52, -2.2, sx=1.80, sy=0.14, sz=10.5, color=0xe2eaf6)
    cube(-0.52, 2.44, -2.2, sx=0.66, sy=0.05, sz=10.0, color=0xa8deff)

    # Bright sky backdrop outside right windows + scrolling 3D clouds!
    cube(2.35, 1.35, -2.2, sx=0.08, sy=1.60, sz=10.5, color=0x58b8ff)
    cube(2.32, 1.78, -2.2, sx=0.08, sy=0.70, sz=10.5, color=0x90d8ff)
    cloud_scroll = (now * 3.2) % 8.0
    for ci in range(6):
        cz = 2.2 - ((cloud_scroll + ci * 1.35) % 8.0)
        cy = 1.24 + 0.10 * math.sin(ci * 2.1)
        sphere(2.02, cy, cz, r=0.22, color=0xffffff)
        sphere(2.05, cy + 0.04, cz - 0.16, r=0.16, color=0xeaf6ff)

    # Window wall pillars between true open window cutouts + oval window frames
    win_zs = (0.28, -0.62, -1.52, -2.42, -3.32, -4.22)
    for idx_w, wz in enumerate(win_zs):
        # Wall pillar just forward of each window
        cube(1.60, 1.28, wz + 0.45, sx=0.12, sy=0.60, sz=0.50, color=0xe2e8f2, rz=6)
        cube(-2.74, 1.28, wz + 0.45, sx=0.12, sy=0.60, sz=0.50, color=0xcdd6e4, rz=-6)
        # Curved oval-style window frame bezel (top/bottom arch caps + side mullions)
        cube(1.56, 1.54, wz, sx=0.12, sy=0.09, sz=0.40, color=0xb8c4d4, rz=6)
        cube(1.60, 1.02, wz, sx=0.12, sy=0.09, sz=0.40, color=0xb8c4d4, rz=6)
        cube(1.58, 1.28, wz + 0.19, sx=0.10, sy=0.46, sz=0.07, color=0xc5d0de, rz=6)
        cube(1.58, 1.28, wz - 0.19, sx=0.10, sy=0.46, sz=0.07, color=0xc5d0de, rz=6)
        # Partial pulled-down translucent shade at top of window
        cube(1.61, 1.46, wz, sx=0.03, sy=0.10, sz=0.32, color=0xdff4ff, rz=6)
        # Left wall window frame
        cube(-2.70, 1.28, wz, sx=0.06, sy=0.48, sz=0.36, color=0x90a2b6, rz=-6)
        cube(-2.67, 1.28, wz, sx=0.04, sy=0.38, sz=0.26, color=0x5cb6f5, rz=-6)

    # Overhead bin dividers, reading light spots, ceiling rib arches & emergency floor LEDs
    for rz in (1.25, 0.0, -1.25, -2.50, -3.75, -5.0):
        # Overhead ceiling arch rib
        cube(-0.52, 2.43, rz, sx=1.50, sy=0.06, sz=0.08, color=0xcad4e2)
        # Overhead bin latches + PSU warm reading lights
        cube(0.42, 2.10, rz, sx=0.04, sy=0.06, sz=0.18, color=0x6e7b8c)
        cube(-1.48, 2.10, rz, sx=0.04, sy=0.06, sz=0.18, color=0x6e7b8c)
        sphere(0.48, 1.97, rz + 0.12, r=0.035, color=0xfff2b0)
        sphere(-1.54, 1.97, rz + 0.12, r=0.035, color=0xfff2b0)
        # Floor emergency LED markers
        cube(AISLE_X - 0.36, 0.03, rz, sx=0.04, sy=0.02, sz=0.09, color=0xafffe8)
        cube(AISLE_X + 0.36, 0.03, rz, sx=0.04, sy=0.02, sz=0.09, color=0xafffe8)

    # Hanging aisle EXIT / FASTEN SEATBELTS sign in mid distance
    cube(-0.52, 2.26, -2.6, sx=0.58, sy=0.15, sz=0.06, color=0x1e2530)
    sign_col = 0xff4848 if int(now * 3.0) % 2 == 0 else 0xff9a44
    cube(-0.52, 2.26, -2.56, sx=0.46, sy=0.09, sz=0.03, color=sign_col)

    # Economy seat drawing helper
    def draw_seat(sx, sz, tint=0x1c417a, is_hero=False):
        # Aluminum pedestal & under-seat bar
        cube(sx, 0.19, sz, sx=0.46, sy=0.36, sz=0.42, color=0x1b222e)
        # Cushion & side bolsters
        cube(sx, 0.42, sz + 0.04, sx=0.76, sy=0.14, sz=0.56, color=tint)
        # Tall contoured backrest & headrest cover
        cube(sx, 1.04, sz - 0.24, sx=0.74, sy=1.10, sz=0.14, color=tint, rx=-7)
        cube(sx, 1.50, sz - 0.19, sx=0.48, sy=0.28, sz=0.12, color=0xedf2f9, rx=-7)
        # Armrests
        cube(sx - 0.39, 0.70, sz + 0.04, sx=0.08, sy=0.08, sz=0.50, color=0x2a3342)
        cube(sx + 0.39, 0.70, sz + 0.04, sx=0.08, sy=0.08, sz=0.50, color=0x2a3342)
        # Dangling seatbelt straps + chrome buckle on hero seat
        if is_hero:
            cube(sx - 0.32, 0.48, sz + 0.30, sx=0.05, sy=0.18, sz=0.04, color=0x151922, rz=14)
            cube(sx + 0.32, 0.48, sz + 0.30, sx=0.05, sy=0.18, sz=0.04, color=0x151922, rz=-14)
            cube(sx + 0.34, 0.39, sz + 0.31, sx=0.07, sy=0.06, sz=0.04, color=0xc8d2de)

    # Row 0 (Hero row)
    draw_seat(SEAT_X, SEAT_Z, 0x224c8f, is_hero=True)
    draw_seat(SEAT_X + 0.84, SEAT_Z, 0x19386b)
    draw_seat(-1.66, SEAT_Z, 0x183462)
    draw_seat(-2.46, SEAT_Z, 0x162e56)

    # Rows stretching back into cabin (-1.25, -2.50, -3.75, -5.00)
    for idx, r_z in enumerate((-1.25, -2.50, -3.75, -5.00)):
        c_main = 0x17325e if idx < 2 else 0x13284c
        draw_seat(SEAT_X, r_z, c_main)
        draw_seat(SEAT_X + 0.84, r_z, 0x142b52)
        draw_seat(-1.66, r_z, 0x142b52)
        # Background startled passengers peeking over seats in rows -1 & -2!
        if idx < 2:
            bob = 0.04 * abs(math.sin(now * 4.5 + idx * 1.7))
            px_b = (SEAT_X + 0.84) if idx == 0 else -1.66
            sphere(px_b, 1.56 + bob, r_z + 0.02, r=0.14, color=0xd9a88e)
            cube(px_b, 1.66 + bob, r_z, sx=0.24, sy=0.09, sz=0.22, color=0x2c201a)

def draw_anchor_guides():
    # Always show subtle seat anchor points; highlight target opposite side brightly while wrapping!
    pulse = 0.042 + 0.012 * math.sin(t() * 12.0)
    target_side = -g.stroke_start_side if (g.drawing and g.stroke_start_side != 0 and len(g.stroke_zones) > 0) else 0
    for ax, ay, az, side in (
        (SEAT_X - 0.37, 1.24, SEAT_Z - 0.12, -1),
        (SEAT_X + 0.37, 1.24, SEAT_Z - 0.12,  1),
        (SEAT_X - 0.40, 0.72, SEAT_Z + 0.14, -1),
        (SEAT_X + 0.40, 0.72, SEAT_Z + 0.14,  1),
        (SEAT_X - 0.34, 0.42, SEAT_Z + 0.18, -1),
        (SEAT_X + 0.34, 0.42, SEAT_Z + 0.18,  1),
    ):
        if target_side == side:
            sphere(ax, ay, az, r=pulse * 1.45, color=0xffe45e)
        elif g.drawing:
            sphere(ax, ay, az, r=pulse, color=0x5ef5ff)
        else:
            sphere(ax, ay, az, r=0.032, color=0x3888aa)

def draw_passenger(now, pose):
    zt = g.zones["torso"]
    zl = g.zones["larm"]
    zr = g.zones["rarm"]
    zg = g.zones["legs"]

    shirt_col = 0xff6b45 if zt.flash <= 0.0 else 0xffb8a2
    if g.surge_warn and g.surge_target == "torso" and int(now * 14) % 2 == 0:
        shirt_col = 0xff3b3b

    # Pelvis & lower waist
    cube(pose.pelvis[0], pose.pelvis[1], pose.pelvis[2], sx=0.42, sy=0.18, sz=0.28, color=0x2b3a50)

    # Torso (Hawaiian shirt with yellow collar & pocket accents)
    tx, ty, tz = pose.torso_c
    cube(tx, ty, tz, sx=0.46, sy=0.52, sz=0.28, color=shirt_col, rx=pose.torso_rx, ry=pose.torso_ry, rz=pose.torso_rz)
    cube(tx, ty + 0.18, tz + 0.13, sx=0.20, sy=0.11, sz=0.05, color=0xffe07d, rz=pose.torso_rz)
    cube(tx - 0.12, ty + 0.04, tz + 0.135, sx=0.10, sy=0.10, sz=0.03, color=0x3ee0c8, rz=pose.torso_rz)

    # Neck & Angry Red Shouting Head
    hx, hy, hz = pose.head
    cyl(hx, hy - 0.22, hz - 0.02, r=0.07, h=0.16, color=0xe47e6a)
    angry_red = 0xe87b68 if g.chaos < 60.0 else (0xe65b4a if g.chaos < 85.0 else 0xde3b32)
    sphere(hx, hy, hz, r=0.185, color=angry_red)
    # Wild hair tufts
    cube(hx, hy + 0.14, hz - 0.02, sx=0.30, sy=0.10, sz=0.26, color=0x261a14, rz=pose.h_shake * 45.0)
    cube(hx - 0.11, hy + 0.18, hz + 0.04, sx=0.10, sy=0.08, sz=0.10, color=0x261a14, rz=24)
    # Bulging eyes + tiny furious pupils + V-brows
    cube(hx - 0.065, hy + 0.03, hz + 0.156, sx=0.056, sy=0.044, sz=0.03, color=0xffffff)
    cube(hx + 0.065, hy + 0.03, hz + 0.156, sx=0.056, sy=0.044, sz=0.03, color=0xffffff)
    cube(hx - 0.065, hy + 0.03, hz + 0.174, sx=0.024, sy=0.024, sz=0.02, color=0x111111)
    cube(hx + 0.065, hy + 0.03, hz + 0.174, sx=0.024, sy=0.024, sz=0.02, color=0x111111)
    cube(hx - 0.07, hy + 0.08, hz + 0.178, sx=0.09, sy=0.024, sz=0.02, color=0x200e0e, rz=-26)
    cube(hx + 0.07, hy + 0.08, hz + 0.178, sx=0.09, sy=0.024, sz=0.02, color=0x200e0e, rz=26)
    # Wide open shouting mouth + upper teeth row
    mouth_h = 0.055 + 0.048 * abs(math.sin(now * 14.0))
    cube(hx, hy - 0.07, hz + 0.168, sx=0.115, sy=mouth_h, sz=0.03, color=0x2a0606)
    cube(hx, hy - 0.045, hz + 0.178, sx=0.09, sy=0.018, sz=0.02, color=0xf5f5f0)

    # Articulated Left Arm (Shoulder -> Upper Arm -> Elbow -> Forearm -> Fist)
    l_skin = 0xec866e if zl.flash <= 0.0 else 0xffd2c4
    if g.surge_warn and g.surge_target == "larm" and int(now * 14) % 2 == 0:
        l_skin = 0xff4c4c
    sphere(pose.l_sh[0], pose.l_sh[1], pose.l_sh[2], r=0.085, color=shirt_col)
    draw_limb_3d(pose.l_sh, pose.l_el, 0.115, shirt_col, joint_r=0.068)
    draw_limb_3d(pose.l_el, pose.l_ha, 0.098, l_skin, joint_r=0.074)

    # Articulated Right Arm
    r_skin = 0xec866e if zr.flash <= 0.0 else 0xffd2c4
    if g.surge_warn and g.surge_target == "rarm" and int(now * 14) % 2 == 0:
        r_skin = 0xff4c4c
    sphere(pose.r_sh[0], pose.r_sh[1], pose.r_sh[2], r=0.085, color=shirt_col)
    draw_limb_3d(pose.r_sh, pose.r_el, 0.115, shirt_col, joint_r=0.068)
    draw_limb_3d(pose.r_el, pose.r_ha, 0.098, r_skin, joint_r=0.074)

    # Articulated Legs (Hip -> Thigh -> Knee -> Shin -> Sneaker)
    leg_col = 0x45628e if zg.flash <= 0.0 else 0x8ea4c8
    if g.surge_warn and g.surge_target == "legs" and int(now * 14) % 2 == 0:
        leg_col = 0xc84e58
    draw_limb_3d(pose.l_hip, pose.l_knee, 0.14, leg_col, joint_r=0.075)
    draw_limb_3d(pose.l_knee, pose.l_foot, 0.12, leg_col, joint_r=0.055)
    draw_limb_3d(pose.r_hip, pose.r_knee, 0.14, leg_col, joint_r=0.075)
    draw_limb_3d(pose.r_knee, pose.r_foot, 0.12, leg_col, joint_r=0.055)
    # Chunky white sneakers with red trim
    cube(pose.l_foot[0], pose.l_foot[1] - 0.02, pose.l_foot[2] + 0.05, sx=0.13, sy=0.09, sz=0.22, color=0xf4f6fa)
    cube(pose.l_foot[0], pose.l_foot[1] - 0.05, pose.l_foot[2] + 0.05, sx=0.135, sy=0.03, sz=0.225, color=0xd94848)
    cube(pose.r_foot[0], pose.r_foot[1] - 0.02, pose.r_foot[2] + 0.05, sx=0.13, sy=0.09, sz=0.22, color=0xf4f6fa)
    cube(pose.r_foot[0], pose.r_foot[1] - 0.05, pose.r_foot[2] + 0.05, sx=0.135, sy=0.03, sz=0.225, color=0xd94848)

def draw_tape_strips(pose):
    for s in g.segs:
        p1 = resolve_anchor_pt(pose, s.n1, s.o1)
        p2 = resolve_anchor_pt(pose, s.n2, s.o2)
        col = s.shade
        if s.strain > 0.25:
            col = 0xff7b66 if s.strain > 0.65 else 0xffe099
        draw_seg_3d(p1, p2, 0.058, 0.024, col)

    for sc in g.falling:
        draw_seg_3d(sc.p1, sc.p2, 0.052, 0.020, 0x9aa6b5)

def draw_hud(cam_st):
    pct = int(secured_percent())
    chaos = int(g.chaos)
    tape_pct = int((g.tape / g.max_tape) * 100.0)

    # Top bar
    rect(0, 0, 320, 27, 0xc2080f1c)
    rect(0, 27, 320, 1, 0x44ffffff)

    # SECURED
    btext(f"SECURED {pct}%", 6, 3, 0x80ffb0, small=True)
    rect(6, 14, 92, 8, 0x1d2d3f)
    sw = int(90 * clamp(pct / 100.0, 0.0, 1.0))
    if sw > 0:
        rect(7, 15, sw, 6, 0x3be87a)

    # CHAOS
    chaos_col = 0xff5a52 if chaos >= 70 else 0xffc857
    btext(f"CHAOS {chaos}%", 114, 3, chaos_col, small=True)
    rect(114, 14, 92, 8, 0x381720)
    cw = int(90 * clamp(chaos / 100.0, 0.0, 1.0))
    if cw > 0:
        rect(115, 15, cw, 6, 0xff3f3f if chaos >= 70 else 0xff9f38)

    # TAPE ROLL
    tape_col = 0xff6666 if tape_pct <= 22 else 0xdce6f2
    btext(f"TAPE {tape_pct}%", 222, 3, tape_col, small=True)
    rect(222, 14, 92, 8, 0x252c36)
    tw = int(90 * clamp(tape_pct / 100.0, 0.0, 1.0))
    if tw > 0:
        rect(223, 15, tw, 6, 0xff6b6b if tape_pct <= 22 else 0xcbd5e1)

    # Turbulence banner
    if g.turb_timer > 0.0 and int(t() * 10) % 2 == 0:
        rect(96, 30, 128, 11, 0xb8103860)
        ctext("!! TURBULENCE !!", 32, 0x7ef0ff, small=True)

    # Bottom status bar (only during active play so challenge banner stays clear on over)
    if g.state == "play":
        rect(0, 205, 320, 35, 0xc2080f1c)
        bx = 8
        for k in ZONES:
            z = g.zones[k]
            zpct = 100 if z.locked else int(clamp(z.strength / 100.0, 0.0, 0.99) * 100)
            is_warn = g.surge_warn and g.surge_target == k
            bg = 0x5c1a1a if is_warn else (0x16462a if z.locked else 0x1a2638)
            rect(bx, 208, 72, 14, bg)
            col = 0xff8080 if is_warn else (0x6effa3 if z.locked else 0xd8e2ef)
            lbl = "!SURGE!" if is_warn else (f"{ZONE_LABELS[k]} OK" if z.locked else f"{ZONE_LABELS[k]} {zpct}%")
            btext(lbl, bx + 4, 211, col, small=True)
            bx += 77

    # World-space 3D surge marker
    if g.surge_warn:
        sz = g.zones[g.surge_target]
        sx, sy = world_to_screen((sz.wx, sz.wy, sz.wz), cam_st)
        sx = clamp(sx, 30, 290)
        sy = clamp(sy, 40, 194)
        if int(t() * 14) % 2 == 0:
            rect(int(sx - 24), int(sy - 8), 48, 12, 0xd0a81818)
            btext("! SURGE !", int(sx - 18), int(sy - 6), 0xfff078, small=True)

    # Floating world-space callouts
    for c in g.callouts:
        sx, sy = world_to_screen((c.pt[0], c.pt[1] + c.dy, c.pt[2]), cam_st)
        sx = clamp(sx, 36, 284)
        sy = clamp(sy, 34, 196)
        btext(c.txt, int(sx - len(c.txt) * 2), int(sy), c.col, small=True)

    if g.state == "play":
        ctext("LMB DRAG SEAT->BODY->SEAT   CROSS STRIPS TO LOCK   R: RETRY", 227, 0x9fb3cc, small=True)

    # Duct-tape crosshair
    mx = int(clamp(mouse_x(), 0, 319))
    my = int(clamp(mouse_y(), 0, 239))
    ccol = 0xffffff if g.drawing else 0xc4d4e8
    rect(mx - 5, my - 1, 11, 2, ccol)
    rect(mx - 1, my - 5, 2, 11, ccol)
    if g.drawing:
        rect(mx - 7, my - 7, 14, 14, 0x44ffffff)

def _draw():
    cls(0x16243a)
    fog(0x142238, 4.6, 11.5)
    light(0.28, 0.86, 0.72, 0.54)

    now = t()
    cam_st = get_camera_state(now)
    eye, tgt, fov, fwd, right, up = cam_st
    cam(eye[0], eye[1], eye[2], tgt[0], tgt[1], tgt[2], fov)

    pose = compute_pose(now)
    draw_cabin(now)
    draw_anchor_guides()
    draw_passenger(now, pose)
    draw_tape_strips(pose)

    if g.state == "title":
        rect(28, 6, 264, 34, 0xc809101e)
        rect(28, 6, 264, 2, 0xdce4ee)
        rect(28, 38, 264, 2, 0xdce4ee)
        ctext("FLIGHT 404: DUCT TAPE", 11, 0xffdc64)
        ctext("RESTRAIN THE UNRULY PASSENGER!", 27, 0xe4eefb, small=True)

        rect(16, 203, 288, 31, 0xc809101e)
        ctext("DRAG TAPE FROM SEAT ACROSS BODY & CROSS-BRACE!", 207, 0xb7cbe4, small=True)
        if int(now * 2.5) % 2 == 0:
            ctext("CLICK OR PRESS SPACE TO BOARD", 219, 0x7eff9a)
        return

    if g.state == "verb":
        ui_verb_flash("TAPE IT!", "RESTRAIN THE PASSENGER!", g.verb_t / 0.9)
        return

    if g.state == "play":
        draw_hud(cam_st)
        return

    draw_hud(cam_st)
    rect(34, 52, 252, 128, 0xe00a1120)
    border = 0x5eff99 if g.won else 0xff5a5a
    rect(34, 52, 252, 2, border)
    rect(34, 178, 252, 2, border)

    headline = "PASSENGER SECURED!" if g.won else "PASSENGER BROKE LOOSE!"
    ctext(headline, 64, border)
    ctext(g.end_reason.upper(), 84, 0xdbe6f5, small=True)
    ctext(f"SCORE: {g.score}", 104, 0xffdc64)
    if not challenge_mode():
        ctext(f"BEST:  {g.best}", 122, 0x9fc2e6, small=True)
        ctext("SPACE / R / CLICK TO FLY AGAIN", 154, 0xffffff, small=True)
