# LOON GAME
# Steer a loon's head with the mouse; the neck and body flop along behind it.
# Dive for food, number go up. Each day runs sunrise to night; then spend your points in the upgrade tree.
import math
from pyx_ui import ui_title, ui_text, ui_ctext

TEST = None  # e.g. ("auto",), ("points", 5000), ("tree", 5000), ("day", 0.8), ("call", 3), ("dive", lv), ("eco", lv, steps)

W = 320
H = 240
WATER = 60  # the waterline: sky above, lake below


class Obj:
    pass


g = Obj()
g.oy = 0.0

# The lake can be taller than the screen: everything is drawn in lake coordinates and these
# shift it up by g.oy (the camera's scroll while drawing the world, 0 for the HUD).
_rect = rect
_circ = circ
_line = line
_tri = tri
_text = text
_crisp_text = crisp_text


def rect(x, y, w, h, color=0xffffff):
    _rect(x, y - g.oy, w, h, color)


def circ(x, y, r, color=0xffffff):
    _circ(x, y - g.oy, r, color)


def line(x1, y1, x2, y2, color=0xffffff, thick=1):
    _line(x1, y1 - g.oy, x2, y2 - g.oy, color, thick)


def tri(x1, y1, x2, y2, x3, y3, color=0xffffff):
    _tri(x1, y1 - g.oy, x2, y2 - g.oy, x3, y3 - g.oy, color)


def text(s, x=0, y=0, color=0xffffff, small=False):
    _text(s, x, int(y - g.oy), color, small)


def crisp_text(s, x=0, y=0, color=0xffffff, size=8, center=False):
    _crisp_text(s, x, y - g.oy, color, size, center)


def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def lerp(a, b, t):
    return a + (b - a) * t


def hypot(a, b):
    return math.sqrt(a * a + b * b)


def lerp_col(c1, c2, t):
    t = clamp(t, 0.0, 1.0)
    r = int(((c1 >> 16) & 255) + (((c2 >> 16) & 255) - ((c1 >> 16) & 255)) * t)
    gg = int(((c1 >> 8) & 255) + (((c2 >> 8) & 255) - ((c1 >> 8) & 255)) * t)
    b = int((c1 & 255) + ((c2 & 255) - (c1 & 255)) * t)
    return (r << 16) | (gg << 8) | b


def fade(a, rgb):
    # a colour with alpha a (0..255). The engine reads alpha 0 as "solid", so it never goes below 1.
    return (max(1, min(255, int(a))) << 24) | (rgb & 0xffffff)


def fmt(n):
    n = int(n)
    if n < 100000:
        s = str(n)
        out = ""
        while len(s) > 3:
            out = "," + s[-3:] + out
            s = s[:-3]
        return s + out
    for div, suf in ((1e15, "Q"), (1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if n >= div:
            v = n / div
            if v >= 100:
                return str(int(v)) + suf
            return str(int(v * 10) / 10) + suf
    return str(n)


# ---------------------------------------------------------------- the lake

BED_STEP = 8
BED = []
REEDS = []
ROCKS = []
LILIES = []
CATTAILS = []
PINES = []
MIDPINES = []   # a taller forest behind the shore pines (rises into view when the camera looks up)
HILLS = []
COTTAGES = ((64, 1), (236, -1))  # x, which way the roof faces
# campfires that get built and lit as night falls: x, on the shore or by the cottages ("mid"), when (day fraction)
FIRES = ((112, "shore", 0.70), (84, "mid", 0.725), (198, "shore", 0.75))
CLOUDS = []
WEEDS = []
SHALLOW = 232  # bed deeper than this is "the deep"
LAKE = Obj()
LAKE.name = "TWELVE MILE LAKE"  # the lake you're on (set by the lake picker)

# The lakes you can pick on the title screen. Each map is a chart of the real lake from OpenStreetMap,
# made by tools/loongame/build_map.py (160 x 150, drawn 1:1). labels and you are in map pixels;
# km is how many km one map pixel covers. A label off the map's edge points the way to that town.
# A locked lake shows its map but can't be played yet.
LAKES = [
    {"name": "TWELVE MILE LAKE",
     "blurb": ("NEAR KAWARTHA DAIRY.",),
     "map": "map_twelvemile", "km": 0.032,
     "labels": (("MINDEN", 29, 406),),
     "you": (75, 82)},
    {"name": "LAKE MUSKOKA", "locked": True,
     "blurb": ("CLEAR AND COLD.", "HOME TO JUSTIN BIEBER."),
     "map": "map_muskoka", "km": 0.149,
     "labels": (("BALA", 17, 69), ("TORRANCE", 42, 86), ("GRAVENHURST", 146, 144)),
     "you": (129, 100)},
]
LOCKED_LAKES = 1  # "???" rows under the real lakes, for the ones still to come
LAKE.h = H        # how tall the whole lake world is (the view scrolls when it's taller than the screen)
LAKE.floor = 214  # the deepest floor


def smooth(t):
    t = clamp(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def depth():
    return lv("drop") + lv("hole")


def build_lake():
    d = depth()
    BED.clear()
    for i in range(W // BED_STEP + 2):
        x = i * BED_STEP
        h = 208 + 9 * math.sin(x * 0.021 + 1.3) + 5 * math.sin(x * 0.057 + 0.4) + 2 * math.sin(x * 0.19)
        # shallower near both shores
        edge = min(x, W - x)
        if edge < 50:
            h -= (50 - edge) * 0.35
        if d >= 1:
            # the drop-off: the middle of the lake falls away into a basin
            h += (215 + 6 * math.sin(x * 0.09)) * smooth((x - 52) / 40) * smooth((W - 52 - x) / 40)
        if d >= 2:
            # the deep hole: a pit in the middle of the basin
            h += (200 + 5 * math.sin(x * 0.13 + 1)) * smooth((x - 102) / 24) * smooth((W - 102 - x) / 24)
        BED.append(h)
    LAKE.floor = max(BED)
    LAKE.h = H if d == 0 else int(LAKE.floor) + 26
    REEDS.clear()
    for i in range(16):
        x = 12 + i * 19 + 7 * math.sin(i * 2.7)
        if bed_y(x) < SHALLOW:
            REEDS.append((x, 28 + 26 * abs(math.sin(i * 1.9)), i * 0.9, 0x4fbf5a if i % 3 else 0x2f9a48))
    WEEDS.clear()
    for i in range(14):
        x = 60 + i * 15 + 5 * math.sin(i * 3.3)
        if bed_y(x) > SHALLOW + 40:
            WEEDS.append((x, 20 + 34 * abs(math.sin(i * 2.1)), i * 1.3, 0x245c4a if i % 2 else 0x1c4a44))
    ROCKS.clear()
    for i in range(9):
        x = 20 + i * 36 + 10 * math.sin(i * 3.1)
        if abs(bed_y(x + 5) - bed_y(x - 5)) > 8:
            continue  # not on the steep walls
        ROCKS.append((x, 4 + 3 * abs(math.sin(i * 1.3)), 0x7f8796 if i % 2 else 0x9aa0ad))
    if d >= 1:
        for i in range(7):
            x = 60 + i * 34 + 6 * math.sin(i * 2.2)
            if abs(bed_y(x + 5) - bed_y(x - 5)) > 8:
                continue
            ROCKS.append((x, 5 + 3 * abs(math.sin(i * 1.7)), 0x4c5464 if i % 2 else 0x5c6474))
    LILIES.clear()
    for x in (34, 51, 248, 271, 290):
        LILIES.append(x)
    CATTAILS.clear()
    for x in (4, 9, 15, 304, 310, 316):
        CATTAILS.append(x)
    PINES.clear()
    x = -6
    i = 0
    while x < W + 10:
        PINES.append((x, 10 + 9 * abs(math.sin(i * 1.7)) + 4 * math.sin(i * 0.5)))
        x += 7 + 4 * abs(math.sin(i * 2.3))
        i += 1
    MIDPINES.clear()
    x = -4
    i = 0
    while x < W + 10:
        MIDPINES.append((x, 9 + 9 * abs(math.sin(i * 2.1 + 0.7)) + 3 * math.sin(i * 0.9)))
        x += 5 + 3 * abs(math.sin(i * 1.3))
        if 52 < x < 80 or 224 < x < 252:
            x += 22  # clearings for the cottages
        i += 1
    HILLS.clear()
    for i in range(W // 16 + 2):
        x = i * 16
        HILLS.append(22 + 12 * math.sin(x * 0.017 + 0.6) + 7 * math.sin(x * 0.043 + 2.0) + 3 * math.sin(x * 0.11))
    CLOUDS.clear()
    for i in range(4):
        CLOUDS.append([i * 90 + 20, 10 + 9 * (i % 2), 0.4 + 0.3 * (i % 3)])


def bed_y(x):
    f = clamp(x, 0, W) / BED_STEP
    i = int(f)
    if i >= len(BED) - 1:
        return BED[-1]
    return lerp(BED[i], BED[i + 1], f - i)


# ---------------------------------------------------------------- the day

# A day runs sunrise -> day -> sunset -> night, as fractions of its length.
DAY_BASE = 60.0
SUNRISE = 0.17
SUNSET = 0.67
NIGHT = 0.84
# sky colours (top, just above the trees) and the tint laid over the lake, through the day
SKY_KEYS = ((0.0, 0x1c2350, 0xf08a6a), (SUNRISE, 0x4ab8ff, 0xc9f1ff), (SUNSET, 0x4ab8ff, 0xc9f1ff),
            (0.76, 0x4a3c86, 0xff8a40), (NIGHT, 0x0a1030, 0x1c2a58), (1.0, 0x060a22, 0x141e44))
TINT_KEYS = ((0.0, 0x2a1850, 0x50), (SUNRISE, 0x2a1850, 0), (SUNSET, 0xff6020, 0), (0.76, 0xff6020, 0x30),
             (NIGHT, 0x040a28, 0x78), (1.0, 0x040a28, 0x88))
STARS = []


def day_len():
    return DAY_BASE + 10 * lv("days")


def day_p():
    # how far through the day it is, 0..1 (the title shows a sunny afternoon, the tree screen night)
    if g.mode == "title":
        return 0.35
    if g.mode == "tree":
        return 1.0
    if g.mode == "dusk":
        return lerp(g.end_p, 1.0, smooth(g.fade))
    return clamp(g.day_t / day_len(), 0.0, 1.0)


def keyed(keys, p):
    # (index, t) of the two keys p is between
    for i in range(len(keys) - 1):
        if p < keys[i + 1][0]:
            return i, (p - keys[i][0]) / (keys[i + 1][0] - keys[i][0])
    return len(keys) - 2, 1.0


def sky_cols(p):
    i, t = keyed(SKY_KEYS, p)
    a = SKY_KEYS[i]
    b = SKY_KEYS[i + 1]
    return lerp_col(a[1], b[1], t), lerp_col(a[2], b[2], t)


def lake_tint(p):
    i, t = keyed(TINT_KEYS, p)
    a = TINT_KEYS[i]
    b = TINT_KEYS[i + 1]
    return lerp_col(a[1], b[1], t), int(lerp(a[2], b[2], t))


def darkness(p):
    # 0 in full daylight, 1 at night (dawn starts a bit dark)
    return max(clamp((p - SUNSET) / (NIGHT - SUNSET), 0, 1) ** 1.5, (1 - clamp(p / SUNRISE, 0, 1)) * 0.6)


def build_stars():
    STARS.clear()
    for i in range(90):
        STARS.append((rnd(W), 2 + rnd(190), rnd(6.28), 0.6 + rnd(0.4)))


def start_day():
    g.day += 1
    g.day_t = 0.0
    g.day_pts = 0.0
    g.mode = "play"
    g.helpers = []
    g.call_left = 0.0
    g.call_cd = 0.0
    g.loon.air = max_air()
    g.frenzy = 0.0
    # about half the days get a frenzy, somewhere in the daylight
    g.frenzy_at = day_len() * (0.22 + rnd(0.4)) if rnd() < 0.5 else -1.0
    g.frenzy_x = 40 + rnd(W - 80)
    g.sure_end = 0.0
    sfx("splash")
    save_game()


def end_day():
    g.end_p = day_p()
    g.mode = "dusk"
    g.fade = 0.0
    g.frenzy = 0.0
    g.sure_end = 0.0
    sfx("call")
    save_game()


# ---------------------------------------------------------------- upgrades

UPG = [
    # key, name, description, base cost, growth, max level, (old panel tab, unused)
    ("days", "LONGER DAYS", "+10 SEC OF DAYLIGHT", 40, 1.7, 12, 0),
    ("lungs", "BIG LUNGS", "+2 SEC OF AIR", 15, 1.55, 25, 0),
    ("flip", "FLIPPERS", "SWIM FASTER", 20, 1.6, 12, 0),
    ("beak", "LONG BEAK", "BIGGER BITE", 30, 1.7, 8, 0),
    ("tasty", "TASTY FOOD", "x1.15 POINTS FOR EVERYTHING", 60, 1.75, 25, 0),
    ("minnow", "MINNOW MUNCH", "EVERY 3RD MINNOW IS WORTH x2", 300, 1, 1, 0),
    ("call", "LOON CALL", "ONE MORE LOON ANSWERS", 100, 2.2, 8, 1),
    ("echo", "ECHO", "LOONS STAY 10 SEC LONGER", 150, 1.9, 10, 1),
    ("school", "LOON SCHOOL", "HELPERS SWIM FASTER, LONGER", 200, 1.8, 10, 1),
    ("baby", "BABY LOON", "A CHICK THAT ALWAYS FISHES", 800, 7.5, 3, 1),
    ("dive", "DIVE LESSONS", "BABIES DIVE DEEPER", 300, 1.8, 12, 1),
    ("blungs", "BABY LUNGS", "BABIES STAY UNDER LONGER", 250, 1.7, 12, 1),
    ("grow", "GROWING UP", "BABIES FASTER, EAT BIGGER FOOD", 500, 2.6, 6, 1),
    ("lake", "HEALTHY LAKE", "MORE FOOD IN THE LAKE", 25, 1.6, 15, 2),
    ("luck", "LUCKY WATERS", "MORE GOLDEN PERCH + PEARLS", 120, 1.8, 10, 2),
    ("drop", "THE DROP-OFF", "THE LAKE GOES DEEPER. NEW FISH", 5000, 1, 1, 2),
    ("hole", "THE DEEP HOLE", "EVEN DEEPER. DARK DOWN THERE", 250000, 1, 1, 2),
]


def lv(k):
    return g.lv.get(k, 0)


def upg_cost(u):
    return int(u[3] * (u[4] ** lv(u[0])))


# The upgrade tree: where each upgrade sits on the tree screen and what it hangs off.
# It grows from HEALTHY LAKE at the bottom, upward. An upgrade can be bought once any of its
# parents is owned ("root" is the start: always owned, not drawn).
TREE = {
    "lake": (160, 176, ("root",)),
    # left: the loon itself
    "lungs": (80, 142, ("lake",)),
    "flip": (30, 108, ("lungs",)),
    "beak": (100, 108, ("lungs",)),
    "days": (30, 74, ("flip",)),
    "tasty": (95, 74, ("beak",)),
    "minnow": (95, 40, ("tasty",)),
    # middle: the lake
    "luck": (160, 142, ("lake",)),
    "drop": (160, 108, ("luck",)),
    "hole": (160, 74, ("drop",)),
    # right: the family
    "call": (240, 142, ("lake",)),
    "echo": (215, 108, ("call",)),
    "school": (215, 74, ("echo",)),
    "baby": (280, 108, ("call",)),
    "dive": (270, 74, ("baby",)),
    "blungs": (290, 40, ("dive",)),
    "grow": (240, 40, ("dive",)),
}
UPG_BY = {}
for _u in UPG:
    UPG_BY[_u[0]] = _u


def owned(k):
    return k == "root" or lv(k) > 0


def upg_need(u):
    # why an upgrade can't be bought yet (None = it can)
    parents = TREE[u[0]][2]
    for k in parents:
        if owned(k):
            return None
    return "NEEDS " + UPG_BY[parents[0]][1]


def upg_locked(u):
    return upg_need(u) is not None


def max_air():
    return 6.0 + 2.0 * lv("lungs")


def swim_speed():
    return 110.0 * (1 + 0.12 * lv("flip"))


def bite():
    return 4.0 + lv("beak")


def food_max():
    return 10 + 3 * lv("lake") + 9 * depth()


def mult():
    return (1.15 ** lv("tasty")) * (2 if g.frenzy > 0 else 1)


def helper_speed():
    return 85.0 * (1 + 0.1 * lv("school"))


def helper_air():
    return 5.0 + 1.5 * lv("school")


def stay_time():
    return 25.0 + 10.0 * lv("echo")


def baby_air():
    return 3.0 + 1.5 * lv("blungs")


def baby_maxy():
    # how far down the babies are allowed to go
    return WATER + 28 + 45 * lv("dive")


def baby_speed():
    return 72.0 * (1 + 0.1 * lv("grow"))


DIET = (3, 7, 12, 30, 60, 120, 450)  # the biggest food value a baby will take, by GROWING UP level


def baby_diet():
    return DIET[min(lv("grow"), len(DIET) - 1)]


def baby_bite():
    return 2.5 + 0.6 * lv("grow")


def reach_y(air, speed):
    # the deepest an AI loon will go for food: a round trip on a bit over half its air
    return WATER + air * speed * 0.3


# ---------------------------------------------------------------- the loon

BLACK = 0x14171b
WHITE = 0xf3f3ee


def wrap_ang(a):
    while a > math.pi:
        a -= 6.283185
    while a < -math.pi:
        a += 6.283185
    return a


class Loon:
    # The head goes where you steer it. The body is one solid piece that hangs off the neck,
    # floats, and turns to follow; the neck is a bendy curve between them.
    def __init__(self, x, y, s, player, baby=False):
        self.s = s
        self.player = player
        self.baby = baby
        self.idx = 0
        if baby:
            # fluffy grey-brown chick: back, belly, head, head sheen, beak, eye
            self.cols = (0x6e5c4a, 0xb9ad9a, 0x5a4a3c, 0x8a7864, 0x3e3e44, 0x9a3a32)
        else:
            self.cols = (BLACK, WHITE, 0x111b16, 0x22523c, 0x56606c, 0xe8282c)
        self.half = 9.0 * s     # half the body's length
        self.bh = 6.2 * s       # half the body's height
        self.hr = 4.4 * s       # head radius
        self.px = [x]
        self.py = [y]
        self.cx = x - 16 * s
        self.cy = WATER + 1
        self.cvx = 0.0
        self.cvy = 0.0
        self.ang = 0.0
        self.hvx = 0.0
        self.hvy = 0.0
        self.air = 6.0
        self.limp = 0.0
        self.carry = None
        self.face = 1
        self.under = False
        self.kick = 0.0
        self.phase = rnd(6.28)
        self.dx = 1.0
        self.dy = 0.0
        self.tipx = x
        self.tipy = y
        self.rest = False
        self.goal = None
        # idle bits on the quiet screens: "wings" (rear up and flap) or "preen"
        self.idle = None
        self.idle_t = 0.0
        self.idle_len = 0.0
        self.idle_wait = 2.0 + rnd(4)
        self.wing = 0.0    # 0..1, how far into the wing flap pose
        self.preen = 0.0   # 0..1, how far into the preening pose
        self.splash_t = 0.0

    def set_face(self, f):
        self.face = f
        self.ang = 0.0 if f > 0 else math.pi
        self.cx = self.px[0] - f * 16 * self.s

    def update(self, tx, ty, control, speed, mair):
        dt = g.dt
        s = self.s
        if self.limp > 0:
            self.limp -= dt
            control = False
        hx = self.px[0]
        hy = self.py[0]
        if self.carry and self.carry["kind"] == "sturgeon":
            speed *= 0.6  # heavy
        if control:
            if ty < WATER + 6:
                ty = WATER - 6 * s
                speed *= 0.9
            dx = tx - hx
            dy = ty - hy
            d = hypot(dx, dy)
            dvx = 0.0
            dvy = 0.0
            if d > 0.5:
                sp = min(speed, d * 9)
                dvx = dx / d * sp
                dvy = dy / d * sp
            a = min(1.0, 14.0 * dt)
            self.hvx += (dvx - self.hvx) * a
            self.hvy += (dvy - self.hvy) * a
        else:
            self.hvx *= math.exp(-2 * dt)
            if hy > WATER - 4:
                self.hvy += (-55 - self.hvy) * min(1.0, 2 * dt)
            else:
                self.hvy += (0 - self.hvy) * min(1.0, 4 * dt)
        sp = hypot(self.hvx, self.hvy)
        hx += self.hvx * dt
        hy += self.hvy * dt
        hx = clamp(hx, 4, W - 4)
        top = WATER - 11 * s
        if hy < top:
            hy = top
            if self.hvy < 0:
                self.hvy = 0
        bot = bed_y(hx) - 3
        if hy > bot:
            hy = bot
            if self.hvy > 0:
                self.hvy = 0
        self.px[0] = hx
        self.py[0] = hy

        # body: a heavy float on the end of the neck
        ox = self.cx
        oy = self.cy
        if self.cy > WATER:
            damp = math.exp(-3.0 * dt)
            self.cvy -= 80 * min(1.0, (self.cy - WATER) / 6.0) * dt
        else:
            damp = math.exp(-1.0 * dt)
            self.cvy += 300 * dt
        self.cvx *= damp
        self.cvy *= damp
        x = self.cx + self.cvx * dt
        y = self.cy + self.cvy * dt
        ex = hx - x
        ey = hy - y
        el = hypot(ex, ey) + 0.001
        far = self.half + 11 * s
        near = self.half + 3 * s
        if el > far:
            x += ex / el * (el - far)
            y += ey / el * (el - far)
        elif el < near:
            x -= ex / el * (near - el)
            y -= ey / el * (near - el)
        y = max(y, WATER + 1)
        y = min(y, bed_y(x) - self.bh * 0.8)
        self.cx = x
        self.cy = y
        self.cvx = clamp((x - ox) / dt, -300, 300)
        self.cvy = clamp((y - oy) / dt, -300, 300)

        was = self.under
        self.under = hy > WATER + 2
        # body turns toward the head; level when floating (turning over by way of a little dip)
        if self.under or self.cy > WATER + 6:
            want = math.atan2(hy - self.cy, hx - self.cx)
            diff = wrap_ang(want - self.ang)
        else:
            if abs(hx - self.cx) > 3:
                self.face = 1 if hx > self.cx else -1
            want = 0.0 if self.face > 0 else math.pi
            diff = wrap_ang(want - self.ang)
            if abs(diff) > 2.6:
                diff = abs(diff) * (1 if math.cos(self.ang) > 0 else -1)
        self.ang = wrap_ang(self.ang + diff * min(1.0, 9.0 * dt))

        if self.under != was and abs(self.hvy) > 15:
            splash(hx, 6 if self.player else 3)
            if self.player:
                sfx("splash", 0.5)
        if self.under:
            self.air -= dt
            if rnd() < dt * (3 + sp * 0.05):
                g.bubbles.append([hx, hy - 2, rnd(1.2) + 0.6, rnd(6.28)])
            if self.air <= 0:
                self.air = 0
            if self.air <= 0 and self.limp <= 0:
                self.limp = 2.5
                self.drop()
                if self.player:
                    sfx("gasp")
                    popup(hx, hy - 12, "OUT OF AIR!", 0xff8080, 1.6)
                    for k in range(10):
                        g.bubbles.append([hx + rnd(8) - 4, hy - rnd(6), rnd(1.5) + 0.8, rnd(6.28)])
        else:
            self.air = min(mair, self.air + dt * mair / 1.5)
        if self.under and abs(self.hvx) > 8:
            self.face = 1 if self.hvx > 0 else -1
        self.kick += dt * (2 + sp * 0.12)

        # beak: the way the head is going underwater, level on the surface
        if self.under:
            dx = hx - self.cx
            dy = hy - self.cy
            d = hypot(dx, dy) + 0.001
            dx /= d
            dy /= d
            if sp > 12:
                dx = dx * 0.3 + self.hvx / sp * 0.7
                dy = dy * 0.3 + self.hvy / sp * 0.7
        else:
            dx = self.face
            dy = 0.1
        d = hypot(dx, dy) + 0.001
        self.dx = lerp(self.dx, dx / d, min(1.0, 18 * dt))
        self.dy = lerp(self.dy, dy / d, min(1.0, 18 * dt))
        d = hypot(self.dx, self.dy) + 0.001
        self.dx /= d
        self.dy /= d
        reach = self.hr + 8 * s
        self.tipx = hx + self.dx * reach
        self.tipy = hy + self.dy * reach
        if self.carry:
            f = self.carry
            f["x"] = self.tipx + self.dx * 2
            f["y"] = self.tipy + self.dy * 2
            f["dir"] = 1 if self.dx > 0 else -1
            if not self.under:
                self.carry = None
                f["held"] = None
                eat(f, self)

    def idle_tick(self, on):
        # every so often, while nothing's going on: rear up and flap, or preen
        dt = g.dt
        if not on:
            self.idle = None
            self.idle_wait = 2.0 + rnd(4)
        elif self.idle is None:
            self.idle_wait -= dt
            if self.idle_wait <= 0 and not self.under and self.limp <= 0:
                self.idle = "wings" if rnd() < 0.45 else "preen"
                self.idle_t = 0.0
                self.idle_len = 2.6 + rnd(1.2) if self.idle == "wings" else 3.5 + rnd(3)
        else:
            self.idle_t += dt
            if self.idle_t >= self.idle_len:
                self.idle = None
                self.idle_wait = 5.0 + rnd(7)
        ending = self.idle_t > self.idle_len - 0.45
        ww = 1.0 if self.idle == "wings" and not ending else 0.0
        wp = 1.0 if self.idle == "preen" and not ending else 0.0
        self.wing += (ww - self.wing) * min(1.0, (5.0 if ww else 4.0) * dt)
        self.preen += (wp - self.preen) * min(1.0, 4.0 * dt)
        if self.wing < 0.002:
            self.wing = 0.0
        if self.preen < 0.002:
            self.preen = 0.0
        # the wings slap the water on the way down
        if self.wing > 0.5:
            self.splash_t -= dt
            if self.splash_t <= 0:
                self.splash_t = 0.35 + rnd(0.2)
                splash(self.cx - self.face * self.half * 0.3, 3 if self.baby else 5)

    def holding(self):
        # true while an idle bit wants the loon to stay put
        return self.idle is not None or self.wing > 0.05 or self.preen > 0.05

    def pose(self):
        # where to draw things: the physics, bent by the idle poses
        s = self.s
        f = self.face
        ang = self.ang
        cx = self.cx
        cy = self.cy
        hx = self.px[0]
        hy = self.py[0]
        dx = self.dx
        dy = self.dy
        w = self.wing
        p = self.preen
        if w <= 0 and p <= 0:
            return cx, cy, ang, hx, hy, dx, dy, self.tipx, self.tipy
        t = self.idle_t
        half = self.half
        bh = self.bh
        if w > 0:
            e = w * w * (3 - 2 * w)
            # rear up, pivoting on the tail (which stays in the water)
            tlx = cx - math.cos(ang) * half
            tly = cy - math.sin(ang) * half
            ang = ang - f * (1.0 + 0.08 * math.sin(t * 10)) * e
            cx = tlx + math.cos(ang) * half
            cy = tly + math.sin(ang) * half - 2 * s * e
            ux = math.cos(ang)
            uy = math.sin(ang)
            nx = uy
            ny = -ux
            if ny > 0:
                nx = -nx
                ny = -ny
            # neck stretched up, head bobbing with the beats
            sx = cx + ux * half * 0.75 + nx * bh * 0.3
            sy = cy + uy * half * 0.75 + ny * bh * 0.3
            whx = sx + f * 3 * s
            why = sy - (9 + 1.2 * math.sin(t * 10 + 1)) * s
            hx = lerp(hx, whx, e)
            hy = lerp(hy, why, e)
            dx = lerp(dx, f * 0.85, e)
            dy = lerp(dy, -0.5, e)
        if p > 0:
            e = p * p * (3 - 2 * p)
            ux = math.cos(ang)
            uy = math.sin(ang)
            # turns between the back and the chest, nibbling at each
            k = 0.5 - 0.5 * math.cos(t * 1.3)
            k = k * k  # mostly the back, now and then down to the chest
            bkx = cx - ux * half * 0.15
            bky = cy - bh - self.hr * 0.9
            chx = cx + ux * half * 0.95
            chy = cy - bh * 0.25
            whx = lerp(bkx, chx, k)
            why = lerp(bky, chy, k)
            ndx = lerp(-f * 0.8, -f * 0.25, k)
            ndy = lerp(0.6, 0.97, k)
            nib = math.sin(t * 23) * 0.18 * (1 - abs(math.sin(t * 0.8)) * 0.6)
            ca = math.cos(nib)
            sa = math.sin(nib)
            ndx, ndy = ndx * ca - ndy * sa, ndx * sa + ndy * ca
            hx = lerp(hx, whx, e)
            hy = lerp(hy, why, e)
            dx = lerp(dx, ndx, e)
            dy = lerp(dy, ndy, e)
        d = hypot(dx, dy) + 0.001
        dx /= d
        dy /= d
        reach = self.hr + 8 * s
        return cx, cy, ang, hx, hy, dx, dy, hx + dx * reach, hy + dy * reach

    def draw_wing(self, cx, cy, ux, uy, nx, ny, near):
        # a wing raised off the shoulder, beating
        s = self.s
        f = self.face
        e = self.wing * self.wing * (3 - 2 * self.wing)
        t = self.idle_t
        sx = cx + ux * self.half * 0.3 + nx * self.bh * 0.55
        sy = cy + uy * self.half * 0.3 + ny * self.bh * 0.55
        beat = math.sin(t * 10 + (0.0 if near else 0.5))
        # straight up and a bit back, swinging forward and back with the beats
        a = -math.pi / 2 - f * (0.55 - 0.75 * beat) + (0 if near else f * 0.25)
        L = (15 + (0 if near else -2)) * s * e
        dx = math.cos(a)
        dy = math.sin(a)
        px = -dy * f
        py = dx * f
        ex = sx + dx * L * 0.5 + px * 2.5 * s
        ey = sy + dy * L * 0.5 + py * 2.5 * s
        tx = sx + dx * L
        ty = sy + dy * L
        # trailing feathers sweep back from the tip toward the tail
        b2 = a - f * 0.7
        rx = sx + math.cos(b2) * L * 0.8
        ry = sy + math.sin(b2) * L * 0.8
        back, belly = self.cols[0], self.cols[1]
        dark = back if near else lerp_col(back, 0x50606c, 0.35)
        tri(sx, sy, ex, ey, tx, ty, dark)
        tri(sx, sy, tx, ty, rx, ry, dark)
        tri(sx - ux * 3 * s, sy - uy * 3 * s, sx, sy, rx, ry, dark)
        if near:
            # feather edges and a few white spots
            for i in (0.45, 0.7):
                line(tx, ty, lerp(sx, rx, i), lerp(sy, ry, i), lerp_col(dark, 0x8090a0, 0.35), 1)
            if not self.baby:
                for i in (0.35, 0.6):
                    rect(lerp(sx, ex, i) + px * 1.5, lerp(sy, ey, i) + py * 1.5, 1, 1, WHITE)
            else:
                rect(lerp(sx, tx, 0.5), lerp(sy, ty, 0.5), 1, 1, belly)

    def drop(self):
        if self.carry:
            f = self.carry
            f["held"] = None
            f["vx"] = -self.face * 60
            f["vy"] = 20
            f["scare"] = 1.0
            self.carry = None

    def draw(self):
        s = self.s
        back, belly, headc, sheen, beakc, eyec = self.cols
        cx, cy, ang, hx, hy, dx, dy, tipx, tipy = self.pose()
        ux = math.cos(ang)
        uy = math.sin(ang)
        # "up" across the body: the side that faces the sky
        nx = uy
        ny = -ux
        if ny > 0:
            nx = -nx
            ny = -ny
        half = self.half
        bh = self.bh
        if self.wing > 0:
            self.draw_wing(cx, cy, ux, uy, nx, ny, False)
        # webbed feet, trailing off the back and paddling
        fx = cx - ux * half * 0.9 - nx * bh * 0.5
        fy = cy - uy * half * 0.9 - ny * bh * 0.5
        for k in (0.0, 3.14):
            a = math.sin(self.kick * 3 + k)
            # the leg swings forward and back along the body
            lx = fx - ux * (5 + a * 3) * s - nx * (2 - a) * s
            ly = fy - uy * (5 + a * 3) * s - ny * (2 - a) * s
            line(fx, fy, lx, ly, 0x3a404a, 1.6 * s)
            spread = (2.8 + 1.2 * a) * s
            tx = lx - ux * 5 * s
            ty = ly - uy * 5 * s
            tri(lx, ly, tx + nx * spread, ty + ny * spread, tx - nx * spread, ty - ny * spread,
                0x4d5562 if k == 0 else 0x3a404a)
        # tail
        circ(cx - ux * half * 1.15 + nx * 1.5 * s, cy - uy * half * 1.15 + ny * 1.5 * s, 2.6 * s, back)
        # body: a row of circles making an egg shape, dark on top, light below
        rs = (0.62, 0.86, 1.0, 0.95, 0.78)
        if self.baby:
            rs = (0.75, 0.95, 1.05, 1.0, 0.85)  # rounder, fluffier
        for i in range(5):
            t = -1 + i * 0.5
            circ(cx + ux * half * t, cy + uy * half * t, bh * rs[i], back)
        for i in range(5):
            t = -1 + i * 0.5
            r = bh * rs[i]
            circ(cx + ux * half * t - nx * r * 0.42, cy + uy * half * t - ny * r * 0.42, r * 0.58, belly)
        if self.baby:
            # fluff
            for i in (-1, 0, 1):
                rect(cx + ux * i * 3 * s + nx * bh * 0.9, cy + uy * i * 3 * s + ny * bh * 0.9, 1, 1, sheen)
        else:
            # checkered back
            for i in range(-3, 4):
                for j in (0, 1):
                    if (i + j) % 2 == 0:
                        d = 0.45 + j * 0.22
                        sx = cx + ux * i * 2.2 * s + nx * bh * d
                        sy = cy + uy * i * 2.2 * s + ny * bh * d
                        rect(sx, sy, 1, 1, WHITE)
        if self.wing > 0:
            self.draw_wing(cx, cy, ux, uy, nx, ny, True)
        # neck: a bendy curve from the front of the body to the head
        fx0 = cx + ux * half * 0.75 + nx * bh * 0.3
        fy0 = cy + uy * half * 0.75 + ny * bh * 0.3
        kx = fx0 + ux * 6 * s
        ky = fy0 + uy * 6 * s
        prevx = fx0
        prevy = fy0
        mx = fx0
        my = fy0
        for i in range(1, 7):
            t = i / 6
            a = (1 - t) * (1 - t)
            b = 2 * (1 - t) * t
            c = t * t
            x = a * fx0 + b * kx + c * hx
            y = a * fy0 + b * ky + c * hy
            line(prevx, prevy, x, y, back, (6.2 - 2.2 * t) * s)
            if i == 3:
                mx = x
                my = y
                qx = x - prevx
                qy = y - prevy
            prevx = x
            prevy = y
        # white necklace stripes across the neck
        if not self.baby:
            ql = hypot(qx, qy) + 0.001
            qx /= ql
            qy /= ql
            for j in (-1, 0, 1):
                px_ = mx + qy * j * 1.3 * s
                py_ = my - qx * j * 1.3 * s
                line(px_ - qx * 0.9 * s, py_ - qy * 0.9 * s, px_ + qx * 0.9 * s, py_ + qy * 0.9 * s, WHITE, 1)
        self.draw_head(hx, hy, dx, dy, tipx, tipy)
        if self.carry:
            draw_food(self.carry)

    def draw_head(self, hx, hy, dx, dy, tipx, tipy):
        s = self.s
        back, belly, headc, sheen, beakc, eyec = self.cols
        # head + beak
        hr = self.hr
        circ(hx, hy, hr, headc)
        circ(hx - dx * 0.8 * s, hy - 1.4 * s, hr * 0.55, sheen)
        bx = hx + dx * hr * 0.55
        by = hy + dy * hr * 0.55
        pxn = -dy
        pyn = dx
        w = 2.2 * s
        tri(bx + pxn * w, by + pyn * w, bx - pxn * w, by - pyn * w, tipx, tipy, beakc)
        line(bx, by, tipx, tipy, 0x8d98a5, 1)
        if self.preen > 0.6 and math.sin(self.idle_t * 23) > 0.6:
            # a feather tugged up by the beak
            rect(tipx - dx * 1.5, tipy - dy * 1.5 - 1, 1, 1, sheen if self.baby else 0x9aa4ae)
        ex = hx + dx * 1.4 * s
        ey = hy + dy * 1.4 * s - 1.3 * s
        circ(ex, ey, max(1.0, 1.2 * s), eyec)
        rect(ex, ey - 1, 1, 1, WHITE)

    def draw_air(self):
        # air bar over the player while diving (drawn over the dark of the deep)
        hx = self.px[0]
        hy = self.py[0]
        if self.player and self.under and g.mode == "play":
            m = max_air()
            fr = self.air / m
            col = 0x6ee7ff if fr > 0.35 else (0xffd15c if fr > 0.18 else 0xff5050)
            w = 22
            x0 = int(hx - w / 2)
            y0 = int(hy - 15)
            rect(x0 - 1, y0 - 1, w + 2, 4, 0xa0000000)
            rect(x0, y0, int(w * fr), 2, col)


def draw_flier(x, y, f, flap, s):
    # a loon in the air: long and low, wings beating
    for i in range(5):
        circ(x - f * (i * 3.5 - 4) * s, y + abs(i - 2) * 0.3, (5.2 - abs(i - 1.5) * 0.9) * s, BLACK)
    circ(x - f * 1 * s, y + 1.6 * s, 3.3 * s, WHITE)
    line(x + f * 4 * s, y, x + f * 10 * s, y - 1, BLACK, 4 * s)
    circ(x + f * 11 * s, y - 1, 3.4 * s, 0x111b16)
    tri(x + f * 13 * s, y - 2.4 * s, x + f * 13 * s, y + 0.4 * s, x + f * 18 * s, y - 0.6 * s, 0x30353c)
    circ(x + f * 12 * s, y - 2, 0.9 * s, 0xe8282c)
    wy = math.sin(flap) * 10 * s
    tri(x - f * 3 * s, y - 1, x + f * 4 * s, y - 1, x - f * 1 * s, y - 1 - wy, 0x1d2228)
    tri(x - f * 9 * s, y, x - f * 14 * s, y + 1.5 * s, x - f * 13 * s, y - 1.5 * s, 0x2b2f36)


# ---------------------------------------------------------------- food

TOPB = WATER + 12
KIND = {
    # value, bite radius, speed, flee radius, bottom?, pry seconds, depth band (swimmers)
    "minnow": (1, 2.5, 42, 70, False, 0, (TOPB, 196)),
    "perch": (4, 4.5, 32, 55, False, 0, (TOPB, 196)),
    "leech": (2, 3.0, 14, 0, False, 0, (TOPB, 196)),
    "snail": (3, 3.0, 0, 0, True, 0, None),
    "crayfish": (6, 4.0, 18, 32, True, 0, None),
    "mussel": (10, 4.0, 0, 0, True, 0.6, None),
    "trout": (25, 6.0, 34, 50, False, 0, (122, 196)),
    "golden": (60, 4.5, 60, 95, False, 0, (TOPB, 196)),
    "pearl": (40, 4.5, 0, 0, True, 1.1, None),
    "strider": (3, 3.0, 30, 26, False, 0, None),
    # the drop-off
    "cisco": (6, 2.8, 40, 60, False, 0, (250, 2000)),
    "walleye": (30, 4.5, 38, 55, False, 0, (270, 2000)),
    "burbot": (45, 4.0, 12, 34, True, 0, None),
    # the deep hole
    "sturgeon": (400, 7.0, 22, 40, False, 0, (470, 2000)),
    "bpearl": (1500, 4.5, 0, 0, True, 1.6, None),
}
CARRY = ("trout", "sturgeon")       # bring these up to the surface to eat them
DEEPV = (1, 3, 8)                    # shells are worth more the deeper the floor they're on


def new_food(kind, x, y):
    v = KIND[kind][0]
    if kind in ("mussel", "pearl"):
        v *= DEEPV[depth()]
    f = {"kind": kind, "x": x, "y": y, "vx": 0.0, "vy": 0.0, "hx": 0.0, "hy": 0.0, "t": rnd(10),
         "dir": 1, "pry": 0.0, "held": None, "scare": 0.0, "life": 0.0, "fade": 0.0, "v": v}
    g.food.append(f)
    return f


def on_screen(y, pad):
    return g.cy - pad < y < g.cy + H + pad


def spawn_swimmer(kind, n=1):
    k = KIND[kind]
    lo, hi = k[6]
    sp = k[2]
    if lo < SHALLOW:
        # shallow fish swim in from the sides
        side = 1 if rnd() < 0.5 else -1
        x = -12 if side > 0 else W + 12
        y = lo + rnd(min(hi, 196) - lo)
        for i in range(n):
            f = new_food(kind, x - side * rnd(26), clamp(y + rnd(20) - 10, WATER + 10, 196))
            f["hx"] = side * sp * (0.5 + rnd(0.3))
            f["vx"] = f["hx"]
            f["dir"] = side
        return
    # deep fish come up out of the dark, somewhere in the deep water (out of sight if it can)
    found = False
    x = 0
    y = 0
    for tries in range(12):
        x = 20 + rnd(W - 40)
        b = bed_y(x) - 12
        if b < lo + 8:
            continue
        y = lo + rnd(min(hi, b) - lo)
        found = True
        if tries > 8 or not on_screen(y, 20):
            break
    if not found:
        return
    side = 1 if rnd() < 0.5 else -1
    for i in range(n):
        f = new_food(kind, x + rnd(16) - 8, y + rnd(10) - 5)
        f["fade"] = 1.0
        f["hx"] = side * sp * (0.5 + rnd(0.3))
        f["vx"] = f["hx"]
        f["dir"] = side


def spawn_bottom(kind):
    # shells and pearls lie on the deepest floor; snails + crayfish stay in the shallows;
    # burbot hide on the floor of the drop-off
    for tries in range(10):
        x = 14 + rnd(W - 28)
        b = bed_y(x)
        if kind in ("mussel", "pearl", "bpearl"):
            if b < LAKE.floor - 18:
                continue
        elif kind == "burbot":
            if b < SHALLOW + 150:
                continue
        elif b > SHALLOW:
            continue
        ok = True
        for f in g.food:
            if KIND[f["kind"]][4] and abs(f["x"] - x) < 12:
                ok = False
        if ok:
            f = new_food(kind, x, b - 2)
            f["fade"] = 1.0
            f["dir"] = 1 if rnd() < 0.5 else -1
            return


def spawn_strider():
    x = 30 + rnd(W - 60)
    f = new_food("strider", x, WATER - 1)
    f["fade"] = 1.0
    f["dir"] = 1 if rnd() < 0.5 else -1


def strider_max():
    return 1 + min(2, lv("lake") // 3)


def count_kind(k):
    n = 0
    for f in g.food:
        if f["kind"] == k:
            n += 1
    return n


CAP = {"snail": 4, "crayfish": 4, "mussel": 4, "burbot": 3, "cisco": 12, "walleye": 3, "sturgeon": 1}


def spawn_something():
    luck = lv("luck")
    d = depth()
    r = rnd()
    if d >= 2 and r < 0.012 + 0.006 * luck and count_kind("bpearl") == 0:
        spawn_bottom("bpearl")
        return
    if r < 0.015 + 0.01 * luck and count_kind("golden") == 0:
        spawn_swimmer("golden")
        return
    if r < 0.035 + 0.02 * luck and count_kind("pearl") == 0:
        spawn_bottom("pearl")
        return
    table = [("minnow", 30), ("perch", 20), ("leech", 9), ("snail", 12), ("crayfish", 12), ("mussel", 9),
             ("trout", 6)]
    if d >= 1:
        table += [("cisco", 18), ("walleye", 9), ("burbot", 7)]
    if d >= 2:
        table += [("cisco", 8), ("sturgeon", 5), ("mussel", 4)]
    tot = 0
    for k, w in table:
        tot += w
    r = rnd(tot)
    for k, w in table:
        r -= w
        if r < 0:
            break
    if count_kind(k) >= CAP.get(k, 99):
        return
    if KIND[k][4]:
        spawn_bottom(k)
    elif k == "minnow":
        spawn_swimmer(k, 4 + int(rnd(4)))
    elif k == "cisco":
        spawn_swimmer(k, 3 + int(rnd(3)))
    else:
        spawn_swimmer(k, 1)


def nearest_head(x, y):
    best = None
    bd = 1e9
    for l in all_loons():
        if not l.under and y > WATER + 20:
            continue
        d = hypot(l.px[0] - x, l.py[0] - y)
        if d < bd:
            bd = d
            best = l
    return best, bd


def update_food():
    dt = g.dt
    keep = []
    for f in g.food:
        k = KIND[f["kind"]]
        f["t"] += dt
        f["life"] += dt
        if f["fade"] > 0:
            f["fade"] = max(0.0, f["fade"] - dt * 2)
        if f["held"]:
            keep.append(f)
            continue
        if f["kind"] == "strider":
            # skates about on top of the water in little zips
            f["scare"] = max(0.0, f["scare"] - dt)
            l, d = nearest_head(f["x"], f["y"])
            zip_ = 0.0
            if l and d < k[3] and f["scare"] <= 0:
                zip_ = (1 if f["x"] > l.px[0] else -1) * (90 + rnd(40))
                f["scare"] = 0.5
            elif rnd() < dt * 0.7:
                zip_ = (1 if rnd() < 0.5 else -1) * (35 + rnd(45))
            if zip_ != 0:
                f["vx"] = zip_
                g.rings.append([f["x"], WATER, 0.5, 0.0])
            f["vx"] *= math.exp(-3.5 * dt)
            f["x"] += f["vx"] * dt
            if f["x"] < 22 or f["x"] > W - 22:
                f["x"] = clamp(f["x"], 22, W - 22)
                f["vx"] = -f["vx"]
            if abs(f["vx"]) > 3:
                f["dir"] = 1 if f["vx"] > 0 else -1
            f["y"] = WATER - 1
            keep.append(f)
            continue
        if k[4]:
            # bottom dwellers
            if f["kind"] in ("crayfish", "burbot"):
                burbot = f["kind"] == "burbot"
                f["scare"] = max(0.0, f["scare"] - dt)
                l, d = nearest_head(f["x"], f["y"])
                if l and d < k[3] and f["scare"] <= 0:
                    away = 1 if f["x"] > l.px[0] else -1
                    if burbot:
                        f["vx"] = away * 75  # slithers off head first
                        f["dir"] = away
                    else:
                        f["vx"] = away * 130
                        f["dir"] = -away  # tail first
                    f["scare"] = 1.2
                if rnd() < dt * 0.4:
                    f["dir"] = -f["dir"]
                want = f["dir"] * (9 if burbot else 6) if f["scare"] <= 0 else 0
                f["vx"] += (want - f["vx"]) * min(1.0, (1.5 if burbot else 3) * dt)
                nx = clamp(f["x"] + f["vx"] * dt, 8, W - 8)
                if burbot and bed_y(nx) < SHALLOW + 140:
                    f["vx"] = 0  # stays down in the deep
                    f["dir"] = -f["dir"]
                else:
                    f["x"] = nx
            elif f["kind"] == "snail":
                f["x"] = clamp(f["x"] + f["dir"] * 1.2 * dt, 8, W - 8)
            f["y"] = bed_y(f["x"]) - (2.5 if f["kind"] == "burbot" else 2)
            keep.append(f)
            continue
        if f["kind"] != "leech" and f["kind"] != "golden" and rnd() < dt * 0.35:
            f["hx"] = (1 if rnd() < 0.5 else -1) * k[2] * (0.4 + rnd(0.5))
        f["hy"] += (rnd(2) - 1) * 20 * dt
        f["hy"] = clamp(f["hy"], -10, 10)
        dvx = f["hx"]
        dvy = f["hy"]
        if k[3] > 0:
            l, d = nearest_head(f["x"], f["y"])
            if l and d < k[3]:
                push = (1 - d / k[3]) * k[2] * 3.2
                dvx += (f["x"] - l.px[0]) / (d + 0.1) * push
                dvy += (f["y"] - l.py[0]) / (d + 0.1) * push
        if f["kind"] == "golden":
            dvy += math.sin(f["t"] * 3) * 20
        top = WATER + 8
        bot = bed_y(f["x"]) - 8
        band = k[6]
        if f["y"] < max(top + 6, band[0]):
            dvy += 40
        if f["y"] > min(bot - 6, band[1]):
            dvy -= 40
        f["vx"] += (dvx - f["vx"]) * min(1.0, 2.5 * dt)
        f["vy"] += (dvy - f["vy"]) * min(1.0, 2.5 * dt)
        f["x"] += f["vx"] * dt
        f["y"] = clamp(f["y"] + f["vy"] * dt, top, bot)
        if abs(f["vx"]) > 3:
            f["dir"] = 1 if f["vx"] > 0 else -1
        deep = band[0] >= SHALLOW
        # turn around before swimming into the side of the drop-off
        if bed_y(f["x"] + f["dir"] * 12) - 10 < f["y"] and f["y"] > 200 and f["hx"] * f["dir"] > 0:
            f["hx"] = -f["hx"]
            f["vx"] *= 0.3
        # swim off the edges after a while (golden ones don't hang around); deep fish stay in the deep
        leave = 14 if f["kind"] == "golden" else (1e9 if deep else 40)
        if deep and (f["x"] < 8 and f["hx"] < 0 or f["x"] > W - 8 and f["hx"] > 0):
            f["hx"] = -f["hx"]
        elif f["life"] > leave:
            f["hx"] = f["dir"] * abs(f["hx"] if f["hx"] else k[2] * 0.6)
            if f["x"] < -20 or f["x"] > W + 20:
                continue
        elif f["x"] < 8 and f["hx"] < 0:
            f["hx"] = -f["hx"]
        elif f["x"] > W - 8 and f["hx"] > 0:
            f["hx"] = -f["hx"]
        keep.append(f)
    g.food = keep


def check_bites():
    for l in all_loons():
        if l.limp > 0 or l.carry:
            continue
        diet = 1e12
        if l.player:
            r = bite()
        elif l.baby:
            r = baby_bite()
            diet = baby_diet()
        else:
            r = 4.0 + lv("beak") * 0.5
        for f in g.food:
            if f["held"] or f["fade"] > 0.3 or f["v"] > diet:
                continue
            k = KIND[f["kind"]]
            d = hypot(f["x"] - l.tipx, f["y"] - l.tipy)
            if d > r + k[1]:
                continue
            if k[5] > 0:
                f["pry"] += g.dt * 2  # (it also decays by dt each frame below)
                if f["pry"] >= k[5]:
                    if l.player:
                        sfx("crunch")
                    eat(f, l)
                break
            if f["kind"] in CARRY:
                f["held"] = l
                l.carry = f
                if l.player:
                    sfx("chomp")
                    s = "STURGEON! BRING IT UP!" if f["kind"] == "sturgeon" else "BRING IT UP!"
                    popup(l.tipx, l.tipy - 10, s, 0xfff2a0, 1.4)
                break
            if l.player:
                sfx("crunch" if f["kind"] in ("crayfish", "snail") else "gulp", 0.7)
            eat(f, l)
            break
    for f in g.food:
        if f["pry"] > 0:
            f["pry"] = max(0.0, f["pry"] - g.dt)


def eat(f, l):
    if f in g.food:
        g.food.remove(f)
    v = f["v"] * mult()
    third = False
    if f["kind"] == "minnow" and lv("minnow") > 0:
        g.minnows += 1
        if g.minnows % 3 == 0:
            v *= 2
            third = True
    earn(v)
    col = 0xffffff if l.player else (0xffe0b0 if l.baby else 0xbfe8ff)
    if third:
        col = 0x7dff8a
    if f["kind"] == "golden":
        col = 0xffd94a
        sfx("golden")
        popup(f["x"], f["y"] - 16, "GOLDEN PERCH!", 0xffd94a, 1.8)
    elif f["kind"] == "pearl":
        col = 0xffd0f0
        sfx("golden")
        popup(f["x"], f["y"] - 16, "PEARL!", 0xffd0f0, 1.8)
    elif f["kind"] == "bpearl":
        col = 0xd8b0ff
        sfx("golden")
        popup(f["x"], f["y"] - 16, "BLACK PEARL!", 0xd8b0ff, 2.2)
    elif f["kind"] in CARRY:
        if l.player:
            sfx("gulp")
        popup(l.px[0], l.py[0] - 20, "GULP!!" if f["kind"] == "sturgeon" else "GULP!", 0xfff2a0, 1.2)
    popup(f["x"], f["y"] - 6, "+" + fmt(max(1, v)), col, 1.0)
    for i in range(3):
        g.bubbles.append([f["x"] + rnd(4) - 2, f["y"], rnd(1) + 0.5, rnd(6.28)])


def earn(v):
    g.points += v
    g.total += v
    g.day_pts += v
    g.log.append((g.time, v))


def draw_fish(x, y, d, ln, ht, body, belly, fin):
    # a fish made of a few circles; d = facing (1 right, -1 left)
    tx = x - d * ln * 0.5
    tri(tx + d * 1, y, tx - d * ht * 1.2, y - ht * 0.9, tx - d * ht * 1.2, y + ht * 0.9, fin)
    n = max(4, int(ln / 5) + 1)
    for i in range(n):
        t = i / (n - 1)
        cx = x - d * ln * 0.5 + d * ln * t
        r = ht * (0.55 + 0.45 * math.sin(t * 3.0)) * 0.9
        circ(cx, y, max(1.0, r), body)
    circ(x + d * ln * 0.1, y + ht * 0.35, ht * 0.5, belly)
    rect(x + d * ln * 0.38, y - ht * 0.25, 1, 1, 0x101010)


def draw_food(f):
    k = f["kind"]
    x = f["x"]
    y = f["y"]
    d = f["dir"]
    t = f["t"]
    if f["fade"] > 0.5:
        return
    if k == "minnow":
        y += math.sin(t * 8) * 0.4
        draw_fish(x, y, d, 6, 1.6, 0xb9d3e6, 0xeaf6ff, 0x8fb1c9)
        rect(x - 2, y - 0.5, 4, 1, 0x6a8fb0)
    elif k == "perch":
        draw_fish(x, y, d, 11, 3.6, 0xe9c43a, 0xfff1b0, 0xff7a2f)
        for j in (-2, 0, 2):
            rect(x + j * 1.6, y - 3, 1, 4, 0x3c5a2a)
        tri(x - d * 1, y - 3, x + d * 3, y - 3, x - d * 1, y - 6, 0xff7a2f)
    elif k == "golden":
        draw_fish(x, y, d, 11, 3.6, 0xffd21f, 0xfff7c0, 0xffa11f)
        for j in (-2, 0, 2):
            rect(x + j * 1.6, y - 3, 1, 4, 0xe09a00)
        tri(x - d * 1, y - 3, x + d * 3, y - 3, x - d * 1, y - 6, 0xffa11f)
        if int(t * 6) % 3 == 0:
            sx = x + math.sin(t * 13) * 7
            sy = y + math.cos(t * 9) * 5
            rect(sx, sy, 1, 1, 0xffffff)
            rect(sx - 1, sy, 3, 1, 0xfff6a0)
    elif k == "trout":
        draw_fish(x, y, d, 20, 4.6, 0x8fae5c, 0xe9eedc, 0x7a9a4c)
        line(x - d * 8, y, x + d * 7, y, 0xff8aa6, 1.5)
        for j in range(4):
            rect(x - d * (6 - j * 4), y - 3, 1, 1, 0x2e3e22)
    elif k == "leech":
        for i in range(5):
            cx = x - d * i * 2.2
            cy = y + math.sin(t * 5 - i * 1.1) * 1.6
            circ(cx, cy, 1.6 - i * 0.15, 0x4a2f5c)
        rect(x, y - 1, 1, 1, 0xff7ad0)
    elif k == "snail":
        rect(x - 3, y + 0, 7, 2, 0x9c8c7a)
        circ(x, y - 2, 3.2, 0xc8783a)
        circ(x + 0.5, y - 2.3, 1.8, 0x8f4f22)
        circ(x + 0.8, y - 2.5, 0.7, 0xe7b07a)
        line(x + d * 3, y, x + d * 5, y - 3, 0x9c8c7a, 1)
    elif k == "crayfish":
        circ(x - d * 4, y - 1, 1.6, 0xb9361e)
        circ(x - d * 1.5, y - 1.5, 2.2, 0xd9482b)
        circ(x + d * 1.5, y - 1.6, 2.4, 0xd9482b)
        circ(x + d * 5, y - 2.5, 1.7, 0xe85a3a)
        circ(x + d * 5.5, y + 0.2, 1.5, 0xe85a3a)
        line(x + d * 3, y - 3, x + d * 8, y - 7, 0xb9361e, 1)
        for j in range(3):
            line(x - j * 1.5, y, x - j * 1.5 - 1, y + 2, 0x8f2a18, 1)
    elif k == "strider":
        # thin legs splayed on the surface, little dimples where the feet press the water
        for a in (-6.0, -2.5, 5.0):
            fx = x + a * d
            line(x, y - 1.5, x + a * 0.5 * d, y - 3.0, 0x2a2018, 1)
            line(x + a * 0.5 * d, y - 3.0, fx, y + 0.5, 0x2a2018, 1)
            rect(fx - 1, y + 1, 3, 1, 0xd8fbff)
        circ(x, y - 0.5, 1.4, 0x3a2c1e)
        circ(x + d * 1.8, y - 0.6, 1.0, 0x4a3a28)
        line(x + d * 2.5, y - 0.6, x + d * 5, y - 1.5, 0x2a2018, 1)
    elif k == "cisco":
        y += math.sin(t * 7) * 0.4
        draw_fish(x, y, d, 8, 2.1, 0xc4d2e2, 0xf6faff, 0x96a6bc)
        rect(x - 3, y - 1.5, 6, 1, 0x5a78a8)
    elif k == "walleye":
        draw_fish(x, y, d, 15, 3.6, 0x9c8a3a, 0xe9e2bc, 0x7c6c2c)
        for j in (-4, -1, 2):
            rect(x + j * 1.6 * d, y - 3, 2, 3, 0x5a4a1c)
        tri(x - d * 2, y - 3, x + d * 3, y - 3, x - d * 2, y - 6, 0x7c6c2c)
        circ(x + d * 5, y - 0.8, 1.3, 0xfff6c0)
    elif k == "burbot":
        # long and eel-like, mottled, with a chin whisker
        for i in range(7):
            cx = x - d * i * 2.4
            cy = y + math.sin(t * 4 - i * 0.9) * 1.0 * (i / 6)
            circ(cx, cy, 2.4 - i * 0.22, 0x6a5a3a if i % 2 == 0 else 0x5a4c30)
        rect(x - d * 4, y - 1, 1, 1, 0x3a301c)
        rect(x - d * 9, y, 1, 1, 0x3a301c)
        line(x + d * 1.5, y + 1.5, x + d * 2.5, y + 3.5, 0x8a7a5a, 1)
        rect(x + d * 1, y - 1, 1, 1, 0xd8d0a0)
    elif k == "sturgeon":
        draw_fish(x, y, d, 34, 5.4, 0x6c747c, 0xc6cace, 0x58606a)
        for j in range(6):
            rect(x - d * (12 - j * 5), y - 4.5, 2, 1, 0xb8bcc2)
        tri(x + d * 17, y - 1, x + d * 17, y + 1.5, x + d * 22, y + 0.5, 0x7a828a)
        for j in (0, 2):
            line(x + d * (15 + j), y + 2, x + d * (15 + j), y + 5, 0xb8bcc2, 1)
    elif k == "mussel" or k == "pearl" or k == "bpearl":
        open_ = 0.6 + 0.4 * math.sin(t * 2)
        if f["pry"] > 0:
            open_ += f["pry"] * 2
        dark = k == "bpearl"
        circ(x - 2, y - 1.5, 2.6, 0x1c1c2c if dark else 0x26305a)
        circ(x + 2, y - 1.5, 2.6, 0x1c1c2c if dark else 0x26305a)
        circ(x, y - 2.2, 2.8, 0x2c2c44 if dark else 0x33417a)
        if k == "pearl":
            glow = 0.5 + 0.5 * math.sin(t * 3)
            circ(x, y - 4, 5 + glow * 2, 0x30ffd8f0)
            circ(x, y - 3.5 - open_, 1.6, 0xfff4fb)
        elif dark:
            circ(x, y - 3.5 - open_, 1.8, 0x3a2c52)
            rect(x - 1, y - 4.5 - open_, 1, 1, 0xc8a0ff)
        else:
            line(x - 3, y - 3.2 - open_ * 0.5, x + 3, y - 3.2 - open_ * 0.5, 0x5a6aa8, 1)
        if f["pry"] > 0:
            p = f["pry"] / KIND[k][5]
            rect(x - 5, y + 3, 10, 2, 0x90000000)
            rect(x - 5, y + 3, int(10 * p), 2, 0xffe08a)


# ---------------------------------------------------------------- helpers (other loons)


def all_loons():
    out = [g.loon]
    for h in g.helpers:
        if h["loon"]:
            out.append(h["loon"])
    for b in g.babies:
        out.append(b)
    return out


def update_babies():
    # babies always fish with you; they keep near you when there's nothing they can get
    while len(g.babies) < lv("baby"):
        l = g.loon
        b = Loon(l.px[0] - l.face * 14, WATER - 4, 0.6, False, True)
        b.set_face(l.face)
        b.air = baby_air()
        b.idx = len(g.babies)
        g.babies.append(b)
        splash(b.px[0], 4)
    while len(g.babies) > lv("baby"):
        g.babies.pop()
    ma = baby_air()
    my = baby_maxy()
    for b in g.babies:
        tx, ty = ai_target(b, ma, my, baby_diet())
        b.update(tx, min(ty, my), g.mode == "play", baby_speed(), ma)


def call():
    sfx("call")
    g.calltext = 2.0
    for i in range(6):
        g.rings.append([g.loon.px[0], g.loon.py[0], 2.0 + i * 0.1, 0.0])
    if lv("call") == 0:
        if not g.told_call:
            popup(g.loon.px[0], g.loon.py[0] - 22, "NOBODY ANSWERS... YET", 0xc8e8ff, 2.0)
            g.told_call = True
        return
    if g.helpers or g.call_cd > 0:
        return
    g.call_left = stay_time()
    for i in range(lv("call")):
        side = 1 if i % 2 == 0 else -1
        g.helpers.append({"phase": "in", "x": -30 if side > 0 else W + 30, "y": 6 + rnd(14) - i * 2,
                          "tx": 30 + rnd(W - 60), "f": side, "flap": rnd(6), "loon": None,
                          "delay": i * 0.7})


def ai_target(l, mair, maxy=1e9, diet=1e12):
    hx = l.px[0]
    hy = l.py[0]
    if l.carry or l.air < mair * 0.3:
        l.rest = True
        l.goal = None
        return hx + l.face * 10, WATER - 8
    if l.rest:
        if l.under or l.air < mair * 0.97:
            return hx + math.sin(g.time + l.phase) * 30, WATER - 8
        l.rest = False
    if l.goal is not None and (l.goal not in g.food or l.goal["held"]):
        l.goal = None
    if l.goal is None or rnd() < g.dt * 0.3:
        claimed = []
        for o in all_loons():
            if o is not l and o.goal is not None:
                claimed.append(o.goal)
        best = None
        bs = 1e9
        for f in g.food:
            if f["held"] or f in claimed or f["x"] < 4 or f["x"] > W - 4:
                continue
            if f["y"] > maxy or f["v"] > diet:
                continue
            sc = hypot(f["x"] - hx, f["y"] - hy) - min(f["v"], 60) * 3
            if sc < bs:
                bs = sc
                best = f
        l.goal = best
    if l.goal is None:
        if l.baby:
            # paddle along behind mum or dad
            p = g.loon
            return p.px[0] - p.face * (16 + l.idx * 11), WATER - 8
        return hx + math.sin(g.time * 0.5 + l.phase) * 40, WATER - 8
    f = l.goal
    return f["x"] + f["vx"] * 0.3, f["y"] + f["vy"] * 0.3


def update_helpers():
    dt = g.dt
    if g.call_left > 0:
        g.call_left -= dt
        if g.call_left <= 0:
            for h in g.helpers:
                if h["phase"] == "fish":
                    h["phase"] = "leaving"
    elif g.call_cd > 0:
        g.call_cd -= dt
    keep = []
    for h in g.helpers:
        h["flap"] += dt * 14
        if h["phase"] == "in":
            if h["delay"] > 0:
                h["delay"] -= dt
                keep.append(h)
                continue
            dx = h["tx"] - h["x"]
            dy = (WATER - 2) - h["y"]
            d = hypot(dx, dy)
            sp = 130
            if d < sp * dt + 1:
                l = Loon(h["tx"], WATER - 6, 0.95, False)
                l.set_face(h["f"])
                l.hvx = h["f"] * 50
                l.air = helper_air()
                h["loon"] = l
                h["phase"] = "fish"
                splash(h["tx"], 8)
                sfx("splash", 0.4)
            else:
                h["x"] += dx / d * sp * dt
                h["y"] += dy / d * sp * dt * (0.6 if d > 60 else 1.0)
        elif h["phase"] in ("fish", "leaving"):
            l = h["loon"]
            ma = helper_air()
            if h["phase"] == "leaving":
                l.goal = None
                l.drop()
                tx, ty = l.px[0], WATER - 8
                if not l.under and l.py[0] < WATER - 3:
                    h["phase"] = "out"
                    h["x"] = l.px[0]
                    h["y"] = l.py[0]
                    h["f"] = -1 if l.px[0] < W / 2 else 1
                    h["loon"] = None
                    splash(h["x"], 5)
            else:
                tx, ty = ai_target(l, ma, reach_y(ma, helper_speed()))
            if h["loon"]:
                l.update(tx, ty, True, helper_speed(), ma)
        elif h["phase"] == "out":
            h["x"] += h["f"] * 110 * dt
            h["y"] -= 40 * dt
            if h["x"] < -40 or h["x"] > W + 40:
                if all_gone(h):
                    g.call_cd = 6.0
                continue
        keep.append(h)
    g.helpers = keep


def all_gone(h):
    for o in g.helpers:
        if o is not h and not (o["phase"] == "out" and (o["x"] < -40 or o["x"] > W + 40)):
            return False
    return True


# ---------------------------------------------------------------- effects


def popup(x, y, s, col, life):
    g.pops.append([x, y, s, col, life, life])


def splash(x, n):
    for i in range(n):
        g.drops.append([x + rnd(6) - 3, WATER - 1, rnd(60) - 30, -40 - rnd(60), 0.0])
    g.rings.append([x, WATER, 1.2, 1.0])


def update_fx():
    dt = g.dt
    keep = []
    for b in g.bubbles:
        b[1] -= (18 + b[2] * 10) * dt
        b[3] += dt * 6
        if b[1] > WATER + 1:
            keep.append(b)
    g.bubbles = keep[-120:]
    keep = []
    for d in g.drops:
        d[0] += d[2] * dt
        d[1] += d[3] * dt
        d[3] += 260 * dt
        if d[1] < WATER + 1:
            keep.append(d)
    g.drops = keep
    keep = []
    for r in g.rings:
        r[3] += dt
        if r[3] < r[2]:
            keep.append(r)
    g.rings = keep
    keep = []
    for p in g.pops:
        p[1] -= 14 * dt
        p[4] -= dt
        if p[4] > 0:
            keep.append(p)
    g.pops = keep


# ---------------------------------------------------------------- saving


def save_game():
    if TEST:
        return
    save({"v": 2, "points": g.points, "total": g.total, "lv": g.lv, "time": g.played, "day": g.day})


def reset_progress():
    g.points = 0.0
    g.total = 0.0
    g.lv = {}
    g.played = 0.0
    g.day = 0
    g.minnows = 0  # minnows eaten since MINNOW MUNCH, for every 3rd one


def _quit():
    if g.mode in ("play", "dusk", "tree"):
        save_game()


# ---------------------------------------------------------------- game flow


def _init():
    g.time = 0.0
    g.dt = 1 / 60
    g.mode = "title"
    g.cy = 0.0
    g.oy = 0.0
    g.day_t = 0.0
    g.day_pts = -1.0
    g.frenzy_at = -1.0
    g.frenzy_x = 160
    g.sure_end = 0.0
    g.fade = 0.0
    g.end_p = 1.0
    g.hover = None
    reset_progress()
    build_lake()
    build_stars()
    g.loon = Loon(110, WATER - 6, 1.1, True)
    g.loon.air = max_air()
    g.food = []
    g.helpers = []
    g.babies = []
    g.bubbles = []
    g.drops = []
    g.rings = []
    g.pops = []
    g.log = []
    g.spawn_t = 0.0
    g.call_left = 0.0
    g.call_cd = 0.0
    g.calltext = 0.0
    g.told_call = False
    g.frenzy = 0.0
    g.next_frenzy = 80 + rnd(40)
    g.autosave = 30.0
    g.sure = 0.0
    g.tscreen = "press"   # title: "press" (any key), "menu" (start / new game), "lakes" (pick a lake)
    g.fresh = False
    g.lake_sel = 0
    g.save = None if TEST else load()
    if g.save and g.save.get("v", 1) < 2:
        g.save = None  # saves from before days and the tree start over
    g.mx = 160
    g.my = 120
    g.deny = 0.0
    for i in range(8):
        spawn_something()
    if TEST:
        k = TEST[0]
        g.mode = "play"
        if k in ("points", "tree"):
            g.points = TEST[1]
            g.total = TEST[1]
        if k == "tree":
            g.mode = "tree"
            g.day = 3
            g.day_pts = 1240
        if k == "call":
            g.lv["call"] = TEST[1]
            g.points = 0
            call()
        if k in ("auto", "dive", "eco") and len(TEST) > 1:
            g.lv = TEST[1]
        build_lake()
        g.food = []
        for i in range(food_max()):
            spawn_something()
        g.loon.air = max_air()
        if g.mode == "play":
            start_day()


def start(fresh):
    if fresh:
        reset_progress()
    elif g.save:
        g.points = g.save.get("points", 0)
        g.total = g.save.get("total", 0)
        g.lv = {k: v for k, v in g.save.get("lv", {}).items()}
        g.played = g.save.get("time", 0)
        g.day = g.save.get("day", 0)
    build_lake()
    g.loon.air = max_air()
    if fresh:
        start_day()
    else:
        g.mode = "tree"
        g.day_pts = -1.0  # no "day N is over" summary: we're just back
        sfx("buy")


def frenzy_tick():
    dt = g.dt
    if g.frenzy > 0:
        g.frenzy -= dt
        return
    if g.frenzy_at < 0:
        return
    left = g.frenzy_at - g.day_t
    if left < 3:
        # bubbles boil up from the bed where it's going to happen
        if rnd() < dt * 30:
            g.bubbles.append([g.frenzy_x + rnd(16) - 8, bed_y(g.frenzy_x) - 4, rnd(1.5) + 0.8, rnd(6.28)])
    if left <= 0:
        g.frenzy = 12.0
        g.frenzy_at = -1.0
        sfx("frenzy")
        for i in range(2):
            spawn_swimmer("minnow", 8)
        spawn_swimmer("perch", 3)
        popup(160, 90, "FRENZY! POINTS x2", 0xffe14d, 2.5)


def tree_node_at(x, y):
    for k in TREE:
        nx, ny, ps = TREE[k]
        if k != "root" and hypot(x - nx, y - ny) < 10:
            return k
    return None


START_BTN = (240, 204, 76, 30)


def in_start_button():
    x, y, w, h = START_BTN
    return x <= g.mx < x + w and y <= g.my < y + h


def can_buy(u):
    return not upg_locked(u) and lv(u[0]) < u[5] and g.points >= upg_cost(u)


def buy(u):
    g.points -= upg_cost(u)
    g.lv[u[0]] = lv(u[0]) + 1
    sfx("buy")
    k = u[0]
    if k == "lungs":
        g.loon.air = max_air()
    if k in ("drop", "hole"):
        build_lake()
        sfx("frenzy")
        popup(160, g.cy + 90, "THE LAKE GETS DEEPER!", 0xbfe8ff, 3.0)
        for i in range(10):
            spawn_something()
    if k == "baby":
        popup(g.loon.px[0], g.loon.py[0] - 20, "A BABY LOON!", 0xffe0b0, 2.0)
    save_game()


def update_tree():
    g.hover = tree_node_at(g.mx, g.my)
    if keyp("enter") or keyp("space") or (mouse_btnp(0) and in_start_button()):
        start_day()
        return
    if not mouse_btnp(0) or g.hover is None:
        return
    u = UPG_BY[g.hover]
    if upg_locked(u) or lv(u[0]) >= u[5]:
        sfx("deny")
    elif g.points >= upg_cost(u):
        buy(u)
    else:
        g.deny = 0.4
        sfx("deny")


def _update():
    g.mx = mouse_x()
    g.my = mouse_y()
    if TEST and TEST[0] == "eco":
        # economy test: many steps a frame, the AI plays whole days and buys the cheapest things between them
        for i in range(TEST[2]):
            g.dt = 1 / 30
            step()
        return
    g.dt = clamp(dt(), 1 / 1000, 1 / 20)
    step()


def eco_buy():
    best = None
    goal = None
    for u in UPG:
        if u[0] in ("drop", "hole") and not upg_locked(u) and lv(u[0]) == 0:
            goal = u  # saving up for the next depth: only small buys on the way
    for u in UPG:
        if not upg_locked(u) and lv(u[0]) < u[5] and (best is None or upg_cost(u) < upg_cost(best)):
            best = u
    if goal and best is not goal and upg_cost(best) > upg_cost(goal) * 0.05 and g.total > upg_cost(goal) * 0.3:
        best = goal
    if best and g.points >= upg_cost(best):
        if best[0] in ("drop", "hole"):
            print("ECO", best[0], "at", int(g.played / 60), "min", int(g.played) % 60, "s  total", int(g.total))
        buy(best)
        return True
    if int(g.played / 60) != int((g.played - g.dt) / 60) and int(g.played / 60) % 5 == 0:
        print("ECO", int(g.played / 60), "min  total", int(g.total), " lv", g.lv)
    return False


SKY_CY = -136  # the camera after a day: the water's edge near the bottom, the sky (and the upgrade tree) above


def update_cam():
    if g.mode in ("dusk", "tree"):
        g.cy = lerp(g.cy, SKY_CY, min(1.0, 1.6 * g.dt))
        return
    want = clamp(g.loon.py[0] - 110, 0, LAKE.h - H)
    g.cy = lerp(g.cy, want, min(1.0, 5 * g.dt))
    g.cy = clamp(g.cy, min(0.0, g.cy), max(0, LAKE.h - H))


def look_up():
    # 0 when the camera is at the lake as normal, 1 when it's looking up at the sky
    return clamp(-g.cy / -SKY_CY, 0.0, 1.0)


def step():
    g.time += g.dt
    if g.mode == "title":
        update_title()
    elif g.mode == "tree":
        if TEST and TEST[0] in ("auto", "call", "eco"):
            while eco_buy():
                pass
            start_day()
        else:
            update_tree()
    elif g.mode == "dusk":
        g.fade += g.dt / 2.5
        if g.fade >= 1:
            g.mode = "tree"
            g.hover = None
            g.helpers = []
    else:
        g.played += g.dt
        g.day_t += g.dt
        if TEST and TEST[0] == "day":
            g.day_t = TEST[1] * day_len()
        if g.day_t >= day_len():
            end_day()
        elif mouse_btnp(0) and in_end_button():
            if g.sure_end > 0:
                end_day()
            else:
                g.sure_end = 2.5
                sfx("tick")
        if keyp("space") or mouse_btnp(1):
            call()
        g.autosave -= g.dt
        if g.autosave <= 0:
            g.autosave = 30.0
            save_game()
    # the player's loon
    l = g.loon
    quiet = g.mode in ("dusk", "tree", "title")
    if g.mode in ("dusk", "tree"):
        tx = l.px[0] if l.holding() else 160 + 135 * math.sin(g.time * 0.22)
        l.update(tx, WATER - 8, True, 30, max_air())
    elif g.mode == "title":
        tx = l.px[0] if l.holding() else l.px[0] + math.sin(g.time * 0.4) * 30
        l.update(tx, WATER - 8, True, 30, max_air())
    elif TEST and TEST[0] == "path":
        # a figure-eight that dips in and out of the water
        l.update(160 + 100 * math.sin(g.time * 0.7), 95 + 60 * math.sin(g.time * 1.4), True, swim_speed(), max_air())
    elif TEST and TEST[0] in ("auto", "call", "eco", "day"):
        tx, ty = ai_target(l, max_air(), reach_y(max_air(), swim_speed()))
        if g.mode != "play":
            tx, ty = 160 + 135 * math.sin(g.time * 0.22), WATER - 8
        l.update(tx, ty, True, swim_speed(), max_air())
    elif TEST and TEST[0] == "dive":
        # the head sinks slowly toward the deepest floor and back (for looking at the deep)
        l.air = max_air()
        l.update(160 + 40 * math.sin(g.time * 0.5), WATER + (LAKE.floor - WATER) * 0.5 * (1 - math.cos(g.time * 0.35)),
                 True, swim_speed(), max_air())
    else:
        l.update(g.mx, g.my + g.cy, True, swim_speed(), max_air())
    l.idle_tick(quiet)
    update_cam()
    update_helpers()
    update_babies()
    for b in g.babies:
        b.idle_tick(quiet)
    update_food()
    if g.mode == "play":
        check_bites()
        frenzy_tick()
    g.spawn_t -= g.dt
    if g.spawn_t <= 0:
        g.spawn_t = 0.7
        if count_kind("strider") < strider_max() and rnd() < 0.3:
            spawn_strider()
        elif len(g.food) < food_max():
            spawn_something()
    update_fx()
    for c in CLOUDS:
        c[0] += c[2] * 4 * g.dt
        if c[0] > W + 30:
            c[0] = -40
    g.calltext = max(0.0, g.calltext - g.dt)
    g.deny = max(0.0, g.deny - g.dt)
    g.sure = max(0.0, g.sure - g.dt)
    g.sure_end = max(0.0, g.sure_end - g.dt)
    while g.log and g.log[0][0] < g.time - 10:
        g.log.pop(0)


def in_end_button():
    return 256 <= g.mx < 316 and 4 <= g.my < 18


def any_press():
    if mouse_btnp(0) or mouse_btnp(1) or key_chars() != "":
        return True
    for k in ("enter", "space", "escape", "tab", "left", "right", "up", "down"):
        if keyp(k):
            return True
    return False


def title_buttons():
    if g.save and g.save.get("total", 0) > 0:
        return [("CONTINUE", 110, 142, 100, 16), ("NEW GAME", 110, 164, 100, 16)]
    return [("START", 110, 150, 100, 18)]


PLAY_BTN = (10, 206, 82, 20)
BACK_BTN = (98, 206, 44, 20)


def in_box(b):
    return b[0] <= g.mx < b[0] + b[2] and b[1] <= g.my < b[1] + b[3]


def lake_row(i):
    return (8, 44 + i * 18, 134, 15)


def update_title():
    if g.tscreen == "press":
        if any_press():
            g.tscreen = "menu"
            sfx("tick")
        return
    if g.tscreen == "lakes":
        update_lakes()
        return
    if keyp("escape"):
        g.tscreen = "press"
        return
    btns = title_buttons()
    pick = None
    if mouse_btnp(0):
        for name, x, y, w, h in btns:
            if x <= g.mx < x + w and y <= g.my < y + h:
                pick = name
    elif keyp("enter") or keyp("space"):
        pick = btns[0][0]
    if pick is None:
        return
    if pick == "NEW GAME" and g.sure <= 0:
        g.sure = 2.5
        sfx("tick")
        return
    g.fresh = pick != "CONTINUE"
    g.tscreen = "lakes"
    sfx("tick")


def update_lakes():
    if keyp("escape") or keyp("backspace") or (mouse_btnp(0) and in_box(BACK_BTN)):
        g.tscreen = "menu"
        g.sure = 0.0
        return
    if keyp("up"):
        g.lake_sel = max(0, g.lake_sel - 1)
    if keyp("down"):
        g.lake_sel = min(len(LAKES) - 1, g.lake_sel + 1)
    if mouse_btnp(0):
        for i in range(len(LAKES)):
            if in_box(lake_row(i)):
                g.lake_sel = i
                sfx("tick")
        if in_box(PLAY_BTN):
            go_lake()
    elif keyp("enter") or keyp("space"):
        go_lake()


def go_lake():
    if LAKES[g.lake_sel].get("locked"):
        sfx("tick")
        return
    LAKE.name = LAKES[g.lake_sel]["name"]
    g.tscreen = "press"
    start(g.fresh)


# ---------------------------------------------------------------- drawing


def draw_sky():
    p = day_p()
    top, bot = sky_cols(p)
    dark = darkness(p)
    up = look_up()
    # the sky is far away: it's drawn on the screen itself, from the top down to the horizon
    horizon = int(WATER - g.oy)
    for i in range(0, horizon, 4):
        _rect(0, i, W, 4, lerp_col(top, bot, i / horizon))
    # stars come out as it gets dark
    if dark > 0.25:
        k = (dark - 0.25) / 0.75
        for x, y, ph, b in STARS:
            if y < horizon - 10:
                a = int(255 * k * b * (0.7 + 0.3 * math.sin(g.time * 2 + ph)))
                _rect(x, y, 1, 1, fade(a, 0xfff8e0))
    # the sun crosses the sky from sunrise to just after sunset (the water hides it when it's low)
    if p < 0.8:
        s = p / 0.8
        hi = math.sin(math.pi * s)
        sx = 24 + (W - 48) * s
        sy = WATER + 4 - hi * 50
        circ(sx, sy, 14, fade(0x50 * (1 - hi), 0xff9a50))
        circ(sx, sy, 11, lerp_col(0xffb070, 0xfff6c2, hi))
        circ(sx, sy, 8, lerp_col(0xff9050, 0xfff1a0, hi))
    # the moon rises once the sun is down (and sits up in the corner when we look at the sky)
    if p > 0.72:
        m = clamp((p - 0.72) / 0.28, 0, 1)
        mx = lerp(40 + 110 * m, 190, up)
        my = lerp(WATER + 2 - 40 * math.sin(m * math.pi / 2) - g.oy, 32, up)
        _circ(mx, my, 10, 0x20fff8d8)
        _circ(mx, my, 6, 0xf4f0d8)
        _circ(mx + 3, my - 2, 5, lerp_col(top, bot, (my - 2) / horizon))
    cloud = lerp_col(lerp_col(0xffffff, bot, 0.3), 0x2a3460, dark)
    for c in CLOUDS:
        x, y = c[0], c[1] - up * 90
        circ(x, y, 6, cloud)
        circ(x + 7, y - 2, 7, cloud)
        circ(x + 15, y, 5, cloud)
        rect(x, y, 15, 5, cloud)
    shade = 0x0a1a1c
    shore = WATER - 6
    # far hills: they rise up behind the forest as the camera looks up
    rise = -g.cy * 0.55 if g.cy < 0 else 0
    hill = lerp_col(lerp_col(0x7fb0b0, bot, 0.35), 0x141e34, dark)
    for i in range(len(HILLS) - 1):
        x0 = i * 16
        y0 = shore - HILLS[i] - rise
        y1 = shore - HILLS[i + 1] - rise
        tri(x0, y0, x0 + 16, y1, x0, shore, hill)
        tri(x0 + 16, y1, x0 + 16, shore, x0, shore, hill)
    # the middle forest, with cottages in its clearings
    rise = -g.cy * 0.25 if g.cy < 0 else 0
    base = shore - rise
    ground = lerp_col(0x2f6e50, shade, dark * 0.7)
    rect(0, base, W, shore - base + 1, ground)
    m1 = lerp_col(0x3a7a5a, shade, dark * 0.75)
    for x, h in MIDPINES:
        tri(x, base - h, x - 4, base + 1, x + 4, base + 1, m1)
    for x, f in COTTAGES:
        draw_cottage(x, base, f, dark)
    for x, where, when in FIRES:
        if where == "mid":
            draw_fire(x, base, p, when)
    # the shore and its pines
    rect(0, WATER - 6, W, 6, lerp_col(0x3f8f5c, shade, dark * 0.75))
    c1 = lerp_col(0x2c6e4a, shade, dark * 0.8)
    c2 = lerp_col(0x357d52, shade, dark * 0.8)
    for x, h in PINES:
        tri(x, WATER - 5 - h, x - 5, WATER - 4, x + 5, WATER - 4, c1)
        tri(x, WATER - 5 - h * 0.6, x - 4, WATER - 2, x + 4, WATER - 2, c2)
    for x, where, when in FIRES:
        if where == "shore":
            draw_fire(x, WATER - 4, p, when)


def fire_k(p, when):
    # (how many logs are down 0..3, how big the flame is 0..1) at this time of day
    logs = clamp((p - when) / 0.03, 0, 1) * 3
    flame = clamp((p - when - 0.035) / 0.05, 0, 1)
    return logs, flame


def draw_fire(x, base, p, when):
    logs, flame = fire_k(p, when)
    if logs <= 0:
        return
    seed = x * 0.37
    fl = flame * (0.8 + 0.2 * math.sin(g.time * 13 + seed) + 0.1 * math.sin(g.time * 23 + seed * 2))
    if flame > 0:
        # the glow on the ground and trees around it
        for j in range(4):
            circ(x, base - 3, (4 + 3.5 * j) * (0.8 + 0.2 * fl), fade(0x14 * fl, 0xff9a40))
    # the logs, stacked one at a time
    wood = 0x5a3a22
    if logs > 0:
        line(x - 4, base, x + 3, base - 3, wood, 2)
    if logs > 1:
        line(x + 4, base, x - 3, base - 3, wood, 2)
    if logs > 2:
        line(x - 3, base - 1, x + 3, base - 1, 0x4a2e1a, 2)
    if flame <= 0:
        return
    # the flame: three tongues that flicker
    tongues = ((-1.5, 6, 0xff7a24), (1.5, 5, 0xff9a30), (0, 8, 0xffd04a))
    for j in range(3):
        dx, hh, col = tongues[j]
        h = hh * fl * (0.75 + 0.25 * math.sin(g.time * (11 + j * 3) + seed + j))
        lean = math.sin(g.time * 3 + seed + j) * 1.2
        tri(x + dx - 2, base - 1, x + dx + 2, base - 1, x + dx + lean, base - 1 - h, col)
    tri(x - 1, base - 1, x + 1, base - 1, x, base - 1 - 3.5 * fl, 0xfff2b0)
    # sparks drifting up
    for j in range(4):
        t = (g.time * 0.7 + j / 4 + seed) % 1
        sx = x + math.sin(g.time * 2 + j * 1.7 + seed) * 3 * t
        circ(sx, base - 6 - t * 20 * fl, 0.6, fade(0xff * (1 - t) * flame, 0xffc060))


def draw_fire_glints():
    # firelight shimmering on the water under the shore fires
    p = day_p()
    for x, where, when in FIRES:
        if where != "shore":
            continue
        logs, flame = fire_k(p, when)
        if flame <= 0:
            continue
        for j in range(4):
            w = (10 - j * 2) * flame * (0.8 + 0.2 * math.sin(g.time * 7 + j + x))
            rect(x - w / 2 + math.sin(g.time * 3 + j * 1.3) * 1.5, WATER + 1 + j * 2.5, w, 1,
                 fade(0x90 * flame * (1 - j * 0.2), 0xffb050))


def draw_cottage(x, base, f, dark):
    wall = lerp_col(0xc8885a, 0x2a2430, dark * 0.8)
    roof = lerp_col(0x8a3a32, 0x1c1620, dark * 0.8)
    rect(x - 8, base - 9, 16, 9, wall)
    tri(x - 10, base - 9, x + 10, base - 9, x, base - 17, roof)
    # chimney and its smoke
    cx = x + 5 * f
    rect(cx - 1, base - 17, 3, 5, roof)
    for i in range(3):
        t = (g.time * 0.35 + i / 3) % 1
        circ(cx + math.sin(g.time + i * 2) * 2 + t * 6, base - 19 - t * 14, 1.5 + t * 2,
             fade(0x70 * (1 - t), lerp_col(0xe8e8e8, 0x7080a0, dark)))
    # a window that lights up as it gets dark, and a door
    win = lerp_col(0x5a7aa0, 0xffd870, clamp(dark * 1.5, 0, 1))
    rect(x - 5 * f - 2, base - 7, 4, 3, win)
    if dark > 0.4:
        circ(x - 5 * f, base - 5.5, 4, (int(0x30 * dark) << 24) | 0xffd870)
    rect(x + 1 * f - 1, base - 6, 3, 6, roof)


WATER_COLS = ((WATER, 0x40c9d6), (H, 0x1d5f99), (440, 0x113f72), (650, 0x08203f))


def water_col(y):
    for i in range(len(WATER_COLS) - 1):
        y0, c0 = WATER_COLS[i]
        y1, c1 = WATER_COLS[i + 1]
        if y < y1:
            return lerp_col(c0, c1, (y - y0) / (y1 - y0))
    return WATER_COLS[-1][1]


def dark_alpha(y):
    # how much the dark tint covers at this depth (as before down to the old floor, then more)
    if y <= H:
        return 0x18 + 0x60 * (y - WATER) / (H - WATER)
    return min(0xb4, 0x78 + 0x3c * (y - H) / 400)


def view_rows(step):
    # the rows of water that are on screen, in steps (lake coordinates)
    y0 = max(WATER, int(g.cy))
    y0 = WATER + ((y0 - WATER) // step) * step
    return range(y0, min(LAKE.h, int(g.cy) + H + step), step)


def draw_lake_back():
    for i in view_rows(6):
        rect(0, i, W, 6, water_col(i))
    # light rays
    for i in range(4):
        x = 40 + i * 78 + math.sin(g.time * 0.3 + i) * 12
        tri(x - 6, WATER, x + 8, WATER, x + 30 + math.sin(g.time * 0.5 + i * 2) * 10, 200, 0x16ffffff)
    # reeds behind
    for x, h, ph, col in REEDS:
        b = bed_y(x)
        sw = math.sin(g.time * 1.3 + ph) * 4
        line(x, b, x + sw * 0.5, b - h * 0.5, col, 2)
        line(x + sw * 0.5, b - h * 0.5, x + sw, b - h, col, 2)
        circ(x + sw, b - h, 1, col)
    # deep weeds, slow and dark
    for x, h, ph, col in WEEDS:
        b = bed_y(x)
        if not on_screen(b, h + 10):
            continue
        sw = math.sin(g.time * 0.7 + ph) * 5
        line(x, b, x + sw * 0.4, b - h * 0.4, col, 3)
        line(x + sw * 0.4, b - h * 0.4, x + sw * 0.8, b - h * 0.75, col, 2)
        line(x + sw * 0.8, b - h * 0.75, x + sw, b - h, col, 2)
    # lakebed: sand in the shallows, darker mud down deep
    bot = LAKE.h
    for i in range(len(BED) - 1):
        x0 = i * BED_STEP
        x1 = x0 + BED_STEP
        y0 = BED[i]
        y1 = BED[i + 1]
        if min(y0, y1) > g.cy + H:
            continue
        t = clamp((max(y0, y1) - SHALLOW) / 300, 0, 1)
        top = lerp_col(0xd8b26a, 0x6e6450, t)
        under = lerp_col(0xbf9555, 0x50483a, t)
        tri(x0, y0, x1, y1, x0, bot, top)
        tri(x1, y1, x1, bot, x0, bot, top)
        tri(x0, y0 + 4, x1, y1 + 4, x0, bot, under)
        tri(x1, y1 + 4, x1, bot, x0, bot, under)
        if i % 3 == 0:
            rect(x0 + 3, y0 + 8, 2, 1, lerp_col(0xa57e44, 0x403a2e, t))
    for x, r, col in ROCKS:
        b = bed_y(x)
        circ(x, b + 1, r, col)
        circ(x - r * 0.3, b - r * 0.3, r * 0.4, 0xb8bec8)


def draw_lilies():
    for x in LILIES:
        xx = x + math.sin(g.time * 0.6 + x) * 2
        circ(xx, WATER, 5, 0x3fae4c)
        tri(xx, WATER, xx + 5, WATER - 2, xx + 5, WATER + 2, 0x40c9d6)
        if x % 2 == 0:
            circ(xx - 1, WATER - 2, 2, 0xff86c2)
            circ(xx - 1, WATER - 2.5, 1, 0xfff0a0)


def draw_lake_front():
    # deeper = darker, over everything under the waterline
    for i in view_rows(6):
        a = int(dark_alpha(i))
        rect(0, i, W, 6, (a << 24) | (0x0a3866 if i < H else 0x061c38))
    # cattails at the shores, poking out of the water
    for x in CATTAILS:
        b = bed_y(x)
        sw = math.sin(g.time * 1.1 + x) * 1.5
        line(x, b, x + sw, WATER - 22, 0x3c8a3a, 2)
        rect(x + sw - 1, WATER - 28, 3, 7, 0x7a4a26)
        line(x + sw - 3, b, x + sw - 6, WATER - 14, 0x4fae4a, 1)
    # surface line, waves
    for x in range(0, W, 8):
        y0 = WATER + math.sin(g.time * 2 + x * 0.12) * 0.7
        y1 = WATER + math.sin(g.time * 2 + (x + 8) * 0.12) * 0.7
        line(x, y0, x + 8, y1, 0xd8fbff, 1)
    for r in g.rings:
        k = r[3] / r[2]
        w = 4 + k * 22
        c = fade(0xc0 * (1 - k), 0xffffff)
        if r[1] <= WATER + 1:
            rect(r[0] - w, WATER, w * 0.5, 1, c)
            rect(r[0] + w * 0.5, WATER, w * 0.5, 1, c)
        else:
            # the call: rings spreading from the loon
            rr = 6 + k * 50
            for j in range(12):
                a = j * 0.5236
                rect(r[0] + math.cos(a) * rr, r[1] + math.sin(a) * rr * 0.7, 1, 1, c)
    for b in g.bubbles:
        x = b[0] + math.sin(b[3]) * 1.2
        circ(x, b[1], b[2], 0x90d8f6ff)
        rect(x - b[2] * 0.4, b[1] - b[2] * 0.5, 1, 1, 0xffffff)
    for d in g.drops:
        rect(d[0], d[1], 1, 2, 0xd8fbff)


def draw_glows():
    # things that shine through the dark of the deep
    for f in g.food:
        if f["fade"] > 0.5 or f["y"] < SHALLOW or not on_screen(f["y"], 10):
            continue
        k = f["kind"]
        x = f["x"]
        y = f["y"]
        if k == "walleye":
            ex = x + f["dir"] * 5
            circ(ex, y - 0.8, 2.6, 0x38fff0a0)
            circ(ex, y - 0.8, 1.1, 0xfff6c0)
        elif k == "pearl":
            circ(x, y - 4, 6 + math.sin(f["t"] * 3), 0x24ffd8f0)
        elif k == "bpearl":
            circ(x, y - 4, 6 + 1.5 * math.sin(f["t"] * 2), 0x30b890ff)
            if int(f["t"] * 4) % 3 == 0:
                rect(x + math.sin(f["t"] * 11) * 5, y - 5 + math.cos(f["t"] * 7) * 3, 1, 1, 0xe8d8ff)


def draw_world_text():
    for p in g.pops:
        a = min(1.0, p[4] / (p[5] * 0.5))
        col = p[3] if a >= 1 else lerp_col(0x40c9d6, p[3], a)
        w = len(p[2]) * 4
        x = clamp(int(p[0] - w / 2), 2, W - w - 2)
        text(p[2], x + 1, int(p[1]) + 1, 0x0a1a2a, True)
        text(p[2], x, int(p[1]), col, True)
    if g.calltext > 0 and int(g.calltext * 10) % 4 != 0:
        l = g.loon
        text("OOOOO-OOOOOOO", int(l.px[0] - 26), int(l.py[0] - 24), 0xffffff, True)


def draw_hud():
    ui_text(fmt(g.points), 6, 3, 0xffffff)
    if g.cy > 4:
        m = max(0, int((g.loon.py[0] - WATER) / 12))
        text(str(m) + " M DOWN", 7, 30, 0x9fd8ff, True)
    rate = 0.0
    for t, v in g.log:
        rate += v
    rate /= 10
    if rate > 0:
        rs = fmt(rate) if rate >= 10 else str(int(rate * 10) / 10)
        text(rs + " / SEC", 7, 20, lerp_col(0x0a3a5a, 0xbfe0ff, darkness(day_p())), True)
    # the day: which day, how much is left, and the button to end it early
    p = day_p()
    ds = "DAY " + str(g.day)
    text(ds, 252 - len(ds) * 4, 7, lerp_col(0x1a3550, 0xe8f4ff, darkness(p)), True)
    hov = in_end_button()
    sure = g.sure_end > 0
    bg = 0xff9a7a if sure else (0xffffff if hov else 0xe8f7ff)
    rect(256, 4, 60, 14, 0x60000000)
    rect(255, 3, 60, 14, bg)
    label = "SURE?" if sure else "END DAY"
    text(label, 285 - len(label) * 2, 7, 0x1a3550, True)
    # day bar: the sky's colour through the day, and where we are in it
    rect(256, 21, 60, 5, 0x60000000)
    for i in range(20):
        rect(255 + i * 3, 20, 3, 4, sky_cols((i + 0.5) / 20)[1])
    mx = 255 + int(60 * p)
    rect(mx - 1, 18, 3, 8, 0x1a3550)
    rect(mx, 19, 1, 6, 0xffffff)
    # call status
    if lv("call") > 0 or g.told_call:
        if g.helpers and g.call_left > 0:
            s = "LOONS HERE  " + str(int(g.call_left) + 1)
            col = 0xffffff
        elif g.helpers:
            s = "LOONS LEAVING"
            col = 0xc8e8ff
        elif g.call_cd > 0:
            s = "RESTING VOICE  " + str(int(g.call_cd) + 1)
            col = 0xc8e8ff
        else:
            s = "SPACE / RIGHT CLICK: LOON CALL"
            col = 0xffffff
        text(s, 6, 230, col, True)
    elif g.total < 10:
        text("MOUSE DOWN TO DIVE - BITE FOOD WITH YOUR BEAK", 6, 230, 0xffffff, True)
    else:
        text("SPACE / RIGHT CLICK: LOON CALL", 6, 230, 0xffffff, True)
    if g.frenzy > 0:
        ui_ctext("FRENZY x2  " + str(int(g.frenzy) + 1), 24, 0xffe14d, cx=160)


def draw_tree():
    # header: how the day went, and what's in the bank
    if g.day_pts >= 0:
        ui_text("DAY " + str(g.day) + " IS OVER", 6, 4, 0xffffff)
        text("+" + fmt(g.day_pts) + " POINTS TODAY", 7, 18, 0x9fe0ff, True)
    else:
        ui_text("BACK AT THE LAKE", 6, 4, 0xffffff)
    ui_ctext(LAKE.name, 5, 0x9fc3e0, cx=160, small=True)
    bs = fmt(g.points)
    text("BANK", 314 - 16, 5, 0x9fc3e0, True)
    ui_text(bs, 314 - len(bs) * 6, 13, 0xffd94a)
    # branches
    for k in TREE:
        x, y, ps = TREE[k]
        for pk in ps:
            if pk not in TREE:
                continue
            px, py, pps = TREE[pk]
            on = owned(pk)
            line(px, py, x, y, 0xffd94a if on and owned(k) else (0x8fb0d0 if on else 0x2c3c58), 2 if on else 1)
    # the nodes
    for k in TREE:
        x, y, ps = TREE[k]
        u = UPG_BY[k]
        level = lv(k)
        locked = upg_locked(u)
        maxed = level >= u[5]
        afford = not locked and not maxed and g.points >= upg_cost(u)
        hov = g.hover == k
        if maxed:
            ring, fill, namec = 0xffd94a, 0x7a5a10, 0xffd94a
        elif locked:
            ring, fill, namec = 0x34445e, 0x141c2c, 0x4a5a74
        elif afford:
            ring, fill, namec = 0x7dff8a, 0x1f5a3a, 0xffffff
        elif level > 0:
            ring, fill, namec = 0x8fd0ff, 0x1a3a5a, 0xc8dcf0
        else:
            ring, fill, namec = 0x8fa8c0, 0x1a2a40, 0x9fb6c8
        if afford and int(g.time * 3) % 2 == 0:
            circ(x, y, 10, 0x407dff8a)
        circ(x, y, 8 if hov else 7, 0xffffff if hov else ring)
        circ(x, y, 6 if hov else 5.5, fill)
        if level > 0 and not (maxed and u[5] == 1):
            ls = str(level)
            text(ls, x - len(ls) * 2 + 1, y - 2, 0xffffff, True)
        name = u[1]
        text(name, x - len(name) * 2 + 1, y + 11, 0x081428, True)
        text(name, x - len(name) * 2, y + 10, 0xffffff if hov else namec, True)
    # info about the node under the mouse
    rect(4, 204, 232, 30, 0xa0000000)
    if g.hover:
        u = UPG_BY[g.hover]
        level = lv(u[0])
        need = upg_need(u)
        once = u[5] == 1
        top = u[1] + ("" if once else "   LV " + str(level) + " / " + str(u[5]))
        text(top, 9, 209, 0xffffff, True)
        if need:
            text(need, 9, 218, 0x9f8fa0, True)
        else:
            text(u[2], 9, 218, 0xbcd0e0, True)
        if level >= u[5]:
            s, col = ("OWNED" if once else "MAXED"), 0xffd94a
        elif need:
            s, col = "", 0
        else:
            cost = upg_cost(u)
            s = "COST " + fmt(cost)
            col = 0x7dff8a if g.points >= cost else (0xff6060 if g.deny > 0 else 0xff9a7a)
        text(s, 9, 227, col, True)
    else:
        text("POINT AT A CIRCLE TO SEE THE UPGRADE.", 9, 211, 0xbcd0e0, True)
        text("CLICK TO BUY IT. LEFTOVER POINTS STAY IN THE BANK.", 9, 222, 0x8fa8c0, True)
    x, y, w, h = START_BTN
    hov = in_start_button()
    rect(x + 1, y + 1, w, h, 0x60000000)
    rect(x, y, w, h, 0xffd94a if hov else 0xffffff)
    ui_ctext("START DAY " + str(g.day + 1), y + 7, 0x1a3550, cx=x + w // 2, small=True, shadow=False)
    text("SPACE", x + w // 2 - 10, y + 19, 0x5a6a80, True)


def draw_button(label, x, y, w, h, hov):
    rect(x + 1, y + 1, w, h, 0x60000000)
    rect(x, y, w, h, 0xffd94a if hov else 0xffffff)
    ui_ctext(label, y + (h - 7) // 2, 0x1a3550, cx=int(x + w / 2), small=True, shadow=False)


def draw_title():
    if g.tscreen == "lakes":
        draw_lakes()
        return
    rect(0, 0, W, H, 0x30000000)
    ui_title("LOON GAME", 84, 0xffffff)
    if g.tscreen == "press":
        if int(g.time * 1.6) % 2 == 0:
            ui_ctext("PRESS ANY KEY", 150, 0xe8fbff, cx=160, small=True)
        return
    for name, x, y, w, h in title_buttons():
        label = name
        if name == "NEW GAME" and g.sure > 0:
            label = "SURE? CLICK AGAIN"
        draw_button(label, x, y, w, h, x <= g.mx < x + w and y <= g.my < y + h)
    if g.save and g.save.get("total", 0) > 0:
        ui_ctext(fmt(g.save.get("points", 0)) + " points saved", 196, 0xd8f4ff, cx=160, small=True)


def draw_lakes():
    rect(0, 0, W, H, 0xb0081428)
    ui_text("PICK A LAKE", 8, 8, 0xffffff)
    text("NEW GAME" if g.fresh else "CONTINUE", 9, 24, 0x9fc3e0, True)
    # the list
    for i in range(len(LAKES) + LOCKED_LAKES):
        x, y, w, h = lake_row(i)
        if i < len(LAKES):
            sel = i == g.lake_sel
            hov = in_box((x, y, w, h))
            locked = LAKES[i].get("locked")
            rect(x, y, w, h, 0x2a5a80 if sel else (0x1e3c58 if hov else 0x14283c))
            if sel:
                rect(x, y, 2, h, 0xffd94a)
            if locked:
                text(LAKES[i]["name"], x + 7, y + 5, 0x6a7a90, True)
                text("LOCKED", x + w - 30, y + 5, 0x8a6a50, True)
            else:
                text(LAKES[i]["name"], x + 7, y + 5, 0xffffff if sel else 0xbcd0e0, True)
        else:
            rect(x, y, w, h, 0x0e1a28)
            text("? ? ?", x + 7, y + 5, 0x3a4a60, True)
    lk = LAKES[g.lake_sel]
    by = 44 + (len(LAKES) + LOCKED_LAKES) * 18 + 8
    for j in range(len(lk["blurb"])):
        text(lk["blurb"][j], 9, by + j * 9, 0x8fa8c0, True)
    if lk.get("locked"):
        x, y, w, h = PLAY_BTN
        rect(x, y, w, h, 0x34445e)
        ui_ctext("LOCKED", y + (h - 7) // 2, 0x8a9ab0, cx=x + w // 2, small=True, shadow=False)
    else:
        draw_button("PLAY", PLAY_BTN[0], PLAY_BTN[1], PLAY_BTN[2], PLAY_BTN[3], in_box(PLAY_BTN))
    draw_button("BACK", BACK_BTN[0], BACK_BTN[1], BACK_BTN[2], BACK_BTN[3], in_box(BACK_BTN))
    draw_lake_map(lk, 151, 34)


def draw_lake_map(lk, ox, oy):
    # the chart on a sheet of paper, like the map in Outbreak
    mw = 160
    mh = 150
    sx = ox - 5
    sy = oy - 16
    sw = mw + 10
    sh = mh + 34
    rect(sx + 3, sy + 4, sw, sh, 0x60000000)
    rect(sx, sy, sw, sh, 0xb8aa86)
    rect(sx + 1, sy + 1, sw - 2, sh - 2, 0xe2d8ba)
    text(lk["name"], sx + sw // 2 - len(lk["name"]) * 2, sy + 5, 0x4a3820, True)
    image(lk["map"], ox, oy)
    rect(ox - 1, oy - 1, mw + 2, 1, 0x8a7a5a)
    rect(ox - 1, oy + mh, mw + 2, 1, 0x8a7a5a)
    rect(ox - 1, oy, 1, mh, 0x8a7a5a)
    rect(ox + mw, oy, 1, mh, 0x8a7a5a)
    # towns: a dot and the name on a paper-coloured halo
    for name, x, y in lk["labels"]:
        w = len(name) * 4 + 2
        if not (0 <= x < mw and 0 <= y < mh):
            # off the map: "TO MINDEN" at the edge, with an arrow toward it
            name = "TO " + name
            w = len(name) * 4 + 2
            ex = clamp(x, 6, mw - 6)
            ey = clamp(y, 6, mh - 6)
            ax = ox + ex
            ay = oy + ey
            if y >= mh:
                tri(ax - 3, ay - 1, ax + 3, ay - 1, ax, ay + 3, 0x4a3820)
                ly = ay - 10
            elif y < 0:
                tri(ax - 3, ay + 1, ax + 3, ay + 1, ax, ay - 3, 0x4a3820)
                ly = ay + 4
            else:
                ly = ay - 3
            lx = clamp(ax - w // 2, ox + 1, ox + mw - w - 1)
            rect(lx, ly, w, 7, 0xb0e8dfc4)
            text(name, lx + 1, ly + 1, 0x4a3820, True)
            continue
        rect(ox + x - 1, oy + y - 1, 3, 3, 0x4a3820)
        lx = clamp(ox + x - w // 2, ox + 1, ox + mw - w - 1)
        ly = oy + y + 3 if y < mh - 12 else oy + y - 10
        rect(lx, ly, w, 7, 0xb0e8dfc4)
        text(name, lx + 1, ly + 1, 0x4a3820, True)
    # you: a loon bobbing out in the deep water
    x, y = lk["you"]
    lx = ox + x
    ly = oy + y + math.sin(g.time * 2) * 0.6
    if int(g.time * 2) % 2 == 0:
        circ(lx, ly, 5, 0x60ffffff)
    rect(lx - 2, ly - 1, 4, 2, BLACK)
    rect(lx + 2, ly - 2, 2, 2, BLACK)
    rect(lx - 1, ly - 1, 1, 1, WHITE)
    # compass, top right
    cx = ox + mw - 12
    cy = oy + 19
    rect(cx - 8, cy - 16, 17, 26, 0xc0e8dfc4)
    text("N", cx - 1, cy - 14, 0x8a2010, True)
    tri(cx, cy - 7, cx - 3, cy + 1, cx + 3, cy + 1, 0x8a2010)
    tri(cx, cy + 8, cx - 3, cy + 1, cx + 3, cy + 1, 0x4a3820)
    # a scale bar: the longest round distance that fits
    km = 5
    for k in (5, 2, 1, 0.5):
        km = k
        if k / lk["km"] <= 50:
            break
    bar = int(km / lk["km"])
    sc = (str(km) if km >= 1 else "500 M").replace(".0", "") + (" KM" if km >= 1 else "")
    bx = ox + 5
    by = oy + 10
    rect(bx - 2, by - 7, bar + 8 + len(sc) * 4, 11, 0xb0e8dfc4)
    rect(bx, by, bar, 2, 0x4a3820)
    rect(bx, by - 3, 1, 5, 0x4a3820)
    rect(bx + bar - 1, by - 3, 1, 5, 0x4a3820)
    text(sc, bx + bar + 3, by - 4, 0x4a3820, True)
    s = "(C) OPENSTREETMAP CONTRIBUTORS"
    text(s, sx + sw // 2 - len(s) * 2, oy + mh + 6, 0x6a5a40, True)
    # creases where it folds
    rect(sx + sw // 2, sy + 1, 1, sh - 2, 0x30000000)
    rect(sx + 1, sy + sh // 2, sw - 2, 1, 0x30000000)


def _draw():
    cls(water_col(g.cy + H / 2))
    g.oy = int(g.cy + 0.5)  # whole pixels, so the strips of water don't overlap
    if g.cy < WATER:
        draw_sky()
    draw_lake_back()
    draw_lilies()
    # dawn, sunset and night tint the lake (under the loons and food, so they stay easy to see)
    tc, ta = lake_tint(day_p())
    if ta > 0:
        rect(0, max(WATER, g.oy), W, H, (ta << 24) | tc)
    draw_fire_glints()
    for f in g.food:
        if not f["held"] and on_screen(f["y"], 30):
            draw_food(f)
    for h in g.helpers:
        if h["loon"]:
            h["loon"].draw()
        elif h["phase"] in ("in", "out") and not (h["phase"] == "in" and h["delay"] > 0):
            draw_flier(h["x"], h["y"], h["f"], h["flap"], 0.85)
    for b in g.babies:
        b.draw()
    g.loon.draw()
    draw_lake_front()
    draw_glows()
    g.loon.draw_air()
    draw_world_text()
    g.oy = 0.0
    if g.mode == "title":
        draw_title()
        return
    if g.mode == "tree":
        draw_tree()
        return
    if g.mode == "dusk":
        return
    draw_hud()
    # where the head is headed
    circ(g.mx, g.my, 2.5, 0x80ffffff)
    rect(g.mx, g.my, 1, 1, 0x1a3550)
