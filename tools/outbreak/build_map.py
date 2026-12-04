# Builds the "outbreak" disc's map from OpenStreetMap data around Bloor St W & Kipling Ave (Etobicoke).
#
#   python tools/outbreak/build_map.py
#
# Reads tools/outbreak/bloor_kipling.osm.json (Overpass "out geom" JSON, (c) OpenStreetMap contributors,
# ODbL) and writes into discs/outbreak/:
#   map.txt                 every building as boxes: outer walls with windows and doors, rooms inside,
#                           solid upper floors, plus the ground slab and a fence around the edge
#   textures/ground_C_R.png the street layout painted in chunks (roads, lines, sidewalks, lawns, lots)
#   textures/*.png          brick, siding, floors etc. for the walls
#
# The real street grid is turned ~17 degrees so it lines up with PYX's axis-aligned boxes. 1 unit = 1 m,
# +x is (roughly) east, +z (roughly) south, and (0, 0) is the Bloor/Kipling intersection.
import json, math, os, random, sys
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
DISC = os.path.join(HERE, "..", "..", "discs", "outbreak")
LAT0, LON0 = 43.6418, -79.5353
ROT = math.radians(17.3)
X0, X1, Z0, Z1 = -225, 111, -225, 111  # play area, 7x7 chunks of 48 m
CHUNK = 48           # metres per ground texture
PPM = 4              # ground pixels per metre
G = 0.5              # building grid, metres
STOREY = 3.0
FLOOR_Y = 0.1        # building floors sit a step above the ground

random.seed(7)


def project(g):
    x = (g["lon"] - LON0) * math.cos(math.radians(LAT0)) * 111320
    z = -(g["lat"] - LAT0) * 110540
    return (x * math.cos(ROT) - z * math.sin(ROT), x * math.sin(ROT) + z * math.cos(ROT))


def load():
    d = json.load(open(os.path.join(HERE, "bloor_kipling.osm.json"), encoding="utf-8"))
    ways = []
    for e in d["elements"]:
        if e["type"] == "way" and e.get("geometry"):
            ways.append((e.get("tags", {}), [project(g) for g in e["geometry"]]))
    return ways


# ---------------------------------------------------------------- ground painting
ROADS = {  # type: (width of one carriageway in m, two-way width, sidewalks?)
    "primary": (10, 16, True), "secondary": (8, 13, True), "tertiary": (7, 10, True),
    "tertiary_link": (5, 6, False), "secondary_link": (5, 6, False), "residential": (7, 7.5, True),
    "unclassified": (6, 6, True), "busway": (7, 7, False), "service": (3.5, 4, False),
}
C_GRASS, C_LAWN = (74, 104, 54), (82, 112, 58)
C_ASPHALT, C_CONCRETE, C_CURB = (62, 62, 66), (150, 148, 142), (120, 118, 112)
C_DIRT, C_LOT, C_PATH = (112, 96, 72), (84, 84, 88), (140, 128, 104)


def road_width(tags):
    w1, w2, side = ROADS[tags["highway"]]
    if "_width" in tags:
        return (tags["_width"], side)
    if "lanes" in tags:
        try:
            w = float(tags["lanes"].split(";")[0]) * 3.3
            return (w if tags.get("oneway") == "yes" else max(w, w2), side)
        except ValueError:
            pass
    return (w1 if tags.get("oneway") == "yes" else w2, side)


def offset(pts, d):
    """The polyline shifted sideways by d metres (to the right of travel)."""
    out = []
    for i, p in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz) or 1
        out.append((p[0] - dz / L * d, p[1] + dx / L * d))
    return out


def gap_to(polylines, x, z):
    """Distance from (x, z) to the nearest of some polylines."""
    best = 1e9
    for p2 in polylines:
        for c, d in zip(p2, p2[1:]):
            dx, dz = d[0] - c[0], d[1] - c[1]
            L2 = dx * dx + dz * dz or 1
            k = max(0, min(1, ((x - c[0]) * dx + (z - c[1]) * dz) / L2))
            best = min(best, math.hypot(c[0] + dx * k - x, c[1] + dz * k - z))
    return best


def paint_ground(ways, footprints):
    W, H = (X1 - X0) * PPM, (Z1 - Z0) * PPM
    im = Image.new("RGB", (W, H), C_GRASS)
    dr = ImageDraw.Draw(im)
    P = lambda p: ((p[0] - X0) * PPM, (p[1] - Z0) * PPM)

    def line(pts, w, c, d=None):
        d = d or dr
        q = [P(p) for p in pts]
        d.line(q, fill=c, width=max(1, int(w * PPM)), joint="curve")
        r = w * PPM / 2
        for x, y in (q[0], q[-1]):
            d.ellipse([x - r, y - r, x + r, y + r], fill=c)

    def along(pts, step):
        """Points every `step` metres along a polyline, with the direction there."""
        out, t = [], 0.0
        for a, b in zip(pts, pts[1:]):
            L = math.dist(a, b)
            if L == 0:
                continue
            ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            while t <= L:
                out.append(((a[0] + ux * t, a[1] + uz * t), (ux, uz)))
                t += step
            t -= L
        return out

    def dashed(pts, w, c, d, on=3.0, gap=6.0):
        for (x, z), (ux, uz) in along(pts, on + gap):
            line([(x, z), (x + ux * on, z + uz * on)], w, c, d)

    def length(pts):
        return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))

    # land use underneath everything
    for tags, pts in ways:
        if len(pts) < 3:
            continue
        lu, le, am = tags.get("landuse"), tags.get("leisure"), tags.get("amenity")
        c = None
        if lu in ("residential",) or le == "garden":
            c = C_LAWN
        elif le == "park" or lu == "grass":
            c = (66, 100, 50)
        elif lu in ("commercial", "retail", "religious") or am == "parking":
            c = C_LOT
        elif lu in ("brownfield", "construction"):
            c = C_DIRT
        if c:
            dr.polygon([P(p) for p in pts], fill=c)
    # paths and bike lanes first, so where OSM draws them alongside or across a road the road covers them
    for tags, pts in ways:
        h = tags.get("highway")
        if h in ("footway", "path", "steps", "pedestrian") and tags.get("footway") != "crossing":
            line(pts, 1.6, C_CONCRETE if tags.get("footway") == "sidewalk" else C_PATH)
        elif h == "cycleway":
            line(pts, 1.8, (120, 70, 60))
    # sidewalks and curbs, then the roads on top
    roads = [(t, p) for t, p in ways if t.get("highway") in ROADS and len(p) > 1]
    # A street mapped as two one-way halves: each half can only be as wide as the gap to the other
    # half, or their lanes overlap.
    for tags, pts in roads:
        if tags.get("oneway") != "yes" or not tags.get("name"):
            continue
        tags["_partners"] = [p2 for t2, p2 in roads
                             if p2 is not pts and t2.get("name") == tags["name"] and t2.get("oneway") == "yes"]
        gaps = [g for g in (gap_to(tags["_partners"], x, z) for (x, z), _ in along(pts, 4)) if 2 < g < 25]
        if gaps:
            gaps.sort()
            tags["_width"] = min(road_width(tags)[0], gaps[len(gaps) // 2])
    for tags, pts in roads:
        w, side = road_width(tags)
        if side:
            line(pts, w + 4.5, C_CONCRETE)
    for tags, pts in roads:
        w, side = road_width(tags)
        line(pts, w + 0.5, C_CURB)
    for tags, pts in roads:
        w, _ = road_width(tags)
        line(pts, w, C_ASPHALT)

    # markings go on their own layer, so they can be cleared out of intersections afterwards
    mk = Image.new("RGBA", im.size, (0, 0, 0, 0))
    md = ImageDraw.Draw(mk)
    WHITE, YELLOW = (215, 215, 205, 255), (220, 180, 40, 255)
    for tags, pts in roads:
        h = tags["highway"]
        if h in ("service", "busway") or h.endswith("_link") or length(pts) < 8:
            continue  # slip lanes and stubs: no paint
        w, _ = road_width(tags)
        if tags.get("oneway") == "yes":
            # where the two halves of a street merge, stop painting until they're properly apart
            parts = [pts]
            if tags.get("_partners"):
                parts, cur = [], []
                for (x, z), _ in along(pts, 1.0):
                    if gap_to(tags["_partners"], x, z) >= w * 0.9:
                        cur.append((x, z))
                    elif cur:
                        parts.append(cur)
                        cur = []
                parts = [c for c in parts + [cur] if len(c) > 3]
            lanes = max(1, round(w / 3.3))
            for part in parts:
                for k in range(1, lanes):
                    dashed(offset(part, -w / 2 + k * w / lanes), 0.25, WHITE, md)
                line(offset(part, -w / 2 + 0.4), 0.25, YELLOW, md)  # with the other half's: a double yellow
        else:
            line(offset(pts, -0.2), 0.2, YELLOW, md)
            line(offset(pts, 0.2), 0.2, YELLOW, md)

    # intersections: wherever two different streets meet, no lines in the middle
    major = [(t, p) for t, p in roads if t["highway"] not in ("service", "busway")]

    def hits(pa, pb):
        for a, b in zip(pa, pa[1:]):
            for c, d in zip(pb, pb[1:]):
                den = (b[0] - a[0]) * (d[1] - c[1]) - (b[1] - a[1]) * (d[0] - c[0])
                if abs(den) < 1e-9:
                    continue
                t = ((c[0] - a[0]) * (d[1] - c[1]) - (c[1] - a[1]) * (d[0] - c[0])) / den
                u = ((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])) / den
                if -0.01 <= t <= 1.01 and -0.01 <= u <= 1.01:
                    yield (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

    for n, (ta, pa) in enumerate(major):
        for tb, pb in major[n + 1:]:
            if ta.get("name") and ta.get("name") == tb.get("name"):
                continue
            r = max(road_width(ta)[0], road_width(tb)[0]) / 2 + 2.5
            for x, z in hits(pa, pb):
                cx, cz = P((x, z))
                md.ellipse([cx - r * PPM, cz - r * PPM, cx + r * PPM, cz + r * PPM], fill=(0, 0, 0, 0))
    im.paste(mk, (0, 0), mk)

    # zebra crosswalks where OSM has a footpath crossing a road
    for tags, pts in ways:
        if tags.get("highway") == "footway" and tags.get("footway") == "crossing":
            for (x, z), (ux, uz) in along(pts, 0.9):
                line([(x - uz * 1.4, z + ux * 1.4), (x + uz * 1.4, z - ux * 1.4)], 0.45, WHITE[:3])

    # building slabs (the floor boxes cover these, but they read well from a distance)
    for b in footprints:
        dr.polygon([P(p) for p in b["poly"]], fill=(96, 94, 90))
    # grit: a little per-pixel noise so big areas don't look flat
    px = im.load()
    rnd = random.Random(3)
    for y in range(H):
        for x in range(W):
            n = rnd.randint(-7, 7)
            r, g, b = px[x, y]
            px[x, y] = (max(0, min(255, r + n)), max(0, min(255, g + n)), max(0, min(255, b + n)))
    return im


# ---------------------------------------------------------------- buildings
def inside(x, z, poly):
    c = False
    for (x1, z1), (x2, z2) in zip(poly, poly[1:] + poly[:1]):
        if (z1 > z) != (z2 > z) and x < (x2 - x1) * (z - z1) / (z2 - z1) + x1:
            c = not c
    return c


def rects(cells):
    """Greedy merge of grid cells into rectangles: (i0, j0, i1, j1) inclusive."""
    left = set(cells)
    out = []
    for (i, j) in sorted(cells, key=lambda c: (c[1], c[0])):
        if (i, j) not in left:
            continue
        i1 = i
        while (i1 + 1, j) in left:
            i1 += 1
        j1 = j
        while all((k, j1 + 1) in left for k in range(i, i1 + 1)):
            j1 += 1
        for a in range(i, i1 + 1):
            for b in range(j, j1 + 1):
                left.discard((a, b))
        out.append((i, j, i1, j1))
    return out


STYLES = {  # building type: (wall colours, wall texture, floor texture, levels if untagged)
    "detached": ([0x9a4a3a, 0x7e5442, 0xbfae8a, 0xc9c8c0, 0x8c8c90, 0xa8763e], "brick", "wood", 2),
    "terrace": ([0x9a4a3a, 0x7e5442, 0xbfae8a], "brick", "wood", 2),
    "retail": ([0xb0a898, 0x9c9488, 0xc4b8a0], "concrete", "tile", 1),
    "office": ([0xa0a4a8, 0xb8b4aa], "concrete", "carpet", 2),
    "apartments": ([0xb4b0a6, 0x9e9a92], "concrete", "carpet", 4),
    "church": ([0x9a8e7c], "brick", "wood", 2),
}


class Out:
    def __init__(self):
        self.brushes, self.things = [], []

    def box(self, x0, y0, z0, x1, y1, z1, color, tex="-", solid=1):
        if x1 - x0 < 1e-3 or y1 - y0 < 1e-3 or z1 - z0 < 1e-3:
            return
        self.brushes.append(f"brush {x0:g} {y0:g} {z0:g} {x1 - x0:g} {y1 - y0:g} {z1 - z0:g} {color:06x} {tex} {solid}")

    def thing(self, kind, name, x, y, z, yaw=0, pitch=0):
        self.things.append(f"thing {kind} {name} {x:g} {y:g} {z:g} {yaw:g} {pitch:g}")


def footprints(ways):
    out = []
    for tags, pts in ways:
        if "building" not in tags or len(pts) < 4 or tags["building"] in ("roof", "construction"):
            continue
        poly = pts[:-1] if pts[0] == pts[-1] else pts
        cx = sum(p[0] for p in poly) / len(poly)
        cz = sum(p[1] for p in poly) / len(poly)
        if not (X0 + 4 < cx < X1 - 4 and Z0 + 4 < cz < Z1 - 4):
            continue
        out.append({"tags": tags, "poly": poly, "c": (cx, cz)})
    return out


def nearest_road(ways, x, z):
    best = (1e9, (0, 1))
    for tags, pts in ways:
        if tags.get("highway") not in ROADS or tags.get("highway") == "service":
            continue
        for a, b in zip(pts, pts[1:]):
            dx, dz = b[0] - a[0], b[1] - a[1]
            L2 = dx * dx + dz * dz or 1
            t = max(0, min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / L2))
            px, pz = a[0] + dx * t, a[1] + dz * t
            d = math.hypot(px - x, pz - z)
            if d < best[0]:
                best = (d, (px - x, pz - z))
    return best


def build(out, b, ways, index):
    tags = b["tags"]
    kind = tags["building"] if tags["building"] in STYLES else ("retail" if tags.get("shop") else "detached")
    colors, wall_tex, floor_tex, default_levels = STYLES[kind]
    color = random.choice(colors)
    try:
        levels = max(1, int(float(tags.get("building:levels", default_levels))))
    except ValueError:
        levels = default_levels
    top = FLOOR_Y + STOREY * levels

    xs = [p[0] for p in b["poly"]]
    zs = [p[1] for p in b["poly"]]
    i0, i1 = math.floor(min(xs) / G), math.ceil(max(xs) / G)
    j0, j1 = math.floor(min(zs) / G), math.ceil(max(zs) / G)
    cells = {(i, j) for i in range(i0, i1) for j in range(j0, j1) if inside((i + 0.5) * G, (j + 0.5) * G, b["poly"])}
    if len(cells) < 30:  # sheds and kiosks: too small to walk into
        for (a, c, d, e) in rects(cells):
            out.box(a * G, 0, c * G, (d + 1) * G, FLOOR_Y + STOREY, (e + 1) * G, color, wall_tex)
        return
    N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
    wall = {c for c in cells if any((c[0] + di, c[1] + dj) not in cells for di, dj in N4)}

    # doors: one on the side facing the nearest street, one at the back
    _, (rx, rz) = nearest_road(ways, *b["c"])
    front = (1, 0) if abs(rx) > abs(rz) and rx > 0 else (-1, 0) if abs(rx) > abs(rz) else (0, 1) if rz > 0 else (0, -1)
    door_w = 3 if kind in ("retail", "apartments", "office", "church") else 2
    doors = []
    for side in (front, (-front[0], -front[1])):
        facing = sorted(c for c in wall if (c[0] + side[0], c[1] + side[1]) not in cells
                        and (c[0] - side[0], c[1] - side[1]) in cells and (c[0] - side[0], c[1] - side[1]) not in wall)
        # the longest straight run of wall on that side, door in its middle
        runs, cur = [], []
        key = (lambda c: (c[1], c[0])) if side[0] == 0 else (lambda c: (c[0], c[1]))
        for c in sorted(facing, key=key):
            if cur and key(c)[0] == key(cur[-1])[0] and key(c)[1] == key(cur[-1])[1] + 1:
                cur.append(c)
            else:
                if cur:
                    runs.append(cur)
                cur = [c]
        if cur:
            runs.append(cur)
        runs = [r for r in runs if len(r) >= door_w + 2]
        if not runs:
            continue
        run = max(runs, key=len)
        k = len(run) // 2 - door_w // 2 if side == front else random.randint(1, len(run) - door_w - 1)
        gap = run[k:k + door_w]
        doors.append((gap, side))

    door_cells = {c for gap, _ in doors for c in gap}
    # windows: 2-cell openings along straight wall runs, every few metres, not next to doors
    window_cells = set()
    for c in sorted(wall):
        i, j = c
        straight_x = (i - 1, j) in wall and (i + 1, j) in wall and ((i, j - 1) not in cells or (i, j + 1) not in cells)
        straight_z = (i, j - 1) in wall and (i, j + 1) in wall and ((i - 1, j) not in cells or (i + 1, j) not in cells)
        along = i if straight_x else j if straight_z else None
        if along is None or along % 8 not in (3, 4):
            continue
        if any((i + a, j + e) in door_cells for a in (-2, -1, 0, 1, 2) for e in (-2, -1, 0, 1, 2)):
            continue
        window_cells.add(c)

    solid_wall = wall - door_cells - window_cells
    y_floor, y_ceil = FLOOR_Y, FLOOR_Y + STOREY
    for (a, c, d, e) in rects(solid_wall):
        out.box(a * G, 0, c * G, (d + 1) * G, y_ceil, (e + 1) * G, color, wall_tex)
    for (a, c, d, e) in rects(window_cells):
        out.box(a * G, 0, c * G, (d + 1) * G, y_floor + 0.9, (e + 1) * G, color, wall_tex)
        out.box(a * G, y_floor + 0.9, c * G, (d + 1) * G, y_floor + 2.1, (e + 1) * G, 0x6f8fa8, "glass")
        out.box(a * G, y_floor + 2.1, c * G, (d + 1) * G, y_ceil, (e + 1) * G, color, wall_tex)
    for n, (gap, side) in enumerate(doors):
        xs_ = [g[0] for g in gap]
        zs_ = [g[1] for g in gap]
        x0, x1 = min(xs_) * G, (max(xs_) + 1) * G
        z0, z1 = min(zs_) * G, (max(zs_) + 1) * G
        out.box(x0, y_floor + 2.2, z0, x1, y_ceil, z1, color, wall_tex)  # lintel
        out.box(x0, 0, z0, x1, y_floor, z1, 0x6a6460)                    # threshold
        yaw = {(1, 0): 90, (-1, 0): 270, (0, 1): 0, (0, -1): 180}[side]
        out.thing("door", f"b{index}_d{n}", (x0 + x1) / 2, y_floor, (z0 + z1) / 2, yaw)

    # floor and whatever is above the ground storey
    inner = cells - wall
    for (a, c, d, e) in rects(cells):
        out.box(a * G, 0, c * G, (d + 1) * G, y_floor, (e + 1) * G, 0xb0a490, floor_tex)
        if levels > 1:
            out.box(a * G, y_ceil, c * G, (d + 1) * G, top, (e + 1) * G, color, wall_tex)
        out.box(a * G, top, c * G, (d + 1) * G, top + 0.3, (e + 1) * G, 0x4a4a50, "roof")

    # rooms: split the inside with partition walls that have doorways
    partitions = set()

    def split(ia, ja, ib, jb, depth):
        w, h = ib - ia, jb - ja
        room = 7 / G if kind in ("detached", "terrace") else 10 / G
        if depth > 6 or max(w, h) < room * 1.6:
            return
        vertical = w >= h
        lo, hi = (ia, ib) if vertical else (ja, jb)
        if hi - lo < 2 * (3.0 / G):
            return
        cut = random.randint(lo + int(3 / G), hi - int(3 / G))
        line_cells = [(cut, j) for j in range(ja, jb)] if vertical else [(i, cut) for i in range(ia, ib)]
        line_cells = [c for c in line_cells if c in inner]
        if len(line_cells) < 4:
            return
        # a doorway somewhere along it (cells with floor on both sides)
        ok = [k for k in range(len(line_cells) - 1)
              if all(((c[0] - 1, c[1]) in inner and (c[0] + 1, c[1]) in inner) if vertical
                     else ((c[0], c[1] - 1) in inner and (c[0], c[1] + 1) in inner) for c in line_cells[k:k + 2])]
        if not ok:
            return
        k = random.choice(ok)
        for c in line_cells[:k] + line_cells[k + 2:]:
            partitions.add(c)
        if vertical:
            split(ia, ja, cut, jb, depth + 1)
            split(cut + 1, ja, ib, jb, depth + 1)
        else:
            split(ia, ja, ib, cut, depth + 1)
            split(ia, cut + 1, ib, jb, depth + 1)

    if inner:
        split(min(c[0] for c in inner), min(c[1] for c in inner),
              max(c[0] for c in inner) + 1, max(c[1] for c in inner) + 1, 0)
    for (a, c, d, e) in rects(inner):  # a plaster ceiling under the brick of the floor above
        out.box(a * G, y_ceil - 0.05, c * G, (d + 1) * G, y_ceil, (e + 1) * G, 0xe0dcd0, "plaster", 0)
    for (a, c, d, e) in rects(partitions):
        out.box(a * G, y_floor, c * G, (d + 1) * G, y_ceil, (e + 1) * G, 0xd8d0c0, "plaster")
    out.thing("building", f"b{index}", b["c"][0], y_floor, b["c"][1], 0, 0)


# ---------------------------------------------------------------- wall textures
def make_textures():
    def save(name, fn, size=32):
        im = Image.new("L", (size, size))
        px = im.load()
        r = random.Random(name)
        for y in range(size):
            for x in range(size):
                px[x, y] = max(0, min(255, int(fn(x, y, r))))
        im.convert("RGB").save(os.path.join(DISC, "textures", name + ".png"))

    def brick(x, y, r):  # 64 px per 2 m: bricks about 25 x 9 cm
        row = y // 3
        mortar = y % 3 == 2 or (x + (4 if row % 2 else 0)) % 8 == 7
        return 150 if mortar else 220 + r.randint(-20, 15)

    save("brick", brick, 64)
    save("concrete", lambda x, y, r: 215 + r.randint(-18, 12) - (12 if y % 16 == 15 else 0))
    save("plaster", lambda x, y, r: 238 + r.randint(-8, 6))
    save("wood", lambda x, y, r: (200 if y % 6 else 150) + r.randint(-15, 12) + (8 if (x // 10 + y // 6) % 2 else 0))
    save("tile", lambda x, y, r: 150 if x % 8 == 7 or y % 8 == 7 else 230 + r.randint(-8, 6))
    save("carpet", lambda x, y, r: 190 + r.randint(-25, 25))
    save("roof", lambda x, y, r: (170 if y % 4 == 3 else 220) + r.randint(-20, 15))
    save("glass", lambda x, y, r: 230 if (x + y) % 16 < 2 else 200)
    save("fence", lambda x, y, r: 230 if (x + y) % 6 == 0 or (x - y) % 6 == 0 else 40)


def main():
    ways = load()
    fps = footprints(ways)
    out = Out()
    for n, b in enumerate(fps):
        build(out, b, ways, n)
    # ground slab, and a fence all the way round
    out.box(X0, -1, Z0, X1, -0.06, Z1, 0x4a6836, "-")  # just under the painted ground planes (y=0)
    fy = 3
    out.box(X0, 0, Z0, X1, fy, Z0 + 0.2, 0x9aa0a4, "fence")
    out.box(X0, 0, Z1 - 0.2, X1, fy, Z1, 0x9aa0a4, "fence")
    out.box(X0, 0, Z0, X0 + 0.2, fy, Z1, 0x9aa0a4, "fence")
    out.box(X1 - 0.2, 0, Z0, X1, fy, Z1, 0x9aa0a4, "fence")
    out.thing("player_start", "-", 9, 0, -40, 180)
    nx, nz = (X1 - X0) // CHUNK, (Z1 - Z0) // CHUNK
    out.thing("ground", "ground", X0, 0, Z0, nx, nz)

    os.makedirs(os.path.join(DISC, "textures"), exist_ok=True)
    with open(os.path.join(DISC, "map.txt"), "w", newline="\n") as f:
        f.write("pyxmap 1\n")
        f.write("world 9aa4ac 25 70 0.45 35 -50\n")
        f.write("\n".join(out.brushes + out.things) + "\n")
    make_textures()
    ground = paint_ground(ways, fps)
    for cx in range(nx):
        for cz in range(nz):
            s = CHUNK * PPM
            ground.crop((cx * s, cz * s, cx * s + s, cz * s + s)).save(
                os.path.join(DISC, "textures", f"ground_{cx}_{cz}.png"))
    ground.resize((ground.width // 2, ground.height // 2)).save(os.path.join(HERE, "preview_ground.png"))
    print(f"{len(fps)} buildings, {len(out.brushes)} boxes, {nx}x{nz} ground chunks")


if __name__ == "__main__":
    main()
