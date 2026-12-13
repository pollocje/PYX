# CLAW MACHINE
import math
from pyx_ui import ui_verb_flash
from pyx_score import quick_score, fmt_detail

class Obj:
    pass

g = Obj()
g.best = 0

MOVIES = ("GIRAFFE NECK WASH", "CHEESE ROLLING", "CHAOS SOCCER")
BAD_TYPES = ("talk", "phone", "legs")

SHIRT_COLS = (
    0xe63946, 0x457b9d, 0x2a9d8f, 0xe9c46a, 0xf4a261,
    0x9b5de5, 0xf15bb5, 0x00bbf9, 0x00f5d4, 0xff6b6b,
    0x8ac926, 0xffca3a, 0x3b82f6, 0xfb7185
)
SKIN_COLS = (0xf5cba7, 0xe0ac69, 0xc68642, 0x8d5524, 0xffdbac)
HAIR_COLS = (0x2b1d0e, 0x5c3a21, 0xd4a017, 0xb53726, 0x1e2430, 0x8a8d96)
HAT_COLS = (0x38bdf8, 0xef4444, 0xfacc15, 0x22c55e, 0xa855f7)
SHOE_COLS = (0xef4444, 0xfacc15, 0x38bdf8, 0xf97316, 0xec4899)

ROWS = 5
COLS = 8
ROWS_Z = (-5.8, -3.5, -1.2, 1.1, 3.4)
ROWS_Y = (0.15, 0.70, 1.25, 1.80, 2.35)
COL_STEP = 1.82

CAM_POS = (0.0, 9.2, 12.6)
CAM_TGT = (0.0, 3.8, -4.8)
CAM_FOV = 62.0

BLENDER_X = 21.5
BLENDER_Z = -2.0
CUP_X = 33.5
CUP_Z = 2.0

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)

def lerp(a, b, t):
    return a + (b - a) * t

def smoothstep(t):
    u = clamp(t, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)

def hypot(a, b):
    return math.sqrt(a * a + b * b)

def rand_int(lo, hi):
    return lo + int(rnd(hi - lo + 1))

def ctext(s, y, col, small=False):
    cw = 4 if small else 7
    x = int(160 - len(s) * cw * 0.5)
    text(s, x + 1, y + 1, 0x060810, small=small)
    text(s, x, y, col, small=small)

def vec_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])

def vec_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

def vec_cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )

def vec_norm(v):
    l = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if l < 1e-6:
        return (0.0, 0.0, -1.0)
    return (v[0] / l, v[1] / l, v[2] / l)

def project(wx, wy, wz):
    fwd = vec_norm(vec_sub(CAM_TGT, CAM_POS))
    right = vec_norm(vec_cross(fwd, (0.0, 1.0, 0.0)))
    up = vec_cross(right, fwd)
    rel = vec_sub((wx, wy, wz), CAM_POS)
    vx = vec_dot(rel, right)
    vy = vec_dot(rel, up)
    vz = vec_dot(rel, fwd)
    if vz <= 0.2:
        return (-999.0, -999.0, False)
    f = 1.0 / math.tan(math.radians(CAM_FOV * 0.5))
    aspect = 320.0 / 240.0
    ndc_x = (vx / vz) * (f / aspect)
    ndc_y = (vy / vz) * f
    sx = (ndc_x + 1.0) * 0.5 * 320.0
    sy = (1.0 - ndc_y) * 0.5 * 240.0
    return (sx, sy, True)

def make_patron(seat):
    seat.state = "calm"
    seat.bad_type = ""
    seat.bad_timer = 0.0
    seat.empty_timer = 0.0
    seat.shirt_col = SHIRT_COLS[rand_int(0, len(SHIRT_COLS) - 1)]
    seat.skin_col = SKIN_COLS[rand_int(0, len(SKIN_COLS) - 1)]
    seat.hair_col = HAIR_COLS[rand_int(0, len(HAIR_COLS) - 1)]
    seat.hat_col = HAT_COLS[rand_int(0, len(HAT_COLS) - 1)]
    seat.shoe_col = SHOE_COLS[rand_int(0, len(SHOE_COLS) - 1)]
    seat.phase = rnd(6.28)
    seat.has_hat = rnd(1.0) < 0.28
    seat.hair_tall = rnd(1.0) < 0.35

def build_seats():
    g.seats = []
    idx = 0
    half_c = (COLS - 1) * 0.5
    for r in range(ROWS):
        for c in range(COLS):
            s = Obj()
            s.idx = idx
            s.row = r
            s.col = c
            s.x = (c - half_c) * COL_STEP
            s.y = ROWS_Y[r]
            s.z = ROWS_Z[r]
            make_patron(s)
            g.seats.append(s)
            idx += 1

def init_movie_actors():
    g.soccer_players = [
        [-5.2, 0.0, 0xef4444, 1.0, 0.0],
        [-2.1, 0.0, 0xef4444, 1.0, 1.2],
        [2.1, 0.0, 0x3b82f6, -1.0, 0.6],
        [5.2, 0.0, 0x3b82f6, -1.0, 2.1],
    ]
    g.ball_x = 0.0
    g.ball_vx = 6.2

def add_float(x, y, txt, col):
    f = Obj()
    f.x = x
    f.y = y
    f.txt = txt
    f.col = col
    f.life = 0.85
    g.floats.append(f)

def attach_to_ceiling(seat):
    slot = len(g.ceiling_haul)
    col_i = slot % 11
    row_i = slot // 11
    h = Obj()
    h.shirt_col = seat.shirt_col
    h.skin_col = seat.skin_col
    h.hair_col = seat.hair_col
    h.hat_col = seat.hat_col
    h.shoe_col = seat.shoe_col
    h.has_hat = seat.has_hat
    h.cx = (col_i - 5) * 1.32 + (rnd(0.35) - 0.175)
    h.cz = -5.8 + (row_i % 3) * 2.1 + (rnd(0.3) - 0.15)
    h.cy = 10.25
    h.phase = rnd(6.28)
    # Finale drop timing + blender body-part tumble parameters
    h.drop_delay = 1.9 + min(1.1, slot * 0.055)
    h.ox = (rnd(1.0) - 0.5) * 2.2
    h.oz = (rnd(1.0) - 0.5) * 2.2
    h.spin_spd = 4.0 + rnd(5.0)
    h.sfx_done = False
    g.ceiling_haul.append(h)

def compute_smoothie_color():
    if len(g.hauled) == 0:
        return 0x9c927d
    sr = 0
    sg = 0
    sb = 0
    for c in g.hauled:
        sr += (c >> 16) & 0xff
        sg += (c >> 8) & 0xff
        sb += c & 0xff
    n = len(g.hauled)
    # Mix patron shirt colors with gruesome crimson-berry pulp!
    r = clamp(int((sr / n) * 0.45 + 155), 0, 255)
    gr = clamp(int((sg / n) * 0.35 + 22), 0, 255)
    b = clamp(int((sb / n) * 0.35 + 32), 0, 255)
    if g.happiness < 40.0:
        r = clamp(int(r * 0.72 + 25), 0, 255)
        gr = clamp(int(gr * 0.85 + 28), 0, 255)
        b = clamp(int(b * 0.65 + 18), 0, 255)
    return (r << 16) | (gr << 8) | b

def get_flavor_name(rating_pct):
    if len(g.hauled) == 0:
        return "EMPTY AIR & POPCORN DUST"
    if rating_pct >= 90:
        return "5-STAR VELVET BERRY BLISS"
    if rating_pct >= 75:
        return "DELUXE TROPICAL JUSTICE"
    if rating_pct >= 55:
        return "TANGY MATINEE PUNCH"
    if rating_pct >= 30:
        return "SOGGY SODA FLOOR SLUDGE"
    return "CURSED CARPET WATER"

def start_run():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "play"
    g.submitted = False
    g.score = 0
    g.timer = 0.0
    g.duration = 15.0
    g.happiness = 100.0
    g.good_grabs = 0
    g.bad_grabs = 0
    g.hauled = []
    g.ceiling_haul = []
    g.floats = []
    g.flash_timer = 0.0

    g.movie_idx = rand_int(0, 2)
    init_movie_actors()
    build_seats()

    g.claw_state = "idle"
    g.claw_x = 0.0
    g.claw_y = 6.8
    g.claw_z = -2.0
    g.claw_start_x = 0.0
    g.claw_start_z = -2.0
    g.claw_t = 0.0
    g.claw_target = -1
    g.grabbed_seat = None

    g.cursor_row = 2
    g.cursor_col = 3
    g.hover_seat = 2 * COLS + 3
    g.prev_mx = mouse_x()
    g.prev_my = mouse_y()

    g.spawn_timer = 0.75
    g.finale_t = 0.0
    g.blend_sfx_done = False
    g.sip_sfx_done = False
    g.smoothie_col = 0xff66aa
    g.flavor = ""
    g.rating_pct = 100

    spawn_offender()
    spawn_offender()

def end_run(score, detail):
    g.state = "over"
    g.over_t = t()
    g.score = int(score)
    if g.score > g.best:
        g.best = g.score
    if not g.submitted:
        g.submitted = True
        challenge_submit(g.score, fmt_detail(detail))

def _init():
    psx(1, 1)
    g.over_t = 0.0
    g.verb_t = 0.0
    if challenge_mode():
        start_run()
        g.state = "verb"
        g.verb_t = 0.0
    else:
        g.state = "title"
        g.submitted = False
        g.movie_idx = 0
        init_movie_actors()
        build_seats()
        g.ceiling_haul = []
        g.hauled = []
        g.claw_state = "idle"
        g.claw_x = 0.0
        g.claw_y = 6.8
        g.claw_z = -2.0
        g.grabbed_seat = None
        g.hover_seat = -1
        g.floats = []
        g.flash_timer = 0.0
        g.title_t = 0.0

def count_states():
    calm = 0
    bad = 0
    for s in g.seats:
        if s.state == "calm":
            calm += 1
        elif s.state == "bad":
            bad += 1
    return calm, bad

def spawn_offender():
    calm_list = [s for s in g.seats if s.state == "calm"]
    if len(calm_list) == 0:
        return
    pick = calm_list[rand_int(0, len(calm_list) - 1)]
    pick.state = "bad"
    pick.bad_type = BAD_TYPES[rand_int(0, 2)]
    pick.bad_timer = 0.0

def update_movie(d, elapsed):
    if g.movie_idx == 2:
        chaos = (elapsed % 3.4) > 1.85
        if not chaos:
            g.ball_x += g.ball_vx * d
            if g.ball_x > 6.8:
                g.ball_x = 6.8
                g.ball_vx = -abs(g.ball_vx)
            elif g.ball_x < -6.8:
                g.ball_x = -6.8
                g.ball_vx = abs(g.ball_vx)

def find_mouse_seat(mx, my):
    best_idx = -1
    best_dist = 30.0
    for s in g.seats:
        if s.state != "calm" and s.state != "bad":
            continue
        sx, sy, ok = project(s.x, s.y + 1.05, s.z)
        if not ok:
            continue
        dist = hypot(sx - mx, sy - my)
        if dist < best_dist:
            best_dist = dist
            best_idx = s.idx
    return best_idx

def trigger_grab(seat_idx):
    if seat_idx < 0 or seat_idx >= len(g.seats):
        return
    s = g.seats[seat_idx]
    if s.state != "calm" and s.state != "bad":
        return
    g.claw_state = "drop"
    g.claw_target = seat_idx
    g.claw_t = 0.0
    g.claw_start_x = g.claw_x
    g.claw_start_z = g.claw_z
    sfx("claw_drop")

def update_play(d):
    g.timer += d
    if g.flash_timer > 0.0:
        g.flash_timer = max(0.0, g.flash_timer - d)

    update_movie(d, g.timer)

    alive = []
    for f in g.floats:
        f.life -= d
        f.y -= 18.0 * d
        if f.life > 0.0:
            alive.append(f)
    g.floats = alive

    calm_cnt, bad_cnt = count_states()
    for s in g.seats:
        if s.state == "empty":
            s.empty_timer -= d
            if s.empty_timer <= 0.0 and calm_cnt < 58:
                make_patron(s)
                calm_cnt += 1
        elif s.state == "bad":
            s.bad_timer += d

    if bad_cnt > 0:
        g.happiness = clamp(g.happiness - bad_cnt * 1.65 * d, 0.0, 100.0)

    g.spawn_timer -= d
    if g.spawn_timer <= 0.0:
        if bad_cnt < 5:
            spawn_offender()
        g.spawn_timer = lerp(1.35, 0.75, clamp(g.timer / g.duration, 0.0, 1.0))

    mx = mouse_x()
    my = mouse_y()
    if abs(mx - g.prev_mx) > 0.5 or abs(my - g.prev_my) > 0.5:
        g.hover_seat = find_mouse_seat(mx, my)
        if g.hover_seat >= 0:
            g.cursor_row = g.seats[g.hover_seat].row
            g.cursor_col = g.seats[g.hover_seat].col
    g.prev_mx = mx
    g.prev_my = my

    moved_kb = False
    if btnp(0):
        g.cursor_col = (g.cursor_col - 1) % COLS
        moved_kb = True
    if btnp(1):
        g.cursor_col = (g.cursor_col + 1) % COLS
        moved_kb = True
    if btnp(2):
        g.cursor_row = (g.cursor_row - 1) % ROWS
        moved_kb = True
    if btnp(3):
        g.cursor_row = (g.cursor_row + 1) % ROWS
        moved_kb = True
    if moved_kb:
        g.hover_seat = g.cursor_row * COLS + g.cursor_col

    if mouse_btnp(0):
        clicked = find_mouse_seat(mx, my)
        if clicked >= 0:
            g.hover_seat = clicked
        if g.claw_state == "idle" and g.hover_seat >= 0:
            trigger_grab(g.hover_seat)
    elif btnp(4) or keyp("space") or keyp("enter"):
        if g.claw_state == "idle" and g.hover_seat >= 0:
            trigger_grab(g.hover_seat)

    if g.claw_state == "idle":
        tx = 0.0
        tz = -2.0
        if g.hover_seat >= 0:
            hs = g.seats[g.hover_seat]
            tx = hs.x
            tz = hs.z
        g.claw_x = lerp(g.claw_x, tx, min(1.0, d * 16.0))
        g.claw_z = lerp(g.claw_z, tz, min(1.0, d * 16.0))
        g.claw_y = lerp(g.claw_y, 6.8 + math.sin(g.timer * 4.0) * 0.1, min(1.0, d * 10.0))
    elif g.claw_state == "drop":
        g.claw_t += d
        dur = 0.11
        u = clamp(g.claw_t / dur, 0.0, 1.0)
        s = g.seats[g.claw_target]
        g.claw_x = lerp(g.claw_start_x, s.x, u)
        g.claw_z = lerp(g.claw_start_z, s.z, u)
        g.claw_y = lerp(6.8, s.y + 1.45, u * u)
        if g.claw_t >= dur:
            sx, sy, ok = project(s.x, s.y + 1.4, s.z)
            if not ok:
                sx, sy = 160.0, 120.0
            if s.state == "bad":
                g.good_grabs += 1
                g.happiness = clamp(g.happiness + 4.5, 0.0, 100.0)
                g.hauled.append(s.shirt_col)
                sfx("grab")
                add_float(sx, sy - 8, "+4%", 0x55ff88)
            elif s.state == "calm":
                g.bad_grabs += 1
                g.happiness = clamp(g.happiness - 10.0, 0.0, 100.0)
                g.hauled.append(s.shirt_col)
                g.flash_timer = 0.22
                sfx("oops")
                add_float(sx, sy - 8, "-10%", 0xff4455)
            s.state = "grabbed"
            g.grabbed_seat = s
            g.claw_state = "lift"
            g.claw_t = 0.0
    elif g.claw_state == "lift":
        g.claw_t += d
        dur = 0.21
        u = clamp(g.claw_t / dur, 0.0, 1.0)
        s = g.grabbed_seat
        base_y = s.y + 1.45 if s else 2.0
        g.claw_y = lerp(base_y, 9.5, u)
        if g.claw_t >= dur:
            if s:
                attach_to_ceiling(s)
                s.state = "empty"
                s.empty_timer = 5.5
            g.grabbed_seat = None
            g.claw_state = "idle"
            g.claw_y = 7.2

    if g.timer >= g.duration:
        g.state = "finale"
        g.finale_t = 0.0
        g.grabbed_seat = None
        g.claw_state = "idle"
        g.smoothie_col = compute_smoothie_color()
        g.rating_pct = int(clamp(g.happiness, 0.0, 100.0) + 0.5)
        g.flavor = get_flavor_name(g.rating_pct)
        if len(g.ceiling_haul) == 0:
            # Add a lone popcorn-dust dummy if 0 grabbed so blender isn't completely empty
            dummy = Obj()
            dummy.shirt_col = 0xe2e8f0
            dummy.skin_col = 0xfde68a
            dummy.hair_col = 0x94a3b8
            dummy.hat_col = 0xef4444
            dummy.shoe_col = 0x64748b
            dummy.has_hat = False
            dummy.cx = 0.0
            dummy.cy = 9.8
            dummy.cz = -3.0
            dummy.phase = 0.0
            dummy.drop_delay = 2.1
            dummy.ox = 0.0
            dummy.oz = 0.0
            dummy.spin_spd = 5.0
            dummy.sfx_done = False
            g.ceiling_haul.append(dummy)

def update_finale(d):
    g.finale_t += d
    for h in g.ceiling_haul:
        if not h.sfx_done and g.finale_t >= h.drop_delay:
            h.sfx_done = True
            sfx("claw_drop", 0.45)
    if not g.blend_sfx_done and g.finale_t >= 3.25:
        g.blend_sfx_done = True
        sfx("blender")
    if not g.sip_sfx_done and g.finale_t >= 5.95:
        g.sip_sfx_done = True
        sfx("sip")
    if g.finale_t >= 7.8:
        score = quick_score(clamp(g.happiness / 100.0, 0.0, 1.0))
        detail = fmt_detail(f"{g.rating_pct}% {g.good_grabs}OK {g.bad_grabs}X")
        end_run(score, detail)

def _update():
    d = min(dt(), 0.05)
    if g.state == "title":
        g.title_t += d
        update_movie(d, g.title_t)
        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            start_run()
        return
    if g.state == "verb":
        g.verb_t += d
        update_movie(d, g.verb_t)
        if g.verb_t >= 0.9:
            g.state = "play"
        return
    if g.state == "play":
        update_play(d)
        return
    if g.state == "finale":
        update_finale(d)
        return
    if g.state == "over":
        g.finale_t += d
        if not challenge_mode() and (t() - g.over_t > 0.55):
            if btnp(4) or mouse_btnp(0) or keyp("r") or keyp("space") or keyp("enter"):
                start_run()
        return

# ---------------- 3D MOVIE SCREEN ----------------

def draw_giraffe(gx, gy, gz, phase):
    bob = abs(math.sin(phase * 6.0)) * 0.1
    # Legs (2 pairs)
    cube(gx - 0.34, gy + 0.35, gz, 0.16, 0.72, 0.24, 0xd97706)
    cube(gx + 0.34, gy + 0.35, gz, 0.16, 0.72, 0.24, 0xd97706)
    # Body + spots
    cube(gx, gy + 0.85 + bob, gz, 1.05, 0.56, 0.46, 0xfbbf24)
    cube(gx - 0.18, gy + 0.9 + bob, gz + 0.25, 0.26, 0.22, 0.04, 0x78350f)
    cube(gx + 0.18, gy + 0.8 + bob, gz + 0.25, 0.22, 0.22, 0.04, 0x78350f)
    # Long neck + head + ears
    wiggle = math.sin(phase * 12.0) * 0.18 if abs(gx) < 2.3 else 0.0
    cube(gx + 0.36 + wiggle, gy + 1.85 + bob, gz, 0.26, 1.65, 0.24, 0xfbbf24)
    cube(gx + 0.36 + wiggle, gy + 1.95 + bob, gz + 0.14, 0.18, 0.28, 0.04, 0x78350f)
    cube(gx + 0.54 + wiggle, gy + 2.72 + bob, gz, 0.62, 0.32, 0.3, 0xf59e0b)
    cube(gx + 0.78 + wiggle, gy + 2.76 + bob, gz + 0.16, 0.08, 0.08, 0.04, 0x111827)
    cube(gx + 0.34 + wiggle, gy + 2.98 + bob, gz, 0.1, 0.24, 0.18, 0x78350f)

def draw_cheese_wheel(cx, cy, cz, r, rot):
    # Octagonal flat wheel facing camera made of 2 rotated cubes
    s = r * 1.42
    cube(cx, cy, cz, s, s, 0.55, 0xfacc15, rz=rot)
    cube(cx, cy, cz, s, s, 0.52, 0xeab308, rz=rot + 0.785)
    # Swiss cheese holes orbiting center
    for h in range(5):
        ang = rot + h * 1.256
        dist = r * 0.48
        cube(cx + math.cos(ang) * dist, cy + math.sin(ang) * dist, cz + 0.3, r * 0.24, r * 0.24, 0.08, 0xa16207, rz=rot)

def draw_movie_screen(elapsed):
    # Rich velvet theater frame, gold trim & outer screen glow
    cube(0.0, 4.85, -12.85, 20.6, 7.6, 0.35, 0x0f1018)
    cube(-9.9, 4.85, -12.1, 1.35, 7.8, 0.9, 0x7f1d1d)
    cube(-9.3, 4.85, -11.85, 0.4, 7.8, 0.7, 0x991b1b)
    cube(9.9, 4.85, -12.1, 1.35, 7.8, 0.9, 0x7f1d1d)
    cube(9.3, 4.85, -11.85, 0.4, 7.8, 0.7, 0x991b1b)
    cube(0.0, 8.65, -11.9, 20.8, 0.65, 0.85, 0x6b141a)
    cube(0.0, 8.28, -11.75, 19.6, 0.16, 0.5, 0xfbbf24)
    cube(0.0, 1.15, -12.0, 20.4, 0.55, 0.8, 0x28161a)

    sz = -11.95
    if g.movie_idx == 0:
        # 1) GIRAFFE NECK WASH: crisp sky, conveyor, red/blue arch, spinning foam brushes
        cube(0.0, 4.85, -12.45, 18.4, 6.7, 0.1, 0x38bdf8)
        # Fluffy sun & clouds
        cube(-6.8, 7.1, -12.3, 1.4, 1.4, 0.1, 0xfde047)
        cube(5.5, 6.9, -12.3, 2.8, 0.8, 0.1, 0xffffff)
        # Asphalt track
        cube(0.0, 1.9, sz, 18.2, 0.9, 0.7, 0x334155)
        cube(0.0, 2.38, sz + 0.1, 18.2, 0.12, 0.7, 0xfacc15)
        # Wash gantry arch
        cube(-2.0, 4.65, sz + 0.2, 0.55, 4.6, 0.65, 0x1d4ed8)
        cube(2.0, 4.65, sz + 0.2, 0.55, 4.6, 0.65, 0x1d4ed8)
        cube(0.0, 7.0, sz + 0.25, 5.2, 0.82, 0.75, 0xdc2626)
        cube(0.0, 7.0, sz + 0.66, 3.6, 0.3, 0.08, 0xfef08a)
        # Spinning brush rollers
        for bx in (-1.05, 1.05):
            cyl(bx, 2.45, sz + 0.35, 0.35, 4.0, 0x0ea5e9)
            for k in range(6):
                ang = elapsed * 10.0 + k * 1.05 + bx
                by = 2.85 + k * 0.63
                col = 0xffffff if k % 2 == 0 else 0xf472b6
                cube(bx + math.cos(ang) * 0.52, by, sz + 0.4 + math.sin(ang) * 0.3, 0.62, 0.24, 0.22, col)
        # Sliding giraffes + soap bubbles
        for i in range(3):
            gx = ((elapsed * 2.9 + i * 6.0) % 18.0) - 9.0
            draw_giraffe(gx, 2.42, sz + 0.15, elapsed + i)
            if abs(gx) < 2.4:
                for b in range(5):
                    by = 3.9 + ((elapsed * 3.0 + b * 0.75) % 2.4)
                    sphere(gx + math.sin(elapsed * 6.0 + b) * 0.75, by, sz + 0.65, 0.24, 0xffffff)

    elif g.movie_idx == 1:
        # 2) CHEESE ROLLING: vibrant slope, rolling octagonal Swiss wheel, dramatic zoom cuts
        zoom_cut = (elapsed % 3.0) > 2.25
        cube(0.0, 4.85, -12.45, 18.4, 6.7, 0.1, 0x60a5fa)
        if zoom_cut:
            shake = math.sin(elapsed * 42.0) * 0.22
            cube(0.0, 2.05, sz, 18.2, 1.3, 0.7, 0x16a34a)
            draw_cheese_wheel(shake, 4.4, sz + 0.45, 2.1, -elapsed * 9.0)
            for edge in (-7.6, -6.4, 6.4, 7.6):
                cube(edge, 4.85, sz + 0.6, 0.55, 5.9, 0.15, 0xef4444 if abs(edge) > 7.0 else 0xfacc15)
        else:
            # Stepped vivid green hill
            for st in range(8):
                sx = -7.9 + st * 2.25
                sy = 5.3 - st * 0.48
                cube(sx, sy * 0.5 + 1.15, sz, 2.4, sy, 0.7, 0x22c55e if st % 2 == 0 else 0x16a34a)
            # Tumbling runners ahead
            for r in range(3):
                t_pos = (elapsed * 0.44 + r * 0.27) % 1.0
                rx = lerp(-6.6, 8.0, t_pos)
                ry = lerp(6.2, 2.6, t_pos) + abs(math.sin(elapsed * 13.0 + r)) * 0.42
                col = (0xef4444, 0x2563eb, 0xa855f7)[r]
                cube(rx, ry, sz + 0.35, 0.48, 0.74, 0.35, col, rz=elapsed * 9.0 + r)
                cube(rx, ry + 0.52, sz + 0.35, 0.38, 0.38, 0.35, 0xf5cba7)
            # Giant chasing Swiss cheese wheel
            c_pos = (elapsed * 0.44 + 0.80) % 1.0
            cx = lerp(-7.5, 7.5, c_pos)
            cy = lerp(6.7, 3.0, c_pos) + abs(math.sin(elapsed * 9.0)) * 0.4
            draw_cheese_wheel(cx, cy, sz + 0.4, 1.1, -elapsed * 10.0)

    else:
        # 3) CHAOS SOCCER: stadium floodlights, sharp pitch, bright blasters & lasers
        cube(0.0, 4.85, -12.45, 18.4, 6.7, 0.1, 0x1e293b)
        # Stadium floodlights
        for fx in (-6.5, 6.5):
            cube(fx, 7.4, -12.3, 1.8, 0.55, 0.1, 0xfef9c3)
        cube(0.0, 2.0, sz, 18.2, 1.2, 0.7, 0x16a34a)
        cube(0.0, 2.65, sz + 0.15, 0.2, 0.08, 0.7, 0xffffff)
        for gx in (-7.9, 7.9):
            cube(gx, 3.55, sz + 0.25, 0.28, 1.9, 0.45, 0xffffff)
            cube(gx, 4.5, sz + 0.25, 0.9, 0.24, 0.45, 0xffffff)

        chaos = (elapsed % 3.4) > 1.85
        by = 2.95 + abs(math.sin(elapsed * 8.5)) * 0.55
        sphere(g.ball_x, by, sz + 0.38, 0.34, 0xffffff)

        for i, p in enumerate(g.soccer_players):
            px = p[0] + math.sin(elapsed * 3.2 + p[4]) * 1.4
            py = 3.15
            pop = 0.0
            if chaos and (i % 2 == 1):
                pop = abs(math.sin(elapsed * 12.0 + i)) * 2.0
            cube(px, py + pop, sz + 0.28, 0.56, 0.82, 0.35, p[2])
            cube(px, py + 0.68 + pop, sz + 0.28, 0.44, 0.44, 0.38, 0xf5cba7)
            if chaos:
                dirx = p[3]
                cube(px + dirx * 0.5, py + 0.12 + pop, sz + 0.35, 0.5, 0.22, 0.2, 0xe2e8f0)
                if math.sin(elapsed * 20.0 + i) > 0.0:
                    bcol = 0x22d3ee if i < 2 else 0xf43f5e
                    lx = px + dirx * 2.6
                    cube(lx, py + 0.12 + pop, sz + 0.35, 3.5, 0.18, 0.16, bcol)
                    sphere(lx + dirx * 1.5, py + 0.12 + pop, sz + 0.35, 0.38, 0xfacc15)

# ---------------- THEATER ROOM, CROWD & CEILING HAUL ----------------

def draw_theater_room(show_front_walls=True):
    # Rich dark theater floor + red center/side aisle carpets
    plane(0.0, -0.3, -2.0, 24.0, 23.0, 0x16101c, tex=True, uv=6)
    cube(-8.7, -0.22, -2.0, 1.4, 0.08, 16.5, 0x7f1d1d)
    cube(8.7, -0.22, -2.0, 1.4, 0.08, 16.5, 0x7f1d1d)
    # Side walls (velvet dark purple-burgundy)
    cube(-10.8, 5.0, -3.5, 0.8, 11.2, 20.5, 0x1e1326)
    cube(10.8, 5.0, -3.5, 0.8, 11.2, 20.5, 0x1e1326)
    # Wall sconces glowing softly
    for wz in (-7.0, -2.0, 3.0):
        cube(-10.3, 4.6, wz, 0.16, 0.7, 0.35, 0xfbbf24)
        cube(10.3, 4.6, wz, 0.16, 0.7, 0.35, 0xfbbf24)
    # Amber aisle step lights along all 7 rows
    for r in range(ROWS):
        rz = ROWS_Z[r]
        ry = ROWS_Y[r] + 0.12
        cube(-8.5, ry, rz, 0.22, 0.18, 0.32, 0xf59e0b)
        cube(8.5, ry, rz, 0.22, 0.18, 0.32, 0xf59e0b)
    # Ceiling rafters / steel trusses where hauled patrons dangle
    for bz in (-6.2, -4.0, -1.8, 0.4):
        cube(0.0, 10.15, bz, 20.6, 0.32, 0.34, 0x374151)
    if show_front_walls:
        cube(0.0, 10.45, -3.5, 22.0, 0.35, 20.5, 0x110c17)

def draw_patron(x, y, z, s, elapsed, is_grabbed=False):
    bob = math.sin(elapsed * 3.2 + s.phase) * 0.035
    if is_grabbed:
        bob = math.sin(elapsed * 28.0) * 0.09

    # Calm viewers use exactly 3 primitives (torso, head, hair/hat) for rock-solid 60 FPS with 77 viewers!
    if s.state == "calm" and not is_grabbed:
        cube(x, y + 0.68 + bob, z, 0.76, 0.68, 0.40, s.shirt_col)
        cube(x, y + 1.24 + bob, z, 0.46, 0.46, 0.44, s.skin_col)
        top_col = s.hat_col if s.has_hat else s.hair_col
        top_h = 0.26 if s.has_hat else (0.24 if s.hair_tall else 0.15)
        cube(x, y + 1.48 + bob + top_h * 0.35, z, 0.50, top_h, 0.50, top_col)
        return

    # Grabbed or misbehaving viewers
    hx = x
    hy = y + 1.24 + bob
    hz = z
    h_ry = 0.0
    skin_c = s.skin_col

    if s.state == "bad" and not is_grabbed:
        if s.bad_type == "talk":
            hx += math.sin(elapsed * 24.0 + s.phase) * 0.11
            hy += abs(math.sin(elapsed * 18.0 + s.phase)) * 0.07
            h_ry = math.sin(elapsed * 18.0 + s.phase) * 0.65
        elif s.bad_type == "phone":
            # Subtle cyan phone reflection on head
            skin_c = 0x99f6e4

    cube(x, y + 0.68 + bob, z, 0.76, 0.68, 0.40, s.shirt_col)
    cube(hx, hy, hz, 0.46, 0.46, 0.44, skin_c, ry=h_ry)
    top_col = s.hat_col if s.has_hat else s.hair_col
    top_h = 0.26 if s.has_hat else (0.24 if s.hair_tall else 0.15)
    cube(hx, hy + 0.24 + top_h * 0.35, hz, 0.50, top_h, 0.50, top_col, ry=h_ry)

    if s.state == "bad" and not is_grabbed:
        if s.bad_type == "talk":
            # Arms flapping high + open flapping mouth + expanding sound rings (pure visual, NO text!)
            wave = math.sin(elapsed * 18.0 + s.phase) * 0.26
            cube(x - 0.50, y + 1.05 + wave, z, 0.18, 0.54, 0.18, s.shirt_col, rz=0.35)
            cube(x + 0.50, y + 1.05 - wave, z, 0.18, 0.54, 0.18, s.shirt_col, rz=-0.35)
            # Flapping jaw/mouth visible when head turns
            jaw = 0.06 + abs(math.sin(elapsed * 22.0)) * 0.14
            cube(hx + math.sin(h_ry) * 0.22, hy - 0.08, hz + 0.18, 0.22, jaw, 0.16, 0x111827, ry=h_ry)
            # Pulsing geometric speech-wave rings radiating outward
            ring_u = (elapsed * 2.8 + s.phase) % 1.0
            rx_off = 0.34 + ring_u * 0.42
            rw = 0.12 + (1.0 - ring_u) * 0.12
            cube(hx - rx_off, hy + 0.12 + ring_u * 0.18, hz, rw, rw, 0.1, 0xfacc15)
            cube(hx + rx_off, hy + 0.12 + ring_u * 0.18, hz, rw, rw, 0.1, 0xfacc15)
        elif s.bad_type == "phone":
            # Raised arm + HUGE glowing cyan/white phone + pulsing light cone above head!
            cube(x + 0.42, y + 1.18, z - 0.28, 0.20, 0.54, 0.20, s.shirt_col, rx=-0.45)
            cube(x + 0.22, y + 1.62, z - 0.45, 0.52, 0.72, 0.10, 0x06b6d4)
            cube(x + 0.22, y + 1.62, z - 0.38, 0.40, 0.58, 0.10, 0xffffff)
            pulse = 0.72 + math.sin(elapsed * 14.0 + s.phase) * 0.14
            cube(x + 0.22, y + 1.65, z - 0.30, pulse, pulse * 1.25, 0.05, 0x67e8f9)
        elif s.bad_type == "legs":
            # Two long legs + HUGE bright sneakers kicked WAY UP above the seatback in front!
            kick = math.sin(elapsed * 10.0 + s.phase) * 0.14
            cube(x - 0.24, y + 1.22 + kick, z - 0.62, 0.26, 0.26, 1.05, 0x334155, rx=0.52)
            cube(x + 0.24, y + 1.28 - kick, z - 0.62, 0.26, 0.26, 1.05, 0x334155, rx=0.52)
            cube(x - 0.24, y + 1.72 + kick, z - 1.02, 0.40, 0.46, 0.36, s.shoe_col)
            cube(x + 0.24, y + 1.78 - kick, z - 1.02, 0.40, 0.46, 0.36, s.shoe_col)
            cube(x - 0.24, y + 1.54 + kick, z - 1.02, 0.42, 0.14, 0.38, 0xf8fafc)
            cube(x + 0.24, y + 1.60 - kick, z - 1.02, 0.42, 0.14, 0.38, 0xf8fafc)

def draw_seats_and_audience(elapsed):
    row_w = COLS * COL_STEP + 0.4
    for r in range(ROWS):
        rz = ROWS_Z[r]
        ry = ROWS_Y[r]
        # Shared stadium riser & velvet bench base per row (fast!)
        cube(0.0, ry - 0.14, rz, row_w, 0.36, 1.55, 0x221528)
        cube(0.0, ry + 0.18, rz, row_w - 0.4, 0.28, 0.62, 0x6b1420)

    for s in g.seats:
        # Crisp individual velvet seatback (highlighted brightly when hovered!)
        is_hov = (g.state == "play" and s.idx == g.hover_seat)
        seat_col = 0xfacc15 if is_hov else 0x991b1b
        cube(s.x, s.y + 0.54, s.z + 0.28, 1.18, 0.74, 0.20, seat_col)
        if is_hov:
            # Subtle vertical selector beam so it's crystal-clear which patron is singled out
            cyl(s.x, s.y + 0.35, s.z, 0.62, 0.08, 0x38bdf8)
        if s.state == "calm" or s.state == "bad":
            draw_patron(s.x, s.y, s.z, s, elapsed, False)

def draw_ceiling_haul(elapsed, ft=-1.0):
    for h in g.ceiling_haul:
        if ft >= 0.0 and ft >= h.drop_delay:
            continue
        sway = math.sin(elapsed * 2.8 + h.phase) * 0.1
        hx = h.cx + sway
        hz = h.cz
        # Upside-down patron stuck to ceiling rafter!
        # Feet stuck up at rafter
        cube(hx - 0.14, h.cy - 0.22, hz, 0.20, 0.24, 0.24, h.shoe_col)
        cube(hx + 0.14, h.cy - 0.22, hz, 0.20, 0.24, 0.24, h.shoe_col)
        # Legs
        cube(hx, h.cy - 0.52, hz, 0.42, 0.44, 0.30, 0x334155)
        # Upside-down torso & head
        cube(hx, h.cy - 1.02, hz, 0.68, 0.62, 0.38, h.shirt_col)
        cube(hx, h.cy - 1.52, hz, 0.44, 0.44, 0.42, h.skin_col)
        top_col = h.hat_col if h.has_hat else h.hair_col
        cube(hx, h.cy - 1.78, hz, 0.48, 0.16, 0.46, top_col)

def draw_claw(elapsed):
    cx, cy, cz = g.claw_x, g.claw_y, g.claw_z
    cable_h = max(0.2, 10.6 - cy)
    cyl(cx, cy + 0.2, cz, 0.06, cable_h, 0x9ca3af)
    cyl(cx, cy - 0.1, cz, 0.36, 0.38, 0xd1d5db)
    cube(cx, cy + 0.28, cz, 0.46, 0.22, 0.46, 0xef4444)

    spread = 0.56 if g.claw_state == "idle" else (0.36 if g.claw_state == "drop" else 0.20)
    for ox, oz in ((-spread, 0.0), (spread, 0.0), (0.0, -spread), (0.0, spread)):
        cube(cx + ox * 0.75, cy - 0.36, cz + oz * 0.75, 0.12, 0.45, 0.12, 0xe5e7eb)
        cube(cx + ox * 0.55, cy - 0.62, cz + oz * 0.55, 0.14, 0.18, 0.14, 0xfacc15)

    if g.claw_state == "lift" and g.grabbed_seat is not None:
        draw_patron(cx, cy - 1.5, cz, g.grabbed_seat, elapsed, True)

# ---------------- MULTI-STAGE KITCHEN FINALE ----------------

def draw_terrarium_shell(lid_open):
    # Soil & moss base tray under the miniature theater
    cube(0.0, -0.75, -3.7, 23.0, 0.9, 20.6, 0x5c3a21)
    cube(0.0, -0.32, -3.7, 22.6, 0.2, 20.2, 0x3f6212)

    # Iron corner pillars & glass highlight strips framing the theater terrarium
    for sx in (-11.1, 11.1):
        for sz in (-13.6, 6.2):
            cube(sx, 5.1, sz, 0.55, 11.4, 0.55, 0x1f2937)
            cube(sx * 0.97, 5.1, sz * 0.97, 0.18, 10.6, 0.18, 0xa5f3fc)
    # Top & bottom horizontal rim bars
    for ry in (-0.3, 10.7):
        cube(0.0, ry, 6.2, 22.4, 0.42, 0.45, 0x1f2937)
        cube(0.0, ry, -13.6, 22.4, 0.42, 0.45, 0x1f2937)
        cube(-11.1, ry, -3.7, 0.45, 0.42, 20.0, 0x1f2937)
        cube(11.1, ry, -3.7, 0.45, 0.42, 20.0, 0x1f2937)

    # Glass terrarium lid (lifts up & tilts back as patrons escape to blender!)
    lid_y = 10.95 + lid_open * 4.5
    lid_z = -3.7 - lid_open * 3.0
    cube(0.0, lid_y, lid_z, 22.4, 0.25, 19.8, 0x67e8f9, rx=-lid_open * 0.55)
    cube(0.0, lid_y + 0.35, lid_z, 2.2, 0.5, 1.2, 0x374151, rx=-lid_open * 0.55)

def draw_kitchen_world():
    # Giant kitchen countertop (y = -1.2)
    cube(18.0, -3.8, -2.0, 120.0, 5.2, 56.0, 0xe2e8f0)
    cube(18.0, -1.2, -2.0, 122.0, 0.45, 58.0, 0xf8fafc)
    # Sunny kitchen backsplash wall + tile grid
    cube(18.0, 22.0, -28.0, 130.0, 52.0, 1.0, 0xfef3c7)
    for tx in range(-6, 14):
        for ty in range(0, 6):
            col = 0xfef9c3 if (tx + ty) % 2 == 0 else 0xfde68a
            cube(tx * 5.2, 2.5 + ty * 4.6, -27.2, 4.9, 4.3, 0.3, col)
    # Giant fridge on far left & wooden upper cabinets on right
    cube(-22.0, 16.0, -18.0, 14.0, 34.0, 14.0, 0xdbeafe)
    cube(-15.5, 18.0, -10.8, 0.8, 7.0, 0.8, 0x94a3b8)
    cube(42.0, 28.0, -21.0, 22.0, 14.0, 10.0, 0xd97706)

def draw_body_part_tumble(h, cx, cy, cz, ft):
    # Recognizeable body parts spinning & tumbling inside the blender!
    blend_u = clamp((ft - 3.25) / 1.75, 0.0, 1.0)
    scale_f = lerp(1.0, 0.45, blend_u)
    ang = ft * h.spin_spd + h.phase
    vortex_r = lerp(0.8, 2.0, math.sin(blend_u * 3.14))
    vx = cx + math.cos(ang) * (abs(h.ox) * 0.65 + vortex_r * 0.55)
    vz = cz + math.sin(ang) * (abs(h.oz) * 0.65 + vortex_r * 0.55)
    vy = cy + math.sin(ang * 1.4) * 1.6 + blend_u * 1.2

    # Head + hair
    cube(vx + 0.55 * scale_f, vy + 0.45 * scale_f, vz, 0.72 * scale_f, 0.72 * scale_f, 0.72 * scale_f, h.skin_col, rx=ang, ry=ang * 0.7)
    cube(vx + 0.55 * scale_f, vy + 0.78 * scale_f, vz, 0.76 * scale_f, 0.25 * scale_f, 0.76 * scale_f, h.hat_col if h.has_hat else h.hair_col, rx=ang, ry=ang * 0.7)
    # Torso
    cube(vx - 0.45 * scale_f, vy - 0.1 * scale_f, vz + 0.25, 0.92 * scale_f, 0.95 * scale_f, 0.58 * scale_f, h.shirt_col, rx=-ang * 0.8, rz=ang)
    # Arm
    cube(vx + 0.15, vy - 0.65 * scale_f, vz - 0.4, 0.28 * scale_f, 0.88 * scale_f, 0.28 * scale_f, h.shirt_col, rz=ang * 1.3)
    # Leg + sneaker
    cube(vx - 0.65 * scale_f, vy + 0.5 * scale_f, vz - 0.35, 0.32 * scale_f, 0.95 * scale_f, 0.32 * scale_f, 0x334155, rx=ang * 1.1)
    cube(vx - 0.65 * scale_f, vy + 0.92 * scale_f, vz - 0.35, 0.38 * scale_f, 0.30 * scale_f, 0.45 * scale_f, h.shoe_col, rx=ang * 1.1)

def draw_giant_blender(ft):
    blending = 3.2 <= ft <= 5.15
    bx = BLENDER_X + (math.sin(ft * 64.0) * 0.24 if blending else 0.0)
    bz = BLENDER_Z + (math.cos(ft * 52.0) * 0.14 if blending else 0.0)

    # Heavy red blender motor base (on counter y = -1.0)
    cyl(bx, -1.0, bz, 4.2, 4.2, 0xdc2626)
    cyl(bx, 3.2, bz, 3.8, 0.7, 0x9ca3af)
    cube(bx, 1.1, bz + 4.0, 2.4, 1.3, 0.5, 0x1f2937)
    cube(bx - 0.6, 1.1, bz + 4.3, 0.55, 0.55, 0.3, 0x22c55e)
    cube(bx + 0.6, 1.1, bz + 4.3, 0.55, 0.55, 0.3, 0xfacc15)

    # Spinning razor blades
    b_ang = ft * (42.0 if blending else 2.5)
    cube(bx, 4.45, bz, 5.6 * abs(math.cos(b_ang)) + 0.6, 0.25, 0.9, 0xe5e7eb)
    cube(bx, 4.45, bz, 0.9, 0.25, 5.6 * abs(math.sin(b_ang)) + 0.6, 0xe5e7eb)

    # Clear open-front glass pitcher frame (rims, 4 slim cyan-glass posts, measurement ticks, handle)
    cyl(bx, 3.9, bz, 4.1, 0.45, 0xcbd5e1)
    cyl(bx, 13.6, bz, 4.4, 0.5, 0xcbd5e1)
    for ox, oz in ((-3.9, -1.5), (3.9, -1.5), (-2.2, 3.4), (2.2, 3.4)):
        cube(bx + ox, 8.75, bz + oz, 0.32, 9.7, 0.32, 0xa5f3fc)
    # Measurement markings on glass side
    for my in (6.0, 8.0, 10.0, 12.0):
        cube(bx - 3.95, my, bz + 0.4, 0.2, 0.16, 0.9, 0xffffff)
    # Big black handle
    cube(bx + 5.2, 8.75, bz, 1.5, 5.8, 0.75, 0x1f2937)

    # Lid opens during patron drop, slams shut at ft=3.2
    lid_y = 14.15 if ft >= 3.2 else 17.6
    lid_tilt = 0.0 if ft >= 3.2 else -0.35
    cyl(bx, lid_y, bz, 4.55, 0.7, 0x1f2937)
    cyl(bx, lid_y + 0.7, bz, 1.2, 0.8, 0xdc2626)

    # Arcing patrons dropping from terrarium ceiling -> blender -> tumbling body parts!
    parts_cap = 0
    for h in g.ceiling_haul:
        if ft < h.drop_delay:
            continue
        drop_dur = 0.75
        if ft < h.drop_delay + drop_dur:
            u = clamp((ft - h.drop_delay) / drop_dur, 0.0, 1.0)
            px = lerp(h.cx, bx + h.ox, u)
            pz = lerp(h.cz, bz + h.oz, u)
            # Parabolic arc up over the glass rim and down into the pitcher
            py = lerp(h.cy, 6.2, u * u) + math.sin(u * 3.14159) * 9.5
            cube(px, py, pz, 0.95, 1.15, 0.65, h.shirt_col, rx=u * 6.0)
            cube(px, py + 0.78, pz, 0.68, 0.68, 0.68, h.skin_col, rx=u * 6.0)
        elif ft < 4.95 and parts_cap < 20:
            parts_cap += 1
            draw_body_part_tumble(h, bx, 6.6, bz, ft)

    # Blended chunky smoothie liquid rising inside the pitcher
    if ft >= 3.35:
        fill_u = clamp((ft - 3.35) / 1.6, 0.05, 1.0)
        liq_h = fill_u * 7.8
        cyl(bx, 4.3, bz, 3.45, liq_h, g.smoothie_col)
        if blending:
            for sp in range(7):
                sa = ft * 16.0 + sp * 0.9
                sy = 4.6 + ((ft * 6.0 + sp * 0.8) % 6.8)
                sphere(bx + math.cos(sa) * 2.5, sy, bz + math.sin(sa) * 2.5, 0.45, g.smoothie_col)

def draw_giant_drinking(ft):
    # Giant full-sized person standing behind the counter, holding the people-smoothie cup & happily slurping!
    sip_u = clamp((ft - 6.0) / 1.5, 0.0, 1.0)
    lean_u = smoothstep((ft - 5.1) / 0.75)
    back_u = smoothstep((ft - 7.35) / 0.35)
    slurping = 6.0 <= ft <= 7.45
    happy = ft >= 7.35

    # Giant person body anchor (standing beside/behind the counter at x = CUP_X + 7.5, z = CUP_Z - 3.0)
    px = CUP_X + 7.5
    pz = CUP_Z - 2.8
    slurp_bob = math.sin(ft * 20.0) * 0.16 if slurping else math.sin(ft * 3.0) * 0.08

    # Lower body / jeans standing behind counter
    cube(px - 2.2, -7.5, pz, 3.6, 12.0, 3.8, 0x1e3a5f)
    cube(px + 2.2, -7.5, pz, 3.6, 12.0, 3.8, 0x1e3a5f)
    # Full giant torso (cheerful polo shirt + gruesome splattered kitchen apron!)
    cube(px, 4.2, pz, 11.4, 12.8, 6.2, 0x3b82f6)
    # White kitchen apron covering chest & belly, splattered with crimson/smoothie chunks!
    cube(px, 3.4, pz + 3.25, 8.2, 11.2, 0.45, 0xf8fafc)
    cube(px - 2.6, 9.8, pz + 3.25, 1.0, 2.2, 0.45, 0xf8fafc)
    cube(px + 2.6, 9.8, pz + 3.25, 1.0, 2.2, 0.45, 0xf8fafc)
    # Gruesome crimson/smoothie splatters on the apron
    cube(px - 1.8, 5.2, pz + 3.55, 2.2, 1.8, 0.15, 0x991b1b)
    cube(px + 1.4, 3.0, pz + 3.55, 2.8, 2.2, 0.15, g.smoothie_col)
    cube(px - 0.5, 1.4, pz + 3.55, 1.5, 2.4, 0.15, 0xb91c1c)
    cube(px + 2.5, 6.1, pz + 3.55, 1.2, 1.2, 0.15, 0xdc2626)

    # Neck
    cyl(px, 10.6, pz + 0.4, 1.85, 2.8, 0xe0ac69)

    # Giant cup lifted slightly by the giant's left hand!
    cup_lift = lean_u * 2.2 - back_u * 0.8
    cx = CUP_X + 0.4
    cy = -0.95 + cup_lift
    cz = CUP_Z + 0.4
    liq_h = lerp(6.8, 0.8, sip_u)

    # Giant Left Arm (reaching from shoulder to grip the smoothie cup!)
    cube(px - 6.4, 6.8, pz + 1.2, 2.8, 7.2, 2.8, 0x3b82f6, rz=0.25)
    cube(px - 7.1, 3.0 + cup_lift * 0.45, pz + 2.8, 2.4, 2.6, 6.4, 0xf5cba7, rx=-0.15)
    # Big fingers gripping around the cup
    for fy in (0.6, 1.8, 3.0):
        cube(cx + 2.8, cy + fy + 1.5, cz + 0.6, 1.4, 0.85, 2.6, 0xf5cba7)
    cube(cx + 2.3, cy + 4.3, cz + 1.8, 1.2, 1.3, 1.6, 0xf5cba7)

    # Giant Right Arm (raised cheerfully — gives an unsettlingly happy THUMBS-UP when finished!)
    if happy:
        cube(px + 6.6, 7.2, pz + 1.2, 2.8, 6.8, 2.8, 0x3b82f6, rz=-0.35)
        cube(px + 7.8, 9.6, pz + 3.6, 2.6, 3.0, 2.6, 0xf5cba7)
        # Giant cheerful thumb sticking straight up
        cube(px + 7.2, 12.2, pz + 3.8, 1.1, 2.6, 1.1, 0xf5cba7)
    else:
        cube(px + 6.5, 5.2, pz + 1.0, 2.8, 8.2, 2.8, 0x3b82f6, rz=-0.18)
        cube(px + 6.8, 0.6, pz + 2.2, 2.6, 2.6, 2.8, 0xf5cba7)

    # Clear cup base, rim & ribs
    cyl(cx, cy, cz, 2.7, 0.4, 0xe2e8f0)
    cyl(cx, cy + 7.75, cz, 3.05, 0.42, 0xf8fafc)
    for ox, oz in ((-2.75, 0.0), (2.75, 0.0), (0.0, -2.75), (0.0, 2.75)):
        cube(cx + ox, cy + 3.85, cz + oz, 0.25, 7.6, 0.25, 0xcbd5e1)

    # Chunky crimson-tinted people smoothie draining down + gruesome recognizable bits floating inside!
    if liq_h > 0.15:
        cyl(cx, cy + 0.4, cz, 2.45, liq_h, g.smoothie_col)
        # Dark crimson swirl & gruesome floating patron bits (tiny shoe + tiny hand poking out of the foam!)
        top_y = cy + 0.4 + liq_h
        cyl(cx, top_y - 0.12, cz, 2.35, 0.28, 0x991b1b)
        # Tiny sneaker bobbing on top of the smoothie
        cube(cx - 0.9, top_y + 0.25, cz + 0.5, 0.65, 0.50, 0.95, 0xfacc15, rx=0.4, rz=-0.3)
        cube(cx - 0.9, top_y + 0.05, cz + 0.5, 0.68, 0.16, 0.98, 0xffffff, rx=0.4, rz=-0.3)
        # Tiny pale hand/arm sticking out of the cup rim!
        cube(cx + 0.85, top_y + 0.55, cz - 0.3, 0.34, 1.15, 0.34, 0xf5cba7, rz=-0.35)
        cube(cx + 1.05, top_y + 1.15, cz - 0.3, 0.46, 0.38, 0.34, 0xf5cba7)

    # Striped red-and-white bendy straw curving from cup into giant's mouth
    for seg in range(7):
        su = seg / 6.0
        sx = cx + 0.4 + su * 3.1
        sy = cy + 5.0 + su * 6.4
        sz = lerp(cz, pz + 3.2, su)
        col = 0xef4444 if seg % 2 == 0 else 0xffffff
        cube(sx, sy, sz, 0.42, 1.15, 0.42, col, rz=-0.42)

    # Chunky crimson smoothie globules racing UP the straw during sipping!
    if slurping:
        for b in range(5):
            bu = (ft * 3.2 + b * 0.20) % 1.0
            bx = cx + 0.4 + bu * 3.1
            by = cy + 5.0 + bu * 6.4
            bz = lerp(cz, pz + 3.2, bu)
            sphere(bx, by, bz + 0.3, 0.34, 0xb91c1c if b % 2 == 0 else g.smoothie_col)

    # GIANT HEAD (attached to full body, leaning down to slurp, then beaming with unhinged joy!)
    gx = lerp(px, px - 2.6, lean_u) + back_u * 2.2
    gy = lerp(15.8, 13.6, lean_u) + back_u * 1.8 + slurp_bob
    gz = lerp(pz + 0.5, pz + 2.2, lean_u) - back_u * 0.8
    head_ry = -0.38 * lean_u + 0.35 * back_u  # turns toward camera when grinning!

    # Head + messy hair + ears
    cube(gx, gy, gz, 6.2, 6.8, 5.6, 0xf5cba7, ry=head_ry)
    cube(gx, gy + 3.55, gz - 0.2, 6.6, 1.7, 6.0, 0x3b2314, ry=head_ry)
    cube(gx - 3.3, gy + 0.1, gz, 0.8, 1.7, 1.2, 0xe0ac69)
    cube(gx + 3.3, gy + 0.1, gz, 0.8, 1.7, 1.2, 0xe0ac69)
    # Nose
    cube(gx - 0.5 * lean_u, gy - 0.1, gz + 3.1, 1.1, 1.3, 1.1, 0xe0ac69)

    # Wide, unblinking manic eyes (or ecstatic rosy-cheeked grin at the end!)
    for ex in (-1.55, 1.35):
        cube(gx + ex, gy + 1.15, gz + 2.85, 1.35, 1.25, 0.35, 0xffffff)
        # Tiny dilated unhinged pupils staring right at the viewer/cup
        py_off = -0.25 if not happy else 0.0
        cube(gx + ex - 0.15 * lean_u, gy + 1.15 + py_off, gz + 3.05, 0.52, 0.52, 0.25, 0x111827)
        # High arched ecstatic eyebrows
        cube(gx + ex, gy + 2.25, gz + 2.95, 1.55, 0.32, 0.35, 0x3b2314)

    # Flushed ecstatic rosy cheeks
    cheek_s = 0.85 if (slurping and math.sin(ft * 14.0) > 0) else 1.25
    cube(gx - 2.1, gy - 0.65, gz + 2.8, 1.2, 0.95, cheek_s * 0.4, 0xf87171)
    cube(gx + 2.0, gy - 0.65, gz + 2.8, 1.2, 0.95, cheek_s * 0.4, 0xf87171)

    # HUGE UNHINGED TOOTHY GRIN + GRUELSOME RED SMOOTHIE DRIBBLING DOWN HIS CHIN!
    mouth_w = 3.6 if happy else (1.5 + abs(math.sin(ft * 16.0)) * 0.4)
    mouth_h = 1.65 if happy else 1.05
    cube(gx - 0.1, gy - 1.75, gz + 2.85, mouth_w, mouth_h, 0.45, 0x5c0a0a)
    # Gleaming white teeth row inside the wide smile
    cube(gx - 0.1, gy - 1.25, gz + 3.02, mouth_w * 0.88, 0.42, 0.22, 0xffffff)
    if happy:
        cube(gx - 0.1, gy - 2.15, gz + 3.02, mouth_w * 0.82, 0.36, 0.22, 0xffffff)
    # Crimson smoothie stains & drips running down his chin & lower lip!
    if ft >= 6.15:
        cube(gx - 1.2, gy - 2.65, gz + 2.95, 0.75, 1.35, 0.35, 0x991b1b)
        cube(gx + 0.9, gy - 2.55, gz + 2.95, 0.65, 1.05, 0.35, g.smoothie_col)
        cube(gx - 0.2, gy - 3.15, gz + 2.95, 0.45, 0.95, 0.35, 0xb91c1c)

def draw_finale_scene():
    ft = g.finale_t

    # Smooth 3-stage camera choreography:
    # 0.0 .. 2.4: Pull out from theater -> reveal glass terrarium on kitchen counter
    # 2.4 .. 5.1: Glide to giant clear blender full of tumbling body parts
    # 5.1 .. 7.8: Glide to giant cup + giant face drinking from striped straw
    if ft < 2.4:
        s = smoothstep(ft / 2.3)
        cx = lerp(CAM_POS[0], 5.5, s)
        cy = lerp(CAM_POS[1], 19.0, s)
        cz = lerp(CAM_POS[2], 37.5, s)
        tx = lerp(CAM_TGT[0], 7.5, s)
        ty = lerp(CAM_TGT[1], 5.5, s)
        tz = lerp(CAM_TGT[2], -2.0, s)
        cfov = lerp(CAM_FOV, 52.0, s)
    elif ft < 5.1:
        s = smoothstep((ft - 2.4) / 0.75)
        cx = lerp(5.5, BLENDER_X, s)
        cy = lerp(19.0, 11.2, s)
        cz = lerp(37.5, 19.5, s)
        tx = lerp(7.5, BLENDER_X, s)
        ty = lerp(5.5, 8.4, s)
        tz = lerp(-2.0, BLENDER_Z, s)
        cfov = lerp(52.0, 50.0, s)
    else:
        s = smoothstep((ft - 5.1) / 0.7)
        cx = lerp(BLENDER_X, CUP_X + 3.5, s)
        cy = lerp(11.2, 10.5, s)
        cz = lerp(19.5, 29.5, s)
        tx = lerp(BLENDER_X, CUP_X + 4.8, s)
        ty = lerp(8.4, 8.2, s)
        tz = lerp(BLENDER_Z, CUP_Z - 1.2, s)
        cfov = 54.0

    cam(cx, cy, cz, tx, ty, tz, cfov)
    fog(0xfff1dc, 65.0, 160.0)
    light(0.35, 0.95, 0.65, 0.55)

    draw_kitchen_world()

    # Draw the theater inside its glass terrarium (skip during late Stage 3 for even faster FPS)
    if ft < 5.8:
        lid_open = smoothstep((ft - 1.6) / 0.65)
        draw_theater_room(show_front_walls=False)
        draw_movie_screen(g.duration + ft)
        draw_seats_and_audience(g.duration + ft)
        draw_ceiling_haul(g.duration + ft, ft=ft)
        draw_terrarium_shell(lid_open)

    draw_giant_blender(ft)
    if ft >= 4.8:
        draw_giant_drinking(ft)

# ---------------- 2D HUD & OVERLAYS ----------------

def draw_seat_cam(hs):
    # Close-up front-of-face Seat Cam showing exactly what the highlighted patron is doing!
    px, py, pw, ph = 236, 26, 80, 86
    rect(px, py, pw, ph, 0xee0b0f1a)
    rect(px, py, pw, 1, 0x64748b)
    rect(px, py + ph - 1, pw, 1, 0x64748b)
    rect(px, py, 1, ph, 0x64748b)
    rect(px + pw - 1, py, 1, ph, 0x64748b)

    # Header bar + blinking REC dot
    rect(px + 1, py + 1, pw - 2, 11, 0xff161e2e)
    if int(g.timer * 4) % 2 == 0:
        rect(px + 4, py + 4, 4, 4, 0xef4444)
    text("SEAT CAM", px + 11, py + 4, 0xe2e8f0, small=True)

    # Viewport interior (px+3..px+77, py+13..py+83)
    vx, vy, vw, vh = px + 3, py + 13, pw - 6, ph - 16
    rect(vx, vy, vw, vh, 0xff181020)
    # Dark velvet seatback behind patron's head
    rect(vx + 8, vy + 10, vw - 16, vh - 10, 0xff6b1420)
    rect(vx + 10, vy + 12, vw - 20, vh - 12, 0xff7f1d1d)

    cx = vx + vw // 2
    cy = vy + 33
    bob = int(math.sin(g.timer * 10.0 + hs.phase) * 1.5) if hs.state == "bad" else 0
    is_phone = (hs.state == "bad" and hs.bad_type == "phone")
    is_talk = (hs.state == "bad" and hs.bad_type == "talk")
    is_legs = (hs.state == "bad" and hs.bad_type == "legs")

    # Shoulders & shirt
    rect(cx - 22, cy + 16, 44, 21, hs.shirt_col)
    # Neck
    rect(cx - 5, cy + 10, 10, 8, hs.skin_col)
    # Front-facing head (bathed in cyan light if staring at a bright phone!)
    face_col = 0xa5f3fc if is_phone else hs.skin_col
    rect(cx - 14, cy - 14 + bob, 28, 26, face_col)

    # Hair or hat on top
    top_col = hs.hat_col if hs.has_hat else hs.hair_col
    if hs.has_hat:
        rect(cx - 17, cy - 17 + bob, 34, 5, top_col)
        rect(cx - 13, cy - 23 + bob, 26, 7, top_col)
    else:
        rect(cx - 15, cy - 19 + bob, 30, 8, top_col)
        rect(cx - 15, cy - 13 + bob, 4, 7, top_col)
        rect(cx + 11, cy - 13 + bob, 4, 7, top_col)

    # Front-facing Eyes & Expression!
    if is_talk:
        # Excited wide eyes + HUGE animated shouting open mouth + yellow sound waves!
        rect(cx - 9, cy - 6 + bob, 6, 5, 0xffffff)
        rect(cx + 3, cy - 6 + bob, 6, 5, 0xffffff)
        rect(cx - 7, cy - 5 + bob, 3, 3, 0x111827)
        rect(cx + 5, cy - 5 + bob, 3, 3, 0x111827)
        # Flapping wide open shouting mouth
        mh = 5 + int(abs(math.sin(g.timer * 20.0)) * 5)
        rect(cx - 8, cy + 2 + bob, 16, mh, 0x450a0a)
        rect(cx - 6, cy + 2 + bob, 12, 2, 0xffffff)
        # Pulsing yellow sound-wave bars radiating from mouth
        wu = int((g.timer * 14.0) % 6)
        rect(cx - 21 - wu, cy - 1 + bob, 4, 2, 0xfacc15)
        rect(cx - 23 - wu, cy + 4 + bob, 5, 2, 0xfacc15)
        rect(cx + 17 + wu, cy - 1 + bob, 4, 2, 0xfacc15)
        rect(cx + 18 + wu, cy + 4 + bob, 5, 2, 0xfacc15)
    elif is_phone:
        # Eyes looking down + HUGE bright glowing smartphone right in front of face!
        rect(cx - 9, cy - 6 + bob, 6, 4, 0xffffff)
        rect(cx + 3, cy - 6 + bob, 6, 4, 0xffffff)
        rect(cx - 7, cy - 4 + bob, 3, 2, 0x0e7490)
        rect(cx + 5, cy - 4 + bob, 3, 2, 0x0e7490)
        # Bright glowing phone screen held up in foreground
        rect(cx - 11, cy + 4, 22, 28, 0x0891b2)
        rect(cx - 9, cy + 6, 18, 24, 0xe0f2fe)
        rect(cx - 7, cy + 9, 14, 5, 0x38bdf8)
        rect(cx - 7, cy + 16, 10, 3, 0x94a3b8)
        rect(cx - 7, cy + 21, 14, 4, 0x22d3ee)
    elif is_legs:
        # Smug half-lidded eyes + TWO HUGE SNEAKERS propped right up in front of camera!
        rect(cx - 9, cy - 6 + bob, 6, 3, 0xffffff)
        rect(cx + 3, cy - 6 + bob, 6, 3, 0xffffff)
        rect(cx - 7, cy - 5 + bob, 3, 2, 0x111827)
        rect(cx + 5, cy - 5 + bob, 3, 2, 0x111827)
        rect(cx - 5, cy + 3 + bob, 10, 2, 0x7c2d12)
        # Two big wiggling sneakers in foreground
        k1 = int(math.sin(g.timer * 10.0 + hs.phase) * 3)
        k2 = -k1
        for sx, ky in ((cx - 22, cy + 8 + k1), (cx + 4, cy + 8 + k2)):
            rect(sx, ky, 18, 22, hs.shoe_col)
            rect(sx, ky + 18, 18, 5, 0xf8fafc)
            rect(sx + 3, ky + 4, 12, 2, 0xf8fafc)
            rect(sx + 3, ky + 9, 12, 2, 0xf8fafc)
    else:
        # Calm quiet moviegoer: peaceful eyes, gentle closed smile, striped popcorn tub!
        rect(cx - 9, cy - 6, 5, 4, 0xffffff)
        rect(cx + 4, cy - 6, 5, 4, 0xffffff)
        rect(cx - 7, cy - 5, 3, 3, 0x111827)
        rect(cx + 5, cy - 5, 3, 3, 0x111827)
        rect(cx - 4, cy + 4, 8, 2, 0x7c2d12)
        # Cute red-and-white popcorn bucket at bottom-left
        rect(vx + 6, vy + 46, 16, 20, 0xef4444)
        rect(vx + 9, vy + 46, 3, 20, 0xffffff)
        rect(vx + 15, vy + 46, 3, 20, 0xffffff)
        rect(vx + 7, vy + 42, 14, 5, 0xfef08a)

def draw_seat_overlays():
    if g.state == "play" and g.hover_seat >= 0:
        hs = g.seats[g.hover_seat]
        if hs.state == "calm" or hs.state == "bad":
            sx, sy, ok = project(hs.x, hs.y + 1.05, hs.z)
            if ok:
                rx = int(sx - 12)
                ry = int(sy - 12)
                col = 0x38bdf8 if int(g.timer * 8) % 2 == 0 else 0xffffff
                rect(rx, ry, 7, 2, col)
                rect(rx, ry, 2, 7, col)
                rect(rx + 17, ry, 7, 2, col)
                rect(rx + 22, ry, 2, 7, col)
                rect(rx, ry + 22, 7, 2, col)
                rect(rx, ry + 17, 2, 7, col)
                rect(rx + 17, ry + 22, 7, 2, col)
                rect(rx + 22, ry + 17, 2, 7, col)
            draw_seat_cam(hs)

    for f in g.floats:
        fx = int(f.x - len(f.txt) * 2)
        fy = int(f.y)
        text(f.txt, fx + 1, fy + 1, 0x000000, small=True)
        text(f.txt, fx, fy, f.col, small=True)

def draw_play_hud():
    rect(0, 0, 320, 22, 0xc0090b12)
    rect(0, 22, 320, 1, 0x334155)

    rem = max(0.0, g.duration - g.timer)
    tcol = 0xf8fafc if rem > 7.0 else 0xf87171
    text(f"TIME {rem:4.1f}s", 6, 5, tcol, small=False)

    hp_pct = int(g.happiness + 0.5)
    hp_col = 0x22c55e if hp_pct >= 65 else (0xfacc15 if hp_pct >= 35 else 0xef4444)
    text(f"HAPPY {hp_pct}%", 112, 3, hp_col, small=True)
    rect(112, 12, 96, 6, 0x1e293b)
    fill_w = int(94 * clamp(g.happiness / 100.0, 0.0, 1.0))
    if fill_w > 0:
        rect(113, 13, fill_w, 4, hp_col)

    text(f"HAUL:{len(g.hauled)}", 224, 3, 0xfde047, small=True)
    text(f"BEST:{g.best}", 224, 12, 0x94a3b8, small=True)

    mname = MOVIES[g.movie_idx]
    mw = (len(mname) + 6) * 4 + 8
    rect(160 - mw // 2, 24, mw, 10, 0xaa000000)
    ctext(f"FILM: {mname}", 25, 0xfbbf24, small=True)

    rect(0, 226, 320, 14, 0xc8090b12)
    ctext("SPOT TALKERS, PHONES, OR FEET UP - AVOID QUIET ONES!", 229, 0xe2e8f0, small=True)

    if g.flash_timer > 0.0:
        rect(0, 22, 320, 3, 0xef4444)
        rect(0, 223, 320, 3, 0xef4444)
        rect(0, 22, 3, 204, 0xef4444)
        rect(317, 22, 3, 204, 0xef4444)

def draw_finale_hud():
    ft = g.finale_t
    rect(0, 0, 320, 22, 0xc0120c18)
    ctext("KITCHEN SMOOTHIE FINALE!", 5, 0xfde047, small=False)
    rect(0, 222, 320, 18, 0xc0120c18)
    if ft < 2.2:
        ctext("WAIT... THE THEATER IS A TERRARIUM?!", 227, 0x67e8f9, small=True)
    elif ft < 3.3:
        ctext(f"DUMPING {len(g.hauled)} PEOPLE INTO THE BLENDER!", 227, 0xffffff, small=True)
    elif ft < 5.15:
        ctext("WHIRRRRR! PUREEING YOUR PATRONS INTO PULP...", 227, 0xf87171, small=True)
    else:
        ctext("WHY IS HE SO HAPPY SLURPING THESE PEOPLE?!", 227, 0xfde047, small=True)

def draw_title_overlay():
    rect(26, 68, 268, 128, 0xb8090c16)
    rect(26, 68, 268, 2, 0xfacc15)
    rect(26, 194, 268, 2, 0xfacc15)

    ctext("CLAW MACHINE", 76, 0xfacc15, small=False)
    ctext("THEATER ETIQUETTE ENFORCER", 92, 0x38bdf8, small=True)

    ctext("15S SHIFT: HOVER TO CHECK THE SEAT CAM!", 109, 0xf8fafc, small=True)
    ctext("CLAW TALKERS / GLOWING PHONES / FEET ON SEATS", 121, 0xfde047, small=True)
    ctext("DON'T CLAW QUIET VIEWERS! HANG 'EM ON THE CEILING!", 133, 0xf87171, small=True)

    pulse = 0xfacc15 if int(g.title_t * 3) % 2 == 0 else 0xffffff
    ctext("CLICK OR PRESS SPACE TO START", 156, pulse, small=False)
    if g.best > 0:
        ctext(f"BEST SCORE: {g.best}", 178, 0x94a3b8, small=True)

def draw_over_overlay():
    rect(24, 20, 272, 178, 0xd80b0e18)
    rect(24, 20, 272, 2, 0x4ade80)
    rect(24, 196, 272, 2, 0x4ade80)

    ctext("SMOOTHIE TASTE RATING", 29, 0xfde047, small=False)
    ctext(g.flavor, 47, 0x38bdf8, small=True)

    rect(136, 61, 48, 16, 0xffffff)
    rect(138, 63, 44, 12, g.smoothie_col)

    sc_col = 0x4ade80 if g.rating_pct >= 70 else (0xfacc15 if g.rating_pct >= 40 else 0xf87171)
    ctext(f"TASTE: {g.rating_pct}%   SCORE: {g.score}", 86, sc_col, small=False)
    if not challenge_mode():
        ctext(f"BEST SCORE: {g.best}", 104, 0xcbd5e1, small=True)

    ctext(f"RUDE VIEWERS CLAWED: {g.good_grabs}", 124, 0x86efac, small=True)
    ctext(f"QUIET VIEWERS ACCIDENTALLY CLAWED: {g.bad_grabs}", 136, 0xfca5a5, small=True)
    ctext(f"SMOOTHIE INGREDIENTS: {len(g.hauled)} PATRONS", 148, 0xfde68a, small=True)

    if not challenge_mode():
        ctext("PRESS SPACE, R, OR CLICK TO PLAY AGAIN", 174, 0xffffff, small=True)

def _draw():
    if g.state == "finale" or g.state == "over":
        cls(0xfef3c7 if g.finale_t > 0.35 else 0x0b0a14)
        draw_finale_scene()
        if g.state == "finale":
            draw_finale_hud()
        else:
            draw_over_overlay()
        return

    cls(0x0b0a14)
    elapsed = g.title_t if g.state == "title" else g.timer
    cam(CAM_POS[0], CAM_POS[1], CAM_POS[2], CAM_TGT[0], CAM_TGT[1], CAM_TGT[2], CAM_FOV)
    fog(0x0b0a14, 32.0, 68.0)
    light(0.2, 0.9, 0.6, 0.55)

    draw_theater_room(show_front_walls=True)
    draw_movie_screen(elapsed)
    draw_seats_and_audience(elapsed)
    draw_ceiling_haul(elapsed)
    draw_claw(elapsed)

    draw_seat_overlays()
    if g.state == "title":
        draw_title_overlay()
    elif g.state == "verb":
        ui_verb_flash("GRAB IT!", "CLAW RUDE VIEWERS, SPARE QUIET ONES!", g.verb_t / 0.9)
    elif g.state == "play":
        draw_play_hud()
