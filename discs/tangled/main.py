# TANGLED
# Unplug the tangled router cables from TOP to BOTTOM without snagging!
# Pulling a wire pinned under another tightens the knot. Three snags = Rat's Nest!
# Built by dingle.
#
# Controls:
#   Mouse: Hover to trace a cable, Left-Click to unplug it
#          Right-Drag / Scroll / [PEEK] button to tilt & peek under crossings
#   Keyboard/Pad: Left/Right select cable, Z/Space/Enter unplug,
#                 Hold X/K or Up/Down to tilt low-angle peek view
import math
from pyx_ui import ui_verb_flash
from pyx_score import endurance_score, fmt_detail

# ---------- constants ----------
MAX_SNAGS = 3
MAT_Y = 0.05
BASE_CABLE_Y = 0.105
CABLE_THICK = 0.088
ARCH_CLEAR = 0.168
ROUTER_Z = -2.25
ROUTER_PORT_Z = -1.52
ROUTER_PORT_Y = 0.33
PATCH_Z = 2.05
PATCH_PORT_Z = 1.73
PATCH_PORT_Y = 0.21
SIDE_X = 3.18
SIDE_PORT_X = 2.84
SIDE_PORT_Y = 0.22
N_SAMPLES = 16

# High-contrast cable color palette: (name, main_hex, hi_hex, plug_hex)
CABLE_PALETTE = [
    ("RED",     0xef4444, 0xff8078, 0xc82828),
    ("CYAN",    0x22d3ee, 0x8ef4ff, 0x109ab0),
    ("YELLOW",  0xfacc15, 0xfff078, 0xc89a0c),
    ("GREEN",   0x34d366, 0x88ffaa, 0x1e9846),
    ("ORANGE",  0xf97316, 0xffaa60, 0xc44e0c),
    ("MAGENTA", 0xe848c4, 0xff98ec, 0xb02892),
    ("BLUE",    0x4882ff, 0x94bcff, 0x2654c8),
    ("WHITE",   0xe6ecf4, 0xffffff, 0xa8b4c4),
    ("LIME",    0xa3e635, 0xd8ff84, 0x74ae18),
    ("CORAL",   0xfb7185, 0xffb0bc, 0xc84458),
    ("PURPLE",  0xa855f7, 0xd4a4ff, 0x7a32c4),
    ("TEAL",    0x2dd4bf, 0x86ffee, 0x189a8a),
]

# Escalating server racks (Rack 1..8 campaign, then Endless Night Shift!)
RACK_DEFS = [
    # name, cables, loops, sides, router_col, trim_col
    ("HOME WI-FI",    4, 0, 0, 0x4a78b8, 0x284878),
    ("DORM ROUTER",   5, 0, 0, 0xc8c2b2, 0x8c8678),
    ("OFFICE SWITCH", 6, 1, 0, 0x3a9894, 0x206462),
    ("LAN PARTY",     7, 1, 1, 0xc8464c, 0x7a242a),
    ("BASEMENT HUB",  8, 1, 2, 0x7c8a9e, 0x4c5666),
    ("IT CLOSET",     9, 2, 2, 0x446898, 0x284266),
    ("SERVER RACK",  10, 2, 3, 0x566478, 0x323b48),
    ("THE CORE",     12, 2, 4, 0xd0923c, 0x885a1c),
]

# Detect optional mouse & keyboard APIs cleanly
try:
    mouse_x()
    HAS_MOUSE = True
except NameError:
    HAS_MOUSE = False

try:
    keyp("enter")
    HAS_KEY = True
except NameError:
    HAS_KEY = False


class Obj:
    pass


g = Obj()
g.best_score = 0
g.best_rack = 0


# ---------- math helpers ----------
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


def hypot2(dx, dy):
    return math.sqrt(dx * dx + dy * dy)


def rand_range(a, b):
    return a + rnd(b - a)


def rand_int(lo, hi):
    return lo + int(rnd(hi - lo + 1))


def v_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def v_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def v_norm(v):
    m = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if m < 1e-6:
        return (0.0, 0.0, -1.0)
    return (v[0] / m, v[1] / m, v[2] / m)


def world_to_screen(wx, wy, wz):
    pos = g.cam_pos
    tgt = g.cam_tgt
    fov = g.cam_fov
    fwd = v_norm(v_sub(tgt, pos))
    right = v_norm(v_cross(fwd, (0.0, 1.0, 0.0)))
    up = v_cross(right, fwd)
    rel = (wx - pos[0], wy - pos[1], wz - pos[2])
    z = v_dot(rel, fwd)
    if z <= 0.05:
        return None
    half_h = math.tan(math.radians(fov) * 0.5)
    half_w = half_h * (320.0 / 240.0)
    nx = v_dot(rel, right) / (z * half_w)
    ny = v_dot(rel, up) / (z * half_h)
    return ((nx + 1.0) * 160.0, (1.0 - ny) * 120.0, z)


def seg_intersect_2d(ax, az, bx, bz, cx, cz, dx, dz):
    # Returns (t, u, ix, iz, sin_ang) if segment AB crosses CD strictly inside, else None
    r_x = bx - ax
    r_z = bz - az
    s_x = dx - cx
    s_z = dz - cz
    denom = r_x * s_z - r_z * s_x
    if abs(denom) < 1e-6:
        return None
    qpx = cx - ax
    qpz = cz - az
    t = (qpx * s_z - qpz * s_x) / denom
    u = (qpx * r_z - qpz * r_x) / denom
    if t <= 0.001 or t >= 0.999 or u <= 0.001 or u >= 0.999:
        return None
    lr = math.sqrt(r_x * r_x + r_z * r_z)
    ls = math.sqrt(s_x * s_x + s_z * s_z)
    if lr < 1e-5 or ls < 1e-5:
        return None
    sin_ang = abs(denom) / (lr * ls)
    return (t, u, ax + t * r_x, az + t * r_z, sin_ang)


def pt_seg_dist_2d(px, py, ax, ay, bx, by):
    vx = bx - ax
    vy = by - ay
    wx = px - ax
    wy = py - ay
    vv = vx * vx + vy * vy
    if vv < 1e-6:
        return math.sqrt(wx * wx + wy * wy)
    f = clamp((wx * vx + wy * vy) / vv, 0.0, 1.0)
    dx = px - (ax + vx * f)
    dy = py - (ay + vy * f)
    return math.sqrt(dx * dx + dy * dy)


def seg_angles(dx, dy, dz, length):
    # Matches Renderer::prim() MatrixRotateXYZ({rx, -ry, 0}) aligning local +Z to (dx, dy, dz)
    if length < 1e-6:
        return (0.0, 0.0)
    ux = dx / length
    uy = dy / length
    uz = dz / length
    ry = math.degrees(math.asin(clamp(-ux, -1.0, 1.0)))
    if abs(uy) < 1e-6 and abs(uz) < 1e-6:
        rx = 0.0
    else:
        rx = math.degrees(math.atan2(-uy, uz))
    return (rx, ry)


def tint_color(hex_c, mult):
    r = clamp(int(((hex_c >> 16) & 255) * mult), 0, 255)
    gr = clamp(int(((hex_c >> 8) & 255) * mult), 0, 255)
    b = clamp(int((hex_c & 255) * mult), 0, 255)
    return (r << 16) | (gr << 8) | b


def mix_color(c1, c2, f):
    f = clamp(f, 0.0, 1.0)
    r = int(((c1 >> 16) & 255) * (1.0 - f) + ((c2 >> 16) & 255) * f)
    gr = int(((c1 >> 8) & 255) * (1.0 - f) + ((c2 >> 8) & 255) * f)
    b = int((c1 & 255) * (1.0 - f) + (c2 & 255) * f)
    return (r << 16) | (gr << 8) | b


def shuffle_list(items):
    a = list(items)
    for i in range(len(a) - 1, 0, -1):
        j = int(rnd(i + 1))
        a[i], a[j] = a[j], a[i]
    return a


# ---------- port & tangle generator ----------
def make_port(kind, idx, x, y, z, nx, nz, label):
    p = Obj()
    p.kind = kind
    p.idx = idx
    p.x = x
    p.y = y
    p.z = z
    p.nx = nx
    p.nz = nz
    p.label = label
    p.cable = None
    return p


def build_ports(num_router, num_patch, use_sides):
    router_ports = []
    if num_router <= 1:
        xs = [0.0]
    else:
        span = min(4.8, 0.56 * (num_router - 1))
        xs = [-span * 0.5 + span * i / (num_router - 1) for i in range(num_router)]
    for i, x in enumerate(xs):
        router_ports.append(make_port("router", i, x, ROUTER_PORT_Y, ROUTER_PORT_Z, 0.0, 1.0, "P" + str(i + 1)))

    patch_ports = []
    if num_patch <= 1:
        pxs = [0.0]
    else:
        pspan = min(4.8, 0.56 * (num_patch - 1))
        pxs = [-pspan * 0.5 + pspan * i / (num_patch - 1) for i in range(num_patch)]
    for i, x in enumerate(pxs):
        patch_ports.append(make_port("patch", i, x, PATCH_PORT_Y, PATCH_PORT_Z, 0.0, -1.0, "J" + str(i + 1)))

    side_ports = []
    if use_sides:
        zs = [-0.62, 0.10, 0.82]
        for i, z in enumerate(zs):
            side_ports.append(make_port("left", i, -SIDE_PORT_X, SIDE_PORT_Y, z, 1.0, 0.0, "L" + str(i + 1)))
        for i, z in enumerate(zs):
            side_ports.append(make_port("right", i, SIDE_PORT_X, SIDE_PORT_Y, z, -1.0, 0.0, "R" + str(i + 1)))
    return router_ports, patch_ports, side_ports


def sample_bezier_xz(p0, p1, p2, p3, n_samples):
    pts = []
    for k in range(n_samples + 1):
        u = k / float(n_samples)
        iu = 1.0 - u
        b0 = iu * iu * iu
        b1 = 3.0 * iu * iu * u
        b2 = 3.0 * iu * u * u
        b3 = u * u * u
        x = b0 * p0[0] + b1 * p1[0] + b2 * p2[0] + b3 * p3[0]
        z = b0 * p0[1] + b1 * p1[1] + b2 * p2[1] + b3 * p3[1]
        pts.append((x, z))
    return pts


def make_candidate_path(pa, pb, sway_a, sway_b, depth_bias):
    # Start slightly outside each socket so plugs emerge cleanly along port normal
    ax = pa.x + pa.nx * 0.16
    az = pa.z + pa.nz * 0.16
    bx = pb.x + pb.nx * 0.16
    bz = pb.z + pb.nz * 0.16

    if pa.kind == "router" and pb.kind == "router":
        # U-loop jumper arcing out across the ESD mat and looping back to the router
        mid_x = (ax + bx) * 0.5
        loop_z = clamp(depth_bias, -0.15, 1.35)
        spread = max(0.55, abs(bx - ax) * 0.35)
        p1 = (clamp(ax + sway_a * 0.7 - (0.35 if ax < bx else -0.35) * 0.4, -2.55, 2.55), loop_z + sway_b * 0.25)
        p2 = (clamp(bx + sway_b * 0.7 + (0.35 if ax < bx else -0.35) * 0.4, -2.55, 2.55), loop_z - sway_a * 0.25)
        if abs(p1[0] - p2[0]) < spread * 0.5:
            p1 = (clamp(mid_x - spread * 0.6, -2.55, 2.55), p1[1])
            p2 = (clamp(mid_x + spread * 0.6, -2.55, 2.55), p2[1])
    elif pb.kind in ("left", "right"):
        # Router port down and sweeping into a side mini-switch
        lead_a = rand_range(0.85, 1.65)
        lead_b = rand_range(0.85, 1.65)
        p1 = (clamp(ax + sway_a, -2.50, 2.50), clamp(az + pa.nz * lead_a + depth_bias * 0.35, -1.10, 1.25))
        p2 = (clamp(bx + pb.nx * lead_b, -2.40, 2.40), clamp(bz + sway_b, -1.05, 1.35))
    else:
        # Router port -> Front Patch Bar
        lead_a = rand_range(0.80, 1.55)
        lead_b = rand_range(0.80, 1.55)
        p1 = (clamp(ax + sway_a, -2.55, 2.55), clamp(az + pa.nz * lead_a + depth_bias * 0.25, -1.05, 1.15))
        p2 = (clamp(bx + sway_b, -2.55, 2.55), clamp(bz + pb.nz * lead_b - depth_bias * 0.25, -1.05, 1.15))

    return sample_bezier_xz((ax, az), p1, p2, (bx, bz), N_SAMPLES)


def eval_candidate(pts, existing_cables, existing_crossings, min_sin, min_cross_dist, min_near_dist):
    n = len(pts) - 1
    c_minx = 999.0
    c_maxx = -999.0
    c_minz = 999.0
    c_maxz = -999.0
    for k in range(n + 1):
        x, z = pts[k]
        if 0 < k < n and (x < -2.72 or x > 2.72 or z < -1.42 or z > 1.62):
            return None
        if x < c_minx:
            c_minx = x
        if x > c_maxx:
            c_maxx = x
        if z < c_minz:
            c_minz = z
        if z > c_maxz:
            c_maxz = z

    for i in range(n):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        ab_minx = ax if ax < bx else bx
        ab_maxx = bx if ax < bx else ax
        ab_minz = az if az < bz else bz
        ab_maxz = bz if az < bz else az
        for j in range(i + 2, n):
            cx, cz = pts[j]
            dx, dz = pts[j + 1]
            if ab_maxx < (cx if cx < dx else dx) or ab_minx > (dx if cx < dx else cx):
                continue
            if ab_maxz < (cz if cz < dz else dz) or ab_minz > (dz if cz < dz else cz):
                continue
            if seg_intersect_2d(ax, az, bx, bz, cx, cz, dx, dz) is not None:
                return None

    hits = []
    crossed_ids = {}
    pad = min_near_dist + 0.02
    for other in existing_cables:
        if c_maxx + pad < other.minx or c_minx - pad > other.maxx:
            continue
        if c_maxz + pad < other.minz or c_minz - pad > other.maxz:
            continue
        opts = other.pts_xz
        on = len(opts) - 1
        cable_hits = 0
        for i in range(n):
            ax, az = pts[i]
            bx, bz = pts[i + 1]
            ab_minx = ax if ax < bx else bx
            ab_maxx = bx if ax < bx else ax
            ab_minz = az if az < bz else bz
            ab_maxz = bz if az < bz else az
            if ab_maxx < other.minx or ab_minx > other.maxx or ab_maxz < other.minz or ab_minz > other.maxz:
                continue
            for j in range(on):
                cx, cz = opts[j]
                dx, dz = opts[j + 1]
                if ab_maxx < (cx if cx < dx else dx) or ab_minx > (dx if cx < dx else cx):
                    continue
                if ab_maxz < (cz if cz < dz else dz) or ab_minz > (dz if cz < dz else cz):
                    continue
                res = seg_intersect_2d(ax, az, bx, bz, cx, cz, dx, dz)
                if res is not None:
                    t_s, u_s, ix, iz, sin_ang = res
                    u_self = (i + t_s) / float(n)
                    u_other = (j + u_s) / float(on)
                    if u_self < 0.09 or u_self > 0.91 or u_other < 0.09 or u_other > 0.91:
                        return None
                    if sin_ang < min_sin:
                        return None
                    for ex, ez in existing_crossings:
                        if hypot2(ix - ex, iz - ez) < min_cross_dist:
                            return None
                    for h in hits:
                        if hypot2(ix - h[3], iz - h[4]) < min_cross_dist:
                            return None
                    hits.append((other, u_self, u_other, ix, iz, sin_ang))
                    crossed_ids[other.id] = True
                    cable_hits += 1
        if cable_hits == 0 and min_near_dist > 0.0:
            for i in range(2, n - 1, 2):
                px, pz = pts[i]
                for j in range(2, on - 1, 2):
                    if hypot2(px - opts[j][0], pz - opts[j][1]) < min_near_dist:
                        return None
    return (hits, len(crossed_ids), c_minx, c_maxx, c_minz, c_maxz)


def compute_cable_heights(cables):
    # Compute realistic resting heights + smooth raised-cosine arches over every crossing
    for c in cables:
        ys = []
        n = len(c.pts_xz) - 1
        for k in range(n + 1):
            u = k / float(n)
            y = BASE_CABLE_Y + 0.008 * (c.layer % 3)
            # Smoothly rise into the plug height at start and end
            if u < 0.16:
                f = smoothstep(1.0 - u / 0.16)
                y = lerp(y, c.pa.y, f)
            elif u > 0.84:
                f = smoothstep((u - 0.84) / 0.16)
                y = lerp(y, c.pb.y, f)
            ys.append(y)
        c.ys = ys

    # Iterative bottom-to-top relaxation so every over-cable clears every under-cable cleanly
    for _pass in range(3):
        for c in cables:
            n = len(c.ys) - 1
            for cr in c.crossings_over:
                other = cr.under
                # Sample lower cable height at cr.u_under
                fo = cr.u_under * (len(other.ys) - 1)
                io = clamp(int(fo), 0, len(other.ys) - 2)
                y_under = lerp(other.ys[io], other.ys[io + 1], fo - io)

                # Sample our current height at cr.u_over
                fs = cr.u_over * n
                iseg = clamp(int(fs), 0, n - 1)
                y_self = lerp(c.ys[iseg], c.ys[iseg + 1], fs - iseg)

                target_y = min(1.18, y_under + ARCH_CLEAR)
                need = target_y - y_self
                if need > 0.002:
                    arch_w = 0.17
                    for k in range(1, n):
                        u = k / float(n)
                        d = abs(u - cr.u_over)
                        if d < arch_w:
                            bump = 0.5 * (1.0 + math.cos(math.pi * d / arch_w))
                            c.ys[k] = min(1.20, c.ys[k] + need * bump)

    # Record exact 3D crossing coordinates for shadows, sparks, and snag rings
    for c in cables:
        n = len(c.ys) - 1
        for cr in c.crossings_over:
            fo = cr.u_under * (len(cr.under.ys) - 1)
            io = clamp(int(fo), 0, len(cr.under.ys) - 2)
            cr.y_under = lerp(cr.under.ys[io], cr.under.ys[io + 1], fo - io)
            fs = cr.u_over * n
            iseg = clamp(int(fs), 0, n - 1)
            cr.y_over = lerp(c.ys[iseg], c.ys[iseg + 1], fs - iseg)


def cache_cable_segments(c):
    # Precompute static segment transforms for blazing-fast rendering
    segs = []
    pts = c.pts_xz
    ys = c.ys
    n = len(pts) - 1
    for k in range(n):
        ax, az = pts[k]
        ay = ys[k]
        bx, bz = pts[k + 1]
        by = ys[k + 1]
        dx = bx - ax
        dy = by - ay
        dz = bz - az
        length = math.sqrt(dx * dx + dy * dy + dz * dz)
        rx, ry = seg_angles(dx, dy, dz, length)
        segs.append((
            (ax + bx) * 0.5,
            (ay + by) * 0.5,
            (az + bz) * 0.5,
            length + 0.036,
            rx,
            ry,
        ))
    c.segs = segs


def pick_cable_candidate(layer, ctype, free_r, free_p, free_s, cables, existing_cross_pts):
    passes = [
        (18, 0.42, 0.38, 0.13),
        (12, 0.30, 0.26, 0.06),
        (8, 0.18, 0.16, 0.0),
    ]
    for tries, min_sin, min_cd, min_nd in passes:
        best_cand = None
        best_score = -9999.0
        for _t in range(tries):
            pa = free_r[int(rnd(len(free_r)))]
            if ctype == "loop":
                pb = free_r[int(rnd(len(free_r)))]
                if pb is pa or abs(pb.x - pa.x) < 0.75:
                    continue
            elif ctype == "side":
                pb = free_s[int(rnd(len(free_s)))]
            else:
                pb = free_p[int(rnd(len(free_p)))]

            sway_a = rand_range(-1.45, 1.45)
            sway_b = rand_range(-1.45, 1.45)
            if ctype == "patch" and abs(pa.x - pb.x) < 0.6 and layer > 0:
                sway_a = rand_range(0.7, 1.55) * (1.0 if rnd(1.0) < 0.5 else -1.0)
            depth_bias = rand_range(-0.10, 1.20) if ctype == "loop" else rand_range(-0.8, 0.8)

            pts = make_candidate_path(pa, pb, sway_a, sway_b, depth_bias)
            res = eval_candidate(pts, cables, existing_cross_pts, min_sin, min_cd, min_nd)
            if res is None:
                continue
            hits, n_unique, c_minx, c_maxx, c_minz, c_maxz = res
            target_c = 0 if layer == 0 else min(3, max(1, layer // 2 + 1))
            sc = 10.0 - abs(n_unique - target_c) * 3.0 + len(hits) * 1.4
            if layer > 0 and n_unique == 0:
                sc -= 14.0
            for h in hits:
                sc += h[5] * 2.2
            sc += abs(pa.x - pb.x) * 0.45
            if sc > best_score:
                best_score = sc
                best_cand = (pa, pb, pts, hits, c_minx, c_maxx, c_minz, c_maxz)
                if (layer == 0 and sc >= 10.5) or (layer > 0 and n_unique >= 1 and sc >= 14.2):
                    break
        if best_cand is not None:
            return best_cand

    pa = free_r[0]
    if ctype == "loop" and len(free_r) >= 2:
        pb = free_r[1]
    elif ctype == "side" and free_s:
        pb = free_s[0]
    elif free_p:
        pb = free_p[0]
    else:
        return None
    pts = make_candidate_path(pa, pb, 0.0, 0.0, 0.4)
    res = eval_candidate(pts, cables, [], 0.05, 0.05, 0.0)
    if res is not None:
        hits, _, c_minx, c_maxx, c_minz, c_maxz = res
    else:
        hits = []
        c_minx, c_maxx, c_minz, c_maxz = -3.0, 3.0, -2.0, 2.0
    return (pa, pb, pts, hits, c_minx, c_maxx, c_minz, c_maxz)


def make_cable_obj(layer, ctype, pal, chosen, all_crossings, existing_cross_pts):
    pa, pb, pts, hits, c_minx, c_maxx, c_minz, c_maxz = chosen
    c = Obj()
    c.id = layer
    c.layer = layer
    c.name = pal[0]
    c.col = pal[1]
    c.hi_col = pal[2]
    c.plug_col = pal[3]
    c.pa = pa
    c.pb = pb
    c.ctype = ctype
    c.pts_xz = pts
    c.minx = c_minx
    c.maxx = c_maxx
    c.minz = c_minz
    c.maxz = c_maxz
    c.ys = []
    c.segs = []
    c.crossings_over = []
    c.crossings_under = []
    c.state = "plugged"
    c.pull_t = 0.0
    c.snag_timer = 0.0
    c.shudder_timer = 0.0
    c.kinks = []
    c.led_phase = rnd(6.28)
    pa.cable = c
    pb.cable = c

    for other, u_self, u_other, ix, iz, sin_ang in hits:
        cr = Obj()
        cr.over = c
        cr.under = other
        cr.u_over = u_self
        cr.u_under = u_other
        cr.ix = ix
        cr.iz = iz
        cr.y_over = BASE_CABLE_Y + ARCH_CLEAR
        cr.y_under = BASE_CABLE_Y
        cr.snagged = False
        cr.snag_pulse = 0.0
        c.crossings_over.append(cr)
        other.crossings_under.append(cr)
        all_crossings.append(cr)
        existing_cross_pts.append((ix, iz))
    return c


def build_single_rack(rack_num, name, num_cables, want_loops, want_sides, router_col, trim_col, num_router, num_patch):
    use_sides = want_sides > 0
    router_ports, patch_ports, side_ports = build_ports(num_router, num_patch, use_sides)
    free_r = shuffle_list(router_ports)
    free_p = shuffle_list(patch_ports)
    free_s = shuffle_list(side_ports)
    palette = shuffle_list(CABLE_PALETTE)

    kinds = []
    for _ in range(want_loops):
        kinds.append("loop")
    for _ in range(want_sides):
        kinds.append("side")
    while len(kinds) < num_cables:
        kinds.append("patch")
    if len(kinds) > 2:
        kinds = [kinds[-1]] + shuffle_list(kinds[:-1])

    cables = []
    all_crossings = []
    existing_cross_pts = []

    for layer in range(num_cables):
        if not free_r:
            break
        ctype = kinds[layer]
        if ctype == "loop" and len(free_r) < 2:
            ctype = "patch"
        if ctype == "side" and len(free_s) < 1:
            ctype = "patch"
        if ctype == "patch" and len(free_p) < 1:
            if len(free_s) >= 1:
                ctype = "side"
            elif len(free_r) >= 2:
                ctype = "loop"
            else:
                break

        chosen = pick_cable_candidate(layer, ctype, free_r, free_p, free_s, cables, existing_cross_pts)
        if chosen is None:
            continue
        pa, pb = chosen[0], chosen[1]
        free_r.remove(pa)
        if pb in free_r:
            free_r.remove(pb)
        elif pb in free_p:
            free_p.remove(pb)
        elif pb in free_s:
            free_s.remove(pb)

        c = make_cable_obj(layer, ctype, palette[layer % len(palette)], chosen, all_crossings, existing_cross_pts)
        cables.append(c)

    compute_cable_heights(cables)
    for c in cables:
        cache_cable_segments(c)

    rk = Obj()
    rk.num = rack_num
    rk.name = name
    rk.router_col = router_col
    rk.trim_col = trim_col
    rk.use_sides = use_sides
    rk.router_ports = router_ports
    rk.patch_ports = patch_ports
    rk.side_ports = side_ports
    rk.cables = cables
    rk.crossings = all_crossings
    rk.snags = 0
    rk.total_cables = len(cables)
    return rk


def build_rack(rack_num):
    if rack_num <= len(RACK_DEFS):
        rdef = RACK_DEFS[rack_num - 1]
        name, num_cables, want_loops, want_sides, router_col, trim_col = rdef
    else:
        extra = rack_num - len(RACK_DEFS)
        num_cables = min(13, 10 + (extra % 4))
        want_loops = 2 + (extra % 2)
        want_sides = 3 + (extra % 2)
        tints = [
            (0x4a78b8, 0x284878),
            (0x3a9894, 0x206462),
            (0xc8464c, 0x7a242a),
            (0xd0923c, 0x885a1c),
            (0x7c62b8, 0x4a3878),
        ]
        router_col, trim_col = tints[rack_num % len(tints)]
        name = "NIGHT SHIFT #" + str(extra)

    num_router = min(10, max(6, num_cables + (1 if want_loops > 0 else 0)))
    needed_r = num_cables + want_loops
    if needed_r > num_router:
        if needed_r <= 12:
            num_router = needed_r
        else:
            num_router = 12
            want_loops = max(0, num_router - num_cables)
    num_patch = min(10, max(6, num_cables - want_loops - want_sides + 2))

    best_rack = None
    best_score = -1
    for _attempt in range(2):
        rk = build_single_rack(rack_num, name, num_cables, want_loops, want_sides, router_col, trim_col, num_router, num_patch)
        pinned = 0
        for c in rk.cables:
            if len(c.crossings_under) > 0:
                pinned += 1
        sc = len(rk.crossings) * 2 + pinned * 3
        if sc > best_score:
            best_score = sc
            best_rack = rk
        if pinned >= max(2, len(rk.cables) - 2) and len(rk.crossings) >= len(rk.cables):
            break
    return best_rack


def active_blockers(cable):
    res = []
    for cr in cable.crossings_under:
        if cr.over.state == "plugged":
            res.append(cr)
    return res


def plugged_cables():
    return [c for c in g.rack.cables if c.state == "plugged"]


# ---------- game state & flow ----------
def start_rack(rack_num, slide_in=True):
    g.rack = build_rack(rack_num)
    g.state = "play"
    g.state_t = 0.0
    g.slide_x = 9.5 if slide_in else 0.0
    g.slide_target = 0.0
    g.hovered = None
    g.kb_idx = 0
    g.combo = 0
    g.fail_t = 0.0
    g.clear_t = 0.0
    g.clear_bonus = 0
    g.popups = []
    g.first_hint = (rack_num == 1)
    if slide_in:
        sfx("slide", 0.55)


def start_new_game():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.score = 0
    g.racks_cleared = 0
    g.cam_yaw = 0.0
    g.cam_pitch = 55.0
    g.peek_toggle = False
    start_rack(1, slide_in=True)


def add_popup(txt, wx, wy, wz, col, dur=0.95):
    p = Obj()
    p.txt = txt
    p.x = wx
    p.y = wy
    p.z = wz
    p.col = col
    p.t = 0.0
    p.dur = dur
    g.popups.append(p)


def try_pull_cable(c):
    if c is None or c.state != "plugged":
        return
    g.first_hint = False
    blockers = active_blockers(c)
    if len(blockers) == 0:
        # CLEAN UNPLUG!
        c.state = "pulling"
        c.pull_t = 0.0
        g.combo += 1
        pts = 100 + min(g.combo - 1, 6) * 25
        g.score += pts
        if g.score > g.best_score:
            g.best_score = g.score

        sfx("unplug_click", 0.85)
        chime_idx = clamp(g.combo, 1, 6)
        sfx("pull_" + str(chime_idx), 0.72)
        burst("unplug_pop", c.pa.x + g.slide_x, c.pa.y, c.pa.z + 0.14, 1.0)
        if c.ctype == "loop":
            burst("unplug_pop", c.pb.x + g.slide_x, c.pb.y, c.pb.z + 0.14, 0.85)

        # Clear any snag rings this cable was pinning down
        for cr in c.crossings_over:
            cr.snagged = False

        # Floating score popup
        mid = c.pts_xz[len(c.pts_xz) // 2]
        mid_y = c.ys[len(c.ys) // 2] + 0.25
        label = "+" + str(pts)
        if g.combo >= 3:
            label = "x" + str(g.combo) + " +" + str(pts)
        add_popup(label, mid[0] + g.slide_x, mid_y, mid[1], 0x68ffaa, 0.85)

        # Check if all cables on this rack are now cleared!
        if len(plugged_cables()) == 0:
            g.state = "cleared"
            g.clear_t = 0.0
            g.racks_cleared += 1
            if g.rack.num > g.best_rack:
                g.best_rack = g.rack.num
            g.clear_bonus = 500 if g.rack.snags == 0 else (200 if g.rack.snags == 1 else 100)
            g.score += g.clear_bonus
            if g.score > g.best_score:
                g.best_score = g.score
            sfx("rack_clear", 0.85)
            burst("clear_burst", g.slide_x, 0.55, ROUTER_Z + 0.5, 1.25)
            burst("clear_burst", g.slide_x - 1.5, 0.45, ROUTER_Z + 0.5, 0.95)
            burst("clear_burst", g.slide_x + 1.5, 0.45, ROUTER_Z + 0.5, 0.95)
    else:
        # SNAGGED! Cable is pinned under another cable -> tightens the knot!
        g.rack.snags += 1
        g.combo = 0
        c.snag_timer = 0.58
        g.shake = 0.26
        sfx("snag", 0.88)

        # Mark blocking crossings as visibly SNAGGED + kink the trapped cable!
        for cr in blockers:
            cr.snagged = True
            cr.snag_pulse = 1.0
            cr.over.shudder_timer = 0.48
            burst("snag_spark", cr.ix + g.slide_x, cr.y_over + 0.04, cr.iz, 1.0)
            # Add a subtle visual kink pulls sideways at the crossing
            ang = rnd(math.pi * 2.0)
            c.kinks.append((cr.u_under, math.cos(ang) * 0.11, math.sin(ang) * 0.11))

        first_cr = blockers[0]
        add_popup("SNAGGED!", first_cr.ix + g.slide_x, first_cr.y_over + 0.32, first_cr.iz, 0xff5848, 1.05)

        if g.rack.snags >= MAX_SNAGS:
            # RAT'S NEST FAILURE!
            g.state = "failed"
            g.state_t = 0.0
            g.fail_t = 0.0
            g.shake = 0.45
            sfx("tangle_fail", 0.90)
            burst("smoke_puff", g.slide_x, 0.55, ROUTER_Z + 0.3, 1.3)
            burst("snag_spark", g.slide_x - 0.8, 0.45, 0.0, 1.2)
            burst("snag_spark", g.slide_x + 0.8, 0.45, 0.0, 1.2)
            if challenge_mode():
                sc = endurance_score(g.score, 14000.0)
                challenge_submit(sc, fmt_detail(str(g.racks_cleared) + " RACKS"))


# ---------- lifecycle ----------
def _init():
    g.state = "title"  # title | play | cleared | failed
    g.state_t = 0.0
    g.score = 0
    g.racks_cleared = 0
    g.rack = build_rack(3)  # Show a lively 6-cable tangle on the title screen!
    g.slide_x = 0.0
    g.slide_target = 0.0
    g.hovered = None
    g.last_hovered_id = -1
    g.input_mode = "mouse"
    g.last_mx = -1.0
    g.last_my = -1.0
    g.kb_idx = 0
    g.combo = 0
    g.shake = 0.0
    g.fail_t = 0.0
    g.clear_t = 0.0
    g.clear_bonus = 0
    g.popups = []
    g.first_hint = True

    # Camera orbit/peek state
    g.cam_yaw = 0.0
    g.cam_pitch = 55.0
    g.cur_yaw = 0.0
    g.cur_pitch = 55.0
    g.peek_toggle = False
    g.dragging = False
    g.drag_x = 0.0
    g.drag_y = 0.0
    g.cam_pos = (0.0, 5.2, 4.0)
    g.cam_tgt = (0.0, 0.15, 0.0)
    g.cam_fov = 52.0
    g.peek_btn_rect = (256, 222, 60, 15)
    g.verb_t = 0.0

    music("bgm", 0.38)
    if challenge_mode():
        start_new_game()
        g.state = "verb"
        g.verb_t = 0.0


def update_camera(d):
    if g.state == "title":
        ang = t() * 0.28
        g.cam_pos = (math.sin(ang) * 4.2, 3.65 + math.sin(t() * 0.6) * 0.25, math.cos(ang) * 1.4 + 3.85)
        g.cam_tgt = (0.0, 0.22, -0.15)
        g.cam_fov = 50.0
        return

    peeking = g.peek_toggle or btn(5)

    # Mouse right-drag orbit & scroll wheel tilt
    if HAS_MOUSE:
        mx = mouse_x()
        my = mouse_y()
        if mouse_btn(1):
            if not g.dragging:
                g.dragging = True
                g.drag_x = mx
                g.drag_y = my
            else:
                g.cam_yaw = clamp(g.cam_yaw + (mx - g.drag_x) * 0.42, -52.0, 52.0)
                g.cam_pitch = clamp(g.cam_pitch + (my - g.drag_y) * 0.32, 22.0, 74.0)
                g.drag_x = mx
                g.drag_y = my
        else:
            g.dragging = False
        wh = mouse_wheel()
        if abs(wh) > 0.01:
            g.cam_pitch = clamp(g.cam_pitch - wh * 6.0, 22.0, 74.0)

    # Keyboard Up/Down adjusts pitch
    if btn(2):
        g.cam_pitch = clamp(g.cam_pitch + 58.0 * d, 22.0, 74.0)
    if btn(3):
        g.cam_pitch = clamp(g.cam_pitch - 58.0 * d, 22.0, 74.0)

    # Target yaw/pitch with subtle mouse parallax or active low-peek swoop
    target_yaw = g.cam_yaw
    target_pitch = g.cam_pitch
    if peeking:
        target_pitch = 25.0
        target_yaw = clamp(g.cam_yaw + math.sin(t() * 1.35) * 18.0, -52.0, 52.0)
    elif HAS_MOUSE and not g.dragging:
        mx = mouse_x()
        my = mouse_y()
        target_yaw = clamp(g.cam_yaw + ((mx - 160.0) / 160.0) * 6.5, -54.0, 54.0)
        target_pitch = clamp(g.cam_pitch + ((my - 120.0) / 120.0) * 4.0, 22.0, 76.0)

    rate = min(1.0, d * 9.0)
    g.cur_yaw = lerp(g.cur_yaw, target_yaw, rate)
    g.cur_pitch = lerp(g.cur_pitch, target_pitch, rate)

    dist = 6.55 if not peeking else 5.85
    pr = math.radians(g.cur_pitch)
    yr = math.radians(g.cur_yaw)
    horiz = math.cos(pr) * dist
    cx = math.sin(yr) * horiz
    cy = 0.25 + math.sin(pr) * dist
    cz = 0.05 + math.cos(yr) * horiz

    # Camera micro-shake on snags
    sx = 0.0
    sy = 0.0
    if g.shake > 0.0:
        amp = g.shake * 0.42
        sx = (rnd(2.0) - 1.0) * amp
        sy = (rnd(2.0) - 1.0) * amp

    g.cam_pos = (cx + sx, cy + sy, cz)
    g.cam_tgt = (sx * 0.4, 0.18 + sy * 0.4, -0.08)
    g.cam_fov = 49.0 if not peeking else 45.0


def pick_cable_mouse(mx, my):
    # Project every plugged cable's segments & plugs to 2D screen space; prefer top wire at crossings!
    candidates = []
    sx_off = g.slide_x
    for c in g.rack.cables:
        if c.state != "plugged":
            continue
        best_d = 999.0
        best_z = 999.0
        pts = c.pts_xz
        ys = c.ys
        prev_sp = None
        for k in range(len(pts)):
            sp = world_to_screen(pts[k][0] + sx_off, ys[k], pts[k][1])
            if sp is not None and prev_sp is not None:
                dist = pt_seg_dist_2d(mx, my, prev_sp[0], prev_sp[1], sp[0], sp[1])
                if dist < best_d:
                    best_d = dist
                    best_z = (prev_sp[2] + sp[2]) * 0.5
            prev_sp = sp
        # Also test plug heads directly so clicking the RJ45 connector feels super responsive!
        for p in (c.pa, c.pb):
            sp = world_to_screen(p.x + sx_off + p.nx * 0.08, p.y, p.z + p.nz * 0.08)
            if sp is not None:
                dist = hypot2(mx - sp[0], my - sp[1]) * 0.85
                if dist < best_d:
                    best_d = dist
                    best_z = sp[2]
        if best_d <= 12.0:
            candidates.append((c, best_d, best_z))

    if not candidates:
        return None
    # Find closest hit distance; among wires nearly tied in 2D (at a crossing), pick the TOP layer!
    min_d = candidates[0][1]
    for item in candidates:
        if item[1] < min_d:
            min_d = item[1]
    near = [item for item in candidates if item[1] <= min_d + 4.8]
    # Highest layer is physically ON TOP at every crossing
    best = near[0]
    for item in near[1:]:
        if item[0].layer > best[0].layer:
            best = item
    return best[0]


def in_rect(px, py, r):
    return r[0] <= px <= r[0] + r[2] and r[1] <= py <= r[1] + r[3]


def _update():
    d = min(dt(), 0.05)
    g.state_t += d
    if g.shake > 0.0:
        g.shake = max(0.0, g.shake - d)

    # Slide workbench rack smoothly
    g.slide_x = lerp(g.slide_x, g.slide_target, min(1.0, d * 8.5))

    # Update cable animations & snag timers
    for c in g.rack.cables:
        if c.state == "pulling":
            c.pull_t += d * 2.65
            if c.pull_t >= 1.0:
                c.state = "gone"
        if c.snag_timer > 0.0:
            c.snag_timer = max(0.0, c.snag_timer - d)
        if c.shudder_timer > 0.0:
            c.shudder_timer = max(0.0, c.shudder_timer - d)

    for cr in g.rack.crossings:
        if cr.snag_pulse > 0.0:
            cr.snag_pulse = max(0.0, cr.snag_pulse - d * 2.0)

    # Update floating popups
    alive_pop = []
    for p in g.popups:
        p.t += d
        p.y += d * 0.65
        if p.t < p.dur:
            alive_pop.append(p)
    g.popups = alive_pop

    update_camera(d)

    confirm_press = btnp(4) or (HAS_KEY and (keyp("enter") or keyp("space")))
    click_press = HAS_MOUSE and mouse_btnp(0)

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "play"
            g.state_t = 0.0
        return

    if g.state == "title":
        if confirm_press or click_press:
            sfx("pull_3", 0.7)
            start_new_game()
        return

    if g.state == "cleared":
        g.clear_t += d
        if g.clear_t > 1.25:
            g.slide_target = -9.5
        if g.clear_t > 1.75 or (g.clear_t > 0.45 and (confirm_press or click_press)):
            start_rack(g.rack.num + 1, slide_in=True)
        return

    if g.state == "failed":
        g.fail_t = min(1.0, g.fail_t + d * 2.2)
        if g.fail_t < 0.95 and rnd(1.0) < d * 6.0:
            burst("smoke_puff", g.slide_x + rand_range(-1.4, 1.4), 0.45, ROUTER_Z + 0.4, 0.85)
        if not challenge_mode() and g.state_t > 0.55:
            if btnp(5):
                g.state = "title"
                g.rack = build_rack(3)
                g.slide_x = 0.0
                g.slide_target = 0.0
                return
            if confirm_press or click_press:
                start_rack(g.rack.num, slide_in=True)
        return

    # ---------- active play input ----------
    if HAS_MOUSE:
        mx = mouse_x()
        my = mouse_y()
        if abs(mx - g.last_mx) > 0.8 or abs(my - g.last_my) > 0.8:
            g.input_mode = "mouse"
            g.last_mx = mx
            g.last_my = my

        # Check clickable [PEEK] button in bottom-right HUD
        if click_press and in_rect(mx, my, g.peek_btn_rect):
            g.peek_toggle = not g.peek_toggle
            sfx("hover", 0.6)
            return

    if btnp(0) or btnp(1):
        g.input_mode = "kb"
        avail = sorted(plugged_cables(), key=lambda cc: cc.pa.x)
        if avail:
            if btnp(0):
                g.kb_idx = (g.kb_idx - 1) % len(avail)
            else:
                g.kb_idx = (g.kb_idx + 1) % len(avail)
            sfx("hover", 0.45)

    # Determine currently hovered cable
    prev_id = g.last_hovered_id
    if g.input_mode == "mouse" and HAS_MOUSE:
        g.hovered = pick_cable_mouse(mouse_x(), mouse_y())
    else:
        avail = sorted(plugged_cables(), key=lambda cc: cc.pa.x)
        if avail:
            g.kb_idx = g.kb_idx % len(avail)
            g.hovered = avail[g.kb_idx]
        else:
            g.hovered = None

    cur_id = g.hovered.id if g.hovered is not None else -1
    if cur_id != prev_id and cur_id != -1 and g.input_mode == "mouse":
        sfx("hover", 0.35)
    g.last_hovered_id = cur_id

    # Pull on Left-Click or Z/Space/Enter
    if (click_press or confirm_press) and g.hovered is not None and abs(g.slide_x) < 0.8:
        try_pull_cable(g.hovered)


# ---------- 3D rendering ----------
def draw_rj45_plug(port, cable, sx_off, pop_dist, is_hov):
    # Chunky PSX RJ45 connector with metallic clip + colored strain-relief boot
    col = cable.hi_col if is_hov else cable.col
    boot_col = cable.hi_col if is_hov else cable.plug_col
    nx, nz = port.nx, port.nz
    px = port.x + sx_off + nx * (0.04 + pop_dist)
    py = port.y
    pz = port.z + nz * (0.04 + pop_dist)

    if abs(nz) > 0.5:
        # Facing +Z or -Z
        cube(px, py, pz, 0.21, 0.16, 0.24, 0xd8e4f0 if is_hov else 0xaab8c8, 0, 0, 0, "metal")
        cube(px, py + 0.095, pz + nz * 0.03, 0.09, 0.05, 0.15, 0xffffff if is_hov else 0xc8d4e0)
        cube(px, py, pz + nz * 0.15, 0.16, 0.13, 0.16, boot_col)
        cube(px, py + 0.01, pz + nz * 0.23, 0.11, 0.10, 0.09, col)
    else:
        # Facing +X or -X (side switch)
        cube(px, py, pz, 0.24, 0.16, 0.21, 0xd8e4f0 if is_hov else 0xaab8c8, 0, 0, 0, "metal")
        cube(px + nx * 0.03, py + 0.095, pz, 0.15, 0.05, 0.09, 0xffffff if is_hov else 0xc8d4e0)
        cube(px + nx * 0.15, py, pz, 0.16, 0.13, 0.16, boot_col)
        cube(px + nx * 0.23, py + 0.01, pz, 0.09, 0.10, 0.11, col)


def draw_router_and_ports():
    rk = g.rack
    sx_off = g.slide_x

    # Main Router Chassis
    model("router", sx_off, MAT_Y, ROUTER_Z, s=1.0, ry=0, color=rk.router_col)

    # Router front status bar / brand strip
    bar_col = 0x38ff88 if g.state == "cleared" else (0xff3838 if g.state == "failed" else rk.trim_col)
    cube(sx_off - 2.38, MAT_Y + 0.56, ROUTER_Z + 0.72, 0.55, 0.06, 0.05, bar_col)
    # Power LED on left
    pwr_col = 0xff3838 if (g.state == "failed" and int(t() * 8) % 2 == 0) else 0x44ff88
    cube(sx_off - 2.66, MAT_Y + 0.34, ROUTER_Z + 0.72, 0.08, 0.08, 0.05, pwr_col)

    # Individual RJ45 sockets & blinking Link/Activity LEDs along router front
    for p in rk.router_ports:
        px = p.x + sx_off
        # Dark recessed port cavity + metal bezel
        cube(px, p.y, p.z - 0.04, 0.28, 0.22, 0.10, 0x10131a)
        cube(px, p.y + 0.12, p.z - 0.01, 0.30, 0.03, 0.08, 0x7c8a9c)

        # Port LED above socket
        c = p.cable
        if c is not None and c.state == "plugged":
            is_hov = (g.hovered is c)
            if g.state == "failed":
                led_col = 0xff3030 if (int(t() * 10 + p.idx) % 2 == 0) else 0x601818
            elif c.snag_timer > 0.0:
                led_col = 0xff4830
            elif is_hov:
                led_col = 0xffffff if (int(t() * 14) % 2 == 0) else c.hi_col
            else:
                blink = math.sin(t() * (7.5 + (p.idx % 3) * 2.2) + c.led_phase)
                led_col = 0x48ff88 if blink > -0.35 else 0xffe048
        else:
            led_col = 0x1c222c
        cube(px, MAT_Y + 0.52, ROUTER_Z + 0.75, 0.11, 0.06, 0.04, led_col)

    # Front Patch Bar
    model("patchbar", sx_off, MAT_Y, PATCH_Z, s=1.0, ry=0, color=0xffffff)
    for p in rk.patch_ports:
        px = p.x + sx_off
        cube(px, p.y, p.z + 0.04, 0.27, 0.18, 0.09, 0x10131a)

    # Side Mini-Switches (on racks that use side ports)
    if rk.use_sides:
        model("sideswitch", sx_off - SIDE_X, MAT_Y, 0.10, s=1.0, ry=0, color=rk.router_col)
        model("sideswitch", sx_off + SIDE_X, MAT_Y, 0.10, s=1.0, ry=0, color=rk.router_col)
        for p in rk.side_ports:
            px = p.x + sx_off - p.nx * 0.04
            cube(px, p.y, p.z, 0.09, 0.18, 0.27, 0x10131a)
            led_col = 0x48ff88 if (p.cable is not None and p.cable.state == "plugged") else 0x1c222c
            cube(p.x + sx_off - p.nx * 0.12, MAT_Y + 0.36, p.z, 0.08, 0.04, 0.08, led_col)


def draw_cable(c):
    if c.state == "gone":
        return

    sx_off = g.slide_x
    is_hov = (g.hovered is c and g.state == "play")
    thick = CABLE_THICK * (1.14 if is_hov else 1.0)
    col = c.hi_col if is_hov else c.col
    if c.snag_timer > 0.0:
        flash = 0.5 + 0.5 * math.sin(c.snag_timer * 44.0)
        col = mix_color(col, 0xff3020, flash * 0.75)

    # Fast path: static plugged cable with no kinks / vibration / failure cinch
    static_ok = (
        c.state == "plugged"
        and c.snag_timer <= 0.0
        and c.shudder_timer <= 0.0
        and len(c.kinks) == 0
        and g.state != "failed"
    )

    if static_ok:
        lift = 0.018 if is_hov else 0.0
        # Draw subtle mat shadow + chunky textured cable segments
        for k, seg in enumerate(c.segs):
            mx, my, mz, slen, rx, ry = seg
            # Ambient shadow on the ESD mat
            cube(mx + sx_off, MAT_Y + 0.008, mz, thick * 1.18, 0.012, slen, 0x0c1820, 0, ry, 0)
            # Cable body segment
            cube(mx + sx_off, my + lift, mz, thick, thick, slen, col, rx, ry, 0, "cable")
        # Smooth bend spheres every 2nd vertex so corners look rounded
        for k in range(2, len(c.pts_xz) - 1, 2):
            px, pz = c.pts_xz[k]
            sphere(px + sx_off, c.ys[k] + lift, pz, thick * 0.52, col)
        draw_rj45_plug(c.pa, c, sx_off, 0.02 if is_hov else 0.0, is_hov)
        draw_rj45_plug(c.pb, c, sx_off, 0.02 if is_hov else 0.0, is_hov)
        return

    # Dynamic path: pulling out, snag twang/kink, blocker shudder, or rat's nest cinch!
    pts = c.pts_xz
    ys = c.ys
    n = len(pts) - 1
    dpts = []

    if c.state == "pulling":
        pt = c.pull_t
        pop = smoothstep(min(1.0, pt / 0.22)) * 0.34
        zip_f = smoothstep(max(0.0, (pt - 0.14) / 0.86))
        # Whip the cable smoothly off the front of the bench!
        start_k = int(zip_f * (n - 1))
        for k in range(start_k, n + 1):
            u = k / float(n)
            px = pts[k][0] + sx_off
            py = ys[k] + zip_f * (0.45 + 0.55 * math.sin(u * math.pi))
            pz = pts[k][1] + zip_f * 3.8 + pop * 0.45
            dpts.append((px, py, pz))
        if pt < 0.28:
            draw_rj45_plug(c.pa, c, sx_off, pop, True)
            if c.ctype == "loop":
                draw_rj45_plug(c.pb, c, sx_off, pop, True)
        # Draw shrinking whipping tail
        if len(dpts) >= 2:
            t_pull = thick * (1.0 - zip_f * 0.35)
            for k in range(len(dpts) - 1):
                a = dpts[k]
                b = dpts[k + 1]
                dx = b[0] - a[0]
                dy = b[1] - a[1]
                dz = b[2] - a[2]
                ln = math.sqrt(dx * dx + dy * dy + dz * dz)
                if ln < 1e-4:
                    continue
                rx, ry = seg_angles(dx, dy, dz, ln)
                cube((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5, (a[2] + b[2]) * 0.5,
                     t_pull, t_pull, ln + 0.03, c.hi_col, rx, ry, 0, "cable")
        return

    # Plugged with kinks / snag recoil / shudder / rat's nest failure cinch
    cinch = smoothstep(g.fail_t) * 0.58 if g.state == "failed" else 0.0
    twang = 0.0
    if c.snag_timer > 0.0:
        twang = math.sin(c.snag_timer * 48.0) * (c.snag_timer / 0.58) * 0.14
    shud = 0.0
    if c.shudder_timer > 0.0:
        shud = math.sin(c.shudder_timer * 56.0) * (c.shudder_timer / 0.48) * 0.07

    lift = 0.018 if is_hov else 0.0
    for k in range(n + 1):
        u = k / float(n)
        end_mask = math.sin(u * math.pi)
        px = pts[k][0]
        py = ys[k] + lift
        pz = pts[k][1]

        # Permanent snag kinks tighten the cable visibly at blocking crossings
        for ku, kx, kz in c.kinks:
            dist = abs(u - ku)
            if dist < 0.22:
                w = 0.5 * (1.0 + math.cos(math.pi * dist / 0.22))
                px += kx * w
                pz += kz * w

        # Active tug / shudder vibration
        px += (twang + shud) * end_mask
        pz += abs(twang) * 0.7 * end_mask
        py += abs(twang) * 0.35 * end_mask

        # Rat's nest failure cinches all remaining cables violently toward center!
        if cinch > 0.0:
            px = lerp(px, px * 0.32, cinch * end_mask)
            pz = lerp(pz, pz * 0.32, cinch * end_mask)
            py += math.sin(u * 12.0 + c.id) * 0.09 * cinch * end_mask

        dpts.append((px + sx_off, py, pz))

    for k in range(len(dpts) - 1):
        a = dpts[k]
        b = dpts[k + 1]
        dx = b[0] - a[0]
        dy = b[1] - a[1]
        dz = b[2] - a[2]
        ln = math.sqrt(dx * dx + dy * dy + dz * dz)
        if ln < 1e-4:
            continue
        rx, ry = seg_angles(dx, dy, dz, ln)
        mx = (a[0] + b[0]) * 0.5
        my = (a[1] + b[1]) * 0.5
        mz = (a[2] + b[2]) * 0.5
        cube(mx, MAT_Y + 0.008, mz, thick * 1.18, 0.012, ln + 0.02, 0x0c1820, 0, ry, 0)
        cube(mx, my, mz, thick, thick, ln + 0.036, col, rx, ry, 0, "cable")
        if k > 0 and k % 2 == 0:
            sphere(a[0], a[1], a[2], thick * 0.52, col)

    pop_snag = 0.07 * (c.snag_timer / 0.58) if c.snag_timer > 0.0 else (0.02 if is_hov else 0.0)
    draw_rj45_plug(c.pa, c, sx_off, pop_snag, is_hov)
    draw_rj45_plug(c.pb, c, sx_off, pop_snag, is_hov)


def draw_crossing_aids():
    # Dark shadow patches directly under active over-crossings + glowing crimson snag rings!
    sx_off = g.slide_x
    for cr in g.rack.crossings:
        if cr.over.state != "plugged" or cr.under.state != "plugged":
            continue
        ix = cr.ix + sx_off
        iz = cr.iz
        # Crisp dark shadow band resting right on top of the lower cable -> instant over/under clarity!
        cube(ix, cr.y_under + 0.044, iz, 0.16, 0.014, 0.16, 0x091018)

        # Visible glowing SNAG KNOT cinch ring where the player got tangled!
        if cr.snagged:
            pulse = 1.0 + 0.22 * math.sin(t() * 14.0) + cr.snag_pulse * 0.35
            r_col = 0xff3828 if (int(t() * 10) % 2 == 0) else 0xffa838
            ym = (cr.y_over + cr.y_under) * 0.5
            cube(ix, ym, iz, 0.19 * pulse, 0.18 * pulse, 0.19 * pulse, r_col, 25, t() * 75, 25)


def draw_environment_props():
    for th in map_things("lamp"):
        model("lamp", th.x, th.y, th.z, s=1.0, ry=th.yaw)
    for th in map_things("mug"):
        model("mug", th.x, th.y, th.z, s=1.0, ry=th.yaw)
    for th in map_things("spool_l"):
        model("spool", th.x, th.y, th.z, s=1.0, ry=th.yaw, color=0xffffff)
    for th in map_things("spool_r"):
        model("spool", th.x, th.y, th.z, s=1.0, ry=th.yaw, color=0x58c4e8)


# ---------- 2D HUD & overlays ----------
def text_center(s, y, col, shadow=True):
    x = 160 - (len(s) * 7) // 2
    if shadow:
        text(s, x + 1, y + 1, 0x0a0d14)
    text(s, x, y, col)


def text_shadow(s, x, y, col):
    text(s, x + 1, y + 1, 0x0a0d14)
    text(s, x, y, col)


def draw_box(x, y, w, h, bg, border):
    rect(x - 1, y - 1, w + 2, h + 2, border)
    rect(x, y, w, h, bg)


def draw_hud():
    if g.state == "verb":
        ui_verb_flash("UNTANGLE!", "UNPLUG TOP WIRES FIRST!", g.verb_t / 0.9)
        return

    if g.state == "title":
        # Retro PSX Title Banner
        draw_box(54, 18, 212, 54, 0x101826, 0x38d8c0)
        rect(56, 20, 208, 2, 0x22d3ee)
        text_center("T A N G L E D", 28, 0x58fff0)
        text_center("ROUTER UNPLUGGING PUZZLE", 44, 0xc8dce8)
        text_center("BY DINGLE", 58, 0xfacc15)

        draw_box(36, 168, 248, 56, 0x101826, 0x48647c)
        text_center("CLICK CABLES FROM TOP TO BOTTOM", 176, 0xffffff)
        text_center("PULL A PINNED WIRE -> TIGHTER KNOT!", 188, 0xff8868)
        text_center("R-DRAG / X TO PEEK UNDER CROSSINGS", 200, 0x88d8f0)
        if int(t() * 3.0) % 2 == 0:
            text_center("[ CLICK OR SPACE TO START ]", 213, 0x68ff98)
        return

    rk = g.rack
    rem = len(plugged_cables())

    # Top bar
    rect(0, 0, 320, 20, 0x0c1320)
    rect(0, 20, 320, 1, 0x2c4860)

    rack_label = "RACK " + str(rk.num) + ": " + rk.name
    text_shadow(rack_label, 6, 5, 0x70f0ff)

    # Remaining cable count
    c_str = "WIRES:" + str(rem) + "/" + str(rk.total_cables)
    text_shadow(c_str, 152, 5, 0xe8f4ff if rem > 0 else 0x58ff98)

    # Snag / Tangle gauge (3 indicators)
    text_shadow("SNAG", 232, 5, 0xff9878 if rk.snags > 0 else 0x90a8be)
    for i in range(MAX_SNAGS):
        bx = 260 + i * 11
        if i < rk.snags:
            draw_box(bx, 5, 8, 9, 0xef3830, 0xffa880)
        else:
            draw_box(bx, 5, 8, 9, 0x182638, 0x3e5c76)

    # Score pill just beneath top-right
    sc_txt = "PTS " + str(g.score)
    text_shadow(sc_txt, 314 - len(sc_txt) * 7, 24, 0xfacc15)
    if g.combo >= 2 and g.state == "play":
        cb_txt = "CLEAN x" + str(g.combo)
        text_shadow(cb_txt, 6, 24, 0x68ff98)

    # Hovered cable tag (shows color + port number right near the router plug!)
    if g.state == "play" and g.hovered is not None and g.hovered.state == "plugged":
        hc = g.hovered
        sp = world_to_screen(hc.pa.x + g.slide_x, hc.pa.y + 0.28, hc.pa.z)
        if sp is not None:
            tag = hc.pa.label + " " + hc.name
            tw = len(tag) * 7 + 8
            tx = clamp(int(sp[0] - tw * 0.5), 4, 316 - tw)
            ty = clamp(int(sp[1] - 18), 24, 200)
            draw_box(tx, ty, tw, 13, 0x101824, hc.hi_col)
            text(tag, tx + 4, ty + 2, hc.hi_col)

    # Floating world-space popups (+100, SNAGGED!)
    for p in g.popups:
        sp = world_to_screen(p.x, p.y, p.z)
        if sp is not None:
            px = clamp(int(sp[0] - len(p.txt) * 7 // 2), 4, 314 - len(p.txt) * 7)
            py = clamp(int(sp[1]), 24, 212)
            text_shadow(p.txt, px, py, p.col)

    # First-rack gentle onboarding hint
    if g.state == "play" and g.first_hint:
        draw_box(68, 198, 184, 16, 0x101826, 0x38d8c0)
        text_center("UNPLUG TOP WIRES FIRST!", 202, 0x90fff0)

    # Bottom bar + clickable [PEEK] toggle
    rect(0, 220, 320, 20, 0x0c1320)
    rect(0, 219, 320, 1, 0x2c4860)
    if g.state == "play":
        text("CLICK:UNPLUG  R-DRAG/X:PEEK", 6, 225, 0x9cb4c8)
        pr = g.peek_btn_rect
        peeking_now = g.peek_toggle or btn(5)
        draw_box(pr[0], pr[1], pr[2], pr[3], 0x1e5868 if peeking_now else 0x182638, 0x60f0ff if peeking_now else 0x4a6882)
        text("PEEK ON" if peeking_now else "PEEK", pr[0] + (8 if peeking_now else 17), pr[1] + 3, 0xffffff if peeking_now else 0xa8c8dc)

    # Custom crosshair cursor when mouse is active
    if g.state == "play" and HAS_MOUSE and g.input_mode == "mouse":
        mx = int(mouse_x())
        my = int(mouse_y())
        cc = g.hovered.hi_col if g.hovered is not None else 0xe8f4ff
        rect(mx - 4, my, 3, 1, cc)
        rect(mx + 2, my, 3, 1, cc)
        rect(mx, my - 4, 1, 3, cc)
        rect(mx, my + 2, 1, 3, cc)

    # Rack Cleared banner
    if g.state == "cleared":
        draw_box(66, 78, 188, 66, 0x0e1c24, 0x48ff98)
        text_center("RACK UNTANGLED!", 88, 0x58ff98)
        if g.rack.snags == 0:
            text_center("ZERO SNAGS! CLEAN PULL!", 104, 0xfacc15)
        else:
            text_center("SNAGS: " + str(g.rack.snags) + "/" + str(MAX_SNAGS), 104, 0xc8dce8)
        text_center("BONUS +" + str(g.clear_bonus), 118, 0x70f0ff)
        text_center("NEXT RACK INCOMING...", 131, 0x98b4c8)

    # Rat's Nest Game Over / Retry banner
    if g.state == "failed":
        draw_box(58, 70, 204, 82, 0x200e14, 0xff4838)
        text_center("TANGLED UP!", 80, 0xff5848)
        text_center("3 SNAGS - RAT'S NEST LOCKED!", 96, 0xffb8a8)
        text_center("SCORE: " + str(g.score) + "   BEST: " + str(g.best_score), 112, 0xfacc15)
        if not challenge_mode():
            if int(t() * 3.0) % 2 == 0:
                text_center("[ CLICK / SPACE: RETRY RACK ]", 128, 0x68ff98)
            text_center("PRESS X FOR TITLE", 140, 0x98a8b8)


def _draw():
    cls(0x101622)
    cam(
        g.cam_pos[0], g.cam_pos[1], g.cam_pos[2],
        g.cam_tgt[0], g.cam_tgt[1], g.cam_tgt[2],
        g.cam_fov,
    )
    map_draw()
    light(-0.35, -1.0, -0.28, ambient=0.52)

    draw_environment_props()
    draw_router_and_ports()

    # Draw cables in bottom-to-top layer order
    for c in g.rack.cables:
        draw_cable(c)

    draw_crossing_aids()
    draw_hud()
