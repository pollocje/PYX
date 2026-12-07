# ORDINARY CROSS
# Fast 5x5 procedural picture-cross puzzle solvable in under 30 seconds!
#   Left-Click / Drag:  Fill cell (or Mark X when in X mode)
#   Right-Click / Drag: Mark / unmark X
#   X / Tab / Button:   Toggle FILL / MARK X mode
#   Arrows / WASD:      Move cursor; Space / Enter to apply
import math

TIME_LIMIT = 30.0
GRID_N = 5
CELL = 26
GX = 98
GY = 82
FULL_MASK = (1 << GRID_N) - 1

# Cell states
ST_EMPTY = 0
ST_FILL = 1
ST_X = 2


class Obj:
    pass


g = Obj()
g.best_score = 0
g.best_time = 99.9


def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def rint(n):
    if n <= 1:
        return 0
    v = int(rnd(n))
    return n - 1 if v >= n else v


def fmt_time(sec):
    s = max(0.0, sec)
    tenths = int(round(s * 10.0))
    return str(tenths // 10) + "." + str(tenths % 10)


def center_x(s, small=False):
    cw = 4 if small else 7
    return int(160 - len(s) * cw * 0.5)


def shadow_text(s, x, y, col, small=False):
    text(s, int(x) + 1, int(y) + 1, 0x0d121c, small=small)
    text(s, int(x), int(y), col, small=small)


def center_text(s, y, col, small=False):
    shadow_text(s, center_x(s, small), y, col, small=small)


# ============================================================================
# NONOGRAM CLUES & UNIQUE LINE-SOLVABLE GENERATOR
# ============================================================================

def line_clue(bits):
    runs = []
    cur = 0
    for i in range(GRID_N):
        if (bits >> i) & 1:
            cur += 1
        elif cur > 0:
            runs.append(cur)
            cur = 0
    if cur > 0:
        runs.append(cur)
    if not runs:
        return (0,)
    return tuple(runs)


MASKS_BY_CLUE = {}
for _m in range(1 << GRID_N):
    _c = line_clue(_m)
    if _c not in MASKS_BY_CLUE:
        MASKS_BY_CLUE[_c] = []
    MASKS_BY_CLUE[_c].append(_m)


def grid_clues(sol):
    r_clues = []
    for r in range(GRID_N):
        bits = 0
        for c in range(GRID_N):
            if sol[r][c]:
                bits |= (1 << c)
        r_clues.append(line_clue(bits))
    c_clues = []
    for c in range(GRID_N):
        bits = 0
        for r in range(GRID_N):
            if sol[r][c]:
                bits |= (1 << r)
        c_clues.append(line_clue(bits))
    return r_clues, c_clues


def is_line_solvable(r_clues, c_clues):
    # Iterative line deduction: if all 25 cells resolve, solution is 100% unique & guess-free!
    r_on = [0] * GRID_N
    r_off = [0] * GRID_N
    c_on = [0] * GRID_N
    c_off = [0] * GRID_N

    changed = True
    while changed:
        changed = False
        # Deduce rows
        for r in range(GRID_N):
            must_on = FULL_MASK
            must_off = FULL_MASK
            cnt = 0
            on_m = r_on[r]
            off_m = r_off[r]
            for m in MASKS_BY_CLUE[r_clues[r]]:
                if (m & on_m) == on_m and (m & off_m) == 0:
                    must_on &= m
                    must_off &= (FULL_MASK ^ m)
                    cnt += 1
            if cnt == 0:
                return False
            new_on = must_on & (FULL_MASK ^ on_m)
            new_off = must_off & (FULL_MASK ^ off_m)
            if new_on or new_off:
                changed = True
                r_on[r] |= new_on
                r_off[r] |= new_off
                for c in range(GRID_N):
                    bit = 1 << c
                    if new_on & bit:
                        c_on[c] |= (1 << r)
                    if new_off & bit:
                        c_off[c] |= (1 << r)

        # Deduce columns
        for c in range(GRID_N):
            must_on = FULL_MASK
            must_off = FULL_MASK
            cnt = 0
            on_m = c_on[c]
            off_m = c_off[c]
            for m in MASKS_BY_CLUE[c_clues[c]]:
                if (m & on_m) == on_m and (m & off_m) == 0:
                    must_on &= m
                    must_off &= (FULL_MASK ^ m)
                    cnt += 1
            if cnt == 0:
                return False
            new_on = must_on & (FULL_MASK ^ on_m)
            new_off = must_off & (FULL_MASK ^ off_m)
            if new_on or new_off:
                changed = True
                c_on[c] |= new_on
                c_off[c] |= new_off
                for r in range(GRID_N):
                    bit = 1 << r
                    if new_on & bit:
                        r_on[r] |= (1 << c)
                    if new_off & bit:
                        r_off[r] |= (1 << c)

    for r in range(GRID_N):
        if (r_on[r] | r_off[r]) != FULL_MASK:
            return False
    return True


FALLBACK_PUZZLES = [
    # Heart
    [[0, 1, 0, 1, 0],
     [1, 1, 1, 1, 1],
     [1, 1, 1, 1, 1],
     [0, 1, 1, 1, 0],
     [0, 0, 1, 0, 0]],
    # House
    [[0, 0, 1, 0, 0],
     [0, 1, 1, 1, 0],
     [1, 1, 1, 1, 1],
     [1, 0, 1, 0, 1],
     [1, 1, 1, 1, 1]],
    # Arrow
    [[0, 0, 1, 0, 0],
     [0, 1, 1, 1, 0],
     [1, 1, 1, 1, 1],
     [0, 0, 1, 0, 0],
     [0, 0, 1, 0, 0]],
    # Key
    [[0, 1, 1, 0, 0],
     [1, 0, 0, 1, 0],
     [0, 1, 1, 1, 1],
     [0, 0, 0, 1, 0],
     [0, 0, 0, 1, 1]],
]


def generate_puzzle():
    for _attempt in range(120):
        # Pick target fill probability around 0.50..0.66 for crisp, fun clues
        p = 0.50 + rnd(0.16)
        sol = []
        total = 0
        for r in range(GRID_N):
            row = []
            for c in range(GRID_N):
                v = 1 if rnd(1.0) < p else 0
                row.append(v)
                total += v
            sol.append(row)

        if total < 11 or total > 18:
            continue

        # Ensure every row & col has at least 1 filled cell, and avoid too many full lines
        bad = False
        full_lines = 0
        for r in range(GRID_N):
            s = sum(sol[r])
            if s == 0:
                bad = True
                break
            if s == GRID_N:
                full_lines += 1
        if bad or full_lines > 2:
            continue

        for c in range(GRID_N):
            s = sol[0][c] + sol[1][c] + sol[2][c] + sol[3][c] + sol[4][c]
            if s == 0:
                bad = True
                break
            if s == GRID_N:
                full_lines += 1
        if bad or full_lines > 2:
            continue

        r_clues, c_clues = grid_clues(sol)
        if is_line_solvable(r_clues, c_clues):
            return sol, r_clues, c_clues

    sol = [list(row) for row in FALLBACK_PUZZLES[rint(len(FALLBACK_PUZZLES))]]
    r_clues, c_clues = grid_clues(sol)
    return sol, r_clues, c_clues


# ============================================================================
# GAME STATE & LIFECYCLE
# ============================================================================

def reset_board():
    g.sol, g.r_clues, g.c_clues = generate_puzzle()
    g.board = [[ST_EMPTY] * GRID_N for _ in range(GRID_N)]
    g.anim = [[0.0] * GRID_N for _ in range(GRID_N)]
    g.row_ok = [False] * GRID_N
    g.col_ok = [False] * GRID_N
    g.total_target = 0
    for r in range(GRID_N):
        for c in range(GRID_N):
            if g.sol[r][c]:
                g.total_target += 1


def _init():
    stop_sounds()
    g.state = "title"
    g.tool = ST_FILL
    g.time_left = TIME_LIMIT
    g.elapsed = 0.0
    g.score = 0
    g.base_pts = 0
    g.speed_pts = 0
    g.won = False
    g.over_t = 0.0
    g.last_warn = 6
    g.drag_btn = -1
    g.drag_val = ST_EMPTY
    g.hover_r = -1
    g.hover_c = -1
    g.kb_r = 2
    g.kb_c = 2
    g.use_kb = False
    g.last_mx = mouse_x()
    g.last_my = mouse_y()
    g.popups = []
    g.flash_t = 0.0
    g.demo_t = 0.0
    g.demo_step = 0
    reset_board()


def start_game():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "play"
    g.tool = ST_FILL
    g.time_left = TIME_LIMIT
    g.elapsed = 0.0
    g.score = 0
    g.base_pts = 0
    g.speed_pts = 0
    g.won = False
    g.over_t = 0.0
    g.last_warn = 6
    g.drag_btn = -1
    g.drag_val = ST_EMPTY
    g.kb_r = 2
    g.kb_c = 2
    g.use_kb = False
    g.popups = []
    g.flash_t = 0.0
    reset_board()
    sfx("start", 0.78)


def add_popup(msg, x, y, col, life=0.9):
    g.popups.append([msg, float(x), float(y), col, 0.0, life])


def check_lines_and_win():
    newly_done = False
    for r in range(GRID_N):
        bits = 0
        for c in range(GRID_N):
            if g.board[r][c] == ST_FILL:
                bits |= (1 << c)
        ok = (line_clue(bits) == g.r_clues[r])
        if ok and not g.row_ok[r]:
            newly_done = True
        g.row_ok[r] = ok

    for c in range(GRID_N):
        bits = 0
        for r in range(GRID_N):
            if g.board[r][c] == ST_FILL:
                bits |= (1 << r)
        ok = (line_clue(bits) == g.c_clues[c])
        if ok and not g.col_ok[c]:
            newly_done = True
        g.col_ok[c] = ok

    # Win when every row and col matches its clue (unique solution guarantees exact match!)
    all_ok = True
    for r in range(GRID_N):
        if not g.row_ok[r]:
            all_ok = False
            break
    if all_ok:
        for c in range(GRID_N):
            if not g.col_ok[c]:
                all_ok = False
                break

    if all_ok:
        finish_run(True)
    elif newly_done:
        sfx("lineok", 0.55)


def finish_run(won):
    g.state = "over"
    g.won = won
    g.over_t = t()
    g.drag_btn = -1

    if won:
        g.base_pts = 1000
        g.speed_pts = int(round(g.time_left * 50.0))
        g.score = g.base_pts + g.speed_pts
        g.flash_t = 0.6
        if g.score > g.best_score:
            g.best_score = g.score
        if g.elapsed < g.best_time:
            g.best_time = g.elapsed
        sfx("win", 0.85)
        detail = "SOLVED " + fmt_time(g.elapsed) + "s"
    else:
        correct = 0
        wrong = 0
        for r in range(GRID_N):
            for c in range(GRID_N):
                filled = (g.board[r][c] == ST_FILL)
                if filled and g.sol[r][c]:
                    correct += 1
                elif filled and not g.sol[r][c]:
                    wrong += 1
        g.base_pts = max(0, correct * 25 - wrong * 15)
        g.speed_pts = 0
        g.score = g.base_pts
        sfx("lose", 0.80)
        detail = "TIME UP " + str(correct) + "/" + str(g.total_target)

    if challenge_mode():
        challenge_submit(g.score, detail)


def set_cell(r, c, val):
    if r < 0 or r >= GRID_N or c < 0 or c >= GRID_N:
        return
    if g.board[r][c] == val:
        return
    g.board[r][c] = val
    g.anim[r][c] = 1.0
    if val == ST_FILL:
        sfx("fill", 0.65)
    elif val == ST_X:
        sfx("mark", 0.55)
    else:
        sfx("erase", 0.50)
    check_lines_and_win()


def clear_board():
    changed = False
    for r in range(GRID_N):
        for c in range(GRID_N):
            if g.board[r][c] != ST_EMPTY:
                g.board[r][c] = ST_EMPTY
                changed = True
    if changed:
        sfx("erase", 0.65)
        check_lines_and_win()
        add_popup("CLEARED", GX + 65, GY + 58, 0xffd258, 0.7)


def in_rect(mx, my, x, y, w, h):
    return mx >= x and mx < x + w and my >= y and my < y + h


def _update():
    d = min(dt(), 0.05)
    if g.flash_t > 0.0:
        g.flash_t = max(0.0, g.flash_t - d)

    # Decay cell pop animations
    for r in range(GRID_N):
        for c in range(GRID_N):
            if g.anim[r][c] > 0.0:
                g.anim[r][c] = max(0.0, g.anim[r][c] - d * 6.5)

    # Update popups
    alive = []
    for p in g.popups:
        p[4] += d
        p[2] -= d * 24.0
        if p[4] < p[5]:
            alive.append(p)
    g.popups = alive

    if g.state == "title":
        # Gentle animated preview filling cells on title backdrop
        g.demo_t += d
        if g.demo_t >= 0.22:
            g.demo_t = 0.0
            if g.demo_step < GRID_N * GRID_N:
                rr = g.demo_step // GRID_N
                cc = g.demo_step % GRID_N
                g.board[rr][cc] = ST_FILL if g.sol[rr][cc] else ST_X
                g.anim[rr][cc] = 1.0
                g.demo_step += 1
            else:
                g.demo_step = 0
                reset_board()
        if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
            start_game()
        return

    if g.state == "over":
        if not challenge_mode() and t() - g.over_t > 0.55:
            if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
                start_game()
        return

    # Playing timer
    g.elapsed += d
    g.time_left -= d
    if 0.0 < g.time_left <= 5.0:
        sec_i = int(math.ceil(g.time_left))
        if sec_i < g.last_warn:
            g.last_warn = sec_i
            sfx("warn", 0.45)

    if g.time_left <= 0.0:
        g.time_left = 0.0
        finish_run(False)
        return

    # Toggle mode hotkeys
    if keyp("x") or keyp("tab") or keyp("shift"):
        g.tool = ST_X if g.tool == ST_FILL else ST_FILL
        sfx("mark", 0.45)

    if keyp("c"):
        clear_board()

    mx = mouse_x()
    my = mouse_y()
    if abs(mx - g.last_mx) > 1.2 or abs(my - g.last_my) > 1.2:
        g.use_kb = False
    g.last_mx = mx
    g.last_my = my

    # Keyboard navigation
    if btnp(0):
        g.use_kb = True
        g.kb_c = (g.kb_c - 1) % GRID_N
    elif btnp(1):
        g.use_kb = True
        g.kb_c = (g.kb_c + 1) % GRID_N
    elif btnp(2):
        g.use_kb = True
        g.kb_r = (g.kb_r - 1) % GRID_N
    elif btnp(3):
        g.use_kb = True
        g.kb_r = (g.kb_r + 1) % GRID_N

    if g.use_kb:
        if btnp(4) or keyp("enter"):
            cur = g.board[g.kb_r][g.kb_c]
            nxt = ST_EMPTY if cur == g.tool else g.tool
            set_cell(g.kb_r, g.kb_c, nxt)
        elif btnp(5):
            cur = g.board[g.kb_r][g.kb_c]
            nxt = ST_EMPTY if cur == ST_X else ST_X
            set_cell(g.kb_r, g.kb_c, nxt)

    # Mouse hover on grid
    g.hover_r = -1
    g.hover_c = -1
    if GX <= mx < GX + GRID_N * CELL and GY <= my < GY + GRID_N * CELL:
        g.hover_c = int((mx - GX) // CELL)
        g.hover_r = int((my - GY) // CELL)

    # Sidebar buttons
    if mouse_btnp(0):
        if in_rect(mx, my, 242, 86, 66, 34):
            g.tool = ST_FILL
            sfx("fill", 0.45)
            return
        if in_rect(mx, my, 242, 126, 66, 34):
            g.tool = ST_X
            sfx("mark", 0.45)
            return
        if in_rect(mx, my, 242, 168, 66, 22):
            clear_board()
            return

    # Mouse drag painting on grid
    if mouse_btnp(0) and g.hover_r >= 0:
        cur = g.board[g.hover_r][g.hover_c]
        target = ST_EMPTY if cur == g.tool else g.tool
        g.drag_btn = 0
        g.drag_val = target
        set_cell(g.hover_r, g.hover_c, target)
    elif mouse_btnp(1) and g.hover_r >= 0:
        cur = g.board[g.hover_r][g.hover_c]
        target = ST_EMPTY if cur == ST_X else ST_X
        g.drag_btn = 1
        g.drag_val = target
        set_cell(g.hover_r, g.hover_c, target)

    if g.drag_btn >= 0:
        if mouse_btn(g.drag_btn):
            if g.hover_r >= 0:
                set_cell(g.hover_r, g.hover_c, g.drag_val)
        else:
            g.drag_btn = -1


# ============================================================================
# 2D RENDERING
# ============================================================================

def draw_x_mark(cx, cy, half, col, thick=2):
    for i in range(-half, half + 1):
        rect(cx + i - thick // 2, cy + i - thick // 2, thick, thick, col)
        rect(cx + i - thick // 2, cy - i - thick // 2, thick, thick, col)


def draw_box_border(x, y, w, h, col):
    rect(x, y, w, 1, col)
    rect(x, y + h - 1, w, 1, col)
    rect(x, y, 1, h, col)
    rect(x + w - 1, y, 1, h, col)


def draw_cursor_icon(mx, my):
    x = int(mx)
    y = int(my)
    # Crisp pointer
    rect(x, y, 2, 9, 0x0d121c)
    rect(x + 2, y + 2, 2, 6, 0x0d121c)
    rect(x + 4, y + 4, 2, 4, 0x0d121c)
    rect(x + 1, y + 1, 1, 7, 0xffffff)
    rect(x + 2, y + 2, 1, 5, 0xffffff)
    rect(x + 3, y + 4, 2, 2, 0xffffff)
    # Tiny tool dot
    dot_col = 0x38bdf8 if g.tool == ST_FILL else 0xf43f5e
    rect(x + 6, y + 6, 3, 3, 0x0d121c)
    rect(x + 7, y + 7, 1, 1, dot_col)


def draw_grid_and_clues():
    now = t()
    gw = GRID_N * CELL
    gh = GRID_N * CELL

    # Paper board card behind clues + grid
    rect(16, 28, 218, 190, 0x1a2333)
    rect(18, 30, 214, 186, 0xf3ead8)
    draw_box_border(18, 30, 214, 186, 0xcabaa0)

    # Clue strip backgrounds (alternating soft tint per row/col for instant readability)
    active_r = g.kb_r if g.use_kb else g.hover_r
    active_c = g.kb_c if g.use_kb else g.hover_c

    for r in range(GRID_N):
        ry = GY + r * CELL
        if r == active_r and g.state == "play":
            bg = 0xffeeb8
        else:
            bg = 0xe9dec8 if (r % 2 == 0) else 0xf3ead8
        rect(22, ry, GX - 24, CELL, bg)

    for c in range(GRID_N):
        cx = GX + c * CELL
        if c == active_c and g.state == "play":
            bg = 0xffeeb8
        else:
            bg = 0xe9dec8 if (c % 2 == 0) else 0xf3ead8
        rect(cx, 32, CELL, GY - 34, bg)

    # Top-left decorative corner emblem inside clue header
    rect(22, 32, GX - 26, GY - 36, 0x26344a)
    draw_box_border(22, 32, GX - 26, GY - 36, 0x3d5170)
    text("5x5", 48, 42, 0xffd258)
    text("CROSS", 40, 56, 0x9fb8d8, small=False)

    # Row clues (right-aligned toward grid)
    for r in range(GRID_N):
        clue = g.r_clues[r]
        ry = GY + r * CELL + 7
        done = g.row_ok[r] and g.state != "title"
        col = 0x2b8a57 if done else 0x1d2a40
        n = len(clue)
        for i in range(n):
            num_s = str(clue[i])
            rx = GX - 10 - (n - 1 - i) * 14 - len(num_s) * 3
            text(num_s, rx, ry, col)
        if done:
            rect(25, GY + r * CELL + 10, 4, 6, 0x2b8a57)

    # Column clues (bottom-aligned toward grid)
    for c in range(GRID_N):
        clue = g.c_clues[c]
        cx = GX + c * CELL + 10
        done = g.col_ok[c] and g.state != "title"
        col = 0x2b8a57 if done else 0x1d2a40
        n = len(clue)
        for i in range(n):
            num_s = str(clue[i])
            cy = GY - 15 - (n - 1 - i) * 14
            text(num_s, cx, cy, col)
        if done:
            rect(GX + c * CELL + 10, 34, 6, 3, 0x2b8a57)

    # Grid frame
    rect(GX - 2, GY - 2, gw + 4, gh + 4, 0x1d2a40)

    # Draw cells
    for r in range(GRID_N):
        for c in range(GRID_N):
            x = GX + c * CELL
            y = GY + r * CELL
            st = g.board[r][c]
            pop = g.anim[r][c]

            # Base cell paper color
            is_hi = ((r == active_r or c == active_c) and g.state == "play")
            base_c = 0xfff8e6 if is_hi else 0xfcf7eb
            rect(x + 1, y + 1, CELL - 2, CELL - 2, base_c)

            if g.state == "over" and not g.won:
                # Reveal missed solution cells gently on loss
                if g.sol[r][c] and st != ST_FILL:
                    rect(x + 4, y + 4, CELL - 8, CELL - 8, 0x56c288)
                elif not g.sol[r][c] and st == ST_FILL:
                    rect(x + 3, y + 3, CELL - 6, CELL - 6, 0xe04f5f)
                    continue

            if st == ST_FILL:
                pad = 3 - int(pop * 2.0)
                if pad < 1:
                    pad = 1
                fill_col = 0x243b5e
                hi_col = 0x3b5d8c
                if g.state == "over" and g.won:
                    # Gold celebration shimmer wave!
                    wave = math.sin(now * 8.0 - (r + c) * 0.7)
                    fill_col = 0x269e68 if wave < 0.3 else 0x45cc88
                    hi_col = 0x7ef0b0
                rect(x + pad, y + pad, CELL - pad * 2, CELL - pad * 2, fill_col)
                rect(x + pad + 1, y + pad + 1, CELL - pad * 2 - 2, 3, hi_col)
            elif st == ST_X:
                draw_x_mark(x + CELL // 2, y + CELL // 2, 6, 0xd45b68, 2)

            # Subtle inner grid border
            draw_box_border(x, y, CELL, CELL, 0x9aa4b5)

    # Active cell selection outline
    if g.state == "play" and 0 <= active_r < GRID_N and 0 <= active_c < GRID_N:
        ax = GX + active_c * CELL
        ay = GY + active_r * CELL
        sel_col = 0x0ea5e9 if g.tool == ST_FILL else 0xf43f5e
        draw_box_border(ax, ay, CELL, CELL, sel_col)
        draw_box_border(ax + 1, ay + 1, CELL - 2, CELL - 2, sel_col)


def draw_sidebar():
    # Live Mini Preview Card
    rect(240, 30, 70, 50, 0x162030)
    draw_box_border(240, 30, 70, 50, 0x3b5070)
    text("PREVIEW", 252, 33, 0x8ea4c4, small=True)
    px0 = 260
    py0 = 43
    rect(px0 - 1, py0 - 1, 32, 32, 0x0c111a)
    for r in range(GRID_N):
        for c in range(GRID_N):
            col = 0x5eead4 if g.board[r][c] == ST_FILL else 0x1f2d42
            if g.state == "over" and g.won and g.board[r][c] == ST_FILL:
                col = 0xffd258
            rect(px0 + c * 6, py0 + r * 6, 5, 5, col)

    # FILL tool button
    fill_active = (g.tool == ST_FILL)
    rect(242, 86, 66, 34, 0x1f4f78 if fill_active else 0x1b2638)
    draw_box_border(242, 86, 66, 34, 0x4cc9ff if fill_active else 0x3a4c68)
    rect(250, 95, 14, 14, 0x38bdf8 if fill_active else 0x627796)
    rect(252, 97, 10, 3, 0x9be4ff if fill_active else 0x8aa0bf)
    text("FILL", 270, 96, 0xffffff if fill_active else 0x9fb0c8)

    # MARK X tool button
    x_active = (g.tool == ST_X)
    rect(242, 126, 66, 34, 0x6e2335 if x_active else 0x1b2638)
    draw_box_border(242, 126, 66, 34, 0xff6b82 if x_active else 0x3a4c68)
    draw_x_mark(257, 143, 5, 0xff6b82 if x_active else 0x8a9cb6, 2)
    text("MARK", 269, 136, 0xffffff if x_active else 0x9fb0c8)

    # CLEAR button
    rect(242, 168, 66, 22, 0x263245)
    draw_box_border(242, 168, 66, 22, 0x4c5f7d)
    text("CLEAR", 257, 173, 0xd4e2f4)

    # Lines done counter
    done_lines = 0
    for ok in g.row_ok:
        if ok:
            done_lines += 1
    for ok in g.col_ok:
        if ok:
            done_lines += 1
    rect(242, 196, 66, 20, 0x151e2e)
    draw_box_border(242, 196, 66, 20, 0x2e405c)
    text("LINES " + str(done_lines) + "/10", 248, 203, 0x62f29c if done_lines == 10 else 0x9fb8d4, small=True)


def draw_hud():
    now = t()
    # Top HUD bar
    rect(0, 0, 320, 23, 0x111927)
    rect(0, 23, 320, 1, 0x324663)

    shadow_text("ORDINARY CROSS", 8, 5, 0x56c8ff)

    # Center timer
    t_str = fmt_time(g.time_left) + "s"
    t_col = 0xffffff
    if g.time_left <= 5.0:
        t_col = 0xff4c5c if (int(now * 6.0) % 2 == 0) else 0xffd258
    elif g.time_left <= 10.0:
        t_col = 0xffd258
    shadow_text(t_str, 166, 5, t_col)

    # Mode pill top-right
    m_str = "MODE:FILL" if g.tool == ST_FILL else "MODE: X  "
    m_col = 0x4cc9ff if g.tool == ST_FILL else 0xff6b82
    shadow_text(m_str, 248, 5, m_col)

    # Timer bar
    frac = clamp(g.time_left / TIME_LIMIT, 0.0, 1.0)
    bar_col = 0xff4c5c if g.time_left <= 5.0 else (0xffd258 if g.time_left <= 10.0 else 0x4cc9ff)
    rect(0, 21, int(320 * frac), 2, bar_col)

    # Bottom micro-guide
    rect(0, 223, 320, 17, 0x111927)
    text("L-CLICK:FILL  R-CLICK:MARK X  X:TOGGLE MODE  C:CLEAR", 42, 229, 0x8ea4c4, small=True)


def _draw():
    now = t()
    cls(0x212d40)

    # Subtle blueprint desk stripes
    for sy in range(28, 224, 16):
        rect(0, sy, 320, 1, 0x26344a)

    draw_hud()
    draw_grid_and_clues()
    draw_sidebar()

    # Floating popups
    for p in g.popups:
        msg, px, py, col, age, life = p
        shadow_text(msg, int(px - len(msg) * 3.5), int(py), col)

    if g.state == "play" and not g.use_kb:
        draw_cursor_icon(mouse_x(), mouse_y())

    # Title Overlay
    if g.state == "title":
        rect(0, 0, 320, 240, 0x980b101b)
        rect(28, 42, 264, 148, 0xe8121b2c)
        rect(28, 42, 264, 3, 0x4cc9ff)
        rect(28, 188, 264, 2, 0x2c4260)

        center_text("MINI PICTURE-CROSS", 52, 0x4cc9ff)
        center_text("ORDINARY CROSS", 72, 0xffd258)
        center_text("SOLVE THE 5x5 NONOGRAM", 96, 0xe2ecf8)
        center_text("IN 30 SECONDS OR LESS!", 110, 0x9fb8d4)
        center_text("LEFT-CLICK: FILL   RIGHT-CLICK: X", 132, 0x7dd3fc, small=True)
        pulse = (int(now * 3.0) % 2) == 0
        center_text("CLICK OR PRESS SPACE TO START", 150, 0x62f29c if pulse else 0x36b86e)
        if g.best_score > 0:
            center_text("BEST: " + str(g.best_score) + "  (" + fmt_time(g.best_time) + "s)", 170, 0xffd258)
        return

    # Game Over / Win Overlay
    if g.state == "over":
        rect(0, 0, 320, 240, 0x82090e18)
        rect(36, 44, 248, 148, 0xec121b2c)
        top_c = 0x45cc88 if g.won else 0xff5a68
        rect(36, 44, 248, 3, top_c)
        rect(36, 190, 248, 2, 0x2c4260)

        if g.won:
            center_text("PUZZLE SOLVED!", 56, 0x62f29c)
            center_text("TIME: " + fmt_time(g.elapsed) + "s", 80, 0xffffff)
            center_text("BASE: +" + str(g.base_pts) + "   SPEED: +" + str(g.speed_pts), 100, 0x7dd3fc)
            center_text("TOTAL SCORE: " + str(g.score), 122, 0xffd258)
        else:
            center_text("TIME'S UP!", 56, 0xff6b7a)
            center_text("SOLUTION REVEALED IN GREEN", 82, 0x9fb8d4)
            center_text("SCORE: " + str(g.score), 108, 0xffd258)

        if not challenge_mode():
            pulse = (int(now * 3.0) % 2) == 0
            center_text("CLICK OR SPACE FOR NEW PUZZLE", 160, 0x62f29c if pulse else 0x36b86e)
