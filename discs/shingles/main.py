# SHINGLES
# Lay all 10 roof shingles across 2 rows, zoom in, and nail both top corners!
#   Roof View:  Click empty slot to lay shingle; click laid shingle to zoom in
#   Zoom View:  Click top-left & top-right nail targets; ESC / SPACE / BACK to zoom out
import math

TIME_LIMIT = 65.0
COLS = 5
ROWS = 2
TOTAL_SHINGLES = COLS * ROWS

# Roof slot layout (320x240)
SLOT_W = 52
SLOT_H = 54
SLOT_GAP_X = 6
SLOT_GAP_Y = 8
GRID_X0 = 18
GRID_Y0 = 70

# Zoom view shingle & nail target coordinates
ZM_X = 48
ZM_Y = 58
ZM_W = 224
ZM_H = 128
NAIL_L = (86, 88)
NAIL_R = (234, 88)
NAIL_HIT_R = 20
BACK_BTN = (102, 200, 116, 26)

SHINGLE_PALETTES = [
    (0x7c4632, 0x5c3020, 0x9c6048),  # warm cedar
    (0x6e3f2d, 0x4f2a1c, 0x8e5840),  # deep cedar
    (0x844c36, 0x603322, 0xa4684e),  # sunlit cedar
]


class Obj:
    pass


g = Obj()
g.best_score = 0
g.best_time = 999.0


# ============================================================================
# HELPERS & 2D PIXEL DRAWING
# ============================================================================

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def pt_in(mx, my, x, y, w, h):
    return mx >= x and mx < x + w and my >= y and my < y + h


def dist2(x0, y0, x1, y1):
    dx = x1 - x0
    dy = y1 - y0
    return dx * dx + dy * dy


def fmt_time(sec):
    s = max(0.0, sec)
    tenths = int(round(s * 10.0))
    return str(tenths // 10) + "." + str(tenths % 10)


def center_x(s, small=False):
    cw = 4.0 if small else 7.0
    return int(160.0 - len(s) * cw * 0.5)


def shadow_text(s, x, y, col, small=False):
    text(s, int(x) + 1, int(y) + 1, 0x0a0d14, small=small)
    text(s, int(x), int(y), col, small=small)


def center_text(s, y, col, small=False):
    shadow_text(s, center_x(s, small), y, col, small=small)


def draw_outline(x, y, w, h, col, thick=1):
    x, y, w, h, thick = int(x), int(y), int(w), int(h), int(thick)
    rect(x, y, w, thick, col)
    rect(x, y + h - thick, w, thick, col)
    rect(x, y, thick, h, col)
    rect(x + w - thick, y, thick, h, col)


def draw_circle(cx, cy, r, col):
    cx, cy, r = int(cx), int(cy), int(r)
    if r <= 0:
        return
    r2 = r * r
    for dy in range(-r, r + 1):
        dx = int(math.sqrt(max(0, r2 - dy * dy)))
        if dx >= 0:
            rect(cx - dx, cy + dy, dx * 2 + 1, 1, col)


def draw_ring(cx, cy, r_out, r_in, col):
    cx, cy, r_out, r_in = int(cx), int(cy), int(r_out), int(r_in)
    ro2 = r_out * r_out
    ri2 = r_in * r_in
    for dy in range(-r_out, r_out + 1):
        xo = int(math.sqrt(max(0, ro2 - dy * dy)))
        if abs(dy) < r_in:
            xi = int(math.sqrt(max(0, ri2 - dy * dy)))
            if xo > xi:
                rect(cx - xo, cy + dy, xo - xi, 1, col)
                rect(cx + xi + 1, cy + dy, xo - xi, 1, col)
        else:
            rect(cx - xo, cy + dy, xo * 2 + 1, 1, col)


def draw_line(x0, y0, x1, y1, col, thick=2):
    dx = x1 - x0
    dy = y1 - y0
    steps = int(max(abs(dx), abs(dy)))
    if steps < 1:
        rect(int(x0), int(y0), thick, thick, col)
        return
    step_inc = max(1, thick)
    n = max(1, steps // step_inc)
    for i in range(n + 1):
        u = i / float(n)
        px = int(x0 + dx * u - thick * 0.5)
        py = int(y0 + dy * u - thick * 0.5)
        rect(px, py, thick, thick, col)


def slot_rect(idx):
    r = idx // COLS
    c = idx % COLS
    # Slight brick stagger on bottom row for visual charm while staying aligned
    x = GRID_X0 + c * (SLOT_W + SLOT_GAP_X)
    y = GRID_Y0 + r * (SLOT_H + SLOT_GAP_Y)
    return (x, y, SLOT_W, SLOT_H)


def add_popup(msg, sx, sy, col, life=0.85):
    g.popups.append([msg, float(sx), float(sy), col, 0.0, life])


def add_sparks(sx, sy, col, count=10):
    for _ in range(count):
        ang = rnd(6.283)
        spd = 26.0 + rnd(74.0)
        g.sparks.append([
            float(sx), float(sy),
            math.cos(ang) * spd, math.sin(ang) * spd - 24.0,
            col, 0.0, 0.22 + rnd(0.24),
        ])


# ============================================================================
# STATE & LIFECYCLE
# ============================================================================

def reset_run():
    g.elapsed = 0.0
    g.view = "roof"      # "roof" or "zoom"
    g.zoom_idx = -1
    g.zoom_anim = 0.0
    g.cursor_idx = 0
    g.misclicks = 0
    g.score = 0
    g.shake = 0.0
    g.flash_col = 0
    g.flash_t = 0.0
    g.hammer_t = 0.0
    g.hammer_x = 160
    g.hammer_y = 90
    g.won = False
    g.over_t = 0.0
    g.popups = []
    g.sparks = []
    g.slots = []
    for i in range(TOTAL_SHINGLES):
        g.slots.append({
            "laid": False,
            "nl": False,
            "nr": False,
            "pop": 0.0,
            "pal": SHINGLE_PALETTES[(i * 2 + (i // COLS)) % len(SHINGLE_PALETTES)],
            "bents": [],  # list of (x, y) misclick bent nail positions in zoom coords
        })


def _init():
    stop_sounds()
    g.state = "title"
    reset_run()


def start_game():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "play"
    reset_run()
    sfx("zoom", 0.65)


def count_done():
    done = 0
    laid = 0
    for s in g.slots:
        if s["laid"]:
            laid += 1
            if s["nl"] and s["nr"]:
                done += 1
    return (done, laid)


def finish_run(won):
    g.state = "over"
    g.won = won
    g.over_t = t()
    done, _ = count_done()
    if won:
        clean_bonus = 250 if g.misclicks == 0 else 0
        raw = 3500.0 - g.elapsed * 46.0 - g.misclicks * 85.0 + clean_bonus
        g.score = max(100, int(round(raw)))
        if g.score > g.best_score:
            g.best_score = g.score
        if g.elapsed < g.best_time:
            g.best_time = g.elapsed
        g.flash_col = 0x62f29c
        g.flash_t = 0.45
        sfx("win", 0.9)
        if challenge_mode():
            challenge_submit(g.score, fmt_time(g.elapsed) + "s")
    else:
        g.score = done * 140
        sfx("fail", 0.85)
        if challenge_mode():
            challenge_submit(g.score, str(done) + "/10 DONE")


def trigger_lay(idx):
    s = g.slots[idx]
    s["laid"] = True
    s["pop"] = 1.0
    x, y, w, h = slot_rect(idx)
    sfx("lay", 0.78)
    add_sparks(x + w * 0.5, y + h * 0.5, 0xd8b08a, 8)
    add_popup("LAID!", x + w * 0.5, y + 6, 0xffe058, 0.65)


def enter_zoom(idx):
    g.view = "zoom"
    g.zoom_idx = idx
    g.zoom_anim = 1.0
    sfx("zoom", 0.65)


def exit_zoom():
    g.view = "roof"
    g.zoom_idx = -1
    g.zoom_anim = 0.0
    sfx("zoom", 0.55)


def drive_nail(side):
    s = g.slots[g.zoom_idx]
    nx, ny = NAIL_L if side == "l" else NAIL_R
    g.hammer_t = 0.22
    g.hammer_x = nx
    g.hammer_y = ny
    if side == "l":
        s["nl"] = True
    else:
        s["nr"] = True
    g.shake = 0.16
    g.flash_col = 0x62f29c
    g.flash_t = 0.10
    sfx("nail", 0.88)
    add_sparks(nx, ny, 0xffe45c, 12)
    add_popup("NAILED!", nx, ny - 16, 0x62f29c, 0.72)

    if s["nl"] and s["nr"]:
        done, _ = count_done()
        if done >= TOTAL_SHINGLES:
            finish_run(True)
        else:
            sfx("secured", 0.82)
            add_popup("SECURED!", 160, 44, 0x62f29c, 0.95)


def trigger_bent_nail(mx, my):
    s = g.slots[g.zoom_idx]
    g.misclicks += 1
    g.hammer_t = 0.24
    g.hammer_x = int(mx)
    g.hammer_y = int(my)
    g.shake = 0.36
    g.flash_col = 0xff5a66
    g.flash_t = 0.18
    if len(s["bents"]) < 10:
        s["bents"].append((int(clamp(mx, ZM_X + 8, ZM_X + ZM_W - 8)), int(clamp(my, ZM_Y + 8, ZM_Y + ZM_H - 8))))
    sfx("bent", 0.82)
    add_sparks(mx, my, 0xff5a66, 10)
    add_popup("BENT NAIL! -85", mx, my - 12, 0xff5a66, 0.85)


def _update():
    d = min(dt(), 0.05)
    g.shake = max(0.0, g.shake - d * 2.8)
    g.flash_t = max(0.0, g.flash_t - d)
    g.hammer_t = max(0.0, g.hammer_t - d)
    if g.zoom_anim > 0.0:
        g.zoom_anim = max(0.0, g.zoom_anim - d * 8.0)

    for s in g.slots:
        if s["pop"] > 0.0:
            s["pop"] = max(0.0, s["pop"] - d * 6.0)

    alive_p = []
    for p in g.popups:
        p[4] += d
        p[2] -= d * 24.0
        if p[4] < p[5]:
            alive_p.append(p)
    g.popups = alive_p

    alive_s = []
    for sp in g.sparks:
        sp[5] += d
        sp[0] += sp[2] * d
        sp[1] += sp[3] * d
        sp[3] += 155.0 * d
        if sp[5] < sp[6]:
            alive_s.append(sp)
    g.sparks = alive_s

    if g.state == "title":
        if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
            start_game()
        return

    if g.state == "over":
        if not challenge_mode() and t() - g.over_t > 0.5:
            if btnp(4) or keyp("enter") or keyp("space") or keyp("r") or mouse_btnp(0):
                start_game()
        return

    if not challenge_mode() and keyp("r"):
        start_game()
        return

    g.elapsed += d
    if g.elapsed >= TIME_LIMIT:
        g.elapsed = TIME_LIMIT
        finish_run(False)
        return

    mx, my = mouse_x(), mouse_y()

    if g.view == "roof":
        # Keyboard cursor navigation fallback
        r = g.cursor_idx // COLS
        c = g.cursor_idx % COLS
        if btnp(0) or keyp("left") or keyp("a"):
            c = (c - 1) % COLS
            g.cursor_idx = r * COLS + c
        elif btnp(1) or keyp("right") or keyp("d"):
            c = (c + 1) % COLS
            g.cursor_idx = r * COLS + c
        elif btnp(2) or keyp("up") or keyp("w"):
            r = (r - 1) % ROWS
            g.cursor_idx = r * COLS + c
        elif btnp(3) or keyp("down") or keyp("s"):
            r = (r + 1) % ROWS
            g.cursor_idx = r * COLS + c

        if btnp(4) or keyp("space") or keyp("enter"):
            s = g.slots[g.cursor_idx]
            if not s["laid"]:
                trigger_lay(g.cursor_idx)
            else:
                enter_zoom(g.cursor_idx)
            return

        if mouse_btnp(0):
            for i in range(TOTAL_SHINGLES):
                x, y, w, h = slot_rect(i)
                if pt_in(mx, my, x, y, w, h):
                    g.cursor_idx = i
                    s = g.slots[i]
                    if not s["laid"]:
                        trigger_lay(i)
                    else:
                        enter_zoom(i)
                    return

    else:
        # Zoomed-in single shingle view
        s = g.slots[g.zoom_idx]

        # Back to Roof: ESC, SPACE, Right-Click, or Back button
        if keyp("escape") or keyp("space") or btnp(4) or btnp(5) or mouse_btnp(1):
            exit_zoom()
            return

        # Optional quick keyboard nail triggers (1 / 2 or A / D)
        if keyp("1") or keyp("q") or keyp("a") or keyp("left"):
            if not s["nl"]:
                drive_nail("l")
            else:
                trigger_bent_nail(NAIL_L[0], NAIL_L[1])
            return
        if keyp("2") or keyp("e") or keyp("d") or keyp("right"):
            if not s["nr"]:
                drive_nail("r")
            else:
                trigger_bent_nail(NAIL_R[0], NAIL_R[1])
            return

        if mouse_btnp(0):
            # UI Back button
            if pt_in(mx, my, BACK_BTN[0], BACK_BTN[1], BACK_BTN[2], BACK_BTN[3]):
                exit_zoom()
                return
            # Top-left nail target
            if dist2(mx, my, NAIL_L[0], NAIL_L[1]) <= NAIL_HIT_R * NAIL_HIT_R:
                if not s["nl"]:
                    drive_nail("l")
                else:
                    trigger_bent_nail(mx, my)
                return
            # Top-right nail target
            if dist2(mx, my, NAIL_R[0], NAIL_R[1]) <= NAIL_HIT_R * NAIL_HIT_R:
                if not s["nr"]:
                    drive_nail("r")
                else:
                    trigger_bent_nail(mx, my)
                return
            # Misclick anywhere else on the shingle body!
            if pt_in(mx, my, ZM_X, ZM_Y, ZM_W, ZM_H):
                trigger_bent_nail(mx, my)
                return


# ============================================================================
# RENDERING
# ============================================================================

def draw_sky_and_roof_frame(ox, oy):
    # Sunny blue sky band at top
    cls(0x529ce0)
    rect(0, 20, 320, 40, 0x6cb4f0)
    # Drifting clouds
    c1 = int((t() * 8.0) % 360.0) - 40
    c2 = int((t() * 5.0 + 170.0) % 360.0) - 40
    for cx, cy in ((c1, 28), (c2, 34)):
        rect(cx, cy, 34, 9, 0xeef6ff)
        rect(cx + 6, cy - 5, 20, 7, 0xffffff)
    # Brick chimney peeking behind top-left ridge
    rect(24 + ox, 24 + oy, 30, 32, 0x9c4234)
    rect(22 + ox, 22 + oy, 34, 5, 0xb85644)
    for by in range(28, 52, 6):
        rect(24 + ox, by + oy, 30, 1, 0x6b2c22)

    # Roof ridge beam at top
    rect(0, 50 + oy, 320, 8, 0x6e4426)
    rect(0, 50 + oy, 320, 2, 0x9c6840)
    rect(0, 58 + oy, 320, 3, 0x3b2212)

    # Dark tar-paper underlayment deck
    rect(0, 61 + oy, 320, 145, 0x262a34)
    # Subtle tar-paper seams and chalk grid lines
    for ry in (66, 127, 194):
        rect(8 + ox, ry + oy, 304, 1, 0x384050)
    for rx in range(15, 310, 58):
        rect(rx + ox, 64 + oy, 1, 134, 0x323948)

    # Wooden fascia & aluminum rain gutter along bottom edge
    rect(0, 206 + oy, 320, 12, 0x8e9aa8)
    rect(0, 206 + oy, 320, 3, 0xc8d4e4)
    rect(0, 215 + oy, 320, 3, 0x5c6674)
    # House wall siding peeking beneath gutter
    rect(0, 218 + oy, 320, 22, 0xded4be)
    for sy in (224, 232):
        rect(0, sy + oy, 320, 1, 0xbab09a)


def draw_roof_overview(ox, oy):
    draw_sky_and_roof_frame(ox, oy)
    mx, my = mouse_x(), mouse_y()
    now = t()

    for i in range(TOTAL_SHINGLES):
        s = g.slots[i]
        x, y, w, h = slot_rect(i)
        x += ox
        y += oy
        hov = (g.state == "play") and pt_in(mx, my, x - ox, y - oy, w, h)
        is_cur = (g.state == "play") and (i == g.cursor_idx)

        if not s["laid"]:
            # Empty chalk slot ready for a shingle
            bg = 0x2f3746 if hov else 0x202530
            rect(x, y, w, h, bg)
            bd = 0xffe058 if hov else (0x5278a4 if is_cur else 0x444e60)
            draw_outline(x, y, w, h, bd, 2 if hov else 1)
            # Dashed inner cross
            rect(x + w // 2 - 6, y + h // 2, 13, 1, 0x5c6a82)
            rect(x + w // 2, y + h // 2 - 6, 1, 13, 0x5c6a82)
            lbl = "LAY" if hov else ("#" + str(i + 1))
            text(lbl, x + int((w - len(lbl) * 4) // 2), y + h - 10, 0xffe058 if hov else 0x6f809c, small=True)
        else:
            # Laid shingle! Subtle wind wiggle if not yet nailed on both corners
            secured = s["nl"] and s["nr"]
            wiggle = 0 if secured else int(math.sin(now * 6.5 + i * 1.1) * 1.4)
            pop_y = -int(s["pop"] * 6.0)
            sx = x
            sy = y + wiggle + pop_y
            c_main, c_dark, c_hi = s["pal"]

            # Drop shadow
            rect(sx + 2, sy + 3, w, h, 0x12161e)
            # Shingle body
            rect(sx, sy, w, h, c_dark)
            rect(sx + 2, sy + 2, w - 4, h - 5, c_main)
            rect(sx + 2, sy + 2, w - 4, 3, c_hi)
            # Decorative shingle tab seam notches at bottom
            rect(sx + w // 3, sy + h - 14, 2, 14, c_dark)
            rect(sx + (w * 2) // 3, sy + h - 14, 2, 14, c_dark)
            # Wood/asphalt texture grain specks
            rect(sx + 8, sy + 20, 10, 2, c_dark)
            rect(sx + 28, sy + 30, 12, 2, c_hi)

            # Top-left & Top-right nail indicators
            for is_done, nx in ((s["nl"], sx + 9), (s["nr"], sx + w - 10)):
                ny = sy + 10
                if is_done:
                    draw_circle(nx, ny, 3, 0x3c4452)
                    draw_circle(nx, ny, 2, 0xd8e4f4)
                    rect(nx - 1, ny - 1, 1, 1, 0xffffff)
                else:
                    # Pulsing amber target dot showing nail still needed
                    pcol = 0xffe058 if (int(now * 5.0) % 2 == 0) else 0xff8c42
                    draw_circle(nx, ny, 3, 0x1a1e28)
                    rect(nx - 1, ny - 1, 3, 3, pcol)

            # Status pill at bottom of shingle
            if secured:
                draw_outline(sx, sy, w, h, 0x62f29c, 1)
                rect(sx + 10, sy + h - 13, w - 20, 9, 0xcc123420)
                text("OK!", sx + 20, sy + h - 11, 0x62f29c, small=True)
            else:
                n_cnt = (1 if s["nl"] else 0) + (1 if s["nr"] else 0)
                rect(sx + 7, sy + h - 13, w - 14, 9, 0xcc1a120a)
                lbl = "ZOOM" if hov else (str(n_cnt) + "/2")
                text(lbl, sx + int((w - len(lbl) * 4) // 2), sy + h - 11, 0xffe058 if hov else 0xffa652, small=True)

            if hov:
                draw_outline(sx - 1, sy - 1, w + 2, h + 2, 0xffe058, 2)
            elif is_cur:
                draw_outline(sx - 1, sy - 1, w + 2, h + 2, 0x46c8ff, 1)

    # Bottom status helper strip
    if g.state == "play":
        rect(0, 224, 320, 16, 0xc80d1422)
        done, laid = count_done()
        if laid < TOTAL_SHINGLES:
            hint = "CLICK SLOT TO LAY SHINGLE, CLICK LAID SHINGLE TO ZOOM"
        else:
            hint = "ALL LAID! CLICK ANY UN-NAILED SHINGLE TO ZOOM & NAIL"
        center_text(hint, 229, 0xc8daf0, small=True)


def draw_zoom_view(ox, oy):
    s = g.slots[g.zoom_idx]
    mx, my = mouse_x(), mouse_y()
    now = t()

    # Dark tar-paper close-up background
    cls(0x1e232c)
    for gx in range(0, 320, 16):
        rect(gx, 20, 1, 220, 0x252b36)
    for gy in range(20, 240, 16):
        rect(0, gy, 320, 1, 0x252b36)

    # Neighboring shingle hints peeking on left/right edges
    rect(0, ZM_Y + 6 + oy, 28, ZM_H - 12, 0x44261a)
    rect(292, ZM_Y + 6 + oy, 28, ZM_H - 12, 0x44261a)

    # Subtle zoom-in pop scale effect
    shrink = int(g.zoom_anim * 22.0)
    x = ZM_X + shrink + ox
    y = ZM_Y + shrink // 2 + oy
    w = ZM_W - shrink * 2
    h = ZM_H - shrink
    c_main, c_dark, c_hi = s["pal"]

    # Drop shadow
    rect(x + 5, y + 6, w, h, 0x0b0e14)
    # Main close-up shingle body
    rect(x, y, w, h, c_dark)
    rect(x + 4, y + 4, w - 8, h - 10, c_main)
    rect(x + 4, y + 4, w - 8, 6, c_hi)
    # Asphalt granule texture details
    for gx, gy, gw in ((22, 48, 34), (110, 36, 42), (168, 54, 30), (44, 78, 48), (132, 84, 36), (76, 102, 44)):
        if x + gx + gw < x + w - 6 and y + gy < y + h - 16:
            rect(x + gx, y + gy, gw, 3, c_dark)
            rect(x + gx + 2, y + gy + 3, gw - 4, 2, c_hi)
    # Bottom 3-tab shingle cutouts
    rect(x + w // 3 - 2, y + h - 30, 5, 30, 0x1e232c)
    rect(x + (w * 2) // 3 - 2, y + h - 30, 5, 30, 0x1e232c)

    # Horizontal nail-line chalk guide across upper third
    for lx in range(x + 12, x + w - 12, 8):
        rect(lx, y + 30, 4, 1, 0xaa8c6e)

    # Render any bent-nail misclick scars on this shingle
    for bx, by in s["bents"]:
        draw_line(bx + ox, by + oy, bx + 8 + ox, by - 6 + oy, 0x8a96a8, 2)
        draw_circle(bx + 8 + ox, by - 6 + oy, 3, 0xff5a66)

    # Draw Top-Left and Top-Right Nail Targets!
    for side, pos, done_flag, lbl in (
        ("l", NAIL_L, s["nl"], "TOP-LEFT"),
        ("r", NAIL_R, s["nr"], "TOP-RIGHT"),
    ):
        nx = pos[0] + ox
        ny = pos[1] + oy
        hov = (g.state == "play") and (dist2(mx, my, pos[0], pos[1]) <= NAIL_HIT_R * NAIL_HIT_R)

        if done_flag:
            # Shiny driven roofing nail head
            draw_circle(nx, ny, 11, 0x3b2216)
            draw_circle(nx, ny, 9, 0x525c6c)
            draw_circle(nx, ny, 7, 0xb8c6da)
            draw_circle(nx - 2, ny - 2, 3, 0xf2f8ff)
            text("NAILED", nx - 12, ny + 14, 0x62f29c, small=True)
        else:
            # Pulsing clickable target reticle!
            pulse = 1 if (int(now * 6.0) % 2 == 0) else 0
            r_col = 0x62f29c if hov else (0xffe058 if pulse else 0x46c8ff)
            draw_circle(nx, ny, 16, 0x331610)
            draw_ring(nx, ny, 16 + pulse, 13 + pulse, r_col)
            draw_ring(nx, ny, 8, 6, 0xffffff if hov else r_col)
            rect(nx - 2, ny - 2, 5, 5, 0xffe058 if hov else 0xffffff)
            text(lbl, nx - len(lbl) * 2, ny + 20, 0xffe058 if hov else 0xc8daf0, small=True)

    # Shingle title banner above zoom area
    secured = s["nl"] and s["nr"]
    hdr_col = 0x62f29c if secured else 0xffe058
    hdr = "SHINGLE #" + str(g.zoom_idx + 1) + " SECURED! PRESS BACK" if secured else "SHINGLE #" + str(g.zoom_idx + 1) + " - NAIL BOTH TOP CORNERS"
    center_text(hdr, 30, hdr_col, small=True)
    center_text("CLICK TOP-LEFT & TOP-RIGHT TARGETS (OR A/D)", 42, 0x9ec8e8, small=True)

    # Animated hammer strike visual
    if g.hammer_t > 0.0:
        u = 1.0 - (g.hammer_t / 0.22)
        hx = g.hammer_x + 28 + int((1.0 - u) * 14) + ox
        hy = g.hammer_y + 22 - int(math.sin(u * 3.14159) * 18) + oy
        draw_line(hx, hy, hx - 22, hy - 22, 0x9c6434, 5)
        draw_line(hx - 28, hy - 18, hx - 14, hy - 30, 0x8e9cb0, 7)

    # Big tactile BACK UI button at bottom
    bx, by, bw, bh = BACK_BTN
    bhov = (g.state == "play") and pt_in(mx, my, bx, by, bw, bh)
    bg = 0x2c6e46 if (secured and bhov) else (0x204d34 if secured else (0x2d466a if bhov else 0x1b293e))
    bd = 0x62f29c if secured else (0xffe058 if bhov else 0x4b6890)
    rect(bx, by, bw, bh, bg)
    draw_outline(bx, by, bw, bh, bd, 2 if (bhov or secured) else 1)
    btxt = "< BACK [SPACE]"
    shadow_text(btxt, bx + int((bw - len(btxt) * 7) // 2), by + 7, 0xffffff if (bhov or secured) else 0xc8daf0)


def draw_hud():
    now = t()

    if g.flash_t > 0.0:
        draw_outline(0, 0, 320, 240, g.flash_col, 4)

    # Top HUD bar
    rect(0, 0, 320, 20, 0x0d1320)
    rect(0, 19, 320, 1, 0x304868)
    done, _ = count_done()
    shadow_text("NAILED " + str(done) + "/10", 8, 4, 0x62f29c if done == TOTAL_SHINGLES else 0x46c8ff)

    rem = max(0.0, TIME_LIMIT - g.elapsed)
    t_col = 0xff4858 if rem <= 10.0 else 0xffffff
    center_text("TIME " + fmt_time(g.elapsed) + "s", 4, t_col)

    m_str = "BENT:" + str(g.misclicks)
    shadow_text(m_str, 312 - len(m_str) * 7, 4, 0xff7a82 if g.misclicks > 0 else 0x9fb8d4)

    frac = clamp(rem / TIME_LIMIT, 0.0, 1.0)
    rect(0, 18, int(320 * frac), 2, 0xff4858 if rem <= 10.0 else 0x46c8ff)

    # Sparks & popups
    for sp in g.sparks:
        rect(int(sp[0]), int(sp[1]), 2, 2, sp[4])
    for p in g.popups:
        shadow_text(p[0], int(p[1] - len(p[0]) * 3.5), int(p[2]), p[3])

    # Title Overlay
    if g.state == "title":
        rect(0, 0, 320, 240, 0x96080e18)
        rect(22, 32, 276, 172, 0xea101828)
        rect(22, 32, 276, 3, 0xffe058)
        rect(22, 202, 276, 2, 0x304868)
        center_text("HOUSE GAUNTLET - STAGE 4", 42, 0x46c8ff, small=True)
        center_text("SHINGLES", 56, 0xffe058)
        center_text("LAY 10 SHINGLES ACROSS 2 ROWS,", 82, 0xffffff, small=True)
        center_text("ZOOM IN & NAIL BOTH TOP CORNERS!", 94, 0xc8daf0, small=True)
        rect(34, 110, 252, 42, 0x18253a)
        center_text("CLICK SLOT : LAY SHINGLE", 116, 0x9ec8e8, small=True)
        center_text("CLICK SHINGLE : ZOOM IN TO NAIL", 127, 0x9ec8e8, small=True)
        center_text("CLICK 2 NAILS -> ESC / SPACE / BACK", 138, 0x9ec8e8, small=True)
        pulse = (int(now * 3.0) % 2) == 0
        center_text("CLICK OR SPACE TO START", 166, 0x62f29c if pulse else 0x3ac272)
        if g.best_score > 0:
            center_text("BEST: " + str(g.best_score) + " (" + fmt_time(g.best_time) + "s)", 186, 0xffe058, small=True)

    # Game Over / Win Overlay
    elif g.state == "over":
        rect(0, 0, 320, 240, 0xb2080d16)
        rect(32, 32, 256, 170, 0xec101828)
        rect(32, 32, 256, 3, 0x62f29c if g.won else 0xff5a66)
        rect(32, 200, 256, 2, 0x304868)
        center_text("ROOF COMPLETE!" if g.won else "RAINY ROOF!", 44, 0x62f29c if g.won else 0xff5a66)
        center_text("SCORE: " + str(g.score), 72, 0xffe058)
        center_text("TIME: " + fmt_time(g.elapsed) + "s", 94, 0xffffff)
        center_text("BENT NAILS: " + str(g.misclicks), 112, 0xff7a82 if g.misclicks > 0 else 0x62f29c)
        if g.won and g.misclicks == 0:
            center_text("MASTER ROOFER! +250", 132, 0x46c8ff, small=True)
        if not challenge_mode():
            pulse = (int(now * 3.0) % 2) == 0
            center_text("CLICK OR SPACE TO PLAY AGAIN", 164, 0x62f29c if pulse else 0x3ac272)


def _draw():
    ox = int((rnd(2.0) - 1.0) * g.shake * 7.0) if g.shake > 0.01 else 0
    oy = int((rnd(2.0) - 1.0) * g.shake * 6.0) if g.shake > 0.01 else 0
    if g.view == "zoom" and g.zoom_idx >= 0 and g.state == "play":
        draw_zoom_view(ox, oy)
    else:
        draw_roof_overview(ox, oy)
    draw_hud()
