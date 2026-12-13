# PACKAGE MAN
# Drive the 5-house cul-de-sac and blast heavy cat food bags onto every porch!
#   WASD / Arrows : Drive van (or waddle on foot)
#   Q / Left-Click  : Fire LEFT package cannon
#   E / Right-Click : Fire RIGHT package cannon
#   F / Space       : Exit / Enter van, pick up missed packages
import math
from pyx_ui import ui_verb_flash
from pyx_score import fmt_detail

SCR_W = 320
SCR_H = 240
GAME_TIME = 60.0

CUL_X = 160.0
CUL_Y = 128.0
ROAD_OUT = 68.0
ROAD_IN = 25.0

BAG_NAMES = ["40LB CAT FOOD", "KIBBLE XL", "KITTY LITTER", "TUNA CRATE", "MEOW MIX"]

# 5 houses arranged around the cul-de-sac:
# (name, house_rect (x,y,w,h), porch_rect (x,y,w,h), roof_col, roof_hi, wall_col, walk_rect)
HOUSE_DEFS = [
    ("101", (14, 158, 56, 36),  (70, 158, 26, 22), 0xc84b42, 0xe4685c, 0xf2e4cc, (96, 165, 16, 8)),
    ("102", (14, 58, 56, 36),   (70, 72, 26, 22),  0x3682a8, 0x52a6cc, 0xebe6dc, (96, 79, 16, 8)),
    ("103", (128, 22, 64, 24),  (144, 46, 32, 16), 0xd49a34, 0xf0bc54, 0xf6ebd4, (156, 62, 8, 12)),
    ("104", (250, 58, 56, 36),  (224, 72, 26, 22), 0x4a965a, 0x68b878, 0xf0eadc, (208, 79, 16, 8)),
    ("105", (250, 158, 56, 36), (224, 158, 26, 22), 0x7e5ea8, 0x9c7cc8, 0xefe4f4, (208, 165, 16, 8)),
]

BUSHES = [
    (110, 34, 7), (210, 34, 7), (26, 118, 9), (294, 118, 9),
    (38, 206, 8), (282, 206, 8), (112, 210, 7), (208, 210, 7),
]


class Obj:
    pass


g = Obj()
g.best_score = 0


def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def dist2(x0, y0, x1, y1):
    dx = x1 - x0
    dy = y1 - y0
    return dx * dx + dy * dy


def fmt_time(sec):
    s = max(0.0, sec)
    tenths = int(round(s * 10.0))
    return str(tenths // 10) + "." + str(tenths % 10)


def center_x(s, small=False):
    cw = 4.0 if small else 7.0
    return int(160 - len(s) * cw * 0.5)


def shadow_text(s, x, y, col, small=False):
    text(s, int(x) + 1, int(y) + 1, 0x0b1018, small=small)
    text(s, int(x), int(y), col, small=small)


def center_text(s, y, col, small=False):
    shadow_text(s, center_x(s, small), y, col, small=small)


# ============================================================================
# FAST 2D DRAWING PRIMITIVES (pure rect() scanlines)
# ============================================================================

def fill_circle(cx, cy, r, col, step=1):
    cx = int(round(cx))
    cy = int(round(cy))
    ir = int(round(r))
    if ir <= 0:
        rect(cx, cy, 1, 1, col)
        return
    r2 = r * r
    dy = -ir
    while dy <= ir:
        rem = r2 - dy * dy
        if rem > 0.0:
            hw = int(math.sqrt(rem) + 0.5)
            rect(cx - hw, cy + dy, hw * 2 + 1, step, col)
        dy += step


def stroke_circle(cx, cy, r, col, segs=32, th=1):
    for i in range(segs):
        a = i * 6.2831853 / segs
        px = int(cx + math.cos(a) * r)
        py = int(cy + math.sin(a) * r)
        rect(px, py, th, th, col)


def draw_line(x0, y0, x1, y1, col, th=1, step=2):
    dx = x1 - x0
    dy = y1 - y0
    ln = math.sqrt(dx * dx + dy * dy)
    if ln < 0.5:
        rect(int(x0), int(y0), th, th, col)
        return
    n = max(1, int(ln / step))
    ox = th // 2
    for i in range(n + 1):
        u = i / n
        px = int(x0 + dx * u) - ox
        py = int(y0 + dy * u) - ox
        rect(px, py, th, th, col)


def draw_dotted_line(x0, y0, x1, y1, col, spacing=5, sz=2):
    dx = x1 - x0
    dy = y1 - y0
    ln = math.sqrt(dx * dx + dy * dy)
    if ln < 1.0:
        return
    n = max(1, int(ln / spacing))
    for i in range(1, n + 1):
        u = i / n
        px = int(x0 + dx * u)
        py = int(y0 + dy * u)
        rect(px, py, sz, sz, col)


def fill_rot_rect(cx, cy, hw, hh, ang, col):
    ca = math.cos(ang)
    sa = math.sin(ang)
    pts = [
        (cx + (-hw * ca - -hh * sa), cy + (-hw * sa + -hh * ca)),
        (cx + (hw * ca - -hh * sa),  cy + (hw * sa + -hh * ca)),
        (cx + (hw * ca - hh * sa),   cy + (hw * sa + hh * ca)),
        (cx + (-hw * ca - hh * sa),  cy + (-hw * sa + hh * ca)),
    ]
    miny = int(math.floor(min(pts[0][1], pts[1][1], pts[2][1], pts[3][1])))
    maxy = int(math.ceil(max(pts[0][1], pts[1][1], pts[2][1], pts[3][1])))
    for y in range(miny, maxy + 1):
        sy = y + 0.5
        xs = []
        for i in range(4):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % 4]
            if (y0 <= sy < y1) or (y1 <= sy < y0):
                t_u = (sy - y0) / (y1 - y0)
                xs.append(x0 + t_u * (x1 - x0))
        if len(xs) >= 2:
            xlo = int(math.floor(min(xs)))
            xhi = int(math.ceil(max(xs)))
            if xhi >= xlo:
                rect(xlo, y, xhi - xlo + 1, 1, col)


# ============================================================================
# WORLD & COLLISION HELPERS
# ============================================================================

def on_asphalt(x, y):
    d = math.sqrt(dist2(x, y, CUL_X, CUL_Y))
    if ROAD_IN <= d <= ROAD_OUT:
        return True
    if 138 <= x <= 182 and y >= 174:
        return True
    return False


def point_in_rect(x, y, r, pad=0.0):
    rx, ry, rw, rh = r
    return (rx - pad) <= x <= (rx + rw + pad) and (ry - pad) <= y <= (ry + rh + pad)


def resolve_circle_rect(x, y, rad, r):
    rx, ry, rw, rh = r
    nx = clamp(x, rx, rx + rw)
    ny = clamp(y, ry, ry + rh)
    dx = x - nx
    dy = y - ny
    d2 = dx * dx + dy * dy
    if d2 < rad * rad:
        d = math.sqrt(d2)
        if d > 0.001:
            push = rad - d
            return (x + (dx / d) * push, y + (dy / d) * push, dx / d, dy / d, True)
        # Inside rect fallback
        dl = abs(x - rx)
        dr = abs(rx + rw - x)
        dt_r = abs(y - ry)
        db = abs(ry + rh - y)
        m = min(dl, dr, dt_r, db)
        if m == dl:
            return (rx - rad, y, -1.0, 0.0, True)
        if m == dr:
            return (rx + rw + rad, y, 1.0, 0.0, True)
        if m == dt_r:
            return (x, ry - rad, 0.0, -1.0, True)
        return (x, ry + rh + rad, 0.0, 1.0, True)
    return (x, y, 0.0, 0.0, False)


def resolve_circle_circle(x, y, rad, cx, cy, crad):
    dx = x - cx
    dy = y - cy
    d2 = dx * dx + dy * dy
    min_d = rad + crad
    if d2 < min_d * min_d:
        d = math.sqrt(d2)
        if d < 0.001:
            return (cx + min_d, cy, 1.0, 0.0, True)
        nx = dx / d
        ny = dy / d
        return (cx + nx * min_d, cy + ny * min_d, nx, ny, True)
    return (x, y, 0.0, 0.0, False)


# ============================================================================
# PARTICLES & POPUPS
# ============================================================================

def spawn_fx(x, y, col, count=8, spd=45.0, life=0.45, sz=2):
    for _ in range(count):
        a = rnd(6.2831853)
        v = spd * (0.35 + rnd(0.85))
        g.fx.append([x, y, math.cos(a) * v, math.sin(a) * v, col, 0.0, life * (0.7 + rnd(0.5)), sz])


def add_popup(msg, x, y, col, life=1.0):
    g.popups.append([msg, clamp(x, 38.0, 282.0), clamp(y, 26.0, 212.0), col, 0.0, life])


# ============================================================================
# LIFECYCLE
# ============================================================================

def reset_world():
    g.houses = []
    for i, hd in enumerate(HOUSE_DEFS):
        h = Obj()
        h.idx = i
        h.addr = hd[0]
        h.rect = hd[1]
        h.porch = hd[2]
        h.roof = hd[3]
        h.roof_hi = hd[4]
        h.wall = hd[5]
        h.walk = hd[6]
        h.delivered = False
        h.deliv_method = ""
        h.bag_pos = None
        h.flash = 0.0
        g.houses.append(h)

    g.van_x = 160.0
    g.van_y = 205.0
    g.van_vx = 0.0
    g.van_vy = 0.0
    g.van_ang = -math.pi * 0.5
    g.van_ammo = 5
    g.next_bag_i = 0
    g.cannon_cd = 0.0
    g.recoil_l = 0.0
    g.recoil_r = 0.0

    g.in_van = True
    g.px = 160.0
    g.py = 205.0
    g.p_face = 0.0
    g.carrying = None  # bag object if carrying on foot
    g.walk_phase = 0.0
    g.step_cd = 0.0

    g.bags = []  # loose / airborne packages
    g.fx = []
    g.popups = []
    g.skids = []  # tire tracks [(x, y, age)]

    g.time_left = GAME_TIME
    g.delivered_count = 0
    g.cannon_deliveries = 0
    g.foot_deliveries = 0
    g.shots_fired = 0
    g.score = 0
    g.time_bonus = 0
    g.acc_bonus = 0
    g.won = False
    g.grace_t = 0.22
    g.shake = 0.0
    g.over_t = 0.0


def _init():
    stop_sounds()
    g.state = "title"
    g.verb_t = 0.0
    g.title_ang = -math.pi * 0.5
    if challenge_mode():
        start_game()
        g.state = "verb"
        g.verb_t = 0.0
    else:
        reset_world()
        music("bgm", 0.35)


def start_game():
    if challenge_mode():
        seed_rnd(challenge_seed())
    reset_world()
    g.state = "play"
    sfx("door", 0.7)
    music("bgm", 0.42)


def finish_run(won):
    g.state = "over"
    g.won = won
    g.over_t = t()
    music(None)
    if won:
        g.time_bonus = int(g.time_left * 42.0)
        g.acc_bonus = g.cannon_deliveries * 260 + (600 if g.foot_deliveries == 0 else 0)
        g.score = int(clamp(2000 + g.time_bonus + g.acc_bonus, 0, 6000))
        sfx("win", 0.85)
    else:
        g.time_bonus = 0
        g.acc_bonus = g.cannon_deliveries * 150
        g.score = int(clamp(g.delivered_count * 250 + g.acc_bonus, 0, 6000))
        sfx("lose", 0.80)
    if g.score > g.best_score:
        g.best_score = g.score
    if challenge_mode():
        tag = "PERF" if (won and g.foot_deliveries == 0) else (str(g.delivered_count) + "/5")
        challenge_submit(g.score, fmt_detail(tag + " " + fmt_time(GAME_TIME - g.time_left) + "S"))


# ============================================================================
# GAMEPLAY ACTIONS
# ============================================================================

def fire_cannon(side):
    # side: -1 = left, +1 = right
    if not g.in_van or g.cannon_cd > 0.0 or g.van_ammo <= 0:
        return
    g.van_ammo -= 1
    g.shots_fired += 1
    g.cannon_cd = 0.24
    if side < 0:
        g.recoil_l = 1.0
    else:
        g.recoil_r = 1.0

    # Side perpendicular vector relative to van heading
    sa = g.van_ang + side * (math.pi * 0.5)
    sx = math.cos(sa)
    sy = math.sin(sa)

    mx = g.van_x + sx * 10.0
    my = g.van_y + sy * 10.0

    bag = Obj()
    bag.name = BAG_NAMES[g.next_bag_i % len(BAG_NAMES)]
    g.next_bag_i += 1
    bag.x = mx
    bag.y = my
    bag.z = 5.0
    launch_spd = 128.0
    bag.vx = g.van_vx * 0.55 + sx * launch_spd
    bag.vy = g.van_vy * 0.55 + sy * launch_spd
    bag.vz = 54.0
    bag.ang = sa
    bag.spin = side * 7.5
    bag.settled = False
    bag.missed_notified = False
    bag.col = [0xd49448, 0xc87838, 0xb88642, 0x4e8eb8, 0xd46a4a][g.next_bag_i % 5]
    g.bags.append(bag)

    # Recoil nudge + muzzle smoke
    g.van_vx -= sx * 16.0
    g.van_vy -= sy * 16.0
    g.shake = 0.16
    spawn_fx(mx, my, 0xfff0b0, 6, 38.0, 0.30, 2)
    spawn_fx(mx, my, 0xcccccc, 5, 25.0, 0.42, 3)
    sfx("cannon", 0.85)


def deliver_to_house(h, bx, by, by_cannon):
    h.delivered = True
    h.deliv_method = "cannon" if by_cannon else "foot"
    h.bag_pos = (bx, by)
    h.flash = 0.55
    g.delivered_count += 1
    if by_cannon:
        g.cannon_deliveries += 1
        add_popup("DRIVE-BY! +250", bx, by - 10, 0x62f29c, 1.15)
    else:
        g.foot_deliveries += 1
        add_popup("PHEW! DELIVERED", bx, by - 10, 0xffdf48, 1.15)
    spawn_fx(bx, by, 0x62f29c, 12, 55.0, 0.55, 2)
    spawn_fx(bx, by, 0xffdf48, 8, 42.0, 0.48, 2)
    sfx("deliver", 0.88)
    if g.delivered_count >= 5:
        finish_run(True)


def toggle_van_or_pickup():
    if g.in_van:
        # Exit van onto driver side (left side)
        g.in_van = False
        lx = math.cos(g.van_ang - math.pi * 0.5)
        ly = math.sin(g.van_ang - math.pi * 0.5)
        g.px = clamp(g.van_x + lx * 14.0, 12.0, 308.0)
        g.py = clamp(g.van_y + ly * 14.0, 24.0, 218.0)
        g.p_face = g.van_ang
        sfx("door", 0.72)
        add_popup("ON FOOT!", g.px, g.py - 10, 0x80d8ff, 0.7)
        return

    # On foot: first check if near van -> hop in (and reload bag if carrying!)
    if dist2(g.px, g.py, g.van_x, g.van_y) <= 24.0 * 24.0:
        if g.carrying is not None:
            g.van_ammo += 1
            g.carrying = None
            add_popup("RELOADED!", g.van_x, g.van_y - 12, 0xffdf48, 0.85)
        g.in_van = True
        sfx("door", 0.75)
        return

    # If not carrying, try picking up nearest loose bag
    if g.carrying is None:
        best_i = -1
        best_d2 = 22.0 * 22.0
        for i, b in enumerate(g.bags):
            if b.z <= 2.5:
                d2 = dist2(g.px, g.py, b.x, b.y)
                if d2 < best_d2:
                    best_d2 = d2
                    best_i = i
        if best_i >= 0:
            g.carrying = g.bags.pop(best_i)
            sfx("thud", 0.65)
            add_popup("SO HEAVY! (" + g.carrying.name + ")", g.px, g.py - 12, 0xffb858, 1.05)
            return
    else:
        # Drop carried bag gently at feet
        b = g.carrying
        g.carrying = None
        b.x = g.px
        b.y = g.py
        b.z = 1.0
        b.vx = 0.0
        b.vy = 0.0
        b.vz = 0.0
        b.settled = True
        g.bags.append(b)
        sfx("thud", 0.55)


# ============================================================================
# UPDATE
# ============================================================================

def update_van(d):
    fwd_x = math.cos(g.van_ang)
    fwd_y = math.sin(g.van_ang)
    right_x = -fwd_y
    right_y = fwd_x

    throttle = 0.0
    if btn(2) or key("w") or key("up"):
        throttle += 1.0
    if btn(3) or key("s") or key("down"):
        throttle -= 0.72

    steer = 0.0
    if btn(0) or key("a") or key("left"):
        steer -= 1.0
    if btn(1) or key("d") or key("right"):
        steer += 1.0

    # Forward & lateral velocity components
    v_fwd = g.van_vx * fwd_x + g.van_vy * fwd_y
    v_lat = g.van_vx * right_x + g.van_vy * right_y

    if g.in_van:
        accel = 175.0 if on_asphalt(g.van_x, g.van_y) else 125.0
        v_fwd += throttle * accel * d
        # Responsive steering (reverses direction smoothly when backing up, turns gently even when nearly stopped)
        turn_sign = -1.0 if v_fwd < -12.0 else 1.0
        turn_factor = clamp(abs(v_fwd) / 48.0, 0.38, 1.15)
        g.van_ang += steer * 3.15 * turn_factor * turn_sign * d
    else:
        # Parked van brakes gently
        v_fwd *= max(0.0, 1.0 - 5.5 * d)

    # Road vs lawn grip & drag
    asphalt = on_asphalt(g.van_x, g.van_y)
    drag = 1.65 if asphalt else 3.2
    lat_grip = 5.4 if asphalt else 4.0
    v_fwd *= max(0.0, 1.0 - drag * d)
    v_lat *= max(0.0, 1.0 - lat_grip * d)

    max_spd = 96.0 if asphalt else 62.0
    v_fwd = clamp(v_fwd, -50.0, max_spd)

    # Recompute velocity in new heading
    fwd_x = math.cos(g.van_ang)
    fwd_y = math.sin(g.van_ang)
    right_x = -fwd_y
    right_y = fwd_x
    g.van_vx = fwd_x * v_fwd + right_x * v_lat
    g.van_vy = fwd_y * v_fwd + right_y * v_lat

    g.van_x += g.van_vx * d
    g.van_y += g.van_vy * d

    # Drift skid marks when sliding hard
    if g.in_van and abs(v_lat) > 14.0 and asphalt:
        g.skids.append([g.van_x - fwd_x * 6.0, g.van_y - fwd_y * 6.0, 0.0])
        if len(g.skids) > 45:
            g.skids.pop(0)

    # Bounds
    if g.van_x < 10.0:
        g.van_x = 10.0
        g.van_vx = abs(g.van_vx) * 0.3
    elif g.van_x > 310.0:
        g.van_x = 310.0
        g.van_vx = -abs(g.van_vx) * 0.3
    if g.van_y < 24.0:
        g.van_y = 24.0
        g.van_vy = abs(g.van_vy) * 0.3
    elif g.van_y > 218.0:
        g.van_y = 218.0
        g.van_vy = -abs(g.van_vy) * 0.3

    # Collide van with houses & central island tree
    for h in g.houses:
        nx, ny, cx, cy, hit = resolve_circle_rect(g.van_x, g.van_y, 8.5, h.rect)
        if hit:
            g.van_x, g.van_y = nx, ny
            dot = g.van_vx * cx + g.van_vy * cy
            if dot < 0.0:
                g.van_vx -= 1.3 * dot * cx
                g.van_vy -= 1.3 * dot * cy

    nx, ny, cx, cy, hit = resolve_circle_circle(g.van_x, g.van_y, 8.5, CUL_X, CUL_Y, 15.0)
    if hit:
        g.van_x, g.van_y = nx, ny
        dot = g.van_vx * cx + g.van_vy * cy
        if dot < 0.0:
            g.van_vx -= 1.3 * dot * cx
            g.van_vy -= 1.3 * dot * cy


def update_player_foot(d):
    mx = (1.0 if (btn(1) or key("d") or key("right")) else 0.0) - (1.0 if (btn(0) or key("a") or key("left")) else 0.0)
    my = (1.0 if (btn(3) or key("s") or key("down")) else 0.0) - (1.0 if (btn(2) or key("w") or key("up")) else 0.0)
    ln = math.sqrt(mx * mx + my * my)
    if ln > 0.01:
        mx /= ln
        my /= ln
        # Carrying a 40lb cat food bag makes you waddle hilariously slowly!
        spd = 23.0 if g.carrying is not None else 58.0
        g.px += mx * spd * d
        g.py += my * spd * d
        g.p_face = math.atan2(my, mx)
        g.walk_phase += d * (6.5 if g.carrying is not None else 11.0)
        g.step_cd -= d
        if g.step_cd <= 0.0:
            g.step_cd = 0.42 if g.carrying is not None else 0.24
            sfx("step", 0.35 if g.carrying is not None else 0.20)
            if g.carrying is not None and rnd(1.0) < 0.55:
                # Funny sweat drop flying off the struggling delivery driver!
                g.fx.append([g.px + (rnd(6.0) - 3.0), g.py - 5.0, (rnd(20.0) - 10.0), -18.0, 0x7ce0ff, 0.0, 0.38, 2])

    g.px = clamp(g.px, 8.0, 312.0)
    g.py = clamp(g.py, 22.0, 220.0)

    for h in g.houses:
        nx, ny, _, _, hit = resolve_circle_rect(g.px, g.py, 4.5, h.rect)
        if hit:
            g.px, g.py = nx, ny
    nx, ny, _, _, hit = resolve_circle_circle(g.px, g.py, 4.5, CUL_X, CUL_Y, 13.0)
    if hit:
        g.px, g.py = nx, ny

    # Auto-pickup settled loose bag on touch if empty-handed
    if g.carrying is None:
        for i, b in enumerate(g.bags):
            if b.z <= 1.5 and dist2(g.px, g.py, b.x, b.y) <= 11.0 * 11.0:
                g.carrying = g.bags.pop(i)
                sfx("thud", 0.65)
                add_popup("SO HEAVY! (" + g.carrying.name + ")", g.px, g.py - 12, 0xffb858, 1.05)
                break

    # Auto-deliver if carrying a bag onto an undelivered porch
    if g.carrying is not None:
        for h in g.houses:
            if not h.delivered and point_in_rect(g.px, g.py, h.porch, pad=3.0):
                b = g.carrying
                g.carrying = None
                deliver_to_house(h, clamp(g.px, h.porch[0] + 4, h.porch[0] + h.porch[2] - 4),
                                 clamp(g.py, h.porch[1] + 4, h.porch[1] + h.porch[3] - 4), False)
                break


def update_bags(d):
    keep = []
    for b in g.bags:
        if not b.settled:
            b.x += b.vx * d
            b.y += b.vy * d
            b.z += b.vz * d
            b.vz -= 210.0 * d
            b.ang += b.spin * d

            # Bounce off screen neighborhood border
            if b.x < 8.0:
                b.x = 8.0
                b.vx = abs(b.vx) * 0.5
            elif b.x > 312.0:
                b.x = 312.0
                b.vx = -abs(b.vx) * 0.5
            if b.y < 22.0:
                b.y = 22.0
                b.vy = abs(b.vy) * 0.5
            elif b.y > 220.0:
                b.y = 220.0
                b.vy = -abs(b.vy) * 0.5

            # Bounce off house walls & central tree
            for h in g.houses:
                nx, ny, cx, cy, hit = resolve_circle_rect(b.x, b.y, 4.0, h.rect)
                if hit:
                    b.x, b.y = nx, ny
                    dot = b.vx * cx + b.vy * cy
                    if dot < 0.0:
                        b.vx -= 1.45 * dot * cx
                        b.vy -= 1.45 * dot * cy
                        b.vx *= 0.65
                        b.vy *= 0.65
                        sfx("thud", 0.5)
                        spawn_fx(b.x, b.y, 0xffe4b0, 4, 24.0, 0.25, 2)

            nx, ny, cx, cy, hit = resolve_circle_circle(b.x, b.y, 4.0, CUL_X, CUL_Y, 13.0)
            if hit:
                b.x, b.y = nx, ny
                dot = b.vx * cx + b.vy * cy
                if dot < 0.0:
                    b.vx -= 1.5 * dot * cx
                    b.vy -= 1.5 * dot * cy

            # Ground bounce & slide friction
            if b.z <= 0.0:
                b.z = 0.0
                if abs(b.vz) > 16.0:
                    b.vz = -b.vz * 0.34
                    b.vx *= 0.68
                    b.vy *= 0.68
                    b.spin *= 0.55
                    sfx("thud", 0.55)
                    spawn_fx(b.x, b.y, 0xd8c8a0, 4, 20.0, 0.25, 2)
                else:
                    b.vz = 0.0
                    b.vx *= max(0.0, 1.0 - 7.5 * d)
                    b.vy *= max(0.0, 1.0 - 7.5 * d)
                    b.spin *= max(0.0, 1.0 - 8.0 * d)
                    if (b.vx * b.vx + b.vy * b.vy) < 16.0:
                        b.vx = 0.0
                        b.vy = 0.0
                        b.settled = True

            # Check porch hit once low enough (either landing or sliding across porch!)
            delivered = False
            if b.z <= 4.0:
                for h in g.houses:
                    if not h.delivered and point_in_rect(b.x, b.y, h.porch, pad=2.5):
                        deliver_to_house(h, b.x, b.y, True)
                        delivered = True
                        break
            if delivered:
                continue

            if b.settled and not b.missed_notified:
                b.missed_notified = True
                add_popup("MISSED! GET OUT (F)", b.x, b.y - 10, 0xff6e6e, 1.15)
        keep.append(b)
    g.bags = keep


def _update():
    d = min(dt(), 0.05)
    g.shake = max(0.0, g.shake - d * 1.8)
    g.cannon_cd = max(0.0, g.cannon_cd - d)
    g.recoil_l = max(0.0, g.recoil_l - d * 5.0)
    g.recoil_r = max(0.0, g.recoil_r - d * 5.0)

    for h in g.houses:
        h.flash = max(0.0, h.flash - d)

    # Update particles
    nfx = []
    for p in g.fx:
        p[0] += p[2] * d
        p[1] += p[3] * d
        p[2] *= max(0.0, 1.0 - 3.0 * d)
        p[3] *= max(0.0, 1.0 - 3.0 * d)
        p[5] += d
        if p[5] < p[6]:
            nfx.append(p)
    g.fx = nfx

    # Update popups
    npop = []
    for p in g.popups:
        p[4] += d
        p[2] -= d * 16.0
        if p[4] < p[5]:
            npop.append(p)
    g.popups = npop

    # Fade skid marks
    nsk = []
    for sk in g.skids:
        sk[2] += d
        if sk[2] < 4.5:
            nsk.append(sk)
    g.skids = nsk

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "play"
        return

    if g.state == "title":
        # Demo van cruising around the cul-de-sac behind title!
        g.title_ang += d * 0.95
        g.van_x = CUL_X + math.cos(g.title_ang) * 46.0
        g.van_y = CUL_Y + math.sin(g.title_ang) * 46.0
        g.van_ang = g.title_ang + math.pi * 0.5
        if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
            start_game()
        return

    if g.state == "over":
        if not challenge_mode() and t() - g.over_t > 0.55:
            if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
                start_game()
        return

    # Play state
    if g.grace_t > 0.0:
        g.grace_t -= d

    g.time_left -= d
    if g.time_left <= 0.0:
        g.time_left = 0.0
        finish_run(False)
        return

    if g.grace_t <= 0.0:
        if keyp("f") or keyp("space") or btnp(4):
            toggle_van_or_pickup()
        elif g.in_van:
            if keyp("q") or mouse_btnp(0):
                fire_cannon(-1)
            elif keyp("e") or mouse_btnp(1):
                fire_cannon(1)

    update_van(d)
    if not g.in_van:
        update_player_foot(d)
    update_bags(d)


# ============================================================================
# RENDERING
# ============================================================================

def draw_world(ox, oy):
    # Lush suburban lawn background with subtle mowed stripes
    cls(0x4c9646)
    for y in range(0, 240, 16):
        rect(0, y, 320, 8, 0x54a24e)

    # Cul-de-sac curb & asphalt road
    fill_circle(CUL_X + ox, CUL_Y + oy, ROAD_OUT + 3, 0xb8b8ae, step=2)
    fill_circle(CUL_X + ox, CUL_Y + oy, ROAD_OUT, 0x3f444e, step=2)

    # Entry road stem
    rect(int(135 + ox), int(176 + oy), 50, 52, 0xb8b8ae)
    rect(int(138 + ox), int(176 + oy), 44, 52, 0x3f444e)

    # Center dashed road markings
    for i in range(24):
        a = i * 6.2831853 / 24.0
        px = int(CUL_X + ox + math.cos(a) * 46.5)
        py = int(CUL_Y + oy + math.sin(a) * 46.5)
        rect(px - 1, py - 1, 2, 2, 0xd8be58)
    for y in range(192, 224, 9):
        rect(int(159 + ox), int(y + oy), 2, 5, 0xd8be58)

    # Tire skid marks
    for sk in g.skids:
        rect(int(sk[0] + ox), int(sk[1] + oy), 2, 2, 0x2a2e36)

    # Central cul-de-sac grassy island with curb, flowers & big shade tree
    fill_circle(CUL_X + ox, CUL_Y + oy, ROAD_IN + 2, 0xc0c0b4, step=1)
    fill_circle(CUL_X + ox, CUL_Y + oy, ROAD_IN, 0x56a850, step=1)
    # Little flowers on island
    for fx, fy, fc in [(-14, -6, 0xffe054), (13, -9, 0xff78a8), (-10, 12, 0x80d8ff), (12, 11, 0xffe054)]:
        rect(int(CUL_X + fx + ox), int(CUL_Y + fy + oy), 3, 3, fc)
    # Tree shadow & canopy
    fill_circle(CUL_X + 3 + ox, CUL_Y + 3 + oy, 13, 0x387836, step=1)
    fill_circle(CUL_X + ox, CUL_Y + oy, 12, 0x2d7d38, step=1)
    fill_circle(CUL_X - 3 + ox, CUL_Y - 3 + oy, 8, 0x3fa046, step=1)
    fill_circle(CUL_X + 3 + ox, CUL_Y - 2 + oy, 6, 0x4cb852, step=1)

    # Decorative neighborhood bushes
    for bx, by, br in BUSHES:
        fill_circle(bx + 1 + ox, by + 2 + oy, br, 0x326c30, step=1)
        fill_circle(bx + ox, by + oy, br - 1, 0x3c8a3c, step=1)
        fill_circle(bx - 2 + ox, by - 2 + oy, max(2, br - 4), 0x56b24e, step=1)

    # 5 Houses & Porches
    now = t()
    pulse = 0.5 + 0.5 * math.sin(now * 7.5)
    for h in g.houses:
        # Concrete walkway
        wx, wy, ww, wh = h.walk
        rect(int(wx + ox), int(wy + oy), ww, wh, 0xbab6a8)

        # Porch deck
        px, py, pw, ph = h.porch
        rect(int(px + ox) - 1, int(py + oy) - 1, pw + 2, ph + 2, 0x5a3e28)
        porch_col = 0x58c474 if h.delivered else (0xe8b86a if pulse > 0.5 else 0xd49c4c)
        if h.flash > 0.0:
            porch_col = 0xffffff
        rect(int(px + ox), int(py + oy), pw, ph, porch_col)
        # Porch planks / welcome mat
        if not h.delivered:
            mx = int(px + pw * 0.5 - 6 + ox)
            my = int(py + ph * 0.5 - 4 + oy)
            rect(mx, my, 12, 8, 0x8a5230)
            rect(mx + 1, my + 1, 10, 6, 0xffdf48 if pulse > 0.5 else 0xf0a830)
            # Pulsing target corner ticks
            tc = 0xfff8a0 if pulse > 0.5 else 0xff8030
            rect(int(px + ox), int(py + oy), 4, 2, tc)
            rect(int(px + ox), int(py + oy), 2, 4, tc)
            rect(int(px + pw - 4 + ox), int(py + oy), 4, 2, tc)
            rect(int(px + pw - 2 + ox), int(py + oy), 2, 4, tc)
            rect(int(px + ox), int(py + ph - 2 + oy), 4, 2, tc)
            rect(int(px + ox), int(py + ph - 4 + oy), 2, 4, tc)
            rect(int(px + pw - 4 + ox), int(py + ph - 2 + oy), 4, 2, tc)
            rect(int(px + pw - 2 + ox), int(py + ph - 4 + oy), 2, 4, tc)
        else:
            # Delivered bag sitting proudly on porch + green OK mark
            if h.bag_pos is not None:
                bx, by = h.bag_pos
                rect(int(bx - 4 + ox), int(by - 3 + oy), 8, 6, 0x4e3218)
                rect(int(bx - 3 + ox), int(by - 2 + oy), 6, 4, 0xdc9a4c)
            text("OK", int(px + pw * 0.5 - 4 + ox), int(py + ph * 0.5 - 3 + oy), 0x0d381c, small=True)

        # House drop shadow + roof
        hx, hy, hw, hh = h.rect
        rect(int(hx + 3 + ox), int(hy + 3 + oy), hw, hh, 0x2c5a2a)
        rect(int(hx + ox), int(hy + oy), hw, hh, h.wall)
        rect(int(hx + 2 + ox), int(hy + 2 + oy), hw - 4, hh - 4, h.roof)
        # Roof ridge highlight
        if hw >= hh:
            rect(int(hx + 4 + ox), int(hy + hh // 2 - 2 + oy), hw - 8, 4, h.roof_hi)
        else:
            rect(int(hx + hw // 2 - 2 + ox), int(hy + 4 + oy), 4, hh - 8, h.roof_hi)
        # Chimney + house number
        rect(int(hx + 6 + ox), int(hy + 5 + oy), 6, 6, 0x6c4c48)
        rect(int(hx + 7 + ox), int(hy + 6 + oy), 4, 4, 0x3a2a28)
        text(h.addr, int(hx + hw - 16 + ox), int(hy + hh - 10 + oy), 0xffffff, small=True)


def draw_van(ox, oy):
    vx = g.van_x + ox
    vy = g.van_y + oy
    ca = math.cos(g.van_ang)
    sa = math.sin(g.van_ang)
    lx = -sa
    ly = ca

    # Dotted cannon aim guides on both sides while driving with ammo!
    if g.state == "play" and g.in_van and g.van_ammo > 0:
        draw_dotted_line(vx - lx * 10, vy - ly * 10, vx - lx * 52, vy - ly * 52, 0x80ffe860, spacing=6, sz=2)
        draw_dotted_line(vx + lx * 10, vy + ly * 10, vx + lx * 52, vy + ly * 52, 0x8080e8ff, spacing=6, sz=2)

    # Van shadow
    fill_rot_rect(vx + 2, vy + 2, 10.5, 6.5, g.van_ang, 0x20242c)

    # Side cannon barrels (LEFT = gold tip, RIGHT = cyan tip)
    off_l = 8.5 - g.recoil_l * 3.0
    off_r = 8.5 - g.recoil_r * 3.0
    fill_rot_rect(vx - lx * off_l, vy - ly * off_l, 2.5, 3.0, g.van_ang, 0x363d48)
    fill_circle(vx - lx * (off_l + 2.0), vy - ly * (off_l + 2.0), 2.0, 0xffdf48)
    fill_rot_rect(vx + lx * off_r, vy + ly * off_r, 2.5, 3.0, g.van_ang, 0x363d48)
    fill_circle(vx + lx * (off_r + 2.0), vy + ly * (off_r + 2.0), 2.0, 0x46d2ff)

    # Main van body (retro white & orange express delivery van!)
    fill_rot_rect(vx, vy, 10.0, 6.0, g.van_ang, 0xf4f0e8)
    fill_rot_rect(vx - ca * 1.5, vy - sa * 1.5, 7.5, 5.2, g.van_ang, 0xe87c2c)
    # Windshield near front
    fill_rot_rect(vx + ca * 5.2, vy + sa * 5.2, 2.2, 4.4, g.van_ang, 0x48a8e8)
    # Roof cargo stripe
    fill_rot_rect(vx - ca * 2.5, vy - sa * 2.5, 4.5, 3.0, g.van_ang, 0xf8f4ec)

    # Highlight ring if on foot and close enough to enter van
    if not g.in_van and dist2(g.px, g.py, g.van_x, g.van_y) <= 24.0 * 24.0:
        stroke_circle(vx, vy, 14, 0x62f29c, segs=18, th=1)
        text("F:DRIVE", int(vx - 14), int(vy - 18), 0x62f29c, small=True)


def draw_bags(ox, oy):
    now = t()
    for b in g.bags:
        bx = b.x + ox
        by = b.y + oy
        # Ground shadow
        fill_circle(bx + 1, by + 2, max(2.5, 4.5 - b.z * 0.08), 0x223622)
        # Bag body elevated by z
        sy = by - b.z
        fill_rot_rect(bx, sy, 4.8, 3.6, b.ang, 0x4c3018)
        fill_rot_rect(bx, sy, 3.8, 2.6, b.ang, b.col)
        rect(int(bx - 1), int(sy - 1), 2, 2, 0xfff0c8)
        # Blinking beacon if missed and sitting on ground
        if b.settled:
            bob = int(math.sin(now * 8.0) * 2.5)
            rect(int(bx - 2), int(sy - 12 + bob), 5, 4, 0xffdf48)
            rect(int(bx - 1), int(sy - 8 + bob), 3, 2, 0xffdf48)


def draw_player_foot(ox, oy):
    if g.in_van:
        return
    px = g.px + ox
    py = g.py + oy
    wobble = math.sin(g.walk_phase) * (2.2 if g.carrying is not None else 1.0)
    # Shadow
    fill_circle(px + 1, py + 2, 4.5, 0x223622)
    # Legs / torso
    fill_circle(px + wobble * 0.4, py, 4.0, 0x2c68b8)
    # Cap / head
    fill_circle(px + wobble * 0.6, py - 2, 2.8, 0xf2c8a0)
    rect(int(px - 2 + wobble * 0.6), int(py - 5), 5, 2, 0xe87c2c)
    # Giant heavy cat food bag carried overhead!
    if g.carrying is not None:
        by = py - 7 + int(abs(wobble) * 0.6)
        rect(int(px - 6 + wobble), int(by - 4), 12, 8, 0x4c3018)
        rect(int(px - 5 + wobble), int(by - 3), 10, 6, g.carrying.col)
        text("40LB", int(px - 8 + wobble), int(by - 10), 0xffdf48, small=True)


def draw_hud():
    now = t()

    if g.state == "verb":
        ui_verb_flash("DELIVER!", "BLAST BAGS ONTO PORCHES!", g.verb_t / 0.9)
        return

    if g.state == "title":
        rect(0, 0, 320, 240, 0x580a101a)
        rect(28, 28, 264, 68, 0xe2101824)
        rect(28, 28, 264, 3, 0xe87c2c)
        rect(28, 94, 264, 2, 0x304860)
        center_text("CUL-DE-SAC EXPRESS", 36, 0x46d2ff, small=True)
        center_text("PACKAGE MAN", 48, 0xffdf48)
        center_text("CANNON-BLAST 5 HEAVY BAGS ONTO PORCHES!", 68, 0xd8e8f8, small=True)
        center_text("MISS A SHOT? HOP OUT & WADDLE IT OVER!", 78, 0xffb068, small=True)

        rect(28, 152, 264, 66, 0xe2101824)
        rect(28, 152, 264, 2, 0xffdf48)
        center_text("WASD/ARROWS: DRIVE   F/SPACE: EXIT VAN", 160, 0xffffff, small=True)
        center_text("Q / LEFT-CLICK: FIRE LEFT CANNON", 170, 0xffdf48, small=True)
        center_text("E / RIGHT-CLICK: FIRE RIGHT CANNON", 180, 0x46d2ff, small=True)
        pulse = (int(now * 3.0) % 2) == 0
        center_text("CLICK OR PRESS SPACE TO START", 194, 0x62f29c if pulse else 0x3ac272)
        if g.best_score > 0:
            center_text("BEST: " + str(g.best_score), 209, 0xffdf48, small=True)
        return

    # Top HUD bar
    rect(0, 0, 320, 18, 0xdc0c121e)
    rect(0, 18, 320, 1, 0x36506e)

    # Delivered counter
    shadow_text("PORCHES " + str(g.delivered_count) + "/5", 6, 3, 0x62f29c)

    # Countdown timer
    t_col = 0xffffff
    if g.time_left <= 10.0:
        t_col = 0xff4858 if (int(now * 6.0) % 2 == 0) else 0xffdf48
    elif g.time_left <= 20.0:
        t_col = 0xffdf48
    center_text(fmt_time(g.time_left) + "s", 3, t_col)

    # Ammo / bags left in van
    shadow_text("BAGS:", 228, 3, 0xd0dce8)
    for i in range(5):
        col = 0xe87c2c if i < g.van_ammo else 0x2c3644
        rect(266 + i * 9, 5, 7, 8, col)
        if i < g.van_ammo:
            rect(267 + i * 9, 6, 5, 2, 0xffdf48)

    # Bottom status & controls bar
    rect(0, 224, 320, 16, 0xdc0c121e)
    rect(0, 223, 320, 1, 0x36506e)
    if g.in_van:
        if g.van_ammo > 0:
            center_text("Q/LMB:FIRE L  E/RMB:FIRE R  F/SPC:EXIT VAN", 229, 0xd8e8f8, small=True)
        else:
            center_text("OUT OF BAGS! PRESS F/SPACE TO EXIT & FETCH MISSED BAG!", 229, 0xffdf48, small=True)
    else:
        if g.carrying is not None:
            center_text("CARRYING 40LB BAG! WADDLE TO A PORCH OR BACK TO VAN!", 229, 0xffb858, small=True)
        else:
            center_text("ON FOOT! WALK TO MISSED BAG OR PRESS F NEAR VAN", 229, 0x46d2ff, small=True)

    # Popups
    for p in g.popups:
        msg, px, py, col, age, life = p
        shadow_text(msg, px - len(msg) * 2.0, py, col, small=True)

    # Game Over / Victory overlay
    if g.state == "over":
        rect(0, 0, 320, 240, 0xa8080d16)
        rect(34, 34, 252, 166, 0xec101828)
        rect(34, 34, 252, 3, 0x62f29c if g.won else 0xff5262)
        rect(34, 198, 252, 2, 0x304864)

        if g.won:
            center_text("ROUTE COMPLETE!", 44, 0x62f29c)
        else:
            center_text("SHIFT OVER!", 44, 0xff626c)

        center_text("SCORE: " + str(g.score), 68, 0xffdf48)
        center_text("PORCHES: " + str(g.delivered_count) + " / 5", 90, 0xffffff, small=True)
        center_text("DRIVE-BY CANNON HITS: " + str(g.cannon_deliveries), 102, 0x46d2ff, small=True)
        center_text("ON-FOOT WADDLES: " + str(g.foot_deliveries), 114, 0xffb858 if g.foot_deliveries > 0 else 0x62f29c, small=True)
        center_text("TIME BONUS: +" + str(g.time_bonus), 128, 0xd8e8f8, small=True)
        acc_lbl = "ACCURACY BONUS: +" + str(g.acc_bonus) + (" (PERFECT!)" if (g.won and g.foot_deliveries == 0) else "")
        center_text(acc_lbl, 140, 0x62f29c if g.foot_deliveries == 0 else 0xd8e8f8, small=True)
        center_text("BEST: " + str(g.best_score), 156, 0xffdf48, small=True)

        if not challenge_mode():
            pulse = (int(now * 3.0) % 2) == 0
            center_text("CLICK OR SPACE TO PLAY AGAIN", 174, 0x62f29c if pulse else 0x3ac272)


def _draw():
    ox = (rnd(2.0) - 1.0) * g.shake * 5.0 if g.shake > 0.01 else 0.0
    oy = (rnd(2.0) - 1.0) * g.shake * 5.0 if g.shake > 0.01 else 0.0
    draw_world(ox, oy)
    draw_bags(ox, oy)
    draw_van(ox, oy)
    draw_player_foot(ox, oy)

    # Particles
    for p in g.fx:
        rect(int(p[0] + ox), int(p[1] + oy), p[7], p[7], p[4])

    draw_hud()
