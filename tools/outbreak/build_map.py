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
        self.no_nav = set()  # brushes walking routes ignore: door leaves (they open) and window glass

    def box(self, x0, y0, z0, x1, y1, z1, color, tex="-", solid=1):
        """Adds a box; returns its brush number (the game switches doors and glass by number)."""
        if x1 - x0 < 1e-3 or y1 - y0 < 1e-3 or z1 - z0 < 1e-3:
            return None
        self.brushes.append(f"brush {x0:g} {y0:g} {z0:g} {x1 - x0:g} {y1 - y0:g} {z1 - z0:g} {color:06x} {tex} {solid}")
        return len(self.brushes) - 1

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


# ---------------------------------------------------------------- furniture to search
# Loot lives in furniture, the way it does in Zomboid: each piece is a few solid boxes against a wall plus a
# "thing container <kind> x y z <yaw>" (yaw: the way its front faces) that the game fills when you open it.
# kind: (width cells, depth cells, height m, colour, texture)
FURNITURE = {
    "cupboard": (2, 1, 0.9, 0x8a6a4a, "wood"),
    "fridge": (2, 2, 1.8, 0xd8d8d4, "-"),
    "drawers": (2, 1, 1.0, 0x6e5038, "wood"),
    "gun_locker": (2, 1, 1.8, 0x4a5040, "-"),
    "shelf": (4, 1, 1.8, 0x7a7e86, "-"),
    "desk": (3, 2, 0.75, 0x7a5a3c, "wood"),
    "sink": (2, 1, 0.9, 0xd0ccc4, "-"),   # not a container: "thing sink - x y z yaw"; the game decides if it works
}
# what goes in each kind of building: (kind, how many per room, chance each), the first room getting the kitchen
ROOM_SETS = {
    "home": [[("sink", 1, 0.9), ("fridge", 1, 0.9), ("cupboard", 2, 0.9)],
             [("sink", 1, 0.3), ("drawers", 1, 0.8), ("cupboard", 1, 0.3), ("gun_locker", 1, 0.08)]],
    "retail": [[("shelf", 4, 0.9), ("cupboard", 1, 0.5)], [("sink", 1, 0.4), ("shelf", 2, 0.8), ("desk", 1, 0.5)]],
    "office": [[("desk", 2, 0.9), ("cupboard", 1, 0.6)], [("sink", 1, 0.5), ("desk", 2, 0.8), ("drawers", 1, 0.3),
                                                          ("gun_locker", 1, 0.03)]],
    "church": [[("sink", 1, 0.5), ("cupboard", 2, 0.8)], [("drawers", 1, 0.5), ("cupboard", 1, 0.5)]],
}
N4_ = ((1, 0), (-1, 0), (0, 1), (0, -1))
FACE_YAW = {(0, 1): 180, (0, -1): 0, (1, 0): 90, (-1, 0): 270}  # the way it faces -> game yaw


def furnish(out, kind, rooms, inner, partitions, keep_clear, y_floor):
    sets = ROOM_SETS["home" if kind in ("detached", "terrace", "apartments") else kind if kind in ROOM_SETS else "home"]
    used = set()
    open_ = lambda c: c in inner and c not in partitions and c not in used
    for r, (ia, ja, ib, jb) in enumerate(sorted(rooms, key=lambda q: -(q[2] - q[0]) * (q[3] - q[1]))):
        for fk, count, chance in sets[0 if r == 0 else 1]:
            for _ in range(count):
                if random.random() > chance:
                    continue
                w, dpt, h, col, tex = FURNITURE[fk]
                spots = []
                for i in range(ia, ib):
                    for j in range(ja, jb):
                        for fx, fz in N4_:  # (fx, fz): the way its front faces; its back is against a wall
                            ax, az = -fz, fx   # along the wall
                            cells = [(i + ax * a - fx * k, j + az * a - fz * k) for a in range(w) for k in range(dpt)]
                            back = [(c[0] - fx, c[1] - fz) for c in cells if (c[0] - fx, c[1] - fz) not in cells]
                            front = [(i + ax * a + fx, j + az * a + fz) for a in range(w)]
                            if all(open_(c) and c not in keep_clear and ia <= c[0] < ib and ja <= c[1] < jb for c in cells)                                     and all(not open_(c) for c in back) and all(open_(c) for c in front):
                                spots.append((cells, (fx, fz)))
                if not spots:
                    continue
                cells, (fx, fz) = random.choice(spots)
                used.update(cells)
                for c in cells:  # nothing else right in front of it either
                    used.add((c[0] + fx, c[1] + fz))
                x0 = min(c[0] for c in cells) * G
                x1 = (max(c[0] for c in cells) + 1) * G
                z0 = min(c[1] for c in cells) * G
                z1 = (max(c[1] for c in cells) + 1) * G
                # a little in from the cell edges, so it doesn't fill the whole footprint
                inset = 0.04
                out.box(x0 + inset, y_floor, z0 + inset, x1 - inset, y_floor + h, z1 - inset, col, tex)
                # the front: a handle (or drawer lines), not solid
                cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
                hx, hz = (x1 - x0) / 2 - inset, (z1 - z0) / 2 - inset   # half sizes
                fxp, fzp = cx + fx * (hx + 0.015), cz + fz * (hz + 0.015)  # on the front face
                along_x = fz != 0
                def strip(y, w_, hgt, c):
                    if along_x:
                        out.box(fxp - w_ / 2, y, fzp - 0.012, fxp + w_ / 2, y + hgt, fzp + 0.012, c, "-", 0)
                    else:
                        out.box(fxp - 0.012, y, fzp - w_ / 2, fxp + 0.012, y + hgt, fzp + w_ / 2, c, "-", 0)
                span = (x1 - x0 if along_x else z1 - z0) - 0.2
                dark = 0x2a2420
                if fk == "drawers":
                    for k in range(3):
                        strip(y_floor + 0.3 + k * 0.28, span, 0.02, dark)
                        strip(y_floor + 0.18 + k * 0.28, 0.12, 0.03, 0xb8a070)
                elif fk == "cupboard":
                    strip(y_floor + 0.05, 0.02, h - 0.1, dark)        # the gap between the two doors
                    strip(y_floor + h - 0.2, 0.2, 0.03, 0xb8a070)
                elif fk == "fridge":
                    strip(y_floor + 1.15, span, 0.02, 0x9a9a96)       # freezer door line
                    strip(y_floor + 0.6, 0.03, 0.4, 0x8a8a86)
                elif fk == "gun_locker":
                    strip(y_floor + 0.85, 0.06, 0.15, 0x1a1c18)       # the lock
                    for k in range(4):
                        strip(y_floor + 1.4 + k * 0.08, span * 0.6, 0.025, 0x2a2e26)  # vents
                elif fk == "shelf":
                    for k in range(4):
                        strip(y_floor + 0.1 + k * 0.45, span + 0.1, 0.04, 0x5a5e66)
                elif fk == "desk":
                    strip(y_floor + h - 0.18, span * 0.4, 0.12, 0x5a4028)  # drawer
                elif fk == "sink":
                    strip(y_floor + 0.05, 0.02, h - 0.15, dark)        # cupboard doors underneath
                    # on top: a steel basin, and the tap at the back of it
                    bx, bz = cx - fx * 0.05, cz - fz * 0.05
                    out.box(bx - 0.26, y_floor + h, bz - 0.26, bx + 0.26, y_floor + h + 0.025, bz + 0.26, 0x9aa0a8, "-", 0)
                    out.box(bx - 0.2, y_floor + h + 0.005, bz - 0.2, bx + 0.2, y_floor + h + 0.03, bz + 0.2, 0x5a6068, "-", 0)
                    tx, tz = cx - fx * (hx - 0.06), cz - fz * (hz - 0.06)
                    out.box(tx - 0.025, y_floor + h, tz - 0.025, tx + 0.025, y_floor + h + 0.22, tz + 0.025, 0xb8bcc4, "-", 0)
                    sx_, sz_ = tx + fx * 0.09, tz + fz * 0.09                    # the spout, reaching over the basin
                    out.box(min(tx, sx_) - 0.02, y_floor + h + 0.19, min(tz, sz_) - 0.02, max(tx, sx_) + 0.02,
                            y_floor + h + 0.22, max(tz, sz_) + 0.02, 0xb8bcc4, "-", 0)
                    out.thing("sink", "-", round(cx, 2), y_floor, round(cz, 2), FACE_YAW[(fx, fz)])
                    continue
                out.thing("container", fk, round(cx, 2), y_floor, round(cz, 2), FACE_YAW[(fx, fz)])


NAV_LINKS = []   # (x, z, direction, reach): doors and doorways, walked straight through
NAV_ROOMS = []   # (x, z): the middle of each room


def footprint_cells(b):
    xs = [p[0] for p in b["poly"]]
    zs = [p[1] for p in b["poly"]]
    i0, i1 = math.floor(min(xs) / G), math.ceil(max(xs) / G)
    j0, j1 = math.floor(min(zs) / G), math.ceil(max(zs) / G)
    return {(i, j) for i in range(i0, i1) for j in range(j0, j1) if inside((i + 0.5) * G, (j + 0.5) * G, b["poly"])}


def build(out, b, ways, index, taken):
    tags = b["tags"]
    kind = tags["building"] if tags["building"] in STYLES else ("retail" if tags.get("shop") else "detached")
    colors, wall_tex, floor_tex, default_levels = STYLES[kind]
    color = random.choice(colors)
    try:
        levels = max(1, int(float(tags.get("building:levels", default_levels))))
    except ValueError:
        levels = default_levels
    top = FLOOR_Y + STOREY * levels

    cells = b["cells"]
    if len(cells) < 30:  # sheds and kiosks: too small to walk into
        for (a, c, d, e) in rects(cells):
            out.box(a * G, 0, c * G, (d + 1) * G, FLOOR_Y + STOREY, (e + 1) * G, color, wall_tex)
        return
    N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
    wall = {c for c in cells if any((c[0] + di, c[1] + dj) not in cells for di, dj in N4)}

    # doors: one on the side facing the nearest street, one at the back
    _, (rx, rz) = nearest_road(ways, *b["c"])
    front = (1, 0) if abs(rx) > abs(rz) and rx > 0 else (-1, 0) if abs(rx) > abs(rz) else (0, 1) if rz > 0 else (0, -1)
    door_w = 4 if kind in ("retail", "apartments", "office", "church") else 3  # 2 m and 1.5 m: room to walk through
    doors = []
    back = (-front[0], -front[1])
    sides = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    # front and back first; a side wall only stands in for one that has nowhere to put a door
    order = [front, back] + [q for q in sides if q not in (front, back)]
    for side in order:
        if len(doors) == 2 or (side not in (front, back) and len(doors) == 1 and doors[0][1] == front):
            break
        facing = sorted(c for c in wall if (c[0] + side[0], c[1] + side[1]) not in cells
                        and (c[0] - side[0], c[1] - side[1]) in cells and (c[0] - side[0], c[1] - side[1]) not in wall
                        # the door has to open onto open ground, not into the building next door
                        and not any(taken.get((c[0] + side[0] * k + side[1] * a, c[1] + side[1] * k + side[0] * a), index) != index
                                    for k in range(1, 5) for a in (-1, 0, 1)))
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
        if not runs:
            continue
        run = max(runs, key=len)
        w = min(door_w, len(run) - 2)  # narrower on a short wall, but never under 1 m
        if w < 2:
            continue
        k = len(run) // 2 - w // 2 if not doors else random.randint(1, len(run) - w - 1)
        gap = run[k:k + w]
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
        # the glass is a thin pane in the middle of the wall, so a broken window leaves a sill to climb over
        along_x = d > a or (e == c and ((a - 1, c) in wall or (a + 1, c) in wall))
        gx0, gx1 = (a * G, (d + 1) * G) if along_x else ((a + 0.5) * G - 0.03, (a + 0.5) * G + 0.03)
        gz0, gz1 = ((c + 0.5) * G - 0.03, (c + 0.5) * G + 0.03) if along_x else (c * G, (e + 1) * G)
        glass = out.box(gx0, y_floor + 0.9, gz0, gx1, y_floor + 2.1, gz1, 0x6f8fa8, "glass")
        out.box(a * G, y_floor + 2.1, c * G, (d + 1) * G, y_ceil, (e + 1) * G, color, wall_tex)
        # thing window <glass brush>,<width> at the middle of the pane; yaw 0 = the pane runs along x
        out.no_nav.add(glass)
        out.thing("window", f"{glass},{max(gx1 - gx0, gz1 - gz0):g}", (gx0 + gx1) / 2, y_floor + 0.9, (gz0 + gz1) / 2, 0 if along_x else 90)
    for n, (gap, side) in enumerate(doors):
        xs_ = [g[0] for g in gap]
        zs_ = [g[1] for g in gap]
        x0, x1 = min(xs_) * G, (max(xs_) + 1) * G
        z0, z1 = min(zs_) * G, (max(zs_) + 1) * G
        out.box(x0, y_floor + 2.2, z0, x1, y_ceil, z1, color, wall_tex)  # lintel
        out.box(x0, 0, z0, x1, y_floor, z1, 0x6a6460)                    # threshold
        yaw = {(1, 0): 90, (-1, 0): 270, (0, 1): 0, (0, -1): 180}[side]
        # a pair of leaves, shut across the middle of the wall, and the same two swung open into the
        # building (hinged at the jambs). The game shows one pair or the other:
        # thing door <shut>,<shut>,<open>,<open>,<width>, its yaw facing out
        T, H = 0.07, 2.15
        mx_, mz_ = (x0 + x1) / 2, (z0 + z1) / 2
        dc = 0x6e4a30 if index % 3 else 0x4a5a6a
        if side[0] == 0:  # the wall runs along x; outside is +-z
            half = (x1 - x0) / 2
            shut = [out.box(x0, y_floor, mz_ - T / 2, mx_ - 0.01, y_floor + H, mz_ + T / 2, dc, "-"),
                    out.box(mx_ + 0.01, y_floor, mz_ - T / 2, x1, y_floor + H, mz_ + T / 2, dc, "-")]
            zin = mz_ - side[1] * half  # how far into the building the open leaves reach
            za, zb = min(mz_, zin), max(mz_, zin)
            opened = [out.box(x0 + 0.02, y_floor, za, x0 + 0.02 + T, y_floor + H, zb, dc, "-"),
                      out.box(x1 - 0.02 - T, y_floor, za, x1 - 0.02, y_floor + H, zb, dc, "-")]
        else:
            half = (z1 - z0) / 2
            shut = [out.box(mx_ - T / 2, y_floor, z0, mx_ + T / 2, y_floor + H, mz_ - 0.01, dc, "-"),
                    out.box(mx_ - T / 2, y_floor, mz_ + 0.01, mx_ + T / 2, y_floor + H, z1, dc, "-")]
            xin = mx_ - side[0] * half
            xa, xb = min(mx_, xin), max(mx_, xin)
            opened = [out.box(xa, y_floor, z0 + 0.02, xb, y_floor + H, z0 + 0.02 + T, dc, "-"),
                      out.box(xa, y_floor, z1 - 0.02 - T, xb, y_floor + H, z1 - 0.02, dc, "-")]
        out.no_nav.update(shut + opened)
        out.thing("door", ",".join(str(i) for i in shut + opened) + f",{max(x1 - x0, z1 - z0):g}", mx_, y_floor, mz_, yaw)
        NAV_LINKS.append(((x0 + x1) / 2, (z0 + z1) / 2, side, 1.4))  # a step out and a step in

    # floor and whatever is above the ground storey
    inner = cells - wall
    for (a, c, d, e) in rects(cells):
        out.box(a * G, 0, c * G, (d + 1) * G, y_floor, (e + 1) * G, 0xb0a490, floor_tex)
        if levels > 1:
            out.box(a * G, y_ceil, c * G, (d + 1) * G, top, (e + 1) * G, color, wall_tex)
        out.box(a * G, top, c * G, (d + 1) * G, top + 0.3, (e + 1) * G, 0x4a4a50, "roof")

    # rooms: split the inside with partition walls that have doorways. Nothing may be built in front of a
    # door or either side of a doorway, so there's always room to walk through (and for zombies to follow).
    partitions = set()
    keep_clear = set()
    rooms = []
    for gap, side in doors:
        for c in gap:
            for k in range(1, 4):
                for a in (-1, 0, 1):
                    keep_clear.add((c[0] - side[0] * k + side[1] * a, c[1] - side[1] * k + side[0] * a))

    def split(ia, ja, ib, jb, depth):
        if not divide(ia, ja, ib, jb, depth):  # a room: somewhere for zombies to head for inside it
            NAV_ROOMS.append(((ia + ib) / 2 * G, (ja + jb) / 2 * G))
            rooms.append((ia, ja, ib, jb))

    def divide(ia, ja, ib, jb, depth):
        w, h = ib - ia, jb - ja
        room = 7 / G if kind in ("detached", "terrace") else 10 / G
        if depth > 6 or max(w, h) < room * 1.6:
            return False
        vertical = w >= h
        lo, hi = (ia, ib) if vertical else (ja, jb)
        if hi - lo < 2 * (3.0 / G):
            return False
        cut = random.randint(lo + int(3 / G), hi - int(3 / G))
        line_cells = [(cut, j) for j in range(ja, jb)] if vertical else [(i, cut) for i in range(ia, ib)]
        line_cells = [c for c in line_cells if c in inner]
        if len(line_cells) < 4:
            return False
        # a doorway somewhere along it, 1.5 m wide (cells with open floor on both sides)
        DW = 3

        def open_floor(c):
            return c in inner and c not in partitions

        ok = [k for k in range(len(line_cells) - DW + 1)
              if all((open_floor((c[0] - 1, c[1])) and open_floor((c[0] + 1, c[1]))) if vertical
                     else (open_floor((c[0], c[1] - 1)) and open_floor((c[0], c[1] + 1))) for c in line_cells[k:k + DW])]
        if not ok:
            return False
        k = random.choice(ok)
        mid = line_cells[k + 1]
        NAV_LINKS.append(((mid[0] + 0.5) * G, (mid[1] + 0.5) * G, (1, 0) if vertical else (0, 1), 1.1))
        for c in line_cells[k:k + DW]:
            for d in range(-3, 4):
                for a in (-1, 0, 1):
                    keep_clear.add((c[0] + d, c[1] + a) if vertical else (c[0] + a, c[1] + d))
        for c in line_cells[:k] + line_cells[k + DW:]:
            if c not in keep_clear:
                partitions.add(c)
        if vertical:
            split(ia, ja, cut, jb, depth + 1)
            split(cut + 1, ja, ib, jb, depth + 1)
        else:
            split(ia, ja, ib, cut, depth + 1)
            split(ia, cut + 1, ib, jb, depth + 1)
        return True

    if inner:
        split(min(c[0] for c in inner), min(c[1] for c in inner),
              max(c[0] for c in inner) + 1, max(c[1] for c in inner) + 1, 0)
    for (a, c, d, e) in rects(inner):  # a plaster ceiling under the brick of the floor above
        out.box(a * G, y_ceil - 0.05, c * G, (d + 1) * G, y_ceil, (e + 1) * G, 0xe0dcd0, "plaster", 0)
    for (a, c, d, e) in rects(partitions):
        out.box(a * G, y_floor, c * G, (d + 1) * G, y_ceil, (e + 1) * G, 0xd8d0c0, "plaster")
    furnish(out, kind, rooms, inner, partitions, keep_clear, y_floor)
    out.thing("building", f"b{index}", b["c"][0], y_floor, b["c"][1], 0, 0)


# ---------------------------------------------------------------- the paper map (M in the game)
MAP_PPM = 2   # pixels per metre: textures/map_paper.png is the whole play area
P_PAPER, P_PAPER_D = (226, 216, 186), (214, 202, 170)
P_PARK, P_LOT = (184, 204, 150), (212, 204, 182)
P_ROAD, P_ROAD_EDGE, P_MAJOR, P_MAJOR_EDGE = (250, 246, 232), (150, 138, 112), (244, 204, 120), (160, 112, 60)
P_BUILDING, P_BUILDING_EDGE = (196, 168, 140), (138, 110, 88)
P_GRID = (200, 186, 152)


def paint_paper_map(ways, fps):
    W, H = (X1 - X0) * MAP_PPM, (Z1 - Z0) * MAP_PPM
    rnd = random.Random(3)
    im = Image.new("RGB", (W, H), P_PAPER)
    px = im.load()
    for y in range(H):  # paper fibre: a faint mottle
        for x in range(W):
            if rnd.random() < 0.08:
                px[x, y] = P_PAPER_D
    d = ImageDraw.Draw(im)
    P = lambda p: ((p[0] - X0) * MAP_PPM, (p[1] - Z0) * MAP_PPM)
    for tags, pts in ways:
        if len(pts) < 3:
            continue
        if tags.get("leisure") in ("park", "garden") or tags.get("landuse") in ("grass",):
            d.polygon([P(q) for q in pts], fill=P_PARK)
        elif tags.get("amenity") == "parking" or tags.get("landuse") in ("commercial", "retail"):
            d.polygon([P(q) for q in pts], fill=P_LOT)
    for g in range(0, max(W, H), 50 * MAP_PPM):  # a 50 m grid, like a street atlas
        d.line([(g, 0), (g, H)], fill=P_GRID)
        d.line([(0, g), (W, g)], fill=P_GRID)
    roads = [(t, q) for t, q in ways if t.get("highway") in ROADS and len(q) > 1]
    major = lambda t: t["highway"] in ("primary", "secondary")

    def stroke(pts, w, c):
        q = [P(p) for p in pts]
        d.line(q, fill=c, width=max(1, int(w * MAP_PPM)), joint="curve")
        r = w * MAP_PPM / 2
        for x, y in (q[0], q[-1]):
            d.ellipse([x - r, y - r, x + r, y + r], fill=c)

    for pass_ in range(2):  # edges, then fills, so crossings join up cleanly
        for tags, pts in sorted(roads, key=lambda r: major(r[0])):
            w = max(3.0, road_width(tags)[0] * 0.8)
            if pass_ == 0:
                stroke(pts, w + 1.5, P_MAJOR_EDGE if major(tags) else P_ROAD_EDGE)
            else:
                stroke(pts, w, P_MAJOR if major(tags) else P_ROAD)
    for b in fps:
        q = [P(p) for p in b["poly"]]
        d.polygon(q, fill=P_BUILDING, outline=P_BUILDING_EDGE)
    im.save(os.path.join(DISC, "textures", "map_paper.png"))


def short_name(n):
    for a, b in ((" Street West", " St W"), (" Street", " St"), (" Avenue", " Ave"), (" Road", " Rd"),
                 (" Drive", " Dr"), (" Terrace", " Ter"), (" Lane", " Ln"), (" Trail", " Trl"), (" Pathway", " Path")):
        if n.endswith(a):
            return n[: -len(a)] + b
    return n


def map_labels(out, ways, fps):
    """Street names (and a couple of public places) for the paper map: thing label <NAME> x 0 z <angle>."""
    by_name, rank = {}, {}
    for tags, pts in ways:
        if tags.get("highway") in ROADS and tags.get("name") and len(pts) > 1:
            by_name.setdefault(tags["name"], []).append(pts)
            if tags["highway"] in ("primary", "secondary"):
                rank[tags["name"]] = 0
    n = 0
    for name, lines in by_name.items():
        # spots every 10 m along the street inside the play area; a long street gets a label every ~140 m
        cands = []
        for pts in lines:
            t = 0.0
            for a, b in zip(pts, pts[1:]):
                L = math.dist(a, b)
                while t < L:
                    x, z = a[0] + (b[0] - a[0]) * t / L, a[1] + (b[1] - a[1]) * t / L
                    if X0 + 20 < x < X1 - 20 and Z0 + 20 < z < Z1 - 20:
                        cands.append((x, z, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))))
                    t += 10
                t -= L
        if len(cands) < 4:
            continue
        placed = []
        mid = len(cands) // 2
        for x, z, ang in sorted(cands, key=lambda c: abs(cands.index(c) - mid)):
            if any(math.dist((x, z), q) < 140 for q in placed):
                continue
            placed.append((x, z))
            # y is the label's rank: main roads (0) get their spot on the paper first, then side streets (1)
            out.thing("label", short_name(name).upper().replace(" ", "_"), round(x, 1), rank.get(name, 1), round(z, 1),
                      round(ang % 180, 1))
            n += 1
    for tags, pts in ways:  # parks and the plaza, not private businesses
        nm = tags.get("name", "")
        if len(pts) > 2 and (tags.get("leisure") == "park" or nm.endswith("Plaza")):
            cx = sum(p[0] for p in pts) / len(pts)
            cz = sum(p[1] for p in pts) / len(pts)
            if X0 < cx < X1 and Z0 < cz < Z1:
                out.thing("label", nm.upper().replace(" ", "_"), round(cx, 1), 2, round(cz, 1), 0)
                n += 1
    print(f"map: {n} labels")


# ---------------------------------------------------------------- navigation
# Zombies find their way with a graph of spots they can walk straight between: a step either side of every
# door and doorway, the middle of every room, and a grid out on the streets. Each spot becomes a
# "thing nav <links> x 0 z" in map.txt, where <links> lists the indexes of the spots it links to.
NAV_RES = 0.2       # metres per pixel of the walkability picture
NAV_BODY = 2        # pixels the walls are fattened by (0.4 m: a zombie's radius, plus a little)
NAV_STREET = 6.0    # spacing of the street grid
NAV_REACH = 13.0    # longest straight link
NAV_KEEP = 10       # links kept per spot (the nearest), besides door/doorway links


PLACE_KINDS = ("place_of_worship", "brownfield", "construction", "park", "school", "library")


def map_places(out, ways):
    """For the HUD's "where am I": points along every named street every 6 m, as
    thing road <NAME> x <reach> z (reach: how far either side still counts as being on it, sidewalks included),
    and points over the few public named places (church, parks, the building sites), thing place <NAME> x 0 z.
    Private businesses aren't named, the same as on the paper map."""
    n = 0
    for tags, pts in ways:
        if tags.get("highway") not in ROADS or not tags.get("name") or len(pts) < 2:
            continue
        w, side = road_width(tags)
        reach = round(w / 2 + (4.5 if side else 1.5), 1)
        name = short_name(tags["name"]).upper().replace(" ", "_")
        t = 0.0
        for a, b in zip(pts, pts[1:]):
            L = math.dist(a, b)
            while t < L:
                x, z = a[0] + (b[0] - a[0]) * t / L, a[1] + (b[1] - a[1]) * t / L
                if X0 - 5 < x < X1 + 5 and Z0 - 5 < z < Z1 + 5:
                    out.thing("road", name, round(x, 1), reach, round(z, 1), 0)
                    n += 1
                t += 6
            t -= L
    m = 0
    for tags, pts in ways:
        nm = tags.get("name", "")
        kind = tags.get("amenity") or tags.get("landuse") or tags.get("leisure")
        if not nm or kind not in PLACE_KINDS or len(pts) < 3 or "highway" in tags or nm.startswith("Planned"):
            continue
        poly = pts[:-1] if pts[0] == pts[-1] else pts
        xs, zs = [p[0] for p in poly], [p[1] for p in poly]
        x = math.floor(min(xs) / 4) * 4
        while x <= max(xs):
            z = math.floor(min(zs) / 4) * 4
            while z <= max(zs):
                if X0 < x < X1 and Z0 < z < Z1 and inside(x, z, poly):
                    out.thing("place", nm.upper().replace(" ", "_").replace(".", ""), x, 0, z, 0)
                    m += 1
                z += 4
            x += 4
    print(f"places: {n} street points, {m} place points")


def make_nav(out, taken):
    from PIL import ImageFilter
    W, H = int((X1 - X0) / NAV_RES), int((Z1 - Z0) / NAV_RES)
    img = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(img)
    for n_, b in enumerate(out.brushes):
        if n_ in out.no_nav:
            continue
        f = b.split()
        x, y, z, w, h, dd = map(float, f[1:7])
        if f[9] != "1" or y >= 1.6 or y + h <= 0.45:  # floors, thresholds and anything overhead don't block
            continue
        i0, j0 = (x - X0) / NAV_RES, (z - Z0) / NAV_RES
        d.rectangle((i0, j0, max(i0, (x + w - X0) / NAV_RES - 1), max(j0, (z + dd - Z0) / NAV_RES - 1)), fill=255)
    img = img.filter(ImageFilter.MaxFilter(NAV_BODY * 2 + 1))
    px = img.load()

    def free(x, z):
        i, j = int((x - X0) / NAV_RES), int((z - Z0) / NAV_RES)
        return 0 <= i < W and 0 <= j < H and px[i, j] == 0

    def clear(a, b):
        L = math.dist(a, b)
        n = max(1, int(L / (NAV_RES * 0.5)))
        return all(free(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1))

    def settle(x, z):
        """The spot itself, or the nearest free one within a metre."""
        if free(x, z):
            return x, z
        for r in (0.2, 0.4, 0.6, 0.8, 1.0):
            for k in range(12):
                a = k * math.pi / 6
                if free(x + math.cos(a) * r, z + math.sin(a) * r):
                    return x + math.cos(a) * r, z + math.sin(a) * r
        return None

    nodes, forced = [], []
    for x, z, (dx, dz), reach in NAV_LINKS:
        a, b = settle(x + dx * reach, z + dz * reach), settle(x - dx * reach, z - dz * reach)
        if a and b:  # a real opening: linked even where the fattened walls pinch it shut
            nodes += [a, b]
            forced.append((len(nodes) - 2, len(nodes) - 1))
    for x, z in NAV_ROOMS:
        q = settle(x, z)
        if q:
            nodes.append(q)
    if len(forced) < len(NAV_LINKS):
        print(f"nav: {len(NAV_LINKS) - len(forced)} of {len(NAV_LINKS)} doors/doorways had no room either side")
    n_inside = len(nodes)
    gz = Z0 + NAV_STREET / 2
    while gz < Z1:
        gx = X0 + NAV_STREET / 2
        while gx < X1:
            if (math.floor(gx / G), math.floor(gz / G)) not in taken:
                q = settle(gx, gz)
                if q:
                    nodes.append(q)
            gx += NAV_STREET
        gz += NAV_STREET
    # links: each spot to its nearest others that it can walk straight to
    B = NAV_REACH
    buckets = {}
    for i, (x, z) in enumerate(nodes):
        buckets.setdefault((int(x // B), int(z // B)), []).append(i)
    links = [set() for _ in nodes]
    for a, b in forced:
        links[a].add(b)
        links[b].add(a)
    for i, (x, z) in enumerate(nodes):
        near = []
        for bi in (-1, 0, 1):
            for bj in (-1, 0, 1):
                for j in buckets.get((int(x // B) + bi, int(z // B) + bj), ()):
                    if j != i:
                        dist = math.dist(nodes[i], nodes[j])
                        if dist <= NAV_REACH:
                            near.append((dist, j))
        near.sort()
        kept = 0
        for dist, j in near:
            if kept >= NAV_KEEP:
                break
            if j in links[i] or clear(nodes[i], nodes[j]):
                links[i].add(j)
                links[j].add(i)
                kept += 1
    # how well it hangs together
    seen, comps = [False] * len(nodes), []
    for s0 in range(len(nodes)):
        if seen[s0]:
            continue
        stack, size = [s0], 0
        seen[s0] = True
        while stack:
            u = stack.pop()
            size += 1
            for v in links[u]:
                if not seen[v]:
                    seen[v] = True
                    stack.append(v)
        comps.append(size)
    comps.sort(reverse=True)
    print(f"nav: {len(nodes)} spots ({n_inside} indoors), {sum(map(len, links)) // 2} links, "
          f"largest group {comps[0]}, {len(comps) - 1} cut off ({sum(comps[1:])} spots)")
    for i, (x, z) in enumerate(nodes):
        out.thing("nav", ",".join(str(j) for j in sorted(links[i])) or "-", round(x, 2), 0, round(z, 2))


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
    taken = {}
    for n, b in enumerate(fps):
        b["cells"] = footprint_cells(b)
        for c in b["cells"]:
            taken[c] = n
    for n, b in enumerate(fps):
        build(out, b, ways, n, taken)
    # ground slab, and a fence all the way round
    out.box(X0, -1, Z0, X1, -0.06, Z1, 0x4a6836, "-")  # just under the painted ground planes (y=0)
    fy = 3
    out.box(X0, 0, Z0, X1, fy, Z0 + 0.2, 0x9aa0a4, "fence")
    out.box(X0, 0, Z1 - 0.2, X1, fy, Z1, 0x9aa0a4, "fence")
    out.box(X0, 0, Z0, X0 + 0.2, fy, Z1, 0x9aa0a4, "fence")
    out.box(X1 - 0.2, 0, Z0, X1, fy, Z1, 0x9aa0a4, "fence")
    out.thing("player_start", "-", 9, 0, -40, 180)
    map_labels(out, ways, fps)
    map_places(out, ways)
    make_nav(out, taken)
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
    paint_paper_map(ways, fps)
    print(f"{len(fps)} buildings, {len(out.brushes)} boxes, {nx}x{nz} ground chunks")


if __name__ == "__main__":
    main()
