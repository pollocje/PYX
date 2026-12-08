# OUTBREAK - a zombie survival game set around Bloor St W & Kipling Ave, Etobicoke.
# Map data (c) OpenStreetMap contributors, ODbL. The map is built by tools/outbreak/build_map.py.
#
# Click to grab the mouse, WASD to move, Shift to run, left mouse to swing / shoot, right mouse to aim (or square
# up with a melee weapon), R to reload, 1/2 two-handed/one-handed weapon, Tab for the inventory, C for the
# character screen, M for the map.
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
weapon = None              # the kind of what's in your hands (equip[hand]), or None; set each frame
aiming = False             # a gun raised (right mouse, or just fired)
squared = False            # facing where the camera looks: aiming, or a melee weapon readied / swinging

# ---- guns ----
# rate: seconds between shots; spread: degrees of random miss (aimed, from the hip); kick: recoil in degrees.
# muzzle: where the barrel ends, in the character's space (x right, y up, z forward is -), when aiming level.
# Each gun takes one calibre ("cal"). Guns with "magkind" take a detachable magazine of that kind; guns with
# "internal" have their magazine built in (a revolver's cylinder, a shotgun's barrels, a bolt-action's box),
# an item that never leaves the gun and is loaded a round at a time ("load" seconds each) from loose rounds.
# hold: which arm poses (aim_<hold>, carry_<hold>); dmg: per bullet or pellet, heads x3; hear: metres the
# shot carries; pellets: shot pellets per shell, spread over "pellet_spread" degrees.
GUNS = {
    "pistol": {"cal": "9mm", "magkind": "mag_pistol", "hold": "pistol", "auto": False, "rate": 0.16, "reload": 1.3,
               "spread": (0.5, 3.0), "kick": 1.6, "muzzle": (0.06, 1.47, -0.68), "sound": "shot_pistol",
               "dmg": 34, "hear": 32},
    "revolver": {"cal": ".357", "internal": "cyl_revolver", "hold": "pistol", "auto": False, "rate": 0.42, "load": 0.5,
                 "spread": (0.4, 3.2), "kick": 3.4, "muzzle": (0.06, 1.47, -0.7), "sound": "shot_revolver",
                 "dmg": 62, "hear": 38},
    "rifle": {"cal": "5.56", "magkind": "mag_rifle", "hold": "rifle", "auto": True, "rate": 0.1, "reload": 2.1,
              "spread": (0.35, 3.5), "kick": 0.7, "muzzle": (0.14, 1.38, -0.97), "sound": "shot_rifle",
              "dmg": 30, "hear": 46},
    "carbine": {"cal": ".30c", "magkind": "mag_carbine", "hold": "rifle", "auto": False, "rate": 0.13, "reload": 1.8,
                "spread": (0.35, 3.2), "kick": 1.1, "muzzle": (0.14, 1.38, -0.86), "sound": "shot_carbine",
                "dmg": 42, "hear": 40},
    "shotgun": {"cal": "12ga", "internal": "barrels_shotgun", "hold": "rifle", "auto": False, "rate": 0.28, "load": 0.9,
                "spread": (0.6, 3.0), "kick": 5.0, "muzzle": (0.14, 1.38, -1.0), "sound": "shot_shotgun",
                "dmg": 16, "pellets": 9, "pellet_spread": 3.0, "hear": 52},
    "hunting": {"cal": ".308", "internal": "box_hunting", "hold": "rifle", "auto": False, "rate": 1.15, "load": 0.6,
                "spread": (0.08, 3.5), "kick": 4.2, "muzzle": (0.14, 1.38, -1.06), "sound": "shot_hunting",
                "dmg": 120, "hear": 60, "bolt": True},
}
AMMO_FOR = {"9mm": "ammo_pistol", "5.56": "ammo_rifle", ".357": "ammo_357", "12ga": "ammo_12ga", ".30c": "ammo_30c",
            ".308": "ammo_308"}  # calibre -> the loose rounds' item
RANGE = 120

# ---- melee (two-handed for now: one swing animation, "swing_melee", for all of them) ----
# dmg: per hit (a crit counts as a head hit, x3); reach: metres from you; arc: degrees across the swing;
# time: seconds per swing (the blow lands SWING_HIT of the way in); push: knock-back speed (m/s);
# stagger: seconds the zombie reels; targets: how many one swing can catch; crit: chance of a crit.
MELEE = {
    "bat": {"dmg": 45, "reach": 2.0, "arc": 80, "time": 0.8, "push": 3.2, "stagger": 1.0, "targets": 2,
            "crit": 0.15, "sound": "hit_blunt", "door": 9},
    "crowbar": {"dmg": 35, "reach": 1.75, "arc": 64, "time": 0.6, "push": 1.8, "stagger": 0.6, "targets": 1,
                "crit": 0.2, "sound": "hit_metal", "door": 14},
    "axe": {"dmg": 80, "reach": 1.9, "arc": 60, "time": 1.0, "push": 1.4, "stagger": 0.7, "targets": 1,
            "crit": 0.2, "sound": "hit_chop", "door": 34},
}
SWING_LEN = 0.85            # the swing animation's length (build_models.py)
SWING_HIT = 0.4             # the blow lands this far into it (the weapon passes straight out in front)
swing_t = -10.0             # when the current swing started
swing_kind = None
swing_hit = True            # the current swing's blow has been dealt

# ---- inventory: a backpack grid, like an extraction shooter ----
# Items take up w x h cells and only go where they fit. Equipped things (the guns, and the magazine in each
# gun) are not in the grid.
# icon: its tile in textures/items.png (tools/outbreak/make_items.py); heal: what using it does for you.
ITEMS = {
    "mag_pistol": {"name": "9MM PISTOL MAG", "w": 1, "h": 1, "cap": 15, "gun": "pistol", "cal": "9mm"},
    "mag_pistol_ext": {"name": "EXTENDED 9MM MAG", "w": 1, "h": 2, "cap": 30, "gun": "pistol", "cal": "9mm",
                       "desc": ("Twice the rounds.", "Sticks out a mile.")},
    "mag_rifle": {"name": "5.56 RIFLE MAG", "w": 1, "h": 2, "cap": 30, "gun": "rifle", "cal": "5.56"},
    "mag_carbine": {"name": "M1 CARBINE MAG", "w": 1, "h": 2, "cap": 15, "gun": "carbine", "cal": ".30c"},
    # built into their guns: never in a bag
    "cyl_revolver": {"name": "CYLINDER", "w": 1, "h": 1, "cap": 6, "gun": "revolver", "cal": ".357", "internal": True},
    "barrels_shotgun": {"name": "BARRELS", "w": 1, "h": 1, "cap": 2, "gun": "shotgun", "cal": "12ga", "internal": True},
    "box_hunting": {"name": "MAGAZINE", "w": 1, "h": 1, "cap": 5, "gun": "hunting", "cal": ".308", "internal": True},
    # consumables: "food" fills hunger, "drink" thirst, "heal" health; desc is shown by INSPECT
    "beans": {"name": "CANNED BEANS", "w": 1, "h": 1, "icon": 2, "food": 35, "verb": "ATE",
              "desc": ("A tin of baked beans.", "Still good. Probably.")},
    "chips": {"name": "CHIPS", "w": 1, "h": 1, "icon": 3, "food": 18, "verb": "ATE",
              "desc": ("Salt and vinegar.", "Mostly air.")},
    "water": {"name": "WATER BOTTLE", "w": 1, "h": 2, "icon": 4, "drink": 45, "verb": "DRANK", "empties": "bottle_empty",
              "desc": ("Half a litre of", "bottled water.")},
    "bottle_empty": {"name": "EMPTY BOTTLE", "w": 1, "h": 2, "icon": 18, "fills": "water",
                     "desc": ("Nothing left in it.", "Fill it at a sink.")},
    "bandage": {"name": "BANDAGE", "w": 1, "h": 1, "icon": 5, "heal": 30, "verb": "USED",
                "desc": ("A clean roll of gauze.", "Stops the bleeding.")},
    "pills": {"name": "PAINKILLERS", "w": 1, "h": 1, "icon": 6, "heal": 12, "verb": "TOOK",
              "desc": ("Takes the edge off.", "Don't make a habit of it.")},
    # clothes: "wear" is the body slot; "parts" the survivor's groups its models (<kind>_<group>, from
    # build_models.py) attach to
    "tshirt": {"name": "RED T-SHIRT", "w": 2, "h": 2, "icon": 7, "wear": "top", "parts": ("torso", "arm_r", "arm_l"),
               "desc": ("Cotton, faded.", "Says nothing on it.")},
    "tshirt_white": {"name": "WHITE T-SHIRT", "w": 2, "h": 2, "icon": 17, "wear": "top",
                     "parts": ("torso", "arm_r", "arm_l"), "desc": ("A plain white tee.", "Won't stay white.")},
    "hoodie": {"name": "HOODIE", "w": 2, "h": 2, "icon": 8, "wear": "top",
               "parts": ("torso", "arm_r", "arm_l", "forearm_r", "forearm_l"),
               "desc": ("Warm, a bit baggy.", "The hood's up to you.")},
    "jeans": {"name": "JEANS", "w": 2, "h": 2, "icon": 9, "wear": "legs", "pocket": (2, 3),
              "parts": ("hips", "thigh_r", "thigh_l", "shin_r", "shin_l"),
              "desc": ("Heavy denim, and", "pockets (2x3).")},
    # backpacks: "storage" is the grid they carry; what's in a pack stays in it when you take it off
    "daypack": {"name": "DAYPACK", "w": 3, "h": 3, "icon": 19, "wear": "back", "parts": ("torso",), "storage": (5, 4),
                "desc": ("A school bag, really.", "Holds 5x4.")},
    "pack30": {"name": "30L BACKPACK", "w": 3, "h": 4, "icon": 20, "wear": "back", "parts": ("torso",),
               "storage": (7, 6), "desc": ("A proper hiking pack.", "Holds 7x6.")},
    "pack60": {"name": "60L MOUNTAINEERING PACK", "w": 4, "h": 4, "icon": 21, "wear": "back", "parts": ("torso",),
               "storage": (8, 10), "desc": ("Huge, with a bedroll.", "Holds 8x10.")},
    # loose rounds: a stack of up to 30 in one cell; "rounds" is how many. Drop them on a magazine to load it.
    "ammo_pistol": {"name": "9MM ROUNDS", "w": 1, "h": 1, "icon": 10, "stack": 50, "ammo": "9mm",
                    "desc": ("9x19mm Parabellum.", "For the pistol.")},
    "ammo_rifle": {"name": "5.56 ROUNDS", "w": 1, "h": 1, "icon": 11, "stack": 30, "ammo": "5.56",
                   "desc": ("5.56x45mm NATO.", "For the AR-15.")},
    "ammo_357": {"name": ".357 MAGNUM ROUNDS", "w": 1, "h": 1, "icon": 26, "stack": 50, "ammo": ".357",
                 "desc": (".357 Magnum.", "For the revolver.")},
    "ammo_12ga": {"name": "12 GAUGE SHELLS", "w": 1, "h": 1, "icon": 27, "stack": 25, "ammo": "12ga",
                  "desc": ("12 gauge buckshot.", "For the shotgun.")},
    "ammo_30c": {"name": ".30 CARBINE ROUNDS", "w": 1, "h": 1, "icon": 28, "stack": 50, "ammo": ".30c",
                 "desc": (".30 Carbine.", "For the M1 carbine.")},
    "ammo_308": {"name": ".308 WIN ROUNDS", "w": 1, "h": 1, "icon": 29, "stack": 20, "ammo": ".308",
                 "desc": (".308 Winchester.", "For the hunting rifle.")},
    # weapons: they lie flat (handle left); "slot" is where they're equipped. A gun item carries its "mag".
    "bat": {"name": "BASEBALL BAT", "w": 4, "h": 1, "icon": 12, "slot": "primary"},
    "axe": {"name": "FIRE AXE", "w": 4, "h": 2, "icon": 13, "slot": "primary"},
    "crowbar": {"name": "CROWBAR", "w": 3, "h": 1, "icon": 14, "slot": "primary"},
    "pistol": {"name": "9MM PISTOL", "w": 2, "h": 1, "icon": 15, "slot": "secondary",
               "desc": ("Takes 9mm mags.", "15 rounds, or 30.")},
    "rifle": {"name": "AR-15", "w": 4, "h": 2, "icon": 16, "slot": "primary",
              "desc": ("Fully automatic.", "5.56, 30-round mags.")},
    "revolver": {"name": ".357 REVOLVER", "w": 2, "h": 1, "icon": 22, "slot": "secondary",
                 "desc": ("Six shots of .357.", "Loads a round at a time.")},
    "shotgun": {"name": "DOUBLE BARREL", "w": 4, "h": 1, "icon": 23, "slot": "primary",
                "desc": ("Two shells of 12 gauge.", "Loud. Very loud.")},
    "carbine": {"name": "M1 CARBINE", "w": 4, "h": 1, "icon": 24, "slot": "primary",
                "desc": ("Light, semi-automatic.", ".30 Carbine, 15-round mags.")},
    "hunting": {"name": "HUNTING RIFLE", "w": 4, "h": 1, "icon": 25, "slot": "primary",
                "desc": ("Bolt action, scoped.", "Five rounds of .308.")},
}
SLOT_KEY = {"primary": "1", "secondary": "2"}
WEAR_SLOTS = ("top", "legs", "back")   # what you can wear, shown on the character screen (C)
panel_scroll = 0                        # pixels the panel of your own grids (pockets, backpack) is scrolled
CLIP = [0, 240]                         # 2D drawing of grids is cut to these screen rows (scrolling panels)
CELL = 20                               # pixels per grid cell on screen
equip = {}                              # "primary" (two-handed) / "secondary" (one-handed) -> a weapon item
hand = "primary"                        # which of them is in your hands
worn = {}                               # "top" / "legs" -> the clothing item worn there
char_mode = False                       # the inventory is showing as the character screen (C)
char_spin = 0.0                         # degrees the character preview is turned by dragging it
spin_from = None                        # mouse x where that drag was last
SKILLS = ("MELEE", "RANGED", "FIRST AID", "SNEAKING", "RUNNING", "FITNESS", "CRAFTING")
skill_lv = {}                           # skill -> level 0..10 (nothing raises them yet)
skill_scroll = 0                        # first skill row showing in the list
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
DEBUG_NEEDS = None  # (hunger, thirst) to start with (testing)
DEBUG_CHAR = False  # start on the character screen (testing)
DEBUG_KIT = None    # "axe": start with this weapon (else a random melee one) (testing)
DEBUG_ZOMBIES = 0   # put three zombies this many metres in front at the start, already after you (testing)


def _init():
    global px, py, pz, yaw, GX0, GZ0, GNX, GNZ, hunger, thirst, title, save_t
    psx(warp=0, wobble=0)  # no PSX texture warping or vertex wobble: steadier to look around in
    s = map_thing("player_start")
    if s:
        px, pz, yaw = s.x, s.z, s.yaw
    if DEBUG_SPAWN:
        px, pz, yaw = DEBUG_SPAWN
    f = map_floor(px, pz, 0.5)  # the ground floor, not the roof
    py = f if f is not None else 0.0
    starting_kit()
    if DEBUG_NEEDS:
        hunger, thirst = DEBUG_NEEDS
    if DEBUG_INV:
        toggle_inventory()
    if DEBUG_CHAR:
        toggle_character()
    g = map_thing("ground")
    if g:
        GX0, GZ0, GNX, GNZ = g.x, g.z, int(g.yaw), int(g.pitch)
    load_nav()
    load_map_labels()
    load_containers()
    load_doors()
    load_places()
    seed_horde()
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
    title = save_exists() and not testing()
    save_t = t() + SAVE_EVERY
    if DEBUG_ZOMBIES:  # a few right in front, to test with
        fx, fz = forward()
        for d, k in nav_near(px + fx * DEBUG_ZOMBIES, pz + fz * DEBUG_ZOMBIES, 6)[:3]:
            spawn_zombie(k)
            zombies[-1]["aware"] = t() + 60


def starting_kit():
    """No guns: one of the melee weapons in your hands, and a bandage."""
    global hand
    kinds = ("bat", "axe", "crowbar")
    equip["primary"] = new_item(DEBUG_KIT or kinds[int(rnd() * 3) % 3])
    hand = "primary"
    # no backpack: just what fits in your pockets
    worn["top"] = new_item("hoodie")
    worn["legs"] = new_item("jeans")
    stow(new_item("tshirt_white"))  # to try the clothes out with
    stow(new_item("bandage"))


def forward():
    r = math.radians(yaw)
    return math.sin(r), -math.cos(r)


# ---------------------------------------------------------------- inventory
# Grids hold items. Yours come from what you wear (the jeans' pockets, the backpack); while you search
# something, its grid shows beside them. A grid is {"name", "label", "items", "w", "h", "x", "y", "clip",
# "owner"}: x, y where it's drawn, clip the screen rows it can be seen in, owner the worn item it belongs to.
def new_item(kind, rounds=None):
    d = ITEMS[kind]
    full = d.get("cap", d.get("stack", 0))
    it = {"kind": kind, "x": 0, "y": 0, "rot": False, "rounds": full if rounds is None else rounds}
    if kind in GUNS:
        inner = GUNS[kind].get("internal")
        it["mag"] = new_item(inner, 0) if inner else None
    if "pocket" in d or "storage" in d:
        it["items"] = []
    return it


def storage_of(it):
    """(w, h) of the grid this item carries (pockets, a pack), or None."""
    d = ITEMS[it["kind"]]
    return d.get("storage") or d.get("pocket")


def item_size(it):
    d = ITEMS[it["kind"]]
    return (d["h"], d["w"]) if it["rot"] else (d["w"], d["h"])


def panel_rect():
    """Where your own grids are shown on this screen: x, y, w, h (they scroll inside it)."""
    if char_mode:
        return CHAR_PANEL
    return (4, 22, 164, 186) if looting else (140, 22, 164, 186)


def player_grids():
    """Your grids, stacked in the panel: pockets, then the backpack."""
    out = []
    x, y0, w_, h_ = panel_rect()
    y = y0 - panel_scroll + 14
    for slot, name in (("legs", "POCKETS"), ("back", "BACKPACK")):
        it = worn.get(slot)
        if it and storage_of(it):
            w, h = storage_of(it)
            out.append({"name": name, "label": name if slot == "legs" else ITEMS[it["kind"]]["name"],
                        "items": it["items"], "w": w, "h": h, "x": x, "y": y, "clip": (y0, y0 + h_), "owner": it})
            y += h * CELL + 22
    return out


def panel_height():
    """How tall the panel's contents are, for scrolling."""
    n = 0
    for g in player_grids():
        n += g["h"] * CELL + 22
    return n


def loot_grid():
    w, h = CONTAINER_SIZE[looting["kind"]]
    return {"name": CONTAINER_NAME[looting["kind"]], "label": CONTAINER_NAME[looting["kind"]],
            "items": looting["items"], "w": w, "h": h, "x": 176, "y": 36, "clip": (0, 240), "owner": None}


def grids():
    return player_grids() + [loot_grid()] if looting else player_grids()


def carried():
    """Everything in your pockets and backpack."""
    out = []
    for g in player_grids():
        out.extend(g["items"])
    return out


def grid_of(it):
    for g in player_grids():
        if it in g["items"]:
            return g
    return None


def stow(it):
    """Into your backpack, else your pockets (never into its own grid). False if there's no room."""
    gs = player_grids()
    for i in range(len(gs) - 1, -1, -1):
        g = gs[i]
        if g["owner"] is not it and put_in(it, g):
            return True
    return False


def fits(x, y, size, ignore, g):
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


def find_spot(size, g):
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
    """The fullest magazine in the bag for this gun (an item), if it beats what's loaded."""
    have = gun["mag"]["rounds"] if gun["mag"] else -1
    best = None
    for it in carried():
        if ITEMS[it["kind"]].get("gun") == gun["kind"] and it["rounds"] > have and (not best or it["rounds"] > best["rounds"]):
            best = it
    return best


def swap_mag(gun):
    """Load the best magazine from the bag; the old one goes into the space it leaves (same size)."""
    new = best_mag(gun)
    if not new:
        return
    old = gun["mag"]
    g = grid_of(new)
    g["items"].remove(new)
    gun["mag"] = new
    if old:
        old["x"], old["y"], old["rot"] = new["x"], new["y"], new["rot"]
        g["items"].append(old)
    new["rot"] = False


def ammo_in_bag(gun):
    """(rounds in magazines for this gun, how many magazines, loose rounds of its calibre) you carry."""
    n = m = loose = 0
    cal = GUNS[gun]["cal"]
    for it in carried():
        d = ITEMS[it["kind"]]
        if d.get("gun") == gun:
            n += it["rounds"]
            m += 1
        elif d.get("ammo") == cal:
            loose += it["rounds"]
    return n, m, loose


def load_round(gun):
    """One loose round from the bag into a gun with a built-in magazine. False if there's no room or none."""
    m = gun["mag"]
    if m["rounds"] >= ITEMS[m["kind"]]["cap"]:
        return False
    cal = GUNS[gun["kind"]]["cal"]
    for it in carried():
        if ITEMS[it["kind"]].get("ammo") == cal and it["rounds"] > 0:
            it["rounds"] -= 1
            m["rounds"] += 1
            if it["rounds"] == 0:  # the last of the stack
                grid_of(it)["items"].remove(it)
            return True
    return False


def toggle_inventory():
    global inv_open, held, reload_end, looting, menu, inspecting, char_mode, panel_scroll
    panel_scroll = 0
    if held:  # whatever's being dragged goes back before the layout changes
        put_back(held)
        held = None
    inv_open = not inv_open
    menu = inspecting = None
    if not inv_open:
        char_mode = False
    reload_end = 0.0
    if inv_open:
        mouse_lock(False)
    else:
        if held:
            put_back(held)
            held = None
        looting = None
        mouse_lock()


def equip_item(it, g, ox, oy):
    """Into its slot and your hands. It has already left grid g (or None), where it sat at ox, oy: what was in
    the slot goes into that space if it fits, else anywhere in g or the bag. False (nothing changes) if no room."""
    global hand, reload_end, swing_t
    slot = ITEMS[it["kind"]]["slot"]
    if not make_room(equip.get(slot), g, ox, oy):
        return False
    equip[slot] = it
    it["rot"] = False
    hand, reload_end, swing_t = slot, 0.0, -10.0
    sfx("reload", vol=0.35)
    return True


def wear_item(it, g, ox, oy):
    """Put it on (it has already left grid g, at ox, oy); what was worn there goes back in its place."""
    slot = ITEMS[it["kind"]]["wear"]
    old = worn.get(slot)
    worn[slot] = None  # (so what comes off can't go into its own pockets)
    if not make_room(old, g, ox, oy):
        worn[slot] = old
        return False
    worn[slot] = it
    it["rot"] = False
    sfx("paper", vol=0.5)
    return True


def take_off(slot):
    it = worn.get(slot)
    if not it:
        return
    worn[slot] = None
    if stow(it):
        sfx("paper", vol=0.5)
    else:
        worn[slot] = it
        say("NO ROOM FOR IT")


def make_room(old, g, ox, oy):
    """Somewhere for old (being swapped out) to go: the space at ox, oy in g, else anywhere in g or the bag."""
    if old:
        ok = False
        if g is not None and g["owner"] is not old:
            for rot in (False, True):
                old["rot"] = rot
                if fits(ox, oy, item_size(old), None, g):
                    old["x"], old["y"] = ox, oy
                    g["items"].append(old)
                    ok = True
                    break
            if not ok:
                ok = put_in(old, g)
        if not ok:
            ok = stow(old)
        if not ok:
            say("NO ROOM FOR THE " + ITEMS[old["kind"]]["name"])
            return False
    return True


def use_item(it, g):
    """Right click outside a search: use what can be used (weapons get equipped)."""
    global hp
    d = ITEMS[it["kind"]]
    if "slot" in d:
        g["items"].remove(it)
        if not equip_item(it, g, it["x"], it["y"]):
            g["items"].append(it)
        return
    if "wear" in d:
        g["items"].remove(it)
        if not wear_item(it, g, it["x"], it["y"]):
            g["items"].append(it)
        return
    if "gun" in d:
        empty_mag(it)
        return
    if "ammo" in d:
        say("DROP THEM ON A MAG TO LOAD IT")
        return
    if not consumable(it):
        say("CAN'T USE THAT YET")
        return
    consume(it, g)


def consumable(it):
    d = ITEMS[it["kind"]]
    return "food" in d or "drink" in d or "heal" in d


def use_verb(it):
    d = ITEMS[it["kind"]]
    return "EAT" if "food" in d else ("DRINK" if "drink" in d else "HEAL")


def consume(it, g):
    """Eat, drink or use it up (from grid g)."""
    global hp, hunger, thirst
    d = ITEMS[it["kind"]]
    if "food" in d:
        if hunger >= 98:
            say("NOT HUNGRY")
            return
        hunger = min(100.0, hunger + d["food"])
    elif "drink" in d:
        if thirst >= 98:
            say("NOT THIRSTY")
            return
        thirst = min(100.0, thirst + d["drink"])
        if d.get("empties"):  # the bottle stays, empty
            it["kind"] = d["empties"]
            sfx(d.get("sound", "paper"), vol=0.6)
            say(d["verb"] + " " + d["name"])
            return
    else:
        if hp >= 100:
            say("NOT HURT")
            return
        hp = min(100.0, hp + d["heal"])
    g["items"].remove(it)
    sfx(d.get("sound", "paper"), vol=0.6)
    say(d["verb"] + " " + d["name"])


# ---- the right-click menu, and the inspect card ----
menu = None                 # {"item", "grid", "x", "y", "opts": [(label, action)]} while it's open
inspecting = None           # the item whose card is showing


def has_menu(it):
    return consumable(it) or "wear" in ITEMS[it["kind"]]


def open_menu(it, g, mx, my, worn_slot=None):
    """g: the grid it's in, or None for something worn (worn_slot)."""
    global menu
    if worn_slot:
        opts = [("INSPECT", "inspect"), ("TAKE OFF", "off")]
    else:
        opts = [("INSPECT", "inspect"), ("WEAR" if "wear" in ITEMS[it["kind"]] else use_verb(it), "use")]
    if looting and g is not None:  # still quick to move across while searching
        opts.append(("STORE" if g["owner"] is not None else "TAKE", "move"))
    w = 0
    for label, _ in opts:
        w = max(w, len(label) * 7 + 10)
    x, y = min(mx, 320 - w - 1), min(my, 240 - len(opts) * 12 - 3)
    menu = {"item": it, "grid": g, "slot": worn_slot, "x": x, "y": y, "w": w, "opts": opts}
    sfx("paper", vol=0.25)


def menu_row(mx, my):
    if menu and menu["x"] <= mx < menu["x"] + menu["w"]:
        i = int((my - menu["y"] - 2) // 12)  # the mouse position can be fractional
        if 0 <= i < len(menu["opts"]) and my >= menu["y"] + 2:
            return i
    return -1


def menu_update(mx, my):
    """While the menu or the card is up, it takes the clicks."""
    global menu, inspecting
    if inspecting:
        if mouse_btnp(0) or mouse_btnp(1):
            inspecting = None
        return
    if not (mouse_btnp(0) or mouse_btnp(1)):
        return
    i = menu_row(mx, my) if mouse_btnp(0) else -1
    m, menu = menu, None
    if i < 0:
        return
    it, g, action = m["item"], m["grid"], m["opts"][i][1]
    if (it not in g["items"]) if g is not None else worn.get(m["slot"]) is not it:
        return
    if action == "inspect":
        inspecting = it
    elif action == "off":
        take_off(m["slot"])
    elif action == "use" and "wear" in ITEMS[it["kind"]]:
        g["items"].remove(it)
        if not wear_item(it, g, it["x"], it["y"]):
            g["items"].append(it)
    elif action == "use":
        consume(it, g)
    elif action == "move":
        move_across(it, g)


def move_across(it, g):
    """While searching: yours into the thing being searched, or the other way."""
    g["items"].remove(it)
    ok = put_in(it, loot_grid()) if g["owner"] is not None else stow(it)
    if not ok:
        g["items"].append(it)
        say("NO ROOM")


def draw_menu(mx, my):
    if menu:
        x, y, w = menu["x"], menu["y"], menu["w"]
        box(x, y, w, len(menu["opts"]) * 12 + 4, 0xf01a1c22, 0xd0c8a0)
        hi = menu_row(mx, my)
        for i in range(len(menu["opts"])):  # (pocketpy: no nested unpacking in a for)
            label = menu["opts"][i][0]
            if i == hi:
                rect(x + 1, y + 2 + i * 12, w - 2, 12, 0x3a4a3a)
            text(label, x + 5, y + 2 + i * 12, 0xffffff if i == hi else 0xc8c4b4)
    if inspecting:
        it = inspecting
        d = ITEMS[it["kind"]]
        x, y, w, h = 60, 70, 200, 92
        rect(0, 0, 320, 240, 0x80000000)
        box(x, y, w, h, 0xf41a1c22, 0xd0c8a0)
        box(x + 6, y + 6, 40, 40, 0x22252c, 0x3a3e48)
        draw_fit(it, x + 7, y + 7, 38, 38)
        text(d["name"], x + 52, y + 7, 0xe0dccc)
        for i, line in enumerate(d.get("desc", ())):
            text(line, x + 52, y + 22 + i * 12, 0x9aa0a8)
        if "food" in d:
            eff, c = "HUNGER +" + str(d["food"]), 0xd89a50
        elif "drink" in d:
            eff, c = "THIRST +" + str(d["drink"]), 0x60a8e8
        elif "wear" in d:
            eff, c = "WORN: " + d["wear"].upper(), 0xa0a8b0
        else:
            eff, c = "HEALTH +" + str(d["heal"]), 0x60b050
        text(eff, x + 6, y + 54, c)
        text("click to close", x + 6, y + h - 16, 0x6a7078)


# ---- rounds: loading magazines, emptying them, stacking ----
def gun_of(it):
    """The calibre this holds (magazines and loose rounds), or None."""
    d = ITEMS[it["kind"]]
    return d.get("cal") or d.get("ammo")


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
    kind = AMMO_FOR[ITEMS[mag["kind"]]["cal"]]
    for it in carried():
        if it["kind"] == kind and mag["rounds"]:
            combine(mag, it)
    while mag["rounds"]:
        stack = new_item(kind, 0)
        combine(mag, stack)
        if not stow(stack):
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
    "cupboard": [("daypack", 0.08, 1), ("pack30", 0.04, 1), ("bottle_empty", 0.2, 1), ("bat", 0.04, 1),
                 ("crowbar", 0.03, 1), ("beans", 0.5, 3), ("chips", 0.35, 2), ("water", 0.25, 2),
                 ("pills", 0.08, 1), ("bandage", 0.06, 1),
                 ("shotgun", 0.012, 1), ("hunting", 0.008, 1), ("ammo_12ga", 0.03, 1), ("ammo_308", 0.015, 1)],  # rare
    "fridge": [("water", 0.55, 3), ("beans", 0.2, 1), ("chips", 0.15, 1)],
    "drawers": [("daypack", 0.06, 1), ("crowbar", 0.03, 1), ("tshirt", 0.45, 2), ("tshirt_white", 0.3, 1), ("hoodie", 0.3, 1), ("jeans", 0.35, 1), ("bandage", 0.12, 1), ("pills", 0.08, 1),
                ("mag_pistol", 0.04, 1), ("ammo_pistol", 0.06, 1),
                ("pistol", 0.012, 1), ("revolver", 0.012, 1), ("ammo_357", 0.03, 1)],  # a gun in the sock drawer: rare
    "gun_locker": [("pack60", 0.06, 1), ("pack30", 0.08, 1), ("rifle", 0.15, 1), ("pistol", 0.3, 1), ("revolver", 0.2, 1),
                   ("shotgun", 0.2, 1), ("carbine", 0.12, 1), ("hunting", 0.15, 1),
                   ("mag_pistol", 0.5, 2), ("mag_pistol_ext", 0.08, 1), ("mag_rifle", 0.35, 2), ("mag_carbine", 0.25, 2),
                   ("ammo_pistol", 0.5, 2), ("ammo_rifle", 0.35, 2), ("ammo_357", 0.35, 2), ("ammo_12ga", 0.4, 2),
                   ("ammo_30c", 0.25, 2), ("ammo_308", 0.3, 2), ("bandage", 0.25, 1), ("axe", 0.08, 1),
                   ("crowbar", 0.08, 1)],
    "shelf": [("pack60", 0.03, 1), ("pack30", 0.05, 1), ("daypack", 0.06, 1), ("bottle_empty", 0.2, 2), ("bat", 0.05, 1), ("crowbar", 0.05, 1), ("axe", 0.03, 1), ("beans", 0.4, 4), ("chips", 0.4, 4), ("water", 0.35, 3), ("bandage", 0.15, 2), ("pills", 0.12, 2)],
    "desk": [("daypack", 0.05, 1), ("bottle_empty", 0.15, 1), ("chips", 0.3, 1), ("water", 0.3, 1), ("pills", 0.15, 1), ("bandage", 0.05, 1), ("ammo_pistol", 0.03, 1),
             ("revolver", 0.006, 1)],
    "body": [("bottle_empty", 0.06, 1), ("chips", 0.12, 1), ("beans", 0.08, 1), ("water", 0.1, 1), ("pills", 0.08, 1), ("bandage", 0.08, 1),
             ("mag_pistol", 0.04, 1), ("ammo_pistol", 0.06, 1), ("ammo_357", 0.03, 1), ("ammo_12ga", 0.03, 1)],
}
containers = []             # {"kind", "x", "y", "z", "yaw", "items" (None until opened)}
sinks = []                  # {"kind": "sink", "x", "y", "z", "yaw", "works"}: some still have water
SINK_WORKS = 0.45           # the chance a sink still has water
looting = None              # the container or body being searched
nearby = None               # what E would search right now
nearby_t = 0.0


def load_containers():
    for th in map_things("container"):
        containers.append({"kind": th.name, "x": th.x, "y": th.y, "z": th.z, "yaw": th.yaw, "items": None})
    for th in map_things("sink"):
        sinks.append({"kind": "sink", "x": th.x, "y": th.y, "z": th.z, "yaw": th.yaw, "works": rnd() < SINK_WORKS})


def use_sink(sk):
    """Fill every empty bottle you carry, or if you have none, drink from the tap."""
    global thirst
    if not sk["works"]:
        sfx("dry_fire", vol=0.5)
        say("NOTHING COMES OUT")
        return
    n = 0
    for it in carried():
        if it["kind"] == "bottle_empty":
            it["kind"] = "water"
            n += 1
    if n:
        say("FILLED " + str(n) + " BOTTLE" + ("S" if n > 1 else ""))
    elif thirst >= 98:
        say("NOT THIRSTY")
        return
    else:
        thirst = 100.0
        say("DRANK FROM THE TAP")
    sfx("water", vol=0.7)


# ---------------------------------------------------------------- doors and windows
# Every outside doorway has a pair of leaves. build_map.py makes each pair twice, shut across the doorway and
# swung open into the building, and map_show() shows one pair or the other. Some doors are locked: break one
# down with a melee weapon, or pry it open with a crowbar in your hands. A zombie that's after you and walks
# into a shut door bangs on it until it gives. Glass breaks to a blow or a bullet, and that carries; a broken
# window can be climbed through.
doors = []      # {"kind": "door", "x", "y", "z", "yaw" (faces out), "w", "shut": [brush, brush], "open": [...],
                #  "state": "shut" / "open" / "broken", "locked", "known" (you've tried it), "hp"}
windows = []    # {"kind": "window", "x", "y" (the sill), "z", "yaw" (0: runs along x), "w", "glass", "broken"}
dw_cells = {}   # (4 m cell x, z) -> the doors and windows there
DW_CELL = 4.0
DOOR_LOCKED = 0.35          # the chance a door is locked
DOOR_HP = 100.0
ZOMBIE_BANG = 4.0           # what one zombie's blow does to a door
GLASS_HEARING = 24          # metres breaking glass carries
DOOR_HEARING = 12           # bashing at a door
climb = None                # climbing through a window: (start, from x, y, z, to x, y, z, over y)
CLIMB_TIME = 0.8


def load_doors():
    for th in map_things("door"):
        f = th.name.split(",")
        dr = {"kind": "door", "x": th.x, "y": th.y, "z": th.z, "yaw": th.yaw, "w": float(f[4]),
              "shut": [int(f[0]), int(f[1])], "open": [int(f[2]), int(f[3])]}
        doors.append(dr)
        file_dw(dr)
    for th in map_things("window"):
        f = th.name.split(",")
        wd = {"kind": "window", "x": th.x, "y": th.y, "z": th.z, "yaw": th.yaw, "w": float(f[1]), "glass": int(f[0])}
        windows.append(wd)
        file_dw(wd)
    reset_doors()


def file_dw(o):
    key = (int(o["x"] // DW_CELL), int(o["z"] // DW_CELL))
    if key not in dw_cells:
        dw_cells[key] = []
    dw_cells[key].append(o)


def dw_near(x, z):
    """The doors and windows in the cells around (x, z): everything within 4 m, and some more."""
    out = []
    cx, cz = int(x // DW_CELL), int(z // DW_CELL)
    for i in (cx - 1, cx, cx + 1):
        for j in (cz - 1, cz, cz + 1):
            lst = dw_cells.get((i, j))
            if lst:
                out.extend(lst)
    return out


def reset_doors():
    for dr in doors:
        set_door(dr, "shut")
        dr["locked"] = rnd() < DOOR_LOCKED
        dr["known"] = False
        dr["hp"] = DOOR_HP
    for wd in windows:
        wd["broken"] = False
        map_show(wd["glass"], True)


def set_door(dr, state):
    dr["state"] = state
    for i in dr["shut"]:
        map_show(i, state == "shut")
    for i in dr["open"]:
        map_show(i, state == "open")


def frame_of(o):
    """A door or window's directions: (along the opening x, z, out through it x, z)."""
    r = math.radians(o["yaw"])
    return math.cos(r), math.sin(r), math.sin(r), math.cos(r)


def local(o, x, z):
    """Where (x, z) is from a door or window: (along the opening, out through it)."""
    ax, az, nx, nz = frame_of(o)
    dx, dz = x - o["x"], z - o["z"]
    return dx * ax + dz * az, dx * nx + dz * nz


def loudness(x, z):
    """How loud something at (x, z) sounds to you."""
    return max(0.12, 1 - math.sqrt((x - px) ** 2 + (z - pz) ** 2) / 40)


def use_door(dr):
    """E at a door: open it or shut it, or find it's locked (a crowbar in your hands pries it)."""
    if dr["state"] == "open":
        if swing_door(dr, "shut"):
            sfx("door_shut", vol=0.7)
        return
    if dr["locked"]:
        dr["known"] = True
        if weapon == "crowbar":
            if swing_door(dr, "open"):
                dr["locked"] = False
                sfx("hit_metal", vol=0.8)
                sfx("door_open")
                noise(dr["x"], dr["z"], DOOR_HEARING)
                say("PRIED IT OPEN")
        else:
            sfx("locked", vol=0.7)
            say("IT'S LOCKED")
        return
    if swing_door(dr, "open"):
        sfx("door_open")


def swing_door(dr, state):
    """Open or shut it, unless the leaves would swing into you or a zombie."""
    old = dr["state"]
    near = [zb for zb in zombies if abs(zb["x"] - dr["x"]) < 2.5 and abs(zb["z"] - dr["z"]) < 2.5
            and not zombie_blocked(zb["x"], zb["y"], zb["z"])]
    was = blocked(px, py, pz)
    set_door(dr, state)
    stuck = not was and blocked(px, py, pz)
    for zb in near:
        if zombie_blocked(zb["x"], zb["y"], zb["z"]):
            stuck = True
    if stuck:
        set_door(dr, old)
        say("SOMETHING'S IN THE WAY")
        return False
    return True


def hurt_door(dr, dmg, by_zombie=False):
    """A blow to a shut door. At 0 it gives way."""
    if dr["state"] != "shut":
        return
    dr["hp"] -= dmg
    v = loudness(dr["x"], dr["z"])
    if dr["hp"] > 0:
        sfx("door_bang", vol=v)
        return
    set_door(dr, "broken")
    dr["locked"] = False
    sfx("door_break", vol=v)
    burst("impact", dr["x"], dr["y"] + 1.0, dr["z"], s=1.6)
    if not by_zombie:
        say("THE DOOR GIVES WAY")
    elif v > 0.6:
        say("THEY'VE BROKEN THE DOOR DOWN")


def break_window(wd):
    wd["broken"] = True
    map_show(wd["glass"], False)
    v = loudness(wd["x"], wd["z"])
    sfx("glass", vol=v)
    sfx("glass_tink", vol=v * 0.6)
    burst("glass", wd["x"], wd["y"] + 0.6, wd["z"])
    noise(wd["x"], wd["z"], GLASS_HEARING)


def struck(reach):
    """The shut door or whole window straight ahead of you within reach (nothing in between), or None."""
    best, bs = None, reach
    ey = py + 1.3
    for da in (0, -18, 18):
        r = math.radians(body_yaw + da)
        fx, fz = math.sin(r), -math.cos(r)
        for o in dw_near(px, pz):
            if (o["kind"] == "door" and o["state"] != "shut") or (o["kind"] == "window" and o["broken"]):
                continue
            top = o["y"] + (2.15 if o["kind"] == "door" else 1.2)
            if not (o["y"] < ey < top):
                continue
            a0, n0 = local(o, px, pz)
            ax, az, nx, nz = frame_of(o)
            dn = fx * nx + fz * nz
            if abs(dn) < 0.2:
                continue
            s_ = -n0 / dn
            if not (0 < s_ < bs):
                continue
            if abs(a0 + (fx * ax + fz * az) * s_) > o["w"] / 2 + 0.05:
                continue
            h = raycast(px, ey, pz, fx, 0, fz, s_ + 0.2)
            if h and h.dist < s_ - 0.12:  # a wall or something in the way first
                continue
            best, bs = o, s_
    return best


def pane_at(x, y, z):
    """The whole window or shut door a bullet stopped on at (x, y, z), or None."""
    for o in dw_near(x, z):
        if o["kind"] == "window" and not o["broken"]:
            a, n = local(o, x, z)
            if abs(n) < 0.08 and abs(a) < o["w"] / 2 + 0.02 and o["y"] - 0.02 < y < o["y"] + 1.22:
                return o
        elif o["kind"] == "door" and o["state"] == "shut":
            a, n = local(o, x, z)
            if abs(n) < 0.1 and abs(a) < o["w"] / 2 + 0.02 and o["y"] < y < o["y"] + 2.2:
                return o
    return None


def door_in_way(x, z):
    """A shut door a zombie at (x, z) is up against, or None."""
    for o in dw_near(x, z):
        if o["kind"] == "door" and o["state"] == "shut":
            a, n = local(o, x, z)
            if abs(a) < o["w"] / 2 + 0.2 and abs(n) < 0.8:
                return o
    return None


def start_climb(wd):
    """Over the sill of a broken window to the other side."""
    global climb, body_yaw
    a, n = local(wd, px, pz)
    ax, az, nx, nz = frame_of(wd)
    side = -1 if n > 0 else 1
    a = max(-wd["w"] / 2 + 0.25, min(wd["w"] / 2 - 0.25, a)) if wd["w"] > 0.5 else 0.0
    tx, tz = wd["x"] + ax * a + nx * side * 0.8, wd["z"] + az * a + nz * side * 0.8
    f = map_floor(tx, tz, wd["y"] + 0.3)
    ty = f if f is not None else py
    if blocked(tx, ty, tz):
        say("NO ROOM ON THE OTHER SIDE")
        return
    climb = (t(), px, py, pz, tx, ty, tz, wd["y"] + 0.15)
    body_yaw = math.degrees(math.atan2(tx - px, -(tz - pz)))
    sfx("open", vol=0.4)


def climb_update():
    """Partway over the sill: up, across and down."""
    global climb, px, py, pz, vy
    k = (t() - climb[0]) / CLIMB_TIME
    if k >= 1:
        px, py, pz = climb[4], climb[5], climb[6]
        vy, climb = 0.0, None
        return
    e = k * k * (3 - 2 * k)
    px = climb[1] + (climb[4] - climb[1]) * e
    pz = climb[3] + (climb[6] - climb[3]) * e
    base = climb[2] + (climb[5] - climb[2]) * e
    py = base + max(0.0, climb[7] - base) * math.sin(k * math.pi)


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
                if name in GUNS and "internal" in GUNS[name]:  # loaded with what was left in it
                    it["mag"]["rounds"] = int((ITEMS[it["mag"]["kind"]]["cap"] + 1) * rnd() * 0.8)
                elif name in GUNS and rnd() < 0.5:  # a gun: sometimes with a magazine in it
                    mk = GUNS[name]["magkind"]
                    it["mag"] = new_item(mk, int(ITEMS[mk]["cap"] * rnd()))
                put_in(it, g)
    return items


def find_nearby():
    """The furniture or body within reach that you're closest to and can see."""
    best, bd = None, 1.7
    for c in containers + sinks:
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
    for o in dw_near(px, pz):
        if (o["kind"] == "door" and o["state"] == "broken") or (o["kind"] == "window" and not o["broken"]):
            continue
        a, n = local(o, px, pz)
        d = math.sqrt(max(0.0, abs(a) - o["w"] / 2) ** 2 + n * n)
        if d < bd and abs(py - o["y"]) < 1.2 and d < (1.6 if o["kind"] == "door" else 1.2):
            best, bd = o, d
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
SLOTS = (("primary", 14, 56, "1 TWO-HANDED"), ("secondary", 14, 120, "2 ONE-HANDED"))  # box at (x, y), 96 x 40
GUN_W, GUN_H = 96, 40


def slot_box(slot):
    for s_, x, y, _ in SLOTS:
        if s_ == slot:
            return x, y, GUN_W, GUN_H
    return None


def mag_cell(slot):
    """Where the magazine of the gun in this slot shows (right of the slot), or None if it holds no gun."""
    w = equip.get(slot)
    if not w or w["kind"] not in GUNS:
        return None
    x, y, _, _ = slot_box(slot)
    g = GUNS[w["kind"]]
    m = ITEMS[w["mag"]["kind"] if w["mag"] else (g.get("magkind") or g["internal"])]  # sized to what's in it
    return x + GUN_W + 6, y, m["w"] * CELL, m["h"] * CELL


def inside(mx, my, r):
    return r[0] <= mx < r[0] + r[2] and r[1] <= my < r[1] + r[3]


def grid_under(mx, my):
    for g in grids():
        if inside(mx, my, (g["x"], g["y"], g["w"] * CELL, g["h"] * CELL)) and g["clip"][0] <= my < g["clip"][1]:
            return g
    return None


def item_under(mx, my):
    for g in grids():
        if not g["clip"][0] <= my < g["clip"][1]:
            continue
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


def scroll_panel(dy):
    global panel_scroll
    room = max(0, panel_height() - panel_rect()[3] + 4)
    panel_scroll = max(0, min(room, panel_scroll + dy))


def draw_panel_frame():
    """Under your grids: a note when there are none, and a scroll bar when they don't all fit."""
    x, y, w, h = panel_rect()
    if not player_grids():
        text("NO POCKETS", x, y + 4, 0x6a7078)
        text("wear pants or a", x, y + 20, 0x4a5058)
        text("backpack to carry", x, y + 32, 0x4a5058)
        text("things", x, y + 44, 0x4a5058)
        return
    n = panel_height()
    if n > h:
        th = max(8, h * h // n)
        ty = y + (h - th) * panel_scroll // max(1, n - h + 4)
        rect(x + w - 2, y, 2, h, 0x22252c)
        rect(x + w - 2, min(y + h - th, ty), 2, th, 0x8a9098)


def put_back(h):
    """Back where it was picked up: a grid, a slot ("slot:primary") or a gun's magazine ("mag:primary")."""
    it, f = h["item"], h["from"]
    if f.startswith("slot:") and not equip.get(f[5:]):
        equip[f[5:]] = it
        return
    if f.startswith("wear:") and not worn.get(f[5:]):
        worn[f[5:]] = it
        return
    if f.startswith("mag:") and mag_cell(f[4:]) and not equip[f[4:]]["mag"]:
        equip[f[4:]]["mag"] = it
        return
    g = grid_named(f)
    if g is not None:
        it["x"], it["y"], it["rot"] = h["ox"], h["oy"], h["orot"]
        g["items"].append(it)
    else:  # the thing it came from is gone (closed): into the bag if it fits
        stow(it)


def inventory_update():
    global held
    mx, my = mouse_x(), mouse_y()
    if menu or inspecting:
        menu_update(mx, my)
        return
    if held is None and mouse_btnp(1):  # right click: a menu for things you can eat / use, else move or use
        g, it = item_under(mx, my)
        if it:
            if has_menu(it):
                open_menu(it, g, mx, my)
                return
            if looting:
                move_across(it, g)
            else:
                use_item(it, g)
        elif char_mode:
            for slot in WEAR_SLOTS:
                if worn.get(slot) and inside(mx, my, wear_box(slot)):
                    open_menu(worn[slot], None, mx, my, slot)
                    return
    if char_mode:
        char_update(mx, my)
    if inside(mx, my, panel_rect()):  # the wheel scrolls your pockets / backpack
        w_ = mouse_wheel()
        if w_:
            scroll_panel(-20 if w_ > 0 else 20)
    if held is None and mouse_btnp(0):
        g, it = item_under(mx, my)
        if it:
            g["items"].remove(it)
            cx, cy = cell_at(mx, my, g)
            held = {"item": it, "from": g["name"], "ox": it["x"], "oy": it["y"], "orot": it["rot"],
                    "gx": cx - it["x"], "gy": cy - it["y"]}
        elif char_mode:
            for slot in WEAR_SLOTS:
                if worn.get(slot) and inside(mx, my, wear_box(slot)):
                    held = {"item": worn[slot], "from": "wear:" + slot, "gx": 0, "gy": 0}
                    worn[slot] = None
                    break
        elif not looting:
            for slot, _, _, _ in SLOTS:
                c, w = mag_cell(slot), equip.get(slot)
                if c and w["mag"] and inside(mx, my, c) and not ITEMS[w["mag"]["kind"]].get("internal"):
                    held = {"item": w["mag"], "from": "mag:" + slot, "gx": 0, "gy": 0}
                    w["mag"] = None
                    break
                if w and inside(mx, my, slot_box(slot)):
                    held = {"item": w, "from": "slot:" + slot, "gx": 0, "gy": 0}
                    equip[slot] = None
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
        if target is None and not looting and not char_mode:
            for slot, _, _, _ in SLOTS:
                c = mag_cell(slot)
                if c and equip[slot]["mag"] and inside(mx, my, c) and "ammo" in ITEMS[it["kind"]]:
                    target = equip[slot]["mag"]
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
        if not placed and gun and not looting and not char_mode:
            for slot, _, _, _ in SLOTS:
                c = mag_cell(slot)
                if not (c and equip[slot]["kind"] == gun and inside(mx, my, c)):
                    continue
                old = equip[slot]["mag"]  # into the gun, swapping out what was in it
                equip[slot]["mag"] = it
                it["rot"] = False
                placed = True
                if old:
                    src = grid_named(held["from"])
                    if src is not None:  # the old one takes the new one's place
                        old["x"], old["y"], old["rot"] = held["ox"], held["oy"], held["orot"]
                        src["items"].append(old)
                    elif held["from"].startswith("mag:") and mag_cell(held["from"][4:]):
                        equip[held["from"][4:]]["mag"] = old
                    else:
                        stow(old)
        wslot = ITEMS[it["kind"]].get("wear")
        if not placed and char_mode:
            for s_ in WEAR_SLOTS:
                if inside(mx, my, wear_box(s_)):
                    if s_ != wslot:
                        say("YOU CAN'T WEAR THAT THERE" if wslot else "YOU CAN'T WEAR THAT")
                    else:
                        placed = wear_item(it, grid_named(held["from"]), held.get("ox", 0), held.get("oy", 0))
        slot = ITEMS[it["kind"]].get("slot")
        if not placed and slot and not looting and not char_mode:
            for s_, _, _, _ in SLOTS:
                if inside(mx, my, slot_box(s_)):
                    if s_ != slot:
                        say("THAT GOES IN SLOT " + SLOT_KEY[slot])
                    else:
                        placed = equip_item(it, grid_named(held["from"]), held.get("ox", 0), held.get("oy", 0))
        if not placed:
            put_back(held)
            if g:
                say("NO ROOM THERE")
        held = None


def draw_item(it, x, y, w, h):
    """The item's picture in a w x h pixel box. Rotated items lie on their side."""
    kind, rot = it["kind"], it["rot"]
    d = ITEMS[kind]
    if "icon" in d:  # from the sheet (tools/outbreak/make_items.py), cut to the clip rows
        top, bot = max(y, CLIP[0]), min(y + h, CLIP[1])
        if bot <= top:
            return
        image("items", x, top, w, bot - top, d["icon"] * 80, (80 if rot else 0) + top - y, w, bot - top)
        if "stack" in d and top == y and bot == y + h:  # how many, in the corner
            s = str(it["rounds"])
            rect(x + w - len(s) * 4 - 1, y + h - 7, len(s) * 4 + 1, 7, 0xd0101214)
            text(s, x + w - len(s) * 4, y + h - 6, 0xffffff, True)
        return
    lw, lh = (h, w) if rot else (w, h)  # the box as if it weren't rotated

    def r(x0, y0, w0, h0, c):
        if rot:
            crect(x + y0, y + lw - x0 - w0, h0, w0, c)
        else:
            crect(x + x0, y + y0, w0, h0, c)

    if kind == "mag_pistol":
        cx = lw // 2 - 3
        r(cx, 5, 6, 10, 0x3a3d44)
        r(cx + 1, 6, 1, 8, 0x50545c)
        r(cx - 1, 14, 8, 3, 0x24262c)
        if it["rounds"]:
            r(cx + 1, 3, 4, 2, 0xd4a640)
    elif kind == "mag_pistol_ext":  # the pistol mag, twice as long
        cx = lw // 2 - 3
        r(cx, 5, 6, 28, 0x3a3d44)
        r(cx + 1, 6, 1, 26, 0x50545c)
        r(cx - 1, 32, 8, 3, 0x24262c)
        if it["rounds"]:
            r(cx + 1, 3, 4, 2, 0xd4a640)
    elif kind == "mag_carbine":  # short and straight
        cx = lw // 2 - 3
        r(cx, 5, 7, 22, 0x34373e)
        r(cx + 1, 6, 1, 20, 0x4a4e56)
        r(cx - 1, 26, 9, 3, 0x202228)
        if it["rounds"]:
            r(cx + 1, 3, 5, 2, 0xd4a640)
    elif d.get("internal"):  # a gun's own magazine: a dot for each round it holds, brass when loaded
        cap = d["cap"]
        cols = 3 if cap > 2 else cap
        for i in range(cap):
            bx, by = 3 + (i % cols) * 5, 4 + (i // cols) * 6
            r(bx, by, 4, 5, 0xd4a640 if i < it["rounds"] else 0x2a2c30)
        return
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
        crect(x + w - 3, y + 2, 1, h - 4, 0x30302a)
        if full:
            crect(x + w - 3, y + h - 2 - full, 1, full, 0xd4a640)


def draw_fit(it, x, y, w, h):
    """An item's icon fitted into the box: whole-pixel bigger if there's room, halved if it's too big."""
    d = ITEMS[it["kind"]]
    if "icon" not in d:
        draw_item(it, x, y, w, h)
        return
    iw, ih = d["w"] * CELL - 2, d["h"] * CELL - 2
    k = min(w / iw, h / ih)
    k = int(k) if k >= 1 else (0.5 if k >= 0.5 else k)
    dw, dh = int(iw * k), int(ih * k)
    image("items", x + (w - dw) // 2, y + (h - dh) // 2, dw, dh, d["icon"] * 80, 0, iw, ih)


def draw_weapon(it, x, y, w, h):
    """A weapon's icon (lying flat), as big as whole pixels allow, in the middle of the box."""
    d = ITEMS[it["kind"]]
    iw, ih = d["w"] * CELL - 2, d["h"] * CELL - 2
    k = max(1, min((w - 2) // iw, (h - 2) // ih))
    image("items", x + (w - iw * k) // 2, y + (h - ih * k) // 2, iw * k, ih * k, d["icon"] * 80, 0, iw, ih)


def box(x, y, w, h, fill, edge):
    rect(x, y, w, h, edge)
    rect(x + 1, y + 1, w - 2, h - 2, fill)


def crect(x, y, w, h, c):
    """rect, cut to the rows in CLIP (grids in a scrolling panel)."""
    y0, y1 = max(y, CLIP[0]), min(y + h, CLIP[1])
    if y1 > y0 and w > 0:
        rect(x, y0, w, y1 - y0, c)


def cbox(x, y, w, h, fill, edge):
    crect(x, y, w, h, edge)
    crect(x + 1, y + 1, w - 2, h - 2, fill)


def draw_grid(g, mx, my):
    """One grid and what's in it; returns the item under the pointer, if any."""
    hover = None
    CLIP[0], CLIP[1] = g["clip"]
    if CLIP[0] <= g["y"] - 14 and g["y"] - 2 <= CLIP[1]:
        if len(g["label"]) * 7 <= g["w"] * CELL or len(g["label"]) * 7 <= 150:
            text(g["label"], g["x"], g["y"] - 14, 0x8a9098)
        else:  # a long name: the small letters
            text(g["label"], g["x"], g["y"] - 9, 0x8a9098, True)
    for gy in range(g["h"]):
        for gx in range(g["w"]):
            cbox(g["x"] + gx * CELL, g["y"] + gy * CELL, CELL, CELL, 0x15171c, 0x262a32)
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
                    crect(g["x"] + (x + i) * CELL + 1, g["y"] + (y + j) * CELL + 1, CELL - 2, CELL - 2,
                          0x2e4a2e if ok else 0x4a2424)
    for it in g["items"]:
        w, h = item_size(it)
        x, y = g["x"] + it["x"] * CELL, g["y"] + it["y"] * CELL
        cbox(x + 1, y + 1, w * CELL - 2, h * CELL - 2, 0x22252c, 0x3a3e48)
        draw_item(it, x + 1, y + 1, w * CELL - 2, h * CELL - 2)
        if held is None and inside(mx, my, (x, y, w * CELL, h * CELL)) and CLIP[0] <= my < CLIP[1]:
            hover = it
    if not g["items"] and g["owner"] is None:
        cy = g["y"] + g["h"] * CELL // 2 - 6
        if CLIP[0] <= cy and cy + 12 <= CLIP[1]:
            text("EMPTY", g["x"] + g["w"] * CELL // 2 - 17, cy, 0x4a5058)
    CLIP[0], CLIP[1] = 0, 240
    return hover


def draw_inventory():
    mx, my = mouse_x(), mouse_y()
    hover = None
    if char_mode:
        hover = draw_character(mx, my)
    else:
        rect(0, 0, 320, 240, 0xc0080a0e)
        text("SEARCHING" if looting else "INVENTORY", 4, 4, 0xd0c8a0)
    if not looting and not char_mode:
        # equipped: each gun, and the magazine in it
        text("EQUIPPED", 14, 42, 0x8a9098)
        for slot, x, y, label in SLOTS:
            w = equip.get(slot)
            on = slot == hand and w
            fits_here = held and ITEMS[held["item"]["kind"]].get("slot") == slot and inside(mx, my, (x, y, GUN_W, GUN_H))
            box(x, y, GUN_W, GUN_H, 0x2a3a2a if fits_here else (0x222a22 if on else 0x1a1c22),
                0x6a8a5a if on else 0x4a4e58)
            if w:
                draw_weapon(w, x, y + 4, GUN_W, GUN_H - 4)
                if inside(mx, my, (x, y, GUN_W, GUN_H)) and not held:
                    hover = w
            text(label, x + 3, y + 3, 0x8a9098 if w else 0x4a5058, True)
            c = mag_cell(slot)
            if c:
                cx, cy, cw, ch = c
                drop_ok = held and ITEMS[held["item"]["kind"]].get("gun") == w["kind"] and inside(mx, my, c)
                box(cx, cy, cw, ch, 0x2a3a2a if drop_ok else 0x14161a, 0x4a4e58)
                if w["mag"]:
                    draw_item(w["mag"], cx, cy, cw, ch)
                    if inside(mx, my, c):
                        hover = w["mag"]
    draw_panel_frame()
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
        elif hover["kind"] in GUNS:
            s += "  " + (str(hover["mag"]["rounds"]) + "/" + str(ITEMS[hover["mag"]["kind"]]["cap"]) if hover["mag"]
                         else "NO MAG")
        if char_mode:
            text(s, CHAR_PANEL[0], CHAR_PANEL[1] + CHAR_PANEL[3] + 2, 0xe0dccc, True)
        else:
            text(s, 84, 4, 0xe0dccc)
    if t() < note_t:
        text_mid(note, 192, 0xe06050)
    if char_mode:
        text("DRAG clothes on / off   RIGHT CLICK   drag to turn", 4, 226, 0x6a7078, True)
        text("C close   TAB inventory   WHEEL scroll", 4, 233, 0x6a7078, True)
    elif looting:
        text("DRAG or RIGHT CLICK to take   R turn", 4, 212, 0x6a7078)
        text("TAB / E close", 4, 226, 0x6a7078)
    else:
        text("DRAG move  R turn  RIGHT CLICK use / equip", 4, 212, 0x6a7078)
        text("drop rounds on a mag, a mag on a gun  TAB", 4, 226, 0x6a7078)
    draw_menu(mx, my)
    # cursor
    rect(mx, my, 1, 7, 0xffffff)
    rect(mx, my, 5, 1, 0xffffff)
    rect(mx + 1, my + 1, 1, 4, 0xffffff)


# ---------------------------------------------------------------- the character screen (C)
# You in the middle (a live 3D view, drag to turn), what you're wearing and the backpack on the right, and on the
# left your health, hunger and thirst with the skills list scrolling underneath.
CHAR_PANEL = (158, 92, 162, 122)       # your pockets / backpack on this screen (x, y, w, h; it scrolls)
CHAR_VIEW = (102, 16, 54, 204)         # the gap the 3D view shows through
SKILL_BOX = (4, 108, 96, 110)          # the skills list
SKILL_ROW = 22
SKILL_ROWS = 5                         # rows that fit; the rest scroll


def wear_box(slot):
    i = 0
    while WEAR_SLOTS[i] != slot:  # (pocketpy tuples have no .index)
        i += 1
    return CHAR_PANEL[0] + i * 48, 36, 44, 44


def toggle_character():
    global char_mode
    if inv_open and char_mode:
        toggle_inventory()
        return
    if inv_open and looting:
        return
    if not inv_open:
        toggle_inventory()
    char_mode = True


def char_update(mx, my):
    """Turning the character (drag in the middle) and scrolling the skills (wheel over the list)."""
    global char_spin, spin_from, skill_scroll
    vx, vy, vw, vh = CHAR_VIEW
    if mouse_btnp(0) and inside(mx, my, CHAR_VIEW) and held is None:
        spin_from = mx
    if spin_from is not None:
        if mouse_btn(0):
            char_spin = (char_spin + (mx - spin_from) * 2.5) % 360
            spin_from = mx
        else:
            spin_from = None
    if inside(mx, my, SKILL_BOX):
        w = mouse_wheel()
        if w:
            skill_scroll = max(0, min(len(SKILLS) - SKILL_ROWS, skill_scroll - (1 if w > 0 else -1)))


def char_camera():
    """Looking at you from the front (turned by char_spin), the character shifted into the middle gap."""
    a = math.radians(body_yaw + char_spin)
    fx, fz = math.sin(a), -math.cos(a)          # the way the body faces
    dist = 5.2
    cx, cz = px + fx * dist, pz + fz * dist
    rx, rz = fz, -fx                             # the camera's right, looking back at you
    o = 0.36                                     # how far across, so you're in the gap left of middle
    cam(cx + rx * o, py + 0.95, cz + rz * o, px + rx * o, py + 0.92, pz + rz * o, 30)
    # a backdrop behind you and a floor to stand on
    cube(px - fx * 1.2, py + 1.2, pz - fz * 1.2, 4, 3, 0.05, 0x4a5260, 0, body_yaw + char_spin, 0)
    cube(px, py - 0.02, pz, 3, 0.04, 3, 0x2e3238, 0, body_yaw + char_spin, 0)


def stat_bar(x, y, label, v, col):
    text(label, x, y, 0x9aa0a8, True)
    s = str(int(max(0, v))) + "%"
    text(s, x + 96 - len(s) * 4, y, 0xd0c8a0, True)
    rect(x, y + 7, 96, 6, 0x80000000)
    rect(x + 1, y + 8, int(94 * max(0, min(100, v)) / 100), 4, col)


def draw_character(mx, my):
    """Everything but the 3D view (drawn already, in _draw). Returns the item under the pointer, if any."""
    vx, vy, vw, vh = CHAR_VIEW
    # dim everything around the view
    rect(0, 0, 320, vy, 0xd8080a0e)
    rect(0, vy + vh, 320, 240 - vy - vh, 0xd8080a0e)
    rect(0, vy, vx, vh, 0xd8080a0e)
    rect(vx + vw, vy, 320 - vx - vw, vh, 0xd8080a0e)
    for ex, ey, ew, eh in ((vx - 1, vy - 1, vw + 2, 1), (vx - 1, vy + vh, vw + 2, 1), (vx - 1, vy, 1, vh),
                           (vx + vw, vy, 1, vh)):  # a frame round it
        rect(ex, ey, ew, eh, 0x3a3e48)
    text("CHARACTER", 4, 4, 0xd0c8a0)
    # stats: always in view
    text("STATS", 4, 22, 0x8a9098)
    stat_bar(4, 36, "HEALTH", hp, 0x60b050 if hp > 50 else (0xd0b040 if hp > 25 else 0xd04030))
    stat_bar(4, 54, "HUNGER", hunger, need_color(hunger))
    stat_bar(4, 72, "THIRST", thirst, need_color(thirst))
    # skills: a list that scrolls
    bx, by, bw, bh = SKILL_BOX
    text("SKILLS", bx, by - 14, 0x8a9098)
    box(bx, by, bw, bh, 0x14161a, 0x3a3e48)
    for r in range(SKILL_ROWS):
        i = skill_scroll + r
        if i >= len(SKILLS):
            break
        name = SKILLS[i]
        lv = skill_lv.get(name, 0)
        y = by + 3 + r * SKILL_ROW
        text(name, bx + 4, y, 0xd0ccbc)
        text(str(lv), bx + bw - 14, y, 0x8a9098)
        for k in range(10):  # ten pips, filled up to the level
            rect(bx + 4 + k * 8, y + 14, 6, 3, 0xd0b040 if k < lv else 0x30343c)
    # the scroll bar
    n = len(SKILLS)
    if n > SKILL_ROWS:
        th = bh * SKILL_ROWS // n
        ty = by + (bh - th) * skill_scroll // (n - SKILL_ROWS)
        rect(bx + bw - 3, by + 1, 2, bh - 2, 0x22252c)
        rect(bx + bw - 3, ty, 2, th, 0x8a9098)
    # worn
    hover = None
    text("WEARING", CHAR_PANEL[0], 22, 0x8a9098)
    for slot in WEAR_SLOTS:
        x, y, w, h = wear_box(slot)
        it = worn.get(slot)
        ok = held and ITEMS[held["item"]["kind"]].get("wear") == slot and inside(mx, my, (x, y, w, h))
        box(x, y, w, h, 0x2a3a2a if ok else 0x1a1c22, 0x4a4e58)
        if it:
            draw_fit(it, x + 2, y + 2, w - 4, h - 4)
            if inside(mx, my, (x, y, w, h)) and not held:
                hover = it
        else:
            text(slot.upper(), x + w // 2 - len(slot) * 2, y + h // 2 - 3, 0x4a5058, True)
    return hover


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
    m = equip[hand]["mag"]
    if not m or m["rounds"] <= 0:
        sfx("dry_fire")
        next_shot = t() + 0.3
        return
    m["rounds"] -= 1
    next_shot = t() + g["rate"]
    spread = g["spread"][0 if mouse_btn(1) else 1] + (1.5 if speed > 0.5 else 0)
    # where this shot goes (plus a little spread); a shotgun's pellets each scatter about it
    ay = yaw + (rnd() * 2 - 1) * spread
    ap = pitch + (rnd() * 2 - 1) * spread
    mx, my, mz = muzzle_pos(g)
    ps = g.get("pellet_spread", 0)
    for _ in range(g.get("pellets", 1)):
        tx, ty, tz = crosshair_point(ay + (rnd() * 2 - 1) * ps, ap + (rnd() * 2 - 1) * ps)
        shoot_ray(g, mx, my, mz, tx, ty, tz)
    hear(weapon)
    sfx(g["sound"])
    sfx(g["sound"] + "_boom", vol=0.8)
    if g.get("bolt"):
        sfx("bolt", vol=0.5)
    elif "internal" not in g:
        sfx("shell", vol=0.35)
    burst("muzzle", mx, my, mz, yaw=body_yaw)
    # recoil
    k = g["kick"] * (0.7 + rnd() * 0.6)
    pitch = min(40, pitch + k)
    kick_back += k * 0.8
    yaw += (rnd() * 2 - 1) * g["kick"] * 0.4


def shoot_ray(g, mx, my, mz, tx, ty, tz):
    """One bullet or pellet from the muzzle towards (tx, ty, tz): what it hits, and its tracer."""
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
        if zb["hp"] > 0:  # (another pellet may have finished it already)
            hurt_zombie(zb, g["dmg"], head, vx, vz)
    if not flesh and n is not None and h and hd > h.dist - 0.05:
        o = pane_at(hx, hy, hz)
        if o is not None:
            if o["kind"] == "window":
                break_window(o)
                n = None  # no hole left hanging where the glass was
            else:
                hurt_door(o, g["dmg"] * 0.35)
    tracers.append([mx, my, mz, hx, hy, hz, t(), n, flesh])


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
# Zombies far from you sleep: all that's kept of one is where it is (HX, HZ), a few bytes instead of a whole
# zombie, so the neighbourhood can hold hundreds. Come within ACTIVE_R and it wakes on the nearest nav spot;
# wander off past SLEEP_R while it isn't after you and it sleeps again. A noise draws sleeping ones towards
# it (HT, a metre a second, straight), and they wake already looking for you.
HORDE = 600                 # zombies in the whole neighbourhood at the start
ACTIVE_R, SLEEP_R = 60, 80
ACTIVE_MAX = 80             # at most this many awake at once (more if they get close)
START_CLEAR = 30            # none start this close to where you do
HX, HZ, HT = [], [], []     # sleeping zombies: x, z, and the (x, z) of a noise they're heading for, or None
ZOMBIE_R = 0.3
ZOMBIE_HP = 100
SIGHT, SIGHT_CONE = 24, 70  # metres, and degrees either side of where it faces
MELEE_HEARING = 9           # metres a melee hit carries
BITE = 15                   # damage to you per hit
zombies = []                # dicts, see spawn_zombie
corpses = []                # {"x", "y", "z", "yaw", "model", "t" (died), "kind": "body", "items"}
MAX_CORPSES = 24
RAG_STIFF = ("shin_l", "shin_r", "forearm_l", "forearm_r")  # knees and elbows don't bend when they go down
NAVX, NAVZ, NAVL = [], [], []   # nav spots and their links
nav_cells = {}              # (cell x, cell z) -> spot indexes, 8 m cells
nav_dist = {}               # spot -> walking distance to the player (only spots within reach)
nav_time = 0.0
zframe = 0                  # frames counted, to share out the far zombies' turns
NAV_CELL = 8.0
FAR = 1e9

hp = 100.0
# hunger and thirst: 100 = fed / watered, down to 0. They run down all the time (faster when running) and
# eating / drinking fills them; at 0 they cost health. Thirst runs down faster than hunger.
hunger, thirst = 100.0, 100.0
HUNGER_RATE = 100 / (25 * 60)   # per second: empty in 25 minutes
THIRST_RATE = 100 / (15 * 60)   # empty in 15 minutes
STARVE = 0.25                   # health lost per second for each one that's empty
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
        "stun": 0.0, "kx": 0.0, "kz": 0.0, "door": None,  # knocked back by a melee hit: reels until "stun", sliding at kx, kz
        "items": roll_loot("body"),  # what's in its pockets: only found by searching the body
    })


def seed_horde():
    """Scatter the neighbourhood's zombies over the nav spots, asleep, none right by the start."""
    HX.clear()
    HZ.clear()
    HT.clear()
    tries = 0
    while len(HX) < HORDE and tries < HORDE * 4 and NAVX:
        tries += 1
        k = int(rnd() * len(NAVX)) % len(NAVX)
        if (NAVX[k] - px) ** 2 + (NAVZ[k] - pz) ** 2 < START_CLEAR * START_CLEAR:
            continue
        HX.append(NAVX[k])
        HZ.append(NAVZ[k])
        HT.append(None)


def populate(first=False):
    """Once a second: far-off zombies that aren't after you sleep, sleeping ones drift towards noises, and
    the ones that come within ACTIVE_R wake up."""
    global zombies
    now = t()
    keep = []
    for zb in zombies:
        if zb["aware"] <= now and (zb["x"] - px) ** 2 + (zb["z"] - pz) ** 2 > SLEEP_R * SLEEP_R:
            HX.append(zb["x"])
            HZ.append(zb["z"])
            HT.append(None)
        else:
            keep.append(zb)
    zombies = keep
    i = 0
    while i < len(HX):
        tg = HT[i]
        if tg is not None:
            dx, dz = tg[0] - HX[i], tg[1] - HZ[i]
            L = math.sqrt(dx * dx + dz * dz)
            nx, nz = HX[i] + dx / L, HZ[i] + dz / L
            if L < 4:
                HT[i] = None
            elif (nx - px) ** 2 + (nz - pz) ** 2 > (ACTIVE_R - 5) ** 2:  # it waits out there to wake,
                HX[i], HZ[i] = nx, nz                                    # rather than waking in your face
        d2 = (HX[i] - px) ** 2 + (HZ[i] - pz) ** 2
        if d2 < ACTIVE_R * ACTIVE_R and (len(zombies) < ACTIVE_MAX or d2 < 30 * 30):
            wake(i)  # the last one moves into slot i
        else:
            i += 1


def wake(i):
    """Sleeping zombie i becomes a whole zombie on the nav spot nearest it."""
    x, z, tg = HX[i], HZ[i], HT[i]
    HX[i], HZ[i], HT[i] = HX[-1], HZ[-1], HT[-1]
    HX.pop()
    HZ.pop()
    HT.pop()
    near = nav_near(x, z, 10)
    if not near:
        return
    spawn_zombie(near[0][1])
    if tg is not None:
        zombies[-1]["aware"] = t() + 12


def hear(gun):
    """A gunshot: everything within earshot knows where you are for a while."""
    noise(px, pz, GUNS[gun]["hear"], 14)


def noise(x, z, r, secs=10):
    """Something loud at (x, z): zombies within r come for you, and sleeping ones twice as far off drift closer."""
    now = t()
    for zb in zombies:
        if (zb["x"] - x) ** 2 + (zb["z"] - z) ** 2 < r * r:
            if zb["aware"] < now:
                zb["node"] = None  # it was wandering: find a new way
            zb["aware"] = max(zb["aware"], now + secs)
    r2 = 4 * r * r
    for i in range(len(HX)):
        if (HX[i] - x) ** 2 + (HZ[i] - z) ** 2 < r2:
            HT[i] = (x, z)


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
    global hp, hurt_t, nav_time, zframe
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
    # who's where, by the metre: zombies only need to keep out of the way of the ones right next to them
    grid = {}
    for zb in zombies:
        key = int(zb["x"] // 1) * 100000 + int(zb["z"] // 1)
        if key in grid:
            grid[key].append(zb)
        else:
            grid[key] = [zb]
    zframe += 1
    d0 = d
    for zi, zb in enumerate(zombies):
        x, z = zb["x"], zb["z"]
        dx, dz = px - x, pz - z
        dist = math.sqrt(dx * dx + dz * dz)
        # far off and not after you: moves every third frame (three frames' worth)
        if dist > 35 and zb["aware"] <= now and now >= zb["stun"]:
            if (zframe + zi) % 3:
                continue
            d = d0 * 3
        else:
            d = d0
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
        if now < zb["stun"]:  # reeling from a blow: slides back, can't attack or walk
            nx, nz = x + zb["kx"] * d, z + zb["kz"] * d
            if not zombie_blocked(nx, zb["y"], z):
                zb["x"] = nx
            if not zombie_blocked(zb["x"], zb["y"], nz):
                zb["z"] = nz
            k = max(0.0, 1 - 6 * d)
            zb["kx"] *= k
            zb["kz"] *= k
            zb["flinch"] = max(zb["flinch"] * max(0, 1 - 3 * d), 14)
            zb["moving"] = 0.0
            continue
        # attacking: a lunge, and the hit lands partway through
        if now - zb["attack"] < 1.0:
            if not zb["hit_done"] and now - zb["attack"] > 0.45:
                zb["hit_done"] = True
                if zb["door"] is not None:  # banging on a door, not you
                    hurt_door(zb["door"], ZOMBIE_BANG, True)
                    zb["door"] = None
                    if alive and dist < 14:  # it can hear you in there
                        zb["aware"] = max(zb["aware"], now + 6)
                elif alive and dist < 1.5:
                    hp -= BITE
                    hurt_t = now
                    sfx("hurt")
                    if hp <= 0:
                        die()
            if zb["door"] is not None:
                tdx, tdz = zb["door"]["x"] - x, zb["door"]["z"] - z
            else:
                tdx, tdz = dx, dz
            zb["yaw"] += turn_towards(zb["yaw"], math.degrees(math.atan2(tdx, -tdz)), 120 * d)
            zb["moving"] = 0.0
            continue
        if aware and dist < 1.15 and zb["see"] and now - zb["attack"] > 1.7:  # a moment to recover between swipes
            zb["attack"], zb["hit_done"] = now, False
            sfx("zswipe", vol=0.7)
            continue
        if aware and zb["moving"] < 0.3 and now - zb["attack"] > 1.4:  # up against a shut door: bang on it
            dr = door_in_way(x, z)
            if dr is not None:
                zb["attack"], zb["hit_done"], zb["door"] = now, False, dr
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
                gx, gz = int(nx // 1), int(nz // 1)
                for gi in (gx - 1, gx, gx + 1):
                    for gj in (gz - 1, gz, gz + 1):
                        cell = grid.get(gi * 100000 + gj)
                        if cell is None:
                            continue
                        for o in cell:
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


def melee_update(d, was_locked):
    """Swinging a melee weapon: click to swing (the body turns to where you look), right mouse to square up."""
    global swing_t, swing_kind, swing_hit, body_yaw, squared
    now = t()
    m = MELEE.get(weapon) if weapon else None  # (pocketpy: None can't be looked up in a dict)
    swinging = swing_kind == weapon and now - swing_t < (m["time"] if m else 0)
    trigger = (was_locked and mouse_btnp(0)) or (DEBUG_FIRE and 1 < now < 1 + DEBUG_FIRE)
    if trigger and not swinging:
        if m is None:
            if was_locked and mouse_btnp(0):
                say("NO WEAPON IN YOUR HANDS")
        else:
            swing_t, swing_kind, swing_hit, swinging = now, weapon, False, True
            body_yaw = yaw  # round to face it at once, like firing from the hip
            sfx("swing", vol=0.7)
    squared = swinging or (m is not None and was_locked and mouse_btn(1))
    if squared:
        body_yaw += turn_towards(body_yaw, yaw, 720 * d)
    if swinging and not swing_hit and now - swing_t >= m["time"] * SWING_HIT:
        swing_hit = True
        melee_blow(m)


def melee_blow(m):
    """The swing reaches the front: hit the nearest zombies in its arc (not through walls), or the wall."""
    now = t()
    r = math.radians(body_yaw)
    fx, fz = math.sin(r), -math.cos(r)
    hits = []
    for zb in zombies:
        dx, dz = zb["x"] - px, zb["z"] - pz
        dist = math.sqrt(dx * dx + dz * dz)
        if dist > m["reach"] + ZOMBIE_R or abs(zb["y"] - py) > 1.0:
            continue
        off = abs((math.degrees(math.atan2(dx, -dz)) - body_yaw + 180) % 360 - 180)
        if dist > 0.6 and off > m["arc"] / 2:
            continue
        if not sees(px, py + 1.3, pz, zb["x"], zb["y"] + 1.3, zb["z"]):
            continue
        hits.append((dist, zb))
    hits.sort(key=lambda h: h[0])
    n = 0
    for dist, zb in hits:
        if n >= m["targets"]:
            break
        n += 1
        L = max(0.01, dist)
        dx, dz = (zb["x"] - px) / L, (zb["z"] - pz) / L
        crit = rnd() < m["crit"]
        burst("blood", zb["x"] - dx * 0.25, zb["y"] + (1.55 if crit else 1.3), zb["z"] - dz * 0.25)
        hurt_zombie(zb, m["dmg"], crit, dx, dz)
        if zb["hp"] > 0:  # still up: it reels back, out of any lunge it was in
            zb["stun"] = now + m["stagger"]
            zb["kx"], zb["kz"] = dx * m["push"], dz * m["push"]
            zb["attack"], zb["hit_done"] = -10.0, True
    if n:
        sfx(m["sound"])
        noise(px, pz, MELEE_HEARING, 8)  # a fight is not silent, but far quieter than a gunshot
        return
    o = struck(m["reach"] + 0.2)
    if o is not None:
        if o["kind"] == "window":
            break_window(o)
        else:
            sfx(m["sound"], vol=0.8)
            hurt_door(o, m["door"])
            noise(o["x"], o["z"], DOOR_HEARING, 8)
        return
    h = raycast(px, py + 1.3, pz, fx, 0, fz, m["reach"])
    if h and (h.body is None or not ragdoll_of(h.body)):
        sfx("hit_wall", vol=0.8)
        burst("impact", h.x, h.y, h.z, s=0.6)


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
    if not testing():
        save_delete()  # no going back to before you died


def restart():
    """Back to the start, with the starting kit and fresh zombies."""
    global px, py, pz, yaw, pitch, hp, dead_t, zombies, corpses, equip, kills, vy, map_open
    global inv_open, looting, held, swing_t, hunger, thirst, worn, char_mode, climb
    s = map_thing("player_start")
    if s:
        px, pz, yaw = s.x, s.z, s.yaw
    f = map_floor(px, pz, 0.5)
    py, vy, pitch = (f if f is not None else 0.0), 0.0, -8.0
    hp, dead_t, kills, map_open = 100.0, 0.0, 0, False
    hunger = thirst = 100.0
    inv_open, looting, held, char_mode = False, None, None, False
    for c in corpses:
        c["rag"].remove()
    zombies, corpses = [], []
    for c in containers:
        c["items"] = None
    for sk in sinks:
        sk["works"] = rnd() < SINK_WORKS
    equip, worn, swing_t = {}, {}, -10.0
    starting_kit()
    reset_doors()
    climb = None
    seed_horde()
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


def prompt_for(o):
    k = o["kind"]
    if k == "sink":
        return "E  USE SINK"
    if k == "window":
        return "E  CLIMB THROUGH"
    if k == "door":
        if o["state"] == "open":
            return "E  CLOSE DOOR"
        if o["known"] and o["locked"]:
            return "E  PRY OPEN" if weapon == "crowbar" else "LOCKED: BREAK IT OR PRY IT"
        return "E  OPEN DOOR"
    return "E  SEARCH " + CONTAINER_NAME[k]


def turn_towards(a, b, step):
    """How far to turn from angle a towards b (degrees), at most `step`."""
    diff = (b - a + 180) % 360 - 180
    return max(-step, min(step, diff))


def blocked(x, y, z):
    return map_blocked(x, y, z, RADIUS, HEIGHT)


# ---------------------------------------------------------------- saving
# The game saves itself every minute and when you leave it: you (where you are, health, hunger, thirst,
# clothes, everything you carry), every container's loot, the doors and windows, the bodies and their
# pockets, and the whole horde, awake and asleep. Dying deletes the save. With a save, the game opens on
# CONTINUE / NEW GAME.
SAVE_VERSION = 1
SAVE_EVERY = 60.0
title = False       # the CONTINUE / NEW GAME screen is up
new_ask = False     # N pressed once: press again to wipe the save
save_t = 0.0


def testing():
    return bool(DEBUG_SPAWN or DEBUG_WALK or DEBUG_FIRE or DEBUG_INV or DEBUG_MAP or DEBUG_LOOT or DEBUG_RAGDOLL
                or DEBUG_NEEDS or DEBUG_CHAR or DEBUG_KIT or DEBUG_ZOMBIES)


def save_game():
    global save_t
    save_t = t() + SAVE_EVERY
    if testing() or title or dead_t:
        return
    data = {
        "v": SAVE_VERSION,
        "player": (px, py, pz, yaw, pitch, hp, hunger, thirst, kills),
        "equip": equip, "hand": hand, "worn": worn, "skills": skill_lv,
        "containers": [c["items"] for c in containers],
        "sinks": [sk["works"] for sk in sinks],
        "doors": [(dr["state"], dr["locked"], dr["known"], dr["hp"]) for dr in doors],
        "windows": [wd["broken"] for wd in windows],
        "horde": (HX, HZ, HT),
        "zombies": [(zb["x"], zb["y"], zb["z"], zb["yaw"], zb["hp"], zb["model"], zb["items"]) for zb in zombies],
        "corpses": [(c["x"], c["y"], c["z"], c["yaw"], c["model"], c["items"]) for c in corpses],
    }
    save(data)


def load_game():
    """Puts the saved world back over the fresh one _init made. False if there's no usable save."""
    global px, py, pz, yaw, pitch, hp, hunger, thirst, kills, equip, hand, worn, skill_lv, zombies, corpses
    data = load()
    if data is None or data.get("v") != SAVE_VERSION:
        return False
    if len(data["containers"]) != len(containers) or len(data["doors"]) != len(doors) or len(data["windows"]) != len(windows):
        return False  # the map has been rebuilt since: this save doesn't fit it
    px, py, pz, yaw, pitch, hp, hunger, thirst, kills = data["player"]
    equip, hand, worn, skill_lv = data["equip"], data["hand"], data["worn"], data["skills"]
    for c, items in zip(containers, data["containers"]):
        c["items"] = items
    for sk, works in zip(sinks, data["sinks"]):
        sk["works"] = works
    for dr, st in zip(doors, data["doors"]):
        set_door(dr, st[0])
        dr["locked"], dr["known"], dr["hp"] = st[1], st[2], st[3]
    for wd, broken in zip(windows, data["windows"]):
        wd["broken"] = broken
        map_show(wd["glass"], not broken)
    HX.clear()
    HZ.clear()
    HT.clear()
    hx, hz, ht = data["horde"]
    HX.extend(hx)
    HZ.extend(hz)
    HT.extend(ht)
    zombies = []
    for x, y, z, zyaw, zhp, model, items in data["zombies"]:
        near = nav_near(x, z, 10)
        if not near:
            continue
        spawn_zombie(near[0][1])
        zb = zombies[-1]
        zb["x"], zb["y"], zb["z"], zb["yaw"], zb["hp"], zb["model"], zb["items"] = x, y, z, zyaw, zhp, model, items
        zb["last_x"], zb["last_z"] = x, z
    for c in corpses:
        c["rag"].remove()
    corpses = []
    for x, y, z, cyaw, model, items in data["corpses"]:
        # lying where it fell: the end of the death animation, then the ragdoll settles it
        rag = ragdoll(model, x, y, z, ry=cyaw, anim="die", t=anim_length(model, "die"), mass=70, stiff=RAG_STIFF)
        corpses.append({"x": x, "y": y, "z": z, "yaw": cyaw, "model": model, "t": t(), "kind": "body", "items": items,
                        "rag": rag})
    return True


def _quit():
    save_game()


def update_title():
    """CONTINUE (click / Enter) or NEW GAME (N twice)."""
    global title, new_ask
    if keyp("n"):
        if new_ask:
            save_delete()
            title = False
            mouse_lock()
        new_ask = True
    elif mouse_btnp(0) or keyp("enter") or keyp("space"):
        title = False
        if load_game():
            populate(True)
        else:
            say("THE SAVE COULDN'T BE READ")
        mouse_lock()


def draw_title():
    rect(0, 0, 320, 240, 0x90000000)
    rect(60, 80, 200, 74, 0xd0101010)
    rect(60, 80, 200, 1, 0xe04040)
    text_mid("OUTBREAK", 90, 0xe04040)
    if int(t() * 2) % 2 == 0:
        text_mid("CLICK TO CONTINUE", 114, 0xffffff)
    if new_ask:
        text_mid("PRESS N AGAIN: START OVER", 134, 0xe06050)
    else:
        text_mid("N  NEW GAME", 134, 0xb0a8a0)


def _update():
    global px, py, pz, yaw, pitch, vy, fps_avg, body_yaw, speed, anim_t, moving_back, weapon, aiming
    global reload_end, aim_hold, kick_back, gun_pitch, populate_t, nearby, nearby_t, where, where_t, hand, squared
    global swing_t, char_mode
    d = dt()
    w = equip.get(hand)
    weapon = w["kind"] if w else None
    if d > 0:
        fps_avg += (1 / d - fps_avg) * 0.05

    if title:
        update_title()
        return
    if t() >= save_t:
        save_game()
    if dead_t:  # dead: wait a moment, then any click starts again
        speed = 0.0
        update_zombies(d)
        if t() - dead_t > 2 and (mouse_btnp(0) or keyp("r") or keyp("space")):
            restart()
        return
    update_zombies(d)
    update_needs(d)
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
        elif nearby and nearby["kind"] == "sink" and not inv_open and not map_open:
            use_sink(nearby)
        elif nearby and nearby["kind"] == "door" and not inv_open and not map_open:
            use_door(nearby)
        elif nearby and nearby["kind"] == "window" and not inv_open and not map_open and not climb:
            start_climb(nearby)
        elif nearby and not inv_open and not map_open:
            open_search(nearby)
    if keyp("tab") or keyp("i"):
        if map_open:
            toggle_map()
        if inv_open and char_mode:  # from the character screen to the plain inventory
            char_mode = False
        else:
            toggle_inventory()
    if keyp("c") and not dead_t:
        if map_open:
            toggle_map()
        toggle_character()
    if map_open:  # reading the map: you stand still, the zombies don't
        map_update()
        aiming = squared = False
        speed = 0.0
        return
    if inv_open:  # the game carries on, but you're busy with your bag
        inventory_update()
        aiming = squared = False
        speed = 0.0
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

    if climb:
        climb_update()
        aiming = squared = False
        speed = 0.0
        return

    for slot, k in SLOT_KEY.items():
        if keyp(k) and hand != slot:
            if equip.get(slot):
                hand, reload_end, swing_t = slot, 0.0, -10.0
                w = equip[slot]
                weapon = w["kind"]
                sfx("reload", vol=0.3)
            else:
                say("NOTHING IN SLOT " + k + " (TAB)")
    if weapon and weapon in GUNS:
        gun_update(d, was_locked, w)
    else:
        aiming = False
        melee_update(d, was_locked)

    fx, fz = forward()
    rx, rz = -fz, fx
    mx = mz = 0.0
    if btn(2) or t() < DEBUG_WALK: mx += fx; mz += fz
    if btn(3): mx -= fx; mz -= fz
    if btn(1): mx += rx; mz += rz
    if btn(0): mx -= rx; mz -= rz
    L = math.sqrt(mx * mx + mz * mz)
    running = key("shift") and not squared
    want = 0.0
    if L > 0:
        want = WALK * (0.6 if squared else 1) if not running else RUN
        sp = want * d / L
        ox, oz = px, pz
        nx = px + mx * sp
        if not blocked(nx, py, pz):
            px = nx
        nz = pz + mz * sp
        if not blocked(px, py, nz):
            pz = nz
        want = min(want, math.sqrt((px - ox) ** 2 + (pz - oz) ** 2) / d) if d > 0 else 0
        moving_back = squared and (mx * fx + mz * fz) < -0.1
        if not squared:  # turn the body towards where we're walking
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


def gun_update(d, was_locked, w):
    """A gun in your hands: reloading, aiming (right mouse) and firing."""
    global reload_end, aiming, body_yaw, gun_pitch, aim_hold, squared
    g = GUNS[weapon]
    reloading = t() < reload_end
    internal = "internal" in g
    if reload_end and not reloading:
        if internal:  # a round in; on to the next while there's room and rounds
            load_round(w)
            sfx("shell", vol=0.5)
            if room_in(w["mag"]) > 0 and ammo_in_bag(weapon)[2] > 0:
                reload_end = t() + g["load"]
                reloading = True
            else:
                reload_end = 0.0
        else:  # reload finished: swap in the fullest magazine from the bag
            swap_mag(w)
            reload_end = 0.0
    if keyp("r") and not reloading:
        if internal:
            if room_in(w["mag"]) == 0:
                say("IT'S FULL")
            elif ammo_in_bag(weapon)[2] > 0:
                reload_end = t() + g["load"]
                sfx("reload", vol=0.6)
            else:
                say("NO " + ITEMS[AMMO_FOR[g["cal"]]]["name"])
        elif best_mag(w):
            reload_end = t() + g["reload"]
            sfx("reload")
        else:
            say("LOAD A MAG IN YOUR BAG (TAB)" if ammo_in_bag(weapon)[2] else "NO " + g["cal"].upper() + " MAGS")

    debug_fire = DEBUG_FIRE and 1 < t() < 1 + DEBUG_FIRE
    trigger = (was_locked and (mouse_btn(0) if g["auto"] else mouse_btnp(0))) or debug_fire
    if trigger and internal and reloading and w["mag"]["rounds"] > 0:  # stop loading to shoot
        reload_end = 0.0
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
    squared = aiming
    if can_fire:
        aim_hold = t() + 0.6
        fire(g)


def update_needs(d):
    """Hunger and thirst run down; empty ones cost health."""
    global hunger, thirst, hp
    run = speed > 4.5
    h0, t0 = hunger, thirst
    hunger = max(0.0, hunger - HUNGER_RATE * (1.3 if run else 1) * d)
    thirst = max(0.0, thirst - THIRST_RATE * (1.6 if run else 1) * d)
    for was, now, s_ in ((h0, hunger, "HUNGRY"), (t0, thirst, "THIRSTY")):
        if was >= 25 > now:
            say("YOU'RE " + s_)
        elif was > 0 >= now:
            say("YOU'RE " + ("STARVING" if s_ == "HUNGRY" else "DEHYDRATED"))
    loss = STARVE * d * ((hunger <= 0) + (thirst <= 0))
    if loss > 0:
        hp -= loss
        if hp <= 0:
            die()


# ---- the hunger / thirst rings over the health bar ----
RING_R = 8.5                # the ring's outer radius; it's 2 pixels thick
ring_px = []                # (dx, dy, angle clockwise from the top, 0..1) for each pixel of the ring
DROP = ("...#...", "...#...", "..###..", "..###..", ".##o##.", ".#o###.", ".#####.", "..###..")
APPLE = (".....l...", "....sll..", "..##s##..", ".#######.", ".#o######", ".#o######", ".#######.", ".#######.",
         "..##.##..")
ICON_COLORS = {"o": 0xffffff, "s": 0x6a4a2a, "l": 0x60b040}  # shine, stem, leaf; "#" is the icon's own colour


def ring_pixels():
    n = int(RING_R * 2)
    c = RING_R
    for py_ in range(n):
        for px_ in range(n):
            dx, dy = px_ + 0.5 - c, py_ + 0.5 - c
            r = math.sqrt(dx * dx + dy * dy)
            if RING_R - 2.2 <= r <= RING_R:
                ring_px.append((px_, py_, (math.degrees(math.atan2(dx, -dy)) % 360) / 360))


def need_color(v):
    return 0x60c050 if v > 50 else (0xe09030 if v > 25 else 0xd83a30)


def draw_need(x, y, v, icon, col):
    """A ring at (x, y) (top left) that empties as v (0..100) runs down, with a small picture inside."""
    if not ring_px:
        ring_pixels()
    n = int(RING_R * 2)
    rect(x + 2, y + 2, n - 4, n - 4, 0x90000000)
    rect(x + 4, y + 1, n - 8, n - 2, 0x90000000)
    rect(x + 1, y + 4, n - 2, n - 8, 0x90000000)
    f = v / 100
    c = need_color(v)
    if v <= 10 and int(t() * 3) % 2:  # nearly empty: it blinks
        c = 0x701810
    for px_, py_, a in ring_px:
        rect(x + px_, y + py_, 1, 1, c if a < f else 0x80404040)
    ih, iw = len(icon), len(icon[0])
    ox, oy = x + (n - iw) // 2, y + (n - ih) // 2
    for j in range(ih):
        row = icon[j]
        for i in range(iw):
            ch = row[i]
            if ch != ".":
                rect(ox + i, oy + j, 1, 1, ICON_COLORS.get(ch, col))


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
    w = equip.get(hand)
    kind = w["kind"] if w else None
    upper, upper_t, pose = None, 0, None
    if kind and kind in GUNS:
        upper = ("aim_" if aiming else "carry_") + GUNS[kind]["hold"]
        if aiming:  # bend at the hips to point the gun where the camera looks
            pose = {"torso": (gun_pitch, 0, 0), "head": (-gun_pitch * 0.25, 0, 0)}
    elif kind:
        st = t() - swing_t
        if swing_kind == kind and st < MELEE[kind]["time"]:
            upper, upper_t = "swing_melee", st / MELEE[kind]["time"] * SWING_LEN
        else:
            upper = "carry_melee"
    att = {}
    if kind:
        att["hand_r"] = kind
    for slot in WEAR_SLOTS:  # what you're wearing: a model on each group it covers
        it = worn.get(slot)
        if it:
            parts = ITEMS[it["kind"]]["parts"]
            for g in parts:
                if g not in att:
                    att[g] = []
                att[g].append(it["kind"] + "_" + g)
    for g in list(att.keys()):  # one model: just its name (a list is only needed for layers)
        if g != "hand_r" and len(att[g]) == 1:
            att[g] = att[g][0]
    model("survivor", px, py, pz, ry=body_yaw, anim=legs, t=t_legs, layer=upper, layer_t=upper_t, pose=pose,
          attach=att)


def _draw():
    if inv_open and char_mode and not dead_t:  # the character screen: just you, from the front
        char_camera()
        draw_player()
    else:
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
    if title:
        draw_title()
        return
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
    w = equip.get(hand)
    kind = w["kind"] if w else None
    g = GUNS.get(kind) if kind else None
    in_gun = 0
    if g:
        m = w["mag"]
        in_gun = m["rounds"] if m else 0
        spare, mags, loose = ammo_in_bag(kind)
        if "internal" in g:
            ammo = ITEMS[kind]["name"] + "  " + str(in_gun) + " | " + str(loose) + " LOOSE"
        else:
            ammo = ITEMS[kind]["name"] + "  " + (str(in_gun) if m else "--") + " | " + str(mags) + " MAG" + ("" if mags == 1 else "S")
        text(ammo, 4, 228, 0xd0c8a0 if in_gun else 0xe06050)
    else:
        text(ITEMS[kind]["name"] if kind else "UNARMED", 4, 228, 0xd0c8a0)
    # hunger and thirst over the health bar
    draw_need(4, 200, thirst, DROP, 0x60a8e8)
    draw_need(24, 200, hunger, APPLE, 0xd8433a)
    # health
    rect(4, 219, 62, 6, 0x80000000)
    w = int(60 * max(0, hp) / 100)
    rect(5, 220, w, 4, 0x60b050 if hp > 50 else (0xd0b040 if hp > 25 else 0xd04030))
    text("KILLS " + str(kills), 260, 228, 0xb0a8a0)
    draw_compass()
    if t() < reload_end:
        text_mid("RELOADING", 150, 0xd0c8a0)
    elif g and in_gun == 0 and (ammo_in_bag(kind)[2] if "internal" in g else best_mag(w)):
        text_mid("R TO RELOAD", 150, 0xe06050)
    if t() < note_t:
        text_mid(note, 164, 0xe06050)
    if nearby and not dead_t:
        s = prompt_for(nearby)
        rect(160 - len(s) * 7 // 2 - 3, 181, len(s) * 7 + 6, 13, 0x90000000)
        text_mid(s, 182, 0xe0dccc)
    if not mouse_locked():
        text_mid("click to look around", 116, 0xffffff)
    elif not g:  # melee: just a dot
        rect(159, 119, 2, 2, 0xffffff)
    else:
        # crosshair: four ticks that spread with the gun's inaccuracy
        gap = 3 + int((g["spread"][0 if mouse_btn(1) else 1] + (1.5 if speed > 0.5 else 0)) * 2)
        for ox, oy, w, h in ((-gap - 4, 0, 4, 1), (gap + 1, 0, 4, 1), (0, -gap - 4, 1, 4), (0, gap + 1, 1, 4)):
            rect(160 + ox, 120 + oy, w, h, 0xffffff)
