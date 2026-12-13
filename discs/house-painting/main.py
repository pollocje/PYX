# HANG THE PAINTING
# Hammer the nail straight, hang the frame, and balance it level for 2 seconds!
#   Phase 1 (Hammer):  Click or SPACE when cursor hits the GREEN center zone
#   Phase 2 (Level):   A/D, Arrows, or Mouse Drag to balance inside GREEN for 2.0s
import math
from pyx_ui import ui_verb_flash
from pyx_score import fmt_detail

TIME_LIMIT = 35.0
HOLD_TARGET = 2.0
LEVEL_TOL = 2.6     # degrees from 0.0 considered level
SPEED_TOL = 14.0    # max deg/s while counting as steady

PIVOT_X = 160.0
PIVOT_Y = 76.0


class Obj:
    pass


g = Obj()
g.best_score = 0
g.best_time = 999.0


# ============================================================================
# HELPERS & 2D ROTATED PIXEL DRAWING
# ============================================================================

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def rint(n):
    if n <= 1:
        return 0
    v = int(rnd(n))
    return n - 1 if v >= n else v


def fmt_time(sec):
    s = max(0.0, sec)
    tenths = int(round(s * 10.0))
    return str(tenths // 10) + "." + str(tenths % 10)


def fmt_deg(deg):
    sign = "+" if deg >= 0.05 else ("-" if deg <= -0.05 else " ")
    v = abs(deg)
    tenths = int(round(v * 10.0))
    return sign + str(tenths // 10) + "." + str(tenths % 10)


def center_x(s, small=False):
    cw = 4.0 if small else 7.0
    return int(160.0 - len(s) * cw * 0.5)


def shadow_text(s, x, y, col, small=False):
    text(s, int(x) + 1, int(y) + 1, 0x0a0d14, small=small)
    text(s, int(x), int(y), col, small=small)


def center_text(s, y, col, small=False):
    shadow_text(s, center_x(s, small), y, col, small=small)


def draw_outline(x, y, w, h, col, thick=1):
    x, y, w, h, thick = int(x), int(y), int(w), int(h), int(thick)
    rect(x, y, w, thick, col)
    rect(x, y + h - thick, w, thick, col)
    rect(x, y, thick, h, col)
    rect(x + w - thick, y, thick, h, col)


def draw_circle(cx, cy, r, col):
    cx, cy, r = int(cx), int(cy), int(r)
    if r <= 0:
        return
    r2 = r * r
    for dy in range(-r, r + 1):
        dx = int(math.sqrt(max(0, r2 - dy * dy)))
        if dx >= 0:
            rect(cx - dx, cy + dy, dx * 2 + 1, 1, col)


def draw_line(x0, y0, x1, y1, col, thick=2):
    dx = x1 - x0
    dy = y1 - y0
    steps = int(max(abs(dx), abs(dy)))
    if steps < 1:
        rect(int(x0), int(y0), thick, thick, col)
        return
    step_inc = max(1, thick)
    n = max(1, steps // step_inc)
    for i in range(n + 1):
        u = i / float(n)
        px = int(x0 + dx * u - thick * 0.5)
        py = int(y0 + dy * u - thick * 0.5)
        rect(px, py, thick, thick, col)


def rot_pt(px, py, lx, ly, ca, sa):
    # Rotate local (lx, ly) around pivot (px, py) by angle (cos=ca, sin=sa)
    return (px + lx * ca - ly * sa, py + lx * sa + ly * ca)


def draw_rot_rect(px, py, x0, y0, x1, y1, ca, sa, col, step=2):
    # Rasterize a convex rotated rectangle around (px, py) via fast horizontal scanlines
    c0 = rot_pt(px, py, x0, y0, ca, sa)
    c1 = rot_pt(px, py, x1, y0, ca, sa)
    c2 = rot_pt(px, py, x1, y1, ca, sa)
    c3 = rot_pt(px, py, x0, y1, ca, sa)
    verts = (c0, c1, c2, c3)
    ymin = int(math.floor(min(c0[1], c1[1], c2[1], c3[1])))
    ymax = int(math.ceil(max(c0[1], c1[1], c2[1], c3[1])))
    if ymin < 0:
        ymin = 0
    if ymax > 239:
        ymax = 239
    edges = ((c0, c1), (c1, c2), (c2, c3), (c3, c0))
    for sy in range(ymin, ymax + 1, step):
        fy = sy + 0.5
        xl = 9999.0
        xr = -9999.0
        for a, b in edges:
            ay, by = a[1], b[1]
            if (ay <= fy < by) or (by <= fy < ay):
                t_e = (fy - ay) / (by - ay)
                ix = a[0] + (b[0] - a[0]) * t_e
                if ix < xl:
                    xl = ix
                if ix > xr:
                    xr = ix
        if xr >= xl:
            ix0 = int(xl)
            iw = int(xr - xl) + 1
            if iw > 0:
                rect(ix0, sy, iw, step, col)


# ============================================================================
# LIFECYCLE & GAME STATE
# ============================================================================

def add_popup(msg, sx, sy, col, life=0.95):
    g.popups.append([msg, float(sx), float(sy), col, 0.0, life])


def add_sparks(sx, sy, col, count=10):
    for _ in range(count):
        ang = rnd(6.283)
        spd = 26.0 + rnd(76.0)
        g.sparks.append([
            float(sx), float(sy),
            math.cos(ang) * spd, math.sin(ang) * spd - 24.0,
            col, 0.0, 0.25 + rnd(0.28),
        ])


def reset_run_vars():
    g.elapsed = 0.0
    g.phase = "hammer"       # "hammer" -> "hang" -> "balance"
    g.nail_depth = 0.0       # 0.0 to 100.0
    g.nail_bend = 0.0        # degrees (-24 .. +24)
    g.hits = 0
    g.meter_pos = -0.85      # -1.0 .. +1.0
    g.meter_dir = 1.0
    g.meter_spd = 1.95
    g.hammer_anim = 0.0      # >0 during swing animation
    g.hammer_cd = 0.0

    g.hang_t = 0.0
    g.art_idx = rint(3)      # 0=house, 1=sailboat, 2=cat

    # Balance phase physics
    g.angle = (15.0 + rnd(7.0)) * (1.0 if rnd(1.0) > 0.5 else -1.0)
    g.ang_vel = 0.0
    g.hold_t = 0.0
    g.hold_err_sum = 0.0
    g.hold_time_sum = 0.0
    g.next_tick_mark = 0.4
    g.is_level_now = False
    g.prev_mx = mouse_x()

    g.score = 0
    g.speed_bonus = 0
    g.nail_bonus = 0
    g.acc_bonus = 0
    g.avg_err = 0.0
    g.shake = 0.0
    g.flash_col = 0
    g.flash_t = 0.0
    g.won = False
    g.over_t = 0.0
    g.popups = []
    g.sparks = []


def _init():
    stop_sounds()
    g.state = "title"
    g.verb_t = 0.0
    reset_run_vars()
    if challenge_mode():
        start_game()
        g.state = "verb"
        g.verb_t = 0.0


def start_game():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "play"
    reset_run_vars()
    g.prev_mx = mouse_x()


def strike_nail():
    if g.hammer_cd > 0.0:
        return
    g.hits += 1
    g.hammer_anim = 0.24
    g.hammer_cd = 0.22
    err = abs(g.meter_pos)
    sign = 1.0 if g.meter_pos >= 0.0 else -1.0

    if err <= 0.16:
        # Clean bullseye strike!
        g.nail_depth = min(100.0, g.nail_depth + 35.0)
        g.nail_bend *= 0.65
        g.shake = 0.16
        g.flash_col = 0x62f29c
        g.flash_t = 0.14
        sfx("hammer_ok", 0.9)
        add_sparks(PIVOT_X, PIVOT_Y, 0xffe45c, 14)
        add_popup("CLEAN HIT!", PIVOT_X, PIVOT_Y - 18, 0x62f29c, 0.85)
    elif err <= 0.38:
        # Decent strike
        g.nail_depth = min(100.0, g.nail_depth + 24.0)
        g.nail_bend = clamp(g.nail_bend + sign * 3.5, -22.0, 22.0)
        g.shake = 0.22
        sfx("hammer_ok", 0.65)
        add_sparks(PIVOT_X, PIVOT_Y, 0xfff0b0, 8)
        add_popup("OKAY!", PIVOT_X, PIVOT_Y - 18, 0xffe058, 0.8)
    else:
        # Glancing blow: bends nail!
        g.nail_depth = min(100.0, g.nail_depth + 13.0)
        g.nail_bend = clamp(g.nail_bend + sign * 9.5, -22.0, 22.0)
        g.shake = 0.42
        g.flash_col = 0xff5a66
        g.flash_t = 0.20
        sfx("hammer_bad", 0.9)
        add_sparks(PIVOT_X, PIVOT_Y, 0xe8e2d8, 12)
        add_popup("BENT NAIL!", PIVOT_X, PIVOT_Y - 18, 0xff5a66, 0.9)

    g.meter_spd = min(2.9, g.meter_spd + 0.18)

    if g.nail_depth >= 100.0:
        g.phase = "hang"
        g.hang_t = 0.0
        sfx("hang", 0.85)
        add_popup("HANGING FRAME!", PIVOT_X, PIVOT_Y - 26, 0x46c8ff, 0.8)


def finish_run(won):
    if g.state == "over":
        return
    g.state = "over"
    g.won = won
    g.over_t = t()
    if won:
        g.avg_err = g.hold_err_sum / max(0.01, g.hold_time_sum)
        g.speed_bonus = int(clamp((30.0 - g.elapsed) * 90.0, 0.0, 2400.0))
        g.nail_bonus = int(clamp(600.0 - abs(g.nail_bend) * 24.0, 0.0, 600.0))
        g.acc_bonus = int(clamp(1200.0 - g.avg_err * 420.0, 200.0, 1200.0))
        g.score = int(clamp(1800 + g.speed_bonus + g.nail_bonus + g.acc_bonus, 0, 6000))
        if g.score > g.best_score:
            g.best_score = g.score
        if g.elapsed < g.best_time:
            g.best_time = g.elapsed
        g.flash_col = 0x62f29c
        g.flash_t = 0.45
        add_sparks(PIVOT_X - 50, PIVOT_Y + 42, 0xffe45c, 12)
        add_sparks(PIVOT_X + 50, PIVOT_Y + 42, 0x62f29c, 12)
        sfx("win", 0.92)
        if challenge_mode():
            challenge_submit(g.score, fmt_detail(fmt_time(g.elapsed) + "S"))
    else:
        g.score = int(clamp(g.nail_depth * 6.0 + (g.hold_t / HOLD_TARGET) * 800.0, 0, 1600))
        sfx("fail", 0.85)
        if challenge_mode():
            challenge_submit(g.score, fmt_detail("CROOKED!"))


def _update():
    d = min(dt(), 0.05)
    g.shake = max(0.0, g.shake - d * 2.5)
    g.flash_t = max(0.0, g.flash_t - d)
    g.hammer_anim = max(0.0, g.hammer_anim - d)
    g.hammer_cd = max(0.0, g.hammer_cd - d)

    # Update popups & sparks
    alive_p = []
    for p in g.popups:
        p[4] += d
        p[2] -= d * 22.0
        if p[4] < p[5]:
            alive_p.append(p)
    g.popups = alive_p

    alive_s = []
    for sp in g.sparks:
        sp[5] += d
        sp[0] += sp[2] * d
        sp[1] += sp[3] * d
        sp[3] += 150.0 * d
        if sp[5] < sp[6]:
            alive_s.append(sp)
    g.sparks = alive_s

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "play"
        return

    if g.state == "title":
        # Gentle idle sway of demo frame behind title
        g.angle = math.sin(t() * 1.6) * 9.0
        if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
            start_game()
        return

    if g.state == "over":
        if not challenge_mode() and t() - g.over_t > 0.55:
            if btnp(4) or keyp("enter") or keyp("space") or keyp("r") or mouse_btnp(0):
                start_game()
        return

    if not challenge_mode() and keyp("r"):
        start_game()
        return

    g.elapsed += d
    if g.elapsed >= TIME_LIMIT:
        g.elapsed = TIME_LIMIT
        finish_run(False)
        return

    if g.phase == "hammer":
        # Oscillate strike meter
        g.meter_pos += g.meter_dir * g.meter_spd * d
        if g.meter_pos >= 1.0:
            g.meter_pos = 1.0
            g.meter_dir = -1.0
        elif g.meter_pos <= -1.0:
            g.meter_pos = -1.0
            g.meter_dir = 1.0

        if btnp(4) or keyp("space") or keyp("enter") or mouse_btnp(0):
            strike_nail()

    elif g.phase == "hang":
        g.hang_t += d
        if g.hang_t >= 0.48:
            g.phase = "balance"
            g.prev_mx = mouse_x()
            # Slightly bigger wobble if nail was bent!
            g.ang_vel = g.nail_bend * 1.1

    elif g.phase == "balance":
        # Keyboard torque: A/Left tilts CCW (-), D/Right tilts CW (+)
        torque = 0.0
        if btn(0) or key("a") or key("left"):
            torque -= 78.0
        if btn(1) or key("d") or key("right"):
            torque += 78.0

        # Mouse nudge: smooth horizontal mouse motion or click-drag tilts the frame
        mx = mouse_x()
        mdx = mx - g.prev_mx
        g.prev_mx = mx
        if mouse_btn(0):
            if abs(mdx) > 0.15:
                torque += clamp(mdx * 38.0, -145.0, 145.0)
            else:
                # Holding click on left or right side of painting gently pushes that edge!
                if mx < PIVOT_X - 10.0:
                    torque -= 52.0
                elif mx > PIVOT_X + 10.0:
                    torque += 52.0
        elif abs(mdx) > 0.4:
            # Gentle mouse hover-nudge when moving cursor across the painting
            torque += clamp(mdx * 18.0, -70.0, 70.0)

        # Playful painting wire physics:
        #  - Crooked nail creates a slight pull toward the bend side
        #  - Gentle unstable drift makes holding exact 0.0 deg feel like balancing a real stubborn frame!
        bias = g.nail_bend * 1.15
        sway = math.sin(g.elapsed * 2.35) * 4.5 + math.sin(g.elapsed * 4.1) * 2.2
        # Mild pendulum pull away from perfect balance if tilted past 2 deg (like an off-center wire hook)
        wire_slip = clamp(g.angle * 0.42, -9.0, 9.0)

        g.ang_vel += (torque + bias + sway + wire_slip) * d
        g.ang_vel *= max(0.0, 1.0 - 2.9 * d)
        g.ang_vel = clamp(g.ang_vel, -75.0, 75.0)
        g.angle += g.ang_vel * d
        if g.angle < -30.0:
            g.angle = -30.0
            g.ang_vel = abs(g.ang_vel) * 0.35
        elif g.angle > 30.0:
            g.angle = 30.0
            g.ang_vel = -abs(g.ang_vel) * 0.35

        # Check green level zone!
        if abs(g.angle) <= LEVEL_TOL and abs(g.ang_vel) <= SPEED_TOL:
            g.is_level_now = True
            g.hold_t += d
            g.hold_err_sum += abs(g.angle) * d
            g.hold_time_sum += d
            if g.hold_t >= g.next_tick_mark and g.hold_t < HOLD_TARGET:
                g.next_tick_mark += 0.4
                sfx("tick", 0.55)
            if g.hold_t >= HOLD_TARGET:
                g.hold_t = HOLD_TARGET
                finish_run(True)
        else:
            g.is_level_now = False
            g.hold_t = max(0.0, g.hold_t - d * 0.72)
            g.next_tick_mark = max(0.4, math.floor(g.hold_t / 0.4) * 0.4 + 0.4)


# ============================================================================
# RENDERING
# ============================================================================

def draw_wall_backdrop(ox, oy):
    # Warm pastel striped living-room wallpaper
    cls(0xd8cfb8)
    for sx in range(0, 320, 20):
        col = 0xe2dac6 if ((sx // 20) % 2 == 0) else 0xd4cab0
        rect(sx + ox, 20 + oy, 20, 184, col)
    # Subtle vintage diamond motifs on wallpaper
    for sx in range(10, 320, 40):
        for sy in range(44, 188, 36):
            rect(sx + ox, sy + oy, 2, 2, 0xc2b698)
            rect(sx - 1 + ox, sy + 1 + oy, 4, 1, 0xc2b698)
    # Top crown molding & bottom wooden wainscoting
    rect(ox, 20 + oy, 320, 6, 0xf2ece0)
    rect(ox, 26 + oy, 320, 2, 0xb8aa8e)
    rect(ox, 204 + oy, 320, 4, 0x8a5e36)
    rect(ox, 208 + oy, 320, 32, 0x6b4524)
    for wx in range(12, 320, 48):
        draw_outline(wx + ox, 213 + oy, 38, 22, 0x56361a, 1)


def draw_nail_and_hammer(ox, oy):
    px = int(PIVOT_X) + ox
    py = int(PIVOT_Y) + oy

    # Faint pencil cross-mark on wall
    rect(px - 10, py, 21, 1, 0x8e8470)
    rect(px, py - 10, 1, 21, 0x8e8470)
    draw_circle(px, py, 3, 0x423a32)

    # Front-view nail protruding toward camera (shrinks as driven in, offsets with bend!)
    stick_out = (1.0 - g.nail_depth / 100.0) * 18.0
    bend_dx = math.sin(math.radians(g.nail_bend)) * (8.0 + stick_out * 0.7)
    head_x = int(px + bend_dx)
    head_y = int(py + stick_out * 0.55)

    # Nail shadow on wall
    draw_line(px + 2, py + 2, head_x + 5, head_y + 6, 0x9c927e, 3)
    # Steel shaft
    draw_line(px, py, head_x, head_y, 0x7c8696, 4)
    draw_line(px, py - 1, head_x, head_y - 1, 0xc8d4e4, 2)
    # Round steel nail head
    draw_circle(head_x, head_y, 7, 0x48505e)
    draw_circle(head_x, head_y, 5, 0xaab6c8)
    draw_circle(head_x - 1, head_y - 1, 2, 0xeef4ff)

    # Animated Claw Hammer on the right!
    if g.hammer_anim > 0.0:
        # Swing arc from pulled-back down onto the nail head
        u = 1.0 - (g.hammer_anim / 0.24)
        ang = -0.95 + u * 1.15 if u < 0.45 else 0.20 - (u - 0.45) * 1.1
    else:
        # Ready hover bob
        ang = -0.78 + math.sin(t() * 3.5) * 0.06
    ca = math.cos(ang)
    sa = math.sin(ang)
    hx = head_x + 42
    hy = head_y + 38
    # Wooden handle
    draw_rot_rect(hx, hy, -6, -42, 6, 12, ca, sa, 0x8a5428, 2)
    draw_rot_rect(hx, hy, -3, -40, 2, 10, ca, sa, 0xb87a40, 2)
    # Steel hammer head & claw
    draw_rot_rect(hx, hy, -26, -50, 18, -36, ca, sa, 0x4c5666, 2)
    draw_rot_rect(hx, hy, -24, -48, 14, -40, ca, sa, 0x8e9cb0, 2)

    # Right-side Drywall Depth Cutaway Widget
    wx, wy, ww, wh = 242, 34, 70, 96
    rect(wx, wy, ww, wh, 0x132032)
    draw_outline(wx, wy, ww, wh, 0x46c8ff, 1)
    text("SIDE VIEW", wx + 17, wy + 5, 0x9ec8e8, small=True)
    # Drywall slab on left side of cutaway
    rect(wx + 8, wy + 18, 22, 64, 0xc8beaa)
    rect(wx + 28, wy + 18, 3, 64, 0xf2ece0)
    # Side-profile nail going into wall
    drive_px = int((g.nail_depth / 100.0) * 22.0)
    tip_x = wx + 32 - drive_px
    tail_x = tip_x + 26
    ny = wy + 50
    bend_dy = int(math.sin(math.radians(g.nail_bend)) * 12.0)
    draw_line(tip_x, ny, tail_x, ny + bend_dy, 0xc8d4e4, 3)
    rect(tail_x - 1, ny + bend_dy - 5, 4, 11, 0x8e9cb0)
    # Depth % readout
    pct_s = str(int(g.nail_depth)) + "% IN"
    text(pct_s, wx + int(35 - len(pct_s) * 2), wy + 86, 0xffe058, small=True)

    # Bottom Hammer Strike Timing Bar
    bx, by, bw, bh = 48, 162, 224, 24
    rect(bx - 4, by - 16, bw + 8, bh + 28, 0xcc0d1422)
    draw_outline(bx - 4, by - 16, bw + 8, bh + 28, 0x3b5476, 1)
    center_text("STRIKE WHEN IN GREEN!", by - 12, 0xffe058, small=True)

    # Color zones (Red -> Yellow -> Green center -> Yellow -> Red)
    rect(bx, by, bw, bh, 0xc83e4c)
    yw = int(bw * 0.38)
    rect(bx + bw // 2 - yw, by, yw * 2, bh, 0xe8b838)
    gw = int(bw * 0.16)
    rect(bx + bw // 2 - gw, by, gw * 2, bh, 0x42d87c)
    # Center bullseye line
    rect(bx + bw // 2, by - 2, 2, bh + 4, 0xffffff)

    # Moving strike needle
    cx = int(bx + (g.meter_pos + 1.0) * 0.5 * bw)
    rect(cx - 3, by - 3, 6, bh + 6, 0x0a0d14)
    rect(cx - 2, by - 2, 4, bh + 4, 0xffffff)

    text("CLICK OR SPACE TO HAMMER!", center_x("CLICK OR SPACE TO HAMMER!", True), by + bh + 4, 0xc8daf0, small=True)


def draw_rotated_painting(ox, oy, drop_y=0.0):
    px = PIVOT_X + ox
    py = PIVOT_Y + oy + drop_y
    rad = math.radians(g.angle)
    ca = math.cos(rad)
    sa = math.sin(rad)

    # Hanging wire triangle from nail to top corners of frame
    tl = rot_pt(px, py, -40, 14, ca, sa)
    tr = rot_pt(px, py, 40, 14, ca, sa)
    draw_line(px, py, tl[0], tl[1], 0x524c44, 1)
    draw_line(px, py, tr[0], tr[1], 0x524c44, 1)

    # Drop shadow behind painting
    draw_rot_rect(px + 4, py + 5, -56, 14, 56, 94, ca, sa, 0x55221c14, 3)

    # Outer ornate golden frame + green glow border when level!
    if g.phase == "balance" and g.is_level_now:
        draw_rot_rect(px, py, -59, 11, 59, 97, ca, sa, 0x62f29c, 2)
    draw_rot_rect(px, py, -56, 14, 56, 94, ca, sa, 0x9c6e22, 2)
    draw_rot_rect(px, py, -52, 18, 52, 90, ca, sa, 0xe8b842, 2)
    draw_rot_rect(px, py, -48, 22, 48, 86, ca, sa, 0xb8842a, 2)
    # Cream mat border
    draw_rot_rect(px, py, -45, 25, 45, 83, ca, sa, 0xf6f0e2, 2)

    # Artwork canvas inside the frame (3 charming retro paintings!)
    if g.art_idx == 0:
        # Tiny Red House on a Sunny Green Hill
        draw_rot_rect(px, py, -40, 29, 40, 61, ca, sa, 0x74c6f2, 2)   # sky
        draw_rot_rect(px, py, 16, 33, 30, 46, ca, sa, 0xffe45c, 2)    # sun
        draw_rot_rect(px, py, -40, 58, 40, 79, ca, sa, 0x4eb856, 2)   # hill
        draw_rot_rect(px, py, -16, 46, 12, 68, ca, sa, 0xd84646, 2)   # house wall
        draw_rot_rect(px, py, -20, 39, 16, 47, ca, sa, 0x6e3a20, 2)   # roof
        draw_rot_rect(px, py, -5, 56, 4, 68, ca, sa, 0x4a2a14, 2)     # door
        draw_rot_rect(px, py, -13, 52, -7, 58, ca, sa, 0xfff0a0, 2)   # window
    elif g.art_idx == 1:
        # Sailboat on Sunset Sea
        draw_rot_rect(px, py, -40, 29, 40, 58, ca, sa, 0xff9e64, 2)   # sunset sky
        draw_rot_rect(px, py, -32, 34, -18, 47, ca, sa, 0xffe878, 2)  # sun
        draw_rot_rect(px, py, -40, 58, 40, 79, ca, sa, 0x2674b8, 2)   # ocean
        draw_rot_rect(px, py, -18, 56, 20, 65, ca, sa, 0x7c4624, 2)   # boat hull
        draw_rot_rect(px, py, -2, 34, 2, 57, ca, sa, 0x4e2e16, 2)     # mast
        draw_rot_rect(px, py, 2, 36, 18, 54, ca, sa, 0xffffff, 2)     # main sail
        draw_rot_rect(px, py, -14, 42, -3, 54, ca, sa, 0xfff2cc, 2)   # jib sail
    else:
        # Quirky Orange Cat Portrait
        draw_rot_rect(px, py, -40, 29, 40, 79, ca, sa, 0x3b5878, 2)   # velvet backdrop
        draw_rot_rect(px, py, -18, 42, 18, 72, ca, sa, 0xe88a38, 2)   # cat head
        draw_rot_rect(px, py, -18, 33, -8, 44, ca, sa, 0xe88a38, 2)   # left ear
        draw_rot_rect(px, py, 8, 33, 18, 44, ca, sa, 0xe88a38, 2)     # right ear
        draw_rot_rect(px, py, -11, 51, -5, 57, ca, sa, 0x62f29c, 2)   # left eye
        draw_rot_rect(px, py, 5, 51, 11, 57, ca, sa, 0x62f29c, 2)     # right eye
        draw_rot_rect(px, py, -3, 60, 3, 64, ca, sa, 0xff8aa8, 2)     # nose
        draw_rot_rect(px, py, -14, 67, 14, 79, ca, sa, 0xf2a65a, 2)   # chest

    # Nail head visible at top pivot
    draw_circle(int(px), int(py), 4, 0x525c6c)
    draw_circle(int(px), int(py), 2, 0xd8e2f0)


def draw_spirit_level():
    # Carpenter's yellow spirit level mounted directly above the painting!
    lx, ly, lw, lh = 76, 30, 168, 22
    rect(lx, ly, lw, lh, 0xc89a1e)
    rect(lx + 2, ly + 2, lw - 4, lh - 4, 0xf2c836)
    draw_outline(lx, ly, lw, lh, 0x5c420a, 1)

    # Glass vial window in center
    vx, vy, vw, vh = lx + 30, ly + 4, lw - 60, lh - 8
    rect(vx, vy, vw, vh, 0x1c3424)
    # Green safe zone inside glass vial matching LEVEL_TOL
    gw = max(14, int((LEVEL_TOL / 26.0) * vw))
    rect(vx + vw // 2 - gw, vy + 1, gw * 2, vh - 2, 0x266e3c)

    # Air bubble slides with angle!
    u = clamp(g.angle / 26.0, -0.92, 0.92)
    bx = int(vx + vw * 0.5 + u * (vw * 0.44))
    b_col = 0x86ffa8 if g.is_level_now else 0xd6ff78
    rect(bx - 7, vy + 2, 14, vh - 4, b_col)
    rect(bx - 5, vy + 3, 10, 3, 0xffffff)

    # Crisp black center tolerance markers on glass
    rect(vx + vw // 2 - gw, vy, 1, vh, 0x0a0d14)
    rect(vx + vw // 2 + gw, vy, 1, vh, 0x0a0d14)
    rect(vx + vw // 2, vy - 1, 1, vh + 2, 0xffffff)

    # Angle readout pill to right of level
    ang_s = fmt_deg(g.angle) + " DEG"
    a_col = 0x62f29c if g.is_level_now else 0xffe058
    rect(250, 33, 62, 16, 0xcc0d1422)
    text(ang_s, 255, 38, a_col, small=True)

    # Bottom 2.0-second Hold Stability Meter
    hx, hy, hw, hh = 56, 192, 208, 16
    rect(hx - 6, hy - 14, hw + 12, hh + 30, 0xd40d1422)
    draw_outline(hx - 6, hy - 14, hw + 12, hh + 30, 0x62f29c if g.is_level_now else 0x3b5476, 1)
    hdr = "HOLDING LEVEL! " + fmt_time(g.hold_t) + " / 2.0s" if g.is_level_now else "BALANCE INTO GREEN FOR 2.0s"
    center_text(hdr, hy - 10, 0x62f29c if g.is_level_now else 0xffe058, small=True)

    rect(hx, hy, hw, hh, 0x162234)
    frac = clamp(g.hold_t / HOLD_TARGET, 0.0, 1.0)
    fill_w = int(hw * frac)
    if fill_w > 0:
        rect(hx, hy, fill_w, hh, 0x42e082 if g.is_level_now else 0x3a9862)
        rect(hx, hy + 2, fill_w, 3, 0x9effc0)
    draw_outline(hx, hy, hw, hh, 0x527298, 1)

    center_text("A/D, ARROWS, OR DRAG MOUSE TO TILT", hy + hh + 5, 0xc8daf0, small=True)


def draw_hud():
    now = t()

    if g.flash_t > 0.0:
        draw_outline(0, 0, 320, 240, g.flash_col, 4)

    # Top HUD Bar
    rect(0, 0, 320, 20, 0x0d1320)
    rect(0, 19, 320, 1, 0x304868)
    ph_lbl = "1/2 HAMMER" if g.phase == "hammer" else "2/2 LEVEL"
    shadow_text(ph_lbl, 8, 4, 0x46c8ff)

    rem = max(0.0, TIME_LIMIT - g.elapsed)
    t_col = 0xff4858 if rem <= 8.0 else 0xffffff
    center_text("TIME " + fmt_time(g.elapsed) + "s", 4, t_col)

    b_lbl = "BEND:" + str(int(round(abs(g.nail_bend)))) + "D"
    shadow_text(b_lbl, 312 - len(b_lbl) * 7, 4, 0xff7a82 if abs(g.nail_bend) > 8.0 else 0x62f29c)

    frac = clamp(rem / TIME_LIMIT, 0.0, 1.0)
    rect(0, 18, int(320 * frac), 2, 0xff4858 if rem <= 8.0 else 0x46c8ff)

    # Sparks & popups
    for sp in g.sparks:
        rect(int(sp[0]), int(sp[1]), 2, 2, sp[4])
    for p in g.popups:
        shadow_text(p[0], int(p[1] - len(p[0]) * 3.5), int(p[2]), p[3])

    # Verb Flash Overlay
    if g.state == "verb":
        ui_verb_flash("PAINT IT!", "HAMMER STRAIGHT & LEVEL THE FRAME!", g.verb_t / 0.9, 0xffe058)
        return

    # Title Overlay
    if g.state == "title":
        rect(0, 0, 320, 240, 0x90080e18)
        rect(24, 34, 272, 166, 0xe8101828)
        rect(24, 34, 272, 3, 0xffe058)
        rect(24, 198, 272, 2, 0x304868)
        center_text("HOUSE GAUNTLET - STAGE 3", 44, 0x46c8ff, small=True)
        center_text("HANG THE PAINTING", 58, 0xffe058)
        center_text("DRIVE THE NAIL STRAIGHT & LEVEL THE", 84, 0xffffff, small=True)
        center_text("PAINTING IN THE GREEN ZONE FOR 2.0s!", 96, 0xc8daf0, small=True)
        rect(38, 114, 244, 34, 0x18253a)
        center_text("CLICK / SPACE : HAMMER NAIL STRAIGHT", 120, 0x9ec8e8, small=True)
        center_text("A/D OR MOUSE : TILT-BALANCE FRAME", 134, 0x9ec8e8, small=True)
        pulse = (int(now * 3.0) % 2) == 0
        center_text("CLICK OR SPACE TO START", 164, 0x62f29c if pulse else 0x3ac272)
        if g.best_score > 0:
            center_text("BEST: " + str(g.best_score) + " (" + fmt_time(g.best_time) + "s)", 184, 0xffe058, small=True)

    # Game Over / Win Overlay
    elif g.state == "over":
        rect(0, 0, 320, 240, 0xb2080d16)
        rect(32, 30, 256, 172, 0xec101828)
        rect(32, 30, 256, 3, 0x62f29c if g.won else 0xff5a66)
        rect(32, 200, 256, 2, 0x304868)
        center_text("PERFECTLY LEVEL!" if g.won else "CROOKED PAINTING!", 42, 0x62f29c if g.won else 0xff5a66)
        center_text("SCORE: " + str(g.score), 68, 0xffe058)
        center_text("TIME: " + fmt_time(g.elapsed) + "s", 88, 0xffffff)
        if g.won:
            center_text("AVG ERROR: " + fmt_time(g.avg_err) + " DEG  (+" + str(g.acc_bonus) + ")", 108, 0x62f29c, small=True)
            center_text("NAIL BONUS: +" + str(g.nail_bonus) + "  SPEED: +" + str(g.speed_bonus), 122, 0x46c8ff, small=True)
        if not challenge_mode():
            pulse = (int(now * 3.0) % 2) == 0
            center_text("CLICK OR SPACE TO PLAY AGAIN", 168, 0x62f29c if pulse else 0x3ac272)


def _draw():
    ox = int((rnd(2.0) - 1.0) * g.shake * 7.0) if g.shake > 0.01 else 0
    oy = int((rnd(2.0) - 1.0) * g.shake * 6.0) if g.shake > 0.01 else 0
    draw_wall_backdrop(ox, oy)

    if g.state == "title":
        draw_rotated_painting(0, 0, 0.0)
    elif g.phase == "hammer":
        draw_nail_and_hammer(ox, oy)
    elif g.phase == "hang":
        u = clamp(g.hang_t / 0.48, 0.0, 1.0)
        drop_y = -60.0 * (1.0 - u) * (1.0 - u)
        draw_rotated_painting(ox, oy, drop_y)
    else:
        draw_rotated_painting(ox, oy, 0.0)
        draw_spirit_level()

    draw_hud()
