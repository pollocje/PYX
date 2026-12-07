# KERRYSIM
# Prom night at Westmere High. They crown Kerry queen, and then the bucket tips.
# What's left of the night is hers: lift things with her mind and throw them, knock the crowd flat,
# blow the doors off, set the place burning.
#   WASD move   MOUSE look   LEFT (hold) lift, let go to throw   WHEEL nearer/further
#   RIGHT shove (later)   F burn (later)   SPACE skip the crowning   ESC let go of the mouse
import math

SENS = 0.2
WALK = 2.5
RADIUS, HEIGHT, STEP = 0.3, 1.7, 0.4
CAM_DIST = 3.4
THROW = 27.0

# powers, unlocked by how much havoc she's caused
POWERS = (("LIFT", 0, "LEFT"), ("SHOVE", 300, "RIGHT"), ("BURN", 900, "F"), ("HEAVY", 1800, ""))
GYM_DOORS = (0, 1)   # brush numbers of the gym's double doors (tools/kerrysim/build.py puts them first)
FIRE_EXIT = 2

MODELS_STUDENT = ("girl_0", "boy_0", "girl_1", "boy_1", "girl_2", "boy_2", "girl_3", "boy_3", "girl_4", "boy_4",
                  "girl_5", "boy_5", "girl_6", "girl_7")
MODELS_TEACHER = ("teacher_0", "teacher_1")
PROPS = {  # thing type: (size x, y, z, mass, model)
    "table": (1.5, 0.8, 1.5, 3.0, "table"),
    "punch": (2.2, 0.95, 0.8, 4.0, "punch"),
    "dj": (2.4, 1.1, 0.9, 6.0, "dj"),
    "speaker": (0.8, 1.5, 0.6, 3.0, "speaker"),
    "trash": (0.55, 0.95, 0.55, 1.0, "trash"),
    "throne": (0.9, 1.55, 0.8, 2.0, "throne"),
}


TEST = []  # testing: [(seconds after the snap, action, value), ...] plays itself; see run_test()


class G:
    pass


g = G()


def _init():
    psx(0, 0)
    gravity(20)
    clear_bodies()
    clear_fx()
    stop_sounds()
    g.state = "intro"
    g.t = 0.0
    g.mood = 0.0          # 0 prom, 1 after
    g.yaw = 180.0
    g.pitch = -8.0
    g.kyaw = 180.0        # the way Kerry faces
    g.walk_t = 0.0
    g.moving = False
    g.vy = 0.0
    g.bloody = False
    g.havoc = 0
    g.level = 0
    g.down = 0
    g.held = None         # [body, ragdoll or None, distance]
    g.flying = []         # [body, until, ragdoll or None]
    g.fires = []
    g.prints = []
    g.pools = []
    g.msgs = []           # [text, until]
    g.shake = 0.0
    g.flash = 0.0
    g.shove_t = 0.0
    g.fire_t = 0.0
    g.hold_snd = 0.0
    g.step_d = 0.0
    g.foot = 1
    g.drips = [[rnd(320), rnd(60), 3 + rnd(10)] for i in range(7)]
    g.doors_shut = False
    g.doors_blown = False
    g.paused = False
    g.bucket_rz = 0.0
    g.crown = False
    g.cam = (0.0, 2.0, 6.0)
    g.scream_t = 0.0
    g.people = []
    g.things = []
    g.test_walk = False
    g.test_i = 0
    g.play_t = 0.0
    s = map_thing("spawn")
    g.px, g.py, g.pz = s.x, s.y, s.z
    for th in map_things():
        if th.type in PROPS:
            add_prop(th.type, th.x, th.y, th.z, th.yaw)
        elif th.type == "car":
            sx, sy, sz = 1.8, 1.4, 4.2
            b = box_body(th.x, th.y + sy / 2 + 0.01, th.z, sx, sy, sz, mass=12, model="car_" + str(int(th.name[1:]) % 6))
            b.yaw = th.yaw
            b.kind = "car"
        elif th.type == "limo":
            b = box_body(th.x, th.y + 0.71, th.z, 1.9, 1.4, 7.0, mass=20, model="limo")
            b.yaw = th.yaw
            b.kind = "car"
        elif th.type in ("student", "teacher"):
            add_person(th)
        else:
            g.things.append(th)
    for i in GYM_DOORS:
        map_show(i, False)
    music("prom", 0.55)


def add_prop(kind, x, y, z, yaw):
    sx, sy, sz, mass, m = PROPS[kind]
    b = box_body(x, y + sy / 2 + 0.01, z, sx, sy, sz, mass=mass, model=m)
    b.yaw = yaw
    b.kind = kind
    if kind == "table":  # four chairs round it, facing in
        for i in range(4):
            a = math.radians(i * 90 + 45)
            c = box_body(x + math.sin(a) * 1.15, y + 0.48, z - math.cos(a) * 1.15, 0.45, 0.95, 0.45, mass=0.6, model="chair")
            c.yaw = i * 90 + 45
            c.kind = "chair"


def add_person(th):
    n = len(g.people)
    teacher = th.type == "teacher"
    m = MODELS_TEACHER[n % 2] if teacher else MODELS_STUDENT[n % len(MODELS_STUDENT)]
    g.people.append({"x": th.x, "y": th.y, "z": th.z, "yaw": th.yaw, "model": m, "zone": th.name,
                     "state": "dance" if th.name == "-" else "idle", "rag": None, "walking": False,
                     "anim_t": rnd(3), "phase": rnd(10), "goal": None, "burn": 0.0, "teacher": teacher})


# ---------------------------------------------------------------- little helpers
def say(s, secs=3.0):
    g.msgs.append([s, t() + secs])


def look_dir():
    cy, sy = math.cos(math.radians(g.yaw)), math.sin(math.radians(g.yaw))
    cp, sp = math.cos(math.radians(g.pitch)), math.sin(math.radians(g.pitch))
    return sy * cp, sp, -cy * cp


def blocked(x, y, z):
    return map_blocked(x, y + STEP, z, RADIUS, HEIGHT - STEP)


def add_havoc(n):
    g.havoc += n
    lv = 0
    for i in range(len(POWERS)):
        if g.havoc >= POWERS[i][1]:
            lv = i
    if lv > g.level:
        g.level = lv
        p = POWERS[lv]
        sfx("unlock", 0.7)
        if p[2]:
            say("NEW POWER: " + p[0] + "  (" + p[2] + ")", 4)
        else:
            say("NOTHING IS TOO HEAVY NOW. EVEN THE CARS.", 4)


def anim_now(p):
    if p["walking"]:
        return "run", p["anim_t"] % 0.6
    return "idle", (t() + p["phase"]) % 3


def scream():
    if t() > g.scream_t:
        g.scream_t = t() + 0.35 + rnd(0.5)
        sfx("scream" if rnd(1) < 0.5 else "scream2", 0.35 + rnd(0.25))


# ---------------------------------------------------------------- people
def knock(p, vx, vy, vz, at=None):
    """A person goes over: limp, flung along (vx, vy, vz)."""
    if p["rag"]:
        return
    a = anim_now(p)
    p["rag"] = ragdoll(p["model"], p["x"], p["y"], p["z"], ry=p["yaw"], anim=a[0], t=a[1], mass=60,
                       stiff=("shin_l", "shin_r", "forearm_l", "forearm_r"))
    p["rag"].push(vx * 60, vy * 60, vz * 60, at if at else (p["x"], p["y"] + 1.1, p["z"]))
    burst("gore", p["x"], p["y"] + 1.2, p["z"])
    sfx("flesh", 0.8)
    if rnd(1) < 0.6:
        sfx("zdie", 0.5)
    g.down += 1
    if TEST:
        print("DBG knock", round(p["x"], 1), round(p["z"], 1))
    g.pools.append([p, 0.0])
    add_havoc(60)
    panic(p["x"], p["z"], 12)


def panic(x, z, r):
    """Everyone near (x, z) runs."""
    for p in g.people:
        if p["rag"] or p["state"] in ("flee", "burn", "trapped"):
            continue
        if (p["x"] - x) ** 2 + (p["z"] - z) ** 2 < r * r:
            p["state"] = "flee"
            p["goal"] = None
            if rnd(1) < 0.4:
                scream()


def flee_goal(p):
    """Where a running person heads: out of the gym, out of the school, away across the lot."""
    if p["z"] < 11.8:  # in the gym
        if g.doors_shut:
            return (rnd(3.6) - 1.8, 10.6)
        return (rnd(2.4) - 1.2, 13.5)
    if p["z"] < 17:  # the hallway: the front doors
        if abs(p["x"]) < 2.2:
            return (rnd(3) - 1.5, 21)
        return (rnd(2) - 1, 14.6)
    ax = p["x"] - g.px
    return (max(-37, min(37, p["x"] + (8 if ax > 0 else -8) + rnd(6) - 3)), min(60, p["z"] + 6 + rnd(8)))


def walk_to(p, x, z, speed, d):
    dx, dz = x - p["x"], z - p["z"]
    L = math.sqrt(dx * dx + dz * dz)
    if L < 0.35:
        p["walking"] = False
        return True
    want = math.degrees(math.atan2(dx, -dz))
    diff = (want - p["yaw"] + 180) % 360 - 180
    p["yaw"] += max(-400 * d, min(400 * d, diff))
    s = min(speed * d, L)
    nx, nz = p["x"] + dx / L * s, p["z"] + dz / L * s
    stuck = False
    if not map_blocked(nx, p["y"] + STEP, nz, 0.25, 1.3):
        p["x"], p["z"] = nx, nz
    elif not map_blocked(nx, p["y"] + STEP, p["z"], 0.25, 1.3):
        p["x"] = nx
    elif not map_blocked(p["x"], p["y"] + STEP, nz, 0.25, 1.3):
        p["z"] = nz
    else:
        stuck = True
    f = map_floor(p["x"], p["z"], p["y"] + STEP + 0.05)
    if f is not None:
        p["y"] = f
    p["walking"] = True
    p["anim_t"] += d * speed / 3.0 * 0.6
    return stuck


def update_people(d):
    for p in g.people:
        if p["rag"]:
            continue
        st = p["state"]
        if st == "dance":
            p["walking"] = False
            p["yaw"] += math.sin(t() * 1.3 + p["phase"]) * 30 * d
        elif st == "watch":  # facing the stage (laughing, at the end)
            p["walking"] = False
            want = math.degrees(math.atan2(g.px - p["x"], -(g.pz - p["z"])))
            diff = (want - p["yaw"] + 180) % 360 - 180
            p["yaw"] += max(-200 * d, min(200 * d, diff))
        elif st == "flee":
            if p["goal"] is None:
                p["goal"] = flee_goal(p)
            gx, gz = p["goal"]
            stuck = walk_to(p, gx, gz, 3.6 if not p["teacher"] else 3.0, d)
            if not p["walking"] or stuck:
                if g.doors_shut and p["z"] < 11.8 and p["z"] > 9.5:
                    p["state"] = "trapped"  # hammering on the doors
                elif p["z"] > 55:
                    p["state"] = "cower"
                else:
                    p["goal"] = flee_goal(p)
            # too close to her: veer away
            dx, dz = p["x"] - g.px, p["z"] - g.pz
            if dx * dx + dz * dz < 4 and p["z"] < 11.8:
                p["goal"] = (max(-13, min(13, p["x"] + dx * 3)), max(-6, min(10.5, p["z"] + dz * 3)))
        elif st == "trapped":
            p["walking"] = False
            p["yaw"] = 0 + math.sin(t() * 8 + p["phase"]) * 6
            if not g.doors_shut:
                p["state"] = "flee"
                p["goal"] = None
            dx, dz = p["x"] - g.px, p["z"] - g.pz
            if dx * dx + dz * dz < 9:  # she's coming: scatter along the wall
                p["state"] = "flee"
                p["goal"] = (max(-13, min(13, p["x"] + (5 if dx > 0 else -5))), 9.0 + rnd(1.5))
        elif st == "burn":
            p["burn"] -= d
            if p["goal"] is None or walk_to(p, p["goal"][0], p["goal"][1], 4.4, d):
                p["goal"] = (p["x"] + rnd(8) - 4, p["z"] + rnd(8) - 4)
            emit("fire", p["x"], p["y"] + 1.0, p["z"], 0.7)
            scream()
            if p["burn"] <= 0:
                knock(p, rnd(2) - 1, 0.5, rnd(2) - 1)
        elif st == "idle":
            p["walking"] = False
            dx, dz = p["x"] - g.px, p["z"] - g.pz
            if dx * dx + dz * dz < 64 and g.state == "play":  # they see her coming
                p["state"] = "flee"
                p["goal"] = None
                scream()
        else:
            p["walking"] = False


# ---------------------------------------------------------------- telekinesis
def aim():
    """What's under the crosshair: ("body", body, dist) or ("person", p, dist) or ("map", (x, y, z), dist)."""
    cx, cy, cz = g.cam
    dx, dy, dz = look_dir()
    best = None
    h = raycast(cx, cy, cz, dx, dy, dz, 40)
    if h is not None:
        if h.body is not None and h.body.mass > 0:
            best = ("body", h.body, h.dist)
        else:
            best = ("map", (h.x, h.y, h.z), h.dist)
    for p in g.people:
        if p["rag"]:
            continue
        r = ray_person(cx, cy, cz, dx, dy, dz, p)
        if r is not None and (best is None or r < best[2]):
            best = ("person", p, r)
    if best is not None and best[0] != "map":
        return best
    # nothing right under the crosshair: take whatever's closest to it, within a few degrees
    near = None
    lim = math.cos(math.radians(5))
    for p in g.people:
        if p["rag"]:
            continue
        ox, oy, oz = p["x"] - cx, p["y"] + 1.1 - cy, p["z"] - cz
        L = math.sqrt(ox * ox + oy * oy + oz * oz)
        if L < 25:
            c = (ox * dx + oy * dy + oz * dz) / L
            if c > lim and (near is None or c > near[0]):
                near = (c, ("person", p, L))
    for b in bodies():
        if b.mass <= 0:
            continue
        ox, oy, oz = b.x - cx, b.y - cy, b.z - cz
        L = math.sqrt(ox * ox + oy * oy + oz * oz)
        if 0.5 < L < 25:
            c = (ox * dx + oy * dy + oz * dz) / L
            if c > lim and (near is None or c > near[0]):
                near = (c, ("body", b, L))
    if near is not None and (best is None or near[1][2] < best[2] + 0.5):
        return near[1]
    return best


def ray_person(cx, cy, cz, dx, dy, dz, p):
    ox, oz = cx - p["x"], cz - p["z"]
    a = dx * dx + dz * dz
    if a < 1e-9:
        return None
    b = 2 * (ox * dx + oz * dz)
    c = ox * ox + oz * oz - 0.32 * 0.32
    disc = b * b - 4 * a * c
    if disc < 0:
        return None
    s = (-b - math.sqrt(disc)) / (2 * a)
    if s < 0 or s > 40:
        return None
    y = cy + dy * s - p["y"]
    if y < 0 or y > 1.95:
        return None
    return s


def too_heavy(b):
    return b.mass > 5 and g.level < 3


def grab():
    a = aim()
    if a is None or a[0] == "map":
        return
    if a[0] == "person":
        p = a[1]
        knock(p, 0, 0.12, 0)
        r = p["rag"]
        g.held = [r.bodies[0], r, max(2.5, min(7, a[2] - CAM_DIST * 0.6))]
        scream()
    else:
        b = a[1]
        if too_heavy(b):
            say("TOO HEAVY. NOT YET.", 1.5)
            g.shake = 0.25
            return
        g.held = [b, None, max(2.5, min(8, a[2] - CAM_DIST * 0.6))]
        if b.mass > 5:
            sfx("hit_metal", 0.6)
    sfx("tk_grab", 0.6)


def hold_point():
    cx, cy, cz = g.cam
    dx, dy, dz = look_dir()
    k = CAM_DIST + g.held[2]
    return cx + dx * k, max(g.py + 0.6, cy + dy * k + 0.3), cz + dz * k


def update_held(d):
    b, r, dist = g.held
    if not b.alive:
        g.held = None
        return
    hx, hy, hz = hold_point()
    jit = 0.08
    hx += math.sin(t() * 31) * jit
    hy += math.sin(t() * 23 + 1) * jit
    k = 9.0
    vx, vy, vz = (hx - b.x) * k, (hy - b.y) * k, (hz - b.z) * k
    L = math.sqrt(vx * vx + vy * vy + vz * vz)
    if L > 18:
        vx, vy, vz = vx / L * 18, vy / L * 18, vz / L * 18
    b.vx, b.vy, b.vz = vx, vy, vz
    if r is None:
        b.wx *= 0.9
        b.wy = b.wy * 0.9 + 40 * d
        b.wz *= 0.9
    emit("tk", b.x, b.y, b.z)
    g.hold_snd -= d
    if g.hold_snd <= 0:
        sfx("tk_hold", 0.3)
        g.hold_snd = 0.5
    w = mouse_wheel()
    if w:
        g.held[2] = max(2.0, min(9.0, g.held[2] + w * 0.6))


def throw():
    b, r, dist = g.held
    g.held = None
    if not b.alive:
        return
    dx, dy, dz = look_dir()
    sp = THROW * (0.75 if b.mass > 5 else 1.0)
    b.vx, b.vy, b.vz = dx * sp, dy * sp + 2.5, dz * sp
    b.wx, b.wz = rnd(400) - 200, rnd(400) - 200
    sfx("whoosh", 0.7)
    if r is not None:
        for rb in r.bodies:
            rb.vx, rb.vy, rb.vz = dx * sp * 0.8, dy * sp * 0.8 + 2, dz * sp * 0.8
            g.flying.append([rb, t() + 2.5, r])
    else:
        g.flying.append([b, t() + 2.5, None])
    add_havoc(5)


def update_flying(d):
    keep = []
    for f in g.flying:
        b, until, owner = f
        if not b.alive or t() > until:
            continue
        keep.append(f)
        sp2 = b.vx * b.vx + b.vy * b.vy + b.vz * b.vz
        for h in b.hits:
            if h[1] > 6:
                heavy = b.mass > 5
                sfx("crash" if heavy else "hit_blunt", min(1.0, h[1] * 0.06))
                if heavy or h[1] > 12:
                    burst("debris", b.x, b.y, b.z)
                    g.shake = max(g.shake, 0.2 if heavy else 0.08)
                add_havoc(10 if heavy else 6)
        if sp2 < 20:
            continue
        sp = math.sqrt(sp2)
        for p in g.people:
            if p["rag"]:
                continue
            dx, dz = b.x - p["x"], b.z - p["z"]
            reach = 0.5 + (1.2 if b.mass > 5 else 0.0)
            if dx * dx + dz * dz < reach * reach and p["y"] - 0.2 < b.y < p["y"] + 2.0:
                k = min(1.5, sp / 18)
                knock(p, b.vx / sp * k * 1.4, 0.35, b.vz / sp * k * 1.4, (b.x, b.y, b.z))
    g.flying = keep


def shove():
    g.shove_t = t() + 1.1
    fx, fz = math.sin(math.radians(g.yaw)), -math.cos(math.radians(g.yaw))
    ox, oy, oz = g.px + fx * 1.6, g.py + 1.0, g.pz + fz * 1.6
    explode(ox, oy, oz, 7, 20)
    burst("wave", g.px + fx * 0.6, g.py + 1.1, g.pz + fz * 0.6, 1, g.yaw + 90)
    sfx("shove", 0.9)
    g.shake = 0.35
    g.flash = 0.25
    for p in g.people:
        if p["rag"]:
            continue
        dx, dz = p["x"] - g.px, p["z"] - g.pz
        L = math.sqrt(dx * dx + dz * dz)
        if L < 6 and abs(p["y"] - g.py) < 2 and (dx * fx + dz * fz) / (L or 1) > 0.55:
            k = (6 - L) / 6
            knock(p, dx / L * (0.8 + k), 0.4 + k * 0.5, dz / L * (0.8 + k))
    # the gym doors: blown off their hinges
    if g.doors_shut and not g.doors_blown and abs(g.px) < 5 and 6 < g.pz < 11.8 and fz > 0.5:
        blow_doors()
    add_havoc(10)


def blow_doors():
    g.doors_shut = False
    g.doors_blown = True
    for i in GYM_DOORS:
        map_show(i, False)
    for s in (-1, 1):
        b = box_body(s * 1.0, 1.42, 12.3, 2.0, 2.8, 0.12, mass=2, model="door_slab")
        b.vx, b.vy, b.vz = s * 3, 3, 16
        b.wx = 300
        b.kind = "door"
        g.flying.append([b, t() + 3, None])
    burst("debris", 0, 1.4, 12)
    sfx("door_break", 1.0)
    sfx("crash", 0.8)
    g.shake = 0.6
    add_havoc(150)
    say("THE DOORS COME OFF.", 3)
    panic(0, 13, 30)


def burn():
    a = aim()
    if a is None:
        return
    g.fire_t = t() + 0.6
    if a[0] == "person":
        p = a[1]
        p["state"] = "burn"
        p["burn"] = 3.0 + rnd(2)
        p["goal"] = None
        add_havoc(40)
        start_fire(p["x"], p["y"], p["z"])
    elif a[0] == "body":
        start_fire(a[1].x, a[1].y - 0.3, a[1].z)
    else:
        start_fire(a[1][0], a[1][1], a[1][2])
    sfx("whoosh", 0.8)


def start_fire(x, y, z):
    if len(g.fires) >= 36:
        return
    f = map_floor(x, z, y + 0.5)
    y = f if f is not None else y
    for fi in g.fires:
        if (fi[0] - x) ** 2 + (fi[2] - z) ** 2 < 1.0:
            return
    g.fires.append([x, y, z, t() + 2.5 + rnd(3)])
    add_havoc(15)


def update_fires(d):
    for fi in g.fires:
        x, y, z = fi[0], fi[1], fi[2]
        emit("fire", x, y + 0.2, z, 1.2)
        emit("smoke", x, y + 1.5, z, 1.0)
        if t() > fi[3]:  # it spreads
            fi[3] = t() + 3 + rnd(4)
            a = rnd(6.283)
            r = 1.6 + rnd(1.6)
            nx, nz = x + math.cos(a) * r, z + math.sin(a) * r
            if not map_blocked(nx, y + 0.5, nz, 0.3, 0.5):
                start_fire(nx, y, nz)
        for p in g.people:
            if p["rag"] or p["state"] == "burn":
                continue
            if (p["x"] - x) ** 2 + (p["z"] - z) ** 2 < 1.0 and abs(p["y"] - y) < 1.5:
                p["state"] = "burn"
                p["burn"] = 3.0 + rnd(2)
                p["goal"] = None
                add_havoc(30)
    if g.fires and t() % 1.6 < 0.02:
        sfx("fire", 0.35)


# ---------------------------------------------------------------- the crowning
def update_intro(d):
    k = g.t
    if keyp("space") or keyp("enter"):
        if k < 6.0:
            g.t = 6.0
            k = 6.0
        elif k < 10.0:
            g.t = 10.0
            k = 10.0
    if k > 3.0 and not g.crown:
        g.crown = True
        sfx("crown", 0.7)
        sfx("applause", 0.7)
    if 6.4 < k < 7.1:
        g.bucket_rz = min(120.0, (k - 6.4) / 0.35 * 120)
        if k > 6.6:
            emit("pour", 0.25, 7.0, -10.1)
    if k > 6.4 and g.bucket_rz < 120:
        g.bucket_rz = 120 if k > 6.75 else g.bucket_rz
    if k > 6.95 and not g.bloody:
        g.bloody = True
        burst("splash", g.px, g.py + 1.8, g.pz)
        sfx("slosh", 1.0)
        music(None)
        g.flash = 0.6
        for p in g.people:
            if p["zone"] == "-":
                p["state"] = "watch"
    if 7.8 < k < 9.6 and int(k * 10) % 7 == 0 and int((k - d) * 10) % 7 != 0:
        sfx("laugh", 0.5 + rnd(0.3))
    if k >= 10.0 or (TEST and k > 0.1):
        snap()
    update_people(d)


def run_test():
    if int(g.play_t * 60) % 120 == 0:
        print("DBG fps", round(1 / max(0.001, dt())), "bodies", len(bodies()), "fires", len(g.fires))
    """Scripted inputs for testing without touching the keyboard: TEST = [(secs, action, value), ...].
    Actions: yaw, pitch, walk (seconds), grab, throw, shove, burn, havoc, face (turn towards the nearest person)."""
    g.play_t += dt()
    while g.test_i < len(TEST) and g.play_t >= TEST[g.test_i][0]:
        a, v = TEST[g.test_i][1], TEST[g.test_i][2]
        g.test_i += 1
        if a == "yaw":
            g.yaw = v
        elif a == "pitch":
            g.pitch = v
        elif a == "walk":
            g.test_walk = v
        elif a == "grab":
            grab()
            print("DBG grab", aim(), g.held is not None, round(g.yaw), round(g.pitch, 1), round(g.px, 1), round(g.pz, 1))
        elif a == "throw" and g.held:
            throw()
            print("DBG throw")
        elif a == "shove":
            shove()
        elif a == "burn":
            burn()
        elif a == "havoc":
            add_havoc(v)
        elif a == "face":
            best = None
            for p in g.people:
                if p["rag"]:
                    continue
                dd = (p["x"] - g.px) ** 2 + (p["z"] - g.pz) ** 2
                if best is None or dd < best[0]:
                    best = (dd, p)
            if best:  # aim from the camera, which sits over her shoulder
                p = best[1]
                for i in range(3):
                    cx, cy, cz = g.cam
                    ox, oy, oz = p["x"] - cx, p["y"] + 1.1 - cy, p["z"] - cz
                    g.yaw = math.degrees(math.atan2(ox, -oz))
                    g.pitch = math.degrees(math.atan2(oy, math.sqrt(ox * ox + oz * oz)))
                    set_camera()


def snap():
    g.state = "play"
    g.mood = 1.0
    g.bucket_rz = 120
    g.bloody = True
    g.crown = True
    sfx("snap", 1.0)
    sfx("door_bang", 1.0)
    music("drone", 0.6)
    g.shake = 0.7
    g.flash = 0.5
    g.doors_shut = True
    for i in GYM_DOORS:
        map_show(i, True)
    for p in g.people:
        if p["zone"] == "-":
            p["state"] = "flee"
            p["goal"] = None
    say("THE DOORS SLAM SHUT.", 3)
    say("HOLD LEFT CLICK TO LIFT. LET GO TO THROW.", 7)


# ---------------------------------------------------------------- update
def _update():
    d = dt()
    g.t += d
    g.shake = max(0.0, g.shake - d)
    g.flash = max(0.0, g.flash - d)
    g.msgs = [m for m in g.msgs if m[1] > t()]

    if g.state == "intro":
        update_intro(d)
        return

    was_locked = mouse_locked() or bool(TEST)
    if TEST:
        run_test()
    if keyp("escape"):
        mouse_lock(False)
        if g.held:
            throw()
    if not was_locked:
        if mouse_btnp(0):
            mouse_lock()
        if keyp("r"):
            _init()
            g.t = 10.0
            snap()
        update_people(d)
        update_flying(d)
        return

    if not TEST:
        g.yaw = (g.yaw + mouse_dx() * SENS) % 360
        g.pitch = max(-60, min(50, g.pitch - mouse_dy() * SENS))

    # walking: slow, dripping
    fx, fz = math.sin(math.radians(g.yaw)), -math.cos(math.radians(g.yaw))
    rx, rz = -fz, fx
    mx = mz = 0.0
    if btn(2) or g.test_walk: mx += fx; mz += fz
    if btn(3): mx -= fx; mz -= fz
    if btn(1): mx += rx; mz += rz
    if btn(0): mx -= rx; mz -= rz
    L = math.sqrt(mx * mx + mz * mz)
    g.moving = L > 0
    if L > 0:
        sp = WALK * d / L
        nx = g.px + mx * sp
        if not blocked(nx, g.py, g.pz):
            g.px = nx
        nz = g.pz + mz * sp
        if not blocked(g.px, g.py, nz):
            g.pz = nz
        g.walk_t += d
        want = math.degrees(math.atan2(mx, -mz))
        if not g.held:
            diff = (want - g.kyaw + 180) % 360 - 180
            g.kyaw += max(-300 * d, min(300 * d, diff))
        g.step_d += WALK * d
        if g.step_d > 0.62:  # a red footprint every step
            g.step_d = 0
            g.foot = -g.foot
            g.prints.append([g.px + rx * 0.1 * g.foot, g.py, g.pz + rz * 0.1 * g.foot, g.kyaw, t()])
            if len(g.prints) > 140:
                g.prints.pop(0)
            sfx("squelch", 0.25)
    if g.held:
        diff = (g.yaw - g.kyaw + 180) % 360 - 180
        g.kyaw += max(-400 * d, min(400 * d, diff))
    f = map_floor(g.px, g.pz, g.py + STEP + 0.05)
    g.vy -= 20 * d
    g.py += g.vy * d
    if f is not None and g.py <= f:
        g.py, g.vy = f, 0.0
    # she walks through whatever's in her way: it's shoved aside
    for b in bodies():
        dx, dz = b.x - g.px, b.z - g.pz
        if dx * dx + dz * dz < 1.0 and g.py - 0.5 < b.y < g.py + 2 and b.mass < 5:
            Lb = math.sqrt(dx * dx + dz * dz) or 1
            b.vx += dx / Lb * 6 * d * 10
            b.vz += dz / Lb * 6 * d * 10
    emit("drip", g.px, g.py + 1.2, g.pz)

    # powers
    if g.held:
        update_held(d)
        if not mouse_btn(0) and not TEST:
            throw()
    elif mouse_btnp(0) and was_locked and not TEST:
        grab()
    if mouse_btnp(1) and g.level >= 1 and t() > g.shove_t:
        shove()
    elif mouse_btnp(1) and g.level < 1:
        say("NOT YET. MORE.", 1.2)
    if keyp("f") and g.level >= 2 and t() > g.fire_t:
        burn()
    elif keyp("f") and g.level < 2:
        say("NOT YET. MORE.", 1.2)

    update_people(d)
    update_flying(d)
    update_fires(d)
    for pl in g.pools:
        pl[1] = min(1.0, pl[1] + d * 0.15)


# ---------------------------------------------------------------- drawing
def head_pos():
    return g.px, g.py + 1.9, g.pz


def set_camera():
    if g.state == "intro":
        k = g.t
        if k < 6.0:  # from the crowd
            a = min(1.0, k / 6.0)
            pos = (1.5 - a * 1.2, 2.4 + a * 0.4, 7.0 - a * 7.0)
            look = (0, 1.9, -10)
        elif k < 7.6:  # the rafters: the bucket
            pos = (2.2, 2.6, -5.0)
            look = (0.2, 4.8 - min(1.0, (k - 6.0) / 1.2) * 2.6, -10)
        else:  # close on her face
            a = min(1.0, (k - 7.6) / 2.4)
            pos = (0.4 - a * 0.3, 3.0 - a * 0.2, -7.0 - a * 1.2)
            look = (0, 2.85, -10)
        g.cam = pos
        cam(pos[0], pos[1], pos[2], look[0], look[1], look[2], 60)
        return
    dx, dy, dz = look_dir()
    rx, rz = -dz, dx
    rl = math.sqrt(rx * rx + rz * rz) or 1
    rx, rz = rx / rl, rz / rl
    hx, hy, hz = g.px + rx * 0.55, g.py + 1.75, g.pz + rz * 0.55
    dist = CAM_DIST
    h = raycast(hx, hy, hz, -dx, -dy, -dz, dist + 0.3)
    if h is not None and h.body is None:
        dist = max(0.6, h.dist - 0.3)
    cx, cy, cz = hx - dx * dist, hy - dy * dist, hz - dz * dist
    if g.shake > 0:
        s = g.shake * 0.25
        cx += (rnd(2) - 1) * s
        cy += (rnd(2) - 1) * s
    g.cam = (cx, cy, cz)
    cam(cx, cy, cz, cx + dx, cy + dy, cz + dz, 62)


def _draw():
    map_draw()
    if g.mood > 0:
        cls(0x14040a)
        fog(0x14040a, 8, 55)
        light(0.3, -1, 0.2, 0.32)
    else:
        cls(0x120a1e)
        fog(0x120a1e, 14, 70)
        light(0.3, -1, 0.2, 0.5)
    set_camera()
    draw_room()
    draw_bodies()
    draw_kerry()
    draw_people()
    draw_blood()
    if g.state == "intro":
        draw_intro_text()
    else:
        draw_hud()
    draw_overlay()


def draw_room():
    # the banner, balloons, the disco ball, hoops, the bucket, lamps in the lot
    cube(0, 6.6, -11.8, 9, 1.7, 0.05, 0xffffff, tex="banner")
    for s in (-1, 1):
        for i in range(6):
            col = (0xe83060, 0xf0c040, 0xffffff, 0x8040e0, 0x40c0f0, 0xe83060)[i]
            sphere(s * 7.6 + math.sin(i * 2.1) * 0.35, 1.4 + i * 0.32 + math.sin(t() + i) * 0.04, -8.2 + math.cos(i * 1.7) * 0.3, 0.22, col)
    a = t() * 40
    sphere(0, 6.4, 1, 0.55, 0xd8dce4)
    cube(0, 7.2, 1, 0.03, 1.2, 0.03, 0x8a8a90)
    if g.mood == 0:  # the disco ball's spots wandering the floor
        for i in range(10):
            ang = math.radians(a + i * 36)
            rr = 3 + (i % 3) * 3
            cube(math.cos(ang) * rr, 0.02, 1 + math.sin(ang) * rr * 0.7, 0.35, 0.01, 0.35,
                 (0xff60a0, 0x60c0ff, 0xffd040, 0xffffff)[i % 4])
    for th in g.things:
        if th.type == "hoop":
            s = 1 if th.x > 0 else -1
            cube(th.x - s * 0.05, th.y + 0.6, th.z, 0.06, 1.1, 1.8, 0xe8e8e8)
            cube(th.x - s * 0.45, th.y + 0.1, th.z, 0.5, 0.03, 0.5, 0xe05020)
        elif th.type == "lamp":
            sphere(th.x, th.y + 0.1, th.z, 0.3, 0xfff0c0)
        elif th.type == "bucket":
            rz = g.bucket_rz
            cube(th.x, th.y + 0.55, th.z, 0.03, 0.6, 0.03, 0x8a7a60)          # the rope
            cube(th.x + math.sin(math.radians(rz)) * 0.2, th.y, th.z, 0.7, 0.6, 0.7, 0x8a8e94, 0, 0, -rz)
            if rz < 60:
                cube(th.x, th.y + 0.28, th.z, 0.6, 0.04, 0.6, 0x6a0a0e)
    for x in (-3.4, 3.4):  # the canopy's lights
        sphere(x, 2.8, 19.2, 0.15, 0xfff0c0)


def draw_kerry():
    m = "queen_blood" if g.bloody else "queen"
    if g.held:
        model(m, g.px, g.py, g.pz, 1, g.kyaw, 0xffffff, "aim_pistol", 0)
    elif g.moving:
        model(m, g.px, g.py, g.pz, 1, g.kyaw, 0xffffff, "walk", g.walk_t * 0.75 % 0.9)
    else:
        model(m, g.px, g.py, g.pz, 1, g.kyaw, 0xffffff, "idle", t() % 3)
    if g.crown:
        model("crown", g.px, g.py + 1.92, g.pz, 1, g.kyaw)


def draw_people():
    for p in g.people:
        if p["rag"]:
            p["rag"].draw()
            continue
        if (p["x"] - g.px) ** 2 + (p["z"] - g.pz) ** 2 > 3600:
            continue
        a, at = anim_now(p)
        y = p["y"]
        if p["state"] == "dance":
            y += abs(math.sin(t() * 4 + p["phase"])) * 0.06
        if p["state"] in ("cower", "trapped"):
            y -= 0.3
        model(p["model"], p["x"], y, p["z"], 1, p["yaw"], 0xffffff, a, at)


def draw_blood():
    now = t()
    for f in g.prints:
        age = now - f[4]
        col = 0x6a0a0e if age < 30 else 0x3a0608
        cube(f[0], f[1] + 0.012, f[2], 0.11, 0.01, 0.24, col, 0, -f[3], 0)
    for pl in g.pools:
        p, k = pl
        r = p["rag"]
        if r is None or not r.alive:
            continue
        x, y, z = r.x, r.y, r.z
        fl = map_floor(x, z, y + 0.3)
        if fl is None or y - fl > 0.6:
            continue
        s = 0.3 + k * 1.1
        cube(x, fl + 0.01, z, s, 0.01, s * 0.8, 0x5a060a, 0, p["phase"] * 30, 0)


def text_mid(s, y, c, small=False):
    w = len(s) * (4 if small else 7)
    text(s, int(160 - w / 2) + 1, y + 1, 0x000000, small)
    text(s, int(160 - w / 2), y, c, small)


def draw_intro_text():
    k = g.t
    if k < 3.0:
        text_mid("AND THIS YEAR'S PROM QUEEN IS...", 200, 0xffe0f0)
    elif k < 6.2:
        text_mid("...KERRY!", 200, 0xffd060)
        text_mid("(everyone's clapping. smile.)", 214, 0xc0a0b0, True)
    elif k < 9.8 and k > 7.6:
        text_mid("they're laughing.", 200, 0xd0a0a0)
    if k < 9.5:
        text("SPACE  skip", 4, 230, 0x806070, True)


def draw_hud():
    # havoc, and how close the next power is
    text("HAVOC " + str(g.havoc), 6, 6, 0xff5050)
    text("DOWN " + str(g.down), 6, 18, 0xd0a0a0, True)
    nxt = None
    for p in POWERS:
        if p[1] > g.havoc:
            nxt = p
            break
    if nxt:
        prev = POWERS[g.level][1]
        k = (g.havoc - prev) / (nxt[1] - prev)
        rect(6, 26, 60, 3, 0x80300008)
        rect(6, 26, int(60 * k), 3, 0xffd02030)
        text("NEXT: " + nxt[0], 70, 25, 0xa07070, True)
    y = 200
    for i in range(len(POWERS)):
        p = POWERS[i]
        on = g.level >= i
        label = (p[2] + " " if p[2] else "") + p[0]
        text(label if on else "?? " + str(p[1]), 6, y, 0xffc0c0 if on else 0x604048, True)
        y += 8
    # crosshair: red over something she can take hold of
    if mouse_locked() or TEST:
        a = aim() if not g.held else None
        c = 0xffffff
        if g.held:
            c = 0xff4040
        elif a and a[0] in ("person", "body"):
            c = 0xff8080 if not (a[0] == "body" and too_heavy(a[1])) else 0x808080
        rect(159, 115, 2, 10, c)
        rect(155, 119, 10, 2, c)
    else:
        rect(70, 108, 180, 26, 0xc0000000)
        text_mid("CLICK TO CONTINUE", 112, 0xffffff)
        text_mid("R  start over", 124, 0xa08080, True)
    yy = 40
    for m in g.msgs[-3:]:
        text_mid(m[0], yy, 0xffd0d0)
        yy += 13


def draw_overlay():
    if g.bloody:
        # red at the edges, and blood running down from the top of the screen
        rect(0, 0, 320, 240, 0x28600008)
        for i in range(6):
            a = 0x40 - i * 9
            col = (a << 24) | 0x500004
            rect(0, i * 3, 320, 3, col)
            rect(0, 237 - i * 3, 320, 3, col)
            rect(i * 3, 0, 3, 240, col)
            rect(317 - i * 3, 0, 3, 240, col)
        for dr in g.drips:
            dr[1] += dt() * dr[2]
            if dr[1] > 70:
                dr[0], dr[1], dr[2] = rnd(320), 0, 3 + rnd(10)
            rect(int(dr[0]), 0, 2, int(dr[1]), 0xb07a0a0e)
            rect(int(dr[0]) - 1, int(dr[1]) - 2, 4, 4, 0xc08e1014)
    if g.flash > 0:
        a = int(min(1.0, g.flash * 2) * 200)
        rect(0, 0, 320, 240, (a << 24) | 0xb00010)
