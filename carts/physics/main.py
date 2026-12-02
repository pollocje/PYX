# PHYSICS PLAYGROUND
# arrows / WASD: run     Z: jump     X: throw a ball
# The crates are brushes with PHYSICS turned on in the MAP tab.
# Throw balls at the red barrels!
import math

def _init():
    global me, face, balls, barrels, blown, shake, mover
    clear_bodies()      # forget old bodies, and put the crates back
    clear_fx()
    s = map_thing("player_start")
    me = char_body(s.x, s.y, s.z)   # stays upright, never tips over
    face = 0.0
    balls = []
    blown = 0
    shake = 0.0
    barrels = []
    for th in map_things("barrel"):
        barrels.append(box_body(th.x, th.y + 0.6, th.z, 0.8, 1.2, 0.8, mass=1, color=0xc84a3a))

    # a chain: each link is joined to the one before, the first one to the world
    for th in map_things("chain"):
        last = None
        for i in range(5):
            link = box_body(th.x, th.y - 0.25 - i * 0.5, th.z, 0.15, 0.5, 0.15, mass=0.5, color=0x8b9bb4)
            joint(link, last, th.x, th.y - i * 0.5, th.z)
            last = link
        ball = ball_body(th.x, th.y - 3.1, th.z, 0.6, mass=3, color=0x3a4466)
        joint(ball, last, th.x, th.y - 2.5, th.z)
        ball.push(12, 0, 6)

    # mass=0 doesn't fall: it only goes where you tell it
    mover = box_body(9, 0.25, 4, 3, 0.5, 3, mass=0, color=0xe8a040)

def blow_up(b):
    global blown, shake
    x, y, z = b.x, b.y, b.z
    b.remove()
    blown += 1
    shake = 0.4
    sfx("boom")
    burst("boom", x, y, z)
    burst("bits", x, y, z)
    explode(x, y, z, 6, 16)

def _update():
    global face, barrels, balls, shake
    shake = max(0, shake - dt())
    mx = (1 if btn(1) else 0) - (1 if btn(0) else 0)
    mz = (1 if btn(3) else 0) - (1 if btn(2) else 0)
    if mx != 0 or mz != 0:
        face = math.degrees(math.atan2(mx, -mz))
    me.vx = mx * 6
    me.vz = mz * 6
    if btnp(4) and me.on_ground:
        me.vy = 8
        sfx("jump")
        burst("dust", me.x, me.y + 0.1, me.z)
    if me.y < -10:
        _init()
        return

    if btnp(5):
        throw()

    # a platform that slides back and forth, carrying and pushing things
    mover.follow(9 + math.sin(t()) * 2, 0.25, 4)

    # barrels explode when something hits them hard
    for b in list(barrels):
        for other, speed in b.hits:
            if speed > 7:
                barrels.remove(b)
                blow_up(b)
                break
    for b in balls:
        for other, speed in b.hits:
            if speed > 4:
                sfx("thud", min(1, speed / 20))

def throw():
    f = math.radians(face)
    dx, dz = math.sin(f), -math.cos(f)
    b = ball_body(me.x + dx * 0.8, me.y + 1.2, me.z + dz * 0.8, 0.3, mass=1, color=0xffd040)
    b.push(dx * 18, 4, dz * 18)
    balls.append(b)
    sfx("throw", 0.6)
    if len(balls) > 20:
        balls.pop(0).remove()

def _draw():
    map_draw()      # the map, including the physics crates
    sx = (rnd(1) - 0.5) * shake
    cam(me.x * 0.7 + sx, me.y + 5, min(me.z + 7.5, 12.5), me.x * 0.7 + sx, me.y + 0.5, me.z - 2, 60)
    draw_bodies()   # everything made with box_body / ball_body, not me
    moving = abs(me.vx) + abs(me.vz) > 0.5
    model("player", me.x, me.y, me.z, ry=face, anim="walk" if moving else "idle", t=t())

    rect(4, 4, 122, 14, 0x000000)
    text("BARRELS " + str(len(barrels)) + " left", 8, 6, 0xffd040)
    text("Z jump   X throw", 204, 226, 0xffffff)
