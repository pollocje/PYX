# Generates the PYX app icon (pixel art on a 64x64 grid, scaled to 1024x1024).
# The PYX emblem (same as the boot screen): a faceted disc with a chunky pixel pupil for a hole.
# usage: python3 tools/make_icon.py out.png
import struct, sys, zlib

G = 64            # design grid
SCALE = 16        # 64 * 16 = 1024
RED, YELLOW, BLUE = (226, 70, 58), (255, 200, 48), (60, 140, 255)
NAVY_A, NAVY_B = (28, 34, 56), (42, 45, 58)
OUTLINE = (12, 14, 22)
GLOW = (44, 58, 120)
CORE = (154, 108, 255)  # the Y

px = [[None] * G for _ in range(G)]  # None = transparent

def inside_rounded(x, y, x0, y0, x1, y1, r):
    cx = min(max(x, x0 + r), x1 - r)
    cy = min(max(y, y0 + r), y1 - r)
    return (x - cx) ** 2 + (y - cy) ** 2 <= r * r

def in_poly(x, y, pts):
    inside = False
    for i in range(len(pts)):
        (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % len(pts)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside

BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]

# rounded-square background with a dithered vertical gradient (PSX-style)
for y in range(G):
    for x in range(G):
        if inside_rounded(x + 0.5, y + 0.5, 6, 6, 58, 58, 11):
            f = (y - 6) / 52
            px[y][x] = NAVY_B if f * 16 > BAYER[(y % 4) * 4 + x % 4] else NAVY_A

import math
CX, CY, R = 32, 32, 22

def polar(deg, r):
    return (math.cos(math.radians(deg)) * r, math.sin(math.radians(deg)) * r)

# soft blue glow behind the emblem
for y in range(G):
    for x in range(G):
        d = math.hypot(x + 0.5 - CX, y + 0.5 - CY) / 27
        if px[y][x] and (1 - d) * 16 > BAYER[(y % 4) * 4 + x % 4]:
            px[y][x] = GLOW

def mix(a, b, k):
    return tuple(int(x + (y - x) * k) for x, y in zip(a, b))

STOPS = [(255, 90, 74), (255, 200, 48), (79, 214, 138), (60, 140, 255), (154, 108, 255)]
GLINT = (245, 247, 255)

# The pupil: a 5x5 grid of 2-pixel blocks with the corners knocked out (PUPIL in src/boot.cpp),
# snapped to the icon's pixel grid. The block up and right of the middle is a white glint.
def pupil_block(x, y):
    gx, gy = (x - (CX - 5)) // 2 - 2, 2 - (y - (CY - 5)) // 2
    if not (-2 <= gx <= 2 and -2 <= gy <= 2) or (abs(gx) == 2 and abs(gy) == 2):
        return None
    return GLINT if (gx, gy) == (1, 1) else OUTLINE

def facet(deg):  # keep in step with facetColor() in src/boot.cpp
    c = mix((164, 176, 204), (242, 245, 255), 0.5 + 0.5 * math.cos(math.radians(2 * (deg - 65))))
    t = ((deg - 15) % 180) / 75
    return mix(c, STOPS[int(t * 5)], 0.82) if t < 1 else c

for y in range(G):
    for x in range(G):
        p = (x + 0.5 - CX, CY - y - 0.5)
        r = math.hypot(*p) / R
        pupil = pupil_block(x, y)
        if r < 1.08:
            px[y][x] = OUTLINE
        if pupil:
            px[y][x] = pupil
        elif r < 1:
            deg = math.degrees(math.atan2(p[1], p[0])) % 360
            c = facet((deg // 15 + 0.5) * 15)
            px[y][x] = mix(c, (42, 48, 80), 0.45) if r > 0.92 else c

# write RGBA PNG, nearest-neighbour scaled
W = G * SCALE
rows = []
for y in range(W):
    row = bytearray(b"\x00")
    for x in range(W):
        c = px[y // SCALE][x // SCALE]
        row += bytes(c + (255,)) if c else b"\x00\x00\x00\x00"
    rows.append(bytes(row))

def chunk(t, d):
    return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)

with open(sys.argv[1], "wb") as f:
    f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, W, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b""))
print("wrote", sys.argv[1])
