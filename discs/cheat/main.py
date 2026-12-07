# CHEAT
# First-person classroom exam stealth comedy!
# Lean toward classmates' desks, look at their test sheets, and hold SPACE / L-CLICK
# to copy answers before time runs out — snap back before Mr. Hawkeye spots you!
#
# Controls:
#   Mouse (or Left/Right): Turn head
#   A / Q: Lean left   D / E: Lean right   W: Peek front   S: Head down (safe)
#   Hold SPACE or Left-Click: Copy answers
import math

EXAM_TIME = 45.0
COPY_RATE = 13.5      # % per second when locked on exposed paper
DESK_MAX_CHUNK = 34.0 # After copying this much from one sheet, classmate shifts/covers briefly

try:
    mouse_x()
    HAS_MOUSE = True
except NameError:
    HAS_MOUSE = False

try:
    key("a")
    HAS_KEY = True
except NameError:
    HAS_KEY = False

try:
    challenge_mode()
    HAS_CHALLENGE = True
except NameError:
    HAS_CHALLENGE = False


class Obj:
    pass


g = Obj()
g.best_score = 0


def clamp(v, lo, hi):
    if v < lo:
        return lo
    if v > hi:
        return hi
    return v


def lerp(a, b, f):
    return a + (b - a) * f


def fmt_time(sec):
    s = max(0.0, sec)
    t10 = int(round(s * 10.0))
    return str(t10 // 10) + "." + str(t10 % 10)


def center_text(s, y, col, small=False):
    cw = 4 if small else 7
    x = 160 - (len(s) * cw) // 2
    text(s, x + 1, y + 1, 0x0b0e16, small=small)
    text(s, x, y, col, small=small)


def show_pop(msg, sub, col, dur=1.15):
    g.pop_msg = msg
    g.pop_sub = sub
    g.pop_col = col
    g.pop_t = t()
    g.pop_dur = dur


def make_classmate(side, name, x, z, hair_col, shirt_col, glasses):
    c = Obj()
    c.side = side          # -1 left, +1 right, 0 front
    c.name = name
    c.x = x
    c.z = z
    c.hair_col = hair_col
    c.shirt_col = shirt_col
    c.glasses = glasses
    # Paper world position (slightly inward toward player for readability)
    if side == -1:
        c.px = x + 0.16
        c.pz = z - 0.14
    elif side == 1:
        c.px = x - 0.16
        c.pz = z - 0.14
    else:
        c.px = x - 0.12
        c.pz = z - 0.16
    c.copied_chunk = 0.0
    c.shield_t = 0.0       # >0 means classmate's elbow/arm is covering their paper
    c.look_back_t = 0.0    # funny side-eye glance when they cover their sheet
    c.bob_ph = rnd(6.28)
    return c


def reset_teacher():
    tc = Obj()
    tc.x = -1.6
    tc.z = -3.75
    tc.vx = 1.25
    tc.dir = 1.0
    tc.state = "patrol"    # patrol, board, alert, scan, sneeze, caught
    tc.timer = 2.6
    tc.yaw = 90.0          # 0 = -Z (board), 90 = +X, 180 = +Z (toward class), 270 = -X
    tc.target_yaw = 90.0
    tc.scan_center = 180.0
    tc.scan_amp = 42.0
    tc.scan_phase = 0.0
    tc.head_pitch = -22.0  # negative = looking down at clipboard
    tc.walk_t = 0.0
    tc.aisle_mode = 0      # 0 = front row, -1 = left aisle, +1 = right aisle
    tc.quip = "GRADING PAPERS"
    tc.cycles = 0
    g.teacher = tc


def start_game():
    if HAS_CHALLENGE and challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "play"
    g.time_left = EXAM_TIME
    g.elapsed = 0.0
    g.progress = 0.0
    g.score = 0
    g.submitted = False
    g.end_reason = ""
    g.over_t = 0.0

    # Player pose
    g.lean_x = 0.0         # -0.78 (left) .. +0.78 (right)
    g.lean_z = 0.0         # -0.45 (front peek) .. 0.0
    g.yaw = 0.0            # degrees: 0 = forward (-Z), - = left, + = right
    g.pitch = -8.0         # degrees: negative = looking down
    g.target_yaw = 0.0
    g.target_pitch = -8.0
    g.using_mouse = False
    g.last_mx = mouse_x() if HAS_MOUSE else 160.0
    g.last_my = mouse_y() if HAS_MOUSE else 120.0
    g.was_leaning = False
    g.copying = False
    g.copy_target = None
    g.scratch_acc = 0.0
    g.pencil_t = 0.0

    # Stealth & suspense
    g.caught_meter = 0.0
    g.suspicious_recent = 0.0
    g.close_calls = 0
    g.close_call_cd = 0.0
    g.in_cone_now = False
    g.shake = 0.0
    g.flash = 0.0
    g.flash_col = 0xffffff
    g.pop_msg = ""
    g.pop_sub = ""
    g.pop_col = 0xffffff
    g.pop_t = -10.0
    g.pop_dur = 1.0
    g.last_sec_beep = 6

    g.classmates = [
        make_classmate(-1, "POINDEXTER", -1.62, -0.22, 0x2d241c, 0x2c6e49, True),
        make_classmate(1,  "VALEDICTORIAN", 1.62, -0.22, 0x5c3018, 0xb83b4a, False),
        make_classmate(0,  "QUIZ WHIZ", 0.0, -1.78, 0xd8a840, 0x3b5fa8, True),
    ]
    reset_teacher()
    music("bgm", 0.42)
    show_pop("FINAL EXAM!", "LEAN (A/D) + HOLD SPACE TO COPY!", 0xffe066, 1.8)


def _init():
    stop_sounds()
    g.state = "title"
    g.title_t = 0.0
    g.lean_x = 0.0
    g.lean_z = 0.0
    g.yaw = 0.0
    g.pitch = -6.0
    g.progress = 0.0
    g.copying = False
    g.copy_target = None
    g.pencil_t = 0.0
    g.caught_meter = 0.0
    g.in_cone_now = False
    g.shake = 0.0
    g.flash = 0.0
    g.flash_col = 0xffffff
    g.pop_msg = ""
    g.pop_sub = ""
    g.pop_col = 0xffffff
    g.pop_t = -10.0
    g.pop_dur = 1.0
    g.time_left = EXAM_TIME
    g.elapsed = 0.0
    g.score = 0
    g.close_calls = 0
    g.submitted = False
    g.end_reason = ""
    g.over_t = 0.0
    g.classmates = [
        make_classmate(-1, "POINDEXTER", -1.62, -0.22, 0x2d241c, 0x2c6e49, True),
        make_classmate(1,  "VALEDICTORIAN", 1.62, -0.22, 0x5c3018, 0xb83b4a, False),
        make_classmate(0,  "QUIZ WHIZ", 0.0, -1.78, 0xd8a840, 0x3b5fa8, True),
    ]
    reset_teacher()
    music("bgm", 0.34)


def finish_run(won, reason):
    if g.state == "over":
        return
    g.state = "over"
    g.won = won
    g.end_reason = reason
    g.over_t = t()
    g.copying = False
    music(None)
    if HAS_MOUSE and mouse_locked():
        mouse_lock(False)

    if won:
        speed_pts = int(round(g.time_left * 55.0))
        stealth_pts = 500 + g.close_calls * 160
        g.score = 1000 + speed_pts + stealth_pts
        detail = "A+ " + fmt_time(g.elapsed) + "s"
        sfx("win", 0.95)
    else:
        g.score = int(round(g.progress * 5.0))
        if reason == "caught":
            detail = "BUSTED " + str(int(g.progress)) + "%"
            sfx("caught", 0.95)
        else:
            detail = "TIME UP " + str(int(g.progress)) + "%"
            sfx("caught", 0.78)

    if g.score > g.best_score:
        g.best_score = g.score

    if not g.submitted and HAS_CHALLENGE and challenge_mode():
        g.submitted = True
        challenge_submit(g.score, detail)


def player_eye_pos():
    # When peeking forward (lean_z < 0), rise up and crane around the front
    # classmate's left shoulder so their desk and exam sheet are clearly visible.
    fp = clamp(-g.lean_z / 0.50, 0.0, 1.0)
    ex = g.lean_x - fp * 0.58
    ey = 1.52 - abs(g.lean_x) * 0.14 + fp * 0.34
    ez = 0.18 + g.lean_z * 1.96
    return ex, ey, ez


def key_down_any(*names):
    if not HAS_KEY:
        return False
    for nm in names:
        if key(nm):
            return True
    return False


def update_player(d):
    # Lean input: A/Q left, D/E right, W front peek, S duck straight down
    lean_l = key_down_any("a", "q") or (not HAS_KEY and btn(0))
    lean_r = key_down_any("d", "e") or (not HAS_KEY and btn(1))
    lean_f = key_down_any("w")
    duck_s = key_down_any("s")

    want_lx = 0.0
    want_lz = 0.0
    if not duck_s:
        if lean_l and not lean_r:
            want_lx = -0.82
        elif lean_r and not lean_l:
            want_lx = 0.82
        elif lean_f:
            want_lz = -0.50

    is_leaning = (abs(want_lx) > 0.1 or abs(want_lz) > 0.1)
    if is_leaning and not g.was_leaning:
        sfx("lean", 0.45)
    elif (not is_leaning) and g.was_leaning:
        sfx("snap", 0.55)
    g.was_leaning = is_leaning

    # Snapping back to center is extra crisp & fast!
    spd_x = 13.5 if abs(want_lx) < 0.05 else 8.8
    spd_z = 12.5 if abs(want_lz) < 0.05 else 7.8
    g.lean_x = lerp(g.lean_x, want_lx, min(1.0, d * spd_x))
    g.lean_z = lerp(g.lean_z, want_lz, min(1.0, d * spd_z))

    # Head turning: mouse (unlocked or locked) + arrow keys + smart auto-look when leaning
    if HAS_MOUSE:
        if mouse_btnp(1):
            mouse_lock(not mouse_locked())
        if mouse_locked():
            dx = mouse_dx()
            dy = mouse_dy()
            if abs(dx) > 0.01 or abs(dy) > 0.01:
                g.using_mouse = True
                g.target_yaw = clamp(g.target_yaw + dx * 0.36, -78.0, 78.0)
                g.target_pitch = clamp(g.target_pitch - dy * 0.28, -42.0, 26.0)
        else:
            mx = mouse_x()
            my = mouse_y()
            if abs(mx - g.last_mx) > 0.6 or abs(my - g.last_my) > 0.6:
                g.using_mouse = True
                g.last_mx = mx
                g.last_my = my
            if g.using_mouse:
                # Map screen position cleanly to natural seated head turn
                nx = clamp((mx - 160.0) / 145.0, -1.0, 1.0)
                ny = clamp((120.0 - my) / 110.0, -1.0, 1.0)
                g.target_yaw = nx * 72.0
                g.target_pitch = -8.0 + ny * 32.0

    # Arrow keys also turn head cleanly
    kl = key_down_any("left")
    kr = key_down_any("right")
    ku = key_down_any("up")
    kd = key_down_any("down")
    if kl or kr or ku or kd:
        g.using_mouse = False
        if kl:
            g.target_yaw = clamp(g.target_yaw - 135.0 * d, -78.0, 78.0)
        if kr:
            g.target_yaw = clamp(g.target_yaw + 135.0 * d, -78.0, 78.0)
        if ku:
            g.target_pitch = clamp(g.target_pitch + 90.0 * d, -42.0, 26.0)
        if kd:
            g.target_pitch = clamp(g.target_pitch - 90.0 * d, -42.0, 26.0)

    # Smart keyboard assist: if not actively using mouse, leaning auto-angles toward that paper
    # and releasing snaps gaze right back to your own paper!
    if duck_s:
        g.target_yaw = 0.0
        g.target_pitch = -28.0
    elif not g.using_mouse and not (kl or kr):
        if want_lx < -0.1:
            g.target_yaw = -44.0
            g.target_pitch = -24.0
        elif want_lx > 0.1:
            g.target_yaw = 44.0
            g.target_pitch = -24.0
        elif want_lz < -0.1:
            g.target_yaw = 22.0
            g.target_pitch = -38.0
        else:
            g.target_yaw = 0.0
            g.target_pitch = -8.0

    g.yaw = lerp(g.yaw, g.target_yaw, min(1.0, d * 14.0))
    g.pitch = lerp(g.pitch, g.target_pitch, min(1.0, d * 14.0))

    # Determine if player is positioned & looking at an exposed classmate paper
    best_cm = None
    best_score = 999.0
    eye_x, _, eye_z = player_eye_pos()
    yr = math.radians(g.yaw)
    fx = math.sin(yr)
    fz = -math.cos(yr)

    for cm in g.classmates:
        if cm.shield_t > 0.0:
            cm.shield_t = max(0.0, cm.shield_t - d)
        if cm.look_back_t > 0.0:
            cm.look_back_t = max(0.0, cm.look_back_t - d)

        dx = cm.px - eye_x
        dz = cm.pz - eye_z
        dist = math.sqrt(dx * dx + dz * dz)
        if dist < 0.01:
            continue
        dot = (dx * fx + dz * fz) / dist

        # Must lean toward that classmate and look in their direction
        lean_ok = False
        if cm.side == -1 and g.lean_x < -0.36 and dist < 1.38:
            lean_ok = True
        elif cm.side == 1 and g.lean_x > 0.36 and dist < 1.38:
            lean_ok = True
        elif cm.side == 0 and g.lean_z < -0.25 and abs(g.lean_x) < 0.28 and dist < 1.78:
            lean_ok = True

        if lean_ok and dot > 0.52 and g.pitch < 6.0:
            sc = dist - dot * 0.5
            if sc < best_score:
                best_score = sc
                best_cm = cm

    g.copy_target = best_cm
    want_copy = btn(4) or (HAS_KEY and key("space")) or (HAS_MOUSE and mouse_btn(0))
    g.copying = False

    if want_copy and best_cm is not None:
        if best_cm.shield_t <= 0.0:
            g.copying = True
            rate = COPY_RATE * (0.85 if best_cm.side == 0 else 1.0)
            gain = rate * d
            g.progress = min(100.0, g.progress + gain)
            best_cm.copied_chunk += gain
            g.pencil_t += d * 18.0
            g.scratch_acc += d
            if g.scratch_acc >= 0.14:
                g.scratch_acc = 0.0
                sfx("scratch", 0.42)

            # After draining a big chunk, classmate notices and shields their paper briefly!
            if best_cm.copied_chunk >= DESK_MAX_CHUNK and g.progress < 98.0:
                best_cm.copied_chunk = 0.0
                best_cm.shield_t = 4.6
                best_cm.look_back_t = 1.6
                sfx("lean", 0.65)
                show_pop(best_cm.name + " SHIELDED!", "PEEK ANOTHER DESK!", 0xffb84d, 1.25)

            if g.progress >= 100.0:
                finish_run(True, "passed")
                return
        else:
            # Trying to copy a shielded desk
            g.pencil_t += d * 2.0


def angle_diff_deg(a, b):
    df = (a - b + 180.0) % 360.0 - 180.0
    return df


def update_teacher(d):
    tc = g.teacher
    tc.timer -= d

    # Escalate teacher vigilance slightly as exam progresses
    heat = g.progress / 100.0

    if tc.state == "patrol":
        tc.walk_t += d * 5.2
        tc.head_pitch = lerp(tc.head_pitch, -26.0, min(1.0, d * 6.0))
        if tc.aisle_mode == 0:
            # Patrol across front of room
            spd = 1.35 + heat * 0.55
            tc.x += tc.dir * spd * d
            tc.z = lerp(tc.z, -3.70, min(1.0, d * 3.0))
            if tc.x > 3.1:
                tc.x = 3.1
                tc.dir = -1.0
            elif tc.x < -3.1:
                tc.x = -3.1
                tc.dir = 1.0
            tc.target_yaw = 90.0 if tc.dir > 0 else 270.0
            tc.quip = "PACING FRONT ROW"
        else:
            # Strolling down left or right aisle!
            target_ax = tc.aisle_mode * 2.85
            tc.x = lerp(tc.x, target_ax, min(1.0, d * 3.2))
            tc.z = lerp(tc.z, -1.95, min(1.0, d * 1.4))
            tc.target_yaw = 180.0 - tc.aisle_mode * 32.0
            tc.quip = "WALKING THE AISLE!"

        if tc.timer <= 0.0:
            tc.cycles += 1
            roll = rnd(1.0)
            if roll < 0.16 and tc.cycles >= 2:
                # Hilarious sneeze break!
                tc.state = "sneeze"
                tc.timer = 2.35
                tc.quip = "AH... AH... ACHOO!!"
                sfx("sneeze", 0.90)
                show_pop("MR. HAWKEYE SNEEZED!", "EYES SHUT - COPY FAST!", 0x70f098, 1.5)
            elif roll < 0.34:
                # Turn to write on chalkboard!
                tc.state = "board"
                tc.aisle_mode = 0
                tc.timer = 2.1 + rnd(1.1)
                tc.target_yaw = 0.0
                tc.quip = "WRITING ON CHALKBOARD"
            else:
                # Sudden suspicious glance -> scan!
                tc.state = "alert"
                tc.timer = clamp(0.88 - heat * 0.24, 0.56, 0.90)
                # Aim roughly toward center / player desk with slight offset
                dx = -tc.x
                dz = 0.0 - tc.z
                base_ang = math.degrees(math.atan2(dx, -dz)) % 360.0
                tc.scan_center = base_ang
                tc.target_yaw = base_ang
                tc.quip = "HM?! LOOKING UP..."
                sfx("warn", 0.80)

    elif tc.state == "board":
        tc.z = lerp(tc.z, -4.65, min(1.0, d * 2.5))
        tc.target_yaw = 0.0
        tc.head_pitch = lerp(tc.head_pitch, 8.0, min(1.0, d * 6.0))
        if tc.timer <= 0.0:
            # Always telegraph before turning around!
            tc.state = "alert"
            tc.timer = clamp(0.92 - heat * 0.22, 0.62, 0.92)
            dx = -tc.x
            dz = 0.0 - tc.z
            tc.scan_center = math.degrees(math.atan2(dx, -dz)) % 360.0
            tc.target_yaw = tc.scan_center
            tc.quip = "TURNING AROUND!"
            sfx("warn", 0.85)

    elif tc.state == "sneeze":
        tc.head_pitch = 32.0 if tc.timer > 1.4 else -45.0
        if tc.timer <= 0.0:
            tc.state = "patrol"
            tc.aisle_mode = 0
            tc.timer = 2.0 + rnd(1.2)
            tc.quip = "WIPING GLASSES..."

    elif tc.state == "alert":
        tc.head_pitch = lerp(tc.head_pitch, 0.0, min(1.0, d * 10.0))
        if tc.timer <= 0.0:
            tc.state = "scan"
            tc.timer = 1.65 + rnd(0.85) + heat * 0.35
            tc.scan_phase = rnd(6.28)
            tc.scan_amp = 32.0 + rnd(18.0)
            tc.quip = "SCANNING CLASS!!"
            sfx("scan", 0.72)

    elif tc.state == "scan":
        tc.head_pitch = lerp(tc.head_pitch, -4.0, min(1.0, d * 10.0))
        tc.scan_phase += d * (1.75 + heat * 0.65)
        tc.target_yaw = (tc.scan_center + math.sin(tc.scan_phase) * tc.scan_amp) % 360.0
        if tc.timer <= 0.0:
            tc.state = "patrol"
            tc.timer = clamp(2.45 - heat * 0.55 + rnd(1.3), 1.4, 3.6)
            # Occasionally decide to stroll partway down an aisle
            if tc.cycles >= 2 and rnd(1.0) < 0.35:
                tc.aisle_mode = -1 if rnd(1.0) < 0.5 else 1
            else:
                tc.aisle_mode = 0
                tc.dir = -1.0 if tc.x > 0 else 1.0
            tc.quip = "BACK TO GRADING"

    # Smooth yaw turn
    df = angle_diff_deg(tc.target_yaw, tc.yaw)
    turn_spd = 10.5 if tc.state in ("alert", "scan") else 5.5
    tc.yaw = (tc.yaw + df * min(1.0, d * turn_spd)) % 360.0

    # Vision cone check during SCAN!
    g.in_cone_now = False
    is_acting_guilty = (
        abs(g.lean_x) > 0.22
        or g.lean_z < -0.18
        or abs(g.yaw) > 25.0
        or g.copying
    )
    if is_acting_guilty:
        g.suspicious_recent = 0.75
    else:
        g.suspicious_recent = max(0.0, g.suspicious_recent - d)

    if g.close_call_cd > 0.0:
        g.close_call_cd = max(0.0, g.close_call_cd - d)

    if tc.state == "scan":
        eye_x, _, _ = player_eye_pos()
        dx = eye_x - tc.x
        dz = 0.0 - tc.z
        to_player_ang = math.degrees(math.atan2(dx, -dz)) % 360.0
        ang_err = abs(angle_diff_deg(to_player_ang, tc.yaw))
        cone_half = 24.0
        if ang_err <= cone_half:
            g.in_cone_now = True
            if is_acting_guilty:
                # Rapidly spikes caught meter (shorter grace if dead center!)
                center_boost = 1.45 if ang_err < 12.0 else 1.0
                g.caught_meter += d * 3.8 * center_boost
                g.shake = max(g.shake, 0.16)
                if g.caught_meter >= 1.0:
                    g.caught_meter = 1.0
                    tc.state = "caught"
                    tc.yaw = to_player_ang
                    g.shake = 0.45
                    g.flash = 0.55
                    g.flash_col = 0xff3238
                    finish_run(False, "caught")
                    return
            else:
                # Sitting innocently while his laser eyes sweep right past you!
                g.caught_meter = max(0.0, g.caught_meter - d * 3.2)
                if g.suspicious_recent > 0.05 and g.close_call_cd <= 0.0:
                    g.close_calls += 1
                    g.close_call_cd = 2.0
                    g.suspicious_recent = 0.0
                    g.flash = 0.16
                    g.flash_col = 0x70f098
                    sfx("closecall", 0.75)
                    show_pop("CLOSE CALL!", "+160 STEALTH BONUS", 0x70f098, 1.0)
        else:
            g.caught_meter = max(0.0, g.caught_meter - d * 2.4)
    else:
        g.caught_meter = max(0.0, g.caught_meter - d * 2.8)


def _update():
    d = min(dt(), 0.05)
    g.shake = max(0.0, g.shake - d * 1.8)
    g.flash = max(0.0, g.flash - d * 1.5)

    if g.state == "title":
        g.title_t += d
        # Gentle idle teacher pacing on title screen
        g.teacher.x = math.sin(g.title_t * 0.65) * 2.2
        g.teacher.yaw = 90.0 if math.cos(g.title_t * 0.65) > 0 else 270.0
        g.teacher.walk_t += d * 4.0
        if btnp(4) or (HAS_KEY and (keyp("space") or keyp("enter"))) or (HAS_MOUSE and mouse_btnp(0)):
            start_game()
        return

    if g.state == "over":
        if (not HAS_CHALLENGE or not challenge_mode()) and (t() - g.over_t > 0.6):
            if btnp(4) or (HAS_KEY and (keyp("space") or keyp("enter") or keyp("r"))) or (HAS_MOUSE and mouse_btnp(0)):
                start_game()
        return

    # Active play
    g.elapsed += d
    g.time_left = max(0.0, g.time_left - d)

    sec_rem = int(math.ceil(g.time_left))
    if 1 <= sec_rem <= 5 and sec_rem < g.last_sec_beep:
        g.last_sec_beep = sec_rem
        sfx("warn", 0.55)

    update_player(d)
    if g.state != "play":
        return
    update_teacher(d)
    if g.state != "play":
        return

    if g.time_left <= 0.0:
        finish_run(False, "timeout")


# ============================================================================
# 3D CLASSROOM RENDERING
# ============================================================================

def draw_desk(x, z, top_col=0xc8935a):
    # Warm wooden school desk + metal tubular legs + chair
    cube(x, 0.76, z - 0.16, 1.06, 0.07, 0.66, top_col)
    # Dark under-cubby
    cube(x, 0.64, z - 0.16, 0.92, 0.16, 0.54, 0x7c5838)
    # 4 metal legs
    for lx in (-0.44, 0.44):
        for lz in (-0.42, 0.10):
            cyl(x + lx, 0.0, z + lz, 0.032, 0.72, 0x525a68)
    # Chair behind desk
    cube(x, 0.44, z + 0.32, 0.52, 0.06, 0.46, 0x3b6898)
    cube(x, 0.74, z + 0.52, 0.50, 0.42, 0.06, 0x3b6898)
    cyl(x - 0.21, 0.0, z + 0.48, 0.025, 0.44, 0x4a5260)
    cyl(x + 0.21, 0.0, z + 0.48, 0.025, 0.44, 0x4a5260)


def draw_exam_sheet(x, y, z, fill_pct, highlight=False, shielded=False):
    # Paper highlight rim when actively targetable
    if highlight and not shielded:
        pulse = 0x78ff98 if (int(t() * 8.0) % 2 == 0) else 0xffe860
        cube(x, y - 0.004, z, 0.50, 0.010, 0.56, pulse)
    # Bright crisp exam paper
    p_col = 0xd8dce4 if shielded else 0xfcfaf2
    cube(x, y, z, 0.42, 0.012, 0.48, p_col)
    # Header red line
    cube(x, y + 0.008, z - 0.17, 0.32, 0.006, 0.03, 0xd84646)
    # Ink answer rows (5 rows proportional to fill_pct)
    rows = int(round(clamp(fill_pct, 0.0, 100.0) / 20.0))
    for i in range(5):
        rz = z - 0.10 + i * 0.065
        if i < rows:
            cube(x - 0.02, y + 0.008, rz, 0.28, 0.005, 0.024, 0x223878)
        else:
            cube(x - 0.04, y + 0.007, rz, 0.22, 0.004, 0.014, 0xc2c8d4)


def draw_classmate(cm):
    draw_desk(cm.x, cm.z)
    is_tgt = (g.state == "play" and g.copy_target is cm)
    draw_exam_sheet(cm.px, 0.805, cm.pz, 100.0, highlight=is_tgt, shielded=(cm.shield_t > 0.0))

    now = t()
    bob = math.sin(now * 2.4 + cm.bob_ph) * 0.016
    cx = cm.x + (0.10 if cm.side == 0 else 0.0)
    cz = cm.z + 0.24

    # Torso seated in chair
    cube(cx, 0.78 + bob, cz, 0.48, 0.56, 0.30, cm.shirt_col)
    # Head (turns slightly toward player with suspicious side-eye if shielding!)
    head_ry = 0.0
    if cm.look_back_t > 0.0:
        head_ry = -cm.side * 65.0 if cm.side != 0 else 145.0
    hy = 1.24 + bob
    sphere(cx, hy, cz - 0.04, 0.21, 0xf2c8a2)
    # Hair cap
    cube(cx, hy + 0.13, cz - 0.03, 0.38, 0.16, 0.38, cm.hair_col, ry=head_ry)
    cube(cx, hy + 0.02, cz + 0.12, 0.36, 0.24, 0.14, cm.hair_col, ry=head_ry)
    # Oversized nerd glasses on side classmates
    if cm.glasses:
        gx_off = -cm.side * 0.08 if cm.look_back_t > 0.0 else 0.0
        cube(cx + gx_off, hy + 0.02, cz - 0.22, 0.32, 0.09, 0.06, 0x1e222a, ry=head_ry)

    # Arms: writing normally vs draped protectively over their exam sheet!
    if cm.shield_t > 0.0:
        # Big curved shielding arm blocking their paper!
        cube(cm.px, 0.86, cm.pz + 0.03, 0.46, 0.11, 0.16, cm.shirt_col, ry=cm.side * 25.0)
        sphere(cm.px - cm.side * 0.18, 0.85, cm.pz - 0.05, 0.08, 0xf2c8a2)
    else:
        # Normal writing hand off to the outer side so sheet is wide open to read
        wx = cm.x - cm.side * 0.24 if cm.side != 0 else cx + 0.22
        scrib = math.sin(now * 9.0 + cm.bob_ph) * 0.04
        cube(wx, 0.85, cm.z - 0.08, 0.14, 0.11, 0.38, cm.shirt_col)
        sphere(wx + scrib, 0.84, cm.z - 0.26, 0.065, 0xf2c8a2)
        # Tiny yellow pencil
        cube(wx + scrib, 0.88, cm.z - 0.30, 0.025, 0.14, 0.025, 0xffd038, rx=30)


def draw_teacher():
    tc = g.teacher
    now = t()
    tx, tz = tc.x, tc.z
    yr = math.radians(tc.yaw)
    fx = math.sin(yr)
    fz = -math.cos(yr)
    rx_v = math.cos(yr)
    rz_v = math.sin(yr)

    step = math.sin(tc.walk_t) * 0.10 if tc.state == "patrol" else 0.0
    bob = abs(math.sin(tc.walk_t)) * 0.04 if tc.state == "patrol" else 0.0

    # Legs (dark slacks)
    cube(tx - rx_v * 0.14 + fx * step, 0.44, tz - rz_v * 0.14 + fz * step, 0.18, 0.88, 0.20, 0x2c3240, ry=tc.yaw)
    cube(tx + rx_v * 0.14 - fx * step, 0.44, tz + rz_v * 0.14 - fz * step, 0.18, 0.88, 0.20, 0x2c3240, ry=tc.yaw)

    # Tweed teacher torso + bright red tie
    jacket_col = 0x7c5a3c if tc.state != "caught" else 0x8e4238
    cube(tx, 1.24 + bob, tz, 0.62, 0.78, 0.34, jacket_col, ry=tc.yaw)
    cube(tx + fx * 0.175, 1.24 + bob, tz + fz * 0.175, 0.11, 0.56, 0.04, 0xd83232, ry=tc.yaw)
    # Shirt collar
    cube(tx + fx * 0.16, 1.56 + bob, tz + fz * 0.16, 0.24, 0.10, 0.06, 0xf2f4f8, ry=tc.yaw)

    # Arms + red clipboard (or accusing pointing finger when caught!)
    if tc.state == "caught":
        # Pointing accusingly straight at you!
        cube(tx + rx_v * 0.32 + fx * 0.38, 1.44, tz + rz_v * 0.32 + fz * 0.38, 0.15, 0.15, 0.72, jacket_col, ry=tc.yaw)
        sphere(tx + rx_v * 0.32 + fx * 0.76, 1.44, tz + rz_v * 0.32 + fz * 0.76, 0.09, 0xf2c29c)
        cube(tx - rx_v * 0.38, 1.22, tz - rz_v * 0.38, 0.15, 0.54, 0.16, jacket_col, ry=tc.yaw)
    elif tc.state == "sneeze":
        # Arms flung up covering face!
        cube(tx - rx_v * 0.34 + fx * 0.18, 1.62, tz - rz_v * 0.34 + fz * 0.18, 0.16, 0.44, 0.16, jacket_col, ry=tc.yaw, rx=55)
        cube(tx + rx_v * 0.34 + fx * 0.18, 1.62, tz + rz_v * 0.34 + fz * 0.18, 0.16, 0.44, 0.16, jacket_col, ry=tc.yaw, rx=55)
    else:
        # Left arm holding red grading clipboard
        cube(tx - rx_v * 0.38, 1.18 + bob, tz - rz_v * 0.38, 0.15, 0.56, 0.16, jacket_col, ry=tc.yaw)
        cube(tx + rx_v * 0.38, 1.18 + bob, tz + rz_v * 0.38, 0.15, 0.56, 0.16, jacket_col, ry=tc.yaw)
        cb_x = tx + fx * 0.36 - rx_v * 0.22
        cb_z = tz + fz * 0.36 - rz_v * 0.22
        cube(cb_x, 1.16 + bob, cb_z, 0.30, 0.04, 0.38, 0x9c322c, ry=tc.yaw, rx=22)
        cube(cb_x, 1.18 + bob, cb_z, 0.24, 0.02, 0.30, 0xf8f6ee, ry=tc.yaw, rx=22)

    # Head — shiny bald dome with gray side tufts & thick glasses!
    hy = 1.84 + bob
    face_col = 0xf4a890 if tc.state == "caught" else 0xf2c49e
    sphere(tx, hy, tz, 0.24, face_col)
    # Gray hair tufts on left & right sides
    cube(tx - rx_v * 0.22, hy + 0.02, tz - rz_v * 0.22, 0.08, 0.14, 0.24, 0x8e949c, ry=tc.yaw)
    cube(tx + rx_v * 0.22, hy + 0.02, tz + rz_v * 0.22, 0.08, 0.14, 0.24, 0x8e949c, ry=tc.yaw)
    # Glasses lenses — glow bright RED when scanning or caught, YELLOW when alert!
    if tc.state in ("scan", "caught"):
        lens_col = 0xff3838 if (int(now * 14.0) % 2 == 0) else 0xffa838
    elif tc.state == "alert":
        lens_col = 0xffe048
    else:
        lens_col = 0xc8e4f4
    eye_y = hy + 0.02 + math.sin(math.radians(tc.head_pitch)) * 0.12
    ex = tx + fx * 0.21
    ez = tz + fz * 0.21
    cube(ex - rx_v * 0.09, eye_y, ez - rz_v * 0.09, 0.13, 0.10, 0.06, 0x1a1e26, ry=tc.yaw)
    cube(ex + rx_v * 0.09, eye_y, ez + rz_v * 0.09, 0.13, 0.10, 0.06, 0x1a1e26, ry=tc.yaw)
    cube(ex - rx_v * 0.09 + fx * 0.02, eye_y, ez - rz_v * 0.09 + fz * 0.02, 0.09, 0.06, 0.04, lens_col, ry=tc.yaw)
    cube(ex + rx_v * 0.09 + fx * 0.02, eye_y, ez + rz_v * 0.09 + fz * 0.02, 0.09, 0.06, 0.04, lens_col, ry=tc.yaw)
    # Bushy angry eyebrows
    brow_tilt = 18.0 if tc.state in ("scan", "caught", "alert") else 0.0
    cube(ex - rx_v * 0.09, eye_y + 0.08, ez - rz_v * 0.09, 0.14, 0.04, 0.06, 0x484440, ry=tc.yaw, rz=-brow_tilt)
    cube(ex + rx_v * 0.09, eye_y + 0.08, ez + rz_v * 0.09, 0.14, 0.04, 0.06, 0x484440, ry=tc.yaw, rz=brow_tilt)
    # Mustache
    cube(ex, eye_y - 0.10, ez, 0.20, 0.05, 0.06, 0x625a52, ry=tc.yaw)

    # Floating state marker above Mr. Hawkeye's head!
    if tc.state == "alert":
        # Big bobbing yellow exclamation mark!
        jb = math.sin(now * 24.0) * 0.06
        cube(tx, hy + 0.62 + jb, tz, 0.12, 0.34, 0.12, 0xffe040)
        cube(tx, hy + 0.36 + jb, tz, 0.12, 0.11, 0.12, 0xffe040)
    elif tc.state == "scan":
        # Pulsing crimson warning beacon + 3D laser vision cone rays!
        pulse_c = 0xff3838 if (int(now * 12.0) % 2 == 0) else 0xff8838
        cube(tx, hy + 0.56, tz, 0.16, 0.30, 0.16, pulse_c)
        # Draw 3D vision cone rays radiating out from teacher's eyes!
        for off_deg in (-22.0, -11.0, 0.0, 11.0, 22.0):
            ar = math.radians(tc.yaw + off_deg)
            rfx = math.sin(ar)
            rfz = -math.cos(ar)
            # Draw segmented beam bars across classroom floor & mid-air
            for seg in (1.1, 2.2, 3.3, 4.4):
                bx = tx + rfx * seg
                bz = tz + rfz * seg
                by = lerp(hy - 0.04, 0.86, seg / 4.8)
                bw = 0.045 if abs(off_deg) > 15.0 else 0.032
                bcol = 0xff4238 if abs(off_deg) < 15.0 else 0xffa638
                cube(bx, by, bz, bw, 0.04, 0.78, bcol, ry=tc.yaw + off_deg)
                # Floor sweep warning strip
                cube(bx, 0.025, bz, bw * 2.2, 0.02, 0.75, 0xd83232, ry=tc.yaw + off_deg)
    elif tc.state == "sneeze":
        # Comedy sneeze puff clouds!
        sphere(tx + fx * 0.45, hy + 0.18, tz + fz * 0.45, 0.16, 0xe8f4ff)
        sphere(tx + fx * 0.68, hy + 0.08, tz + fz * 0.68, 0.12, 0xd4ecff)


def draw_classroom():
    # Warm sunlit classroom sky/ceiling
    cls(0xc8dcf0)
    fog(0xd6e2ec, 12.0, 26.0)
    light(-0.48, -1.0, 0.35, ambient=0.52)

    # Tiled classroom floor
    plane(0.0, 0.0, -1.5, 13.0, 12.0, 0xdccca8, tex=True, uv=2.2)

    # Walls (warm cream plaster)
    cube(0.0, 2.2, -5.6, 12.4, 4.6, 0.3, 0xe8e0cc)     # front wall
    cube(-5.4, 2.2, -1.0, 0.3, 4.6, 10.0, 0xe2d9c2)    # left wall
    cube(5.4, 2.2, -1.0, 0.3, 4.6, 10.0, 0xe2d9c2)     # right wall
    cube(0.0, 4.4, -1.0, 12.0, 0.3, 10.0, 0xf0ece0)    # ceiling
    # Overhead fluorescent ceiling fixtures
    for lx in (-2.0, 2.0):
        for lz in (-3.6, -1.2):
            cube(lx, 4.22, lz, 1.4, 0.08, 0.38, 0xf8fcff)

    # Left wall sunny windows
    for wz in (-3.6, -1.4, 0.8):
        cube(-5.22, 2.35, wz, 0.08, 1.75, 1.35, 0x8ad2f8)
        cube(-5.20, 2.35, wz, 0.12, 0.08, 1.42, 0xf4f0e4)
        cube(-5.20, 2.35, wz, 0.12, 1.80, 0.08, 0xf4f0e4)
        # Warm sun patches on floor
        cube(-3.8, 0.012, wz, 1.6, 0.01, 1.1, 0xf4eac6)

    # Right wall cork bulletin board & wooden classroom door
    cube(5.22, 2.1, -2.0, 0.10, 1.35, 2.4, 0xb8844c)
    cube(5.16, 2.25, -2.4, 0.04, 0.42, 0.38, 0xffef82)
    cube(5.16, 2.10, -1.8, 0.04, 0.48, 0.40, 0x98e0ff)
    cube(5.16, 1.95, -1.2, 0.04, 0.40, 0.36, 0xff9a8a)
    cube(5.22, 1.45, -4.4, 0.14, 2.9, 1.15, 0x8e5c34)  # classroom door
    sphere(5.12, 1.35, -3.98, 0.06, 0xe8c448)          # doorknob

    # Giant green CHALKBOARD on front wall!
    cube(0.0, 2.25, -5.40, 6.2, 1.95, 0.12, 0x24563a)
    # Wooden frame + chalk tray
    cube(0.0, 3.24, -5.36, 6.4, 0.12, 0.16, 0x8c5c32)
    cube(0.0, 1.26, -5.32, 6.4, 0.12, 0.24, 0x8c5c32)
    cube(-3.16, 2.25, -5.36, 0.12, 2.08, 0.16, 0x8c5c32)
    cube(3.16, 2.25, -5.36, 0.12, 2.08, 0.16, 0x8c5c32)
    # Chalk scribbles on board ("FINAL EXAM" visual bars)
    cube(-1.6, 2.65, -5.33, 1.8, 0.10, 0.02, 0xf2f6f0)
    cube(1.2, 2.65, -5.33, 2.2, 0.10, 0.02, 0xf2f6f0)
    cube(-0.8, 2.25, -5.33, 3.4, 0.07, 0.02, 0xd8e8dc)
    cube(0.4, 1.85, -5.33, 2.6, 0.07, 0.02, 0xffe488)
    # Eraser & chalk sticks on ledge
    cube(-1.2, 1.35, -5.24, 0.32, 0.09, 0.12, 0x3a322c)
    cube(0.6, 1.33, -5.24, 0.16, 0.04, 0.04, 0xffffff)

    # Analog classroom clock above the chalkboard!
    cyl(0.0, 3.62, -5.36, 0.38, 0.08, 0x2a2e38)
    cube(0.0, 3.68, -5.34, 0.62, 0.62, 0.06, 0xf8f6ee)
    # Rotating clock hand showing exam countdown!
    frac = 1.0 - clamp(g.time_left / EXAM_TIME, 0.0, 1.0)
    ang = frac * 360.0
    cube(0.0, 3.68, -5.30, 0.04, 0.44, 0.04, 0xd83232, rz=-ang)

    # Teacher's front wooden desk / podium
    cube(-2.2, 0.46, -4.35, 1.55, 0.92, 0.78, 0x8e5c34)
    # Red apple on teacher's desk!
    sphere(-1.75, 0.99, -4.25, 0.09, 0xe03232)
    cube(-1.75, 1.09, -4.25, 0.03, 0.06, 0.03, 0x3b8a38)

    # Extra background desks in front corners for full classroom feel
    draw_desk(-1.62, -1.78, 0xb88652)
    draw_desk(1.62, -1.78, 0xb88652)

    # Draw the 3 cheating-target classmates & their desks!
    for cm in g.classmates:
        draw_classmate(cm)

    # Draw YOUR desk + live progress exam paper + animated scribbling pencil!
    draw_desk(0.0, 0.0, 0xd4a064)
    draw_exam_sheet(0.0, 0.805, -0.24, g.progress, highlight=False, shielded=False)

    # Your yellow #2 pencil on your desk (scribbles wildly while copying!)
    if g.copying:
        sx = math.sin(g.pencil_t) * 0.10
        sz = -0.24 + math.cos(g.pencil_t * 0.7) * 0.08
        cube(sx + 0.08, 0.88, sz, 0.032, 0.24, 0.032, 0xffcc28, rx=38, rz=-22)
        cube(sx + 0.12, 0.97, sz + 0.06, 0.036, 0.05, 0.036, 0xff8ea0, rx=38, rz=-22)
    else:
        cube(0.32, 0.82, -0.24, 0.032, 0.032, 0.28, 0xffcc28, ry=18)
        cube(0.36, 0.82, -0.11, 0.036, 0.036, 0.05, 0xff8ea0, ry=18)

    # Draw Mr. Hawkeye!
    draw_teacher()


def draw_hud():
    if g.state == "title":
        rect(30, 18, 260, 50, 0xd810141e)
        rect(30, 18, 260, 2, 0xffe058)
        rect(30, 66, 260, 2, 0xffe058)
        center_text("C H E A T", 25, 0xffe058)
        center_text("FINAL EXAM STEALTH COMEDY", 45, 0xe2eaf6)

        rect(20, 146, 280, 78, 0xd810141e)
        rect(20, 146, 280, 1, 0x70f098)
        center_text("LEAN (A/D or Q/E) + LOOK AT CLASSMATES", 154, 0x70f098, small=True)
        center_text("HOLD SPACE OR L-CLICK TO COPY ANSWERS", 166, 0xd8e4f4, small=True)
        center_text("SNAP BACK BEFORE MR. HAWKEYE SCANS YOU!", 178, 0xff8868, small=True)
        center_text("MOUSE: TURN HEAD   S: HEAD DOWN (SAFE)", 190, 0x9cd8f8, small=True)
        if int(t() * 2.6) % 2 == 0:
            center_text("CLICK OR PRESS SPACE TO START", 205, 0xffe058)
        if g.best_score > 0:
            center_text("BEST SCORE: " + str(g.best_score), 74, 0xffe058, small=True)
        return

    if g.state == "play":
        # Top-Left: EXAM PROGRESS bar + current letter grade
        rect(4, 4, 108, 26, 0xd010141e)
        rect(4, 4, 108, 1, 0x62d888)
        pct = int(g.progress)
        grade = "A+" if pct >= 90 else ("B" if pct >= 70 else ("C" if pct >= 50 else ("D" if pct >= 25 else "F")))
        text("EXAM " + str(pct) + "% (" + grade + ")", 9, 8, 0x70f098, small=True)
        rect(9, 18, 98, 7, 0x262c3a)
        fw = int(98 * clamp(g.progress / 100.0, 0.0, 1.0))
        if fw > 0:
            rect(9, 18, fw, 7, 0xffe058 if g.copying else 0x58d888)

        # Top-Center: Countdown Timer + Teacher Alert Pill
        tc = g.teacher
        urgent = g.time_left <= 8.0
        t_col = 0xff524a if (urgent and int(t() * 8.0) % 2 == 0) else 0xffffff
        rect(118, 4, 84, 26, 0xd010141e)
        if tc.state == "scan":
            border_c = 0xff3838
            st_txt = "SCANNING!!"
            st_col = 0xff4848
        elif tc.state == "alert":
            border_c = 0xffe048
            st_txt = "LOOKING UP!"
            st_col = 0xffe048
        elif tc.state == "sneeze":
            border_c = 0x70f098
            st_txt = "SNEEZING!"
            st_col = 0x70f098
        else:
            border_c = 0x58a8e8
            st_txt = "SAFE"
            st_col = 0x8cd8f8
        rect(118, 4, 84, 1, border_c)
        center_text(fmt_time(g.time_left) + "s", 8, t_col, small=True)
        center_text(st_txt, 19, st_col, small=True)

        # Top-Right: Stealth / Teacher quip / Close calls
        rect(208, 4, 108, 26, 0xd010141e)
        rect(208, 4, 108, 1, 0xc8a048)
        text("CLOSE CALLS: " + str(g.close_calls), 213, 8, 0xffe066, small=True)
        pos_txt = "LEANING!" if (abs(g.lean_x) > 0.22 or g.lean_z < -0.18) else "SEATED OK"
        pos_col = 0xffa858 if pos_txt == "LEANING!" else 0x70f098
        text(pos_txt, 213, 19, pos_col, small=True)

        # Teacher action ticker right under top bar
        rect(66, 33, 188, 11, 0xa810141e)
        center_text("MR. HAWKEYE: " + tc.quip, 36, 0xd8e2f0, small=True)

        # Danger meter bar if teacher spots you!
        if g.caught_meter > 0.04:
            rect(85, 48, 150, 12, 0xe028080a)
            rect(85, 48, 150, 1, 0xff4040)
            cw = int(146 * clamp(g.caught_meter, 0.0, 1.0))
            if cw > 0:
                rect(87, 50, cw, 8, 0xff3238)
            center_text("HE SEES YOU! SNAP BACK!", 51, 0xffffff, small=True)

        # Subtle center reticle
        rx_c, ry_c = 160, 120
        rc = 0x70f098 if g.copying else (0xffe058 if g.copy_target is not None else 0xc0cad8)
        rect(rx_c - 4, ry_c, 3, 1, rc)
        rect(rx_c + 2, ry_c, 3, 1, rc)
        rect(rx_c, ry_c - 4, 1, 3, rc)
        rect(rx_c, ry_c + 2, 1, 3, rc)

        # Contextual bottom prompt
        if g.copying:
            rect(62, 210, 196, 22, 0xd812281a)
            rect(62, 210, 196, 2, 0x70f098)
            dots = "." * (1 + int(t() * 6.0) % 3)
            center_text("COPYING " + g.copy_target.name + dots, 216, 0x70f098, small=True)
        elif g.copy_target is not None:
            if g.copy_target.shield_t > 0.0:
                rect(54, 210, 212, 22, 0xd8281c10)
                rect(54, 210, 212, 1, 0xffb84d)
                center_text("PAPER SHIELDED! LEAN OTHER SIDE!", 217, 0xffc860, small=True)
            else:
                rect(54, 210, 212, 22, 0xd8101824)
                rect(54, 210, 212, 1, 0xffe058)
                center_text("HOLD SPACE / CLICK TO COPY!", 217, 0xffe058, small=True)
        else:
            rect(44, 216, 232, 17, 0xb010141e)
            center_text("A/Q: LEAN LEFT   D/E: LEAN RIGHT   W: FRONT", 222, 0xc8d4e6, small=True)

        # Red edge pulse if inside teacher's active vision cone!
        if g.in_cone_now:
            bcol = 0xff3038 if (abs(g.lean_x) > 0.22 or g.lean_z < -0.18 or abs(g.yaw) > 25.0 or g.copying) else 0x80ff9838
            rect(0, 0, 320, 4, bcol)
            rect(0, 236, 320, 4, bcol)
            rect(0, 0, 4, 240, bcol)
            rect(316, 0, 4, 240, bcol)

        # Center popup banner
        if t() - g.pop_t < g.pop_dur and g.pop_msg:
            rect(56, 68, 208, 28, 0xd810141e)
            rect(56, 68, 208, 2, g.pop_col)
            center_text(g.pop_msg, 73, g.pop_col, small=True)
            center_text(g.pop_sub, 84, 0xdce4f0, small=True)
        return

    if g.state == "over":
        rect(32, 24, 256, 186, 0xe210141e)
        top_c = 0x70f098 if g.won else 0xff4848
        rect(32, 24, 256, 2, top_c)
        rect(32, 208, 256, 2, top_c)

        if g.won:
            center_text("A+ EXAM ACED!!", 34, 0x70f098)
            center_text("100% COPIED - ZERO DETENTION!", 52, 0xffe066, small=True)
        elif g.end_reason == "caught":
            center_text("BUSTED!! DETENTION!", 34, 0xff4848)
            center_text("MR. HAWKEYE CAUGHT YOU PEEKING!", 52, 0xffa878, small=True)
        else:
            center_text("PENCILS DOWN! TIME'S UP!", 34, 0xff9848)
            center_text("FINISHED ONLY " + str(int(g.progress)) + "% OF EXAM", 52, 0xd8e2f0, small=True)

        center_text("FINAL SCORE: " + str(g.score), 76, 0xffe066)
        center_text("EXAM PROGRESS: " + str(int(g.progress)) + "%", 98, 0xd8e2f0, small=True)
        center_text("TIME LEFT: " + fmt_time(g.time_left) + "s   CLOSE CALLS: " + str(g.close_calls), 112, 0x9cd8f8, small=True)
        center_text("BEST SCORE: " + str(g.best_score), 128, 0xc0cad8, small=True)

        if g.won:
            rank = "VALEDICTORIAN PHANTOM" if g.score >= 2800 else ("HONOR ROLL NINJA" if g.score >= 2200 else "SNEAKY SCHOLAR")
            rcol = 0x70f098
        else:
            rank = "GRADE: F- (SEE ME AFTER CLASS)"
            rcol = 0xff6258
        center_text(rank, 150, rcol, small=True)

        if (not HAS_CHALLENGE or not challenge_mode()) and (t() - g.over_t > 0.6):
            if int(t() * 2.5) % 2 == 0:
                center_text("CLICK OR SPACE TO RETRY EXAM", 180, 0xffe066)


def _draw():
    # Compute first-person seated camera (or dramatic busted zoom on Mr. Hawkeye!)
    if g.state == "title":
        ang = math.sin(g.title_t * 0.45) * 0.25
        cam(ang * 1.4, 1.56, 0.38, 0.0, 1.42, -3.5, 62.0)
    elif g.state == "over" and not g.won and g.end_reason == "caught":
        # Hilarious dramatic zoom onto Mr. Hawkeye's furious face!
        tc = g.teacher
        el = min(1.0, (t() - g.over_t) * 3.0)
        ex = lerp(g.lean_x, tc.x * 0.65, el)
        ey = lerp(1.36, 1.72, el)
        ez = lerp(0.12, tc.z + 1.45, el)
        shx = (rnd(2.0) - 1.0) * g.shake * 0.14
        shy = (rnd(2.0) - 1.0) * g.shake * 0.14
        cam(ex + shx, ey + shy, ez, tc.x, 1.78, tc.z, lerp(62.0, 42.0, el))
    else:
        ex, ey, ez = player_eye_pos()
        if g.shake > 0.01:
            ex += (rnd(2.0) - 1.0) * g.shake * 0.08
            ey += (rnd(2.0) - 1.0) * g.shake * 0.06
        yr = math.radians(g.yaw)
        pr = math.radians(g.pitch)
        cp = math.cos(pr)
        dx = math.sin(yr) * cp
        dy = math.sin(pr)
        dz = -math.cos(yr) * cp
        cam(ex, ey, ez, ex + dx * 4.0, ey + dy * 4.0, ez + dz * 4.0, 64.0)

    draw_classroom()

    # Screen flash border on close call / busted
    if g.flash > 0.02:
        tb = int(3 + g.flash * 12)
        rect(0, 0, 320, tb, g.flash_col)
        rect(0, 240 - tb, 320, tb, g.flash_col)
        rect(0, 0, tb, 240, g.flash_col)
        rect(320 - tb, 0, tb, 240, g.flash_col)

    draw_hud()
