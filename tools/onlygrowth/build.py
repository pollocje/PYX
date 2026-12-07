# Builds the ONLY GROWTH disc's map, textures, models and sounds (discs/onlygrowth/).
#
#   python tools/onlygrowth/build.py
#
# Mission 1, "Grand Opening": the Developer's tower, built on top of what's left of Honest Ed's.
# Three levels stacked in one map (they're far apart vertically, and each one is closed in):
#   y = -8   the hideout, in the buried bones of Honest Ed's
#   y =  0   the tower's ground floor: lobby, back-of-house, loading dock, and Bloor St outside
#   y = 60   the penthouse, where the opening party is
# A stair tunnel climbs from the hideout into the tower's utility room. The two elevators
# (main and service) are handled by main.py: same x/z on each level, it just moves you.
import os
import random

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
DISC = os.path.join(HERE, "..", "..", "discs", "onlygrowth")
random.seed(7)

lines = []
things = []


def brush(x0, y0, z0, x1, y1, z1, color, tex="-", solid=1):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    if x1 - x0 < 1e-3 or y1 - y0 < 1e-3 or z1 - z0 < 1e-3:
        return
    lines.append("brush %g %g %g %g %g %g %06x %s %d" % (x0, y0, z0, x1 - x0, y1 - y0, z1 - z0, color, tex, solid))


def thing(kind, name, x, y, z, yaw=0, pitch=0):
    things.append("thing %s %s %g %g %g %g %g" % (kind, name or "-", x, y, z, yaw, pitch))


def wall_x(x, z0, z1, y0, y1, color, tex="-", gaps=(), t=0.3):
    """A wall along z at x (thickness t), with door gaps (za, zb[, top]) cut out."""
    z = z0
    for g in sorted(gaps):
        za, zb = g[0], g[1]
        top = g[2] if len(g) > 2 else y0 + 2.3
        brush(x - t / 2, y0, z, x + t / 2, y1, za, color, tex)
        brush(x - t / 2, top, za, x + t / 2, y1, zb, color, tex)  # over the door
        z = zb
    brush(x - t / 2, y0, z, x + t / 2, y1, z1, color, tex)


def cab(cx, y, color, tex):
    """An elevator car, 3 m wide, set into the north wall (opening at z = -32, back at z = -34.6)."""
    brush(cx - 1.6, y - 0.4, -34.6, cx + 1.6, y, -32, 0x6a645c, "-")              # floor
    brush(cx - 1.6, y + 2.6, -34.6, cx + 1.6, y + 3.0, -32, 0xd8d4cc, "-")        # ceiling
    brush(cx - 1.75, y, -34.6, cx - 1.5, y + 2.6, -32, color, tex)                 # sides
    brush(cx + 1.5, y, -34.6, cx + 1.75, y + 2.6, -32, color, tex)
    brush(cx - 1.6, y, -34.9, cx + 1.6, y + 2.6, -34.6, color, tex)               # back
    thing("light_tube", "-", cx, y + 2.55, -33.3)


def wall_z(z, x0, x1, y0, y1, color, tex="-", gaps=(), t=0.3):
    x = x0
    for g in sorted(gaps):
        xa, xb = g[0], g[1]
        top = g[2] if len(g) > 2 else y0 + 2.3
        brush(x, y0, z - t / 2, xa, y1, z + t / 2, color, tex)
        brush(xa, top, z - t / 2, xb, y1, z + t / 2, color, tex)
        x = xb
    brush(x, y0, z - t / 2, x1, y1, z + t / 2, color, tex)


# =====================================================================================
# HIDEOUT: Honest Ed's, buried. y = -8 floor, -4.4 ceiling. x -14..14, z -2..30
# =====================================================================================
HY, HC = -8.0, -4.4
brush(-14, HY - 0.3, -2, 14, HY, 30, 0xb8aa98, "lino")                 # the old store floor
# ceiling: the development's foundation slab, with the stair well cut out at x 8..10 near the north wall
brush(-14, HC, -2, 8, HC + 0.4, 30, 0x5a5650, "slab")
brush(10, HC, -2, 14, HC + 0.4, 30, 0x5a5650, "slab")
brush(8, HC, 2, 10, HC + 0.4, 30, 0x5a5650, "slab")
wall_z(30, -14, 14, HY, HC, 0x8a6a50, "oldwall")                        # south
wall_x(-14, -2, 30, HY, HC, 0x8a6a50, "oldwall")                        # west
wall_x(14, -2, 30, HY, HC, 0x8a6a50, "oldwall")                         # east
wall_z(-2, -14, 14, HY, HC, 0x8a6a50, "oldwall", gaps=[(8, 10, HC)])    # north, the tunnel goes through
# columns, some wrapped in the old store's red and yellow
for cx in (-8, -2, 4):
    for cz in (4, 12, 20, 26):
        c = 0xc8382c if (cx + cz) % 3 == 0 else 0x9a8e7c
        brush(cx - 0.3, HY, cz - 0.3, cx + 0.3, HC, cz + 0.3, c, "column")
# collapsed bits: a slab that came down at an angle, rubble heaps
brush(-13.5, HY, 21, -10, HY + 1.1, 29.5, 0x6a6660, "slab")
brush(-13.5, HY + 1.1, 23, -11, HY + 1.8, 29.5, 0x6a6660, "slab")
# the old marquee sign, propped against the south wall (texture: HONEST ED'S, bulbs)
brush(-6, HY, 29.4, 6, HY + 3.2, 29.8, 0xffffff, "marquee", 1)
# hand-painted slogan boards
brush(-13.8, HY + 1.2, 6, -13.6, HY + 2.6, 12, 0xffffff, "slogan1")
brush(-13.8, HY + 1.2, 14, -13.6, HY + 2.6, 20, 0xffffff, "slogan2")
brush(13.6, HY + 1.2, 10, 13.8, HY + 2.6, 16, 0xffffff, "slogan3")
brush(13.6, HY + 1.2, 18, 13.8, HY + 2.6, 24, 0xffffff, "slogan4")
# mission board: corkboard on the north wall, west of the tunnel
brush(-4, HY + 0.9, -1.85, 2, HY + 2.9, -1.65, 0xffffff, "board")
thing("board", "mission", -1, HY, -0.5)
# kitchen corner: counter, shelves of cans
brush(8, HY, 26.5, 13.8, HY + 0.95, 29.8, 0x7a6a58, "wood")
brush(13, HY, 18.5, 13.8, HY + 2.4, 25.5, 0x6a5a48, "shelf")
# bargain bins and tables
for (bx, bz) in ((-9, 8), (-9, 15), (0, 16), (6, 9), (6, 18)):
    brush(bx - 1.2, HY, bz - 0.7, bx + 1.2, HY + 0.8, bz + 0.7, 0xc84030, "bin")
# cots along the east wall
for i in range(4):
    z = 3 + i * 3.2
    brush(11.2, HY, z, 13.6, HY + 0.45, z + 1.0, 0x5a6a48, "cot")
thing("player_start", "-", -1, HY, 2.5, 180)
thing("hideout", "-", 0, HY, 14)
# the cell (they sit and wait)
thing("comrade", "mara", 9.5, HY, 27.5, 200)
thing("comrade", "jules", 12.3, HY, 6.0, 270)
thing("comrade", "old_sam", -6.5, HY, 2.0, 160)
# bulbs strung across (drawn by main.py)
for i in range(9):
    thing("bulbs", "-", -12 + i * 3, HC - 0.3, 4 + (i % 3) * 9)

# ---- the stair tunnel: from the hideout's north wall (z -2, y -8) up to the tower (z -18, y 0)
TUN_X0, TUN_X1 = 8, 10
N = 32
for i in range(N):
    za, zb = -2 - 0.5 * i, -2 - 0.5 * (i + 1)
    top = HY + 0.25 * (i + 1)
    brush(TUN_X0, top - 0.25 if i else HY - 0.3, zb, TUN_X1, top, za, 0x6a665e, "concrete")
    if top + 2.5 < -0.25:  # roofed until it reaches the tower's floor
        brush(TUN_X0, top + 2.5, zb, TUN_X1, top + 2.9, za, 0x4a4842, "concrete")
wall_x(TUN_X0 - 0.15, -18, -2, HY, 0, 0x5a5650, "concrete")
wall_x(TUN_X1 + 0.15, -18, -2, HY, 0, 0x5a5650, "concrete")
thing("light_tube", "-", 9, -5.5, -6)
thing("light_tube", "-", 9, -3.0, -11)

# =====================================================================================
# GROUND FLOOR (y 0). Tower footprint x -16..16, z -32..0. Bloor St is south (z > 0).
# =====================================================================================
GY = 0.0
# the tower's floor, with the stair well (x 8..10, z -12..-18) open
brush(-16, -0.4, -32, 8, GY, 0, 0xc8c2b4, "tile")
brush(10, -0.4, -32, 16, GY, 0, 0xa8a89c, "concrete")
brush(8, -0.4, -32, 10, GY, -18, 0xa8a89c, "concrete")
brush(8, -0.4, -12, 10, GY, 0, 0xa8a89c, "concrete")
# outside: street and sidewalks
brush(-40, -0.6, 0, 40, -0.1, 30, 0x3a3a3c, "asphalt")                    # Bloor
brush(-40, -0.6, 0, 40, 0.0, 4, 0x8a8680, "sidewalk")                     # north sidewalk
brush(-40, -0.6, 16, 40, 0.0, 22, 0x8a8680, "sidewalk")                   # south sidewalk
brush(16, -0.6, -40, 26, -0.1, 0, 0x3a3a3c, "asphalt")                    # the loading lane, east
brush(-40, -0.6, -40, -16, -0.1, 0, 0x3a3a3c, "asphalt")                  # Bathurst-ish, west

GH = 6.0  # ground floor height
# exterior walls: the lobby's south face is glass (drawn by main.py), with the entrance gap
wall_z(-32, -16, 16, GY, GH, 0xd8d2c4, "panel", gaps=[(-10, -7, 2.6), (12, 15, 2.6)])  # north; elevator shafts
wall_x(-16, -32, 0, GY, GH, 0xd8d2c4, "panel")
wall_x(16, -32, 0, GY, GH, 0x9a968a, "panel", gaps=[(-8, -3, 3.6)])      # loading dock door
wall_z(0, 2, 16, GY, GH, 0x9a968a, "panel")                                # back-of-house south
# lobby south: glass with a frame, the gap is the doors
brush(-16, GY, -0.15, 2, GY + 0.15, 0.15, 0x2a2a2a, "-")                   # sill
brush(-16, GH - 0.6, -0.15, 2, GH, 0.15, 0xd8d2c4, "panel")                # header
for x in (-16, -12, -8.5, -5.5, -2, 2):
    brush(x - 0.1, GY, -0.15, x + 0.1, GH, 0.15, 0x3a3a3a, "-")
thing("glass", "lobby", -16, GY + 0.15, 0, 7.5, GH - 0.75)                 # x, y, z, length, height
thing("glass", "lobby", -5.5, GY + 0.15, 0, 7.5, GH - 0.75)                # (the doors are open)
thing("door_gap", "lobby", -8.5, GY, -5.5)
# ceilings
brush(-16, GH + 1.2, -32, 2, GH + 1.6, 0, 0xe0dcd2, "-")                   # lobby: double height
brush(2, 3.2, -32, 16, 3.6, 0, 0xb4b8a8, "ceiltile")                       # back-of-house: low
brush(2, 3.6, -32, 16, GH + 1.6, 0, 0x8a8a80, "-")
# partition between lobby and back-of-house (x 2), with the staff door
wall_x(2, -32, 0, GY, GH + 1.2, 0xd8d2c4, "panel", gaps=[(-6, -4.8, 2.2)])
thing("door", "staff", 2, GY, -5.4, 90)
# ---- lobby: greige, almost empty
brush(-12, GY, -16, -6, GY + 1.1, -14.6, 0xd8d0c0, "marble")               # security desk
brush(-12, GY + 1.1, -16.1, -6, GY + 1.18, -14.5, 0x2a2826, "-")
thing("guard", "desk", -9, GY, -17, 0)
thing("sculpture", "lobby", -6.5, GY, -7)                                  # the chrome dog, small version
brush(-15.6, GY, -30, -14.6, GY + 1.4, -20, 0x6a7a58, "livewall")          # the dying living wall
brush(-15.9, 1.5, -30, -15.7, 5.5, -20, 0x6a7a58, "livewall")
thing("elevator", "main", -8.5, GY, -33)
cab(-8.5, GY, 0xb8a88a, "chrome")
thing("art", "ugly_lobby", -15.8, 3.6, -10, 90)
# ---- back-of-house: corridor x 2..5, rooms east
BH = 3.2
wall_x(5, -32, -10, GY, BH, 0xb0b4a0, "panel2", gaps=[(-15.5, -14.3), (-31.5, -22.5, BH)])
wall_z(-10, 5, 16, GY, BH, 0xb0b4a0, "panel2")
wall_z(-12, 5, 16, GY, BH, 0xb0b4a0, "panel2")
wall_z(-20, 5, 16, GY, BH, 0xb0b4a0, "panel2")
wall_z(-22, 5, 16, GY, BH, 0xb0b4a0, "panel2", gaps=[(6, 11, BH)])
wall_x(12, -20, -12, GY, BH, 0xb0b4a0, "panel2", gaps=[(-17, -15.8)])
# stairwell rail round the hole
brush(7.8, GY, -18, 8, GY + 1.0, -12, 0x6a6a60, "-")
brush(10, GY, -18, 10.2, GY + 1.0, -12, 0x6a6a60, "-")
brush(8, GY, -11.9, 10, GY + 1.0, -11.7, 0x6a6a60, "-")
thing("light_tube", "-", 3.5, 3.1, -4)
thing("light_tube", "-", 3.5, 3.1, -12)
thing("light_tube", "-", 3.5, 3.1, -20)
thing("light_tube", "-", 3.5, 3.1, -28)
thing("light_tube", "-", 8.5, 3.1, -16)
thing("light_tube", "-", 14, 3.1, -16)
thing("light_tube", "-", 10, 3.1, -27)
thing("light_tube", "-", 10, 3.1, -5)
# the loading dock (x 5..16, z -10..0): a raised dock edge, pallets, a mountain of returns
brush(15, GY, -9.8, 16, GY + 0.1, -0.2, 0x5a5a52, "-")
for (cx, cz, n) in ((7, -8, 4), (8.5, -8, 3), (7, -6.5, 2), (12.5, -2, 5), (13.8, -2, 4), (12.5, -0.8, 3)):
    thing("boxes", "-", cx, GY, cz, n)
# returns room (x 12..16, z -20..-12): boxes floor to ceiling
for i in range(14):
    thing("boxes", "-", 12.6 + (i % 4) * 0.9, GY, -19.4 + (i // 4) * 1.8, 2 + (i * 7) % 3)
# utility room clutter: water heaters, a desk with a dead monitor
brush(5.3, GY, -19.6, 6.5, GY + 2.2, -18.4, 0x8a9088, "-")
brush(5.3, GY, -13.6, 7.4, GY + 0.8, -12.4, 0x7a6a58, "wood")
# service lobby (x 5..16, z -32..-22): catering carts, linen
thing("cart", "-", 7, GY, -28)
thing("cart", "-", 8.4, GY, -28.3)
thing("cart", "-", 13, GY, -24)
thing("uniform", "caterer", 15.4, GY, -25.5)
thing("elevator", "service", 13.5, GY, -33)
cab(13.5, GY, 0x8a8e88, "panel2")
for (cx, cz, n) in ((5.8, -31, 3), (6.6, -31.2, 2), (15.3, -31, 4)):
    thing("boxes", "-", cx, GY, cz, n)
thing("guard", "dock", 10, GY, -5, 270)
thing("worker", "-", 7.5, GY, -24.5, 120)
thing("worker", "-", 3.5, GY, -9, 0)
# ---- outside: Bloor, the 99%. Shops on the south side, market stalls, string lights
for i in range(8):
    x0 = -38 + i * 9.5
    h = 7 + (i * 5) % 5
    brush(x0, 0, 22, x0 + 9, h, 30, [0x8a6a58, 0x9a7a5a, 0x6a5a5a, 0x7a6a50][i % 4], "shopfront")
for i in range(6):
    x = -30 + i * 9
    thing("stall", "-", x, 0, 18.5, 0)
    thing("stringlight", "-", x, 3.6, 10)
thing("people", "-", -20, 0, 18)
thing("people", "-", -4, 0, 19)
thing("people", "-", 12, 0, 18)
# the lane east, behind a fence; west and north close off with buildings
brush(26, 0, -40, 27, 4, 30, 0x5a5a5a, "fence")
brush(-40, 0, -40, 26, 10, -38, 0x4a4a48, "brick")
brush(-41, 0, -40, -40, 10, 30, 0x4a4a48, "brick")
brush(-40, 0, 30, 27, 10, 31, 0x4a4a48, "brick")
brush(-40, 0, -38, -28, 14, -6, 0x6a5a50, "shopfront")   # the block across "Bathurst"
thing("outside", "-", 0, 0, 10)

# =====================================================================================
# PENTHOUSE (y 60). Same footprint. Floor-to-ceiling glass all round (main.py draws it).
# =====================================================================================
PY, PH = 60.0, 4.2
brush(-16, PY - 0.4, -32, 16, PY, 0, 0xd0c8b8, "oak")
brush(-16.5, PY + PH, -32.5, 16.5, PY + PH + 0.4, 0.5, 0xeeeae2, "-")
# glass walls: a sill you can't step over, mullions every 4 m, a header. The north side has the two
# elevator cores in it (opaque, with their doors).


def glass_run(x0, z0, x1, z1):
    if abs(x1 - x0) < 0.01 and abs(z1 - z0) < 0.01:
        return
    if z0 == z1:
        brush(x0, PY, z0 - 0.15, x1, PY + 0.55, z0 + 0.15, 0xe8e4da, "-")
        brush(x0, PY + PH - 0.3, z0 - 0.15, x1, PY + PH, z0 + 0.15, 0xe8e4da, "-")
        x = x0
        while x <= x1 + 0.01:
            brush(x - 0.08, PY, z0 - 0.15, x + 0.08, PY + PH, z0 + 0.15, 0xb8b4aa, "-")
            x += 4
        thing("glass", "-", x0, PY + 0.55, z0, x1 - x0, PH - 0.85)
    else:
        brush(x0 - 0.15, PY, z0, x0 + 0.15, PY + 0.55, z1, 0xe8e4da, "-")
        brush(x0 - 0.15, PY + PH - 0.3, z0, x0 + 0.15, PY + PH, z1, 0xe8e4da, "-")
        z = z0
        while z <= z1 + 0.01:
            brush(x0 - 0.08, PY, z - 0.08, x0 + 0.08, PY + PH, z + 0.08, 0xb8b4aa, "-")
            z += 4
        thing("glass", "x", x0, PY + 0.55, z0, z1 - z0, PH - 0.85)


glass_run(-16, 0, 16, 0)
glass_run(-16, -32, -16, 0)
glass_run(16, -32, 16, 0)
glass_run(-16, -32, -11, -32)
glass_run(-6, -32, 11.5, -32)
# the cores: solid wall either side of each elevator door
wall_z(-32, -11, -6, PY, PY + PH, 0xd8d2c4, "panel", gaps=[(-10, -7, PY + 2.6)])
wall_z(-32, 11.5, 16, PY, PY + PH, 0xb0b4a0, "panel2", gaps=[(12, 15, PY + 2.6)])
thing("elevator", "main", -8.5, PY, -33)
thing("elevator", "service", 13.5, PY, -33)
cab(-8.5, PY, 0xb8a88a, "chrome")
cab(13.5, PY, 0x8a8e88, "panel2")
# interior walls: the study (x -4..6, z -32..-24), kitchen (x 6..16, z -32..-14), sauna (x 6..16, z -14..0)
W = 0xe6e0d4
wall_x(-4, -32, -24, PY, PY + PH, W, "panel", gaps=[(-27, -25.8)])
wall_z(-24, -4, 6, PY, PY + PH, W, "panel", gaps=[(0, 1.4)])
wall_x(6, -32, 0, PY, PY + PH, W, "panel", gaps=[(-20, -18.2), (-7, -5.8)])
wall_z(-14, 6, 16, PY, PY + PH, W, "panel")
# --- foyer (x -16..-4, z -32..-24)
thing("art", "ugly_foyer", -15.75, PY + 2.0, -28, 90)
# --- party room (x -16..6, z -24..0)
thing("sculpture", "dog", -5, PY, -12)
brush(-1, PY, -3, 4, PY + 0.4, -1.5, 0xf0ece4, "-")                       # a long low sofa nobody sits on
brush(-1, PY, -1.5, 4, PY + 0.9, -1.1, 0xf0ece4, "-")
brush(-13, PY, -20, -10, PY + 1.05, -19, 0xd8d0c0, "marble")              # the bar
thing("panel_art", "emperor", 3, PY, -16, 270)                             # freestanding gallery wall
thing("panel_art", "nft", -12, PY, -6, 45)
thing("guest", "-", -9, PY, -18, 30)
thing("guest", "-", -8.2, PY, -17.2, 210)
thing("guest", "-", -2, PY, -8, 90)
thing("guest", "-", -0.8, PY, -8.4, 270)
thing("guest", "-", -12, PY, -3, 150)
thing("guest", "-", 2.5, PY, -21, 0)
thing("guest", "-", -14, PY, -14, 80)
thing("guest", "-", -7, PY, -2.5, 180)
thing("waiter", "-", -11.5, PY, -21, 0)
thing("guard", "party", -4.6, PY, -22.6, 200)
thing("music", "-", 0, PY, -12)
# --- the study: his desk, his portrait
brush(-1, PY, -30, 4, PY + 0.8, -28.8, 0x2a2420, "-")
thing("art", "portrait", 1, PY + 2.2, -31.8, 0)
thing("guard", "study", -3, PY, -26, 120)
# --- kitchen: chrome everything
brush(7, PY, -31.6, 11.5, PY + 0.95, -30.6, 0xc8ccd0, "chrome")  # stops short of the service lift
brush(9, PY, -26, 13, PY + 0.95, -24, 0xc8ccd0, "chrome")                 # island
for i, x in enumerate((7.6, 8.8, 10.8)):
    brush(x - 0.5, PY + 0.95, -31.5, x + 0.5, PY + (2.0 if i == 2 else 1.3), -30.8, 0xdde0e4, "chrome")
thing("appliance", "fridge", 15.3, PY, -28, 270)
thing("appliance", "juicer", 11, PY + 0.95, -25, 0)
thing("waiter", "-", 10, PY, -21, 300)
# --- wellness suite: cryo-sauna pod
thing("sauna", "cryo", 12, PY, -6, 0)
brush(6.3, PY, -13.6, 8, PY + 0.5, -10, 0xd8e0e0, "-")                    # a bench
# --- the Developer's route: he walks the party, stops at each mark
# (wait 0 = just passing through a doorway)
for i, (x, z, wait) in enumerate(((-8, -27, 6), (-6, -15, 9), (0, -6, 8),
                                  (4.5, -19.1, 0), (7.5, -19.1, 0), (9, -19, 7),        # into the kitchen
                                  (7.5, -19.1, 0), (4.5, -19.1, 0), (4.5, -6.4, 0), (7.5, -6.4, 0),
                                  (11, -8, 10),                                          # the sauna
                                  (7.5, -6.4, 0), (4.5, -6.4, 0), (0.7, -22.5, 0), (0.7, -25.5, 0),
                                  (1, -27, 12),                                          # his study
                                  (-2.5, -26.4, 0), (-5.5, -26.4, 0))):                 # out to the foyer
    thing("route", str(i), x, PY, z, wait)
thing("target", "developer", -8, PY, -27, 180)

# the city around the penthouse: drawn by main.py (towers through the smog)

# =====================================================================================
# write the map
# =====================================================================================
os.makedirs(os.path.join(DISC, "textures"), exist_ok=True)
with open(os.path.join(DISC, "map.txt"), "w", newline="\n") as f:
    f.write("pyxmap 1\n")
    f.write("world 1a1510 4 30 0.6 35 -60\n")
    for l in lines:
        f.write(l + "\n")
    for t in things:
        f.write(t + "\n")
print(len(lines), "brushes,", len(things), "things")

# =====================================================================================
# textures (64x64 unless they're signs), painted with a little noise so nothing's clean
# =====================================================================================
TEX = os.path.join(DISC, "textures")
FONT_B = "C:/Windows/Fonts/arialbd.ttf"
FONT_N = "C:/Windows/Fonts/ARIALNB.TTF"


def noisy(img, amt=10, seed=0):
    rnd = random.Random(seed)
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b = px[x, y][:3]
            n = rnd.randint(-amt, amt)
            px[x, y] = (max(0, min(255, r + n)), max(0, min(255, g + n)), max(0, min(255, b + n)))
    return img


def save(img, name):
    img.save(os.path.join(TEX, name + ".png"))


def tex_fill(name, base, amt=10, draw=None, size=64):
    img = Image.new("RGB", (size, size), base)
    d = ImageDraw.Draw(img)
    if draw:
        draw(d, img)
    save(noisy(img, amt, sum(map(ord, name))), name)


def font(path, size):
    return ImageFont.truetype(path, size)


# floors and walls
def lino(d, img):  # worn checker linoleum
    for y in range(0, 64, 16):
        for x in range(0, 64, 16):
            if (x // 16 + y // 16) % 2:
                d.rectangle([x, y, x + 15, y + 15], fill=(150, 60, 50))
    for i in range(30):
        x, y = random.randint(0, 63), random.randint(0, 63)
        d.line([x, y, x + random.randint(-6, 6), y + random.randint(-2, 2)], fill=(90, 80, 70))


tex_fill("lino", (210, 200, 180), 14, lino)
tex_fill("slab", (110, 106, 100), 16, lambda d, i: [d.line([random.randint(0, 63), random.randint(0, 63), random.randint(0, 63), random.randint(0, 63)], fill=(70, 66, 60)) for _ in range(5)])


def oldwall(d, img):  # painted brick, peeling, old store paint
    for y in range(0, 64, 8):
        off = 8 if (y // 8) % 2 else 0
        for x in range(-8, 64, 16):
            d.rectangle([x + off, y, x + off + 14, y + 6], fill=(170, 120, 90))
    d.rectangle([0, 0, 63, 22], fill=(200, 180, 120))  # a band of old yellow paint
    for i in range(10):
        x = random.randint(0, 60)
        d.rectangle([x, random.randint(0, 20), x + random.randint(2, 8), random.randint(18, 30)], fill=(150, 110, 84))


tex_fill("oldwall", (120, 100, 84), 12, oldwall)
tex_fill("column", (200, 196, 186), 10, lambda d, i: d.rectangle([0, 40, 63, 63], fill=(140, 130, 120)))
tex_fill("concrete", (150, 148, 140), 14)
tex_fill("tile", (200, 196, 186), 6, lambda d, i: [d.line([0, y, 63, y], fill=(170, 166, 158)) for y in range(0, 64, 32)] + [d.line([x, 0, x, 63], fill=(170, 166, 158)) for x in range(0, 64, 32)])
tex_fill("marble", (222, 216, 204), 8, lambda d, i: [d.line([random.randint(0, 63), 0, random.randint(0, 63), 63], fill=(190, 182, 170)) for _ in range(4)])
tex_fill("panel", (226, 220, 208), 4, lambda d, i: d.line([0, 0, 0, 63], fill=(200, 194, 182)))
tex_fill("panel2", (176, 180, 162), 8, lambda d, i: [d.line([0, 62, 63, 62], fill=(120, 126, 110)), d.rectangle([0, 50, 63, 63], fill=(150, 156, 138))])
tex_fill("ceiltile", (196, 198, 186), 8, lambda d, i: [d.line([0, y, 63, y], fill=(150, 152, 140)) for y in (0, 32)] + [d.line([x, 0, x, 63], fill=(150, 152, 140)) for x in (0, 32)] + [d.rectangle([40, 8, 50, 20], fill=(170, 160, 120))])
tex_fill("oak", (196, 172, 136), 8, lambda d, i: [d.line([0, y, 63, y], fill=(176, 152, 118)) for y in range(0, 64, 8)])
tex_fill("chrome", (200, 206, 212), 6, lambda d, i: [d.line([0, y, 63, y], fill=(235, 240, 245)) for y in range(4, 64, 13)])
tex_fill("asphalt", (60, 60, 62), 12)
tex_fill("sidewalk", (140, 136, 128), 10, lambda d, i: [d.line([0, y, 63, y], fill=(110, 106, 100)) for y in (0, 32)] + [d.line([x, 0, x, 63], fill=(110, 106, 100)) for x in (0, 32)])
tex_fill("brick", (90, 70, 60), 10, lambda d, i: [d.line([0, y, 63, y], fill=(60, 50, 44)) for y in range(0, 64, 8)])
tex_fill("fence", (90, 90, 90), 10, lambda d, i: [d.line([x, 0, x + 32, 63], fill=(140, 140, 140)) for x in range(-32, 64, 8)] + [d.line([x, 0, x - 32, 63], fill=(140, 140, 140)) for x in range(0, 96, 8)])
tex_fill("wood", (130, 104, 80), 10, lambda d, i: [d.line([0, y, 63, y], fill=(100, 80, 60)) for y in range(0, 64, 10)])
tex_fill("shelf", (110, 90, 70), 8, lambda d, i: [[d.rectangle([x, y, x + 6, y + 9], fill=random.choice([(180, 60, 40), (200, 180, 60), (70, 110, 150), (220, 220, 210)])) for x in range(2, 60, 8)] for y in range(4, 60, 16)])
tex_fill("bin", (190, 70, 50), 8, lambda d, i: d.rectangle([0, 0, 63, 10], fill=(220, 200, 80)))
tex_fill("cot", (100, 110, 80), 10)
tex_fill("livewall", (100, 120, 80), 26, lambda d, i: [d.ellipse([x, y, x + 6, y + 5], fill=random.choice([(80, 110, 60), (120, 110, 60), (140, 120, 70), (70, 90, 50)])) for x in range(0, 64, 5) for y in range(0, 64, 5)])


def shopfront(d, img):  # the 99%: warm windows, hand-painted signs, laundry, plants
    d.rectangle([0, 0, 63, 63], fill=(120, 96, 80))
    d.rectangle([2, 4, 61, 12], fill=random.choice([(200, 160, 60), (170, 70, 60), (60, 120, 110)]))
    for x in (4, 34):
        d.rectangle([x, 18, x + 24, 34], fill=(240, 190, 110))   # lit window, warm
        d.line([x, 26, x + 24, 26], fill=(150, 100, 60))
    d.rectangle([4, 40, 59, 63], fill=(250, 200, 120))           # shop window
    for x in range(6, 58, 7):
        d.ellipse([x, 34, x + 5, 39], fill=(70, 130, 60))        # plants on the sill
    d.line([0, 15, 63, 16], fill=(60, 50, 40))
    for x in range(4, 60, 9):
        d.rectangle([x, 16, x + 4, 21], fill=random.choice([(220, 220, 210), (90, 120, 170), (200, 90, 80)]))  # laundry


tex_fill("shopfront", (120, 96, 80), 8, shopfront)

# ---- signs
def sign(name, w, h, bg, lines_, fg, fnt, size, edge=None, bulbs=False):
    img = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(img)
    if edge:
        d.rectangle([0, 0, w - 1, h - 1], outline=edge, width=3)
    f = font(fnt, size)
    total = len(lines_) * (size + 2)
    y = (h - total) // 2
    for s in lines_:
        tw = d.textlength(s, font=f)
        d.text(((w - tw) // 2 + random.randint(-1, 1), y), s, font=f, fill=fg)
        y += size + 2
    if bulbs:
        for x in range(4, w, 8):
            for yy in (2, h - 6):
                on = random.random() > 0.35
                d.ellipse([x, yy, x + 4, yy + 4], fill=(255, 230, 150) if on else (90, 80, 60))
    save(noisy(img, 6, sum(map(ord, name))), name)


sign("marquee", 256, 64, (230, 200, 40), ["HONEST ED'S"], (200, 30, 30), FONT_B, 36, (200, 30, 30), True)
sign("slogan1", 128, 32, (240, 230, 200), ["DON'T JUST STAND THERE.", "TAKE SOMETHING BACK!"], (190, 30, 30), FONT_N, 11, (40, 40, 40))
sign("slogan2", 128, 32, (230, 200, 40), ["EVERYTHING MUST GO", "(ESPECIALLY THEM)"], (30, 30, 30), FONT_N, 12, (190, 30, 30))
sign("slogan3", 128, 32, (240, 230, 200), ["NO REFUNDS.", "NO LANDLORDS."], (190, 30, 30), FONT_N, 12, (40, 40, 40))
sign("slogan4", 128, 32, (200, 40, 40), ["PRICES SLASHED.", "SO ARE TIRES."], (250, 240, 210), FONT_N, 12, (250, 220, 60))

# the mission board: cork, a photo of him, pinned notes
img = Image.new("RGB", (192, 64), (160, 120, 80))
d = ImageDraw.Draw(img)
d.rectangle([8, 6, 48, 56], fill=(230, 226, 214))
d.rectangle([12, 10, 44, 44], fill=(150, 160, 170))
d.ellipse([20, 14, 36, 32], fill=(220, 190, 160))   # his head, a bad photocopy
d.rectangle([18, 32, 38, 44], fill=(240, 236, 226))  # cream suit
d.text((12, 46), "VALE", font=font(FONT_B, 9), fill=(30, 30, 30))
f = font(FONT_N, 10)
notes = [("CONRAD VALE", "DEVELOPER"), ("TONIGHT:", "GRAND OPENING"), ("PENTHOUSE", "FLOOR 61"), ("SERVICE LIFT", "NO CARD?")]
for i, (a, b) in enumerate(notes):
    x, y = 56 + (i % 2) * 66, 6 + (i // 2) * 28
    d.rectangle([x, y, x + 60, y + 24], fill=(240, 232, 160) if i % 2 else (230, 230, 220))
    d.text((x + 3, y + 1), a, font=f, fill=(40, 40, 40))
    d.text((x + 3, y + 12), b, font=f, fill=(170, 30, 30))
    d.ellipse([x + 27, y - 2, x + 32, y + 3], fill=(200, 40, 40))
save(noisy(img, 8, 3), "board")


# ugly art: a portrait of him as a Roman emperor; a "digital" ape in gold; a lobby canvas of nothing
def emperor():
    img = Image.new("RGB", (64, 96), (120, 30, 40))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 63, 95], outline=(220, 180, 60), width=4)
    d.rectangle([14, 50, 50, 92], fill=(220, 210, 190))           # toga
    d.polygon([(14, 50), (50, 50), (30, 70)], fill=(140, 30, 120))  # purple sash
    d.ellipse([20, 18, 44, 48], fill=(230, 180, 150))              # face, too pink
    d.arc([18, 12, 46, 30], 180, 360, fill=(60, 140, 50), width=4)  # laurel
    d.line([26, 40, 38, 40], fill=(150, 60, 60), width=2)          # smug
    d.ellipse([26, 28, 29, 31], fill=(30, 30, 30)); d.ellipse([35, 28, 38, 31], fill=(30, 30, 30))
    d.text((12, 4), "CONRAD I", font=font(FONT_B, 10), fill=(230, 200, 80))
    return img


save(noisy(emperor(), 6, 4), "emperor")


def nft():
    img = Image.new("RGB", (64, 64), (60, 220, 200))
    d = ImageDraw.Draw(img)
    for y in range(0, 64, 8):
        for x in range(0, 64, 8):
            if random.random() < 0.15:
                d.rectangle([x, y, x + 7, y + 7], fill=(250, 80, 200))
    d.ellipse([14, 12, 50, 52], fill=(150, 100, 60))             # an ape, in sunglasses
    d.ellipse([20, 26, 44, 50], fill=(210, 170, 120))
    d.rectangle([16, 22, 48, 30], fill=(20, 20, 20))
    d.rectangle([0, 0, 63, 63], outline=(230, 190, 60), width=3)
    return img


save(noisy(nft(), 4, 5), "nft")


def portrait():
    img = emperor().resize((64, 96))
    d = ImageDraw.Draw(img)
    d.rectangle([4, 80, 60, 92], fill=(30, 30, 30))
    d.text((8, 81), "VISIONARY", font=font(FONT_B, 9), fill=(230, 200, 80))
    return img


save(noisy(portrait(), 6, 6), "portrait")


def lobbyart(seed):
    img = Image.new("RGB", (64, 64), (236, 232, 222))
    d = ImageDraw.Draw(img)
    d.rectangle([20, 18, 44, 46], fill=(200, 196, 186))  # a beige square on beige. it cost $4M
    d.rectangle([0, 0, 63, 63], outline=(200, 170, 80), width=2)
    return noisy(img, 3, seed)


save(lobbyart(8), "ugly_lobby")
img = Image.new("RGB", (64, 96), (40, 40, 40))
d = ImageDraw.Draw(img)
d.text((6, 30), "LIVE", font=font(FONT_B, 18), fill=(255, 255, 255))
d.text((6, 52), "LAUGH", font=font(FONT_B, 14), fill=(255, 255, 255))
d.text((6, 70), "LEVERAGE", font=font(FONT_B, 9), fill=(230, 190, 80))
d.rectangle([0, 0, 63, 95], outline=(220, 180, 60), width=3)
save(noisy(img, 4, 9), "ugly_foyer")


# a tower's face: rows of windows, a few lit, most dark and blue-grey (the 1% don't keep the lights on)
def tower(name, base, lit, seed):
    rnd = random.Random(seed)
    img = Image.new("RGB", (32, 128), base)
    d = ImageDraw.Draw(img)
    for y in range(2, 126, 4):
        for x in range(2, 30, 4):
            c = lit if rnd.random() < 0.12 else tuple(max(0, v - 30) for v in base)
            d.rectangle([x, y, x + 2, y + 2], fill=c)
    save(img, name)


tower("tower1", (150, 160, 170), (240, 230, 190), 1)
tower("tower2", (120, 130, 136), (230, 240, 255), 2)
tower("tower3", (176, 170, 160), (255, 220, 170), 3)

# boxes: cardboard, with tape and a smiling logo
tex_fill("box", (170, 130, 86), 10, lambda d, i: [d.rectangle([28, 0, 36, 63], fill=(200, 170, 110)), d.arc([10, 30, 26, 44], 0, 180, fill=(40, 40, 40), width=2)])
tex_fill("disc", (20, 20, 20), 0)

# the disc label (128x128, the size the disc case draws it): an Honest Ed's sign, yellow with a ring of bulbs,
# hand-painted red letters: TAKE SOMETHING above the hub, BACK! below it
img = Image.new("RGB", (128, 128), (232, 200, 40))
d = ImageDraw.Draw(img)
d.fontmode = "1"  # crisp pixels, no smoothing
for r, c in ((60, (200, 30, 30)), (52, (232, 200, 40))):
    d.ellipse([64 - r, 64 - r, 64 + r, 64 + r], fill=c)
import math as _m
for i in range(28):  # the bulbs, a few dead
    a = i / 28 * 2 * _m.pi
    x, y = 64 + _m.cos(a) * 56, 64 + _m.sin(a) * 56
    on = (i * 5) % 7 != 0
    d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(255, 244, 200) if on else (110, 60, 30))


def painted(s, cy, size):
    f = font(FONT_B, size)
    w = d.textlength(s, font=f)
    x = 64 - w / 2
    d.text((x + 1, cy + 1), s, font=f, fill=(90, 20, 20))       # a cheap drop shadow
    d.text((x, cy), s, font=f, fill=(200, 30, 30))


painted("TAKE", 15, 15)
painted("SOMETHING", 31, 12)
painted("BACK!", 86, 18)
save(img, "disc")

# =====================================================================================
# the menus: title tower, the logo, Auntie on tape, floor plans, the contract photos
# =====================================================================================
FONT_L = "C:/Windows/Fonts/segoeuil.ttf"
FONT_S = "C:/Windows/Fonts/segoeui.ttf"

# the title tower's face: tall, mostly dark glass, a handful of lit windows (the cube stretches one texture
# over each face, so this one is tall)
img = Image.new("RGB", (64, 256), (58, 62, 66))
d = ImageDraw.Draw(img)
rr = random.Random(5)
for y in range(2, 254, 4):
    for x in range(2, 62, 4):
        lit = rr.random() < 0.035
        c = (226, 196, 130) if lit else (34 + rr.randint(0, 10), 40 + rr.randint(0, 10), 48 + rr.randint(0, 12))
        d.rectangle([x, y, x + 2, y + 2], fill=c)
for y in range(0, 256, 32):  # mechanical floors: a band of louvres
    d.rectangle([0, y, 63, y + 1], fill=(80, 82, 82))
save(noisy(img, 5, 41), "title_tower")

# the tower again, taller (the wide title shot): 512 rows of windows, almost all dark
img = Image.new("RGB", (64, 512), (52, 56, 60))
d = ImageDraw.Draw(img)
rr = random.Random(9)
for y in range(1, 511, 3):
    for x in range(1, 63, 3):
        lit = rr.random() < 0.02
        c = (230, 200, 140) if lit else (30 + rr.randint(0, 10), 36 + rr.randint(0, 10), 44 + rr.randint(0, 12))
        d.rectangle([x, y, x + 1, y + 1], fill=c)
for y in range(0, 512, 48):
    d.rectangle([0, y, 63, y + 1], fill=(76, 78, 78))
save(noisy(img, 4, 43), "title_tower_tall")


# the sprawl under it: corrugated tin, plywood, cinder block painted once and never again
def corrugated(d, img, base, stripe, rust):
    for x in range(0, 64, 4):
        d.line([x, 0, x, 63], fill=stripe)
    rr = random.Random(sum(base))
    for i in range(14):
        x, y = rr.randint(0, 60), rr.randint(0, 60)
        d.ellipse([x, y, x + rr.randint(3, 9), y + rr.randint(5, 14)], fill=rust)


def shack_window(d, rr, lit):
    x, y = rr.randint(8, 40), rr.randint(14, 30)
    d.rectangle([x - 1, y - 1, x + 13, y + 11], fill=(50, 40, 34))
    d.rectangle([x, y, x + 12, y + 10], fill=(236, 190, 110) if lit else (40, 44, 48))
    if lit:  # a curtain, half drawn
        d.rectangle([x, y, x + 4, y + 10], fill=(190, 90, 70))


for name, base, stripe, rust in (("tin", (120, 104, 88), (96, 82, 70), (138, 84, 50)),
                                 ("tin2", (92, 108, 120), (74, 88, 100), (126, 88, 60)),
                                 ("tin3", (150, 140, 120), (120, 112, 96), (140, 96, 60))):
    tex_fill(name, base, 10, lambda d, i, b=base, s=stripe, r=rust: corrugated(d, i, b, s, r))
tex_fill("ply", (168, 136, 96), 12, lambda d, i: [d.line([0, y, 63, y], fill=(130, 100, 70)) for y in (21, 42)])
for name, base in (("block", (170, 150, 130)), ("block2", (120, 150, 140)), ("block3", (196, 170, 120))):
    tex_fill(name, base, 12, lambda d, i, b=base: [d.line([0, y, 63, y], fill=tuple(c - 30 for c in b)) for y in range(0, 64, 8)])
for k in range(4):  # walls with a window in them, lit or not
    def win(d, i, k=k):
        corrugated(d, i, (120, 104, 88) if k % 2 else (150, 140, 120), (96, 82, 70) if k % 2 else (120, 112, 96), (138, 84, 50))
        shack_window(d, random.Random(k), k < 3)
    tex_fill("shackwin" + str(k), (120, 104, 88), 8, win)
for k in range(2):  # a cinder-block flat with rows of windows (the old low-rise the camp grew round)
    def flats(d, i, k=k):
        rr = random.Random(20 + k)
        for y in range(4, 60, 14):
            for x in range(4, 60, 14):
                lit = rr.random() < 0.3
                d.rectangle([x, y, x + 7, y + 8], fill=(232, 188, 120) if lit else (36, 40, 46))
    tex_fill("flats" + str(k), (150, 136, 116) if k else (128, 134, 128), 10, flats)

# the shanty's tarps: blue, a faded orange, a patterned bedsheet
tex_fill("tarp", (60, 90, 130), 14, lambda d, i: [d.line([0, y, 63, y + 6], fill=(80, 112, 150)) for y in range(0, 64, 9)])
tex_fill("sheet", (190, 140, 110), 10, lambda d, i: [d.ellipse([x, y, x + 5, y + 5], fill=(150, 70, 60))
                                                     for x in range(2, 64, 12) for y in range(2, 64, 12)])

# the logo: Vale Holdings' corporate wordmark, thin and wide, with a little rising bar chart
img = Image.new("RGBA", (256, 44), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
f = font(FONT_L, 24)
s = "ONLY GROWTH"
x = 30
for ch in s:  # spaced out, the way brand people like it
    d.text((x, 2), ch, font=f, fill=(236, 230, 214, 255))
    x += d.textlength(ch, font=f) + (5 if ch != " " else 4)
for i, h in enumerate((6, 10, 15, 21)):  # the bars
    d.rectangle([4 + i * 6, 30 - h, 7 + i * 6, 30], fill=(236, 230, 214, 255))
img.save(os.path.join(TEX, "title_logo.png"))


# Auntie: Ruth, seventies, a cashier at Honest Ed's for thirty years. Grey hair in a bun, reading glasses
# on a chain, a mustard cardigan. Recorded on a camcorder in the hideout. Three frames: mouth shut, mouth
# open, eyes shut (a blink).
def auntie(name, mouth, blink):
    W, H = 56, 64
    img = Image.new("RGB", (W, H), (70, 52, 40))
    d = ImageDraw.Draw(img)
    for y in range(H):  # the hideout wall behind her, warm and dim, a bulb off to the left
        for x in range(W):
            k = max(0.0, 1 - ((x - 6) ** 2 + (y - 8) ** 2) / 1800)
            d.point((x, y), fill=(int(62 + 60 * k), int(46 + 40 * k), int(36 + 22 * k)))
    d.rectangle([40, 6, 55, 24], fill=(220, 190, 50))      # a corner of a slogan board
    d.rectangle([42, 10, 53, 12], fill=(30, 30, 30))
    d.rectangle([42, 15, 50, 17], fill=(30, 30, 30))
    sk, skd = (196, 146, 112), (168, 118, 90)
    d.polygon([(6, 64), (10, 48), (20, 43), (36, 43), (46, 48), (50, 64)], fill=(196, 152, 48))   # cardigan
    d.polygon([(22, 43), (28, 54), (34, 43)], fill=(226, 220, 204))                               # blouse
    for y in (49, 53, 57, 61):
        d.point((28, y), fill=(120, 90, 40))                                                         # buttons
    d.rectangle([24, 36, 32, 44], fill=skd)                                                       # neck
    d.ellipse([16, 12, 40, 40], fill=sk)                                                          # face
    d.ellipse([15, 7, 41, 24], fill=(184, 182, 176))                                              # hair
    d.ellipse([22, 1, 34, 11], fill=(196, 194, 188))                                              # the bun
    d.rectangle([17, 16, 39, 20], fill=(184, 182, 176))
    d.rectangle([18, 19, 21, 30], fill=(176, 174, 168))
    d.rectangle([35, 19, 38, 30], fill=(176, 174, 168))
    ey = 26
    for ex in (24, 32):  # eyes behind big glasses
        d.rectangle([ex - 4, ey - 3, ex + 3, ey + 3], outline=(70, 50, 40))
        if blink:
            d.line([ex - 2, ey, ex + 1, ey], fill=(90, 60, 50))
        else:
            d.rectangle([ex - 1, ey - 1, ex, ey], fill=(40, 30, 26))
    d.line([27, ey - 1, 28, ey - 1], fill=(70, 50, 40))
    d.line([18, ey + 3, 16, 40, 22, 47, 28, 50, 34, 47, 40, 40, 38, ey + 3], fill=(190, 170, 90))  # the chain
    d.line([27, 28, 26, 32, 28, 32], fill=skd)                                                     # nose
    d.line([22, 31, 23, 33], fill=skd)                                                             # lines, she's earned
    d.line([34, 31, 33, 33], fill=skd)
    if mouth:
        d.ellipse([25, 34, 31, 38], fill=(90, 40, 40))
    else:
        d.line([25, 35, 31, 35], fill=(130, 70, 60))
    save(noisy(img, 7, 9), name)


auntie("auntie_0", False, False)
auntie("auntie_1", True, False)
auntie("auntie_2", False, True)

# floor plans: photocopies, the walls in ink, the floors in grey, everything else lighter.
# main.py has the same bounds (PLANS) so it can put its markers on them. Keep the two in step.
PLANS = {"hideout": (-9, -4, -15, -19, 15, 31), "ground": (-1, 5, -30, -36, 30, 24),
         "penthouse": (59, 65, -17, -36, 17, 1)}
PLAN_W, PLAN_H = 108, 92
for lvl, (y0, y1, x0, z0, x1, z1) in PLANS.items():
    sc = min(PLAN_W / (x1 - x0), PLAN_H / (z1 - z0))
    W, H = int((x1 - x0) * sc), int((z1 - z0) * sc)
    img = Image.new("RGB", (W, H), (232, 228, 214))
    d = ImageDraw.Draw(img)
    floors, stuff, walls = [], [], []
    for l in lines:
        p = l.split()
        bx, by, bz, bw, bh, bd = map(float, p[1:7])
        F = y0 + 1  # the level's floor
        if by + bh <= y0 or by > F + 2.2:  # below it, or ceilings and the bits over doors
            continue
        r = [(bx - x0) * sc, (bz - z0) * sc, (bx + bw - x0) * sc - 1, (bz + bd - z0) * sc - 1]
        if r[2] < r[0]: r[2] = r[0]
        if r[3] < r[1]: r[3] = r[1]
        if by + bh <= F + 0.05:
            floors.append(r)
        elif bh > 1.8 and p[9] == "1":
            walls.append(r)
        else:
            stuff.append(r)
    for r in floors:
        d.rectangle(r, fill=(204, 200, 188))
    for r in stuff:
        d.rectangle(r, fill=(168, 164, 152))
    for r in walls:
        d.rectangle(r, fill=(46, 44, 50))
    save(noisy(img, 9, len(lvl)), "plan_" + lvl)


# the contract photos on the mission cards (48x34): Vale is a press photo; the rest are still to come
def mug(name, bg, suit, skin, hair, scrawl=None):
    img = Image.new("RGB", (48, 34), bg)
    d = ImageDraw.Draw(img)
    d.polygon([(8, 34), (14, 24), (34, 24), (40, 34)], fill=suit)
    d.rectangle([21, 20, 27, 25], fill=skin)
    d.ellipse([17, 5, 31, 22], fill=skin)
    d.chord([16, 3, 32, 16], 180, 360, fill=hair)
    if scrawl:  # a marker scribble over the face: not ours yet
        d.rectangle([13, 10, 35, 15], fill=(12, 12, 12))
    save(noisy(img, 8, sum(map(ord, name))), name)


mug("mug_1", (150, 170, 190), (236, 230, 212), (228, 182, 150), (196, 190, 176))
mug("mug_2", (120, 150, 150), (40, 70, 90), (200, 160, 130), (60, 50, 40), True)
mug("mug_3", (140, 140, 130), (40, 44, 50), (170, 120, 90), (30, 26, 22), True)
mug("mug_4", (170, 150, 140), (110, 30, 40), (230, 190, 160), (200, 170, 90), True)
mug("mug_5", (200, 210, 214), (240, 240, 240), (236, 220, 210), (240, 240, 240), True)
mug("mug_6", (60, 60, 64), (20, 20, 24), (140, 140, 140), (20, 20, 20), True)

# =====================================================================================
# models: people (from OUTBREAK's survivor rig, re-dressed), and a few props
# =====================================================================================
MOD = os.path.join(DISC, "models")
os.makedirs(MOD, exist_ok=True)
SRC = os.path.join(HERE, "..", "..", "discs", "outbreak", "models", "survivor.txt")
src = open(SRC).read().splitlines()


def person(name, trousers, shoes, top, skin, hair, hair_style="short"):
    out = []
    head_n = 0
    for l in src:
        if l.startswith("part "):
            p = l.split()
            group = p[-1]
            col = p[11]
            if group in ("hips", "thigh_r", "thigh_l") or (group in ("shin_r", "shin_l") and col == "c8946c"):
                col = trousers
            elif group in ("shin_r", "shin_l"):
                col = shoes
            elif group in ("torso", "arm_r", "arm_l", "forearm_r", "forearm_l"):
                col = top
            elif group in ("hand_r", "hand_l"):
                col = skin
            elif group == "head":
                head_n += 1
                if col == "c8946c":
                    col = skin
                elif col == "3a2a20":
                    col = hair
                    if hair_style == "bald" and head_n == 3:
                        col = skin
            p[11] = col
            out.append(" ".join(p))
        else:
            out.append(l)
    with open(os.path.join(MOD, name + ".txt"), "w", newline="\n") as f:
        f.write("\n".join(out) + "\n")


# ---- figures: the new people. Same 13 groups and the same animations as the old rig, but built from
# cylinders and balls, and drawn a little wrong on purpose: too tall, too thin, heads too small, faces
# nearly blank. Everything is measured in metres; the front is -z.
ANIMS = [l for l in src if not l.startswith("part ") and not l.startswith("group ") and not l.startswith("pyxmodel")]
FIG_GROUPS = [("hips", 0, 1.02, 0, "-"), ("thigh_r", 0.09, 1.0, 0, "hips"), ("shin_r", 0.09, 0.53, 0, "thigh_r"),
              ("thigh_l", -0.09, 1.0, 0, "hips"), ("shin_l", -0.09, 0.53, 0, "thigh_l"), ("torso", 0, 1.08, 0, "hips"),
              ("head", 0, 1.66, 0, "torso"), ("arm_r", 0.22, 1.55, 0, "torso"), ("forearm_r", 0.22, 1.25, 0, "arm_r"),
              ("hand_r", 0.22, 0.96, 0, "forearm_r"), ("arm_l", -0.22, 1.55, 0, "torso"),
              ("forearm_l", -0.22, 1.25, 0, "arm_l"), ("hand_l", -0.22, 0.96, 0, "forearm_l")]


def figure(name, f):
    """f: colours (skin, hair, top, top2 = lapels/trim, shirt, legs, shoes, accent) and style
    (hair: slick / short / bald / bun, coat: True for a long hem, tie: True)."""
    out = ["pyxmodel 1"]

    def p(shape, g, x, y, z, w, h, d, col, rx=0, ry=0, rz=0):
        out.append("part %s %g %g %g %g %g %g %g %g %g %s - %s" % (shape, x, y, z, w, h, d, rx, ry, rz, col, g))

    sk, top, legs = f["skin"], f["top"], f["legs"]
    for s, g1, g2 in ((1, "thigh_r", "shin_r"), (-1, "thigh_l", "shin_l")):
        x = 0.09 * s
        p("cyl", g1, x, 0.77, 0, 0.13, 0.5, 0.14, legs)
        p("cyl", g2, x, 0.3, 0, 0.105, 0.47, 0.115, legs)
        p("box", g2, x, 0.035, -0.025, 0.1, 0.07, 0.2, f["shoes"])
        p("wedge", g2, x, 0.035, -0.155, 0.1, 0.07, 0.07, f["shoes"])
    p("cyl", "hips", 0, 1.0, 0, 0.29, 0.16, 0.19, legs)
    if f.get("coat"):  # the jacket's hem, hanging past the hips
        p("cyl", "hips", 0, 0.98, 0, 0.32, 0.2, 0.22, top)
    # torso: a narrow waist, a chest, shoulders laid across
    p("cyl", "torso", 0, 1.18, 0, 0.28, 0.22, 0.19, top)
    p("cyl", "torso", 0, 1.41, 0, 0.35, 0.3, 0.21, top)
    p("cyl", "torso", 0, 1.545, 0, 0.3, 0.08, 0.19, top)                       # the top of the chest
    for s in (1, -1):
        p("ball", "torso", 0.155 * s, 1.535, 0, 0.13, 0.11, 0.15, top)          # shoulders, sloping
    p("box", "torso", 0, 1.47, -0.104, 0.075, 0.17, 0.01, f["shirt"])            # the shirt, in the V
    for s in (1, -1):
        p("box", "torso", 0.056 * s, 1.43, -0.106, 0.04, 0.17, 0.012, f["top2"], 0, 0, 16 * s)  # lapels
    if f.get("tie"):
        p("box", "torso", 0, 1.44, -0.11, 0.025, 0.14, 0.01, f["accent"])
    else:
        p("box", "torso", 0.115, 1.455, -0.106, 0.04, 0.022, 0.01, f["accent"])  # a pocket square
    p("box", "torso", 0, 1.27, -0.097, 0.016, 0.016, 0.01, f["top2"])            # a button
    # the head: small, on a long neck, the face almost blank
    p("cyl", "head", 0, 1.665, 0, 0.08, 0.11, 0.085, sk)
    p("ball", "head", 0, 1.79, 0, 0.165, 0.225, 0.185, sk)
    hs = f.get("hair_style", "short")
    if hs == "slick":
        p("ball", "head", 0, 1.83, 0.022, 0.175, 0.17, 0.19, f["hair"])
    elif hs == "short":
        p("ball", "head", 0, 1.835, 0.015, 0.172, 0.16, 0.19, f["hair"])
    elif hs == "bun":
        p("ball", "head", 0, 1.83, 0.02, 0.175, 0.17, 0.19, f["hair"])
        p("ball", "head", 0, 1.9, 0.06, 0.08, 0.07, 0.08, f["hair"])
    for s in (1, -1):
        p("ball", "head", 0.084 * s, 1.785, 0.01, 0.025, 0.05, 0.04, sk)            # ears
        p("box", "head", 0.036 * s, 1.8, -0.088, 0.026, 0.011, 0.012, "1e1a18")     # eyes, small and far apart
    p("box", "head", 0, 1.772, -0.094, 0.02, 0.042, 0.02, f["skin2"])                # the nose, barely
    p("box", "head", 0, 1.737, -0.084, 0.04, 0.006, 0.01, f["mouth"])                # a mouth like a slot
    # arms: long, thin; cuffs; hands that are just mittens
    for s, ga, gf, gh in ((1, "arm_r", "forearm_r", "hand_r"), (-1, "arm_l", "forearm_l", "hand_l")):
        x = 0.22 * s
        p("cyl", ga, x, 1.4, 0, 0.1, 0.32, 0.105, top)
        p("cyl", gf, x, 1.1, 0, 0.085, 0.29, 0.09, top)
        p("cyl", gf, x, 0.965, 0, 0.072, 0.025, 0.075, f["shirt"])
        p("ball", gh, x, 0.9, -0.005, 0.06, 0.12, 0.08, sk)
    for g in FIG_GROUPS:
        out.append("group %s %g %g %g %s" % g)
    out += ANIMS
    with open(os.path.join(MOD, name + ".txt"), "w", newline="\n") as fo:
        fo.write("\n".join(out) + "\n")


figure("developer", {"skin": "e2b096", "skin2": "d09c82", "hair": "c8c2b6", "hair_style": "slick", "top": "efe8d6",
                     "top2": "d8d0bc", "shirt": "f8f6f0", "legs": "e8e2d0", "shoes": "6a4a30", "accent": "b83a2a",
                     "mouth": "a86a60", "coat": True})
person("guest_a", "2a2a2e", "141414", "3a3a40", "d8a888", "2a2018")
person("guest_b", "c8c0b0", "8a7a60", "a89a88", "c08868", "6a5040")
person("guest_c", "1a1a1a", "101010", "e0dcd4", "e8c0a0", "b0a080", "bald")
person("waiter", "1a1a1a", "101010", "f4f2ee", "a87858", "201810")
person("guard", "2e3236", "141414", "3c4248", "b88a6a", "1a1410", "bald")
person("worker", "4a5060", "2a2a2a", "6a7a6a", "9a6a4a", "201810")
person("comrade_a", "5a5040", "3a2e26", "8a3a30", "c8946c", "3a2a20")
person("comrade_b", "3a4a5a", "2a2a2a", "c8a040", "8a5a3a", "101010")
person("comrade_c", "6a6050", "3a3026", "4a6a50", "e0b090", "d0d0d0")
person("street_a", "4a5a7a", "6a3a2a", "b05a40", "a87050", "201010")
person("street_b", "7a6a50", "4a3a2a", "3a7a8a", "d0a080", "8a6040")

# =====================================================================================
# sounds
# =====================================================================================
SND = os.path.join(DISC, "sounds")
os.makedirs(SND, exist_ok=True)
OB = os.path.join(HERE, "..", "..", "discs", "outbreak", "sounds")
for n in ("shot_pistol", "shot_pistol_boom", "reload", "dry_fire", "hit_wall", "flesh", "door_open", "hurt", "glass",
          "shot_shotgun", "shot_shotgun_boom", "shell", "locked"):
    with open(os.path.join(OB, n + ".txt")) as fi, open(os.path.join(SND, n + ".txt"), "w", newline="\n") as fo:
        fo.write(fi.read())


def sound(name, synth, steps, bpm, notes):
    with open(os.path.join(SND, name + ".txt"), "w", newline="\n") as f:
        f.write("pyxsound 1\nsynth %s\npattern %d %d\n" % (synth, steps, bpm))
        for n in notes:
            f.write("note %d %d %d\n" % n)


# fluorescent hum (back-of-house): a low buzz, looped
sound("hum", "saw 0.13 0.2 0.1 1 0.2 0 0.08", 16, 60, [(0, 34, 16), (0, 46, 16)])
# the hideout: a radio left on low, two notes going round
sound("radio", "tri 0.12 0.1 0.4 0.4 0.4 0.4 0.35", 32, 70, [(0, 62, 6), (8, 65, 6), (16, 60, 6), (24, 57, 8)])
# the party: soft-launch lounge music nobody listens to
sound("lounge", "sine 0.16 0.05 0.3 0.5 0.3 0.25 0.6", 32, 92,
      [(0, 64, 3), (4, 67, 3), (8, 71, 6), (16, 69, 3), (20, 67, 3), (24, 64, 6), (28, 62, 3)])
# the street: wind
sound("wind", "noise 0.08 0.6 0.6 0.6 0.6 0 0.12", 16, 40, [(0, 40, 16)])
sound("elevator", "sine 0.2 0.02 0.3 0 0.2 0 1", 4, 120, [(0, 79, 1), (1, 76, 2)])
sound("ding", "sine 0.3 0 0.6 0 0.4 0 1", 4, 200, [(0, 84, 1)])
# the menus
sound("title", "tri 0.14 1.2 0.6 0.7 2.0 0.15 0.4", 64, 40,              # low, slow, unresolved
      [(0, 38, 16), (0, 45, 16), (16, 37, 16), (16, 44, 16), (32, 38, 16), (32, 46, 12), (48, 36, 16), (48, 43, 16)])
sound("blip", "square 0.05 0 0.03 0 0.02 0 0.35", 2, 600, [(0, 70, 1)])  # Auntie's words coming up
sound("menu_move", "square 0.12 0 0.04 0 0.03 0 0.5", 2, 600, [(0, 76, 1)])
sound("menu_ok", "square 0.14 0 0.06 0 0.05 0 0.5", 4, 600, [(0, 72, 1), (1, 79, 1)])
sound("menu_no", "square 0.12 0 0.06 0 0.05 0 0.4", 4, 500, [(0, 52, 1), (1, 47, 1)])
sound("tape", "noise 0.03 0.1 0.5 0.8 0.3 0 0.5", 16, 60, [(0, 84, 16)])  # tape hiss under the briefing
sound("deploy", "noise 0.4 0 0.3 0 0.4 0 0.5", 8, 300, [(0, 50, 2), (3, 44, 3)])
# the new guns and gadgets
sound("nail", "noise 0.5 0 0.06 0 0.05 0 0.7", 4, 600, [(0, 66, 1), (1, 80, 1)])           # pneumatic: tsk-chk
sound("clock", "square 0.12 0 0.05 0.6 0.02 0 0.8", 8, 480, [(0, 93, 1), (2, 93, 1), (4, 93, 1)])  # brrring
sound("hiss", "noise 0.25 0.05 0.4 0.4 0.6 0 0.6", 8, 120, [(0, 72, 8)])
sound("throw", "noise 0.2 0 0.08 0 0.05 0 0.5", 4, 600, [(0, 60, 1)])
sound("card", "square 0.12 0 0.04 0 0.03 0 0.6", 4, 700, [(0, 84, 1), (1, 88, 1)])
PART = os.path.join(DISC, "particles")
os.makedirs(PART, exist_ok=True)
for n in ("muzzle", "impact", "blood", "glass", "spark"):
    with open(os.path.join(HERE, "..", "..", "discs", "outbreak", "particles", n + ".txt")) as fi, open(os.path.join(PART, n + ".txt"), "w", newline=chr(10)) as fo:
        fo.write(fi.read())
with open(os.path.join(PART, "smoke.txt"), "w", newline=chr(10)) as fo:  # the smoke tin: thick, slow, grey
    fo.write("# PYX particle effect\ncount 1\nrate 30\nlife 4\nvary 0.4\nspeed 0.8\ncone 80\naim 90\ndrag 1\n"
             "gravity -0.3\narea 0.6\nspin 40\nbounce 0\nsize 1.2\nsize_end 2.6\nshape square\ncollide 0\nglow 0\n"
             "fade 1\ncolors 8a8680 a29e96 6e6a64\n")
with open(os.path.join(PART, "plume.txt"), "w", newline=chr(10)) as fo:  # cooking fires, far off: tall grey plumes
    fo.write("# PYX particle effect\ncount 1\nrate 3\nlife 9\nvary 0.3\nspeed 1.5\ncone 20\naim 90\ndrag 0.2\n"
             "gravity -0.4\narea 1\nspin 10\nbounce 0\nsize 3\nsize_end 14\nshape square\ncollide 0\nglow 0\n"
             "fade 1\ncolors 6a665e 5e5a54 76726a\n")
with open(os.path.join(DISC, "disc.txt"), "w", newline=chr(10)) as f:
    f.write("# PYX disc metadata" + chr(10) + "creator venty" + chr(10) + "highscore false" + chr(10))
print("done")
