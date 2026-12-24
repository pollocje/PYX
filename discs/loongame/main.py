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
g.lake = 0
g.stats_tab = 0
g.loon = None
g.helpers = []
g.babies = []
g.relics = []
g.bless = None
g.bless_t = 0.0
g.idle = False
g.was_idle = False
g.auto_day = False
g.auto_cd = 0.0
g.tube = None
g.gfeathers = 0
g.seasons = 0
g.meta = {}
g.show_migrate = False
g.sure_mig = 0.0

# The lake can be taller than the screen: everything is drawn in lake coordinates and these
# shift it up by g.oy (the camera's scroll while drawing the world, 0 for the HUD).
_rect = rect
_circ = circ
_line = line
_tri = tri
_text = text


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


def fmt_gain(v):
    if v >= 0.95:
        return fmt(max(1, int(v + 0.5)))
    return "0." + str(max(1, int(v * 10 + 0.5)))


def fmt_time(sec):
    s = max(0, int(sec))
    h = s // 3600
    m = (s % 3600) // 60
    s = s % 60
    ms = ("0" if m < 10 else "") + str(m)
    ss = ("0" if s < 10 else "") + str(s)
    if h > 0:
        return str(h) + ":" + ms + ":" + ss
    return str(m) + ":" + ss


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
BOATHOUSES = ((58, 1), (250, -1))  # Lake Muskoka waterfront boathouses: x, dock side
# campfires that get built and lit as night falls: x, on the shore or by the cottages ("mid"), when (day fraction)
FIRES = ((112, "shore", 0.70), (84, "mid", 0.725), (198, "shore", 0.75))
MUSKOKA_FIRES = ((158, "shore", 0.70), (206, "shore", 0.75))
CLOUDS = []
WEEDS = []
SHORE_ROCKS = []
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
    {"name": "LAKE MUSKOKA", "unlock_hint": "UNLOCK AFTER THE DEEP HOLE.",
     "blurb": ("CLEAR AND COLD.", "HOME TO JUSTIN BIEBER."),
     "map": "map_muskoka", "km": 0.149,
     "labels": (("BALA", 17, 69), ("TORRANCE", 42, 86), ("GRAVENHURST", 146, 144)),
     "you": (129, 100)},
]
LOCKED_LAKES = 1  # "???" rows under the real lakes, for the ones still to come
LAKE.h = H        # how tall the whole lake world is (the view scrolls when it's taller than the screen)
LAKE.floor = 214  # the deepest floor


def is_muskoka():
    return g.lake == 1


def lake_unlocked(i, lvs=None):
    if i == 0:
        return True
    if lvs is None:
        lvs = g.lv
    if i == 1:
        return lvs.get("muskoka", 0) > 0
    return False


def title_lake_unlocked(i):
    if i == 0:
        return True
    if g.fresh or not g.save:
        return False
    return lake_unlocked(i, g.save.get("lv", {}))


def smooth(t):
    t = clamp(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def depth(lake_idx=None, lvs=None):
    if lake_idx is None:
        lake_idx = g.lake
    if lvs is None:
        lvs = g.lv
    if lake_idx == 1:
        return lvs.get("musk_drop", 0) + lvs.get("musk_hole", 0)
    return lvs.get("drop", 0) + lvs.get("hole", 0)


def build_lake():
    d = depth()
    musk = is_muskoka()
    BED.clear()
    for i in range(W // BED_STEP + 2):
        x = i * BED_STEP
        if musk:
            # Canadian Shield: rolling granite floor spanning the full width at every depth
            h = 212 + 8 * math.sin(x * 0.029 + 0.5) + 6 * math.sin(x * 0.071 + 1.8) + 2.5 * math.sin(x * 0.17)
            if d == 0:
                edge = min(x, W - x)
                if edge < 36:
                    h -= (36 - edge) * 0.32
            if d >= 1:
                h += 228 + 8 * math.sin(x * 0.055 + 0.7) + 4 * math.sin(x * 0.12)
            if d >= 2:
                h += 232 + 7 * math.sin(x * 0.065 + 2.1) + 4 * math.sin(x * 0.14 + 0.6)
        else:
            h = 208 + 9 * math.sin(x * 0.021 + 1.3) + 5 * math.sin(x * 0.057 + 0.4) + 2 * math.sin(x * 0.19)
            if d == 0:
                edge = min(x, W - x)
                if edge < 36:
                    h -= (36 - edge) * 0.28
            if d >= 1:
                h += 215 + 6 * math.sin(x * 0.05 + 0.4) + 3.5 * math.sin(x * 0.11)
            if d >= 2:
                h += 200 + 6 * math.sin(x * 0.06 + 1.2) + 3.5 * math.sin(x * 0.13 + 0.8)
        BED.append(h)
    LAKE.floor = max(BED)
    LAKE.h = H if d == 0 else int(LAKE.floor) + 26
    REEDS.clear()
    if musk:
        for i in range(9):
            x = 16 + i * 34 + 6 * math.sin(i * 2.3)
            if bed_y(x) < SHALLOW:
                REEDS.append((x, 20 + 20 * abs(math.sin(i * 1.7)), i * 0.9, 0x2c7858 if i % 2 else 0x205e4c))
    else:
        for i in range(16):
            x = 12 + i * 19 + 7 * math.sin(i * 2.7)
            if bed_y(x) < SHALLOW:
                REEDS.append((x, 28 + 26 * abs(math.sin(i * 1.9)), i * 0.9, 0x4fbf5a if i % 3 else 0x2f9a48))
    WEEDS.clear()
    for i in range(18):
        x = 12 + i * 17 + 5 * math.sin(i * 3.3)
        if bed_y(x) > SHALLOW + 40:
            if musk:
                WEEDS.append((x, 18 + 30 * abs(math.sin(i * 2.1)), i * 1.3, 0x1a4c56 if i % 2 else 0x123846))
            else:
                WEEDS.append((x, 20 + 34 * abs(math.sin(i * 2.1)), i * 1.3, 0x245c4a if i % 2 else 0x1c4a44))
    ROCKS.clear()
    if musk:
        if d == 0:
            for i in range(13):
                x = 14 + i * 24 + 8 * math.sin(i * 2.9)
                ROCKS.append((x, 5 + 4 * abs(math.sin(i * 1.4)), 0x9c8b86 if i % 3 == 0 else (0x7a747c if i % 3 == 1 else 0x626876)))
        else:
            for i in range(12):
                x = 14 + i * 26 + 6 * math.sin(i * 2.2)
                ROCKS.append((x, 6 + 3.5 * abs(math.sin(i * 1.7)), 0x4e5666 if i % 2 else 0x3e4656))
    else:
        if d == 0:
            for i in range(9):
                x = 20 + i * 36 + 10 * math.sin(i * 3.1)
                ROCKS.append((x, 4 + 3 * abs(math.sin(i * 1.3)), 0x7f8796 if i % 2 else 0x9aa0ad))
        else:
            for i in range(10):
                x = 16 + i * 30 + 6 * math.sin(i * 2.2)
                ROCKS.append((x, 5 + 3 * abs(math.sin(i * 1.7)), 0x4c5464 if i % 2 else 0x5c6474))
    LILIES.clear()
    if musk:
        for x in (114, 126):
            LILIES.append(x)
    else:
        for x in (34, 51, 248, 271, 290):
            LILIES.append(x)
    CATTAILS.clear()
    SHORE_ROCKS.clear()
    if musk:
        # weathered Canadian Shield whaleback granite boulders at the water's edge
        for r in ((6, 9, 5), (17, 6, 3.5), (144, 7, 3.5), (156, 10, 4.5), (299, 7, 4), (312, 10, 5.5)):
            SHORE_ROCKS.append(r)
    else:
        for x in (4, 9, 15, 304, 310, 316):
            CATTAILS.append(x)
    PINES.clear()
    x = -6
    i = 0
    while x < W + 10:
        if musk and (36 < x < 84 or 224 < x < 274):
            x += 8
            i += 1
            continue
        PINES.append((x, (12 + 10 * abs(math.sin(i * 1.9)) + 4 * math.sin(i * 0.6)) if musk else
                      (10 + 9 * abs(math.sin(i * 1.7)) + 4 * math.sin(i * 0.5))))
        x += (8 + 5 * abs(math.sin(i * 2.1))) if musk else (7 + 4 * abs(math.sin(i * 2.3)))
        i += 1
    MIDPINES.clear()
    x = -4
    i = 0
    while x < W + 10:
        MIDPINES.append((x, (11 + 10 * abs(math.sin(i * 2.2 + 0.5)) + 3 * math.sin(i * 0.8)) if musk else
                         (9 + 9 * abs(math.sin(i * 2.1 + 0.7)) + 3 * math.sin(i * 0.9))))
        x += 5 + 3 * abs(math.sin(i * 1.3))
        if not musk and (52 < x < 80 or 224 < x < 252):
            x += 22  # clearings for the cottages
        i += 1
    HILLS.clear()
    for i in range(W // 16 + 2):
        x = i * 16
        if musk:
            HILLS.append(28 + 15 * math.sin(x * 0.021 + 1.4) + 8 * math.sin(x * 0.052 + 0.3) + 4 * math.sin(x * 0.13))
        else:
            HILLS.append(22 + 12 * math.sin(x * 0.017 + 0.6) + 7 * math.sin(x * 0.043 + 2.0) + 3 * math.sin(x * 0.11))
    CLOUDS.clear()
    for i in range(4):
        CLOUDS.append([i * 90 + 20, 10 + 9 * (i % 2), 0.4 + 0.3 * (i % 3)])


def set_lake(idx, respawn=True):
    g.lake = idx
    LAKE.name = LAKES[idx]["name"]
    build_lake()
    if respawn:
        if g.loon:
            g.loon.drop()
        for h in g.helpers:
            if h["loon"]:
                h["loon"].drop()
        for b in g.babies:
            b.drop()
        g.food = []
        g.boat = None
        g.boat_banner = 0.0
        for i in range(food_max()):
            spawn_something()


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
    if g.mode in ("tree", "travel"):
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
    clear_helpers()
    g.call_left = 0.0
    g.call_cd = 0.0
    g.loon.air = max_air()
    g.loon.reset_idle()
    for b in g.babies:
        b.reset_idle()
        b.ride_cd = 0.5 + rnd(0.5)
    g.frenzy = 0.0
    # about half the days get a frenzy, somewhere in the daylight
    g.frenzy_at = day_len() * (0.22 + rnd(0.4)) if rnd() < 0.5 else -1.0
    g.frenzy_x = 40 + rnd(W - 80)
    g.hatch = 0.0
    # ~65% of days get a mayfly/midge hatch above the waterline once WATER DASH is unlocked
    g.hatch_at = -1.0
    if lv("dash") > 0 and rnd() < 0.65:
        ht = day_len() * (0.18 + rnd(0.44))
        if g.frenzy_at > 0 and abs(ht - g.frenzy_at) < 16:
            ht = g.frenzy_at + (18 if g.frenzy_at < day_len() * 0.42 else -18)
        g.hatch_at = clamp(ht, 9.0, day_len() * 0.66)
    g.hatch_x = 64 + rnd(W - 128)
    g.hatch_spawn = 0.0
    g.boat = None
    g.boat_banner = 0.0
    # rare (~20% of days): a fishing boat putters by and dumps a big pack of worms!
    g.boat_at = -1.0
    if rnd() < 0.20:
        bt = day_len() * (0.20 + rnd(0.42))
        if g.frenzy_at > 0 and abs(bt - g.frenzy_at) < 14:
            bt = g.frenzy_at + (16 if g.frenzy_at < day_len() * 0.42 else -16)
        if g.hatch_at > 0 and abs(bt - g.hatch_at) < 14:
            bt = g.hatch_at + (16 if g.hatch_at < day_len() * 0.42 else -16)
        g.boat_at = clamp(bt, 8.0, day_len() * 0.64)
    g.dash_cd = 0.0
    g.chain = 0
    g.surf_t = 0.0
    g.dive_pts = 0.0
    g.dive_carried = False
    g.idle = bool(g.auto_day and g.was_idle)
    g.idle_t = IDLE_DELAY if g.idle else 0.0
    g.was_idle = False
    g.auto_cd = 0.0
    g.last_mx = g.mx
    g.last_my = g.my
    g.loon.rest = False
    g.loon.goal = None
    g.tube = None
    g.travel = None
    g.bless = None
    g.bless_t = 0.0
    # schedule Storybook Rainbow Fish appearances for the day
    g.rainbow_ats = []
    sc = lv("scales")
    ml = mlv("m_luck")
    c1 = 1.0 if sc >= 2 else min(1.0, (0.80 if sc == 1 else (0.55 if lv("lake") >= 1 else 0.30)) + 0.08 * ml)
    if rnd() < c1:
        t1 = day_len() * (0.18 + rnd(0.36))
        g.rainbow_ats.append(t1)
        c2 = 1.0 if sc >= 5 else min(1.0, (0.75 if sc == 4 else (0.45 if sc == 3 else 0.0)) + 0.08 * ml)
        if rnd() < c2:
            t2 = clamp(t1 + 16.0 + rnd(12.0), t1 + 14.0, day_len() * 0.70)
            if t2 < day_len() * 0.72:
                g.rainbow_ats.append(t2)
    # rare sunken cottage treasure roll (~11% base, up to ~22% with Lucky Waters, +Shiny Waters)
    g.relic_at = -1.0
    if eligible_relics() and rnd() < min(0.35, 0.11 + 0.011 * lv("luck") + 0.025 * ml):
        g.relic_at = day_len() * (0.05 + rnd(0.22))
    g.show_stats = False
    g.show_migrate = False
    g.sure_end = 0.0
    sfx("splash")
    save_game()


def end_day():
    g.was_idle = g.idle
    g.end_p = day_p()
    g.mode = "dusk"
    g.fade = 0.0
    g.frenzy = 0.0
    g.hatch = 0.0
    g.boat = None
    g.boat_banner = 0.0
    g.chain = 0
    g.dive_pts = 0.0
    g.dive_carried = False
    g.idle = False
    g.idle_t = 0.0
    g.auto_cd = 3.5 if g.auto_day else 0.0
    g.tube = None
    g.travel = None
    g.bless = None
    g.bless_t = 0.0
    g.rainbow_ats = []
    g.relic_at = -1.0
    g.food = [f for f in g.food if f["kind"] not in ("rainbow", "relic")]
    g.loon.rest = False
    g.loon.goal = None
    g.show_stats = False
    g.show_migrate = False
    g.sure_end = 0.0
    if int(g.day_pts) > g.stats["best_day"]:
        g.stats["best_day"] = int(g.day_pts)
    g.loon.reset_idle()
    for b in g.babies:
        b.reset_idle()
        b.ride_cd = 0.5 + rnd(0.5)
    sfx("call")
    save_game()


# ---------------------------------------------------------------- upgrades

UPG = [
    # key, name, description, base cost, growth, max level, (old panel tab, unused)
    ("days", "LONGER DAYS", "+10 SEC OF DAYLIGHT", 40, 1.7, 12, 0),
    ("chain", "GULP CHAIN", "+25% PER BITE IN ONE BREATH", 200, 1, 1, 0),
    ("lungs", "BIG LUNGS", "+2 SEC OF AIR", 15, 1.55, 25, 0),
    ("idle", "IDLE LOON", "+2% IDLE POINTS", 80, 1.35, 45, 0),
    ("flip", "FLIPPERS", "SWIM FASTER", 20, 1.6, 12, 0),
    ("beak", "LONG BEAK", "BIGGER BITE", 30, 1.7, 8, 0),
    ("tasty", "TASTY FOOD", "x1.25 POINTS FOR EVERYTHING", 60, 1.6, 25, 0),
    ("minnow", "MINNOW MUNCH", "EVERY 3RD MINNOW IS WORTH x2", 300, 1, 1, 0),
    ("dash", "WATER DASH", "SPACE TO DASH + LEAP FOR MAYFLIES", 500, 1, 1, 0),
    ("shuck", "SHUCKER", "PRY SHELLS 2x FASTER + 1.5x VALUE", 350, 1, 1, 0),
    ("neck", "STRONG NECK", "FULL SPEED CARRY + GULP FISH ON WAY UP", 900, 1, 1, 0),
    ("call", "LOON CALL", "ONE MORE LOON ANSWERS", 100, 2.2, 8, 1),
    ("echo", "ECHO", "LOONS STAY 10 SEC LONGER", 150, 1.9, 10, 1),
    ("school", "LOON SCHOOL", "HELPERS SWIM FASTER, LONGER", 200, 1.8, 10, 1),
    ("baby", "BABY LOON", "A CHICK THAT ALWAYS FISHES", 800, 7.5, 3, 1),
    ("dive", "DIVE LESSONS", "BABIES DIVE DEEPER", 300, 1.8, 12, 1),
    ("blungs", "BABY LUNGS", "BABIES STAY UNDER LONGER", 250, 1.7, 12, 1),
    ("grow", "GROWING UP", "BABIES FASTER, EAT BIGGER FOOD", 500, 2.6, 6, 1),
    ("ride", "PIGGYBACK", "CARRY CHICKS + FEED FOR BONUS & ZOOMIES", 1200, 1, 1, 1),
    ("lake", "HEALTHY LAKE", "MORE FOOD + UNLOCKS NEW SPECIES", 25, 1.6, 15, 2),
    ("luck", "LUCKY WATERS", "MORE GOLDEN PERCH + PEARLS", 120, 1.8, 10, 2),
    ("scales", "SHINY SCALES", "MORE RAINBOW FISH + STRONGER SPIN BONUSES", 250, 2.6, 5, 2),
    ("drop", "THE DROP-OFF", "THE LAKE GOES DEEPER. NEW FISH", 5000, 1, 1, 2),
    ("feast", "DEEP FEAST", "x2 POINTS FOR EVERYTHING", 15000, 1, 1, 2),
    ("hole", "THE DEEP HOLE", "EVEN DEEPER. DARK DOWN THERE", 250000, 1, 1, 2),
    ("muskoka", "LAKE MUSKOKA", "CLEAR COLD LAKE. TROPHY FISH + BIG POINTS", 1000000, 1, 1, 2),
]


MUSKOKA_DEPTH_COST = {"drop": 1500000, "hole": 5000000}


def lv(k):
    return g.lv.get(k, 0)


def upg_key(k):
    if is_muskoka() and k in ("drop", "hole"):
        return "musk_" + k
    return k


def upg_lv(k):
    return lv(upg_key(k))


def upg_cost(u):
    k = u[0]
    if is_muskoka() and k in MUSKOKA_DEPTH_COST:
        return MUSKOKA_DEPTH_COST[k]
    return int(u[3] * (u[4] ** upg_lv(k)))


# The upgrade tree: where each upgrade sits on the tree screen and what it hangs off.
# It grows from HEALTHY LAKE at the bottom, upward. An upgrade can be bought once any of its
# parents is owned ("root" is the start: always owned, not drawn).
TREE = {
    "lake": (160, 178, ("root",)),
    # left: the loon itself
    "lungs": (80, 150, ("lake",)),
    "idle": (30, 150, ("lungs",)),
    "flip": (30, 122, ("lungs",)),
    "beak": (90, 122, ("lungs",)),
    "days": (26, 94, ("flip",)),
    "chain": (30, 66, ("days",)),
    "tasty": (74, 94, ("beak",)),
    "minnow": (80, 66, ("tasty",)),
    "dash": (80, 38, ("minnow",)),
    "shuck": (134, 66, ("tasty",)),
    "neck": (134, 38, ("shuck",)),
    # middle: the lake
    "luck": (134, 150, ("lake",)),
    "scales": (192, 150, ("luck",)),
    "drop": (160, 122, ("luck",)),
    "feast": (122, 94, ("drop",)),
    "hole": (176, 94, ("drop",)),
    "muskoka": (184, 66, ("hole",)),
    # right: the family
    "call": (248, 150, ("lake",)),
    "echo": (222, 122, ("call",)),
    "school": (230, 94, ("echo",)),
    "baby": (282, 122, ("call",)),
    "dive": (284, 94, ("baby",)),
    "blungs": (290, 66, ("dive",)),
    "grow": (240, 66, ("dive",)),
    "ride": (265, 38, ("grow", "blungs")),
}
UPG_BY = {}
for _u in UPG:
    UPG_BY[_u[0]] = _u


def owned(k):
    return k == "root" or upg_lv(k) > 0


def upg_need(u):
    # why an upgrade can't be bought yet (None = it can)
    if upg_lv(u[0]) > 0:
        return None
    if u[0] == "feast" and (lv("drop") > 0 or lv("musk_drop") > 0):
        return None
    parents = TREE[u[0]][2]
    for k in parents:
        if owned(k):
            return None
    return "NEEDS " + UPG_BY[parents[0]][1]


def upg_locked(u):
    return upg_need(u) is not None


# Rare sunken cottage treasures (one-time permanent passive relics)
RELICS = (
    # key, name, bonus text, zone, min_depth, muskoka_only, location hint
    ("bobber",  "VINTAGE BOBBER", "+15% SWIM SPEED",        "shallow", 0, False, "SHALLOWS"),
    ("spoon",   "KAWARTHA SPOON", "+15% ALL POINTS",        "shallow", 0, False, "SHALLOWS"),
    ("lure",    "BRASS LURE",     "+20% BIG FISH VALUE",    "mid",     1, False, "THE DROP-OFF"),
    ("compass", "BRASS COMPASS",  "+3 SEC MAX AIR",         "mid",     1, False, "THE DROP-OFF"),
    ("lantern", "SUNKEN LANTERN", "+25% SHELL & PEARL PTS", "deep",    2, False, "THE DEEP HOLE"),
    ("paddle",  "CEDAR PADDLE",   "+20% PTS & +5s SPINS",   "deep",    2, True,  "LAKE MUSKOKA"),
)
RELIC_BY = {}
for _r in RELICS:
    RELIC_BY[_r[0]] = _r

# Cottagecore spinning tube bonuses triggered by eating a Rainbow Fish
TUBE_BONUSES = (
    # key, label, desc, stave_rgb, hi_rgb
    ("air",    "ENDLESS BREATH", "UNLIMITED AIR UNDERWATER!",   0x3b8ea2, 0x8ef2ff),
    ("x2",     "DOUBLE POINTS",  "ALL CATCHES MULTIPLIED!",     0xb88628, 0xffe880),
    ("small",  "MINNOW BONANZA", "MINNOWS & SMELT MEGA BONUS!", 0x3f8454, 0x8effa0),
    ("big",    "TROPHY BOUNTY",  "BIG FISH MEGA BONUS!",        0xa84e36, 0xffb894),
    ("pearls", "PEARL TIDE",     "TREASURE SPAWN + SHELLS x2!", 0x7d4c7c, 0xf2b8ff),
    ("turbo",  "TURBO FLIPPERS", "SUPER SPEED + HUGE BITE!",    0xb45266, 0xffa8bc),
    ("flock",  "FLOCK BLESSING", "FREE TURBO LOON CALL!",       0x3b688e, 0xa8dcff),
)
TUBE_BY = {}
for _b in TUBE_BONUSES:
    TUBE_BY[_b[0]] = _b


# Permanent Spring perks bought with Golden Feathers after Migrating South
META_UPG = (
    # key, name, desc, base_cost, step_or_growth, is_mult, max_lv
    ("m_mult",  "GOLDEN PLUMAGE", "x1.5 BASE POINTS FOREVER",           2, 2,   False, 20),
    ("m_depth", "DEEP MEMORY",    "START WITH DROP-OFF / DEEP HOLE",    3, 2.0, True,  2),
    ("m_chick", "SPRING FLOCK",   "START EACH SEASON WITH +1 CHICK",    2, 2.0, True,  3),
    ("m_speed", "SWIFT WINGS",    "+15% SWIM SPEED & +2s AIR",          2, 2,   False, 5),
    ("m_idle",  "AUTUMN CRUISE",  "+10% BASE IDLE POINTS",              2, 2,   False, 5),
    ("m_luck",  "SHINY WATERS",   "MORE RARE FINDS & +3s SPINS",        3, 3,   False, 5),
    ("m_bank",  "NEST EGG",       "START SEASONS WITH BONUS BANK",      1, 2,   False, 5),
    ("m_musk",  "MUSKOKA HOMING", "START WITH LAKE MUSKOKA UNLOCKED",  12, 1,   False, 1),
)
META_BY = {}
for _m in META_UPG:
    META_BY[_m[0]] = _m
NEST_EGG = (0, 500, 2500, 10000, 40000, 150000)
MIGRATE_MIN = 2000000


def mlv(k):
    return g.meta.get(k, 0)


def meta_cost(u):
    l = mlv(u[0])
    if u[5]:
        return int(u[3] * (u[4] ** l))
    return int(u[3] + u[4] * l)


def pending_feathers():
    if lv("muskoka") <= 0 or g.total < MIGRATE_MIN:
        return 0
    return max(1, int(2.5 * ((g.total / 1000000.0) ** 0.55)))


def can_show_migrate():
    return lv("muskoka") > 0 or g.seasons > 0 or g.gfeathers > 0


def apply_meta_starts():
    changed_lake = False
    dm = mlv("m_depth")
    if dm >= 1:
        g.lv["lake"] = max(lv("lake"), 1)
        g.lv["luck"] = max(lv("luck"), 1)
        if lv("drop") < 1:
            g.lv["drop"] = 1
            changed_lake = True
    if dm >= 2:
        g.lv["lake"] = max(lv("lake"), 5)
        if lv("hole") < 1:
            g.lv["hole"] = 1
            changed_lake = True
    ch = mlv("m_chick")
    if ch >= 1:
        g.lv["lake"] = max(lv("lake"), 1)
        g.lv["call"] = max(lv("call"), 1)
        g.lv["baby"] = max(lv("baby"), ch)
        g.lv["grow"] = max(lv("grow"), ch)
    if mlv("m_musk") >= 1:
        g.lv["lake"] = max(lv("lake"), 5)
        g.lv["luck"] = max(lv("luck"), 1)
        g.lv["drop"] = max(lv("drop"), 1)
        g.lv["hole"] = max(lv("hole"), 1)
        if lv("muskoka") < 1:
            g.lv["muskoka"] = 1
            changed_lake = True
    return changed_lake


def has_relic(k):
    return k in g.relics


def bless_active(k):
    return g.bless == k and g.bless_t > 0


def bless_dur():
    return 20.0 + 2.0 * lv("scales") + 3.0 * mlv("m_luck") + (5.0 if has_relic("paddle") else 0.0)


def bless_x2_mult():
    sc = lv("scales")
    return 3.0 if sc >= 5 else (2.5 if sc >= 3 else 2.0)


def bless_small_mult():
    sc = lv("scales")
    return 8.0 if sc >= 5 else (6.5 if sc >= 3 else 5.0)


def bless_big_mult():
    sc = lv("scales")
    return 5.0 if sc >= 5 else (4.0 if sc >= 3 else 3.0)


def max_air():
    return 6.0 + 2.0 * lv("lungs") + 2.0 * mlv("m_speed") + (3.0 if has_relic("compass") else 0.0)


def swim_speed():
    sp = 110.0 * (1 + 0.12 * lv("flip"))
    if mlv("m_speed") > 0:
        sp *= (1 + 0.15 * mlv("m_speed"))
    if has_relic("bobber"):
        sp *= 1.15
    if bless_active("turbo"):
        sp *= 1.55
    return sp


def bite():
    return 4.0 + lv("beak") + (6.0 if bless_active("turbo") else 0.0)


def food_max():
    return 10 + 3 * lv("lake") + 9 * depth() + (5 if is_muskoka() else 0) + 5 * len(g.babies) + 2 * len(g.helpers)


def spawn_interval():
    flock = 1.0 + 0.45 * len(g.babies) + 0.25 * len(g.helpers)
    iv = 0.65 / flock
    if len(g.food) < food_max() * 0.55:
        iv *= 0.48
    return clamp(iv, 0.10, 0.65)


IDLE_DELAY = 10.0


def idle_pct():
    return min(100, 10 + 10 * mlv("m_idle") + 2 * lv("idle"))


def idle_mult():
    return idle_pct() / 100.0


def idle_desc():
    p = idle_pct()
    if p >= 100:
        return "IDLE MODE EARNS FULL 100% POINTS!"
    return "+2% IDLE POINTS (" + str(p) + "% -> " + str(min(100, p + 2)) + "%)"


def scales_desc():
    sc = lv("scales")
    if sc >= 5:
        return "2 RAINBOW FISH/DAY + MAX SPIN BONUSES!"
    return "MORE RAINBOW FISH + STRONGER SPIN BONUSES (" + str(int(bless_dur())) + "s)"


def mult():
    m = (1.25 ** lv("tasty")) * (2 if g.frenzy > 0 else 1)
    if mlv("m_mult") > 0:
        m *= (1.5 ** mlv("m_mult"))
    if lv("feast") > 0:
        m *= 2.0
    if has_relic("spoon"):
        m *= 1.15
    if has_relic("paddle"):
        m *= 1.20
    if bless_active("x2"):
        m *= bless_x2_mult()
    if g.idle:
        m *= idle_mult()
    return m


def helper_speed():
    return 85.0 * (1 + 0.1 * lv("school")) * (1.45 if bless_active("flock") else 1.0)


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


def baby_diet(bonus=0):
    return DIET[min(lv("grow") + bonus, len(DIET) - 1)]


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
        self.blink = 0.0
        self.blink_cd = 1.5 + rnd(3.0)
        self.dash_t = 0.0
        self.dash_vx = 0.0
        self.dash_vy = 0.0
        self.airborne = 0.0
        self.jump_cd = 0.0
        self.jump_arm = 0.0
        self.land_t = 0.0
        self.reset_idle()

    def reset_idle(self):
        # surface idle / preening / wing-flapping state (used on the title & tree screens)
        self.idle_act = None
        self.idle_t = 0.0
        self.idle_dur = 1.0
        self.idle_prev = None
        self.idle_goal_x = 110.0
        self.idle_step = 0
        self.idle_flag = False
        self.dash_t = 0.0
        self.airborne = 0.0
        self.jump_cd = 0.0
        self.jump_arm = 0.0
        self.land_t = 0.0
        self.rear = 0.0
        self.roll = 0.0
        self.flap_amp = 0.0
        self.flap_phi = 0.0
        self.wing_lift = 0.0
        self.wing_ruffle = 0.0
        self.foot_wave = 0.0
        self.beak_open = 0.0
        self.neck_arch = 0.0
        self.neck_ku = 6.0
        self.neck_kn = 0.0
        self.rider = None       # parent: baby currently climbing/riding on its back
        self.ride = None        # baby: None | "approach" | "climb" | "ride" | "hop_off"
        self.ride_t = 0.0
        self.ride_dur = 12.0
        self.ride_cd = 1.6 + rnd(2.2)
        self.asleep = 0.0
        self.sleep_z = 0.8
        self.tucked = False
        self.blink = 0.0
        self.zoom = 0.0
        self.wait_t = 0.0
        self.fed_t = 0.0
        self.feed_cd = 0.0
        self.forage_cd = 0.0
        self.ride_fed_t = 0.0
        self.hop_x = 0.0
        self.hop_y = 0.0

    def start_idle_act(self, act):
        self.idle_prev = self.idle_act if self.idle_act not in (None, "glide", "rest") else self.idle_prev
        self.idle_act = act
        self.idle_t = 0.0
        self.idle_step = 0
        self.idle_flag = False
        if act == "glide":
            self.idle_dur = 2.0 + rnd(1.8)
            # prefer the calmer patches flanking the tree root, occasionally cruising across
            if self.cx < 145:
                self.idle_goal_x = 185 + rnd(80) if rnd() < 0.55 else 52 + rnd(82)
            else:
                self.idle_goal_x = 52 + rnd(82) if rnd() < 0.55 else 185 + rnd(80)
        elif act == "rest":
            self.idle_dur = 1.5 + rnd(1.4)
        elif act == "flap":
            self.idle_dur = 2.75
            self.flap_phi = -0.4
        elif act == "preen_back":
            self.idle_dur = 3.6 + rnd(1.0)
        elif act == "preen_belly":
            self.idle_dur = 3.2 + rnd(0.8)
        elif act == "preen_baby":
            self.idle_dur = 3.4 + rnd(0.9)
        elif act == "rinse":
            self.idle_dur = 1.75

    def pick_next_idle(self):
        # if a baby chick is boarding or riding on our back, stay gentle and preen it instead of flapping/rolling!
        if self.rider is not None:
            if self.rider.ride in ("approach", "climb"):
                self.start_idle_act("rest")
                self.idle_dur = 1.0
                return
            if self.rider.ride == "ride":
                if self.idle_act == "preen_baby":
                    self.start_idle_act("glide" if rnd() < 0.6 else "rest")
                    self.idle_dur = 2.6 + rnd(1.8)
                else:
                    self.start_idle_act("preen_baby")
                return
        # alternate calm drifting/resting with lively preening, flapping, and bill-rinsing
        cur = self.idle_act
        if cur is None:
            # right after arriving at the quiet screen, settle briefly then show off!
            self.start_idle_act("glide")
            self.idle_dur = 0.85
            self.idle_goal_x = clamp(self.cx + self.face * 18, 56, W - 56)
            return
        if cur in ("flap", "preen_back", "preen_belly", "preen_baby", "rinse"):
            self.start_idle_act("glide" if rnd() < 0.65 else "rest")
            return
        # from glide or rest -> pick an expressive loon behavior (never repeat back-to-back)
        if self.idle_prev is None:
            self.start_idle_act("flap" if rnd() < 0.55 else "preen_back")
            return
        pool = []
        for k, w in (("flap", 32), ("preen_back", 34), ("preen_belly", 24), ("rinse", 16)):
            if k != self.idle_prev:
                pool.append((k, w))
        tot = 0
        for k, w in pool:
            tot += w
        r = rnd(tot)
        acc = 0
        for k, w in pool:
            acc += w
            if r <= acc:
                self.start_idle_act(k)
                return
        self.start_idle_act("flap")

    def tick_blink(self, dt):
        if self.blink > 0:
            self.blink = max(0.0, self.blink - dt)
        else:
            self.blink_cd -= dt
            if self.blink_cd <= 0:
                self.blink = 0.13
                self.blink_cd = 2.2 + rnd(3.5)

    def _finish_idle_act(self, leader):
        if leader is not None:
            if self.idle_act == "glide":
                r = rnd()
                if r < 0.25:
                    self.start_idle_act("preen_back")
                    self.idle_dur = 2.4 + rnd(0.8)
                elif r < 0.42:
                    self.start_idle_act("flap")
                    self.idle_dur = 1.7
                else:
                    self.start_idle_act("rest")
                    self.idle_dur = 1.5 + rnd(1.5)
            else:
                self.start_idle_act("glide")
                self.idle_dur = 1.8 + rnd(1.4)
        else:
            self.pick_next_idle()

    def _pose_glide(self, st, p, leader):
        s = self.s
        # hold steady while a baby chick is climbing aboard
        if self.rider is not None and self.rider.ride in ("approach", "climb"):
            st.vx = 0.0
            st.kick = 0.8
            st.hu = self.half * 1.38
            st.hn = self.bh * 1.44
            return
        gx = clamp(leader.cx - leader.face * (20 + self.idx * 13), 24, W - 24) if leader is not None else self.idle_goal_x
        dx = gx - self.cx
        if abs(dx) > 4:
            sp = 13.0 if self.rider is not None else (26.0 if leader is None else 32.0)
            st.vx = clamp(dx * 0.9, -sp, sp)
            if self.rider is None or abs(dx) > 22:
                self.face = 1 if dx > 0 else -1
            st.kick = 2.0 if self.rider is not None else 3.2 + abs(st.vx) * 0.08
        elif leader is None and self.idle_t > 0.7:
            self.idle_t = self.idle_dur
        st.hu = self.half * 1.45 + math.sin(g.time * 1.3 + self.phase) * 0.8 * s
        st.hn = self.bh * 1.48 + math.sin(g.time * 1.7 + self.phase) * 0.7 * s
        st.bn = 0.04 + 0.14 * max(0.0, math.sin(g.time * 0.7 + self.phase))

    def _pose_rest(self, st, p):
        s = self.s
        st.kick = 0.9
        st.hu = self.half * 1.28 + math.sin(g.time * 1.0 + self.phase) * 0.6 * s
        st.hn = self.bh * 1.36 + math.sin(g.time * 1.5 + self.phase) * 0.5 * s
        st.bn = 0.06 + 0.22 * math.sin(g.time * 0.9 + self.phase)
        st.arch = 0.25
        st.ku = 5.0
        st.kn = 2.5

    def _pose_flap(self, st, p, dt):
        s = self.s
        if p < 0.15:
            k = smooth(p / 0.15)
            st.rear = -0.15 * k
            st.tilt = -0.07 * k
            st.cy = WATER + 1.0 + 1.5 * k
            st.hu = self.half * (1.45 - 0.18 * k)
            st.hn = self.bh * (1.45 - 0.22 * k)
            st.bn = 0.05
            st.wlift = 0.25 * k
            st.kick = 3.0
            if not self.idle_flag and p > 0.08:
                self.idle_flag = True
                g.rings.append([self.cx, WATER, 1.3, 0.0])
        elif p < 0.78:
            fp = (p - 0.15) / 0.63
            env = smooth(min(1.0, fp / 0.16)) * smooth(min(1.0, (1.0 - fp) / 0.16))
            prev_phi = self.flap_phi
            self.flap_phi += dt * (15.5 if not self.baby else 20.0)
            recoil = max(0.0, -math.cos(self.flap_phi)) * env
            st.rear = env
            st.tilt = (0.60 + 0.05 * recoil) * env
            st.flap = env
            st.cy = WATER + 1.0 - (5.0 * env + 1.3 * recoil) * s
            # proud raised chest, head held steady & nearly level (~12 deg above horizon)
            st.hu = self.half * (1.28 + 0.08 * recoil)
            st.hn = self.bh * (1.50 + 0.12 * recoil)
            st.bu = 0.90
            st.bn = -0.42 + 0.08 * recoil
            st.arch = 0.65 * env
            st.ku = 4.6
            st.kn = 3.8
            st.kick = 9.5
            if int((self.flap_phi - 1.57) / 6.283185) > int((prev_phi - 1.57) / 6.283185) and env > 0.35:
                if self.player and self.idle_step == 0 and (g.mode == "tree" or (g.mode == "title" and g.tscreen != "lakes")):
                    sfx("splash", 0.14)
                self.idle_step += 1
                g.rings.append([self.cx + self.face * 5 * s, WATER, 1.3, 0.0])
                for k in range(6 if not self.baby else 2):
                    dx_d = (rnd(18) - 6) * self.face * s
                    g.drops.append([self.cx + dx_d, WATER - 1, dx_d * 3.4 + rnd(20) - 10, -34 - rnd(38), 0.0])
        else:
            sp = (p - 0.78) / 0.22
            st.cy = WATER + 1.0 + math.sin(sp * math.pi * 2.0) * math.exp(-sp * 2.5) * 2.0
            st.tilt = -0.05 * math.sin(sp * math.pi)
            shrug = math.sin(clamp((sp - 0.15) / 0.45, 0, 1) * math.pi)
            st.wlift = 0.38 * shrug
            st.ruffle = math.sin(sp * 38.0) * shrug * 0.5
            st.kick = 2.0
            if 0.42 < sp < 0.92:
                wob = math.sin(sp * 58.0) * math.sin((sp - 0.42) / 0.50 * math.pi)
                st.hu = self.half * (1.42 + 0.08 * wob)
                st.hn = self.bh * (1.48 + 0.10 * abs(wob))
                st.bu = 0.98
                st.bn = 0.05 + 0.38 * wob
                st.hlerp = 28.0
                if self.idle_step < 10 and sp > 0.52:
                    self.idle_step = 10
                    g.rings.append([self.cx, WATER, 1.1, 0.0])
                    if not self.baby:
                        for k in range(3):
                            g.drops.append([self.tipx, self.tipy, self.face * (18 + rnd(26)) + rnd(20) - 10, -28 - rnd(28), 0.0])
            else:
                st.hu = self.half * 1.44
                st.hn = self.bh * 1.46
                st.bn = 0.02

    def _pose_preen_back(self, st, p):
        s = self.s
        if p < 0.18:
            k = smooth(p / 0.18)
            st.wlift = 0.85 * k
            st.tilt = -0.05 * k
            st.arch = k
            st.ku = lerp(6.0, 5.2, k)
            st.kn = lerp(0.0, 13.8, k)
            st.hu = lerp(self.half * 1.45, self.half * 0.36, k)
            st.hn = lerp(self.bh * 1.45, self.bh * 1.88, k)
            st.bu = lerp(1.0, -0.74, k)
            st.bn = lerp(0.0, -0.67, k)
        elif p < 0.84:
            seg = ((p - 0.18) / 0.66) * 3.0
            si = int(seg)
            sf = seg - si
            spots = (-0.16, -0.44, -0.26)
            c0 = spots[min(si, 2)]
            c1 = spots[min(si + 1, 2)]
            spot_u = c0 if sf < 0.75 else lerp(c0, c1, smooth((sf - 0.75) / 0.25))
            nib_env = smooth(min(1.0, sf / 0.12)) * smooth(min(1.0, max(0.0, (0.74 - sf) / 0.14)))
            nib = math.sin(self.idle_t * 24.0) * nib_env
            st.wlift = 0.85 + 0.16 * nib_env + 0.08 * nib
            st.ruffle = nib
            st.tilt = -0.05 - 0.04 * math.sin(self.idle_t * 2.5)
            st.roll = 0.16
            st.arch = 1.0
            st.ku = 5.2
            st.kn = 14.0
            st.hu = self.half * (spot_u + 0.56) + nib * 0.7 * s
            st.hn = self.bh * 1.88 - nib_env * 1.1 * s + nib * 0.55 * s
            st.bu = -0.74 - 0.06 * nib
            st.bn = -0.67 - 0.09 * nib_env
            st.bopen = nib_env * (0.5 + 0.5 * math.sin(self.idle_t * 24.0 + 0.8))
            st.hlerp = 18.0
            if not self.baby and nib_env > 0.7 and si >= self.idle_step:
                self.idle_step = si + 1
                if rnd() < 0.75:
                    spawn_feather(self.tipx, self.tipy)
        else:
            k = smooth((p - 0.84) / 0.16)
            tuck = math.sin(k * math.pi)
            st.wlift = lerp(0.82, 0.0, k) + 0.18 * tuck
            st.ruffle = math.sin(k * 26.0) * tuck * 0.6
            st.tilt = lerp(-0.05, 0.0, k)
            st.roll = lerp(0.16, 0.0, k)
            st.arch = 1.0 - k
            st.ku = lerp(5.2, 6.0, k)
            st.kn = lerp(13.8, 0.0, k)
            st.hu = lerp(self.half * 0.34, self.half * 1.45, k)
            st.hn = lerp(self.bh * 1.88, self.bh * 1.45, k)
            st.bu = lerp(-0.74, 1.0, k)
            st.bn = lerp(-0.67, 0.0, k)
            if k > 0.65 and not self.idle_flag:
                self.idle_flag = True
                self.blink = 0.14

    def _pose_preen_belly(self, st, p):
        s = self.s
        if p < 0.20:
            k = smooth(p / 0.20)
            st.cy = WATER + 1.0 - 0.7 * k
            st.roll = k
            st.fwave = k
            st.wlift = 0.22 * k
            st.arch = k
            st.ku = lerp(6.0, 7.6, k)
            st.kn = lerp(0.0, 11.2, k)
            st.hu = lerp(self.half * 1.45, self.half * 0.80, k)
            st.hn = lerp(self.bh * 1.45, self.bh * 1.72, k)
            st.bu = lerp(1.0, -0.62, k)
            st.bn = lerp(0.0, -0.78, k)
            if not self.idle_flag and p > 0.12:
                self.idle_flag = True
                g.rings.append([self.cx, WATER, 1.4, 0.0])
        elif p < 0.80:
            seg = ((p - 0.20) / 0.60) * 2.0
            si = int(seg)
            sf = seg - si
            nib_env = smooth(min(1.0, sf / 0.14)) * smooth(min(1.0, max(0.0, (0.78 - sf) / 0.14)))
            nib = math.sin(self.idle_t * 23.0) * nib_env
            st.cy = WATER + 0.3 + math.sin(g.time * 2.4 + self.phase) * 0.4
            st.roll = 1.0
            st.fwave = 1.0
            st.wlift = 0.22 + 0.08 * nib_env
            st.tilt = 0.06 + 0.04 * math.sin(self.idle_t * 3.0)
            st.arch = 1.0
            st.ku = 7.8
            st.kn = 11.4
            shift = -0.14 if si == 1 else 0.04
            st.hu = self.half * (0.78 + shift) + nib * 0.65 * s
            st.hn = self.bh * 1.72 - nib_env * 0.9 * s + nib * 0.5 * s
            st.bu = -0.62 - 0.05 * nib
            st.bn = -0.78 - 0.06 * nib_env
            st.bopen = nib_env * (0.5 + 0.5 * math.sin(self.idle_t * 23.0 + 0.7))
            st.hlerp = 18.0
            if not self.baby and nib_env > 0.7 and si >= self.idle_step:
                self.idle_step = si + 1
                g.rings.append([self.cx - self.face * self.half * 1.1, WATER, 1.1, 0.0])
                if rnd() < 0.7:
                    spawn_feather(self.tipx, self.tipy)
        else:
            k = smooth((p - 0.80) / 0.20)
            st.cy = WATER + 0.3 + 0.7 * k
            st.roll = 1.0 - k
            st.fwave = 1.0 - k
            st.wlift = 0.22 * (1.0 - k)
            st.tilt = lerp(0.06, 0.0, k)
            st.arch = 1.0 - k
            st.ku = lerp(7.6, 6.0, k)
            st.kn = lerp(11.2, 0.0, k)
            st.hu = lerp(self.half * 0.80, self.half * 1.45, k)
            st.hn = lerp(self.bh * 1.72, self.bh * 1.45, k)
            st.bu = lerp(-0.62, 1.0, k)
            st.bn = lerp(-0.78, 0.0, k)

    def _pose_preen_baby(self, st, p):
        # parent gently arches neck back over its shoulder to groom the chick riding on its back!
        s = self.s
        if p < 0.20:
            k = smooth(p / 0.20)
            st.arch = k
            st.ku = lerp(6.0, 6.2, k)
            st.kn = lerp(0.0, 16.2, k)
            st.hu = lerp(self.half * 1.45, self.half * 0.65, k)
            st.hn = lerp(self.bh * 1.45, self.bh * 2.34, k)
            st.bu = lerp(1.0, -0.78, k)
            st.bn = lerp(0.0, -0.62, k)
        elif p < 0.84:
            seg = ((p - 0.20) / 0.64) * 2.0
            si = int(seg)
            sf = seg - si
            nib_env = smooth(min(1.0, sf / 0.14)) * smooth(min(1.0, max(0.0, (0.76 - sf) / 0.14)))
            nib = math.sin(self.idle_t * 20.0) * nib_env
            st.arch = 1.0
            st.ku = 6.2
            st.kn = 16.5
            shift = -0.14 if si == 1 else 0.06
            st.hu = self.half * (0.65 + shift) + nib * 0.55 * s
            st.hn = self.bh * 2.34 - nib_env * 0.8 * s + nib * 0.45 * s
            st.bu = -0.78 - 0.05 * nib
            st.bn = -0.62 - 0.06 * nib_env
            st.bopen = nib_env * (0.5 + 0.5 * math.sin(self.idle_t * 20.0 + 0.6))
            st.hlerp = 16.0
            if nib_env > 0.7 and si >= self.idle_step:
                self.idle_step = si + 1
                if rnd() < 0.6:
                    spawn_feather(self.tipx, self.tipy)
        else:
            k = smooth((p - 0.84) / 0.16)
            st.arch = 1.0 - k
            st.ku = lerp(6.2, 6.0, k)
            st.kn = lerp(16.2, 0.0, k)
            st.hu = lerp(self.half * 0.65, self.half * 1.45, k)
            st.hn = lerp(self.bh * 2.34, self.bh * 1.45, k)
            st.bu = lerp(-0.78, 1.0, k)
            st.bn = lerp(-0.62, 0.0, k)
            if k > 0.65 and not self.idle_flag:
                self.idle_flag = True
                self.blink = 0.14

    def _pose_rinse(self, st, p):
        if p < 0.36:
            k = smooth(p / 0.36)
            st.tilt = -0.10 * k
            st.hu = lerp(self.half * 1.45, self.half * 1.56, k)
            st.hn = lerp(self.bh * 1.45, self.bh * 0.78, k)
            st.bu = lerp(1.0, 0.68, k)
            st.bn = lerp(0.0, -0.73, k)
            if not self.idle_flag and p > 0.26:
                self.idle_flag = True
                g.rings.append([self.tipx, WATER, 1.15, 0.0])
        elif p < 0.58:
            k = smooth((p - 0.36) / 0.22)
            st.tilt = lerp(-0.10, 0.05, k)
            st.hu = lerp(self.half * 1.56, self.half * 1.42, k)
            st.hn = lerp(self.bh * 0.78, self.bh * 1.58, k)
            st.bu = lerp(0.68, 0.96, k)
            st.bn = lerp(-0.73, 0.24, k)
        else:
            sp = (p - 0.58) / 0.42
            wob = math.sin(sp * 54.0) * math.sin(sp * math.pi)
            st.tilt = 0.05 * (1.0 - sp)
            st.hu = self.half * (1.42 + 0.08 * wob)
            st.hn = self.bh * (1.55 + 0.08 * abs(wob))
            st.bu = 0.98
            st.bn = 0.14 * (1.0 - sp) + 0.40 * wob
            st.hlerp = 28.0
            if self.idle_step == 0 and sp > 0.18:
                self.idle_step = 1
                for k in range(4):
                    g.drops.append([self.tipx, self.tipy, self.face * (16 + rnd(28)) + rnd(18) - 9, -26 - rnd(30), 0.0])

    def update_idle(self, leader=None):
        # natural surface behavior while floating on the calm lake on the title & tree screens
        dt = g.dt
        s = self.s
        self.tick_blink(dt)
        self.under = False
        self.air = max_air() if self.player else baby_air()
        self.limp = 0.0
        self.drop()

        if self.idle_act is None:
            if leader is not None:
                self.start_idle_act("glide")
                self.idle_dur = 1.6 + rnd(1.5)
            else:
                self.pick_next_idle()

        self.idle_t += dt
        p = clamp(self.idle_t / max(0.01, self.idle_dur), 0.0, 1.0)
        st = Obj()
        st.rear = 0.0
        st.tilt = 0.0
        st.roll = 0.0
        st.flap = 0.0
        st.wlift = 0.0
        st.ruffle = 0.0
        st.fwave = 0.0
        st.bopen = 0.0
        st.arch = 0.0
        st.ku = 6.0
        st.kn = 0.0
        st.cy = WATER + 1.0 + math.sin(g.time * 2.1 + self.phase) * 0.55
        st.vx = 0.0
        st.kick = 1.2
        st.hu = self.half * 1.48
        st.hn = self.bh * 1.45
        st.bu = 1.0
        st.bn = -0.08
        st.hlerp = 10.0

        act = self.idle_act
        if act == "glide":
            self._pose_glide(st, p, leader)
        elif act == "rest":
            self._pose_rest(st, p)
        elif act == "flap":
            self._pose_flap(st, p, dt)
        elif act == "preen_back":
            self._pose_preen_back(st, p)
        elif act == "preen_belly":
            self._pose_preen_belly(st, p)
        elif act == "preen_baby":
            self._pose_preen_baby(st, p)
        elif act == "rinse":
            self._pose_rinse(st, p)

        if self.idle_t >= self.idle_dur:
            self._finish_idle_act(leader)

        # integrate smooth body motion & animation parameters
        self.cvx = lerp(self.cvx, st.vx, min(1.0, 4.5 * dt))
        self.cx = clamp(self.cx + self.cvx * dt, 18, W - 18)
        self.cy = lerp(self.cy, st.cy, min(1.0, 9.0 * dt))
        self.cvy = 0.0
        if g.mode == "tree" and self.face * math.cos(self.ang) <= 0:
            self.flip_y()
        want_ang = wrap_ang((0.0 if self.face > 0 else math.pi) - self.face * st.tilt)
        self.ang = wrap_ang(self.ang + wrap_ang(want_ang - self.ang) * min(1.0, 9.0 * dt))

        self.rear = lerp(self.rear, st.rear, min(1.0, 10.0 * dt))
        self.roll = lerp(self.roll, st.roll, min(1.0, 8.0 * dt))
        self.flap_amp = lerp(self.flap_amp, st.flap, min(1.0, 12.0 * dt))
        self.wing_lift = lerp(self.wing_lift, st.wlift, min(1.0, 10.0 * dt))
        self.wing_ruffle = lerp(self.wing_ruffle, st.ruffle, min(1.0, 18.0 * dt))
        self.foot_wave = lerp(self.foot_wave, st.fwave, min(1.0, 7.0 * dt))
        self.beak_open = lerp(self.beak_open, st.bopen, min(1.0, 22.0 * dt))
        self.neck_arch = lerp(self.neck_arch, st.arch, min(1.0, 8.0 * dt))
        self.neck_ku = lerp(self.neck_ku, st.ku, min(1.0, 8.0 * dt))
        self.neck_kn = lerp(self.neck_kn, st.kn, min(1.0, 8.0 * dt))
        self.kick += dt * st.kick

        ux = math.cos(self.ang)
        uy = math.sin(self.ang)
        nx = uy
        ny = -ux
        if ny > 0:
            nx = -nx
            ny = -ny
        a = min(1.0, st.hlerp * dt)
        self.px[0] = lerp(self.px[0], self.cx + ux * st.hu + nx * st.hn, a)
        self.py[0] = lerp(self.py[0], self.cy + uy * st.hu + ny * st.hn, a)
        self.hvx = self.cvx
        self.hvy = 0.0

        bdx = ux * st.bu + nx * st.bn
        bdy = uy * st.bu + ny * st.bn
        bd = hypot(bdx, bdy) + 0.001
        self.dx = lerp(self.dx, bdx / bd, min(1.0, 16.0 * dt))
        self.dy = lerp(self.dy, bdy / bd, min(1.0, 16.0 * dt))
        d = hypot(self.dx, self.dy) + 0.001
        self.dx /= d
        self.dy /= d
        reach = self.hr + 8 * s
        self.tipx = self.px[0] + self.dx * reach
        self.tipy = self.py[0] + self.dy * reach

    def update_ride(self, parent):
        # baby loon climbing onto the parent's back in tree mode, getting preened, and falling asleep!
        dt = g.dt
        if self.ride is None:
            self.tucked = False
            self.asleep = 0.0
            self.update_idle(parent)
            self.ride_cd -= dt
            if (self.ride_cd <= 0 and parent.rider is None and parent.idle_act in ("glide", "rest", None)
                    and parent.flap_amp < 0.05 and parent.roll < 0.05):
                parent.rider = self
                self.ride = "approach"
                self.ride_t = 0.0
                self.idle_act = "glide"
            return

        self.ride_t += dt
        self.under = False
        self.air = baby_air()
        self.limp = 0.0
        self.drop()
        pux = math.cos(parent.ang)
        puy = math.sin(parent.ang)
        pnx = puy
        pny = -pux
        if pny > 0:
            pnx = -pnx
            pny = -pny

        if self.ride == "approach":
            self.tick_blink(dt)
            if parent.flap_amp > 0.08 or parent.roll > 0.15:
                self.ride = None
                parent.rider = None
                self.ride_cd = 2.0
                return
            tx = parent.cx - parent.face * (parent.half * 1.15)
            dx = tx - self.cx
            self.cvx = lerp(self.cvx, clamp(dx * 2.4, -38, 38), min(1.0, 6 * dt))
            self.cx = clamp(self.cx + self.cvx * dt, 14, W - 14)
            self.cy = lerp(self.cy, WATER + 1.0, min(1.0, 8 * dt))
            if abs(dx) > 2:
                self.face = 1 if dx > 0 else -1
            if self.face * math.cos(self.ang) <= 0:
                self.flip_y()
            want_ang = 0.0 if self.face > 0 else math.pi
            self.ang = wrap_ang(self.ang + wrap_ang(want_ang - self.ang) * min(1.0, 10 * dt))
            self.kick += dt * 5.0
            self._place_baby_head(1.35, 1.40, 1.0, 0.08, 0.0, 6.0, 0.0, dt)
            if abs(dx) < 7 or self.ride_t > 4.0:
                self.ride = "climb"
                self.ride_t = 0.0
                g.rings.append([self.cx, WATER, 0.9, 0.0])
            return

        if self.ride == "climb":
            self.tick_blink(dt)
            k = smooth(self.ride_t / 0.75)
            u = lerp(-parent.half * 1.15, -parent.half * 0.24, k)
            n = lerp(parent.bh * 0.15, parent.bh * 0.96, k) + math.sin(k * math.pi) * 3.0
            self.cx = parent.cx + pux * u + pnx * n
            self.cy = parent.cy + puy * u + pny * n
            self.face = parent.face
            if self.face * math.cos(self.ang) <= 0:
                self.flip_y()
            self.ang = wrap_ang(self.ang + wrap_ang(parent.ang - self.ang) * min(1.0, 12 * dt))
            self.kick += dt * 11.0
            self.tucked = k > 0.72
            self._place_baby_head(1.22, 1.38, 1.0, -0.05, 0.2, 5.0, 2.0, dt)
            if self.ride_t >= 0.75:
                self.ride = "ride"
                self.ride_t = 0.0
                self.ride_dur = 12.0 + rnd(6.0)
                self.tucked = True
                self.asleep = 0.0
                self.sleep_z = 0.7
                if parent.idle_act in ("glide", "rest", None):
                    parent.start_idle_act("preen_baby")
            return

        if self.ride == "ride":
            self.tucked = True
            breath = math.sin(g.time * 2.2 + self.phase) * 0.35
            u = -parent.half * 0.24
            n = parent.bh * 0.96 + breath
            self.cx = parent.cx + pux * u + pnx * n
            self.cy = parent.cy + puy * u + pny * n
            prev_face = self.face
            self.face = parent.face
            self.ang = parent.ang
            if self.face != prev_face:
                self.dx = -self.dx
            being_preened = parent.idle_act == "preen_baby"
            # get cozy and drift off to sleep!
            want_sleep = 1.0 if (self.ride_t > 2.4 or (being_preened and self.ride_t > 1.2)) else 0.0
            self.asleep = lerp(self.asleep, want_sleep, min(1.0, 1.5 * dt))
            if self.asleep > 0.55 or being_preened:
                self.blink = 0.12
            else:
                self.tick_blink(dt)
            if self.asleep > 0.75:
                self.sleep_z -= dt
                if self.sleep_z <= 0:
                    self.sleep_z = 1.45 + rnd(0.5)
                    g.zs.append([self.px[0], self.py[0] - 5, rnd(6.28), 2.1])
            sl = smooth(self.asleep)
            hu = lerp(1.08, 0.22, sl)
            hn = lerp(1.28, 1.06, sl) + breath * 0.3
            bu = lerp(1.0, -0.76, sl)
            bn = lerp(0.04, -0.42, sl)
            self._place_baby_head(hu, hn, bu, bn, sl, lerp(5.0, 2.2, sl), lerp(1.5, 5.2, sl), dt)
            if self.ride_t >= self.ride_dur and not being_preened:
                self.ride = "hop_off"
                self.ride_t = 0.0
                self.tucked = False
                self.blink = 0.0
            return

        if self.ride == "hop_off":
            self.tick_blink(dt)
            k = smooth(self.ride_t / 0.55)
            self.asleep = lerp(self.asleep, 0.0, min(1.0, 10 * dt))
            u = lerp(-parent.half * 0.24, -parent.half * 1.40, k)
            n = lerp(parent.bh * 0.96, parent.bh * 0.10, k) + math.sin(k * math.pi) * 3.4
            self.cx = parent.cx + pux * u + pnx * n
            self.cy = parent.cy + puy * u + pny * n
            self.face = parent.face
            if self.face * math.cos(self.ang) <= 0:
                self.flip_y()
            self.ang = wrap_ang(self.ang + wrap_ang((0.0 if self.face > 0 else math.pi) - self.ang) * min(1.0, 10 * dt))
            self.kick += dt * 9.0
            self._place_baby_head(1.30, 1.38, 1.0, -0.1, 0.0, 6.0, 0.0, dt)
            if self.ride_t >= 0.55:
                self.ride = None
                self.tucked = False
                self.asleep = 0.0
                self.ride_cd = 7.0 + rnd(5.0)
                parent.rider = None
                splash(self.cx, 3)

    def update_play_ride(self, parent):
        # play-mode piggyback: chicks swim over and hop on while you're surfaced, get fed on your back,
        # and hop off to wait at the surface when you dive!
        dt = g.dt
        parent_surf = (parent.limp <= 0 and parent.airborne <= 0 and parent.dash_t <= 0
                       and parent.cy < WATER + 10 and parent.py[0] < WATER + 14)
        parent_dive = (parent.limp > 0 or parent.airborne > 0 or parent.dash_t > 0
                       or parent.cy > WATER + 13 or parent.py[0] > WATER + 20)

        if self.ride is None:
            if lv("ride") <= 0:
                return False
            self.ride_cd = max(0.0, self.ride_cd - dt)
            if (self.ride_cd <= 0 and self.zoom <= 0 and self.carry is None
                    and self.limp <= 0 and parent.rider is None and parent_surf
                    and (self.cy < WATER + 85 or self.rest or abs(self.cx - parent.cx) < 130)):
                parent.rider = self
                self.ride = "approach"
                self.ride_t = 0.0
                self.wait_t = 0.0
                self.goal = None
                return True
            return False

        if self.ride == "approach":
            self.ride_t += dt
            if parent_dive or self.zoom > 0 or self.limp > 0 or self.ride_t > 6.5:
                self.ride = None
                if parent.rider is self:
                    parent.rider = None
                self.ride_cd = 0.9
                return False
            tx = clamp(parent.cx - parent.face * (parent.half * 1.05), 14, W - 14)
            if self.cy > WATER + 8:
                # swim eagerly up from underwater to meet the parent at the surface
                self.update(tx, WATER - 6, True, max(95.0, baby_speed() * 1.3), baby_air())
                return True
            self.under = False
            self.air = min(baby_air(), self.air + dt * baby_air())
            self.limp = 0.0
            self.drop()
            self.tick_blink(dt)
            dx = tx - self.cx
            self.cvx = lerp(self.cvx, clamp(dx * 3.8, -68.0, 68.0), min(1.0, 8 * dt))
            self.cx = clamp(self.cx + self.cvx * dt, 14, W - 14)
            self.cy = lerp(self.cy, WATER + 1.0, min(1.0, 10 * dt))
            if abs(dx) > 2:
                self.face = 1 if dx > 0 else -1
            if self.face * math.cos(self.ang) <= 0:
                self.flip_y()
            want_ang = 0.0 if self.face > 0 else math.pi
            self.ang = wrap_ang(self.ang + wrap_ang(want_ang - self.ang) * min(1.0, 12 * dt))
            self.kick += dt * 7.5
            self._place_baby_head(1.32, 1.38, 1.0, 0.06, 0.0, 6.0, 0.0, dt)
            if (abs(dx) < 14 or abs(parent.cx - self.cx) < 22) and self.cy <= WATER + 8:
                self.ride = "climb"
                self.ride_t = 0.0
                self.hop_x = self.cx
                self.hop_y = self.cy
                g.rings.append([self.cx, WATER, 0.8, 0.0])
            return True

        if self.ride in ("climb", "ride"):
            dismount = (parent_dive
                        or (self.ride == "ride" and self.zoom > 0 and self.ride_fed_t <= 0))
            if dismount:
                self.ride = "hop_off"
                self.ride_t = 0.0
                self.tucked = False
                self.blink = 0.0
                self.hop_x = self.cx
                self.hop_y = self.cy
                if parent.rider is self:
                    parent.rider = None
                self.wait_t = 6.0 if (parent_dive and self.zoom <= 0) else 0.0
                self.ride_cd = 5.0 if self.zoom > 0 else 2.2

        self.ride_t += dt
        self.under = False
        self.limp = 0.0
        self.drop()

        if self.ride == "hop_off":
            self.tick_blink(dt)
            self.asleep = 0.0
            self.beak_open = lerp(self.beak_open, 0.0, min(1.0, 14 * dt))
            k = smooth(self.ride_t / 0.32)
            tx = clamp(self.hop_x - self.face * 10.0, 14, W - 14)
            self.cx = lerp(self.hop_x, tx, k)
            self.cy = lerp(self.hop_y, WATER + 1.0, k) - math.sin(k * math.pi) * 3.8
            self.ang = 0.0 if self.face > 0 else math.pi
            self.kick += dt * 11.0
            self._place_baby_head(1.28, 1.36, 1.0, -0.1, 0.0, 6.0, 0.0, dt)
            if self.ride_t >= 0.32:
                self.ride = None
                self.cvx = -self.face * 18.0
                self.cvy = 0.0
                splash(self.cx, 3)
                if self.zoom > 0:
                    popup(self.px[0], self.py[0] - 14, "ZOOMIES!", 0xffe896, 1.2)
            return True

        self.air = min(baby_air(), self.air + dt * baby_air())
        pux = math.cos(parent.ang)
        puy = math.sin(parent.ang)
        pnx = puy
        pny = -pux
        if pny > 0:
            pnx = -pnx
            pny = -pny
        bx = parent.cx + pux * (-parent.half * 0.24) + pnx * (parent.bh * 0.96)
        by = min(WATER - 1.5, parent.cy + puy * (-parent.half * 0.24) + pny * (parent.bh * 0.96))

        if self.ride == "climb":
            self.tick_blink(dt)
            k = smooth(self.ride_t / 0.35)
            self.cx = lerp(self.hop_x, bx, k)
            self.cy = lerp(self.hop_y, by, k) - math.sin(k * math.pi) * 4.0
            self.face = parent.face
            self.ang = 0.0 if self.face > 0 else math.pi
            self.kick += dt * 12.0
            self.tucked = k > 0.65
            self._place_baby_head(1.22, 1.38, 1.0, -0.05, 0.2, 5.0, 2.0, dt)
            if self.ride_t >= 0.35:
                self.ride = "ride"
                self.ride_t = 0.0
                self.tucked = True
                self.asleep = 0.0
            return True

        # riding comfortably on parent's back at the surface
        self.tucked = True
        breath = math.sin(g.time * 3.0 + self.phase) * 0.35
        self.cx = bx
        self.cy = min(WATER - 1.5, by + breath)
        prev_face = self.face
        self.face = parent.face
        self.ang = 0.0 if self.face > 0 else math.pi
        if self.face != prev_face:
            self.dx = -self.dx
        self.tick_blink(dt)
        if self.ride_fed_t > 0:
            self.ride_fed_t = max(0.0, self.ride_fed_t - dt)
        bob = math.sin(clamp(self.fed_t / 0.55, 0.0, 1.0) * math.pi) if self.fed_t > 0 else 0.0
        self.beak_open = 0.9 * bob if self.fed_t > 0 else lerp(self.beak_open, 0.0, min(1.0, 14 * dt))
        self._place_baby_head(1.18, 1.36 + 0.35 * bob, 1.0, 0.05 + 0.45 * bob, 0.15, 5.2, 1.4, dt)
        return True

    def _place_baby_head(self, hu_m, hn_m, bu, bn, arch, ku, kn, dt):
        ux = math.cos(self.ang)
        uy = math.sin(self.ang)
        nx = uy
        ny = -ux
        if ny > 0:
            nx = -nx
            ny = -ny
        self.neck_arch = lerp(self.neck_arch, arch, min(1.0, 8 * dt))
        self.neck_ku = lerp(self.neck_ku, ku, min(1.0, 8 * dt))
        self.neck_kn = lerp(self.neck_kn, kn, min(1.0, 8 * dt))
        self.px[0] = self.cx + ux * (self.half * hu_m) + nx * (self.bh * hn_m)
        self.py[0] = self.cy + uy * (self.half * hu_m) + ny * (self.bh * hn_m)
        bdx = ux * bu + nx * bn
        bdy = uy * bu + ny * bn
        bd = hypot(bdx, bdy) + 0.001
        self.dx = lerp(self.dx, bdx / bd, min(1.0, 12 * dt))
        self.dy = lerp(self.dy, bdy / bd, min(1.0, 12 * dt))
        d = hypot(self.dx, self.dy) + 0.001
        self.dx /= d
        self.dy /= d
        reach = self.hr + 8 * self.s
        self.tipx = self.px[0] + self.dx * reach
        self.tipy = self.py[0] + self.dy * reach

    def flip_y(self):
        # straight Y-axis flip (mirror horizontally across body center, like a sidescroller)
        if abs(math.cos(self.ang)) < 0.05:
            self.ang = 0.0 if self.face > 0 else math.pi
        else:
            self.ang = wrap_ang(math.pi - self.ang)
        self.px[0] = 2.0 * self.cx - self.px[0]
        self.dx = -self.dx
        reach = self.hr + 8 * self.s
        self.tipx = self.px[0] + self.dx * reach
        self.tipy = self.py[0] + self.dy * reach

    def set_face(self, f):
        self.face = f
        self.ang = 0.0 if f > 0 else math.pi
        self.dx = float(f)
        self.cx = self.px[0] - f * 16 * self.s

    def heavy_carry(self):
        return bool(self.carry and self.carry["kind"] in ("sturgeon", "laker", "muskie")
                    and not (self.player and lv("neck") > 0))

    def dash(self, tx, ty):
        # short explosive burst across the water (or through the water toward the cursor)
        if self.limp > 0 or self.airborne > 0:
            return False
        dx = tx - self.px[0]
        dy = ty - self.py[0]
        if not self.under and ty <= WATER + 18:
            # dash horizontally across the water surface
            dx = 1.0 if (dx > 0 or (abs(dx) < 2 and self.face > 0)) else -1.0
            dy = 0.0
        else:
            d = hypot(dx, dy)
            if d < 1.0:
                dx, dy = float(self.face), 0.0
            else:
                dx /= d
                dy /= d
        sp = max(255.0, swim_speed() * 2.25)
        if self.heavy_carry():
            sp *= 0.65
        self.dash_t = 0.24
        self.dash_vx = dx * sp
        self.dash_vy = dy * sp
        self.hvx = self.dash_vx
        self.hvy = self.dash_vy
        # only pressing SPACE while in the water aimed upward arms a breach jump
        self.jump_arm = 0.45 if (self.under and (dy < -0.20 or ty < WATER + 12)) else 0.0
        if abs(dx) > 0.15:
            self.face = 1 if dx > 0 else -1
        if not self.under:
            splash(self.cx, 6)
            g.rings.append([self.px[0], WATER, 1.0, 0.0])
            if self.player:
                sfx("splash", 0.48)
        else:
            for k in range(6):
                g.bubbles.append([self.px[0] + rnd(8) - 4, self.py[0] + rnd(6) - 3, rnd(1.5) + 0.7, rnd(6.28)])
            if self.player:
                sfx("splash", 0.28)
        return True

    def _step_head(self, tx, ty, control, speed, dt):
        s = self.s
        hx = self.px[0]
        hy = self.py[0]
        self.jump_cd = max(0.0, self.jump_cd - dt)
        self.jump_arm = max(0.0, self.jump_arm - dt)
        self.land_t = max(0.0, self.land_t - dt)
        if self.dash_t > 0:
            self.dash_t = max(0.0, self.dash_t - dt)
            k = 0.45 + 0.55 * (self.dash_t / 0.24)
            a = min(1.0, 22.0 * dt)
            self.hvx += (self.dash_vx * k - self.hvx) * a
            self.hvy += (self.dash_vy * k - self.hvy) * a
            self.kick += dt * 14
            if not self.under:
                if rnd() < dt * 45:
                    g.drops.append([self.cx - self.face * 4, WATER - 1, -self.face * (25 + rnd(35)), -28 - rnd(32), 0.0])
                if rnd() < dt * 16:
                    g.rings.append([self.cx, WATER, 0.75, 0.0])
            elif rnd() < dt * 40:
                g.bubbles.append([hx + rnd(6) - 3, hy + rnd(4) - 2, rnd(1.3) + 0.6, rnd(6.28)])
        elif self.airborne > 0:
            self.hvy += 300.0 * dt
            self.hvx += clamp(tx - hx, -40, 40) * 0.9 * dt
            self.hvx = clamp(self.hvx, -155, 155)
        elif control:
            if ty < WATER + 6:
                if self.jump_arm > 0 and self.under and not self.heavy_carry():
                    ty = max(ty, WATER - 26 * s)
                else:
                    ty = WATER - 6 * s
                    speed *= 0.9
            dx = tx - hx
            dy = ty - hy
            d = hypot(dx, dy)
            dvx, dvy = 0.0, 0.0
            if d > 0.5:
                sp = min(speed, d * 9)
                dvx = dx / d * sp
                dvy = dy / d * sp
            # ease mouse steering back in smoothly right after splashdown so the head doesn't snag
            steer = lerp(3.5, 14.0, 1.0 - self.land_t / 0.24) if self.land_t > 0 else 14.0
            a = min(1.0, steer * dt)
            self.hvx += (dvx - self.hvx) * a
            self.hvy += (dvy - self.hvy) * a
        else:
            self.hvx *= math.exp(-2 * dt)
            if hy > WATER - 4:
                self.hvy += (-55 - self.hvy) * min(1.0, 2 * dt)
            else:
                self.hvy += (0 - self.hvy) * min(1.0, 4 * dt)
        hx = clamp(hx + self.hvx * dt, 4, W - 4)
        hy += self.hvy * dt
        arm_top = self.jump_arm > 0 and self.under and not self.heavy_carry()
        top = WATER - (38 * s if (self.airborne > 0 or arm_top) else 11 * s)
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

    def update(self, tx, ty, control, speed, mair):
        dt = g.dt
        s = self.s
        if self.blink > 0:
            self.blink = max(0.0, self.blink - dt)
        if self.limp > 0:
            self.limp -= dt
            control = False
            self.dash_t = 0.0
            self.jump_arm = 0.0
        if self.heavy_carry():
            speed *= 0.6  # heavy
        self._step_head(tx, ty, control, speed, dt)
        hx = self.px[0]
        hy = self.py[0]
        sp = hypot(self.hvx, self.hvy)

        # body: a heavy float on the end of the neck
        ox = self.cx
        oy = self.cy
        if self.cy > WATER:
            damp = math.exp((-7.0 if self.land_t > 0 else -3.0) * dt)
            self.cvy -= 80 * min(1.0, (self.cy - WATER) / 6.0) * dt
        else:
            damp = math.exp((-5.0 if self.land_t > 0 else -1.0) * dt)
            self.cvy += (240 if self.airborne > 0 else 300) * dt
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
        # during splashdown, let an airborne body fall cleanly into the water instead of snapping to WATER+1
        if self.airborne > 0 or (self.land_t > 0 and oy < WATER):
            y = max(y, WATER - 24 * s)
        else:
            y = max(y, WATER + 1)
        y = min(y, bed_y(x) - self.bh * 0.8)
        self.cx = x
        self.cy = y
        self.cvx = clamp((x - ox) / dt, -300, 300)
        self.cvy = clamp((y - oy) / dt, -300, 300)

        was = self.under
        self.under = hy > WATER + 2
        if self.airborne > 0 and self.hvy > 0 and hy >= WATER - 1:
            # unified splashdown: water damps BOTH head and body together so the body never overtakes the head
            self.airborne = 0.0
            self.land_t = 0.24
            self.jump_cd = 0.35
            self.hvx *= 0.42
            self.hvy *= 0.35
            self.cvx *= 0.32
            self.cvy *= 0.35
            splash(hx, 7)
            if self.player:
                sfx("splash", 0.45)
        elif (self.player and control and was and not self.under and self.airborne <= 0 and self.jump_cd <= 0
              and self.jump_arm > 0 and self.hvy < -40 and not self.heavy_carry()):
            # dashed upward through the waterline -> breach jump slightly above water!
            self.airborne = 1.0
            self.jump_arm = 0.0
            self.dash_t = 0.0
            self.hvy = clamp(self.hvy * 0.95, -115.0, -76.0)
            self.hvx = clamp(self.hvx * 0.95, -130.0, 130.0)
            g.stats["leaps"] = g.stats.get("leaps", 0) + 1
            splash(hx, 8)
            sfx("splash", 0.55)
        # body turns toward the head; level when floating (turning over by way of a little dip)
        if self.under or self.airborne > 0 or self.cy > WATER + 6:
            want = math.atan2(hy - self.cy, hx - self.cx)
            diff = wrap_ang(want - self.ang)
        else:
            if abs(hx - self.cx) > 3:
                self.face = 1 if hx > self.cx else -1
            want = 0.0 if self.face > 0 else math.pi
            if g.mode == "tree" and self.face * math.cos(self.ang) <= 0:
                self.ang = want if abs(math.cos(self.ang)) < 0.05 else wrap_ang(math.pi - self.ang)
            diff = wrap_ang(want - self.ang)
            if abs(diff) > 2.6:
                diff = abs(diff) * (1 if math.cos(self.ang) > 0 else -1)
        self.ang = wrap_ang(self.ang + diff * min(1.0, 9.0 * dt))

        if self.under != was and self.airborne <= 0 and abs(self.hvy) > 15:
            splash(hx, 6 if self.player else 3)
            if self.player:
                sfx("splash", 0.5)
        if self.under and g.mode == "play":
            if self.player:
                dm = max(0, int((hy - WATER) / 12))
                if dm > g.stats["deepest"]:
                    g.stats["deepest"] = dm
            if self.player and bless_active("air"):
                self.air = mair
            elif not (self.player and g.tube is not None):
                self.air -= dt * (0.65 if (self.baby and self.zoom > 0) else 1.0)
            if self.baby and self.zoom > 0 and rnd() < dt * 16:
                g.bubbles.append([self.cx + rnd(8) - 4, self.cy + rnd(6) - 3, rnd(1.0) + 0.6, rnd(6.28), True])
            if rnd() < dt * (3 + sp * 0.05):
                g.bubbles.append([hx, hy - 2, rnd(1.2) + 0.6, rnd(6.28)])
            if self.air <= 0:
                self.air = 0
            if self.air <= 0 and self.limp <= 0:
                self.limp = 2.5
                self.drop()
                if self.player:
                    g.stats["gasps"] = g.stats.get("gasps", 0) + 1
                    sfx("gasp")
                    popup(hx, hy - 12, "OUT OF AIR!", 0xff8080, 1.6)
                    for k in range(10):
                        g.bubbles.append([hx + rnd(8) - 4, hy - rnd(6), rnd(1.5) + 0.8, rnd(6.28)])
        elif not self.under:
            self.air = min(mair, self.air + dt * mair / 1.5)
        if (self.under or self.airborne > 0) and abs(self.hvx) > 8:
            self.face = 1 if self.hvx > 0 else -1
        self.kick += dt * (2 + sp * 0.12)
        if self.baby and self.fed_t > 0:
            self.beak_open = 0.85 * math.sin(clamp(self.fed_t / 0.55, 0.0, 1.0) * math.pi)
        else:
            self.beak_open = lerp(self.beak_open, 0.0, min(1.0, 14 * dt))

        # beak: the way the head is going underwater/mid-leap, level on the surface
        if self.under or self.airborne > 0:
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

    def drop(self):
        if self.carry:
            f = self.carry
            f["held"] = None
            f["vx"] = -self.face * 60
            f["vy"] = 20
            f["scare"] = 1.0
            self.carry = None

    def draw_wing(self, ux, uy, nx, ny, far):
        if self.flap_amp > 0.04:
            self._draw_flap_wing(ux, uy, nx, ny, far)
        elif not far and self.wing_lift > 0.03:
            self._draw_folded_wing(ux, uy, nx, ny)

    def _draw_flap_wing(self, ux, uy, nx, ny, far):
        s = self.s
        amp = self.flap_amp
        sc = s * amp * (0.65 if self.baby else 1.0)
        p = self.flap_phi - (0.20 if far else 0.0)
        up = math.sin(p)
        vel = math.cos(p)
        p2 = p - 0.75
        up2 = math.sin(p2)
        vel2 = math.cos(p2)

        if far:
            # far wing opens FORWARD & UP ahead of the raised chest, forming a wide dramatic V!
            su = self.half * 0.42
            sn = self.bh * 0.36
            eu = -self.half * 0.10
            en = self.bh * 0.10
            wu = su + (9.6 + 1.8 * up - 1.6 * vel) * sc
            wn = sn + (-1.8 + 5.0 * up) * sc
            tu = wu + (5.2 + 3.0 * up2 - 2.2 * vel2) * sc
            tn = wn + (-2.2 + 5.2 * up2) * sc
        else:
            # near wing arcs HIGH & BACK on upstroke, then sweeps WIDE FORWARD & DOWN across the chest toward the water!
            su = self.half * 0.14
            sn = self.bh * 0.28
            eu = -self.half * 0.62
            en = self.bh * 0.12
            wu = su + (0.4 - 3.4 * up - 3.8 * vel) * sc
            wn = sn + (2.6 + 8.0 * up) * sc
            tu = wu + (0.6 - 4.0 * up2 - 4.6 * vel2) * sc
            tn = wn + (0.8 + 8.6 * up2) * sc

        sx, sy = self.cx + ux * su + nx * sn, self.cy + uy * su + ny * sn
        ex, ey = self.cx + ux * eu + nx * en, self.cy + uy * eu + ny * en
        wx, wy = self.cx + ux * wu + nx * wn, self.cy + uy * wu + ny * wn
        tx, ty = self.cx + ux * tu + nx * tn, self.cy + uy * tu + ny * tn

        # compute perpendicular to the wing chord so the feather blade NEVER collapses thin at any angle!
        ax, ay = tx - sx, ty - sy
        al = hypot(ax, ay) + 0.001
        px, py = -ay / al, ax / al
        refx = (ex - sx) * 0.65 - nx * 4.0
        refy = (ey - sy) * 0.65 - ny * 4.0
        if px * refx + py * refy < 0:
            px, py = -px, -py

        chord = (5.0 if far else 5.8) * sc
        mx = lerp(wx, tx, 0.15) + px * chord
        my = lerp(wy, ty, 0.15) + py * chord
        qx = lerp(wx, tx, 0.58) + px * (chord * 0.56)
        qy = lerp(wy, ty, 0.58) + py * (chord * 0.56)

        if self.baby:
            covert, prim, under, rim = (0x5c4c3c, 0x4e4032, 0xa89b88, 0x8d7b68) if far else (0x746250, 0x625242, 0xa89b88, 0x8d7b68)
        else:
            covert, prim, under, rim = (0x121924, 0x1f2b3c, 0xc4d2e4, 0x4d647e) if far else (0x18202a, 0x28364a, 0xe2ecf6, 0x647e9a)

        tri(sx, sy, wx, wy, ex, ey, covert)
        tri(ex, ey, wx, wy, mx, my, prim)
        tri(wx, wy, qx, qy, mx, my, prim)
        tri(wx, wy, tx, ty, qx, qy, prim)

        if not self.baby and amp > 0.35:
            for fi in (1, 2):
                fk = fi * 0.22
                line(lerp(wx, qx, fk), lerp(wy, qy, fk),
                     lerp(tx, qx, fk) + (tx - wx) * (0.14 - fi * 0.03),
                     lerp(ty, qy, fk) + (ty - wy) * (0.14 - fi * 0.03), prim, 1.3 * s)

        if (far and up > -0.55) or (not far and up > 0.10):
            u1x, u1y = lerp(sx, wx, 0.78), lerp(sy, wy, 0.78)
            u2x, u2y = lerp(ex, mx, 0.80), lerp(ey, my, 0.80)
            tri(u1x, u1y, u2x, u2y, lerp(sx, ex, 0.72), lerp(sy, ey, 0.72), under)
            tri(u1x, u1y, lerp(wx, qx, 0.65), lerp(wy, qy, 0.65), u2x, u2y, under)

        line(sx, sy, wx, wy, rim, 1.1)
        line(wx, wy, tx, ty, rim, 1.0)

        if not self.baby and not far and up <= 0.25:
            for ci in range(4):
                ct = 0.22 + ci * 0.19
                bx1, by1 = lerp(sx, wx, ct), lerp(sy, wy, ct)
                bx2, by2 = lerp(ex, mx, ct), lerp(ey, my, ct)
                rect(lerp(bx1, bx2, 0.34), lerp(by1, by2, 0.34), 1, 1, WHITE)
                if ci < 3:
                    rect(lerp(bx1, bx2, 0.66), lerp(by1, by2, 0.66), 1, 1, WHITE)

    def _draw_folded_wing(self, ux, uy, nx, ny):
        s = self.s
        lift = self.wing_lift
        ruf = self.wing_ruffle * 0.75 * s
        cx, cy, half, bh = self.cx, self.cy, self.half, self.bh
        sx = cx + ux * half * 0.30 + nx * bh * 0.28
        sy = cy + uy * half * 0.30 + ny * bh * 0.28
        ax = cx - ux * half * 0.22 + nx * (bh * (0.62 + 0.66 * lift) + ruf)
        ay = cy - uy * half * 0.22 + ny * (bh * (0.62 + 0.66 * lift) + ruf)
        tx = cx - ux * half * 1.08 + nx * (bh * (0.20 + 0.48 * lift) + ruf * 0.6)
        ty = cy - uy * half * 1.08 + ny * (bh * (0.20 + 0.48 * lift) + ruf * 0.6)
        bx = cx - ux * half * 0.35 + nx * bh * 0.22
        by = cy - uy * half * 0.35 + ny * bh * 0.22
        if lift > 0.20:
            tri(sx, sy, ax, ay, bx, by, 0xd4dee8 if not self.baby else 0xb0a390)
            tri(bx, by, ax, ay, tx, ty, 0xc0ccd8 if not self.baby else 0x9e907c)
        col = 0x685848 if self.baby else 0x1a222e
        rim = 0x8e7c68 if self.baby else 0x5c748e
        ox, oy = nx * 1.2 * s, ny * 1.2 * s
        tri(sx + ox * 0.4, sy + oy * 0.4, ax + ox, ay + oy, bx + ox * 0.7, by + oy * 0.7, col)
        tri(bx + ox * 0.7, by + oy * 0.7, ax + ox, ay + oy, tx + ox * 0.6, ty + oy * 0.6, col)
        line(sx + ox * 0.4, sy + oy * 0.4, ax + ox, ay + oy, rim, 1)
        line(ax + ox, ay + oy, tx + ox * 0.6, ty + oy * 0.6, rim, 1)
        if not self.baby:
            for ci in (0.24, 0.50, 0.74):
                rect(lerp(sx, tx, ci) + nx * (bh * (0.30 + 0.28 * lift) + ruf * 0.5),
                     lerp(sy, ty, ci) + ny * (bh * (0.30 + 0.28 * lift) + ruf * 0.5), 1, 1, WHITE)

    def _draw_feet(self, ux, uy, nx, ny):
        s = self.s
        fx = self.cx - ux * self.half * 0.9 - nx * self.bh * 0.5
        fy = self.cy - uy * self.half * 0.9 - ny * self.bh * 0.5
        for k in (0.0, 3.14):
            a = math.sin(self.kick * 3 + k)
            if k == 0.0 and self.foot_wave > 0.05:
                fw = self.foot_wave
                wag = math.sin(g.time * 4.5 + self.phase)
                lx = fx - ux * lerp(5 + a * 3, 4.8 + wag * 1.8, fw) * s + nx * lerp(-(2 - a), 4.8 + wag * 1.8, fw) * s
                ly = fy - uy * lerp(5 + a * 3, 4.8 + wag * 1.8, fw) * s + ny * lerp(-(2 - a), 4.8 + wag * 1.8, fw) * s
                line(fx, fy, lx, ly, 0x3a404a, 1.6 * s)
                spread = lerp(2.8 + 1.2 * a, 3.8 + 0.8 * wag, fw) * s
                tx = lx - ux * 4.6 * s + nx * (2.8 * fw) * s
                ty = ly - uy * 4.6 * s + ny * (2.8 * fw) * s
                tri(lx, ly, tx + nx * spread, ty + ny * spread, tx - nx * spread, ty - ny * spread, 0x586476)
            else:
                lx = fx - ux * (5 + a * 3) * s - nx * (2 - a) * s
                ly = fy - uy * (5 + a * 3) * s - ny * (2 - a) * s
                line(fx, fy, lx, ly, 0x3a404a, 1.6 * s)
                spread = (2.8 + 1.2 * a) * s
                tx = lx - ux * 5 * s
                ty = ly - uy * 5 * s
                tri(lx, ly, tx + nx * spread, ty + ny * spread, tx - nx * spread, ty - ny * spread,
                    0x4d5562 if k == 0 else 0x3a404a)

    def _draw_body(self, ux, uy, nx, ny):
        s = self.s
        back, belly, headc, sheen, beakc, eyec = self.cols
        cx, cy, half, bh = self.cx, self.cy, self.half, self.bh
        circ(cx - ux * half * 1.15 + nx * 1.5 * s, cy - uy * half * 1.15 + ny * 1.5 * s, 2.6 * s, back)
        rs = (0.75, 0.95, 1.05, 1.0, 0.85) if self.baby else (0.62, 0.86, 1.0, 0.95, 0.78)
        for i in range(5):
            t = -1 + i * 0.5
            circ(cx + ux * half * t, cy + uy * half * t, bh * rs[i], back)
        boff = -0.42 + 0.52 * self.roll
        bsc = 0.58 + 0.14 * self.roll
        for i in range(5):
            t = -1 + i * 0.5
            r = bh * rs[i]
            circ(cx + ux * half * t + nx * r * boff, cy + uy * half * t + ny * r * boff, r * bsc, belly)
        if self.baby:
            for i in (-1, 0, 1):
                rect(cx + ux * i * 3 * s + nx * bh * 0.9, cy + uy * i * 3 * s + ny * bh * 0.9, 1, 1, sheen)
        else:
            for i in range(-3, 4):
                for j in (0, 1):
                    if (i + j) % 2 == 0:
                        d = 0.45 + j * 0.22 + 0.18 * self.roll
                        rect(cx + ux * i * 2.2 * s + nx * bh * d, cy + uy * i * 2.2 * s + ny * bh * d, 1, 1, WHITE)

    def _draw_neck_head(self, ux, uy, nx, ny):
        s = self.s
        back, belly, headc, sheen, beakc, eyec = self.cols
        fx0 = self.cx + ux * self.half * 0.75 + nx * self.bh * 0.3
        fy0 = self.cy + uy * self.half * 0.75 + ny * self.bh * 0.3
        hx, hy = self.px[0], self.py[0]
        ku = lerp(6.0, self.neck_ku, self.neck_arch)
        kn = lerp(0.0, self.neck_kn, self.neck_arch)
        kx = fx0 + ux * ku * s + nx * kn * s
        ky = fy0 + uy * ku * s + ny * kn * s
        prevx, prevy = fx0, fy0
        mx, my, qx, qy = fx0, fy0, ux, uy
        for i in range(1, 7):
            t = i / 6
            a = (1 - t) * (1 - t)
            b = 2 * (1 - t) * t
            c = t * t
            x = a * fx0 + b * kx + c * hx
            y = a * fy0 + b * ky + c * hy
            line(prevx, prevy, x, y, back, (6.2 - 2.2 * t) * s)
            if i == 3:
                mx, my, qx, qy = x, y, x - prevx, y - prevy
            prevx, prevy = x, y
        if not self.baby:
            ql = hypot(qx, qy) + 0.001
            qx /= ql
            qy /= ql
            for j in (-1, 0, 1):
                px_ = mx + qy * j * 1.3 * s
                py_ = my - qx * j * 1.3 * s
                line(px_ - qx * 0.9 * s, py_ - qy * 0.9 * s, px_ + qx * 0.9 * s, py_ + qy * 0.9 * s, WHITE, 1)
        dx, dy, hr = self.dx, self.dy, self.hr
        circ(hx, hy, hr, headc)
        circ(hx - dx * 0.8 * s, hy - 1.4 * s, hr * 0.55, sheen)
        bx, by = hx + dx * hr * 0.55, hy + dy * hr * 0.55
        pxn, pyn, w = -dy, dx, 2.2 * s
        if self.beak_open > 0.08:
            gap = self.beak_open * 1.6 * s
            tri(bx + pxn * w, by + pyn * w, bx, by, self.tipx + pxn * gap, self.tipy + pyn * gap, beakc)
            tri(bx, by, bx - pxn * w, by - pyn * w, self.tipx - pxn * gap, self.tipy - pyn * gap, beakc)
            line(bx, by, self.tipx + pxn * gap * 0.6, self.tipy + pyn * gap * 0.6, 0x8d98a5, 1)
        else:
            tri(bx + pxn * w, by + pyn * w, bx - pxn * w, by - pyn * w, self.tipx, self.tipy, beakc)
            line(bx, by, self.tipx, self.tipy, 0x8d98a5, 1)
        ex, ey = hx + dx * 1.4 * s, hy + dy * 1.4 * s - 1.3 * s
        if self.blink > 0:
            line(ex - 1.3 * s, ey, ex + 1.3 * s, ey, 0x22382c, 1)
        else:
            circ(ex, ey, max(1.0, 1.2 * s), eyec)
            rect(ex, ey - 1, 1, 1, WHITE)

    def draw(self):
        ux = math.cos(self.ang)
        uy = math.sin(self.ang)
        nx = uy
        ny = -ux
        if ny > 0:
            nx = -nx
            ny = -ny
        if not self.tucked:
            self._draw_feet(ux, uy, nx, ny)
        if self.flap_amp > 0.04:
            self.draw_wing(ux, uy, nx, ny, True)
        self._draw_body(ux, uy, nx, ny)
        if self.flap_amp <= 0.04 and self.wing_lift > 0.03:
            self.draw_wing(ux, uy, nx, ny, False)
        if self.rider is not None and self.rider.ride in ("climb", "ride", "hop_off"):
            self.rider.draw()
        self._draw_neck_head(ux, uy, nx, ny)
        if self.flap_amp > 0.04:
            self.draw_wing(ux, uy, nx, ny, False)
        if self.carry:
            draw_food(self.carry)

    def draw_air(self):
        # air bar over the player while diving (drawn over the dark of the deep)
        hx = self.px[0]
        hy = self.py[0]
        if self.player and self.under and g.mode == "play":
            m = max_air()
            fr = self.air / m
            if bless_active("air"):
                col = 0x74f8ff if int(g.time * 8) % 2 == 0 else 0xffffff
                fr = 1.0
            else:
                col = 0x6ee7ff if fr > 0.35 else (0xffd15c if fr > 0.18 else 0xff5050)
            w = 22
            x0 = int(hx - w / 2)
            y0 = int(hy - 15)
            rect(x0 - 1, y0 - 1, w + 2, 4, 0xa0000000)
            rect(x0, y0, int(w * fr), 2, col)


def draw_flier(x, y, f, flap, s):
    # a loon in the air: long and low, wings beating
    wy = math.sin(flap) * 10 * s
    # far wing (behind body)
    tri(x - f * 2 * s, y - 1.5 * s, x + f * 3 * s, y - 1.5 * s, x + f * 0.5 * s, y - 1.5 * s - wy * 0.85, 0x141820)
    for i in range(5):
        circ(x - f * (i * 3.5 - 4) * s, y + abs(i - 2) * 0.3, (5.2 - abs(i - 1.5) * 0.9) * s, BLACK)
    circ(x - f * 1 * s, y + 1.6 * s, 3.3 * s, WHITE)
    # subtle white back checkers & neck collar so the loon stands out against dark night skies
    circ(x - f * 2.5 * s, y - 1.5 * s, 1.1 * s, 0xd8e2ec)
    circ(x + f * 0.5 * s, y - 1.6 * s, 1.0 * s, 0xd8e2ec)
    line(x + f * 4 * s, y, x + f * 10 * s, y - 1, BLACK, 4 * s)
    line(x + f * 6.5 * s, y - 1.6 * s, x + f * 8.0 * s, y + 0.6 * s, 0xe8eff5, max(1, int(1.2 * s)))
    circ(x + f * 11 * s, y - 1, 3.4 * s, 0x111b16)
    tri(x + f * 13 * s, y - 2.4 * s, x + f * 13 * s, y + 0.4 * s, x + f * 18 * s, y - 0.6 * s, 0x30353c)
    circ(x + f * 12 * s, y - 2, 0.9 * s, 0xe8282c)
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
    "smallmouth": (12, 4.6, 38, 60, False, 0, (96, 196)),
    "largemouth": (20, 5.4, 32, 52, False, 0, (82, 185)),
    "trout": (25, 6.0, 34, 50, False, 0, (122, 196)),
    "golden": (60, 4.5, 60, 95, False, 0, (TOPB, 196)),
    "pearl": (40, 4.5, 0, 0, True, 1.1, None),
    "strider": (3, 3.0, 30, 26, False, 0, None),
    "midge": (5, 4.2, 22, 0, False, 0, None),
    "worm": (2, 3.6, 14, 0, False, 0, None),
    # the drop-off
    "cisco": (6, 2.8, 40, 60, False, 0, (250, 2000)),
    "walleye": (30, 4.5, 38, 55, False, 0, (270, 2000)),
    "burbot": (45, 4.0, 12, 34, True, 0, None),
    # the deep hole
    "sturgeon": (400, 7.0, 22, 40, False, 0, (470, 2000)),
    "bpearl": (1500, 4.5, 0, 0, True, 1.6, None),
    # Lake Muskoka cold-water species
    "smelt": (18, 2.8, 48, 66, False, 0, (TOPB, 225)),
    "pike": (95, 5.2, 46, 56, False, 0, (86, 250)),
    "whitefish": (140, 4.4, 38, 58, False, 0, (240, 465)),
    "laker": (650, 6.2, 34, 52, False, 0, (360, 2000)),
    "muskie": (1200, 7.4, 42, 62, False, 0, (240, 440)),
    "spearl": (4500, 4.8, 0, 0, True, 1.8, None),
    # Special storybook Rainbow Fish & rare sunken treasures
    "rainbow": (50, 4.8, 38, 48, False, 0, (TOPB + 6, 196)),
    "relic": (0, 5.2, 0, 0, True, 1.4, None),
}
CARRY = ("trout", "sturgeon", "laker", "muskie")  # bring these up to the surface to eat them
BIG_FISH = ("smallmouth", "largemouth", "trout", "walleye", "burbot", "sturgeon", "pike", "whitefish", "laker", "muskie")
DEEPV = (1, 3, 8)                    # shells are worth more the deeper the floor they're on
MUSKOKA_KINDS = ("smelt", "pike", "whitefish", "laker", "muskie", "spearl")
# Catch log order: key, display name, swatch color
SPECIES = (
    ("minnow", "MINNOW", 0xb9d3e6),
    ("leech", "LEECH", 0x6a4a5e),
    ("snail", "SNAIL", 0xc8a472),
    ("worm", "WORM", 0xe88a82),
    ("strider", "WATER STRIDER", 0x9ab8cc),
    ("midge", "MAYFLY", 0xfff0a0),
    ("perch", "YELLOW PERCH", 0xe9c43a),
    ("crayfish", "CRAYFISH", 0xd85838),
    ("mussel", "MUSSEL", 0x4c62a8),
    ("smallmouth", "SMALLMOUTH", 0x9c7c40),
    ("largemouth", "LARGEMOUTH", 0x5c9048),
    ("trout", "RAINBOW TROUT", 0xff8aa6),
    ("golden", "GOLDEN PERCH", 0xffd21f),
    ("pearl", "PEARL", 0xffd0f0),
    ("cisco", "CISCO", 0x9ad2e8),
    ("walleye", "WALLEYE", 0xd8c860),
    ("burbot", "BURBOT", 0x8e7c58),
    ("sturgeon", "STURGEON", 0x7a929e),
    ("bpearl", "BLACK PEARL", 0xc898ff),
)
MUSKOKA_SPECIES = (
    ("smelt", "RAINBOW SMELT", 0xb8dcf0, "SCHOOLING"),
    ("pike", "NORTHERN PIKE", 0x5c8c44, "PREDATOR"),
    ("whitefish", "LAKE WHITEFISH", 0xc8daf0, "DEEP BASIN"),
    ("laker", "LAKE TROUT", 0x628078, "DEEP TROPHY"),
    ("muskie", "MUSKELLUNGE", 0xb09644, "APEX TROPHY"),
    ("spearl", "SAPPHIRE PEARL", 0x74e8ff, "TRENCH GEM"),
)
ALL_SPECIES = list(SPECIES)
for _ms in MUSKOKA_SPECIES:
    ALL_SPECIES.append((_ms[0], _ms[1], _ms[2]))


def new_food(kind, x, y):
    v = KIND[kind][0]
    if kind in ("mussel", "pearl"):
        v *= DEEPV[depth()]
    if is_muskoka() and kind not in MUSKOKA_KINDS:
        # cold-water Lake Muskoka boosts shared species so every catch feels richer
        v *= 2 if kind in ("sturgeon", "bpearl", "mussel", "pearl") else 3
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
    # bottom dwellers spread across the full width of the lakebed
    for tries in range(10):
        x = 14 + rnd(W - 28)
        b = bed_y(x)
        if kind in ("mussel", "pearl", "bpearl", "spearl"):
            if b < LAKE.floor - 32:
                continue
        elif kind == "burbot":
            if b < SHALLOW + 140:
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


def spawn_midge(cx):
    # hovering mayfly/midge in the swarm above the waterline
    x = clamp(cx + rnd(88) - 44, 24, W - 24)
    y = WATER - 7 - rnd(18)
    f = new_food("midge", x, y)
    f["hx"] = x
    f["hy"] = y
    f["vx"] = rnd(16) - 8
    f["vy"] = rnd(8) - 4
    f["dir"] = 1 if rnd() < 0.5 else -1


def spawn_worm(x, y, vx, vy):
    # wriggling earthworm tossed off a passing fishing boat (worth 2 pts + Tasty Food / Gulp Chain!)
    f = new_food("worm", x, y)
    f["vx"] = vx
    f["vy"] = vy
    f["hx"] = rnd(6.28)
    f["hy"] = 9.0 + rnd(10.0)  # varied gentle sinking speeds once underwater
    f["dir"] = 1 if vx >= 0 else -1


def strider_max():
    return 1 + min(2, lv("lake") // 3)


def count_kind(k):
    n = 0
    for f in g.food:
        if f["kind"] == k:
            n += 1
    return n


CAP = {"snail": 4, "crayfish": 4, "mussel": 4, "smallmouth": 3, "largemouth": 2, "trout": 2,
       "burbot": 3, "cisco": 12, "walleye": 3, "sturgeon": 1,
       "smelt": 14, "pike": 3, "whitefish": 6, "laker": 2, "muskie": 1}


def species_cap(k):
    base = CAP.get(k, 99)
    if base >= 99 or k in ("sturgeon", "muskie"):
        return base
    return base + len(g.babies)

# Species unlocked as you level up HEALTHY LAKE (level -> label, kinds to spawn right away)
LAKE_UNLOCKS = {
    1: ("PERCH + CRAYFISH", ("perch", "crayfish")),
    2: ("MUSSELS", ("mussel",)),
    3: ("SMALLMOUTH BASS", ("smallmouth",)),
    4: ("LARGEMOUTH BASS", ("largemouth",)),
    5: ("RAINBOW TROUT", ("trout",)),
}


def lake_next_desc():
    nxt = LAKE_UNLOCKS.get(lv("lake") + 1)
    if nxt:
        return "MORE FOOD. NEXT: " + nxt[0]
    return "MORE FOOD IN THE LAKE"


def spawn_something():
    luck = lv("luck") + mlv("m_luck")
    lk = lv("lake")
    d = depth()
    r = rnd()
    if is_muskoka():
        if d >= 2 and r < 0.015 + 0.007 * luck and count_kind("spearl") == 0:
            spawn_bottom("spearl")
            return
        if r < 0.02 + 0.012 * luck and count_kind("golden") == 0:
            spawn_swimmer("golden")
            return
        if d >= 2 and r < 0.04 + 0.018 * luck and count_kind("bpearl") == 0:
            spawn_bottom("bpearl")
            return
        table = [
            ("smelt", 24),
            ("smallmouth", 12),
            ("crayfish", 8),
            ("pike", 11),
            ("mussel", 8),
        ]
        if d >= 1:
            table += [("whitefish", 14), ("walleye", 9), ("burbot", 7), ("muskie", 5)]
        if d >= 2:
            table += [("laker", 9), ("sturgeon", 4), ("whitefish", 6)]
    else:
        if d >= 2 and r < 0.012 + 0.006 * luck and count_kind("bpearl") == 0:
            spawn_bottom("bpearl")
            return
        if lk >= 1 and r < 0.015 + 0.01 * luck and count_kind("golden") == 0:
            spawn_swimmer("golden")
            return
        if lk >= 2 and r < 0.035 + 0.02 * luck and count_kind("pearl") == 0:
            spawn_bottom("pearl")
            return
        # species gradually fill the lake as you level up HEALTHY LAKE
        table = [("minnow", 30), ("leech", 9), ("snail", 12)]
        if lk >= 1:
            table += [("perch", 20), ("crayfish", 12)]
        if lk >= 2:
            table += [("mussel", 9)]
        if lk >= 3:
            table += [("smallmouth", 11)]
        if lk >= 4:
            table += [("largemouth", 8)]
        if lk >= 5:
            table += [("trout", 6)]
        if d >= 1:
            table += [("cisco", 18), ("walleye", 9), ("burbot", 7)]
        if d >= 2:
            table += [("cisco", 8), ("sturgeon", 5), ("mussel", 4)]
    tot = 0
    for k, w in table:
        tot += w
    picked = None
    for tries in range(5):
        r = rnd(tot)
        k = table[0][0]
        for tk, w in table:
            r -= w
            if r < 0:
                k = tk
                break
        if count_kind(k) < species_cap(k):
            picked = k
            break
    if picked is None:
        return
    k = picked
    if KIND[k][4]:
        spawn_bottom(k)
    elif k == "minnow":
        spawn_swimmer(k, 4 + int(rnd(4)))
    elif k == "smelt":
        spawn_swimmer(k, 4 + int(rnd(3)))
    elif k == "cisco":
        spawn_swimmer(k, 3 + int(rnd(3)))
    elif k == "whitefish":
        spawn_swimmer(k, 2 + int(rnd(2)))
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
        if f["kind"] == "worm":
            # tossed in an arc from the boat, then sinks slowly while wriggling toward the lakebed
            bot = bed_y(f["x"]) - 2.0
            if f["y"] < WATER + 1:
                f["vy"] += 220.0 * dt
                f["x"] = clamp(f["x"] + f["vx"] * dt, 10, W - 10)
                f["y"] += f["vy"] * dt
                if f["y"] >= WATER + 1:
                    f["vx"] *= 0.25
                    f["vy"] = f["hy"]
                    if rnd() < 0.35:
                        g.rings.append([f["x"], WATER, 0.7, 0.0])
            elif f["y"] < bot:
                f["vx"] *= math.exp(-3.5 * dt)
                f["vy"] = lerp(f["vy"], f["hy"], min(1.0, 4.0 * dt))
                f["x"] = clamp(f["x"] + (f["vx"] + math.sin(f["t"] * 4.5 + f["hx"]) * 10) * dt, 10, W - 10)
                f["y"] = min(bot, f["y"] + f["vy"] * dt)
            else:
                f["y"] = bot
                f["x"] = clamp(f["x"] + math.sin(f["t"] * 2.5 + f["hx"]) * 1.5 * dt, 10, W - 10)
            if f["life"] > 26.0:
                continue
            keep.append(f)
            continue
        if f["kind"] == "midge":
            # shimmering mayfly swarm hovering above the water
            if g.hatch <= 0:
                f["vy"] = lerp(f["vy"], -18.0, min(1.0, 3 * dt))
                f["x"] += math.sin(f["t"] * 6) * 14 * dt
                f["y"] += f["vy"] * dt
                if f["y"] < -12:
                    continue
            else:
                f["hx"] = clamp(f["hx"] + math.sin(f["t"] * 0.9) * 10 * dt, 22, W - 22)
                tx = f["hx"] + math.sin(f["t"] * 4.2 + f["hy"]) * 12
                ty = f["hy"] + math.cos(f["t"] * 5.6 + f["hx"] * 0.1) * 4.5
                f["vx"] += (tx - f["x"]) * 6 * dt
                f["vy"] += (ty - f["y"]) * 6 * dt
                f["vx"] *= math.exp(-3.2 * dt)
                f["vy"] *= math.exp(-3.2 * dt)
                f["x"] = clamp(f["x"] + f["vx"] * dt, 16, W - 16)
                f["y"] = clamp(f["y"] + f["vy"] * dt, WATER - 28, WATER - 5)
                if abs(f["vx"]) > 2:
                    f["dir"] = 1 if f["vx"] > 0 else -1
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
            elif f["kind"] == "relic":
                if rnd() < dt * 2.2:
                    g.bubbles.append([f["x"] + rnd(6) - 3, f["y"] - 2, 0.7 + rnd(0.5), rnd(6.28), True])
            f["y"] = bed_y(f["x"]) - (2.5 if f["kind"] == "burbot" else 2)
            keep.append(f)
            continue
        if f["kind"] not in ("leech", "golden", "rainbow") and rnd() < dt * 0.35:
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
        elif f["kind"] == "rainbow":
            dvy += math.sin(f["t"] * 2.6) * 16
            if rnd() < dt * 13:
                rc = (0xff9ec8, 0xffe47a, 0x8ef8b8, 0x8ad8ff, 0xd8a8ff)[int(g.time * 12 + rnd(5)) % 5]
                g.sparkles.append([f["x"] - f["dir"] * 6 + rnd(4) - 2, f["y"] + rnd(6) - 3,
                                   -f["dir"] * (4 + rnd(6)), -4 - rnd(6), rc, 0.75, 0.75])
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
        # swim off the edges after a while (golden/rainbow don't stay forever); deep fish stay in the deep
        leave = 14 if f["kind"] == "golden" else (24 if f["kind"] == "rainbow" else (1e9 if deep else 40))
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
        if l.limp > 0 or l.ride is not None:
            continue
        carrying = l.carry is not None
        if carrying and not (l.player and lv("neck") > 0):
            continue
        diet = 1e12
        if l.player:
            r = bite()
        elif l.baby:
            r = baby_bite()
            diet = baby_diet(1 if l.zoom > 0 else 0)
        else:
            r = 4.0 + lv("beak") * 0.5
        for f in g.food:
            if f["held"] or f["fade"] > 0.3 or f["v"] > diet:
                continue
            if f["kind"] in ("rainbow", "relic") and not l.player:
                continue
            if not l.player and not g.idle and f["kind"] in ("golden", "pearl", "bpearl", "spearl"):
                continue
            k = KIND[f["kind"]]
            if carrying and (k[5] > 0 or f["kind"] in CARRY):
                continue
            d = hypot(f["x"] - l.tipx, f["y"] - l.tipy)
            if d > r + k[1]:
                continue
            if k[5] > 0:
                pry_rate = 3.0 if (l.player and lv("shuck") > 0) else 2.0
                f["pry"] += g.dt * pry_rate  # (it also decays by dt each frame below)
                if f["pry"] >= k[5]:
                    if f["kind"] == "relic":
                        collect_relic(f)
                    else:
                        if l.player:
                            sfx("crunch")
                        eat(f, l)
                break
            if f["kind"] in CARRY:
                f["held"] = l
                l.carry = f
                if l.player:
                    sfx("chomp")
                    if f["kind"] == "muskie":
                        s = "MUSKIE! BRING IT UP!"
                    elif f["kind"] == "laker":
                        s = "LAKE TROUT! BRING IT UP!"
                    elif f["kind"] == "sturgeon":
                        s = "STURGEON! BRING IT UP!"
                    else:
                        s = "BRING IT UP!"
                    popup(l.tipx, l.tipy - 10, s, 0xfff2a0, 1.4)
                break
            if l.player:
                if f["kind"] in ("crayfish", "snail"):
                    sfx("crunch", 0.7)
                elif f["kind"] in ("smallmouth", "largemouth", "pike"):
                    sfx("chomp", 0.75)
                else:
                    sfx("gulp", 0.7)
            eat(f, l)
            break
    for f in g.food:
        if f["pry"] > 0:
            f["pry"] = max(0.0, f["pry"] - g.dt)


def collect_relic(f):
    if f in g.food:
        g.food.remove(f)
    rk = f.get("relic")
    if not rk or rk not in RELIC_BY:
        return
    r = RELIC_BY[rk]
    if rk not in g.relics:
        g.relics.append(rk)
    sfx("golden")
    sfx("frenzy", 0.75)
    popup(f["x"], f["y"] - 22, "SUNKEN TREASURE!", 0xffd94a, 2.8)
    popup(f["x"], f["y"] - 12, r[1] + "!", 0xffffff, 2.8)
    popup(f["x"], f["y"] - 2, r[2] + " (FOREVER)", 0x7dff8a, 3.0)
    for i in range(14):
        ang = i * 6.283 / 14
        sp = 18 + rnd(26)
        g.sparkles.append([f["x"], f["y"] - 2, math.cos(ang) * sp, math.sin(ang) * sp - 10,
                           0xffd94a if i % 2 == 0 else 0xfff6c0, 1.1, 1.1])
    if rk == "compass":
        g.loon.air = max_air()
    save_game()


def eat(f, l):
    if f in g.food:
        g.food.remove(f)
    ek = f["kind"]
    v = f["v"] * mult()
    third = False
    if ek in ("minnow", "smelt"):
        if lv("minnow") > 0:
            g.minnows += 1
            if g.minnows % 3 == 0:
                v *= 2
                third = True
        if bless_active("small"):
            v *= bless_small_mult()
    if ek in BIG_FISH:
        if has_relic("lure"):
            v *= 1.20
        if bless_active("big"):
            v *= bless_big_mult()
    shucked = False
    if ek in ("mussel", "pearl", "bpearl", "spearl"):
        if has_relic("lantern"):
            v *= 1.25
        if bless_active("pearls"):
            v *= 2.0
        if l.player and lv("shuck") > 0:
            v *= 1.5
            shucked = True
    chain_m = 1.0
    if l.player and lv("chain") > 0:
        g.chain += 1
        if g.chain > g.stats["best_chain"]:
            g.stats["best_chain"] = g.chain
        if g.chain >= 2:
            chain_m = 1.0 + 0.25 * (g.chain - 1)
            v *= chain_m
    if ek == "rainbow":
        g.stats["rainbows"] = g.stats.get("rainbows", 0) + 1
    else:
        eaten = g.stats["eaten"]
        eaten[ek] = eaten.get(ek, 0) + 1
    earn(v)
    col = 0xffffff if l.player else (0xffe0b0 if l.baby else 0xbfe8ff)
    if third:
        col = 0x7dff8a
    elif chain_m > 1.0:
        col = 0xffe14d if g.chain >= 5 else 0x8ef2ff
    if ek == "rainbow":
        col = 0xffb8f0
        sfx("golden")
        popup(f["x"], f["y"] - 16, "RAINBOW FISH!", 0xffb8f0, 2.2)
        for i in range(14):
            ang = i * 6.283 / 14
            rc = (0xff9ec8, 0xffe47a, 0x8ef8b8, 0x8ad8ff, 0xd8a8ff)[i % 5]
            g.sparkles.append([f["x"], f["y"], math.cos(ang) * 28, math.sin(ang) * 24 - 8, rc, 0.9, 0.9])
        if l.player and g.mode == "play" and g.tube is None:
            start_tube()
    elif ek == "golden":
        col = 0xffd94a
        sfx("golden")
        popup(f["x"], f["y"] - 16, "GOLDEN PERCH!", 0xffd94a, 1.8)
    elif f["kind"] == "pearl":
        col = 0xffd0f0
        sfx("golden")
        popup(f["x"], f["y"] - 16, "SHUCKED PEARL!" if shucked else "PEARL!", 0xffd0f0, 1.8)
    elif f["kind"] == "bpearl":
        col = 0xd8b0ff
        sfx("golden")
        popup(f["x"], f["y"] - 16, "SHUCKED BLACK PEARL!" if shucked else "BLACK PEARL!", 0xd8b0ff, 2.2)
    elif f["kind"] == "spearl":
        col = 0x7ceeff
        sfx("golden")
        popup(f["x"], f["y"] - 16, "SHUCKED SAPPHIRE PEARL!" if shucked else "SAPPHIRE PEARL!", 0x7ceeff, 2.5)
    elif shucked:
        popup(f["x"], f["y"] - 14, "SHUCKED!", 0x9fe0ff, 1.1)
    elif f["kind"] in CARRY:
        if l.player:
            sfx("gulp")
        if f["kind"] == "muskie":
            popup(l.px[0], l.py[0] - 20, "MONSTER MUSKIE!!", 0xffe14d, 1.6)
        elif f["kind"] == "laker":
            popup(l.px[0], l.py[0] - 20, "LAKE TROUT!!", 0x9fe8ff, 1.4)
        else:
            popup(l.px[0], l.py[0] - 20, "GULP!!" if f["kind"] == "sturgeon" else "GULP!", 0xfff2a0, 1.2)
    label = "+" + fmt_gain(v)
    if chain_m > 1.0:
        label += " x" + str(int(chain_m * 100 + 0.5) / 100)
    popup(f["x"], f["y"] - 6, label, col, 1.0)
    if f["y"] >= WATER:
        for i in range(5 if shucked else 3):
            g.bubbles.append([f["x"] + rnd(4) - 2, f["y"], rnd(1) + 0.5, rnd(6.28)])
    if l.baby and g.mode == "play":
        l.forage_cd = 0.45 if l.zoom > 0 else (1.1 + rnd(0.5))
        l.goal = None
    if l.player and g.mode == "play" and lv("ride") > 0:
        if l.rider is not None and l.rider.ride == "ride":
            feed_chick(l.rider, v * 0.5, riding=True)
        elif l.under or f["kind"] in CARRY:
            g.dive_pts += v
            if f["kind"] in CARRY:
                g.dive_carried = True


def earn(v):
    g.points += v
    g.total += v
    g.day_pts += v
    if int(g.day_pts) > g.stats["best_day"]:
        g.stats["best_day"] = int(g.day_pts)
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


def draw_relic_icon(rk, x, y, world=True):
    # hand-drawn miniature cottagecore sunken treasure (drawn in world or UI space)
    if world:
        r_fn, c_fn, l_fn, t_fn = rect, circ, line, tri
    else:
        r_fn, c_fn, l_fn, t_fn = _rect, _circ, _line, _tri
    if rk == "bobber":
        # vintage red-and-white round fishing bobber
        c_fn(x, y - 1, 3.6, 0xf4f0e4)
        c_fn(x, y - 2.3, 3.0, 0xd83a30)
        r_fn(x - 3, y - 1, 6, 1, 0xb82820)
        r_fn(x - 1, y - 5.5, 2, 2, 0xd8a840)
        r_fn(x - 1.5, y - 3.5, 1, 1, 0xffc0b8)
    elif rk == "spoon":
        # shiny Kawartha Dairy ice-cream spoon
        l_fn(x - 4, y + 1, x + 1, y - 2, 0xd8e4ee, 1.5)
        c_fn(x + 2.5, y - 2.8, 2.4, 0xeef6ff)
        c_fn(x + 2.2, y - 3.6, 1.5, 0xffa8c8)
        r_fn(x + 2, y - 4, 1, 1, 0xffffff)
    elif rk == "lure":
        # vintage hammered brass fishing lure + red bead
        c_fn(x - 1, y - 1.5, 3.0, 0xd8a432)
        c_fn(x + 1.5, y - 2.5, 2.2, 0xffda64)
        r_fn(x + 1, y - 3, 1.5, 1, 0xfff8c8)
        c_fn(x - 4, y - 0.5, 1.2, 0xe03a30)
        l_fn(x - 4, y, x - 6, y + 2, 0x9aa6b4, 1)
    elif rk == "compass":
        # antique brass pocket compass with red north needle
        c_fn(x, y - 1.5, 4.0, 0xc8962e)
        c_fn(x, y - 1.5, 2.9, 0xf2e8c8)
        l_fn(x, y - 1.5, x + 1.8, y - 3.2, 0xd83228, 1.2)
        l_fn(x, y - 1.5, x - 1.5, y + 0.2, 0x2c3440, 1)
        r_fn(x - 1, y - 6.2, 2, 1.5, 0xe8bc52)
    elif rk == "lantern":
        # weathered cottage brass oil lantern with warm ember glow
        r_fn(x - 3, y - 0.5, 6, 2.5, 0x8a5e28)
        r_fn(x - 2.5, y - 5.0, 5, 4.5, 0xd8c890)
        c_fn(x, y - 2.8, 1.6, 0xffc84a)
        r_fn(x - 3, y - 6.2, 6, 1.5, 0x7a5020)
        l_fn(x - 2, y - 6, x, y - 8, 0xb88a3c, 1)
        l_fn(x + 2, y - 6, x, y - 8, 0xb88a3c, 1)
    elif rk == "paddle":
        # varnished cedar canoe paddle with classic red dipped tip
        l_fn(x - 4.5, y - 5.0, x + 1.5, y - 0.5, 0x9e6232, 1.6)
        t_fn(x + 0.5, y - 1.5, x + 5.5, y + 1.0, x + 2.5, y + 2.2, 0xb8743c)
        r_fn(x + 3.2, y + 0.2, 2.5, 1.6, 0xc8382c)
        r_fn(x - 5.5, y - 5.8, 2, 1.2, 0x7a4420)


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
    elif k == "smallmouth":
        # bronzeback: warm bronze-olive body, subtle dark tiger bars, spiny dorsal, signature red eye
        draw_fish(x, y, d, 14, 3.8, 0x8a6d38, 0xd8cba0, 0x6c542a)
        for j in (-3, -1, 1, 3):
            rect(x + j * 1.5, y - 3.0, 1, 3.5, 0x4e3c1e)
        tri(x - d * 2, y - 3.2, x + d * 3, y - 3.2, x - d * 1, y - 5.8, 0x6c542a)
        rect(x + d * 5.2, y - 1.1, 1, 1, 0xd84028)
    elif k == "largemouth":
        # bucketmouth: chunky mossy-green body, bold dark lateral stripe, double dorsal, big jaw
        draw_fish(x, y, d, 18, 4.8, 0x4f7a3e, 0xe2ebd4, 0x3b5e2e)
        line(x - d * 7, y, x + d * 6, y, 0x1e3818, 1.5)
        for j in (-2, 0, 2):
            rect(x + j * 2.4, y - 0.8, 2, 1.6, 0x182e14)
        tri(x - d * 2, y - 4.0, x + d * 3, y - 4.0, x + d * 0.5, y - 7.0, 0x3b5e2e)
        tri(x - d * 6, y - 3.6, x - d * 2, y - 3.6, x - d * 4.5, y - 6.0, 0x456b36)
        line(x + d * 5.5, y + 1.4, x + d * 9.0, y + 0.8, 0x1e3418, 1.3)
        rect(x + d * 7.8, y + 1.5, 2, 1, 0xc8d8b8)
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
    elif k == "worm":
        # wriggling pinkish-brown nightcrawler with pale band
        for i in range(5):
            wx = x + (i - 2) * 1.5 * d
            wy = y + math.sin(t * 9.5 + i * 1.2 + f["hx"]) * 1.1
            col = 0xf4b2a4 if i == 2 else (0xe48476 if i % 2 == 0 else 0xc8685c)
            circ(wx, wy, 1.1 if i == 2 else 0.95, col)
    elif k == "midge":
        # delicate hovering mayfly/midge with rapid shimmering translucent wings
        flap = math.sin(t * 42)
        wy = -2.2 if flap > 0 else 0.8
        line(x - 1.2, y - 0.5, x - 3.0, y + wy, 0xc8fffbe8, 1)
        line(x + 1.2, y - 0.5, x + 3.0, y + wy, 0xc8fffbe8, 1)
        circ(x, y, 1.0, 0xfff0a8)
        rect(x - d * 1.5, y, 1, 1, 0xd8b860)
        if int(t * 10) % 3 == 0:
            rect(x, y - 1, 1, 1, 0xffffff)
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
    elif k == "smelt":
        # slender icy-silver schooling smelt with iridescent teal-lavender sheen
        y += math.sin(t * 9) * 0.4
        draw_fish(x, y, d, 9, 2.0, 0xc4ddf0, 0xf6fcff, 0x92b4d0)
        rect(x - 3, y - 1.5, 6, 1, 0x78aed8)
        rect(x - 2, y - 0.5, 4, 1, 0xd8e6ff)
    elif k == "pike":
        # long olive-emerald ambush predator with pale cream spots & duckbill snout
        draw_fish(x, y, d, 20, 3.5, 0x466e3a, 0xdce8cc, 0xa26634)
        for j in (-3, -1, 1, 3):
            rect(x + j * 2.2, y - 1.5 + (j % 2), 2, 1, 0xe8e4a8)
        tri(x - d * 7, y - 2.8, x - d * 3, y - 2.8, x - d * 6, y - 5.2, 0xa26634)
        tri(x + d * 9.5, y - 1.4, x + d * 9.5, y + 1.4, x + d * 13.5, y + 0.2, 0x4c743e)
        rect(x + d * 7.5, y - 1.1, 1, 1, 0xffe460)
    elif k == "whitefish":
        # plump gleaming silver-blue cold-water fish
        draw_fish(x, y, d, 14, 4.0, 0xb4cde2, 0xf2f8ff, 0x86a0ba)
        line(x - d * 5, y - 2.8, x + d * 4, y - 2.5, 0x5c7c9e, 1.4)
        tri(x - d * 1, y - 3.6, x + d * 2.5, y - 3.6, x - d * 0.5, y - 6.2, 0x86a0ba)
    elif k == "laker":
        # deep cold-water Lake Trout: dark slate-olive, pale cream speckles, crimson white-edged fins
        draw_fish(x, y, d, 24, 5.0, 0x48625c, 0xc8dad2, 0x627a72)
        for j in range(6):
            rect(x - d * (8 - j * 3), y - 2.8 + (j % 2) * 1.5, 1.5, 1, 0xeef0c8)
        tri(x - d * 2, y - 4.4, x + d * 3, y - 4.4, x - d * 0.5, y - 7.2, 0x5c746c)
        tri(x - d * 4, y + 3.8, x + d * 1, y + 3.8, x - d * 2.5, y + 6.5, 0xd85838)
        line(x - d * 4, y + 5.8, x - d * 1.5, y + 6.5, 0xf6f6ec, 1)
        rect(x + d * 9.2, y - 1.2, 1.2, 1.2, 0xffe8a0)
    elif k == "muskie":
        # Muskellunge: huge fierce bronze-olive torpedo with dark tiger bars & crimson-tipped tail
        draw_fish(x, y, d, 32, 5.2, 0x8a7c3e, 0xe8e2c4, 0xb84830)
        for j in range(6):
            rect(x - d * (10 - j * 3.8), y - 4.2, 1.5, 5.5, 0x3a3216)
        tri(x - d * 11, y - 4.0, x - d * 5, y - 4.0, x - d * 9.5, y - 7.5, 0xb84830)
        tri(x - d * 10, y + 3.6, x - d * 5, y + 3.6, x - d * 8.5, y + 6.5, 0xb84830)
        tri(x + d * 15, y - 2.2, x + d * 15, y + 2.2, x + d * 21, y + 0.4, 0x7c6e34)
        line(x + d * 13, y + 1.2, x + d * 20, y + 0.8, 0x2c2410, 1.2)
        circ(x + d * 12.5, y - 1.4, 1.2, 0xffd84a)
        rect(x + d * 12.5, y - 1.5, 1, 1, 0x101010)
    elif k in ("mussel", "pearl", "bpearl", "spearl"):
        open_ = 0.6 + 0.4 * math.sin(t * 2)
        if f["pry"] > 0:
            open_ += f["pry"] * 2
        dark = k == "bpearl"
        saph = k == "spearl"
        c1 = 0x162442 if saph else (0x1c1c2c if dark else 0x26305a)
        c2 = 0x223864 if saph else (0x2c2c44 if dark else 0x33417a)
        circ(x - 2, y - 1.5, 2.6, c1)
        circ(x + 2, y - 1.5, 2.6, c1)
        circ(x, y - 2.2, 2.8, c2)
        if k == "pearl":
            glow = 0.5 + 0.5 * math.sin(t * 3)
            circ(x, y - 4, 5 + glow * 2, 0x30ffd8f0)
            circ(x, y - 3.5 - open_, 1.6, 0xfff4fb)
        elif dark:
            circ(x, y - 3.5 - open_, 1.8, 0x3a2c52)
            rect(x - 1, y - 4.5 - open_, 1, 1, 0xc8a0ff)
        elif saph:
            glow = 0.5 + 0.5 * math.sin(t * 3.5)
            circ(x, y - 4, 6 + glow * 2.5, 0x3664e4ff)
            circ(x, y - 3.6 - open_, 2.0, 0x58dcff)
            rect(x - 0.5, y - 4.5 - open_, 1.5, 1.5, 0xffffff)
        else:
            line(x - 3, y - 3.2 - open_ * 0.5, x + 3, y - 3.2 - open_ * 0.5, 0x5a6aa8, 1)
        if f["pry"] > 0:
            p = f["pry"] / KIND[k][5]
            rect(x - 5, y + 3, 10, 2, 0x90000000)
            rect(x - 5, y + 3, int(10 * p), 2, 0xffe08a)
    elif k == "rainbow":
        # Storybook Rainbow Fish: iridescent pastel bands + signature gleaming silver scale
        y += math.sin(t * 6) * 0.6
        pal = (0xff8ec4, 0xffd86a, 0x7ef2b0, 0x78d4ff, 0xc89eff)
        sh = int(t * 5)
        tx = x - d * 7.5
        tri(tx + d * 1, y, tx - d * 5.0, y - 4.2, tx - d * 5.0, y + 4.2, pal[(sh + 3) % 5])
        tri(x - d * 1, y - 3.6, x + d * 3, y - 3.6, x - d * 2, y - 6.8, pal[(sh + 1) % 5])
        for i in range(6):
            tt = i / 5.0
            cx = x - d * 7.0 + d * 14.0 * tt
            rr = 4.1 * (0.55 + 0.45 * math.sin(tt * 3.0)) * 0.92
            circ(cx, y, max(1.2, rr), pal[(i + sh) % 5])
        circ(x + d * 1.5, y + 1.5, 2.1, 0xf8fcff)
        # gleaming silver-white storybook scale on flank
        circ(x - d * 0.5, y - 0.5, 1.5, 0xffffff)
        if int(t * 8) % 2 == 0:
            rect(x - d * 0.5 - 2, y - 0.5, 5, 1, 0xffffff)
            rect(x - d * 0.5, y - 2.5, 1, 5, 0xffffff)
        rect(x + d * 5.4, y - 1.1, 1, 1, 0x1a1a28)
    elif k == "relic":
        # rare sunken cottage treasure half-buried on the lakebed
        glow = 0.5 + 0.5 * math.sin(t * 3.5)
        circ(x, y - 2, 6.5 + glow * 2.5, 0x2cffdc74)
        draw_relic_icon(f.get("relic", "bobber"), x, y, True)
        if int(t * 5) % 3 == 0:
            rect(x + math.sin(t * 9) * 4, y - 4 + math.cos(t * 7) * 2, 1, 1, 0xfff8c8)
        if f["pry"] > 0:
            p = f["pry"] / KIND[k][5]
            rect(x - 6, y + 4, 12, 2, 0xa0000000)
            rect(x - 6, y + 4, int(12 * p), 2, 0xffd94a)


# ---------------------------------------------------------------- helpers (other loons)


def clear_helpers():
    for h in g.helpers:
        if h["loon"]:
            h["loon"].drop()
    g.helpers = []


def all_loons():
    out = [g.loon]
    for h in g.helpers:
        if h["loon"]:
            out.append(h["loon"])
    for b in g.babies:
        out.append(b)
    return out


def feed_chick(b, bonus, riding=False):
    bonus = max(0.1 if g.idle else 1.0, bonus)
    earn(bonus)
    g.stats["chicks_fed"] = g.stats.get("chicks_fed", 0) + 1
    was_zoom = b.zoom > 0
    if riding:
        b.zoom = min(12.0, max(8.0, b.zoom + 4.0))
        b.ride_fed_t = 2.2
    else:
        b.zoom = 10.0
    b.air = baby_air()
    b.rest = False
    b.wait_t = 0.0
    b.fed_t = 0.55
    b.feed_cd = 1.5
    sfx("chirp", 0.65)
    if riding:
        popup(b.px[0], b.py[0] - 18, "YUM! +" + fmt_gain(bonus), 0xffd27d, 1.2)
    else:
        popup(b.px[0], b.py[0] - 18, "FED CHICK! +" + fmt_gain(bonus), 0xffd27d, 1.5)
        if not was_zoom:
            popup(b.px[0], b.py[0] - 28, "ZOOMIES!", 0xffe896, 1.3)
    for k in range(5):
        g.drops.append([b.px[0] + rnd(6) - 3, b.py[0] - 2, rnd(44) - 22, -26 - rnd(28), 0.0])


def check_chick_feed():
    if lv("ride") <= 0 or g.dive_pts <= 0:
        return
    l = g.loon
    if l.under or l.airborne > 0:
        return
    if g.surf_t > 1.8:
        g.dive_pts = 0.0
        g.dive_carried = False
        return
    best = None
    bd = 58.0
    for b in g.babies:
        if b.under or b.feed_cd > 0:
            continue
        d = abs(b.px[0] - l.px[0])
        if b.wait_t > 0:
            d -= 12.0
        if d < bd:
            bd = d
            best = b
    if best is not None:
        rate = 0.5 if g.dive_carried else 0.35
        feed_chick(best, g.dive_pts * rate, riding=(best is l.rider and best.ride in ("climb", "ride")))
        g.dive_pts = 0.0
        g.dive_carried = False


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
        b = g.babies.pop()
        b.drop()
        if g.loon.rider is b:
            g.loon.rider = None
    ma = baby_air()
    my = baby_maxy()
    for b in g.babies:
        b.zoom = max(0.0, b.zoom - g.dt)
        b.wait_t = max(0.0, b.wait_t - g.dt)
        b.fed_t = max(0.0, b.fed_t - g.dt)
        b.feed_cd = max(0.0, b.feed_cd - g.dt)
        b.forage_cd = max(0.0, b.forage_cd - g.dt)
        if g.mode == "tree" and (b.ride is not None or b.idle_act is not None or (not b.under and abs(b.cy - (WATER + 1)) < 7)):
            b.update_ride(g.loon)
        elif g.mode == "title" and (b.idle_act is not None or (not b.under and abs(b.cy - (WATER + 1)) < 7)):
            b.update_idle(g.loon)
        elif g.mode == "play" and b.update_play_ride(g.loon):
            pass
        else:
            if b.ride is not None:
                if g.loon.rider is b:
                    g.loon.rider = None
                b.ride = None
                b.tucked = False
            sp = baby_speed() * (1.48 if b.zoom > 0 else 1.0)
            bmy = my + (65 if b.zoom > 0 else 0)
            bdiet = baby_diet(1 if b.zoom > 0 else 0)
            if g.mode == "play" and b.wait_t > 0 and g.loon.under and b.zoom <= 0:
                tx = clamp(g.loon.cx + (b.idx - 0.5) * 14, 24, W - 24)
                ty = WATER - 8
            elif g.mode == "play" and b.forage_cd > 0 and b.carry is None:
                p = g.loon
                tx = clamp(p.px[0] - p.face * (18 + b.idx * 12), 20, W - 20)
                ty = WATER - 8
            else:
                tx, ty = ai_target(b, ma, bmy, bdiet)
            b.update(tx, min(ty, bmy), g.mode == "play", sp, ma)


def call():
    sfx("tremolo", 0.78)
    g.stats["calls"] = g.stats.get("calls", 0) + 1
    g.calltext = 2.0
    for i in range(6):
        g.rings.append([g.loon.px[0], g.loon.py[0], 2.0 + i * 0.1, 0.0, True])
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
            if f["held"] or f in claimed or f["x"] < 4 or f["x"] > W - 4 or f["kind"] in ("midge", "relic"):
                continue
            if f["kind"] == "rainbow" and not l.player:
                continue
            if not l.player and not g.idle:
                if f["kind"] in ("golden", "pearl", "bpearl", "spearl"):
                    continue
                if hypot(f["x"] - g.loon.px[0], f["y"] - g.loon.py[0]) < 56:
                    continue
                if hypot(f["x"] - g.mx, f["y"] - (g.my + g.cy)) < 46:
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
    g.rings.append([x, WATER, 1.2, 0.0])


def spawn_feather(x, y):
    # tiny pale down-feather that drifts lazily onto the lake while preening
    g.feathers.append([x + rnd(4) - 2, y - 1 - rnd(2), rnd(12) - 6, -10 - rnd(6), rnd(6.28), 3.2])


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
    for f in g.feathers:
        f[5] -= dt
        if f[1] < WATER - 0.5:
            f[0] += (f[2] + math.sin(g.time * 4.5 + f[4]) * 9) * dt
            f[2] *= math.exp(-2.5 * dt)
            f[3] = min(9.0, f[3] + 22 * dt)
            f[1] += f[3] * dt
            if f[1] >= WATER - 0.5:
                f[1] = WATER - 0.5
        else:
            f[0] += math.sin(g.time * 1.2 + f[4]) * 1.5 * dt
        if f[5] > 0:
            keep.append(f)
    g.feathers = keep[-14:]
    keep = []
    for z in g.zs:
        z[3] -= dt
        z[1] -= 7.5 * dt
        if z[3] > 0:
            keep.append(z)
    g.zs = keep[-8:]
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
    keep = []
    for sp in g.sparkles:
        sp[0] += sp[2] * dt
        sp[1] += sp[3] * dt
        sp[2] *= math.exp(-2.5 * dt)
        sp[3] *= math.exp(-2.0 * dt)
        sp[5] -= dt
        if sp[5] > 0:
            keep.append(sp)
    g.sparkles = keep[-60:]


# ---------------------------------------------------------------- saving


def default_stats():
    return {
        "eaten": {},
        "best_day": 0,
        "deepest": 0,
        "best_chain": 0,
        "calls": 0,
        "chicks_fed": 0,
        "leaps": 0,
        "gasps": 0,
        "rainbows": 0,
    }


def load_stats(raw):
    st = default_stats()
    if isinstance(raw, dict):
        for k in st:
            if k == "eaten":
                if isinstance(raw.get("eaten"), dict):
                    st["eaten"] = {ek: int(ev) for ek, ev in raw["eaten"].items()}
            elif k in raw:
                st[k] = int(raw[k])
    return st


def load_relics(raw):
    out = []
    if isinstance(raw, list):
        for rk in raw:
            if rk in RELIC_BY and rk not in out:
                out.append(rk)
    return out


def load_meta(raw):
    out = {}
    if isinstance(raw, dict):
        for k in raw:
            if k in META_BY:
                out[k] = int(raw[k])
    return out


def copy_dict(d):
    out = {}
    for k in d:
        out[k] = d[k]
    return out


def make_save_dict():
    return {"v": 2, "points": g.points, "total": g.total, "lv": copy_dict(g.lv), "time": g.played, "day": g.day,
            "lake": g.lake, "relics": list(g.relics), "stats": g.stats, "auto_day": g.auto_day,
            "gfeathers": g.gfeathers, "seasons": g.seasons, "meta": copy_dict(g.meta)}


def save_game():
    if TEST:
        return
    data = make_save_dict()
    g.save = data
    save(data)


def reset_progress():
    g.points = 0.0
    g.total = 0.0
    g.lv = {}
    g.played = 0.0
    g.day = 0
    g.lake = 0
    LAKE.name = LAKES[0]["name"]
    g.minnows = 0  # minnows eaten since MINNOW MUNCH, for every 3rd one
    g.relics = []
    g.auto_day = False
    g.auto_cd = 0.0
    g.was_idle = False
    g.gfeathers = 0
    g.seasons = 0
    g.meta = {}
    g.show_migrate = False
    g.sure_mig = 0.0
    g.stats = default_stats()


def _quit():
    if g.mode == "travel" and g.travel is not None and not g.travel["swapped"]:
        g.lake = g.travel["dest"]
    if g.mode in ("play", "dusk", "tree", "travel"):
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
    g.show_stats = False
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
    g.feathers = []
    g.zs = []
    g.rings = []
    g.pops = []
    g.sparkles = []
    g.log = []
    g.tube = None
    g.travel = None
    g.played_lake = False
    g.bless = None
    g.bless_t = 0.0
    g.rainbow_ats = []
    g.relic_at = -1.0
    g.spawn_t = 0.0
    g.call_left = 0.0
    g.call_cd = 0.0
    g.calltext = 0.0
    g.told_call = False
    g.frenzy = 0.0
    g.next_frenzy = 80 + rnd(40)
    g.hatch = 0.0
    g.hatch_at = -1.0
    g.hatch_x = 160.0
    g.hatch_spawn = 0.0
    g.boat = None
    g.boat_at = -1.0
    g.boat_banner = 0.0
    g.dash_cd = 0.0
    g.chain = 0
    g.surf_t = 0.0
    g.dive_pts = 0.0
    g.dive_carried = False
    g.idle = False
    g.idle_t = 0.0
    g.last_mx = 160
    g.last_my = 120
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


def start(fresh, dest_lake=None):
    if fresh:
        reset_progress()
        set_lake(0, respawn=True)
        g.loon.air = max_air()
        g.played_lake = True
        start_day()
        return
    cur_lake = g.lake
    if g.save:
        g.points = g.save.get("points", 0)
        g.total = g.save.get("total", 0)
        g.lv = copy_dict(g.save.get("lv", {}))
        g.played = g.save.get("time", 0)
        g.day = g.save.get("day", 0)
        g.stats = load_stats(g.save.get("stats"))
        g.relics = load_relics(g.save.get("relics"))
        g.auto_day = bool(g.save.get("auto_day", False))
        g.gfeathers = int(g.save.get("gfeathers", 0))
        g.seasons = int(g.save.get("seasons", 0))
        g.meta = load_meta(g.save.get("meta"))
        apply_meta_starts()
        sv_lk = int(g.save.get("lake", 0))
        cur_lake = sv_lk if lake_unlocked(sv_lk) else 0
    dest = cur_lake if dest_lake is None else (dest_lake if lake_unlocked(dest_lake) else 0)
    was_playing = g.played_lake
    g.played_lake = True
    if not was_playing and not TEST:
        set_lake(dest, respawn=True)
        g.loon.air = max_air()
        g.day_pts = -1.0
        update_babies()
        save_game()
        start_travel(dest, arrive_only=True)
        return
    if was_playing and dest != cur_lake and not TEST:
        set_lake(cur_lake, respawn=True)
        g.day_pts = -1.0
        place_loon(g.loon, clamp(g.loon.cx, 64, W - 64), 1 if g.loon.cx < W * 0.65 else -1)
        update_babies()
        for i in range(len(g.babies)):
            place_loon(g.babies[i], clamp(g.loon.cx - g.loon.face * (18 + i * 12), 28, W - 28), g.loon.face)
        start_travel(dest, arrive_only=False)
        return
    set_lake(dest, respawn=True)
    g.loon.air = max_air()
    g.mode = "tree"
    g.day_pts = -1.0  # no "day N is over" summary: we're just back
    g.loon.reset_idle()
    save_game()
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
        if is_muskoka():
            for i in range(2):
                spawn_swimmer("smelt", 8)
            if depth() >= 1:
                spawn_swimmer("whitefish", 3)
            else:
                spawn_swimmer("smallmouth", 2)
            spawn_swimmer("pike", 1)
        else:
            for i in range(2):
                spawn_swimmer("minnow", 8)
            if lv("lake") >= 1:
                spawn_swimmer("perch", 3)
            if lv("lake") >= 3:
                spawn_swimmer("smallmouth", 1)
        popup(160, 90, "FRENZY! POINTS x2", 0xffe14d, 2.5)


def hatch_tick():
    dt = g.dt
    if g.hatch > 0:
        g.hatch -= dt
        g.hatch_spawn -= dt
        if g.hatch > 2.0 and g.hatch_spawn <= 0 and count_kind("midge") < 16:
            g.hatch_spawn = 0.65
            spawn_midge(g.hatch_x)
        return
    if g.hatch_at < 0:
        return
    left = g.hatch_at - g.day_t
    if left < 2.5:
        # golden ripples & rising pupae near the surface telegraph the hatch
        if rnd() < dt * 10:
            rx = g.hatch_x + rnd(64) - 32
            g.rings.append([rx, WATER, 0.9, 0.0])
            g.bubbles.append([rx, WATER + 10 + rnd(12), 0.7, rnd(6.28)])
    if left <= 0:
        g.hatch = 13.0
        g.hatch_at = -1.0
        g.hatch_spawn = 0.7
        sfx("frenzy", 0.6)
        for i in range(15):
            spawn_midge(g.hatch_x)
        popup(g.hatch_x, WATER + 14, "MAYFLY HATCH! SPACE TO LEAP!", 0xfff0a0, 2.2)


def spawn_boat():
    side = 1 if rnd() < 0.5 else -1
    g.boat = {
        "x": -36.0 if side > 0 else W + 36.0,
        "f": side,
        "drop_x": 85 + rnd(W - 170),
        "dumped": False,
        "dump_t": 0.0,
        "wake_t": 0.0,
    }


def boat_tick():
    dt = g.dt
    g.boat_banner = max(0.0, g.boat_banner - dt)
    if g.boat is None:
        if g.boat_at >= 0 and g.day_t >= g.boat_at:
            g.boat_at = -1.0
            spawn_boat()
        return
    b = g.boat
    b["x"] += b["f"] * 38.0 * dt
    b["wake_t"] -= dt
    if b["wake_t"] <= 0:
        b["wake_t"] = 0.14
        stern = b["x"] - b["f"] * 18
        if 4 < stern < W - 4:
            g.rings.append([stern, WATER, 0.9, 0.0])
            g.drops.append([stern, WATER - 1, -b["f"] * (18 + rnd(18)), -16 - rnd(18), 0.0])
    if not b["dumped"] and ((b["f"] > 0 and b["x"] >= b["drop_x"]) or (b["f"] < 0 and b["x"] <= b["drop_x"])):
        b["dumped"] = True
        b["dump_t"] = 0.9
        g.boat_banner = 10.0
        dx = b["x"] + b["f"] * 4
        splash(dx, 9)
        sfx("splash", 0.55)
        for i in range(24):
            spawn_worm(dx + rnd(14) - 7, WATER - 7 - rnd(4),
                       b["f"] * (10 + rnd(18)) + rnd(92) - 46, -28 - rnd(42))
        popup(dx, WATER + 14, "FISHING BOAT! FREE WORMS!", 0xffb8a8, 2.4)
    if b["dump_t"] > 0:
        b["dump_t"] = max(0.0, b["dump_t"] - dt)
    if (b["f"] > 0 and b["x"] > W + 44) or (b["f"] < 0 and b["x"] < -44):
        g.boat = None


def eligible_relics():
    d = depth()
    musk = is_muskoka()
    out = []
    for r in RELICS:
        rk, _, _, _, min_d, musk_only, _ = r
        if rk in g.relics:
            continue
        if d < min_d:
            continue
        if musk_only and not musk:
            continue
        out.append(r)
    return out


def spawn_relic():
    elig = eligible_relics()
    if not elig or count_kind("relic") > 0:
        return
    r = elig[int(rnd(len(elig)))]
    rk = r[0]
    for tries in range(12):
        x = 18 + rnd(W - 36)
        b = bed_y(x)
        ok = True
        for f in g.food:
            if KIND[f["kind"]][4] and abs(f["x"] - x) < 12:
                ok = False
        if ok:
            f = new_food("relic", x, b - 2)
            f["relic"] = rk
            f["fade"] = 1.0
            return
    x = 30 + rnd(W - 60)
    f = new_food("relic", x, bed_y(x) - 2)
    f["relic"] = rk
    f["fade"] = 1.0


def spawn_rainbow():
    if count_kind("rainbow") > 0:
        return
    spawn_swimmer("rainbow", 1)
    sfx("golden", 0.55)
    popup(160, WATER + 18, "A RAINBOW FISH!", 0xffb8f0, 2.2)


def rainbow_tick():
    if not g.rainbow_ats:
        return
    keep = []
    for t in g.rainbow_ats:
        if g.day_t >= t:
            spawn_rainbow()
        else:
            keep.append(t)
    g.rainbow_ats = keep


def relic_tick():
    if g.relic_at >= 0 and g.day_t >= g.relic_at:
        g.relic_at = -1.0
        spawn_relic()


def start_tube():
    n = len(TUBE_BONUSES)
    win = int(rnd(n))
    start_pos = rnd(n)
    turns = 3
    delta = (win - (start_pos % n)) % n
    if delta < 2:
        delta += n
    dist = turns * n + delta + (rnd(0.24) - 0.12)
    g.tube = {
        "phase": "spin",
        "t": 0.0,
        "dur": 2.35,
        "hold": 1.35,
        "start": start_pos,
        "dist": dist,
        "pos": start_pos,
        "win": win,
        "last_tick": int(math.floor(start_pos + 0.5)),
    }


def apply_blessing(key):
    dur = bless_dur()
    g.bless = key
    g.bless_t = dur
    sfx("frenzy", 0.85)
    if key == "air":
        g.loon.air = max_air()
    elif key == "small":
        sk = "smelt" if is_muskoka() else "minnow"
        for _ in range(2):
            spawn_swimmer(sk, 7)
    elif key == "big":
        if is_muskoka():
            spawn_swimmer("pike", 1)
            spawn_swimmer("whitefish", 2)
            if depth() >= 1:
                spawn_swimmer("muskie", 1)
        else:
            spawn_swimmer("trout" if lv("lake") >= 5 else ("smallmouth" if lv("lake") >= 3 else "perch"), 2)
            if depth() >= 1:
                spawn_swimmer("walleye", 1)
    elif key == "pearls":
        spawn_swimmer("golden", 1)
        if is_muskoka() and depth() >= 2:
            spawn_bottom("spearl")
        elif depth() >= 2:
            spawn_bottom("bpearl")
        else:
            spawn_bottom("pearl")
    elif key == "flock":
        g.call_cd = 0.0
        clear_helpers()
        g.call_left = max(stay_time(), dur)
        cnt = max(2, lv("call") + 1)
        for i in range(cnt):
            side = 1 if i % 2 == 0 else -1
            g.helpers.append({"phase": "in", "x": -30 if side > 0 else W + 30, "y": 6 + rnd(14) - i * 2,
                              "tx": 30 + rnd(W - 60), "f": side, "flap": rnd(6), "loon": None,
                              "delay": i * 0.45})
        sfx("tremolo", 0.72)


def tube_tick():
    tb = g.tube
    if tb is None:
        return
    tb["t"] += g.dt
    if tb["phase"] == "spin":
        u = clamp(tb["t"] / tb["dur"], 0.0, 1.0)
        ease = 1.0 - (1.0 - u) ** 3
        tb["pos"] = tb["start"] + tb["dist"] * ease
        tick_i = int(math.floor(tb["pos"] + 0.5))
        if tick_i != tb["last_tick"]:
            tb["last_tick"] = tick_i
            sfx("tick", 0.42)
        if u >= 1.0:
            tb["phase"] = "hold"
            tb["t"] = 0.0
            apply_blessing(TUBE_BONUSES[tb["win"]][0])
    else:
        if tb["t"] >= tb["hold"]:
            g.tube = None


def tree_node_at(x, y):
    for k in TREE:
        nx, ny, ps = TREE[k]
        if k != "root" and hypot(x - nx, y - ny) < 10:
            return k
    return None


START_BTN = (240, 204, 76, 30)
TREE_AUTO_BTN = (240, 187, 76, 14)
TREE_MIG_BTN = (4, 187, 88, 14)
TREE_MENU_BTN = (194, 4, 34, 15)
TREE_STATS_BTN = (231, 4, 38, 15)
STATS_BACK_BTN = (268, 5, 44, 16)
MIG_FLY_BTN = (224, 34, 84, 28)
STATS_TAB2_0 = (204, 27, 48, 10)
STATS_TAB2_1 = (255, 27, 56, 10)
STATS_TAB3_0 = (194, 27, 34, 10)
STATS_TAB3_1 = (231, 27, 38, 10)
STATS_TAB3_2 = (272, 27, 40, 10)


def meta_card(i):
    col = i % 2
    row = i // 2
    return (6 + col * 156, 76 + row * 39, 152, 37)


def migrate_south():
    gain = pending_feathers()
    if gain <= 0:
        sfx("deny")
        return
    g.gfeathers += gain
    g.seasons += 1
    g.points = float(NEST_EGG[min(mlv("m_bank"), len(NEST_EGG) - 1)])
    g.total = g.points
    g.lv = {}
    g.day = 0
    g.day_pts = -1.0
    g.minnows = 0
    g.sure_mig = 0.0
    g.auto_cd = 0.0
    g.idle = False
    g.was_idle = False
    clear_helpers()
    apply_meta_starts()
    start_lk = 1 if mlv("m_musk") >= 1 else 0
    set_lake(start_lk, respawn=True)
    g.loon.air = max_air()
    g.loon.reset_idle()
    sfx("tremolo", 0.8)
    sfx("frenzy", 0.85)
    popup(160, g.cy + 105, "SPRING - SEASON " + str(g.seasons + 1) + "!", 0xffd94a, 3.2)
    popup(160, g.cy + 120, "+" + str(gain) + " GOLDEN FEATHERS!", 0x7dff8a, 3.2)
    save_game()


def buy_meta(u):
    cost = meta_cost(u)
    if mlv(u[0]) >= u[6] or g.gfeathers < cost:
        g.deny = 0.4
        sfx("deny")
        return
    g.gfeathers -= cost
    g.meta[u[0]] = mlv(u[0]) + 1
    sfx("buy")
    if apply_meta_starts():
        build_lake()
        for i in range(6):
            spawn_something()
    if u[0] == "m_speed":
        g.loon.air = max_air()
    save_game()


def update_migrate():
    g.sure_mig = max(0.0, g.sure_mig - g.dt)
    if keyp("escape") or keyp("backspace") or mouse_btnp(1) or (mouse_btnp(0) and in_box(STATS_BACK_BTN)):
        g.show_migrate = False
        g.sure_mig = 0.0
        sfx("tick")
        return
    if not mouse_btnp(0):
        return
    if in_box(MIG_FLY_BTN):
        if pending_feathers() <= 0:
            sfx("deny")
            return
        if g.sure_mig > 0:
            migrate_south()
        else:
            g.sure_mig = 3.0
            sfx("tick")
        return
    for i in range(len(META_UPG)):
        if in_box(meta_card(i)):
            buy_meta(META_UPG[i])
            return


def in_start_button():
    x, y, w, h = START_BTN
    return x <= g.mx < x + w and y <= g.my < y + h


def place_loon(l, x, f, vx=0.0):
    l.px[0] = x
    l.py[0] = WATER - 6
    l.cy = WATER + 1
    l.cvx = vx * 0.5
    l.cvy = 0.0
    l.hvx = vx
    l.hvy = 0.0
    l.under = False
    l.air = max_air() if l.player else baby_air()
    l.reset_idle()
    l.set_face(f)


def start_travel(dest_lake, arrive_only=False):
    clear_helpers()
    l = g.loon
    l.drop()
    l.reset_idle()
    for b in g.babies:
        b.drop()
        b.reset_idle()
    if arrive_only:
        f = 1
        sx = -24.0
        sy = -40.0
        bflies = []
        for i in range(len(g.babies)):
            bflies.append({"x": sx - f * (22 + i * 14), "y": sy - 8 - i * 6, "delay": 0.0,
                           "flap": rnd(6.28), "landed": False, "splash_t": 0.0})
        g.travel = {
            "dest": dest_lake,
            "phase": "arrive",
            "t": 0.0,
            "total": 0.0,
            "x": sx,
            "y": sy,
            "vx": 0.0,
            "vy": 0.0,
            "f": f,
            "tx": 160.0,
            "flap": 0.0,
            "splash_t": 0.0,
            "feather_t": 0.0,
            "fade": 0.85,
            "swapped": True,
            "arrive_only": True,
            "landed": False,
            "land_t": 0.0,
            "babies": bflies,
        }
        g.mode = "travel"
        g.hover = None
        g.auto_cd = 0.0
        g.cy = -108.0
        return
    sx = clamp(l.cx, 36, W - 36)
    f = 1 if sx < W * 0.65 else -1
    bflies = []
    for i in range(len(g.babies)):
        b = g.babies[i]
        bflies.append({"x": clamp(b.cx, 20, W - 20), "y": WATER - 3, "delay": 0.14 + i * 0.15,
                       "flap": rnd(6.28), "landed": False, "splash_t": 0.0})
    g.travel = {
        "dest": dest_lake,
        "phase": "run",
        "t": 0.0,
        "total": 0.0,
        "x": sx,
        "y": WATER - 3,
        "vx": f * 42.0,
        "vy": 0.0,
        "f": f,
        "tx": 160.0,
        "flap": 0.0,
        "splash_t": 0.0,
        "feather_t": 0.0,
        "fade": 0.0,
        "swapped": False,
        "arrive_only": False,
        "landed": False,
        "land_t": 0.0,
        "babies": bflies,
    }
    g.mode = "travel"
    g.hover = None
    g.auto_cd = 0.0
    if g.cy > -65.0:
        g.cy = -65.0
    sfx("tremolo", 0.9)
    popup(160, WATER - 38, "OFF TO " + LAKES[dest_lake]["name"] + "!", 0x8ef2ff, 2.6)


def finish_travel(skipped=False):
    tr = g.travel
    if tr is None:
        g.mode = "tree"
        return
    dest = tr["dest"]
    f = tr["f"]
    if not tr["swapped"]:
        set_lake(dest, respawn=True)
        save_game()
    if skipped or not tr["landed"]:
        place_loon(g.loon, 160.0, f, f * 25.0)
        for i in range(len(g.babies)):
            place_loon(g.babies[i], clamp(160.0 - f * (18 + i * 12), 28, W - 28), f, f * 15.0)
        wmsg = ("WELCOME TO " + LAKES[dest]["name"] + "!") if dest == 1 else ("BACK AT " + LAKES[dest]["name"] + "!")
        popup(160, g.cy + 90, wmsg, 0x7ceeff, 3.0)
        sfx("frenzy", 0.75)
    g.travel = None
    g.mode = "tree"
    g.hover = None


def update_travel():
    tr = g.travel
    if tr is None:
        g.mode = "tree"
        return
    dt = g.dt
    tr["t"] += dt
    tr["total"] += dt
    if tr["total"] > 0.55 and (keyp("space") or keyp("enter") or keyp("escape") or mouse_btnp(0)):
        finish_travel(skipped=True)
        return
    f = tr["f"]
    ph = tr["phase"]
    if ph == "run":
        tr["vx"] = lerp(tr["vx"], f * 140.0, min(1.0, 3.8 * dt))
        tr["x"] += tr["vx"] * dt
        tr["y"] = WATER - 3 - abs(math.sin(tr["t"] * 22.0)) * 2.0
        tr["flap"] += dt * 24.0
        tr["splash_t"] -= dt
        if tr["splash_t"] <= 0:
            tr["splash_t"] = 0.11
            splash(tr["x"] - f * 6, 4)
            sfx("splash", 0.28)
        tr["feather_t"] -= dt
        if tr["feather_t"] <= 0:
            tr["feather_t"] = 0.28
            spawn_feather(tr["x"], tr["y"])
        for i in range(len(tr["babies"])):
            bf = tr["babies"][i]
            bf["flap"] += dt * 26.0
            if tr["t"] >= bf["delay"]:
                tx = tr["x"] - f * (18 + i * 12)
                bf["x"] = lerp(bf["x"], tx, min(1.0, 5.5 * dt))
                bf["y"] = WATER - 2.5 - abs(math.sin(tr["t"] * 24.0 + i)) * 1.6
                bf["splash_t"] -= dt
                if bf["splash_t"] <= 0:
                    bf["splash_t"] = 0.16
                    splash(bf["x"] - f * 3, 2)
        near_edge = (f > 0 and tr["x"] > W - 56) or (f < 0 and tr["x"] < 56)
        if tr["t"] >= 0.85 or near_edge:
            tr["phase"] = "fly"
            tr["t"] = 0.0
            tr["vy"] = -28.0
            splash(tr["x"], 9)
            sfx("splash", 0.45)
    elif ph == "fly":
        tr["vx"] = lerp(tr["vx"], f * 130.0, min(1.0, 3.0 * dt))
        tr["vy"] = lerp(tr["vy"], -76.0, min(1.0, 2.4 * dt))
        tr["x"] += tr["vx"] * dt
        tr["y"] += tr["vy"] * dt
        tr["flap"] += dt * 15.0
        tr["feather_t"] -= dt
        if tr["feather_t"] <= 0:
            tr["feather_t"] = 0.32
            spawn_feather(tr["x"] - f * 6, tr["y"] + 2)
        all_off = (tr["x"] < -38 or tr["x"] > W + 38 or tr["y"] < g.cy - 28)
        for i in range(len(tr["babies"])):
            bf = tr["babies"][i]
            bf["flap"] += dt * 18.0
            tx = tr["x"] - f * (20 + i * 13)
            ty = tr["y"] + 8 + i * 6
            bf["x"] = lerp(bf["x"], tx, min(1.0, 5.0 * dt))
            bf["y"] = lerp(bf["y"], min(WATER - 3, ty), min(1.0, 4.5 * dt))
            if not (bf["x"] < -30 or bf["x"] > W + 30 or bf["y"] < g.cy - 24):
                all_off = False
        if all_off or tr["t"] >= 2.2:
            tr["phase"] = "fade_out"
            tr["t"] = 0.0
    elif ph == "fade_out":
        tr["fade"] = clamp(tr["t"] / 0.55, 0.0, 1.0)
        if tr["t"] >= 0.65:
            set_lake(tr["dest"], respawn=True)
            tr["swapped"] = True
            save_game()
            tr["x"] = -28.0 if f > 0 else W + 28.0
            tr["y"] = -44.0
            tr["tx"] = 160.0
            tr["landed"] = False
            tr["land_t"] = 0.0
            for i in range(len(tr["babies"])):
                bf = tr["babies"][i]
                bf["x"] = tr["x"] - f * (22 + i * 14)
                bf["y"] = tr["y"] - 8 - i * 6
                bf["landed"] = False
            tr["phase"] = "arrive"
            tr["t"] = 0.0
    elif ph == "arrive":
        fade_start = 0.85 if tr["arrive_only"] else 1.0
        tr["fade"] = max(0.0, fade_start - tr["t"] / 0.50)
        if not tr["landed"]:
            dx = tr["tx"] - tr["x"]
            dy = (WATER - 3) - tr["y"]
            d = hypot(dx, dy)
            sp = 136.0
            tr["flap"] += dt * (11.5 if dy > 22 else 17.0)
            if d <= sp * dt + 2.0 or tr["y"] >= WATER - 3:
                tr["x"] = tr["tx"]
                tr["y"] = WATER - 3
                tr["landed"] = True
                tr["land_t"] = 0.0
                place_loon(g.loon, tr["x"], f, f * 58.0)
                splash(tr["x"], 14)
                sfx("splash", 0.62)
                if not tr["arrive_only"]:
                    sfx("frenzy", 0.8)
                wmsg = ("WELCOME TO " + LAKES[tr["dest"]]["name"] + "!") if tr["dest"] == 1 else ("BACK AT " + LAKES[tr["dest"]]["name"] + "!")
                popup(160, WATER - 36, wmsg, 0x7ceeff, 3.2)
            else:
                tr["x"] += dx / d * sp * dt
                tr["y"] += dy / d * sp * dt * (0.72 if d > 55 else 1.0)
        else:
            tr["land_t"] += dt
        all_babies_landed = True
        for i in range(len(tr["babies"])):
            bf = tr["babies"][i]
            if bf["landed"]:
                continue
            all_babies_landed = False
            btx = tr["tx"] - f * (18 + i * 13)
            dx = btx - bf["x"]
            dy = (WATER - 3) - bf["y"]
            d = hypot(dx, dy)
            sp = 132.0
            bf["flap"] += dt * 16.0
            if d <= sp * dt + 2.0 or bf["y"] >= WATER - 3:
                bf["x"] = btx
                bf["y"] = WATER - 3
                bf["landed"] = True
                if i < len(g.babies):
                    place_loon(g.babies[i], btx, f, f * 38.0)
                splash(btx, 6)
                sfx("splash", 0.3)
            else:
                bf["x"] += dx / d * sp * dt
                bf["y"] += dy / d * sp * dt * (0.72 if d > 50 else 1.0)
        if tr["landed"] and all_babies_landed and tr["land_t"] >= 1.15:
            finish_travel(skipped=False)


def draw_travel():
    tr = g.travel
    if tr is None:
        return
    if tr["fade"] > 0.01:
        a = int(clamp(tr["fade"], 0.0, 1.0) * 255)
        rect(0, 0, W, H, (a << 24) | 0x081428)
        if tr["fade"] > 0.35 and not tr["arrive_only"]:
            lbl = ("FLYING NORTH TO " + LAKES[tr["dest"]]["name"] + "...") if tr["dest"] == 1 else ("FLYING BACK TO " + LAKES[tr["dest"]]["name"] + "...")
            ui_ctext(lbl, 112, 0x8ef2ff, cx=160, small=True)
    elif tr["total"] > 0.65:
        text("SPACE TO SKIP", W - 58, H - 10, 0x80a8c8e0, True)


def return_to_menu():
    save_game()
    if TEST:
        g.save = make_save_dict()
    g.mode = "title"
    g.tscreen = "menu"
    g.hover = None
    g.show_stats = False
    g.show_migrate = False
    g.auto_cd = 0.0
    g.sure = 0.0
    g.lake_sel = g.lake if title_lake_unlocked(g.lake) else 0
    sfx("tick")


def can_buy(u):
    return not upg_locked(u) and upg_lv(u[0]) < u[5] and g.points >= upg_cost(u)


def buy(u):
    g.points -= upg_cost(u)
    sk = upg_key(u[0])
    g.lv[sk] = lv(sk) + 1
    sfx("buy")
    k = u[0]
    if k == "lungs":
        g.loon.air = max_air()
    if k == "lake":
        un = LAKE_UNLOCKS.get(lv("lake"))
        if un:
            popup(160, g.cy + 140, un[0] + " UNLOCKED!", 0x7dff8a, 2.6)
            for sk2 in un[1]:
                if KIND[sk2][4]:
                    spawn_bottom(sk2)
                else:
                    spawn_swimmer(sk2, 2)
    if k in ("drop", "hole"):
        build_lake()
        sfx("frenzy")
        msg = "MUSKOKA GETS DEEPER!" if is_muskoka() else "THE LAKE GETS DEEPER!"
        popup(160, g.cy + 90, msg, 0xbfe8ff, 3.0)
        for i in range(10):
            spawn_something()
    if k == "feast":
        sfx("frenzy")
        popup(160, g.cy + 90, "DEEP FEAST! ALL POINTS x2!", 0xffd94a, 2.8)
    if k == "muskoka":
        save_game()
        if TEST:
            set_lake(1, respawn=True)
        else:
            start_travel(1)
        return
    if k == "baby":
        popup(g.loon.px[0], g.loon.py[0] - 20, "A BABY LOON!", 0xffe0b0, 2.0)
    save_game()


def stats_tabs_for(has_muskoka):
    if has_muskoka:
        return ((0, STATS_TAB3_0, "12M"), (1, STATS_TAB3_1, "MUSK"), (2, STATS_TAB3_2, "RELICS"))
    return ((0, STATS_TAB2_0, "FISH"), (2, STATS_TAB2_1, "RELICS"))


def update_stats_tabs(has_muskoka):
    tabs = stats_tabs_for(has_muskoka)
    ids = [t[0] for t in tabs]
    if g.stats_tab not in ids:
        g.stats_tab = ids[0]
    idx = ids.index(g.stats_tab)
    if keyp("left"):
        nxt = ids[(idx - 1) % len(ids)]
        if nxt != g.stats_tab:
            g.stats_tab = nxt
            sfx("tick")
    elif keyp("right"):
        nxt = ids[(idx + 1) % len(ids)]
        if nxt != g.stats_tab:
            g.stats_tab = nxt
            sfx("tick")
    elif mouse_btnp(0):
        for tid, tb, _ in tabs:
            if in_box(tb) and g.stats_tab != tid:
                g.stats_tab = tid
                sfx("tick")


def update_tree():
    if g.show_stats:
        update_stats_tabs(lv("muskoka") > 0)
        if keyp("escape") or keyp("backspace") or keyp("tab") or mouse_btnp(1) or (mouse_btnp(0) and in_box(STATS_BACK_BTN)):
            g.show_stats = False
            sfx("tick")
        return
    if g.show_migrate:
        update_migrate()
        return
    g.hover = tree_node_at(g.mx, g.my)
    # Auto-Day countdown after finishing a day (resets on mouse movement or clicks, never stuck on a stationary hover)
    if g.auto_day and g.day_pts >= 0 and g.auto_cd > 0:
        moved = abs(g.mx - g.last_mx) + abs(g.my - g.last_my) >= 2
        if moved or mouse_btnp(0) or mouse_btnp(1):
            g.auto_cd = 3.5
            g.last_mx = g.mx
            g.last_my = g.my
        else:
            g.auto_cd -= g.dt
            if g.auto_cd <= 0:
                start_day()
                return
    if keyp("escape") or (mouse_btnp(0) and in_box(TREE_MENU_BTN)):
        return_to_menu()
        return
    if keyp("tab") or (mouse_btnp(0) and in_box(TREE_STATS_BTN)):
        g.show_stats = True
        g.auto_cd = 0.0
        g.stats_tab = 1 if (lv("muskoka") > 0 and is_muskoka()) else 0
        g.hover = None
        sfx("tick")
        return
    if can_show_migrate() and mouse_btnp(0) and in_box(TREE_MIG_BTN):
        g.show_migrate = True
        g.sure_mig = 0.0
        g.auto_cd = 0.0
        g.hover = None
        sfx("tick")
        return
    if mouse_btnp(0) and in_box(TREE_AUTO_BTN):
        g.auto_day = not g.auto_day
        g.auto_cd = 3.5 if (g.auto_day and g.day_pts >= 0) else 0.0
        sfx("tick")
        save_game()
        return
    if keyp("enter") or keyp("space") or (mouse_btnp(0) and in_start_button()):
        start_day()
        return
    # Right-click a multi-level node to buy max affordable levels at once
    if mouse_btnp(1) and g.hover is not None:
        u = UPG_BY[g.hover]
        bought = 0
        while not upg_locked(u) and upg_lv(u[0]) < u[5] and g.points >= upg_cost(u):
            buy(u)
            bought += 1
            if g.mode != "tree":
                break
        if bought == 0:
            g.deny = 0.4
            sfx("deny")
        return
    if not mouse_btnp(0):
        return
    if g.hover is None:
        # clicking directly on the loon in tree mode nudges it into a happy wing-flap or preen!
        l = g.loon
        wy = g.my + g.cy
        if hypot(g.mx - l.cx, wy - l.cy) < 22 and not l.under:
            if l.rider is not None:
                if l.rider.ride == "ride":
                    if l.idle_act != "preen_baby":
                        l.start_idle_act("preen_baby")
                    else:
                        l.rider.ride = "hop_off"
                        l.rider.ride_t = 0.0
                        l.rider.tucked = False
                        l.rider.blink = 0.0
            else:
                nxt = "preen_back" if l.idle_act == "flap" else ("preen_belly" if l.idle_act == "preen_back" else "flap")
                l.start_idle_act(nxt)
        return
    u = UPG_BY[g.hover]
    if upg_locked(u) or upg_lv(u[0]) >= u[5]:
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
        if u[0] in ("drop", "hole", "muskoka") and not upg_locked(u) and upg_lv(u[0]) == 0:
            goal = u  # saving up for the next depth: only small buys on the way
    for u in UPG:
        if not upg_locked(u) and upg_lv(u[0]) < u[5] and (best is None or upg_cost(u) < upg_cost(best)):
            best = u
    if goal and best is not goal and upg_cost(best) > upg_cost(goal) * 0.05 and g.total > upg_cost(goal) * 0.3:
        best = goal
    if best and g.points >= upg_cost(best):
        if best[0] in ("drop", "hole", "muskoka"):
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
    if g.mode == "travel":
        target = SKY_CY if (g.travel and g.travel["landed"]) else -108.0
        g.cy = lerp(g.cy, target, min(1.0, 3.0 * g.dt))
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
    elif g.mode == "travel":
        update_travel()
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
            clear_helpers()
    else:
        g.played += g.dt
        if g.tube is not None:
            tube_tick()
        else:
            g.day_t += g.dt
            if g.bless_t > 0:
                g.bless_t = max(0.0, g.bless_t - g.dt)
                if g.bless_t <= 0:
                    g.bless = None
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
        if keyp("space") and lv("dash") > 0:
            if g.dash_cd <= 0 and g.loon.dash(g.mx, g.my + g.cy):
                g.dash_cd = 5.0
        if mouse_btnp(1) or keyp("c"):
            call()
        if not TEST:
            moved = abs(g.mx - g.last_mx) + abs(g.my - g.last_my) >= 2
            acted = mouse_btnp(0) or mouse_btnp(1) or keyp("space") or keyp("c")
            if moved or acted:
                if g.idle:
                    g.idle = False
                    g.loon.rest = False
                    g.loon.goal = None
                g.idle_t = 0.0
                g.last_mx = g.mx
                g.last_my = g.my
            else:
                g.idle_t += g.dt
                if not g.idle and g.idle_t >= IDLE_DELAY:
                    g.idle = True
                    g.loon.rest = False
                    g.loon.goal = None
                    popup(g.loon.px[0], g.loon.py[0] - 18, "IDLE MODE (" + str(idle_pct()) + "% PTS)", 0x8ef2ff, 2.0)
        g.dash_cd = max(0.0, g.dash_cd - g.dt)
        if g.loon.under or g.loon.airborne > 0:
            if g.surf_t > 0.35:
                g.dive_pts = 0.0
                g.dive_carried = False
            g.surf_t = 0.0
        else:
            g.surf_t += g.dt
            if g.surf_t > 0.45:
                g.chain = 0
        g.autosave -= g.dt
        if g.autosave <= 0:
            g.autosave = 30.0
            save_game()
    # the player's loon
    l = g.loon
    if g.mode == "travel":
        if g.travel and g.travel["landed"]:
            l.update(clamp(l.cx + l.face * 18, 48, W - 48), WATER - 8, True, 45.0, max_air())
    elif g.mode in ("tree", "title") and (l.idle_act is not None or (not l.under and abs(l.cy - (WATER + 1)) < 7)):
        l.update_idle()
    elif g.mode in ("dusk", "tree"):
        up_sp = max(90.0, swim_speed()) if l.under else 45.0
        l.update(clamp(l.cx + l.face * 24, 52, W - 52), WATER - 8, True, up_sp, max_air())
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
    elif g.idle and g.mode == "play":
        tx, ty = ai_target(l, max_air(), reach_y(max_air(), swim_speed()))
        l.update(tx, ty, True, swim_speed(), max_air())
    else:
        l.update(g.mx, g.my + g.cy, True, swim_speed(), max_air())
    update_cam()
    update_helpers()
    if g.mode != "travel":
        update_babies()
    elif g.travel:
        for i in range(len(g.babies)):
            if i < len(g.travel["babies"]) and g.travel["babies"][i]["landed"]:
                b = g.babies[i]
                b.update(clamp(b.cx + b.face * 12, 32, W - 32), WATER - 8, True, 35.0, baby_air())
    update_food()
    if g.mode == "play":
        check_bites()
        check_chick_feed()
        frenzy_tick()
        hatch_tick()
        boat_tick()
        rainbow_tick()
        relic_tick()
    g.spawn_t -= g.dt
    if g.spawn_t <= 0:
        g.spawn_t = spawn_interval()
        if count_kind("strider") < strider_max() and rnd() < 0.22:
            spawn_strider()
        if len(g.food) < food_max():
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
        return [("CONTINUE", 110, 134, 100, 16), ("NEW GAME", 110, 156, 100, 16), ("STATS", 110, 178, 100, 16)]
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
    if g.tscreen == "stats":
        has_m = bool(g.save and lake_unlocked(1, g.save.get("lv", {})))
        update_stats_tabs(has_m)
        if keyp("escape") or keyp("backspace") or keyp("tab") or mouse_btnp(1) or (mouse_btnp(0) and in_box(STATS_BACK_BTN)):
            g.tscreen = "menu"
            sfx("tick")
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
    if pick == "STATS":
        g.tscreen = "stats"
        has_m = bool(g.save and lake_unlocked(1, g.save.get("lv", {})))
        g.stats_tab = 1 if (has_m and g.save.get("lake", 0) == 1) else 0
        sfx("tick")
        return
    if pick == "NEW GAME" and g.sure <= 0:
        g.sure = 2.5
        sfx("tick")
        return
    g.fresh = pick != "CONTINUE"
    if g.fresh:
        g.lake_sel = 0
    else:
        sv_lk = g.save.get("lake", 0) if g.save else 0
        g.lake_sel = sv_lk if title_lake_unlocked(sv_lk) else 0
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
    if not title_lake_unlocked(g.lake_sel):
        sfx("deny")
        return
    g.tscreen = "press"
    start(g.fresh, g.lake_sel)


# ---------------------------------------------------------------- drawing


def draw_aurora(horizon, dark):
    # faint northern lights shimmering high in the Muskoka night sky
    k = clamp((dark - 0.35) / 0.65, 0.0, 1.0)
    if k <= 0 or horizon < 36:
        return
    max_y = min(horizon - 16, 108)
    for b in range(2):
        col = 0x42e8a4 if b == 0 else 0x52c4ff
        for i in range(0, W, 10):
            wave = 0.55 + 0.45 * math.sin(i * 0.032 + g.time * (0.45 + b * 0.18) + b * 2.4)
            y0 = 12 + b * 14 + math.sin(i * 0.025 + g.time * 0.35 + b) * 10
            hh = 18 + 22 * wave
            if y0 < max_y:
                a = int((14 + 14 * wave) * k)
                _rect(i, int(y0), 10, int(min(hh, max_y - y0)), fade(a, col))


def draw_muskoka_pine(x, y, h, dark):
    # windswept Group-of-Seven white pine
    trunk = lerp_col(0x4a3a30, 0x0e1418, dark * 0.8)
    c1 = lerp_col(0x1f5c44, 0x08161a, dark * 0.82)
    c2 = lerp_col(0x2b7052, 0x0c1e22, dark * 0.82)
    lean = 2.2 + (int(abs(x)) % 3) * 0.6
    line(x, y, x + lean, y - h, trunk, 1.5)
    for j in range(3):
        t = 0.45 + j * 0.25
        px = x + lean * t
        py = y - h * t
        w = (6.5 - j * 1.4)
        col = c1 if j % 2 == 0 else c2
        tri(px - w * 0.6, py + 1.5, px + w * 1.25, py + 1.0, px + w * 0.3, py - 2.6, col)


def draw_boathouse(x, f, dark):
    # classic two-story Muskoka boathouse & cedar dock right on the waterline
    wood = lerp_col(0x9a724a, 0x262022, dark * 0.78)
    wood2 = lerp_col(0x6e4e32, 0x1a1618, dark * 0.8)
    trim = lerp_col(0xeee8d8, 0x424a58, dark * 0.75)
    roof = lerp_col(0x3a4452, 0x121824, dark * 0.8)
    wall = lerp_col(0x9c3832 if f > 0 else 0x2c5a44, 0x1e202c, dark * 0.8)
    base_col = lerp_col(0x7e726e, 0x1e222e, dark * 0.8)
    # wooden dock extending alongside the boathouse
    dx0 = x + f * 12 if f > 0 else x - 30
    rect(dx0, WATER - 3, 18, 2, wood)
    rect(dx0, WATER - 1, 18, 1, wood2)
    # dock lantern post at the outer tip
    lx = x + f * 28
    line(lx, WATER - 3, lx, WATER - 11, wood2, 1.2)
    lcol = lerp_col(0x9ab0c4, 0xffe080, clamp(dark * 1.8, 0, 1))
    rect(lx - 1, WATER - 12, 2, 2, lcol)
    if dark > 0.25:
        circ(lx, WATER - 11, 5.5, fade(0x32 * dark, 0xffd268))
        circ(lx, WATER - 11, 2.5, fade(0x60 * dark, 0xfff0a8))
    # lower boathouse level + arched boat slip at water level
    rect(x - 13, WATER - 10, 26, 10, base_col)
    rect(x - 5, WATER - 7, 10, 7, 0x0b1624)
    circ(x, WATER - 7, 5, 0x0b1624)
    rect(x - 6, WATER - 8, 1, 8, trim)
    rect(x + 5, WATER - 8, 1, 8, trim)
    # tiny wooden launch bow tucked inside the slip
    tri(x - 2, WATER - 2, x + 2, WATER - 2, x, WATER - 4, lerp_col(0xa84828, 0x2e1a16, dark * 0.7))
    # upper living quarters + steep gable roof
    rect(x - 12, WATER - 19, 24, 9, wall)
    rect(x - 13, WATER - 10, 26, 1, trim)
    rect(x - 13, WATER - 19, 26, 1, trim)
    tri(x - 15, WATER - 19, x + 15, WATER - 19, x, WATER - 28, roof)
    # glowing upper windows
    win = lerp_col(0x6c90b4, 0xffdc74, clamp(dark * 1.6, 0, 1))
    for wx in (x - 7, x + 3):
        rect(wx, WATER - 16, 4, 4, win)
        if dark > 0.35:
            circ(wx + 2, WATER - 14, 4.5, fade(0x2c * dark, 0xffd870))


def draw_sky():
    p = day_p()
    top, bot = sky_cols(p)
    musk = is_muskoka()
    if musk:
        top = lerp_col(top, 0x1a5ca8, 0.14)
    dark = darkness(p)
    up = look_up()
    # the sky is far away: it's drawn on the screen itself, from the top down to the horizon
    horizon = int(WATER - g.oy)
    if horizon <= 0:
        return
    for i in range(0, horizon, 4):
        _rect(0, i, W, 4, lerp_col(top, bot, i / horizon))
    # stars come out as it gets dark
    if dark > 0.25:
        k = (dark - 0.25) / 0.75
        for x, y, ph, b in STARS:
            if y < horizon - 10:
                a = int(255 * k * b * (0.7 + 0.3 * math.sin(g.time * 2 + ph)))
                _rect(x, y, 1, 1, fade(a, 0xfff8e0))
    if musk:
        draw_aurora(horizon, dark)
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
    hill = lerp_col(lerp_col(0x6a90a6 if musk else 0x7fb0b0, bot, 0.32), 0x101c32 if musk else 0x141e34, dark)
    for i in range(len(HILLS) - 1):
        x0 = i * 16
        y0 = shore - HILLS[i] - rise
        y1 = shore - HILLS[i + 1] - rise
        tri(x0, y0, x0 + 16, y1, x0, shore, hill)
        tri(x0 + 16, y1, x0 + 16, shore, x0, shore, hill)
    # the middle forest, with cottages in its clearings (Twelve Mile) or spruce hills (Muskoka)
    rise = -g.cy * 0.25 if g.cy < 0 else 0
    base = shore - rise
    ground = lerp_col(0x265c4e if musk else 0x2f6e50, shade, dark * 0.75)
    rect(0, base, W, shore - base + 1, ground)
    m1 = lerp_col(0x2e6b58 if musk else 0x3a7a5a, shade, dark * 0.78)
    for x, h in MIDPINES:
        tri(x, base - h, x - 4, base + 1, x + 4, base + 1, m1)
    if musk:
        # rocky Canadian Shield granite shoreline
        g_mid = lerp_col(0x887a76, 0x1a1e28, dark * 0.8)
        g_hi = lerp_col(0xa8968e, 0x262c38, dark * 0.8)
        g_lo = lerp_col(0x5e5456, 0x121620, dark * 0.82)
        rect(0, WATER - 6, W, 6, g_mid)
        for i in range(18):
            rx = i * 19 + 4
            rh = 2 + 2.5 * abs(math.sin(i * 1.9))
            circ(rx, WATER - 4, rh + 2.5, g_hi if i % 2 == 0 else g_mid)
            rect(rx - 4, WATER - 2, 9, 2, g_lo)
        for x, h in PINES:
            draw_muskoka_pine(x, WATER - 4, h, dark)
        for x, f in BOATHOUSES:
            draw_boathouse(x, f, dark)
        for x, where, when in MUSKOKA_FIRES:
            draw_fire(x, WATER - 4, p, when)
    else:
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
    # firelight (and Muskoka boathouse dock lanterns) shimmering on the water
    p = day_p()
    fires = MUSKOKA_FIRES if is_muskoka() else FIRES
    for x, where, when in fires:
        if where != "shore":
            continue
        logs, flame = fire_k(p, when)
        if flame <= 0:
            continue
        for j in range(4):
            w = (10 - j * 2) * flame * (0.8 + 0.2 * math.sin(g.time * 7 + j + x))
            rect(x - w / 2 + math.sin(g.time * 3 + j * 1.3) * 1.5, WATER + 1 + j * 2.5, w, 1,
                 fade(0x90 * flame * (1 - j * 0.2), 0xffb050))
    if is_muskoka():
        dark = darkness(p)
        if dark > 0.25:
            for x, f in BOATHOUSES:
                lx = x + f * 28
                for j in range(5):
                    w = (7 - j * 1.1) * dark * (0.8 + 0.2 * math.sin(g.time * 5 + j + lx))
                    rect(lx - w / 2 + math.sin(g.time * 2.4 + j) * 1.2, WATER + 1 + j * 2.4, w, 1,
                         fade(0x88 * dark * (1 - j * 0.17), 0xffdc78))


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
MUSKOKA_WATER_COLS = ((WATER, 0x36b8ea), (H, 0x16569c), (440, 0x0b326c), (700, 0x041430))


def water_col(y):
    cols = MUSKOKA_WATER_COLS if is_muskoka() else WATER_COLS
    for i in range(len(cols) - 1):
        y0, c0 = cols[i]
        y1, c1 = cols[i + 1]
        if y < y1:
            return lerp_col(c0, c1, (y - y0) / (y1 - y0))
    return cols[-1][1]


def dark_alpha(y):
    # how much the dark tint covers at this depth (Lake Muskoka is noticeably clearer)
    if is_muskoka():
        if y <= H:
            return 0x10 + 0x4c * (y - WATER) / (H - WATER)
        return min(0xa0, 0x5c + 0x44 * (y - H) / 440)
    if y <= H:
        return 0x18 + 0x60 * (y - WATER) / (H - WATER)
    return min(0xb4, 0x78 + 0x3c * (y - H) / 400)


def view_rows(step):
    # the rows of water that are on screen, in steps (lake coordinates)
    y0 = max(WATER, int(g.cy))
    y0 = WATER + ((y0 - WATER) // step) * step
    return range(y0, min(LAKE.h, int(g.cy) + H + step), step)


def draw_lake_back():
    musk = is_muskoka()
    for i in view_rows(6):
        rect(0, i, W, 6, water_col(i))
    # light rays (pierce deeper in clear cold Lake Muskoka)
    ray_y = 265 if musk else 200
    ray_c = 0x1effffff if musk else 0x16ffffff
    for i in range(4):
        x = 40 + i * 78 + math.sin(g.time * 0.3 + i) * 12
        tri(x - 6, WATER, x + 8, WATER, x + 30 + math.sin(g.time * 0.5 + i * 2) * 10, ray_y, ray_c)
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
    # lakebed: sand & mud (Twelve Mile) or Canadian Shield pink-grey granite & slate (Muskoka)
    bot = LAKE.h
    for i in range(len(BED) - 1):
        x0 = i * BED_STEP
        x1 = x0 + BED_STEP
        y0 = BED[i]
        y1 = BED[i + 1]
        if min(y0, y1) > g.cy + H:
            continue
        t = clamp((max(y0, y1) - SHALLOW) / 320, 0, 1)
        if musk:
            top = lerp_col(0x908280, 0x3c4454, t)
            under = lerp_col(0x6c6264, 0x28303e, t)
            speck = lerp_col(0xb2a09a, 0x525c70, t)
        else:
            top = lerp_col(0xd8b26a, 0x6e6450, t)
            under = lerp_col(0xbf9555, 0x50483a, t)
            speck = lerp_col(0xa57e44, 0x403a2e, t)
        tri(x0, y0, x1, y1, x0, bot, top)
        tri(x1, y1, x1, bot, x0, bot, top)
        tri(x0, y0 + 4, x1, y1 + 4, x0, bot, under)
        tri(x1, y1 + 4, x1, bot, x0, bot, under)
        if i % 3 == 0:
            rect(x0 + 3, y0 + 8, 2, 1, speck)
    for x, r, col in ROCKS:
        b = bed_y(x)
        circ(x, b + 1, r, col)
        hi = (0xc0b0aa if b < SHALLOW + 30 else 0x707a8e) if musk else 0xb8bec8
        circ(x - r * 0.3, b - r * 0.3, r * 0.4, hi)


def draw_lilies():
    wc = water_col(WATER)
    for x in LILIES:
        xx = x + math.sin(g.time * 0.6 + x) * 2
        circ(xx, WATER, 5, 0x3fae4c)
        tri(xx, WATER, xx + 5, WATER - 2, xx + 5, WATER + 2, wc)
        if x % 2 == 0:
            circ(xx - 1, WATER - 2, 2, 0xff86c2)
            circ(xx - 1, WATER - 2.5, 1, 0xfff0a0)


def draw_boat():
    b = g.boat
    if not b:
        return
    x = b["x"]
    f = b["f"]
    y = WATER + math.sin(g.time * 4.5) * 0.7
    dark = darkness(day_p())
    musk = is_muskoka()
    if musk:
        # classic varnished mahogany Muskoka launch
        hull = lerp_col(0x884222, 0x2c1810, dark * 0.75)
        hull2 = lerp_col(0x522410, 0x1c0e08, dark * 0.75)
        stripe = lerp_col(0xeee0c0, 0x6a6458, dark * 0.7)
    else:
        hull = lerp_col(0x9aa6b4, 0x3a4654, dark * 0.75)
        hull2 = lerp_col(0x64707e, 0x26303c, dark * 0.75)
        stripe = lerp_col(0xc84238, 0x622424, dark * 0.7)
    shirt = lerp_col(0x2d5078 if musk else 0x3a6c48, 0x1c3426, dark * 0.7)
    hat = lerp_col(0xeee8d8 if musk else 0xc89a48, 0x5c4828, dark * 0.7)
    skin = lerp_col(0xe0b088, 0x725846, dark * 0.7)
    # little outboard motor at the stern (or polished chrome stern trim on Muskoka launch)
    sx = x - f * 17
    if not musk:
        rect(sx - 2, y - 8, 4, 6, 0x2a323c)
        line(sx, y - 2, sx - f * 2, y + 3, 0x444e5a, 2)
    # angler sitting in the boat (leans forward slightly while dumping the bait tub!)
    ax = x - f * 3 + (f * 2.5 if b["dump_t"] > 0 else 0)
    rect(ax - 3, y - 13, 6, 7, shirt)
    circ(ax, y - 15.5, 2.4, skin)
    rect(ax - 3, y - 18, 6, 2, hat)
    rect(ax - 4, y - 17, 8, 1, hat)
    if musk:
        # classic curved windshield on the mahogany launch
        line(x + f * 5, y - 7, x + f * 2, y - 12, lerp_col(0xb8e4ff, 0x3a546e, dark * 0.7), 1.5)
    # fishing rod sticking out past the bow (or tipping the red bait bucket during dump!)
    if b["dump_t"] > 0:
        bx = ax + f * 5
        rect(bx - 2, y - 10, 4, 4, 0xd84c3e)
        line(ax + f * 1, y - 11, bx, y - 9, shirt, 1.5)
    else:
        rx0, ry0 = ax + f * 2, y - 11
        rx1, ry1 = x + f * 23, y - 20 + math.sin(g.time * 3) * 1.2
        line(rx0, ry0, rx1, ry1, 0x58442c, 1)
        line(rx1, ry1, rx1 - f * 4, WATER, 0x80ffffff, 1)
        if not b["dumped"]:
            rect(x + f * 5 - 2, y - 9, 4, 4, 0xd84c3e)
    # boat hull
    tri(x - f * 16, y - 6, x + f * 16, y - 7, x - f * 14, y + 1, hull)
    tri(x + f * 16, y - 7, x + f * 12, y + 1, x - f * 14, y + 1, hull)
    line(x - f * 16, y - 6, x + f * 16, y - 7, hull2, 1)
    line(x - f * 14, y - 3, x + f * 13, y - 3.5, stripe, 1.2)
    # frothy white wake spray behind the stern
    for j in range(3):
        wx = sx - f * (3 + j * 4 + (g.time * 22) % 3)
        rect(wx, WATER - 1, 2, 1, 0xd8fbff)


def draw_lake_front():
    musk = is_muskoka()
    # deeper = darker, over everything under the waterline
    c_top = 0x062d5e if musk else 0x0a3866
    c_deep = 0x041634 if musk else 0x061c38
    for i in view_rows(6):
        a = int(dark_alpha(i))
        rect(0, i, W, 6, (a << 24) | (c_top if i < H else c_deep))
    if musk:
        # boathouse dock pilings dipping cleanly into the cold water
        dark = darkness(day_p())
        pile = lerp_col(0x5a422c, 0x161418, dark * 0.8)
        for x, f in BOATHOUSES:
            for px in (x + f * 14, x + f * 21, x + f * 28):
                rect(px - 1, WATER - 1, 2, 7, pile)
        # rounded Canadian Shield granite boulders poking out along the shore
        rk_mid = lerp_col(0x8a7c78, 0x1e2430, dark * 0.8)
        rk_hi = lerp_col(0xb2a098, 0x2e3646, dark * 0.8)
        for rx, rw, rh in SHORE_ROCKS:
            circ(rx, WATER - rh * 0.35, rw * 0.55, rk_mid)
            circ(rx - rw * 0.16, WATER - rh * 0.55, rw * 0.25, rk_hi)
            rect(rx - rw * 0.6, WATER + 1, rw * 1.2, 1, 0x60ffffff)
    else:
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
        if len(r) < 5:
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
        circ(x, b[1], b[2], 0xd0ffd970 if len(b) > 4 else 0x90d8f6ff)
        rect(x - b[2] * 0.4, b[1] - b[2] * 0.5, 1, 1, 0xffffff)
    for d in g.drops:
        rect(d[0], d[1], 1, 2, 0xd8fbff)
    for f in g.feathers:
        a = int(220 * min(1.0, f[5] / 0.9))
        c = fade(a, WHITE)
        tilt = math.sin(g.time * 4 + f[4]) * 0.8 if f[1] < WATER - 0.6 else 0.0
        line(f[0] - 1.2, f[1] - tilt, f[0] + 1.2, f[1] + tilt, c, 1)
    for z in g.zs:
        a = int(220 * min(1.0, z[3] / 0.8))
        zx = z[0] + math.sin(g.time * 2.5 + z[2]) * 2.5
        text("Z", int(zx), int(z[1]), fade(a, 0xd8ecff), True)
    for sp in g.sparkles:
        a = int(245 * clamp(sp[5] / sp[6], 0.0, 1.0))
        rect(sp[0], sp[1], 1.5, 1.5, fade(a, sp[4]))


def draw_glows():
    # things that shine through the dark of the deep (plus rare sunken treasures & Rainbow Fish)
    for f in g.food:
        if f["fade"] > 0.5 or not on_screen(f["y"], 14):
            continue
        k = f["kind"]
        x = f["x"]
        y = f["y"]
        if k == "relic":
            pulse = 0.5 + 0.5 * math.sin(f["t"] * 3.5)
            circ(x, y - 3, 7 + pulse * 3, 0x30ffd960)
            if int(f["t"] * 4) % 3 == 0:
                rect(x - 2 + math.sin(f["t"] * 7) * 3, y - 5, 5, 1, 0xfff8c8)
                rect(x + math.sin(f["t"] * 7) * 3, y - 7, 1, 5, 0xfff8c8)
            continue
        if k == "rainbow":
            circ(x, y, 8 + math.sin(f["t"] * 5) * 2, 0x1efff0ff)
            continue
        if f["y"] < SHALLOW:
            continue
        if k == "walleye":
            ex = x + f["dir"] * 5
            circ(ex, y - 0.8, 2.6, 0x38fff0a0)
            circ(ex, y - 0.8, 1.1, 0xfff6c0)
        elif k == "laker":
            ex = x + f["dir"] * 9.2
            circ(ex, y - 1.2, 2.2, 0x2cffe8a0)
            circ(ex, y - 1.2, 1.0, 0xfff2c0)
        elif k == "muskie":
            ex = x + f["dir"] * 12.5
            circ(ex, y - 1.4, 3.0, 0x42ffd84a)
            circ(ex, y - 1.4, 1.2, 0xffe46a)
        elif k == "pearl":
            circ(x, y - 4, 6 + math.sin(f["t"] * 3), 0x24ffd8f0)
        elif k == "bpearl":
            circ(x, y - 4, 6 + 1.5 * math.sin(f["t"] * 2), 0x30b890ff)
            if int(f["t"] * 4) % 3 == 0:
                rect(x + math.sin(f["t"] * 11) * 5, y - 5 + math.cos(f["t"] * 7) * 3, 1, 1, 0xe8d8ff)
        elif k == "spearl":
            circ(x, y - 4, 7 + 1.8 * math.sin(f["t"] * 3), 0x3c60e4ff)
            circ(x, y - 4, 3.5, 0x38ffffff)
            if int(f["t"] * 5) % 2 == 0:
                rect(x + math.sin(f["t"] * 13) * 5.5, y - 5 + math.cos(f["t"] * 9) * 3.5, 1, 1, 0xffffff)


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
        text("HOO-HOO-HOO-HOO!", int(l.px[0] - 32), int(l.py[0] - 24), 0xffffff, True)


def draw_hud():
    ui_text(fmt(g.points), 6, 3, 0xffffff)
    if g.cy > 4:
        m = max(0, int((g.loon.py[0] - WATER) / 12))
        text(str(m) + " M DOWN", 7, 30, 0x9fd8ff, True)
    if lv("chain") > 0 and g.chain >= 2:
        cm = 1.0 + 0.25 * (g.chain - 1)
        cy_hud = 39 if g.cy > 4 else 30
        text("CHAIN x" + str(int(cm * 100 + 0.5) / 100), 7, cy_hud, 0xffe14d if g.chain >= 5 else 0x8ef2ff, True)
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
    # call status (bottom-left)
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
            s = "RIGHT CLICK / C: LOON CALL"
            col = 0xffffff
        text(s, 6, 230, col, True)
    elif g.total < 10:
        text("MOUSE DOWN TO DIVE - BITE FOOD", 6, 230, 0xffffff, True)
    else:
        text("RIGHT CLICK / C: LOON CALL", 6, 230, 0xffffff, True)
    # water dash status (bottom-right, once unlocked)
    if lv("dash") > 0:
        if g.dash_cd > 0:
            fr = 1.0 - g.dash_cd / 5.0
            text("DASH", 254, 230, 0x9fc8e0, True)
            rect(273, 230, 28, 5, 0x80000000)
            rect(274, 231, int(26 * fr), 3, 0x6ee7ff)
            text(str(int(g.dash_cd) + 1), 304, 230, 0xc8e8ff, True)
        else:
            text("SPACE: DASH", 270, 230, 0xffffff, True)
    by = 6
    if g.idle:
        ui_ctext("IDLE MODE  " + str(idle_pct()) + "% PTS", by, 0x8ef2ff, cx=150)
        ui_ctext("MOVE MOUSE TO PLAY", by + 10, 0xbcd8ee, cx=150, small=True)
        by += 20
    if g.bless and g.bless_t > 0 and g.tube is None:
        tb = TUBE_BY[g.bless]
        blbl = tb[1]
        if g.bless == "x2":
            blbl = "POINTS x" + str(bless_x2_mult()).replace(".0", "")
        elif g.bless == "small":
            blbl = ("SMELT" if is_muskoka() else "MINNOWS") + " x" + str(bless_small_mult()).replace(".0", "")
        elif g.bless == "big":
            blbl = "BIG FISH x" + str(bless_big_mult()).replace(".0", "")
        ui_ctext(blbl + "  " + str(int(g.bless_t) + 1), by, tb[4], cx=150)
        by += 12
    if g.frenzy > 0:
        ui_ctext("FRENZY x2  " + str(int(g.frenzy) + 1), by, 0xffe14d, cx=150)
        by += 12
    if g.hatch > 0:
        ui_ctext("MAYFLY HATCH  " + str(int(g.hatch) + 1), by, 0xfff2a8, cx=150)
        by += 12
    if g.boat_banner > 0:
        ui_ctext("WORM DUMP!", by, 0xffb8a8, cx=150)


def draw_tube():
    # Cottagecore cedar-and-brass 3D spinning prize tube!
    tb = g.tube
    if tb is None:
        return
    cx = 160
    cy = 80
    tw = 148
    th = 46
    half_h = th // 2
    x0 = cx - tw // 2
    y0 = cy - half_h
    n = len(TUBE_BONUSES)
    pos = tb["pos"]
    hold = tb["phase"] == "hold"

    # soft warm drop shadow behind barrel
    _rect(x0 - 8, y0 - 1, tw + 20, th + 6, 0x70000000)

    # cozy carved wooden header plaque above the tube
    px0, py0, pw, ph = cx - 54, y0 - 15, 108, 13
    _rect(px0 - 1, py0 - 1, pw + 2, ph + 2, 0x422412)
    _rect(px0, py0, pw, ph, 0x6e4226)
    _rect(px0 + 1, py0 + 1, pw - 2, ph - 2, 0x56321a)
    # tiny cottagecore leaf & flower accents at plaque corners
    for lx in (px0 + 4, px0 + pw - 6):
        _rect(lx, py0 + 5, 2, 2, 0x6cc068)
        _rect(lx + 1, py0 + 4, 2, 2, 0xffa8c8)
    ui_ctext("RAINBOW BLESSING", py0 + 4, 0xf8ebd0, cx=cx, small=True, shadow=False)

    # 3D cylindrical drum strips (foreshortened staves wrapped around the rolling tube)
    for dy in range(-half_h, half_h, 2):
        ny = clamp((dy + 1) / float(half_h), -0.99, 0.99)
        theta = math.asin(ny)
        s = pos + theta * 0.92
        idx = int(math.floor(s + 0.5)) % n
        frac = (s + 0.5) - math.floor(s + 0.5)
        shade = 0.30 + 0.70 * math.cos(theta)
        base_c = TUBE_BONUSES[idx][3]
        if frac < 0.065 or frac > 0.935:
            col = 0x2c1a0e  # carved wood seam between painted staves
        else:
            col = lerp_col(0x1e120a, base_c, shade)
            if -0.45 < theta < -0.18:
                col = lerp_col(col, 0xfff6e0, 0.14)  # warm wooden sheen highlight
        _rect(x0, cy + dy, tw, 2, col)

    # scrolling stave labels curving over the cylinder
    c_idx = int(math.floor(pos + 0.5))
    for off in (-1, 0, 1):
        si = c_idx + off
        dtheta = (si - pos) / 0.92
        if abs(dtheta) > 1.28:
            continue
        ly = int(cy + math.sin(dtheta) * half_h) - 3
        b = TUBE_BONUSES[si % n]
        lbl = b[1]
        if b[0] == "x2":
            lbl = "POINTS x" + str(bless_x2_mult()).replace(".0", "")
        elif b[0] == "small":
            lbl = ("SMELT" if is_muskoka() else "MINNOWS") + " x" + str(bless_small_mult()).replace(".0", "")
        elif b[0] == "big":
            lbl = "BIG FISH x" + str(bless_big_mult()).replace(".0", "")
        lit = math.cos(dtheta)
        tcol = b[4] if (hold and off == 0) else lerp_col(0x3a2618, 0xfff8e6, lit)
        ui_ctext(lbl, ly, tcol, cx=cx, small=True, shadow=(off == 0))

    # winning center glow band when landed
    if hold:
        pulse = 0x38 if int(g.time * 10) % 2 == 0 else 0x20
        _rect(x0, cy - 8, tw, 16, (pulse << 24) | 0xfff4b0)
        _rect(x0, cy - 8, tw, 1, 0xffe484)
        _rect(x0, cy + 8, tw, 1, 0xffe484)

    # turned cedar wood end-caps + gleaming brass ferrules
    for side in (-1, 1):
        ex = (x0 - 8) if side < 0 else (x0 + tw)
        bx = (x0 - 2) if side < 0 else (x0 + tw - 1)
        for dy in range(-half_h - 1, half_h + 1, 2):
            ny = clamp((dy + 1) / float(half_h + 1), -0.99, 0.99)
            sh = 0.28 + 0.72 * math.cos(math.asin(ny))
            _rect(ex, cy + dy, 8, 2, lerp_col(0x281408, 0x9c6438, sh))
            _rect(bx, cy + dy, 3, 2, lerp_col(0x4a3410, 0xe8bc52, sh))
        # brass rivets on end-caps
        _rect(ex + 3, cy - 10, 2, 2, 0xffe896)
        _rect(ex + 3, cy + 8, 2, 2, 0xc89834)
    # top & bottom carved wood rim edges
    _rect(x0 - 8, y0 - 2, tw + 16, 2, 0x3a2010)
    _rect(x0 - 8, y0 + th, tw + 16, 2, 0x2a160a)

    # brass pointer arrows at center left & right
    _tri(x0 - 11, cy - 5, x0 - 11, cy + 5, x0 - 2, cy, 0xffe078)
    _tri(x0 + tw + 11, cy - 5, x0 + tw + 11, cy + 5, x0 + tw + 2, cy, 0xffe078)

    # celebration ribbon below once the tube lands
    if hold:
        b = TUBE_BONUSES[tb["win"]]
        rw = 166
        rx = cx - rw // 2
        ry = y0 + th + 5
        _rect(rx - 1, ry - 1, rw + 2, 16, 0x422412)
        _rect(rx, ry, rw, 14, 0x5c361c)
        ui_ctext(b[2], ry + 4, b[4], cx=cx, small=True, shadow=False)


def draw_migrate():
    rect(0, 0, W, H, 0xe4140e24)
    ui_text("MIGRATE SOUTH", 8, 7, 0xffd94a)
    text("SEASON " + str(g.seasons + 1), 104, 11, 0xc8b4e0, True)
    # golden feather balance pill
    rect(168, 5, 94, 16, 0xc8261a3c)
    rect(169, 6, 92, 14, 0x30ffd94a)
    # tiny golden feather icon
    line(174, 15, 180, 9, 0xffd94a, 2)
    rect(179, 8, 2, 2, 0xfff8c8)
    fs = str(g.gfeathers) + " FEATHERS"
    text(fs, 185, 10, 0xffd94a, True)
    bx, by, bw, bh = STATS_BACK_BTN
    draw_button("BACK", bx, by, bw, bh, in_box(STATS_BACK_BTN))

    # Top banner: Fly South prestige card
    pend = pending_feathers()
    rect(6, 26, 308, 44, 0xd0221636)
    rect(6, 26, 308, 2, 0xffd94a if pend > 0 else 0x4a3c68)
    if pend > 0:
        text("READY TO FLY SOUTH FOR WINTER!", 12, 31, 0xffe896, True)
        text("EARN +" + str(pend) + " GOLDEN FEATHERS (NEW SEASON)", 12, 42, 0x7dff8a, True)
        text("KEEPS RELICS, STATS & SPRING PERKS FOREVER.", 12, 54, 0xbcd0e0, True)
    else:
        text("UNLOCK LAKE MUSKOKA & REACH 2.0M SEASON PTS", 12, 31, 0xc8b4d8, True)
        text("SEASON TOTAL: " + fmt(g.total) + " / 2.0M", 12, 42, 0x9fb8cc, True)
        text("KEEPS RELICS, STATS & SPRING PERKS FOREVER.", 12, 54, 0x8fa0b8, True)

    fx, fy, fw, fh = MIG_FLY_BTN
    fhov = in_box(MIG_FLY_BTN)
    if pend > 0:
        bg = 0xff8c5a if g.sure_mig > 0 else (0xffd94a if fhov else 0xffe896)
        rect(fx + 1, fy + 1, fw, fh, 0x60000000)
        rect(fx, fy, fw, fh, bg)
        if g.sure_mig > 0:
            ui_ctext("SURE? CLICK!", fy + 5, 0x1a1428, cx=fx + fw // 2, small=True, shadow=False)
            ui_ctext("NEW SPRING", fy + 16, 0x3a2018, cx=fx + fw // 2, small=True, shadow=False)
        else:
            ui_ctext("FLY SOUTH", fy + 5, 0x1a1428, cx=fx + fw // 2, small=True, shadow=False)
            ui_ctext("+" + str(pend) + " FEATHERS", fy + 16, 0x4a3210, cx=fx + fw // 2, small=True, shadow=False)
    else:
        rect(fx, fy, fw, fh, 0x2c2440)
        ui_ctext("NOT YET", fy + 10, 0x786c92, cx=fx + fw // 2, small=True, shadow=False)

    # 8 Permanent Spring Perks (2 columns x 4 rows)
    for i in range(len(META_UPG)):
        u = META_UPG[i]
        cx, cy, cw, ch = meta_card(i)
        level = mlv(u[0])
        maxed = level >= u[6]
        cost = meta_cost(u)
        afford = not maxed and g.gfeathers >= cost
        hov = in_box((cx, cy, cw, ch))
        bg = 0xd02e2444 if hov else (0xc8262230 if maxed else 0xc81a142c)
        border = 0xffd94a if maxed else (0x7dff8a if afford else (0x8a7aa8 if hov else 0x362c50))
        rect(cx, cy, cw, ch, border)
        rect(cx + 1, cy + 1, cw - 2, ch - 2, bg)
        text(u[1], cx + 5, cy + 5, 0xffd94a if maxed else (0xffffff if hov or afford else 0xc8d4e4), True)
        lv_s = "MAX" if maxed else ("LV " + str(level) + "/" + str(u[6]))
        text(lv_s, cx + cw - 5 - len(lv_s) * 4, cy + 5, 0xffd94a if maxed else 0x9fc3e0, True)
        text(u[2], cx + 5, cy + 15, 0xbcd0e0, True)
        if maxed:
            cs, ccol = "OWNED FOREVER", 0xffd94a
        else:
            cs = "COST: " + str(cost) + (" FEATHER" if cost == 1 else " FEATHERS")
            ccol = 0x7dff8a if afford else (0xff6060 if g.deny > 0 and hov else 0xff9a7a)
        text(cs, cx + 5, cy + 26, ccol, True)


def draw_tree():
    if g.show_stats:
        draw_stats()
        return
    if g.show_migrate:
        draw_migrate()
        return
    # header: how the day went, and what's in the bank
    if g.day_pts >= 0:
        ui_text("DAY " + str(g.day) + " IS OVER", 6, 4, 0xffffff)
        text("+" + fmt(g.day_pts) + " POINTS TODAY", 7, 18, 0x9fe0ff, True)
    else:
        ui_text("BACK AT THE LAKE", 6, 4, 0xffffff)
    ui_ctext(LAKE.name, 5, 0x8ef2ff if is_muskoka() else 0x9fc3e0, cx=146, small=True)
    mx1, my1, mw1, mh1 = TREE_MENU_BTN
    draw_button("MENU", mx1, my1, mw1, mh1, in_box(TREE_MENU_BTN))
    sx, sy, sw, sh = TREE_STATS_BTN
    draw_button("STATS", sx, sy, sw, sh, in_box(TREE_STATS_BTN))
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
            on = owned(pk) or (k == "feast" and lv("drop") > 0) or (k == "muskoka" and owned("muskoka"))
            line(px, py, x, y, 0xffd94a if on and owned(k) else (0x8fb0d0 if on else 0x2c3c58), 2 if on else 1)
    # the nodes
    for k in TREE:
        x, y, ps = TREE[k]
        u = UPG_BY[k]
        level = upg_lv(k)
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
        level = upg_lv(u[0])
        need = upg_need(u)
        once = u[5] == 1
        title = u[1]
        if is_muskoka() and u[0] == "drop":
            title = "MUSKOKA DROP-OFF"
        elif is_muskoka() and u[0] == "hole":
            title = "MUSKOKA DEEP HOLE"
        top = title + ("" if once else "   LV " + str(level) + " / " + str(u[5]))
        text(top, 9, 209, 0xffffff, True)
        if need:
            text(need, 9, 218, 0x9f8fa0, True)
        else:
            if u[0] == "lake":
                desc = lake_next_desc()
            elif u[0] == "idle":
                desc = idle_desc()
            elif u[0] == "scales":
                desc = scales_desc()
            elif is_muskoka() and u[0] == "drop":
                desc = "COLD BASIN. WHITEFISH, WALLEYE & MUSKIE"
            elif is_muskoka() and u[0] == "hole":
                desc = "DEEP TRENCH. LAKE TROUT & SAPPHIRE PEARLS"
            elif u[0] == "muskoka" and level >= u[5]:
                desc = "UNLOCKED! USE MENU TO SWITCH LAKES."
            else:
                desc = u[2]
            text(desc, 9, 218, 0xbcd0e0, True)
        if level >= u[5]:
            s, col = ("OWNED" if once else "MAXED"), 0xffd94a
        elif need:
            s, col = "", 0
        else:
            cost = upg_cost(u)
            s = "COST " + fmt(cost) + ("" if once else "   (R-CLICK: MAX)")
            col = 0x7dff8a if g.points >= cost else (0xff6060 if g.deny > 0 else 0xff9a7a)
        text(s, 9, 227, col, True)
    elif in_box(TREE_MENU_BTN):
        text("RETURN TO TITLE MENU (ESC)", 9, 211, 0x8ef2ff, True)
        text("SELECT LAKES, VIEW STATS, OR START NEW GAME.", 9, 222, 0xbcd0e0, True)
    elif in_box(TREE_STATS_BTN):
        text("LAKE LOGBOOK & STATS (TAB)", 9, 211, 0x8ef2ff, True)
        text("VIEW CAUGHT SPECIES, RELICS & RECORDS.", 9, 222, 0xbcd0e0, True)
    elif in_box(TREE_AUTO_BTN):
        text("AUTO-START NEXT DAY (FOR IDLE MODE)", 9, 211, 0x7dff8a if g.auto_day else 0x8ef2ff, True)
        text("AUTOMATICALLY BEGINS NEXT DAY WHEN AFK.", 9, 222, 0xbcd0e0, True)
    elif can_show_migrate() and in_box(TREE_MIG_BTN):
        pend = pending_feathers()
        text("MIGRATE SOUTH  (SEASON " + str(g.seasons + 1) + ")", 9, 211, 0xffd94a, True)
        if pend > 0:
            text("FLY SOUTH FOR +" + str(pend) + " PERMANENT GOLDEN FEATHERS!", 9, 222, 0x7dff8a, True)
        else:
            text("SPEND GOLDEN FEATHERS ON PERMANENT SPRING PERKS.", 9, 222, 0xbcd0e0, True)
    else:
        text("POINT AT A CIRCLE TO SEE THE UPGRADE.", 9, 211, 0xbcd0e0, True)
        text("CLICK TO BUY. RIGHT-CLICK MULTI-LEVELS FOR MAX.", 9, 222, 0x8fa8c0, True)
    # Migrate South button (bottom-left above info bar, once Lake Muskoka or Season 2+ reached)
    if can_show_migrate():
        mx0, my0, mw0, mh0 = TREE_MIG_BTN
        mhov = in_box(TREE_MIG_BTN)
        pend = pending_feathers()
        pulse = pend > 0 and int(g.time * 3) % 2 == 0
        rect(mx0 + 1, my0 + 1, mw0, mh0, 0x60000000)
        rect(mx0, my0, mw0, mh0, 0xffd94a if (mhov or pulse) else (0x8a6428 if pend > 0 else 0x3a2e52))
        rect(mx0 + 1, my0 + 1, mw0 - 2, mh0 - 2, 0xffe896 if mhov else (0x523618 if pend > 0 else 0x241c38))
        mlbl = ("MIGRATE +" + str(pend)) if pend > 0 else ("MIGRATE (" + str(g.gfeathers) + ")")
        ui_ctext(mlbl, my0 + 4, 0x1a1428 if mhov else (0xffd94a if pend > 0 else 0xd8c4f0),
                 cx=mx0 + mw0 // 2, small=True, shadow=False)
    # Auto-Day toggle button (right above START DAY)
    ax, ay, aw, ah = TREE_AUTO_BTN
    ahov = in_box(TREE_AUTO_BTN)
    rect(ax + 1, ay + 1, aw, ah, 0x60000000)
    rect(ax, ay, aw, ah, 0xffd94a if ahov else (0x44b868 if g.auto_day else 0x2a405c))
    rect(ax + 1, ay + 1, aw - 2, ah - 2, 0xffe896 if ahov else (0x1a4830 if g.auto_day else 0x142438))
    albl = "AUTO DAY: ON" if g.auto_day else "AUTO DAY: OFF"
    ui_ctext(albl, ay + 4, 0x1a3550 if ahov else (0x7dff8a if g.auto_day else 0x9fb8cc),
             cx=ax + aw // 2, small=True, shadow=False)
    x, y, w, h = START_BTN
    hov = in_start_button()
    rect(x + 1, y + 1, w, h, 0x60000000)
    rect(x, y, w, h, 0xffd94a if hov else 0xffffff)
    ui_ctext("START DAY " + str(g.day + 1), y + 7, 0x1a3550, cx=x + w // 2, small=True, shadow=False)
    if g.auto_day and g.day_pts >= 0 and g.auto_cd > 0:
        sub = "AUTO IN " + str(int(g.auto_cd) + 1)
        ui_ctext(sub, y + 19, 0x1f6a3a, cx=x + w // 2, small=True, shadow=False)
    else:
        text("SPACE", x + w // 2 - 10, y + 19, 0x5a6a80, True)


def draw_button(label, x, y, w, h, hov):
    rect(x + 1, y + 1, w, h, 0x60000000)
    rect(x, y, w, h, 0xffd94a if hov else 0xffffff)
    ui_ctext(label, y + (h - 7) // 2, 0x1a3550, cx=int(x + w / 2), small=True, shadow=False)


def stats_view_data():
    if g.mode == "title" and g.save:
        played = g.save.get("time", 0)
        day = g.save.get("day", 0)
        total = g.save.get("total", 0)
        lvs = g.save.get("lv", {})
        st = load_stats(g.save.get("stats"))
        rels = load_relics(g.save.get("relics"))
    else:
        played = g.played
        day = g.day
        total = g.total
        lvs = g.lv
        st = g.stats
        rels = g.relics
    return played, day, total, lvs, st, rels


def draw_stats():
    played, day, total, lvs, st, rels = stats_view_data()
    eaten = st["eaten"]
    has_muskoka = lake_unlocked(1, lvs)
    pool = ALL_SPECIES if has_muskoka else SPECIES
    total_eaten = 0
    for k in eaten:
        total_eaten += eaten[k]
    found = 0
    for k, _, _ in pool:
        if eaten.get(k, 0) > 0:
            found += 1
    lakes_unlocked = 0
    for i in range(len(LAKES)):
        if lake_unlocked(i, lvs):
            lakes_unlocked += 1
    lakes_total = len(LAKES) + LOCKED_LAKES
    upg_owned = 0
    for k in lvs:
        upg_owned += lvs[k]
    upg_max = 0
    for u in UPG:
        upg_max += u[5]
    if has_muskoka:
        upg_max += 2

    rect(0, 0, W, H, 0xdc081428)
    ui_text("STATS", 8, 7, 0xffffff)
    sv_lk = g.save.get("lake", 0) if (g.mode == "title" and g.save) else g.lake
    st_lake = LAKES[sv_lk]["name"] if 0 <= sv_lk < len(LAKES) else LAKE.name
    text(st_lake, 62, 11, 0x9fc3e0, True)
    bx, by, bw, bh = STATS_BACK_BTN
    draw_button("BACK", bx, by, bw, bh, in_box(STATS_BACK_BTN))

    # Left card: Overview
    rect(6, 26, 134, 208, 0xc80f2036)
    rect(6, 26, 134, 12, 0xff1c3654)
    text("OVERVIEW", 11, 29, 0xffd94a, True)
    rows = (
        ("TIME PLAYED", fmt_time(played), 0xffffff),
        ("DAYS", str(day), 0xffffff),
        ("TOTAL POINTS", fmt(total), 0xffd94a),
        ("BEST DAY", fmt(st["best_day"]), 0xffe896),
        ("TOTAL EATEN", fmt(total_eaten), 0x7dff8a),
        ("SPECIES", str(found) + " / " + str(len(pool)), 0x8ef2ff),
        ("TREASURES", str(len(rels)) + " / " + str(len(RELICS)), 0xffd94a),
        ("RAINBOW FISH", fmt(st.get("rainbows", 0)), 0xffb8f0),
        ("LAKES", str(lakes_unlocked) + " / " + str(lakes_total), 0x8ef2ff),
        ("UPGRADES", str(upg_owned) + " / " + str(upg_max), 0xbcd0e0),
        ("DEEPEST DIVE", str(st["deepest"]) + " M", 0x9fd8ff),
        ("BEST CHAIN", str(st["best_chain"]) if st["best_chain"] > 0 else "-", 0xffe14d),
        ("LOON CALLS", fmt(st["calls"]), 0xc8e8ff),
        ("CHICKS FED", fmt(st["chicks_fed"]), 0xffd27d),
        ("BREACH LEAPS", fmt(st["leaps"]), 0xd8f4ff),
        ("OUT OF AIR", fmt(st["gasps"]), 0xff9a8a),
    )
    for i in range(len(rows)):
        ry = 42 + i * 12
        if i % 2 == 0:
            rect(8, ry - 2, 130, 10, 0x16ffffff)
        lbl, val, vcol = rows[i]
        text(lbl, 11, ry, 0x9fb8cc, True)
        text(val, 135 - len(val) * 4, ry, vcol, True)

    # Right card: Catch Log & Sunken Treasures tabs
    rect(146, 26, 168, 208, 0xc80f2036)
    rect(146, 26, 168, 12, 0xff1c3654)
    text("LOG", 151, 29, 0xffd94a, True)
    tabs = stats_tabs_for(has_muskoka)
    ids = [t[0] for t in tabs]
    tab = g.stats_tab if g.stats_tab in ids else 0
    for ti, tb, tlbl in tabs:
        tx, ty, tw, th = tb
        act = tab == ti
        hov = in_box(tb)
        rect(tx, ty, tw, th, 0xffd94a if act else (0x2e587e if hov else 0x142840))
        ui_ctext(tlbl, ty + 2, 0x102030 if act else 0xbcd4e8, cx=tx + tw // 2, small=True, shadow=False)
    if tab == 0:
        for i in range(len(SPECIES)):
            k, name, sw = SPECIES[i]
            cnt = eaten.get(k, 0)
            ry = 42 + i * 10
            if i % 2 == 0:
                rect(148, ry - 2, 164, 9, 0x16ffffff)
            if cnt > 0:
                rect(151, ry + 1, 4, 4, sw)
                rare = k in ("golden", "pearl", "sturgeon", "bpearl")
                text(name, 159, ry, 0xffe896 if rare else 0xe8f4ff, True)
                cs = fmt(cnt)
                text(cs, 309 - len(cs) * 4, ry, 0xffd94a if rare else 0xffffff, True)
            else:
                rect(151, ry + 1, 4, 4, 0x26384e)
                text("???", 159, ry, 0x4e647c, True)
                text("-", 305, ry, 0x4e647c, True)
    elif tab == 1:
        m_found = 0
        m_total = 0
        for k, _, _, _ in MUSKOKA_SPECIES:
            c = eaten.get(k, 0)
            if c > 0:
                m_found += 1
                m_total += c
        text("LAKE MUSKOKA EXCLUSIVES", 151, 44, 0x8ef2ff, True)
        mfs = str(m_found) + " / " + str(len(MUSKOKA_SPECIES))
        text(mfs, 309 - len(mfs) * 4, 44, 0x9fc3e0, True)
        for i in range(len(MUSKOKA_SPECIES)):
            k, name, sw, tag = MUSKOKA_SPECIES[i]
            cnt = eaten.get(k, 0)
            ry = 58 + i * 24
            rect(148, ry - 3, 164, 21, 0x1cffffff if i % 2 == 0 else 0x0effffff)
            if cnt > 0:
                rect(152, ry + 2, 5, 5, sw)
                rare = k in ("laker", "muskie", "spearl")
                text(name, 162, ry, 0xffe896 if rare else 0xe8f4ff, True)
                text(tag + "  (" + fmt(KIND[k][0]) + " PTS)", 162, ry + 9, 0x8cb8d4, True)
                cs = fmt(cnt)
                text(cs, 309 - len(cs) * 4, ry + 3, 0xffd94a if rare else 0xffffff, True)
            else:
                rect(152, ry + 2, 5, 5, 0x26384e)
                text("???", 162, ry, 0x4e647c, True)
                text(tag, 162, ry + 9, 0x3e546c, True)
                text("-", 305, ry + 3, 0x4e647c, True)
        rect(148, 206, 164, 24, 0x18000000)
        text("MUSKOKA EXCLUSIVES EATEN", 152, 210, 0x9fb8cc, True)
        ts = fmt(m_total)
        text(ts, 309 - len(ts) * 4, 210, 0x7dff8a, True)
        text("SHARED FISH ALSO WORTH 2x-3x!", 152, 220, 0x7ceeff, True)
    else:
        text("SUNKEN TREASURES", 151, 44, 0xffd94a, True)
        rfs = str(len(rels)) + " / " + str(len(RELICS))
        text(rfs, 309 - len(rfs) * 4, 44, 0xffe896, True)
        for i in range(len(RELICS)):
            rk, name, bonus, _, _, _, loc = RELICS[i]
            got = rk in rels
            ry = 58 + i * 24
            rect(148, ry - 3, 164, 21, 0x22ffd94a if got else (0x16ffffff if i % 2 == 0 else 0x0cffffff))
            if got:
                draw_relic_icon(rk, 158, ry + 9, False)
                text(name, 170, ry, 0xffe896, True)
                text(bonus, 170, ry + 9, 0x7dff8a, True)
            else:
                circ(158, ry + 7, 4, 0x223248)
                text("?", 156, ry + 4, 0x4e647c, True)
                text("???", 170, ry, 0x4e647c, True)
                text("RARE IN " + loc, 170, ry + 9, 0x3e546c, True)
        rect(148, 206, 164, 24, 0x18000000)
        text("RARE LAKEBED FINDS.", 152, 210, 0x9fb8cc, True)
        text("PASSIVES STAY ACTIVE FOREVER!", 152, 220, 0xffe896, True)


def draw_title():
    if g.tscreen == "lakes":
        draw_lakes()
        return
    if g.tscreen == "stats":
        draw_stats()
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
        ui_ctext(fmt(g.save.get("points", 0)) + " points saved", 202, 0xd8f4ff, cx=160, small=True)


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
            locked = not title_lake_unlocked(i)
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
    sel_locked = not title_lake_unlocked(g.lake_sel)
    by = 44 + (len(LAKES) + LOCKED_LAKES) * 18 + 8
    for j in range(len(lk["blurb"])):
        text(lk["blurb"][j], 9, by + j * 9, 0x8fa8c0, True)
    if sel_locked and lk.get("unlock_hint"):
        text(lk["unlock_hint"], 9, by + len(lk["blurb"]) * 9 + 4, 0xd8a864, True)
    elif not g.fresh and g.save:
        d = depth(g.lake_sel, g.save.get("lv", {}))
        dnames = ("SHALLOWS", "THE DROP-OFF", "THE DEEP HOLE")
        text("DEPTH: " + dnames[clamp(d, 0, 2)], 9, by + len(lk["blurb"]) * 9 + 4, 0x8ef2ff, True)
    if sel_locked:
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
    if g.oy < WATER:
        draw_sky()
    draw_lake_back()
    draw_lilies()
    # dawn, sunset and night tint the lake (under the loons and food, so they stay easy to see)
    tc, ta = lake_tint(day_p())
    if ta > 0:
        rect(0, max(WATER, g.oy), W, H, (ta << 24) | tc)
    draw_fire_glints()
    draw_boat()
    for f in g.food:
        if not f["held"] and on_screen(f["y"], 30):
            draw_food(f)
    for h in g.helpers:
        if h["loon"]:
            h["loon"].draw()
        elif h["phase"] in ("in", "out") and not (h["phase"] == "in" and h["delay"] > 0):
            draw_flier(h["x"], h["y"], h["f"], h["flap"], 0.85)
    if g.mode == "travel" and g.travel is not None:
        tr = g.travel
        for i in range(len(g.babies)):
            if i < len(tr["babies"]) and not tr["babies"][i]["landed"]:
                bf = tr["babies"][i]
                draw_flier(bf["x"], bf["y"], tr["f"], bf["flap"], 0.56)
            else:
                g.babies[i].draw()
        if tr["landed"]:
            g.loon.draw()
        else:
            draw_flier(tr["x"], tr["y"], tr["f"], tr["flap"], 1.05)
    else:
        for b in g.babies:
            if b is not g.loon.rider or b.ride not in ("climb", "ride", "hop_off"):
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
    if g.mode == "travel":
        draw_travel()
        return
    if g.mode == "tree":
        draw_tree()
        return
    if g.mode == "dusk":
        return
    draw_hud()
    draw_tube()
    # where the head is headed
    if not g.idle:
        circ(g.mx, g.my, 2.5, 0x80ffffff)
        rect(g.mx, g.my, 1, 1, 0x1a3550)
