# LOBES
# Gently hand-pull each client's floppy soft-body ear lobe to their exact target length!
#   Click & Drag lobe        : Pull down to stretch LENGTH
#   Release                  : Let lobe settle & measure against the ruler
#   Click SUBMIT / Space     : Lock in measurement (complete 5 without snapping!)
import math
from pyx_ui import ui_verb_flash
from pyx_score import fmt_detail

SCR_W = 320
SCR_H = 240

# Ear-lobe root attachment points (left = jaw/tragus side, right = lower helix tail)
ROOT_LX = 128.0
ROOT_LY = 91.0
ROOT_RX = 146.0
ROOT_RY = 88.0
ANCHOR_X = (ROOT_LX + ROOT_RX) * 0.5   # 137.0
ANCHOR_Y = (ROOT_LY + ROOT_RY) * 0.5   # 89.5

PX_PER_CM = 8.0
N_ROWS = 6
INIT_V_SEG = 5.0
EDGE_RAD = 3.0
TIP_RAD = 4.5

SUBMIT_RECT = (234, 178, 78, 30)

# 5 unique salon clients:
# (name, quote, target_len_cm, target_wid_cm, skin, skin_hi, skin_dk, hair, hair_style, cape)
CLIENTS = [
    ("BARRY",     "CLASSIC DROP!",    5.8, 3.4, 0xf0c29e, 0xffd8ba, 0xb88462, 0x5c3a22, "flat",   0x3878a8),
    ("MILDRED",   "WIDE PADDLE!",     7.2, 4.6, 0xf6ceb2, 0xffe4ce, 0xc09072, 0xd8dce4, "bun",    0x9a4888),
    ("CHAD",      "SKINNY NOODLE!",  10.5, 2.5, 0xdda278, 0xf2bc94, 0xa26c48, 0xd8a836, "spiky",  0x369668),
    ("GRETA",     "EXTRA WIDE!",      8.4, 5.4, 0xb87c58, 0xd29672, 0x824e32, 0x262228, "bob",    0xc84e46),
    ("LORD LOBE", "THE GRAND FLAP!", 11.8, 5.8, 0xe8b692, 0xfcd0b0, 0xae7c5c, 0x7c3e98, "pomp",   0xd49a28),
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


def fill_ellipse(cx, cy, rx, ry, col, step=1):
    cx = int(round(cx))
    cy = int(round(cy))
    iry = int(round(ry))
    if iry <= 0 or rx <= 0.5:
        rect(cx, cy, 1, 1, col)
        return
    inv_ry2 = 1.0 / (ry * ry)
    dy = -iry
    while dy <= iry:
        rem = 1.0 - (dy * dy) * inv_ry2
        if rem > 0.0:
            hw = int(rx * math.sqrt(rem) + 0.5)
            rect(cx - hw, cy + dy, hw * 2 + 1, step, col)
        dy += step


def fill_quad(x0, y0, x1, y1, x2, y2, x3, y3, col):
    # Scanline convex/simple quad rasterizer (p0=TL, p1=TR, p2=BR, p3=BL)
    min_y = int(math.floor(min(y0, y1, y2, y3)))
    max_y = int(math.ceil(max(y0, y1, y2, y3)))
    if max_y < 0 or min_y >= SCR_H:
        return
    min_y = max(0, min_y)
    max_y = min(SCR_H - 1, max_y)
    edges = (
        (x0, y0, x1, y1),
        (x1, y1, x2, y2),
        (x2, y2, x3, y3),
        (x3, y3, x0, y0),
    )
    for y in range(min_y, max_y + 1):
        fy = y + 0.5
        xl = 9999.0
        xr = -9999.0
        hit = False
        for ax, ay, bx, by in edges:
            if (ay <= fy < by) or (by <= fy < ay):
                k = (fy - ay) / (by - ay)
                ix = ax + (bx - ax) * k
                if ix < xl:
                    xl = ix
                if ix > xr:
                    xr = ix
                hit = True
        if hit and xr >= xl:
            ixl = int(math.floor(xl))
            ixr = int(math.ceil(xr))
            rect(ixl, y, max(1, ixr - ixl), 1, col)


def draw_dashed_hline(x0, x1, y, col, dash=4, gap=3, h=1):
    x = int(x0)
    ex = int(x1)
    yi = int(y)
    while x < ex:
        w = min(dash, ex - x)
        rect(x, yi, w, h, col)
        x += dash + gap


def draw_dashed_vline(x, y0, y1, col, dash=4, gap=3, w=1):
    xi = int(x)
    y = int(y0)
    ey = int(y1)
    while y < ey:
        h = min(dash, ey - y)
        rect(xi, y, w, h, col)
        y += dash + gap


# ============================================================================
# 2D VERLET SOFT-BODY LOBE MESH (LENGTH + WIDTH STRETCHING)
# ============================================================================

def make_node(x, y):
    n = Obj()
    n.x = x
    n.y = y
    n.px = x
    n.py = y
    return n


def init_lobe():
    g.L = []
    g.R = []
    g.base_h = [18.0, 17.5, 17.0, 16.5, 15.0, 10.5]
    g.h_rest = [w for w in g.base_h]
    g.v_rest_L = [INIT_V_SEG for _ in range(N_ROWS - 1)]
    g.v_rest_R = [INIT_V_SEG for _ in range(N_ROWS - 1)]
    g.row_strains = [0.0 for _ in range(N_ROWS)]

    for i in range(N_ROWS):
        if i == 0:
            lx, ly = ROOT_LX, ROOT_LY
            rx, ry = ROOT_RX, ROOT_RY
        else:
            hw = g.base_h[i] * 0.5
            ly = ANCHOR_Y + i * INIT_V_SEG
            ry = ly
            lx = ANCHOR_X - hw
            rx = ANCHOR_X + hw
        g.L.append(make_node(lx, ly))
        g.R.append(make_node(rx, ry))

    g.grab_row = -1
    g.grab_side = 0  # -1 = left edge, 0 = center/bottom, +1 = right edge
    g.tension = 0.0
    g.snapped = False
    g.snap_row = -1
    g.fallen_L = []
    g.fallen_R = []
    g.fallen_v = []
    g.fallen_h = []

    g.measured_len = compute_lobe_len_cm()
    g.measured_wid = compute_lobe_wid_cm()
    g.settled_vel = 0.0
    g.stretch_sfx_cd = 0.0
    g.strain_sfx_cd = 0.0


def compute_lobe_len_cm():
    if not g.L:
        return 0.0
    max_y = ANCHOR_Y
    for i in range(len(g.L)):
        rad = TIP_RAD if i == len(g.L) - 1 else EDGE_RAD
        ly = g.L[i].y + rad
        ry = g.R[i].y + rad
        if ly > max_y:
            max_y = ly
        if ry > max_y:
            max_y = ry
    return max(0.0, (max_y - ANCHOR_Y) / PX_PER_CM)


def compute_lobe_wid_cm():
    n = len(g.L)
    if n < 2:
        return 0.0
    # Measure average outer width across the main body rows (rows 2..n-2, or 1..n-1 if shorter)
    if n >= 5:
        rows = (2, 3, 4)
    else:
        rows = range(1, n)
    w_sum = 0.0
    cnt = 0
    for i in rows:
        span = abs(g.R[i].x - g.L[i].x) + EDGE_RAD * 2.0
        w_sum += span
        cnt += 1
    if cnt == 0:
        return 0.0
    return max(0.0, (w_sum / cnt) / PX_PER_CM)


def spawn_fx(x, y, col, count=8, spd=50.0, life=0.45, sz=2):
    for _ in range(count):
        a = rnd(6.2831853)
        v = spd * (0.35 + rnd(0.85))
        g.fx.append([x, y, math.cos(a) * v, math.sin(a) * v, col, 0.0, life * (0.7 + rnd(0.5)), sz])


def add_popup(msg, x, y, col, life=1.1):
    g.popups.append([msg, clamp(x, 42.0, 276.0), clamp(y, 26.0, 212.0), col, 0.0, life])


def load_client(idx):
    g.client_idx = idx
    c = CLIENTS[idx]
    g.client = c
    if challenge_mode():
        lj = round((rnd(1.0) - 0.5) * 2.0) * 0.5
        wj = round((rnd(1.0) - 0.5) * 2.0) * 0.3
    else:
        lj = 0.0
        wj = 0.0
    g.target_len = clamp(c[2] + lj, 5.0, 12.8)
    g.target_wid = clamp(c[3] + wj, 2.4, 6.0)
    g.mood = "calm"
    g.result_t = 0.0
    g.snap_t = 0.0
    g.last_result = ""
    g.last_pts = 0
    init_lobe()


def trigger_snap(snap_row):
    snap_row = clamp(snap_row, 0, max(0, len(g.L) - 2))
    g.snapped = True
    g.snap_row = snap_row
    g.grab_row = -1
    g.grab_side = 0
    g.mood = "shock"
    g.snap_t = 1.45
    g.shake = 0.48

    top_L = g.L[:snap_row + 1]
    top_R = g.R[:snap_row + 1]
    bot_L = g.L[snap_row + 1:]
    bot_R = g.R[snap_row + 1:]

    sx = (g.L[snap_row].x + g.R[snap_row].x) * 0.5
    sy = (g.L[snap_row].y + g.R[snap_row].y) * 0.5

    for n in top_L[1:]:
        n.py = n.y + 5.5
    for n in top_R[1:]:
        n.py = n.y + 5.5
    for n in bot_L:
        n.py = n.y - 2.2
        n.px = n.x - (rnd(3.0) - 1.5)
    for n in bot_R:
        n.py = n.y - 2.2
        n.px = n.x - (rnd(3.0) - 1.5)

    g.fallen_L = bot_L
    g.fallen_R = bot_R
    g.fallen_v = g.v_rest_L[snap_row + 1:]
    g.fallen_h = g.h_rest[snap_row + 1:]

    g.L = top_L
    g.R = top_R
    n_top = len(top_L)
    g.v_rest_L = g.v_rest_L[:max(0, n_top - 1)]
    g.v_rest_R = g.v_rest_R[:max(0, n_top - 1)]
    g.h_rest = g.h_rest[:n_top]
    g.row_strains = [0.0 for _ in range(n_top)]

    spawn_fx(sx, sy, 0xff4858, 14, 75.0, 0.55, 2)
    spawn_fx(sx, sy, 0xffe4c4, 8, 55.0, 0.45, 2)
    sfx("snap", 0.92)
    add_popup("SNAP!! OH NO!!", sx + 10, sy - 10, 0xff4858, 1.35)


def solve_dist(a, b, rest_len, stiff, pin_a=False, pin_b=False):
    dx = b.x - a.x
    dy = b.y - a.y
    dist = math.sqrt(dx * dx + dy * dy)
    if dist < 0.001:
        return
    diff = (dist - rest_len) / dist * stiff
    if pin_a and not pin_b:
        b.x -= dx * diff
        b.y -= dy * diff
    elif pin_b and not pin_a:
        a.x += dx * diff
        a.y += dy * diff
    elif not pin_a and not pin_b:
        half = diff * 0.5
        a.x += dx * half
        a.y += dy * half
        b.x -= dx * half
        b.y -= dy * half


def apply_grab_pull(mx, my, n_rows):
    gi = g.grab_row
    if gi < 1 or gi >= n_rows:
        return
    gl = g.L[gi]
    gr = g.R[gi]
    max_pull = 5.0

    if g.grab_side == 0:
        dx = mx - (gl.x + gr.x) * 0.5
        dy = my - (gl.y + gr.y) * 0.5
        dist = math.sqrt(dx * dx + dy * dy)
        if dist > 0.01:
            pull = min(dist * 0.44, max_pull)
            ux = dx / dist
            uy = dy / dist
            gl.x += ux * pull
            gl.y += uy * pull
            gr.x += ux * pull
            gr.y += uy * pull
            for nb in (gi - 1, gi + 1):
                if 1 <= nb < n_rows:
                    g.L[nb].x += ux * pull * 0.28
                    g.L[nb].y += uy * pull * 0.28
                    g.R[nb].x += ux * pull * 0.28
                    g.R[nb].y += uy * pull * 0.28
    elif g.grab_side == 1:
        dx = mx - gr.x
        dy = my - gr.y
        dist = math.sqrt(dx * dx + dy * dy)
        if dist > 0.01:
            pull = min(dist * 0.46, max_pull)
            ux = dx / dist
            uy = dy / dist
            gr.x += ux * pull
            gr.y += uy * pull
            for nb in (gi - 1, gi + 1):
                if 1 <= nb < n_rows:
                    g.R[nb].x += ux * pull * 0.34
                    g.R[nb].y += uy * pull * 0.34
            if dx > 1.0:
                brace = min(dx * 0.26, 2.8)
                gl.x -= brace
                for nb in (gi - 1, gi + 1):
                    if 1 <= nb < n_rows:
                        g.L[nb].x -= brace * 0.38
    else:
        dx = mx - gl.x
        dy = my - gl.y
        dist = math.sqrt(dx * dx + dy * dy)
        if dist > 0.01:
            pull = min(dist * 0.46, max_pull)
            ux = dx / dist
            uy = dy / dist
            gl.x += ux * pull
            gl.y += uy * pull
            for nb in (gi - 1, gi + 1):
                if 1 <= nb < n_rows:
                    g.L[nb].x += ux * pull * 0.34
                    g.L[nb].y += uy * pull * 0.34
            if dx < -1.0:
                brace = min((-dx) * 0.26, 2.8)
                gr.x += brace
                for nb in (gi - 1, gi + 1):
                    if 1 <= nb < n_rows:
                        g.R[nb].x += brace * 0.38


def solve_lobe_constraints(sd, m_speed, n_rows, avg_v, avg_h):
    peak_strain = 0.0
    worst_row = 0

    for it in range(8):
        g.L[0].x = ROOT_LX
        g.L[0].y = ROOT_LY
        g.R[0].x = ROOT_RX
        g.R[0].y = ROOT_RY

        # Vertical edge constraints
        for i in range(n_rows - 1):
            for side_nodes, v_rests in ((g.L, g.v_rest_L), (g.R, g.v_rest_R)):
                a = side_nodes[i]
                b = side_nodes[i + 1]
                dx = b.x - a.x
                dy = b.y - a.y
                dist = math.sqrt(dx * dx + dy * dy)
                if dist < 0.001:
                    dist = 0.1
                rl = v_rests[i]
                ratio = dist / max(0.5, rl)

                if it == 0 and not g.snapped:
                    uneven = clamp(avg_v / max(INIT_V_SEG, rl), 0.45, 1.0)
                    narrow = clamp(g.h_rest[i + 1] / max(1.0, g.base_h[i + 1]), 0.55, 1.15)
                    thin_k = clamp(uneven * 0.65 + narrow * 0.35, 0.40, 1.0)

                    if g.grab_row >= 1 and ratio > 1.12:
                        growth = (dist - rl * 1.12) * 1.48 * sd
                        v_rests[i] = min(24.0, rl + growth)
                        rl = v_rests[i]
                        if g.grab_side == 0:
                            g.h_rest[i + 1] = max(9.5, g.h_rest[i + 1] - growth * 0.24)

                    safe_lim = 1.28 * (0.68 + 0.32 * thin_k)
                    local_s = max(0.0, (ratio - safe_lim) / (0.78 * thin_k))
                    if g.grab_row >= 1 and m_speed > 185.0 and ratio > 1.15:
                        local_s += ((m_speed - 185.0) / 310.0) * (1.28 - thin_k * 0.35)
                    if local_s > g.row_strains[i]:
                        g.row_strains[i] = lerp(g.row_strains[i], clamp(local_s, 0.0, 1.5), 0.38)
                    if local_s > peak_strain:
                        peak_strain = local_s
                        worst_row = i

                solve_dist(a, b, rl, 0.72, pin_a=(i == 0), pin_b=False)

        # Horizontal width constraints
        for i in range(1, n_rows):
            a = g.L[i]
            b = g.R[i]
            dx = b.x - a.x
            dy = b.y - a.y
            dist = math.sqrt(dx * dx + dy * dy)
            if dist < 0.001:
                dist = 1.0
            hr = g.h_rest[i]
            ratio = dist / max(1.0, hr)

            if it == 0 and not g.snapped:
                uneven_w = clamp(avg_h / max(10.0, hr), 0.50, 1.0)
                if g.grab_row >= 1 and g.grab_side != 0 and ratio > 1.10:
                    w_growth = (dist - hr * 1.10) * 1.65 * sd
                    max_w = 34.0 if i == n_rows - 1 else 48.0
                    g.h_rest[i] = min(max_w, hr + w_growth)
                    hr = g.h_rest[i]
                    if i - 1 >= 1:
                        g.h_rest[i - 1] = min(48.0, g.h_rest[i - 1] + w_growth * 0.24)
                    if i + 1 < n_rows:
                        lim_nb = 34.0 if (i + 1) == n_rows - 1 else 48.0
                        g.h_rest[i + 1] = min(lim_nb, g.h_rest[i + 1] + w_growth * 0.24)
                    if i - 1 < len(g.v_rest_L):
                        g.v_rest_L[i - 1] = max(INIT_V_SEG, g.v_rest_L[i - 1] - w_growth * 0.05)
                        g.v_rest_R[i - 1] = max(INIT_V_SEG, g.v_rest_R[i - 1] - w_growth * 0.05)

                safe_lim = 1.26 * (0.70 + 0.30 * uneven_w)
                local_s = max(0.0, (ratio - safe_lim) / (0.76 * uneven_w))
                if g.grab_row >= 1 and g.grab_side != 0 and m_speed > 185.0 and ratio > 1.14:
                    local_s += ((m_speed - 185.0) / 300.0) * (1.25 - uneven_w * 0.32)
                if local_s > g.row_strains[i]:
                    g.row_strains[i] = lerp(g.row_strains[i], clamp(local_s, 0.0, 1.5), 0.38)
                if local_s > peak_strain:
                    peak_strain = local_s
                    worst_row = max(0, i - 1)

            solve_dist(a, b, hr, 0.72)
            if b.x < a.x + 6.0:
                mid = (a.x + b.x) * 0.5
                a.x = mid - 3.0
                b.x = mid + 3.0

        # Soft diagonal shear constraints
        for i in range(n_rows - 1):
            vh = (g.v_rest_L[i] + g.v_rest_R[i]) * 0.5
            hh = (g.h_rest[i] + g.h_rest[i + 1]) * 0.5
            diag = math.sqrt(vh * vh + hh * hh)
            solve_dist(g.L[i], g.R[i + 1], diag, 0.16, pin_a=(i == 0), pin_b=False)
            solve_dist(g.R[i], g.L[i + 1], diag, 0.16, pin_a=(i == 0), pin_b=False)

        # Gentle bending smoothing & play bounds
        for i in range(1, n_rows - 1):
            for side_nodes in (g.L, g.R):
                side_nodes[i].x += ((side_nodes[i - 1].x + side_nodes[i + 1].x) * 0.5 - side_nodes[i].x) * 0.05
                side_nodes[i].y += ((side_nodes[i - 1].y + side_nodes[i + 1].y) * 0.5 - side_nodes[i].y) * 0.05

        for i in range(1, n_rows):
            for n in (g.L[i], g.R[i]):
                if n.x < 100.0:
                    n.x = 100.0
                elif n.x > 197.0:
                    n.x = 197.0
                if n.y < 86.0:
                    n.y = 86.0
                elif n.y > 218.0:
                    n.y = 218.0

    return peak_strain, worst_row


def step_fallen_lobe(sd):
    fn = len(g.fallen_L)
    if fn == 0:
        return
    for i in range(fn):
        for n in (g.fallen_L[i], g.fallen_R[i]):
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
        for i in range(fn):
            hr = g.fallen_h[i] if i < len(g.fallen_h) else 14.0
            solve_dist(g.fallen_L[i], g.fallen_R[i], hr, 0.55)
        for i in range(fn - 1):
            vr = g.fallen_v[i] if i < len(g.fallen_v) else 5.0
            solve_dist(g.fallen_L[i], g.fallen_L[i + 1], vr, 0.55)
            solve_dist(g.fallen_R[i], g.fallen_R[i + 1], vr, 0.55)


def step_verlet(d, mx, my, m_speed):
    substeps = 2
    sd = d / substeps
    grav = 1480.0
    damp = 0.958

    peak_strain = 0.0
    worst_row = 0

    n_rows = len(g.L)
    avg_v = (sum(g.v_rest_L) + sum(g.v_rest_R)) / max(1, 2 * max(1, n_rows - 1)) if n_rows > 1 else INIT_V_SEG
    avg_h = sum(g.h_rest[1:]) / max(1, n_rows - 1) if n_rows > 1 else 16.0

    for _step in range(substeps):
        for i in range(1, n_rows):
            for n in (g.L[i], g.R[i]):
                vx = (n.x - n.px) * damp
                vy = (n.y - n.py) * damp
                n.px = n.x
                n.py = n.y
                n.x += vx
                n.y += vy + grav * sd * sd

        apply_grab_pull(mx, my, n_rows)
        ps, wr = solve_lobe_constraints(sd, m_speed, n_rows, avg_v, avg_h)
        if ps > peak_strain:
            peak_strain = ps
            worst_row = wr
        step_fallen_lobe(sd)

    # Update tension meter
    if not g.snapped:
        if g.grab_row >= 1 and peak_strain > 0.06:
            g.tension = clamp(g.tension + peak_strain * 1.55 * d, 0.0, 1.05)
            g.stretch_sfx_cd -= d
            if g.stretch_sfx_cd <= 0.0:
                g.stretch_sfx_cd = 0.22
                sfx("stretch", 0.32)
            if g.tension > 0.52:
                g.strain_sfx_cd -= d
                if g.strain_sfx_cd <= 0.0:
                    g.strain_sfx_cd = 0.16
                    sfx("strain", 0.45)
                    wi = min(worst_row + 1, len(g.L) - 1)
                    wx = (g.L[wi].x + g.R[wi].x) * 0.5
                    wy = (g.L[wi].y + g.R[wi].y) * 0.5
                    spawn_fx(wx, wy, 0xff5a66, 3, 35.0, 0.24, 2)
        else:
            g.tension = max(0.0, g.tension - 0.78 * d)
            for i in range(len(g.row_strains)):
                g.row_strains[i] = max(0.0, g.row_strains[i] - 2.2 * d)

        if g.tension >= 1.0:
            trigger_snap(worst_row)
            return

        g.mood = "worry" if g.tension > 0.45 else "calm"

    # Update velocity & measurements
    vel_sum = 0.0
    for i in range(1, len(g.L)):
        vel_sum += abs(g.L[i].x - g.L[i].px) + abs(g.L[i].y - g.L[i].py)
        vel_sum += abs(g.R[i].x - g.R[i].px) + abs(g.R[i].y - g.R[i].py)
    g.settled_vel = vel_sum / max(1, 2 * max(1, len(g.L) - 1))
    g.measured_len = compute_lobe_len_cm()
    g.measured_wid = compute_lobe_wid_cm()


# ============================================================================
# LIFECYCLE & SCORING
# ============================================================================

def _init():
    stop_sounds()
    g.state = "title"
    g.verb_t = 0.0
    g.fx = []
    g.popups = []
    g.shake = 0.0
    g.score = 0
    g.clients_done = 0
    g.history = []  # [(name, tgt_l, act_l, tgt_w, act_w, pts)]
    g.last_mx = mouse_x()
    g.last_my = mouse_y()
    g.grace_t = 0.20
    g.over_t = 0.0
    if challenge_mode():
        start_game()
        g.state = "verb"
        g.verb_t = 0.0
    else:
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
    if g.snapped or g.result_t > 0.0 or g.grab_row >= 1:
        return
    act_l = compute_lobe_len_cm()
    act_w = compute_lobe_wid_cm()
    err_l = abs(act_l - g.target_len)
    err_w = abs(act_w - g.target_wid)

    # Length-only scoring (up to 1000 pts/client)
    pts = max(0, int(round(1000.0 - err_l * 450.0)))
    g.score += pts
    g.clients_done += 1
    g.history.append((g.client[0], g.target_len, act_l, g.target_wid, act_w, pts))
    g.last_pts = pts

    pop_y = ANCHOR_Y + act_l * PX_PER_CM - 14
    if err_l <= 0.22:
        g.last_result = "PERFECT!"
        col = 0x62f29c
        sfx("perfect", 0.88)
        spawn_fx(ANCHOR_X, ANCHOR_Y + act_l * PX_PER_CM, 0x62f29c, 14, 65.0, 0.55, 2)
        spawn_fx(ANCHOR_X, ANCHOR_Y + act_l * PX_PER_CM, 0xffdf48, 10, 50.0, 0.50, 2)
    elif err_l <= 0.48:
        g.last_result = "GREAT!"
        col = 0x46d2ff
        sfx("submit", 0.85)
        spawn_fx(ANCHOR_X, ANCHOR_Y + act_l * PX_PER_CM, 0x46d2ff, 10, 55.0, 0.45, 2)
    elif err_l <= 0.90:
        g.last_result = "DECENT"
        col = 0xffdf48
        sfx("submit", 0.72)
    else:
        g.last_result = "WAY OFF..."
        col = 0xff8058
        sfx("strain", 0.65)

    g.mood = "happy" if err_l <= 0.90 else "worry"
    add_popup(g.last_result + " +" + str(pts), ANCHOR_X + 12, pop_y, col, 1.05)
    g.result_t = 1.05


def finish_run(won):
    g.state = "over"
    g.won = won
    g.over_t = t()
    music(None)
    g.score = int(clamp(g.score, 0, 6000))
    if won:
        sfx("win", 0.88)
    if g.score > g.best_score:
        g.best_score = g.score
    if challenge_mode():
        detail = (str(g.clients_done) + "/5 LOBES") if won else ("SNAPPED @" + str(g.clients_done + 1))
        challenge_submit(g.score, fmt_detail(detail))


def try_grab_lobe(mx, my):
    n_rows = len(g.L)
    best_row = -1
    best_side = 0
    best_d2 = 9999.0

    for i in range(1, n_rows):
        lx, ly = g.L[i].x, g.L[i].y
        rx, ry = g.R[i].x, g.R[i].y
        mid_x = (lx + rx) * 0.5
        mid_y = (ly + ry) * 0.5
        half_w = max(6.0, abs(rx - lx) * 0.5 + EDGE_RAD)

        # Check if inside the fleshy horizontal span of row i
        if abs(my - mid_y) <= 10.0 and (lx - 10.0) <= mx <= (rx + 10.0):
            dy = my - mid_y
            dx = mx - mid_x
            side = 0
            d2 = dx * dx * 0.35 + dy * dy
            if d2 < best_d2:
                best_d2 = d2
                best_row = i
                best_side = side

    if best_row >= 1:
        g.grab_row = best_row
        g.grab_side = best_side
        sfx("grab", 0.55)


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

    if g.state == "verb":
        step_verlet(d, mx, my, 0.0)
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "play"
        return

    if g.state == "title":
        if len(g.L) >= 4:
            sway = math.sin(t() * 2.6) * 0.035
            g.L[-1].x += sway
            g.R[-1].x += sway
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
        if (keyp("space") or keyp("enter") or btnp(4)) and g.grab_row < 0:
            submit_current()
            return
        if mouse_btnp(0):
            if in_rect(mx, my, SUBMIT_RECT):
                submit_current()
                return
            try_grab_lobe(mx, my)

        if not mouse_btn(0):
            g.grab_row = -1
            g.grab_side = 0

    step_verlet(d, mx, my, m_speed)


# ============================================================================
# RENDERING
# ============================================================================

def draw_salon_bg():
    # Cozy retro boutique salon striped wallpaper
    cls(0xede4d4)
    for x in range(0, SCR_W, 18):
        rect(x, 18, 9, 180, 0xe4dac6)
    # Subtle gold pinstripe chair-rail molding
    rect(0, 194, 320, 3, 0x8a5e3b)
    rect(0, 197, 320, 2, 0xc99c6e)
    # Wood wainscot paneling along bottom
    rect(0, 199, 320, 25, 0xb2845a)
    for x in range(6, SCR_W, 44):
        rect(x, 203, 36, 16, 0xa2744c)
        rect(x + 1, 204, 34, 14, 0xba8c62)


def draw_client_base(ox, oy):
    name, quote, _, _, skin, skin_hi, skin_dk, hair, hstyle, cape = g.client
    now = t()
    cape_dk = blend_col(cape, 0x10141c, 0.28)
    cape_hi = blend_col(cape, 0xffffff, 0.20)
    hair_hi = blend_col(hair, 0xffffff, 0.22)
    hair_dk = blend_col(hair, 0x101014, 0.30)

    # Shoulders & barber cape with soft folds
    fill_ellipse(56 + ox, 184 + oy, 54, 36, cape_dk, step=2)
    fill_ellipse(55 + ox, 186 + oy, 51, 34, cape, step=2)
    rect(int(6 + ox), int(178 + oy), 100, 46, cape)
    # Cape drape folds
    rect(int(24 + ox), int(166 + oy), 4, 58, cape_dk)
    rect(int(58 + ox), int(162 + oy), 5, 62, cape_hi)
    rect(int(82 + ox), int(166 + oy), 4, 58, cape_dk)

    # Crisp white salon neck towel & collar
    fill_ellipse(76 + ox, 154 + oy, 30, 10, 0xd4dce4, step=1)
    fill_ellipse(76 + ox, 152 + oy, 29, 8, 0xffffff, step=1)

    # Neck with subtle under-jaw shadow (kept cleanly inside neck bounds)
    rect(int(56 + ox), int(112 + oy), 42, 42, skin_dk)
    rect(int(59 + ox), int(112 + oy), 36, 40, skin)
    rect(int(59 + ox), int(112 + oy), 36, 7, blend_col(skin_dk, skin, 0.35))
    fill_ellipse(77 + ox, 117 + oy, 15, 5, blend_col(skin_dk, skin, 0.35), step=1)

    # Sculpted Head & Jaw facing LEFT (smooth cranium + jaw flowing into ear base!)
    # Outer dark contour
    fill_ellipse(80 + ox, 76 + oy, 42, 40, skin_dk, step=1)
    fill_ellipse(74 + ox, 92 + oy, 33, 24, skin_dk, step=1)
    # Main warm skin fill
    fill_ellipse(81 + ox, 76 + oy, 40, 38, skin, step=1)
    fill_ellipse(76 + ox, 91 + oy, 31, 22, skin, step=1)
    # Forehead & cheek warmth highlights
    fill_ellipse(58 + ox, 66 + oy, 11, 13, skin_hi, step=1)
    fill_ellipse(64 + ox, 89 + oy, 10, 7, blend_col(skin_hi, 0xff9890, 0.28), step=1)

    # Sculpted Nose protruding left
    fill_ellipse(39 + ox, 81 + oy, 9, 7, skin_dk, step=1)
    fill_ellipse(41 + ox, 80 + oy, 8, 6, skin, step=1)
    fill_circle(39 + ox, 78 + oy, 3, skin_hi, step=1)

    # Eye + expressive brow + mouth
    ex = int(56 + ox)
    ey = int(72 + oy)
    blink = (int(now * 0.65) % 5 == 0) and (now % 1.0 < 0.12) and g.mood == "calm"
    if g.mood == "happy":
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
        rect(ex - 5, ey - 8, 10, 2, hair_dk)
        rect(ex + 2, ey - 10, 4, 2, hair_dk)
    elif g.mood == "shock":
        rect(ex - 6, ey - 11, 11, 2, hair_dk)
    else:
        rect(ex - 5, ey - 7, 9, 2, hair_dk)

    # Mouth
    mx_p = int(48 + ox)
    my_p = int(101 + oy)
    if g.mood == "shock":
        fill_circle(mx_p + 4, my_p + 1, 6, 0x42141e, step=1)
        fill_circle(mx_p + 4, my_p + 3, 3, 0xd85868, step=1)
    elif g.mood == "worry":
        rect(mx_p, my_p, 11, 2, 0x6c3834)
        rect(mx_p + 2, my_p - 2, 7, 2, 0x6c3834)
    elif g.mood == "happy":
        rect(mx_p, my_p - 1, 12, 3, 0x5c2c2c)
        rect(mx_p + 2, my_p + 1, 8, 2, 0xffffff)
    else:
        rect(mx_p + 1, my_p, 10, 2, 0x7c4840)

    # Distinct Hair Styles with highlights & sideburns tucked neatly behind the ear
    if hstyle == "flat":
        fill_ellipse(82 + ox, 44 + oy, 42, 16, hair_dk, step=1)
        rect(int(42 + ox), int(30 + oy), 76, 18, hair)
        rect(int(94 + ox), int(36 + oy), 26, 30, hair)
        rect(int(48 + ox), int(33 + oy), 56, 4, hair_hi)
    elif hstyle == "bun":
        fill_ellipse(80 + ox, 46 + oy, 38, 22, hair_dk, step=1)
        fill_ellipse(80 + ox, 45 + oy, 36, 20, hair, step=1)
        fill_circle(116 + ox, 40 + oy, 14, hair_dk, step=1)
        fill_circle(115 + ox, 39 + oy, 12, hair, step=1)
        fill_circle(112 + ox, 35 + oy, 5, hair_hi, step=1)
        rect(int(103 + ox), int(36 + oy), 4, 12, 0xd85878)  # hair ribbon
    elif hstyle == "spiky":
        rect(int(44 + ox), int(36 + oy), 72, 16, hair)
        for sx in range(44, 112, 12):
            rect(int(sx + ox), int(26 + oy), 8, 14, hair)
            rect(int(sx + 2 + ox), int(21 + oy), 4, 8, hair_hi)
        rect(int(98 + ox), int(44 + oy), 20, 24, hair_dk)
    elif hstyle == "bob":
        fill_ellipse(82 + ox, 48 + oy, 40, 22, hair_dk, step=1)
        fill_ellipse(82 + ox, 47 + oy, 38, 20, hair, step=1)
        rect(int(90 + ox), int(48 + oy), 30, 56, hair)
        rect(int(96 + ox), int(54 + oy), 6, 42, hair_hi)
    elif hstyle == "pomp":
        fill_ellipse(64 + ox, 34 + oy, 26, 17, hair_dk, step=1)
        fill_ellipse(64 + ox, 33 + oy, 24, 15, hair, step=1)
        fill_ellipse(88 + ox, 40 + oy, 26, 18, hair, step=1)
        fill_ellipse(60 + ox, 28 + oy, 12, 5, hair_hi, step=1)
        rect(int(96 + ox), int(44 + oy), 22, 26, hair_dk)


def draw_lobe_mesh_pass(L, R, strains, pad, is_outline, ox, oy):
    n = len(L)
    if n == 0:
        return
    skin = g.client[4]
    skin_dk = g.client[6]

    # Seamless upward flare into the ear base (only for attached lobe, i.e., when L is g.L)
    if L is g.L:
        ear_col = skin_dk if is_outline else skin
        fill_quad(
            L[0].x - EDGE_RAD - pad - 2 + ox, L[0].y - 10 + oy,
            R[0].x + EDGE_RAD + pad + 1 + ox, R[0].y - 10 + oy,
            R[0].x + EDGE_RAD + pad + ox,     R[0].y + 1 + oy,
            L[0].x - EDGE_RAD - pad + ox,     L[0].y + 1 + oy,
            ear_col
        )

    for i in range(n - 1):
        if is_outline:
            col = skin_dk
        else:
            st = strains[i] if i < len(strains) else 0.0
            col = blend_col(skin, 0xff3c48, clamp(st * 0.85 + g.tension * 0.35, 0.0, 0.90))

        lx0, ly0 = L[i].x + ox, L[i].y + oy
        rx0, ry0 = R[i].x + ox, R[i].y + oy
        lx1, ly1 = L[i + 1].x + ox, L[i + 1].y + oy
        rx1, ry1 = R[i + 1].x + ox, R[i + 1].y + oy
        er = EDGE_RAD + pad

        fill_quad(lx0 - er, ly0, rx0 + er, ry0, rx1 + er, ry1, lx1 - er, ly1, col)
        fill_circle(lx1, ly1, er, col, step=1)
        fill_circle(rx1, ry1, er, col, step=1)

    # Rounded fleshy bottom cap across the final row
    if n >= 1:
        li = n - 1
        if is_outline:
            col = skin_dk
        else:
            st = strains[li] if li < len(strains) else 0.0
            col = blend_col(skin, 0xff3c48, clamp(st * 0.85 + g.tension * 0.35, 0.0, 0.90))
        lx, ly = L[li].x + ox, L[li].y + oy
        rx, ry = R[li].x + ox, R[li].y + oy
        tr = TIP_RAD + pad
        for s in (0.0, 0.25, 0.5, 0.75, 1.0):
            cx = lerp(lx, rx, s)
            cy = lerp(ly, ry, s)
            r_cur = tr if (0.2 <= s <= 0.8) else (EDGE_RAD + pad + 0.8)
            fill_circle(cx, cy, r_cur, col, step=1)


def draw_ear_and_lobe(ox, oy):
    # Seamless unified ear + soft-body lobe rendering:
    # Pass 1: Dark outline of BOTH ear cartilage AND lobe mesh (zero seam!)
    # Pass 2: Main skin fill of BOTH ear cartilage AND lobe mesh (continuous flesh!)
    # Pass 3: Ear internal folds (helix, antihelix, concha, tragus) & lobe sheen!
    skin = g.client[4]
    skin_hi = g.client[5]
    skin_dk = g.client[6]
    ear_cx = 132 + ox
    ear_cy = 72 + oy

    # --- PASS 1: UNIFIED DARK OUTLINE ---
    fill_ellipse(ear_cx + 2, ear_cy, 20, 24, skin_dk, step=1)
    # Seamless jaw-to-ear cheek blend outline
    fill_ellipse(ear_cx - 12, ear_cy + 14, 12, 12, skin_dk, step=1)
    draw_lobe_mesh_pass(g.L, g.R, g.row_strains, 1.6, True, ox, oy)

    # --- PASS 2: UNIFIED INNER SKIN FILL ---
    # Cheek/jaw bridge directly into ear & lobe root
    fill_ellipse(ear_cx - 12, ear_cy + 12, 14, 16, skin, step=1)
    fill_ellipse(ear_cx + 2, ear_cy, 18, 22, skin, step=1)
    draw_lobe_mesh_pass(g.L, g.R, g.row_strains, 0.0, False, ox, oy)

    # --- PASS 3: EAR ANATOMY & LOBE SPECULAR HIGHLIGHTS ---
    # Upper outer helix rim highlight
    fill_ellipse(ear_cx + 8, ear_cy - 10, 7, 9, skin_hi, step=1)
    # Deep concha cavity shadow
    fill_ellipse(ear_cx + 1, ear_cy + 1, 10, 14, skin_dk, step=1)
    fill_ellipse(ear_cx - 1, ear_cy + 2, 6, 9, blend_col(skin_dk, 0x381c14, 0.38), step=1)
    # Antihelix curved ridge
    fill_ellipse(ear_cx + 7, ear_cy + 1, 4, 10, skin, step=1)
    # Tragus bump overlapping the ear opening
    fill_circle(ear_cx - 8, ear_cy + 4, 5.5, skin, step=1)
    fill_circle(ear_cx - 9, ear_cy + 3, 2.5, skin_hi, step=1)
    # Subtle antitragus notch separating concha from fleshy lobe
    fill_ellipse(ear_cx + 5, ear_cy + 12, 5, 3, skin_hi, step=1)

    # Soft continuous specular sheen along the right/outer fleshy contour of the lobe
    sheen_col = blend_col(skin, skin_hi, 0.65)
    for i in range(1, len(g.R) - 1):
        rx0, ry0 = g.R[i].x - 1.5 + ox, g.R[i].y + oy
        rx1, ry1 = g.R[i + 1].x - 1.5 + ox, g.R[i + 1].y + oy
        fill_quad(rx0 - 1.5, ry0, rx0 + 1.2, ry0, rx1 + 1.2, ry1, rx1 - 1.5, ry1, sheen_col)

    # Raw snap cap on stump if snapped
    if g.snapped and len(g.L) >= 1:
        li = len(g.L) - 1
        fill_quad(
            g.L[li].x - 2 + ox, g.L[li].y + 1 + oy,
            g.R[li].x + 2 + ox, g.R[li].y + 1 + oy,
            g.R[li].x + 1 + ox, g.R[li].y + 4 + oy,
            g.L[li].x - 1 + ox, g.L[li].y + 4 + oy,
            0xc82838
        )


def draw_target_and_rulers():
    # 1. Green dashed horizontal length target line spanning to ruler
    tgt_y = int(round(ANCHOR_Y + g.target_len * PX_PER_CM))
    rect(116, tgt_y - 2, 90, 5, 0x3262f29c)
    draw_dashed_hline(116, 226, tgt_y, 0x26b868, dash=5, gap=3, h=1)

    # 2. Vertical brass salon ruler (Length in CM)
    rx = 202
    ry = int(ANCHOR_Y)
    rh = int(14.5 * PX_PER_CM) + 4
    rect(rx, ry - 4, 26, rh + 6, 0x806224)
    rect(rx + 1, ry - 3, 24, rh + 4, 0xdcb454)
    rect(rx + 2, ry - 2, 4, rh + 2, 0xf2d074)

    for half_cm in range(0, 30):
        cm = half_cm * 0.5
        ty = int(round(ANCHOR_Y + cm * PX_PER_CM))
        if half_cm % 2 == 0:
            tw = 8 if (half_cm % 4 == 0) else 5
            rect(rx + 1, ty, tw, 1, 0x483210)
            if half_cm % 4 == 0:
                text(str(int(cm)), rx + 11, ty - 2, 0x3c280c, small=True)
        else:
            rect(rx + 1, ty, 3, 1, 0x6e501c)

    # Target arrow pointer on ruler
    rect(rx - 5, tgt_y - 2, 5, 5, 0x26b868)
    rect(rx - 3, tgt_y - 1, 3, 3, 0x8affb8)


def draw_live_calipers():
    if g.snapped:
        return
    rx = 202
    cur_y = int(round(ANCHOR_Y + g.measured_len * PX_PER_CM))
    cur_y = clamp(cur_y, int(ANCHOR_Y), 218)

    len_ok = abs(g.measured_len - g.target_len) <= 0.22

    # Horizontal length caliper line
    if g.grab_row < 0:
        lcol = 0x62f29c if len_ok else 0x24a8f0
    else:
        lcol = 0x7060b8e8
    draw_dashed_hline(118, rx + 2, cur_y, lcol, dash=3, gap=3, h=1)

    # Compact length badge on the left of the caliper when released
    if g.grab_row < 0:
        ls = "L" + fmt_cm(g.measured_len)
        rect(100, cur_y - 4, 22, 9, 0xd8101824)
        text(ls, 102, cur_y - 2, 0x62f29c if len_ok else 0x68e0ff, small=True)


def draw_right_panel():
    name, quote, _, _, _, _, _, _, _, _ = g.client
    now = t()

    # Client order card
    rect(232, 22, 84, 84, 0xe8141c2c)
    rect(232, 22, 84, 2, 0xffdf48)
    shadow_text(name, 237, 27, 0xffdf48, small=True)
    text(quote, 237, 36, 0xd8e8f8, small=True)
    rect(236, 45, 76, 1, 0x304864)

    len_err = abs(g.measured_len - g.target_len)
    len_col = 0x62f29c if len_err <= 0.22 else (0x46d2ff if len_err <= 0.48 else 0xe0ecf8)

    text("LEN GOAL:" + fmt_cm(g.target_len), 237, 52, 0x88e8a8, small=True)
    text("    NOW :" + fmt_cm(g.measured_len), 237, 63, len_col, small=True)

    if not g.snapped and g.grab_row < 0:
        if len_err <= 0.22:
            text("SPOT ON!!", 254, 82, 0x62f29c, small=True)
        elif len_err <= 0.48:
            text("CLOSE! FINE TUNE", 238, 82, 0x46d2ff, small=True)
        elif g.measured_len < g.target_len - 0.35:
            text("PULL TIP DOWN!", 242, 82, 0xffdf48, small=True)

    # Tension / Snap Risk meter
    rect(232, 111, 84, 60, 0xe8141c2c)
    rect(232, 111, 84, 2, 0xff5a66 if g.tension > 0.6 else 0x46d2ff)
    lbl_col = 0xff4858 if (g.tension > 0.65 and int(now * 8.0) % 2 == 0) else 0xd8e8f8
    shadow_text("SNAP RISK", 244, 117, lbl_col, small=True)
    rect(240, 128, 68, 14, 0x1e2836)
    fill_w = int(round(clamp(g.tension, 0.0, 1.0) * 64.0))
    if fill_w > 0:
        mcol = 0x62f29c if g.tension < 0.4 else (0xffc848 if g.tension < 0.7 else 0xff4252)
        rect(242, 130, fill_w, 10, mcol)

    if g.tension > 0.65:
        text("EASY! SLOW DOWN!", 237, 147, 0xff5a66, small=True)
    elif g.grab_row >= 1:
        text("LENGTHENING...", 244, 147, 0xffdf48, small=True)
    else:
        text("DRAG LOBE DOWN", 242, 147, 0x9ab8d4, small=True)
    text("RELEASE=MEASURE", 240, 159, 0x7ca0c0, small=True)

    # SUBMIT button
    bx, by, bw, bh = SUBMIT_RECT
    mx = mouse_x()
    my = mouse_y()
    hov = in_rect(mx, my, SUBMIT_RECT) and g.grab_row < 0 and not g.snapped and g.result_t <= 0.0
    can_sub = (g.grab_row < 0 and not g.snapped and g.result_t <= 0.0)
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
    if g.grab_row >= 1:
        # Pinched fingers gripping the lobe!
        fill_circle(mx, my, 4.5, 0xffd2a8, step=1)
        rect(mx - 4, my - 1, 9, 2, 0x9c6844)
        rect(mx - 1, my - 4, 2, 9, 0x9c6844)
        # Show subtle bracing thumb on opposite edge when stretching width
        if g.grab_side != 0 and g.grab_row < len(g.L):
            opp = g.L[g.grab_row] if g.grab_side == 1 else g.R[g.grab_row]
            fill_circle(opp.x, opp.y, 3.2, 0xd0ffd2a8, step=1)
            rect(int(opp.x) - 2, int(opp.y) - 1, 5, 2, 0x9c6844)
    else:
        # Open salon pinch cursor
        rect(mx - 5, my - 1, 4, 2, 0xffffff)
        rect(mx + 2, my - 1, 4, 2, 0xffffff)
        rect(mx - 1, my - 5, 2, 4, 0xffffff)
        rect(mx - 1, my + 2, 2, 4, 0xffffff)
        rect(mx, my, 1, 1, 0xffdf48)


def draw_hud():
    now = t()

    if g.state == "verb":
        ui_verb_flash("BALANCE!", "STRETCH TO TARGET LENGTH!", g.verb_t / 0.9)
        return

    if g.state == "title":
        rect(0, 0, 320, 240, 0x4c0c1018)
        rect(22, 18, 276, 66, 0xe8141c2a)
        rect(22, 18, 276, 3, 0xff94a8)
        rect(22, 82, 276, 2, 0x38506c)
        center_text("BOUTIQUE EAR SALON", 25, 0xff94a8, small=True)
        center_text("LOBES", 36, 0xffdf48)
        center_text("STRETCH EACH LOBE TO TARGET LENGTH!", 56, 0xe0ecf8, small=True)
        center_text("PULL TOO HARD OR UNEVENLY AND IT SNAPS!", 67, 0xff6e78, small=True)

        rect(22, 158, 276, 62, 0xe8141c2a)
        rect(22, 158, 276, 2, 0x62f29c)
        center_text("CLICK & DRAG LOBE DOWN TO STRETCH LENGTH", 166, 0xffffff, small=True)
        center_text("MATCH GREEN LINE - SPACE / SUBMIT TO LOCK", 177, 0x46d2ff, small=True)
        pulse = (int(now * 3.0) % 2) == 0
        center_text("CLICK OR PRESS SPACE TO START", 191, 0x62f29c if pulse else 0x3ac272)
        if g.best_score > 0:
            center_text("BEST: " + str(g.best_score), 208, 0xffdf48, small=True)
        return

    # Top HUD bar
    rect(0, 0, 320, 18, 0xdc101622)
    rect(0, 18, 320, 1, 0x3a526e)
    shadow_text("CLIENT " + str(g.client_idx + 1) + "/5", 6, 3, 0xff94a8)
    center_text("TARGET:" + fmt_cm(g.target_len), 3, 0x62f29c)
    sc_s = "PTS:" + str(g.score)
    shadow_text(sc_s, 314 - len(sc_s) * 7, 3, 0xffdf48)

    # Bottom tip strip
    rect(0, 224, 320, 16, 0xdc101622)
    rect(0, 223, 320, 1, 0x3a526e)
    center_text("PULL LOBE DOWN - MATCH GREEN LINE - SPACE TO SUBMIT", 229, 0xd8e8f8, small=True)

    # Popups
    for p in g.popups:
        msg, px, py, col, age, life = p
        shadow_text(msg, px - len(msg) * 2.0, py, col, small=True)

    # Game Over / Complete summary
    if g.state == "over":
        rect(0, 0, 320, 240, 0xaa080d16)
        rect(20, 20, 280, 180, 0xee121a2a)
        rect(20, 20, 280, 3, 0x62f29c if g.won else 0xff4858)
        rect(20, 198, 280, 2, 0x304864)

        if g.won:
            center_text("SALON SHIFT COMPLETE!", 28, 0x62f29c)
        else:
            center_text("LOBE SNAPPED!!", 28, 0xff5262)

        center_text("TOTAL SCORE: " + str(g.score), 48, 0xffdf48)
        y_row = 68
        for h_name, tl, al, tw, aw, h_pts in g.history:
            row = h_name[:6] + " L:" + fmt_cm(al) + "/" + fmt_cm(tl) + " +" + str(h_pts)
            center_text(row, y_row, 0xd8e8f8, small=True)
            y_row += 13
        if not g.won:
            center_text(g.client[0] + ": SNAPPED!! (0 PTS)", y_row, 0xff6e78, small=True)

        center_text("BEST: " + str(g.best_score), 156, 0xffdf48, small=True)
        if not challenge_mode():
            pulse = (int(now * 3.0) % 2) == 0
            center_text("CLICK OR SPACE TO PLAY AGAIN", 174, 0x62f29c if pulse else 0x3ac272)


def _draw():
    ox = (rnd(2.0) - 1.0) * g.shake * 5.0 if g.shake > 0.01 else 0.0
    oy = (rnd(2.0) - 1.0) * g.shake * 5.0 if g.shake > 0.01 else 0.0

    draw_salon_bg()
    draw_client_base(ox, oy)
    draw_target_and_rulers()
    draw_ear_and_lobe(ox, oy)
    if g.fallen_L:
        draw_lobe_mesh_pass(g.fallen_L, g.fallen_R, [], 1.5, True, ox, oy)
        draw_lobe_mesh_pass(g.fallen_L, g.fallen_R, [], 0.0, False, ox, oy)
    draw_live_calipers()

    # Particles
    for p in g.fx:
        rect(int(p[0] + ox), int(p[1] + oy), p[7], p[7], p[4])

    if g.state != "title":
        draw_right_panel()
    draw_hud()
    draw_hand_cursor()
