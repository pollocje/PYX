# FRESH INK
# Run a tattoo parlor: trace stencils onto your customers' arms, design your own flash,
# hire artists, and grow the shop.
#
#   SHOP     click a waiting customer, then pick a chair for them
#   TATTOO   hold the left mouse button to run the machine over the purple stencil
#            1-6 or the wheel: pick an ink      ENTER or DONE: finish      TAB: look at the shop
#            Too fast and the line wobbles; hold still and the ink blows out; hurt them and they flinch.
#   EVENING  pay the rent, buy flash sheets, draw your own flash, hire artists, move to a bigger shop
import math

# testing: None plays normally. ("shop",) starts a busy day, ("tattoo", "HEART", fraction) opens a
# job and traces that fraction of it by itself, ("evening", tab), ("editor",), ("big",) a busy big shop
TEST = None

# ---------------------------------------------------------------- tuning
DAY_LEN = 240.0          # seconds from 10:00 to 20:00
OPEN_H = 10
CLOSE_H = 20
INKS = [0, 0x18161c, 0xc42638, 0x2f8a44, 0x2c5cc0, 0xe6b42a, 0x7a3eb0]
INK_NAMES = ["", "BLACK", "RED", "GREEN", "BLUE", "YELLOW", "PURPLE"]
STENCIL = 0x8f72d8
PAPER = 0xf1e8d2
THEMES = ["LOVE", "DARK", "NATURE", "SEA", "SKY", "BOLD"]
SKINS = [0xf3d2b8, 0xe2b394, 0xc98d66, 0xa8714c, 0x7f5034, 0x5c3a26]
HAIRS = [0x16100e, 0x3a2416, 0x6b4524, 0xc99a52, 0xa63a1e, 0xd9d2c8, 0x3a5ad0, 0xd04a9a, 0x2ea86a]
SHIRTS = [0x2a2a30, 0xd8d4cc, 0xa8302c, 0x2c5a9a, 0x3a7a46, 0xc88a2a, 0x6a3a8a, 0x1c1c1c, 0xd86a8a, 0x5a6a72]
PANTS = [0x22283a, 0x2a2a2a, 0x4a3a2a, 0x3a4a6a, 0x6a6a62, 0x1a1a1e]
NAMES = ["ALEX", "SAM", "JO", "RIO", "MAX", "KAI", "NOOR", "LEE", "ROSA", "DEV", "MIA", "OTIS", "JUNE", "ZED",
         "IVY", "TEO", "CAL", "BEA", "NICO", "REMY", "PIA", "OMAR", "FERN", "GUS", "LUZ", "WREN", "ABE", "SUKI"]
RENT = [80, 190]
UPGRADE_COST = 2000
UPGRADE_REP = 2.5
CATALOG = [("ANCHOR", 120), ("CHERRY", 140), ("SWALLOW", 180), ("DAGGER", 200), ("SKULL", 220), ("ROSE", 260)]
STARTERS = ["HEART", "STAR", "MOON", "PAW", "BOLT", "LEAF"]
ME = "me"

# the tattoo close-up: the forearm is a tube from A to B, its texture a 256x256 canvas. The design
# (64x64 cells) sits in the middle of it, one canvas pixel a cell, facing up at the camera.
ARM_R = 0.32
ARM_A = (-1.0, 0.0, 0.0)
ARM_B = (1.0, 0.0, 0.0)
CAN = 256
GRID0 = 64               # the scored part of the canvas: 128x128 pixels from (64, 64)
GRID = 128
CAM_TAT = (0.22, 2.02, 0.86, 0.22, 0.2, -0.02, 34)


class E:
    pass


g = E()
g.fake = None    # testing: a pretend mouse position
g.fake_down = False
g.drag = None


def pick(lst):
    return lst[int(rnd(len(lst)))]


def clamp(v, a, b):
    return a if v < a else (b if v > b else v)


def money_str(v):
    s = str(abs(int(v)))
    out = ""
    while len(s) > 3:
        out = "," + s[-3:] + out
        s = s[:-3]
    return ("-$" if v < 0 else "$") + s + out


def say(msg, col=0xffffff):
    g.msgs.append([msg, 3.5, col])
    if len(g.msgs) > 4:
        g.msgs.pop(0)


# ---------------------------------------------------------------- vectors and the camera
def vsub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def vadd(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def vmul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def vdot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def vcross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def vnorm(a):
    l = math.sqrt(vdot(a, a))
    if l < 1e-9:
        return (0.0, 0.0, 0.0)
    return (a[0] / l, a[1] / l, a[2] / l)


def set_cam(c):
    g.cam = c
    cam(c[0], c[1], c[2], c[3], c[4], c[5], c[6])


def cam_basis():
    c = g.cam
    p = (c[0], c[1], c[2])
    f = vnorm(vsub((c[3], c[4], c[5]), p))
    r = vnorm(vcross(f, (0.0, 1.0, 0.0)))
    u = vcross(r, f)
    th = math.tan(c[6] * 0.5 * math.pi / 180)
    return p, f, r, u, th


def project(x, y, z):
    p, f, r, u, th = cam_basis()
    d = vsub((x, y, z), p)
    depth = vdot(d, f)
    if depth < 0.05:
        return None
    sx = vdot(d, r) / (depth * th * 4 / 3)
    sy = vdot(d, u) / (depth * th)
    return ((sx + 1) * 160, (1 - sy) * 120, depth)


def mpos():
    if g.fake is not None:
        return g.fake
    return (mouse_x(), mouse_y())


def mouse_ray():
    p, f, r, u, th = cam_basis()
    m = mpos()
    nx = (2 * (m[0] + 0.5) / 320 - 1) * th * 4 / 3
    ny = (1 - 2 * (m[1] + 0.5) / 240) * th
    return p, vnorm(vadd(f, vadd(vmul(r, nx), vmul(u, ny))))


# ---------------------------------------------------------------- designs: 64x64 cells of line and fill
def blank(name, theme):
    d = E()
    d.name = name
    d.theme = theme
    d.line = [0] * 4096
    d.fill = [0] * 4096
    d.own = False
    d.wall = False
    d.sold = 0
    d.tex = None
    return d


def region(d, inside, col):
    for y in range(64):
        for x in range(64):
            if inside(x + 0.5, y + 0.5):
                d.fill[y * 64 + x] = col


def outline(d):
    # a line goes round every filled shape and between two colors; fill -1 means "outline only"
    f = d.fill
    for y in range(64):
        for x in range(64):
            i = y * 64 + x
            v = f[i]
            if v == 0:
                continue
            edge = x == 0 or y == 0 or x == 63 or y == 63 or f[i - 1] == 0 or f[i + 1] == 0 or f[i - 64] == 0 or f[i + 64] == 0
            if not edge and (f[i + 1] != v or f[i + 64] != v):
                edge = True
            if edge:
                d.line[i] = 1
    for i in range(4096):
        if f[i] < 0:
            f[i] = 0


def stroke(d, pts, closed=False):
    n = len(pts)
    segs = n if closed else n - 1
    for k in range(segs):
        a = pts[k]
        b = pts[(k + 1) % n]
        steps = int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) * 2) + 1
        for s in range(steps + 1):
            t = s / steps
            x = int(a[0] + (b[0] - a[0]) * t)
            y = int(a[1] + (b[1] - a[1]) * t)
            if 0 <= x < 64 and 0 <= y < 64:
                d.line[y * 64 + x] = 1


def ell(cx, cy, rx, ry, ang=0):
    ca = math.cos(ang * math.pi / 180)
    sa = math.sin(ang * math.pi / 180)

    def f(x, y):
        dx = x - cx
        dy = y - cy
        u = (dx * ca + dy * sa) / rx
        v = (-dx * sa + dy * ca) / ry
        return u * u + v * v <= 1
    return f


def box(x0, y0, x1, y1):
    return lambda x, y: x0 <= x <= x1 and y0 <= y <= y1


def poly(pts):
    n = len(pts)

    def f(x, y):
        inside = False
        j = n - 1
        for i in range(n):
            xi, yi = pts[i]
            xj, yj = pts[j]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                inside = not inside
            j = i
        return inside
    return f


def arc(cx, cy, r, a0, a1, n=12, ry=None):
    if ry is None:
        ry = r
    pts = []
    for k in range(n + 1):
        a = (a0 + (a1 - a0) * k / n) * math.pi / 180
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * ry))
    return pts


def mk_heart():
    d = blank("HEART", "LOVE")
    pts = []
    for k in range(48):
        t = k / 48 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((32 + x * 1.6, 30 - y * 1.6))
    region(d, poly(pts), 2)
    outline(d)
    stroke(d, arc(21, 23, 6, 190, 260, 5))
    return d


def mk_star():
    d = blank("STAR", "BOLD")
    pts = []
    for k in range(10):
        r = 27 if k % 2 == 0 else 11
        a = (-90 + k * 36) * math.pi / 180
        pts.append((32 + math.cos(a) * r, 35 + math.sin(a) * r))
    region(d, poly(pts), 5)
    outline(d)
    return d


def mk_bolt():
    d = blank("BOLT", "BOLD")
    region(d, poly([(38, 3), (14, 36), (29, 36), (22, 61), (50, 24), (34, 24), (45, 3)]), 5)
    outline(d)
    return d


def mk_moon():
    d = blank("MOON", "SKY")
    a = ell(30, 32, 25, 25)
    b = ell(43, 25, 21, 21)
    region(d, lambda x, y: a(x, y) and not b(x, y), 5)
    region(d, poly([(50, 44), (52, 49), (57, 50), (52, 52), (50, 57), (48, 52), (43, 50), (48, 49)]), 5)
    outline(d)
    return d


def mk_paw():
    d = blank("PAW", "NATURE")
    region(d, ell(32, 43, 14, 12), 1)
    region(d, ell(14, 27, 5.5, 7.5, -20), 1)
    region(d, ell(25, 16, 5.5, 7.5, -8), 1)
    region(d, ell(39, 16, 5.5, 7.5, 8), 1)
    region(d, ell(50, 27, 5.5, 7.5, 20), 1)
    outline(d)
    return d


def mk_leaf():
    d = blank("LEAF", "NATURE")
    region(d, ell(32, 30, 13, 27, 28), 3)
    outline(d)
    # the long axis runs from (19, 54) up to (45, 6)
    ax = (0.47, -0.88)
    pr = (0.88, 0.47)
    stroke(d, [(19, 54), (45, 6)])
    stroke(d, [(19, 54), (14, 62)])
    for k in range(5):
        f = 0.2 + k * 0.14
        cx = 19 + 26 * f
        cy = 54 - 48 * f
        half = 13 * math.sqrt(max(0.0, 1 - (2 * f - 1) ** 2)) * 0.65
        for sd in (1, -1):
            stroke(d, [(cx, cy), (cx + pr[0] * half * sd + ax[0] * half * 0.6, cy + pr[1] * half * sd + ax[1] * half * 0.6)])
    return d


def mk_anchor():
    d = blank("ANCHOR", "SEA")
    ring_o = ell(32, 9, 7, 7)
    ring_i = ell(32, 9, 3.5, 3.5)
    arc_o = ell(32, 34, 21, 21)
    arc_i = ell(32, 34, 16.5, 16.5)
    region(d, lambda x, y: ring_o(x, y) and not ring_i(x, y), 4)
    region(d, box(29.5, 15, 34.5, 56), 4)
    region(d, box(18, 20, 46, 25), 4)
    region(d, lambda x, y: y > 38 and arc_o(x, y) and not arc_i(x, y), 4)
    region(d, poly([(8, 39), (17, 32), (16, 41)]), 4)
    region(d, poly([(56, 39), (47, 32), (48, 41)]), 4)
    outline(d)
    return d


def mk_cherry():
    d = blank("CHERRY", "LOVE")
    region(d, ell(21, 48, 11, 11), 2)
    region(d, ell(44, 50, 11, 11), 2)
    region(d, ell(45, 11, 11, 5, -25), 3)
    outline(d)
    stroke(d, [(23, 37), (27, 25), (32, 15), (36, 8)])
    stroke(d, [(43, 39), (40, 25), (37, 8)])
    stroke(d, arc(17, 44, 4, 190, 260, 4))
    stroke(d, arc(40, 46, 4, 190, 260, 4))
    return d


def mk_swallow():
    d = blank("SWALLOW", "SEA")
    body = [(5, 30), (11, 22), (20, 22), (33, 12), (59, 4), (46, 19), (38, 26), (52, 28), (62, 42),
            (45, 36), (35, 35), (31, 44), (26, 35), (16, 34), (10, 33)]
    region(d, poly(body), 4)
    region(d, ell(21, 30, 8, 4, -5), 2)
    region(d, ell(12, 26, 1.6, 1.6), 1)
    outline(d)
    stroke(d, [(36, 17), (46, 13)])
    stroke(d, [(39, 31), (52, 34)])
    return d


def mk_dagger():
    d = blank("DAGGER", "DARK")
    region(d, poly([(32, 3), (26, 14), (27, 40), (37, 40), (38, 14)]), 4)
    region(d, box(18, 40, 46, 45), 5)
    region(d, box(28.5, 45, 35.5, 55), 2)
    region(d, ell(32, 58.5, 4.5, 4.5), 5)
    outline(d)
    stroke(d, [(32, 8), (32, 38)])
    return d


def mk_skull():
    d = blank("SKULL", "DARK")
    region(d, ell(32, 26, 19, 18), -1)
    region(d, box(21, 34, 43, 52), -1)
    region(d, ell(24, 30, 5.5, 5), 1)
    region(d, ell(40, 30, 5.5, 5), 1)
    region(d, poly([(32, 35), (28.5, 42), (35.5, 42)]), 1)
    outline(d)
    for x in (26, 30, 34, 38):
        stroke(d, [(x, 45), (x, 52)])
    stroke(d, [(21, 45), (43, 45)])
    return d


def mk_rose():
    d = blank("ROSE", "LOVE")
    region(d, box(30.5, 34, 33.5, 62), 3)
    region(d, ell(19, 46, 11, 5, -30), 3)
    region(d, ell(45, 50, 11, 5, 30), 3)
    region(d, ell(32, 23, 17, 15), 2)
    outline(d)
    stroke(d, arc(32, 23, 9, 160, 380, 12, 7))
    stroke(d, arc(33, 22, 4.5, 0, 260, 8, 3.5))
    stroke(d, arc(32, 30, 13, 200, 340, 8, 6))
    stroke(d, [(23, 16), (20, 24)])
    stroke(d, [(41, 16), (44, 24)])
    return d


BUILDERS = {"HEART": mk_heart, "STAR": mk_star, "BOLT": mk_bolt, "MOON": mk_moon, "PAW": mk_paw,
            "LEAF": mk_leaf, "ANCHOR": mk_anchor, "CHERRY": mk_cherry, "SWALLOW": mk_swallow,
            "DAGGER": mk_dagger, "SKULL": mk_skull, "ROSE": mk_rose}


def finish_design(d):
    d.nline = 0
    d.nfill = 0
    cols = []
    for i in range(4096):
        if d.line[i]:
            d.nline += 1
        elif d.fill[i]:
            d.nfill += 1
            if d.fill[i] not in cols:
                cols.append(d.fill[i])
    cols.sort()
    d.colors = cols
    d.price = int(25 + d.nline * 0.1 + d.nfill * 0.03 + len(cols) * 6)
    g.tex_n += 1
    d.tex = "fl" + str(g.tex_n)
    canvas(d.tex, 64, 64, PAPER)
    for i in range(4096):
        if d.line[i]:
            paint(d.tex, i % 64 + 0.5, i // 64 + 0.5, 0.5, INKS[1])
        elif d.fill[i]:
            paint(d.tex, i % 64 + 0.5, i // 64 + 0.5, 0.5, INKS[d.fill[i]])
    return d


def get_design(name):
    for d in g.owned:
        if d.name == name:
            return d
    d = finish_design(BUILDERS[name]())
    return d


def owns(name):
    for d in g.owned:
        if d.name == name:
            return True
    return False


def wall_slots():
    return 6 if g.level == 0 else 10


def on_wall():
    return [d for d in g.owned if d.wall]


def sale_price(d):
    p = d.price * (1.25 if d.own else 1.0)
    if d.theme == g.trend:
        p *= 1.4
    return int(p)


# ---------------------------------------------------------------- people: smooth, made of tubes and orbs
def new_look(p):
    p.skin = pick(SKINS)
    p.hair = pick(HAIRS[:6]) if rnd() < 0.8 else pick(HAIRS)
    p.style = int(rnd(6))
    p.shirt = pick(SHIRTS)
    p.pants = pick(PANTS)
    p.shoes = pick([0x1a1a1a, 0xe8e4dc, 0x6a3a22, 0x2a2a3a])
    p.h = 0.92 + rnd(0.16)
    p.w = 0.9 + rnd(0.3)
    p.name = pick(NAMES)


def new_person():
    p = E()
    new_look(p)
    p.x = 0.0
    p.z = 0.0
    p.yaw = 0.0
    p.path = []
    p.phase = 0.0
    p.pose = "stand"
    p.canvas = None
    p.state = "enter"
    p.timer = 0.0
    p.seat = -1
    p.station = None
    p.design = None
    p.price = 0
    p.patience = 1.0
    p.wait_max = 85 + rnd(40)
    p.toughness = 0.7 + rnd(0.6)
    p.mood = ""
    p.mood_t = 0.0
    return p


def person_point(p, lx, ly, lz):
    s = math.sin(p.yaw)
    c = math.cos(p.yaw)
    # facing (sin yaw, 0, cos yaw); their right hand is (-cos yaw, 0, sin yaw)
    return (p.x - c * lx + s * lz, ly, p.z + s * lx + c * lz)


def orb(pt, sx, sy, sz, col, yaw=0.0):
    shape("orb", pt[0], pt[1], pt[2], sx, sy, sz, col, 0, yaw * 180 / math.pi, 0)


def limb(a, b, r, col):
    tube(a[0], a[1], a[2], b[0], b[1], b[2], r, col)


def draw_person(p):
    P = lambda lx, ly, lz: person_point(p, lx, ly, lz)
    h = p.h
    w = p.w
    ydeg = p.yaw
    walking = p.pose == "walk"
    sitting = p.pose in ("sit", "client", "work")
    swing = math.sin(p.phase) * 0.5 if walking else 0.0
    if sitting:
        hip_y = 0.52
    else:
        hip_y = 0.92 * h + (abs(math.sin(p.phase)) * 0.02 if walking else 0)
    # legs
    for sd in (1, -1):
        hx = sd * 0.1 * w
        if sitting:
            knee = P(hx * 1.1, hip_y + 0.02, 0.44 * h)
            ankle = P(hx * 1.1, 0.09, 0.5 * h)
        else:
            a = swing * sd
            bend = max(0.0, -a) * 0.9 + (0.12 if walking else 0)
            knee = P(hx, hip_y - 0.44 * h * math.cos(a), 0.44 * h * math.sin(a))
            b = a - bend
            ankle = (knee[0] + (P(0, 0, 0.42 * h * math.sin(b))[0] - p.x), knee[1] - 0.42 * h * math.cos(b),
                     knee[2] + (P(0, 0, 0.42 * h * math.sin(b))[2] - p.z))
        hip = P(hx, hip_y, 0)
        limb(hip, knee, 0.075 * w, p.pants)
        orb(knee, 0.14 * w, 0.14, 0.14 * w, p.pants)
        limb(knee, ankle, 0.06 * w, p.pants)
        toe = P(0, 0, 0.07)
        orb((ankle[0] + toe[0] - p.x, max(0.05, ankle[1] - 0.03), ankle[2] + toe[2] - p.z), 0.12, 0.09, 0.24, p.shoes, ydeg)
    # body
    lean = 0.06 if p.pose == "work" else 0.0
    orb(P(0, hip_y + 0.03, 0), 0.34 * w, 0.2, 0.24, p.pants, ydeg)
    orb(P(0, hip_y + 0.21, lean * 0.5), 0.34 * w, 0.32, 0.24, p.shirt, ydeg)
    chest = hip_y + 0.4 * h
    orb(P(0, chest, lean), 0.44 * w, 0.34, 0.26, p.shirt, ydeg)
    neck_y = chest + 0.17
    limb(P(0, neck_y - 0.04, lean), P(0, neck_y + 0.08, lean * 1.3), 0.05, p.skin)
    hy = neck_y + 0.2
    head = P(0, hy, lean * 1.6 + 0.01)
    orb(head, 0.21, 0.26, 0.24, p.skin, ydeg)
    orb(P(0.045, hy + 0.02, lean * 1.6 + 0.118), 0.035, 0.04, 0.02, 0x1a1414, ydeg)
    orb(P(-0.045, hy + 0.02, lean * 1.6 + 0.118), 0.035, 0.04, 0.02, 0x1a1414, ydeg)
    orb(P(0, hy - 0.015, lean * 1.6 + 0.125), 0.035, 0.05, 0.04, p.skin, ydeg)
    if p.mood == "angry":
        orb(P(0, hy - 0.07, lean * 1.6 + 0.11), 0.06, 0.015, 0.02, 0x5a1a1a, ydeg)
    elif p.mood == "happy" or p.pose == "client":
        orb(P(0, hy - 0.07, lean * 1.6 + 0.112), 0.07, 0.02, 0.02, 0x7a2a2a, ydeg)
    draw_hair(p, P, hy, lean * 1.6 + 0.01, ydeg)
    # arms
    for sd in (1, -1):
        sh = P(sd * 0.22 * w, chest + 0.09, lean)
        if p.pose == "client" and sd == 1:
            elbow = P(0.36 * w, 0.75, 0.02)
            wrist = P(0.36 * w + 0.5, 0.75, 0.02)
        elif p.pose == "work":
            elbow = P(sd * 0.25 * w, chest - 0.16, 0.18)
            wrist = P(sd * 0.12, chest - 0.2, 0.44)
        elif sitting:
            elbow = P(sd * 0.25 * w, chest - 0.24, 0.1)
            wrist = P(sd * 0.15, hip_y + 0.08, 0.34)
        else:
            a = -swing * sd * 0.7
            elbow = P(sd * 0.25 * w, chest - 0.28 * h * math.cos(a), 0.28 * h * math.sin(a))
            fw = P(0, 0, 0.26 * h * math.sin(a + 0.3))
            wrist = (elbow[0] + fw[0] - p.x, elbow[1] - 0.26 * h * math.cos(a + 0.3), elbow[2] + fw[2] - p.z)
        orb(sh, 0.14 * w, 0.14, 0.14, p.shirt)
        limb(sh, elbow, 0.058 * w, p.shirt)
        orb(elbow, 0.1 * w, 0.1, 0.1 * w, p.skin)
        if sd == 1 and p.canvas:
            if p.pose == "client":
                face = (0.0, 1.0, 0.0)
            else:
                face = vsub(P(1.0, 0, 0.6), (p.x, 0, p.z))
            tube(elbow[0], elbow[1], elbow[2], wrist[0], wrist[1], wrist[2], 0.047 * w, 0xffffff, p.canvas,
                 face[0], face[1], face[2])
        else:
            limb(elbow, wrist, 0.047 * w, p.skin)
        orb(wrist, 0.1, 0.1, 0.1, p.skin)


def draw_hair(p, P, hy, fz, ydeg):
    st = p.style
    if st == 3:
        return
    if st == 4:
        orb(P(0, hy + 0.1, fz - 0.01), 0.05, 0.17, 0.26, p.hair, ydeg)
        return
    if st == 5:
        orb(P(0, hy + 0.06, fz - 0.03), 0.3, 0.29, 0.3, p.hair, ydeg)
        return
    orb(P(0, hy + 0.05, fz - 0.02), 0.228, 0.2, 0.25, p.hair, ydeg)
    if st == 1:
        orb(P(0, hy - 0.08, fz - 0.07), 0.23, 0.34, 0.13, p.hair, ydeg)
    elif st == 2:
        orb(P(0, hy + 0.14, fz - 0.09), 0.11, 0.11, 0.11, p.hair, ydeg)


# ---------------------------------------------------------------- the shop
def build_layout():
    L = E()
    if g.level == 0:
        L.w = 8.0
        L.d = 6.0
        L.door = (4.0, 1.6)
        L.cam = (0.4, 6.1, 7.4, 0.4, 0.55, -0.35, 50)
        L.slots = []
        for row in range(2):
            for k in range(3):
                L.slots.append((-3.3 + k * 0.92, 2.05 - row * 0.78))
        L.browse = (-2.4, -2.05)
        L.seats = [(-3.5, -0.9 + k * 0.9) for k in range(4)]
        L.stations = [(0.9, -1.7), (3.0, -1.7)]
        L.counter = (3.45, 2.65)
        L.aisle = (0.6, 1.0)
    else:
        L.w = 12.0
        L.d = 8.0
        L.door = (6.0, 2.5)
        L.cam = (0.4, 8.4, 10.2, 0.4, 0.4, -0.6, 50)
        L.slots = []
        for row in range(2):
            for k in range(5):
                L.slots.append((-5.3 + k * 0.92, 2.05 - row * 0.78))
        L.browse = (-3.5, -3.0)
        L.seats = [(-5.5, -1.9 + k * 0.85) for k in range(6)]
        L.stations = [(-0.8, -2.7), (1.0, -2.7), (2.8, -2.7), (4.6, -2.7)]
        L.counter = (5.45, 3.55)
        L.aisle = (0.4, 1.6)
    g.L = L
    old = g.stations if hasattr(g, "stations") else []
    g.stations = []
    for k in range(len(L.stations)):
        st = E()
        st.x, st.z = L.stations[k]
        st.artist = ME if k == 0 else None
        st.client = None
        st.prog = 0.0
        st.dur = 1.0
        st.cells = []
        st.done = 0
        g.stations.append(st)
    # artists keep their jobs when the shop moves
    k = 1
    for st in old:
        if st.artist is not None and st.artist != ME and k < len(g.stations):
            g.stations[k].artist = st.artist
            k += 1
    g.seat_used = [None] * len(L.seats)


def new_artist():
    a = E()
    new_look(a)
    a.shirt = pick([0x1a1a1e, 0x2a2a30, 0x3a1a22, 0x22302a])
    a.pants = pick([0x1a1a1e, 0x2a2a2a, 0x22283a])
    top = clamp(1 + int(g.rep), 2, 5)
    a.skill = 1 + int(rnd(top))
    a.speed = 0.8 + rnd(0.5)
    a.wage = 25 + a.skill * 18 + int(a.speed * 10)
    a.fee = a.wage * 2
    a.x = 0.0
    a.z = 0.0
    a.yaw = 0.0
    a.pose = "sit"
    a.phase = 0.0
    a.canvas = None
    a.mood = ""
    return a


def free_seat():
    for k in range(len(g.seat_used)):
        if g.seat_used[k] is None:
            return k
    return -1


def walk_to(p, pts):
    p.path = list(pts)
    p.pose = "walk"


def spawn_customer():
    p = new_person()
    L = g.L
    p.x = L.door[0] + 1.6
    p.z = L.door[1]
    p.yaw = -math.pi / 2
    p.state = "enter"
    walk_to(p, [(L.door[0] - 0.7, L.door[1]), L.aisle, (L.browse[0] + rnd(1.2) - 0.6, L.browse[1] + rnd(0.3))])
    g.people.append(p)
    sfx("bell", 0.6)


def choose_design(p):
    wall = on_wall()
    if not wall:
        return None
    fav = pick(THEMES)
    best = None
    total = 0.0
    weights = []
    for d in wall:
        wgt = 1.0
        if d.theme == fav:
            wgt += 2.0
        if d.theme == g.trend:
            wgt += 3.0
        if d.own:
            wgt += 0.6
        weights.append(wgt)
        total += wgt
    r = rnd(total)
    for k in range(len(wall)):
        r -= weights[k]
        if r <= 0:
            return wall[k]
    return wall[-1]


def assign(p, st):
    p.state = "to_chair"
    p.station = st
    st.client = p
    if p.seat >= 0:
        g.seat_used[p.seat] = None
        p.seat = -1
    p.canvas = alloc_canvas(p)
    walk_to(p, [(p.x + 0.6, p.z), (st.x, st.z + 0.9), (st.x, st.z + 0.05)])
    g.sel = None
    sfx("click")


def alloc_canvas(p):
    for k in range(len(g.canvas_used)):
        if not g.canvas_used[k]:
            g.canvas_used[k] = True
            name = "arm" + str(k)
            canvas(name, CAN, CAN, p.skin)
            return name
    g.canvas_used.append(True)
    name = "arm" + str(len(g.canvas_used) - 1)
    canvas(name, CAN, CAN, p.skin)
    return name


def release_canvas(p):
    if p.canvas:
        k = int(p.canvas[3:])
        g.canvas_used[k] = False
        p.canvas = None


def start_artist_job(st):
    p = st.client
    a = st.artist
    d = p.design
    st.prog = 0.0
    st.dur = (12 + d.nline * 0.035 + d.nfill * 0.012) / a.speed
    jit = (5 - a.skill) * 0.4
    cells = []
    for i in range(4096):
        if d.line[i]:
            cells.append((i, 1))
    for i in range(4096):
        if d.fill[i] and not d.line[i]:
            cells.append((i, d.fill[i]))
    # colors go in first and the lines on top, but it reads better to watch them line first
    st.cells = cells
    st.jit = jit
    st.done = 0
    st.quality = clamp(0.4 + 0.11 * a.skill + rnd(0.16) - 0.08, 0.2, 0.98)


def paint_cells(st, upto):
    p = st.client
    while st.done < upto:
        i, ink = st.cells[st.done]
        c = i % 64
        r = i // 64
        x = 96 + c + 0.5 + (rnd(2) - 1) * st.jit
        y = 159 - r + 0.5 + (rnd(2) - 1) * st.jit
        paint(p.canvas, x, y, 0.75, INKS[ink])
        st.done += 1


def pay_for(p, q, by_me):
    d = p.design
    base = p.price
    pay = int(base * (0.35 + 0.8 * q))
    tip = 0
    if q > 0.72:
        tip = int(base * 0.3 * (q - 0.72) / 0.28 * (0.6 + g.rep * 0.15))
    g.money += pay + tip
    g.stats.earned += pay
    g.stats.tips += tip
    g.stats.served += 1
    d.sold += 1
    g.rep = clamp(g.rep + (q - 0.5) * 0.32, 0.0, 5.0)
    p.mood = "happy" if q >= 0.6 else ("angry" if q < 0.35 else "")
    who = "YOU" if by_me else p.station.artist.name
    say(p.name + ": " + d.name + " BY " + who + "  " + grade(q) + "  +" + money_str(pay + tip),
        0x9affb0 if q >= 0.6 else 0xffc46a)
    sfx("cash", 0.7)
    return pay, tip


def grade(q):
    if q >= 0.9:
        return "S"
    if q >= 0.78:
        return "A"
    if q >= 0.62:
        return "B"
    if q >= 0.45:
        return "C"
    return "D"


def send_home(p):
    L = g.L
    if p.seat >= 0:
        g.seat_used[p.seat] = None
        p.seat = -1
    if p.station is not None:
        p.station.client = None
        p.station = None
    p.state = "leave"
    walk_to(p, [(p.x + 0.4, p.z + 0.8), L.aisle, (L.door[0] - 0.7, L.door[1]), (L.door[0] + 1.8, L.door[1])])


def update_people(dt):
    L = g.L
    for p in g.people:
        if p.mood_t > 0:
            p.mood_t -= dt
            if p.mood_t <= 0 and p.state != "leave":
                p.mood = ""
        if p.path:
            tx, tz = p.path[0]
            dx = tx - p.x
            dz = tz - p.z
            dist = math.sqrt(dx * dx + dz * dz)
            step = 1.5 * dt
            if dist <= step:
                p.x = tx
                p.z = tz
                p.path.pop(0)
            else:
                p.x += dx / dist * step
                p.z += dz / dist * step
                want = math.atan2(dx, dz)
                diff = (want - p.yaw + math.pi) % (2 * math.pi) - math.pi
                p.yaw += clamp(diff, -8 * dt, 8 * dt)
            p.phase += dt * 9
            if not p.path:
                p.pose = "stand"
                arrive(p)
            continue
        if p.state == "browse":
            p.timer -= dt
            p.yaw = math.pi
            if p.timer <= 0:
                d = choose_design(p)
                k = free_seat()
                if d is None:
                    p.mood = "angry"
                    say(p.name + " LEFT: NOTHING ON THE WALL", 0xff8a7a)
                    send_home(p)
                elif k < 0:
                    p.mood = "angry"
                    g.rep = clamp(g.rep - 0.05, 0, 5)
                    say(p.name + " LEFT: NO SEATS", 0xff8a7a)
                    send_home(p)
                else:
                    p.design = d
                    p.price = sale_price(d)
                    p.seat = k
                    g.seat_used[k] = p
                    sx, sz = L.seats[k]
                    p.state = "to_seat"
                    walk_to(p, [(sx + 0.9, sz), (sx + 0.1, sz)])
        elif p.state == "wait":
            p.patience -= dt / p.wait_max
            if p.patience <= 0:
                p.mood = "angry"
                g.rep = clamp(g.rep - 0.15, 0, 5)
                g.stats.walkouts += 1
                say(p.name + " GOT TIRED OF WAITING", 0xff8a7a)
                sfx("angry", 0.6)
                if g.sel is p:
                    g.sel = None
                send_home(p)
    g.people = [p for p in g.people if p.state != "gone"]


def arrive(p):
    if p.state == "enter":
        p.state = "browse"
        p.timer = 2.0 + rnd(1.5)
    elif p.state == "to_seat":
        p.state = "wait"
        p.pose = "sit"
        p.yaw = math.pi / 2
    elif p.state == "to_chair":
        p.state = "in_chair"
        p.pose = "client"
        p.yaw = 0.0
        st = p.station
        if st.artist == ME:
            say(p.name + " IS IN YOUR CHAIR", 0xffd27a)
            sfx("pop", 0.6)
        else:
            start_artist_job(st)
    elif p.state == "leave":
        p.state = "gone"
        release_canvas(p)


def update_stations(dt):
    for st in g.stations:
        p = st.client
        if p is None or p.state != "in_chair" or st.artist == ME or st.artist is None:
            continue
        st.prog += dt / st.dur
        paint_cells(st, int(min(1.0, st.prog) * len(st.cells)))
        if st.prog >= 1:
            pay_for(p, st.quality, False)
            p.mood_t = 4
            send_home(p)


def day_running():
    return g.clock < 1.0


def update_day(dt):
    g.clock += dt / DAY_LEN
    for m in g.msgs:
        m[1] -= dt
    g.msgs = [m for m in g.msgs if m[1] > 0]
    if g.clock < 0.9:
        g.spawn_t -= dt
        if g.spawn_t <= 0:
            spawn_customer()
            busy = len(g.stations)
            g.spawn_t = (40.0 / (0.6 + g.rep * 0.3)) * (2.4 / (1 + busy * 0.7)) * (0.7 + rnd(0.6))
    if g.clock >= 1.0 and not g.closed:
        g.closed = True
        say("CLOSING TIME", 0xffd27a)
        for p in g.people:
            if p.state in ("enter", "browse", "to_seat", "wait"):
                send_home(p)
    update_people(dt)
    update_stations(dt)
    if g.closed and not g.people and g.view == "shop" and g.tat is None:
        start_evening()


# ---------------------------------------------------------------- first person: walking the shop
EYE = 1.62
WALK = 2.3
SENS = 0.0045   # radians per pixel
REACH = 3.6


def solids():
    L = g.L
    out = []
    bx = L.seats[0][0] - 0.05
    out.append((bx - 0.32, L.seats[0][1] - 0.5, bx + 0.32, L.seats[-1][1] + 0.5))
    cx, cz = L.counter
    out.append((cx - 0.5, cz - 0.45, cx + 0.5, cz + 0.45))
    for st in g.stations:
        out.append((st.x - 1.35, st.z - 1.0, st.x + 0.5, st.z + 0.4))
    for px, pz in ((-L.w / 2 + 0.4, -L.d / 2 + 0.4), (L.w / 2 - 0.4, -L.d / 2 + 0.4)):
        out.append((px - 0.35, pz - 0.35, px + 0.35, pz + 0.35))
    return out


def blocked(x, z):
    L = g.L
    r = 0.25
    if x < -L.w / 2 + r or x > L.w / 2 - r or z < -L.d / 2 + r or z > L.d / 2 - r:
        return True
    for x0, z0, x1, z1 in g.solid:
        if x > x0 - r and x < x1 + r and z > z0 - r and z < z1 + r:
            return True
    return False


def stand_by(st):
    # where you get up to when you leave your chair, facing out into the room
    g.px = st.x - 0.4
    g.pz = st.z + 1.0
    g.yaw = math.pi
    g.pitch = -0.15


def fwd():
    cp = math.cos(g.pitch)
    return (math.sin(g.yaw) * cp, math.sin(g.pitch), -math.cos(g.yaw) * cp)


def fp_cam():
    f = fwd()
    bob = math.sin(g.bob) * 0.025
    return (g.px, EYE + bob, g.pz, g.px + f[0], EYE + bob + f[1], g.pz + f[2], 70)


def ray_point(o, f, pt, rad):
    d = vsub(pt, o)
    along = vdot(d, f)
    if along < 0.2 or along > REACH:
        return None
    off = vsub(d, vmul(f, along))
    if vdot(off, off) > rad * rad:
        return None
    return along


def my_station():
    return g.stations[0]


def free_artists():
    out = []
    for st in g.stations:
        if st.artist not in (None, ME) and st.client is None:
            out.append(st)
    return out


def update_look():
    o = (g.px, EYE, g.pz)
    f = fwd()
    best = None
    bd = 99.0
    for p in g.people:
        if p.state in ("gone", "leave"):
            continue
        y = 0.95 if p.pose in ("sit", "client") else 1.25
        a = ray_point(o, f, (p.x, y, p.z), 0.42)
        if a is not None and a < bd:
            bd = a
            best = ("person", p)
    for st in g.stations:
        a = ray_point(o, f, (st.x - 0.4, 0.65, st.z - 0.3), 0.7)
        if a is not None and a + 0.3 < bd:
            bd = a + 0.3
            best = ("station", st)
    # the flash wall: where the look meets the back wall
    wz = -g.L.d / 2 + 0.05
    if f[2] < -0.05:
        s = (wz - o[2]) / f[2]
        if s < REACH + 1.0 and s < bd:
            hx = o[0] + f[0] * s
            hy = o[1] + f[1] * s
            wall = on_wall()
            for k in range(len(g.L.slots)):
                sx, sy = g.L.slots[k]
                if abs(hx - sx) < 0.36 and abs(hy - sy) < 0.34:
                    best = ("flash", wall[k] if k < len(wall) else None)
                    bd = s
    g.look = best
    g.sel = best[1] if best is not None and best[0] == "person" and best[1].state == "wait" else None


def sit_down():
    st = my_station()
    p = st.client
    if g.tat is not None:
        g.view = "tattoo"
        mouse_lock(False)
        return True
    if p is not None and p.state == "in_chair":
        start_tattoo(p)
        return True
    return False


def update_walk(dt):
    if keyp("tab") and g.tat is not None:
        sit_down()
        return
    locked = mouse_locked()
    if not locked and mouse_btnp(0) and not g.auto:
        mouse_lock()
        return
    if locked:
        g.yaw += mouse_dx() * SENS
        g.pitch = clamp(g.pitch - mouse_dy() * SENS, -1.1, 0.9)
    if key("q"):
        g.yaw -= 2.2 * dt
    if key("e"):
        g.yaw += 2.2 * dt
    fx = math.sin(g.yaw)
    fz = -math.cos(g.yaw)
    rx = -fz
    rz = fx
    mx = 0.0
    mz = 0.0
    if btn(2):
        mx += fx
        mz += fz
    if btn(3):
        mx -= fx
        mz -= fz
    if btn(1):
        mx += rx
        mz += rz
    if btn(0):
        mx -= rx
        mz -= rz
    n = math.sqrt(mx * mx + mz * mz)
    if n > 0:
        sp = WALK * dt / n
        if not blocked(g.px + mx * sp, g.pz):
            g.px += mx * sp
        if not blocked(g.px, g.pz + mz * sp):
            g.pz += mz * sp
        g.bob += dt * 9
    update_look()
    lk = g.look
    if lk is None:
        return
    kind, obj = lk
    clicked = locked and mouse_btnp(0)
    if kind == "person" and obj.state == "wait":
        mine = my_station()
        if clicked and mine.client is None and g.tat is None:
            assign(obj, mine)
            say(obj.name + " HEADS FOR YOUR CHAIR", 0xffd27a)
            return
        arts = free_artists()
        for k in range(len(arts)):
            if keyp(str(k + 1)):
                assign(obj, arts[k])
                say(obj.name + " GOES TO " + arts[k].artist.name, 0xc8b8d8)
                return
    elif kind == "station" and obj is my_station() and clicked:
        sit_down()
    elif kind == "person" and obj.state == "in_chair" and obj.station is my_station() and clicked:
        sit_down()


# ---------------------------------------------------------------- tattooing
def start_tattoo(p):
    t = E()
    t.client = p
    t.design = p.design
    t.canvas = p.canvas
    t.grid = [0] * (GRID * GRID)
    d = p.design
    t.inks = [1] + [c for c in d.colors if c != 1]
    t.tool = 0
    t.last = None
    t.dwell = 0.0
    t.pain = 0.0
    t.fl_t = 0.0
    t.fl_d = (0.0, 0.0)
    t.blow = 0.0
    t.far = 0
    t.warn = ""
    t.warn_t = 0.0
    t.inked = 0
    t.result = None
    t.time = 0.0
    t.buzz = False
    # the stencil, and the scoring masks in grid coordinates
    t.line = []
    t.near_line = [False] * (GRID * GRID)
    t.fills = {}
    t.near_fill = {}
    for i in range(4096):
        c = i % 64
        r = i // 64
        gi = (95 - r) * GRID + 32 + c
        if d.line[i]:
            t.line.append(gi)
            paint(t.canvas, 96 + c + 0.5, 159 - r + 0.5, 0.5, STENCIL)
            mark(t.near_line, gi, 2)
        elif d.fill[i]:
            k = d.fill[i]
            if k not in t.fills:
                t.fills[k] = []
                t.near_fill[k] = [False] * (GRID * GRID)
            t.fills[k].append(gi)
            mark(t.near_fill[k], gi, 2)
    g.tat = t
    g.view = "tattoo"
    mouse_lock(False)
    if g.sel is p:
        g.sel = None


def mark(lst, gi, r):
    gx = gi % GRID
    gy = gi // GRID
    for y in range(max(0, gy - r), min(GRID, gy + r + 1)):
        row = y * GRID
        for x in range(max(0, gx - r), min(GRID, gx + r + 1)):
            lst[row + x] = True


def arm_offset():
    t = g.tat
    if t is None or t.fl_t <= 0:
        return (0.0, 0.0)
    k = math.sin(math.pi * (1 - t.fl_t / 0.45))
    return (t.fl_d[0] * k, t.fl_d[1] * k)


def arm_hit():
    # where the mouse ray meets the forearm, as canvas pixels (and the world point)
    o, d = mouse_ray()
    off = arm_offset()
    cy = ARM_A[1] + off[0]
    cz = ARM_A[2] + off[1]
    oy = o[1] - cy
    oz = o[2] - cz
    a = d[1] * d[1] + d[2] * d[2]
    b = 2 * (oy * d[1] + oz * d[2])
    c = oy * oy + oz * oz - ARM_R * ARM_R
    disc = b * b - 4 * a * c
    if a < 1e-9 or disc < 0:
        return None
    s = (-b - math.sqrt(disc)) / (2 * a)
    if s < 0:
        return None
    px = o[0] + d[0] * s
    py = o[1] + d[1] * s
    pz = o[2] + d[2] * s
    u = (px - ARM_A[0]) / (ARM_B[0] - ARM_A[0])
    if u < 0.02 or u > 0.98:
        return None
    # face = up, side = face x axis = (0, 0, -1)
    ang = math.atan2(-(pz - cz), py - cy)
    v = 0.5 + ang / (2 * math.pi)
    return (u * CAN, v * CAN, (px, py, pz))


def ink_dot(t, x, y, r, ink, alpha=0xff):
    col = INKS[ink]
    if alpha < 0xff:
        col = col | (alpha << 24)
    paint(t.canvas, x, y, r, col)
    rr = max(r * r, 0.25)
    hit_far = False
    for cy in range(int(y - r), int(y + r) + 1):
        gy = cy - GRID0
        for cx in range(int(x - r), int(x + r) + 1):
            dx = cx + 0.5 - x
            dy = cy + 0.5 - y
            if dx * dx + dy * dy > rr:
                continue
            gx = cx - GRID0
            if 0 <= gx < GRID and 0 <= gy < GRID:
                t.grid[gy * GRID + gx] = ink
            else:
                hit_far = True
    if hit_far:
        t.far += 1


def update_tattoo(dt):
    t = g.tat
    if t.result is not None:
        if t.buzz:
            t.buzz = False
            music(None)
        return
    t.time += dt
    if t.fl_t > 0:
        t.fl_t -= dt
    if t.warn_t > 0:
        t.warn_t -= dt
    # inks
    for k in range(len(t.inks)):
        if keyp(str(k + 1)):
            t.tool = k
            sfx("pop", 0.6)
    wh = mouse_wheel()
    if wh != 0:
        t.tool = (t.tool + (1 if wh < 0 else -1)) % len(t.inks)
        sfx("pop", 0.6)
    if keyp("enter"):
        finish_tattoo()
        return
    if g.drag is not None:
        g.drag[2] += dt
        k = min(1.0, g.drag[2] / 1.2)
        g.fake = (g.drag[0][0] + (g.drag[1][0] - g.drag[0][0]) * k, g.drag[0][1] + (g.drag[1][1] - g.drag[0][1]) * k)
        g.fake_down = k < 1.0
    held = (mouse_btn(0) or g.fake_down) and not over_hud()
    hit = arm_hit() if held else None
    inking = held and hit is not None
    if inking != t.buzz:
        t.buzz = inking
        music("buzz", 0.5) if inking else music(None)
    if not inking:
        t.last = None
        t.dwell = 0.0
        t.pain = max(0.0, t.pain - dt * 7)
        return
    ink = t.inks[t.tool]
    r = 1.0 if ink == 1 and t.tool == 0 else 2.4
    x, y = hit[0], hit[1]
    if t.last is None:
        pts = [(x, y)]
        dist = 0.0
    else:
        lx, ly = t.last
        dist = math.sqrt((x - lx) ** 2 + (y - ly) ** 2)
        n = int(min(200, dist * 2)) + 1
        pts = [(lx + (x - lx) * k / n, ly + (y - ly) * k / n) for k in range(1, n + 1)]
    speed = dist / max(dt, 0.001)
    jit = 0.0
    if speed > 230:
        jit = min(2.6, (speed - 230) / 110)
        t.warn = "TOO FAST"
        t.warn_t = 0.4
    for px, py in pts:
        jx = (rnd(2) - 1) * jit
        jy = (rnd(2) - 1) * jit
        ink_dot(t, px + jx, py + jy, r, ink)
        t.inked += 1
    # holding still puts too much ink in one spot
    if dist < 0.35:
        t.dwell += dt
    else:
        t.dwell = max(0.0, t.dwell - dt * 3)
    if t.dwell > 0.5:
        spread = min(3.5, (t.dwell - 0.5) * 5)
        ink_dot(t, x + rnd(2) - 1, y + rnd(2) - 1, r + spread, ink, 0x50)
        t.blow += dt
        t.warn = "BLOWOUT"
        t.warn_t = 0.4
    t.last = (x, y)
    # it hurts
    t.pain += dt * 9 / t.client.toughness + (dt * 12 if t.dwell > 0.5 else 0)
    if t.pain > 60 and t.fl_t <= 0 and rnd() < dt * (0.4 + (t.pain - 60) / 40):
        t.fl_t = 0.45
        t.fl_d = ((rnd(2) - 1) * 0.04, (rnd(2) - 1) * 0.07)
        t.warn = "OUCH! THEY FLINCHED"
        t.warn_t = 0.8
        sfx("ouch", 0.7)
    if t.pain >= 100:
        t.pain = 72
        t.fl_t = 0.45
        t.fl_d = ((rnd(2) - 1) * 0.05, (rnd(2) - 1) * 0.12)
        t.warn = "THEY PULLED AWAY!"
        t.warn_t = 1.0
        sfx("ouch", 1.0)


def score_tattoo(t):
    grid = t.grid
    L = len(t.line)
    hit = 0
    for gi in t.line:
        if grid[gi] == 1:
            hit += 1
    line_s = hit / max(1, L)
    fill_total = 0
    fill_ok = 0
    for k in t.fills:
        for gi in t.fills[k]:
            fill_total += 1
            if grid[gi] == k or (k != 1 and grid[gi] == 1 and t.near_line[gi]):
                fill_ok += 1
    fill_s = fill_ok / fill_total if fill_total else 1.0
    stray = 0
    for gi in range(GRID * GRID):
        v = grid[gi]
        if v == 0:
            continue
        if v == 1 and (t.near_line[gi] or (1 in t.near_fill and t.near_fill[1][gi])):
            continue
        if v != 1 and v in t.near_fill and t.near_fill[v][gi]:
            continue
        stray += 1
    stray += t.far * 2
    size = L + fill_total
    stray_pen = min(0.6, stray / max(1, size) * 1.6)
    blow_pen = min(0.3, t.blow * 0.06)
    if fill_total:
        q = 0.5 * line_s + 0.5 * fill_s
    else:
        q = line_s
    q = clamp(q - stray_pen - blow_pen, 0.0, 1.0)
    return q, line_s, fill_s, stray_pen, blow_pen


def finish_tattoo():
    t = g.tat
    if t.result is not None:
        return
    q, ls, fs, sp, bp = score_tattoo(t)
    pay, tip = pay_for(t.client, q, True)
    t.result = (q, ls, fs, sp, bp, pay, tip)
    sfx("done", 0.8)
    if t.buzz:
        t.buzz = False
        music(None)


def leave_tattoo():
    t = g.tat
    p = t.client
    p.mood_t = 4
    send_home(p)
    g.tat = None
    back_to_floor()


def back_to_floor():
    g.view = "shop"
    music("radio", 0.25)
    stand_by(my_station())
    if not g.auto and not TEST:
        mouse_lock()


def over_hud():
    mx, my = mpos()
    if mx < 84 and my < 96:
        return True
    if mx > 286 and my < 30 + 18 * len(g.tat.inks):
        return True
    if my > 214:
        return True
    return False


# ---------------------------------------------------------------- evening: money, flash, staff, the shop
def start_evening():
    g.mode = "evening"
    g.tab = "SUMMARY"
    mouse_lock(False)
    wages = 0
    for st in g.stations:
        if st.artist is not None and st.artist != ME:
            wages += st.artist.wage
    g.stats.rent = RENT[g.level]
    g.stats.wages = wages
    g.money -= RENT[g.level] + wages
    g.cands = [new_artist() for k in range(3)]
    if g.money < -400:
        g.broke = True
    music(None)


def next_day():
    g.day += 1
    g.mode = "day"
    g.view = "shop"
    g.clock = 0.0
    g.closed = False
    g.spawn_t = 3.0
    g.people = []
    g.sel = None
    g.tat = None
    g.seat_used = [None] * len(g.L.seats)
    for st in g.stations:
        st.client = None
    g.solid = solids()
    stand_by(my_station())
    g.yaw = -math.pi * 0.6
    g.bob = 0.0
    g.look = None
    for k in range(len(g.canvas_used)):
        g.canvas_used[k] = False
    s = E()
    s.served = 0
    s.earned = 0
    s.tips = 0
    s.walkouts = 0
    s.rent = 0
    s.wages = 0
    g.stats = s
    if g.day % 2 == 1 or g.trend is None:
        old = g.trend
        while g.trend == old:
            g.trend = pick(THEMES)
        say("TRENDING TODAY: " + g.trend, 0xffd27a)
    music("radio", 0.25)


def new_game():
    g.money = 300
    g.rep = 1.0
    g.day = 0
    g.level = 0
    g.trend = None
    g.owned = []
    g.tex_n = 0
    g.msgs = []
    g.canvas_used = []
    g.broke = False
    g.stations = []
    for name in STARTERS:
        d = finish_design(BUILDERS[name]())
        d.wall = True
        g.owned.append(d)
    g.catalog = {}
    build_layout()
    next_day()


# ---------------------------------------------------------------- the flash editor
def open_editor():
    g.mode = "editor"
    e = E()
    e.d = blank("FLASH " + str(len([d for d in g.owned if d.own]) + 1), "BOLD")
    e.d.own = True
    e.tool = "PEN"
    e.col = 2
    e.last = None
    e.name = ""
    canvas("edit", 64, 64, PAPER)
    g.ed = e


def ed_cell():
    mx = mouse_x() - 10
    my = mouse_y() - 22
    if 0 <= mx < 192 and 0 <= my < 192:
        return (mx // 3, my // 3)
    return None


def ed_set(e, x, y):
    i = y * 64 + x
    d = e.d
    if e.tool == "PEN":
        d.line[i] = 1
        paint("edit", x + 0.5, y + 0.5, 0.5, INKS[1])
    else:
        d.line[i] = 0
        d.fill[i] = 0
        paint("edit", x + 0.5, y + 0.5, 0.5, PAPER)


def ed_fill(e, x, y):
    d = e.d
    i = y * 64 + x
    if d.line[i]:
        return
    old = d.fill[i]
    new = e.col
    if old == new:
        return
    todo = [i]
    d.fill[i] = new
    while todo:
        j = todo.pop()
        paint("edit", j % 64 + 0.5, j // 64 + 0.5, 0.5, INKS[new])
        jx = j % 64
        for k in (j - 1, j + 1, j - 64, j + 64):
            if k < 0 or k >= 4096:
                continue
            if (k == j - 1 and jx == 0) or (k == j + 1 and jx == 63):
                continue
            if not d.line[k] and d.fill[k] == old:
                d.fill[k] = new
                todo.append(k)


def update_editor():
    e = g.ed
    for ch in key_chars():
        if ch.upper() in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 " and len(e.name) < 10:
            e.name += ch.upper()
    if keyp("backspace") and e.name:
        e.name = e.name[:-1]
    c = ed_cell()
    if mouse_btn(0) and c is not None:
        if e.tool == "FILL":
            if mouse_btnp(0):
                ed_fill(e, c[0], c[1])
                sfx("pop", 0.5)
        else:
            if e.last is None:
                ed_set(e, c[0], c[1])
            else:
                lx, ly = e.last
                n = max(abs(c[0] - lx), abs(c[1] - ly))
                for k in range(1, n + 1):
                    ed_set(e, int(lx + (c[0] - lx) * k / n + 0.5), int(ly + (c[1] - ly) * k / n + 0.5))
            e.last = c
    else:
        e.last = None


def save_flash():
    e = g.ed
    d = e.d
    if e.name.strip():
        d.name = e.name.strip()
    finish_design(d)
    d.wall = len(on_wall()) < wall_slots()
    g.owned.append(d)
    g.mode = "evening"
    g.tab = "FLASH"
    say("NEW FLASH: " + d.name + ("" if d.wall else " (WALL FULL)"), 0x9affb0)
    sfx("done", 0.7)


# ---------------------------------------------------------------- loop
def _init():
    psx(0, 0)
    g.mode = "title"
    g.title_t = 0.0
    g.tat = None
    g.sel = None
    g.view = "shop"
    g.level = 0
    g.cam = (0, 0, 0, 0, 0, -1, 50)
    new_game()
    g.mode = "title"
    music(None)
    if TEST:
        run_test()


def run_test():
    kind = TEST[0]
    if kind in ("shop", "big"):
        g.mode = "day"
        if kind == "big":
            g.level = 1
            g.money = 3000
            build_layout()
            next_day()
        for k in range(2 if kind == "shop" else 4):
            a = new_artist()
            if k + 1 < len(g.stations):
                g.stations[k + 1].artist = a
        for k in range(7):
            spawn_customer()
            p = g.people[-1]
            p.path = []
            if k < 3:
                p.design = choose_design(p)
                p.price = sale_price(p.design)
                p.seat = k
                g.seat_used[k] = p
                p.x, p.z = g.L.seats[k]
                p.x += 0.1
                arrive_as(p, "to_seat")
            elif k < 3 + len(g.stations) - 1:
                st = g.stations[k - 2]
                p.design = choose_design(p)
                p.price = sale_price(p.design)
                assign(p, st)
                p.path = []
                p.x, p.z = st.x, st.z + 0.05
                arrive_as(p, "to_chair")
                st.prog = 0.5
                paint_cells(st, len(st.cells) // 2)
                st.prog = 0.5
            elif k == 5:
                p.x, p.z = g.L.browse
                arrive_as(p, "enter")
            else:
                p.x, p.z = g.L.aisle
                p.pose = "walk"
                p.phase = 1.2
                p.state = "leave"
                p.canvas = alloc_canvas(p)
                d = get_design("STAR")
                for i in range(4096):
                    if d.line[i] or d.fill[i]:
                        paint(p.canvas, 96 + i % 64 + 0.5, 159 - i // 64 + 0.5, 0.75, INKS[1 if d.line[i] else d.fill[i]])
                p.path = [(g.L.door[0] + 2, g.L.door[1])]
        if len(TEST) > 1:
            g.px, g.pz = TEST[1], TEST[2]
            g.yaw = TEST[3] * math.pi / 180
            g.pitch = TEST[4] * math.pi / 180
        update_look()
    elif kind == "tattoo":
        g.mode = "day"
        p = new_person()
        p.design = get_design(TEST[1])
        p.price = sale_price(p.design)
        st = g.stations[0]
        assign(p, st)
        p.path = []
        p.x, p.z = st.x, st.z + 0.05
        arrive_as(p, "to_chair")
        g.people.append(p)
        start_tattoo(p)
        if len(TEST) > 4:
            g.fake = TEST[4]
        frac = TEST[2] if len(TEST) > 2 else 0.0
        t = g.tat
        if frac > 0:
            d = t.design
            n = 0
            for i in range(4096):
                if (d.line[i] or d.fill[i]) and rnd() < frac:
                    ink = 1 if d.line[i] else d.fill[i]
                    ink_dot(t, 96 + i % 64 + 0.5, 159 - i // 64 + 0.5, 0.75, ink)
        if len(TEST) > 3 and TEST[3] == "done":
            finish_tattoo()
        if len(TEST) > 3 and TEST[3] == "pain":
            g.tat.pain = 96
            g.drag = [(118, 92), (200, 150), 0.0]
        if len(TEST) > 3 and TEST[3] == "drag":
            g.drag = [(118, 92), (200, 150), 0.0]
    elif kind == "auto":
        global DAY_LEN
        DAY_LEN = TEST[1]
        g.mode = "day"
        g.auto = True
        if len(TEST) < 3 or TEST[2]:
            g.stations[1].artist = new_artist()
        g.spawn_t = 0.5
    elif kind == "evening":
        g.mode = "day"
        g.stats.served = 4
        g.stats.earned = 312
        g.stats.tips = 40
        start_evening()
        g.tab = TEST[1] if len(TEST) > 1 else "SUMMARY"
        if len(TEST) > 2:
            for name, cost in CATALOG[:4]:
                g.owned.append(get_design(name))
    elif kind == "editor":
        open_editor()
        e = g.ed
        e.tool = "PEN"
        for k in range(400):
            a = k / 400 * 2 * math.pi
            ed_set(e, int(32 + math.cos(a) * 20), int(32 + math.sin(a) * 20))
        for k in range(30):
            ed_set(e, 20 + k, 32)
        e.col = 4
        e.tool = "FILL"
        ed_fill(e, 32, 25)
        e.col = 5
        ed_fill(e, 32, 40)
        e.name = "BLUE MOON"
        if len(TEST) > 1:
            save_flash()
            for d in g.owned:
                print("OWNED " + d.name + " wall=" + str(d.wall) + " price=" + str(d.price) + " own=" + str(d.own))


g.auto = False


def auto_play(dt):
    # testing: sends waiting people to free chairs and finishes your own jobs after a moment
    for p in g.people:
        if p.state == "wait":
            for st in reversed(g.stations):
                if st.client is None and st.artist is not None and not (st.artist == ME and g.tat is not None):
                    print("AUTO assign " + p.name + " " + p.design.name + " -> " + ("me" if st.artist == ME else st.artist.name))
                    assign(p, st)
                    break
    mine = my_station()
    if g.tat is None and mine.client is not None and mine.client.state == "in_chair":
        start_tattoo(mine.client)
    t = g.tat
    if t is not None:
        if t.result is None and t.time > 2.0:
            d = t.design
            for i in range(4096):
                if (d.line[i] or d.fill[i]) and rnd() < 0.8:
                    ink_dot(t, 96 + i % 64 + 0.5, 159 - i // 64 + 0.5, 0.75, 1 if d.line[i] else d.fill[i])
            finish_tattoo()
            print("AUTO my job " + d.name + " q=" + str(int(t.result[0] * 100)))
        elif t.result is not None:
            leave_tattoo()


def arrive_as(p, state):
    p.state = state
    p.path = []
    arrive(p)


def _update():
    dt = min(dt_(), 0.05)
    if g.mode == "title":
        g.title_t += dt
        if mouse_btnp(0) or keyp("enter"):
            sfx("bell")
            new_game()
            g.mode = "day"
        return
    if g.mode == "day":
        update_day(dt)
        if g.auto:
            for k in range(5):
                if g.mode == "day":
                    update_day(dt)
            auto_play(dt)
            if g.mode == "evening":
                s = g.stats
                print("AUTO evening served=" + str(s.served) + " earned=" + str(s.earned) + " tips=" + str(s.tips) + " walkouts=" + str(s.walkouts) + " money=" + str(g.money) + " rep=" + str(g.rep))
        if g.view == "tattoo" and g.tat is not None:
            if keyp("tab"):
                g.tat.buzz = False
                music(None)
                back_to_floor()
            else:
                update_tattoo(dt)
        else:
            update_walk(dt)
        return
    if g.mode == "editor":
        update_editor()


def dt_():
    return dt()


# ---------------------------------------------------------------- drawing: the shop
def floor_tex():
    if not g.has_floor:
        canvas("floor", 16, 16, 0xe8e2d4)
        for y in range(16):
            for x in range(16):
                if (x // 8 + y // 8) % 2 == 1:
                    paint("floor", x + 0.5, y + 0.5, 0.5, 0x1c1a1e)
        canvas("wallp", 16, 16, 0x5a1c24)
        for y in range(16):
            for x in range(16):
                if (x + y * 3) % 8 == 0:
                    paint("wallp", x + 0.5, y + 0.5, 0.5, 0x6e2630)
        g.has_floor = True


g.has_floor = False


def draw_room():
    L = g.L
    W = L.w
    D = L.d
    floor_tex()
    cls(0x0c0a0e)
    fog(0x0c0a0e, 30, 60)
    light(-0.35, -1, -0.45, 0.5)
    plane(0, 0, 0, W, D, 0xffffff, "floor", 1.0)
    cube(0, 1.6, -D / 2 - 0.05, W + 0.2, 3.2, 0.1, 0xffffff, 0, 0, 0, "wallp")
    cube(-W / 2 - 0.05, 1.6, 0, 0.1, 3.2, D, 0x3a2a30)
    dz = L.door[1]
    back = -D / 2
    front = D / 2
    cube(W / 2 + 0.05, 1.6, (back + dz - 0.55) / 2, 0.1, 3.2, dz - 0.55 - back, 0x3a2a30)
    cube(W / 2 + 0.05, 1.6, (front + dz + 0.55) / 2, 0.1, 3.2, front - dz - 0.55, 0x3a2a30)
    cube(W / 2 + 0.05, 2.6, dz, 0.1, 1.2, 1.1, 0x3a2a30)
    cube(W / 2 + 0.02, 1.0, dz, 0.06, 2.0, 1.1, 0x6a4a2a)
    cube(W / 2 - 0.4, 0.01, dz, 0.7, 0.02, 1.0, 0x3a6a5a)
    # baseboards
    cube(0, 0.06, -D / 2 + 0.02, W, 0.12, 0.04, 0x1a1418)
    if g.mode == "day":
        # first person only: the ceiling, the front wall with its window, hanging lamps
        H = 3.2
        cube(0, H + 0.05, 0, W + 0.2, 0.1, D + 0.2, 0x1c181e)
        wx0 = -W / 2 + 0.6
        wx1 = W / 2 - 1.6
        fz = D / 2 + 0.05
        cube(0, 0.45, fz, W + 0.2, 0.9, 0.1, 0x3a2a30)
        cube(0, (2.4 + H) / 2, fz, W + 0.2, H - 2.4, 0.1, 0x3a2a30)
        cube((-W / 2 + wx0) / 2 - 0.05, 1.65, fz, wx0 + W / 2 + 0.1, 1.5, 0.1, 0x3a2a30)
        cube((wx1 + W / 2) / 2 + 0.05, 1.65, fz, W / 2 - wx1 + 0.1, 1.5, 0.1, 0x3a2a30)
        cube((wx0 + wx1) / 2, 1.65, fz + 0.03, wx1 - wx0, 1.5, 0.04, 0xa8c8dc)
        for k in range(1, 4):
            xx = wx0 + (wx1 - wx0) * k / 4
            cube(xx, 1.65, fz - 0.02, 0.06, 1.5, 0.06, 0x2a1e22)
        cube((wx0 + wx1) / 2, 0.92, fz - 0.12, wx1 - wx0 + 0.1, 0.05, 0.25, 0x2a1e22)
        for lx in range(int(-W / 2) + 2, int(W / 2) - 1, 3):
            for lz in (-D / 4, D / 4):
                tube(lx, H, lz, lx, H - 0.7, lz, 0.01, 0x1a1a1e)
                cyl(lx, H - 0.78, lz, 0.16, 0.1, 0x2a2a30)
                orb((lx, H - 0.8, lz), 0.18, 0.12, 0.18, 0xfff2c8)
    # neon sign: INK
    nx = 0.8 if g.level == 0 else -0.6
    ny = 2.4
    nz = -D / 2 + 0.08
    pink = 0xff5ab4 if int(t() * 3) % 17 != 0 else 0x6a2a4a
    tube(nx, ny - 0.3, nz, nx, ny + 0.3, nz, 0.035, pink)
    tube(nx + 0.25, ny - 0.3, nz, nx + 0.25, ny + 0.3, nz, 0.035, pink)
    tube(nx + 0.25, ny + 0.3, nz, nx + 0.6, ny - 0.3, nz, 0.035, pink)
    tube(nx + 0.6, ny - 0.3, nz, nx + 0.6, ny + 0.3, nz, 0.035, pink)
    tube(nx + 0.85, ny - 0.3, nz, nx + 0.85, ny + 0.3, nz, 0.035, pink)
    tube(nx + 0.85, ny, nz, nx + 1.2, ny + 0.3, nz, 0.035, pink)
    tube(nx + 0.95, ny + 0.08, nz, nx + 1.2, ny - 0.3, nz, 0.035, pink)
    # flash wall
    wall = on_wall()
    for k in range(len(L.slots)):
        sx, sy = L.slots[k]
        cube(sx, sy, -D / 2 + 0.03, 0.72, 0.68, 0.03, 0x2a1a14)
        if k < len(wall):
            cube(sx, sy, -D / 2 + 0.05, 0.62, 0.6, 0.02, 0xffffff, 0, 0, 0, wall[k].tex)
    # bench
    bx = L.seats[0][0] - 0.05
    z0 = L.seats[0][1] - 0.45
    z1 = L.seats[-1][1] + 0.45
    cube(bx, 0.42, (z0 + z1) / 2, 0.5, 0.08, z1 - z0, 0x6a3a2a)
    cube(bx - 0.22, 0.8, (z0 + z1) / 2, 0.06, 0.7, z1 - z0, 0x5a2e22)
    for zz in (z0 + 0.1, z1 - 0.1):
        cube(bx, 0.2, zz, 0.44, 0.4, 0.06, 0x2a1a14)
    # counter and register
    cx, cz = L.counter
    cube(cx, 0.5, cz, 0.8, 1.0, 0.7, 0x3a2a24)
    cube(cx, 1.02, cz, 0.9, 0.05, 0.8, 0x1a1a1e)
    cube(cx + 0.1, 1.14, cz, 0.3, 0.2, 0.3, 0x2a2a2e)
    # plants
    for px, pz in ((-W / 2 + 0.4, -D / 2 + 0.4), (W / 2 - 0.4, -D / 2 + 0.4)):
        cyl(px, 0, pz, 0.18, 0.36, 0x8a4a2a)
        orb((px, 0.62, pz), 0.5, 0.5, 0.5, 0x2e6a3a)
        orb((px + 0.12, 0.85, pz + 0.05), 0.32, 0.36, 0.32, 0x3a8a4a)
    for st in g.stations:
        draw_station(st)


def draw_station(st):
    x = st.x
    z = st.z
    # client chair facing +z, armrest on their right (-x)
    cube(x, 0.42, z, 0.62, 0.1, 0.6, 0x1a1a1e)
    cube(x, 0.82, z - 0.3, 0.62, 0.7, 0.1, 0x1a1a1e)
    cyl(x, 0, z, 0.06, 0.38, 0x8a8a92)
    cube(x - 0.62, 0.66, z + 0.02, 0.62, 0.08, 0.24, 0x2a2a30)
    cyl(x - 0.62, 0, z + 0.02, 0.04, 0.62, 0x8a8a92)
    # artist stool behind the arm
    sx = x - 0.62
    sz = z - 0.66
    cyl(sx, 0, sz, 0.05, 0.42, 0x8a8a92)
    shape("cyl", sx, 0.46, sz, 0.36, 0.06, 0.36, 0x1a1a1e)
    # tray of inks
    tx = x - 1.15
    tz = z - 0.2
    cyl(tx, 0, tz, 0.03, 0.78, 0x8a8a92)
    cube(tx, 0.8, tz, 0.36, 0.03, 0.3, 0xaab0b8)
    for k in range(5):
        cyl(tx - 0.13 + k * 0.065, 0.815, tz + 0.05, 0.022, 0.04, INKS[k + 1])
    # lamp
    tube(x + 0.4, 0.0, z - 0.45, x + 0.4, 1.7, z - 0.45, 0.025, 0x2a2a2e)
    tube(x + 0.4, 1.7, z - 0.45, x - 0.4, 1.5, z - 0.1, 0.02, 0x2a2a2e)
    orb((x - 0.45, 1.44, z - 0.08), 0.2, 0.14, 0.2, 0xfff2c8)
    a = st.artist
    if a is not None:
        if a == ME:
            if g.mode == "day":
                return
            me = g.me
            if g.tat is not None and g.tat.client is st.client:
                me.x, me.z, me.yaw, me.pose = sx, sz, 0.0, "work"
            else:
                me.x, me.z, me.yaw, me.pose = sx + 0.1, sz + 0.05, 0.3, "stand"
            draw_person(me)
        else:
            a.x = sx
            a.z = sz
            a.yaw = 0.0
            a.pose = "work" if st.client is not None and st.client.state == "in_chair" else "sit"
            draw_person(a)


def draw_shop():
    if g.mode == "title":
        set_cam(title_cam())
    elif g.mode == "day":
        set_cam(fp_cam())
    else:
        set_cam(g.L.cam)
    draw_room()
    for p in g.people:
        if p.state != "gone":
            draw_person(p)


def title_cam():
    a = g.title_t * 0.15
    c = g.L.cam
    return (math.sin(a) * 3.0 + 0.4, c[1] * 0.75, c[2] * 0.8, 0.4, 0.8, -0.8, 52)


def draw_shop_hud():
    rect(0, 0, 320, 13, 0xd0100c10)
    hours = OPEN_H + (CLOSE_H - OPEN_H) * min(1.0, g.clock)
    hh = int(hours)
    mm = int((hours - hh) * 60) // 10 * 10
    text("DAY " + str(g.day), 4, 1, 0xffd27a)
    text(str(hh) + ":" + ("0" if mm < 10 else "") + str(mm), 54, 1, 0xffffff)
    text(money_str(g.money), 98, 1, 0x9affb0 if g.money >= 0 else 0xff7a6a)
    draw_stars(160, 3, g.rep)
    text("HOT:" + g.trend, 232, 1, 0xff8ac8)
    # bubbles over waiting customers
    for p in g.people:
        if p.state == "wait":
            s = project(p.x, 1.55, p.z)
            if s is None or s[2] > 9:
                continue
            bx = int(s[0]) - 8
            by = int(s[1]) - 10
            sel = g.sel is p
            rect(bx - 1, by - 1, 18, 20, 0xffffffff if sel else 0xff302830)
            rect(bx, by, 16, 18, 0xff1a141a)
            image(p.design.tex, bx + 1, by + 1, 14, 14)
            pc = 0x6aff8a if p.patience > 0.5 else (0xffd25a if p.patience > 0.25 else 0xff5a4a)
            rect(bx + 1, by + 15, int(14 * max(0.0, p.patience)), 2, 0xff000000 | pc)
    # artists' progress
    for st in g.stations:
        if st.client is not None and st.client.state == "in_chair" and st.artist not in (None, ME):
            s = project(st.x, 1.9, st.z)
            if s is not None:
                rect(int(s[0]) - 13, int(s[1]), 26, 4, 0xff1a141a)
                rect(int(s[0]) - 12, int(s[1]) + 1, int(24 * min(1.0, st.prog)), 2, 0xff8ac8)
        if st.artist not in (None, ME):
            s = project(st.x - 0.62, 0.15, st.z - 0.66)
            if s is not None:
                text(st.artist.name, int(s[0]) - len(st.artist.name) * 2, int(s[1]), 0xc8b8d8, small=True)
    # messages
    y = 15
    for m in g.msgs[-3:]:
        rect(0, y - 1, len(m[0]) * 7 + 6, 13, 0xa0100c10)
        text(m[0], 3, y, m[2])
        y += 13
    # crosshair
    lk = g.look
    hot = lk is not None and lk[0] in ("person", "station")
    cc = 0xffffd27a if hot else 0xb0ffffff
    rect(159, 117, 2, 6, cc)
    rect(157, 119, 6, 2, cc)
    st = my_station()
    if g.tat is not None:
        rect(176, 15, 142, 11, 0xd0100c10)
        text("TAB: BACK TO YOUR CLIENT", 179, 18, 0xffd27a, small=True)
    elif st.client is not None and st.client.state == "in_chair":
        rect(166, 15, 152, 11, 0xd0100c10)
        text(st.client.name + " IS WAITING IN YOUR CHAIR", 169, 18, 0xffd27a, small=True)
    if lk is not None:
        draw_look_panel(lk)
    elif not mouse_locked() and not TEST:
        rect(0, 226, 320, 14, 0xd0100c10)
        text("CLICK TO LOOK AROUND", 112, 230, 0xffd27a, small=True)
    elif g.day == 1 and g.stats.served == 0:
        rect(0, 226, 320, 14, 0xd0100c10)
        text("WASD WALK, MOUSE LOOK. WALK UP TO A WAITING CUSTOMER", 14, 230, 0xd8d0e0, small=True)


def draw_stars(x, y, v):
    for k in range(5):
        f = clamp(v - k, 0.0, 1.0)
        rect(x + k * 12, y, 9, 7, 0xff3a3238)
        if f > 0:
            rect(x + k * 12, y, int(9 * f), 7, 0xffffd25a)


def draw_look_panel(lk):
    kind, obj = lk
    if kind == "flash":
        rect(0, 214, 320, 26, 0xe0100c10)
        rect(0, 214, 320, 1, 0xff8ac8)
        if obj is None:
            text("AN EMPTY FRAME. HANG MORE FLASH IN THE EVENING", 8, 223, 0xb8b0c0, small=True)
        else:
            image(obj.tex, 6, 217, 20, 20)
            text(obj.name + "  " + money_str(sale_price(obj)), 32, 218, 0xffffff)
            tag = obj.theme + (" (HOT)" if obj.theme == g.trend else "") + ("  YOUR FLASH" if obj.own else "") + "  SOLD " + str(obj.sold)
            text(tag, 32, 230, 0xb8b0c0, small=True)
        return
    if kind == "station":
        st = obj
        rect(0, 220, 320, 20, 0xe0100c10)
        rect(0, 220, 320, 1, 0xff8ac8)
        if st is my_station():
            if g.tat is not None or (st.client is not None and st.client.state == "in_chair"):
                text("CLICK: SIT DOWN AND TATTOO", 8, 226, 0xffd27a)
            else:
                text("YOUR CHAIR. SEND A CUSTOMER HERE", 8, 226, 0xb8b0c0)
        elif st.artist is None:
            text("AN EMPTY CHAIR. HIRE AN ARTIST IN THE EVENING", 8, 227, 0xb8b0c0, small=True)
        else:
            a = st.artist
            text(a.name + " " + "*" * a.skill, 8, 226, 0xffffff)
            if st.client is not None and st.client.state == "in_chair":
                text("INKING " + st.client.design.name, 120, 226, 0xff8ac8)
                rect(230, 229, 80, 4, 0xff1a141a)
                rect(230, 229, int(80 * min(1.0, st.prog)), 4, 0xffff8ac8)
            else:
                text("FREE", 120, 226, 0x9affb0)
        return
    p = obj
    if p.state == "in_chair" and p.station is my_station():
        rect(0, 220, 320, 20, 0xe0100c10)
        rect(0, 220, 320, 1, 0xff8ac8)
        text(p.name + " IS READY. CLICK TO SIT DOWN", 8, 226, 0xffd27a)
        return
    if p.state != "wait":
        return
    rect(0, 196, 320, 44, 0xe0100c10)
    rect(0, 196, 320, 1, 0xff8ac8)
    image(p.design.tex, 6, 201, 34, 34)
    text(p.name + " WANTS " + p.design.name, 46, 200, 0xffffff)
    tag = "  " + p.design.theme + (" (HOT)" if p.design.theme == g.trend else "") + ("  YOUR FLASH" if p.design.own else "")
    text("UP TO " + money_str(int(p.price * 1.15)) + tag, 46, 210, 0xb8b0c0)
    x = 46
    mine = my_station()
    if mine.client is None and g.tat is None:
        text("CLICK: YOU", x, 224, 0xffd27a)
        x += 76
    arts = free_artists()
    for k in range(len(arts)):
        label = str(k + 1) + ": " + arts[k].artist.name + " " + "*" * arts[k].artist.skill
        text(label, x, 224, 0xc8b8d8)
        x += len(label) * 7 + 10
    if x == 46:
        text("EVERY CHAIR IS BUSY", 46, 225, 0xff8a7a, small=True)


def button(label, x, y, w, h=14, on=True, hot=False):
    mx = mouse_x()
    my = mouse_y()
    over = on and x <= mx < x + w and y <= my < y + h
    rect(x, y, w, h, (0xff5a2a48 if hot else 0xff3a2a3e) if not over else 0xffff5ab4)
    rect(x + 1, y + 1, w - 2, h - 2, (0xff2a1a2e if on else 0xff1a161c) if not over else 0xffc8428c)
    text(label, x + 4, y + (h - 13) // 2 + 1, 0xffffff if on else 0x6a6070)
    if over and mouse_btnp(0):
        sfx("click", 0.6)
        return True
    return False


# ---------------------------------------------------------------- drawing: the tattoo close-up
def draw_tattoo():
    t = g.tat
    p = t.client
    set_cam(CAM_TAT)
    cls(0x120e12)
    fog(0x120e12, 3, 7)
    light(-0.25, -1, -0.5, 0.48)
    off = arm_offset()
    ay = ARM_A[1] + off[0]
    az = ARM_A[2] + off[1]
    plane(0, -1.4, 0, 10, 10, 0x6a6266, "floor", 1.2)
    # armrest
    cube(0.05, -0.46, az, 3.0, 0.22, 0.82, 0x24222a)
    cube(0.05, -0.33, az, 2.9, 0.05, 0.74, 0x302c36)
    # the arm, the hand and the upper arm
    tube(ARM_A[0], ay, az, ARM_B[0], ay, az, ARM_R, 0xffffff, t.canvas, 0, 1, 0)
    orb((ARM_A[0], ay, az), ARM_R * 2.05, ARM_R * 2.0, ARM_R * 2.05, p.skin)
    tube(ARM_A[0], ay, az, -2.1, ay + 0.5, az - 1.0, ARM_R * 1.15, p.shirt)
    orb((ARM_B[0] + 0.05, ay, az), ARM_R * 1.9, ARM_R * 1.75, ARM_R * 1.9, p.skin)
    orb((ARM_B[0] + 0.32, ay - 0.02, az), 0.55, 0.3, 0.62, p.skin)
    for k in range(4):
        fz = az - 0.2 + k * 0.13
        tube(ARM_B[0] + 0.5, ay - 0.04, fz, ARM_B[0] + 0.85, ay - 0.1, fz * 1.1, 0.055, p.skin)
        orb((ARM_B[0] + 0.85, ay - 0.1, fz * 1.1), 0.11, 0.11, 0.11, p.skin)
    tube(ARM_B[0] + 0.3, ay - 0.05, az + 0.28, ARM_B[0] + 0.55, ay - 0.1, az + 0.48, 0.065, p.skin)
    # tray of ink caps
    for k in range(len(t.inks)):
        ink = t.inks[k]
        cx = -1.05 + k * 0.17
        cz = -0.78
        cyl(cx, -0.33, cz, 0.06, 0.08 + (0.04 if k == t.tool else 0), 0xd8d8dc)
        cyl(cx, -0.33, cz, 0.05, 0.1 + (0.04 if k == t.tool else 0), INKS[ink])
    # the machine
    hit = arm_hit() if t.result is None else None
    if hit is not None:
        tip = hit[2]
    else:
        o, d = mouse_ray()
        s = (0.25 - o[1]) / d[1] if abs(d[1]) > 1e-4 else 1.0
        tip = vadd(o, vmul(d, s))
    buzz = (rnd(2) - 1) * 0.004 if t.buzz else 0.0
    tip = (tip[0] + buzz, tip[1] + 0.005, tip[2])
    # leaning away from you, so it doesn't hide the line
    def at(k, up):
        return (tip[0] + 0.07 * k, tip[1] + up, tip[2] - 0.11 * k)
    tube(tip[0], tip[1], tip[2], at(0.12, 0.03)[0], at(0.12, 0.03)[1], at(0.12, 0.03)[2], 0.004, 0x9aa0a8)
    # a coil machine: steel tip, knurled grip, then an iron frame with two
    # upright copper coils on top and the cord out the back
    a = at(0.12, 0.03)
    b = at(0.3, 0.08)
    c = at(0.72, 0.2)
    e = at(1.0, 0.27)
    tube(a[0], a[1], a[2], b[0], b[1], b[2], 0.011, 0xb8bec8)
    tube(b[0], b[1], b[2], c[0], c[1], c[2], 0.019, 0x1a1a1e)
    for k in range(3):
        r = at(0.38 + k * 0.1, 0.1 + k * 0.03)
        cyl(r[0], r[1] - 0.004, r[2], 0.021, 0.008, 0x3a3a40)
    tube(c[0], c[1], c[2], e[0], e[1], e[2], 0.012, 0x4a4a52)
    f = at(0.86, 0.255)
    cube(f[0], f[1], f[2], 0.05, 0.016, 0.16, 0x2a2a30)
    for k in range(2):
        q = at(0.8 + k * 0.14, 0.255)
        cyl(q[0], q[1] + 0.008, q[2], 0.024, 0.07, 0xb06a3a)
        cyl(q[0], q[1] + 0.078, q[2], 0.026, 0.008, 0x2a2a30)
    tube(e[0], e[1], e[2], e[0] + 0.4, e[1] + 0.9, e[2] - 0.4, 0.008, 0x1a1a1e)


def draw_tattoo_hud():
    t = g.tat
    p = t.client
    d = t.design
    # reference card
    rect(2, 2, 80, 92, 0xff2a1a14)
    rect(4, 4, 76, 76, 0xff100c10)
    image(d.tex, 10, 10, 64, 64)
    text(d.name, 6, 82, 0xffffff, small=True)
    text(p.name, 6, 88, 0xb8b0c0, small=True)
    text(money_str(p.price), 48, 80, 0x9affb0)
    # inks
    rect(288, 2, 30, 26 + 18 * len(t.inks), 0xd0100c10)
    text("INK", 292, 5, 0xd8d0e0, small=True)
    for k in range(len(t.inks)):
        y = 14 + k * 18
        sel = k == t.tool
        rect(291, y - 1, 24, 16, 0xffffffff if sel else 0xff3a3238)
        rect(292, y, 22, 14, 0xff000000 | INKS[t.inks[k]])
        text(str(k + 1), 300, y + 1, 0xffffff if t.inks[k] not in (5,) else 0x1a1a1a)
        if mouse_btnp(0) and 291 <= mouse_x() < 315 and y - 1 <= mouse_y() < y + 15:
            t.tool = k
            sfx("pop", 0.6)
    text("LINE" if t.tool == 0 else "COLOR", 290, 16 + 18 * len(t.inks), 0xd8d0e0, small=True)
    # pain
    rect(0, 214, 320, 26, 0xd0100c10)
    text("PAIN", 6, 218, 0xd8d0e0, small=True)
    rect(28, 218, 102, 6, 0xff2a2228)
    pc = 0x6aff8a if t.pain < 45 else (0xffd25a if t.pain < 70 else 0xff4a3a)
    rect(29, 219, int(t.pain), 4, 0xff000000 | pc)
    keys = "BLACK ONLY" if len(t.inks) == 1 else "1-" + str(len(t.inks)) + "/WHEEL: COLOR"
    text("HOLD MOUSE: INK   " + keys + "   ENTER: DONE   TAB: SHOP", 6, 229, 0x9a90a8, small=True)
    if t.warn_t > 0:
        text(t.warn, 160 - len(t.warn) * 7 // 2, 196, 0xff6a5a)
    waiting = len([q for q in g.people if q.state == "wait"])
    if waiting:
        text(str(waiting) + " WAITING", 140, 218, 0xffd27a, small=True)
    if t.result is None:
        if button("DONE", 270, 220, 46, 16):
            finish_tattoo()
    else:
        draw_result(t)
    # a small crosshair, so you can see exactly where the needle goes
    mx, my = mpos()
    if t.result is None:
        rect(mx - 4, my, 3, 1, 0xc0ffffff)
        rect(mx + 2, my, 3, 1, 0xc0ffffff)
        rect(mx, my - 4, 1, 3, 0xc0ffffff)
        rect(mx, my + 2, 1, 3, 0xc0ffffff)


def draw_result(t):
    q, ls, fs, sp, bp, pay, tip = t.result
    x = 4
    y = 100
    rect(x, y, 132, 110, 0xf0100c10)
    rect(x, y, 132, 1, 0xff8ac8)
    text("GRADE " + grade(q), x + 8, y + 6, 0xffd25a if q >= 0.62 else 0xff8a7a)
    text(str(int(q * 100)) + "%", x + 92, y + 6, 0xffffff)
    text("LINES   " + str(int(ls * 100)) + "%", x + 8, y + 24, 0xb8b0c0, small=True)
    if t.fills:
        text("COLOR   " + str(int(fs * 100)) + "%", x + 8, y + 32, 0xb8b0c0, small=True)
    text("MESS    -" + str(int(sp * 100)) + "%", x + 8, y + 40, 0xb8b0c0, small=True)
    if bp > 0:
        text("BLOWOUT -" + str(int(bp * 100)) + "%", x + 8, y + 48, 0xb8b0c0, small=True)
    text("PAID " + money_str(pay), x + 8, y + 60, 0x9affb0)
    if tip:
        text("TIP  " + money_str(tip), x + 8, y + 73, 0x9affb0)
    if button("BACK TO THE SHOP", x + 8, y + 90, 116):
        leave_tattoo()


# ---------------------------------------------------------------- drawing: evening and the editor
def draw_evening():
    rect(0, 0, 320, 240, 0xc8080608)
    rect(8, 8, 304, 224, 0xf0141016)
    rect(8, 8, 304, 1, 0xff5ab4)
    text("DAY " + str(g.day) + " IS OVER", 16, 13, 0xffd27a)
    text(money_str(g.money), 230, 13, 0x9affb0 if g.money >= 0 else 0xff7a6a)
    x = 16
    for tab in ("SUMMARY", "FLASH", "STAFF", "SHOP"):
        w = len(tab) * 7 + 10
        if button(tab, x, 30, w, 14, True, g.tab == tab):
            g.tab = tab
        x += w + 4
    if g.broke:
        text("THE BANK CLOSED YOUR SHOP.", 40, 90, 0xff7a6a)
        text("YOU OWED TOO MUCH.", 40, 106, 0xb8b0c0)
        if button("START OVER", 40, 130, 80):
            new_game()
        return
    if g.tab == "SUMMARY":
        s = g.stats
        y = 56
        rows = [("TATTOOS", str(s.served)), ("EARNED", money_str(s.earned)), ("TIPS", money_str(s.tips)),
                ("WALKOUTS", str(s.walkouts)), ("RENT", "-" + money_str(s.rent)), ("WAGES", "-" + money_str(s.wages)),
                ("TODAY", money_str(s.earned + s.tips - s.rent - s.wages))]
        for k in range(len(rows)):
            text(rows[k][0], 24, y + k * 14, 0xb8b0c0)
            text(rows[k][1], 130, y + k * 14, 0xffffff)
        text("REPUTATION", 24, y + 104, 0xb8b0c0)
        draw_stars(130, y + 106, g.rep)
        text("TOMORROW: NEW TRENDS. BETTER WORK BRINGS MORE PEOPLE.", 24, y + 124, 0x8a809a, small=True)
    elif g.tab == "FLASH":
        draw_flash_tab()
    elif g.tab == "STAFF":
        draw_staff_tab()
    elif g.tab == "SHOP":
        draw_shop_tab()
    if button("OPEN DAY " + str(g.day + 1) + " >", 206, 212, 100, 16):
        next_day()


def draw_flash_tab():
    slots = wall_slots()
    n = len(on_wall())
    text("YOUR FLASH: CLICK ONE TO PUT IT ON THE WALL OR TAKE IT DOWN (" + str(n) + "/" + str(slots) + ")", 16, 50, 0xb8b0c0, small=True)
    big = len(g.owned) <= 16
    per = 8 if big else 11
    sz = 32 if big else 24
    for k in range(min(len(g.owned), 33)):
        d = g.owned[k]
        x = 16 + (k % per) * (sz + 4)
        y = 60 + (k // per) * (sz + 12 if big else sz + 4)
        rect(x - 1, y - 1, sz + 2, sz + 2, 0xffff5ab4 if d.wall else 0xff3a3238)
        image(d.tex, x, y, sz, sz, 0, 0, 0, 0, 0xffffffff if d.wall else 0xff707070)
        if big:
            text(d.name[:8], x, y + 34, 0xffffff if d.wall else 0x8a809a, small=True)
        if mouse_btnp(0) and x <= mouse_x() < x + sz and y <= mouse_y() < y + sz:
            if d.wall:
                d.wall = False
            elif n < slots:
                d.wall = True
            else:
                say("THE WALL IS FULL", 0xff8a7a)
            sfx("click", 0.6)
    y = 150
    text("FLASH SHEETS FOR SALE", 16, y, 0xd8d0e0, small=True)
    x = 16
    y += 8
    for name, cost in CATALOG:
        if owns(name):
            continue
        w = len(name) * 7 + 44
        if x + w > 306:
            x = 16
            y += 17
        if button(name + " " + money_str(cost), x, y, w, 14, g.money >= cost):
            if g.money >= cost:
                g.money -= cost
                d = get_design(name)
                d.wall = len(on_wall()) < wall_slots()
                g.owned.append(d)
                sfx("cash", 0.6)
        x += w + 4
    if button("DRAW YOUR OWN FLASH", 16, 194, 140, 16):
        open_editor()


def draw_staff_tab():
    free = len([st for st in g.stations if st.artist is None])
    text("YOUR ARTISTS (" + str(len(g.stations) - 1 - free) + "/" + str(len(g.stations) - 1) + " CHAIRS)", 16, 52, 0xd8d0e0, small=True)
    y = 62
    for st in g.stations:
        a = st.artist
        if a is None or a == ME:
            continue
        text(a.name, 20, y, 0xffffff)
        text("*" * a.skill, 70, y, 0xffd25a)
        text("SPEED " + str(int(a.speed * 100)) + "%  WAGE " + money_str(a.wage) + "/DAY", 112, y + 3, 0xb8b0c0, small=True)
        if button("LET GO", 250, y - 2, 52):
            st.artist = None
        y += 18
    y = max(y, 100) + 6
    text("LOOKING FOR WORK", 16, y, 0xd8d0e0, small=True)
    y += 10
    for a in g.cands:
        text(a.name, 20, y + 3, 0xffffff)
        text("*" * a.skill, 70, y + 3, 0xffd25a)
        text("SPEED " + str(int(a.speed * 100)) + "%  WAGE " + money_str(a.wage) + "  SIGN " + money_str(a.fee), 112, y + 6, 0xb8b0c0, small=True)
        ok = free > 0 and g.money >= a.fee
        if button("HIRE", 260, y, 42, 14, ok):
            if ok:
                for st in g.stations:
                    if st.artist is None:
                        st.artist = a
                        break
                g.money -= a.fee
                g.cands.remove(a)
                sfx("cash", 0.6)
                return
        y += 20
    if free == 0:
        text("NO FREE CHAIRS: A BIGGER SHOP HAS ROOM FOR MORE", 16, y + 4, 0x8a809a, small=True)


def draw_shop_tab():
    text("YOUR SHOP", 16, 52, 0xd8d0e0, small=True)
    names = ["THE HOLE IN THE WALL (2 CHAIRS, 6 FLASH)", "DOWNTOWN STUDIO (4 CHAIRS, 10 FLASH)"]
    text(names[g.level], 16, 62, 0xffffff, small=True)
    text("RENT " + money_str(RENT[g.level]) + " A DAY", 16, 70, 0xb8b0c0, small=True)
    if g.level == 0:
        text("MOVE TO THE DOWNTOWN STUDIO", 16, 92, 0xffd27a)
        text("4 CHAIRS, 10 FLASH SPOTS, 6 SEATS. RENT " + money_str(RENT[1]) + " A DAY.", 16, 106, 0xb8b0c0, small=True)
        text("COSTS " + money_str(UPGRADE_COST) + ", NEEDS " + str(UPGRADE_REP) + " STARS", 16, 114, 0xb8b0c0, small=True)
        ok = g.money >= UPGRADE_COST and g.rep >= UPGRADE_REP
        if button("MOVE IN", 16, 124, 70, 14, ok) and ok:
            g.money -= UPGRADE_COST
            g.level = 1
            build_layout()
            sfx("done")
    text("LATER: A FLAGSHIP STUDIO, AND FAMOUS CLIENTS", 16, 160, 0x6a6078, small=True)
    text("WHO ONLY COME TO A 5-STAR SHOP.", 16, 168, 0x6a6078, small=True)


def draw_editor():
    e = g.ed
    rect(0, 0, 320, 240, 0xff141016)
    text("DRAW YOUR FLASH", 10, 6, 0xffd27a)
    rect(8, 20, 196, 196, 0xff3a3238)
    image("edit", 10, 22, 192, 192)
    c = ed_cell()
    if c is not None:
        rect(10 + c[0] * 3, 22 + c[1] * 3, 3, 3, 0x80ff5ab4)
    x = 212
    y = 22
    for tool in ("PEN", "ERASE", "FILL"):
        if button(tool, x, y, 50, 14, True, e.tool == tool):
            e.tool = tool
        y += 17
    y += 2
    text("FILL COLOR", x, y, 0xb8b0c0, small=True)
    y += 8
    for k in range(1, 7):
        bx = x + ((k - 1) % 3) * 33
        by = y + ((k - 1) // 3) * 16
        rect(bx, by, 30, 14, 0xffffffff if e.col == k else 0xff3a3238)
        rect(bx + 1, by + 1, 28, 12, 0xff000000 | INKS[k])
        if mouse_btnp(0) and bx <= mouse_x() < bx + 30 and by <= mouse_y() < by + 14:
            e.col = k
            e.tool = "FILL"
            sfx("pop", 0.5)
    y += 36
    text("THEME", x, y, 0xb8b0c0, small=True)
    y += 8
    for k in range(6):
        th = THEMES[k]
        if button(th, x + (k % 2) * 50, y + (k // 2) * 16, 48, 14, True, e.d.theme == th):
            e.d.theme = th
    y += 52
    text("NAME (TYPE IT)", x, y, 0xb8b0c0, small=True)
    rect(x, y + 8, 100, 14, 0xff2a1a2e)
    blink = "_" if int(t() * 2) % 2 == 0 else ""
    text((e.name if e.name else "") + blink, x + 3, y + 9, 0xffffff)
    lines = sum(e.d.line)
    ok = lines >= 20
    if button("SAVE", x, 220, 48, 14, ok) and ok:
        save_flash()
        return
    if button("CANCEL", x + 52, 220, 52, 14):
        g.mode = "evening"
        g.tab = "FLASH"
    text("PEN DRAWS THE LINES, FILL COLORS INSIDE THEM", 10, 222, 0x8a809a, small=True)


def draw_msgs_only():
    y = 214
    for m in g.msgs:
        text(m[0], 16, y - 8, m[2], small=True)


def _draw():
    psx(0, 0)
    if g.mode == "title":
        draw_shop()
        rect(60, 70, 200, 76, 0xd0100c10)
        rect(60, 70, 200, 1, 0xff5ab4)
        text("FRESH INK", 128, 82, 0xff5ab4)
        text("A TATTOO PARLOR", 108, 100, 0xffffff)
        if int(t() * 2) % 2 == 0:
            text("CLICK TO OPEN THE SHOP", 84, 124, 0xffd27a)
        return
    if g.mode == "editor":
        draw_editor()
        return
    if g.mode == "evening":
        draw_shop()
        draw_evening()
        return
    if g.view == "tattoo" and g.tat is not None:
        draw_tattoo()
        draw_tattoo_hud()
    else:
        draw_shop()
        draw_shop_hud()


g.me = E()
new_look(g.me)
g.me.name = "YOU"
g.me.shirt = 0x1a1a1e
g.me.pants = 0x22283a
g.me.hair = 0x2ea86a
g.me.style = 4
g.me.skin = 0xe2b394
g.me.h = 1.0
g.me.w = 1.0
g.me.x = 0.0
g.me.z = 0.0
g.me.yaw = 0.0
g.me.pose = "stand"
g.me.phase = 0.0
g.me.canvas = None
g.me.mood = ""
