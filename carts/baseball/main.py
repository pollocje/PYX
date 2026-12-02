# HOME RUN DERBY
# SPACE (or Z) to swing. Time it so the bat meets the ball over the plate.
#   early swing = pulled to left field, late swing = pushed to right field
# You get 10 outs - anything that isn't a home run is an out.
#
# Everything here comes from the cart:
#   map.txt   the ballpark (MAP tab)        models/  batter + pitcher (MODEL tab)
#   sounds/   crack, cheer, crowd... (SOUND tab)
import math

FENCE = 75.0         # distance from home plate to the outfield wall
FENCE_H = 4.0        # wall height
GRAVITY = 20.0
CONTACT = 0.12       # seconds from pressing swing until the bat is over the plate
                     # (that's where the "swing" animation reaches the ball)
WINDOW = 0.14        # how early/late you can be and still hit it
RELEASE = 0.75       # when the pitcher lets go, in the "pitch" animation
OUTS = 10
FEET = 4.2           # world units -> feet, for the distance readout
AUTO_SWING = False   # True = the CPU swings for you (handy for testing)


class Game:
    pass


g = Game()


def _init():
    g.state = "title"
    g.timer = 0.0
    g.outs = 0
    g.homers = 0
    g.best = 0
    g.msg = ""
    g.sub = ""
    g.msg_col = 0xffffff
    g.ball = None
    g.vel = None
    g.homer = False
    g.swing_t = -10.0
    g.swung = False
    g.cam_pos = [0.0, 9.0, 16.0]
    g.batter = map_thing("batter")
    g.pitcher = map_thing("pitcher")
    music("crowd", 0.35)
    if AUTO_SWING:
        start_pitch()


def say(msg, sub="", col=0xffffff):
    g.msg = msg
    g.sub = sub
    g.msg_col = col


# ---------------------------------------------------------------- pitching

def start_pitch():
    g.state = "windup"
    g.timer = 0.0
    g.swung = False
    g.swing_t = -10.0
    g.hit_ok = False
    g.ball = None
    g.vel = None
    g.homer = False
    say("")


def release():
    p = g.pitcher
    g.start = [p.x - 0.37, p.y + 1.75, p.z + 0.7]            # the pitcher's throwing hand
    g.target = [rnd(0.5) - 0.25, 0.7 + rnd(0.45), 0.0]       # somewhere over the plate
    g.speed = 26 + rnd(10)
    dx = g.target[0] - g.start[0]
    dy = g.target[1] - g.start[1]
    dz = g.target[2] - g.start[2]
    g.flight = math.sqrt(dx * dx + dy * dy + dz * dz) / g.speed
    g.drop = 0.25 + rnd(0.5) if g.speed < 31 else 0.12        # slow pitches break more
    g.pitch_start = t()
    g.plate_time = g.pitch_start + g.flight
    g.state = "pitch"
    sfx("whoosh")


def pitch_pos(f):
    # straight line from hand to plate, bowed upward so it seems to drop late
    s = g.start
    e = g.target
    arc = g.drop * 4 * f * (1 - f)
    return [s[0] + (e[0] - s[0]) * f,
            s[1] + (e[1] - s[1]) * f + arc,
            s[2] + (e[2] - s[2]) * f]


def swing():
    g.swung = True
    g.swing_t = t()
    sfx("swing")
    if g.state == "pitch":
        g.err = (g.swing_t + CONTACT) - g.plate_time   # < 0 early, > 0 late
        g.hit_ok = abs(g.err) <= WINDOW
    else:
        g.hit_ok = False                                # swung before the pitch


# ---------------------------------------------------------------- hitting

def hit(err):
    q = 1 - abs(err) / WINDOW                       # 1 = perfect timing
    spray = err / WINDOW * 55 + rnd(12) - 6        # degrees: early = pull to left field
    if q > 0.75:
        launch = 24 + rnd(14)
        label = "PERFECT!"
    elif q > 0.4:
        launch = 8 + rnd(40)
        label = "EARLY" if err < 0 else "LATE"
    else:
        launch = -4 + rnd(8) if rnd(1) < 0.5 else 55 + rnd(15)
        label = "WAY EARLY" if err < 0 else "WAY LATE"
    speed = 28 + 21 * q + rnd(3)
    a = math.radians(spray)
    la = math.radians(launch)
    flat = speed * math.cos(la)
    g.vel = [math.sin(a) * flat, speed * math.sin(la), -math.cos(a) * flat]
    g.launch = launch
    g.state = "flight"
    g.fly_t = 0.0
    g.bounces = 0
    g.homer = False
    g.wall = False
    g.land_d = None
    g.land_fair = True
    say(label, "", 0xffd040 if q > 0.75 else 0xc0cbdc)
    sfx("crack", 0.5 + 0.5 * q)


def update_flight():
    d_t = dt()
    b = g.ball
    v = g.vel
    b[0] += v[0] * d_t
    b[1] += v[1] * d_t
    b[2] += v[2] * d_t
    v[1] -= GRAVITY * d_t
    dist = math.sqrt(b[0] * b[0] + b[2] * b[2])
    fair = abs(math.degrees(math.atan2(b[0], -b[2]))) <= 45

    # reaching the outfield wall
    if not g.homer and not g.wall and fair and dist >= FENCE:
        if b[1] > FENCE_H:
            g.homer = True
            say("HOME RUN!", "", 0xffd040)
            sfx("homer")
            sfx("cheer")
        else:
            g.wall = True                          # bounces off the wall
            scale = (FENCE - 0.2) / dist
            b[0] *= scale
            b[2] *= scale
            v[0] *= -0.35
            v[2] *= -0.35
            sfx("mitt")

    # bouncing on the ground
    if b[1] <= 0.12 and v[1] < 0:
        if g.land_d is None:
            g.land_d = dist
            g.land_fair = fair
        b[1] = 0.12
        v[1] = -v[1] * 0.35
        v[0] *= 0.6
        v[2] *= 0.6
        g.bounces += 1

    g.fly_t += d_t
    if g.bounces >= 3 or g.fly_t > 6:
        finish()


def finish():
    feet = int((g.land_d or 0) * FEET)
    if g.homer:
        g.homers += 1
        g.best = max(g.best, feet)
        say("HOME RUN!", str(feet) + " FT", 0xffd040)
    else:
        g.outs += 1
        if not g.land_fair:
            say("FOUL BALL", "out " + str(g.outs), 0xc0cbdc)
        elif g.wall:
            say("OFF THE WALL!", "so close - out " + str(g.outs), 0xe8a040)
        elif g.launch > 50:
            say("POP OUT", "out " + str(g.outs), 0xc0cbdc)
        elif g.land_d < 38:
            say("GROUND OUT", "out " + str(g.outs), 0xc0cbdc)
        else:
            say("FLY OUT", str(feet) + " FT - out " + str(g.outs), 0xc0cbdc)
        sfx("out")
    g.state = "result"
    g.timer = 0.0


def strike_out(msg):
    g.outs += 1
    say(msg, "out " + str(g.outs), 0xc84a3a)
    sfx("out")
    g.state = "result"
    g.timer = 0.0


# ---------------------------------------------------------------- update

def _update():
    g.timer += dt()

    if g.state == "title" or g.state == "over":
        if btnp(4):
            if g.state == "over":
                _init()
            start_pitch()
        return

    if g.state in ("windup", "pitch") and not g.swung:
        if btnp(4):
            swing()
        elif AUTO_SWING and g.state == "pitch" and t() >= g.plate_time - CONTACT:
            swing()

    if g.state == "windup":
        if g.timer >= RELEASE:
            release()

    elif g.state == "pitch":
        f = (t() - g.pitch_start) / g.flight
        g.ball = pitch_pos(f)
        if g.swung and g.hit_ok and t() >= g.swing_t + CONTACT:
            hit(g.err)                             # bat meets ball
        elif g.ball[2] > 1.3:                      # reached the catcher
            sfx("mitt")
            if g.swung:
                strike_out("SWING AND A MISS")
            else:
                say("TAKE", "no swing, no out", 0x8b9bb4)
                g.state = "result"
                g.timer = 0.0

    elif g.state == "flight":
        update_flight()

    elif g.state == "result":
        wait = 3.0 if g.homer and g.msg == "HOME RUN!" else 2.2
        if g.timer > wait or (g.timer > 0.6 and btnp(4)):
            if g.outs >= OUTS:
                g.state = "over"
                say("GAME OVER", str(g.homers) + " HOME RUNS", 0xffd040)
            else:
                start_pitch()


# ---------------------------------------------------------------- draw

def ctext(s, y, col):
    x = 160 - len(s) * 7 // 2
    text(s, x + 1, y + 1, 0x1c2238)
    text(s, x, y, col)


def banner(s, y, col):
    # broadcast-style strip so big messages read over the crowd
    w = len(s) * 7 + 24
    rect(160 - w // 2, y - 4, w, 20, 0x1c2238)
    rect(160 - w // 2, y + 15, w, 2, col)
    ctext(s, y, col)


def _draw():
    map_draw()

    # camera: behind the plate for the pitch, then follow the ball
    if g.state in ("flight", "result") and g.ball is not None and not (g.state == "result" and g.vel is None):
        # chase the ball from behind and above, but stay inside the park
        b = g.ball
        d = math.sqrt(b[0] * b[0] + b[2] * b[2]) + 0.001
        back = 9.0
        want = [b[0] - b[0] / d * back, max(2.5, b[1] * 0.6 + 4), b[2] - b[2] / d * back]
        wd = math.sqrt(want[0] * want[0] + want[2] * want[2])
        if wd > FENCE - 14:                    # don't follow it into the wall...
            want[0] *= (FENCE - 14) / wd
            want[2] *= (FENCE - 14) / wd
            want[1] = max(want[1], FENCE_H + 5)  # ...look over it instead
        k = min(1.0, 4.0 * dt())
        for i in range(3):
            g.cam_pos[i] += (want[i] - g.cam_pos[i]) * k
        c = g.cam_pos
        cam(c[0], c[1], c[2], b[0], b[1], b[2], 60)
    elif g.state == "title" or g.state == "over":
        cam_thing(map_thing("tv_cam"), 60)
    else:
        bc = map_thing("batter_cam")
        g.cam_pos = [bc.x, bc.y, bc.z]       # the chase cam starts from here after a hit
        cam_thing(bc, 55)

    # players
    p = g.pitcher
    if g.state in ("windup", "pitch"):
        pt = g.timer if g.state == "windup" else RELEASE + (t() - g.pitch_start)
        model("pitcher", p.x, p.y, p.z, ry=p.yaw, anim="pitch", t=pt)
    else:
        model("pitcher", p.x, p.y, p.z, ry=p.yaw, anim="idle", t=t())
    bt = g.batter
    since = t() - g.swing_t
    if since < 0.5:
        model("batter", bt.x, bt.y, bt.z, ry=bt.yaw, anim="swing", t=since)
    elif g.swung:
        model("batter", bt.x, bt.y, bt.z, ry=bt.yaw, anim="swing", t=0.5)
    else:
        model("batter", bt.x, bt.y, bt.z, ry=bt.yaw, anim="ready", t=t())

    # the ball + its shadow
    if g.ball is not None:
        b = g.ball
        r = 0.11 if g.state == "pitch" else 0.2   # a bit bigger in the air so you can track it
        sphere(b[0], b[1], b[2], r, 0xffffff)
        plane(b[0], 0.06, b[2], 0.3, 0.3, 0x2a3a2a, tex=False)

    # HUD
    rect(4, 4, 140, 16, 0x1c2238)
    text("HR " + str(g.homers) + "   OUTS " + str(g.outs) + "/" + str(OUTS), 9, 6, 0xffd040)
    if g.best > 0:
        best = "BEST " + str(g.best) + " FT"
        rect(312 - len(best) * 7, 4, len(best) * 7 + 8, 16, 0x1c2238)
        text(best, 316 - len(best) * 7, 6, 0xffffff)
    if g.state == "pitch":
        text(str(int(g.speed * 2.7)) + " MPH", 9, 24, 0xc0cbdc)

    if g.state == "title":
        banner("HOME RUN DERBY", 70, 0xffd040)
        ctext("SPACE to swing - time it with the pitch", 100, 0xffffff)
        ctext("early = pull left   late = push right", 116, 0xc0cbdc)
        ctext(str(OUTS) + " outs. how many can you hit out?", 132, 0xc0cbdc)
        if int(t() * 2) % 2 == 0:
            ctext("press SPACE to play ball", 170, 0xffd040)
        return

    if g.msg:
        banner(g.msg, 84, g.msg_col)
    if g.sub:
        ctext(g.sub, 100, 0xffffff)
    if g.state == "over":
        if g.best > 0:
            ctext("longest: " + str(g.best) + " FT", 116, 0xc0cbdc)
        if int(t() * 2) % 2 == 0:
            ctext("SPACE to play again", 170, 0xffd040)
    elif g.state in ("windup", "pitch"):
        text("SPACE: SWING", 9, 226, 0x8b9bb4)
