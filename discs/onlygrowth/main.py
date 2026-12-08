# ONLY GROWTH
# Mission 1: GRAND OPENING. Conrad Vale's tower opens tonight, on top of what's left of Honest Ed's.
# The cell lives underneath it. He's throwing a party in the penthouse.
#
# It opens on the title (the tower in the smog), then THE BOARD (pick a contract, Auntie briefs you, the
# floor plans), then the LOADOUT (two guns, three gadgets), then the mission.
#
# Click to grab the mouse. WASD move, Shift run, Ctrl or C crouch, mouse look, left mouse shoot, R reload,
# 1 / 2 or the wheel swap guns, 3 / 4 / 5 use a gadget, E use (the board, elevators, the caterer's
# jacket), Esc pause. The map and everything in it are built by tools/onlygrowth/build.py.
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

# ---------------------------------------------------------------- the guns and gadgets
# parts: (forward, right, up, size x, size y, size z, colour, tilted like a grip), metres from the gun's middle
GUNS = {
    "pipe": {"name": "PIPE PISTOL", "desc": "A LENGTH OF PIPE, A BLOCK OF A GRIP, TAPE. MADE IN THE BASEMENT. LOUD.",
             "mag": 6, "spare": 18, "rate": 0.28, "dmg": 34, "head": 100, "pellets": 1, "spread": 0.012,
             "reload": 1.4, "kick": 3.5, "hear": 0, "snd": ("shot_pistol", "shot_pistol_boom"), "noise": 0.7,
             "parts": ((0, 0, 0, 0.035, 0.035, 0.26, 0x5a5650, 0), (-0.09, 0, -0.05, 0.04, 0.1, 0.055, 0x3a2a20, 1),
                       (-0.06, 0, 0.01, 0.045, 0.03, 0.05, 0x2a2a2a, 0), (0.12, 0, 0, 0.04, 0.04, 0.016, 0x8a8478, 0))},
    "nail": {"name": "NAIL GUN", "desc": "BORROWED FROM A SITE THAT WENT QUIET. QUIET ITSELF. SLOW NAILS, LOTS OF THEM.",
             "mag": 20, "spare": 60, "rate": 0.12, "dmg": 15, "head": 45, "pellets": 1, "spread": 0.025,
             "reload": 2.2, "kick": 1.0, "hear": 6, "snd": ("nail",), "noise": 0.15,
             "parts": ((0, 0, 0.01, 0.055, 0.075, 0.24, 0xd8a020, 0), (0.15, 0, -0.01, 0.03, 0.03, 0.08, 0x3a3a3a, 0),
                       (-0.06, 0, -0.08, 0.045, 0.11, 0.05, 0x2a2a2a, 1), (0.03, 0, -0.07, 0.02, 0.05, 0.15, 0x8a8a8a, 0),
                       (-0.14, 0, 0.0, 0.03, 0.03, 0.05, 0x1a1a1a, 0))},
    "sawn": {"name": "SAWED-OFF", "desc": "SOMEBODY'S GRANDAD'S DUCK GUN, SHORTENED. TWO SHELLS. EVERYONE HEARS IT.",
             "mag": 2, "spare": 14, "rate": 0.3, "dmg": 14, "head": 30, "pellets": 8, "spread": 0.07,
             "reload": 1.9, "kick": 8.0, "hear": 0, "snd": ("shot_shotgun", "shot_shotgun_boom"), "noise": 1.0,
             "parts": ((0.03, -0.018, 0, 0.034, 0.034, 0.3, 0x4a4a4c, 0), (0.03, 0.018, 0, 0.034, 0.034, 0.3, 0x4a4a4c, 0),
                       (-0.14, 0, -0.005, 0.07, 0.05, 0.08, 0x3a3a3c, 0), (0.0, 0, -0.035, 0.06, 0.03, 0.14, 0x7a4a2c, 0),
                       (-0.21, 0, -0.06, 0.05, 0.11, 0.1, 0x6a4028, 1))},
    "coil": {"name": "COILGUN", "desc": "A PROTOTYPE VALE SECURITY KEEPS IN A CASE. GOES THROUGH WALLS. WE'LL TAKE IT.",
             "locked": "TAKE IT IN CONTRACT 03", "mag": 4, "spare": 8, "rate": 0.9, "dmg": 200, "head": 200, "pellets": 1,
             "spread": 0, "reload": 3, "kick": 6, "hear": 0, "snd": ("shot_pistol",), "noise": 0.4,
             "parts": ((0, 0, 0, 0.05, 0.06, 0.36, 0x6a6e74, 0), (-0.06, 0, 0, 0.08, 0.08, 0.03, 0xb87333, 0),
                       (0.02, 0, 0, 0.08, 0.08, 0.03, 0xb87333, 0), (0.1, 0, 0, 0.08, 0.08, 0.03, 0xb87333, 0),
                       (-0.12, 0, -0.07, 0.04, 0.1, 0.05, 0x2a2a2a, 1))},
}
GADGETS = {
    "clock": {"name": "ALARM CLOCK", "desc": "WIND IT, THROW IT. IT RINGS. GUARDS GO AND LOOK. TWO OF THEM.", "count": 2,
              "parts": ((0, 0, 0, 0.12, 0.12, 0.05, 0xc8382c, 0), (0.027, 0, 0, 0.09, 0.09, 0.005, 0xf0e8d0, 0),
                        (0, -0.04, 0.075, 0.04, 0.03, 0.04, 0xd8b040, 0), (0, 0.04, 0.075, 0.04, 0.03, 0.04, 0xd8b040, 0),
                        (0, -0.04, -0.07, 0.015, 0.03, 0.015, 0x2a2a2a, 0), (0, 0.04, -0.07, 0.015, 0.03, 0.015, 0x2a2a2a, 0))},
    "smoke": {"name": "SMOKE TIN", "desc": "A PAINT TIN: SUGAR, SALTPETRE, A FUSE. A ROOM'S WORTH OF FOG. NOBODY SEES THROUGH IT. TWO.",
              "count": 2,
              "parts": ((0, 0, 0, 0.11, 0.13, 0.11, 0x9a9ea0, 0), (0, 0, 0.0, 0.115, 0.05, 0.115, 0xc8382c, 0),
                        (0, 0, 0.075, 0.02, 0.03, 0.02, 0xe0d0a0, 0))},
    "card": {"name": "CLONED KEYCARD", "desc": "VALE STAFF, LEVEL 3. OPENS THE MAIN LIFT. JULES SPENT A MONTH ON IT.", "count": 0,
             "parts": ((0, 0, 0, 0.085, 0.055, 0.004, 0xf4f2ee, 0), (0.0, 0, 0.018, 0.086, 0.012, 0.005, 0x9a2a22, 0),
                       (0.0, 0, 0.06, 0.01, 0.07, 0.003, 0x2a4a8a, 0))},
    "deck": {"name": "HACKING DECK", "desc": "A LAPTOP IN A LUNCHBOX. OPENS DOORS, KILLS CAMERAS. ONCE THERE ARE CAMERAS.",
             "locked": "NOT BUILT YET", "count": 1,
             "parts": ((0, 0, 0, 0.2, 0.04, 0.13, 0x8a7a60, 0), (0, 0, 0.025, 0.17, 0.01, 0.1, 0x2a2a2a, 0))},
    "drone": {"name": "CAMERA DRONE", "desc": "A TOY FROM A DOLLAR STORE, A BETTER CAMERA. LOOK BEFORE YOU GO.",
              "locked": "NOT BUILT YET", "count": 1,
              "parts": ((0, 0, 0, 0.1, 0.04, 0.1, 0x3a3a3a, 0), (0.07, 0.07, 0, 0.06, 0.01, 0.06, 0x8a8a8a, 0),
                        (-0.07, 0.07, 0, 0.06, 0.01, 0.06, 0x8a8a8a, 0), (0.07, -0.07, 0, 0.06, 0.01, 0.06, 0x8a8a8a, 0),
                        (-0.07, -0.07, 0, 0.06, 0.01, 0.06, 0x8a8a8a, 0))},
}
loadout = {"guns": ["pipe", "nail"], "gadgets": ["clock", "smoke", "card"]}

hands = []            # the two guns you carry: {"kind", "ammo", "spare"}
cur = 0               # which one's out
pockets = {}          # gadget -> how many left
thrown = []           # clocks and tins, in the air or on the floor
reload_end = 0.0
shot_t = -10.0
swap_t = -10.0
kick = 0.0

# ---------------------------------------------------------------- mission
phase = "go"          # go -> out -> done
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


# ---------------------------------------------------------------- saving
# The game keeps your progress between contracts (not the middle of one: they're short), and the
# options on their own, so a new game keeps your mouse and music settings.
def testing():
    return bool(MENU_DEBUG) or DEBUG_TEST != 0 or DEBUG_VIEW >= 0


def save_progress():
    if not testing():
        save({"v": 1, "loadout": loadout, "closed": progress["closed"]})


def save_options():
    if not testing():
        save(OPT, "options")


def load_progress():
    data = load()
    if data is None or data.get("v") != 1:
        return False
    lo = data.get("loadout")
    if lo:
        for kind in ("guns", "gadgets"):
            # only things this version of the game still has
            loadout[kind] = [k if (k is None or k in GUNS or k in GADGETS) else None for k in lo.get(kind, loadout[kind])]
    progress["closed"] = data.get("closed", {})
    return True


def set_title_items():
    global TITLE_ITEMS
    TITLE_ITEMS = ["CONTINUE", "NEW GAME", "OPTIONS"] if save_exists() and not testing() else ["START", "OPTIONS"]


def _quit():
    save_progress()
    save_options()


def _init():
    psx(warp=0, wobble=0)  # no PSX texture warping or vertex wobble: too dizzying in first person
    o = None if testing() else load("options")
    if o:
        for k in OPT:
            if k in o:
                OPT[k] = o[k]
    set_title_items()
    setup()
    go_screen(MENU_DEBUG or "title")


def setup():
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
    start_t = t()
    hands.clear()
    for k in loadout["guns"]:
        if k:
            hands.append({"kind": k, "ammo": GUNS[k]["mag"], "spare": GUNS[k]["spare"]})
    pockets.clear()
    for k in loadout["gadgets"]:
        if k:
            pockets[k] = GADGETS[k]["count"]
    thrown.clear()
    say("VALE. FLOOR 61. THEN COME HOME.", 6)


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
            px, py, pz = target["x"] + 1.6, 60.0, target["z"] + 1.6
            _dbg["step"] = 1
        elif s in (1, 2) and k > 0.6 + s * 0.4:
            dx, dz = target["x"] - px, target["z"] - pz
            yaw = math.degrees(math.atan2(dx, -dz))
            pitch = math.degrees(math.atan2(1.3 - eye, math.sqrt(dx * dx + dz * dz)))  # the body
            fire(GUNS["pipe"])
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
    elif DEBUG_TEST == 5:  # throw the alarm clock, then the smoke tin, in the penthouse; watch the guards
        if s == 0 and k > 0.3:
            px, py, pz, yaw, pitch = -12.0, 60.0, -10.0, 150.0, -5.0
            _dbg["step"] = 1
        elif s == 1 and k > 0.6:
            use_gadget("clock")
            _dbg["step"] = 2
        elif s == 2 and int(k) != _dbg.get("sec"):
            _dbg["sec"] = int(k)
            c = thrown[0]
            print("DBG t", int(k), "clock", round(c["x"], 1), round(c["y"], 1), round(c["z"], 1), c["landed"],
                  "guards", [(p["name"], p["state"], round(p["x"], 1), round(p["z"], 1)) for p in people if p["kind"] == "guard" and p["y"] > 30])
            if k > 20:
                use_gadget("smoke")
                _dbg["step"] = 3
        elif s == 3 and k > 23:
            g = thrown[1]
            print("DBG smoke", round(g["x"], 1), round(g["z"], 1), g["landed"], "blocks",
                  in_smoke(g["x"] - 5, g["y"] + 1, g["z"], g["x"] + 5, g["y"] + 1, g["z"]),
                  "clear", in_smoke(g["x"] - 5, g["y"] + 1, g["z"] + 8, g["x"] + 5, g["y"] + 1, g["z"] + 8),
                  "left", pockets)
            _dbg["step"] = 4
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
    if screen != "game":
        update_menu()
        return
    d = dt()
    if dead_t:
        if t() - dead_t > 2 and (mouse_btnp(0) or keyp("space")):
            restart()
        elif keyp("escape"):
            go_screen("missions")
        return
    if phase == "done":
        if t() - done_t > 2.5 and (mouse_btnp(0) or keyp("space") or keyp("escape") or keyp("enter")):
            go_screen("missions")
        return
    if keyp("escape") and not reading:
        go_screen("pause")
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
    update_gadgets(d, was_locked)
    update_people(d)

    # what's in reach
    prompt, use_fn = "", None
    cab = in_cab()
    if cab and cab.name == "main" and "card" not in pockets:
        prompt, use_fn = "E  MAIN LIFT: CARD READER", lambda: (sfx("locked", 0.6), say("IT WANTS A STAFF CARD."))
    elif cab:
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
    global reading
    reading = True


def take_uniform():
    global disguised
    disguised = True
    say("A CATERER'S JACKET. NOBODY LOOKS AT CATERERS.")


def start_ride(cab):
    global ride
    to = 60.0 if py < 30 else 0.0
    ride = (t(), py, to, px - cab.x, pz)
    if cab.name == "main":
        sfx("card", 0.5)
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
    global reload_end, shot_t, kick, pitch, cur, swap_t
    r = kick * min(1, 10 * d)
    pitch -= r
    kick -= r
    if not hands:
        return
    h = hands[cur]
    g = GUNS[h["kind"]]
    if reload_end and t() >= reload_end:
        n = min(g["mag"] - h["ammo"], h["spare"])
        h["ammo"] += n
        h["spare"] -= n
        reload_end = 0.0
    if reading or not was_locked:
        return
    want = cur
    if keyp("1"):
        want = 0
    elif keyp("2"):
        want = 1
    elif mouse_wheel() != 0:
        want = 1 - cur
    if want != cur and want < len(hands):
        cur, swap_t, reload_end = want, t(), 0.0
        sfx("reload", 0.25)
        return
    if t() - swap_t < 0.35:  # still bringing it up
        return
    if keyp("r") and h["ammo"] < g["mag"] and h["spare"] > 0 and not reload_end:
        reload_end = t() + g["reload"]
        sfx("reload", 0.5)
    auto = h["kind"] == "nail"  # hold it down
    if (mouse_btnp(0) or (auto and mouse_btn(0))) and not reload_end and t() - shot_t > g["rate"]:
        if h["ammo"] <= 0:
            if mouse_btnp(0):
                sfx("dry_fire", 0.6)
            return
        h["ammo"] -= 1
        shot_t = t()
        kick += g["kick"]
        pitch += g["kick"]
        sfx(g["snd"][0], 0.9)
        if len(g["snd"]) > 1:
            sfx(g["snd"][1], 0.6)
        fire(g)


def cam_pos():
    return px, py + eye + math.sin(bob) * 0.03, pz


def fire(g):
    global alarm
    cx, cy, cz = cam_pos()
    lx, ly, lz = look_dir()
    for i in range(g["pellets"]):
        sp = g["spread"]
        dx = lx + (rnd(2) - 1) * sp
        dy = ly + (rnd(2) - 1) * sp
        dz = lz + (rnd(2) - 1) * sp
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
            if i == 0:
                sfx("flesh", 0.7)
            hurt_person(best, g["head"] if head else g["dmg"], dx, dz, (hx, hy, hz))
        elif wall:
            burst("impact", wall.x, wall.y, wall.z)
            if i == 0:
                sfx("hit_wall", 0.5)
            if wall.body is not None and ragdoll_of(wall.body):
                wall.body.push(dx * 12, 0, dz * 12, (wall.x, wall.y, wall.z))
    if g["hear"]:  # a quiet one: only the people right there hear it
        hear_shot(g["hear"])
    else:
        alarm = 45.0
        hear_shot()


FIGURES = ("developer",)  # rebuilt on the new, taller rig (tools/onlygrowth/build.py figure())


def ray_person(cx, cy, cz, dx, dy, dz, p):
    """Ray against a standing person (an upright cylinder, 0.28 m round, 1.8 m tall, or 1.92 for the new
    figures): (distance, headshot)."""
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
    tall = p["model"] in FIGURES
    if y < 0 or y > (1.92 if tall else 1.85):
        return None
    return s, y > (1.67 if tall else 1.52)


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


def hear_shot(radius=0):
    """Everyone on this level hears it (or everyone within radius, for a quiet one). Guests run, guards come."""
    for p in people:
        if p["rag"] or abs(p["y"] - py) > 8:
            continue
        if radius and (p["x"] - px) ** 2 + (p["z"] - pz) ** 2 > radius * radius:
            continue
        if p["kind"] == "guard":
            p["state"] = "alert"
        elif p["kind"] in ("guest", "waiter", "worker", "people", "target") and p["state"] in ("idle", "look"):
            p["state"] = "flee"


# ---------------------------------------------------------------- gadgets
def update_gadgets(d, was_locked):
    if was_locked and not reading:
        for i, k in enumerate(("3", "4", "5")):
            if keyp(k) and i < len(loadout["gadgets"]):
                use_gadget(loadout["gadgets"][i])
    for g in thrown:
        if not g["landed"]:
            g["vy"] -= 14 * d
            nx, ny, nz = g["x"] + g["vx"] * d, g["y"] + g["vy"] * d, g["z"] + g["vz"] * d
            if map_blocked(nx, ny, nz, 0.1, 0.1):  # hit a wall: drop
                g["vx"] = g["vz"] = 0.0
            else:
                g["x"], g["z"] = nx, nz
            g["y"] = ny
            f = map_floor(g["x"], g["z"], g["y"] + 0.3)
            if f is not None and g["y"] <= f:
                g["y"], g["landed"], g["t"] = f, True, t()
                if g["kind"] == "clock":
                    lure(g)
                else:
                    sfx("hiss", 0.6)
        elif g["kind"] == "clock" and t() - g["t"] < 8:
            if int((t() - g["t"]) / 0.7) != g.get("ring"):
                g["ring"] = int((t() - g["t"]) / 0.7)
                dd = math.sqrt((g["x"] - px) ** 2 + (g["z"] - pz) ** 2)
                if abs(g["y"] - py) < 8:
                    sfx("clock", max(0.05, 0.7 - dd * 0.03))
        elif g["kind"] == "smoke" and t() - g["t"] < 14:
            emit("smoke", g["x"], g["y"] + 0.2, g["z"])


def use_gadget(k):
    if not k or GADGETS[k]["count"] == 0:
        if k == "card":
            say("THE CARD'S FOR THE MAIN LIFT.")
        return
    if pockets.get(k, 0) <= 0:
        say("NO MORE " + GADGETS[k]["name"] + "S.")
        return
    pockets[k] -= 1
    cx, cy, cz = cam_pos()
    dx, dy, dz = look_dir()
    thrown.append({"kind": k, "x": cx + dx * 0.4, "y": cy - 0.2, "z": cz + dz * 0.4, "vx": dx * 9,
                   "vy": dy * 9 + 3, "vz": dz * 9, "landed": False, "t": 0.0})
    sfx("throw", 0.6)


def lure(g):
    """The clock went off: guards who haven't seen you yet go and look; guests nearby turn and stare."""
    for p in people:
        if p["rag"] or abs(p["y"] - g["y"]) > 4:
            continue
        dd = (p["x"] - g["x"]) ** 2 + (p["z"] - g["z"]) ** 2
        if p["kind"] == "guard" and p["state"] in ("idle", "back") and dd < 22 * 22:
            p["state"], p["look"] = "look", (g["x"] + rnd(1.2) - 0.6, g["z"] + rnd(1.2) - 0.6, t() + 14)
        elif p["kind"] != "guard" and p["state"] == "idle" and dd < 10 * 10:
            p["yaw"] = math.degrees(math.atan2(g["x"] - p["x"], -(g["z"] - p["z"])))


def in_smoke(ax, ay, az, bx, by, bz):
    """Does the line from a to b pass through a smoke cloud?"""
    for g in thrown:
        if g["kind"] != "smoke" or not g["landed"] or not (0.8 < t() - g["t"] < 16):
            continue
        r = min(3.0, (t() - g["t"]) * 1.5)
        dx, dy, dz = bx - ax, by - ay, bz - az
        L2 = dx * dx + dy * dy + dz * dz or 1
        k = max(0.0, min(1.0, ((g["x"] - ax) * dx + (g["y"] + 1 - ay) * dy + (g["z"] - az) * dz) / L2))
        qx, qy, qz = ax + dx * k - g["x"], ay + dy * k - g["y"] - 1, az + dz * k - g["z"]
        if qx * qx + qy * qy + qz * qz < r * r:
            return True
    return False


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
    if in_smoke(ex, ey, ez, cx, cy, cz):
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
        elif st == "look":  # gone to see what's ringing
            lx, lz, until = p["look"]
            if walk_to(p, lx, lz, 2.2, d):
                p["yaw"] += 40 * d * (1 if int(t() / 2) % 2 else -1)  # looking about
            if t() > until:
                p["state"] = "back"
        elif st == "back":
            hx, hz, hyaw = p["home"]
            if walk_to(p, hx, hz, 1.6, d):
                p["state"], p["yaw"] = "idle", hyaw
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
    secs = int(done_t - start_t)
    best = progress["closed"].get(0)
    if best is None:
        progress["closed"][0] = {"time": secs, "bystanders": bystanders}
    else:
        best["time"] = min(best["time"], secs)
        best["bystanders"] = min(best["bystanders"], bystanders)
    save_progress()
    mouse_lock(False)
    play_music("radio", 0.4)


def restart():
    global hp, dead_t, reload_end, phase, disguised, alarm, bystanders, ride, reading, pitch, cur, kick
    hp, dead_t = 100, 0.0
    reload_end, cur, kick = 0.0, 0, 0.0
    phase, disguised, alarm, bystanders, ride, reading = "go", False, 0.0, 0, None, False
    pitch = 0.0
    for p in people:
        if p["rag"]:
            p["rag"].remove()
    clear_fx()
    setup()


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
    if screen != "game" and screen != "pause":
        lvl_music = None
        draw_menu()
        return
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
        play_music(mus, 0.35 if mus != "lounge" else 0.3)
    cx, cy, cz = cam_pos()
    dx, dy, dz = look_dir()
    cam(cx, cy, cz, cx + dx, cy + dy, cz + dz, 70)

    if z == "penthouse":
        draw_city()
    draw_props(z)
    draw_people()
    draw_glass()
    draw_thrown()
    draw_viewmodel()
    draw_hud(z)
    if screen == "pause":
        draw_pause()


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


def frame_rots(R, U, F, tilt=-12):
    """cube() angles for a thing whose right, up and forward are R, U, F; and the same tilted back about R
    (for grips)."""
    rot = axes_to_euler(R, U, (-F[0], -F[1], -F[2]))
    tl = math.radians(tilt)
    c, s_ = math.cos(tl), math.sin(tl)
    U2 = (U[0] * c - F[0] * s_, U[1] * c - F[1] * s_, U[2] * c - F[2] * s_)
    F2 = (U[0] * s_ + F[0] * c, U[1] * s_ + F[1] * c, U[2] * s_ + F[2] * c)
    return rot, axes_to_euler(R, U2, (-F2[0], -F2[1], -F2[2]))


def draw_parts(parts, o, R, U, F, s=1.0, col=None):
    """A gun or gadget made of boxes, centred on o, facing F. col paints it all one colour (a silhouette)."""
    rot, grip = frame_rots(R, U, F)
    for f, r, u, sx, sy, sz, c, tl in parts:
        f, r, u = f * s, r * s, u * s
        cube(o[0] + F[0] * f + R[0] * r + U[0] * u, o[1] + F[1] * f + R[1] * r + U[1] * u,
             o[2] + F[2] * f + R[2] * r + U[2] * u, sx * s, sy * s, sz * s, col if col is not None else c,
             *(grip if tl else rot))


def draw_viewmodel():
    if dead_t or ride or not hands:
        return
    h = hands[cur]
    g = GUNS[h["kind"]]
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
        k = 1 - (reload_end - t()) / g["reload"]
        rl = math.sin(k * math.pi) * 0.18
    rl += max(0.0, 0.35 - (t() - swap_t)) * 0.8  # coming up from below after a swap
    sw = math.sin(bob) * 0.012
    f, r, u = 0.5 - back, 0.2 + sw, -0.19 - rl
    o = (cx + dx * f + rx * r + ux * u, cy + dy * f + uy * u, cz + dz * f + rz * r + uz * u)
    # every piece turns with the camera, so the gun stays one solid thing
    draw_parts(g["parts"], o, (rx, 0.0, rz), (ux, uy, uz), (dx, dy, dz))
    if since < 0.05 and not g["hear"]:
        mf = 0.66 if h["kind"] != "sawn" else 0.72
        sphere(cx + dx * mf + rx * 0.2 + ux * -0.18, cy + dy * mf + uy * -0.18, cz + dz * mf + rz * 0.2 + uz * -0.18,
               0.04 if h["kind"] != "sawn" else 0.07, 0xfff0b0)


def draw_thrown():
    for g in thrown:
        if abs(g["y"] - py) > 12:
            continue
        a = (g["t"] or t()) * 300 if not g["landed"] else 30
        F = (math.sin(math.radians(a)), 0.0, -math.cos(math.radians(a)))
        R = (-F[2], 0.0, F[0])
        h = 0.06 if g["kind"] == "clock" else 0.065
        draw_parts(GADGETS[g["kind"]]["parts"], (g["x"], g["y"] + h, g["z"]), R, (0.0, 1.0, 0.0), F)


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
            if t() - done_t > 2.5:
                text_mid("CLICK TO GO HOME", 200, 0x8a8478, True)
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
                text_mid("ESC  BACK TO THE BOARD", 140, 0x6a6460, True)
        return
    if reading:
        draw_dossier()
        return
    rect(159, 119, 2, 2, 0xc0e0e0e0)
    if hands:
        h = hands[cur]
        s = GUNS[h["kind"]]["name"] + "  " + str(h["ammo"]) + " / " + str(h["spare"])
        text(s, 315 - len(s) * 4, 225, 0x000000, True)
        text(s, 314 - len(s) * 4, 224, 0xb0a890, True)
        if len(hands) > 1:
            o = hands[1 - cur]
            s = str(2 - cur) + " " + GUNS[o["kind"]]["name"]
            text(s, 315 - len(s) * 4, 217, 0x000000, True)
            text(s, 314 - len(s) * 4, 216, 0x8a8478, True)
        if reload_end:
            text("RELOADING", 278, 208, 0x8a8478, True)
    x = 6
    for i, k in enumerate(loadout["gadgets"]):
        if not k:
            continue
        n = pockets.get(k, 0)
        s = str(3 + i) + " " + GADGETS[k]["name"] + ("  " + str(n) if GADGETS[k]["count"] else "")
        text(s, x, 224, 0xb0a890 if n or not GADGETS[k]["count"] else 0x5a5450, True)
        x += len(s) * 4 + 10
    obj = {"go": "KILL CONRAD VALE  (PENTHOUSE)", "out": "GET BACK UNDERGROUND"}[phase]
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
        text_mid("click to look around", 210, 0x6a6460, True)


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


# =====================================================================================================
# THE MENUS
#   title    : the tower in the smog, the camp under it. CONTRACTS / LOADOUT / OPTIONS
#   missions : THE BOARD. six contracts (2 x 3), Auntie on tape (top right), the floor plans (below her)
#   loadout  : two guns, three gadgets, laid out on a bargain bin in the hideout
#   options  : mouse and music
#   pause    : over the game (Esc)
# =====================================================================================================
LINEUP = (("guard", 180), ("developer", 180), ("developer", 215), ("developer", 270), ("developer", 0))
LINEUP_ANIM = "idle"
MENU_DEBUG = ""       # testing: open on this screen ("missions", "loadout", ...)
screen = "title"
screen_t = 0.0
title_sel = 0
mis_sel = 0
plan_lvl = 2
tape = {"page": 0, "t": 0.0, "shown": 0, "done_t": 0.0}
lo_slot = 0           # loadout: 0, 1 the guns; 2, 3, 4 the gadgets
lo_back = "missions"  # where Esc goes from the loadout
lo_hover = None       # the item under the mouse in the list (it's what the bin shows)
pause_sel = 0
opt_sel = 0
TITLE_ITEMS = ["START", "OPTIONS"]  # CONTINUE / NEW GAME / OPTIONS once there's a save
progress = {"closed": {}}  # contract number -> {"time": best seconds, "bystanders": fewest}
new_confirm = False
OPT = {"sens": 0.2, "vol": 0.8}
now_music = None

MISSIONS = [
    {"name": "GRAND OPENING", "who": "CONRAD VALE", "open": True,
     "tape": ["HELLO, DEAR. IT'S RUTH. THE TAPE'S ROLLING, SO I'LL BE QUICK.",
              "CONRAD VALE BOUGHT OUR BLOCK, CALLED IT 'MIXED INCOME', AND POURED HIS TOWER ON TOP OF US.",
              "TONIGHT HE OPENS IT. A PARTY IN THE PENTHOUSE, FLOOR 61. HE WALKS HIS PARTY. HE NEVER SITS.",
              "OUR TUNNEL COMES UP IN HIS UTILITY ROOM. THE SERVICE LIFT HAS NO CARD READER. CATERERS GO WHERE THEY LIKE.",
              "BE KIND TO THE STAFF. THEY'RE OURS, EVEN IF THEY DON'T KNOW IT YET.",
              "THEN COME HOME. I'LL PUT THE KETTLE ON."],
     "levels": (("HIDEOUT", "hideout"), ("GROUND", "ground"), ("FLOOR 61", "penthouse"))},
    {"name": "LAST DROP", "who": "WATER BARON",
     "tape": ["NOT YET, DEAR. VALE FIRST.", "THE WATER CAN WAIT ONE MORE WEEK. IT'S WAITED LONGER THAN THAT."]},
    {"name": "PUBLIC SAFETY", "who": "CONTRACTOR",
     "tape": ["AFTER VALE, THEY'LL SEND HIS PEOPLE FOR US.", "LET THEM COME. WE'LL TALK ABOUT WHO SENDS THEM LATER."]},
    {"name": "BREAKING", "who": "MEDIA OWNER",
     "tape": ["HE'LL CALL US TERRORISTS ON EVERY SCREEN IN THE CITY.", "I'D LIKE TO BE THERE WHEN HE DOES."]},
    {"name": "BACKUP", "who": "THE IMMORTAL",
     "tape": ["THERE ARE FOUR OF HIM. MAYBE FIVE.", "I'VE A LIST. IT'S IN MY KNITTING BAG."]},
    {"name": "QUORUM", "who": "THE BOARD",
     "tape": ["ONE ROOM. EVERY ONE OF THEM. SOME DAY.", "NOT TODAY. TODAY, VALE."]},
]

# the floor plans: same bounds as PLANS in tools/onlygrowth/build.py (level band, then x0, z0, x1, z1)
PLANS = {"hideout": (-15, -19, 15, 31), "ground": (-30, -36, 30, 24), "penthouse": (-17, -36, 17, 1)}
PLAN_W, PLAN_H = 108, 92
# what Auntie marked on them in red pen
POIS = {"hideout": ((-1, 2.5, "HOME"), (-1, -1.5, "THE BOARD"), (9, -10, "THE TUNNEL UP")),
        "ground": ((9, -15, "TUNNEL COMES UP"), (13.5, -33, "SERVICE LIFT"), (15.4, -25.5, "CATERER'S JACKET"),
                   (-8.5, -33, "MAIN LIFT: CARD")),
        "penthouse": ((-8, -27, "VALE STARTS HERE"), (1, -28, "HIS STUDY"), (13.5, -33, "SERVICE LIFT"),
                      (9, -24, "KITCHEN"))}


def play_music(name, vol):
    global now_music
    if name == now_music:
        return
    now_music = name
    if name and OPT["vol"] > 0:
        music(name, vol * OPT["vol"])
    else:
        music(None)


def go_screen(s):
    global screen, screen_t, SENS
    if s == "game" or (s == "pause" and screen == "game"):
        pass
    else:
        mouse_lock(False)
    if s == "pause":
        mouse_lock(False)
    if s in ("title", "missions", "options", "loadout"):
        play_music("title", 0.5)
    if s == "missions" and screen != "loadout":
        start_tape()
    if s == "loadout":
        global lo_back
        lo_back = screen if screen in ("title", "missions") else "missions"
    if screen == "options" and s != "options":
        save_options()
    if screen == "loadout" and s != "loadout":
        save_progress()
    screen, screen_t = s, t()
    SENS = OPT["sens"]


def start_tape():
    tape["page"], tape["t"], tape["shown"], tape["done_t"] = 0, t(), 0, 0.0


def over(x, y, w, h):
    mx, my = mouse_x(), mouse_y()
    return x <= mx < x + w and y <= my < y + h


def wrap(s, n):
    out, line = [], ""
    for w in s.split(" "):
        if line and len(line) + 1 + len(w) > n:
            out.append(line)
            line = w
        else:
            line = (line + " " + w) if line else w
    if line:
        out.append(line)
    return out


def deploy():
    sfx("deploy", 0.7)
    restart()
    go_screen("game")
    mouse_lock()


def title_pick(item):
    global new_confirm
    if item == "OPTIONS":
        sfx("menu_ok", 0.5)
        go_screen("options")
    elif item == "CONTINUE":
        sfx("menu_ok", 0.5)
        if not load_progress():
            sfx("menu_no", 0.4)
        go_screen("missions")
    elif item == "NEW GAME" and not new_confirm:
        sfx("menu_move", 0.4)
        new_confirm = True       # asks once more: it wipes your progress
    else:
        sfx("menu_ok", 0.5)
        if item == "NEW GAME":
            save_delete()
            progress["closed"] = {}
            loadout["guns"] = ["pipe", "nail"]
            loadout["gadgets"] = ["clock", "smoke", "card"]
            set_title_items()
        new_confirm = False
        go_screen("missions")


# ---------------------------------------------------------------- menu input
def update_menu():
    global title_sel, mis_sel, plan_lvl, lo_slot, lo_hover, pause_sel, opt_sel, new_confirm
    click = mouse_btnp(0)
    s = screen
    if s == "title":
        n = len(TITLE_ITEMS)
        title_sel = min(title_sel, n - 1)
        for i in range(n):
            if over(110, 176 + i * 16 - (n - 2) * 8, 100, 14):
                if title_sel != i:
                    sfx("menu_move", 0.4)
                    new_confirm = False
                title_sel = i
                if click:
                    title_pick(TITLE_ITEMS[i])
                    return
        if keyp("up") or keyp("w"):
            title_sel = (title_sel - 1) % n
            new_confirm = False
            sfx("menu_move", 0.4)
        if keyp("down") or keyp("s"):
            title_sel = (title_sel + 1) % n
            new_confirm = False
            sfx("menu_move", 0.4)
        if keyp("enter") or keyp("space"):
            title_pick(TITLE_ITEMS[title_sel])

    elif s == "options":
        if keyp("escape") or (click and over(20, 198, 60, 14)):
            sfx("menu_no", 0.4)
            go_screen("title")
            return
        if keyp("up") or keyp("w"):
            opt_sel = (opt_sel + 1) % 2
        if keyp("down") or keyp("s"):
            opt_sel = (opt_sel + 1) % 2
        step = 0
        if keyp("left") or keyp("a"):
            step = -1
        if keyp("right") or keyp("d"):
            step = 1
        for i in range(2):
            if click and over(150, 150 + i * 18, 12, 12):
                opt_sel, step = i, -1
            if click and over(220, 150 + i * 18, 12, 12):
                opt_sel, step = i, 1
        if step:
            sfx("menu_move", 0.4)
            if opt_sel == 0:
                OPT["sens"] = round(max(0.05, min(0.6, OPT["sens"] + step * 0.05)), 2)
            else:
                global now_music
                OPT["vol"] = round(max(0.0, min(1.0, OPT["vol"] + step * 0.1)), 1)
                now_music = None
                play_music("title", 0.5)

    elif s == "missions":
        if keyp("escape") or (click and over(6, 222, 56, 14)):
            sfx("menu_no", 0.4)
            go_screen("title")
            return
        pick = None
        for i in range(6):
            x, y = 8 + (i % 2) * 60, 20 + (i // 2) * 64
            if click and over(x, y, 56, 60):
                pick = i
        if keyp("left") or keyp("a") or keyp("right") or keyp("d"):
            pick = mis_sel ^ 1
        if keyp("up") or keyp("w"):
            pick = (mis_sel - 2) % 6
        if keyp("down") or keyp("s"):
            pick = (mis_sel + 2) % 6
        if pick is not None and pick != mis_sel:
            mis_sel = pick
            sfx("menu_move", 0.5)
            start_tape()
        m = MISSIONS[mis_sel]
        if m.get("open"):
            for i in range(len(m["levels"])):
                if click and over(132 + i * 46, 110, 44, 9):
                    plan_lvl = i
                    sfx("menu_move", 0.4)
            if keyp("tab"):
                plan_lvl = (plan_lvl + 1) % len(m["levels"])
        if click and over(128, 18, 186, 86):  # the tape: skip ahead
            skip_tape()
        if m.get("open") and ((click and over(232, 222, 82, 14)) or keyp("enter")):
            sfx("menu_ok", 0.5)
            go_screen("loadout")
        update_tape()

    elif s == "loadout":
        if keyp("escape") or (click and over(6, 222, 80, 14)):
            sfx("menu_no", 0.4)
            go_screen(lo_back)
            return
        for i in range(5):
            if click and over(6, slot_y(i), 104, 22):
                if lo_slot != i:
                    sfx("menu_move", 0.4)
                lo_slot = i
        if keyp("up") or keyp("w"):
            lo_slot = (lo_slot + 4) % 5
            sfx("menu_move", 0.4)
        if keyp("down") or keyp("s"):
            lo_slot = (lo_slot + 1) % 5
            sfx("menu_move", 0.4)
        names = choices()
        lo_hover = None
        for i, k in enumerate(names):
            if over(212, 30 + i * 16, 102, 14):
                lo_hover = k
                if click:
                    equip(k)
        if keyp("left") or keyp("a") or keyp("right") or keyp("d"):
            ok = [k for k in names if not (k and (GUNS.get(k) or GADGETS.get(k)).get("locked"))]
            c = slot_item(lo_slot)
            i = ok.index(c) if c in ok else 0
            i = (i + (1 if keyp("right") or keyp("d") else -1)) % len(ok)
            equip(ok[i])
        if MISSIONS[mis_sel].get("open") and ((click and over(232, 222, 82, 14)) or keyp("enter")):
            deploy()

    elif s == "pause":
        opts = ("RESUME", "START OVER", "BACK TO THE BOARD")
        for i in range(3):
            if over(100, 104 + i * 18, 120, 15):
                pause_sel = i
                if click:
                    pause_pick(i)
                    return
        if keyp("up") or keyp("w"):
            pause_sel = (pause_sel + 2) % 3
        if keyp("down") or keyp("s"):
            pause_sel = (pause_sel + 1) % 3
        if keyp("enter") or keyp("space"):
            pause_pick(pause_sel)
        elif keyp("escape"):
            pause_pick(0)


def pause_pick(i):
    sfx("menu_ok", 0.5)
    if i == 0:
        go_screen("game")
        mouse_lock()
    elif i == 1:
        deploy()
    else:
        go_screen("missions")


# ---------------------------------------------------------------- the tape (Auntie's briefing)
CPS = 34  # characters a second


def tape_pages():
    out = []
    for p in MISSIONS[mis_sel]["tape"]:
        out.append(wrap(p, 30))
    return out


def update_tape():
    pages = tape_pages()
    pg = pages[tape["page"]]
    total = sum([len(l) for l in pg])
    n = min(total, int((t() - tape["t"]) * CPS))
    if n > tape["shown"]:
        if n // 3 != tape["shown"] // 3:
            sfx("blip", 0.25)
        tape["shown"] = n
    if n >= total:
        if not tape["done_t"]:
            tape["done_t"] = t()
        elif t() - tape["done_t"] > 2.6 and tape["page"] < len(pages) - 1:
            tape["page"] += 1
            tape["t"], tape["shown"], tape["done_t"] = t(), 0, 0.0


def skip_tape():
    pages = tape_pages()
    total = sum([len(l) for l in pages[tape["page"]]])
    if tape["shown"] < total:
        tape["t"] = t() - total / CPS - 0.01
    elif tape["page"] < len(pages) - 1:
        tape["page"] += 1
        tape["t"], tape["shown"], tape["done_t"] = t(), 0, 0.0
    else:
        start_tape()


# ---------------------------------------------------------------- loadout helpers
def slot_y(i):
    return 34 + i * 26 if i < 2 else 46 + i * 26


def slot_item(i):
    return loadout["guns"][i] if i < 2 else loadout["gadgets"][i - 2]


def choices():
    return list(GUNS.keys()) if lo_slot < 2 else [None] + list(GADGETS.keys())


def item_def(k):
    return GUNS.get(k) or GADGETS.get(k)


def equip(k):
    """Put k in the focused slot. If it's already in the other slot of the same kind, they swap."""
    if k and item_def(k).get("locked"):
        sfx("menu_no", 0.4)
        return
    lst, i = (loadout["guns"], lo_slot) if lo_slot < 2 else (loadout["gadgets"], lo_slot - 2)
    if k and k in lst:
        j = lst.index(k)
        lst[j] = lst[i]
    lst[i] = k
    if lo_slot < 2 and not lst[i]:
        lst[i] = "pipe"
    sfx("menu_ok", 0.4)


# ---------------------------------------------------------------- menu drawing
def draw_menu():
    s = screen
    if s == "lineup":  # testing: the people, on a plain floor, turned different ways
        cls(0x8a8478)
        fog(0x8a8478, 30, 60)
        light(-0.5, -1, -0.6, 0.6)
        cam(0, 1.3, 4.2, 0, 1.05, 0, 50)
        plane(0, 0, 0, 20, 20, 0x6a665e, False)
        a = LINEUP_ANIM
        for i, m in enumerate(LINEUP):
            model(m[0], -1.8 + i * 0.9, 0, 0, 1, m[1], 0xffffff, a, (t() * (1 if a == "walk" else 1)) % (0.9 if a == "walk" else 3))
        return
    if s == "loadout":
        draw_bin_scene()
        draw_loadout()
        return
    draw_title_scene()
    if s == "title":
        draw_title()
    elif s == "options":
        draw_options()
    elif s == "missions":
        draw_missions()


VCAM = (170.0, 30.0, 20.0)       # the title shot's camera, off to one side of the road
VLOOK = (-80.0, 58.0, -250.0)     # looking past the tower, so it stands right of centre
VISTA = []            # the title shot, built once: (tex or None, x, y, z, w, h, d, colour, rz)
PLUMES = []
TOWER_Z = -270.0


def build_vista():
    """A wide shot from a rooftop: the camp going on for half a kilometre, the cleared ring round his site,
    the fence, and the tower going up into the smog."""
    seed_rnd(77)
    add = VISTA.append
    walls = ("tin", "tin2", "tin3", "ply", "block", "block2", "block3", "shackwin0", "shackwin1", "shackwin2", "shackwin3")
    roofs = (0x7a4a30, 0x5a6470, 0x8a7a64, 0x3a5a8a, 0x9a5a3a, 0x6a6a62, 0x4a6a8a)
    ccx, ccz = VCAM[0], VCAM[2]
    lx, lz = VLOOK[0] - ccx, VLOOK[2] - ccz
    ll = math.sqrt(lx * lx + lz * lz)
    lx, lz = lx / ll, lz / ll
    z = ccz + 60.0
    while z > TOWER_Z + 70:
        row = max(10.0, abs(z - ccz))
        x = -420.0 + rnd(4)
        while x < 380:
            vx, vz = x - ccx, z - ccz
            dist = math.sqrt(vx * vx + vz * vz)
            plot = 4.5 + dist * 0.035
            if dist < 25 or (vx * lx + vz * lz) / dist < (0.55 if dist > 120 else 0.2):  # under us, or out of shot
                x += plot
                continue
            road = abs(x) < 2.6 + (-z) * 0.006  # the road in, straight at his gate
            if not road and rnd(1) > 0.12:
                w = plot * (0.55 + rnd(0.4))
                dd = plot * (0.55 + rnd(0.4))
                h = 2.4 + rnd(2.6)
                big = dist > 60 and rnd(1) < 0.03  # an old cinder-block walk-up, the camp grew round it
                if big:
                    h = 9 + rnd(9)
                    add(("flats" + str(int(rnd(2))), x, h / 2, z, w * 1.3, h, dd * 1.3, 0xffffff, 0))
                    add((None, x, h + 0.3, z, w * 1.35, 0.6, dd * 1.35, 0x5a5650, 0))
                else:
                    add((walls[int(rnd(len(walls)))], x, h / 2, z, w, h, dd, 0xffffff, 0))
                    tilt = rnd(10) - 5
                    add((None, x, h + 0.12, z, w * 1.15, 0.2, dd * 1.15, roofs[int(rnd(len(roofs)))], tilt))
                    if rnd(1) < 0.35:  # built on top of
                        w2, h2 = w * (0.5 + rnd(0.4)), 2.2 + rnd(1.6)
                        ox = (rnd(1) - 0.5) * (w - w2)
                        add((walls[int(rnd(len(walls)))], x + ox, h + 0.2 + h2 / 2, z, w2, h2, dd * 0.8, 0xffffff, 0))
                        add((None, x + ox, h + 0.3 + h2, z, w2 * 1.2, 0.2, dd * 0.95, roofs[int(rnd(len(roofs)))], rnd(14) - 7))
                        h += h2 + 0.2
                    if rnd(1) < 0.18:  # a water tank
                        add(("cyl", x + w * 0.2, h + 0.2, z, 0.7, 1.3, 0, 0x2a2a2a if rnd(1) < 0.5 else 0x3a6aa0, 0))
                    if rnd(1) < 0.12:  # an aerial
                        add((None, x - w * 0.3, h + 1.5, z, 0.08, 3.0, 0.08, 0x2a2a2a, 0))
                    if dist < 70 and rnd(1) < 0.25:  # laundry, strung across the front
                        for i in range(4):
                            add((None, x - w * 0.35 + i * w * 0.22, h * 0.7, z + dd / 2 + 0.3, w * 0.18, 0.6, 0.03,
                                 (0xd8d0c0, 0x8a3a30, 0x3a5a7a, 0xd8b040, 0xe0dcd4)[int(rnd(5))], 0))
                    if dist > 150 and rnd(1) < 0.05 and len(PLUMES) < 6:  # cooking smoke, far off
                        PLUMES.append((x, h + 0.5, z))
            x += plot
        z -= 4.5 + row * 0.035
    add((None, 0, 0.03, (TOWER_Z + 70) / 2, 7, 0.06, -TOWER_Z - 70, 0x6e6658, 0))  # the road: packed dirt
    # power poles down both sides of the road, wires sagging between them
    for i in range(26):
        zz = -60 - i * 9
        for sx in (-1, 1):
            xx = sx * (3.2 + -zz * 0.006)
            add((None, xx, 4.5, zz, 0.25, 9, 0.25, 0x3a3026, 0))
            add((None, xx, 8.6, zz, 2.0, 0.15, 0.15, 0x3a3026, 0))
            add((None, xx, 8.1, zz - 4.5, 0.04, 0.04, 9, 0x1a1a1a, 0))
    # the dead zone: cleared ground, then his fence with floodlights on it, then the plaza
    add((None, 0, 0.02, TOWER_Z + 48, 520, 0.04, 40, 0x7a766c, 0))
    for i in range(-40, 41):
        add(("fence", i * 6, 2, TOWER_Z + 30, 6, 4, 0.1, 0xffffff, 0))
        if i % 5 == 0:
            add((None, i * 6, 5, TOWER_Z + 30, 0.3, 10, 0.3, 0x4a4a48, 0))
            add((None, i * 6, 10, TOWER_Z + 30.6, 1.4, 0.7, 0.8, 0xfff4d8, 0))
    add((None, 0, 0.05, TOWER_Z, 160, 0.1, 60, 0xb8b4aa, 0))   # his plaza, paved, empty
    # the tower: a plinth of a lobby, then the shaft, setbacks, a crown, a mast
    # (the tower itself is drawn in draw_title_scene, turned to show a corner)
    # his neighbours: more towers, further back in the smog
    for x, zz, w, h, tx in ((-170, -460, 50, 300, "tower2"), (190, -520, 60, 380, "tower3"), (-320, -560, 50, 260, "tower1"),
                            (330, -430, 44, 220, "tower2"), (90, -620, 50, 420, "tower1")):
        add((tx, x, h / 2, zz, w, h, w, 0xb0b4b4, 0))


def draw_title_scene():
    if not VISTA:
        build_vista()
    k = t()
    sky = 0x45413a
    cls(sky)
    fog(sky, 60, 640)
    light(0.8, -0.6, 0.2, 0.45)  # low, from the right: one face of everything lit, one in shadow
    sx = math.sin(k * 0.04) * 3
    cam(VCAM[0] + sx, VCAM[1] + math.sin(k * 0.11) * 0.05, VCAM[2] - sx * 0.5, VLOOK[0], VLOOK[1], VLOOK[2], 62)
    plane(0, 0, TOWER_Z / 2, 1400, 1400, 0x4a463e, "asphalt", 10)
    for kind, x, y, z, w, h, d, c, rz in VISTA:
        if kind == "cyl":
            cyl(x, y, z, w, h, c)
        elif kind:
            cube(x, y, z, w, h, d, c, 0, 0, 0, kind)
        else:
            cube(x, y, z, w, h, d, c, 0, 0, rz)
    # the tower: a plinth of a lobby, then the shaft, a setback, a mast; turned so a corner faces us
    cube(0, 6, TOWER_Z, 80, 12, 80, 0xe8e0c8, 0, 35, 0)
    cube(0, 312, TOWER_Z, 64, 600, 64, 0xc8ccd0, 0, 35, 0, "title_tower_tall")
    cube(0, 660, TOWER_Z, 48, 100, 48, 0xc8ccd0, 0, 35, 0, "title_tower_tall")
    cube(0, 740, TOWER_Z, 3, 60, 3, 0x3a3a3a)
    if int(k * 0.8) % 2:  # the light on his mast
        sphere(0, 772, TOWER_Z, 2.5, 0xff3a2a)
    for x, y, z in PLUMES:
        emit("plume", x, y, z)


def draw_title():
    k = t() - screen_t
    a = min(1.0, k / 2.5)
    if a < 1:  # fade up from black (an alpha of 0 would read as a plain opaque colour, so stop at 1)
        rect(0, 0, 320, 240, (max(1, int((1 - a) * 255)) << 24) | 0x000000)
    image("title_logo", 32, 26, 0, 0, 0, 0, 0, 0, (max(1, int(a * 255)) << 24) | 0xffffff)
    n = len(TITLE_ITEMS)
    for i, s in enumerate(TITLE_ITEMS):
        y = 176 + i * 16 - (n - 2) * 8
        on = i == title_sel
        if s == "NEW GAME" and new_confirm:
            s = "WIPE IT ALL? AGAIN"
        w = len(s) * 6
        if on:
            rect(160 - w // 2 - 10, y + 1, 3, 9, 0xc8382c)
        text(s, 161 - w // 2, y + 1, 0x000000)
        text(s, 160 - w // 2, y, 0xf0e8d4 if on else 0xb0a898)


def draw_options():
    image("title_logo", 32, 26)
    rect(14, 136, 236, 80, 0xc0100e0c)
    text("OPTIONS", 22, 140 - 2, 0xc8382c, True)
    for i, _it in enumerate((("MOUSE", str(int(OPT["sens"] * 100))), ("MUSIC", str(int(OPT["vol"] * 100)) + "%"))):
        label, val = _it
        y = 152 + i * 18
        on = i == opt_sel
        text(label, 28, y, 0xf0e8d4 if on else 0x9a9284)
        text("<", 152, y, 0xf0e8d4 if over(150, y - 2, 12, 12) else 0x9a9284)
        text(val, 186 - len(val) * 3, y, 0xf0e8d4)
        text(">", 222, y, 0xf0e8d4 if over(220, y - 2, 12, 12) else 0x9a9284)
    text("< BACK", 22, 200, 0xf0e8d4 if over(20, 198, 60, 14) else 0x9a9284)


def button(label, x, y, w, on=True):
    hot = on and over(x, y, w, 14)
    rect(x, y, w, 14, (0xc8382c if hot else 0x8a2a22) if on else 0x3a3430)
    text(label, x + w // 2 - len(label) * 3, y + 3, 0xf4ecd8 if on else 0x7a7068)


def draw_missions():
    rect(0, 0, 320, 240, 0xb40e0c0a)
    rect(0, 0, 320, 14, 0xe0140f0c)
    text("THE BOARD", 8, 4, 0xc8382c, True)
    text("CONTRACTS", 48, 4, 0x9a9284, True)
    text("1 OF 6 OPEN", 270, 4, 0x6a6458, True)
    # the grid
    for i, m in enumerate(MISSIONS):
        x, y = 8 + (i % 2) * 60, 20 + (i // 2) * 64
        op = m.get("open")
        sel = i == mis_sel
        if sel:
            rect(x - 2, y - 2, 60, 64, 0xc8382c)
        elif over(x, y, 56, 60):
            rect(x - 1, y - 1, 58, 62, 0x8a8274)
        rect(x, y, 56, 60, 0xe6dfcc if op else 0x5a5650)
        image("mug_" + str(i + 1), x + 4, y + 4, 0, 0, 0, 0, 0, 0, 0xffffff if op else 0x8a8a8a)
        rect(x + 4, y + 4, 11, 7, 0x1a1614)
        text("0" + str(i + 1), x + 5, y + 5, 0xf0e8d4, True)
        text(m["name"], x + 4, y + 41, 0x1a1614 if op else 0x2a2622, True)
        text(m["who"], x + 4, y + 49, 0x8a2a22 if op else 0x3a3430, True)
        if not op:
            text("NOT YET", x + 22, y + 31, 0xc8382c, True)
        done = progress["closed"].get(i)
        if done is not None:
            rect(x + 6, y + 19, 44, 19, 0xd0c8382c)
            text("CLOSED", x + 16, y + 21, 0xf4ecd8, True)
            stat = str(done["time"] // 60) + ":" + str(done["time"] % 60).zfill(2) + " " + str(done["bystanders"]) + " HURT"
            text(stat, x + 28 - len(stat) * 2, y + 29, 0xf4ecd8, True)
    # Auntie, on tape
    rect(128, 18, 186, 86, 0xf0100c0a)
    draw_auntie(131, 21)
    lines = tape_pages()[tape["page"]]
    left = tape["shown"]
    y = 24
    for l in lines:
        if left <= 0:
            break
        text(l[:left], 192, y, 0xe8dcc0, True)
        left -= len(l)
        y += 8
    n = len(tape_pages())
    for i in range(n):  # which page of the tape
        rect(192 + i * 6, 96, 4, 2, 0xc8382c if i == tape["page"] else 0x4a4440)
    text("CLICK: SKIP", 266, 95, 0x5a5450, True)
    # the plans
    m = MISSIONS[mis_sel]
    rect(128, 108, 186, 108, 0xf0100c0a)
    if not m.get("open"):
        rect(132, 122, 108, 90, 0x3a3632)
        text("NO PLANS YET", 152, 162, 0x8a8274, True)
    else:
        for i, _it in enumerate(m["levels"]):
            label, lvl = _it
            on = i == plan_lvl
            rect(132 + i * 46, 110, 44, 9, 0xe6dfcc if on else (0x4a4440 if over(132 + i * 46, 110, 44, 9) else 0x2a2622))
            text(label, 132 + i * 46 + 22 - len(label) * 2, 112, 0x1a1614 if on else 0x9a9284, True)
        draw_plan(m["levels"][plan_lvl][1], 132, 122)
    button("< BACK", 6, 222, 56)
    button("LOADOUT >", 232, 222, 82, m.get("open"))


def draw_auntie(x, y):
    pages = tape_pages()
    total = sum([len(l) for l in pages[tape["page"]]])
    talking = tape["shown"] < total
    f = "auntie_0"
    if talking and int(t() * 9) % 2:
        f = "auntie_1"
    if (t() % 3.7) < 0.13:
        f = "auntie_2"
    image(f, x, y)
    # it's a camcorder tape: REC, a timestamp, and the tracking line rolling down now and then
    if int(t() * 1.5) % 2:
        rect(x + 3, y + 3, 3, 3, 0xe02a20)
    text("PLAY", x + 8, y + 3, 0xf0f0f0, True)
    ty = int((t() * 30) % 160)
    if ty < 64:
        rect(x, y + ty, 56, 1, 0x60f0f0f0)
        rect(x, y + ty + 1, 56, 1, 0x30000000)
    text("AUNTIE", x, y + 68, 0xd8b040, True)
    text("RUTH", x + 28, y + 68, 0x9a9284, True)
    text("11-30 2:14AM", x, y + 76, 0x5a5450, True)


def draw_plan(lvl, x, y):
    x0, z0, x1, z1 = PLANS[lvl]
    sc = min(PLAN_W / (x1 - x0), PLAN_H / (z1 - z0))
    W, H = int((x1 - x0) * sc), int((z1 - z0) * sc)
    ox = x + (PLAN_W - W) // 2
    image("plan_" + lvl, ox, y)
    hot = None
    pois = POIS[lvl]
    lx = x + PLAN_W + 6
    for i, _it in enumerate(pois):
        wx, wz, label = _it
        ly = y + 2 + i * 14
        if over(lx - 2, ly - 2, 70, 12):
            hot = i
    pulse = int(t() * 3) % 2
    for i, _it in enumerate(pois):
        wx, wz, label = _it
        sx, sy = ox + int((wx - x0) * sc), y + int((wz - z0) * sc)
        big = 4 if (hot == i or pulse) else 3
        rect(sx - big, sy - big, big * 2 + 1, 1, 0xd02a20)  # a red pen ring (well, a square)
        rect(sx - big, sy + big, big * 2 + 1, 1, 0xd02a20)
        rect(sx - big, sy - big, 1, big * 2 + 1, 0xd02a20)
        rect(sx + big, sy - big, 1, big * 2 + 1, 0xd02a20)
        text(str(i + 1), sx + big + 2, sy - big - 1, 0xd02a20, True)
        ly = y + 2 + i * 14
        text(str(i + 1), lx, ly, 0xd02a20, True)
        for j, l in enumerate(wrap(label, 15)):
            text(l, lx + 6, ly + j * 6, 0xf0e8d4 if hot == i else 0xb0a898, True)
    if lvl == "penthouse":  # his walk, dotted
        for i in range(len(route)):
            ax, _, az, _ = route[i]
            bx, _, bz, _ = route[(i + 1) % len(route)]
            for k in range(0, 4):
                f = k / 4 + (t() * 0.5) % 0.25
                rect(ox + int((ax + (bx - ax) * f - x0) * sc), y + int((az + (bz - az) * f - z0) * sc), 1, 1, 0xd02a20)


def draw_bin_scene():
    """The loadout: everything laid out on one of Honest Ed's bargain bins, in the hideout."""
    map_draw()
    cls(0x1e150e)
    fog(0x1e150e, 3, 20)
    light(-0.3, -1, -0.45, 0.62)
    global py
    bx, by, bz = 6.0, -7.2, 9.0
    cam(bx, by + 0.55, bz + 1.1, bx, by + 0.16, bz - 0.1, 50)
    cube(bx, by + 0.006, bz, 0.9, 0.012, 0.6, 0xd8c8a8, 0, 8, 0, "box")  # a flattened box to lay things on
    keep, py = py, -8.0  # props are drawn near the player: pretend we're home
    draw_props("hideout")
    py = keep
    k = lo_hover or slot_item(lo_slot)
    if k:
        d = item_def(k)
        a = math.radians(t() * 50)
        F = (math.sin(a), 0.0, -math.cos(a))
        R = (-F[2], 0.0, F[0])
        bob_ = math.sin(t() * 2) * 0.01
        draw_parts(d["parts"], (bx, by + 0.2 + bob_, bz), R, (0.0, 1.0, 0.0), F, 1.4 if k in GADGETS else 1.0,
                   0x141210 if d.get("locked") else None)


def draw_loadout():
    rect(0, 0, 320, 14, 0xe0140f0c)
    text("LOADOUT", 8, 4, 0xc8382c, True)
    m = MISSIONS[mis_sel]
    text("0" + str(mis_sel + 1) + "  " + m["name"], 44, 4, 0x9a9284, True)
    # your slots
    rect(4, 18, 108, 196, 0xc0100c0a)
    text("HANDS", 8, 24, 0x9a9284, True)
    text("POCKETS", 8, 88, 0x9a9284, True)
    for i in range(5):
        y = slot_y(i)
        k = slot_item(i)
        on = i == lo_slot
        rect(6, y, 104, 22, 0xc8382c if on else (0x4a4440 if over(6, y, 104, 22) else 0x2a2622))
        rect(7, y + 1, 102, 20, 0x1a1614)
        text(str(i + 1), 10, y + 3, 0x6a6458, True)
        text(item_def(k)["name"] if k else "EMPTY", 18, y + 3, 0xf0e8d4 if k else 0x5a5450, True)
        if k and k in GUNS:
            text(str(GUNS[k]["mag"]) + " A CLIP", 18, y + 12, 0x8a8274, True)
        elif k:
            c = GADGETS[k]["count"]
            text(("X" + str(c)) if c else "KEEPS", 18, y + 12, 0x8a8274, True)
    # what can go in it
    rect(208, 18, 108, 196, 0xc0100c0a)
    text("GUNS" if lo_slot < 2 else "GADGETS", 212, 22, 0x9a9284, True)
    for i, k in enumerate(choices()):
        y = 30 + i * 16
        d = item_def(k) if k else None
        lock = d and d.get("locked")
        here = k == slot_item(lo_slot)
        rect(212, y, 102, 14, 0xc8382c if here else (0x4a4440 if lo_hover == k and over(212, y, 102, 14) else 0x2a2622))
        name = d["name"] if d else "NOTHING"
        text(name, 216, y + 2, 0x6a6458 if lock else 0xf0e8d4, True)
        if lock:
            text("LOCKED", 216, y + 8, 0x8a3a30, True)
        else:
            lst = loadout["guns"] if lo_slot < 2 else loadout["gadgets"]
            if k and k in lst and not here:
                text("IN SLOT " + str(lst.index(k) + 1 + (0 if lo_slot < 2 else 2)), 216, y + 8, 0x8a8274, True)
    # the card for whatever's on the bin
    k = lo_hover or slot_item(lo_slot)
    rect(116, 148, 88, 66, 0xd8100c0a)
    rect(116, 166, 88, 1, 0x3a3430)
    if k:
        d = item_def(k)
        text(d["name"], 120, 171, 0xf0e8d4, True)
        if d.get("locked"):
            for j, l in enumerate(wrap(d["locked"], 20)):
                text(l, 120, 180 + j * 6, 0xc8382c, True)
        else:
            for j, l in enumerate(wrap(d["desc"], 21)[:5]):
                text(l, 120, 179 + j * 6, 0xb0a898, True)
        if k in GUNS and not d.get("locked"):
            g = GUNS[k]
            bars = (("DMG", min(1.0, g["dmg"] * g["pellets"] / 112)), ("RATE", min(1.0, 0.1 / g["rate"] + 0.1)),
                    ("NOISE", g["noise"]), ("CLIP", min(1.0, g["mag"] / 20)))
            for j, _it in enumerate(bars):
                label, v = _it
                yy = 152 + (j // 2) * 7
                xx = 118 + (j % 2) * 44
                text(label, xx, yy, 0x9a9284, True)
                rect(xx + 22, yy + 1, 18, 3, 0x2a2622)
                rect(xx + 22, yy + 1, max(1, int(18 * v)), 3, 0xd8b040 if label != "NOISE" else 0xc8382c)
    else:
        text("EMPTY POCKET", 120, 171, 0x6a6458, True)
    button("< BACK", 6, 222, 80)
    button("DEPLOY >", 232, 222, 82, m.get("open"))


def draw_pause():
    rect(0, 0, 320, 240, 0xa0080605)
    text_mid("PAUSED", 80, 0xc8382c)
    for i, s in enumerate(("RESUME", "START OVER", "BACK TO THE BOARD")):
        y = 104 + i * 18
        on = i == pause_sel
        if on:
            rect(100, y - 2, 120, 13, 0x8a2a22)
        text_mid(s, y, 0xf0e8d4 if on else 0x9a9284)
