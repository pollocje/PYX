# Builds the KERRYSIM disc (discs/kerrysim): map, textures, models, sounds, particles.
#
#   python tools/kerrysim/build.py
#
# Prom night at Westmere High. The gym (prom), the main hallway outside it, and the front lot.
#   gym      x -15..15, z -12..12, 8 m tall. Stage at the north end (z < -8), doors in the south wall.
#   hallway  x -30..30, z 12..17, lockers along it, the front doors in its south wall.
#   lot      x -40..40, z 17..62, cars, light poles, the road beyond.
# The gym's double doors are the FIRST brushes in map.txt (indices 0-1; 2 is the chained fire exit), so main.py can slam them shut
# with map_show() without having to look anything up.
import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
DISC = os.path.join(HERE, "..", "..", "discs", "kerrysim")
OUTBREAK = os.path.join(HERE, "..", "..", "discs", "outbreak")
random.seed(11)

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
    z = z0
    for g in sorted(gaps):
        za, zb, top = g
        brush(x - t / 2, y0, z, x + t / 2, y1, za, color, tex)
        brush(x - t / 2, top, za, x + t / 2, y1, zb, color, tex)
        z = zb
    brush(x - t / 2, y0, z, x + t / 2, y1, z1, color, tex)


def wall_z(z, x0, x1, y0, y1, color, tex="-", gaps=(), t=0.3):
    x = x0
    for g in sorted(gaps):
        xa, xb, top = g
        brush(x, y0, z - t / 2, xa, y1, z + t / 2, color, tex)
        brush(xa, top, z - t / 2, xb, y1, z + t / 2, color, tex)
        x = xb
    brush(x, y0, z - t / 2, x1, y1, z + t / 2, color, tex)


# =====================================================================================
# map
# =====================================================================================
GYM_H = 8.0
HALL_H = 3.4
DOOR = (-2.0, 2.0, 2.8)  # the gym's double doors, in the wall at z = 12

# 0-1: the gym doors (shown = shut). main.py hides them at the start, slams them at the snap.
brush(-2.0, 0, 11.9, 0, 2.8, 12.1, 0x7a2a22, "door")
brush(0, 0, 11.9, 2.0, 2.8, 12.1, 0x7a2a22, "door")
# 2: the fire exit, chained shut all night
brush(-15.1, 0, 5, -14.9, 2.6, 7.5, 0x7a2a22, "door")

# --- the gym
brush(-15, -0.3, -12, 15, 0, 12, 0xc89a5a, "gymfloor")                   # maple floor
brush(-15, GYM_H, -12, 15, GYM_H + 0.3, 12, 0x2a2830, "-")               # roof
wall_x(-15, -12, 12, 0, GYM_H, 0xb8b0a0, "block", gaps=[(5, 7.5, 2.6)])  # west wall, a fire exit
wall_x(15, -12, 12, 0, GYM_H, 0xb8b0a0, "block")
wall_z(-12, -15, 15, 0, GYM_H, 0xb8b0a0, "block")
wall_z(12, -15, 15, 0, GYM_H, 0xb8b0a0, "block", gaps=[DOOR])
# the stage, with steps up the front of it (each under the 0.4 a person can step)
brush(-8, 0, -12, 8, 1.05, -8, 0x5a2a3a, "stage")
brush(-1.6, 0, -8, 1.6, 0.7, -7.4, 0x5a2a3a, "stage")
brush(-1.6, 0, -7.4, 1.6, 0.35, -6.8, 0x5a2a3a, "stage")
brush(-8.4, 0, -12, -8, 4.5, -7.6, 0x6a1a28, "curtain")                  # curtains at the sides
brush(8, 0, -12, 8.4, 4.5, -7.6, 0x6a1a28, "curtain")
brush(-8.4, 4.5, -8, 8.4, 5.4, -7.6, 0x6a1a28, "curtain")                # and across the top
# rafters
for x in (-10, -5, 0, 5, 10):
    brush(x - 0.15, GYM_H - 0.6, -12, x + 0.15, GYM_H - 0.3, 12, 0x3a3a40, "-", 0)
brush(-15, GYM_H - 0.9, -10.3, 15, GYM_H - 0.6, -9.9, 0x3a3a40, "-", 0)  # the beam over the stage
# bleachers, folded flat against the long walls
for s in (-1, 1):
    brush(s * 15 - s * 0.9, 0, -6, s * 15, 3.2, 9, 0x8a6a40, "bleach")
    # basketball hoops, cranked up for the dance
    thing("hoop", "-", s * 14.6, 5.0, 0, 90 if s < 0 else 270)

# --- the hallway
brush(-30, -0.3, 12, 30, 0, 17, 0xa8a49a, "terrazzo")
brush(-30, HALL_H, 12, 30, HALL_H + 0.3, 17, 0xd8d4c8, "tile")
wall_z(12, -30, -15, 0, HALL_H, 0xc8c0a8, "block")
wall_z(12, 15, 30, 0, HALL_H, 0xc8c0a8, "block")
brush(-15, HALL_H, 11.85, 15, GYM_H, 12.15, 0xb8b0a0, "block")            # gym wall above the hall's ceiling
wall_x(-30, 12, 17, 0, HALL_H, 0xc8c0a8, "block")
wall_x(30, 12, 17, 0, HALL_H, 0xc8c0a8, "block")
FRONT = (-2.4, 2.4, 2.9)
wall_z(17, -30, 30, 0, HALL_H, 0xc8c0a8, "block", gaps=[FRONT])
# lockers: along the south wall, either side of the front doors, and on the north wall past the gym
for x0, x1, z, face in ((-29.5, -3.2, 16.55, 1), (3.2, 29.5, 16.55, 1), (-29.5, -15.5, 12.45, -1), (15.5, 29.5, 12.45, -1)):
    brush(x0, 0, z - 0.3, x1, 2.0, z + 0.3, 0x3a6a9a, "locker")
# the trophy case, across from the gym doors' east side
brush(4, 0.0, 16.2, 7, 2.2, 16.85, 0x5a4030, "-")
brush(4.1, 0.9, 16.15, 6.9, 2.1, 16.25, 0x9ac0d0, "-", 0)  # its glass

# --- the front of the school, the lot
brush(-40, -0.3, 17, 40, 0, 62, 0x2e3034, "asphalt")
brush(-30, HALL_H + 0.3, 16.85, 30, 9.0, 17.15, 0x8a5a44, "brick")        # the facade, above the hall
brush(-30, 0, 16.85, -2.4, HALL_H + 0.3, 17.15, 0x8a5a44, "brick", 0)      # facade skin (not solid: the wall's there)
brush(2.4, 0, 16.85, 30, HALL_H + 0.3, 17.15, 0x8a5a44, "brick", 0)
brush(-3.4, 2.9, 17.15, 3.4, 3.4, 19.5, 0x6a6a70, "-")                     # the entrance canopy
for x in (-3.2, 3.2):
    brush(x - 0.12, 0, 19.3, x + 0.12, 2.9, 19.6, 0x6a6a70, "-")
brush(-14, 0, 17.15, 14, 0.3, 19.0, 0x9a968c, "-")                         # the front walk, a step up
# the school's wings, off to each side (just big blocks)
brush(-40, 0, 2, -30, 7, 17.15, 0x7a4e3c, "brick")
brush(30, 0, 2, 40, 7, 17.15, 0x7a4e3c, "brick")
# parking stripes
for row_z in (30, 44):
    for i in range(-8, 9):
        x = i * 3.2
        brush(x - 0.05, 0, row_z - 2.6, x + 0.05, 0.01, row_z + 2.6, 0xd8d4c8, "-", 0)
# fence round the lot, and the road beyond it
brush(-40, 0, 61.8, -4, 1.6, 62, 0x5a5e64, "fence")
brush(4, 0, 61.8, 40, 1.6, 62, 0x5a5e64, "fence")
wall_x(-40, 17, 62, 0, 1.6, 0x5a5e64, "fence", t=0.2)
wall_x(40, 17, 62, 0, 1.6, 0x5a5e64, "fence", t=0.2)
for x in (-30, -15, 0, 15, 30):
    for z in (24, 37, 52):
        brush(x - 0.12, 0, z - 0.12, x + 0.12, 6, z + 0.12, 0x4a4e54, "-")
        thing("lamp", "-", x, 6, z)
thing("road", "-", 0, 0, 66)

# --- what's in the gym
thing("spawn", "queen", 0, 1.05, -10, 180)
thing("bucket", "-", 0, GYM_H - 0.95, -10.1)
thing("throne", "-", 0, 1.05, -11.1, 180)
thing("disco", "-", 0, GYM_H - 1.6, 1)
thing("banner", "-", 0, 6.2, -11.8)
thing("dj", "-", -11, 0, -5, 90)
thing("punch", "-", 11, 0, -5, 270)
for z in (-3, 2.5, 8):
    for x in (-10, -5, 5, 10):
        thing("table", "-", x + random.uniform(-0.4, 0.4), 0, z + random.uniform(-0.4, 0.4))
for x in (-12, -9, 9, 12):
    thing("speaker", "-", x, 1.05 if abs(x) < 8.1 else 0, -8.6 if abs(x) < 8.1 else -10.5)
# the crowd: dancing in the middle, round the tables, chaperones by the walls
crowd = []
for i in range(22):
    while True:
        x, z = random.uniform(-12, 12), random.uniform(-5.5, 9.5)
        if all((x - a) ** 2 + (z - b) ** 2 > 1.4 for a, b in crowd):
            break
    crowd.append((x, z))
    thing("student", "-", x, 0, z, 180 + random.uniform(-40, 40))
for x, z in ((-13.6, 10), (13.6, -2), (11.5, -6.5)):
    thing("teacher", "-", x, 0, z, 270 if x > 0 else 90)
# the hallway and the lot: a few people who stepped out
for x, z in ((-12, 14.5), (-9, 15.4), (18, 14), (21, 15), (-24, 14.2)):
    thing("student", "hall", x, 0, z, random.uniform(0, 360))
thing("teacher", "hall", 8, 0, 14.5, 270)
for x in (-25, -18, -11, 11, 18, 25):
    thing("trash", "-", x, 0, 13.0)
for x, z in ((-6, 23), (7, 25), (-14, 40), (12, 38), (20, 50), (-20, 27)):
    thing("student", "lot", x, 0, z, random.uniform(0, 360))
for i, (x, z) in enumerate(((-16, 30), (-9.6, 30), (-3.2, 30), (9.6, 30), (19.2, 30), (-22.4, 44),
                            (-6.4, 44), (3.2, 44), (12.8, 44), (25.6, 44))):
    thing("car", "c%d" % i, x, 0, z, 0 if i % 2 else 180)
thing("limo", "-", 0, 0, 22.5, 90)

with open(os.path.join(DISC, "map.txt"), "w", newline="\n") as f:
    f.write("pyxmap 1\n")
    f.write("world 0a0610 6 60 0.45 35 -55\n")
    f.write("\n".join(lines + things) + "\n")
print("map:", len(lines), "brushes,", len(things), "things")

# =====================================================================================
# textures
# =====================================================================================
TEX = os.path.join(DISC, "textures")
os.makedirs(TEX, exist_ok=True)


def save(img, name):
    img.save(os.path.join(TEX, name + ".png"))


def noisy(img, amt=10, seed=0):
    rnd = random.Random(seed)
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b = px[x, y][:3]
            k = rnd.randint(-amt, amt)
            px[x, y] = (max(0, min(255, r + k)), max(0, min(255, g + k)), max(0, min(255, b + k)))
    return img


def tex(name, base, draw=None, size=64, amt=8):
    img = Image.new("RGB", (size, size), base)
    d = ImageDraw.Draw(img)
    if draw:
        draw(d, img)
    save(noisy(img, amt, hash(name) & 0xffff), name)


def gymfloor(d, img):
    for i in range(8):  # maple boards, with a painted court line
        y = i * 8
        d.line([(0, y), (63, y)], fill=(170, 124, 70))
        off = (i * 23) % 64
        d.line([(off, y), (off, y + 7)], fill=(160, 116, 64))
    d.line([(0, 40), (63, 40)], fill=(40, 60, 140), width=2)


def block(d, img):
    for row in range(8):
        y = row * 8
        d.line([(0, y), (63, y)], fill=(150, 144, 130))
        off = 0 if row % 2 else 16
        for x in range(off, 64, 32):
            d.line([(x, y), (x, y + 7)], fill=(150, 144, 130))


def brick(d, img):
    for row in range(16):
        y = row * 4
        d.line([(0, y), (63, y)], fill=(110, 90, 80))
        off = 0 if row % 2 else 8
        for x in range(off, 64, 16):
            d.line([(x, y), (x, y + 3)], fill=(110, 90, 80))


def locker(d, img):
    for x in (0, 16, 32, 48):  # four doors a tile, vents up top, a handle
        d.rectangle((x, 0, x + 15, 63), outline=(30, 50, 80))
        for y in (6, 9, 12):
            d.line([(x + 4, y), (x + 11, y)], fill=(34, 60, 96))
        d.rectangle((x + 11, 30, x + 12, 36), fill=(170, 176, 186))


def stage(d, img):
    for y in range(0, 64, 8):
        d.line([(0, y), (63, y)], fill=(70, 30, 44))


def curtain(d, img):
    for x in range(0, 64, 8):
        d.rectangle((x, 0, x + 3, 63), fill=(120, 30, 46))


def bleach(d, img):
    for y in range(0, 64, 16):
        d.rectangle((0, y, 63, y + 3), fill=(110, 84, 50))


def asphalt(d, img):
    rnd = random.Random(3)
    for i in range(120):
        x, y = rnd.randrange(64), rnd.randrange(64)
        d.point((x, y), fill=(70, 72, 76))


def door(d, img):
    d.rectangle((8, 6, 26, 26), fill=(170, 200, 220), outline=(60, 20, 16))  # a little window
    d.rectangle((40, 34, 58, 38), fill=(180, 180, 186))                       # push bar


def tile(d, img):
    for i in range(0, 64, 16):
        d.line([(i, 0), (i, 63)], fill=(190, 186, 176))
        d.line([(0, i), (63, i)], fill=(190, 186, 176))


def fence(d, img):
    for i in range(-64, 64, 6):
        d.line([(i, 0), (i + 64, 64)], fill=(120, 126, 132))
        d.line([(i + 64, 0), (i, 64)], fill=(120, 126, 132))


def terrazzo(d, img):
    rnd = random.Random(5)
    for i in range(160):
        x, y = rnd.randrange(64), rnd.randrange(64)
        d.point((x, y), fill=rnd.choice([(140, 136, 128), (190, 186, 178), (120, 110, 100)]))


tex("gymfloor", (196, 152, 92), gymfloor)
tex("block", (184, 176, 160), block)
tex("brick", (138, 88, 68), brick, amt=12)
tex("locker", (58, 106, 154), locker, amt=6)
tex("stage", (90, 42, 58), stage)
tex("curtain", (106, 26, 40), curtain, amt=6)
tex("bleach", (138, 106, 64), bleach)
tex("asphalt", (46, 48, 52), asphalt, amt=6)
tex("door", (122, 42, 34), door, amt=6)
tex("tile", (216, 212, 200), tile, amt=4)
tex("fence", (60, 64, 70), fence, amt=4)
tex("terrazzo", (168, 164, 154), terrazzo, amt=4)

# the banner over the stage
FONT = "C:/Windows/Fonts/arialbd.ttf"
img = Image.new("RGB", (256, 48), (40, 20, 70))
d = ImageDraw.Draw(img)
fnt = ImageFont.truetype(FONT, 26)
s = "PROM NIGHT"
w = d.textlength(s, font=fnt)
for i in range(0, 256, 12):  # glitter
    d.point((i + 3, 4), fill=(230, 200, 90))
    d.point((i + 9, 43), fill=(230, 200, 90))
d.text(((256 - w) / 2 + 2, 9), s, font=fnt, fill=(20, 8, 30))
d.text(((256 - w) / 2, 7), s, font=fnt, fill=(255, 214, 110))
fs = ImageFont.truetype(FONT, 9)
s2 = "WESTMERE HIGH  -  A NIGHT TO REMEMBER"
w2 = d.textlength(s2, font=fs)
d.text(((256 - w2) / 2, 35), s2, font=fs, fill=(230, 180, 220))
save(img.transpose(Image.FLIP_TOP_BOTTOM), "banner")  # cube faces show textures bottom-up

# the title card: dripping red letters
img = Image.new("RGBA", (256, 64), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
fnt = ImageFont.truetype("C:/Windows/Fonts/georiab.ttf" if os.path.exists("C:/Windows/Fonts/georiab.ttf") else FONT, 34)
s = "KERRYSIM"
w = d.textlength(s, font=fnt)
x0 = (256 - w) / 2
d.text((x0 + 2, 6), s, font=fnt, fill=(20, 0, 0, 255))
d.text((x0, 4), s, font=fnt, fill=(170, 10, 16, 255))
rnd = random.Random(9)
px = img.load()
for i in range(26):  # drips running off the bottoms of the letters
    x = int(x0 + rnd.uniform(4, w - 4))
    y = 40
    while y < 63 and px[x, y - 1][3] == 0:
        y -= 1
        if y < 10:
            break
    ln = rnd.randint(3, 18)
    for k in range(ln):
        if y + k < 64:
            px[x, y + k] = (150, 8, 14, 255)
            if k < ln - 2 and x + 1 < 256:
                px[x + 1, y + k] = (120, 6, 10, 255)
save(img, "title")

# the disc's label
img = Image.new("RGB", (64, 64), (236, 220, 226))
d = ImageDraw.Draw(img)
d.polygon([(18, 34), (22, 22), (28, 30), (32, 18), (36, 30), (42, 22), (46, 34)], fill=(220, 180, 60), outline=(140, 100, 30))
for x, y in ((22, 22), (32, 18), (42, 22)):
    d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(200, 40, 80))
rnd = random.Random(4)
for i in range(40):  # blood running down from the top
    x = rnd.randrange(64)
    ln = rnd.randint(4, 40)
    d.line([(x, 0), (x, ln)], fill=(150, 10, 16), width=rnd.choice([1, 1, 2]))
d.rectangle((0, 0, 63, 6), fill=(150, 10, 16))
px = img.load()
for y in range(64):
    for x in range(64):
        if math.hypot(x - 31.5, y - 31.5) > 31.6:
            px[x, y] = (12, 4, 6)
save(img, "disc")

# =====================================================================================
# models
# =====================================================================================
MOD = os.path.join(DISC, "models")
os.makedirs(MOD, exist_ok=True)
src = open(os.path.join(OUTBREAK, "models", "survivor.txt")).read().splitlines()
ANIMS = [l for l in src if not l.startswith("part ") and not l.startswith("group ") and not l.startswith("pyxmodel")]
FIG_GROUPS = [("hips", 0, 1.02, 0, "-"), ("thigh_r", 0.09, 1.0, 0, "hips"), ("shin_r", 0.09, 0.53, 0, "thigh_r"),
              ("thigh_l", -0.09, 1.0, 0, "hips"), ("shin_l", -0.09, 0.53, 0, "thigh_l"), ("torso", 0, 1.08, 0, "hips"),
              ("head", 0, 1.66, 0, "torso"), ("arm_r", 0.22, 1.55, 0, "torso"), ("forearm_r", 0.22, 1.25, 0, "arm_r"),
              ("hand_r", 0.22, 0.96, 0, "forearm_r"), ("arm_l", -0.22, 1.55, 0, "torso"),
              ("forearm_l", -0.22, 1.25, 0, "arm_l"), ("hand_l", -0.22, 0.96, 0, "forearm_l")]


def figure(name, f):
    """The rig from ONLY GROWTH: tall, thin, small heads, faces nearly blank. Suits, or a gown (dress=True).
    blood: splashes of red over everything (the queen, after the bucket)."""
    out = ["pyxmodel 1"]
    blood = f.get("blood")
    rnd = random.Random(name)

    def p(shape, g, x, y, z, w, h, d, col, rx=0, ry=0, rz=0):
        out.append("part %s %g %g %g %g %g %g %g %g %g %s - %s" % (shape, x, y, z, w, h, d, rx, ry, rz, col, g))

    def splat(g, x, y, z, w, h, d):  # a few runs of blood stuck on, a hair proud of the surface
        if blood:
            for i in range(3):
                ww = w * rnd.uniform(0.2, 0.45)
                hh = h * rnd.uniform(0.5, 1.0)
                p("box", g, x + rnd.uniform(-w, w) * 0.4, y + rnd.uniform(-h, h) * 0.3, z, ww, hh, d,
                  rnd.choice(["7a0a0e", "8e1014", "5e070a"]))

    sk, top, legs = f["skin"], f["top"], f["legs"]
    dress = f.get("dress")
    for s, g1, g2 in ((1, "thigh_r", "shin_r"), (-1, "thigh_l", "shin_l")):
        x = 0.09 * s
        p("cyl", g1, x, 0.77, 0, 0.13, 0.5, 0.14, legs)
        p("cyl", g2, x, 0.3, 0, 0.105, 0.47, 0.115, legs)
        p("box", g2, x, 0.035, -0.025, 0.1, 0.07, 0.2, f["shoes"])
        p("wedge", g2, x, 0.035, -0.155, 0.1, 0.07, 0.07, f["shoes"])
    p("cyl", "hips", 0, 1.0, 0, 0.29, 0.16, 0.19, top if dress else legs)
    if dress:  # the skirt: a long bell from the waist to the floor, on the hips so it doesn't bend with the legs
        p("cone", "hips", 0, 0.55, 0, 0.62, 0.95, 0.56, top)
        p("cyl", "hips", 0, 0.09, 0, 0.6, 0.12, 0.54, f.get("top2", top))
        splat("hips", 0.1, 0.6, -0.2, 0.18, 0.4, 0.04)
        splat("hips", -0.14, 0.35, -0.24, 0.16, 0.3, 0.04)
        splat("hips", 0.02, 0.25, 0.25, 0.3, 0.3, 0.03)
    p("cyl", "torso", 0, 1.18, 0, 0.26 if dress else 0.28, 0.22, 0.18, top)
    p("cyl", "torso", 0, 1.41, 0, 0.32 if dress else 0.35, 0.3, 0.2, top)
    p("cyl", "torso", 0, 1.545, 0, 0.27 if dress else 0.3, 0.08, 0.18, sk if dress else top)
    for s in (1, -1):
        p("ball", "torso", 0.145 * s, 1.535, 0, 0.12, 0.1, 0.14, sk if dress else top)
    if dress:
        p("box", "torso", 0, 1.5, -0.098, 0.15, 0.07, 0.01, sk)   # neckline
        splat("torso", 0.04, 1.4, -0.11, 0.2, 0.2, 0.02)
        splat("torso", -0.03, 1.2, -0.105, 0.12, 0.14, 0.02)
        splat("torso", 0, 1.45, 0.11, 0.26, 0.24, 0.02)
    else:
        p("box", "torso", 0, 1.47, -0.104, 0.075, 0.17, 0.01, f["shirt"])
        for s in (1, -1):
            p("box", "torso", 0.056 * s, 1.43, -0.106, 0.04, 0.17, 0.012, f["top2"], 0, 0, 16 * s)
        if f.get("tie"):
            p("box", "torso", 0, 1.5, -0.112, 0.06, 0.025, 0.01, f["accent"])  # a bow tie
            p("box", "torso", 0, 1.5, -0.112, 0.02, 0.035, 0.012, f["accent"])
        p("box", "torso", 0.115, 1.455, -0.106, 0.035, 0.03, 0.01, f["accent"])  # a corsage / boutonniere
    p("cyl", "head", 0, 1.665, 0, 0.08, 0.11, 0.085, sk)
    p("ball", "head", 0, 1.79, 0, 0.165, 0.225, 0.185, sk)
    hs = f.get("hair_style", "short")
    if hs == "short":
        p("ball", "head", 0, 1.835, 0.015, 0.172, 0.16, 0.19, f["hair"])
    elif hs == "bun":
        p("ball", "head", 0, 1.83, 0.02, 0.175, 0.17, 0.19, f["hair"])
        p("ball", "head", 0, 1.9, 0.06, 0.08, 0.07, 0.08, f["hair"])
    elif hs == "long":  # down past the shoulders
        p("ball", "head", 0, 1.83, 0.02, 0.18, 0.18, 0.2, f["hair"])
        p("cyl", "head", 0, 1.62, 0.06, 0.2, 0.34, 0.12, f["hair"])
    elif hs == "bald":
        pass
    if blood:  # it's in her hair and down her face
        p("ball", "head", 0, 1.86, 0.0, 0.16, 0.1, 0.17, "7a0a0e")
        p("box", "head", 0.04, 1.75, -0.092, 0.03, 0.09, 0.01, "8e1014")
        p("box", "head", -0.05, 1.77, -0.09, 0.025, 0.06, 0.01, "6e080c")
    for s in (1, -1):
        p("ball", "head", 0.084 * s, 1.785, 0.01, 0.025, 0.05, 0.04, sk)
        p("box", "head", 0.036 * s, 1.8, -0.088, 0.026, 0.011, 0.012, "f4f0e8" if blood else "1e1a18")
    p("box", "head", 0, 1.772, -0.094, 0.02, 0.042, 0.02, f["skin2"])
    p("box", "head", 0, 1.737, -0.084, 0.04, 0.006, 0.01, f["mouth"])
    for s, ga, gf, gh in ((1, "arm_r", "forearm_r", "hand_r"), (-1, "arm_l", "forearm_l", "hand_l")):
        x = 0.22 * s
        arm = sk if dress else top
        p("cyl", ga, x, 1.4, 0, 0.09 if dress else 0.1, 0.32, 0.095 if dress else 0.105, arm)
        p("cyl", gf, x, 1.1, 0, 0.075 if dress else 0.085, 0.29, 0.08 if dress else 0.09, arm)
        if not dress:
            p("cyl", gf, x, 0.965, 0, 0.072, 0.025, 0.075, f["shirt"])
        p("ball", gh, x, 0.9, -0.005, 0.06, 0.12, 0.08, sk)
        splat(ga, x, 1.38, -0.04, 0.06, 0.18, 0.06)
        splat(gf, x, 1.05, -0.03, 0.05, 0.14, 0.06)
    for g in FIG_GROUPS:
        out.append("group %s %g %g %g %s" % g)
    out += ANIMS
    with open(os.path.join(MOD, name + ".txt"), "w", newline="\n") as fo:
        fo.write("\n".join(out) + "\n")


SKINS = [("e8c0a4", "d4a88c"), ("c8946c", "b07c58"), ("8a5a3a", "74482c"), ("f0d0b8", "dcb8a0"), ("a87050", "906040")]
HAIRS = ["2a1e16", "6a4a2a", "c8a060", "1a1414", "8a3a1e"]
queen = {"skin": "eedad0", "skin2": "e0c8bc", "hair": "c89a6a", "hair_style": "long", "top": "f0d8e0",
         "top2": "e8c8d4", "legs": "eedad0", "shoes": "e8d8dc", "mouth": "b08088", "dress": True}
figure("queen", queen)
bq = dict(queen)
bq.update({"blood": True, "top": "c89aa4", "top2": "8e1014", "hair": "8a2a24", "skin": "d8b0a8", "skin2": "b07068",
           "shoes": "8e1014", "mouth": "5e070a"})
figure("queen_blood", bq)
gowns = ["c8202e", "1a8a8a", "d8b040", "6a2a9a", "e88ab0", "2a4ab0", "101014", "40a050"]
suits = [("14141a", "202028"), ("1e2a48", "28365a"), ("8ab0d8", "a0c4e8"), ("4a2a1a", "5a3a2a"), ("e8e4dc", "d8d4cc"),
         ("3a3a3e", "48484e")]
n = 0
for i, g in enumerate(gowns):
    sk = SKINS[i % len(SKINS)]
    figure("girl_%d" % i, {"skin": sk[0], "skin2": sk[1], "hair": HAIRS[(i * 2) % 5], "top": g, "top2": g, "legs": sk[0],
                           "shoes": "1a1a1a", "mouth": "8a4a48", "dress": True,
                           "hair_style": ("long", "bun", "long", "short")[i % 4]})
for i, (c, c2) in enumerate(suits):
    sk = SKINS[(i + 2) % len(SKINS)]
    figure("boy_%d" % i, {"skin": sk[0], "skin2": sk[1], "hair": HAIRS[(i * 3 + 1) % 5], "top": c, "top2": c2,
                          "shirt": "f4f2ee" if i != 4 else "c0d8f0", "legs": c, "shoes": "101010",
                          "accent": "c02030" if i % 2 else "101010", "tie": True, "mouth": "7a4a40",
                          "hair_style": ("short", "short", "bald", "short")[i % 4]})
figure("teacher_0", {"skin": "d8a88c", "skin2": "c09074", "hair": "8a8a88", "hair_style": "short", "top": "6a5a40",
                     "top2": "5a4a34", "shirt": "e8e0c8", "legs": "4a4034", "shoes": "3a2a1a", "accent": "8a2a20",
                     "tie": True, "mouth": "8a5a4a"})
figure("teacher_1", {"skin": "b07c58", "skin2": "986444", "hair": "2a2220", "hair_style": "bun", "top": "3a4a6a",
                     "top2": "3a4a6a", "legs": "b07c58", "shoes": "2a2a2a", "mouth": "6a3a30", "dress": True})


def model(name, parts, groups=()):
    out = ["pyxmodel 1"]
    for pt in parts:
        shape, x, y, z, w, h, d, col = pt[:8]
        rx, ry, rz = (pt[8:11] + (0, 0, 0))[:3] if len(pt) > 8 else (0, 0, 0)
        g = pt[11] if len(pt) > 11 else "-"
        out.append("part %s %g %g %g %g %g %g %g %g %g %s - %s" % (shape, x, y, z, w, h, d, rx, ry, rz, col, g))
    with open(os.path.join(MOD, name + ".txt"), "w", newline="\n") as fo:
        fo.write("\n".join(out) + "\n")


# props stand on their origin (the physics draws them from the bottom of their box)
model("chair", [("box", 0, 0.44, 0, 0.42, 0.05, 0.42, "c8c0b0"),
                ("box", 0, 0.7, 0.19, 0.42, 0.5, 0.04, "c8c0b0"),
                ("box", -0.18, 0.21, -0.18, 0.04, 0.42, 0.04, "8a8a90"), ("box", 0.18, 0.21, -0.18, 0.04, 0.42, 0.04, "8a8a90"),
                ("box", -0.18, 0.21, 0.18, 0.04, 0.42, 0.04, "8a8a90"), ("box", 0.18, 0.21, 0.18, 0.04, 0.42, 0.04, "8a8a90")])
model("table", [("cyl", 0, 0.74, 0, 1.5, 0.04, 1.5, "f4f0f0"),            # a round table in a white cloth
                ("cyl", 0, 0.5, 0, 1.52, 0.46, 1.52, "ece6e8"),
                ("cyl", 0, 0.82, 0, 0.18, 0.14, 0.18, "c83a6a"),            # a centrepiece
                ("ball", 0, 0.95, 0, 0.22, 0.16, 0.22, "f0a0c0")])
model("punch", [("box", 0, 0.4, 0, 2.2, 0.8, 0.8, "e8e0e4"),
                ("cyl", 0, 0.86, 0, 0.6, 0.14, 0.6, "c8e0ec"),
                ("cyl", 0, 0.9, 0, 0.5, 0.08, 0.5, "d02a4a"),               # the punch
                ("box", -0.7, 0.85, 0, 0.3, 0.1, 0.4, "e8c8a0"), ("box", 0.7, 0.85, 0, 0.3, 0.1, 0.4, "8a5a3a")])
model("dj", [("box", 0, 0.5, 0, 2.4, 1.0, 0.9, "1a1a20"), ("box", 0, 1.03, 0, 2.2, 0.06, 0.8, "2a2a30"),
             ("cyl", -0.5, 1.07, 0, 0.5, 0.03, 0.5, "101010"), ("cyl", 0.5, 1.07, 0, 0.5, 0.03, 0.5, "101010"),
             ("box", 0, 0.5, -0.46, 2.0, 0.2, 0.02, "c040c0")])
model("speaker", [("box", 0, 0.75, 0, 0.8, 1.5, 0.6, "141418"), ("cyl", 0, 1.05, -0.3, 0.5, 0.04, 0.5, "2a2a30", 90),
                  ("cyl", 0, 0.45, -0.3, 0.3, 0.04, 0.3, "2a2a30", 90)])
model("trash", [("cyl", 0, 0.45, 0, 0.55, 0.9, 0.55, "3a5a3a"), ("cyl", 0, 0.92, 0, 0.58, 0.06, 0.58, "2a4a2a")])
model("bucket", [("cyl", 0, 0.3, 0, 0.7, 0.6, 0.7, "8a8e94"), ("cyl", 0, 0.58, 0, 0.6, 0.04, 0.6, "6a0a0e"),
                 ("box", 0, 0.62, 0, 0.74, 0.03, 0.03, "4a4e54")])
model("crown", [("cyl", 0, 0.03, 0, 0.17, 0.06, 0.17, "e8c050"),
                ("cone", 0.06, 0.1, 0, 0.04, 0.08, 0.04, "e8c050"), ("cone", -0.06, 0.1, 0, 0.04, 0.08, 0.04, "e8c050"),
                ("cone", 0, 0.11, -0.065, 0.04, 0.1, 0.04, "e8c050"), ("cone", 0, 0.1, 0.06, 0.04, 0.08, 0.04, "e8c050"),
                ("ball", 0, 0.16, -0.065, 0.03, 0.03, 0.03, "d02050")])
model("throne", [("box", 0, 0.25, 0, 0.9, 0.5, 0.8, "c0a040"), ("box", 0, 0.9, 0.36, 0.9, 1.3, 0.1, "d0b050"),
                 ("box", 0, 0.52, 0, 0.8, 0.06, 0.7, "a01838")])
model("door_slab", [("box", 0, 1.4, 0, 2.0, 2.8, 0.1, "7a2a22"), ("box", 0.5, 1.7, -0.06, 0.5, 0.5, 0.02, "aacce0"),
                    ("box", -0.3, 1.2, -0.06, 0.9, 0.06, 0.03, "b0b0b6")])


def car(name, body, glass="1a2430"):
    model(name, [("box", 0, 0.55, 0, 1.8, 0.6, 4.2, body), ("box", 0, 1.05, 0.2, 1.6, 0.5, 2.2, glass),
                 ("box", 0, 1.32, 0.2, 1.55, 0.06, 2.0, body),
                 ("cyl", 0.86, 0.32, 1.3, 0.62, 0.22, 0.62, "121212", 0, 0, 90), ("cyl", -0.86, 0.32, 1.3, 0.62, 0.22, 0.62, "121212", 0, 0, 90),
                 ("cyl", 0.86, 0.32, -1.3, 0.62, 0.22, 0.62, "121212", 0, 0, 90), ("cyl", -0.86, 0.32, -1.3, 0.62, 0.22, 0.62, "121212", 0, 0, 90),
                 ("box", 0.55, 0.62, -2.11, 0.3, 0.12, 0.02, "f8f0c8"), ("box", -0.55, 0.62, -2.11, 0.3, 0.12, 0.02, "f8f0c8"),
                 ("box", 0.6, 0.62, 2.11, 0.3, 0.1, 0.02, "c01010"), ("box", -0.6, 0.62, 2.11, 0.3, 0.1, 0.02, "c01010")])


for i, c in enumerate(("8a1a1a", "1a3a6a", "c8c0a8", "2a5a2a", "e0a030", "3a3a3e")):
    car("car_%d" % i, c)
model("limo", [("box", 0, 0.55, 0, 1.9, 0.6, 7.0, "f0f0f0"), ("box", 0, 1.05, 0.3, 1.7, 0.5, 5.2, "1a2430"),
               ("box", 0, 1.32, 0.3, 1.65, 0.06, 5.0, "f0f0f0"),
               ("cyl", 0.9, 0.32, 2.5, 0.62, 0.22, 0.62, "121212", 0, 0, 90), ("cyl", -0.9, 0.32, 2.5, 0.62, 0.22, 0.62, "121212", 0, 0, 90),
               ("cyl", 0.9, 0.32, -2.5, 0.62, 0.22, 0.62, "121212", 0, 0, 90), ("cyl", -0.9, 0.32, -2.5, 0.62, 0.22, 0.62, "121212", 0, 0, 90)])

# =====================================================================================
# sounds
# =====================================================================================
SND = os.path.join(DISC, "sounds")
os.makedirs(SND, exist_ok=True)
for n_ in ("flesh", "hit_blunt", "hit_metal", "glass", "hurt", "door_bang", "door_break", "zdie", "swing", "water"):
    with open(os.path.join(OUTBREAK, "sounds", n_ + ".txt")) as fi, open(os.path.join(SND, n_ + ".txt"), "w", newline="\n") as fo:
        fo.write(fi.read())


def sound(name, synth, steps, bpm, notes):
    with open(os.path.join(SND, name + ".txt"), "w", newline="\n") as f:
        f.write("pyxsound 1\nsynth %s\npattern %d %d\n" % (synth, steps, bpm))
        for nt in notes:
            f.write("note %d %d %d\n" % nt)


# the prom: a slow dance, too sweet
sound("prom", "tri 0.14 0.02 0.4 0.5 0.4 0.3 0.6", 64, 76,
      [(0, 60, 4), (0, 64, 4), (4, 67, 4), (8, 72, 6), (14, 71, 2), (16, 57, 4), (16, 69, 4), (20, 64, 4), (24, 67, 8),
       (32, 53, 4), (32, 65, 4), (36, 69, 4), (40, 72, 6), (46, 74, 2), (48, 55, 4), (48, 71, 4), (52, 67, 4), (56, 62, 8)])
# after: a low, sour drone that doesn't stop
sound("drone", "saw 0.12 1.5 0.5 1 2.0 0.3 0.12", 32, 40, [(0, 31, 32), (0, 38, 32), (16, 37, 16)])
sound("crown", "sine 0.3 0.002 0.3 0.2 0.6 0.2 1", 16, 300, [(0, 84, 2), (2, 88, 2), (4, 91, 4), (8, 96, 6)])
sound("applause", "noise 0.25 0.1 0.6 0.7 0.8 0.5 0.6", 32, 120,
      [(0, 70, 2), (2, 74, 2), (4, 70, 2), (6, 76, 2), (8, 72, 2), (10, 74, 2), (12, 70, 3), (16, 72, 4), (22, 70, 6)])
sound("slosh", "noise 0.6 0 0.5 0.3 0.8 0 0.5", 16, 200, [(0, 44, 4), (3, 38, 6), (8, 34, 6)])
sound("laugh", "square 0.12 0.01 0.06 0 0.05 0 0.5", 32, 480,               # haha, hahaha, ha
      [(0, 72, 1), (2, 72, 1), (4, 74, 1), (8, 76, 1), (10, 76, 1), (12, 76, 1), (16, 69, 1), (18, 71, 1),
       (22, 72, 1), (24, 74, 1), (26, 72, 1)])
sound("snap", "saw 0.5 0 0.8 0 1.2 0 0.4", 16, 200, [(0, 30, 2), (0, 42, 2), (2, 29, 8), (2, 41, 8)])
sound("tk_grab", "sine 0.35 0 0.3 0 0.3 0 0.8", 8, 300, [(0, 48, 1), (1, 55, 1), (2, 60, 3)])
sound("tk_hold", "saw 0.06 0.05 0.2 0.8 0.2 0.4 0.2", 8, 120, [(0, 43, 8), (0, 50, 8)])
sound("throw", "noise 0.45 0 0.2 0 0.25 0 0.5", 8, 400, [(0, 60, 2), (1, 70, 3)])
sound("shove", "noise 0.7 0 0.6 0 0.8 0 0.3", 8, 200, [(0, 30, 4), (0, 40, 4)])
sound("fire", "noise 0.2 0.3 0.3 0.8 0.6 0.3 0.4", 16, 120, [(0, 40, 16)])
sound("whoosh", "noise 0.5 0.05 0.4 0 0.6 0 0.6", 8, 200, [(0, 50, 4)])
sound("scream", "saw 0.22 0.02 0.3 0.5 0.4 0.2 0.5", 8, 260, [(0, 76, 2), (2, 79, 3), (5, 74, 3)])
sound("scream2", "square 0.16 0.02 0.3 0.4 0.4 0.2 0.5", 8, 240, [(0, 81, 3), (3, 77, 4)])
sound("squelch", "noise 0.18 0 0.06 0 0.06 0 0.6", 4, 500, [(0, 40, 1), (1, 34, 1)])
sound("unlock", "pulse 0.25 0.003 0.2 0.2 0.4 0.2 0.7", 16, 260, [(0, 48, 2), (2, 55, 2), (4, 60, 4), (8, 63, 6)])
sound("crash", "noise 0.8 0 0.5 0 0.9 0 0.5", 8, 300, [(0, 36, 3), (2, 30, 5)])
sound("alarm", "square 0.12 0 0.1 0.9 0.1 0 0.5", 16, 300, [(0, 84, 3), (4, 79, 3), (8, 84, 3), (12, 79, 3)])

# =====================================================================================
# particles
# =====================================================================================
PART = os.path.join(DISC, "particles")
os.makedirs(PART, exist_ok=True)
with open(os.path.join(OUTBREAK, "particles", "blood.txt")) as fi, open(os.path.join(PART, "blood.txt"), "w", newline="\n") as fo:
    fo.write(fi.read())
for n_ in ("glass", "spark"):
    with open(os.path.join(OUTBREAK, "particles", n_ + ".txt")) as fi, open(os.path.join(PART, n_ + ".txt"), "w", newline="\n") as fo:
        fo.write(fi.read())


def fx(name, **k):
    keys = ["count", "rate", "life", "vary", "speed", "cone", "aim", "drag", "gravity", "area", "spin", "bounce", "size",
            "size_end", "shape", "collide", "glow", "fade", "colors"]
    with open(os.path.join(PART, name + ".txt"), "w", newline="\n") as f:
        f.write("# PYX particle effect\n")
        for key in keys:
            f.write("%s %s\n" % (key, k[key]))


base = dict(count=1, rate=20, life=1, vary=0.4, speed=1, cone=30, aim=90, drag=1, gravity=0, area=0.1, spin=0,
            bounce=0, size=0.1, size_end=0.05, shape="square", collide=0, glow=0, fade=1, colors="ffffff")


def F(name, **k):
    d_ = dict(base)
    d_.update(k)
    fx(name, **d_)


# the bucket's load: a heavy red sheet coming down
F("pour", count=0, rate=260, life=0.7, vary=0.3, speed=1.5, cone=20, aim=-90, gravity=18, area=0.25, size=0.16,
  size_end=0.1, collide=1, bounce=0.05, colors="8e1014 6a0a0e a8161c")
F("splash", count=90, rate=0, life=1.2, vary=0.5, speed=5, cone=85, aim=90, drag=0.8, gravity=14, area=0.3, size=0.12,
  size_end=0.06, collide=1, bounce=0.1, colors="8e1014 6a0a0e a8161c 5a060a")
F("drip", count=0, rate=8, life=0.9, vary=0.5, speed=0.2, cone=40, aim=-90, gravity=9, area=0.25, size=0.05,
  size_end=0.04, collide=1, colors="7a0a0e 8e1014")
F("gore", count=40, rate=0, life=1.2, vary=0.5, speed=4.2, cone=80, aim=90, drag=0.8, gravity=12, area=0.2, size=0.09,
  size_end=0.05, collide=1, bounce=0.05, colors="8e1014 6a0a0e a8161c 5a060a")
F("tk", count=0, rate=26, life=0.5, vary=0.5, speed=1.4, cone=180, aim=90, drag=2, gravity=-1, area=0.4, size=0.06,
  size_end=0.0, glow=1, colors="ff4040 ff8080 c01020")
F("fire", count=0, rate=30, life=0.8, vary=0.4, speed=1.8, cone=25, aim=90, drag=1, gravity=-2, area=0.55, size=0.3,
  size_end=0.05, glow=1, colors="ff9020 ff6010 e03000 ffc040")
F("smoke", count=0, rate=5, life=3.0, vary=0.4, speed=1.0, cone=25, aim=90, drag=0.6, gravity=-0.6, area=0.5, size=0.7,
  size_end=2.2, spin=30, colors="1a1614 2a2420 3a3430")
F("wave", count=60, rate=0, life=0.45, vary=0.3, speed=11, cone=40, aim=0, drag=2, gravity=0, area=0.4, size=0.12,
  size_end=0.0, glow=1, colors="ff3030 ff8080 ffffff")
F("debris", count=24, rate=0, life=1.4, vary=0.5, speed=4, cone=70, aim=90, drag=0.5, gravity=14, area=0.3, size=0.1,
  size_end=0.08, collide=1, bounce=0.3, colors="8a2a22 6a5040 c8c0a8")
F("confetti", count=0, rate=12, life=4, vary=0.5, speed=0.3, cone=60, aim=-90, drag=2, gravity=0.6, area=6, size=0.06,
  size_end=0.06, spin=200, colors="ffd040 ff60a0 60c0ff ffffff")

with open(os.path.join(DISC, "disc.txt"), "w", newline="\n") as f:
    f.write("# PYX disc metadata\ncreator venty\nhighscore false\n")
print("built", os.path.normpath(DISC))
