# OUTBREAK - a zombie survival game set around Bloor St W & Kipling Ave, Etobicoke.
# Map data (c) OpenStreetMap contributors, ODbL. The map is built by tools/outbreak/build_map.py.
#
# Click to grab the mouse, WASD to move, Shift to run, right mouse to aim, left mouse to shoot, R to reload,
# 1/2 pistol/rifle, Tab for the inventory, M for the map, Esc to quit.
import math

# ---- player ----
px, py, pz = 0.0, 0.0, 0.0
yaw, pitch = 180.0, -8.0   # degrees; yaw 0 looks north (-z)
vy = 0.0
RADIUS, HEIGHT = 0.35, 1.7
HIP_Y = 1.02               # the survivor model's torso pivot: aiming up/down bends here
WALK, RUN = 3.2, 6.0
SENS = 0.22                # degrees per screen pixel of mouse movement

# ---- character (models built by tools/outbreak/build_models.py) ----
body_yaw = 180.0           # where the body faces; follows the movement, or the camera while aiming
speed = 0.0                # current ground speed, m/s (smoothed)
anim_t = 0.0               # time into the leg animation
moving_back = False
weapon = "rifle"
aiming = False

# ---- guns ----
# rate: seconds between shots; spread: degrees of random miss (aimed, from the hip); kick: recoil in degrees.
# muzzle: where the barrel ends, in the character's space (x right, y up, z forward is -), when aiming level.
GUNS = {
    "pistol": {"mag": 12, "auto": False, "rate": 0.16, "reload": 1.3, "spread": (0.5, 3.0), "kick": 1.6,
               "muzzle": (0.06, 1.47, -0.68), "sound": "shot_pistol"},
    "rifle": {"mag": 30, "auto": True, "rate": 0.1, "reload": 2.1, "spread": (0.35, 3.5), "kick": 0.7,
              "muzzle": (0.14, 1.38, -0.97), "sound": "shot_rifle"},
}
RANGE = 120

# ---- inventory: a backpack grid, like an extraction shooter ----
# Items take up w x h cells and only go where they fit. Equipped things (the guns, and the magazine in each
# gun) are not in the grid.
# icon: its tile in textures/items.png (tools/outbreak/make_items.py); heal: what using it does for you.
ITEMS = {
    "mag_pistol": {"name": "PISTOL MAG", "w": 1, "h": 1, "cap": 12, "gun": "pistol"},
    "mag_rifle": {"name": "RIFLE MAG", "w": 1, "h": 2, "cap": 30, "gun": "rifle"},
    "beans": {"name": "CANNED BEANS", "w": 1, "h": 1, "icon": 2, "heal": 4, "verb": "ATE"},
    "chips": {"name": "CHIPS", "w": 1, "h": 1, "icon": 3, "heal": 3, "verb": "ATE"},
    "water": {"name": "WATER BOTTLE", "w": 1, "h": 2, "icon": 4, "heal": 3, "verb": "DRANK"},
    "bandage": {"name": "BANDAGE", "w": 1, "h": 1, "icon": 5, "heal": 30, "verb": "USED"},
    "pills": {"name": "PAINKILLERS", "w": 1, "h": 1, "icon": 6, "heal": 12, "verb": "TOOK"},
    "tshirt": {"name": "T-SHIRT", "w": 2, "h": 2, "icon": 7},
    "hoodie": {"name": "HOODIE", "w": 2, "h": 2, "icon": 8},
    "jeans": {"name": "JEANS", "w": 2, "h": 2, "icon": 9},
    # loose rounds: a stack of up to 30 in one cell; "rounds" is how many. Drop them on a magazine to load it.
    "ammo_pistol": {"name": "9MM ROUNDS", "w": 1, "h": 1, "icon": 10, "stack": 30, "ammo": "pistol"},
    "ammo_rifle": {"name": "5.56 ROUNDS", "w": 1, "h": 1, "icon": 11, "stack": 30, "ammo": "rifle"},
}
PACK_W, PACK_H = 7, 5
CELL = 20                               # pixels per grid cell on screen
pack = []                               # items in the backpack: {"kind", "x", "y", "rot", "rounds"}
loaded = {}                             # gun -> the magazine in it (an item), or None
inv_open = False
held = None                             # item being dragged: {"item", "from", "gx", "gy"} (grab offset)
note, note_t = "", 0.0                  # a short message on screen
next_shot = 0.0                         # time the gun can fire again
reload_end = 0.0                        # > t() while reloading
aim_hold = 0.0                          # firing from the hip raises the gun until this time
kick_back = 0.0                         # recoil still to settle back down (degrees)
BULLET_SPEED = 260                      # m/s: how fast tracers fly (the hit itself is decided when firing)
tracers = []                            # [x0, y0, z0, x1, y1, z1, time fired, surface normal or None]
gun_pitch = 0.0                         # how far up the gun points (degrees), so it lines up with the crosshair
holes = []                              # bullet holes: (x, y, z, sx, sy, sz)
MAX_HOLES = 80

# ---- camera (over the right shoulder) ----
CAM_BACK, CAM_SIDE, CAM_UP = 2.6, 0.7, 1.65
camx, camy, camz = 0.0, 0.0, 0.0

# ---- ground chunks (painted street layout, see build_map.py) ----
GX0, GZ0, GNX, GNZ = 0, 0, 0, 0
CHUNK = 48
VIEW = 75                  # don't draw ground further than this (it's in the fog anyway)

fps_avg = 60.0
populate_t = 0.0


DEBUG_SPAWN = None  # (x, z, yaw) to start somewhere else while testing
DEBUG_WALK = 0      # seconds to walk forward by itself at the start (testing)
DEBUG_FIRE = 0      # seconds to hold the trigger by itself, starting at 1 s (testing)
DEBUG_INV = False   # start with the inventory open (testing)
DEBUG_MAP = False   # start with the map open (testing)
DEBUG_LOOT = None   # ("fridge", True): start in front of the first one of these, searching it if True (testing)
DEBUG_RAGDOLL = None  # ("walk" or "idle", head shot?): a zombie dies 5 m in front at the start (testing)
DEBUG_ZOMBIES = 0   # put three zombies this many metres in front at the start, already after you (testing)


def _init():
    global px, py, pz, yaw, GX0, GZ0, GNX, GNZ
    s = map_thing("player_start")
    if s:
        px, pz, yaw = s.x, s.z, s.yaw
    if DEBUG_SPAWN:
        px, pz, yaw = DEBUG_SPAWN
    f = map_floor(px, pz, 0.5)  # the ground floor, not the roof
    py = f if f is not None else 0.0
    starting_kit()
    if DEBUG_INV:
        toggle_inventory()
    g = map_thing("ground")
    if g:
        GX0, GZ0, GNX, GNZ = g.x, g.z, int(g.yaw), int(g.pitch)
    load_nav()
    load_map_labels()
    load_containers()
    load_places()
    populate(True)
    if DEBUG_MAP:
        toggle_map()
    if DEBUG_LOOT:
        for c in containers:
            if c["kind"] == DEBUG_LOOT[0]:
                r = math.radians(c["yaw"])
                px, pz = c["x"] + math.sin(r) * 1.3, c["z"] - math.cos(r) * 1.3
                yaw = (c["yaw"] + 180) % 360
                if DEBUG_LOOT[1]:
                    open_search(c)
                break
    if DEBUG_RAGDOLL:  # a zombie dying right in front, to watch it fall
        fx, fz = forward()
        spawn_zombie(nav_near(px, pz, 30)[0][1])
        zb = zombies[-1]
        zb["x"], zb["y"], zb["z"] = px + fx * 5 - fz * 1.6, 0.0, pz + fz * 5 + fx * 1.6
        zb["yaw"], zb["moving"] = (yaw + 180) % 360, 1.0 if DEBUG_RAGDOLL[0] == "walk" else 0.0
        zb["hp"] = 1
        hurt_zombie(zb, 40, DEBUG_RAGDOLL[1], fx, fz)
    if DEBUG_ZOMBIES:  # a few right in front, to test with
        fx, fz = forward()
        for d, k in nav_near(px + fx * DEBUG_ZOMBIES, pz + fz * DEBUG_ZOMBIES, 6)[:3]:
            spawn_zombie(k)
            zombies[-1]["aware"] = t() + 60


def starting_kit():
    """A magazine in each gun and a few spares."""
    loaded["pistol"] = new_item("mag_pistol")
    loaded["rifle"] = new_item("mag_rifle")
    for kind, rounds in (("mag_pistol", 12), ("mag_pistol", 12), ("mag_pistol", 7), ("mag_rifle", 30), ("mag_rifle", 18),
                         ("ammo_pistol", 20)):
        it = new_item(kind, rounds)
        spot = find_spot(item_size(it))
        if spot:
            it["x"], it["y"] = spot
            pack.append(it)


def forward():
    r = math.radians(yaw)
    return math.sin(r), -math.cos(r)


# ---------------------------------------------------------------- inventory
# Grids hold items: the backpack always, and while you search something, that thing's own grid beside it.
# A grid is {"name", "items", "w", "h", "x", "y"} (x, y: where it's drawn).
def new_item(kind, rounds=None):
    d = ITEMS[kind]
    full = d.get("cap", d.get("stack", 0))
    return {"kind": kind, "x": 0, "y": 0, "rot": False, "rounds": full if rounds is None else rounds}


def item_size(it):
    d = ITEMS[it["kind"]]
    return (d["h"], d["w"]) if it["rot"] else (d["w"], d["h"])


def pack_grid():
    return {"name": "BACKPACK", "items": pack, "w": PACK_W, "h": PACK_H,
            "x": 14 if looting else PACK_X, "y": PACK_Y}


def loot_grid():
    w, h = CONTAINER_SIZE[looting["kind"]]
    return {"name": CONTAINER_NAME[looting["kind"]], "items": looting["items"], "w": w, "h": h,
            "x": 14 + PACK_W * CELL + 18, "y": PACK_Y}


def grids():
    return [pack_grid(), loot_grid()] if looting else [pack_grid()]


def fits(x, y, size, ignore=None, g=None):
    g = g or pack_grid()
    w, h = size
    if x < 0 or y < 0 or x + w > g["w"] or y + h > g["h"]:
        return False
    for o in g["items"]:
        if o is ignore:
            continue
        ow, oh = item_size(o)
        if x < o["x"] + ow and o["x"] < x + w and y < o["y"] + oh and o["y"] < y + h:
            return False
    return True


def find_spot(size, g=None):
    g = g or pack_grid()
    for y in range(g["h"]):
        for x in range(g["w"]):
            if fits(x, y, size, None, g):
                return x, y
    return None


def put_in(it, g):
    """Into the first space it fits (turned on its side if that's the only way); False if there's none."""
    for rot in (it["rot"], not it["rot"]):
        it["rot"] = rot
        spot = find_spot(item_size(it), g)
        if spot:
            it["x"], it["y"] = spot
            g["items"].append(it)
            return True
    return False


def text_mid(s, y, c):
    text(s, 160 - len(s) * 7 // 2, y, c)  # the font is 7 pixels a letter


def say(s):
    global note, note_t
    note, note_t = s, t() + 1.5


def best_mag(gun):
    """The fullest magazine in the bag for this gun, if it beats what's loaded."""
    have = loaded.get(gun)["rounds"] if loaded.get(gun) else -1
    best = None
    for it in pack:
        if ITEMS[it["kind"]].get("gun") == gun and it["rounds"] > have and (not best or it["rounds"] > best["rounds"]):
            best = it
    return best


def swap_mag(gun):
    """Load the best magazine from the bag; the old one goes into the space it leaves (same size)."""
    new = best_mag(gun)
    if not new:
        return
    old = loaded.get(gun)
    pack.remove(new)
    loaded[gun] = new
    if old:
        old["x"], old["y"], old["rot"] = new["x"], new["y"], new["rot"]
        pack.append(old)
    new["rot"] = False


def ammo_in_bag(gun):
    n = m = 0
    for it in pack:
        if ITEMS[it["kind"]].get("gun") == gun:
            n += it["rounds"]
            m += 1
    return n, m


def toggle_inventory():
    global inv_open, held, reload_end, looting
    inv_open = not inv_open
    reload_end = 0.0
    if inv_open:
        mouse_lock(False)
    else:
        if held:
            put_back(held)
            held = None
        looting = None
        mouse_lock()


def use_item(it, g):
    """Right click outside a search: use what can be used."""
    global hp
    d = ITEMS[it["kind"]]
    if "gun" in d:
        empty_mag(it)
        return
    if "ammo" in d:
        say("DROP THEM ON A MAG TO LOAD IT")
        return
    if "heal" not in d:
        say("CAN'T USE THAT YET")
        return
    if hp >= 100 and d["heal"] > 5:
        say("NOT HURT")
        return
    hp = min(100.0, hp + d["heal"])
    g["items"].remove(it)
    sfx(d.get("sound", "paper"), vol=0.6)
    say(d["verb"] + " " + d["name"])


# ---- rounds: loading magazines, emptying them, stacking ----
def gun_of(it):
    """Which gun's rounds this holds (magazines and loose rounds), or None."""
    d = ITEMS[it["kind"]]
    return d.get("gun") or d.get("ammo")


def room_in(it):
    d = ITEMS[it["kind"]]
    return d.get("cap", d.get("stack", 0)) - it["rounds"]


def combine(src, dst):
    """Move rounds from src into dst (a magazine or a stack, the same calibre). Returns how many moved,
    or -1 if they don't go together. A magazine dropped on rounds empties into them."""
    if src is dst or gun_of(src) is None or gun_of(src) != gun_of(dst):
        return -1
    n = min(src["rounds"], room_in(dst))
    src["rounds"] -= n
    dst["rounds"] += n
    return n


def empty_mag(mag):
    """Right click on a magazine: its rounds go into stacks in the bag (topping up ones there first)."""
    if not mag["rounds"]:
        say("ALREADY EMPTY")
        return
    kind = "ammo_" + ITEMS[mag["kind"]]["gun"]
    for it in pack:
        if it["kind"] == kind and mag["rounds"]:
            combine(mag, it)
    while mag["rounds"]:
        stack = new_item(kind, 0)
        combine(mag, stack)
        if not put_in(stack, pack_grid()):
            mag["rounds"] += stack["rounds"]
            say("NO ROOM FOR THE ROUNDS")
            break
    sfx("shell", vol=0.5)


# ---- searching furniture and bodies ----
# Each container is filled the first time it's opened, from its kind's loot table:
# (item, chance, how many tries). Magazines come part-full.
CONTAINER_SIZE = {"cupboard": (5, 3), "fridge": (4, 5), "drawers": (5, 4), "gun_locker": (4, 5), "shelf": (7, 4),
                  "desk": (5, 3), "body": (4, 3)}
CONTAINER_NAME = {"cupboard": "CUPBOARD", "fridge": "FRIDGE", "drawers": "DRAWERS", "gun_locker": "GUN LOCKER",
                  "shelf": "SHELF", "desk": "DESK", "body": "BODY"}
LOOT = {
    "cupboard": [("beans", 0.5, 3), ("chips", 0.35, 2), ("water", 0.25, 2), ("pills", 0.08, 1), ("bandage", 0.06, 1)],
    "fridge": [("water", 0.55, 3), ("beans", 0.2, 1), ("chips", 0.15, 1)],
    "drawers": [("tshirt", 0.45, 2), ("hoodie", 0.3, 1), ("jeans", 0.35, 1), ("bandage", 0.12, 1), ("pills", 0.08, 1),
                ("mag_pistol", 0.04, 1), ("ammo_pistol", 0.06, 1)],
    "gun_locker": [("mag_pistol", 0.6, 2), ("mag_rifle", 0.45, 2), ("ammo_pistol", 0.6, 3), ("ammo_rifle", 0.5, 3),
                   ("bandage", 0.25, 1)],
    "shelf": [("beans", 0.4, 4), ("chips", 0.4, 4), ("water", 0.35, 3), ("bandage", 0.15, 2), ("pills", 0.12, 2)],
    "desk": [("chips", 0.3, 1), ("water", 0.3, 1), ("pills", 0.15, 1), ("bandage", 0.05, 1), ("ammo_pistol", 0.03, 1)],
    "body": [("chips", 0.12, 1), ("beans", 0.08, 1), ("water", 0.1, 1), ("pills", 0.08, 1), ("bandage", 0.08, 1),
             ("mag_pistol", 0.04, 1), ("ammo_pistol", 0.06, 1)],
}
containers = []             # {"kind", "x", "y", "z", "yaw", "items" (None until opened)}
looting = None              # the container or body being searched
nearby = None               # what E would search right now
nearby_t = 0.0


def load_containers():
    for th in map_things("container"):
        containers.append({"kind": th.name, "x": th.x, "y": th.y, "z": th.z, "yaw": th.yaw, "items": None})


def roll_loot(kind):
    items = []
    g = {"items": items, "w": CONTAINER_SIZE[kind][0], "h": CONTAINER_SIZE[kind][1]}
    for name, chance, tries in LOOT[kind]:
        for _ in range(tries):
            if rnd() < chance:
                d = ITEMS[name]
                if "cap" in d:      # magazines: often empty, else part full
                    n = 0 if rnd() < 0.35 else int(d["cap"] * (0.2 + rnd() * 0.8)) + 1
                elif "stack" in d:  # a handful to a full stack
                    n = int(d["stack"] * (0.2 + rnd() * 0.8)) + 1
                else:
                    n = None
                it = new_item(name, min(n, d.get("cap", d.get("stack", 0))) if n is not None else None)
                put_in(it, g)
    return items


def find_nearby():
    """The furniture or body within reach that you're closest to and can see."""
    best, bd = None, 1.7
    for c in containers:
        if abs(c["x"] - px) > 2.5 or abs(c["z"] - pz) > 2.5:
            continue
        r = math.radians(c["yaw"])
        fx, fz = c["x"] + math.sin(r) * 0.6, c["z"] - math.cos(r) * 0.6  # just in front of it
        d = math.sqrt((fx - px) ** 2 + (fz - pz) ** 2)
        if d < bd and sees(px, py + 1.0, pz, fx, c["y"] + 0.6, fz):
            best, bd = c, d
    for c in corpses:
        d = math.sqrt((c["x"] - px) ** 2 + (c["z"] - pz) ** 2)
        if d < bd and d < 1.6:
            best, bd = c, d
    return best


def open_search(c):
    global looting
    if c["items"] is None:
        c["items"] = roll_loot(c["kind"])
    looting = c
    if not inv_open:
        toggle_inventory()
    sfx("paper" if c["kind"] == "body" else "open", vol=0.6)


# screen layout
PACK_X, PACK_Y = 160, 56
GUN_SLOTS = (("rifle", 14, 56), ("pistol", 14, 120))  # gun box at (x, y), 96 x 40; its mag cell to the right
GUN_W, GUN_H = 96, 40


def mag_cell(gun):
    for g, x, y in GUN_SLOTS:
        if g == gun:
            w, h = ITEMS["mag_" + gun]["w"], ITEMS["mag_" + gun]["h"]
            return x + GUN_W + 6, y, w * CELL, h * CELL
    return None


def inside(mx, my, r):
    return r[0] <= mx < r[0] + r[2] and r[1] <= my < r[1] + r[3]


def grid_under(mx, my):
    for g in grids():
        if inside(mx, my, (g["x"], g["y"], g["w"] * CELL, g["h"] * CELL)):
            return g
    return None


def item_under(mx, my):
    for g in grids():
        for it in g["items"]:
            w, h = item_size(it)
            if inside(mx, my, (g["x"] + it["x"] * CELL, g["y"] + it["y"] * CELL, w * CELL, h * CELL)):
                return g, it
    return None, None


def cell_at(mx, my, g):
    return int((mx - g["x"]) // CELL), int((my - g["y"]) // CELL)


def grid_named(name):
    for g in grids():
        if g["name"] == name:
            return g
    return None


def put_back(h):
    it = h["item"]
    g = grid_named(h["from"]) if h["from"] not in GUNS else None
    if g is not None:
        it["x"], it["y"], it["rot"] = h["ox"], h["oy"], h["orot"]
        g["items"].append(it)
    elif h["from"] in GUNS:
        loaded[h["from"]] = it
    else:  # the thing it came from is gone (closed): into the bag if it fits
        put_in(it, pack_grid())


def inventory_update():
    global held
    mx, my = mouse_x(), mouse_y()
    if held is None and mouse_btnp(1):  # right click: move it across, or use it
        g, it = item_under(mx, my)
        if it:
            if looting:
                other = grids()[1] if g["name"] == "BACKPACK" else grids()[0]
                g["items"].remove(it)
                if not put_in(it, other):
                    g["items"].append(it)
                    say("NO ROOM")
            else:
                use_item(it, g)
    if held is None and mouse_btnp(0):
        g, it = item_under(mx, my)
        if it:
            g["items"].remove(it)
            cx, cy = cell_at(mx, my, g)
            held = {"item": it, "from": g["name"], "ox": it["x"], "oy": it["y"], "orot": it["rot"],
                    "gx": cx - it["x"], "gy": cy - it["y"]}
        elif not looting:
            for gun, _, _ in GUN_SLOTS:
                if loaded.get(gun) and inside(mx, my, mag_cell(gun)):
                    held = {"item": loaded[gun], "from": gun, "gx": 0, "gy": 0}
                    loaded[gun] = None
                    break
    if held and keyp("r"):  # turn it on its side
        it = held["item"]
        it["rot"] = not it["rot"]
        held["gx"], held["gy"] = held["gy"], held["gx"]
    if held and not mouse_btn(0):
        it = held["item"]
        gun = ITEMS[it["kind"]].get("gun")
        g = grid_under(mx, my)
        # dropped on rounds or a magazine of the same calibre (in a grid, or loaded in a gun): move rounds across
        _, target = item_under(mx, my)
        if target is None and not looting:
            for gn, _, _ in GUN_SLOTS:
                if loaded.get(gn) and inside(mx, my, mag_cell(gn)) and "ammo" in ITEMS[it["kind"]]:
                    target = loaded[gn]
        if target is not None:
            n = combine(it, target)
            if n >= 0:
                if n == 0:
                    say("FULL" if room_in(target) == 0 else "EMPTY")
                else:
                    sfx("shell", vol=0.5)
                if it["rounds"] or "ammo" not in ITEMS[it["kind"]]:
                    put_back(held)   # what's left goes back where it came from (an emptied stack is used up)
                held = None
                return
        placed = False
        if g:
            cx, cy = cell_at(mx, my, g)
            x, y = cx - held["gx"], cy - held["gy"]
            if fits(x, y, item_size(it), None, g):
                it["x"], it["y"] = x, y
                g["items"].append(it)
                placed = True
        if not placed and gun and not looting and inside(mx, my, mag_cell(gun)):
            old = loaded.get(gun)  # into the gun, swapping out what was in it
            loaded[gun] = it
            it["rot"] = False
            placed = True
            if old:
                src = grid_named(held["from"]) if held["from"] not in GUNS else None
                if src is not None:  # the old one takes the new one's place
                    old["x"], old["y"], old["rot"] = held["ox"], held["oy"], held["orot"]
                    src["items"].append(old)
                elif held["from"] in GUNS:
                    loaded[held["from"]] = old
                else:
                    put_in(old, pack_grid())
        if not placed:
            put_back(held)
            if g:
                say("NO ROOM THERE")
        held = None


def draw_item(it, x, y, w, h):
    """The item's picture in a w x h pixel box. Rotated items lie on their side."""
    kind, rot = it["kind"], it["rot"]
    d = ITEMS[kind]
    if "icon" in d:  # from the sheet (tools/outbreak/make_items.py)
        image("items", x, y, w, h, d["icon"] * 40, 40 if rot else 0, w, h)
        if "stack" in d:  # how many, in the corner
            s = str(it["rounds"])
            rect(x + w - len(s) * 4 - 1, y + h - 7, len(s) * 4 + 1, 7, 0xd0101214)
            text(s, x + w - len(s) * 4, y + h - 6, 0xffffff, True)
        return
    lw, lh = (h, w) if rot else (w, h)  # the box as if it weren't rotated

    def r(x0, y0, w0, h0, c):
        if rot:
            rect(x + y0, y + lw - x0 - w0, h0, w0, c)
        else:
            rect(x + x0, y + y0, w0, h0, c)

    if kind == "mag_pistol":
        cx = lw // 2 - 3
        r(cx, 5, 6, 10, 0x3a3d44)
        r(cx + 1, 6, 1, 8, 0x50545c)
        r(cx - 1, 14, 8, 3, 0x24262c)
        if it["rounds"]:
            r(cx + 1, 3, 4, 2, 0xd4a640)
    elif kind == "mag_rifle":
        # a curved magazine: steps that lean forward as they go down
        for i in range(6):
            r(lw // 2 - 4 + i // 2, 5 + i * 5, 7, 6, 0x2e3036 if i % 2 else 0x34373e)
        r(lw // 2 - 3 + 3, 33, 8, 3, 0x202228)
        if it["rounds"]:
            r(lw // 2 - 3, 3, 5, 2, 0xd4a640)
    # how full: a brass bar up the right-hand side
    cap = d.get("cap", 0)
    if cap:
        full = (h - 4) * it["rounds"] // cap
        rect(x + w - 3, y + 2, 1, h - 4, 0x30302a)
        if full:
            rect(x + w - 3, y + h - 2 - full, 1, full, 0xd4a640)


def draw_gun(gun, x, y):
    if gun == "rifle":
        for x0, y0, w0, h0, c in ((8, 19, 16, 8, 0x8a5c36), (8, 19, 16, 1, 0xa87448), (24, 16, 32, 9, 0x50545e),
                                  (24, 16, 32, 1, 0x6a6e78), (56, 17, 22, 6, 0x5a5e68), (78, 19, 14, 2, 0x40444c),
                                  (34, 25, 6, 9, 0x50545e), (30, 13, 18, 3, 0x40444c)):
            rect(x + x0, y + y0, w0, h0, c)
        if loaded.get(gun):
            rect(x + 45, y + 25, 7, 11, 0x5a5e68)
    else:
        for x0, y0, w0, h0, c in ((34, 17, 34, 7, 0x60646e), (34, 17, 34, 1, 0x7a7e88), (38, 24, 28, 3, 0x4a4e58),
                                  (56, 27, 9, 11, 0x6a5240), (46, 27, 8, 1, 0x4a4e58), (46, 27, 1, 4, 0x4a4e58)):
            rect(x + x0, y + y0, w0, h0, c)


def box(x, y, w, h, fill, edge):
    rect(x, y, w, h, edge)
    rect(x + 1, y + 1, w - 2, h - 2, fill)


def draw_grid(g, mx, my):
    """One grid and what's in it; returns the item under the pointer, if any."""
    hover = None
    text(g["name"], g["x"], 42, 0x8a9098)
    for gy in range(g["h"]):
        for gx in range(g["w"]):
            box(g["x"] + gx * CELL, g["y"] + gy * CELL, CELL, CELL, 0x15171c, 0x262a32)
    under = grid_under(mx, my)
    if held and under and under["name"] == g["name"]:  # where it would land
        it = held["item"]
        cx, cy = cell_at(mx, my, g)
        x, y = cx - held["gx"], cy - held["gy"]
        w, h = item_size(it)
        ok = fits(x, y, (w, h), None, g)
        for j in range(h):
            for i in range(w):
                if 0 <= x + i < g["w"] and 0 <= y + j < g["h"]:
                    rect(g["x"] + (x + i) * CELL + 1, g["y"] + (y + j) * CELL + 1, CELL - 2, CELL - 2,
                         0x2e4a2e if ok else 0x4a2424)
    for it in g["items"]:
        w, h = item_size(it)
        x, y = g["x"] + it["x"] * CELL, g["y"] + it["y"] * CELL
        box(x + 1, y + 1, w * CELL - 2, h * CELL - 2, 0x22252c, 0x3a3e48)
        draw_item(it, x + 1, y + 1, w * CELL - 2, h * CELL - 2)
        if held is None and inside(mx, my, (x, y, w * CELL, h * CELL)):
            hover = it
    if not g["items"] and g["name"] != "BACKPACK":
        text("EMPTY", g["x"] + g["w"] * CELL // 2 - 17, g["y"] + g["h"] * CELL // 2 - 6, 0x4a5058)
    return hover


def draw_inventory():
    rect(0, 0, 320, 240, 0xc0080a0e)
    mx, my = mouse_x(), mouse_y()
    text("SEARCHING" if looting else "INVENTORY", 4, 4, 0xd0c8a0)
    hover = None
    if not looting:
        # equipped: each gun, and the magazine in it
        text("EQUIPPED", 14, 42, 0x8a9098)
        for gun, x, y in GUN_SLOTS:
            box(x, y, GUN_W, GUN_H, 0x1a1c22 if gun != weapon else 0x222a22, 0x4a4e58 if gun != weapon else 0x6a8a5a)
            draw_gun(gun, x, y)
            text(gun.upper(), x + 3, y + 2, 0x8a9098)
            cx, cy, cw, ch = mag_cell(gun)
            drop_ok = held and ITEMS[held["item"]["kind"]].get("gun") == gun and inside(mx, my, (cx, cy, cw, ch))
            box(cx, cy, cw, ch, 0x2a3a2a if drop_ok else 0x14161a, 0x4a4e58)
            m = loaded.get(gun)
            if m:
                draw_item(m, cx, cy, cw, ch)
                if inside(mx, my, (cx, cy, cw, ch)):
                    hover = m
    for g in grids():
        hover = draw_grid(g, mx, my) or hover
    # the item in your hand follows the pointer
    if held:
        it = held["item"]
        w, h = item_size(it)
        x, y = mx - held["gx"] * CELL - CELL // 2, my - held["gy"] * CELL - CELL // 2
        box(x, y, w * CELL, h * CELL, 0x2a2e36, 0xd0c8a0)
        draw_item(it, x + 1, y + 1, w * CELL - 2, h * CELL - 2)
        hover = it
    if hover:
        d = ITEMS[hover["kind"]]
        s = d["name"]
        if "cap" in d:
            s += "  " + str(hover["rounds"]) + "/" + str(d["cap"])
        elif "stack" in d:
            s += "  x" + str(hover["rounds"])
        text(s, 14, 176, 0xe0dccc)
    if t() < note_t:
        text_mid(note, 192, 0xe06050)
    if looting:
        text("DRAG or RIGHT CLICK to take   R turn", 4, 212, 0x6a7078)
        text("TAB / E close", 4, 226, 0x6a7078)
    else:
        text("DRAG move  R turn  RIGHT CLICK use / empty", 4, 212, 0x6a7078)
        text("drop rounds on a mag, a mag on a gun  TAB", 4, 226, 0x6a7078)
    # cursor
    rect(mx, my, 1, 7, 0xffffff)
    rect(mx, my, 5, 1, 0xffffff)
    rect(mx + 1, my + 1, 1, 4, 0xffffff)


def aim_dir(y, p):
    ry, rp = math.radians(y), math.radians(p)
    return math.cos(rp) * math.sin(ry), math.sin(rp), -math.cos(rp) * math.cos(ry)


def crosshair_point(y, p):
    """What the middle of the screen is looking at: the first wall or floor along the camera's line."""
    place_camera()
    dx, dy, dz = aim_dir(y, p)
    dist = RANGE
    h = raycast(camx, camy, camz, dx, dy, dz, RANGE)
    if h:
        dist = h.dist
    if dy < 0 and camy > 0:  # the painted street at y = 0 sits above the slab the ray would hit
        dist = min(dist, -camy / dy)
    zh = zombie_hit(camx, camy, camz, dx, dy, dz, dist)  # zombies stop the line too, so the gun aims at them
    if zh:
        dist = zh[0] + 0.05
    return camx + dx * dist, camy + dy * dist, camz + dz * dist


def aim_at(g):
    """Body yaw and gun pitch that put the muzzle's line through the crosshair point."""
    ax, ay, az = crosshair_point(yaw, pitch)
    dx, dz = ax - px, az - pz
    dist = max(1.0, math.sqrt(dx * dx + dz * dz))
    # the gun sits right of the body's middle, so turn a touch left to bring its line across
    by = math.degrees(math.atan2(dx, -dz)) - math.degrees(math.asin(min(1, g["muzzle"][0] / dist)))
    gp = gun_pitch
    for _ in range(2):  # the muzzle moves as the body bends, so settle it in two passes
        mx, my, mz = muzzle_pos(g, by, gp)
        h = math.sqrt((ax - mx) ** 2 + (az - mz) ** 2)
        gp = max(-60, min(50, math.degrees(math.atan2(ay - my, max(0.3, h)))))
    return by, gp


def muzzle_pos(g, by=None, gp=None):
    """Where the barrel ends: the gun's muzzle point turned with the bend at the hips and the body's yaw."""
    x, y, z = g["muzzle"]
    f, u = -z, y - HIP_Y
    a = math.radians(gun_pitch if gp is None else gp)
    f, u = f * math.cos(a) - u * math.sin(a), f * math.sin(a) + u * math.cos(a)
    b = math.radians(body_yaw if by is None else by)
    fx, fz = math.sin(b), -math.cos(b)
    return px + math.cos(b) * x + fx * f, py + HIP_Y + u, pz + math.sin(b) * x + fz * f


def fire(g):
    global next_shot, pitch, yaw, kick_back
    m = loaded.get(weapon)
    if not m or m["rounds"] <= 0:
        sfx("dry_fire")
        next_shot = t() + 0.3
        return
    m["rounds"] -= 1
    next_shot = t() + g["rate"]
    spread = g["spread"][0 if mouse_btn(1) else 1] + (1.5 if speed > 0.5 else 0)
    # the bullet leaves the muzzle and flies at the crosshair point (plus a little spread)
    tx, ty, tz = crosshair_point(yaw + (rnd() * 2 - 1) * spread, pitch + (rnd() * 2 - 1) * spread)
    mx, my, mz = muzzle_pos(g)
    vx, vy_, vz = tx - mx, ty - my, tz - mz
    dist = math.sqrt(vx * vx + vy_ * vy_ + vz * vz)
    hx, hy, hz, n = tx, ty, tz, None
    h = raycast(mx, my, mz, vx, vy_, vz, dist + 0.05)  # anything between the gun and the target?
    corpse_hit = None
    if h:
        hx, hy, hz, n = h.x, h.y, h.z, (h.nx, h.ny, h.nz)
        if h.body is not None and ragdoll_of(h.body):
            corpse_hit, n = h.body, None
    if vy_ < 0 and my > 0:  # the street picture at y = 0
        k = -my / vy_
        if k <= 1.001 and (not h or k * dist < h.dist):
            hx, hy, hz, n = mx + vx * k, 0.0, mz + vz * k, (0, 1, 0)
            corpse_hit = None
    # a zombie in the way?
    flesh = corpse_hit is not None
    if corpse_hit is not None and dist > 0:  # a body on the ground: it jerks with the hit
        corpse_hit.push(vx / dist * 12, 0, vz / dist * 12, (hx, hy, hz))
        sfx("flesh", vol=0.6)
    hd = math.sqrt((hx - mx) ** 2 + (hy - my) ** 2 + (hz - mz) ** 2)
    zh = zombie_hit(mx, my, mz, vx / dist, vy_ / dist, vz / dist, hd) if dist > 0 else None
    if zh:
        s, zb, head = zh
        hx, hy, hz, n, flesh = mx + vx / dist * s, my + vy_ / dist * s, mz + vz / dist * s, None, True
        corpse_hit = None
        hurt_zombie(zb, DAMAGE[weapon], head, vx, vz)
    hear(weapon)
    sfx(g["sound"])
    sfx(g["sound"] + "_boom", vol=0.8)
    sfx("shell", vol=0.35)
    burst("muzzle", mx, my, mz, yaw=body_yaw)
    tracers.append([mx, my, mz, hx, hy, hz, t(), n, flesh])
    # recoil
    k = g["kick"] * (0.7 + rnd() * 0.6)
    pitch = min(40, pitch + k)
    kick_back += k * 0.8
    yaw += (rnd() * 2 - 1) * g["kick"] * 0.4


def add_hole(x, y, z, n):
    """A small dark square on whatever the bullet hit, lying flat on its face."""
    S, T = 0.06, 0.012
    nx, ny, nz = n
    if abs(ny) > 0.5:
        holes.append((x, y + ny * 0.004, z, S, T, S))
    elif abs(nx) > 0.5:
        holes.append((x + nx * 0.004, y, z, T, S, S))
    else:
        holes.append((x, y, z + nz * 0.004, S, S, T))
    if len(holes) > MAX_HOLES:
        holes.pop(0)


def draw_shots():
    global tracers
    for h in holes:
        cube(h[0], h[1], h[2], h[3], h[4], h[5], 0x1c1a18)
    now = t()
    keep = []
    for tr in tracers:
        x0, y0, z0, x1, y1, z1, t0, n, flesh = tr
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        L = max(0.01, math.sqrt(dx * dx + dy * dy + dz * dz))
        head = (now - t0) * BULLET_SPEED + 1.0  # how far the bullet has got
        if head >= L and n is not None:  # arrived: knock dust off whatever it hit
            burst("impact", x1, y1, z1, s=0.8)
            burst("spark", x1, y1, z1)
            add_hole(x1, y1, z1, n)
            tr[7] = None
        if head >= L and flesh:
            burst("blood", x1, y1, z1)
            tr[8] = False
        tail = head - 4.0
        if tail >= L:
            continue
        keep.append(tr)
        a, b = max(0, tail) / L, min(L, head) / L
        if b <= a:
            continue
        # cube() turns about X after Y, so these two angles lay its long side along the line
        rx = math.degrees(math.atan2(dy, -dz))
        ry = math.degrees(math.asin(max(-1, min(1, dx / L))))
        c = (a + b) / 2
        cube(x0 + dx * c, y0 + dy * c, z0 + dz * c, 0.02, 0.02, (b - a) * L, 0xffe6a0, rx, ry, 0)
    tracers = keep


# ---------------------------------------------------------------- zombies
# They shamble about the streets and houses until they see you or hear a shot, then come for you. To get
# round walls they follow the navigation graph build_map.py bakes into the map (things of type "nav"): every
# half second the distance from each spot to you is worked out, and a zombie heads for whichever linked spot
# is closest to you. When it can see you close by it just walks straight at you.
ZOMBIE_MODELS = ("zombie_a", "zombie_b", "zombie_c")
ZOMBIES_NEAR = 14           # how many to keep around you
ZOMBIE_R = 0.3
ZOMBIE_HP = 100
SIGHT, SIGHT_CONE = 24, 70  # metres, and degrees either side of where it faces
HEARING = {"pistol": 32, "rifle": 46}
DAMAGE = {"pistol": 34, "rifle": 30}   # body shot; head shots do three times as much
BITE = 15                   # damage to you per hit
zombies = []                # dicts, see spawn_zombie
corpses = []                # {"x", "y", "z", "yaw", "model", "t" (died), "kind": "body", "items"}
MAX_CORPSES = 24
RAG_STIFF = ("shin_l", "shin_r", "forearm_l", "forearm_r")  # knees and elbows don't bend when they go down
NAVX, NAVZ, NAVL = [], [], []   # nav spots and their links
nav_cells = {}              # (cell x, cell z) -> spot indexes, 8 m cells
nav_dist = {}               # spot -> walking distance to the player (only spots within reach)
nav_time = 0.0
NAV_CELL = 8.0
FAR = 1e9

hp = 100.0
hurt_t = -10.0              # when you were last hit
dead_t = 0.0                # when you died (0 = alive)
kills = 0


def load_nav():
    for th in map_things("nav"):
        i = len(NAVX)
        NAVX.append(th.x)
        NAVZ.append(th.z)
        NAVL.append([int(s) for s in th.name.split(",")] if th.name and th.name != "-" else [])
        key = (int(th.x // NAV_CELL), int(th.z // NAV_CELL))
        if key not in nav_cells:
            nav_cells[key] = []
        nav_cells[key].append(i)


def nav_near(x, z, r):
    """Spots within r metres, nearest first: [(distance, index)]."""
    out = []
    n = int(r // NAV_CELL) + 1
    cx, cz = int(x // NAV_CELL), int(z // NAV_CELL)
    for i in range(cx - n, cx + n + 1):
        for j in range(cz - n, cz + n + 1):
            for k in nav_cells.get((i, j), ()):
                d = math.sqrt((NAVX[k] - x) ** 2 + (NAVZ[k] - z) ** 2)
                if d <= r:
                    out.append((d, k))
    out.sort()
    return out


def sees(x0, y0, z0, x1, y1, z1):
    """Nothing solid on the straight line between two points."""
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 0.05:
        return True
    h = raycast(x0, y0, z0, dx, dy, dz, L)
    return h is None or h.dist > L - 0.1


def update_nav_dist():
    """Walking distance from every spot within ~90 m to the player (Dijkstra over the nav links)."""
    global nav_dist
    import heapq
    dist = {}
    heap = []
    for d, k in nav_near(px, pz, 12)[:12]:
        if sees(px, py + 1.0, pz, NAVX[k], py + 1.0, NAVZ[k]):
            heapq.heappush(heap, (d, k))
    if not heap:  # somewhere odd: take the nearest few anyway
        for d, k in nav_near(px, pz, 20)[:3]:
            heapq.heappush(heap, (d, k))
    while heap:
        d, k = heapq.heappop(heap)
        if k in dist:
            continue
        dist[k] = d
        if d > 90:
            continue
        x, z = NAVX[k], NAVZ[k]
        for m in NAVL[k]:
            if m not in dist:
                heapq.heappush(heap, (d + math.sqrt((NAVX[m] - x) ** 2 + (NAVZ[m] - z) ** 2), m))
    nav_dist = dist


def spawn_zombie(k):
    """A new zombie standing on nav spot k."""
    x, z = NAVX[k], NAVZ[k]
    f = map_floor(x, z, 0.5)
    zombies.append({
        "x": x, "y": f if f is not None else 0.0, "z": z, "yaw": rnd() * 360,
        "hp": ZOMBIE_HP, "model": ZOMBIE_MODELS[int(rnd() * len(ZOMBIE_MODELS)) % len(ZOMBIE_MODELS)],
        "speed": 0.8 + rnd() * 0.5, "moving": 0.0, "walk_t": rnd() * 2, "phase": rnd() * 5,
        "node": k, "aware": 0.0, "see": False, "think": t() + rnd() * 0.3, "attack": -10.0, "hit_done": True,
        "flinch": 0.0, "groan": t() + 2 + rnd() * 8, "pause": 0.0, "last_x": x, "last_z": z, "stuck_t": t(),
        "items": roll_loot("body"),  # what's in its pockets: only found by searching the body
    })


def populate(first=False):
    """Keep about ZOMBIES_NEAR around: let far-off ones go, and bring new ones in out of sight."""
    global zombies
    zombies = [zb for zb in zombies if zb["aware"] > t() or (zb["x"] - px) ** 2 + (zb["z"] - pz) ** 2 < 95 * 95]
    tries = 0
    while len(zombies) < ZOMBIES_NEAR and tries < 40 and NAVX:
        tries += 1
        k = int(rnd() * len(NAVX)) % len(NAVX)
        d = math.sqrt((NAVX[k] - px) ** 2 + (NAVZ[k] - pz) ** 2)
        lo = 22 if first else 40
        if not (lo < d < 75):
            continue
        if d < 55 and sees(px, py + 1.5, pz, NAVX[k], 1.5, NAVZ[k]):
            continue  # don't pop into view
        spawn_zombie(k)


def hear(gun):
    """A gunshot: everything within earshot knows where you are for a while."""
    r = HEARING[gun]
    for zb in zombies:
        if (zb["x"] - px) ** 2 + (zb["z"] - pz) ** 2 < r * r:
            zb["aware"] = max(zb["aware"], t() + 14)


def pick_node(zb):
    """The best spot to head for from here: close by, reachable in a straight line, and nearest to the player."""
    best, bk = FAR, None
    for d, k in nav_near(zb["x"], zb["z"], 10)[:10]:
        rest = nav_dist.get(k, FAR / 2) if zb["aware"] > t() else 0
        if d + rest < best and sees(zb["x"], zb["y"] + 1.0, zb["z"], NAVX[k], zb["y"] + 1.0, NAVZ[k]):
            best, bk = d + rest, k
    return bk


def next_node(zb):
    """Reached its spot: on to the linked spot nearest the player (or a random one when wandering)."""
    k = zb["node"]
    links = NAVL[k] if k is not None else []
    if not links:
        return pick_node(zb)
    if zb["aware"] > t():
        best, bm = FAR, None
        for m in links:
            d = math.sqrt((NAVX[m] - NAVX[k]) ** 2 + (NAVZ[m] - NAVZ[k]) ** 2) + nav_dist.get(m, FAR)
            if d < best:
                best, bm = d, m
        if bm is None:  # out of the mapped area: head the way the player is
            bm = min(links, key=lambda m: (NAVX[m] - px) ** 2 + (NAVZ[m] - pz) ** 2)
        return bm
    return links[int(rnd() * len(links)) % len(links)]


def zombie_blocked(x, y, z):
    return map_blocked(x, y, z, ZOMBIE_R, 1.6)


def update_zombies(d):
    global hp, hurt_t, nav_time
    now = t()
    alive = dead_t == 0
    chasing = False
    for zb in zombies:
        if zb["aware"] > now:
            chasing = True
            break
    if alive and now >= nav_time and chasing:
        update_nav_dist()
        nav_time = now + 0.5
    for zb in zombies:
        x, z = zb["x"], zb["z"]
        dx, dz = px - x, pz - z
        dist = math.sqrt(dx * dx + dz * dz)
        # look and listen a few times a second
        if now >= zb["think"]:
            zb["think"] = now + 0.25 + rnd() * 0.1
            zb["see"] = False
            if alive and dist < SIGHT:
                facing = (math.degrees(math.atan2(dx, -dz)) - zb["yaw"] + 180) % 360 - 180
                if (abs(facing) < SIGHT_CONE or dist < 4 or zb["aware"] > now) and \
                        sees(x, zb["y"] + 1.6, z, px, py + 1.4, pz):
                    zb["see"] = True
                    if zb["aware"] < now:
                        zb["node"] = None  # it was wandering: find a new way
                    zb["aware"] = now + 10
            if alive and dist < (6 if speed > 4.5 else 2.5):  # footsteps right behind it
                zb["aware"] = max(zb["aware"], now + 6)
        aware = zb["aware"] > now and alive
        # attacking: a lunge, and the hit lands partway through
        if now - zb["attack"] < 1.0:
            if not zb["hit_done"] and now - zb["attack"] > 0.45:
                zb["hit_done"] = True
                if alive and dist < 1.5:
                    hp -= BITE
                    hurt_t = now
                    sfx("hurt")
                    if hp <= 0:
                        die()
            zb["yaw"] += turn_towards(zb["yaw"], math.degrees(math.atan2(dx, -dz)), 120 * d)
            zb["moving"] = 0.0
            continue
        if aware and dist < 1.15 and zb["see"] and now - zb["attack"] > 1.7:  # a moment to recover between swipes
            zb["attack"], zb["hit_done"] = now, False
            sfx("zswipe", vol=0.7)
            continue
        # where to walk
        tx = tz = None
        if aware and zb["see"] and dist < 14:
            tx, tz = px, pz
            zb["node"] = None
        else:
            if zb["node"] is None:
                zb["node"] = pick_node(zb)
            k = zb["node"]
            if k is not None:
                if (NAVX[k] - x) ** 2 + (NAVZ[k] - z) ** 2 < 0.6 * 0.6:
                    zb["node"] = k = next_node(zb)
                    if not aware and rnd() < 0.3:
                        zb["pause"] = now + 1 + rnd() * 3  # stop and sway for a bit
                if k is not None:
                    tx, tz = NAVX[k], NAVZ[k]
        want = 0.0
        if tx is not None and now >= zb["pause"]:
            mx, mz = tx - x, tz - z
            L = math.sqrt(mx * mx + mz * mz)
            if L > 0.05:
                zb["yaw"] += turn_towards(zb["yaw"], math.degrees(math.atan2(mx, -mz)), 140 * d)
                # walk the way it faces, so it turns corners rather than sliding sideways
                r = math.radians(zb["yaw"])
                fx, fz = math.sin(r), -math.cos(r)
                want = zb["speed"] * (1.0 if aware else 0.6)
                step = want * d
                nx, nz = x + fx * step, z + fz * step
                # keep out of each other's way, and off the player
                for o in zombies:
                    if o is not zb:
                        ox, oz = nx - o["x"], nz - o["z"]
                        q = ox * ox + oz * oz
                        if 0.0001 < q < 0.36:
                            s = (0.6 - math.sqrt(q)) * 0.5
                            nx += ox / math.sqrt(q) * s
                            nz += oz / math.sqrt(q) * s
                if alive and (nx - px) ** 2 + (nz - pz) ** 2 < 0.75 * 0.75:
                    nx, nz = x, z
                if not zombie_blocked(nx, zb["y"], z):
                    zb["x"] = nx
                if not zombie_blocked(zb["x"], zb["y"], nz):
                    zb["z"] = nz
        moved = math.sqrt((zb["x"] - x) ** 2 + (zb["z"] - z) ** 2)
        zb["moving"] += ((moved / d if d > 0 else 0) - zb["moving"]) * min(1, 8 * d)
        zb["walk_t"] += moved / 1.1 * 1.6  # the shamble loop covers about 1.1 m
        # stuck on something: pick a new way
        if now - zb["stuck_t"] > 2.0:
            if (zb["x"] - zb["last_x"]) ** 2 + (zb["z"] - zb["last_z"]) ** 2 < 0.25 and want > 0:
                zb["node"] = None if zb["node"] is None or rnd() < 0.5 else next_node(zb)
            zb["last_x"], zb["last_z"], zb["stuck_t"] = zb["x"], zb["z"], now
        f = map_floor(zb["x"], zb["z"], zb["y"] + 0.4)
        if f is not None:
            zb["y"] = f
        zb["flinch"] *= max(0, 1 - 8 * d)
        if now >= zb["groan"]:
            zb["groan"] = now + 5 + rnd() * 9
            v = 1 - dist / 28
            if v > 0.05:
                sfx("zgroan" + str(1 + int(rnd() * 2) % 2), vol=v * (1 if aware else 0.6))


def zombie_hit(x0, y0, z0, dx, dy, dz, max_d):
    """The first zombie on a shot's line within max_d: (distance, zombie, head?) or None."""
    best = None
    hl = math.sqrt(dx * dx + dz * dz)
    for zb in zombies:
        r = math.radians(zb["yaw"])
        fx, fz = math.sin(r), -math.cos(r)
        # the head: a ball where it hangs, forward of the hips
        hx, hy, hz = zb["x"] + fx * 0.22, zb["y"] + 1.6, zb["z"] + fz * 0.22
        ox, oy, oz = x0 - hx, y0 - hy, z0 - hz
        b = ox * dx + oy * dy + oz * dz
        c = ox * ox + oy * oy + oz * oz - 0.16 * 0.16
        disc = b * b - c
        if disc >= 0:
            s = -b - math.sqrt(disc)
            if 0 < s < max_d and (best is None or s < best[0]):
                best = (s, zb, True)
        # the body: an upright cylinder, leaning a little forward
        if hl < 1e-4:
            continue
        cx, cz = zb["x"] + fx * 0.1, zb["z"] + fz * 0.1
        ox, oz = x0 - cx, z0 - cz
        a = dx * dx + dz * dz
        b = ox * dx + oz * dz
        c = ox * ox + oz * oz - 0.27 * 0.27
        disc = b * b - a * c
        if disc < 0:
            continue
        for s in ((-b - math.sqrt(disc)) / a, (-b + math.sqrt(disc)) / a):
            yy = y0 + dy * s
            if 0 < s < max_d and zb["y"] + 0.05 < yy < zb["y"] + 1.48:
                if best is None or s < best[0]:
                    best = (s, zb, False)
                break
    return best


def hurt_zombie(zb, dmg, head, dx, dz):
    global kills
    zb["hp"] -= dmg * (3 if head else 1)
    zb["aware"] = t() + 15
    zb["flinch"] = 22 if head else 12
    sfx("flesh", vol=0.8)
    # a shove the way the bullet went
    L = max(0.01, math.sqrt(dx * dx + dz * dz))
    nx, nz = zb["x"] + dx / L * 0.08, zb["z"] + dz / L * 0.08
    if not zombie_blocked(nx, zb["y"], nz):
        zb["x"], zb["z"] = nx, nz
    if zb["hp"] <= 0:
        zombies.remove(zb)
        # it goes limp from whatever it was doing, knocked the way the bullet went
        a, at = zombie_anim(zb)
        L3 = max(0.01, math.sqrt(dx * dx + dz * dz))
        rag = ragdoll(zb["model"], zb["x"], zb["y"], zb["z"], ry=zb["yaw"], anim=a, t=at, mass=70, stiff=RAG_STIFF)
        j = 45 + dmg * (1.5 if head else 0.8)
        rag.push(dx / L3 * j, 8, dz / L3 * j, (zb["x"], zb["y"] + (1.65 if head else 1.25), zb["z"]))
        corpses.append({"x": zb["x"], "y": zb["y"], "z": zb["z"], "yaw": zb["yaw"], "model": zb["model"], "t": t(),
                        "kind": "body", "items": zb["items"], "rag": rag})
        if len(corpses) > MAX_CORPSES:
            corpses.pop(0)["rag"].remove()
        sfx("zdie", vol=0.9)
        kills += 1


def zombie_anim(zb):
    now = t()
    if now - zb["attack"] < 1.0:
        return "attack", now - zb["attack"]
    if zb["moving"] > 0.15:
        return "walk", zb["walk_t"]
    return "idle", now + zb["phase"]


def draw_zombies():
    now = t()
    for zb in zombies:
        if (zb["x"] - px) ** 2 + (zb["z"] - pz) ** 2 > 70 * 70:
            continue
        a, at = zombie_anim(zb)
        pose = {"torso": (zb["flinch"], 0, 0)} if zb["flinch"] > 0.5 else None
        model(zb["model"], zb["x"], zb["y"], zb["z"], ry=zb["yaw"], anim=a, t=at, pose=pose)
    for c in corpses:
        rag = c["rag"]
        if not rag.asleep:  # it follows the body (searching goes by where it ended up)
            c["x"], c["z"] = rag.x, rag.z
        x, y, z, yw, t0 = c["x"], c["y"], c["z"], c["yaw"], c["t"]
        if (x - px) ** 2 + (z - pz) ** 2 > 70 * 70:
            continue
        if now - t0 > 0.8:  # the blood spreads out underneath once it's down
            k = min(1.0, (now - t0 - 0.8) / 4)
            cube(x, y + 0.006, z, 0.3 + 0.9 * k, 0.01, 0.3 + 1.1 * k, 0x3a0808, 0, yw, 0)
        rag.draw()


def die():
    global dead_t, hp
    hp = 0
    dead_t = t()
    mouse_lock(False)
    sfx("zdie", vol=0.6)


def restart():
    """Back to the start, with the starting kit and fresh zombies."""
    global px, py, pz, yaw, pitch, hp, dead_t, zombies, corpses, pack, loaded, kills, vy, map_open
    global inv_open, looting, held
    s = map_thing("player_start")
    if s:
        px, pz, yaw = s.x, s.z, s.yaw
    f = map_floor(px, pz, 0.5)
    py, vy, pitch = (f if f is not None else 0.0), 0.0, -8.0
    hp, dead_t, kills, map_open = 100.0, 0.0, 0, False
    inv_open, looting, held = False, None, None
    for c in corpses:
        c["rag"].remove()
    zombies, corpses = [], []
    for c in containers:
        c["items"] = None
    pack, loaded = [], {}
    starting_kit()
    populate(True)


# ---------------------------------------------------------------- the paper map (M)
# A street map held up in both hands: where you are and which way you face, the streets, the buildings.
# The picture is textures/map_paper.png (2 pixels per metre over the whole play area) from build_map.py,
# and the street names are "label" things in the map. It shows nothing about zombies; they keep coming
# while you read it.
MAP_PPM = 2
MAP_X0, MAP_Z0, MAP_W, MAP_H = -225, -225, 336 * 2, 336 * 2   # the texture's corner (world) and size (pixels)
NORTH = 17.3               # the world is turned this far from true north (build_map.py ROT)
ZOOMS = (0.27, 0.5, 1.0, 2.0)  # screen pixels per map pixel; the first fits the whole area on the sheet
SHEET = (34, 12, 252, 214) # the paper on screen: x, y, w, h
MAP_VIEW = (40, 18, 240, 186)  # the map printed on it
map_open = False
map_zoom = 1
map_cx, map_cz = 0.0, 0.0  # the map pixel in the middle of the view (drag to move it)
map_drag = None            # (mouse x, mouse y, map_cx, map_cz) when the drag started
map_labels = []            # (text, x, z, vertical)


def load_map_labels():
    """Main roads first (a label thing's y is its rank), and each street's first label ahead of its repeats,
    so when they crowd together on the paper the big streets and every street keep a name."""
    firsts, repeats, seen = [], [], []
    for th in map_things("label"):
        a = th.yaw % 180
        lab = (th.name.replace("_", " "), th.x, th.z, 45 < a < 135)
        if lab[0] in seen:
            repeats.append((th.y, lab))
        else:
            seen.append(lab[0])
            firsts.append((th.y, lab))
    firsts.sort(key=lambda r: r[0])
    repeats.sort(key=lambda r: r[0])
    for r in firsts + repeats:
        map_labels.append(r[1])


def toggle_map():
    global map_open, map_drag
    map_open = not map_open
    map_drag = None
    sfx("paper", vol=0.7)
    if map_open:
        map_center()
        mouse_lock(False)  # a pointer, to drag the map around
    else:
        mouse_lock()


def map_center():
    global map_cx, map_cz
    map_cx, map_cz = (px - MAP_X0) * MAP_PPM, (pz - MAP_Z0) * MAP_PPM


def map_update():
    global map_zoom, map_cx, map_cz, map_drag
    w = mouse_wheel()
    if w > 0 or keyp("e"):
        map_zoom = min(len(ZOOMS) - 1, map_zoom + 1)
    if w < 0 or keyp("q"):
        map_zoom = max(0, map_zoom - 1)
    if keyp("c"):
        map_center()
    z = ZOOMS[map_zoom]
    mx, my = mouse_x(), mouse_y()
    if mouse_btnp(0):
        map_drag = (mx, my, map_cx, map_cz)
    if map_drag and mouse_btn(0):  # the paper moves with the pointer
        map_cx = map_drag[2] - (mx - map_drag[0]) / z
        map_cz = map_drag[3] - (my - map_drag[1]) / z
    else:
        map_drag = None
    # keep some of the map in view
    map_cx = max(0, min(MAP_W, map_cx))
    map_cz = max(0, min(MAP_H, map_cz))


def map_line(x0, y0, x1, y1, c):
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for i in range(n + 1):
        k = i / n
        rect(int(x0 + (x1 - x0) * k), int(y0 + (y1 - y0) * k), 1, 1, c)


def draw_map():
    rect(0, 0, 320, 240, 0x90000000)  # look down at the paper: the world behind goes dim
    sx, sy, sw, sh = SHEET
    vx, vy, vw, vh = MAP_VIEW
    # the sheet, with a soft shadow and a darker edge
    rect(sx + 3, sy + 4, sw, sh, 0x60000000)
    rect(sx, sy, sw, sh, 0xb8aa86)
    rect(sx + 1, sy + 1, sw - 2, sh - 2, 0xe2d8ba)
    # the part of the map being looked at; where it runs off the edge, plain paper shows
    z = ZOOMS[map_zoom]
    cw, ch = vw / z, vh / z                      # how many map pixels fit
    left = max(0, min(MAP_W - cw, map_cx - cw / 2)) if cw < MAP_W else (MAP_W - cw) / 2
    top = max(0, min(MAP_H - ch, map_cz - ch / 2)) if ch < MAP_H else (MAP_H - ch) / 2
    rect(vx, vy, vw, vh, 0xe2d8ba)
    sx0, sy0 = max(0, left), max(0, top)
    sx1, sy1 = min(MAP_W, left + cw), min(MAP_H, top + ch)
    image("map_paper", vx + int((sx0 - left) * z), vy + int((sy0 - top) * z),
          int((sx1 - sx0) * z), int((sy1 - sy0) * z), sx0, sy0, sx1 - sx0, sy1 - sy0)
    rect(vx - 1, vy - 1, vw + 2, 1, 0x8a7a5a)
    rect(vx - 1, vy + vh, vw + 2, 1, 0x8a7a5a)
    rect(vx - 1, vy, 1, vh, 0x8a7a5a)
    rect(vx + vw, vy, 1, vh, 0x8a7a5a)

    def to_screen(wx, wz):
        return vx + ((wx - MAP_X0) * MAP_PPM - left) * z, vy + ((wz - MAP_Z0) * MAP_PPM - top) * z

    # street names, with a paper-coloured halo so they read over the roads; one that would land on
    # another is left off (zoomed out, the crossing streets crowd together)
    used = []

    def free(x0, y0, x1, y1):
        for a in used:
            if x0 < a[2] and a[0] < x1 and y0 < a[3] and a[1] < y1:
                return False
        used.append((x0, y0, x1, y1))
        return True

    def place_label(name, x0, y0, vertical):
        """Somewhere along the street near (x0, y0) where the name fits and nothing else is: True if drawn."""
        if vertical:
            h = len(name) * 8
            for d in (0, 12, -12, 24, -24, 36, -36, 48, -48, 60, -60):
                x, y = x0, y0 + d
                if vx + 2 <= x - 3 and x + 4 <= vx + vw - 2 and vy + 2 <= y - h // 2 and y + h // 2 <= vy + vh - 2                         and free(x - 3, y - h // 2, x + 5, y + h // 2):
                    for i in range(len(name)):
                        ch_ = name[i]
                        if ch_ != " ":
                            yy = int(y - h // 2 + i * 8)
                            rect(int(x) - 3, yy - 1, 8, 9, 0xb0e8dfc4)
                            text(ch_, int(x) - 2, yy, 0x4a3820)
                    return True
        else:
            w = len(name) * 7
            for d in (0, 16, -16, 32, -32, 48, -48, 64, -64):
                x, y = x0 + d, y0
                if vx + 2 <= x - w // 2 and x + w // 2 <= vx + vw - 2 and vy + 2 <= y - 4 and y + 6 <= vy + vh - 2                         and free(x - w // 2 - 1, y - 4, x + w // 2 + 1, y + 6):
                    rect(int(x - w // 2) - 1, int(y) - 4, w + 2, 10, 0xb0e8dfc4)
                    text(name, int(x - w // 2), int(y) - 3, 0x4a3820)
                    return True
        return False

    for name, lx, lz, vertical in map_labels:
        x0, y0 = to_screen(lx, lz)
        if not place_label(name, x0, y0, vertical) and " " in name:
            place_label(name.split(" ")[0], x0, y0, vertical)  # crowded: just "KIPLING"
    # you: an arrow the way you face, blinking slightly
    x, y = to_screen(px, pz)
    if vx + 6 <= x < vx + vw - 6 and vy + 6 <= y < vy + vh - 6:
        r = math.radians(yaw)  # where you're looking
        fx, fy = math.sin(r), -math.cos(r)
        rx, ry = -fy, fx
        tip = (x + fx * 6, y + fy * 6)
        bl = (x - fx * 4 + rx * 4, y - fy * 4 + ry * 4)
        br = (x - fx * 4 - rx * 4, y - fy * 4 - ry * 4)
        col = 0xd02818 if int(t() * 3) % 3 else 0xff6040
        for k in range(9):  # fill: lines from the tip across to the back edge
            a = k / 8
            map_line(tip[0], tip[1], bl[0] + (br[0] - bl[0]) * a, bl[1] + (br[1] - bl[1]) * a, col)
        map_line(tip[0], tip[1], bl[0], bl[1], 0x401008)
        map_line(tip[0], tip[1], br[0], br[1], 0x401008)
        map_line(bl[0], bl[1], x - fx * 2, y - fy * 2, 0x401008)
        map_line(br[0], br[1], x - fx * 2, y - fy * 2, 0x401008)
    # compass, top right: true north is a little to the right of straight up
    ox, oy = vx + vw - 15, vy + 17
    rect(ox - 13, oy - 13, 27, 27, 0xc0e8dfc4)
    n = math.radians(NORTH)
    nx, ny = math.sin(n), -math.cos(n)
    map_line(ox - nx * 7, oy - ny * 7, ox + nx * 7, oy + ny * 7, 0x4a3820)
    map_line(ox + nx * 7, oy + ny * 7, ox + nx * 3 - ny * 3, oy + ny * 3 + nx * 3, 0x4a3820)
    map_line(ox + nx * 7, oy + ny * 7, ox + nx * 3 + ny * 3, oy + ny * 3 - nx * 3, 0x4a3820)
    text("N", int(ox - nx * 7 + 3), int(oy - ny * 7) - 4, 0x8a2010)
    # a scale bar in the corner of the map
    bar = int(50 * MAP_PPM * z)  # 50 metres
    bx, by = vx + 5, vy + vh - 7
    rect(bx - 2, by - 7, bar + 36, 12, 0xb0e8dfc4)
    rect(bx, by, bar, 2, 0x4a3820)
    rect(bx, by - 3, 1, 5, 0x4a3820)
    rect(bx + bar - 1, by - 3, 1, 5, 0x4a3820)
    text("50 M", bx + bar + 4, by - 5, 0x4a3820)
    # along the bottom: credit for the street data
    s = "(C) OPENSTREETMAP CONTRIBUTORS"
    text(s, sx + sw // 2 - len(s) * 7 // 2, sy + sh - 15, 0x6a5a40)
    # creases where it folds
    rect(sx + sw // 2, sy + 1, 1, sh - 2, 0x30000000)
    rect(sx + 1, sy + sh // 2 - 8, sw - 2, 1, 0x30000000)
    # your hands at the bottom corners, thumbs over the paper
    for hx, flip in ((sx - 10, 1), (sx + sw - 14, -1)):
        rect(hx, 214, 24, 26, 0x434b30)          # sleeve
        rect(hx + 2, 214, 20, 3, 0x56603e)
        rect(hx + 3, 200, 18, 16, 0xc8946c)      # hand
        rect(hx + 3, 200, 18, 2, 0xd8a47c)
        tx = hx + (14 if flip > 0 else 2)
        rect(tx, 192, 8, 10, 0xc8946c)           # thumb on the sheet
        rect(tx + 1, 192, 6, 2, 0xe0b090)
    # you, if you're off the part on show: an arrow at the edge pointing your way
    x, y = to_screen(px, pz)
    if not (vx + 6 <= x < vx + vw - 6 and vy + 6 <= y < vy + vh - 6):
        ex, ey = max(vx + 4, min(vx + vw - 5, x)), max(vy + 4, min(vy + vh - 5, y))
        rect(int(ex) - 2, int(ey) - 2, 5, 5, 0x401008)
        rect(int(ex) - 1, int(ey) - 1, 3, 3, 0xd02818)
    text("DRAG  WHEEL ZOOM  C YOU  M CLOSE", 160 - 16 * 7, 230, 0xc0b8a0)
    # pointer
    mx, my = mouse_x(), mouse_y()
    rect(mx, my, 1, 7, 0x302010)
    rect(mx, my, 5, 1, 0x302010)
    rect(mx + 1, my + 1, 1, 4, 0x302010)


# ---------------------------------------------------------------- compass and "where am I"
# A strip across the top that slides as you turn, with the heading under it and, under that, the street
# you're on (or the place you're in). Indoors it names the street the building is on. Off the streets and
# nowhere in particular, it says nothing.
places = {}                 # (cell x, cell z) -> [(name, x, z, reach)], 16 m cells
PLACE_CELL = 16.0
where, where_t = "", 0.0
COMPASS_X, COMPASS_W = 110, 100
COMPASS_SPAN = 90.0         # degrees across the strip
POINTS = {0: "N", 45: "NE", 90: "E", 135: "SE", 180: "S", 225: "SW", 270: "W", 315: "NW"}


def load_places():
    for kind in ("place", "road"):
        for th in map_things(kind):
            nm = th.name.replace("_", " ")
            reach = 3.0 if kind == "place" else th.y   # places: a 4 m grid of points over the area
            k = (int(th.x // PLACE_CELL), int(th.z // PLACE_CELL))
            if k not in places:
                places[k] = []
            places[k].append((nm, th.x, th.z, reach, kind == "place"))


def find_where():
    """The place you're in, else the street you're on; "" if neither."""
    indoors = raycast(px, py + 1.0, pz, 0, 1, 0, 6) is not None
    cx, cz = int(px // PLACE_CELL), int(pz // PLACE_CELL)
    best, bd, street, sd = "", 1e9, "", 1e9
    for i in range(cx - 2, cx + 3):
        for j in range(cz - 2, cz + 3):
            for nm, x, z, reach, is_place in places.get((i, j), ()):
                d = math.sqrt((x - px) ** 2 + (z - pz) ** 2)
                if is_place:
                    if d < reach and d < bd:
                        best, bd = nm, d
                elif d < (28 if indoors else reach) and d - reach < sd:
                    street, sd = nm, d - reach   # the one you're furthest inside, for corners
    return best or street


def bearing():
    return (yaw - NORTH) % 360  # clockwise from true north


def draw_compass():
    b = bearing()
    x0, w = COMPASS_X, COMPASS_W
    ppd = w / COMPASS_SPAN
    mid = x0 + w // 2
    rect(x0, 2, w, 10, 0x70000000)
    d = int((b - COMPASS_SPAN / 2) // 5) * 5
    while d <= b + COMPASS_SPAN / 2:
        x = int(mid + (d - b) * ppd)
        a = d % 360
        if x0 + 1 <= x < x0 + w - 1:
            big = a % 15 == 0
            rect(x, 12 - (3 if big else 1), 1, 3 if big else 1, 0xffffff if big else 0xa0a8b0)
        label = POINTS.get(a) or (str(a) if a % 30 == 0 else "")
        if label:
            lx = x - len(label) * 2 + 1
            if x0 + 1 <= lx and lx + len(label) * 4 <= x0 + w - 1:
                c = 0xff5a40 if a == 0 else (0xffffff if a in POINTS else 0xa0a8b0)
                text(label, lx, 3, c, True)
        d += 5
    # where you're facing: a notch, and the heading under it
    rect(mid, 2, 1, 10, 0xf0d040)
    hs = str(int(round(b)) % 360)
    rect(mid - len(hs) * 2 - 1, 13, len(hs) * 4 + 2, 7, 0x70000000)
    text(hs, mid - len(hs) * 2 + 1, 14, 0xf0d040, True)
    if where:
        lx = mid - len(where) * 2 + 1
        rect(lx - 2, 21, len(where) * 4 + 3, 7, 0x70000000)
        text(where, lx, 22, 0xe0dccc, True)


def turn_towards(a, b, step):
    """How far to turn from angle a towards b (degrees), at most `step`."""
    diff = (b - a + 180) % 360 - 180
    return max(-step, min(step, diff))


def blocked(x, y, z):
    return map_blocked(x, y, z, RADIUS, HEIGHT)


def _update():
    global px, py, pz, yaw, pitch, vy, fps_avg, body_yaw, speed, anim_t, moving_back, weapon, aiming
    global reload_end, aim_hold, kick_back, gun_pitch, populate_t, nearby, nearby_t, where, where_t
    d = dt()
    if d > 0:
        fps_avg += (1 / d - fps_avg) * 0.05

    if dead_t:  # dead: wait a moment, then any click starts again
        speed = 0.0
        update_zombies(d)
        if t() - dead_t > 2 and (mouse_btnp(0) or keyp("r") or keyp("space")):
            restart()
        return
    update_zombies(d)
    if t() >= populate_t:
        populate_t = t() + 1.0
        populate()

    if keyp("m") and not inv_open:
        toggle_map()
    if t() >= where_t:
        where_t = t() + 0.3
        where = find_where()
    if t() >= nearby_t and not inv_open and not map_open:
        nearby_t = t() + 0.15
        nearby = find_nearby()
    if keyp("e"):
        if inv_open and looting:
            toggle_inventory()
        elif nearby and not inv_open and not map_open:
            open_search(nearby)
    if keyp("tab") or keyp("i"):
        if map_open:
            toggle_map()
        toggle_inventory()
    if map_open:  # reading the map: you stand still, the zombies don't
        map_update()
        aiming, speed = False, 0.0
        return
    if inv_open:  # the game carries on, but you're busy with your bag
        inventory_update()
        aiming, speed = False, 0.0
        return

    was_locked = mouse_locked()  # the click that grabs the mouse shouldn't also fire
    if mouse_btnp(0) and not was_locked:
        mouse_lock()
    if mouse_locked():
        yaw = (yaw + mouse_dx() * SENS) % 360
        pitch = max(-60, min(40, pitch - mouse_dy() * SENS))
    # most of the recoil drifts back down after each shot
    r = kick_back * min(1, 8 * d)
    pitch -= r
    kick_back -= r

    for k, w in (("1", "pistol"), ("2", "rifle")):
        if keyp(k) and weapon != w:
            weapon, reload_end = w, 0.0
    g = GUNS[weapon]
    reloading = t() < reload_end
    if reload_end and not reloading:  # reload finished: swap in the fullest magazine from the bag
        swap_mag(weapon)
        reload_end = 0.0
    if keyp("r") and not reloading:
        if best_mag(weapon):
            reload_end = t() + g["reload"]
            sfx("reload")
        else:
            loose = 0
            for it in pack:
                if ITEMS[it["kind"]].get("ammo") == weapon:
                    loose += it["rounds"]
            say("LOAD A MAG IN YOUR BAG (TAB)" if loose else "NO " + ("PISTOL" if weapon == "pistol" else "RIFLE") + " MAGS")

    debug_fire = DEBUG_FIRE and 1 < t() < 1 + DEBUG_FIRE
    trigger = (was_locked and (mouse_btn(0) if g["auto"] else mouse_btnp(0))) or debug_fire
    can_fire = trigger and t() >= next_shot and t() >= reload_end
    was_aiming = aiming
    aiming = (was_locked and mouse_btn(1)) or t() < aim_hold or can_fire
    if aiming:
        # turn the body and bend at the hips so the barrel points right at what the crosshair is on
        ay, ap = aim_at(g)
        if not was_aiming:  # from the hip: snap round at once
            body_yaw = ay
        body_yaw += turn_towards(body_yaw, ay, 900 * d)
        gun_pitch = ap
    if can_fire:
        aim_hold = t() + 0.6
        fire(g)

    fx, fz = forward()
    rx, rz = -fz, fx
    mx = mz = 0.0
    if btn(2) or t() < DEBUG_WALK: mx += fx; mz += fz
    if btn(3): mx -= fx; mz -= fz
    if btn(1): mx += rx; mz += rz
    if btn(0): mx -= rx; mz -= rz
    L = math.sqrt(mx * mx + mz * mz)
    running = key("shift") and not aiming
    want = 0.0
    if L > 0:
        want = WALK * (0.6 if aiming else 1) if not running else RUN
        sp = want * d / L
        ox, oz = px, pz
        nx = px + mx * sp
        if not blocked(nx, py, pz):
            px = nx
        nz = pz + mz * sp
        if not blocked(px, py, nz):
            pz = nz
        want = min(want, math.sqrt((px - ox) ** 2 + (pz - oz) ** 2) / d) if d > 0 else 0
        moving_back = aiming and (mx * fx + mz * fz) < -0.1
        if not aiming:  # turn the body towards where we're walking
            target = math.degrees(math.atan2(mx, -mz))
            body_yaw += turn_towards(body_yaw, target, 540 * d)
    speed += (want - speed) * min(1, 10 * d)
    # legs: the walk loop (0.9 s) covers ~1.7 m, the run loop (0.6 s) ~3.6 m; backwards when backing up
    loop_len, loop_m = (0.6, 3.6) if speed > 4.5 else (0.9, 1.7)
    anim_t += speed / loop_m * loop_len * d * (-1 if moving_back else 1)

    # stick to the floor, fall if there isn't one under us
    f = map_floor(px, pz, py + 0.4)
    vy -= 20 * d
    py += vy * d
    if f is not None and py <= f:
        py, vy = f, 0.0


def place_camera():
    """Over-the-shoulder spot, pulled in towards the player's head if a wall is in the way."""
    global camx, camy, camz
    fx, fz = forward()
    rx, rz = -fz, fx
    cp = math.cos(math.radians(pitch))
    sp = math.sin(math.radians(pitch))
    side = CAM_SIDE * (1.3 if aiming else 1)
    hx, hy, hz = px + rx * side, py + CAM_UP, pz + rz * side
    back = CAM_BACK * (0.7 if aiming else 1)
    wx = hx - fx * cp * back
    wy = hy - sp * back
    wz = hz - fz * cp * back
    k = 1.0
    steps = 12
    for i in range(1, steps + 1):
        t = i / steps
        if map_blocked(hx + (wx - hx) * t, hy + (wy - hy) * t - 0.1, hz + (wz - hz) * t, 0.15, 0.2):
            k = (i - 1) / steps
            break
    camx, camy, camz = hx + (wx - hx) * k, hy + (wy - hy) * k, hz + (wz - hz) * k
    return fx * cp, sp, fz * cp


def draw_ground():
    for i in range(GNX):
        cx = GX0 + (i + 0.5) * CHUNK
        if abs(cx - px) > VIEW + CHUNK / 2:
            continue
        for j in range(GNZ):
            cz = GZ0 + (j + 0.5) * CHUNK
            if abs(cz - pz) > VIEW + CHUNK / 2:
                continue
            plane(cx, 0, cz, CHUNK, CHUNK, 0xffffff, "ground_" + str(i) + "_" + str(j), CHUNK)


def draw_player():
    if speed < 0.3:
        legs, t_legs = "idle", t()
    else:
        legs, t_legs = ("run" if speed > 4.5 else "walk"), anim_t
    upper = ("aim_" if aiming else "carry_") + weapon
    pose = None
    if aiming:  # bend at the hips to point the gun where the camera looks
        pose = {"torso": (gun_pitch, 0, 0), "head": (-gun_pitch * 0.25, 0, 0)}
    model("survivor", px, py, pz, ry=body_yaw, anim=legs, t=t_legs, layer=upper, pose=pose,
          attach={"hand_r": weapon})


def _draw():
    map_draw()
    dx, dy, dz = place_camera()
    cam(camx, camy, camz, camx + dx, camy + dy, camz + dz, 65)
    draw_ground()
    if not dead_t or t() - dead_t < 0.4:
        draw_player()
    draw_zombies()
    draw_shots()

    # hurt: the screen flashes red, and stays a little red while you're low
    k = max(0.0, 1 - (t() - hurt_t) / 0.5) * 0.45 + max(0.0, (40 - hp) / 40) * 0.18
    if k > 0.01:
        rect(0, 0, 320, 240, (int(k * 255) << 24) | 0x900000)
    if dead_t:
        k = min(1.0, (t() - dead_t) / 1.5)
        rect(0, 0, 320, 240, (int(k * 200) << 24) | 0x0a0000)
        if k >= 1:
            text_mid("YOU DIED", 100, 0xe04040)
            text_mid(str(kills) + " KILLED", 116, 0xb0a8a0)
            if t() - dead_t > 2:
                text_mid("click to try again", 140, 0xffffff)
        return

    if inv_open:
        draw_inventory()
        return
    if map_open:
        draw_map()
        return
    text("FPS " + str(int(fps_avg)), 4, 4, 0xffffff)
    text(str(int(px)) + ", " + str(int(pz)), 4, 17, 0xb0b8c0)
    g = GUNS[weapon]
    m = loaded.get(weapon)
    in_gun = m["rounds"] if m else 0
    spare, mags = ammo_in_bag(weapon)
    ammo = weapon.upper() + "  " + (str(in_gun) if m else "--") + " | " + str(mags) + " MAG" + ("" if mags == 1 else "S")
    text(ammo, 4, 228, 0xd0c8a0 if in_gun else 0xe06050)
    # health
    rect(4, 219, 62, 6, 0x80000000)
    w = int(60 * max(0, hp) / 100)
    rect(5, 220, w, 4, 0x60b050 if hp > 50 else (0xd0b040 if hp > 25 else 0xd04030))
    text("KILLS " + str(kills), 260, 228, 0xb0a8a0)
    draw_compass()
    if t() < reload_end:
        text_mid("RELOADING", 150, 0xd0c8a0)
    elif in_gun == 0 and best_mag(weapon):
        text_mid("R TO RELOAD", 150, 0xe06050)
    if t() < note_t:
        text_mid(note, 164, 0xe06050)
    if nearby and not dead_t:
        s = "E  SEARCH " + CONTAINER_NAME[nearby["kind"]]
        rect(160 - len(s) * 7 // 2 - 3, 181, len(s) * 7 + 6, 13, 0x90000000)
        text_mid(s, 182, 0xe0dccc)
    if not mouse_locked():
        text_mid("click to look around", 116, 0xffffff)
    else:
        # crosshair: four ticks that spread with the gun's inaccuracy
        gap = 3 + int((g["spread"][0 if mouse_btn(1) else 1] + (1.5 if speed > 0.5 else 0)) * 2)
        for ox, oy, w, h in ((-gap - 4, 0, 4, 1), (gap + 1, 0, 4, 1), (0, -gap - 4, 1, 4), (0, gap + 1, 1, 4)):
            rect(160 + ox, 120 + oy, w, h, 0xffffff)
