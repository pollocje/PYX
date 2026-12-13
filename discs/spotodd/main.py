# SPOT WHAT DOESN'T BELONG
# Spot the one item from the wrong scene before time runs out!
#   Mouse:   Point & Left-Click the odd item
#   Keys:    Arrows / WASD to pick, SPACE / Z / ENTER to select
# Time Attack: 15 seconds! Fast streaks build big combos; wrong picks cost 1.5s.
import math
from pyx_ui import ui_verb_flash
from pyx_score import fmt_detail

GAME_TIME = 15.0
WRONG_PENALTY = 1.5
CLEAR_FLASH = 0.18
SCR_W = 320.0
SCR_H = 240.0
ASPECT = SCR_W / SCR_H

# Item registry:
#   moves: translates/roams (False for teddy, ladder, tooth, juicebox, star)
#   anim:  model animation name (star animates in place without moving!)
#   can_intrude: False for tooth so teeth never appear ambiguously in other scenes
ITEMS = {
    "fish": {
        "label": "FISH",
        "moves": True,
        "anim": "swim",
        "base_h": 0.96,
        "center_y": 0.48,
        "rad": 0.54,
        "can_intrude": True,
        "tints": [0xff7a36, 0x38d8ec, 0xffd63a, 0xff5a9c, 0x52e27e, 0x6ea8ff],
    },
    "person": {
        "label": "PERSON",
        "moves": True,
        "anim": "walk",
        "base_h": 1.60,
        "center_y": 0.80,
        "rad": 0.48,
        "can_intrude": True,
        "variants": ["person_0", "person_1", "person_2", "person_3"],
        "tints": [0xffffff],
    },
    "giraffe": {
        "label": "GIRAFFE",
        "moves": True,
        "anim": "walk",
        "base_h": 2.40,
        "center_y": 1.15,
        "rad": 0.62,
        "can_intrude": True,
        "tints": [0xffffff, 0xfff4de, 0xffebc6],
    },
    "teddy": {
        "label": "TEDDY BEAR",
        "moves": False,
        "anim": None,
        "base_h": 1.24,
        "center_y": 0.60,
        "rad": 0.50,
        "can_intrude": True,
        "tints": [0xffffff, 0xf2e2d4, 0xffe8d2, 0xe4d4c8, 0xffd8de],
    },
    "ladder": {
        "label": "LADDER",
        "moves": False,
        "anim": None,
        "base_h": 1.84,
        "center_y": 0.90,
        "rad": 0.38,
        "can_intrude": True,
        "tints": [0xffffff, 0xd8eaf8, 0xffeaa8, 0xf4e4d0],
    },
    "tooth": {
        "label": "TOOTH",
        "moves": False,
        "anim": None,
        "base_h": 0.90,
        "center_y": 0.45,
        "rad": 0.42,
        "can_intrude": False,
        "tints": [0xffffff, 0xfcfbf2],
    },
    "juicebox": {
        "label": "JUICE BOX",
        "moves": False,
        "anim": None,
        "base_h": 1.26,
        "center_y": 0.58,
        "rad": 0.42,
        "can_intrude": True,
        "variants": ["juicebox_0", "juicebox_1", "juicebox_2", "juicebox_3"],
        "tints": [0xffffff],
    },
    "chicken": {
        "label": "CHICKEN",
        "moves": True,
        "anim": "strut",
        "base_h": 1.04,
        "center_y": 0.52,
        "rad": 0.46,
        "can_intrude": True,
        "tints": [0xffffff, 0xfff2d8, 0xf4dec0, 0xffe4d0],
    },
    "star": {
        "label": "STAR",
        "moves": False,
        "anim": "twinkle",
        "base_h": 1.15,
        "center_y": 0.58,
        "rad": 0.52,
        "can_intrude": True,
        "tints": [0xffffff, 0xfff2a8, 0xd8f4ff, 0xffe0c4],
    },
    "turtle": {
        "label": "TURTLE",
        "moves": True,
        "anim": "paddle",
        "base_h": 0.64,
        "center_y": 0.30,
        "rad": 0.56,
        "can_intrude": True,
        "tints": [0xffffff, 0xe6ffe6, 0xf2ffe2, 0xdcf4e4],
    },
}

INTRUDER_POOL = [k for k in ITEMS if ITEMS[k]["can_intrude"]]

SCENES = [
    {
        "id": "ocean",
        "name": "OCEAN",
        "native": "fish",
        "cam": (0.0, 3.1, 8.6, 0.0, 2.75, 0.0, 52.0),
        "native_scale": 0.94,
        "intruder_h": 1.28,
        "layout": "swim3d",
    },
    {
        "id": "market",
        "name": "MARKET",
        "native": "person",
        "cam": (0.0, 5.1, 9.2, 0.0, 1.0, -0.35, 50.0),
        "native_scale": 0.94,
        "intruder_h": 1.48,
        "layout": "ground",
    },
    {
        "id": "forest",
        "name": "FOREST",
        "native": "giraffe",
        "cam": (0.0, 4.9, 10.6, 0.0, 1.65, -0.5, 52.0),
        "native_scale": 1.02,
        "intruder_h": 1.80,
        "layout": "forest",
    },
    {
        "id": "teddy_shelf",
        "name": "TOY SHELF",
        "native": "teddy",
        "cam": (0.0, 2.55, 7.3, 0.0, 2.50, 0.0, 48.0),
        "native_scale": 0.84,
        "intruder_h": 1.10,
        "layout": "shelf_teddy",
    },
    {
        "id": "ladder_shop",
        "name": "LADDER SHOP",
        "native": "ladder",
        "cam": (0.0, 6.2, 9.2, 0.0, 1.0, -0.35, 50.0),
        "native_scale": 0.86,
        "intruder_h": 1.52,
        "layout": "shop",
    },
    {
        "id": "mouth",
        "name": "INSIDE MOUTH",
        "native": "tooth",
        "cam": (0.0, 2.20, 6.75, 0.0, 2.15, 0.0, 50.0),
        "native_scale": 0.78,
        "intruder_h": 0.96,
        "layout": "mouth",
    },
    {
        "id": "fridge",
        "name": "FRIDGE",
        "native": "juicebox",
        "cam": (0.0, 2.55, 6.85, 0.0, 2.50, 0.0, 48.0),
        "native_scale": 0.80,
        "intruder_h": 1.02,
        "layout": "shelf_fridge",
    },
    {
        "id": "barn",
        "name": "BARN",
        "native": "chicken",
        "cam": (0.0, 4.6, 9.2, 0.0, 1.05, -0.3, 50.0),
        "native_scale": 1.06,
        "intruder_h": 1.55,
        "layout": "ground",
    },
    {
        "id": "night_sky",
        "name": "NIGHT SKY",
        "native": "star",
        "cam": (0.0, 2.85, 8.6, 0.0, 2.80, 0.0, 52.0),
        "native_scale": 0.90,
        "intruder_h": 1.32,
        "layout": "sky",
    },
    {
        "id": "pond",
        "name": "TURTLE POND",
        "native": "turtle",
        "cam": (0.0, 5.4, 8.8, 0.0, 0.35, -0.2, 50.0),
        "native_scale": 1.00,
        "intruder_h": 1.28,
        "layout": "pond",
    },
]


class Obj:
    pass


g = Obj()
g.best_score = 0
g.best_cleared = 0


def rrange(a, b):
    return a + rnd(b - a)


def rint(n):
    if n <= 1:
        return 0
    v = int(rnd(n))
    return n - 1 if v >= n else v


def rchoice(seq):
    return seq[rint(len(seq))]


def shuffle_list(seq):
    a = list(seq)
    for i in range(len(a) - 1, 0, -1):
        j = rint(i + 1)
        a[i], a[j] = a[j], a[i]
    return a


def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def lerp(a, b, k):
    return a + (b - a) * k


def fmt_time(sec):
    s = max(0.0, sec)
    tenths = int(round(s * 10.0))
    return str(tenths // 10) + "." + str(tenths % 10)


def center_x(s):
    return int(160 - len(s) * 3.5)


def shadow_text(s, x, y, col):
    text(s, x + 1, y + 1, 0x0a0d14)
    text(s, x, y, col)


def center_text(s, y, col):
    shadow_text(s, center_x(s), y, col)


# ============================================================================
# 3D -> 2D CAMERA PROJECTION (exact match to PYX/raylib perspective)
# ============================================================================

def cam_basis(cam_tuple, shake_x=0.0, shake_y=0.0):
    cx, cy, cz, tx, ty, tz, fov = cam_tuple
    cx += shake_x
    cy += shake_y
    tx += shake_x * 0.4
    ty += shake_y * 0.4

    fx = tx - cx
    fy = ty - cy
    fz = tz - cz
    fl = math.sqrt(fx * fx + fy * fy + fz * fz)
    if fl < 1e-6:
        fx, fy, fz = 0.0, 0.0, -1.0
    else:
        fx /= fl
        fy /= fl
        fz /= fl

    # right = normalize(cross(fwd, (0,1,0))) = (-fz, 0, fx)
    rx = -fz
    ry = 0.0
    rz = fx
    rl = math.sqrt(rx * rx + rz * rz)
    if rl < 1e-6:
        rx, ry, rz = 1.0, 0.0, 0.0
    else:
        rx /= rl
        rz /= rl

    # cam_up = cross(right, fwd)
    ux = ry * fz - rz * fy
    uy = rz * fx - rx * fz
    uz = rx * fy - ry * fx

    th = math.tan(math.radians(fov * 0.5))
    return (cx, cy, cz, fx, fy, fz, rx, ry, rz, ux, uy, uz, th)


def project_pt(basis, px, py, pz):
    cx, cy, cz, fx, fy, fz, rx, ry, rz, ux, uy, uz, th = basis
    dx = px - cx
    dy = py - cy
    dz = pz - cz
    z = dx * fx + dy * fy + dz * fz
    if z < 0.2:
        return None
    x = dx * rx + dy * ry + dz * rz
    y = dx * ux + dy * uy + dz * uz
    ndc_x = x / (z * th * ASPECT)
    ndc_y = y / (z * th)
    sx = 160.0 + ndc_x * 160.0
    sy = 120.0 - ndc_y * 120.0
    return (sx, sy, z)


def project_item_box(basis, it):
    info = ITEMS[it.kind]
    s = it.scale
    y_bot = it.y
    y_top = it.y + info["base_h"] * s
    y_mid = it.y + info["center_y"] * s
    p_mid = project_pt(basis, it.x, y_mid, it.z)
    if p_mid is None:
        return None
    p_bot = project_pt(basis, it.x, y_bot, it.z)
    p_top = project_pt(basis, it.x, y_top, it.z)
    sx, sy, depth = p_mid
    th = basis[12]
    rad_w = info["rad"] * s
    hw = (rad_w / (depth * th * ASPECT)) * 160.0
    if p_bot is not None and p_top is not None:
        sy = (p_bot[1] + p_top[1]) * 0.5
        hh = abs(p_bot[1] - p_top[1]) * 0.5
    else:
        rad_h = (info["base_h"] * 0.52) * s
        hh = (rad_h / (depth * th)) * 120.0
    # Generous clickable padding without oversized boxes stealing neighbor clicks
    hw = clamp(hw + 3.5, 11.0, 36.0)
    hh = clamp(hh + 3.5, 11.0, 40.0)
    return (sx, sy, hw, hh, depth)


# ============================================================================
# SCENE GENERATION & ITEM MOTION
# ============================================================================

def pick_scene_index():
    if not g.scene_bag:
        bag = list(range(len(SCENES)))
        bag = shuffle_list(bag)
        if g.scene_idx >= 0 and len(bag) > 1 and bag[0] == g.scene_idx:
            bag[0], bag[-1] = bag[-1], bag[0]
        g.scene_bag = bag
    return g.scene_bag.pop(0)


def pick_intruder(native_kind):
    choices = [k for k in INTRUDER_POOL if k != native_kind]
    if g.last_intruder in choices and len(choices) > 1:
        choices = [k for k in choices if k != g.last_intruder]
    chosen = rchoice(choices)
    g.last_intruder = chosen
    return chosen


def item_scale_for(kind, scene, is_odd):
    if not is_odd:
        return scene["native_scale"] * rrange(0.94, 1.07)
    info = ITEMS[kind]
    target_h = scene["intruder_h"]
    # Give tall giraffe a touch of extra presence in open scenes like barn/pond/market
    if kind == "giraffe" and scene["layout"] in ("ground", "pond", "shop"):
        target_h *= 1.18
    if kind == "turtle":
        target_h *= 0.72
    s = target_h / info["base_h"]
    return clamp(s, 0.36, 1.45)


def make_item(kind, x, y, z, ry, scale, is_odd, move_mode, bounds, model_override=None):
    it = Obj()
    it.kind = kind
    if model_override:
        it.model_name = model_override
    elif "variants" in ITEMS[kind]:
        it.model_name = rchoice(ITEMS[kind]["variants"])
    else:
        it.model_name = kind
    it.x = x
    it.y = y
    it.z = z
    it.home_x = x
    it.home_y = y
    it.home_z = z
    it.ry = ry
    it.scale = scale
    it.is_odd = is_odd
    it.color = rchoice(ITEMS[kind]["tints"])
    it.phase = rnd(6.283)
    it.anim_spd = rrange(0.85, 1.22)
    it.moves = ITEMS[kind]["moves"]
    it.move_mode = move_mode
    it.bounds = bounds  # (x0, x1, y0, y1, z0, z1)
    # Initial velocity / patrol setup for moving items
    ang = rnd(6.283)
    spd = rrange(0.85, 1.55)
    if kind == "turtle":
        spd = rrange(0.55, 1.00)
    elif kind == "chicken":
        spd = rrange(1.00, 1.75)
    elif kind == "fish":
        spd = rrange(1.15, 1.95)
    elif kind == "giraffe":
        spd = rrange(0.75, 1.25)
    it.vx = math.sin(ang) * spd
    it.vz = -math.cos(ang) * spd
    it.vy = 0.0
    it.speed = spd
    it.turn_timer = rrange(1.0, 2.8)
    it.patrol_dir = 1.0 if rnd(1.0) > 0.5 else -1.0
    it.patrol_span = 0.52
    it.screen = None
    return it


def target_item_count():
    if g.state == "title":
        return 12
    c = g.cleared
    if c < 2:
        return 9 + c
    if c < 5:
        return 11 + (c - 2)
    if c < 9:
        return 14 + (c - 5) // 2
    return min(20, 16 + (c - 9) // 2)


def spawn_scene(force_idx=-1, force_odd=None):
    idx = force_idx if force_idx >= 0 else pick_scene_index()
    g.scene_idx = idx
    sc = SCENES[idx]
    g.scene = sc
    native = sc["native"]
    odd_kind = force_odd if force_odd else pick_intruder(native)
    g.odd_kind = odd_kind
    count = target_item_count()
    items = []
    layout = sc["layout"]

    # Pre-generate scene decorative props deterministically with rnd()
    g.props = []

    if layout == "swim3d":
        # Ocean: kelp & corals around perimeter, fish swimming in 3D volume
        bounds = (-3.9, 3.9, 1.0, 4.3, -2.2, 1.8)
        for i in range(10):
            kx = -4.8 + i * 1.06 + rrange(-0.25, 0.25)
            kz = rrange(-3.6, -2.5) if (i % 2 == 0) else rrange(-1.8, 0.8)
            if abs(kx) < 3.4 and kz > -2.4:
                kx = -4.6 if kx < 0 else 4.6
            g.props.append(("kelp", kx, 0.0, kz, rrange(1.6, 3.2), rnd(6.28)))
        for i in range(8):
            cx = rrange(-4.5, 4.5)
            cz = rrange(-3.2, -1.6)
            col = rchoice([0xff6b8b, 0xff9a44, 0xc864e8, 0xff5a6e])
            g.props.append(("coral", cx, 0.0, cz, rrange(0.45, 0.85), col))
        for i in range(14):
            g.props.append(("bubble", rrange(-4.5, 4.5), rrange(0.4, 5.2), rrange(-2.6, 1.8), rrange(0.06, 0.13), rrange(0.5, 1.1)))

        pts = place_spread_points(count, bounds, 1.15, True)
        odd_i = rint(len(pts))
        for i, pt in enumerate(pts):
            px, py, pz = pt
            is_odd = (i == odd_i)
            kind = odd_kind if is_odd else native
            sc_s = item_scale_for(kind, sc, is_odd)
            ry = 180.0 + rrange(-28.0, 28.0) if not ITEMS[kind]["moves"] else rnd(360.0)
            items.append(make_item(kind, px, py, pz, ry, sc_s, is_odd, "swim3d", bounds))

    elif layout == "ground":
        # Market or Barn: open ground floor with strolling/strutting items
        bounds = (-3.7, 3.7, 0.0, 0.0, -2.3, 2.2)
        pts = place_spread_points(count, bounds, 1.05, False)
        odd_i = rint(len(pts))
        for i, pt in enumerate(pts):
            px, py, pz = pt
            is_odd = (i == odd_i)
            kind = odd_kind if is_odd else native
            sc_s = item_scale_for(kind, sc, is_odd)
            iy = 0.72 if kind in ("fish", "star") else 0.0
            ry = 180.0 + rrange(-32.0, 32.0) if not ITEMS[kind]["moves"] else rnd(360.0)
            items.append(make_item(kind, px, iy, pz, ry, sc_s, is_odd, "ground", bounds))

    elif layout == "forest":
        # Forest with giraffes: larger grassy clearing framed by trees
        bounds = (-4.4, 4.4, 0.0, 0.0, -2.9, 2.4)
        # Trees strictly around back & side perimeter so nothing blocks view
        for tx, tz, th in [
            (-6.2, -3.5, 4.2), (-4.0, -4.6, 4.6), (-1.4, -5.0, 4.0), (1.6, -4.9, 4.4),
            (4.2, -4.5, 4.5), (6.3, -3.3, 4.1), (-6.4, -0.8, 3.9), (6.4, -0.6, 4.0),
            (-6.0, 1.8, 3.6), (6.0, 2.0, 3.7),
        ]:
            g.props.append(("tree", tx, 0.0, tz, th, rchoice([0x2f8a3e, 0x3b9e46, 0x2a7a36])))
        pts = place_spread_points(count, bounds, 1.32, False)
        odd_i = rint(len(pts))
        for i, pt in enumerate(pts):
            px, py, pz = pt
            is_odd = (i == odd_i)
            kind = odd_kind if is_odd else native
            sc_s = item_scale_for(kind, sc, is_odd)
            iy = 0.85 if kind in ("fish", "star") else 0.0
            ry = 180.0 + rrange(-28.0, 28.0) if not ITEMS[kind]["moves"] else rnd(360.0)
            items.append(make_item(kind, px, iy, pz, ry, sc_s, is_odd, "ground", bounds))

    elif layout == "shelf_teddy":
        # 3 wide wooden shelves with stuffed teddy bears distributed evenly across shelves
        shelf_ys = [0.76, 2.26, 3.76]
        per_shelf = max(4, (count + 2) // 3)
        per_shelf = min(7, per_shelf)
        slots = []
        for s_i, sy in enumerate(shelf_ys):
            n_row = per_shelf
            if s_i == 2 and len(slots) + n_row > count:
                n_row = max(3, count - len(slots))
            for c in range(n_row):
                sx = -3.05 + (6.10 * c / max(1, n_row - 1)) + rrange(-0.10, 0.10)
                slots.append((sx, sy, -0.22))
        chosen_slots = slots
        odd_i = rint(len(chosen_slots))
        for i, sl in enumerate(chosen_slots):
            sx, sy, sz = sl
            is_odd = (i == odd_i)
            kind = odd_kind if is_odd else native
            sc_s = item_scale_for(kind, sc, is_odd)
            iy = sy + (0.22 if kind in ("fish", "star") else 0.0)
            ry = 180.0 + rrange(-18.0, 18.0)
            b = (max(-3.3, sx - 0.52), min(3.3, sx + 0.52), iy, iy, sz, sz)
            it = make_item(kind, sx, iy, sz, ry, sc_s, is_odd, "shelf_patrol", b)
            it.patrol_span = 0.44
            items.append(it)

    elif layout == "shop":
        # Hardware ladder shop: 3 clean staggered rows so no front ladder blocks a back item!
        bounds = (-4.0, 4.0, 0.0, 0.0, -2.3, 2.1)
        # Checkerboard grid: back (5), middle (4 staggered halfway), front (5) -> 14 clean slots,
        # expanded to 6/5/6 (17 slots) on high counts
        wide = count > 13
        row_defs = [
            (-2.15, 6 if wide else 5, 0.0),
            (-0.15, 5 if wide else 4, 0.5),
            (1.85,  6 if wide else 5, 0.0),
        ]
        slots = []
        for rz, cols, shift in row_defs:
            span = (8.6 if wide else 7.8) if shift == 0.0 else (6.9 if wide else 5.9)
            for c in range(cols):
                sx = -span * 0.5 + (span * c / max(1, cols - 1)) + rrange(-0.05, 0.05)
                slots.append((sx, 0.0, rz + rrange(-0.05, 0.05)))
        slots = shuffle_list(slots)
        chosen_slots = slots[:min(count, len(slots))]
        odd_i = rint(len(chosen_slots))
        for i, sl in enumerate(chosen_slots):
            sx, sy, sz = sl
            is_odd = (i == odd_i)
            kind = odd_kind if is_odd else native
            sc_s = item_scale_for(kind, sc, is_odd)
            iy = 0.75 if kind in ("fish", "star") else 0.0
            ry = 180.0 + rrange(-26.0, 26.0)
            b = (max(-3.9, sx - 0.85), min(3.9, sx + 0.85), iy, iy, max(-2.2, sz - 0.55), min(2.0, sz + 0.55))
            it = make_item(kind, sx, iy, sz, ry, sc_s, is_odd, "ground", b)
            items.append(it)

    elif layout == "mouth":
        # Inside of someone's mouth: upper & lower horseshoe arches of teeth!
        # Lower teeth: 9..11 along bottom arch; Upper teeth: 8..10 hanging from top arch.
        # Odd item replaces one of the lower/middle tooth slots so it stands upright & unmistakable!
        n_lower = clamp(count // 2 + 1, 6, 10)
        n_upper = clamp(count - n_lower, 5, 9)
        odd_slot = rint(n_lower)
        # Keep odd item out of extreme back-corner molars when possible
        if n_lower >= 5 and (odd_slot == 0 or odd_slot == n_lower - 1):
            odd_slot = 1 + rint(n_lower - 2)

        for i in range(n_lower):
            u = -1.0 + 2.0 * i / max(1, n_lower - 1)
            ang = u * 1.10
            tx = math.sin(ang) * 2.55
            tz = math.cos(ang) * 1.35 - 0.40
            ty = 1.02
            is_odd = (i == odd_slot)
            kind = odd_kind if is_odd else "tooth"
            sc_s = item_scale_for(kind, sc, is_odd)
            ry = 180.0 - math.degrees(ang) * 0.65
            iy = ty + (0.20 if (is_odd and kind in ("fish", "star")) else 0.0)
            b = (tx - 0.42, tx + 0.42, iy, iy, tz - 0.15, tz + 0.15)
            it = make_item(kind, tx, iy, tz, ry, sc_s, is_odd, "shelf_patrol", b)
            it.patrol_span = 0.36
            items.append(it)

        for i in range(n_upper):
            u = -1.0 + 2.0 * i / max(1, n_upper - 1)
            ang = u * 1.06
            tx = math.sin(ang) * 2.50
            tz = math.cos(ang) * 1.30 - 0.40
            ty = 2.72
            sc_s = sc["native_scale"] * rrange(0.95, 1.05)
            ry = 180.0 - math.degrees(ang) * 0.65
            b = (tx, tx, ty, ty, tz, tz)
            items.append(make_item("tooth", tx, ty, tz, ry, sc_s, False, "static", b, model_override="tooth_upper"))

    elif layout == "shelf_fridge":
        # Open fridge with 3 icy shelves evenly stocked with colorful juice boxes
        shelf_ys = [0.88, 2.22, 3.56]
        per_shelf = max(4, (count + 2) // 3)
        per_shelf = min(7, per_shelf)
        slots = []
        for s_i, sy in enumerate(shelf_ys):
            n_row = per_shelf
            if s_i == 2 and len(slots) + n_row > count:
                n_row = max(3, count - len(slots))
            for c in range(n_row):
                sx = -2.55 + (5.10 * c / max(1, n_row - 1)) + rrange(-0.07, 0.07)
                slots.append((sx, sy, -0.18))
        chosen_slots = slots
        odd_i = rint(len(chosen_slots))
        for i, sl in enumerate(chosen_slots):
            sx, sy, sz = sl
            is_odd = (i == odd_i)
            kind = odd_kind if is_odd else native
            sc_s = item_scale_for(kind, sc, is_odd)
            iy = sy + (0.18 if kind in ("fish", "star") else 0.0)
            ry = 180.0 + rrange(-20.0, 20.0)
            b = (max(-2.75, sx - 0.45), min(2.75, sx + 0.45), iy, iy, sz, sz)
            it = make_item(kind, sx, iy, sz, ry, sc_s, is_odd, "shelf_patrol", b)
            it.patrol_span = 0.38
            items.append(it)

    elif layout == "sky":
        # Night sky: radiant stars anchored in the cosmos (animated twinkle, no drift)
        bounds = (-3.9, 3.9, 1.15, 4.55, -1.6, 1.4)
        # Distant non-interactive background dust stars
        for i in range(38):
            g.props.append(("dust", rrange(-8.5, 8.5), rrange(0.8, 6.8), rrange(-6.5, -3.6), rrange(0.04, 0.08), rnd(6.28)))
        pts = place_spread_points(count, bounds, 1.18, True)
        # Avoid overlapping the crescent moon in top-left (-3.8, 4.4)
        clean_pts = []
        for pt in pts:
            px, py, pz = pt
            if px < -2.6 and py > 3.7:
                px += 2.2
            clean_pts.append((px, py, pz))
        odd_i = rint(len(clean_pts))
        for i, pt in enumerate(clean_pts):
            px, py, pz = pt
            is_odd = (i == odd_i)
            kind = odd_kind if is_odd else native
            sc_s = item_scale_for(kind, sc, is_odd)
            ry = 180.0 + rrange(-18.0, 18.0) if not ITEMS[kind]["moves"] else 180.0
            b = (max(-3.8, px - 1.1), min(3.8, px + 1.1), max(1.1, py - 0.6), min(4.4, py + 0.6), -1.4, 1.4)
            items.append(make_item(kind, px, py, pz, ry, sc_s, is_odd, "swim3d", b))

    elif layout == "pond":
        # Pond with turtles + lily pads & reeds
        bounds = (-3.6, 3.6, 0.02, 0.02, -2.3, 2.1)
        for i in range(9):
            lx = rrange(-4.1, 4.1)
            lz = rrange(-2.8, 2.4)
            has_flower = (i % 3 == 0)
            g.props.append(("lily", lx, 0.03, lz, rrange(0.36, 0.62), has_flower))
        for i in range(14):
            ang = i * (6.283 / 14.0) + rrange(-0.15, 0.15)
            rx = math.cos(ang) * 5.2
            rz = math.sin(ang) * 3.7
            if rz < 2.2:
                g.props.append(("reed", rx, 0.0, rz, rrange(0.9, 1.6), rnd(6.28)))
        pts = place_spread_points(count, bounds, 1.08, False)
        odd_i = rint(len(pts))
        for i, pt in enumerate(pts):
            px, py, pz = pt
            is_odd = (i == odd_i)
            kind = odd_kind if is_odd else native
            sc_s = item_scale_for(kind, sc, is_odd)
            iy = 0.65 if kind in ("fish", "star") else 0.02
            ry = 180.0 + rrange(-32.0, 32.0) if not ITEMS[kind]["moves"] else rnd(360.0)
            items.append(make_item(kind, px, iy, pz, ry, sc_s, is_odd, "ground", bounds))

    g.items = items
    g.scene_start_t = t()
    g.hover_idx = -1
    g.kb_idx = -1
    g.clear_timer = 0.0
    g.clear_pos = None
    g.wrong_flash = 0.0


def place_spread_points(count, bounds, min_dist, use_y):
    x0, x1, y0, y1, z0, z1 = bounds
    pts = []
    md2 = min_dist * min_dist
    for _ in range(count):
        best = None
        best_d2 = -1.0
        for _try in range(28):
            px = rrange(x0, x1)
            py = rrange(y0, y1) if use_y else y0
            pz = rrange(z0, z1)
            nearest = 999.0
            for qpt in pts:
                qx, qy, qz = qpt
                dx = px - qx
                dy = (py - qy) if use_y else 0.0
                dz = pz - qz
                d2 = dx * dx + dy * dy + dz * dz
                if d2 < nearest:
                    nearest = d2
            if nearest >= md2:
                best = (px, py, pz)
                break
            if nearest > best_d2:
                best_d2 = nearest
                best = (px, py, pz)
        if best is not None:
            pts.append(best)
    return pts


def update_items(d):
    now = t()
    for i, it in enumerate(g.items):
        if not it.moves:
            continue
        x0, x1, y0, y1, z0, z1 = it.bounds

        if it.move_mode == "shelf_patrol":
            # Moving intruder on a shelf or inside the mouth: paces smoothly in its local bay!
            spd = 0.95 if it.kind != "turtle" else 0.62
            it.x += it.patrol_dir * spd * d
            if it.x > x1:
                it.x = x1
                it.patrol_dir = -1.0
            elif it.x < x0:
                it.x = x0
                it.patrol_dir = 1.0
            # Face travel direction slightly angled toward camera so profile & face both read clearly
            target_ry = 115.0 if it.patrol_dir > 0 else 245.0
            it.ry = lerp_angle(it.ry, target_ry, min(1.0, d * 8.0))
            if it.kind == "fish":
                it.y = it.home_y + math.sin(now * 3.8 + it.phase) * 0.14
            continue

        # Roaming motion (ground or 3D swim)
        it.turn_timer -= d
        if it.turn_timer <= 0.0:
            it.turn_timer = rrange(1.1, 2.8)
            ang = math.atan2(it.vx, -it.vz) + rrange(-1.25, 1.25)
            it.vx = math.sin(ang) * it.speed
            it.vz = -math.cos(ang) * it.speed

        # Soft separation so items stay clear & clickable (never stacking over the odd item!)
        sep_x = 0.0
        sep_z = 0.0
        for j, oth in enumerate(g.items):
            if i == j:
                continue
            dx = it.x - oth.x
            dz = it.z - oth.z
            dy = (it.y - oth.y) if it.move_mode == "swim3d" else 0.0
            dist2 = dx * dx + dy * dy + dz * dz
            if 0.0001 < dist2 < 1.15:
                inv = (1.15 - dist2) / math.sqrt(dist2)
                sep_x += dx * inv * 1.4
                sep_z += dz * inv * 1.4

        it.vx += sep_x * d
        it.vz += sep_z * d
        sp = math.sqrt(it.vx * it.vx + it.vz * it.vz)
        if sp > 0.01:
            it.vx = (it.vx / sp) * it.speed
            it.vz = (it.vz / sp) * it.speed

        it.x += it.vx * d
        it.z += it.vz * d

        if it.x < x0:
            it.x = x0
            it.vx = abs(it.vx)
        elif it.x > x1:
            it.x = x1
            it.vx = -abs(it.vx)
        if it.z < z0:
            it.z = z0
            it.vz = abs(it.vz)
        elif it.z > z1:
            it.z = z1
            it.vz = -abs(it.vz)

        if it.move_mode == "swim3d":
            it.y = clamp(it.home_y + math.sin(now * 1.7 + it.phase) * 0.42, y0, y1)
        elif it.kind == "fish":
            it.y = it.home_y + math.sin(now * 3.5 + it.phase) * 0.14

        target_ry = math.degrees(math.atan2(it.vx, -it.vz))
        it.ry = lerp_angle(it.ry, target_ry, min(1.0, d * 7.5))


def lerp_angle(a, b, k):
    diff = ((b - a + 180.0) % 360.0) - 180.0
    return a + diff * k


# ============================================================================
# LIFECYCLE & INPUT
# ============================================================================

def _init():
    clear_fx()
    stop_sounds()
    g.state = "title"
    g.scene_idx = -1
    g.scene_bag = []
    g.last_intruder = ""
    g.score = 0
    g.cleared = 0
    g.streak = 0
    g.best_streak = 0
    g.wrongs = 0
    g.time_left = GAME_TIME
    g.last_warn_sec = 6
    g.shake = 0.0
    g.wrong_flash = 0.0
    g.clear_timer = 0.0
    g.clear_pos = None
    g.over_t = 0.0
    g.verb_t = 0.0
    g.title_cycle_t = t()
    g.use_keyboard = False
    g.last_mx = mouse_x()
    g.last_my = mouse_y()
    g.popups = []  # [text, sx, sy, color, age, life]

    if challenge_mode():
        start_game()
        g.state = "verb"
        g.verb_t = 0.0
    else:
        # Start with a lively preview scene behind the title!
        spawn_scene(0, "giraffe")
        music("bgm", 0.45)


def start_game():
    clear_fx()
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "play"
    g.scene_idx = -1
    g.scene_bag = []
    g.last_intruder = ""
    g.score = 0
    g.cleared = 0
    g.streak = 0
    g.best_streak = 0
    g.wrongs = 0
    g.time_left = GAME_TIME
    g.last_warn_sec = 6
    g.shake = 0.0
    g.wrong_flash = 0.0
    g.clear_timer = 0.0
    g.clear_pos = None
    g.popups = []
    g.use_keyboard = False
    spawn_scene()
    sfx("start", 0.85)
    music("bgm", 0.58)


def add_popup(msg, sx, sy, col, life=0.85):
    g.popups.append([msg, sx, sy, col, 0.0, life])


def update_projections():
    shx = (rnd(2.0) - 1.0) * g.shake * 0.22 if g.shake > 0.01 else 0.0
    shy = (rnd(2.0) - 1.0) * g.shake * 0.18 if g.shake > 0.01 else 0.0
    g.shake_x = shx
    g.shake_y = shy
    basis = cam_basis(g.scene["cam"], shx, shy)
    for it in g.items:
        it.screen = project_item_box(basis, it)


def pick_under_mouse(mx, my):
    best_i = -1
    best_score = 1e9
    for i, it in enumerate(g.items):
        if it.screen is None:
            continue
        sx, sy, hw, hh, depth = it.screen
        dx = abs(mx - sx)
        dy = abs(my - sy)
        if dx <= hw and dy <= hh:
            # Normalized distance from item center (generous tie-break favoring odd item on overlap)
            nd = (dx / hw) ** 2 + (dy / hh) ** 2
            score = nd + depth * 0.025 - (0.28 if it.is_odd else 0.0)
            if score < best_score:
                best_score = score
                best_i = i
    return best_i


def move_kb_cursor(dx_dir, dy_dir):
    if not g.items:
        return
    if g.kb_idx < 0 or g.kb_idx >= len(g.items) or g.items[g.kb_idx].screen is None:
        # Pick item nearest screen center
        best = 0
        bd = 1e9
        for i, it in enumerate(g.items):
            if it.screen is None:
                continue
            d2 = (it.screen[0] - 160.0) ** 2 + (it.screen[1] - 120.0) ** 2
            if d2 < bd:
                bd = d2
                best = i
        g.kb_idx = best
        return

    cur = g.items[g.kb_idx].screen
    cx, cy = cur[0], cur[1]
    best = g.kb_idx
    best_cost = 1e9
    for i, it in enumerate(g.items):
        if i == g.kb_idx or it.screen is None:
            continue
        vx = it.screen[0] - cx
        vy = it.screen[1] - cy
        proj = vx * dx_dir + vy * dy_dir
        if proj <= 4.0:
            continue
        perp = abs(vx * (-dy_dir) + vy * dx_dir)
        cost = proj + perp * 2.1
        if cost < best_cost:
            best_cost = cost
            best = i
    if best != g.kb_idx:
        g.kb_idx = best
        sfx("tick", 0.5)


def select_item(idx):
    if idx < 0 or idx >= len(g.items):
        return
    it = g.items[idx]
    info = ITEMS[it.kind]
    wy = it.y + info["center_y"] * it.scale
    sx = it.screen[0] if it.screen else 160.0
    sy = it.screen[1] if it.screen else 120.0

    if it.is_odd:
        g.cleared += 1
        g.streak += 1
        if g.streak > g.best_streak:
            g.best_streak = g.streak
        elapsed = max(0.1, t() - g.scene_start_t)
        speed_bonus = int(clamp(105.0 - elapsed * 26.0, 0.0, 100.0))
        streak_bonus = min(g.streak - 1, 8) * 25
        pts = 220 + speed_bonus + streak_bonus
        g.score += pts
        g.clear_timer = CLEAR_FLASH
        g.clear_pos = (sx, sy)
        burst("spot_ok", it.x, wy, it.z, 1.1)
        if g.streak >= 3 and speed_bonus >= 55:
            sfx("streak", 0.88)
            add_popup("FAST! +" + str(pts), sx, sy - 14, 0xffe058, 0.95)
        else:
            sfx("correct", 0.82)
            add_popup("+" + str(pts), sx, sy - 12, 0x62f29c, 0.85)
        add_popup(info["label"] + "!", sx, sy - 26, 0xffffff, 0.72)
    else:
        g.wrongs += 1
        g.streak = 0
        g.time_left = max(0.0, g.time_left - WRONG_PENALTY)
        g.shake = 0.42
        g.wrong_flash = 0.24
        burst("spot_bad", it.x, wy, it.z, 0.9)
        sfx("wrong", 0.80)
        add_popup("NOPE! -1.5s", sx, sy - 12, 0xff5a66, 0.85)


def finish_run():
    g.state = "over"
    g.over_t = t()
    g.score = int(clamp(g.score, 0, 6000))
    if g.score > g.best_score:
        g.best_score = g.score
    if g.cleared > g.best_cleared:
        g.best_cleared = g.cleared
    music(None)
    sfx("timeup", 0.88)
    if challenge_mode():
        challenge_submit(g.score, fmt_detail(str(g.cleared) + " SCENES"))


def _update():
    d = min(dt(), 0.05)
    g.shake = max(0.0, g.shake - d * 2.4)
    g.wrong_flash = max(0.0, g.wrong_flash - d)

    # Update floating score popups
    alive = []
    for p in g.popups:
        p[4] += d
        p[2] -= d * 28.0
        if p[4] < p[5]:
            alive.append(p)
    g.popups = alive

    # Update items in the current scene
    update_items(d)
    update_projections()

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "play"
        return

    if g.state == "title":
        # Rotate background preview scenes every 2.8 seconds so all 10 scenes shine on title!
        if t() - g.title_cycle_t > 2.8:
            g.title_cycle_t = t()
            nxt = (g.scene_idx + 1) % len(SCENES)
            spawn_scene(nxt)
        if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
            start_game()
        return

    if g.state == "over":
        if not challenge_mode() and t() - g.over_t > 0.55:
            if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
                start_game()
        return

    # Playing state
    if g.clear_timer > 0.0:
        g.clear_timer -= d
        if g.clear_timer <= 0.0:
            spawn_scene()
            update_projections()
        return

    g.time_left -= d
    if g.time_left <= 5.0 and g.time_left > 0.0:
        sec_i = int(math.ceil(g.time_left))
        if sec_i < g.last_warn_sec:
            g.last_warn_sec = sec_i
            sfx("warn", 0.45)

    if g.time_left <= 0.0:
        g.time_left = 0.0
        finish_run()
        return

    # Input: seamless Mouse + Keyboard/Gamepad
    mx = mouse_x()
    my = mouse_y()
    if abs(mx - g.last_mx) > 1.2 or abs(my - g.last_my) > 1.2:
        g.use_keyboard = False
    g.last_mx = mx
    g.last_my = my

    if btnp(0):
        g.use_keyboard = True
        move_kb_cursor(-1.0, 0.0)
    elif btnp(1):
        g.use_keyboard = True
        move_kb_cursor(1.0, 0.0)
    elif btnp(2):
        g.use_keyboard = True
        move_kb_cursor(0.0, -1.0)
    elif btnp(3):
        g.use_keyboard = True
        move_kb_cursor(0.0, 1.0)

    if g.use_keyboard:
        if g.kb_idx < 0 or g.kb_idx >= len(g.items):
            move_kb_cursor(0.0, 0.0)
        g.hover_idx = g.kb_idx
        if btnp(4) or keyp("enter"):
            select_item(g.kb_idx)
    else:
        prev_h = g.hover_idx
        g.hover_idx = pick_under_mouse(mx, my)
        if g.hover_idx >= 0 and g.hover_idx != prev_h:
            sfx("tick", 0.25)
        if mouse_btnp(0) and g.hover_idx >= 0:
            select_item(g.hover_idx)


# ============================================================================
# 3D ENVIRONMENT RENDERING (10 distinct, lively scenes!)
# ============================================================================

def draw_scene_env():
    sid = g.scene["id"]
    now = t()

    if sid == "ocean":
        cls(0x0d5278)
        fog(0x0d5278, 9.5, 25.0)
        light(-0.25, -1.0, -0.35, 0.50)
        # Sandy seabed
        plane(0, 0, 0, 22, 18, 0xd8c494, tex="sand", uv=5)
        # Sunbeams angling down from water surface
        for bx in (-3.2, -0.6, 2.2):
            sw = math.sin(now * 0.7 + bx) * 0.25
            cube(bx + sw, 4.2, -3.4, 0.85, 8.6, 0.15, 0x3a9ec2, rz=14)
        # Coral clusters & swaying kelp stalks
        for pr in g.props:
            kind = pr[0]
            if kind == "kelp":
                _, kx, ky, kz, kh, ph = pr
                segs = 4
                sh = kh / segs
                for s in range(segs):
                    sway = math.sin(now * 2.1 + ph + s * 0.7) * (0.10 * (s + 1))
                    cube(kx + sway, s * sh + sh * 0.5, kz, 0.16, sh + 0.04, 0.08, 0x269856 if s % 2 == 0 else 0x32b262, rz=sway * 18)
            elif kind == "coral":
                _, cx, cy, cz, cr, col = pr
                sphere(cx, cr * 0.65, cz, cr, col)
                sphere(cx + cr * 0.65, cr * 0.45, cz + 0.15, cr * 0.65, col)
                sphere(cx - cr * 0.55, cr * 0.40, cz - 0.10, cr * 0.58, col)
            elif kind == "bubble":
                _, bx, by, bz, br, spd = pr
                yy = ((by + now * spd) % 5.4) + 0.3
                xx = bx + math.sin(now * 2.6 + by) * 0.14
                sphere(xx, yy, bz, br, 0xb8f2ff)

    elif sid == "market":
        cls(0x64b4ec)
        fog(0x7ac2f2, 15.0, 36.0)
        light(-0.4, -1.0, -0.35, 0.48)
        # Cobblestone market square
        plane(0, 0, 0, 22, 20, 0xffffff, tex="cobble", uv=6)
        # Rear market stalls (3 stalls across the back)
        for sx, aw_col in [(-3.8, 0xffffff), (0.0, 0xd8f0ff), (3.8, 0xfff0c8)]:
            # Wooden counter
            cube(sx, 0.55, -4.1, 3.2, 1.1, 1.2, 0xc89660, tex="wood")
            # Support posts
            cube(sx - 1.45, 1.8, -4.5, 0.16, 3.6, 0.16, 0x8a5832)
            cube(sx + 1.45, 1.8, -4.5, 0.16, 3.6, 0.16, 0x8a5832)
            cube(sx - 1.45, 1.7, -3.55, 0.14, 3.4, 0.14, 0x8a5832)
            cube(sx + 1.45, 1.7, -3.55, 0.14, 3.4, 0.14, 0x8a5832)
            # Striped canopy awning
            cube(sx, 3.35, -3.95, 3.45, 0.14, 1.75, aw_col, rx=16, tex="awning")
            # Produce crates on counter
            for cx_off, pcol in [(-0.85, 0xe83a32), (0.0, 0xff9a28), (0.85, 0x54ba44)]:
                cube(sx + cx_off, 1.20, -3.85, 0.65, 0.24, 0.55, 0x9c6838)
                sphere(sx + cx_off - 0.14, 1.38, -3.85, 0.16, pcol)
                sphere(sx + cx_off + 0.14, 1.38, -3.85, 0.16, pcol)
                sphere(sx + cx_off, 1.44, -3.95, 0.16, pcol)
        # Side stalls framing left & right edges
        for side in (-1.0, 1.0):
            cube(side * 5.6, 0.55, -0.5, 1.3, 1.1, 5.4, 0xc08c58, tex="wood")
            cube(side * 5.45, 3.15, -0.5, 1.8, 0.14, 5.6, 0xffffff, rz=side * 16, tex="awning")
            cube(side * 5.9, 1.7, -2.8, 0.16, 3.4, 0.16, 0x8a5832)
            cube(side * 5.9, 1.7, 1.8, 0.16, 3.4, 0.16, 0x8a5832)
        # Festive overhead bunting pennants
        for i in range(9):
            bx = -4.2 + i * 1.05
            by = 4.05 - abs(bx) * 0.08 + math.sin(now * 3.0 + i) * 0.04
            bcol = [0xff5252, 0xffd23f, 0x42c8f5, 0x58db6e][i % 4]
            cube(bx, by, -2.4, 0.36, 0.34, 0.04, bcol, rz=45)

    elif sid == "forest":
        cls(0x74c6f2)
        fog(0x88d0f4, 16.0, 38.0)
        light(-0.35, -1.0, -0.4, 0.48)
        # Lush forest meadow floor
        plane(0, 0, 0, 28, 24, 0xffffff, tex="grass", uv=7)
        # Gentle distant hills
        sphere(-7.5, -0.8, -8.5, 5.2, 0x4aa84e)
        sphere(0.5, -1.2, -9.5, 6.2, 0x52b454)
        sphere(8.0, -0.6, -8.2, 5.0, 0x449e48)
        # Perimeter woodland trees
        for pr in g.props:
            _, tx, ty, tz, th, leaf_col = pr
            cyl(tx, 0.0, tz, 0.38, th * 0.65, 0x7c4e2c)
            sphere(tx, th * 0.72, tz, 1.45, leaf_col)
            sphere(tx - 0.75, th * 0.60, tz + 0.2, 1.05, leaf_col)
            sphere(tx + 0.78, th * 0.62, tz - 0.15, 1.08, leaf_col)
            sphere(tx, th * 0.96, tz, 1.00, 0x48b84e)

    elif sid == "teddy_shelf":
        cls(0xf0d0c4)
        fog(0xf0d0c4, 14.0, 30.0)
        light(-0.2, -0.75, -0.65, 0.58)
        # Cozy pastel toy-shop back wallpaper
        cube(0, 2.7, -1.15, 12.5, 7.6, 0.2, 0xffffff, tex="wallpaper")
        # Wooden toy cabinet frame (left, right, top valance, bottom)
        cube(-4.05, 2.55, -0.28, 0.36, 5.6, 1.35, 0xb87644, tex="wood")
        cube(4.05, 2.55, -0.28, 0.36, 5.6, 1.35, 0xb87644, tex="wood")
        cube(0.0, 5.25, -0.28, 8.46, 0.42, 1.40, 0x9c5e32, tex="wood")
        # 3 warm wooden shelves with pastel lip trim
        for sy in (0.76, 2.26, 3.76):
            cube(0.0, sy - 0.08, -0.28, 7.85, 0.16, 1.30, 0xc8864e, tex="wood")
            cube(0.0, sy - 0.11, 0.38, 7.85, 0.07, 0.04, 0xf7dfba)

    elif sid == "ladder_shop":
        cls(0x9ca4b4)
        fog(0x9ca4b4, 15.0, 34.0)
        light(-0.2, -1.0, -0.45, 0.56)
        # Hardware store checkered floor
        plane(0, 0, 0, 20, 18, 0xffffff, tex="tile", uv=6)
        # Pegboard back wall & side walls
        cube(0, 3.2, -4.2, 14.0, 6.8, 0.25, 0xffffff, tex="pegboard")
        cube(-6.6, 3.2, 0.0, 0.3, 6.8, 12.0, 0xc8ced8)
        cube(6.6, 3.2, 0.0, 0.3, 6.8, 12.0, 0xc8ced8)
        # Hardware shop rear sign banner & paint cans counter
        cube(0, 4.95, -3.95, 6.4, 0.72, 0.12, 0xd43e36)
        cube(0, 4.95, -3.88, 6.1, 0.56, 0.04, 0xffd242)
        cube(0, 0.55, -3.75, 11.2, 1.1, 0.75, 0x768296)
        for i in range(8):
            px = -4.2 + i * 1.2
            pcol = [0xe8443a, 0x3b92e8, 0xf2c238, 0x46ba5e][i % 4]
            cyl(px, 1.10, -3.72, 0.24, 0.42, pcol)
            # Hanging wrenches/hammers on pegboard
            cube(px, 2.85, -4.02, 0.12, 0.72, 0.06, 0x4c5464)
            cube(px, 3.16, -4.02, 0.34, 0.14, 0.06, pcol)
        # Overhead fluorescent shop lights
        for lx in (-2.8, 0.0, 2.8):
            cube(lx, 5.5, -1.0, 1.8, 0.12, 0.35, 0xf8fcff)

    elif sid == "mouth":
        cls(0x3a0b16)
        fog(0x28060e, 7.5, 16.0)
        light(-0.15, -0.5, -0.85, 0.62)
        # Dark deep throat back cavity
        sphere(0.0, 2.25, -3.5, 3.6, 0x24050d)
        # Soft palate arch & clearly visible dangling pink uvula
        cube(0.0, 3.85, -2.0, 5.8, 0.9, 1.4, 0x9c283e)
        sway = math.sin(now * 2.2) * 0.06
        cyl(sway, 2.48, -1.95, 0.24, 0.95, 0xd85872)
        sphere(sway * 1.4, 2.38, -1.95, 0.34, 0xe86a84)
        # Plump curved pink tongue resting behind the lower tooth arch (never covering front teeth!)
        sphere(0.0, 0.32, -1.65, 1.85, 0xe6627c)
        sphere(-0.85, 0.48, -1.45, 1.15, 0xee7088)
        sphere(0.85, 0.48, -1.45, 1.15, 0xee7088)
        # Center tongue groove line
        cube(0.0, 0.98, -1.55, 0.10, 0.12, 1.8, 0xc84862)
        # Upper & lower horseshoe pink gums
        for i in range(13):
            u = -1.0 + 2.0 * i / 12.0
            ang = u * 1.20
            gx = math.sin(ang) * 2.60
            gz = math.cos(ang) * 1.38 - 0.40
            sphere(gx, 0.72, gz, 0.56, 0xf07892)
            sphere(gx, 3.68, gz, 0.56, 0xf07892)
        # Rosy red outer lips framing the top, bottom, and corners of the open mouth
        for i in range(15):
            u = -1.0 + 2.0 * i / 14.0
            lx = u * 3.8
            arch = (1.0 - u * u) * 0.55
            sphere(lx, 4.35 + arch, 0.75, 0.65, 0xd8324c)
            sphere(lx, 0.12 - arch * 0.7, 0.75, 0.65, 0xd8324c)
        # Left & right mouth corners / cheeks
        for side in (-1.0, 1.0):
            cube(side * 4.1, 2.2, -0.3, 1.3, 4.8, 3.2, 0xb82440)
            sphere(side * 3.55, 2.2, 0.65, 0.95, 0xd8324c)

    elif sid == "fridge":
        cls(0xbcdaf2)
        fog(0xbcdaf2, 13.0, 28.0)
        light(0.0, -0.8, -0.6, 0.65)
        # Glowing icy-white fridge back wall
        cube(0.0, 2.6, -1.10, 7.2, 6.2, 0.20, 0xedf6ff)
        # Crisp white fridge inner walls & outer silver/white door gasket border
        cube(-3.45, 2.6, -0.15, 0.35, 6.0, 1.9, 0xe2eef8)
        cube(3.45, 2.6, -0.15, 0.35, 6.0, 1.9, 0xe2eef8)
        cube(-3.75, 2.6, 0.72, 0.34, 6.4, 0.35, 0x98aab8)
        cube(3.75, 2.6, 0.72, 0.34, 6.4, 0.35, 0x98aab8)
        cube(0.0, 5.45, -0.15, 7.6, 0.45, 1.9, 0xd8e8f6)
        # Cool top fridge interior LED light bar
        cube(0.0, 5.15, -0.35, 4.2, 0.14, 0.32, 0xffffff)
        # Translucent-look icy-blue crisper drawer at the very bottom
        cube(0.0, 0.32, -0.25, 6.4, 0.62, 1.45, 0x9cd2f5)
        cube(0.0, 0.60, 0.48, 6.4, 0.08, 0.08, 0xffffff)
        # 3 refrigerator shelves with bright crisp front trim
        for sy in (0.88, 2.22, 3.56):
            cube(0.0, sy - 0.06, -0.20, 6.55, 0.11, 1.42, 0xcce4f8)
            cube(0.0, sy - 0.06, 0.51, 6.55, 0.09, 0.06, 0xffffff)

    elif sid == "barn":
        cls(0x6e241e)
        fog(0x5c1d18, 13.0, 32.0)
        light(-0.25, -1.0, -0.4, 0.52)
        # Golden straw/hay floor
        plane(0, 0, 0, 20, 18, 0xffffff, tex="hay", uv=6)
        # Red wooden barn walls
        cube(0.0, 3.3, -4.0, 13.5, 7.0, 0.25, 0xffffff, tex="barnwood")
        cube(-6.2, 3.3, 0.0, 0.3, 7.0, 11.5, 0xffffff, tex="barnwood")
        cube(6.2, 3.3, 0.0, 0.3, 7.0, 11.5, 0xffffff, tex="barnwood")
        # Chunky dark timber support beams & cross braces
        for bx in (-4.4, -1.8, 1.8, 4.4):
            cube(bx, 3.2, -3.78, 0.32, 6.4, 0.30, 0x6b3e22, tex="wood")
        cube(0.0, 4.4, -3.72, 12.4, 0.34, 0.36, 0x6b3e22, tex="wood")
        # Bright sunlit hayloft window high on the back wall
        cube(0.0, 3.15, -3.84, 2.0, 1.6, 0.12, 0x6b3e22)
        cube(0.0, 3.15, -3.80, 1.65, 1.28, 0.08, 0xffe48c)
        cube(0.0, 3.15, -3.74, 0.12, 1.32, 0.08, 0x6b3e22)
        cube(0.0, 3.15, -3.74, 1.68, 0.12, 0.08, 0x6b3e22)
        # Stacked golden hay bales in the far corners
        for hx, hy, hz in [(-4.8, 0.5, -2.9), (-4.7, 1.35, -3.1), (-3.5, 0.45, -3.2),
                           (4.8, 0.5, -2.9), (4.6, 1.35, -3.1), (3.5, 0.45, -3.2)]:
            cube(hx, hy, hz, 1.35, 0.85, 0.95, 0xe8bc48, tex="hay")
        # Low wooden stall fence rail along back
        cube(0.0, 0.72, -3.45, 7.2, 0.14, 0.14, 0x8a542c)
        cube(0.0, 1.22, -3.45, 7.2, 0.14, 0.14, 0x8a542c)

    elif sid == "night_sky":
        cls(0x090e26)
        fog(0x090e26, 14.0, 34.0)
        light(-0.2, -0.6, -0.8, 0.74)
        # Glowing golden crescent moon in upper-left sky
        sphere(-3.9, 4.30, -2.5, 0.88, 0xffe885)
        sphere(-3.47, 4.46, -2.15, 0.78, 0x090e26)
        # Low dark midnight horizon hills along the very bottom edge
        sphere(-5.0, -2.25, -3.8, 3.6, 0x12193a)
        sphere(0.4, -2.45, -4.0, 4.0, 0x161f46)
        sphere(5.4, -2.20, -3.8, 3.5, 0x12193a)
        # Subtle twinkling distant star dust
        for pr in g.props:
            _, dx, dy, dz, ds, ph = pr
            tw = 0.65 + 0.35 * math.sin(now * 3.2 + ph)
            cube(dx, dy, dz, ds * tw, ds * tw, ds * tw, 0xa8c8ff)

    elif sid == "pond":
        cls(0x7cd0f4)
        fog(0x90d8f8, 16.0, 36.0)
        light(-0.3, -1.0, -0.4, 0.50)
        # Shimmering pond water
        plane(0, 0, 0, 16, 14, 0xffffff, tex="water", uv=5)
        # Lush grassy banks framing left, right, and back shoreline
        cube(0.0, 0.12, -5.6, 18.0, 0.55, 4.2, 0xffffff, tex="grass")
        cube(-6.6, 0.12, 0.0, 4.2, 0.55, 14.0, 0xffffff, tex="grass")
        cube(6.6, 0.12, 0.0, 4.2, 0.55, 14.0, 0xffffff, tex="grass")
        # Smooth gray shore boulders
        for bx, bz, br in [(-4.4, -3.1, 0.75), (4.5, -2.9, 0.82), (-4.7, 1.4, 0.62), (4.6, 1.6, 0.68)]:
            sphere(bx, 0.25, bz, br, 0x8a929c)
        # Floating green lily pads + pink lotus buds & cattail reeds
        for pr in g.props:
            kind = pr[0]
            if kind == "lily":
                _, lx, ly, lz, lr, has_fl = pr
                cyl(lx, ly, lz, lr, 0.06, 0x329c46)
                if has_fl:
                    sphere(lx, ly + 0.14, lz, 0.15, 0xff82b2)
            elif kind == "reed":
                _, rx, ry, rz, rh, ph = pr
                sw = math.sin(now * 1.8 + ph) * 0.06
                cyl(rx + sw, 0.0, rz, 0.05, rh, 0x3b8a36)
                cyl(rx + sw * 1.3, rh * 0.72, rz, 0.10, 0.34, 0x6b3a1e)


def draw_scene_items():
    now = t()
    for i, it in enumerate(g.items):
        info = ITEMS[it.kind]
        anim_name = info["anim"]
        anim_t = now * it.anim_spd + it.phase
        sc = it.scale
        col = it.color
        ry = it.ry

        # Stars stay fixed in place, with a sparkling twinkle shimmer + anim="twinkle"!
        if it.kind == "star":
            pulse = 1.0 + 0.14 * math.sin(now * 4.6 + it.phase)
            sc = sc * pulse

        # Pop scale slightly if freshly spotted right during the clear flash!
        if g.clear_timer > 0.0 and it.is_odd:
            sc = sc * (1.18 + 0.12 * math.sin(now * 35.0))
            col = 0xffffff

        if anim_name:
            model(it.model_name, it.x, it.y, it.z, s=sc, ry=ry, color=col, anim=anim_name, t=anim_t)
        else:
            model(it.model_name, it.x, it.y, it.z, s=sc, ry=ry, color=col)


# ============================================================================
# 2D HUD & RETICLE
# ============================================================================

def draw_bracket_box(x, y, w, h, col, arm=6):
    x = int(x)
    y = int(y)
    w = int(w)
    h = int(h)
    # Top-left
    rect(x, y, arm, 2, col)
    rect(x, y, 2, arm, col)
    # Top-right
    rect(x + w - arm, y, arm, 2, col)
    rect(x + w - 2, y, 2, arm, col)
    # Bottom-left
    rect(x, y + h - 2, arm, 2, col)
    rect(x, y + h - arm, 2, arm, col)
    # Bottom-right
    rect(x + w - arm, y + h - 2, arm, 2, col)
    rect(x + w - 2, y + h - arm, 2, arm, col)


def draw_cursor(mx, my, hovering):
    x = int(mx)
    y = int(my)
    col = 0xffdf48 if hovering else 0xffffff
    # Crisp PSX crosshair cursor
    rect(x - 6, y, 4, 1, 0x0a0d14)
    rect(x + 3, y, 4, 1, 0x0a0d14)
    rect(x, y - 6, 1, 4, 0x0a0d14)
    rect(x, y + 3, 1, 4, 0x0a0d14)
    rect(x - 5, y - 1, 4, 2, col)
    rect(x + 2, y - 1, 4, 2, col)
    rect(x - 1, y - 5, 2, 4, col)
    rect(x - 1, y + 2, 2, 4, col)
    rect(x, y, 1, 1, 0xff4655)


def draw_hud():
    now = t()

    if g.state == "verb":
        ui_verb_flash("SPOT IT!", "CLICK WHAT DOESN'T BELONG!", g.verb_t / 0.9)
        return

    if g.state == "title":
        # Top badge & bold title panel over live cycling 3D scenes
        rect(0, 0, 320, 240, 0x48080e18)
        rect(22, 28, 276, 62, 0xd80d1422)
        rect(22, 28, 276, 3, 0x46c8ff)
        rect(22, 88, 276, 2, 0x2a4a6e)
        center_text("SIMPLE TIME ATTACK", 35, 0x46c8ff)
        # Double-struck bold title
        ttl = "SPOT WHAT DOESN'T BELONG"
        tx = center_x(ttl)
        text(ttl, tx + 1, 52, 0x162638)
        text(ttl, tx, 51, 0xffdf48)
        center_text("10 SCENES  -  15 SECONDS", 70, 0xc8daf0)

        # Bottom prompt strip
        rect(22, 174, 276, 48, 0xd80d1422)
        rect(22, 174, 276, 2, 0xffdf48)
        center_text("CLICK THE ITEM FROM THE WRONG SCENE!", 182, 0xffffff)
        pulse = (int(now * 3.0) % 2) == 0
        center_text("CLICK OR PRESS SPACE TO START", 198, 0x62f29c if pulse else 0x3ac272)
        if g.best_score > 0:
            center_text("BEST: " + str(g.best_score) + " (" + str(g.best_cleared) + " SCENES)", 212, 0xffdf48)
        return

    # Wrong-click subtle red screen border flash
    if g.wrong_flash > 0.0:
        rect(0, 0, 320, 5, 0xddff3844)
        rect(0, 235, 320, 5, 0xddff3844)
        rect(0, 0, 5, 240, 0xddff3844)
        rect(315, 0, 5, 240, 0xddff3844)

    # Top slim translucent HUD bar (kept super clean & compact!)
    rect(0, 0, 320, 22, 0xc40b101c)
    rect(0, 22, 320, 1, 0x304868)

    # Left: Scene name pill
    sname = g.scene["name"]
    shadow_text(sname, 8, 6, 0x46c8ff)

    # Center: Countdown timer (pulses red under 5s!)
    t_str = fmt_time(g.time_left)
    t_col = 0xffffff
    if g.time_left <= 5.0:
        t_col = 0xff4858 if (int(now * 6.0) % 2 == 0) else 0xffd248
    elif g.time_left <= 8.0:
        t_col = 0xffd248
    center_text(t_str + "s", 6, t_col)

    # Thin progress bar right under top HUD
    frac = clamp(g.time_left / GAME_TIME, 0.0, 1.0)
    bar_col = 0xff4858 if g.time_left <= 5.0 else (0xffd248 if g.time_left <= 8.0 else 0x46c8ff)
    rect(0, 21, int(320 * frac), 2, bar_col)

    # Right: Score + streak badge
    sc_str = str(g.score)
    shadow_text(sc_str, 312 - len(sc_str) * 7, 6, 0xffdf48)
    if g.streak >= 2:
        st_str = "x" + str(g.streak)
        shadow_text(st_str, 248, 6, 0x62f29c)

    # Subtle bottom-left cleared counter
    rect(6, 222, 74, 13, 0xa80b101c)
    shadow_text("FOUND:" + str(g.cleared), 10, 224, 0xc8daf0)

    # Hover / Keyboard selection corner brackets (same style for EVERY item so it never spoils!)
    if g.state == "play":
        if g.clear_timer > 0.0:
            # Flash bright green box around the spotted odd item!
            for it in g.items:
                if it.is_odd and it.screen is not None:
                    sx, sy, hw, hh, _ = it.screen
                    draw_bracket_box(sx - hw, sy - hh, hw * 2, hh * 2, 0x62f29c, 8)
        elif g.hover_idx >= 0 and g.hover_idx < len(g.items):
            it = g.items[g.hover_idx]
            if it.screen is not None:
                sx, sy, hw, hh, _ = it.screen
                draw_bracket_box(sx - hw, sy - hh, hw * 2, hh * 2, 0xffdf48, 6)

        if not g.use_keyboard:
            draw_cursor(mouse_x(), mouse_y(), g.hover_idx >= 0)

    # Floating popups
    for p in g.popups:
        msg, px, py, col, age, life = p
        shadow_text(msg, int(px - len(msg) * 3.5), int(py), col)

    # Game Over summary overlay
    if g.state == "over":
        rect(0, 0, 320, 240, 0xaa080d16)
        rect(38, 38, 244, 152, 0xe8101828)
        rect(38, 38, 244, 3, 0x46c8ff)
        rect(38, 188, 244, 2, 0x2a4a6e)
        center_text("TIME'S UP!", 48, 0xffdf48)
        center_text("SCORE: " + str(g.score), 74, 0xffffff)
        center_text("SCENES CLEARED: " + str(g.cleared), 96, 0x62f29c)
        center_text("BEST STREAK: x" + str(g.best_streak), 114, 0x46c8ff)
        center_text("WRONG CLICKS: " + str(g.wrongs), 132, 0xff7a82 if g.wrongs > 0 else 0x9fb8d4)
        if not challenge_mode():
            pulse = (int(now * 3.0) % 2) == 0
            center_text("CLICK OR SPACE TO PLAY AGAIN", 164, 0x62f29c if pulse else 0x3ac272)


def _draw():
    cx, cy, cz, tx, ty, tz, fov = g.scene["cam"]
    cam(cx + g.shake_x, cy + g.shake_y, cz, tx + g.shake_x * 0.4, ty + g.shake_y * 0.4, tz, fov)
    draw_scene_env()
    draw_scene_items()
    draw_hud()
