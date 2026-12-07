# Paints disc labels (textures/disc.png, 64x64 pixel art) for the discs that came with PYX.
#
#   python tools/make_disc_art.py            all of them
#   python tools/make_disc_art.py baseball   just one
#
# The middle of the label is hidden under the disc's clear hub (about 10 px across from the center), so
# each picture is built around it. No text: at this size it can't be read anyway.
import math
import os
import random
import sys

from PIL import Image, ImageDraw

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "discs")
N = 64
C = 31.5


def new(bg):
    img = Image.new("RGB", (N, N), bg)
    return img, ImageDraw.Draw(img), img.load()


def each(fn):
    for y in range(N):
        for x in range(N):
            fn(x, y, math.hypot(x - C, y - C), math.atan2(y - C, x - C))


def finish(px, outside, rim=None):
    """Everything beyond the disc's edge goes to `outside`; an optional 1 px rim just inside it."""
    def f(x, y, r, a):
        if r > 31.6:
            px[x, y] = outside
        elif rim and r > 30.6:
            px[x, y] = rim
    each(f)


def save(img, disc):
    path = os.path.join(ROOT, disc, "textures", "disc.png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path)
    print("wrote", os.path.normpath(path))


# ------------------------------------------------------------------ HOME RUN DERBY: a baseball
def baseball():
    img, d, px = new((236, 230, 214))
    # leather shading: darker towards the bottom right
    def shade(x, y, r, a):
        k = ((x - 20) + (y - 20)) / 90
        if k > 0.35:
            px[x, y] = (222, 214, 196) if k < 0.6 else (204, 196, 178)
    each(shade)
    # the two seams: arcs bulging in from left and right, with red stitches across them
    for side in (-1, 1):
        cx = C + side * 46
        for i in range(-34, 35):
            ang = math.radians(180 + i * 1.4) if side > 0 else math.radians(i * 1.4)
            x, y = cx + math.cos(ang) * 31, C + math.sin(ang) * 31
            px[int(round(x)), int(round(y))] = (196, 186, 166)  # the seam groove
        for i in range(-30, 31, 5):
            ang = math.radians(180 + i * 1.4) if side > 0 else math.radians(i * 1.4)
            x, y = cx + math.cos(ang) * 31, C + math.sin(ang) * 31
            nx, ny = math.cos(ang), math.sin(ang)  # across the seam
            tx, ty = -ny, nx
            for t in (-1, 1):  # a V of stitches
                for k in range(0, 4):
                    sx = x + nx * (k - 1.5) + tx * t * (k * 0.6 + 0.5)
                    sy = y + ny * (k - 1.5) + ty * t * (k * 0.6 + 0.5)
                    if 0 <= sx < N and 0 <= sy < N:
                        px[int(sx), int(sy)] = (204, 40, 40) if k < 3 else (150, 24, 28)
    # a bright scuff of light top left
    for x, y in ((17, 15), (18, 15), (16, 16), (17, 16), (18, 16), (19, 16), (17, 17), (18, 17)):
        px[x, y] = (252, 250, 244)
    finish(px, (30, 60, 40), (180, 172, 152))  # outfield-green surround
    save(img, "baseball")


# ------------------------------------------------------------------ PYX demo: hop between coins
def demo():
    img, d, px = new((92, 160, 236))
    # sky gets lighter towards the horizon
    for y in range(N):
        for x in range(N):
            if y > 20:
                px[x, y] = (120, 186, 244) if y < 34 else (150, 206, 250)
    # clouds
    for cx, cy in ((14, 14), (46, 10)):
        d.ellipse((cx - 7, cy - 3, cx + 7, cy + 3), fill=(246, 250, 255))
        d.ellipse((cx - 3, cy - 6, cx + 4, cy + 1), fill=(246, 250, 255))
    # rolling hills and grass
    for x in range(N):
        h1 = 44 + 5 * math.sin(x * 0.12 + 1)
        h2 = 50 + 3 * math.sin(x * 0.2)
        for y in range(N):
            if y > h2:
                px[x, y] = (70, 160, 70) if y > h2 + 1 else (130, 210, 100)
            elif y > h1:
                px[x, y] = (96, 186, 90)
    d.rectangle((0, 56, 63, 63), fill=(140, 96, 60))   # dirt
    d.rectangle((0, 56, 63, 57), fill=(90, 170, 70))
    for x in range(0, N, 8):
        d.rectangle((x + 2, 59, x + 4, 60), fill=(118, 80, 50))
    # coins arcing round the hub, like a jump
    for i, ang in enumerate(range(200, 341, 28)):
        a = math.radians(ang)
        cx, cy = C + math.cos(a) * 20, C + 6 + math.sin(a) * 20
        d.ellipse((cx - 3, cy - 4, cx + 3, cy + 4), fill=(255, 208, 64), outline=(196, 140, 30))
        d.rectangle((cx - 0.5, cy - 2, cx + 0.5, cy + 2), fill=(255, 240, 150))
    finish(px, (40, 70, 120), (230, 240, 255))
    save(img, "demo")


# ------------------------------------------------------------------ MONKEY NET: jungle and a net
def monkey():
    img, d, px = new((26, 80, 46))
    rnd = random.Random(9)
    # leaves: overlapping pointed shapes in a few greens, thickest round the edge
    for _ in range(140):
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(14, 34)
        x, y = C + math.cos(a) * r, C + math.sin(a) * r
        ln = rnd.uniform(5, 9)
        t = a + rnd.uniform(-0.8, 0.8)
        tip = (x + math.cos(t) * ln, y + math.sin(t) * ln)
        side = (math.cos(t + 1.57) * 2.2, math.sin(t + 1.57) * 2.2)
        mid = (x + math.cos(t) * ln * 0.45, y + math.sin(t) * ln * 0.45)
        col = rnd.choice([(40, 120, 60), (56, 150, 70), (34, 100, 52), (76, 170, 80)])
        d.polygon([(x, y), (mid[0] + side[0], mid[1] + side[1]), tip, (mid[0] - side[0], mid[1] - side[1])], fill=col)
    # a banana curling over the top: a thick yellow arc with a darker inside edge and brown tips
    box = (C - 23, C - 25, C + 23, C + 21)
    d.arc(box, 208, 332, fill=(252, 220, 70), width=6)
    d.arc((box[0] + 5, box[1] + 5, box[2] - 5, box[3] - 5), 212, 328, fill=(214, 172, 40), width=1)
    d.arc((box[0] + 1, box[1] + 1, box[2] - 1, box[3] - 1), 230, 300, fill=(255, 244, 160), width=1)
    for ang in (208, 332):
        a = math.radians(ang)
        x, y = (box[0] + box[2]) / 2 + math.cos(a) * 20.5, (box[1] + box[3]) / 2 + math.sin(a) * 20.5
        d.rectangle((x - 1.5, y - 1.5, x + 1, y + 1), fill=(90, 60, 30))
    # the net: a rim and a diamond mesh across the bottom
    def net(x, y, r, a):
        if y > 40 and (abs((x + y) % 6 - 0) < 1 or abs((x - y) % 6 - 0) < 1):
            px[x, y] = (232, 224, 196)
    each(net)
    for x in range(N):  # the hoop
        y = int(40 + ((x - C) / 32) ** 2 * 3)
        px[x, y] = (150, 100, 50)
        px[x, min(63, y + 1)] = (110, 70, 34)
    finish(px, (14, 36, 22), (120, 190, 90))
    save(img, "monkey")


# ------------------------------------------------------------------ PHYSICS PLAYGROUND: kaboom
def physics():
    img, d, px = new((40, 44, 60))
    # an explosion bursting from the middle: spiky rings of color
    def burst(x, y, r, a):
        spike = 4 * math.sin(a * 9) + 2.5 * math.sin(a * 5 + 1)
        if r < 15 + spike:
            px[x, y] = (255, 246, 190)
        elif r < 21 + spike:
            px[x, y] = (255, 200, 60)
        elif r < 26 + spike * 1.2:
            px[x, y] = (236, 104, 40)
        elif r < 29 + spike * 1.3:
            px[x, y] = (150, 50, 40)
    each(burst)
    # crates flung outwards, turned at angles
    def crate(cx, cy, s, ang):
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        pts = [(cx + ca * x - sa * y, cy + sa * x + ca * y) for x, y in ((-s, -s), (s, -s), (s, s), (-s, s))]
        d.polygon(pts, fill=(176, 120, 64), outline=(96, 60, 30))
        d.line([pts[0], pts[2]], fill=(120, 80, 40))
        d.line([pts[1], pts[3]], fill=(120, 80, 40))
    crate(12, 15, 5, 20)
    crate(52, 46, 6, -15)
    crate(50, 12, 4, 40)
    # a red barrel, tipping
    ca, sa = math.cos(math.radians(-25)), math.sin(math.radians(-25))
    def rot(x, y):
        return (14 + ca * x - sa * y, 48 + sa * x + ca * y)
    d.polygon([rot(-5, -7), rot(5, -7), rot(5, 7), rot(-5, 7)], fill=(200, 60, 50), outline=(110, 28, 28))
    for yy in (-3, 3):
        d.line([rot(-5, yy), rot(5, yy)], fill=(120, 30, 30))
    # a ball on its way
    d.ellipse((36, 52, 42, 58), fill=(110, 170, 255), outline=(40, 80, 160))
    d.point((38, 53), fill=(220, 240, 255))
    finish(px, (18, 20, 28), (139, 155, 180))
    save(img, "physics")


# ------------------------------------------------------------------ TILT LIFT: a board of holes, a tipped bar, a ball
def tiltlift():
    img, d, px = new((20, 32, 60))
    holes = [(14, 14), (26, 9), (44, 12), (52, 24), (9, 30), (38, 22), (20, 46), (50, 42), (32, 52), (12, 44)]
    for x, y in holes:
        d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(4, 4, 8), outline=(138, 147, 166))
    d.ellipse((40, 30, 47, 37), fill=(4, 4, 8), outline=(255, 210, 90))   # the lit hole
    d.line([(4, 50), (60, 36)], fill=(201, 206, 214), width=2)          # the bar, tipped
    d.ellipse((26, 37, 33, 44), fill=(242, 245, 250), outline=(120, 128, 140))
    d.point((28, 39), fill=(255, 255, 255))
    finish(px, (12, 12, 18), (210, 60, 138))
    save(img, "tiltlift")


ALL = {"tiltlift": tiltlift, "baseball": baseball, "monkey": monkey}  # (demo and physics: those discs were removed)

if __name__ == "__main__":
    for name in sys.argv[1:] or ALL:
        ALL[name]()
