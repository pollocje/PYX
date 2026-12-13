# GLORP FLUSH
# Aim a 10-degree rim jet to blast stubborn purple glorp off the toilet bowl!
#   Mouse / A,D / Arrows : Aim 10-degree rim spray arc (Shift = fine aim)
#   Hold Click / Space   : Spray water jet (conserve your tank!)
import math
from pyx_ui import ui_verb_flash
from pyx_score import fmt_detail

SCR_W = 320
SCR_H = 240

BX = 160.0
BY = 140.0
RIM_OUT = 76.0
RIM_IN = 62.0
WATER_R = 23.0
DRAIN_R = 9.0

ARC_DEG = 10.0
ARC_HALF = math.radians(ARC_DEG * 0.5)

MAX_WATER = 60.0
SPRAY_RATE = 3.6
WAVE_REFILL = 9.0


class Obj:
    pass


g = Obj()
g.best_score = 0
g.best_cleaned = 0


def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def wrap_ang(a):
    while a > math.pi:
        a -= 6.2831853
    while a < -math.pi:
        a += 6.2831853
    return a


def ang_diff(a, b):
    return abs(wrap_ang(a - b))


def fmt_dec(val, digits=2):
    p = 10 ** digits
    n = int(round(max(0.0, val) * p))
    whole = n // p
    frac = str(n % p)
    while len(frac) < digits:
        frac = "0" + frac
    return str(whole) + "." + frac


def center_x(s, small=False):
    cw = 4.0 if small else 7.0
    return int(160 - len(s) * cw * 0.5)


def shadow_text(s, x, y, col, small=False):
    text(s, int(x) + 1, int(y) + 1, 0x0a0d16, small=small)
    text(s, int(x), int(y), col, small=small)


def center_text(s, y, col, small=False):
    shadow_text(s, center_x(s, small), y, col, small=small)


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


def draw_line(x0, y0, x1, y1, col, th=1, step=2):
    dx = x1 - x0
    dy = y1 - y0
    ln = math.sqrt(dx * dx + dy * dy)
    if ln < 0.5:
        rect(int(x0), int(y0), th, th, col)
        return
    n = max(1, int(ln / step))
    ox = th // 2
    for i in range(n + 1):
        u = i / n
        rect(int(x0 + dx * u) - ox, int(y0 + dy * u) - ox, th, th, col)


def draw_arc_band(cx, cy, r_in, r_out, a0, a1, col, a_steps=7, r_steps=4):
    for ai in range(a_steps + 1):
        a = a0 + (a1 - a0) * (ai / a_steps)
        ca = math.cos(a)
        sa = math.sin(a)
        for ri in range(r_steps + 1):
            r = r_in + (r_out - r_in) * (ri / r_steps)
            rect(int(cx + ca * r) - 1, int(cy + sa * r) - 1, 3, 3, col)


# ============================================================================
# WAVE SPAWNING & PARTICLES
# ============================================================================

def add_popup(msg, x, y, col, life=0.9):
    g.popups.append([msg, clamp(x, 34.0, 286.0), clamp(y, 24.0, 214.0), col, 0.0, life])


def spawn_wave(wave_num):
    g.glorps = []
    count = min(10, 3 + wave_num)
    placed_angs = []
    for i in range(count):
        best_a = rnd(6.2831853) - math.pi
        for _ in range(18):
            cand = rnd(6.2831853) - math.pi
            ok = True
            for pa in placed_angs:
                if ang_diff(cand, pa) < 0.36:
                    ok = False
                    break
            if ok:
                best_a = cand
                break
        placed_angs.append(best_a)

        gl = Obj()
        gl.ang = best_a
        gl.rad = 33.0 + rnd(21.0)
        gl.crusty = (wave_num >= 2 and (i % 3 == 0))
        gl.base_r = (8.2 if gl.crusty else 6.6) + rnd(2.2)
        gl.max_hp = (2.15 if gl.crusty else 1.25) + (wave_num - 1) * 0.14
        gl.hp = gl.max_hp
        gl.hit_flash = 0.0
        # Organic bumpy sub-blobs around center
        gl.lobes = []
        for _k in range(4):
            la = rnd(6.2831853)
            ld = 0.32 + rnd(0.42)
            lr = 0.48 + rnd(0.32)
            gl.lobes.append((math.cos(la) * ld, math.sin(la) * ld, lr))
        g.glorps.append(gl)


def spawn_swirl_bit(x, y, col, sz=2):
    a = math.atan2(y - BY, x - BX)
    r = math.sqrt((x - BX) ** 2 + (y - BY) ** 2)
    # [ang, rad, radial_vel, ang_vel, col, sz]
    g.bits.append([a, r, -24.0 - rnd(22.0), 3.2 + rnd(2.5), col, sz])


def spawn_mist(x, y, vx, vy, col, life=0.25, sz=2):
    g.mist.append([x, y, vx, vy, col, 0.0, life, sz])


# ============================================================================
# LIFECYCLE
# ============================================================================

def reset_game():
    g.water = MAX_WATER
    g.water_used = 0.0
    g.cleaned = 0
    g.wave = 1
    g.aim_ang = -math.pi * 0.5
    g.spraying = False
    g.hitting = False
    g.wasting_t = 0.0
    g.flush_t = 0.0
    g.spray_sfx_cd = 0.0
    g.erode_sfx_cd = 0.0
    g.swirl_phase = 0.0
    g.bits = []
    g.mist = []
    g.popups = []
    g.last_mx = mouse_x()
    g.last_my = mouse_y()
    g.grace_t = 0.20
    g.score = 0
    g.eff = 0.0
    g.over_t = 0.0
    spawn_wave(1)


def _init():
    stop_sounds()
    g.state = "title"
    g.verb_t = 0.0
    reset_game()
    music("bgm", 0.34)
    if challenge_mode():
        start_game()
        g.state = "verb"
        g.verb_t = 0.0


def start_game():
    if challenge_mode():
        seed_rnd(challenge_seed())
    reset_game()
    g.state = "play"
    sfx("flush", 0.55)
    music("bgm", 0.40)


def finish_run():
    if g.state == "over":
        return
    g.state = "over"
    g.over_t = t()
    g.spraying = False
    g.hitting = False
    g.eff = g.cleaned / max(1.0, g.water_used)
    g.score = int(clamp(round(g.eff * 1000.0), 0, 6000))
    if g.score > g.best_score:
        g.best_score = g.score
    if g.cleaned > g.best_cleaned:
        g.best_cleaned = g.cleaned
    music(None)
    sfx("empty", 0.85)
    if challenge_mode():
        challenge_submit(g.score, fmt_detail(str(g.cleaned) + "G " + fmt_dec(g.eff, 2) + "/L"))


# ============================================================================
# UPDATE
# ============================================================================

def _update():
    d = min(dt(), 0.05)
    g.swirl_phase += d * (9.5 if g.flush_t > 0.0 else 1.8)

    # Update spiraling drain bits
    nbits = []
    for b in g.bits:
        b[1] += b[2] * d
        b[0] += b[3] * d
        b[2] -= 32.0 * d
        if b[1] > 4.0:
            nbits.append(b)
    g.bits = nbits

    # Update spray mist particles
    nmist = []
    for m in g.mist:
        m[0] += m[2] * d
        m[1] += m[3] * d
        m[5] += d
        if m[5] < m[6]:
            nmist.append(m)
    g.mist = nmist

    # Update popups
    npop = []
    for p in g.popups:
        p[4] += d
        p[2] -= d * 18.0
        if p[4] < p[5]:
            npop.append(p)
    g.popups = npop

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "play"
        return

    if g.state == "title":
        g.aim_ang = wrap_ang(g.aim_ang + d * 0.85)
        if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
            start_game()
        return

    if g.state == "over":
        if not challenge_mode() and t() - g.over_t > 0.55:
            if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
                start_game()
        return

    if g.grace_t > 0.0:
        g.grace_t -= d

    # Aiming: seamless Mouse + Keyboard
    mx = mouse_x()
    my = mouse_y()
    if abs(mx - g.last_mx) > 0.8 or abs(my - g.last_my) > 0.8:
        dx = mx - BX
        dy = my - BY
        if dx * dx + dy * dy > 16.0:
            g.aim_ang = math.atan2(dy, dx)
    g.last_mx = mx
    g.last_my = my

    turn = (1.0 if (btn(1) or key("d") or key("right")) else 0.0) - (1.0 if (btn(0) or key("a") or key("left")) else 0.0)
    if turn != 0.0:
        turn_spd = 1.05 if key("shift") else 2.55
        g.aim_ang = wrap_ang(g.aim_ang + turn * turn_spd * d)

    # Wave flush transition
    if g.flush_t > 0.0:
        g.flush_t -= d
        g.spraying = False
        g.hitting = False
        if rnd(1.0) < 0.7:
            ra = rnd(6.2831853) - math.pi
            rr = 22.0 + rnd(36.0)
            spawn_swirl_bit(BX + math.cos(ra) * rr, BY + math.sin(ra) * rr, 0xb8f0ff, 2)
        if g.flush_t <= 0.0:
            g.flush_t = 0.0
            g.wave += 1
            refill = min(WAVE_REFILL, MAX_WATER - g.water)
            g.water = min(MAX_WATER, g.water + WAVE_REFILL)
            spawn_wave(g.wave)
            add_popup("WAVE " + str(g.wave) + "! +" + fmt_dec(refill, 0) + "L", BX, BY - 30, 0x62f29c, 1.1)
        return

    # Decay glorp hit flashes
    for gl in g.glorps:
        gl.hit_flash = max(0.0, gl.hit_flash - d * 5.0)

    # Spray input
    want_spray = (g.grace_t <= 0.0) and (mouse_btn(0) or key("space") or btn(4))
    g.spraying = want_spray and (g.water > 0.0)
    g.hitting = False

    if g.spraying:
        used = min(g.water, SPRAY_RATE * d)
        g.water -= used
        g.water_used += used

        g.spray_sfx_cd -= d
        if g.spray_sfx_cd <= 0.0:
            g.spray_sfx_cd = 0.14
            sfx("spray", 0.34)

        # Spawn frothy water jet droplets shooting inward from the 10-deg rim arc
        for _ in range(3):
            ja = g.aim_ang + (rnd(2.0) - 1.0) * ARC_HALF
            ca = math.cos(ja)
            sa = math.sin(ja)
            sx = BX + ca * (RIM_IN - 1.0)
            sy = BY + sa * (RIM_IN - 1.0)
            spd = 140.0 + rnd(55.0)
            col = 0xe8fbff if rnd(1.0) < 0.45 else 0x5cd8ff
            spawn_mist(sx, sy, -ca * spd, -sa * spd, col, 0.24 + rnd(0.08), 2)

        # Check glorp erosion inside the 10-degree cone
        keep = []
        for gl in g.glorps:
            frac = clamp(gl.hp / gl.max_hp, 0.25, 1.0)
            cur_r = gl.base_r * (0.45 + 0.55 * frac)
            gl_ang_half = math.atan2(cur_r, gl.rad)
            da = ang_diff(gl.ang, g.aim_ang)
            if da <= (ARC_HALF + gl_ang_half * 0.72):
                g.hitting = True
                # Direct center hits erode much faster than grazing edges!
                focus = 1.0 - clamp(da / max(0.01, ARC_HALF + gl_ang_half * 0.72), 0.0, 0.72)
                dmg = (1.35 + focus * 1.15) * d
                gl.hp -= dmg
                gl.hit_flash = 1.0

                gx = BX + math.cos(gl.ang) * gl.rad
                gy = BY + math.sin(gl.ang) * gl.rad

                # Flake off purple glorp chunks spiraling into the center drain!
                if rnd(1.0) < 0.55:
                    spawn_swirl_bit(gx + (rnd(6.0) - 3.0), gy + (rnd(6.0) - 3.0),
                                    0xb24ce0 if rnd(1.0) < 0.6 else 0x6c1c94, 2)
                if rnd(1.0) < 0.5:
                    spawn_mist(gx, gy, (rnd(40.0) - 20.0), (rnd(40.0) - 20.0), 0xd8f8ff, 0.20, 2)

                g.erode_sfx_cd -= d
                if g.erode_sfx_cd <= 0.0:
                    g.erode_sfx_cd = 0.11
                    sfx("erode", 0.42)

                if gl.hp <= 0.0:
                    g.cleaned += 1
                    sfx("clean", 0.80)
                    for _k in range(6):
                        spawn_swirl_bit(gx + (rnd(8.0) - 4.0), gy + (rnd(8.0) - 4.0), 0xc86ef6, 2)
                    add_popup("CLEAN!", gx, gy - 8, 0x62f29c, 0.75)
                    continue
            keep.append(gl)
        g.glorps = keep

        if not g.hitting:
            g.wasting_t += d
        else:
            g.wasting_t = 0.0

        # Check wave clear BEFORE checking empty tank so a clutch last drop still triggers flush!
        if len(g.glorps) == 0:
            g.flush_t = 0.95
            sfx("flush", 0.85)
            add_popup("WAVE " + str(g.wave) + " FLUSHED!", BX, BY - 16, 0x46e0ff, 1.0)
            return

        if g.water <= 0.001:
            g.water = 0.0
            finish_run()
            return
    else:
        g.wasting_t = 0.0

    g.eff = g.cleaned / max(0.5, g.water_used) if g.water_used > 0.05 else 0.0


# ============================================================================
# RENDERING
# ============================================================================

def draw_bathroom_bg():
    # Crisp retro mint-slate checkered bathroom tiles
    cls(0xc2d8d6)
    tile = 20
    for ty in range(0, SCR_H, tile):
        for tx in range(0, SCR_W, tile):
            if ((tx // tile) + (ty // tile)) % 2 == 0:
                rect(tx, ty, tile, tile, 0xb2cac8)
            rect(tx, ty, tile, 1, 0x9ab4b2)
            rect(tx, ty, 1, tile, 0x9ab4b2)


def draw_toilet():
    # Porcelain tank at top (with cutaway water gauge + animated chrome flush handle!)
    rect(100, 24, 124, 34, 0x8ea4a6)  # tank shadow
    rect(98, 21, 124, 33, 0xd8e2ea)   # outer porcelain tank
    rect(101, 23, 118, 29, 0xf4f8fc)  # bright lid top
    rect(130, 52, 60, 14, 0xe4ecf2)   # connector neck to bowl

    # Chrome flush lever on left side of tank
    lever_y = 33 if g.flush_t <= 0.0 else 39
    rect(86, 30, 12, 5, 0x708090)
    rect(82, lever_y, 16, 4, 0xd4e2ec)
    rect(82, lever_y, 16, 1, 0xffffff)

    # Cutaway water level window inside tank!
    rect(112, 27, 96, 20, 0x263848)
    rect(114, 29, 92, 16, 0x182634)
    w_frac = clamp(g.water / MAX_WATER, 0.0, 1.0)
    fill_h = int(round(16.0 * w_frac))
    if fill_h > 0:
        wcol = 0x38b8f8 if w_frac > 0.25 else (0xff9a38 if w_frac > 0.12 else 0xff4658)
        rect(114, 29 + (16 - fill_h), 92, fill_h, wcol)
        rect(114, 29 + (16 - fill_h), 92, 2, 0xb8f0ff if w_frac > 0.25 else 0xffe498)
    tank_str = fmt_dec(g.water, 1) + "L"
    shadow_text(tank_str, 160 - len(tank_str) * 2, 34, 0xffffff, small=True)

    # Toilet bowl outer shadow & porcelain body
    fill_circle(BX + 3, BY + 4, RIM_OUT + 4, 0x88a0a0, step=2)
    fill_circle(BX, BY, RIM_OUT + 3, 0xc8d4de, step=2)
    fill_circle(BX, BY, RIM_OUT, 0xf8fbff, step=2)

    # Seat inner bevel + sloped porcelain inner bowl walls
    fill_circle(BX, BY, RIM_IN + 3, 0xd4dfe8, step=2)
    fill_circle(BX, BY, RIM_IN, 0xeaf2f8, step=2)
    fill_circle(BX, BY, 52, 0xe0ecf4, step=2)
    fill_circle(BX, BY, 40, 0xd4e4f0, step=2)
    fill_circle(BX, BY, 30, 0xc4daf0, step=2)

    # Center swirling water pool & dark drain
    water_rad = WATER_R + (18.0 * math.sin((g.flush_t / 0.95) * math.pi) if g.flush_t > 0.0 else 0.0)
    fill_circle(BX, BY, water_rad, 0x46b8f0, step=1)
    fill_circle(BX, BY, water_rad * 0.72, 0x2c98dc, step=1)
    fill_circle(BX, BY, DRAIN_R, 0x164a78, step=1)
    fill_circle(BX, BY, 5, 0x0e2f52, step=1)

    # Rotating swirl lines inside the water pool (intense during flush!)
    n_swirl = 6 if g.flush_t > 0.0 else 3
    for i in range(n_swirl):
        a0 = g.swirl_phase + i * (6.2831853 / n_swirl)
        r_hi = water_rad - 3.0
        for s in range(6):
            u = s / 5.0
            a = a0 + u * 1.1
            r = DRAIN_R + 2.0 + (r_hi - DRAIN_R - 2.0) * u
            rect(int(BX + math.cos(a) * r), int(BY + math.sin(a) * r), 2, 2, 0xc8f4ff)


def draw_glorps():
    for gl in g.glorps:
        frac = clamp(gl.hp / gl.max_hp, 0.22, 1.0)
        cur_r = gl.base_r * (0.42 + 0.58 * frac)
        gx = BX + math.cos(gl.ang) * gl.rad
        gy = BY + math.sin(gl.ang) * gl.rad

        outer_col = 0x5a1874 if gl.crusty else 0x722296
        body_col = 0x8e2cc0 if gl.crusty else 0xa63ed6
        hi_col = 0xd892ff
        if gl.hit_flash > 0.35:
            body_col = 0xe498ff
            hi_col = 0xffffff

        # Draw lumpy organic purple glorp cluster
        fill_circle(gx + 1, gy + 1, cur_r + 1.0, 0x3e1054, step=1)
        for lx, ly, lr in gl.lobes:
            fill_circle(gx + lx * cur_r, gy + ly * cur_r, max(1.8, cur_r * lr), outer_col, step=1)
        fill_circle(gx, gy, cur_r, body_col, step=1)
        if gl.crusty and frac > 0.45:
            # Dark crusty core on tough glorps
            fill_circle(gx, gy, cur_r * 0.52, 0x4c1266, step=1)
        # Slimy highlight
        fill_circle(gx - cur_r * 0.28, gy - cur_r * 0.28, max(1.2, cur_r * 0.28), hi_col, step=1)


def draw_nozzle_and_spray():
    a0 = g.aim_ang - ARC_HALF
    a1 = g.aim_ang + ARC_HALF

    # Faint 10-degree wedge guide lines inward from rim edges
    guide_col = 0x6880ecff if g.spraying else 0x4840a8e0
    for edge_a in (a0, a1):
        ca = math.cos(edge_a)
        sa = math.sin(edge_a)
        draw_line(BX + ca * RIM_IN, BY + sa * RIM_IN, BX + ca * (WATER_R + 3), BY + sa * (WATER_R + 3), guide_col, th=1, step=3)

    # Pressurized water spray cone when holding fire!
    if g.spraying:
        now = t()
        # Animated frothy water streams shooting straight inward along the 10-deg arc
        for i in range(5):
            u = i / 4.0
            a = a0 + (a1 - a0) * u
            ca = math.cos(a)
            sa = math.sin(a)
            col = 0xe8fbff if (i % 2 == 0) else 0x48ccff
            draw_line(BX + ca * RIM_IN, BY + sa * RIM_IN, BX + ca * (WATER_R - 2), BY + sa * (WATER_R - 2), col, th=2, step=2)
            # Animated foam pulse dots traveling inward
            phase = ((now * 9.0 + i * 0.27) % 1.0)
            pr = RIM_IN - phase * (RIM_IN - WATER_R)
            rect(int(BX + ca * pr) - 1, int(BY + sa * pr) - 1, 3, 3, 0xffffff)

    # Highlighted 10-degree rim nozzle arc!
    nozzle_col = 0xffffff if g.spraying else 0x18b4f8
    rim_hi = 0x48dcff if g.spraying else 0x0c7ec0
    draw_arc_band(BX, BY, RIM_IN - 1, RIM_IN + 7, a0, a1, rim_hi, a_steps=7, r_steps=3)
    draw_arc_band(BX, BY, RIM_IN + 1, RIM_IN + 5, a0, a1, nozzle_col, a_steps=6, r_steps=2)

    # Small waste warning badge near nozzle if spraying bare porcelain
    if g.spraying and g.wasting_t > 0.25:
        nx = BX + math.cos(g.aim_ang) * (RIM_OUT + 10)
        ny = BY + math.sin(g.aim_ang) * (RIM_OUT + 10)
        shadow_text("WASTE!", clamp(nx - 12, 8, 286), clamp(ny - 3, 24, 212), 0xffc848, small=True)


def draw_hud():
    now = t()

    if g.state == "verb":
        ui_verb_flash("FLUSH IT!", "BLAST THE GLORP - CONSERVE WATER!", g.verb_t / 0.9, 0xffe058)
        return

    if g.state == "title":
        rect(0, 0, 320, 240, 0x580a101a)
        rect(26, 28, 268, 70, 0xe4101826)
        rect(26, 28, 268, 3, 0xb84ef0)
        rect(26, 96, 268, 2, 0x36506e)
        center_text("HYDRO-EFFICIENCY ENDURANCE", 36, 0x46d2ff, small=True)
        center_text("GLORP FLUSH", 48, 0xe084ff)
        center_text("BLAST STUBBORN PURPLE GLORP WITH A 10-DEG JET!", 68, 0xd8e8f8, small=True)
        center_text("SCORE = GLORPS CLEANED / TOTAL WATER USED", 79, 0xffdf48, small=True)

        rect(26, 154, 268, 62, 0xe4101826)
        rect(26, 154, 268, 2, 0x46d2ff)
        center_text("MOUSE OR A/D/ARROWS: AIM 10-DEG RIM NOZZLE", 162, 0xffffff, small=True)
        center_text("HOLD CLICK OR SPACE: SPRAY (DONT WASTE WATER!)", 173, 0x46d2ff, small=True)
        pulse = (int(now * 3.0) % 2) == 0
        center_text("CLICK OR PRESS SPACE TO START", 188, 0x62f29c if pulse else 0x3ac272)
        if g.best_score > 0:
            center_text("BEST: " + str(g.best_score) + " (" + str(g.best_cleaned) + " CLEANED)", 204, 0xffdf48, small=True)
        return

    # Top HUD bar
    rect(0, 0, 320, 18, 0xdc0c121e)
    rect(0, 18, 320, 1, 0x36506e)

    shadow_text("WAVE " + str(g.wave), 6, 3, 0x46d2ff)
    shadow_text("CLEAN:" + str(g.cleaned), 74, 3, 0xe084ff)
    eff_s = "EFF:" + fmt_dec(g.eff, 2) + "/L"
    shadow_text(eff_s, 166, 3, 0xffdf48)
    used_s = fmt_dec(g.water_used, 1) + "L"
    shadow_text(used_s, 314 - len(used_s) * 7, 3, 0x9cc8e8)

    # Bottom control strip
    rect(0, 224, 320, 16, 0xdc0c121e)
    rect(0, 223, 320, 1, 0x36506e)
    rem_s = "LEFT:" + str(len(g.glorps)) + "  -  AIM:MOUSE/A-D  SPRAY:HOLD CLICK/SPACE"
    center_text(rem_s, 229, 0xd8e8f8, small=True)

    # Popups
    for p in g.popups:
        msg, px, py, col, age, life = p
        shadow_text(msg, px - len(msg) * 2.0, py, col, small=True)

    # Game Over overlay
    if g.state == "over":
        rect(0, 0, 320, 240, 0xaa080d16)
        rect(34, 36, 252, 164, 0xec101828)
        rect(34, 36, 252, 3, 0x46d2ff)
        rect(34, 198, 252, 2, 0x304864)

        center_text("TANK RAN DRY!", 46, 0xffdf48)
        center_text("EFFICIENCY SCORE: " + str(g.score), 70, 0x62f29c)
        center_text("GLORPS CLEANED: " + str(g.cleaned), 94, 0xe084ff, small=True)
        center_text("TOTAL WATER USED: " + fmt_dec(g.water_used, 1) + " L", 106, 0x46d2ff, small=True)
        center_text("RATIO: " + fmt_dec(g.eff, 2) + " GLORPS / LITER", 118, 0xffffff, small=True)
        center_text("REACHED WAVE: " + str(g.wave), 130, 0xc8daf0, small=True)
        if not challenge_mode():
            center_text("BEST SCORE: " + str(g.best_score), 148, 0xffdf48, small=True)
            pulse = (int(now * 3.0) % 2) == 0
            center_text("CLICK OR SPACE TO PLAY AGAIN", 172, 0x62f29c if pulse else 0x3ac272)


def _draw():
    draw_bathroom_bg()
    draw_toilet()
    draw_glorps()

    # Spiraling chunks & bubbles in bowl
    for b in g.bits:
        bx = int(BX + math.cos(b[0]) * b[1])
        by = int(BY + math.sin(b[0]) * b[1])
        rect(bx, by, b[5], b[5], b[4])

    draw_nozzle_and_spray()

    # Water mist / splash droplets
    for m in g.mist:
        rect(int(m[0]), int(m[1]), m[7], m[7], m[4])

    draw_hud()
