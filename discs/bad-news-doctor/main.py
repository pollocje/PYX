# BAD NEWS DOCTOR
# Deliver 8 absurd diagnoses as tactlessly as humanly possible!
#   Mouse:   Click a dialogue card
#   Keys:    1 / 2 / 3 (or Up/Down + Space/Enter)
import math

PATIENTS = [
    {
        "name": "CHEDDAR CARL",
        "dx": "Nose will only smell cheese forever.",
        "gag": "cheese",
        "shirt": 0x4a78c2,
        "hair": 0x6b4423,
        "skin": 0xf2c8a2,
        "options": [
            (3, "Good news: you'll never smell a gas leak! Bad news: your house is about to smell like a hot Kraft Single.", "GOUDA LORD..."),
            (2, "You're basically a human charcuterie board now. Sign here.", "UH... THANKS?"),
            (0, "We're seeing permanent olfactory distortion toward dairy aromatics.", "VERY CLEAR, DOC."),
        ],
    },
    {
        "name": "CREAKY KEVIN",
        "dx": "Both knees now click loud enough to trigger car alarms.",
        "gag": "knees",
        "shirt": 0x3b9a68,
        "hair": 0x2c2826,
        "skin": 0xdca97e,
        "options": [
            (3, "Silver lining--you'll never accidentally sneak up on a bear. Or anyone. Ever again.", "MY CAR ALARM!!"),
            (2, "Have you considered a career as a human metronome?", "TICK... TOCK..."),
            (0, "You have severe crepitus - we'll refer you to orthopedics.", "APPRECIATE IT."),
        ],
    },
    {
        "name": "SWEATY SARAH",
        "dx": "Allergic to their own sweat.",
        "gag": "sweat",
        "shirt": 0xc85278,
        "hair": 0x8a3b1e,
        "skin": 0xf7d2b4,
        "options": [
            (3, "I'd tell you not to sweat it, but that would literally put you back in the ER.", "STOP MAKING ME NERVOUS!"),
            (2, "Just stay completely motionless in a walk-in freezer for the rest of your life.", "SO... CHILL OUT?"),
            (0, "This is cholinergic urticaria - we can manage it with antihistamines.", "WHAT A RELIEF."),
        ],
    },
    {
        "name": "DJ HICCUP",
        "dx": "Permanent hiccups synced to 120 BPM.",
        "gag": "hiccup",
        "shirt": 0x8a54c8,
        "hair": 0x1e2030,
        "skin": 0xc28a62,
        "options": [
            (3, "On the bright side, you're a natural fit for early-2000s house music.", "UNTZ--HIC--UNTZ!"),
            (2, "Try holding your breath. Actually, don't, I'm going on lunch.", "WAIT--HIC--WHERE?!"),
            (0, "We'll prescribe a muscle relaxant to break the diaphragmatic spasm.", "THANK--HIC--YOU."),
        ],
    },
    {
        "name": "MAGNETIC MIKE",
        "dx": "Left thumb is now permanently magnetic.",
        "gag": "magnet",
        "shirt": 0xd47a2a,
        "hair": 0x52463c,
        "skin": 0xebbc94,
        "options": [
            (3, "Do NOT scratch your head near an MRI, or I'm going to have to fill out way too much paperwork.", "MY SPOON STUCK!"),
            (2, "At least you'll never lose your keys. Or your cutlery. Or your phone.", "RIP MY LAPTOP..."),
            (0, "We need to image the foreign metallic object in your distal phalanx.", "SOUNDS THOROUGH."),
        ],
    },
    {
        "name": "RHYMING RITA",
        "dx": "Can only speak in rhymes for the next six months.",
        "gag": "rhyme",
        "shirt": 0x2e8ca4,
        "hair": 0xd8a842,
        "skin": 0xf6cfb0,
        "options": [
            (3, "Your brain is cooked, your chart is bleak, pay at the desk, see you next week!", "YOU MONSTER, DOC, I'M IN SHOCK!"),
            (2, "Honestly, it's kind of a vibe. Just don't go to any funerals.", "THAT ADVICE IS NOT NICE!"),
            (0, "This is an unusual transient aphasia - let's monitor it.", "THAT SOUNDS FAIR, THANKS FOR CARE!"),
        ],
    },
    {
        "name": "BIGFOOT BARRY",
        "dx": "Feet have grown two sizes overnight.",
        "gag": "feet",
        "shirt": 0x5c843c,
        "hair": 0x7c5030,
        "skin": 0xe6b48a,
        "options": [
            (3, "Cancel your shoe budget and start pricing out kayaks.", "CAN I EVEN FIT OUT THE DOOR?!"),
            (2, "You're basically halfway to being a clown, so maybe lean into it?", "HONK... I GUESS."),
            (0, "We're testing your growth hormone levels to rule out acromegaly.", "GOOD PLAN, DOC."),
        ],
    },
    {
        "name": "TROLL-TOP TINA",
        "dx": "Hair now grows exclusively straight up like a troll doll.",
        "gag": "troll",
        "shirt": 0xd44864,
        "hair": 0xff46b8,
        "skin": 0xf2c6a6,
        "options": [
            (3, "You just saved $40 a month on gel, and you're legally 4 inches taller on Tinder.", "AT LEAST MY PROFILE WINS?!"),
            (2, "Just wear a very tall hat until society collapses.", "LIKE ABE LINCOLN?"),
            (0, "This is a rare follicular shaft mutation, completely benign.", "OH, PHEW!"),
        ],
    },
]

CARD_X = 6
CARD_W = 308
CARD_H = 33
CARD_YS = [132, 168, 204]


class Obj:
    pass


g = Obj()
g.best_score = 0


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


def wrap_text(s, max_chars):
    words = s.split(" ")
    lines = []
    cur = ""
    for w in words:
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= max_chars:
            cur = cur + " " + w
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def center_x(s, small=False):
    cw = 4 if small else 7
    return int(160 - (len(s) * cw) * 0.5)


def shadow_text(s, x, y, col, small=False):
    text(s, int(x) + 1, int(y) + 1, 0x0b101a, small=small)
    text(s, int(x), int(y), col, small=small)


def center_text(s, y, col, small=False):
    shadow_text(s, center_x(s, small), y, col, small=small)


def draw_box(x, y, w, h, fill, border=None):
    x, y, w, h = int(x), int(y), int(w), int(h)
    if border is not None:
        rect(x, y, w, h, border)
        rect(x + 1, y + 1, w - 2, h - 2, fill)
    else:
        rect(x, y, w, h, fill)


def fill_circle(cx, cy, r, col):
    cx, cy, r = int(cx), int(cy), int(r)
    r2 = r * r
    for dy in range(-r, r + 1):
        dx = int(math.sqrt(max(0, r2 - dy * dy)))
        rect(cx - dx, cy + dy, dx * 2 + 1, 1, col)


def setup_patient(idx):
    g.p_idx = idx
    p = PATIENTS[idx]
    g.cur_options = shuffle_list(p["options"])
    g.phase = "choose"
    g.hover = -1
    g.kb_sel = 0
    g.use_kb = False
    g.chosen_i = -1
    g.chosen_pts = 0
    g.chosen_reply = ""
    g.react_t = 0.0
    g.slide_t = 0.0


def _init():
    stop_sounds()
    g.state = "title"
    g.score = 0
    g.c_best = 0
    g.c_mid = 0
    g.c_bad = 0
    g.shake = 0.0
    g.over_t = 0.0
    g.popups = []
    g.last_mx = mouse_x()
    g.last_my = mouse_y()
    g.title_p = 0
    g.title_t = 0.0
    setup_patient(0)
    music("bgm", 0.35)


def start_game():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "play"
    g.score = 0
    g.c_best = 0
    g.c_mid = 0
    g.c_bad = 0
    g.shake = 0.0
    g.popups = []
    setup_patient(0)
    sfx("tick", 0.7)
    music("bgm", 0.42)


def pick_option(i):
    if g.phase != "choose" or i < 0 or i > 2:
        return
    pts, line, reply = g.cur_options[i]
    g.chosen_i = i
    g.chosen_pts = pts
    g.chosen_reply = reply
    g.score += pts
    g.phase = "react"
    g.react_t = 0.0
    if pts == 3:
        g.c_best += 1
        g.shake = 0.35
        sfx("best", 0.85)
        g.popups.append(["+3 TACTLESS!", 220, 46, 0xffe048, 0.0, 1.35])
    elif pts == 2:
        g.c_mid += 1
        g.shake = 0.14
        sfx("mid", 0.78)
        g.popups.append(["+2 AWKWARD", 220, 48, 0xffaa44, 0.0, 1.25])
    else:
        g.c_bad += 1
        sfx("bad", 0.78)
        g.popups.append(["+0 TOO POLITE!", 220, 48, 0xff6270, 0.0, 1.25])


def advance_patient():
    if g.p_idx + 1 >= len(PATIENTS):
        g.state = "over"
        g.over_t = t()
        if g.score > g.best_score:
            g.best_score = g.score
        music(None)
        sfx("finish", 0.85)
        if challenge_mode():
            challenge_submit(g.score, str(g.score) + "/24 PTS")
    else:
        setup_patient(g.p_idx + 1)
        sfx("tick", 0.45)


def card_under_mouse(mx, my):
    if mx < CARD_X or mx > CARD_X + CARD_W:
        return -1
    for i, cy in enumerate(CARD_YS):
        if cy <= my <= cy + CARD_H:
            return i
    return -1


def _update():
    d = min(dt(), 0.05)
    g.shake = max(0.0, g.shake - d * 1.8)
    g.slide_t = min(1.0, g.slide_t + d * 4.5)

    # Update floating popups
    alive = []
    for p in g.popups:
        p[4] += d
        p[2] -= d * 18.0
        if p[4] < p[5]:
            alive.append(p)
    g.popups = alive

    if g.state == "title":
        g.title_t += d
        if g.title_t > 2.2:
            g.title_t = 0.0
            g.title_p = (g.title_p + 1) % len(PATIENTS)
        if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
            start_game()
        return

    if g.state == "over":
        if not challenge_mode() and t() - g.over_t > 0.55:
            if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
                start_game()
        return

    if g.phase == "react":
        g.react_t += d
        can_skip = g.react_t > 0.30
        if g.react_t >= 1.75 or (can_skip and (mouse_btnp(0) or btnp(4) or keyp("enter") or keyp("space"))):
            advance_patient()
        return

    # Choose phase input
    mx, my = mouse_x(), mouse_y()
    if abs(mx - g.last_mx) > 1.0 or abs(my - g.last_my) > 1.0:
        g.use_kb = False
    g.last_mx, g.last_my = mx, my

    if keyp("1"):
        pick_option(0)
        return
    if keyp("2"):
        pick_option(1)
        return
    if keyp("3"):
        pick_option(2)
        return

    if btnp(2):
        g.use_kb = True
        g.kb_sel = (g.kb_sel - 1) % 3
        sfx("tick", 0.35)
    elif btnp(3):
        g.use_kb = True
        g.kb_sel = (g.kb_sel + 1) % 3
        sfx("tick", 0.35)

    if g.use_kb:
        g.hover = g.kb_sel
        if btnp(4) or keyp("enter") or keyp("space"):
            pick_option(g.kb_sel)
    else:
        prev = g.hover
        g.hover = card_under_mouse(mx, my)
        if g.hover >= 0 and g.hover != prev:
            sfx("tick", 0.25)
        if mouse_btnp(0) and g.hover >= 0:
            pick_option(g.hover)


# ============================================================================
# EXAM ROOM & EXPRESSIVE CHARACTER ART
# ============================================================================

def draw_exam_room(patient, react_mode, pts_got, sx, sy):
    now = t()
    # Clinical wall & wainscot
    rect(0, 20, 320, 88, 0xd8ebe6)
    rect(0, 68, 320, 2, 0xa8cbc2)
    rect(0, 70, 320, 38, 0xc0dcd5)
    rect(0, 98, 320, 10, 0x8ea8a4)

    # Wall eye chart (left-center)
    draw_box(110 + sx, 26 + sy, 32, 36, 0xfafaf2, 0x5c7278)
    text("E", 123 + sx, 29 + sy, 0x1a222c, small=True)
    text("F P", 119 + sx, 37 + sy, 0x26323e, small=True)
    text("T O Z", 115 + sx, 45 + sy, 0x384654, small=True)
    text("BAD MD", 113 + sx, 53 + sy, 0x627280, small=True)

    # Framed "Diploma" on wall
    draw_box(152 + sx, 28 + sy, 36, 26, 0xfff4d4, 0x7c502c)
    rect(157 + sx, 33 + sy, 26, 2, 0x4a3828)
    rect(160 + sx, 38 + sy, 20, 2, 0x82684c)
    rect(158 + sx, 43 + sy, 14, 2, 0x82684c)
    fill_circle(180 + sx, 46 + sy, 3, 0xd43844)

    # Doctor (left side)
    dx = 52 + sx
    dy = 50 + sy
    talk_bob = int(math.sin(now * 22.0) * 1.5) if react_mode else int(math.sin(now * 3.0) * 1.0)
    # Lab coat & tie
    rect(dx - 16, dy + 22, 32, 34, 0xf6f8fc)
    rect(dx - 16, dy + 22, 1, 34, 0x9ab0c0)
    rect(dx + 15, dy + 22, 1, 34, 0x9ab0c0)
    rect(dx - 5, dy + 22, 10, 18, 0x385888)
    rect(dx - 2, dy + 24, 4, 15, 0xd83a48)
    # Stethoscope
    rect(dx - 9, dy + 23, 2, 12, 0x2c3644)
    rect(dx + 7, dy + 23, 2, 12, 0x2c3644)
    fill_circle(dx + 8, dy + 37, 3, 0x8fa4b8)
    # Head
    fill_circle(dx, dy + 9 + talk_bob, 13, 0xf4c69e)
    # Hair + Head Mirror band
    rect(dx - 12, dy - 4 + talk_bob, 24, 5, 0x5c4636)
    rect(dx - 13, dy + 1 + talk_bob, 26, 2, 0x222c38)
    fill_circle(dx - 5, dy + 1 + talk_bob, 4, 0xdceeff)
    fill_circle(dx - 5, dy + 1 + talk_bob, 2, 0x7cb8e8)
    # Glasses & eyes
    rect(dx - 9, dy + 7 + talk_bob, 7, 5, 0x202a36)
    rect(dx + 2, dy + 7 + talk_bob, 7, 5, 0x202a36)
    rect(dx - 8, dy + 8 + talk_bob, 5, 3, 0xffffff)
    rect(dx + 3, dy + 8 + talk_bob, 5, 3, 0xffffff)
    rect(dx - 5, dy + 9 + talk_bob, 2, 2, 0x101824)
    rect(dx + 5, dy + 9 + talk_bob, 2, 2, 0x101824)
    # Expression
    if react_mode and pts_got == 3:
        # Huge smug grin!
        rect(dx - 5, dy + 15 + talk_bob, 10, 3, 0xffffff)
        rect(dx - 6, dy + 14 + talk_bob, 12, 1, 0x5c2c24)
        # Thumbs up!
        rect(dx + 17, dy + 26, 8, 6, 0xf4c69e)
        rect(dx + 19, dy + 20, 3, 6, 0xf4c69e)
    elif react_mode and pts_got == 0:
        # Bored flat mouth + yawn
        rect(dx - 3, dy + 15 + talk_bob, 6, 4, 0x5c2c24)
    else:
        rect(dx - 4, dy + 15 + talk_bob, 8, 2, 0x7a3a2e)
    # Clipboard in hand
    draw_box(dx + 12, dy + 32, 14, 18, 0x9c6838, 0x5a3818)
    rect(dx + 14, dy + 35, 10, 13, 0xfafaf2)
    rect(dx + 16, dy + 38, 6, 1, 0x385888)
    rect(dx + 16, dy + 41, 7, 1, 0x385888)
    rect(dx + 16, dy + 44, 5, 1, 0x385888)

    # Exam Table (right side)
    tx = 200 + sx
    ty = 78 + sy
    rect(tx, ty, 82, 6, 0xf8fafc)       # crinkle paper
    rect(tx + 2, ty + 6, 78, 8, 0x346a82)  # blue vinyl pad
    rect(tx + 10, ty + 14, 6, 16, 0x627888)
    rect(tx + 66, ty + 14, 6, 16, 0x627888)

    # Patient sitting on exam table
    px = 238 + sx
    py = 46 + sy
    gag = patient["gag"]
    slide_off = int((1.0 - g.slide_t) * 60)
    px += slide_off

    # Hiccup bounce at exact 120 BPM (2 Hz)!
    hic_jump = 0
    if gag == "hiccup":
        phase = (now * 2.0) % 1.0
        if phase < 0.16:
            hic_jump = -5
    # Reaction shock hop
    shock_y = 0
    if react_mode and pts_got == 3 and g.react_t < 0.45:
        shock_y = -int(math.sin(g.react_t * 14.0) * 5)

    py_eff = py + hic_jump + shock_y

    # Legs / knees
    if gag == "feet":
        rect(px - 10, py + 34, 7, 16, 0x34465c)
        rect(px + 3, py + 34, 7, 16, 0x34465c)
        # Comically giant clown/kayak feet!
        draw_box(px - 30, py + 47, 27, 9, 0xd44038, 0x5c1814)
        draw_box(px + 3, py + 47, 27, 9, 0xd44038, 0x5c1814)
        rect(px - 26, py + 49, 8, 2, 0xffffff)
        rect(px + 18, py + 49, 8, 2, 0xffffff)
    else:
        kx_off = int(math.sin(now * 28.0) * 2) if gag == "knees" else 0
        rect(px - 9 + kx_off, py + 34, 7, 18, 0x34465c)
        rect(px + 2 - kx_off, py + 34, 7, 18, 0x34465c)
        rect(px - 11, py + 50, 9, 4, 0x262a34)
        rect(px + 2, py + 50, 9, 4, 0x262a34)
        if gag == "knees":
            if int(now * 4.0) % 2 == 0:
                text("CLICK!", px - 38, py + 36, 0xe84038, small=True)
                rect(px - 15, py + 38, 4, 2, 0xffd028)
                rect(px + 11, py + 38, 4, 2, 0xffd028)

    # Torso
    rect(px - 13, py_eff + 18, 26, 20, patient["shirt"])
    rect(px - 13, py_eff + 18, 26, 3, 0xffffff)  # gown collar

    # Head
    fill_circle(px, py_eff + 6, 12, patient["skin"])

    # Hair (special giant vertical tower for troll doll!)
    if gag == "troll":
        sway = int(math.sin(now * 4.5) * 2)
        rect(px - 11, py_eff - 10, 22, 10, patient["hair"])
        rect(px - 9 + sway // 2, py_eff - 20, 18, 12, 0xff5ec4)
        rect(px - 6 + sway, py_eff - 28, 12, 10, 0xff80d4)
        rect(px - 3 + sway, py_eff - 32, 6, 5, 0xffa8e2)
    else:
        rect(px - 11, py_eff - 6, 22, 6, patient["hair"])
        rect(px - 12, py_eff - 3, 4, 7, patient["hair"])
        rect(px + 8, py_eff - 3, 4, 7, patient["hair"])

    # Eyes & reaction faces
    if react_mode and pts_got == 3:
        # Huge wide shocked eyes + jaw drop!
        fill_circle(px - 5, py_eff + 4, 3, 0xffffff)
        fill_circle(px + 5, py_eff + 4, 3, 0xffffff)
        rect(px - 5, py_eff + 4, 2, 2, 0x10141c)
        rect(px + 5, py_eff + 4, 2, 2, 0x10141c)
        rect(px - 4, py_eff + 10, 8, 6, 0x4a1618)
        rect(px - 3, py_eff + 10, 6, 2, 0xffffff)
    elif react_mode and pts_got == 2:
        # Side-eye awkward face + sweat drop
        rect(px - 7, py_eff + 4, 5, 3, 0xffffff)
        rect(px + 2, py_eff + 4, 5, 3, 0xffffff)
        rect(px - 7, py_eff + 5, 2, 2, 0x10141c)
        rect(px + 2, py_eff + 5, 2, 2, 0x10141c)
        rect(px - 4, py_eff + 11, 8, 2, 0x623428)
        rect(px + 13, py_eff - 2, 3, 5, 0x58c4ff)
    elif react_mode and pts_got == 0:
        # Calm polite smile
        rect(px - 6, py_eff + 4, 3, 2, 0x10141c)
        rect(px + 3, py_eff + 4, 3, 2, 0x10141c)
        rect(px - 4, py_eff + 11, 8, 2, 0x623428)
    else:
        # Worried patient waiting for news
        rect(px - 6, py_eff + 4, 3, 3, 0x10141c)
        rect(px + 3, py_eff + 4, 3, 3, 0x10141c)
        rect(px - 4, py_eff + 11, 8, 2, 0x6c382c)

    # Extra Diagnosis Visual Gags
    if gag == "cheese":
        # Big sniffing nose + wavy golden cheese stink clouds
        fill_circle(px - 11, py_eff + 8, 4, 0xe8a47c)
        for k in range(3):
            wy = py_eff + 4 - k * 6 + int(math.sin(now * 5.0 + k) * 2)
            wx = px - 22 - k * 5
            rect(wx, wy, 6, 2, 0xf4c420)
            rect(wx + 2, wy - 2, 4, 2, 0xffe45c)
    elif gag == "sweat":
        # Red hives + flying sweat droplets
        rect(px - 7, py_eff + 9, 2, 2, 0xe83848)
        rect(px + 6, py_eff + 8, 2, 2, 0xe83848)
        drop_y = int((now * 28.0) % 16)
        rect(px - 15, py_eff - 2 + drop_y, 3, 4, 0x54c8ff)
        rect(px + 14, py_eff + 2 + (drop_y // 2), 3, 4, 0x54c8ff)
    elif gag == "hiccup":
        if hic_jump < 0:
            draw_box(px - 34, py_eff - 10, 22, 10, 0xffffff, 0x263448)
            text("HIC!", px - 31, py_eff - 8, 0xd83252, small=True)
    elif gag == "magnet":
        # Extended glowing thumb attracting a floating spoon & paperclip
        rect(px - 22, py_eff + 22, 10, 4, patient["skin"])
        rect(px - 22, py_eff + 18, 4, 5, 0xff4858)
        pull = int(math.sin(now * 7.0) * 2)
        rect(px - 34 + pull, py_eff + 15, 9, 2, 0x9aa8b8)
        fill_circle(px - 36 + pull, py_eff + 16, 2, 0xb8c6d4)
        rect(px - 28, py_eff + 9 + pull, 4, 5, 0x6282a8)
    elif gag == "rhyme":
        ny = int(math.sin(now * 4.0) * 3)
        text("LA!", px - 30, py_eff - 6 + ny, 0x286898, small=True)
        text("HA!", px + 14, py_eff - 10 - ny, 0x8a38a8, small=True)

    # Patient Reaction Speech Bubble
    if react_mode and g.chosen_reply:
        rtxt = g.chosen_reply
        bw = min(150, len(rtxt) * 4 + 10)
        bx = max(112, min(314 - bw, px - bw // 2))
        by = 23
        draw_box(bx, by, bw, 13, 0xffffff, 0x1e2a3c)
        text(rtxt, bx + 5, by + 4, 0x182232, small=True)


def verdict_label(score):
    if score >= 24:
        return ("MALPRACTICE LEGEND!", 0xffe048)
    if score >= 19:
        return ("CERTIFIED MENACE MD", 0x62f29c)
    if score >= 13:
        return ("QUESTIONABLE BEDSIDE", 0x58c8ff)
    if score >= 7:
        return ("MILDLY UNHELPFUL", 0xffaa48)
    return ("TOO ETHICAL! FIRED!", 0xff5a68)


def _draw():
    cls(0x141d2c)
    now = t()
    sx = int((rnd(2.0) - 1.0) * g.shake * 5.0) if g.shake > 0.01 else 0
    sy = int((rnd(2.0) - 1.0) * g.shake * 4.0) if g.shake > 0.01 else 0

    if g.state == "title":
        draw_exam_room(PATIENTS[g.title_p], False, 0, 0, 0)
        rect(0, 0, 320, 20, 0x162234)
        rect(0, 19, 320, 2, 0x42d4a8)
        center_text("CLINIC OF POOR TASTE", 4, 0x42d4a8)

        # Lower panel over clean dark backdrop
        rect(0, 108, 320, 132, 0x141d2c)
        draw_box(16, 114, 288, 118, 0x1b283c, 0x42d4a8)
        center_text("BAD NEWS DOCTOR", 122, 0xffe048)
        center_text("8 ABSURD PATIENTS - ZERO BEDSIDE MANNER", 142, 0xc8daf0, small=True)
        center_text("PICK THE MOST TACTLESS DELIVERY TO SCORE MAX POINTS!", 154, 0xffffff, small=True)
        center_text("3 PTS: WORST  -  2 PTS: AWKWARD  -  0 PTS: POLITE", 168, 0x62f29c, small=True)
        center_text("CONTROLS: CLICK OR PRESS KEYS 1 - 3", 184, 0x98b4d2, small=True)
        pulse = (int(now * 3.0) % 2) == 0
        center_text("CLICK OR PRESS SPACE TO START", 202, 0xffe048 if pulse else 0x56e896)
        if g.best_score > 0:
            center_text("BEST SCORE: " + str(g.best_score) + " / 24", 220, 0xffaa48, small=True)
        return

    p = PATIENTS[g.p_idx]

    # Top HUD Bar
    rect(0, 0, 320, 20, 0x162234)
    rect(0, 19, 320, 1, 0x42d4a8)
    shadow_text("PATIENT " + str(g.p_idx + 1) + "/8", 6, 4, 0x42d4a8)

    # Progress pips in center
    for k in range(8):
        px_dot = 122 + k * 10
        col_dot = 0xffe048 if k == g.p_idx else (0x52e092 if k < g.p_idx else 0x30425a)
        rect(px_dot, 7, 6, 6, col_dot)

    sc_txt = "PTS:" + str(g.score) + "/24"
    shadow_text(sc_txt, 314 - len(sc_txt) * 7, 4, 0xffe048)

    # Exam Room Visuals
    draw_exam_room(p, g.phase == "react", g.chosen_pts, sx, sy)

    # Diagnosis Clipboard Banner (y=108..129)
    draw_box(6, 108, 308, 21, 0xfff4d4, 0x7c542c)
    # Tiny red medical cross
    rect(12, 113, 3, 11, 0xd8323e)
    rect(8, 117, 11, 3, 0xd8323e)
    text(p["name"] + " - DIAGNOSIS:", 24, 111, 0x8a3028, small=True)
    dx_lines = wrap_text(p["dx"], 70)
    text(dx_lines[0], 24, 119, 0x182230, small=True)

    # 3 Response Cards (y=132..237)
    for i in range(3):
        pts, line, _ = g.cur_options[i]
        cy = CARD_YS[i]
        is_hov = (g.phase == "choose" and g.hover == i)
        is_picked = (g.phase == "react" and g.chosen_i == i)

        if is_picked:
            if pts == 3:
                bg, bd, badge_bg = 0x1d3f2e, 0xffe048, 0xffe048
            elif pts == 2:
                bg, bd, badge_bg = 0x3b2e1a, 0xffaa44, 0xffaa44
            else:
                bg, bd, badge_bg = 0x3a1d24, 0xff5a68, 0xff5a68
        elif g.phase == "react":
            bg, bd, badge_bg = 0x151e2c, 0x263448, 0x2a3a50
        elif is_hov:
            bg, bd, badge_bg = 0x243b56, 0xffe048, 0xffe048
        else:
            bg, bd, badge_bg = 0x1c2a3e, 0x3a5474, 0x42d4a8

        draw_box(CARD_X, cy, CARD_W, CARD_H, bg, bd)
        rect(CARD_X + 2, cy + 2, 18, CARD_H - 4, badge_bg)
        num_col = 0x101824
        text(str(i + 1), CARD_X + 8, cy + 10, num_col)

        lines = wrap_text(line, 68)
        n_l = len(lines)
        start_y = cy + (13 if n_l == 1 else (7 if n_l == 2 else 4))
        t_col = 0xffffff if (is_hov or is_picked) else (0x7288a0 if g.phase == "react" else 0xd8e8f8)
        for li, lstr in enumerate(lines[:3]):
            text(lstr, CARD_X + 25, start_y + li * 9, t_col, small=True)

    # Reaction verdict stamp overlay
    if g.phase == "react":
        if g.chosen_pts == 3:
            msg = "TERRIBLE DELIVERY!  +3 PTS"
            scol = 0xffe048
            sbg = 0xdd143424
        elif g.chosen_pts == 2:
            msg = "AWKWARD DELIVERY!  +2 PTS"
            scol = 0xffaa44
            sbg = 0xdd342612
        else:
            msg = "TOO PROFESSIONAL!  +0 PTS"
            scol = 0xff6270
            sbg = 0xdd34141c
        draw_box(42, 84, 236, 22, sbg, scol)
        center_text(msg, 89, scol)

    # Floating popups
    for pop in g.popups:
        msg, px, py, col, age, life = pop
        shadow_text(msg, int(px - len(msg) * 3.5), int(py), col)

    # Game Over Summary
    if g.state == "over":
        rect(0, 0, 320, 240, 0xcc0a101c)
        draw_box(26, 26, 268, 188, 0x162234, 0x42d4a8)
        center_text("SHIFT COMPLETE!", 36, 0x42d4a8)
        title_str, title_col = verdict_label(g.score)
        center_text(title_str, 58, title_col)
        center_text("TERRIBLE DELIVERY SCORE: " + str(g.score) + " / 24", 84, 0xffffff)

        draw_box(50, 108, 220, 56, 0x1e2e44, 0x36506e)
        center_text("3-PT ZINGERS (WORST):   " + str(g.c_best), 116, 0xffe048, small=True)
        center_text("2-PT AWKWARDS:          " + str(g.c_mid), 130, 0xffaa44, small=True)
        center_text("0-PT PROFESSIONALS:     " + str(g.c_bad), 144, 0xff6270, small=True)

        if g.best_score > 0:
            center_text("BEST SCORE: " + str(g.best_score) + " / 24", 172, 0x98b4d2, small=True)
        if not challenge_mode():
            pulse = (int(now * 3.0) % 2) == 0
            center_text("CLICK OR SPACE TO PLAY AGAIN", 190, 0x62f29c if pulse else 0x38b870)
