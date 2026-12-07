# LOBES
# Gently hand-pull each client's floppy soft-body ear lobe to their exact length!
#   Click & Drag inside lobe : Pull & stretch like hand-pulled noodles
#   Release                  : Let lobe settle & measure against the ruler
#   Click SUBMIT / Space     : Lock in measurement (complete 5 without snapping!)
import math

SCR_W = 320
SCR_H = 240

ANCHOR_X = 148.0
ANCHOR_Y = 92.0
PX_PER_CM = 8.0
N_NODES = 9

SUBMIT_RECT = (234, 178, 78, 30)

# 5 unique salon clients:
# (name, quote, target_cm, skin, skin_hi, skin_dk, hair, hair_style, cape)
CLIENTS = [
    ("BARRY",     "JUST A LIL TUG!",  6.0,  0xf0c29e, 0xffd8ba, 0xb88462, 0x5c3a22, "flat",   0x3878a8),
    ("MILDRED",   "ELEGANTLY LONG!",  8.5,  0xf6ceb2, 0xffe4ce, 0xc09072, 0xd8dce4, "bun",    0x9a4888),
    ("CHAD",      "MAX HANG BRO!",    10.5, 0xdda278, 0xf2bc94, 0xa26c48, 0xd8a836, "spiky",  0x369668),
    ("GRETA",     "EXACTLY RIGHT!",   7.5,  0xb87c58, 0xd29672, 0x824e32, 0x262228, "bob",    0xc84e46),
    ("LORD LOBE", "NOODLE MASTER!",   13.5, 0xe8b692, 0xfcd0b0, 0xae7c5c, 0x7c3e98, "pomp",   0xd49a28),
]


class Obj:
    pass


g = Obj()
g.best_score = 0


def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def lerp(a, b, k):
    return a + (b - a) * k


def blend_col(c0, c1, k):
    k = clamp(k, 0.0, 1.0)
    r0 = (c0 >> 16) & 0xff
    g0 = (c0 >> 8) & 0xff
    b0 = c0 & 0xff
    r1 = (c1 >> 16) & 0xff
    g1 = (c1 >> 8) & 0xff
    b1 = c1 & 0xff
    r = int(r0 + (r1 - r0) * k)
    gg = int(g0 + (g1 - g0) * k)
    b = int(b0 + (b1 - b0) * k)
    return (r << 16) | (gg << 8) | b


def fmt_cm(val):
    n = int(round(max(0.0, val) * 10.0))
    return str(n // 10) + "." + str(n % 10)


def center_x(s, small=False):
    cw = 4.0 if small else 7.0
    return int(160 - len(s) * cw * 0.5)


def shadow_text(s, x, y, col, small=False):
    text(s, int(x) + 1, int(y) + 1, 0x10141c, small=small)
    text(s, int(x), int(y), col, small=small)


def center_text(s, y, col, small=False):
    shadow_text(s, center_x(s, small), y, col, small=small)


def in_rect(x, y, r):
    return r[0] <= x <= (r[0] + r[2]) and r[1] <= y <= (r[1] + r[3])


# ============================================================================
# FAST 2D DRAWING PRIMITIVES
# ============================================================================

def fill_circle(cx, cy, r, col, step=1):
    cx = int(round(cx))
    cy = int(round(cy))
    ir = int(round(r))
    if ir <= 0:
        rect(cx, cy, 1, 1, col)
        return
    r2 = r * r
    dy = -ir
    while dy <= ir:
        rem = r2 - dy * dy
        if rem > 0.0:
            hw = int(math.sqrt(rem) + 0.5)
            rect(cx - hw, cy + dy, hw * 2 + 1, step, col)
        dy += step


def draw_dashed_hline(x0, x1, y, col, dash=4, gap=3, h=1):
    x = int(x0)
    ex = int(x1)
    yi = int(y)
    while x < ex:
        w = min(dash, ex - x)
        rect(x, yi, w, h, col)
        x += dash + gap


# ============================================================================
# VERLET SOFT-BODY LOBE PHYSICS
# ============================================================================

def init_lobe():
    g.nodes = []
    g.base_rads = [9.2, 8.6, 8.1, 7.8, 7.6, 7.6, 7.9, 8.4, 7.2]
    g.init_seg = 3.2
    g.rest_lens = [g.init_seg for _ in range(N_NODES - 1)]
    g.seg_strains = [0.0 for _ in range(N_NODES - 1)]
    for i in range(N_NODES):
        n = Obj()
        n.x = ANCHOR_X
        n.y = ANCHOR_Y + i * g.init_seg
        n.px = n.x
        n.py = n.y
        n.rad = g.base_rads[i]
        g.nodes.append(n)

    g.grab_idx = -1
    g.tension = 0.0
    g.snapped = False
    g.snap_idx = -1
    g.fallen = []
    g.measured_cm = compute_lobe_cm()
    g.settled_vel = 0.0
    g.stretch_sfx_cd = 0.0
    g.strain_sfx_cd = 0.0


def compute_lobe_cm():
    if not g.nodes:
        return 0.0
    max_y = ANCHOR_Y
    for n in g.nodes:
        bot = n.y + n.rad * 0.85
        if bot > max_y:
            max_y = bot
    return max(0.0, (max_y - ANCHOR_Y) / PX_PER_CM)


def spawn_fx(x, y, col, count=8, spd=50.0, life=0.45, sz=2):
    for _ in range(count):
        a = rnd(6.2831853)
        v = spd * (0.35 + rnd(0.85))
        g.fx.append([x, y, math.cos(a) * v, math.sin(a) * v, col, 0.0, life * (0.7 + rnd(0.5)), sz])


def add_popup(msg, x, y, col, life=1.1):
    g.popups.append([msg, clamp(x, 38.0, 282.0), clamp(y, 26.0, 212.0), col, 0.0, life])


def load_client(idx):
    g.client_idx = idx
    c = CLIENTS[idx]
    g.client = c
    # Slight challenge-mode variance while keeping target neatly inside ruler range
    jitter = (round((rnd(1.0) - 0.5) * 2.0) * 0.5) if challenge_mode() else 0.0
    g.target_cm = clamp(c[2] + jitter, 4.5, 14.2)
    g.mood = "calm"
    g.result_t = 0.0
    g.snap_t = 0.0
    g.last_result = ""
    g.last_pts = 0
    init_lobe()


def trigger_snap(snap_i):
    g.snapped = True
    g.snap_idx = snap_i
    g.grab_idx = -1
    g.mood = "shock"
    g.snap_t = 1.45
    g.shake = 0.45

    # Split chain: upper stays attached to ear & snaps back up; lower falls off!
    top = g.nodes[:snap_i + 1]
    bot = g.nodes[snap_i + 1:]
    sx = g.nodes[snap_i].x
    sy = g.nodes[snap_i].y

    for n in top[1:]:
        n.py = n.y + 5.5  # violent upward recoil!
    for n in bot:
        n.py = n.y - 2.5
        n.px = n.x - (rnd(3.0) - 1.5)

    g.nodes = top
    g.rest_lens = g.rest_lens[:max(0, len(top) - 1)]
    g.seg_strains = [0.0 for _ in range(max(0, len(top) - 1))]
    g.fallen = bot
    g.fallen_lens = [3.2 for _ in range(max(0, len(bot) - 1))]

    spawn_fx(sx, sy, 0xff4858, 14, 75.0, 0.55, 2)
    spawn_fx(sx, sy, 0xffe4c4, 8, 55.0, 0.45, 2)
    sfx("snap", 0.92)
    add_popup("SNAP!! OH NO!!", sx + 10, sy - 10, 0xff4858, 1.35)


def step_verlet(d, mx, my, m_speed):
    substeps = 2
    sd = d / substeps
    grav = 1600.0
    damp = 0.962

    peak_strain = 0.0
    worst_seg = 0

    for _step in range(substeps):
        # 1. Integrate free nodes
        for i in range(1, len(g.nodes)):
            n = g.nodes[i]
            vx = (n.x - n.px) * damp
            vy = (n.y - n.py) * damp
            n.px = n.x
            n.py = n.y
            n.x += vx
            n.y += vy + grav * sd * sd

        # 2. Mouse grab spring pull (hand-pulled noodle pinch!)
        if g.grab_idx >= 1 and g.grab_idx < len(g.nodes):
            gn = g.nodes[g.grab_idx]
            dx = mx - gn.x
            dy = my - gn.y
            dist = math.sqrt(dx * dx + dy * dy)
            max_pull = 5.2
            pull = min(dist * 0.44, max_pull)
            if dist > 0.01:
                ux = dx / dist
                uy = dy / dist
                gn.x += ux * pull
                gn.y += uy * pull
                # Soft fleshy neighbor drag so you pinch a chunk of ear lobe
                if g.grab_idx - 1 >= 1:
                    nb = g.nodes[g.grab_idx - 1]
                    nb.x += ux * pull * 0.28
                    nb.y += uy * pull * 0.28
                if g.grab_idx + 1 < len(g.nodes):
                    nb = g.nodes[g.grab_idx + 1]
                    nb.x += ux * pull * 0.28
                    nb.y += uy * pull * 0.28

        # 3. Iterative distance + bending + plasticity constraints
        for it in range(8):
            g.nodes[0].x = ANCHOR_X
            g.nodes[0].y = ANCHOR_Y
            for i in range(len(g.nodes) - 1):
                a = g.nodes[i]
                b = g.nodes[i + 1]
                dx = b.x - a.x
                dy = b.y - a.y
                dist = math.sqrt(dx * dx + dy * dy)
                if dist < 0.001:
                    dx, dy, dist = 0.0, 0.1, 0.1
                rl = g.rest_lens[i]
                ratio = dist / max(0.5, rl)

                # On first constraint pass, apply hand-pulled noodle plasticity & strain check
                if it == 0 and not g.snapped:
                    # Thin segments (stretched unevenly) have lower snap tolerance!
                    thin_ratio = clamp(b.rad / g.base_rads[min(i + 1, N_NODES - 1)], 0.35, 1.0)
                    if g.grab_idx >= 1 and ratio > 1.14:
                        # Plastic elongation when stretching smoothly
                        excess = dist - rl * 1.14
                        growth = excess * 1.55 * sd
                        # Cap individual segment so it takes gentle multi-segment pulling
                        g.rest_lens[i] = min(22.0, rl + growth)
                        rl = g.rest_lens[i]
                        # Volume conservation: stretched noodle gets thinner!
                        area_k = math.sqrt(g.init_seg / max(g.init_seg, rl))
                        b.rad = clamp(g.base_rads[min(i + 1, N_NODES - 1)] * (0.35 + 0.65 * area_k), 2.8, 10.0)

                    # Strain ramps up when over-stretching OR yanking a skinny spot too fast
                    safe_lim = 1.34 * (0.68 + 0.32 * thin_ratio)
                    local_s = max(0.0, (ratio - safe_lim) / (0.85 * thin_ratio))
                    if g.grab_idx >= 1 and m_speed > 220.0 and ratio > 1.18:
                        local_s += ((m_speed - 220.0) / 360.0) * (1.25 - thin_ratio * 0.4)
                    g.seg_strains[i] = lerp(g.seg_strains[i], clamp(local_s, 0.0, 1.5), 0.35)
                    if local_s > peak_strain:
                        peak_strain = local_s
                        worst_seg = i

                diff = (dist - rl) / dist
                # Elastic stiffness (0.72 allows satisfying fleshy stretchiness!)
                stiff = 0.72
                if i == 0:
                    b.x -= dx * diff * stiff
                    b.y -= dy * diff * stiff
                else:
                    half = 0.5 * stiff
                    a.x += dx * diff * half
                    a.y += dy * diff * half
                    b.x -= dx * diff * half
                    b.y -= dy * diff * half

            # Gentle bending resistance so lobe feels fleshy & smooth, not kinky
            for i in range(1, len(g.nodes) - 1):
                prev_n = g.nodes[i - 1]
                cur_n = g.nodes[i]
                next_n = g.nodes[i + 1]
                mid_x = (prev_n.x + next_n.x) * 0.5
                mid_y = (prev_n.y + next_n.y) * 0.5
                cur_n.x += (mid_x - cur_n.x) * 0.06
                cur_n.y += (mid_y - cur_n.y) * 0.06

            # Keep lobe outside neck & inside play bounds
            for i in range(1, len(g.nodes)):
                n = g.nodes[i]
                if n.x < 120.0:
                    n.x = 120.0
                elif n.x > 218.0:
                    n.x = 218.0
                if n.y < 86.0:
                    n.y = 86.0
                elif n.y > 218.0:
                    n.y = 218.0

        # 4. Also simulate fallen snapped lobe piece if snapped!
        if g.fallen:
            for n in g.fallen:
                vx = (n.x - n.px) * 0.97
                vy = (n.y - n.py) * 0.97
                n.px = n.x
                n.py = n.y
                n.x += vx
                n.y += vy + 420.0 * sd * sd
                if n.y > 218.0:
                    n.y = 218.0
                    n.py = n.y + vy * 0.35
                    n.px = n.x - vx * 0.65
            for _it in range(4):
                for i in range(len(g.fallen) - 1):
                    a = g.fallen[i]
                    b = g.fallen[i + 1]
                    dx = b.x - a.x
                    dy = b.y - a.y
                    dist = math.sqrt(dx * dx + dy * dy)
                    if dist > 0.01:
                        diff = (dist - g.fallen_lens[i]) / dist * 0.5
                        a.x += dx * diff
                        a.y += dy * diff
                        b.x -= dx * diff
                        b.y -= dy * diff

    # Update tension meter
    if not g.snapped:
        if g.grab_idx >= 1 and peak_strain > 0.08:
            g.tension = clamp(g.tension + peak_strain * 1.45 * d, 0.0, 1.05)
            g.stretch_sfx_cd -= d
            if g.stretch_sfx_cd <= 0.0:
                g.stretch_sfx_cd = 0.22
                sfx("stretch", 0.32)
            if g.tension > 0.55:
                g.strain_sfx_cd -= d
                if g.strain_sfx_cd <= 0.0:
                    g.strain_sfx_cd = 0.16
                    sfx("strain", 0.45)
                    wn = g.nodes[min(worst_seg + 1, len(g.nodes) - 1)]
                    spawn_fx(wn.x, wn.y, 0xff5a66, 3, 35.0, 0.24, 2)
        else:
            g.tension = max(0.0, g.tension - 0.85 * d)
            for i in range(len(g.seg_strains)):
                g.seg_strains[i] = max(0.0, g.seg_strains[i] - 2.4 * d)

        if g.tension >= 1.0:
            trigger_snap(worst_seg)
            return

        g.mood = "worry" if g.tension > 0.48 else "calm"

    # Compute average velocity & hanging measured cm
    vel_sum = 0.0
    for n in g.nodes[1:]:
        vel_sum += abs(n.x - n.px) + abs(n.y - n.py)
    g.settled_vel = vel_sum / max(1, len(g.nodes) - 1)
    g.measured_cm = compute_lobe_cm()


# ============================================================================
# LIFECYCLE & SCORING
# ============================================================================

def _init():
    stop_sounds()
    g.state = "title"
    g.fx = []
    g.popups = []
    g.shake = 0.0
    g.score = 0
    g.clients_done = 0
    g.history = []  # [(name, target, actual, pts)]
    g.last_mx = mouse_x()
    g.last_my = mouse_y()
    g.grace_t = 0.20
    g.over_t = 0.0
    load_client(0)
    music("bgm", 0.32)


def start_game():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "play"
    g.fx = []
    g.popups = []
    g.shake = 0.0
    g.score = 0
    g.clients_done = 0
    g.history = []
    g.grace_t = 0.22
    g.over_t = 0.0
    load_client(0)
    sfx("submit", 0.65)
    music("bgm", 0.38)


def submit_current():
    if g.snapped or g.result_t > 0.0 or g.grab_idx >= 1:
        return
    actual = compute_lobe_cm()
    err = abs(actual - g.target_cm)
    pts = max(0, int(round(1000.0 - err * 280.0)))
    g.score += pts
    g.clients_done += 1
    g.history.append((g.client[0], g.target_cm, actual, pts))
    g.last_pts = pts

    if err <= 0.25:
        g.last_result = "PERFECT!"
        col = 0x62f29c
        sfx("perfect", 0.88)
        spawn_fx(ANCHOR_X, ANCHOR_Y + actual * PX_PER_CM, 0x62f29c, 14, 65.0, 0.55, 2)
        spawn_fx(ANCHOR_X, ANCHOR_Y + actual * PX_PER_CM, 0xffdf48, 10, 50.0, 0.50, 2)
    elif err <= 0.65:
        g.last_result = "GREAT!"
        col = 0x46d2ff
        sfx("submit", 0.85)
        spawn_fx(ANCHOR_X, ANCHOR_Y + actual * PX_PER_CM, 0x46d2ff, 10, 55.0, 0.45, 2)
    elif err <= 1.25:
        g.last_result = "DECENT"
        col = 0xffdf48
        sfx("submit", 0.72)
    else:
        g.last_result = "WAY OFF..."
        col = 0xff8058
        sfx("strain", 0.65)

    g.mood = "happy" if err <= 1.25 else "worry"
    add_popup(g.last_result + " +" + str(pts), ANCHOR_X + 18, ANCHOR_Y + actual * PX_PER_CM - 14, col, 1.05)
    g.result_t = 1.05


def finish_run(won):
    g.state = "over"
    g.won = won
    g.over_t = t()
    music(None)
    if won:
        sfx("win", 0.88)
    if g.score > g.best_score:
        g.best_score = g.score
    if challenge_mode():
        detail = (str(g.clients_done) + "/5 LOBES") if won else ("SNAPPED @" + str(g.clients_done + 1))
        challenge_submit(g.score, detail)


def _update():
    d = min(dt(), 0.05)
    g.shake = max(0.0, g.shake - d * 2.2)

    mx = mouse_x()
    my = mouse_y()
    m_speed = math.sqrt((mx - g.last_mx) ** 2 + (my - g.last_my) ** 2) / max(0.004, d)
    g.last_mx = mx
    g.last_my = my

    # Particles
    nfx = []
    for p in g.fx:
        p[0] += p[2] * d
        p[1] += p[3] * d
        p[3] += 90.0 * d
        p[5] += d
        if p[5] < p[6]:
            nfx.append(p)
    g.fx = nfx

    # Popups
    npop = []
    for p in g.popups:
        p[4] += d
        p[2] -= d * 18.0
        if p[4] < p[5]:
            npop.append(p)
    g.popups = npop

    if g.state == "title":
        # Gentle idle sway of demo lobe behind title!
        if len(g.nodes) > 4:
            g.nodes[-1].x += math.sin(t() * 2.8) * 0.03
        step_verlet(d, mx, my, 0.0)
        if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
            start_game()
        return

    if g.state == "over":
        step_verlet(d, mx, my, 0.0)
        if not challenge_mode() and t() - g.over_t > 0.55:
            if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
                start_game()
        return

    if g.grace_t > 0.0:
        g.grace_t -= d

    # Snap defeat beat
    if g.snapped:
        step_verlet(d, mx, my, 0.0)
        g.snap_t -= d
        if g.snap_t <= 0.0:
            finish_run(False)
        return

    # Client submit transition beat
    if g.result_t > 0.0:
        step_verlet(d, mx, my, 0.0)
        g.result_t -= d
        if g.result_t <= 0.0:
            if g.client_idx + 1 >= len(CLIENTS):
                finish_run(True)
            else:
                load_client(g.client_idx + 1)
        return

    # Active play controls
    if g.grace_t <= 0.0:
        # Check Submit button click or Space/Enter
        if (keyp("space") or keyp("enter") or btnp(4)) and g.grab_idx < 0:
            submit_current()
            return
        if mouse_btnp(0):
            if in_rect(mx, my, SUBMIT_RECT):
                submit_current()
                return
            # Try grabbing inside ear lobe (find nearest node 1..N-1 within generous radius)
            best_i = -1
            best_d2 = 9999.0
            for i in range(1, len(g.nodes)):
                n = g.nodes[i]
                dx = mx - n.x
                dy = my - n.y
                d2 = dx * dx + dy * dy
                hit_r = n.rad + 11.0
                if d2 <= hit_r * hit_r and d2 < best_d2:
                    best_d2 = d2
                    best_i = i
            if best_i >= 1:
                g.grab_idx = best_i
                sfx("grab", 0.55)

        if not mouse_btn(0):
            g.grab_idx = -1

    step_verlet(d, mx, my, m_speed)


# ============================================================================
# RENDERING
# ============================================================================

def draw_salon_bg():
    # Cozy retro salon striped wallpaper
    cls(0xebe2d0)
    for x in range(0, SCR_W, 18):
        rect(x, 18, 9, 206, 0xe2d8c4)
    # Wood wainscot trim along bottom
    rect(0, 198, 320, 26, 0xb88c62)
    rect(0, 196, 320, 3, 0x8e6440)


def draw_client(ox, oy):
    name, quote, _, skin, skin_hi, skin_dk, hair, hstyle, cape = g.client
    now = t()

    # Salon chair backrest behind head (right-ish? No, client faces LEFT, chair on left-back? Actually chair behind neck/back!)
    # Let's draw shoulders & barber cape at bottom-left
    rect(int(12 + ox), int(152 + oy), 96, 72, cape)
    rect(int(12 + ox), int(152 + oy), 96, 5, 0xffffff)  # crisp white neck towel strip

    # Neck
    rect(int(56 + ox), int(116 + oy), 42, 42, skin_dk)
    rect(int(60 + ox), int(114 + oy), 36, 40, skin)

    # Head silhouette facing LEFT (crisp charming cartoon profile!)
    fill_circle(76 + ox, 78 + oy, 42, skin_dk, step=2)
    fill_circle(78 + ox, 77 + oy, 40, skin, step=2)

    # Nose protruding to the left
    fill_circle(38 + ox, 84 + oy, 9, skin_dk, step=1)
    fill_circle(40 + ox, 83 + oy, 8, skin, step=1)
    # Cheek highlight
    fill_circle(58 + ox, 88 + oy, 8, skin_hi, step=1)

    # Eye + expressive brow + mouth!
    ex = int(54 + ox)
    ey = int(72 + oy)
    blink = (int(now * 0.65) % 5 == 0) and (now % 1.0 < 0.12) and g.mood == "calm"
    if g.mood == "happy":
        # Happy curved squint eye
        rect(ex - 4, ey, 9, 2, 0x241e22)
        rect(ex - 5, ey + 1, 2, 2, 0x241e22)
        rect(ex + 4, ey + 1, 2, 2, 0x241e22)
    elif blink:
        rect(ex - 4, ey + 1, 8, 2, 0x241e22)
    else:
        ew = 9 if g.mood in ("worry", "shock") else 7
        rect(ex - 4, ey - 3, ew, 7, 0xffffff)
        rect(ex - 3, ey - 1, 4, 4, 0x221e28)
        rect(ex - 3, ey - 1, 1, 1, 0xffffff)

    # Eyebrow
    if g.mood == "worry":
        rect(ex - 5, ey - 8, 10, 2, hair)
        rect(ex + 2, ey - 10, 4, 2, hair)
    elif g.mood == "shock":
        rect(ex - 6, ey - 11, 11, 2, hair)
    else:
        rect(ex - 5, ey - 7, 9, 2, hair)

    # Mouth
    mx_p = int(44 + ox)
    my_p = int(102 + oy)
    if g.mood == "shock":
        fill_circle(mx_p + 4, my_p + 1, 6, 0x42141e, step=1)
        fill_circle(mx_p + 4, my_p + 3, 3, 0xd85868, step=1)
    elif g.mood == "worry":
        rect(mx_p, my_p, 12, 2, 0x6c3834)
        rect(mx_p + 2, my_p - 2, 8, 2, 0x6c3834)
    elif g.mood == "happy":
        rect(mx_p, my_p - 1, 13, 3, 0x5c2c2c)
        rect(mx_p + 2, my_p + 1, 9, 2, 0xffffff)
    else:
        rect(mx_p + 1, my_p, 11, 2, 0x7c4840)

    # Distinct Hair Styles!
    if hstyle == "flat":
        rect(int(38 + ox), int(30 + oy), 76, 20, hair)
        rect(int(88 + ox), int(36 + oy), 32, 34, hair)
    elif hstyle == "bun":
        fill_circle(76 + ox, 44 + oy, 30, hair, step=2)
        fill_circle(114 + ox, 42 + oy, 15, hair, step=1)
    elif hstyle == "spiky":
        rect(int(42 + ox), int(34 + oy), 70, 16, hair)
        for sx in range(42, 108, 12):
            rect(int(sx + ox), int(24 + oy), 8, 14, hair)
            rect(int(sx + 2 + ox), int(20 + oy), 4, 8, hair)
    elif hstyle == "bob":
        fill_circle(78 + ox, 48 + oy, 36, hair, step=2)
        rect(int(84 + ox), int(48 + oy), 34, 62, hair)
    elif hstyle == "pomp":
        fill_circle(60 + ox, 34 + oy, 22, hair, step=1)
        fill_circle(84 + ox, 40 + oy, 24, hair, step=1)
        rect(int(88 + ox), int(42 + oy), 28, 32, hair)

    # Detailed OUTER EAR CARTILAGE sitting right on the right side of the head!
    # Connects seamlessly to the Verlet soft-body ear lobe anchored at (148, 92)!
    ear_cx = 136 + ox
    ear_cy = 76 + oy
    # Ear stem connecting head to ear
    rect(int(108 + ox), int(60 + oy), 28, 34, skin)
    # Outer cartilage helix
    fill_circle(ear_cx + 4, ear_cy, 22, skin_dk, step=1)
    fill_circle(ear_cx + 3, ear_cy, 20, skin, step=1)
    fill_circle(ear_cx + 12, ear_cy - 6, 10, skin_hi, step=1)
    # Inner ear cavity shadow & ridge
    fill_circle(ear_cx + 3, ear_cy + 1, 12, skin_dk, step=1)
    fill_circle(ear_cx + 1, ear_cy + 2, 7, blend_col(skin_dk, 0x381e14, 0.35), step=1)
    # Tragus bump
    fill_circle(ear_cx - 4, ear_cy + 4, 6, skin, step=1)


def draw_lobe_chain(nodes, strains, ox, oy):
    if not nodes:
        return
    skin = g.client[3]
    skin_hi = g.client[4]
    skin_dk = g.client[5]

    # Pass 1: Dark fleshy outline along interpolated soft-body capsules
    for i in range(len(nodes)):
        n = nodes[i]
        fill_circle(n.x + ox, n.y + oy, n.rad + 1.5, skin_dk, step=1)
        if i + 1 < len(nodes):
            b = nodes[i + 1]
            for s in (0.33, 0.67):
                ix = lerp(n.x, b.x, s)
                iy = lerp(n.y, b.y, s)
                ir = lerp(n.rad, b.rad, s)
                fill_circle(ix + ox, iy + oy, ir + 1.5, skin_dk, step=1)

    # Pass 2: Inner fleshy fill (flushing red when strained!)
    for i in range(len(nodes)):
        n = nodes[i]
        st = strains[min(i, len(strains) - 1)] if strains else 0.0
        col = blend_col(skin, 0xff3c48, clamp(st * 0.85 + g.tension * 0.35, 0.0, 0.90))
        fill_circle(n.x + ox, n.y + oy, n.rad, col, step=1)
        if i + 1 < len(nodes):
            b = nodes[i + 1]
            for s in (0.33, 0.67):
                ix = lerp(n.x, b.x, s)
                iy = lerp(n.y, b.y, s)
                ir = lerp(n.rad, b.rad, s)
                fill_circle(ix + ox, iy + oy, ir, col, step=1)

    # Pass 3: Soft warm specular sheen on the fleshy front edge
    for i in range(1, len(nodes)):
        n = nodes[i]
        if n.rad >= 3.5:
            fill_circle(n.x + n.rad * 0.28 + ox, n.y - n.rad * 0.12 + oy, max(1.5, n.rad * 0.32), skin_hi, step=1)


def draw_ruler_and_guides():
    # Vertical brass salon ruler right beside the lobe!
    rx = 198
    ry = int(ANCHOR_Y)
    rh = int(15.0 * PX_PER_CM) + 4
    rect(rx, ry - 4, 28, rh + 6, 0x806224)
    rect(rx + 1, ry - 3, 26, rh + 4, 0xdcb454)
    rect(rx + 2, ry - 2, 4, rh + 2, 0xf2d074)

    for half_cm in range(0, 31):
        cm = half_cm * 0.5
        ty = int(round(ANCHOR_Y + cm * PX_PER_CM))
        if half_cm % 2 == 0:
            tw = 9 if (half_cm % 4 == 0) else 6
            rect(rx + 1, ty, tw, 1, 0x483210)
            if half_cm % 4 == 0:
                text(str(int(cm)), rx + 12, ty - 2, 0x3c280c, small=True)
        else:
            rect(rx + 1, ty, 3, 1, 0x6e501c)

    # Target horizontal laser guide line across the lobe & ruler
    tgt_y = int(round(ANCHOR_Y + g.target_cm * PX_PER_CM))
    rect(122, tgt_y - 2, 76, 5, 0x3662f29c)
    draw_dashed_hline(122, 226, tgt_y, 0x26b868, dash=5, gap=3, h=1)
    # Target arrow pointer on ruler
    rect(rx - 5, tgt_y - 2, 5, 5, 0x26b868)
    rect(rx - 3, tgt_y - 1, 3, 3, 0x8affb8)

    # Live cyan measurement caliper line when released (or faint while dragging)
    if not g.snapped:
        cur_y = int(round(ANCHOR_Y + g.measured_cm * PX_PER_CM))
        cur_y = clamp(cur_y, int(ANCHOR_Y), 220)
        line_col = 0x24a8f0 if g.grab_idx < 0 else 0x7060b8e8
        draw_dashed_hline(128, rx + 2, cur_y, line_col, dash=3, gap=3, h=1)
        if g.grab_idx < 0:
            cm_s = fmt_cm(g.measured_cm) + "CM"
            rect(112, cur_y - 4, 24, 9, 0xd8101824)
            text(cm_s, 114, cur_y - 2, 0x68e0ff, small=True)


def draw_right_panel():
    name, quote, _, _, _, _, _, _, _ = g.client
    now = t()

    # Client speech bubble / order card
    rect(232, 24, 82, 78, 0xe8141c2c)
    rect(232, 24, 82, 2, 0xffdf48)
    shadow_text(name, 237, 30, 0xffdf48, small=True)
    text(quote, 237, 40, 0xd8e8f8, small=True)
    rect(236, 51, 74, 1, 0x304864)
    text("TARGET:", 237, 56, 0x88b4d8, small=True)
    shadow_text(fmt_cm(g.target_cm) + " CM", 237, 65, 0x62f29c)
    text("NOW: " + fmt_cm(g.measured_cm) + "CM", 237, 83, 0x46d2ff, small=True)
    # Indicator if currently close!
    diff = abs(g.measured_cm - g.target_cm)
    if not g.snapped and g.grab_idx < 0 and diff <= 0.35:
        text("SPOT ON!", 237, 92, 0x62f29c, small=True)

    # Tension / Snap Risk meter
    rect(232, 108, 82, 62, 0xe8141c2c)
    rect(232, 108, 82, 2, 0xff5a66 if g.tension > 0.6 else 0x46d2ff)
    lbl_col = 0xff4858 if (g.tension > 0.65 and int(now * 8.0) % 2 == 0) else 0xd8e8f8
    shadow_text("SNAP RISK", 242, 114, lbl_col, small=True)
    # Meter track
    rect(240, 125, 66, 14, 0x1e2836)
    fill_w = int(round(clamp(g.tension, 0.0, 1.0) * 62.0))
    if fill_w > 0:
        mcol = 0x62f29c if g.tension < 0.4 else (0xffc848 if g.tension < 0.7 else 0xff4252)
        rect(242, 127, fill_w, 10, mcol)
    if g.tension > 0.68:
        text("EASY! SLOW DOWN!", 236, 145, 0xff5a66, small=True)
    elif g.grab_idx >= 1:
        text("PULLING...", 252, 145, 0xffdf48, small=True)
    else:
        text("DRAG LOBE TO PULL", 236, 145, 0x9ab8d4, small=True)
    text("RELEASE=MEASURE", 238, 157, 0x7ca0c0, small=True)

    # SUBMIT button
    bx, by, bw, bh = SUBMIT_RECT
    mx = mouse_x()
    my = mouse_y()
    hov = in_rect(mx, my, SUBMIT_RECT) and g.grab_idx < 0 and not g.snapped and g.result_t <= 0.0
    can_sub = (g.grab_idx < 0 and not g.snapped and g.result_t <= 0.0)
    if not can_sub:
        bcol = 0x384654
        bhi = 0x526274
    elif hov:
        bcol = 0x38d878
        bhi = 0x86ffb8
    else:
        bcol = 0x26a85c
        bhi = 0x62f29c
    rect(bx, by + 2, bw, bh, 0x0c1614)
    rect(bx, by, bw, bh, bcol)
    rect(bx, by, bw, 2, bhi)
    shadow_text("SUBMIT", bx + 18, by + 5, 0xffffff)
    text("[SPACE]", bx + 24, by + 19, 0xd8ffe8, small=True)


def draw_hand_cursor():
    if g.state != "play":
        return
    mx = int(mouse_x())
    my = int(mouse_y())
    if g.grab_idx >= 1:
        # Pinched fingers gripping the lobe!
        fill_circle(mx, my, 4.5, 0xffd2a8, step=1)
        rect(mx - 4, my - 1, 9, 2, 0x9c6844)
        rect(mx - 1, my - 4, 2, 9, 0x9c6844)
    else:
        # Open salon pinch cursor
        rect(mx - 5, my - 1, 4, 2, 0xffffff)
        rect(mx + 2, my - 1, 4, 2, 0xffffff)
        rect(mx - 1, my - 5, 2, 4, 0xffffff)
        rect(mx - 1, my + 2, 2, 4, 0xffffff)
        rect(mx, my, 1, 1, 0xffdf48)


def draw_hud():
    now = t()

    if g.state == "title":
        rect(0, 0, 320, 240, 0x5c0c1018)
        rect(26, 26, 268, 72, 0xe8141c2a)
        rect(26, 26, 268, 3, 0xff94a8)
        rect(26, 96, 268, 2, 0x38506c)
        center_text("BOUTIQUE EAR SALON", 34, 0xff94a8, small=True)
        center_text("LOBES", 46, 0xffdf48)
        center_text("HAND-PULL EACH CLIENT'S EAR LOBE TO TARGET CM!", 66, 0xe0ecf8, small=True)
        center_text("PULL TOO HARD OR FAST AND IT SNAPS!", 77, 0xff6e78, small=True)

        rect(26, 152, 268, 64, 0xe8141c2a)
        rect(26, 152, 268, 2, 0x62f29c)
        center_text("CLICK & DRAG LOBE: STRETCH LIKE NOODLES", 160, 0xffffff, small=True)
        center_text("RELEASE: MEASURE   -   SUBMIT / SPACE: FINISH", 171, 0x46d2ff, small=True)
        pulse = (int(now * 3.0) % 2) == 0
        center_text("CLICK OR PRESS SPACE TO START", 187, 0x62f29c if pulse else 0x3ac272)
        if g.best_score > 0:
            center_text("BEST: " + str(g.best_score), 203, 0xffdf48, small=True)
        return

    # Top HUD bar
    rect(0, 0, 320, 18, 0xdc101622)
    rect(0, 18, 320, 1, 0x3a526e)
    shadow_text("CLIENT " + str(g.client_idx + 1) + "/5", 6, 3, 0xff94a8)
    center_text("GOAL: " + fmt_cm(g.target_cm) + " CM", 3, 0x62f29c)
    sc_s = "PTS:" + str(g.score)
    shadow_text(sc_s, 314 - len(sc_s) * 7, 3, 0xffdf48)

    # Bottom tip strip
    rect(0, 224, 320, 16, 0xdc101622)
    rect(0, 223, 320, 1, 0x3a526e)
    center_text("DRAG LOBE GENTLY (WORK TOP & BOTTOM!) - RELEASE TO MEASURE", 229, 0xd8e8f8, small=True)

    # Popups
    for p in g.popups:
        msg, px, py, col, age, life = p
        shadow_text(msg, px - len(msg) * 2.0, py, col, small=True)

    # Game Over / Complete summary
    if g.state == "over":
        rect(0, 0, 320, 240, 0xaa080d16)
        rect(30, 26, 260, 184, 0xee121a2a)
        rect(30, 26, 260, 3, 0x62f29c if g.won else 0xff4858)
        rect(30, 208, 260, 2, 0x304864)

        if g.won:
            center_text("SALON SHIFT COMPLETE!", 36, 0x62f29c)
        else:
            center_text("LOBE SNAPPED!!", 36, 0xff5262)

        center_text("TOTAL SCORE: " + str(g.score), 56, 0xffdf48)
        # Per-client accuracy breakdown
        y_row = 78
        for h_name, h_tgt, h_act, h_pts in g.history:
            row = h_name + ": " + fmt_cm(h_act) + "/" + fmt_cm(h_tgt) + "CM  +" + str(h_pts)
            center_text(row, y_row, 0xd8e8f8, small=True)
            y_row += 12
        if not g.won:
            center_text(g.client[0] + ": SNAPPED!! (0 PTS)", y_row, 0xff6e78, small=True)

        center_text("BEST: " + str(g.best_score), 160, 0xffdf48, small=True)
        if not challenge_mode():
            pulse = (int(now * 3.0) % 2) == 0
            center_text("CLICK OR SPACE TO PLAY AGAIN", 180, 0x62f29c if pulse else 0x3ac272)


def _draw():
    ox = (rnd(2.0) - 1.0) * g.shake * 5.0 if g.shake > 0.01 else 0.0
    oy = (rnd(2.0) - 1.0) * g.shake * 5.0 if g.shake > 0.01 else 0.0

    draw_salon_bg()
    draw_client(ox, oy)
    draw_ruler_and_guides()
    draw_lobe_chain(g.nodes, g.seg_strains, ox, oy)
    if g.fallen:
        draw_lobe_chain(g.fallen, [], ox, oy)

    # Particles
    for p in g.fx:
        rect(int(p[0] + ox), int(p[1] + oy), p[7], p[7], p[4])

    if g.state != "title":
        draw_right_panel()
    draw_hud()
    draw_hand_cursor()
