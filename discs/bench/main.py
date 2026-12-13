# BENCH
import math
from pyx_ui import ui_title, ui_verb_flash
from pyx_score import quick_score, fmt_detail

class Obj:
    pass

g = Obj()
g.best = 0

CHEEK_R = 0.34
CHEEK_SEP = 0.28
SEAT_Z = 0.10
MAX_SEAT_X = 2.75

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)

def lerp(a, b, f):
    return a + (b - a) * f

def hypot(a, b):
    return math.sqrt(a * a + b * b)

def ctext(s, y, col, small=False):
    cw = 4 if small else 7
    x = int(160 - len(s) * cw * 0.5)
    text(s, x + 1, y + 1, 0x080a10, small=small)
    text(s, x, y, col, small=small)

def rot_xz(lx, lz, yaw):
    c = math.cos(yaw)
    s = math.sin(yaw)
    return lx * c + lz * s, -lx * s + lz * c

def generate_bench(round_num):
    # Round 1 -> 3 increasingly dense cactus benches with readable sparse pockets
    counts = [72, 118, 168]
    pockets_n = [3, 2, 2]
    clusters_n = [3, 5, 7]
    pocket_r = [0.50, 0.44, 0.38]
    reject_p = [0.93, 0.88, 0.82]

    idx = clamp(round_num - 1, 0, 2)
    total = counts[idx]
    pr = pocket_r[idx]
    rp = reject_p[idx]

    pockets = []
    tries = 0
    while len(pockets) < pockets_n[idx] and tries < 60:
        tries += 1
        px = rnd(5.0) - 2.5
        ok = True
        for op in pockets:
            if abs(px - op) < 1.35:
                ok = False
                break
        if ok:
            pockets.append(px)
    if not pockets:
        pockets = [-1.4, 1.4]

    clusters = []
    for _ in range(clusters_n[idx]):
        for _t in range(25):
            cx = rnd(5.6) - 2.8
            cz = rnd(1.3) - 0.65
            near_p = False
            for px in pockets:
                if abs(cx - px) < pr + 0.45:
                    near_p = True
                    break
            if not near_p:
                clusters.append((cx, cz))
                break

    needles = []
    def add_needle(nx, nz):
        nx = clamp(nx, -3.18, 3.18)
        nz = clamp(nz, -0.84, 0.84)
        tx = (rnd(1.0) - 0.5) * 0.11
        tz = (rnd(1.0) - 0.5) * 0.11
        nh = 0.22 + rnd(0.16)
        col = 0xf8f6e4 if rnd(1.0) < 0.62 else 0xffe478
        needles.append([nx, nz, tx, tz, nh, col, False])

    # Dense trap clusters
    for cx, cz in clusters:
        n_cl = 9 + int(rnd(5))
        for _ in range(n_cl):
            if len(needles) >= total:
                break
            ox = (rnd(1.0) + rnd(1.0) - 1.0) * 0.42
            oz = (rnd(1.0) + rnd(1.0) - 1.0) * 0.38
            add_needle(cx + ox, cz + oz)

    # Remaining uneven field needles
    guard = 0
    while len(needles) < total and guard < 1200:
        guard += 1
        nx = rnd(6.3) - 3.15
        nz = rnd(1.68) - 0.84
        in_pocket = False
        for px in pockets:
            if hypot(nx - px, nz - SEAT_Z) < pr:
                in_pocket = True
                break
        if in_pocket and rnd(1.0) < rp:
            continue
        add_needle(nx, nz)

    g.needles = needles

def eval_hits(seat_x):
    lx = seat_x - CHEEK_SEP
    rx = seat_x + CHEEK_SEP
    hits = 0
    for nd in g.needles:
        nx = nd[0]
        nz = nd[1]
        if hypot(nx - lx, nz - SEAT_Z) <= CHEEK_R or hypot(nx - rx, nz - SEAT_Z) <= CHEEK_R:
            nd[6] = True
            hits += 1
        else:
            nd[6] = False
    return hits

def start_round(r):
    g.round = r
    g.seat_x = 0.0
    g.drop_y = 1.52
    g.hits = 0
    g.shown_hits = 0
    g.count_t = 0.0
    g.round_pts = 0
    g.shake = 0.0
    g.last_mx = mouse_x()
    generate_bench(r)

def start_run(skip_cut=False):
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.submitted = False
    g.score = 0
    g.round_hits = []
    g.cut_t = 0.0
    start_round(1)
    if skip_cut:
        g.state = "aim"
    else:
        g.state = "cutscene"

def end_run(score, detail):
    g.state = "over"
    g.over_t = t()
    g.score = quick_score(score / 3000.0)
    if g.score > g.best:
        g.best = g.score
    if not g.submitted:
        g.submitted = True
        challenge_submit(g.score, fmt_detail(detail))

def _init():
    psx(1, 1)
    g.state = "title"
    g.verb_t = 0.0
    g.over_t = 0.0
    g.submitted = False
    g.score = 0
    g.round = 1
    g.round_hits = []
    g.seat_x = 0.0
    g.drop_y = 1.52
    g.hits = 0
    g.shown_hits = 0
    g.count_t = 0.0
    g.round_pts = 0
    g.cut_t = 0.0
    g.shake = 0.0
    g.last_mx = mouse_x()
    seed_rnd(4219)
    generate_bench(1)
    if challenge_mode():
        start_run(True)
        g.state = "verb"
        g.verb_t = 0.0

def skip_cutscene():
    sfx("shift")
    g.state = "aim"
    g.last_mx = mouse_x()

def trigger_sit():
    g.hits = eval_hits(g.seat_x)
    g.round_pts = max(0, 1000 - g.hits * 45)
    g.state = "slam"
    g.slam_t = 0.0
    g.drop_y = 1.52

def advance_after_round():
    g.score += g.round_pts
    g.round_hits.append(g.hits)
    if g.round < 3:
        sfx("shift")
        start_round(g.round + 1)
        g.state = "aim"
    else:
        r1 = g.round_hits[0]
        r2 = g.round_hits[1]
        r3 = g.round_hits[2]
        tot = r1 + r2 + r3
        sfx("win")
        end_run(g.score, f"{tot} BARBS")

def _update():
    d = min(dt(), 0.05)
    g.shake = max(0.0, g.shake - d * 2.6)

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "aim"
        return

    if g.state == "title":
        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            sfx("shift")
            start_run(False)
        return

    if g.state == "cutscene":
        g.cut_t += d
        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter") or g.cut_t >= 4.25:
            skip_cutscene()
        return

    if g.state == "verb":
        cam(0.0, 3.35, 2.25, 0.0, -0.05, 0.05, fov=58)
        draw_desert_env()
        draw_bench(True, False)
        draw_guy(0.0, 1.52, SEAT_Z, yaw=math.pi, sit_blend=1.0, brow_furrow=0.5, show_mosaic=False)
        ui_verb_flash("SIT DOWN!", "AVOID THE CACTUS BARBS!", g.verb_t / 0.9, 0xffe860)
        return

    if g.state == "aim":
        move = 0.0
        if btn(0) or key("left") or key("a"):
            move -= 1.0
        if btn(1) or key("right") or key("d"):
            move += 1.0
        if move != 0.0:
            g.seat_x = clamp(g.seat_x + move * 3.1 * d, -MAX_SEAT_X, MAX_SEAT_X)

        mx = mouse_x()
        if abs(mx - g.last_mx) > 0.6:
            target_x = ((mx - 24.0) / 272.0) * (MAX_SEAT_X * 2.0) - MAX_SEAT_X
            g.seat_x = clamp(target_x, -MAX_SEAT_X, MAX_SEAT_X)
        g.last_mx = mx

        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            trigger_sit()
        return

    if g.state == "slam":
        g.slam_t += d
        f = clamp(g.slam_t / 0.20, 0.0, 1.0)
        g.drop_y = lerp(1.52, 0.26, f * f)
        if f >= 1.0:
            sfx("slam")
            g.shake = 0.35
            g.state = "count"
            g.count_t = 0.0
            g.shown_hits = 0
            g.yelped = False
        return

    if g.state == "count":
        g.count_t += d
        if not g.yelped and g.count_t >= 0.12:
            g.yelped = True
            if g.hits > 0:
                sfx("yelp")
            else:
                sfx("win")

        if g.shown_hits < g.hits:
            step_time = 0.11 if g.hits <= 12 else 0.06
            target_shown = min(g.hits, int((g.count_t - 0.22) / step_time) + 1) if g.count_t >= 0.22 else 0
            if target_shown > g.shown_hits:
                g.shown_hits = target_shown
                sfx("count")

        done_counting = (g.shown_hits >= g.hits) and (g.count_t >= 0.55)
        if (btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter")):
            if g.shown_hits < g.hits:
                g.shown_hits = g.hits
                g.count_t = 0.60
            elif done_counting:
                advance_after_round()
        return

    if g.state == "over":
        if not challenge_mode() and (t() - g.over_t) > 0.55:
            if btnp(4) or mouse_btnp(0) or keyp("r") or keyp("space") or keyp("enter"):
                sfx("shift")
                start_run(True)
        return

def draw_desert_env():
    # Ground & stone park pad
    plane(0, -1.0, 0, 54, 54, 0xd8b27c, False)
    cube(0, -0.97, 0.1, 8.8, 0.06, 4.0, 0x9b8e7a)
    # Distant background saguaro silhouettes
    sags = [(-9.5, -10.5, 3.6), (-3.8, -13.0, 4.2), (4.6, -11.5, 3.9), (10.2, -9.8, 3.3)]
    for sx, sz, sh in sags:
        cyl(sx, -1.0, sz, 0.26, sh, 0x2c6632)
        tube(sx, sh * 0.45 - 1.0, sz, sx - 0.65, sh * 0.52 - 1.0, sz, 0.16, 0x2c6632)
        tube(sx - 0.65, sh * 0.52 - 1.0, sz, sx - 0.65, sh * 0.80 - 1.0, sz, 0.15, 0x2c6632)
        tube(sx, sh * 0.55 - 1.0, sz, sx + 0.60, sh * 0.62 - 1.0, sz, 0.16, 0x2c6632)
        tube(sx + 0.60, sh * 0.62 - 1.0, sz, sx + 0.60, sh * 0.86 - 1.0, sz, 0.15, 0x2c6632)

def draw_bench(show_shadow=False, pulse_hits=False):
    # Legs
    for lx in (-2.85, 2.85):
        for lz in (-0.65, 0.65):
            cyl(lx, -0.96, lz, 0.16, 0.86, 0x275b2b)
    # Under-frame
    cube(0, -0.22, 0, 6.1, 0.10, 1.45, 0x234c26)

    # 4 ribbed cactus bench planks
    plank_zs = [-0.66, -0.22, 0.22, 0.66]
    for pz in plank_zs:
        cube(0, -0.10, pz, 6.8, 0.20, 0.36, 0x38883b)
        cube(0, 0.01, pz, 6.8, 0.04, 0.14, 0x4ca84c)
    # Cross ribs for cactus texture
    for rx in (-2.7, -1.8, -0.9, 0.0, 0.9, 1.8, 2.7):
        cube(rx, -0.02, 0, 0.06, 0.06, 1.66, 0x2c6e30)

    # Armrests on ends
    for ax in (-3.32, 3.32):
        cube(ax, 0.20, 0, 0.22, 0.44, 1.62, 0x307434)
        cube(ax, 0.44, 0, 0.28, 0.11, 1.72, 0x469846)

    # Projected butt outline / shadow on bench surface
    if show_shadow:
        for side in (-1.0, 1.0):
            cx = g.seat_x + side * CHEEK_SEP
            cyl(cx, 0.015, SEAT_Z, CHEEK_R, 0.012, 0x101812)
            # Crisp 12-segment yellow outline ring
            segs = 12
            for i in range(segs):
                a1 = (i / segs) * math.pi * 2.0
                a2 = ((i + 1) / segs) * math.pi * 2.0
                x1 = cx + math.cos(a1) * CHEEK_R
                z1 = SEAT_Z + math.sin(a1) * CHEEK_R
                x2 = cx + math.cos(a2) * CHEEK_R
                z2 = SEAT_Z + math.sin(a2) * CHEEK_R
                tube(x1, 0.032, z1, x2, 0.032, z2, 0.018, 0xfff078)

    # Cactus needles
    pulse = 0.5 + 0.5 * math.sin(t() * 14.0)
    shown_so_far = 0
    for nd in g.needles:
        nx, nz, tx, tz, nh, col, is_hit = nd
        if pulse_hits and is_hit:
            shown_so_far += 1
            if shown_so_far <= g.shown_hits:
                c_col = 0xff3838 if pulse > 0.4 else 0xffee55
                tube(nx, -0.01, nz, nx + tx * 1.4, nh + 0.24, nz + tz * 1.4, 0.034, c_col)
                sphere(nx + tx * 1.4, nh + 0.26, nz + tz * 1.4, 0.055, c_col)
                continue
        tube(nx, -0.01, nz, nx + tx, nh, nz + tz, 0.023, col)

def guy_pt(px, py, pz, yaw, lx, ly, lz):
    rx, rz = rot_xz(lx, lz, yaw)
    return px + rx, py + ly, pz + rz

def draw_guy_mosaic(px, py, pz, yaw, butt_y):
    tick = int(t() * 10.0)
    pal = [0xe8baa0, 0xc88d70, 0x8e6b5e, 0xf2d0b8, 0x6b534c]
    for r in range(3):
        for c_i in range(4):
            wx, wy, wz = guy_pt(px, py, pz, yaw, (c_i - 1.5) * 0.085, butt_y + 0.04 + (r - 1.0) * 0.085, 0.24)
            cube(wx, wy, wz, 0.08, 0.08, 0.04, pal[(r * 7 + c_i * 3 + tick) % 5], ry=-yaw)

def draw_guy_limbs(px, py, pz, yaw, butt_y, sit_blend, shrug, lean_z):
    skin = 0xf2be98
    skin_d = 0xd99e78
    for side in (-1.0, 1.0):
        hx, hy, hz = guy_pt(px, py, pz, yaw, side * 0.17, butt_y - 0.02, 0.02)
        if sit_blend < 0.1:
            fx, fy, fz = guy_pt(px, py, pz, yaw, side * 0.18, 0.0, 0.04)
            tube(hx, hy, hz, fx, fy, fz, 0.11, skin)
            fx, fy, fz = guy_pt(px, py, pz, yaw, side * 0.18, 0.04, 0.14)
            cube(fx, fy, fz, 0.14, 0.08, 0.24, skin_d, ry=-yaw)
        else:
            kx, ky, kz = guy_pt(px, py, pz, yaw, side * 0.24, butt_y - 0.26, 0.44)
            fx, fy, fz = guy_pt(px, py, pz, yaw, side * 0.24, butt_y - 0.72, 0.50)
            tube(hx, hy, hz, kx, ky, kz, 0.12, skin)
            tube(kx, ky, kz, fx, fy, fz, 0.10, skin_d)

        ax, ay, az = guy_pt(px, py, pz, yaw, side * 0.28, butt_y + 0.56 - sit_blend * 0.16 + shrug * 0.12, lean_z)
        ex, ey, ez = guy_pt(px, py, pz, yaw, side * (0.42 + shrug * 0.12), butt_y + 0.34 - sit_blend * 0.20 + shrug * 0.18, lean_z + 0.12)
        fx, fy, fz = guy_pt(px, py, pz, yaw, side * (0.36 + shrug * 0.16), butt_y + 0.14 - sit_blend * 0.10 + shrug * 0.32, lean_z + 0.24)
        tube(ax, ay, az, ex, ey, ez, 0.075, skin)
        tube(ex, ey, ez, fx, fy, fz, 0.068, skin)
        sphere(fx, fy, fz, 0.07, skin_d)

def draw_guy_head(px, py, pz, yaw, hy_base, lean_z, brow_furrow, mouth_open):
    hair = 0x3b2416
    x, y, z = guy_pt(px, py, pz, yaw, 0, hy_base, lean_z + 0.10)
    sphere(x, y, z, 0.24, 0xf2be98)
    x, y, z = guy_pt(px, py, pz, yaw, 0, hy_base + 0.08, lean_z + 0.05)
    sphere(x, y, z, 0.22, hair)
    x, y, z = guy_pt(px, py, pz, yaw, 0, hy_base - 0.02, lean_z + 0.34)
    sphere(x, y, z, 0.055, 0xd99e78)
    for side in (-1.0, 1.0):
        x, y, z = guy_pt(px, py, pz, yaw, side * 0.085, hy_base + 0.03, lean_z + 0.29)
        sphere(x, y, z, 0.048, 0xfafafa)
        x, y, z = guy_pt(px, py, pz, yaw, side * 0.085, hy_base + 0.01, lean_z + 0.33)
        sphere(x, y, z, 0.025, 0x181822)
        x, y, z = guy_pt(px, py, pz, yaw, side * 0.085, hy_base + 0.09 - brow_furrow * 0.02, lean_z + 0.31)
        cube(x, y, z, 0.11, 0.032, 0.035, hair, ry=-yaw, rz=side * brow_furrow * 0.45)
    x, y, z = guy_pt(px, py, pz, yaw, 0, hy_base - 0.11, lean_z + 0.31)
    cube(x, y, z, 0.09, 0.025 + mouth_open * 0.06, 0.04, 0x481a1a, ry=-yaw)

def draw_guy(px, py, pz, yaw=0.0, sit_blend=0.0, shrug=0.0, brow_furrow=0.0, mouth_open=0.0, show_mosaic=False, blush=0.0):
    cheek_col = 0xf0a888 if blush <= 0.01 else 0xeb5a5a
    butt_y = 0.84 - sit_blend * 0.84
    for side in (-1.0, 1.0):
        cx, cy, cz = guy_pt(px, py, pz, yaw, side * (0.14 + sit_blend * 0.14), butt_y, -0.08 - sit_blend * 0.04)
        sphere(cx, cy, cz, 0.18 + sit_blend * 0.15, cheek_col)

    lean_z = sit_blend * 0.42
    hx, hy, hz = guy_pt(px, py, pz, yaw, 0, butt_y + 0.06, 0.02)
    sx, sy, sz = guy_pt(px, py, pz, yaw, 0, butt_y + 0.60 - sit_blend * 0.18 + shrug * 0.08, lean_z)
    tube(hx, hy, hz, sx, sy, sz, 0.22, 0xf2be98)
    nx, ny, nz = guy_pt(px, py, pz, yaw, 0, butt_y + 0.74 - sit_blend * 0.16, lean_z + 0.06)
    tube(sx, sy, sz, nx, ny, nz, 0.10, 0xd99e78)
    cx, cy, cz = guy_pt(px, py, pz, yaw, 0, butt_y + 0.16, 0.04 + lean_z * 0.2)
    sphere(cx, cy, cz, 0.21, 0xd99e78)

    if show_mosaic:
        draw_guy_mosaic(px, py, pz, yaw, butt_y)
    draw_guy_limbs(px, py, pz, yaw, butt_y, sit_blend, shrug, lean_z)
    draw_guy_head(px, py, pz, yaw, butt_y + 0.84 - sit_blend * 0.16, lean_z, brow_furrow, mouth_open)

def draw_cutscene_3d():
    ct = g.cut_t
    draw_desert_env()
    draw_bench(False, False)

    if ct < 1.15:
        # Beat 1: Close-up of guy's face looking down with furrowed confused brow
        cam(0.0, 0.94, 2.05, 0.0, 0.72, 0.95, fov=44)
        draw_guy(0.0, -0.94, 0.95, yaw=0.0, sit_blend=0.0, shrug=0.0, brow_furrow=0.95, mouth_open=0.35, show_mosaic=True)
    elif ct < 2.25:
        # Beat 2: Camera tilts/cuts down to show the cactus bench bristling with barbs
        f = clamp((ct - 1.15) / 1.10, 0.0, 1.0)
        cam(lerp(-1.4, 1.4, f), lerp(1.5, 0.95, f), 2.45, 0.0, 0.05, 0.0, fov=55)
        draw_guy(0.0, -0.94, 1.35, yaw=0.0, sit_blend=0.0, brow_furrow=0.8, show_mosaic=True)
    elif ct < 3.35:
        # Beat 3: Cut back to guy — shrugs and turns around showing naked body + censor mosaic
        f = clamp((ct - 2.25) / 1.10, 0.0, 1.0)
        shrug = math.sin(min(1.0, f * 2.2) * math.pi) * 0.9
        turn_f = clamp((f - 0.35) / 0.55, 0.0, 1.0)
        yaw = lerp(0.0, math.pi, turn_f * turn_f * (3.0 - 2.0 * turn_f))
        cam(0.15, 0.25, 2.55, 0.0, -0.05, 0.95, fov=52)
        draw_guy(0.0, -0.94, 0.95, yaw=yaw, sit_blend=0.0, shrug=shrug, brow_furrow=0.6, mouth_open=0.2, show_mosaic=True)
    else:
        # Beat 4: Zoom into his butt and rotate to over-the-butt downward angle
        f = clamp((ct - 3.35) / 0.90, 0.0, 1.0)
        s = f * f * (3.0 - 2.0 * f)
        cam(0.0, lerp(0.45, 3.35, s), lerp(2.25, 2.25, s), 0.0, lerp(-0.15, -0.05, s), lerp(0.60, 0.05, s), fov=lerp(52, 58, s))
        draw_guy(0.0, lerp(-0.94, 1.52, s), lerp(0.95, SEAT_Z, s), yaw=math.pi, sit_blend=s, show_mosaic=True)

def _draw():
    cls(0x6da6d8)
    fog(0x8bbde0, 15, 38)
    light(0.4, 0.85, 0.5, 0.44)

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "aim"
        return

    if g.state == "title":
        ang = t() * 0.38
        cx = math.sin(ang) * 4.2
        cz = math.cos(ang) * 3.6 + 0.5
        cam(cx, 1.85, cz, 0.0, 0.15, 0.0, fov=56)
        draw_desert_env()
        draw_bench(False, False)
        draw_guy(-1.45, -0.94, 1.55, yaw=2.45, sit_blend=0.0, brow_furrow=0.85, mouth_open=0.25, show_mosaic=True)

        rect(40, 16, 240, 54, 0xc010141c)
        rect(40, 16, 240, 2, 0xffe860)
        rect(40, 68, 240, 2, 0xffe860)
        ui_title("BENCH", 24, 0xffe860)
        ctext("CACTUS SEAT SURVIVAL", 54, 0x80e888, small=True)

        if g.best > 0:
            rect(222, 4, 92, 12, 0xb010141c)
            text(f"BEST:{g.best}", 228, 6, 0xffe860, small=True)

        rect(24, 184, 272, 44, 0xc010141c)
        ctext("A/D OR MOUSE: AIM   SPACE/CLICK: SIT", 192, 0xd8e0ec, small=True)
        if int(t() * 2.5) % 2 == 0:
            ctext("PRESS SPACE OR CLICK TO START", 210, 0xffe860)
        return

    if g.state == "cutscene":
        draw_cutscene_3d()
        rect(0, 0, 320, 20, 0x0a0c12)
        rect(0, 212, 320, 28, 0x0a0c12)
        text("SPACE/CLICK: SKIP", 232, 6, 0x9aa4b4, small=True)
        ct = g.cut_t
        if ct < 1.15:
            ctext('"WAIT... WHAT?"', 220, 0xffe860)
        elif ct < 2.25:
            ctext('"A CACTUS BENCH?!"', 220, 0x80e888)
        elif ct < 3.35:
            ctext('"WELL... HERE GOES."', 220, 0xffffff)
        else:
            ctext("EYEBALL A SPARSE PATCH!", 220, 0xffe860)
        return

    if g.state == "verb":
        cam(0.0, 3.35, 2.25, 0.0, -0.05, 0.05, fov=58)
        draw_desert_env()
        draw_bench(True, False)
        draw_guy(0.0, 1.52, SEAT_Z, yaw=math.pi, sit_blend=1.0, brow_furrow=0.5, show_mosaic=False)
        ui_verb_flash("SIT DOWN!", "AVOID THE CACTUS BARBS!", g.verb_t / 0.9, 0xffe860)
        return

    if g.state == "aim":
        sway_x = math.sin(t() * 1.9) * 0.11
        sway_y = math.cos(t() * 2.4) * 0.05
        cam(g.seat_x * 0.78 + sway_x, 3.35 + sway_y, 2.25, g.seat_x, -0.05, 0.05, fov=58)
        draw_desert_env()
        draw_bench(True, False)
        bob = math.sin(t() * 4.5) * 0.04
        draw_guy(g.seat_x, 1.52 + bob, SEAT_Z, yaw=math.pi, sit_blend=1.0, brow_furrow=0.5, show_mosaic=False)

        rect(0, 0, 320, 18, 0xb00c1018)
        text(f"ROUND {g.round}/3", 8, 5, 0x80e888, small=True)
        ctext(f"SCORE:{g.score}", 5, 0xffe860, small=True)
        text(f"BARBS:{len(g.needles)}", 250, 5, 0xd8e0ec, small=True)

        rect(28, 222, 264, 15, 0xa00c1018)
        ctext("A/D OR MOUSE: SHIFT   SPACE/CLICK: SIT!", 226, 0xffe860, small=True)
        return

    if g.state == "slam" or g.state == "count":
        sx = (math.sin(t() * 65.0) * 0.18) * g.shake
        sy = (math.cos(t() * 75.0) * 0.15) * g.shake
        if g.state == "slam":
            cam(g.seat_x * 0.78 + sx, 3.20 + sy, 2.25, g.seat_x, 0.05, 0.05, fov=58)
        else:
            # Pull to crisp rear-quarter angle showing embedded needles & guy yelping
            cam(g.seat_x + 1.15 + sx, 1.45 + sy, 2.35, g.seat_x, 0.30, SEAT_Z, fov=54)
        draw_desert_env()
        draw_bench(False, g.state == "count")
        hop = math.sin(min(1.0, g.count_t * 5.0) * math.pi) * 0.12 if (g.state == "count" and g.hits > 0) else 0.0
        blush = 1.0 if (g.state == "count" and g.hits > 0) else 0.0
        draw_guy(g.seat_x, g.drop_y + hop, SEAT_Z, yaw=math.pi, sit_blend=1.0, brow_furrow=1.0, mouth_open=1.0 if g.hits > 0 else 0.0, blush=blush)

        rect(0, 0, 320, 18, 0xb00c1018)
        text(f"ROUND {g.round}/3", 8, 5, 0x80e888, small=True)
        ctext(f"SCORE:{g.score}", 5, 0xffe860, small=True)

        if g.state == "count":
            rect(44, 24, 232, 54, 0xc810141c)
            ctext(f"EMBEDDED BARBS: {g.shown_hits}", 30, 0xff6050 if g.shown_hits > 0 else 0x80e888)
            if g.shown_hits >= g.hits and g.count_t >= 0.55:
                if g.hits == 0:
                    quip = "ZERO BARBS! STEEL BUNS!"
                elif g.hits <= 3:
                    quip = "JUST A FLESH WOUND!"
                elif g.hits <= 7:
                    quip = "YEEOUCH!! SORE CHEEKS!"
                else:
                    quip = "HUMAN PIN CUSHION!"
                ctext(f"{quip}  +{g.round_pts} PTS", 50, 0xffe860, small=True)
                rect(54, 218, 212, 16, 0xb010141c)
                lbl = "SPACE/CLICK: NEXT BENCH" if g.round < 3 else "SPACE/CLICK: FINAL SCORE"
                ctext(lbl, 222, 0xffffff, small=True)
        return

    if g.state == "over":
        ang = t() * 0.45
        cam(math.sin(ang) * 3.8, 1.75, math.cos(ang) * 3.6, 0.0, 0.25, 0.0, fov=54)
        draw_desert_env()
        draw_bench(False, False)
        tot = sum(g.round_hits) if g.round_hits else 0
        draw_guy(0.0, -0.94, 1.45, yaw=math.pi, sit_blend=0.0, brow_furrow=0.7, blush=1.0 if tot > 0 else 0.0)

        rect(30, 26, 260, 170, 0xd810141c)
        rect(30, 26, 260, 2, 0xffe860)
        rect(30, 194, 260, 2, 0xffe860)
        ui_title("RUN DONE", 34, 0xffe860)
        ctext(f"SCORE: {g.score} / 6000", 66, 0xffffff)
        ctext(f"BEST: {g.best}", 84, 0x80e888, small=True)

        r1 = g.round_hits[0] if len(g.round_hits) > 0 else 0
        r2 = g.round_hits[1] if len(g.round_hits) > 1 else 0
        r3 = g.round_hits[2] if len(g.round_hits) > 2 else 0
        ctext(f"R1:{r1}  R2:{r2}  R3:{r3}  (TOTAL {tot} BARBS)", 106, 0xd8e0ec, small=True)

        if tot <= 2:
            rank = "RANK S: IRON CHEEKS"
            rcol = 0xffe860
        elif tot <= 8:
            rank = "RANK A: TOUGH BUNS"
            rcol = 0x80e888
        elif tot <= 16:
            rank = "RANK B: TENDER SEAT"
            rcol = 0xffa850
        else:
            rank = "RANK C: CACTUS MAGNET"
            rcol = 0xff5858
        ctext(rank, 130, rcol)

        if not challenge_mode() and int(t() * 2.5) % 2 == 0:
            ctext("SPACE / R / CLICK: PLAY AGAIN", 172, 0xffe860, small=True)
