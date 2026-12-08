# PRAWN PUNCH
# You're a peacock mantis shrimp, the hardest puncher in the sea. Box your way through three tide pools.
#
#   Q / E      left / right jab          A / D   left / right hook
#   W          uppercut                  S       body blow
#   SPACE      hold, then let go: the cavitation smash (the punch so fast the water boils)
#   MOUSE      sway left / right, pull down to duck        RIGHT BUTTON  guard
#   ARROWS     step left / right, in / back
#
# Read the tells: a claw pulled back on the LEFT comes at your left, so lean RIGHT. Slams come
# from above (lean, don't duck). Sweeps go low (step back). Hit them while they wind up: COUNTER.
import math

# testing: None plays normally. ("fight", n) starts fight n (0-2). ("auto", n) lets a bot fight it and
# prints what happens. ("pose", n, name) freezes on a moment: "idle", "tell", "punch", "smash", "down",
# "ink", "shell", "ladder", "title", "win", "champ". Mouse sway can be faked with ("fight", n, sway, duck).
TEST = None


class E:
    pass


g = E()


def clamp(v, a, b):
    return a if v < a else (b if v > b else v)


def lerp(a, b, k):
    return a + (b - a) * k


def pick(lst):
    return lst[int(rnd(len(lst)))]


def vlerp(a, b, k):
    return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k)


def ease(k):
    k = clamp(k, 0.0, 1.0)
    return k * k * (3 - 2 * k)


# ---------------------------------------------------------------- tuning
REACH = 1.8          # your punches land when the gap between you is at most this
GAP0 = 1.45          # where a fight starts
GAP_MIN = 1.05
GAP_MAX = 2.6
STEP = 1.7           # footwork speed
SWAY_DODGE = 0.38    # how far you must lean for a dodge to count
REGEN = 22.0         # stamina back per second

# punches: which hand, wind-up / out / back times, damage, stamina, where the club goes (x, y, forward)
PUNCHES = {
    "jabL": E(), "jabR": E(), "hookL": E(), "hookR": E(), "upper": E(), "body": E(), "smash": E(),
}


def _pd(name, hand, wu, ex, rt, dmg, cost, aim, cock, target):
    d = PUNCHES[name]
    d.name = name
    d.hand = hand
    d.wu = wu
    d.ex = ex
    d.rt = rt
    d.dmg = dmg
    d.cost = cost
    d.aim = aim
    d.cock = cock
    d.target = target


_pd("jabL", 0, 0.04, 0.08, 0.14, 4, 5, (-0.06, 1.25, 1.2), (-0.2, 1.18, 0.3), "head")
_pd("jabR", 1, 0.04, 0.08, 0.14, 4, 5, (0.06, 1.25, 1.2), (0.2, 1.18, 0.3), "head")
_pd("hookL", 0, 0.14, 0.12, 0.2, 8, 10, (0.06, 1.25, 1.08), (-0.62, 1.2, 0.15), "head")
_pd("hookR", 1, 0.14, 0.12, 0.2, 8, 10, (-0.06, 1.25, 1.08), (0.62, 1.2, 0.15), "head")
_pd("upper", 1, 0.2, 0.12, 0.24, 12, 14, (0.0, 1.5, 1.05), (0.16, 0.62, 0.25), "head")
_pd("body", 0, 0.08, 0.1, 0.16, 6, 8, (-0.04, 0.82, 1.15), (-0.2, 0.9, 0.2), "body")
_pd("smash", 1, 0.0, 0.06, 0.32, 10, 28, (0.0, 1.2, 1.3), (0.38, 1.12, -0.2), "head")
REST = [(-0.24, 1.08, 0.38), (0.24, 1.08, 0.38)]
GUARD = [(-0.1, 1.32, 0.42), (0.1, 1.32, 0.42)]
PKEYS = [("q", "jabL"), ("e", "jabR"), ("a", "hookL"), ("d", "hookR"), ("w", "upper"), ("s", "body")]


# ---------------------------------------------------------------- the opponents
# Each move: lane (where it comes from on your screen), wind-up / strike / recover times, damage, reach,
# the hand, where that hand goes to wind up and to strike (their local x, y, forward), and what may follow.
#   L     comes from your left: lean right       R     from your right: lean left
#   C     straight at you: lean or duck          HIGH  overhead: lean, ducking won't help
#   LOW   a sweep at your feet: step back        GRAB  reaches for you: lean or step back
def mv(name, lane, wu, st, rc, dmg, reach, hand, wpose, spose, nxt=None, chance=0.0):
    m = E()
    m.name = name
    m.lane = lane
    m.wu = wu
    m.st = st
    m.rc = rc
    m.dmg = dmg
    m.reach = reach
    m.hand = hand
    m.wpose = wpose
    m.spose = spose
    m.nxt = nxt
    m.chance = chance
    return m


def make_roster():
    crab = E()
    crab.kind = "crab"
    crab.name = "SHELLDON"
    crab.title = "THE HERMIT CRAB"
    crab.pool = "SUNNY SHALLOWS"
    crab.hp = 120
    crab.tall = 1.3
    crab.idle = (0.9, 1.9)
    crab.tip = "WHEN HE HIDES IN HIS SHELL, ONLY AN UPPERCUT OR A SMASH GETS IN."
    crab.moves = [
        (mv("claw hook", "L", 0.75, 0.18, 0.7, 14, 1.95, 1, (0.75, 1.15, -0.2), (-0.15, 1.2, 1.25)), 3.0),
        (mv("pinch", "C", 0.42, 0.12, 0.45, 7, 1.85, 0, (-0.25, 1.05, 0.05), (0.0, 1.25, 1.25)), 3.0),
        (mv("claw slam", "HIGH", 0.95, 0.2, 0.9, 18, 1.95, 1, (0.3, 2.1, 0.1), (0.0, 1.0, 1.15)), 1.6),
        (mv("shell", "SHELL", 0.3, 2.2, 0.3, 0, 0, 1, (0.1, 0.9, 0.45), (0.1, 0.9, 0.45)), 1.3),
    ]
    octo = E()
    octo.kind = "octo"
    octo.name = "OCTAVIA"
    octo.title = "EIGHT ARMS, NO MERCY"
    octo.pool = "KELP CORNER"
    octo.hp = 150
    octo.tall = 1.5
    octo.idle = (0.7, 1.5)
    octo.tip = "SHE SLAPS IN COMBOS. IN THE INK, LISTEN: LOW BLIP = LEFT, HIGH BLIP = RIGHT."
    octo.moves = [
        (mv("slap", "L", 0.42, 0.12, 0.32, 8, 1.95, 1, (0.8, 1.3, -0.1), (-0.1, 1.25, 1.2), "slap R", 0.55), 3.0),
        (mv("slap R", "R", 0.42, 0.12, 0.32, 8, 1.95, 0, (-0.8, 1.3, -0.1), (0.1, 1.25, 1.2), "slap", 0.45), 3.0),
        (mv("grab", "GRAB", 0.7, 0.25, 0.8, 0, 2.15, 1, (0.4, 1.0, -0.3), (0.0, 1.1, 1.5)), 1.5),
        (mv("ink", "INK", 0.5, 0.3, 0.1, 0, 0, 0, (0.0, 0.8, 0.3), (0.0, 0.8, 0.3), "slap", 1.0), 1.2),
    ]
    lob = E()
    lob.kind = "lobster"
    lob.name = "CLAWRENCE"
    lob.title = "THE CHAMP. ARMOURED HEAD."
    lob.pool = "MOONLIT DEEP"
    lob.hp = 190
    lob.tall = 1.6
    lob.idle = (0.6, 1.4)
    lob.tip = "HIS HELMET SOAKS UP HEAD SHOTS: HIT THE BODY, OR COUNTER. WATCH FOR FEINTS."
    lob.moves = [
        (mv("crusher", "L", 0.8, 0.16, 0.8, 18, 1.95, 1, (0.85, 1.2, -0.25), (-0.15, 1.25, 1.3)), 2.6),
        (mv("cutter", "R", 0.36, 0.12, 0.4, 9, 1.95, 0, (-0.6, 1.2, -0.05), (0.15, 1.25, 1.25), "crusher", 0.35), 2.6),
        (mv("claw slam", "HIGH", 1.0, 0.2, 0.95, 22, 2.0, 1, (0.3, 2.2, 0.0), (0.0, 1.0, 1.2)), 1.4),
        (mv("tail lunge", "C", 0.85, 0.22, 1.0, 16, 2.7, 1, (0.3, 1.0, -0.3), (0.0, 1.15, 1.2)), 1.4),
        (mv("sweep", "LOW", 0.6, 0.18, 0.6, 10, 1.7, 0, (-0.7, 0.35, 0.0), (0.4, 0.25, 1.1)), 1.6),
    ]
    return [crab, octo, lob]


POOLS = [
    E(), E(), E(),
]


def _pool(k, water, sand, rock, algae, glow):
    p = POOLS[k]
    p.water = water
    p.sand = sand
    p.rock = rock
    p.algae = algae
    p.glow = glow


_pool(0, 0x3ea4b8, 0xe6d6a6, 0x6e645a, 0x5a9a4a, False)
_pool(1, 0x1f6a62, 0xb8a87e, 0x4a4a42, 0x3a7a3a, False)
_pool(2, 0x0e2440, 0x7c8494, 0x2a2c38, 0x2a4a5a, True)


# ---------------------------------------------------------------- fighters
def new_fighter(face, tall, sc=1.0):
    f = E()
    f.face = face
    f.sc = sc       # how big they're drawn: you're the little guy, they're big
    f.tall = tall
    f.x = 0.0
    f.z = 0.0
    f.lx = 0.0      # body lean (spring)
    f.lz = 0.0
    f.vlx = 0.0
    f.vlz = 0.0
    f.tlx = 0.0     # lean target
    f.duck = 0.0
    f.hx = 0.0      # head knock (spring)
    f.hz = 0.0
    f.vhx = 0.0
    f.vhz = 0.0
    f.fall = 0.0
    f.vfall = 0.0
    f.tfall = 0.0
    f.hands = []
    for k in range(2):
        h = E()
        h.p = REST[k]
        h.v = (0.0, 0.0, 0.0)
        h.t = REST[k]
        h.k = 140.0
        f.hands.append(h)
    f.flash = 0.0
    f.bob = rnd(6)
    return f


def spring_hand(h, dt):
    k = h.k
    d = 2.0 * math.sqrt(k) * 0.55
    ax = (h.t[0] - h.p[0]) * k - h.v[0] * d
    ay = (h.t[1] - h.p[1]) * k - h.v[1] * d
    az = (h.t[2] - h.p[2]) * k - h.v[2] * d
    h.v = (h.v[0] + ax * dt, h.v[1] + ay * dt, h.v[2] + az * dt)
    h.p = (h.p[0] + h.v[0] * dt, h.p[1] + h.v[1] * dt, h.p[2] + h.v[2] * dt)


def spring_body(f, dt):
    k = 90.0
    d = 2.0 * math.sqrt(k) * 0.45
    f.vlx += ((f.tlx - f.lx) * k - f.vlx * d) * dt
    f.vlz += ((0.0 - f.lz) * k - f.vlz * d) * dt
    f.lx += f.vlx * dt
    f.lz += f.vlz * dt
    k = 160.0
    d = 2.0 * math.sqrt(k) * 0.35
    f.vhx += (-f.hx * k - f.vhx * d) * dt
    f.vhz += (-f.hz * k - f.vhz * d) * dt
    f.hx += f.vhx * dt
    f.hz += f.vhz * dt
    # falling over: a spring toward the target angle, with a bounce off the sand
    k = 40.0
    f.vfall += ((f.tfall - f.fall) * k - f.vfall * 3.0) * dt
    f.fall += f.vfall * dt
    if f.fall > 1.52:
        f.fall = 1.52
        if f.vfall > 0.6:
            sand_puff(f.x, f.z - f.face * -0.6)
            sfx("thud", 0.8)
        f.vfall = -f.vfall * 0.35
    if f.fall < 0:
        f.fall = 0.0
        f.vfall = 0.0
    for h in f.hands:
        spring_hand(h, dt)
    f.flash = max(0.0, f.flash - dt * 4)


def fp(f, lx, ly, lz, head=False):
    # a point in a fighter's own space (x right, y up, z forward) to the world, with lean, duck, fall
    k = ly / f.tall
    lx += f.lx * k
    lz += f.lz * k
    if head:
        lx += f.hx
        lz += f.hz
    ly -= f.duck * 0.42 * k
    a = f.fall
    if a > 0.001:
        c = math.cos(a)
        s = math.sin(a)
        nly = ly * c + lz * s
        lz = lz * c - ly * s
        ly = nly + 0.06 * s
    sc = f.sc
    return (f.x + f.face * lx * sc, ly * sc, f.z - f.face * lz * sc)


def orb(pt, sx, sy, sz, col, ry=0.0, rx=0.0, rz=0.0):
    k = g.dsc
    shape("orb", pt[0], pt[1], pt[2], sx * k, sy * k, sz * k, col, rx, ry, rz)


def limb(a, b, r, col):
    tube(a[0], a[1], a[2], b[0], b[1], b[2], r * g.dsc, col)


g.dsc = 1.0      # the size of the fighter being drawn


def gap():
    return g.p.z - g.o.z


# ---------------------------------------------------------------- effects
def bubble(x, y, z, n=6, spread=0.2, size=0.06):
    for k in range(n):
        b = E()
        b.kind = "bub"
        b.x = x + (rnd(2) - 1) * spread
        b.y = y + (rnd(2) - 1) * spread
        b.z = z + (rnd(2) - 1) * spread
        b.vx = (rnd(2) - 1) * 0.4
        b.vy = 0.6 + rnd(1.2)
        b.vz = (rnd(2) - 1) * 0.4
        b.t = 0.0
        b.life = 0.8 + rnd(1.2)
        b.s = size * (0.5 + rnd(1.0))
        b.col = 0xd8f4ff
        g.fx.append(b)


def sand_puff(x, z):
    for k in range(10):
        b = E()
        b.kind = "sand"
        a = rnd(6.283)
        b.x = x
        b.y = 0.05
        b.z = z
        b.vx = math.cos(a) * (0.6 + rnd(0.8))
        b.vy = 0.3 + rnd(0.6)
        b.vz = math.sin(a) * (0.6 + rnd(0.8))
        b.t = 0.0
        b.life = 0.6 + rnd(0.5)
        b.s = 0.08 + rnd(0.08)
        b.col = POOLS[g.fight].sand if hasattr(g, "fight") else 0xe6d6a6
        g.fx.append(b)


def flash_ring(x, y, z, col, size):
    b = E()
    b.kind = "ring"
    b.x = x
    b.y = y
    b.z = z
    b.vx = b.vy = b.vz = 0.0
    b.t = 0.0
    b.life = 0.35
    b.s = size
    b.col = col
    g.fx.append(b)


def update_fx(dt):
    for b in g.fx:
        b.t += dt
        if b.kind == "bub":
            b.vx *= 1 - dt * 2
            b.vz *= 1 - dt * 2
            b.x += (b.vx + math.sin(b.t * 9 + b.s * 50) * 0.15) * dt
            b.y += b.vy * dt
            b.z += b.vz * dt
        elif b.kind == "sand":
            b.vx *= 1 - dt * 3
            b.vz *= 1 - dt * 3
            b.vy -= dt * 0.8
            b.x += b.vx * dt
            b.y = max(0.03, b.y + b.vy * dt)
            b.z += b.vz * dt
    g.fx = [b for b in g.fx if b.t < b.life]


def draw_fx():
    for b in g.fx:
        k = b.t / b.life
        if b.kind == "bub":
            orb((b.x, b.y, b.z), b.s, b.s, b.s, b.col)
        elif b.kind == "sand":
            s = b.s * (1 + k * 2) * (1 - k * 0.7)
            orb((b.x, b.y, b.z), s, s * 0.7, s, b.col)
        else:
            s = b.s * (0.3 + k * 1.4) * (1 - k * 0.5)
            orb((b.x, b.y, b.z), s, s, s, b.col)


def say(msg, col=0xffffff, big=False):
    g.msg = (msg, col, 1.0 if big else 0.7, big)
    g.msg_t = 1.0 if big else 0.7


# ---------------------------------------------------------------- the fight
def start_fight(n):
    g.fight = n
    g.mode = "intro"
    g.mode_t = 0.0
    spec = g.roster[n]
    g.spec = spec
    p = new_fighter(1, 1.45, 0.85)
    p.z = GAP0 / 2
    p.hp = 100.0
    p.stam = 100.0
    p.sway = 0.0
    p.duck_t = 0.0
    p.punch = None
    p.pt = 0.0
    p.queue = None
    p.charge = -1.0
    p.downs = 0
    p.guard = False
    p.grabbed = 0.0
    p.mash = 0
    p.hurt_t = 0.0
    g.p = p
    o = new_fighter(-1, spec.tall, 1.35)
    o.z = -GAP0 / 2
    o.hp = float(spec.hp)
    o.maxhp = float(spec.hp)
    o.state = "idle"
    o.st_t = 1.4
    o.move = None
    o.guard = "high"
    o.guard_t = 1.5
    o.downs = 0
    o.chip = 0
    o.dodge = 0.0
    o.dodge_dir = 1.0
    o.feinted = False
    o.hit = False
    o.missed = False
    g.o = o
    g.fx = []
    g.ink = 0.0
    g.shake = 0.0
    g.hitstop = 0.0
    g.msg = None
    g.msg_t = 0.0
    g.count = -1.0
    g.count_n = 0
    g.result = None
    g.red = 0.0
    g.white = 0.0
    g.ref_arm = 0.0
    g.stats = E()
    g.stats.landed = 0
    g.stats.dodged = 0
    g.stats.counters = 0
    g.stats.time = 0.0
    music("beat", 0.3)


def opp_guard_pose(o):
    if o.state == "shell":
        return [(-0.1, 0.9, 0.5), (0.1, 0.9, 0.5)]
    if o.guard == "high":
        return [(-0.14, 1.32 * o.tall / 1.45, 0.42), (0.14, 1.32 * o.tall / 1.45, 0.42)]
    return [(-0.2, 0.82 * o.tall / 1.45, 0.45), (0.2, 0.82 * o.tall / 1.45, 0.45)]


def pick_move(o):
    total = 0.0
    for m, w in g.spec.moves:
        total += w
    r = rnd(total)
    for m, w in g.spec.moves:
        r -= w
        if r <= 0:
            return m
    return g.spec.moves[0][0]


def find_move(name):
    for m, w in g.spec.moves:
        if m.name == name:
            return m
    return None


def begin_move(o, m):
    o.move = m
    o.state = "windup"
    o.st_t = m.wu
    o.hit = False
    o.feinted = False
    o.missed = False
    if m.lane == "SHELL":
        sfx("clank", 0.5)
    else:
        # the tell's sound: low for your left, high for your right, a wobble for the rest
        pitch = {"L": 48, "R": 72, "C": 60, "HIGH": 79, "LOW": 40, "GRAB": 55, "INK": 36}
        sfx("tell" + str(pitch.get(m.lane, 60)), 0.5)


def update_opp(dt):
    o = g.o
    p = g.p
    spec = g.spec
    o.st_t -= dt
    o.dodge = max(0.0, o.dodge - dt)
    o.bob += dt * (3.0 if spec.kind != "lobster" else 2.2)
    hands = opp_guard_pose(o)
    if o.state == "idle":
        # keep the gap, square up to you, switch guard now and then
        want = p.z - 1.42
        o.z += clamp(want - o.z, -0.55 * dt, 0.55 * dt)
        o.x += clamp(p.x - o.x, -0.9 * dt, 0.9 * dt)
        o.guard_t -= dt
        if o.guard_t <= 0:
            if spec.kind == "lobster":
                o.guard = "high" if rnd() < 0.75 else "low"
            elif spec.kind == "octo":
                o.guard = "low" if rnd() < 0.6 else "high"
            else:
                o.guard = "low" if o.guard == "high" else "high"
            o.guard_t = 1.2 + rnd(1.4)
        if o.st_t <= 0:
            begin_move(o, pick_move(o))
        if o.dodge > 0:
            o.tlx = o.dodge_dir * 0.35
        else:
            o.tlx = math.sin(o.bob * 0.7) * 0.05
    elif o.state == "windup":
        m = o.move
        hands = list(hands)
        k = ease(1 - o.st_t / max(0.01, m.wu))
        hands[m.hand] = m.wpose
        o.tlx = 0.0
        if m.lane == "C" and spec.kind == "lobster":
            o.z += clamp(p.z - 2.3 - o.z, -1.2 * dt, 1.2 * dt)   # backs up for the lunge
        if m.lane in ("L", "R", "HIGH") and spec.kind != "octo":
            o.tlx = (0.12 if m.hand == 1 else -0.12) * k
        # the champ sometimes pulls it
        if spec.kind == "lobster" and not o.feinted and m.lane in ("L", "HIGH") and o.st_t < m.wu * 0.4:
            o.feinted = True
            if rnd() < 0.25:
                say("FEINT!", 0xffd27a)
                o.state = "idle"
                o.st_t = 0.25
                o.move = None
                return
        if o.st_t <= 0:
            o.state = "strike"
            o.st_t = m.st
            if m.lane == "SHELL":
                o.state = "shell"
                o.st_t = m.st
                sfx("clank", 0.7)
            elif m.lane == "INK":
                g.ink = 2.6
                sfx("ink", 0.8)
                bubble(o.x, 0.9, o.z + 0.3, 12, 0.3, 0.1)
            else:
                sfx("swish", 0.7)
    elif o.state == "strike":
        m = o.move
        hands = list(hands)
        hands[m.hand] = m.spose
        if m.lane == "C" and spec.kind == "lobster":
            o.z += clamp(p.z - 1.25 - o.z, -9 * dt, 9 * dt)
        if not o.hit and o.st_t < m.st * 0.5:
            o.hit = True
            if m.lane != "INK":
                opp_lands(m)
        if o.st_t <= 0:
            if m.nxt and rnd() < m.chance and o.state == "strike":
                nm = find_move(m.nxt)
                begin_move(o, nm)
                o.st_t = nm.wu * 0.75
            elif o.state == "strike":
                o.state = "recover"
                o.st_t = m.rc + (0.3 if o.missed else 0.0)
    elif o.state == "shell":
        o.tlx = 0.0
        if o.st_t <= 0:
            o.state = "idle"
            o.st_t = 0.5 + rnd(0.6)
            sfx("clank", 0.4)
    elif o.state == "recover":
        hands = [(-0.3, 0.95, 0.3), (0.3, 0.95, 0.3)]
        o.tlx = 0.0
        if o.st_t <= 0:
            o.state = "idle"
            o.st_t = lerp(spec.idle[0], spec.idle[1], rnd()) * (0.6 + 0.4 * o.hp / o.maxhp)
    elif o.state == "stagger":
        hands = [(-0.4, 0.8, 0.2), (0.4, 0.8, 0.2)]
        o.tlx = math.sin(o.st_t * 14) * 0.18
        if o.st_t <= 0:
            o.state = "idle"
            o.st_t = 0.35
    elif o.state == "down":
        hands = [(-0.5, 0.6, 0.3), (0.5, 0.6, 0.3)]
        update_count(dt, o)
    elif o.state == "getup":
        o.tfall = 0.0
        if o.st_t <= 0:
            o.state = "idle"
            o.st_t = 0.9
    elif o.state == "ko":
        hands = [(-0.5, 0.6, 0.3), (0.5, 0.6, 0.3)]
    for k in range(2):
        o.hands[k].t = hands[k]
        o.hands[k].k = 220.0 if o.state == "strike" else 120.0


def opp_lands(m):
    p = g.p
    o = g.o
    o.missed = False
    if m.lane == "SHELL":
        return
    dist = gap()
    dx = p.x - o.x
    sw = p.sway
    dodged = ""
    if dist > m.reach:
        dodged = "OUT OF REACH"
    elif m.lane == "L" and (sw > SWAY_DODGE or dx > 0.55):
        dodged = "DODGED"
    elif m.lane == "R" and (sw < -SWAY_DODGE or dx < -0.55):
        dodged = "DODGED"
    elif m.lane == "C" and (abs(sw) > SWAY_DODGE or p.duck > 0.5 or abs(dx) > 0.55):
        dodged = "DODGED"
    elif m.lane == "HIGH" and (abs(sw) > SWAY_DODGE or abs(dx) > 0.55):
        dodged = "DODGED"
    elif m.lane == "GRAB" and (abs(sw) > SWAY_DODGE or abs(dx) > 0.55):
        dodged = "SLIPPED IT"
    if dodged:
        o.missed = True
        g.stats.dodged += 1
        say(dodged, 0x9affd0)
        sfx("whoosh", 0.6)
        return
    if m.lane == "GRAB":
        p.grabbed = 1.0
        p.mash = 0
        say("GRABBED! MASH Q AND E", 0xff8a7a, True)
        sfx("squish", 0.8)
        return
    dmg = m.dmg
    if p.guard:
        dmg *= 0.25
        p.stam = max(0.0, p.stam - 14)
        say("BLOCKED", 0xc8d8ff)
        sfx("block", 0.7)
        p.vlz -= 1.2
    else:
        if m.lane == "LOW" and p.duck > 0.5:
            say("SWEEPS DON'T CARE IF YOU DUCK", 0xff8a7a)
        sfx("hurt", 0.8)
        g.red = 0.5
        g.shake = 0.25 + dmg * 0.012
        g.hitstop = 0.07
        p.vhz -= 4.0
        p.vlz -= 2.5
        p.vhx += (1.5 if m.lane == "L" else -1.5) if m.lane in ("L", "R") else 0.0
        bubble(p.x, 1.25, p.z - 0.2, 5, 0.15)
    p.hp -= dmg
    p.punch = None
    p.charge = -1.0
    p.hurt_t = 0.25
    if p.hp <= 0:
        p.hp = 0.0
        player_down()


def player_down():
    p = g.p
    p.downs += 1
    p.tfall = 1.5
    g.mode = "pdown"
    g.count = 0.0
    g.count_n = 0
    p.mash = 0
    p.need = 10 + p.downs * 8
    p.punch = None
    p.charge = -1.0
    g.o.state = "idle"
    g.o.st_t = 99
    g.o.move = None
    say("YOU'RE DOWN!", 0xff6a5a, True)
    sfx("ko", 0.8)
    music(None)


def update_count(dt, f):
    g.count += dt
    n = int(g.count / 0.85) + 1
    if n != g.count_n and n <= 10:
        g.count_n = n
        sfx("count", 0.7)
        g.ref_arm = 1.0
    g.ref_arm = max(0.0, g.ref_arm - dt * 3)


def try_punch(name):
    p = g.p
    if p.punch is not None:
        if p.pt > PUNCHES[p.punch].wu + PUNCHES[p.punch].ex * 0.5:
            p.queue = name
        return
    d = PUNCHES[name]
    p.punch = name
    p.pt = 0.0
    p.tired = p.stam < d.cost
    p.stam = max(0.0, p.stam - d.cost)
    p.landed = False
    p.power = 1.0


def update_player(dt):
    p = g.p
    o = g.o
    # sway and duck from the mouse (or the test)
    if mouse_locked():
        p.sway = clamp(p.sway + mouse_dx() * 0.02, -1.0, 1.0)
        p.duck_t = clamp(p.duck_t + mouse_dy() * 0.02, 0.0, 1.0)
    elif g.fake_sway is not None:
        p.sway = g.fake_sway[0]
        p.duck_t = g.fake_sway[1]
    # drift back to centre slowly so you're never stuck leaning
    p.sway -= p.sway * min(1.0, dt * 1.2)
    p.duck_t -= p.duck_t * min(1.0, dt * 1.6)
    p.tlx = p.sway * 0.42
    p.duck += (p.duck_t - p.duck) * min(1.0, dt * 14)
    # footwork
    mx = 0.0
    mz = 0.0
    if key("left"):
        mx -= 1
    if key("right"):
        mx += 1
    if key("up"):
        mz -= 1
    if key("down"):
        mz += 1
    if p.grabbed > 0:
        mx = 0
        mz = 0
    p.x = clamp(p.x + mx * STEP * dt, -1.3, 1.3)
    p.z = clamp(p.z + mz * STEP * dt, o.z + GAP_MIN, o.z + GAP_MAX)
    p.z = min(p.z, 2.3)
    p.bob += dt * (8 if (mx or mz) else 3)
    p.stam = min(100.0, p.stam + (REGEN if p.punch is None else 4) * dt)
    p.guard = mouse_btn(1) and p.punch is None and p.charge < 0
    p.hurt_t = max(0.0, p.hurt_t - dt)
    # grabbed by the octopus: mash to get out
    if p.grabbed > 0:
        if keyp("q") or keyp("e"):
            p.mash += 1
            p.vlx += (rnd(2) - 1) * 3
        p.hp -= 7 * dt
        if p.mash >= 9:
            p.grabbed = 0.0
            say("BROKE FREE", 0x9affd0)
            sfx("pop", 0.7)
            o.state = "stagger"
            o.st_t = 0.8
        if p.hp <= 0:
            p.hp = 0.0
            p.grabbed = 0.0
            player_down()
        p.hands[0].t = (-0.15, 0.95, 0.25)
        p.hands[1].t = (0.15, 0.95, 0.25)
        return
    # punches
    if p.hurt_t <= 0:
        for kk, name in PKEYS:
            if keyp(kk):
                try_punch(name)
        if key("space") and p.punch is None:
            if p.charge < 0:
                p.charge = 0.0
                sfx("charge", 0.5)
            p.charge = min(1.0, p.charge + dt * 1.1)
            if p.charge >= 1.0 and int(t() * 8) % 2 == 0:
                c = fp(p, 0.4, 1.15, -0.1)
                bubble(c[0], c[1], c[2], 1, 0.05, 0.04)
        elif p.charge >= 0:
            if p.charge > 0.2:
                try_punch("smash")
                p.power = p.charge
            p.charge = -1.0
    if p.punch is not None:
        d = PUNCHES[p.punch]
        p.pt += dt * (0.6 if p.tired else 1.0)
        h = p.hands[d.hand]
        if p.pt < d.wu:
            h.t = d.cock
            h.k = 260.0
        elif p.pt < d.wu + d.ex:
            if h.t != d.aim:
                h.v = (h.v[0], h.v[1], h.v[2] + 6.0)
                sfx("swish", 0.35)
            h.t = d.aim
            h.k = 900.0 if p.punch == "smash" else 520.0
        elif not p.landed:
            p.landed = True
            player_lands(d)
        else:
            h.t = REST[d.hand]
            h.k = 160.0
        if p.pt >= d.wu + d.ex + d.rt:
            p.punch = None
            if p.queue:
                q = p.queue
                p.queue = None
                try_punch(q)
    for k in range(2):
        if p.punch is None or PUNCHES[p.punch].hand != k:
            if p.charge >= 0 and k == 1:
                p.hands[k].t = PUNCHES["smash"].cock
                p.hands[k].k = 120.0
            else:
                p.hands[k].t = GUARD[k] if p.guard else REST[k]
                p.hands[k].k = 140.0


def player_lands(d):
    p = g.p
    o = g.o
    dist = gap()
    fist = fp(p, d.aim[0], d.aim[1], d.aim[2])
    if d.name == "smash":
        flash_ring(fist[0], fist[1], fist[2], 0xffffff, 0.5 + p.power * 0.5)
        bubble(fist[0], fist[1], fist[2], 10 + int(p.power * 14), 0.25, 0.09)
        sfx("smash", 0.6 + p.power * 0.4)
        g.white = 0.15 + p.power * 0.25
    if o.state in ("down", "ko", "getup"):
        return
    if dist > REACH + (0.15 if d.name == "smash" else 0.0):
        say("TOO FAR", 0x9aa8c0)
        sfx("whoosh", 0.4)
        return
    if abs(p.x - o.x) > 0.6:
        say("MISSED", 0x9aa8c0)
        sfx("whoosh", 0.4)
        return
    spec = g.spec
    # the octopus slips jabs and hooks when she's waiting for you
    if spec.kind == "octo" and o.state == "idle" and d.name != "smash" and rnd() < 0.33:
        o.dodge = 0.35
        o.dodge_dir = pick([-1.0, 1.0])
        say("SHE SLIPPED IT", 0x9aa8c0)
        sfx("whoosh", 0.4)
        return
    dmg = d.dmg * (0.4 if p.tired else 1.0)
    if d.name == "smash":
        dmg = 8 + 26 * p.power
    counter = o.state == "windup" and o.move is not None and o.move.lane not in ("SHELL",)
    opened = o.state in ("recover", "stagger")
    blocked = False
    note = ""
    if o.state == "shell":
        if d.name == "smash" and p.power > 0.6:
            note = "SHELL SHOCK!"
            o.state = "stagger"
            o.st_t = 1.4
            dmg *= 1.2
        elif d.name == "upper":
            note = "POPPED HIM OUT!"
            o.state = "stagger"
            o.st_t = 1.0
        else:
            say("CLANK", 0xc8d8ff)
            sfx("clank", 0.7)
            o.vlz -= 0.4
            return
    elif counter:
        dmg *= 2.0
        note = "COUNTER!"
        g.stats.counters += 1
        o.state = "stagger"
        o.st_t = 0.9
        o.move = None
    elif not opened:
        if d.target == "head" and o.guard == "high":
            if d.name in ("hookL", "hookR"):
                dmg *= 0.45
                o.chip += 1
                if o.chip >= 3:
                    o.chip = 0
                    note = "GUARD BROKEN!"
                    o.state = "stagger"
                    o.st_t = 0.8
            elif d.name != "smash":
                blocked = True
        elif d.target == "body" and o.guard == "low":
            blocked = True
    if opened:
        dmg *= 1.4
    if spec.kind == "lobster" and d.target == "head" and not counter and not opened and o.state != "stagger":
        dmg *= 0.6
    if blocked:
        dmg *= 0.15
        say("BLOCKED", 0xc8d8ff)
        sfx("block", 0.6)
        o.vlz -= 0.6
        o.hp -= dmg
        return
    o.hp -= dmg
    g.stats.landed += 1
    o.flash = 1.0
    g.hitstop = 0.05 + (0.06 if d.name in ("upper", "smash") or counter else 0)
    g.shake = 0.08 + dmg * 0.01
    push = 2.5 + dmg * 0.25
    if d.target == "head":
        o.vhz -= push * 0.8
        if d.name == "hookL":
            o.vhx -= push
        elif d.name == "hookR":
            o.vhx += push
        o.vlz -= push * 0.25
        if d.name == "upper":
            o.vlz -= push * 0.6
    else:
        o.vlz -= push * 0.5
    bubble(fist[0], fist[1], fist[2], 3 + int(dmg / 4), 0.1, 0.05)
    sfx("hit" if dmg < 9 else "bighit", 0.8)
    if note:
        say(note, 0xffd25a, True)
    if o.state not in ("stagger",) and o.state != "shell" and (o.state == "windup" or o.state == "idle"):
        if o.state == "idle":
            o.st_t = max(o.st_t, 0.35)
    if o.hp <= 0:
        o.hp = 0.0
        opp_down()


def opp_down():
    o = g.o
    o.downs += 1
    o.state = "down"
    o.tfall = 1.5
    o.vfall += 2.0
    o.move = None
    g.count = 0.0
    g.count_n = 0
    g.p.punch = None
    o.getup_at = [4, 6, 99][min(2, o.downs - 1)]
    say("DOWN!", 0xffd25a, True)
    sfx("ko", 0.9)
    music(None)


def update_fight(dt):
    g.stats.time += dt
    if g.hitstop > 0:
        g.hitstop -= dt
        return
    g.ink = max(0.0, g.ink - dt)
    update_player(dt)
    update_opp(dt)
    o = g.o
    if o.state == "down":
        n = g.count_n
        if n >= o.getup_at and o.getup_at < 99 and g.count > n * 0.85 + 0.2:
            o.state = "getup"
            o.st_t = 1.0
            o.hp = o.maxhp * (0.75 if o.downs == 1 else 0.55)
            g.count = -1.0
            say("HE'S UP" if g.spec.kind != "octo" else "SHE'S UP", 0xffffff)
            music("beat", 0.3)
        elif n >= 10:
            o.state = "ko"
            win_fight()


def win_fight():
    g.mode = "won"
    g.mode_t = 0.0
    sfx("bell", 0.9)
    sfx("cheer", 0.7)
    say("KNOCKOUT!", 0xffd25a, True)
    if g.fight + 1 > g.best:
        g.best = g.fight + 1


def update_pdown(dt):
    p = g.p
    update_count(dt, p)
    if keyp("q") or keyp("e") or keyp("space"):
        p.mash += 1
        p.vfall -= 0.5
    if p.mash >= p.need and p.downs < 3:
        p.tfall = 0.0
        p.hp = 100.0 * (0.6 if p.downs == 1 else 0.4)
        p.stam = 100.0
        g.mode = "fight"
        g.count = -1.0
        g.o.st_t = 1.2
        say("BACK UP!", 0x9affd0, True)
        music("beat", 0.3)
    elif g.count_n >= 10 or (p.downs >= 3 and g.count_n >= 3):
        g.mode = "lost"
        g.mode_t = 0.0
        sfx("bell", 0.9)


# ---------------------------------------------------------------- the bot (testing)
def bot(dt):
    p = g.p
    o = g.o
    if g.mode != "fight":
        if g.mode == "pdown":
            p.mash += 1
        return
    g.fake_sway = (0.0, 0.0)
    if o.state == "windup" and o.move is not None and o.st_t < 0.2:
        lane = o.move.lane
        if lane == "L":
            g.fake_sway = (0.8, 0.0)
        elif lane == "R":
            g.fake_sway = (-0.8, 0.0)
        elif lane in ("C", "HIGH", "GRAB"):
            g.fake_sway = (0.8, 0.0)
        elif lane == "LOW":
            p.z = min(p.z + 1.5, o.z + GAP_MAX)
    if o.state == "strike":
        g.fake_sway = g.last_fake
    g.last_fake = g.fake_sway
    if p.z - o.z > 1.6 and o.state in ("recover", "stagger", "idle"):
        p.z = o.z + 1.45
    if p.punch is None and p.stam > 20:
        if o.state in ("recover", "stagger"):
            try_punch(pick(["jabL", "jabR", "hookL", "upper", "body"]))
        elif o.state == "shell":
            try_punch("upper")
        elif o.state == "idle" and rnd() < 0.03:
            try_punch("body" if o.guard == "high" else "jabL")


# ---------------------------------------------------------------- loop
def _init():
    psx(1, 1)
    g.roster = make_roster()
    g.best = 0
    g.mode = "title"
    g.mode_t = 0.0
    g.fight = 0
    g.fx = []
    g.fake_sway = None
    g.last_fake = (0.0, 0.0)
    g.auto = False
    g.caustic = 0
    g.made_tex = False
    start_fight(0)
    g.mode = "title"
    music("beat", 0.2)
    if TEST:
        run_test()


def run_test():
    kind = TEST[0]
    n = TEST[1] if len(TEST) > 1 else 0
    if kind == "fight":
        start_fight(n)
        g.mode = "fight"
        if len(TEST) > 3:
            g.fake_sway = (TEST[2], TEST[3])
    elif kind == "auto":
        start_fight(n)
        g.mode = "fight"
        g.auto = True
    elif kind == "pose":
        what = TEST[2]
        start_fight(n)
        g.mode = "fight"
        o = g.o
        p = g.p
        g.freeze = what
        if what == "tell":
            begin_move(o, g.spec.moves[0][0])
            o.st_t = 0.1
        elif what == "punch":
            try_punch("hookR")
        elif what == "smash":
            p.charge = 0.9
        elif what == "down":
            o.hp = 0
            opp_down()
        elif what == "ink":
            g.ink = 2.0
        elif what == "shell":
            o.state = "shell"
            o.st_t = 99
        elif what == "ladder":
            g.mode = "ladder"
            g.best = 1
            g.fight = 1
        elif what == "title":
            g.mode = "title"
        elif what == "win":
            o.state = "ko"
            o.tfall = 1.5
            win_fight()
        elif what == "champ":
            g.mode = "champ"
        elif what == "pdown":
            p.hp = 0
            player_down()


g.freeze = None


def frame_dt():
    return dt()


def _update():
    dt = min(frame_dt(), 0.05)
    g.mode_t += dt
    g.caustic += dt
    if g.msg_t > 0:
        g.msg_t -= dt
    g.shake = max(0.0, g.shake - dt)
    g.red = max(0.0, g.red - dt * 1.6)
    g.white = max(0.0, g.white - dt * 2.0)
    update_fx(dt)
    if g.mode == "title":
        g.o.bob += dt * 2
        if mouse_btnp(0) or keyp("enter") or keyp("space"):
            g.mode = "ladder"
            g.mode_t = 0.0
            sfx("bell", 0.6)
        return
    if g.mode == "ladder":
        if mouse_btnp(0) or keyp("enter") or keyp("space"):
            start_fight(g.fight)
            mouse_lock()
        return
    if g.mode == "intro":
        spring_body(g.p, dt)
        spring_body(g.o, dt)
        g.o.bob += dt * 3
        if g.mode_t > 2.4 or ((mouse_btnp(0) or keyp("space")) and g.mode_t > 0.4):
            g.mode = "fight"
            g.mode_t = 0.0
            sfx("bell", 0.9)
            say("FIGHT!", 0xffd25a, True)
            if not g.auto and not TEST:
                mouse_lock()
        return
    if g.mode == "fight":
        if g.freeze is not None:
            spring_body(g.p, dt)
            spring_body(g.o, dt)
            if g.freeze == "punch" and g.p.punch is not None:
                update_player(dt)
            if g.freeze in ("down", "win"):
                update_opp(dt)
            return
        if not mouse_locked() and mouse_btnp(0) and not g.auto and not TEST:
            mouse_lock()
        if g.auto:
            bot(dt)
        update_fight(dt)
        spring_body(g.p, dt)
        spring_body(g.o, dt)
        return
    if g.mode == "pdown":
        if g.auto:
            bot(dt)
        update_pdown(dt)
        spring_body(g.p, dt)
        spring_body(g.o, dt)
        g.o.bob += dt * 3
        return
    if g.mode == "won":
        spring_body(g.p, dt)
        spring_body(g.o, dt)
        update_opp(dt)
        if g.auto and g.mode_t > 1.0:
            print("AUTO won fight " + str(g.fight) + " in " + str(int(g.stats.time)) + "s hp=" + str(int(g.p.hp)) + " downs=" + str(g.p.downs) + " landed=" + str(g.stats.landed) + " dodged=" + str(g.stats.dodged) + " counters=" + str(g.stats.counters))
            g.auto = False
        if g.mode_t > 1.5 and (mouse_btnp(0) or keyp("enter") or keyp("space")):
            mouse_lock(False)
            if g.fight >= 2:
                g.mode = "champ"
                g.mode_t = 0.0
                sfx("cheer", 0.8)
            else:
                g.fight += 1
                g.mode = "ladder"
                g.mode_t = 0.0
        return
    if g.mode == "lost":
        spring_body(g.p, dt)
        spring_body(g.o, dt)
        if g.auto:
            print("AUTO lost fight " + str(g.fight) + " at " + str(int(g.stats.time)) + "s opp hp=" + str(int(g.o.hp)) + " opp downs=" + str(g.o.downs))
            g.auto = False
        if g.mode_t > 1.0 and (mouse_btnp(0) or keyp("enter") or keyp("space")):
            mouse_lock(False)
            g.mode = "ladder"
            g.mode_t = 0.0
        return
    if g.mode == "champ":
        g.p.bob += dt * 6
        if g.mode_t > 2 and (mouse_btnp(0) or keyp("enter")):
            g.fight = 0
            g.mode = "title"
            g.mode_t = 0.0
            start_fight(0)
            g.mode = "title"


# ---------------------------------------------------------------- drawing: the tide pool
def make_textures():
    if g.made_tex:
        return
    g.made_tex = True
    for k in range(3):
        pool = POOLS[k]
        base = pool.sand
        for f in range(3):
            name = "sand" + str(k) + "_" + str(f)
            canvas(name, 32, 32, base)
            # speckles, then bright caustic lines that drift between frames
            for y in range(32):
                for x in range(32):
                    h = (x * 7 + y * 13 + x * y) % 17
                    if h == 0:
                        paint(name, x + 0.5, y + 0.5, 0.5, shade(base, 0.82))
                    v = math.sin((x + f * 2.1) * 0.45 + math.sin(y * 0.38 + f) * 1.8) + math.sin((y - f * 1.7) * 0.5 + math.sin(x * 0.33) * 1.6)
                    if v > 1.45:
                        paint(name, x + 0.5, y + 0.5, 0.5, 0x60ffffff if not pool.glow else 0x5080d0ff)


def shade(c, k):
    r = int(((c >> 16) & 255) * k)
    gg = int(((c >> 8) & 255) * k)
    b = int((c & 255) * k)
    return (min(255, r) << 16) | (min(255, gg) << 8) | min(255, b)


def mixc(a, b, k):
    r = int(((a >> 16) & 255) * (1 - k) + ((b >> 16) & 255) * k)
    gg = int(((a >> 8) & 255) * (1 - k) + ((b >> 8) & 255) * k)
    bb = int((a & 255) * (1 - k) + (b & 255) * k)
    return (r << 16) | (gg << 8) | bb


ROCKS = []
for _k in range(26):
    _a = _k / 26 * 6.283 + math.sin(_k * 3.7) * 0.08
    _r = 3.7 + math.sin(_k * 5.1) * 0.25
    ROCKS.append((math.cos(_a) * _r, math.sin(_a) * _r, 0.7 + (math.sin(_k * 2.3) + 1) * 0.45, _k))


def draw_pool():
    pool = POOLS[g.fight]
    make_textures()
    cls(pool.water)
    fog(pool.water, 4.5, 13)
    light(-0.3, -1, -0.4, 0.55 if not pool.glow else 0.42)
    frame = int(g.caustic * 4) % 3
    plane(0, 0, 0, 12, 12, 0xffffff, "sand" + str(g.fight) + "_" + str(frame), 1.6)
    # the rocks around the pool, with weed on top
    for x, z, s, k in ROCKS:
        orb((x, s * 0.35, z), s * 1.3, s * 0.9, s * 1.1, shade(pool.rock, 0.85 + (k % 3) * 0.1), k * 40)
        orb((x * 0.98, s * 0.72, z * 0.98), s * 0.8, s * 0.25, s * 0.7, pool.algae, k * 13)
        if k % 4 == 1:
            draw_anemone(x * 0.9, s * 0.62, z * 0.9, k)
        if k % 5 == 3:
            draw_star(x * 0.88, s * 0.75, z * 0.88, 0.22, 0xe0603a if k % 2 else 0x9a4ac0, k)
    # the ring: four kelp posts and seaweed ropes
    c = 2.1
    corners = [(-c, -c), (c, -c), (c, c), (-c, c)]
    for k in range(4):
        x, z = corners[k]
        tube(x, 0, z, x + math.sin(g.caustic * 1.3 + k) * 0.05, 1.5, z, 0.06, 0x4a7a2a)
        orb((x, 1.55, z), 0.22, 0.18, 0.22, (0xe0503a, 0x3a7ad0, 0xe0503a, 0x3a7ad0)[k])
        x2, z2 = corners[(k + 1) % 4]
        if k == 2:
            continue   # leave the front open, the camera's side
        for h in (0.75, 1.15):
            sag = 0.08
            mx = (x + x2) / 2
            mz = (z + z2) / 2
            w = math.sin(g.caustic * 1.7 + k + h) * 0.04
            tube(x, h, z, mx + w, h - sag, mz, 0.025, 0x3a8a3a)
            tube(mx + w, h - sag, mz, x2, h, z2, 0.025, 0x3a8a3a)
    # swaying kelp behind
    for k in range(9):
        x = -3.2 + k * 0.8
        z = -3.6 - (k % 3) * 0.3
        bx = x
        by = 0.0
        for s in range(6):
            nx = x + math.sin(g.caustic * 1.1 + k + s * 0.6) * 0.12 * s
            ny = by + 0.55
            tube(bx, by, z, nx, ny, z, 0.05, shade(pool.algae, 0.8 + (s % 2) * 0.2))
            bx = nx
            by = ny
    # the crowd: fish circling overhead
    for k in range(7):
        a = g.caustic * (0.25 + k * 0.04) + k * 0.9
        r = 3.2 + (k % 3) * 0.5
        x = math.cos(a) * r
        z = math.sin(a) * r - 0.5
        y = 2.4 + (k % 4) * 0.35 + math.sin(g.caustic + k) * 0.1
        col = (0xffb030, 0x3ad0e0, 0xf05a8a, 0xffe060)[k % 4]
        ang = -a * 180 / math.pi
        orb((x, y, z), 0.32, 0.18, 0.1, col, ang)
        tx = x + math.sin(a) * 0.2
        tz = z - math.cos(a) * 0.2
        orb((tx, y, tz), 0.12, 0.14, 0.04, shade(col, 0.8), ang)
    if pool.glow:
        for k in range(18):
            a = k * 2.4
            r = 2.6 + (k % 5) * 0.3
            y = 0.4 + (k % 7) * 0.35 + math.sin(g.caustic * 0.8 + k) * 0.15
            br = 0.5 + 0.5 * math.sin(g.caustic * 2 + k)
            orb((math.cos(a) * r, y, math.sin(a) * r), 0.04, 0.04, 0.04, mixc(0x2a6aa0, 0x9affff, br))
    draw_ref()


def draw_anemone(x, y, z, k):
    col = (0xf06aa0, 0x5ae0b0, 0xffa040)[k % 3]
    cyl(x, y - 0.1, z, 0.12, 0.18, shade(col, 0.6))
    for j in range(8):
        a = j / 8 * 6.283
        w = math.sin(g.caustic * 2 + j + k) * 0.06
        tube(x, y + 0.06, z, x + math.cos(a) * 0.14 + w, y + 0.3, z + math.sin(a) * 0.14, 0.018, col)


def draw_star(x, y, z, r, col, k):
    for j in range(5):
        a = j / 5 * 6.283 + k
        tube(x, y, z, x + math.cos(a) * r, y + 0.01, z + math.sin(a) * r, 0.04, col)
    orb((x, y, z), 0.12, 0.06, 0.12, col)


def draw_ref():
    # the referee: a big orange starfish standing on two arms at the side of the ring
    x = 2.35
    z = -0.2
    col = 0xe8733a
    lift = g.ref_arm
    orb((x, 0.82, z), 0.32, 0.32, 0.16, col, 90)
    tube(x, 0.82, z, x, 1.32, z + 0.02, 0.09, col)                              # head arm
    tube(x, 0.82, z, x - 0.05, 0.08, z - 0.25, 0.09, col)                      # legs
    tube(x, 0.82, z, x - 0.05, 0.08, z + 0.25, 0.09, col)
    tube(x, 0.82, z, x - 0.1, 0.9 + lift * 0.5, z - 0.45 + lift * 0.1, 0.08, col)   # the counting arm
    tube(x, 0.82, z, x - 0.05, 0.62, z + 0.42, 0.08, col)
    orb((x - 0.1, 1.16, z - 0.06), 0.06, 0.08, 0.06, 0xffffff)
    orb((x - 0.1, 1.16, z + 0.06), 0.06, 0.08, 0.06, 0xffffff)
    orb((x - 0.13, 1.16, z - 0.06), 0.03, 0.04, 0.03, 0x111111)
    orb((x - 0.13, 1.16, z + 0.06), 0.03, 0.04, 0.03, 0x111111)
    # a little bow tie
    orb((x - 0.12, 1.0, z - 0.05), 0.06, 0.07, 0.05, 0x111111)
    orb((x - 0.12, 1.0, z + 0.05), 0.06, 0.07, 0.05, 0x111111)


# ---------------------------------------------------------------- drawing: the fighters
def draw_shrimp(f):
    P = lambda x, y, z: fp(f, x, y, z)
    H = lambda x, y, z: fp(f, x, y, z, True)
    bob = math.sin(f.bob) * 0.02
    green = 0x34a860
    dark = 0x23784a
    teal = 0x2f9a86
    leg = 0xe2503a
    blue = 0x2a6ad8
    # tail fan, flat on the sand behind
    for j in range(5):
        a = (j - 2) * 0.32
        pt = P(math.sin(a) * 0.32, 0.07, -0.62 - math.cos(a) * 0.18)
        orb(pt, 0.16, 0.05, 0.3, blue if j % 2 == 0 else 0xe8c040, f.face * a * 57 + (0 if f.face > 0 else 180))
    # abdomen: segments curling up from the tail to the body
    segs = 6
    for j in range(segs):
        k = j / (segs - 1)
        y = 0.12 + k * 0.62 + bob * k
        z = -0.55 + k * 0.5 - math.sin(k * 3.0) * 0.08
        s = 0.27 + k * 0.08
        orb(P(0, y, z), s, s * 0.7, s * 0.85, green if j % 2 == 0 else dark)
        if j % 2 == 0:
            orb(P(0.0, y + 0.02, z - 0.08), s * 0.4, s * 0.3, s * 0.3, 0xe8c040)
    # walking legs
    for j in range(3):
        for sd in (-1, 1):
            hip = P(sd * 0.12, 0.78 + bob, 0.02 - j * 0.1)
            knee = P(sd * 0.34, 0.45, 0.05 - j * 0.14)
            foot = P(sd * 0.36, 0.03, 0.12 - j * 0.2)
            limb(hip, knee, 0.03, leg)
            limb(knee, foot, 0.025, leg)
    # thorax and head
    orb(P(0, 0.88 + bob, 0.02), 0.38, 0.32, 0.36, green)
    orb(P(0, 1.04 + bob, 0.06), 0.34, 0.24, 0.34, teal)
    head = H(0, 1.18 + bob, 0.12)
    orb(head, 0.28, 0.2, 0.34, green)
    for j in range(6):
        sx = math.sin(j * 2.3) * 0.1
        sz = math.cos(j * 1.7) * 0.1
        orb(H(sx, 1.25 + bob, 0.12 + sz), 0.04, 0.02, 0.04, 0x1a4a2a)
    # eye stalks: the famous striped eyes, swivelling about
    for sd in (-1, 1):
        look = math.sin(g.caustic * 1.3 + sd) * 0.04
        base = H(sd * 0.07, 1.25 + bob, 0.2)
        eye = H(sd * 0.15 + look, 1.5 + bob, 0.22)
        limb(base, eye, 0.028, teal)
        orb(eye, 0.12, 0.14, 0.12, 0x6ad0a0)
        orb(H(sd * 0.15 + look, 1.5 + bob, 0.225), 0.125, 0.035, 0.125, 0x2a2a4a)
        # antennae and their pink paddles
        a0 = H(sd * 0.05, 1.23 + bob, 0.3)
        a1 = H(sd * (0.45 + look), 1.85, 0.95)
        limb(a0, a1, 0.008, leg)
        orb(H(sd * 0.18, 1.27 + bob, 0.36), 0.18, 0.035, 0.1, 0xf07890, sd * 30)
    # the raptorial claws: a long segment out to each club
    for k in range(2):
        sd = -1 if k == 0 else 1
        h = f.hands[k]
        sh = P(sd * 0.14, 1.0 + bob, 0.18)
        fist = P(h.p[0], h.p[1], h.p[2])
        mid = P((sd * 0.14 + h.p[0]) * 0.5 + sd * 0.16, (1.0 + h.p[1]) * 0.5 - 0.12, (0.18 + h.p[2]) * 0.5 - 0.05)
        limb(sh, mid, 0.045, 0x3a8ac0)
        orb(mid, 0.1, 0.1, 0.1, 0x3a8ac0)
        limb(mid, fist, 0.055, 0x48a0d0)
        glow = f is g.p and k == 1 and g.p.charge >= 0
        cc = mixc(0xe04a5a, 0xffffff, g.p.charge * 0.6) if glow else 0xe04a5a
        orb(fist, 0.19, 0.19, 0.22, cc)
        orb((fist[0], fist[1] + 0.07, fist[2]), 0.07, 0.05, 0.07, 0xfff0e0)
        # the folded dactyl: a spike lying back along the club
        tip = P(h.p[0] + sd * 0.02, h.p[1] - 0.05, h.p[2] - 0.2)
        limb(fist, tip, 0.03, 0xd03a4a)


def draw_crab(f):
    P = lambda x, y, z: fp(f, x, y, z)
    H = lambda x, y, z: fp(f, x, y, z, True)
    bob = math.sin(f.bob) * 0.025
    red = 0xd8502a
    shellc = 0xe8d2b0
    band = 0xa87a50
    inshell = g.o.state == "shell"
    # the shell on his back: a spiral of shrinking whorls
    base_y = 0.55 if not inshell else 0.45
    for j in range(7):
        k = j / 6
        a = k * 4.5
        y = base_y + k * 0.75 + bob
        z = -0.35 - math.sin(a) * 0.18 * (1 - k) - k * 0.1
        x = math.cos(a) * 0.18 * (1 - k)
        s = 0.95 * (1 - k * 0.75)
        if inshell:
            z += 0.2
        orb(P(x, y, z), s, s * 0.85, s, shellc if j % 2 == 0 else band)
    if inshell:
        # only the big claw shows, plugging the opening
        orb(P(0.0, 0.75 + bob, 0.32), 0.62, 0.55, 0.25, 0xb03a4a)
        orb(P(0.1, 0.92 + bob, 0.42), 0.18, 0.12, 0.1, 0xf0d0c0)
        return
    # legs
    for j in range(2):
        for sd in (-1, 1):
            hip = P(sd * 0.2, 0.62 + bob, 0.15 - j * 0.15)
            knee = P(sd * 0.48, 0.5, 0.25 - j * 0.2)
            foot = P(sd * 0.52, 0.03, 0.35 - j * 0.25)
            limb(hip, knee, 0.05, red)
            orb(knee, 0.09, 0.09, 0.09, 0xf0e0d0)
            limb(knee, foot, 0.04, red)
    # body and head
    orb(P(0, 0.75 + bob, 0.12), 0.5, 0.42, 0.42, red)
    head = H(0, 1.0 + bob, 0.25)
    orb(head, 0.36, 0.28, 0.3, red)
    for sd in (-1, 1):
        e0 = H(sd * 0.08, 1.08 + bob, 0.34)
        e1 = H(sd * 0.14, 1.36 + bob, 0.36)
        limb(e0, e1, 0.03, red)
        orb(e1, 0.1, 0.12, 0.1, 0x1a1a1a)
        orb(H(sd * 0.13, 1.39 + bob, 0.4), 0.03, 0.03, 0.03, 0xffffff)
        limb(H(sd * 0.04, 1.02 + bob, 0.4), H(sd * 0.3, 1.5, 0.75), 0.01, 0xf0b090)
    # claws: a little one (left) and a great big one (right)
    for k in range(2):
        sd = -1 if k == 0 else 1
        h = f.hands[k]
        big = k == 1
        sh = P(sd * 0.3, 0.9 + bob, 0.25)
        fist = P(h.p[0], h.p[1], h.p[2])
        mid = P((sd * 0.3 + h.p[0]) * 0.5 + sd * 0.15, (0.9 + h.p[1]) * 0.5 - 0.1, (0.25 + h.p[2]) * 0.5)
        limb(sh, mid, 0.07 if big else 0.05, red)
        limb(mid, fist, 0.08 if big else 0.05, red)
        c = 0xb03a4a if f.flash < 0.5 else 0xffffff
        tell = g.o.state == "windup" and g.o.move is not None and g.o.move.hand == k
        if tell and int(t() * 12) % 2 == 0:
            c = 0xff8a5a
        s = 0.5 if big else 0.24
        orb(fist, s, s * 0.7, s * 0.8, c)
        orb(P(h.p[0] + sd * 0.05, h.p[1] + s * 0.25, h.p[2] + s * 0.4), s * 0.35, s * 0.25, s * 0.6, 0xf0d0c0)


def draw_octo(f):
    P = lambda x, y, z: fp(f, x, y, z)
    H = lambda x, y, z: fp(f, x, y, z, True)
    bob = math.sin(f.bob) * 0.05
    col = 0xb04a6a
    dark = 0x7a2a4a
    if f.flash > 0.5:
        col = 0xffffff
    # six legs on the sand, curling
    for j in range(6):
        a = (j / 6) * 6.283 + 0.3
        px = 0.0
        py = 0.62 + bob
        pz = 0.0
        prev = P(px, py, pz)
        for s in range(5):
            k = (s + 1) / 5
            r = 0.15 + k * 0.6
            cur = math.sin(g.caustic * 2.2 + j + s * 0.8) * 0.1
            nx = math.cos(a + cur) * r
            nz = math.sin(a + cur) * r
            ny = max(0.04, 0.62 + bob - k * 0.9 + k * k * 0.3)
            pt = P(nx, ny, nz)
            limb(prev, pt, 0.085 * (1 - k * 0.7), col if s % 2 == 0 else shade(col, 0.9))
            prev = pt
    # the mantle (her big head)
    orb(H(0, 1.25 + bob, -0.08), 0.62, 0.78, 0.66, col)
    for j in range(7):
        orb(H(math.sin(j * 2.1) * 0.22, 1.35 + bob + math.cos(j * 1.3) * 0.2, -0.08 + math.cos(j * 2.9) * 0.28), 0.08, 0.06, 0.08, dark)
    orb(P(0, 0.78 + bob, 0.0), 0.5, 0.3, 0.48, col)
    # eyes with sideways pupils
    for sd in (-1, 1):
        e = H(sd * 0.2, 0.95 + bob, 0.22)
        orb(e, 0.16, 0.14, 0.12, 0xf0e0a0)
        orb(H(sd * 0.2, 0.95 + bob, 0.28), 0.1, 0.03, 0.03, 0x111111)
        orb(H(sd * 0.2, 1.04 + bob, 0.24), 0.18, 0.04, 0.1, dark)
    orb(H(0.22, 0.86 + bob, 0.18), 0.07, 0.05, 0.05, dark)  # siphon
    # two fighting arms out to the hands, with curled tips
    for k in range(2):
        sd = -1 if k == 0 else 1
        h = f.hands[k]
        sh = P(sd * 0.2, 0.75 + bob, 0.2)
        fist = P(h.p[0], h.p[1], h.p[2])
        mid = P((sd * 0.2 + h.p[0]) * 0.5 + sd * 0.25, (0.75 + h.p[1]) * 0.5 - 0.15, (0.2 + h.p[2]) * 0.5)
        tell = g.o.state == "windup" and g.o.move is not None and g.o.move.hand == k
        c = 0xff8a9a if tell and int(t() * 12) % 2 == 0 else col
        limb(sh, mid, 0.085, c)
        limb(mid, fist, 0.065, c)
        orb(fist, 0.16, 0.14, 0.16, c)
        for j in range(3):
            orb(P(h.p[0] + sd * 0.03, h.p[1] - 0.04, h.p[2] - 0.08 - j * 0.08), 0.05, 0.05, 0.05, 0xf0c0c8)


def draw_lobster(f):
    P = lambda x, y, z: fp(f, x, y, z)
    H = lambda x, y, z: fp(f, x, y, z, True)
    bob = math.sin(f.bob) * 0.02
    col = 0x2a4060
    dark = 0x1a2840
    tip = 0xd86a3a
    if f.flash > 0.5:
        col = 0xffffff
    # tail curled down behind, segments to a fan
    for j in range(6):
        k = j / 5
        y = 0.85 - k * 0.75 + bob
        z = -0.25 - math.sin(k * 2.2) * 0.4
        s = 0.4 - k * 0.12
        orb(P(0, max(0.08, y), z), s, s * 0.6, s * 0.8, col if j % 2 == 0 else dark)
    for j in range(3):
        orb(P((j - 1) * 0.16, 0.08, -0.72), 0.16, 0.04, 0.28, tip, (j - 1) * 20)
    # legs
    for j in range(4):
        for sd in (-1, 1):
            hip = P(sd * 0.16, 0.95 + bob, 0.05 - j * 0.08)
            knee = P(sd * 0.42, 0.55, 0.1 - j * 0.12)
            foot = P(sd * 0.45, 0.03, 0.18 - j * 0.16)
            limb(hip, knee, 0.03, dark)
            limb(knee, foot, 0.025, tip)
    # body, armoured head, the long antennae
    orb(P(0, 1.08 + bob, 0.02), 0.44, 0.55, 0.44, col)
    head = H(0, 1.48 + bob, 0.1)
    orb(head, 0.38, 0.34, 0.42, col)
    orb(H(0, 1.6 + bob, 0.1), 0.3, 0.14, 0.34, 0x5a7aa0)    # the helmet's shine
    limb(H(0, 1.5 + bob, 0.3), H(0, 1.55 + bob, 0.58), 0.03, tip)   # rostrum spike
    for sd in (-1, 1):
        e = H(sd * 0.12, 1.58 + bob, 0.32)
        orb(e, 0.08, 0.08, 0.08, 0x111111)
        sw = math.sin(g.caustic * 0.9 + sd) * 0.3
        a0 = H(sd * 0.08, 1.5 + bob, 0.36)
        a1 = H(sd * (0.4 + sw * 0.3), 2.1, 0.4)
        a2 = H(sd * (0.9 + sw), 2.3, -0.4)
        limb(a0, a1, 0.025, tip)
        limb(a1, a2, 0.015, tip)
    # claws: cutter (left), crusher (right)
    for k in range(2):
        sd = -1 if k == 0 else 1
        h = f.hands[k]
        sh = P(sd * 0.26, 1.2 + bob, 0.2)
        fist = P(h.p[0], h.p[1], h.p[2])
        mid = P((sd * 0.26 + h.p[0]) * 0.5 + sd * 0.2, (1.2 + h.p[1]) * 0.5 - 0.15, (0.2 + h.p[2]) * 0.5)
        limb(sh, mid, 0.07, col)
        orb(mid, 0.12, 0.12, 0.12, dark)
        limb(mid, fist, 0.08, col)
        tell = g.o.state == "windup" and g.o.move is not None and g.o.move.hand == k
        c = 0xff9a5a if tell and int(t() * 12) % 2 == 0 else col
        big = k == 1
        s = 0.5 if big else 0.34
        orb(fist, s * 0.75, s * 0.55, s, c)
        orb(P(h.p[0] + sd * 0.06, h.p[1] + 0.06, h.p[2] + s * 0.55), s * 0.3, s * 0.22, s * 0.55, tip)
        orb(P(h.p[0] - sd * 0.06, h.p[1] - 0.04, h.p[2] + s * 0.5), s * 0.25, s * 0.2, s * 0.5, tip)
        if big:
            for j in range(3):
                orb(P(h.p[0] + (j - 1) * 0.1, h.p[1] + 0.14, h.p[2]), 0.07, 0.07, 0.07, dark)


def draw_opp():
    k = g.spec.kind
    g.dsc = g.o.sc
    if k == "crab":
        draw_crab(g.o)
    elif k == "octo":
        draw_octo(g.o)
    else:
        draw_lobster(g.o)
    g.dsc = 1.0


def draw_me():
    g.dsc = g.p.sc
    draw_shrimp(g.p)
    g.dsc = 1.0


def fight_cam():
    p = g.p
    o = g.o
    sx = (rnd(2) - 1) * g.shake * 0.25
    sy = (rnd(2) - 1) * g.shake * 0.2
    # over your shoulder, a little to the right and high, so your shrimp sits low on the screen
    cx = p.x * 0.8 + p.lx * 0.6 + 0.95 + sx
    cy = 2.3 - p.duck * 0.35 + sy
    cz = p.z + 1.95
    tx = o.x * 0.85 + p.x * 0.15 + 0.05
    ty = 1.0
    tz = o.z
    if g.mode == "pdown":
        cy = 0.9
        cz = p.z + 1.6
        ty = 1.3
    cam(cx, cy, cz, tx, ty, tz, 50)


def _draw():
    psx(1, 1)
    m = g.mode
    if m == "title":
        a = math.sin(g.mode_t * 0.3) * 1.1
        cam(math.sin(a) * 2.7, 1.5, math.cos(a) * 2.7, 0, 0.9, 0, 55)
        draw_pool()
        draw_me()
        draw_opp()
        draw_fx()
        draw_title()
        return
    if m == "ladder":
        draw_ladder()
        return
    if m == "champ":
        a = g.mode_t * 0.4
        g.p.tlx = 0.0
        cam(math.sin(a) * 2.2, 1.4, g.p.z + math.cos(a) * 2.2, 0, 1.1, g.p.z, 55)
        draw_pool()
        draw_me()
        draw_fx()
        draw_champ()
        return
    if m == "intro":
        a = 0.6 - ease(g.mode_t / 2.0) * 0.6
        o = g.o
        cam(o.x + math.sin(a) * 2.6, 1.3, o.z + math.cos(a) * 2.6, o.x, 1.0, o.z, 55)
    else:
        fight_cam()
    draw_pool()
    draw_opp()
    draw_me()
    draw_ink()
    draw_fx()
    draw_hud()


# ---------------------------------------------------------------- 2D
def bar(x, y, w, h, frac, col, back=0xff1a1a24):
    rect(x - 1, y - 1, w + 2, h + 2, 0xff000000)
    rect(x, y, w, h, back)
    rect(x, y, int(w * clamp(frac, 0.0, 1.0)), h, col)


def ctext(s, y, col, small=False):
    w = len(s) * (4 if small else 7)
    text(s, 160 - w // 2 + 1, y + 1, 0x000000, small)
    text(s, 160 - w // 2, y, col, small)


def draw_hud():
    p = g.p
    o = g.o
    if g.mode == "intro":
        rect(0, 150, 320, 52, 0xc0000000)
        ctext(g.spec.name, 158, 0xffd25a)
        ctext(g.spec.title, 174, 0xffffff)
        ctext("TIDE POOL " + str(g.fight + 1) + ": " + g.spec.pool, 188, 0x9ad8ff, True)
        return
    # ink: the cloud itself is 3D (draw_ink); this just dims the water
    if g.ink > 0:
        k = min(1.0, g.ink / 0.6)
        rect(0, 0, 320, 240, (int(110 * k) << 24) | 0x0c0610)
    # bars
    rect(0, 0, 320, 24, 0xa0000000)
    text("YOU", 4, 2, 0x9affd0)
    bar(30, 4, 110, 7, p.hp / 100.0, 0xff5ae08a)
    bar(30, 14, 70, 4, p.stam / 100.0, 0xffffd25a if p.stam > 25 else 0xffff7a4a)
    nm = g.spec.name
    text(nm, 316 - len(nm) * 7, 2, 0xff9a8a)
    bar(206, 14, 110, 5, o.hp / o.maxhp, 0xffff6a5a)
    # knockdowns: pips under each bar
    for k in range(o.downs):
        rect(104 + k * 6, 14, 4, 4, 0xffffd25a)
    for k in range(p.downs):
        rect(200 - k * 6, 14, 4, 4, 0xffff6a5a)
    # the cavitation charge
    if p.charge >= 0:
        bar(110, 200, 100, 6, p.charge, 0xffffffff if p.charge >= 1 else 0xff9ad8ff)
        ctext("CAVITATION " + ("READY!" if p.charge >= 1 else ""), 190, 0xffffff, True)
    # sway gauge
    rect(140, 230, 40, 3, 0x60ffffff)
    sx = 160 + int(p.sway * 20)
    rect(sx - 1, 227, 3, 9, 0xff9affd0 if abs(p.sway) > SWAY_DODGE else 0xffffffff)
    if p.duck > 0.5:
        text("DUCK", 186, 228, 0x9affd0, True)
    if p.guard:
        text("GUARD", 108, 228, 0xc8d8ff, True)
    # training wheels in the first pool: which way to lean
    if g.fight == 0 and o.state == "windup" and o.move is not None and g.ink <= 0:
        lane = o.move.lane
        hint = {"L": "LEAN RIGHT >>", "R": "<< LEAN LEFT", "C": "LEAN OR DUCK", "HIGH": "LEAN! (NOT DUCK)", "LOW": "STEP BACK", "SHELL": "UPPERCUT IT"}
        if lane in hint:
            ctext(hint[lane], 40, 0xffd25a)
    if g.p.grabbed > 0:
        ctext("MASH Q / E", 120, 0xff8a7a)
        bar(120, 134, 80, 5, p.mash / 9.0, 0xffff8a7a)
    # counts
    if g.count >= 0 and g.count_n > 0:
        big_num(g.count_n, 160, 40, 6, 0xffffffff)
        if g.mode == "pdown":
            ctext("MASH Q / E / SPACE TO GET UP", 150, 0xffd25a)
            bar(110, 164, 100, 5, p.mash / p.need, 0xff9affd0)
    # messages
    if g.msg is not None and g.msg_t > 0:
        s, col, life, big = g.msg
        if big:
            w = len(s) * 7
            rect(160 - w // 2 - 6, 70, w + 12, 18, 0xa0000000)
            ctext(s, 73, col)
        else:
            ctext(s, 96, col)
    if g.red > 0:
        rect(0, 0, 320, 240, (int(150 * g.red) << 24) | 0xc01010)
    if g.white > 0:
        rect(0, 0, 320, 240, (int(255 * min(1.0, g.white)) << 24) | 0xffffff)
    if g.mode == "fight" and g.mode_t < 5 and g.fight == 0 and not TEST:
        rect(0, 206, 320, 18, 0xa0000000)
        ctext("Q/E JAB  A/D HOOK  W UPPER  S BODY  SPACE SMASH", 209, 0xd8d0e0, True)
        ctext("MOUSE: LEAN AND DUCK   RIGHT BUTTON: GUARD   ARROWS: STEP", 216, 0xd8d0e0, True)
    if g.mode == "fight" and not mouse_locked() and not TEST and not g.auto:
        ctext("CLICK TO TAKE THE MOUSE", 216 if g.mode_t >= 5 else 196, 0xffd25a, True)
    if g.mode == "won":
        rect(0, 100, 320, 40, 0xc0000000)
        ctext("KNOCKOUT!", 106, 0xffd25a)
        ctext("YOU BEAT " + g.spec.name, 122, 0xffffff, True)
        if g.mode_t > 1.5:
            ctext("CLICK TO GO ON", 130, 0x9ad8ff, True)
    if g.mode == "lost":
        rect(0, 100, 320, 40, 0xc0000000)
        ctext("YOU GOT WASHED OUT", 106, 0xff7a6a)
        if g.mode_t > 1.0:
            ctext("CLICK TO TRY AGAIN", 124, 0x9ad8ff, True)


DIGITS = ["111101101101111", "010110010010111", "111001111100111", "111001111001111", "101101111001001",
          "111100111001111", "111100111101111", "111001001010010", "111101111101111", "111101111001111"]


def big_num(n, cx, y, sc, col):
    s = str(n)
    w = len(s) * 4 * sc - sc
    x0 = cx - w // 2
    for i in range(len(s)):
        bits = DIGITS[int(s[i])]
        for k in range(15):
            if bits[k] == "1":
                x = x0 + i * 4 * sc + (k % 3) * sc
                yy = y + (k // 3) * sc
                rect(x + 2, yy + 2, sc, sc, 0xa0000000)
                rect(x, yy, sc, sc, col)


def draw_ink():
    if g.ink <= 0:
        return
    p = g.p
    o = g.o
    life = 2.6
    age = life - g.ink
    grow = ease(age / 0.35)
    fade = min(1.0, g.ink / 0.7)
    cx = (p.x + o.x) * 0.5
    cz = (p.z + o.z) * 0.5 + 0.35
    for j in range(24):
        a = j * 2.39
        r = 0.25 + (j % 5) * 0.16
        drift = age * (0.15 + (j % 3) * 0.08)
        x = cx + math.cos(a) * r * (1 + drift)
        y = 0.6 + (j % 6) * 0.2 + math.sin(a * 1.7) * 0.15 + drift * 0.4
        z = cz + math.sin(a) * r * 0.5
        sz = (0.35 + (j % 4) * 0.1) * grow * fade
        orb((x, y, z), sz, sz * 0.9, sz, 0x1a1024 if j % 3 else 0x2a1836)


def draw_title():
    rect(40, 60, 240, 84, 0xc0000000)
    rect(40, 60, 240, 1, 0xffe04a5a)
    ctext("PRAWN PUNCH", 72, 0xff8aa8)
    ctext("THE HARDEST PUNCH IN THE SEA", 92, 0xffffff, True)
    ctext("THREE TIDE POOLS. ONE SHRIMP.", 102, 0x9ad8ff, True)
    if int(g.mode_t * 2) % 2 == 0:
        ctext("CLICK TO START", 122, 0xffd25a)


def draw_ladder():
    cls(0x0c2030)
    rect(0, 0, 320, 240, 0xff0c2030)
    ctext("THE TIDE POOL CIRCUIT", 10, 0xffd25a)
    for k in range(3):
        s = g.roster[k]
        x = 12 + k * 102
        y = 34
        done = k < g.best
        nxt = k == g.fight
        rect(x, y, 94, 150, 0xff2a5a7a if nxt else 0xff16364a)
        rect(x + 2, y + 2, 90, 146, 0xff0c2030)
        col = (0xd8502a, 0xb04a6a, 0x2a4060)[k]
        # a little portrait
        rect(x + 22, y + 14, 50, 40, col)
        rect(x + 30, y + 24, 8, 8, 0xffffffff)
        rect(x + 56, y + 24, 8, 8, 0xffffffff)
        rect(x + 33, y + 27, 3, 3, 0xff000000)
        rect(x + 59, y + 27, 3, 3, 0xff000000)
        if k == 0:
            rect(x + 14, y + 52, 66, 10, 0xffe8d2b0)
        elif k == 1:
            for j in range(5):
                rect(x + 18 + j * 12, y + 54, 6, 12, col)
        else:
            rect(x + 26, y + 10, 42, 6, 0xff5a7aa0)
            rect(x + 8, y + 30, 12, 14, 0xffd86a3a)
            rect(x + 74, y + 26, 16, 18, 0xffd86a3a)
        text(s.name, x + 47 - len(s.name) * 7 // 2, y + 72, 0xffffff)
        text(s.pool, x + 47 - len(s.pool) * 2, y + 88, 0x9ad8ff, True)
        text("HP " + str(s.hp), x + 47 - 12, y + 98, 0xb8b0c0, True)
        if done:
            text("BEATEN", x + 26, y + 120, 0x9affd0)
        elif nxt:
            text("NEXT", x + 33, y + 120, 0xffd25a)
        else:
            text("LOCKED", x + 26, y + 120, 0x5a6a7a)
    s = g.roster[g.fight]
    tip = s.tip
    # wrap the tip to two lines
    words = tip.split(" ")
    lines = [""]
    for w in words:
        if len(lines[-1]) + len(w) + 1 > 74:
            lines.append("")
        lines[-1] = (lines[-1] + " " + w).strip()
    y = 194
    for ln in lines:
        ctext(ln, y, 0xd8d0e0, True)
        y += 8
    if int(g.mode_t * 2) % 2 == 0:
        ctext("CLICK TO FIGHT " + s.name, 222, 0xffd25a)


def draw_champ():
    rect(30, 50, 260, 70, 0xc0000000)
    ctext("CHAMPION OF THE TIDE POOLS", 60, 0xffd25a)
    ctext("NOTHING IN THE SEA HITS HARDER THAN YOU.", 82, 0xffffff, True)
    ctext("(IT'S TRUE. LOOK IT UP.)", 92, 0x9ad8ff, True)
    if g.mode_t > 2:
        ctext("CLICK FOR THE TITLE", 106, 0xffd25a, True)
