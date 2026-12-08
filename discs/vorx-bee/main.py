# VORX BEE
import math


class Obj:
    pass


g = Obj()

# 8 bold, crisp, distinct geometric alien symbols (7x7 bitmaps)
GLYPHS = [
    # 0: Twin Trident
    [
        "##.#.##",
        "##.#.##",
        ".#####.",
        "...#...",
        "..###..",
        ".##.##.",
        ".##.##.",
    ],
    # 1: Spiral Eye
    [
        ".#####.",
        "##...##",
        "##.#.##",
        "##.###.",
        "##.....",
        ".#####.",
        "...###.",
    ],
    # 2: Crown Arch
    [
        "...#...",
        ".#####.",
        "##...##",
        "##.#.##",
        "##.#.##",
        "##...##",
        ".#...#.",
    ],
    # 3: Hourglass Cross
    [
        "#######",
        ".##.##.",
        "..###..",
        "...#...",
        "..###..",
        ".##.##.",
        "#######",
    ],
    # 4: Crescent Hook
    [
        "..#####",
        ".##....",
        "##..##.",
        "##..##.",
        "##.....",
        ".##..##",
        "..####.",
    ],
    # 5: Star Diamond
    [
        "...#...",
        "..###..",
        ".##.##.",
        "###.###",
        ".##.##.",
        "..###..",
        "...#...",
    ],
    # 6: Twin Bolt
    [
        "####...",
        "..###..",
        "...###.",
        ".#####.",
        "###....",
        "..###..",
        "...####",
    ],
    # 7: Ring Pillar
    [
        ".#####.",
        "##...##",
        ".#####.",
        "...#...",
        ".#####.",
        "...#...",
        ".#####.",
    ],
]

GIBBERISH = [
    "KRR-BZZT-GLORP-VRRX!",
    "ZNNK-THWUMP-BLAAZ-Q!",
    "VRR-SHLLK-MOOCH-ZZT!",
    "GRRMP-FLXX-BWAAK-N!",
    "SKKRT-VOOOM-PHLBB-X!",
]

SENTENCE_GLYPHS = [
    (2, 1), (6, 3), (0, 2), (4, 1), (7, 3), (1, 2), (5, 1), (3, 3),
]

DEF_GLYPHS = [
    (5, 2), (1, 1), (7, 3), (3, 1), (4, 2), (6, 1),
]

ACTUAL_WORDS = [
    [(3, 2), (7, 1), (0, 3), (5, 2), (6, 1), (4, 3)],
    [(6, 1), (2, 3), (5, 2), (1, 1), (7, 2), (3, 3)],
    [(0, 1), (4, 2), (3, 3), (6, 2), (2, 1), (5, 3)],
]

# Clean two-tier alien audience silhouettes beyond stage edge
AUDIENCE_SEATS = [
    (-4.8, -1.55, 6.8, 0), (-3.2, -1.55, 7.0, 1), (-1.6, -1.55, 6.8, 2),
    (0.0, -1.55, 7.1, 3), (1.6, -1.55, 6.8, 0), (3.2, -1.55, 7.0, 1),
    (4.8, -1.55, 6.9, 2),
    (-5.5, -0.95, 9.3, 2), (-3.8, -0.95, 9.5, 3), (-2.1, -0.95, 9.2, 0),
    (-0.5, -0.95, 9.4, 1), (1.2, -0.95, 9.2, 2), (2.9, -0.95, 9.5, 0),
    (4.6, -0.95, 9.3, 3),
]


def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def lerp(a, b, f):
    return a + (b - a) * f


def rot_xz(lx, lz, ry):
    c = math.cos(ry)
    s = math.sin(ry)
    return lx * c - lz * s, lx * s + lz * c


def ctext(s, y, col, small=False):
    cw = 4 if small else 7
    x = int(160 - len(s) * cw * 0.5)
    text(s, x + 1, y + 1, 0x060810, small=small)
    text(s, x, y, col, small=small)


def point_in(mx, my, x, y, w, h):
    return x <= mx <= x + w and y <= my <= y + h


def draw_glyph(x, y, base_id, mod_id, s, col):
    rows = GLYPHS[base_id % len(GLYPHS)]
    for ry in range(7):
        row = rows[ry]
        for rx in range(7):
            if row[rx] == "#":
                rect(x + rx * s, y + ry * s, s, s, col)
    if mod_id == 0:
        return
    mcol = 0xffe46b
    if mod_id == 1:
        # Crisp top-left dot
        ds = 3 if s >= 2 else 2
        rect(x - 2, y - 3, ds, ds, mcol)
    elif mod_id == 2:
        # Crisp diagonal slash across glyph
        for i in range(7):
            sx = x + i * s
            sy = y + (6 - i) * s
            rect(sx, sy, s, s, mcol)
    elif mod_id == 3:
        # Crisp little triangle centered on top
        cx = x + 3 * s
        if s >= 2:
            rect(cx, y - 4, 2, 1, mcol)
            rect(cx - 1, y - 3, 4, 1, mcol)
            rect(cx - 2, y - 2, 6, 1, mcol)
        else:
            rect(cx, y - 3, 1, 1, mcol)
            rect(cx - 1, y - 2, 3, 1, mcol)


def draw_proctor(px, py, pz, now, jaw_open, lean):
    """Draw the sleek Alien Proctor (Bee + Hippo + Tree) at its podium."""
    ry = -1.95 + lean * 0.18

    def pcube(lx, ly, lz, sx, sy, sz, col, rx=0.0, rz=0.0, dry=0.0):
        wx, wz = rot_xz(lx, lz, ry)
        cube(px + wx, py + ly, pz + wz, sx, sy, sz, col, rx=rx, ry=ry + dry, rz=rz)

    def psphere(lx, ly, lz, r, col):
        wx, wz = rot_xz(lx, lz, ry)
        sphere(px + wx, py + ly, pz + wz, r, col)

    def pcyl(lx, ly, lz, r, h, col):
        wx, wz = rot_xz(lx, lz, ry)
        cyl(px + wx, py + ly, pz + wz, r, h, col)

    # Sleek plum-and-gold judge's podium
    pcube(0.0, 0.50, 0.0, 1.24, 1.00, 0.88, 0x281b3b)
    pcube(0.0, 1.04, 0.0, 1.40, 0.10, 1.02, 0x422c5e)
    pcube(0.0, 0.98, 0.0, 1.34, 0.05, 0.96, 0xd8a838)
    pcube(0.0, 0.62, -0.45, 0.52, 0.26, 0.06, 0x3ce6be)

    # Chubby Bee-Hippo body (yellow & black stripes + tapered stinger)
    bob = math.sin(now * 3.0) * 0.04
    by = 1.44 + bob

    # Torso & abdomen segments from front (-Z) to rear (+Z)
    pcube(0.0, by + 0.04, -0.08, 0.88, 0.80, 0.46, 0xf5ca24)
    pcube(0.0, by + 0.03, 0.24, 0.94, 0.84, 0.30, 0x17151f)
    pcube(0.0, by, 0.54, 0.86, 0.76, 0.32, 0xf5ca24)
    pcube(0.0, by - 0.05, 0.82, 0.66, 0.60, 0.26, 0x17151f)
    pcube(0.0, by - 0.08, 1.04, 0.40, 0.38, 0.22, 0xf5ca24)
    # Tapered bee stinger
    pcube(0.0, by - 0.12, 1.28, 0.12, 0.12, 0.38, 0x14121a, rx=0.16)

    # Shimmering bee wings extending cleanly outward from upper back
    flap = math.sin(now * 28.0) * 0.35
    pcube(-0.68, by + 0.42, 0.26, 0.78, 0.05, 0.40, 0xd4f6ff, rx=0.22, dry=-0.35, rz=0.32 + flap)
    pcube(0.68, by + 0.42, 0.26, 0.78, 0.05, 0.40, 0xd4f6ff, rx=0.22, dry=0.35, rz=-0.32 - flap)
    pcube(-0.56, by + 0.28, 0.48, 0.56, 0.04, 0.28, 0xb8ebfa, rx=0.18, dry=-0.50, rz=0.18 + flap * 0.8)
    pcube(0.56, by + 0.28, 0.48, 0.56, 0.04, 0.28, 0xb8ebfa, rx=0.18, dry=0.50, rz=-0.18 - flap * 0.8)

    # Hippo head & wide boxy snout facing -Z
    hy = by + 0.32
    hz = -0.40
    pcube(0.0, hy, hz, 0.82, 0.68, 0.68, 0x86789c)
    # Upper wide hippo snout
    pcube(0.0, hy - 0.04, hz - 0.46, 0.76, 0.30, 0.58, 0x9b8cb2)
    # Flared nostrils
    pcube(-0.18, hy + 0.10, hz - 0.64, 0.11, 0.07, 0.11, 0x231b30)
    pcube(0.18, hy + 0.10, hz - 0.64, 0.11, 0.07, 0.11, 0x231b30)
    # Hinged lower jaw + cute white ivory tusks
    jy = hy - 0.24 - jaw_open * 0.20
    pcube(0.0, jy, hz - 0.44, 0.68, 0.18, 0.52, 0x706284, rx=jaw_open * 0.35)
    pcube(-0.22, jy + 0.13, hz - 0.60, 0.08, 0.16, 0.08, 0xf8f3e6)
    pcube(0.22, jy + 0.13, hz - 0.60, 0.08, 0.16, 0.08, 0xf8f3e6)

    # Hippo ears & bright alien eyes
    pcube(-0.30, hy + 0.38, hz + 0.12, 0.18, 0.18, 0.12, 0x706284)
    pcube(0.30, hy + 0.38, hz + 0.12, 0.18, 0.18, 0.12, 0x706284)
    pcube(-0.22, hy + 0.18, hz - 0.32, 0.15, 0.15, 0.10, 0xffe24a)
    pcube(0.22, hy + 0.18, hz - 0.32, 0.15, 0.15, 0.10, 0xffe24a)
    pcube(-0.22, hy + 0.18, hz - 0.38, 0.07, 0.08, 0.04, 0x16121e)
    pcube(0.22, hy + 0.18, hz - 0.38, 0.07, 0.08, 0.04, 0x16121e)

    # Leafy tree sprouting cleanly from the hippo head
    sway = math.sin(now * 2.0) * 0.06
    pcyl(0.0, hy + 0.32, hz + 0.04, 0.15, 0.60, 0x5c3a21)
    pcube(-0.22, hy + 0.86, hz + 0.04, 0.48, 0.10, 0.10, 0x6b4528, rz=0.52 + sway)
    pcube(0.22, hy + 0.90, hz + 0.02, 0.44, 0.10, 0.10, 0x6b4528, rz=-0.46 + sway)
    pcube(0.0, hy + 0.94, hz + 0.20, 0.10, 0.10, 0.38, 0x5c3a21, rx=0.45 + sway)
    psphere(0.0, hy + 1.18 + sway * 0.15, hz + 0.04, 0.40, 0x2f9440)
    psphere(-0.34, hy + 1.02 + sway * 0.25, hz + 0.02, 0.29, 0x45b552)
    psphere(0.34, hy + 1.06 - sway * 0.25, hz + 0.0, 0.28, 0x3da64a)
    psphere(0.02, hy + 1.08 + sway * 0.2, hz + 0.30, 0.26, 0x287c36)


def draw_contestant(px, py, pz, now, shiver):
    sx = math.sin(now * 28.0) * shiver
    sz = math.cos(now * 23.0) * shiver
    x = px + sx
    z = pz + sz
    # Legs
    cube(x - 0.12, py + 0.32, z, 0.16, 0.64, 0.18, 0x22273a)
    cube(x + 0.12, py + 0.32, z, 0.16, 0.64, 0.18, 0x22273a)
    # Torso & contestant badge (on chest facing +Z toward audience)
    cube(x, py + 0.88, z, 0.50, 0.56, 0.28, 0x3b68a0)
    cube(x, py + 0.88, z + 0.15, 0.26, 0.18, 0.04, 0xf2efe4)
    # Arms
    cube(x - 0.32, py + 0.86, z + 0.06, 0.14, 0.46, 0.14, 0x335887, rx=-0.3)
    cube(x + 0.32, py + 0.86, z + 0.06, 0.14, 0.46, 0.14, 0x335887, rx=-0.3)
    # Head, eyes & hair
    cube(x, py + 1.36, z, 0.38, 0.38, 0.36, 0xe8bfa0)
    cube(x - 0.08, py + 1.38, z + 0.19, 0.05, 0.06, 0.02, 0x1a1412)
    cube(x + 0.08, py + 1.38, z + 0.19, 0.05, 0.06, 0.02, 0x1a1412)
    cube(x, py + 1.54, z - 0.02, 0.40, 0.14, 0.38, 0x3d281a)
    # Microphone stand in front of contestant
    cyl(0.0, 0.0, 1.98, 0.03, 1.32, 0x9aa6b8)
    cyl(0.0, 0.0, 1.98, 0.20, 0.05, 0x2a2e38)
    sphere(0.0, 1.34, 1.94, 0.07, 0x626b7e)


def draw_audience(now, boo_shake):
    for i in range(len(AUDIENCE_SEATS)):
        ax, ay, az, kind = AUDIENCE_SEATS[i]
        bob = math.sin(now * (2.0 + (i % 3) * 0.4) + i) * 0.04
        if boo_shake > 0.0:
            bob += math.sin(now * 32.0 + i * 1.7) * 0.22 * boo_shake
        sc = 0x090b14
        y = ay + bob
        cube(ax, y + 0.45, az, 0.72, 0.85, 0.48, sc)
        if kind == 0:
            # Tall cone-head silhouette
            cube(ax, y + 1.15, az, 0.40, 0.64, 0.38, sc)
        elif kind == 1:
            # Round antennae silhouette
            sphere(ax, y + 1.05, az, 0.32, sc)
            cube(ax - 0.14, y + 1.42, az, 0.06, 0.28, 0.06, sc, rz=0.25)
            cube(ax + 0.14, y + 1.42, az, 0.06, 0.28, 0.06, sc, rz=-0.25)
        elif kind == 2:
            # Wide-eared silhouette
            cube(ax, y + 1.05, az, 0.46, 0.42, 0.40, sc)
            cube(ax - 0.36, y + 1.10, az, 0.30, 0.14, 0.12, sc, rz=0.2)
            cube(ax + 0.36, y + 1.10, az, 0.30, 0.14, 0.12, sc, rz=-0.2)
        else:
            # Crowned blob silhouette
            sphere(ax, y + 1.02, az, 0.34, sc)
            sphere(ax, y + 1.38, az, 0.19, sc)


def draw_stage():
    # Warm wooden stage floor built around central trapdoor at (0, 0, 1.2)
    wood_a = 0x613920
    wood_b = 0x54301a
    cube(0.0, -0.25, -1.6, 13.0, 0.5, 4.0, wood_a, tex=True)
    cube(0.0, -0.25, 2.95, 13.0, 0.5, 1.9, wood_b, tex=True)
    cube(-3.65, -0.25, 1.2, 5.7, 0.5, 1.6, wood_a, tex=True)
    cube(3.65, -0.25, 1.2, 5.7, 0.5, 1.6, wood_a, tex=True)

    # Dark pit beneath trapdoor & hinged trapdoor panel
    cube(0.0, -1.8, 1.2, 1.65, 2.8, 1.65, 0x05060a)
    trap_rx = g.trap_angle
    cube(0.0, -0.04 - math.sin(trap_rx) * 0.7, 1.2 + (1.0 - math.cos(trap_rx)) * 0.4,
         1.54, 0.08, 1.56, 0x321c0e, rx=trap_rx)

    # Warm gold stage lip + subtle footlights
    cube(0.0, -0.07, 3.92, 13.2, 0.20, 0.18, 0xdca834)
    for fx in (-3.6, -1.8, 0.0, 1.8, 3.6):
        cube(fx, 0.06, 3.84, 0.24, 0.10, 0.12, 0xffe488)

    # Rich dark crimson curtains (backstage + proscenium wings + upper valance)
    for i in range(-6, 7):
        col = 0x731223 if i % 2 == 0 else 0x540b18
        cube(i * 1.0, 3.1, -3.5, 0.98, 6.4, 0.35, col)
    for j in range(5):
        col = 0x6b1020 if j % 2 == 0 else 0x4c0915
        z_wing = -2.2 + j * 1.4
        cube(-5.8, 3.1, z_wing, 0.9, 6.4, 1.35, col)
        cube(5.8, 3.1, z_wing, 0.9, 6.4, 1.35, col)
    cube(0.0, 5.9, 3.6, 13.0, 0.9, 0.5, 0x82172a)
    cube(0.0, 5.42, 3.6, 13.0, 0.10, 0.54, 0xdca834)

    # Single dramatic spotlight pool under contestant (golden during play, red shame on over)
    if g.shame_flash > 0.0:
        cyl(0.0, 0.008, 1.2, 1.18, 0.02, 0xb81e28)
        cyl(0.0, 0.014, 1.2, 0.82, 0.02, 0xff4652)
    else:
        cyl(0.0, 0.008, 1.2, 1.18, 0.02, 0xd8a634)
        cyl(0.0, 0.014, 1.2, 0.82, 0.02, 0xffe885)

    # Dark auditorium floor
    plane(0.0, -2.0, 9.0, 22, 14, 0x0d101e, tex=False)


def get_over_title(hints):
    if hints == 0:
        return "0/1 SPELLING - BLIND HUBRIS"
    if hints <= 2:
        return "0/1 SPELLING - MILDLY CONFUSED"
    if hints <= 5:
        return "0/1 SPELLING - DISGRACE TO SECTOR 9"
    if hints <= 9:
        return "0/1 SPELLING - BEGGED FOR MERCY"
    return "0/1 SPELLING - BANNED FROM GALAXY"


def start_run():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "intro"
    g.intro_t = 0.0
    g.intro_flashed = False
    g.submitted = False
    g.word = []
    g.sel_slot = -1
    g.active_mod = 0
    g.cursor = 0
    g.hints_clicked = 0
    g.gib_idx = 0
    g.hint_mode = 0
    g.hint_text = ""
    g.warn_text = ""
    g.warn_t = 0.0
    g.judge_t = 0.0
    g.over_t = 0.0
    g.player_y = 0.0
    g.player_vy = 0.0
    g.trap_angle = 0.0
    g.shame_flash = 0.0
    g.jaw_open = 0.0
    g.actual_word = ACTUAL_WORDS[int(rnd(len(ACTUAL_WORDS))) % len(ACTUAL_WORDS)]
    g.over_title = ""
    sfx("alien", 0.9)


def trigger_hint(kind):
    g.hints_clicked += 1
    g.hint_mode = kind
    if kind == 1:
        g.gib_idx = (g.gib_idx + 1) % len(GIBBERISH)
        g.hint_text = 'PROCTOR: "' + GIBBERISH[g.gib_idx] + '"'
        g.jaw_open = 1.0
        sfx("alien", 1.0)
    elif kind == 2:
        g.hint_text = "SENTENCE:"
        sfx("click", 0.8)
    elif kind == 3:
        g.hint_text = "DEFINE:"
        sfx("click", 0.8)


def append_glyph(base_id):
    if len(g.word) >= 6:
        g.warn_text = "MAX 6 GLYPHS! PRESS SUBMIT"
        g.warn_t = 1.4
        return
    g.word.append([base_id, g.active_mod])
    g.sel_slot = len(g.word) - 1
    sfx("click", 0.9)


def toggle_mod(mod_id):
    if 0 <= g.sel_slot < len(g.word):
        cur = g.word[g.sel_slot][1]
        new_mod = 0 if cur == mod_id else mod_id
        g.word[g.sel_slot][1] = new_mod
        g.active_mod = new_mod
    else:
        g.active_mod = 0 if g.active_mod == mod_id else mod_id
    sfx("mod", 0.85)


def delete_glyph():
    if len(g.word) > 0:
        if 0 <= g.sel_slot < len(g.word):
            g.word.pop(g.sel_slot)
            g.sel_slot = min(g.sel_slot, len(g.word) - 1)
        else:
            g.word.pop()
            g.sel_slot = len(g.word) - 1
        sfx("click", 0.6)


def submit_word():
    if len(g.word) < 3:
        g.warn_text = "SPELL 3-6 GLYPHS FIRST!"
        g.warn_t = 1.4
        sfx("click", 0.6)
        return
    g.state = "judge"
    g.judge_t = 0.0
    sfx("judge", 0.9)


def _init():
    psx(0, 0)
    g.state = "title"
    g.submitted = False
    g.word = []
    g.sel_slot = -1
    g.active_mod = 0
    g.cursor = 0
    g.hints_clicked = 0
    g.hint_mode = 0
    g.hint_text = ""
    g.warn_text = ""
    g.warn_t = 0.0
    g.intro_t = 0.0
    g.judge_t = 0.0
    g.over_t = 0.0
    g.player_y = 0.0
    g.player_vy = 0.0
    g.trap_angle = 0.0
    g.shame_flash = 0.0
    g.jaw_open = 0.0
    g.actual_word = ACTUAL_WORDS[0]
    g.over_title = ""


def _update():
    d = min(dt(), 0.05)
    g.jaw_open = max(0.0, g.jaw_open - d * 1.5)
    if g.warn_t > 0.0:
        g.warn_t = max(0.0, g.warn_t - d)

    if g.state == "title":
        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            start_run()
        return

    if g.state == "intro":
        g.intro_t += d
        if g.intro_t >= 0.45 and not g.intro_flashed:
            g.intro_flashed = True
            g.jaw_open = 1.0
            sfx("alien", 1.0)
        if g.intro_t >= 3.1 or keyp("space") or keyp("enter") or mouse_btnp(0):
            g.state = "play"
            trigger_hint(1)
            g.hints_clicked = 0
        return

    if g.state == "play":
        mx = mouse_x()
        my = mouse_y()
        clicked = mouse_btnp(0)

        if keyp("1"):
            trigger_hint(1)
        elif keyp("2"):
            trigger_hint(2)
        elif keyp("3"):
            trigger_hint(3)
        elif keyp("q"):
            toggle_mod(1)
        elif keyp("w"):
            toggle_mod(2)
        elif keyp("e"):
            toggle_mod(3)
        elif keyp("left") or btnp(0):
            g.cursor = (g.cursor - 1) % 8
        elif keyp("right") or btnp(1):
            g.cursor = (g.cursor + 1) % 8
        elif keyp("z") or keyp("space"):
            append_glyph(g.cursor)
        elif keyp("x") or btnp(5):
            delete_glyph()
        elif keyp("enter"):
            submit_word()

        if clicked:
            # Row 1: 3 Helper Buttons
            if 148 <= my <= 164:
                if point_in(mx, my, 12, 148, 96, 16):
                    trigger_hint(1)
                elif point_in(mx, my, 112, 148, 96, 16):
                    trigger_hint(2)
                elif point_in(mx, my, 212, 148, 96, 16):
                    trigger_hint(3)
            # Row 2: Typed Word Slots + DEL + SUBMIT
            elif 168 <= my <= 190:
                if point_in(mx, my, 12, 168, 178, 22) and len(g.word) > 0:
                    slot = int((mx - 18) / 28)
                    if 0 <= slot < len(g.word):
                        g.sel_slot = slot
                        g.active_mod = g.word[slot][1]
                        sfx("click", 0.5)
                elif point_in(mx, my, 194, 168, 44, 22):
                    delete_glyph()
                elif point_in(mx, my, 242, 168, 66, 22):
                    submit_word()
            # Row 3: 8 Alien Base Symbols
            elif 194 <= my <= 216:
                for i in range(8):
                    bx = 13 + i * 37
                    if point_in(mx, my, bx, 194, 34, 22):
                        g.cursor = i
                        append_glyph(i)
                        break
            # Row 4: 3 Diacritic Toggles
            elif 219 <= my <= 235:
                if point_in(mx, my, 13, 219, 95, 16):
                    toggle_mod(1)
                elif point_in(mx, my, 112, 219, 95, 16):
                    toggle_mod(2)
                elif point_in(mx, my, 211, 219, 95, 16):
                    toggle_mod(3)
        return

    if g.state == "judge":
        g.judge_t += d
        if g.judge_t >= 1.65:
            g.state = "over"
            g.over_t = 0.0
            g.shame_flash = 1.0
            g.over_title = get_over_title(g.hints_clicked)
            sfx("buzz", 1.0)
            if not g.submitted:
                g.submitted = True
                challenge_submit(0, g.over_title)
        return

    if g.state == "over":
        g.over_t += d
        g.trap_angle = min(1.45, g.trap_angle + d * 7.0)
        g.player_vy -= 15.0 * d
        g.player_y = max(-3.8, g.player_y + g.player_vy * d)
        g.shame_flash = max(0.35, g.shame_flash - d * 0.4)
        if g.over_t > 0.7 and (btnp(4) or keyp("r") or keyp("space") or mouse_btnp(0)):
            start_run()


def draw_play_ui():
    mx = mouse_x()
    my = mouse_y()

    # Clean top Proctor speech / warning banner (leaves 3D stage unobstructed)
    if g.warn_t > 0.0:
        rect(40, 6, 240, 20, 0xd846141a)
        rect(40, 6, 240, 1, 0xff9a52)
        ctext(g.warn_text, 12, 0xffe070, small=True)
    elif g.hint_mode > 0:
        rect(12, 6, 296, 22, 0xc80a0d1a)
        rect(12, 6, 296, 1, 0xd8b24c)
        if g.hint_mode == 1:
            ctext(g.hint_text, 13, 0xffe26a, small=True)
        elif g.hint_mode == 2:
            text("SENTENCE:", 20, 13, 0x9ef0ff, small=True)
            for i in range(len(SENTENCE_GLYPHS)):
                bid, mid = SENTENCE_GLYPHS[i]
                draw_glyph(72 + i * 28, 13, bid, mid, 1, 0x8cf2d8)
        elif g.hint_mode == 3:
            text("DEFINE:", 20, 13, 0x9ef0ff, small=True)
            draw_glyph(62, 13, 4, 2, 1, 0xffa8e2)
            text("=", 76, 13, 0xd0dcf0, small=True)
            for i in range(len(DEF_GLYPHS)):
                bid, mid = DEF_GLYPHS[i]
                draw_glyph(88 + i * 32, 13, bid, mid, 1, 0xa8d8ff)

    # Compact bottom console
    rect(6, 144, 308, 94, 0xe60a0d18)
    rect(6, 144, 308, 1, 0xd8b24c)

    # Row 1: 3 Crisp Helper Buttons
    helpers = [
        (12, 96, "1: HEAR WORD", 1),
        (112, 96, "2: SENTENCE", 2),
        (212, 96, "3: DEFINE", 3),
    ]
    for bx, bw, lbl, hid in helpers:
        hov = point_in(mx, my, bx, 148, bw, 16)
        bg = 0x344672 if hov else (0x253356 if g.hint_mode == hid else 0x182036)
        rect(bx, 148, bw, 16, bg)
        rect(bx, 148, bw, 1, 0x5c74a8)
        tw = len(lbl) * 4
        text(lbl, bx + int((bw - tw) * 0.5), 152, 0xf2f6ff, small=True)

    # Row 2: Typed Word Display Box (3-6 letters) + DEL + SUBMIT
    rect(12, 168, 178, 22, 0x111728)
    rect(12, 168, 178, 1, 0x506694)
    if len(g.word) == 0:
        text("SPELL ALIEN WORD (3-6)", 22, 176, 0x7e8ead, small=True)
    else:
        for i in range(6):
            sx = 18 + i * 28
            if i < len(g.word):
                bid, mid = g.word[i]
                if i == g.sel_slot:
                    rect(sx - 2, 170, 22, 19, 0x26365c)
                    rect(sx - 2, 188, 22, 1, 0xffe46b)
                draw_glyph(sx + 2, 174, bid, mid, 2, 0xf4f8ff)
            else:
                rect(sx + 2, 187, 14, 1, 0x2a3552)

    del_hov = point_in(mx, my, 194, 168, 44, 22)
    rect(194, 168, 44, 22, 0x7a2b36 if del_hov else 0x541e26)
    rect(194, 168, 44, 1, 0xb85260)
    text("DEL", 210, 176, 0xffe2e6, small=True)

    sub_hov = point_in(mx, my, 242, 168, 66, 22)
    ready = len(g.word) >= 3
    sbg = (0x369a58 if sub_hov else 0x267440) if ready else (0x2c3b34 if sub_hov else 0x1f2924)
    rect(242, 168, 66, 22, sbg)
    rect(242, 168, 66, 1, 0x7ef0a2 if ready else 0x4b6355)
    text("SUBMIT", 263, 176, 0xffffff if ready else 0x96a89e, small=True)

    # Row 3: 8 Spacious Geometric Alien Glyphs
    for i in range(8):
        bx = 13 + i * 37
        hov = point_in(mx, my, bx, 194, 34, 22)
        active = (i == g.cursor)
        bg = 0x2e4370 if hov else (0x213054 if active else 0x151d32)
        rect(bx, 194, 34, 22, bg)
        if active or hov:
            rect(bx, 194, 34, 1, 0xffe46b)
        draw_glyph(bx + 10, 198, i, 0, 2, 0x8ef5ff)

    # Row 4: 3 Clean Diacritic Toggle Buttons
    cur_mod = g.word[g.sel_slot][1] if 0 <= g.sel_slot < len(g.word) else g.active_mod
    mods = [
        (13, 95, "Q: DOT", 1),
        (112, 95, "W: SLASH", 2),
        (211, 95, "E: TRIANGLE", 3),
    ]
    for bx, bw, lbl, mid in mods:
        hov = point_in(mx, my, bx, 219, bw, 16)
        sel = (cur_mod == mid)
        bg = 0x3b4e7a if hov else (0x2d416e if sel else 0x182034)
        rect(bx, 219, bw, 16, bg)
        rect(bx, 219, bw, 1, 0xffe46b if sel else 0x455880)
        # Mini gold diacritic icon on the button
        ix = bx + 8
        iy = 224
        if mid == 1:
            rect(ix, iy + 1, 3, 3, 0xffe46b)
        elif mid == 2:
            for k in range(5):
                rect(ix + k, iy + 4 - k, 1, 1, 0xffe46b)
        elif mid == 3:
            rect(ix + 2, iy + 1, 1, 1, 0xffe46b)
            rect(ix + 1, iy + 2, 3, 1, 0xffe46b)
            rect(ix, iy + 3, 5, 1, 0xffe46b)
        text(lbl, bx + 18, 223, 0xffe880 if sel else 0xe6eefc, small=True)


def _draw():
    now = t()
    if g.state == "intro" and 0.42 <= g.intro_t <= 0.85:
        cls(0x30244a)
        fog(0x30244a, 14, 38)
        light(0.25, 0.9, -0.2, 0.85)
    elif g.shame_flash > 0.55:
        cls(0x380c12)
        fog(0x380c12, 12, 34)
        light(0.2, 0.9, 0.2, 0.68)
    else:
        cls(0x161d34)
        fog(0x161d34, 12, 32)
        light(-0.25, 0.9, -0.3, 0.52)

    # Camera choreography
    if g.state == "title":
        cx = -0.25 + math.sin(now * 0.5) * 0.25
        cam(cx, 2.35, 6.05, 1.25, 1.75, 2.0, 62)
    elif g.state == "intro":
        if g.intro_t < 1.65:
            zf = clamp(g.intro_t / 1.1, 0.0, 1.0)
            cx = lerp(-0.25, 0.35, zf)
            cy = lerp(2.35, 2.15, zf)
            cz = lerp(6.05, 4.35, zf)
            cam(cx, cy, cz, 1.85, 1.85, 2.2, lerp(62, 52, zf))
        else:
            f = clamp((g.intro_t - 1.65) / 1.35, 0.0, 1.0)
            f = f * f * (3.0 - 2.0 * f)
            cam(lerp(0.35, -1.05, f), lerp(2.15, 3.10, f), lerp(4.35, -3.05, f),
                lerp(1.85, 0.55, f), lerp(1.85, 0.15, f), lerp(2.2, 2.6, f), lerp(52, 64, f))
    elif g.state == "judge":
        f = clamp(g.judge_t / 1.65, 0.0, 1.0)
        cam(lerp(-1.05, -0.1, f), lerp(3.10, 2.25, f), lerp(-3.05, -0.35, f),
            lerp(0.55, 1.85, f), lerp(0.15, 1.55, f), lerp(2.6, 2.4, f), 58)
    else:
        cam(-1.05, 3.10, -3.05, 0.55, 0.15, 2.6, 64)

    # 3D Scene
    draw_stage()
    shiver = 0.022 if g.state in ("play", "judge") else 0.006
    draw_contestant(0.0, g.player_y, 1.2, now, shiver)
    lean = 1.0 if g.state == "judge" else 0.0
    draw_proctor(2.1, 0.0, 2.3, now, g.jaw_open, lean)
    boo = 1.0 if g.state == "over" else 0.0
    draw_audience(now, boo)

    # 2D Overlays
    if g.state == "title":
        rect(38, 8, 244, 30, 0xc40a0d1a)
        rect(38, 8, 244, 1, 0xf2c822)
        ctext("VORX BEE", 12, 0xf7d036)
        ctext("THE UNWINNABLE ALIEN SPELLING BEE", 27, 0x9ef0ff, small=True)

        rect(48, 204, 224, 24, 0xc80a0d1a)
        rect(48, 204, 224, 1, 0x5c74a8)
        ctext("CLICK OR PRESS SPACE TO ENTER STAGE", 212, 0xffffff, small=True)
        return

    if g.state == "intro":
        rect(16, 192, 288, 38, 0xcc0a0d1a)
        rect(16, 192, 288, 1, 0xd8b24c)
        if g.intro_t < 1.65:
            ctext("PROCTOR VORX-9 BELLOWS YOUR WORD:", 199, 0xffe066, small=True)
            ctext('"' + GIBBERISH[0] + '"', 211, 0xff9ad8)
        else:
            ctext("STEP UP TO THE MICROPHONE...", 201, 0x9ef0ff, small=True)
            ctext("SPELL IT USING ONLY ALIEN GLYPHS!", 214, 0xd8e0f0, small=True)
        return

    if g.state == "play":
        draw_play_ui()
        return

    if g.state == "judge":
        rect(44, 186, 232, 34, 0xd80b0d18)
        rect(44, 186, 232, 1, 0xffe066)
        ctext("PROCTOR VORX-9 JUDGES YOU...", 194, 0xffe066, small=True)
        dots = "." * (int(g.judge_t * 5) % 4)
        ctext("CONSULTING GALACTIC DICTIONARY" + dots, 207, 0xd8e4ff, small=True)
        return

    if g.state == "over":
        if g.over_t < 0.6:
            rect(64, 16, 192, 26, 0xd8320a10)
            ctext("WRONG! BUZZZ!!", 22, 0xff5260)
            return

        rect(24, 22, 272, 174, 0xdc0b0c18)
        rect(24, 22, 272, 2, 0xff4858)
        ctext("WRONG! BUZZZ!!", 32, 0xff5260)
        ctext(g.over_title, 54, 0xffe066, small=True)
        ctext(f"DESPERATION HINTS CLICKED: {g.hints_clicked}", 70, 0x9ef0ff, small=True)

        ctext("YOUR RIDICULOUS ATTEMPT:", 92, 0xb8c4dc, small=True)
        start_x = int(160 - len(g.word) * 11)
        for i in range(len(g.word)):
            bid, mid = g.word[i]
            draw_glyph(start_x + i * 22, 108, bid, mid, 1, 0xff8896)

        ctext("ACTUAL CORRECT SPELLING:", 128, 0xb8c4dc, small=True)
        aw = g.actual_word
        ax = int(160 - len(aw) * 11)
        for i in range(len(aw)):
            bid, mid = aw[i]
            draw_glyph(ax + i * 22, 144, bid, mid, 1, 0x7effb2)

        ctext("CLICK, SPACE, OR R TO TRY AGAIN", 174, 0xffffff, small=True)
