# HOUSE KEY
# Inspect the lock diagram and pick the matching key from your keyring!
#   Mouse:   Scroll or click < / > / key tabs to cycle; click Lock to test
#   Keys:    A/D or Left/Right to cycle keys; Space / Enter to test lock
import math

TIME_LIMIT = 45.0
TOTAL_LOCKS = 3
LOCK_DEFS = [
    {"name": "DEADBOLT", "keys": 6, "metal": 0xd8a842, "trim": 0x9e7020},
    {"name": "BRASS KNOB", "keys": 7, "metal": 0xc89652, "trim": 0x865c28},
    {"name": "CHAIN LOCK", "keys": 8, "metal": 0xb8c4d4, "trim": 0x6c7a8e},
]

HEAD_SHAPES = ["ROUND", "SQUARE", "DIAMOND", "CROWN"]
KEY_METALS = [
    (0xe8c048, 0xb88a22, 0xfff0a0),  # brass
    (0xc8d2de, 0x8a96a8, 0xf2f7ff),  # silver
    (0xdc9a5a, 0x9e622c, 0xffd2a0),  # copper
    (0xd6be72, 0x98823c, 0xfff4c2),  # antique gold
]


class Obj:
    pass


g = Obj()
g.best_score = 0
g.best_time = 999.0


# ============================================================================
# HELPERS & 2D PRIMITIVES (pure rect/text for crisp 320x240 pixel art)
# ============================================================================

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


def fmt_time(sec):
    s = max(0.0, sec)
    tenths = int(round(s * 10.0))
    return str(tenths // 10) + "." + str(tenths % 10)


def pt_in(mx, my, x, y, w, h):
    return mx >= x and mx < x + w and my >= y and my < y + h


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


def draw_key_head(shape, cx, cy, r, col_main, col_dark, col_hi, hole_col):
    cx, cy, r = int(cx), int(cy), int(r)
    if shape == "ROUND":
        draw_circle(cx, cy, r, col_dark)
        draw_circle(cx, cy, r - 2, col_main)
        draw_circle(cx - r // 4, cy - r // 4, max(2, r // 3), col_hi)
        draw_circle(cx - r // 3, cy, max(3, r // 3), hole_col)
    elif shape == "SQUARE":
        rect(cx - r, cy - r, r * 2, r * 2, col_dark)
        rect(cx - r + 2, cy - r + 2, r * 2 - 4, r * 2 - 4, col_main)
        rect(cx - r + 3, cy - r + 3, r * 2 - 6, 3, col_hi)
        rect(cx - r + 4, cy - r // 2, max(4, r // 2), r, hole_col)
    elif shape == "DIAMOND":
        draw_diamond(cx, cy, r + 2, col_dark)
        draw_diamond(cx, cy, r, col_main)
        draw_diamond(cx - 2, cy - 2, max(2, r // 2), col_hi)
        draw_diamond(cx - r // 3, cy, max(3, r // 3), hole_col)
    elif shape == "CROWN":
        # Castle / 3-prong crown bow on left edge
        rect(cx - r + 3, cy - r + 2, r * 2 - 3, r * 2 - 4, col_dark)
        rect(cx - r + 5, cy - r + 4, r * 2 - 7, r * 2 - 8, col_main)
        # 3 chunky crown teeth jutting up/down/left
        rect(cx - r - 2, cy - r + 1, 8, 6, col_dark)
        rect(cx - r - 1, cy - r + 2, 6, 4, col_hi)
        rect(cx - r - 3, cy - 3, 9, 6, col_dark)
        rect(cx - r - 2, cy - 2, 7, 4, col_main)
        rect(cx - r - 2, cy + r - 7, 8, 6, col_dark)
        rect(cx - r - 1, cy + r - 6, 6, 4, col_main)
        # Inner cutout
        rect(cx - 1, cy - 4, 6, 8, hole_col)


def draw_key_blade(x0, cy, notches, col_main, col_dark, col_hi, bg_col, scale=1):
    # Horizontal blade starting at x0 going right, with 4 distinct bottom notches
    # Notch depths: 0 = shallow (tall tooth), 1 = medium, 2 = deep cut
    s = scale
    blade_w = 96 * s
    blade_h = 18 * s
    y_top = int(cy - blade_h // 2)
    # Main steel/brass shank
    rect(x0, y_top, blade_w, blade_h, col_dark)
    rect(x0, y_top + 2 * s, blade_w - 3 * s, blade_h - 4 * s, col_main)
    # Top milled ridge highlight
    rect(x0 + 2 * s, y_top + 3 * s, blade_w - 8 * s, 3 * s, col_hi)
    # Key groove line
    rect(x0 + 4 * s, y_top + 7 * s, blade_w - 14 * s, 2 * s, col_dark)
    # Tapered tip on right
    rect(x0 + blade_w - 4 * s, y_top, 4 * s, 4 * s, bg_col)
    rect(x0 + blade_w - 4 * s, y_top + blade_h - 4 * s, 4 * s, 4 * s, bg_col)
    # Cut 4 distinct notches into the bottom edge!
    # notch=0 -> shallow (cut 3*s), notch=1 -> mid (cut 7*s), notch=2 -> deep (cut 11*s)
    cut_depths = [2, 6, 10]
    for i in range(4):
        nx = x0 + (12 + i * 20) * s
        nw = 13 * s
        depth = cut_depths[notches[i]] * s
        ny = y_top + blade_h - depth
        rect(nx, ny, nw, depth + 1, bg_col)
        # Beveled step outline at bottom of cut so depth pops visually
        rect(nx - 1, ny - 2, nw + 2, 2, col_dark)


# ============================================================================
# PUZZLE GENERATION & STATE
# ============================================================================

def random_notches():
    # Ensure notches aren't all identical so silhouettes look interesting
    for _ in range(12):
        n = [rint(3), rint(3), rint(3), rint(3)]
        if len(set(n)) >= 2:
            return tuple(n)
    return (0, 2, 1, 2)


def mutate_notches(base, changes=1):
    n = list(base)
    idxs = shuffle_list([0, 1, 2, 3])
    for i in range(changes):
        p = idxs[i]
        opts = [v for v in (0, 1, 2) if v != n[p]]
        n[p] = rchoice(opts)
    return tuple(n)


def generate_lock(lock_idx):
    ldef = LOCK_DEFS[lock_idx]
    n_keys = ldef["keys"]
    target_shape = rchoice(HEAD_SHAPES)
    target_notches = random_notches()

    seen = set()
    seen.add((target_shape, target_notches))

    keys = []
    # 1. Exact matching key
    km = rchoice(KEY_METALS)
    keys.append({
        "shape": target_shape,
        "notches": target_notches,
        "match": True,
        "tried": False,
        "metal": km,
    })

    # 2. Distractors with SAME head shape, slightly different notches (forces checking notches!)
    same_shape_cnt = 2 if n_keys <= 6 else 3
    for d_i in range(same_shape_cnt):
        for _ in range(20):
            cand = mutate_notches(target_notches, 1 if d_i == 0 else 2)
            if (target_shape, cand) not in seen:
                seen.add((target_shape, cand))
                keys.append({
                    "shape": target_shape,
                    "notches": cand,
                    "match": False,
                    "tried": False,
                    "metal": rchoice(KEY_METALS),
                })
                break

    # 3. Distractors with SAME notches, DIFFERENT head shape (forces checking head shape!)
    other_shapes = shuffle_list([s for s in HEAD_SHAPES if s != target_shape])
    for sh in other_shapes[:2]:
        if len(keys) >= n_keys:
            break
        if (sh, target_notches) not in seen:
            seen.add((sh, target_notches))
            keys.append({
                "shape": sh,
                "notches": target_notches,
                "match": False,
                "tried": False,
                "metal": rchoice(KEY_METALS),
            })

    # 4. Fill remaining slots with varied distractors
    while len(keys) < n_keys:
        sh = rchoice(HEAD_SHAPES)
        nt = random_notches()
        if (sh, nt) not in seen:
            seen.add((sh, nt))
            keys.append({
                "shape": sh,
                "notches": nt,
                "match": False,
                "tried": False,
                "metal": rchoice(KEY_METALS),
            })

    keys = shuffle_list(keys)
    # Avoid putting the answer at slot 0 so player always inspects & cycles
    if keys[0]["match"] and len(keys) > 1:
        sw = 1 + rint(len(keys) - 1)
        keys[0], keys[sw] = keys[sw], keys[0]

    g.lock_idx = lock_idx
    g.lock_def = ldef
    g.target_shape = target_shape
    g.target_notches = target_notches
    g.keys = keys
    g.sel = 0
    g.test_timer = 0.0
    g.test_ok = False
    g.bolt_open = 0.0
    g.key_slide = 0.0
    g.cycle_anim = 0.0


def add_popup(msg, sx, sy, col, life=0.95):
    g.popups.append([msg, float(sx), float(sy), col, 0.0, life])


def add_sparks(sx, sy, col, count=10):
    for _ in range(count):
        ang = rnd(6.283)
        spd = 25.0 + rnd(70.0)
        g.sparks.append([
            float(sx), float(sy),
            math.cos(ang) * spd, math.sin(ang) * spd - 20.0,
            col, 0.0, 0.25 + rnd(0.25),
        ])


def _init():
    stop_sounds()
    g.state = "title"
    g.elapsed = 0.0
    g.wrongs = 0
    g.score = 0
    g.shake = 0.0
    g.wrong_flash = 0.0
    g.ok_flash = 0.0
    g.over_t = 0.0
    g.won = False
    g.popups = []
    g.sparks = []
    generate_lock(0)


def start_game():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "play"
    g.elapsed = 0.0
    g.wrongs = 0
    g.score = 0
    g.shake = 0.0
    g.wrong_flash = 0.0
    g.ok_flash = 0.0
    g.over_t = 0.0
    g.won = False
    g.popups = []
    g.sparks = []
    generate_lock(0)
    sfx("jingle", 0.7)


def cycle_key(delta):
    if g.test_timer > 0.0:
        return
    n = len(g.keys)
    g.sel = (g.sel + delta) % n
    g.cycle_anim = 1.0 if delta > 0 else -1.0
    sfx("jingle", 0.65)


def test_current_key():
    if g.test_timer > 0.0:
        return
    k = g.keys[g.sel]
    g.key_slide = 1.0
    sfx("insert", 0.7)
    if k["match"]:
        g.test_ok = True
        g.test_timer = 0.58
        g.ok_flash = 0.45
        sfx("unlock", 0.85)
        add_sparks(256, 82, 0xffe45c, 16)
        add_popup("UNLOCKED!", 256, 56, 0x62f29c, 0.9)
    else:
        g.test_ok = False
        g.test_timer = 0.34
        g.wrongs += 1
        k["tried"] = True
        g.shake = 0.40
        g.wrong_flash = 0.28
        sfx("wrong", 0.85)
        add_sparks(256, 82, 0xff5a66, 12)
        add_popup("WRONG KEY! -220", 248, 56, 0xff5a66, 0.95)


def finish_run(won):
    g.state = "over"
    g.won = won
    g.over_t = t()
    if won:
        clean_bonus = 300 if g.wrongs == 0 else 0
        raw = 3000.0 - g.elapsed * 55.0 - g.wrongs * 220.0 + clean_bonus
        g.score = max(100, int(round(raw)))
        if g.score > g.best_score:
            g.best_score = g.score
        if g.elapsed < g.best_time:
            g.best_time = g.elapsed
        sfx("win", 0.9)
        if challenge_mode():
            challenge_submit(g.score, fmt_time(g.elapsed) + "s")
    else:
        g.score = g.lock_idx * 250
        sfx("fail", 0.85)
        if challenge_mode():
            challenge_submit(g.score, "LOCK " + str(g.lock_idx) + "/3")


def _update():
    d = min(dt(), 0.05)
    g.shake = max(0.0, g.shake - d * 2.6)
    g.wrong_flash = max(0.0, g.wrong_flash - d)
    g.ok_flash = max(0.0, g.ok_flash - d)
    if abs(g.cycle_anim) > 0.01:
        g.cycle_anim *= max(0.0, 1.0 - d * 14.0)
    else:
        g.cycle_anim = 0.0

    # Update popups & sparks
    alive_p = []
    for p in g.popups:
        p[4] += d
        p[2] -= d * 24.0
        if p[4] < p[5]:
            alive_p.append(p)
    g.popups = alive_p

    alive_s = []
    for sp in g.sparks:
        sp[5] += d
        sp[0] += sp[2] * d
        sp[1] += sp[3] * d
        sp[3] += 140.0 * d
        if sp[5] < sp[6]:
            alive_s.append(sp)
    g.sparks = alive_s

    if g.state == "title":
        if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
            start_game()
        return

    if g.state == "over":
        if not challenge_mode() and t() - g.over_t > 0.5:
            if btnp(4) or keyp("enter") or keyp("space") or keyp("r") or mouse_btnp(0):
                start_game()
        return

    # Playing state
    if not challenge_mode() and keyp("r"):
        start_game()
        return

    if g.test_timer > 0.0:
        g.test_timer -= d
        if g.test_ok:
            g.bolt_open = min(1.0, g.bolt_open + d * 3.4)
        if g.test_timer <= 0.0:
            g.test_timer = 0.0
            g.key_slide = 0.0
            if g.test_ok:
                if g.lock_idx + 1 >= TOTAL_LOCKS:
                    finish_run(True)
                    return
                else:
                    generate_lock(g.lock_idx + 1)
        return

    g.elapsed += d
    if g.elapsed >= TIME_LIMIT:
        g.elapsed = TIME_LIMIT
        finish_run(False)
        return

    # Input: Mouse wheel + Keyboard + UI clicks
    wh = mouse_wheel()
    if wh > 0:
        cycle_key(-1)
    elif wh < 0:
        cycle_key(1)

    if btnp(0) or keyp("left") or keyp("a"):
        cycle_key(-1)
    elif btnp(1) or keyp("right") or keyp("d"):
        cycle_key(1)
    elif btnp(4) or keyp("space") or keyp("enter"):
        test_current_key()
        return

    if mouse_btnp(0):
        mx = mouse_x()
        my = mouse_y()
        # Click Lock plate (right half of door)
        if pt_in(mx, my, 202, 26, 110, 108):
            test_current_key()
            return
        # Click Prev / Next buttons
        if pt_in(mx, my, 6, 152, 40, 52):
            cycle_key(-1)
            return
        if pt_in(mx, my, 274, 152, 40, 52):
            cycle_key(1)
            return
        # Click Keyring thumbnail tabs along bottom
        n = len(g.keys)
        tab_w = 26
        gap = 4
        tot_w = n * tab_w + (n - 1) * gap
        sx = int((320 - tot_w) // 2)
        for i in range(n):
            tx = sx + i * (tab_w + gap)
            if pt_in(mx, my, tx, 212, tab_w, 22):
                if i != g.sel:
                    g.sel = i
                    g.cycle_anim = 0.6
                    sfx("jingle", 0.65)
                return
        # Clicking the big key itself cycles forward for effortless single-button mouse play
        if pt_in(mx, my, 52, 146, 216, 62):
            cycle_key(1)
            return


# ============================================================================
# RENDERING
# ============================================================================

def draw_door_backdrop(ox, oy):
    # Warm mahogany wooden front door planks
    cls(0x4c2c18)
    for px in range(0, 320, 32):
        shade = 0x5c3720 if ((px // 32) % 2 == 0) else 0x54311c
        rect(px + ox, 20 + oy, 31, 120, shade)
        rect(px + 31 + ox, 20 + oy, 1, 120, 0x381e0f)
        # Subtle wood grain streaks
        rect(px + 7 + ox, 28 + oy, 2, 42, 0x664026)
        rect(px + 19 + ox, 66 + oy, 2, 54, 0x482816)
    # Recessed decorative door molding border
    draw_outline(6 + ox, 24 + oy, 308, 112, 0x3b2011, 2)
    draw_outline(8 + ox, 26 + oy, 304, 108, 0x6f4528, 1)


def draw_lock_diagram(ox, oy):
    # Blueprint / cutaway specification card mounted beside the lock
    bx, by, bw, bh = 12 + ox, 28 + oy, 184, 104
    rect(bx, by, bw, bh, 0x132234)
    draw_outline(bx, by, bw, bh, 0x4ea8de, 2)
    # Brass corner rivets
    for rx, ry in ((bx + 4, by + 4), (bx + bw - 7, by + 4), (bx + 4, by + bh - 7), (bx + bw - 7, by + bh - 7)):
        rect(rx, ry, 3, 3, 0xd8a842)

    # Header
    shadow_text("LOCK SPEC: " + g.lock_def["name"], bx + 10, by + 6, 0x76d6ff, small=True)
    rect(bx + 6, by + 15, bw - 12, 1, 0x2a4f72)

    # Left Sub-panel: REQUIRED HEAD SHAPE
    hx, hy, hw, hh = bx + 8, by + 20, 56, 66
    rect(hx, hy, hw, hh, 0x0d1826)
    draw_outline(hx, hy, hw, hh, 0x2c567d, 1)
    text("HEAD", hx + 19, hy + 4, 0x9ec8e8, small=True)
    draw_key_head(g.target_shape, hx + 28, hy + 34, 14, 0x4fd4ff, 0x1d7ea8, 0xc2f2ff, 0x0d1826)
    sh_lbl = g.target_shape
    text(sh_lbl, hx + int(28 - len(sh_lbl) * 2), hy + 56, 0xffe066, small=True)

    # Right Sub-panel: CUTAWAY 4-PIN TUMBLER DIAGRAM
    px, py, pw, ph = bx + 70, by + 20, 106, 66
    rect(px, py, pw, ph, 0x0d1826)
    draw_outline(px, py, pw, ph, 0x2c567d, 1)
    text("4 PIN NOTCHES", px + 26, py + 4, 0x9ec8e8, small=True)

    # Horizontal depth reference ticks (shallow / mid / deep)
    base_y = py + 52
    pin_heights = [11, 20, 29]  # pin drop length corresponding to notch depth 0, 1, 2
    for level_y in (base_y - 6, base_y - 15, base_y - 24):
        for gx in range(px + 6, px + pw - 6, 6):
            rect(gx, level_y, 3, 1, 0x1d354f)

    # Draw 4 spring-loaded brass tumbler pins hanging down from top housing!
    # Taller pin sticking further down = deeper notch needed on the key!
    # Wait: let's match visually with the key blade notches right below!
    # On the key blade, bottom edge cuts UPWARD:
    #   notch 0 = shallow cut (low valley near bottom)
    #   notch 1 = mid cut
    #   notch 2 = deep cut (high peak cut deep into blade)
    # So in the diagram, let's show the exact MATCHING KEY SILHOUETTE / PIN STOPS rising UP from the bottom rail
    # so the shape in the diagram literally mirrors the notches on the key!
    rect(px + 8, base_y, 90, 4, 0x2d4e6e)
    for i in range(4):
        nt = g.target_notches[i]
        col_x = px + 15 + i * 21
        # Pin guide chamber
        rect(col_x + 2, py + 14, 9, 38, 0x15283d)
        # Rising pin tooth matching notch cut depth (0=short, 1=mid, 2=tall)
        tooth_h = [8, 17, 26][nt]
        ty = base_y - tooth_h
        # Spring coils above the pin
        for sy in range(py + 16, ty - 2, 4):
            rect(col_x + 4, sy, 5, 1, 0x628eb8)
        # Bright gold/cyan pin tip showing exact required notch height!
        p_col = 0x62f29c if g.test_ok and g.test_timer > 0.0 else 0xffd24c
        p_hi = 0xd2ffe2 if g.test_ok and g.test_timer > 0.0 else 0xfff4b8
        rect(col_x + 1, ty, 11, tooth_h, p_col)
        rect(col_x + 2, ty, 9, 3, p_hi)
        # Number label below
        text(str(i + 1), col_x + 5, base_y + 6, 0x7aa4c8, small=True)

    # Bottom hint bar inside spec card
    text("MATCH SHAPE + 4 NOTCHES", bx + 44, by + 92, 0x8bc4e8, small=True)


def draw_brass_lock(ox, oy):
    # Right side clickable brass deadbolt plate
    lx, ly, lw, lh = 204 + ox, 28 + oy, 104, 104
    mx, my = mouse_x(), mouse_y()
    hovered = (g.state == "play") and pt_in(mx, my, 202, 26, 110, 108)

    # Sliding deadbolt tongue on left side of plate
    bolt_ext = int((1.0 - g.bolt_open) * 10)
    if bolt_ext > 0:
        rect(lx - bolt_ext, ly + 44, bolt_ext + 4, 18, 0x8e98a8)
        rect(lx - bolt_ext + 1, ly + 46, max(1, bolt_ext), 5, 0xc8d2e0)

    # Outer brass escutcheon plate
    metal = g.lock_def["metal"]
    trim = g.lock_def["trim"]
    rect(lx, ly, lw, lh, trim)
    rect(lx + 3, ly + 3, lw - 6, lh - 6, metal)
    rect(lx + 5, ly + 5, lw - 10, 4, 0xfff0b0)
    # 4 corner mounting screws
    for sx, sy in ((lx + 8, ly + 8), (lx + lw - 13, ly + 8), (lx + 8, ly + lh - 13), (lx + lw - 13, ly + lh - 13)):
        rect(sx, sy, 5, 5, 0x4e3616)
        rect(sx + 1, sy + 2, 3, 1, 0x9c8256)

    # Circular brass lock cylinder in center
    cx, cy = lx + lw // 2, ly + 50
    draw_circle(cx, cy, 29, 0x4c3214)
    draw_circle(cx, cy, 26, trim)
    draw_circle(cx, cy, 22, 0xe8c464)
    draw_circle(cx, cy, 17, 0xc29a3e)

    # Keyhole (rotates horizontal when unlocked!)
    if g.bolt_open > 0.45:
        rect(cx - 11, cy - 3, 22, 6, 0x161210)
        draw_circle(cx - 6, cy, 5, 0x161210)
    else:
        draw_circle(cx, cy - 5, 5, 0x161210)
        rect(cx - 3, cy - 3, 6, 15, 0x161210)

    # Animated key stub inserted during test
    if g.test_timer > 0.0:
        k = g.keys[g.sel]
        km = k["metal"]
        jiggle = int(math.sin(t() * 65.0) * 3.0) if not g.test_ok else 0
        draw_key_head(k["shape"], cx + jiggle, cy + 2, 12, km[0], km[1], km[2], 0x1a1410)

    # Hover / Action prompt
    if hovered:
        draw_outline(lx - 2, ly - 2, lw + 4, lh + 4, 0xffe058, 2)
    lbl_col = 0x62f29c if g.bolt_open > 0.2 else (0xffe058 if hovered else 0x2b1a0a)
    lbl = "OPEN!" if g.bolt_open > 0.2 else "CLICK TO TEST"
    rect(lx + 10, ly + lh - 18, lw - 20, 12, 0xaa0c121e)
    text(lbl, lx + int((lw - len(lbl) * 4) // 2), ly + lh - 15, lbl_col, small=True)


def draw_keyring_tray():
    # Bottom half: Velvet keyring inspection tray
    rect(0, 140, 320, 100, 0x141b28)
    rect(0, 140, 320, 2, 0x3b4f6e)

    mx, my = mouse_x(), mouse_y()
    k = g.keys[g.sel]
    km = k["metal"]

    # Left & Right Cycle Buttons
    h_prev = (g.state == "play") and pt_in(mx, my, 6, 152, 40, 52)
    h_next = (g.state == "play") and pt_in(mx, my, 274, 152, 40, 52)

    rect(6, 152, 40, 52, 0x263854 if h_prev else 0x1c283c)
    draw_outline(6, 152, 40, 52, 0xffe058 if h_prev else 0x445c80, 1)
    shadow_text("<", 22, 165, 0xffe058 if h_prev else 0xc8daf0)
    text("PREV", 18, 184, 0x8ea8c8, small=True)

    rect(274, 152, 40, 52, 0x263854 if h_next else 0x1c283c)
    draw_outline(274, 152, 40, 52, 0xffe058 if h_next else 0x445c80, 1)
    shadow_text(">", 290, 165, 0xffe058 if h_next else 0xc8daf0)
    text("NEXT", 286, 184, 0x8ea8c8, small=True)

    # Center Key Inspection Window
    ix, iy, iw, ih = 52, 146, 216, 60
    rect(ix, iy, iw, ih, 0x0e1420)
    draw_outline(ix, iy, iw, ih, 0xff5a66 if k["tried"] else 0x3a5274, 1)

    # Metallic keyring loop attached on left side of key head
    slide_dx = int(g.cycle_anim * 16.0)
    draw_ring(72 + slide_dx, 176, 14, 10, 0x9aa8bc)
    draw_ring(72 + slide_dx, 176, 13, 11, 0xd8e2f0)

    # Big Active Key (head on left, 4-notch blade on right, aligned visually under Lock Spec!)
    head_cx = 104 + slide_dx
    key_cy = 176
    draw_key_blade(head_cx + 12, key_cy, k["notches"], km[0], km[1], km[2], 0x0e1420, scale=1)
    draw_key_head(k["shape"], head_cx, key_cy, 15, km[0], km[1], km[2], 0x0e1420)

    # Pin alignment numbers 1-4 right under the 4 notches so comparison is effortless!
    for i in range(4):
        nx = head_cx + 12 + 12 + i * 20
        text(str(i + 1), nx + 4, 195, 0x627c9e, small=True)

    # Key number & shape tag in top-left of tray
    key_tag = "KEY #" + str(g.sel + 1) + "/" + str(len(g.keys)) + "  " + k["shape"]
    text(key_tag, ix + 8, iy + 4, 0xffe066, small=True)
    if k["tried"]:
        text("ALREADY TRIED", ix + iw - 58, iy + 4, 0xff5a66, small=True)

    # Bottom Keyring Selector Tabs (click any key directly!)
    n = len(g.keys)
    tab_w = 26
    gap = 4
    tot_w = n * tab_w + (n - 1) * gap
    sx = int((320 - tot_w) // 2)
    for i in range(n):
        ki = g.keys[i]
        tx = sx + i * (tab_w + gap)
        ty = 212
        is_sel = (i == g.sel)
        bg = 0x324c70 if is_sel else (0x2a141c if ki["tried"] else 0x1a2434)
        bd = 0xffe058 if is_sel else (0xc83e4c if ki["tried"] else 0x3c506e)
        rect(tx, ty, tab_w, 22, bg)
        draw_outline(tx, ty, tab_w, 22, bd, 2 if is_sel else 1)
        # Mini key color dot + number
        rect(tx + 4, ty + 4, 5, 5, ki["metal"][0])
        num_col = 0xff6e78 if ki["tried"] else (0xffffff if is_sel else 0xaec2dc)
        text(str(i + 1), tx + 13, ty + 4, num_col, small=True)
        # Tiny shape initial (R/S/D/C) or X if tried
        sub = "X" if ki["tried"] else ki["shape"][0]
        sub_col = 0xff4858 if ki["tried"] else 0x76d6ff
        text(sub, tx + 11, ty + 13, sub_col, small=True)


def draw_hud():
    now = t()

    # Screen border flashes
    if g.wrong_flash > 0.0:
        draw_outline(0, 0, 320, 240, 0xddff3844, 4)
    elif g.ok_flash > 0.0:
        draw_outline(0, 0, 320, 240, 0xdd52f29c, 4)

    # Top HUD bar
    rect(0, 0, 320, 20, 0x0d1320)
    rect(0, 19, 320, 1, 0x304868)
    shadow_text("LOCK " + str(g.lock_idx + 1) + "/" + str(TOTAL_LOCKS), 8, 4, 0x46c8ff)

    rem = max(0.0, TIME_LIMIT - g.elapsed)
    t_col = 0xff4858 if rem <= 8.0 else 0xffffff
    center_text("TIME " + fmt_time(g.elapsed) + "s", 4, t_col)

    w_str = "MISS:" + str(g.wrongs)
    shadow_text(w_str, 312 - len(w_str) * 7, 4, 0xff7a82 if g.wrongs > 0 else 0x9fb8d4)

    # Thin remaining-time bar
    frac = clamp(rem / TIME_LIMIT, 0.0, 1.0)
    rect(0, 18, int(320 * frac), 2, 0xff4858 if rem <= 8.0 else 0x46c8ff)

    # Sparks & popups
    for sp in g.sparks:
        rect(int(sp[0]), int(sp[1]), 2, 2, sp[4])
    for p in g.popups:
        shadow_text(p[0], int(p[1] - len(p[0]) * 3.5), int(p[2]), p[3])

    # Title Overlay
    if g.state == "title":
        rect(0, 0, 320, 240, 0x9a080e18)
        rect(26, 36, 268, 162, 0xe8101828)
        rect(26, 36, 268, 3, 0xffe058)
        rect(26, 196, 268, 2, 0x304868)
        center_text("HOUSE GAUNTLET - STAGE 1", 46, 0x46c8ff, small=True)
        center_text("HOUSE KEY", 60, 0xffe058)
        center_text("MATCH HEAD SHAPE + 4 NOTCHES", 86, 0xffffff, small=True)
        center_text("TO UNLOCK ALL 3 FRONT DOOR LOCKS!", 98, 0xc8daf0, small=True)
        rect(44, 114, 232, 34, 0x18253a)
        center_text("SCROLL / CLICK / A-D : CYCLE KEYS", 120, 0x9ec8e8, small=True)
        center_text("CLICK LOCK OR SPACE : TRY KEY", 134, 0x9ec8e8, small=True)
        pulse = (int(now * 3.0) % 2) == 0
        center_text("CLICK OR SPACE TO START", 162, 0x62f29c if pulse else 0x3ac272)
        if g.best_score > 0:
            center_text("BEST: " + str(g.best_score) + " (" + fmt_time(g.best_time) + "s)", 182, 0xffe058, small=True)

    # Game Over / Win Overlay
    elif g.state == "over":
        rect(0, 0, 320, 240, 0xb4080d16)
        rect(34, 34, 252, 166, 0xec101828)
        rect(34, 34, 252, 3, 0x62f29c if g.won else 0xff5a66)
        rect(34, 198, 252, 2, 0x304868)
        center_text("FRONT DOOR UNLOCKED!" if g.won else "LOCKED OUT!", 46, 0x62f29c if g.won else 0xff5a66)
        center_text("SCORE: " + str(g.score), 74, 0xffe058)
        center_text("TIME: " + fmt_time(g.elapsed) + "s", 96, 0xffffff)
        center_text("WRONG ATTEMPTS: " + str(g.wrongs), 114, 0xff7a82 if g.wrongs > 0 else 0x62f29c)
        if g.won and g.wrongs == 0:
            center_text("PERFECT LOCKSMITH! +300", 134, 0x46c8ff, small=True)
        if not challenge_mode():
            pulse = (int(now * 3.0) % 2) == 0
            center_text("CLICK OR SPACE TO PLAY AGAIN", 166, 0x62f29c if pulse else 0x3ac272)


def _draw():
    ox = int((rnd(2.0) - 1.0) * g.shake * 8.0) if g.shake > 0.01 else 0
    oy = int((rnd(2.0) - 1.0) * g.shake * 6.0) if g.shake > 0.01 else 0
    draw_door_backdrop(ox, oy)
    draw_lock_diagram(ox, oy)
    draw_brass_lock(ox, oy)
    draw_keyring_tray()
    draw_hud()
