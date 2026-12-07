# HOUSE GAUNTLET
# Continuous 5-Stage Time Trial: Key -> Attic -> Painting -> Shingles -> Roof!
#   Stage 1 (House Key):     Scroll/Click/A-D cycle keys; Click Lock / Space test
#   Stage 2 (Attic Path):    WASD run, Space shove, Click+Drag fling furniture
#   Stage 3 (Painting):      Click/Space hammer nail; A/D or Mouse level for 2.0s
#   Stage 4 (Shingles):      Click slot lay -> Click shingle zoom -> Nail 2 corners -> Back
#   Stage 5 (Roof Ladder):   A/D walk + Space drop ladder -> Q/W hands, O/P feet
import math

MAX_TOTAL_TIME = 240.0
STAGE_NAMES = [
    "HOUSE KEY",
    "ATTIC PATH",
    "HANG THE PAINTING",
    "SHINGLES",
    "GET OFF MY ROOF",
]
STAGE_SHORT = ["KEY", "ATTIC", "FRAME", "ROOF", "LADDER"]
STAGE_SUMMARY = [
    "MATCH KEY TO 3 DOOR LOCKS",
    "SHOVE FURNITURE TO ATTIC",
    "HAMMER NAIL & LEVEL FRAME",
    "LAY 10 SHINGLES & NAIL ALL",
    "DROP LADDER & QWOP DESCENT",
]
STAGE_CONTROLS = [
    ("SCROLL / A-D : CYCLE KEYS", "CLICK LOCK OR SPACE : TRY KEY"),
    ("WASD : RUN   SPACE : SHOVE", "CLICK + DRAG : FLING FURNITURE"),
    ("CLICK / SPACE : HAMMER IN GREEN", "A/D OR MOUSE : LEVEL FOR 2.0s"),
    ("CLICK SLOT : LAY   CLICK SHINGLE : ZOOM", "CLICK 2 NAILS -> ESC / SPACE / BACK"),
    ("A/D + SPACE : DROP LADDER ON PAD", "Q/W = HANDS, O/P = FEET (ALTERNATE!)"),
]

# Shared constants for Stage 1 (House Key)
S1_LOCKS = [
    {"name": "DEADBOLT", "keys": 6, "metal": 0xd8a842, "trim": 0x9e7020},
    {"name": "BRASS KNOB", "keys": 7, "metal": 0xc89652, "trim": 0x865c28},
    {"name": "CHAIN LOCK", "keys": 8, "metal": 0xb8c4d4, "trim": 0x6c7a8e},
]
S1_SHAPES = ["ROUND", "SQUARE", "DIAMOND", "CROWN"]
S1_METALS = [
    (0xe8c048, 0xb88a22, 0xfff0a0),
    (0xc8d2de, 0x8a96a8, 0xf2f7ff),
    (0xdc9a5a, 0x9e622c, 0xffd2a0),
    (0xd6be72, 0x98823c, 0xfff4c2),
]

# Shared constants for Stage 2 (Attic Path)
ASPECT = 320.0 / 240.0
S2_ROOM_X0 = -5.8
S2_ROOM_X1 = 5.8
S2_ROOM_Z0 = -10.3
S2_ROOM_Z1 = 8.2
S2_WALLS = [
    (-6.0, -2.15, -0.35, 0.35),
    (2.15, 6.0, -0.35, 0.35),
    (-6.0, -2.25, -10.5, -6.35),
    (2.25, 6.0, -10.5, -6.35),
]

# Shared constants for Stage 3 (Hang the Painting)
S3_PIVOT_X = 160.0
S3_PIVOT_Y = 76.0
S3_HOLD_TARGET = 2.0
S3_LEVEL_TOL = 2.6
S3_SPEED_TOL = 14.0

# Shared constants for Stage 4 (Shingles)
S4_COLS = 5
S4_ROWS = 2
S4_TOTAL = 10
S4_SW = 52
S4_SH = 54
S4_GX = 6
S4_GY = 8
S4_X0 = 18
S4_Y0 = 70
S4_ZM_X = 48
S4_ZM_Y = 58
S4_ZM_W = 224
S4_ZM_H = 128
S4_NAIL_L = (86, 88)
S4_NAIL_R = (234, 88)
S4_NAIL_R_HIT = 20
S4_BACK_BTN = (102, 200, 116, 26)
S4_PALS = [
    (0x7c4632, 0x5c3020, 0x9c6048),
    (0x6e3f2d, 0x4f2a1c, 0x8e5840),
    (0x844c36, 0x603322, 0xa4684e),
]

# Shared constants for Stage 5 (Get Off My Roof)
S5_ROOF_Y = 66
S5_GROUND_Y = 214
S5_RUNGS = 10
S5_RUNG_TOP = 70.0
S5_RUNG_STEP = 14.2
S5_REACH_DUR = 0.17
S5_YARD_SLOTS = [76, 160, 244]
S5_PAD_W = 58
S5_LIMB_BTNS = {
    "lh": (244, 72, 32, 30),
    "rh": (280, 72, 32, 30),
    "lf": (244, 114, 32, 30),
    "rf": (280, 114, 32, 30),
}


class Obj:
    pass


g = Obj()
g.best_score = 0
g.best_time = 999.0


# ============================================================================
# SHARED HELPERS & PIXEL / 3D UTILITIES
# ============================================================================

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def lerp(a, b, k):
    return a + (b - a) * k


def rint(n):
    if n <= 1:
        return 0
    v = int(rnd(n))
    return n - 1 if v >= n else v


def rchoice(seq):
    return seq[rint(len(seq))]


def rrange(a, b):
    return a + rnd(b - a)


def shuffle_list(seq):
    a = list(seq)
    for i in range(len(a) - 1, 0, -1):
        j = rint(i + 1)
        a[i], a[j] = a[j], a[i]
    return a


def pt_in(mx, my, x, y, w, h):
    return mx >= x and mx < x + w and my >= y and my < y + h


def dist2(x0, y0, x1, y1):
    dx = x1 - x0
    dy = y1 - y0
    return dx * dx + dy * dy


def fmt_time(sec):
    s = max(0.0, sec)
    tenths = int(round(s * 10.0))
    return str(tenths // 10) + "." + str(tenths % 10)


def fmt_mmss(sec):
    s = max(0.0, sec)
    tenths = int(round(s * 10.0))
    mins = tenths // 600
    rem_s = (tenths % 600) // 10
    d1 = tenths % 10
    if mins > 0:
        ss = ("0" + str(rem_s)) if rem_s < 10 else str(rem_s)
        return str(mins) + ":" + ss + "." + str(d1)
    return str(rem_s) + "." + str(d1) + "s"


def fmt_deg(deg):
    sign = "+" if deg >= 0.05 else ("-" if deg <= -0.05 else " ")
    v = abs(deg)
    tenths = int(round(v * 10.0))
    return sign + str(tenths // 10) + "." + str(tenths % 10)


def center_x(s, small=False):
    cw = 4.0 if small else 7.0
    return int(160.0 - len(s) * cw * 0.5)


def shadow_text(s, x, y, col, small=False):
    text(s, int(x) + 1, int(y) + 1, 0x0a0d14, small=small)
    text(s, int(x), int(y), col, small=small)


def center_text(s, y, col, small=False):
    shadow_text(s, center_x(s, small), y, col, small=small)


def draw_outline(x, y, w, h, col, thick=1):
    x, y, w, h, thick = int(x), int(y), int(w), int(h), int(thick)
    rect(x, y, w, thick, col)
    rect(x, y + h - thick, w, thick, col)
    rect(x, y, thick, h, col)
    rect(x + w - thick, y, thick, h, col)


def draw_circle(cx, cy, r, col):
    cx, cy, r = int(cx), int(cy), int(r)
    if r <= 0:
        return
    r2 = r * r
    for dy in range(-r, r + 1):
        dx = int(math.sqrt(max(0, r2 - dy * dy)))
        if dx >= 0:
            rect(cx - dx, cy + dy, dx * 2 + 1, 1, col)


def draw_ring(cx, cy, r_out, r_in, col):
    cx, cy, r_out, r_in = int(cx), int(cy), int(r_out), int(r_in)
    ro2 = r_out * r_out
    ri2 = r_in * r_in
    for dy in range(-r_out, r_out + 1):
        xo = int(math.sqrt(max(0, ro2 - dy * dy)))
        if abs(dy) < r_in:
            xi = int(math.sqrt(max(0, ri2 - dy * dy)))
            if xo > xi:
                rect(cx - xo, cy + dy, xo - xi, 1, col)
                rect(cx + xi + 1, cy + dy, xo - xi, 1, col)
        else:
            rect(cx - xo, cy + dy, xo * 2 + 1, 1, col)


def draw_diamond(cx, cy, r, col):
    cx, cy, r = int(cx), int(cy), int(r)
    for dy in range(-r, r + 1):
        span = r - abs(dy)
        rect(cx - span, cy + dy, span * 2 + 1, 1, col)


def draw_line(x0, y0, x1, y1, col, thick=2):
    dx = x1 - x0
    dy = y1 - y0
    steps = int(max(abs(dx), abs(dy)))
    if steps < 1:
        rect(int(x0), int(y0), thick, thick, col)
        return
    step_inc = max(1, thick)
    n = max(1, steps // step_inc)
    for i in range(n + 1):
        u = i / float(n)
        px = int(x0 + dx * u - thick * 0.5)
        py = int(y0 + dy * u - thick * 0.5)
        rect(px, py, thick, thick, col)


def rot_pt(px, py, lx, ly, ca, sa):
    return (px + lx * ca - ly * sa, py + lx * sa + ly * ca)


def draw_rot_rect(px, py, x0, y0, x1, y1, ca, sa, col, step=2):
    c0 = rot_pt(px, py, x0, y0, ca, sa)
    c1 = rot_pt(px, py, x1, y0, ca, sa)
    c2 = rot_pt(px, py, x1, y1, ca, sa)
    c3 = rot_pt(px, py, x0, y1, ca, sa)
    ymin = int(math.floor(min(c0[1], c1[1], c2[1], c3[1])))
    ymax = int(math.ceil(max(c0[1], c1[1], c2[1], c3[1])))
    if ymin < 0:
        ymin = 0
    if ymax > 239:
        ymax = 239
    edges = ((c0, c1), (c1, c2), (c2, c3), (c3, c0))
    for sy in range(ymin, ymax + 1, step):
        fy = sy + 0.5
        xl = 9999.0
        xr = -9999.0
        for a, b in edges:
            ay, by = a[1], b[1]
            if (ay <= fy < by) or (by <= fy < ay):
                t_e = (fy - ay) / (by - ay)
                ix = a[0] + (b[0] - a[0]) * t_e
                if ix < xl:
                    xl = ix
                if ix > xr:
                    xr = ix
        if xr >= xl:
            ix0 = int(xl)
            iw = int(xr - xl) + 1
            if iw > 0:
                rect(ix0, sy, iw, step, col)


def add_popup(msg, sx, sy, col, life=0.9):
    g.popups.append([msg, float(sx), float(sy), col, 0.0, life])


def add_sparks(sx, sy, col, count=10):
    for _ in range(count):
        ang = rnd(6.283)
        spd = 25.0 + rnd(72.0)
        g.sparks.append([
            float(sx), float(sy),
            math.cos(ang) * spd, math.sin(ang) * spd - 22.0,
            col, 0.0, 0.24 + rnd(0.26),
        ])


# ============================================================================
# STAGE 1: HOUSE KEY
# ============================================================================

def s1_draw_head(shape, cx, cy, r, cm, cd, ch, hole):
    cx, cy, r = int(cx), int(cy), int(r)
    if shape == "ROUND":
        draw_circle(cx, cy, r, cd)
        draw_circle(cx, cy, r - 2, cm)
        draw_circle(cx - r // 4, cy - r // 4, max(2, r // 3), ch)
        draw_circle(cx - r // 3, cy, max(3, r // 3), hole)
    elif shape == "SQUARE":
        rect(cx - r, cy - r, r * 2, r * 2, cd)
        rect(cx - r + 2, cy - r + 2, r * 2 - 4, r * 2 - 4, cm)
        rect(cx - r + 3, cy - r + 3, r * 2 - 6, 3, ch)
        rect(cx - r + 4, cy - r // 2, max(4, r // 2), r, hole)
    elif shape == "DIAMOND":
        draw_diamond(cx, cy, r + 2, cd)
        draw_diamond(cx, cy, r, cm)
        draw_diamond(cx - 2, cy - 2, max(2, r // 2), ch)
        draw_diamond(cx - r // 3, cy, max(3, r // 3), hole)
    else:
        rect(cx - r + 3, cy - r + 2, r * 2 - 3, r * 2 - 4, cd)
        rect(cx - r + 5, cy - r + 4, r * 2 - 7, r * 2 - 8, cm)
        rect(cx - r - 2, cy - r + 1, 8, 6, cd)
        rect(cx - r - 1, cy - r + 2, 6, 4, ch)
        rect(cx - r - 3, cy - 3, 9, 6, cd)
        rect(cx - r - 2, cy - 2, 7, 4, cm)
        rect(cx - r - 2, cy + r - 7, 8, 6, cd)
        rect(cx - r - 1, cy + r - 6, 6, 4, cm)
        rect(cx - 1, cy - 4, 6, 8, hole)


def s1_draw_blade(x0, cy, notches, cm, cd, ch, bg):
    bw, bh = 96, 18
    yt = int(cy - bh // 2)
    rect(x0, yt, bw, bh, cd)
    rect(x0, yt + 2, bw - 3, bh - 4, cm)
    rect(x0 + 2, yt + 3, bw - 8, 3, ch)
    rect(x0 + 4, yt + 7, bw - 14, 2, cd)
    rect(x0 + bw - 4, yt, 4, 4, bg)
    rect(x0 + bw - 4, yt + bh - 4, 4, 4, bg)
    cuts = [2, 6, 10]
    for i in range(4):
        nx = x0 + 12 + i * 20
        dep = cuts[notches[i]]
        ny = yt + bh - dep
        rect(nx, ny, 13, dep + 1, bg)
        rect(nx - 1, ny - 2, 15, 2, cd)


def s1_rand_notches():
    for _ in range(12):
        n = [rint(3), rint(3), rint(3), rint(3)]
        if len(set(n)) >= 2:
            return tuple(n)
    return (0, 2, 1, 2)


def s1_mutate(base, changes=1):
    n = list(base)
    idxs = shuffle_list([0, 1, 2, 3])
    for i in range(changes):
        p = idxs[i]
        opts = [v for v in (0, 1, 2) if v != n[p]]
        n[p] = rchoice(opts)
    return tuple(n)


def s1_gen_lock(idx):
    s = g.s1
    ld = S1_LOCKS[idx]
    nk = ld["keys"]
    t_sh = rchoice(S1_SHAPES)
    t_nt = s1_rand_notches()
    seen = set()
    seen.add((t_sh, t_nt))
    keys = [{"shape": t_sh, "notches": t_nt, "match": True, "tried": False, "metal": rchoice(S1_METALS)}]
    for d_i in range(2 if nk <= 6 else 3):
        for _ in range(20):
            cand = s1_mutate(t_nt, 1 if d_i == 0 else 2)
            if (t_sh, cand) not in seen:
                seen.add((t_sh, cand))
                keys.append({"shape": t_sh, "notches": cand, "match": False, "tried": False, "metal": rchoice(S1_METALS)})
                break
    for sh in shuffle_list([x for x in S1_SHAPES if x != t_sh])[:2]:
        if len(keys) >= nk:
            break
        if (sh, t_nt) not in seen:
            seen.add((sh, t_nt))
            keys.append({"shape": sh, "notches": t_nt, "match": False, "tried": False, "metal": rchoice(S1_METALS)})
    while len(keys) < nk:
        sh = rchoice(S1_SHAPES)
        nt = s1_rand_notches()
        if (sh, nt) not in seen:
            seen.add((sh, nt))
            keys.append({"shape": sh, "notches": nt, "match": False, "tried": False, "metal": rchoice(S1_METALS)})
    keys = shuffle_list(keys)
    if keys[0]["match"] and len(keys) > 1:
        sw = 1 + rint(len(keys) - 1)
        keys[0], keys[sw] = keys[sw], keys[0]
    s.lock_idx = idx
    s.lock_def = ld
    s.target_shape = t_sh
    s.target_notches = t_nt
    s.keys = keys
    s.sel = 0
    s.test_timer = 0.0
    s.test_ok = False
    s.bolt_open = 0.0
    s.cycle_anim = 0.0


def s1_init():
    g.s1 = Obj()
    g.s1.wrongs = 0
    s1_gen_lock(0)


def s1_cycle(delta):
    s = g.s1
    if s.test_timer > 0.0:
        return
    s.sel = (s.sel + delta) % len(s.keys)
    s.cycle_anim = 1.0 if delta > 0 else -1.0
    sfx("jingle", 0.65)


def s1_test():
    s = g.s1
    if s.test_timer > 0.0:
        return
    k = s.keys[s.sel]
    sfx("insert", 0.7)
    if k["match"]:
        s.test_ok = True
        s.test_timer = 0.50
        g.flash_col = 0x62f29c
        g.flash_t = 0.35
        sfx("unlock", 0.85)
        add_sparks(256, 82, 0xffe45c, 14)
        add_popup("UNLOCKED!", 256, 56, 0x62f29c, 0.85)
    else:
        s.test_ok = False
        s.test_timer = 0.32
        s.wrongs += 1
        k["tried"] = True
        g.total_time += 1.5
        g.stage_time += 1.5
        g.penalties += 1.5
        g.shake = 0.38
        g.flash_col = 0xff5a66
        g.flash_t = 0.24
        sfx("wrong", 0.85)
        add_sparks(256, 82, 0xff5a66, 10)
        add_popup("WRONG KEY! +1.5s", 244, 56, 0xff5a66, 0.9)


def s1_update(d):
    s = g.s1
    if abs(s.cycle_anim) > 0.01:
        s.cycle_anim *= max(0.0, 1.0 - d * 14.0)
    else:
        s.cycle_anim = 0.0

    if s.test_timer > 0.0:
        s.test_timer -= d
        if s.test_ok:
            s.bolt_open = min(1.0, s.bolt_open + d * 3.6)
        if s.test_timer <= 0.0:
            s.test_timer = 0.0
            if s.test_ok:
                if s.lock_idx + 1 >= len(S1_LOCKS):
                    complete_stage()
                else:
                    s1_gen_lock(s.lock_idx + 1)
        return

    wh = mouse_wheel()
    if wh > 0:
        s1_cycle(-1)
    elif wh < 0:
        s1_cycle(1)

    if btnp(0) or keyp("left") or keyp("a"):
        s1_cycle(-1)
    elif btnp(1) or keyp("right") or keyp("d"):
        s1_cycle(1)
    elif btnp(4) or keyp("space") or keyp("enter"):
        s1_test()
        return

    if mouse_btnp(0):
        mx, my = mouse_x(), mouse_y()
        if pt_in(mx, my, 202, 26, 110, 108):
            s1_test()
            return
        if pt_in(mx, my, 6, 152, 40, 52):
            s1_cycle(-1)
            return
        if pt_in(mx, my, 274, 152, 40, 52):
            s1_cycle(1)
            return
        n = len(s.keys)
        tw, gap = 26, 4
        sx = int((320 - (n * tw + (n - 1) * gap)) // 2)
        for i in range(n):
            tx = sx + i * (tw + gap)
            if pt_in(mx, my, tx, 212, tw, 22):
                if i != s.sel:
                    s.sel = i
                    s.cycle_anim = 0.6
                    sfx("jingle", 0.65)
                return
        if pt_in(mx, my, 52, 146, 216, 62):
            s1_cycle(1)


def s1_draw(ox, oy):
    s = g.s1
    # Door backdrop
    cls(0x4c2c18)
    for px in range(0, 320, 32):
        shade = 0x5c3720 if ((px // 32) % 2 == 0) else 0x54311c
        rect(px + ox, 20 + oy, 31, 120, shade)
        rect(px + 31 + ox, 20 + oy, 1, 120, 0x381e0f)
    draw_outline(6 + ox, 24 + oy, 308, 112, 0x3b2011, 2)

    # Blueprint Lock Spec Card
    bx, by, bw, bh = 12 + ox, 28 + oy, 184, 104
    rect(bx, by, bw, bh, 0x132234)
    draw_outline(bx, by, bw, bh, 0x4ea8de, 2)
    shadow_text("LOCK " + str(s.lock_idx + 1) + "/3: " + s.lock_def["name"], bx + 10, by + 6, 0x76d6ff, small=True)
    rect(bx + 6, by + 15, bw - 12, 1, 0x2a4f72)

    hx, hy, hw, hh = bx + 8, by + 20, 56, 66
    rect(hx, hy, hw, hh, 0x0d1826)
    draw_outline(hx, hy, hw, hh, 0x2c567d, 1)
    text("HEAD", hx + 19, hy + 4, 0x9ec8e8, small=True)
    s1_draw_head(s.target_shape, hx + 28, hy + 34, 14, 0x4fd4ff, 0x1d7ea8, 0xc2f2ff, 0x0d1826)
    text(s.target_shape, hx + int(28 - len(s.target_shape) * 2), hy + 56, 0xffe066, small=True)

    px, py, pw, ph = bx + 70, by + 20, 106, 66
    rect(px, py, pw, ph, 0x0d1826)
    draw_outline(px, py, pw, ph, 0x2c567d, 1)
    text("4 PIN NOTCHES", px + 26, py + 4, 0x9ec8e8, small=True)
    base_y = py + 52
    rect(px + 8, base_y, 90, 4, 0x2d4e6e)
    for i in range(4):
        nt = s.target_notches[i]
        cx = px + 15 + i * 21
        rect(cx + 2, py + 14, 9, 38, 0x15283d)
        th = [8, 17, 26][nt]
        ty = base_y - th
        for sy in range(py + 16, ty - 2, 4):
            rect(cx + 4, sy, 5, 1, 0x628eb8)
        pc = 0x62f29c if s.test_ok and s.test_timer > 0.0 else 0xffd24c
        rect(cx + 1, ty, 11, th, pc)
        rect(cx + 2, ty, 9, 3, 0xfff4b8)
        text(str(i + 1), cx + 5, base_y + 6, 0x7aa4c8, small=True)
    text("MATCH SHAPE + 4 NOTCHES", bx + 44, by + 92, 0x8bc4e8, small=True)

    # Brass Lock Plate
    lx, ly, lw, lh = 204 + ox, 28 + oy, 104, 104
    mx, my = mouse_x(), mouse_y()
    hov = (g.state == "play") and pt_in(mx, my, 202, 26, 110, 108)
    bext = int((1.0 - s.bolt_open) * 10)
    if bext > 0:
        rect(lx - bext, ly + 44, bext + 4, 18, 0x8e98a8)
    rect(lx, ly, lw, lh, s.lock_def["trim"])
    rect(lx + 3, ly + 3, lw - 6, lh - 6, s.lock_def["metal"])
    cx, cy = lx + lw // 2, ly + 50
    draw_circle(cx, cy, 26, s.lock_def["trim"])
    draw_circle(cx, cy, 21, 0xe8c464)
    if s.bolt_open > 0.45:
        rect(cx - 11, cy - 3, 22, 6, 0x161210)
    else:
        draw_circle(cx, cy - 5, 5, 0x161210)
        rect(cx - 3, cy - 3, 6, 15, 0x161210)
    if s.test_timer > 0.0:
        k = s.keys[s.sel]
        km = k["metal"]
        jig = int(math.sin(t() * 65.0) * 3.0) if not s.test_ok else 0
        s1_draw_head(k["shape"], cx + jig, cy + 2, 12, km[0], km[1], km[2], 0x1a1410)
    if hov:
        draw_outline(lx - 2, ly - 2, lw + 4, lh + 4, 0xffe058, 2)
    lbl = "OPEN!" if s.bolt_open > 0.2 else "CLICK TO TEST"
    rect(lx + 10, ly + lh - 18, lw - 20, 12, 0xaa0c121e)
    text(lbl, lx + int((lw - len(lbl) * 4) // 2), ly + lh - 15, 0x62f29c if s.bolt_open > 0.2 else 0xffe058, small=True)

    # Bottom Keyring Tray
    rect(0, 140, 320, 100, 0x141b28)
    rect(0, 140, 320, 2, 0x3b4f6e)
    k = s.keys[s.sel]
    km = k["metal"]
    hp = (g.state == "play") and pt_in(mx, my, 6, 152, 40, 52)
    hn = (g.state == "play") and pt_in(mx, my, 274, 152, 40, 52)
    rect(6, 152, 40, 52, 0x263854 if hp else 0x1c283c)
    draw_outline(6, 152, 40, 52, 0xffe058 if hp else 0x445c80, 1)
    shadow_text("<", 22, 165, 0xffe058 if hp else 0xc8daf0)
    text("PREV", 18, 184, 0x8ea8c8, small=True)
    rect(274, 152, 40, 52, 0x263854 if hn else 0x1c283c)
    draw_outline(274, 152, 40, 52, 0xffe058 if hn else 0x445c80, 1)
    shadow_text(">", 290, 165, 0xffe058 if hn else 0xc8daf0)
    text("NEXT", 286, 184, 0x8ea8c8, small=True)

    rect(52, 146, 216, 60, 0x0e1420)
    draw_outline(52, 146, 216, 60, 0xff5a66 if k["tried"] else 0x3a5274, 1)
    sdx = int(s.cycle_anim * 16.0)
    draw_ring(72 + sdx, 176, 14, 10, 0x9aa8bc)
    s1_draw_blade(116 + sdx, 176, k["notches"], km[0], km[1], km[2], 0x0e1420)
    s1_draw_head(k["shape"], 104 + sdx, 176, 15, km[0], km[1], km[2], 0x0e1420)
    for i in range(4):
        text(str(i + 1), 132 + sdx + i * 20, 195, 0x627c9e, small=True)
    text("KEY #" + str(s.sel + 1) + "/" + str(len(s.keys)) + "  " + k["shape"], 60, 150, 0xffe066, small=True)
    if k["tried"]:
        text("TRIED", 242, 150, 0xff5a66, small=True)

    n = len(s.keys)
    tw, gap = 26, 4
    sx = int((320 - (n * tw + (n - 1) * gap)) // 2)
    for i in range(n):
        ki = s.keys[i]
        tx = sx + i * (tw + gap)
        is_s = (i == s.sel)
        rect(tx, 212, tw, 22, 0x324c70 if is_s else (0x2a141c if ki["tried"] else 0x1a2434))
        draw_outline(tx, 212, tw, 22, 0xffe058 if is_s else (0xc83e4c if ki["tried"] else 0x3c506e), 2 if is_s else 1)
        rect(tx + 4, 216, 5, 5, ki["metal"][0])
        text(str(i + 1), tx + 13, 216, 0xffffff if is_s else 0xaec2dc, small=True)
        text("X" if ki["tried"] else ki["shape"][0], tx + 11, 225, 0xff4858 if ki["tried"] else 0x76d6ff, small=True)


# ============================================================================
# STAGE 2: ATTIC PATH (3D Top-Down / 2.5D Physics)
# ============================================================================

def s2_stair_y(z):
    if z >= -6.35:
        return 0.0
    if z <= -8.35:
        return 1.25
    return ((-6.35 - z) / 2.0) * 1.25


def s2_cam_basis(ct):
    cx, cy, cz, tx, ty, tz, fov = ct
    fx, fy, fz = tx - cx, ty - cy, tz - cz
    fl = math.sqrt(fx * fx + fy * fy + fz * fz)
    fx, fy, fz = (fx / fl, fy / fl, fz / fl) if fl > 1e-6 else (0.0, 0.0, -1.0)
    rx, ry, rz = -fz, 0.0, fx
    rl = math.sqrt(rx * rx + rz * rz)
    rx, rz = (rx / rl, rz / rl) if rl > 1e-6 else (1.0, 0.0)
    ux = ry * fz - rz * fy
    uy = rz * fx - rx * fz
    uz = rx * fy - ry * fx
    th = math.tan(math.radians(fov * 0.5))
    return (cx, cy, cz, fx, fy, fz, rx, ry, rz, ux, uy, uz, th)


def s2_project(basis, px, py, pz):
    cx, cy, cz, fx, fy, fz, rx, ry, rz, ux, uy, uz, th = basis
    dx, dy, dz = px - cx, py - cy, pz - cz
    z = dx * fx + dy * fy + dz * fz
    if z < 0.2:
        return None
    x = dx * rx + dy * ry + dz * rz
    y = dx * ux + dy * uy + dz * uz
    return (160.0 + (x / (z * th * ASPECT)) * 160.0, 120.0 - (y / (z * th)) * 120.0, z)


def s2_screen_floor(basis, mx, my, yp=0.55):
    cx, cy, cz, fx, fy, fz, rx, ry, rz, ux, uy, uz, th = basis
    nx = (mx - 160.0) / 160.0
    ny = (120.0 - my) / 120.0
    dx = fx + rx * (nx * th * ASPECT) + ux * (ny * th)
    dy = fy + ry * (nx * th * ASPECT) + uy * (ny * th)
    dz = fz + rz * (nx * th * ASPECT) + uz * (ny * th)
    if dy >= -1e-4:
        return None
    s = (yp - cy) / dy
    return (cx + dx * s, cz + dz * s)


def s2_resolve_aabb(x, z, r, x0, x1, z0, z1):
    clx = clamp(x, x0, x1)
    clz = clamp(z, z0, z1)
    dx, dz = x - clx, z - clz
    d2 = dx * dx + dz * dz
    if d2 >= r * r:
        return (x, z, False, False)
    if d2 > 1e-6:
        dist = math.sqrt(d2)
        push = r - dist
        nx, nz = dx / dist, dz / dist
        return (x + nx * push, z + nz * push, abs(nx) > 0.5, abs(nz) > 0.5)
    dl, dr, dt_, db = abs(x - x0), abs(x1 - x), abs(z - z0), abs(z1 - z)
    m = min(dl, dr, dt_, db)
    if m == dl:
        return (x0 - r, z, True, False)
    if m == dr:
        return (x1 + r, z, True, False)
    if m == dt_:
        return (x, z0 - r, False, True)
    return (x, z1 + r, False, True)


def s2_make_furn(kind, x, z, ry, col):
    f = Obj()
    f.kind = kind
    f.x, f.z = float(x), float(z)
    f.vx, f.vz = 0.0, 0.0
    f.ry, f.vry = float(ry), 0.0
    f.tx, f.tz = 0.0, 0.0
    f.vtx, f.vtz = 0.0, 0.0
    f.col = col
    if kind == "couch":
        f.rad, f.mass, f.bounce, f.drag = 1.25, 2.6, 0.35, 4.2
    elif kind == "table":
        f.rad, f.mass, f.bounce, f.drag = 0.98, 1.7, 0.42, 3.8
    elif kind == "armchair":
        f.rad, f.mass, f.bounce, f.drag = 0.85, 1.4, 0.45, 4.0
    elif kind == "lamp":
        f.rad, f.mass, f.bounce, f.drag = 0.46, 0.65, 0.62, 3.2
    elif kind == "ottoman":
        f.rad, f.mass, f.bounce, f.drag = 0.56, 0.72, 0.78, 2.6
    elif kind == "bookshelf":
        f.rad, f.mass, f.bounce, f.drag = 1.05, 2.3, 0.30, 4.5
    else:
        f.rad, f.mass, f.bounce, f.drag = 0.62, 0.85, 0.55, 3.4
    return f


def s2_init():
    s = Obj()
    g.s2 = s
    s.px, s.py, s.pz = 0.0, 0.0, 7.1
    s.pvx, s.pvz = 0.0, 0.0
    s.face = 0.0
    s.walk_t = 0.0
    s.shove_anim = 0.0
    s.shove_cd = 0.0
    s.grab_idx = -1
    s.hover_idx = -1
    s.last_wx, s.last_wz = 0.0, 0.0
    s.shoves = 0
    s.bump_cd = 0.0
    s.dust = []
    s.cam_x = 0.0
    s.cam_z = 4.6
    j = lambda a: rrange(-a, a)
    s.furn = [
        s2_make_furn("ottoman", -0.9 + j(0.3), 5.0 + j(0.2), rrange(0, 360), 0xe68838),
        s2_make_furn("table", 0.7 + j(0.3), 4.6 + j(0.2), rrange(-20, 20), 0x9c6438),
        s2_make_furn("lamp", -2.3 + j(0.3), 4.2 + j(0.2), 0.0, 0xffe484),
        s2_make_furn("couch", -0.3 + j(0.35), 2.7 + j(0.2), rrange(-12, 12), 0xb83c4c),
        s2_make_furn("armchair", 2.4 + j(0.3), 2.8 + j(0.2), rrange(-35, 35), 0xd8a63c),
        s2_make_furn("box", -2.6 + j(0.25), 2.2 + j(0.2), rrange(-25, 25), 0xc99c66),
        s2_make_furn("table", -0.2 + j(0.25), 0.55 + j(0.15), rrange(-18, 18), 0x8a542e),
        s2_make_furn("lamp", 1.35 + j(0.15), 0.45 + j(0.15), 0.0, 0xffd272),
        s2_make_furn("couch", 0.5 + j(0.35), -2.2 + j(0.2), rrange(-15, 15), 0x2f7d86),
        s2_make_furn("armchair", -2.1 + j(0.25), -2.5 + j(0.2), rrange(20, 55), 0x4c9654),
        s2_make_furn("ottoman", 2.6 + j(0.25), -3.2 + j(0.2), rrange(0, 360), 0xd4586a),
        s2_make_furn("box", -0.6 + j(0.3), -4.1 + j(0.2), rrange(-30, 30), 0xc2945e),
        s2_make_furn("bookshelf", 0.1 + j(0.35), -5.3 + j(0.12), rrange(-8, 8), 0x7a4a2a),
        s2_make_furn("lamp", -1.6 + j(0.2), -5.0 + j(0.2), 0.0, 0xfff0a0),
    ]


def s2_cam_tuple():
    s = g.s2
    shx = (rnd(2.0) - 1.0) * g.shake * 0.22 if g.shake > 0.01 else 0.0
    shy = (rnd(2.0) - 1.0) * g.shake * 0.16 if g.shake > 0.01 else 0.0
    return (s.cam_x + shx, 11.6 + shy, s.cam_z + 7.2, s.cam_x * 0.85, 0.35, s.cam_z - 0.8, 50.0)


def s2_add_dust(x, y, z, col=0xede2cf, count=4):
    for _ in range(count):
        ang = rnd(6.283)
        spd = 0.8 + rnd(2.2)
        g.s2.dust.append([x + rrange(-0.2, 0.2), y + 0.15, z + rrange(-0.2, 0.2), math.cos(ang) * spd, 1.0 + rnd(1.8), math.sin(ang) * spd, 0.0, 0.28 + rnd(0.2), col])


def s2_apply_shove(f, ix, iz, spin=120.0):
    im = 1.0 / max(0.5, f.mass)
    f.vx += ix * im
    f.vz += iz * im
    f.vry += spin * im * (1.0 if rnd(1.0) > 0.5 else -1.0)
    f.vtx += clamp(iz * 4.0 * im, -28.0, 28.0)
    f.vtz -= clamp(ix * 4.0 * im, -28.0, 28.0)


def s2_update(d):
    s = g.s2
    s.shove_anim = max(0.0, s.shove_anim - d)
    s.shove_cd = max(0.0, s.shove_cd - d)
    s.bump_cd = max(0.0, s.bump_cd - d)

    alive_d = []
    for pt in s.dust:
        pt[6] += d
        pt[0] += pt[3] * d
        pt[1] += pt[4] * d
        pt[2] += pt[5] * d
        pt[4] -= 4.5 * d
        if pt[6] < pt[7]:
            alive_d.append(pt)
    s.dust = alive_d

    # Player movement
    mx = (1.0 if (btn(1) or key("d") or key("right")) else 0.0) - (1.0 if (btn(0) or key("a") or key("left")) else 0.0)
    mz = (1.0 if (btn(3) or key("s") or key("down")) else 0.0) - (1.0 if (btn(2) or key("w") or key("up")) else 0.0)
    ml = math.sqrt(mx * mx + mz * mz)
    if ml > 0.01:
        mx /= ml
        mz /= ml
        s.face = math.degrees(math.atan2(mx, -mz))
        s.walk_t += d * 11.0
    s.pvx = lerp(s.pvx, mx * 5.5, min(1.0, d * 14.0))
    s.pvz = lerp(s.pvz, mz * 5.5, min(1.0, d * 14.0))
    s.px += s.pvx * d
    s.pz += s.pvz * d

    pr = 0.42
    s.px = clamp(s.px, S2_ROOM_X0 + pr, S2_ROOM_X1 - pr)
    s.pz = clamp(s.pz, S2_ROOM_Z0 + pr, S2_ROOM_Z1 - pr)
    for x0, x1, z0, z1 in S2_WALLS:
        s.px, s.pz, _, _ = s2_resolve_aabb(s.px, s.pz, pr, x0, x1, z0, z1)
    s.py = s2_stair_y(s.pz)

    # Mouse hover / drag furniture
    basis = s2_cam_basis(s2_cam_tuple())
    wpt = s2_screen_floor(basis, mouse_x(), mouse_y(), 0.55)
    s.hover_idx = -1
    if wpt is not None:
        best_d = 1e9
        for i, f in enumerate(s.furn):
            dist = math.sqrt((wpt[0] - f.x) ** 2 + (wpt[1] - f.z) ** 2)
            if dist <= f.rad + 0.55 and dist < best_d:
                best_d = dist
                s.hover_idx = i

    if mouse_btnp(0) and s.hover_idx >= 0 and wpt is not None:
        s.grab_idx = s.hover_idx
        s.last_wx, s.last_wz = wpt[0], wpt[1]
        sfx("grab", 0.72)
        f = s.furn[s.grab_idx]
        dx, dz = f.x - s.px, f.z - s.pz
        dl = max(0.1, math.sqrt(dx * dx + dz * dz))
        s2_apply_shove(f, (dx / dl) * 5.5, (dz / dl) * 5.5, 90.0)
        s.shoves += 1

    if s.grab_idx >= 0:
        if mouse_btn(0) and wpt is not None:
            f = s.furn[s.grab_idx]
            wx = clamp(wpt[0], S2_ROOM_X0 + f.rad, S2_ROOM_X1 - f.rad)
            wz = clamp(wpt[1], -5.9, S2_ROOM_Z1 - f.rad)
            pull = 28.0 / max(0.7, f.mass * 0.65)
            f.vx += (wx - f.x) * pull * d
            f.vz += (wz - f.z) * pull * d
            mvx = (wx - s.last_wx) / max(0.008, d)
            mvz = (wz - s.last_wz) / max(0.008, d)
            f.vry += clamp(mvx * 2.2 - mvz * 1.4, -220.0, 220.0) * d * 2.5
            s.last_wx, s.last_wz = wx, wz
        else:
            s.grab_idx = -1

    # Space shove
    if (btnp(4) or keyp("space") or keyp("e")) and s.shove_cd <= 0.0:
        fx = math.sin(math.radians(s.face))
        fz = -math.cos(math.radians(s.face))
        hit_any = False
        for f in s.furn:
            dx, dz = f.x - s.px, f.z - s.pz
            dist = math.sqrt(dx * dx + dz * dz)
            if dist < f.rad + 1.85:
                nx, nz = (dx / dist, dz / dist) if dist > 0.01 else (fx, fz)
                px_d = nx * 0.65 + fx * 0.35
                pz_d = nz * 0.65 + fz * 0.35
                pl = max(0.01, math.sqrt(px_d * px_d + pz_d * pz_d))
                s2_apply_shove(f, (px_d / pl) * 19.5, (pz_d / pl) * 19.5, 210.0)
                s2_add_dust(f.x, 0.2, f.z, 0xf2e8d4, 4)
                hit_any = True
        s.shove_anim = 0.24
        s.shove_cd = 0.20
        if hit_any:
            s.shoves += 1
            g.shake = max(g.shake, 0.26)
            sfx("shove", 0.85)
        else:
            sfx("grab", 0.35)

    # Integrate furniture
    for f in s.furn:
        f.x += f.vx * d
        f.z += f.vz * d
        f.ry = (f.ry + f.vry * d) % 360.0
        damp = max(0.0, 1.0 - f.drag * d)
        f.vx *= damp
        f.vz *= damp
        f.vry *= max(0.0, 1.0 - 3.6 * d)
        ks = 26.0 if f.kind == "lamp" else 38.0
        f.vtx += (-f.tx * ks - f.vtx * 4.5) * d
        f.vtz += (-f.tz * ks - f.vtz * 4.5) * d
        f.tx = clamp(f.tx + f.vtx * d, -28.0, 28.0)
        f.tz = clamp(f.tz + f.vtz * d, -28.0, 28.0)

        hw = False
        if f.x < S2_ROOM_X0 + f.rad:
            f.x, f.vx, hw = S2_ROOM_X0 + f.rad, abs(f.vx) * f.bounce, True
        elif f.x > S2_ROOM_X1 - f.rad:
            f.x, f.vx, hw = S2_ROOM_X1 - f.rad, -abs(f.vx) * f.bounce, True
        if f.z > S2_ROOM_Z1 - f.rad:
            f.z, f.vz, hw = S2_ROOM_Z1 - f.rad, -abs(f.vz) * f.bounce, True
        elif f.z < -6.15 + f.rad * 0.45:
            f.z, f.vz, hw = -6.15 + f.rad * 0.45, abs(f.vz) * f.bounce, True
        for x0, x1, z0, z1 in S2_WALLS:
            nx, nz, hx, hz = s2_resolve_aabb(f.x, f.z, f.rad, x0, x1, z0, z1)
            if hx:
                f.x, f.vx, hw = nx, -f.vx * f.bounce, True
            if hz:
                f.z, f.vz, hw = nz, -f.vz * f.bounce, True
        if hw and s.bump_cd <= 0.0 and (abs(f.vx) + abs(f.vz)) > 1.8:
            sfx("bump", 0.5)
            s.bump_cd = 0.09

    # Furniture-furniture collisions
    nf = len(s.furn)
    for _p in range(2):
        for i in range(nf):
            a = s.furn[i]
            for j in range(i + 1, nf):
                b = s.furn[j]
                dx, dz = b.x - a.x, b.z - a.z
                md = a.rad + b.rad
                d2 = dx * dx + dz * dz
                if d2 < md * md:
                    dist = math.sqrt(d2) if d2 > 1e-6 else 0.01
                    nx, nz = dx / dist, dz / dist
                    ov = md - dist
                    ia, ib = 1.0 / a.mass, 1.0 / b.mass
                    tot = ia + ib
                    a.x -= nx * ov * (ia / tot)
                    a.z -= nz * ov * (ia / tot)
                    b.x += nx * ov * (ib / tot)
                    b.z += nz * ov * (ib / tot)
                    vn = (b.vx - a.vx) * nx + (b.vz - a.vz) * nz
                    if vn < 0.0:
                        imp = -(1.15 + min(a.bounce, b.bounce)) * vn / tot
                        a.vx -= imp * ia * nx
                        a.vz -= imp * ia * nz
                        b.vx += imp * ib * nx
                        b.vz += imp * ib * nz
                        if abs(vn) > 2.4 and s.bump_cd <= 0.0:
                            sfx("bump", 0.6)
                            s.bump_cd = 0.08

    # Player-furniture push
    for f in s.furn:
        dx, dz = f.x - s.px, f.z - s.pz
        md = pr + f.rad
        d2 = dx * dx + dz * dz
        if d2 < md * md:
            dist = math.sqrt(d2) if d2 > 1e-6 else 0.01
            nx, nz = dx / dist, dz / dist
            ov = md - dist
            fs = clamp(0.65 / f.mass, 0.14, 0.62)
            s.px -= nx * ov * (1.0 - fs)
            s.pz -= nz * ov * (1.0 - fs)
            f.x += nx * ov * fs
            f.z += nz * ov * fs
            pv = 4.2 / f.mass
            f.vx += nx * pv * d * 12.0
            f.vz += nz * pv * d * 12.0

    s.px = clamp(s.px, S2_ROOM_X0 + pr, S2_ROOM_X1 - pr)
    s.pz = clamp(s.pz, S2_ROOM_Z0 + pr, S2_ROOM_Z1 - pr)
    for x0, x1, z0, z1 in S2_WALLS:
        s.px, s.pz, _, _ = s2_resolve_aabb(s.px, s.pz, pr, x0, x1, z0, z1)
    s.py = s2_stair_y(s.pz)

    s.cam_x = lerp(s.cam_x, clamp(s.px * 0.42, -2.4, 2.4), min(1.0, d * 6.0))
    s.cam_z = lerp(s.cam_z, clamp(s.pz - 0.8, -7.2, 4.8), min(1.0, d * 6.0))

    if s.pz <= -8.75 and abs(s.px) <= 1.55:
        complete_stage()


def s2_draw():
    s = g.s2
    ct = s2_cam_tuple()
    cam(ct[0], ct[1], ct[2], ct[3], ct[4], ct[5], ct[6])
    cls(0x1b2232)
    fog(0x1b2232, 18.0, 42.0)
    light(-0.35, -1.0, -0.45, 0.54)

    plane(0.0, 0.0, 1.0, 12.2, 15.2, 0xb88450, tex=False)
    for fx in (-4.8, -3.2, -1.6, 0.0, 1.6, 3.2, 4.8):
        cube(fx, 0.01, 1.0, 0.05, 0.02, 14.8, 0x9c6c3c)
    cube(0.0, 0.03, 3.8, 6.4, 0.04, 4.4, 0x7e303c)
    cube(0.0, 0.04, 3.8, 5.4, 0.04, 3.4, 0xd4a45a)
    cube(0.0, 0.03, -3.2, 4.2, 0.04, 4.6, 0x2c566e)

    cube(-6.0, 1.2, -1.0, 0.4, 2.4, 19.6, 0xdccbb4)
    cube(6.0, 1.2, -1.0, 0.4, 2.4, 19.6, 0xdccbb4)
    cube(0.0, 1.5, -10.55, 12.4, 3.0, 0.4, 0xcab89e)
    cube(0.0, 0.45, 8.45, 12.4, 0.9, 0.4, 0xba9f82)
    cube(-4.08, 1.15, 0.0, 3.85, 2.3, 0.65, 0xd2be9e)
    cube(4.08, 1.15, 0.0, 3.85, 2.3, 0.65, 0xd2be9e)
    cube(-4.15, 1.35, -8.45, 3.8, 2.7, 4.2, 0xcab596)
    cube(4.15, 1.35, -8.45, 3.8, 2.7, 4.2, 0xcab596)

    for st in range(5):
        sz = -6.55 - st * 0.40
        sh = 0.25 * (st + 1)
        cube(0.0, sh * 0.5, sz, 4.4, sh, 0.42, 0xa87442 if (st % 2 == 0) else 0x9c6838)
    cube(0.0, 0.625, -9.4, 4.4, 1.25, 2.2, 0xb88652)

    glow = 0xffe878 if math.sin(t() * 5.0) > 0.0 else 0xffcc42
    cube(0.0, 1.28, -9.45, 2.4, 0.06, 1.6, glow)
    cube(0.0, 3.65, -9.75, 2.3, 0.16, 1.4, 0x6b4222)
    cube(-0.55, 2.45, -9.55, 0.12, 2.6, 0.14, 0xc9924c, rx=-14)
    cube(0.55, 2.45, -9.55, 0.12, 2.6, 0.14, 0xc9924c, rx=-14)
    for ri in range(6):
        cube(0.0, 1.45 + ri * 0.38, -9.28 - ri * 0.095, 1.05, 0.09, 0.12, 0xe8b86a)

    for i, f in enumerate(s.furn):
        is_hi = (g.state == "play") and (i == s.grab_idx or (s.grab_idx < 0 and i == s.hover_idx))
        if is_hi:
            cyl(f.x, 0.04, f.z, f.rad + 0.14, 0.04, 0xffe058)
        rry = math.radians(f.ry)
        cry, sry = math.cos(rry), math.sin(rry)
        if f.kind == "couch":
            cube(f.x, 0.34, f.z, 2.3, 0.44, 1.05, f.col, rx=f.tx, ry=f.ry, rz=f.tz)
            cube(f.x - 0.36 * sry, 0.72, f.z - 0.36 * cry, 2.3, 0.62, 0.32, f.col, rx=f.tx, ry=f.ry, rz=f.tz)
        elif f.kind == "table":
            cube(f.x, 0.66, f.z, 1.75, 0.14, 1.15, f.col, rx=f.tx, ry=f.ry, rz=f.tz)
            for lx in (-0.72, 0.72):
                for lz in (-0.44, 0.44):
                    cube(f.x + lx * cry + lz * sry, 0.32, f.z - lx * sry + lz * cry, 0.14, 0.64, 0.14, 0x6a3e20, ry=f.ry)
        elif f.kind == "armchair":
            cube(f.x, 0.36, f.z, 1.35, 0.44, 1.18, f.col, rx=f.tx, ry=f.ry, rz=f.tz)
            cube(f.x - 0.42 * sry, 0.76, f.z - 0.42 * cry, 1.35, 0.66, 0.32, f.col, rx=f.tx, ry=f.ry, rz=f.tz)
        elif f.kind == "lamp":
            cyl(f.x, 0.0, f.z, 0.36, 0.10, 0x7c5a28)
            lx = math.sin(math.radians(f.tz)) * 0.9
            lz = math.sin(math.radians(f.tx)) * 0.9
            cube(f.x - lx * 0.45, 0.92, f.z + lz * 0.45, 0.10, 1.65, 0.10, 0xd8b24c, rx=f.tx, ry=f.ry, rz=f.tz)
            cube(f.x - lx * 0.95, 1.72, f.z + lz * 0.95, 0.68, 0.52, 0.68, f.col, rx=f.tx, ry=f.ry, rz=f.tz)
        elif f.kind == "ottoman":
            cyl(f.x, 0.06, f.z, 0.52, 0.44, f.col)
            cyl(f.x, 0.48, f.z, 0.48, 0.12, 0xffe4b8)
        elif f.kind == "bookshelf":
            cube(f.x, 0.95, f.z, 1.85, 1.85, 0.65, f.col, rx=f.tx, ry=f.ry, rz=f.tz)
            for sy, bc in ((0.45, 0xe84c4c), (0.95, 0x4ca8e8), (1.45, 0x62d26e)):
                cube(f.x + 0.28 * sry, sy, f.z + 0.28 * cry, 1.52, 0.28, 0.16, bc, rx=f.tx, ry=f.ry, rz=f.tz)
        else:
            cube(f.x, 0.48, f.z, 1.0, 0.95, 1.0, f.col, rx=f.tx, ry=f.ry, rz=f.tz)

    # Player
    bob = abs(math.sin(s.walk_t)) * 0.10 if (abs(s.pvx) + abs(s.pvz)) > 0.3 else 0.0
    rad = math.radians(s.face)
    fx, fz, rx, rz = math.sin(rad), -math.cos(rad), math.cos(rad), math.sin(rad)
    cyl(s.px, s.py + 0.03, s.pz, 0.38, 0.03, 0x3b2a1c)
    cube(s.px, s.py + 0.80 + bob, s.pz, 0.52, 0.62, 0.32, 0x3898e8, ry=s.face)
    sphere(s.px, s.py + 1.32 + bob, s.pz, 0.26, 0xffd2a8)
    cube(s.px - fx * 0.05, s.py + 1.48 + bob, s.pz - fz * 0.05, 0.44, 0.18, 0.42, 0x5c381c, ry=s.face)
    reach = 0.45 if s.shove_anim > 0.0 else 0.16
    for sd in (-0.34, 0.34):
        cube(s.px + rx * sd + fx * reach, s.py + 0.86 + bob, s.pz + rz * sd + fz * reach, 0.16, 0.18, 0.40 if s.shove_anim > 0.0 else 0.26, 0xffd2a8, ry=s.face)

    for pt in s.dust:
        sc = max(0.05, 0.22 * (1.0 - pt[6] / pt[7]))
        cube(pt[0], pt[1], pt[2], sc, sc, sc, pt[8])

    # 2D tether & beacon overlay
    basis = s2_cam_basis(ct)
    if g.state == "play" and s.grab_idx >= 0:
        f = s.furn[s.grab_idx]
        p = s2_project(basis, f.x, 0.6, f.z)
        if p is not None:
            mx, my = int(mouse_x()), int(mouse_y())
            for i in range(9):
                u = i / 8.0
                rect(int(p[0] + (mx - p[0]) * u) - 1, int(p[1] + (my - p[1]) * u) - 1, 3, 3, 0xffe058)
    if g.state == "play":
        ap = s2_project(basis, 0.0, 2.8, -9.5)
        if ap is not None and ap[1] > 24:
            shadow_text("ATTIC!", clamp(int(ap[0]), 28, 292) - 20, clamp(int(ap[1]) - 10, 24, 210), 0xffe058, small=True)
        else:
            rect(112, 23, 96, 11, 0xb8101828)
            center_text("^ ATTIC LADDER ^", 26, 0xffe058, small=True)
        rect(0, 226, 320, 14, 0xa80b101c)
        center_text("WASD:RUN   SPACE:SHOVE   CLICK+DRAG:FLING FURNITURE", 230, 0xc8daf0, small=True)


# ============================================================================
# STAGE 3: HANG THE PAINTING
# ============================================================================

def s3_init():
    s = Obj()
    g.s3 = s
    s.phase = "hammer"
    s.nail_depth = 0.0
    s.nail_bend = 0.0
    s.meter_pos = -0.85
    s.meter_dir = 1.0
    s.meter_spd = 1.95
    s.hammer_anim = 0.0
    s.hammer_cd = 0.0
    s.hang_t = 0.0
    s.art_idx = rint(3)
    s.angle = (15.0 + rnd(7.0)) * (1.0 if rnd(1.0) > 0.5 else -1.0)
    s.ang_vel = 0.0
    s.hold_t = 0.0
    s.next_tick = 0.4
    s.is_level = False
    s.prev_mx = mouse_x()


def s3_strike():
    s = g.s3
    if s.hammer_cd > 0.0:
        return
    s.hammer_anim = 0.24
    s.hammer_cd = 0.22
    err = abs(s.meter_pos)
    sign = 1.0 if s.meter_pos >= 0.0 else -1.0
    if err <= 0.16:
        s.nail_depth = min(100.0, s.nail_depth + 35.0)
        s.nail_bend *= 0.65
        g.shake = 0.16
        g.flash_col = 0x62f29c
        g.flash_t = 0.14
        sfx("hammer_ok", 0.9)
        add_sparks(S3_PIVOT_X, S3_PIVOT_Y, 0xffe45c, 12)
        add_popup("CLEAN HIT!", S3_PIVOT_X, S3_PIVOT_Y - 18, 0x62f29c, 0.8)
    elif err <= 0.38:
        s.nail_depth = min(100.0, s.nail_depth + 24.0)
        s.nail_bend = clamp(s.nail_bend + sign * 3.5, -22.0, 22.0)
        g.shake = 0.22
        sfx("hammer_ok", 0.65)
        add_sparks(S3_PIVOT_X, S3_PIVOT_Y, 0xfff0b0, 8)
        add_popup("OKAY!", S3_PIVOT_X, S3_PIVOT_Y - 18, 0xffe058, 0.75)
    else:
        s.nail_depth = min(100.0, s.nail_depth + 13.0)
        s.nail_bend = clamp(s.nail_bend + sign * 9.5, -22.0, 22.0)
        g.shake = 0.40
        g.flash_col = 0xff5a66
        g.flash_t = 0.20
        sfx("hammer_bad", 0.9)
        add_sparks(S3_PIVOT_X, S3_PIVOT_Y, 0xe8e2d8, 10)
        add_popup("BENT NAIL!", S3_PIVOT_X, S3_PIVOT_Y - 18, 0xff5a66, 0.85)
    s.meter_spd = min(2.9, s.meter_spd + 0.18)
    if s.nail_depth >= 100.0:
        s.phase = "hang"
        s.hang_t = 0.0
        sfx("hang", 0.85)
        add_popup("HANGING FRAME!", S3_PIVOT_X, S3_PIVOT_Y - 26, 0x46c8ff, 0.8)


def s3_update(d):
    s = g.s3
    s.hammer_anim = max(0.0, s.hammer_anim - d)
    s.hammer_cd = max(0.0, s.hammer_cd - d)

    if s.phase == "hammer":
        s.meter_pos += s.meter_dir * s.meter_spd * d
        if s.meter_pos >= 1.0:
            s.meter_pos, s.meter_dir = 1.0, -1.0
        elif s.meter_pos <= -1.0:
            s.meter_pos, s.meter_dir = -1.0, 1.0
        if btnp(4) or keyp("space") or keyp("enter") or mouse_btnp(0):
            s3_strike()
    elif s.phase == "hang":
        s.hang_t += d
        if s.hang_t >= 0.44:
            s.phase = "balance"
            s.prev_mx = mouse_x()
            s.ang_vel = s.nail_bend * 1.1
    else:
        torque = 0.0
        if btn(0) or key("a") or key("left"):
            torque -= 78.0
        if btn(1) or key("d") or key("right"):
            torque += 78.0
        mx = mouse_x()
        mdx = mx - s.prev_mx
        s.prev_mx = mx
        if mouse_btn(0):
            if abs(mdx) > 0.15:
                torque += clamp(mdx * 38.0, -145.0, 145.0)
            elif mx < S3_PIVOT_X - 10.0:
                torque -= 52.0
            elif mx > S3_PIVOT_X + 10.0:
                torque += 52.0
        elif abs(mdx) > 0.4:
            torque += clamp(mdx * 18.0, -70.0, 70.0)

        bias = s.nail_bend * 1.15
        sway = math.sin(g.stage_time * 2.35) * 4.5 + math.sin(g.stage_time * 4.1) * 2.2
        slip = clamp(s.angle * 0.42, -9.0, 9.0)
        s.ang_vel += (torque + bias + sway + slip) * d
        s.ang_vel *= max(0.0, 1.0 - 2.9 * d)
        s.ang_vel = clamp(s.ang_vel, -75.0, 75.0)
        s.angle += s.ang_vel * d
        if s.angle < -30.0:
            s.angle, s.ang_vel = -30.0, abs(s.ang_vel) * 0.35
        elif s.angle > 30.0:
            s.angle, s.ang_vel = 30.0, -abs(s.ang_vel) * 0.35

        if abs(s.angle) <= S3_LEVEL_TOL and abs(s.ang_vel) <= S3_SPEED_TOL:
            s.is_level = True
            s.hold_t += d
            if s.hold_t >= s.next_tick and s.hold_t < S3_HOLD_TARGET:
                s.next_tick += 0.4
                sfx("tick", 0.55)
            if s.hold_t >= S3_HOLD_TARGET:
                complete_stage()
        else:
            s.is_level = False
            s.hold_t = max(0.0, s.hold_t - d * 0.72)
            s.next_tick = max(0.4, math.floor(s.hold_t / 0.4) * 0.4 + 0.4)


def s3_draw(ox, oy):
    s = g.s3
    cls(0xd8cfb8)
    for sx in range(0, 320, 20):
        rect(sx + ox, 20 + oy, 20, 184, 0xe2dac6 if ((sx // 20) % 2 == 0) else 0xd4cab0)
    rect(ox, 20 + oy, 320, 6, 0xf2ece0)
    rect(ox, 204 + oy, 320, 4, 0x8a5e36)
    rect(ox, 208 + oy, 320, 32, 0x6b4524)

    if s.phase == "hammer":
        px, py = int(S3_PIVOT_X) + ox, int(S3_PIVOT_Y) + oy
        rect(px - 10, py, 21, 1, 0x8e8470)
        rect(px, py - 10, 1, 21, 0x8e8470)
        so = (1.0 - s.nail_depth / 100.0) * 18.0
        bdx = math.sin(math.radians(s.nail_bend)) * (8.0 + so * 0.7)
        hx, hy = int(px + bdx), int(py + so * 0.55)
        draw_line(px, py, hx, hy, 0x7c8696, 4)
        draw_circle(hx, hy, 7, 0x48505e)
        draw_circle(hx, hy, 5, 0xaab6c8)

        if s.hammer_anim > 0.0:
            u = 1.0 - (s.hammer_anim / 0.24)
            ang = -0.95 + u * 1.15 if u < 0.45 else 0.20 - (u - 0.45) * 1.1
        else:
            ang = -0.78 + math.sin(t() * 3.5) * 0.06
        ca, sa = math.cos(ang), math.sin(ang)
        draw_rot_rect(hx + 42, hy + 38, -6, -42, 6, 12, ca, sa, 0x8a5428, 2)
        draw_rot_rect(hx + 42, hy + 38, -26, -50, 18, -36, ca, sa, 0x4c5666, 2)
        draw_rot_rect(hx + 42, hy + 38, -24, -48, 14, -40, ca, sa, 0x8e9cb0, 2)

        # Drywall depth widget
        wx, wy = 242, 34
        rect(wx, wy, 70, 96, 0x132032)
        draw_outline(wx, wy, 70, 96, 0x46c8ff, 1)
        text("SIDE VIEW", wx + 17, wy + 5, 0x9ec8e8, small=True)
        rect(wx + 8, wy + 18, 22, 64, 0xc8beaa)
        tx = wx + 32 - int((s.nail_depth / 100.0) * 22.0)
        bdy = int(math.sin(math.radians(s.nail_bend)) * 12.0)
        draw_line(tx, wy + 50, tx + 26, wy + 50 + bdy, 0xc8d4e4, 3)
        ps = str(int(s.nail_depth)) + "% IN"
        text(ps, wx + int(35 - len(ps) * 2), wy + 86, 0xffe058, small=True)

        # Strike timing bar
        bx, by, bw, bh = 48, 162, 224, 24
        rect(bx - 4, by - 16, bw + 8, bh + 28, 0xcc0d1422)
        draw_outline(bx - 4, by - 16, bw + 8, bh + 28, 0x3b5476, 1)
        center_text("STRIKE WHEN IN GREEN!", by - 12, 0xffe058, small=True)
        rect(bx, by, bw, bh, 0xc83e4c)
        yw = int(bw * 0.38)
        rect(bx + bw // 2 - yw, by, yw * 2, bh, 0xe8b838)
        gw = int(bw * 0.16)
        rect(bx + bw // 2 - gw, by, gw * 2, bh, 0x42d87c)
        rect(bx + bw // 2, by - 2, 2, bh + 4, 0xffffff)
        cx = int(bx + (s.meter_pos + 1.0) * 0.5 * bw)
        rect(cx - 3, by - 3, 6, bh + 6, 0x0a0d14)
        rect(cx - 2, by - 2, 4, bh + 4, 0xffffff)
        center_text("CLICK OR SPACE TO HAMMER!", by + bh + 4, 0xc8daf0, small=True)
    else:
        drop_y = 0.0
        if s.phase == "hang":
            u = clamp(s.hang_t / 0.44, 0.0, 1.0)
            drop_y = -60.0 * (1.0 - u) * (1.0 - u)
        px, py = S3_PIVOT_X + ox, S3_PIVOT_Y + oy + drop_y
        rad = math.radians(s.angle)
        ca, sa = math.cos(rad), math.sin(rad)
        tl = rot_pt(px, py, -40, 14, ca, sa)
        tr = rot_pt(px, py, 40, 14, ca, sa)
        draw_line(px, py, tl[0], tl[1], 0x524c44, 1)
        draw_line(px, py, tr[0], tr[1], 0x524c44, 1)
        if s.phase == "balance" and s.is_level:
            draw_rot_rect(px, py, -59, 11, 59, 97, ca, sa, 0x62f29c, 2)
        draw_rot_rect(px, py, -56, 14, 56, 94, ca, sa, 0x9c6e22, 2)
        draw_rot_rect(px, py, -52, 18, 52, 90, ca, sa, 0xe8b842, 2)
        draw_rot_rect(px, py, -45, 25, 45, 83, ca, sa, 0xf6f0e2, 2)
        if s.art_idx == 0:
            draw_rot_rect(px, py, -40, 29, 40, 61, ca, sa, 0x74c6f2, 2)
            draw_rot_rect(px, py, -40, 58, 40, 79, ca, sa, 0x4eb856, 2)
            draw_rot_rect(px, py, -16, 46, 12, 68, ca, sa, 0xd84646, 2)
            draw_rot_rect(px, py, -20, 39, 16, 47, ca, sa, 0x6e3a20, 2)
        elif s.art_idx == 1:
            draw_rot_rect(px, py, -40, 29, 40, 58, ca, sa, 0xff9e64, 2)
            draw_rot_rect(px, py, -40, 58, 40, 79, ca, sa, 0x2674b8, 2)
            draw_rot_rect(px, py, -18, 56, 20, 65, ca, sa, 0x7c4624, 2)
            draw_rot_rect(px, py, 2, 36, 18, 54, ca, sa, 0xffffff, 2)
        else:
            draw_rot_rect(px, py, -40, 29, 40, 79, ca, sa, 0x3b5878, 2)
            draw_rot_rect(px, py, -18, 42, 18, 72, ca, sa, 0xe88a38, 2)
            draw_rot_rect(px, py, -11, 51, -5, 57, ca, sa, 0x62f29c, 2)
            draw_rot_rect(px, py, 5, 51, 11, 57, ca, sa, 0x62f29c, 2)
        draw_circle(int(px), int(py), 4, 0x525c6c)

        if s.phase == "balance":
            lx, ly, lw, lh = 76, 30, 168, 22
            rect(lx, ly, lw, lh, 0xc89a1e)
            rect(lx + 2, ly + 2, lw - 4, lh - 4, 0xf2c836)
            vx, vy, vw, vh = lx + 30, ly + 4, lw - 60, lh - 8
            rect(vx, vy, vw, vh, 0x1c3424)
            gw = max(14, int((S3_LEVEL_TOL / 26.0) * vw))
            rect(vx + vw // 2 - gw, vy + 1, gw * 2, vh - 2, 0x266e3c)
            bx = int(vx + vw * 0.5 + clamp(s.angle / 26.0, -0.92, 0.92) * (vw * 0.44))
            rect(bx - 7, vy + 2, 14, vh - 4, 0x86ffa8 if s.is_level else 0xd6ff78)
            rect(vx + vw // 2, vy - 1, 1, vh + 2, 0xffffff)
            rect(250, 33, 62, 16, 0xcc0d1422)
            text(fmt_deg(s.angle) + " DEG", 255, 38, 0x62f29c if s.is_level else 0xffe058, small=True)

            hx, hy, hw, hh = 56, 192, 208, 16
            rect(hx - 6, hy - 14, hw + 12, hh + 30, 0xd40d1422)
            draw_outline(hx - 6, hy - 14, hw + 12, hh + 30, 0x62f29c if s.is_level else 0x3b5476, 1)
            hdr = "HOLDING LEVEL! " + fmt_time(s.hold_t) + " / 2.0s" if s.is_level else "BALANCE INTO GREEN FOR 2.0s"
            center_text(hdr, hy - 10, 0x62f29c if s.is_level else 0xffe058, small=True)
            rect(hx, hy, hw, hh, 0x162234)
            fw = int(hw * clamp(s.hold_t / S3_HOLD_TARGET, 0.0, 1.0))
            if fw > 0:
                rect(hx, hy, fw, hh, 0x42e082 if s.is_level else 0x3a9862)
            center_text("A/D, ARROWS, OR DRAG MOUSE TO TILT", hy + hh + 5, 0xc8daf0, small=True)


# ============================================================================
# STAGE 4: SHINGLES
# ============================================================================

def s4_slot_rect(idx):
    r = idx // S4_COLS
    c = idx % S4_COLS
    return (S4_X0 + c * (S4_SW + S4_GX), S4_Y0 + r * (S4_SH + S4_GY), S4_SW, S4_SH)


def s4_init():
    s = Obj()
    g.s4 = s
    s.view = "roof"
    s.zoom_idx = -1
    s.zoom_anim = 0.0
    s.cursor_idx = 0
    s.misclicks = 0
    s.hammer_t = 0.0
    s.hammer_x = 160
    s.hammer_y = 90
    s.slots = []
    for i in range(S4_TOTAL):
        s.slots.append({
            "laid": False,
            "nl": False,
            "nr": False,
            "pop": 0.0,
            "pal": S4_PALS[(i * 2 + (i // S4_COLS)) % len(S4_PALS)],
            "bents": [],
        })


def s4_count_done():
    done = 0
    for sl in g.s4.slots:
        if sl["laid"] and sl["nl"] and sl["nr"]:
            done += 1
    return done


def s4_lay(idx):
    sl = g.s4.slots[idx]
    sl["laid"] = True
    sl["pop"] = 1.0
    x, y, w, h = s4_slot_rect(idx)
    sfx("lay", 0.78)
    add_sparks(x + w * 0.5, y + h * 0.5, 0xd8b08a, 7)


def s4_drive(side):
    s = g.s4
    sl = s.slots[s.zoom_idx]
    nx, ny = S4_NAIL_L if side == "l" else S4_NAIL_R
    s.hammer_t = 0.22
    s.hammer_x, s.hammer_y = nx, ny
    if side == "l":
        sl["nl"] = True
    else:
        sl["nr"] = True
    g.shake = 0.14
    g.flash_col = 0x62f29c
    g.flash_t = 0.10
    sfx("nail", 0.88)
    add_sparks(nx, ny, 0xffe45c, 10)
    add_popup("NAILED!", nx, ny - 14, 0x62f29c, 0.7)
    if sl["nl"] and sl["nr"]:
        if s4_count_done() >= S4_TOTAL:
            complete_stage()
        else:
            sfx("secured", 0.8)
            add_popup("SECURED!", 160, 44, 0x62f29c, 0.85)


def s4_bent(mx, my):
    s = g.s4
    sl = s.slots[s.zoom_idx]
    s.misclicks += 1
    g.total_time += 1.0
    g.stage_time += 1.0
    g.penalties += 1.0
    s.hammer_t = 0.24
    s.hammer_x, s.hammer_y = int(mx), int(my)
    g.shake = 0.34
    g.flash_col = 0xff5a66
    g.flash_t = 0.18
    if len(sl["bents"]) < 10:
        sl["bents"].append((int(clamp(mx, S4_ZM_X + 8, S4_ZM_X + S4_ZM_W - 8)), int(clamp(my, S4_ZM_Y + 8, S4_ZM_Y + S4_ZM_H - 8))))
    sfx("bent", 0.82)
    add_sparks(mx, my, 0xff5a66, 8)
    add_popup("BENT NAIL! +1.0s", mx, my - 12, 0xff5a66, 0.85)


def s4_update(d):
    s = g.s4
    s.hammer_t = max(0.0, s.hammer_t - d)
    if s.zoom_anim > 0.0:
        s.zoom_anim = max(0.0, s.zoom_anim - d * 8.0)
    for sl in s.slots:
        if sl["pop"] > 0.0:
            sl["pop"] = max(0.0, sl["pop"] - d * 6.0)

    mx, my = mouse_x(), mouse_y()
    if s.view == "roof":
        r, c = s.cursor_idx // S4_COLS, s.cursor_idx % S4_COLS
        if btnp(0) or keyp("left") or keyp("a"):
            s.cursor_idx = r * S4_COLS + (c - 1) % S4_COLS
        elif btnp(1) or keyp("right") or keyp("d"):
            s.cursor_idx = r * S4_COLS + (c + 1) % S4_COLS
        elif btnp(2) or keyp("up") or keyp("w"):
            s.cursor_idx = ((r - 1) % S4_ROWS) * S4_COLS + c
        elif btnp(3) or keyp("down") or keyp("s"):
            s.cursor_idx = ((r + 1) % S4_ROWS) * S4_COLS + c
        if btnp(4) or keyp("space") or keyp("enter"):
            sl = s.slots[s.cursor_idx]
            if not sl["laid"]:
                s4_lay(s.cursor_idx)
            else:
                s.view = "zoom"
                s.zoom_idx = s.cursor_idx
                s.zoom_anim = 1.0
                sfx("zoom", 0.65)
            return
        if mouse_btnp(0):
            for i in range(S4_TOTAL):
                x, y, w, h = s4_slot_rect(i)
                if pt_in(mx, my, x, y, w, h):
                    s.cursor_idx = i
                    if not s.slots[i]["laid"]:
                        s4_lay(i)
                    else:
                        s.view = "zoom"
                        s.zoom_idx = i
                        s.zoom_anim = 1.0
                        sfx("zoom", 0.65)
                    return
    else:
        sl = s.slots[s.zoom_idx]
        if keyp("escape") or keyp("space") or btnp(4) or btnp(5) or mouse_btnp(1):
            s.view = "roof"
            s.zoom_idx = -1
            sfx("zoom", 0.55)
            return
        if keyp("1") or keyp("q") or keyp("a") or keyp("left"):
            if not sl["nl"]:
                s4_drive("l")
            else:
                s4_bent(S4_NAIL_L[0], S4_NAIL_L[1])
            return
        if keyp("2") or keyp("e") or keyp("d") or keyp("right"):
            if not sl["nr"]:
                s4_drive("r")
            else:
                s4_bent(S4_NAIL_R[0], S4_NAIL_R[1])
            return
        if mouse_btnp(0):
            if pt_in(mx, my, S4_BACK_BTN[0], S4_BACK_BTN[1], S4_BACK_BTN[2], S4_BACK_BTN[3]):
                s.view = "roof"
                s.zoom_idx = -1
                sfx("zoom", 0.55)
                return
            if dist2(mx, my, S4_NAIL_L[0], S4_NAIL_L[1]) <= S4_NAIL_R_HIT * S4_NAIL_R_HIT:
                if not sl["nl"]:
                    s4_drive("l")
                else:
                    s4_bent(mx, my)
                return
            if dist2(mx, my, S4_NAIL_R[0], S4_NAIL_R[1]) <= S4_NAIL_R_HIT * S4_NAIL_R_HIT:
                if not sl["nr"]:
                    s4_drive("r")
                else:
                    s4_bent(mx, my)
                return
            if pt_in(mx, my, S4_ZM_X, S4_ZM_Y, S4_ZM_W, S4_ZM_H):
                s4_bent(mx, my)


def s4_draw(ox, oy):
    s = g.s4
    mx, my = mouse_x(), mouse_y()
    now = t()
    if s.view == "zoom" and s.zoom_idx >= 0:
        sl = s.slots[s.zoom_idx]
        cls(0x1e232c)
        for gx in range(0, 320, 16):
            rect(gx, 20, 1, 220, 0x252b36)
        sh = int(s.zoom_anim * 20.0)
        x, y, w, h = S4_ZM_X + sh + ox, S4_ZM_Y + sh // 2 + oy, S4_ZM_W - sh * 2, S4_ZM_H - sh
        cm, cd, ch = sl["pal"]
        rect(x + 5, y + 6, w, h, 0x0b0e14)
        rect(x, y, w, h, cd)
        rect(x + 4, y + 4, w - 8, h - 10, cm)
        rect(x + 4, y + 4, w - 8, 6, ch)
        rect(x + w // 3 - 2, y + h - 30, 5, 30, 0x1e232c)
        rect(x + (w * 2) // 3 - 2, y + h - 30, 5, 30, 0x1e232c)
        for bx, by in sl["bents"]:
            draw_line(bx + ox, by + oy, bx + 8 + ox, by - 6 + oy, 0x8a96a8, 2)
            draw_circle(bx + 8 + ox, by - 6 + oy, 3, 0xff5a66)
        for pos, done_f, lbl in ((S4_NAIL_L, sl["nl"], "TOP-LEFT"), (S4_NAIL_R, sl["nr"], "TOP-RIGHT")):
            nx, ny = pos[0] + ox, pos[1] + oy
            hov = dist2(mx, my, pos[0], pos[1]) <= S4_NAIL_R_HIT * S4_NAIL_R_HIT
            if done_f:
                draw_circle(nx, ny, 9, 0x525c6c)
                draw_circle(nx, ny, 7, 0xb8c6da)
                text("NAILED", nx - 12, ny + 14, 0x62f29c, small=True)
            else:
                p = 1 if (int(now * 6.0) % 2 == 0) else 0
                rc = 0x62f29c if hov else (0xffe058 if p else 0x46c8ff)
                draw_circle(nx, ny, 16, 0x331610)
                draw_ring(nx, ny, 16 + p, 13 + p, rc)
                rect(nx - 2, ny - 2, 5, 5, 0xffffff)
                text(lbl, nx - len(lbl) * 2, ny + 20, 0xffe058 if hov else 0xc8daf0, small=True)
        sec = sl["nl"] and sl["nr"]
        center_text("SHINGLE #" + str(s.zoom_idx + 1) + (" SECURED!" if sec else " - NAIL BOTH CORNERS"), 30, 0x62f29c if sec else 0xffe058, small=True)
        if s.hammer_t > 0.0:
            u = 1.0 - (s.hammer_t / 0.22)
            hx = s.hammer_x + 28 + int((1.0 - u) * 14) + ox
            hy = s.hammer_y + 22 - int(math.sin(u * 3.14159) * 18) + oy
            draw_line(hx, hy, hx - 22, hy - 22, 0x9c6434, 5)
            draw_line(hx - 28, hy - 18, hx - 14, hy - 30, 0x8e9cb0, 7)
        bx, by, bw, bh = S4_BACK_BTN
        bhov = pt_in(mx, my, bx, by, bw, bh)
        rect(bx, by, bw, bh, 0x204d34 if sec else (0x2d466a if bhov else 0x1b293e))
        draw_outline(bx, by, bw, bh, 0x62f29c if sec else (0xffe058 if bhov else 0x4b6890), 2 if (sec or bhov) else 1)
        shadow_text("< BACK [SPACE]", bx + 9, by + 7, 0xffffff)
        return

    # Roof Overview
    cls(0x529ce0)
    rect(0, 20, 320, 40, 0x6cb4f0)
    rect(24 + ox, 24 + oy, 30, 32, 0x9c4234)
    rect(0, 50 + oy, 320, 8, 0x6e4426)
    rect(0, 58 + oy, 320, 148, 0x262a34)
    rect(0, 206 + oy, 320, 12, 0x8e9aa8)
    rect(0, 218 + oy, 320, 22, 0xded4be)
    for i in range(S4_TOTAL):
        sl = s.slots[i]
        x, y, w, h = s4_slot_rect(i)
        hov = (g.state == "play") and pt_in(mx, my, x, y, w, h)
        x += ox
        y += oy
        if not sl["laid"]:
            rect(x, y, w, h, 0x2f3746 if hov else 0x202530)
            draw_outline(x, y, w, h, 0xffe058 if hov else 0x444e60, 2 if hov else 1)
            lbl = "LAY" if hov else ("#" + str(i + 1))
            text(lbl, x + int((w - len(lbl) * 4) // 2), y + h - 10, 0xffe058 if hov else 0x6f809c, small=True)
        else:
            sec = sl["nl"] and sl["nr"]
            wig = 0 if sec else int(math.sin(now * 6.5 + i * 1.1) * 1.4)
            sy = y + wig - int(sl["pop"] * 6.0)
            cm, cd, ch = sl["pal"]
            rect(x + 2, sy + 3, w, h, 0x12161e)
            rect(x, sy, w, h, cd)
            rect(x + 2, sy + 2, w - 4, h - 5, cm)
            rect(x + 2, sy + 2, w - 4, 3, ch)
            for df, nx in ((sl["nl"], x + 9), (sl["nr"], x + w - 10)):
                if df:
                    draw_circle(nx, sy + 10, 2, 0xd8e4f4)
                else:
                    rect(nx - 1, sy + 9, 3, 3, 0xffe058 if (int(now * 5.0) % 2 == 0) else 0xff8c42)
            if sec:
                draw_outline(x, sy, w, h, 0x62f29c, 1)
                text("OK!", x + 20, sy + h - 11, 0x62f29c, small=True)
            else:
                nc = (1 if sl["nl"] else 0) + (1 if sl["nr"] else 0)
                lbl = "ZOOM" if hov else (str(nc) + "/2")
                text(lbl, x + int((w - len(lbl) * 4) // 2), sy + h - 11, 0xffe058, small=True)
            if hov:
                draw_outline(x - 1, sy - 1, w + 2, h + 2, 0xffe058, 2)
    rect(0, 224, 320, 16, 0xc80d1422)
    center_text("CLICK SLOT TO LAY, CLICK LAID SHINGLE TO ZOOM & NAIL", 229, 0xc8daf0, small=True)


# ============================================================================
# STAGE 5: GET OFF MY ROOF
# ============================================================================

def s5_rung_y(r):
    return S5_RUNG_TOP + r * S5_RUNG_STEP


def s5_reset_climber():
    s = g.s5
    s.limbs = {"lh": [0, 0, 0.0], "rh": [0, 0, 0.0], "lf": [2, 2, 0.0], "rf": [2, 2, 0.0]}
    s.tilt = 0.0
    s.ang_vel = 0.0
    s.ladder_sway = 0.0
    s.grip = 100.0
    s.rungs_cleared = 0
    s.prev_keys = {"q": key("q"), "w": key("w"), "o": key("o"), "p": key("p")}


def s5_init():
    s = Obj()
    g.s5 = s
    s.phase = "roof"
    s.safe_slot = rint(3)
    s.safe_x = float(S5_YARD_SLOTS[s.safe_slot])
    obs_kinds = ["bush", "trash", "pool"]
    s.obstacles = []
    oi = 0
    for idx in range(3):
        if idx != s.safe_slot:
            s.obstacles.append((float(S5_YARD_SLOTS[idx]), obs_kinds[(oi + s.safe_slot) % 3]))
            oi += 1
    starts = [x for idx, x in enumerate(S5_YARD_SLOTS) if idx != s.safe_slot]
    s.roof_x = float(starts[0])
    s.roof_vx = 0.0
    s.walk_t = 0.0
    s.step_cd = 0.0
    s.bounce_t = 0.0
    s.hook_t = 0.0
    s.ladder_x = 160.0
    s.cam_ox = 0.0
    s.base_wobble = 1.0
    s.creak_cd = 0.0
    s.falls = 0
    s.fall_t = 0.0
    s.fall_x, s.fall_y, s.fall_vx, s.fall_vy = 160.0, 120.0, 0.0, 0.0
    s.fall_ang, s.fall_vang = 0.0, 0.0
    s.hit_ground = False
    s5_reset_climber()


def s5_step_limb(name):
    s = g.s5
    lm = s.limbs[name]
    if lm[2] > 0.0:
        return
    lh, rh, lf, rf = s.limbs["lh"][0], s.limbs["rh"][0], s.limbs["lf"][0], s.limbs["rf"][0]
    is_hand = (name == "lh" or name == "rh")
    is_left = (name == "lh" or name == "lf")
    cur = lm[0]
    nxt = cur + 1
    if is_hand:
        other = rh if name == "lh" else lh
        if nxt > min(lf, rf) - 1 or nxt > S5_RUNGS - 2:
            s.ang_vel += (-18.0 if is_left else 18.0)
            s.grip = max(0.0, s.grip - 7.0)
            if s.creak_cd <= 0.0:
                sfx("creak", 0.72)
                s.creak_cd = 0.22
            add_popup("MOVE FEET (O/P)!", 160, 42, 0xffa652, 0.7)
            return
        if nxt - other > 2:
            s.ang_vel += (-26.0 if is_left else 26.0)
            s.grip = max(0.0, s.grip - 10.0)
            add_popup("ALTERNATE HANDS!", 160, 42, 0xff7a82, 0.7)
            return
    else:
        other = rf if name == "lf" else lf
        if nxt > S5_RUNGS:
            return
        if nxt > max(lh, rh) + 4:
            s.ang_vel += (-20.0 if is_left else 20.0)
            s.grip = max(0.0, s.grip - 9.0)
            if s.creak_cd <= 0.0:
                sfx("creak", 0.72)
                s.creak_cd = 0.22
            add_popup("MOVE HANDS (Q/W)!", 160, 42, 0xffa652, 0.7)
            return
        if nxt - other > 2:
            s.ang_vel += (-26.0 if is_left else 26.0)
            s.grip = max(0.0, s.grip - 10.0)
            add_popup("ALTERNATE FEET!", 160, 42, 0xff7a82, 0.7)
            return
    lm[1] = cur
    lm[0] = nxt
    lm[2] = S5_REACH_DUR
    sfx("grab", 0.75)
    other_r = (rh if name == "lh" else lh) if is_hand else (rf if name == "lf" else lf)
    if cur < other_r:
        s.ang_vel = s.ang_vel * 0.65 + (14.0 if is_left else -14.0)
    else:
        s.ang_vel += (-17.0 if is_left else 17.0) * s.base_wobble
    bp = clamp(int((s.limbs["lf"][0] + s.limbs["rf"][0]) // 2), 0, S5_RUNGS)
    if bp > s.rungs_cleared:
        s.rungs_cleared = bp


def s5_update(d):
    s = g.s5
    s.creak_cd = max(0.0, s.creak_cd - d)
    s.step_cd = max(0.0, s.step_cd - d)
    s.bounce_t = max(0.0, s.bounce_t - d)

    if s.phase == "roof":
        mv = (1.0 if (btn(1) or key("d") or key("right")) else 0.0) - (1.0 if (btn(0) or key("a") or key("left")) else 0.0)
        s.roof_vx = lerp(s.roof_vx, mv * 105.0, min(1.0, d * 12.0))
        s.roof_x = clamp(s.roof_x + s.roof_vx * d, 42.0, 278.0)
        if abs(s.roof_vx) > 12.0:
            s.walk_t += d * 11.0
            if s.step_cd <= 0.0:
                sfx("step", 0.45)
                s.step_cd = 0.24
        if btnp(4) or keyp("space") or keyp("enter") or mouse_btnp(0):
            if s.bounce_t <= 0.0:
                dx = abs(s.roof_x - s.safe_x)
                if dx <= S5_PAD_W * 0.5 - 3.0:
                    s.ladder_x = s.roof_x
                    s.phase = "hook"
                    s.hook_t = 0.0
                    acc = clamp(1.0 - dx / (S5_PAD_W * 0.5), 0.0, 1.0)
                    s.base_wobble = lerp(1.42, 0.72, acc)
                    g.shake = 0.22
                    sfx("drop", 0.88)
                    add_sparks(s.ladder_x, S5_ROOF_Y + 2, 0xffe45c, 10)
                    add_popup("LADDER HOOKED!", s.ladder_x, S5_ROOF_Y - 16, 0x62f29c, 0.8)
                else:
                    s.bounce_t = 0.36
                    g.shake = 0.32
                    g.flash_col = 0xff5a66
                    g.flash_t = 0.16
                    sfx("creak", 0.8)
                    add_popup("DROP ON GREEN PAD!", clamp(s.roof_x, 68, 252), 130, 0xff7a82, 0.85)

    elif s.phase == "hook":
        s.hook_t += d
        u = clamp(s.hook_t / 0.36, 0.0, 1.0)
        s.cam_ox = (160.0 - s.ladder_x) * (u * u * (3.0 - 2.0 * u))
        if s.hook_t >= 0.36:
            s.cam_ox = 160.0 - s.ladder_x
            s.phase = "climb"
            s.prev_keys = {"q": key("q"), "w": key("w"), "o": key("o"), "p": key("p")}

    elif s.phase == "climb":
        kn = {"q": key("q"), "w": key("w"), "o": key("o"), "p": key("p")}
        if kn["q"] and not s.prev_keys["q"]:
            s5_step_limb("lh")
        if kn["w"] and not s.prev_keys["w"]:
            s5_step_limb("rh")
        if kn["o"] and not s.prev_keys["o"]:
            s5_step_limb("lf")
        if kn["p"] and not s.prev_keys["p"]:
            s5_step_limb("rf")
        s.prev_keys = kn
        if mouse_btnp(0):
            mx, my = mouse_x(), mouse_y()
            for ln, br in S5_LIMB_BTNS.items():
                if pt_in(mx, my, br[0], br[1], br[2], br[3]):
                    s5_step_limb(ln)
                    break

        gripping = 0
        for ln in ("lh", "rh", "lf", "rf"):
            lm = s.limbs[ln]
            if lm[2] > 0.0:
                lm[2] = max(0.0, lm[2] - d)
            else:
                gripping += 1

        lh, rh, lf, rf = s.limbs["lh"][0], s.limbs["rh"][0], s.limbs["lf"][0], s.limbs["rf"][0]
        if lf >= S5_RUNGS and rf >= S5_RUNGS and s.limbs["lf"][2] <= 0.0 and s.limbs["rf"][2] <= 0.0:
            s.rungs_cleared = S5_RUNGS
            complete_stage()
            return

        hd, fd = lh - rh, lf - rf
        asym = -(hd * 24.0 + fd * 20.0) * s.base_wobble
        rel = (14.0 if s.limbs["lh"][2] > 0.0 else 0.0) - (14.0 if s.limbs["rh"][2] > 0.0 else 0.0) + (10.0 if s.limbs["lf"][2] > 0.0 else 0.0) - (10.0 if s.limbs["rf"][2] > 0.0 else 0.0)
        breeze = math.sin(g.stage_time * 2.9) * 7.0 * s.base_wobble
        spring = -s.tilt * 3.2 if (hd == 0 and fd == 0 and gripping >= 3) else (-s.tilt * 1.1 if abs(s.tilt) < 18.0 else s.tilt * 1.15)
        s.ang_vel = clamp((s.ang_vel + (asym + rel + breeze + spring) * d) * max(0.0, 1.0 - 2.6 * d), -110.0, 110.0)
        s.tilt += s.ang_vel * d
        s.ladder_sway = lerp(s.ladder_sway, s.tilt * 0.16, min(1.0, d * 8.0))

        drain = 0.0
        if gripping <= 1:
            drain += 62.0
        elif gripping == 2:
            drain += 8.0
        if abs(s.tilt) > 22.0:
            drain += (abs(s.tilt) - 22.0) * 1.35
        if max(lf, rf) - min(lh, rh) >= 4:
            drain += 14.0
        s.grip = max(0.0, s.grip - drain * d) if drain > 0.0 else min(100.0, s.grip + 14.0 * d)

        if abs(s.tilt) >= 48.0 or s.grip <= 0.0:
            s.phase = "falling"
            s.falls += 1
            s.fall_t = 0.0
            s.fall_x = 160.0 + math.sin(math.radians(s.tilt)) * 20.0
            s.fall_y = s5_rung_y((lh + rh + lf + rf) * 0.25)
            s.fall_vx = (1.0 if s.tilt >= 0.0 else -1.0) * 52.0
            s.fall_vy = -45.0
            s.fall_ang = s.tilt
            s.fall_vang = (1.0 if s.tilt >= 0.0 else -1.0) * 320.0
            s.hit_ground = False
            g.shake = 0.42
            g.flash_col = 0xff5a66
            g.flash_t = 0.25
            sfx("fall", 0.9)
            if s.falls < 3:
                g.total_time += 5.0
                g.stage_time += 5.0
                g.penalties += 5.0
                add_popup("FELL! +5.0s RETRY", 160, 44, 0xff5a66, 1.0)
            else:
                add_popup("3RD FALL!", 160, 44, 0xff4858, 1.0)

    elif s.phase == "falling":
        s.fall_t += d
        s.fall_vy += 420.0 * d
        s.fall_x += s.fall_vx * d
        s.fall_y += s.fall_vy * d
        s.fall_ang += s.fall_vang * d
        if s.fall_y >= S5_GROUND_Y - 8:
            s.fall_y = S5_GROUND_Y - 8
            if not s.hit_ground:
                s.hit_ground = True
                s.fall_vy = -70.0
                s.fall_vx *= 0.45
                add_sparks(s.fall_x, S5_GROUND_Y - 4, 0xffe058, 12)
            else:
                s.fall_vy = 0.0
                s.fall_vx *= 0.8
        if s.fall_t >= 0.95:
            if s.falls >= 3:
                finish_gauntlet(False, "FELL 3 TIMES ON ROOF!")
            else:
                s.phase = "climb"
                s5_reset_climber()


def s5_draw_ladder(tx, ty, bx, by):
    draw_line(tx - 13, ty, bx - 13, by, 0x627082, 3)
    draw_line(tx - 13, ty, bx - 13, by, 0xd4e0f0, 1)
    draw_line(tx + 13, ty, bx + 13, by, 0x627082, 3)
    draw_line(tx + 13, ty, bx + 13, by, 0xd4e0f0, 1)
    rect(int(tx) - 16, int(ty) - 3, 6, 4, 0xffe058)
    rect(int(tx) + 10, int(ty) - 3, 6, 4, 0xffe058)
    for i in range(S5_RUNGS):
        ry = s5_rung_y(i)
        u = clamp((ry - ty) / max(1.0, by - ty), 0.0, 1.0)
        rx = tx + (bx - tx) * u
        rect(int(rx) - 12, int(ry) - 1, 24, 3, 0x78869a)
        rect(int(rx) - 12, int(ry) - 1, 24, 1, 0xe8f2ff)


def s5_limb_pos(name, cx, sway_rad):
    s = g.s5
    lm = s.limbs[name]
    u = 1.0 - (lm[2] / S5_REACH_DUR) if lm[2] > 0.0 else 1.0
    r_eff = lerp(lm[1], lm[0], u)
    side = -1.0 if (name == "lh" or name == "lf") else 1.0
    is_h = (name == "lh" or name == "rh")
    arc = math.sin(u * 3.14159) * 10.0 * side if lm[2] > 0.0 else 0.0
    y = s5_rung_y(r_eff)
    frac = clamp((y - S5_ROOF_Y) / float(S5_GROUND_Y - S5_ROOF_Y), 0.0, 1.0)
    x = cx + math.sin(sway_rad) * (1.0 - frac) * 18.0 + side * (11.0 if is_h else 9.0) + arc
    return (x, y, lm[2] > 0.0)


def s5_draw(ox, oy):
    s = g.s5
    cls(0x58a4e8)
    rect(0, 110, 320, 110, 0x7bc2f5)
    rect(0, S5_GROUND_Y, 320, 26, 0x469c46)
    rect(0, S5_GROUND_Y, 320, 3, 0x62be58)

    cx_sh = int(s.cam_ox) + ox
    hx0, hw = 16 + cx_sh, 288
    for ry in range(36, S5_ROOF_Y):
        u = (ry - 36) / float(S5_ROOF_Y - 36)
        ins = int((1.0 - u) * 28.0)
        rect(hx0 - 8 + ins, ry + oy, hw + 16 - ins * 2, 1, 0x7c4632 if ((ry // 5) % 2 == 0) else 0x683826)
    rect(hx0 - 10, S5_ROOF_Y - 3 + oy, hw + 20, 5, 0x9aa6b6)
    rect(hx0, S5_ROOF_Y + 2 + oy, hw, S5_GROUND_Y - S5_ROOF_Y - 2, 0xe4d8be)
    for wx in (hx0 + 36, hx0 + 132, hx0 + 224):
        for wy in (86, 152):
            rect(wx, wy + oy, 28, 30, 0x3b6088)
            rect(wx + 13, wy + oy, 2, 30, 0xf6f0e2)
            rect(wx, wy + 14 + oy, 28, 2, 0xf6f0e2)

    # Safe patio pad + yard hazards
    px = int(s.safe_x - S5_PAD_W * 0.5) + cx_sh
    rect(px, S5_GROUND_Y - 2 + oy, S5_PAD_W, 9, 0x9aa4b0)
    rect(px + 2, S5_GROUND_Y - 1 + oy, S5_PAD_W - 4, 4, 0xc8d2de)
    if s.phase == "roof":
        draw_outline(px - 2, S5_GROUND_Y - 5 + oy, S5_PAD_W + 4, 14, 0x62f29c if (int(t() * 5.0) % 2 == 0) else 0x34b868, 2)
        text("SAFE PAD", px + 13, S5_GROUND_Y + 11 + oy, 0x62f29c, small=True)

    for ox_p, okind in s.obstacles:
        ux = int(ox_p) + cx_sh
        if okind == "bush":
            draw_circle(ux, S5_GROUND_Y - 10 + oy, 12, 0x348c3e)
            rect(ux - 5, S5_GROUND_Y - 12 + oy, 4, 4, 0xff4862)
            rect(ux + 4, S5_GROUND_Y - 8 + oy, 4, 4, 0xff4862)
        elif okind == "trash":
            rect(ux - 10, S5_GROUND_Y - 22 + oy, 20, 22, 0x6c7888)
            rect(ux - 12, S5_GROUND_Y - 25 + oy, 24, 4, 0xaab8cc)
        else:
            rect(ux - 18, S5_GROUND_Y - 10 + oy, 36, 10, 0x3894e8)
            rect(ux - 14, S5_GROUND_Y - 9 + oy, 28, 3, 0xffe058)

    if s.phase == "roof":
        rx = int(s.roof_x + s.cam_ox) + ox
        ry = S5_ROOF_Y - 3 + oy
        in_s = abs(s.roof_x - s.safe_x) <= S5_PAD_W * 0.5 - 3.0
        for gy in range(S5_ROOF_Y + 6, S5_GROUND_Y - 6, 8):
            rect(rx, gy + oy, 1, 4, 0x62f29c if in_s else 0xffd25a)
        rect(rx - 5, ry - 20, 10, 12, 0xd84646)
        draw_circle(rx, ry - 25, 4, 0xffd2a8)
        rect(rx - 5, ry - 30, 10, 4, 0xffe042)
        if s.bounce_t > 0.0:
            u = s.bounce_t / 0.36
            s5_draw_ladder(rx, S5_ROOF_Y + 2 + oy, rx, S5_ROOF_Y + 18 + int(math.sin(u * 3.14159) * 125.0) + oy)
        else:
            rect(rx - 26, ry - 21, 52, 3, 0xd4e0f0)
            rect(rx - 26, ry - 16, 52, 3, 0x9aa8bc)
        rect(0, 224, 320, 16, 0xc80d1422)
        center_text("A/D : WALK ROOF    SPACE / CLICK : DROP LADDER ON SAFE PAD", 229, 0xffe058, small=True)
    else:
        cx = 160.0 + ox
        srad = math.radians(s.ladder_sway)
        top_x = cx + math.sin(srad) * 18.0
        s5_draw_ladder(top_x, S5_ROOF_Y + oy, cx, S5_GROUND_Y + oy)
        if s.phase == "falling":
            fx, fy = s.fall_x + ox, s.fall_y + oy
            rad = math.radians(s.fall_ang)
            ca, sa = math.cos(rad), math.sin(rad)
            hp = rot_pt(fx, fy, 0, -14, ca, sa)
            pp = rot_pt(fx, fy, 0, 8, ca, sa)
            draw_line(hp[0], hp[1], pp[0], pp[1], 0xd84646, 6)
            draw_circle(hp[0], hp[1], 5, 0xffe042)
        elif s.phase == "climb":
            lhx, lhy, lm1 = s5_limb_pos("lh", cx, srad)
            rhx, rhy, lm2 = s5_limb_pos("rh", cx, srad)
            lfx, lfy, lm3 = s5_limb_pos("lf", cx, srad)
            rfx, rfy, lm4 = s5_limb_pos("rf", cx, srad)
            mid_y = ((lhy + rhy) * 0.5 + (lfy + rfy) * 0.5) * 0.5 + oy
            lx = math.sin(math.radians(s.tilt)) * 28.0
            sh_x, sh_y = cx + lx * 1.15, mid_y - 11.0
            hip_x, hip_y = cx + lx * 0.85, mid_y + 7.0
            draw_line(sh_x - 5, sh_y, lhx, lhy + oy, 0xd84646, 3)
            draw_line(sh_x + 5, sh_y, rhx, rhy + oy, 0xd84646, 3)
            draw_line(hip_x - 4, hip_y, lfx, lfy + oy, 0x2c4878, 4)
            draw_line(hip_x + 4, hip_y, rfx, rfy + oy, 0x2c4878, 4)
            draw_line(sh_x, sh_y, hip_x, hip_y, 0xd84646, 9)
            draw_circle(sh_x, sh_y - 8, 5, 0xffd2a8)
            rect(int(sh_x) - 6, int(sh_y) - 14, 12, 4, 0xffe042)
            for kch, px_p, py_p, mv, col_g in (("Q", lhx, lhy + oy, lm1, 0xffe058), ("W", rhx, rhy + oy, lm2, 0x46c8ff), ("O", lfx, lfy + oy, lm3, 0x62f29c), ("P", rfx, rfy + oy, lm4, 0xff8c52)):
                draw_circle(px_p, py_p, 4, 0xffffff if mv else col_g)

            # Left Balance/Grip panel
            rect(8, 30, 82, 122, 0xd40d1422)
            draw_outline(8, 30, 82, 122, 0x3b5476, 1)
            text("BALANCE", 32, 36, 0x9ec8e8, small=True)
            rect(16, 46, 66, 12, 0x3a1820)
            rect(34, 46, 30, 12, 0x1e4a30)
            nx = int(49 + clamp(s.tilt / 48.0, -1.0, 1.0) * 30.0)
            rect(nx - 2, 44, 4, 16, 0xff4858 if abs(s.tilt) > 28.0 else 0x62f29c)
            text("GRIP", 40, 66, 0x9ec8e8, small=True)
            rect(16, 76, 66, 10, 0x162234)
            rect(16, 76, int(66 * clamp(s.grip / 100.0, 0.0, 1.0)), 10, 0xff4858 if s.grip < 35.0 else 0x62f29c)
            shadow_text(str(s.rungs_cleared) + "/10", 34, 96, 0xffe058)
            text("FALLS: " + str(s.falls) + "/3", 26, 114, 0xff7a82 if s.falls > 0 else 0x9ec8e8, small=True)
            lh, rh = s.limbs["lh"][0], s.limbs["rh"][0]
            lf, rf = s.limbs["lf"][0], s.limbs["rf"][0]
            tip = "HANDS Q/W" if max(lf, rf) - min(lh, rh) >= 3 else "FEET O/P"
            text(tip, 30, 134, 0xffe058, small=True)

            # Right QWOP keys panel
            rect(236, 30, 80, 124, 0xd40d1422)
            draw_outline(236, 30, 80, 124, 0x3b5476, 1)
            text("LIMB KEYS", 254, 36, 0x9ec8e8, small=True)
            text("HANDS", 263, 58, 0xc8daf0, small=True)
            text("FEET", 266, 102, 0xc8daf0, small=True)
            for ln, kc, col in (("lh", "Q", 0xffe058), ("rh", "W", 0x46c8ff), ("lf", "O", 0x62f29c), ("rf", "P", 0xff8c52)):
                bx, by, bw, bh = S5_LIMB_BTNS[ln]
                mv = s.limbs[ln][2] > 0.0
                rect(bx, by, bw, bh, 0x325072 if mv else 0x162234)
                draw_outline(bx, by, bw, bh, 0xffffff if mv else col, 2 if mv else 1)
                shadow_text(kc, bx + 12, by + 8, col)


# ============================================================================
# GAUNTLET WRAPPER LIFECYCLE & STATE MACHINE
# ============================================================================

def init_stage(idx):
    g.stage_idx = idx
    g.stage_time = 0.0
    g.popups = []
    g.sparks = []
    if idx == 0:
        s1_init()
    elif idx == 1:
        s2_init()
    elif idx == 2:
        s3_init()
    elif idx == 3:
        s4_init()
    else:
        s5_init()


def _init():
    stop_sounds()
    g.state = "title"
    g.stage_idx = 0
    g.total_time = 0.0
    g.stage_time = 0.0
    g.penalties = 0.0
    g.splits = [0.0, 0.0, 0.0, 0.0, 0.0]
    g.split_t = 0.0
    g.score = 0
    g.won = False
    g.end_reason = ""
    g.over_t = 0.0
    g.shake = 0.0
    g.flash_col = 0
    g.flash_t = 0.0
    g.popups = []
    g.sparks = []
    init_stage(0)


def start_gauntlet():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "play"
    g.total_time = 0.0
    g.stage_time = 0.0
    g.penalties = 0.0
    g.splits = [0.0, 0.0, 0.0, 0.0, 0.0]
    g.split_t = 0.0
    g.score = 0
    g.won = False
    g.end_reason = ""
    g.over_t = 0.0
    g.shake = 0.0
    g.flash_t = 0.0
    init_stage(0)
    sfx("jingle", 0.7)


def complete_stage():
    g.splits[g.stage_idx] = g.stage_time
    if g.stage_idx >= 4:
        finish_gauntlet(True, "ALL 5 STAGES COMPLETE!")
    else:
        g.state = "split"
        g.split_t = 0.0
        g.flash_col = 0x62f29c
        g.flash_t = 0.35
        sfx("stage_clear", 0.9)


def finish_gauntlet(won, reason=""):
    g.state = "over"
    g.won = won
    g.end_reason = reason
    g.over_t = t()
    if won:
        raw = 12000.0 - g.total_time * 65.0
        g.score = max(500, int(round(raw)))
        if g.score > g.best_score:
            g.best_score = g.score
        if g.total_time < g.best_time:
            g.best_time = g.total_time
        sfx("win", 0.95)
        if challenge_mode():
            challenge_submit(g.score, fmt_time(g.total_time) + "s")
    else:
        g.score = g.stage_idx * 650
        if g.stage_idx == 4:
            g.score += g.s5.rungs_cleared * 50
        sfx("fail", 0.85)
        if challenge_mode():
            challenge_submit(g.score, "STAGE " + str(g.stage_idx + 1) + "/5")


def _update():
    d = min(dt(), 0.05)
    g.shake = max(0.0, g.shake - d * 2.6)
    g.flash_t = max(0.0, g.flash_t - d)

    alive_p = []
    for p in g.popups:
        p[4] += d
        p[2] -= d * 22.0
        if p[4] < p[5]:
            alive_p.append(p)
    g.popups = alive_p

    alive_s = []
    for sp in g.sparks:
        sp[5] += d
        sp[0] += sp[2] * d
        sp[1] += sp[3] * d
        sp[3] += 155.0 * d
        if sp[5] < sp[6]:
            alive_s.append(sp)
    g.sparks = alive_s

    if g.state == "title":
        if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
            start_gauntlet()
        return

    if g.state == "over":
        if not challenge_mode() and t() - g.over_t > 0.55:
            if btnp(4) or keyp("enter") or keyp("space") or keyp("r") or mouse_btnp(0):
                start_gauntlet()
        return

    if not challenge_mode() and keyp("r"):
        start_gauntlet()
        return

    if g.state == "split":
        g.split_t += d
        if g.split_t >= 1.85 or (g.split_t >= 0.35 and (btnp(4) or keyp("space") or keyp("enter") or mouse_btnp(0))):
            init_stage(g.stage_idx + 1)
            g.state = "play"
        return

    # Active gameplay: tick persistent stopwatch!
    g.total_time += d
    g.stage_time += d
    if g.total_time >= MAX_TOTAL_TIME:
        g.total_time = MAX_TOTAL_TIME
        finish_gauntlet(False, "TIME LIMIT REACHED!")
        return

    if g.stage_idx == 0:
        s1_update(d)
    elif g.stage_idx == 1:
        s2_update(d)
    elif g.stage_idx == 2:
        s3_update(d)
    elif g.stage_idx == 3:
        s4_update(d)
    else:
        s5_update(d)


def stage_right_stat():
    if g.stage_idx == 0:
        return "LOCK " + str(g.s1.lock_idx + 1) + "/3"
    if g.stage_idx == 1:
        return "SHOVES:" + str(g.s2.shoves)
    if g.stage_idx == 2:
        return "NAIL" if g.s3.phase == "hammer" else "LEVEL"
    if g.stage_idx == 3:
        return "DONE " + str(s4_count_done()) + "/10"
    return "RUNG " + str(g.s5.rungs_cleared) + "/10"


def draw_gauntlet_hud():
    now = t()
    if g.flash_t > 0.0:
        draw_outline(0, 0, 320, 240, g.flash_col, 4)

    # Persistent Gauntlet Top HUD Bar
    rect(0, 0, 320, 20, 0xd80b111d)
    rect(0, 19, 320, 1, 0x324b6e)
    st_lbl = "S" + str(g.stage_idx + 1) + "/5 " + STAGE_SHORT[g.stage_idx]
    shadow_text(st_lbl, 6, 4, 0x46c8ff)

    tot_str = "TOTAL " + fmt_mmss(g.total_time)
    center_text(tot_str, 4, 0xffe058)

    r_str = stage_right_stat()
    shadow_text(r_str, 314 - len(r_str) * 7, 4, 0x62f29c)

    # 5-stage progress pips along bottom edge of top bar
    for i in range(5):
        px = 2 + i * 64
        col = 0x62f29c if i < g.stage_idx else (0xffe058 if i == g.stage_idx else 0x223046)
        rect(px, 18, 60, 2, col)

    # Sparks & popups
    for sp in g.sparks:
        rect(int(sp[0]), int(sp[1]), 2, 2, sp[4])
    for p in g.popups:
        shadow_text(p[0], int(p[1] - len(p[0]) * 3.5), int(p[2]), p[3])

    # Title Overlay
    if g.state == "title":
        rect(0, 0, 320, 240, 0xa8080e18)
        rect(16, 26, 288, 186, 0xee101828)
        rect(16, 26, 288, 3, 0xffe058)
        rect(16, 210, 288, 2, 0x304868)
        center_text("5-STAGE CONTINUOUS TIME TRIAL", 36, 0x46c8ff, small=True)
        center_text("HOUSE GAUNTLET", 48, 0xffe058)
        rect(28, 70, 264, 92, 0x162236)
        draw_outline(28, 70, 264, 92, 0x304a6c, 1)
        for i in range(5):
            y = 78 + i * 16
            text(str(i + 1) + ".", 36, y, 0xffe058, small=True)
            text(STAGE_NAMES[i], 48, y, 0xffffff, small=True)
            text(STAGE_SUMMARY[i], 144, y, 0x8cb4d8, small=True)
        pulse = (int(now * 3.0) % 2) == 0
        center_text("CLICK OR SPACE TO START RUN", 174, 0x62f29c if pulse else 0x3ac272)
        if g.best_score > 0:
            center_text("BEST: " + str(g.best_score) + " (" + fmt_mmss(g.best_time) + ")", 194, 0xffe058, small=True)

    # Stage Clear Transition Split Banner
    elif g.state == "split":
        rect(0, 0, 320, 240, 0xb8080e18)
        rect(24, 34, 272, 168, 0xee101828)
        rect(24, 34, 272, 3, 0x62f29c)
        rect(24, 200, 272, 2, 0x304868)
        center_text("STAGE " + str(g.stage_idx + 1) + " CLEAR!", 46, 0x62f29c)
        center_text(STAGE_NAMES[g.stage_idx] + "  -  " + fmt_time(g.splits[g.stage_idx]) + "s", 68, 0xffffff, small=True)
        center_text("TOTAL TIME: " + fmt_mmss(g.total_time), 82, 0xffe058)

        # Progress chips for all 5 stages
        for i in range(5):
            cx = 34 + i * 51
            done_s = (i <= g.stage_idx)
            nxt_s = (i == g.stage_idx + 1)
            bg = 0x1e4c34 if done_s else (0x2c4466 if nxt_s else 0x162030)
            bd = 0x62f29c if done_s else (0xffe058 if nxt_s else 0x304460)
            rect(cx, 102, 47, 16, bg)
            draw_outline(cx, 102, 47, 16, bd, 1)
            lbl = STAGE_SHORT[i]
            text(lbl, cx + int((47 - len(lbl) * 4) // 2), 108, 0xffffff if (done_s or nxt_s) else 0x68809e, small=True)

        # Next stage briefing
        ni = g.stage_idx + 1
        rect(34, 126, 252, 48, 0x162236)
        draw_outline(34, 126, 252, 48, 0x46c8ff, 1)
        center_text("NEXT: STAGE " + str(ni + 1) + " - " + STAGE_NAMES[ni], 132, 0x46c8ff, small=True)
        center_text(STAGE_CONTROLS[ni][0], 146, 0xffe058, small=True)
        center_text(STAGE_CONTROLS[ni][1], 158, 0xc8daf0, small=True)
        center_text("SPACE / CLICK TO CONTINUE", 184, 0x9ec8e8, small=True)

    # Final Results Screen
    elif g.state == "over":
        rect(0, 0, 320, 240, 0xc2080d16)
        rect(22, 24, 276, 192, 0xf0101828)
        rect(22, 24, 276, 3, 0x62f29c if g.won else 0xff5a66)
        rect(22, 214, 276, 2, 0x304868)
        center_text("GAUNTLET COMPLETE!" if g.won else g.end_reason, 34, 0x62f29c if g.won else 0xff5a66)

        if g.won:
            medal = "GOLD!" if g.total_time < 70.0 else ("SILVER!" if g.total_time < 105.0 else ("BRONZE!" if g.total_time < 145.0 else "CLEAR!"))
            mcol = 0xffe058 if medal == "GOLD!" else (0xd8e4f4 if medal == "SILVER!" else 0xe89a58)
            center_text("SCORE: " + str(g.score) + "   [" + medal + "]", 54, mcol)
        else:
            center_text("SCORE: " + str(g.score), 54, 0xffe058)

        center_text("TOTAL TIME: " + fmt_mmss(g.total_time), 72, 0xffffff, small=True)

        # 5-stage split breakdown table
        rect(36, 86, 248, 86, 0x142034)
        draw_outline(36, 86, 248, 86, 0x304868, 1)
        for i in range(5):
            y = 93 + i * 15
            cleared = g.won or (i < g.stage_idx)
            text(str(i + 1) + ". " + STAGE_NAMES[i], 46, y, 0xffffff if cleared else 0x6a7e98, small=True)
            sp_s = fmt_time(g.splits[i]) + "s" if cleared else "---"
            text(sp_s, 274 - len(sp_s) * 4, y, 0x62f29c if cleared else 0xff7a82, small=True)

        if g.penalties > 0.0:
            center_text("INCLUDES +" + fmt_time(g.penalties) + "s IN PENALTIES", 178, 0xff8c96, small=True)
        if not challenge_mode():
            pulse = (int(now * 3.0) % 2) == 0
            center_text("CLICK OR SPACE TO RUN AGAIN", 194, 0x62f29c if pulse else 0x3ac272)


def _draw():
    ox = int((rnd(2.0) - 1.0) * g.shake * 7.0) if g.shake > 0.01 else 0
    oy = int((rnd(2.0) - 1.0) * g.shake * 6.0) if g.shake > 0.01 else 0
    if g.stage_idx == 0:
        s1_draw(ox, oy)
    elif g.stage_idx == 1:
        s2_draw()
    elif g.stage_idx == 2:
        s3_draw(ox, oy)
    elif g.stage_idx == 3:
        s4_draw(ox, oy)
    else:
        s5_draw(ox, oy)
    draw_gauntlet_hud()
