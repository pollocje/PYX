# FRESH INK disc label: a traditional flash heart with a banner, 64x64.
# Run: python tools/freshink/make_disc_art.py
import math, os
from PIL import Image

N = 64
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "discs", "freshink", "textures", "disc.png")
BG, BG2 = (26, 22, 30), (40, 30, 44)
INK, RED, RED2, CREAM, GOLD = (12, 10, 14), (200, 36, 48), (240, 92, 92), (238, 226, 196), (232, 178, 48)

im = Image.new("RGB", (N, N), BG)
px = im.load()

def heart(x, y, s):
    # classic implicit heart, centred at 0
    x, y = x / s, -y / s
    return (x * x + y * y - 1) ** 3 - x * x * y ** 3 <= 0

grid = [[0] * N for _ in range(N)]
for y in range(N):
    for x in range(N):
        # sunburst rays behind
        a = math.atan2(y - 30, x - 32)
        if int((a + math.pi) / (math.pi / 8)) % 2 == 0:
            px[x, y] = BG2
        if heart(x - 32, y - 28, 19):
            grid[y][x] = 1
# heart: black outline, red fill, highlight
for y in range(N):
    for x in range(N):
        if grid[y][x]:
            edge = any(not (0 <= x + dx < N and 0 <= y + dy < N and grid[y + dy][x + dx])
                       for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2), (1, 1), (-1, -1), (1, -1), (-1, 1)))
            px[x, y] = INK if edge else RED
            if not edge and 14 <= y <= 19 and abs((x - 19) - (19 - y) * 0.9) < 1.2:
                px[x, y] = RED2
# banner across the heart, with folded tails
def band(x0, x1, y0, y1, col):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            px[x, y] = col
for (x0, x1, yo) in ((6, 14, 3), (49, 57, 3)):
    band(x0, x1, 30 + yo, 38 + yo, INK)
    band(x0 + 1, x1 - 1, 31 + yo, 37 + yo, (196, 180, 150))
px[6, 41] = BG; px[57, 41] = BG
band(11, 52, 25, 40, INK)
band(12, 51, 26, 39, CREAM)
# "INK" in chunky 3x5 letters scaled x2 on the banner
FONT = {"I": ["111", "010", "010", "010", "111"],
        "N": ["1001", "1101", "1011", "1001", "1001"],
        "K": ["1001", "1010", "1100", "1010", "1001"]}
cx = 18
for ch in "INK":
    for r, row in enumerate(FONT[ch]):
        for c, bit in enumerate(row):
            if bit == "1":
                band(cx + c * 2, cx + c * 2 + 1, 28 + r * 2, 29 + r * 2, INK)
    cx += len(FONT[ch][0]) * 2 + 3
# sparkles
for sx, sy in ((10, 12), (54, 10), (52, 54), (12, 52)):
    for d in range(-2, 3):
        px[sx + d, sy] = GOLD
        px[sx, sy + d] = GOLD
im.save(OUT)
print("wrote", os.path.normpath(OUT))
