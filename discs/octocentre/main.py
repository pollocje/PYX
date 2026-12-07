# OCTOCENTRE
# 8 ears, 1 arm, endless panicked callers!
#   Mouse:   Click a ringing ear to grab it, then click the right Dept
#   Keys:    1-8 grabs an ear; while holding an ear, 1-8 patches to Dept!
#            Space / Esc / Right-Click drops the held ear.
import math

DEPARTMENTS = [
    ("Billing",  "Brenda", 0x4ca6ff),
    ("Tech",     "Toby",   0x52e092),
    ("HR",       "Helen",  0xf47ec4),
    ("Legal",    "Larry",  0xffb848),
    ("Sales",    "Sam",    0xa678ff),
    ("Refunds",  "Rick",   0xff6b6b),
    ("Shipping", "Sharon", 0x48d8d8),
    ("CEO",      "Carl",   0xffe048),
]

CALLER_LINES = [
    (0, "Double charged again - Brenda"),
    (0, "Invoice is wrong - Brenda"),
    (1, "Printer caught fire - Toby"),
    (1, "Forgot my password - Toby"),
    (2, "Stolen lunch report - Helen"),
    (2, "Need dental form - Helen"),
    (3, "Slipped on soup - Larry"),
    (3, "Serving a subpoena - Larry"),
    (4, "Buying ten pallets - Sam"),
    (4, "Need bulk quote - Sam"),
    (5, "Box arrived empty - Rick"),
    (5, "Want money back - Rick"),
    (6, "Package in ocean - Sharon"),
    (6, "Wrong tracking code - Sharon"),
    (7, "Golf tee time - Carl"),
    (7, "Yacht is sinking - Carl"),
]

# 8 Ear Pod boxes: (x, y, w, h, side)  side: -1 left, +1 right
EAR_PODS = [
    (6,   25, 50, 34, -1),
    (6,   64, 50, 34, -1),
    (6,  103, 50, 34, -1),
    (6,  142, 50, 34, -1),
    (144, 25, 50, 34,  1),
    (144, 64, 50, 34,  1),
    (144,103, 50, 34,  1),
    (144,142, 50, 34,  1),
]

DEPT_X = 202
DEPT_W = 114
DEPT_Y0 = 30
DEPT_H = 18
DEPT_GAP = 2

MAX_DROPS = 3


class Obj:
    pass


g = Obj()
g.best_score = 0
g.best_calls = 0


def rint(n):
    if n <= 1:
        return 0
    v = int(rnd(n))
    return n - 1 if v >= n else v


def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def lerp(a, b, k):
    return a + (b - a) * k


def center_x(s, small=False):
    cw = 4 if small else 7
    return int(160 - (len(s) * cw) * 0.5)


def shadow_text(s, x, y, col, small=False):
    text(s, int(x) + 1, int(y) + 1, 0x0a0e16, small=small)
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


def draw_line(x0, y0, x1, y1, col, thick=2):
    dx = x1 - x0
    dy = y1 - y0
    steps = int(max(abs(dx), abs(dy)))
    if steps < 1:
        rect(int(x0), int(y0), thick, thick, col)
        return
    half = thick // 2
    for i in range(0, steps + 1, max(1, thick // 2)):
        u = i / steps
        px = int(x0 + dx * u) - half
        py = int(y0 + dy * u) - half
        rect(px, py, thick, thick, col)


def make_ear(idx):
    e = Obj()
    e.idx = idx
    e.active = False
    e.dept = 0
    e.line = ""
    e.patience = 1.0
    e.max_patience = 14.0
    e.flash = 0.0
    e.flash_col = 0x52e092
    return e


def _init():
    stop_sounds()
    g.state = "title"
    g.ears = [make_ear(i) for i in range(8)]
    g.held_ear = -1
    g.score = 0
    g.patched = 0
    g.streak = 0
    g.best_streak = 0
    g.drops = 0
    g.elapsed = 0.0
    g.spawn_timer = 0.5
    g.ring_cd = 0.0
    g.arm_x = 100.0
    g.arm_y = 142.0
    g.arm_target_x = 100.0
    g.arm_target_y = 142.0
    g.arm_snap_t = 0.0
    g.shake = 0.0
    g.dept_flash = [0.0] * 8
    g.dept_flash_col = [0x52e092] * 8
    g.hover_ear = -1
    g.hover_dept = -1
    g.popups = []
    g.over_t = 0.0
    g.last_line_i = -1
    g.face_mood = "ok"
    g.face_mood_t = 0.0
    music("bgm", 0.34)


def start_game():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "play"
    g.ears = [make_ear(i) for i in range(8)]
    g.held_ear = -1
    g.score = 0
    g.patched = 0
    g.streak = 0
    g.best_streak = 0
    g.drops = 0
    g.elapsed = 0.0
    g.spawn_timer = 0.25
    g.ring_cd = 0.0
    g.arm_x = 100.0
    g.arm_y = 142.0
    g.arm_target_x = 100.0
    g.arm_target_y = 142.0
    g.arm_snap_t = 0.0
    g.shake = 0.0
    g.dept_flash = [0.0] * 8
    g.popups = []
    g.last_line_i = -1
    g.face_mood = "ok"
    g.face_mood_t = 0.0
    sfx("pickup", 0.7)
    music("bgm", 0.42)


def add_popup(msg, x, y, col, life=0.95):
    g.popups.append([msg, float(x), float(y), col, 0.0, life])


def ear_center(idx):
    x, y, w, h, side = EAR_PODS[idx]
    return (x + w * 0.5, y + h * 0.5)


def active_count():
    n = 0
    for e in g.ears:
        if e.active:
            n += 1
    return n


def spawn_call():
    free = [e for e in g.ears if not e.active]
    if not free:
        return False
    ear = free[rint(len(free))]
    li = rint(len(CALLER_LINES))
    if li == g.last_line_i:
        li = (li + 1) % len(CALLER_LINES)
    g.last_line_i = li
    dept, line = CALLER_LINES[li]
    ear.active = True
    ear.dept = dept
    ear.line = line
    # Patience tightens gracefully as shift escalates
    pat = max(9.5, 16.5 - g.patched * 0.20)
    ear.max_patience = pat
    ear.patience = pat
    ear.flash = 0.25
    ear.flash_col = 0xffe048
    if g.ring_cd <= 0.0:
        sfx("ring", 0.60)
        g.ring_cd = 0.55
    return True


def grab_ear(idx):
    if idx < 0 or idx >= 8:
        return
    ear = g.ears[idx]
    if not ear.active:
        # Clicking an empty ear gently drops held ear or gives feedback
        if g.held_ear == idx:
            g.held_ear = -1
        return
    g.held_ear = idx
    cx, cy = ear_center(idx)
    g.arm_target_x = cx
    g.arm_target_y = cy
    g.arm_snap_t = 0.0
    sfx("pickup", 0.72)


def patch_to_dept(d_idx):
    if g.held_ear < 0 or d_idx < 0 or d_idx >= 8:
        return
    ear = g.ears[g.held_ear]
    if not ear.active:
        g.held_ear = -1
        return
    bx = DEPT_X + DEPT_W * 0.5
    by = DEPT_Y0 + d_idx * (DEPT_H + DEPT_GAP) + DEPT_H * 0.5
    # Snap our one arm briefly over to press the switchboard button!
    g.arm_target_x = DEPT_X + 6
    g.arm_target_y = by
    g.arm_snap_t = 0.20

    if ear.dept == d_idx:
        ratio = clamp(ear.patience / ear.max_patience, 0.0, 1.0)
        g.patched += 1
        g.streak += 1
        if g.streak > g.best_streak:
            g.best_streak = g.streak
        spd_bonus = int(ratio * 80.0)
        str_bonus = min(g.streak - 1, 6) * 20
        pts = 100 + spd_bonus + str_bonus
        g.score += pts
        ear.active = False
        ear.flash = 0.35
        ear.flash_col = 0x52e092
        g.dept_flash[d_idx] = 0.35
        g.dept_flash_col[d_idx] = 0x52e092
        g.held_ear = -1
        g.face_mood = "happy"
        g.face_mood_t = 0.45
        sfx("patch", 0.80)
        tag = "FAST! +" + str(pts) if ratio > 0.65 else "+" + str(pts)
        add_popup(tag, bx - 10, by - 6, 0x62f29c, 0.90)
    else:
        # Wrong department! Caller loses patience & yells!
        g.streak = 0
        ear.patience = max(0.0, ear.patience - ear.max_patience * 0.35)
        g.dept_flash[d_idx] = 0.35
        g.dept_flash_col[d_idx] = 0xff4858
        g.shake = 0.38
        g.face_mood = "panic"
        g.face_mood_t = 0.55
        sfx("wrong", 0.80)
        add_popup("WRONG DEPT!", bx - 14, by - 6, 0xff5a66, 0.85)


def finish_run():
    g.state = "over"
    g.over_t = t()
    if g.score > g.best_score:
        g.best_score = g.score
    if g.patched > g.best_calls:
        g.best_calls = g.patched
    music(None)
    sfx("gameover", 0.88)
    if challenge_mode():
        challenge_submit(g.score, str(g.patched) + " CALLS")


def ear_under_mouse(mx, my):
    for i, pod in enumerate(EAR_PODS):
        x, y, w, h, _ = pod
        if x <= mx <= x + w and y <= my <= y + h:
            return i
    return -1


def dept_under_mouse(mx, my):
    if mx < DEPT_X or mx > DEPT_X + DEPT_W:
        return -1
    for i in range(8):
        dy = DEPT_Y0 + i * (DEPT_H + DEPT_GAP)
        if dy <= my <= dy + DEPT_H:
            return i
    return -1


def _update():
    d = min(dt(), 0.05)
    g.shake = max(0.0, g.shake - d * 2.2)
    g.ring_cd = max(0.0, g.ring_cd - d)
    if g.face_mood_t > 0.0:
        g.face_mood_t = max(0.0, g.face_mood_t - d)
        if g.face_mood_t <= 0.0:
            g.face_mood = "ok"

    for i in range(8):
        if g.dept_flash[i] > 0.0:
            g.dept_flash[i] = max(0.0, g.dept_flash[i] - d)
        if g.ears[i].flash > 0.0:
            g.ears[i].flash = max(0.0, g.ears[i].flash - d)

    # Smooth one-arm reach animation
    if g.arm_snap_t > 0.0:
        g.arm_snap_t -= d
        if g.arm_snap_t <= 0.0:
            if g.held_ear >= 0 and g.ears[g.held_ear].active:
                g.arm_target_x, g.arm_target_y = ear_center(g.held_ear)
            else:
                g.arm_target_x, g.arm_target_y = 100.0, 146.0
    elif g.held_ear >= 0 and g.ears[g.held_ear].active:
        g.arm_target_x, g.arm_target_y = ear_center(g.held_ear)
    else:
        g.arm_target_x, g.arm_target_y = 100.0, 146.0

    g.arm_x = lerp(g.arm_x, g.arm_target_x, min(1.0, d * 18.0))
    g.arm_y = lerp(g.arm_y, g.arm_target_y, min(1.0, d * 18.0))

    # Popups
    alive = []
    for p in g.popups:
        p[4] += d
        p[2] -= d * 22.0
        if p[4] < p[5]:
            alive.append(p)
    g.popups = alive

    if g.state == "title":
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

    # Escalating call spawner (ramps smoothly up to all 8 ears!)
    max_simultaneous = min(8, 2 + g.patched // 3)
    spawn_interval = max(1.15, 3.30 - g.patched * 0.085)
    g.spawn_timer -= d
    cur_active = active_count()
    if cur_active == 0 and g.spawn_timer > 0.45:
        g.spawn_timer = 0.45
    if g.spawn_timer <= 0.0:
        if cur_active < max_simultaneous:
            spawn_call()
            # Occasional double-ring surge later in shift!
            if g.patched >= 8 and active_count() < max_simultaneous and rnd(1.0) < 0.30:
                spawn_call()
        g.spawn_timer = spawn_interval * (0.85 + rnd(0.30))

    # Drain patience on all active ears
    for e in g.ears:
        if not e.active:
            continue
        # Slightly slower drain on the ear you're currently listening to!
        rate = 0.85 if g.held_ear == e.idx else 1.0
        e.patience -= d * rate
        if e.patience <= 0.0:
            e.active = False
            e.flash = 0.45
            e.flash_col = 0xff4050
            if g.held_ear == e.idx:
                g.held_ear = -1
            g.drops += 1
            g.streak = 0
            g.shake = 0.55
            g.face_mood = "panic"
            g.face_mood_t = 0.70
            cx, cy = ear_center(e.idx)
            sfx("drop", 0.85)
            add_popup("DROPPED!", cx, cy - 8, 0xff4858, 1.0)
            if g.drops >= MAX_DROPS:
                finish_run()
                return

    # Input: Mouse + Keys 1-8
    mx, my = mouse_x(), mouse_y()
    g.hover_ear = ear_under_mouse(mx, my)
    g.hover_dept = dept_under_mouse(mx, my)

    if mouse_btnp(1) or keyp("escape") or keyp("space"):
        if g.held_ear >= 0:
            g.held_ear = -1
            sfx("pickup", 0.35)

    if mouse_btnp(0):
        if g.hover_ear >= 0:
            grab_ear(g.hover_ear)
        elif g.hover_dept >= 0 and g.held_ear >= 0:
            patch_to_dept(g.hover_dept)

    # Number keys 1..8: grab ear if none held; patch to dept if holding an ear!
    for k in range(8):
        if keyp(str(k + 1)):
            if g.held_ear < 0:
                grab_ear(k)
            else:
                patch_to_dept(k)
            break


# ============================================================================
# RENDERING: OCTO-EAR OPERATOR + 8 EAR LINES + SWITCHBOARD
# ============================================================================

def draw_operator(sx, sy):
    now = t()
    ox = 100 + sx
    oy = 96 + sy

    # Desk & cubicle backdrop
    rect(4, 22, 194, 164, 0x1a2434)
    rect(4, 152, 194, 34, 0x2a364a)
    rect(4, 152, 194, 2, 0x4a5e78)

    # Ear stalks branching out from operator's head to all 8 ear pods!
    for i, pod in enumerate(EAR_PODS):
        ex, ey, ew, eh, side = pod
        tx = (ex + ew) if side < 0 else ex
        ty = ey + eh // 2
        hx = ox - 12 if side < 0 else ox + 12
        hy = oy - 6 + (i % 4) * 5
        ear = g.ears[i]
        stalk_col = 0xf4b68c
        if ear.active and ear.patience / ear.max_patience < 0.30 and (int(now * 10.0) % 2 == 0):
            stalk_col = 0xff6e6e
        elif g.held_ear == i:
            stalk_col = 0xffd2a8
        draw_line(hx, hy, tx, ty, stalk_col, 4)
        draw_line(hx, hy + 1, tx, ty + 1, 0xd48e66, 2)

    # Operator Torso (office shirt + tie)
    rect(ox - 18, oy + 16, 36, 40, 0xdfe8f2)
    rect(ox - 4, oy + 18, 8, 22, 0xd43a4c)
    rect(ox - 18, oy + 16, 36, 3, 0xffffff)
    # Empty left sleeve pinned/short so it's hilariously obvious they only have ONE arm!
    rect(ox - 23, oy + 20, 6, 10, 0xc8d4e4)

    # Operator Head
    bob = int(math.sin(now * 4.5) * 1.2)
    fill_circle(ox, oy + bob, 17, 0xf4c29a)
    # Frazzled hair tufts
    rect(ox - 14, oy - 18 + bob, 28, 6, 0x4c3626)
    rect(ox - 8, oy - 22 + bob, 5, 5, 0x4c3626)
    rect(ox + 2, oy - 21 + bob, 6, 4, 0x4c3626)

    # Eyes & Stress Expressions
    act = active_count()
    stressed = (act >= 4 or g.face_mood == "panic")
    if g.face_mood == "happy":
        rect(ox - 9, oy - 2 + bob, 5, 2, 0x161c28)
        rect(ox + 4, oy - 2 + bob, 5, 2, 0x161c28)
        rect(ox - 5, oy + 6 + bob, 10, 3, 0xffffff)
    elif stressed:
        fill_circle(ox - 6, oy - 2 + bob, 4, 0xffffff)
        fill_circle(ox + 6, oy - 2 + bob, 4, 0xffffff)
        rect(ox - 6, oy - 2 + bob, 2, 2, 0x10141c)
        rect(ox + 6, oy - 2 + bob, 2, 2, 0x10141c)
        rect(ox - 5, oy + 6 + bob, 10, 5, 0x5c1c20)
        # Sweat drop!
        dy = int((now * 24.0) % 10)
        rect(ox + 15, oy - 12 + dy, 3, 4, 0x58ccff)
    else:
        fill_circle(ox - 6, oy - 2 + bob, 3, 0xffffff)
        fill_circle(ox + 6, oy - 2 + bob, 3, 0xffffff)
        rect(ox - 6, oy - 2 + bob, 2, 2, 0x10141c)
        rect(ox + 6, oy - 2 + bob, 2, 2, 0x10141c)
        rect(ox - 4, oy + 7 + bob, 8, 2, 0x7c3e2e)

    # Headset mic arc
    rect(ox - 16, oy + 4 + bob, 10, 2, 0x263242)
    fill_circle(ox - 5, oy + 6 + bob, 2, 0x38485c)

    # Label badge on desk
    text("1 ARM!", ox - 12, oy + 58, 0x8ea6c2, small=True)

    # The ONE Articulated Arm!
    sh_x = ox + 14
    sh_y = oy + 24
    hx = g.arm_x + sx
    hy = g.arm_y + sy
    # Elbow bends downward naturally
    el_x = (sh_x + hx) * 0.5
    el_y = (sh_y + hy) * 0.5 + 14.0
    draw_line(sh_x, sh_y, el_x, el_y, 0xd8e4f0, 6)
    draw_line(el_x, el_y, hx, hy, 0xf4c29a, 5)
    fill_circle(hx, hy, 5, 0xf4c29a)
    fill_circle(hx, hy, 3, 0xffd8b4)


def draw_ear_pods(sx, sy):
    now = t()
    for i, pod in enumerate(EAR_PODS):
        x, y, w, h, side = pod
        ear = g.ears[i]
        is_held = (g.held_ear == i)
        is_hov = (g.hover_ear == i)

        # Shake ringing ear pods!
        rx = x + sx
        ry = y + sy
        if ear.active and not is_held:
            rx += int(math.sin(now * 34.0 + i * 1.7) * 1.6)

        if ear.flash > 0.0:
            bg, bd = 0x243648, ear.flash_col
        elif is_held:
            bg, bd = 0x1d425c, 0x58e2ff
        elif ear.active:
            ratio = clamp(ear.patience / ear.max_patience, 0.0, 1.0)
            if ratio < 0.30:
                blink = (int(now * 10.0) % 2 == 0)
                bg, bd = (0x4e1a24, 0xff4858) if blink else (0x341620, 0xff8060)
            elif ratio < 0.60:
                bg, bd = 0x382c16, 0xffc044
            else:
                bg, bd = 0x1e342c, 0x62f29c
        elif is_hov:
            bg, bd = 0x243044, 0x567090
        else:
            bg, bd = 0x161f2e, 0x2c3c54

        draw_box(rx, ry, w, h, bg, bd)

        # Ear number badge
        bcol = 0x58e2ff if is_held else (0xffe048 if ear.active else 0x5a708c)
        rect(rx + 2, ry + 2, 11, 10, bcol)
        text(str(i + 1), rx + 5, ry + 4, 0x0c121c, small=True)

        if ear.active:
            # Tiny pixel phone handset icon
            pcol = 0x58e2ff if is_held else 0xffe048
            rect(rx + 16, ry + 4, 9, 3, pcol)
            rect(rx + 15, ry + 6, 3, 3, pcol)
            rect(rx + 23, ry + 6, 3, 3, pcol)
            status = "HELD" if is_held else "RING"
            scol = 0x58e2ff if is_held else 0xffffff
            text(status, rx + 29, ry + 4, scol, small=True)

            # Mini hint if held vs ringing
            if is_held:
                text("LISTEN", rx + 13, ry + 15, 0xa8ecff, small=True)
            else:
                # Show pulsing wave bars
                w_on = (int(now * 8.0 + i) % 2) == 0
                text("PICKUP!" if w_on else "CALLER!", rx + 11, ry + 15, 0xffe048, small=True)

            # Patience bar at bottom of ear pod
            ratio = clamp(ear.patience / ear.max_patience, 0.0, 1.0)
            rect(rx + 3, ry + h - 7, w - 6, 4, 0x0e1420)
            p_bar_col = 0x52e092 if ratio > 0.55 else (0xffc044 if ratio > 0.28 else 0xff4858)
            rect(rx + 3, ry + h - 7, int((w - 6) * ratio), 4, p_bar_col)
        else:
            text("IDLE", rx + 17, ry + 14, 0x465872, small=True)


def draw_dept_panel():
    ready_to_patch = (g.held_ear >= 0)
    hdr_col = 0xffe048 if ready_to_patch else 0x7a96b4
    hdr_txt = "PATCH TO DEPT [1-8]" if ready_to_patch else "DEPARTMENTS (1-8)"
    text(hdr_txt, DEPT_X + 2, 21, hdr_col, small=True)

    for i, dept in enumerate(DEPARTMENTS):
        dname, person, accent = dept
        dy = DEPT_Y0 + i * (DEPT_H + DEPT_GAP)
        is_hov = (g.hover_dept == i)
        if g.dept_flash[i] > 0.0:
            bg, bd = 0x26384c, g.dept_flash_col[i]
        elif ready_to_patch and is_hov:
            bg, bd = 0x26405e, 0xffe048
        elif ready_to_patch:
            bg, bd = 0x1c2c42, 0x4c688a
        else:
            bg, bd = 0x152030, 0x28384e

        draw_box(DEPT_X, dy, DEPT_W, DEPT_H, bg, bd)
        rect(DEPT_X + 1, dy + 1, 4, DEPT_H - 2, accent)
        # Number + Dept (Person)
        num_c = 0xffe048 if ready_to_patch else 0x6a809c
        text(str(i + 1), DEPT_X + 8, dy + 6, num_c, small=True)
        lbl = dname + " (" + person + ")"
        t_c = 0xffffff if ready_to_patch else 0x8ea4be
        text(lbl, DEPT_X + 16, dy + 6, t_c, small=True)


def draw_transcript_bar():
    draw_box(4, 190, 312, 46, 0x121a28, 0x58e2ff if g.held_ear >= 0 else 0x364a66)
    if g.held_ear >= 0 and g.ears[g.held_ear].active:
        e = g.ears[g.held_ear]
        ratio = clamp(e.patience / e.max_patience, 0.0, 1.0)
        text("EAR " + str(g.held_ear + 1) + " ON LINE:", 10, 195, 0x58e2ff, small=True)
        # Patience bar top-right of transcript box
        rect(170, 195, 138, 6, 0x0b101a)
        pcol = 0x52e092 if ratio > 0.55 else (0xffc044 if ratio > 0.28 else 0xff4858)
        rect(170, 195, int(138 * ratio), 6, pcol)

        # Big crisp caller quote (3 words + target person name!)
        q = '"' + e.line + '"'
        shadow_text(q, center_x(q), 206, 0xffffff)
        center_text("PRESS [1-8] OR CLICK MATCHING DEPARTMENT ON RIGHT!", 224, 0xffe048, small=True)
    else:
        waiting = active_count()
        if waiting > 0:
            center_text(str(waiting) + " CALLER(S) RINGING!", 199, 0xffe048)
            center_text("CLICK A RINGING EAR OR PRESS [1-8] TO PICK UP!", 218, 0x98b4d2, small=True)
        else:
            center_text("ALL LINES CLEAR... STAND BY", 206, 0x62f29c)


def _draw():
    cls(0x101724)
    now = t()
    sx = int((rnd(2.0) - 1.0) * g.shake * 4.5) if g.shake > 0.01 else 0
    sy = int((rnd(2.0) - 1.0) * g.shake * 3.5) if g.shake > 0.01 else 0

    if g.state == "title":
        draw_operator(0, 0)
        draw_ear_pods(0, 0)
        draw_dept_panel()
        rect(0, 0, 320, 240, 0xb80b101c)
        draw_box(22, 26, 276, 188, 0x152034, 0x58e2ff)
        center_text("OCTOCENTRE", 38, 0xffe048)
        center_text("8 EARS. 1 ARM. ZERO CHILL.", 58, 0x58e2ff, small=True)
        draw_box(36, 74, 248, 78, 0x1c2b42, 0x385272)
        center_text("1. CLICK A RINGING EAR (OR PRESS 1-8)", 84, 0xffffff, small=True)
        center_text("   TO HOLD THE PHONE WITH YOUR ONE ARM.", 95, 0xb8cee8, small=True)
        center_text("2. READ THE CALLER'S 3 WORDS + NAME.", 110, 0xffffff, small=True)
        center_text("3. CLICK THE RIGHT DEPT (OR PRESS 1-8)", 125, 0x62f29c, small=True)
        center_text("   BEFORE 3 CALLERS HANG UP!", 136, 0xff7882, small=True)
        pulse = (int(now * 3.0) % 2) == 0
        center_text("CLICK OR SPACE TO CLOCK IN", 168, 0x62f29c if pulse else 0x38b470)
        if g.best_score > 0:
            center_text("BEST: " + str(g.best_score) + " (" + str(g.best_calls) + " CALLS)", 192, 0xffe048, small=True)
        return

    # Top HUD bar
    rect(0, 0, 320, 19, 0x162236)
    rect(0, 18, 320, 1, 0x385478)
    shadow_text("OCTOCENTRE", 6, 3, 0x58e2ff)

    # Calls & Streak
    c_txt = "CALLS:" + str(g.patched)
    text(c_txt, 92, 6, 0xc8daf0, small=True)
    if g.streak >= 2:
        text("x" + str(g.streak), 134, 6, 0x62f29c, small=True)

    # 3 Lives (Dropped Call strikes)
    text("DROPS:", 162, 6, 0x9ab0c8, small=True)
    for k in range(MAX_DROPS):
        lx = 190 + k * 12
        dropped = (k < g.drops)
        draw_box(lx, 4, 10, 10, 0x481620 if dropped else 0x1c342a, 0xff4858 if dropped else 0x52e092)
        text("X" if dropped else "O", lx + 3, 6, 0xff5a66 if dropped else 0x52e092, small=True)

    # Score right-aligned
    sc_txt = str(g.score)
    shadow_text(sc_txt, 314 - len(sc_txt) * 7, 3, 0xffe048)

    # Main game view
    draw_operator(sx, sy)
    draw_ear_pods(sx, sy)
    draw_dept_panel()
    draw_transcript_bar()

    # Floating popups
    for pop in g.popups:
        msg, px, py, col, age, life = pop
        shadow_text(msg, int(px - len(msg) * 3.5), int(py), col)

    # Game Over Overlay
    if g.state == "over":
        rect(0, 0, 320, 240, 0xc40a0e18)
        draw_box(34, 34, 252, 172, 0x162234, 0xff5a68)
        center_text("3 CALLS DROPPED!", 46, 0xff5a68)
        center_text("SHIFT TERMINATED", 64, 0xffaa48, small=True)
        center_text("FINAL SCORE: " + str(g.score), 86, 0xffe048)
        center_text("CALLS PATCHED: " + str(g.patched), 108, 0x62f29c)
        center_text("BEST STREAK: x" + str(g.best_streak), 126, 0x58e2ff)
        mins = int(g.elapsed) // 60
        secs = int(g.elapsed) % 60
        sec_s = ("0" + str(secs)) if secs < 10 else str(secs)
        center_text("SHIFT TIME: " + str(mins) + ":" + sec_s, 144, 0xc8daf0, small=True)
        if not challenge_mode():
            pulse = (int(now * 3.0) % 2) == 0
            center_text("CLICK OR SPACE TO RETRY", 174, 0x62f29c if pulse else 0x38b470)
