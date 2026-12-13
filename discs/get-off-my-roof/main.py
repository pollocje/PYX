# EASY LADDER
# Survive a physics ladder descent from the roof!
#   Controls: Q/W = Left/Right Hand, O/P = Left/Right Foot (pace & balance!)
import math
from pyx_ui import ui_verb_flash
from pyx_score import fmt_detail

TIME_LIMIT = 55.0
ROOF_Y = 66
GROUND_Y = 214
NUM_RUNGS = 10
RUNG_TOP = 70.0
RUNG_STEP = 14.2
REACH_DUR = 0.22
PACE_WINDOW = 0.34

# Yard zones across the house facade (center x positions)
YARD_SLOTS = [76, 160, 244]
PAD_W = 58

# Clickable QWOP limb buttons on right HUD during Phase 2
LIMB_BTNS = {
    "lh": (244, 72, 32, 30),
    "rh": (280, 72, 32, 30),
    "lf": (244, 114, 32, 30),
    "rf": (280, 114, 32, 30),
}


class Obj:
    pass


g = Obj()
g.best_score = 0
g.best_time = 999.0


# ============================================================================
# HELPERS & 2D PIXEL ART PRIMITIVES
# ============================================================================

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def lerp(a, b, k):
    return a + (b - a) * k


def rint(n):
    if n <= 1:
        return 0
    v = int(rnd(n))
    return n - 1 if v >= n else v


def pt_in(mx, my, x, y, w, h):
    return mx >= x and mx < x + w and my >= y and my < y + h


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


def rung_y(r):
    return RUNG_TOP + r * RUNG_STEP


def add_popup(msg, sx, sy, col, life=0.95):
    g.popups.append([msg, float(sx), float(sy), col, 0.0, life])


def add_sparks(sx, sy, col, count=10):
    for _ in range(count):
        ang = rnd(6.283)
        spd = 25.0 + rnd(75.0)
        g.sparks.append([
            float(sx), float(sy),
            math.cos(ang) * spd, math.sin(ang) * spd - 30.0,
            col, 0.0, 0.25 + rnd(0.30),
        ])


# ============================================================================
# STATE & PHYSICS
# ============================================================================

def reset_run():
    g.elapsed = 0.0
    g.phase = "climb"    # "climb" -> "falling"
    g.safe_slot = 1
    g.safe_x = float(YARD_SLOTS[g.safe_slot])

    # Assign funny obstacles to the two non-safe slots
    obs_kinds = ["bush", "trash", "pool"]
    g.obstacles = []
    oi = 0
    for idx in range(3):
        if idx != g.safe_slot:
            g.obstacles.append((float(YARD_SLOTS[idx]), obs_kinds[(oi + g.safe_slot) % 3]))
            oi += 1

    # Start player away from the safe pad so Phase 1 always requires walking
    start_choices = [x for idx, x in enumerate(YARD_SLOTS) if idx != g.safe_slot]
    g.roof_x = float(start_choices[0])
    g.roof_vx = 0.0
    g.walk_t = 0.0
    g.step_cd = 0.0
    g.bounce_t = 0.0
    g.bounce_x = 0.0

    # Hook transition & camera centering
    g.hook_t = 0.0
    g.ladder_x = 160.0
    g.cam_ox = 0.0
    g.hook_bonus = 0
    g.base_wobble = 1.0

    # Phase 2: QWOP ladder climber state
    # Each limb: [rung, prev_rung, reach_t]
    g.limbs = {
        "lh": [0, 0, 0.0],
        "rh": [0, 0, 0.0],
        "lf": [2, 2, 0.0],
        "rf": [2, 2, 0.0],
    }
    g.tilt = 0.0          # degrees (-44..+44)
    g.ang_vel = 0.0
    g.ladder_sway = 0.0
    g.grip = 100.0        # 0..100
    g.rush = 0.0          # 0..100 spam/momentum heat
    g.last_step_t = -1.0
    g.last_group = ""     # "hand" or "foot"
    g.same_group_streak = 0
    g.slip_limb = ""
    g.slip_t = 0.0
    g.fail_cause = ""     # "spam", "tilt", "stretch", "grip"
    g.rungs_cleared = 0   # 0..10
    g.creak_cd = 0.0
    g.prev_keys = {"q": False, "w": False, "o": False, "p": False}

    # Falling ragdoll state
    g.fall_t = 0.0
    g.fall_x = 160.0
    g.fall_y = 120.0
    g.fall_vx = 0.0
    g.fall_vy = 0.0
    g.fall_ang = 0.0
    g.fall_vang = 0.0
    g.hit_ground = False

    g.score = 0
    g.rung_pts = 0
    g.clear_bonus = 0
    g.speed_bonus = 0
    g.shake = 0.0
    g.flash_col = 0
    g.flash_t = 0.0
    g.won = False
    g.over_t = 0.0
    g.popups = []
    g.sparks = []


def _init():
    stop_sounds()
    g.state = "title"
    g.verb_t = 0.0
    reset_run()
    if challenge_mode():
        start_game()
        g.state = "verb"
        g.verb_t = 0.0


def start_game():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "play"
    reset_run()
    g.prev_keys = {"q": key("q"), "w": key("w"), "o": key("o"), "p": key("p")}
    sfx("step", 0.65)


def finish_run(won, reason=""):
    if g.state == "over":
        return
    g.state = "over"
    g.won = won
    g.over_t = t()
    g.end_reason = reason
    g.rung_pts = g.rungs_cleared * 180
    if won:
        g.clear_bonus = 2200
        g.speed_bonus = int(clamp((45.0 - g.elapsed) * 45.0, 0.0, 1850.0))
        g.score = int(clamp(g.rung_pts + g.clear_bonus + g.speed_bonus + g.hook_bonus, 0, 6000))
        if g.score > g.best_score:
            g.best_score = g.score
        if g.elapsed < g.best_time:
            g.best_time = g.elapsed
        g.flash_col = 0x62f29c
        g.flash_t = 0.45
        add_sparks(160, GROUND_Y - 12, 0xffe45c, 16)
        add_sparks(160, GROUND_Y - 12, 0x62f29c, 14)
        sfx("win", 0.92)
        if challenge_mode():
            challenge_submit(g.score, fmt_detail(fmt_time(g.elapsed) + "S"))
    else:
        g.clear_bonus = 0
        g.speed_bonus = 0
        g.score = int(clamp(g.rung_pts + g.hook_bonus, 0, 6000))
        if g.score > g.best_score:
            g.best_score = g.score
        sfx("fail", 0.85)
        if challenge_mode():
            challenge_submit(g.score, fmt_detail("RUNG " + str(g.rungs_cleared) + "/10"))


def try_drop_ladder():
    if g.bounce_t > 0.0:
        return
    # Check if centered inside safe concrete patio pad
    dx = abs(g.roof_x - g.safe_x)
    if dx <= PAD_W * 0.5 - 3.0:
        # Hooked safely!
        g.ladder_x = g.roof_x
        g.phase = "hook"
        g.hook_t = 0.0
        # Centering accuracy gives bonus + steadier ladder
        acc = clamp(1.0 - dx / (PAD_W * 0.5), 0.0, 1.0)
        g.hook_bonus = int(round(acc * 150.0))
        g.base_wobble = lerp(1.45, 0.72, acc)
        g.shake = 0.24
        sfx("drop", 0.88)
        add_sparks(g.ladder_x, ROOF_Y + 2, 0xffe45c, 12)
        if acc >= 0.65:
            add_popup("CLEAN HOOK! +" + str(g.hook_bonus), g.ladder_x, ROOF_Y - 16, 0x62f29c, 0.95)
        else:
            add_popup("LADDER HOOKED!", g.ladder_x, ROOF_Y - 16, 0xffe058, 0.9)
    else:
        # Bounced off yard hazard or unstable spot!
        g.bounce_t = 0.38
        g.bounce_x = g.roof_x
        g.shake = 0.34
        g.flash_col = 0xff5a66
        g.flash_t = 0.16
        sfx("creak", 0.82)
        msg = "DROP ON GREEN PAD!"
        for ox, okind in g.obstacles:
            if abs(g.roof_x - ox) < 34.0:
                if okind == "bush":
                    msg = "OUCH! ROSE BUSH!"
                elif okind == "trash":
                    msg = "CLANG! TRASH CAN!"
                else:
                    msg = "SPLASH! KIDDIE POOL!"
                break
        add_sparks(g.roof_x, GROUND_Y - 14, 0xff7a82, 10)
        add_popup(msg, clamp(g.roof_x, 68, 252), 130, 0xff7a82, 0.95)


def trigger_fall():
    g.phase = "falling"
    g.fall_t = 0.0
    lh = g.limbs["lh"][0]
    rh = g.limbs["rh"][0]
    lf = g.limbs["lf"][0]
    rf = g.limbs["rf"][0]
    avg_r = (lh + rh + lf + rf) * 0.25
    g.fall_x = 160.0 + math.sin(math.radians(g.tilt)) * 20.0
    g.fall_y = rung_y(avg_r)
    g.fall_vx = (1.0 if g.tilt >= 0.0 else -1.0) * (44.0 + abs(g.ang_vel) * 0.45)
    g.fall_vy = -48.0
    g.fall_ang = g.tilt
    g.fall_vang = (1.0 if g.tilt >= 0.0 else -1.0) * 340.0
    g.hit_ground = False
    g.shake = 0.45
    g.flash_col = 0xff5a66
    g.flash_t = 0.26
    sfx("fall", 0.92)
    add_popup("WHOAAA!!", 160, max(42, g.fall_y - 16), 0xff5a66, 1.0)


def step_limb(name):
    limb = g.limbs[name]
    is_hand = (name == "lh" or name == "rh")
    is_left = (name == "lh" or name == "lf")
    side = -1.0 if is_left else 1.0

    # Punish mashing a limb that is already mid-reach!
    if limb[2] > 0.0:
        g.rush = min(100.0, g.rush + 16.0)
        g.grip = max(0.0, g.grip - 6.0)
        g.ang_vel += side * 14.0 * g.base_wobble
        g.shake = max(g.shake, 0.14)
        g.slip_limb = name
        g.slip_t = 0.24
        if g.creak_cd <= 0.0:
            sfx("creak", 0.72)
            g.creak_cd = 0.18
        add_popup("WAIT FOR GRIP!", 160, 42, 0xff8c52, 0.65)
        g.fail_cause = "spam"
        return

    lh = g.limbs["lh"][0]
    rh = g.limbs["rh"][0]
    lf = g.limbs["lf"][0]
    rf = g.limbs["rf"][0]

    # Count how many OTHER limbs are currently off the ladder
    other_moving = 0
    same_pair_moving = False
    pair_name = ("rh" if name == "lh" else "lh") if is_hand else ("rf" if name == "lf" else "lf")
    for lname in ("lh", "rh", "lf", "rf"):
        if lname != name and g.limbs[lname][2] > 0.0:
            other_moving += 1
            if lname == pair_name:
                same_pair_moving = True

    # Track input pacing / spam heat
    dt_step = (g.elapsed - g.last_step_t) if g.last_step_t >= 0.0 else 1.0
    g.last_step_t = g.elapsed
    if dt_step < PACE_WINDOW:
        g.rush = min(100.0, g.rush + (PACE_WINDOW - dt_step) * 115.0 + 10.0)
    else:
        g.rush = min(100.0, g.rush + 6.0)

    # Multi-limb release penalty (violating 3-point contact!)
    if other_moving >= 1:
        g.rush = min(100.0, g.rush + 24.0 * other_moving)
        g.grip = max(0.0, g.grip - (20.0 if same_pair_moving else 13.0) * other_moving)
        jolt = (28.0 if same_pair_moving else 18.0) * g.base_wobble
        g.ang_vel += (side if abs(g.tilt) < 4.0 else (1.0 if g.tilt > 0.0 else -1.0)) * jolt
        g.shake = max(g.shake, 0.24)
        g.slip_limb = name
        g.slip_t = 0.30
        if g.creak_cd <= 0.0:
            sfx("creak", 0.88)
            g.creak_cd = 0.18
        msg = "BOTH " + ("HANDS" if is_hand else "FEET") + " OFF!!" if same_pair_moving else "1 LIMB AT A TIME!"
        add_popup(msg, 160, 40, 0xff4858, 0.75)
        g.fail_cause = "spam"
        # Moving both hands or both feet simultaneously causes a missed rung slip!
        if same_pair_moving:
            add_sparks(160 + side * 14, rung_y(limb[0]), 0xff4858, 8)
            return

    # High rush / spam causes missed rungs & peeling off the ladder!
    if g.rush >= 72.0:
        g.grip = max(0.0, g.grip - 18.0)
        g.ang_vel += (1.0 if g.tilt >= 0.0 else -1.0) * 32.0 * g.base_wobble
        g.shake = max(g.shake, 0.28)
        g.slip_limb = name
        g.slip_t = 0.34
        sfx("creak", 0.92)
        g.creak_cd = 0.18
        add_sparks(160 + side * 14, rung_y(limb[0]), 0xff4858, 10)
        add_popup("TOO FAST! SLIPPED!", 160, 40, 0xff4858, 0.8)
        g.fail_cause = "spam"
        return

    cur = limb[0]
    nxt = cur + 1

    # Anatomical checks (stricter anti-over-extension so you can't spam legs twice!)
    if is_hand:
        other = rh if name == "lh" else lh
        min_foot = min(lf, rf)
        if nxt > min_foot - 1 or nxt > NUM_RUNGS - 2:
            # Too cramped — feet need to move down first!
            g.ang_vel += side * 22.0
            g.grip = max(0.0, g.grip - 11.0)
            g.rush = min(100.0, g.rush + 14.0)
            g.shake = 0.18
            g.slip_limb = name
            g.slip_t = 0.24
            if g.creak_cd <= 0.0:
                sfx("creak", 0.75)
                g.creak_cd = 0.20
            add_popup("MOVE FEET (O/P)!", 160, 42, 0xffa652, 0.75)
            g.fail_cause = "stretch"
            return
        if nxt - other > 1:
            g.ang_vel += side * 30.0
            g.grip = max(0.0, g.grip - 14.0)
            g.rush = min(100.0, g.rush + 16.0)
            g.slip_limb = name
            g.slip_t = 0.26
            if g.creak_cd <= 0.0:
                sfx("creak", 0.82)
                g.creak_cd = 0.20
            add_popup("ALTERNATE HANDS!", 160, 42, 0xff7a82, 0.75)
            g.fail_cause = "tilt"
            return
    else:
        other = rf if name == "lf" else lf
        max_hand = max(lh, rh)
        min_hand = min(lh, rh)
        if nxt > NUM_RUNGS:
            return
        if nxt > max_hand + 3 or nxt > min_hand + 3:
            # Stretched too far — hands MUST climb down before feet can drop further!
            g.ang_vel += side * 26.0
            g.grip = max(0.0, g.grip - 14.0)
            g.rush = min(100.0, g.rush + 18.0)
            g.shake = 0.22
            g.slip_limb = name
            g.slip_t = 0.28
            if g.creak_cd <= 0.0:
                sfx("creak", 0.82)
                g.creak_cd = 0.20
            add_popup("OVER-EXTENDED! Q/W!", 160, 42, 0xffa652, 0.8)
            g.fail_cause = "stretch"
            return
        if nxt - other > 1:
            g.ang_vel += side * 30.0
            g.grip = max(0.0, g.grip - 14.0)
            g.rush = min(100.0, g.rush + 16.0)
            g.slip_limb = name
            g.slip_t = 0.26
            if g.creak_cd <= 0.0:
                sfx("creak", 0.82)
                g.creak_cd = 0.20
            add_popup("ALTERNATE FEET!", 160, 42, 0xff7a82, 0.75)
            g.fail_cause = "tilt"
            return

    # Track consecutive same-group moves (legs-legs-legs without hands)
    grp = "hand" if is_hand else "foot"
    if grp == g.last_group:
        g.same_group_streak += 1
    else:
        g.same_group_streak = 1
        g.last_group = grp

    # Execute step down 1 rung!
    limb[1] = cur
    limb[0] = nxt
    limb[2] = REACH_DUR
    sfx("grab", 0.75)

    # Weight shift physics:
    # Rush amplifies wobble; catching up with the lagging side counter-balances cleanly!
    rush_mult = 1.0 + (g.rush / 100.0) * 1.45
    other_r = (rh if name == "lh" else lh) if is_hand else (rf if name == "lf" else lf)
    if cur < other_r:
        # Catching up — counteracts lean! (left limb pulls right? No: left limb catching up stabilizes right lean)
        g.ang_vel *= 0.62
        g.ang_vel += (-15.0 if is_left else 15.0)
        # Clean, calm catch-up rewards careful climbing!
        if other_moving == 0 and g.rush < 38.0 and abs(g.tilt) < 18.0:
            g.grip = min(100.0, g.grip + 4.0)
            add_sparks(160 + side * 10, rung_y(nxt), 0x62f29c, 4)
    else:
        # Extending ahead — adds lean toward stepping side (amplified by rush!)
        g.ang_vel += (side * 22.0) * g.base_wobble * rush_mult

    # Stepping the same pair back-to-back rapidly causes a vertical drop jolt
    if g.same_group_streak >= 2 and dt_step < 0.42:
        g.ang_vel += (1.0 if g.tilt >= 0.0 else -1.0) * 14.0 * g.base_wobble
        g.rush = min(100.0, g.rush + 10.0)

    # Check rung milestone progress
    best_prog = clamp(int((g.limbs["lf"][0] + g.limbs["rf"][0]) // 2), 0, NUM_RUNGS)
    if best_prog > g.rungs_cleared:
        g.rungs_cleared = best_prog
        if g.rungs_cleared < NUM_RUNGS:
            add_sparks(160, rung_y(g.rungs_cleared), 0xffe45c, 6)
            if g.rungs_cleared in (5, 8):
                add_popup("RUNG " + str(g.rungs_cleared) + "/10!", 160, rung_y(g.rungs_cleared) - 16, 0x62f29c, 0.75)


def update_climb(d):
    # Edge-triggered Q/W/O/P keyboard input (no accidental key-repeat spam)
    k_now = {
        "q": key("q"),
        "w": key("w"),
        "o": key("o"),
        "p": key("p"),
    }
    if k_now["q"] and not g.prev_keys["q"]:
        step_limb("lh")
    if k_now["w"] and not g.prev_keys["w"]:
        step_limb("rh")
    if k_now["o"] and not g.prev_keys["o"]:
        step_limb("lf")
    if k_now["p"] and not g.prev_keys["p"]:
        step_limb("rf")
    g.prev_keys = k_now

    # Also support clicking the 4 on-screen QWOP buttons
    if mouse_btnp(0):
        mx, my = mouse_x(), mouse_y()
        for lname, br in LIMB_BTNS.items():
            if pt_in(mx, my, br[0], br[1], br[2], br[3]):
                step_limb(lname)
                break

    # Advance limb reach timers
    gripping = 0
    for lname in ("lh", "rh", "lf", "rf"):
        lm = g.limbs[lname]
        if lm[2] > 0.0:
            lm[2] = max(0.0, lm[2] - d)
        else:
            gripping += 1

    lh = g.limbs["lh"][0]
    rh = g.limbs["rh"][0]
    lf = g.limbs["lf"][0]
    rf = g.limbs["rf"][0]

    # Check Safe Ground Landing! (both feet on rung 10 and still gripping)
    if lf >= NUM_RUNGS and rf >= NUM_RUNGS and g.limbs["lf"][2] <= 0.0 and g.limbs["rf"][2] <= 0.0:
        g.rungs_cleared = NUM_RUNGS
        finish_run(True, "SAFE LANDING!")
        return

    # Torso physics: asymmetry torque + mid-air release wobble + breeze + rush instability
    rush_mult = 1.0 + (g.rush / 100.0) * 1.4
    hand_diff = lh - rh    # >0 means left hand lower -> pulls left (-)
    foot_diff = lf - rf    # >0 means left foot lower -> pulls left (-)
    asym_torque = -(hand_diff * 30.0 + foot_diff * 26.0) * g.base_wobble * rush_mult

    # Release imbalance while limbs are off the rung
    rel_torque = 0.0
    if g.limbs["lh"][2] > 0.0:
        rel_torque += 20.0
    if g.limbs["rh"][2] > 0.0:
        rel_torque -= 20.0
    if g.limbs["lf"][2] > 0.0:
        rel_torque += 15.0
    if g.limbs["rf"][2] > 0.0:
        rel_torque -= 15.0

    # Aluminum ladder sway + breeze gusts (amplified by rush!)
    breeze = (math.sin(g.elapsed * 2.9) * 9.5 + math.sin(g.elapsed * 6.3) * 4.5) * g.base_wobble * rush_mult

    # Stabilizing pull only when planted & calm; once leaning past 15 deg gravity pulls outward!
    if hand_diff == 0 and foot_diff == 0 and gripping == 4 and g.rush < 45.0:
        spring = -g.tilt * 2.6
    elif abs(g.tilt) < 15.0:
        spring = -g.tilt * 0.75
    else:
        spring = g.tilt * (1.45 + (g.rush / 100.0) * 0.9)

    g.ang_vel += (asym_torque + rel_torque + breeze + spring) * d
    g.ang_vel *= max(0.0, 1.0 - (2.3 if gripping == 4 else 1.4) * d)
    g.ang_vel = clamp(g.ang_vel, -135.0, 135.0)
    g.tilt += g.ang_vel * d
    rattle = math.sin(g.elapsed * 38.0) * (g.rush / 100.0) * 4.5 if g.rush > 35.0 else 0.0
    g.ladder_sway = lerp(g.ladder_sway, g.tilt * 0.22 + rattle, min(1.0, d * 10.0))

    # Rush cooldown when planted vs staying hot when scrambling
    cool_rate = 44.0 if (gripping == 4 and abs(g.tilt) < 20.0) else (20.0 if gripping >= 3 else 4.0)
    g.rush = max(0.0, g.rush - cool_rate * d)

    # Grip integrity drain / recovery
    span = max(lf, rf) - min(lh, rh)
    drain = 0.0
    if gripping <= 1:
        drain += 95.0   # Letting go with 3-4 limbs at once = instant peel off!
        g.fail_cause = "spam"
        if g.creak_cd <= 0.0:
            sfx("creak", 0.9)
            g.creak_cd = 0.20
            add_popup("HOLD ON!!", 160, 44, 0xff4858, 0.65)
    elif gripping == 2:
        drain += 26.0   # Violating 3-point contact drains grip fast
        g.fail_cause = "spam"
    if g.rush > 48.0:
        drain += (g.rush - 48.0) * 0.65
        if g.rush > 68.0:
            g.fail_cause = "spam"
    if abs(g.tilt) > 19.0:
        drain += (abs(g.tilt) - 19.0) * 1.75
        if abs(g.tilt) > 30.0:
            g.fail_cause = "tilt"
    if span >= 3:
        drain += 11.0 if span == 3 else 34.0
        if span >= 4:
            g.fail_cause = "stretch"

    if drain > 0.0:
        g.grip = max(0.0, g.grip - drain * d)
    elif gripping == 4 and g.rush < 35.0:
        g.grip = min(100.0, g.grip + 13.0 * d)
    else:
        g.grip = min(100.0, g.grip + 4.0 * d)

    # Fall condition!
    if abs(g.tilt) >= 44.0 or g.grip <= 0.0:
        if abs(g.tilt) >= 44.0 and not g.fail_cause:
            g.fail_cause = "tilt"
        elif g.grip <= 0.0 and not g.fail_cause:
            g.fail_cause = "grip"
        trigger_fall()


def _update():
    d = min(dt(), 0.05)
    g.shake = max(0.0, g.shake - d * 2.6)
    g.flash_t = max(0.0, g.flash_t - d)
    g.creak_cd = max(0.0, g.creak_cd - d)
    g.step_cd = max(0.0, g.step_cd - d)
    g.bounce_t = max(0.0, g.bounce_t - d)
    g.slip_t = max(0.0, g.slip_t - d)

    alive_p = []
    for p in g.popups:
        p[4] += d
        p[2] -= d * 22.0
        if p[4] < p[5]:
            alive_p.append(p)
    g.popups = alive_p

    alive_s = []
    for sp in g.sparks:
        sp[5] += d
        sp[0] += sp[2] * d
        sp[1] += sp[3] * d
        sp[3] += 165.0 * d
        if sp[5] < sp[6]:
            alive_s.append(sp)
    g.sparks = alive_s

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "play"
        return

    if g.state == "title":
        if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
            start_game()
        return

    if g.state == "over":
        if not challenge_mode() and t() - g.over_t > 0.55:
            if btnp(4) or keyp("enter") or keyp("space") or keyp("r") or mouse_btnp(0):
                start_game()
        return

    if not challenge_mode() and keyp("r"):
        start_game()
        return

    g.elapsed += d
    if g.elapsed >= TIME_LIMIT and g.phase != "falling":
        g.elapsed = TIME_LIMIT
        finish_run(False, "TIME UP!")
        return

    if g.phase == "roof":
        mv = (1.0 if (btn(1) or key("d") or key("right")) else 0.0) - (1.0 if (btn(0) or key("a") or key("left")) else 0.0)
        g.roof_vx = lerp(g.roof_vx, mv * 105.0, min(1.0, d * 12.0))
        g.roof_x = clamp(g.roof_x + g.roof_vx * d, 42.0, 278.0)
        if abs(g.roof_vx) > 12.0:
            g.walk_t += d * 11.0
            if g.step_cd <= 0.0:
                sfx("step", 0.45)
                g.step_cd = 0.24
        if btnp(4) or keyp("space") or keyp("enter") or mouse_btnp(0):
            try_drop_ladder()

    elif g.phase == "hook":
        g.hook_t += d
        u = clamp(g.hook_t / 0.38, 0.0, 1.0)
        # Smoothly pan scene horizontally so the hooked ladder frames center stage (x=160)
        g.cam_ox = (160.0 - g.ladder_x) * (u * u * (3.0 - 2.0 * u))
        if g.hook_t >= 0.38:
            g.cam_ox = 160.0 - g.ladder_x
            g.phase = "climb"
            g.prev_keys = {"q": key("q"), "w": key("w"), "o": key("o"), "p": key("p")}

    elif g.phase == "climb":
        update_climb(d)

    elif g.phase == "falling":
        g.fall_t += d
        g.fall_vy += 420.0 * d
        g.fall_x += g.fall_vx * d
        g.fall_y += g.fall_vy * d
        g.fall_ang += g.fall_vang * d
        if g.fall_y >= GROUND_Y - 8:
            g.fall_y = GROUND_Y - 8
            if not g.hit_ground:
                g.hit_ground = True
                g.fall_vy = -75.0
                g.fall_vx *= 0.45
                g.fall_vang *= 0.4
                g.shake = 0.35
                add_sparks(g.fall_x, GROUND_Y - 4, 0xffe058, 14)
                add_popup("THUD!", g.fall_x, GROUND_Y - 24, 0xff5a66, 0.8)
            else:
                g.fall_vy = 0.0
                g.fall_vx *= 0.8
                g.fall_vang *= 0.8
        if g.fall_t >= 1.05:
            finish_run(False, "FELL OFF THE LADDER!")


# ============================================================================
# RENDERING
# ============================================================================

def draw_house_scene(ox, oy):
    # Sunny blue sky
    cls(0x58a4e8)
    rect(0, 110, 320, 110, 0x7bc2f5)

    # Fluffy drifting clouds
    c1 = int((t() * 7.0) % 360.0) - 40
    c2 = int((t() * 4.5 + 180.0) % 360.0) - 40
    for cx, cy in ((c1, 26), (c2, 34)):
        rect(cx, cy, 34, 8, 0xeef6ff)
        rect(cx + 6, cy - 5, 20, 6, 0xffffff)

    # Lawn & dirt edge
    rect(0, GROUND_Y, 320, 26, 0x469c46)
    rect(0, GROUND_Y, 320, 3, 0x62be58)

    cam_x = int(g.cam_ox) + ox
    hy = oy

    # Wide 2-story house facade
    hx0 = 16 + cam_x
    hw = 288
    # Shingled pitched roof trapezoid above eave
    for ry in range(36, ROOF_Y):
        u = (ry - 36) / float(ROOF_Y - 36)
        inset = int((1.0 - u) * 28.0)
        col = 0x7c4632 if ((ry // 5) % 2 == 0) else 0x683826
        rect(hx0 - 8 + inset, ry + hy, hw + 16 - inset * 2, 1, col)
    # Brick chimney on left side of roof
    rect(hx0 + 18, 22 + hy, 22, 26, 0x9c4234)
    rect(hx0 + 16, 20 + hy, 26, 4, 0xb85644)

    # Rain gutter & fascia along roof edge
    rect(hx0 - 10, ROOF_Y - 3 + hy, hw + 20, 5, 0x9aa6b6)
    rect(hx0 - 10, ROOF_Y - 3 + hy, hw + 20, 2, 0xd8e4f4)

    # House exterior clapboard wall
    rect(hx0, ROOF_Y + 2 + hy, hw, GROUND_Y - ROOF_Y - 2, 0xe4d8be)
    for sy in range(ROOF_Y + 10, GROUND_Y, 10):
        rect(hx0, sy + hy, hw, 1, 0xcabca0)
    # Corner trim boards
    rect(hx0, ROOF_Y + 2 + hy, 6, GROUND_Y - ROOF_Y - 2, 0xf6f0e2)
    rect(hx0 + hw - 6, ROOF_Y + 2 + hy, 6, GROUND_Y - ROOF_Y - 2, 0xf6f0e2)

    # 2nd-floor & 1st-floor windows
    for wx in (hx0 + 36, hx0 + 132, hx0 + 224):
        for wy in (86, 152):
            rect(wx - 2, wy - 2 + hy, 32, 34, 0xf6f0e2)
            rect(wx, wy + hy, 28, 30, 0x3b6088)
            rect(wx + 2, wy + 2 + hy, 10, 12, 0x6898c8)
            rect(wx + 13, wy + hy, 2, 30, 0xf6f0e2)
            rect(wx, wy + 14 + hy, 28, 2, 0xf6f0e2)
            rect(wx - 4, wy + 30 + hy, 36, 4, 0x8e5e38)

    # Safe Concrete Patio Pad on the lawn!
    px = int(g.safe_x - PAD_W * 0.5) + cam_x
    rect(px, GROUND_Y - 2 + hy, PAD_W, 9, 0x9aa4b0)
    rect(px + 2, GROUND_Y - 1 + hy, PAD_W - 4, 4, 0xc8d2de)
    if g.phase == "roof":
        pulse = (int(t() * 5.0) % 2) == 0
        pcol = 0x62f29c if pulse else 0x34b868
        draw_outline(px - 2, GROUND_Y - 5 + hy, PAD_W + 4, 14, pcol, 2)
        text("SAFE PAD", px + 13, GROUND_Y + 11 + hy, 0x62f29c, small=True)

    # Funny Yard Obstacles!
    for ox_pos, okind in g.obstacles:
        ux = int(ox_pos) + cam_x
        if okind == "bush":
            # Thorny Rose Bush
            draw_circle(ux - 10, GROUND_Y - 6 + hy, 10, 0x266c2e)
            draw_circle(ux + 10, GROUND_Y - 6 + hy, 10, 0x266c2e)
            draw_circle(ux, GROUND_Y - 12 + hy, 12, 0x348c3e)
            for rx, ry in ((-8, -10), (4, -14), (10, -6), (-2, -5)):
                rect(ux + rx, GROUND_Y + ry + hy, 4, 4, 0xff4862)
            text("ROSES", ux - 10, GROUND_Y + 8 + hy, 0xff8c96, small=True)
        elif okind == "trash":
            # Metal Trash Can
            rect(ux - 10, GROUND_Y - 22 + hy, 20, 22, 0x6c7888)
            rect(ux - 8, GROUND_Y - 20 + hy, 16, 18, 0x8e9cb0)
            for tx in (-5, 0, 5):
                rect(ux + tx, GROUND_Y - 18 + hy, 2, 14, 0x566270)
            rect(ux - 12, GROUND_Y - 25 + hy, 24, 4, 0xaab8cc)
            rect(ux - 4, GROUND_Y - 28 + hy, 8, 3, 0x566270)
            text("TRASH", ux - 10, GROUND_Y + 8 + hy, 0xffb86c, small=True)
        else:
            # Inflatable Kiddie Pool
            rect(ux - 18, GROUND_Y - 10 + hy, 36, 10, 0x3894e8)
            rect(ux - 16, GROUND_Y - 12 + hy, 32, 4, 0x6cd2ff)
            rect(ux - 14, GROUND_Y - 9 + hy, 28, 3, 0xffe058)
            text("POOL", ux - 8, GROUND_Y + 8 + hy, 0x76d6ff, small=True)


def draw_ladder_at(top_x, top_y, bot_x, bot_y):
    # Aluminum extension ladder rails + 10 rungs
    dx = bot_x - top_x
    dy = bot_y - top_y
    draw_line(top_x - 13, top_y, bot_x - 13, bot_y, 0x627082, 3)
    draw_line(top_x - 13, top_y, bot_x - 13, bot_y, 0xd4e0f0, 1)
    draw_line(top_x + 13, top_y, bot_x + 13, bot_y, 0x627082, 3)
    draw_line(top_x + 13, top_y, bot_x + 13, bot_y, 0xd4e0f0, 1)
    # Gutter hooks at top
    rect(int(top_x) - 16, int(top_y) - 3, 6, 4, 0xffe058)
    rect(int(top_x) + 10, int(top_y) - 3, 6, 4, 0xffe058)
    # Rungs 0..9
    for i in range(NUM_RUNGS):
        ry = rung_y(i)
        u = clamp((ry - top_y) / max(1.0, dy), 0.0, 1.0)
        rx = top_x + dx * u
        rect(int(rx) - 12, int(ry) - 1, 24, 3, 0x78869a)
        rect(int(rx) - 12, int(ry) - 1, 24, 1, 0xe8f2ff)


def draw_roofer_on_roof(ox, oy):
    rx = int(g.roof_x + g.cam_ox) + ox
    ry = ROOF_Y - 3 + oy
    bob = abs(int(math.sin(g.walk_t) * 2.0)) if abs(g.roof_vx) > 10.0 else 0
    leg = int(math.sin(g.walk_t) * 4.0) if abs(g.roof_vx) > 10.0 else 0

    # Vertical dashed alignment guide from player down to yard!
    in_safe = abs(g.roof_x - g.safe_x) <= PAD_W * 0.5 - 3.0
    gcol = 0x62f29c if in_safe else 0xffd25a
    for gy in range(ROOF_Y + 6, GROUND_Y - 6, 8):
        rect(rx, gy + oy, 1, 4, gcol)

    # Legs
    draw_line(rx - 2, ry - 9, rx - 3 - leg, ry, 0x2c4878, 3)
    draw_line(rx + 2, ry - 9, rx + 3 + leg, ry, 0x2c4878, 3)
    # Flannel torso
    rect(rx - 5, ry - 20 - bob, 10, 11, 0xd84646)
    rect(rx - 3, ry - 18 - bob, 6, 8, 0x305088)  # overalls
    # Head + yellow hard hat
    draw_circle(rx, ry - 25 - bob, 4, 0xffd2a8)
    rect(rx - 5, ry - 30 - bob, 10, 4, 0xffe042)
    rect(rx - 6, ry - 27 - bob, 12, 2, 0xd8a820)

    # Carried ladder horizontally across shoulder (or bouncing downward if failed drop!)
    if g.bounce_t > 0.0:
        u = g.bounce_t / 0.38
        drop_len = int(math.sin(u * 3.14159) * 130.0)
        draw_ladder_at(rx, ROOF_Y + 2 + oy, rx + int(math.sin(u * 12.0) * 8), ROOF_Y + 18 + drop_len + oy)
    else:
        rect(rx - 26, ry - 21 - bob, 52, 3, 0xd4e0f0)
        rect(rx - 26, ry - 16 - bob, 52, 3, 0x9aa8bc)
        for sx in range(rx - 22, rx + 24, 8):
            rect(sx, ry - 20 - bob, 2, 5, 0xe8f2ff)


def limb_pos(name, cx, sway_rad):
    lm = g.limbs[name]
    r_cur = lm[0]
    r_prev = lm[1]
    u = 1.0 - (lm[2] / REACH_DUR) if lm[2] > 0.0 else 1.0
    r_eff = lerp(r_prev, r_cur, u)
    is_left = (name == "lh" or name == "lf")
    is_hand = (name == "lh" or name == "rh")
    side = -1.0 if is_left else 1.0
    # Slight outward arc while limb is mid-reach!
    arc = math.sin(u * 3.14159) * 10.0 * side if lm[2] > 0.0 else 0.0
    y = rung_y(r_eff)
    # Follow ladder slight sway
    frac = clamp((y - ROOF_Y) / float(GROUND_Y - ROOF_Y), 0.0, 1.0)
    lad_dx = math.sin(sway_rad) * (1.0 - frac) * 18.0
    x = cx + lad_dx + side * (11.0 if is_hand else 9.0) + arc
    return (x, y, lm[2] > 0.0)


def draw_climber(ox, oy):
    cx = 160.0 + ox
    sway_rad = math.radians(g.ladder_sway)
    top_x = cx + math.sin(sway_rad) * 18.0
    draw_ladder_at(top_x, ROOF_Y + oy, cx, GROUND_Y + oy)

    if g.phase == "hook":
        # Climber stepping onto top of ladder
        draw_circle(int(top_x), ROOF_Y - 12 + oy, 5, 0xffe042)
        rect(int(top_x) - 5, ROOF_Y - 6 + oy, 10, 14, 0xd84646)
        return

    if g.phase == "falling":
        # Tumbling ragdoll roofer!
        fx = g.fall_x + ox
        fy = g.fall_y + oy
        rad = math.radians(g.fall_ang)
        ca = math.cos(rad)
        sa = math.sin(rad)

        def rpt(lx, ly):
            return (fx + lx * ca - ly * sa, fy + lx * sa + ly * ca)

        h_pt = rpt(0, -14)
        p_pt = rpt(0, 8)
        draw_line(h_pt[0], h_pt[1], p_pt[0], p_pt[1], 0xd84646, 6)
        for lx, ly in ((-14, -10), (14, -10), (-12, 18), (12, 18)):
            ep = rpt(lx, ly)
            draw_line(fx, fy, ep[0], ep[1], 0x2c4878 if ly > 0 else 0xffd2a8, 3)
        draw_circle(h_pt[0], h_pt[1], 5, 0xffd2a8)
        draw_circle(h_pt[0], h_pt[1] - 2, 5, 0xffe042)
        return

    # Articulated QWOP Climber on the ladder!
    lhx, lhy, lh_mv = limb_pos("lh", cx, sway_rad)
    rhx, rhy, rh_mv = limb_pos("rh", cx, sway_rad)
    lfx, lfy, lf_mv = limb_pos("lf", cx, sway_rad)
    rfx, rfy, rf_mv = limb_pos("rf", cx, sway_rad)

    lhy += oy
    rhy += oy
    lfy += oy
    rfy += oy

    # Torso midpoint leans dramatically with g.tilt!
    mid_y = ((lhy + rhy) * 0.5 + (lfy + rfy) * 0.5) * 0.5
    lean_x = math.sin(math.radians(g.tilt)) * 28.0
    hip_x = cx + lean_x * 0.85
    hip_y = mid_y + 7.0
    sh_x = cx + lean_x * 1.15
    sh_y = mid_y - 11.0

    # Arms (shoulder -> elbow -> hand) — tint orange/red when over-stretched!
    span = max(g.limbs["lf"][0], g.limbs["rf"][0]) - min(g.limbs["lh"][0], g.limbs["rh"][0])
    arm_col = 0xff6248 if span >= 3 else 0xd84646
    draw_line(sh_x - 5, sh_y, lhx, lhy, arm_col, 3)
    draw_line(sh_x + 5, sh_y, rhx, rhy, arm_col, 3)
    # Legs (hip -> foot)
    draw_line(hip_x - 4, hip_y, lfx, lfy, 0x2c4878, 4)
    draw_line(hip_x + 4, hip_y, rfx, rfy, 0x2c4878, 4)

    # Torso + denim overalls
    draw_line(sh_x, sh_y, hip_x, hip_y, 0xd84646, 9)
    draw_line(sh_x, sh_y + 4, hip_x, hip_y, 0x345896, 7)

    # Head + Yellow Hard Hat!
    head_x = sh_x + math.sin(math.radians(g.tilt)) * 8.0
    head_y = sh_y - 8.0
    draw_circle(head_x, head_y, 5, 0xffd2a8)
    rect(int(head_x) - 6, int(head_y) - 6, 12, 4, 0xffe042)
    rect(int(head_x) - 7, int(head_y) - 3, 14, 2, 0xd8a820)

    # Color-coded gloves & boots with crisp Q / W / O / P badges + slip flash!
    for lname, key_lbl, px, py, mv, col_g in (
        ("lh", "Q", lhx, lhy, lh_mv, 0xffe058),
        ("rh", "W", rhx, rhy, rh_mv, 0x46c8ff),
        ("lf", "O", lfx, lfy, lf_mv, 0x62f29c),
        ("rf", "P", rfx, rfy, rf_mv, 0xff8c52),
    ):
        slipped = (g.slip_t > 0.0 and g.slip_limb == lname)
        jpx = px + (math.sin(t() * 55.0) * 3.0 if slipped else 0.0)
        draw_circle(jpx, py, 6 if slipped else (5 if mv else 4), 0xff2838 if slipped else 0x0d1422)
        draw_circle(jpx, py, 4 if (mv or slipped) else 3, 0xff4858 if slipped else (0xffffff if mv else col_g))
        bx = int(jpx - 14 if key_lbl in ("Q", "O") else jpx + 9)
        by = int(py - 3)
        rect(bx - 1, by - 1, 7, 7, 0xcc0d1422)
        text(key_lbl, bx + 1, by, 0xff4858 if slipped else col_g, small=True)


def draw_climb_panels():
    # Left Panel: BALANCE, GRIP & RUSH Gauges
    px, py, pw, ph = 6, 26, 86, 152
    rect(px, py, pw, ph, 0xd40d1422)
    draw_outline(px, py, pw, ph, 0x3b5476, 1)
    text("BALANCE", px + 26, py + 6, 0x9ec8e8, small=True)

    # Tilt pendulum meter (-44 .. +44 deg)
    bx, by, bw, bh = px + 8, py + 15, pw - 16, 12
    rect(bx, by, bw, bh, 0x3a1820)
    rect(bx + 15, by, bw - 30, bh, 0x3a3216)
    rect(bx + 24, by, bw - 48, bh, 0x1e4a30)
    rect(bx + bw // 2, by, 1, bh, 0xffffff)
    u = clamp(g.tilt / 44.0, -1.0, 1.0)
    nx = int(bx + bw * 0.5 + u * (bw * 0.46))
    ncol = 0xff4858 if abs(g.tilt) > 25.0 else (0xffe058 if abs(g.tilt) > 14.0 else 0x62f29c)
    rect(nx - 2, by - 2, 4, bh + 4, ncol)

    # Grip meter (0..100)
    text("GRIP", px + 34, py + 33, 0x9ec8e8, small=True)
    gx, gy, gw, gh = px + 8, py + 42, pw - 16, 10
    rect(gx, gy, gw, gh, 0x162234)
    gcol = 0xff4858 if g.grip < 35.0 else (0xffe058 if g.grip < 65.0 else 0x62f29c)
    rect(gx, gy, int(gw * clamp(g.grip / 100.0, 0.0, 1.0)), gh, gcol)
    draw_outline(gx, gy, gw, gh, 0x4c688c, 1)

    # Rush / Spam Momentum meter (0..100)
    r_hot = g.rush >= 55.0
    r_lbl = "SLOW DOWN!" if r_hot else "WOBBLE"
    text(r_lbl, px + int((pw - len(r_lbl) * 4) // 2), py + 58, 0xff5a66 if r_hot else 0x9ec8e8, small=True)
    rx0, ry0, rw0, rh0 = px + 8, py + 67, pw - 16, 10
    rect(rx0, ry0, rw0, rh0, 0x162234)
    rcol = 0xff4858 if g.rush >= 62.0 else (0xffa652 if g.rush >= 35.0 else 0x62f29c)
    rect(rx0, ry0, int(rw0 * clamp(g.rush / 100.0, 0.0, 1.0)), rh0, rcol)
    draw_outline(rx0, ry0, rw0, rh0, 0xff5a66 if r_hot else 0x4c688c, 1)

    # Rung progress readout
    text("PROGRESS", px + 24, py + 85, 0x9ec8e8, small=True)
    p_str = str(g.rungs_cleared) + " / " + str(NUM_RUNGS)
    shadow_text(p_str, px + int((pw - len(p_str) * 7) // 2), py + 96, 0xffe058)
    text("RUNGS DOWN", px + 20, py + 111, 0x7aa4c8, small=True)

    # Smart coaching tip based on current risk
    lh, rh = g.limbs["lh"][0], g.limbs["rh"][0]
    lf, rf = g.limbs["lf"][0], g.limbs["rf"][0]
    any_mv = (
        g.limbs["lh"][2] > 0.0
        or g.limbs["rh"][2] > 0.0
        or g.limbs["lf"][2] > 0.0
        or g.limbs["rf"][2] > 0.0
    )
    if g.rush >= 55.0:
        tip = "PAUSE & STEADY!"
        tcol = 0xff5a66
    elif any_mv:
        tip = "WAIT FOR GRIP"
        tcol = 0xffa652
    elif g.tilt > 18.0:
        tip = "STEP LEFT Q/O"
        tcol = 0xffe058
    elif g.tilt < -18.0:
        tip = "STEP RIGHT W/P"
        tcol = 0xffe058
    elif max(lf, rf) - min(lh, rh) >= 3:
        tip = "STEP HANDS Q/W"
        tcol = 0xffe058
    else:
        tip = "STEP FEET O/P"
        tcol = 0x62f29c
    rect(px + 4, py + 128, pw - 8, 16, 0x18263a)
    text(tip, px + int((pw - len(tip) * 4) // 2), py + 134, tcol, small=True)

    # Right Panel: Interactive Limb Keys!
    rx, ry, rw, rh_p = 236, 30, 80, 134
    rect(rx, ry, rw, rh_p, 0xd40d1422)
    draw_outline(rx, ry, rw, rh_p, 0x3b5476, 1)
    text("LIMB KEYS", rx + 18, ry + 6, 0x9ec8e8, small=True)
    text("1 AT A TIME!", rx + 13, ry + 16, 0xffe058, small=True)

    text("HANDS", rx + 27, ry + 32, 0xc8daf0, small=True)
    text("FEET", rx + 30, ry + 74, 0xc8daf0, small=True)

    mx, my = mouse_x(), mouse_y()
    for lname, kchar, sub, col in (
        ("lh", "Q", "L-HND", 0xffe058),
        ("rh", "W", "R-HND", 0x46c8ff),
        ("lf", "O", "L-FT", 0x62f29c),
        ("rf", "P", "R-FT", 0xff8c52),
    ):
        bx, by, bw, bh = LIMB_BTNS[lname]
        mv = g.limbs[lname][2] > 0.0
        slipped = (g.slip_t > 0.0 and g.slip_limb == lname)
        hov = pt_in(mx, my, bx, by, bw, bh)
        bg = 0x581c24 if slipped else (0x325072 if mv else (0x263a54 if hov else 0x162234))
        bd = 0xff4858 if slipped else (0xffffff if mv else (0xffe058 if hov else col))
        rect(bx, by, bw, bh, bg)
        draw_outline(bx, by, bw, bh, bd, 2 if (mv or hov or slipped) else 1)
        shadow_text(kchar, bx + 12, by + 4, 0xff5a66 if slipped else col)
        text(sub, bx + int((bw - len(sub) * 4) // 2), by + 20, 0xc8daf0, small=True)

    st_txt = "WAIT!" if any_mv else "READY"
    st_col = 0xff8c52 if any_mv else 0x62f29c
    text(st_txt, rx + int((rw - len(st_txt) * 4) // 2), ry + 122, st_col, small=True)


def draw_hud():
    now = t()

    if g.flash_t > 0.0:
        draw_outline(0, 0, 320, 240, g.flash_col, 4)

    # Top HUD bar
    rect(0, 0, 320, 20, 0x0d1320)
    rect(0, 19, 320, 1, 0x304868)
    shadow_text("CLIMB", 8, 4, 0x46c8ff)

    rem = max(0.0, TIME_LIMIT - g.elapsed)
    t_col = 0xff4858 if rem <= 8.0 else 0xffffff
    center_text("TIME " + fmt_time(g.elapsed) + "s", 4, t_col)

    r_str = "RUNG:" + str(g.rungs_cleared) + "/10"
    shadow_text(r_str, 312 - len(r_str) * 7, 4, 0xffe058)

    frac = clamp(rem / TIME_LIMIT, 0.0, 1.0)
    rect(0, 18, int(320 * frac), 2, 0xff4858 if rem <= 8.0 else 0x62f29c)

    # Sparks & Popups
    for sp in g.sparks:
        rect(int(sp[0]), int(sp[1]), 2, 2, sp[4])
    for p in g.popups:
        shadow_text(p[0], int(p[1] - len(p[0]) * 3.5), int(p[2]), p[3])

    # Verb Flash Overlay
    if g.state == "verb":
        ui_verb_flash("DEFEND!", "DESCEND THE LADDER SAFELY!", g.verb_t / 0.9, 0xffe058)
        return

    # Title Overlay
    if g.state == "title":
        rect(0, 0, 320, 240, 0x96080e18)
        rect(20, 30, 280, 176, 0xea101828)
        rect(20, 30, 280, 3, 0xffe058)
        rect(20, 204, 280, 2, 0x304868)
        center_text("ROOFTOP DESCENT CHALLENGE", 40, 0x46c8ff, small=True)
        center_text("EASY LADDER", 54, 0xffe058)
        center_text("DESCEND THE LADDER TO THE SAFE PAD,", 80, 0xffffff, small=True)
        center_text("PACE EVERY LIMB TO KEEP YOUR GRIP!", 92, 0xc8daf0, small=True)
        rect(30, 108, 260, 44, 0x18253a)
        center_text("CONTROLS : Q/W = L/R HAND, O/P = L/R FOOT", 114, 0xffe058, small=True)
        center_text("OR CLICK THE LIMB BUTTONS ON THE RIGHT", 126, 0x9ec8e8, small=True)
        center_text("1 LIMB AT A TIME - SPAMMING MAKES YOU SLIP!", 138, 0x62f29c, small=True)
        pulse = (int(now * 3.0) % 2) == 0
        center_text("CLICK OR SPACE TO START", 166, 0x62f29c if pulse else 0x3ac272)
        if g.best_score > 0:
            center_text("BEST: " + str(g.best_score) + " (" + fmt_time(g.best_time) + "s)", 188, 0xffe058, small=True)

    # Game Over / Win Overlay
    elif g.state == "over":
        rect(0, 0, 320, 240, 0xb4080d16)
        rect(28, 30, 264, 172, 0xec101828)
        rect(28, 30, 264, 3, 0x62f29c if g.won else 0xff5a66)
        rect(28, 200, 264, 2, 0x304868)
        hdr = "SAFE ON THE GROUND!" if g.won else g.end_reason
        center_text(hdr, 42, 0x62f29c if g.won else 0xff5a66)
        center_text("SCORE: " + str(g.score), 68, 0xffe058)
        center_text("RUNGS DESCENDED: " + str(g.rungs_cleared) + "/10 (+" + str(g.rung_pts) + ")", 90, 0xffffff, small=True)
        if g.won:
            center_text("SAFE LANDING BONUS: +" + str(g.clear_bonus), 104, 0x62f29c, small=True)
            center_text("SPEED BONUS: +" + str(g.speed_bonus), 118, 0x46c8ff, small=True)
            center_text("TIME: " + fmt_time(g.elapsed) + "s", 134, 0xffffff)
        else:
            center_text("DISTANCE SCORE SAVED!", 108, 0xffe058, small=True)
            if g.fail_cause == "spam":
                ftip = "TIP: DON'T SPAM! MOVE 1 LIMB AT A TIME"
            elif g.fail_cause == "stretch":
                ftip = "TIP: BRING HANDS DOWN WITH YOUR FEET"
            elif g.fail_cause == "tilt":
                ftip = "TIP: ALTERNATE LEFT & RIGHT TO BALANCE"
            else:
                ftip = "TIP: PACE O->P->Q->W, WAIT FOR READY"
            center_text(ftip, 124, 0x9ec8e8, small=True)
        if not challenge_mode():
            pulse = (int(now * 3.0) % 2) == 0
            center_text("CLICK OR SPACE TO PLAY AGAIN", 168, 0x62f29c if pulse else 0x3ac272)


def _draw():
    ox = int((rnd(2.0) - 1.0) * g.shake * 7.0) if g.shake > 0.01 else 0
    oy = int((rnd(2.0) - 1.0) * g.shake * 6.0) if g.shake > 0.01 else 0
    draw_house_scene(ox, oy)
    if g.phase == "roof":
        draw_roofer_on_roof(ox, oy)
    else:
        draw_climber(ox, oy)
        if g.state == "play" and g.phase == "climb":
            draw_climb_panels()
    draw_hud()
