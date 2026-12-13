# BEARD TRIMMER
# Match each client's exact requested beard style across 3 rounds!
#   Move scissors: Arrow Keys / WASD  (or Mouse)
#   Turn scissors: X / K / Q / E / Tab  (or Mouse Wheel / Right-Click)
#   Cut:           SPACE / Z / J  (or Left Click)
#   Finish round:  ENTER  (or click DONE) - faster accurate cuts earn bigger speed bonuses!
import math
from pyx_ui import ui_verb_flash
from pyx_score import clamp, fmt_detail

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

CAM_X = 0.30
CAM_Y = 2.42
CAM_Z = 4.05
CAM_FOV = 46.0

DONE_BX = 238
DONE_BY = 216
DONE_BW = 78
DONE_BH = 20
SPIN_DUR = 0.68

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

# 8 Distinct Barbershop Clients with high-contrast hair & Polaroid studio backdrops
CLIENTS = [
    {
        "name": "LOU",
        "skin": 0xe4b28a,
        "skin_dark": 0xc28a62,
        "hair": 0x54311d,
        "hair_hi": 0x6e432a,
        "hair_top": 0x452616,
        "collar": 0xb83a36,
        "hair_style": "part",
        "accessory": "none",
        "photo_bg": 0xb4c0b4,
    },
    {
        "name": "BARNABY",
        "skin": 0xefc3a2,
        "skin_dark": 0xcc9774,
        "hair": 0xa84820,
        "hair_hi": 0xc75e2e,
        "hair_top": 0x943c18,
        "collar": 0x346b54,
        "hair_style": "part",
        "accessory": "monocle",
        "photo_bg": 0xb4c0b4,
    },
    {
        "name": "DUKE",
        "skin": 0xb67b54,
        "skin_dark": 0x905b38,
        "hair": 0x3a261c,
        "hair_hi": 0x56392a,
        "hair_top": 0x2e1e16,
        "collar": 0x6e3d78,
        "hair_style": "pompadour",
        "accessory": "none",
        "photo_bg": 0xbbc4b8,
    },
    {
        "name": "OTTO",
        "skin": 0xf0c29c,
        "skin_dark": 0xcf9972,
        "hair": 0xd8a846,
        "hair_hi": 0xecc064,
        "hair_top": 0xc49436,
        "collar": 0x385884,
        "hair_style": "part",
        "accessory": "glasses",
        "photo_bg": 0x362b28,
    },
    {
        "name": "RICO",
        "skin": 0xd69f76,
        "skin_dark": 0xb37c54,
        "hair": 0x2a201c,
        "hair_hi": 0x42332d,
        "hair_top": 0x221a16,
        "collar": 0x2f756e,
        "hair_style": "flattop",
        "accessory": "none",
        "photo_bg": 0xbfc8bc,
    },
    {
        "name": "GUS",
        "skin": 0xf2c5a8,
        "skin_dark": 0xd19b7a,
        "hair": 0xc25b28,
        "hair_hi": 0xdc733a,
        "hair_top": 0xad4c1e,
        "collar": 0xb58832,
        "hair_style": "curly",
        "accessory": "none",
        "photo_bg": 0xb2beb2,
    },
    {
        "name": "WALTER",
        "skin": 0xc78d66,
        "skin_dark": 0xa16a46,
        "hair": 0xe2dac8,
        "hair_hi": 0xf2ece0,
        "hair_top": 0xd2c9b6,
        "collar": 0x8f3438,
        "hair_style": "part",
        "accessory": "glasses",
        "photo_bg": 0x352b28,
    },
    {
        "name": "MARCO",
        "skin": 0xe2ae86,
        "skin_dark": 0xbe875e,
        "hair": 0x6e4528,
        "hair_hi": 0x8a5b38,
        "hair_top": 0x5c381f,
        "collar": 0x486e46,
        "hair_style": "pompadour",
        "accessory": "monocle",
        "photo_bg": 0xb6c2b4,
    },
]

# 14 Distinct Beard Styles across 3 escalating tiers (4 + 5 + 5 = 14 styles!)
STYLES_TIER_1 = [
    {
        "style": "THE GOATEE",
        "quote": "GIVE ME A CLEAN GOATEE!",
        "mirrorable": False,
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
        "style": "HANDLEBAR",
        "quote": "JUST A BIG HANDLEBAR!",
        "mirrorable": False,
        "pattern": [
            ".............",
            ".............",
            ".....###.....",
            ".###########.",
            ".##.......##.",
            ".............",
            ".............",
            ".............",
            ".............",
            ".............",
            ".............",
        ],
    },
    {
        "style": "CHIN STRAP",
        "quote": "A CRISP CHIN STRAP!",
        "mirrorable": False,
        "pattern": [
            "##.........##",
            "##.........##",
            "##.........##",
            "##.........##",
            "##.........##",
            "###.......###",
            "#############",
            "..#########..",
            ".............",
            ".............",
            ".............",
        ],
    },
    {
        "style": "SHORT BOXED",
        "quote": "KEEP IT NEAT & BOXED!",
        "mirrorable": False,
        "pattern": [
            "##.........##",
            "###.......###",
            "###..###..###",
            "#############",
            "#####...#####",
            "#############",
            ".###########.",
            "...#######...",
            ".............",
            ".............",
            ".............",
        ],
    },
]

STYLES_TIER_2 = [
    {
        "style": "MUTTON CHOPS",
        "quote": "BIG CHOPS! CLEAN CHIN!",
        "mirrorable": False,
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
        "style": "THE ANCHOR",
        "quote": "SCULPT ME THE ANCHOR!",
        "mirrorable": False,
        "pattern": [
            ".............",
            ".............",
            ".....###.....",
            "...#######...",
            ".............",
            "......#......",
            "...#######...",
            "....#####....",
            ".....###.....",
            "......#......",
            ".............",
        ],
    },
    {
        "style": "DUCKTAIL",
        "quote": "TAPER IT TO A POINT!",
        "mirrorable": False,
        "pattern": [
            "##.........##",
            "##.........##",
            "##...###...##",
            "#############",
            "####.....####",
            ".###########.",
            "..#########..",
            "...#######...",
            "....#####....",
            ".....###.....",
            "......#......",
        ],
    },
    {
        "style": "VAN DYKE",
        "quote": "A DAPPER VAN DYKE!",
        "mirrorable": False,
        "pattern": [
            ".............",
            ".............",
            ".....###.....",
            "..#########..",
            ".............",
            ".....###.....",
            "....#####....",
            "....#####....",
            ".....###.....",
            "......#......",
            ".............",
        ],
    },
    {
        "style": "SIDE CHOPS",
        "quote": "GIANT CHOPS, NO STACHE!",
        "mirrorable": False,
        "pattern": [
            "##.........##",
            "###.......###",
            "###.......###",
            "####.....####",
            "#####...#####",
            "#####...#####",
            "####.....####",
            ".##.......##.",
            ".............",
            ".............",
            ".............",
        ],
    },
]

STYLES_TIER_3 = [
    {
        "style": "ROYAL FORK",
        "quote": "CARVE THE ROYAL FORK!",
        "mirrorable": False,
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
    {
        "style": "THE PHARAOH",
        "quote": "A ROYAL PHARAOH CUT!",
        "mirrorable": False,
        "pattern": [
            ".............",
            ".............",
            ".....###.....",
            "...#######...",
            ".............",
            ".....###.....",
            ".....###.....",
            ".....###.....",
            ".....###.....",
            ".....###.....",
            ".....###.....",
        ],
    },
    {
        "style": "THE TRIDENT",
        "quote": "GIVE ME THREE PRONGS!",
        "mirrorable": False,
        "pattern": [
            ".............",
            ".............",
            ".....###.....",
            "..#########..",
            "...##...##...",
            "..#########..",
            "..#########..",
            "..##.###.##..",
            "..##.###.##..",
            "..##..#..##..",
            "...#..#..#...",
        ],
    },
    {
        "style": "THE SLANT",
        "quote": "A BOLD DIAGONAL CUT!",
        "mirrorable": True,
        "pattern": [
            "##...........",
            "###..........",
            "###..##......",
            "########.....",
            "#####........",
            "#########....",
            "##########...",
            ".##########..",
            "..#########..",
            "...########..",
            "....######...",
        ],
    },
    {
        "style": "HALF-N-HALF",
        "quote": "SHAVE JUST ONE HALF!",
        "mirrorable": True,
        "pattern": [
            "##...........",
            "###..........",
            "###..##......",
            "#######......",
            "#####........",
            "#######......",
            "#######......",
            ".######......",
            ".######......",
            "..#####......",
            "...####......",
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


def pick_one(items):
    return items[int(rnd(len(items)))]


def mirror_pattern(pat):
    out = []
    for row in pat:
        rev = ""
        for i in range(len(row) - 1, -1, -1):
            rev += row[i]
        out.append(rev)
    return out


def build_shift_rounds():
    # Pick 3 unique clients and 1 random style from each escalating tier
    pool = []
    for cl in CLIENTS:
        pool.append(cl)
    chosen_clients = []
    for _ in range(3):
        idx = int(rnd(len(pool)))
        chosen_clients.append(pool[idx])
        pool.pop(idx)

    tiers = [STYLES_TIER_1, STYLES_TIER_2, STYLES_TIER_3]
    rounds = []
    for i in range(3):
        cl = chosen_clients[i]
        st = pick_one(tiers[i])
        pat = st["pattern"]
        if st["mirrorable"] and rnd(1) < 0.5:
            pat = mirror_pattern(pat)
        rd = {
            "name": cl["name"],
            "skin": cl["skin"],
            "skin_dark": cl["skin_dark"],
            "hair": cl["hair"],
            "hair_hi": cl["hair_hi"],
            "hair_top": cl["hair_top"],
            "collar": cl["collar"],
            "hair_style": cl["hair_style"],
            "accessory": cl["accessory"],
            "photo_bg": cl["photo_bg"],
            "style": st["style"],
            "quote": st["quote"],
            "pattern": pat,
        }
        rounds.append(rd)
    return rounds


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

    g.rounds = build_shift_rounds()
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
    g.verb_t = 0.0
    g.cur_result = None
    g.chair_rise = 0.0
    g.hover_done = False
    g.hover_mirror = False
    g.reveal_reacted = False

    load_beard_for_round(0)
    music("barber_theme", 0.52)
    if challenge_mode():
        start_shift()
        g.state = "verb"
        g.verb_t = 0.0
        g.chair_rise = 1.0


def load_beard_for_round(idx):
    rd = g.rounds[idx]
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
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.rounds = build_shift_rounds()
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
    g.reveal_reacted = False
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

    rd = g.rounds[g.round_idx]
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

    rd = g.rounds[g.round_idx]
    res = Obj()
    res.name = rd["name"]
    res.style = rd["style"]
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
    g.reveal_reacted = False
    sfx("chair_spin", 0.85)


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
    g.hover_mirror = False
    hover_finish = g.hover_done

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "intro"
            g.phase_t = now
        return

    if g.state == "title":
        if now - g.snip_t > 1.4:
            g.snip_t = now
        if btnp(4) or keyp("enter") or mouse_btnp(0):
            sfx("snip_blade", 0.85)
            start_shift()
        return

    if g.state == "verb":
        ui_verb_flash("TRIM IT!", "MATCH THE CLIENT'S BEARD STYLE!", g.verb_t / 0.9, 0xffe058)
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

        if g.use_mouse and not hover_finish:
            wx, wy = screen_to_scissor_plane(mx, my)
            g.sc_x = wx
            g.sc_y = wy

        g.sc_x = max(-1.05, min(1.05, g.sc_x))
        g.sc_y = max(1.48, min(3.12, g.sc_y))

        if now - g.phase_t > 0.35:
            if keyp("enter") or (hover_finish and mouse_btnp(0)):
                evaluate_round()
                return

        if btnp(4) or (mouse_btnp(0) and not hover_finish):
            perform_cut()
        return

    if g.state == "reveal":
        el = now - g.phase_t
        if not g.reveal_reacted and el >= SPIN_DUR * 0.85:
            g.reveal_reacted = True
            res = g.cur_result
            if res.pct >= 82:
                sfx("good", 0.88)
                burst("sparkle", 0.0, 2.95, -4.6, s=1.25)
            elif res.pct >= 65:
                sfx("meh", 0.82)
            else:
                sfx("bad", 0.88)
        if el > SPIN_DUR + 0.55 and (btnp(4) or keyp("enter") or mouse_btnp(0)):
            if g.round_idx + 1 < len(g.rounds):
                start_round(g.round_idx + 1)
            else:
                g.state = "summary"
                g.phase_t = now
                if g.total_score >= 2800:
                    sfx("good", 0.90)
                    burst("sparkle", 0.0, 2.75, 0.9, s=1.35)
                else:
                    sfx("bell", 0.80)
                if challenge_mode():
                    sc = int(clamp(round(g.total_score * 1.2), 0, 6000))
                    challenge_submit(sc, fmt_detail(str(g.total_score) + " RAW"))
        return

    if g.state == "summary":
        if not challenge_mode() and now - g.phase_t > 0.65 and (btnp(4) or keyp("enter") or mouse_btnp(0)):
            sfx("snip_blade", 0.85)
            start_shift()


# ---------------------------------------------------------------- 3D Draw

def draw_shop_props(chair_spin=0.0):
    now = t()
    for p in g.poles:
        model("barberpole", p.x, p.y, p.z, ry=p.yaw, anim="spin", t=now)
    if g.chair is not None:
        model("chair", g.chair.x, g.chair.y, g.chair.z, ry=g.chair.yaw + chair_spin)

    bottles = [
        (-4.6, 1.79, -5.05, 0x528f78),
        (-3.9, 1.79, -5.15, 0xa83a38),
        (-3.2, 1.79, -5.00, 0xc8923e),
        (3.2, 1.79, -5.05, 0x4b6e94),
        (3.9, 1.79, -5.12, 0xba7038),
        (4.6, 1.79, -5.02, 0x528f78),
        (-6.6, 3.54, -5.45, 0xa83a38),
        (-5.7, 3.54, -5.45, 0x4b6e94),
        (5.5, 3.54, -5.45, 0xc8923e),
        (6.4, 3.54, -5.45, 0x528f78),
    ]
    for bx, by, bz, bcol in bottles:
        model("bottle", bx, by, bz, s=0.95, color=bcol)

    cube(0.0, 6.28, -5.85, 5.4, 0.62, 0.16, 0x44271b, tex="wood")
    cube(0.0, 6.28, -5.75, 5.0, 0.44, 0.08, 0xe8dcc4)


def draw_client_hair(rd, face_pt, head_ry):
    hx, hy, hz = face_pt(0.0, 0.72, -0.02)
    cube(hx, hy, hz, 1.32, 0.28, 1.16, rd["hair_top"], ry=head_ry, tex="hair")
    hs = rd["hair_style"]
    if hs == "pompadour":
        px, py, pz = face_pt(0.0, 0.90, 0.18)
        cube(px, py, pz, 1.12, 0.26, 0.96, rd["hair_top"], rx=-12, ry=head_ry, tex="hair")
        px, py, pz = face_pt(0.18, 0.88, 0.56)
        cube(px, py, pz, 0.28, 0.14, 0.22, rd["hair_hi"], ry=head_ry, tex="hair")
    elif hs == "flattop":
        px, py, pz = face_pt(0.0, 0.92, 0.0)
        cube(px, py, pz, 1.26, 0.24, 1.08, rd["hair_top"], ry=head_ry, tex="hair")
    elif hs == "curly":
        for cx, cz, sz in ((-0.38, 0.20, 0.42), (0.0, 0.26, 0.48), (0.38, 0.20, 0.42), (-0.20, -0.15, 0.44), (0.20, -0.15, 0.44)):
            px, py, pz = face_pt(cx, 0.90, cz)
            cube(px, py, pz, sz, 0.28, sz, rd["hair_hi"] if cx == 0.0 else rd["hair_top"], ry=head_ry, tex="hair")
    else:
        px, py, pz = face_pt(-0.18, 0.84, 0.18)
        cube(px, py, pz, 0.84, 0.16, 0.82, rd["hair_top"], ry=head_ry, tex="hair")


def draw_client_face(rd, face_pt, head_ry, mx_sgn, flinch, happy, meh, sad, horrified, is_reflection):
    now = t()
    sdx = g.sc_x
    sdy = g.sc_y - (HEAD_Y - 0.30)
    sc_dist = math.sqrt(sdx * sdx + sdy * sdy)
    nervous = (g.state == "trim" and sc_dist < 0.78 and not is_reflection)
    blinking = (now < g.blink_end) and not (flinch > 0.05 or sad) and not happy

    look_x = 0.0
    look_y = 0.0
    if g.state == "trim" and not is_reflection:
        look_x = max(-0.045, min(0.045, g.sc_x * 0.055))
        look_y = max(-0.04, min(0.035, (g.sc_y - 2.95) * 0.04))

    for side in (-1, 1):
        lx = side * 0.26
        ly = 0.24
        lz = 0.565
        if blinking:
            px, py, pz = face_pt(lx, ly, lz + 0.015)
            cube(px, py, pz, 0.22, 0.035, 0.04, 0x241816, ry=head_ry)
        elif meh:
            px, py, pz = face_pt(lx, ly, lz)
            cube(px, py, pz, 0.22, 0.10, 0.045, 0xf8f4ea, ry=head_ry)
            px, py, pz = face_pt(lx, ly, lz + 0.028)
            cube(px, py, pz, 0.08, 0.07, 0.035, 0x1e1a18, ry=head_ry)
        else:
            eh = 0.23 if sad else (0.18 if happy else 0.16)
            px, py, pz = face_pt(lx, ly, lz)
            cube(px, py, pz, 0.23, eh, 0.045, 0xf8f4ea, ry=head_ry)
            ps = 0.065 if horrified else (0.08 if sad else 0.095)
            px, py, pz = face_pt(lx + look_x, ly + look_y, lz + 0.028)
            cube(px, py, pz, ps, ps, 0.035, 0x1e1a18, ry=head_ry)
            if happy:
                px, py, pz = face_pt(lx + 0.035, ly + 0.035, lz + 0.042)
                cube(px, py, pz, 0.035, 0.035, 0.02, 0xffffff, ry=head_ry)
                px, py, pz = face_pt(lx + side * 0.08, ly - 0.16, lz + 0.005)
                cube(px, py, pz, 0.18, 0.08, 0.03, 0xe88a7c, ry=head_ry)

        if sad and is_reflection:
            drop_t = (now * 1.9 + (0.0 if side < 0 else 0.45)) % 1.0
            px, py, pz = face_pt(lx, ly - 0.12 - drop_t * 0.28, lz + 0.045)
            cube(px, py, pz, 0.055, 0.09, 0.03, 0x70c8ff, ry=head_ry)

        brow_y = ly + 0.17 + (0.06 if (sad or happy) else (0.025 if nervous else 0.0))
        brow_rz = 0.0
        if sad:
            brow_rz = -side * mx_sgn * 20.0
        elif happy:
            brow_rz = -side * mx_sgn * 10.0
        elif meh:
            brow_rz = (14.0 if side > 0 else -4.0) * mx_sgn
        elif nervous:
            brow_rz = side * mx_sgn * 8.0
        px, py, pz = face_pt(lx, brow_y, lz + 0.03)
        cube(px, py, pz, 0.29, 0.065, 0.06, rd["hair_top"], ry=head_ry, rz=brow_rz)

    acc = rd["accessory"]
    if acc == "monocle":
        px, py, pz = face_pt(0.26, 0.24, 0.605)
        cube(px, py + 0.13, pz, 0.28, 0.03, 0.03, 0xd8a846, ry=head_ry)
        cube(px, py - 0.13, pz, 0.28, 0.03, 0.03, 0xd8a846, ry=head_ry)
        cube(px + 0.13, py, pz, 0.03, 0.28, 0.03, 0xd8a846, ry=head_ry)
        cube(px - 0.13, py, pz, 0.03, 0.28, 0.03, 0xd8a846, ry=head_ry)
    elif acc == "glasses":
        for side in (-1, 1):
            px, py, pz = face_pt(side * 0.26, 0.24, 0.605)
            cube(px, py + 0.13, pz, 0.30, 0.032, 0.03, 0x382820, ry=head_ry)
            cube(px, py - 0.13, pz, 0.30, 0.032, 0.03, 0x382820, ry=head_ry)
            cube(px + 0.14, py, pz, 0.032, 0.28, 0.03, 0x382820, ry=head_ry)
            cube(px - 0.14, py, pz, 0.032, 0.28, 0.03, 0x382820, ry=head_ry)
        px, py, pz = face_pt(0.0, 0.26, 0.605)
        cube(px, py, pz, 0.24, 0.032, 0.03, 0x382820, ry=head_ry)

    px, py, pz = face_pt(0.0, 0.02, 0.62)
    cube(px, py, pz, 0.18, 0.22, 0.22, rd["skin_dark"], ry=head_ry)

    px, py, pz = face_pt(0.0, -0.34, 0.58)
    if happy:
        cube(px, py, pz, 0.34, 0.11, 0.055, 0xfaf6ec, ry=head_ry)
        cube(px, py - 0.045, pz - 0.005, 0.36, 0.035, 0.045, 0x80262c, ry=head_ry)
        px, py, pz = face_pt(-0.18, -0.30, 0.585)
        cube(px, py, pz, 0.07, 0.06, 0.05, 0x80262c, ry=head_ry)
        px, py, pz = face_pt(0.18, -0.30, 0.585)
        cube(px, py, pz, 0.07, 0.06, 0.05, 0x80262c, ry=head_ry)
    elif sad:
        cube(px, py + 0.01, pz, 0.24, 0.11 if horrified else 0.06, 0.055, 0x3b1218, ry=head_ry)
        px, py, pz = face_pt(-0.14, -0.38, 0.585)
        cube(px, py, pz, 0.07, 0.06, 0.05, 0x3b1218, ry=head_ry)
        px, py, pz = face_pt(0.14, -0.38, 0.585)
        cube(px, py, pz, 0.07, 0.06, 0.05, 0x3b1218, ry=head_ry)
    elif flinch > 0.05:
        cube(px, py, pz, 0.16, 0.14, 0.05, 0x3b1218, ry=head_ry)
    elif meh:
        cube(px, py, pz, 0.26, 0.045, 0.05, 0x6c2c2c, ry=head_ry, rz=8.0)
    elif nervous:
        cube(px, py, pz, 0.20, 0.05, 0.05, 0x5c2426, ry=head_ry)
    else:
        cube(px, py, pz, 0.26, 0.045, 0.05, 0x6c2c2c, ry=head_ry)


def draw_client_beard(rd, hover_set, face_pt, head_ry, is_reflection):
    now = t()
    for r in range(ROWS):
        for c in range(COLS):
            if g.grid[r][c] != 1:
                continue
            wx, wy, wz = grid_pos(r, c)
            hval = cell_hash(r, c)
            bx, by, bz = face_pt(wx, wy - HEAD_Y, wz - HEAD_Z)

            in_blade = (not is_reflection) and ((r, c) in hover_set)
            sx = CELL_X * (1.06 + (hval - 0.5) * 0.16)
            sy = CELL_Y * (1.08 + (hval - 0.5) * 0.16)
            sz = 0.17 + (0.04 if r >= 6 else 0.0) + (hval * 0.04)

            if in_blade:
                col = 0xf2b850 if rd["hair"] > 0xa0a0a0 else 0xe8d098
                bz += 0.03
                bx += math.sin(now * 42.0 + r * 3 + c) * 0.011
            else:
                col = rd["hair_hi"] if hval > 0.66 else rd["hair"]

            cube(bx, by, bz, sx, sy, sz, col, ry=head_ry, rz=(hval - 0.5) * 10.0, tex="hair")


def draw_client_figure(rd, hover_set, base_x, base_y, base_z, head_ry, mirrored=False, is_reflection=False):
    now = t()
    rise = 1.0 if g.state != "intro" else (1.0 - (1.0 - g.chair_rise) * (1.0 - g.chair_rise))
    y_off = (1.0 - rise) * -1.15 if not is_reflection else 0.0
    breath = math.sin(now * 2.1) * 0.014
    flinch = max(0.0, 1.0 - (now - g.flinch_t) * 4.5) if not is_reflection else 0.0

    res = g.cur_result
    reveal_ready = (g.state == "reveal" and res is not None and (now - g.phase_t) >= SPIN_DUR * 0.72)
    happy = reveal_ready and res.mood in ("great", "happy")
    meh = reveal_ready and res.mood == "meh"
    sad = reveal_ready and res.mood in ("upset", "horrified")
    horrified = reveal_ready and res.mood == "horrified"

    nod_y = 0.0
    if is_reflection and happy:
        nod_y = abs(math.sin((now - g.phase_t) * 5.2)) * 0.07
    elif is_reflection and sad:
        nod_y = -0.05

    head_y = base_y + HEAD_Y + y_off + breath + nod_y
    head_z = base_z + HEAD_Z - flinch * 0.14

    ry_rad = math.radians(head_ry)
    cr = math.cos(ry_rad)
    sr = math.sin(ry_rad)
    mx_sgn = -1.0 if mirrored else 1.0

    def body_pt(lx, ly, lz):
        return base_x + (lx * cr - lz * sr), base_y + ly + y_off, base_z + (lx * sr + lz * cr)

    def face_pt(lx, ly, lz):
        ml = lx * mx_sgn
        return base_x + (ml * cr - lz * sr), head_y + ly, head_z + (ml * sr + lz * cr)

    tx, ty, tz = body_pt(0.0, 1.56, 0.06)
    cube(tx, ty, tz, 1.85, 1.05, 1.18, 0xffffff, ry=head_ry, tex="cape")
    tx, ty, tz = body_pt(0.0, 1.98, 0.12)
    cube(tx, ty, tz, 1.50, 0.34, 1.02, 0xffffff, ry=head_ry, tex="cape")
    tx, ty, tz = body_pt(0.0, 2.02, 0.10)
    cyl(tx, ty, tz, 0.42, 0.14, 0xf2e8d4)
    tx, ty, tz = body_pt(0.0, 2.08, 0.10)
    cyl(tx, ty, tz, 0.31, 0.18, rd["collar"])
    tx, ty, tz = body_pt(0.0, 2.12, 0.12)
    cyl(tx, ty, tz, 0.25, 0.30, rd["skin_dark"])

    cube(base_x, head_y, head_z, 1.24, 1.38, 1.08, rd["skin"], ry=head_ry)
    tx, ty, tz = face_pt(-0.66, 0.02, -0.02)
    cube(tx, ty, tz, 0.16, 0.34, 0.22, rd["skin_dark"], ry=head_ry)
    tx, ty, tz = face_pt(0.66, 0.02, -0.02)
    cube(tx, ty, tz, 0.16, 0.34, 0.22, rd["skin_dark"], ry=head_ry)

    draw_client_hair(rd, face_pt, head_ry)
    draw_client_face(rd, face_pt, head_ry, mx_sgn, flinch, happy, meh, sad, horrified, is_reflection)
    draw_client_beard(rd, hover_set, face_pt, head_ry, is_reflection)


def draw_falling_hair():
    for p in g.falling:
        cube(p.x, p.y, p.z, 0.11, 0.10, 0.10, p.col, rx=p.rx, ry=p.ry, rz=p.rz, tex="hair")


def draw_scissors():
    now = t()
    ang = g.sc_ang
    cx = g.sc_x
    cy = g.sc_y
    cz = SCISSOR_Z

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "intro"
            g.phase_t = now
        return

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
    px = 248
    py = 8
    pw = 68
    ph = 84

    rect(px + 2, py + 2, pw, ph, 0x18100d)
    rect(px, py, pw, ph, 0xf2e7d2)
    rect(px + pw // 2 - 2, py - 3, 4, 4, 0xb83834)

    ix = px + 5
    iy = py + 12
    iw = pw - 10
    ih = 56
    bg_col = 0x353c3a if show_diff else rd["photo_bg"]
    rect(ix, iy, iw, ih, bg_col)
    hdr = "DIFF" if show_diff else "STYLE"
    text(hdr, px + pw // 2 - len(hdr) * 7 // 2, py + 1, 0x382820)

    cell = 3
    gx0 = ix + (iw - COLS * cell) // 2
    gy0 = iy + 15

    rect(gx0 + 1 * cell, gy0 - 9, 11 * cell, 30, rd["skin"])
    rect(gx0 + 1 * cell, gy0 - 12, 11 * cell, 5, rd["hair_top"])
    rect(gx0 + 3 * cell + 1, gy0 - 3, 4, 3, 0xf8f4ea)
    rect(gx0 + 3 * cell + 2, gy0 - 2, 2, 2, 0x1e1816)
    rect(gx0 + 8 * cell + 1, gy0 - 3, 4, 3, 0xf8f4ea)
    rect(gx0 + 8 * cell + 2, gy0 - 2, 2, 2, 0x1e1816)
    rect(gx0 + 6 * cell, gy0 + 1, 3, 5, rd["skin_dark"])
    rect(gx0 + 5 * cell + 1, gy0 + 4 * cell + 1, 7, 2, 0x6e2c2c)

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

    # Compact caption clipped cleanly if needed
    caption = rd["style"]
    if caption.startswith("THE "):
        caption = caption[4:]
    if len(caption) > 9:
        caption = caption[:9]
    cx = px + pw // 2
    text(caption, cx - len(caption) * 7 // 2, py + ph - 13, 0x382820)


def draw_trim_hud(rd):
    now = t()
    # Ultra-slim single-line top-left bar so client & barbershop stay wide open
    rect(4, 4, 166, 16, UI_BG)
    rect(4, 19, 166, 1, UI_BRASS)
    text("R" + str(g.round_idx + 1) + "/3 " + rd["name"] + "  " + fmt_sec(g.trim_time), 8, 6, UI_GOLD)

    draw_reference_polaroid(rd, show_diff=False)

    # Slim angle pill tucked right under the Polaroid
    ang_s = str(int(round(g.sc_ang))) + " DEG"
    rect(248, 96, 68, 15, UI_BG)
    rect(248, 110, 68, 1, UI_BRASS)
    ctext(ang_s, 98, UI_MUTED, 282)

    # Compact, clean DONE button tucked in bottom-right corner (zero accidental clicks!)
    bcol = 0x458f6a if g.hover_done else 0x2d6247
    border = UI_GOLD if g.hover_done else UI_BRASS
    rect(DONE_BX, DONE_BY, DONE_BW, DONE_BH, bcol)
    rect(DONE_BX, DONE_BY, DONE_BW, 1, border)
    rect(DONE_BX, DONE_BY + DONE_BH - 1, DONE_BW, 1, border)
    rect(DONE_BX, DONE_BY, 1, DONE_BH, border)
    rect(DONE_BX + DONE_BW - 1, DONE_BY, 1, DONE_BH, border)
    ctext("DONE [ENT]", DONE_BY + 4, UI_GOLD if g.hover_done else UI_CREAM, DONE_BX + DONE_BW // 2)

    if g.oops_msg and now - g.oops_t < 1.15:
        bw = len(g.oops_msg) * 7 + 12
        bx = 128 - bw // 2
        rect(bx, 24, bw, 16, 0x5c1e1c)
        rect(bx, 39, bw, 1, UI_RED)
        ctext(g.oops_msg, 26, UI_CREAM, 128)

    # Lightweight shadow-only controls hint (no heavy opaque bar!)
    text("CLK:CUT  Q/E/WHL:TURN", 7, 226, 0x160f0c)
    text("CLK:CUT  Q/E/WHL:TURN", 6, 225, UI_CREAM)


def draw_intro_overlay(rd):
    draw_reference_polaroid(rd, show_diff=False)
    rect(14, 184, 214, 46, UI_BG)
    rect(14, 184, 214, 2, UI_BRASS)
    rect(14, 228, 214, 2, UI_BRASS)
    ctext("R" + str(g.round_idx + 1) + "/3  " + rd["name"] + " - " + rd["style"], 190, UI_GOLD, 121)
    ctext(rd["quote"], 206, UI_CREAM, 121)


def draw_reveal_overlay(rd):
    el = t() - g.phase_t
    if el < SPIN_DUR * 0.65:
        rect(74, 10, 172, 18, UI_BG)
        rect(74, 27, 172, 2, UI_BRASS)
        ctext("CHECKING THE MIRROR...", 13, UI_GOLD)
        return

    res = g.cur_result
    draw_reference_polaroid(rd, show_diff=True)

    # Compact diff legend under Polaroid
    rect(248, 96, 68, 36, UI_BG)
    rect(248, 131, 68, 1, UI_BRASS)
    rect(252, 100, 5, 5, UI_SAGE)
    text("OK", 261, 98, UI_SAGE)
    rect(252, 110, 5, 5, UI_GOLD)
    text("MISS", 261, 108, UI_GOLD)
    rect(252, 120, 5, 5, UI_RED)
    text("OVER", 261, 118, UI_RED)

    # Slimmer bottom score plaque leaving the mirror reflection wide open!
    rect(6, 172, 232, 62, UI_BG)
    rect(6, 172, 232, 2, res.col)
    rect(6, 232, 232, 2, res.col)

    ctext("\"" + res.react + "\"", 177, UI_CREAM, 122)
    ctext(str(res.pct) + "% [" + res.grade + "]  " + fmt_sec(res.time) + "  +" + str(res.pts) + " PTS", 192, res.col, 122)
    ctext("ACC +" + str(res.acc_pts) + "  SPD +" + str(res.speed_pts) + "  TOT " + str(g.total_score), 205, UI_GOLD, 122)

    if el > SPIN_DUR + 0.55 and int(t() * 2.5) % 2 == 0:
        nxt = "NEXT CLIENT [CLK/SPC]" if g.round_idx + 1 < len(g.rounds) else "RESULTS [CLK/SPC]"
        ctext(nxt, 219, UI_SAGE, 122)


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

    rect(26, 22, 268, 178, UI_BG)
    rect(26, 22, 268, 3, UI_BRASS)
    rect(26, 197, 268, 3, UI_BRASS)

    ctext("SHIFT COMPLETE!", 28, UI_GOLD)
    ctext(title, 44, tcol)

    y = 66
    for i, r in enumerate(g.round_results):
        line = str(i + 1) + ". " + r.name + " (" + fmt_sec(r.time) + ")"
        text(line, 38, y, UI_CREAM)
        stat = str(r.pct) + "% +" + str(r.pts)
        text(stat, 282 - len(stat) * 7, y, r.col)
        y += 18

    rect(38, 126, 244, 1, 0x6b4e38)
    best_s = "" if challenge_mode() else "   BEST: " + str(g.best_total)
    ctext("FINAL SCORE: " + str(g.total_score) + best_s, 134, UI_GOLD)
    ctext("AVG MATCH: " + str(avg) + "%   TIME: " + fmt_sec(g.total_time), 152, UI_CREAM)

    if not challenge_mode() and t() - g.phase_t > 0.65 and int(t() * 2.5) % 2 == 0:
        ctext("PRESS SPACE OR CLICK TO PLAY AGAIN", 176, UI_SAGE)


def _draw():
    map_draw()
    now = t()

    chair_spin = 0.0
    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "intro"
            g.phase_t = now
        return

    if g.state == "title":
        sway = math.sin(now * 0.65) * 0.55
        cam(1.15 + sway, 2.75, 4.35, 0.0, 2.38, 0.14, 48)
    elif g.state == "reveal":
        # Smooth 180-degree barber chair spin + over-the-shoulder camera glide into the mirror!
        u = min(1.0, (now - g.phase_t) / SPIN_DUR)
        eu = u * u * (3.0 - 2.0 * u)
        chair_spin = 180.0 * eu
        cx = CAM_X + (1.62 - CAM_X) * eu
        cy = CAM_Y + (3.08 - CAM_Y) * eu
        cz = CAM_Z + (1.75 - CAM_Z) * eu
        tx = CAM_X + (0.20 - CAM_X) * eu
        ty = CAM_Y + (2.72 - CAM_Y) * eu
        tz = 0.14 + (-5.10 - 0.14) * eu
        fov = CAM_FOV + (42.0 - CAM_FOV) * eu
        cam(cx, cy, cz, tx, ty, tz, fov)
    else:
        cam(CAM_X, CAM_Y, CAM_Z, CAM_X, CAM_Y, 0.14, CAM_FOV)

    draw_shop_props(chair_spin)

    rd = g.rounds[g.round_idx]
    hover_set = set()
    if g.state == "trim" and not (g.hover_done or g.hover_mirror):
        for r, c, _, _, _ in tufts_under_blade():
            hover_set.add((r, c))

    # Real client sitting in the chair
    real_ry = chair_spin
    if g.state == "title":
        real_ry = math.sin(now * 1.1) * 8.0
    draw_client_figure(rd, hover_set, 0.0, 0.0, 0.0, real_ry, mirrored=False, is_reflection=False)

    # Live 3D mirror reflection inside the wall mirror once the chair spins around!
    if g.state == "reveal":
        el = now - g.phase_t
        res = g.cur_result
        refl_ry = 180.0 - chair_spin
        if el > SPIN_DUR * 0.72 and res is not None:
            if res.mood in ("upset", "horrified"):
                # Shaking head side-to-side in dismay!
                refl_ry += math.sin((el - SPIN_DUR * 0.72) * 7.5) * 14.0
            else:
                # Turning head smoothly left & right admiring the cut in the mirror!
                refl_ry += math.sin((el - SPIN_DUR * 0.72) * 2.5) * 12.0
        # Slight scale/lift inside the brass mirror glass
        draw_client_figure(rd, set(), -0.10, 0.36, -5.05, refl_ry, mirrored=True, is_reflection=True)

    draw_falling_hair()

    if g.state == "title" or (g.state == "trim" and not (g.hover_done or g.hover_mirror)):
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
        ctext("14 STYLES - CLOSER & FASTER SCORES MORE!", 183, UI_SAGE)
        if g.best_total > 0:
            ctext("BEST SHIFT: " + str(g.best_total), 197, UI_MUTED)
        if int(now * 2.5) % 2 == 0:
            ctext("PRESS SPACE OR CLICK TO OPEN SHOP", 210, UI_GOLD)
        return

    if g.state == "verb":
        ui_verb_flash("TRIM IT!", "MATCH THE CLIENT'S BEARD STYLE!", g.verb_t / 0.9, 0xffe058)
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
