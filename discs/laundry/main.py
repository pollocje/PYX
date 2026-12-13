# LAUNDRY
import math
from pyx_ui import ui_verb_flash
from pyx_score import quick_score, fmt_detail

class Obj:
    pass

g = Obj()
g.best = 0

CLOTH_COLORS = [
    0xe85a5a, 0x4ca6ff, 0xf5d142, 0x5cd68d,
    0xd474e8, 0xf28b3d, 0xf0f4fa, 0x56d4d4,
]

VERDICT_INFO = {
    "CLEAN": (1200, 0x38e578, "SPARKLING FRESH!"),
    "SORTA CLEAN": (480, 0xf2c14e, "STILL A BIT DINGY"),
    "DIRTY": (0, 0xd96b43, "NEEDS MORE SOAP!"),
    "STAINED": (0, 0x58a6ff, "WAY TOO MUCH SOAP!"),
}

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)

def lerp(a, b, f):
    return a + (b - a) * f

def hypot(a, b):
    return math.sqrt(a * a + b * b)

def ctext(s, y, col, small=False):
    cw = 4 if small else 7
    x = int(160 - len(s) * cw * 0.5)
    text(s, x + 1, int(y) + 1, 0x080c14, small=small)
    text(s, x, int(y), col, small=small)

def stext(s, x, y, col, small=False):
    text(s, int(x) + 1, int(y) + 1, 0x080c14, small=small)
    text(s, int(x), int(y), col, small=small)

def point_in_rect(px, py, rx, ry, rw, rh):
    return px >= rx and px <= rx + rw and py >= ry and py <= ry + rh

def spawn_particle(x, y, z, vx, vy, vz, col, size, life, kind="dust"):
    p = Obj()
    p.x = x
    p.y = y
    p.z = z
    p.vx = vx
    p.vy = vy
    p.vz = vz
    p.col = col
    p.size = size
    p.life = life
    p.max_life = life
    p.kind = kind
    g.particles.append(p)

def add_float_text(txt, x, y, col):
    ft = Obj()
    ft.txt = txt
    ft.x = x
    ft.y = y
    ft.col = col
    ft.life = 1.0
    g.floats.append(ft)

def build_load_specs():
    # Build 5 varied loads across 1, 2, and 3 scoop targets
    targets = [1, 2, 3, 1 if rnd(1) < 0.5 else 2, 2 if rnd(1) < 0.5 else 3]
    # Fisher-Yates shuffle with rnd()
    for i in range(len(targets) - 1, 0, -1):
        j = int(rnd(i + 1))
        targets[i], targets[j] = targets[j], targets[i]

    specs = []
    two_combos = [(0, 1), (1, 0), (1, 1), (2, 0)]
    for idx in range(5):
        tgt = targets[idx]
        if tgt == 1:
            fullness, dirty = 0, 0
        elif tgt == 3:
            fullness, dirty = 2, 1
        else:
            pick = two_combos[int(rnd(len(two_combos)))]
            fullness, dirty = pick[0], pick[1]
        mtype = "front" if rnd(1) < 0.5 else "top"
        specs.append((mtype, fullness, dirty, tgt))
    return specs

def setup_load(idx):
    spec = g.loads[idx]
    g.mtype = spec[0]
    g.fullness = spec[1]
    g.dirty = spec[2]
    g.target = spec[3]
    g.scoops = 0
    g.has_scoop = False
    g.door_open = 1.0
    g.drum_spin = 0.0
    g.shake = 0.0
    g.slide_x = -4.5
    g.phase_t = 0.0
    g.stink_cd = 0.0
    g.particles = []
    g.floats = []
    g.clothes = []

    counts = [5, 12, 22]
    n = counts[g.fullness]
    for i in range(n):
        c = Obj()
        c.col = CLOTH_COLORS[int(rnd(len(CLOTH_COLORS)))]
        if g.dirty:
            # Slightly dull dirty tint on some items
            if rnd(1) < 0.45:
                c.col = 0x8f826b
        c.sx = 0.24 + rnd(0.16) + g.fullness * 0.04
        c.sy = 0.18 + rnd(0.14) + g.fullness * 0.03
        c.sz = 0.22 + rnd(0.16) + g.fullness * 0.04
        c.rx = rnd(3.14)
        c.ry = rnd(3.14)
        c.rz = rnd(3.14)
        c.shape = "sphere" if rnd(1) < 0.45 else "cube"

        if g.mtype == "front":
            ang = rnd(6.28)
            rad = rnd(0.36 + g.fullness * 0.06)
            base_y = 0.72 if g.fullness == 0 else (0.85 if g.fullness == 1 else 0.96)
            spread_y = 0.15 if g.fullness == 0 else (0.30 if g.fullness == 1 else 0.44)
            c.lx = math.cos(ang) * rad * 0.85
            c.ly = base_y + (rnd(2.0) - 1.0) * spread_y
            c.lz = 0.12 + rnd(0.46 + g.fullness * 0.10)
        else:
            ang = rnd(6.28)
            rad = rnd(0.40)
            y_lo = 0.88 if g.fullness == 0 else (1.15 if g.fullness == 1 else 1.42)
            y_hi = 1.12 if g.fullness == 0 else (1.58 if g.fullness == 1 else 1.94)
            c.lx = math.cos(ang) * rad
            c.ly = lerp(y_lo, y_hi, rnd(1))
            c.lz = math.sin(ang) * rad

        c.has_mud = bool(g.dirty and (rnd(1) < 0.72 or i < 3))
        c.mud_ox = (rnd(1) - 0.5) * 0.14
        c.mud_oy = 0.10 + rnd(0.08)
        c.mud_oz = (rnd(1) - 0.5) * 0.14
        g.clothes.append(c)

def start_run():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.submitted = False
    g.score = 0
    g.load_idx = 0
    g.clean_count = 0
    g.sorta_count = 0
    g.dirty_count = 0
    g.stained_count = 0
    g.loads = build_load_specs()
    setup_load(0)
    g.state = "intro"
    g.phase_t = 0.0

def end_run():
    g.state = "over"
    g.over_t = t()
    g.score = quick_score(g.score / 6000.0)
    if g.score > g.best:
        g.best = g.score
    if not g.submitted:
        g.submitted = True
        detail = fmt_detail(f"{g.clean_count}/5 CLN {g.sorta_count}SRT")
        challenge_submit(g.score, detail)

def _init():
    psx(1, 1)
    g.state = "title"
    g.verb_t = 0.0
    g.over_t = 0.0
    g.submitted = False
    g.score = 0
    g.load_idx = 0
    g.mtype = "front"
    g.fullness = 1
    g.dirty = 0
    g.target = 2
    g.scoops = 0
    g.has_scoop = False
    g.door_open = 0.0
    g.drum_spin = 0.0
    g.shake = 0.0
    g.slide_x = 0.0
    g.phase_t = 0.0
    g.stink_cd = 0.0
    g.particles = []
    g.floats = []
    g.clothes = []
    g.verdict = "CLEAN"
    g.shirt_y = 32.0
    g.cannon_t = 0.0
    g.loads = build_load_specs()
    setup_load(0)
    g.slide_x = 0.0
    g.door_open = 0.0
    if challenge_mode():
        start_run()
        g.slide_x = 0.0
        g.door_open = 1.0
        g.state = "verb"
        g.verb_t = 0.0

def eval_verdict():
    s = g.scoops
    tgt = g.target
    if s == tgt:
        return "CLEAN"
    if s == 0 or s <= tgt - 2:
        return "DIRTY"
    if s == tgt - 1:
        return "SORTA CLEAN"
    return "STAINED"

def trigger_wash():
    g.has_scoop = False
    g.state = "wash"
    g.phase_t = 0.0
    sfx("wash")

def update_particles(d):
    alive = []
    for p in g.particles:
        p.life -= d
        if p.life <= 0:
            continue
        p.x += p.vx * d
        p.y += p.vy * d
        p.z += p.vz * d
        if p.kind == "powder":
            p.vy -= 4.8 * d
        elif p.kind == "stink":
            p.vx += math.sin(t() * 5.0 + p.y * 4.0) * 0.4 * d
        elif p.kind == "bubble":
            p.vx += math.cos(t() * 4.0 + p.z * 3.0) * 0.3 * d
        elif p.kind == "cannon_cloth":
            p.vy -= 1.2 * d
        alive.append(p)
    g.particles = alive

    f_alive = []
    for ft in g.floats:
        ft.life -= d
        ft.y -= 18.0 * d
        if ft.life > 0:
            f_alive.append(ft)
    g.floats = f_alive

def spawn_ambient_stink(d):
    if not g.dirty:
        return
    g.stink_cd -= d
    if g.stink_cd <= 0:
        g.stink_cd = 0.14
        mx = -0.85 + g.slide_x
        if g.mtype == "front":
            sx = mx + (rnd(1) - 0.5) * 0.65
            sy = 1.05 + rnd(0.35)
            sz = 0.78 + rnd(0.20)
        else:
            sx = mx + (rnd(1) - 0.5) * 0.65
            sy = 1.85 + rnd(0.15)
            sz = (rnd(1) - 0.5) * 0.60
        col = 0x6ce84a if rnd(1) < 0.7 else 0x99f25c
        spawn_particle(sx, sy, sz, (rnd(1) - 0.5) * 0.25, 0.75 + rnd(0.45), (rnd(1) - 0.5) * 0.2, col, 0.08 + rnd(0.06), 1.05, "stink")

def next_load_or_end():
    g.load_idx += 1
    if g.load_idx >= 5:
        end_run()
    else:
        setup_load(g.load_idx)
        g.state = "intro"
        g.phase_t = 0.0

def _update():
    d = min(dt(), 0.05)
    g.phase_t += d
    update_particles(d)

    if g.state == "title":
        g.drum_spin += d * 3.2
        if rnd(1) < 0.18:
            spawn_particle(-0.85 + (rnd(1) - 0.5) * 1.4, 1.5 + rnd(0.8), 0.7, (rnd(1) - 0.5) * 0.4, 0.7 + rnd(0.5), 0.2, 0xd8f4ff, 0.07 + rnd(0.05), 1.4, "bubble")
        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            sfx("scoop")
            start_run()
        return

    if g.state == "verb":
        g.verb_t += d
        spawn_ambient_stink(d)
        if g.verb_t >= 0.9:
            g.slide_x = 0.0
            g.door_open = 1.0
            g.state = "play"
            g.phase_t = 0.0
        return

    if g.state == "over":
        if not challenge_mode() and (t() - g.over_t) > 0.55:
            if btnp(4) or mouse_btnp(0) or keyp("r") or keyp("space") or keyp("enter"):
                sfx("scoop")
                start_run()
        return

    if g.state == "intro":
        f = clamp(g.phase_t / 0.75, 0.0, 1.0)
        ease = 1.0 - (1.0 - f) * (1.0 - f) * (1.0 - f)
        g.slide_x = lerp(-4.2, 0.0, ease)
        g.door_open = clamp((f - 0.45) / 0.55, 0.0, 1.0)
        spawn_ambient_stink(d)
        if g.phase_t >= 0.85 or btnp(4) or keyp("space"):
            g.slide_x = 0.0
            g.door_open = 1.0
            g.state = "play"
            g.phase_t = 0.0
        return

    if g.state == "play":
        g.slide_x = 0.0
        g.door_open = 1.0
        spawn_ambient_stink(d)

        mx = mouse_x()
        my = mouse_y()
        hover_tub = point_in_rect(mx, my, 198, 72, 112, 120)
        hover_washer = point_in_rect(mx, my, 24, 34, 168, 178)
        hover_wash_btn = point_in_rect(mx, my, 206, 204, 104, 28)

        if g.has_scoop and rnd(1) < 0.25:
            # Tiny soap sparkle from cursor area in 3D space? Keep cursor sparkle in 2D!
            pass

        if mouse_btnp(0):
            if hover_wash_btn:
                trigger_wash()
                return
            elif hover_tub:
                g.has_scoop = True
                sfx("scoop")
                for _ in range(10):
                    spawn_particle(
                        1.65 + (rnd(1) - 0.5) * 0.45,
                        1.50 + rnd(0.15),
                        0.35 + (rnd(1) - 0.5) * 0.45,
                        (rnd(1) - 0.5) * 1.4,
                        1.4 + rnd(1.2),
                        (rnd(1) - 0.5) * 1.4,
                        0xffffff if rnd(1) < 0.65 else 0x56c8ff,
                        0.05,
                        0.55,
                        "powder",
                    )
                add_float_text("SCOOPED!", 248, 76, 0x7be0ff)
            elif hover_washer:
                if g.has_scoop:
                    g.has_scoop = False
                    g.scoops += 1
                    sfx("pour")
                    tx = -0.85
                    ty = 1.45 if g.mtype == "front" else 1.95
                    tz = 0.65 if g.mtype == "front" else 0.0
                    for _ in range(16):
                        spawn_particle(
                            tx + (rnd(1) - 0.5) * 0.35,
                            ty + rnd(0.25),
                            tz + (rnd(1) - 0.5) * 0.30,
                            (rnd(1) - 0.5) * 0.7,
                            -0.5 - rnd(0.8),
                            (rnd(1) - 0.5) * 0.7,
                            0xf6fbff if rnd(1) < 0.65 else 0x56c8ff,
                            0.055,
                            0.65,
                            "powder",
                        )
                    add_float_text(f"SCOOP #{g.scoops}", 108, 66, 0x8ef5a8)
                else:
                    add_float_text("SCOOP TUB FIRST!", 160, 56, 0xffd166)

        if keyp("space") or keyp("enter") or btnp(4):
            trigger_wash()
        return

    if g.state == "wash":
        g.door_open = clamp(1.0 - g.phase_t * 6.5, 0.0, 1.0)
        g.drum_spin += d * (18.0 if g.phase_t > 0.15 else 5.0)
        g.shake = 0.08 if g.phase_t > 0.15 else 0.0

        # Bubbles scale with scoops
        if g.phase_t > 0.18 and g.scoops > 0:
            chance = 0.35 if g.scoops <= 2 else 0.85
            if rnd(1) < chance:
                col = 0xe8f8ff if g.scoops <= g.target else (0x66e8ff if rnd(1) < 0.5 else 0x88b4ff)
                spawn_particle(
                    -0.85 + (rnd(1) - 0.5) * 1.4,
                    0.8 + rnd(1.1),
                    0.4 + rnd(0.6),
                    (rnd(1) - 0.5) * 1.6,
                    0.9 + rnd(1.4),
                    (rnd(1) - 0.5) * 1.2,
                    col,
                    0.07 + rnd(0.09) + (0.04 if g.scoops > g.target else 0.0),
                    0.9,
                    "bubble",
                )

        if g.phase_t >= 1.50:
            g.state = "cannon"
            g.phase_t = 0.0
            g.cannon_t = 0.0
            g.shake = 0.14
            sfx("wash")
            for _ in range(16):
                spawn_particle(
                    -0.85 + (rnd(1) - 0.5) * 0.4,
                    1.15 if g.mtype == "front" else 1.75,
                    0.5 if g.mtype == "front" else 0.0,
                    (rnd(1) - 0.5) * 2.8,
                    1.2 + rnd(2.2),
                    3.2 + rnd(3.0),
                    CLOTH_COLORS[int(rnd(len(CLOTH_COLORS)))],
                    0.16,
                    1.1,
                    "cannon_cloth",
                )
        return

    if g.state == "cannon":
        g.door_open = clamp(g.phase_t * 6.5, 0.0, 1.15)
        g.shake = max(0.0, g.shake - d * 0.5)
        g.cannon_t += d
        if g.cannon_t >= 0.40:
            g.verdict = eval_verdict()
            pts, _, _ = VERDICT_INFO[g.verdict]
            g.score += pts
            if g.verdict == "CLEAN":
                g.clean_count += 1
                sfx("chime")
            elif g.verdict == "SORTA CLEAN":
                g.sorta_count += 1
                sfx("chime")
            elif g.verdict == "DIRTY":
                g.dirty_count += 1
                sfx("buzz")
            else:
                g.stained_count += 1
                sfx("buzz")
            g.state = "verdict"
            g.phase_t = 0.0
            g.shirt_y = 32.0
            g.shake = 0.18
        return

    if g.state == "verdict":
        g.shake = max(0.0, g.shake - d * 0.55)
        g.shirt_y += 14.0 * d
        if g.phase_t >= 2.5 or (g.phase_t >= 0.65 and (mouse_btnp(0) or keyp("space") or keyp("enter") or btnp(4))):
            next_load_or_end()
        return

def draw_front_loader(ox, oy, oz):
    DEG = 180.0 / math.pi
    white = 0xf6f9fd
    enamel = 0xe8eff8
    shade = 0xd2dce8
    seam = 0x9aa8bc
    panel_bg = 0x2b3648
    chrome = 0xb8c6d8
    chrome_hi = 0xdce6f2
    steel = 0x8a99ae
    rubber = 0x2a313d
    dark_drum = 0x1e2634
    led_cyan = 0x3cf0c8
    active_led = 0x42f58d if g.state == "wash" else 0x56c8ff

    # Glossy white enamel cabinet walls around open drum
    cube(ox, oy + 1.04, oz - 0.60, 1.76, 1.92, 0.30, shade)
    cube(ox - 0.74, oy + 1.04, oz + 0.12, 0.28, 1.92, 1.26, enamel)
    cube(ox + 0.74, oy + 1.04, oz + 0.12, 0.28, 1.92, 1.26, enamel)
    cube(ox, oy + 0.24, oz + 0.12, 1.24, 0.32, 1.26, white)
    # Front upper & lower face plates (clean glossy white)
    cube(ox, oy + 1.79, oz + 0.12, 1.76, 0.42, 1.30, white)
    # Top worktop lid overhang with crisp edge
    cube(ox, oy + 2.02, oz + 0.12, 1.80, 0.06, 1.34, chrome_hi)
    # Subtle recessed plinth kickplate & filter trapdoor at bottom front
    cube(ox, oy + 0.13, oz + 0.73, 1.66, 0.10, 0.06, 0x353f50)
    cube(ox + 0.56, oy + 0.28, oz + 0.76, 0.24, 0.14, 0.03, enamel)
    cube(ox + 0.56, oy + 0.28, oz + 0.77, 0.18, 0.02, 0.02, seam)
    # Vertical side accent creases
    cube(ox - 0.87, oy + 1.04, oz + 0.74, 0.03, 1.88, 0.04, seam)
    cube(ox + 0.87, oy + 1.04, oz + 0.74, 0.03, 1.88, 0.04, seam)
    cube(ox, oy + 1.59, oz + 0.76, 1.74, 0.025, 0.03, seam)

    # === TOP CONTROL FASCIA ===
    cube(ox, oy + 1.80, oz + 0.77, 1.68, 0.32, 0.04, panel_bg)
    cube(ox - 0.54, oy + 1.80, oz + 0.79, 0.52, 0.24, 0.05, white)
    cube(ox - 0.54, oy + 1.73, oz + 0.82, 0.34, 0.04, 0.03, seam)
    cube(ox - 0.54, oy + 1.86, oz + 0.82, 0.26, 0.03, 0.02, 0x4ca6ff)
    shape("cyl", ox + 0.02, oy + 1.80, oz + 0.81, 0.24, 0.06, 0.24, chrome, rx=90)
    shape("cyl", ox + 0.02, oy + 1.80, oz + 0.84, 0.18, 0.06, 0.18, 0x1a2230, rx=90)
    dial_ang = (g.drum_spin * 25.0) if g.state == "wash" else 35.0
    cube(ox + 0.02, oy + 1.80, oz + 0.87, 0.03, 0.14, 0.02, 0xffffff, rz=dial_ang)
    for di in range(5):
        da = (di - 2) * 0.48 + 1.57
        lcol = led_cyan if di == (2 if g.state == "wash" else 1) else 0x526580
        cube(ox + 0.02 + math.cos(da) * 0.15, oy + 1.80 + math.sin(da) * 0.15, oz + 0.80, 0.028, 0.028, 0.02, lcol)
    cube(ox + 0.48, oy + 1.82, oz + 0.80, 0.44, 0.16, 0.03, 0x0c131f)
    cube(ox + 0.38, oy + 1.82, oz + 0.82, 0.07, 0.09, 0.015, led_cyan)
    cube(ox + 0.48, oy + 1.82, oz + 0.82, 0.07, 0.09, 0.015, led_cyan)
    cube(ox + 0.58, oy + 1.82, oz + 0.82, 0.07, 0.09, 0.015, led_cyan)
    cube(ox + 0.34, oy + 1.70, oz + 0.80, 0.08, 0.05, 0.03, active_led)
    cube(ox + 0.48, oy + 1.70, oz + 0.80, 0.10, 0.05, 0.03, chrome_hi)
    cube(ox + 0.62, oy + 1.70, oz + 0.80, 0.08, 0.05, 0.03, 0xffc845 if g.scoops > 0 else 0x62748c)

    # === STAINLESS-STEEL DRUM INTERIOR ===
    cube(ox, oy + 0.98, oz - 0.10, 1.16, 1.20, 0.78, dark_drum)
    shape("cyl", ox, oy + 0.98, oz - 0.36, 0.98, 0.08, 0.98, 0x3b485c, rx=90)
    shape("cyl", ox, oy + 0.98, oz - 0.32, 0.34, 0.06, 0.34, 0x566780, rx=90)
    for i in range(3):
        a = g.drum_spin + i * (6.28318 / 3.0)
        cube(ox + math.cos(a) * 0.46, oy + 0.98 + math.sin(a) * 0.46, oz + 0.18, 0.09, 0.13, 0.74, chrome, rz=a * DEG)

    # === CRISP CIRCULAR PORTHOLE BEZEL & RUBBER GASKET ===
    for i in range(20):
        a = i * (6.28318 / 20.0)
        cube(ox + math.cos(a) * 0.49, oy + 0.98 + math.sin(a) * 0.49, oz + 0.70, 0.11, 0.19, 0.12, rubber, rz=a * DEG)
    for i in range(24):
        a = i * (6.28318 / 24.0)
        cube(ox + math.cos(a) * 0.58, oy + 0.98 + math.sin(a) * 0.58, oz + 0.76, 0.13, 0.20, 0.08, chrome_hi if (i % 6 < 3) else chrome, rz=a * DEG)

    # === CLOTHES INSIDE FRONT DRUM ===
    for c in g.clothes:
        if g.state == "wash" and g.phase_t > 0.15:
            ca = g.drum_spin + c.rz
            cx, cy, cz = ox + math.cos(ca) * 0.26, oy + 0.98 + math.sin(ca) * 0.26, oz + c.lz - 0.12
        else:
            cx, cy, cz = ox + c.lx, oy + c.ly - 0.02, oz + c.lz
        if c.shape == "sphere":
            sphere(cx, cy, cz, c.sx * 0.58, c.col)
        else:
            cube(cx, cy, cz, c.sx, c.sy, c.sz, c.col, rx=c.rx * DEG, ry=c.ry * DEG, rz=c.rz * DEG)
        if c.has_mud:
            sphere(cx + c.mud_ox, cy + c.mud_oy, cz + c.mud_oz, 0.09, 0x5c3b1e)

    # Washing water & frothy suds swirling inside porthole
    if g.state == "wash" and g.phase_t > 0.15:
        water_col = 0x4cc4ff if g.scoops > 0 else 0x526072
        suds_col = 0xeef9ff if g.scoops <= g.target else 0x70ecff
        for k in range(6):
            wa = g.drum_spin * 1.45 + k * 1.047
            sphere(ox + math.cos(wa) * 0.27, oy + 0.98 + math.sin(wa) * 0.27, oz + 0.62, 0.16, water_col if k % 2 == 0 else suds_col)

    # === HINGED GLASS PORTHOLE DOOR ===
    hinge_x = ox - 0.60
    hinge_z = oz + 0.80
    cube(hinge_x, oy + 0.98, hinge_z - 0.01, 0.10, 0.26, 0.08, steel)
    ang = g.door_open * 1.48
    ang_deg = -ang * DEG
    door_cx = hinge_x + math.cos(ang) * 0.60
    door_cz = hinge_z + math.sin(ang) * 0.60
    for i in range(20):
        pa = i * (6.28318 / 20.0)
        cube(door_cx + math.cos(pa) * 0.54 * math.cos(ang), oy + 0.98 + math.sin(pa) * 0.54, door_cz + math.cos(pa) * 0.54 * math.sin(ang), 0.11, 0.20, 0.07, chrome_hi if i % 4 < 2 else chrome, ry=ang_deg, rz=pa * DEG)
    for i in range(16):
        pa = i * (6.28318 / 16.0)
        cube(door_cx + math.cos(pa) * 0.44 * math.cos(ang), oy + 0.98 + math.sin(pa) * 0.44, door_cz + math.cos(pa) * 0.44 * math.sin(ang), 0.07, 0.18, 0.04, 0x8cc8f2, ry=ang_deg, rz=pa * DEG)
    cube(door_cx - 0.10 * math.cos(ang), oy + 1.08, door_cz - 0.10 * math.sin(ang) + 0.02, 0.42, 0.06, 0.02, 0xd8f2ff, ry=ang_deg, rz=42.0)
    cube(door_cx + 0.06 * math.cos(ang), oy + 0.92, door_cz + 0.06 * math.sin(ang) + 0.02, 0.28, 0.04, 0.02, 0xc2e6ff, ry=ang_deg, rz=42.0)
    cube(door_cx + 0.54 * math.cos(ang), oy + 0.98, door_cz + 0.54 * math.sin(ang) + 0.04, 0.12, 0.30, 0.08, 0x45546a, ry=ang_deg)

def draw_top_loader(ox, oy, oz):
    DEG = 180.0 / math.pi
    white = 0xf6f9fd
    enamel = 0xe8eff8
    shade = 0xd2dce8
    seam = 0x9aa8bc
    panel_bg = 0x2b3648
    chrome = 0xb8c6d8
    chrome_hi = 0xdce6f2
    dark_drum = 0x1e2634
    led_cyan = 0x3cf0c8
    active_led = 0x42f58d if g.state == "wash" else 0x56c8ff

    # Glossy white enamel cabinet walls around open top tub
    cube(ox, oy + 0.42, oz, 1.72, 0.68, 1.54, white)
    cube(ox - 0.70, oy + 1.30, oz, 0.32, 1.12, 1.54, enamel)
    cube(ox + 0.70, oy + 1.30, oz, 0.32, 1.12, 1.54, enamel)
    cube(ox, oy + 1.30, oz + 0.61, 1.12, 1.12, 0.32, white)
    cube(ox, oy + 1.36, oz - 0.61, 1.72, 1.24, 0.32, shade)
    cube(ox, oy + 0.13, oz + 0.75, 1.64, 0.10, 0.06, 0x353f50)
    cube(ox - 0.85, oy + 0.96, oz + 0.76, 0.03, 1.74, 0.04, seam)
    cube(ox + 0.85, oy + 0.96, oz + 0.76, 0.03, 1.74, 0.04, seam)
    cube(ox - 0.64, oy + 1.87, oz + 0.58, 0.20, 0.05, 0.20, 0xd8e4f2)
    cube(ox - 0.64, oy + 1.89, oz + 0.58, 0.12, 0.03, 0.12, 0x4ca6ff)

    # === ICONIC RAISED REAR CONTROL BACKSPLASH ===
    cube(ox, oy + 2.12, oz - 0.58, 1.74, 0.42, 0.30, enamel)
    cube(ox, oy + 2.34, oz - 0.58, 1.76, 0.05, 0.32, chrome_hi)
    cube(ox, oy + 2.13, oz - 0.42, 1.62, 0.28, 0.04, panel_bg)
    shape("cyl", ox, oy + 2.13, oz - 0.38, 0.24, 0.06, 0.24, chrome, rx=90)
    shape("cyl", ox, oy + 2.13, oz - 0.35, 0.18, 0.06, 0.18, 0x1a2230, rx=90)
    dial_ang = (g.drum_spin * 25.0) if g.state == "wash" else 25.0
    cube(ox, oy + 2.13, oz - 0.32, 0.03, 0.13, 0.02, 0xffffff, rz=dial_ang)
    for kx in (-0.56, -0.32):
        shape("cyl", ox + kx, oy + 2.13, oz - 0.38, 0.14, 0.06, 0.14, chrome, rx=90)
        shape("cyl", ox + kx, oy + 2.13, oz - 0.35, 0.10, 0.05, 0.10, 0x263347, rx=90)
        cube(ox + kx, oy + 2.13, oz - 0.32, 0.025, 0.08, 0.02, 0xffffff, rz=-30.0)
    cube(ox + 0.46, oy + 2.15, oz - 0.39, 0.42, 0.13, 0.03, 0x0c131f)
    cube(ox + 0.38, oy + 2.15, oz - 0.37, 0.07, 0.07, 0.015, led_cyan)
    cube(ox + 0.48, oy + 2.15, oz - 0.37, 0.07, 0.07, 0.015, led_cyan)
    cube(ox + 0.58, oy + 2.15, oz - 0.37, 0.07, 0.07, 0.015, led_cyan)
    cube(ox + 0.34, oy + 2.04, oz - 0.39, 0.07, 0.04, 0.02, active_led)
    cube(ox + 0.46, oy + 2.04, oz - 0.39, 0.07, 0.04, 0.02, 0x56c8ff if g.scoops > 0 else 0x4b5c74)
    cube(ox + 0.58, oy + 2.04, oz - 0.39, 0.07, 0.04, 0.02, 0x4b5c74)

    # === OPEN STAINLESS-STEEL TUB & CENTRAL AGITATOR ===
    cyl(ox, oy + 0.76, oz + 0.04, 0.56, 1.06, dark_drum)
    cyl(ox, oy + 0.80, oz + 0.04, 0.11, 0.88, 0xe2eaf4)
    cyl(ox, oy + 1.66, oz + 0.04, 0.13, 0.06, chrome)
    for fi in range(3):
        fa = g.drum_spin + fi * (6.28318 / 3.0)
        cube(ox + math.cos(fa) * 0.11, oy + 1.22, oz + 0.04 + math.sin(fa) * 0.11, 0.12, 0.62, 0.03, 0xcbd6e6, ry=-fa * DEG)
    for i in range(24):
        a = i * (6.28318 / 24.0)
        cube(ox + math.cos(a) * 0.57, oy + 1.86, oz + 0.04 + math.sin(a) * 0.57, 0.18, 0.07, 0.11, chrome_hi if i % 6 < 3 else chrome, ry=-a * DEG)

    # === CLOTHES INSIDE TOP DRUM ===
    for c in g.clothes:
        if g.state == "wash" and g.phase_t > 0.15:
            ca = g.drum_spin + c.rz
            cx, cy, cz = ox + math.cos(ca) * 0.28, oy + clamp(c.ly, 0.95, 1.72), oz + 0.04 + math.sin(ca) * 0.28
        else:
            cx, cy, cz = ox + c.lx, oy + c.ly, oz + 0.04 + c.lz
        if c.shape == "sphere":
            sphere(cx, cy, cz, c.sx * 0.58, c.col)
        else:
            cube(cx, cy, cz, c.sx, c.sy, c.sz, c.col, rx=c.rx * DEG, ry=c.ry * DEG, rz=c.rz * DEG)
        if c.has_mud:
            sphere(cx + c.mud_ox, cy + c.mud_oy, cz + c.mud_oz, 0.09, 0x5c3b1e)

    # === HINGED TOP LID WITH VIEWING WINDOW & CHROME HANDLE ===
    hinge_y = oy + 1.89
    hinge_z = oz - 0.42
    lid_ang = g.door_open * 1.38
    lid_deg = -lid_ang * DEG
    ly = hinge_y + math.sin(lid_ang) * 0.52
    lz = hinge_z + math.cos(lid_ang) * 0.52
    cube(ox, ly, lz, 1.34, 0.07, 1.04, white, rx=lid_deg)
    ny = math.cos(lid_ang)
    nz = -math.sin(lid_ang)
    cube(ox, ly + 0.03 * ny, lz + 0.03 * nz, 0.86, 0.04, 0.62, 0x3b4d66, rx=lid_deg)
    cube(ox, ly + 0.045 * ny, lz + 0.045 * nz, 0.76, 0.03, 0.52, 0x8cc8f2, rx=lid_deg)
    cube(ox, hinge_y + math.sin(lid_ang) * 0.98 + 0.04 * ny, hinge_z + math.cos(lid_ang) * 0.98 + 0.04 * nz, 0.44, 0.04, 0.08, chrome_hi, rx=lid_deg)

def draw_machine(ox, oy, oz):
    # Floor contact shadow & 4 rubber leveling feet
    plane(ox, oy + 0.006, oz + 0.06, 1.92, 1.56, 0x8e9eb4, tex=False)
    for fx in (-0.70, 0.70):
        for fz in (-0.52, 0.56):
            cyl(ox + fx, oy, oz + fz, 0.09, 0.08, 0x222834)
    if g.mtype == "front":
        draw_front_loader(ox, oy, oz)
    else:
        draw_top_loader(ox, oy, oz)

def draw_tub(hover_tub):
    tx, ty, tz = 1.65, 0.0, 0.35
    # Side table
    cube(tx, 0.36, tz, 1.25, 0.72, 1.15, 0xc79b6b, tex=True)
    cube(tx, 0.74, tz, 1.34, 0.08, 1.22, 0xd8b082)

    # Detergent tub
    tub_col = 0x3b9eff if hover_tub else 0x2684e8
    rim_col = 0x9ad4ff if hover_tub else 0x70b8ff
    cyl(tx, 0.78, tz, 0.54, 0.72, tub_col)
    cyl(tx, 1.46, tz, 0.58, 0.08, rim_col)
    # Powder mound inside tub
    cyl(tx, 1.32, tz, 0.48, 0.18, 0xf2f8ff)
    sphere(tx - 0.12, 1.48, tz + 0.06, 0.22, 0xf7fbff)
    sphere(tx + 0.14, 1.46, tz - 0.08, 0.20, 0xeaf4ff)
    sphere(tx + 0.02, 1.54, tz + 0.04, 0.07, 0x4cc4ff)
    sphere(tx - 0.18, 1.52, tz - 0.05, 0.06, 0x4cc4ff)
    # Front label badge
    cube(tx, 1.12, tz + 0.53, 0.58, 0.28, 0.05, 0xfff5d6)
    cube(tx, 1.15, tz + 0.56, 0.38, 0.10, 0.03, 0xff5e5e)

def draw_cannon_shirt():
    f = clamp(g.cannon_t / 0.40, 0.0, 1.0)
    sx = lerp(-0.85, 0.12, f)
    sy = lerp(1.15 if g.mtype == "front" else 1.80, 2.35, f) + math.sin(f * 3.14) * 0.45
    sz = lerp(0.45 if g.mtype == "front" else 0.05, 4.45, f)
    rot = f * 7.5
    col = 0xf4f8ff
    if g.verdict == "DIRTY":
        col = 0x9c8265
    elif g.verdict == "STAINED":
        col = 0x5c8aff
    # Torso + sleeves
    cube(sx, sy, sz, 0.62, 0.72, 0.14, col, rx=rot * 0.5, ry=rot, rz=rot * 0.4)
    cube(sx - 0.42, sy + 0.16, sz, 0.30, 0.24, 0.12, col, rx=rot * 0.5, ry=rot, rz=rot * 0.4 + 0.35)
    cube(sx + 0.42, sy + 0.16, sz, 0.30, 0.24, 0.12, col, rx=rot * 0.5, ry=rot, rz=rot * 0.4 - 0.35)

def draw_scene_3d():
    sx_off = (rnd(1) - 0.5) * g.shake if g.shake > 0 else 0.0
    sy_off = (rnd(1) - 0.5) * g.shake if g.shake > 0 else 0.0
    cam(0.20 + sx_off, 2.55 + sy_off, 5.15, 0.20, 0.95, 0.05, fov=50)
    fog(0x1f2838, 12, 32)
    light(0.45, 0.85, 0.55, ambient=0.45)

    # Tiled floor & laundromat backdrop
    plane(0, 0, 0, w=18, d=14, color=0xdbe4ef, tex=True, uv=5)
    cube(0, 2.4, -2.6, 16, 5.0, 0.3, 0xc3d4e8, tex=True)
    cube(0, 0.72, -2.42, 16, 0.14, 0.08, 0x587696)
    # Background shelf with colorful bottles
    cube(-0.2, 2.55, -2.25, 4.6, 0.10, 0.45, 0xa87e54)
    cyl(-1.8, 2.60, -2.25, 0.16, 0.45, 0xff6b6b)
    cyl(-1.3, 2.60, -2.25, 0.14, 0.38, 0x4cc4ff)
    cyl(-0.8, 2.60, -2.25, 0.15, 0.42, 0xffd166)
    cube(0.6, 2.75, -2.25, 0.52, 0.36, 0.32, 0x62d68d)

    # Washing machine
    wx = -0.85 + g.slide_x
    wy = 0.0
    wz = 0.0
    if g.state == "wash" and g.phase_t > 0.15:
        wx += math.sin(t() * 58.0) * 0.055
        wz += math.cos(t() * 47.0) * 0.045
        wy += abs(math.sin(t() * 36.0)) * 0.04
    draw_machine(wx, wy, wz)

    # Detergent tub
    mx = mouse_x()
    my = mouse_y()
    hover_tub = (g.state == "play") and point_in_rect(mx, my, 198, 72, 112, 120)
    draw_tub(hover_tub)

    # Particles
    for p in g.particles:
        if p.kind == "cannon_cloth":
            cube(p.x, p.y, p.z, p.size, p.size * 0.75, p.size * 0.35, p.col, rx=p.life * 6.0, ry=p.life * 8.0)
        else:
            sphere(p.x, p.y, p.z, p.size, p.col)

    if g.state == "cannon":
        draw_cannon_shirt()

def draw_scooper_cursor(mx, my):
    x = int(mx)
    y = int(my)
    # Handle
    rect(x + 8, y + 6, 16, 5, 0x2b6ec7)
    rect(x + 9, y + 7, 14, 2, 0x63a6ff)
    # Scoop cup
    rect(x - 10, y - 4, 20, 14, 0x1b4785)
    rect(x - 8, y - 2, 16, 10, 0x4b93eb)
    rect(x - 7, y - 1, 14, 7, 0x336fc2)
    # Filled detergent mound
    if g.has_scoop:
        rect(x - 7, y - 6, 14, 7, 0xf4f9ff)
        rect(x - 5, y - 9, 10, 4, 0xffffff)
        rect(x - 3, y - 7, 2, 2, 0x4cc4ff)
        rect(x + 2, y - 5, 2, 2, 0x4cc4ff)
        rect(x - 1, y - 3, 2, 2, 0x70d6ff)
    # Small crisp aim dot at cursor center
    rect(x - 1, y - 1, 2, 2, 0xffffff)

def draw_wet_shirt_splat():
    sy = int(g.shirt_y)
    sx = 160
    verdict = g.verdict

    base = 0xf4f8ff
    shade = 0xd6e2f2
    trim = 0x5ca8ff
    if verdict == "SORTA CLEAN":
        base = 0xc3c6cc
        shade = 0x9fa4ad
        trim = 0x7f8794
    elif verdict == "DIRTY":
        base = 0x9c8b75
        shade = 0x7a6852
        trim = 0x5e4d3a
    elif verdict == "STAINED":
        base = 0x5682ff
        shade = 0x365cc9
        trim = 0x40f0ff

    # Drop shadow on screen glass
    rect(sx - 66, sy + 10, 136, 36, 0x70000000)
    rect(sx - 40, sy + 6, 84, 106, 0x70000000)

    # Wet water drips sliding above/below
    for dx in (-32, -14, 8, 28):
        drip_len = 8 + int(abs(math.sin(t() * 2.5 + dx)) * 12)
        rect(sx + dx, sy + 105, 3, drip_len, 0x80a8e6ff)

    # Shirt silhouette (sleeves + torso + outline)
    rect(sx - 68, sy + 6, 136, 36, 0x222938)
    rect(sx - 42, sy + 2, 84, 106, 0x222938)

    rect(sx - 66, sy + 8, 132, 32, base)
    rect(sx - 40, sy + 4, 80, 102, base)
    # Side & bottom wet shading
    rect(sx - 40, sy + 94, 80, 12, shade)
    rect(sx - 66, sy + 32, 26, 8, shade)
    rect(sx + 40, sy + 32, 26, 8, shade)
    # Collar cutout
    rect(sx - 15, sy + 4, 30, 10, trim)
    rect(sx - 11, sy + 4, 22, 6, 0x263244)

    # Verdict-specific details on shirt
    if verdict == "CLEAN":
        # Sparkles!
        for px, py, ph in ((-26, 28, 0.0), (24, 46, 1.5), (-12, 74, 3.0), (32, 20, 4.2)):
            pulse = 1 if math.sin(t() * 8.0 + ph) > 0 else 0
            r = 4 + pulse * 2
            rect(sx + px - r, sy + py - 1, r * 2 + 1, 3, 0xfff580)
            rect(sx + px - 1, sy + py - r, 3, r * 2 + 1, 0xfff580)
    elif verdict == "SORTA CLEAN":
        rect(sx - 24, sy + 42, 16, 12, 0x8e939c)
        rect(sx + 10, sy + 66, 20, 14, 0x8e939c)
    elif verdict == "DIRTY":
        # Mud blotches & green stink marks
        rect(sx - 26, sy + 34, 24, 18, 0x5c3a1d)
        rect(sx + 6, sy + 52, 28, 22, 0x4d3017)
        rect(sx - 18, sy + 76, 18, 14, 0x6b4524)
        rect(sx - 48, sy + 16, 14, 12, 0x5c3a1d)
        rect(sx + 20, sy + 20, 10, 10, 0x73e84d)
    elif verdict == "STAINED":
        # Neon cyan/magenta detergent bleach blotches & foam
        rect(sx - 28, sy + 26, 26, 24, 0x3ef0ff)
        rect(sx + 4, sy + 48, 30, 26, 0xff5ce0)
        rect(sx - 20, sy + 68, 22, 18, 0x99ff7a)
        rect(sx - 54, sy + 14, 18, 16, 0x3ef0ff)
        rect(sx + 38, sy + 14, 16, 14, 0xff5ce0)

    # Crisp verdict banner across chest
    pts, col, sub = VERDICT_INFO[verdict]
    rect(46, 152, 228, 52, 0xd80b101c)
    rect(46, 152, 228, 2, col)
    rect(46, 202, 228, 2, col)
    ctext(f"{verdict}!  +{pts} PTS", 160, col, small=False)
    ctext(f"USED {g.scoops} SCOOP(S)  |  NEEDED {g.target}", 177, 0xe8eff8, small=True)
    ctext(sub, 189, 0xa8b8cc, small=True)

def draw_hud():
    # Top bar
    rect(0, 0, 320, 24, 0xb00c1220)
    rect(0, 24, 320, 1, 0x384d6e)
    stext(f"LOAD {g.load_idx + 1}/5", 8, 6, 0x8ad4ff, small=False)
    stext(f"SCORE {g.score}", 118, 6, 0xfff08a, small=False)

    # Scoop pips top-right
    stext("SCOOPS:", 212, 8, 0xd6e4f5, small=True)
    for i in range(4):
        px = 246 + i * 16
        filled = i < g.scoops
        col = 0x56c8ff if filled else 0x263246
        if filled and i >= 3:
            col = 0xff6b8b
        rect(px, 6, 12, 12, 0x0a0e18)
        rect(px + 1, 7, 10, 10, col)
    if g.scoops > 4:
        stext(f"+{g.scoops - 4}", 308, 8, 0xff6b8b, small=True)

    if g.state == "intro":
        rect(82, 98, 156, 36, 0xc80a0f1c)
        rect(82, 98, 156, 2, 0x56c8ff)
        ctext(f"LOAD {g.load_idx + 1} OF 5", 104, 0xffffff, small=False)
        mname = "FRONT-LOAD" if g.mtype == "front" else "TOP-LOAD"
        ctext(f"{mname} WASHER", 120, 0x8ad4ff, small=True)

    if g.state == "play":
        mx = mouse_x()
        my = mouse_y()
        hover_tub = point_in_rect(mx, my, 198, 72, 112, 120)
        hover_washer = point_in_rect(mx, my, 24, 34, 168, 178)
        hover_wash_btn = point_in_rect(mx, my, 206, 204, 104, 28)

        # World-anchored crisp prompts
        if not g.has_scoop:
            prompt_col = 0xfff282 if hover_tub else 0xaee4ff
            ctext("CLICK TUB TO SCOOP", 34, prompt_col, small=True)
            stext("SOAP TUB", 232, 62, 0xffffff if hover_tub else 0x8ad4ff, small=True)
        else:
            prompt_col = 0x7eff9f if hover_washer else 0xffffff
            ctext("CLICK WASHER TO POUR!", 34, prompt_col, small=True)
            stext("POUR HERE!", 86, 48, 0x7eff9f if hover_washer else 0xd8f4ff, small=True)

        # Bottom control hint bar
        rect(0, 224, 202, 16, 0xa80c1220)
        stext("CLICK: SCOOP/POUR | SPACE: WASH", 6, 228, 0xc4d4e8, small=True)

        # DONE / WASH button
        btn_bg = 0x2ec46d if (g.scoops > 0 and hover_wash_btn) else (0x1fa356 if g.scoops > 0 else 0x3b485e)
        if hover_wash_btn and g.scoops == 0:
            btn_bg = 0x4f607d
        rect(206, 204, 104, 28, 0x090d16)
        rect(208, 206, 100, 24, btn_bg)
        rect(208, 206, 100, 3, 0x8ef5b4 if g.scoops > 0 else 0x6e809e)
        stext("DONE / WASH", 218, 211, 0xffffff, small=False)
        stext("[SPACE]", 244, 222, 0xd8ffe6 if g.scoops > 0 else 0xaab8cc, small=True)

        # Floating popups
        for ft in g.floats:
            stext(ft.txt, ft.x - len(ft.txt) * 2, ft.y, ft.col, small=True)

        draw_scooper_cursor(mx, my)

    if g.state == "wash":
        ctext("SCRUB-A-DUB-DUB...", 34, 0x8ad4ff, small=False)

    if g.state == "verdict":
        draw_wet_shirt_splat()
        if g.phase_t >= 0.65:
            ctext("CLICK OR SPACE FOR NEXT LOAD", 224, 0xd8e4f5, small=True)

def draw_title():
    rect(0, 0, 320, 240, 0x48080e1a)
    rect(26, 22, 268, 196, 0xc40c1322)
    rect(26, 22, 268, 3, 0x56c8ff)
    rect(26, 215, 268, 3, 0x56c8ff)

    ctext("LAUNDRY", 36, 0xffffff, small=False)
    ctext("JUDGE THE LOAD. SCOOP THE SOAP.", 56, 0x8ad4ff, small=True)

    # Scoop Guide Card
    rect(42, 74, 236, 62, 0xb0152036)
    ctext("DETERGENT GUIDE (5 LOADS):", 80, 0xfff08a, small=True)
    ctext("1 SCOOP  = SMALL & CLEAN", 96, 0x8ef5a8, small=True)
    ctext("2 SCOOPS = MEDIUM / SMALL+DIRTY / FULL+CLEAN", 108, 0xaee4ff, small=True)
    ctext("3 SCOOPS = STUFFED FULL & MUDDY!", 120, 0xff9e7a, small=True)

    ctext("MOUSE: SCOOP FROM TUB -> POUR IN WASHER", 148, 0xdce8f7, small=True)
    ctext("SPACE / CLICK BUTTON: DONE & WASH", 160, 0xdce8f7, small=True)

    if g.best > 0:
        ctext(f"BEST SCORE: {g.best}", 176, 0xfff08a, small=True)

    if int(t() * 2.5) % 2 == 0:
        ctext("CLICK OR PRESS SPACE TO START", 196, 0x56e896, small=False)

def draw_over():
    rect(0, 0, 320, 240, 0x88080c16)
    rect(34, 24, 252, 172, 0xd80e1628)
    rect(34, 24, 252, 3, 0xfff08a)
    rect(34, 193, 252, 3, 0xfff08a)

    ctext("SHIFT COMPLETE!", 36, 0xfff08a, small=False)
    ctext(f"FINAL SCORE: {g.score}", 58, 0xffffff, small=False)
    ctext(f"BEST SCORE: {g.best}", 76, 0x8ad4ff, small=True)

    grade = "SUDS DISASTER"
    gcol = 0xff7070
    if g.score >= 5520:
        grade = "MASTER LAUNDERER!"
        gcol = 0x56f092
    elif g.score >= 3600:
        grade = "SOAP SAVANT"
        gcol = 0x62d4ff
    elif g.score >= 1680:
        grade = "DAMP AMATEUR"
        gcol = 0xf5c856
    ctext(grade, 94, gcol, small=False)

    rect(56, 114, 208, 44, 0xb0172238)
    ctext(f"CLEAN: {g.clean_count}   SORTA: {g.sorta_count}", 122, 0x8ef5a8, small=True)
    ctext(f"DIRTY: {g.dirty_count}   STAINED: {g.stained_count}", 138, 0xff9a8a, small=True)

    if not challenge_mode():
        ctext("PRESS SPACE / R OR CLICK TO REPLAY", 172, 0xffffff, small=True)

def _draw():
    cls(0x1f2838)
    draw_scene_3d()

    if g.state == "title":
        draw_title()
    elif g.state == "verb":
        ui_verb_flash("SORT IT!", "SCOOP THE RIGHT AMOUNT OF SOAP", g.verb_t / 0.9)
    elif g.state == "over":
        draw_over()
    else:
        draw_hud()
