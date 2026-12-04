# OUTBREAK - a zombie survival game set around Bloor St W & Kipling Ave, Etobicoke.
# Map data (c) OpenStreetMap contributors, ODbL. The map is built by tools/outbreak/build_map.py.
#
# Click to grab the mouse, WASD to move, Shift to run, right mouse to aim, left mouse to shoot, R to reload,
# 1/2 pistol/rifle, Tab for the inventory, Esc to quit.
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
ITEMS = {
    "mag_pistol": {"name": "PISTOL MAG", "w": 1, "h": 1, "cap": 12, "gun": "pistol"},
    "mag_rifle": {"name": "RIFLE MAG", "w": 1, "h": 2, "cap": 30, "gun": "rifle"},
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


DEBUG_SPAWN = None  # (x, z, yaw) to start somewhere else while testing
DEBUG_WALK = 0      # seconds to walk forward by itself at the start (testing)
DEBUG_FIRE = 0      # seconds to hold the trigger by itself, starting at 1 s (testing)
DEBUG_INV = False   # start with the inventory open (testing)


def _init():
    global px, py, pz, yaw, GX0, GZ0, GNX, GNZ
    s = map_thing("player_start")
    if s:
        px, pz, yaw = s.x, s.z, s.yaw
    if DEBUG_SPAWN:
        px, pz, yaw = DEBUG_SPAWN
    f = map_floor(px, pz, 0.5)  # the ground floor, not the roof
    py = f if f is not None else 0.0
    # starting kit: a magazine in each gun and a few spares
    loaded["pistol"] = new_item("mag_pistol")
    loaded["rifle"] = new_item("mag_rifle")
    for kind, rounds in (("mag_pistol", 12), ("mag_pistol", 12), ("mag_pistol", 7), ("mag_rifle", 30), ("mag_rifle", 18)):
        it = new_item(kind, rounds)
        spot = find_spot(item_size(it))
        if spot:
            it["x"], it["y"] = spot
            pack.append(it)
    if DEBUG_INV:
        toggle_inventory()
    g = map_thing("ground")
    if g:
        GX0, GZ0, GNX, GNZ = g.x, g.z, int(g.yaw), int(g.pitch)


def forward():
    r = math.radians(yaw)
    return math.sin(r), -math.cos(r)


# ---------------------------------------------------------------- inventory
def new_item(kind, rounds=None):
    d = ITEMS[kind]
    return {"kind": kind, "x": 0, "y": 0, "rot": False, "rounds": d.get("cap", 0) if rounds is None else rounds}


def item_size(it):
    d = ITEMS[it["kind"]]
    return (d["h"], d["w"]) if it["rot"] else (d["w"], d["h"])


def fits(x, y, size, ignore=None):
    w, h = size
    if x < 0 or y < 0 or x + w > PACK_W or y + h > PACK_H:
        return False
    for o in pack:
        if o is ignore:
            continue
        ow, oh = item_size(o)
        if x < o["x"] + ow and o["x"] < x + w and y < o["y"] + oh and o["y"] < y + h:
            return False
    return True


def find_spot(size):
    for y in range(PACK_H):
        for x in range(PACK_W):
            if fits(x, y, size):
                return x, y
    return None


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
    global inv_open, held, reload_end
    inv_open = not inv_open
    reload_end = 0.0
    if inv_open:
        mouse_lock(False)
    else:
        if held:
            put_back(held)
            held = None
        mouse_lock()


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


def item_under(mx, my):
    for it in pack:
        w, h = item_size(it)
        if inside(mx, my, (PACK_X + it["x"] * CELL, PACK_Y + it["y"] * CELL, w * CELL, h * CELL)):
            return it
    return None


def put_back(h):
    it = h["item"]
    if h["from"] == "pack":
        it["x"], it["y"], it["rot"] = h["ox"], h["oy"], h["orot"]
        pack.append(it)
    else:
        loaded[h["from"]] = it


def inventory_update():
    global held
    mx, my = mouse_x(), mouse_y()
    if held is None and mouse_btnp(0):
        it = item_under(mx, my)
        if it:
            pack.remove(it)
            held = {"item": it, "from": "pack", "ox": it["x"], "oy": it["y"], "orot": it["rot"],
                    "gx": int((mx - PACK_X) // CELL) - it["x"], "gy": int((my - PACK_Y) // CELL) - it["y"]}
        else:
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
        gx, gy = cell_at(mx, my)
        x, y = gx - held["gx"], gy - held["gy"]
        gun = ITEMS[it["kind"]].get("gun")
        if fits(x, y, item_size(it)):
            it["x"], it["y"] = x, y
            pack.append(it)
        elif gun and inside(mx, my, mag_cell(gun)):  # into the gun, swapping out what was in it
            old = loaded.get(gun)
            loaded[gun] = it
            it["rot"] = False
            if old:
                if held["from"] == "pack":  # the old one takes the new one's place
                    old["x"], old["y"], old["rot"] = held["ox"], held["oy"], held["orot"]
                    pack.append(old)
                else:
                    loaded[held["from"]] = old
        else:
            put_back(held)
            if inside(mx, my, (PACK_X, PACK_Y, PACK_W * CELL, PACK_H * CELL)):
                say("NO ROOM THERE")
        held = None


def cell_at(mx, my):
    return int((mx - PACK_X) // CELL), int((my - PACK_Y) // CELL)


def draw_item(it, x, y, w, h):
    """Little pictures made of rectangles, drawn into a w x h pixel box. Rotated items lie on their side."""
    kind, rot = it["kind"], it["rot"]
    lw, lh = (h, w) if rot else (w, h)  # the box as if it weren't rotated

    def r(x0, y0, w0, h0, c):
        if rot:
            rect(x + y0, y + lw - x0 - w0, h0, w0, c)
        else:
            rect(x + x0, y + y0, w0, h0, c)

    d = ITEMS[kind]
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


def draw_inventory():
    rect(0, 0, 320, 240, 0xc0080a0e)
    mx, my = mouse_x(), mouse_y()
    text("INVENTORY", 4, 4, 0xd0c8a0)
    hover = None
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
    # the backpack grid
    text("BACKPACK", PACK_X, 42, 0x8a9098)
    for gy in range(PACK_H):
        for gx in range(PACK_W):
            box(PACK_X + gx * CELL, PACK_Y + gy * CELL, CELL, CELL, 0x15171c, 0x262a32)
    if held:  # where it would land
        it = held["item"]
        gx, gy = cell_at(mx, my)
        x, y = gx - held["gx"], gy - held["gy"]
        w, h = item_size(it)
        if inside(mx, my, (PACK_X, PACK_Y, PACK_W * CELL, PACK_H * CELL)):
            ok = fits(x, y, (w, h))
            for j in range(h):
                for i in range(w):
                    if 0 <= x + i < PACK_W and 0 <= y + j < PACK_H:
                        rect(PACK_X + (x + i) * CELL + 1, PACK_Y + (y + j) * CELL + 1, CELL - 2, CELL - 2,
                             0x2e4a2e if ok else 0x4a2424)
    for it in pack:
        w, h = item_size(it)
        x, y = PACK_X + it["x"] * CELL, PACK_Y + it["y"] * CELL
        box(x + 1, y + 1, w * CELL - 2, h * CELL - 2, 0x22252c, 0x3a3e48)
        draw_item(it, x + 1, y + 1, w * CELL - 2, h * CELL - 2)
        if held is None and inside(mx, my, (x, y, w * CELL, h * CELL)):
            hover = it
    # the item in your hand follows the mouse
    if held:
        it = held["item"]
        w, h = item_size(it)
        x, y = mx - held["gx"] * CELL - CELL // 2, my - held["gy"] * CELL - CELL // 2
        box(x, y, w * CELL, h * CELL, 0x2a2e36, 0xd0c8a0)
        draw_item(it, x, y, w * CELL, h * CELL)
        hover = it
    if hover:
        d = ITEMS[hover["kind"]]
        s = d["name"]
        if "cap" in d:
            s += "  " + str(hover["rounds"]) + "/" + str(d["cap"])
        text(s, 14, 176, 0xe0dccc)
    if t() < note_t:
        text_mid(note, 192, 0xe06050)
    text("DRAG move   R turn   TAB close", 4, 212, 0x6a7078)
    text("drop a mag on a gun to load it", 4, 226, 0x6a7078)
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
    if h:
        hx, hy, hz, n = h.x, h.y, h.z, (h.nx, h.ny, h.nz)
    if vy_ < 0 and my > 0:  # the street picture at y = 0
        k = -my / vy_
        if k <= 1.001 and (not h or k * dist < h.dist):
            hx, hy, hz, n = mx + vx * k, 0.0, mz + vz * k, (0, 1, 0)
    sfx(g["sound"])
    sfx(g["sound"] + "_boom", vol=0.8)
    sfx("shell", vol=0.35)
    burst("muzzle", mx, my, mz, yaw=body_yaw)
    tracers.append([mx, my, mz, hx, hy, hz, t(), n])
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
        x0, y0, z0, x1, y1, z1, t0, n = tr
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        L = max(0.01, math.sqrt(dx * dx + dy * dy + dz * dz))
        head = (now - t0) * BULLET_SPEED + 1.0  # how far the bullet has got
        if head >= L and n is not None:  # arrived: knock dust off whatever it hit
            burst("impact", x1, y1, z1, s=0.8)
            burst("spark", x1, y1, z1)
            add_hole(x1, y1, z1, n)
            tr[7] = None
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


def turn_towards(a, b, step):
    """How far to turn from angle a towards b (degrees), at most `step`."""
    diff = (b - a + 180) % 360 - 180
    return max(-step, min(step, diff))


def blocked(x, y, z):
    return map_blocked(x, y, z, RADIUS, HEIGHT)


def _update():
    global px, py, pz, yaw, pitch, vy, fps_avg, body_yaw, speed, anim_t, moving_back, weapon, aiming
    global reload_end, aim_hold, kick_back, gun_pitch
    d = dt()
    if d > 0:
        fps_avg += (1 / d - fps_avg) * 0.05

    if keyp("tab") or keyp("i"):
        toggle_inventory()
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
            say("NO " + ("PISTOL" if weapon == "pistol" else "RIFLE") + " MAGS")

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
    draw_player()
    draw_shots()

    if inv_open:
        draw_inventory()
        return
    text("FPS " + str(int(fps_avg)), 4, 4, 0xffffff)
    text(str(int(px)) + ", " + str(int(pz)), 4, 17, 0xb0b8c0)
    g = GUNS[weapon]
    m = loaded.get(weapon)
    in_gun = m["rounds"] if m else 0
    spare, mags = ammo_in_bag(weapon)
    ammo = weapon.upper() + "  " + (str(in_gun) if m else "--") + " | " + str(mags) + " MAG" + ("" if mags == 1 else "S")
    text(ammo, 4, 228, 0xd0c8a0 if in_gun else 0xe06050)
    if t() < reload_end:
        text_mid("RELOADING", 150, 0xd0c8a0)
    elif in_gun == 0 and best_mag(weapon):
        text_mid("R TO RELOAD", 150, 0xe06050)
    if t() < note_t:
        text_mid(note, 164, 0xe06050)
    if not mouse_locked():
        text_mid("click to look around", 116, 0xffffff)
    else:
        # crosshair: four ticks that spread with the gun's inaccuracy
        gap = 3 + int((g["spread"][0 if mouse_btn(1) else 1] + (1.5 if speed > 0.5 else 0)) * 2)
        for ox, oy, w, h in ((-gap - 4, 0, 4, 1), (gap + 1, 0, 4, 1), (0, -gap - 4, 1, 4), (0, gap + 1, 1, 4)):
            rect(160 + ox, 120 + oy, w, h, 0xffffff)
