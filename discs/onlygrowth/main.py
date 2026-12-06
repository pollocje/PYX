# ONLY GROWTH
# Mission 1: GRAND OPENING. Conrad Vale's tower opens tonight, on top of what's left of Honest Ed's.
# The cell lives underneath it. He's throwing a party in the penthouse.
#
# Click to grab the mouse. WASD move, Shift run, Ctrl or C crouch, mouse look, left mouse shoot, R reload,
# E use (the board, elevators, the caterer's jacket). The map and everything in it are built by
# tools/onlygrowth/build.py.
import math

# ---------------------------------------------------------------- player
px, py, pz = 0.0, -8.0, 0.0
yaw, pitch = 180.0, 0.0
vy = 0.0
RADIUS, HEIGHT, STEP = 0.32, 1.7, 0.4
EYE, EYE_CROUCH = 1.6, 1.0
WALK, RUN, CROUCH = 3.0, 5.2, 1.6
SENS = 0.2
eye = EYE
hp = 100
hurt_t = -10.0
dead_t = 0.0
bob = 0.0

# ---------------------------------------------------------------- the gun: a pipe pistol, made in a basement
MAG = 6
ammo, spare = MAG, 18
reload_end = 0.0
shot_t = -10.0
kick = 0.0

# ---------------------------------------------------------------- mission
phase = "brief"       # brief -> go -> out -> done
disguised = False
alarm = 0.0           # seconds the building stays loud after gunfire
bystanders = 0
start_t = 0.0
done_t = 0.0
msg, msg_t = "", -10.0
reading = False       # the dossier on the mission board, open
ride = None           # an elevator ride in progress: (start time, from y, to y, x, z)

people = []           # everyone: dicts
props = []            # things drawn by code
glass = []
route = []
target = None
lvl_music = None
prompt = ""
use_fn = None
LEVELS = {"hideout": -8.0, "ground": 0.0, "penthouse": 60.0}

# ---------------------------------------------------------------- the city (penthouse only), fixed at start
towers = []


def say(s, secs=3.5):
    global msg, msg_t
    msg, msg_t = s, t() + secs


def forward():
    a = math.radians(yaw)
    return math.sin(a), -math.cos(a)


def look_dir():
    a, p = math.radians(yaw), math.radians(pitch)
    return math.cos(p) * math.sin(a), math.sin(p), -math.cos(p) * math.cos(a)


def zone():
    if py < -3:
        return "hideout"
    if py > 30:
        return "penthouse"
    if -16 < px < 16 and -34.6 < pz < 0:
        return "lobby" if px < 2 else "back"
    return "outside"


def _init():
    global px, py, pz, yaw, target, start_t
    people.clear()
    props.clear()
    glass.clear()
    route.clear()
    towers.clear()
    for th in map_things():
        k = th.type
        if k == "player_start":
            px, py, pz, yaw = th.x, th.y, th.z, th.yaw
        elif k in ("guest", "waiter", "guard", "worker", "comrade", "people"):
            add_person(k, th)
        elif k == "target":
            target = add_person("target", th)
        elif k == "route":
            route.append((th.x, th.y, th.z, th.yaw))  # yaw holds the wait, in seconds
        elif k == "glass":
            glass.append(th)
        else:
            props.append(th)
    # towers rising out of the smog, all round the penthouse
    seed_rnd(11)
    for i in range(46):
        a = rnd(math.pi * 2)
        d = 55 + rnd(230)
        w = 10 + rnd(18)
        h = 20 + rnd(110) * (1.0 if d > 90 else 0.6)
        towers.append((math.sin(a) * d - 0, math.cos(a) * d - 16, w, h, "tower" + str(1 + i % 3), rnd(40)))
    if DEBUG_VIEW >= 0:  # testing: start somewhere else, looking somewhere
        px, py, pz, yaw, pv = DEBUG_VIEWS[DEBUG_VIEW]
        global pitch
        pitch = pv
    psx(warp=0, wobble=0)  # no PSX texture warping or vertex wobble: too dizzying in first person
    start_t = t()
    say("THE BOARD. (E)", 6)


DEBUG_VIEW = -1
DEBUG_VIEWS = [(-1, -8, 8, 0, 0),         # 0 hideout, looking at the board
               (2, -8, 4, 160, 5),        # 1 hideout, looking south at the marquee
               (9, -5, -8, 0, 12),        # 2 the tunnel, going up
               (3.5, 0, -2, 0, 0),        # 3 back-of-house corridor
               (9, 0, -27, 20, 0),        # 4 service lobby, the carts
               (-3, 0, -2, 300, 4),       # 5 the lobby
               (-6, 0, 12, 20, 6),        # 6 Bloor at night
               (-13, 60, -22, 120, 0),    # 7 the party
               (-2, 60, -14, 200, 0),     # 8 the party, towards the windows
               (8, 60, -22, 30, 0),       # 9 the kitchen
               (-12, 60, -28, 100, 0),    # 10 the foyer
               (0, 60, -20, 230, 0)]      # 11 the study door, Vale
DEBUG_TEST = 0
_dbg = {"step": 0}


def debug_test():
    """Scripted checks for testing without a keyboard (DEBUG_TEST = 1: shoot Vale; 2: ride the service lift
    and walk out; 3: walk up the tunnel; 4: follow Vale round his route)."""
    global px, py, pz, yaw, pitch
    s = _dbg["step"]
    k = t() - start_t
    if DEBUG_TEST == 1:
        if s == 0 and k > 0.3:
            px, py, pz = target["x"] + 3, 60.0, target["z"] + 3
            _dbg["step"] = 1
        elif s in (1, 2) and k > 0.6 + s * 0.4:
            dx, dz = target["x"] - px, target["z"] - pz
            yaw = math.degrees(math.atan2(dx, -dz))
            pitch = math.degrees(math.atan2(1.3 - eye, math.sqrt(dx * dx + dz * dz)))
            fire()
            print("DBG shot", s, "target hp", target["hp"], "phase", phase, "rag", target["rag"] is not None)
            _dbg["step"] = s + 1
        elif s == 3 and k > 3:
            g = [p for p in people if p["kind"] == "guard" and p["y"] > 30]
            print("DBG guards", [p["state"] for p in g], "guests", [p["state"] for p in people if p["kind"] == "guest"][:4], "hp", hp)
            _dbg["step"] = 4
    elif DEBUG_TEST == 3:  # walk up the tunnel from the hideout
        if s == 0:
            px, py, pz, yaw = 9.0, -8.0, 0.5, 0.0
            _dbg["step"] = 1
        elif int(k) != _dbg.get("sec") and k > 0.5:
            _dbg["sec"] = int(k)
            print("DBG t", int(k), "pos", round(px, 2), round(py, 2), round(pz, 2), "zone", zone())
    elif DEBUG_TEST == 4:  # stand in the penthouse and follow Vale round his route
        if s == 0:
            px, py, pz = -14.0, 60.0, -2.0
            _dbg["step"] = 1
        elif int(k / 3) != _dbg.get("sec"):
            _dbg["sec"] = int(k / 3)
            print("DBG t", int(k), "vale", round(target["x"], 1), round(target["z"], 1), "leg", target["leg"])
    elif DEBUG_TEST == 2:
        if s == 0 and k > 0.3:
            px, py, pz = 13.5, 0.0, -33.3
            _dbg["step"] = 1
        elif s == 1 and k > 0.5:
            c = in_cab()
            print("DBG in cab", c.name if c else None)
            if c:
                start_ride(c)
            _dbg["step"] = 2
        elif s == 2 and k > 3.5:
            print("DBG after ride y", py, "x", px, "z", pz, "zone", zone(), "floor", map_floor(px, pz, py + 0.5))
            _dbg["step"] = 3
        elif s == 3 and int(k) != _dbg.get("sec"):  # walking out of the doors
            _dbg["sec"] = int(k)
            print("DBG t", int(k), "pos", round(px, 2), round(py, 2), round(pz, 2), "zone", zone())


MODELS = {"guest": ("guest_a", "guest_b", "guest_c"), "waiter": ("waiter",), "guard": ("guard",),
          "worker": ("worker",), "comrade": ("comrade_a", "comrade_b", "comrade_c"),
          "people": ("street_a", "street_b"), "target": ("developer",)}


def add_person(kind, th):
    n = len(people)
    m = MODELS[kind][n % len(MODELS[kind])]
    p = {"kind": kind, "name": th.name, "model": m, "x": th.x, "y": th.y, "z": th.z, "yaw": th.yaw,
         "home": (th.x, th.z, th.yaw), "hp": 60 if kind == "guard" else 30, "rag": None, "state": "idle",
         "anim_t": rnd(3), "walking": False, "next_shot": 0.0, "leg": 0, "wait_end": 0.0, "flee": None,
         "phase": rnd(10)}
    if kind == "people":  # a pair, chatting on the sidewalk
        q = p.copy()
        q["x"] += 0.9
        q["yaw"] = th.yaw + 180
        q["model"] = MODELS["people"][(n + 1) % 2]
        q["home"] = (q["x"], q["z"], q["yaw"])
        people.append(q)
        p["yaw"] = th.yaw
    people.append(p)
    return p


def blocked(x, y, z):
    return map_blocked(x, y + STEP, z, RADIUS, HEIGHT - STEP)


def in_cab():
    """The elevator you're standing in, or None."""
    for th in props:
        if th.type == "elevator" and abs(th.y - py) < 2 and abs(px - th.x) < 1.5 and -34.6 < pz < -32.1:
            return th
    return None


# ---------------------------------------------------------------- update
def _update():
    global yaw, pitch, px, py, pz, vy, eye, bob, reading, alarm, prompt, use_fn, ride
    d = dt()
    if dead_t:
        if t() - dead_t > 2 and (mouse_btnp(0) or keyp("space")):
            restart()
        return
    if phase == "done":
        return

    if DEBUG_TEST:
        debug_test()
    was_locked = mouse_locked()
    if mouse_btnp(0) and not was_locked:
        mouse_lock()
    if mouse_locked() and not ride:
        yaw = (yaw + mouse_dx() * SENS) % 360
        pitch = max(-85, min(85, pitch - mouse_dy() * SENS))
    alarm = max(0.0, alarm - d)

    if ride:
        update_ride()
        update_people(d)
        return
    if reading:
        if keyp("e") or keyp("escape") or mouse_btnp(0):
            reading = False
        return

    # move
    fx, fz = forward()
    rx, rz = -fz, fx
    mx = mz = 0.0
    if btn(2) or DEBUG_TEST == 3 or (DEBUG_TEST == 2 and _dbg["step"] >= 3): mx += fx; mz += fz
    if btn(3): mx -= fx; mz -= fz
    if btn(1): mx += rx; mz += rz
    if btn(0): mx -= rx; mz -= rz
    crouch = key("ctrl") or key("c")
    eye += ((EYE_CROUCH if crouch else EYE) - eye) * min(1, 12 * d)
    L = math.sqrt(mx * mx + mz * mz)
    moving = 0.0
    if L > 0:
        sp = (CROUCH if crouch else (RUN if key("shift") else WALK)) * d / L
        nx = px + mx * sp
        if not blocked(nx, py, pz):
            px = nx
        nz = pz + mz * sp
        if not blocked(px, py, nz):
            pz = nz
        moving = sp / d * L if d > 0 else 0
    bob += moving * d * 1.9
    f = map_floor(px, pz, py + STEP + 0.05)
    vy -= 20 * d
    py += vy * d
    if f is not None and py <= f:
        py, vy = f, 0.0
    if py < -30:  # fell out of the world somehow
        restart()
        return

    update_gun(d, was_locked)
    update_people(d)

    # what's in reach
    prompt, use_fn = "", None
    cab = in_cab()
    if cab:
        prompt, use_fn = "E  RIDE " + ("DOWN" if py > 30 else "UP"), lambda: start_ride(cab)
    for th in props:
        if abs(th.y - py) > 2.5:
            continue
        dd = (th.x - px) ** 2 + (th.z - pz) ** 2
        if th.type == "board" and dd < 4:
            prompt, use_fn = "E  READ THE BOARD", open_board
        elif th.type == "uniform" and dd < 3 and not disguised:
            prompt, use_fn = "E  TAKE THE CATERER'S JACKET", take_uniform
    if keyp("e") and use_fn:
        use_fn()

    if phase == "out" and zone() == "hideout":
        finish()


def open_board():
    global reading, phase
    reading = True
    if phase == "brief":
        phase = "go"


def take_uniform():
    global disguised
    disguised = True
    say("A CATERER'S JACKET. NOBODY LOOKS AT CATERERS.")


def start_ride(cab):
    global ride
    to = 60.0 if py < 30 else 0.0
    ride = (t(), py, to, px - cab.x, pz)
    sfx("elevator", 0.5)


def update_ride():
    global ride, px, py, pz
    st, fy, ty, ox, oz = ride
    k = t() - st
    if k > 1.1 and abs(py - ty) > 0.01:  # behind the closed doors: move
        cab = None
        for th in props:
            if th.type == "elevator" and abs(th.y - ty) < 1 and abs(th.x - (px - ox)) < 0.5:
                cab = th
        py = ty
        if cab:
            px = cab.x + ox
        global yaw
        yaw = 180.0  # facing the doors as they open
    if k > 2.2:
        ride = None
        sfx("ding", 0.6)
        if py > 30:
            say("FLOOR 61. THE PARTY." if not disguised else "FLOOR 61. YOU'RE STAFF NOW. ACT LIKE IT.")


# ---------------------------------------------------------------- the gun
def update_gun(d, was_locked):
    global ammo, spare, reload_end, shot_t, kick, pitch
    r = kick * min(1, 10 * d)
    pitch -= r
    kick -= r
    if reload_end and t() >= reload_end:
        n = min(MAG - ammo, spare)
        ammo += n
        spare -= n
        reload_end = 0.0
    if reading or not was_locked:
        return
    if keyp("r") and ammo < MAG and spare > 0 and not reload_end:
        reload_end = t() + 1.4
        sfx("reload", 0.5)
    if mouse_btnp(0) and not reload_end and t() - shot_t > 0.28:
        if ammo <= 0:
            sfx("dry_fire", 0.6)
            return
        ammo -= 1
        shot_t = t()
        kick += 3.5
        pitch += 3.5
        sfx("shot_pistol", 0.9)
        sfx("shot_pistol_boom", 0.6)
        fire()


def cam_pos():
    return px, py + eye + math.sin(bob) * 0.03, pz


def fire():
    global alarm
    cx, cy, cz = cam_pos()
    dx, dy, dz = look_dir()
    sp = 0.012
    dx += (rnd(2) - 1) * sp
    dy += (rnd(2) - 1) * sp
    dz += (rnd(2) - 1) * sp
    wall = raycast(cx, cy, cz, dx, dy, dz, 80)
    wd = wall.dist if wall else 80
    best, bd, head = None, wd, False
    for p in people:
        if p["rag"] or abs(p["y"] - py) > 8:
            continue
        hit = ray_person(cx, cy, cz, dx, dy, dz, p)
        if hit and hit[0] < bd:
            best, bd, head = p, hit[0], hit[1]
    if best:
        hx, hy, hz = cx + dx * bd, cy + dy * bd, cz + dz * bd
        burst("blood", hx, hy, hz)
        sfx("flesh", 0.7)
        hurt_person(best, 100 if head else 34, dx, dz, (hx, hy, hz))
    elif wall:
        burst("impact", wall.x, wall.y, wall.z)
        sfx("hit_wall", 0.5)
        if wall.body is not None and ragdoll_of(wall.body):
            wall.body.push(dx * 12, 0, dz * 12, (wall.x, wall.y, wall.z))
    alarm = 45.0
    hear_shot()


def ray_person(cx, cy, cz, dx, dy, dz, p):
    """Ray against a standing person (an upright cylinder, 0.28 m round, 1.8 m tall): (distance, headshot)."""
    ox, oz = cx - p["x"], cz - p["z"]
    a = dx * dx + dz * dz
    if a < 1e-9:
        return None
    b = 2 * (ox * dx + oz * dz)
    c = ox * ox + oz * oz - 0.28 * 0.28
    disc = b * b - 4 * a * c
    if disc < 0:
        return None
    s = (-b - math.sqrt(disc)) / (2 * a)
    if s < 0:
        return None
    y = cy + dy * s - p["y"]
    if y < 0 or y > 1.85:
        return None
    return s, y > 1.52


def hurt_person(p, dmg, dx, dz, at):
    global bystanders, phase
    p["hp"] -= dmg
    if p["state"] == "idle":
        p["state"] = "alert" if p["kind"] == "guard" else "flee"
    if p["hp"] > 0:
        return
    a = anim_now(p)
    p["rag"] = ragdoll(p["model"], p["x"], p["y"], p["z"], ry=p["yaw"], anim=a[0], t=a[1], mass=70,
                       stiff=("shin_l", "shin_r", "forearm_l", "forearm_r"))
    L = math.sqrt(dx * dx + dz * dz) or 1
    p["rag"].push(dx / L * 10, 2, dz / L * 10, at)
    if p is target:
        phase = "out"
        say("HE'S DOWN. GET OUT. BACK UNDER.", 6)
    elif p["kind"] in ("guest", "waiter", "worker", "people", "comrade"):
        bystanders += 1


def hear_shot():
    """Everyone on this level hears it. Guests run, guards come."""
    for p in people:
        if p["rag"] or abs(p["y"] - py) > 8:
            continue
        if p["kind"] == "guard":
            p["state"] = "alert"
        elif p["kind"] in ("guest", "waiter", "worker", "people", "target") and p["state"] == "idle":
            p["state"] = "flee"


# ---------------------------------------------------------------- people
def anim_now(p):
    if p["walking"]:
        return "walk", p["anim_t"] % 0.9
    return "idle", (t() + p["phase"]) % 3


def walk_to(p, x, z, speed, d):
    """Step towards (x, z); True when there."""
    dx, dz = x - p["x"], z - p["z"]
    L = math.sqrt(dx * dx + dz * dz)
    if L < 0.25:
        p["walking"] = False
        return True
    want = math.degrees(math.atan2(dx, -dz))
    diff = (want - p["yaw"] + 180) % 360 - 180
    p["yaw"] += max(-360 * d, min(360 * d, diff))
    s = min(speed * d, L)
    nx, nz = p["x"] + dx / L * s, p["z"] + dz / L * s
    if not map_blocked(nx, p["y"] + STEP, nz, 0.25, 1.3):
        p["x"], p["z"] = nx, nz
    elif not map_blocked(nx, p["y"] + STEP, p["z"], 0.25, 1.3):
        p["x"] = nx
    elif not map_blocked(p["x"], p["y"] + STEP, nz, 0.25, 1.3):
        p["z"] = nz
    p["walking"] = True
    p["anim_t"] += d * speed / 1.7 * 0.9
    return False


def sees_player(p):
    cx, cy, cz = cam_pos()
    ex, ey, ez = p["x"], p["y"] + 1.6, p["z"]
    dx, dy, dz = cx - ex, cy - ey, cz - ez
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L > 30:
        return False
    h = raycast(ex, ey, ez, dx, dy, dz, L)
    return h is None or h.dist > L - 0.3


def update_people(d):
    global hp, hurt_t, dead_t
    for p in people:
        if p["rag"]:
            continue
        if abs(p["y"] - py) > 8:  # another floor: they keep still
            continue
        st = p["state"]
        if p is target and st == "idle":
            walk_route(p, d)
        elif st == "flee":
            if p["flee"] is None:  # away from you, somewhere
                ax, az = p["x"] - px, p["z"] - pz
                L = math.sqrt(ax * ax + az * az) or 1
                p["flee"] = (p["x"] + ax / L * 8 + rnd(4) - 2, p["z"] + az / L * 8 + rnd(4) - 2)
            if walk_to(p, p["flee"][0], p["flee"][1], 4.2, d):
                p["state"] = "cower"
        elif st == "alert":
            dx, dz = px - p["x"], pz - p["z"]
            want = math.degrees(math.atan2(dx, -dz))
            diff = (want - p["yaw"] + 180) % 360 - 180
            p["yaw"] += max(-200 * d, min(200 * d, diff))
            p["walking"] = False
            dist = math.sqrt(dx * dx + dz * dz)
            if sees_player(p):
                if dist > 7:
                    walk_to(p, px, pz, 2.6, d)
                if t() >= p["next_shot"] and abs(diff) < 20:
                    p["next_shot"] = t() + 0.9 + rnd(0.8)
                    sfx("shot_pistol", 0.5)
                    burst("muzzle", p["x"] + math.sin(math.radians(p["yaw"])) * 0.5, p["y"] + 1.35,
                          p["z"] - math.cos(math.radians(p["yaw"])) * 0.5, 1, p["yaw"])
                    if rnd(1) < max(0.15, 0.75 - dist * 0.035):
                        hp -= 14 + int(rnd(10))
                        hurt_t = t()
                        sfx("hurt", 0.7)
                        if hp <= 0 and not dead_t:
                            dead_t = t()
                            mouse_lock(False)
            elif dist > 2:
                walk_to(p, px, pz, 2.6, d)
        else:
            p["walking"] = False


def walk_route(p, d):
    if not route:
        return
    x, y, z, wait = route[p["leg"] % len(route)]
    if t() < p["wait_end"]:
        p["walking"] = False
        return
    if walk_to(p, x, z, 1.2, d):
        p["leg"] += 1
        p["wait_end"] = t() + wait


# ---------------------------------------------------------------- the end
def finish():
    global phase, done_t
    phase = "done"
    done_t = t()
    mouse_lock(False)
    music("radio", 0.4)


def restart():
    global hp, dead_t, ammo, spare, reload_end, phase, disguised, alarm, bystanders, ride, reading, pitch
    hp, dead_t = 100, 0.0
    ammo, spare, reload_end = MAG, 18, 0.0
    phase, disguised, alarm, bystanders, ride, reading = "brief", False, 0.0, 0, None, False
    pitch = 0.0
    for p in people:
        if p["rag"]:
            p["rag"].remove()
    clear_fx()
    _init()


# ---------------------------------------------------------------- drawing
ATMOS = {  # sky/fog, fog near/far, ambient, music
    "hideout": (0x1e150e, 6, 42, 0.62, "radio"),
    "back": (0x1c241c, 4, 24, 0.66, "hum"),
    "lobby": (0x2c2c2a, 8, 40, 0.7, "hum"),
    "outside": (0x2a2230, 8, 50, 0.5, "wind"),
    "penthouse": (0xc4baa8, 30, 290, 0.72, "lounge"),
}


def _draw():
    global lvl_music
    z = zone()
    map_draw()
    sky, fn, ff, amb, mus = ATMOS[z]
    if alarm > 0 and z != "hideout":
        mus = None
    cls(sky)
    fog(sky, fn, ff)
    light(-0.3, -1, -0.45, amb)
    if mus != lvl_music:
        lvl_music = mus
        if mus:
            music(mus, 0.35 if mus != "lounge" else 0.3)
        else:
            music(None)
    cx, cy, cz = cam_pos()
    dx, dy, dz = look_dir()
    cam(cx, cy, cz, cx + dx, cy + dy, cz + dz, 70)

    if z == "penthouse":
        draw_city()
    draw_props(z)
    draw_people()
    draw_glass()
    draw_viewmodel()
    draw_hud(z)


def draw_city():
    # the smog: a flat sea far below, towers standing out of it
    plane(0, 40, -16, 1400, 1400, 0xa89c88, False)
    for x, z, w, h, tx, r in towers:
        cube(x, 40 + h / 2, z, w, h, w, 0xffffff, 0, r, 0, tx)
    # one more, being built, with a crane
    cube(-60, 70, -10, 14, 60, 14, 0x8a8a84, 0, 0, 0, False)
    cube(-60, 108, -10, 1, 16, 1, 0xd0a030)
    cube(-52, 116, -10, 18, 0.6, 0.6, 0xd0a030)


def draw_props(z):
    near = 70 if z == "penthouse" else 45
    for th in props:
        if abs(th.y - py) > 12:
            continue
        if (th.x - px) ** 2 + (th.z - pz) ** 2 > near * near:
            continue
        k = th.type
        if k == "light_tube":
            cube(th.x, th.y - 0.04, th.z, 0.16, 0.06, 1.3, 0xf4fff0)
        elif k == "bulbs":
            for i in range(8):
                x = th.x + i * 0.4
                sag = math.sin(i / 7 * math.pi) * 0.25
                on = (i * 7 + int(th.x)) % 5 != 0
                sphere(x, th.y - sag, th.z, 0.07, 0xffd890 if on else 0x5a4a30)
        elif k == "boxes":
            n = int(th.yaw) or 1
            for i in range(n):
                cube(th.x + ((i * 37) % 5 - 2) * 0.03, th.y + 0.3 + i * 0.6, th.z + ((i * 13) % 3 - 1) * 0.04,
                     0.8 - (i % 2) * 0.12, 0.6, 0.6, 0xffffff, 0, (i * 23) % 17 - 8, 0, "box")
        elif k == "cart":
            cube(th.x, th.y + 0.5, th.z, 0.6, 1.0, 1.0, 0xc0c4c8, 0, 0, 0, "chrome")
            cube(th.x, th.y + 1.02, th.z, 0.7, 0.04, 1.1, 0xf0f0ea)
        elif k == "uniform":
            if not disguised:
                cube(th.x, th.y + 1.5, th.z, 0.5, 0.7, 0.12, 0xf4f2ee)
                cube(th.x, th.y + 1.88, th.z, 0.3, 0.05, 0.05, 0x404040)
        elif k == "sculpture":
            s = 1.0 if th.name == "dog" else 0.45
            cube(th.x, th.y + 0.5, th.z, 1.2 * s + 0.3, 1.0, 1.2 * s + 0.3, 0xf2efe8)  # plinth
            y0 = th.y + 1.0
            c = 0xd8dce4
            for ox, oy, oz, r in ((0, 0.9, 0, 0.45), (0.55, 0.9, 0, 0.4), (-0.55, 0.9, 0, 0.4), (0.9, 1.5, 0, 0.35),
                                    (1.15, 1.95, 0, 0.3), (1.45, 1.95, 0, 0.22), (-0.95, 1.4, 0, 0.18),
                                    (0.55, 0.35, 0.25, 0.18), (0.55, 0.35, -0.25, 0.18), (-0.55, 0.35, 0.25, 0.18),
                                    (-0.55, 0.35, -0.25, 0.18), (1.15, 2.35, 0.18, 0.16), (1.15, 2.35, -0.18, 0.16)):
                sphere(th.x + ox * s, y0 + oy * s, th.z + oz * s, r * s, c)
        elif k == "art":
            a = math.radians(th.yaw)
            w, h = (1.6, 2.4) if th.name in ("portrait", "ugly_foyer") else (2.4, 2.4)
            if th.yaw == 90:
                cube(th.x, th.y, th.z, 0.06, h, w, 0xffffff, 0, 0, 0, th.name)
            else:
                cube(th.x, th.y, th.z, w, h, 0.06, 0xffffff, 0, 0, 0, th.name)
        elif k == "panel_art":
            cube(th.x, th.y + 1.6, th.z, 3.0, 3.2, 0.3, 0xf4f0e8, 0, th.yaw, 0)
            a = math.radians(th.yaw)
            ox, oz = math.cos(a) * 0.17, math.sin(a) * 0.17
            cube(th.x + ox, th.y + 1.8, th.z + oz, 1.5, 2.2, 0.04, 0xffffff, 0, th.yaw, 0, th.name)
            cube(th.x - ox, th.y + 1.8, th.z - oz, 1.5, 2.2, 0.04, 0xffffff, 0, th.yaw, 0, th.name)
        elif k == "stall":
            cube(th.x, th.y + 0.45, th.z, 3.0, 0.9, 1.2, 0x8a6a48, 0, 0, 0, "wood")
            cube(th.x, th.y + 2.4, th.z, 3.4, 0.08, 1.8, [0xc86a3a, 0x3a8a7a, 0xd8b040][int(th.x) % 3])
            for i in range(6):
                sphere(th.x - 1.2 + i * 0.5, th.y + 1.0, th.z + (i % 2) * 0.3, 0.16,
                       [0xd04030, 0xe0a030, 0x60a040, 0xe0d0a0][i % 4])
            cube(th.x - 1.6, th.y + 1.2, th.z - 0.8, 0.06, 2.4, 0.06, 0x3a3020)
            cube(th.x + 1.6, th.y + 1.2, th.z - 0.8, 0.06, 2.4, 0.06, 0x3a3020)
        elif k == "stringlight":
            for i in range(12):
                zz = th.z - 6 + i * 1.0
                sag = math.sin(i / 11 * math.pi) * 0.6
                sphere(th.x, th.y - sag, zz, 0.08, 0xffd27a if i % 4 else 0xff9a5a)
        elif k == "appliance":
            if th.name == "fridge":
                cube(th.x, th.y + 1.1, th.z, 0.9, 2.2, 1.2, 0xd8dce0, 0, 0, 0, "chrome")
                cube(th.x - 0.46, th.y + 1.5, th.z, 0.02, 0.5, 0.7, 0x3a6aa0)  # the screen, showing the fridge
                cube(th.x - 0.47, th.y + 1.5, th.z, 0.02, 0.3, 0.4, 0xdde4ea)
            else:
                cube(th.x, th.y + 0.25, th.z, 0.35, 0.5, 0.35, 0xe8ecf0, 0, 0, 0, "chrome")
                sphere(th.x, th.y + 0.55, th.z, 0.12, 0x9acd5a)
        elif k == "sauna":
            cube(th.x, th.y + 0.6, th.z, 1.6, 1.2, 2.6, 0xe4eef2)
            cube(th.x, th.y + 1.25, th.z, 1.4, 0.1, 2.4, 0x9ad0e8)
            cube(th.x, th.y + 1.6, th.z - 1.2, 1.5, 0.7, 0.2, 0xe4eef2)
        elif k == "elevator":
            pass


def draw_people():
    for p in people:
        if abs(p["y"] - py) > 12:
            continue
        if (p["x"] - px) ** 2 + (p["z"] - pz) ** 2 > 3600:
            continue
        if p["rag"]:
            p["rag"].draw()
            continue
        a, at = anim_now(p)
        if p["state"] == "cower":
            model(p["model"], p["x"], p["y"] - 0.35, p["z"], 1, p["yaw"], 0xffffff, "idle", at)
        else:
            model(p["model"], p["x"], p["y"], p["z"], 1, p["yaw"], 0xffffff, a, at)
        if p["kind"] == "waiter":  # a tray of champagne
            fx, fz = math.sin(math.radians(p["yaw"])), -math.cos(math.radians(p["yaw"]))
            cube(p["x"] + fx * 0.35 + fz * 0.25, p["y"] + 1.25, p["z"] + fz * 0.35 - fx * 0.25, 0.4, 0.03, 0.4, 0xd8dce0)


def draw_glass():
    for g in glass:
        if abs(g.y - py) > 8:
            continue
        L, H = g.yaw, g.pitch  # length along the wall, and height
        if g.name == "x":
            cube(g.x, g.y + H / 2, g.z + L / 2, 0.05, H, L, 0x48a8b8c0)
        else:
            cube(g.x + L / 2, g.y + H / 2, g.z, L, H, 0.05, 0x48a8b8c0)


def axes_to_euler(xa, ya, za):
    """cube() angles (degrees) that turn a box's own x, y, z axes onto these three directions.
    The engine applies its rotations in its own fixed order, so a camera's pitch and yaw can't be passed
    straight through once both are non-zero: work them out from the axes instead."""
    sy = max(-1.0, min(1.0, -za[0]))
    ry = math.asin(sy)
    rx = math.atan2(za[1], za[2])
    rz = math.atan2(ya[0], xa[0])
    return -math.degrees(rx), math.degrees(ry), -math.degrees(rz)


def draw_viewmodel():
    if dead_t or ride:
        return
    # the pipe pistol, in your right hand: a length of pipe, a block of a grip, tape
    cx, cy, cz = cam_pos()
    dx, dy, dz = look_dir()
    a = math.radians(yaw)
    rx, rz = math.cos(a), math.sin(a)        # right
    p = math.radians(pitch)
    ux, uy, uz = -math.sin(p) * math.sin(a), math.cos(p), math.sin(p) * math.cos(a)  # up
    since = t() - shot_t
    back = max(0.0, 0.08 - since * 0.5) if since < 0.2 else 0.0
    rl = 0.0
    if reload_end:
        k = 1 - (reload_end - t()) / 1.4
        rl = math.sin(k * math.pi) * 0.18
    sw = math.sin(bob) * 0.012

    def at(f, r, u):
        return (cx + dx * f + rx * r + ux * u, cy + dy * f + uy * u, cz + dz * f + rz * r + uz * u)

    # every piece turns with the camera, so the gun stays one solid thing
    rot = axes_to_euler((rx, 0.0, rz), (ux, uy, uz), (-dx, -dy, -dz))
    tl = math.radians(-12)  # the grip tilts back
    c, s_ = math.cos(tl), math.sin(tl)
    grip_rot = axes_to_euler((rx, 0.0, rz), (ux * c - dx * s_, uy * c - dy * s_, uz * c - dz * s_),
                             (-ux * s_ - dx * c, -uy * s_ - dy * c, -uz * s_ - dz * c))

    x, y, z = at(0.5 - back, 0.2 + sw, -0.19 - rl)
    cube(x, y, z, 0.035, 0.035, 0.26, 0x5a5650, *rot)
    x, y, z = at(0.41 - back, 0.2 + sw, -0.24 - rl)
    cube(x, y, z, 0.04, 0.1, 0.055, 0x3a2a20, *grip_rot)
    x, y, z = at(0.44 - back, 0.2 + sw, -0.18 - rl)
    cube(x, y, z, 0.045, 0.03, 0.05, 0x2a2a2a, *rot)
    x, y, z = at(0.62 - back, 0.2 + sw, -0.19 - rl)
    cube(x, y, z, 0.04, 0.04, 0.016, 0x8a8478, *rot)
    if since < 0.05:
        x, y, z = at(0.66, 0.2, -0.18)
        sphere(x, y, z, 0.04, 0xfff0b0)


def text_mid(s, y, c, small=False):
    w = len(s) * (4 if small else 7)
    text(s, 160 - w // 2, y, c, small)


def draw_hud(z):
    if phase == "done":
        k = min(1.0, (t() - done_t) / 2.0)
        rect(0, 0, 320, 240, (int(k * 235) << 24) | 0x0e0a08)
        if k >= 1:
            secs = int(done_t - start_t)
            text_mid("GRAND OPENING", 80, 0xe8d8b0)
            text_mid("CONTRACT CLOSED", 96, 0xb0a890)
            text_mid("TIME  " + str(secs // 60) + ":" + str(secs % 60).zfill(2), 124, 0x8a8478)
            text_mid("BYSTANDERS  " + str(bystanders), 138, 0x8a8478)
            text_mid("THE TOWER STILL STANDS.", 168, 0x6a6460, True)
        return
    if ride:
        k = t() - ride[0]
        a = min(1.0, k / 0.6) if k < 1.6 else max(0.0, 1 - (k - 1.6) / 0.6)
        rect(0, 0, 320, 240, (int(a * 255) << 24) | 0x0a0a0a)
        fl = 1 + int(min(1, max(0, (k - 0.6) / 1.0)) * 60)
        if ride[2] < ride[1]:
            fl = 62 - fl
        if 0.5 < k < 1.8:
            text_mid(str(max(1, fl)), 112, 0xd0a040)
        return
    k = max(0.0, 1 - (t() - hurt_t) / 0.5) * 0.5 + max(0.0, (50 - hp) / 50) * 0.2
    if k > 0.01:
        rect(0, 0, 320, 240, (int(k * 255) << 24) | 0x7a0000)
    if dead_t:
        k = min(1.0, (t() - dead_t) / 1.5)
        rect(0, 0, 320, 240, (int(k * 220) << 24) | 0x050505)
        if k >= 1:
            text_mid("YOU'RE DONE", 104, 0xb03030)
            if t() - dead_t > 2:
                text_mid("click to try again", 124, 0x8a8478)
        return
    if reading:
        draw_dossier()
        return
    rect(159, 119, 2, 2, 0xc0e0e0e0)
    text(str(ammo) + " / " + str(spare), 270, 224, 0xb0a890, True)
    if reload_end:
        text("RELOADING", 266, 216, 0x8a8478, True)
    obj = {"brief": "READ THE BOARD", "go": "KILL CONRAD VALE  (PENTHOUSE)", "out": "GET BACK UNDERGROUND"}[phase]
    text(obj, 6, 6, 0x9a9488, True)
    if disguised:
        text("CATERER", 6, 14, 0x6a8a7a, True)
    if alarm > 0 and z != "hideout":
        text("ALARM", 6, 22 if disguised else 14, 0xc04030, True)
    if prompt:
        text_mid(prompt, 150, 0xe8e0c8, True)
    if t() < msg_t:
        text_mid(msg, 196, 0xe8dcc0, True)
    if not mouse_locked():
        text_mid("click to look around", 230, 0x6a6460, True)


def draw_dossier():
    rect(0, 0, 320, 240, 0xd0100c0a)
    rect(40, 26, 240, 188, 0xe6dfcc)
    rect(40, 26, 240, 14, 0x9a2a22)
    text("CONTRACT 1:  GRAND OPENING", 48, 29, 0xf0e8d0, True)
    y = 48
    for s, c in (("TARGET   CONRAD VALE, DEVELOPER", 0x1a1a1a),
                 ("", 0),
                 ("HE BOUGHT THE BLOCK, SOLD THE CITY ON", 0x3a3430),
                 ("'MIXED INCOME', AND POURED HIS TOWER", 0x3a3430),
                 ("ON TOP OF US. TONIGHT HE OPENS IT WITH", 0x3a3430),
                 ("A PARTY IN THE PENTHOUSE. FLOOR 61.", 0x3a3430),
                 ("", 0),
                 ("- THE TUNNEL COMES UP IN HIS UTILITY ROOM", 0x5a4a40),
                 ("- THE SERVICE LIFT HAS NO CARD READER", 0x5a4a40),
                 ("- CATERERS GO WHERE THEY LIKE", 0x5a4a40),
                 ("- HE WALKS HIS PARTY. HE NEVER SITS.", 0x5a4a40),
                 ("", 0),
                 ("THEN COME HOME.", 0x9a2a22)):
        text(s, 50, y, c, True)
        y += 10
    text("E  CLOSE", 236, 202, 0x6a6460, True)
