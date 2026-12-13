# SPORK
# Pick SPOON (Left) or FORK (Right) for all 30 foods!
#   Spoon: Left Arrow / A / Click Left
#   Fork:  Right Arrow / D / Click Right
# Clear all 30 foods without getting 3 strikes. Build streaks & move fast!
import math
from pyx_ui import ui_verb_flash
from pyx_score import quick_score, fmt_detail

MAX_STRIKES = 3

# Exact 30-food pool: (id, display_name, utensil: 0=SPOON, 1=FORK)
FOODS = [
    # 15 SPOON
    ("tomato_soup",     "TOMATO SOUP",     0),
    ("cereal",          "CEREAL",          0),
    ("oatmeal",         "OATMEAL",         0),
    ("yogurt",          "YOGURT",          0),
    ("ice_cream",       "ICE CREAM",       0),
    ("pudding",         "PUDDING",         0),
    ("ramen_broth",     "RAMEN BROTH",     0),
    ("chili",           "CHILI",           0),
    ("applesauce",      "APPLESAUCE",      0),
    ("mashed_potatoes", "MASHED POTATOES", 0),
    ("risotto",         "RISOTTO",         0),
    ("clam_chowder",    "CLAM CHOWDER",    0),
    ("stew",            "STEW",            0),
    ("sorbet",          "SORBET",          0),
    ("jello",           "JELLO",           0),
    # 15 FORK
    ("steak",           "STEAK",           1),
    ("spaghetti",       "SPAGHETTI",       1),
    ("french_fries",    "FRENCH FRIES",    1),
    ("salad",           "SALAD",           1),
    ("pancakes",        "PANCAKES",        1),
    ("chicken_breast",  "CHICKEN BREAST",  1),
    ("sausage",         "SAUSAGE",         1),
    ("lasagna",         "LASAGNA",         1),
    ("meatballs",       "MEATBALLS",       1),
    ("broccoli",        "BROCCOLI",        1),
    ("bacon",           "BACON",           1),
    ("pierogies",       "PIEROGIES",       1),
    ("ravioli",         "RAVIOLI",         1),
    ("pork_chop",       "PORK CHOP",       1),
    ("roasted_potatoes","ROASTED POTATOES",1),
]


class Obj:
    pass


g = Obj()
g.best_score = 0
g.best_time = 999.0


def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def rint(n):
    if n <= 1:
        return 0
    v = int(rnd(n))
    return n - 1 if v >= n else v


def shuffle_list(seq):
    a = list(seq)
    for i in range(len(a) - 1, 0, -1):
        j = rint(i + 1)
        a[i], a[j] = a[j], a[i]
    return a


def fmt_time(sec):
    s = max(0.0, sec)
    tenths = int(round(s * 10.0))
    return str(tenths // 10) + "." + str(tenths % 10)


def center_x(s, small=False):
    cw = 4 if small else 7
    return int(160 - len(s) * cw * 0.5)


def shadow_text(s, x, y, col, small=False):
    text(s, int(x) + 1, int(y) + 1, 0x100c0e, small=small)
    text(s, int(x), int(y), col, small=small)


def center_text(s, y, col, small=False):
    shadow_text(s, center_x(s, small), y, col, small=small)


def draw_border(x, y, w, h, col):
    rect(int(x), int(y), int(w), 1, col)
    rect(int(x), int(y + h - 1), int(w), 1, col)
    rect(int(x), int(y), 1, int(h), col)
    rect(int(x + w - 1), int(y), 1, int(h), col)


def draw_disc(cx, cy, r, col):
    r = int(r)
    cx = int(cx)
    cy = int(cy)
    r2 = r * r
    for dy in range(-r, r + 1):
        dx = int(math.sqrt(max(0, r2 - dy * dy)))
        rect(cx - dx, cy + dy, dx * 2 + 1, 1, col)


def draw_oval(cx, cy, rx, ry, col):
    rx = max(1, int(rx))
    ry = max(1, int(ry))
    cx = int(cx)
    cy = int(cy)
    for dy in range(-ry, ry + 1):
        ny = float(dy) / float(ry)
        dx = int(rx * math.sqrt(max(0.0, 1.0 - ny * ny)))
        rect(cx - dx, cy + dy, dx * 2 + 1, 1, col)


# ============================================================================
# LIFECYCLE & GAMEPLAY
# ============================================================================

def _init():
    stop_sounds()
    g.state = "title"
    g.deck = list(FOODS)
    g.idx = 0
    g.results = []
    g.score = 0
    g.correct = 0
    g.strikes = 0
    g.streak = 0
    g.best_streak = 0
    g.elapsed = 0.0
    g.item_t = 0.0
    g.speed_bonus = 0
    g.won = False
    g.over_t = 0.0
    g.slide_t = 0.0
    g.lunge_l = 0.0
    g.lunge_r = 0.0
    g.flash_col = 0
    g.flash_t = 0.0
    g.shake = 0.0
    g.popups = []
    g.demo_idx = 0
    g.demo_t = 0.0
    g.verb_t = 0.0
    if challenge_mode():
        start_game()
        g.state = "verb"
        g.verb_t = 0.0


def start_game():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "play"
    g.deck = shuffle_list(FOODS)
    g.idx = 0
    g.results = []
    g.score = 0
    g.correct = 0
    g.strikes = 0
    g.streak = 0
    g.best_streak = 0
    g.elapsed = 0.0
    g.item_t = 0.0
    g.speed_bonus = 0
    g.won = False
    g.over_t = 0.0
    g.slide_t = 1.0
    g.lunge_l = 0.0
    g.lunge_r = 0.0
    g.flash_col = 0
    g.flash_t = 0.0
    g.shake = 0.0
    g.popups = []
    sfx("start", 0.80)


def streak_mult(s):
    if s >= 15:
        return 5
    if s >= 10:
        return 4
    if s >= 6:
        return 3
    if s >= 3:
        return 2
    return 1


def add_popup(msg, x, y, col, life=0.75):
    g.popups.append([msg, float(x), float(y), col, 0.0, life])


def finish_run(won):
    g.state = "over"
    g.won = won
    g.over_t = t()
    if won:
        # Speed bonus for fast clears (under 55s earns bonus, blazing <20s earns big bonus)
        g.speed_bonus = int(clamp((55.0 - g.elapsed) * 32.0, 0.0, 1400.0))
        g.score += g.speed_bonus
        g.score = quick_score(g.score / 15350.0)
        if g.score > g.best_score:
            g.best_score = g.score
        if g.elapsed < g.best_time:
            g.best_time = g.elapsed
        sfx("win", 0.86)
        detail = str(g.correct) + "/30 " + fmt_time(g.elapsed) + "s"
    else:
        g.speed_bonus = 0
        g.score = quick_score(g.score / 15350.0)
        if g.score > g.best_score:
            g.best_score = g.score
        sfx("lose", 0.82)
        detail = str(g.correct) + "/30 3 STRIKES"

    if challenge_mode():
        challenge_submit(g.score, fmt_detail(detail))


def choose_utensil(choice):
    # choice: 0 = SPOON, 1 = FORK
    if choice == 0:
        g.lunge_l = 1.0
    else:
        g.lunge_r = 1.0

    fid, fname, expected = g.deck[g.idx]
    if choice == expected:
        g.correct += 1
        old_m = streak_mult(g.streak)
        g.streak += 1
        if g.streak > g.best_streak:
            g.best_streak = g.streak
        new_m = streak_mult(g.streak)
        fast_pts = int(clamp(65.0 - g.item_t * 45.0, 0.0, 65.0))
        pts = 100 * new_m + fast_pts
        g.score += pts
        g.results.append(1)
        g.flash_col = 0x52eb94
        g.flash_t = 0.16
        if new_m > old_m:
            sfx("streak", 0.80)
            add_popup("x" + str(new_m) + " STREAK! +" + str(pts), 160, 74, 0xffdf48, 0.85)
        else:
            sfx("spoon" if choice == 0 else "fork", 0.75)
            add_popup("+" + str(pts), 160, 78, 0x62f29c, 0.65)
    else:
        g.strikes += 1
        g.streak = 0
        g.results.append(0)
        g.flash_col = 0xff4c5c
        g.flash_t = 0.24
        g.shake = 1.0
        sfx("wrong", 0.82)
        right_word = "SPOON!" if expected == 0 else "FORK!"
        add_popup("STRIKE! USE " + right_word, 160, 74, 0xff6270, 0.90)

    g.idx += 1
    g.item_t = 0.0
    g.slide_t = 1.0

    if g.strikes >= MAX_STRIKES:
        finish_run(False)
    elif g.idx >= len(g.deck):
        finish_run(True)


def _update():
    d = min(dt(), 0.05)

    g.slide_t = max(0.0, g.slide_t - d * 7.0)
    g.lunge_l = max(0.0, g.lunge_l - d * 6.0)
    g.lunge_r = max(0.0, g.lunge_r - d * 6.0)
    g.flash_t = max(0.0, g.flash_t - d)
    g.shake = max(0.0, g.shake - d * 4.5)

    alive = []
    for p in g.popups:
        p[4] += d
        p[2] -= d * 26.0
        if p[4] < p[5]:
            alive.append(p)
    g.popups = alive

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "play"
        return

    if g.state == "title":
        g.demo_t += d
        if g.demo_t >= 1.1:
            g.demo_t = 0.0
            g.demo_idx = (g.demo_idx + 1) % len(FOODS)
            g.slide_t = 1.0
        if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
            start_game()
        return

    if g.state == "over":
        if not challenge_mode() and t() - g.over_t > 0.55:
            if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
                start_game()
        return

    # Playing
    g.elapsed += d
    g.item_t += d

    if btnp(0):
        choose_utensil(0)
        return
    if btnp(1):
        choose_utensil(1)
        return

    if mouse_btnp(0):
        mx = mouse_x()
        my = mouse_y()
        if my >= 24:
            if mx < 160:
                choose_utensil(0)
            else:
                choose_utensil(1)


# ============================================================================
# PIXEL-ART UTENSILS & ALL 30 FOODS
# ============================================================================

def draw_spoon_icon(cx, cy):
    cx = int(cx)
    cy = int(cy)
    # Shadow
    draw_oval(cx + 2, cy - 18, 12, 16, 0x101824)
    rect(cx - 2, cy - 2, 7, 42, 0x101824)
    # Bowl of spoon
    draw_oval(cx, cy - 20, 12, 16, 0xb8c8da)
    draw_oval(cx, cy - 20, 9, 13, 0xdbe7f5)
    draw_oval(cx - 2, cy - 23, 5, 7, 0xf8fbff)
    draw_oval(cx + 2, cy - 16, 4, 6, 0x99aec4)
    # Handle
    rect(cx - 3, cy - 5, 6, 42, 0x9eb2c7)
    rect(cx - 2, cy - 5, 4, 40, 0xd8e4f2)
    rect(cx - 1, cy - 3, 2, 36, 0xf4f9ff)
    draw_oval(cx, cy + 37, 4, 4, 0xd8e4f2)


def draw_fork_icon(cx, cy):
    cx = int(cx)
    cy = int(cy)
    # Shadow
    rect(cx - 11, cy - 35, 24, 24, 0x101824)
    rect(cx - 2, cy - 11, 7, 50, 0x101824)
    # 4 crisp tines
    for tx in (-11, -5, 1, 7):
        rect(cx + tx, cy - 37, 4, 21, 0x9eb2c7)
        rect(cx + tx + 1, cy - 37, 2, 20, 0xe2edf8)
        rect(cx + tx + 1, cy - 37, 1, 14, 0xffffff)
    # Shoulder
    rect(cx - 11, cy - 17, 22, 6, 0xa8bcd0)
    rect(cx - 10, cy - 16, 20, 4, 0xdce7f4)
    rect(cx - 7, cy - 12, 14, 4, 0xb8cadc)
    # Handle
    rect(cx - 3, cy - 8, 6, 45, 0x9eb2c7)
    rect(cx - 2, cy - 8, 4, 43, 0xd8e4f2)
    rect(cx - 1, cy - 6, 2, 39, 0xf4f9ff)
    draw_oval(cx, cy + 37, 4, 4, 0xd8e4f2)


def draw_food_art(fid, cx, cy):
    cx = int(cx)
    cy = int(cy)
    # Plate or bowl base
    is_bowl = fid in (
        "tomato_soup", "cereal", "oatmeal", "yogurt", "ice_cream", "pudding",
        "ramen_broth", "chili", "applesauce", "risotto", "clam_chowder", "stew", "sorbet"
    )
    if is_bowl:
        draw_disc(cx, cy + 2, 36, 0x261d24)
        draw_disc(cx, cy, 35, 0xd9e1eb)
        draw_disc(cx, cy, 31, 0xf7fafc)
        draw_disc(cx, cy, 27, 0xd0d8e4)
    else:
        draw_disc(cx, cy + 2, 39, 0x261d24)
        draw_disc(cx, cy, 38, 0xdce4ee)
        draw_disc(cx, cy, 35, 0xffffff)
        draw_disc(cx, cy, 28, 0xf0f4f8)

    if fid == "tomato_soup":
        draw_disc(cx, cy, 25, 0xd93829)
        draw_disc(cx - 2, cy - 2, 20, 0xef4e3c)
        # Cream swirl + basil leaf
        draw_oval(cx - 5, cy - 4, 7, 3, 0xfff3d6)
        draw_oval(cx + 4, cy + 3, 6, 3, 0xfff3d6)
        rect(cx - 2, cy - 2, 6, 4, 0x3ba84a)
        rect(cx, cy - 4, 3, 2, 0x5ed168)

    elif fid == "cereal":
        draw_disc(cx, cy, 25, 0xf2f6ff)
        # Colorful O's
        cols = [0xffc845, 0xf27d3b, 0x62d982, 0xff6b8b, 0x58c4f5]
        pts = [(-12,-8),(-3,-14),(8,-10),(-15,3),(-4,-2),(6,0),(14,-2),(-10,12),(2,11),(11,9),(0,-7),(-7,6)]
        for i, pt in enumerate(pts):
            ox, oy = pt
            draw_disc(cx + ox, cy + oy, 4, cols[i % len(cols)])
            draw_disc(cx + ox, cy + oy, 1, 0xf2f6ff)

    elif fid == "oatmeal":
        draw_disc(cx, cy, 25, 0xd9c29c)
        draw_disc(cx, cy, 21, 0xe8d5b5)
        for ox, oy in [(-10,-6),(-2,-11),(9,-5),(-8,6),(3,8),(11,4),(0,0)]:
            rect(cx + ox, cy + oy, 4, 3, 0xc7aa7d)
        # Berries & brown sugar pat
        draw_disc(cx - 6, cy - 2, 3, 0x3b4899)
        draw_disc(cx + 6, cy - 6, 3, 0xd93a4a)
        draw_disc(cx + 2, cy + 5, 3, 0x3b4899)
        rect(cx - 3, cy - 3, 6, 6, 0xffe074)

    elif fid == "yogurt":
        draw_disc(cx, cy, 25, 0xfff7fa)
        draw_disc(cx, cy, 20, 0xffe6f0)
        draw_oval(cx - 2, cy - 3, 12, 8, 0xffffff)
        # Strawberry & granola bits
        draw_disc(cx - 7, cy - 4, 4, 0xe83b52)
        draw_disc(cx + 7, cy + 2, 4, 0xe83b52)
        for ox, oy in [(-2,8),(5,-9),(-11,5),(11,-4),(0,2)]:
            rect(cx + ox, cy + oy, 3, 2, 0xc98c44)

    elif fid == "ice_cream":
        draw_disc(cx, cy + 4, 24, 0x99d9f2)
        draw_disc(cx - 9, cy + 1, 12, 0xff9ec2)
        draw_disc(cx + 9, cy + 1, 12, 0xfff2c2)
        draw_disc(cx, cy - 8, 12, 0x855036)
        # Cherry on top
        draw_disc(cx, cy - 17, 4, 0xe6293c)
        rect(cx, cy - 23, 2, 5, 0x3aa349)

    elif fid == "pudding":
        draw_disc(cx, cy, 25, 0x6b3a22)
        draw_disc(cx, cy, 21, 0x854a2d)
        # Glossy shine + whipped cream dollop
        draw_oval(cx - 9, cy - 9, 6, 3, 0xa86544)
        draw_disc(cx, cy, 8, 0xfffaf0)
        draw_disc(cx, cy - 3, 5, 0xffffff)

    elif fid == "ramen_broth":
        draw_disc(cx, cy, 25, 0xc77728)
        draw_disc(cx, cy, 21, 0xde9136)
        # Golden oil droplets + scallions + half egg
        for ox, oy in [(-12,-6),(-4,-13),(10,-8),(-13,7),(8,10),(2,13)]:
            draw_disc(cx + ox, cy + oy, 2, 0xffd25e)
        draw_oval(cx - 6, cy + 2, 8, 6, 0xffffff)
        draw_disc(cx - 6, cy + 2, 4, 0xffa824)
        for ox, oy in [(5,-4),(9,-1),(4,4),(11,5)]:
            rect(cx + ox, cy + oy, 4, 3, 0x45b849)

    elif fid == "chili":
        draw_disc(cx, cy, 25, 0x8f2819)
        draw_disc(cx, cy, 21, 0xad3421)
        # Kidney beans & cheese shreds
        for ox, oy in [(-11,-5),(4,-11),(11,2),(-7,9),(3,7),(-1,-1)]:
            draw_oval(cx + ox, cy + oy, 4, 2, 0x5c1710)
        for ox, oy in [(-5,-7),(2,-3),(-3,3),(6,-4),(-9,2)]:
            rect(cx + ox, cy + oy, 5, 2, 0xffd447)

    elif fid == "applesauce":
        draw_disc(cx, cy, 25, 0xe0b958)
        draw_disc(cx, cy, 21, 0xf2cf6d)
        draw_oval(cx - 5, cy - 5, 10, 6, 0xfae191)
        # Cinnamon specks
        for ox, oy in [(-6,-2),(4,-6),(0,0),(7,4),(-4,7),(2,3),(-8,3)]:
            rect(cx + ox, cy + oy, 2, 2, 0x8f4e21)

    elif fid == "mashed_potatoes":
        draw_disc(cx, cy + 2, 24, 0xebe0c0)
        draw_disc(cx, cy - 2, 20, 0xfff8e2)
        draw_disc(cx - 6, cy - 6, 10, 0xffffff)
        # Gravy pool + melting butter pat
        draw_oval(cx + 1, cy + 1, 10, 6, 0x8c5626)
        rect(cx - 4, cy - 4, 8, 7, 0xffe042)
        rect(cx + 5, cy - 9, 3, 2, 0x48a84c)

    elif fid == "risotto":
        draw_disc(cx, cy, 25, 0xe8d597)
        draw_disc(cx, cy, 21, 0xf5e5ae)
        for ox, oy in [(-12,-4),(-4,-10),(6,-9),(12,-2),(-10,7),(-1,4),(9,7),(2,-2)]:
            rect(cx + ox, cy + oy, 4, 2, 0xfff7d4)
        # Mushrooms & herb sprig
        for ox, oy in [(-7,-2),(6,2),(-2,8)]:
            draw_oval(cx + ox, cy + oy, 4, 3, 0x9c7b58)
        rect(cx - 1, cy - 5, 5, 3, 0x47ab4b)

    elif fid == "clam_chowder":
        draw_disc(cx, cy, 25, 0xebdfc8)
        draw_disc(cx, cy, 22, 0xf7f0e1)
        # Potato chunks + clams + oyster crackers
        for ox, oy in [(-10,-6),(7,-7),(-6,8),(9,5),(0,-1)]:
            rect(cx + ox - 3, cy + oy - 2, 6, 5, 0xe6cb8a)
        for ox, oy in [(2,-10),(-11,3),(3,9)]:
            draw_disc(cx + ox, cy + oy, 3, 0xf2c879)
        for ox, oy in [(-4,-2),(5,0),(-1,5)]:
            rect(cx + ox, cy + oy, 3, 2, 0x4ea84f)

    elif fid == "stew":
        draw_disc(cx, cy, 25, 0x6b3a1e)
        draw_disc(cx, cy, 22, 0x824926)
        # Beef cubes, carrots, peas
        for ox, oy in [(-10,-5),(7,-6),(-4,7),(9,5)]:
            rect(cx + ox - 4, cy + oy - 3, 8, 6, 0x4d2312)
        for ox, oy in [(1,-10),(-11,5),(5,1)]:
            draw_disc(cx + ox, cy + oy, 4, 0xf27929)
        for ox, oy in [(-2,-2),(11,-1),(-7,1),(2,10)]:
            draw_disc(cx + ox, cy + oy, 2, 0x58c44d)

    elif fid == "sorbet":
        draw_disc(cx, cy + 3, 23, 0xffd0e0)
        draw_disc(cx - 8, cy + 2, 11, 0xff5a8a)
        draw_disc(cx + 8, cy + 2, 11, 0xff9f38)
        draw_disc(cx, cy - 7, 11, 0x7be058)
        rect(cx - 1, cy - 19, 5, 3, 0x2e8f3e)

    elif fid == "jello":
        # Jiggly red jello dome!
        draw_oval(cx, cy + 12, 22, 7, 0xd41c3c)
        rect(cx - 20, cy - 6, 40, 18, 0xe82549)
        draw_oval(cx, cy - 6, 20, 8, 0xff4567)
        # Translucent glossy highlights
        rect(cx - 14, cy - 4, 5, 14, 0xff7a93)
        draw_oval(cx - 7, cy - 8, 7, 3, 0xffa6b8)
        draw_disc(cx, cy - 10, 5, 0xffffff)

    elif fid == "steak":
        draw_oval(cx, cy, 26, 17, 0x5c2b1a)
        draw_oval(cx - 1, cy - 1, 23, 14, 0x7d3d26)
        # Crosshatch sear grill marks
        for i in range(-14, 16, 7):
            rect(cx + i, cy - 10, 2, 20, 0x3b180d)
        for j in range(-8, 10, 6):
            rect(cx - 16, cy + j, 32, 2, 0x3b180d)
        # Herb butter pat
        draw_disc(cx + 2, cy - 1, 5, 0xffe478)
        rect(cx + 1, cy - 2, 2, 2, 0x3aa347)

    elif fid == "spaghetti":
        draw_disc(cx, cy, 24, 0xf2c94c)
        for r_off in range(-16, 17, 4):
            rect(cx - 18, cy + r_off, 36, 2, 0xffe07a)
        # Marinara & 3 meatballs
        draw_disc(cx, cy, 13, 0xd93526)
        draw_disc(cx - 8, cy - 3, 6, 0x6e311d)
        draw_disc(cx + 8, cy - 2, 6, 0x6e311d)
        draw_disc(cx, cy + 7, 6, 0x6e311d)
        rect(cx - 2, cy - 8, 4, 3, 0x44b54a)

    elif fid == "french_fries":
        # Golden crispy fries pile + ketchup cup
        for fx, fy, fh in [(-18,-12,26),(-12,-18,30),(-6,-14,28),(0,-20,32),(6,-15,28),(12,-17,29),(17,-10,24)]:
            rect(cx + fx, cy + fy, 5, fh, 0xd9961e)
            rect(cx + fx + 1, cy + fy, 3, fh - 1, 0xffd245)
        draw_disc(cx + 14, cy + 12, 8, 0xd92c26)

    elif fid == "salad":
        # Leafy green clusters
        for ox, oy, r, col in [(-12,-6,11,0x3ba344),(10,-7,11,0x4ec456),(-9,9,11,0x2e8a38),(11,8,11,0x5ad462),(0,0,12,0x49bd52)]:
            draw_disc(cx + ox, cy + oy, r, col)
        # Cherry tomatoes, cucumber, croutons
        draw_disc(cx - 10, cy - 4, 4, 0xe8382c)
        draw_disc(cx + 9, cy + 4, 4, 0xe8382c)
        draw_disc(cx + 2, cy - 10, 4, 0xe8382c)
        rect(cx - 4, cy + 4, 6, 5, 0xd9a452)
        rect(cx + 5, cy - 5, 6, 5, 0xd9a452)

    elif fid == "pancakes":
        # Stack of 3 fluffy golden pancakes
        draw_oval(cx, cy + 10, 23, 10, 0xc77d32)
        draw_oval(cx, cy + 8, 22, 9, 0xe6a149)
        draw_oval(cx, cy + 2, 22, 9, 0xc77d32)
        draw_oval(cx, cy, 21, 9, 0xf0b256)
        draw_oval(cx, cy - 6, 20, 9, 0xd48a38)
        draw_oval(cx, cy - 8, 19, 8, 0xf7c36a)
        # Syrup drip + melting butter square
        draw_oval(cx, cy - 7, 10, 5, 0x8f4614)
        rect(cx + 6, cy - 6, 4, 14, 0x8f4614)
        rect(cx - 5, cy - 12, 10, 7, 0xffe454)

    elif fid == "chicken_breast":
        draw_oval(cx - 2, cy, 24, 15, 0xd19452)
        draw_oval(cx - 3, cy - 1, 21, 12, 0xe8b574)
        # Golden grill lines + lemon slice
        for ox in (-12, -4, 4, 12):
            rect(cx + ox, cy - 8, 2, 16, 0x9c612a)
        draw_disc(cx + 14, cy + 10, 7, 0xffe042)
        draw_disc(cx + 14, cy + 10, 5, 0xfff59e)

    elif fid == "sausage":
        # Two plump browned links
        for sy in (-8, 8):
            rect(cx - 18, cy + sy - 5, 36, 11, 0x8c3a22)
            draw_disc(cx - 18, cy + sy, 5, 0x8c3a22)
            draw_disc(cx + 18, cy + sy, 5, 0x8c3a22)
            rect(cx - 16, cy + sy - 3, 32, 4, 0xb85639)
            for gx in (-10, 0, 10):
                rect(cx + gx, cy + sy - 4, 2, 9, 0x521d0e)

    elif fid == "lasagna":
        # Layered square pasta slice!
        rect(cx - 19, cy - 14, 38, 28, 0xd94126)
        rect(cx - 19, cy - 14, 38, 6, 0xffd66b)
        rect(cx - 19, cy - 4, 38, 4, 0xf7e6a8)
        rect(cx - 19, cy + 4, 38, 4, 0xf7e6a8)
        rect(cx - 19, cy + 10, 38, 4, 0xb8301c)
        # Melted golden browned cheese spots on top
        for ox in (-12, -2, 8):
            draw_oval(cx + ox, cy - 11, 5, 2, 0xc77726)
        rect(cx - 2, cy - 15, 5, 3, 0x45b54b)

    elif fid == "meatballs":
        # 5 hearty glazed meatballs
        pts = [(-12,-8),(11,-8),(0,0),(-11,10),(11,9)]
        for ox, oy in pts:
            draw_disc(cx + ox, cy + oy, 9, 0x5e2918)
            draw_disc(cx + ox - 1, cy + oy - 1, 7, 0x7d3922)
            draw_disc(cx + ox - 3, cy + oy - 3, 2, 0xb8402e)

    elif fid == "broccoli":
        # Crisp green stalk + fluffy florets
        rect(cx - 5, cy + 2, 10, 18, 0x6ec253)
        rect(cx - 3, cy + 4, 4, 15, 0x8ed973)
        for ox, oy, r, col in [(-12,-4,10,0x257a34),(12,-4,10,0x257a34),(0,-12,11,0x2d8f3e),(-7,-10,8,0x3ba84c),(8,-9,8,0x3ba84c),(0,-3,9,0x349c45)]:
            draw_disc(cx + ox, cy + oy, r, col)

    elif fid == "bacon":
        # 3 wavy crispy bacon strips
        for sy in (-12, 0, 12):
            for seg in range(-20, 18, 6):
                wy = int(math.sin(seg * 0.25) * 2)
                rect(cx + seg, cy + sy + wy - 3, 7, 7, 0x9e2b25)
                rect(cx + seg, cy + sy + wy - 1, 7, 2, 0xffd9c2)
                rect(cx + seg, cy + sy + wy + 2, 7, 1, 0xc94238)

    elif fid == "pierogies":
        # 3 golden half-moon pan-fried dumplings
        for ox, oy in [(-11, -7), (10, -4), (-2, 10)]:
            draw_oval(cx + ox, cy + oy, 13, 8, 0xe8c374)
            draw_oval(cx + ox, cy + oy - 1, 10, 6, 0xf7db97)
            draw_oval(cx + ox - 2, cy + oy - 2, 6, 3, 0xc98236)
        # Sour cream dollop
        draw_disc(cx + 12, cy + 11, 5, 0xffffff)

    elif fid == "ravioli":
        # 4 crimped pillow pasta squares
        for ox, oy in [(-11, -9), (9, -9), (-11, 9), (9, 9)]:
            rect(cx + ox - 8, cy + oy - 7, 16, 14, 0xdba948)
            rect(cx + ox - 6, cy + oy - 5, 12, 10, 0xf7d279)
            draw_oval(cx + ox, cy + oy, 4, 3, 0xffe49e)
        # Tomato drizzle
        draw_oval(cx, cy, 7, 4, 0xd93829)

    elif fid == "pork_chop":
        draw_oval(cx - 3, cy, 23, 16, 0xb87642)
        draw_oval(cx - 4, cy - 1, 20, 13, 0xd69358)
        # White bone edge on right
        rect(cx + 12, cy - 11, 6, 22, 0xf5ebd6)
        draw_disc(cx + 15, cy - 11, 4, 0xf5ebd6)
        draw_disc(cx + 15, cy + 11, 4, 0xf5ebd6)
        # Sear marks
        for oy in (-6, 0, 6):
            rect(cx - 15, cy + oy, 22, 2, 0x7d461d)

    elif fid == "roasted_potatoes":
        # Crispy golden-brown diced potato wedges with rosemary
        pts = [(-13,-8),(2,-12),(14,-4),(-12,7),(1,4),(13,10),(-2,-2)]
        for ox, oy in pts:
            draw_oval(cx + ox, cy + oy, 8, 6, 0xa86022)
            draw_oval(cx + ox - 1, cy + oy - 1, 6, 4, 0xd98f3a)
            rect(cx + ox - 3, cy + oy - 3, 3, 2, 0xf5c062)
        for ox, oy in [(-7,-2),(7,2),(-1,9),(4,-6)]:
            rect(cx + ox, cy + oy, 4, 2, 0x3b8f3e)


# ============================================================================
# HUD & SCENE DRAWING
# ============================================================================

def draw_diner_bg():
    cls(0x281b20)
    # Classic retro red-and-cream diner checkered side borders
    sq = 12
    for row in range(2, 20):
        y = row * sq
        for col_i in (0, 1, 25, 26):
            x = col_i * sq
            c = 0x8f242c if ((row + col_i) % 2 == 0) else 0x5c181f
            rect(x, y, sq, sq, c)
    # Dark wood diner table surface
    rect(20, 24, 280, 198, 0x3d2824)
    draw_border(20, 24, 280, 198, 0x6b453b)
    # Subtle wood grain stripes
    for gy in range(36, 218, 18):
        rect(22, gy, 276, 1, 0x34211d)


def draw_hud():
    # Top HUD bar
    rect(0, 0, 320, 24, 0x171115)
    rect(0, 24, 320, 1, 0x59393c)

    # Left: Progress count
    cur_n = min(len(FOODS), g.idx + 1) if g.state == "play" else g.correct
    shadow_text("FOOD " + str(cur_n) + "/30", 6, 6, 0xffe074)

    # Strikes (3 crisp X/Heart slots)
    sx0 = 92
    for i in range(MAX_STRIKES):
        bx = sx0 + i * 16
        failed = (i < g.strikes)
        rect(bx, 6, 12, 12, 0x521820 if failed else 0x26332c)
        draw_border(bx, 6, 12, 12, 0xff4c5c if failed else 0x4db876)
        if failed:
            text("X", bx + 3, 6, 0xff5a66)
        else:
            rect(bx + 4, 10, 4, 4, 0x62f29c)

    # Streak multiplier
    m = streak_mult(g.streak)
    m_col = 0xffdf48 if m >= 3 else (0x62f29c if m == 2 else 0xa6b5c8)
    shadow_text("x" + str(m), 152, 6, m_col)

    # Timer
    shadow_text(fmt_time(g.elapsed) + "s", 182, 6, 0x8cd4ff)

    # Score (right-aligned)
    sc = str(g.score)
    shadow_text(sc, 314 - len(sc) * 7, 6, 0xffffff)

    # Bottom 30-food progress tracker strip
    rect(0, 222, 320, 18, 0x171115)
    rect(0, 222, 320, 1, 0x452d30)
    bar_x0 = 10
    for i in range(30):
        bx = bar_x0 + i * 10
        if i < len(g.results):
            c = 0x52eb94 if g.results[i] == 1 else 0xff4c5c
        elif i == g.idx and g.state == "play":
            c = 0xffdf48
        else:
            c = 0x33272c
        rect(bx, 228, 8, 6, c)


def _draw():
    now = t()
    draw_diner_bg()
    draw_hud()

    shx = int((rnd(2.0) - 1.0) * g.shake * 5.0) if g.shake > 0.05 else 0
    shy = int((rnd(2.0) - 1.0) * g.shake * 4.0) if g.shake > 0.05 else 0

    mx = mouse_x()
    my = mouse_y()
    hov_l = (g.state == "play" and my >= 24 and mx < 160)
    hov_r = (g.state == "play" and my >= 24 and mx >= 160)

    # LEFT PANEL: SPOON
    lx = 10 + int(g.lunge_l * 14.0)
    ly = 38
    l_bg = 0x1d405c if (hov_l or g.lunge_l > 0.1) else 0x182d42
    l_bd = 0x5cd3ff if (hov_l or g.lunge_l > 0.1) else 0x385e80
    rect(lx, ly, 76, 174, l_bg)
    draw_border(lx, ly, 76, 174, l_bd)
    rect(lx + 1, ly + 1, 74, 4, 0x48b8f0)
    shadow_text("SPOON", lx + 20, ly + 12, 0x8ce2ff)
    draw_spoon_icon(lx + 38, ly + 92)
    rect(lx + 12, ly + 148, 52, 18, 0x102030)
    draw_border(lx + 12, ly + 148, 52, 18, 0x48b8f0)
    text("< A / L", lx + 14, ly + 151, 0xffffff)

    # RIGHT PANEL: FORK
    rx = 234 - int(g.lunge_r * 14.0)
    ry = 38
    r_bg = 0x5c2b22 if (hov_r or g.lunge_r > 0.1) else 0x42211d
    r_bd = 0xff8c5c if (hov_r or g.lunge_r > 0.1) else 0x82463a
    rect(rx, ry, 76, 174, r_bg)
    draw_border(rx, ry, 76, 174, r_bd)
    rect(rx + 1, ry + 1, 74, 4, 0xff7b48)
    shadow_text("FORK", rx + 24, ry + 12, 0xffb38a)
    draw_fork_icon(rx + 38, ry + 92)
    rect(rx + 12, ry + 148, 52, 18, 0x2e1512)
    draw_border(rx + 12, ry + 148, 52, 18, 0xff7b48)
    text("D / R >", rx + 14, ry + 151, 0xffffff)

    # CENTER PLATE & CURRENT FOOD
    if g.state == "title":
        fid, fname, _ = FOODS[g.demo_idx]
    elif g.idx < len(g.deck):
        fid, fname, _ = g.deck[g.idx]
    else:
        fid, fname, _ = g.deck[-1]

    slide_off = int(g.slide_t * g.slide_t * 28.0)
    pcx = 160 + shx
    pcy = 114 - slide_off + shy

    # Placemat under plate
    rect(96, 40, 128, 170, 0x261a1d)
    draw_border(96, 40, 128, 170, 0x543a3d)

    draw_food_art(fid, pcx, pcy)

    # Bold food name banner
    rect(98, 166, 124, 38, 0x171115)
    draw_border(98, 166, 124, 38, 0xffdf48 if g.state == "play" else 0x593d40)
    # Split long food names cleanly across 2 lines if > 15 chars
    if len(fname) > 15 and " " in fname:
        parts = fname.split(" ")
        line1 = parts[0]
        line2 = " ".join(parts[1:])
        center_text(line1, 171, 0xffffff)
        center_text(line2, 185, 0xffdf48)
    else:
        center_text(fname, 178, 0xffffff)

    # Feedback border flash
    if g.flash_t > 0.0:
        rect(96, 40, 128, 3, g.flash_col)
        rect(96, 207, 128, 3, g.flash_col)
        rect(96, 40, 3, 170, g.flash_col)
        rect(221, 40, 3, 170, g.flash_col)

    # Popups
    for p in g.popups:
        msg, px, py, col, age, life = p
        shadow_text(msg, int(px - len(msg) * 3.5), int(py), col)

    if g.state == "verb":
        ui_verb_flash("SCOOP IT!", "SPOON OR FORK?", g.verb_t / 0.9)
        return

    # Title Overlay
    if g.state == "title":
        rect(0, 0, 320, 240, 0x9e120c0f)
        rect(30, 36, 260, 162, 0xec1b1318)
        rect(30, 36, 260, 3, 0xffdf48)
        rect(30, 196, 260, 2, 0x6b4248)

        center_text("UTENSIL REFLEX CHALLENGE", 46, 0xff8c5c)
        center_text("S P O R K", 66, 0xffdf48)
        center_text("30 FOODS - SPOON OR FORK?", 92, 0xffffff)
        center_text("LEFT / A / CLICK LEFT = SPOON", 112, 0x7dd3fc, small=True)
        center_text("RIGHT / D / CLICK RIGHT = FORK", 124, 0xffa878, small=True)
        center_text("3 STRIKES AND YOU'RE OUT!", 140, 0xff6b7a)
        pulse = (int(now * 3.0) % 2) == 0
        center_text("CLICK OR PRESS SPACE TO PLAY", 162, 0x62f29c if pulse else 0x36b86e)
        if g.best_score > 0:
            center_text("BEST SCORE: " + str(g.best_score), 180, 0xffdf48)
        return

    # End Overlay
    if g.state == "over":
        rect(0, 0, 320, 240, 0xa8100b0e)
        rect(34, 38, 252, 160, 0xee1c1318)
        top_c = 0x52eb94 if g.won else 0xff4c5c
        rect(34, 38, 252, 3, top_c)
        rect(34, 196, 252, 2, 0x6b4248)

        if g.won:
            center_text("CLEAN PLATE CLUB!", 48, 0x62f29c)
        else:
            center_text("3 STRIKES - OUT!", 48, 0xff5a68)

        center_text("CORRECT: " + str(g.correct) + " / 30", 72, 0xffffff)
        center_text("TIME: " + fmt_time(g.elapsed) + "s   BEST STREAK: x" + str(streak_mult(g.best_streak)), 92, 0x8cd4ff)
        if g.won:
            center_text("SPEED BONUS: +" + str(g.speed_bonus), 112, 0x62f29c)
        else:
            center_text("STREAK MAX: " + str(g.best_streak) + " IN A ROW", 112, 0xffb38a)
        center_text("FINAL SCORE: " + str(g.score), 134, 0xffdf48)

        if not challenge_mode():
            pulse = (int(now * 3.0) % 2) == 0
            center_text("CLICK OR SPACE TO PLAY AGAIN", 168, 0x62f29c if pulse else 0x36b86e)
