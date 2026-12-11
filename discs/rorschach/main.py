# RORSCHACH
import math

class Obj:
    pass

g = Obj()
g.best = 0

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)

def lerp(a, b, f):
    return a + (b - a) * f

def hypot(a, b):
    return math.sqrt(a * a + b * b)

def rand_int(lo, hi):
    return int(rnd(hi - lo + 1)) + lo

def shuffle_list(items):
    arr = list(items)
    i = len(arr) - 1
    while i > 0:
        j = int(rnd(i + 1))
        tmp = arr[i]
        arr[i] = arr[j]
        arr[j] = tmp
        i -= 1
    return arr

def ctext(s, y, col, small=False):
    cw = 4 if small else 7
    x = int(160 - len(s) * cw * 0.5)
    text(s, x + 1, y + 1, 0x080a10, small=small)
    text(s, x, y, col, small=small)

def ltext(s, x, y, col, small=False):
    text(s, x + 1, y + 1, 0x080a10, small=small)
    text(s, x, y, col, small=small)

# --- Procedural Symmetrical Inkblot & Photo Reveal Renderer (120x78) ---
CARD_W = 120
CARD_H = 78
CARD_CX = 60
PAPER_COL = 0xf4efe3
INK_COL = 0x121319
INK_SOFT = 0x262833

def to_card(x, y):
    return int(x * 120 / 128), int(y * 78 / 88)

def c_dot(target, x, y, r, col):
    ix, iy = to_card(x, y)
    ir = int(r)
    if ir < 1:
        ir = 1
    paint(target, ix, iy, ir, col)

def c_line(target, x1, y1, x2, y2, r1, r2, steps, col):
    for i in range(steps + 1):
        f = i / float(steps)
        c_dot(target, lerp(x1, x2, f), lerp(y1, y2, f), lerp(r1, r2, f), col)

def c_blob(target, x, y, rx, ry, col):
    steps = max(4, int(max(rx, ry)))
    for i in range(-steps, steps + 1):
        f = i / float(steps)
        dx = f * rx
        dy = math.sqrt(max(0.0, 1.0 - f * f)) * ry
        c_dot(target, x + dx, y, max(1, int(dy)), col)

def c_band(target, y1, y2, col):
    # Fill horizontal strip across full card width
    r = 4
    yy = y1
    while yy <= y2 + r:
        for xx in range(0, 129, 6):
            c_dot(target, xx, yy, r, col)
        yy += 5

def c_box(target, x1, y1, x2, y2, col, r=2):
    yy = y1
    step = max(2, int(r * 1.4))
    while yy <= y2:
        xx = x1
        while xx <= x2:
            c_dot(target, xx, yy, r, col)
            xx += step
        yy += step

def sym_dot(x, y, r, col=0x121319, target="blot", distort=False):
    if distort:
        # Subtle deterministic Rorschach ink-bleed distortion
        wx = math.sin(y * 0.37 + x * 0.19) * 1.6
        wy = math.cos(x * 0.29 - y * 0.23) * 1.1
        x = x + wx
        y = y + wy
        r = r + (0.6 if ((int(x + y) % 3) == 0) else 0.0)
    ix, iy = to_card(x, y)
    ir = int(r)
    if ir < 1:
        ir = 1
    paint(target, ix, iy, ir, col)
    paint(target, CARD_W - ix, iy, ir, col)

def sym_line(x1, y1, x2, y2, r1, r2, steps=12, col=0x121319, target="blot", distort=False):
    for i in range(steps + 1):
        f = i / float(steps)
        x = lerp(x1, x2, f)
        y = lerp(y1, y2, f)
        r = lerp(r1, r2, f)
        sym_dot(x, y, r, col, target=target, distort=distort)

def sym_blob(x, y, rx, ry, col=0x121319, target="blot", distort=False):
    steps = max(4, int(max(rx, ry)))
    for i in range(-steps, steps + 1):
        f = i / float(steps)
        dx = f * rx
        dy = math.sqrt(max(0.0, 1.0 - f * f)) * ry
        sym_dot(x + dx, y, max(1, int(dy)), col, target=target, distort=distort)

def ink_specks(seed_val, count=12):
    # Deterministic symmetrical ink splatters
    s = seed_val * 97 + 13
    for i in range(count):
        s = (s * 1103515245 + 12345) & 0x7fffffff
        sx = 14 + (s % 46)
        s = (s * 1103515245 + 12345) & 0x7fffffff
        sy = 10 + (s % 68)
        sr = 1 if (i % 3 != 0) else 2
        sym_dot(sx, sy, sr, INK_SOFT)

def draw_blot_cheese_knife():
    # Distorted inkblot of a wedge of Swiss cheese on a stand
    for y in range(12, 60, 2):
        f = (y - 12) / 48.0
        half_w = 2 + f * 30
        jag = 3 if ((y // 4) % 2 == 0) else -1
        sym_line(64, y, 64 - half_w - jag, y + 1, 3, 2, 8, distort=True)
    sym_line(64, 58, 64, 78, 5, 4, 8, distort=True)
    sym_line(50, 59, 78, 59, 2, 2, 8, distort=True)
    sym_dot(52, 42, 4, PAPER_COL)
    sym_dot(58, 52, 3, PAPER_COL)
    sym_dot(64, 30, 3, PAPER_COL)
    ink_specks(1, 10)

def draw_reveal_cheese_knife():
    # Actual picture: A golden wedge of Swiss cheese on a serving stand
    c_band("reveal", 0, 58, 0xf2e8d5)
    c_band("reveal", 60, 88, 0x8c5a32)
    # Serving stand / plate base
    sym_line(64, 58, 64, 76, 5, 4, 8, 0xa8b3c2, target="reveal")
    sym_line(52, 77, 64, 77, 2, 3, 6, 0x7e8896, target="reveal")
    sym_line(34, 59, 64, 59, 2, 2, 10, 0xd8dfe8, target="reveal")
    # Cheese rind outline + golden wedge fill
    for y in range(12, 58, 2):
        f = (y - 12) / 46.0
        half_w = 2 + f * 30
        sym_line(64, y, 64 - half_w, y, 3, 2, 8, 0xf5c83b, target="reveal")
        sym_dot(64 - half_w, y, 2, 0xd48e1c, target="reveal")
    # Top highlight along ridge
    c_line("reveal", 64, 13, 64, 56, 2, 2, 10, 0xffe37a)
    # Swiss cheese holes (exact same spots as inkblot voids!)
    for hx, hy, hr in ((52, 42, 4), (58, 52, 3), (64, 30, 3)):
        sym_dot(hx, hy, hr + 1, 0xc78116, target="reveal")
        sym_dot(hx, hy, hr, 0xf2e8d5, target="reveal")

def draw_blot_butterfly_axe():
    # Distorted inkblot of a monarch butterfly
    sym_line(64, 14, 64, 76, 3, 2, 14, distort=True)
    sym_blob(44, 32, 16, 13, distort=True)
    sym_blob(36, 48, 12, 10, distort=True)
    sym_line(60, 30, 24, 20, 4, 5, 10, distort=True)
    sym_line(60, 46, 26, 58, 4, 4, 10, distort=True)
    sym_dot(36, 32, 3, PAPER_COL)
    sym_line(28, 58, 28, 72, 2, 1, 6, INK_SOFT, distort=True)
    sym_line(36, 56, 36, 68, 2, 1, 5, INK_SOFT, distort=True)
    ink_specks(2, 12)

def draw_reveal_butterfly_axe():
    # Actual picture: A bright monarch butterfly against a blue sky
    c_band("reveal", 0, 88, 0xc6e6f7)
    # Soft clouds
    c_blob("reveal", 22, 16, 12, 5, 0xf2f9fc)
    c_blob("reveal", 104, 70, 14, 5, 0xf2f9fc)
    # Black outer wing frame
    sym_blob(44, 32, 17, 14, 0x1d1716, target="reveal")
    sym_blob(36, 48, 13, 11, 0x1d1716, target="reveal")
    sym_line(60, 30, 24, 20, 4, 5, 10, 0x1d1716, target="reveal")
    sym_line(60, 46, 26, 58, 4, 4, 10, 0x1d1716, target="reveal")
    # Swallowtail tips
    sym_line(28, 58, 28, 70, 2, 1, 6, 0x1d1716, target="reveal")
    # Vibrant monarch orange inner wings
    sym_blob(45, 32, 13, 10, 0xf27916, target="reveal")
    sym_blob(38, 48, 9, 7, 0xff9f29, target="reveal")
    sym_line(58, 30, 28, 22, 3, 3, 8, 0xf27916, target="reveal")
    sym_line(58, 46, 31, 55, 3, 2, 8, 0xff9f29, target="reveal")
    # White monarch wing spots (matching inkblot voids!)
    sym_dot(36, 32, 3, 0xfff7e2, target="reveal")
    sym_dot(25, 22, 1, 0xfff7e2, target="reveal")
    sym_dot(27, 56, 1, 0xfff7e2, target="reveal")
    # Butterfly body & antennae
    c_line("reveal", 64, 22, 64, 66, 3, 2, 12, 0x241d1c)
    c_dot("reveal", 64, 20, 3, 0x241d1c)
    sym_line(62, 19, 54, 11, 1, 1, 6, 0x241d1c, target="reveal")
    sym_dot(54, 11, 1, 0x241d1c, target="reveal")

def draw_blot_pine_chainsaw():
    # Distorted inkblot of a snowy pine tree
    sym_line(64, 10, 64, 66, 3, 7, 14, distort=True)
    for i in range(5):
        yy = 18 + i * 9
        reach = 10 + i * 4.5
        sym_line(64, yy, 64 - reach, yy + 5, 3, 1, 7, distort=True)
        sym_line(64 - reach + 4, yy + 3, 64, yy + 6, 2, 2, 6, distort=True)
    sym_line(64, 66, 64, 80, 5, 3, 6, distort=True)
    sym_line(54, 70, 54, 78, 2, 2, 4, distort=True)
    ink_specks(3, 10)

def draw_reveal_pine_chainsaw():
    # Actual picture: A snowy evergreen pine tree in winter
    c_band("reveal", 0, 68, 0xcce3f5)
    c_band("reveal", 69, 88, 0xf2f7fc)
    # Brown trunk
    c_line("reveal", 64, 60, 64, 78, 5, 4, 8, 0x6e4226)
    # 5 layered evergreen tiers
    for i in range(5):
        yy = 18 + i * 9
        reach = 10 + i * 4.5
        sym_line(64, yy + 2, 64 - reach, yy + 6, 4, 2, 8, 0x1b6336, target="reveal")
        sym_line(64, yy, 64 - reach + 2, yy + 4, 3, 1, 8, 0x2d8c4e, target="reveal")
        # Snow resting on branch tips
        sym_line(64 - reach + 2, yy + 3, 64 - reach * 0.45, yy + 1, 2, 1, 5, 0xf4faff, target="reveal")
    # Tree top & golden star
    c_line("reveal", 64, 12, 64, 20, 2, 3, 5, 0x2d8c4e)
    c_dot("reveal", 64, 11, 3, 0xffd84a)
    c_dot("reveal", 64, 11, 1, 0xfff8cc)

def draw_blot_sun_head():
    # Distorted inkblot of a sunset over water with clouds & shimmering reflections
    sym_blob(64, 34, 22, 17, distort=True)
    sym_dot(55, 32, 4, PAPER_COL)
    sym_dot(64, 42, 3, PAPER_COL)
    sym_line(46, 46, 42, 74, 3, 1, 9, distort=True)
    sym_line(54, 48, 53, 78, 3, 1, 10, distort=True)
    sym_line(64, 50, 64, 72, 4, 1, 8, distort=True)
    sym_line(42, 26, 30, 18, 2, 1, 6, distort=True)
    sym_line(40, 36, 26, 36, 2, 1, 6, distort=True)
    ink_specks(4, 14)

def draw_reveal_sun_head():
    # Actual picture: A golden sunset over the ocean with clouds & water reflections
    c_band("reveal", 0, 22, 0x3b497a)
    c_band("reveal", 23, 38, 0xd96e52)
    c_band("reveal", 39, 49, 0xf2a752)
    c_band("reveal", 50, 88, 0x1e4470)
    # Sun rays
    sym_line(42, 26, 28, 17, 2, 1, 6, 0xffd15c, target="reveal")
    sym_line(40, 36, 24, 36, 2, 1, 6, 0xffd15c, target="reveal")
    # Glowing sun orb
    c_blob("reveal", 64, 34, 21, 16, 0xffb32e)
    c_blob("reveal", 64, 34, 15, 11, 0xffe46b)
    # Soft peach clouds drifting across the sun (the "eyes" in the blot!)
    sym_blob(55, 32, 5, 3, 0xfce1c7, target="reveal")
    c_blob("reveal", 64, 42, 5, 2, 0xfce1c7)
    # Shimmering reflections dripping onto the ocean
    sym_line(46, 51, 42, 74, 2, 1, 8, 0xffb83b, target="reveal")
    sym_line(54, 51, 53, 78, 3, 1, 9, 0xffd95c, target="reveal")
    c_line("reveal", 64, 51, 64, 73, 4, 1, 8, 0xffe885)

def draw_blot_crab_demon():
    # Distorted inkblot of a blue crab
    sym_blob(64, 44, 18, 12, distort=True)
    sym_line(48, 38, 32, 24, 5, 4, 8, distort=True)
    sym_line(32, 24, 44, 14, 4, 2, 7, distort=True)
    sym_line(28, 26, 36, 18, 3, 1, 5, distort=True)
    sym_line(48, 48, 26, 54, 3, 1, 7, distort=True)
    sym_line(50, 53, 30, 66, 3, 1, 7, distort=True)
    sym_line(56, 56, 44, 72, 2, 1, 6, distort=True)
    sym_dot(56, 40, 3, PAPER_COL)
    ink_specks(5, 10)

def draw_reveal_crab_demon():
    # Actual picture: A blue crab on a sandy shore
    c_band("reveal", 0, 34, 0x99d9e8)
    c_band("reveal", 35, 88, 0xe8d3a2)
    # Legs
    sym_line(48, 48, 26, 54, 3, 1, 7, 0x2d84bd, target="reveal")
    sym_line(50, 53, 30, 66, 3, 1, 7, 0x2d84bd, target="reveal")
    sym_line(56, 56, 44, 72, 2, 1, 6, 0xdf7538, target="reveal")
    # Raised arms & red-tipped pincers
    sym_line(48, 38, 32, 24, 4, 3, 8, 0x2d84bd, target="reveal")
    sym_line(32, 24, 44, 14, 4, 2, 7, 0xd94336, target="reveal")
    sym_line(28, 26, 36, 18, 3, 1, 5, 0xd94336, target="reveal")
    # Blue crab shell
    c_blob("reveal", 64, 44, 18, 12, 0x2574ab)
    c_blob("reveal", 64, 41, 12, 6, 0x4ca4d9)
    # Cute stalked eyes
    sym_dot(56, 38, 3, 0xfff8eb, target="reveal")
    sym_dot(56, 38, 1, 0x161a24, target="reveal")

def draw_blot_moth_dagger():
    # Distorted inkblot of a luna moth
    sym_line(64, 10, 64, 78, 3, 2, 16, distort=True)
    sym_line(64, 14, 22, 44, 4, 2, 12, distort=True)
    sym_line(22, 44, 58, 50, 2, 5, 10, distort=True)
    sym_blob(48, 38, 10, 8, distort=True)
    sym_line(42, 56, 64, 56, 3, 3, 6, distort=True)
    sym_line(58, 58, 44, 70, 3, 2, 6, distort=True)
    sym_dot(46, 36, 3, PAPER_COL)
    ink_specks(6, 10)

def draw_reveal_moth_dagger():
    # Actual picture: A glowing green luna moth in the night sky
    c_band("reveal", 0, 88, 0x1c2445)
    # Tiny stars
    for sx, sy in ((18, 14), (108, 18), (24, 74), (104, 68), (94, 12)):
        c_dot("reveal", sx, sy, 1, 0xf2ecc7)
    # Upper & lower sage-green wings
    sym_line(64, 16, 22, 44, 4, 2, 12, 0x76c776, target="reveal")
    sym_line(22, 44, 58, 50, 2, 5, 10, 0x76c776, target="reveal")
    sym_blob(48, 38, 11, 8, 0x9ce08d, target="reveal")
    sym_line(42, 56, 64, 56, 3, 3, 6, 0x6ab86a, target="reveal")
    sym_line(58, 58, 44, 72, 3, 1, 7, 0x8ad47f, target="reveal")
    # Purple & gold eyespots (matching inkblot voids!)
    sym_dot(46, 36, 4, 0x6b3e7d, target="reveal")
    sym_dot(46, 36, 2, 0xf7da65, target="reveal")
    # Fuzzy cream body & golden feathery antennae
    c_line("reveal", 64, 18, 64, 66, 3, 2, 12, 0xd9c69e)
    sym_line(62, 18, 54, 10, 2, 1, 6, 0xe8c366, target="reveal")

def draw_blot_octopus_monster():
    # Distorted inkblot of a friendly octopus
    sym_blob(64, 28, 18, 14, distort=True)
    sym_dot(56, 30, 2, PAPER_COL)
    sym_line(50, 38, 28, 48, 4, 2, 8, distort=True)
    sym_line(28, 48, 20, 62, 2, 1, 6, distort=True)
    sym_line(55, 40, 40, 58, 4, 2, 8, distort=True)
    sym_line(40, 58, 34, 74, 2, 1, 6, distort=True)
    sym_line(60, 42, 55, 64, 3, 2, 8, distort=True)
    sym_line(55, 64, 58, 76, 2, 1, 5, distort=True)
    ink_specks(7, 14)

def draw_reveal_octopus_monster():
    # Actual picture: A friendly coral-pink octopus underwater
    c_band("reveal", 0, 88, 0x1a5c75)
    # Bubbles
    for bx, by, br in ((20, 18, 2), (26, 12, 1), (106, 22, 2), (98, 14, 1)):
        c_dot("reveal", bx, by, br, 0x8be0f7)
    # 6 curling coral tentacles
    sym_line(50, 38, 28, 48, 4, 2, 8, 0xe65847, target="reveal")
    sym_line(28, 48, 20, 62, 2, 1, 6, 0xe65847, target="reveal")
    sym_line(55, 40, 40, 58, 4, 2, 8, 0xe65847, target="reveal")
    sym_line(40, 58, 34, 74, 2, 1, 6, 0xe65847, target="reveal")
    sym_line(60, 42, 55, 64, 3, 2, 8, 0xd64b3b, target="reveal")
    sym_line(55, 64, 58, 76, 2, 1, 5, 0xd64b3b, target="reveal")
    # Pale suction cups along tentacles
    for sx, sy in ((38, 44), (24, 56), (46, 52), (37, 68), (56, 62)):
        sym_dot(sx, sy, 1, 0xf7bfa8, target="reveal")
    # Bulbous head + shine
    c_blob("reveal", 64, 28, 18, 14, 0xe65847)
    c_blob("reveal", 59, 22, 6, 4, 0xf58873)
    # Big cute eyes & smile
    sym_dot(56, 30, 3, 0xfff9eb, target="reveal")
    sym_dot(56, 30, 1, 0x161a24, target="reveal")
    c_line("reveal", 61, 36, 67, 36, 1, 1, 4, 0x6b1d17)

def draw_blot_vase_skull():
    # Distorted inkblot of a golden trophy cup
    sym_line(36, 16, 64, 22, 4, 5, 8, distort=True)
    sym_line(38, 18, 54, 44, 5, 4, 9, distort=True)
    sym_line(54, 44, 42, 60, 4, 6, 7, distort=True)
    sym_line(42, 60, 64, 64, 6, 6, 6, distort=True)
    sym_line(64, 64, 64, 74, 4, 4, 4, distort=True)
    sym_line(44, 76, 64, 76, 3, 4, 6, distort=True)
    sym_dot(54, 28, 4, PAPER_COL)
    sym_line(36, 20, 34, 36, 2, 1, 5, INK_SOFT, distort=True)
    ink_specks(8, 10)

def draw_reveal_vase_skull():
    # Actual picture: A gleaming golden trophy cup on a wooden base
    c_band("reveal", 0, 88, 0x222947)
    c_blob("reveal", 64, 44, 34, 30, 0x2f3a61)
    # Curved gold trophy handles (framing the exact eye-voids!)
    sym_line(38, 18, 34, 34, 2, 2, 6, 0xd99e1e, target="reveal")
    sym_line(34, 34, 48, 40, 2, 2, 6, 0xd99e1e, target="reveal")
    # Trophy cup body
    sym_line(42, 18, 64, 20, 3, 4, 8, 0xf5c236, target="reveal")
    for y in range(20, 56, 3):
        f = (y - 20) / 36.0
        hw = lerp(20, 8, f)
        sym_line(64, y, 64 - hw, y, 3, 2, 6, 0xf2bd30, target="reveal")
    # Vertical highlight shine on cup
    c_line("reveal", 58, 22, 60, 52, 2, 1, 8, 0xffe98a)
    # Stem & mahogany base + plaque
    c_line("reveal", 64, 54, 64, 72, 4, 4, 6, 0xd99e1e)
    c_box("reveal", 44, 71, 84, 80, 0x6b3a22, r=3)
    c_box("reveal", 54, 74, 74, 78, 0xdce4f0, r=2)

def draw_blot_snowflake_spider():
    # Distorted inkblot of an ice snowflake
    sym_blob(64, 36, 6, 7, distort=True)
    sym_blob(64, 52, 8, 9, distort=True)
    sym_line(58, 34, 40, 20, 2, 1, 7, distort=True)
    sym_line(40, 20, 30, 12, 1, 1, 5, distort=True)
    sym_line(58, 40, 34, 34, 2, 1, 7, distort=True)
    sym_line(34, 34, 22, 40, 1, 1, 5, distort=True)
    sym_line(58, 46, 34, 52, 2, 1, 7, distort=True)
    sym_line(34, 52, 24, 64, 1, 1, 5, distort=True)
    sym_line(58, 54, 44, 68, 2, 1, 7, distort=True)
    sym_line(44, 68, 38, 78, 1, 1, 5, distort=True)
    ink_specks(9, 10)

def draw_reveal_snowflake_spider():
    # Actual picture: A sparkling crystalline snowflake in the winter sky
    c_band("reveal", 0, 88, 0x1a3254)
    # Distant snowfall
    for sx, sy in ((16, 16), (110, 24), (20, 72), (106, 74), (88, 12), (38, 78)):
        c_dot("reveal", sx, sy, 1, 0x9cd4f5)
    # Outer icy blue glow along all crystal branches
    sym_blob(64, 44, 10, 14, 0x66bce8, target="reveal")
    sym_line(58, 34, 30, 12, 2, 1, 10, 0x76c8f2, target="reveal")
    sym_line(58, 40, 22, 40, 2, 1, 10, 0x76c8f2, target="reveal")
    sym_line(58, 46, 24, 64, 2, 1, 10, 0x76c8f2, target="reveal")
    sym_line(58, 54, 38, 78, 2, 1, 10, 0x76c8f2, target="reveal")
    # Crisp bright frost-white inner crystal + tiny facets
    c_line("reveal", 64, 14, 64, 74, 2, 2, 14, 0xeef9ff)
    sym_blob(64, 44, 6, 9, 0xeef9ff, target="reveal")
    sym_line(58, 34, 32, 14, 1, 1, 9, 0xeef9ff, target="reveal")
    sym_line(58, 40, 24, 40, 1, 1, 9, 0xeef9ff, target="reveal")
    sym_line(58, 46, 26, 62, 1, 1, 9, 0xeef9ff, target="reveal")
    sym_line(58, 54, 40, 76, 1, 1, 9, 0xeef9ff, target="reveal")
    # Crystal tips
    for tx, ty in ((32, 14), (24, 40), (26, 62), (40, 76)):
        sym_dot(tx, ty, 2, 0xffffff, target="reveal")

def draw_blot_house_trap():
    # Distorted inkblot of a cozy cabin with a picket fence
    sym_line(64, 14, 28, 38, 4, 4, 10, distort=True)
    sym_line(32, 38, 32, 64, 5, 4, 8, distort=True)
    sym_line(32, 38, 64, 38, 4, 4, 8, distort=True)
    sym_line(32, 64, 64, 64, 4, 4, 8, distort=True)
    sym_line(44, 24, 44, 14, 3, 3, 4, distort=True)
    sym_dot(46, 48, 5, PAPER_COL)
    for tx in range(36, 65, 7):
        sym_line(tx, 64, tx + 3, 72, 2, 1, 4, distort=True)
    ink_specks(10, 10)

def draw_reveal_house_trap():
    # Actual picture: A cozy log cabin with glowing windows & a picket fence!
    c_band("reveal", 0, 58, 0xf2c299)
    c_band("reveal", 59, 88, 0x4b8749)
    # Chimney & puff of smoke
    c_box("reveal", 41, 14, 47, 28, 0x85322b, r=2)
    c_dot("reveal", 44, 10, 3, 0xf2efe8)
    c_dot("reveal", 48, 7, 2, 0xf2efe8)
    # Cabin walls
    c_box("reveal", 33, 38, 95, 64, 0x9c6238, r=3)
    for ly in range(42, 63, 5):
        c_line("reveal", 33, ly, 95, ly, 1, 1, 12, 0x7a4825)
    # Steep red-brown roof
    for y in range(14, 39, 2):
        f = (y - 14) / 25.0
        hw = f * 37
        sym_line(64, y, 64 - hw, y, 2, 2, 8, 0xa83b31, target="reveal")
    # Glowing warm windows (exact same spots as inkblot voids!)
    sym_dot(46, 48, 5, 0xffe278, target="reveal")
    sym_line(41, 48, 51, 48, 1, 1, 4, 0x6b3a1e, target="reveal")
    sym_line(46, 43, 46, 53, 1, 1, 4, 0x6b3a1e, target="reveal")
    # Wooden front door
    c_box("reveal", 59, 48, 69, 64, 0x5c331a, r=2)
    c_dot("reveal", 67, 56, 1, 0xffd85c)
    # White picket fence along bottom (the "bear-trap teeth" in the blot!)
    c_line("reveal", 34, 67, 94, 67, 1, 1, 14, 0xf2f0e6)
    for tx in range(36, 65, 7):
        sym_line(tx, 64, tx + 2, 72, 2, 1, 4, 0xf2f0e6, target="reveal")

BLOT_POOL = [
    ("cheese_knife", "SWISS CHEESE", draw_blot_cheese_knife, draw_reveal_cheese_knife, [
        ("SWISS CHEESE", -8, "NORMAL ENOUGH. CARRY ON."),
        ("SERRATED KNIFE", 28, "A JAGGED BLADE?! WRITE THAT DOWN!"),
        ("WEDDING CAKE", 10, "WHY DOES YOUR CAKE HAVE SERRATIONS?")
    ]),
    ("butterfly_axe", "MONARCH BUTTERFLY", draw_blot_butterfly_axe, draw_reveal_butterfly_axe, [
        ("BUTTERFLY", -10, "CLASSIC. TEXTBOOK NORMAL."),
        ("BLOODIED AXE", 30, "DOUBLE-BITTED?! SECURITY ON STANDBY."),
        ("FANCY BOWTIE", 6, "FORMALWEAR... WITH DRIPPING EDGES?")
    ]),
    ("pine_chainsaw", "SNOWY PINE TREE", draw_blot_pine_chainsaw, draw_reveal_pine_chainsaw, [
        ("PINE TREE", -8, "A QUIET FOREST. VERY HEALTHY."),
        ("CHAINSAW", 30, "ARE YOU HEARING REVVING TOO?"),
        ("ICE CREAM CONE", 12, "THAT CONE APPEARS TO HAVE FANGS.")
    ]),
    ("sun_head", "SUNSET OVER OCEAN", draw_blot_sun_head, draw_reveal_sun_head, [
        ("MELTING SUN", -8, "A LITTLE POETIC, BUT ACCEPTABLE."),
        ("SEVERED HEAD", 32, "EXCUSE ME?! UNDERLINING THAT TWICE."),
        ("SYRUP PANCAKE", 8, "UNSETTLINGLY DRIPPY BREAKFAST.")
    ]),
    ("crab_demon", "BLUE CRAB", draw_blot_crab_demon, draw_reveal_crab_demon, [
        ("BLUE CRAB", -10, "JUST SEAFOOD. VERY GROUNDED."),
        ("DEMON SKULL", 28, "HORNS AND FANGS? INTERESTING..."),
        ("CROISSANT", 12, "DO YOUR PASTRIES USUALLY PINCH?")
    ]),
    ("moth_dagger", "LUNA MOTH", draw_blot_moth_dagger, draw_reveal_moth_dagger, [
        ("HAWK MOTH", -8, "DRAWN TO THE LIGHT. GOOD."),
        ("RITUAL DAGGER", 30, "RITUAL?! MY HAND IS CRAMPING."),
        ("PAPER PLANE", 8, "AWFULLY SHARP CORNERS ON THAT FOLD.")
    ]),
    ("octopus_monster", "FRIENDLY OCTOPUS", draw_blot_octopus_monster, draw_reveal_octopus_monster, [
        ("OCTOPUS", -10, "MARINE LIFE. ENCOURAGING."),
        ("ELDRITCH BEAST", 28, "PLEASE STOP STARING INTO IT."),
        ("BROKEN UMBRELLA", 8, "STORMY WEATHER ON YOUR MIND?")
    ]),
    ("vase_skull", "GOLDEN TROPHY", draw_blot_vase_skull, draw_reveal_vase_skull, [
        ("TROPHY VASE", -8, "ADMIRING SYMMETRY. FINE."),
        ("POISON CHALICE", 28, "POISON?! WHO ARE YOU TOASTING?"),
        ("HOURGLASS", 8, "COUNTING DOWN TO WHAT, EXACTLY?")
    ]),
    ("snowflake_spider", "ICE SNOWFLAKE", draw_blot_snowflake_spider, draw_reveal_snowflake_spider, [
        ("SNOWFLAKE", -10, "WINTER CALM. VERY GOOD."),
        ("BLACK WIDOW", 26, "VENOMOUS. RECORDING THAT."),
        ("CRACKED MIRROR", 12, "BAD LUCK ON YOUR CONSCIENCE?")
    ]),
    ("house_trap", "COZY CABIN", draw_blot_house_trap, draw_reveal_house_trap, [
        ("COZY CABIN", -8, "HOME SWEET HOME. REASSURING."),
        ("STEEL BEAR TRAP", 30, "JAWS OF STEEL? CONCERNING."),
        ("ANGRY TOASTER", 12, "WHAT DID YOUR KITCHEN DO TO YOU?")
    ])
]

def render_blot_canvas(draw_fn, reveal_fn=None):
    canvas("blot", CARD_W, CARD_H, PAPER_COL)
    # Faint cardstock border + center fold crease
    for x in range(0, CARD_W, 4):
        paint("blot", x, 1, 1, 0xe2dccb)
        paint("blot", x, CARD_H - 2, 1, 0xe2dccb)
    for y in range(4, CARD_H - 4, 4):
        paint("blot", CARD_CX, y, 1, 0xd8d2c2)
    draw_fn()
    if reveal_fn is not None:
        canvas("reveal", CARD_W, CARD_H, PAPER_COL)
        reveal_fn()

def setup_round():
    card = g.deck[g.round]
    g.cur_choices = card["choices"]
    g.cur_reveal_label = card["reveal_label"]
    g.sel = 0
    g.state = "play"
    g.phase = "choose"
    g.round_timer = 14.0
    g.feedback_timer = 0.0
    g.reveal_t = 0.0
    render_blot_canvas(card["draw"], card["reveal"])
    sfx("card", 0.8)

def start_run():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "intro"
    g.intro_timer = 1.4
    g.submitted = False
    g.score = 0
    g.suspicion = 20
    g.disp_susp = 20.0
    g.round = 0
    g.rounds_passed = 0
    g.total_rounds = 8
    g.jailed = False
    g.bar_drop = 0.0
    g.shake = 0.0
    g.react_type = "neutral"
    g.react_timer = 0.0
    g.quip = "LET US BEGIN YOUR EVALUATION."
    g.quip_col = 0xe8e4d8
    g.last_delta = 0

    # Build shuffled 8-card deck with shuffled option positions
    pool = shuffle_list(BLOT_POOL)
    g.deck = []
    for i in range(g.total_rounds):
        name, reveal_label, draw_fn, reveal_fn, opts = pool[i]
        g.deck.append({
            "name": name,
            "reveal_label": reveal_label,
            "draw": draw_fn,
            "reveal": reveal_fn,
            "choices": shuffle_list(opts)
        })
    g.cur_reveal_label = g.deck[0]["reveal_label"]
    g.reveal_t = 0.0
    render_blot_canvas(g.deck[0]["draw"], g.deck[0]["reveal"])
    sfx("card", 0.7)

def end_run(jailed):
    g.jailed = jailed
    g.state = "over"
    s = clamp(g.suspicion, 0, 100)
    g.score = (100 - s) * 10 + g.rounds_passed * 50
    if g.score > g.best:
        g.best = g.score
    if not g.submitted:
        g.submitted = True
        detail = "JAILED" if jailed else f"SANE:{100 - s}%"
        challenge_submit(g.score, detail)

def pick_choice(idx):
    if g.phase != "choose":
        return
    label, delta, quip = g.cur_choices[idx]
    g.suspicion = clamp(g.suspicion + delta, 0, 100)
    g.last_delta = delta
    g.quip = quip
    if delta >= 20:
        g.react_type = "scribble"
        g.quip_col = 0xff6b6b
        g.shake = 0.18
        sfx("scribble", 0.9)
    elif delta > 0:
        g.react_type = "squint"
        g.quip_col = 0xf7c963
        sfx("scribble", 0.6)
    else:
        g.react_type = "nod"
        g.quip_col = 0x8be29a
        sfx("calm", 0.7)
    g.react_timer = 1.6

    if g.suspicion >= 100:
        g.bar_drop = 0.0
        g.shake = 0.35
        sfx("siren", 0.9)
        sfx("slam", 0.95)
        end_run(True)
        return

    g.rounds_passed += 1
    g.phase = "feedback"
    g.feedback_timer = 2.6
    g.reveal_t = 0.0

def trigger_timeout():
    g.suspicion = clamp(g.suspicion + 18, 0, 100)
    g.last_delta = 18
    g.quip = "SILENCE IS VERY TELLING. NOTED."
    g.quip_col = 0xff8a65
    g.react_type = "scribble"
    g.react_timer = 1.6
    g.shake = 0.14
    sfx("scribble", 0.85)
    if g.suspicion >= 100:
        g.bar_drop = 0.0
        g.shake = 0.35
        sfx("siren", 0.9)
        sfx("slam", 0.95)
        end_run(True)
        return
    g.rounds_passed += 1
    g.phase = "feedback"
    g.feedback_timer = 2.6
    g.reveal_t = 0.0

def advance_round():
    g.round += 1
    if g.round >= g.total_rounds:
        sfx("calm", 0.9)
        end_run(False)
    else:
        setup_round()

def _init():
    psx(1, 1)
    g.state = "title"
    g.submitted = False
    g.suspicion = 20
    g.disp_susp = 20.0
    g.round = 0
    g.rounds_passed = 0
    g.total_rounds = 8
    g.jailed = False
    g.bar_drop = 0.0
    g.shake = 0.0
    g.react_type = "neutral"
    g.react_timer = 0.0
    g.quip = "TAKE A SEAT. TELL ME WHAT YOU SEE."
    g.quip_col = 0xe8e4d8
    g.sel = 0
    g.phase = "choose"
    g.cur_choices = []
    g.cur_reveal_label = "MONARCH BUTTERFLY"
    g.intro_timer = 0.0
    g.round_timer = 14.0
    g.feedback_timer = 0.0
    g.reveal_t = 0.0
    render_blot_canvas(draw_blot_butterfly_axe, draw_reveal_butterfly_axe)

def _update():
    d = min(dt(), 0.05)
    g.disp_susp = lerp(g.disp_susp, float(g.suspicion), clamp(d * 8.0, 0.0, 1.0))
    if g.shake > 0.0:
        g.shake = max(0.0, g.shake - d)
    if g.react_timer > 0.0:
        g.react_timer = max(0.0, g.react_timer - d)
        if g.react_timer == 0.0:
            g.react_type = "neutral"

    if g.state == "title":
        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            start_run()
        return

    if g.state == "intro":
        g.intro_timer -= d
        if g.intro_timer <= 0.0 or ((btnp(4) or mouse_btnp(0) or keyp("space")) and g.intro_timer < 1.15):
            setup_round()
        return

    if g.state == "over":
        if g.jailed:
            g.bar_drop = min(1.0, g.bar_drop + d * 4.2)
        if btnp(4) or keyp("r") or keyp("space") or (mouse_btnp(0) and (not g.jailed or g.bar_drop >= 0.95)):
            start_run()
        return

    # Play state
    if keyp("r"):
        start_run()
        return

    if g.phase == "choose":
        g.round_timer -= d
        if g.round_timer <= 0.0:
            trigger_timeout()
            return

        # Mouse hover & click on 3 stacked buttons
        mx = mouse_x()
        my = mouse_y()
        hovered = -1
        for i in range(3):
            by = 164 + i * 19
            if 36 <= mx <= 284 and by <= my <= by + 16:
                hovered = i
                g.sel = i
        if mouse_btnp(0) and hovered >= 0:
            pick_choice(hovered)
            return

        # Number keys 1/2/3
        if keyp("1"):
            g.sel = 0
            pick_choice(0)
            return
        if keyp("2"):
            g.sel = 1
            pick_choice(1)
            return
        if keyp("3"):
            g.sel = 2
            pick_choice(2)
            return

        # Up/Down + Z/Space/Enter
        if btnp(2) or keyp("up"):
            g.sel = (g.sel - 1) % 3
        if btnp(3) or keyp("down"):
            g.sel = (g.sel + 1) % 3
        if btnp(4) or keyp("space") or keyp("enter"):
            pick_choice(g.sel)
            return

    elif g.phase == "feedback":
        g.reveal_t += d
        g.feedback_timer -= d
        if g.feedback_timer <= 0.0 or ((btnp(4) or mouse_btnp(0) or keyp("space")) and g.feedback_timer < 2.05):
            advance_round()

def draw_room():
    now = t()
    sx = 0.0
    sy = 0.0
    if g.shake > 0.0:
        sx = math.sin(now * 62.0) * g.shake * 0.14
        sy = math.cos(now * 54.0) * g.shake * 0.10

    if g.jailed:
        siren_flip = int(now * 6.0) % 2
        bg_col = 0x2c0e18 if siren_flip == 0 else 0x0e1b38
        cls(bg_col)
        fog(bg_col, 5.0, 14.0)
        light(0.3 if siren_flip == 0 else -0.3, 0.8, 0.5, 0.55)
    else:
        cls(0x1a161b)
        fog(0x1a161b, 5.5, 15.0)
        light(0.45, 0.78, 0.55, 0.52)

    cam(sx, 1.38 + sy, 2.15, 0.0, 0.96, -0.75, 58)

    # Floor & Back Wall
    plane(0, 0, -0.4, w=8, d=8, color=0x2c221c, tex=True, uv=4)
    cube(0, 1.8, -2.8, sx=8, sy=3.6, sz=0.2, color=0x382f2a)
    cube(0, 0.52, -2.68, sx=8, sy=1.05, sz=0.06, color=0x261d19)

    # Framed diploma (left back wall) & ticking clock (right back wall)
    cube(-1.38, 1.86, -2.67, sx=0.58, sy=0.44, sz=0.04, color=0x4a3121)
    cube(-1.38, 1.86, -2.64, sx=0.46, sy=0.32, sz=0.02, color=0xebe3cf)
    cube(-1.26, 1.76, -2.62, sx=0.07, sy=0.07, sz=0.02, color=0xb02e2e)

    cube(1.38, 1.92, -2.66, sx=0.38, sy=0.38, sz=0.05, color=0x36271d)
    cube(1.38, 1.92, -2.63, sx=0.30, sy=0.30, sz=0.02, color=0xeeeae0)
    ang = now * 1.4
    tube(1.38, 1.92, -2.61, 1.38 + math.sin(ang) * 0.11, 1.92 + math.cos(ang) * 0.11, -2.61, r=0.012, color=0x16181e)

    # Desk
    cube(0, 0.70, 0.12, sx=3.2, sy=0.09, sz=1.25, color=0x633d28)
    cube(0, 0.34, 0.68, sx=3.0, sy=0.68, sz=0.08, color=0x472a1a)

    # Red Alarm Button (left side of desk)
    cube(-0.92, 0.76, 0.18, sx=0.28, sy=0.05, sz=0.28, color=0x2e323d)
    btn_press = 0.03 if g.jailed else 0.0
    btn_glow = 0xff4444 if (g.suspicion >= 65 or g.jailed) else 0xd12c36
    cyl(-0.92, 0.785 - btn_press, 0.18, r=0.10, h=0.05, color=btn_glow)

    # Clipboard & Scribbling Pen (right side of desk)
    cube(0.92, 0.76, 0.15, sx=0.38, sy=0.02, sz=0.50, color=0x7a4e2e, ry=-0.16)
    cube(0.92, 0.775, 0.15, sx=0.31, sy=0.01, sz=0.42, color=0xf4f0e6, ry=-0.16)
    cube(0.92, 0.79, -0.04, sx=0.14, sy=0.03, sz=0.05, color=0xaab2be, ry=-0.16)

    scrib = g.react_type == "scribble"
    pen_dx = math.sin(now * 32.0) * 0.07 if scrib else 0.0
    pen_dz = math.cos(now * 26.0) * 0.04 if scrib else 0.0
    px = 0.90 + pen_dx
    pz = 0.16 + pen_dz
    tube(px, 0.80, pz, px + 0.12, 1.03, pz + 0.08, r=0.018, color=0x264882)

    # Desk Lamp (far right)
    cyl(1.32, 0.75, -0.22, r=0.12, h=0.04, color=0xb39759)
    tube(1.32, 0.78, -0.22, 1.24, 1.22, -0.18, r=0.022, color=0xb39759)
    cube(1.18, 1.20, -0.16, sx=0.28, sy=0.14, sz=0.22, color=0x2e8053, rz=0.22)
    sphere(1.18, 1.13, -0.16, r=0.05, color=0xffe494)

    # Psychiatrist behind desk (elevated slightly so glasses & brows peer over card)
    head_bob = 0.0
    brow_y = 0.0
    brow_tilt = 0.18 if g.suspicion < 55 else 0.34
    if g.react_type == "nod":
        head_bob = math.sin(now * 10.0) * 0.03
        brow_y = 0.03
        brow_tilt = -0.05
    elif g.react_type == "squint":
        brow_y = -0.015
        brow_tilt = 0.28
    elif g.react_type == "scribble":
        head_bob = -0.03 + math.sin(now * 18.0) * 0.012
        brow_y = 0.04
        brow_tilt = 0.38

    # Chair + Suit + Shirt + Tie
    cube(0, 1.38, -1.06, sx=0.76, sy=1.22, sz=0.12, color=0x2b221e)
    cube(0, 1.12, -0.78, sx=0.78, sy=0.72, sz=0.38, color=0x384152)
    cube(0, 1.28, -0.58, sx=0.22, sy=0.32, sz=0.04, color=0xf0ece2)
    cube(0, 1.20, -0.55, sx=0.08, sy=0.34, sz=0.04, color=0xa32a33)

    # Neck & Head
    cyl(0, 1.44, -0.78, r=0.10, h=0.16, color=0xe6be9e)
    hy = 1.72 + head_bob
    sphere(0, hy, -0.76, r=0.22, color=0xedc5a5)
    # Graying hair temples
    cube(-0.20, hy + 0.03, -0.78, sx=0.06, sy=0.14, sz=0.22, color=0x888d98)
    cube(0.20, hy + 0.03, -0.78, sx=0.06, sy=0.14, sz=0.22, color=0x888d98)
    cube(0, hy + 0.14, -0.84, sx=0.36, sy=0.10, sz=0.28, color=0x888d98)

    # Glasses (frames + reflective lenses + bridge)
    lens_col = 0xeffaff if (int(now * 2.5) % 4 == 0) else 0xc8e1f0
    cube(-0.085, hy + 0.02, -0.54, sx=0.12, sy=0.08, sz=0.03, color=0x16181e)
    cube(0.085, hy + 0.02, -0.54, sx=0.12, sy=0.08, sz=0.03, color=0x16181e)
    cube(-0.085, hy + 0.02, -0.535, sx=0.09, sy=0.055, sz=0.032, color=lens_col)
    cube(0.085, hy + 0.02, -0.535, sx=0.09, sy=0.055, sz=0.032, color=lens_col)
    cube(0, hy + 0.03, -0.54, sx=0.06, sy=0.02, sz=0.02, color=0x16181e)

    # Eyebrows & Mustache
    cube(-0.085, hy + 0.095 + brow_y, -0.53, sx=0.12, sy=0.028, sz=0.03, color=0x4a4d55, rz=brow_tilt)
    cube(0.085, hy + 0.095 + brow_y, -0.53, sx=0.12, sy=0.028, sz=0.03, color=0x4a4d55, rz=-brow_tilt)
    cube(0, hy - 0.08, -0.54, sx=0.14, sy=0.035, sz=0.04, color=0x686c78)

    # Arms
    if g.jailed or g.suspicion >= 75:
        tube(-0.34, 1.24, -0.74, -0.88, 0.86 - btn_press, 0.14, r=0.06, color=0x384152)
    else:
        tube(-0.34, 1.24, -0.74, -0.44, 0.78, -0.18, r=0.06, color=0x384152)
    tube(0.34, 1.24, -0.74, px + 0.05, 0.94, pz + 0.06, r=0.06, color=0x384152)

    # 3D Iron Jail Bars Slamming Down!
    if g.jailed:
        drop_y = lerp(2.8, 0.0, g.bar_drop)
        for bx in (-1.2, -0.8, -0.4, 0.0, 0.4, 0.8, 1.2):
            cyl(bx, drop_y, 1.35, r=0.045, h=2.6, color=0x585f6b)
        cube(0, drop_y + 0.75, 1.35, sx=2.8, sy=0.08, sz=0.09, color=0x424852)
        cube(0, drop_y + 1.85, 1.35, sx=2.8, sy=0.08, sz=0.09, color=0x424852)

def draw_inkblot_card(cx, cy, show_reveal=False):
    # Subtle drop shadow & crisp frame around the procedural blot / reveal canvas
    rect(cx - 3, cy - 3, CARD_W + 6, CARD_H + 6, 0xa006080c)
    revealed = show_reveal and g.reveal_t >= 0.16
    frame_col = 0xf0c954 if revealed else 0xd8d2c2
    rect(cx - 2, cy - 2, CARD_W + 4, CARD_H + 4, frame_col)
    if revealed:
        image("reveal", cx, cy, CARD_W, CARD_H)
    else:
        image("blot", cx, cy, CARD_W, CARD_H)

    # Smooth flash transition revealing the actual picture underneath the inkblot
    if show_reveal and g.reveal_t < 0.52:
        if g.reveal_t < 0.16:
            fa = int((g.reveal_t / 0.16) * 215)
        else:
            fa = int((1.0 - (g.reveal_t - 0.16) / 0.36) * 215)
        fa = clamp(fa, 0, 220)
        if fa > 4:
            rect(cx, cy, CARD_W, CARD_H, (fa << 24) | 0xffffff)

    # Thumb tips gripping lower corners
    rect(cx - 4, cy + CARD_H - 18, 8, 12, 0xdcb498)
    rect(cx + CARD_W - 4, cy + CARD_H - 18, 8, 12, 0xdcb498)

def draw_hud():
    rect(0, 0, 320, 22, 0xd8101218)
    rect(0, 22, 320, 1, 0x3b4052)

    # Round counter
    r_disp = min(g.round + 1, g.total_rounds)
    ltext(f"BLOT {r_disp}/{g.total_rounds}", 8, 6, 0xe8e4d8)

    # Suspicion meter
    ltext("SUSP", 76, 6, 0xb8becd)
    bx = 108
    by = 6
    bw = 96
    bh = 10
    rect(bx, by, bw, bh, 0x1c202b)
    fill_w = int(clamp(g.disp_susp, 0.0, 100.0) * (bw - 2) / 100.0)
    if g.disp_susp < 45:
        bar_col = 0x55c46b
    elif g.disp_susp < 75:
        bar_col = 0xf0b241
    else:
        bar_col = 0xe84848
    if fill_w > 0:
        rect(bx + 1, by + 1, fill_w, bh - 2, bar_col)
    ltext(f"{int(g.suspicion)}%", bx + bw + 5, 6, bar_col)

    # Timer or Best
    if g.state == "play" and g.phase == "choose":
        t_col = 0xe84848 if g.round_timer < 4.5 else 0xc8cedc
        ltext(f"{int(math.ceil(g.round_timer))}s", 290, 6, t_col)
    elif g.best > 0:
        ltext(f"HI {g.best}", 256, 6, 0xf0c954)

def _draw():
    draw_room()

    if g.state == "title":
        draw_inkblot_card(100, 80)
        rect(0, 0, 320, 34, 0xc80e1018)
        ctext("RORSCHACH", 6, 0xf4efe3)
        ctext("PSYCHOLOGICAL EVALUATION - AVOID JAIL", 22, 0xc9b478, small=True)

        rect(28, 168, 264, 46, 0xd812141e)
        rect(28, 168, 264, 1, 0x4b5266)
        rect(28, 213, 264, 1, 0x4b5266)
        ctext("PRESS [SPACE] OR CLICK TO BEGIN", 176, 0xf2d16b)
        ctext("1/2/3 OR CLICK ANSWER  -  W/S+Z SELECT", 195, 0xb8c0d0, small=True)
        if g.best > 0:
            ctext(f"BEST SCORE: {g.best}", 224, 0x8be29a, small=True)
        return

    if g.state == "intro":
        draw_hud()
        rect(28, 168, 264, 40, 0xd812141e)
        ctext("DOCTOR IS PREPARING CARD 1...", 177, 0xf4efe3)
        ctext("ANSWER HONESTLY. OR... WISELY.", 194, 0xf0c954, small=True)
        return

    if g.state == "play":
        draw_hud()
        draw_inkblot_card(100, 74, show_reveal=(g.phase == "feedback"))

        if g.phase == "choose":
            ctext("WHAT DO YOU SEE?", 155, 0xe8e4d8, small=True)
            for i in range(3):
                label, _, _ = g.cur_choices[i]
                by = 164 + i * 19
                selected = (i == g.sel)
                bg = 0xe8242b3d if selected else 0xd8141722
                border = 0xf0c954 if selected else 0x3b4254
                rect(36, by, 248, 16, bg)
                rect(36, by, 248, 1, border)
                rect(36, by + 15, 248, 1, border)
                txt_col = 0xfff3c4 if selected else 0xdce0ea
                ltext(f"[{i + 1}] {label}", 48, by + 2, txt_col)
        else:
            # Reveal caption right below the transformed photo card
            if g.reveal_t >= 0.16:
                ctext(f"IT WAS: {g.cur_reveal_label}", 155, 0xf4d35e, small=True)
            # Feedback speech banner
            rect(22, 166, 276, 48, 0xe012141e)
            rect(22, 166, 276, 1, g.quip_col)
            rect(22, 213, 276, 1, g.quip_col)
            ctext(g.quip, 173, g.quip_col, small=True)
            if g.last_delta > 0:
                ctext(f"SUSPICION +{g.last_delta}%", 188, 0xff6b6b)
            else:
                ctext(f"SUSPICION {g.last_delta}%", 188, 0x8be29a)
            ctext("CLICK OR [SPACE] FOR NEXT CARD", 204, 0x8e98ad, small=True)

        rect(0, 224, 320, 16, 0xc80e1018)
        ctext("1/2/3 OR CLICK CHOICE  -  R: RESTART", 228, 0x9aa2b4, small=True)
        return

    if g.state == "over":
        draw_hud()
        if not g.jailed or g.bar_drop >= 0.45:
            rect(24, 44, 272, 158, 0xe610121b)
            border = 0xff4c4c if g.jailed else 0x6ce085
            rect(24, 44, 272, 2, border)
            rect(24, 200, 272, 2, border)

            if g.jailed:
                ctext("STRAIGHT TO JAIL!", 54, 0xff5252)
                ctext(g.quip, 74, 0xf2c9c9, small=True)
                ctext(f"IT WAS ACTUALLY: {g.cur_reveal_label}", 88, 0xf4d35e, small=True)
                ctext("SUSPICION REACHED 100%", 102, 0xff9494, small=True)
            else:
                ctext("CERTIFIED SANE (MOSTLY)", 58, 0x72eb8c)
                sub = "SUSPICIOUSLY NORMAL." if g.suspicion == 0 else "FREE TO GO. FOR NOW."
                ctext(sub, 79, 0xd8eedd, small=True)
                ctext(f"FINAL SUSPICION: {int(g.suspicion)}%", 96, 0xf0c954, small=True)

            ctext(f"BLOTS PASSED: {g.rounds_passed}/{g.total_rounds}", 120, 0xdce0ea, small=True)
            ctext(f"SCORE: {g.score}", 135, 0xf4efe3)
            ctext(f"BEST: {g.best}", 153, 0xf0c954, small=True)
            ctext("PRESS [SPACE] OR [R] TO PLAY AGAIN", 176, 0xb8c0d0, small=True)
