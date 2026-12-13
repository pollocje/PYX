# KING OF THE BLOCK
# New Kid on the Block — Work your way up the neighborhood ranks!
#   WASD / Arrows: Move (auto-locked onto Boss)
#   Space / Shift: Dodge Roll / Dash (with i-frames)
#   Left-Click / Z: Light Pool-Noodle Swing
#   Right-Click / X: Heavy Pool-Noodle Slam
#   Attack while Dashing: Spear Lunge (high forward momentum, heavy stamina)
#   Q / R: Sip Juice Box (2 heals)
import math
from pyx_ui import ui_verb_flash
from pyx_score import quick_score, fmt_detail

ARENA_R = 11.2
PLAYER_MAX_HP = 100
PLAYER_MAX_STAM = 100.0
TIME_LIMIT = 150.0

# Timmy's sideline perch on the backyard fence
TIMMY_X = 9.4
TIMMY_Y = 2.08
TIMMY_Z = -6.6

BOSS_DEFS = [
    {
        "id": 0,
        "short": "DAD",
        "name": "DAD, LORD OF THE LAWN",
        "p2_name": "DAD, FULL PATIO FURY",
        "p2_banner": "PHASE 2: FULL DAD MODE!",
        "diff": "EASY",
        "diff_col": 0x62f29c,
        "tag": "LAWN LORD",
        "hp": 360,
        "poise": 100.0,
        "win_title": "DAD DEFEATED!",
        "lose_title": "TICKLED TO DEATH",
        "win_sub": "DAD DROPPED HIS NERF BLASTER!",
    },
    {
        "id": 1,
        "short": "TEDDY",
        "name": "TEDDY & TIMMY, CUL-DE-SAC MENACE",
        "p2_name": "TEDDY & TIMMY, DOUBLE TROUBLE",
        "p2_banner": "PHASE 2: DOUBLE TROUBLE!",
        "diff": "MEDIUM",
        "diff_col": 0xffdf48,
        "tag": "& TIMMY",
        "hp": 420,
        "poise": 110.0,
        "win_title": "TEDDY & TIMMY BEATEN!",
        "lose_title": "OWNED BY THE TWINS",
        "win_sub": "TEDDY LOST HIS PRECIOUS HAT!",
    },
    {
        "id": 2,
        "short": "MAILMAN",
        "name": "THE MAILMAN, RAIN SLEET OR PAIN",
        "p2_name": "THE MAILMAN, EXPRESS DELIVERY",
        "p2_banner": "PHASE 2: EXPRESS DELIVERY!",
        "diff": "HARD",
        "diff_col": 0xff5262,
        "tag": "EXPRESS",
        "hp": 480,
        "poise": 120.0,
        "win_title": "MAILMAN DELIVERED!",
        "lose_title": "RETURN TO SENDER",
        "win_sub": "YOU OWN THE WHOLE BLOCK NOW!",
    },
]

TIMMY_INSULTS = [
    "NICE POOL NOODLE, LOSER!",
    "MY GRANDMA ROLLS FASTER!",
    "GET OFF OUR BLOCK, NEWB!",
    "HAHAHA! LOOK AT THAT BACKPACK!",
    "TEDDY, SMASH THIS NERD!",
    "YOU CALL THAT A SWING?!",
    "GO BACK TO YOUR OLD STREET!",
    "WE RUN OAK STREET, PUNK!",
]


class State:
    pass


g = State()
g.best_score = 0
g.defeated = [False, False, False]
g.selected_boss = 0
g.boss_id = 0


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
        challenge_submit(int(clamp(round(score), 0, 6000)), fmt_detail(detail))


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


def show_banner(msg, col=0xffdf48, dur=1.2):
    g.banner_msg = msg
    g.banner_col = col
    g.banner_t = dur


def set_timmy_quote(msg, dur=2.2):
    g.timmy_quote = msg
    g.timmy_quote_t = dur


def next_hit_id():
    g.b_hit_id += 1
    return g.b_hit_id


# ============================================================================
# MODULAR GAME LIFECYCLE
# ============================================================================

def reset_arena():
    bdef = BOSS_DEFS[g.boss_id]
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
    g.p_state = "idle"      # idle, roll, light, heavy, dash_stab, sip, hurt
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
    g.p_hit_ids = []
    g.perfect_dodges = 0
    g.hits_landed = 0

    # Boss state
    g.b_max_hp = bdef["hp"]
    g.b_max_poise = bdef["poise"]
    g.bx, g.by, g.bz = 0.0, 0.0, -4.0
    g.b_yaw = 180.0
    g.b_hp = g.b_max_hp
    g.b_hp_disp = float(g.b_max_hp)
    g.b_poise = 0.0
    g.b_phase = 1
    g.b_state = "stalk"     # stalk, windup, active, recover, stagger, phase2, dead
    g.b_state_t = 0.0
    g.b_state_len = 0.0
    g.b_atk = ""
    g.b_atk_cd = 1.15
    g.b_last_atk = ""
    g.b_hit_id = 0
    g.b_swipe_idx = 0
    g.b_lunge_dx = 0.0
    g.b_lunge_dz = 1.0
    g.b_flash = 0.0
    g.b_walk_t = 0.0
    g.b_strafe_dir = 1.0
    g.b_strafe_t = 1.4
    g.b_crit_ready = False
    g.b_since_hit = 0.0
    g.b_heal_cd = 4.0

    # Boss-specific extras
    g.hat_out = False
    g.timmy_quote = ""
    g.timmy_quote_t = 0.0
    g.timmy_insult_cd = 2.6
    g.timmy_throw_anim = 0.0
    g.car_active = False
    g.car_in_seat = False
    g.car_y = 14.0
    g.car_landed = False
    g.bag_angle = 0.0

    # Projectiles
    g.projs = []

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
    g.prev_b = False
    g.prev_esc = False


def init_game():
    clear_fx()
    stop_sounds()
    g.mode = "intro"
    g.intro_t = 0.0
    g.verb_t = 0.0
    g.boss_id = g.selected_boss
    reset_arena()
    if challenge_mode():
        start_run(0)
        g.mode = "verb"
        g.verb_t = 0.0


def start_run(boss_idx=None):
    if boss_idx is not None:
        g.selected_boss = boss_idx
    g.boss_id = g.selected_boss
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.mode = "play"
    reset_arena()
    bdef = BOSS_DEFS[g.boss_id]
    show_banner(bdef["name"], 0xffdf48, 1.9)
    if g.boss_id == 1:
        set_timmy_quote("GET HIM, TEDDY! NEW KID'S TOAST!", 2.8)
    safe_sfx("telegraph", 0.75)


def compute_score(won):
    if won:
        time_frac = clamp((110.0 - g.elapsed) / 85.0, 0.0, 1.0)
        hp_frac = clamp(g.p_hp / float(PLAYER_MAX_HP), 0.0, 1.0)
        dodge_frac = clamp(g.perfect_dodges / 8.0, 0.0, 1.0)
        boss_bonus = g.boss_id * 0.12
        norm = clamp(0.42 + 0.24 * time_frac + 0.14 * hp_frac + 0.08 * dodge_frac + boss_bonus, 0.0, 1.0)
        return quick_score(norm)
    dmg_pct = clamp((g.b_max_hp - g.b_hp) / float(g.b_max_hp), 0.0, 1.0)
    norm = clamp(dmg_pct * 0.32 + clamp(g.perfect_dodges, 0, 8) * 0.01, 0.0, 0.38)
    return quick_score(norm)


def finish_run(won):
    if g.mode == "over":
        return
    g.mode = "over"
    g.won = won
    g.over_t = t()
    g.score = compute_score(won)
    if g.score > g.best_score:
        g.best_score = g.score
    bdef = BOSS_DEFS[g.boss_id]
    if won:
        g.defeated[g.boss_id] = True
        g.b_state = "dead"
        g.b_state_t = 0.0
        g.projs = []
        g.car_active = False
        g.car_in_seat = False
        safe_sfx("victory", 0.9)
        detail = fmt_detail(bdef["short"][:5] + " " + fmt_time(g.elapsed) + "S")
    else:
        safe_sfx("defeat", 0.9)
        pct = int(round((g.b_max_hp - g.b_hp) * 100.0 / g.b_max_hp))
        detail = fmt_detail(bdef["short"][:5] + " " + str(pct) + "%")
    submit_highscore(g.score, detail)


# ============================================================================
# COMBAT, PROJECTILES & AI UPDATE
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


def spawn_timmy_baseball(speed=15.0, msg="TIMMY'S FASTBALL!", dmg=20):
    dx = g.px - TIMMY_X
    dz = g.pz - TIMMY_Z
    d_xz = math.sqrt(dx * dx + dz * dz)
    if d_xz < 0.01:
        d_xz = 0.01
    ux, uz = dx / d_xz, dz / d_xz
    travel = d_xz / speed
    vy = (0.95 - (TIMMY_Y + 0.5)) / max(0.18, travel)
    g.projs.append({
        "kind": "baseball",
        "x": TIMMY_X,
        "y": TIMMY_Y + 0.5,
        "z": TIMMY_Z,
        "vx": ux * speed,
        "vy": vy,
        "vz": uz * speed,
        "r": 0.65,
        "dmg": dmg,
        "msg": msg,
        "hit_id": next_hit_id(),
        "age": 0.0,
        "life": 2.4,
        "spin": 0.0,
        "phase": 0,
    })
    g.timmy_throw_anim = 0.45
    safe_sfx("whoosh", 0.8)
    spawn_fx(TIMMY_X, TIMMY_Y + 0.5, TIMMY_Z, 0xffffff, 5, 2.2, 0.1, 0.25)


def damage_boss(dmg, poise_dmg, heavy=False, label_override=None):
    if g.b_state == "dead" or g.mode != "play":
        return

    # Teddy Hat Hide counter mechanic!
    if g.boss_id == 1 and g.b_state == "active" and g.b_atk == "hat_hide":
        g.b_flash = 0.12
        g.shake = max(g.shake, 0.25)
        safe_sfx("stagger", 0.72)
        add_popup("HAT BLOCKED!", 160, 86, 0x52f2ff, 0.9)
        spawn_fx(g.bx, 1.1, g.bz, 0x52f2ff, 10, 3.8, 0.14, 0.38)
        set_timmy_quote("HEY! HANDS OFF MY BRO!", 2.2)
        spawn_timmy_baseball(speed=18.5, msg="TIMMY'S FASTBALL!", dmg=22)
        return

    # Mailman Newspaper Heal interrupt!
    interrupted_heal = False
    if g.boss_id == 2 and g.b_state == "active" and g.b_atk == "paper_heal":
        interrupted_heal = True
        g.b_state = "recover"
        g.b_state_t = 0.0
        g.b_state_len = 0.65
        g.b_heal_cd = 9.0
        poise_dmg += 32.0
        show_banner("PAPER INTERRUPTED!", 0x62f29c, 1.3)
        spawn_fx(g.bx, 1.6, g.bz, 0xf2f0e4, 16, 4.5, 0.16, 0.55)

    g.b_since_hit = 0.0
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
    if label_override:
        lbl = label_override + " -" + str(dmg)
    elif interrupted_heal:
        lbl = "INTERRUPT! -" + str(dmg)
    else:
        lbl = ("CRIT BONK! -" if crit else ("BONK! -" if heavy else "-")) + str(dmg)
    add_popup(lbl, 160 + (rnd(28) - 14), 86, col, 0.85)

    if g.b_hp <= 0:
        spawn_fx(g.bx, 1.3, g.bz, 0xffdf48, 22, 5.5, 0.2, 0.85)
        spawn_ring(g.bx, g.bz, 0.5, 5.0, 0xffdf48, 0.55)
        finish_run(True)
        return

    # Phase 2 trigger at 50% HP
    if g.b_phase == 1 and g.b_hp <= g.b_max_hp * 0.5:
        g.b_phase = 2
        g.b_state = "phase2"
        g.b_state_t = 0.0
        g.b_state_len = 0.95
        g.b_poise = 0.0
        g.car_active = False
        g.car_in_seat = False
        g.shake = 0.5
        show_banner(BOSS_DEFS[g.boss_id]["p2_banner"], 0xff8838, 1.8)
        if g.boss_id == 1:
            set_timmy_quote("OKAY NOW YOU MADE US MAD!", 2.5)
        spawn_ring(g.bx, g.bz, 0.4, 5.2, 0xff8838, 0.5)
        safe_sfx("stagger", 0.9)
        return

    # Poise / Stagger
    if g.b_state not in ("stagger", "phase2") and not g.car_in_seat:
        g.b_poise += poise_dmg
        if g.b_poise >= g.b_max_poise:
            g.b_poise = 0.0
            g.b_state = "stagger"
            g.b_state_t = 0.0
            g.b_state_len = 1.65
            g.b_crit_ready = True
            g.car_active = False
            g.car_in_seat = False
            show_banner(BOSS_DEFS[g.boss_id]["short"] + " STAGGERED! HEAVY BONK!", 0x52f2ff, 1.4)
            spawn_fx(g.bx, 2.0, g.bz, 0xffdf48, 14, 3.8, 0.14, 0.6)
            safe_sfx("stagger", 0.9)


def try_hit_player(dmg, kb, hit_id, msg, src_x=None, src_z=None):
    if g.mode != "play":
        return
    if hit_id in g.p_hit_ids:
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

    g.p_hit_ids.append(hit_id)
    if len(g.p_hit_ids) > 16:
        g.p_hit_ids = g.p_hit_ids[-16:]
    g.p_hp = max(0, g.p_hp - dmg)
    g.hurt_flash = 0.32
    g.shake = 0.48
    g.hitstop = 0.045
    safe_sfx("hurt", 0.92)
    add_popup(msg + " -" + str(dmg), 160, 128, 0xff5262, 0.9)
    spawn_fx(g.px, 1.0, g.pz, 0xff5262, 12, 3.8, 0.14, 0.45)

    # Knockback away from hit source
    if src_x is not None and src_z is not None:
        dx = g.px - src_x
        dz = g.pz - src_z
        dd = math.sqrt(dx * dx + dz * dz)
        if dd > 0.001:
            g.p_roll_dx, g.p_roll_dz = dx / dd, dz / dd
        else:
            g.p_roll_dx, g.p_roll_dz = 0.0, 1.0
    else:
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

    # Attack while dashing -> Spear Stab Lunge!
    if g.p_state == "roll" and (light_pressed or heavy_pressed) and g.p_state_t >= 0.04:
        if g.p_stam >= 24.0:
            g.p_stam = max(0.0, g.p_stam - 44.0)
            g.p_stam_delay = 0.85
            g.p_state = "dash_stab"
            g.p_state_t = 0.0
            g.p_state_len = 0.44
            g.p_iframe = 0.08
            g.p_hit_done = False
            # Lunge straight toward boss with huge forward momentum
            g.p_roll_dx, g.p_roll_dz = fx, fz
            g.p_yaw = math.degrees(math.atan2(fx, -fz))
            safe_sfx("heavy", 0.88)
            spawn_fx(g.px, 0.7, g.pz, 0x52f2ff, 10, 3.6, 0.13, 0.35)

    # Actions when idle
    if g.p_state == "idle":
        if roll_pressed and g.p_stam >= 20.0:
            g.p_stam = max(0.0, g.p_stam - 22.0)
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

    elif g.p_state == "dash_stab":
        g.p_state_t += d
        prog = g.p_state_t / g.p_state_len
        target_yaw = math.degrees(math.atan2(g.p_roll_dx, -g.p_roll_dz))
        g.p_yaw = lerp_angle(g.p_yaw, target_yaw, min(1.0, d * 20.0))
        # Strong spear-lunge momentum that tapers off
        if prog < 0.65:
            l_spd = lerp(14.5, 4.5, prog / 0.65)
            g.px += g.p_roll_dx * l_spd * d
            g.pz += g.p_roll_dz * l_spd * d
            if int(g.p_state_t * 60) % 2 == 0:
                spawn_fx(g.px, 0.75, g.pz, 0x90ffff, 1, 1.4, 0.10, 0.22)
        if not g.p_hit_done and g.p_state_t >= 0.11:
            _, _, ndist = vec_to_boss()
            if ndist <= 3.75:
                g.p_hit_done = True
                damage_boss(34, 30.0, True, "SPEAR LUNGE!")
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

    # Keep inside arena & soft separation from boss (unless rolling through!)
    g.px, g.pz = clamp_arena(g.px, g.pz, 0.7)
    if g.p_state not in ("roll", "dash_stab"):
        dx = g.px - g.bx
        dz = g.pz - g.bz
        dd = math.sqrt(dx * dx + dz * dz)
        min_d = 1.25
        if 0.001 < dd < min_d:
            push = (min_d - dd) / dd
            g.px += dx * push
            g.pz += dz * push
            g.px, g.pz = clamp_arena(g.px, g.pz, 0.7)


def update_projectiles(d):
    alive = []
    for pr in g.projs:
        pr["age"] += d
        pr["spin"] += d * 540.0
        kind = pr["kind"]

        if kind == "hat":
            # Outbound then boomerang back to Teddy
            if pr["phase"] == 0:
                pr["x"] += pr["vx"] * d
                pr["z"] += pr["vz"] * d
                # Decelerate slightly as it reaches apex
                pr["vx"] *= max(0.0, 1.0 - d * 1.15)
                pr["vz"] *= max(0.0, 1.0 - d * 1.15)
                if pr["age"] >= 0.72:
                    pr["phase"] = 1
                    pr["hit_id"] = next_hit_id()
                    safe_sfx("whoosh", 0.75)
            else:
                dx = g.bx - pr["x"]
                dz = g.bz - pr["z"]
                dd = math.sqrt(dx * dx + dz * dz)
                if dd < 1.05 or pr["age"] >= pr["life"]:
                    g.hat_out = False
                    continue
                spd = 13.5 if g.b_phase == 2 else 11.5
                pr["x"] += (dx / dd) * spd * d
                pr["z"] += (dz / dd) * spd * d
        else:
            pr["x"] += pr["vx"] * d
            pr["y"] += pr["vy"] * d
            pr["z"] += pr["vz"] * d
            if kind == "baseball":
                if pr["y"] < 0.35:
                    pr["y"] = 0.35
                    pr["vy"] = 0.0

        # Check player collision
        dxp = g.px - pr["x"]
        dzp = g.pz - pr["z"]
        dp = math.sqrt(dxp * dxp + dzp * dzp)
        if dp < pr["r"] + 0.45 and pr["y"] < 2.2:
            try_hit_player(pr["dmg"], 4.5, pr["hit_id"], pr["msg"], pr["x"], pr["z"])
            if kind != "hat":
                spawn_fx(pr["x"], pr["y"], pr["z"], 0xffffff, 6, 3.0, 0.1, 0.28)
                continue

        # Arena bounds check (except boomerang which returns)
        r_pos = math.sqrt(pr["x"] * pr["x"] + pr["z"] * pr["z"])
        if kind != "hat" and (r_pos > ARENA_R + 4.0 or pr["age"] >= pr["life"]):
            continue
        if kind == "hat" and pr["age"] >= pr["life"]:
            g.hat_out = False
            continue
        alive.append(pr)
    g.projs = alive


def pick_boss_attack(dist):
    if g.boss_id == 0:
        # Boss 1: Dad (original 3 attacks)
        if dist < 4.0:
            choices = ["tickle_flurry", "patio_slam", "bear_hug"]
        elif dist < 7.2:
            choices = ["bear_hug", "patio_slam", "tickle_flurry"]
        else:
            choices = ["bear_hug", "bear_hug", "patio_slam"]

    elif g.boss_id == 1:
        # Boss 2: Teddy & Timmy (6 attacks)
        if dist < 4.2:
            choices = ["hat_combo", "hat_hide", "hat_slam", "hat_spin_rush", "hat_boomerang"]
        elif dist < 7.5:
            choices = ["hat_boomerang", "hat_spin_rush", "hat_combo", "hat_hide", "timmy_barrage", "hat_slam"]
        else:
            choices = ["hat_boomerang", "timmy_barrage", "hat_spin_rush", "hat_slam"]

    else:
        # Boss 3: Mailman (7 attacks, including heal if not hit for ~2s!)
        if g.b_hp < g.b_max_hp * 0.88 and g.b_heal_cd <= 0.0 and g.b_since_hit >= 2.0:
            g.b_last_atk = "paper_heal"
            return "paper_heal"
        if dist < 4.3:
            choices = ["bag_spin", "parcel_slam", "paper_throw", "mail_tackle", "letter_fan"]
        elif dist < 7.8:
            choices = ["paper_throw", "mail_car", "bag_spin", "letter_fan", "mail_tackle", "parcel_slam"]
        else:
            choices = ["mail_car", "paper_throw", "letter_fan", "mail_tackle"]
        if g.b_hp < g.b_max_hp * 0.82 and g.b_heal_cd <= 0.0:
            choices.append("paper_heal")

    atk = choices[int(rnd(len(choices))) % len(choices)]
    if atk == g.b_last_atk and rnd(1.0) < 0.7:
        atk = choices[(choices.index(atk) + 1) % len(choices)]
    g.b_last_atk = atk
    return atk


def start_boss_attack(atk):
    p2 = (g.b_phase == 2)
    g.b_atk = atk
    g.b_state = "windup"
    g.b_state_t = 0.0
    g.b_swipe_idx = 0
    g.car_active = False
    g.car_in_seat = False
    g.car_landed = False
    safe_sfx("telegraph", 0.82)

    # Dad attacks
    if atk == "bear_hug":
        g.b_state_len = 0.62 if p2 else 0.76
        show_banner("BEAR HUG!", 0xff6b48, 0.85)
    elif atk == "tickle_flurry":
        g.b_state_len = 0.50 if p2 else 0.62
        show_banner("TICKLE FURY!", 0xffdf48, 0.85)
    elif atk == "patio_slam":
        g.b_state_len = 0.72 if p2 else 0.86
        show_banner("BIG HUG SLAM!", 0xff4878, 0.9)

    # Teddy & Timmy attacks
    elif atk == "hat_boomerang":
        g.b_state_len = 0.56 if p2 else 0.68
        show_banner("HAT BOOMERANG!", 0xff8838, 0.9)
    elif atk == "hat_hide":
        g.b_state_len = 0.36
        show_banner("HAT HIDE! DON'T HIT!", 0x52f2ff, 1.6)
        set_timmy_quote("HIT HIM AND I'LL BEAN YA!", 2.0)
    elif atk == "hat_combo":
        g.b_state_len = 0.52 if p2 else 0.64
        show_banner("3-HIT HAT WHIP!", 0xffdf48, 0.9)
    elif atk == "hat_slam":
        g.b_state_len = 0.70 if p2 else 0.84
        show_banner("DIVEBOMB HAT SLAM!", 0xff4878, 0.9)
    elif atk == "hat_spin_rush":
        g.b_state_len = 0.60 if p2 else 0.74
        show_banner("BRIM TORNADO RUSH!", 0xff6b48, 0.9)
    elif atk == "timmy_barrage":
        g.b_state_len = 0.55
        show_banner("TIMMY'S FASTBALL BARRAGE!", 0x80ff88, 1.1)
        set_timmy_quote("EAT HEAT, NEW KID!", 2.2)

    # Mailman attacks
    elif atk == "paper_throw":
        g.b_state_len = 0.48 if p2 else 0.60
        show_banner("EXTRA! EXTRA! PAPER TOSS!", 0xe8f4ff, 0.9)
    elif atk == "paper_heal":
        g.b_state_len = 0.38
        show_banner("READING PAPER! HIT IN 2s!", 0x62f29c, 2.2)
    elif atk == "mail_car":
        g.b_state_len = 1.18 if p2 else 1.32
        g.car_active = True
        g.car_y = 14.0
        show_banner("SPECIAL DELIVERY! MAIL TRUCK!", 0xff4048, 1.5)
    elif atk == "bag_spin":
        g.b_state_len = 0.62 if p2 else 0.76
        show_banner("MAILBAG WHIRLWIND!", 0xffa838, 1.0)
    elif atk == "parcel_slam":
        g.b_state_len = 0.70 if p2 else 0.85
        show_banner("HEAVY PARCEL DROP!", 0xd88848, 0.95)
    elif atk == "letter_fan":
        g.b_state_len = 0.54 if p2 else 0.66
        show_banner("JUNK MAIL VOLLEY!", 0x88d8ff, 0.95)
    elif atk == "mail_tackle":
        g.b_state_len = 0.56 if p2 else 0.70
        show_banner("PRIORITY CHARGE!", 0xff5262, 0.9)


def update_boss(d):
    if g.b_state == "dead":
        g.b_state_t += d
        return

    g.b_flash = max(0.0, g.b_flash - d)
    g.b_since_hit += d
    g.b_heal_cd = max(0.0, g.b_heal_cd - d)

    # Timmy sideline banter for Boss 2
    if g.boss_id == 1:
        g.timmy_throw_anim = max(0.0, g.timmy_throw_anim - d)
        if g.timmy_quote_t > 0.0:
            g.timmy_quote_t = max(0.0, g.timmy_quote_t - d)
        g.timmy_insult_cd -= d
        if g.timmy_insult_cd <= 0.0 and g.mode == "play":
            g.timmy_insult_cd = 4.2 + rnd(2.8)
            if g.timmy_quote_t <= 0.0:
                idx = int(rnd(len(TIMMY_INSULTS))) % len(TIMMY_INSULTS)
                set_timmy_quote(TIMMY_INSULTS[idx], 2.5)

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
        g.b_yaw = lerp_angle(g.b_yaw, target_yaw, min(1.0, d * 7.5))
        g.b_atk_cd -= d
        g.b_strafe_t -= d
        if g.b_strafe_t <= 0.0:
            g.b_strafe_t = 1.0 + rnd(1.0)
            g.b_strafe_dir = -g.b_strafe_dir

        base_spd = 2.85 if g.boss_id == 0 else (3.35 if g.boss_id == 1 else 3.10)
        spd = base_spd * (1.22 if p2 else 1.0)
        pref_dist = 2.8 if g.boss_id == 0 else (3.4 if g.boss_id == 1 else 3.6)
        if dist > pref_dist:
            g.bx += ux * spd * d
            g.bz += uz * spd * d
            g.b_walk_t += d * (7.2 if p2 else 5.8)
        else:
            sx, sz = -uz * g.b_strafe_dir, ux * g.b_strafe_dir
            g.bx += sx * (spd * 0.6) * d
            g.bz += sz * (spd * 0.6) * d
            g.b_walk_t += d * 4.8
        g.bx, g.bz = clamp_arena(g.bx, g.bz, 1.0)

        if g.b_atk_cd <= 0.0 and dist < 10.5:
            start_boss_attack(pick_boss_attack(dist))

    elif g.b_state == "windup":
        g.b_state_t += d
        prog = g.b_state_t / max(0.01, g.b_state_len)

        # Track player during early telegraph, then lock for fair dodging
        track_lim = 0.60 if g.b_atk == "mail_car" else 0.72
        if prog < track_lim:
            g.b_yaw = lerp_angle(g.b_yaw, target_yaw, min(1.0, d * 10.0))
            g.b_lunge_dx, g.b_lunge_dz = ux, uz

        # Sky-drop mail car falling during windup!
        if g.b_atk == "mail_car":
            if prog < 0.80:
                fall_p = clamp((prog - 0.12) / 0.68, 0.0, 1.0)
                g.car_y = 14.0 * (1.0 - fall_p * fall_p)
            else:
                g.car_y = 0.0
                if not g.car_landed:
                    g.car_landed = True
                    g.car_in_seat = True
                    g.shake = max(g.shake, 0.45)
                    spawn_ring(g.bx, g.bz, 0.6, 3.2, 0xd8e0e8, 0.35)
                    spawn_fx(g.bx, 0.3, g.bz, 0xe0d8c0, 14, 4.2, 0.16, 0.42)
                    safe_sfx("heavy", 0.95)

        if g.b_state_t >= g.b_state_len:
            g.b_state = "active"
            g.b_state_t = 0.0
            g.b_swipe_idx = 0
            hit_id = next_hit_id()

            # Enter active state per attack
            if g.b_atk == "bear_hug":
                g.b_state_len = 0.36
                safe_sfx("whoosh", 0.85)
            elif g.b_atk == "tickle_flurry":
                g.b_state_len = 0.88 if p2 else 0.64
                safe_sfx("whoosh", 0.8)
            elif g.b_atk in ("patio_slam", "hat_slam", "parcel_slam"):
                g.b_state_len = 0.24
                g.shake = max(g.shake, 0.38)
                rad = 3.65 if g.b_atk != "hat_slam" else 3.45
                col = 0xff8040 if g.b_atk == "patio_slam" else (0xff4878 if g.b_atk == "hat_slam" else 0xd89850)
                spawn_ring(g.bx, g.bz, 0.6, rad, col, 0.35)
                spawn_fx(g.bx, 0.25, g.bz, 0xffe060, 14, 4.5, 0.16, 0.45)
                safe_sfx("heavy", 0.92)
            elif g.b_atk == "hat_boomerang":
                g.b_state_len = 0.45
                g.hat_out = True
                spd = 14.5 if p2 else 12.5
                g.projs.append({
                    "kind": "hat",
                    "x": g.bx + g.b_lunge_dx * 0.8,
                    "y": 1.15,
                    "z": g.bz + g.b_lunge_dz * 0.8,
                    "vx": g.b_lunge_dx * spd,
                    "vy": 0.0,
                    "vz": g.b_lunge_dz * spd,
                    "r": 0.85,
                    "dmg": 22,
                    "msg": "HAT BOOMERANG!",
                    "hit_id": hit_id,
                    "age": 0.0,
                    "life": 3.0,
                    "spin": 0.0,
                    "phase": 0,
                })
                safe_sfx("whoosh", 0.9)
            elif g.b_atk == "hat_hide":
                g.b_state_len = 1.45 if p2 else 1.65
                spawn_ring(g.bx, g.bz, 0.3, 1.9, 0x52f2ff, 0.4)
            elif g.b_atk == "hat_combo":
                g.b_state_len = 0.92 if p2 else 1.05
                safe_sfx("whoosh", 0.85)
            elif g.b_atk == "hat_spin_rush":
                g.b_state_len = 0.72
                safe_sfx("whoosh", 0.9)
            elif g.b_atk == "timmy_barrage":
                g.b_state_len = 1.35 if p2 else 1.20
                g.b_swipe_idx = -1
            elif g.b_atk == "paper_throw":
                g.b_state_len = 0.78 if p2 else 0.56
                g.b_swipe_idx = -1
            elif g.b_atk == "paper_heal":
                g.b_state_len = 2.00
                g.b_heal_cd = 10.5
            elif g.b_atk == "mail_car":
                g.b_state_len = 0.85
                g.car_in_seat = True
                safe_sfx("heavy", 0.95)
            elif g.b_atk == "bag_spin":
                g.b_state_len = 1.15 if p2 else 0.90
                g.bag_angle = 0.0
                safe_sfx("whoosh", 0.9)
            elif g.b_atk == "letter_fan":
                g.b_state_len = 0.35
                n_let = 7 if p2 else 5
                base_ang = math.atan2(g.b_lunge_dx, g.b_lunge_dz)
                spd = 11.5 if p2 else 9.8
                for li in range(n_let):
                    off = (li - (n_let - 1) * 0.5) * 0.24
                    ang = base_ang + off
                    g.projs.append({
                        "kind": "letter",
                        "x": g.bx + math.sin(ang) * 0.9,
                        "y": 1.15,
                        "z": g.bz + math.cos(ang) * 0.9,
                        "vx": math.sin(ang) * spd,
                        "vy": 0.0,
                        "vz": math.cos(ang) * spd,
                        "r": 0.52,
                        "dmg": 16,
                        "msg": "PAPER CUT!",
                        "hit_id": next_hit_id(),
                        "age": 0.0,
                        "life": 2.2,
                        "spin": 0.0,
                        "phase": 0,
                    })
                safe_sfx("whoosh", 0.88)
            elif g.b_atk == "mail_tackle":
                g.b_state_len = 0.42
                safe_sfx("whoosh", 0.92)

    elif g.b_state == "active":
        g.b_state_t += d

        if g.b_atk == "bear_hug":
            l_spd = 13.5 if p2 else 11.5
            g.bx += g.b_lunge_dx * l_spd * d
            g.bz += g.b_lunge_dz * l_spd * d
            g.bx, g.bz = clamp_arena(g.bx, g.bz, 1.0)
            hx = g.bx + g.b_lunge_dx * 0.9
            hz = g.bz + g.b_lunge_dz * 0.9
            if math.sqrt((g.px - hx) ** 2 + (g.pz - hz) ** 2) < 1.65:
                try_hit_player(28, 6.0, g.b_hit_id, "BEAR HUGGED!")

        elif g.b_atk == "tickle_flurry":
            n_swipes = 3 if p2 else 2
            step_len = g.b_state_len / n_swipes
            idx = min(n_swipes - 1, int(g.b_state_t / step_len))
            if idx != g.b_swipe_idx:
                g.b_swipe_idx = idx
                next_hit_id()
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
                if math.sqrt((g.px - hx) ** 2 + (g.pz - hz) ** 2) < 1.75:
                    try_hit_player(20, 4.5, g.b_hit_id, "TICKLED!")

        elif g.b_atk in ("patio_slam", "hat_slam", "parcel_slam"):
            rad = 3.65 if g.b_atk != "hat_slam" else 3.45
            msg = "PATIO SLAM!" if g.b_atk == "patio_slam" else ("HAT SLAM!" if g.b_atk == "hat_slam" else "PARCEL CRUSH!")
            dmg = 32 if g.b_atk != "hat_slam" else 26
            if g.b_state_t < 0.16 and dist < rad:
                try_hit_player(dmg, 7.0, g.b_hit_id, msg)

        elif g.b_atk == "hat_combo":
            # 3-hit hat swing combo!
            n_swipes = 3
            step_len = g.b_state_len / n_swipes
            idx = min(n_swipes - 1, int(g.b_state_t / step_len))
            if idx != g.b_swipe_idx:
                g.b_swipe_idx = idx
                next_hit_id()
                g.b_lunge_dx, g.b_lunge_dz = ux, uz
                g.b_yaw = target_yaw
                safe_sfx("whoosh", 0.85 if idx < 2 else 0.95)
            sub_t = g.b_state_t - idx * step_len
            if sub_t < step_len * 0.58:
                step_spd = (7.2 if idx == 2 else 5.2) * (1.15 if p2 else 1.0)
                g.bx += g.b_lunge_dx * step_spd * d
                g.bz += g.b_lunge_dz * step_spd * d
                g.bx, g.bz = clamp_arena(g.bx, g.bz, 1.0)
                hx = g.bx + g.b_lunge_dx * 1.25
                hz = g.bz + g.b_lunge_dz * 1.25
                if math.sqrt((g.px - hx) ** 2 + (g.pz - hz) ** 2) < 1.85:
                    dmg = 24 if idx == 2 else 17
                    try_hit_player(dmg, 5.0, g.b_hit_id, "HAT WHIPPED!")

        elif g.b_atk == "hat_spin_rush":
            g.b_yaw = (g.b_yaw + d * 920.0) % 360.0
            r_spd = 12.2 if p2 else 10.4
            g.bx += g.b_lunge_dx * r_spd * d
            g.bz += g.b_lunge_dz * r_spd * d
            g.bx, g.bz = clamp_arena(g.bx, g.bz, 1.0)
            if int(g.b_state_t * 30) % 3 == 0:
                spawn_fx(g.bx, 0.3, g.bz, 0xffc848, 1, 2.0, 0.11, 0.25)
            if dist < 1.85:
                try_hit_player(24, 5.5, g.b_hit_id, "BRIM TORNADO!")

        elif g.b_atk == "timmy_barrage":
            n_balls = 4 if p2 else 3
            step_len = g.b_state_len / n_balls
            idx = min(n_balls - 1, int(g.b_state_t / step_len))
            if idx != g.b_swipe_idx:
                g.b_swipe_idx = idx
                spawn_timmy_baseball(speed=14.8 if p2 else 13.0, msg="TIMMY'S CURVEBALL!", dmg=18)
            g.b_yaw = lerp_angle(g.b_yaw, target_yaw, min(1.0, d * 8.0))

        elif g.b_atk == "hat_hide":
            # Just hides under hat; hitting him triggers counter in damage_boss()
            pass

        elif g.b_atk == "hat_boomerang":
            g.b_yaw = lerp_angle(g.b_yaw, target_yaw, min(1.0, d * 6.0))

        elif g.b_atk == "paper_throw":
            n_pap = 3 if p2 else 2
            step_len = g.b_state_len / n_pap
            idx = min(n_pap - 1, int(g.b_state_t / step_len))
            if idx != g.b_swipe_idx:
                g.b_swipe_idx = idx
                g.b_yaw = target_yaw
                spd = 14.5 if p2 else 12.5
                g.projs.append({
                    "kind": "newspaper",
                    "x": g.bx + ux * 0.9,
                    "y": 1.25,
                    "z": g.bz + uz * 0.9,
                    "vx": ux * spd,
                    "vy": 0.0,
                    "vz": uz * spd,
                    "r": 0.65,
                    "dmg": 20,
                    "msg": "FRONT PAGE NEWS!",
                    "hit_id": next_hit_id(),
                    "age": 0.0,
                    "life": 2.2,
                    "spin": 0.0,
                    "phase": 0,
                })
                safe_sfx("whoosh", 0.84)

        elif g.b_atk == "paper_heal":
            if int(g.b_state_t * 20) % 3 == 0:
                spawn_fx(g.bx, 1.5, g.bz, 0x62f29c, 1, 1.6, 0.11, 0.35)
            if g.b_state_t >= g.b_state_len:
                heal = min(55, g.b_max_hp - g.b_hp)
                g.b_hp += heal
                spawn_ring(g.bx, g.bz, 0.4, 3.8, 0x62f29c, 0.45)
                spawn_fx(g.bx, 1.4, g.bz, 0x62f29c, 16, 4.0, 0.15, 0.5)
                add_popup("GOOD NEWS! +" + str(heal) + " HP", 160, 86, 0x62f29c, 1.1)
                safe_sfx("dodge", 0.9)

        elif g.b_atk == "mail_car":
            c_spd = 17.5 if p2 else 15.2
            nx = g.bx + g.b_lunge_dx * c_spd * d
            nz = g.bz + g.b_lunge_dz * c_spd * d
            cx_c, cz_c = clamp_arena(nx, nz, 1.4)
            g.bx, g.bz = cx_c, cz_c
            if int(g.b_state_t * 40) % 2 == 0:
                spawn_fx(g.bx - g.b_lunge_dx * 1.4, 0.35, g.bz - g.b_lunge_dz * 1.4, 0xb8c0c8, 1, 1.8, 0.16, 0.32)
            if dist < 2.05:
                try_hit_player(34, 8.0, g.b_hit_id, "RUN OVER BY MAIL!")

        elif g.b_atk == "bag_spin":
            n_revs = 3 if p2 else 2
            rev_len = g.b_state_len / n_revs
            idx = min(n_revs - 1, int(g.b_state_t / rev_len))
            if idx != g.b_swipe_idx:
                g.b_swipe_idx = idx
                next_hit_id()
                safe_sfx("whoosh", 0.88)
            g.bag_angle = (g.b_state_t / rev_len) * 360.0
            g.b_yaw = (g.b_yaw + d * (360.0 / rev_len)) % 360.0
            # Slowly drift toward player while spinning mailbag
            g.bx += ux * (2.6 if p2 else 2.0) * d
            g.bz += uz * (2.6 if p2 else 2.0) * d
            g.bx, g.bz = clamp_arena(g.bx, g.bz, 1.1)
            if dist < 3.45:
                try_hit_player(22, 5.5, g.b_hit_id, "MAILBAG SMASH!")

        elif g.b_atk == "mail_tackle":
            t_spd = 14.8 if p2 else 12.8
            g.bx += g.b_lunge_dx * t_spd * d
            g.bz += g.b_lunge_dz * t_spd * d
            g.bx, g.bz = clamp_arena(g.bx, g.bz, 1.0)
            hx = g.bx + g.b_lunge_dx * 0.9
            hz = g.bz + g.b_lunge_dz * 0.9
            if math.sqrt((g.px - hx) ** 2 + (g.pz - hz) ** 2) < 1.70:
                try_hit_player(28, 7.0, g.b_hit_id, "PRIORITY TACKLE!")

        if g.b_state_t >= g.b_state_len:
            if g.b_atk == "mail_car":
                spawn_fx(g.bx, 0.9, g.bz, 0xd8e0e8, 12, 3.6, 0.18, 0.45)
                g.car_active = False
                g.car_in_seat = False
            g.b_state = "recover"
            g.b_state_t = 0.0
            if g.b_atk in ("patio_slam", "hat_slam", "parcel_slam", "mail_car"):
                g.b_state_len = 0.72 if p2 else 0.88
            elif g.b_atk in ("bear_hug", "mail_tackle", "hat_spin_rush", "bag_spin"):
                g.b_state_len = 0.56 if p2 else 0.72
            else:
                g.b_state_len = 0.46 if p2 else 0.60

    elif g.b_state == "recover":
        g.b_state_t += d
        if g.b_state_t >= g.b_state_len:
            g.b_state = "stalk"
            g.b_atk_cd = (0.48 + rnd(0.42)) if p2 else (0.78 + rnd(0.50))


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
    if g.mode in ("intro", "select"):
        ang = 0.45 + math.sin(t() * 0.42) * 0.32
        g.cx = math.sin(ang) * 10.6
        g.cy = 3.1
        g.cz = math.cos(ang) * 10.6 + 1.0
        g.tx, g.ty, g.tz = 0.0, 1.35, -0.8
        return

    fx, fz, dist = vec_to_boss()
    rx, rz = -fz, fx
    back = clamp(4.6 + dist * 0.08, 4.4, 5.8)
    des_cx = g.px - fx * back + rx * 0.75
    des_cy = 2.75 + dist * 0.05
    des_cz = g.pz - fz * back + rz * 0.75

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

    g.b_hp_disp = lerp(g.b_hp_disp, float(g.b_hp), min(1.0, d * 4.5))
    g.p_hp_disp = lerp(g.p_hp_disp, float(g.p_hp), min(1.0, d * 6.0))

    update_fx(d)

    if g.mode == "verb":
        g.verb_t += d
        update_camera(d)
        if g.verb_t >= 0.9:
            g.mode = "play"
        return

    if g.mode == "intro":
        g.intro_t += d
        update_camera(d)
        if g.intro_t > 0.35 and (btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0)):
            g.mode = "select"
            g.boss_id = g.selected_boss
            reset_arena()
            safe_sfx("dodge", 0.6)
        return

    if g.mode == "select":
        update_camera(d)
        prev_sel = g.selected_boss
        if btnp(0) or keyp("a") or keyp("left"):
            g.selected_boss = (g.selected_boss - 1) % 3
        if btnp(1) or keyp("d") or keyp("right"):
            g.selected_boss = (g.selected_boss + 1) % 3
        if keyp("1"):
            g.selected_boss = 0
        if keyp("2"):
            g.selected_boss = 1
        if keyp("3"):
            g.selected_boss = 2

        # Mouse hover & click on boss cards
        mx, my = mouse_x(), mouse_y()
        clicked_card = -1
        for i in range(3):
            cx = 12 + i * 101
            if cx <= mx <= cx + 94 and 146 <= my <= 218:
                g.selected_boss = i
                if mouse_btnp(0):
                    clicked_card = i

        if g.selected_boss != prev_sel:
            g.boss_id = g.selected_boss
            reset_arena()
            safe_sfx("dodge", 0.5)

        if clicked_card >= 0 or btnp(4) or keyp("enter") or keyp("space"):
            start_run(g.selected_boss)
        return

    if g.mode == "over":
        update_boss(d)
        update_camera(d)
        b_now = key("b")
        esc_now = key("escape")
        b_p = b_now and not g.prev_b
        esc_p = esc_now and not g.prev_esc
        g.prev_b, g.prev_esc = b_now, esc_now
        if not challenge_mode() and t() - g.over_t > 0.55:
            if b_p or esc_p or mouse_btnp(1):
                g.mode = "select"
                g.boss_id = g.selected_boss
                reset_arena()
                safe_sfx("dodge", 0.6)
            elif btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
                start_run(g.boss_id)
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
    update_projectiles(d)
    update_camera(d)


# ============================================================================
# 3D RENDERING: ARENA, KID, ALL 3 BOSSES, TIMMY, MAIL CAR, PROJECTILES
# ============================================================================

def draw_arena():
    cls(0x6eb8e8)
    fog(0x88c8ec, 20.0, 48.0)
    light(-0.35, -1.0, -0.45, 0.48)

    # Lush lawn & mowed grass stripes
    plane(0, 0, 0, 42, 42, 0x4ca648, tex=False)
    for i in range(-5, 6):
        if i % 2 == 0:
            cube(i * 2.2, 0.01, 0, 1.1, 0.02, 23.0, 0x56b650)

    # Stone patio circle accent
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
        px = math.sin(a0) * (ARENA_R + 0.32)
        pz = math.cos(a0) * (ARENA_R + 0.32)
        cube(px, 1.18, pz, 0.28, 2.36, 0.28, 0x6b4424)

    # House back facade & patio deck
    cube(0, 3.6, -16.0, 18.0, 7.2, 5.0, 0xe2d4b8)
    cube(0, 7.6, -16.0, 19.2, 1.4, 6.2, 0x6c4a3a)
    cube(0, 2.2, -13.45, 3.6, 3.0, 0.15, 0x8cc8e8)
    cube(0, 2.2, -13.38, 0.14, 3.0, 0.12, 0xffffff)
    cube(-5.5, 3.8, -13.45, 2.0, 1.6, 0.15, 0x8cc8e8)
    cube(5.5, 3.8, -13.45, 2.0, 1.6, 0.15, 0x8cc8e8)
    cube(0, 0.35, -12.6, 9.0, 0.7, 2.8, 0x8a5832)
    cyl(-3.0, 0.7, -12.2, 0.55, 0.9, 0x22262e)
    sphere(-3.0, 1.62, -12.2, 0.55, 0x2d323c)
    cube(-3.0, 2.2, -12.2, 0.25, 0.08, 0.08, 0xd8d8d8)

    # Kiddie pool & mailbox prop
    cyl(10.2, 0.02, -5.2, 1.55, 0.38, 0x2ea2e8)
    cyl(10.2, 0.05, -5.2, 1.38, 0.30, 0x70d8ff)
    cube(-11.8, 0.9, -4.0, 0.18, 1.8, 0.18, 0x6b4424)
    cube(-11.8, 1.9, -4.0, 0.45, 0.40, 0.75, 0x2856a0)

    # Trees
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
    elif g.p_state == "dash_stab":
        # Held straight forward like a jousting spear!
        swing_ang = 0.0
        pitch_ang = 90.0
        noodle_col = 0x52ffff
        noodle_glow = 0xffdf48

    rax, ray, raz = local_to_world(ox, oy, oz, yw, 0.30, 0.78 + bob, -0.12)
    cube(rax, ray, raz, 0.14, 0.36, 0.14, 0xf2c29b, ry=yw)

    sy_rad = math.radians(yw + swing_ang)
    sp_rad = math.radians(pitch_ang)
    dir_h = math.sin(sp_rad)
    dir_y = math.cos(sp_rad)
    n_fx = math.sin(sy_rad) * dir_h
    n_fz = -math.cos(sy_rad) * dir_h
    swinging = g.p_state in ("light", "heavy", "dash_stab")
    n_segs = 7 if g.p_state == "dash_stab" else 6
    for seg in range(n_segs):
        dist_s = (0.28 if g.p_state == "dash_stab" else 0.18) + seg * 0.24
        bend = 0.0 if g.p_state == "dash_stab" else (0.032 * seg * seg if swinging else 0.01 * seg)
        col_s = noodle_glow if (seg >= n_segs - 2 and swinging) else noodle_col
        cube(rax + n_fx * dist_s, ray + dir_y * dist_s - bend, raz + n_fz * dist_s,
             0.16, 0.30, 0.16, col_s, rx=pitch_ang, ry=yw + swing_ang)


def draw_player():
    ox, oy, oz = g.px, g.py, g.pz
    yw = g.p_yaw
    now = t()
    bob = math.sin(g.p_walk_t) * 0.05 if g.p_moving else math.sin(now * 3.0) * 0.02

    cyl(ox, 0.02, oz, 0.42, 0.02, 0x2d6b2a)

    if g.p_state == "roll":
        prog = g.p_state_t / g.p_state_len
        oy += math.sin(prog * 3.14159) * 0.45
        c_tuck = 0x80ffbe if g.p_iframe > 0.0 else 0xf2b028
        cube(ox, oy + 0.52, oz, 0.62, 0.56, 0.62, c_tuck, rx=-prog * 360.0, ry=yw)
        lsphere(ox, oy + 0.62, oz, yw, 0.0, 0.18, 0.22, 0.34, 0x7c4a24)
        return

    lean = 22.0 if g.p_state == "dash_stab" else 0.0
    leg_sw = math.sin(g.p_walk_t) * 0.16 if g.p_moving else 0.0
    for side in (-1, 1):
        sw = leg_sw * side
        lcube(ox, oy, oz, yw, side * 0.14, 0.22, sw, 0.17, 0.42, 0.18, 0x3058a8)
        lcube(ox, oy, oz, yw, side * 0.14, 0.07, sw - 0.04, 0.19, 0.14, 0.26, 0xee4438)

    shirt_col = 0xff6262 if g.p_state == "hurt" else (0x52f2ff if g.p_state == "dash_stab" else 0xf4b628)
    lcube(ox, oy, oz, yw, 0.0, 0.72 + bob, 0.0, 0.46, 0.52, 0.30, shirt_col, rx=lean)
    for side in (-1, 1):
        lcube(ox, oy, oz, yw, side * 0.15, 0.74 + bob, -0.15, 0.07, 0.46, 0.06, 0x4d311c)

    # Ant hill backpack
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

    # Head + backward red cap
    lcube(ox, oy, oz, yw, 0.0, 1.18 + bob, 0.0, 0.38, 0.38, 0.38, 0xf2c29b)
    lcube(ox, oy, oz, yw, 0.0, 1.34 + bob, 0.02, 0.41, 0.14, 0.42, 0xd83232)
    lcube(ox, oy, oz, yw, 0.0, 1.29 + bob, 0.24, 0.32, 0.06, 0.18, 0xb82424)

    lcube(ox, oy, oz, yw, -0.30, 0.72 + bob, -0.05, 0.14, 0.40, 0.14, 0xf2c29b)
    if g.p_state == "sip":
        lcube(ox, oy, oz, yw, -0.15, 1.02 + bob, -0.24, 0.14, 0.22, 0.10, 0x52e878)

    draw_player_noodle(ox, oy, oz, yw, bob)


def draw_boss_telegraph():
    if g.b_state == "active" and g.b_atk == "hat_hide":
        # Pulsing blue shield ring warning player NOT to hit Teddy
        for i in range(12):
            a = (i / 12.0) * 6.283185 + t() * 2.5
            cube(g.bx + math.cos(a) * 1.75, 0.08, g.bz + math.sin(a) * 1.75, 0.38, 0.08, 0.14, 0x52f2ff, ry=-math.degrees(a))
        return

    if g.b_state == "active" and g.b_atk == "paper_heal":
        # Green healing ring pulsing around Mailman
        for i in range(12):
            a = (i / 12.0) * 6.283185 - t() * 2.2
            cube(g.bx + math.cos(a) * 1.9, 0.08, g.bz + math.sin(a) * 1.9, 0.38, 0.08, 0.14, 0x62f29c, ry=-math.degrees(a))
        return

    if g.b_state != "windup":
        return
    p = g.b_state_t / max(0.01, g.b_state_len)
    pulse = 0.5 + 0.5 * math.sin(t() * 28.0)

    if g.b_atk in ("patio_slam", "hat_slam", "parcel_slam", "bag_spin"):
        rad = 3.45 if g.b_atk in ("hat_slam", "bag_spin") else 3.65
        col = 0xff4048 if pulse > 0.5 else 0xffa838
        for i in range(16):
            a = (i / 16.0) * 6.283185 + t() * 1.4
            cube(g.bx + math.cos(a) * rad, 0.06, g.bz + math.sin(a) * rad, 0.45, 0.06, 0.16, col, ry=-math.degrees(a))
        in_r = rad * p
        for i in range(10):
            a = (i / 10.0) * 6.283185
            cube(g.bx + math.cos(a) * in_r, 0.05, g.bz + math.sin(a) * in_r, 0.3, 0.05, 0.12, 0xffe060)

    elif g.b_atk in ("bear_hug", "hat_spin_rush", "mail_tackle", "hat_boomerang"):
        col = 0xff5238 if pulse > 0.5 else 0xffc838
        steps = 6 if g.b_atk in ("hat_spin_rush", "hat_boomerang") else 5
        for k in range(1, steps):
            lx = g.bx + g.b_lunge_dx * (k * 1.25)
            lz = g.bz + g.b_lunge_dz * (k * 1.25)
            cube(lx, 0.05, lz, 1.35, 0.05, 0.35, col, ry=g.b_yaw)

    elif g.b_atk == "mail_car":
        # Wide highway lane + shadow under falling mail car
        col = 0xff3038 if pulse > 0.5 else 0xffe048
        for k in range(1, 9):
            lx = g.bx + g.b_lunge_dx * (k * 1.35)
            lz = g.bz + g.b_lunge_dz * (k * 1.35)
            cube(lx, 0.05, lz, 2.35, 0.05, 0.45, col, ry=g.b_yaw)
        sh_r = lerp(0.8, 2.1, clamp(p / 0.8, 0.0, 1.0))
        cyl(g.bx, 0.04, g.bz, sh_r, 0.02, 0x1a281a)


# --- BOSS 1: DAD ---

def draw_dad_boss():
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

    leg_sw = math.sin(g.b_walk_t) * 0.24 if g.b_state == "stalk" else 0.0
    for side in (-1, 1):
        sw = leg_sw * side
        lcube(ox, oy, oz, yw, side * 0.28, 0.11, sw - 0.08, 0.28, 0.22, 0.46, 0xffffff if hit_f else 0xeeeeee)
        lcube(ox, oy, oz, yw, side * 0.28, 0.40, sw, 0.22, 0.36, 0.22, 0xf2c29b)
        lcube(ox, oy, oz, yw, side * 0.28, 0.32, sw, 0.24, 0.18, 0.24, 0xf8f8f8)
        lcube(ox, oy, oz, yw, side * 0.28, 0.80 + kneel * 0.5, sw * 0.5, 0.34, 0.48, 0.36, 0xffffff if hit_f else 0xc8ae82)

    polo_col = 0xffffff if hit_f else (0xd84638 if p2 else 0x2c74a8)
    stripe_col = 0xffffff if hit_f else (0xffe060 if p2 else 0x4ca0d8)
    skin_col = 0xffffff if hit_f else 0xf2c098
    ty = 1.42 + bob + kneel
    lcube(ox, oy, oz, yw, 0.0, ty, 0.0, 0.94, 0.92, 0.58, polo_col, rx=torso_tilt)
    lcube(ox, oy, oz, yw, 0.0, ty + 0.08, 0.0, 0.96, 0.14, 0.60, stripe_col, rx=torso_tilt)
    lcube(ox, oy, oz, yw, 0.0, ty - 0.40, 0.0, 0.96, 0.12, 0.60, 0x3b2618)

    # Head
    hy = 2.18 + bob + kneel
    lcube(ox, oy, oz, yw, 0.0, hy, 0.0, 0.56, 0.56, 0.54, skin_col)
    lcube(ox, oy, oz, yw, 0.0, hy + 0.26, 0.01, 0.60, 0.17, 0.58, 0x5c3820)
    lcube(ox, oy, oz, yw, 0.0, hy + 0.06, 0.24, 0.58, 0.34, 0.12, 0x5c3820)
    glint = (g.b_state == "windup") or p2 or (g.b_state == "phase2")
    lens_col = 0xfff078 if (glint and (int(now * 16) % 2 == 0 or g.b_state == "windup")) else 0xc8f4ff
    for side in (-1, 1):
        lcube(ox, oy, oz, yw, side * 0.14, hy + 0.03, -0.29, 0.21, 0.15, 0.05, 0x181a20)
        lcube(ox, oy, oz, yw, side * 0.14, hy + 0.03, -0.31, 0.15, 0.09, 0.04, lens_col)
    lcube(ox, oy, oz, yw, 0.0, hy + 0.04, -0.30, 0.10, 0.05, 0.04, 0x181a20)
    lcube(ox, oy, oz, yw, 0.0, hy - 0.12, -0.28, 0.24, 0.07, 0.05, 0x5c3820)

    # Arms
    for side in (-1, 1):
        ax_l, ay_l, az_l = side * 0.62, 1.48 + bob + kneel, -0.05
        arm_rx, arm_rz = 0.0, 0.0
        hand_col = skin_col
        if g.b_state == "windup":
            if g.b_atk == "bear_hug":
                ax_l, ay_l, az_l, arm_rz, hand_col = side * 1.05, 1.62 + bob, -0.18, side * 78.0, 0xff7048
            elif g.b_atk == "tickle_flurry":
                wig = math.sin(now * 38.0 + side * 1.6) * 0.16
                ax_l, ay_l, az_l, arm_rx, hand_col = side * 0.68, 2.12 + wig, -0.42, -125.0, 0xffe048
            elif g.b_atk == "patio_slam":
                ax_l, ay_l, az_l, arm_rx, hand_col = side * 0.56, 2.38 + bob, -0.10, -165.0, 0xff4878
        elif g.b_state == "active":
            if g.b_atk == "bear_hug":
                ax_l, ay_l, az_l, arm_rx, hand_col = side * 0.42, 1.46, -0.78, -88.0, 0xff5238
            elif g.b_atk == "tickle_flurry":
                sw = math.sin(now * 26.0 + side * 3.14) * 0.48
                ax_l, ay_l, az_l, arm_rx, hand_col = side * 0.52, 1.42, -0.70 - sw * 0.45, -85.0, 0xffe048
            elif g.b_atk == "patio_slam":
                ax_l, ay_l, az_l, arm_rx, hand_col = side * 0.62, 0.85, -0.48, -35.0, 0xff4878
        elif g.b_state == "stagger":
            ax_l, ay_l, az_l, arm_rx = side * 0.46, 1.25 + kneel, -0.35, -40.0
        elif g.b_state == "phase2":
            ax_l, ay_l, az_l, arm_rz = side * 0.85, 1.92, -0.25, side * 48.0
        else:
            asw = -math.sin(g.b_walk_t) * 0.25 * side
            az_l, arm_rx = asw, asw * 45.0
        lcube(ox, oy, oz, yw, ax_l, ay_l, az_l, 0.24, 0.66, 0.24, polo_col if ay_l > 1.7 else skin_col, rx=arm_rx, rz=arm_rz)
        lsphere(ox, oy, oz, yw, ax_l, ay_l - 0.16, az_l - 0.18, 0.17, hand_col)


# --- BOSS 2: TEDDY & TIMMY ---

def draw_giant_hat(x, y, z, ry, scale=1.0, col_main=0xd82838, col_band=0xffdf48):
    # Oversized brimmed cap/fedora that Teddy wears, hides under, and throws
    cyl(x, y, z, 0.58 * scale, 0.08 * scale, col_main)
    cyl(x, y + 0.07 * scale, z, 0.36 * scale, 0.32 * scale, col_main)
    cyl(x, y + 0.08 * scale, z, 0.38 * scale, 0.09 * scale, col_band)


def draw_timmy_sideline():
    # Twin brother Timmy perched on the backyard fence, trash-talking & pitching!
    now = t()
    ox, oy, oz = TIMMY_X, TIMMY_Y, TIMMY_Z
    dx = g.px - ox
    dz = g.pz - oz
    yw = math.degrees(math.atan2(dx, -dz))
    bounce = abs(math.sin(now * 6.5)) * 0.14 if g.timmy_quote_t > 0.0 else math.sin(now * 3.0) * 0.04

    # Dangling legs over the fence
    for side in (-1, 1):
        kick = math.sin(now * 5.0 + side * 2.0) * 0.10
        lcube(ox, oy, oz, yw, side * 0.16, -0.22, -0.18 + kick, 0.18, 0.42, 0.18, 0x384252)
        lcube(ox, oy, oz, yw, side * 0.16, -0.44, -0.24 + kick, 0.20, 0.14, 0.28, 0xeeeeee)

    # Matching green/white baseball jersey
    lcube(ox, oy + bounce, oz, yw, 0.0, 0.36, 0.0, 0.54, 0.58, 0.34, 0x2ca850)
    lcube(ox, oy + bounce, oz, yw, 0.0, 0.38, -0.18, 0.30, 0.12, 0.04, 0xffffff)

    # Head + green cap
    lcube(ox, oy + bounce, oz, yw, 0.0, 0.88, 0.0, 0.44, 0.44, 0.44, 0xf2c098)
    lcube(ox, oy + bounce, oz, yw, 0.0, 1.08, 0.0, 0.48, 0.15, 0.48, 0x20843c)
    lcube(ox, oy + bounce, oz, yw, 0.0, 1.03, -0.26, 0.38, 0.06, 0.22, 0x16642c)

    # Arms waving or pitching baseball
    arm_up = -140.0 if g.timmy_throw_anim > 0.0 else (-110.0 + math.sin(now * 10.0) * 28.0)
    lcube(ox, oy + bounce, oz, yw, -0.36, 0.52, -0.10, 0.16, 0.44, 0.16, 0xf2c098, rx=-70.0)
    lcube(ox, oy + bounce, oz, yw, 0.36, 0.60, -0.14, 0.16, 0.46, 0.16, 0xf2c098, rx=arm_up)
    if g.timmy_throw_anim > 0.15:
        lsphere(ox, oy + bounce, oz, yw, 0.36, 0.86, -0.34, 0.14, 0xffffff)


def draw_teddy_boss():
    # Always draw Timmy on the sideline!
    draw_timmy_sideline()

    ox, oy, oz = g.bx, g.by, g.bz
    yw = g.b_yaw
    now = t()
    hit_f = g.b_flash > 0.0
    p2 = (g.b_phase == 2)

    if g.b_state == "dead":
        fall = min(1.0, g.b_state_t / 0.7)
        cyl(ox, 0.02, oz, 0.9, 0.02, 0x2d6b2a)
        cube(ox, 0.35 * (1.0 - fall * 0.4), oz, 0.8, 0.45, 1.3, 0xd82838, ry=yw)
        draw_giant_hat(ox + 0.9, 0.05, oz + 0.4, yw, 1.1)
        return

    cyl(ox, 0.02, oz, 0.76, 0.02, 0x2d6b2a)
    draw_boss_telegraph()

    # Special pose: Hat Hide! Teddy ducks completely under his giant hat!
    if g.b_state == "active" and g.b_atk == "hat_hide":
        wob = math.sin(now * 18.0) * 0.04
        hat_col = 0x52f2ff if hit_f else (0xff3852 if p2 else 0xd82838)
        draw_giant_hat(ox + wob, 0.04, oz, yw, scale=1.95, col_main=hat_col, col_band=0xffdf48)
        # Little sneakers peeking out underneath
        lcube(ox, 0.0, oz, yw, -0.28, 0.08, -0.32, 0.22, 0.14, 0.32, 0xeeeeee)
        lcube(ox, 0.0, oz, yw, 0.28, 0.08, -0.32, 0.22, 0.14, 0.32, 0xeeeeee)
        return

    bob = abs(math.sin(g.b_walk_t)) * 0.09 if g.b_state == "stalk" else math.sin(now * 5.0) * 0.04
    kneel = -0.38 if g.b_state == "stagger" else (-0.12 if g.b_state == "recover" else 0.0)
    if g.b_state == "windup" and g.b_atk == "hat_slam":
        oy += math.sin((g.b_state_t / max(0.01, g.b_state_len)) * 3.14159) * 1.45

    # Cocky taunt dance during Timmy's barrage
    taunt_sw = math.sin(now * 14.0) * 0.14 if (g.b_state == "active" and g.b_atk == "timmy_barrage") else 0.0

    # Legs (black shorts + high-tops)
    leg_sw = math.sin(g.b_walk_t) * 0.22 if g.b_state == "stalk" else 0.0
    for side in (-1, 1):
        sw = leg_sw * side
        lcube(ox, oy, oz, yw, side * 0.22, 0.10, sw - 0.06, 0.24, 0.20, 0.40, 0xffffff if hit_f else 0x222630)
        lcube(ox, oy, oz, yw, side * 0.22, 0.34, sw, 0.18, 0.30, 0.18, 0xf2c098)
        lcube(ox, oy, oz, yw, side * 0.22, 0.66 + kneel * 0.4, sw * 0.5, 0.28, 0.40, 0.30, 0xffffff if hit_f else 0x2a303c)

    # Red/black varsity jersey torso
    jersey_col = 0xffffff if hit_f else (0xff2848 if p2 else 0xd82838)
    skin_col = 0xffffff if hit_f else 0xf2c098
    ty = 1.22 + bob + kneel
    lcube(ox, oy, oz, yw, taunt_sw, ty, 0.0, 0.78, 0.78, 0.48, jersey_col)
    lcube(ox, oy, oz, yw, taunt_sw, ty + 0.05, -0.25, 0.40, 0.14, 0.04, 0xffdf48)

    # Head with spiky hair & cocky shades/eyebrows
    hy = 1.88 + bob + kneel
    lcube(ox, oy, oz, yw, taunt_sw, hy, 0.0, 0.50, 0.50, 0.48, skin_col)
    # Spiky hair underneath hat
    lcube(ox, oy, oz, yw, taunt_sw, hy + 0.24, 0.02, 0.52, 0.16, 0.50, 0x3b2416)
    # Smug angry eyebrows & grin
    lcube(ox, oy, oz, yw, taunt_sw - 0.11, hy + 0.08, -0.25, 0.16, 0.06, 0.04, 0x181818, rz=-18.0)
    lcube(ox, oy, oz, yw, taunt_sw + 0.11, hy + 0.08, -0.25, 0.16, 0.06, 0.04, 0x181818, rz=18.0)
    lcube(ox, oy, oz, yw, taunt_sw, hy - 0.12, -0.25, 0.22, 0.06, 0.04, 0xffffff)

    # Hat on head unless thrown or held in hand!
    holding_hat = (g.b_atk in ("hat_combo", "hat_spin_rush", "hat_slam") and g.b_state in ("windup", "active"))
    if not g.hat_out and not holding_hat:
        hx, hy_w, hz = local_to_world(ox, oy, oz, yw, taunt_sw, hy + 0.26, 0.0)
        draw_giant_hat(hx, hy_w, hz, yw, scale=1.08, col_main=0xff3852 if p2 else 0xd82838)

    # Arms + held hat weapon
    for side in (-1, 1):
        ax_l, ay_l, az_l = side * 0.52 + taunt_sw, 1.26 + bob + kneel, -0.05
        arm_rx, arm_rz = 0.0, 0.0
        if g.b_state == "active" and g.b_atk == "timmy_barrage":
            # Cocky double finger-gun / hands on hips taunt
            ax_l, ay_l, arm_rz = side * 0.58 + taunt_sw, 1.44 + math.sin(now * 16.0) * 0.1, side * 55.0
        elif holding_hat and side == 1:
            if g.b_atk == "hat_spin_rush":
                ax_l, ay_l, az_l, arm_rz = 0.85, 1.32, -0.15, 85.0
            elif g.b_atk == "hat_slam":
                ax_l, ay_l, az_l, arm_rx = 0.35, 2.20 if g.b_state == "windup" else 0.75, -0.35, -155.0 if g.b_state == "windup" else -35.0
            else:
                sw = math.sin(now * 28.0) * 0.55
                ax_l, ay_l, az_l, arm_rx = 0.55, 1.30, -0.65 + sw * 0.3, -88.0
            hx, hy_w, hz = local_to_world(ox, oy, oz, yw, ax_l * 1.25, ay_l, az_l - 0.35)
            draw_giant_hat(hx, hy_w, hz, yw + now * 300.0, scale=1.18, col_main=0xffdf48 if g.b_state == "active" else 0xd82838)
        elif g.b_state == "stagger":
            ax_l, ay_l, az_l, arm_rx = side * 0.42, 1.05 + kneel, -0.25, -35.0
        else:
            asw = -math.sin(g.b_walk_t) * 0.24 * side
            az_l, arm_rx = asw, asw * 45.0
        lcube(ox, oy, oz, yw, ax_l, ay_l, az_l, 0.20, 0.54, 0.20, 0xffffff if hit_f else (0x20242c if ay_l > 1.35 else skin_col), rx=arm_rx, rz=arm_rz)


# --- BOSS 3: MAILMAN & MAIL CAR ---

def draw_mail_car(ox, oy, oz, yw):
    # Retro boxy white postal delivery truck (LLV) with red & blue stripes!
    # Main white cargo body
    lcube(ox, oy, oz, yw, 0.0, 1.05, 0.15, 1.75, 1.45, 3.00, 0xf2f4f8)
    # Hood in front (-Z is forward in local_to_world!)
    lcube(ox, oy, oz, yw, 0.0, 0.78, -1.65, 1.65, 0.88, 0.90, 0xe8ecf2)
    # Windshield
    lcube(ox, oy, oz, yw, 0.0, 1.38, -1.36, 1.56, 0.58, 0.08, 0x6cb8e8)
    # Iconic blue & red postal stripes along the sides
    lcube(ox, oy, oz, yw, 0.0, 0.72, 0.0, 1.80, 0.18, 3.45, 0x2248a8)
    lcube(ox, oy, oz, yw, 0.0, 0.92, 0.0, 1.80, 0.12, 3.45, 0xd82838)
    # Bumper & headlights
    lcube(ox, oy, oz, yw, 0.0, 0.34, -2.12, 1.78, 0.20, 0.16, 0x2c3038)
    lcube(ox, oy, oz, yw, -0.58, 0.78, -2.11, 0.28, 0.20, 0.06, 0xfff078)
    lcube(ox, oy, oz, yw, 0.58, 0.78, -2.11, 0.28, 0.20, 0.06, 0xfff078)
    # 4 black wheels
    for sx in (-0.88, 0.88):
        for sz in (-1.30, 1.05):
            lcube(ox, oy, oz, yw, sx, 0.32, sz, 0.22, 0.60, 0.60, 0x1a1c22)
    # Mailman peeking through windshield when driving!
    if g.car_in_seat:
        lcube(ox, oy, oz, yw, 0.28, 1.38, -0.95, 0.44, 0.44, 0.44, 0xf2c098)
        lcube(ox, oy, oz, yw, 0.28, 1.62, -0.95, 0.50, 0.16, 0.50, 0x224488)


def draw_mailman_boss():
    ox, oy, oz = g.bx, g.by, g.bz
    yw = g.b_yaw
    now = t()
    hit_f = g.b_flash > 0.0
    p2 = (g.b_phase == 2)

    if g.b_state == "dead":
        fall = min(1.0, g.b_state_t / 0.7)
        cyl(ox, 0.02, oz, 1.1, 0.02, 0x2d6b2a)
        cube(ox, 0.45 * (1.0 - fall * 0.5), oz, 1.0, 0.55, 1.6, 0x6498d8, ry=yw)
        cube(ox, 0.35, oz + 0.9, 0.55, 0.48, 0.55, 0xf2c29b, ry=yw)
        return

    draw_boss_telegraph()

    # Draw sky-dropping or driving Mail Car!
    if g.car_active:
        draw_mail_car(ox, g.car_y, oz, yw)
        if g.car_in_seat:
            return

    cyl(ox, 0.02, oz, 0.92, 0.02, 0x2d6b2a)
    bob = math.sin(g.b_walk_t) * 0.07 if g.b_state == "stalk" else math.sin(now * 3.5) * 0.03
    kneel = -0.45 if g.b_state == "stagger" else (-0.16 if g.b_state == "recover" else 0.0)
    torso_tilt = 22.0 if g.b_state == "stagger" else (24.0 if (g.b_state == "active" and g.b_atk == "mail_tackle") else 0.0)

    if g.b_state == "windup" and g.b_atk == "parcel_slam":
        oy += math.sin((g.b_state_t / max(0.01, g.b_state_len)) * 3.14159) * 1.1

    # Legs (navy postal trousers + black boots)
    leg_sw = math.sin(g.b_walk_t) * 0.24 if g.b_state == "stalk" else 0.0
    for side in (-1, 1):
        sw = leg_sw * side
        lcube(ox, oy, oz, yw, side * 0.28, 0.12, sw - 0.06, 0.28, 0.24, 0.46, 0xffffff if hit_f else 0x1e222a)
        lcube(ox, oy, oz, yw, side * 0.28, 0.58 + kneel * 0.4, sw * 0.6, 0.32, 0.76, 0.34, 0xffffff if hit_f else 0x223868)

    # Powder-blue postal shirt + dark tie + shoulder strap
    shirt_col = 0xffffff if hit_f else (0x4478c8 if p2 else 0x72a8e4)
    skin_col = 0xffffff if hit_f else 0xf2c098
    ty = 1.46 + bob + kneel
    lcube(ox, oy, oz, yw, 0.0, ty, 0.0, 0.96, 0.96, 0.58, shirt_col, rx=torso_tilt)
    lcube(ox, oy, oz, yw, 0.0, ty + 0.02, -0.30, 0.12, 0.54, 0.04, 0x1c2c52)
    # Leather strap diagonally across chest
    lcube(ox, oy, oz, yw, 0.0, ty + 0.02, -0.31, 0.96, 0.12, 0.06, 0x5c361a, rz=42.0)

    # Head + postal pith/visored cap + shades + thick mustache
    hy = 2.24 + bob + kneel
    lcube(ox, oy, oz, yw, 0.0, hy, 0.0, 0.56, 0.56, 0.54, skin_col)
    lcube(ox, oy, oz, yw, 0.0, hy + 0.26, 0.0, 0.62, 0.20, 0.62, 0x223868)
    lcube(ox, oy, oz, yw, 0.0, hy + 0.18, -0.34, 0.54, 0.07, 0.28, 0x162444)
    lcube(ox, oy, oz, yw, 0.0, hy + 0.28, -0.32, 0.16, 0.14, 0.06, 0xffdf48)
    # Shades & mustache
    lcube(ox, oy, oz, yw, 0.0, hy + 0.04, -0.29, 0.46, 0.14, 0.05, 0x14161c)
    lcube(ox, oy, oz, yw, 0.0, hy - 0.12, -0.29, 0.30, 0.09, 0.05, 0x3a2414)

    # Bookbag / Mailbag (slung at hip normally, or swung wide during bag_spin!)
    if g.b_state == "active" and g.b_atk == "bag_spin":
        # Extended swinging leather mailbag flying around him!
        bx_l, by_l, bz_l = local_to_world(ox, oy, oz, yw, 2.35, 1.30, 0.0)
        sx_l, sy_l, sz_l = local_to_world(ox, oy, oz, yw, 1.25, 1.35, 0.0)
        cube(sx_l, sy_l, sz_l, 2.1, 0.08, 0.10, 0x5c361a, ry=yw)
        cube(bx_l, by_l, bz_l, 0.78, 0.66, 0.46, 0x8b5228, ry=yw)
        cube(bx_l, by_l + 0.14, bz_l, 0.80, 0.24, 0.48, 0x6b3c1c, ry=yw)
    else:
        lcube(ox, oy, oz, yw, -0.62, 1.10 + bob + kneel, 0.12, 0.32, 0.62, 0.56, 0x8b5228)
        lcube(ox, oy, oz, yw, -0.64, 1.24 + bob + kneel, 0.12, 0.34, 0.20, 0.58, 0x6b3c1c)

    # Reading Open Newspaper during paper_heal!
    if g.b_atk == "paper_heal" and g.b_state in ("windup", "active"):
        lcube(ox, oy, oz, yw, -0.26, 1.72 + bob, -0.78, 0.54, 0.72, 0.05, 0xf2f0e6, rz=10.0)
        lcube(ox, oy, oz, yw, 0.26, 1.72 + bob, -0.78, 0.54, 0.72, 0.05, 0xe8e6dc, rz=-10.0)
        lcube(ox, oy, oz, yw, 0.0, 1.94 + bob, -0.82, 0.78, 0.12, 0.04, 0x222630)

    # Giant Cardboard Parcel during parcel_slam!
    if g.b_atk == "parcel_slam" and g.b_state in ("windup", "active"):
        py_b = 2.85 + bob if g.b_state == "windup" else 0.55
        pz_b = -0.25 if g.b_state == "windup" else -0.95
        lcube(ox, oy, oz, yw, 0.0, py_b, pz_b, 1.15, 0.92, 0.95, 0xc28a4e)
        lcube(ox, oy, oz, yw, 0.0, py_b, pz_b, 1.18, 0.14, 0.98, 0xe8d098)

    # Arms
    for side in (-1, 1):
        ax_l, ay_l, az_l = side * 0.64, 1.50 + bob + kneel, -0.05
        arm_rx, arm_rz = 0.0, 0.0
        if g.b_atk == "paper_heal" and g.b_state in ("windup", "active"):
            ax_l, ay_l, az_l, arm_rx = side * 0.46, 1.66, -0.52, -80.0
        elif g.b_atk == "parcel_slam" and g.b_state == "windup":
            ax_l, ay_l, az_l, arm_rx = side * 0.56, 2.40, -0.15, -165.0
        elif g.b_atk == "bag_spin" and g.b_state == "active":
            ax_l, ay_l, az_l, arm_rz = side * 0.85, 1.50, 0.0, side * 85.0
        elif g.b_state == "stagger":
            ax_l, ay_l, az_l, arm_rx = side * 0.48, 1.24 + kneel, -0.35, -40.0
        else:
            asw = -math.sin(g.b_walk_t) * 0.25 * side
            az_l, arm_rx = asw, asw * 45.0
        lcube(ox, oy, oz, yw, ax_l, ay_l, az_l, 0.24, 0.68, 0.24, shirt_col if ay_l > 1.7 else skin_col, rx=arm_rx, rz=arm_rz)


def draw_boss():
    if g.boss_id == 0:
        draw_dad_boss()
    elif g.boss_id == 1:
        draw_teddy_boss()
    else:
        draw_mailman_boss()


def draw_projectiles():
    for pr in g.projs:
        kind = pr["kind"]
        x, y, z, sp = pr["x"], pr["y"], pr["z"], pr["spin"]
        cyl(x, 0.03, z, pr["r"] * 0.65, 0.02, 0x265824)
        if kind == "hat":
            draw_giant_hat(x, y, z, sp, scale=1.35, col_main=0xff3848, col_band=0xffdf48)
        elif kind == "baseball":
            sphere(x, y, z, 0.26, 0xffffff)
            cube(x, y, z, 0.56, 0.08, 0.08, 0xe82838, ry=sp, rx=sp * 0.5)
        elif kind == "newspaper":
            cube(x, y, z, 0.75, 0.22, 0.22, 0xf2f0e4, ry=sp, rz=25.0)
            cube(x, y, z, 0.14, 0.26, 0.26, 0xd83232, ry=sp, rz=25.0)
        elif kind == "letter":
            cube(x, y, z, 0.58, 0.06, 0.40, 0xf8f8f4, ry=sp)
            cube(x, y + 0.04, z, 0.14, 0.04, 0.14, 0xd83232, ry=sp)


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
# 2D HUD (INTRO, BOSS SELECT, COMBAT HUD, GAME OVER)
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


def draw_intro_hud(now):
    rect(0, 0, 320, 240, 0x3808101c)

    # Top Title Banner
    rect(18, 12, 284, 46, 0xe00c1220)
    rect(18, 12, 284, 3, 0xffdf48)
    rect(18, 56, 284, 2, 0x3a5272)
    center_text("OAK STREET NEIGHBORHOOD", 18, 0x52f2ff, small=True)
    ttl = "KING OF THE BLOCK"
    tx = center_x(ttl)
    text(ttl, tx + 1, 30, 0x161c28)
    text(ttl, tx, 29, 0xffdf48)
    center_text("WORK YOUR WAY UP THE RANKS", 46, 0xe4eef8, small=True)

    # Story / Loading Box
    rect(18, 66, 284, 114, 0xe00a0f1c)
    rect(18, 66, 284, 2, 0x52f2ff)
    center_text("YOU'RE THE NEW KID ON THE BLOCK!", 74, 0xffdf48)
    center_text("ARMED WITH A POOL NOODLE AND YOUR", 93, 0xd8e8f8, small=True)
    center_text("ANT-HILL BACKPACK, IT'S TIME TO PROVE", 102, 0xd8e8f8, small=True)
    center_text("WHO REALLY RUNS THIS NEIGHBORHOOD.", 111, 0xd8e8f8, small=True)
    center_text("BEAT DAD, TEDDY & TIMMY, AND THE MAILMAN", 124, 0x80ff88, small=True)
    center_text("TO CLAIM THE CROWN!", 133, 0x80ff88, small=True)

    # Retro Loading Bar
    load_p = clamp(g.intro_t / 1.1, 0.0, 1.0)
    draw_bar(42, 148, 236, 8, load_p * 100.0, load_p * 100.0, 100.0, 0x52f2ff)
    if load_p < 1.0:
        center_text("LOADING BLOCK... " + str(int(load_p * 100)) + "%", 162, 0x9ec8e8, small=True)
    else:
        pulse = (int(now * 3.0) % 2) == 0
        center_text("CLICK OR PRESS SPACE TO CHOOSE BOSS", 161, 0xffdf48 if pulse else 0xd4a428, small=True)

    # Controls strip
    rect(18, 188, 284, 42, 0xd80c1220)
    rect(18, 188, 284, 2, 0x3a5272)
    center_text("WASD: MOVE  SPACE/SHIFT: DASH ROLL  Q/R: JUICE", 195, 0xd8e8f8, small=True)
    center_text("LMB: LIGHT ATTACK   RMB: HEAVY ATTACK", 205, 0x9ec8e8, small=True)
    center_text("DASH + CLICK: SPEAR LUNGE (HIGH STAMINA!)", 215, 0xffdf48, small=True)


def draw_select_hud(now):
    rect(0, 0, 320, 240, 0x2808101c)

    # Header
    rect(14, 8, 292, 38, 0xe00c1220)
    rect(14, 8, 292, 3, 0xffdf48)
    center_text("KING OF THE BLOCK", 14, 0xffdf48)
    center_text("SELECT YOUR OPPONENT  (A/D, 1-3, OR CLICK)", 32, 0x52f2ff, small=True)

    # Currently highlighted boss subtitle floating mid-top
    bdef = BOSS_DEFS[g.selected_boss]
    rect(34, 50, 252, 16, 0xb80a0e18)
    center_text(bdef["name"], 55, 0xffe8a8, small=True)

    # 3 Boss Selection Cards
    for i in range(3):
        bd = BOSS_DEFS[i]
        cx = 12 + i * 101
        cy = 146
        sel = (i == g.selected_boss)
        bg = 0xe8162034 if sel else 0xd00c1220
        rect(cx, cy, 94, 72, bg)
        if sel:
            rect(cx, cy, 94, 3, 0xffdf48)
            rect(cx, cy + 70, 94, 2, 0xffdf48)
            rect(cx, cy, 2, 72, 0xffdf48)
            rect(cx + 92, cy, 2, 72, 0xffdf48)
        else:
            rect(cx, cy, 94, 2, 0x3a5272)

        num_lbl = str(i + 1) + ". " + bd["short"]
        shadow_text(num_lbl, cx + 6, cy + 8, 0xffdf48 if sel else 0xe0eaf4)
        shadow_text(bd["diff"], cx + 6, cy + 25, bd["diff_col"], small=True)
        shadow_text(bd["tag"], cx + 6, cy + 35, 0xb8cce0, small=True)
        shadow_text("HP: " + str(bd["hp"]), cx + 6, cy + 46, 0xff8088, small=True)
        if g.defeated[i]:
            shadow_text("CROWNED!", cx + 6, cy + 58, 0xffdf48, small=True)
        elif sel:
            shadow_text("> FIGHT! <", cx + 6, cy + 58, 0x52f2ff, small=True)

    pulse = (int(now * 3.0) % 2) == 0
    center_text("CLICK A BOSS OR PRESS SPACE TO FIGHT!", 224, 0xffdf48 if pulse else 0xd4a428, small=True)


def draw_hud():
    now = t()

    if g.mode == "verb":
        ui_verb_flash("FIGHT!", "DEFEAT THE NEIGHBORHOOD BOSS!", g.verb_t / 0.9, 0xffe058)
        return

    if g.mode == "intro":
        draw_intro_hud(now)
        return

    if g.mode == "select":
        draw_select_hud(now)
        return

    # Red edge flash when hit
    if g.hurt_flash > 0.0:
        rect(0, 0, 320, 6, 0xddff3244)
        rect(0, 234, 320, 6, 0xddff3244)
        rect(0, 0, 6, 240, 0xddff3244)
        rect(314, 0, 6, 240, 0xddff3244)

    # Top-left: Player HP, Stamina, Juice Boxes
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

    # Timmy's sideline trash-talk box (Boss 2)
    if g.boss_id == 1 and g.timmy_quote_t > 0.0 and g.mode == "play":
        qt = 'TIMMY: "' + g.timmy_quote + '"'
        qw = min(300, len(qt) * 4 + 14)
        qx = int(160 - qw * 0.5)
        rect(qx, 66, qw, 14, 0xd0102414)
        rect(qx, 66, qw, 2, 0x62f29c)
        center_text(qt, 71, 0xc8ffd4, small=True)

    # Mailman Newspaper Heal interrupt countdown bar!
    if g.boss_id == 2 and g.b_state == "active" and g.b_atk == "paper_heal" and g.mode == "play":
        rem = max(0.0, g.b_state_len - g.b_state_t)
        rect(74, 68, 172, 22, 0xd80c1c14)
        rect(74, 68, 172, 2, 0x62f29c)
        center_text("HIT TO STOP HEAL! " + fmt_time(rem) + "s", 73, 0x62f29c, small=True)
        draw_bar(84, 82, 152, 5, g.b_state_t, g.b_state_t, g.b_state_len, 0x62f29c)

    # Center-top telegraph / phase banner
    if g.banner_t > 0.0 and g.mode == "play":
        bw = min(296, len(g.banner_msg) * 7 + 20)
        bx = int(160 - bw * 0.5)
        rect(bx, 44, bw, 18, 0xc80e1018)
        rect(bx, 44, bw, 2, g.banner_col)
        center_text(g.banner_msg, 47, g.banner_col)

    # Bottom Elden Ring Boss Health Bar
    if g.mode == "play":
        bdef = BOSS_DEFS[g.boss_id]
        bname = bdef["name"] if g.b_phase == 1 else bdef["p2_name"]
        shadow_text(bname, 26, 206, 0xffe8a8, small=True)
        draw_bar(26, 214, 268, 3, g.b_poise, g.b_poise, g.b_max_poise, 0x52f2ff, bg=0x88101420)
        draw_bar(26, 219, 268, 9, g.b_hp, g.b_hp_disp, g.b_max_hp, 0xc8242e)
        center_text("LMB:LIGHT  RMB:HEAVY  SPACE:DASH  DASH+ATK:LUNGE", 232, 0xa8bac8, small=True)

    # Floating popups
    for p in g.popups:
        msg, px, py, col, age, life = p
        shadow_text(msg, int(px - len(msg) * 3.5), int(py), col)

    # Win / Defeat Overlay
    if g.mode == "over":
        bdef = BOSS_DEFS[g.boss_id]
        rect(0, 0, 320, 240, 0x9906080e)
        rect(22, 42, 276, 154, 0xe80d121e)
        ban_col = 0xffdf48 if g.won else 0xff4048
        rect(22, 42, 276, 3, ban_col)
        rect(22, 194, 276, 2, ban_col)
        center_text(bdef["win_title"] if g.won else bdef["lose_title"], 52, ban_col)
        center_text("SCORE: " + str(g.score), 76, 0xffffff)
        center_text("TIME: " + fmt_time(g.elapsed) + "s   HP LEFT: " + str(g.p_hp), 96, 0xc8daf0, small=True)
        center_text("PERFECT ROLLS: " + str(g.perfect_dodges) + "   HITS: " + str(g.hits_landed), 108, 0x62f29c, small=True)
        if g.won:
            if g.defeated[0] and g.defeated[1] and g.defeated[2]:
                center_text("ALL 3 BEATEN! YOU ARE KING OF THE BLOCK!", 124, 0xffdf48, small=True)
            else:
                center_text(bdef["win_sub"], 124, 0x52f2ff, small=True)
        if not challenge_mode():
            pulse = (int(now * 3.0) % 2) == 0
            center_text("LMB / SPACE: REMATCH", 148, 0x62f29c if pulse else 0x38a864)
            center_text("RMB / B / ESC: BOSS SELECT", 168, 0x9ec8e8, small=True)


def draw_game():
    shx = (rnd(2.0) - 1.0) * g.shake * 0.25 if g.shake > 0.01 else 0.0
    shy = (rnd(2.0) - 1.0) * g.shake * 0.20 if g.shake > 0.01 else 0.0
    cam(g.cx + shx, g.cy + shy, g.cz, g.tx + shx * 0.4, g.ty + shy * 0.4, g.tz, 60)
    draw_arena()
    draw_player()
    draw_boss()
    draw_projectiles()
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
