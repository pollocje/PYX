# TILT LIFT
# Two levers lift the two ends of a steel bar. A ball rides on it. Tilt it, lift it, and steer the
# ball up the board into the lit hole: 1, then 2, all the way to 12. Any other hole costs a ball.
#   Left end:  W / S        Right end:  UP / DOWN  (or I / K)
import math
from pyx_ui import ui_verb_flash
from pyx_score import endurance_score, fmt_detail

# ---------------------------------------------------------------- the board (world units, board face at z = 0)
BW = 10.0           # board width; the rails stand just outside it
RAIL = 5.4          # the bar's ends ride up and down rails at x = -RAIL and +RAIL
BAR_LEN = RAIL * 2
TOP = 20.6          # board top
Y_MIN = 0.55        # lowest the bar's ends go
Y_MAX = 19.9
MAX_TILT = 3.4      # the most one end can be above the other
LIFT = 4.2          # how fast a lever moves its end (units a second)
BAR_T = 0.16        # bar thickness

BALL_R = 0.31
HOLE_R = 0.4       # a hole's opening
SINK = 0.26         # the ball drops once its centre is this close to a hole's centre
GRAV = 15.0         # how hard the slope pulls the ball along the bar
ROLL_DRAG = 0.35    # rolling resistance, per second
TARGETS = 12
HOLES = 60
LIVES = 5
BONUS_START = 1000

PALETTE_BOARD = 0x14203c
RIM_PLAIN = 0x8a93a6
RIM_TARGET = 0xb07a2a
RIM_LIT = 0xffd25a
RIM_DONE = 0x4fd07a


AUTO = []  # testing: [(seconds, left lever, right lever), ...] plays itself from the first ball


class G:
    pass


g = G()
g.best = 0


# ---------------------------------------------------------------- the layout: same board every game
def make_layout():
    seed = [20261206]  # fixed_seed

    def r():  # a little LCG so the board never changes
        seed[0] = (seed[0] * 1103515245 + 12345) % 2147483648
        return seed[0] / 2147483648.0

    holes = []
    # the twelve numbered holes climb the board, swapping sides as they go
    for k in range(TARGETS):
        y = 3.4 + k * 1.38
        side = -1 if k % 2 == 0 else 1
        x = side * (1.0 + r() * 2.9)
        if k % 4 == 3:
            x = (r() - 0.5) * 2.2  # every so often one sits up the middle
        holes.append([x, y, k + 1])
    # the rest are traps: spread out, never right on top of a numbered hole, and none down at the start
    tries = 0
    while len(holes) < HOLES and tries < 20000:
        tries += 1
        x = (r() * 2 - 1) * (BW / 2 - 0.65)
        y = 3.0 + r() * (TOP - 3.9)
        ok = True
        for h in holes:
            need = 1.6 if h[2] else 1.3
            if (h[0] - x) ** 2 + (h[1] - y) ** 2 < need * need:
                ok = False
                break
        if ok:
            holes.append([x, y, 0])
    return holes


HOLE_LIST = make_layout()


# ---------------------------------------------------------------- game state
def new_game():
    g.score = 0
    g.lives = LIVES
    g.target = 1
    g.bonus = BONUS_START
    g.bonus_t = 0.0
    g.msg = ""
    g.msg_t = 0.0
    g.flash = []          # (hole index, colour, time left)
    g.cam_y = 5.0
    g.yl = Y_MIN
    g.yr = Y_MIN
    new_ball()


def new_ball():
    """Bar back down to the bottom, then a ball rolls out of the return on the right."""
    g.state = "ready"
    g.state_t = 0.0
    g.bx = RAIL - BALL_R - 0.05
    g.bv = 0.0
    g.ball_on = False
    g.sink = None
    g.roll = 0.0
    g.spin = 0.0
    g.motor_t = 0.0
    g.bonus = BONUS_START
    g.bonus_t = 0.0


def _init():
    g.state = "title"
    g.state_t = 0.0
    g.score = 0
    g.lives = LIVES
    g.target = 1
    g.bonus = BONUS_START
    g.cam_y = 6.0
    g.yl = Y_MIN
    g.yr = Y_MIN
    g.bx = 0.0
    g.bv = 0.0
    g.ball_on = False
    g.sink = None
    g.flash = []
    g.msg = ""
    g.msg_t = 0.0
    g.spin = 0.0
    g.roll = 0.0
    g.motor_t = 0.0
    g.lever = [0, 0]
    music("hum", 0.5)
    g.auto_t = 0.0
    if challenge_mode():
        g.auto_t = 0.0
        start()
        g.state = "verb"
        g.state_t = 0.0
    elif AUTO:
        g.auto_t = 0.0
        start()


def start():
    new_game()
    sfx("start", 0.7)


# ---------------------------------------------------------------- the bar
def bar_y(x):
    """Height of the bar's top surface at x."""
    k = (x + RAIL) / BAR_LEN
    return g.yl + (g.yr - g.yl) * k


def bar_slope():
    return (g.yr - g.yl) / BAR_LEN


def ball_y():
    c = math.cos(math.atan(bar_slope()))
    return bar_y(g.bx) + (BAR_T / 2) / c + BALL_R / c


def move_levers(dt_):
    up_l = key("w")
    dn_l = key("s")
    up_r = key("up") or key("i")
    dn_r = key("down") or key("k")
    dl = (1 if up_l else 0) - (1 if dn_l else 0)
    dr = (1 if up_r else 0) - (1 if dn_r else 0)
    if AUTO == "bot":
        dl, dr = bot()
    elif AUTO:
        g.auto_t += dt_
        acc = 0.0
        dl = 0
        dr = 0
        for step in AUTO:
            acc += step[0]
            if g.auto_t < acc:
                dl = step[1]
                dr = step[2]
                break
    g.lever = [dl, dr]
    nl = min(Y_MAX, max(Y_MIN, g.yl + dl * LIFT * dt_))
    nr = min(Y_MAX, max(Y_MIN, g.yr + dr * LIFT * dt_))
    # the bar only tips so far: an end that would go past that stays put
    if abs(nr - nl) > MAX_TILT:
        if abs(nr - g.yl) <= MAX_TILT:
            nl = g.yl
        elif abs(g.yr - nl) <= MAX_TILT:
            nr = g.yr
        else:
            nl = g.yl
            nr = g.yr
    moved = abs(nl - g.yl) + abs(nr - g.yr)
    g.yl = nl
    g.yr = nr
    if moved > 0:
        g.motor_t -= dt_
        if g.motor_t <= 0:
            sfx("motor", 0.35)
            g.motor_t = 0.09


def bot():
    """Testing only (AUTO = "bot"): steers for the lit hole without looking out for the others."""
    h = None
    for hh in HOLE_LIST:
        if hh[2] == g.target:
            h = hh
    want = max(-0.3, min(0.3, (g.bx - h[0]) * 0.35 + g.bv * 0.5))
    s = bar_slope()
    by = ball_y()
    if s < want - 0.02:
        return (0, 1) if g.yr - g.yl < 0.5 else (-1, 0)
    if s > want + 0.02:
        return (1, 0) if g.yl - g.yr < 0.5 else (0, -1)
    if (abs(g.bx - h[0]) < 0.12 and abs(g.bv) < 0.3):
        return (1, 1)
    return (0, 0)


# ---------------------------------------------------------------- the ball
def roll_ball(dt_):
    s = bar_slope()
    ang = math.atan(s)
    # down the slope (a rolling ball takes 5/7 of the pull), with a little drag
    a = -GRAV * math.sin(ang) * (5.0 / 7.0)
    # a hole's mouth tugs the ball in a little as it passes over it
    by = ball_y()
    for h in HOLE_LIST:
        dx = g.bx - h[0]
        dy = by - h[1]
        if abs(dx) < HOLE_R + 0.05 and abs(dy) < HOLE_R:
            a -= dx * 9.0
    g.bv += a * dt_
    g.bv -= g.bv * ROLL_DRAG * dt_
    g.bx += g.bv * math.cos(ang) * dt_
    lim = BW / 2 - BALL_R - 0.02  # the cabinet sides are the end stops
    if g.bx < -lim:
        g.bx = -lim
        if g.bv < -0.6:
            sfx("clack", min(1.0, abs(g.bv) * 0.2))
        g.bv = -g.bv * 0.3
    if g.bx > lim:
        g.bx = lim
        if g.bv > 0.6:
            sfx("clack", min(1.0, abs(g.bv) * 0.2))
        g.bv = -g.bv * 0.3
    d = abs(g.bv * dt_)
    g.spin += g.bv * dt_ / BALL_R
    g.roll += d
    if g.roll > 0.55:
        g.roll = 0
        sfx("tick", min(0.6, 0.12 + abs(g.bv) * 0.08))


def check_holes():
    by = ball_y()
    for i in range(len(HOLE_LIST)):
        h = HOLE_LIST[i]
        dx = g.bx - h[0]
        dy = by - h[1]
        if dx * dx + dy * dy < SINK * SINK:
            g.sink = [i, g.bx, by, 0.0]
            g.state = "sink"
            g.state_t = 0.0
            sfx("plunk", 0.8)
            return


def sank(i):
    h = HOLE_LIST[i]
    if h[2] == g.target:
        got = g.target * 100 + g.bonus
        g.score += got
        g.flash.append([i, RIM_DONE, 1.2])
        g.msg = "HOLE " + str(g.target) + "!  +" + str(got)
        g.msg_t = 2.0
        sfx("good", 0.8)
        g.target += 1
        if g.target > TARGETS:
            g.state = "win"
            g.state_t = 0.0
            sfx("win", 0.9)
            finish()
            return
    else:
        g.lives -= 1
        g.flash.append([i, 0xff4040, 1.2])
        g.msg = "WRONG HOLE" if g.lives > 0 else "NO BALLS LEFT"
        g.msg_t = 2.0
        sfx("bad", 0.8)
        if g.lives <= 0:
            g.state = "over"
            g.state_t = 0.0
            sfx("over", 0.8)
            finish()
            return
    new_ball()


def finish():
    g.score = endurance_score(g.score, 8500.0, clear_bonus=(200 if g.target > TARGETS else 0))
    g.best = max(g.best, g.score)
    if challenge_mode():
        if g.target > TARGETS:
            challenge_submit(g.score, fmt_detail("ALL 12"))
        else:
            challenge_submit(g.score, fmt_detail("HOLE " + str(g.target)))


# ---------------------------------------------------------------- update
def _update():
    d = min(dt(), 0.05)
    g.state_t += d
    if g.msg_t > 0:
        g.msg_t -= d
    for f in g.flash:
        f[2] -= d
    g.flash = [f for f in g.flash if f[2] > 0]

    if g.state == "verb":
        if g.state_t >= 0.9:
            g.state = "ready"
            g.state_t = 0.0
        return

    if g.state == "title":
        g.yl = Y_MIN + 1.2 + math.sin(t() * 0.7) * 1.2
        g.yr = Y_MIN + 1.2 - math.sin(t() * 0.7) * 1.2
        if btnp(4) or keyp("enter") or mouse_btnp(0):
            start()
        return

    if g.state in ("over", "win"):
        if not challenge_mode() and g.state_t > 0.55:
            if btnp(4) or keyp("enter") or keyp("r") or mouse_btnp(0):
                start()
        return

    if not challenge_mode() and keyp("r"):
        start()
        return

    if g.state == "ready":
        # the bar sinks to the bottom on its own, then the ball comes out of the return
        g.lever = [0, 0]
        st = 9.0 * d
        g.yl = max(Y_MIN, g.yl - st)
        g.yr = max(Y_MIN, g.yr - st)
        if g.yl == Y_MIN and g.yr == Y_MIN and not g.ball_on:
            g.ball_on = True
            g.bx = BW / 2 - BALL_R - 0.1
            g.bv = -1.6
            sfx("drop", 0.6)
            g.state_t = 0.0
        if g.ball_on:
            roll_ball(d)
            if g.state_t > 0.25:
                g.state = "play"
                g.state_t = 0.0
        return

    if g.state == "play":
        move_levers(d)
        roll_ball(d)
        check_holes()
        # the bonus counts down while you play
        g.bonus_t += d
        while g.bonus_t > 0.25 and g.bonus > 0:
            g.bonus_t -= 0.25
            g.bonus = max(0, g.bonus - 10)
        return

    if g.state == "sink":
        g.sink[3] += d
        if g.sink[3] > 0.55:
            sank(g.sink[0])


# ---------------------------------------------------------------- drawing
CAM_Z = 15.5
FOV = 46


def cam_pos():
    return (g.bx * 0.12, g.cam_y + 1.2, CAM_Z)


def cam_look():
    return (g.bx * 0.08, g.cam_y, 0.0)


def to_screen(x, y, z):
    """Where a point in the world lands on the 320x240 screen, or None if it's behind the camera."""
    px, py, pz = cam_pos()
    tx, ty, tz = cam_look()
    fx, fy, fz = tx - px, ty - py, tz - pz
    fl = math.sqrt(fx * fx + fy * fy + fz * fz)
    fx, fy, fz = fx / fl, fy / fl, fz / fl
    # right = forward x up(0,1,0); up = right x forward
    rx, ry, rz = -fz, 0.0, fx
    rl = math.sqrt(rx * rx + rz * rz)
    rx, rz = rx / rl, rz / rl
    ux = ry * fz - rz * fy
    uy = rz * fx - rx * fz
    uz = rx * fy - ry * fx
    dx, dy, dz = x - px, y - py, z - pz
    cz = dx * fx + dy * fy + dz * fz
    if cz < 0.1:
        return None
    cx = dx * rx + dy * ry + dz * rz
    cy = dx * ux + dy * uy + dz * uz
    k = math.tan(math.radians(FOV / 2)) * cz
    return (160 + cx / k * 120, 120 - cy / k * 120)


def rim_colour(i):
    for f in g.flash:
        if f[0] == i and int(f[2] * 8) % 2 == 0:
            return f[1]
    n = HOLE_LIST[i][2]
    if n == 0:
        return RIM_PLAIN
    if n < g.target and g.state != "title":
        return RIM_DONE
    if n == g.target and g.state != "title":
        return RIM_LIT if int(t() * 3) % 2 == 0 else 0xffeeaa
    return RIM_TARGET


def draw_cabinet():
    # the board, its frame and the two rails
    cube(0, TOP / 2, -0.25, BW, TOP + 0.6, 0.5, PALETTE_BOARD)
    for i in range(1, 10):  # faint height lines printed on the board
        cube(0, i * 2.0, 0.005, BW, 0.03, 0.01, 0x1d2c4e)
    for s in (-1, 1):
        cube(s * (BW / 2 + 0.55), TOP / 2, 0.1, 1.1, TOP + 1.6, 1.2, 0x2b1d14)       # the cabinet's sides
        cube(s * (BW / 2 + 0.56), TOP / 2, 0.71, 0.18, TOP + 1.6, 0.04, 0xd23c8a)   # a neon strip down each
        cube(s * RAIL, TOP / 2, 0.42, 0.1, TOP, 0.1, 0x8d96a4)                      # rails
    cube(0, TOP + 0.9, 0.1, BW + 2.2, 1.4, 1.2, 0x2b1d14)                           # the top
    cube(0, -0.35, 0.3, BW + 2.2, 0.9, 1.2, 0x2b1d14)                               # the bottom
    cube(BW / 2 - 0.45, 0.05, 0.45, 0.9, 0.4, 0.6, 0x3a3f48)                        # the ball return


def draw_holes():
    lo = g.cam_y - 9
    hi = g.cam_y + 9
    for i in range(len(HOLE_LIST)):
        h = HOLE_LIST[i]
        if h[1] < lo or h[1] > hi:
            continue
        s = 1.0
        if h[2] and h[2] == g.target and g.state != "title":
            s = 1.0 + math.sin(t() * 6) * 0.05
        model("hole", h[0], h[1], 0, s * HOLE_R / 0.43, 0, rim_colour(i))


def draw_bar():
    ang = math.degrees(math.atan(bar_slope()))
    mx = 0.0
    my = (g.yl + g.yr) / 2
    length = math.sqrt(BAR_LEN * BAR_LEN + (g.yr - g.yl) ** 2) + 0.3
    cube(mx, my, 0.32, length, BAR_T, 0.26, 0xc9ced6, 0, 0, ang)
    cube(mx, my - BAR_T / 2 - 0.02, 0.32, length - 0.2, 0.04, 0.2, 0x5b616b, 0, 0, ang)
    for s in (-1, 1):  # the carriages that run up the rails
        y = g.yl if s < 0 else g.yr
        cube(s * RAIL, y, 0.42, 0.42, 0.5, 0.34, 0x30343c)
        cube(s * RAIL, y, 0.6, 0.2, 0.2, 0.04, 0xffb43c if g.lever[0 if s < 0 else 1] else 0x5a4a30)


def draw_ball():
    if g.state in ("title", "verb", "over", "win"):
        return
    if g.state == "ready" and not g.ball_on:
        return
    x = g.bx
    y = ball_y()
    z = BALL_R + 0.02
    r = BALL_R
    if g.state == "sink":
        k = min(1.0, g.sink[3] / 0.45)
        h = HOLE_LIST[g.sink[0]]
        x = g.sink[1] + (h[0] - g.sink[1]) * min(1, k * 2)
        y = g.sink[2] + (h[1] - g.sink[2]) * min(1, k * 2)
        z = BALL_R + 0.02 - k * 0.9
        r = BALL_R * (1 - k * 0.35)
    sphere(x, y, z, r, 0xf2f5fa)
    # a highlight that stays put while the ball turns, and a mark that turns with it
    sphere(x - r * 0.35, y + r * 0.4, z + r * 0.62, r * 0.28, 0xffffff)
    a = g.spin
    sphere(x + math.sin(a) * r * 0.75, y + math.cos(a) * r * 0.75, z + r * 0.55, r * 0.16, 0x6a7280)


def text_c(s, y, col, small=False):
    w = len(str(s)) * (4 if small else 7)
    text(s, int(160 - w / 2) + 1, y + 1, 0x000000, small)
    text(s, int(160 - w / 2), y, col, small)


def draw_numbers():
    for h in HOLE_LIST:
        if not h[2]:
            continue
        if abs(h[1] - g.cam_y) > 8:
            continue
        p = to_screen(h[0], h[1] + HOLE_R + 0.32, 0.05)
        if p is None:
            continue
        s = str(h[2])
        col = 0xc8a060
        if g.state != "title":
            if h[2] < g.target:
                col = 0x4fd07a
            elif h[2] == g.target:
                col = 0xffe070
        x = int(p[0] - len(s) * 3.5)
        y = int(p[1] - 6)
        text(s, x + 1, y + 1, 0x000000)
        text(s, x, y, col)


def draw_minimap():
    # the whole board, top right: where the ball is and where the lit hole is
    x0, y0, w, h = 290, 30, 24, 96
    rect(x0 - 2, y0 - 2, w + 4, h + 4, 0xc0000000)
    rect(x0, y0, w, h, 0xff14203c)

    def mp(x, y):
        return (x0 + (x + BW / 2) / BW * w, y0 + h - y / TOP * h)

    for i in range(len(HOLE_LIST)):
        hh = HOLE_LIST[i]
        p = mp(hh[0], hh[1])
        c = 0x56607a
        if hh[2]:
            c = 0xffe070 if hh[2] == g.target and int(t() * 4) % 2 == 0 else (0x4fd07a if hh[2] < g.target else 0xb07a2a)
        rect(int(p[0]), int(p[1]), 1, 1, c)
    a = mp(-RAIL, g.yl)
    b = mp(RAIL, g.yr)
    for i in range(w + 1):
        k = i / w
        rect(x0 + i, int(a[1] + (b[1] - a[1]) * k), 1, 1, 0xffc9ced6)
    if g.state not in ("title",) and (g.ball_on or g.state != "ready"):
        p = mp(g.bx, ball_y())
        rect(int(p[0]) - 1, int(p[1]) - 1, 2, 2, 0xffffffff)


def draw_lever(x, d, label):
    # a little lever on the panel: pushed up, pulled down, or resting
    rect(x - 9, 214, 18, 22, 0xc0101014)
    rect(x - 1, 224, 2, 2, 0xff5a606a)
    top = 225 - 8 - d * 4 if d >= 0 else 225 + 4
    if d > 0:
        rect(x - 1, top, 2, 225 - top, 0xff9aa0aa)
    elif d < 0:
        rect(x - 1, 225, 2, 5, 0xff9aa0aa)
    else:
        rect(x - 1, 219, 2, 6, 0xff9aa0aa)
    ky = top - 3 if d > 0 else (229 if d < 0 else 216)
    rect(x - 3, ky, 6, 4, 0xffd23c3c)
    text(label, x - 6, 237 - 6, 0xff8890a0, True)


def draw_hud():
    rect(0, 0, 320, 20, 0xa0000000)
    text("SCORE " + str(g.score), 6, 4, 0xffffff)
    text("BONUS " + str(g.bonus), 116, 4, 0xffd25a if g.bonus > 300 else 0xff7050)
    if g.target <= TARGETS:
        text("HOLE " + str(g.target), 236, 4, 0x7ef0a0)
    for i in range(LIVES):  # balls left
        c = 0xffd8dde6 if i < g.lives else 0xff303440
        rect(6 + i * 9, 24, 6, 6, c)
    draw_lever(26, g.lever[0], "W/S")
    draw_lever(294, g.lever[1], "UP/DN")
    if g.msg_t > 0:
        col = 0x7ef0a0 if g.msg.startswith("HOLE") else 0xff6060
        text_c(g.msg, 92, col)


def draw_title():
    rect(0, 46, 320, 70, 0xb0000000)
    text_c("T I L T   L I F T", 56, 0xffd25a)
    text_c("Roll the ball into the lit hole,", 76, 0xc8d0e0)
    text_c("1 up to 12. Any other hole: lose a ball.", 88, 0xc8d0e0)
    if int(t() * 2) % 2 == 0:
        text_c("SPACE OR CLICK TO PLAY", 104, 0xffffff)
    text_c("LEFT END  W / S        RIGHT END  UP / DOWN", 214, 0x9aa4b8, True)
    if g.best:
        text_c("BEST " + str(g.best), 224, 0x9aa4b8, True)


def _draw():
    cls(0x07070c)
    fog(0x07070c, 18, 40)
    light(0.25, -0.55, -1.0, 0.5)
    # the camera keeps the bar and a bit above it in view
    want = (g.yl + g.yr) / 2 + 3.2
    if g.state == "title":
        want = 7.5
    want = max(5.2, min(TOP - 4.6, want))
    g.cam_y += (want - g.cam_y) * min(1.0, min(dt(), 0.05) * 4)
    px, py, pz = cam_pos()
    tx, ty, tz = cam_look()
    cam(px, py, pz, tx, ty, tz, FOV)

    draw_cabinet()
    draw_holes()
    draw_bar()
    draw_ball()
    draw_numbers()

    if g.state == "title":
        draw_title()
        return
    if g.state == "verb":
        ui_verb_flash("LIFT IT!", "ROLL INTO THE LIT HOLE!", g.state_t / 0.9)
        return
    draw_minimap()
    draw_hud()
    if g.state == "over":
        rect(0, 80, 320, 64, 0xc0000000)
        text_c("GAME OVER", 88, 0xff6060)
        text_c("SCORE " + str(g.score) + "    REACHED HOLE " + str(g.target), 106, 0xffffff)
        if not challenge_mode() and g.state_t > 0.55:
            text_c("SPACE TO PLAY AGAIN", 124, 0xc8d0e0)
    if g.state == "win":
        rect(0, 80, 320, 64, 0xc0000000)
        text_c("ALL TWELVE!", 88, 0x7ef0a0)
        text_c("SCORE " + str(g.score), 106, 0xffffff)
        if not challenge_mode() and g.state_t > 0.55:
            text_c("SPACE TO PLAY AGAIN", 124, 0xc8d0e0)
