# Generates the PYX app icon (pixel art on a 64x64 grid, scaled to 1024x1024).
# Original design: a three-colour isometric cube over chunky "PYX" letters.
# usage: python3 tools/make_icon.py out.png
import struct, sys, zlib

G = 64            # design grid
SCALE = 16        # 64 * 16 = 1024
RED, YELLOW, BLUE = (200, 74, 58), (255, 208, 64), (64, 160, 255)
NAVY_A, NAVY_B = (28, 34, 56), (42, 45, 58)
OUTLINE = (12, 14, 22)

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

# isometric cube: yellow top, red left, blue right
cx, cy, s = 32, 21, 12.5
hw, hh = s * 0.866, s * 0.5
top = [(cx, cy - s), (cx + hw, cy - s + hh), (cx, cy), (cx - hw, cy - s + hh)]
left = [(cx - hw, cy - s + hh), (cx, cy), (cx, cy + s), (cx - hw, cy + hh)]
right = [(cx, cy), (cx + hw, cy - s + hh), (cx + hw, cy + hh), (cx, cy + s)]
for y in range(G):
    for x in range(G):
        p = (x + 0.5, y + 0.5)
        for face, col in ((top, YELLOW), (left, RED), (right, BLUE)):
            if in_poly(*p, face):
                px[y][x] = col
# dark outline around the cube
cube = [[px[y][x] in (RED, YELLOW, BLUE) for x in range(G)] for y in range(G)]
for y in range(1, G - 1):
    for x in range(1, G - 1):
        if not cube[y][x] and any(cube[y + dy][x + dx] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            px[y][x] = OUTLINE

# chunky 5x7 letters, drawn at 2x, each in one of the three colours
FONT = {
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
}
x0, y0, k = 13, 40, 2
for i, (ch, col) in enumerate(zip("PYX", (RED, YELLOW, BLUE))):
    lx = x0 + i * (5 * k + 4)
    for shadow in (True, False):
        for r, row in enumerate(FONT[ch]):
            for c, bit in enumerate(row):
                if bit == "1":
                    for dy in range(k):
                        for dx in range(k):
                            X = lx + c * k + dx + (1 if shadow else 0)
                            Y = y0 + r * k + dy + (1 if shadow else 0)
                            px[Y][X] = OUTLINE if shadow else col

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
