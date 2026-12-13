# SHOE
import math
from pyx_ui import ui_verb_flash
from pyx_score import quick_score, fmt_detail

class Obj:
    pass

g = Obj()
g.best = 0
g.state = "title"
g.submitted = False

CX = 160.0
CY = 124.0

# 50-point clockwise perimeter of a neutral right foot (local coords around 0,0)
# 0..6: inner arch & ball, 7..12: big toe, 13..17: 2nd toe, 18..22: 3rd toe,
# 23..27: 4th toe, 28..32: pinky toe, 33..39: outer edge, 40..49: heel
BASE_FOOT = [
    (-18.0, 40.0), (-14.0, 29.0), (-11.0, 17.0), (-11.0, 5.0),
    (-14.0, -7.0), (-21.0, -20.0), (-25.0, -32.0),
    (-25.0, -43.0), (-26.0, -56.0), (-23.0, -67.0), (-17.0, -70.0), (-12.0, -63.0), (-10.0, -47.0),
    (-9.0, -60.0), (-6.0, -70.0), (-2.0, -71.0), (1.0, -61.0), (2.0, -47.0),
    (3.0, -58.0), (6.0, -66.0), (9.0, -65.0), (11.0, -56.0), (12.0, -44.0),
    (13.0, -53.0), (16.0, -60.0), (19.0, -59.0), (20.0, -50.0), (21.0, -40.0),
    (22.0, -46.0), (25.0, -52.0), (28.0, -48.0), (29.0, -39.0), (29.0, -28.0),
    (29.0, -16.0), (28.0, -2.0), (26.0, 12.0), (25.0, 25.0), (24.0, 37.0), (23.0, 48.0), (21.0, 57.0),
    (18.0, 65.0), (13.0, 70.0), (7.0, 74.0), (0.0, 75.0), (-7.0, 74.0),
    (-13.0, 70.0), (-18.0, 64.0), (-20.0, 58.0), (-20.0, 51.0), (-19.0, 46.0)
]

NUM_PTS = 50
TOE_TIPS = [10, 15, 20, 24, 29]
TOE_SPANS = [
    (8, 11, -17.0, -46.0),
    (13, 16, -4.0, -47.0),
    (18, 21, 7.0, -45.0),
    (23, 26, 16.5, -42.0),
    (28, 31, 25.5, -36.0),
]

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)

def lerp(a, b, f):
    return a + (b - a) * f

def hypot(a, b):
    return math.sqrt(a * a + b * b)

def randf(a, b):
    return a + rnd(1.0) * (b - a)

def randi(a, b):
    v = int(a + rnd(1.0) * (b - a + 1))
    return b if v > b else v

def fmt_time(v):
    vv = max(0.0, v)
    t10 = int(vv * 10.0 + 0.5)
    return f"{t10 // 10}.{t10 % 10}S"

def ceil_int(v):
    iv = int(v)
    return iv + 1 if v > iv else iv
def ctext(s, y, col, small=False):
    cw = 4 if small else 7
    x = int(160 - len(s) * cw * 0.5)
    text(s, x + 1, y + 1, 0x080a10, small=small)
    text(s, x, y, col, small=small)

def stext(s, x, y, col, small=False):
    text(s, x + 1, y + 1, 0x080a10, small=small)
    text(s, x, y, col, small=small)

def compute_normals(pts):
    norms = []
    n = len(pts)
    for i in range(n):
        p0 = pts[(i - 1) % n]
        p1 = pts[(i + 1) % n]
        dx = p1[0] - p0[0]
        dy = p1[1] - p0[1]
        # Clockwise winding in screen coords (+y down): outward normal is (dy, -dx)
        nx = dy
        ny = -dx
        l = hypot(nx, ny)
        if l < 0.001:
            norms.append((0.0, -1.0))
        else:
            norms.append((nx / l, ny / l))
    return norms

BASE_NORMS = compute_normals(BASE_FOOT)

def cyclic_dist(a, b, n):
    d = abs(a - b)
    return min(d, n - d)

def make_neutral_shoe():
    pts = []
    for x, y in BASE_FOOT:
        pts.append([CX + x, CY + y])
    return pts

def generate_weird_foot(round_idx):
    pts = [[x, y] for x, y in BASE_FOOT]
    traits = []

    # Pick 2 or 3 distinct anatomical weirdness traits per round
    pool = [0, 1, 2, 3, 4, 5, 6]
    chosen = []
    want = 2 if round_idx == 0 else 3
    for _ in range(want):
        idx = randi(0, len(pool) - 1)
        chosen.append(pool.pop(idx))

    # Subtle overall width/length scaling
    sx = randf(0.92, 1.10)
    sy = randf(0.94, 1.08)
    for i in range(NUM_PTS):
        pts[i][0] *= sx
        pts[i][1] *= sy

    # Helper to push region smoothly along outward normal
    def radial_bulge(center_idx, sigma, amount):
        for i in range(NUM_PTS):
            d = cyclic_dist(i, center_idx, NUM_PTS)
            w = math.exp(-(d * d) / (2.0 * sigma * sigma))
            if w > 0.01:
                nx, ny = BASE_NORMS[i]
                pts[i][0] += nx * amount * w
                pts[i][1] += ny * amount * w

    # Helper to stretch/shrink a specific toe cleanly from its base
    def mod_toe(toe_idx, len_scale, width_scale, splay_x):
        lo, hi, bx, by = TOE_SPANS[toe_idx]
        bx *= sx
        by *= sy
        for i in range(lo, hi + 1):
            dx = pts[i][0] - bx
            dy = pts[i][1] - by
            pts[i][0] = bx + dx * width_scale + splay_x * clamp(-dy / 22.0, 0.0, 1.2)
            pts[i][1] = by + dy * len_scale

    for tr in chosen:
        if tr == 0:
            # Giant Bunion or Big Ball
            amt = randf(14.0, 23.0)
            radial_bulge(6, 2.6, amt)
            traits.append("GIANT BUNION")
        elif tr == 1:
            # Long Middle Toe or Giant Big Toe
            if rnd(1.0) < 0.55:
                mod_toe(2, randf(1.45, 1.85), randf(0.95, 1.25), randf(-2.0, 2.0))
                traits.append("LONG MID TOE")
            else:
                mod_toe(0, randf(1.30, 1.65), randf(1.15, 1.45), randf(-6.0, -2.0))
                traits.append("MEGA BIG TOE")
        elif tr == 2:
            # Tiny Pinky or Flared Pinky
            if rnd(1.0) < 0.55:
                mod_toe(4, randf(0.38, 0.62), randf(0.65, 0.85), 0.0)
                traits.append("TINY PINKY")
            else:
                mod_toe(4, randf(1.25, 1.55), randf(1.05, 1.35), randf(6.0, 11.0))
                traits.append("FLARED PINKY")
        elif tr == 3:
            # Pinched Arch or Flat Wide Arch
            if rnd(1.0) < 0.65:
                radial_bulge(2, 2.5, randf(-15.0, -9.0))
                traits.append("PINCHED ARCH")
            else:
                radial_bulge(2, 2.8, randf(10.0, 16.0))
                traits.append("FLAT ARCH")
        elif tr == 4:
            # Wide Splayed Heel or Narrow Heel
            if rnd(1.0) < 0.65:
                radial_bulge(43, 4.2, randf(11.0, 18.0))
                traits.append("SPLAYED HEEL")
            else:
                radial_bulge(43, 3.6, randf(-11.0, -6.0))
                traits.append("POINTY HEEL")
        elif tr == 5:
            # Wide Duck Outer Blade
            radial_bulge(35, 3.4, randf(11.0, 18.0))
            traits.append("DUCK BLADE")
        elif tr == 6:
            # Crooked 2nd & 4th toes
            mod_toe(1, randf(1.25, 1.55), randf(0.85, 1.1), randf(-4.0, 3.0))
            mod_toe(3, randf(0.55, 0.80), randf(0.85, 1.1), randf(2.0, 6.0))
            traits.append("WONKY TOES")

    screen_pts = []
    for x, y in pts:
        screen_pts.append([clamp(CX + x, 62.0, 258.0), clamp(CY + y, 36.0, 208.0)])

    label = " + ".join(traits[:2])
    return screen_pts, label

def build_workbench_bg():
    canvas("bg", 320, 240, 0x3a2315)
    # Wood plank seams & grain
    for py in range(0, 240, 30):
        for px in range(0, 320, 4):
            paint("bg", px, py, 1, 0x26150c)
    for k in range(32):
        gx = (k * 47 + 13) % 310
        gy = (k * 29 + 7) % 230
        for s in range(0, 24, 3):
            paint("bg", gx + s, gy, 1, 0x4b2f1d)

    # Cobbler green cutting mat in center
    mx0, my0, mx1, my1 = 54, 28, 266, 214
    for y in range(my0, my1, 4):
        for x in range(mx0, mx1, 4):
            paint("bg", x + 2, y + 2, 3, 0x1d3d32)
    # Mat border
    for x in range(mx0, mx1 + 1, 2):
        paint("bg", x, my0, 1, 0x356956)
        paint("bg", x, my1, 1, 0x356956)
    for y in range(my0, my1 + 1, 2):
        paint("bg", mx0, y, 1, 0x356956)
        paint("bg", mx1, y, 1, 0x356956)
    # Grid lines & ruler ticks
    for x in range(mx0 + 16, mx1, 16):
        for y in range(my0 + 4, my1 - 3, 4):
            paint("bg", x, y, 0, 0x264f41)
        paint("bg", x, my0 + 2, 1, 0x7aa894)
    for y in range(my0 + 16, my1, 16):
        for x in range(mx0 + 4, mx1 - 3, 4):
            paint("bg", x, y, 0, 0x264f41)
        paint("bg", mx0 + 2, y, 1, 0x7aa894)

def poly_fill(pts, col, y_offset=0.0):
    n = len(pts)
    ymin = 239
    ymax = 0
    for p in pts:
        py = p[1] + y_offset
        if py < ymin:
            ymin = py
        if py > ymax:
            ymax = py
    y0 = max(28, int(ymin))
    y1 = min(214, int(ymax))
    for y in range(y0, y1 + 1):
        sy = y + 0.5
        xs = []
        for i in range(n):
            ax, ay = pts[i][0], pts[i][1] + y_offset
            bx, by = pts[(i + 1) % n][0], pts[(i + 1) % n][1] + y_offset
            if (ay <= sy and by > sy) or (by <= sy and ay > sy):
                xs.append(ax + (sy - ay) * (bx - ax) / (by - ay))
        m = len(xs)
        if m >= 2:
            xs.sort()
            for k in range(0, m - 1, 2):
                x_start = int(xs[k])
                w = int(xs[k + 1]) - x_start + 1
                if w > 0:
                    rect(x_start, y, w, 1, col)

def draw_line(x0, y0, x1, y1, col, thick=2):
    dx = x1 - x0
    dy = y1 - y0
    steps = int(max(abs(dx), abs(dy)))
    if steps < 1:
        rect(int(x0 - thick * 0.5), int(y0 - thick * 0.5), thick, thick, col)
        return
    half = int(thick * 0.5)
    inv = 1.0 / steps
    for s in range(0, steps + 1):
        f = s * inv
        px = int(x0 + dx * f) - half
        py = int(y0 + dy * f) - half
        rect(px, py, thick, thick, col)

def poly_outline(pts, col, thick=2, y_offset=0.0):
    n = len(pts)
    for i in range(n):
        p0 = pts[i]
        p1 = pts[(i + 1) % n]
        draw_line(p0[0], p0[1] + y_offset, p1[0], p1[1] + y_offset, col, thick)

def poly_centroid(pts):
    sx = 0.0
    sy = 0.0
    for p in pts:
        sx += p[0]
        sy += p[1]
    inv = 1.0 / len(pts)
    return sx * inv, sy * inv

def draw_foot(pts, y_offset=0.0, translucent=False):
    fill_col = 0x88f2b892 if translucent else 0xf2b892
    shade_col = 0x88df9e77 if translucent else 0xdf9e77
    line_col = 0x5c2c1d
    poly_fill(pts, fill_col, y_offset)
    # Inner sole/arch highlight
    cx, cy = poly_centroid(pts)
    # Heel pad & ball pad subtle ovals
    hx = int(pts[43][0])
    hy = int(pts[43][1] + y_offset - 14)
    rect(hx - 7, hy - 5, 14, 10, shade_col)
    # Toenails on tips
    nail_col = 0xaaffdfd0 if translucent else 0xffdfd0
    nail_edge = 0xaa997055 if translucent else 0xc99174
    for idx in TOE_TIPS:
        tx = int(pts[idx][0])
        ty = int(pts[idx][1] + y_offset + 2)
        rect(tx - 2, ty - 2, 4, 4, nail_col)
        rect(tx - 2, ty - 2, 4, 1, nail_edge)
    poly_outline(pts, line_col, 2, y_offset)

# Smooth sneaker silhouette indices (skips deep inter-toe valleys so the shoe
# renders with a continuous rounded sneaker toe box while tracking all 5 toes)
SHOE_HULL_IDXS = [
    0, 1, 2, 3, 4, 5, 6,
    7, 8, 9, 10, 14, 15, 20, 24, 29, 30, 31, 32,
    33, 34, 35, 36, 37, 38, 39,
    40, 41, 42, 43, 44, 45, 46, 47, 48, 49,
]

def shoe_outer_hull(pts):
    return [(pts[i][0], pts[i][1]) for i in SHOE_HULL_IDXS]

def offset_poly(poly, dist):
    norms = compute_normals(poly)
    out = []
    for i in range(len(poly)):
        out.append((poly[i][0] + norms[i][0] * dist, poly[i][1] + norms[i][1] * dist))
    return out

def make_oval_poly(cx, cy, rx, ry, ux, uy, steps=12):
    # ux, uy = forward unit vector; px, py = perpendicular right unit vector
    px, py = -uy, ux
    out = []
    for k in range(steps):
        ang = (k / steps) * math.pi * 2.0
        ca = math.cos(ang) * rx
        sa = math.sin(ang) * ry
        out.append((cx + px * ca + ux * sa, cy + py * ca + uy * sa))
    return out

def draw_shoe_laces(collar_cx, collar_cy, col_ry, mid_x, mid_y, toe_x, toe_y, ux, uy, rx, ry, mid_half_w):
    lace_back_x = collar_cx + ux * (col_ry * 0.52)
    lace_back_y = collar_cy + uy * (col_ry * 0.52)
    lace_fwd_x = lerp(mid_x, toe_x, 0.40)
    lace_fwd_y = lerp(mid_y, toe_y, 0.40)
    tongue_cx = (lace_back_x + lace_fwd_x) * 0.5
    tongue_cy = (lace_back_y + lace_fwd_y) * 0.5
    lace_len = max(18.0, hypot(lace_fwd_x - lace_back_x, lace_fwd_y - lace_back_y))
    tw = clamp(mid_half_w * 0.34, 6.0, 12.0)

    tongue_poly = make_oval_poly(tongue_cx, tongue_cy, tw, lace_len * 0.58, ux, uy, 12)
    poly_fill(tongue_poly, 0xefeae0)
    poly_outline(tongue_poly, 0x8f221e, 1)

    tag_x = int(lace_back_x - ux * 2.0)
    tag_y = int(lace_back_y - uy * 2.0)
    rect(tag_x - 3, tag_y - 2, 6, 4, 0xc83832)
    rect(tag_x - 2, tag_y - 1, 4, 2, 0xffd23f)

    for side in (-1.0, 1.0):
        draw_line(
            lace_back_x + rx * side * (tw + 1.5), lace_back_y + ry * side * (tw + 1.5),
            lace_fwd_x + rx * side * (tw + 0.5), lace_fwd_y + ry * side * (tw + 0.5),
            0x7a1a17, 3,
        )

    n_rows = 4
    eye_l = []
    eye_r = []
    for r_i in range(n_rows):
        f = (r_i + 0.5) / n_rows
        cx_r = lerp(lace_fwd_x, lace_back_x, f)
        cy_r = lerp(lace_fwd_y, lace_back_y, f)
        w_r = tw + f * 1.2
        eye_l.append((cx_r - rx * w_r, cy_r - ry * w_r))
        eye_r.append((cx_r + rx * w_r, cy_r + ry * w_r))

    draw_line(eye_l[0][0], eye_l[0][1], eye_r[0][0], eye_r[0][1], 0xc4beb4, 3)
    draw_line(eye_l[0][0], eye_l[0][1], eye_r[0][0], eye_r[0][1], 0xffffff, 2)

    for r_i in range(n_rows - 1):
        a0, b0 = eye_l[r_i], eye_r[r_i + 1]
        a1, b1 = eye_r[r_i], eye_l[r_i + 1]
        draw_line(a0[0], a0[1], b0[0], b0[1], 0xb8b2a8, 3)
        draw_line(a0[0], a0[1], b0[0], b0[1], 0xffffff, 2)
        draw_line(a1[0], a1[1], b1[0], b1[1], 0xb8b2a8, 3)
        draw_line(a1[0], a1[1], b1[0], b1[1], 0xffffff, 2)

    for pt in eye_l + eye_r:
        rect(int(pt[0]) - 1, int(pt[1]) - 1, 3, 3, 0xd8e0e8)
        rect(int(pt[0]), int(pt[1]), 1, 1, 0x3b1b0c)

    bow_x = (eye_l[-1][0] + eye_r[-1][0]) * 0.5
    bow_y = (eye_l[-1][1] + eye_r[-1][1]) * 0.5
    for side in (-1.0, 1.0):
        lx1 = bow_x + rx * side * 8.5 + ux * 2.5
        ly1 = bow_y + ry * side * 8.5 + uy * 2.5
        lx2 = bow_x + rx * side * 7.5 - ux * 3.5
        ly2 = bow_y + ry * side * 7.5 - uy * 3.5
        draw_line(bow_x, bow_y, lx1, ly1, 0xffffff, 2)
        draw_line(lx1, ly1, lx2, ly2, 0xffffff, 2)
        draw_line(lx2, ly2, bow_x, bow_y, 0xdedad0, 2)
        tx = bow_x + rx * side * 4.5 - ux * 8.0
        ty = bow_y + ry * side * 4.5 - uy * 8.0
        draw_line(bow_x, bow_y, tx, ty, 0xf2efe9, 1)
        rect(int(tx) - 1, int(ty) - 1, 2, 2, 0xffd23f)
    rect(int(bow_x) - 2, int(bow_y) - 2, 4, 4, 0xffffff)

def draw_shoe_collar(heel_x, heel_y, mid_x, mid_y, flen, mid_half_w, ux, uy):
    collar_cx = lerp(heel_x, mid_x, 0.40)
    collar_cy = lerp(heel_y, mid_y, 0.40)
    col_rx = clamp(mid_half_w * 0.62, 10.0, 22.0)
    col_ry = clamp(flen * 0.17, 14.0, 26.0)
    collar_outer = make_oval_poly(collar_cx, collar_cy, col_rx, col_ry, ux, uy, 14)
    collar_inner = make_oval_poly(collar_cx, collar_cy, col_rx * 0.70, col_ry * 0.72, ux, uy, 12)
    insole_poly = make_oval_poly(collar_cx - ux * 1.5, collar_cy - uy * 1.5, col_rx * 0.52, col_ry * 0.56, ux, uy, 10)
    poly_fill(collar_outer, 0x262b36)
    poly_outline(collar_outer, 0x14171f, 2)
    poly_outline(collar_inner, 0x4a5468, 1)
    poly_fill(collar_inner, 0x12151c)
    poly_fill(insole_poly, 0x2d3546)
    rect(int(collar_cx - ux * 4.0) - 3, int(collar_cy - uy * 4.0) - 2, 6, 4, 0xd9a84e)
    return collar_cx, collar_cy, col_ry

def draw_shoe_upper_details(pts, heel_x, heel_y, toe_x, toe_y, mid_x, mid_y, ux, uy, rx, ry, mid_half_w):
    toe_front_idxs = [7, 8, 9, 10, 14, 15, 20, 24, 29, 30, 31]
    toe_cap_poly = [(pts[i][0], pts[i][1]) for i in toe_front_idxs]
    p_right = pts[31]
    p_left = pts[7]
    for k in range(1, 5):
        f = k / 5.0
        arch_push = math.sin(f * math.pi) * 7.5
        toe_cap_poly.append((lerp(p_right[0], p_left[0], f) + ux * arch_push, lerp(p_right[1], p_left[1], f) + uy * arch_push))
    poly_fill(toe_cap_poly, 0xebe7de)
    for k in range(len(toe_front_idxs), len(toe_cap_poly) - 1):
        a = toe_cap_poly[k]
        b = toe_cap_poly[k + 1]
        draw_line(a[0], a[1], b[0], b[1], 0xb8b0a2, 1)

    vamp_cx = lerp(mid_x, toe_x, 0.36)
    vamp_cy = lerp(mid_y, toe_y, 0.36)
    for k in range(-2, 3):
        off_r = k * (mid_half_w * 0.22)
        off_f = (2 - abs(k)) * 2.2
        rect(int(vamp_cx + rx * off_r + ux * off_f), int(vamp_cy + ry * off_r + uy * off_f), 2, 2, 0x6e1a18)

    heel_idxs = [39, 40, 41, 42, 43, 44, 45, 46, 47, 48]
    heel_poly = [(pts[i][0], pts[i][1]) for i in heel_idxs]
    heel_cx = lerp(heel_x, mid_x, 0.28)
    heel_cy = lerp(heel_y, mid_y, 0.28)
    for i in reversed(heel_idxs):
        heel_poly.append((lerp(pts[i][0], heel_cx, 0.42), lerp(pts[i][1], heel_cy, 0.42)))
    poly_fill(heel_poly, 0x8f201d)

    draw_line(heel_x - ux * 1.0, heel_y - uy * 1.0, heel_x - ux * 6.0, heel_y - uy * 6.0, 0x22262e, 5)
    draw_line(heel_x - ux * 1.0, heel_y - uy * 1.0, heel_x - ux * 6.0, heel_y - uy * 6.0, 0xf2efe9, 2)

    for side_idxs in ((1, 3, 5), (38, 36, 34)):
        p_back = pts[side_idxs[0]]
        p_mid = pts[side_idxs[1]]
        p_fwd = pts[side_idxs[2]]
        s0 = (lerp(p_back[0], mid_x, 0.16), lerp(p_back[1], mid_y, 0.16))
        s1 = (lerp(p_mid[0], mid_x, 0.26), lerp(p_mid[1], mid_y, 0.26))
        s2 = (lerp(p_fwd[0], mid_x, 0.18), lerp(p_fwd[1], mid_y, 0.18))
        draw_line(s0[0], s0[1], s1[0], s1[1], 0xf7f5f0, 3)
        draw_line(s1[0], s1[1], s2[0], s2[1], 0xf7f5f0, 2)
        draw_line(s0[0] + ux * 2.5, s0[1] + uy * 2.5, s1[0] + ux * 2.5, s1[1] + uy * 2.5, 0xffd23f, 1)

def draw_shoe(pts, ghost_pts=None, grab_pos=None, show_laces=True):
    upper_hull = shoe_outer_hull(pts)
    sole_hull = offset_poly(upper_hull, 3.6)

    # Drop shadow under rubber outsole
    poly_fill(sole_hull, 0x48000000, 4.0)

    # Faint neutral reference sneaker ghost while molding
    if ghost_pts is not None:
        gh = shoe_outer_hull(ghost_pts)
        gn = len(gh)
        for i in range(0, gn, 2):
            p0 = gh[i]
            p1 = gh[(i + 1) % gn]
            draw_line(p0[0], p0[1], p1[0], p1[1], 0x558ab5a0, 1)

    # Crisp white rubber midsole + dark vulcanized outsole rim
    poly_fill(sole_hull, 0xf2efe9)
    poly_outline(sole_hull, 0x22262e, 2)
    # Subtle rubber tread ticks along midsole edge
    sn = len(sole_hull)
    snorms = compute_normals(sole_hull)
    for i in range(0, sn, 2):
        sx, sy = sole_hull[i]
        nx, ny = snorms[i]
        draw_line(sx - nx * 1.5, sy - ny * 1.5, sx + nx * 0.5, sy + ny * 0.5, 0xc8c3b8, 1)

    # Classic crimson sneaker canvas/leather upper
    poly_fill(upper_hull, 0xc83832)

    # Key anatomical anchor points so every sneaker feature deforms with the mesh
    heel_x, heel_y = pts[43][0], pts[43][1]
    toe_x = (pts[10][0] + pts[15][0] + pts[20][0]) / 3.0
    toe_y = (pts[10][1] + pts[15][1] + pts[20][1]) / 3.0
    arch_x, arch_y = pts[2][0], pts[2][1]
    outer_x, outer_y = pts[35][0], pts[35][1]
    mid_x = (arch_x + outer_x) * 0.5
    mid_y = (arch_y + outer_y) * 0.5

    # Local shoe forward axis (heel -> toe) and right axis
    fdx = toe_x - heel_x
    fdy = toe_y - heel_y
    flen = max(1.0, hypot(fdx, fdy))
    ux, uy = fdx / flen, fdy / flen
    rx, ry = -uy, ux  # perpendicular to forward axis
    mid_half_w = clamp(hypot(outer_x - arch_x, outer_y - arch_y) * 0.5, 14.0, 42.0)

    draw_shoe_upper_details(pts, heel_x, heel_y, toe_x, toe_y, mid_x, mid_y, ux, uy, rx, ry, mid_half_w)

    # Crisp upper border outline
    poly_outline(upper_hull, 0x5c1412, 2)

    collar_cx, collar_cy, col_ry = draw_shoe_collar(heel_x, heel_y, mid_x, mid_y, flen, mid_half_w, ux, uy)
    if show_laces:
        draw_shoe_laces(collar_cx, collar_cy, col_ry, mid_x, mid_y, toe_x, toe_y, ux, uy, rx, ry, mid_half_w)

    # Vertex stitch pins (highlight those within Gaussian brush radius!)
    if grab_pos is not None:
        gx, gy = grab_pos
        for p in pts:
            d = hypot(p[0] - gx, p[1] - gy)
            if d < 32.0:
                col = 0xffe066 if d < 18.0 else 0xffa852
                rect(int(p[0]) - 1, int(p[1]) - 1, 3, 3, col)

def evaluate_fit(shoe_pts, foot_pts):
    cx, cy = poly_centroid(foot_pts)
    statuses = []
    pt_scores = []
    snug_cnt = 0
    pinch_cnt = 0
    gap_cnt = 0

    for i in range(NUM_PTS):
        sx, sy = shoe_pts[i]
        fx, fy = foot_pts[i]
        d = hypot(sx - fx, sy - fy)
        r_shoe = hypot(sx - cx, sy - cy)
        r_foot = hypot(fx - cx, fy - cy)

        if d <= 5.5:
            statuses.append(0)  # snug (green)
            snug_cnt += 1
        elif r_shoe < r_foot:
            statuses.append(1)  # tight pinch (red)
            pinch_cnt += 1
        else:
            statuses.append(2)  # loose gap (yellow)
            gap_cnt += 1

        eff = max(0.0, d - 1.8)
        sc = clamp(1.0 - eff / 16.0, 0.0, 1.0)
        pt_scores.append(sc)

    avg = sum(pt_scores) / NUM_PTS
    pct = clamp(int(avg * 100.0 + 0.5), 0, 100)
    return pct, statuses, snug_cnt, pinch_cnt, gap_cnt

def start_round(r_idx):
    g.round = r_idx
    g.target_foot, g.foot_label = generate_weird_foot(r_idx)
    g.neutral_shoe = make_neutral_shoe()
    g.shoe_pts = [[p[0], p[1]] for p in g.neutral_shoe]
    g.phase = "memorize"
    g.timer = 5.0
    g.last_sec = 5
    g.dragging = False
    g.drag_weights = None
    g.drag_start_pts = None
    g.drag_gx = 0.0
    g.drag_gy = 0.0
    g.lock_t = 0.25
    g.fit_pct = 0
    g.fit_statuses = None
    g.snug_cnt = 0
    g.pinch_cnt = 0
    g.gap_cnt = 0
    g.anim = 0.0
    g.tryon_sfx_done = False

def begin_mold_phase():
    g.phase = "mold"
    g.timer = 20.0
    g.last_sec = 20
    g.lock_t = 0.25
    g.dragging = False
    sfx("grab", 0.7)

def begin_tryon_phase():
    g.phase = "tryon"
    g.dragging = False
    g.anim = 0.0
    g.lock_t = 0.75
    g.tryon_sfx_done = False
    pct, st, sc, pc, gc = evaluate_fit(g.shoe_pts, g.target_foot)
    g.fit_pct = pct
    g.fit_statuses = st
    g.snug_cnt = sc
    g.pinch_cnt = pc
    g.gap_cnt = gc
    g.round_scores.append(pct)
    sfx("done", 0.8)

def start_run():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "play"
    g.submitted = False
    g.over_t = 0.0
    g.round_scores = []
    start_round(0)

def end_run():
    g.state = "over"
    g.over_t = t()
    g.over_lock = 0.55
    total = sum(g.round_scores)
    avg = int(total / 3.0 + 0.5)
    g.score = quick_score(total / 300.0)
    if g.score > g.best:
        g.best = g.score
    if not g.submitted:
        g.submitted = True
        challenge_submit(g.score, fmt_detail(f"AVG {avg}%"))

def in_rect(x, y, rx, ry, rw, rh):
    return rx <= x <= rx + rw and ry <= y <= ry + rh

def draw_button(label, rx, ry, rw, rh, base_col, hi_col):
    mx, my = mouse_x(), mouse_y()
    hov = in_rect(mx, my, rx, ry, rw, rh)
    rect(rx - 1, ry - 1, rw + 2, rh + 2, 0x101418)
    rect(rx, ry, rw, rh, hi_col if hov else base_col)
    rect(rx, ry, rw, 1, 0xf4ead2)
    tx = int(rx + rw * 0.5 - len(label) * 3.5)
    ty = int(ry + rh * 0.5 - 5)
    stext(label, tx, ty, 0xffffff, small=False)
    return hov

def _init():
    psx(1, 1)
    build_workbench_bg()
    g.state = "title"
    g.verb_t = 0.0
    g.over_t = 0.0
    g.submitted = False
    g.title_foot, g.title_label = generate_weird_foot(0)
    g.title_shoe = make_neutral_shoe()
    if challenge_mode():
        start_run()
        g.state = "verb"
        g.verb_t = 0.0

def _update():
    d = min(dt(), 0.05)
    mx, my = mouse_x(), mouse_y()

    if g.state == "title":
        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            sfx("done", 0.7)
            start_run()
        return

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "play"
        return

    if g.state == "over":
        if g.over_lock > 0.0:
            g.over_lock -= d
        if not challenge_mode() and (t() - g.over_t) > 0.55:
            if btnp(4) or mouse_btnp(0) or keyp("r") or keyp("space") or keyp("enter"):
                sfx("done", 0.7)
                start_run()
        return

    # State: play
    if g.lock_t > 0.0:
        g.lock_t -= d

    if g.phase == "memorize":
        g.timer -= d
        sec = ceil_int(g.timer)
        if sec < g.last_sec and sec > 0:
            g.last_sec = sec
            sfx("tick", 0.6)
        if g.timer <= 0.0:
            begin_mold_phase()
        return

    if g.phase == "mold":
        g.timer -= d
        sec = ceil_int(g.timer)
        if sec < g.last_sec and sec in (5, 4, 3, 2, 1):
            g.last_sec = sec
            sfx("tick", 0.7)

        # Mouse drag molding with Gaussian radius falloff
        if mouse_btnp(0):
            # Check if clicking DONE button first
            if in_rect(mx, my, 244, 217, 70, 20):
                begin_mold_end = True
            else:
                begin_mold_end = False
                # Check distance to nearest vertex
                min_d = 999.0
                for p in g.shoe_pts:
                    dd = hypot(p[0] - mx, p[1] - my)
                    if dd < min_d:
                        min_d = dd
                if min_d <= 38.0 or in_rect(mx, my, 56, 30, 208, 184):
                    g.dragging = True
                    g.drag_gx = mx
                    g.drag_gy = my
                    g.drag_start_pts = [[p[0], p[1]] for p in g.shoe_pts]
                    sigma = 17.5
                    denom = 2.0 * sigma * sigma
                    ws = []
                    for p in g.shoe_pts:
                        dd = hypot(p[0] - mx, p[1] - my)
                        ws.append(math.exp(-(dd * dd) / denom))
                    g.drag_weights = ws
                    sfx("grab", 0.75)

            if begin_mold_end:
                begin_tryon_phase()
                return

        if g.dragging:
            if mouse_btn(0):
                dx = mx - g.drag_gx
                dy = my - g.drag_gy
                for i in range(NUM_PTS):
                    w = g.drag_weights[i]
                    nx = clamp(g.drag_start_pts[i][0] + dx * w, 60.0, 260.0)
                    ny = clamp(g.drag_start_pts[i][1] + dy * w, 33.0, 210.0)
                    g.shoe_pts[i][0] = nx
                    g.shoe_pts[i][1] = ny
            else:
                g.dragging = False

        if (g.lock_t <= 0.0 and (btnp(4) or keyp("space") or keyp("enter"))) or g.timer <= 0.0:
            begin_tryon_phase()
        return

    if g.phase == "tryon":
        if g.anim < 1.0:
            g.anim = min(1.0, g.anim + d / 0.65)
        elif not g.tryon_sfx_done:
            g.tryon_sfx_done = True
            if g.fit_pct >= 70:
                sfx("snug", 0.85)
            else:
                sfx("pinch", 0.85)

        if g.anim >= 1.0 and g.lock_t <= 0.0:
            clicked_next = mouse_btnp(0) and in_rect(mx, my, 232, 217, 82, 20)
            if clicked_next or btnp(4) or keyp("space") or keyp("enter"):
                sfx("done", 0.65)
                if g.round < 2:
                    start_round(g.round + 1)
                else:
                    end_run()

def draw_grab_cursor(mx, my, active):
    # Cobbler awl / pinch ring cursor
    col = 0xffe066 if active else 0xffffff
    r = 16 if active else 18
    # Soft circle ring via 12 dots
    for k in range(12):
        ang = k * 0.5236 + t() * (2.5 if active else 0.6)
        px = int(mx + math.cos(ang) * r)
        py = int(my + math.sin(ang) * r)
        rect(px, py, 2, 2, col)
    rect(int(mx) - 3, int(my) - 1, 7, 2, col)
    rect(int(mx) - 1, int(my) - 3, 2, 7, col)

def _draw():
    cls(0x1e130c)
    image("bg", 0, 0, 320, 240)

    # Top HUD bar
    rect(0, 0, 320, 24, 0x1b120d)
    rect(0, 23, 320, 1, 0x5c3c28)

    if g.state == "title":
        # Preview sneaker behind title card
        bob = math.sin(t() * 2.5) * 3.0
        bob_shoe = [[p[0], p[1] + bob - 4.0] for p in g.title_shoe]
        draw_shoe(bob_shoe, show_laces=True)
        # Overlay title card
        rect(22, 34, 276, 174, 0xd8181410)
        rect(22, 34, 276, 2, 0xd99b52)
        rect(22, 206, 276, 2, 0xd99b52)

        ctext("SHOE", 44, 0xffe066)
        ctext("WEIRD-FOOT COBBLER", 60, 0xf2b892, small=True)

        rect(40, 76, 240, 1, 0x4d3a2c)
        stext("1. MEMORIZE WEIRD FOOT (5S)", 48, 86, 0xf4ead2, small=True)
        stext("2. DRAG LEATHER TO MOLD SHOE", 48, 102, 0xf4ead2, small=True)
        stext("3. TRY-ON & FIT SCORE X 3", 48, 118, 0xf4ead2, small=True)
        rect(40, 134, 240, 1, 0x4d3a2c)

        ctext("MOUSE DRAG: MOLD   SPACE/DONE: FIT", 144, 0x8fd6b4, small=True)
        if g.best > 0:
            ctext(f"BEST: {g.best}", 160, 0xffd23f, small=True)

        if int(t() * 2.5) % 2 == 0:
            ctext("CLICK OR PRESS SPACE TO START", 182, 0x44e068)
        return

    if g.state == "verb":
        draw_shoe(g.neutral_shoe, show_laces=True)
        ui_verb_flash("TIE IT!", "MEMORIZE WEIRD FOOT & MOLD SHOE", g.verb_t / 0.9)
        return

    if g.state == "over":
        rect(26, 26, 268, 174, 0xe8181410)
        rect(26, 26, 268, 2, 0xffe066)
        rect(26, 198, 268, 2, 0xffe066)

        ctext("SHOP CLOSED!", 36, 0xffe066)
        total = sum(g.round_scores)
        avg = int(total / 3.0 + 0.5)

        for i in range(len(g.round_scores)):
            sc = g.round_scores[i]
            col = 0x44e068 if sc >= 80 else (0xffd23f if sc >= 60 else 0xff5a5f)
            ctext(f"FOOT #{i + 1}: {sc}% FIT", 60 + i * 16, col)

        rect(54, 112, 212, 1, 0x5c3c28)
        ctext(f"SCORE: {g.score}   AVG: {avg}%", 122, 0xffffff)

        if avg >= 90:
            rank = "RANK S: ROYAL COBBLER!"
            rcol = 0x44e068
        elif avg >= 78:
            rank = "RANK A: MASTER SHAPER!"
            rcol = 0x8fd6b4
        elif avg >= 62:
            rank = "RANK B: DECENT COBBLER"
            rcol = 0xffd23f
        else:
            rank = "RANK C: TOE CRUSHER!"
            rcol = 0xff5a5f
        ctext(rank, 140, rcol)
        ctext(f"BEST: {g.best}", 158, 0xffe066, small=True)

        if not challenge_mode() and int(t() * 2.5) % 2 == 0:
            ctext("SPACE / R / CLICK TO RETRY", 180, 0x44e068, small=True)
        return

    # Play state HUD
    stext(f"FOOT {g.round + 1}/3", 8, 6, 0xffe066)
    tot_so_far = quick_score(sum(g.round_scores) / 300.0)
    stext(f"SCORE:{tot_so_far}", 246, 6, 0xf4ead2, small=True)

    # Bottom HUD bar
    rect(0, 215, 320, 25, 0x1b120d)
    rect(0, 215, 320, 1, 0x5c3c28)

    if g.phase == "memorize":
        ctext("MEMORIZE!", 6, 0x44e068)
        # Countdown bar
        frac = clamp(g.timer / 5.0, 0.0, 1.0)
        rect(0, 24, int(320 * frac), 3, 0x44e068)

        draw_foot(g.target_foot)

        # Big timer badge on left
        sec_str = fmt_time(g.timer)
        rect(6, 36, 42, 26, 0xd0181410)
        stext(sec_str, 12, 43, 0xffe066)

        # Trait badge
        ctext(g.foot_label, 223, 0xf2b892, small=True)
        return

    if g.phase == "mold":
        ctext("MOLD THE SHOE!", 6, 0xffd23f)
        frac = clamp(g.timer / 20.0, 0.0, 1.0)
        bar_col = 0xff5a5f if g.timer < 5.0 else 0xffd23f
        rect(0, 24, int(320 * frac), 3, bar_col)

        mx, my = mouse_x(), mouse_y()
        draw_shoe(g.shoe_pts, ghost_pts=g.neutral_shoe, grab_pos=(mx, my), show_laces=True)

        # Timer on left
        rect(6, 36, 42, 26, 0xd0181410)
        tcol = 0xff5a5f if g.timer < 5.0 else 0xffffff
        stext(fmt_time(g.timer), 10, 43, tcol)

        stext("DRAG OUTLINE TO PULL/PUSH | SPACE: DONE", 8, 223, 0xb8c7be, small=True)
        draw_button("DONE", 244, 217, 70, 20, 0x2d7a4d, 0x3ea367)

        if my > 24 and my < 216:
            draw_grab_cursor(mx, my, g.dragging)
        return

    if g.phase == "tryon":
        ctext("TRY-ON CHECK!", 6, 0x8fd6b4)

        # Slide-in easing
        u = clamp(g.anim, 0.0, 1.0)
        ease = 1.0 - (1.0 - u) * (1.0 - u) * (1.0 - u)
        y_off = -95.0 * (1.0 - ease)

        draw_shoe(g.shoe_pts, ghost_pts=None, grab_pos=None, show_laces=False)
        draw_foot(g.target_foot, y_offset=y_off, translucent=True)

        if g.anim >= 1.0:
            # Visualize all 50 points: snug (green), pinch (red), gap (yellow)
            for i in range(NUM_PTS):
                st = g.fit_statuses[i]
                sx, sy = g.shoe_pts[i]
                fx, fy = g.target_foot[i]
                if st == 0:
                    col = 0x44e068
                elif st == 1:
                    col = 0xff3b4e
                    draw_line(sx, sy, fx, fy, 0xff3b4e, 1)
                else:
                    col = 0xffd23f
                    draw_line(sx, sy, fx, fy, 0xffd23f, 1)
                rect(int(sx) - 1, int(sy) - 1, 3, 3, col)

            # Left panel: Score & Legend
            rect(4, 34, 52, 86, 0xe014100c)
            fcol = 0x44e068 if g.fit_pct >= 80 else (0xffd23f if g.fit_pct >= 60 else 0xff5a5f)
            stext("FIT", 18, 38, 0xffffff, small=True)
            stext(f"{g.fit_pct}%", 12, 49, fcol)

            rect(8, 68, 5, 5, 0x44e068)
            stext(f"SNUG {g.snug_cnt}", 15, 67, 0x44e068, small=True)
            rect(8, 82, 5, 5, 0xff3b4e)
            stext(f"PNCH {g.pinch_cnt}", 15, 81, 0xff3b4e, small=True)
            rect(8, 96, 5, 5, 0xffd23f)
            stext(f"GAP  {g.gap_cnt}", 15, 95, 0xffd23f, small=True)

            # Reaction text
            if g.fit_pct >= 88:
                msg = "PERFECT COBBLING!"
            elif g.fit_pct >= 72:
                msg = "NICE COMFY FIT!"
            elif g.pinch_cnt > g.gap_cnt:
                msg = "OUCH! TOO TIGHT!"
            else:
                msg = "FLOPPY CLOWN SHOE!"
            stext(msg, 8, 223, fcol, small=True)

            btn_lbl = "NEXT" if g.round < 2 else "FINISH"
            draw_button(btn_lbl, 232, 217, 82, 20, 0x2d7a4d, 0x3ea367)
        else:
            stext("SLIDING FOOT IN...", 8, 223, 0xf4ead2, small=True)
