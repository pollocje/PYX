# CLOTHES NINJA
import math
from pyx_ui import ui_verb_flash
from pyx_score import endurance_score, fmt_detail
from pyx_char import draw_person

class Obj:
    pass

g = Obj()
g.best = 0

ARENA_X = 8.4
ARENA_Z_MIN = -5.6
ARENA_Z_MAX = 6.0

RACK_COLORS = [
    0xe65c8a, 0x3b9ae1, 0xf0b43a,
    0x45c486, 0xe86446, 0x9b6ee6,
    0x33b8b0, 0xeb8434, 0x5c7be6,
]

WAYPOINTS = [
    (-7.3, -2.8),  # 0: left-back by checkout
    (-7.3,  0.5),  # 1: left-mid
    (-7.3,  4.4),  # 2: left-front
    (-3.3, -4.5),  # 3: back-left aisle
    (-3.4, -1.4),  # 4: mid-left aisle
    (-3.3,  0.6),  # 5: left-center aisle
    (-3.4,  2.7),  # 6: front-left-mid
    (-3.5,  5.1),  # 7: front-left walkway
    (-0.1, -4.5),  # 8: back-center aisle
    ( 0.1, -1.8),  # 9: center-back
    (-1.6,  2.1),  # 10: center-front-left
    ( 0.5,  3.9),  # 11: center entrance aisle
    ( 0.2,  5.3),  # 12: entrance mat
    ( 2.8, -3.2),  # 13: in front of booth 1
    ( 5.7, -3.2),  # 14: in front of booth 2
    ( 2.6,  0.4),  # 15: center-right aisle
    ( 4.2,  1.8),  # 16: right-mid junction
    ( 4.3,  5.0),  # 17: front-right aisle
    ( 7.4, -2.5),  # 18: right-back wall
    ( 7.4,  1.4),  # 19: right-mid wall
    ( 7.4,  4.9),  # 20: right-front corner
]

def hypot(a, b):
    return math.sqrt(a * a + b * b)

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)

def angle_diff(a, b):
    d = (a - b) % (math.pi * 2.0)
    if d > math.pi:
        d -= math.pi * 2.0
    return d

def ctext(s, y, col, small=False):
    cw = 4 if small else 7
    x = int(160 - len(s) * cw * 0.5)
    text(s, x + 1, y + 1, 0x080a10, small=small)
    text(s, x, y, col, small=small)

def ray_box(ox, oz, dx, dz, max_t, bx, bz, hx, hz):
    tmin = 0.0
    tmax = max_t
    if abs(dx) < 1e-6:
        if ox < bx - hx or ox > bx + hx:
            return None
    else:
        inv = 1.0 / dx
        t1 = (bx - hx - ox) * inv
        t2 = (bx + hx - ox) * inv
        if t1 > t2:
            t1, t2 = t2, t1
        if t1 > tmin:
            tmin = t1
        if t2 < tmax:
            tmax = t2
        if tmin > tmax:
            return None
    if abs(dz) < 1e-6:
        if oz < bz - hz or oz > bz + hz:
            return None
    else:
        inv = 1.0 / dz
        t1 = (bz - hz - oz) * inv
        t2 = (bz + hz - oz) * inv
        if t1 > t2:
            t1, t2 = t2, t1
        if t1 > tmin:
            tmin = t1
        if t2 < tmax:
            tmax = t2
        if tmin > tmax:
            return None
    return tmin

def ray_circle(ox, oz, dx, dz, max_t, cx, cz, r):
    fx = ox - cx
    fz = oz - cz
    b = 2.0 * (fx * dx + fz * dz)
    c = fx * fx + fz * fz - r * r
    if c <= 0.0:
        return 0.0
    disc = b * b - 4.0 * c
    if disc < 0.0:
        return None
    t1 = (-b - math.sqrt(disc)) * 0.5
    if 0.0 <= t1 <= max_t:
        return t1
    return None

def ray_hit_obstacles(ox, oz, dx, dz, max_dist, pad=0.0):
    best_t = max_dist
    # Clip rays to store perimeter walls/windows
    if dx > 1e-6:
        t_wall = (8.65 - pad - ox) / dx
        if 0.0 <= t_wall < best_t:
            best_t = t_wall
    elif dx < -1e-6:
        t_wall = (-8.65 + pad - ox) / dx
        if 0.0 <= t_wall < best_t:
            best_t = t_wall
    if dz > 1e-6:
        t_wall = (6.15 - pad - oz) / dz
        if 0.0 <= t_wall < best_t:
            best_t = t_wall
    elif dz < -1e-6:
        t_wall = (-5.95 + pad - oz) / dz
        if 0.0 <= t_wall < best_t:
            best_t = t_wall
    for r in g.racks:
        if r.kind == "round":
            hit = ray_circle(ox, oz, dx, dz, best_t, r.x, r.z, r.r * 0.88 + pad)
        else:
            hit = ray_box(ox, oz, dx, dz, best_t, r.x, r.z, r.hx * 0.94 + pad, r.hz * 0.94 + pad)
        if hit is not None and hit < best_t:
            best_t = hit
    for pr in g.props:
        if pr.blocks_los or pad > 0.0:
            hit = ray_box(ox, oz, dx, dz, best_t, pr.x, pr.z, pr.hx + pad, pr.hz + pad)
            if hit is not None and hit < best_t:
                best_t = hit
    return best_t

def cast_vision_ray(ox, oz, ang, max_dist):
    dx = math.cos(ang)
    dz = math.sin(ang)
    return ray_hit_obstacles(ox, oz, dx, dz, max_dist, pad=0.0)

def has_los(ox, oz, tx, tz):
    vx = tx - ox
    vz = tz - oz
    dist = hypot(vx, vz)
    if dist < 1e-5:
        return True
    dx = vx / dist
    dz = vz / dist
    hit = ray_hit_obstacles(ox, oz, dx, dz, dist, pad=0.0)
    return hit >= dist - 0.06

def segment_clear(ax, az, bx, bz, margin=0.30):
    vx = bx - ax
    vz = bz - az
    dist = hypot(vx, vz)
    if dist < 1e-4:
        return True
    dx = vx / dist
    dz = vz / dist
    hit = ray_hit_obstacles(ax, az, dx, dz, dist, pad=margin)
    return hit >= dist - 0.02

def make_rack(idx, kind, x, z, col, col2, hx=1.05, hz=0.62, radius=1.08, orient="h"):
    r = Obj()
    r.idx = idx
    r.kind = kind  # "round", "rect", "booth"
    r.x = x
    r.z = z
    r.col = col
    r.col2 = col2
    r.hx = hx
    r.hz = hz
    r.r = radius
    r.hide_r = radius - 0.16
    r.orient = orient
    r.sway = 0.0
    r.checked_t = -10.0
    return r

def make_prop(kind, x, z, hx, hz, h, col, col2, blocks_los):
    pr = Obj()
    pr.kind = kind  # "counter", "table", "mannequin"
    pr.x = x
    pr.z = z
    pr.hx = hx
    pr.hz = hz
    pr.h = h
    pr.col = col
    pr.col2 = col2
    pr.blocks_los = blocks_los
    return pr

def init_store():
    g.racks = [
        # 3 Circular carousel racks
        make_rack(0, "round",  0.0,  0.4, 0xf25c78, 0xffd166, radius=1.10),
        make_rack(1, "round", -5.2,  2.6, 0x3b9ae1, 0x6ce5e8, radius=1.06),
        make_rack(2, "round",  5.2, -0.4, 0x45c486, 0x9ef0b8, radius=1.06),
        # 4 Rectangular racks (mixed horizontal & vertical)
        make_rack(3, "rect",  -5.2, -1.4, 0xeb8434, 0xf7b267, hx=1.08, hz=0.60, orient="h"),
        make_rack(4, "rect",  -1.8, -2.9, 0x9b6ee6, 0xc7a8ff, hx=0.60, hz=1.08, orient="v"),
        make_rack(5, "rect",   2.6,  3.6, 0xe65c8a, 0xff9ebb, hx=0.60, hz=1.08, orient="v"),
        make_rack(6, "rect",   5.9,  3.4, 0x33b8b0, 0x8be9e1, hx=1.08, hz=0.60, orient="h"),
        # 2 Changing-room booths along back-right wall
        make_rack(7, "booth",  2.8, -4.85, 0xd9487b, 0xf4a261, hx=0.88, hz=0.72, orient="h"),
        make_rack(8, "booth",  5.7, -4.85, 0x3b9ae1, 0x72efdd, hx=0.88, hz=0.72, orient="h"),
    ]
    g.props = [
        make_prop("counter",   -6.5, -4.7, 1.55, 0.68, 1.05, 0x735743, 0xe8dfd3, True),
        make_prop("table",     -1.6,  3.9, 0.92, 0.52, 0.72, 0x8c684e, 0xf2e9dc, False),
        make_prop("mannequin",  2.1, -1.6, 0.50, 0.50, 1.55, 0xe8e2d8, 0xff5964, True),
    ]
    # Build collision-free waypoint adjacency list
    n = len(WAYPOINTS)
    g.wp_adj = [[] for _ in range(n)]
    for i in range(n):
        xi, zi = WAYPOINTS[i]
        for j in range(i + 1, n):
            xj, zj = WAYPOINTS[j]
            d = hypot(xj - xi, zj - zi)
            if d <= 4.7 and segment_clear(xi, zi, xj, zj, margin=0.26):
                g.wp_adj[i].append((j, d))
                g.wp_adj[j].append((i, d))

def nearest_wp(x, z):
    best_i = 0
    best_d = 1e9
    for i in range(len(WAYPOINTS)):
        wx, wz = WAYPOINTS[i]
        d = hypot(wx - x, wz - z)
        if segment_clear(x, z, wx, wz, margin=0.18):
            d -= 0.4  # prefer directly reachable waypoint
        if d < best_d:
            best_d = d
            best_i = i
    return best_i

def find_wp_path(sx, sz, tx, tz):
    if segment_clear(sx, sz, tx, tz, margin=0.26):
        return [(tx, tz)]
    start_wp = nearest_wp(sx, sz)
    goal_wp = nearest_wp(tx, tz)
    n = len(WAYPOINTS)
    dist = [1e9] * n
    prev = [-1] * n
    used = [False] * n
    dist[start_wp] = 0.0
    for _ in range(n):
        u = -1
        best = 1e9
        for i in range(n):
            if not used[i] and dist[i] < best:
                best = dist[i]
                u = i
        if u < 0 or u == goal_wp:
            break
        used[u] = True
        for v, w in g.wp_adj[u]:
            nd = dist[u] + w
            if nd < dist[v]:
                dist[v] = nd
                prev[v] = u
    pts = []
    cur = goal_wp
    while cur != -1:
        pts.append(WAYPOINTS[cur])
        if cur == start_wp:
            break
        cur = prev[cur]
    pts.reverse()
    pts.append((tx, tz))
    return pts

def rack_peek_spots(r):
    if r.kind == "round":
        rad = r.r + 0.44
        return [
            (r.x, r.z - rad, math.pi * 0.5),
            (r.x, r.z + rad, -math.pi * 0.5),
            (r.x - rad, r.z, 0.0),
            (r.x + rad, r.z, math.pi),
        ]
    elif r.kind == "booth":
        return [
            (r.x, r.z + r.hz + 0.46, -math.pi * 0.5),
        ]
    elif r.orient == "v":
        return [
            (r.x - r.hx - 0.46, r.z, 0.0),
            (r.x + r.hx + 0.46, r.z, math.pi),
            (r.x, r.z - r.hz - 0.42, math.pi * 0.5),
            (r.x, r.z + r.hz + 0.42, -math.pi * 0.5),
        ]
    return [
        (r.x, r.z - r.hz - 0.46, math.pi * 0.5),
        (r.x, r.z + r.hz + 0.46, -math.pi * 0.5),
        (r.x - r.hx - 0.42, r.z, 0.0),
        (r.x + r.hx + 0.42, r.z, math.pi),
    ]

def make_parent(name, role, x, z, shirt_col, pants_col, hair_col, ring_col, spd_mul=1.0):
    p = Obj()
    p.name = name
    p.role = role  # "mom", "dad", "clerk"
    p.x = x
    p.z = z
    p.yaw = -math.pi * 0.5
    p.shirt_col = shirt_col
    p.pants_col = pants_col
    p.hair_col = hair_col
    p.ring_col = ring_col
    p.spd_mul = spd_mul
    p.state = "patrol"  # patrol, investigate, peek, scan
    p.target_rack = 0
    p.peek_x = x
    p.peek_z = z
    p.peek_yaw = -math.pi * 0.5
    p.path = []
    p.state_t = 0.0
    p.scan_dir = 1.0
    p.rack_had_kid = False
    p.step_phase = 0.0
    p.rays = []
    return p

def pick_next_rack(p, prefer_idx=-1):
    if prefer_idx >= 0:
        r_idx = prefer_idx
    else:
        other_targets = [op.target_rack for op in g.parents if op is not p]
        cands = []
        for i in range(len(g.racks)):
            if i != p.target_rack and i not in other_targets:
                if g.event_kind == "sweep" and g.racks[i].kind in ("round", "booth"):
                    cands.append(i)
                    cands.append(i)  # double weight during sweep
                else:
                    cands.append(i)
        if not cands:
            cands = [i for i in range(len(g.racks)) if i != p.target_rack]
        r_idx = cands[int(rnd(len(cands))) % len(cands)]
    p.target_rack = r_idx
    r = g.racks[r_idx]
    spots = rack_peek_spots(r)
    best_s = spots[0]
    best_d = 1e9
    for sp in spots:
        d = hypot(sp[0] - p.x, sp[1] - p.z)
        if d < best_d:
            best_d = d
            best_s = sp
    p.peek_x = best_s[0]
    p.peek_z = best_s[1]
    p.peek_yaw = best_s[2]
    p.path = find_wp_path(p.x, p.z, p.peek_x, p.peek_z)

def add_pulse(x, z, max_r, col):
    pl = Obj()
    pl.x = x
    pl.z = z
    pl.r = 0.28
    pl.max_r = max_r
    pl.col = col
    pl.life = 0.65
    pl.max_life = 0.65
    g.pulses.append(pl)

def set_banner(msg, col=0xffe066, dur=2.0):
    g.banner = msg
    g.banner_col = col
    g.banner_t = dur

def alert_parents_at(x, z, hear_radius, msg=None, col=0xffa844):
    closest_rack = 0
    best_d = 1e9
    for r in g.racks:
        d = hypot(r.x - x, r.z - z)
        if d < best_d:
            best_d = d
            closest_rack = r.idx
    add_pulse(x, z, min(hear_radius, 4.8), col)
    heard = False
    for p in g.parents:
        d = hypot(p.x - x, p.z - z)
        if d <= hear_radius:
            if p.state != "peek":
                p.state = "investigate"
                p.state_t = 0.0
                pick_next_rack(p, closest_rack)
            heard = True
    if heard and msg:
        set_banner(msg, col, 1.7)

def start_run():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "play"
    g.submitted = False
    g.score = 0
    g.bonus_pts = 0
    g.timer = 0.0
    g.close_calls = 0
    g.switches = 0
    g.clerk_spawned = False
    g.event_kind = ""
    g.event_t = 0.0
    g.next_event_t = 18.0
    g.banner = ""
    g.banner_col = 0xffffff
    g.banner_t = 0.0
    g.catch_reason = ""
    g.catch_t = 0.0
    g.catcher = None

    init_store()
    # Start player tucked safely inside the central circular rack (clear of center pole)
    g.px = 0.0
    g.pz = 0.92
    g.pyaw = 0.0
    g.hide_rack = 0
    g.last_rack = 0
    g.giggle = 0.0
    g.giggle_cd = 0.0
    g.dash_t = 0.0
    g.dash_cd = 0.0
    g.dash_vx = 0.0
    g.dash_vz = 0.0
    g.step_noise_cd = 1.0
    g.dodge_cd = 0.0
    g.creeping = False
    g.moving = False
    g.walk_phase = 0.0

    # Start with Mom & Dad in opposite far corners so player has room to plan their first move
    mom = make_parent("MOM", "mom", -7.0, -3.2, 0xe63973, 0x252a40, 0x5c3317, 0xff75a0, 1.0)
    dad = make_parent("DAD", "dad",  7.0,  4.2, 0x2a7fb8, 0xc9b082, 0x38261c, 0x64c8ff, 1.05)
    pick_next_rack(mom, 3)
    pick_next_rack(dad, 6)
    g.parents = [mom, dad]

    g.pulses = []
    set_banner("MOM & DAD ARE HUNTING! SWITCH RACKS OFTEN!", 0x7ef5a8, 2.8)

def end_run(score, detail):
    g.state = "over"
    g.over_t = t()
    g.score = endurance_score(score, 1000.0)
    if g.score > g.best:
        g.best = g.score
    if not g.submitted:
        g.submitted = True
        challenge_submit(g.score, fmt_detail(detail))

def trigger_caught(p, reason):
    if g.state != "play":
        return
    sfx("caught", 0.9)
    g.state = "caught_anim"
    g.catch_t = 0.85
    g.catcher = p
    g.catch_reason = reason
    g.score = int(g.timer * 10.0) + g.bonus_pts
    set_banner(reason, 0xff5252, 2.0)

def _init():
    psx(1, 1)
    g.over_t = 0.0
    g.verb_t = 0.0
    g.moving = False
    if challenge_mode():
        start_run()
        g.state = "verb"
        g.verb_t = 0.0
    else:
        g.state = "title"
        g.submitted = False
        g.score = 0
        g.bonus_pts = 0
        g.timer = 0.0
        g.close_calls = 0
        g.switches = 0
        g.clerk_spawned = False
        g.event_kind = ""
        g.event_t = 0.0
        g.next_event_t = 18.0
        g.banner = ""
        g.banner_col = 0xffffff
        g.banner_t = 0.0
        g.catch_reason = ""
        g.catch_t = 0.0
        g.catcher = None
        init_store()
        g.px = 0.0
        g.pz = 0.92
        g.pyaw = 0.0
        g.hide_rack = 0
        g.last_rack = 0
        g.giggle = 0.0
        g.giggle_cd = 0.0
        g.dash_t = 0.0
        g.dash_cd = 0.0
        g.dash_vx = 0.0
        g.dash_vz = 0.0
        g.step_noise_cd = 1.0
        g.dodge_cd = 0.0
        g.creeping = False
        g.walk_phase = 0.0
        mom = make_parent("MOM", "mom", -7.0, -3.2, 0xe63973, 0x252a40, 0x5c3317, 0xff75a0, 1.0)
        dad = make_parent("DAD", "dad",  7.0,  4.2, 0x2a7fb8, 0xc9b082, 0x38261c, 0x64c8ff, 1.05)
        pick_next_rack(mom, 1)
        pick_next_rack(dad, 2)
        g.parents = [mom, dad]
        g.pulses = []

def update_parent_rays(p):
    p.rays = []
    fov = 0.78  # ~45 deg half-angle
    n = 15
    for i in range(n):
        frac = -1.0 + 2.0 * (i / (n - 1))
        ang = p.yaw + frac * fov
        dist = cast_vision_ray(p.x, p.z, ang, 5.8)
        p.rays.append((ang, dist, False))
    for side in (-1.0, 1.0):
        ang = p.yaw + side * 1.12
        dist = cast_vision_ray(p.x, p.z, ang, 2.1)
        p.rays.append((ang, dist, True))

def move_parent_toward(p, tx, tz, spd, d):
    dx = tx - p.x
    dz = tz - p.z
    dist = hypot(dx, dz)
    if dist < 0.08:
        p.x = tx
        p.z = tz
        return True
    vx = dx / dist
    vz = dz / dist
    step = min(dist, spd * d)
    p.x += vx * step
    p.z += vz * step
    target_yaw = math.atan2(vz, vx)
    p.yaw += angle_diff(target_yaw, p.yaw) * min(1.0, d * 11.0)
    p.step_phase += d * spd * 3.4
    return False

def update_parent(p, d, demo=False):
    rush_mul = 1.20 if g.event_kind == "rush" else 1.0
    base_spd = (2.15 + min(g.timer * 0.025, 1.55)) * p.spd_mul * rush_mul
    spd = base_spd * (1.25 if p.state == "investigate" else 1.0)

    if p.state == "peek":
        p.state_t += d
        p.yaw += angle_diff(p.peek_yaw, p.yaw) * min(1.0, d * 16.0)
        if not demo and g.hide_rack == p.target_rack:
            p.rack_had_kid = True
        if p.state_t >= 0.62:
            g.racks[p.target_rack].checked_t = g.timer
            g.racks[p.target_rack].sway = 0.40
            if not demo and g.hide_rack == p.target_rack:
                trigger_caught(p, p.name + " CAUGHT YOU IN THE RACK!")
                return
            if not demo and p.rack_had_kid:
                g.close_calls += 1
                g.bonus_pts += 100
                sfx("tag", 0.75)
                set_banner("CLOSE CALL! +100", 0x7ef5a8, 1.6)
            p.rack_had_kid = False
            p.state = "scan"
            p.state_t = 0.0
            p.scan_dir = 1.0 if rnd(2) < 1.0 else -1.0
    elif p.state == "scan":
        p.state_t += d
        p.yaw += p.scan_dir * d * 2.8
        if p.state_t >= 0.34:
            p.state = "patrol"
            pick_next_rack(p)
    else:
        if not p.path:
            p.path = [(p.peek_x, p.peek_z)]
        nx, nz = p.path[0]
        if move_parent_toward(p, nx, nz, spd, d):
            p.path.pop(0)
            if not p.path:
                p.state = "peek"
                p.state_t = 0.0
                p.rack_had_kid = (not demo) and (g.hide_rack == p.target_rack)
                if not demo:
                    sfx("alert", 0.7)

    update_parent_rays(p)

    # Direct sight check when player is outside a hiding spot
    if not demo and g.hide_rack < 0 and g.state == "play":
        vx = g.px - p.x
        vz = g.pz - p.z
        dist = hypot(vx, vz)
        if dist < 5.8:
            ang = math.atan2(vz, vx)
            ad = abs(angle_diff(ang, p.yaw))
            spotted = (dist < 5.65 and ad < 0.76) or (dist < 2.05 and ad < 1.12)
            if spotted and has_los(p.x, p.z, g.px, g.pz):
                trigger_caught(p, p.name + " SPOTTED YOU!")

def resolve_aabb(px, pz, rad, bx, bz, hx, hz):
    cx = clamp(px, bx - hx, bx + hx)
    cz = clamp(pz, bz - hz, bz + hz)
    dx = px - cx
    dz = pz - cz
    d = hypot(dx, dz)
    if d < rad:
        if d > 1e-4:
            push = rad - d
            return px + (dx / d) * push, pz + (dz / d) * push, True
        # Inside box: push out along shallowest axis
        ox = hx + rad - abs(px - bx)
        oz = hz + rad - abs(pz - bz)
        if ox < oz:
            return px + (ox if px >= bx else -ox), pz, True
        return px, pz + (oz if pz >= bz else -oz), True
    return px, pz, False

def update_player(d):
    mx = 0.0
    mz = 0.0
    if btn(0):
        mx -= 1.0
    if btn(1):
        mx += 1.0
    if btn(2):
        mz -= 1.0
    if btn(3):
        mz += 1.0
    mag = hypot(mx, mz)
    if mag > 0.0:
        mx /= mag
        mz /= mag

    g.creeping = key("shift") or btn(5)
    if g.dash_cd > 0.0:
        g.dash_cd = max(0.0, g.dash_cd - d)
    if g.dodge_cd > 0.0:
        g.dodge_cd = max(0.0, g.dodge_cd - d)

    if (btnp(4) or keyp("space")) and g.dash_cd <= 0.0 and g.dash_t <= 0.0:
        dx, dz = mx, mz
        if mag <= 0.0:
            dx = math.cos(g.pyaw)
            dz = math.sin(g.pyaw)
        g.dash_t = 0.17
        g.dash_cd = 0.85
        g.dash_vx = dx * 10.2
        g.dash_vz = dz * 10.2
        g.pyaw = math.atan2(dz, dx)
        sfx("rustle", 0.8)
        alert_parents_at(g.px, g.pz, 5.8, "RUSTLE! PARENTS HEARD!", 0xffaa44)

    prev_hide = g.hide_rack
    g.moving = (mag > 0.0 or g.dash_t > 0.0)
    if g.dash_t > 0.0:
        g.dash_t = max(0.0, g.dash_t - d)
        g.px += g.dash_vx * d
        g.pz += g.dash_vz * d
        g.walk_phase += d * 18.0
    else:
        spd = 2.50 if g.creeping else 4.75
        g.px += mx * spd * d
        g.pz += mz * spd * d
        if mag > 0.0:
            g.pyaw = math.atan2(mz, mx)
            g.walk_phase += d * spd * 3.5

    g.px = clamp(g.px, -ARENA_X, ARENA_X)
    g.pz = clamp(g.pz, ARENA_Z_MIN, ARENA_Z_MAX)

    # Solid prop collision (display tables, checkout counter, mannequin)
    for pr in g.props:
        g.px, g.pz, _ = resolve_aabb(g.px, g.pz, 0.24, pr.x, pr.z, pr.hx, pr.hz)

    # Rack posts / center poles / booth walls collision
    bumped_rack = None
    for r in g.racks:
        if r.kind == "round":
            dx = g.px - r.x
            dz = g.pz - r.z
            dd = hypot(dx, dz)
            if dd < 0.24 and dd > 1e-4:
                push = 0.24 - dd
                g.px += (dx / dd) * push
                g.pz += (dz / dd) * push
                bumped_rack = r
        elif r.kind == "rect":
            if r.orient == "v":
                posts = [(r.x, r.z - r.hz), (r.x, r.z + r.hz)]
            else:
                posts = [(r.x - r.hx, r.z), (r.x + r.hx, r.z)]
            for post_x, post_z in posts:
                dx = g.px - post_x
                dz = g.pz - post_z
                dd = hypot(dx, dz)
                if dd < 0.24 and dd > 1e-4:
                    push = 0.24 - dd
                    g.px += (dx / dd) * push
                    g.pz += (dz / dd) * push
                    bumped_rack = r
        elif r.kind == "booth":
            # Left, right, back booth walls are solid; front (+Z) is curtained entrance
            g.px, g.pz, h1 = resolve_aabb(g.px, g.pz, 0.22, r.x - r.hx, r.z, 0.08, r.hz)
            g.px, g.pz, h2 = resolve_aabb(g.px, g.pz, 0.22, r.x + r.hx, r.z, 0.08, r.hz)
            g.px, g.pz, h3 = resolve_aabb(g.px, g.pz, 0.22, r.x, r.z - r.hz, r.hx, 0.08)
            if h1 or h2 or h3:
                bumped_rack = r

    if bumped_rack is not None and (g.dash_t > 0.0 or (mag > 0.0 and not g.creeping)):
        bumped_rack.sway = 0.45
        if g.step_noise_cd <= 0.0:
            g.step_noise_cd = 0.55
            sfx("rustle", 0.9)
            alert_parents_at(bumped_rack.x, bumped_rack.z, 5.8, "CLANK! BUMPED A RACK!", 0xff7b47)

    # Check if tucked inside any rack or changing booth
    g.hide_rack = -1
    for r in g.racks:
        if r.kind == "round":
            if hypot(g.px - r.x, g.pz - r.z) < r.hide_r:
                g.hide_rack = r.idx
                break
        else:
            if abs(g.px - r.x) < r.hx * 0.86 and abs(g.pz - r.z) < r.hz * 0.86:
                g.hide_rack = r.idx
                break

    # Entering / exiting hiding spots
    if g.hide_rack != prev_hide:
        if g.hide_rack >= 0:
            g.racks[g.hide_rack].sway = 0.36
            if g.hide_rack != g.last_rack:
                g.giggle = max(0.0, g.giggle * 0.35 - 0.15)
                g.last_rack = g.hide_rack
                g.switches += 1
                g.bonus_pts += 20
            if not g.creeping and g.dash_t <= 0.0:
                sfx("rustle", 0.45)
        elif prev_hide >= 0:
            g.racks[prev_hide].sway = 0.36
            if not g.creeping and g.dash_t <= 0.0:
                sfx("rustle", 0.5)

    # Narrow-escape bonus when running close past a parent without being seen
    if g.hide_rack < 0 and g.dodge_cd <= 0.0 and (g.dash_t > 0.0 or mag > 0.0):
        for p in g.parents:
            if hypot(p.x - g.px, p.z - g.pz) < 2.25:
                g.dodge_cd = 3.0
                g.close_calls += 1
                g.bonus_pts += 50
                sfx("tag", 0.6)
                set_banner("NARROW ESCAPE! +50", 0x7ef5a8, 1.3)
                break

    # Running footsteps noise near parents
    if g.step_noise_cd > 0.0:
        g.step_noise_cd = max(0.0, g.step_noise_cd - d)
    if g.hide_rack < 0 and mag > 0.0 and not g.creeping and g.dash_t <= 0.0:
        if g.step_noise_cd <= 0.0:
            g.step_noise_cd = 0.30
            for p in g.parents:
                if hypot(p.x - g.px, p.z - g.pz) < 2.8:
                    alert_parents_at(g.px, g.pz, 3.6, "FOOTSTEPS!", 0xffcf55)
                    break

    # Giggle meter logic
    if g.giggle_cd > 0.0:
        g.giggle_cd = max(0.0, g.giggle_cd - d)
    if g.hide_rack >= 0:
        near_danger = 0.0
        for p in g.parents:
            if hypot(p.x - g.px, p.z - g.pz) < 4.2:
                near_danger = 0.09
                break
        rate = 0.14 + min(g.timer * 0.0020, 0.09) + near_danger
        g.giggle += rate * d
        if g.giggle >= 1.0:
            g.giggle = 0.38
            g.giggle_cd = 0.8
            g.racks[g.hide_rack].sway = 0.52
            sfx("giggle", 0.95)
            alert_parents_at(g.px, g.pz, 22.0, "TEEHEE! PARENTS HEARD YOUR GIGGLE!", 0xff66aa)
    else:
        g.giggle = max(0.0, g.giggle - 0.42 * d)

def _update():
    d = min(dt(), 0.05)

    for r in g.racks:
        if r.sway > 0.0:
            r.sway = max(0.0, r.sway - d * 1.4)

    for i in range(len(g.pulses) - 1, -1, -1):
        pl = g.pulses[i]
        pl.life -= d
        prog = 1.0 - (pl.life / pl.max_life)
        pl.r = 0.28 + prog * pl.max_r
        if pl.life <= 0.0:
            g.pulses.pop(i)

    if g.banner_t > 0.0:
        g.banner_t = max(0.0, g.banner_t - d)

    if g.state == "title":
        for p in g.parents:
            update_parent(p, d, demo=True)
        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            start_run()
        return

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "play"
        return

    if g.state == "caught_anim":
        g.catch_t -= d
        if g.catch_t <= 0.0:
            detail = fmt_detail(f"{int(g.timer)}S {g.close_calls}DG {g.switches}SW")
            end_run(g.score, detail)
        return

    if g.state == "over":
        if not challenge_mode() and (t() - g.over_t > 0.55):
            if btnp(4) or keyp("r") or keyp("space") or keyp("enter") or mouse_btnp(0):
                start_run()
        return

    # Play state
    g.timer += d

    # Store Clerk joins at 32s for extra escalation & variety
    if not g.clerk_spawned and g.timer >= 32.0:
        g.clerk_spawned = True
        clerk = make_parent("CLERK", "clerk", 0.2, 5.4, 0x2a9d8f, 0x232938, 0xf4a261, 0xffe066, 1.12)
        pick_next_rack(clerk, 0)
        g.parents.append(clerk)
        sfx("alert", 0.95)
        set_banner("STORE CLERK JOINED THE SEARCH!", 0xffe066, 2.5)

    # Periodic PA announcements for variety
    if g.event_t > 0.0:
        g.event_t -= d
        if g.event_t <= 0.0:
            g.event_kind = ""
    elif g.timer >= g.next_event_t:
        g.next_event_t += 20.0
        g.event_t = 9.0
        if int(g.timer / 20.0) % 2 == 1:
            g.event_kind = "rush"
            set_banner("PA: FLASH SALE! PARENTS MOVE FASTER!", 0xff8a65, 2.4)
        else:
            g.event_kind = "sweep"
            set_banner("PA: ROUND RACK & FITTING ROOM SWEEP!", 0x72efdd, 2.4)
        sfx("alert", 0.75)

    update_player(d)
    for p in g.parents:
        if g.state != "play":
            break
        update_parent(p, d, demo=False)

    if g.state == "play":
        g.score = int(g.timer * 10.0) + g.bonus_pts

def draw_store():
    # Warm polished store floor
    plane(0, 0, 0, 18.2, 13.4, 0xdfd5c9, tex=True, uv=8)

    # Checkered aisle tiles (subtle alternating strips for crisp spatial reading)
    for ix in range(-7, 8, 2):
        for iz in range(-5, 6, 2):
            cube(ix * 1.0, 0.004, iz * 1.0, 0.96, 0.008, 0.96, 0xd4c8b8)

    # Colored department carpet islands under key zones
    cube(0.0,  0.009,  0.4,  3.1, 0.014, 3.1, 0xc3d4df)   # Center circular rack rug
    cube(-5.2, 0.009,  2.6,  2.7, 0.014, 2.7, 0xd9c6d6)   # Left circular rack rug
    cube(5.2,  0.009, -0.4,  2.7, 0.014, 2.7, 0xc4dfd0)   # Right circular rack rug
    cube(4.25, 0.009, -4.6,  5.6, 0.014, 2.2, 0xd6c3b3)   # Fitting rooms carpet

    # Entrance welcome mat
    cube(0.2, 0.015, 5.85, 3.4, 0.03, 1.05, 0x2f4363)
    cube(0.2, 0.020, 5.85, 2.9, 0.03, 0.75, 0x4f6d96)

    # Back, left, right walls + baseboard trim
    cube(0, 1.35, -6.25, 18.4, 2.7, 0.4, 0xdcd2c6)
    cube(0, 0.14, -6.04, 18.0, 0.28, 0.06, 0x6e6258)
    cube(-8.9, 1.35, 0, 0.4, 2.7, 13.0, 0xd2c7ba)
    cube( 8.9, 1.35, 0, 0.4, 2.7, 13.0, 0xd2c7ba)

    # Storefront sign on back wall
    cube(-1.5, 2.1, -6.02, 5.4, 0.68, 0.12, 0x1e2538)
    cube(-1.5, 2.1, -5.94, 4.9, 0.44, 0.06, 0xffc845)
    # Fitting room header sign
    cube(4.25, 2.05, -6.02, 4.4, 0.52, 0.12, 0x26324a)
    cube(4.25, 2.05, -5.94, 3.9, 0.30, 0.06, 0x72efdd)

    # Front glass storefront dividers (leaving center entrance open)
    cube(-5.4, 0.35, 6.28, 6.8, 0.70, 0.22, 0x628bb3)
    cube( 5.6, 0.35, 6.28, 6.4, 0.70, 0.22, 0x628bb3)

    # Solid store props
    for pr in g.props:
        if pr.kind == "counter":
            # Checkout counter with register & shopping bags
            cube(pr.x, 0.46, pr.z, pr.hx * 2.0, 0.92, pr.hz * 2.0, pr.col)
            cube(pr.x, 0.96, pr.z, pr.hx * 2.06, 0.10, pr.hz * 2.12, pr.col2)
            # Cash register + monitor
            cube(pr.x + 0.5, 1.15, pr.z, 0.48, 0.28, 0.40, 0x2d3447)
            cube(pr.x + 0.5, 1.36, pr.z - 0.10, 0.36, 0.24, 0.08, 0x4cc9f0)
            # Shopping bags on counter
            cube(pr.x - 0.7, 1.14, pr.z + 0.1, 0.26, 0.26, 0.18, 0xf25c78)
            cube(pr.x - 1.0, 1.12, pr.z - 0.1, 0.24, 0.22, 0.18, 0xffd166)
        elif pr.kind == "table":
            # Display table with folded shirt stacks
            for sx in (-pr.hx + 0.14, pr.hx - 0.14):
                for sz in (-pr.hz + 0.14, pr.hz - 0.14):
                    cube(pr.x + sx, 0.32, pr.z + sz, 0.12, 0.64, 0.12, 0x5c4332)
            cube(pr.x, 0.68, pr.z, pr.hx * 2.0, 0.10, pr.hz * 2.0, pr.col2)
            # Folded colorful clothing piles on tabletop
            cube(pr.x - 0.48, 0.81, pr.z, 0.42, 0.16, 0.46, 0x3b9ae1)
            cube(pr.x - 0.48, 0.93, pr.z, 0.38, 0.08, 0.42, 0x72efdd)
            cube(pr.x + 0.04, 0.80, pr.z + 0.05, 0.42, 0.14, 0.44, 0xe65c8a)
            cube(pr.x + 0.52, 0.82, pr.z - 0.04, 0.40, 0.18, 0.42, 0xf4a261)
            # Small table sign
            cube(pr.x + 0.02, 1.04, pr.z - 0.28, 0.24, 0.24, 0.05, 0xffe066)
        elif pr.kind == "mannequin":
            # Tall mannequin display pedestal
            cyl(pr.x, 0.0, pr.z, 0.46, 0.42, pr.col)
            cyl(pr.x, 0.42, pr.z, 0.08, 0.42, 0x9aa4b2)
            cube(pr.x, 1.12, pr.z, 0.42, 0.56, 0.26, pr.col2, ry=0.35)
            sphere(pr.x, 1.54, pr.z, 0.15, 0xf4ede4)

def draw_round_rack(r, tm, is_kid_in, peeking):
    fcol = 0x55e68b if is_kid_in else (0xff5252 if peeking else 0xb7c4cf)
    # Circular base zone indicator
    cyl(r.x, 0.01, r.z, r.r + 0.04, 0.02, fcol)
    # Chrome center pole + top round hoop (12 ring segments)
    cyl(r.x, 0.0, r.z, 0.10, 1.48, 0xdce4ee)
    cyl(r.x, 0.03, r.z, 0.32, 0.04, 0xa8b4c4)
    segs = 12
    for i in range(segs):
        ang = i * (math.pi * 2.0 / segs)
        hx = r.x + math.cos(ang) * (r.r - 0.04)
        hz = r.z + math.sin(ang) * (r.r - 0.04)
        cube(hx, 1.39, hz, 0.58, 0.07, 0.07, 0xf0f4fa, ry=-ang + math.pi * 0.5)
    # Top price/size disc sign
    cyl(r.x, 1.48, r.z, 0.26, 0.12, r.col)

    # Ring of 10 hanging garments around the circular hoop
    num_g = 10
    for i in range(num_g):
        ang = i * (math.pi * 2.0 / num_g)
        sway_ang = math.sin(tm * 12.0 + i * 0.9) * r.sway * 0.35
        if is_kid_in:
            sway_ang += math.sin(tm * 5.0 + i) * 0.05
        gr = r.r - 0.06
        gx = r.x + math.cos(ang) * gr
        gz = r.z + math.sin(ang) * gr
        col = r.col if i % 2 == 0 else r.col2
        # Hanger + garment body oriented tangent to the circle
        ry = -ang + math.pi * 0.5
        cube(gx, 0.80, gz, 0.34, 0.94, 0.24, col, rx=sway_ang, ry=ry)
        cube(gx, 1.24, gz, 0.24, 0.14, 0.26, 0xf5f5f5, ry=ry)

def draw_rect_rack(r, tm, is_kid_in, peeking):
    fcol = 0x55e68b if is_kid_in else (0xff5252 if peeking else 0xc4b8aa)
    cube(r.x, 0.012, r.z, r.hx * 1.96, 0.02, r.hz * 1.96, fcol)
    if r.orient == "v":
        cyl(r.x, 0, r.z - r.hz + 0.06, 0.05, 1.40, 0xdce4ee)
        cyl(r.x, 0, r.z + r.hz - 0.06, 0.05, 1.40, 0xdce4ee)
        cube(r.x, 1.40, r.z, 0.08, 0.06, r.hz * 1.96, 0xe6edf5)
        cube(r.x, 1.50, r.z, 0.26, 0.14, 0.08, r.col)
        for i in range(5):
            oz = -0.72 + i * 0.36
            sway_ang = math.sin(tm * 12.0 + i * 1.1) * r.sway * 0.34
            if is_kid_in:
                sway_ang += math.sin(tm * 5.0 + i) * 0.05
            col = r.col if i % 2 == 0 else r.col2
            cube(r.x, 0.80, r.z + oz, 0.88, 0.94, 0.26, col, rz=sway_ang)
            cube(r.x, 1.24, r.z + oz, 0.62, 0.12, 0.20, 0xf2f4f8)
    else:
        cyl(r.x - r.hx + 0.06, 0, r.z, 0.05, 1.40, 0xdce4ee)
        cyl(r.x + r.hx - 0.06, 0, r.z, 0.05, 1.40, 0xdce4ee)
        cube(r.x, 1.40, r.z, r.hx * 1.96, 0.06, 0.08, 0xe6edf5)
        cube(r.x, 1.50, r.z, 0.08, 0.14, 0.26, r.col)
        for i in range(5):
            ox = -0.72 + i * 0.36
            sway_ang = math.sin(tm * 12.0 + i * 1.1) * r.sway * 0.34
            if is_kid_in:
                sway_ang += math.sin(tm * 5.0 + i) * 0.05
            col = r.col if i % 2 == 0 else r.col2
            cube(r.x + ox, 0.80, r.z, 0.26, 0.94, 0.88, col, rx=sway_ang)
            cube(r.x + ox, 1.24, r.z, 0.20, 0.12, 0.62, 0xf2f4f8)

def draw_booth(r, tm, is_kid_in, peeking):
    fcol = 0x55e68b if is_kid_in else (0xff5252 if peeking else 0xc8b4a0)
    cube(r.x, 0.012, r.z, r.hx * 1.96, 0.02, r.hz * 1.96, fcol)
    # Wooden booth walls (left, right, back)
    cube(r.x - r.hx, 0.82, r.z, 0.12, 1.64, r.hz * 2.0, 0x876750)
    cube(r.x + r.hx, 0.82, r.z, 0.12, 1.64, r.hz * 2.0, 0x876750)
    cube(r.x, 0.82, r.z - r.hz, r.hx * 2.0, 1.64, 0.12, 0x7a5c47)
    # Front curtain rod
    cube(r.x, 1.58, r.z + r.hz, r.hx * 2.0, 0.06, 0.06, 0xe2eaf2)
    # Pleated front curtains
    for i in range(4):
        ox = -0.54 + i * 0.36
        sway_ang = math.sin(tm * 11.0 + i * 1.2) * r.sway * 0.35
        if is_kid_in:
            sway_ang += math.sin(tm * 4.5 + i) * 0.06
        col = r.col if i % 2 == 0 else r.col2
        cube(r.x + ox, 0.84, r.z + r.hz, 0.32, 1.42, 0.14, col, rx=sway_ang)

def draw_racks():
    tm = t()
    for r in g.racks:
        is_kid_in = (g.state != "title" and g.hide_rack == r.idx)
        peeking = False
        for p in g.parents:
            if p.state == "peek" and p.target_rack == r.idx:
                peeking = True
                break
        if r.kind == "round":
            draw_round_rack(r, tm, is_kid_in, peeking)
        elif r.kind == "booth":
            draw_booth(r, tm, is_kid_in, peeking)
        else:
            draw_rect_rack(r, tm, is_kid_in, peeking)

def draw_kid():
    if g.state == "title":
        return
    crouch = 0.66 if g.hide_rack >= 0 else (0.78 if g.creeping else 1.0)
    sc = 0.62 * crouch
    x, z = g.px, g.pz
    yaw_deg = math.degrees(math.pi * 0.5 - g.pyaw)
    ry = -g.pyaw + math.pi * 0.5
    fx = math.cos(g.pyaw)
    fz = math.sin(g.pyaw)

    # Clear shadow / hiding ring on floor under kid
    ring_col = 0x55e68b if g.hide_rack >= 0 else 0xffe066
    cyl(x, 0.018, z, 0.30, 0.015, ring_col)

    walk_amp = 0.0 if (g.hide_rack >= 0 or not g.moving) else (0.70 if g.creeping else 1.05)
    expr = "shock" if (g.state == "caught_anim" or g.giggle > 0.82) else ("happy" if g.giggle > 0.55 else ("strain" if g.dash_t > 0.0 else "neutral"))
    draw_person(
        x, 0.02, z,
        yaw=yaw_deg,
        scale=sc,
        walk_t=g.walk_phase,
        walk_amp=walk_amp,
        expr=expr,
        skin=0xf6c9a2,
        hair=0x1b2234,
        hair_style="beanie",
        shirt=0xffb703,
        collar=0x00e5ff,
        pants=0x24468c,
        shoes=0xef476f,
        flush=0.45 if g.giggle > 0.72 else 0.0,
    )
    # Bright blue backpack & cyan ninja headband tail
    cube(x - fx * 0.16, 1.08 * sc, z - fz * 0.16, 0.26, 0.28 * crouch, 0.14, 0x3a86ff, ry=ry)
    cube(x - fx * 0.22, 1.68 * sc, z - fz * 0.22, 0.08, 0.05, 0.18, 0x00e5ff, ry=ry)

    # Giggle warning bubbles above kid (even visible above rack!)
    if g.giggle > 0.48:
        pulse = abs(math.sin(t() * 16.0))
        bcol = 0xff4d88 if g.giggle > 0.78 else 0xff9ec4
        sphere(x, 1.62 + pulse * 0.14, z, 0.09, bcol)
        if g.giggle > 0.78:
            sphere(x + 0.16, 1.76 + pulse * 0.12, z, 0.07, 0xff4d88)

def draw_parent(p):
    # Rich, readable glowing vision cone on the floor
    is_alert = (p.state == "peek" or p.state == "investigate")
    cone_col = 0xff4444 if p.state == "peek" else (0xff9f2e if is_alert else 0xf7e159)
    edge_col = 0xff7777 if p.state == "peek" else (0xffc25c if is_alert else 0xfff099)
    num_rays = len(p.rays)
    for idx in range(num_rays):
        ang, dist, is_side = p.rays[idx]
        dx = math.cos(ang)
        dz = math.sin(ang)
        steps = 3 if is_side else 8
        is_edge = (not is_side) and (idx == 0 or idx == 14)
        col = edge_col if is_edge else cone_col
        for s in range(1, steps + 1):
            d_pos = dist * (s / steps)
            if d_pos < 0.35:
                continue
            sz = 0.15 if is_side else (0.15 + s * 0.022)
            cube(p.x + dx * d_pos, 0.026, p.z + dz * d_pos, sz, 0.016, sz, col)

    # Role ring under feet
    cyl(p.x, 0.018, p.z, 0.36, 0.016, p.ring_col)

    yaw_deg = math.degrees(math.pi * 0.5 - p.yaw)
    ry = -p.yaw + math.pi * 0.5
    rx = -math.sin(p.yaw)
    rz = math.cos(p.yaw)
    walk_amp = 0.0 if p.state in ("peek", "scan") else 0.95

    if g.state == "caught_anim" and g.catcher is p:
        expr, flush = "angry", 0.75
    elif p.state == "peek":
        expr = "angry" if p.rack_had_kid else "shock"
        flush = 0.45
    elif p.state == "investigate":
        expr, flush = "shock", 0.25
    else:
        expr, flush = "neutral", 0.0

    if p.role == "mom":
        sc = 0.86
        draw_person(
            p.x, 0.02, p.z,
            yaw=yaw_deg, scale=sc, walk_t=p.step_phase, walk_amp=walk_amp,
            expr=expr, skin=0xf5c8a4, hair=p.hair_col, hair_style="tuft",
            shirt=p.shirt_col, collar=0xffd6e4, pants=p.pants_col, shoes=0x2a1c24,
            flush=flush,
        )
        # Handbag at right hip
        cube(p.x + rx * 0.28, 0.64, p.z + rz * 0.28, 0.12, 0.24, 0.22, 0xf4a261, ry=ry)
    elif p.role == "dad":
        sc = 0.95
        draw_person(
            p.x, 0.02, p.z,
            yaw=yaw_deg, scale=sc, walk_t=p.step_phase, walk_amp=walk_amp,
            expr=expr, skin=0xf2c29d, hair=p.hair_col, hair_style="pomp",
            shirt=p.shirt_col, collar=0xf0f4f8, pants=p.pants_col, shoes=0x3d2817,
            flush=flush, glasses=True, mustache=True,
        )
    else:
        sc = 0.90
        draw_person(
            p.x, 0.02, p.z,
            yaw=yaw_deg, scale=sc, walk_t=p.step_phase, walk_amp=walk_amp,
            expr=expr, skin=0xf4c6a0, hair=0xffe066, hair_style="cap",
            shirt=0xf4a261, collar=p.shirt_col, pants=p.pants_col, shoes=0x1e2026,
            flush=flush,
        )

    hy = sc * 1.66 + 0.16

    # Clear floating '!' or '?' alert icon above head
    if p.state == "peek":
        bob = abs(math.sin(t() * 18.0)) * 0.12
        cube(p.x, hy + 0.58 + bob, p.z, 0.14, 0.36, 0.14, 0xff2e43)
        sphere(p.x, hy + 0.30 + bob, p.z, 0.08, 0xff2e43)
    elif p.state == "investigate":
        bob = math.sin(t() * 10.0) * 0.06
        # '?' shape in bright amber
        cube(p.x, hy + 0.68 + bob, p.z, 0.24, 0.10, 0.10, 0xffb703)
        cube(p.x + 0.08, hy + 0.58 + bob, p.z, 0.10, 0.16, 0.10, 0xffb703)
        cube(p.x, hy + 0.48 + bob, p.z, 0.10, 0.14, 0.10, 0xffb703)
        sphere(p.x, hy + 0.32 + bob, p.z, 0.07, 0xffb703)

def draw_pulses():
    for pl in g.pulses:
        for i in range(14):
            ang = i * (math.pi * 2.0 / 14.0)
            px = pl.x + math.cos(ang) * pl.r
            pz = pl.z + math.sin(ang) * pl.r
            cube(px, 0.04, pz, 0.14, 0.03, 0.14, pl.col)

def draw_hud():
    # Top-left status box
    rect(4, 4, 134, 36, 0xa80b0e18)
    text(f"SCORE {g.score}", 9, 7, 0xffffff)
    text(f"BEST {g.best}  {int(g.timer)}s", 9, 20, 0x9bb0d0, small=True)
    if g.clerk_spawned:
        text("PATROL: MOM+DAD+CLERK", 9, 30, 0xffe066, small=True)
    else:
        text("PATROL: MOM + DAD", 9, 30, 0xff85a1, small=True)

    # Top-right Giggle & Dash box
    rect(192, 4, 124, 36, 0xa80b0e18)
    gcol = 0x55e68b if g.giggle < 0.55 else (0xffcf44 if g.giggle < 0.8 else 0xff4d6d)
    text("GIGGLE", 198, 8, 0xffffff, small=True)
    rect(234, 8, 76, 8, 0x303848)
    fill_w = int(clamp(g.giggle, 0.0, 1.0) * 74)
    if fill_w > 0:
        rect(235, 9, fill_w, 6, gcol)

    dash_rdy = g.dash_cd <= 0.0
    dcol = 0x62f2a6 if dash_rdy else 0x8090a8
    d_lbl = "DASH READY" if dash_rdy else "DASH COOL"
    text(d_lbl, 198, 21, dcol, small=True)
    hide_lbl = "HIDDEN" if g.hide_rack >= 0 else ("CREEP" if g.creeping else "RUNNING")
    hcol = 0x62f2a6 if g.hide_rack >= 0 else (0x7ec8ff if g.creeping else 0xffb703)
    text(hide_lbl, 266, 21, hcol, small=True)

    if g.banner_t > 0.0 and g.banner:
        rect(16, 44, 288, 14, 0xb80b0e18)
        ctext(g.banner, 47, g.banner_col, small=True)

    # Bottom controls strip
    if g.state == "play":
        rect(0, 224, 320, 16, 0xb0080a14)
        ctext("WASD:RUN  SHIFT:CREEP  SPACE:DASH  KEEP SWITCHING RACKS!", 228, 0xc8d4e8, small=True)

def _draw():
    cls(0x1e2536)
    light(0.30, -0.92, 0.28, 0.65)
    fog(0x1e2536, 26, 52)

    if g.state == "title":
        tm = t()
        cam(math.sin(tm * 0.32) * 4.2, 11.8, 10.8 + math.cos(tm * 0.32) * 1.4, 0, 0.4, 0.1, 50)
    elif g.state == "caught_anim" and g.catcher is not None:
        cam(g.catcher.x * 0.4, 9.5, g.catcher.z + 6.5, g.px, 0.5, g.pz, 45)
    else:
        cam(0, 14.8, 11.4, 0, 0, 0.25, 48)

    draw_store()
    draw_racks()
    draw_pulses()
    draw_kid()
    for p in g.parents:
        draw_parent(p)

    if g.state == "title":
        rect(28, 42, 264, 150, 0xaa090c16)
        ctext("CLOTHES NINJA", 54, 0xffe055)
        ctext("OUTRUN MOM & DAD IN THE STORE!", 78, 0xffffff, small=True)
        ctext("HIDE IN ROUND RACKS, RACKS & BOOTHS!", 92, 0x72efdd, small=True)
        ctext("STAYING IN ONE SPOT MAKES YOU GIGGLE!", 106, 0xff77aa, small=True)
        ctext("DODGE WHEN YOU SEE '!' ABOVE A PARENT!", 120, 0x7ef5a8, small=True)
        ctext("WASD: RUN   SHIFT: CREEP   SPACE: DASH", 140, 0xa8c4e8, small=True)
        ctext("PRESS SPACE OR CLICK TO START", 164, 0xffe055)
        return

    if g.state == "verb":
        ui_verb_flash("HIDE!", "DODGE MOM & DAD INSIDE RACKS!", g.verb_t / 0.9)
        return

    draw_hud()

    if g.state == "caught_anim":
        rect(70, 96, 180, 26, 0xc03a0808)
        ctext("BUSTED!", 103, 0xff5555)
    elif g.state == "over":
        rect(38, 52, 244, 134, 0xc80a0d18)
        ctext("BUSTED!", 64, 0xff5252)
        ctext(g.catch_reason, 84, 0xffb3b3, small=True)
        if not challenge_mode():
            ctext(f"SCORE: {g.score}   BEST: {g.best}", 104, 0xffe055)
        else:
            ctext(f"SCORE: {g.score}", 104, 0xffe055)
        ctext(f"TIME: {int(g.timer)}s   DODGES: {g.close_calls}   SWITCHES: {g.switches}", 124, 0xbcd0ea, small=True)
        if not challenge_mode():
            ctext("PRESS SPACE OR R TO PLAY AGAIN", 154, 0x7ef5a8)
