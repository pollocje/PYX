# BACKDOOR
# arrows / WASD: move     hold X: crouch (slower, harder to spot)     Z near a terminal: jack in
# A stealth/hacking prototype. A guard patrols in real time - including while you're in a
# terminal, so ducking in to hack is itself a risk, not a safe pause.
import math

MOVE_SPEED = 6.0
CROUCH_MUL = 0.5     # move speed while crouching (X)
WALL_H = 3.0
DOOR_HALF_X = 0.4   # the gap cut into the dividing wall in map.txt
DOOR_HALF_Z = 1.5
TRACE_LIMIT = 22.0  # seconds before a terminal session gets traced
REACH = 2.2         # how close you need to be to jack in

GUARD_SPEED = 3.0
GUARD_PAUSE = 1.2     # seconds spent looking around at each patrol end
GUARD_RANGE = 9.0
GUARD_RANGE_CROUCH = 5.0  # crouching shrinks how far the guard can spot you
GUARD_FOV = 70.0
ALERT_RATE = 0.8      # per second, fully in view
ALERT_DECAY = 0.45    # per second, out of view

# Each terminal's little filesystem and the door it opens. In a bigger level this would be
# one entry per "terminal" thing in the map, keyed by the thing's name.
TERMINAL_DATA = {
    "door_a": {
        "door": "door_a",
        "password": "4F2K",
        "files": {
            "notes.txt": "meeting moved to 0900\nshredder jammed again\n# temp pw: 4F2K - rotate this!!",
            "memo.txt": "reminder: badge audit friday\nfix the leak in server room b",
            "readme.txt": "ask IT before resetting anything\nthis terminal is logged",
        },
    },
}


class Game:
    pass


g = Game()


def _init():
    g.state = "play"
    start = map_thing("player_start")
    g.px, g.pz, g.face = start.x, start.z, start.yaw
    g.moving = False

    g.doors = {}
    for th in map_things("door"):
        g.doors[th.name] = {"x": th.x, "z": th.z, "locked": True}

    g.terminals = {}
    for th in map_things("terminal"):
        g.terminals[th.name] = {"x": th.x, "z": th.z}

    g.near = None
    g.cur_term = None
    g.buf = ""
    g.history = []
    g.trace = 0.0
    g.msg = ""
    g.msg_t = -10.0

    a = map_thing("guard")
    b = map_thing("guard_to")
    g.guard = {"x": a.x, "z": a.z, "face": a.yaw, "home": (a.x, a.z), "away": (b.x, b.z),
               "target": "away", "wait": 0.0}
    g.alert = 0.0


def say(s):
    g.msg = s
    g.msg_t = t()


# ---------------------------------------------------------------- movement

def blocked(x, z, r=0.4):
    if map_blocked(x, 0.05, z, r, 1.6):
        return True
    for d in g.doors.values():
        if d["locked"] and abs(x - d["x"]) < DOOR_HALF_X + r and abs(z - d["z"]) < DOOR_HALF_Z + r:
            return True
    return False


def yaw_to(dx, dz):
    return math.degrees(math.atan2(dx, -dz))


def update_play():
    mx = (1 if btn(1) else 0) - (1 if btn(0) else 0)
    mz = (1 if btn(3) else 0) - (1 if btn(2) else 0)
    g.moving = mx != 0 or mz != 0
    if g.moving:
        g.face = yaw_to(mx, mz)
        spd = MOVE_SPEED * (CROUCH_MUL if btn(5) else 1.0) * dt()
        if not blocked(g.px + mx * spd, g.pz):
            g.px += mx * spd
        if not blocked(g.px, g.pz + mz * spd):
            g.pz += mz * spd

    g.near = None
    for name, term in g.terminals.items():
        if (term["x"] - g.px) ** 2 + (term["z"] - g.pz) ** 2 < REACH * REACH:
            g.near = name
            break

    if g.near and btnp(4):
        open_terminal(g.near)

    all_open = all([not d["locked"] for d in g.doors.values()])
    if (g.px - 10) ** 2 + g.pz ** 2 < 2.5 and all_open:
        g.state = "win"
        say("")


# ---------------------------------------------------------------- terminal

def open_terminal(name):
    g.state = "terminal"
    g.cur_term = name
    g.buf = ""
    g.trace = 0.0
    term = TERMINAL_DATA[name]
    g.history = [
        "connecting to " + name.upper() + "...",
        "session open. type 'help' for commands.",
    ]


def close_terminal(traced):
    g.state = "play"
    g.cur_term = None
    if traced:
        say("CONNECTION TRACED")


def run_command(line):
    parts = line.strip().split()
    if not parts:
        return []
    c = parts[0].lower()
    args = parts[1:]
    term = TERMINAL_DATA[g.cur_term]
    files = term["files"]

    if c == "help":
        return ["commands: ls  cat <file>  grep <word> [file]  login <code>  exit"]
    if c == "ls":
        return sorted(files.keys())
    if c == "cat":
        if not args:
            return ["usage: cat <file>"]
        if args[0] not in files:
            return ["cat: " + args[0] + ": no such file"]
        return files[args[0]].split("\n")
    if c == "grep":
        if not args:
            return ["usage: grep <word> [file]"]
        word = args[0].lower()
        targets = [args[1]] if len(args) > 1 else sorted(files.keys())
        out = []
        for f in targets:
            if f not in files:
                out.append("grep: " + f + ": no such file")
                continue
            for ln in files[f].split("\n"):
                if word in ln.lower():
                    out.append(f + ": " + ln)
        return out if out else ["grep: no matches"]
    if c in ("login", "unlock"):
        if not args:
            return ["usage: " + c + " <code>"]
        if args[0] == term["password"]:
            g.doors[term["door"]]["locked"] = False
            return ["ACCESS GRANTED", term["door"] + " unlocked"]
        return ["ACCESS DENIED"]
    if c in ("exit", "logout", "quit"):
        g.want_exit = True
        return ["logging out..."]
    return ["unknown command: " + c]


# ---------------------------------------------------------------- guard

def update_guard():
    gd = g.guard
    tx, tz = gd["away"] if gd["target"] == "away" else gd["home"]
    if gd["wait"] > 0:
        gd["wait"] -= dt()
        return
    dx, dz = tx - gd["x"], tz - gd["z"]
    dist = math.sqrt(dx * dx + dz * dz)
    if dist < 0.15:
        gd["target"] = "home" if gd["target"] == "away" else "away"
        gd["wait"] = GUARD_PAUSE
    else:
        spd = GUARD_SPEED * dt()
        gd["x"] += dx / dist * spd
        gd["z"] += dz / dist * spd
        gd["face"] = yaw_to(dx, dz)


def can_see(gx, gz, gyaw, px, pz, max_dist, fov):
    dx, dz = px - gx, pz - gz
    dist = math.sqrt(dx * dx + dz * dz)
    if dist > max_dist:
        return False
    if dist > 0.05:
        diff = (yaw_to(dx, dz) - gyaw + 540) % 360 - 180
        if abs(diff) > fov / 2:
            return False
    steps = 6
    for i in range(1, steps):
        f = i / steps
        if blocked(gx + dx * f, gz + dz * f, 0.1):
            return False
    return True


def check_alert():
    gd = g.guard
    crouch = btn(5)
    rng = GUARD_RANGE_CROUCH if crouch else GUARD_RANGE
    if can_see(gd["x"], gd["z"], gd["face"], g.px, g.pz, rng, GUARD_FOV):
        g.alert = min(1.0, g.alert + ALERT_RATE * dt())
    else:
        g.alert = max(0.0, g.alert - ALERT_DECAY * dt())


def update_terminal():
    g.buf += key_chars()
    if len(g.buf) > 42:
        g.buf = g.buf[:42]
    if keyp("backspace"):
        g.buf = g.buf[:-1]
    if keyp("enter"):
        line = g.buf
        g.history.append("> " + line)
        g.want_exit = False
        if line.strip():
            g.history.extend(run_command(line))
        g.buf = ""
        g.history = g.history[-200:]
        if g.want_exit:
            close_terminal(False)
            return

    g.trace += dt()
    if g.trace >= TRACE_LIMIT:
        close_terminal(True)


def _update():
    if g.state in ("win", "caught"):
        if btnp(4):
            _init()
        return

    update_guard()
    check_alert()
    if g.alert >= 1.0:
        g.state = "caught"
        return

    if g.state == "play":
        update_play()
    elif g.state == "terminal":
        update_terminal()


# ---------------------------------------------------------------- draw

def ctext(s, y, col):
    x = 160 - len(s) * 7 // 2
    text(s, x + 1, y + 1, 0x1c2238)
    text(s, x, y, col)


def draw_terminal():
    cls(0x05070c)
    rect(0, 0, 320, 16, 0x10182c)
    text(g.cur_term.upper(), 6, 4, 0x40a0ff)

    barw = 96
    frac = min(1.0, g.trace / TRACE_LIMIT)
    col = 0x7a9a6a if frac < 0.6 else (0xe8a040 if frac < 0.85 else 0xc84a3a)
    text("TRACE", 320 - 10 - barw - 36, 4, 0x8b9bb4)
    rect(320 - 6 - barw, 4, barw, 8, 0x1c2238)
    rect(320 - 6 - barw, 4, int(barw * frac), 8, col)

    y = 22
    for ln in g.history[-18:]:
        text(ln[:44], 6, y, 0xc0cbdc)
        y += 9

    cursor = "_" if int(t() * 2) % 2 == 0 else " "
    text("> " + g.buf + cursor, 6, y + 5, 0x7ee787)
    text("you're still out in the open - this doesn't pause", 6, 230, 0x4a5578)

    if g.alert > 0.4 and int(t() * 4) % 2 == 0:
        rect(0, 0, 320, 3, 0xc84a3a)


def _draw():
    if g.state == "terminal":
        draw_terminal()
        return

    cls(0x10141c)
    fog(0x10141c, 10, 34)
    light(0.4, -1.0, 0.5, 0.35)
    cam(g.px, 10, g.pz + 9, g.px, 0.5, g.pz - 3, 60)

    map_draw()

    for d in g.doors.values():
        if d["locked"]:
            cube(d["x"], WALL_H / 2, d["z"], 0.6, WALL_H, DOOR_HALF_Z * 2, 0xc84a3a)

    for term in g.terminals.values():
        cube(term["x"], 0.9, term["z"], 0.8, 1.4, 0.5, 0x1c2238)
        cube(term["x"], 1.15, term["z"] + 0.05, 0.6, 0.75, 0.1, 0x40a0ff)

    g2 = map_thing("goal")
    cube(g2.x, 0.05, g2.z, 1.6, 0.1, 1.6, 0x7a9a6a)

    # the guard's vision cone, sketched as a dotted fan so you can read it at a glance
    gd = g.guard
    cone_col = 0xc84a3a if g.alert > 0.4 else 0x3a5a6a
    for i in range(-3, 4):
        a = math.radians(gd["face"] + i * (GUARD_FOV / 6))
        ex, ez = math.sin(a), -math.cos(a)
        for f in (0.35, 0.65, 0.95):
            dist = (GUARD_RANGE_CROUCH if btn(5) else GUARD_RANGE) * f
            cube(gd["x"] + ex * dist, 0.03, gd["z"] + ez * dist, 0.14, 0.03, 0.14, cone_col)

    cube(gd["x"], 0.8, gd["z"], 0.6, 1.6, 0.6, 0xe8a040, ry=gd["face"])
    cube(gd["x"] + math.sin(math.radians(gd["face"])) * 0.32, 1.3,
         gd["z"] - math.cos(math.radians(gd["face"])) * 0.32, 0.2, 0.2, 0.2,
         0xc84a3a if g.alert > 0.4 else 0xffffff)

    crouching = btn(5)
    ph = 1.0 if crouching else 1.6
    cube(g.px, ph / 2, g.pz, 0.6, ph, 0.6, 0xc0cbdc, ry=g.face)

    rect(4, 4, 90, 14, 0x000000)
    text("ARROWS move", 8, 6, 0xffd040)
    if crouching:
        text("CROUCH", 8, 24, 0x8b9bb4)

    # alert meter
    barw = 90
    rect(320 - 6 - barw, 4, barw, 10, 0x000000)
    acol = 0x7a9a6a if g.alert < 0.5 else (0xe8a040 if g.alert < 0.85 else 0xc84a3a)
    rect(320 - 6 - barw, 4, int(barw * g.alert), 10, acol)
    text("ALERT", 320 - 6 - barw - 38, 5, 0x8b9bb4)

    # radar: the room seen from above
    R = 60
    ox, oy = 320 - R - 4, 22
    rect(ox - 2, oy - 2, R + 4, R + 4, 0x1c2238)
    rect(ox, oy, R, R, 0x16202c)
    sc = R / 25.0
    rx = ox + int((g.px + 10.5) * sc)
    ry_ = oy + int((g.pz + 8.5) * sc)
    rect(rx - 1, ry_ - 1, 3, 3, 0xffffff)
    gx_ = ox + int((gd["x"] + 10.5) * sc)
    gz_ = oy + int((gd["z"] + 8.5) * sc)
    rect(gx_ - 1, gz_ - 1, 3, 3, 0xe8a040)

    if g.state == "play" and g.near:
        ctext("Z: JACK IN", 210, 0x40a0ff)

    if g.msg and t() - g.msg_t < 2.5:
        ctext(g.msg, 40, 0xc84a3a)

    if g.state == "win":
        ctext("DOOR UNLOCKED - MADE IT OUT", 110, 0xffd040)
        if int(t() * 2) % 2 == 0:
            ctext("Z to go again", 170, 0xc0cbdc)

    if g.state == "caught":
        ctext("SPOTTED!", 100, 0xc84a3a)
        ctext("mission failed", 116, 0xc0cbdc)
        if int(t() * 2) % 2 == 0:
            ctext("Z to try again", 170, 0xffd040)
