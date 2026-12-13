# KICKING THE BALL
import math
from pyx_ui import ui_verb_flash
from pyx_score import quick_score, fmt_detail

PI = 3.14159265
PITCH_X = 16.0
PITCH_Z = 11.0
GOAL_Z = 2.75
GOAL_H = 2.25
BALL_R = 0.34

class Obj:
    pass

g = Obj()
g.best = 0

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)

def lerp(a, b, f):
    return a + (b - a) * f

def hypot(a, b):
    return math.sqrt(a * a + b * b)

def atan2_approx(y, x):
    if abs(x) < 1e-6 and abs(y) < 1e-6:
        return 0.0
    ax = abs(x)
    ay = abs(y)
    if ax >= ay:
        u = ay / ax
        a = u * (0.97239411 - 0.19194795 * u * u)
    else:
        u = ax / ay
        a = PI * 0.5 - u * (0.97239411 - 0.19194795 * u * u)
    if x < 0.0:
        a = PI - a
    if y < 0.0:
        a = -a
    return a

def wrap_ang(a):
    while a > PI:
        a -= PI * 2.0
    while a < -PI:
        a += PI * 2.0
    return a

def lerp_ang(a, b, f):
    return wrap_ang(a + wrap_ang(b - a) * f)

def ctext(s, y, col, small=False):
    cw = 4 if small else 7
    x = int(160 - len(s) * cw * 0.5)
    text(s, x + 1, y + 1, 0x080a10, small=small)
    text(s, x, y, col, small=small)

def make_player(idx, team, role, x, z, skin):
    p = Obj()
    p.idx = idx
    p.team = team
    p.role = role
    p.home_x = x
    p.home_z = z
    p.x = x
    p.z = z
    p.vx = 0.0
    p.vz = 0.0
    p.ang = 0.0 if team == 0 else PI
    p.skin = skin
    p.phase = rnd(6.28)
    p.kick_t = 0.0
    p.steal_cd = 0.0
    p.ai_hold = 0.0
    p.ai_windup = 0.0
    p.ai_target_z = 0.0
    p.ai_think_t = rnd(0.35)
    p.ai_off_x = (rnd(2.0) - 1.0) * 1.1
    p.ai_off_z = (rnd(2.0) - 1.0) * 1.2
    p.ai_react_bx = 0.0
    p.ai_react_bz = 0.0
    p.ai_spd_mul = 0.88 + rnd(0.20)
    p.ai_hesitate = 0.0
    p.ai_hold_lim = 0.32 + rnd(0.32)
    p.ai_weave_f = 1.8 + rnd(1.4)
    p.ai_weave_a = 1.1 + rnd(1.2)
    return p

def make_goalie(team):
    gk = Obj()
    gk.team = team
    gk.home_x = -PITCH_X + 0.72 if team == 0 else PITCH_X - 0.72
    gk.x = gk.home_x
    gk.z = 0.0
    gk.vz = 0.0
    gk.ang = 0.0 if team == 0 else PI
    gk.skin = 0xe8b896 if team == 0 else 0xc68b59
    gk.phase = rnd(6.28)
    gk.think_t = rnd(0.35)
    gk.err_z = 0.0
    gk.dive_t = 0.0
    gk.dive_dir = 0.0
    gk.block_t = 0.0
    gk.save_cd = 0.0
    return gk

def reset_positions():
    skins = [0xe8b896, 0xc68b59, 0x8d5524, 0xf1c27d, 0xd99b72, 0x6f4325]
    specs = [
        (0, "fwd", -2.2, 0.0),
        (0, "wing", -5.2, -4.4),
        (0, "def", -10.0, 2.2),
        (1, "fwd", 2.2, 0.0),
        (1, "wing", 5.2, 4.4),
        (1, "def", 10.0, -2.2),
    ]
    g.players = []
    for i in range(6):
        tm, rl, hx, hz = specs[i]
        g.players.append(make_player(i, tm, rl, hx, hz, skins[i]))
    g.goalies = [make_goalie(0), make_goalie(1)]
    g.save_msg_t = 0.0
    g.save_msg_team = -1
    g.bx = 0.0
    g.by = BALL_R
    g.bz = 0.0
    g.bvx = 0.0
    g.bvy = 0.0
    g.bvz = 0.0
    g.owner = -1
    g.ctrl_idx = 0
    g.last_kicker = -1
    g.charging = False
    g.charge = 0.0
    g.charge_dir = 1.0
    g.aim_ang = 0.0
    g.mouse_aim = False
    g.press_mx = 0.0
    g.press_my = 0.0

def start_cutscene():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "cutscene"
    g.submitted = False
    g.score = 0
    g.timer = 0.0
    g.cut_t = 0.0
    g.goal_t = 0.0
    g.winner = -1
    g.blue_goals = 0
    g.red_goals = 0
    g.particles = []
    reset_positions()
    for p in g.players:
        p.x = p.home_x * 1.45
        p.z = p.home_z * 1.25
    g.cam_x = 0.0
    g.cam_y = 14.0
    g.cam_z = 16.0
    g.tx = 0.0
    g.ty = 0.5
    g.tz = 0.0
    sfx("whistle", 0.7)

def end_run(score, detail):
    g.state = "over"
    g.over_t = t()
    g.score = int(score)
    if g.score > g.best:
        g.best = g.score
    if not g.submitted:
        g.submitted = True
        challenge_submit(g.score, fmt_detail(detail))

def _init():
    psx(1, 1)
    g.over_t = 0.0
    g.verb_t = 0.0
    if challenge_mode():
        start_cutscene()
        for p in g.players:
            p.x = p.home_x
            p.z = p.home_z
            p.vx = 0.0
            p.vz = 0.0
            p.ang = 0.0 if p.team == 0 else PI
        g.cam_x = 0.0
        g.cam_y = 11.4
        g.cam_z = 14.2
        g.tx = 0.0
        g.ty = 0.5
        g.tz = 0.0
        g.state = "verb"
        g.verb_t = 0.0
    else:
        g.state = "title"
        g.submitted = False
        g.score = 0
        g.timer = 0.0
        g.blue_goals = 0
        g.red_goals = 0
        g.winner = -1
        g.particles = []
        reset_positions()
        g.cam_x = 0.0
        g.cam_y = 11.5
        g.cam_z = 14.5
        g.tx = 0.0
        g.ty = 0.5
        g.tz = 0.0

def spawn_burst(x, y, z, col, count):
    for _ in range(count):
        pt = Obj()
        pt.x = x
        pt.y = y
        pt.z = z
        ang = rnd(PI * 2.0)
        spd = 1.5 + rnd(5.0)
        pt.vx = math.cos(ang) * spd
        pt.vy = 2.5 + rnd(5.5)
        pt.vz = math.sin(ang) * spd
        pt.life = 0.6 + rnd(0.6)
        pt.col = col
        g.particles.append(pt)

def update_particles(d):
    alive = []
    for pt in g.particles:
        pt.life -= d
        if pt.life > 0.0:
            pt.vy -= 14.0 * d
            pt.x += pt.vx * d
            pt.y += pt.vy * d
            pt.z += pt.vz * d
            if pt.y < 0.06:
                pt.y = 0.06
                pt.vy = abs(pt.vy) * 0.4
            alive.append(pt)
    g.particles = alive

def mouse_ground_point():
    fx = g.tx - g.cam_x
    fy = g.ty - g.cam_y
    fz = g.tz - g.cam_z
    fl = math.sqrt(fx * fx + fy * fy + fz * fz)
    if fl < 1e-5:
        return (0.0, 0.0, False)
    fx /= fl
    fy /= fl
    fz /= fl
    rx = -fz
    rz = fx
    rl = hypot(rx, rz)
    if rl < 1e-5:
        return (0.0, 0.0, False)
    rx /= rl
    rz /= rl
    # up = right x forward
    ux = -rz * fy
    uy = rz * fx - rx * fz
    uz = rx * fy
    half_h = 0.41421356
    half_w = half_h * (320.0 / 240.0)
    nx = (mouse_x() / 160.0) - 1.0
    ny = 1.0 - (mouse_y() / 120.0)
    dx = fx + rx * nx * half_w + ux * ny * half_h
    dy = fy + uy * ny * half_h
    dz = fz + rz * nx * half_w + uz * ny * half_h
    if dy >= -0.02:
        return (0.0, 0.0, False)
    hit_t = -g.cam_y / dy
    return (g.cam_x + hit_t * dx, g.cam_z + hit_t * dz, True)

def kick_ball(p, ang, power, loft):
    p.ang = ang
    p.kick_t = 0.32
    p.steal_cd = 0.35
    g.owner = -1
    g.last_kicker = p.idx
    dx = math.cos(ang)
    dz = math.sin(ang)
    if hypot(g.bx - p.x, g.bz - p.z) < 1.75 and g.by < 1.35:
        g.bx = p.x + dx * 0.65
        g.bz = p.z + dz * 0.65
        g.bvx = dx * power + p.vx * 0.25
        g.bvz = dz * power + p.vz * 0.25
        g.bvy = loft
        sfx("kick", 0.85 if power > 12.0 else 0.6)
        spawn_burst(g.bx, 0.2, g.bz, 0xeeeeee, 6)
    else:
        sfx("pass", 0.45)

def switch_friendly_legs():
    # Only switch manually when Blue team does not currently have possession
    if g.owner >= 0 and g.players[g.owner].team == 0:
        return
    best_i = -1
    best_d = 9999.0
    for i in range(3):
        if i == g.ctrl_idx:
            continue
        p = g.players[i]
        d = hypot(g.bx - p.x, g.bz - p.z)
        if d < best_d:
            best_d = d
            best_i = i
    if best_i >= 0:
        g.ctrl_idx = best_i
        g.charging = False
        g.charge = 0.0
        sfx("pass", 0.4)

def update_player_motion(p, mx, mz, max_spd, d):
    if p.steal_cd > 0.0:
        p.steal_cd = max(0.0, p.steal_cd - d)
    if p.kick_t > 0.0:
        p.kick_t = max(0.0, p.kick_t - d)
    ml = hypot(mx, mz)
    if ml > 1e-4:
        mx /= ml
        mz /= ml
        tvx = mx * max_spd
        tvz = mz * max_spd
        p.vx = lerp(p.vx, tvx, clamp(d * 11.0, 0.0, 1.0))
        p.vz = lerp(p.vz, tvz, clamp(d * 11.0, 0.0, 1.0))
        p.ang = lerp_ang(p.ang, atan2_approx(mz, mx), clamp(d * 12.0, 0.0, 1.0))
    else:
        p.vx = lerp(p.vx, 0.0, clamp(d * 12.0, 0.0, 1.0))
        p.vz = lerp(p.vz, 0.0, clamp(d * 12.0, 0.0, 1.0))
    p.x = clamp(p.x + p.vx * d, -PITCH_X + 0.4, PITCH_X - 0.4)
    p.z = clamp(p.z + p.vz * d, -PITCH_Z + 0.4, PITCH_Z - 0.4)
    spd = hypot(p.vx, p.vz)
    if spd > 0.25:
        p.phase += d * (4.5 + spd * 1.45)

def resolve_player_collisions():
    for i in range(6):
        a = g.players[i]
        for j in range(i + 1, 6):
            b = g.players[j]
            dx = b.x - a.x
            dz = b.z - a.z
            dist = hypot(dx, dz)
            min_d = 0.78
            if dist < min_d:
                if dist < 1e-4:
                    dx = 1.0
                    dz = 0.0
                    dist = 1.0
                push = (min_d - dist) * 0.5
                nx = dx / dist
                nz = dz / dist
                a.x -= nx * push
                a.z -= nz * push
                b.x += nx * push
                b.z += nz * push
    # Keep field players from overlapping the floating torso-and-arms goalies
    for p in g.players:
        for gk in g.goalies:
            dx = p.x - gk.x
            dz = p.z - gk.z
            dist = hypot(dx, dz)
            min_d = 0.92
            if dist < min_d:
                if dist < 1e-4:
                    dx = 1.0 if gk.team == 0 else -1.0
                    dz = 0.0
                    dist = 1.0
                push = min_d - dist
                p.x = clamp(p.x + (dx / dist) * push, -PITCH_X + 0.4, PITCH_X - 0.4)
                p.z = clamp(p.z + (dz / dist) * push, -PITCH_Z + 0.4, PITCH_Z - 0.4)

def update_controlled_player(d):
    p = g.players[g.ctrl_idx]
    hold_kick = btn(4) or mouse_btn(0)
    if (btnp(4) or mouse_btnp(0)) and not g.charging:
        g.charging = True
        g.charge = 0.16
        g.charge_dir = 1.0
        g.aim_ang = p.ang
        g.mouse_aim = mouse_btnp(0)
        g.press_mx = mouse_x()
        g.press_my = mouse_y()
        if g.mouse_aim:
            wx, wz, ok = mouse_ground_point()
            if ok and hypot(wx - p.x, wz - p.z) > 0.25:
                g.aim_ang = atan2_approx(wz - p.z, wx - p.x)

    if g.charging:
        if hold_kick:
            g.charge += g.charge_dir * d * 1.15
            if g.charge >= 1.0:
                g.charge = 1.0
                g.charge_dir = -1.0
            elif g.charge <= 0.18:
                g.charge = 0.18
                g.charge_dir = 1.0

            ax = 0.0
            az = 0.0
            if btn(0):
                ax -= 1.0
            if btn(1):
                ax += 1.0
            if btn(2):
                az -= 1.0
            if btn(3):
                az += 1.0

            if ax != 0.0 or az != 0.0:
                g.aim_ang = lerp_ang(g.aim_ang, atan2_approx(az, ax), clamp(d * 14.0, 0.0, 1.0))
                g.mouse_aim = False
            elif mouse_btn(0):
                if hypot(mouse_x() - g.press_mx, mouse_y() - g.press_my) > 3.0:
                    g.mouse_aim = True
                if g.mouse_aim:
                    wx, wz, ok = mouse_ground_point()
                    if ok and hypot(wx - p.x, wz - p.z) > 0.25:
                        g.aim_ang = atan2_approx(wz - p.z, wx - p.x)

            # Stop moving while aiming; turn legs cleanly toward aim direction
            update_player_motion(p, 0.0, 0.0, 0.0, d)
            p.ang = lerp_ang(p.ang, g.aim_ang, clamp(d * 18.0, 0.0, 1.0))
            return
        else:
            pwr = 7.5 + g.charge * 17.5
            loft = 1.4 + g.charge * 5.8
            kick_ball(p, g.aim_ang, pwr, loft)
            g.charging = False
            g.charge = 0.0
            return

    mx = 0.0
    mz = 0.0
    if btn(0):
        mx -= 1.0
    if btn(1):
        mx += 1.0
    if btn(2):
        mz -= 1.0
    if btn(3):
        mz += 1.0
    spd = 6.3 if g.owner == p.idx else 6.8
    update_player_motion(p, mx, mz, spd, d)

    if btnp(5) or keyp("q") or keyp("tab") or mouse_btnp(1):
        switch_friendly_legs()

def closest_to_ball(team, exclude=-1):
    best_i = -1
    best_d = 9999.0
    for p in g.players:
        if p.team != team or p.idx == exclude:
            continue
        dist = hypot(g.bx - p.x, g.bz - p.z)
        if dist < best_d:
            best_d = dist
            best_i = p.idx
    return best_i

def nearest_opponent_dist(p):
    best_d = 9999.0
    for q in g.players:
        if q.team != p.team:
            dist = hypot(q.x - p.x, q.z - p.z)
            if dist < best_d:
                best_d = dist
    return best_d

def update_ai_player(p, presser_blue, presser_red, d):
    # Periodic human-like re-evaluation: delayed ball read, slight wander offset, occasional hesitation
    p.ai_think_t -= d
    if p.ai_think_t <= 0.0:
        p.ai_think_t = 0.22 + rnd(0.28)
        p.ai_off_x = (rnd(2.0) - 1.0) * 1.45
        p.ai_off_z = (rnd(2.0) - 1.0) * 1.65
        # Perceived ball position with slight anticipation/noise instead of robotic lock-on
        lead = 0.08 + rnd(0.16)
        p.ai_react_bx = clamp(g.bx + g.bvx * lead + (rnd(2.0) - 1.0) * 0.85, -PITCH_X + 0.6, PITCH_X - 0.6)
        p.ai_react_bz = clamp(g.bz + g.bvz * lead + (rnd(2.0) - 1.0) * 0.95, -PITCH_Z + 0.6, PITCH_Z - 0.6)
        p.ai_spd_mul = 0.84 + rnd(0.24)
        if rnd(1.0) < 0.14:
            p.ai_hesitate = 0.12 + rnd(0.18)

    if p.ai_hesitate > 0.0:
        p.ai_hesitate = max(0.0, p.ai_hesitate - d)
        if g.owner != p.idx:
            update_player_motion(p, 0.0, 0.0, 0.0, d)
            return

    if p.team == 0:
        # Friendly AI (never steals from controlled teammate)
        blue_has = (g.owner >= 0 and g.players[g.owner].team == 0)
        if blue_has:
            # Make forward support runs in lanes with natural variation
            lane_z = -5.2 if p.role == "wing" else (4.6 if p.role == "def" else 0.0)
            if p.idx == 0:
                lane_z = -2.8 if g.bz > 0 else 2.8
            tx = clamp(p.ai_react_bx + (5.0 if p.role != "def" else -1.5) + p.ai_off_x, -11.0, 13.5)
            tz = clamp(lane_z + p.ai_off_z, -9.0, 9.0)
            if hypot(tx - p.x, tz - p.z) > 0.85:
                update_player_motion(p, tx - p.x, tz - p.z, 5.5 * p.ai_spd_mul, d)
            else:
                update_player_motion(p, 0.0, 0.0, 0.0, d)
        else:
            if p.idx == presser_blue:
                tx = p.ai_react_bx + p.ai_off_x * 0.35
                tz = p.ai_react_bz + p.ai_off_z * 0.35
                update_player_motion(p, tx - p.x, tz - p.z, 5.85 * p.ai_spd_mul, d)
            else:
                tx = clamp(p.ai_react_bx - 5.5 + p.ai_off_x, -13.8, 5.0)
                tz = clamp(p.ai_react_bz * 0.45 + (2.5 if p.role == "def" else -3.5) + p.ai_off_z, -8.0, 8.0)
                if hypot(tx - p.x, tz - p.z) > 0.9:
                    update_player_motion(p, tx - p.x, tz - p.z, 5.2 * p.ai_spd_mul, d)
                else:
                    update_player_motion(p, 0.0, 0.0, 0.0, d)
        return

    # Enemy AI (Red attacks -PITCH_X)
    if g.owner == p.idx:
        p.ai_hold += d
        # Choose shot or pass with natural timing & aim variance
        if p.ai_windup <= 0.0:
            opp_d = nearest_opponent_dist(p)
            shoot_x = -2.8 if rnd(1.0) < 0.06 else -4.2
            if p.x < shoot_x and p.ai_hold > p.ai_hold_lim:
                p.ai_windup = 0.24 + rnd(0.22)
                ctrl_p = g.players[g.ctrl_idx]
                base_tz = -1.75 if ctrl_p.z > 0.0 else 1.75
                p.ai_target_z = clamp(base_tz + (rnd(2.0) - 1.0) * 1.15, -GOAL_Z + 0.35, GOAL_Z - 0.35)
                p.ai_hold_lim = 0.30 + rnd(0.35)
            elif opp_d < 2.3 and p.ai_hold > 0.32:
                # Look for an open Red teammate ahead
                best_tm = None
                for q in g.players:
                    if q.team == 1 and q.idx != p.idx and q.x < p.x - 1.0:
                        best_tm = q
                        break
                if best_tm is not None:
                    ang = atan2_approx(best_tm.z - p.z, best_tm.x - p.x) + (rnd(2.0) - 1.0) * 0.14
                    kick_ball(p, ang, 12.5 + rnd(2.5), 1.6 + rnd(0.6))
                    p.ai_hold = 0.0
                    return
        if p.ai_windup > 0.0:
            p.ai_windup -= d
            ang = atan2_approx(p.ai_target_z - p.z, -PITCH_X - p.x)
            p.ang = lerp_ang(p.ang, ang, clamp(d * 12.0, 0.0, 1.0))
            update_player_motion(p, 0.0, 0.0, 0.0, d)
            if p.ai_windup <= 0.0:
                shot_ang = ang + (rnd(2.0) - 1.0) * 0.16
                kick_ball(p, shot_ang, 17.5 + rnd(4.5), 2.2 + rnd(2.2))
                p.ai_hold = 0.0
            return

        # Dribble toward Blue goal with randomized weave
        weave = math.sin(g.timer * p.ai_weave_f + p.idx * 2.1) * p.ai_weave_a + p.ai_off_z * 0.45
        tx = -PITCH_X + 1.5
        tz = clamp(p.z * 0.65 + weave, -6.5, 6.5)
        update_player_motion(p, tx - p.x, tz - p.z, 5.65 * p.ai_spd_mul, d)
        return

    p.ai_hold = 0.0
    p.ai_windup = 0.0
    red_has = (g.owner >= 0 and g.players[g.owner].team == 1)
    if red_has:
        if p.role == "def":
            tx = clamp(p.ai_react_bx + 6.5 + p.ai_off_x, 4.0, 13.8)
            tz = clamp(p.ai_react_bz * 0.4 + p.ai_off_z, -3.8, 3.8)
        else:
            tx = clamp(p.ai_react_bx - 4.8 + p.ai_off_x, -13.5, 11.0)
            tz = clamp((-5.5 if p.ai_react_bz > 0.0 else 5.5) + p.ai_off_z, -9.0, 9.0)
        update_player_motion(p, tx - p.x, tz - p.z, 5.2 * p.ai_spd_mul, d)
    else:
        if p.idx == presser_red:
            tx = p.ai_react_bx + p.ai_off_x * 0.42
            tz = p.ai_react_bz + p.ai_off_z * 0.42
            update_player_motion(p, tx - p.x, tz - p.z, 5.85 * p.ai_spd_mul, d)
        elif p.role == "def":
            tx = clamp(p.ai_react_bx + 7.0 + p.ai_off_x, 5.8, 14.0)
            tz = clamp(p.ai_react_bz * 0.38 + p.ai_off_z * 0.7, -3.2, 3.2)
            update_player_motion(p, tx - p.x, tz - p.z, 5.3 * p.ai_spd_mul, d)
        else:
            tx = clamp(p.ai_react_bx + 3.5 + p.ai_off_x, -9.0, 12.0)
            tz = clamp(p.ai_react_bz * 0.5 + (3.2 if p.idx == 4 else -3.2) + p.ai_off_z, -8.5, 8.5)
            update_player_motion(p, tx - p.x, tz - p.z, 5.0 * p.ai_spd_mul, d)

def update_goalie(gk, d):
    gk.phase += d * 5.2
    if gk.save_cd > 0.0:
        gk.save_cd = max(0.0, gk.save_cd - d)
    if gk.block_t > 0.0:
        gk.block_t = max(0.0, gk.block_t - d)
    if gk.dive_t > 0.0:
        gk.dive_t = max(0.0, gk.dive_t - d)

    gk.think_t -= d
    if gk.think_t <= 0.0:
        gk.think_t = 0.28 + rnd(0.32)
        gk.err_z = (rnd(2.0) - 1.0) * 0.55

    # Track ball across the goal mouth with slight imperfection so good corner shots can score
    out_dir = 1.0 if gk.team == 0 else -1.0
    shot_coming = (g.bvx * out_dir < -4.5) and (abs(g.bx - gk.x) < 11.5)
    if shot_coming:
        eta = clamp(abs(gk.x - g.bx) / max(1.0, abs(g.bvx)), 0.0, 0.7)
        pred_z = g.bz + g.bvz * eta + gk.err_z * 0.65
        if gk.dive_t <= 0.0 and abs(pred_z - gk.z) > 0.65:
            gk.dive_t = 0.42
            gk.dive_dir = 1.0 if pred_z > gk.z else -1.0
    else:
        pred_z = g.bz * 0.62 + gk.err_z

    target_z = clamp(pred_z, -GOAL_Z + 0.55, GOAL_Z - 0.55)
    dz = target_z - gk.z
    max_spd = 5.4 if gk.dive_t > 0.0 else 4.1
    if abs(dz) > 0.08:
        tvz = clamp(dz * 5.5, -max_spd, max_spd)
    else:
        tvz = 0.0
    gk.vz = lerp(gk.vz, tvz, clamp(d * 10.0, 0.0, 1.0))
    gk.z = clamp(gk.z + gk.vz * d, -GOAL_Z + 0.52, GOAL_Z - 0.52)
    gk.x = lerp(gk.x, gk.home_x + (out_dir * 0.25 if gk.block_t > 0.0 else 0.0), clamp(d * 8.0, 0.0, 1.0))

    # Torso + outstretched arms ball-blocking check
    if gk.save_cd <= 0.0 and abs(g.bx - gk.x) < 0.68 and abs(g.bz - gk.z) < 0.96 and g.by < 1.90:
        approaching = (g.bvx * out_dir < 1.5)
        if approaching:
            gk.save_cd = 0.45
            gk.block_t = 0.45
            g.owner = -1
            g.last_kicker = -1
            g.bx = gk.x + out_dir * 0.74
            g.bvx = out_dir * (9.0 + rnd(4.5))
            g.bvz = (g.bz - gk.z) * 4.2 + (rnd(2.0) - 1.0) * 3.2
            g.bvy = 2.6 + rnd(2.2)
            g.save_msg_t = 1.15
            g.save_msg_team = gk.team
            sfx("kick", 0.78)
            spawn_burst(g.bx, max(0.6, g.by), g.bz, 0xffee55, 10)

def update_ball_and_possession(d):
    # Check possession acquisition / steal
    if g.by < 1.05:
        for p in g.players:
            if p.steal_cd > 0.0:
                continue
            if g.owner == p.idx:
                continue
            dist = hypot(g.bx - p.x, g.bz - p.z)
            if dist < 0.92:
                if g.owner == -1:
                    g.owner = p.idx
                    p.ai_hold = 0.0
                    if p.team == 0 and g.ctrl_idx != p.idx:
                        # Auto-switch when another friendly leg-pair gains possession
                        g.ctrl_idx = p.idx
                        g.charging = False
                        g.charge = 0.0
                    sfx("pass", 0.35)
                    break
                elif g.players[g.owner].team != p.team:
                    prev = g.players[g.owner]
                    prev.steal_cd = 0.65
                    g.owner = p.idx
                    p.ai_hold = 0.0
                    if p.team == 0:
                        g.ctrl_idx = p.idx
                        g.charging = False
                        g.charge = 0.0
                    sfx("pass", 0.55)
                    spawn_burst(g.bx, 0.35, g.bz, 0xffdd55, 5)
                    break

    if g.owner >= 0:
        op = g.players[g.owner]
        drib_x = op.x + math.cos(op.ang) * 0.72
        drib_z = op.z + math.sin(op.ang) * 0.72
        g.bx = lerp(g.bx, drib_x, clamp(d * 18.0, 0.0, 1.0))
        g.bz = lerp(g.bz, drib_z, clamp(d * 18.0, 0.0, 1.0))
        g.by = BALL_R
        g.bvx = op.vx
        g.bvz = op.vz
        g.bvy = 0.0
    else:
        g.bvy -= 22.0 * d
        g.bx += g.bvx * d
        g.by += g.bvy * d
        g.bz += g.bvz * d
        if g.by < BALL_R:
            g.by = BALL_R
            if abs(g.bvy) > 1.4:
                g.bvy = -g.bvy * 0.56
            else:
                g.bvy = 0.0
        drag = 0.985 if g.by <= BALL_R + 0.02 else 0.996
        step_drag = drag ** (d * 60.0)
        g.bvx *= step_drag
        g.bvz *= step_drag

    # Goalposts collision
    for sx in (-PITCH_X, PITCH_X):
        for sz in (-GOAL_Z, GOAL_Z):
            dx = g.bx - sx
            dz = g.bz - sz
            dist = hypot(dx, dz)
            if dist < BALL_R + 0.14 and g.by < GOAL_H + BALL_R:
                if dist > 1e-4:
                    nx = dx / dist
                    nz = dz / dist
                    g.bx = sx + nx * (BALL_R + 0.14)
                    g.bz = sz + nz * (BALL_R + 0.14)
                    dot = g.bvx * nx + g.bvz * nz
                    if dot < 0.0:
                        g.bvx -= 1.75 * dot * nx
                        g.bvz -= 1.75 * dot * nz
                        g.owner = -1
                        sfx("pass", 0.7)

    # Check Goal Scored
    if abs(g.bz) < GOAL_Z - 0.12 and g.by < GOAL_H:
        if g.bx > PITCH_X + BALL_R * 0.6:
            trigger_goal(0)
            return
        if g.bx < -PITCH_X - BALL_R * 0.6:
            trigger_goal(1)
            return

    # Bounce off ad-boards & endlines outside goals
    if g.bz > PITCH_Z - BALL_R:
        g.bz = PITCH_Z - BALL_R
        g.bvz = -abs(g.bvz) * 0.78
    elif g.bz < -PITCH_Z + BALL_R:
        g.bz = -PITCH_Z + BALL_R
        g.bvz = abs(g.bvz) * 0.78

    if abs(g.bz) >= GOAL_Z - 0.12 or g.by >= GOAL_H:
        if g.bx > PITCH_X - BALL_R:
            g.bx = PITCH_X - BALL_R
            g.bvx = -abs(g.bvx) * 0.78
        elif g.bx < -PITCH_X + BALL_R:
            g.bx = -PITCH_X + BALL_R
            g.bvx = abs(g.bvx) * 0.78

def trigger_goal(team):
    g.state = "goal"
    g.goal_t = 0.0
    g.winner = team
    g.charging = False
    g.owner = -1
    if team == 0:
        g.blue_goals = 1
        sfx("goal", 0.9)
        spawn_burst(g.bx, 1.0, g.bz, 0x33aaff, 24)
        spawn_burst(g.bx, 1.2, g.bz, 0xffdd33, 20)
    else:
        g.red_goals = 1
        sfx("lose", 0.85)
        spawn_burst(g.bx, 1.0, g.bz, 0xff4455, 22)

def update_camera(d):
    fx = clamp(g.bx * 0.72, -10.0, 10.0)
    fz = clamp(g.bz * 0.55, -5.0, 5.0)
    goal_cx = fx * 0.85
    goal_cy = 11.4
    goal_cz = fz + 14.2
    g.cam_x = lerp(g.cam_x, goal_cx, clamp(d * 5.0, 0.0, 1.0))
    g.cam_y = lerp(g.cam_y, goal_cy, clamp(d * 5.0, 0.0, 1.0))
    g.cam_z = lerp(g.cam_z, goal_cz, clamp(d * 5.0, 0.0, 1.0))
    g.tx = lerp(g.tx, fx, clamp(d * 6.5, 0.0, 1.0))
    g.ty = lerp(g.ty, 0.5, clamp(d * 6.5, 0.0, 1.0))
    g.tz = lerp(g.tz, fz * 0.75, clamp(d * 6.5, 0.0, 1.0))

def _update():
    d = min(dt(), 0.05)
    update_particles(d)

    if g.state == "title":
        ang = t() * 0.25
        g.cam_x = math.cos(ang) * 14.5
        g.cam_y = 8.5 + math.sin(t() * 0.6) * 0.8
        g.cam_z = math.sin(ang) * 14.5
        g.tx = 0.0
        g.ty = 0.6
        g.tz = 0.0
        for p in g.players:
            p.phase += d * 5.2
            p.ang = atan2_approx(-p.z, -p.x)
        for gk in g.goalies:
            gk.phase += d * 5.0
            gk.z = math.sin(t() * 1.6 + gk.team * 2.5) * 1.4
        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            start_cutscene()
        return

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "play"
            sfx("whistle", 0.5)
        return

    if g.state == "cutscene":
        g.cut_t += d
        f = clamp(g.cut_t / 1.25, 0.0, 1.0)
        for p in g.players:
            p.x = lerp(p.x, p.home_x, clamp(d * 5.5, 0.0, 1.0))
            p.z = lerp(p.z, p.home_z, clamp(d * 5.5, 0.0, 1.0))
            p.phase += d * 6.0
            p.ang = 0.0 if p.team == 0 else PI
        update_camera(d)
        if f >= 1.0 or btnp(4) or mouse_btnp(0) or keyp("space"):
            for p in g.players:
                p.x = p.home_x
                p.z = p.home_z
                p.vx = 0.0
                p.vz = 0.0
                p.ang = 0.0 if p.team == 0 else PI
            g.state = "play"
            sfx("whistle", 0.5)
        return

    if g.state == "over":
        g.cam_x = lerp(g.cam_x, g.bx * 0.6 + math.cos(t() * 0.5) * 6.0, clamp(d * 3.0, 0.0, 1.0))
        g.cam_z = lerp(g.cam_z, g.bz * 0.5 + 11.0, clamp(d * 3.0, 0.0, 1.0))
        if not challenge_mode() and (t() - g.over_t > 0.55):
            if btnp(4) or keyp("r") or keyp("space") or keyp("enter") or mouse_btnp(0):
                start_cutscene()
        return

    if g.state == "goal":
        g.goal_t += d
        # Slow ball settle in net
        g.bx = clamp(g.bx + g.bvx * d * 0.25, -PITCH_X - 1.3, PITCH_X + 1.3)
        g.bz = clamp(g.bz + g.bvz * d * 0.25, -GOAL_Z + 0.3, GOAL_Z - 0.3)
        g.by = max(BALL_R, g.by - 2.0 * d)
        for p in g.players:
            if p.team == g.winner:
                p.phase += d * 10.0
        g.cam_x = lerp(g.cam_x, g.bx * 0.78, clamp(d * 4.5, 0.0, 1.0))
        g.cam_y = lerp(g.cam_y, 7.2, clamp(d * 4.5, 0.0, 1.0))
        g.cam_z = lerp(g.cam_z, g.bz + 9.2, clamp(d * 4.5, 0.0, 1.0))
        g.tx = lerp(g.tx, g.bx, clamp(d * 6.0, 0.0, 1.0))
        g.tz = lerp(g.tz, g.bz, clamp(d * 6.0, 0.0, 1.0))
        if g.goal_t >= 1.65:
            t_tenths = int(g.timer * 10.0 + 0.5)
            t_str = f"{t_tenths // 10}.{t_tenths % 10}S"
            if g.winner == 0:
                score = quick_score(0.58 + 0.42 * clamp((60.0 - g.timer) / 55.0, 0.0, 1.0))
                end_run(score, f"WON {t_str}")
            else:
                end_run(quick_score(0.0), f"LOST {t_str}")
        return

    # Play state
    if not challenge_mode() and keyp("r"):
        start_cutscene()
        return

    g.timer += d
    if g.save_msg_t > 0.0:
        g.save_msg_t = max(0.0, g.save_msg_t - d)
    update_controlled_player(d)

    presser_blue = closest_to_ball(0, exclude=g.ctrl_idx)
    presser_red = closest_to_ball(1)
    for i in range(6):
        if i != g.ctrl_idx:
            update_ai_player(g.players[i], presser_blue, presser_red, d)

    for gk in g.goalies:
        update_goalie(gk, d)

    resolve_player_collisions()
    update_ball_and_possession(d)
    update_camera(d)

def draw_pitch():
    # Outer stadium turf apron
    plane(0.0, -0.14, 0.0, 56.0, 40.0, 0x184d22, tex=False)
    # Mowed alternating grass stripes along X
    n_stripes = 10
    sw = (PITCH_X * 2.0) / n_stripes
    for i in range(n_stripes):
        sx = -PITCH_X + sw * (i + 0.5)
        col = 0x2c943c if (i % 2 == 0) else 0x34a644
        cube(sx, -0.05, 0.0, sw, 0.10, PITCH_Z * 2.0, col)

    # Crisp white pitch markings
    line_y = 0.035
    lw = 0.15
    wcol = 0xeff5f8
    # Touchlines & endlines
    cube(0.0, line_y, -PITCH_Z, PITCH_X * 2.0 + lw, 0.03, lw, wcol)
    cube(0.0, line_y, PITCH_Z, PITCH_X * 2.0 + lw, 0.03, lw, wcol)
    cube(-PITCH_X, line_y, 0.0, lw, 0.03, PITCH_Z * 2.0, wcol)
    cube(PITCH_X, line_y, 0.0, lw, 0.03, PITCH_Z * 2.0, wcol)
    # Halfway line + center spot
    cube(0.0, line_y, 0.0, lw, 0.03, PITCH_Z * 2.0, wcol)
    cyl(0.0, 0.015, 0.0, 0.25, 0.04, wcol)

    # Center circle (16 tube segments)
    cr = 3.2
    segs = 16
    for i in range(segs):
        a0 = (i / segs) * PI * 2.0
        a1 = ((i + 1) / segs) * PI * 2.0
        tube(math.cos(a0) * cr, line_y, math.sin(a0) * cr,
             math.cos(a1) * cr, line_y, math.sin(a1) * cr, 0.06, wcol)

    # Penalty boxes
    for sgn in (-1.0, 1.0):
        bx_edge = sgn * (PITCH_X - 4.6)
        bx_mid = sgn * (PITCH_X - 2.3)
        cube(bx_edge, line_y, 0.0, lw, 0.02, 10.4, wcol)
        cube(bx_mid, line_y, -5.2, 4.6, 0.02, lw, wcol)
        cube(bx_mid, line_y, 5.2, 4.6, 0.02, lw, wcol)

    # Ad boards around touchlines & endlines (outside goals)
    board_cols = [0x1c283c, 0x2b7fff, 0xffaa22, 0xee3344]
    for i in range(8):
        bx = -14.0 + i * 4.0
        cube(bx, 0.35, -PITCH_Z - 1.1, 3.7, 0.7, 0.22, board_cols[i % 4])
        cube(bx, 0.35, PITCH_Z + 1.4, 3.7, 0.55, 0.22, board_cols[(i + 2) % 4])

    # Goals at -PITCH_X (Blue defends) and +PITCH_X (Red defends)
    draw_goal(-PITCH_X, -1.0, 0x2b7fff)
    draw_goal(PITCH_X, 1.0, 0xee3344)

def draw_goal(gx, out_dir, team_col):
    post_r = 0.11
    net_d = 1.65 * out_dir
    wcol = 0xf4f7fa
    ncol = 0xbfd0dc
    # Front posts & crossbar
    cyl(gx, 0.0, -GOAL_Z, post_r, GOAL_H, wcol)
    cyl(gx, 0.0, GOAL_Z, post_r, GOAL_H, wcol)
    tube(gx, GOAL_H, -GOAL_Z, gx, GOAL_H, GOAL_Z, post_r, wcol)
    # Net frame
    tube(gx, GOAL_H, -GOAL_Z, gx + net_d, GOAL_H - 0.15, -GOAL_Z, 0.05, ncol)
    tube(gx, GOAL_H, GOAL_Z, gx + net_d, GOAL_H - 0.15, GOAL_Z, 0.05, ncol)
    tube(gx + net_d, GOAL_H - 0.15, -GOAL_Z, gx + net_d, GOAL_H - 0.15, GOAL_Z, 0.05, ncol)
    tube(gx + net_d, 0.04, -GOAL_Z, gx + net_d, 0.04, GOAL_Z, 0.05, team_col)
    tube(gx, 0.04, -GOAL_Z, gx + net_d, 0.04, -GOAL_Z, 0.05, team_col)
    tube(gx, 0.04, GOAL_Z, gx + net_d, 0.04, GOAL_Z, 0.05, team_col)
    # Back vertical net bars
    for i in range(5):
        nz = -GOAL_Z + (i / 4.0) * (GOAL_Z * 2.0)
        cyl(gx + net_d, 0.0, nz, 0.035, GOAL_H - 0.15, ncol)

def draw_legs(p, is_ctrl):
    shorts_col = 0x2475ff if p.team == 0 else 0xea3346
    trim_col = 0xe8f2ff if p.team == 0 else 0xffe4e4
    sock_col = 0x1b59cc if p.team == 0 else 0xb82232

    spd = hypot(p.vx, p.vz)
    stride = clamp(spd / 6.5, 0.0, 1.0)
    if g.state == "title":
        stride = 0.55

    bob = abs(math.cos(p.phase)) * 0.07 * stride
    if g.state == "goal" and p.team == g.winner:
        bob += abs(math.sin(g.goal_t * 10.0 + p.idx)) * 0.25

    hip_y = 0.80 + bob
    fx = math.cos(p.ang)
    fz = math.sin(p.ang)
    rx = -fz
    rz = fx

    # Ground shadow
    cyl(p.x, 0.015, p.z, 0.34, 0.02, 0x14441c)

    # Controlled player ground ring + floating chevron
    if is_ctrl and g.state in ("play", "cutscene"):
        ring_col = 0xffe135 if g.owner == p.idx else 0x44eeff
        r_ring = 0.56 + math.sin(t() * 7.0) * 0.03
        for k in range(8):
            a0 = (k / 8.0) * PI * 2.0
            a1 = ((k + 1) / 8.0) * PI * 2.0
            tube(p.x + math.cos(a0) * r_ring, 0.035, p.z + math.sin(a0) * r_ring,
                 p.x + math.cos(a1) * r_ring, 0.035, p.z + math.sin(a1) * r_ring,
                 0.04, ring_col)
        # Floating diamond indicator right above the waistband
        my = hip_y + 0.62 + math.sin(t() * 6.0) * 0.06
        cube(p.x, my, p.z, 0.18, 0.18, 0.18, ring_col, rx=0.785, ry=t() * 2.5, rz=0.785)

    # Enemy kick telegraph indicator
    if p.ai_windup > 0.0:
        cyl(p.x, 0.04, p.z, 0.62, 0.02, 0xff3333)

    # Hips-down pelvis / waistband / shorts (NO upper body!)
    cyl(p.x, hip_y - 0.06, p.z, 0.24, 0.22, shorts_col)
    cyl(p.x, hip_y + 0.14, p.z, 0.25, 0.07, trim_col)

    # Animate Left (-1) and Right (+1) legs
    for side in (-1.0, 1.0):
        leg_ang = math.sin(p.phase) * 0.72 * stride * side
        if side > 0.0 and p.kick_t > 0.0:
            if p.kick_t > 0.20:
                leg_ang = -0.85
            else:
                leg_ang = 1.05 * (p.kick_t / 0.20)

        hx = p.x + rx * (0.125 * side)
        hz = p.z + rz * (0.125 * side)

        f_off = math.sin(leg_ang) * 0.40
        f_lift = max(0.0, abs(math.sin(leg_ang)) * 0.14)
        ankle_y = 0.09 + f_lift + (bob * 0.5 if side * math.sin(p.phase) > 0 else 0.0)
        ax = hx + fx * f_off
        az = hz + fz * f_off

        kx = hx + fx * (f_off * 0.52 + 0.06)
        kz = hz + fz * (f_off * 0.52 + 0.06)
        knee_y = (hip_y + ankle_y) * 0.5 + 0.03

        # Shorts cuff / thigh
        tube(hx, hip_y - 0.02, hz, kx, knee_y + 0.04, kz, 0.115, shorts_col, ux=fx, uy=0.0, uz=fz)
        # Bare knee / upper calf
        mid_x = lerp(kx, ax, 0.35)
        mid_y = lerp(knee_y, ankle_y, 0.35)
        mid_z = lerp(kz, az, 0.35)
        tube(kx, knee_y + 0.04, kz, mid_x, mid_y, mid_z, 0.075, p.skin, ux=fx, uy=0.0, uz=fz)
        # Tall soccer sock + white cuff stripe
        tube(mid_x, mid_y, mid_z, ax, ankle_y, az, 0.085, sock_col, ux=fx, uy=0.0, uz=fz)
        sphere(mid_x, mid_y, mid_z, 0.088, trim_col)
        # Cleat
        heel_x = ax - fx * 0.07
        heel_z = az - fz * 0.07
        toe_x = ax + fx * 0.22
        toe_z = az + fz * 0.22
        tube(heel_x, ankle_y - 0.03, heel_z, toe_x, ankle_y - 0.04, toe_z, 0.078, 0x161922)
        sphere(toe_x, ankle_y - 0.035, toe_z, 0.072, trim_col)

def draw_goalie(gk):
    # Goalie is JUST ARMS AND A TORSO (floating above the grass, no legs, no head!)
    jersey_col = 0x18d6b4 if gk.team == 0 else 0xffb020
    stripe_col = 0x1b59cc if gk.team == 0 else 0xc82234
    sleeve_col = 0x13b498 if gk.team == 0 else 0xe69516
    glove_col = 0xf4f8ff
    glove_trim = 0x2475ff if gk.team == 0 else 0xea3346

    fx = math.cos(gk.ang)
    fz = math.sin(gk.ang)
    rx = -fz
    rz = fx

    hover = math.sin(gk.phase) * 0.08
    if gk.block_t > 0.0:
        hover += 0.14 * (gk.block_t / 0.45)
    torso_y = 1.06 + hover

    # Ground shadow directly beneath floating torso (emphasizes zero legs!)
    cyl(gk.x, 0.015, gk.z, 0.42, 0.02, 0x14441c)

    # Dive lean angle around forward axis (X)
    lean = 0.0
    if gk.dive_t > 0.0:
        lean = gk.dive_dir * 0.35 * (gk.dive_t / 0.42)

    # Torso: broad upper chest + tapered lower waist + jersey stripes + dark waist hem & neck opening
    cube(gk.x, torso_y + 0.14, gk.z, 0.34, 0.44, 0.56, jersey_col, rx=lean)
    cube(gk.x, torso_y - 0.16, gk.z, 0.28, 0.24, 0.44, jersey_col, rx=lean)
    # Chest stripe & waist hem trim (clean cut at waist, empty air underneath)
    cube(gk.x, torso_y + 0.12, gk.z, 0.36, 0.11, 0.58, stripe_col, rx=lean)
    cube(gk.x, torso_y - 0.27, gk.z, 0.30, 0.06, 0.46, 0x141a24, rx=lean)
    # Open collar ring at top (no head!)
    cyl(gk.x, torso_y + 0.35, gk.z, 0.14, 0.06, 0xf2f6fa)
    cyl(gk.x, torso_y + 0.37, gk.z, 0.10, 0.05, 0x10141c)

    # Two animated blocking/waving arms with big goalkeeper gloves
    for side in (-1.0, 1.0):
        sh_x = gk.x + rx * (0.32 * side)
        sh_z = gk.z + rz * (0.32 * side)
        sh_y = torso_y + 0.28 + lean * side * 0.25

        # Shoulder pad
        sphere(sh_x, sh_y, sh_z, 0.12, sleeve_col)

        # Waving & shot-blocking arm pose
        wave = math.sin(gk.phase * 1.45 + side * 1.3) * 0.22
        if gk.block_t > 0.0:
            reach_out = 0.72
            reach_up = 0.28 + wave * 0.4
            reach_fwd = 0.36
        elif gk.dive_t > 0.0:
            reach_out = 0.78
            reach_up = 0.18 + (0.22 if side * gk.dive_dir > 0 else -0.05)
            reach_fwd = 0.24
        else:
            reach_out = 0.56
            reach_up = 0.12 + wave
            reach_fwd = 0.18 + math.cos(gk.phase * 1.45 + side) * 0.08

        el_x = sh_x + rx * (reach_out * 0.52 * side) + fx * (reach_fwd * 0.45)
        el_z = sh_z + rz * (reach_out * 0.52 * side) + fz * (reach_fwd * 0.45)
        el_y = sh_y + reach_up * 0.40 - 0.06

        hd_x = sh_x + rx * (reach_out * side) + fx * reach_fwd
        hd_z = sh_z + rz * (reach_out * side) + fz * reach_fwd
        hd_y = sh_y + reach_up + 0.08

        # Upper arm sleeve
        tube(sh_x, sh_y, sh_z, el_x, el_y, el_z, 0.085, sleeve_col)
        sphere(el_x, el_y, el_z, 0.082, sleeve_col)
        # Forearm
        tube(el_x, el_y, el_z, hd_x, hd_y, hd_z, 0.072, gk.skin)
        # Goalkeeper glove wrist cuff & big palm
        sphere(hd_x, hd_y, hd_z, 0.135, glove_col)
        cube(hd_x + fx * 0.05, hd_y, hd_z + fz * 0.05, 0.12, 0.18, 0.18, glove_trim)

def draw_kick_meter_on_grass(p):
    ax = math.cos(g.aim_ang)
    az = math.sin(g.aim_ang)
    px = -az
    pz = ax

    # Color ramp green -> yellow -> red
    if g.charge < 0.45:
        mcol = 0x33ee66
    elif g.charge < 0.78:
        mcol = 0xffee33
    else:
        mcol = 0xff4422

    # Aiming arrow directly on grass in front of feet
    s_dist = 0.65
    e_dist = 1.65 + g.charge * 2.6
    sx = p.x + ax * s_dist
    sz = p.z + az * s_dist
    ex = p.x + ax * e_dist
    ez = p.z + az * e_dist
    y0 = 0.055
    tube(sx, y0, sz, ex, y0, ez, 0.065, mcol)
    # Arrowhead wings
    hx1 = ex - ax * 0.45 + px * 0.34
    hz1 = ez - az * 0.45 + pz * 0.34
    hx2 = ex - ax * 0.45 - px * 0.34
    hz2 = ez - az * 0.45 - pz * 0.34
    tube(ex, y0, ez, hx1, y0, hz1, 0.06, mcol)
    tube(ex, y0, ez, hx2, y0, hz2, 0.06, mcol)

    # Golf-putt power bar directly on grass beside/behind player
    bar_x = p.x
    bar_z = p.z + 1.05
    bar_w = 2.3
    cube(bar_x, 0.045, bar_z, bar_w + 0.14, 0.03, 0.34, 0x10141e)
    fill_w = max(0.08, bar_w * g.charge)
    fill_cx = (bar_x - bar_w * 0.5) + fill_w * 0.5
    cube(fill_cx, 0.062, bar_z, fill_w, 0.03, 0.22, mcol)
    # Sweet-spot notch at 80%
    cube(bar_x - bar_w * 0.5 + bar_w * 0.8, 0.072, bar_z, 0.05, 0.03, 0.28, 0xffffff)

def draw_ball():
    # Ground shadow shrinks with height
    sh_r = clamp(BALL_R * (1.0 - (g.by - BALL_R) * 0.14), 0.16, BALL_R)
    cyl(g.bx, 0.015, g.bz, sh_r, 0.02, 0x123e18)
    sphere(g.bx, g.by, g.bz, BALL_R, 0xf8fafc)
    # Classic dark soccer patch dots
    spin = g.bx * 1.4 + g.bz * 1.1
    px = math.cos(spin) * (BALL_R * 0.72)
    pz = math.sin(spin) * (BALL_R * 0.72)
    sphere(g.bx + px, g.by + 0.1, g.bz + pz, 0.11, 0x1e2430)
    sphere(g.bx - px, g.by - 0.06, g.bz - pz, 0.10, 0x1e2430)

def draw_hud():
    if g.state == "title":
        rect(28, 16, 264, 52, 0xb80b1220)
        rect(28, 16, 264, 2, 0x33ccff)
        rect(28, 66, 264, 2, 0x33ccff)
        ctext("KICKING THE BALL", 25, 0xffe44d, small=False)
        ctext("3V3 HIPS-DOWN SOCCER - FIRST GOAL WINS", 46, 0xdceeff, small=True)

        rect(24, 174, 272, 48, 0xc00b1220)
        ctext("MOVE: WASD/ARROWS   HOLD SPACE/LMB: AIM+KICK", 181, 0x99d6ff, small=True)
        ctext("SWITCH LEGS: X / Q / TAB / RIGHT CLICK", 193, 0x99d6ff, small=True)
        if int(t() * 2.4) % 2 == 0:
            ctext("PRESS SPACE OR CLICK TO KICK OFF", 207, 0xffffff, small=True)
        return

    if g.state == "verb":
        ui_verb_flash("KICK IT!", "3V3 SOCCER - FIRST GOAL WINS!", g.verb_t / 0.9)
        return

    if g.state == "cutscene":
        rect(70, 96, 180, 34, 0xc40b1220)
        ctext("KICK OFF!", 106, 0xffe44d, small=False)
        return

    # Top scoreboard pill
    rect(68, 5, 184, 19, 0xcc0a101c)
    rect(68, 5, 48, 19, 0xcc1d55b8)
    rect(204, 5, 48, 19, 0xccb82234)
    text(f"BLU {g.blue_goals}", 74, 9, 0xffffff, small=True)
    text(f"RED {g.red_goals}", 212, 9, 0xffffff, small=True)
    secs = int(g.timer)
    mm = secs // 60
    ss = secs % 60
    mm_s = ("0" if mm < 10 else "") + str(mm)
    ss_s = ("0" if ss < 10 else "") + str(ss)
    clock_s = f"{mm_s}:{ss_s}"
    ctext(clock_s, 9, 0xffe44d, small=True)

    # Active leg-pair / possession badge
    ctrl_lbl = f"LEGS #{g.ctrl_idx + 1}"
    rect(6, 5, 56, 15, 0xbb0a101c)
    text(ctrl_lbl, 11, 9, 0x55eeff, small=True)

    if g.owner >= 0 and g.players[g.owner].team == 0:
        poss_s = "OUR BALL"
        pcol = 0x55ff88
    elif g.owner >= 0:
        poss_s = "RED BALL"
        pcol = 0xff6677
    else:
        poss_s = "LOOSE"
        pcol = 0xdddddd
    rect(258, 5, 56, 15, 0xbb0a101c)
    text(poss_s, 263, 9, pcol, small=True)

    if g.charging:
        pct = int(g.charge * 100)
        rect(116, 28, 88, 13, 0xcc0a101c)
        ctext(f"KICK POWER {pct}%", 31, 0xffe44d, small=True)
    elif g.save_msg_t > 0.0 and g.state == "play":
        rect(108, 28, 104, 14, 0xcc0a101c)
        scol = 0x33ffdd if g.save_msg_team == 0 else 0xffbb33
        ctext("GOALIE SAVE!", 31, scol, small=True)

    if g.state == "goal":
        rect(64, 88, 192, 42, 0xd00a101c)
        gcol = 0x44bbff if g.winner == 0 else 0xff5566
        ctext("GOAL!!", 95, gcol, small=False)
        sub = "BLUE SCORES!" if g.winner == 0 else "RED SCORES!"
        ctext(sub, 114, 0xffffff, small=True)
        return

    if g.state == "over":
        rect(48, 58, 224, 114, 0xdc0a101c)
        bcol = 0x44dd88 if g.winner == 0 else 0xff5566
        rect(48, 58, 224, 2, bcol)
        rect(48, 170, 224, 2, bcol)
        title_s = "BLUE WINS!" if g.winner == 0 else "RED WINS!"
        ctext(title_s, 72, bcol, small=False)
        if not challenge_mode():
            ctext(f"SCORE: {g.score}   BEST: {g.best}", 98, 0xffe44d, small=True)
        else:
            ctext(f"SCORE: {g.score}", 98, 0xffe44d, small=True)
        t_tenths = int(g.timer * 10.0 + 0.5)
        ctext(f"MATCH TIME: {t_tenths // 10}.{t_tenths % 10}S", 114, 0xdceeff, small=True)
        if not challenge_mode():
            ctext("PRESS SPACE, CLICK OR R TO PLAY AGAIN", 142, 0xffffff, small=True)
        return

    # Bottom control hint strip
    rect(0, 226, 320, 14, 0xb8080c14)
    ctext("WASD:RUN  HOLD SPACE/LMB:AIM+KICK  X/Q/RMB:SWITCH  R:RESTART", 229, 0xb8cce0, small=True)

def _draw():
    cls(0x162238)
    fog(0x162238, near=26, far=58)
    light(0.45, 0.85, 0.35, ambient=0.42)
    cam(g.cam_x, g.cam_y, g.cam_z, g.tx, g.ty, g.tz, fov=45)

    draw_pitch()
    if g.charging and g.state == "play":
        draw_kick_meter_on_grass(g.players[g.ctrl_idx])

    for i in range(6):
        draw_legs(g.players[i], i == g.ctrl_idx)

    for gk in g.goalies:
        draw_goalie(gk)

    draw_ball()

    for pt in g.particles:
        cube(pt.x, pt.y, pt.z, 0.09, 0.09, 0.09, pt.col)

    draw_hud()
