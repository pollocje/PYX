# MONKEY NET
# Monkeys have escaped into the jungle clearing. Catch them all before time runs out!
#   arrows / WASD: run      SPACE (or Z): swing the net
# Monkeys run when you get close, but they get tired and stop to tease you -
# that's your chance. The net lands in front of you, a little to the right.
#
# Everything here comes from the disc:
#   map.txt   the clearing (MAP tab) - move the "monkey" things to change where they start
#   models/   kid, monkey, tree (MODEL tab)      sounds/   (SOUND tab)
import math
from pyx_ui import ui_verb_flash
from pyx_score import fmt_detail

TIME_LIMIT = 120     # seconds
RUN = 6.5            # your speed
MONKEY_RUN = 5.4     # a fleeing monkey's speed (a bit slower than you)
WANDER = 1.8         # a calm monkey's walking speed
NOTICE = 7.0         # monkeys start running when you're this close
CALM = 12.0          # ...and calm down when you're this far away
TIRED = 3.5          # seconds a monkey can keep running before it stops to tease you
REST = 1.3           # how long it teases you
NET_REACH = 1.6      # how far in front of you the net lands
CATCH_R = 1.0        # how close a monkey has to be to the net
NET_HIT = (0.12, 0.32)   # when, during the swing, the net can catch (seconds)
SWING_LEN = 0.45     # length of the "swing" animation
EDGE = 21.5          # the walls
AUTO = False         # True = the computer plays (handy for testing)


class Obj:
    pass


g = Obj()


def _init():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "title"
    g.verb_t = 0.0
    g.trees = [(th.x, th.z) for th in map_things("tree")]
    start = map_thing("player_start")
    g.px, g.pz, g.face = start.x, start.z, start.yaw
    g.moving = False
    g.swing_t = -10.0
    g.cam = [g.px, 8.0, g.pz + 9.0]
    g.time = TIME_LIMIT
    g.caught = 0
    g.msg = ""
    g.msg_t = -10.0
    g.ook_t = 0.0
    g.pops = []
    g.monkeys = []
    for i, th in enumerate(map_things("monkey")):
        m = Obj()
        m.x, m.z = th.x, th.z
        m.y = 0.0
        m.face = rnd(360)
        m.state = "calm"
        m.seed = i * 1.7
        m.run_t = 0.0
        m.rest_t = 0.0
        m.wait = rnd(2)
        m.tx, m.tz = m.x, m.z
        m.anim = "idle"
        g.monkeys.append(m)
    g.total = len(g.monkeys)
    music("jungle", 0.45)
    if AUTO:
        g.state = "play"
    elif challenge_mode():
        g.state = "verb"
        g.verb_t = 0.0


# ---------------------------------------------------------------- helpers

def blocked(x, z, r=0.4):
    if abs(x) > EDGE - r or abs(z) > EDGE - r:
        return True
    if map_blocked(x, 0.05, z, r, 1.0):
        return True
    for tx, tz in g.trees:
        if (tx - x) ** 2 + (tz - z) ** 2 < (r + 0.35) ** 2:
            return True
    return False


def move(o, dx, dz, r=0.4):
    # one axis at a time so you slide along walls
    hit = False
    if not blocked(o.x + dx, o.z, r):
        o.x += dx
    else:
        hit = True
    if not blocked(o.x, o.z + dz, r):
        o.z += dz
    else:
        hit = True
    return hit


def yaw_to(dx, dz):
    return math.degrees(math.atan2(dx, -dz))


def turn(a, b, k):
    d = (b - a + 540) % 360 - 180
    return a + d * min(1.0, k)


def ahead(yaw, dist):
    r = math.radians(yaw)
    return math.sin(r) * dist, -math.cos(r) * dist


def net_spot():
    # where the net lands: in front of you, shifted to your right hand
    fx, fz = ahead(g.face, NET_REACH)
    rx, rz = ahead(g.face + 90, 0.37)
    return g.px + fx + rx, g.pz + fz + rz


def say(s):
    g.msg = s
    g.msg_t = t()


# ---------------------------------------------------------------- player

class P:
    pass


def update_player(d):
    mx = (1 if btn(1) else 0) - (1 if btn(0) else 0)
    mz = (1 if btn(3) else 0) - (1 if btn(2) else 0)
    want_swing = btnp(4)
    if AUTO:
        mx, mz, want_swing = auto_input()

    swinging = t() - g.swing_t < SWING_LEN
    g.moving = mx != 0 or mz != 0
    if g.moving:
        n = math.sqrt(mx * mx + mz * mz)
        spd = RUN * (0.35 if swinging else 1.0) * d
        p = P()
        p.x, p.z = g.px, g.pz
        move(p, mx / n * spd, mz / n * spd)
        g.px, g.pz = p.x, p.z
        g.face = turn(g.face, yaw_to(mx, mz), 14 * d if not swinging else 3 * d)

    if want_swing and not swinging:
        g.swing_t = t()
        g.swing_got = 0
        sfx("swish")

    # the net is down: grab any monkey under it
    s = t() - g.swing_t
    if NET_HIT[0] <= s <= NET_HIT[1]:
        nx, nz = net_spot()
        for m in g.monkeys:
            if m.state in ("calm", "flee", "rest") and m.y < 1.0:
                if (m.x - nx) ** 2 + (m.z - nz) ** 2 < CATCH_R ** 2:
                    catch(m, nx, nz)
    if s > NET_HIT[1] and s - d <= NET_HIT[1]:
        if g.swing_got == 0:
            sfx("thud", 0.6)


def catch(m, nx, nz):
    m.state = "caught"
    m.ct = t()
    m.nx, m.nz = nx, nz
    g.caught += 1
    g.swing_got += 1
    sfx("catch")
    left = g.total - g.caught
    if left == 0:
        say("GOT EM ALL!")
    elif g.swing_got > 1:
        say("DOUBLE CATCH!")
    else:
        say(["GOTCHA!", "NETTED!", "NICE CATCH!"][g.caught % 3])
    for i in range(8):
        a = i / 8 * 6.283
        g.pops.append([nx, 0.6, nz, math.cos(a) * 3, 3 + rnd(2), math.sin(a) * 3, t()])


def auto_input():
    # chase the nearest free monkey, swing when it's in front of the net
    best = None
    bd = 1e9
    for m in g.monkeys:
        if m.state != "caught":
            d = (m.x - g.px) ** 2 + (m.z - g.pz) ** 2
            if d < bd:
                best, bd = m, d
    if best is None:
        return 0, 0, False
    dx, dz = best.x - g.px, best.z - g.pz
    d = math.sqrt(dx * dx + dz * dz) + 0.001
    swing = d < NET_REACH + 0.6 and abs((yaw_to(dx, dz) - g.face + 540) % 360 - 180) < 30
    return dx / d, dz / d, swing


# ---------------------------------------------------------------- monkeys

def update_monkey(m, d_t):
    if m.state == "caught":
        return
    dx, dz = m.x - g.px, m.z - g.pz
    d = math.sqrt(dx * dx + dz * dz) + 0.001

    if m.state == "calm":
        if d < NOTICE:
            m.state = "flee"
            m.run_t = 0.0
            m.y = 0.01
            m.vy = 4.0                    # jumps in surprise
            if t() - g.ook_t > 0.4:
                sfx("ook", 0.7)
                g.ook_t = t()
        else:
            wander(m, d_t, d)

    elif m.state == "flee":
        m.run_t += d_t
        if d > CALM:
            m.state = "calm"
            m.wait = 0.5
        elif m.run_t > TIRED + (m.seed % 1.0):
            m.state = "rest"              # out of breath - stops to tease you
            m.rest_t = 0.0
            m.face = yaw_to(-dx, -dz)
            if t() - g.ook_t > 0.4:
                sfx("ook", 0.5)
                g.ook_t = t()
        else:
            flee(m, d_t, dx, dz, d)

    elif m.state == "rest":
        m.rest_t += d_t
        m.face = turn(m.face, yaw_to(-dx, -dz), 6 * d_t)
        m.anim = "taunt"
        if m.rest_t > REST:
            m.state = "flee"
            m.run_t = 0.0
            m.y = 0.01
            m.vy = 4.0

    # hops: gravity on the little jumps
    if m.y > 0:
        m.vy -= 20 * d_t
        m.y = max(0.0, m.y + m.vy * d_t)


def flee(m, d_t, dx, dz, d):
    away = yaw_to(dx, dz) + math.sin(t() * 1.7 + m.seed) * 35
    # try straight away first, then turn more and more until there's room
    pick = away
    for off in (0, 30, -30, 60, -60, 90, -90, 125, -125, 170):
        a = away + off
        lx, lz = ahead(a, 1.6)
        if not blocked(m.x + lx, m.z + lz, 0.45):
            pick = a
            break
    m.face = turn(m.face, pick, 10 * d_t)
    spd = MONKEY_RUN * (1.25 if d < 2.5 else 1.0) * d_t
    sx, sz = ahead(m.face, spd)
    move(m, sx, sz, 0.35)
    m.anim = "run"
    if m.y == 0 and rnd(1) < 1.2 * d_t:
        m.vy = 5.0                        # the odd bounding leap
        m.y = 0.01


def wander(m, d_t, d):
    if m.wait > 0:
        m.wait -= d_t
        m.anim = "taunt" if d < CALM else "idle"
        if d < CALM:
            m.face = turn(m.face, yaw_to(g.px - m.x, g.pz - m.z), 5 * d_t)
        if m.wait <= 0:
            for _ in range(6):
                tx = m.x + rnd(10) - 5
                tz = m.z + rnd(10) - 5
                if not blocked(tx, tz, 0.5):
                    m.tx, m.tz = tx, tz
                    break
        return
    dx, dz = m.tx - m.x, m.tz - m.z
    dd = math.sqrt(dx * dx + dz * dz)
    if dd < 0.3:
        m.wait = 1 + rnd(2.5)
        return
    m.face = turn(m.face, yaw_to(dx, dz), 6 * d_t)
    sx, sz = ahead(m.face, WANDER * d_t)
    if move(m, sx, sz, 0.35):
        m.wait = 0.5 + rnd(1)
    m.anim = "run"


# ---------------------------------------------------------------- update

def _update():
    d = min(dt(), 0.05)
    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "play"
            g.msg_t = t()
        return

    if g.state == "title":
        if (btnp(4) or keyp("space") or keyp("enter") or mouse_btnp(0)) and t() - g.msg_t > 0.55:
            if challenge_mode():
                seed_rnd(challenge_seed())
            g.state = "play"
            g.msg_t = t()
        return

    if g.state in ("win", "lose"):
        if not challenge_mode() and t() - g.msg_t > 0.55:
            if btnp(4) or keyp("space") or keyp("enter") or keyp("r") or mouse_btnp(0):
                _init()
                g.state = "play"
                g.msg_t = t()
        return

    g.time -= d
    update_player(d)
    for m in g.monkeys:
        update_monkey(m, d)

    for p in g.pops:
        p[0] += p[3] * d
        p[1] += p[4] * d
        p[2] += p[5] * d
        p[4] -= 12 * d
    g.pops = [p for p in g.pops if t() - p[6] < 0.8]

    if g.caught == g.total:
        g.state = "win"
        g.clear_time = TIME_LIMIT - g.time
        g.msg_t = t()
        sfx("win")
        if challenge_mode():
            sc = int(max(0, min(6000, round(1800.0 + g.time * 32.0))))
            challenge_submit(sc, fmt_detail(str(int(g.clear_time)) + "S CLEAR"))
    elif g.time <= 0:
        g.time = 0
        g.state = "lose"
        g.msg_t = t()
        sfx("lose")
        if challenge_mode():
            sc = int(max(0, min(6000, g.caught * 260)))
            challenge_submit(sc, fmt_detail(str(g.caught) + "/" + str(g.total) + " CAUGHT"))


# ---------------------------------------------------------------- draw

def shadow(x, z, s):
    plane(x, 0.03, z, s, s, 0x3a5a2a, tex=False)


def ctext(s, y, col):
    x = 160 - len(s) * 7 // 2
    text(s, x + 1, y + 1, 0x1c2238)
    text(s, x, y, col)


def banner(s, y, col):
    w = len(s) * 7 + 24
    rect(160 - w // 2, y - 4, w, 20, 0x1c2238)
    rect(160 - w // 2, y + 15, w, 2, col)
    ctext(s, y, col)


def _draw():
    map_draw()

    if g.state == "title":
        a = t() * 0.15
        cam(math.sin(a) * 26, 14, math.cos(a) * 26, 0, 0, 0, 60)
    else:
        want = [g.px, 8.0, g.pz + 9.0]
        k = min(1.0, 5 * min(dt(), 0.05))
        for i in range(3):
            g.cam[i] += (want[i] - g.cam[i]) * k
        cam(g.cam[0], g.cam[1], g.cam[2], g.cam[0], 0.6, g.cam[2] - 10.5, 60)

    for th in map_things("tree"):
        model("tree", th.x, 0, th.z, ry=th.yaw)

    # monkeys
    for m in g.monkeys:
        if m.state == "caught":
            k = (t() - m.ct) / 0.5              # shrinks into the net, then it's gone
            if k < 1:
                model("monkey", m.nx, 0.3 + k * 0.6, m.nz, s=1 - k, ry=m.face + k * 720, anim="taunt", t=t())
            continue
        shadow(m.x, m.z, 0.8)
        model("monkey", m.x, m.y, m.z, ry=m.face, anim=m.anim, t=t() + m.seed)
        if m.state == "rest":
            cube(m.x, 1.6 + m.y + math.sin(t() * 8) * 0.08, m.z, 0.12, 0.3, 0.12, 0xffd040, ry=t() * 200)

    # you
    shadow(g.px, g.pz, 1.0)
    s = t() - g.swing_t
    if s < SWING_LEN:
        model("kid", g.px, 0, g.pz, ry=g.face, anim="swing", t=s)
    else:
        model("kid", g.px, 0, g.pz, ry=g.face, anim="walk" if g.moving else "idle", t=t())

    for p in g.pops:
        cube(p[0], p[1], p[2], 0.18, 0.18, 0.18, 0xffe060, ry=t() * 400)

    hud()


def hud():
    if g.state == "verb":
        ui_verb_flash("RUN!", "CATCH THE MONKEYS!", g.verb_t / 0.9)
        return

    if g.state == "title":
        banner("MONKEY NET", 60, 0xffd040)
        ctext(str(g.total) + " monkeys got loose in the jungle!", 92, 0xffffff)
        ctext("ARROWS: run     SPACE: swing the net", 116, 0xc0cbdc)
        ctext("tired monkeys stop to tease you - pounce!", 132, 0xc0cbdc)
        if int(t() * 2) % 2 == 0:
            ctext("press SPACE to start", 176, 0xffd040)
        return

    # caught counter + clock
    rect(4, 4, 124, 16, 0x1c2238)
    text("MONKEYS " + str(g.caught) + "/" + str(g.total), 9, 6, 0xffd040)
    secs = int(math.ceil(g.time))
    clock = str(secs // 60) + ":" + ("0" if secs % 60 < 10 else "") + str(secs % 60)
    rect(138, 4, 44, 16, 0x1c2238)
    text(clock, 145, 6, 0xc84a3a if g.time < 20 and int(t() * 4) % 2 == 0 else 0xffffff)

    # radar: the clearing seen from above
    R = 54
    ox, oy = 312 - R, 4
    rect(ox - 2, oy - 2, R + 4, R + 4, 0x1c2238)
    rect(ox, oy, R, R, 0x2a4a2a)
    sc = R / (EDGE * 2)
    for m in g.monkeys:
        if m.state != "caught":
            rect(ox + int((m.x + EDGE) * sc) - 1, oy + int((m.z + EDGE) * sc) - 1, 3, 3,
                 0xffd040 if m.state == "rest" else 0xd8603a)
    rect(ox + int((g.px + EDGE) * sc) - 1, oy + int((g.pz + EDGE) * sc) - 1, 3, 3, 0xffffff)

    if t() - g.msg_t < 1.2 and g.msg and g.state == "play":
        banner(g.msg, 70, 0xffd040)

    if g.state == "win":
        banner("ALL MONKEYS CAUGHT!", 70, 0xffd040)
        ctext("time: " + str(int(g.clear_time)) + " seconds", 98, 0xffffff)
        if not challenge_mode() and int(t() * 2) % 2 == 0:
            ctext("SPACE to play again", 170, 0xffd040)
    elif g.state == "lose":
        banner("TIME UP!", 70, 0xc84a3a)
        ctext("you caught " + str(g.caught) + " of " + str(g.total), 98, 0xffffff)
        if not challenge_mode() and int(t() * 2) % 2 == 0:
            ctext("SPACE to try again", 170, 0xffd040)
    else:
        text("SPACE: NET", 9, 226, 0x8b9bb4)
