# OPERATOR
# Guide runners across a city shown as falling green code to a phone, then call it to get them out.
#
#   ARROWS       move the cursor on the code         ENTER   send the selected runner there
#   1 2 3 / TAB  pick a runner                       (or click the code to send them)
#   type a command and press ENTER:
#     RUN   warn them: wardens are near, dodge them        CALL  ring every phone in the city
#     GUN   one shot that drops a warden for a while       JUMP  vault single walls for a while
#     BIKE  move much faster for a while                   HELP  the code key again
#     DECODE  the decoder is blurred; this clears it for 7 seconds (costly)
#
# Reading the code:   street = lowercase letters    wall = digits     runner = their initial
#                     warden = (c) (r), drawn from textures/warden.png
#                     civilian = o                  about to turn = !
#                     phone = &, ringing = *
import math

TEST = None   # testing: (level, auto) jumps straight into a level; auto = the computer operates

COLS = 29
ROWS = 16
GX = 8        # where the code grid starts on screen
GY = 8
CW = 7        # one code cell, in screen pixels
CH = 10

# ---------------------------------------------------------------- the city, one map a job
MAPS = [
"""
#############################
#.....#.........#...........#
#..1..#..####...#...#####...#
#.....#..#..#.......#...#...#
#........#..#...#...#...#...#
#.....#..####...#...........#
###.###.........####...######
#...........#...............#
#...........#....W......#...#
#..####.....#...........#...#
#..#..#.....######..#####...#
#..#..#.............#.....P.#
#..####.....#.......#.......#
#...........#.......#.......#
#.......#...#...............#
#############################
""",
"""
#############################
#1....#...........#.....P...#
#.....#..######...#.........#
#..2..#..#....#...###...##..#
#.....#..#....#.........##..#
#........#....#..W..........#
###..###.###.##...######.####
#...................#.......#
#.####..####..####..#..###..#
#.#..#..#..#..#..#.....#.#..#
#.####..####..####..#..###..#
#...................#.......#
####.######..########..W....#
#........#..........#...##..#
#........#....P.....#...##..#
#############################
""",
"""
#############################
#1.2.3#.........#.......#...#
#.....#.###.###.#.#####.#.P.#
#.....#.#.....#...#...#.#...#
#.....#.#..W..#.#.#...#.....#
##.####.#.....#.#.##.##.#####
#.......###.###.#.......#...#
#.#####.........#####...#...#
#.#...#.#######.....#.W.....#
#.#...#.#.....#.###.#...###.#
#.##.##.#.....#.#.#.#####.#.#
#.......#.....#.#.#.......#.#
####.####.....#.#.#######.#.#
#.............#...........#.#
#.......#####.......W.....#P#
#############################
""",
"""
#############################
#.....#.........W.......#..P#
#.....#.####.#####.####.#...#
#.##..#.#..#.#...#.#..#.#.#.#
#.##....#..#.#.W.#.#..#...#.#
#.....#.##.#.##.##.#.##.###.#
###.###.....................#
#.....#.###.#.###.#.###.#####
#.###.#.#...#.#...#...#.....#
#.#.#...#.###.#.###.#.#####.#
#.#.###.#.....#.....#.......#
#.#.....#####.#####.###.###P#
#.#####.....#.....#...#.#...#
#1.2.3#.###.#.###.#.#.#.#.W.#
#.....#.....#.....#.#.....#.#
#############################
""",
]

# name, runners, civilians, decoder radius, how fast lit code fades, first turn, turn every, tip, warden chase speed
JOBS = [
    ("JOB 1", 1, 4, 6, 0.65, 28, 40, "Send KAI to a phone, then type CALL. The decoder is blurry: DECODE clears it for 7 seconds, but it eats bandwidth.", 2.2),
    ("JOB 2", 2, 6, 5, 0.75, 22, 26, "Wardens chase any runner they see. RUN makes a runner faster and steer around wardens.", 2.9),
    ("JOB 3", 3, 8, 4, 0.9, 16, 18, "Civilians show ! just before they turn into wardens.", 3.1),
    ("JOB 4", 3, 10, 2, 1.05, 12, 13, "The decoder only shows two cells around a runner.", 3.3),
]
NAMES = ["KAI", "ROO", "VEX"]
COSTS = {"RUN": 10, "CALL": 10, "BIKE": 25, "JUMP": 30, "GUN": 35, "DECODE": 40}
DECODE_TIME = 7.0

A_STREET = "abcdefghijmnpqstuwxyz"
A_WALL = "0123456789"
WARDEN_FRAMES = 2   # glyphs in textures/warden.png, 7x8 each

WALK = 2.6       # cells a second
RUN_SPEED = 3.5
BIKE_SPEED = 5.5
PATROL = 1.8
CIV = 1.1
SIGHT = 6
RING_TIME = 12.0
BW_MAX = 100.0
BW_REGEN = 5.0

C_HEAD = 0xe0ffe6
C_HI = 0x48ff78
C_MID = 0x1fb444
C_LO = 0x0f6e28
C_DIM = 0x073c14


class E:
    pass


g = E()
g.mode = "title"
g.job = 0
g.total = 0.0
g.title_t = 0.0


# ---------------------------------------------------------------- grid helpers
def wall(x, y):
    if x < 0 or y < 0 or x >= COLS or y >= ROWS:
        return True
    return g.grid[y * COLS + x] == 1


def cell(e):
    return (int(e.x + 0.5), int(e.y + 0.5))


def dist(a, b):
    return math.sqrt((a.x - b.x) * (a.x - b.x) + (a.y - b.y) * (a.y - b.y))


def los(ax, ay, bx, by):
    dx = abs(bx - ax)
    dy = -abs(by - ay)
    sx = 1 if ax < bx else -1
    sy = 1 if ay < by else -1
    err = dx + dy
    x = ax
    y = ay
    while True:
        if wall(x, y):
            return False
        if x == bx and y == by:
            return True
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x += sx
        if e2 <= dx:
            err += dx
            y += sy


def find_path(sx, sy, tx, ty, jump=False, avoid=None):
    if wall(tx, ty):
        return None
    n = COLS * ROWS
    prev = [-1] * n
    start = sy * COLS + sx
    goal = ty * COLS + tx
    prev[start] = start
    q = [start]
    h = 0
    while h < len(q):
        i = q[h]
        h += 1
        if i == goal:
            break
        x = i % COLS
        y = i // COLS
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx = x + d[0]
            ny = y + d[1]
            if wall(nx, ny):
                if not jump:
                    continue
                nx += d[0]   # vault one wall, if there's street just past it
                ny += d[1]
                if wall(nx, ny):
                    continue
            j = ny * COLS + nx
            if prev[j] != -1:
                continue
            if avoid is not None and j != goal and j in avoid:
                continue
            prev[j] = i
            q.append(j)
    if prev[goal] == -1:
        return None
    path = []
    i = goal
    while i != start:
        path.append((i % COLS, i // COLS))
        i = prev[i]
    path.reverse()
    return path


def step_along(e, speed):
    left = speed * dt()
    while e.path and left > 0:
        tx, ty = e.path[0]
        dx = tx - e.x
        dy = ty - e.y
        d = math.sqrt(dx * dx + dy * dy)
        if d <= left:
            e.x = tx
            e.y = ty
            e.path.pop(0)
            left -= d
        else:
            e.x += dx / d * left
            e.y += dy / d * left
            left = 0


def random_street(near=None, lo=0, hi=99):
    for k in range(200):
        x = int(rnd(COLS))
        y = int(rnd(ROWS))
        if wall(x, y):
            continue
        if near is not None:
            d = abs(x - near[0]) + abs(y - near[1])
            if d < lo or d > hi:
                continue
        return (x, y)
    return None


def say(msg):
    g.log = msg
    g.log_t = 0.0


# ---------------------------------------------------------------- starting a job
def start_job(k):
    g.job = k
    job = JOBS[k]
    rows = MAPS[k].strip("\n").split("\n")
    g.grid = [0] * (COLS * ROWS)
    g.seed = [0] * (COLS * ROWS)
    g.glow = [0.0] * (COLS * ROWS)
    g.phones = []
    g.crew = []
    g.wardens = []
    g.civs = []
    starts = {}
    for y in range(ROWS):
        for x in range(COLS):
            ch = rows[y][x]
            i = y * COLS + x
            g.seed[i] = int(rnd(997))
            if ch == "#":
                g.grid[i] = 1
            elif ch == "P":
                g.phones.append((x, y))
            elif ch == "W":
                g.wardens.append(new_warden(x, y))
            elif ch in "123":
                starts[int(ch) - 1] = (x, y)
    # sealed courtyards nobody can reach are just more wall
    s0 = starts[0][1] * COLS + starts[0][0]
    seen = [False] * (COLS * ROWS)
    seen[s0] = True
    q = [s0]
    while q:
        i = q.pop()
        for j in (i + 1, i - 1, i + COLS, i - COLS):
            if 0 <= j < COLS * ROWS and not seen[j] and g.grid[j] == 0:
                seen[j] = True
                q.append(j)
    for i in range(COLS * ROWS):
        if not seen[i]:
            g.grid[i] = 1
    for n in range(job[1]):
        c = E()
        c.name = NAMES[n]
        c.x, c.y = starts[n]
        c.path = []
        c.goal = None
        c.state = "idle"     # idle, walk, out, lost
        c.gun = 0
        c.jump = 0.0
        c.bike = 0.0
        c.warn = 0.0
        c.repath = 0.0
        c.flash = 0.0
        g.crew.append(c)
    for n in range(job[2]):
        p = random_street(starts[0], 7, 99)
        civ = E()
        civ.x, civ.y = p
        civ.path = []
        civ.glitch = -1.0
        civ.wait = rnd(2)
        g.civs.append(civ)
    g.drops = []
    for x in range(COLS):
        for k2 in range(2):
            g.drops.append([x, -rnd(ROWS * 1.5), 7 + rnd(9)])
    g.sel = 0
    g.cur = [g.crew[0].x + 2, g.crew[0].y]
    g.prompt = ""
    g.bw = BW_MAX
    g.ring = 0.0
    g.decode = 0.0
    g.t = 0.0
    g.next_turn = job[5]
    g.log = ""
    g.log_t = 0.0
    g.help = False
    g.auto_t = 0.0
    say("")


def new_warden(x, y):
    w = E()
    w.x = x
    w.y = y
    w.path = []
    w.state = "patrol"
    w.target = None
    w.stun = 0.0
    w.seen = 0.0
    w.repath = 0.0
    return w


# ---------------------------------------------------------------- commands from the console
def selected():
    return g.crew[g.sel]


def spend(cmd):
    cost = COSTS[cmd]
    if g.bw < cost:
        say("LOW BANDWIDTH: " + cmd + " NEEDS " + str(cost))
        sfx("deny")
        return False
    g.bw -= cost
    return True


def send(c, tx, ty):
    if c.state in ("out", "lost"):
        say(c.name + " IS " + ("OUT" if c.state == "out" else "CAUGHT"))
        sfx("deny")
        return
    sx, sy = cell(c)
    p = find_path(sx, sy, tx, ty, c.jump > 0)
    if p is None:
        say("NO PATH")
        sfx("deny")
        return
    c.path = p
    c.goal = (tx, ty)
    c.state = "walk"
    c.repath = 0.0
    sfx("send")
    say(c.name + " MOVING")


def run_command(text):
    cmd = text.strip().upper()
    c = selected()
    alive = c.state not in ("out", "lost")
    for i in range(len(g.crew)):
        if cmd == g.crew[i].name:
            pick(i)
            return
    if cmd == "HELP":
        g.help = not g.help
        return
    if cmd == "CALL":
        if g.ring > 0:
            say("ALREADY RINGING")
            return
        if spend("CALL"):
            g.ring = RING_TIME
            sfx("ring")
            say("PHONES RINGING")
        return
    if cmd == "DECODE":
        if g.decode > 0:
            say("ALREADY DECODING")
            return
        if spend("DECODE"):
            g.decode = DECODE_TIME
            sfx("load")
            say("DECODER CLEAR")
        return
    if cmd in ("RUN", "GUN", "JUMP", "BIKE"):
        if not alive:
            say(c.name + " IS " + ("OUT" if c.state == "out" else "CAUGHT"))
            sfx("deny")
            return
        if not spend(cmd):
            return
        if cmd == "RUN":
            c.warn = 9.0
            c.repath = 0.0
            say(c.name + " WARNED")
        elif cmd == "GUN":
            c.gun += 1
            say("GUN SENT TO " + c.name)
        elif cmd == "JUMP":
            c.jump = 14.0
            if c.goal:
                send(c, c.goal[0], c.goal[1])
            say("JUMP SENT TO " + c.name)
        else:
            c.bike = 12.0
            say("BIKE SENT TO " + c.name)
        sfx("load")
        c.flash = 0.6
        return
    if cmd != "":
        say("UNKNOWN COMMAND: " + cmd)
        sfx("deny")


def pick(i):
    if i < len(g.crew):
        g.sel = i
        c = g.crew[i]
        if c.state not in ("out", "lost"):
            g.cur = [int(c.x + 0.5), int(c.y + 0.5)]
        sfx("key")


def console_input():
    for ch in key_chars():
        if g.prompt == "" and ch in "123":
            pick(int(ch) - 1)
        elif ch == " " or ch.upper() in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            if len(g.prompt) < 12:
                g.prompt += ch.upper()
                sfx("key", 0.5)
    if keyp("backspace") and g.prompt:
        g.prompt = g.prompt[:-1]
    if keyp("escape"):
        g.prompt = ""
    if keyp("tab"):
        pick((g.sel + 1) % len(g.crew))
    if keyp("left"):
        g.cur[0] = max(0, g.cur[0] - 1)
    if keyp("right"):
        g.cur[0] = min(COLS - 1, g.cur[0] + 1)
    if keyp("up"):
        g.cur[1] = max(0, g.cur[1] - 1)
    if keyp("down"):
        g.cur[1] = min(ROWS - 1, g.cur[1] + 1)
    if mouse_btnp(0):
        mx = (mouse_x() - GX) // CW
        my = (mouse_y() - GY) // CH
        if 0 <= mx < COLS and 0 <= my < ROWS:
            g.cur = [mx, my]
            send(selected(), mx, my)
    if keyp("enter"):
        if g.prompt.strip():
            run_command(g.prompt)
            g.prompt = ""
        else:
            send(selected(), g.cur[0], g.cur[1])


def auto_operator():
    # testing: walk everyone to the nearest phone and ring it when they get there
    g.auto_t -= dt()
    if g.auto_t > 0:
        return
    g.auto_t = 0.5
    for i in range(len(g.crew)):
        c = g.crew[i]
        if c.state in ("out", "lost"):
            continue
        if c.gun == 0 and g.bw > 80:
            g.sel = i
            run_command("GUN")
        for w in g.wardens:
            if w.state == "chase" and w.target is c and c.warn <= 0:
                g.sel = i
                run_command("RUN")
        if c.state == "idle":
            best = None
            for p in g.phones:
                d = abs(p[0] - c.x) + abs(p[1] - c.y)
                if best is None or d < best[0]:
                    best = (d, p)
            if best[0] < 0.3:
                if g.ring <= 0:
                    run_command("CALL")
            else:
                g.sel = i
                send(c, best[1][0], best[1][1])


# ---------------------------------------------------------------- the simulation
def update_crew():
    for c in g.crew:
        if c.state in ("out", "lost"):
            continue
        c.flash = max(0.0, c.flash - dt())
        c.jump = max(0.0, c.jump - dt())
        c.bike = max(0.0, c.bike - dt())
        c.warn = max(0.0, c.warn - dt())
        if c.warn > 0 and c.goal:
            c.repath -= dt()
            if c.repath <= 0:
                c.repath = 0.4
                avoid = {}
                for w in g.wardens:
                    if w.stun > 0:
                        continue
                    wx, wy = cell(w)
                    for oy in (-1, 0, 1):
                        for ox in (-1, 0, 1):
                            avoid[(wy + oy) * COLS + wx + ox] = True
                sx, sy = cell(c)
                p = find_path(sx, sy, c.goal[0], c.goal[1], c.jump > 0, avoid)
                if p is not None:
                    c.path = p
        speed = WALK
        if c.warn > 0:
            speed = RUN_SPEED
        if c.bike > 0:
            speed = BIKE_SPEED
        step_along(c, speed)
        if not c.path and c.state == "walk":
            c.state = "idle"
            c.goal = None
            at_phone = (int(c.x + 0.5), int(c.y + 0.5)) in g.phones
            if at_phone and g.ring <= 0:
                say(c.name + " AT PHONE")
                sfx("arrive")
        if (int(c.x + 0.5), int(c.y + 0.5)) in g.phones and g.ring > 0 and abs(c.x - round(c.x)) < 0.2 and abs(c.y - round(c.y)) < 0.2:
            c.state = "out"
            c.path = []
            g.ring = 0.0
            say(c.name + " OUT")
            sfx("out")


def update_wardens():
    for w in g.wardens:
        if w.stun > 0:
            w.stun -= dt()
            if w.stun <= 0:
                w.state = "patrol"
                w.path = []
            continue
        # look for runners
        wx, wy = cell(w)
        spotted = None
        for c in g.crew:
            if c.state in ("out", "lost"):
                continue
            cx, cy = cell(c)
            if abs(cx - wx) + abs(cy - wy) <= SIGHT and los(wx, wy, cx, cy):
                if spotted is None or dist(w, c) < dist(w, spotted):
                    spotted = c
        if spotted is not None:
            if w.state != "chase":
                say("WARDEN CHASING " + spotted.name)
                sfx("alarm")
            w.state = "chase"
            w.target = spotted
            w.seen = 3.0
        elif w.state == "chase":
            w.seen -= dt()
            if w.seen <= 0 or w.target.state in ("out", "lost"):
                w.state = "patrol"
                w.path = []
        if w.state == "chase":
            w.repath -= dt()
            if w.repath <= 0:
                w.repath = 0.35
                tx, ty = cell(w.target)
                p = find_path(wx, wy, tx, ty)
                if p is not None:
                    w.path = p
            step_along(w, JOBS[g.job][8])
        else:
            if not w.path:
                p = random_street((wx, wy), 3, 10)
                if p is not None:
                    w.path = find_path(wx, wy, p[0], p[1]) or []
            step_along(w, PATROL)
        # an armed runner shoots first
        for c in g.crew:
            if c.state in ("out", "lost") or w.stun > 0:
                continue
            d = dist(w, c)
            cx, cy = cell(c)
            if c.gun > 0 and d < 3.2 and los(cx, cy, wx, wy):
                c.gun -= 1
                w.stun = 7.0
                w.state = "stun"
                w.path = []
                sfx("shot")
                say(c.name + " SHOT A WARDEN")
            elif d < 0.7:
                c.state = "lost"
                c.path = []
                sfx("lost")
                say(c.name + " CAUGHT")
                w.state = "patrol"
                w.path = []


def update_civs():
    for v in g.civs:
        if v.glitch >= 0:
            v.glitch -= dt()
            if v.glitch < 0:
                v.dead = True
                w = new_warden(int(v.x + 0.5), int(v.y + 0.5))
                g.wardens.append(w)
            continue
        v.wait -= dt()
        if not v.path and v.wait <= 0:
            vx, vy = cell(v)
            p = random_street((vx, vy), 1, 4)
            if p is not None:
                v.path = find_path(vx, vy, p[0], p[1]) or []
            v.wait = 1 + rnd(3)
        step_along(v, CIV)
    g.civs = [v for v in g.civs if not getattr(v, "dead", False)]
    # now and then a civilian near a runner turns into a warden
    g.next_turn -= dt()
    if g.next_turn <= 0:
        g.next_turn = JOBS[g.job][6]
        best = None
        for v in g.civs:
            if v.glitch >= 0:
                continue
            for c in g.crew:
                if c.state in ("out", "lost"):
                    continue
                d = dist(v, c)
                if 3 <= d <= 10 and (best is None or d < best[0]):
                    best = (d, v)
        if best is not None:
            best[1].glitch = 2.6
            best[1].path = []
            sfx("glitch")


def update_rain():
    decay = JOBS[g.job][4] * dt()
    glow = g.glow
    for i in range(len(glow)):
        if glow[i] > 0:
            glow[i] -= decay
    for d in g.drops:
        old = int(d[1])
        d[1] += d[2] * dt()
        new = int(d[1])
        for r in range(max(old, 0), min(new, ROWS - 1) + 1):
            glow[r * COLS + d[0]] = 1.0
        if d[1] > ROWS + 4:
            d[1] = -rnd(ROWS)
            d[2] = 7 + rnd(9)


def update_play():
    g.t += dt()
    g.log_t += dt()
    g.bw = min(BW_MAX, g.bw + BW_REGEN * dt())
    if g.ring > 0:
        g.ring -= dt()
        if g.ring <= 0:
            say("CALL ENDED")
    if g.decode > 0:
        g.decode -= dt()
        if g.decode <= 0:
            say("DECODER BLURRED")
            sfx("glitch", 0.5)
    if TEST and TEST[1]:
        auto_operator()
    else:
        console_input()
    update_crew()
    update_wardens()
    update_civs()
    update_rain()
    left = [c for c in g.crew if c.state not in ("out", "lost")]
    if not left:
        g.saved = len([c for c in g.crew if c.state == "out"])
        g.mode = "result"
        g.result_t = 0.0
        if g.saved > 0:
            g.total += g.t
        sfx("out" if g.saved else "lost")


# ---------------------------------------------------------------- game loop
def _init():
    psx(0, 0)
    if TEST:
        start_job(TEST[0])
        g.mode = "play"
        if len(TEST) > 2:
            g.mode = TEST[2]
            g.help = True
    else:
        g.mode = "title"
        g.total = 0.0
        music("hum", 0.35)


def _update():
    if g.mode == "title":
        g.title_t += dt()
        if keyp("enter") or mouse_btnp(0):
            g.mode = "brief"
            g.job = 0
            g.total = 0.0
            sfx("send")
    elif g.mode == "brief":
        if keyp("enter") or mouse_btnp(0):
            start_job(g.job)
            g.mode = "play"
            sfx("send")
    elif g.mode == "play":
        update_play()
    elif g.mode == "result":
        g.result_t += dt()
        if g.result_t > 0.8 and (keyp("enter") or mouse_btnp(0)):
            if g.saved == 0:
                g.mode = "brief"
            elif g.job + 1 < len(JOBS):
                g.job += 1
                g.mode = "brief"
            else:
                g.mode = "title"
            sfx("send")


# ---------------------------------------------------------------- drawing
def warden_glyph(x, y, frame, color):
    image("warden", x, y, 7, 8, frame * 7, 0, 7, 8, color)


def glow_color(v):
    if v > 0.9:
        return C_HEAD
    if v > 0.62:
        return C_HI
    if v > 0.38:
        return C_MID
    if v > 0.16:
        return C_LO
    return C_DIM


def bezel(x, y, w, h, label=None):
    rect(x, y, w, h, 0x2a2f2b)
    rect(x + 1, y + 1, w - 2, h - 2, 0x161a17)
    rect(x + 3, y + 3, w - 6, h - 6, 0x010401)
    if label:
        text(label, x + 5, y + 4, C_LO, small=True)


def draw_code():
    now = t()
    over = {}
    for v in g.civs:
        over[cell(v)] = "!" if v.glitch >= 0 else "o"
    for w in g.wardens:
        over[cell(w)] = "_" if w.stun > 0 else "W"
    for c in g.crew:
        if c.state not in ("out", "lost"):
            over[cell(c)] = c.name[0]
    ring = g.ring > 0
    for y in range(ROWS):
        py = GY + y * CH
        for x in range(COLS):
            i = y * COLS + x
            v = g.glow[i]
            s = g.seed[i]
            k = over.get((x, y))
            if k is None:
                if g.grid[i] == 1:
                    if v <= 0.05:
                        continue
                    ch = A_WALL[(s + int(now * 1.5 + s * 0.29)) % 10]
                elif (x, y) in g.phones:
                    if ring:
                        ch = "*"
                        v = 0.95 if int(now * 6) % 2 == 0 else 0.55
                    else:
                        if v <= 0.05:
                            continue
                        ch = "&"
                else:
                    if v <= 0.05:
                        continue
                    ch = A_STREET[(s + int(now * 3.5 + s * 0.37)) % len(A_STREET)]
            elif k == "W":
                if v <= 0.05:
                    continue
                warden_glyph(GX + x * CW, py, (s + int(now * 6)) % WARDEN_FRAMES, glow_color(max(v, 0.7)))
                continue
            elif k == "_":
                if v <= 0.05:
                    continue
                ch = "_"
            elif k == "o":
                if v <= 0.05:
                    continue
                ch = "o"
            elif k == "!":
                v = max(v, 0.7)
                if int(now * 9) % 3 == 0:
                    warden_glyph(GX + x * CW, py, s % WARDEN_FRAMES, glow_color(v))
                    continue
                ch = "!"
            else:
                ch = k
                v = max(v, 0.45)
            text(ch, GX + x * CW, py - 2, glow_color(v))
    # cursor
    cx = GX + g.cur[0] * CW
    cy = GY + g.cur[1] * CH
    col = 0xd8ffe0 if int(now * 3) % 2 == 0 else 0x6aff90
    rect(cx - 2, cy - 1, 3, 1, col)
    rect(cx - 2, cy - 1, 1, 3, col)
    rect(cx + CW - 2, cy - 1, 3, 1, col)
    rect(cx + CW, cy - 1, 1, 3, col)
    rect(cx - 2, cy + CH - 1, 3, 1, col)
    rect(cx - 2, cy + CH - 3, 1, 3, col)
    rect(cx + CW - 2, cy + CH - 1, 3, 1, col)
    rect(cx + CW, cy + CH - 3, 1, 3, col)


def draw_decoder():
    bezel(219, 2, 99, 92, "DECODER")
    c = selected()
    if c.state in ("out", "lost"):
        for k in range(40):
            rect(224 + int(rnd(86)), 14 + int(rnd(74)), 2, 1, 0x1a3a20)
        text("OUT" if c.state == "out" else "CAUGHT", 258 if c.state == "out" else 247, 46, 0xffd24a if c.state == "out" else C_LO)
        return
    R = JOBS[g.job][3]
    S = 5 if R >= 5 else (7 if R >= 3 else 11)
    size = (2 * R + 1) * S
    ox = 268 - size // 2
    oy = 52 - size // 2
    cx, cy = cell(c)
    if g.decode <= 0:
        draw_decoder_blur(c, R, S, ox, oy, cx, cy)
        return
    for dy in range(-R, R + 1):
        for dx in range(-R, R + 1):
            x = cx + dx
            y = cy + dy
            if x < 0 or y < 0 or x >= COLS or y >= ROWS:
                continue
            px = ox + (dx + R) * S
            py = oy + (dy + R) * S
            if wall(x, y):
                rect(px, py, S, S, 0x3c4a40)
            elif (x, y) in g.phones:
                rect(px, py, S, S, 0xffd24a if g.ring > 0 else 0x8a7a30)
            else:
                rect(px, py, S, S, 0x0d1a10)
    for lst, colr in ((g.civs, 0x9aa49c), (g.wardens, 0xff4a3a), (g.crew, 0x7affb0)):
        for e in lst:
            if lst is g.crew and e.state in ("out", "lost"):
                continue
            dx = e.x - cx
            dy = e.y - cy
            if abs(dx) > R + 0.4 or abs(dy) > R + 0.4:
                continue
            colx = colr
            if lst is g.civs and e.glitch >= 0:
                colx = 0xff4a3a if int(t() * 8) % 2 else 0x9aa49c
            if lst is g.wardens and e.stun > 0:
                colx = 0x6a2a22
            if lst is g.crew and e is c:
                colx = 0xffffff
            px = ox + int((dx + R) * S)
            py = oy + int((dy + R) * S)
            rect(px + 1, py + 1, S - 2, S - 2, colx)
    # this decoder rots each job: static
    junk = [0, 0, 20, 60][g.job]
    for k in range(junk):
        rect(223 + int(rnd(90)), 13 + int(rnd(78)), 1 + int(rnd(3)), 1, 0x2a5a32)
    # time left on the clear picture
    left = min(1.0, g.decode / DECODE_TIME)
    rect(222, 89, 93, 2, 0x0a1c0e)
    rect(222, 89, int(93 * left), 2, C_HI if g.decode > 2 or int(t() * 6) % 2 else C_LO)


def mix(a, b, f):
    # blend two 0xRRGGBB colors, f = 0 gives a, 1 gives b
    r = int(((a >> 16) & 255) * (1 - f) + ((b >> 16) & 255) * f)
    gg = int(((a >> 8) & 255) * (1 - f) + ((b >> 8) & 255) * f)
    bb = int((a & 255) * (1 - f) + (b & 255) * f)
    return (r << 16) | (gg << 8) | bb


def draw_decoder_blur(c, R, S, ox, oy, cx, cy):
    # the decoder out of focus: walls smear into each other, and anyone nearby is
    # only a grey smudge (no telling a warden from a civilian). DECODE clears it.
    for dy in range(-R, R + 1):
        for dx in range(-R, R + 1):
            x = cx + dx
            y = cy + dy
            if x < 0 or y < 0 or x >= COLS or y >= ROWS:
                continue
            n = 0
            k = 0
            for jy in (-1, 0, 1):
                for jx in (-1, 0, 1):
                    k += 1
                    if wall(x + jx, y + jy):
                        n += 1
            rect(ox + (dx + R) * S, oy + (dy + R) * S, S, S, mix(0x0b160d, 0x3a4a3e, n / k))
    now = t()
    for lst in (g.civs, g.wardens, g.crew):
        for e in lst:
            if lst is g.crew and e.state in ("out", "lost"):
                continue
            dx = e.x - cx
            dy = e.y - cy
            if abs(dx) > R + 0.4 or abs(dy) > R + 0.4:
                continue
            wob = math.sin(now * 3 + e.x * 1.7 + e.y) * S * 0.4
            px = ox + int((dx + R) * S + wob)
            py = oy + int((dy + R) * S - wob * 0.6)
            rect(px - S, py - S, S * 3, S * 3, 0x30a0b0a4)
            rect(px - S // 2, py - S // 2, S * 2, S * 2, 0x50a0b0a4)
    if int(now * 2) % 2 == 0:
        text("TYPE DECODE", 248, 85, C_LO, small=True)
    text("BLURRED", 274, 4, 0x6a3a32, small=True)


def draw_crew_panel():
    bezel(219, 97, 99, 77, "CREW")
    for i in range(len(g.crew)):
        c = g.crew[i]
        y = 111 + i * 20
        sel = i == g.sel
        if sel:
            rect(223, y - 2, 91, 19, 0x0c2412)
        status = {"idle": "WAIT", "walk": "MOVE", "out": "OUT", "lost": "LOST"}[c.state]
        if c.state == "walk" and c.warn > 0:
            status = "RUN"
        col = 0x7affb0 if c.state in ("idle", "walk") else (0xffd24a if c.state == "out" else 0x6a3a32)
        if c.flash > 0 and int(t() * 10) % 2:
            col = 0xffffff
        text(str(i + 1) + " " + c.name, 226, y, col)
        text(status, 286, y, col)
        gear = []
        if c.gun:
            gear.append("GUN" + ("x" + str(c.gun) if c.gun > 1 else ""))
        if c.jump > 0:
            gear.append("JUMP " + str(int(c.jump)))
        if c.bike > 0:
            gear.append("BIKE " + str(int(c.bike)))
        if c.warn > 0:
            gear.append("WARNED")
        text(" ".join(gear) if gear else "-", 226, y + 11, C_MID, small=True)


def draw_terminal():
    bezel(2, 177, 316, 61)
    blink = "_" if int(t() * 2.5) % 2 == 0 else " "
    text("> " + g.prompt + blink, 8, 180, C_HI)
    msg = g.log
    if g.log_t < 0.25 and int(g.log_t * 20) % 2:
        msg = ""
    text(msg[:43], 8, 193, 0xb8ffc8)
    text("RUN 10  CALL 10  BIKE 25  JUMP 30  GUN 35  DECODE 40  HELP", 8, 210, C_MID, small=True)
    text("ARROWS CURSOR  ENTER SEND  1-3 / TAB PICK RUNNER", 8, 217, C_LO, small=True)
    # bandwidth bar
    text("BANDWIDTH", 8, 227, C_LO, small=True)
    rect(48, 227, 152, 5, 0x0a1c0e)
    rect(48, 227, int(152 * g.bw / BW_MAX), 5, C_MID)
    if g.ring > 0:
        text("RINGING " + str(int(g.ring) + 1), 210, 226, 0xffd24a if int(t() * 4) % 2 else 0x8a7a30, small=True)
    mins = int(g.t) // 60
    secs = int(g.t) % 60
    text(str(mins) + ":" + ("0" if secs < 10 else "") + str(secs), 290, 226, C_LO, small=True)


def draw_help():
    rect(10, 10, 160, 140, 0xf0010401)
    rect(10, 10, 160, 1, C_LO)
    rect(10, 149, 160, 1, C_LO)
    draw_legend(16, 16, 1)
    text("TYPE HELP TO CLOSE", 16, 138, C_LO, small=True)


def draw_legend(x0, y0, cols=2):
    text("KEY", x0, y0, C_HI)
    rows = [
        ("abc", "street", C_MID),
        ("0123", "wall", C_MID),
        ("K R V", "your runners", 0x7affb0),
        ("W", "warden", C_HI),
        ("o", "civilian", C_MID),
        ("!", "about to turn", C_HEAD),
        ("&", "phone", C_MID),
        ("*", "phone ringing", C_HEAD),
    ]
    for k in range(len(rows)):
        r = rows[k]
        x = x0 + (k % cols) * 136
        y = y0 + 16 + (k // cols) * 13
        if r[0] == "W":
            for f in range(WARDEN_FRAMES):
                warden_glyph(x + f * 10, y + 2, f, r[2])
        else:
            text(r[0], x, y, r[2])
        text(r[1], x + 40, y, 0x8acf98)


def draw_room(sway):
    # the operator's corner of the ship: desk, a wall of monitors, the chair
    cls(0x010302)
    fog(0x010302, 4, 14)
    light(0.2, -0.5, -1, 0.45)
    cam(math.sin(sway * 0.2) * 0.8, 1.55, 3.6 - math.sin(sway * 0.13) * 0.4, 0, 1.25, 0, 60)
    cube(0, 0.72, -0.4, 3.6, 0.08, 1.1, 0x2a2e2a)
    cube(-1.6, 0.36, -0.4, 0.1, 0.72, 1.0, 0x1c201c)
    cube(1.6, 0.36, -0.4, 0.1, 0.72, 1.0, 0x1c201c)
    cube(0, 0.79, -0.2, 1.1, 0.05, 0.35, 0x161816)
    for r in range(2):
        for k in range(4):
            x = -1.35 + k * 0.9
            y = 1.2 + r * 0.66
            cube(x, y, -0.85, 0.84, 0.6, 0.12, 0x202420)
            flick = 0.8 + 0.2 * math.sin(sway * 3 + k * 2 + r)
            gcol = int(0x30 * flick) * 0x10000 + int(0xc8 * flick) * 0x100 + int(0x50 * flick)
            cube(x, y, -0.78, 0.74, 0.5, 0.02, gcol)
    cube(0, 2.9, -1.2, 5, 0.2, 0.2, 0x141714)
    for k in range(5):
        cyl(-2 + k, 0, -1.4, 0.06, 3, 0x111411)
    cyl(0.4, 0, 1.0, 0.06, 0.5, 0x202020)
    cube(0.4, 0.55, 1.0, 0.6, 0.1, 0.6, 0x3a1e18)
    cube(0.4, 0.95, 1.28, 0.6, 0.8, 0.1, 0x3a1e18)
    plane(0, 0, 0, 12, 12, 0x0a0c0a, tex=False)


def draw_title_rain():
    now = t()
    for x in range(0, 320, 9):
        sp = 22 + (x * 37 % 50)
        off = (x * 53) % 240
        head = (now * sp + off) % 300 - 30
        for k in range(10):
            y = int(head - k * 11)
            if y < 0 or y > 236:
                continue
            ch = A_STREET[(x + k + int(now * 4)) % len(A_STREET)]
            text(ch, x, y, C_HEAD if k == 0 else (C_LO if k < 4 else C_DIM))


def _draw():
    if g.mode == "title":
        draw_room(g.title_t)
        draw_title_rain()
        rect(100, 86, 120, 54, C_LO)
        rect(101, 87, 118, 52, 0x010401)
        text("OPERATOR", 132, 98, C_HEAD)
        if int(t() * 2) % 2 == 0:
            text("PRESS ENTER", 122, 122, C_HI)
        return
    cls(0x050806)
    if g.mode == "brief":
        job = JOBS[g.job]
        bezel(14, 10, 292, 220)
        text(job[0], 26, 24, C_HEAD)
        text("RUNNERS: " + ", ".join(NAMES[:job[1]]), 26, 40, C_MID)
        text("GOAL: GET THEM TO A RINGING PHONE", 26, 53, C_MID)
        words = job[7].split(" ")
        line = ""
        ly = 72
        for wd in words:
            if len(line) + len(wd) + 1 > 38:
                text(line, 26, ly, 0xb8ffc8)
                ly += 13
                line = wd
            else:
                line = (line + " " + wd).strip()
        text(line, 26, ly, 0xb8ffc8)
        draw_legend(26, 116)
        if int(t() * 2) % 2 == 0:
            text("PRESS ENTER", 122, 208, C_HI)
        return
    bezel(2, 2, 214, 172)
    draw_code()
    if g.help and g.mode == "play":
        draw_help()
    draw_decoder()
    draw_crew_panel()
    draw_terminal()
    if g.mode == "result":
        rect(30, 60, 160, 70, 0xe0010401)
        rect(30, 60, 160, 1, C_MID)
        rect(30, 129, 160, 1, C_MID)
        if g.saved:
            text("JOB COMPLETE", 68, 70, C_HEAD)
            text(str(g.saved) + " OF " + str(len(g.crew)) + " OUT", 76, 88, C_HI)
        else:
            text("JOB FAILED", 75, 70, 0xff7a6a)
            text("0 OF " + str(len(g.crew)) + " OUT", 76, 88, C_MID)
        if g.result_t > 0.8 and int(t() * 2) % 2 == 0:
            text("ENTER", 92, 110, C_HI)
