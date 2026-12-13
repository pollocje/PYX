# MAKE PILE
# Build the biggest dirt pile you can. Dig up your plot, find ore and gems on the way down, sell
# them at the shed, buy bigger tools, and pile it higher and wider.
#
#   WASD walk     MOUSE look     SPACE jump     LEFT CLICK dig, then throw
#   E   use: push the barrow, haul the bucket, get in a machine, open the shop at the shed
#   R   pick up a ladder or the hoist you're looking at        1 2 3 / WHEEL  shovel, ladder, hoist
#   In a machine: WASD drive, MOUSE look, LEFT CLICK dig / dump (digger) or tip the bed (truck), E get out
import math

# testing: None plays normally.
#   ("pile", loads)           dumps that many barrow loads on one spot and lets it settle
#   ("hole", depth)           a pit dug out next to a heap, you standing at its edge
#   ("at", x, z, yawdeg, pitchdeg[, money])   puts you somewhere
#   ("shop",)                 opens the shop with some ore in your pockets
#   ("ride", "digger"|"truck")   sat in a machine next to a pit
#   ("auto", secs)            a shovel-only bot digs and piles for that long, printing AUTO lines
TEST = None

# ---------------------------------------------------------------- tuning
CELL = 0.25
N = 200                 # cells a side: 50 m
X0 = -25.0
PLOT = 20.0             # the fence: x and z from -20 to 20
EYE = 1.62
WALK = 4.2
GRAV = 18.0
JUMP = 6.0
STEP = 0.42             # how high a ledge you can just walk up
BULK = 1.25             # dug earth swells by a quarter once it's loose
REACH = 2.8
THROW = 7.0
LIFT = 2.4              # how high above your feet you can throw a shovelful
SENS = 0.0035
SKY = 0x9cc4e4
GRASS = 0x4f8a34
LOOSE = 0x8a6440
SHED = (-16.5, -17.0)   # its middle; 4 x 3 m, door facing +z
SPAWN = (-12.0, -12.0)

SHOVELS = {
    "shovel": ("SHOVEL", 0.05, 0.27, 0.42),       # name, m^3 of bank earth a scoop, radius, seconds
    "bigshovel": ("BIG SHOVEL", 0.10, 0.33, 0.42),
}
ITEMS = [
    # key, name, price, what it does
    ("barrow", "WHEELBARROW", 60, "HOLDS 6 SHOVELS. E PUSH, CLICK TIP"),
    ("ladder", "LADDER", 45, "CLIMB IN AND OUT OF THE HOLE"),
    ("bigshovel", "BIG SHOVEL", 220, "TWICE THE DIRT A SCOOP"),
    ("hoist", "BUCKET + PULLEY", 350, "HAUL DIRT UP OUT OF THE HOLE"),
    ("winch", "ELECTRIC WINCH", 900, "HOIST: 3X FASTER, 2X BUCKET"),
    ("digger", "MINI DIGGER", 3500, "A REAL EXCAVATOR"),
    ("truck", "DUMP TRUCK", 7500, "HAULS 10 DIGGER BUCKETS"),
]
MAX_LADDERS = 4
BARROW_CAP = 0.32
HOIST_CAP = (0.3, 0.6)
HOIST_SPEED = (1.3, 4.2)
DIG_CAP = 0.32          # digger bucket
DIG_REACH = (1.7, 5.4)
TRUCK_CAP = 3.2

# name, $, colour, gem?, shallowest m, weight
ORES = [
    ("COAL", 6, 0x26231f, False, 0.0, 10.0),
    ("IRON", 10, 0xa0684e, False, 0.3, 8.0),
    ("COPPER", 16, 0xd07a3a, False, 1.0, 6.0),
    ("QUARTZ", 24, 0xece6f4, True, 1.5, 4.0),
    ("SILVER", 40, 0xd4d8e2, False, 3.0, 3.5),
    ("AMETHYST", 70, 0xa05ae0, True, 4.0, 2.6),
    ("GOLD", 110, 0xf4c42c, False, 5.5, 2.4),
    ("EMERALD", 200, 0x2ed070, True, 8.0, 1.6),
    ("SAPPHIRE", 250, 0x3a6af0, True, 10.0, 1.3),
    ("RUBY", 300, 0xf02848, True, 11.0, 1.1),
    ("DIAMOND", 750, 0xe4fcff, True, 14.0, 0.7),
]
LAYERS = [(0.0, 0x4a3420), (0.5, 0x6a4a2c), (2.5, 0x8a5a34), (6.0, 0x9a7a5a), (11.0, 0x6e6a66), (18.0, 0x4c4a50)]


class E:
    pass


g = E()


# ---------------------------------------------------------------- little helpers
def clamp(v, a, b):
    return a if v < a else (b if v > b else v)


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


def lerp(a, b, t):
    return a + (b - a) * t


def vlerp(a, b, t):
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))


def hdist(ax, az, bx, bz):
    return math.sqrt((ax - bx) * (ax - bx) + (az - bz) * (az - bz))


def hrand(a, b, c, k):
    """A steady random number in [0, 1) for these four integers (the same every game)."""
    h = (a * 73856093) ^ (b * 19349663) ^ (c * 83492791) ^ (k * 961748927)
    h = h & 0xffffffff
    h = h ^ (h >> 13)
    h = (h * 1274126177) & 0xffffffff
    h = h ^ (h >> 16)
    return (h & 0xffffff) / 16777216.0


def fmt_m(v):
    s = f"{v:.1f}"
    return "0.0" if s == "-0.0" else s


def say(msg, col=0xffffff):
    g.msgs.append([msg, col, 3.0])
    if len(g.msgs) > 4:
        g.msgs.pop(0)


def axes_to_euler(xa, ya, za):
    """cube() angles (degrees) that turn a box's own x, y, z axes onto these three directions."""
    sy = clamp(-za[0], -1.0, 1.0)
    ry = math.asin(sy)
    rx = math.atan2(za[1], za[2])
    rz = math.atan2(ya[0], xa[0])
    return -math.degrees(rx), math.degrees(ry), -math.degrees(rz)


def obox(c, R, U, F, sx, sy, sz, col):
    """A box centred on c, sx along R, sy along U, sz along F."""
    rx, ry, rz = axes_to_euler(R, U, (-F[0], -F[1], -F[2]))
    cube(c[0], c[1], c[2], sx, sy, sz, col, rx, ry, rz)


def at(o, R, U, F, r, u, f):
    return (o[0] + R[0] * r + U[0] * u + F[0] * f, o[1] + R[1] * r + U[1] * u + F[1] * f,
            o[2] + R[2] * r + U[2] * u + F[2] * f)


def flat_axes(yaw):
    F = (math.sin(yaw), 0.0, -math.cos(yaw))
    R = (math.cos(yaw), 0.0, math.sin(yaw))
    return R, (0.0, 1.0, 0.0), F


def fwd():
    cp = math.cos(g.pitch)
    return (math.sin(g.yaw) * cp, math.sin(g.pitch), -math.cos(g.yaw) * cp)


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


def ray_ball(o, f, pt, rad, far):
    """How far along the ray o + f*s it passes within rad of pt, or None."""
    d = vsub(pt, o)
    along = vdot(d, f)
    if along < 0.1 or along > far:
        return None
    off = vsub(d, vmul(f, along))
    if vdot(off, off) > rad * rad:
        return None
    return along


def in_plot(x, z, m=0.0):
    return abs(x) < PLOT - m and abs(z) < PLOT - m


# ---------------------------------------------------------------- ore
def ore_type(depth, r):
    tot = 0.0
    ws = []
    for o in ORES:
        w = 0.0
        if depth >= o[4]:
            w = o[5] * clamp((depth - o[4]) / 2.0 + 0.15, 0.0, 1.0)
            if not o[3] and o[1] < 20:   # the cheap stuff thins out deeper down
                w *= clamp(1.4 - depth / 14.0, 0.25, 1.0)
        ws.append(w)
        tot += w
    pick = r * tot
    for i in range(len(ws)):
        pick -= ws[i]
        if pick <= 0:
            return i
    return 0


def voxel(ix, iy, iz):
    key = (ix, iy, iz)
    v = g.vox.get(key)
    if v is not None:
        return v
    v = []
    depth = -(iy + 0.5)
    n = 0
    if hrand(ix, iy, iz, 1) < 0.8:
        n += 1
    if hrand(ix, iy, iz, 2) < 0.3:
        n += 1
    for j in range(n):
        x = ix + 0.15 + 0.7 * hrand(ix, iy, iz, 10 + j)
        y = iy + 0.15 + 0.7 * hrand(ix, iy, iz, 20 + j)
        z = iz + 0.15 + 0.7 * hrand(ix, iy, iz, 30 + j)
        if not in_plot(x, z, 0.4):
            continue
        v.append([x, y, z, ore_type(depth, hrand(ix, iy, iz, 40 + j)), 0])
    g.vox[key] = v
    return v


def near_ores(x, y, z, rh, ry):
    out = []
    for ix in range(int(math.floor(x - rh)), int(math.floor(x + rh)) + 1):
        for iz in range(int(math.floor(z - rh)), int(math.floor(z + rh)) + 1):
            for iy in range(int(math.floor(y - ry)), int(math.floor(y + ry)) + 1):
                if iy > -1 or iy < -30:
                    continue
                for o in voxel(ix, iy, iz):
                    out.append(o)
    return out


def take_ore(o):
    o[4] = 3
    t = ORES[o[3]]
    g.pocket[o[3]] = g.pocket.get(o[3], 0) + 1
    g.found += 1
    say("+ " + t[0] + "  $" + str(t[1]), t[2] if t[3] else 0xffe0a0)
    sfx("gem" if t[3] else "ore", 0.8)


def after_dig(x, y, z, r):
    """Pocket the ore this scoop took, and let the ore it uncovered show."""
    for o in near_ores(x, y, z, 2.0, 2.2):
        if o[4] == 3:
            continue
        s = ground_solid(o[0], o[2])
        if hdist(o[0], o[2], x, z) < r + 0.2 and abs(o[1] - y) < r + 0.3 and s < o[1] + 0.12:
            take_ore(o)
            continue
        if s < o[1] - 0.1:
            o[4] = 2              # fell out: lying on the ground now
        elif s < o[1] + 0.2:
            o[4] = 1              # peeking out of the dirt
        if o[4] in (1, 2) and o not in g.shown:
            g.shown.append(o)
    g.shown = [o for o in g.shown if o[4] != 3]


def pick_up_nuggets():
    feet = g.py
    for o in g.shown:
        if o[4] == 2 and hdist(o[0], o[2], g.px, g.pz) < 0.9 and abs(ground_h(o[0], o[2]) - feet) < 1.2:
            take_ore(o)
    g.shown = [o for o in g.shown if o[4] != 3]


def pocket_value():
    v = 0
    for k in g.pocket:
        v += ORES[k][1] * g.pocket[k]
    return v


# ---------------------------------------------------------------- the world
def make_dirt_texture():
    canvas("dirt", 64, 64, 0xd8d8d8)
    for i in range(420):
        x = rnd(64)
        y = rnd(64)
        r = 0.6 + rnd(1.6)
        v = int(150 + rnd(120))
        if v > 255:
            v = 255
        paint("dirt", x, y, r, v * 0x10101)


def new_game():
    ground(N, N, CELL, X0, X0, 0.0, -24.0, 34.0)
    ground_colors(GRASS, LOOSE)
    for d, c in LAYERS:
        ground_layer(d, c)
    g.px, g.pz = SPAWN
    g.py = 0.0
    g.vy = 0.0
    g.yaw = math.radians(135)
    g.pitch = -0.2
    g.on_ground = True
    g.bob = 0.0
    g.money = 0
    g.pocket = {}
    g.found = 0
    g.vox = {}
    g.shown = []
    g.own = {"shovel": 1}
    g.tool = 0              # 0 shovel, 1 ladder, 2 hoist
    g.load = 0.0            # loose dirt on the shovel
    g.cool = 0.0
    g.anim = ""
    g.anim_t = 0.0
    g.clumps = []
    g.grains = []
    g.prev_rel = None
    g.pvel = (0.0, 0.0, 0.0)
    g.spill_t = 0.0
    g.land_t = 0.0
    g.barrow = None
    g.holding = False
    g.ladders = []
    g.hoist = None
    g.digger = None
    g.truck = None
    g.ride = None
    g.shop = False
    g.msgs = []
    g.best_h = 0.0
    g.best_w = 0.0
    g.dug = 0.0
    g.look = None
    g.hit = None
    g.hint = ""
    g.step_t = 0.0
    g.cam = (0, 2, 0, 0, 2, -1, 70)
    g.trees = []
    for i in range(46):
        a = i * 2.399
        r = 29 + (i * 37 % 19)
        g.trees.append((math.cos(a) * r, math.sin(a) * r, 0.8 + (i * 13 % 7) / 7.0))


def shovel_kind():
    return "bigshovel" if g.own.get("bigshovel") else "shovel"


# ---------------------------------------------------------------- standing and walking
def blocked_xz(x, z, r=0.3):
    if not in_plot(x, z, r):
        return True
    if abs(x - SHED[0]) < 2.0 + r and abs(z - SHED[1]) < 1.5 + r:
        return True
    for v in (g.digger, g.truck):
        if v is not None and g.ride is not v:
            for c in vehicle_circles(v):
                if hdist(x, z, c[0], c[1]) < c[2] + r:
                    return True
    return False


def can_step(x, z, feet):
    if blocked_xz(x, z):
        return False
    return ground_h(x, z) <= feet + STEP


def on_ladder():
    for L in g.ladders:
        top = ladder_top(L)
        # nearest point on the ladder's line, across the ground
        ax, az = L["x"], L["z"]
        bx, bz = top[0], top[2]
        dx, dz = bx - ax, bz - az
        ll = dx * dx + dz * dz
        t = 0.0 if ll < 1e-6 else clamp(((g.px - ax) * dx + (g.pz - az) * dz) / ll, 0.0, 1.0)
        if hdist(g.px, g.pz, ax + dx * t, az + dz * t) < 0.75 and L["y"] - 0.4 <= g.py <= top[1] - 0.2:
            return L
    return None


def update_walk(dt):
    if g.ride is not None:
        return
    fx = math.sin(g.yaw)
    fz = -math.cos(g.yaw)
    rx = -fz
    rz = fx
    mx = 0.0
    mz = 0.0
    if key("w"):
        mx += fx
        mz += fz
    if key("s"):
        mx -= fx
        mz -= fz
    if key("d"):
        mx += rx
        mz += rz
    if key("a"):
        mx -= rx
        mz -= rz
    lad = on_ladder()
    climbing = lad is not None and key("w")
    n = math.sqrt(mx * mx + mz * mz)
    if n > 0:
        sp = WALK * (0.7 if g.holding else 1.0) * dt / n
        nx = g.px + mx * sp
        nz = g.pz + mz * sp
        if can_step(nx, g.pz, g.py) and barrow_ok(nx, g.pz):
            g.px = nx
        if can_step(g.px, nz, g.py) and barrow_ok(g.px, nz):
            g.pz = nz
        if g.on_ground:
            g.bob += dt * 9
            g.step_t += dt
            if g.step_t > 0.42:
                g.step_t = 0.0
                sfx("step", 0.5)
    gh = ground_h(g.px, g.pz)
    if lad is not None and (climbing or (not g.on_ground and g.vy <= 0)):
        g.vy = 0.0
        if climbing:
            g.py += 2.6 * dt
            g.bob += dt * 6
        g.on_ground = False
        if g.py <= gh:
            g.py = gh
            g.on_ground = True
    else:
        if g.on_ground and btnp(4) and not g.holding:
            g.vy = JUMP
            g.on_ground = False
        if g.py > gh + 0.02 or g.vy > 0:
            g.vy -= GRAV * dt
            g.py += g.vy * dt
            g.on_ground = False
        if g.py <= gh:
            if g.vy < -9:
                sfx("land", 0.4)
            g.py = gh
            g.vy = 0.0
            g.on_ground = True
    if g.holding:
        place_barrow()
    pick_up_nuggets()


# ---------------------------------------------------------------- looking at things
def eye():
    return (g.px, g.py + EYE + math.sin(g.bob) * 0.03, g.pz)


def update_look():
    o = eye()
    f = fwd()
    g.hit = ground_ray(o[0], o[1], o[2], f[0], f[1], f[2], 40)
    best = None
    bd = 1e9
    if g.hit is not None:
        bd = math.sqrt(vdot(vsub(g.hit, o), vsub(g.hit, o)))
    things = []
    if g.barrow is not None and not g.holding:
        b = g.barrow
        things.append(("barrow", (b["x"], b["y"] + 0.5, b["z"]), 0.7))
    if g.hoist is not None:
        h = g.hoist
        things.append(("bucket", bucket_pos(), 0.6))
        things.append(("hoist", (h["x"], h["top"] - 0.4, h["z"]), 0.8))
    for L in g.ladders:
        top = ladder_top(L)
        things.append(("ladder", vlerp((L["x"], L["y"], L["z"]), top, 0.35), 0.7))
        things.append(("ladder", vlerp((L["x"], L["y"], L["z"]), top, 0.75), 0.7))
    for nm in ("digger", "truck"):
        v = getattr(g, nm)
        if v is not None:
            things.append((nm, (v["x"], v["y"] + 1.2, v["z"]), 1.5))
    things.append(("shed", (SHED[0], 1.4, SHED[1] + 1.5), 1.6))
    for kind, pt, rad in things:
        a = ray_ball(o, f, pt, rad, 6.0)
        if a is not None and a < bd + 0.3:
            bd = a
            best = (kind, pt)
    g.look = best


def hint_for_look():
    if g.look is None:
        return ""
    k = g.look[0]
    d = hdist(g.px, g.pz, g.look[1][0], g.look[1][2])
    if k == "barrow" and d < 3:
        return "E  PUSH THE BARROW"
    if k in ("bucket", "hoist") and d < 4:
        h = g.hoist
        s = "E  HAUL UP" if h["state"] == "rest" and h["load"] > 0 else ""
        if h["state"] == "rest" and h["load"] <= 0:
            s = "THROW DIRT IN THE BUCKET"
        return s + ("    R  PICK UP" if h["state"] == "rest" else "")
    if k == "ladder" and d < 3:
        return "R  PICK UP LADDER"
    if k in ("digger", "truck") and d < 4:
        return "E  GET IN"
    if k == "shed" and d < 5:
        return "E  SHOP  (SELL ORE, BUY TOOLS)"
    return ""


# ---------------------------------------------------------------- the shovel
def container_at(x, z, y):
    """A bucket, barrow or truck bed that a load landing at (x, z) falls into."""
    if g.hoist is not None and g.hoist["state"] == "rest":
        b = bucket_pos()
        if hdist(x, z, b[0], b[2]) < 0.55 and abs(y - b[1]) < 1.5:
            return "bucket"
    if g.barrow is not None:
        b = g.barrow
        if hdist(x, z, b["x"], b["z"]) < 0.6 and abs(y - b["y"]) < 1.5:
            return "barrow"
    if g.truck is not None:
        c = bed_center()
        if hdist(x, z, c[0], c[2]) < 1.3 and g.truck["tip"] < 0.05:
            return "truck"
    return None


def fill(dest, vol, x, z):
    """Puts loose dirt into a container (what doesn't fit spills next to it) or on the ground."""
    if dest == "bucket":
        h = g.hoist
        room = HOIST_CAP[1 if g.own.get("winch") else 0] - h["load"]
        put = clamp(vol, 0.0, max(room, 0.0))
        h["load"] += put
        vol -= put
    elif dest == "barrow":
        room = BARROW_CAP - g.barrow["load"]
        put = clamp(vol, 0.0, max(room, 0.0))
        g.barrow["load"] += put
        vol -= put
    elif dest == "truck":
        room = TRUCK_CAP - g.truck["load"]
        put = clamp(vol, 0.0, max(room, 0.0))
        g.truck["load"] += put
        vol -= put
    if vol > 1e-4:
        ground_dump(x, z, vol, 0.32)


def use_shovel():
    o = eye()
    sh = SHOVELS[shovel_kind()]
    if g.load <= 0:
        if g.hit is None:
            return
        d = math.sqrt(vdot(vsub(g.hit, o), vsub(g.hit, o)))
        if d > REACH:
            say("TOO FAR TO DIG", 0xc0c0c0)
            return
        if not in_plot(g.hit[0], g.hit[2], 0.3):
            return
        if abs(g.hit[0] - SHED[0]) < 2.6 and abs(g.hit[2] - SHED[1]) < 2.1:
            say("NOT UNDER THE SHED", 0xc0c0c0)
            return
        b, l = ground_dig(g.hit[0], g.hit[1], g.hit[2], sh[2], sh[1])
        if b + l < 0.002:
            say("HIT BEDROCK", 0xc0c0c0)
            return
        g.load = b * BULK + l
        g.dug += b
        sfx("dig", 0.7)
        g.anim = "dig"
        g.anim_t = 0.0
        g.cool = sh[3]
        g.prev_rel = None
        for i in range(5):
            grain(g.hit[0], g.hit[1] + 0.05, g.hit[2], jit(1.0), 1.0 + rnd(1.5), jit(1.0), 0.5 + rnd(0.5))
        after_dig(g.hit[0], g.hit[1], g.hit[2], sh[2])
    else:
        throw_load()


# ---------------------------------------------------------------- flying dirt
GRAVITY = 9.8
GRAIN_COLS = (0x8a6440, 0x6e4e30, 0xa47c52, 0x5a3e26)
SPILL_SPEED = 5.0       # m/s: swing the blade faster than this and dirt flies off it


def jit(a):
    return (rnd(2.0) - 1.0) * a


def launch(x, y, z, vx, vy, vz, vol):
    """A clod of loose dirt flying through the air; it lands where it hits."""
    if vol > 1e-5:
        g.clumps.append([x, y, z, vx, vy, vz, vol, rnd(360.0)])


def grain(x, y, z, vx, vy, vz, life):
    """A crumb of dirt, just for looks: it bounces and rolls down slopes, then fades."""
    if len(g.grains) < 240:
        g.grains.append([x, y, z, vx, vy, vz, life, GRAIN_COLS[int(rnd(4)) % 4]])


def catcher(x, y, z):
    """The bucket, barrow or truck bed that a falling clod at (x, y, z) drops into, if any."""
    if g.hoist is not None and g.hoist["state"] == "rest":
        b = bucket_pos()
        s = 0.85 if g.own.get("winch") else 0.65
        if hdist(x, z, b[0], b[2]) < 0.3 * s + 0.12 and b[1] < y < b[1] + 0.6 * s:
            return "bucket"
    if g.barrow is not None:
        b = g.barrow
        if hdist(x, z, b["x"], b["z"]) < 0.5 and b["y"] + 0.3 < y < b["y"] + 0.8:
            return "barrow"
    v = g.truck
    if v is not None and v["tip"] < 0.05:
        R, U, F = flat_axes(v["yaw"])
        c = bed_center()
        lx = (x - c[0]) * R[0] + (z - c[2]) * R[2]
        lz = (x - c[0]) * F[0] + (z - c[2]) * F[2]
        if abs(lx) < 1.0 and abs(lz) < 1.45 and v["y"] + 1.0 < y < v["y"] + 1.95:
            return "truck"
    return None


def update_clumps(dt):
    keep = []
    landed = 0
    for c in g.clumps:
        ox, oy, oz = c[0], c[1], c[2]
        c[4] -= GRAVITY * dt
        c[0] += c[3] * dt
        c[1] += c[4] * dt
        c[2] += c[5] * dt
        if abs(c[0]) > 24.8 or abs(c[2]) > 24.8:
            continue                       # off the end of the world
        if c[4] < 0:
            dest = catcher(c[0], c[1], c[2])
            if dest is not None:
                fill(dest, c[6], c[0], c[2])
                landed += 1
                continue
        gh = ground_h(c[0], c[2])
        if c[1] <= gh:
            x, z = c[0], c[2]
            if gh > oy + 0.05:
                x, z = ox, oz              # it hit the side of a wall: it drops at the foot of it
            ground_dump(x, z, c[6], 0.16 + min(0.2, c[6] * 4))
            y = ground_h(x, z)
            for i in range(2 if c[6] > 0.004 else 1):
                grain(x, y + 0.05, z, c[3] * 0.3 + jit(0.8), 0.8 + rnd(1.0), c[5] * 0.3 + jit(0.8), 0.6 + rnd(0.6))
            landed += 1
            continue
        keep.append(c)
    g.clumps = keep
    if landed:
        ground_settle(12)          # it starts sliding the moment it lands
    if landed and g.land_t <= 0:
        sfx("land", min(0.6, 0.25 + 0.05 * landed))
        g.land_t = 0.09


def update_grains(dt):
    keep = []
    for gr in g.grains:
        gr[6] -= dt
        if gr[6] <= 0:
            continue
        gr[4] -= GRAVITY * dt
        gr[0] += gr[3] * dt
        gr[1] += gr[4] * dt
        gr[2] += gr[5] * dt
        gh = ground_h(gr[0], gr[2])
        if gr[1] <= gh + 0.025:
            gr[1] = gh + 0.025
            if gr[4] < -1.5:
                gr[4] *= -0.25             # a little bounce
            else:
                gr[4] = 0.0
            # roll down the slope under it
            sx = (ground_h(gr[0] + 0.15, gr[2]) - ground_h(gr[0] - 0.15, gr[2])) / 0.3
            sz = (ground_h(gr[0], gr[2] + 0.15) - ground_h(gr[0], gr[2] - 0.15)) / 0.3
            gr[3] -= sx * GRAVITY * 0.55 * dt
            gr[5] -= sz * GRAVITY * 0.55 * dt
            f = max(0.0, 1.0 - 2.2 * dt)
            gr[3] *= f
            gr[5] *= f
        keep.append(gr)
    g.grains = keep
    # crumbs tumble wherever the pile is actually sliding
    budget = 12
    o = eye() if g.ride is None else eye_ride()
    for sl in ground_slides():
        if budget <= 0:
            break
        if abs(sl[0] - o[0]) > 30 or abs(sl[2] - o[2]) > 30:
            continue
        if rnd(1.0) < min(1.0, sl[5] * 70):
            sp = 0.6 + rnd(1.2)
            grain(sl[0] + jit(0.12), sl[1] + 0.03, sl[2] + jit(0.12), sl[3] * sp, 0.3, sl[4] * sp, 0.6 + rnd(0.8))
            budget -= 1


def throw_load():
    """Flings what's on the shovel at what you're aiming at, as a handful of clods on real arcs.
    You can only lift it so high: aim up at a high ledge and it hits the wall and falls back."""
    o = eye()
    f = fwd()
    tip = shovel_tip_now()
    tgt = None
    bd = 1e9
    pts = []
    if g.hoist is not None and g.hoist["state"] == "rest":
        b = bucket_pos()
        pts.append(((b[0], b[1] + 0.3, b[2]), 0.5))
    if g.barrow is not None:
        pts.append(((g.barrow["x"], g.barrow["y"] + 0.6, g.barrow["z"]), 0.6))
    if g.truck is not None:
        pts.append((bed_center(), 1.4))
    for pt, rad in pts:
        a = ray_ball(o, f, pt, rad, THROW + 1)
        if a is not None and a < bd:
            bd = a
            tgt = pt
    if tgt is None:
        if g.hit is not None and hdist(g.hit[0], g.hit[2], o[0], o[2]) <= THROW:
            tgt = g.hit
        else:
            hl = max(math.sqrt(f[0] * f[0] + f[2] * f[2]), 0.05)
            x = o[0] + f[0] / hl * THROW
            z = o[2] + f[2] / hl * THROW
            tgt = (x, ground_h(x, z), z)
    dx = tgt[0] - tip[0]
    dz = tgt[2] - tip[2]
    dy = tgt[1] - tip[1]
    d = math.sqrt(dx * dx + dz * dz)
    T = 0.3 + 0.075 * d
    vmax = math.sqrt(2 * GRAVITY * max(0.2, g.py + LIFT - tip[1]))
    n = clamp(int(g.load / 0.012) + 2, 3, 8)
    for i in range(n):
        k = 1.0 + jit(0.08)
        vy = min((dy + 0.5 * GRAVITY * T * T) / T, vmax) * (1.0 + jit(0.06))
        launch(tip[0], tip[1], tip[2], dx / T * k + jit(0.25), vy, dz / T * k + jit(0.25), g.load / n)
    g.load = 0.0
    sfx("throw", 0.6)
    g.anim = "throw"
    g.anim_t = 0.0
    g.cool = 0.3


def spill(dt):
    """Swing a loaded shovel round too fast and the dirt flies off it."""
    if g.ride is not None or g.load <= 0 or g.anim == "dig" and g.anim_t < 0.3:
        g.prev_rel = None
        return
    rel = vsub(shovel_tip_now(), eye())
    prev = g.prev_rel
    g.prev_rel = rel
    if prev is None or dt <= 0:
        return
    v = vmul(vsub(rel, prev), 1.0 / dt)
    sp = math.sqrt(vdot(v, v))
    if sp <= SPILL_SPEED:
        return
    frac = 1.0 - math.exp(-(sp - SPILL_SPEED) * 2.5 * dt)
    vol = g.load * frac
    if g.load - vol < 0.004:
        vol = g.load
    tip = shovel_tip_now()
    pv = g.pvel
    n = 1 if vol < 0.01 else 2
    for i in range(n):
        launch(tip[0], tip[1], tip[2], v[0] * 0.85 + pv[0] + jit(0.4), v[1] * 0.85 + pv[1] + jit(0.4) + 0.5,
               v[2] * 0.85 + pv[2] + jit(0.4), vol / n)
    g.load -= vol
    if g.spill_t <= 0:
        say("WHOA - IT FLEW OFF THE SHOVEL", 0xffb070)
        g.spill_t = 2.5


def shovel_pose():
    """Grip and blade of the shovel in your hands, in camera terms (right, up, forward)."""
    t = g.anim_t
    blade = (0.2, -0.42, 0.95)
    grip = (0.34, -0.36, 0.25)
    if g.anim == "dig":
        k = math.sin(clamp(t / 0.3, 0, 1) * math.pi)
        blade = (0.12, -0.42 - 0.35 * k, 0.95 + 0.45 * k)
        grip = (0.34, -0.3 + 0.08 * k, 0.25 + 0.25 * k)
    elif g.anim == "throw":
        k = math.sin(clamp(t / 0.28, 0, 1) * math.pi)
        blade = (0.1, -0.42 + 0.5 * k, 0.95 + 0.35 * k)
        grip = (0.34, -0.38 - 0.06 * k, 0.25 + 0.1 * k)
    if g.load > 0 and g.anim != "dig":
        blade = (blade[0], blade[1] + 0.06, blade[2])
    return grip, blade


def shovel_tip_now():
    """Where the blade is this instant (from where you're looking now, not last frame's camera)."""
    p = eye()
    f = fwd()
    r = vnorm(vcross(f, (0.0, 1.0, 0.0)))
    u = vcross(r, f)
    grip, blade = shovel_pose()
    return at(p, r, u, f, blade[0], blade[1], blade[2])


# ---------------------------------------------------------------- wheelbarrow
def place_barrow():
    b = g.barrow
    b["x"] = g.px + math.sin(g.yaw) * 1.25
    b["z"] = g.pz - math.cos(g.yaw) * 1.25
    b["yaw"] = g.yaw
    b["y"] = ground_h(b["x"], b["z"])


def barrow_ok(px, pz):
    if not g.holding:
        return True
    bx = px + math.sin(g.yaw) * 1.25
    bz = pz - math.cos(g.yaw) * 1.25
    if blocked_xz(bx, bz, 0.35):
        return False
    return ground_h(bx, bz) <= ground_h(px, pz) + 0.5


def tip_barrow():
    b = g.barrow
    if b["load"] <= 0:
        say("THE BARROW IS EMPTY", 0xc0c0c0)
        return
    fx = math.sin(g.yaw)
    fz = -math.cos(g.yaw)
    for i in range(6):
        launch(b["x"] + fx * 0.5 + jit(0.2), b["y"] + 0.6, b["z"] + fz * 0.5 + jit(0.2),
               fx * (1.0 + rnd(0.8)) + jit(0.3), 0.4 + rnd(0.6), fz * (1.0 + rnd(0.8)) + jit(0.3), b["load"] / 6)
    b["load"] = 0.0
    b["tip"] = 1.0
    sfx("land", 0.7)


# ---------------------------------------------------------------- ladders
def ladder_top(L):
    lean = math.radians(14)
    ln = L["len"]
    return (L["x"] + L["dx"] * math.sin(lean) * ln, L["y"] + math.cos(lean) * ln, L["z"] + L["dz"] * math.sin(lean) * ln)


def place_ladder():
    if len(g.ladders) >= g.own.get("ladder", 0):
        say("NO LADDERS LEFT - BUY ONE AT THE SHED", 0xc0c0c0)
        return
    fx = math.sin(g.yaw)
    fz = -math.cos(g.yaw)
    h = g.hit
    if h is not None and h[1] < g.py - 0.6 and hdist(h[0], h[2], g.px, g.pz) < 4.0:
        # looking down into the hole: stand it there, leaning back at you
        x, z = h[0], h[2]
        dx, dz = -fx, -fz
    else:
        # in the hole: stand it in front of you, leaning on the wall ahead
        x, z = g.px + fx * 0.45, g.pz + fz * 0.45
        dx, dz = fx, fz
    if not in_plot(x, z, 0.4):
        return
    g.ladders.append({"x": x, "z": z, "y": ground_h(x, z), "dx": dx, "dz": dz, "len": 4.6})
    sfx("click")


# ---------------------------------------------------------------- bucket and pulley
LEG_A = (0.5, 2.6, 4.7)


def hoist_legs(h):
    out = []
    for a in LEG_A:
        x = h["x"] + math.cos(a) * 1.5
        z = h["z"] + math.sin(a) * 1.5
        out.append((x, ground_h(x, z), z))
    return out


def place_hoist():
    if g.hoist is not None:
        say("THE HOIST IS ALREADY UP", 0xc0c0c0)
        return
    h = g.hit
    if h is None or hdist(h[0], h[2], g.px, g.pz) > 5.0 or not in_plot(h[0], h[2], 1.8):
        say("LOOK AT THE GROUND TO PUT IT", 0xc0c0c0)
        return
    g.hoist = {"x": h[0], "z": h[2], "top": 0.0, "by": h[1], "load": 0.0, "state": "rest", "t": 0.0,
               "side": (1.0, 0.0), "bx": h[0], "bz": h[2]}
    fix_hoist_top()
    sfx("click")


def fix_hoist_top():
    h = g.hoist
    hi = ground_h(h["x"], h["z"])
    for l in hoist_legs(h):
        hi = max(hi, l[1])
    h["top"] = hi + 2.7


def bucket_pos():
    h = g.hoist
    return (h["bx"], h["by"], h["bz"])


def haul():
    h = g.hoist
    if h["state"] != "rest" or h["load"] <= 0:
        return
    best = None
    bh = -1e9
    for i in range(8):
        a = i * math.pi / 4
        x = h["x"] + math.cos(a) * 1.9
        z = h["z"] + math.sin(a) * 1.9
        if not in_plot(x, z, 0.4):
            continue
        y = ground_h(x, z)
        if y > bh:
            bh = y
            best = (math.cos(a), math.sin(a))
    h["side"] = best if best is not None else (1.0, 0.0)
    h["state"] = "up"
    sfx("creak", 0.7)


def update_hoist(dt):
    h = g.hoist
    if h is None:
        return
    fix_hoist_top()
    sp = HOIST_SPEED[1 if g.own.get("winch") else 0]
    top = h["top"] - 0.75
    if h["state"] == "rest":
        h["bx"], h["bz"] = h["x"], h["z"]
        h["by"] = ground_h(h["x"], h["z"])
    elif h["state"] == "up":
        h["by"] += sp * dt
        if int(h["by"] * 2) != int((h["by"] - sp * dt) * 2):
            sfx("creak", 0.35)
        if h["by"] >= top:
            h["by"] = top
            h["state"] = "swing"
            h["t"] = 0.0
    elif h["state"] == "swing":
        h["t"] += dt * 1.6
        k = clamp(h["t"], 0.0, 1.0)
        h["bx"] = h["x"] + h["side"][0] * 1.7 * k
        h["bz"] = h["z"] + h["side"][1] * 1.7 * k
        if h["t"] >= 1.0:
            for i in range(5):
                launch(h["bx"] + jit(0.15), h["by"] + 0.2, h["bz"] + jit(0.15), h["side"][0] * (0.6 + rnd(0.8)),
                       0.3 + rnd(0.5), h["side"][1] * (0.6 + rnd(0.8)), h["load"] / 5)
            h["load"] = 0.0
            sfx("land", 0.7)
            h["state"] = "back"
            h["t"] = 0.0
    elif h["state"] == "back":
        h["t"] += dt * 1.6
        k = 1.0 - clamp(h["t"], 0.0, 1.0)
        h["bx"] = h["x"] + h["side"][0] * 1.7 * k
        h["bz"] = h["z"] + h["side"][1] * 1.7 * k
        if h["t"] >= 1.0:
            h["state"] = "down"
    elif h["state"] == "down":
        h["by"] -= sp * 1.4 * dt
        if h["by"] <= ground_h(h["x"], h["z"]):
            h["state"] = "rest"


# ---------------------------------------------------------------- machines
def vehicle_axes(v, half_len, half_w):
    """Its right, up and forward, tilted to sit on the ground, and how high its middle sits."""
    R, U, F = flat_axes(v["yaw"])
    fy = ground_h(v["x"] + F[0] * half_len, v["z"] + F[2] * half_len)
    by = ground_h(v["x"] - F[0] * half_len, v["z"] - F[2] * half_len)
    ry = ground_h(v["x"] + R[0] * half_w, v["z"] + R[2] * half_w)
    ly = ground_h(v["x"] - R[0] * half_w, v["z"] - R[2] * half_w)
    y = max((fy + by + ry + ly) / 4, ground_h(v["x"], v["z"]))
    F2 = vnorm((F[0] * half_len * 2, fy - by, F[2] * half_len * 2))
    R2 = vnorm((R[0] * half_w * 2, ry - ly, R[2] * half_w * 2))
    U2 = vnorm(vcross(R2, F2))
    R2 = vnorm(vcross(F2, U2))
    return R2, U2, F2, y


def vehicle_circles(v):
    F = (math.sin(v["yaw"]), -math.cos(v["yaw"]))
    if v["kind"] == "digger":
        return [(v["x"], v["z"], 1.3)]
    return [(v["x"] + F[0] * 1.4, v["z"] + F[1] * 1.4, 1.25), (v["x"] - F[0] * 1.2, v["z"] - F[1] * 1.2, 1.25)]


def spawn_vehicle(kind):
    x, z = -11.0, -16.5
    if kind == "truck":
        x, z = -6.0, -16.5
    v = {"kind": kind, "x": x, "z": z, "yaw": math.radians(90), "y": 0.0, "load": 0.0, "speed": 0.0,
         "tip": 0.0, "tipping": False, "arm": "rest", "t": 0.0, "goal": None, "cy": math.radians(90),
         "bucket": None, "from": None}
    setattr(g, kind, v)


def get_in(v):
    g.ride = v
    g.holding = False
    g.load = 0.0
    if v["kind"] == "digger":
        g.yaw = v["cy"]
    else:
        g.yaw = v["yaw"]
    music("engine", 0.25)


def get_out():
    v = g.ride
    R, U, F = flat_axes(v["yaw"])
    for side in (-2.2, 2.2, -3.2, 3.2):
        for back in (0.0, -2.5, 2.5):
            x = v["x"] + R[0] * side + F[0] * back
            z = v["z"] + R[2] * side + F[2] * back
            g.ride = None          # so the machine itself counts as in the way
            ok = not blocked_xz(x, z, 0.35)
            g.ride = v
            if ok:
                g.ride = None
                g.px, g.pz = x, z
                g.py = ground_h(x, z)
                g.vy = 0.0
                music(None)
                return
    say("NO ROOM TO GET OUT", 0xc0c0c0)


def drive_ok(v, nx, nz, nyaw, half_len):
    """Can it sit there? Not through the fence, the shed or the other machine, and not up a wall."""
    old = (v["x"], v["z"], v["yaw"])
    F = (math.sin(nyaw), -math.cos(nyaw))
    for s in (half_len, 0.0, -half_len):
        x = nx + F[0] * s
        z = nz + F[1] * s
        if not in_plot(x, z, 1.1) or (abs(x - SHED[0]) < 3.2 and abs(z - SHED[1]) < 2.7):
            return False
    other = g.truck if v["kind"] == "digger" else g.digger
    if other is not None:
        v["x"], v["z"], v["yaw"] = nx, nz, nyaw
        mine = vehicle_circles(v)
        v["x"], v["z"], v["yaw"] = old
        for a in mine:
            for b in vehicle_circles(other):
                if hdist(a[0], a[1], b[0], b[1]) < a[2] + b[2] - 0.2:
                    return False
    # slope: too steep to climb (going down anything is fine)
    fy = ground_h(nx + F[0] * half_len, nz + F[1] * half_len)
    by = ground_h(nx - F[0] * half_len, nz - F[1] * half_len)
    slope = abs(fy - by) / (half_len * 2)
    oldF = (math.sin(old[2]), -math.cos(old[2]))
    ofy = ground_h(old[0] + oldF[0] * half_len, old[1] + oldF[1] * half_len)
    oby = ground_h(old[0] - oldF[0] * half_len, old[1] - oldF[1] * half_len)
    if slope > 0.62 and slope > abs(ofy - oby) / (half_len * 2) + 0.001:
        return False
    # a sudden step (a wall, the lip of a hole you'd drive up out of)
    if ground_h(nx, nz) > ground_h(old[0], old[1]) + 0.45:
        return False
    return True


def update_digger(dt):
    v = g.digger
    if v is None:
        return
    R, U, F, y = vehicle_axes(v, 1.1, 0.8)
    v["y"] = y
    if g.ride is v:
        mv = (1 if key("w") else 0) - (1 if key("s") else 0)
        tn = (1 if key("d") else 0) - (1 if key("a") else 0)
        nyaw = v["yaw"] + tn * 1.1 * dt
        nx = v["x"] + math.sin(nyaw) * mv * 2.4 * dt
        nz = v["z"] - math.cos(nyaw) * mv * 2.4 * dt
        if (mv or tn) and drive_ok(v, nx, nz, nyaw, 1.1):
            dyaw = nyaw - v["yaw"]
            v["x"], v["z"], v["yaw"] = nx, nz, nyaw
            g.yaw += dyaw
        v["cy"] = g.yaw
    # the arm
    rest = digger_rest(v)
    if v["bucket"] is None:
        v["bucket"] = rest
    if v["arm"] == "rest":
        v["bucket"] = vlerp(v["bucket"], rest, clamp(dt * 8, 0, 1))
    elif v["arm"] in ("dig", "dump"):
        v["t"] += dt / 0.45
        k = clamp(v["t"], 0.0, 1.0)
        k = k * k * (3 - 2 * k)
        v["bucket"] = vlerp(v["from"], v["goal"], k)
        if v["t"] >= 1.0:
            gx, gy, gz = v["goal"]
            if v["arm"] == "dig":
                b, l = ground_dig(gx, gy, gz, 0.5, DIG_CAP / BULK)
                v["load"] = b * BULK + l
                g.dug += b
                if b + l < 0.005:
                    say("HIT BEDROCK", 0xc0c0c0)
                else:
                    sfx("dig", 1.0)
                after_dig(gx, gy, gz, 0.5)
            else:
                b = v["bucket"]
                for i in range(6):
                    launch(b[0] + jit(0.2), b[1] + 0.2, b[2] + jit(0.2), jit(0.6), -0.5 - rnd(0.8), jit(0.6), v["load"] / 6)
                v["load"] = 0.0
                sfx("land", 0.9)
            v["arm"] = "back"
            v["t"] = 0.0
            v["from"] = v["bucket"]
    elif v["arm"] == "back":
        v["t"] += dt / 0.35
        k = clamp(v["t"], 0.0, 1.0)
        v["bucket"] = vlerp(v["from"], rest, k)
        if v["t"] >= 1.0:
            v["arm"] = "rest"


def digger_pivot(v):
    R, U, F = flat_axes(v["cy"])
    return (v["x"] + F[0] * 0.55 + R[0] * 0.3, v["y"] + 1.35, v["z"] + F[2] * 0.55 + R[2] * 0.3)


def digger_rest(v):
    R, U, F = flat_axes(v["cy"])
    p = digger_pivot(v)
    return (p[0] + F[0] * 2.6, v["y"] + 0.9, p[2] + F[2] * 2.6)


def digger_click():
    v = g.digger
    if v["arm"] != "rest":
        return
    o = eye_ride()
    f = fwd()
    h = ground_ray(o[0], o[1], o[2], f[0], f[1], f[2], 30)
    p = digger_pivot(v)
    if v["load"] <= 0:
        if h is None:
            return
        d = hdist(h[0], h[2], p[0], p[2])
        if d < DIG_REACH[0] or d > DIG_REACH[1] or h[1] < v["y"] - 3.8:
            say("OUT OF REACH", 0xc0c0c0)
            return
        if not in_plot(h[0], h[2], 0.4) or (abs(h[0] - SHED[0]) < 2.6 and abs(h[2] - SHED[1]) < 2.1):
            return
        v["arm"] = "dig"
        v["goal"] = (h[0], h[1], h[2])
    else:
        hx = f[0]
        hz = f[2]
        hl = math.sqrt(hx * hx + hz * hz)
        if hl < 0.05:
            return
        d = DIG_REACH[1] if h is None else clamp(hdist(h[0], h[2], p[0], p[2]), DIG_REACH[0], DIG_REACH[1])
        x = p[0] + hx / hl * d
        z = p[2] + hz / hl * d
        if not in_plot(x, z, 0.4):
            say("OVER THE FENCE", 0xc0c0c0)
            return
        gy = ground_h(x, z)
        dest = container_at(x, z, gy)
        top = v["y"] + 4.2
        if dest is None and gy > top:
            say("TOO HIGH TO REACH", 0xc0c0c0)
            return
        v["arm"] = "dump"
        v["goal"] = (x, max(gy + 0.8, v["y"] + 1.2) if dest is None else g.truck["y"] + 2.4, z)
    v["t"] = 0.0
    v["from"] = v["bucket"]


def elbow(p, b, l1, l2, F):
    """The bend between a boom from p and a stick reaching b, bent upward."""
    d = vsub(b, p)
    hl = math.sqrt(d[0] * d[0] + d[2] * d[2])
    if hl > 0.05:
        hx, hz = d[0] / hl, d[2] / hl
    else:
        hx, hz = F[0], F[2]
    dist = clamp(math.sqrt(vdot(d, d)), 0.3, l1 + l2 - 0.01)
    th = math.atan2(d[1], hl)
    a = math.acos(clamp((l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist), -1.0, 1.0))
    return (p[0] + hx * l1 * math.cos(th + a), p[1] + l1 * math.sin(th + a), p[2] + hz * l1 * math.cos(th + a))


def update_truck(dt):
    v = g.truck
    if v is None:
        return
    R, U, F, y = vehicle_axes(v, 1.8, 1.0)
    v["y"] = y
    if g.ride is v:
        acc = (1 if key("w") else 0) - (1 if key("s") else 0)
        tn = (1 if key("d") else 0) - (1 if key("a") else 0)
        v["speed"] += acc * 6.0 * dt
        if acc == 0:
            v["speed"] *= max(0.0, 1.0 - dt * 2.5)
        v["speed"] = clamp(v["speed"], -3.0, 7.0)
        nyaw = v["yaw"] + tn * v["speed"] * 0.35 * dt
        nx = v["x"] + math.sin(nyaw) * v["speed"] * dt
        nz = v["z"] - math.cos(nyaw) * v["speed"] * dt
        if abs(v["speed"]) > 0.01 or tn:
            if drive_ok(v, nx, nz, nyaw, 1.8):
                g.yaw += nyaw - v["yaw"]
                v["x"], v["z"], v["yaw"] = nx, nz, nyaw
            else:
                v["speed"] = 0.0
    if v["tipping"]:
        v["tip"] = min(1.0, v["tip"] + dt * 0.8)
        if v["tip"] > 0.45 and v["load"] > 0:
            pour = min(v["load"], dt * 1.2)
            v["load"] -= pour
            bx = v["x"] - F[0] * 2.7
            bz = v["z"] - F[2] * 2.7
            launch(bx + R[0] * jit(0.8), v["y"] + 1.1, bz + R[2] * jit(0.8), -F[0] * (1.2 + rnd(1.0)), 0.2,
                   -F[2] * (1.2 + rnd(1.0)), pour)
        if v["tip"] >= 1.0 and v["load"] <= 0:
            v["tipping"] = False
    elif v["tip"] > 0:
        v["tip"] = max(0.0, v["tip"] - dt * 0.6)


def bed_center():
    v = g.truck
    R, U, F = flat_axes(v["yaw"])
    return (v["x"] - F[0] * 1.0, v["y"] + 1.4, v["z"] - F[2] * 1.0)


def eye_ride():
    v = g.ride
    if v["kind"] == "digger":
        R, U, F = flat_axes(v["cy"])
        return (v["x"] - R[0] * 0.55 + F[0] * 0.1, v["y"] + 2.45, v["z"] - R[2] * 0.55 + F[2] * 0.1)
    R, U, F, y = vehicle_axes(v, 1.8, 1.0)
    return at((v["x"], y, v["z"]), R, U, F, -0.4, 2.45, 1.75)


# ---------------------------------------------------------------- shop
def shop_rows():
    rows = []
    for it in ITEMS:
        k = it[0]
        owned = g.own.get(k, 0)
        state = "BUY"
        if k == "ladder":
            if owned >= MAX_LADDERS:
                state = "MAX"
        elif owned:
            state = "OWNED"
        if k == "winch" and not g.own.get("hoist"):
            state = "NEEDS HOIST"
        rows.append((it, state))
    return rows


def buy(it):
    k = it[0]
    if g.money < it[2]:
        say("NOT ENOUGH MONEY", 0xff8080)
        return
    g.money -= it[2]
    g.own[k] = g.own.get(k, 0) + 1
    sfx("cash")
    say("BOUGHT " + it[1], 0xa0ffa0)
    if k == "barrow" and g.barrow is None:
        g.barrow = {"x": SHED[0] + 3.4, "z": SHED[1] + 3.2, "yaw": 0.0, "y": 0.0, "load": 0.0, "tip": 0.0}
        g.barrow["y"] = ground_h(g.barrow["x"], g.barrow["z"])
    if k == "ladder":
        g.tool = 1
    if k == "hoist":
        g.tool = 2
    if k in ("digger", "truck"):
        spawn_vehicle(k)
    save_game()


def sell_all():
    v = pocket_value()
    if v <= 0:
        return
    g.money += v
    g.pocket = {}
    sfx("cash")
    say("SOLD FOR $" + str(v), 0xa0ffa0)


def shop_layout():
    """Screen rectangles: (x, y, w, h, action)."""
    out = [(240, 34, 58, 14, ("close",)), (22, 196, 100, 16, ("sell",))]
    y = 54
    for it, state in shop_rows():
        if state == "BUY":
            out.append((262, y, 36, 15, ("buy", it)))
        y += 20
    return out


def update_shop():
    if keyp("e") or keyp("escape") or keyp("tab"):
        g.shop = False
        return
    if mouse_locked():
        mouse_lock(False)
    if mouse_btnp(0):
        mx, my = mouse_x(), mouse_y()
        for x, y, w, h, act in shop_layout():
            if x <= mx < x + w and y <= my < y + h:
                if act[0] == "close":
                    g.shop = False
                elif act[0] == "sell":
                    sell_all()
                else:
                    buy(act[1])
                return


def draw_shop():
    rect(14, 26, 292, 192, 0xe8201810)
    rect(14, 26, 292, 1, 0xf0c060)
    text("PILE SUPPLY", 22, 34, 0xf0c060)
    text("$" + str(g.money), 170, 34, 0xa0ffa0)
    mx, my = mouse_x(), mouse_y()
    for x, y, w, h, act in shop_layout():
        hot = x <= mx < x + w and y <= my < y + h
        rect(x, y, w, h, 0x806040 if hot else 0x503a26)
    text("CLOSE", 252, 37, 0xffffff)
    # items
    y = 54
    for it, state in shop_rows():
        col = 0xffffff if state == "BUY" and g.money >= it[2] else 0x9a9a9a
        if state != "BUY":
            col = 0x7a8a7a
        name = it[1]
        if it[0] == "ladder":
            name += " (" + str(g.own.get("ladder", 0)) + "/" + str(MAX_LADDERS) + ")"
        text(name, 136, y + 1, col, True)
        text(it[3], 136, y + 9, 0xb0a080, True)
        text("$" + str(it[2]), 226, y + 1, col, True)
        if state == "BUY":
            text("BUY", 270, y + 4, 0xffffff)
        else:
            text(state, 262, y + 4, 0x90a090, True)
        y += 20
    # ore
    text("YOUR ORE", 22, 54, 0xf0c060)
    yy = 66
    for i in range(len(ORES)):
        n = g.pocket.get(i, 0)
        if n:
            rect(22, yy + 1, 6, 6, ORES[i][2])
            text(ORES[i][0] + " x" + str(n), 32, yy, 0xffffff, True)
            text("$" + str(ORES[i][1] * n), 96, yy, 0xa0ffa0, True)
            yy += 9
    if yy == 66:
        text("NOTHING YET", 32, 66, 0x9a9a9a, True)
        text("DIG DEEPER FOR", 32, 78, 0x9a9a9a, True)
        text("BETTER STUFF", 32, 86, 0x9a9a9a, True)
    text("SELL ALL $" + str(pocket_value()), 28, 200, 0xffffff)
    rect(mx, my, 2, 2, 0xffffff)


# ---------------------------------------------------------------- update
def interact():
    if g.ride is not None:
        get_out()
        return
    if g.holding:
        g.holding = False
        sfx("click")
        return
    k = g.look[0] if g.look is not None else None
    d = 99.0 if g.look is None else hdist(g.px, g.pz, g.look[1][0], g.look[1][2])
    if k == "barrow" and d < 3:
        g.holding = True
        g.tool = 0
        sfx("click")
        return
    if k in ("bucket", "hoist") and d < 4:
        haul()
        return
    if k in ("digger", "truck") and d < 4:
        get_in(getattr(g, k))
        return
    if k == "shed" and d < 5:
        g.shop = True
        sfx("click")
        return
    # nothing looked at: the nearest handy thing
    if g.hoist is not None and hdist(g.px, g.pz, g.hoist["x"], g.hoist["z"]) < 2.2:
        haul()
        return
    if hdist(g.px, g.pz, SHED[0], SHED[1] + 1.5) < 3.5:
        g.shop = True
        sfx("click")


def pick_up():
    if g.look is None:
        return
    k = g.look[0]
    if k == "ladder":
        best = None
        for L in g.ladders:
            if best is None or hdist(L["x"], L["z"], g.look[1][0], g.look[1][2]) < hdist(best["x"], best["z"], g.look[1][0], g.look[1][2]):
                best = L
        if best is not None:
            g.ladders.remove(best)
            say("LADDER PICKED UP", 0xc0c0c0)
            g.tool = 1
            sfx("click")
    elif k in ("hoist", "bucket") and g.hoist["state"] == "rest":
        if g.hoist["load"] > 0:
            ground_dump(g.hoist["x"], g.hoist["z"], g.hoist["load"], 0.3)
        g.hoist = None
        g.tool = 2
        say("HOIST PICKED UP", 0xc0c0c0)
        sfx("click")


def update_tools():
    if keyp("1"):
        g.tool = 0
    if keyp("2"):
        g.tool = 1
    if keyp("3"):
        g.tool = 2
    w = mouse_wheel()
    if w:
        g.tool = (g.tool + (1 if w < 0 else -1)) % 3
    if g.tool == 1 and not g.own.get("ladder"):
        g.tool = 0 if w >= 0 else 2
    if g.tool == 2 and not g.own.get("hoist"):
        g.tool = 0


def update_stats():
    p = ground_pile(0.1)
    g.pile = p
    if p[0] > g.best_h + 0.05:
        if int(p[0]) > int(g.best_h) and p[0] >= 1:
            say("NEW HEIGHT: " + str(int(p[0])) + " M!", 0xffe060)
            sfx("cash", 0.6)
        g.best_h = p[0]
    g.best_h = max(g.best_h, p[0])
    g.best_w = max(g.best_w, p[3])
    g.holed = ground_hole()


# ---------------------------------------------------------------- saving
SAVE_EVERY = 60.0
SAVE_VERSION = 1
KEEP = ("money", "pocket", "found", "own", "tool", "best_h", "best_w", "dug", "px", "py", "pz", "yaw", "pitch",
        "barrow", "ladders", "hoist", "digger", "truck", "load")


def save_game():
    """Writes the game away: the ground to its own file, everything else as plain data. The ore
    regenerates the same every time, so only ore that's been dug at (taken, peeking, fallen out) is kept."""
    if (TEST and TEST[0] != "savetest") or not g.started:
        return
    if g.ride is not None:
        ride = g.ride["kind"]
        o = eye_ride()
        px, pz = o[0], o[2]
    else:
        ride = None
        px, pz = g.px, g.pz
    data = {"v": SAVE_VERSION, "ride": ride}
    for k in KEEP:
        data[k] = getattr(g, k)
    data["px"] = px
    data["pz"] = pz
    data["holding"] = g.holding
    ores = []
    for key in g.vox:
        lst = g.vox[key]
        for i in range(len(lst)):
            if lst[i][4] != 0:
                ores.append((key, i, lst[i][4]))
    data["ores"] = ores
    if ground_save() and save(data):
        g.save_t = SAVE_EVERY


def load_game():
    data = load()
    if data is None or data.get("v") != SAVE_VERSION or not ground_load():
        return False
    for k in KEEP:
        if k in data:
            setattr(g, k, data[k])
    g.holding = data.get("holding", False) and g.barrow is not None
    g.ride = None
    if data.get("ride") is not None and getattr(g, data["ride"]) is not None:
        get_in(getattr(g, data["ride"]))
    g.shown = []
    for key, i, st in data.get("ores", []):
        lst = voxel(key[0], key[1], key[2])
        if i < len(lst):
            lst[i][4] = st
            if st in (1, 2):
                g.shown.append(lst[i])
    g.pile = ground_pile(0.1)
    return True


def _quit():
    save_game()


def _init():
    psx(0, 0)
    make_dirt_texture()
    new_game()
    g.save_t = SAVE_EVERY
    g.has_save = save_exists() and not TEST
    g.confirm_new = False
    g.started = False
    g.hint_t = 0.0
    g.pile = (0.0, 0.0, 0.0, 0.0, 0.0)
    g.holed = (0.0, 0.0)
    g.auto = None
    if TEST:
        run_test()


def run_test():
    k = TEST[0]
    g.started = True
    if k == "pile":
        for i in range(TEST[1]):
            ground_dump(0.0, 0.0, BARROW_CAP, 0.4)
            ground_settle(40)
        ground_settle(3000)
        g.px, g.pz = 0.0, 9.0
        g.yaw = 0.0
        g.pitch = 0.05
    elif k == "hole":
        dig_pit(4.0, 2.0, TEST[1])
        g.px, g.pz = 4.0, 5.2
        g.yaw = 0.0
        g.pitch = -0.6
        g.money = 400
        g.own["barrow"] = 1
        g.own["ladder"] = 2
        g.own["hoist"] = 1
        g.barrow = {"x": 2.2, "z": 5.4, "yaw": 0.4, "y": 0.0, "load": 0.2, "tip": 0.0}
        g.ladders.append({"x": 4.6, "z": 3.4, "y": ground_h(4.6, 3.4), "dx": 0.0, "dz": 1.0, "len": 4.6})
        g.hoist = {"x": 3.3, "z": 2.0, "top": 0.0, "by": 0.0, "load": 0.2, "state": "rest", "t": 0.0,
                   "side": (1.0, 0.0), "bx": 3.3, "bz": 2.0}
        fix_hoist_top()
    elif k == "at":
        g.px, g.pz = TEST[1], TEST[2]
        g.yaw = math.radians(TEST[3])
        g.pitch = math.radians(TEST[4])
        if len(TEST) > 5:
            g.money = TEST[5]
    elif k == "shop":
        g.pocket = {0: 7, 1: 4, 2: 2, 3: 1, 6: 1}
        g.money = 320
        g.own["barrow"] = 1
        g.shop = True
    elif k == "ride":
        dig_pit(4.0, 0.0, 2.5)
        spawn_vehicle(TEST[1])
        v = getattr(g, TEST[1])
        v["x"], v["z"], v["yaw"] = 4.0, 5.5, 0.0
        if TEST[1] == "truck":
            v["load"] = 2.0
        update_digger(0.0)
        update_truck(0.0)
        get_in(v)
        g.pitch = -0.35
        if len(TEST) > 2:
            v["load"] = TEST[2]
    elif k == "savetest":
        # testing saves: ("savetest", "write") builds a pit and heap and saves; ("savetest", "read") loads it
        if TEST[1] == "write":
            dig_pit(4.0, 2.0, 2.0)
            g.money = 1234
            g.own["barrow"] = 1
            g.barrow = {"x": 2.2, "z": 5.4, "yaw": 0.4, "y": 0.0, "load": 0.2, "tip": 0.0}
            g.px, g.pz, g.yaw, g.pitch = 4.0, 6.5, 0.0, -0.5
            g.py = ground_h(g.px, g.pz)
            save_game()
            print("WROTE money=" + str(g.money) + " pile=" + str(ground_pile(0.1)) + " shown=" + str(len(g.shown)) + " pocket=" + str(g.pocket))
        else:
            ok = load_game()
            print("READ ok=" + str(ok) + " money=" + str(g.money) + " pile=" + str(ground_pile(0.1)) + " shown=" + str(len(g.shown)) + " pocket=" + str(g.pocket) + " barrow=" + str(g.barrow is not None))
        return
    elif k == "pour":
        g.px, g.pz = 0.0, 7.0
        g.yaw = 0.0
        g.pitch = 0.1
    elif k == "spin":
        g.px, g.pz = 0.0, 4.0
        g.yaw = 0.0
        g.pitch = -0.3
    elif k == "auto":
        g.auto = {"secs": TEST[1], "t": 0.0, "phase": "dig", "last": 0.0}
        g.px, g.pz = 0.0, 4.0
        g.yaw = 0.0
    g.py = ground_h(g.px, g.pz)


def dig_pit(x, z, depth):
    """Testing: digs a square pit out and heaps the earth beside it."""
    tot = 0.0
    for k in range(int(depth / 0.25) + 1):
        y = -k * 0.25
        for i in range(-6, 7):
            for j in range(-6, 7):
                b, l = ground_dig(x + i * 0.25, y, z + j * 0.25, 0.3, 1.0)
                tot += b * BULK + l
    for i in range(int(tot / 0.3) + 1):
        ground_dump(x - 6.0, z, min(0.3, tot), 0.5)
        tot -= 0.3
        ground_settle(20)
    ground_settle(3000)
    after_dig(x, -depth, z, 1.5)


def auto_play(dt):
    """Testing: digs at a spot and throws everything onto one heap, like a player who never stops."""
    a = g.auto
    a["t"] += dt
    if g.cool > 0:
        return
    if g.load <= 0:
        # keep the patch level: dig its highest spot, standing a metre south of it
        best = None
        for i in range(13):
            for j in range(13):
                x = -1.5 + i * 0.25
                z = j * 0.25
                h = ground_h(x, z)
                if best is None or h > best[2] + 0.01:
                    best = (x, z, h)
        tx, tz = best[0], best[1]
        g.px, g.pz = tx, tz + 1.0
        g.py = ground_h(g.px, g.pz)
        g.yaw = math.atan2(tx - g.px, -(tz - g.pz))
        g.pitch = math.atan2(best[2] - (g.py + EYE), max(hdist(tx, tz, g.px, g.pz), 0.1))
        update_look()
        use_shovel()
    else:
        tx, tz = 0.0, 8.0
        g.yaw = math.atan2(tx - g.px, -(tz - g.pz))
        g.pitch = 0.2
        update_look()
        use_shovel()
    if int(a["t"] / 20) != int(a["last"] / 20) or a["t"] >= a["secs"]:
        p = ground_pile(0.1)
        hd = ground_hole()
        print("AUTO t=" + str(int(a["t"])) + " dug=" + fmt_m(g.dug) + " pile_h=" + f"{p[0]:.2f}" + " w=" + fmt_m(p[3]) +
              " vol=" + fmt_m(p[4]) + " hole=" + fmt_m(hd[0]) + " ore=" + str(g.found) + " value=$" + str(pocket_value()))
    a["last"] = a["t"]


def _update():
    step = min(dt(), 0.05)
    update_game(step)


def update_game(dt):
    if not g.started:
        if g.has_save and keyp("n"):
            if g.confirm_new:
                save_delete()
                g.has_save = False
                g.started = True
                mouse_lock()
            g.confirm_new = True
        elif mouse_btnp(0) or keyp("enter") or keyp("space"):
            if g.has_save and not load_game():
                say("COULDN'T READ THE SAVE - STARTING FRESH", 0xff8080)
                new_game()
            g.started = True
            mouse_lock()
        return
    g.save_t -= dt
    if g.save_t <= 0:
        save_game()
        g.save_t = SAVE_EVERY
    for m in g.msgs:
        m[2] -= dt
    g.msgs = [m for m in g.msgs if m[2] > 0]
    if g.shop:
        update_shop()
        if not g.shop:
            mouse_lock()
        return
    if g.auto is not None:
        sub = 0.05
        for i in range(4):
            g.cool = max(0.0, g.cool - sub)
            g.anim_t += sub
            update_clumps(sub)
            update_grains(sub)
            auto_play(sub)
            ground_settle(4)
        update_stats()
        if g.auto["t"] >= g.auto["secs"]:
            g.auto = None
        return
    locked = mouse_locked()
    if not locked and mouse_btnp(0):
        mouse_lock()
        return
    if locked:
        g.yaw += mouse_dx() * SENS
        g.pitch = clamp(g.pitch - mouse_dy() * SENS, -1.45, 1.3)
    g.cool = max(0.0, g.cool - dt)
    g.anim_t += dt
    if g.barrow is not None and g.barrow.get("tip", 0) > 0:
        g.barrow["tip"] = max(0.0, g.barrow["tip"] - dt * 2.5)
    g.spill_t -= dt
    g.land_t -= dt
    if TEST and TEST[0] == "pour":
        launch(jit(0.1), max(4.0, ground_h(0, 0) + 1.5), jit(0.1), jit(0.3), 0.0, jit(0.3), 0.03)
    if TEST and TEST[0] == "spin":
        if g.load <= 0 and g.cool <= 0:
            g.load = 0.075
            g.prev_rel = None
        g.yaw += 9.0 * dt
    if g.ride is None:
        before = (g.px, g.py, g.pz)
        update_walk(dt)
        if dt > 0:
            g.pvel = vmul(vsub((g.px, g.py, g.pz), before), 1.0 / dt)
        update_look()
        update_tools()
        if keyp("e"):
            interact()
        elif keyp("r"):
            pick_up()
        elif locked and mouse_btnp(0) and g.cool <= 0:
            if g.holding:
                tip_barrow()
            elif g.tool == 0:
                use_shovel()
            elif g.tool == 1:
                place_ladder()
            else:
                place_hoist()
        g.hint = hint_for_look()
    else:
        v = g.ride
        if keyp("e"):
            get_out()
        elif locked and (mouse_btnp(0) or btnp(4)):
            if v["kind"] == "digger":
                digger_click()
            elif not v["tipping"] and v["load"] > 0:
                v["tipping"] = True
                sfx("creak")
        if v["kind"] == "digger":
            g.hint = "CLICK  " + ("DUMP" if v["load"] > 0 else "DIG") + "    WASD DRIVE    E GET OUT"
        else:
            g.hint = "CLICK  TIP THE BED    WASD DRIVE    E GET OUT"
    spill(dt)
    update_clumps(dt)
    update_grains(dt)
    update_hoist(dt)
    update_digger(dt)
    update_truck(dt)
    update_stats()


# ---------------------------------------------------------------- drawing
def draw_scenery():
    # grass out past the diggable ground (which covers -25..25)
    plane(0, -0.03, -72.5, 240, 95, GRASS, False)
    plane(0, -0.03, 72.5, 240, 95, GRASS, False)
    plane(-72.5, -0.03, 0, 95, 50, GRASS, False)
    plane(72.5, -0.03, 0, 95, 50, GRASS, False)
    for x, z, s in g.trees:
        cyl(x, 1.2 * s, z, 0.25 * s, 2.4 * s, 0x5a3e28)
        sphere(x, 3.2 * s, z, 1.6 * s, 0x3a7030)
        sphere(x + 0.5 * s, 3.9 * s, z - 0.3 * s, 1.1 * s, 0x447a36)
    # the neighbours
    for hx, hz, c in ((-6, 31, 0xd8c8a8), (9, 32, 0xa8b8c8), (33, -4, 0xc8a8a0), (-33, 8, 0xe0d8c0)):
        cube(hx, 2.0, hz, 7, 4, 6, c)
        shape("wedge", hx, 5.0, hz, 7.4, 2.0, 6.4, 0x8a3a2a)
        cube(hx, 1.0, hz - 3.02 if hz > 0 else hz + 3.02, 1.0, 2.0, 0.1, 0x5a3a24)
    # fence
    for i in range(41):
        a = -PLOT + i * 1.0
        for x, z in ((a, -PLOT), (a, PLOT), (-PLOT, a), (PLOT, a)):
            if i % 2 == 0:
                cube(x, 0.55, z, 0.12, 1.1, 0.12, 0xb09a78)
    for s in (-PLOT, PLOT):
        for yy in (0.45, 0.9):
            cube(0, yy, s, PLOT * 2, 0.07, 0.04, 0xc8b08a)
            cube(s, yy, 0, 0.04, 0.07, PLOT * 2, 0xc8b08a)


def draw_shed():
    x, z = SHED
    y = 0.0
    cube(x, y + 1.25, z, 4.0, 2.5, 3.0, 0x7a5a3a)
    shape("wedge", x, y + 3.0, z, 4.4, 1.0, 3.4, 0x5a5a62)
    cube(x, y + 1.0, z + 1.51, 1.2, 2.0, 0.05, 0x3a2818)
    cube(x, y + 2.15, z + 1.53, 2.6, 0.45, 0.04, 0xe8d8a0)
    cube(x - 1.4, y + 1.4, z + 1.52, 0.7, 0.5, 0.03, 0x88aacc)
    # crates of stuff out front
    cube(x + 1.6, 0.3, z + 2.0, 0.6, 0.6, 0.6, 0x9a7a4a)
    cube(x + 1.6, 0.8, z + 2.0, 0.4, 0.4, 0.4, 0xa88a5a)


def draw_sign_text():
    p = project(SHED[0], 2.15, SHED[1] + 1.56)
    if p is not None and p[2] < 14:
        text("SHOP", int(p[0]) - 12, int(p[1]) - 4, 0x3a2410, False)


def draw_ores():
    o = eye()
    for ore in g.shown:
        if abs(ore[0] - o[0]) > 22 or abs(ore[2] - o[2]) > 22:
            continue
        t = ORES[ore[3]]
        y = ore[1]
        if ore[4] == 2:
            y = ground_h(ore[0], ore[2]) + 0.06
        if t[3]:
            spin = t_now() * 60 + ore[0] * 50
            cube(ore[0], y, ore[2], 0.13, 0.13, 0.13, t[2], 45, spin, 45)
            if int(t_now() * 3 + ore[2] * 7) % 4 == 0:
                sphere(ore[0], y + 0.05, ore[2], 0.035, 0xffffff)
        else:
            sphere(ore[0], y, ore[2], 0.1, t[2])
            sphere(ore[0] + 0.05, y + 0.04, ore[2] - 0.03, 0.065, t[2])


def t_now():
    return t()


def draw_barrow():
    b = g.barrow
    if b is None:
        return
    R, U, F = flat_axes(b["yaw"])
    y = ground_h(b["x"], b["z"])
    tilt = 0.18 if g.holding else 0.0
    tilt -= b.get("tip", 0) * 0.9
    c = math.cos(tilt)
    s = math.sin(tilt)
    F2 = (F[0] * c, s, F[2] * c)
    U2 = vnorm(vcross(R, F2))
    U2 = (-U2[0], -U2[1], -U2[2]) if U2[1] < 0 else U2
    o = (b["x"], y + 0.55, b["z"])
    obox(o, R, U2, F2, 0.75, 0.35, 0.95, 0x3c7a9a)
    obox(at(o, R, U2, F2, 0, 0.16, 0), R, U2, F2, 0.62, 0.05, 0.82, 0x2a5870)
    if b["load"] > 0:
        k = b["load"] / BARROW_CAP
        obox(at(o, R, U2, F2, 0, 0.18 + 0.1 * k, 0), R, U2, F2, 0.6, 0.05 + 0.25 * k, 0.78, LOOSE)
    wheel = at(o, R, U2, F2, 0, -0.33, 0.55)
    rx, ry, rz = axes_to_euler(U2, R, vcross(U2, R))
    shape("cyl", wheel[0], wheel[1], wheel[2], 0.36, 0.1, 0.36, 0x222222, rx, -ry, rz)
    for side in (-0.28, 0.28):
        a = at(o, R, U2, F2, side, -0.05, 0.3)
        h = at(o, R, U2, F2, side * 1.3, 0.05, -1.05)
        tube(a[0], a[1], a[2], h[0], h[1], h[2], 0.025, 0x777777)
        leg = at(o, R, U2, F2, side, -0.3, -0.3)
        tube(a[0], a[1], a[2], leg[0], leg[1] - 0.2, leg[2], 0.02, 0x666666)


def draw_ladders():
    for L in g.ladders:
        foot = (L["x"], L["y"], L["z"])
        top = ladder_top(L)
        side = vnorm((-L["dz"], 0.0, L["dx"]))
        for s in (-0.22, 0.22):
            tube(foot[0] + side[0] * s, foot[1], foot[2] + side[2] * s,
                 top[0] + side[0] * s, top[1], top[2] + side[2] * s, 0.035, 0xc09a5a)
        n = int(L["len"] / 0.32)
        for i in range(1, n):
            p = vlerp(foot, top, i / n)
            tube(p[0] - side[0] * 0.22, p[1], p[2] - side[2] * 0.22, p[0] + side[0] * 0.22, p[1], p[2] + side[2] * 0.22,
                 0.022, 0xa8844a)


def draw_hoist():
    h = g.hoist
    if h is None:
        return
    top = (h["x"], h["top"], h["z"])
    for l in hoist_legs(h):
        tube(l[0], l[1], l[2], top[0], top[1], top[2], 0.06, 0x8a6a40)
    winch = g.own.get("winch")
    sphere(top[0], top[1], top[2], 0.14, 0x555555)
    # the arm the bucket swings out on
    sx = h["x"] + h["side"][0] * 1.7
    sz = h["z"] + h["side"][1] * 1.7
    tube(top[0], top[1], top[2], sx, top[1], sz, 0.045, 0x7a5a38)
    bp = bucket_pos()
    tube(bp[0], top[1], bp[2], bp[0], bp[1] + 0.55, bp[2], 0.012, 0xd0c8a0)
    if winch:
        cube(top[0], top[1] - 0.35, top[2], 0.35, 0.3, 0.3, 0xd0a020)
    cap = HOIST_CAP[1 if winch else 0]
    s = 0.85 if winch else 0.65
    cyl(bp[0], bp[1] + 0.25 * s, bp[2], 0.3 * s, 0.5 * s, 0x6a6e74)
    cyl(bp[0], bp[1] + 0.48 * s, bp[2], 0.27 * s, 0.05, 0x3a3a3a)
    if h["load"] > 0:
        k = h["load"] / cap
        sphere(bp[0], bp[1] + (0.35 + 0.15 * k) * s, bp[2], 0.24 * s, LOOSE)
    tube(bp[0] - 0.3 * s, bp[1] + 0.5 * s, bp[2], bp[0], bp[1] + 0.55 + 0.2 * s, bp[2], 0.012, 0x444444)
    tube(bp[0] + 0.3 * s, bp[1] + 0.5 * s, bp[2], bp[0], bp[1] + 0.55 + 0.2 * s, bp[2], 0.012, 0x444444)


def draw_digger():
    v = g.digger
    if v is None:
        return
    R, U, F, y = vehicle_axes(v, 1.1, 0.8)
    o = (v["x"], y, v["z"])
    for s in (-0.62, 0.62):
        obox(at(o, R, U, F, s, 0.28, 0), R, U, F, 0.38, 0.5, 2.3, 0x2a2a2a)
        obox(at(o, R, U, F, s, 0.28, 0), R, U, F, 0.4, 0.3, 2.0, 0x4a4a4a)
    obox(at(o, R, U, F, 0, 0.62, 0), R, U, F, 0.9, 0.2, 1.0, 0x3a3a3a)
    # the cab swings on top
    cR, cU, cF = flat_axes(v["cy"])
    c = (o[0], y + 1.05, o[2])
    obox(c, cR, cU, cF, 1.6, 0.6, 1.7, 0xf0b018)
    obox(at(c, cR, cU, cF, -0.35, 0.9, 0.05), cR, cU, cF, 0.85, 1.2, 0.95, 0xf0b018)
    if g.ride is not v:
        obox(at(c, cR, cU, cF, -0.35, 1.0, 0.53), cR, cU, cF, 0.75, 0.7, 0.04, 0x8ab8d8)
    obox(at(c, cR, cU, cF, 0.0, 0.1, -0.95), cR, cU, cF, 1.5, 0.55, 0.35, 0x444444)
    p = digger_pivot(v)
    b = v["bucket"] if v["bucket"] is not None else digger_rest(v)
    e = elbow(p, (b[0], b[1] + 0.45, b[2]), 2.7, 2.3, cF)
    tube(p[0], p[1], p[2], e[0], e[1], e[2], 0.13, 0xf0b018)
    tube(e[0], e[1], e[2], b[0], b[1] + 0.45, b[2], 0.09, 0xd8a014)
    sphere(e[0], e[1], e[2], 0.15, 0x555555)
    # the bucket, teeth down
    obox((b[0], b[1] + 0.22, b[2]), cR, cU, cF, 0.7, 0.45, 0.5, 0x3a3a3a)
    if v["load"] > 0:
        sphere(b[0], b[1] + 0.48, b[2], 0.3, LOOSE)


def draw_truck():
    v = g.truck
    if v is None:
        return
    R, U, F, y = vehicle_axes(v, 1.8, 1.0)
    o = (v["x"], y, v["z"])
    for f in (1.6, -0.9, -1.8):
        for s in (-0.95, 0.95):
            w = at(o, R, U, F, s, 0.48, f)
            rx, ry, rz = axes_to_euler(U, R, vcross(U, R))
            shape("cyl", w[0], w[1], w[2], 0.95, 0.32, 0.95, 0x1e1e1e, rx, -ry, rz)
    obox(at(o, R, U, F, 0, 0.85, 0.0), R, U, F, 1.8, 0.3, 4.6, 0x333333)
    obox(at(o, R, U, F, 0, 1.75, 1.75), R, U, F, 2.0, 1.5, 1.2, 0xd03a2a)
    if g.ride is not v:
        obox(at(o, R, U, F, 0, 2.1, 2.36), R, U, F, 1.7, 0.6, 0.04, 0x8ab8d8)
    # the bed tips up about its back edge
    tip = v["tip"] * 0.85
    c = math.cos(tip)
    s = math.sin(tip)
    hinge = at(o, R, U, F, 0, 1.05, -2.25)
    bF = vnorm((F[0] * c + U[0] * s, F[1] * c + U[1] * s, F[2] * c + U[2] * s))
    bU = vnorm(vcross(R, bF))
    bU = bU if bU[1] > 0 else (-bU[0], -bU[1], -bU[2])
    bc = at(hinge, R, bU, bF, 0, 0.45, 1.5)
    obox(at(hinge, R, bU, bF, 0, 0.05, 1.5), R, bU, bF, 2.1, 0.1, 3.0, 0x8a8a7a)
    for sd in (-1.0, 1.0):
        obox(at(hinge, R, bU, bF, sd, 0.45, 1.5), R, bU, bF, 0.08, 0.8, 3.0, 0x9a9a8a)
    obox(at(hinge, R, bU, bF, 0, 0.45, 2.97), R, bU, bF, 2.1, 0.8, 0.08, 0x9a9a8a)
    if v["load"] > 0:
        k = v["load"] / TRUCK_CAP
        obox(at(hinge, R, bU, bF, 0, 0.12 + 0.35 * k, 1.5), R, bU, bF, 1.9, 0.1 + 0.7 * k, 2.8, LOOSE)


def draw_viewmodel():
    if g.ride is not None or g.holding or g.tool != 0:
        if g.tool == 1 and g.ride is None and not g.holding:
            p, f, r, u, th = cam_basis()
            a = at(p, r, u, f, 0.3, -0.5, 0.5)
            b = at(p, r, u, f, 0.25, 0.1, 0.9)
            for s in (-0.12, 0.12):
                tube(a[0] + r[0] * s, a[1], a[2] + r[2] * s, b[0] + r[0] * s, b[1], b[2] + r[2] * s, 0.02, 0xc09a5a)
        return
    p, f, r, u, th = cam_basis()
    grip, blade = shovel_pose()
    gp = at(p, r, u, f, grip[0], grip[1], grip[2])
    bp = at(p, r, u, f, blade[0], blade[1], blade[2])
    big = shovel_kind() == "bigshovel"
    tube(gp[0], gp[1], gp[2], bp[0], bp[1], bp[2], 0.022, 0x9a6a3a)
    cube(gp[0], gp[1], gp[2], 0.08, 0.04, 0.04, 0x222222)
    d = vnorm(vsub(bp, gp))
    side = vnorm(vcross(d, u))
    nrm = vnorm(vcross(side, d))
    w = 0.3 if big else 0.22
    c = vadd(bp, vmul(d, 0.12))
    obox(c, side, nrm, d, w, 0.02, 0.28 if big else 0.24, 0x8a9098)
    if g.load > 0:
        k = clamp(g.load / (SHOVELS[shovel_kind()][1] * BULK), 0.3, 1.2)
        obox(vadd(c, vmul(nrm, 0.04 * k)), side, nrm, d, w * 0.85, 0.08 * k, 0.2, LOOSE)


def draw_clumps():
    for c in g.clumps:
        sz = clamp(c[6] ** 0.3333 * 0.6, 0.06, 0.3)
        sp = c[7] + t_now() * 400
        cube(c[0], c[1], c[2], sz, sz * 0.75, sz, LOOSE, sp, sp * 0.7, 20)
    for gr in g.grains:
        cube(gr[0], gr[1], gr[2], 0.05, 0.04, 0.05, gr[7])


def draw_peak_marker():
    p = g.pile
    if p[0] < 0.3:
        return
    y = ground_h(p[1], p[2])
    cube(p[1], y + 0.6, p[2], 0.05, 1.2, 0.05, 0xe0e0e0)
    cube(p[1] + 0.2, y + 1.08, p[2], 0.36, 0.22, 0.02, 0xe83a2a)
    s = project(p[1], y + 1.5, p[2])
    if s is not None and 0 < s[0] < 320 and 0 < s[1] < 240:
        lbl = fmt_m(p[0]) + "M"
        rect(int(s[0]) - len(lbl) * 3 - 3, int(s[1]) - 6, len(lbl) * 6 + 6, 11, 0xa0101010)
        text(lbl, int(s[0]) - len(lbl) * 3, int(s[1]) - 5, 0xffe060, True)


def draw_world():
    cls(SKY)
    fog(SKY, 30, 70)
    light(-0.45, -1.0, -0.3, 0.42)
    draw_scenery()
    ground_draw("dirt")
    draw_shed()
    draw_ores()
    draw_barrow()
    draw_ladders()
    draw_hoist()
    draw_digger()
    draw_truck()
    draw_clumps()


def hud_box(x, y, w, h):
    rect(x, y, w, h, 0xb0101010)


def draw_hud():
    p = g.pile
    hud_box(4, 4, 112, 44)
    text("PILE", 8, 7, 0xf0c060, True)
    text(fmt_m(p[0]) + " M TALL", 8, 15, 0xffffff)
    text(fmt_m(p[3]) + " M WIDE", 8, 25, 0xffffff)
    text(fmt_m(p[4]) + " M3   BEST " + fmt_m(g.best_h) + "/" + fmt_m(g.best_w), 8, 37, 0xb0b0b0, True)
    hud_box(236, 4, 80, 34)
    text("$" + str(g.money), 242, 7, 0xa0ffa0)
    text("ORE $" + str(pocket_value()), 242, 18, 0xffe0a0, True)
    text("HOLE " + fmt_m(max(0.0, g.holed[0])) + " M", 242, 28, 0xb0b0b0, True)
    # tool bar
    if g.ride is None:
        names = ["1 " + SHOVELS[shovel_kind()][0]]
        if g.own.get("ladder"):
            names.append("2 LADDER x" + str(g.own["ladder"] - len(g.ladders)))
        if g.own.get("hoist"):
            names.append("3 HOIST" + (" (UP)" if g.hoist is not None else ""))
        x = 6
        for i in range(len(names)):
            sel = (i == g.tool) and not g.holding
            w = len(names[i]) * 4 + 8
            rect(x, 222, w, 13, 0xd0402c18 if sel else 0x90101010)
            if sel:
                rect(x, 222, w, 1, 0xf0c060)
            text(names[i], x + 4, 226, 0xffffff if sel else 0x9a9a9a, True)
            x += w + 3
        if g.holding:
            b = g.barrow
            text("BARROW " + str(int(100 * b["load"] / BARROW_CAP)) + "%   CLICK TIP   E LET GO", x + 4, 226, 0xf0c060, True)
    else:
        v = g.ride
        cap = DIG_CAP if v["kind"] == "digger" else TRUCK_CAP
        name = "MINI DIGGER" if v["kind"] == "digger" else "DUMP TRUCK"
        hud_box(4, 220, 120, 16)
        text(name + "  " + str(int(100 * v["load"] / cap)) + "%", 8, 225, 0xf0c060, True)
    if g.hint:
        w = len(g.hint) * 4
        hud_box(160 - w // 2 - 4, 196, w + 8, 12)
        text(g.hint, 160 - w // 2, 199, 0xffffff, True)
    # crosshair
    col = 0xffffff
    if g.ride is None and g.tool == 0 and not g.holding and g.load <= 0 and g.hit is not None:
        if math.sqrt(vdot(vsub(g.hit, eye()), vsub(g.hit, eye()))) > REACH:
            col = 0x707070
    rect(159, 119, 3, 1, col)
    rect(160, 118, 1, 3, col)
    y = 56
    for m in g.msgs:
        w = len(m[0]) * 4
        text(m[0], 160 - w // 2, y, m[1], True)
        y += 9


def _draw():
    psx(0, 0)
    if g.ride is not None:
        o = eye_ride()
    else:
        o = eye()
    f = fwd()
    set_cam((o[0], o[1], o[2], o[0] + f[0], o[1] + f[1], o[2] + f[2], 70))
    draw_world()
    draw_viewmodel()
    draw_sign_text()
    draw_peak_marker()
    if not g.started:
        rect(50, 70, 220, 84, 0xd0101010)
        rect(50, 70, 220, 1, 0xf0c060)
        text("MAKE PILE", 160, 78, 0xf0c060, center=True, shadow=True)
        text("BUILD THE BIGGEST DIRT PILE", 160, 98, 0xffffff, True, center=True)
        text("DIG. FIND ORE. SELL IT. BUY BIGGER TOOLS.", 160, 108, 0xb0b0b0, True, center=True)
        if g.has_save:
            if int(t() * 2) % 2 == 0:
                text("CLICK TO CONTINUE", 160, 122, 0xffe07a, center=True, shadow=True)
            if g.confirm_new:
                text("PRESS N AGAIN: YOUR PILE WILL BE GONE", 160, 142, 0xff8070, True, center=True)
            else:
                text("N  NEW GAME", 160, 142, 0xb0b0b0, True, center=True)
        elif int(t() * 2) % 2 == 0:
            text("CLICK TO START", 160, 126, 0xffe07a, center=True, shadow=True)
        return
    draw_hud()
    if g.shop:
        draw_shop()
