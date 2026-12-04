# TREE - First-Person Realistic Tree Felling (PYX)
# Look up at the tree's branches & lean to read its weight, walk around the trunk,
# carve a directional notch & hinge, and drop it cleanly into the target landing zone!
#
# Controls (Keyboard / Gamepad):
#   Left / Right (A / D) : Walk around the tree (always facing the trunk)
#   Up / Down (W / S)    : Step closer to chop / back up to inspect
#   Space / Z / J        : Swing axe (hold to charge a heavy power swing)
#   Hold X / K           : Look UP at the branches & weight distribution
import math

# ---------- Constants ----------
GRAVITY = 16.0
CUT_Y = 1.25          # Center height of the choppable cut zone
CUT_HALF_H = 0.42     # Cut zone spans y = 0.83 .. 1.67 (2 vertical layers)
WOOD_STRENGTH = 185.0 # Peak fiber fracture stress threshold (tuned to tree mass/scale)
MAX_CHIPS = 44        # Live rigid-body physics wood chunks
PLAYER_EYE_H = 1.68
PLAYER_R = 0.42
CLEARING_R = 16.2


class Obj:
    pass


# ---------- 3D Vector & Rotation Math ----------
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


def v_len(a):
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def v_norm(a):
    l = v_len(a)
    if l < 1e-6:
        return (0.0, 1.0, 0.0)
    return (a[0] / l, a[1] / l, a[2] / l)


def hypot(x, y):
    return math.sqrt(x * x + y * y)


def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def wrap_deg(a):
    while a > 180.0:
        a -= 360.0
    while a < -180.0:
        a += 360.0
    return a


def rot_axis(v, axis, ang):
    # Rodrigues' rotation formula around unit vector `axis` by `ang` radians
    if abs(ang) < 1e-6:
        return v
    c = math.cos(ang)
    s = math.sin(ang)
    d = v_dot(axis, v) * (1.0 - c)
    cr = v_cross(axis, v)
    return (
        v[0] * c + cr[0] * s + axis[0] * d,
        v[1] * c + cr[1] * s + axis[1] * d,
        v[2] * c + cr[2] * s + axis[2] * d,
    )


def mat_to_euler(ux, uy, uz):
    # Converts orthonormal basis columns (ux, uy, uz) to PYX cube(rx, ry, rz) degrees.
    # Matches raylib MatrixRotateXYZ({rx, -ry, rz}) exactly.
    sy = clamp(-uz[0], -1.0, 1.0)
    ry = math.degrees(math.asin(sy))
    if abs(sy) < 0.9998:
        rx = -math.degrees(math.atan2(uz[1], uz[2]))
        rz = -math.degrees(math.atan2(uy[0], ux[0]))
    else:
        rx = 0.0
        rz = -math.degrees(math.atan2(-ux[1], uy[1]))
    return (rx, ry, rz)


def basis_from_up(up_dir, ref=(0.0, 0.0, 1.0)):
    uy = v_norm(up_dir)
    if abs(v_dot(uy, ref)) > 0.95:
        ref = (1.0, 0.0, 0.0)
    ux = v_norm(v_cross(uy, ref))
    uz = v_cross(ux, uy)
    return (ux, uy, uz)


def draw_box_basis(pos, size, ux, uy, uz, col, tex=False):
    rx, ry, rz = mat_to_euler(ux, uy, uz)
    cube(pos[0], pos[1], pos[2], size[0], size[1], size[2], col, rx, ry, rz, tex)


def draw_segment(p0, p1, w, d, col, tex=False):
    mid = ((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5, (p0[2] + p1[2]) * 0.5)
    diff = v_sub(p1, p0)
    h = v_len(diff)
    if h < 1e-4:
        return
    ux, uy, uz = basis_from_up(diff)
    draw_box_basis(mid, (w, h, d), ux, uy, uz, col, tex)


# ---------- Handcrafted + Procedural Tree Definitions ----------
# Each tree defines trunk geometry, asymmetric branches (true physical weight!),
# canopy foliage masses, target fall angle (degrees, 0 = -Z North, 90 = +X East),
# target half-width (degrees), and clearing obstacles.
def make_tree_spec(level):
    spec = Obj()
    spec.level = level
    spec.obstacles = []   # list of (kind, x, z, r, yaw)

    if level == 1:
        spec.name = "STRAIGHT PINE"
        spec.hint = "CARVE A NOTCH TOWARD TARGET, CUT BEHIND"
        spec.trunk_r = 0.68
        spec.height = 10.6
        spec.lean = (0.18, -0.05)          # Mild natural pull to +X
        spec.curve = (0.12, 0.0)
        spec.target_deg = 0.0              # Straight ahead (-Z)
        spec.target_tol = 18.0
        spec.bark_col = 0x8a5e3c
        spec.leaf_col = 0x4e9642
        spec.leaf_hi = 0x62b04e
        spec.style = "pine"
        spec.branches = [
            # (height_frac, azim_deg, length, thick, elev_deg, mass_mult, leaf_r)
            (0.42, 40,  1.8, 0.22, 12, 1.0, 1.35),
            (0.46, 165, 1.6, 0.20, 14, 0.9, 1.25),
            (0.52, 285, 1.7, 0.20, 15, 0.9, 1.25),
            (0.62, 85,  2.1, 0.22, 18, 1.2, 1.45),
            (0.66, 210, 1.5, 0.18, 18, 0.9, 1.20),
            (0.75, 10,  1.4, 0.18, 22, 1.0, 1.25),
            (0.80, 130, 1.5, 0.18, 24, 1.0, 1.20),
            (0.84, 255, 1.3, 0.16, 26, 0.9, 1.15),
        ]
        spec.crown_mass = 3.2
        spec.crown_r = 1.7

    elif level == 2:
        spec.name = "HEAVY-BOUGH OAK"
        spec.hint = "LOOK UP! HEAVY LIMBS PULL RIGHT"
        spec.trunk_r = 0.76
        spec.height = 10.2
        spec.lean = (0.35, -0.10)
        spec.curve = (0.42, 0.05)
        spec.target_deg = -25.0            # North-West
        spec.target_tol = 16.0
        spec.bark_col = 0x7a5438
        spec.leaf_col = 0x589438
        spec.leaf_hi = 0x7ab446
        spec.style = "oak"
        spec.branches = [
            # Massive overhanging right-side boughs (+X / East = 90 deg)
            (0.48, 82,  3.8, 0.36, 16, 2.8, 2.05),
            (0.56, 118, 3.3, 0.32, 22, 2.3, 1.90),
            (0.66, 60,  3.1, 0.28, 25, 2.0, 1.80),
            (0.76, 95,  2.4, 0.24, 30, 1.5, 1.65),
            # Small lighter branches on the opposite side
            (0.60, 250, 1.4, 0.18, 28, 0.7, 1.15),
            (0.74, 310, 1.5, 0.18, 32, 0.8, 1.20),
        ]
        spec.crown_mass = 3.6
        spec.crown_r = 1.9
        spec.obstacles = [
            ("boulder", 6.2, -1.8, 1.6, 20),
            ("boulder", 5.4, 2.6, 1.4, 70),
        ]

    elif level == 3:
        spec.name = "CROOKED LEANER"
        spec.hint = "USE A HINGE TO STEER AWAY FROM CABIN!"
        spec.trunk_r = 0.74
        spec.height = 11.4
        spec.lean = (-0.52, -0.35)         # Visibly leaning NW toward the cabin!
        spec.curve = (-0.85, -0.45)
        spec.target_deg = 48.0             # North-East (away from cabin)
        spec.target_tol = 15.0
        spec.bark_col = 0x866244
        spec.leaf_col = 0x458842
        spec.leaf_hi = 0x5ea64e
        spec.style = "pine"
        spec.branches = [
            (0.46, 305, 3.0, 0.30, 14, 2.2, 1.75),
            (0.58, 275, 2.8, 0.28, 18, 2.0, 1.70),
            (0.68, 335, 2.5, 0.25, 22, 1.7, 1.60),
            (0.55, 80,  1.6, 0.20, 20, 0.9, 1.25),
            (0.76, 190, 1.7, 0.18, 25, 1.0, 1.30),
            (0.84, 30,  1.5, 0.18, 28, 0.9, 1.25),
        ]
        spec.crown_mass = 3.4
        spec.crown_r = 1.75
        spec.obstacles = [
            ("cabin", -6.4, -5.8, 2.5, 38),
            ("boulder", -1.5, -8.5, 1.5, 15),
        ]

    elif level == 4:
        spec.name = "TWIN-FORK CEDAR"
        spec.hint = "ONE FORK IS MUCH HEAVIER - LOOK UP!"
        spec.trunk_r = 0.80
        spec.height = 11.8
        spec.lean = (0.12, 0.32)
        spec.curve = (0.20, 0.55)
        spec.target_deg = -95.0            # West (-X)
        spec.target_tol = 14.0
        spec.bark_col = 0x8e5638
        spec.leaf_col = 0x3b7c46
        spec.leaf_hi = 0x529b58
        spec.style = "cedar"
        spec.branches = [
            # Giant heavy southern fork (+Z = 180 deg)
            (0.45, 170, 4.1, 0.38, 42, 3.2, 2.10),
            (0.55, 145, 3.2, 0.30, 32, 2.2, 1.85),
            (0.66, 195, 2.9, 0.28, 36, 2.0, 1.75),
            # Slender northern fork (-Z = 0 deg)
            (0.50, 355, 2.8, 0.22, 48, 1.1, 1.40),
            (0.68, 265, 1.9, 0.20, 26, 1.0, 1.35),
            (0.80, 45,  1.6, 0.18, 28, 0.9, 1.30),
        ]
        spec.crown_mass = 3.5
        spec.crown_r = 1.8
        spec.obstacles = [
            ("boulder", -6.8, 4.4, 1.7, 10),
            ("boulder", -6.5, -4.2, 1.6, 55),
            ("cabin", 2.2, 7.8, 2.4, -15),
        ]

    elif level == 5:
        spec.name = "OLD-GROWTH GIANT"
        spec.hint = "THICK TRUNK, TIGHT ALLEY - PLAN HINGE!"
        spec.trunk_r = 0.90
        spec.height = 13.0
        spec.lean = (-0.28, 0.48)
        spec.curve = (-0.45, 0.72)
        spec.target_deg = 128.0            # South-East
        spec.target_tol = 13.0
        spec.bark_col = 0x7c462e
        spec.leaf_col = 0x3a7a3a
        spec.leaf_hi = 0x569a4a
        spec.style = "oak"
        spec.branches = [
            (0.46, 215, 3.9, 0.38, 20, 2.8, 2.10),
            (0.56, 245, 3.5, 0.34, 24, 2.4, 1.95),
            (0.64, 185, 3.1, 0.30, 26, 2.1, 1.85),
            (0.54, 100, 2.2, 0.24, 22, 1.2, 1.50),
            (0.70, 35,  2.1, 0.22, 26, 1.2, 1.45),
            (0.78, 310, 2.2, 0.22, 28, 1.3, 1.50),
            (0.86, 140, 1.8, 0.20, 30, 1.1, 1.40),
        ]
        spec.crown_mass = 4.4
        spec.crown_r = 2.1
        spec.obstacles = [
            ("cabin", 8.8, 1.4, 2.4, 80),
            ("boulder", 1.8, 8.8, 1.7, 30),
            ("boulder", -5.8, 6.2, 1.6, 50),
        ]

    else:
        # Procedural Endless Forestry Shift!
        # Deterministic per-level variety blended with rnd()
        spec.name = "DEEP WOODS #" + str(level)
        spec.hint = "LOOK UP AT CANOPY AND HIT THE ZONE"
        spec.trunk_r = 0.68 + rnd(0.24)
        spec.height = 10.4 + rnd(3.0)
        target_deg = -180.0 + rnd(360.0)
        spec.target_deg = target_deg
        spec.target_tol = max(11.5, 16.0 - (level - 5) * 0.5)

        # Heavy side offset 55..145 deg away from target so it's always an interesting read!
        side_sign = 1.0 if rnd(1.0) > 0.5 else -1.0
        heavy_deg = target_deg + side_sign * (55.0 + rnd(85.0))
        hr = math.radians(heavy_deg)
        lean_mag = 0.28 + rnd(0.45)
        spec.lean = (math.sin(hr) * lean_mag, -math.cos(hr) * lean_mag)
        spec.curve = (math.sin(hr) * (lean_mag * 1.4), -math.cos(hr) * (lean_mag * 1.4))

        styles = ["pine", "oak", "cedar"]
        spec.style = styles[level % 3]
        spec.bark_col = [0x865a3a, 0x785034, 0x8e583a][level % 3]
        spec.leaf_col = [0x4a8e40, 0x5a9638, 0x3b7a46][level % 3]
        spec.leaf_hi = [0x64b050, 0x7ab448, 0x549c5a][level % 3]

        spec.branches = []
        # 3 heavy branches biased toward heavy_deg
        for k in range(3):
            az = heavy_deg + (rnd(1.0) - 0.5) * 70.0
            hf = 0.45 + k * 0.13 + rnd(0.06)
            spec.branches.append((hf, az, 2.8 + rnd(1.4), 0.28 + rnd(0.10), 16 + rnd(20), 2.0 + rnd(1.1), 1.65 + rnd(0.45)))
        # 3-4 lighter balancing branches
        for k in range(4):
            az = heavy_deg + 110.0 + k * 55.0 + rnd(30.0)
            hf = 0.48 + k * 0.11 + rnd(0.05)
            spec.branches.append((hf, az, 1.3 + rnd(0.9), 0.17 + rnd(0.06), 18 + rnd(18), 0.7 + rnd(0.5), 1.15 + rnd(0.35)))
        spec.crown_mass = 3.3 + rnd(1.2)
        spec.crown_r = 1.7 + rnd(0.4)

        # Place a cabin and boulders safely outside the target lane!
        tr = math.radians(target_deg)
        for okind, ang_off, dist, orad in [
            ("cabin", side_sign * (52.0 + rnd(35.0)), 8.2 + rnd(1.8), 2.4),
            ("boulder", -side_sign * (36.0 + rnd(24.0)), 7.5 + rnd(2.2), 1.6),
            ("boulder", side_sign * (120.0 + rnd(40.0)), 7.8 + rnd(2.0), 1.5),
        ]:
            oa = tr + math.radians(ang_off)
            spec.obstacles.append((okind, math.sin(oa) * dist, -math.cos(oa) * dist, orad, math.degrees(oa)))

    return spec


# ---------- Global Game State ----------
g = Obj()
g.best_score = 0
g.score = 0
g.trees_felled = 0
g.level = 1


def build_background_forest():
    # Outer ring of scenic PSX pines surrounding the clearing
    g.bg_trees = []
    n = 26
    for i in range(n):
        ang = (i / float(n)) * math.pi * 2.0 + ((i * 37) % 11) * 0.018
        dist = 19.5 + ((i * 19) % 7) * 1.4
        tx = math.sin(ang) * dist
        tz = -math.cos(ang) * dist
        h = 7.5 + ((i * 13) % 6) * 1.3
        r = 2.0 + ((i * 7) % 4) * 0.35
        shade = [0x356c38, 0x3f7c3c, 0x2e6034, 0x4a8640][i % 4]
        g.bg_trees.append((tx, tz, h, r, shade))


def build_tree_cut_grid(tr):
    tr.grid_n = 5
    tr.cell_size = (tr.r * 2.0) / 4.85
    tr.layer_h = CUT_HALF_H
    tr.cells = []
    tr.cols = []

    for gx in range(-2, 3):
        for gz in range(-2, 3):
            dist_g = hypot(gx, gz)
            if dist_g > 2.35:
                continue
            cx = gx * tr.cell_size
            cz = gz * tr.cell_size
            is_outer = dist_g >= 1.55
            col = Obj()
            col.gx = gx
            col.gz = gz
            col.x = cx
            col.z = cz
            col.is_outer = is_outer
            col.blocks = []
            for layer in (0, 1):
                b = Obj()
                b.gx = gx
                b.gz = gz
                b.layer = layer
                b.x = cx
                b.y = CUT_Y - tr.layer_h * 0.5 if layer == 0 else CUT_Y + tr.layer_h * 0.5
                b.z = cz
                b.sx = tr.cell_size * 1.02
                b.sy = tr.layer_h * 1.02
                b.sz = tr.cell_size * 1.02
                b.hp = 1.0
                b.is_outer = is_outer
                b.exposed = False
                b.col = col
                tr.cells.append(b)
                col.blocks.append(b)
            tr.cols.append(col)

    tr.init_area = float(len(tr.cols))


def compute_tree_mass(tr):
    total_m = 0.0
    mx = my = mz = 0.0

    for p0, p1, w, d, m in tr.trunk_segs:
        mid = ((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5, (p0[2] + p1[2]) * 0.5)
        total_m += m
        mx += mid[0] * m
        my += mid[1] * m
        mz += mid[2] * m

    for p0, p1, th, m in tr.limbs:
        mid = ((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5, (p0[2] + p1[2]) * 0.5)
        total_m += m
        mx += mid[0] * m
        my += mid[1] * m
        mz += mid[2] * m

    for pos, sx, sy, sz, col, m in tr.foliage:
        total_m += m
        mx += pos[0] * m
        my += pos[1] * m
        mz += pos[2] * m

    tr.mass = total_m
    tr.com = (mx / total_m, my / total_m, mz / total_m)

    # Rotational inertia around base pivot (0, CUT_Y, 0)
    I_rot = 0.0
    for p0, p1, w, d, m in tr.trunk_segs:
        mid = ((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5, (p0[2] + p1[2]) * 0.5)
        dy = mid[1] - CUT_Y
        I_rot += m * (mid[0] * mid[0] + dy * dy + mid[2] * mid[2])
    for p0, p1, th, m in tr.limbs:
        mid = ((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5, (p0[2] + p1[2]) * 0.5)
        dy = mid[1] - CUT_Y
        I_rot += m * (mid[0] * mid[0] + dy * dy + mid[2] * mid[2])
    for pos, sx, sy, sz, col, m in tr.foliage:
        dy = pos[1] - CUT_Y
        I_rot += m * (pos[0] * pos[0] + dy * dy + pos[2] * pos[2])
    tr.inertia = max(I_rot, 10.0)


def build_tree(spec):
    tr = Obj()
    tr.spec = spec
    tr.r = spec.trunk_r
    tr.h = spec.height
    tr.state = "standing"      # standing / falling / settled
    tr.fall_angle = 0.0        # radians from upright
    tr.fall_omega = 0.0        # rad/s
    tr.fall_dir = (0.0, -1.0)  # horizontal unit fall direction (dx, dz)
    tr.fall_axis = (-1.0, 0.0, 0.0)
    tr.pivot = (0.0, CUT_Y, 0.0)
    tr.bounces = 0
    tr.hinge_pop1 = False
    tr.hinge_pop2 = False
    tr.elastic_lean = (0.0, 0.0)
    tr.target_lean = (0.0, 0.0)
    tr.stress_ratio = 0.0
    tr.creak_stage = 0
    tr.wobble_t = 0.0
    tr.wobble_dir = (1.0, 0.0)
    tr.chops = 0
    tr.hit_obstacle = None
    tr.bonked_player = False
    tr.settle_t = 0.0

    # --- 1. Build 5x5 Circular Cross-Section Cut-Zone Blocks (2 vertical layers) ---
    build_tree_cut_grid(tr)

    # --- 2. Build Upper Trunk Segments, Branches & Foliage (with REAL physical mass!) ---
    tr.trunk_segs = []   # list of (p0, p1, w, d, mass)
    tr.limbs = []        # list of (p0, p1, thick, mass)
    tr.foliage = []      # list of (pos, sx, sy, sz, col, mass)

    y_start = CUT_Y + CUT_HALF_H
    y_end = tr.h
    n_seg = 6
    lx, lz = spec.lean
    cvx, cvz = spec.curve

    def spine_pos(u):
        y = y_start + (y_end - y_start) * u
        x = lx * (u * 1.8) + cvx * (u * u * 1.65)
        z = lz * (u * 1.8) + cvz * (u * u * 1.65)
        return (x, y, z)

    for i in range(n_seg):
        u0 = i / float(n_seg)
        u1 = (i + 1) / float(n_seg)
        p0 = spine_pos(u0)
        p1 = spine_pos(u1)
        taper = 1.0 - 0.68 * ((u0 + u1) * 0.5)
        w = tr.r * 1.85 * taper
        seg_h = v_len(v_sub(p1, p0))
        seg_mass = w * w * seg_h * 1.45
        tr.trunk_segs.append((p0, p1, w, w, seg_mass))

    # Add branches & their canopy leaf clusters
    for hf, az_deg, blen, bthick, elev_deg, mmult, leaf_r in spec.branches:
        base_p = spine_pos(hf)
        az = math.radians(az_deg)
        el = math.radians(elev_deg)
        dx = math.sin(az) * math.cos(el)
        dy = math.sin(el)
        dz = -math.cos(az) * math.cos(el)
        mid_p = (
            base_p[0] + dx * blen * 0.55,
            base_p[1] + dy * blen * 0.55,
            base_p[2] + dz * blen * 0.55,
        )
        tip_p = (
            base_p[0] + dx * blen,
            base_p[1] + dy * blen * 0.92 - 0.14 * blen,
            base_p[2] + dz * blen,
        )
        limb_mass = blen * bthick * bthick * 5.2 * mmult
        tr.limbs.append((base_p, mid_p, bthick, limb_mass * 0.55))
        tr.limbs.append((mid_p, tip_p, bthick * 0.72, limb_mass * 0.45))

        leaf_mass = (leaf_r * leaf_r) * 0.62 * mmult
        tr.foliage.append((tip_p, leaf_r * 1.35, leaf_r * 0.95, leaf_r * 1.35, spec.leaf_col, leaf_mass * 0.6))
        off_p = (
            tip_p[0] + dx * leaf_r * 0.35,
            tip_p[1] + leaf_r * 0.36,
            tip_p[2] + dz * leaf_r * 0.35,
        )
        tr.foliage.append((off_p, leaf_r * 1.0, leaf_r * 0.85, leaf_r * 1.0, spec.leaf_hi, leaf_mass * 0.4))

    # Top crown canopy
    top_p = spine_pos(1.0)
    cr = spec.crown_r
    cm = spec.crown_mass
    tr.foliage.append(((top_p[0], top_p[1] + 0.15, top_p[2]), cr * 1.5, cr * 1.15, cr * 1.5, spec.leaf_col, cm * 0.55))
    tr.foliage.append(((top_p[0] + lx * 0.2, top_p[1] + cr * 0.75, top_p[2] + lz * 0.2), cr * 1.05, cr * 0.95, cr * 1.05, spec.leaf_hi, cm * 0.45))

    # --- 3. Compute EXACT Physical Mass, Center of Mass & Rotational Inertia ---
    compute_tree_mass(tr)

    # Initial equilibrium check & natural reaction-wood strength calibration
    tr.centroid = (0.0, 0.0)
    tr.rem_frac = 1.0
    tr.wood_strength = WOOD_STRENGTH
    base_s = evaluate_tree_equilibrium(tr, allow_snap=False)
    tr.wood_strength = max(base_s * 2.55, (tr.mass * GRAVITY * 0.28 / tr.r) * 1.15)
    evaluate_tree_equilibrium(tr, allow_snap=False)
    return tr


def col_support(col):
    # A vertical fiber column transmits tension/compression through its cut bottleneck.
    # Cutting through one layer cleanly severs that fiber column!
    h0 = col.blocks[0].hp
    h1 = col.blocks[1].hp
    lo = h0 if h0 < h1 else h1
    hi = h1 if h0 < h1 else h0
    return lo * 0.88 + hi * 0.12 if lo > 0.01 else 0.0


def evaluate_tree_equilibrium(tr, allow_snap=True):
    if tr.state != "standing":
        return

    # 1. Cross-section remaining area & support centroid (hinge center)
    area = 0.0
    sx = 0.0
    sz = 0.0
    active = []
    for col in tr.cols:
        a = col_support(col)
        if a > 0.01:
            area += a
            sx += a * col.x
            sz += a * col.z
            active.append((col, a))

    tr.rem_frac = area / tr.init_area

    if area < 0.08 or len(active) == 0:
        # Completely severed! Falls along its current lean + CoM direction!
        dx = tr.com[0] + tr.elastic_lean[0] * (tr.com[1] - CUT_Y)
        dz = tr.com[2] + tr.elastic_lean[1] * (tr.com[1] - CUT_Y)
        l = hypot(dx, dz)
        if l < 1e-4:
            dx, dz = 0.0, -1.0
        else:
            dx, dz = dx / l, dz / l
        tr.stress_ratio = 1.2
        if allow_snap:
            trigger_tree_snap(tr, dx, dz, tr.centroid[0], tr.centroid[1])
        return

    cx = sx / area
    cz = sz / area
    tr.centroid = (cx, cz)

    # 2. Effective Center of Mass including current elastic bend (P-delta gravity amplification!)
    com_h = tr.com[1] - CUT_Y
    eff_x = tr.com[0] + tr.elastic_lean[0] * com_h
    eff_z = tr.com[2] + tr.elastic_lean[1] * com_h

    # Gravity overturning moment around hinge centroid (cx, cz)
    # Positive (tx, tz) pulls the tree toward (+x, +z)
    tx = tr.mass * GRAVITY * (eff_x - cx)
    tz = tr.mass * GRAVITY * (eff_z - cz)

    # 3. 2x2 Area Moment of Inertia Tensor of remaining wood cross-section
    # (Authentic beam-bending mechanics: a thin hinge strip is stiff along its length
    #  and bends/snaps cleanly perpendicular to the hinge!)
    cell_i0 = (tr.cell_size * tr.cell_size) / 12.0
    Ixx = 0.0
    Izz = 0.0
    Ixz = 0.0
    for col, a in active:
        dx = col.x - cx
        dz = col.z - cz
        Ixx += a * (dx * dx + cell_i0)
        Izz += a * (dz * dz + cell_i0)
        Ixz += a * dx * dz

    # Slight regularization prevents division by zero on a single surviving column
    reg = cell_i0 * 0.35
    Ixx += reg
    Izz += reg
    det = Ixx * Izz - Ixz * Ixz
    if det < 1e-6:
        det = 1e-6

    # Solve I * bend_dir = torque  =>  hinge-steered bending direction!
    bx = (Izz * tx - Ixz * tz) / det
    bz = (-Ixz * tx + Ixx * tz) / det
    blen = hypot(bx, bz)

    if blen < 1e-5:
        ux, uz = 0.0, -1.0
        M_u = 0.0
    else:
        ux = bx / blen
        uz = bz / blen
        M_u = tx * ux + tz * uz
        if M_u < 0.0:
            ux, uz = -ux, -uz
            M_u = -M_u

    # Directional moment of inertia & extreme fiber distance along bending direction u
    I_u = Ixx * ux * ux + 2.0 * Ixz * ux * uz + Izz * uz * uz
    c_max = tr.cell_size * 0.5
    for col, a in active:
        proj = abs((col.x - cx) * ux + (col.z - cz) * uz) + tr.cell_size * 0.45
        if proj > c_max:
            c_max = proj

    # Peak fiber bending stress + axial compression load (pure physical units)
    bend_stress = (M_u * c_max / max(I_u, 1e-4))
    axial_stress = (tr.mass * GRAVITY / max(area, 0.1)) * 0.35
    stress = bend_stress + axial_stress
    ratio = stress / max(tr.wood_strength, 1.0)
    tr.stress_ratio = ratio

    # Elastic bend target (tree visibly leans slightly under stress before snapping!)
    if ratio > 0.44:
        lean_ang = min(0.115, ((ratio - 0.44) / 0.56) * 0.105)
        tr.target_lean = (ux * lean_ang, uz * lean_ang)
    else:
        tr.target_lean = (0.0, 0.0)

    # Creaking audio warning as fibers stretch near fracture!
    if allow_snap:
        stage = 0
        if ratio >= 0.86:
            stage = 3
        elif ratio >= 0.72:
            stage = 2
        elif ratio >= 0.58:
            stage = 1
        if stage > tr.creak_stage:
            tr.creak_stage = stage
            sfx("creak", 0.55 + stage * 0.15)
            burst("leaves", tr.com[0], tr.com[1] + 1.0, tr.com[2], 0.85)

    # Check fracture / snap condition!
    if allow_snap and (ratio >= 1.0 or tr.rem_frac <= 0.15):
        # Compute compression fulcrum point on the leading edge of remaining wood
        best_p = -99.0
        px, pz = cx, cz
        for col, a in active:
            p = (col.x - cx) * ux + (col.z - cz) * uz
            if p > best_p:
                best_p = p
                px = col.x
                pz = col.z
        # Blend fulcrum slightly inward from extreme edge (crushing wood hinge)
        px = cx * 0.45 + px * 0.55
        pz = cz * 0.45 + pz * 0.55
        trigger_tree_snap(tr, ux, uz, px, pz)
    return stress


def trigger_tree_snap(tr, dx, dz, px, pz):
    tr.state = "falling"
    tr.fall_dir = (dx, dz)
    # Verified axis: rot_axis((0,1,0), (dz, 0, -dx), ang) = (dx*sin, cos, dz*sin)
    tr.fall_axis = (dz, 0.0, -dx)
    tr.pivot = (px, CUT_Y, pz)
    init_lean = hypot(tr.elastic_lean[0], tr.elastic_lean[1])
    tr.fall_angle = max(0.03, init_lean)
    tr.fall_omega = 0.18   # Starts heavy & slow, accelerates realistically under gravity!
    g.shake = max(g.shake, 0.24)
    sfx("snap", 1.0)
    sfx("creak", 0.85)
    burst("snap_bits", px, CUT_Y, pz, 1.2)
    burst("sawdust", px, CUT_Y, pz, 1.3)
    burst("leaves", tr.com[0], tr.com[1], tr.com[2], 1.4)

    # Burst physical splinter chunks out of the snapping hinge!
    for k in range(9):
        ang = rnd(math.pi * 2.0)
        spd = 2.5 + rnd(4.5)
        spawn_wood_chip(
            px + (rnd(1.0) - 0.5) * 0.5,
            CUT_Y + (rnd(1.0) - 0.5) * 0.3,
            pz + (rnd(1.0) - 0.5) * 0.5,
            math.cos(ang) * spd - dx * 2.2,
            2.5 + rnd(3.5),
            math.sin(ang) * spd - dz * 2.2,
            0xe5be80 if k % 2 == 0 else tr.spec.bark_col,
            size=(0.12 + rnd(0.10), 0.24 + rnd(0.16), 0.10 + rnd(0.08)),
        )


def spawn_wood_chip(x, y, z, vx, vy, vz, col, size=None):
    if size is None:
        size = (0.14 + rnd(0.11), 0.10 + rnd(0.09), 0.18 + rnd(0.14))
    b = box_body(x, y, z, size[0], size[1], size[2], mass=0.35, color=col, tex="wood_cut", bounce=0.32, friction=0.72)
    b.vx = vx
    b.vy = vy
    b.vz = vz
    b.wx = (rnd(1.0) - 0.5) * 680.0
    b.wy = (rnd(1.0) - 0.5) * 680.0
    b.wz = (rnd(1.0) - 0.5) * 680.0
    g.chips.append(b)
    while len(g.chips) > MAX_CHIPS:
        old = g.chips.pop(0)
        if old.alive:
            old.remove()


def spawn_crash_debris(tr):
    # Spawn broken branch & bark chunks along the fallen trunk impact line
    dx, dz = tr.fall_dir
    for k in range(12):
        dist = 3.0 + rnd(tr.h - 2.0)
        side = (rnd(1.0) - 0.5) * 2.4
        px = tr.pivot[0] + dx * dist - dz * side
        pz = tr.pivot[2] + dz * dist + dx * side
        col = tr.spec.leaf_col if k % 3 == 0 else tr.spec.bark_col
        sz = (0.22 + rnd(0.22), 0.18 + rnd(0.18), 0.35 + rnd(0.35))
        b = box_body(px, 0.55 + rnd(0.5), pz, sz[0], sz[1], sz[2], mass=0.8, color=col, bounce=0.38, friction=0.7)
        b.vx = dx * (1.5 + rnd(2.5)) + (rnd(1.0) - 0.5) * 4.5
        b.vy = 2.8 + rnd(4.2)
        b.vz = dz * (1.5 + rnd(2.5)) + (rnd(1.0) - 0.5) * 4.5
        b.wx = (rnd(1.0) - 0.5) * 480.0
        b.wy = (rnd(1.0) - 0.5) * 480.0
        b.wz = (rnd(1.0) - 0.5) * 480.0
        g.chips.append(b)
        while len(g.chips) > MAX_CHIPS:
            old = g.chips.pop(0)
            if old.alive:
                old.remove()

    # Dust & leaf bursts along the impact line
    for frac in (0.35, 0.62, 0.88):
        dist = tr.h * frac
        ix = tr.pivot[0] + dx * dist
        iz = tr.pivot[2] + dz * dist
        burst("dust", ix, 0.3, iz, 1.35)
        if frac > 0.5:
            burst("leaves", ix, 0.8, iz, 1.6)


# ---------- Raycast Against Cut-Zone Wood Blocks ----------
def ray_aabb(ro, rd, bmin, bmax):
    tmin = 0.0
    tmax = 999.0
    nx = ny = nz = 0.0
    for i in range(3):
        if abs(rd[i]) < 1e-6:
            if ro[i] < bmin[i] or ro[i] > bmax[i]:
                return None
        else:
            inv = 1.0 / rd[i]
            t1 = (bmin[i] - ro[i]) * inv
            t2 = (bmax[i] - ro[i]) * inv
            sgn = -1.0
            if t1 > t2:
                t1, t2 = t2, t1
                sgn = 1.0
            if t1 > tmin:
                tmin = t1
                nx = sgn if i == 0 else 0.0
                ny = sgn if i == 1 else 0.0
                nz = sgn if i == 2 else 0.0
            if t2 < tmax:
                tmax = t2
            if tmin > tmax:
                return None
    if tmin <= 0.0:
        return None
    hit_p = (ro[0] + rd[0] * tmin, ro[1] + rd[1] * tmin, ro[2] + rd[2] * tmin)
    return (tmin, hit_p, (nx, ny, nz))


def find_aimed_block(ro, rd, max_dist=3.65):
    tr = g.tree
    if tr.state != "standing":
        return None
    best = None
    best_t = max_dist
    for b in tr.cells:
        if b.hp <= 0.01:
            continue
        hx = b.sx * 0.52
        hy = b.sy * 0.52
        hz = b.sz * 0.52
        res = ray_aabb(ro, rd, (b.x - hx, b.y - hy, b.z - hz), (b.x + hx, b.y + hy, b.z + hz))
        if res is not None and res[0] < best_t:
            best_t = res[0]
            best = (b, res[1], res[2], res[0])
    if best is not None:
        return best

    # Generous aim-assist: if player is close to the trunk and aiming near the cut band
    # (slightly above/below), snap to the nearest intact outer block along their look ray!
    p_dist = hypot(ro[0], ro[2])
    if p_dist < tr.r + 2.9:
        # Check intersection with trunk cylinder at cut height
        best_b = None
        best_score = 999.0
        for b in tr.cells:
            if b.hp <= 0.01:
                continue
            to_b = v_sub((b.x, b.y, b.z), ro)
            d = v_len(to_b)
            if d > max_dist or d < 0.2:
                continue
            proj = v_dot(to_b, rd)
            if proj < 0.2:
                continue
            perp_sq = d * d - proj * proj
            if perp_sq < 0.20 and d < best_score:
                best_score = d
                best_b = b
        if best_b is not None:
            n = v_norm((ro[0] - best_b.x, 0.0, ro[2] - best_b.z))
            hp = (best_b.x + n[0] * best_b.sx * 0.5, best_b.y, best_b.z + n[2] * best_b.sz * 0.5)
            return (best_b, hp, n, best_score)
    return None


def perform_chop_hit(power):
    # Power ranges from 0.45 (quick tap) to 1.0 (full heavy swing)
    ro, rd, _, _ = get_camera_basis()
    hit = find_aimed_block(ro, rd, max_dist=3.75)
    if hit is None:
        return False

    b, hp, nrm, dist = hit
    tr = g.tree
    tr.chops += 1

    # Damage primary hit block + slight kerf splash to immediate neighbor in same layer
    dmg = 0.52 + power * 0.62
    prev_hp = b.hp
    b.hp = max(0.0, b.hp - dmg)
    b.exposed = True

    # Axe blade width chips adjacent accessible blocks slightly (clean realistic kerf!)
    for nb in tr.cells:
        if nb is b or nb.hp <= 0.01 or nb.layer != b.layer:
            continue
        if abs(nb.gx - b.gx) + abs(nb.gz - b.gz) == 1:
            if hypot(ro[0] - nb.x, ro[2] - nb.z) <= dist + 0.45:
                nb.hp = max(0.0, nb.hp - dmg * (0.40 + power * 0.22))
                nb.exposed = True

    # Mark neighbors of a destroyed block as exposed fresh interior wood!
    for cell in tr.cells:
        if cell.hp <= 0.01:
            for nb in tr.cells:
                if nb.hp > 0.01 and abs(nb.gx - cell.gx) + abs(nb.gz - cell.gz) <= 1 and abs(nb.layer - cell.layer) <= 1:
                    nb.exposed = True

    # Sound & tactile juice!
    if power > 0.65:
        sfx("chop_deep", 0.95)
    else:
        sfx("chop", 0.90)
    sfx("chip", 0.55 + power * 0.35)

    g.shake = max(g.shake, 0.08 + power * 0.10)
    g.hitstop = 0.032 + power * 0.025
    tr.wobble_t = 0.24
    tr.wobble_dir = (-nrm[0], -nrm[2])

    # Particles at exact chop point!
    yaw_out = math.degrees(math.atan2(nrm[0], -nrm[2]))
    burst("chips", hp[0], hp[1], hp[2], 0.85 + power * 0.5, yaw_out)
    burst("sawdust", hp[0], hp[1], hp[2], 0.8 + power * 0.4, yaw_out)

    # Shake a few leaves loose from the canopy high above!
    if rnd(1.0) < 0.65 + power * 0.3:
        burst("leaves", tr.com[0] + (rnd(1.0) - 0.5) * 2.0, tr.com[1] + 0.6, tr.com[2] + (rnd(1.0) - 0.5) * 2.0, 0.85)

    # Spawn REAL physical PYX box_body wood chips flying sideways off the axe blade!
    n_chips = 2 if power < 0.65 else 3
    tang_x = -nrm[2]
    tang_z = nrm[0]
    for k in range(n_chips):
        side = (-1.0 if k % 2 == 0 else 1.0) * (1.8 + rnd(2.2))
        out_spd = 1.4 + rnd(1.8) + power * 1.1
        col = tr.spec.bark_col if (b.is_outer and prev_hp > 0.7 and k == 0) else 0xe6be82
        big = 1.15 if (b.hp <= 0.01 and k == 0) else 0.85
        spawn_wood_chip(
            hp[0] + nrm[0] * 0.10,
            hp[1] + (rnd(1.0) - 0.5) * 0.14,
            hp[2] + nrm[2] * 0.10,
            nrm[0] * out_spd + tang_x * side,
            1.4 + rnd(2.0) + power * 0.7,
            nrm[2] * out_spd + tang_z * side,
            col,
            size=(0.11 * big, 0.075 * big, 0.17 * big),
        )

    # Re-evaluate physical balance, hinge stress & fracture!
    evaluate_tree_equilibrium(tr, allow_snap=True)
    return True


# ---------- Scoring & Landing Evaluation ----------
def evaluate_landing(tr):
    dx, dz = tr.fall_dir
    fall_deg = math.degrees(math.atan2(dx, -dz))
    err = abs(wrap_deg(fall_deg - tr.spec.target_deg))
    tol = tr.spec.target_tol

    # Check if the fallen trunk smashed any clearing obstacle!
    hit_obs = None
    for okind, ox, oz, orad, oyaw in tr.spec.obstacles:
        # Closest distance from obstacle center (ox, oz) to fallen trunk segment (pivot -> pivot + dir*h)
        vx = ox - tr.pivot[0]
        vz = oz - tr.pivot[2]
        proj = clamp(vx * dx + vz * dz, 1.5, tr.h)
        cx = tr.pivot[0] + dx * proj
        cz = tr.pivot[2] + dz * proj
        if hypot(ox - cx, oz - cz) < orad + 0.75:
            hit_obs = okind
            break
    tr.hit_obstacle = hit_obs

    g.res_err = err
    g.res_fall_deg = fall_deg
    g.res_hit_obs = hit_obs
    g.res_chops = tr.chops

    if hit_obs == "cabin":
        g.res_title = "CABIN SMASHED!"
        g.res_sub = "WATCH OUT FOR THAT ROOF!"
        g.res_col = 0xff5a52
        g.res_stars = 0
        g.res_pts = 0
        g.res_pass = False
        sfx("miss", 0.9)
    elif err <= 5.5:
        g.res_title = "BULLSEYE FELL!"
        g.res_sub = "MASTER LUMBERJACK!"
        g.res_col = 0xffd84a
        g.res_stars = 3
        g.res_pts = 500 + max(0, (24 - tr.chops) * 15)
        g.res_pass = True
        sfx("win", 0.95)
    elif err <= tol:
        g.res_title = "CLEAN DROP!"
        g.res_sub = "RIGHT IN THE TARGET ZONE"
        g.res_col = 0x6ee07a
        g.res_stars = 2
        g.res_pts = 300 + max(0, (24 - tr.chops) * 10)
        g.res_pass = True
        sfx("win", 0.85)
    elif err <= tol + 9.0:
        g.res_title = "CLOSE CALL!"
        g.res_sub = "CLIPPED THE EDGE OF THE ZONE"
        g.res_col = 0xf5a842
        g.res_stars = 1
        g.res_pts = 150
        g.res_pass = True
        sfx("win", 0.65)
    else:
        g.res_title = "OFF TARGET!"
        g.res_sub = "LOOK UP TO READ THE WEIGHT!"
        g.res_col = 0xff6a52
        g.res_stars = 0
        g.res_pts = 0
        g.res_pass = False
        sfx("miss", 0.85)

    if g.res_pass:
        g.score += g.res_pts
        g.trees_felled += 1
        if g.score > g.best_score:
            g.best_score = g.score


# ---------- Camera & Input ----------
def get_camera_basis():
    # Yaw: 0 faces -Z (North), +90 faces +X (East)
    yr = math.radians(g.yaw)
    pr = math.radians(clamp(g.pitch, -52.0, 80.0))
    cp = math.cos(pr)
    fwd = (cp * math.sin(yr), math.sin(pr), -cp * math.cos(yr))
    right = (math.cos(yr), 0.0, math.sin(yr))
    up = v_cross(right, fwd)
    bob_y = math.sin(g.walk_phase * 2.0) * 0.045 * g.walk_blend
    sx = (rnd(1.0) - 0.5) * g.shake * 0.22
    sy = (rnd(1.0) - 0.5) * g.shake * 0.22
    eye = (g.px + sx, PLAYER_EYE_H + bob_y + sy, g.pz)
    return (eye, fwd, right, up)


def load_level(level):
    clear_bodies()
    clear_fx()
    g.level = level
    g.chips = []
    spec = make_tree_spec(level)
    g.tree = build_tree(spec)

    # Start player standing right in front of the tree at an oblique angle to see both trunk and target flags!
    start_ang = math.radians(spec.target_deg + 148.0)
    g.px = math.sin(start_ang) * 3.1
    g.pz = -math.cos(start_ang) * 3.1
    g.vx = 0.0
    g.vz = 0.0
    # Face directly toward the tree at (0, 0)
    g.yaw = math.degrees(math.atan2(-g.px, g.pz))
    g.pitch = -6.0
    g.walk_phase = 0.0
    g.walk_blend = 0.0
    g.step_timer = 0.0

    # Axe swing state
    g.axe_state = "idle"     # idle / charge / swing / stick / recover
    g.axe_t = 0.0
    g.axe_charge = 0.0
    g.axe_power = 0.5
    g.axe_hit_done = False

    # Feedback & overlays
    g.shake = 0.0
    g.hitstop = 0.0
    g.msg = ""
    g.msg_t = -10.0
    g.banner_t = t()
    g.result_shown = False
    g.result_t = 0.0


def _init():
    stop_sounds()
    clear_bodies()
    clear_fx()
    build_background_forest()
    g.state = "title"        # title / play / result
    g.score = 0
    g.trees_felled = 0
    g.level = 1
    load_level(1)


def update_controls(d):
    tr = g.tree

    # --- 1. Pure Keyboard Movement Around the Tree (WASD / Arrows) ---
    # Left/Right circles smoothly around the trunk at your current radius;
    # Up/Down walks closer to chop or backs up to inspect the full tree!
    in_r = (1.0 if btn(1) else 0.0) - (1.0 if btn(0) else 0.0)
    in_f = (1.0 if btn(2) else 0.0) - (1.0 if btn(3) else 0.0)

    r_now = max(0.2, hypot(g.px, g.pz))
    ang_now = math.atan2(g.px, g.pz)  # polar angle around tree

    # Smooth angular orbit speed (feels precise close-up, brisk further out)
    orbit_lin = 3.8
    ang_spd = min(1.55, orbit_lin / max(r_now, 1.5))
    new_ang = ang_now + in_r * ang_spd * d
    new_r = r_now - in_f * 4.4 * d

    stump_r = tr.r + PLAYER_R + 0.18
    new_r = clamp(new_r, stump_r, CLEARING_R)

    tx = math.sin(new_ang) * new_r
    tz = math.cos(new_ang) * new_r

    # Smooth position blend for responsive yet weighty footsteps
    blend = min(1.0, d * 14.0)
    nx = g.px + (tx - g.px) * blend + g.vx * d
    nz = g.pz + (tz - g.pz) * blend + g.vz * d
    g.vx *= max(0.0, 1.0 - d * 7.0)
    g.vz *= max(0.0, 1.0 - d * 7.0)

    # Keep outside stump & clearing obstacles
    td = hypot(nx, nz)
    if td < stump_r:
        if td < 1e-4:
            nx, nz = 0.0, stump_r
        else:
            nx = nx / td * stump_r
            nz = nz / td * stump_r

    for okind, ox, oz, orad, oyaw in tr.spec.obstacles:
        od = hypot(nx - ox, nz - oz)
        min_d = orad + PLAYER_R
        if od < min_d and od > 1e-4:
            nx = ox + (nx - ox) / od * min_d
            nz = oz + (nz - oz) / od * min_d

    cd = hypot(nx, nz)
    if cd > CLEARING_R:
        nx = nx / cd * CLEARING_R
        nz = nz / cd * CLEARING_R

    moved = hypot(nx - g.px, nz - g.pz) / max(d, 1e-4)
    g.px = nx
    g.pz = nz

    g.walk_blend += ((1.0 if moved > 0.6 else 0.0) - g.walk_blend) * min(1.0, d * 9.0)
    if moved > 0.6:
        g.walk_phase += d * 5.2
        g.step_timer -= d
        if g.step_timer <= 0.0:
            g.step_timer = 0.42
            sfx("step", 0.35)

    # --- 2. Camera: Always Faces the Tree! Hold X to Look Up! ---
    dist = max(0.5, hypot(g.px, g.pz))
    if tr.state == "standing":
        want_yaw = math.degrees(math.atan2(-g.px, g.pz))
        if btn(5):
            # Hold X / K: smoothly tilt straight UP at the upper trunk & heavy canopy limbs!
            canopy_y = tr.h * 0.72
            want_pitch = clamp(math.degrees(math.atan2(canopy_y - PLAYER_EYE_H, max(dist, 1.2))), 34.0, 74.0)
        else:
            # Default: locked cleanly onto the cut zone when close, lifting slightly as you back up!
            if dist <= 3.6:
                want_pitch = math.degrees(math.atan2(CUT_Y - PLAYER_EYE_H, dist))
            else:
                k = clamp((dist - 3.6) / 6.0, 0.0, 1.0)
                close_p = math.degrees(math.atan2(CUT_Y - PLAYER_EYE_H, 3.6))
                far_p = math.degrees(math.atan2(tr.h * 0.42 - PLAYER_EYE_H, dist))
                want_pitch = close_p + (far_p - close_p) * k
    else:
        # While falling / settled, smoothly track the upper trunk as it crashes down!
        com_rel = v_sub(tr.com, tr.pivot)
        com_w = v_add(tr.pivot, rot_axis(com_rel, tr.fall_axis, tr.fall_angle))
        dx_c = com_w[0] - g.px
        dz_c = com_w[2] - g.pz
        hd = max(0.5, hypot(dx_c, dz_c))
        want_yaw = math.degrees(math.atan2(dx_c, -dz_c))
        want_pitch = clamp(math.degrees(math.atan2(com_w[1] - PLAYER_EYE_H, hd)), -22.0, 58.0)

    g.yaw += wrap_deg(want_yaw - g.yaw) * min(1.0, d * 14.0)
    g.pitch += (want_pitch - g.pitch) * min(1.0, d * 10.0)

    # --- 3. Axe Charge & Swing (Space / Z / J) ---
    chop_down = btn(4)
    chop_pressed = btnp(4)

    if g.axe_state == "idle":
        if chop_pressed:
            g.axe_state = "charge"
            g.axe_charge = 0.0
            g.axe_t = 0.0
    elif g.axe_state == "charge":
        g.axe_charge = min(1.0, g.axe_charge + d * 1.45)
        if not chop_down or g.axe_charge >= 1.0:
            g.axe_power = 0.35 + g.axe_charge * 0.65
            g.axe_state = "swing"
            g.axe_t = 0.0
            g.axe_hit_done = False
            sfx("swing", 0.45 + g.axe_power * 0.35)
    elif g.axe_state == "swing":
        g.axe_t += d
        swing_dur = 0.145
        if g.axe_t >= swing_dur * 0.68 and not g.axe_hit_done:
            g.axe_hit_done = True
            if perform_chop_hit(g.axe_power):
                g.axe_state = "stick"
                g.axe_t = 0.0
                return
            elif tr.state == "standing" and dist > tr.r + 2.9:
                g.msg = "STEP CLOSER TO CHOP! (W / UP)"
                g.msg_t = t()
        if g.axe_t >= swing_dur:
            g.axe_state = "recover"
            g.axe_t = 0.0
    elif g.axe_state == "stick":
        g.axe_t += d
        if g.axe_t >= 0.075:
            g.axe_state = "recover"
            g.axe_t = 0.0
    elif g.axe_state == "recover":
        g.axe_t += d
        if g.axe_t >= 0.21:
            g.axe_state = "idle"
            g.axe_t = 0.0


def update_tree_physics(d):
    tr = g.tree
    if tr.wobble_t > 0.0:
        tr.wobble_t = max(0.0, tr.wobble_t - d)

    if tr.state == "standing":
        # Smooth elastic lean under load
        elx = tr.elastic_lean[0] + (tr.target_lean[0] - tr.elastic_lean[0]) * min(1.0, d * 5.5)
        elz = tr.elastic_lean[1] + (tr.target_lean[1] - tr.elastic_lean[1]) * min(1.0, d * 5.5)
        tr.elastic_lean = (elx, elz)
        # Re-check equilibrium while leaning (P-delta feedback!)
        if tr.stress_ratio > 0.75:
            evaluate_tree_equilibrium(tr, allow_snap=True)

    elif tr.state == "falling":
        # Real rigid-body rotational gravity around the hinge fulcrum!
        com_rel = v_sub(tr.com, tr.pivot)
        com_rot = rot_axis(com_rel, tr.fall_axis, tr.fall_angle)
        # Horizontal lever arm along fall direction
        dx, dz = tr.fall_dir
        lever = com_rot[0] * dx + com_rot[2] * dz
        # Torque = M * g * lever (always positive once tipped!)
        tau = tr.mass * GRAVITY * max(0.35, lever)
        # Hinge wood friction tears off below 32 degrees
        if tr.fall_angle < 0.56:
            tau *= 0.84
        alpha = tau / tr.inertia
        tr.fall_omega += alpha * d
        tr.fall_angle += tr.fall_omega * d

        # Dramatic secondary hinge fiber pops as it tips!
        if tr.fall_angle > 0.28 and not tr.hinge_pop1:
            tr.hinge_pop1 = True
            sfx("chip", 0.9)
            burst("snap_bits", tr.pivot[0], tr.pivot[1], tr.pivot[2], 0.9)
        if tr.fall_angle > 0.55 and not tr.hinge_pop2:
            tr.hinge_pop2 = True
            sfx("snap", 0.75)
            burst("leaves", tr.pivot[0] + dx * tr.h * 0.5, tr.h * 0.65, tr.pivot[2] + dz * tr.h * 0.5, 1.3)

        # Ground contact angle (trunk radius + foliage cushion keeps center ~0.7m off floor)
        ground_ang = math.pi * 0.5 - math.asin(clamp(0.45 / max(tr.h * 0.6, 2.0), 0.0, 0.25))
        if tr.fall_angle >= ground_ang:
            tr.fall_angle = ground_ang
            impact_spd = abs(tr.fall_omega)

            # Check if the player stood right under the falling trunk!
            if tr.bounces == 0 and not tr.bonked_player:
                vx = g.px - tr.pivot[0]
                vz = g.pz - tr.pivot[2]
                proj = vx * dx + vz * dz
                if 1.2 < proj < tr.h + 1.0:
                    cx = tr.pivot[0] + dx * proj
                    cz = tr.pivot[2] + dz * proj
                    if hypot(g.px - cx, g.pz - cz) < 1.35:
                        tr.bonked_player = True
                        # Push player safely aside with a funny bonk!
                        side_x, side_z = -dz, dx
                        g.vx += side_x * 9.0
                        g.vz += side_z * 9.0
                        g.shake = 0.75
                        g.msg = "TIMBER! WATCH YOUR HEAD!"
                        g.msg_t = t()

            if tr.bounces == 0:
                sfx("crash", 1.0)
                g.shake = max(g.shake, 0.58)
                spawn_crash_debris(tr)
            elif impact_spd > 0.25:
                sfx("chop_deep", min(0.8, impact_spd * 0.6))
                g.shake = max(g.shake, min(0.25, impact_spd * 0.2))

            tr.bounces += 1
            if tr.bounces <= 2 and impact_spd > 0.22:
                tr.fall_omega = -impact_spd * 0.25
            else:
                tr.fall_omega = 0.0
                tr.state = "settled"
                tr.settle_t = t()
                evaluate_landing(tr)

    elif tr.state == "settled":
        if not g.result_shown and t() - tr.settle_t > 0.65:
            g.result_shown = True
            g.result_t = t()
            g.state = "result"


def _update():
    d = min(dt(), 0.05)
    g.shake = max(0.0, g.shake - d * 1.45)

    if g.state == "title":
        # Gentle scenic orbit around the tree on the title screen
        if btnp(4):
            g.state = "play"
            sfx("chop", 0.75)
            g.banner_t = t()
        return

    if g.hitstop > 0.0:
        g.hitstop = max(0.0, g.hitstop - d)
        return

    if g.state == "play":
        update_controls(d)
        update_tree_physics(d)

    elif g.state == "result":
        # Still let player orbit / admire their handiwork!
        update_controls(d)
        if t() - g.result_t > 0.45:
            if btnp(4):
                if g.res_pass:
                    load_level(g.level + 1)
                else:
                    load_level(g.level)
                g.state = "play"
            elif btnp(5):
                # Retry same tree even if passed!
                load_level(g.level)
                g.state = "play"


# ---------- Rendering ----------
def draw_target_zone(spec):
    tr = math.radians(spec.target_deg)
    dx, dz = math.sin(tr), -math.cos(tr)
    rx, rz = math.cos(tr), math.sin(tr)
    ry_deg = spec.target_deg
    tol_rad = math.radians(spec.target_tol)

    # Central bullseye landing tarp!
    bx, bz = dx * 7.8, dz * 7.8
    cube(bx, 0.025, bz, 2.7, 0.04, 3.8, 0xffffff, 0, ry_deg, 0, "target")

    # Inner & outer landing corridor strips along target axis
    cube(dx * 4.2, 0.018, dz * 4.2, 1.4, 0.03, 3.0, 0xd8c682, 0, ry_deg, 0, False)
    cube(dx * 11.2, 0.018, dz * 11.2, 2.2, 0.03, 2.8, 0xd8c682, 0, ry_deg, 0, False)

    # Surveyor boundary stakes & hazard tape along left & right edges of the target wedge!
    for side in (-1.0, 1.0):
        ang = tr + side * tol_rad
        sdx, sdz = math.sin(ang), -math.cos(ang)
        for dist in (3.5, 6.8, 10.2, 13.0):
            sx, sz = sdx * dist, sdz * dist
            # Red/white striped wooden stake
            cube(sx, 0.35, sz, 0.14, 0.72, 0.14, 0xe8dfd0)
            cube(sx, 0.58, sz, 0.16, 0.22, 0.16, 0xe24234)

    # Tall twin goal pennant flags at far end of the target lane (visible from anywhere!)
    wave = math.sin(t() * 5.0) * 10.0
    for side in (-1.0, 1.0):
        ang = tr + side * tol_rad
        fx, fz = math.sin(ang) * 13.2, -math.cos(ang) * 13.2
        cyl(fx, 0.0, fz, 0.07, 3.2, 0xd8d0c0)
        cube(fx + rx * 0.45 * (-side), 2.85, fz + rz * 0.45 * (-side), 0.95, 0.55, 0.06, 0xff5238, 0, ry_deg + wave, 0)

    # Center bullseye beacon flag beyond the tarp
    cx, cz = dx * 13.8, dz * 13.8
    cyl(cx, 0.0, cz, 0.06, 2.4, 0xffe066)
    cube(cx, 2.35, cz, 0.45, 0.45, 0.45, 0xffd040, 0, t() * 70.0, 0)


def draw_obstacles(spec):
    for okind, ox, oz, orad, oyaw in spec.obstacles:
        if okind == "cabin":
            # Cozy PSX log cabin!
            cube(ox, 1.35, oz, 3.6, 2.7, 3.2, 0xc8986c, 0, oyaw, 0, "cabin")
            # Pitched dark-shingle roof (two angled slabs)
            yr = math.radians(oyaw)
            rx, rz = math.cos(yr), math.sin(yr)
            cube(ox - rx * 0.95, 3.05, oz - rz * 0.95, 2.45, 0.24, 3.7, 0x5c3428, 0, oyaw, 28)
            cube(ox + rx * 0.95, 3.05, oz + rz * 0.95, 2.45, 0.24, 3.7, 0x502c22, 0, oyaw, -28)
            # Warm glowing window + door
            fx, fz = math.sin(yr), -math.cos(yr)
            cube(ox - fx * 1.62, 1.0, oz - fz * 1.62, 0.85, 1.8, 0.12, 0x4e301c, 0, oyaw, 0)
            cube(ox - fx * 1.62 + rx * 0.95, 1.55, oz - fz * 1.62 + rz * 0.95, 0.65, 0.65, 0.12, 0xffe484, 0, oyaw, 0)
            # Stone chimney
            cube(ox + rx * 1.1, 3.55, oz + rz * 1.1, 0.65, 1.6, 0.65, 0x8c8a86, 0, oyaw, 0, "stone")
        elif okind == "boulder":
            cube(ox, orad * 0.45, oz, orad * 1.45, orad * 1.05, orad * 1.35, 0x90928e, 12, oyaw, -8, "stone")
            cube(ox + 0.35, orad * 0.32, oz - 0.25, orad * 0.95, orad * 0.72, orad * 0.95, 0x7c807a, -10, oyaw + 35, 14, "stone")


def draw_background_forest():
    for tx, tz, h, r, shade in g.bg_trees:
        cyl(tx, 0.0, tz, r * 0.16, h * 0.42, 0x5e402a)
        # Layered low-poly pine silhouettes
        cube(tx, h * 0.46, tz, r * 1.45, h * 0.30, r * 1.45, shade, 0, tx * 11.0, 0, "leaves")
        cube(tx, h * 0.70, tz, r * 1.05, h * 0.28, r * 1.05, shade, 0, tx * 11.0 + 45.0, 0, "leaves")
        cube(tx, h * 0.90, tz, r * 0.58, h * 0.22, r * 0.58, shade, 0, tx * 11.0 + 22.0, 0, "leaves")


def draw_tree(aimed_block):
    tr = g.tree
    spec = tr.spec

    # --- 1. Solid Stump & Root Flare (below cut zone: y = 0 .. 0.84) ---
    stump_h = CUT_Y - CUT_HALF_H + 0.02
    cyl(0.0, 0.0, 0.0, tr.r * 1.04, stump_h, spec.bark_col, "bark")
    # Flared ground roots gripping the soil
    for k in range(5):
        ra = k * (math.pi * 2.0 / 5.0) + 0.3
        rx = math.sin(ra) * (tr.r * 0.95)
        rz = -math.cos(ra) * (tr.r * 0.95)
        cube(rx, 0.22, rz, tr.r * 0.42, 0.46, tr.r * 0.75, spec.bark_col, 24, math.degrees(ra), 0, "bark")

    # Fresh wood cap on top of stump (visible as you carve blocks away!)
    cyl(0.0, stump_h - 0.02, 0.0, tr.r * 0.95, 0.05, 0xddb67a, "wood_cut")

    # --- 2. Choppable Cut-Zone Wood Blocks (still attached to stump/base) ---
    for b in tr.cells:
        if b.hp <= 0.01:
            continue
        # When tree has snapped & fallen away, only leave ragged splinter stubs at the stump!
        if tr.state != "standing":
            if b.layer == 1:
                continue
            sh = b.sy * 0.38 * b.hp
            cube(b.x, CUT_Y - CUT_HALF_H + sh * 0.5, b.z, b.sx * 0.82, sh, b.sz * 0.82, 0xe4be82, 0, 0, 0, "wood_cut")
            continue

        # Standing: scale chipped block slightly to show real carved bite!
        s_scale = 0.62 + 0.38 * b.hp
        is_aim = (aimed_block is not None and aimed_block[0] is b)
        if b.exposed or b.hp < 0.99 or not b.is_outer:
            col = 0xf0cc8e if b.hp < 0.99 else 0xe2ba7c
            tex = "wood_cut"
        else:
            col = spec.bark_col
            tex = "bark"
        if is_aim:
            # Subtle warm highlight showing exact wood block your axe will strike!
            col = 0xffe2a0 if tex == "wood_cut" else 0xb48458
        cube(b.x, b.y, b.z, b.sx * s_scale, b.sy * s_scale, b.sz * s_scale, col, 0, 0, 0, tex)

    # --- 3. Upper Tree (Trunk Segments, Branches, Foliage) with Live Physics Transform! ---
    if tr.state == "standing":
        # Elastic lean + chop impact wobble!
        wx = tr.elastic_lean[0]
        wz = tr.elastic_lean[1]
        if tr.wobble_t > 0.0:
            w_amp = math.sin(tr.wobble_t * 42.0) * (tr.wobble_t / 0.24) * 0.018
            wx += tr.wobble_dir[0] * w_amp
            wz += tr.wobble_dir[1] * w_amp
        lean_ang = hypot(wx, wz)
        if lean_ang > 1e-5:
            lx, lz = wx / lean_ang, wz / lean_ang
            axis = (lz, 0.0, -lx)
        else:
            axis = (1.0, 0.0, 0.0)
        pivot = (tr.centroid[0], CUT_Y, tr.centroid[1])
        ang = lean_ang
    else:
        pivot = tr.pivot
        axis = tr.fall_axis
        ang = tr.fall_angle

    def xform(p):
        rel = v_sub(p, pivot)
        rot = rot_axis(rel, axis, ang)
        return v_add(pivot, rot)

    # Fresh pale wood underside of the upper trunk (visible when snapped/leaning!)
    base_cap = xform((0.0, CUT_Y + CUT_HALF_H + 0.02, 0.0))
    up_dir = rot_axis((0.0, 1.0, 0.0), axis, ang)
    ux_c, uy_c, uz_c = basis_from_up(up_dir)
    draw_box_basis(base_cap, (tr.r * 1.65, 0.08, tr.r * 1.65), ux_c, uy_c, uz_c, 0xdfb87c, "wood_cut")

    # Draw upper trunk segments
    for p0, p1, w, d, m in tr.trunk_segs:
        draw_segment(xform(p0), xform(p1), w, d, spec.bark_col, "bark")

    # Draw limbs/branches
    for p0, p1, th, m in tr.limbs:
        draw_segment(xform(p0), xform(p1), th, th, spec.bark_col, "bark")

    # Draw foliage clusters (rotated cleanly with the tree!)
    f_ux = rot_axis((1.0, 0.0, 0.0), axis, ang)
    f_uy = rot_axis((0.0, 1.0, 0.0), axis, ang)
    f_uz = rot_axis((0.0, 0.0, 1.0), axis, ang)
    for pos, sx, sy, sz, col, m in tr.foliage:
        wp = xform(pos)
        draw_box_basis(wp, (sx, sy, sz), f_ux, f_uy, f_uz, col, "leaves")


def draw_first_person_axe(eye, fwd, right, up):
    # Compute smooth viewmodel offset & swing angles in camera space!
    bob_x = math.cos(g.walk_phase) * 0.022 * g.walk_blend
    bob_y = abs(math.sin(g.walk_phase)) * 0.024 * g.walk_blend
    idle_y = math.sin(t() * 2.1) * 0.008

    # Default held position (bottom-right of first-person screen)
    ox = 0.34 + bob_x
    oy = -0.28 - bob_y + idle_y
    oz = 0.58       # distance forward from eye

    # Local axe orientation angles (in radians)
    pitch_a = 0.20  # slight tilt forward
    yaw_a = -0.25   # angled slightly inward
    roll_a = 0.14

    if g.axe_state == "charge":
        c = g.axe_charge
        # Pull axe back & high to the right, trembling slightly at max charge!
        trem = math.sin(t() * 48.0) * 0.008 * c if c > 0.7 else 0.0
        ox += 0.14 * c + trem
        oy += 0.15 * c + trem
        oz -= 0.10 * c
        pitch_a -= 0.65 * c
        yaw_a -= 0.45 * c
        roll_a -= 0.55 * c
    elif g.axe_state == "swing":
        p = clamp(g.axe_t / 0.145, 0.0, 1.0)
        # Snappy ease-out diagonal chop into the center crosshair!
        s = 1.0 - (1.0 - p) * (1.0 - p) * (1.0 - p)
        c = g.axe_charge
        ox = (0.34 + 0.14 * c) + (-0.30 - 0.14 * c) * s
        oy = (-0.28 + 0.15 * c) + (-0.01 - 0.15 * c) * s
        oz = (0.58 - 0.10 * c) + (0.22 + 0.10 * c) * s
        pitch_a = (0.20 - 0.65 * c) + (1.05 + 0.65 * c) * s
        yaw_a = (-0.25 - 0.45 * c) + (0.78 + 0.45 * c) * s
        roll_a = (0.14 - 0.55 * c) + (0.85 + 0.55 * c) * s
    elif g.axe_state == "stick":
        # Brief tactile bite into the timber right at crosshair!
        ox = 0.04
        oy = -0.29
        oz = 0.80
        pitch_a = 1.25
        yaw_a = 0.53
        roll_a = 0.98
    elif g.axe_state == "recover":
        p = clamp(g.axe_t / 0.21, 0.0, 1.0)
        s = p * p * (3.0 - 2.0 * p)
        ox = 0.04 + (0.34 - 0.04) * s
        oy = -0.29 + (-0.28 - (-0.29)) * s
        oz = 0.80 + (0.58 - 0.80) * s
        pitch_a = 1.25 + (0.20 - 1.25) * s
        yaw_a = 0.53 + (-0.25 - 0.53) * s
        roll_a = 0.98 + (0.14 - 0.98) * s

    # Base pivot in world space
    base = v_add(eye, v_add(v_scale(right, ox), v_add(v_scale(up, oy), v_scale(fwd, oz))))

    # Camera orthonormal axes -> rotate by axe pose angles
    ax = right
    ay = up
    az = v_scale(fwd, -1.0)  # local -Z points forward into screen

    def rot_basis(bx, by, bz, axis, ang):
        return (rot_axis(bx, axis, ang), rot_axis(by, axis, ang), rot_axis(bz, axis, ang))

    ax, ay, az = rot_basis(ax, ay, az, ay, yaw_a)
    ax, ay, az = rot_basis(ax, ay, az, ax, -pitch_a)
    ax, ay, az = rot_basis(ax, ay, az, az, roll_a)

    def draw_axe_part(lx, ly, lz, sx, sy, sz, col, tex=False):
        wp = v_add(base, v_add(v_scale(ax, lx), v_add(v_scale(ay, ly), v_scale(az, lz))))
        draw_box_basis(wp, (sx, sy, sz), ax, ay, az, col, tex)

    # Hickory wood handle + dark leather grip wrap
    draw_axe_part(0.0, -0.14, 0.0, 0.044, 0.24, 0.052, 0x4a2c1c)                # leather grip
    draw_axe_part(0.0, 0.14, 0.0, 0.040, 0.42, 0.048, 0xb8824c, "wood_cut")     # main shaft
    draw_axe_part(0.0, 0.36, 0.0, 0.048, 0.09, 0.062, 0x424852)                 # iron eye collar

    # Forged steel axe head (pointing forward along -az)
    blade_col = 0xc8d4e0 if g.axe_state != "charge" else (0xffe8a8 if g.axe_charge > 0.8 else 0xd2dce6)
    draw_axe_part(0.0, 0.36, 0.05, 0.056, 0.10, 0.07, 0x586270)                 # flat rear poll
    draw_axe_part(0.0, 0.36, -0.08, 0.042, 0.14, 0.14, 0x7b8898)                # cheek
    draw_axe_part(0.0, 0.36, -0.18, 0.022, 0.20, 0.10, blade_col)               # sharp flared bit
    draw_axe_part(0.0, 0.36, -0.23, 0.010, 0.21, 0.03, 0xf2f8ff)                # honed steel edge!


def draw_centered_text(s, y, col):
    x = max(2, 160 - (len(s) * 7) // 2)
    text(s, x, y, col)


def draw_hud(aimed_block):
    tr = g.tree
    spec = tr.spec

    # --- 1. Center Crosshair ---
    cx, cy = 160, 120
    in_range = aimed_block is not None and tr.state == "standing"
    ch_col = 0xffd84a if in_range else 0xd8e0d8
    rect(cx - 4, cy, 3, 1, ch_col)
    rect(cx + 2, cy, 3, 1, ch_col)
    rect(cx, cy - 4, 1, 3, ch_col)
    rect(cx, cy + 2, 1, 3, ch_col)
    if in_range:
        rect(cx, cy, 1, 1, 0xffffff)

    # --- 2. Top-Left Tree Status Card ---
    title_s = "#" + str(spec.level) + " " + spec.name
    stat_s = "CHOPS:" + str(tr.chops) + " PTS:" + str(g.score)
    card_w = max(len(title_s), len(stat_s)) * 7 + 10
    rect(4, 4, card_w, 26, 0x161c18)
    rect(4, 4, card_w, 1, 0x628058)
    text(title_s, 9, 6, 0xffd84a)
    text(stat_s, 9, 18, 0xd8e6d4)

    # --- 3. Top-Right Target Direction Compass ---
    # Shows where the Target Zone lies relative to where you're currently facing!
    rect(236, 4, 80, 26, 0x161c18)
    rect(236, 4, 80, 1, 0xe2523a)
    text("TARGET DIR", 241, 6, 0xffb89a)
    rel_deg = wrap_deg(spec.target_deg - g.yaw)
    bar_x = 242
    bar_w = 68
    rect(bar_x, 20, bar_w, 4, 0x2c362e)
    rect(bar_x + bar_w // 2, 19, 1, 6, 0x809482)  # center (ahead)
    ind_x = int(bar_x + bar_w * 0.5 + clamp(rel_deg / 90.0, -1.0, 1.0) * (bar_w * 0.45))
    rect(ind_x - 2, 18, 5, 8, 0xff5238 if abs(rel_deg) > 20.0 else 0x70e87a)

    # --- 4. Bottom-Left Stump Cross-Section Cut Diagram (Live Wood + Target Arrow) ---
    # Lets you see your exact notch & remaining hinge wood clearly at 320x240!
    if tr.state == "standing":
        mx, my = 6, 184
        rect(mx, my, 46, 50, 0x161c18)
        rect(mx, my, 46, 1, 0x8a6a4a)
        text("CUT", mx + 12, my + 2, 0xc8b48c)
        # Draw 5x5 wood cross-section in world XZ (up = North -Z, right = East +X)
        gx0 = mx + 23
        gy0 = my + 31
        for col in tr.cols:
            sup = col_support(col)
            px = gx0 + col.gx * 5 - 2
            py = gy0 + col.gz * 5 - 2
            if sup <= 0.01:
                rect(px, py, 4, 4, 0x26201c)  # chopped away!
            elif sup < 0.7:
                rect(px, py, 4, 4, 0xc89a5c)  # partially cut
            else:
                rect(px, py, 4, 4, 0x8e6038 if col.is_outer else 0xe2bc7e)

        # Target direction pip on rim of stump diagram
        tr_rad = math.radians(spec.target_deg)
        tx_p = int(gx0 + math.sin(tr_rad) * 16)
        ty_p = int(gy0 - math.cos(tr_rad) * 16)
        rect(tx_p - 2, ty_p - 2, 4, 4, 0xff5238)

        # Player position dot around the stump
        pd = max(0.1, hypot(g.px, g.pz))
        ppx = int(gx0 + (g.px / pd) * 16)
        ppy = int(gy0 + (g.pz / pd) * 16)
        rect(ppx - 1, ppy - 1, 3, 3, 0x6ce8ff)

        # Subtle strain / creak indicator bar beside cut diagram
        if tr.stress_ratio > 0.35:
            sr = clamp((tr.stress_ratio - 0.35) / 0.65, 0.0, 1.0)
            bar_h = int(sr * 34)
            rect(mx + 48, my + 14, 5, 36, 0x161c18)
            scol = 0xff4638 if sr > 0.78 else (0xffb838 if sr > 0.45 else 0x82d864)
            rect(mx + 49, my + 49 - bar_h, 3, bar_h, scol)

    # --- 5. Power Swing Charge Bar ---
    if g.axe_state == "charge" and g.axe_charge > 0.08:
        bw = 56
        bx = 160 - bw // 2
        by = 140
        rect(bx - 1, by - 1, bw + 2, 7, 0x101410)
        fill = int(g.axe_charge * bw)
        ccol = 0xffd84a if g.axe_charge > 0.78 else 0xe8943a
        rect(bx, by, fill, 5, ccol)

    # --- 6. Opening Level Hint Banner ---
    age = t() - g.banner_t
    if age < 4.5 and g.state == "play":
        hs = spec.hint
        w = min(312, len(hs) * 7 + 10)
        bx = 160 - w // 2
        rect(bx, 34, w, 14, 0x161c18)
        draw_centered_text(hs, 36, 0xf2f0d8)

    # --- 7. Temporary Alert Message (e.g. TIMBER!) ---
    if t() - g.msg_t < 2.2:
        w = min(304, len(g.msg) * 7 + 12)
        bx = 160 - w // 2
        rect(bx, 56, w, 15, 0x7a1e18)
        draw_centered_text(g.msg, 58, 0xffe466)

    # --- 8. Controls Footer ---
    if g.state == "play":
        if g.tree.state == "falling":
            rect(104, 218, 112, 16, 0x7a1e18)
            draw_centered_text("T I M B E R ! !", 220, 0xffe052)
        else:
            hint_s = "WASD:MOVE  SPACE/Z:CHOP  HOLD X:UP"
            hw = len(hint_s) * 7 + 8
            hx = max(60, 316 - hw)
            rect(hx, 224, hw, 13, 0x141a15)
            text(hint_s, hx + 4, 225, 0xc2d4be)


def draw_title_overlay():
    rect(24, 24, 272, 68, 0x141c16)
    rect(24, 24, 272, 2, 0xffd84a)
    rect(24, 90, 272, 2, 0x628058)
    draw_centered_text("T  R  E  E", 34, 0xffd84a)
    draw_centered_text("FIRST-PERSON REALISTIC FELLING", 52, 0xd8e8d4)
    draw_centered_text("LOOK UP TO READ WEIGHT, CUT TO STEER", 68, 0x9ec09a)

    # Pulsing start prompt
    if int(t() * 2.4) % 2 == 0:
        rect(74, 190, 172, 20, 0x1a261c)
        rect(74, 190, 172, 1, 0xffd84a)
        draw_centered_text("PRESS SPACE / Z", 194, 0xffffff)

    if g.best_score > 0:
        draw_centered_text("BEST: " + str(g.best_score), 218, 0xffd84a)


def draw_result_overlay():
    rect(28, 42, 264, 142, 0x141b16)
    rect(28, 42, 264, 2, g.res_col)
    rect(28, 182, 264, 2, 0x567452)

    draw_centered_text(g.res_title, 50, g.res_col)
    draw_centered_text(g.res_sub, 66, 0xdce8d8)

    star_s = "RATING: " + ("* " * g.res_stars + "- " * (3 - g.res_stars)).strip()
    draw_centered_text(star_s, 84, 0xffd84a)

    err_str = str(round(g.res_err, 1))
    text("OFF TARGET : " + err_str + " DEG", 52, 104, 0xffffff)
    text("CHOPS USED : " + str(g.res_chops), 52, 118, 0xc8dac4)
    text("POINTS     : +" + str(g.res_pts), 52, 132, 0x70e87a if g.res_pts > 0 else 0xff8a7a)

    if g.res_pass:
        draw_centered_text("[SPACE / Z] NEXT TREE", 154, 0xffd84a)
        draw_centered_text("[X] RETRY THIS TREE", 168, 0x9cb498)
    else:
        draw_centered_text("[SPACE / Z] TRY AGAIN", 158, 0xffd84a)


def _draw():
    # Crisp sunny pine-forest atmosphere with PSX fog
    cls(0x8cb8d8)
    fog(0x8cb8d8, 22, 62)
    light(0.55, -0.82, -0.38, 0.42)

    if g.state == "title":
        ang = t() * 0.32
        cam(math.sin(ang) * 9.5, 4.4, math.cos(ang) * 9.5, 0.0, 4.2, 0.0, 62)
        map_draw()
        draw_target_zone(g.tree.spec)
        draw_obstacles(g.tree.spec)
        draw_background_forest()
        draw_tree(None)
        draw_bodies()
        draw_title_overlay()
        return

    eye, fwd, right, up = get_camera_basis()
    cam(eye[0], eye[1], eye[2], eye[0] + fwd[0], eye[1] + fwd[1], eye[2] + fwd[2], 66)

    aimed = find_aimed_block(eye, fwd) if g.state == "play" else None

    map_draw()
    draw_target_zone(g.tree.spec)
    draw_obstacles(g.tree.spec)
    draw_background_forest()
    draw_tree(aimed)
    draw_bodies()

    # Draw first-person axe right in front of camera!
    draw_first_person_axe(eye, fwd, right, up)

    # 2D PSX HUD & overlays
    draw_hud(aimed)
    if g.state == "result":
        draw_result_overlay()
