# BEARD TRIMMER
# Match each client's exact requested beard style across 3 rounds!
#   Move scissors: Arrow Keys / WASD  (or Mouse)
#   Turn scissors: X / K / Q / E / Tab  (or Mouse Wheel / Right-Click)
#   Cut:           SPACE / Z / J  (or Left Click)
#   Finish round:  ENTER  (or click DONE) - faster accurate cuts earn bigger speed bonuses!
import math

COLS = 13
ROWS = 11
CELL_X = 0.125
CELL_Y = 0.115
BEARD_TOP_Y = 2.86
HEAD_Y = 2.74
HEAD_Z = 0.14
SCISSOR_Z = 0.96

BLADE_HALF_LEN = 0.255
BLADE_HALF_THICK = 0.072

CAM_X = 0.42
CAM_Y = 2.40
CAM_Z = 4.05
CAM_FOV = 46.0

DONE_BX = 230
DONE_BY = 186
DONE_BW = 84
DONE_BH = 22

# Unified Warm Vintage Barbershop Palette
UI_BG = 0x241915
UI_BRASS = 0xd4a44a
UI_CREAM = 0xf4ead6
UI_MUTED = 0xc2ae94
UI_GOLD = 0xf5cc62
UI_SAGE = 0x62b882
UI_RED = 0xd64a42
UI_BLUE = 0x5c82ab

# Full overgrown beard starting mask (13x11, 106 tufts)
BASE_MASK = [
    "##.........##",
    "###.......###",
    "###..###..###",
    "#############",
    "#####...#####",
    "#############",
    "#############",
    ".###########.",
    ".###########.",
    "..#########..",
    "...#######...",
]

# 3 Clients & exact requested beard styles (all subsets of BASE_MASK)
ROUNDS = [
    {
        "name": "LOU",
        "style": "THE GOATEE",
        "quote": "GIVE ME A CLEAN GOATEE!",
        "skin": 0xe4b28a,
        "skin_dark": 0xc28a62,
        "hair": 0x4d2c1b,
        "hair_hi": 0x6b4028,
        "hair_top": 0x422416,
        "collar": 0xb83a36,
        "accessory": "none",
        "pattern": [
            ".............",
            ".............",
            ".....###.....",
            "....#####....",
            "....#...#....",
            "....#####....",
            "....#####....",
            ".....###.....",
            ".............",
            ".............",
            ".............",
        ],
    },
    {
        "name": "BARNABY",
        "style": "MUTTON CHOPS",
        "quote": "BIG CHOPS! CLEAN CHIN!",
        "skin": 0xefc3a2,
        "skin_dark": 0xcc9774,
        "hair": 0xa84820,
        "hair_hi": 0xca6230,
        "hair_top": 0x943c18,
        "collar": 0x346b54,
        "accessory": "monocle",
        "pattern": [
            "##.........##",
            "###.......###",
            "###..###..###",
            "#############",
            "#####...#####",
            "####.....####",
            "###.......###",
            ".............",
            ".............",
            ".............",
            ".............",
        ],
    },
    {
        "name": "DUKE",
        "style": "ROYAL FORK",
        "quote": "CARVE ME THE ROYAL FORK!",
        "skin": 0xb67b54,
        "skin_dark": 0x905b38,
        "hair": 0x323640,
        "hair_hi": 0x7c8494,
        "hair_top": 0x262a32,
        "collar": 0x6e3d78,
        "accessory": "pompadour",
        "pattern": [
            ".............",
            ".............",
            ".....###.....",
            "..#########..",
            "....#...#....",
            "...#######...",
            "...#######...",
            "...###.###...",
            "...##...##...",
            "...##...##...",
            "....#...#....",
        ],
    },
]

OOPS_QUOTES = ["HEY! WATCH IT!", "MY BEARD!", "TOO CLOSE!", "CAREFUL!!"]


class Obj:
    pass


g = Obj()
g.best_total = 0


def grid_pos(r, c):
    wx = (c - 6) * CELL_X
    wy = BEARD_TOP_Y - r * CELL_Y
    curve = (wx * wx) * 0.28
    hang = max(0.0, (r - 5) * 0.015)
    wz = 0.78 - curve + hang
    return wx, wy, wz


def cell_hash(r, c):
    return ((r * 37 + c * 73 + r * c * 19) % 100) / 100.0


def fmt_sec(sec):
    tenths = int(round(sec * 10.0))
    return str(tenths // 10) + "." + str(tenths % 10) + "s"


def screen_to_scissor_plane(mx, my):
    dist = CAM_Z - SCISSOR_Z
    half_h = dist * math.tan(math.radians(CAM_FOV * 0.5))
    half_w = half_h * (320.0 / 240.0)
    wx = CAM_X + ((mx / 320.0) * 2.0 - 1.0) * half_w
    wy = CAM_Y + (1.0 - (my / 240.0) * 2.0) * half_h
    return wx, wy


def _init():
    clear_fx()
    stop_sounds()
    g.state = "title"  # title | intro | trim | reveal | summary
    g.poles = map_things("barberpole")
    g.chair = map_thing("chair")

    g.round_idx = 0
    g.round_results = []
    g.total_score = 0
    g.total_time = 0.0

    g.grid = []
    g.target = []
    g.falling = []

    g.sc_x = 0.55
    g.sc_y = 2.10
    g.sc_ang = 0.0
    g.snip_t = -10.0
    g.use_mouse = False
    g.last_mx = mouse_x()
    g.last_my = mouse_y()

    g.trim_time = 0.0
    g.snips = 0
    g.overcuts = 0
    g.flinch_t = -10.0
    g.oops_msg = ""
    g.oops_t = -10.0
    g.blink_next = t() + 2.2
    g.blink_end = 0.0

    g.phase_t = t()
    g.cur_result = None
    g.chair_rise = 0.0
    g.hover_done = False

    load_beard_for_round(0)
    music("barber_theme", 0.52)


def load_beard_for_round(idx):
    rd = ROUNDS[idx]
    g.grid = []
    g.target = []
    for r in range(ROWS):
        grow = []
        trow = []
        for c in range(COLS):
            grow.append(1 if BASE_MASK[r][c] == "#" else 0)
            trow.append(1 if rd["pattern"][r][c] == "#" else 0)
        g.grid.append(grow)
        g.target.append(trow)
    g.falling = []


def start_shift():
    clear_fx()
    g.round_idx = 0
    g.round_results = []
    g.total_score = 0
    g.total_time = 0.0
    start_round(0)


def start_round(idx):
    clear_fx()
    g.round_idx = idx
    load_beard_for_round(idx)
    g.state = "intro"
    g.phase_t = t()
    g.trim_time = 0.0
    g.snips = 0
    g.overcuts = 0
    g.flinch_t = -10.0
    g.oops_t = -10.0
    g.oops_msg = ""
    g.sc_x = 0.62
    g.sc_y = 2.05
    g.sc_ang = 0.0
    g.snip_t = -10.0
    g.chair_rise = 0.0
    g.cur_result = None
    sfx("bell", 0.85)


def tufts_under_blade():
    rad = math.radians(g.sc_ang)
    ux = math.cos(rad)
    uy = math.sin(rad)
    nx = -uy
    ny = ux
    hits = []
    for r in range(ROWS):
        for c in range(COLS):
            if g.grid[r][c] != 1:
                continue
            wx, wy, wz = grid_pos(r, c)
            dx = wx - g.sc_x
            dy = wy - g.sc_y
            along = abs(dx * ux + dy * uy)
            across = abs(dx * nx + dy * ny)
            if along <= BLADE_HALF_LEN and across <= BLADE_HALF_THICK:
                hits.append((r, c, wx, wy, wz))
    return hits


def perform_cut():
    g.snip_t = t()
    hits = tufts_under_blade()
    if len(hits) == 0:
        sfx("snip_empty", 0.60)
        return

    rd = ROUNDS[g.round_idx]
    g.snips += 1
    had_oops = False

    for r, c, wx, wy, wz in hits:
        g.grid[r][c] = 0
        p = Obj()
        p.x = wx
        p.y = wy
        p.z = wz + 0.04
        p.vx = (rnd(1) - 0.5) * 1.15
        p.vy = 0.35 + rnd(1) * 0.55
        p.vz = 0.35 + rnd(1) * 0.45
        p.rx = rnd(360)
        p.ry = rnd(360)
        p.rz = rnd(360)
        p.vrx = (rnd(1) - 0.5) * 520
        p.vry = (rnd(1) - 0.5) * 520
        p.col = rd["hair_hi"] if (r + c) % 3 == 0 else rd["hair"]
        p.life = 1.6
        g.falling.append(p)

        if g.target[r][c] == 1:
            had_oops = True
            g.overcuts += 1

    sfx("snip_blade", 0.88)
    sfx("snip_hair", 0.82)
    burst("hair_snip", g.sc_x, g.sc_y, SCISSOR_Z - 0.10, s=0.95)

    if had_oops:
        g.flinch_t = t()
        g.oops_t = t()
        g.oops_msg = OOPS_QUOTES[(g.overcuts - 1) % len(OOPS_QUOTES)]
        sfx("oops", 0.72)
        burst("oops_snip", g.sc_x, g.sc_y, SCISSOR_Z - 0.08, s=0.85)


def evaluate_round():
    need_cut = 0
    cut_ok = 0
    need_keep = 0
    keep_ok = 0
    missed = 0
    overcut = 0

    for r in range(ROWS):
        for c in range(COLS):
            if BASE_MASK[r][c] != "#":
                continue
            want = g.target[r][c]
            have = g.grid[r][c]
            if want == 0:
                need_cut += 1
                if have == 0:
                    cut_ok += 1
                else:
                    missed += 1
            else:
                need_keep += 1
                if have == 1:
                    keep_ok += 1
                else:
                    overcut += 1

    cut_acc = (cut_ok / need_cut) if need_cut > 0 else 1.0
    keep_acc = (keep_ok / need_keep) if need_keep > 0 else 1.0
    acc_ratio = cut_acc * keep_acc
    pct = int(round(acc_ratio * 100.0))

    # Accuracy points (0..1000) + Speed bonus (up to +300, faster is better & scaled by accuracy)
    acc_pts = pct * 10
    speed_factor = max(0.0, 1.0 - (g.trim_time / 45.0))
    speed_pts = int(round(300.0 * speed_factor * acc_ratio))
    pts = acc_pts + speed_pts

    if pct >= 95:
        grade = "S"
        col = UI_GOLD
        react = "MASTERPIECE! BEST CUT!"
        mood = "great"
    elif pct >= 82:
        grade = "A"
        col = UI_SAGE
        react = "SHARP! LOOKIN' FRESH!"
        mood = "happy"
    elif pct >= 65:
        grade = "B"
        col = UI_BLUE
        react = "NOT BAD... IT'LL GROW!"
        mood = "meh"
    elif pct >= 40:
        grade = "C"
        col = 0xe89448
        react = "DID YOU CLOSE YOUR EYES?!"
        mood = "upset"
    else:
        grade = "F"
        col = UI_RED
        if g.snips == 0:
            react = "YOU DIDN'T EVEN CUT IT!"
        else:
            react = "MY WIFE WILL KILL ME!!"
        mood = "horrified"

    res = Obj()
    res.name = ROUNDS[g.round_idx]["name"]
    res.style = ROUNDS[g.round_idx]["style"]
    res.pct = pct
    res.acc_pts = acc_pts
    res.speed_pts = speed_pts
    res.pts = pts
    res.time = g.trim_time
    res.grade = grade
    res.col = col
    res.react = react
    res.mood = mood
    res.cut_ok = cut_ok
    res.need_cut = need_cut
    res.keep_ok = keep_ok
    res.need_keep = need_keep
    res.missed = missed
    res.overcut = overcut

    g.cur_result = res
    g.round_results.append(res)
    g.total_score += pts
    g.total_time += g.trim_time
    if g.total_score > g.best_total:
        g.best_total = g.total_score

    g.state = "reveal"
    g.phase_t = t()

    if pct >= 82:
        sfx("good", 0.85)
        burst("sparkle", 0.0, 2.75, 0.9, s=1.15)
    elif pct >= 60:
        sfx("meh", 0.80)
    else:
        sfx("bad", 0.85)


def update_falling(d):
    keep = []
    for p in g.falling:
        p.life -= d
        if p.life <= 0:
            continue
        p.vy -= 6.8 * d
        p.x += p.vx * d
        p.y += p.vy * d
        p.z += p.vz * d
        p.rx += p.vrx * d
        p.ry += p.vry * d
        if p.y < 0.06:
            p.y = 0.06
            p.vy = -p.vy * 0.25
            p.vx *= 0.65
            p.vz *= 0.65
        keep.append(p)
    g.falling = keep


def _update():
    d = min(dt(), 0.05)
    now = t()

    if now >= g.blink_next:
        g.blink_end = now + 0.13
        g.blink_next = now + 2.4 + rnd(2.2)

    update_falling(d)

    mx = mouse_x()
    my = mouse_y()
    if abs(mx - g.last_mx) > 1.2 or abs(my - g.last_my) > 1.2:
        g.use_mouse = True
    g.last_mx = mx
    g.last_my = my

    g.hover_done = (
        mx >= DONE_BX and mx <= DONE_BX + DONE_BW
        and my >= DONE_BY and my <= DONE_BY + DONE_BH
    )

    if g.state == "title":
        if now - g.snip_t > 1.4:
            g.snip_t = now
        if btnp(4) or keyp("enter") or mouse_btnp(0):
            sfx("snip_blade", 0.85)
            start_shift()
        return

    if g.state == "intro":
        el = now - g.phase_t
        g.chair_rise = min(1.0, el / 0.55)
        if el > 1.85 or (el > 0.35 and (btnp(4) or keyp("enter") or mouse_btnp(0))):
            g.chair_rise = 1.0
            g.state = "trim"
            g.phase_t = now
        return

    if g.state == "trim":
        g.trim_time += d

        kx = (1.0 if btn(1) else 0.0) - (1.0 if btn(0) else 0.0)
        ky = (1.0 if btn(2) else 0.0) - (1.0 if btn(3) else 0.0)

        rot_speed = 135.0
        turned_step = False
        if btn(5):
            if kx != 0.0:
                g.sc_ang -= kx * rot_speed * d
            else:
                g.sc_ang -= rot_speed * d
        else:
            if kx != 0.0 or ky != 0.0:
                g.use_mouse = False
                move_speed = 1.65
                g.sc_x += kx * move_speed * d
                g.sc_y += ky * move_speed * d

        if mouse_btn(1):
            g.sc_ang -= rot_speed * d

        wh = mouse_wheel()
        if wh != 0.0:
            g.sc_ang += (15.0 if wh > 0 else -15.0)
            turned_step = True

        chars = key_chars()
        for ch in chars:
            if ch == "q" or ch == "Q":
                g.sc_ang += 15.0
                turned_step = True
            elif ch == "e" or ch == "E":
                g.sc_ang -= 15.0
                turned_step = True

        if keyp("tab"):
            g.sc_ang = round((g.sc_ang - 45.0) / 45.0) * 45.0
            turned_step = True

        if turned_step:
            sfx("turn", 0.35)

        while g.sc_ang >= 180.0:
            g.sc_ang -= 360.0
        while g.sc_ang < -180.0:
            g.sc_ang += 360.0

        if g.use_mouse and not g.hover_done:
            wx, wy = screen_to_scissor_plane(mx, my)
            g.sc_x = wx
            g.sc_y = wy

        g.sc_x = max(-1.05, min(1.05, g.sc_x))
        g.sc_y = max(1.48, min(3.12, g.sc_y))

        if now - g.phase_t > 0.35:
            if keyp("enter") or (g.hover_done and mouse_btnp(0)):
                evaluate_round()
                return

        if btnp(4) or (mouse_btnp(0) and not g.hover_done):
            perform_cut()
        return

    if g.state == "reveal":
        if now - g.phase_t > 0.65 and (btnp(4) or keyp("enter") or mouse_btnp(0)):
            if g.round_idx + 1 < len(ROUNDS):
                start_round(g.round_idx + 1)
            else:
                g.state = "summary"
                g.phase_t = now
                if g.total_score >= 2800:
                    sfx("good", 0.90)
                    burst("sparkle", 0.0, 2.75, 0.9, s=1.35)
                else:
                    sfx("bell", 0.80)
        return

    if g.state == "summary":
        if now - g.phase_t > 0.65 and (btnp(4) or keyp("enter") or mouse_btnp(0)):
            sfx("snip_blade", 0.85)
            start_shift()


# ---------------------------------------------------------------- 3D Draw

def draw_shop_props():
    now = t()
    for p in g.poles:
        model("barberpole", p.x, p.y, p.z, ry=p.yaw, anim="spin", t=now)
    if g.chair is not None:
        model("chair", g.chair.x, g.chair.y, g.chair.z, ry=g.chair.yaw)

    bottles = [
        (-4.6, 1.89, -5.05, 0x528f78),
        (-3.9, 1.89, -5.15, 0xa83a38),
        (-3.2, 1.89, -5.00, 0xc8923e),
        (3.2, 1.89, -5.05, 0x4b6e94),
        (3.9, 1.89, -5.12, 0xba7038),
        (4.6, 1.89, -5.02, 0x528f78),
        (-6.6, 3.54, -5.45, 0xa83a38),
        (-5.7, 3.54, -5.45, 0x4b6e94),
        (5.5, 3.54, -5.45, 0xc8923e),
        (6.4, 3.54, -5.45, 0x528f78),
    ]
    for bx, by, bz, bcol in bottles:
        model("bottle", bx, by, bz, s=0.95, color=bcol)

    cube(0.0, 6.28, -5.85, 5.4, 0.62, 0.16, 0x44271b, tex="wood")
    cube(0.0, 6.28, -5.75, 5.0, 0.44, 0.08, 0xe8dcc4)


def draw_client(rd, hover_set):
    now = t()
    rise = 1.0 if g.state != "intro" else (1.0 - (1.0 - g.chair_rise) * (1.0 - g.chair_rise))
    y_off = (1.0 - rise) * -1.15
    breath = math.sin(now * 2.1) * 0.014
    flinch = max(0.0, 1.0 - (now - g.flinch_t) * 4.5)

    head_y = HEAD_Y + y_off + breath
    head_z = HEAD_Z - flinch * 0.14
    head_ry = 0.0
    if g.state == "reveal":
        head_ry = math.sin((now - g.phase_t) * 2.4) * 14.0
    elif g.state == "title":
        head_ry = math.sin(now * 1.1) * 8.0

    # Draped barber cape over torso & shoulders
    cube(0.0, 1.56 + y_off, 0.06, 1.85, 1.05, 1.18, 0xffffff, tex="cape")
    cube(0.0, 1.98 + y_off, 0.12, 1.50, 0.34, 1.02, 0xffffff, tex="cape")
    cyl(0.0, 2.02 + y_off, 0.10, 0.42, 0.14, 0xf2e8d4)
    cyl(0.0, 2.08 + y_off, 0.10, 0.31, 0.18, rd["collar"])
    cyl(0.0, 2.12 + y_off, 0.12, 0.25, 0.30, rd["skin_dark"])

    ry_rad = math.radians(head_ry)
    cr = math.cos(ry_rad)
    sr = math.sin(ry_rad)

    def face_pt(lx, ly, lz):
        wx = lx * cr - lz * sr
        wz = lx * sr + lz * cr
        return wx, head_y + ly, head_z + wz

    # Main head + ears
    cube(0.0, head_y, head_z, 1.24, 1.38, 1.08, rd["skin"], ry=head_ry)
    ex, ey, ez = face_pt(-0.66, 0.02, -0.02)
    cube(ex, ey, ez, 0.16, 0.34, 0.22, rd["skin_dark"], ry=head_ry)
    ex, ey, ez = face_pt(0.66, 0.02, -0.02)
    cube(ex, ey, ez, 0.16, 0.34, 0.22, rd["skin_dark"], ry=head_ry)

    # Top hair
    hx, hy, hz = face_pt(0.0, 0.72, -0.02)
    cube(hx, hy, hz, 1.32, 0.28, 1.16, rd["hair_top"], ry=head_ry, tex="hair")
    if rd["accessory"] == "pompadour":
        px, py, pz = face_pt(0.0, 0.90, 0.18)
        cube(px, py, pz, 1.12, 0.26, 0.96, rd["hair_top"], rx=-12, ry=head_ry, tex="hair")
        px, py, pz = face_pt(0.18, 0.88, 0.56)
        cube(px, py, pz, 0.28, 0.14, 0.22, rd["hair_hi"], ry=head_ry, tex="hair")
    else:
        px, py, pz = face_pt(-0.18, 0.84, 0.18)
        cube(px, py, pz, 0.84, 0.16, 0.82, rd["hair_top"], ry=head_ry, tex="hair")

    # Expressions
    sdx = g.sc_x
    sdy = g.sc_y - (HEAD_Y - 0.30)
    sc_dist = math.sqrt(sdx * sdx + sdy * sdy)
    nervous = (g.state == "trim" and sc_dist < 0.78)
    shocked = (flinch > 0.05) or (g.state == "reveal" and g.cur_result is not None and g.cur_result.mood in ("upset", "horrified"))
    happy = (g.state == "reveal" and g.cur_result is not None and g.cur_result.mood in ("great", "happy"))
    blinking = (now < g.blink_end) and not shocked

    look_x = 0.0
    look_y = 0.0
    if g.state == "trim":
        look_x = max(-0.045, min(0.045, g.sc_x * 0.055))
        look_y = max(-0.04, min(0.035, (g.sc_y - 2.95) * 0.04))

    for side in (-1, 1):
        lx = side * 0.26
        ly = 0.24
        lz = 0.565
        if blinking:
            px, py, pz = face_pt(lx, ly, lz + 0.015)
            cube(px, py, pz, 0.22, 0.035, 0.04, 0x241816, ry=head_ry)
        else:
            eh = 0.21 if shocked else 0.16
            px, py, pz = face_pt(lx, ly, lz)
            cube(px, py, pz, 0.22, eh, 0.045, 0xf8f4ea, ry=head_ry)
            ps = 0.065 if shocked else 0.09
            px, py, pz = face_pt(lx + look_x, ly + look_y, lz + 0.028)
            cube(px, py, pz, ps, ps, 0.035, 0x1e1a18, ry=head_ry)

        brow_y = ly + 0.16 + (0.05 if shocked else (0.025 if nervous else 0.0))
        brow_rz = 0.0
        if shocked:
            brow_rz = -side * 16.0
        elif happy:
            brow_rz = -side * 8.0
        elif nervous:
            brow_rz = side * 8.0
        px, py, pz = face_pt(lx, brow_y, lz + 0.03)
        cube(px, py, pz, 0.28, 0.065, 0.06, rd["hair_top"], ry=head_ry, rz=brow_rz)

    if rd["accessory"] == "monocle":
        mx, my, mz = face_pt(0.26, 0.24, 0.605)
        cube(mx, my + 0.13, mz, 0.28, 0.03, 0.03, 0xd8a846, ry=head_ry)
        cube(mx, my - 0.13, mz, 0.28, 0.03, 0.03, 0xd8a846, ry=head_ry)
        cube(mx + 0.13, my, mz, 0.03, 0.28, 0.03, 0xd8a846, ry=head_ry)
        cube(mx - 0.13, my, mz, 0.03, 0.28, 0.03, 0xd8a846, ry=head_ry)

    nx, ny, nz = face_pt(0.0, 0.02, 0.62)
    cube(nx, ny, nz, 0.18, 0.22, 0.22, rd["skin_dark"], ry=head_ry)

    mx, my, mz = face_pt(0.0, -0.34, 0.575)
    if shocked:
        cube(mx, my, mz, 0.16, 0.14, 0.05, 0x3b1218, ry=head_ry)
    elif happy:
        cube(mx, my, mz, 0.30, 0.08, 0.05, 0xf8f4e8, ry=head_ry)
        cube(mx, my - 0.03, mz - 0.005, 0.32, 0.03, 0.04, 0x6e242a, ry=head_ry)
    elif nervous:
        cube(mx, my, mz, 0.20, 0.05, 0.05, 0x5c2426, ry=head_ry)
    else:
        cube(mx, my, mz, 0.26, 0.045, 0.05, 0x6c2c2c, ry=head_ry)

    # Sculpted 3D Beard Tufts
    for r in range(ROWS):
        for c in range(COLS):
            if g.grid[r][c] != 1:
                continue
            wx, wy, wz = grid_pos(r, c)
            hval = cell_hash(r, c)
            lx = wx
            ly = wy - HEAD_Y
            lz = wz - HEAD_Z
            bx, by, bz = face_pt(lx, ly, lz)

            in_blade = (r, c) in hover_set
            sx = CELL_X * (1.06 + (hval - 0.5) * 0.16)
            sy = CELL_Y * (1.08 + (hval - 0.5) * 0.16)
            sz = 0.17 + (0.04 if r >= 6 else 0.0) + (hval * 0.04)

            if in_blade:
                col = 0xe8d098
                bz += 0.03
                bx += math.sin(now * 42.0 + r * 3 + c) * 0.011
            else:
                col = rd["hair_hi"] if hval > 0.66 else rd["hair"]

            cube(bx, by, bz, sx, sy, sz, col, ry=head_ry, rz=(hval - 0.5) * 10.0, tex="hair")


def draw_falling_hair():
    for p in g.falling:
        cube(p.x, p.y, p.z, 0.11, 0.10, 0.10, p.col, rx=p.rx, ry=p.ry, rz=p.rz, tex="hair")


def draw_scissors():
    now = t()
    ang = g.sc_ang
    cx = g.sc_x
    cy = g.sc_y
    cz = SCISSOR_Z

    if g.state == "title":
        cx = 0.72 + math.sin(now * 1.4) * 0.18
        cy = 2.02 + math.cos(now * 1.9) * 0.12
        ang = -25.0 + math.sin(now * 0.9) * 28.0

    el = now - g.snip_t
    if el < 0.055:
        open_deg = 17.0 * (1.0 - el / 0.055)
    elif el < 0.18:
        open_deg = 17.0 * ((el - 0.055) / 0.125)
    else:
        open_deg = 17.0

    rad = math.radians(ang)
    ux = math.cos(rad)
    uy = math.sin(rad)

    piv_dist = 0.34
    px = cx - ux * piv_dist
    py = cy - uy * piv_dist

    if g.state == "trim":
        guide_col = 0xffffff if el < 0.09 else UI_CREAM
        cube(cx, cy, cz - 0.04, BLADE_HALF_LEN * 2.0, 0.014, 0.012, guide_col, rz=ang)
        for sgn in (-1.0, 1.0):
            tx = cx + ux * BLADE_HALF_LEN * sgn
            ty = cy + uy * BLADE_HALF_LEN * sgn
            cube(tx, ty, cz - 0.035, 0.018, 0.075, 0.014, guide_col, rz=ang)

    for side in (-1.0, 1.0):
        ba = ang + side * open_deg
        brad = math.radians(ba)
        bux = math.cos(brad)
        buy = math.sin(brad)
        bnx = -buy
        bny = bux
        bz = cz + side * 0.016

        bx1 = px + bux * 0.24 + bnx * (side * 0.018)
        by1 = py + buy * 0.24 + bny * (side * 0.018)
        cube(bx1, by1, bz, 0.44, 0.055, 0.020, 0xdce0e2, rz=ba, tex="metal")

        bx2 = px + bux * 0.51 + bnx * (side * 0.006)
        by2 = py + buy * 0.51 + bny * (side * 0.006)
        cube(bx2, by2, bz, 0.22, 0.030, 0.016, 0xf2f0ea, rz=ba, tex="metal")

        hx = px - bux * 0.20 - bnx * (side * 0.035)
        hy = py - buy * 0.20 - bny * (side * 0.035)
        cube(hx, hy, bz, 0.36, 0.042, 0.022, 0xb8b6b0, rz=ba, tex="metal")

        rx = px - bux * 0.43 - bnx * (side * 0.095)
        ry = py - buy * 0.43 - bny * (side * 0.095)
        ring_col = 0xb43834 if side > 0 else 0xd4a242
        cube(rx + bux * 0.08, ry + buy * 0.08, bz, 0.036, 0.15, 0.028, ring_col, rz=ba)
        cube(rx - bux * 0.08, ry - buy * 0.08, bz, 0.036, 0.15, 0.028, ring_col, rz=ba)
        cube(rx + bnx * 0.065, ry + bny * 0.065, bz, 0.18, 0.034, 0.028, ring_col, rz=ba)
        cube(rx - bnx * 0.065, ry - bny * 0.065, bz, 0.18, 0.034, 0.028, ring_col, rz=ba)

    cube(px, py, cz + 0.032, 0.055, 0.055, 0.045, 0xd8a846, rz=ang)


# ---------------------------------------------------------------- 2D HUD

def ctext(s, y, col, cx=160):
    x = cx - len(s) * 7 // 2
    text(s, x + 1, y + 1, 0x160f0c)
    text(s, x, y, col)


def draw_reference_polaroid(rd, show_diff=False):
    px = 228
    py = 26
    pw = 88
    ph = 112

    rect(px + 2, py + 2, pw, ph, 0x18100d)
    rect(px, py, pw, ph, 0xf2e7d2)
    rect(px + pw // 2 - 3, py - 4, 6, 6, 0xb83834)
    rect(px + pw // 2 - 1, py - 2, 2, 2, 0xf0a898)

    ix = px + 6
    iy = py + 15
    iw = pw - 12
    ih = 76
    rect(ix, iy, iw, ih, 0x353c3a)
    hdr = "RESULT DIFF" if show_diff else "WANTED CUT"
    text(hdr, px + pw // 2 - len(hdr) * 7 // 2, py + 3, 0x382820)

    cell = 4
    gx0 = ix + (iw - COLS * cell) // 2
    gy0 = iy + 20

    rect(gx0 + 1 * cell, gy0 - 12, 11 * cell, 40, rd["skin"])
    rect(gx0 + 1 * cell, gy0 - 16, 11 * cell, 7, rd["hair_top"])
    rect(gx0 + 3 * cell + 1, gy0 - 4, 5, 4, 0xf8f4ea)
    rect(gx0 + 3 * cell + 3, gy0 - 3, 2, 2, 0x1e1816)
    rect(gx0 + 8 * cell + 2, gy0 - 4, 5, 4, 0xf8f4ea)
    rect(gx0 + 8 * cell + 4, gy0 - 3, 2, 2, 0x1e1816)
    rect(gx0 + 6 * cell, gy0 + 1, 4, 6, rd["skin_dark"])
    rect(gx0 + 5 * cell + 2, gy0 + 4 * cell + 1, 8, 2, 0x6e2c2c)

    for r in range(ROWS):
        for c in range(COLS):
            if BASE_MASK[r][c] != "#":
                continue
            bx = gx0 + c * cell
            by = gy0 + r * cell
            want = g.target[r][c]
            have = g.grid[r][c]
            if show_diff:
                if want == 1 and have == 1:
                    rect(bx, by, cell, cell, UI_SAGE)
                elif want == 1 and have == 0:
                    rect(bx, by, cell, cell, UI_RED)
                elif want == 0 and have == 1:
                    rect(bx, by, cell, cell, UI_GOLD)
            else:
                if want == 1:
                    col = rd["hair_hi"] if (r + c) % 3 == 0 else rd["hair"]
                    rect(bx, by, cell, cell, col)

    caption = rd["style"]
    cx = px + pw // 2
    x = cx - len(caption) * 7 // 2
    text(caption, x, py + ph - 16, 0x382820)


def draw_trim_hud(rd):
    now = t()
    # Top-left mahogany & brass Round / Score / Elapsed Time plaque
    rect(4, 4, 174, 30, UI_BG)
    rect(4, 33, 174, 2, UI_BRASS)
    text("R" + str(g.round_idx + 1) + "/3 " + rd["name"] + "  PTS " + str(g.total_score), 9, 6, UI_GOLD)
    text("TIME " + fmt_sec(g.trim_time) + "  SNIPS " + str(g.snips), 9, 19, UI_CREAM)

    # Reference Polaroid pinned on the right
    draw_reference_polaroid(rd, show_diff=False)

    # Angle plaque below Polaroid
    rect(230, 146, 84, 32, UI_BG)
    rect(230, 177, 84, 2, UI_BRASS)
    ang_i = int(round(g.sc_ang))
    text("ANGLE", 236, 149, UI_MUTED)
    text(str(ang_i) + " DEG", 236, 162, UI_CREAM)

    # Clickable DONE button
    bcol = 0x458a66 if g.hover_done else 0x2f6449
    border = UI_GOLD if g.hover_done else UI_BRASS
    rect(DONE_BX, DONE_BY, DONE_BW, DONE_BH, bcol)
    rect(DONE_BX, DONE_BY, DONE_BW, 2, border)
    rect(DONE_BX, DONE_BY + DONE_BH - 2, DONE_BW, 2, border)
    ctext("DONE [ENT]", DONE_BY + 5, UI_CREAM, DONE_BX + DONE_BW // 2)

    # Client yelp bubble if you accidentally nicked wanted hair
    if g.oops_msg and now - g.oops_t < 1.15:
        bw = len(g.oops_msg) * 7 + 14
        bx = 118 - bw // 2
        rect(bx, 40, bw, 18, 0x5c1e1c)
        rect(bx, 57, bw, 2, UI_RED)
        ctext(g.oops_msg, 43, UI_CREAM, 118)

    # Bottom crisp 1-line controls strip
    rect(0, 224, 320, 16, 0x1c1310)
    rect(0, 224, 320, 1, 0x5c4230)
    text("MOVE:WASD/MSE TURN:X/Q/E/WHL CUT:SPC/CLK", 8, 227, UI_MUTED)


def draw_intro_overlay(rd):
    draw_reference_polaroid(rd, show_diff=False)
    rect(12, 166, 208, 54, UI_BG)
    rect(12, 166, 208, 2, UI_BRASS)
    rect(12, 218, 208, 2, UI_BRASS)
    ctext("ROUND " + str(g.round_idx + 1) + " OF 3  -  " + rd["name"], 173, UI_GOLD, 116)
    ctext(rd["quote"], 190, UI_CREAM, 116)
    ctext("MATCH IT CLOSE & FAST!", 204, UI_SAGE, 116)


def draw_reveal_overlay(rd):
    res = g.cur_result
    draw_reference_polaroid(rd, show_diff=True)

    rect(228, 142, 88, 42, UI_BG)
    rect(228, 183, 88, 1, UI_BRASS)
    rect(234, 147, 6, 6, UI_SAGE)
    text("MATCH", 244, 145, UI_SAGE)
    rect(234, 159, 6, 6, UI_GOLD)
    text("MISSED", 244, 157, UI_GOLD)
    rect(234, 171, 6, 6, UI_RED)
    text("OVERCUT", 244, 169, UI_RED)

    rect(6, 144, 216, 88, UI_BG)
    rect(6, 144, 216, 2, res.col)
    rect(6, 230, 216, 2, res.col)

    ctext("\"" + res.react + "\"", 150, UI_CREAM, 114)
    ctext("MATCH " + str(res.pct) + "% [" + res.grade + "]   TIME " + fmt_sec(res.time), 166, res.col, 114)
    ctext("ACC +" + str(res.acc_pts) + "   SPEED +" + str(res.speed_pts), 182, UI_GOLD, 114)
    ctext("ROUND +" + str(res.pts) + "   TOTAL " + str(g.total_score), 198, UI_MUTED, 114)

    if t() - g.phase_t > 0.65 and int(t() * 2.5) % 2 == 0:
        nxt = "NEXT CLIENT [SPACE/CLICK]" if g.round_idx + 1 < len(ROUNDS) else "FINAL RESULTS [SPACE/CLICK]"
        ctext(nxt, 215, UI_SAGE, 114)


def draw_summary_overlay():
    avg = int(round((g.round_results[0].pct + g.round_results[1].pct + g.round_results[2].pct) / 3.0)) if len(g.round_results) == 3 else 0
    if g.total_score >= 3300:
        title = "S - LEGENDARY BARBER!"
        tcol = UI_GOLD
    elif g.total_score >= 2700:
        title = "A - MASTER BARBER!"
        tcol = UI_SAGE
    elif g.total_score >= 2100:
        title = "B - NEIGHBORHOOD PRO"
        tcol = UI_BLUE
    elif g.total_score >= 1350:
        title = "C - SHAKY APPRENTICE"
        tcol = 0xe89448
    else:
        title = "F - LICENSE REVOKED!"
        tcol = UI_RED

    rect(26, 22, 268, 196, UI_BG)
    rect(26, 22, 268, 3, UI_BRASS)
    rect(26, 215, 268, 3, UI_BRASS)

    ctext("SHIFT COMPLETE!", 32, UI_GOLD)
    ctext(title, 49, tcol)

    y = 74
    for i, r in enumerate(g.round_results):
        line = str(i + 1) + ". " + r.name + " (" + fmt_sec(r.time) + ")"
        text(line, 38, y, UI_CREAM)
        stat = str(r.pct) + "% +" + str(r.pts)
        text(stat, 282 - len(stat) * 7, y, r.col)
        y += 20

    rect(38, 140, 244, 1, 0x6b4e38)
    ctext("FINAL SCORE: " + str(g.total_score) + "   BEST: " + str(g.best_total), 150, UI_GOLD)
    ctext("AVG MATCH: " + str(avg) + "%   TIME: " + fmt_sec(g.total_time), 168, UI_CREAM)

    if t() - g.phase_t > 0.65 and int(t() * 2.5) % 2 == 0:
        ctext("PRESS SPACE OR CLICK TO PLAY AGAIN", 194, UI_SAGE)


def _draw():
    map_draw()
    now = t()

    if g.state == "title":
        sway = math.sin(now * 0.65) * 0.55
        cam(1.15 + sway, 2.75, 4.35, 0.0, 2.38, 0.14, 48)
    else:
        cam(CAM_X, CAM_Y, CAM_Z, CAM_X, CAM_Y, 0.14, CAM_FOV)

    draw_shop_props()

    rd = ROUNDS[g.round_idx]
    hover_set = set()
    if g.state == "trim":
        for r, c, _, _, _ in tufts_under_blade():
            hover_set.add((r, c))

    draw_client(rd, hover_set)
    draw_falling_hair()

    if g.state in ("title", "trim"):
        draw_scissors()

    if g.state == "title":
        rect(54, 14, 212, 34, UI_BG)
        rect(54, 14, 212, 2, 0xc83a36)
        rect(54, 46, 212, 2, UI_BRASS)
        ctext("BEARD TRIMMER", 20, UI_GOLD)
        ctext("BUILT BY DINGLE", 33, UI_CREAM)

        rect(14, 160, 292, 68, UI_BG)
        rect(14, 160, 292, 2, UI_BRASS)
        rect(14, 226, 292, 2, UI_BRASS)
        ctext("MATCH EACH CLIENT'S BEARD STYLE!", 168, UI_CREAM)
        ctext("3 ROUNDS - CLOSER & FASTER SCORES MORE!", 183, UI_SAGE)
        if g.best_total > 0:
            ctext("BEST SHIFT: " + str(g.best_total), 197, UI_MUTED)
        if int(now * 2.5) % 2 == 0:
            ctext("PRESS SPACE OR CLICK TO OPEN SHOP", 210, UI_GOLD)
        return

    if g.state == "intro":
        draw_intro_overlay(rd)
        return

    if g.state == "trim":
        draw_trim_hud(rd)
        return

    if g.state == "reveal":
        draw_reveal_overlay(rd)
        return

    if g.state == "summary":
        draw_summary_overlay()
