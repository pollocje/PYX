# FOREIGN FLUSH
import math

class Obj:
    pass

g = Obj()
g.best = 0

GRID_ROWS = 3
GRID_COLS = 4
ROW_NAMES = ["RED", "BLUE", "GOLD"]
ROW_COLS = [0xd94545, 0x3578db, 0xd49d20]
ROW_DARK = [0x822020, 0x1a4282, 0x7d580a]
SYM_NAMES = ["PLUS", "RING", "BARS", "UP"]
POO_COLS = [0x5c3318, 0x6b3e1e, 0x7c4a26, 0x4d2810]

BANG_LINES = [
    "HEY HURRY UP!!",
    "ARE YOU ALIVE IN THERE?!",
    "I REALLY GOTTA GO!!",
    "OPEN THIS DOOR NOW!!",
]

TOILET_X = -0.35
TOILET_Z = -1.25

# Spacious right-side 12-button (3x4) control console (leaves left 3D toilet clear!)
PANEL_X = 160
PANEL_Y = 42
BTN_W = 36
BTN_H = 30
BTN_GAP = 3
BTN_VGAP = 4

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)

def lerp(a, b, f):
    return a + (b - a) * f

def rand_int(lo, hi):
    v = lo + int(rnd(hi - lo + 1))
    return clamp(v, lo, hi)

def shuffle(lst):
    i = len(lst) - 1
    while i > 0:
        j = rand_int(0, i)
        lst[i], lst[j] = lst[j], lst[i]
        i -= 1

def ctext(s, y, col, size=9, small=False):
    sz = 7.5 if small else size
    crisp_text(s, 160, y, col, size=sz, center=True)

def stext(s, x, y, col, size=8.5, small=False):
    sz = 7.5 if small else size
    crisp_text(s, x, y, col, size=sz, center=False)

# Rule factories (avoid loop closure capture issues)
def mk_row_pair(r1, r2):
    return lambda b: b.r == r1 or b.r == r2

def mk_row_not_pair(r1, r2):
    return lambda b: b.r != r1 and b.r != r2

def mk_row_not(r):
    return lambda b: b.r != r

def mk_row_eq(r):
    return lambda b: b.r == r

def mk_sym_pair(s1, s2):
    return lambda b: b.sym == s1 or b.sym == s2

def mk_sym_not(s):
    return lambda b: b.sym != s

def mk_sym_eq(s):
    return lambda b: b.sym == s

def mk_col_eq(c):
    return lambda b: b.c == c

def eval_clues(buttons, clues):
    res = []
    for b in buttons:
        ok = True
        for _, fn in clues:
            if not fn(b):
                ok = False
                break
        if ok:
            res.append(b)
    return res

def generate_puzzle():
    buttons = []
    for r in range(GRID_ROWS):
        syms = [s for s in SYM_NAMES]
        shuffle(syms)
        for c in range(GRID_COLS):
            b = Obj()
            b.idx = r * GRID_COLS + c
            b.r = r
            b.c = c
            b.num = b.idx + 1
            b.sym = syms[c]
            b.kind = "WRONG"
            b.hazard = "SPLASH"
            b.is_bidet_mark = False
            b.pressed = False
            buttons.append(b)

    total = GRID_ROWS * GRID_COLS
    target_idx = rand_int(0, total - 1)
    target = buttons[target_idx]
    target.kind = "FLUSH"

    others = [i for i in range(total) if i != target_idx]
    shuffle(others)

    bidet_btn = buttons[others[0]]
    bidet_btn.is_bidet_mark = True
    bidet_btn.hazard = "BIDET"

    eject_btn = buttons[others[1]]
    eject_btn.kind = "EJECT"
    eject_btn.hazard = "EJECT"

    hazards = ["SPLASH", "BIDET", "JINGLE", "MIST", "HEAT", "DRYER"]
    for k in range(2, len(others)):
        buttons[others[k]].hazard = hazards[(k - 2) % len(hazards)]

    # Build clear, punchy deduction clues for the 12-button console
    pool_soft = []
    pool_med = []
    pool_hard = []

    for r in range(GRID_ROWS):
        if target.r != r:
            pool_soft.append(("Not in the " + ROW_NAMES[r] + " row", mk_row_not(r)))
    pool_hard.append(("In the " + ROW_NAMES[target.r] + " row", mk_row_eq(target.r)))

    if target.num % 2 == 0:
        pool_soft.append(("Even button number", lambda b: b.num % 2 == 0))
    else:
        pool_soft.append(("Odd button number", lambda b: b.num % 2 == 1))

    if target.num > 6:
        pool_soft.append(("Number greater than 6", lambda b: b.num > 6))
    else:
        pool_soft.append(("Number is 6 or less", lambda b: b.num <= 6))

    if target.c == 0 or target.c == GRID_COLS - 1:
        pool_med.append(("Outer edge (Col 1 or 4)", lambda b: b.c == 0 or b.c == GRID_COLS - 1))
    else:
        pool_med.append(("Middle columns (Col 2 or 3)", lambda b: b.c == 1 or b.c == 2))

    for s in SYM_NAMES:
        if s != target.sym:
            pool_soft.append(("Symbol is " + target.sym + " or " + s, mk_sym_pair(target.sym, s)))
            pool_soft.append(("Symbol is NOT " + s, mk_sym_not(s)))
    pool_med.append(("Symbol is " + target.sym, mk_sym_eq(target.sym)))

    br, bc = bidet_btn.r, bidet_btn.c
    if target.r == br:
        pool_med.append(("Same row as [B] Bidet", lambda b: b.r == br))
    else:
        pool_soft.append(("Different row from [B] Bidet", lambda b: b.r != br))

    if target.c < bc:
        pool_soft.append(("Left of [B] Bidet", lambda b: b.c < bc))
    elif target.c > bc:
        pool_soft.append(("Right of [B] Bidet", lambda b: b.c > bc))
    else:
        pool_med.append(("Same column as [B] Bidet", lambda b: b.c == bc))

    dist = abs(target.r - br) + abs(target.c - bc)
    if dist == 1:
        pool_med.append(("Next to [B] Bidet", lambda b: abs(b.r - br) + abs(b.c - bc) == 1))
    else:
        pool_soft.append(("Not next to [B] Bidet", lambda b: abs(b.r - br) + abs(b.c - bc) != 1))

    pool_hard.append(("In Column " + str(target.c + 1), mk_col_eq(target.c)))

    shuffle(pool_soft)
    shuffle(pool_med)
    shuffle(pool_hard)

    all_rules = pool_soft + pool_med + pool_hard
    chosen = []
    cands = buttons

    # Narrow down cleanly in 3 crisp clues
    for rule in all_rules:
        if len(cands) <= 1 or len(chosen) >= 2:
            break
        nxt = [b for b in cands if rule[1](b)]
        if len(nxt) < len(cands) and len(nxt) >= 1:
            if len(chosen) < 2 and len(nxt) == 1 and len(cands) > 3:
                continue
            chosen.append(rule)
            cands = nxt

    if len(cands) > 1:
        for rule in pool_med + pool_hard + pool_soft:
            if len(cands) <= 1 or len(chosen) >= 3:
                break
            nxt = [b for b in cands if rule[1](b)]
            if len(nxt) < len(cands) and len(nxt) >= 1:
                chosen.append(rule)
                cands = nxt

    if len(cands) > 1:
        solved_rule = None
        for rule in pool_hard + pool_med + pool_soft:
            nxt = [b for b in cands if rule[1](b)]
            if len(nxt) == 1:
                solved_rule = rule
                break
        if solved_rule is not None and len(chosen) < 4:
            chosen.append(solved_rule)
        else:
            while len(chosen) > 2:
                chosen.pop()
            chosen.append(("In Column " + str(target.c + 1), mk_col_eq(target.c)))
            if len(eval_clues(buttons, chosen)) > 1:
                chosen.append(("In the " + ROW_NAMES[target.r] + " row", mk_row_eq(target.r)))

    # Prune redundant clues while keeping uniqueness (aim for 3 clues)
    i = len(chosen) - 1
    while i >= 0 and len(chosen) > 3:
        sub = chosen[:i] + chosen[i + 1:]
        if len(eval_clues(buttons, sub)) == 1:
            chosen = sub
        i -= 1

    g.buttons = buttons
    g.target = target
    g.bidet_btn = bidet_btn
    g.eject_btn = eject_btn
    g.clues = [c[0] for c in chosen]

def start_run():
    if challenge_mode():
        seed_rnd(challenge_seed())
    generate_puzzle()
    g.state = "intro"
    g.intro_t = 0.0
    g.time_left = 18.0
    g.submitted = False
    g.won = False
    g.score = 0
    g.detail = ""
    g.wrong_presses = 0
    g.cur_r = 0
    g.cur_c = 0
    g.last_mx = mouse_x()
    g.last_my = mouse_y()
    g.show_manual = True

    # Hazards & visual FX state
    g.fx_type = ""
    g.fx_t = 0.0
    g.splash_drops = []
    g.particles = []
    g.poo_chunks = []
    g.splats = []
    g.lens_splats = []
    g.popup_text = ""
    g.popup_col = 0xffffff
    g.popup_t = 0.0

    # Door banger & explosion state
    g.next_bang = 2.4
    g.bang_idx = 0
    g.bang_shake = 0.0
    g.bang_msg = ""
    g.bang_msg_t = 0.0
    g.door_ang = 0.0
    g.door_broken = False
    g.door_pos = [-1.55, 1.32, -3.84]
    g.door_vel = [0.0, 0.0, 0.0]
    g.door_rot = [0.0, 0.0, 0.0]
    g.door_rvel = [0.0, 0.0, 0.0]
    g.guy_pos = [-1.55, 0.0, -3.65]
    g.debris = []
    g.anger_steam = []

    # Poo & flush physics
    g.poo_pos = [TOILET_X, 0.84, TOILET_Z]
    g.poo_vel = [0.0, 0.0, 0.0]
    g.poo_spin = 0.0
    g.poo_scale = 1.0
    g.flush_t = 0.0
    g.fail_t = 0.0
    g.fail_reason = ""
    g.eject_burst_t = 0.0
    sfx("click", 0.5)

def end_run(score, detail, won):
    g.state = "over"
    g.won = won
    g.score = int(score)
    g.detail = detail
    if g.score > g.best:
        g.best = g.score
    if not g.submitted:
        g.submitted = True
        challenge_submit(g.score, detail)

def trigger_bang(heavy=False):
    sfx("bang", 1.0 if heavy else 0.85)
    g.bang_shake = 0.50 if heavy else 0.32
    g.bang_msg = BANG_LINES[g.bang_idx % len(BANG_LINES)]
    g.bang_idx += 1
    g.bang_msg_t = 1.8

def spawn_poo_chunk(speed_scale=1.0):
    if len(g.poo_chunks) >= 65:
        return
    vx = (rnd(9.0) - 4.5) * speed_scale
    vy = (6.0 + rnd(6.5)) * speed_scale
    vz = (rnd(8.2) - 4.6) * speed_scale
    rad = 0.11 + rnd(0.16)
    col = POO_COLS[rand_int(0, len(POO_COLS) - 1)]
    g.poo_chunks.append([
        TOILET_X + (rnd(0.32) - 0.16),
        0.86,
        TOILET_Z + (rnd(0.32) - 0.16),
        vx, vy, vz, rad, col, 0.0
    ])

def add_lens_splat():
    if len(g.lens_splats) >= 26:
        return
    g.lens_splats.append([
        rand_int(8, 308),
        rand_int(14, 224),
        rand_int(8, 22),
        POO_COLS[rand_int(0, len(POO_COLS) - 1)],
        1.5 + rnd(4.5),
    ])

def trigger_door_explosion():
    g.door_broken = True
    g.door_pos = [-1.55, 1.32, -3.84]
    g.door_vel = [2.6, 1.8, 5.2]
    g.door_rot = [0.0, 0.0, 0.0]
    g.door_rvel = [4.2, -5.5, 3.1]
    g.guy_pos = [-1.55, 0.0, -3.65]
    g.debris = []
    for i in range(18):
        g.debris.append([
            -1.55 + (rnd(1.0) - 0.5),
            0.6 + rnd(1.8),
            -3.75,
            (rnd(5.0) - 2.0),
            1.5 + rnd(4.0),
            2.5 + rnd(4.5),
            0.08 + rnd(0.09),
            0x8c5c38 if i % 2 == 0 else 0x453224,
        ])

def trigger_hazard(b):
    b.pressed = True
    g.wrong_presses += 1

    if b.kind == "EJECT":
        sfx("eject", 1.0)
        sfx("bang", 1.0)
        g.state = "failing"
        g.fail_t = 0.0
        g.fail_reason = "eject"
        g.bang_shake = 1.2
        g.poo_pos = [TOILET_X, 0.88, TOILET_Z]
        g.poo_vel = [2.2, 8.8, -1.8]
        trigger_door_explosion()
        # Massive volcanic geyser eruption: 48 initial chunky poo spheres!
        for i in range(48):
            spawn_poo_chunk(1.05 if i < 28 else 0.82)
        for i in range(7):
            add_lens_splat()
        g.popup_text = "MEGA POO VOLCANO!!"
        g.popup_col = 0xff4433
        g.popup_t = 2.6
        g.bang_msg = "WHAT THE HELL DID YOU DO?!"
        g.bang_msg_t = 3.5
        return

    # Non-eject wrong button: hazard distraction + 1.5s panic penalty
    g.time_left = max(0.2, g.time_left - 1.5)
    g.fx_type = b.hazard
    g.fx_t = 1.8
    g.popup_col = 0xffcc44
    g.popup_t = 1.5

    if b.hazard == "SPLASH":
        sfx("hazard", 0.85)
        g.popup_text = "WATER SPLASH! (-1.5s)"
        g.splash_drops = []
        for i in range(20):
            g.splash_drops.append([rand_int(10, 305), rand_int(20, 180), rand_int(6, 16), 26.0 + rnd(36)])
    elif b.hazard == "BIDET":
        sfx("hazard", 0.9)
        g.popup_text = "BIDET FOUNTAIN! (-1.5s)"
        for i in range(16):
            g.particles.append([TOILET_X + (rnd(0.26) - 0.13), 0.84, TOILET_Z + (rnd(0.26) - 0.13),
                                (rnd(1.4) - 0.7), 4.0 + rnd(2.2), (rnd(1.4) - 0.7), 0x44ccff, 1.4])
    elif b.hazard == "JINGLE":
        sfx("flush", 0.6)
        g.popup_text = "TOILET JINGLE! (-1.5s)"
    elif b.hazard == "MIST":
        sfx("hazard", 0.7)
        g.popup_text = "PERFUME CLOUD! (-1.5s)"
        for i in range(12):
            g.particles.append([TOILET_X + (rnd(0.5) - 0.25), 0.92, TOILET_Z + (rnd(0.5) - 0.25),
                                (rnd(0.8) - 0.4), 1.3 + rnd(0.8), (rnd(0.8) - 0.4), 0xe8fff4, 1.5])
    elif b.hazard == "HEAT":
        sfx("hazard", 0.8)
        g.popup_text = "SEAT SCORCHER! (-1.5s)"
    else:
        sfx("bang", 0.75)
        g.popup_text = "TURBO DRYER! (-1.5s)"
        g.bang_shake = 0.28

def press_button(idx):
    b = g.buttons[idx]
    if b.pressed:
        return
    sfx("click", 0.7)
    if b.kind == "FLUSH":
        sfx("flush", 1.0)
        g.state = "flushing"
        g.flush_t = 0.0
        g.popup_text = "CLEAN FLUSH!!"
        g.popup_col = 0x55ff88
        g.popup_t = 1.8
        for i in range(16):
            ang = i * 0.40
            g.particles.append([TOILET_X + math.cos(ang) * 0.30, 0.83, TOILET_Z + math.sin(ang) * 0.30,
                                0.0, 0.0, 0.0, 0xe8fbff, 1.7])
    else:
        trigger_hazard(b)

def update_particles(d):
    alive = []
    for p in g.particles:
        p[7] -= d
        if p[7] > 0:
            p[0] += p[3] * d
            p[1] += p[4] * d
            p[2] += p[5] * d
            if p[6] == 0x44ccff:
                p[4] -= 7.8 * d
            alive.append(p)
    g.particles = alive

def update_failing_fx(d):
    # Heavy continuous shake during rage/eruption
    g.bang_shake = max(0.55 if g.fail_reason == "eject" else 0.42, g.bang_shake - d * 0.35)

    # Door flying off its hinges
    if g.door_broken:
        g.door_vel[1] -= 9.5 * d
        g.door_pos[0] += g.door_vel[0] * d
        g.door_pos[1] += g.door_vel[1] * d
        g.door_pos[2] += g.door_vel[2] * d
        g.door_rot[0] += g.door_rvel[0] * d
        g.door_rot[1] += g.door_rvel[1] * d
        g.door_rot[2] += g.door_rvel[2] * d
        if g.door_pos[1] < 0.45:
            g.door_pos[1] = 0.45
            g.door_vel[1] = -g.door_vel[1] * 0.45
            g.door_vel[0] *= 0.72
            g.door_vel[2] *= 0.72
            g.door_rvel[0] *= 0.65
            g.door_rvel[1] *= 0.65
            g.door_rvel[2] *= 0.65
        if g.door_pos[0] > 2.2:
            g.door_pos[0] = 2.2
            g.door_vel[0] = -g.door_vel[0] * 0.55

    # Splinter debris
    for db in g.debris:
        db[4] -= 9.5 * d
        db[0] += db[3] * d
        db[1] += db[4] * d
        db[2] += db[5] * d
        if db[1] < 0.08:
            db[1] = 0.08
            db[4] = -db[4] * 0.45

    # Angry guy charges stomping into the bathroom
    charge_f = clamp(g.fail_t / 0.42, 0.0, 1.0)
    g.guy_pos[0] = lerp(-1.55, -0.95, charge_f)
    g.guy_pos[2] = lerp(-3.65, -2.15, charge_f)
    g.guy_pos[1] = abs(math.sin(t() * 22.0)) * 0.07

    # Anger steam clouds shooting off his head & ears
    if rnd(1.0) < 0.65 and len(g.anger_steam) < 28:
        side = -1.0 if rnd(1.0) < 0.5 else 1.0
        g.anger_steam.append([
            g.guy_pos[0] + side * 0.28,
            g.guy_pos[1] + 1.82 + rnd(0.15),
            g.guy_pos[2] + 0.05,
            side * (1.2 + rnd(1.4)),
            1.4 + rnd(1.6),
            (rnd(0.6) - 0.3),
            0.09 + rnd(0.08),
            0xffdddd if rnd(1.0) < 0.4 else 0xffffff,
            0.55
        ])
    alive_steam = []
    for st in g.anger_steam:
        st[8] -= d
        if st[8] > 0:
            st[0] += st[3] * d
            st[1] += st[4] * d
            st[2] += st[5] * d
            st[6] += 0.14 * d
            alive_steam.append(st)
    g.anger_steam = alive_steam

    # Massive continuous volcanic poo eruption
    if g.fail_reason == "eject":
        g.eject_burst_t += d
        if g.fail_t < 2.15 and g.eject_burst_t >= 0.045:
            g.eject_burst_t = 0.0
            spawn_poo_chunk(0.95)
            spawn_poo_chunk(0.85)
            if rnd(1.0) < 0.45:
                add_lens_splat()

        g.poo_spin += d * 18.0
        g.poo_vel[1] -= 9.5 * d
        g.poo_pos[0] += g.poo_vel[0] * d
        g.poo_pos[1] += g.poo_vel[1] * d
        g.poo_pos[2] += g.poo_vel[2] * d
        if g.poo_pos[0] < -2.6 or g.poo_pos[0] > 2.6:
            g.poo_pos[0] = clamp(g.poo_pos[0], -2.6, 2.6)
            g.poo_vel[0] = -g.poo_vel[0] * 0.88
        if g.poo_pos[1] < 0.2 or g.poo_pos[1] > 3.35:
            g.poo_pos[1] = clamp(g.poo_pos[1], 0.2, 3.35)
            g.poo_vel[1] = -g.poo_vel[1] * 0.85
        if g.poo_pos[2] < -3.8 or g.poo_pos[2] > 1.0:
            g.poo_pos[2] = clamp(g.poo_pos[2], -3.8, 1.0)
            g.poo_vel[2] = -g.poo_vel[2] * 0.88

        for ch in g.poo_chunks:
            ch[4] -= 10.5 * d
            ch[0] += ch[3] * d
            ch[1] += ch[4] * d
            ch[2] += ch[5] * d
            ch[8] += d * 10.0
            hit = False
            if ch[0] < -2.75 or ch[0] > 2.75:
                ch[0] = clamp(ch[0], -2.75, 2.75)
                ch[3] = -ch[3] * 0.78
                hit = True
            if ch[1] < 0.14 or ch[1] > 3.40:
                ch[1] = clamp(ch[1], 0.14, 3.40)
                ch[4] = -ch[4] * 0.72
                hit = True
            if ch[2] < -3.85 or ch[2] > 1.05:
                ch[2] = clamp(ch[2], -3.85, 1.05)
                if ch[2] >= 1.0:
                    add_lens_splat()
                ch[5] = -ch[5] * 0.78
                hit = True
            if hit and len(g.splats) < 72:
                g.splats.append([ch[0], ch[1], ch[2], ch[6] * 1.15, ch[7]])

        for ls in g.lens_splats:
            ls[1] += ls[4] * d

def _init():
    psx(0, 0)
    g.state = "title"
    g.submitted = False
    g.won = False
    g.best = 0
    g.score = 0
    g.detail = ""
    g.poo_pos = [TOILET_X, 0.84, TOILET_Z]
    g.poo_vel = [0.0, 0.0, 0.0]
    g.poo_spin = 0.0
    g.poo_scale = 1.0
    g.door_ang = 0.0
    g.door_broken = False
    g.door_pos = [-1.55, 1.32, -3.84]
    g.door_vel = [0.0, 0.0, 0.0]
    g.door_rot = [0.0, 0.0, 0.0]
    g.door_rvel = [0.0, 0.0, 0.0]
    g.guy_pos = [-1.55, 0.0, -3.65]
    g.bang_shake = 0.0
    g.particles = []
    g.poo_chunks = []
    g.splats = []
    g.lens_splats = []
    g.debris = []
    g.anger_steam = []
    g.fx_type = ""
    g.fx_t = 0.0
    g.flush_t = 0.0
    g.intro_t = 0.0
    g.fail_t = 0.0
    g.fail_reason = ""
    g.eject_burst_t = 0.0
    g.bang_msg = ""
    g.bang_msg_t = 0.0
    g.popup_text = ""
    g.popup_col = 0xffffff
    g.popup_t = 0.0
    g.splash_drops = []

def _update():
    d = min(dt(), 0.05)

    if g.state == "title":
        g.poo_spin += d * 1.8
        g.poo_pos[1] = 0.84 + math.sin(t() * 3.0) * 0.015
        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            start_run()
        return

    if g.state == "over":
        g.poo_spin += d * 2.0
        if not g.won:
            update_failing_fx(d * 0.35)
        if btnp(4) or keyp("r") or keyp("space") or keyp("enter"):
            start_run()
        return

    if g.state == "intro":
        g.intro_t += d
        g.poo_spin += d * 2.4
        if g.intro_t >= 1.25 or btnp(4) or mouse_btnp(0) or keyp("space"):
            g.state = "play"
        return

    if g.state == "flushing":
        g.flush_t += d
        g.poo_spin += d * (6.0 + g.flush_t * 14.0)
        prog = clamp(g.flush_t / 1.55, 0.0, 1.0)
        rad = lerp(0.14, 0.0, prog)
        g.poo_pos[0] = TOILET_X + math.cos(g.poo_spin) * rad
        g.poo_pos[2] = TOILET_Z + math.sin(g.poo_spin) * rad
        g.poo_pos[1] = lerp(0.84, 0.56, prog)
        g.poo_scale = lerp(1.0, 0.12, prog)
        if g.flush_t >= 1.65:
            time_pts = int(g.time_left * 150)
            clean_pts = 500 if g.wrong_presses == 0 else 0
            end_run(time_pts + clean_pts, "flushed " + str(int(g.time_left * 10) / 10.0) + "s left", True)
        return

    if g.state == "failing":
        g.fail_t += d
        update_failing_fx(d)
        if g.fail_t >= 2.65:
            reason = "poo eject!" if g.fail_reason == "eject" else "time out"
            end_run(0, reason, False)
        return

    # --- PLAY STATE ---
    g.time_left -= d
    g.poo_spin += d * 1.8
    g.poo_pos[1] = 0.84 + math.sin(t() * 3.0) * 0.015
    g.bang_shake = max(0.0, g.bang_shake - d)
    if g.bang_msg_t > 0:
        g.bang_msg_t -= d
    if g.popup_t > 0:
        g.popup_t -= d
    if g.fx_t > 0:
        g.fx_t -= d
        if g.fx_type == "SPLASH":
            for dr in g.splash_drops:
                dr[1] += dr[3] * d
        if g.fx_type == "DRYER":
            g.bang_shake = max(g.bang_shake, 0.14)

    update_particles(d)

    # Door banging schedule (fast 15s pressure!)
    g.next_bang -= d
    if g.next_bang <= 0:
        trigger_bang(g.time_left < 6.5)
        g.next_bang = 3.1

    # Check timeout
    if g.time_left <= 0:
        g.time_left = 0.0
        sfx("eject", 1.0)
        sfx("bang", 1.0)
        g.state = "failing"
        g.fail_t = 0.0
        g.fail_reason = "timeout"
        g.bang_shake = 1.0
        trigger_door_explosion()
        g.bang_msg = "GET OUT OF THERE NOW!!"
        g.bang_msg_t = 3.5
        return

    # Keyboard cursor navigation
    if btnp(0):
        g.cur_c = (g.cur_c - 1) % GRID_COLS
        sfx("click", 0.25)
    elif btnp(1):
        g.cur_c = (g.cur_c + 1) % GRID_COLS
        sfx("click", 0.25)
    if btnp(2):
        g.cur_r = (g.cur_r - 1) % GRID_ROWS
        sfx("click", 0.25)
    elif btnp(3):
        g.cur_r = (g.cur_r + 1) % GRID_ROWS
        sfx("click", 0.25)

    if btnp(5) or keyp("tab"):
        g.show_manual = not g.show_manual
        sfx("click", 0.35)

    if btnp(4) or keyp("enter"):
        press_button(g.cur_r * GRID_COLS + g.cur_c)
        return

    # Mouse hover & click
    mx = mouse_x()
    my = mouse_y()
    moved = abs(mx - g.last_mx) > 0.5 or abs(my - g.last_my) > 0.5
    g.last_mx = mx
    g.last_my = my

    hovered_idx = -1
    for r in range(GRID_ROWS):
        for c in range(GRID_COLS):
            bx = PANEL_X + c * (BTN_W + BTN_GAP)
            by = PANEL_Y + r * (BTN_H + BTN_VGAP)
            if mx >= bx and mx <= bx + BTN_W and my >= by and my <= by + BTN_H:
                hovered_idx = r * GRID_COLS + c
                if moved:
                    g.cur_r = r
                    g.cur_c = c

    if mouse_btnp(0):
        if mx >= 4 and mx <= 116 and my >= 146 and my <= 162:
            g.show_manual = not g.show_manual
            sfx("click", 0.35)
        elif hovered_idx >= 0:
            g.cur_r = hovered_idx // GRID_COLS
            g.cur_c = hovered_idx % GRID_COLS
            press_button(hovered_idx)

def draw_poo(px, py, pz, spin, sc):
    sphere(px, py, pz, 0.17 * sc, 0x6b3e1e)
    sphere(px + 0.04 * math.cos(spin) * sc, py + 0.11 * sc, pz + 0.04 * math.sin(spin) * sc, 0.125 * sc, 0x7c4a26)
    sphere(px - 0.03 * math.cos(spin) * sc, py + 0.20 * sc, pz - 0.03 * math.sin(spin) * sc, 0.08 * sc, 0x5c3318)
    cube(px, py + 0.27 * sc, pz, 0.05 * sc, 0.07 * sc, 0.05 * sc, 0x6b3e1e, ry=spin)

def draw_angry_guy(gx, gy, gz):
    pulse_red = 0xff241a if int(t() * 14) % 2 == 0 else 0xff4028
    rage_shake = math.sin(t() * 48.0) * 0.04
    gx += rage_shake

    # Legs & stomping torso
    cube(gx - 0.16, gy + 0.36, gz, 0.22, 0.72, 0.24, 0x243044)
    cube(gx + 0.16, gy + 0.36, gz, 0.22, 0.72, 0.24, 0x243044)
    cube(gx, gy + 1.04, gz, 0.72, 0.74, 0.38, 0xb81c1c, rx=0.10)

    # Wildly shaking raised arms & clenched fists
    arm_wobble = math.sin(t() * 38.0) * 0.35
    cube(gx - 0.48, gy + 1.24 + abs(arm_wobble) * 0.25, gz + 0.18, 0.18, 0.58, 0.18, 0xc82424, rz=0.45 + arm_wobble, rx=-0.55)
    cube(gx + 0.48, gy + 1.24 + abs(arm_wobble) * 0.25, gz + 0.18, 0.18, 0.58, 0.18, 0xc82424, rz=-0.45 - arm_wobble, rx=-0.55)
    sphere(gx - 0.56, gy + 1.56 + arm_wobble * 0.3, gz + 0.40, 0.14, pulse_red)
    sphere(gx + 0.56, gy + 1.56 - arm_wobble * 0.3, gz + 0.40, 0.14, pulse_red)

    # Giant boiling-red furious head
    hx = gx
    hy = gy + 1.72
    hz = gz + 0.08
    sphere(hx, hy, hz, 0.33, pulse_red)

    # Bulging angry forehead veins
    vein_col = 0x7a0000
    cube(hx - 0.14, hy + 0.18, hz + 0.28, 0.04, 0.12, 0.04, vein_col, rz=0.35)
    cube(hx + 0.15, hy + 0.19, hz + 0.28, 0.04, 0.12, 0.04, vein_col, rz=-0.35)

    # Thick eyebrows slammed down in a furious V
    cube(hx - 0.11, hy + 0.11, hz + 0.30, 0.17, 0.055, 0.06, 0x160404, rz=-0.42)
    cube(hx + 0.11, hy + 0.11, hz + 0.30, 0.17, 0.055, 0.06, 0x160404, rz=0.42)

    # Wide furious bulging eyes + pinpoint pupils
    sphere(hx - 0.11, hy + 0.03, hz + 0.29, 0.065, 0xffffff)
    sphere(hx + 0.11, hy + 0.03, hz + 0.29, 0.065, 0xffffff)
    sphere(hx - 0.10, hy + 0.03, hz + 0.34, 0.024, 0x0a0a0a)
    sphere(hx + 0.10, hy + 0.03, hz + 0.34, 0.024, 0x0a0a0a)

    # Huge screaming mouth + clenched/snarling teeth
    mouth_open = 0.16 + abs(math.sin(t() * 30.0)) * 0.08
    cube(hx, hy - 0.13, hz + 0.28, 0.26, mouth_open, 0.10, 0x180000)
    cube(hx, hy - 0.13 + mouth_open * 0.38, hz + 0.32, 0.22, 0.035, 0.04, 0xffffff)
    cube(hx, hy - 0.13 - mouth_open * 0.38, hz + 0.32, 0.22, 0.035, 0.04, 0xffffff)

    # Floating red anger-burst cross above his head
    ax = hx + 0.34
    ay = hy + 0.42 + math.sin(t() * 20.0) * 0.06
    cube(ax, ay, hz, 0.18, 0.05, 0.05, 0xffdd22, rz=t() * 6.0)
    cube(ax, ay, hz, 0.05, 0.18, 0.05, 0xffdd22, rz=t() * 6.0)

def draw_scene_3d():
    fog(0x162430, 12, 28)
    light(0.35, -0.85, 0.45, 0.48)

    sx = 0.0
    sy = 0.0
    if g.bang_shake > 0:
        sx = math.sin(t() * 72.0) * 0.11 * g.bang_shake
        sy = math.cos(t() * 64.0) * 0.09 * g.bang_shake

    if g.state == "title":
        sway = math.sin(t() * 0.55) * 0.22
        cam(0.75 + sway, 1.78, 1.05, 0.65, 0.50, -1.45, 58)
    elif g.state == "intro":
        if g.intro_t < 0.60:
            f = clamp(g.intro_t / 0.60, 0.0, 1.0)
            cam(TOILET_X, lerp(2.10, 1.48, f), lerp(-0.25, -0.58, f), TOILET_X, 0.80, TOILET_Z, 56)
        else:
            f = clamp((g.intro_t - 0.60) / 0.65, 0.0, 1.0)
            cam(lerp(TOILET_X, 0.85, f), lerp(1.48, 1.82, f), lerp(-0.58, 1.15, f),
                lerp(TOILET_X, 0.72, f), lerp(0.80, 0.42, f), lerp(TOILET_Z, -1.55, f), 58)
    elif g.state == "flushing":
        cam(TOILET_X, 1.65, 0.22, TOILET_X, 0.76, TOILET_Z, 56)
    elif g.state == "failing" or (g.state == "over" and not g.won):
        cam(0.85 + sx, 1.54 + sy, 1.25, -0.42, 1.10, -2.05, 62)
    else:
        cam(0.85 + sx, 1.82 + sy, 1.15, 0.72, 0.42, -1.55, 58)

    # Clean tiled bathroom floor, ceiling & walls
    plane(0, 0, -1.5, w=12, d=12, color=0xd6e4ec, tex=True, uv=8)
    cube(0, 3.6, -1.5, 8.0, 0.2, 8.0, 0xc8d8e0)
    cube(0, 1.8, -4.0, 7.0, 3.6, 0.2, 0xa8c0c8)
    cube(0, 0.55, -3.88, 7.0, 1.1, 0.08, 0x6e94a0)
    cube(-2.9, 1.8, -1.5, 0.2, 3.6, 7.0, 0x98b2ba)
    cube(2.9, 1.8, -1.5, 0.2, 3.6, 7.0, 0x98b2ba)
    # Subtle bathroom tile trim lines
    cube(0, 1.12, -3.87, 7.0, 0.06, 0.09, 0x4b6e7a)
    cube(-2.79, 1.12, -1.5, 0.05, 0.06, 7.0, 0x4b6e7a)

    # Door frame & dark hallway on back-left
    cube(-1.55, 1.35, -3.90, 1.40, 2.70, 0.12, 0x453224)
    cube(-1.55, 1.32, -3.96, 1.24, 2.52, 0.06, 0x0d1018)

    if g.door_broken:
        # Door blasted off its hinges flying/tumbling across the floor!
        cube(g.door_pos[0], g.door_pos[1], g.door_pos[2], 1.22, 2.48, 0.08, 0x8c5c38,
             rx=g.door_rot[0], ry=g.door_rot[1], rz=g.door_rot[2])
    else:
        bang_jiggle = math.sin(t() * 78.0) * 0.06 if g.bang_shake > 0.05 else 0.0
        dang = g.door_ang + bang_jiggle
        dcx = -2.16 + 0.61 * math.cos(dang)
        dcz = -3.84 + 0.61 * math.sin(dang)
        cube(dcx, 1.32, dcz, 1.22, 2.48, 0.08, 0x8c5c38, ry=-dang)
        # Doorknob & stall latch bar
        kx = -2.16 + 1.04 * math.cos(dang)
        kz = -3.80 + 1.04 * math.sin(dang)
        sphere(kx, 1.15, kz, 0.06, 0xe8c448)
        cube(dcx, 1.65, dcz + 0.05, 0.34, 0.10, 0.04, 0xd84040, ry=-dang)

    # Splinter debris from exploded door
    for db in g.debris:
        cube(db[0], db[1], db[2], db[6], db[6] * 0.6, db[6] * 1.4, db[7], rx=db[0] * 3.0, ry=db[2] * 3.0)

    # Furious barging neighbor
    if g.state == "failing" or (g.state == "over" and not g.won):
        draw_angry_guy(g.guy_pos[0], g.guy_pos[1], g.guy_pos[2])

    # Anger steam clouds
    for st in g.anger_steam:
        sphere(st[0], st[1], st[2], st[6], st[7])

    # Smart Foreign Toilet (proper open bowl with visible blue water!)
    seat_col = 0xffffff
    if g.fx_t > 0 and g.fx_type == "HEAT":
        seat_col = 0xff3b20 if int(t() * 10) % 2 == 0 else 0xff8833
    water_col = 0x3ec8ff if g.state == "flushing" else 0x2298dd

    cyl(TOILET_X, 0.0, TOILET_Z, 0.34, 0.44, 0xe2ecf5)
    cyl(TOILET_X, 0.44, TOILET_Z, 0.56, 0.30, 0xf2f7fc)
    cyl(TOILET_X, 0.74, TOILET_Z, 0.58, 0.05, seat_col)
    cyl(TOILET_X, 0.785, TOILET_Z, 0.48, 0.02, 0x9ab2c6)
    cyl(TOILET_X, 0.795, TOILET_Z, 0.43, 0.02, water_col)

    # Tank, lid & raised seat cover
    cube(TOILET_X, 1.04, TOILET_Z - 0.58, 0.86, 0.78, 0.34, 0xeef5fc)
    cube(TOILET_X, 1.45, TOILET_Z - 0.58, 0.92, 0.06, 0.38, 0xffffff)
    cube(TOILET_X + 0.38, 1.32, TOILET_Z - 0.40, 0.14, 0.04, 0.06, 0xc8d4e0)
    cube(TOILET_X, 1.15, TOILET_Z - 0.38, 0.72, 0.66, 0.05, 0xf8fbff, rx=-0.16)

    # 3D Side Console Arm with glowing LEDs
    cube(TOILET_X + 0.76, 0.76, TOILET_Z - 0.05, 0.46, 0.06, 0.58, 0x263242, rz=-0.18)
    for r in range(GRID_ROWS):
        led_col = ROW_COLS[r]
        if g.fx_t > 0 and g.fx_type == "JINGLE":
            led_col = ROW_COLS[(r + int(t() * 12)) % GRID_ROWS]
        cube(TOILET_X + 0.62 + r * 0.11, 0.82 - r * 0.02, TOILET_Z - 0.18, 0.065, 0.03, 0.24, led_col, rz=-0.18)

    # Main Swirl Poo (always clearly visible in the blue bowl water unless flushed)
    if g.poo_scale > 0.15:
        draw_poo(g.poo_pos[0], g.poo_pos[1], g.poo_pos[2], g.poo_spin, g.poo_scale)

    # Volcanic poo chunks blasting across the room
    for ch in g.poo_chunks:
        sphere(ch[0], ch[1], ch[2], ch[6], ch[7])

    # Plastered brown splats on bathroom walls/floor/ceiling
    for sp in g.splats:
        sphere(sp[0], sp[1], sp[2], sp[3], sp[4])

    # 3D particles (bidet fountain / mist / flush bubbles)
    for p in g.particles:
        if g.state == "flushing":
            ang = g.poo_spin + p[0] * 4.0
            rad = clamp(0.32 - g.flush_t * 0.18, 0.04, 0.32)
            sphere(TOILET_X + math.cos(ang) * rad, lerp(0.84, 0.58, clamp(g.flush_t / 1.5, 0, 1)),
                   TOILET_Z + math.sin(ang) * rad, 0.06, p[6])
        else:
            sphere(p[0], p[1], p[2], 0.07, p[6])

def draw_symbol_icon(sym, cx, cy, col, bg=0x0f1622):
    # High-contrast, unmistakable 11x11 geometric icons with dark backing plate
    if sym == "PLUS":
        rect(cx - 5, cy - 2, 11, 5, bg)
        rect(cx - 2, cy - 5, 5, 11, bg)
        rect(cx - 4, cy - 1, 9, 3, col)
        rect(cx - 1, cy - 4, 3, 9, col)
    elif sym == "RING":
        rect(cx - 5, cy - 5, 11, 11, bg)
        rect(cx - 4, cy - 4, 9, 9, col)
        rect(cx - 2, cy - 2, 5, 5, bg)
    elif sym == "BARS":
        rect(cx - 5, cy - 5, 11, 11, bg)
        rect(cx - 4, cy - 4, 9, 2, col)
        rect(cx - 4, cy - 1, 9, 2, col)
        rect(cx - 4, cy + 2, 9, 2, col)
    else:  # UP (big crisp upward triangle)
        rect(cx - 5, cy - 5, 11, 11, bg)
        rect(cx - 1, cy - 4, 3, 2, col)
        rect(cx - 3, cy - 2, 7, 3, col)
        rect(cx - 4, cy + 1, 9, 3, col)

def draw_hud():
    # Top HUD Bar (y = 0..17)
    rect(0, 0, 320, 17, 0xe80b1018)
    rect(0, 17, 320, 1, 0x3a526e)

    tcol = 0xff4444 if g.time_left < 4.5 else (0xffd244 if g.time_left < 9.0 else 0x66f0a0)
    if g.time_left < 4.5 and int(t() * 10) % 2 == 0:
        tcol = 0xffffff
    tstr = str(int(g.time_left * 10) / 10.0) + "s"
    stext(tstr, 6, 3, tcol, size=10)

    if g.bang_msg_t > 0:
        bcol = 0xff5544 if int(t() * 10) % 2 == 0 else 0xffee66
        ctext("! " + g.bang_msg + " !", 4, bcol, size=8.5)
    else:
        ctext("DECODE THE FLUSH BUTTON", 4, 0xb8d4f0, size=8.5)

    stext("BEST: " + str(g.best), 262, 4, 0x98b8d8, size=8)

    # Splash / Mist full-screen hazard overlays
    if g.fx_t > 0 and g.fx_type == "SPLASH":
        rect(0, 18, 320, 222, 0x482288ee)
        for dr in g.splash_drops:
            rect(int(dr[0]), int(dr[1]), 4, int(dr[2]), 0xa090e8ff)
    elif g.fx_t > 0 and g.fx_type == "MIST":
        rect(0, 18, 320, 222, 0x44d8fff0)

    # Spacious Right-Side 12-Button Foreign Console (x = 154..316, y = 20..144)
    rect(154, 20, 162, 124, 0xee121926)
    rect(154, 20, 162, 1, 0x5d7ca0)

    # Live readout of the currently highlighted button (zero guesswork!)
    sel_b = g.buttons[g.cur_r * GRID_COLS + g.cur_c]
    sel_desc = "#" + str(sel_b.num) + "  " + ROW_NAMES[sel_b.r] + "  " + sel_b.sym
    if sel_b.is_bidet_mark:
        sel_desc += "  [BIDET]"
    stext(sel_desc, 160, 22, 0xffe878, size=8)

    # Column labels C1..C4
    for c in range(GRID_COLS):
        cx = PANEL_X + c * (BTN_W + BTN_GAP) + BTN_W // 2
        crisp_text("C" + str(c + 1), cx, 32, 0x8aa8c8, size=7, center=True)

    for b in g.buttons:
        bx = PANEL_X + b.c * (BTN_W + BTN_GAP)
        by = PANEL_Y + b.r * (BTN_H + BTN_VGAP)
        is_sel = (b.r == g.cur_r and b.c == g.cur_c)

        face = 0x2a303a if b.pressed else ROW_COLS[b.r]
        edge = 0x161a20 if b.pressed else ROW_DARK[b.r]
        rect(bx, by + 2, BTN_W, BTN_H - 2, edge)
        rect(bx, by, BTN_W, BTN_H - 2, face)

        if is_sel:
            blink = 0xffffff if int(t() * 10) % 2 == 0 else 0xffee66
            rect(bx - 1, by - 1, BTN_W + 2, 1, blink)
            rect(bx - 1, by + BTN_H, BTN_W + 2, 1, blink)
            rect(bx - 1, by, 1, BTN_H, blink)
            rect(bx + BTN_W, by, 1, BTN_H, blink)

        num_col = 0x606875 if b.pressed else 0xffffff
        stext(str(b.num), bx + 3, by + 2, num_col, size=8)

        icon_col = 0x586270 if b.pressed else 0xffffff
        draw_symbol_icon(b.sym, bx + 24, by + 16, icon_col)

        if b.is_bidet_mark:
            rect(bx + 2, by + 16, 12, 11, 0x0c426e)
            crisp_text("B", bx + 8, by + 17, 0x80f4ff, size=8, center=True)

        if b.pressed:
            crisp_text("X", bx + BTN_W // 2, by + 9, 0xff4444, size=11, center=True)

    # Bottom Clue Manual (x = 4..316, y = 148..236) -> Crystal-clear non-PSX writing!
    if g.show_manual:
        rect(4, 148, 232, 88, 0xee0f1522)
        rect(4, 148, 232, 1, 0x5b7fa8)
        rect(4, 148, 232, 15, 0xf01c2a3e)
        stext("FLUSH MANUAL [TAB]", 10, 151, 0xffe478, size=8)
        stext("CLICK OR Z/SPACE", 150, 151, 0x90b8dc, size=7.5)

        for i in range(len(g.clues)):
            cy = 168 + i * 17
            stext(str(i + 1) + ". " + g.clues[i], 10, cy, 0xf2f8ff, size=9)

        # Symbol Legend Card (bottom-right, big crisp icons + non-PSX labels)
        rect(240, 148, 76, 88, 0xee121c2c)
        rect(240, 148, 76, 1, 0x5b7fa8)
        rect(240, 148, 76, 15, 0xf01c2a3e)
        stext("SYMBOLS", 248, 151, 0xffe478, size=8)
        for i in range(4):
            sy = 171 + i * 16
            draw_symbol_icon(SYM_NAMES[i], 253, sy + 4, 0xffffff)
            stext(SYM_NAMES[i], 266, sy, 0xe8f4ff, size=8.5)
    else:
        rect(4, 216, 114, 18, 0xe81c2a3e)
        stext("SHOW MANUAL [TAB]", 10, 220, 0xffe478, size=8)

    # Hazard popup alert in upper-left above toilet bowl
    if g.popup_t > 0:
        rect(4, 20, 146, 16, 0xee101420)
        stext(g.popup_text, 8, 23, g.popup_col, size=8)

def draw_lens_splats():
    for ls in g.lens_splats:
        x = int(ls[0])
        y = int(ls[1])
        r = int(ls[2])
        col = ls[3]
        rect(x - r, y - r // 2, r * 2, r, col)
        rect(x - r // 2, y - r, r, r * 2, col)
        rect(x - 2, y, 4, r + 14, col)

def _draw():
    cls(0x162430)
    draw_scene_3d()

    if g.state == "title":
        # Keep left/center 3D toilet clearly visible on the title screen!
        rect(164, 14, 150, 212, 0xe40a0e18)
        rect(164, 14, 150, 2, 0x48a8e8)
        crisp_text("FOREIGN", 239, 24, 0xffe466, size=14, center=True)
        crisp_text("FLUSH", 239, 40, 0xffe466, size=14, center=True)
        stext("18 SECONDS!", 174, 64, 0xff6655, size=9)
        stext("12 foreign buttons.", 174, 80, 0x88d8ff, size=8.5)
        stext("1 true flush.", 174, 93, 0x66ff99, size=8.5)
        stext("Decode the manual!", 174, 112, 0xe8f0ff, size=8.5)
        stext("Wrong = hazards!", 174, 126, 0xffaa44, size=8.5)
        stext("Avoid poo eject!", 174, 140, 0xff5544, size=8.5)
        stext("WASD / Mouse to pick", 174, 162, 0xa8c8e0, size=8)
        stext("Click / Space to press", 174, 175, 0xa8c8e0, size=8)
        pulse = 0x66ff99 if int(t() * 4) % 2 == 0 else 0xffffff
        crisp_text("CLICK OR SPACE TO GO!", 239, 200, pulse, size=9, center=True)
        return

    if g.state == "intro":
        rect(36, 198, 248, 24, 0xd00c121e)
        ctext("UH OH... WHICH BUTTON FLUSHES?!", 206, 0xffe466, small=True)
        return

    if g.state == "play":
        draw_hud()
        return

    if g.state == "flushing":
        rect(60, 14, 200, 22, 0xc80d2218)
        ctext("SWEET RELIEF!!", 19, 0x66ff99)
        return

    if g.state == "failing":
        # Brown poo splats plastered across camera lens!
        draw_lens_splats()
        # Intense pulsing red rage flash
        if int(t() * 14) % 2 == 0:
            rect(0, 0, 320, 240, 0x42ff1810)
        # Huge furious shouting banner
        b_col = 0xff2218 if int(t() * 12) % 2 == 0 else 0xffcc22
        rect(8, 10, 304, 30, 0xe8280404)
        rect(8, 10, 304, 2, b_col)
        rect(8, 38, 304, 2, b_col)
        ctext(g.bang_msg, 18, 0xffffff if int(t() * 12) % 2 == 0 else 0xffee55)
        if g.fail_reason == "eject":
            rect(34, 206, 252, 22, 0xe0280a04)
            ctext("MEGA POO ERUPTION!!", 213, 0xffaa44, small=True)
        return

    if g.state == "over":
        if not g.won:
            draw_lens_splats()
        rect(26, 28, 268, 184, 0xdc0b101a)
        rect(26, 28, 268, 2, 0x66ff99 if g.won else 0xff4444)
        if g.won:
            ctext("CLEAN FLUSH!", 44, 0x66ff99)
            ctext("YOU ESCAPED WITH DIGNITY!", 68, 0xd8f8ff, small=True)
            ctext("SCORE: " + str(g.score) + "  (BEST: " + str(g.best) + ")", 94, 0xffe466)
            ctext(g.detail.upper(), 116, 0x98d8ff, small=True)
        else:
            ctext("DISASTER!!", 44, 0xff4444)
            msg = "VOLCANIC POO EJECT!!" if g.fail_reason == "eject" else "HE BLEW THE DOOR OFF!!"
            ctext(msg, 70, 0xffcc66, small=True)
            ctext("SCORE: 0  (BEST: " + str(g.best) + ")", 96, 0xc8d8e8)
            ctext("TRUE FLUSH WAS #" + str(g.target.num) + " (" + ROW_NAMES[g.target.r] + " " + g.target.sym + ")", 122, 0x88f0a8, small=True)
        ctext("PRESS SPACE OR R TO RETRY", 174, 0xffffff)
