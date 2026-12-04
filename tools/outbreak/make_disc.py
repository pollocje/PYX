# Paints the OUTBREAK disc label (discs/outbreak/textures/disc.png), 64x64 pixel art.
#
#   python tools/outbreak/make_disc.py        (run build_map.py first: it writes preview_ground.png)
#
# The real streets around Bloor & Kipling at night, seen from above, with the infection spreading out
# from the intersection under the hub, and a hazard-stripe band round the rim.
import math
import os
import random

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "discs", "outbreak", "textures", "disc.png")
N = 64
C = (N - 1) / 2

# The preview is 2 px per metre, starting at x = z = -225 m, so Bloor & Kipling (0, 0) is pixel (450, 450).
SRC_CENTER, SRC_HALF = (450, 450), 170   # show about 85 m each way

# night palette
SKY = (14, 16, 20)
GRASS, GRASS_D = (30, 46, 34), (22, 34, 26)
ROAD, ROAD_L = (52, 56, 62), (70, 74, 80)
WALK = (86, 90, 92)
ROOF, ROOF_L = (40, 44, 54), (58, 62, 74)
LINE = (150, 136, 70)
BLOOD, BLOOD_D, BLOOD_L = (150, 20, 24), (92, 10, 16), (206, 40, 36)
HAZ_Y, HAZ_K = (226, 180, 40), (24, 22, 20)
LAMP = (255, 220, 140)

BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def classify(rgb):
    """Map a pixel of the daytime street painting to a kind of ground."""
    r, g, b = rgb
    if g > r + 12 and g > b + 8:
        return "grass"
    if r > 150 and g > 120 and b < 90:
        return "line"
    lum = (r + g + b) / 3
    if abs(r - g) < 14 and abs(g - b) < 14:
        if lum < 85:
            return "road"
        if lum < 150:
            return "walk"
        return "walk"
    if r > g and g > b:  # brown-ish: building slabs, dirt
        return "roof"
    return "roof" if lum < 110 else "walk"


def main():
    rnd = random.Random(7)
    src = Image.open(os.path.join(HERE, "preview_ground.png")).convert("RGB")
    sx, sz = SRC_CENTER
    crop = src.crop((sx - SRC_HALF, sz - SRC_HALF, sx + SRC_HALF, sz + SRC_HALF))
    # pick each label pixel's ground from the most common kind in its block of the painting
    kinds = [[None] * N for _ in range(N)]
    step = crop.size[0] / N
    px = crop.load()
    for y in range(N):
        for x in range(N):
            votes = {}
            for j in range(4):
                for i in range(4):
                    k = classify(px[int((x + (i + 0.5) / 4) * step), int((y + (j + 0.5) / 4) * step)])
                    votes[k] = votes.get(k, 0) + 1
            kinds[y][x] = max(votes, key=votes.get)

    img = Image.new("RGB", (N, N), SKY)
    out = img.load()
    for y in range(N):
        for x in range(N):
            k = kinds[y][x]
            d = BAYER[y % 4][x % 4]
            if k == "grass":
                c = GRASS
            elif k == "road":
                c = ROAD
            elif k == "line":
                c = LINE
            elif k == "walk":
                c = WALK
            else:
                # rooftops get a lit top-left edge so the blocks read
                up = kinds[y - 1][x] if y else k
                left = kinds[y][x - 1] if x else k
                c = ROOF_L if (up != "roof" or left != "roof") else ROOF
            out[x, y] = c

    # the infection: a ragged red stain spreading from ground zero, reaching furthest along the streets
    stain = [[0.0] * N for _ in range(N)]
    blobs = [(C + rnd.uniform(-16, 16), C + rnd.uniform(-16, 16), rnd.uniform(4, 9)) for _ in range(9)]
    for y in range(N):
        for x in range(N):
            r = math.hypot(x - C, y - C)
            v = max(0.0, 1 - r / 25)
            for bx, by, br in blobs:
                v = max(v, 0.85 * max(0.0, 1 - math.hypot(x - bx, y - by) / br))
            if kinds[y][x] == "road":
                v *= 1.35
            elif kinds[y][x] in ("roof",):
                v *= 0.8
            v += math.sin(x * 0.9 + y * 0.4) * 0.05 + math.sin(y * 1.3 - x * 0.7) * 0.05
            stain[y][x] = v
    for y in range(N):
        for x in range(N):
            v = stain[y][x]
            if v > 0.62:
                out[x, y] = BLOOD_L if v > 1.05 else BLOOD
            elif v > 0.5:
                out[x, y] = BLOOD_D
    # drips: a few streaks running down from the stain's edge
    for _ in range(6):
        x = rnd.randrange(14, 50)
        ys = [y for y in range(N) if stain[y][x] > 0.62]
        if ys:
            y0 = max(ys)
            for y in range(y0, min(N, y0 + rnd.randrange(3, 7))):
                out[x, y] = BLOOD

    # the horde: little red dots out on the streets, one survivor with a torch heading away
    placed = 0
    while placed < 14:
        x, y = rnd.randrange(6, N - 6), rnd.randrange(6, N - 6)
        r = math.hypot(x - C, y - C)
        if kinds[y][x] == "road" and 13 < r < 26:
            out[x, y] = BLOOD_L
            placed += 1
    # survivor: a white dot near the edge, with a warm cone of light pointing outwards
    sx_, sy_ = 47, 46
    for y in range(N):
        for x in range(N):
            dx, dy = x - sx_, y - sy_
            dist = math.hypot(dx, dy)
            if 0 < dist < 11:
                ang = math.degrees(math.atan2(dy, dx))
                if abs(ang - 200) < 16 * min(1, dist / 4) + 4 or abs(ang + 160) < 16 * min(1, dist / 4) + 4:
                    k = 0.75 - dist / 22
                    out[x, y] = tuple(min(255, int(c * (1 - k) + l * k)) for c, l in zip(out[x, y], LAMP))
    out[sx_, sy_] = (255, 255, 255)
    out[sx_ - 1, sy_] = (200, 200, 200)

    # rim: hazard stripes, with a thin dark line either side; outside the disc stays dark
    for y in range(N):
        for x in range(N):
            r = math.hypot(x - C, y - C)
            if r > 31.5:
                out[x, y] = SKY
            elif r > 27.5:
                ang = math.atan2(y - C, x - C)
                band = ((x + y) // 3) % 2
                out[x, y] = HAZ_Y if band else HAZ_K
            elif r > 26.5:
                out[x, y] = HAZ_K

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT)
    print("wrote", os.path.normpath(OUT))


if __name__ == "__main__":
    main()
