# MOTION SENSOR
# You ARE the bathroom faucet motion sensor! Operate 5 sinks at once.
#   Keys 1-5 or Click any sink: Toggle water valve ON / OFF
# Turn water ON when hands appear and OFF when they leave (mind the lag!).
# Lose if cumulative wasted time (dry waiting + empty running) fills the meter.
import math

NUM_SINKS = 5
MAX_WASTE = 12.0

# Valve activation / deactivation lag parameters
ON_DELAY = 0.22
OFF_DELAY = 0.24
RAMP_UP = 4.6
RAMP_DOWN = 4.2
FLOW_ACTIVE = 0.45

# Station layout (5 stations across 320px)
SINK_W = 56
SINK_GAP = 5
SINK_X0 = 10

SKIN_TONES = [
    (0xf6d0b1, 0xd9a884),
    (0xe6b18a, 0xc48b64),
    (0xc98b5b, 0xa3693e),
    (0x8d5530, 0x6b3d1e),
    (0xf2c2a2, 0xd19877),
]

SLEEVE_COLS = [
    0x3b82f6, 0xe11d48, 0x10b981, 0xf59e0b, 0x8b5cf6, 0x06b6d4, 0xec4899, 0x64748b
]


class Obj:
    pass


g = Obj()
g.best_score = 0
g.best_time = 0.0
g.best_washed = 0


def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def rrange(a, b):
    return a + rnd(b - a)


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
    text(s, int(x) + 1, int(y) + 1, 0x0b1018, small=small)
    text(s, int(x), int(y), col, small=small)


def center_text(s, y, col, small=False):
    shadow_text(s, center_x(s, small), y, col, small=small)


def draw_border(x, y, w, h, col):
    rect(int(x), int(y), int(w), 1, col)
    rect(int(x), int(y + h - 1), int(w), 1, col)
    rect(int(x), int(y), 1, int(h), col)
    rect(int(x + w - 1), int(y), 1, int(h), col)


def draw_disc(cx, cy, r, col):
    r = int(r)
    cx = int(cx)
    cy = int(cy)
    r2 = r * r
    for dy in range(-r, r + 1):
        dx = int(math.sqrt(max(0, r2 - dy * dy)))
        rect(cx - dx, cy + dy, dx * 2 + 1, 1, col)


def draw_oval(cx, cy, rx, ry, col):
    rx = max(1, int(rx))
    ry = max(1, int(ry))
    cx = int(cx)
    cy = int(cy)
    for dy in range(-ry, ry + 1):
        ny = float(dy) / float(ry)
        dx = int(rx * math.sqrt(max(0.0, 1.0 - ny * ny)))
        rect(cx - dx, cy + dy, dx * 2 + 1, 1, col)


def sink_x(idx):
    return SINK_X0 + idx * (SINK_W + SINK_GAP)


# ============================================================================
# STATION & GAME LOGIC
# ============================================================================

def make_station(idx):
    st = Obj()
    st.idx = idx
    st.cmd_on = False       # Player's commanded valve state
    st.valve_open = False   # Physical solenoid state after lag
    st.lag_t = 0.0          # Remaining lag countdown
    st.flow = 0.0           # Actual water flow 0.0 .. 1.0
    st.was_running = False

    # Hand state: "idle", "enter", "washing", "exit"
    st.hstate = "idle"
    st.htimer = rrange(1.0, 3.2)
    st.stay_dur = 2.5
    st.enter_prog = 0.0     # 0 = off bottom, 1 = fully under faucet
    st.wash_good = 0.0
    st.wait_bad = 0.0
    st.revisit = False      # Occasional quick return wave!
    st.pending_revisit = False
    st.skin = SKIN_TONES[rint(len(SKIN_TONES))]
    st.sleeve = SLEEVE_COLS[rint(len(SLEEVE_COLS))]
    st.annoy_cd = 0.0
    st.waste_flash = 0.0
    st.phase = rnd(6.28)
    return st


def setup_stations():
    g.sinks = [make_station(i) for i in range(NUM_SINKS)]
    # Stagger first arrival quickly so action begins immediately!
    first = rint(NUM_SINKS)
    g.sinks[first].htimer = 0.45
    second = (first + 1 + rint(NUM_SINKS - 1)) % NUM_SINKS
    g.sinks[second].htimer = 1.65


def _init():
    stop_sounds()
    g.state = "title"
    g.survived = 0.0
    g.washed = 0
    g.score = 0
    g.waste = 0.0
    g.dry_waste = 0.0
    g.empty_waste = 0.0
    g.over_t = 0.0
    g.shake = 0.0
    g.popups = []
    g.hover_sink = -1
    setup_stations()


def start_game():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "play"
    g.survived = 0.0
    g.washed = 0
    g.score = 0
    g.waste = 0.0
    g.dry_waste = 0.0
    g.empty_waste = 0.0
    g.over_t = 0.0
    g.shake = 0.0
    g.popups = []
    setup_stations()
    sfx("start", 0.80)


def add_popup(msg, x, y, col, life=0.85):
    g.popups.append([msg, float(x), float(y), col, 0.0, life])


def toggle_sink(idx):
    if idx < 0 or idx >= NUM_SINKS:
        return
    st = g.sinks[idx]
    st.cmd_on = not st.cmd_on
    if st.cmd_on:
        st.lag_t = ON_DELAY
        sfx("valve_on", 0.65)
    else:
        st.lag_t = OFF_DELAY
        sfx("valve_off", 0.60)


def count_busy_sinks():
    n = 0
    for st in g.sinks:
        if st.hstate != "idle":
            n += 1
    return n


def spawn_hands(st, is_revisit=False):
    st.hstate = "enter"
    st.enter_prog = 0.0
    st.wash_good = 0.0
    st.wait_bad = 0.0
    st.annoy_cd = 0.35
    if not is_revisit:
        st.skin = SKIN_TONES[rint(len(SKIN_TONES))]
        st.sleeve = SLEEVE_COLS[rint(len(SLEEVE_COLS))]
    # Difficulty scales smoothly with survived time
    diff = clamp(g.survived / 55.0, 0.0, 1.0)
    if is_revisit:
        st.stay_dur = rrange(1.2, 2.0)
        st.revisit = False
    else:
        lo = 2.6 - diff * 1.15
        hi = 4.6 - diff * 1.60
        st.stay_dur = rrange(lo, hi)
        # 22% chance (rising to 35%) of a classic quick revisit right after leaving!
        st.revisit = (rnd(1.0) < (0.20 + diff * 0.16))
    st.htimer = st.stay_dur


def update_station(st, d, demo_mode=False):
    # 1. Update valve lag & physical water flow
    if st.valve_open != st.cmd_on:
        st.lag_t -= d
        if st.lag_t <= 0.0:
            st.lag_t = 0.0
            st.valve_open = st.cmd_on

    if st.valve_open:
        st.flow = min(1.0, st.flow + d * RAMP_UP)
    else:
        st.flow = max(0.0, st.flow - d * RAMP_DOWN)

    running = (st.flow >= FLOW_ACTIVE)
    if running and not st.was_running and not demo_mode:
        sfx("splash", 0.35)
    st.was_running = running

    # 2. Update hands state machine
    cx = sink_x(st.idx) + SINK_W // 2
    diff = clamp(g.survived / 55.0, 0.0, 1.0)
    max_busy = 2 if g.survived < 12.0 else (3 if g.survived < 30.0 else 4)

    if st.hstate == "idle":
        st.enter_prog = 0.0
        st.htimer -= d
        if st.htimer <= 0.0:
            if st.pending_revisit:
                st.pending_revisit = False
                spawn_hands(st, True)
            elif count_busy_sinks() < max_busy or count_busy_sinks() == 0:
                spawn_hands(st, False)
            else:
                st.htimer = rrange(0.5, 1.2)
    elif st.hstate == "enter":
        st.enter_prog += d / 0.36
        if st.enter_prog >= 1.0:
            st.enter_prog = 1.0
            st.hstate = "washing"
    elif st.hstate == "washing":
        st.htimer -= d
        if running:
            st.wash_good += d
        else:
            st.wait_bad += d
        if st.htimer <= 0.0:
            # Evaluate satisfaction!
            if not demo_mode:
                if st.wash_good >= max(0.75, st.stay_dur * 0.50):
                    g.washed += 1
                    sfx("happy", 0.62)
                    add_popup("+100", cx, 96, 0x62f29c, 0.85)
                else:
                    add_popup("GRR!", cx, 96, 0xff6b7a, 0.75)
            st.hstate = "exit"
    elif st.hstate == "exit":
        st.enter_prog -= d / 0.30
        if st.enter_prog <= 0.0:
            st.enter_prog = 0.0
            if st.revisit:
                # Brief pull-out then immediately pop back under sensor!
                st.hstate = "idle"
                st.htimer = rrange(0.45, 0.85)
                st.revisit = False
                # Keep same skin/sleeve by tagging revisit on next spawn via small trick
                st.pending_revisit = True
            else:
                st.hstate = "idle"
                lo = 2.4 - diff * 1.25
                hi = 5.4 - diff * 2.40
                st.htimer = rrange(max(0.75, lo), max(1.6, hi))

    # Demo AI on title screen
    if demo_mode:
        want = (st.hstate in ("enter", "washing"))
        if st.cmd_on != want:
            st.cmd_on = want
            st.lag_t = ON_DELAY if want else OFF_DELAY
        return

    # 3. Waste calculation (strictly during washing without water, or idle with water running)
    st.waste_flash = max(0.0, st.waste_flash - d * 3.0)
    st.annoy_cd = max(0.0, st.annoy_cd - d)

    if st.hstate == "washing" and not running:
        g.waste += d
        g.dry_waste += d
        st.waste_flash = 1.0
        if st.annoy_cd <= 0.0:
            st.annoy_cd = 0.85
            sfx("annoy", 0.36)
    elif st.hstate == "idle" and running:
        g.waste += d
        g.empty_waste += d
        st.waste_flash = 1.0


def finish_run():
    g.state = "over"
    g.over_t = t()
    g.shake = 0.7
    g.score = int(g.survived * 20.0) + g.washed * 100
    if g.score > g.best_score:
        g.best_score = g.score
    if g.survived > g.best_time:
        g.best_time = g.survived
    if g.washed > g.best_washed:
        g.best_washed = g.washed
    sfx("gameover", 0.84)
    if challenge_mode():
        challenge_submit(g.score, str(g.washed) + " WASHED " + fmt_time(g.survived) + "s")


def _update():
    d = min(dt(), 0.05)
    g.shake = max(0.0, g.shake - d * 2.5)

    alive = []
    for p in g.popups:
        p[4] += d
        p[2] -= d * 22.0
        if p[4] < p[5]:
            alive.append(p)
    g.popups = alive

    if g.state == "title":
        for st in g.sinks:
            update_station(st, d, True)
        if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
            start_game()
        return

    if g.state == "over":
        if not challenge_mode() and t() - g.over_t > 0.55:
            if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
                start_game()
        return

    # Playing
    g.survived += d

    # Input: Keys 1-5
    for i in range(NUM_SINKS):
        if keyp(str(i + 1)):
            toggle_sink(i)

    # Input: Mouse hover & click on sink columns
    mx = mouse_x()
    my = mouse_y()
    g.hover_sink = -1
    if 32 <= my < 224:
        for i in range(NUM_SINKS):
            sx = sink_x(i)
            if sx - 2 <= mx <= sx + SINK_W + 2:
                g.hover_sink = i
                break

    if mouse_btnp(0) and g.hover_sink >= 0:
        toggle_sink(g.hover_sink)

    # Update all 5 stations
    for st in g.sinks:
        update_station(st, d, False)

    # Live score
    g.score = int(g.survived * 20.0) + g.washed * 100

    # Check fail threshold
    if g.waste >= MAX_WASTE:
        g.waste = MAX_WASTE
        finish_run()


# ============================================================================
# TOP-DOWN RESTROOM & SINK RENDERING
# ============================================================================

def draw_hands(st, cx, now):
    if st.enter_prog <= 0.01:
        return
    skin_hi, skin_sh = st.skin
    sleeve = st.sleeve

    # Vertical slide from floor (y=232) up into basin (y=124)
    p = st.enter_prog
    # Smooth ease-out
    ep = 1.0 - (1.0 - p) * (1.0 - p)
    base_y = int(234 - ep * 108)

    running = (st.flow >= FLOW_ACTIVE)
    washing = (st.hstate == "washing")

    if washing and running:
        # Happy scrubbing motion!
        rub = math.sin(now * 16.0 + st.phase)
        lx = cx - 8 + int(rub * 2.5)
        rx = cx + 8 - int(rub * 2.5)
        ly = base_y + int(math.cos(now * 16.0 + st.phase) * 2.0)
        ry = base_y - int(math.cos(now * 16.0 + st.phase) * 2.0)
    elif washing and not running:
        # Frantic impatient waving side-to-side under dry sensor!
        wave = int(math.sin(now * 22.0 + st.phase) * 7.0)
        lx = cx - 9 + wave
        rx = cx + 9 + wave
        ly = base_y
        ry = base_y
    else:
        lx = cx - 9
        rx = cx + 9
        ly = base_y
        ry = base_y

    # Arms / Sleeves reaching off bottom edge
    for hx, hy in ((lx, ly), (rx, ry)):
        # Shirt sleeve
        rect(hx - 6, hy + 18, 12, 90, sleeve)
        rect(hx - 5, hy + 18, 3, 90, 0x22ffffff)
        rect(hx - 6, hy + 17, 12, 2, 0xffffff)
        # Wrist
        rect(hx - 4, hy + 7, 8, 11, skin_sh)
        rect(hx - 3, hy + 7, 6, 11, skin_hi)
        # Palm
        draw_oval(hx, hy, 6, 8, skin_sh)
        draw_oval(hx, hy - 1, 5, 7, skin_hi)
        # Fingers pointing up toward faucet
        for fx in (-4, -1, 2):
            rect(hx + fx, hy - 12, 2, 7, skin_hi)

    # Soapy bubbles when happily washing!
    if washing and running:
        for b in range(5):
            ang = now * 5.0 + b * 1.25 + st.phase
            bx = cx + int(math.cos(ang) * (6 + (b % 3) * 3))
            by = base_y - 4 + int(math.sin(ang * 1.3) * 6)
            draw_disc(bx, by, 3 if (b % 2 == 0) else 2, 0xe8fbff)
            rect(bx - 1, by - 1, 1, 1, 0xffffff)

    # Impatient dry warning above hands
    if washing and not running:
        blink = (int(now * 8.0) % 2) == 0
        if blink:
            shadow_text("?", cx - 3, base_y - 26, 0xff4c5c)


def draw_sink(st, now):
    x0 = sink_x(st.idx)
    cx = x0 + SINK_W // 2
    running = (st.flow >= FLOW_ACTIVE)
    lagging = (st.valve_open != st.cmd_on)
    hov = (g.state == "play" and g.hover_sink == st.idx)

    # Bay highlight / waste alert frame on countertop
    bay_bg = 0x576273 if hov else 0x4b5563
    rect(x0, 42, SINK_W, 134, bay_bg)
    if st.waste_flash > 0.1 and g.state == "play":
        bcol = 0xff4c5c if (int(now * 10.0) % 2 == 0) else 0xffa042
        draw_border(x0, 42, SINK_W, 134, bcol)
        draw_border(x0 + 1, 43, SINK_W - 2, 132, bcol)
    else:
        draw_border(x0, 42, SINK_W, 134, 0x7a889c if hov else 0x363e4a)

    # Key number button at top of station: 1..5
    btn_bg = 0x136a8a if st.cmd_on else 0x1f2836
    btn_bd = 0xffd258 if lagging else (0x5eead4 if st.cmd_on else 0x526175)
    rect(x0 + 8, 45, SINK_W - 16, 13, btn_bg)
    draw_border(x0 + 8, 45, SINK_W - 16, 13, btn_bd)
    lbl = str(st.idx + 1) + ": " + ("ON" if st.cmd_on else "OFF")
    text(lbl, x0 + 16, 49, 0xffffff if st.cmd_on else 0xb4c2d4, small=True)

    # Porcelain sink basin (oval)
    draw_oval(cx, 120, 23, 38, 0x9aa6b5)
    draw_oval(cx, 120, 21, 35, 0xf2f7fc)
    draw_oval(cx, 121, 18, 30, 0xdce6f0)
    draw_oval(cx, 122, 15, 25, 0xcbd8e6)

    # Chrome drain grate
    draw_disc(cx, 114, 5, 0x738294)
    draw_disc(cx, 114, 3, 0x333c48)
    rect(cx - 3, 114, 7, 1, 0x9aa8ba)
    rect(cx, 111, 1, 7, 0x9aa8ba)

    # Water ripples & pool in basin proportional to st.flow
    if st.flow > 0.05:
        rr = int(4 + st.flow * 11)
        pulse = int((now * 28.0 + st.idx * 7) % 10)
        draw_oval(cx, 114, rr, int(rr * 1.15), 0x67e8f9)
        draw_oval(cx, 114, max(2, rr - 4), max(2, int((rr - 4) * 1.15)), 0x22d3ee)
        # Expanding splash ring
        ring_r = 4 + pulse
        if ring_r < 17:
            draw_border(cx - ring_r, 114 - ring_r, ring_r * 2, ring_r * 2, 0xcffafe)

    # Top-down chrome faucet deck + spout overlapping top of basin
    rect(cx - 12, 61, 24, 10, 0x94a3b8)
    rect(cx - 10, 62, 20, 8, 0xdbe5f0)
    rect(cx - 8, 63, 16, 2, 0xffffff)
    # Spout extending down over basin
    rect(cx - 4, 68, 8, 22, 0x8a99ad)
    rect(cx - 3, 68, 6, 21, 0xdce6f2)
    rect(cx - 1, 69, 2, 18, 0xffffff)
    draw_disc(cx, 89, 3, 0x64748b)

    # Motion sensor LED indicator on faucet base!
    if lagging:
        led_c = 0xffd258 if (int(now * 14.0) % 2 == 0) else 0xb87414
    elif running:
        led_c = 0x38f29c
    else:
        led_c = 0xe11d48
    rect(cx - 2, 64, 4, 4, 0x141b24)
    rect(cx - 1, 65, 2, 2, led_c)

    # Flowing water stream from spout down to drain
    if st.flow > 0.08:
        sw = max(2, int(st.flow * 6.0))
        sh = int(24 * min(1.0, st.flow * 1.4))
        wob = int(math.sin(now * 32.0 + st.idx) * 1.2)
        rect(cx - sw // 2 + wob, 89, sw, sh, 0x38bdf8)
        rect(cx - max(1, sw // 4) + wob, 89, max(1, sw // 2), sh, 0xe0f7ff)

    # Hands sliding in/out over the basin!
    draw_hands(st, cx, now)

    # Station bottom status tag (on front lip of countertop)
    tag_y = 165
    if lagging:
        tag = "LAG..."
        tcol = 0xffd258
    elif st.hstate == "washing" and not running:
        tag = "DRY!"
        tcol = 0xff5a66
    elif st.hstate == "idle" and running:
        tag = "WASTE!"
        tcol = 0xff9a44
    elif st.hstate == "washing" and running:
        tag = "WASHING"
        tcol = 0x52eb94
    elif st.hstate == "enter":
        tag = "INCOMING"
        tcol = 0x7dd3fc
    elif st.hstate == "exit":
        tag = "LEAVING"
        tcol = 0xfde047
    else:
        tag = "READY"
        tcol = 0x94a3b8
    rect(x0 + 4, tag_y - 1, SINK_W - 8, 9, 0x161f2b)
    tx = cx - len(tag) * 2
    text(tag, tx, tag_y + 1, tcol, small=True)


def draw_hud():
    now = t()
    rect(0, 0, 320, 24, 0x111824)
    rect(0, 24, 320, 1, 0x33445c)

    # Left: Time & Washed count
    shadow_text(fmt_time(g.survived) + "s", 6, 5, 0x7dd3fc)
    shadow_text("OK:" + str(g.washed), 56, 5, 0x62f29c)

    # Center: WASTE METER
    bx = 108
    bw = 122
    frac = clamp(g.waste / MAX_WASTE, 0.0, 1.0)
    rect(bx, 5, bw, 13, 0x1f2937)
    draw_border(bx, 5, bw, 13, 0xff4c5c if frac > 0.72 else 0x50617a)
    if frac > 0.0:
        fcol = 0xff4c5c if frac > 0.72 else (0xffb84d if frac > 0.42 else 0x45cc88)
        if frac > 0.80 and (int(now * 8.0) % 2 == 0):
            fcol = 0xffdf48
        rect(bx + 1, 6, int((bw - 2) * frac), 11, fcol)
    w_lbl = "WASTE " + fmt_time(g.waste) + "/" + str(int(MAX_WASTE)) + "s"
    text(w_lbl, bx + 20, 9, 0xffffff, small=True)

    # Right: Score
    sc = str(g.score)
    shadow_text(sc, 314 - len(sc) * 7, 5, 0xffdf48)


def _draw():
    now = t()
    cls(0x1b2430)

    # Restroom backsplash / mirror wall strip
    rect(0, 25, 320, 15, 0x2a3b52)
    for tx in range(0, 320, 16):
        rect(tx, 25, 1, 15, 0x394f6b)
    rect(0, 39, 320, 3, 0x8a9ab0)

    # Long granite countertop body
    rect(0, 42, 320, 136, 0x434d5c)
    rect(0, 177, 320, 3, 0x262e38)

    # Checkered restroom tile floor below counter
    tile = 16
    for row in range(11, 15):
        y = row * tile + 4
        for col_i in range(20):
            x = col_i * tile
            c = 0x2c3645 if ((row + col_i) % 2 == 0) else 0x222a36
            rect(x, y, tile, tile, c)

    # Draw all 5 sink stations + hands
    for st in g.sinks:
        draw_sink(st, now)

    # Floating popups
    for p in g.popups:
        msg, px, py, col, age, life = p
        shadow_text(msg, int(px - len(msg) * 3.5), int(py), col)

    # Top HUD & bottom bar
    draw_hud()
    rect(0, 224, 320, 16, 0x111824)
    rect(0, 224, 320, 1, 0x304057)
    text("KEYS 1-5 OR CLICK SINKS TO TOGGLE WATER - MIND VALVE LAG!", 32, 230, 0x9fb8d4, small=True)

    # Title overlay
    if g.state == "title":
        rect(0, 0, 320, 240, 0x980a101a)
        rect(26, 36, 268, 162, 0xec121b2b)
        rect(26, 36, 268, 3, 0x38bdf8)
        rect(26, 196, 268, 2, 0x2c4260)

        center_text("ENDURANCE SINK OPERATOR", 46, 0x38bdf8)
        center_text("MOTION SENSOR", 66, 0xffdf48)
        center_text("TURN WATER ON FOR HANDS,", 90, 0xffffff)
        center_text("TURN IT OFF WHEN THEY LEAVE!", 104, 0xc8daf0)
        center_text("KEYS 1-5 OR CLICK EACH SINK", 124, 0x7dd3fc, small=True)
        center_text("WATCH OUT FOR VALVE LAG!", 136, 0xffb84d, small=True)
        pulse = (int(now * 3.0) % 2) == 0
        center_text("CLICK OR PRESS SPACE TO START", 156, 0x62f29c if pulse else 0x36b86e)
        if g.best_score > 0:
            center_text("BEST: " + str(g.best_score) + " (" + str(g.best_washed) + " WASHED)", 176, 0xffdf48)
        return

    # Game Over overlay
    if g.state == "over":
        rect(0, 0, 320, 240, 0xa40a0f18)
        rect(30, 36, 260, 162, 0xee121b2b)
        rect(30, 36, 260, 3, 0xff5a68)
        rect(30, 196, 260, 2, 0x2c4260)

        center_text("SENSOR MALFUNCTION!", 48, 0xff6b7a)
        center_text("SURVIVED: " + fmt_time(g.survived) + "s", 74, 0x7dd3fc)
        center_text("SATISFIED WASHERS: " + str(g.washed), 92, 0x62f29c)
        center_text("DRY WAIT: " + fmt_time(g.dry_waste) + "s   EMPTY RUN: " + fmt_time(g.empty_waste) + "s", 112, 0xffb84d, small=True)
        center_text("FINAL SCORE: " + str(g.score), 130, 0xffdf48)

        if not challenge_mode():
            pulse = (int(now * 3.0) % 2) == 0
            center_text("CLICK OR SPACE TO PLAY AGAIN", 164, 0x62f29c if pulse else 0x36b86e)
