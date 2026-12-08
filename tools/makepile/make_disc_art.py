# MAKE PILE disc label: a big dirt pile under a hot sky, a shovel stuck in the top, a flag on it,
# and a clod flying off. 64x64.
# Run: python tools/makepile/make_disc_art.py
import math, os, random
from PIL import Image

N = 64
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "discs", "makepile", "textures", "disc.png")
im = Image.new("RGB", (N, N))
px = im.load()
INK = (30, 18, 10)
rng = random.Random(7)

# sky: orange to blue, with a sun
for y in range(N):
    for x in range(N):
        k = y / N
        c = (int(250 - 120 * (1 - k)), int(170 - 30 * (1 - k)), int(90 + 140 * (1 - k)))
        px[x, y] = c
for y in range(N):
    for x in range(N):
        d = math.hypot(x - 50, y - 14)
        if d < 8:
            px[x, y] = (255, 236, 150) if d > 6.5 else (255, 250, 210)

# grass strip
for y in range(54, N):
    for x in range(N):
        px[x, y] = (78, 140, 52) if (x + y) % 3 else (64, 120, 44)

# the pile: a 34-degree cone, shaded left to right, speckled with clods
top = (30, 14)
for y in range(N):
    for x in range(N):
        h = 58 - abs(x - top[0]) * 1.05     # the slope
        h = min(h, 58)
        if y >= 58 - (58 - top[1]) * max(0.0, 1 - abs(x - top[0]) / 42.0):
            if y > 60:
                continue
            light = 1.0 if x < top[0] else 0.72
            n = rng.random()
            base = (150, 102, 60) if n > 0.18 else ((110, 72, 40) if n > 0.06 else (190, 140, 90))
            px[x, y] = tuple(int(v * light) for v in base)
# outline the slopes
for x in range(N):
    yy = int(58 - (58 - top[1]) * max(0.0, 1 - abs(x - top[0]) / 42.0))
    if yy < 60:
        px[x, yy] = INK

# shovel stuck in the top, leaning
for t in range(0, 14):
    x = top[0] + 2 + t * 0.35
    y = top[1] - 2 - t * 0.9
    for dx in (0, 1):
        xi, yi = int(x) + dx, int(y)
        if 0 <= xi < N and 0 <= yi < N:
            px[xi, yi] = (150, 98, 50) if dx == 0 else (110, 70, 34)
for y in range(top[1] - 1, top[1] + 6):
    for x in range(top[0], top[0] + 6):
        px[x, y] = (170, 178, 188) if x < top[0] + 4 else (120, 126, 136)
for x in range(top[0] + 4, top[0] + 10):     # the grip
    px[x, 1] = INK
    px[x, 2] = (60, 40, 24)

# a little flag on the peak
for y in range(top[1] - 12, top[1] + 1):
    px[top[0] - 4, y] = (240, 240, 240)
for y in range(top[1] - 12, top[1] - 7):
    for x in range(top[0] - 11, top[0] - 4):
        px[x, y] = (226, 52, 40)

# a clod flying off with grains behind it
for i, (x, y) in enumerate(((50, 34), (53, 31), (56, 29), (59, 28))):
    px[x, y] = (120, 80, 44)
for y in range(24, 29):
    for x in range(57, 62):
        if math.hypot(x - 59.5, y - 26.5) < 2.6:
            px[x, y] = (140, 94, 54) if x < 60 else (100, 66, 36)
# grains trickling down the right slope
for x, y in ((44, 37), (47, 41), (50, 45), (53, 49), (40, 32)):
    px[x, y] = (200, 150, 96)

im.save(OUT)
print("wrote", OUT)
