# POOL NOODLE SOULS
# Gamer Mode Pt 1: Ant-Hill Kid vs Dad, Lord of the Lawn!
#   WASD / Arrows: Move (auto-locked onto Dad)
#   Space / Shift: Dodge Roll (with i-frames)
#   Left-Click / Z: Light Pool-Noodle Swing
#   Right-Click / X: Heavy Pool-Noodle Slam
#   Q / R: Sip Juice Box (2 heals)
import math

ARENA_R = 11.2
PLAYER_MAX_HP = 100
PLAYER_MAX_STAM = 100.0
BOSS_MAX_HP = 360
BOSS_MAX_POISE = 100.0
TIME_LIMIT = 120.0


class State:
    pass


g = State()
g.best_score = 0


# ============================================================================
# MATH & HUD HELPERS
# ============================================================================

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def lerp(a, b, k):
    return a + (b - a) * k


def lerp_angle(a, b, k):
    d = ((b - a + 180.0) % 360.0) - 180.0
    return a + d * k


def fmt_time(sec):
    s = max(0.0, sec)
    tenths = int(round(s * 10.0))
    return str(tenths // 10) + "." + str(tenths % 10)


def center_x(s, small=False):
    cw = 4 if small else 7
    return int(160 - (len(s) * cw) * 0.5)


def shadow_text(s, x, y, col, small=False):
    text(s, int(x) + 1, int(y) + 1, 0x0a0d14, small=small)
    text(s, int(x), int(y), col, small=small)


def center_text(s, y, col, small=False):
    shadow_text(s, center_x(s, small), y, col, small=small)


def safe_sfx(name, vol=0.8):
    try:
        sfx(name, vol)
    except Exception:
        pass


def submit_highscore(score, detail):
    if challenge_mode():
        challenge_submit(int(score), detail)


def add_popup(msg, x, y, col, life=0.9):
    g.popups.append([msg, float(x), float(y), col, 0.0, life])


def spawn_fx(x, y, z, col, count=8, spd=3.5, size=0.14, life=0.45):
    for _ in range(count):
        ang = rnd(6.283)
        up = 1.2 + rnd(spd)
        hr = 0.5 + rnd(spd)
        g.fx.append([
            x, y, z,
            math.cos(ang) * hr, up, math.sin(ang) * hr,
            col, size * (0.7 + rnd(0.6)), 0.0, life * (0.7 + rnd(0.5))
        ])


def spawn_ring(x, z, r_start, r_end, col, life=0.35):
    g.rings.append([x, z, r_start, r_end, col, 0.0, life])


# ============================================================================
# MODULAR GAME LIFECYCLE (reusable by Gamer Mode Gauntlet)
# ============================================================================

def reset_arena():
    g.elapsed = 0.0
    g.score = 0
    g.won = False
    g.over_t = 0.0
    g.shake = 0.0
    g.hitstop = 0.0
    g.hurt_flash = 0.0
    g.banner_msg = ""
    g.banner_col = 0xffdf48
    g.banner_t = 0.0

    # Player state
    g.px, g.py, g.pz = 0.0, 0.0, 5.2
    g.p_yaw = 0.0
    g.p_hp = PLAYER_MAX_HP
    g.p_hp_disp = float(PLAYER_MAX_HP)
    g.p_stam = PLAYER_MAX_STAM
    g.p_stam_delay = 0.0
    g.p_juice = 2
    g.p_state = "idle"      # idle, roll, light, heavy, sip, hurt
    g.p_state_t = 0.0
    g.p_state_len = 0.0
    g.p_roll_dx = 0.0
    g.p_roll_dz = -1.0
    g.p_iframe = 0.0
    g.p_combo = 0
    g.p_hit_done = False
    g.p_walk_t = 0.0
    g.p_moving = False
    g.p_dodge_rewarded = False
    g.perfect_dodges = 0
    g.hits_landed = 0

    # Boss (Dad) state
    g.bx, g.by, g.bz = 0.0, 0.0, -4.0
    g.b_yaw = 180.0
    g.b_hp = BOSS_MAX_HP
    g.b_hp_disp = float(BOSS_MAX_HP)
    g.b_poise = 0.0
    g.b_phase = 1
    g.b_state = "stalk"     # stalk, windup, active, recover, stagger, phase2, dead
    g.b_state_t = 0.0
    g.b_state_len = 0.0
    g.b_atk = ""            # bear_hug, tickle_flurry, patio_slam
    g.b_atk_cd = 1.15
    g.b_last_atk = ""
    g.b_hit_id = 0
    g.b_last_hit_id = -1
    g.b_swipe_idx = 0
    g.b_lunge_dx = 0.0
    g.b_lunge_dz = 1.0
    g.b_flash = 0.0
    g.b_walk_t = 0.0
    g.b_strafe_dir = 1.0
    g.b_strafe_t = 1.4
    g.b_crit_ready = False

    # Camera smooth state
    g.cx, g.cy, g.cz = 0.6, 3.0, 9.8
    g.tx, g.ty, g.tz = 0.0, 1.3, -1.0

    # Effects & popups
    g.fx = []
    g.rings = []
    g.popups = []

    # Edge-triggered keys
    g.prev_q = False
    g.prev_r = False
    g.prev_shift = False
    g.prev_e = False


def init_game():
    clear_fx()
    stop_sounds()
    g.mode = "title"
    reset_arena()


def start_run():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.mode = "play"
    reset_arena()
    show_banner("DAD, LORD OF THE LAWN", 0xffdf48, 1.8)
    safe_sfx("telegraph", 0.75)


def show_banner(msg, col=0xffdf48, dur=1.2):
    g.banner_msg = msg
    g.banner_col = col
    g.banner_t = dur


def compute_score(won):
    if won:
        speed_bonus = max(0, int((90.0 - g.elapsed) * 35.0))
        hp_bonus = int(g.p_hp * 12)
        dodge_bonus = g.perfect_dodges * 150
        return 3000 + speed_bonus + hp_bonus + dodge_bonus
    dmg_pct = clamp((BOSS_MAX_HP - g.b_hp) / float(BOSS_MAX_HP), 0.0, 1.0)
    return int(dmg_pct * 950.0) + g.perfect_dodges * 60


def finish_run(won):
    g.mode = "over"
    g.won = won
    g.over_t = t()
    g.score = compute_score(won)
    if g.score > g.best_score:
        g.best_score = g.score
    if won:
        g.b_state = "dead"
        g.b_state_t = 0.0
        safe_sfx("victory", 0.9)
        detail = "WIN " + fmt_time(g.elapsed) + "s"
    else:
        safe_sfx("defeat", 0.9)
        pct = int(round((BOSS_MAX_HP - g.b_hp) * 100.0 / BOSS_MAX_HP))
        detail = str(pct) + "% DMG"
    submit_highscore(g.score, detail)


# ============================================================================
# COMBAT & AI UPDATE
# ============================================================================

def vec_to_boss():
    dx = g.bx - g.px
    dz = g.bz - g.pz
    dist = math.sqrt(dx * dx + dz * dz)
    if dist < 0.001:
        return 0.0, -1.0, 0.001
    return dx / dist, dz / dist, dist


def clamp_arena(x, z, pad=0.75):
    r = math.sqrt(x * x + z * z)
    lim = ARENA_R - pad
    if r > lim and r > 0.001:
        s = lim / r
        return x * s, z * s
    return x, z


def damage_boss(dmg, poise_dmg, heavy=False):
    if g.b_state == "dead" or g.mode != "play":
        return
    crit = False
    if g.b_state == "stagger" and g.b_crit_ready:
        dmg = int(dmg * 1.55)
        g.b_crit_ready = False
        crit = True
    g.b_hp = max(0, g.b_hp - dmg)
    g.b_flash = 0.16
    g.hits_landed += 1
    g.shake = max(g.shake, 0.42 if (heavy or crit) else 0.22)
    g.hitstop = 0.055 if (heavy or crit) else 0.025
    safe_sfx("bonk", 0.95 if (heavy or crit) else 0.8)

    col = 0xffdf48 if crit else (0x52f2ff if heavy else 0x80ff88)
    spawn_fx(g.bx, 1.4, g.bz, col, 12 if heavy else 7, 4.2, 0.16, 0.42)
    lbl = ("CRIT BONK! -" if crit else ("BONK! -" if heavy else "-")) + str(dmg)
    add_popup(lbl, 160 + (rnd(28) - 14), 86, col, 0.8)

    if g.b_hp <= 0:
        spawn_fx(g.bx, 1.3, g.bz, 0xffdf48, 22, 5.5, 0.2, 0.85)
        spawn_ring(g.bx, g.bz, 0.5, 5.0, 0xffdf48, 0.55)
        finish_run(True)
        return

    # Phase 2 trigger at 50% HP
    if g.b_phase == 1 and g.b_hp <= BOSS_MAX_HP * 0.5:
        g.b_phase = 2
        g.b_state = "phase2"
        g.b_state_t = 0.0
        g.b_state_len = 0.95
        g.b_poise = 0.0
        g.shake = 0.5
        show_banner("PHASE 2: FULL DAD MODE!", 0xff8838, 1.8)
        spawn_ring(g.bx, g.bz, 0.4, 5.2, 0xff8838, 0.5)
        safe_sfx("stagger", 0.9)
        return

    # Poise / Stagger
    if g.b_state not in ("stagger", "phase2"):
        g.b_poise += poise_dmg
        if g.b_poise >= BOSS_MAX_POISE:
            g.b_poise = 0.0
            g.b_state = "stagger"
            g.b_state_t = 0.0
            g.b_state_len = 1.65
            g.b_crit_ready = True
            show_banner("DAD STAGGERED! HEAVY BONK!", 0x52f2ff, 1.4)
            spawn_fx(g.bx, 2.0, g.bz, 0xffdf48, 14, 3.8, 0.14, 0.6)
            safe_sfx("stagger", 0.9)


def try_hit_player(dmg, kb, hit_id, msg):
    if g.mode != "play":
        return
    if g.b_last_hit_id == hit_id:
        return
    # Check i-frames (perfect dodge!)
    if g.p_iframe > 0.0:
        if not g.p_dodge_rewarded:
            g.p_dodge_rewarded = True
            g.perfect_dodges += 1
            g.p_stam = min(PLAYER_MAX_STAM, g.p_stam + 26.0)
            safe_sfx("dodge", 0.82)
            add_popup("NICE ROLL! +150", 160, 148, 0x62f29c, 0.85)
            spawn_fx(g.px, 0.7, g.pz, 0x62f29c, 8, 3.2, 0.12, 0.35)
        return

    g.b_last_hit_id = hit_id
    g.p_hp = max(0, g.p_hp - dmg)
    g.hurt_flash = 0.32
    g.shake = 0.48
    g.hitstop = 0.045
    safe_sfx("hurt", 0.92)
    add_popup(msg + " -" + str(dmg), 160, 128, 0xff5262, 0.9)
    spawn_fx(g.px, 1.0, g.pz, 0xff5262, 12, 3.8, 0.14, 0.45)

    # Knockback away from Dad
    fx, fz, _ = vec_to_boss()
    g.p_roll_dx = -fx
    g.p_roll_dz = -fz
    g.p_state = "hurt"
    g.p_state_t = 0.0
    g.p_state_len = 0.34
    g.p_iframe = 0.42
    if g.p_hp <= 0:
        finish_run(False)


def update_player(d):
    fx, fz, dist = vec_to_boss()
    rx, rz = -fz, fx

    # Edge-detected extra keys
    q_now = key("q")
    r_now = key("r")
    sh_now = key("shift")
    e_now = key("e")
    q_p = q_now and not g.prev_q
    r_p = r_now and not g.prev_r
    sh_p = sh_now and not g.prev_shift
    e_p = e_now and not g.prev_e
    g.prev_q, g.prev_r, g.prev_shift, g.prev_e = q_now, r_now, sh_now, e_now

    # Movement input relative to lock-on
    in_r = (1.0 if (key("d") or key("right")) else 0.0) - (1.0 if (key("a") or key("left")) else 0.0)
    in_f = (1.0 if (key("w") or key("up")) else 0.0) - (1.0 if (key("s") or key("down")) else 0.0)
    mv_x = fx * in_f + rx * in_r
    mv_z = fz * in_f + rz * in_r
    mv_len = math.sqrt(mv_x * mv_x + mv_z * mv_z)
    if mv_len > 0.001:
        mv_x /= mv_len
        mv_z /= mv_len

    roll_pressed = btnp(4) or sh_p
    light_pressed = mouse_btnp(0) or keyp("z") or keyp("j")
    heavy_pressed = mouse_btnp(1) or btnp(5) or e_p
    sip_pressed = q_p or r_p

    g.p_iframe = max(0.0, g.p_iframe - d)

    # Stamina regeneration
    if g.p_stam_delay > 0.0:
        g.p_stam_delay -= d
    elif g.p_state == "idle":
        g.p_stam = min(PLAYER_MAX_STAM, g.p_stam + 34.0 * d)

    # Actions when idle
    if g.p_state == "idle":
        if roll_pressed and g.p_stam >= 20.0:
            g.p_stam = max(0.0, g.p_stam - 24.0)
            g.p_stam_delay = 0.42
            g.p_state = "roll"
            g.p_state_t = 0.0
            g.p_state_len = 0.40
            g.p_iframe = 0.30
            g.p_dodge_rewarded = False
            if mv_len > 0.01:
                g.p_roll_dx, g.p_roll_dz = mv_x, mv_z
            else:
                g.p_roll_dx, g.p_roll_dz = rx, rz
            g.p_yaw = math.degrees(math.atan2(g.p_roll_dx, -g.p_roll_dz))
            safe_sfx("roll", 0.72)
            spawn_fx(g.px, 0.15, g.pz, 0xc8d8a8, 5, 2.2, 0.12, 0.3)

        elif heavy_pressed and g.p_stam >= 26.0:
            g.p_stam = max(0.0, g.p_stam - 32.0)
            g.p_stam_delay = 0.62
            g.p_state = "heavy"
            g.p_state_t = 0.0
            g.p_state_len = 0.64
            g.p_hit_done = False
            safe_sfx("heavy", 0.85)

        elif light_pressed and g.p_stam >= 12.0:
            g.p_stam = max(0.0, g.p_stam - 15.0)
            g.p_stam_delay = 0.42
            g.p_state = "light"
            g.p_state_t = 0.0
            g.p_state_len = 0.36
            g.p_combo = 1 - g.p_combo
            g.p_hit_done = False
            safe_sfx("whoosh", 0.78)

        elif sip_pressed and g.p_juice > 0 and g.p_hp < PLAYER_MAX_HP:
            g.p_juice -= 1
            g.p_state = "sip"
            g.p_state_t = 0.0
            g.p_state_len = 0.48
            g.p_hit_done = False
            safe_sfx("dodge", 0.7)

    # State progression
    g.p_moving = False
    if g.p_state == "idle":
        spd = 5.2
        if mv_len > 0.01:
            g.px += mv_x * spd * d
            g.pz += mv_z * spd * d
            g.p_walk_t += d * 8.5
            g.p_moving = True
        target_yaw = math.degrees(math.atan2(fx, -fz))
        g.p_yaw = lerp_angle(g.p_yaw, target_yaw, min(1.0, d * 14.0))

    elif g.p_state == "roll":
        g.p_state_t += d
        prog = g.p_state_t / g.p_state_len
        r_spd = 9.8 if prog < 0.72 else 4.2
        g.px += g.p_roll_dx * r_spd * d
        g.pz += g.p_roll_dz * r_spd * d
        if g.p_state_t >= g.p_state_len:
            g.p_state = "idle"

    elif g.p_state == "light":
        g.p_state_t += d
        target_yaw = math.degrees(math.atan2(fx, -fz))
        g.p_yaw = lerp_angle(g.p_yaw, target_yaw, min(1.0, d * 18.0))
        if g.p_state_t < 0.14:
            g.px += fx * 2.2 * d
            g.pz += fz * 2.2 * d
        if not g.p_hit_done and g.p_state_t >= 0.13:
            g.p_hit_done = True
            _, _, ndist = vec_to_boss()
            if ndist <= 3.15:
                damage_boss(18, 17.0, False)
        if g.p_state_t >= g.p_state_len:
            g.p_state = "idle"

    elif g.p_state == "heavy":
        g.p_state_t += d
        target_yaw = math.degrees(math.atan2(fx, -fz))
        g.p_yaw = lerp_angle(g.p_yaw, target_yaw, min(1.0, d * 14.0))
        if 0.18 < g.p_state_t < 0.36:
            g.px += fx * 3.8 * d
            g.pz += fz * 3.8 * d
        if not g.p_hit_done and g.p_state_t >= 0.33:
            g.p_hit_done = True
            _, _, ndist = vec_to_boss()
            if ndist <= 3.55:
                damage_boss(42, 44.0, True)
            else:
                spawn_fx(g.px + fx * 1.8, 0.15, g.pz + fz * 1.8, 0x52f2ff, 6, 2.5, 0.12, 0.3)
        if g.p_state_t >= g.p_state_len:
            g.p_state = "idle"

    elif g.p_state == "sip":
        g.p_state_t += d
        if not g.p_hit_done and g.p_state_t >= 0.24:
            g.p_hit_done = True
            heal = min(40, PLAYER_MAX_HP - g.p_hp)
            g.p_hp += heal
            add_popup("JUICE! +" + str(heal), 160, 145, 0x62f29c, 0.9)
            spawn_fx(g.px, 1.0, g.pz, 0x62f29c, 10, 3.0, 0.12, 0.45)
        if g.p_state_t >= g.p_state_len:
            g.p_state = "idle"

    elif g.p_state == "hurt":
        g.p_state_t += d
        g.px += g.p_roll_dx * 5.2 * (1.0 - g.p_state_t / g.p_state_len) * d
        g.pz += g.p_roll_dz * 5.2 * (1.0 - g.p_state_t / g.p_state_len) * d
        if g.p_state_t >= g.p_state_len:
            g.p_state = "idle"

    # Keep inside arena & soft separation from Dad (unless rolling through!)
    g.px, g.pz = clamp_arena(g.px, g.pz, 0.7)
    if g.p_state != "roll":
        dx = g.px - g.bx
        dz = g.pz - g.bz
        dd = math.sqrt(dx * dx + dz * dz)
        min_d = 1.25
        if 0.001 < dd < min_d:
            push = (min_d - dd) / dd
            g.px += dx * push
            g.pz += dz * push
            g.px, g.pz = clamp_arena(g.px, g.pz, 0.7)


def pick_boss_attack(dist):
    choices = []
    if dist < 4.0:
        choices = ["tickle_flurry", "patio_slam", "bear_hug"]
    elif dist < 7.2:
        choices = ["bear_hug", "patio_slam", "tickle_flurry"]
    else:
        choices = ["bear_hug", "bear_hug", "patio_slam"]
    atk = choices[int(rnd(len(choices))) % len(choices)]
    if atk == g.b_last_atk and rnd(1.0) < 0.65:
        atk = choices[(choices.index(atk) + 1) % len(choices)]
    g.b_last_atk = atk
    return atk


def start_boss_attack(atk):
    p2 = (g.b_phase == 2)
    g.b_atk = atk
    g.b_state = "windup"
    g.b_state_t = 0.0
    g.b_swipe_idx = 0
    safe_sfx("telegraph", 0.82)

    if atk == "bear_hug":
        g.b_state_len = 0.62 if p2 else 0.76
        show_banner("BEAR HUG!", 0xff6b48, 0.85)
    elif atk == "tickle_flurry":
        g.b_state_len = 0.50 if p2 else 0.62
        show_banner("TICKLE FURY!", 0xffdf48, 0.85)
    else:
        g.b_state_len = 0.72 if p2 else 0.86
        show_banner("BIG HUG SLAM!", 0xff4878, 0.9)


def update_boss(d):
    if g.b_state == "dead":
        g.b_state_t += d
        return

    g.b_flash = max(0.0, g.b_flash - d)
    dx = g.px - g.bx
    dz = g.pz - g.bz
    dist = math.sqrt(dx * dx + dz * dz)
    ux = dx / dist if dist > 0.001 else 0.0
    uz = dz / dist if dist > 0.001 else 1.0
    target_yaw = math.degrees(math.atan2(ux, -uz))
    p2 = (g.b_phase == 2)

    if g.b_state == "phase2":
        g.b_state_t += d
        g.b_yaw = lerp_angle(g.b_yaw, target_yaw, min(1.0, d * 8.0))
        if g.b_state_t >= g.b_state_len:
            g.b_state = "stalk"
            g.b_atk_cd = 0.45
        return

    if g.b_state == "stagger":
        g.b_state_t += d
        if g.b_state_t >= g.b_state_len:
            g.b_state = "stalk"
            g.b_atk_cd = 0.55
            g.b_crit_ready = False
        return

    if g.b_state == "stalk":
        g.b_yaw = lerp_angle(g.b_yaw, target_yaw, min(1.0, d * 7.0))
        g.b_atk_cd -= d
        g.b_strafe_t -= d
        if g.b_strafe_t <= 0.0:
            g.b_strafe_t = 1.1 + rnd(1.0)
            g.b_strafe_dir = -g.b_strafe_dir

        spd = 3.55 if p2 else 2.85
        if dist > 2.8:
            g.bx += ux * spd * d
            g.bz += uz * spd * d
            g.b_walk_t += d * (7.2 if p2 else 5.8)
        else:
            # Menacing side-step
            sx, sz = -uz * g.b_strafe_dir, ux * g.b_strafe_dir
            g.bx += sx * (spd * 0.55) * d
            g.bz += sz * (spd * 0.55) * d
            g.b_walk_t += d * 4.5
        g.bx, g.bz = clamp_arena(g.bx, g.bz, 1.0)

        if g.b_atk_cd <= 0.0 and dist < 9.5:
            start_boss_attack(pick_boss_attack(dist))

    elif g.b_state == "windup":
        g.b_state_t += d
        # Track player during early telegraph, then lock direction for fair dodging!
        if g.b_state_t < g.b_state_len * 0.72:
            g.b_yaw = lerp_angle(g.b_yaw, target_yaw, min(1.0, d * 10.0))
            g.b_lunge_dx, g.b_lunge_dz = ux, uz
        if g.b_state_t >= g.b_state_len:
            g.b_state = "active"
            g.b_state_t = 0.0
            g.b_hit_id += 1
            if g.b_atk == "bear_hug":
                g.b_state_len = 0.36
                safe_sfx("whoosh", 0.85)
            elif g.b_atk == "tickle_flurry":
                g.b_state_len = 0.88 if p2 else 0.64
                g.b_swipe_idx = 0
                safe_sfx("whoosh", 0.8)
            else:
                g.b_state_len = 0.24
                g.shake = max(g.shake, 0.35)
                spawn_ring(g.bx, g.bz, 0.6, 3.65, 0xff8040, 0.35)
                spawn_fx(g.bx, 0.25, g.bz, 0xffe060, 14, 4.5, 0.16, 0.45)
                safe_sfx("heavy", 0.92)

    elif g.b_state == "active":
        g.b_state_t += d
        if g.b_atk == "bear_hug":
            l_spd = 13.5 if p2 else 11.5
            g.bx += g.b_lunge_dx * l_spd * d
            g.bz += g.b_lunge_dz * l_spd * d
            g.bx, g.bz = clamp_arena(g.bx, g.bz, 1.0)
            # Hitbox right in front of Dad
            hx = g.bx + g.b_lunge_dx * 0.9
            hz = g.bz + g.b_lunge_dz * 0.9
            hd = math.sqrt((g.px - hx) ** 2 + (g.pz - hz) ** 2)
            if hd < 1.65:
                try_hit_player(28, 6.0, g.b_hit_id, "BEAR HUGGED!")

        elif g.b_atk == "tickle_flurry":
            # 2 swipes in P1, 3 swipes in P2
            n_swipes = 3 if p2 else 2
            step_len = g.b_state_len / n_swipes
            idx = int(g.b_state_t / step_len)
            if idx >= n_swipes:
                idx = n_swipes - 1
            if idx != g.b_swipe_idx:
                g.b_swipe_idx = idx
                g.b_hit_id += 1
                g.b_lunge_dx, g.b_lunge_dz = ux, uz
                g.b_yaw = target_yaw
                safe_sfx("whoosh", 0.78)
            sub_t = g.b_state_t - idx * step_len
            if sub_t < step_len * 0.55:
                g.bx += g.b_lunge_dx * (5.2 if p2 else 4.2) * d
                g.bz += g.b_lunge_dz * (5.2 if p2 else 4.2) * d
                g.bx, g.bz = clamp_arena(g.bx, g.bz, 1.0)
                hx = g.bx + g.b_lunge_dx * 1.15
                hz = g.bz + g.b_lunge_dz * 1.15
                hd = math.sqrt((g.px - hx) ** 2 + (g.pz - hz) ** 2)
                if hd < 1.75:
                    try_hit_player(20, 4.5, g.b_hit_id, "TICKLED!")

        elif g.b_atk == "patio_slam":
            if g.b_state_t < 0.16 and dist < 3.65:
                try_hit_player(32, 7.0, g.b_hit_id, "PATIO SLAM!")

        if g.b_state_t >= g.b_state_len:
            g.b_state = "recover"
            g.b_state_t = 0.0
            if g.b_atk == "patio_slam":
                g.b_state_len = 0.72 if p2 else 0.88
            elif g.b_atk == "bear_hug":
                g.b_state_len = 0.58 if p2 else 0.74
            else:
                g.b_state_len = 0.52 if p2 else 0.66

    elif g.b_state == "recover":
        g.b_state_t += d
        if g.b_state_t >= g.b_state_len:
            g.b_state = "stalk"
            g.b_atk_cd = (0.55 + rnd(0.45)) if p2 else (0.85 + rnd(0.55))


def update_fx(d):
    alive_fx = []
    for p in g.fx:
        p[8] += d
        if p[8] < p[9]:
            p[0] += p[3] * d
            p[1] += p[4] * d
            p[2] += p[5] * d
            p[4] -= 11.0 * d
            if p[1] < 0.06:
                p[1] = 0.06
                p[4] *= -0.25
            alive_fx.append(p)
    g.fx = alive_fx

    alive_rings = []
    for r in g.rings:
        r[5] += d
        if r[5] < r[6]:
            alive_rings.append(r)
    g.rings = alive_rings

    alive_pop = []
    for p in g.popups:
        p[4] += d
        p[2] -= d * 24.0
        if p[4] < p[5]:
            alive_pop.append(p)
    g.popups = alive_pop


def update_camera(d):
    if g.mode == "title":
        ang = 0.55 + math.sin(t() * 0.45) * 0.35
        g.cx = math.sin(ang) * 11.0
        g.cy = 3.2
        g.cz = math.cos(ang) * 11.0 + 1.2
        g.tx, g.ty, g.tz = 0.0, 1.25, 0.8
        return

    fx, fz, dist = vec_to_boss()
    rx, rz = -fz, fx
    back = clamp(4.6 + dist * 0.08, 4.4, 5.8)
    des_cx = g.px - fx * back + rx * 0.75
    des_cy = 2.75 + dist * 0.05
    des_cz = g.pz - fz * back + rz * 0.75

    # Keep camera nicely inside backyard fence visual space
    des_cx, des_cz = clamp_arena(des_cx, des_cz, -1.2)
    des_tx = g.px * 0.36 + g.bx * 0.64
    des_ty = 1.28
    des_tz = g.pz * 0.36 + g.bz * 0.64

    k = min(1.0, d * 8.5)
    g.cx = lerp(g.cx, des_cx, k)
    g.cy = lerp(g.cy, des_cy, k)
    g.cz = lerp(g.cz, des_cz, k)
    g.tx = lerp(g.tx, des_tx, k)
    g.ty = lerp(g.ty, des_ty, k)
    g.tz = lerp(g.tz, des_tz, k)


def update_game(d):
    g.shake = max(0.0, g.shake - d * 2.3)
    g.hurt_flash = max(0.0, g.hurt_flash - d)
    if g.banner_t > 0.0:
        g.banner_t = max(0.0, g.banner_t - d)

    # Trailing health bars
    g.b_hp_disp = lerp(g.b_hp_disp, float(g.b_hp), min(1.0, d * 4.5))
    g.p_hp_disp = lerp(g.p_hp_disp, float(g.p_hp), min(1.0, d * 6.0))

    update_fx(d)

    if g.mode == "title":
        update_camera(d)
        if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
            start_run()
        return

    if g.mode == "over":
        update_boss(d)
        update_camera(d)
        if not challenge_mode() and t() - g.over_t > 0.6:
            if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
                start_run()
        return

    if g.hitstop > 0.0:
        g.hitstop -= d
        update_camera(d)
        return

    g.elapsed += d
    if g.elapsed >= TIME_LIMIT:
        finish_run(False)
        return

    update_player(d)
    update_boss(d)
    update_camera(d)


# ============================================================================
# 3D RENDERING: BACKYARD ARENA, ANT-HILL KID, DAD BOSS
# ============================================================================

def draw_arena():
    # Golden late-afternoon backyard sky
    cls(0x6eb8e8)
    fog(0x88c8ec, 20.0, 48.0)
    light(-0.35, -1.0, -0.45, 0.48)

    # Lush lawn & subtle mowed grass stripes
    plane(0, 0, 0, 42, 42, 0x4ca648, tex=False)
    for i in range(-5, 6):
        if i % 2 == 0:
            cube(i * 2.2, 0.01, 0, 1.1, 0.02, 23.0, 0x56b650)

    # Subtle stone patio circle accent in center
    cyl(0, 0.0, 0, 2.6, 0.03, 0x62be58)

    # Wooden backyard fence ring (16 segments)
    n_seg = 16
    for i in range(n_seg):
        a0 = (i / float(n_seg)) * 6.283185
        a1 = ((i + 1) / float(n_seg)) * 6.283185
        am = (a0 + a1) * 0.5
        fx = math.sin(am) * (ARENA_R + 0.35)
        fz = math.cos(am) * (ARENA_R + 0.35)
        deg = math.degrees(am)
        seg_w = 2.0 * (ARENA_R + 0.35) * math.sin(3.14159 / n_seg) + 0.22
        cube(fx, 1.05, fz, seg_w, 2.1, 0.18, 0x9c6a3e if i % 2 == 0 else 0x8e5f36, ry=-deg)
        # Fence post
        px = math.sin(a0) * (ARENA_R + 0.32)
        pz = math.cos(a0) * (ARENA_R + 0.32)
        cube(px, 1.18, pz, 0.28, 2.36, 0.28, 0x6b4424)

    # House back facade & wooden patio deck behind north fence (-Z)
    cube(0, 3.6, -16.0, 18.0, 7.2, 5.0, 0xe2d4b8)
    cube(0, 7.6, -16.0, 19.2, 1.4, 6.2, 0x6c4a3a)
    # Sliding glass patio door + windows
    cube(0, 2.2, -13.45, 3.6, 3.0, 0.15, 0x8cc8e8)
    cube(0, 2.2, -13.38, 0.14, 3.0, 0.12, 0xffffff)
    cube(-5.5, 3.8, -13.45, 2.0, 1.6, 0.15, 0x8cc8e8)
    cube(5.5, 3.8, -13.45, 2.0, 1.6, 0.15, 0x8cc8e8)
    # Raised patio deck & Dad's charcoal grill
    cube(0, 0.35, -12.6, 9.0, 0.7, 2.8, 0x8a5832)
    cyl(-3.0, 0.7, -12.2, 0.55, 0.9, 0x22262e)
    sphere(-3.0, 1.62, -12.2, 0.55, 0x2d323c)
    cube(-3.0, 2.2, -12.2, 0.25, 0.08, 0.08, 0xd8d8d8)

    # Kiddie pool prop outside fence on east side
    cyl(10.2, 0.02, -5.2, 1.55, 0.38, 0x2ea2e8)
    cyl(10.2, 0.05, -5.2, 1.38, 0.30, 0x70d8ff)

    # Backyard trees around outer perimeter
    for tx, tz, th, col in [
        (-13.8, -8.0, 4.4, 0x2e7d34),
        (-14.2, 3.5, 4.0, 0x388e3c),
        (14.0, -7.5, 4.6, 0x2b7632),
        (14.5, 4.2, 4.1, 0x3b963e),
        (-9.5, 13.5, 3.9, 0x308236),
        (9.2, 13.8, 4.2, 0x2b7632),
    ]:
        cyl(tx, 0.0, tz, 0.38, th * 0.52, 0x6b4528)
        sphere(tx, th * 0.68, tz, 1.75, col)
        sphere(tx + 0.7, th * 0.58, tz + 0.4, 1.2, col)


def local_to_world(ox, oy, oz, yaw_deg, lx, ly, lz):
    r = math.radians(yaw_deg)
    c = math.cos(r)
    s = math.sin(r)
    return ox + lx * c - lz * s, oy + ly, oz + lx * s + lz * c


def lcube(ox, oy, oz, yw, lx, ly, lz, sx, sy, sz, col, rx=0.0, rz=0.0):
    wx, wy, wz = local_to_world(ox, oy, oz, yw, lx, ly, lz)
    cube(wx, wy, wz, sx, sy, sz, col, rx=rx, ry=yw, rz=rz)


def lsphere(ox, oy, oz, yw, lx, ly, lz, rad, col):
    wx, wy, wz = local_to_world(ox, oy, oz, yw, lx, ly, lz)
    sphere(wx, wy, wz, rad, col)


def draw_player_noodle(ox, oy, oz, yw, bob):
    noodle_col = 0x26e8ff
    noodle_glow = 0x90ffff
    swing_ang = -25.0
    pitch_ang = 18.0
    if g.p_state == "light":
        p = g.p_state_t / g.p_state_len
        if g.p_combo == 0:
            swing_ang = lerp(75.0, -105.0, clamp(p * 1.45, 0.0, 1.0))
        else:
            swing_ang = lerp(-105.0, 75.0, clamp(p * 1.45, 0.0, 1.0))
        pitch_ang = 85.0
    elif g.p_state == "heavy":
        p = g.p_state_t / g.p_state_len
        if p < 0.42:
            pitch_ang = lerp(15.0, -45.0, p / 0.42)
            swing_ang = 0.0
            noodle_col = 0x62f8ff
        elif p < 0.65:
            pitch_ang = lerp(-45.0, 108.0, (p - 0.42) / 0.23)
            swing_ang = 0.0
            noodle_col = 0xffe448
        else:
            pitch_ang = lerp(108.0, 20.0, (p - 0.65) / 0.35)
            swing_ang = 0.0

    rax, ray, raz = local_to_world(ox, oy, oz, yw, 0.30, 0.78 + bob, -0.12)
    cube(rax, ray, raz, 0.14, 0.36, 0.14, 0xf2c29b, ry=yw)

    sy_rad = math.radians(yw + swing_ang)
    sp_rad = math.radians(pitch_ang)
    dir_h = math.sin(sp_rad)
    dir_y = math.cos(sp_rad)
    n_fx = math.sin(sy_rad) * dir_h
    n_fz = -math.cos(sy_rad) * dir_h
    swinging = g.p_state in ("light", "heavy")
    for seg in range(6):
        dist_s = 0.18 + seg * 0.24
        bend = 0.032 * seg * seg if swinging else 0.01 * seg
        col_s = noodle_glow if (seg == 5 and swinging) else noodle_col
        cube(rax + n_fx * dist_s, ray + dir_y * dist_s - bend, raz + n_fz * dist_s,
             0.16, 0.30, 0.16, col_s, rx=pitch_ang, ry=yw + swing_ang)


def draw_player():
    ox, oy, oz = g.px, g.py, g.pz
    yw = g.p_yaw
    now = t()
    bob = math.sin(g.p_walk_t) * 0.05 if g.p_moving else math.sin(now * 3.0) * 0.02

    # Ground shadow
    cyl(ox, 0.02, oz, 0.42, 0.02, 0x2d6b2a)

    if g.p_state == "roll":
        prog = g.p_state_t / g.p_state_len
        oy += math.sin(prog * 3.14159) * 0.45
        c_tuck = 0x80ffbe if g.p_iframe > 0.0 else 0xf2b028
        cube(ox, oy + 0.52, oz, 0.62, 0.56, 0.62, c_tuck, rx=-prog * 360.0, ry=yw)
        lsphere(ox, oy + 0.62, oz, yw, 0.0, 0.18, 0.22, 0.34, 0x7c4a24)
        return

    # Legs & sneakers
    leg_sw = math.sin(g.p_walk_t) * 0.16 if g.p_moving else 0.0
    for side in (-1, 1):
        sw = leg_sw * side
        lcube(ox, oy, oz, yw, side * 0.14, 0.22, sw, 0.17, 0.42, 0.18, 0x3058a8)
        lcube(ox, oy, oz, yw, side * 0.14, 0.07, sw - 0.04, 0.19, 0.14, 0.26, 0xee4438)

    # Torso & backpack straps
    shirt_col = 0xff6262 if g.p_state == "hurt" else 0xf4b628
    lcube(ox, oy, oz, yw, 0.0, 0.72 + bob, 0.0, 0.46, 0.52, 0.30, shirt_col)
    for side in (-1, 1):
        lcube(ox, oy, oz, yw, side * 0.15, 0.74 + bob, -0.15, 0.07, 0.46, 0.06, 0x4d311c)

    # ICONIC ANT HILL ON KID'S BACK (layered dirt cone + scurrying tiny ants!)
    lcube(ox, oy, oz, yw, 0.0, 0.60 + bob, 0.36, 0.62, 0.24, 0.44, 0x7d4c26)
    lcube(ox, oy, oz, yw, 0.0, 0.80 + bob, 0.36, 0.46, 0.22, 0.34, 0x8f592e)
    lcube(ox, oy, oz, yw, 0.0, 0.97 + bob, 0.36, 0.28, 0.18, 0.22, 0x6a3d1c)
    lcube(ox, oy, oz, yw, 0.0, 1.07 + bob, 0.36, 0.13, 0.05, 0.12, 0x26150a)
    for ai in range(5):
        ang = now * (3.2 + ai * 0.6) + ai * 1.3
        rad = 0.22 + (ai % 2) * 0.08
        lcube(ox, oy, oz, yw,
              math.cos(ang) * rad, 0.66 + bob + math.sin(ang * 1.5) * 0.22, 0.38 + math.sin(ang) * 0.16,
              0.06, 0.05, 0.06, 0x161210)

    # Head + backward red gamer cap
    lcube(ox, oy, oz, yw, 0.0, 1.18 + bob, 0.0, 0.38, 0.38, 0.38, 0xf2c29b)
    lcube(ox, oy, oz, yw, 0.0, 1.34 + bob, 0.02, 0.41, 0.14, 0.42, 0xd83232)
    lcube(ox, oy, oz, yw, 0.0, 1.29 + bob, 0.24, 0.32, 0.06, 0.18, 0xb82424)

    # Left arm (+ juice box while sipping)
    lcube(ox, oy, oz, yw, -0.30, 0.72 + bob, -0.05, 0.14, 0.40, 0.14, 0xf2c29b)
    if g.p_state == "sip":
        lcube(ox, oy, oz, yw, -0.15, 1.02 + bob, -0.24, 0.14, 0.22, 0.10, 0x52e878)

    # Right arm + Pool Noodle
    draw_player_noodle(ox, oy, oz, yw, bob)


def draw_boss_telegraph():
    if g.b_state != "windup":
        return
    p = g.b_state_t / max(0.01, g.b_state_len)
    pulse = 0.5 + 0.5 * math.sin(t() * 28.0)

    if g.b_atk == "patio_slam":
        rad = 3.65
        col = 0xff4048 if pulse > 0.5 else 0xffa838
        for i in range(16):
            a = (i / 16.0) * 6.283185 + t() * 1.4
            cube(g.bx + math.cos(a) * rad, 0.06, g.bz + math.sin(a) * rad, 0.45, 0.06, 0.16, col, ry=-math.degrees(a))
        in_r = rad * p
        for i in range(10):
            a = (i / 10.0) * 6.283185
            cube(g.bx + math.cos(a) * in_r, 0.05, g.bz + math.sin(a) * in_r, 0.3, 0.05, 0.12, 0xffe060)

    elif g.b_atk == "bear_hug":
        col = 0xff5238 if pulse > 0.5 else 0xffc838
        for k in range(1, 5):
            lx = g.bx + g.b_lunge_dx * (k * 1.15)
            lz = g.bz + g.b_lunge_dz * (k * 1.15)
            cube(lx, 0.05, lz, 1.35, 0.05, 0.35, col, ry=g.b_yaw)


def draw_boss_head(ox, oy, oz, yw, hy_base, skin_col, p2, now):
    lcube(ox, oy, oz, yw, 0.0, hy_base, 0.0, 0.56, 0.56, 0.54, skin_col)
    # Short brown hair (top + back + sides)
    hair_col = 0x5c3820
    lcube(ox, oy, oz, yw, 0.0, hy_base + 0.26, 0.01, 0.60, 0.17, 0.58, hair_col)
    lcube(ox, oy, oz, yw, 0.0, hy_base + 0.06, 0.24, 0.58, 0.34, 0.12, hair_col)
    for side in (-1, 1):
        lcube(ox, oy, oz, yw, side * 0.28, hy_base + 0.10, 0.06, 0.08, 0.24, 0.38, hair_col)

    # Rectangular black-rimmed GLASSES + reflective lenses!
    glint = (g.b_state == "windup") or p2 or (g.b_state == "phase2")
    lens_col = 0xfff078 if (glint and (int(now * 16) % 2 == 0 or g.b_state == "windup")) else 0xc8f4ff
    for side in (-1, 1):
        lcube(ox, oy, oz, yw, side * 0.14, hy_base + 0.03, -0.29, 0.21, 0.15, 0.05, 0x181a20)
        lcube(ox, oy, oz, yw, side * 0.14, hy_base + 0.03, -0.31, 0.15, 0.09, 0.04, lens_col)
    lcube(ox, oy, oz, yw, 0.0, hy_base + 0.04, -0.30, 0.10, 0.05, 0.04, 0x181a20)
    # Dad mustache
    lcube(ox, oy, oz, yw, 0.0, hy_base - 0.12, -0.28, 0.24, 0.07, 0.05, 0x5c3820)


def draw_boss_arms(ox, oy, oz, yw, bob, kneel, polo_col, skin_col, now):
    for side in (-1, 1):
        ax_l = side * 0.62
        ay_l = 1.48 + bob + kneel
        az_l = -0.05
        arm_rx = 0.0
        arm_rz = 0.0
        hand_col = skin_col

        if g.b_state == "windup":
            if g.b_atk == "bear_hug":
                ax_l, ay_l, az_l = side * 1.05, 1.62 + bob, -0.18
                arm_rz = side * 78.0
                hand_col = 0xff7048
            elif g.b_atk == "tickle_flurry":
                wig = math.sin(now * 38.0 + side * 1.6) * 0.16
                ax_l, ay_l, az_l = side * 0.68, 2.12 + wig, -0.42
                arm_rx = -125.0
                hand_col = 0xffe048
            elif g.b_atk == "patio_slam":
                ax_l, ay_l, az_l = side * 0.56, 2.38 + bob, -0.10
                arm_rx = -165.0
                hand_col = 0xff4878
        elif g.b_state == "active":
            if g.b_atk == "bear_hug":
                ax_l, ay_l, az_l = side * 0.42, 1.46, -0.78
                arm_rx = -88.0
                hand_col = 0xff5238
            elif g.b_atk == "tickle_flurry":
                sw = math.sin(now * 26.0 + side * 3.14) * 0.48
                ax_l, ay_l, az_l = side * 0.52, 1.42, -0.70 - sw * 0.45
                arm_rx = -85.0
                hand_col = 0xffe048
            elif g.b_atk == "patio_slam":
                ax_l, ay_l, az_l = side * 0.62, 0.85, -0.48
                arm_rx = -35.0
                hand_col = 0xff4878
        elif g.b_state == "stagger":
            ax_l, ay_l, az_l = side * 0.46, 1.25 + kneel, -0.35
            arm_rx = -40.0
        elif g.b_state == "phase2":
            ax_l, ay_l, az_l = side * 0.85, 1.92, -0.25
            arm_rz = side * 48.0
        else:
            asw = -math.sin(g.b_walk_t) * 0.25 * side
            az_l = asw
            arm_rx = asw * 45.0

        lcube(ox, oy, oz, yw, ax_l, ay_l, az_l, 0.24, 0.66, 0.24,
              polo_col if ay_l > 1.7 else skin_col, rx=arm_rx, rz=arm_rz)
        lsphere(ox, oy, oz, yw, ax_l, ay_l - 0.16, az_l - 0.18, 0.17, hand_col)


def draw_boss():
    ox, oy, oz = g.bx, g.by, g.bz
    yw = g.b_yaw
    now = t()
    hit_f = g.b_flash > 0.0
    p2 = (g.b_phase == 2)

    if g.b_state == "dead":
        fall = min(1.0, g.b_state_t / 0.7)
        cyl(ox, 0.02, oz, 1.1, 0.02, 0x2d6b2a)
        cube(ox, 0.45 * (1.0 - fall * 0.5), oz, 1.0, 0.55, 1.6, 0x2e6f9e, ry=yw)
        cube(ox, 0.35, oz + 0.9, 0.55, 0.48, 0.55, 0xf2c29b, ry=yw)
        return

    cyl(ox, 0.02, oz, 0.88, 0.02, 0x2d6b2a)
    draw_boss_telegraph()

    bob = math.sin(g.b_walk_t) * 0.07 if g.b_state == "stalk" else math.sin(now * 3.5) * 0.03
    torso_tilt = 0.0
    kneel = 0.0
    if g.b_state == "stagger":
        kneel, torso_tilt = -0.45, 22.0
    elif g.b_state == "recover":
        kneel, torso_tilt = -0.18, 14.0
    elif g.b_state == "windup" and g.b_atk == "patio_slam":
        oy += math.sin((g.b_state_t / max(0.01, g.b_state_len)) * 3.14159) * 1.15
    elif g.b_state == "windup" and g.b_atk == "bear_hug":
        torso_tilt = -16.0
    elif g.b_state == "active" and g.b_atk == "bear_hug":
        torso_tilt = 22.0

    # Legs (New Balance sneakers + crew socks + khaki shorts)
    leg_sw = math.sin(g.b_walk_t) * 0.24 if g.b_state == "stalk" else 0.0
    for side in (-1, 1):
        sw = leg_sw * side
        lcube(ox, oy, oz, yw, side * 0.28, 0.11, sw - 0.08, 0.28, 0.22, 0.46, 0xffffff if hit_f else 0xeeeeee)
        lcube(ox, oy, oz, yw, side * 0.28, 0.40, sw, 0.22, 0.36, 0.22, 0xf2c29b)
        lcube(ox, oy, oz, yw, side * 0.28, 0.32, sw, 0.24, 0.18, 0.24, 0xf8f8f8)
        lcube(ox, oy, oz, yw, side * 0.28, 0.80 + kneel * 0.5, sw * 0.5, 0.34, 0.48, 0.36, 0xffffff if hit_f else 0xc8ae82)

    # Polo torso + stripe + belt
    polo_col = 0xffffff if hit_f else (0xd84638 if p2 else 0x2c74a8)
    stripe_col = 0xffffff if hit_f else (0xffe060 if p2 else 0x4ca0d8)
    skin_col = 0xffffff if hit_f else 0xf2c098
    ty = 1.42 + bob + kneel
    lcube(ox, oy, oz, yw, 0.0, ty, 0.0, 0.94, 0.92, 0.58, polo_col, rx=torso_tilt)
    lcube(ox, oy, oz, yw, 0.0, ty + 0.08, 0.0, 0.96, 0.14, 0.60, stripe_col, rx=torso_tilt)
    lcube(ox, oy, oz, yw, 0.0, ty - 0.40, 0.0, 0.96, 0.12, 0.60, 0x3b2618)

    draw_boss_head(ox, oy, oz, yw, 2.18 + bob + kneel, skin_col, p2, now)
    draw_boss_arms(ox, oy, oz, yw, bob, kneel, polo_col, skin_col, now)


def draw_fx():
    for p in g.fx:
        s = p[7] * (1.0 - p[8] / p[9])
        if s > 0.02:
            cube(p[0], p[1], p[2], s, s, s, p[6], ry=p[8] * 240.0)

    for r in g.rings:
        prog = r[5] / r[6]
        rad = lerp(r[2], r[3], prog)
        n = 16
        for i in range(n):
            a = (i / float(n)) * 6.283185
            cube(r[0] + math.cos(a) * rad, 0.10, r[1] + math.sin(a) * rad,
                 0.36 * (1.0 - prog * 0.5), 0.12, 0.18, r[4], ry=-math.degrees(a))


# ============================================================================
# 2D HUD (ELDEN RING STYLE BOSS BAR + PLAYER VITALS)
# ============================================================================

def draw_bar(x, y, w, h, val, disp, vmax, col, bg=0xcc10141c, trail=0xffe060):
    x, y, w, h = int(x), int(y), int(w), int(h)
    rect(x - 1, y - 1, w + 2, h + 2, 0xe0080a10)
    rect(x, y, w, h, bg)
    df = clamp(disp / float(vmax), 0.0, 1.0)
    vf = clamp(val / float(vmax), 0.0, 1.0)
    if df > vf:
        rect(x, y, int(w * df), h, trail)
    if vf > 0.0:
        rect(x, y, int(w * vf), h, col)


def draw_hud():
    now = t()

    if g.mode == "title":
        rect(0, 0, 320, 240, 0x2808101c)
        rect(22, 10, 276, 52, 0xd80c1220)
        rect(22, 10, 276, 3, 0xffdf48)
        rect(22, 60, 276, 2, 0x3a5272)
        center_text("GAMER MODE - PART 1", 16, 0x52f2ff, small=True)
        ttl = "POOL NOODLE SOULS"
        tx = center_x(ttl)
        text(ttl, tx + 1, 28, 0x161c28)
        text(ttl, tx, 27, 0xffdf48)
        center_text("ANT-HILL KID vs DAD, LORD OF THE LAWN", 47, 0xe4eef8, small=True)

        rect(16, 174, 288, 56, 0xd80c1220)
        rect(16, 174, 288, 2, 0x52f2ff)
        center_text("WASD: MOVE (AUTO-LOCK)  SPACE: DODGE ROLL", 180, 0xd8e8f8, small=True)
        center_text("LMB/Z: LIGHT  RMB/X: HEAVY  Q/R: JUICE", 190, 0x9ec8e8, small=True)
        pulse = (int(now * 3.0) % 2) == 0
        center_text("CLICK OR PRESS SPACE TO FIGHT DAD", 204, 0xffdf48 if pulse else 0xd4a428)
        if g.best_score > 0:
            center_text("BEST: " + str(g.best_score), 220, 0x62f29c, small=True)
        return

    # Red edge flash when hit
    if g.hurt_flash > 0.0:
        rect(0, 0, 320, 6, 0xddff3244)
        rect(0, 234, 320, 6, 0xddff3244)
        rect(0, 0, 6, 240, 0xddff3244)
        rect(314, 0, 6, 240, 0xddff3244)

    # Top-left: Player HP, Stamina, Juice Boxes (classic Souls cluster)
    rect(6, 6, 122, 34, 0xb00a0e18)
    shadow_text("HP", 10, 9, 0xff626c, small=True)
    draw_bar(24, 9, 98, 7, g.p_hp, g.p_hp_disp, PLAYER_MAX_HP, 0xd83242)
    shadow_text("ST", 10, 20, 0x62f29c, small=True)
    draw_bar(24, 20, 98, 6, g.p_stam, g.p_stam, PLAYER_MAX_STAM, 0x38c868)
    shadow_text("JUICE[Q]:" + str(g.p_juice), 10, 30, 0x52f2ff if g.p_juice > 0 else 0x6a7688, small=True)

    # Top-right: Timer & Dodge counter
    rect(230, 6, 84, 24, 0xb00a0e18)
    t_str = fmt_time(g.elapsed) + "s"
    shadow_text("TIME " + t_str, 236, 9, 0xffffff, small=True)
    shadow_text("ROLLS:" + str(g.perfect_dodges), 236, 19, 0x62f29c, small=True)

    # Center-top telegraph / phase banner
    if g.banner_t > 0.0 and g.mode == "play":
        bw = min(280, len(g.banner_msg) * 7 + 24)
        bx = int(160 - bw * 0.5)
        rect(bx, 46, bw, 18, 0xc80e1018)
        rect(bx, 46, bw, 2, g.banner_col)
        center_text(g.banner_msg, 49, g.banner_col)

    # Bottom Elden Ring Boss Health Bar
    if g.mode == "play":
        bname = "DAD, LORD OF THE LAWN" if g.b_phase == 1 else "DAD, FULL PATIO FURY"
        shadow_text(bname, 26, 206, 0xffe8a8, small=True)
        # Poise bar sliver right above HP
        draw_bar(26, 214, 268, 3, g.b_poise, g.b_poise, BOSS_MAX_POISE, 0x52f2ff, bg=0x88101420)
        draw_bar(26, 219, 268, 9, g.b_hp, g.b_hp_disp, BOSS_MAX_HP, 0xc8242e)
        # Tiny control reminder
        center_text("LMB:LIGHT  RMB:HEAVY  SPACE:ROLL", 232, 0xa8bac8, small=True)

    # Floating popups
    for p in g.popups:
        msg, px, py, col, age, life = p
        shadow_text(msg, int(px - len(msg) * 3.5), int(py), col)

    # Win / Defeat Souls Banner Overlay
    if g.mode == "over":
        rect(0, 0, 320, 240, 0x9906080e)
        rect(24, 48, 272, 138, 0xe80d121e)
        ban_col = 0xffdf48 if g.won else 0xff4048
        rect(24, 48, 272, 3, ban_col)
        rect(24, 184, 272, 2, ban_col)
        center_text("DAD DEFEATED" if g.won else "TICKLED TO DEATH", 60, ban_col)
        center_text("SCORE: " + str(g.score), 86, 0xffffff)
        center_text("TIME: " + fmt_time(g.elapsed) + "s   HP LEFT: " + str(g.p_hp), 106, 0xc8daf0, small=True)
        center_text("PERFECT ROLLS: " + str(g.perfect_dodges) + "   HITS: " + str(g.hits_landed), 119, 0x62f29c, small=True)
        if g.won:
            center_text("DAD DROPPED HIS NERF BLASTER!", 136, 0x52f2ff, small=True)
        if not challenge_mode():
            pulse = (int(now * 3.0) % 2) == 0
            center_text("CLICK OR SPACE TO REMATCH", 158, 0x62f29c if pulse else 0x38a864)


def draw_game():
    shx = (rnd(2.0) - 1.0) * g.shake * 0.25 if g.shake > 0.01 else 0.0
    shy = (rnd(2.0) - 1.0) * g.shake * 0.20 if g.shake > 0.01 else 0.0
    cam(g.cx + shx, g.cy + shy, g.cz, g.tx + shx * 0.4, g.ty + shy * 0.4, g.tz, 60)
    draw_arena()
    draw_player()
    draw_boss()
    draw_fx()
    draw_hud()


# ============================================================================
# PYX ENTRY POINTS
# ============================================================================

def _init():
    init_game()


def _update():
    update_game(min(dt(), 0.05))


def _draw():
    draw_game()
