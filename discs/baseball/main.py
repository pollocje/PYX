# HOME RUN DERBY
# SPACE (or Z) to swing. Time it so the bat meets the ball over the plate.
#   early swing = pulled to left field, late swing = pushed to right field
# You get 10 outs - anything that isn't a home run is an out.
#
# Everything here comes from the disc:
#   map.txt   the ballpark (MAP tab)        models/  batter + pitcher (MODEL tab)
#   sounds/   crack, cheer, crowd... (SOUND tab)
#
# The pitch follows a scripted path (so timing your swing is fair). Once it's hit,
# the ball is a real physics body: it bounces, spins, rolls and hits the walls.
import math
from pyx_ui import ui_verb_flash
from pyx_score import fmt_detail

FENCE = 75.0         # distance from home plate to the outfield wall
FENCE_H = 4.0        # wall height
GRAVITY = 20.0
BALL_BOUNCE = 0.45   # how lively the ball is (0 to 1)
AIR = 1.07           # extra speed off the bat, to make up for air drag
BALL_GRIP = 0.5      # friction with the grass and walls
CONTACT = 0.12       # seconds from pressing swing until the bat is over the plate
                     # (that's where the "swing" animation reaches the ball)
WINDOW = 0.14        # how early/late you can be and still hit it
RELEASE = 0.75       # when the pitcher lets go, in the "pitch" animation
OUTS = 10
CHALLENGE_STRIKES = 3
FEET = 4.2           # world units -> feet, for the distance readout
AUTO_SWING = False   # True = the CPU swings for you (handy for testing)


def max_outs():
    return CHALLENGE_STRIKES if challenge_mode() else OUTS


def out_word():
    return "strike" if challenge_mode() else "out"


class Game:
    pass


g = Game()


def _init():
    g.state = "title"
    g.timer = 0.0
    g.verb_t = 0.0
    g.over_t = 0.0
    g.submitted = False
    g.outs = 0
    g.homers = 0
    g.best = 0
    g.msg = ""
    g.sub = ""
    g.msg_col = 0xffffff
    g.ball = None
    g.body = None        # the physics ball, after a hit
    g.homer = False
    g.swing_t = -10.0
    g.swung = False
    g.cam_pos = [0.0, 9.0, 16.0]
    g.batter = map_thing("batter")
    g.pitcher = map_thing("pitcher")
    clear_bodies()
    gravity(GRAVITY)
    # a solid pitcher (mass 0 = never moves), so line drives can come back at them
    p = g.pitcher
    g.wall_p = box_body(p.x, p.y + 0.9, p.z, 0.7, 1.8, 0.5, mass=0)
    music("crowd", 0.35)
    if AUTO_SWING:
        start_pitch()
    elif challenge_mode():
        seed_rnd(challenge_seed())
        g.state = "verb"
        g.verb_t = 0.0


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
    if g.body is not None:
        g.body.remove()
        g.body = None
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
    # how far it would carry with no stands in the way (home runs are measured by this)
    vy = speed * math.sin(la)
    g.carry = flat * (vy + math.sqrt(vy * vy + 2 * GRAVITY * g.ball[1])) / GRAVITY
    flat *= AIR
    vy *= AIR ** 0.5
    b = ball_body(g.ball[0], g.ball[1], g.ball[2], 0.2, mass=0.3, model="ball",
                  bounce=BALL_BOUNCE, friction=BALL_GRIP)
    b.vx = math.sin(a) * flat
    b.vy = vy
    b.vz = -math.cos(a) * flat
    # backspin, around the axis across the ball's path
    b.wx = math.cos(a) * 1200
    b.wz = math.sin(a) * 1200
    g.body = b
    g.launch = launch
    g.state = "flight"
    g.fly_t = 0.0
    g.homer = False
    g.wall = False
    g.comeback = False
    g.ground_rule = False
    g.past = False                                  # already beyond the fence
    g.land_t = None
    g.land_d = None
    g.land_fair = True
    say(label, "", 0xffd040 if q > 0.75 else 0xc0cbdc)
    sfx("crack", 0.5 + 0.5 * q)


def track_ball():
    b = g.body
    g.ball = [b.x, b.y, b.z]


def update_flight(d):
    track_ball()
    g.fly_t += d
    b = g.ball
    dist = math.sqrt(b[0] * b[0] + b[2] * b[2])
    fair = abs(math.degrees(math.atan2(b[0], -b[2]))) <= 45

    # over the outfield wall?
    if not g.past and fair and dist >= FENCE + 2 and b[1] > FENCE_H:
        g.past = True
        if g.land_d is None:
            g.homer = True
            say("HOME RUN!", "", 0xffd040)
            sfx("homer")
            sfx("cheer")
        elif g.land_fair:
            g.ground_rule = True                   # bounced over

    # what did it bounce off?
    for other, speed in g.body.hits:
        if other is g.wall_p:
            g.comeback = True
            sfx("mitt")
            continue
        at_wall = not g.past and fair and dist > FENCE - 5 and b[1] > 0.6
        if at_wall:
            if not g.wall:
                sfx("mitt")
            g.wall = True
        elif g.land_d is None:                     # first touch of the ground (or the seats)
            g.land_d = dist
            g.land_fair = fair
            g.land_t = g.fly_t
        if speed > 5 and not at_wall:
            sfx("mitt", min(0.5, speed / 60))
    if g.land_d is None and b[1] < -1:             # left the ballpark entirely
        g.land_d = dist
        g.land_fair = fair
        g.land_t = g.fly_t

    # let it bounce and roll for a moment, then make the call
    if g.fly_t > 8 or (g.land_t is not None and g.fly_t - g.land_t > 1.6):
        finish()


def finish():
    if g.land_d is None:                           # still in the air somehow
        g.land_d = math.sqrt(g.ball[0] * g.ball[0] + g.ball[2] * g.ball[2])
    feet = int((g.carry if g.homer else g.land_d) * FEET)
    if g.homer:
        g.homers += 1
        g.best = max(g.best, feet)
        say("HOME RUN!", str(feet) + " FT", 0xffd040)
    else:
        g.outs += 1
        ow = out_word() + " " + str(g.outs)
        if not g.land_fair:
            say("FOUL BALL", ow, 0xc0cbdc)
        elif g.ground_rule:
            say("BOUNCED OVER", "doesn't count - " + ow, 0xe8a040)
        elif g.comeback:
            say("OFF THE PITCHER!", ow, 0xe8a040)
        elif g.wall:
            say("OFF THE WALL!", "so close - " + ow, 0xe8a040)
        elif g.launch > 50:
            say("POP OUT", ow, 0xc0cbdc)
        elif g.land_d < 38:
            say("GROUND OUT", ow, 0xc0cbdc)
        else:
            say("FLY OUT", str(feet) + " FT - " + ow, 0xc0cbdc)
        sfx("out")
    g.state = "result"
    g.timer = 0.0


def strike_out(msg):
    g.outs += 1
    say(msg, out_word() + " " + str(g.outs), 0xc84a3a)
    sfx("out")
    g.state = "result"
    g.timer = 0.0


# ---------------------------------------------------------------- update

def _update():
    d = min(dt(), 0.05)
    g.timer += d

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            start_pitch()
        return

    if g.state == "title":
        if btnp(4):
            if challenge_mode():
                seed_rnd(challenge_seed())
            start_pitch()
        return

    if g.state == "over":
        if not challenge_mode() and (t() - g.over_t) > 0.55 and btnp(4):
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
        update_flight(d)

    elif g.state == "result":
        if g.body is not None:
            track_ball()                           # it keeps rolling
        wait = 3.0 if g.homer and g.msg == "HOME RUN!" else 2.2
        if g.timer > wait or (g.timer > 0.6 and btnp(4)):
            if g.outs >= max_outs():
                g.state = "over"
                g.over_t = t()
                say("GAME OVER", str(g.homers) + " HOME RUNS", 0xffd040)
                if challenge_mode() and not g.submitted:
                    g.submitted = True
                    sc = max(0, min(6000, g.homers * 320 + int(g.best * 1.4))) if g.homers > 0 else max(0, min(6000, int(g.best * 0.5)))
                    detail = fmt_detail(str(g.homers) + " HR" + (" " + str(g.best) + "FT" if g.best > 0 else ""))
                    challenge_submit(sc, detail)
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
    if g.state in ("flight", "result") and g.ball is not None and not (g.state == "result" and g.body is None):
        # chase the ball from behind and above, but stay inside the park
        b = g.ball
        d = math.sqrt(b[0] * b[0] + b[2] * b[2]) + 0.001
        back = 9.0
        want = [b[0] - b[0] / d * back, max(2.5, b[1] * 0.6 + 4), b[2] - b[2] / d * back]
        if b[2] > -10:                         # near home (a ricochet): watch from behind the plate
            want = [b[0] * 0.7, 4.0, min(b[2] + back, 8.0)]
        wd = math.sqrt(want[0] * want[0] + want[2] * want[2])
        if wd > FENCE - 14:                    # don't follow it into the wall...
            want[0] *= (FENCE - 14) / wd
            want[2] *= (FENCE - 14) / wd
            want[1] = max(want[1], FENCE_H + 5)  # ...look over it instead
        k = min(1.0, 4.0 * min(dt(), 0.05))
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
        if g.body is not None:
            g.body.draw()                         # a bit bigger than the pitch so you can track it
        else:
            sphere(b[0], b[1], b[2], 0.11, 0xffffff)
        floor = map_floor(b[0], b[2], b[1])
        if floor is not None:
            plane(b[0], floor + 0.06, b[2], 0.3, 0.3, 0x2a3a2a, tex=False)

    # HUD
    lim = max_outs()
    hud_lbl = "STRIKES " if challenge_mode() else "OUTS "
    hud_str = "HR " + str(g.homers) + "   " + hud_lbl + str(g.outs) + "/" + str(lim)
    rect(4, 4, len(hud_str) * 7 + 12, 16, 0x1c2238)
    text(hud_str, 9, 6, 0xffd040)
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
        if challenge_mode():
            ctext("3 strikes. how many can you hit out?", 132, 0xc0cbdc)
        else:
            ctext(str(OUTS) + " outs. how many can you hit out?", 132, 0xc0cbdc)
        if int(t() * 2) % 2 == 0:
            ctext("press SPACE to play ball", 170, 0xffd040)
        return

    if g.msg:
        banner(g.msg, 84, g.msg_col)
    if g.sub:
        ctext(g.sub, 100, 0xffffff)
    if g.state == "verb":
        ui_verb_flash("SWING!", "TIME THE PITCH TO HIT HOME RUNS", g.verb_t / 0.9, 0xffd040)
        return

    if g.state == "over":
        if g.best > 0:
            ctext("longest: " + str(g.best) + " FT", 116, 0xc0cbdc)
        if not challenge_mode() and int(t() * 2) % 2 == 0:
            ctext("SPACE to play again", 170, 0xffd040)
    elif g.state in ("windup", "pitch"):
        text("SPACE: SWING", 9, 226, 0x8b9bb4)
