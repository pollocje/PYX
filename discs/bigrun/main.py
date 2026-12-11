# BIG RUN
# A first person free running game in raw concrete. Run, jump, slide, vault, wall run and climb from A to B.
# The courses live in map.txt (one map, three courses far apart): edit them in the MAP tab.
#   start <n>   where course n begins (facing its yaw)
#   finish <n>  the beacon: reach it to stop the clock
#   hint <key>  a line of help when you're near (see HINTS)
# Solid boxes are what you run on; non-solid ones are scenery.
import math

TEST = None  # ("run", course, [(z, "keys"), ...]): play a course by itself; each entry's keys are held once
#               you're past z (courses run toward -Z). Keys: w a s d space crouch yaw=N pitch=N. Prints progress.

# ---------------- tuning ----------------
G = 24.0          # gravity
JUMP = 8.2        # take-off speed: about 1.4 m high
RUN = 9.0         # top running speed
ACC = 50.0        # how fast you get up to speed on the ground
STOP = 40.0       # how fast you stop when you let go
AIR = 14.0        # steering in the air
RAD = 0.3         # body radius
HEIGHT = 1.75     # standing
LOW = 0.9         # sliding / crouching
EYE = 1.6
EYE_LOW = 0.75
STEP = 0.4        # steps you just walk up
VAULT_MAX = 1.3   # a wall this high (above your feet) you vault
REACH = 2.15      # a ledge this high above your feet (in the air) you can climb onto
SENS = 0.16
WALL_TIME = 1.5   # longest wall run
SLIDE_MAX = 17.0  # fastest a slide down a slope gets you

COURSES = [  # sky = the horizon (and fog) colour; top = overhead; glow = the sunset side; sun_r 0 = no sun
    {"name": "INTAKE", "sky": 0x6a4a6a, "top": 0x1c1830, "glow": 0xd8784c, "sun": 0xffc890, "sun_r": 5,
     "fog": (30, 170), "amb": 0.40, "accent": 0xff6a1f, "par": 30.0},
    {"name": "OVERPASS", "sky": 0x4a3058, "top": 0x120e24, "glow": 0xa84870, "sun": 0xff9a80, "sun_r": 3,
     "fog": (26, 150), "amb": 0.38, "accent": 0x3fe0d0, "par": 38.0},
    {"name": "TOWER", "sky": 0x262040, "top": 0x07070f, "glow": 0x5a3a70, "sun": 0, "sun_r": 0,
     "fog": (22, 135), "amb": 0.36, "accent": 0xe0407a, "par": 40.0},
    {"name": "SPRAWL", "sky": 0x7a4868, "top": 0x181024, "glow": 0xf08a50, "sun": 0xffd8a0, "sun_r": 7,
     "fog": (28, 160), "amb": 0.40, "accent": 0x9fd8ff, "par": 30.0},
    {"name": "SWITCHBACK", "sky": 0x3a3a5c, "top": 0x0c0c1c, "glow": 0xd05a7a, "sun": 0xffb0a0, "sun_r": 4,
     "fog": (26, 150), "amb": 0.38, "accent": 0xffd060, "par": 30.0},
    {"name": "SPILLWAY", "sky": 0x5a3448, "top": 0x140c1c, "glow": 0xff7a48, "sun": 0xffc080, "sun_r": 6,
     "fog": (32, 180), "amb": 0.40, "accent": 0xff8a5a, "par": 30.0},
    {"name": "COMPOUND", "sky": 0x4a3460, "top": 0x0a0818, "glow": 0xe06a8a, "sun": 0xffb8c0, "sun_r": 5,
     "fog": (34, 190), "amb": 0.40, "accent": 0xc0a8ff, "par": 50.0},
    {"name": "NOCTURNE", "sky": 0x0e1424, "top": 0x020308, "glow": 0x1c2850, "sun": 0xd8e0f0, "sun_r": 4.0,
     "sun_yaw": -40, "sun_h": 30, "light": (0.64, -0.22, 0.74), "fog": (14, 100), "amb": 0.16,
     "accent": 0x40e8ff, "par": 38.0, "music": "night", "story": "figure"},
    {"name": "DAYBREAK", "sky": 0xe8c8b0, "top": 0x5a88c8, "glow": 0xffd8a8, "sun": 0xfff4dc, "sun_r": 7.0,
     "sun_yaw": 70, "sun_h": 9, "light": (-0.75, -0.35, 0.56), "fog": (50, 280), "amb": 0.52,
     "accent": 0x6ef0b0, "par": 34.0, "music": "day"},
]

HINTS = {
    "move": ["WASD  RUN", "MOUSE  LOOK"],
    "jump": ["SPACE  JUMP", "KEEP RUNNING AT THE EDGE"],
    "vault": ["RUN AT A LOW WALL", "YOU VAULT IT WITHOUT SLOWING"],
    "slide": ["SHIFT OR C WHILE RUNNING  SLIDE", "UNDER THE SLAB"],
    "wallrun": ["JUMP ALONGSIDE THE WALL", "YOU RUN ON IT. SPACE KICKS OFF"],
    "climb": ["JUMP AT A HIGH LEDGE", "HOLD W TO PULL YOURSELF UP"],
    "chain": ["WALL RUN, KICK OFF, WALL RUN", "DON'T LOOK DOWN"],
    "beams": ["STAY LOW", "SLIDE THROUGH ALL THREE"],
    "drop": ["THE BEACON IS BELOW", "DROP"],
    "turn": ["THE WAY ISN'T ALWAYS AHEAD"],
    "high": ["THE WALL GOES ALL THE WAY", "OR DROP TO THE CATWALK"],
    "spill": ["SLIDE DOWN THE SLOPES", "THEY SPEED YOU UP"],
    "gap": ["TOO SLOW? THE RAMP ON THE LEFT", "GOES THE LONG WAY ROUND"],
    "leap": ["SLIDE THE RAMP AND LEAP", "OR WALK THE HIGH BEAM"],
    "compound": ["THE LONG ONE", "EVERY WAY GOES THROUGH"],
    "roof": ["THE CORRIDOR, OR THE CRATE", "TO THE BROKEN ROOF"],
    "stack": ["CLIMB THE STACK", "OR RUN THE CANYON WALLS"],
    "up": ["CLIMB, VAULT OR RUN", "IT'S ALL UP FROM HERE"],
    "chain2": ["THREE WALLS", "OR THE TRENCH BELOW"],
    "night": ["MIND THE GAPS", "THE LIGHTS SHOW THE WAY"],
    "dawn": ["SMALL STEPS", "OR THE LOG ON THE RIGHT"],
    "logs": ["HOP UP THE LOGS", "OR RUN THE WALL"],
    "launch": ["RUN UP THE RAMP AND JUMP", "OR TAKE THE LOW STONES"],
    "wallramp": ["RAMP INTO THE WALL", "OR THE STEPS"],
    "kicker": ["PICK A LOG", "SLIDE THE DROP, FLY THE KICKER"],
    "tower": ["RUN THE LEDGE, THEN THE TOWER", "OR WALK THE PIPE"],
    "trench": ["DOWN INTO THE TRENCH", "OR ALONG THE WALL TOPS"],
    "discs": ["UP THE DISCS", "OR UP THE RAMP"],
    "descent": ["SLIDE AND LEAP", "OR HOP THE COLUMNS DOWN"],
    "branch": ["THERE'S ALWAYS ANOTHER WAY", "LOOK UP. LOOK DOWN."],
}

# ---------------- block font (3x5) ----------------
GLYPHS = {
    "?": "##.|..#|.#.|...|.#.", "'": ".#.|.#.|...|...|...",
    "A": ".#.|#.#|###|#.#|#.#", "B": "##.|#.#|##.|#.#|##.", "C": ".##|#..|#..|#..|.##", "D": "##.|#.#|#.#|#.#|##.",
    "E": "###|#..|##.|#..|###", "F": "###|#..|##.|#..|#..", "G": ".##|#..|#.#|#.#|.##", "H": "#.#|#.#|###|#.#|#.#",
    "I": "###|.#.|.#.|.#.|###", "J": "..#|..#|..#|#.#|.#.", "K": "#.#|#.#|##.|#.#|#.#", "L": "#..|#..|#..|#..|###",
    "M": "#.#|###|###|#.#|#.#", "N": "##.|#.#|#.#|#.#|#.#", "O": ".#.|#.#|#.#|#.#|.#.", "P": "##.|#.#|##.|#..|#..",
    "Q": ".#.|#.#|#.#|##.|.##", "R": "##.|#.#|##.|#.#|#.#", "S": ".##|#..|.#.|..#|##.", "T": "###|.#.|.#.|.#.|.#.",
    "U": "#.#|#.#|#.#|#.#|###", "V": "#.#|#.#|#.#|#.#|.#.", "W": "#.#|#.#|###|###|#.#", "X": "#.#|#.#|.#.|#.#|#.#",
    "Y": "#.#|#.#|.#.|.#.|.#.", "Z": "###|..#|.#.|#..|###", "0": "###|#.#|#.#|#.#|###", "1": ".#.|##.|.#.|.#.|###",
    "2": "##.|..#|.#.|#..|###", "3": "##.|..#|.#.|..#|##.", "4": "#.#|#.#|###|..#|..#", "5": "###|#..|##.|..#|##.",
    "6": ".##|#..|###|#.#|###", "7": "###|..#|.#.|.#.|.#.", "8": "###|#.#|###|#.#|###", "9": "###|#.#|###|..#|##.",
    ":": "...|.#.|...|.#.|...", ".": "...|...|...|...|.#.", "-": "...|...|###|...|...", " ": "...|...|...|...|...",
    "/": "..#|..#|.#.|#..|#..", "!": ".#.|.#.|.#.|...|.#.",
}
FONT = {}
for _k in GLYPHS:
    FONT[_k] = GLYPHS[_k].replace("|", "")


def big(s, x, y, px=2, color=0xffffff):
    """Chunky 3x5 letters, `px` screen pixels per dot."""
    cx = x
    for ch in str(s).upper():
        g = FONT.get(ch, FONT[" "])
        for i in range(15):
            if g[i] == "#":
                rect(int(cx + (i % 3) * px), int(y + (i // 3) * px), px, px, color)
        cx += 4 * px


def big_w(s, px=2):
    return len(str(s)) * 4 * px - px


def pad2(n):
    return ("0" + str(n)) if n < 10 else str(n)


def fmt(t):
    cs = int(t * 100 + 0.5)
    m = cs // 6000
    s = (cs // 100) % 60
    return str(m) + ":" + pad2(s) + "." + pad2(cs % 100)


def r2(v):
    return str(round(v, 2))


def clamp(v, a, b):
    return a if v < a else (b if v > b else v)


def approach(v, target, step):
    if v < target:
        return min(target, v + step)
    return max(target, v - step)


# ---------------- the world ----------------
BOXES = []     # solid boxes: (x0, y0, z0, x1, y1, z1)
GRID = {}      # cell -> box indices
CELL = 8.0
EPS = 0.0005


def cell_key(ix, iz):
    return (ix + 4096) * 8192 + (iz + 4096)


# Ramps: a map box whose texture is ramp_xp / ramp_xn / ramp_zp / ramp_zn is a slope rising toward
# +X / -X / +Z / -Z, from its bottom at the low end to its top at the high end. The game hides the box
# and draws a wedge instead.
RAMPS = []    # (x0, y0, z0, x1, y1, z1, dir)
RAMP_DOWN = {"xp": (-1.0, 0.0), "xn": (1.0, 0.0), "zp": (0.0, -1.0), "zn": (0.0, 1.0)}
RAMP_RY = {"zp": 0, "zn": 180, "xp": 90, "xn": 270}


def ramp_h(r, x, z):
    d = r[6]
    if d == "xp":
        k = (x - r[0]) / (r[3] - r[0])
    elif d == "xn":
        k = (r[3] - x) / (r[3] - r[0])
    elif d == "zp":
        k = (z - r[2]) / (r[5] - r[2])
    else:
        k = (r[5] - z) / (r[5] - r[2])
    return r[1] + (r[4] - r[1]) * clamp(k, 0.0, 1.0)


def ramp_slope(r):
    run = (r[3] - r[0]) if r[6][0] == "x" else (r[5] - r[2])
    return (r[4] - r[1]) / run


def ramp_lift(r):
    """How fast you're rising while running up ramp r (0 if not going uphill)."""
    if not r:
        return 0.0
    ddx, ddz = RAMP_DOWN[r[6]]
    up = -(p.vx * ddx + p.vz * ddz)
    return clamp(up * ramp_slope(r), 0.0, 9.0)


def ramp_at(x, z):
    """The ramp under (x, z) and its surface height there, or (None, 0)."""
    best, bh = None, -1e9
    for r in RAMPS:
        if r[0] <= x <= r[3] and r[2] <= z <= r[5]:
            h = ramp_h(r, x, z)
            if h > bh:
                best, bh = r, h
    return best, bh


# Round and other shapes, also marked by a map box's texture:
#   cyl        a solid round column/platform filling the box (radius = half its narrower side)
#   pipe / log a round pipe (or bark-covered log) along the box's longer side (collides as the box)
#   deco_ball / deco_cone / deco_pyr   scenery shapes (no collision)
#   lamp       a box that glows (drawn unlit): lamps, neon route strips, lit windows; no collision
CYLS = []     # (cx, cz, r, y0, y1, color, "cyl")
PIPES = []    # (x1, y, z1, x2, y, z2, r, color)
DECOS = []    # (kind, cx, cy, cz, sx, sy, sz, color)
LAMPS = []    # (cx, cy, cz, sx, sy, sz, color)


def build_world():
    global BOXES, GRID
    BOXES = []
    GRID = {}
    RAMPS.clear()
    for lst in (CYLS, PIPES, DECOS, LAMPS):
        lst.clear()
    for b in map_boxes():
        tex = b[7]
        cx, cy, cz = (b[0] + b[3]) * 0.5, (b[1] + b[4]) * 0.5, (b[2] + b[5]) * 0.5
        sx, sy, sz = b[3] - b[0], b[4] - b[1], b[5] - b[2]
        if tex == "cyl":
            CYLS.append((cx, cz, min(sx, sz) * 0.5, b[1], b[4], b[9], "cyl"))
            map_show(b[8], False)
            continue
        if tex == "lamp":
            LAMPS.append((cx, cy, cz, sx, sy, sz, b[9]))
            map_show(b[8], False)
            continue
        if tex.startswith("deco_"):
            DECOS.append((tex[5:], cx, cy, cz, sx, sy, sz, b[9]))
            map_show(b[8], False)
            continue
        if tex in ("pipe", "log"):
            r = min(sy, min(sx, sz)) * 0.5
            look = "raw" if tex == "pipe" else "log"
            if sx >= sz:
                PIPES.append((b[0], cy, cz, b[3], cy, cz, r, b[9], look))
            else:
                PIPES.append((cx, cy, b[2], cx, cy, b[5], r, b[9], look))
            map_show(b[8], False)
        if b[7].startswith("ramp_") and b[7][5:] in RAMP_DOWN:
            RAMPS.append((b[0], b[1], b[2], b[3], b[4], b[5], b[7][5:]))
            map_show(b[8], False)
            continue
        if not b[6]:
            continue
        i = len(BOXES)
        BOXES.append((b[0], b[1], b[2], b[3], b[4], b[5]))
        for ix in range(int(math.floor(b[0] / CELL)), int(math.floor(b[3] / CELL)) + 1):
            for iz in range(int(math.floor(b[2] / CELL)), int(math.floor(b[5] / CELL)) + 1):
                k = cell_key(ix, iz)
                if k in GRID:
                    GRID[k].append(i)
                else:
                    GRID[k] = [i]


def near(x, z, r):
    """Indices of solid boxes within about r of (x, z)."""
    out = []
    seen = {}
    for ix in range(int(math.floor((x - r) / CELL)), int(math.floor((x + r) / CELL)) + 1):
        for iz in range(int(math.floor((z - r) / CELL)), int(math.floor((z + r) / CELL)) + 1):
            lst = GRID.get(cell_key(ix, iz))
            if lst:
                for i in lst:
                    if i not in seen:
                        seen[i] = 1
                        out.append(BOXES[i])
    return out


def hits(cand, x, y, z, h, r=0.3):
    for b in cand:
        if b[0] < x + r - EPS and b[3] > x - r + EPS and b[1] < y + h - EPS and b[4] > y + EPS \
                and b[2] < z + r - EPS and b[5] > z - r + EPS:
            return b
    return None


# ---------------- state ----------------
class P:
    pass


p = P()
mode = "title"       # title / play / done
course = 0
sel = 0
best = {}
opened = 1           # how many courses are open
clock = 0.0
running = False      # the clock has started
fade = 0.0
fade_to = None
msg_t = 0.0
newbest = False
auto_t = 0.0
auto_keys = []
cam_t = 0.0
lines = []           # speed lines
mixv = {}


THINGS = []   # (type, name, x, y, z, yaw), read once


def course_thing(kind, n):
    for th in THINGS:
        if th.type == kind and th.name == str(n):
            return th
    return None


def spawn():
    global running, clock
    s = course_thing("start", course + 1)
    p.x, p.y, p.z = s.x, s.y, s.z
    p.ox = s.x   # the course's own x (for the test script)
    p.yaw, p.pitch = s.yaw, 0.0
    if TEST and len(TEST) > 3:   # start partway through: (x, y, z, yaw), x relative to the course start
        p.x, p.y, p.z, p.yaw = s.x + TEST[3][0], TEST[3][1], TEST[3][2], TEST[3][3]
    p.vx = p.vy = p.vz = 0.0
    p.h = HEIGHT
    p.eye = EYE
    p.state = "ground"   # ground / air / wall / slide / vault / climb / dead
    p.ground_t = 0.0     # time since last on the ground
    p.jump_buf = 0.0
    p.jumped = False
    p.slide_cool = 0.0
    p.wall_n = (0.0, 0.0)
    p.wall_dir = (0.0, 0.0)
    p.wall_spd = 0.0
    p.wall_t = 0.0
    p.wall_lock = None   # the wall you last ran: not again until you land
    p.wall_cool = 0.0
    p.kicked = False     # kicked up a wall since landing
    p.move_t = 0.0
    p.move_dur = 0.0
    p.move_a = (0, 0, 0)
    p.move_b = (0, 0, 0)
    p.move_v = (0, 0)
    p.ledge_cool = 0.0
    p.dip = 0.0
    p.dip_v = 0.0
    p.roll = 0.0
    p.bob = 0.0
    p.step_d = 0.0
    p.fov = 78.0
    p.crouch_was = False
    p.on_ramp = None
    p.last_ramp = None
    p.yaw_rad = math.radians(p.yaw)
    fin = course_thing("finish", course + 1)
    p.fin = (fin.x, fin.y, fin.z)
    p.fin_side = abs(math.sin(math.radians(fin.yaw))) > 0.7   # crossed heading along X: the line runs along Z
    p.kill = min(s.y, fin.y) - 30
    running = False
    clock = 0.0


def save_game():
    save({"best": best, "opened": opened})


def _init():
    global mode, best, opened, sel, auto_t, lines, menu_scroll
    psx(warp=0, wobble=0)
    build_world()
    THINGS.clear()
    for th in map_things():
        THINGS.append(th)
    d = load()
    if d:
        best = d.get("best", {})
        opened = d.get("opened", 1)
    lines = [(rnd(6.283), rnd(1)) for _ in range(28)]
    for i, n in enumerate(["m_pad", "m_keys", "m_kick", "m_snare", "m_hats", "m_sub", "m_reese", "m_wind",
                           "n_low", "n_gust", "n_whistle", "n_drone", "n_pulse", "n_rush",
                           "d_pad", "d_keys", "d_kick", "d_snare", "d_hats", "d_sub", "d_shine", "d_air"]):
        music(n, 0.0, i)
        mixv[i] = 0.0
    mode = "title"
    sel = min(opened, len(COURSES)) - 1
    menu_scroll = clamp(sel - 1, 0, max(0, len(COURSES) - ROWS))
    if TEST:
        start(TEST[1] - 1)
        auto_t = 0.0


def start(n):
    global course, mode, fade
    course = n
    spawn()
    mode = "play"
    fade = 1.0
    mouse_lock()
    sfx("go")


# ---------------- input ----------------
def held(name):
    if TEST:
        return name in auto_keys
    if name == "w":
        return btn(2)
    if name == "s":
        return btn(3)
    if name == "a":
        return btn(0)
    if name == "d":
        return btn(1)
    if name == "space":
        return btn(4)
    if name == "crouch":
        return key("shift") or key("c") or key("ctrl") or btn(5)
    return False


def pressed(name):
    if TEST:
        return name in auto_keys and name not in auto_prev
    if name == "space":
        return btnp(4)
    return False


auto_prev = []
auto_i = -1


def auto_past(e):
    """(z, keys): once you're past z heading -Z. (axis, v, keys) with axis "x>", "x<", "z>", "z<" or "y>"."""
    if len(e) == 2:
        return p.z <= e[0]
    ax, v = e[0], e[1]
    cur = p.x - p.ox if ax[0] == "x" else (p.z if ax[0] == "z" else p.y)
    return cur > v if ax[1] == ">" else cur < v


def run_auto():
    """Plays TEST's script and prints what happens."""
    global auto_t, auto_keys, auto_prev, auto_i
    auto_prev = auto_keys
    auto_t += 1 / 60
    i = auto_i
    while i + 1 < len(TEST[2]) and auto_past(TEST[2][i + 1]):
        i += 1
    if i != auto_i:
        auto_i = i
        print("t=" + r2(auto_t) + " x=" + r2(p.x - p.ox) + " z=" + r2(p.z) + " -> " + str(TEST[2][i][-1]))
    keys = TEST[2][i][-1].split(" ") if i >= 0 else []
    auto_keys = keys
    if int(auto_t * 60) % 15 == 0:
        print("  t=" + r2(auto_t) + " pos=(" + r2(p.x) + " " + r2(p.y) + " " + r2(p.z) + ") v=(" + r2(p.vx) + " " + r2(p.vy) + " " + r2(p.vz) + ") " + str(p.state) + " h=" + r2(p.h))
    for word in keys:
        if word.startswith("yaw="):
            p.yaw = float(word[4:])
        if word.startswith("pitch="):
            p.pitch = float(word[6:])


# ---------------- moving the body ----------------
def move_body(dx, dy, dz, cand):
    """Moves one axis at a time, stopping at boxes. Returns (hit_x, hit_y, hit_z) boxes or None."""
    hx = hy = hz = None
    n = int(max(abs(dx), abs(dy), abs(dz)) / 0.2) + 1
    for _ in range(n):
        if dx:
            p.x += dx / n
            b = hits(cand, p.x, p.y, p.z, p.h)
            if b:
                if p.state in ("ground", "slide") and b[4] - p.y <= STEP and not hits(cand, p.x, b[4] + 0.001, p.z, p.h):
                    p.y = b[4] + 0.001   # walk up a small step
                else:
                    p.x = (b[0] - RAD - EPS * 2) if dx > 0 else (b[3] + RAD + EPS * 2)
                    hx = b
            if RAMPS and ramp_push(dx / n, 0.0):
                hx = RAMP_HIT
        if dz:
            p.z += dz / n
            b = hits(cand, p.x, p.y, p.z, p.h)
            if b:
                if p.state in ("ground", "slide") and b[4] - p.y <= STEP and not hits(cand, p.x, b[4] + 0.001, p.z, p.h):
                    p.y = b[4] + 0.001
                else:
                    p.z = (b[2] - RAD - EPS * 2) if dz > 0 else (b[5] + RAD + EPS * 2)
                    hz = b
            if RAMPS and ramp_push(0.0, dz / n):
                hz = RAMP_HIT
        if CYLS and (dx or dz):
            cyl_push()
        if dy:
            p.y += dy / n
            b = hits(cand, p.x, p.y, p.z, p.h)
            if b:
                p.y = (b[1] - p.h - EPS * 2) if dy > 0 else b[4]
                hy = b
            if CYLS and dy < 0:
                c = cyl_top_under(p.x, p.z, p.y, 0.8)
                if c:
                    p.y = c[4]
                    hy = c
            if RAMPS and dy < 0:
                r, h = ramp_at(p.x, p.z)
                if r and h - 0.8 < p.y < h:
                    p.y = h
                    hy = r
                    p.on_ramp = r
    return hx, hy, hz


RAMP_HIT = (0, 0, 0, 0, 0, 0)


def wall_still(cand):
    """Is the wall you're running on still beside you? On a round wall, turns you with its curve."""
    for w in side_walls(cand, 0.35):
        if w[2] is p.wall_lock:
            if len(w[2]) == 7:
                ox, oz = p.wall_dir
                tx, tz = -w[1], w[0]
                if tx * ox + tz * oz < 0:
                    tx, tz = -tx, -tz
                p.wall_n = (w[0], w[1])
                p.wall_dir = (tx, tz)
            return True
    return False


def hold_curve():
    """Running round a column: stay at its surface."""
    c = p.wall_lock
    if c and len(c) == 7:
        ex, ez = p.x - c[0], p.z - c[1]
        d = math.sqrt(ex * ex + ez * ez)
        if d > 1e-4:
            rr = c[2] + RAD + 0.01
            p.x, p.z = c[0] + ex / d * rr, c[1] + ez / d * rr


def cyl_top_under(x, z, y, below):
    """A round top you're standing on (or just sank into): within `below` under your feet."""
    for c in CYLS:
        dx, dz = x - c[0], z - c[1]
        rr = c[2] + RAD * 0.5
        if dx * dx + dz * dz < rr * rr and c[4] - below < y <= c[4] + 0.01:
            return c
    return None


def cyl_push():
    """Keeps your body out of round columns, sliding you round them (or up a small step)."""
    for c in CYLS:
        if c[3] >= p.y + p.h - EPS or c[4] <= p.y + EPS:
            continue
        dx, dz = p.x - c[0], p.z - c[1]
        rr = c[2] + RAD
        d2 = dx * dx + dz * dz
        if d2 >= rr * rr:
            continue
        if p.state in ("ground", "slide") and c[4] - p.y <= STEP:
            p.y = c[4]
            continue
        d = math.sqrt(d2)
        if d < 1e-4:
            dx, dz, d = 1.0, 0.0, 1.0
        nx, nz = dx / d, dz / d
        p.x, p.z = c[0] + nx * (rr + 0.002), c[1] + nz * (rr + 0.002)
        vn = p.vx * nx + p.vz * nz
        if vn < 0:
            p.vx -= nx * vn
            p.vz -= nz * vn


def ramp_push(dx, dz):
    """After a sideways step: walk up onto a ramp's surface, or stop at its high end. True = stopped."""
    r, h = ramp_at(p.x, p.z)
    if not r or p.y >= h or p.y + p.h <= r[1]:
        return False
    if h - p.y <= STEP + 0.1 or (p.state != "air" and h - p.y <= 0.7):
        p.y = h
        p.on_ramp = r
        return False
    p.x -= dx
    p.z -= dz
    return True


def side_walls(cand, reach=0.22):
    """Walls touching your sides (or nearly): [(nx, nz, box)], n pointing out of the wall."""
    out = []
    y0, y1 = p.y + 0.35, p.y + p.h - 0.15
    for b in cand:
        if b[1] >= y1 or b[4] <= y0:
            continue
        inz = b[2] < p.z + RAD - 0.05 and b[5] > p.z - RAD + 0.05
        inx = b[0] < p.x + RAD - 0.05 and b[3] > p.x - RAD + 0.05
        if inz and b[0] >= p.x + RAD - 0.02 and b[0] < p.x + RAD + reach:
            out.append((-1.0, 0.0, b))
        elif inz and b[3] <= p.x - RAD + 0.02 and b[3] > p.x - RAD - reach:
            out.append((1.0, 0.0, b))
        elif inx and b[2] >= p.z + RAD - 0.02 and b[2] < p.z + RAD + reach:
            out.append((0.0, -1.0, b))
        elif inx and b[5] <= p.z - RAD + 0.02 and b[5] > p.z - RAD - reach:
            out.append((0.0, 1.0, b))
    for c in CYLS:   # round walls: the normal points from the column's middle to you
        if c[3] >= y1 or c[4] <= y0:
            continue
        dx, dz = p.x - c[0], p.z - c[1]
        d = math.sqrt(dx * dx + dz * dz)
        if c[2] + RAD - 0.05 <= d <= c[2] + RAD + reach:
            out.append((dx / d, dz / d, c))
    return out


def find_ledge(cand, fx, fz, reach):
    """A box face right in front of you whose top you could get onto. Returns (top, x, z) or None.
    Looks ahead from the middle of your body, then from either side of it, so a corner you're half
    against still counts."""
    rx, rz = -fz, fx
    for d in (RAD + 0.25, RAD + 0.5):
        for off in (0.0, -0.24, 0.24):
            qx, qz = p.x + fx * d + rx * off, p.z + fz * d + rz * off
            top = None
            for b in cand:
                if b[0] < qx < b[3] and b[2] < qz < b[5] and b[1] < p.y + p.h and b[4] > p.y + STEP:
                    if top is None or b[4] > top:
                        top = b[4]
            for c in CYLS:
                ex, ez = qx - c[0], qz - c[1]
                if ex * ex + ez * ez < c[2] * c[2] and c[3] < p.y + p.h and c[4] > p.y + STEP:
                    if top is None or c[4] > top:
                        top = c[4]
            if top is None:
                continue
            if top - p.y > reach:
                return None
            lx, lz = qx + fx * 0.3, qz + fz * 0.3
            if hits(cand, lx, top + 0.01, lz, LOW):
                return None   # no room up there
            return (top, lx, lz)
    return None


def headroom(cand, h):
    return hits(cand, p.x, p.y, p.z, h) is None


def begin_move(kind, tx, ty, tz, dur, vx, vz):
    p.state = kind
    p.move_t = 0.0
    p.move_dur = dur
    p.move_a = (p.x, p.y, p.z)
    p.move_b = (tx, ty, tz)
    p.move_v = (vx, vz)


def land(vy):
    if vy < -4:
        p.dip_v -= min(-vy * 0.05, 0.9)
        sfx("land", clamp(-vy / 14, 0.3, 1.0))
    p.wall_lock = None
    p.kicked = False


def update_player(dt):
    p.yaw_rad = math.radians(p.yaw)
    fx, fz = math.sin(p.yaw_rad), -math.cos(p.yaw_rad)   # facing, flat
    rx, rz = -fz, fx                                     # right
    mf = (1 if held("w") else 0) - (1 if held("s") else 0)
    ms = (1 if held("d") else 0) - (1 if held("a") else 0)
    wx, wz = fx * mf + rx * ms, fz * mf + rz * ms
    wl = math.sqrt(wx * wx + wz * wz)
    if wl > 0:
        wx, wz = wx / wl, wz / wl
    crouch = held("crouch")
    crouch_hit = crouch and not p.crouch_was
    p.crouch_was = crouch
    if pressed("space"):
        p.jump_buf = 0.14
    p.jump_buf -= dt
    p.slide_cool -= dt
    p.wall_cool -= dt
    p.ledge_cool -= dt
    hs = math.sqrt(p.vx * p.vx + p.vz * p.vz)
    cand = near(p.x, p.z, 4.0)
    global running
    if not running and (wl > 0 or p.jump_buf > 0):
        running = True

    # ---- scripted moves: vault and climb ----
    if p.state in ("vault", "climb"):
        p.move_t += dt
        k = clamp(p.move_t / p.move_dur, 0, 1)
        a, b = p.move_a, p.move_b
        if p.state == "vault":
            ky = math.sin(k * math.pi * 0.5)
            kx = k * k
            p.y = a[1] + (b[1] - a[1]) * ky + math.sin(k * math.pi) * 0.12
        else:   # climb: up first, then over
            ky = clamp(k / 0.65, 0, 1)
            ky = ky * ky * (3 - 2 * ky)
            kx = clamp((k - 0.45) / 0.55, 0, 1)
            p.y = a[1] + (b[1] - a[1]) * ky
        p.x = a[0] + (b[0] - a[0]) * kx
        p.z = a[2] + (b[2] - a[2]) * kx
        if k >= 1:
            p.y = b[1]
            p.vx, p.vz = p.move_v
            p.vy = 0.0
            p.state = "air"
            p.ledge_cool = 0.2
            p.h = HEIGHT if headroom(cand, HEIGHT) else LOW
        return

    # ---- wall run ----
    if p.state == "wall":
        p.wall_t += dt
        still = wall_still(cand)
        nx, nz = p.wall_n
        if p.jump_buf > 0:   # kick off
            p.jump_buf = 0
            tx, tz = p.wall_dir
            sp = max(p.wall_spd, 8.0)
            p.vx = tx * sp + nx * 7.0
            p.vz = tz * sp + nz * 7.0
            p.vy = 7.8
            p.state = "air"
            p.wall_cool = 0.25
            p.ground_t = 1.0
            sfx("kick")
            p.dip_v -= 0.2
        elif not still or p.wall_t > WALL_TIME or mf < 0 or crouch:
            p.state = "air"
            p.wall_cool = 0.3
            p.vx += nx * 1.5
            p.vz += nz * 1.5
        else:
            p.wall_spd = max(8.5, p.wall_spd - 0.4 * dt)
            p.vx, p.vz = p.wall_dir[0] * p.wall_spd, p.wall_dir[1] * p.wall_spd
            p.vy -= G * (0.2 if p.wall_t < 0.9 else 0.45) * dt
            hx, hy, hz = move_body(p.vx * dt - nx * 0.02, p.vy * dt, p.vz * dt - nz * 0.02, cand)
            hold_curve()
            if hy and p.vy <= 0:
                p.state = "ground"
                land(p.vy)
                p.vy = 0
            elif hy:
                p.vy = 0
            if (hx and abs(nx) < 0.5) or (hz and abs(nz) < 0.5):   # ran into something ahead
                p.state = "air"
            p.step_d += p.wall_spd * dt
            if p.step_d > 1.7:
                p.step_d = 0
                sfx("wallstep", 0.8)
            return

    on_ground = p.state in ("ground", "slide")

    # ---- slide / crouch ----
    if on_ground:
        if p.state == "slide":
            if hs < 3.5 or not crouch:
                if headroom(cand, HEIGHT):
                    p.state = "ground"
                    p.h = HEIGHT
        elif crouch_hit and hs > 6.0:
            p.state = "slide"
            p.h = LOW
            if p.slide_cool <= 0:
                boost = min(hs + 3.0, 15.0) / max(hs, 0.01)
                p.vx *= boost
                p.vz *= boost
                p.slide_cool = 1.0
            sfx("slide", 0.8)
        if p.state == "ground":
            p.h = LOW if (crouch or not headroom(cand, HEIGHT)) else HEIGHT

    # ---- horizontal control ----
    hs = math.sqrt(p.vx * p.vx + p.vz * p.vz)
    if p.state == "slide" and p.on_ramp:   # sliding downhill speeds you up (uphill slows you)
        ddx, ddz = RAMP_DOWN[p.on_ramp[6]]
        s = ramp_slope(p.on_ramp)
        a = G * s / (1 + s * s)
        p.vx += ddx * a * dt
        p.vz += ddz * a * dt
        hs = math.sqrt(p.vx * p.vx + p.vz * p.vz)
        if hs > SLIDE_MAX:
            p.vx, p.vz = p.vx / hs * SLIDE_MAX, p.vz / hs * SLIDE_MAX
            hs = SLIDE_MAX
        hs += 2.2 * dt   # no friction on a slope
    if p.state == "slide":
        sp = max(0.0, hs - 2.2 * dt)
        if hs > 0.01 and wl > 0:   # lean the slide a little
            ang = math.atan2(p.vx, -p.vz)
            want = math.atan2(wx, -wz)
            dif = (want - ang + math.pi) % (2 * math.pi) - math.pi
            ang += clamp(dif, -1.3 * dt, 1.3 * dt)
            p.vx, p.vz = math.sin(ang) * sp, -math.cos(ang) * sp
        elif hs > 0.01:
            p.vx, p.vz = p.vx / hs * sp, p.vz / hs * sp
    elif p.state == "ground":
        top = 3.5 if p.h == LOW else RUN
        if wl > 0:
            target = max(top, hs - 6.0 * dt) if hs > top else top
            tx, tz = wx * target, wz * target
            dx, dz = tx - p.vx, tz - p.vz
            dl = math.sqrt(dx * dx + dz * dz)
            st = ACC * dt
            if dl > st:
                dx, dz = dx / dl * st, dz / dl * st
            p.vx += dx
            p.vz += dz
        else:
            sp = max(0.0, hs - STOP * dt)
            if hs > 0.01:
                p.vx, p.vz = p.vx / hs * sp, p.vz / hs * sp
    else:   # air
        if wl > 0:
            nvx, nvz = p.vx + wx * AIR * dt, p.vz + wz * AIR * dt
            nl = math.sqrt(nvx * nvx + nvz * nvz)
            cap = max(hs, 6.0)
            if nl > cap:
                nvx, nvz = nvx / nl * cap, nvz / nl * cap
            p.vx, p.vz = nvx, nvz

    # ---- jumping ----
    if on_ground:
        p.ground_t = 0.0
        p.jumped = False
    else:
        p.ground_t += dt
    if p.jump_buf > 0 and p.ground_t < 0.12 and not p.jumped:
        if p.h == HEIGHT or headroom(cand, HEIGHT):
            p.vy = JUMP + ramp_lift(p.on_ramp) * 0.6   # jumping off a slope as you run up it goes higher
            p.jump_buf = 0
            p.jumped = True
            p.state = "air"
            p.h = HEIGHT
            sfx("jump", 0.7)

    # ---- climbing and vaulting ----
    hs = math.sqrt(p.vx * p.vx + p.vz * p.vz)
    if mf > 0 and p.ledge_cool <= 0 and p.state in ("ground", "air", "slide"):
        air = p.state == "air"
        lg = find_ledge(cand, fx, fz, REACH if air else VAULT_MAX)
        if lg:
            top, lx, lz = lg
            dh = top - p.y
            if dh <= VAULT_MAX and (hs > 2.5 or not air):
                sp = max(hs, RUN * 0.9)
                begin_move("vault", lx, top + 0.001, lz, 0.2 + dh * 0.08, fx * sp, fz * sp)
                p.h = LOW
                sfx("vault", 0.8)
                p.dip_v -= 0.15
                return
            if air:
                begin_move("climb", lx, top + 0.001, lz, 0.42, fx * 4.0, fz * 4.0)
                p.h = LOW
                sfx("climb")
                p.dip_v -= 0.3
                return

    # ---- gravity and moving ----
    p.last_ramp = p.on_ramp
    p.on_ramp = None
    p.vy -= G * dt
    if p.vy < -40:
        p.vy = -40
    vy0 = p.vy
    hx, hy, hz = move_body(p.vx * dt, p.vy * dt, p.vz * dt, cand)
    if hx:
        p.vx = 0.0
    if hz:
        p.vz = 0.0
    if hy:
        if p.vy <= 0:
            if p.state == "air":
                p.state = "slide" if (crouch and hs > 6.0) else "ground"
                if p.state == "slide":
                    p.h = LOW
                land(vy0)
        p.vy = 0.0
    elif p.state in ("ground", "slide"):
        # walked off an edge: stick to a floor just below (stepping down), else fall
        b = hits(cand, p.x, p.y - STEP, p.z, STEP)
        ct = cyl_top_under(p.x, p.z, p.y, STEP) if CYLS else None
        if ct and not (b and b[4] > ct[4]):
            b = (0, 0, 0, 0, ct[4], 0)
        r, h = ramp_at(p.x, p.z) if RAMPS else (None, 0)
        if r and p.y - STEP - 0.15 <= h <= p.y + 0.01 and not p.jumped and not (b and b[4] > h):
            p.y = h          # running down a slope: stay on it
            p.vy = 0.0
            p.on_ramp = r
        elif b and not p.jumped:
            p.y = b[4]
            p.vy = 0.0
        else:
            p.state = "air"
            if not p.jumped:
                p.vy = max(p.vy, ramp_lift(p.last_ramp))   # ran off the top of a ramp: it throws you

    # ---- start a wall run, or kick up a wall ----
    if p.state == "air" and p.wall_cool <= 0 and mf > 0:
        hs = math.sqrt(p.vx * p.vx + p.vz * p.vz)
        for nx, nz, b in side_walls(cand):
            if b is p.wall_lock:
                continue
            if hs > 0.1:
                d = (p.vx * nx + p.vz * nz) / hs
                facing_in = fx * nx + fz * nz
                if hs > 5.0 and abs(d) < 0.8 and p.vy > -9 and facing_in > -0.85:
                    tx, tz = p.vx - nx * d * hs, p.vz - nz * d * hs
                    tl = math.sqrt(tx * tx + tz * tz)
                    if tl > 0.1:
                        p.state = "wall"
                        p.wall_n = (nx, nz)
                        p.wall_dir = (tx / tl, tz / tl)
                        p.wall_spd = max(hs, 9.5)
                        p.wall_t = 0.0
                        p.wall_lock = b
                        p.vy = clamp(p.vy, 2.4, 4.5)
                        p.h = HEIGHT
                        sfx("wallstep")
                        return
            if fx * nx + fz * nz < -0.75 and not p.kicked and p.vy < 5:   # straight at it: kick up
                p.kicked = True
                p.vy = 7.2
                sfx("kick", 0.7)
                return

    # ---- footsteps ----
    if p.state == "ground" and hs > 1:
        p.step_d += hs * dt
        if p.step_d > 2.4:
            p.step_d = 0
            sfx("step", clamp(hs / RUN, 0.3, 1))


def update_play(dt):
    global mode, clock, fade, fade_to, newbest, opened, msg_t
    if TEST:
        run_auto()
    elif mouse_locked():
        p.yaw = (p.yaw + mouse_dx() * SENS) % 360
        p.pitch = clamp(p.pitch - mouse_dy() * SENS, -85, 85)
    elif mouse_btnp(0):
        mouse_lock()
    if key("escape") and not TEST:
        mode = "title"
        mouse_lock(False)
        return
    if keyp("r"):
        spawn()
        fade = 0.6
        return

    if p.state == "dead":
        p.move_t += dt
        if p.move_t > 0.7:
            spawn()
            fade = 0.8
        return

    st0 = p.state
    update_player(dt)
    if TEST and p.state != st0:
        print("  [" + str(st0) + " -> " + str(p.state) + "] t=" + r2(auto_t) + " pos=(" + r2(p.x) + " " + r2(p.y) + " " + r2(p.z) + ") speed=" + r2(math.sqrt(p.vx * p.vx + p.vz * p.vz)))
    if running:
        clock += dt

    if p.y < p.kill:
        p.state = "dead"
        p.move_t = 0.0
        sfx("die")
        if TEST:
            print("DIED at t=" + r2(auto_t) + " pos=(" + r2(p.x) + " " + r2(p.y) + " " + r2(p.z) + ")")
        return

    fx, fy, fz = p.fin
    # the finish is a line across the course through the beacon
    across, along = (p.z - fz, p.x - fx) if p.fin_side else (p.x - fx, p.z - fz)
    if abs(across) < 8 and abs(along) < 1.0 and fy - 0.5 < p.y < fy + 6:
        mode = "done"
        msg_t = 0.0
        key_ = str(course + 1)
        newbest = key_ not in best or clock < best[key_]
        if newbest:
            best[key_] = clock
        if course + 2 > opened:
            opened = min(len(COURSES), course + 2)
        save_game()
        sfx("finish")
        if TEST:
            print("FINISHED in " + fmt(clock))
        if COURSES[course].get("story") and course_thing("figure", course + 1):
            story_begin()


def update_cam(dt):
    hs = math.sqrt(p.vx * p.vx + p.vz * p.vz)
    # eye height glides when you crouch and stand
    target = EYE_LOW if p.h == LOW else EYE
    p.eye += (target - p.eye) * min(1.0, dt * 14)
    # landing dip: a spring
    p.dip_v += (-p.dip * 90 - p.dip_v * 12) * dt
    p.dip += p.dip_v * dt
    # roll: lean off the wall, a touch into slides and strafes
    rt = 0.0
    if p.state == "wall":
        rx, rz = math.cos(p.yaw_rad), math.sin(p.yaw_rad)
        side = -(rx * p.wall_n[0] + rz * p.wall_n[1])   # >0: wall on your right
        rt = -side * 11
    elif p.state == "slide":
        rt = 3.0
    p.roll += (rt - p.roll) * min(1.0, dt * 8)
    # bob
    if p.state == "ground" and hs > 1:
        p.bob += hs * dt * 1.3
    ft = 78 + clamp((hs - 8.5) * 2.2, 0, 24)
    if p.state == "slide":
        ft += 4
    p.fov += (ft - p.fov) * min(1.0, dt * 5)


def update_music(dt, intensity):
    hs = math.sqrt(p.vx * p.vx + p.vz * p.vz) if mode == "play" else 0
    targets = {0: 0.42, 1: 0.32, 2: 0, 3: 0, 4: 0.22, 5: 0.25, 6: 0, 7: 0}
    if mode == "play" and p.state != "dead":
        on = intensity
        targets[2] = 0.95 * on
        targets[3] = 0.75 * on
        targets[4] = 0.55 * on + 0.15
        targets[5] = 0.25 + 0.45 * on
        targets[1] = 0.32 - 0.12 * on
        fast = p.state == "wall" or hs > 11.5
        targets[6] = 0.55 if fast else 0.0
        targets[7] = clamp((hs - 6) / 10, 0, 1) * 0.45 + clamp(-p.vy / 30, 0, 1) * 0.5
    elif mode == "done":
        targets[4] = 0.3
        targets[5] = 0.3
    # the title screen always plays the main music; a course's own music starts when you start it
    night = mode != "title" and COURSES[course].get("music") == "night"
    if night:   # the night course has its own music: wind and drones (layers 8-13)
        rush = targets[7]
        for i in range(8):
            targets[i] = 0
        play = mode == "play" and p.state != "dead"
        on = intensity if play else 0
        targets[8] = 0.6
        targets[9] = 0.35 + 0.4 * on
        targets[10] = 0.5
        targets[11] = 0.45
        targets[12] = 0.55 * on
        targets[13] = rush * 1.3
    else:
        for i in range(8, 14):
            targets[i] = 0
    day = mode != "title" and COURSES[course].get("music") == "day"
    for i in range(8):   # the morning course plays its own brighter set (layers 14-21), mixed the same way
        targets[14 + i] = targets[i] if day else 0
        if day:
            targets[i] = 0
    for i in targets:
        if abs(targets[i] - mixv[i]) > 0.01:
            mixv[i] = targets[i]
            music_vol(targets[i], i)


intensity = 0.0
ROWS = 4          # courses shown at once on the title screen
menu_scroll = 0.0


def _update():
    global sel, cam_t, fade, msg_t, mode, intensity
    dt = 1 / 60 if TEST else min(globals_dt(), 1 / 30)
    cam_t += dt
    fade = max(0.0, fade - dt * 2.2)
    if mode == "title":
        n = min(opened, len(COURSES))
        if btnp(2):
            sel = (sel - 1) % n
            sfx("blip")
        if btnp(3):
            sel = (sel + 1) % n
            sfx("blip")
        if btnp(4) or keyp("enter"):
            start(sel)
    elif mode == "play":
        update_play(dt)
        if mode == "play":
            update_cam(dt)
    elif mode == "story":
        story_update(dt)
    elif mode == "done":
        msg_t += dt
        # coast to a stop on the finish pad
        p.vx *= 0.9
        p.vz *= 0.9
        update_cam(dt)
        if msg_t > 0.8 and (btnp(4) or keyp("enter")):
            if course < len(COURSES) - 1:
                start(course + 1)
            else:
                mode = "title"
                mouse_lock(False)
        elif msg_t > 0.8 and keyp("r"):
            start(course)
        elif key("escape"):
            mode = "title"
            sel = min(course + 1, opened - 1)
            mouse_lock(False)
    moving = mode == "play" and running and p.state != "dead" and \
        (math.sqrt(p.vx * p.vx + p.vz * p.vz) > 2 or p.state in ("air", "wall", "vault", "climb"))
    intensity = approach(intensity, 1.0 if moving else 0.0, dt * (3.0 if moving else 0.6))
    update_music(dt, intensity)


def globals_dt():
    return dt()


# ---------------- drawing ----------------
def scene(c):
    map_draw()
    cls(c["sky"])
    sky(c["top"], c["sky"], c["glow"], c["sun"], c.get("sun_yaw", 18), c.get("sun_h", 4), c["sun_r"])
    fog(c["sky"], c["fog"][0], c["fog"][1])
    lx, ly, lz = c.get("light", (-0.3, -0.3, 0.9))   # default: low, from the sunset ahead
    light(lx, ly, lz, c["amb"])


def draw_ramps(cx, cz):
    for r in RAMPS:
        mx, mz = (r[0] + r[3]) * 0.5, (r[2] + r[5]) * 0.5
        if abs(mx - cx) > 250 or abs(mz - cz) > 250:
            continue
        dx, dy, dz = r[3] - r[0], r[4] - r[1], r[5] - r[2]
        sx, sz = (dx, dz) if r[6][0] == "z" else (dz, dx)
        shape("wedge", mx, (r[1] + r[4]) * 0.5, mz, sx, dy, sz, 0xbab6ae, 0, RAMP_RY[r[6]], 0, "slab")


def near_xz(x, z, cx, cz, r):
    return abs(x - cx) < r and abs(z - cz) < r


def draw_shapes(cx, cz):
    for c in CYLS:
        if near_xz(c[0], c[1], cx, cz, 260):
            shape("tube", c[0], (c[3] + c[4]) * 0.5, c[1], c[2] * 2, c[4] - c[3], c[2] * 2, c[5], 0, 0, 0, "raw")
    for q in PIPES:
        if near_xz((q[0] + q[3]) * 0.5, (q[2] + q[5]) * 0.5, cx, cz, 260):
            tube(q[0], q[1], q[2], q[3], q[4], q[5], q[6], q[7], q[8])
    for d in DECOS:
        if near_xz(d[1], d[3], cx, cz, 400):
            kind = {"ball": "orb", "cone": "cone", "pyr": "pyr"}.get(d[0], "box")
            shape(kind, d[1], d[2], d[3], d[4], d[5], d[6], d[7], 0, 0, 0, "raw")
    unlit(True)
    for l in LAMPS:
        if near_xz(l[0], l[2], cx, cz, 400):
            cube(l[0], l[1], l[2], l[3], l[4], l[5], l[6])
    unlit(False)


def draw_beacon(c, x, y, z, side=False):
    pulse = 0.5 + 0.5 * math.sin(t() * 4)
    acc = c["accent"]
    unlit(True)
    cube(x, y + 40, z, 0.5, 80, 0.5, acc)
    for i in range(4):
        k = (t() * 0.6 + i / 4) % 1
        s = 1.2 + k * 3.5
        cube(x, y + 0.05 + k * 6, z, s, 0.08, s, acc)
    cube(x, y + 0.035, z, 0.5 if side else 16, 0.03, 16 if side else 0.5, acc)   # the line
    cube(x, y + 0.04, z, 6.4, 0.04, 6.4, 0x101010)
    cube(x, y + 0.06, z, 5.6 + pulse * 0.4, 0.04, 5.6 + pulse * 0.4, acc)
    unlit(False)


def draw_view(c):
    hs = math.sqrt(p.vx * p.vx + p.vz * p.vz)
    yr = math.radians(p.yaw)
    pr = math.radians(p.pitch)
    bob = math.sin(p.bob * 2) * 0.035 * clamp(hs / RUN, 0, 1) if p.state == "ground" else 0
    ex, ey, ez = p.x, p.y + p.eye + p.dip + bob, p.z
    dx = math.sin(yr) * math.cos(pr)
    dy = math.sin(pr)
    dz = -math.cos(yr) * math.cos(pr)
    cam(ex, ey, ez, ex + dx, ey + dy, ez + dz, p.fov, p.roll)


def draw_speedlines():
    hs = math.sqrt(p.vx * p.vx + p.vz * p.vz)
    k = clamp((hs - 10.5) / 5, 0, 1)
    if p.state == "wall":
        k = max(k, 0.4)
    if p.vy < -12:
        k = max(k, clamp((-p.vy - 12) / 10, 0, 1))
    if k <= 0:
        return
    for i in range(len(lines)):
        a, ph = lines[i]
        ph = (ph + 0.08 + rnd(0.05)) % 1
        lines[i] = (a, ph)
        r0 = 120 + ph * 90
        r1 = r0 + 18 + 30 * k
        ca, sa = math.cos(a), math.sin(a)
        line(160 + ca * r0, 120 + sa * r0 * 0.8, 160 + ca * r1, 120 + sa * r1 * 0.8, 0x50ffffff if k < 0.6 else 0x90ffffff)


def hint_text():
    best_d = 81.0
    found = None
    for th in THINGS:
        if th.type != "hint":
            continue
        d = (th.x - p.x) ** 2 + (th.z - p.z) ** 2
        if d < best_d and abs(th.y - p.y) < 4:
            best_d = d
            found = th.name
    return HINTS.get(found) if found else None


def draw_hud(c):
    acc = c["accent"]
    # clock, top left, chunky
    s = fmt(clock)
    rect(6, 6, big_w(s, 3) + 8, 23, 0xc0000000)
    big(s, 10, 10, 3, 0xffffff if running else 0x909090)
    rect(6, 29, big_w(s, 3) + 8, 2, acc)
    bk = str(course + 1)
    if bk in best:
        text("BEST " + fmt(best[bk]), 10, 33, 0xc0c0c0, True)
    # speed bar, bottom
    hs = math.sqrt(p.vx * p.vx + p.vz * p.vz)
    w = int(clamp(hs / 16, 0, 1) * 120)
    rect(100, 228, 120, 3, 0x60000000)
    rect(100, 228, w, 3, acc if hs > RUN + 0.5 else 0xffffff)
    # hint
    h = hint_text()
    if h and mode == "play":
        y = 182
        for ln in h:
            wpx = len(ln) * 7
            rect(160 - wpx // 2 - 5, y - 2, wpx + 10, 15, 0xb0000000)
            text(ln, 160 - wpx // 2, y, 0xffffff)
            y += 16
    # crosshair: a dot
    rect(159, 119, 2, 2, 0x90ffffff)
    if not mouse_locked() and not TEST:
        text("CLICK TO LOOK", 160 - 45, 140, 0xffffff)


def draw_title():
    c = COURSES[sel]
    s = course_thing("start", sel + 1)
    scene(c)
    a = cam_t * 0.07
    cx, cz = s.x + math.sin(a) * 26, s.z - 30 + math.cos(a) * 40
    cam(cx, 16 + math.sin(cam_t * 0.13) * 3, cz, s.x, 0, s.z - 40, 70, math.sin(cam_t * 0.2) * 3)
    draw_ramps(s.x, s.z)
    draw_shapes(s.x, s.z)
    fin = course_thing("finish", sel + 1)
    draw_beacon(c, fin.x, fin.y, fin.z, abs(math.sin(math.radians(fin.yaw))) > 0.7)
    rect(0, 0, 320, 240, 0x30000000)
    big("BIG", 16, 20, 12, 0xffffff)
    big("RUN", 16, 86, 12, c["accent"])
    rect(16, 150, 160, 3, 0xffffff)
    # the list shows ROWS courses at a time and glides to keep the selected one in view
    global menu_scroll
    target = clamp(sel - 1, 0, max(0, len(COURSES) - ROWS))
    menu_scroll += (target - menu_scroll) * min(1.0, dt() * 12)
    if abs(target - menu_scroll) < 0.01:
        menu_scroll = target
    for i in range(len(COURSES)):
        k = i - menu_scroll
        if k < -0.5 or k > ROWS - 0.5:
            continue
        y = int(158 + k * 16)
        cc = COURSES[i]
        if i < opened:
            col = 0xffffff if i == sel else 0x909090
            name = cc["name"]
        else:
            col = 0x505050
            name = "- - -"
        if i == sel:
            rect(14, y - 3, 168, 15, 0xd0000000)
            rect(14, y - 3, 3, 15, c["accent"])
        big(str(i + 1) + " " + name, 22, y, 2, col)
        b = best.get(str(i + 1))
        if b is not None and i < opened:
            text(fmt(b), 132, y - 1, col)
    if menu_scroll > 0.05:                          # more above
        tri(188, 162, 194, 162, 191, 157, 0xc0c0c0)
    if menu_scroll < len(COURSES) - ROWS - 0.05:    # more below
        tri(188, 213, 194, 213, 191, 218, 0xc0c0c0)
    text("UP/DOWN  SPACE GO", 16, 222, 0xc0c0c0, True)
    text("ESC MENU  R RESTART  CTRL+Q QUIT", 16, 230, 0x909090, True)


def draw_done(c):
    k = clamp(msg_t / 0.4, 0, 1)
    rect(0, 70, int(320 * k), 100, 0xd0000000)
    rect(0, 70, int(320 * k), 3, c["accent"])
    rect(0, 167, int(320 * k), 3, c["accent"])
    if k < 1:
        return
    big(c["name"], 20, 82, 4, 0xffffff)
    s = fmt(clock)
    big(s, 20, 112, 6, c["accent"] if newbest else 0xffffff)
    if newbest:
        big("BEST", 20 + big_w(s, 6) + 14, 118, 3, c["accent"])
    else:
        text("BEST " + fmt(best[str(course + 1)]), 20 + big_w(s, 6) + 14, 118, 0xc0c0c0)
    nxt = "SPACE NEXT" if course < len(COURSES) - 1 else "SPACE MENU"
    text(nxt + "   R AGAIN   ESC MENU", 20, 152, 0xc0c0c0, True)


def _draw():
    if mode == "title":
        draw_title()
        return
    c = COURSES[course]
    scene(c)
    if mode == "story":
        draw_story(c)
        return
    draw_view(c)
    draw_ramps(p.x, p.z)
    draw_shapes(p.x, p.z)
    draw_beacon(c, p.fin[0], p.fin[1], p.fin[2], p.fin_side)
    draw_speedlines()
    draw_hud(c)
    if mode == "done":
        draw_done(c)
    if p.state == "dead":
        a = int(clamp(p.move_t / 0.6, 0, 1) * 255)
        rect(0, 0, 320, 240, (a << 24) | 0x000000)
    if fade > 0:
        rect(0, 0, 320, 240, (int(clamp(fade, 0, 1) * 255) << 24) | 0x000000)


# ---------------- the figure (end of NOCTURNE) ----------------
# Three shots, SPACE to go on: looking up at it from the finish; panning over the dark city behind
# it; close on it with the moon at its back. Then back to your run and your time.
STORY = ["WHAT ARE YOU LOOKING FOR?", "YOU'LL NEVER FIND IT HERE", "YOU'LL HAVE TO KEEP GOING",
         "...", "I'LL BE SEEING YOU"]
story = {"stage": 0, "t": 0.0, "pos": (0, 0, 0), "look": (0, 0, 0)}


def figure_head():
    f = course_thing("figure", course + 1)
    return f.x, f.y + 1.75, f.z


def eye_pos():
    return p.x, p.y + p.eye, p.z


def story_begin():
    global mode
    mode = "story"
    yr, pr = math.radians(p.yaw), math.radians(p.pitch)
    ex, ey, ez = eye_pos()
    story["stage"] = 0
    story["t"] = 0.0
    story["pos"] = (ex, ey, ez)
    story["look"] = (ex + math.sin(yr) * math.cos(pr) * 10, ey + math.sin(pr) * 10,
                     ez - math.cos(yr) * math.cos(pr) * 10)
    mouse_lock(False)


def story_shot(stage, st):
    """Where the camera wants to be (position, target) in this shot, `st` seconds in."""
    hx, hy, hz = figure_head()
    if stage == 0:   # from where you stopped, look up at it
        return eye_pos(), (hx, hy - 0.3, hz)
    if stage == 1:   # over its shoulder, the camera sweeps across the city you came through
        k = clamp(st / 9.0, 0, 1)
        k = k * k * (3 - 2 * k)
        pos = (hx - 1.6, hy + 1.6, hz - 3.2)
        look = (hx - 25 + 85 * k, hy - 16, hz + 95 - 15 * k)
        return pos, look
    if stage >= 3:   # right in on its eyes, creeping closer
        fx, fz = face_dir()
        d = 1.15 - 0.25 * clamp(st / 4.0, 0, 1) - (0.25 if stage == 4 else 0)
        return (hx + fx * d, hy - 0.04, hz + fz * d), (hx, hy - 0.02, hz)
    # close, from below, with the moon behind its head
    return (hx + 1.8, hy - 1.6, hz + 2.15), (hx, hy + 0.05, hz)


def face_dir():
    """Which way the figure faces: toward the finish."""
    f = course_thing("figure", course + 1)
    fin = course_thing("finish", course + 1)
    dx, dz = fin.x - f.x, fin.z - f.z
    d = math.sqrt(dx * dx + dz * dz)
    return dx / d, dz / d


def story_fov():
    st = story["t"]
    if story["stage"] == 0:   # slowly closes in on it
        k = clamp(st / 3.5, 0, 1)
        return 64 - 34 * k * k * (3 - 2 * k)
    if story["stage"] >= 3:
        return 40
    return 64 if story["stage"] == 1 else 52


def story_update(dt):
    global mode, msg_t, fade
    p.vx *= 0.85
    p.vz *= 0.85
    story["t"] += dt
    st = story["t"]
    stage = story["stage"]
    pos, look = story_shot(stage, st)
    k = 1.0 if stage else min(1.0, dt * 1.6)   # the first shot turns up slowly; the others cut
    if stage == 0:
        story["pos"] = lerp3(story["pos"], pos, k)
        story["look"] = lerp3(story["look"], look, k)
    else:
        story["pos"], story["look"] = pos, look
    shown = int(st * 26) >= len(STORY[stage])
    go = btnp(4) or keyp("enter") or (TEST and st > 3.0)
    if go and st > 0.6:
        if not shown:
            story["t"] = len(STORY[stage]) / 26.0 + 0.6   # finish the line first
        elif stage < len(STORY) - 1:
            story["stage"] = stage + 1
            story["t"] = 0.0
            fade = 0.7
            sfx("blip", 0.5)
        else:
            mode = "done"   # back to you, and your time
            msg_t = 0.0
            fade = 0.7
    if key("escape"):
        mode = "done"
        msg_t = 0.0


def lerp3(a, b, k):
    return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k)


def draw_figure():
    f = course_thing("figure", course + 1)
    x, y, z = f.x, f.y, f.z
    ink = 0x050507
    sway = math.sin(t() * 1.3) * 3
    unlit(True)
    shape("cone", x, y + 0.75, z, 0.95, 1.5, 0.95, ink, sway * 0.5, 0, sway, "raw")   # long coat
    shape("box", x, y + 1.35, z, 0.5, 0.42, 0.5, ink, 0, 0, 0, "raw")                  # shoulders
    shape("orb", x, y + 1.72, z, 0.34, 0.4, 0.34, ink, 0, 0, 0, "raw")                 # head
    shape("cone", x, y + 1.86, z, 0.48, 0.62, 0.48, ink, 0, 0, 0, "raw")               # hood
    # two faint points where its eyes would be, toward the finish
    dx, dz = face_dir()
    if (t() % 5.0) > 0.12:   # it blinks
        for s in (-1, 1):
            cube(x + dx * 0.17 - dz * 0.065 * s, y + 1.73, z + dz * 0.17 + dx * 0.065 * s,
                 0.035, 0.025, 0.035, 0x9ff8ff)
    unlit(False)


def draw_story(c):
    (px, py, pz), (lx, ly, lz) = story["pos"], story["look"]
    cam(px, py, pz, lx, ly, lz, story_fov(), 0)
    draw_ramps(px, pz)
    draw_shapes(px, pz)
    draw_figure()
    # letterbox
    rect(0, 0, 320, 26, 0xff000000)
    rect(0, 214, 320, 26, 0xff000000)
    s = STORY[story["stage"]]
    n = min(len(s), int(story["t"] * 26))
    w = big_w(s, 2)
    big(s[:n], 160 - w // 2, 190, 2, 0xe8eef8)
    if n >= len(s) and story["t"] % 1.0 < 0.6:
        text("SPACE", 160 - 12, 224, 0x707880, True)
    if fade > 0:
        rect(0, 0, 320, 240, (int(clamp(fade, 0, 1) * 255) << 24) | 0x000000)


def _quit():
    if best:
        save_game()
