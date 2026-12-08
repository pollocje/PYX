# PRAWN PUNCH disc label: a mantis shrimp's club landing, with a bubble burst. 64x64.
# Run: python tools/prawnpunch/make_disc_art.py
import math, os
from PIL import Image

N = 64
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "discs", "prawnpunch", "textures", "disc.png")
im = Image.new("RGB", (N, N))
px = im.load()
INK = (14, 18, 30)
for y in range(N):
    for x in range(N):
        k = y / N
        c = (int(30 + 30 * (1 - k)), int(110 + 60 * (1 - k)), int(150 + 50 * (1 - k)))
        a = math.atan2(y - 30, x - 40)
        if int((a + math.pi) / (math.pi / 10)) % 2 == 0:
            c = (c[0] + 18, c[1] + 18, c[2] + 14)
        px[x, y] = c

def disc(cx, cy, r, col, edge=None):
    for y in range(N):
        for x in range(N):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if d <= r:
                px[x, y] = edge if (edge and d > r - 1.3) else col

# impact starburst
for y in range(N):
    for x in range(N):
        a = math.atan2(y - 30, x - 42)
        d = math.hypot(x - 42, y - 30)
        spike = 12 + 6 * (0.5 + 0.5 * math.cos(a * 8))
        if d < spike:
            px[x, y] = (255, 236, 120) if d > spike - 2.2 else (255, 255, 220)
# the arm: green and blue segments from the lower left
for pas in range(2):
    for t in range(0, 100):
        k = t / 100
        x = 4 + k * 22
        y = 58 - k * 22
        r = 5.2 - k * 1.2
        if pas == 0:
            disc(x, y, r + 1.2, INK)
        else:
            band = int(k * 6) % 2 == 0
            col = (60, 140, 200) if k > 0.5 else (52, 168, 96)
            disc(x, y, r, col if band else tuple(int(v * 0.8) for v in col))
# the club
disc(30, 35, 9, (228, 74, 90), INK)
disc(27, 31, 3, (255, 160, 170))
disc(33, 30, 1.6, (255, 240, 224))
# bubbles
for bx, by, r in ((50, 14, 3), (56, 22, 2), (46, 48, 2.5), (57, 40, 1.8), (40, 10, 1.6), (52, 54, 1.4), (20, 18, 2)):
    disc(bx, by, r, (210, 244, 255), (120, 190, 220))
    px[int(bx - r * 0.4), int(by - r * 0.4)] = (255, 255, 255)
# two striped eyes peeking in at the bottom right
for ex in (46, 56):
    for y in range(52, 64):
        px[ex, y] = (47, 154, 134)
        px[ex + 1, y] = (47, 154, 134)
    disc(ex + 1, 51, 4, (106, 208, 160), INK)
    for x in range(ex - 3, ex + 5):
        px[x, 51] = (42, 42, 74)
im.save(OUT)
print("wrote", os.path.normpath(OUT))
