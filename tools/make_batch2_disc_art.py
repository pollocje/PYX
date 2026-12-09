# Pure-Python 64x64 pixel-art disc label generator (zero external dependencies).
# Generates textures/disc.png for the 13 batch-2 discs.
import math
import os
import random
import struct
import zlib

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "discs")
N = 64
C = 31.5


def write_png_rgb(path, width, height, pixels):
    """Write a 2D list [y][x] of (r, g, b) tuples as a valid RGB PNG."""
    raw = bytearray()
    for y in range(height):
        raw.append(0)  # filter type 0 (None)
        for x in range(width):
            r, g, b = pixels[y][x]
            raw.extend((r & 255, g & 255, b & 255))

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw), 9)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    print("wrote", os.path.normpath(path))


class Canvas:
    def __init__(self, bg):
        self.px = [[bg for _ in range(N)] for _ in range(N)]

    def set(self, x, y, col):
        ix, iy = int(round(x)), int(round(y))
        if 0 <= ix < N and 0 <= iy < N:
            self.px[iy][ix] = col

    def rect(self, x0, y0, x1, y1, col):
        for y in range(max(0, int(math.floor(y0))), min(N, int(math.ceil(y1)) + 1)):
            for x in range(max(0, int(math.floor(x0))), min(N, int(math.ceil(x1)) + 1)):
                self.px[y][x] = col

    def circle(self, cx, cy, rad, col):
        r2 = rad * rad
        for y in range(max(0, int(cy - rad - 1)), min(N, int(cy + rad + 2))):
            for x in range(max(0, int(cx - rad - 1)), min(N, int(cx + rad + 2))):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r2:
                    self.px[y][x] = col

    def ellipse(self, cx, cy, rx, ry, col):
        for y in range(max(0, int(cy - ry - 1)), min(N, int(cy + ry + 2))):
            for x in range(max(0, int(cx - rx - 1)), min(N, int(cx + rx + 2))):
                if ((x - cx) / max(0.5, rx)) ** 2 + ((y - cy) / max(0.5, ry)) ** 2 <= 1.0:
                    self.px[y][x] = col

    def line(self, x0, y0, x1, y1, col, width=1.0):
        steps = max(1, int(math.hypot(x1 - x0, y1 - y0) * 2))
        rad = (width - 1.0) * 0.5
        for i in range(steps + 1):
            t = i / steps
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            if rad <= 0.2:
                self.set(x, y, col)
            else:
                self.circle(x, y, rad, col)

    def poly(self, pts, col):
        ys = [p[1] for p in pts]
        ymin = max(0, int(math.floor(min(ys))))
        ymax = min(N - 1, int(math.ceil(max(ys))))
        n = len(pts)
        for y in range(ymin, ymax + 1):
            xs = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                for x in range(max(0, int(math.ceil(xs[i]))), min(N, int(math.floor(xs[i + 1])) + 1)):
                    self.px[y][x] = col

    def each(self, fn):
        for y in range(N):
            for x in range(N):
                fn(x, y, math.hypot(x - C, y - C), math.atan2(y - C, x - C))

    def finish(self, outside, rim=None):
        def f(x, y, r, a):
            if r > 31.6:
                self.px[y][x] = outside
            elif rim and r > 30.6:
                self.px[y][x] = rim
        self.each(f)

    def save(self, disc):
        write_png_rgb(os.path.join(ROOT, disc, "textures", "disc.png"), N, N, self.px)


# 1. Kicking the Ball: striped green pitch, white goal net at top, classic soccer ball + kicking cleat
def kicking_the_ball():
    c = Canvas((46, 142, 60))
    # Mowed turf stripes + white pitch markings
    def turf(x, y, r, a):
        if (y // 8) % 2 == 0:
            c.px[y][x] = (58, 164, 72)
        if 12.2 <= r <= 13.4:
            c.px[y][x] = (232, 244, 232)
    c.each(turf)
    # Halfway line
    c.rect(0, 31, 63, 32, (232, 244, 232))
    # White soccer goal frame + mesh net at top
    c.rect(18, 6, 45, 16, (36, 112, 48))
    for gx in range(20, 45, 3):
        c.line(gx, 7, gx, 16, (194, 214, 198), 1.0)
    for gy in (9, 12, 15):
        c.line(18, gy, 45, gy, (194, 214, 198), 1.0)
    c.rect(17, 6, 46, 7, (248, 250, 252))
    c.rect(17, 6, 18, 17, (248, 250, 252))
    c.rect(45, 6, 46, 17, (248, 250, 252))
    # Curved white motion arc from ball toward goal
    for i in range(16):
        t = i / 15.0
        mx = 24 + t * 14 + math.sin(t * math.pi) * 6
        my = 38 - t * 22
        if i % 2 == 0:
            c.circle(mx, my, 1.0, (255, 252, 210))
    # Classic black-and-white soccer ball on bottom-left
    bx, by = 21, 46
    c.circle(bx, by, 8.2, (26, 32, 38))
    c.circle(bx, by, 7.2, (246, 248, 252))
    c.circle(bx - 1, by - 1, 2.2, (24, 28, 36))
    for px, py in ((bx - 5, by - 4), (bx + 4, by - 4), (bx + 5, by + 2), (bx - 1, by + 5), (bx - 6, by + 2)):
        c.circle(px, py, 1.7, (28, 32, 40))
    c.set(bx - 3, by - 4, (255, 255, 255))
    # Kicking soccer cleat on bottom-right
    c.poly([(38, 43), (48, 39), (53, 45), (50, 50), (37, 49)], (220, 48, 54))
    c.poly([(37, 48), (50, 49), (49, 52), (37, 51)], (242, 246, 250))
    c.line(42, 42, 46, 47, (255, 255, 255), 1.2)
    c.line(45, 41, 49, 46, (255, 255, 255), 1.2)
    # Studs under cleat
    for sx in (39, 43, 47):
        c.rect(sx, 52, sx + 1, 53, (34, 38, 46))
    c.finish((18, 52, 24), (238, 244, 232))
    c.save("kicking-the-ball")


# 2. Lineup: height-chart wall, spotlight cone, 4 colorful goofy suspects
def lineup():
    c = Canvas((214, 222, 232))
    # Spotlight beam at top + height-chart horizontal lines
    for y in range(N):
        for x in range(N):
            if y < 14:
                c.px[y][x] = (46, 56, 76)
            elif y >= 53:
                c.px[y][x] = (62, 68, 82)
            elif y % 5 == 0:
                c.px[y][x] = (156, 168, 184)
    # Yellow spotlight cone from top lamp
    c.poly([(31.5, 6), (12, 26), (51, 26)], (246, 238, 198))
    c.rect(26, 4, 37, 8, (252, 218, 84))
    # Four colorful suspects flanking the spindle hole
    suspects = [
        # (cx, skin, shirt, hat_col, hat_type)
        (11, (51, 238, 255), (216, 50, 50), (255, 46, 68), "mohawk"),
        (21, (255, 68, 204), (40, 88, 200), (248, 206, 54), "crown"),
        (42, (102, 255, 68), (232, 116, 32), (34, 38, 48), "glasses"),
        (52, (255, 102, 85), (122, 52, 184), (30, 32, 42), "tophat"),
    ]
    for cx, skin, shirt, hat_col, style in suspects:
        # Torso & shoulders
        c.rect(cx - 4, 34, cx + 4, 52, shirt)
        c.rect(cx - 3, 35, cx + 3, 36, (240, 244, 250))  # collar/stripe
        # Head
        c.circle(cx, 27, 4.2, skin)
        # Eyes
        c.set(cx - 1.5, 26, (20, 22, 30))
        c.set(cx + 1.5, 26, (20, 22, 30))
        c.line(cx - 1.5, 29, cx + 1.5, 29, (34, 24, 32), 1.0)
        # Distinct accessory
        if style == "mohawk":
            c.rect(cx - 1, 18, cx + 1, 23, hat_col)
        elif style == "crown":
            c.poly([(cx - 3, 23), (cx - 3, 19), (cx - 1, 21), (cx, 18), (cx + 1, 21), (cx + 3, 19), (cx + 3, 23)], hat_col)
        elif style == "glasses":
            c.rect(cx - 4, 25, cx - 1, 27, hat_col)
            c.rect(cx + 1, 25, cx + 4, 27, hat_col)
            c.set(cx - 2.5, 26, (220, 244, 255))
            c.set(cx + 2.5, 26, (220, 244, 255))
        elif style == "tophat":
            c.rect(cx - 4, 22, cx + 4, 23, hat_col)
            c.rect(cx - 3, 17, cx + 3, 22, hat_col)
            c.rect(cx - 3, 21, cx + 3, 21, (228, 62, 62))
        # White suspect placard
        c.rect(cx - 3, 41, cx + 3, 46, (248, 248, 244))
        c.line(cx - 2, 43, cx + 2, 43, (36, 40, 52), 1.0)
    c.finish((18, 24, 38), (242, 206, 64))
    c.save("lineup")


# 3. Bench: desert sky, wooden park bench bristling with green cactus needles, cautious shorts above
def bench():
    c = Canvas((244, 178, 92))
    # Desert sunset sky + sandy ground
    for y in range(N):
        for x in range(N):
            if y < 18:
                c.px[y][x] = (232, 126, 72)
            elif y >= 48:
                c.px[y][x] = (212, 168, 102)
    # Sun glow at top-left
    c.circle(16, 12, 5.5, (255, 236, 138))
    # Cautious blue denim shorts hovering at top-right/top-center
    c.rect(24, 10, 39, 17, (54, 104, 176))
    c.rect(24, 16, 30, 21, (54, 104, 176))
    c.rect(33, 16, 39, 21, (54, 104, 176))
    c.rect(24, 10, 39, 12, (124, 72, 40))  # belt
    c.rect(30, 10, 33, 12, (244, 210, 74))  # buckle
    # Warning sparks flanking the spindle
    for sx, sy in ((13, 26), (50, 26)):
        c.line(sx, sy - 4, sx, sy + 1, (255, 62, 54), 1.8)
        c.circle(sx, sy + 4, 1.1, (255, 62, 54))
    # Wooden park bench across bottom half (y=39..54)
    c.rect(10, 48, 13, 58, (54, 58, 66))   # left iron leg
    c.rect(50, 48, 53, 58, (54, 58, 66))   # right iron leg
    c.rect(8, 42, 55, 45, (168, 108, 54))  # top wood slat
    c.rect(8, 46, 55, 49, (144, 88, 42))   # bottom wood slat
    c.rect(8, 42, 55, 42, (198, 138, 76))  # highlight
    # Cactus pads & bristling needles covering the bench seat!
    cactus_xs = (12, 18, 24, 39, 45, 51)
    for cx in cactus_xs:
        c.ellipse(cx, 40, 3.2, 4.2, (52, 148, 68))
        c.ellipse(cx - 0.8, 39, 1.4, 2.5, (86, 188, 92))
        # Sharp bright needles sticking up
        c.line(cx, 35, cx, 31, (252, 248, 198), 1.0)
        c.line(cx - 2, 36, cx - 4, 33, (252, 248, 198), 1.0)
        c.line(cx + 2, 36, cx + 4, 33, (252, 248, 198), 1.0)
    # Safe tiny sparse pocket arrow in middle-bottom (x=31.5)
    c.circle(31.5, 44, 2.0, (108, 236, 134))
    c.finish((64, 34, 24), (86, 184, 92))
    c.save("bench")


# 4. Shoe: blueprint cobbler mat, bare foot outline on left, red-and-white sneaker on right
def shoe():
    c = Canvas((30, 56, 82))
    # Subtle blueprint grid
    for y in range(N):
        for x in range(N):
            if x % 8 == 0 or y % 8 == 0:
                c.px[y][x] = (40, 72, 102)
    # Left: bare foot silhouette (heel, arch, ball, 5 distinct toes)
    skin = (242, 192, 158)
    skin_hi = (252, 214, 186)
    c.ellipse(17, 45, 5.0, 6.2, skin)   # heel
    c.ellipse(18, 34, 4.2, 7.0, skin)   # arch
    c.ellipse(16, 25, 6.0, 6.2, skin)   # ball of foot
    c.ellipse(15, 24, 3.0, 3.5, skin_hi)
    # 5 toes across top of left foot
    toes = [(11.5, 16.5, 2.1), (14.8, 15.2, 1.6), (17.6, 16.0, 1.5), (20.2, 17.5, 1.4), (22.3, 19.6, 1.3)]
    for tx, ty, tr in toes:
        c.circle(tx, ty, tr, skin)
        c.set(tx - 0.5, ty - 0.5, skin_hi)
    # Right: classic red-and-white sneaker (side/top profile)
    c.ellipse(46, 44, 7.0, 5.0, (244, 246, 250))  # sole base
    c.poly([(39, 44), (40, 22), (52, 22), (54, 44)], (220, 56, 58))
    c.ellipse(46, 22, 6.0, 5.5, (244, 246, 250))  # white rubber toe cap
    c.rect(39, 44, 54, 47, (244, 246, 250))       # white foxing sole
    c.rect(39, 45, 54, 45, (38, 44, 58))          # sole stripe
    # White criss-cross laces
    for ly in (27, 31, 35, 39):
        c.line(43, ly, 49, ly + 2, (250, 252, 255), 1.2)
        c.line(49, ly, 43, ly + 2, (250, 252, 255), 1.2)
    # Dashed yellow measuring line at top & bottom
    for mx in range(22, 42, 4):
        c.rect(mx, 10, mx + 1, 11, (244, 204, 72))
        c.rect(mx, 53, mx + 1, 54, (244, 204, 72))
    c.finish((16, 28, 44), (244, 204, 72))
    c.save("shoe")


# 5. Laundry: front-load washing machine drum swirling with colorful clothes & soap bubbles
def laundry():
    c = Canvas((224, 236, 246))
    # Front-load washer bezel & soapy swirling drum
    def drum(x, y, r, a):
        if r > 24.5:
            c.px[y][x] = (232, 240, 248) if y < 32 else (196, 210, 224)
            if 24.5 < r <= 26.2:
                c.px[y][x] = (128, 148, 168)
        else:
            # Swirling soapy water
            swirl = math.sin(a * 3.0 + r * 0.25)
            c.px[y][x] = (64, 172, 232) if swirl > 0 else (92, 196, 244)
    c.each(drum)
    # Tumbling colorful clothes patches around the drum (outside spindle r=11..23)
    clothes = [
        (16, 22, 5.2, 4.0, (232, 90, 90)),    # red shirt
        (46, 20, 5.0, 4.2, (245, 209, 66)),   # yellow tee
        (48, 42, 5.2, 4.0, (92, 214, 141)),   # green sock/shirt
        (17, 44, 5.2, 4.2, (212, 116, 232)),  # purple sweater
        (31.5, 49, 5.5, 3.8, (242, 139, 61)), # orange towel
        (31.5, 14, 5.0, 3.5, (76, 166, 255)), # blue jeans
    ]
    for cx, cy, rx, ry, col in clothes:
        c.ellipse(cx, cy, rx, ry, col)
    # Frothy white soap bubbles & sparkles
    bubbles = [
        (14, 32, 3.2), (18, 28, 2.0), (49, 31, 3.2), (45, 36, 2.2),
        (25, 16, 2.4), (38, 16, 2.2), (24, 48, 2.4), (39, 48, 2.2),
        (19, 38, 1.8), (44, 25, 1.8),
    ]
    for bx, by, br in bubbles:
        c.circle(bx, by, br, (238, 248, 255))
        c.set(bx - 1, by - 1, (255, 255, 255))
    # Top washer control dial + indicator LEDs
    c.circle(31.5, 5.2, 2.2, (86, 102, 122))
    c.set(31.5, 4.5, (248, 252, 255))
    c.circle(24, 6.2, 1.2, (56, 229, 120))
    c.circle(39, 6.2, 1.2, (242, 193, 78))
    c.finish((24, 52, 78), (186, 208, 226))
    c.save("laundry")


# 6. Mechanic: lifted car undercarriage, chunky tires, chrome wrench & comical banana tailpipe
def mechanic():
    c = Canvas((54, 60, 70))
    # Garage floor tiles + yellow-black hazard strip at very top
    for y in range(N):
        for x in range(N):
            if y < 10:
                c.px[y][x] = (236, 182, 42) if ((x + y) // 4) % 2 == 0 else (34, 36, 44)
    # Red car chassis frame top & bottom
    c.rect(14, 11, 49, 18, (217, 56, 56))
    c.rect(16, 12, 47, 14, (240, 88, 82))
    # Glowing headlights on front bumper
    c.rect(16, 14, 21, 17, (255, 234, 112))
    c.rect(42, 14, 47, 17, (255, 234, 112))
    # Left & right rubber tires
    for tx in (7, 48):
        c.rect(tx, 18, tx + 8, 44, (26, 28, 34))
        for ty in range(20, 44, 4):
            c.rect(tx + 1, ty, tx + 7, ty + 1, (44, 48, 58))
    # Steel axles connecting tires
    c.rect(15, 21, 48, 23, (124, 134, 148))
    c.rect(15, 41, 48, 43, (124, 134, 148))
    # Chrome mechanic wrench across bottom-left
    c.line(16, 53, 33, 46, (198, 210, 224), 3.6)
    c.line(16, 52, 32, 45, (238, 244, 252), 1.2)
    c.circle(15, 53, 4.0, (206, 218, 232))
    c.circle(13.5, 54, 1.8, (54, 60, 70))  # open jaw
    # Chrome tailpipe + comical bright yellow banana gag on bottom-right!
    c.rect(36, 47, 45, 52, (162, 174, 188))
    c.rect(36, 48, 45, 49, (224, 232, 242))
    # Curved banana sticking out of tailpipe
    c.line(44, 49, 51, 47, (248, 218, 52), 3.0)
    c.line(51, 47, 54, 43, (248, 218, 52), 2.2)
    c.set(54, 42, (92, 62, 32))  # banana tip
    c.finish((22, 24, 30), (236, 178, 44))
    c.save("mechanic")


# 7. Candle Race: glowing twilight, row of colorful burning candles + dynamite stick, checkered strip
def candle_race():
    c = Canvas((28, 20, 46))
    # Warm candlelight aura in upper half
    def glow(x, y, r, a):
        d = math.hypot(x - C, y - 16)
        if d < 22:
            f = 1.0 - d / 22.0
            c.px[y][x] = (
                int(28 + 92 * f),
                int(20 + 54 * f),
                int(46 + 18 * f),
            )
    c.each(glow)
    # 5 racing candles (flanking spindle + one short one at bottom-center)
    candles = [
        # (cx, top_y, bot_y, col, hi_col, is_dynamite)
        (11, 22, 52, (217, 72, 72), (242, 118, 112), False),   # crimson
        (20, 27, 52, (238, 224, 182), (255, 246, 216), False), # cream
        (31.5, 44, 54, (232, 164, 53), (252, 204, 96), False), # amber (short front)
        (43, 25, 52, (74, 127, 212), (118, 172, 244), False),  # cobalt
        (52, 21, 52, (216, 48, 42), (244, 96, 84), True),      # dynamite trap!
    ]
    for cx, ty, by, col, hi, dyn in candles:
        c.rect(cx - 3, ty, cx + 3, by, col)
        c.rect(cx - 2, ty, cx - 1, by, hi)
        if dyn:
            # Black dynamite bands + sparking fuse
            c.rect(cx - 3, ty + 6, cx + 3, ty + 8, (28, 28, 36))
            c.rect(cx - 3, ty + 16, cx + 3, ty + 18, (28, 28, 36))
            c.line(cx, ty, cx + 2, ty - 5, (210, 198, 168), 1.0)
            c.circle(cx + 2, ty - 6, 2.2, (255, 236, 92))
            c.set(cx + 4, ty - 8, (255, 118, 48))
            c.set(cx, ty - 8, (255, 255, 220))
        else:
            # Wax drip
            c.rect(cx + 2, ty + 1, cx + 3, ty + 6, hi)
            # Wick + bright flame
            c.line(cx, ty, cx, ty - 2, (40, 34, 42), 1.0)
            c.ellipse(cx, ty - 5.5, 2.4, 3.8, (255, 138, 38))
            c.ellipse(cx, ty - 5.0, 1.5, 2.5, (255, 232, 92))
            c.set(cx, ty - 4.5, (255, 255, 236))
    # Checkered finish-line ribbon along bottom
    for x in range(12, 52, 4):
        c.rect(x, 53, x + 3, 55, (246, 246, 248) if (x // 4) % 2 == 0 else (24, 24, 32))
        c.rect(x, 56, x + 3, 58, (24, 24, 32) if (x // 4) % 2 == 0 else (246, 246, 248))
    c.finish((18, 12, 28), (248, 196, 74))
    c.save("candle-race")


# 8. Zipper: teal windbreaker jacket split open at top, interlocking gold zipper teeth & slider pull
def zipper():
    c = Canvas((26, 127, 145))
    # Fabric shading + red/gold sporty stripes on left & right panels
    for y in range(N):
        for x in range(N):
            if 10 <= x <= 14 or 49 <= x <= 53:
                c.px[y][x] = (232, 90, 71)
            elif x == 15 or x == 48:
                c.px[y][x] = (242, 193, 78)
            elif (x + y) % 6 == 0:
                c.px[y][x] = (21, 108, 124)
    # Unzipped V-opening at top showing dark undershirt
    c.poly([(18, 2), (45, 2), (35, 24), (28, 24)], (34, 38, 48))
    # Gold zipper teeth lining the V-opening at top
    for i in range(9):
        t = i / 8.0
        lx = 19 + t * 9
        rx = 44 - t * 9
        ty = 5 + t * 18
        c.rect(lx, ty, lx + 2, ty + 1, (244, 204, 92))
        c.rect(rx - 2, ty, rx, ty + 1, (244, 204, 92))
    # Dark zipper tape down the bottom center
    c.rect(27, 40, 36, 62, (19, 86, 98))
    # Interlocking gold zipper teeth below the spindle hole
    for y in range(42, 61, 2):
        if (y // 2) % 2 == 0:
            c.rect(28, y, 32, y + 1, (244, 204, 92))
            c.rect(33, y, 34, y + 1, (198, 152, 48))
        else:
            c.rect(31, y, 35, y + 1, (244, 204, 92))
            c.rect(29, y, 30, y + 1, (198, 152, 48))
    # Chunky gold zipper slider & pull-tab right below the spindle
    c.rect(28, 41, 35, 46, (216, 170, 56))
    c.rect(29, 42, 34, 45, (252, 222, 118))
    c.poly([(29, 46), (34, 46), (36, 54), (27, 54)], (244, 204, 92))
    c.rect(30, 49, 33, 52, (34, 38, 48))  # hole in pull-tab
    c.finish((14, 56, 66), (238, 196, 82))
    c.save("zipper")


# 9. Elephant: skydiving gray elephant with big flapping ears over a colorful 3D city skyline
def elephant():
    c = Canvas((88, 166, 238))
    # Lighter horizon band
    c.rect(0, 30, 63, 46, (132, 196, 248))
    # Fluffy white clouds on left & right
    for cx, cy in ((13, 28), (51, 26)):
        c.circle(cx - 3, cy, 3.5, (242, 248, 255))
        c.circle(cx + 3, cy, 3.2, (242, 248, 255))
        c.circle(cx, cy - 2, 4.0, (255, 255, 255))
    # Colorful city skyline across bottom (y=41..63)
    bldgs = [
        (6, 44, 15, (78, 122, 168)),
        (16, 41, 25, (184, 93, 67)),
        (26, 46, 36, (62, 142, 139)),
        (37, 42, 46, (194, 147, 70)),
        (47, 45, 57, (118, 92, 150)),
    ]
    for x0, top_y, x1, col in bldgs:
        c.rect(x0, top_y, x1, 63, col)
        for wy in range(top_y + 2, 58, 4):
            for wx in range(x0 + 2, x1 - 1, 3):
                c.set(wx, wy, (252, 236, 136))
    # Plump skydiving elephant at top (above spindle hole, y=7..23)
    gray = (146, 158, 176)
    gray_hi = (178, 190, 206)
    pink = (232, 162, 178)
    # Giant flapping ears left & right
    c.ellipse(19, 15, 7.2, 5.5, gray)
    c.ellipse(19, 15, 4.5, 3.2, pink)
    c.ellipse(44, 15, 7.2, 5.5, gray)
    c.ellipse(44, 15, 4.5, 3.2, pink)
    # Elephant head & body dome
    c.ellipse(31.5, 14, 7.5, 6.2, gray)
    c.ellipse(30.5, 12, 4.2, 3.0, gray_hi)
    # White tusks & curved trunk
    c.line(27, 18, 25, 21, (248, 250, 255), 1.6)
    c.line(36, 18, 38, 21, (248, 250, 255), 1.6)
    c.line(31.5, 17, 31.5, 21, gray, 2.8)
    c.line(31.5, 21, 34, 22, gray_hi, 2.0)
    # Eyes
    c.circle(28.5, 14, 1.1, (22, 26, 36))
    c.circle(34.5, 14, 1.1, (22, 26, 36))
    c.set(28.2, 13.7, (255, 255, 255))
    c.set(34.2, 13.7, (255, 255, 255))
    # Wind speed lines
    for wx, wy in ((12, 11), (51, 11), (10, 36), (53, 36)):
        c.line(wx, wy, wx, wy + 5, (232, 246, 255), 1.0)
    c.finish((24, 48, 82), (208, 232, 250))
    c.save("elephant")


# 10. Roid Rage: flexing giant fist smashing through brick & diamond wall, ECG pulse at top
def roid_rage():
    c = Canvas((46, 20, 30))
    # Dramatic radial speed lines
    def bg(x, y, r, a):
        if int((a + math.pi) * 8) % 2 == 0 and r > 14:
            c.px[y][x] = (68, 26, 38)
    c.each(bg)
    # Glowing ECG heartbeat pulse line across top (y=9..18)
    ecg = [(12, 14), (20, 14), (24, 9), (28, 19), (33, 7), (37, 17), (41, 14), (51, 14)]
    for i in range(len(ecg) - 1):
        c.line(ecg[i][0], ecg[i][1], ecg[i + 1][0], ecg[i + 1][1], (92, 248, 148), 1.4)
    # Cracked brick + diamond wall on right side (x=40..58, y=22..56)
    c.rect(42, 22, 57, 56, (184, 67, 51))
    for wy in range(24, 56, 6):
        c.line(42, wy, 57, wy, (112, 38, 28), 1.0)
    # Glowing cyan diamond inner layer on left edge of wall
    c.poly([(41, 22), (46, 26), (43, 36), (47, 44), (42, 54), (39, 44), (40, 32)], (98, 242, 255))
    c.poly([(42, 26), (45, 29), (42, 35)], (210, 252, 255))
    # Massive flexing muscular arm & fist on left (x=8..26, y=24..54)
    skin = (232, 166, 126)
    skin_sh = (192, 124, 88)
    c.ellipse(15, 42, 7.5, 6.5, skin)       # giant bicep
    c.ellipse(14, 40, 4.0, 3.2, (248, 196, 158))
    c.ellipse(21, 30, 5.5, 5.2, skin)       # fist
    c.rect(17, 34, 24, 37, (226, 48, 52))   # red wristband
    c.line(18, 28, 24, 28, skin_sh, 1.0)    # knuckles
    c.line(18, 31, 24, 31, skin_sh, 1.0)
    # Comic starburst impact + flying debris chunks at bottom-center
    c.poly([(29, 44), (33, 48), (39, 45), (36, 51), (41, 55), (34, 54), (31, 59), (29, 53), (24, 54), (28, 49)], (255, 224, 68))
    for dx, dy, col in ((36, 25, (184, 67, 51)), (35, 38, (98, 242, 255)), (48, 19, (98, 242, 255)), (28, 22, (255, 224, 68))):
        c.rect(dx, dy, dx + 2, dy + 2, col)
    c.finish((30, 10, 16), (98, 242, 255))
    c.save("roid-rage")


# 11. Kite: bright azure sky, green hill, 4-color diamond kite & fluttering tail bows
def kite():
    c = Canvas((74, 156, 236))
    # Sky gradient + rolling green hill at bottom
    for y in range(N):
        for x in range(N):
            hill = 49 + 3.0 * math.sin(x * 0.12)
            if y >= hill:
                c.px[y][x] = (68, 158, 72) if y > hill + 2 else (106, 198, 96)
            elif y > 32:
                c.px[y][x] = (122, 192, 246)
    # Soft white clouds
    for cx, cy in ((48, 15), (14, 36)):
        c.circle(cx - 3, cy, 3.0, (242, 248, 255))
        c.circle(cx + 3, cy, 2.8, (242, 248, 255))
        c.circle(cx, cy - 1.5, 3.4, (255, 255, 255))
    # Iconic 4-quadrant diamond kite at upper-left/top (cx=23, cy=16)
    kx, ky = 23, 16
    top = (kx, ky - 11)
    right = (kx + 10, ky)
    bot = (kx, ky + 12)
    left = (kx - 10, ky)
    center = (kx, ky)
    c.poly([top, right, center], (248, 206, 54))   # yellow
    c.poly([top, center, left], (230, 74, 62))     # crimson
    c.poly([center, right, bot], (58, 142, 234))   # cobalt
    c.poly([left, center, bot], (64, 198, 114))    # emerald
    # Wooden cross-spars
    c.line(top[0], top[1], bot[0], bot[1], (246, 242, 224), 1.0)
    c.line(left[0], left[1], right[0], right[1], (246, 242, 224), 1.0)
    # Flowing white kite tail curving around right side down toward the hill
    tail_pts = []
    for i in range(28):
        t = i / 27.0
        tx = 26 + t * 22 + math.sin(t * 5.2) * 4.5
        ty = 26 + t * 26
        tail_pts.append((tx, ty))
    for i in range(len(tail_pts) - 1):
        c.line(tail_pts[i][0], tail_pts[i][1], tail_pts[i + 1][0], tail_pts[i + 1][1], (248, 250, 255), 1.2)
    # Colorful fabric bows along the tail
    bow_cols = [(230, 74, 62), (248, 206, 54), (212, 116, 232), (64, 198, 114)]
    for idx, pi in enumerate((7, 13, 19, 24)):
        bx, by = tail_pts[pi]
        col = bow_cols[idx]
        c.poly([(bx - 3, by - 2), (bx, by), (bx - 3, by + 2)], col)
        c.poly([(bx + 3, by - 2), (bx, by), (bx + 3, by + 2)], col)
    c.finish((24, 58, 106), (248, 210, 74))
    c.save("kite")


# 12. Coaster: warm mahogany tabletop, sliding cork coasters catching colorful iced drinks
def coaster():
    c = Canvas((138, 82, 46))
    # Polished wood-grain bands
    for y in range(N):
        for x in range(N):
            if (y // 5) % 2 == 0:
                c.px[y][x] = (126, 74, 40)
            if y % 10 == 0:
                c.px[y][x] = (104, 58, 30)
    # Water-ring stain on table at top-right (the hazard!)
    def ring(x, y, r, a):
        d = math.hypot(x - 45, y - 16)
        if 4.8 <= d <= 6.2:
            c.px[y][x] = (92, 54, 34)
    c.each(ring)

    def draw_cork(cx, cy, rad):
        c.circle(cx, cy, rad, (172, 126, 72))
        c.circle(cx, cy, rad - 1.0, (212, 168, 108))
        for dx, dy in ((-3, -2), (2, -3), (-1, 3), (3, 1), (-4, 1)):
            c.set(cx + dx, cy + dy, (164, 118, 66))

    # Left coaster with tall icy cyan drink + red straw
    draw_cork(16, 40, 8.2)
    c.rect(12, 23, 20, 39, (220, 238, 248))
    c.rect(13, 27, 19, 38, (69, 196, 232))
    c.rect(14, 28, 16, 30, (236, 248, 255))  # ice cube
    c.line(18, 27, 22, 17, (232, 62, 62), 1.5)  # straw
    # Right coaster sliding in with motion streaks + berry-pink drink
    for sy in (41, 44, 47):
        c.line(31, sy, 38, sy, (246, 232, 196), 1.0)
    draw_cork(46, 44, 8.2)
    c.rect(42, 28, 50, 43, (236, 224, 232))
    c.rect(43, 32, 49, 42, (217, 72, 104))
    c.circle(49, 30, 2.2, (244, 212, 68))  # lemon garnish
    # Top-center amber drink on a cork coaster
    draw_cork(31.5, 15, 6.5)
    c.circle(31.5, 14, 4.2, (232, 155, 56))
    c.circle(30.5, 13, 1.8, (252, 212, 118))
    c.finish((46, 26, 14), (216, 174, 116))
    c.save("coaster")


# 13. Rorschach: textured cream card paper, crisp bilaterally symmetrical butterfly/moth inkblot
def rorschach():
    c = Canvas((244, 239, 227))
    rnd = random.Random(13)
    # Subtle paper texture + vertical center fold crease
    for y in range(N):
        for x in range(N):
            if x in (31, 32):
                c.px[y][x] = (224, 218, 204)
            elif rnd.random() < 0.08:
                c.px[y][x] = (236, 230, 216)

    ink = (18, 19, 25)
    soft = (54, 58, 70)

    def sym_circle(x, y, rad, col=ink):
        c.circle(x, y, rad, col)
        c.circle(63.0 - x, y, rad, col)

    def sym_ellipse(x, y, rx, ry, col=ink):
        c.ellipse(x, y, rx, ry, col)
        c.ellipse(63.0 - x, y, rx, ry, col)

    def sym_line(x0, y0, x1, y1, col=ink, w=1.5):
        c.line(x0, y0, x1, y1, col, w)
        c.line(63.0 - x0, y0, 63.0 - x1, y1, col, w)

    # Soft outer ink bleed halo
    sym_ellipse(17, 21, 9.5, 7.5, soft)
    sym_ellipse(20, 43, 7.5, 8.0, soft)
    # Main symmetrical butterfly/moth upper wings
    sym_ellipse(17, 20, 8.5, 6.5, ink)
    sym_circle(11, 18, 4.2, ink)
    sym_circle(23, 15, 4.0, ink)
    sym_circle(15, 27, 4.2, ink)
    # Lower wings / sweeping tails
    sym_ellipse(20, 43, 6.5, 7.2, ink)
    sym_circle(15, 46, 3.8, ink)
    sym_circle(24, 51, 3.2, ink)
    # Symmetrical antennae at top
    sym_line(29, 18, 24, 8, ink, 1.8)
    sym_circle(23, 8, 1.6, ink)
    # Organic white negative-space eyelets inside wings
    sym_circle(16, 20, 2.0, (244, 239, 227))
    sym_circle(20, 42, 1.6, (244, 239, 227))
    # Crisp symmetrical ink splatters
    for sx, sy, sr in ((8, 25, 1.4), (10, 35, 1.5), (12, 11, 1.2), (17, 54, 1.3), (27, 56, 1.1)):
        sym_circle(sx, sy, sr, ink)
    c.finish((36, 38, 46), (24, 26, 34))
    c.save("rorschach")


ALL = {
    "kicking-the-ball": kicking_the_ball,
    "lineup": lineup,
    "bench": bench,
    "shoe": shoe,
    "laundry": laundry,
    "mechanic": mechanic,
    "candle-race": candle_race,
    "zipper": zipper,
    "elephant": elephant,
    "roid-rage": roid_rage,
    "kite": kite,
    "coaster": coaster,
    "rorschach": rorschach,
}

if __name__ == "__main__":
    for name, fn in ALL.items():
        fn()
