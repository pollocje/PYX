# Builds the lake maps for the "loongame" disc's lake picker from OpenStreetMap data.
#
#   python3 tools/loongame/build_map.py twelvemile     (or muskoka)
#
# Reads tools/loongame/<lake>.osm.json (the lake's water relation, Overpass "out geom" JSON) and
# <lake>_places.osm.json (towns around it), both (c) OpenStreetMap contributors, ODbL. Writes
# discs/loongame/textures/map_<lake>.png: a 1:1 pixel chart of the lake (land, shore, water shaded by
# distance from shore like depth bands), and prints the km per pixel, the town labels and the deepest
# point in map pixels for the LAKES entry in main.py. Plain Python, no Pillow.
import json, math, os, random, struct, sys, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
DISC = os.path.join(HERE, "..", "..", "discs", "loongame")
MW, MH = 160, 150   # the map's size in pixels (drawn 1:1 on screen)
PAD = 5             # land around the lake's widest points
SS = 4              # supersampling per pixel side
# towns that aren't in the places file (off the map's edge, say): (name, lat, lon)
EXTRA = {"twelvemile": (("MINDEN", 44.9262, -78.7262),)}

LAND = (196, 204, 156)
LAND_D = (178, 190, 140)     # stipple: little trees
SHORE = (226, 214, 172)      # a sandy rim on land against the water
INK = (52, 82, 112)          # the shoreline
BANDS = ((164, 212, 232), (128, 186, 222), (92, 152, 204), (64, 120, 182))


def project(lat, lon, lat0, lon0):
    return (lon - lon0) * math.cos(math.radians(lat0)) * 111.32, -(lat - lat0) * 110.54  # km


def load_segments(path):
    d = json.load(open(path, encoding="utf-8"))
    rel = [e for e in d["elements"] if e["type"] == "relation"][0]
    b = rel["bounds"]
    lat0 = (b["minlat"] + b["maxlat"]) / 2
    lon0 = (b["minlon"] + b["maxlon"]) / 2
    segs = []
    for m in rel["members"]:
        g = m.get("geometry") or []
        pts = [project(p["lat"], p["lon"], lat0, lon0) for p in g]
        for i in range(len(pts) - 1):
            segs.append((pts[i], pts[i + 1]))
    return segs, lat0, lon0


def png(path, w, h, rows):
    raw = b"".join(b"\x00" + bytes(c for px in row for c in px) for row in rows)
    def chunk(t, data):
        c = struct.pack(">I", len(data)) + t + data
        return c + struct.pack(">I", zlib.crc32(t + data) & 0xffffffff)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)))
        f.write(chunk(b"IDAT", zlib.compress(raw, 9)))
        f.write(chunk(b"IEND", b""))


def main():
    lake = sys.argv[1] if len(sys.argv) > 1 else "twelvemile"
    segs, lat0, lon0 = load_segments(os.path.join(HERE, lake + ".osm.json"))
    xs = [p[0] for s in segs for p in s]
    ys = [p[1] for s in segs for p in s]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    k = min((MW - 2 * PAD) / (x1 - x0), (MH - 2 * PAD) / (y1 - y0))  # pixels per km
    ox = (MW - (x1 - x0) * k) / 2 - x0 * k
    oy = (MH - (y1 - y0) * k) / 2 - y0 * k
    to_px = lambda x, y: (x * k + ox, y * k + oy)

    # water coverage per pixel: even-odd scanlines over every segment (outer shores and islands alike)
    SW, SH = MW * SS, MH * SS
    rows = [[] for _ in range(SH)]
    for a, b in segs:
        ax, ay = to_px(*a)
        bx, by = to_px(*b)
        ax, ay, bx, by = ax * SS, ay * SS, bx * SS, by * SS
        if ay == by:
            continue
        lo, hi = (ay, by) if ay < by else (by, ay)
        for r in range(max(0, math.ceil(lo - 0.5)), min(SH, math.ceil(hi - 0.5))):
            yc = r + 0.5
            rows[r].append(ax + (bx - ax) * (yc - ay) / (by - ay))
    cover = [[0] * MW for _ in range(MH)]
    for r in range(SH):
        xs_ = sorted(rows[r])
        for i in range(0, len(xs_) - 1, 2):
            s = max(0, math.ceil(xs_[i] - 0.5))
            e = min(SW, math.ceil(xs_[i + 1] - 0.5))
            for c in range(s, e):
                cover[r // SS][c // SS] += 1
    water = [[cover[y][x] * 2 >= SS * SS for x in range(MW)] for y in range(MH)]

    # distance from shore (in pixels) for every water pixel: depth bands
    INF = 10 ** 9
    dist = [[0 if not water[y][x] else INF for x in range(MW)] for y in range(MH)]
    for _ in range(2):  # two-pass chamfer
        for y in range(MH):
            for x in range(MW):
                if dist[y][x]:
                    for dx, dy, w in ((-1, 0, 2), (0, -1, 2), (-1, -1, 3), (1, -1, 3)):
                        if 0 <= x + dx < MW and 0 <= y + dy < MH:
                            dist[y][x] = min(dist[y][x], dist[y + dy][x + dx] + w)
        for y in range(MH - 1, -1, -1):
            for x in range(MW - 1, -1, -1):
                if dist[y][x]:
                    for dx, dy, w in ((1, 0, 2), (0, 1, 2), (1, 1, 3), (-1, 1, 3)):
                        if 0 <= x + dx < MW and 0 <= y + dy < MH:
                            dist[y][x] = min(dist[y][x], dist[y + dy][x + dx] + w)
    band = lambda d: min(len(BANDS) - 1, int(d / 5))

    rnd = random.Random(5)
    img = []
    deepest = (0, 0, 0)
    for y in range(MH):
        row = []
        for x in range(MW):
            nb = [(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                  if 0 <= x + dx < MW and 0 <= y + dy < MH]
            if water[y][x]:
                if dist[y][x] > deepest[0]:
                    deepest = (dist[y][x], x, y)
                if any(not water[j][i] for i, j in nb):
                    row.append(INK)
                    continue
                b = band(dist[y][x])
                row.append(BANDS[b])
            else:
                if any(water[j][i] for i, j in nb):
                    row.append(SHORE)
                else:
                    row.append(LAND_D if rnd.random() < 0.12 else LAND)
        img.append(row)
    out = os.path.join(DISC, "textures", "map_" + lake + ".png")
    png(out, MW, MH, img)
    print("wrote", out, " km per pixel %.3f" % (1 / k))
    print("deepest (farthest from shore):", deepest[1], deepest[2])
    places = json.load(open(os.path.join(HERE, lake + "_places.osm.json"), encoding="utf-8"))
    towns = [(e["tags"]["name"].upper(), e["lat"], e["lon"]) for e in places["elements"]]
    for name, lat, lon in towns + list(EXTRA.get(lake, ())):
        px, py = to_px(*project(lat, lon, lat0, lon0))
        print("place", name, int(px), int(py), "" if 0 <= px < MW and 0 <= py < MH else "(off the map)")


main()
