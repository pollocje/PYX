# KEEP SANTA OUT
# Fortify your chimney in 20s before Santa drops in! Fewer tools = higher score!
#   Mouse:   Drag & drop tools into the chimney (Right-Click a trap to refund)
#   Keys:    1-7 pick tool, Space / Enter sends Santa early
import math

SETUP_TIME = 20.0
SANTA_SCHEDULE = 14.0

# Chimney interior coordinates (320x240 side-view cutaway)
CHIM_L = 116
CHIM_R = 204
CHIM_TOP = 44
CHIM_BOT = 188
CHIM_CX = 160

# Two narrow brick pinch zones inside the chimney (y0, y1, squeeze_px)
PINCHES = [
    (84, 102, 16),
    (138, 156, 16),
]

TOOLS = [
    {
        "id": "crisco",
        "name": "CRISCO",
        "full": "Crisco Bucket",
        "cost": 1,
        "col": 0xffe066,
        "tip": "Coats wall: Santa slides fast & super-bounces off traps!",
        "w": 64,
        "h": 22,
    },
    {
        "id": "trampoline",
        "name": "TRAMPOLINE",
        "full": "Trampoline",
        "cost": 2,
        "col": 0x4ca8ff,
        "tip": "Bounces Santa upward once before breaking! Combo w/ Crisco!",
        "w": 54,
        "h": 14,
    },
    {
        "id": "fan",
        "name": "CEIL FAN",
        "full": "Ceiling Fan",
        "cost": 2,
        "col": 0x86e0c8,
        "tip": "Slows descent and blasts Santa sideways into chimney walls.",
        "w": 56,
        "h": 16,
    },
    {
        "id": "cookies",
        "name": "COOKIES",
        "full": "Decoy Cookies",
        "cost": 1,
        "col": 0xd89854,
        "tip": "Distracts & stalls Santa for 4.0s while he munches!",
        "w": 32,
        "h": 12,
    },
    {
        "id": "flamingo",
        "name": "FLAMINGO",
        "full": "Pool Flamingo",
        "cost": 1,
        "col": 0xff6cb4,
        "tip": "Wedges tight in NARROW spots (5.5s wiggle vs 2.5s open)!",
        "w": 36,
        "h": 18,
    },
    {
        "id": "blower",
        "name": "LEAF BLWR",
        "full": "Leaf Blower",
        "cost": 3,
        "col": 0xff7844,
        "tip": "Strong continuous updraft lifts Santa upward while powered!",
        "w": 34,
        "h": 18,
    },
    {
        "id": "cinder",
        "name": "CINDERBLK",
        "full": "Cinderblock Shelf",
        "cost": 2,
        "col": 0x9aa6b4,
        "tip": "Hard brick stopper: Santa must smash through it (takes 3s).",
        "w": 68,
        "h": 14,
    },
]

TB_X = 4
TB_W = 90
TB_Y0 = 22
TB_H = 26
TB_GAP = 2

BTN_READY = (232, 128, 82, 24)
BTN_CLEAR = (232, 158, 82, 20)


class Obj:
    pass


g = Obj()
g.best_score = 0
g.best_cost = 99


def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def fmt1(sec):
    s = max(0.0, sec)
    tenths = int(round(s * 10.0))
    return str(tenths // 10) + "." + str(tenths % 10)


def center_x(s, small=False):
    cw = 4 if small else 7
    return int(160 - (len(s) * cw) * 0.5)


def shadow_text(s, x, y, col, small=False):
    text(s, int(x) + 1, int(y) + 1, 0x090d14, small=small)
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


def shaft_bounds_at(y):
    l = CHIM_L
    r = CHIM_R
    for py0, py1, sq in PINCHES:
        if py0 <= y <= py1:
            l += sq
            r -= sq
    return (l, r)


def is_in_pinch(y):
    for py0, py1, _ in PINCHES:
        if py0 - 4 <= y <= py1 + 4:
            return True
    return False


def make_trap(tool_idx, x, y):
    info = TOOLS[tool_idx]
    tr = Obj()
    tr.tool_idx = tool_idx
    tr.kind = info["id"]
    tr.cost = info["cost"]
    l, r = shaft_bounds_at(y)
    # Center wide traps nicely in the chimney shaft
    if tr.kind in ("crisco", "trampoline", "fan", "cinder"):
        tr.x = CHIM_CX
    elif tr.kind == "flamingo" and is_in_pinch(y):
        tr.x = CHIM_CX
    else:
        tr.x = clamp(x, l + 16, r - 16)
    tr.y = clamp(y, CHIM_TOP + 12, CHIM_BOT - 12)
    tr.w = min(info["w"], (r - l) - 2)
    tr.h = info["h"]
    tr.used = False
    tr.broken = False
    tr.hp = 3.0 if tr.kind == "cinder" else (4.0 if tr.kind == "cookies" else 5.2)
    tr.max_hp = tr.hp
    tr.in_pinch = is_in_pinch(tr.y)
    if tr.kind == "flamingo":
        tr.hp = 5.5 if tr.in_pinch else 2.5
        tr.max_hp = tr.hp
    tr.cd = 0.0
    return tr


def total_cost():
    c = 0
    for tr in g.traps:
        c += tr.cost
    return c


def projected_win_score(cost, ejected=False):
    base = 2000 - cost * 160 + (250 if ejected else 0)
    return max(200, base)


def add_log(msg, col=0xffffff):
    g.logs.insert(0, (msg, col))
    if len(g.logs) > 4:
        g.logs.pop()


def spawn_fx(x, y, col, count=6, vy_bias=-20.0):
    for _ in range(count):
        vx = (rnd(2.0) - 1.0) * 55.0
        vy = vy_bias + (rnd(2.0) - 1.0) * 35.0
        g.particles.append([float(x), float(y), vx, vy, col, 0.0, 0.35 + rnd(0.35)])


def _init():
    stop_sounds()
    g.state = "title"
    g.traps = []
    g.setup_left = SETUP_TIME
    g.santa_left = SANTA_SCHEDULE
    g.drag_tool = -1
    g.dragging = False
    g.hover_tool = -1
    g.particles = []
    g.snow = [[rnd(320.0), rnd(50.0), 8.0 + rnd(16.0)] for _ in range(28)]
    g.logs = []
    g.shake = 0.0
    g.score = 0
    g.total_cost = 0
    g.won = False
    g.ejected = False
    g.over_t = 0.0
    g.santa = make_santa()
    music("bgm", 0.32)


def make_santa():
    s = Obj()
    s.x = float(CHIM_CX)
    s.y = 26.0
    s.vx = 0.0
    s.vy = 24.0
    s.entered = False
    s.greased = 0.0
    s.state = "DESCENDING"
    s.stall_trap = None
    s.fan_sfx_cd = 0.0
    s.crunch_cd = 0.0
    s.spin = 0.0
    return s


def start_setup():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "setup"
    g.traps = []
    g.setup_left = SETUP_TIME
    g.santa_left = SANTA_SCHEDULE
    g.drag_tool = -1
    g.dragging = False
    g.particles = []
    g.logs = [("PLACE TRAPS IN 20s!", 0xffe048)]
    g.shake = 0.0
    g.score = 0
    g.total_cost = 0
    g.won = False
    g.ejected = False
    g.santa = make_santa()
    sfx("place", 0.65)
    music("bgm", 0.38)


def launch_santa():
    g.state = "action"
    g.drag_tool = -1
    g.dragging = False
    g.total_cost = total_cost()
    g.santa = make_santa()
    g.santa_left = SANTA_SCHEDULE
    g.logs = []
    add_log("HO HO HO! INCOMING!", 0xff6270)
    sfx("lose", 0.45)


def finish_run(won, ejected=False):
    g.state = "over"
    g.won = won
    g.ejected = ejected
    g.over_t = t()
    g.total_cost = total_cost()
    if won:
        g.score = projected_win_score(g.total_cost, ejected)
        if g.score > g.best_score:
            g.best_score = g.score
        if g.total_cost < g.best_cost:
            g.best_cost = g.total_cost
        sfx("win", 0.88)
    else:
        g.score = 0
        sfx("lose", 0.88)
    music(None)
    if challenge_mode():
        detail = (("EJECT COST " if ejected else "WIN COST ") + str(g.total_cost)) if won else "BREACHED"
        challenge_submit(g.score, detail)


def tool_under_mouse(mx, my):
    if mx < TB_X or mx > TB_X + TB_W:
        return -1
    for i in range(len(TOOLS)):
        ty = TB_Y0 + i * (TB_H + TB_GAP)
        if ty <= my <= ty + TB_H:
            return i
    return -1


def in_rect(mx, my, r):
    return r[0] <= mx <= r[0] + r[2] and r[1] <= my <= r[1] + r[3]


def in_chimney(mx, my):
    return CHIM_L <= mx <= CHIM_R and CHIM_TOP <= my <= CHIM_BOT


def trap_under_mouse(mx, my):
    for i in range(len(g.traps) - 1, -1, -1):
        tr = g.traps[i]
        if abs(mx - tr.x) <= tr.w * 0.5 + 4 and abs(my - tr.y) <= tr.h * 0.5 + 4:
            return i
    return -1


def place_trap_at(tool_idx, mx, my):
    if len(g.traps) >= 12:
        add_log("CHIMNEY FULL (MAX 12)!", 0xff6270)
        return
    tr = make_trap(tool_idx, mx, my)
    # Prevent stacking directly on top of an identical spot
    for oth in g.traps:
        if abs(oth.y - tr.y) < 10 and abs(oth.x - tr.x) < 18:
            tr.y = clamp(tr.y + 12, CHIM_TOP + 12, CHIM_BOT - 12)
    g.traps.append(tr)
    sfx("place", 0.75)
    spawn_fx(tr.x, tr.y, TOOLS[tool_idx]["col"], 6, -15.0)
    if tr.kind == "flamingo" and tr.in_pinch:
        add_log("FLAMINGO WEDGED! 2X!", 0xff80c8)
    else:
        add_log("PLACED " + TOOLS[tool_idx]["name"], TOOLS[tool_idx]["col"])


def update_santa(d):
    s = g.santa
    s.fan_sfx_cd = max(0.0, s.fan_sfx_cd - d)
    s.crunch_cd = max(0.0, s.crunch_cd - d)
    s.greased = max(0.0, s.greased - d)
    s.spin = max(0.0, s.spin - d * 3.0)

    for tr in g.traps:
        if tr.cd > 0.0:
            tr.cd = max(0.0, tr.cd - d)

    # Countdown Santa's Christmas Eve schedule!
    g.santa_left -= d
    if g.santa_left <= 0.0:
        g.santa_left = 0.0
        add_log("SANTA RAN OUT OF TIME!", 0x62f29c)
        finish_run(True, False)
        return

    # If currently stalled by cookies / flamingo / cinderblock
    if s.stall_trap is not None:
        tr = s.stall_trap
        tr.hp -= d
        if tr.kind == "cookies":
            s.state = "EATING COOKIES!"
            if s.crunch_cd <= 0.0:
                sfx("crunch", 0.45)
                spawn_fx(s.x, s.y + 4, 0xd89854, 4, -10.0)
                s.crunch_cd = 0.45
        elif tr.kind == "flamingo":
            s.state = "WIGGLING PAST!"
            s.x = CHIM_CX + math.sin(t() * 24.0) * 4.0
            if s.crunch_cd <= 0.0:
                sfx("squeak", 0.50)
                spawn_fx(tr.x, tr.y, 0xff80c8, 3, -8.0)
                s.crunch_cd = 0.55
        elif tr.kind == "cinder":
            s.state = "SMASHING BRICKS!"
            if s.crunch_cd <= 0.0:
                g.shake = 0.20
                sfx("crunch", 0.65)
                spawn_fx(tr.x, tr.y, 0x9aa6b4, 6, -24.0)
                s.crunch_cd = 0.42

        if tr.hp <= 0.0:
            tr.broken = True
            s.stall_trap = None
            s.vy = 26.0
            if tr.kind == "cookies":
                add_log("ATE ALL COOKIES!", 0xffaa48)
            elif tr.kind == "flamingo":
                add_log("POPPED FLAMINGO!", 0xff80c8)
            elif tr.kind == "cinder":
                add_log("SMASHED CINDERBLOCK!", 0xff7882)
            spawn_fx(tr.x, tr.y, TOOLS[tr.tool_idx]["col"], 10, -25.0)
        return

    # Base gravity / chimney descent speed
    target_vy = 78.0 if s.greased > 0.0 else 38.0
    if s.vy < target_vy:
        s.vy += (110.0 if s.greased > 0.0 else 56.0) * d
        if s.vy > target_vy:
            s.vy = target_vy
    elif s.vy > target_vy:
        s.vy = max(target_vy, s.vy - 40.0 * d)

    # Check continuous area traps (Crisco, Ceiling Fan, Leaf Blower)
    in_updraft = False
    in_fan = False
    for tr in g.traps:
        if tr.broken:
            continue
        dx = abs(s.x - tr.x)
        dy = s.y - tr.y
        if tr.kind == "crisco" and abs(dy) < 16:
            if s.greased <= 0.2:
                add_log("CRISCO SLIP! WHEEE!", 0xffe066)
                sfx("squeak", 0.60)
                spawn_fx(s.x, s.y, 0xffe066, 6, 10.0)
            s.greased = 2.6
            s.vy = max(s.vy, 94.0)
            s.spin = 1.4
            s.state = "SLIPPING ON CRISCO!"
        elif tr.kind == "fan" and abs(dy) < 26:
            in_fan = True
            # Slows descent & blasts sideways into chimney walls!
            s.vy = min(s.vy, 11.0)
            push_dir = 1.0 if (int(t() * 3.0) % 2 == 0) else -1.0
            s.vx += push_dir * 260.0 * d
            s.state = "BLOWN BY FAN!"
            if s.fan_sfx_cd <= 0.0:
                sfx("fan", 0.35)
                spawn_fx(tr.x, tr.y, 0xc8f4ff, 3, -30.0)
                s.fan_sfx_cd = 0.38
        elif tr.kind == "blower" and tr.hp > 0.0 and -76 <= dy <= 10 and dx < 32:
            in_updraft = True
            tr.hp -= d
            # Strong updraft lifts Santa continuously while powered!
            s.vy -= 210.0 * d
            if s.vy < -76.0:
                s.vy = -76.0
            s.state = "LEAF BLOWER LIFT!"
            if s.fan_sfx_cd <= 0.0:
                sfx("fan", 0.55)
                spawn_fx(tr.x, tr.y - 6, 0xa8f0ff, 5, -70.0)
                s.fan_sfx_cd = 0.26
            if tr.hp <= 0.0:
                tr.broken = True
                add_log("BLOWER OUT OF GAS!", 0xffaa48)

    if not in_updraft and not in_fan and s.greased <= 0.0:
        s.state = "BOUNCING UP!" if s.vy < -5.0 else "DESCENDING..."

    # Integrate movement
    s.x += s.vx * d
    s.y += s.vy * d
    s.vx *= max(0.0, 1.0 - d * 3.5)

    # Bounce off chimney walls (including narrow pinch ledges!)
    l, r = shaft_bounds_at(s.y)
    if s.x < l + 10:
        s.x = l + 10
        if abs(s.vx) > 25.0:
            g.shake = 0.14
            spawn_fx(l + 2, s.y, 0xd87a58, 3, -10.0)
        s.vx = abs(s.vx) * 0.6
    elif s.x > r - 10:
        s.x = r - 10
        if abs(s.vx) > 25.0:
            g.shake = 0.14
            spawn_fx(r - 2, s.y, 0xd87a58, 3, -10.0)
        s.vx = -abs(s.vx) * 0.6

    if s.y > CHIM_TOP + 12:
        s.entered = True

    # Ejected straight back out the top of the chimney! Instant hilarious WIN!
    if s.entered and s.y <= CHIM_TOP - 16 and s.vy < -15.0:
        add_log("EJECTED OUT THE ROOF!!", 0xffe048)
        g.shake = 0.50
        spawn_fx(CHIM_CX, CHIM_TOP, 0xffe048, 14, -50.0)
        finish_run(True, True)
        return

    # Check collision with physical stop/bounce traps (only when moving downward!)
    if s.vy > 0.0:
        for tr in g.traps:
            if tr.broken or tr.cd > 0.0:
                continue
            if abs(s.y - tr.y) <= (tr.h * 0.5 + 8) and abs(s.x - tr.x) <= (tr.w * 0.5 + 10):
                if tr.kind == "trampoline":
                    # Super bounce if greased with Crisco!
                    power = -155.0 if s.greased > 0.0 else -102.0
                    s.vy = power
                    s.y = tr.y - 10
                    tr.broken = True
                    g.shake = 0.42
                    sfx("boing", 0.85)
                    spawn_fx(tr.x, tr.y, 0x4ca8ff, 12, -40.0)
                    if s.greased > 0.0:
                        add_log("CRISCO MEGA-BOING!!", 0xffe048)
                    else:
                        add_log("BOING!! TRAMPOLINE!", 0x58c8ff)
                    break
                elif tr.kind == "cookies":
                    s.stall_trap = tr
                    s.y = tr.y - 6
                    s.x = tr.x
                    s.vy = 0.0
                    s.vx = 0.0
                    add_log("SANTA SPOTS COOKIES!", 0xffd078)
                    sfx("crunch", 0.65)
                    break
                elif tr.kind == "flamingo":
                    s.stall_trap = tr
                    s.y = tr.y - 7
                    s.vy = 0.0
                    s.vx = 0.0
                    if tr.in_pinch:
                        add_log("STUCK ON FLAMINGO!", 0xff80c8)
                    else:
                        add_log("WIGGLING PAST FLAMINGO", 0xff80c8)
                    sfx("squeak", 0.72)
                    break
                elif tr.kind == "cinder":
                    s.stall_trap = tr
                    s.y = tr.y - 10
                    s.vy = 0.0
                    s.vx = 0.0
                    g.shake = 0.30
                    add_log("THUD! CINDERBLOCK!", 0xc8d4e0)
                    sfx("crunch", 0.75)
                    break

    # Did Santa reach the fireplace bottom?
    if s.y >= CHIM_BOT - 4:
        s.y = CHIM_BOT - 4
        g.shake = 0.55
        add_log("SANTA REACHED FIREPLACE!", 0xff4858)
        finish_run(False, False)


def _update():
    d = min(dt(), 0.05)
    g.shake = max(0.0, g.shake - d * 2.2)

    # Falling snow
    for sn in g.snow:
        sn[1] += sn[2] * d
        sn[0] += math.sin(t() * 1.5 + sn[1] * 0.1) * 6.0 * d
        if sn[1] > 48:
            sn[1] = 20.0
            sn[0] = rnd(320.0)

    # Particles
    alive = []
    for p in g.particles:
        p[5] += d
        p[0] += p[2] * d
        p[1] += p[3] * d
        p[3] += 80.0 * d
        if p[5] < p[6]:
            alive.append(p)
    g.particles = alive

    if g.state == "title":
        if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
            start_setup()
        return

    if g.state == "over":
        if not challenge_mode() and t() - g.over_t > 0.55:
            if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
                start_setup()
        return

    if g.state == "setup":
        g.setup_left -= d
        if g.setup_left <= 0.0:
            g.setup_left = 0.0
            launch_santa()
            return

        mx, my = mouse_x(), mouse_y()
        g.hover_tool = tool_under_mouse(mx, my)

        # Hotkeys 1..7 select a tool
        for k in range(len(TOOLS)):
            if keyp(str(k + 1)):
                g.drag_tool = k
                g.dragging = False
                sfx("place", 0.35)

        if keyp("space") or keyp("enter"):
            launch_santa()
            return

        # Right-click refunds a trap or cancels active tool
        if mouse_btnp(1) or keyp("escape"):
            if g.drag_tool >= 0:
                g.drag_tool = -1
                g.dragging = False
            else:
                ti = trap_under_mouse(mx, my)
                if ti >= 0:
                    removed = g.traps.pop(ti)
                    sfx("remove", 0.65)
                    add_log("REFUNDED " + TOOLS[removed.tool_idx]["name"], 0x98b4d2)

        # Left mouse press: pick up tool from toolbox, click UI buttons, or place held tool
        if mouse_btnp(0):
            if in_rect(mx, my, BTN_READY):
                launch_santa()
                return
            if in_rect(mx, my, BTN_CLEAR):
                if g.traps:
                    g.traps = []
                    sfx("remove", 0.70)
                    add_log("CLEARED ALL TRAPS", 0x98b4d2)
                return
            if g.hover_tool >= 0:
                g.drag_tool = g.hover_tool
                g.dragging = True
                sfx("place", 0.30)
            elif g.drag_tool >= 0 and in_chimney(mx, my):
                place_trap_at(g.drag_tool, mx, my)
                g.drag_tool = -1
                g.dragging = False
            else:
                # Clicking an existing trap picks it up to move/remove!
                ti = trap_under_mouse(mx, my)
                if ti >= 0:
                    picked = g.traps.pop(ti)
                    g.drag_tool = picked.tool_idx
                    g.dragging = True
                    sfx("remove", 0.45)

        # Drag-and-drop release into chimney!
        if g.dragging and not mouse_btn(0):
            if g.drag_tool >= 0 and in_chimney(mx, my):
                place_trap_at(g.drag_tool, mx, my)
                g.drag_tool = -1
            g.dragging = False
        return

    if g.state == "action":
        update_santa(d)


# ============================================================================
# RENDERING: SIDE-VIEW CHIMNEY CUTAWAY, TRAPS & SANTA
# ============================================================================

def draw_tool_icon(kind, cx, cy, w=20, h=12, broken=False, hp_ratio=1.0):
    now = t()
    cx, cy = int(cx), int(cy)
    if kind == "crisco":
        # Greasy yellow Crisco coating + bucket
        rect(cx - w // 2, cy - h // 2, w, h, 0x80ffe055)
        rect(cx - w // 2, cy - h // 2, 5, h, 0xffe048)
        rect(cx + w // 2 - 5, cy - h // 2, 5, h, 0xffe048)
        draw_box(cx - 6, cy - 5, 12, 10, 0x2c68c8, 0xffffff)
        rect(cx - 5, cy - 3, 10, 3, 0xffe048)
    elif kind == "trampoline":
        if broken:
            rect(cx - w // 2, cy + 2, w // 3, 3, 0x587090)
            rect(cx + w // 6, cy + 2, w // 3, 3, 0x587090)
        else:
            rect(cx - w // 2, cy - 2, w, 5, 0x2674d4)
            rect(cx - w // 2 + 4, cy - 1, w - 8, 3, 0x162436)
            rect(cx - w // 2 + 2, cy + 3, 3, 5, 0xb8c8d8)
            rect(cx + w // 2 - 5, cy + 3, 3, 5, 0xb8c8d8)
    elif kind == "fan":
        # Spinning ceiling fan blades + motor hub
        spin_w = int(abs(math.sin(now * 16.0)) * (w * 0.45)) + 6
        rect(cx - spin_w, cy - 2, spin_w * 2, 4, 0x98e8d8)
        fill_circle(cx, cy, 4, 0xd8a842)
        if g.state == "action":
            wy = cy + 6 + int((now * 24.0) % 8)
            rect(cx - 12, wy, 24, 1, 0x78c8e8)
    elif kind == "cookies":
        if broken:
            return
        # White plate + chocolate chip cookies
        rect(cx - 12, cy + 2, 24, 3, 0xf4f8fc)
        fill_circle(cx - 5, cy - 1, 4, 0xd89854)
        fill_circle(cx + 4, cy - 1, 4, 0xc88844)
        rect(cx - 6, cy - 2, 2, 2, 0x482814)
        rect(cx + 3, cy - 2, 2, 2, 0x482814)
        rect(cx + 6, cy, 2, 2, 0x482814)
    elif kind == "flamingo":
        if broken:
            return
        # Bright pink inflatable pool flamingo!
        fill_circle(cx, cy + 2, 7, 0xff6cb4)
        fill_circle(cx, cy + 2, 3, 0x1e202c)  # inner tube hole
        rect(cx + 4, cy - 7, 4, 9, 0xff6cb4)
        fill_circle(cx + 7, cy - 7, 3, 0xff88c8)
        rect(cx + 9, cy - 8, 4, 2, 0x181c24)  # beak
    elif kind == "blower":
        # Red leaf blower aimed UP with updraft beam!
        draw_box(cx - 7, cy - 2, 14, 10, 0xe85432, 0x481810)
        rect(cx - 3, cy - 9, 6, 8, 0x485668)
        if not broken and g.state == "action":
            for k in range(3):
                by = cy - 14 - int((now * 70.0 + k * 20) % 58)
                rect(cx - 7 + (k % 2) * 4, by, 10, 2, 0x80e8ff)
    elif kind == "cinder":
        if broken:
            return
        draw_box(cx - w // 2, cy - 6, w, 12, 0x8a96a4, 0x3e4854)
        rect(cx - w // 2 + 5, cy - 3, 10, 6, 0x4e5a68)
        rect(cx + w // 2 - 15, cy - 3, 10, 6, 0x4e5a68)
        if hp_ratio < 0.7:
            rect(cx - 2, cy - 5, 2, 10, 0x1a2028)
        if hp_ratio < 0.35:
            rect(cx - 14, cy - 4, 2, 8, 0x1a2028)
            rect(cx + 12, cy - 4, 2, 8, 0x1a2028)


def draw_santa(sx, sy):
    s = g.santa
    now = t()
    x = int(s.x) + sx
    y = int(s.y) + sy

    # Wiggle / spin offset
    wob = int(math.sin(now * 20.0) * 2.5) if s.spin > 0.0 else 0
    x += wob

    # Boots
    kick = int(math.sin(now * 16.0) * 2)
    rect(x - 8, y + 7 + kick, 6, 5, 0x181c24)
    rect(x + 2, y + 7 - kick, 6, 5, 0x181c24)

    # Plump red Santa suit & belt
    fill_circle(x, y + 1, 10, 0xd82834)
    rect(x - 10, y + 1, 20, 3, 0x181c24)   # black belt
    rect(x - 3, y, 6, 5, 0xffe048)         # gold buckle
    rect(x - 9, y + 6, 18, 2, 0xffffff)    # white hem

    # Santa Head, Beard & Hat
    fill_circle(x, y - 9, 6, 0xf6c8a4)
    fill_circle(x, y - 5, 5, 0xffffff)     # fluffy white beard
    rect(x - 6, y - 15, 12, 3, 0xffffff)   # hat trim
    rect(x - 5, y - 19, 10, 5, 0xd82834)   # red hat
    fill_circle(x + 6, y - 17, 2, 0xffffff)  # pom-pom

    # Eyes
    rect(x - 3, y - 11, 2, 2, 0x141820)
    rect(x + 1, y - 11, 2, 2, 0x141820)

    # Greased shine!
    if s.greased > 0.0:
        rect(x - 9, y - 4, 3, 8, 0xffe058)
        rect(x + 6, y - 4, 3, 8, 0xffe058)


def draw_chimney_scene(sx, sy):
    now = t()
    # Snowy midnight sky at top
    rect(96, 20, 128, 32, 0x121e38)
    fill_circle(110, 30, 6, 0xfff2a8)
    fill_circle(113, 29, 5, 0x121e38)
    for sn in g.snow:
        if 96 <= sn[0] <= 224 and 20 <= sn[1] <= 48:
            rect(int(sn[0]), int(sn[1]), 2, 2, 0xe8f4ff)

    # Sleigh silhouette on roof!
    rect(182, 35, 22, 6, 0xb82430)
    rect(180, 41, 26, 2, 0xffe048)

    # House exterior side slopes below roofline
    rect(96, 44, 128, 172, 0x262e3e)

    # Chimney brick exterior columns (left & right of shaft)
    for bx in (98, 204):
        rect(bx + sx, 40 + sy, 18, 174, 0x9c4638)
        for row in range(22):
            ry = 40 + row * 8 + sy
            rect(bx + sx, ry, 18, 1, 0x5c2820)
            off = 8 if (row % 2 == 0) else 2
            rect(bx + off + sx, ry, 1, 8, 0x5c2820)
    # Chimney crown / snow cap at top
    rect(96 + sx, 38 + sy, 22, 5, 0xeef6ff)
    rect(202 + sx, 38 + sy, 22, 5, 0xeef6ff)

    # Dark sooty chimney shaft interior
    rect(CHIM_L + sx, CHIM_TOP + sy, CHIM_R - CHIM_L, CHIM_BOT - CHIM_TOP, 0x1c1a22)
    # Subtle soot brick bands inside shaft
    for row in range(18):
        rect(CHIM_L + sx, CHIM_TOP + row * 8 + sy, CHIM_R - CHIM_L, 1, 0x26222e)

    # Two Narrow Brick Pinch Ledges!
    for py0, py1, sq in PINCHES:
        ph = py1 - py0
        draw_box(CHIM_L + sx, py0 + sy, sq, ph, 0xa84e3e, 0x5c2820)
        draw_box(CHIM_R - sq + sx, py0 + sy, sq, ph, 0xa84e3e, 0x5c2820)
        if g.state == "setup":
            text("NARROW", CHIM_CX - 12 + sx, py0 + 6 + sy, 0x586274, small=True)

    # Cozy Fireplace Hearth at Bottom (y=188..216)
    draw_box(98 + sx, CHIM_BOT + sy, 124, 28, 0x2a1816, 0x7c3e2e)
    rect(96 + sx, CHIM_BOT - 2 + sy, 128, 4, 0x7c4a2e)  # wooden mantel
    # Flickering embers
    fl = int(math.sin(now * 14.0) * 2)
    rect(134 + sx, 204 + sy, 52, 8, 0x4a2414)
    fill_circle(152 + sx, 203 + sy + fl // 2, 7, 0xff6228)
    fill_circle(164 + sx, 204 + sy - fl // 2, 6, 0xff9828)
    fill_circle(158 + sx, 205 + sy, 4, 0xffe858)
    # Mini red stockings hanging from mantel
    rect(106 + sx, 191 + sy, 6, 10, 0xd8323e)
    rect(106 + sx, 191 + sy, 6, 2, 0xffffff)
    rect(208 + sx, 191 + sy, 6, 10, 0x389c58)
    rect(208 + sx, 191 + sy, 6, 2, 0xffffff)

    # Placed Traps
    for tr in g.traps:
        hp_r = clamp(tr.hp / max(0.1, tr.max_hp), 0.0, 1.0)
        draw_tool_icon(tr.kind, tr.x + sx, tr.y + sy, tr.w, tr.h, tr.broken, hp_r)
        if not tr.broken and g.state == "action" and tr.hp < tr.max_hp:
            bw = 26
            rect(int(tr.x) - bw // 2 + sx, int(tr.y) - 12 + sy, bw, 3, 0x10141c)
            rect(int(tr.x) - bw // 2 + sx, int(tr.y) - 12 + sy, int(bw * hp_r), 3, 0xffe048)

    # Santa!
    if g.state in ("action", "over"):
        draw_santa(sx, sy)
    else:
        # Santa peeking mischievously over the chimney top during setup!
        peek_y = 35 + int(math.sin(now * 3.5) * 1.5)
        fill_circle(CHIM_CX + sx, peek_y + sy, 6, 0xf6c8a4)
        fill_circle(CHIM_CX + sx, peek_y + 4 + sy, 5, 0xffffff)
        rect(CHIM_CX - 6 + sx, peek_y - 6 + sy, 12, 3, 0xffffff)
        rect(CHIM_CX - 5 + sx, peek_y - 10 + sy, 10, 4, 0xd82834)
        rect(CHIM_CX - 3 + sx, peek_y - 2 + sy, 2, 2, 0x141820)
        rect(CHIM_CX + 1 + sx, peek_y - 2 + sy, 2, 2, 0x141820)


def draw_toolbox():
    for i, tool in enumerate(TOOLS):
        ty = TB_Y0 + i * (TB_H + TB_GAP)
        is_sel = (g.drag_tool == i)
        is_hov = (g.hover_tool == i and g.state == "setup")
        bg = 0x263e5c if is_sel else (0x20324a if is_hov else 0x162234)
        bd = 0xffe048 if is_sel else (0x58c8ff if is_hov else 0x2e425e)
        draw_box(TB_X, ty, TB_W, TB_H, bg, bd)
        rect(TB_X + 1, ty + 1, 3, TB_H - 2, tool["col"])
        text(str(i + 1) + "." + tool["name"], TB_X + 7, ty + 4, 0xffffff, small=True)
        # Cost badge
        c_col = 0x62f29c if tool["cost"] == 1 else (0xffe048 if tool["cost"] == 2 else 0xff8058)
        text("COST:" + str(tool["cost"]), TB_X + 7, ty + 14, c_col, small=True)
        # Mini color swatch icon on right of card
        draw_box(TB_X + TB_W - 18, ty + 6, 13, 13, 0x101824, tool["col"])
        fill_circle(TB_X + TB_W - 12, ty + 12, 3, tool["col"])


def draw_right_panel():
    mx, my = mouse_x(), mouse_y()
    draw_box(226, 22, 90, 194, 0x152032, 0x2e425e)

    if g.state == "setup":
        text("SETUP PHASE", 236, 28, 0x58c8ff, small=True)
        t_col = 0xff4858 if g.setup_left <= 5.0 else 0xffe048
        t_str = fmt1(g.setup_left) + "s"
        shadow_text(t_str, 271 - int(len(t_str) * 3.5), 40, t_col)

        cost = total_cost()
        draw_box(232, 62, 78, 56, 0x1b2a40, 0x364f70)
        text("TRAPS: " + str(len(g.traps)), 238, 68, 0xc8daf0, small=True)
        text("COST:  " + str(cost), 238, 80, 0xffe048, small=True)
        text("WIN SCORE:", 238, 94, 0x62f29c, small=True)
        text(str(projected_win_score(cost)), 248, 104, 0xffffff, small=True)

        # Ready button
        r_hov = in_rect(mx, my, BTN_READY)
        draw_box(BTN_READY[0], BTN_READY[1], BTN_READY[2], BTN_READY[3],
                 0x2c8c54 if r_hov else 0x1e663c, 0x62f29c)
        text("SEND SANTA!", BTN_READY[0] + 19, BTN_READY[1] + 9, 0xffffff, small=True)

        # Clear button
        c_hov = in_rect(mx, my, BTN_CLEAR)
        draw_box(BTN_CLEAR[0], BTN_CLEAR[1], BTN_CLEAR[2], BTN_CLEAR[3],
                 0x7c2c38 if c_hov else 0x4c1e28, 0xff6270)
        text("CLEAR ALL", BTN_CLEAR[0] + 22, BTN_CLEAR[1] + 7, 0xffd0d4, small=True)

        text("FEWER TOOLS =", 236, 186, 0xffe048, small=True)
        text("HIGHER SCORE!", 236, 195, 0x62f29c, small=True)
        text("R-CLICK=UNDO", 238, 205, 0x8ea4be, small=True)
    else:
        text("SANTA TIMER", 238, 28, 0xff6270, small=True)
        t_str = fmt1(g.santa_left) + "s"
        shadow_text(t_str, 271 - int(len(t_str) * 3.5), 40, 0x62f29c)
        # Schedule progress bar
        frac = clamp(g.santa_left / SANTA_SCHEDULE, 0.0, 1.0)
        rect(233, 58, 76, 6, 0x0c121c)
        rect(233, 58, int(76 * frac), 6, 0x62f29c)

        text("STATUS:", 233, 72, 0x8ea4be, small=True)
        text(g.santa.state[:19], 233, 81, 0xffe048, small=True)
        text("COST SPENT: " + str(g.total_cost), 233, 96, 0xc8daf0, small=True)

        draw_box(231, 108, 80, 100, 0x101826, 0x2c405c)
        text("EVENT LOG:", 235, 113, 0x58c8ff, small=True)
        for li, entry in enumerate(g.logs[:4]):
            lmsg, lcol = entry
            text(lmsg[:18], 234, 126 + li * 18, lcol, small=True)


def _draw():
    cls(0x0f1624)
    now = t()
    sx = int((rnd(2.0) - 1.0) * g.shake * 4.5) if g.shake > 0.01 else 0
    sy = int((rnd(2.0) - 1.0) * g.shake * 3.5) if g.shake > 0.01 else 0

    if g.state == "title":
        draw_chimney_scene(0, 0)
        rect(0, 0, 320, 240, 0xba0b101c)
        draw_box(20, 24, 280, 192, 0x152034, 0xff6270)
        center_text("KEEP SANTA OUT", 36, 0xffe048)
        center_text("OF YOUR CHIMNEY!", 52, 0xff6270)
        draw_box(34, 72, 252, 86, 0x1b2b42, 0x385274)
        center_text("20 SECONDS TO BOOBY-TRAP YOUR CHIMNEY!", 80, 0x58c8ff, small=True)
        center_text("DRAG & DROP SILLY TRAPS INTO THE SHAFT.", 94, 0xffffff, small=True)
        center_text("STALL SANTA FOR 14s OR EJECT HIM BACK OUT!", 106, 0x62f29c, small=True)
        center_text("TIP: FLAMINGO LOVES NARROW SPOTS!", 122, 0xff80c8, small=True)
        center_text("CRISCO + TRAMPOLINE = ROOF EJECTION!", 132, 0xffe048, small=True)
        center_text("FEWER TOOLS USED = HIGHER SCORE!", 145, 0xffffff, small=True)
        pulse = (int(now * 3.0) % 2) == 0
        center_text("CLICK OR SPACE TO FORTIFY!", 172, 0x62f29c if pulse else 0x38b470)
        if g.best_score > 0:
            center_text("BEST: " + str(g.best_score) + " (MIN COST: " + str(g.best_cost) + ")", 196, 0xffe048, small=True)
        return

    # Top HUD bar
    rect(0, 0, 320, 19, 0x162236)
    rect(0, 18, 320, 1, 0x385478)
    shadow_text("KEEP SANTA OUT", 6, 3, 0xff6270)
    if g.state == "setup":
        center_text("SETUP: " + fmt1(g.setup_left) + "s", 3, 0xffe048)
    else:
        center_text("HOLD OUT: " + fmt1(g.santa_left) + "s", 3, 0x62f29c)
    c_str = "COST:" + str(total_cost())
    shadow_text(c_str, 314 - len(c_str) * 7, 3, 0xffe048)

    # Main 3-column layout
    draw_toolbox()
    draw_chimney_scene(sx, sy)
    draw_right_panel()

    # Particles
    for p in g.particles:
        rect(int(p[0]), int(p[1]), 3, 3, p[4])

    # Dragging tool preview ghost
    if g.state == "setup" and g.drag_tool >= 0:
        mx, my = mouse_x(), mouse_y()
        tool = TOOLS[g.drag_tool]
        if in_chimney(mx, my):
            preview = make_trap(g.drag_tool, mx, my)
            draw_box(preview.x - preview.w // 2 - 2, preview.y - preview.h // 2 - 2,
                     preview.w + 4, preview.h + 4, 0x4062f29c, 0x62f29c)
            draw_tool_icon(preview.kind, preview.x, preview.y, preview.w, preview.h)
            if preview.kind == "flamingo" and preview.in_pinch:
                shadow_text("2X PINCH!", preview.x - 18, preview.y - 18, 0xff80c8, small=True)
        else:
            draw_tool_icon(tool["id"], mx, my, 24, 14)

    # Bottom Tooltip Strip (y=218..239)
    draw_box(4, 219, 312, 19, 0x121a28, 0x304664)
    tip_idx = g.drag_tool if g.drag_tool >= 0 else g.hover_tool
    if tip_idx >= 0:
        tl = TOOLS[tip_idx]
        msg = tl["full"].upper() + " (COST " + str(tl["cost"]) + "): " + tl["tip"]
        text(msg[:74], 9, 226, 0xffe048, small=True)
    elif g.state == "setup":
        center_text("DRAG TOOLS INTO CHIMNEY  -  RIGHT-CLICK TO REFUND  -  SPACE=GO!", 226, 0x98b4d2, small=True)
    else:
        center_text("SANTA IS COMING DOWN! SURVIVE 14s OR LAUNCH HIM OUT THE TOP!", 226, 0x62f29c, small=True)

    # Game Over Overlay
    if g.state == "over":
        rect(0, 0, 320, 240, 0xc40a0e18)
        bd = 0x62f29c if g.won else 0xff5a68
        draw_box(28, 34, 264, 172, 0x162234, bd)
        if g.won:
            if g.ejected:
                center_text("SANTA EJECTED!!", 46, 0xffe048)
                center_text("LAUNCHED STRAIGHT BACK TO THE SLEIGH!", 66, 0x58c8ff, small=True)
            else:
                center_text("CHIMNEY DEFENDED!", 46, 0x62f29c)
                center_text("SANTA RAN LATE & SKIPPED YOUR HOUSE!", 66, 0xc8daf0, small=True)
            center_text("SCORE: " + str(g.score), 90, 0xffe048)
            center_text("TOOLS USED: " + str(len(g.traps)) + "  -  TOTAL COST: " + str(g.total_cost), 114, 0xffffff, small=True)
            if g.ejected:
                center_text("ROOF EJECTION BONUS: +250!", 128, 0x58c8ff, small=True)
            center_text("TRY FEWER TOOLS FOR AN EVEN HIGHER SCORE!", 146, 0x98b4d2, small=True)
        else:
            center_text("SANTA GOT IN!", 48, 0xff5a68)
            center_text("HE ATE YOUR SNACKS AND LEFT COAL!", 68, 0xffaa48, small=True)
            center_text("SCORE: 0", 96, 0xffffff)
            center_text("STALLED FOR: " + fmt1(SANTA_SCHEDULE - g.santa_left) + "s / 14.0s", 120, 0xc8daf0, small=True)
            center_text("TIP: COMBINE FLAMINGO IN NARROW + COOKIES!", 140, 0xffe048, small=True)

        if not challenge_mode():
            pulse = (int(now * 3.0) % 2) == 0
            center_text("CLICK OR SPACE TO PLAY AGAIN", 174, 0x62f29c if pulse else 0x38b470)
