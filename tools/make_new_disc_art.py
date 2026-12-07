# Pure-Python 64x64 pixel-art disc label generator (zero external dependencies).
# Generates textures/disc.png for the 11 discs requested.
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


# 1. Spork: red/cream diner check, silver spoon (left) & fork (right), bowl of soup & steak
def spork():
    c = Canvas((244, 232, 210))
    # Subtle red gingham tablecloth border
    def check(x, y, r, a):
        if r > 22:
            tx, ty = (x // 6) % 2, (y // 6) % 2
            if tx and ty:
                c.px[y][x] = (206, 62, 62)
            elif tx or ty:
                c.px[y][x] = (232, 146, 138)
    c.each(check)
    # Left: Spoon (curved silver)
    c.ellipse(16, 20, 6, 8, (150, 162, 178))
    c.ellipse(16, 20, 5, 7, (212, 222, 234))
    c.ellipse(15, 18, 2, 3, (244, 248, 255))
    c.line(16, 28, 16, 50, (186, 198, 214), 3.0)
    c.line(15, 28, 15, 49, (226, 234, 244), 1.0)
    # Tomato soup splash near bottom-left
    c.circle(16, 52, 6, (218, 72, 42))
    c.circle(15, 51, 3, (242, 118, 74))
    # Right: Fork (tines + handle)
    for tx in (43, 46, 49, 52):
        c.line(tx, 12, tx, 24, (206, 216, 228), 1.5)
        c.set(tx, 12, (245, 250, 255))
    c.rect(43, 23, 52, 27, (190, 202, 216))
    c.line(47.5, 27, 47.5, 50, (186, 198, 214), 3.0)
    c.line(46.5, 27, 46.5, 49, (226, 234, 244), 1.0)
    # Steak/meatball near bottom-right
    c.ellipse(47, 52, 6, 4, (148, 74, 48))
    c.ellipse(46, 51, 3, 2, (184, 102, 68))
    c.finish((76, 24, 26), (228, 186, 110))
    c.save("spork")


# 2. Puck Defense: porcelain urinal view, pink urinal puck, golden stream & splashes
def puck_defense():
    c = Canvas((214, 228, 240))
    # Porcelain shading & drain grate at bottom
    def bowl(x, y, r, a):
        if r > 26:
            c.px[y][x] = (176, 196, 214)
        elif y < 18:
            c.px[y][x] = (232, 242, 250)
    c.each(bowl)
    # Drain holes at bottom
    c.circle(31.5, 50, 8, (148, 168, 188))
    for dx in (-4, 0, 4):
        for dy in (-3, 1, 5):
            c.circle(31.5 + dx, 49 + dy, 1.1, (72, 90, 110))
    # Pink urinal puck
    c.ellipse(31.5, 45, 9, 5, (214, 72, 136))
    c.ellipse(31.5, 44, 8, 4, (246, 122, 178))
    c.ellipse(29, 43, 3, 1.5, (255, 186, 218))
    # Golden stream from top arcing into the puck
    for i in range(36):
        t = i / 35.0
        sx = 31.5 + math.sin(t * 2.5) * 3.5
        sy = 4 + t * 39
        col = (255, 232, 86) if i % 2 == 0 else (240, 198, 44)
        c.circle(sx, sy, 1.8 - t * 0.4, col)
    # Splash droplets
    for sx, sy in ((21, 41), (42, 41), (18, 46), (45, 46), (25, 38), (38, 38)):
        c.circle(sx, sy, 1.4, (255, 238, 120))
    c.finish((26, 44, 68), (126, 168, 206))
    c.save("puck-defense")


# 3. Octocentre: switchboard teal, coral octopus reaching 8 ear/phone jacks
def octocentre():
    c = Canvas((18, 46, 62))
    # Concentric switchboard rings
    def bg(x, y, r, a):
        if 20 < r < 22 or 27 < r < 28.5:
            c.px[y][x] = (28, 72, 92)
    c.each(bg)
    # 8 tentacle arms radiating around the hub to 8 glowing jacks
    for i in range(8):
        ang = i * (2 * math.pi / 8) + 0.2
        for s in range(9, 24):
            wobble = math.sin(s * 0.45 + i) * 0.14
            tx = C + math.cos(ang + wobble) * s
            ty = C + math.sin(ang + wobble) * s
            c.circle(tx, ty, 2.0 if s < 17 else 1.5, (236, 98, 92))
            c.set(tx - 0.5, ty - 0.5, (255, 146, 130))
        # Glowing phone jack at rim
        jx = C + math.cos(ang) * 25
        jy = C + math.sin(ang) * 25
        jcol = (98, 242, 156) if i % 3 == 0 else ((255, 214, 72) if i % 2 == 0 else (255, 92, 108))
        c.circle(jx, jy, 3.0, (12, 24, 34))
        c.circle(jx, jy, 2.0, jcol)
    # Octopus dome above the hub
    c.ellipse(31.5, 16, 8, 6, (236, 98, 92))
    c.ellipse(29, 14, 3, 2, (255, 152, 138))
    c.circle(28.5, 17, 1.3, (255, 255, 255))
    c.circle(34.5, 17, 1.3, (255, 255, 255))
    c.set(28.5, 17, (20, 24, 34))
    c.set(34.5, 17, (20, 24, 34))
    c.finish((10, 22, 32), (72, 186, 198))
    c.save("octocentre")


# 4. Neighbor Sucks: snowy yard vs gray driveway, angry house window, flying snowballs
def neighbor_sucks():
    c = Canvas((220, 236, 250))
    # Night-blue sky at top, gray driveway on right half
    c.rect(0, 0, 63, 22, (38, 56, 92))
    c.rect(34, 22, 63, 63, (112, 122, 136))
    c.rect(33, 22, 34, 63, (164, 178, 194))
    # Neighbor's house on top-right with angry glaring yellow window
    c.poly([(36, 20), (50, 8), (62, 20)], (142, 58, 52))
    c.rect(39, 20, 58, 34, (194, 180, 156))
    c.rect(43, 23, 51, 29, (255, 210, 64))  # glowing window
    c.line(43, 23, 47, 25, (40, 24, 20), 1.2)  # angry brow!
    c.line(51, 23, 47, 25, (40, 24, 20), 1.2)
    # Snow piles on left + thrown snowballs arcing onto driveway
    c.ellipse(14, 48, 10, 6, (242, 248, 255))
    c.ellipse(12, 46, 6, 3, (255, 255, 255))
    for bx, by, br in ((20, 34, 2.5), (27, 26, 2.5), (36, 24, 2.5), (46, 44, 4.0), (52, 50, 3.5)):
        c.circle(bx, by, br, (244, 250, 255))
        c.set(bx - 1, by - 1, (255, 255, 255))
    c.finish((22, 34, 58), (186, 212, 238))
    c.save("neighbor-sucks")


# 5. Lobes: stretched noodle earlobes & ruler ticks on warm pastel backdrop
def lobes():
    c = Canvas((68, 44, 78))
    # Two stylized stretched earlobes on left and right
    for side in (-1, 1):
        cx = C + side * 16
        # Upper ear
        c.ellipse(cx, 18, 7, 9, (236, 174, 146))
        c.ellipse(cx - side * 1, 18, 4, 6, (206, 136, 110))
        # Stretched floppy lobe hanging down!
        for y in range(24, 52):
            wobble = math.sin(y * 0.35) * 1.4 * side
            rad = 4.2 - (y - 24) * 0.05
            c.circle(cx + wobble, y, rad, (242, 182, 154))
            c.circle(cx + wobble - 1, y, max(1.0, rad - 1.5), (252, 204, 178))
        # Gold earring stud
        c.circle(cx, 25, 2.0, (255, 214, 72))
    # Vertical ruler ticks down the sides
    for y in range(14, 54, 4):
        c.rect(4, y, 8 if y % 8 == 2 else 6, y + 1, (255, 224, 102))
        c.rect(55 if y % 8 == 2 else 57, y, 59, y + 1, (255, 224, 102))
    c.finish((32, 18, 38), (240, 168, 192))
    c.save("lobes")


# 6. Kangamilk Delivery: starry moon, kangaroo silhouette, milk crate with bottles
def kangamilk_delivery():
    c = Canvas((18, 22, 46))
    rnd = random.Random(42)
    for _ in range(45):
        c.set(rnd.randint(4, 59), rnd.randint(4, 42), rnd.choice([(255, 255, 230), (180, 210, 255), (220, 220, 240)]))
    # Moon surface along bottom
    for x in range(N):
        hy = 44 + 3 * math.sin(x * 0.14)
        for y in range(int(hy), N):
            c.px[y][x] = (176, 182, 196) if y > hy + 2 else (210, 216, 228)
    c.ellipse(16, 52, 5, 2.5, (142, 148, 164))
    c.ellipse(46, 54, 6, 2.5, (142, 148, 164))
    # Kangaroo silhouette on left
    c.ellipse(18, 34, 6, 8, (182, 114, 58))   # body
    c.circle(21, 22, 4, (196, 126, 66))       # head
    c.line(19, 18, 17, 12, (196, 126, 66), 2) # ears
    c.line(22, 18, 22, 12, (196, 126, 66), 2)
    c.line(14, 38, 7, 43, (162, 98, 48), 2.5) # tail
    # Wooden milk crate on right with 2 white milk jugs
    c.rect(36, 32, 54, 45, (158, 104, 54))
    c.rect(38, 34, 52, 43, (112, 70, 34))
    for bx in (41, 49):
        c.rect(bx - 2, 24, bx + 2, 34, (244, 248, 255))
        c.rect(bx - 1, 21, bx + 1, 24, (74, 152, 240))  # blue milk cap
    c.rect(36, 36, 54, 38, (176, 122, 68))
    c.finish((10, 12, 26), (126, 180, 244))
    c.save("kangamilk-delivery")


# 7. Hang the painting: sage wallpaper, crooked gold frame, hammer & green level
def house_painting():
    c = Canvas((92, 126, 108))
    for x in range(0, N, 6):
        c.rect(x, 0, x + 1, 63, (82, 114, 98))
    # Tilted ornate gold picture frame across the top/bottom
    ang = math.radians(-11)
    ca, sa = math.cos(ang), math.sin(ang)
    def rot(x, y):
        return (31.5 + ca * x - sa * y, 24 + sa * x + ca * y)
    c.poly([rot(-17, -13), rot(17, -13), rot(17, 13), rot(-17, 13)], (216, 168, 54))
    c.poly([rot(-13, -9), rot(13, -9), rot(13, 9), rot(-13, 9)], (118, 182, 232))
    c.poly([rot(-13, 2), rot(-3, -5), rot(5, 3), rot(13, -3), rot(13, 9), rot(-13, 9)], (76, 152, 74))
    # Green spirit-level bar at the bottom
    c.rect(14, 48, 49, 55, (42, 52, 62))
    c.rect(16, 50, 47, 53, (74, 224, 128))
    c.circle(31.5, 51.5, 2.0, (226, 255, 236))
    c.finish((36, 54, 46), (226, 184, 82))
    c.save("house-painting")


# 8. Attic Path: hardwood floor, shoved red sofa, yellow lamp, attic ladder hatch
def house_furniture():
    c = Canvas((138, 94, 56))
    for y in range(0, N, 8):
        c.rect(0, y, 63, y, (106, 68, 38))
    # Glowing attic hatch / ladder at top-right
    c.rect(36, 8, 54, 24, (36, 44, 64))
    c.rect(38, 10, 52, 22, (252, 222, 112))
    for ry in (12, 16, 20):
        c.rect(40, ry, 50, ry + 1, (164, 110, 58))
    # Shoved red sofa at bottom-left (angled)
    c.rect(8, 38, 28, 52, (176, 52, 52))
    c.rect(10, 40, 26, 46, (212, 74, 70))
    c.rect(8, 38, 11, 52, (144, 38, 38))
    c.rect(25, 38, 28, 52, (144, 38, 38))
    # Tipped lamp on top-left
    c.line(12, 22, 20, 14, (206, 194, 164), 2.0)
    c.poly([(16, 8), (24, 11), (21, 18), (14, 14)], (248, 212, 92))
    c.finish((58, 36, 20), (216, 168, 98))
    c.save("house-furniture")


# 9. Get off my roof: sunset sky, pitched shingle roof, ladder to grass
def get_off_my_roof():
    c = Canvas((86, 152, 226))
    # Grass at bottom
    c.rect(0, 52, 63, 63, (68, 158, 72))
    c.rect(0, 52, 63, 53, (106, 198, 96))
    # Pitched roof on left
    c.poly([(0, 14), (36, 28), (36, 52), (0, 52)], (146, 78, 52))
    c.poly([(0, 14), (38, 28), (36, 31), (0, 17)], (188, 106, 72))
    # Tall ladder leaning from roof edge down to grass
    c.line(34, 24, 48, 54, (216, 176, 106), 1.8)
    c.line(42, 22, 56, 52, (216, 176, 106), 1.8)
    for i in range(6):
        t = (i + 0.5) / 6.0
        lx = 34 + t * 14
        ly = 24 + t * 30
        c.line(lx, ly, lx + 8, ly - 2, (242, 208, 138), 1.2)
    # Tiny climber on the ladder
    c.circle(44, 33, 2.5, (244, 204, 164))
    c.line(44, 36, 46, 42, (212, 64, 64), 2.0)
    c.finish((26, 44, 72), (236, 186, 114))
    c.save("get-off-my-roof")


# 10. Pool Noodle (gamer-souls): dramatic ember sky, grass, cyan pool noodle & Dad's glasses
def gamer_souls():
    c = Canvas((42, 24, 38))
    # Sunset/ember gradient + backyard grass
    for y in range(N):
        for x in range(N):
            if y > 44:
                c.px[y][x] = (46, 118, 54)
            elif y > 30:
                c.px[y][x] = (134, 52, 44)
    # Bright cyan pool noodle curving across the left/top
    for i in range(44):
        t = i / 43.0
        nx = 12 + t * 34
        ny = 38 - math.sin(t * math.pi) * 26
        c.circle(nx, ny, 3.2, (36, 186, 242))
        c.circle(nx - 0.8, ny - 0.8, 1.5, (146, 236, 255))
    # Dad's glasses + moustache silhouette on bottom-right
    c.rect(36, 36, 43, 41, (22, 24, 32))
    c.rect(47, 36, 54, 41, (22, 24, 32))
    c.rect(37, 37, 42, 40, (212, 234, 250))
    c.rect(48, 37, 53, 40, (212, 234, 250))
    c.line(43, 38, 47, 38, (22, 24, 32), 1.2)
    # Boss health bar glow at bottom
    c.rect(14, 52, 50, 55, (28, 14, 18))
    c.rect(15, 53, 42, 54, (224, 54, 54))
    c.finish((24, 12, 22), (72, 206, 248))
    c.save("gamer-souls")


# 11. Cheat: classroom wood desk, exam paper with red A+, watchful teacher eyes
def cheat():
    c = Canvas((148, 102, 58))
    # Chalkboard green top strip
    c.rect(0, 0, 63, 20, (34, 78, 52))
    # Red vision cone sweeping from teacher eyes at top
    c.poly([(31.5, 10), (12, 28), (51, 28)], (188, 54, 54))
    # Teacher eyes in chalkboard area
    c.ellipse(27, 10, 3, 2, (255, 255, 255))
    c.ellipse(36, 10, 3, 2, (255, 255, 255))
    c.circle(27, 10, 1.2, (20, 24, 32))
    c.circle(36, 10, 1.2, (20, 24, 32))
    # Exam paper on bottom-left
    c.poly([(10, 36), (26, 33), (29, 53), (13, 56)], (246, 244, 236))
    for ly in (40, 44, 48, 51):
        c.line(14, ly, 25, ly - 2, (140, 168, 212), 1.0)
    # Yellow pencil on bottom-right
    c.line(40, 52, 52, 38, (246, 198, 54), 2.5)
    c.set(53, 37, (238, 134, 134))  # eraser
    c.set(39, 53, (40, 38, 36))     # lead tip
    c.finish((56, 36, 20), (226, 198, 122))
    c.save("cheat")


ALL = {
    "spork": spork,
    "puck-defense": puck_defense,
    "octocentre": octocentre,
    "neighbor-sucks": neighbor_sucks,
    "lobes": lobes,
    "kangamilk-delivery": kangamilk_delivery,
    "house-painting": house_painting,
    "house-furniture": house_furniture,
    "get-off-my-roof": get_off_my_roof,
    "gamer-souls": gamer_souls,
    "cheat": cheat,
}

if __name__ == "__main__":
    for name, fn in ALL.items():
        fn()
