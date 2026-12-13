# KITE
import math
from pyx_ui import ui_verb_flash
from pyx_score import endurance_score, fmt_detail

class Obj:
    pass

g = Obj()
g.best = 0
g.state = "title"
g.submitted = False
g.score = 0
g.timer = 0.0
g.prev_mx = 160.0
g.prev_my = 120.0

TAU = math.pi * 2.0
PI = math.pi
DEG = 180.0 / math.pi

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)

def lerp(a, b, f):
    return a + (b - a) * f

def hypot(a, b):
    return math.sqrt(a * a + b * b)

def wrap_angle(a):
    while a > PI:
        a -= TAU
    while a < -PI:
        a += TAU
    return a

def angle_diff(a, b):
    return wrap_angle(a - b)

def ctext(s, y, col, small=False):
    cw = 4 if small else 7
    x = int(160 - len(s) * cw * 0.5)
    text(s, x + 1, y + 1, 0x0a0d14, small=small)
    text(s, x, y, col, small=small)

def rtext(s, x, y, col, small=False):
    text(s, x + 1, y + 1, 0x0a0d14, small=small)
    text(s, x, y, col, small=small)

def make_worker(idx, bx):
    w = Obj()
    w.idx = idx
    w.bx = bx
    w.bz = 7.6
    w.x = bx
    w.z = 7.6
    w.y = 0.0
    w.vx = 0.0
    w.vz = 0.0
    w.state = "pedal"  # pedal, flee, return, escaped
    w.energy = (0.78, 0.62, 0.48)[idx]
    w.boost = 0.0
    w.pedal_phase = idx * 2.1
    w.run_dir = -1.0 if idx == 0 else (1.0 if idx == 2 else (-1.0 if rnd(2) < 1 else 1.0))
    w.alert_t = 0.0
    w.shirt = (0xe65c3e, 0x3b8eea, 0xf2b729)[idx]
    return w

def norm3(x, y, z):
    m = math.sqrt(x * x + y * y + z * z)
    if m < 1e-6:
        return 0.0, 0.0, 1.0
    return x / m, y / m, z / m

def cross3(ax, ay, az, bx, by, bz):
    return ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx

def project_pt(wx, wy, wz, cx, cy, cz, tx, ty, tz, fov):
    fx, fy, fz = norm3(tx - cx, ty - cy, tz - cz)
    rx, ry, rz = norm3(*cross3(fx, fy, fz, 0.0, 1.0, 0.0))
    ux, uy, uz = cross3(rx, ry, rz, fx, fy, fz)
    dx, dy, dz = wx - cx, wy - cy, wz - cz
    vx = dx * rx + dy * ry + dz * rz
    vy = dx * ux + dy * uy + dz * uz
    vz = dx * fx + dy * fy + dz * fz
    if vz <= 0.1:
        return -999.0, -999.0
    f = 1.0 / math.tan(fov * PI / 360.0)
    ndc_x = (vx / vz) * (f / (320.0 / 240.0))
    ndc_y = (vy / vz) * f
    return (ndc_x + 1.0) * 160.0, (1.0 - ndc_y) * 120.0

WHIP_STAND_X = 1.45
WHIP_STAND_Y = 0.84
WHIP_STAND_Z = 2.45

def reset_world():
    g.timer = 0.0
    g.score = 0
    g.alt_bonus = 0.0
    g.fail_reason = ""
    g.yaw = 0.0
    g.turn_target = None
    g.kx = 0.0
    g.ky = 8.4
    g.kz = -16.5
    g.kvx = 0.0
    g.kvy = 0.0
    g.k_roll = 0.0
    g.k_pitch = 0.0
    g.gust_t = 0.0
    g.gust_y = 0.0
    g.gust_x = 0.0
    g.fan_rpm = 0.68
    g.fan_angle = 0.0
    g.has_whip = False
    g.whip_pickup_t = 0.0
    g.whip_cd = 0.0
    g.whip_t = 0.0
    g.whip_ax = 0.0
    g.whip_hit_x = 0.0
    g.whip_hit_z = 7.0
    g.whip_flash = 0.0
    g.whip_sx = -999.0
    g.whip_sy = -999.0
    g.shake = 0.0
    g.alert_msg = ""
    g.alert_timer = 0.0
    g.workers = [make_worker(0, -3.2), make_worker(1, 0.0), make_worker(2, 3.2)]
    g.streaks = []
    for i in range(14):
        st = Obj()
        st.x = (rnd(16.0) - 8.0)
        st.y = 1.5 + rnd(9.5)
        st.z = 11.0 - rnd(28.0)
        st.len = 0.9 + rnd(1.4)
        st.spd = 1.0 + rnd(0.5)
        g.streaks.append(st)
    g.trees = []
    for i in range(16):
        tr = Obj()
        ang = -PI * 0.48 + (i / 15.0) * PI * 0.96
        dist = 24.0 + rnd(10.0)
        tr.x = math.sin(ang) * dist * 1.15
        tr.z = -math.cos(ang) * dist
        tr.h = 2.4 + rnd(2.2)
        tr.r = 1.2 + rnd(0.8)
        tr.col = 0x266b38 if (i % 2 == 0) else 0x317d42
        g.trees.append(tr)
    g.clouds = []
    for i in range(9):
        cl = Obj()
        cl.x = -26.0 + i * 6.5 + rnd(3.0)
        cl.y = 15.5 + rnd(4.5)
        cl.z = -26.0 + rnd(10.0)
        cl.s = 2.2 + rnd(2.2)
        g.clouds.append(cl)

def start_run(skip_cutscene=False):
    if challenge_mode():
        seed_rnd(challenge_seed())
    reset_world()
    g.submitted = False
    g.raw_score = 0.0
    g.score = 0
    g.over_t = 0.0
    g.cut_t = 0.0
    g.state = "play" if skip_cutscene else "cutscene"
    sfx("start", 0.7)

def end_run(raw_score, detail, reason):
    g.state = "over"
    g.over_t = t()
    g.score = endurance_score(raw_score, 900.0)
    g.fail_reason = reason
    if g.score > g.best:
        g.best = g.score
    if not g.submitted:
        g.submitted = True
        challenge_submit(g.score, fmt_detail(detail))

def _init():
    psx(1, 1)
    reset_world()
    g.state = "title"
    g.submitted = False
    g.raw_score = 0.0
    g.verb_t = 0.0
    g.over_t = 0.0
    g.cut_t = 0.0
    g.prev_mx = mouse_x()
    g.prev_my = mouse_y()
    if challenge_mode():
        start_run(True)
        g.state = "verb"
        g.verb_t = 0.0

def update_streaks(d, wind):
    spd = 5.0 + wind * 18.0
    for st in g.streaks:
        st.z -= spd * st.spd * d
        if st.z < -21.0:
            st.z = 12.0 + rnd(2.0)
            st.x = rnd(16.0) - 8.0
            st.y = 1.4 + rnd(9.5)

def update_clouds(d):
    for cl in g.clouds:
        cl.x += (0.5 + g.fan_rpm * 0.4) * d
        if cl.x > 30.0:
            cl.x = -30.0

def grab_whip():
    if g.has_whip:
        return
    g.has_whip = True
    g.whip_pickup_t = 0.22
    g.alert_msg = "WHIP EQUIPPED! CRACK 'EM!"
    g.alert_timer = 0.9
    sfx("start", 0.55)

def crack_whip(aim_offset):
    if g.whip_cd > 0.0:
        return
    g.whip_t = 0.24
    g.whip_cd = 0.30
    g.whip_flash = 0.18
    g.shake = 0.14
    whip_yaw = wrap_angle(g.yaw + aim_offset * 0.48)
    g.whip_ax = whip_yaw
    g.whip_hit_x = math.sin(whip_yaw) * 7.8
    g.whip_hit_z = -math.cos(whip_yaw) * 7.8
    sfx("whip", 0.9)

    herded_any = False
    boosted_any = False
    for w in g.workers:
        if w.state == "escaped":
            continue
        ang_to_w = math.atan2(w.x, -w.z)
        ang_err = abs(angle_diff(ang_to_w, whip_yaw))
        dist_tip = hypot(w.x - g.whip_hit_x, w.z - g.whip_hit_z)
        if w.state == "flee":
            if ang_err < 0.46 or dist_tip < 3.6:
                w.state = "return"
                w.energy = max(w.energy, 0.48)
                w.boost = 1.0
                herded_any = True
        elif w.state == "pedal":
            if ang_err < 0.44 or dist_tip < 3.3:
                w.energy = clamp(w.energy + 0.34, 0.0, 1.0)
                w.boost = 1.0
                boosted_any = True
    if herded_any:
        sfx("herd", 0.85)
        g.alert_msg = "WORKER HERDED BACK!"
        g.alert_timer = 1.2
    elif boosted_any:
        g.alert_msg = "CRACK! PEDAL FASTER!"
        g.alert_timer = 0.7
    else:
        g.alert_msg = "MISSED! AIM AT A WORKER!"
        g.alert_timer = 0.7

def update_workers(d, facing_back):
    difficulty = 1.0 + min(g.timer * 0.032, 1.50)
    active_power = 0.0
    escaped_count = 0
    fleeing_count = 0

    for w in g.workers:
        if w.state == "escaped":
            escaped_count += 1
            continue

        if w.boost > 0.0:
            w.boost = max(0.0, w.boost - d * 0.95)

        if w.state == "pedal":
            drain = 0.135 * difficulty * (0.85 if facing_back else 1.18)
            w.energy = max(0.0, w.energy - drain * d)
            spd = (0.20 + w.energy * 0.85 + w.boost * 0.65)
            w.pedal_phase += spd * 12.5 * d
            # Slacking workers barely spin the fan
            eff = w.energy * 0.85 if w.energy >= 0.35 else w.energy * 0.45
            active_power += (0.12 + eff + w.boost * 0.48)

            if w.energy <= 0.02:
                w.state = "flee"
                w.alert_t = 0.0
                if w.bx == 0.0:
                    w.run_dir = -1.0 if rnd(2) < 1 else 1.0
                else:
                    w.run_dir = -1.0 if w.bx < 0 else 1.0
                sfx("alert", 0.85)
                g.alert_msg = "WORKER HOPPED OFF!"
                g.alert_timer = 1.6

        elif w.state == "flee":
            fleeing_count += 1
            w.alert_t += d
            run_spd = 2.35 + min(g.timer * 0.025, 0.95)
            w.x += w.run_dir * run_spd * d
            w.z += 0.70 * d
            w.pedal_phase += 16.0 * d
            if abs(w.x) > 10.6 or w.z > 16.5:
                w.state = "escaped"
                escaped_count += 1
                sfx("alert", 0.9)
                g.alert_msg = "WORKER ESCAPED!"
                g.alert_timer = 1.8

        elif w.state == "return":
            dx = w.bx - w.x
            dz = w.bz - w.z
            dist = hypot(dx, dz)
            w.pedal_phase += 19.0 * d
            if dist < 0.35:
                w.x = w.bx
                w.z = w.bz
                w.state = "pedal"
                w.energy = max(w.energy, 0.56)
                w.boost = 0.75
            else:
                step = min(dist, 6.4 * d)
                w.x += (dx / dist) * step
                w.z += (dz / dist) * step

    target_rpm = clamp(active_power / 3.0, 0.0, 1.35)
    g.fan_rpm = lerp(g.fan_rpm, target_rpm, clamp(d * 4.2, 0.0, 1.0))
    g.fan_angle += (1.0 + g.fan_rpm * 16.0) * d
    return escaped_count, fleeing_count

def update_kite(d, facing_front, steer_y):
    t_now = g.timer
    g.gust_t += d * (1.35 + min(t_now * 0.022, 1.1))
    gust_wave = math.sin(g.gust_t * 1.55) * 0.70 + math.sin(g.gust_t * 3.3 + 1.2) * 0.50
    g.gust_y = gust_wave * (1.55 + min(t_now * 0.038, 1.8))
    g.gust_x = math.cos(g.gust_t * 1.25) * (1.65 + min(t_now * 0.028, 1.5))

    # Lift from giant fan vs gravity
    fan_lift = g.fan_rpm * 7.45
    gravity = 5.15
    steer_force = 0.0
    if facing_front:
        steer_force = steer_y * 8.2
        # Gentle auto-centering horizontally when actively watching
        g.kvx += -g.kx * 1.1 * d
    else:
        # Unattended kite loses trim and dips faster
        steer_force = -1.75

    net_y = (fan_lift - gravity) + g.gust_y + steer_force
    g.kvy += net_y * d
    g.kvy *= math.pow(0.28, d)
    g.ky += g.kvy * d

    # Soft ceiling
    if g.ky > 15.5:
        g.ky = 15.5
        if g.kvy > 0:
            g.kvy *= 0.2

    g.kvx += (g.gust_x - g.kx * 0.45) * d
    g.kvx *= math.pow(0.32, d)
    g.kx = clamp(g.kx + g.kvx * d, -6.8, 6.8)

    g.k_roll = lerp(g.k_roll, clamp(-g.kvx * 0.16, -0.65, 0.65), clamp(d * 8.0, 0.0, 1.0))
    g.k_pitch = lerp(g.k_pitch, clamp(g.kvy * 0.12, -0.5, 0.5), clamp(d * 8.0, 0.0, 1.0))

def _update():
    d = min(dt(), 0.05)
    mx = mouse_x()
    my = mouse_y()
    mdx = mx - g.prev_mx
    mdy = my - g.prev_my
    g.prev_mx = mx
    g.prev_my = my

    if g.state == "title":
        g.fan_angle += 9.0 * d
        g.gust_t += d
        g.ky = 8.4 + math.sin(t() * 1.6) * 0.9
        g.kx = math.sin(t() * 0.9) * 1.5
        g.k_roll = math.cos(t() * 0.9) * 0.22
        for w in g.workers:
            w.pedal_phase += 8.0 * d
        update_streaks(d, 0.85)
        update_clouds(d)
        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            start_run(False)
        return

    if g.state == "verb":
        g.verb_t += d
        g.fan_angle += 10.0 * d
        for w in g.workers:
            w.pedal_phase += 9.0 * d
        update_streaks(d, 0.85)
        update_clouds(d)
        if g.verb_t >= 0.9:
            g.state = "play"
            g.yaw = 0.0
        return

    if g.state == "cutscene":
        g.cut_t += d
        g.fan_angle += 11.0 * d
        for w in g.workers:
            w.pedal_phase += 9.5 * d
        update_streaks(d, 0.9)
        update_clouds(d)
        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter") or g.cut_t >= 1.9:
            g.state = "play"
            g.yaw = 0.0
        return

    if g.state == "over":
        g.fan_angle += g.fan_rpm * 3.0 * d
        update_clouds(d)
        if g.shake > 0.0:
            g.shake = max(0.0, g.shake - d)
        if not challenge_mode() and (t() - g.over_t) > 0.55:
            if btnp(4) or keyp("r") or keyp("space") or keyp("enter") or mouse_btnp(0):
                start_run(True)
        return

    # PLAY STATE
    g.timer += d
    if g.whip_t > 0.0:
        g.whip_t = max(0.0, g.whip_t - d)
    if g.whip_cd > 0.0:
        g.whip_cd = max(0.0, g.whip_cd - d)
    if g.whip_pickup_t > 0.0:
        g.whip_pickup_t = max(0.0, g.whip_pickup_t - d)
    if g.whip_flash > 0.0:
        g.whip_flash = max(0.0, g.whip_flash - d)
    if g.shake > 0.0:
        g.shake = max(0.0, g.shake - d)
    if g.alert_timer > 0.0:
        g.alert_timer = max(0.0, g.alert_timer - d)

    # Turning camera left/right between Front (yaw=0) and Back (yaw=pi)
    turn_in = 0.0
    if btn(0) or key("left") or key("a"):
        turn_in -= 1.0
    if btn(1) or key("right") or key("d"):
        turn_in += 1.0

    # Mouse X edge steering (near screen edges)
    if abs(turn_in) < 0.01:
        if mx < 46.0:
            turn_in -= clamp((46.0 - mx) / 46.0, 0.25, 1.0)
        elif mx > 274.0:
            turn_in += clamp((mx - 274.0) / 46.0, 0.25, 1.0)

    if abs(turn_in) > 0.01:
        g.turn_target = None
        g.yaw = wrap_angle(g.yaw + turn_in * 4.8 * d)
    elif keyp("tab") or btnp(5):
        # Quick flip between front and back view
        g.turn_target = PI if math.cos(g.yaw) >= 0.0 else 0.0

    if g.turn_target is not None:
        diff = angle_diff(g.turn_target, g.yaw)
        step = clamp(diff, -6.5 * d, 6.5 * d)
        g.yaw = wrap_angle(g.yaw + step)
        if abs(diff) < 0.04:
            g.yaw = g.turn_target
            g.turn_target = None

    facing_cos = math.cos(g.yaw)
    facing_front = facing_cos > 0.35
    facing_back = facing_cos < -0.35

    # Turning back to the kite requires both hands on the spool -> drop whip back on stand
    if facing_front and g.has_whip:
        g.has_whip = False
        g.whip_pickup_t = 0.0

    # Project whip stand to screen space for direct click-to-pickup
    front_w = clamp(facing_cos, 0.0, 1.0)
    cam_tx = math.sin(g.yaw) * 12.0
    cam_tz = -math.cos(g.yaw) * 12.0
    cam_ty = lerp(1.55, clamp(g.ky * 0.48, 1.8, 6.2), front_w)
    g.whip_sx, g.whip_sy = project_pt(
        WHIP_STAND_X, WHIP_STAND_Y + 0.12, WHIP_STAND_Z,
        0.0, 1.7, 0.0, cam_tx, cam_ty, cam_tz, 62.0
    )

    # Kite vertical steering (W/S, Up/Down, or Mouse Y motion)
    steer_y = 0.0
    if btn(2) or key("up") or key("w"):
        steer_y += 1.0
    if btn(3) or key("down") or key("s"):
        steer_y -= 1.0
    if facing_front and abs(steer_y) < 0.01 and abs(mdy) > 0.4:
        steer_y = clamp(-mdy * 0.22, -1.0, 1.0)

    # Pick up whip (E / F / click on whip stand) or crack whip when holding it
    if facing_back:
        near_whip = (g.whip_sx > 0 and g.whip_sx < 320 and hypot(mx - g.whip_sx, my - g.whip_sy) < 42.0)
        if not g.has_whip:
            if keyp("e") or keyp("f") or (mouse_btnp(0) and near_whip):
                grab_whip()
            elif btnp(4) or keyp("space") or mouse_btnp(0):
                g.alert_msg = "PICK UP THE WHIP FIRST! [E / CLICK]"
                g.alert_timer = 1.0
                sfx("alert", 0.45)
        else:
            if g.whip_pickup_t <= 0.0 and (btnp(4) or keyp("space") or mouse_btnp(0)):
                aim_off = clamp((mx - 160.0) / 140.0, -1.0, 1.0) if mouse_btnp(0) else 0.0
                crack_whip(aim_off)

    escaped_count, fleeing_count = update_workers(d, facing_back)
    update_kite(d, facing_front, steer_y)
    update_streaks(d, g.fan_rpm)
    update_clouds(d)

    # Score accumulates from survival time + high altitude bonus
    if g.ky > 6.5:
        g.alt_bonus += (g.ky - 6.5) * 2.2 * d
    g.raw_score = g.timer * 10.0 + g.alt_bonus
    g.score = endurance_score(g.raw_score, 900.0)

    # Loss conditions
    if escaped_count >= 3:
        g.fan_rpm = 0.0
        g.ky = min(g.ky, 1.1)
        g.shake = 0.35
        sfx("crash", 0.9)
        end_run(g.raw_score, f"{g.timer:.1f}S ALOFT", "ALL PEDALERS ESCAPED!")
        return

    if g.ky <= 1.15:
        g.ky = 1.15
        g.shake = 0.35
        sfx("crash", 0.9)
        end_run(g.raw_score, f"{g.timer:.1f}S ALOFT", "KITE CRASHED!")
        return

def draw_scene_env():
    # Ground meadow
    plane(0, 0, 0, w=84, d=84, color=0x418f3f, tex=True, uv=14)
    # Dirt pedal pad under workers & fan
    plane(0, 0.02, 9.5, w=11.0, d=8.5, color=0x7c6548, tex=True, uv=3)

    # Distant clouds
    for cl in g.clouds:
        cube(cl.x, cl.y, cl.z, sx=cl.s * 1.9, sy=0.75, sz=1.4, color=0xf4f8ff)
        cube(cl.x + cl.s * 0.45, cl.y + 0.45, cl.z, sx=cl.s * 1.1, sy=0.65, sz=1.1, color=0xffffff)

    # Trees in front field
    for tr in g.trees:
        cyl(tr.x, 0.0, tr.z, r=0.25, h=tr.h * 0.55, color=0x5c3c24)
        cube(tr.x, tr.h * 0.72, tr.z, sx=tr.r * 1.4, sy=tr.h * 0.65, sz=tr.r * 1.4, color=tr.col, ry=23.0)
        cube(tr.x, tr.h * 1.05, tr.z, sx=tr.r * 0.95, sy=tr.h * 0.45, sz=tr.r * 0.95, color=tr.col, ry=52.0)

    # Wind streaks blowing from fan (+Z) toward kite (-Z)
    if g.fan_rpm > 0.12:
        for st in g.streaks:
            cube(st.x, st.y, st.z, sx=0.05, sy=0.04, sz=st.len, color=0xdff4ff)

def draw_kite_and_string(spool_x, spool_y, spool_z):
    kx, ky, kz = g.kx, g.ky, g.kz
    # Multi-segment sagging kite string (tube)
    segs = 6
    px, py, pz = spool_x, spool_y, spool_z
    sag_amt = clamp(1.8 - g.fan_rpm * 1.1, 0.25, 1.8)
    for i in range(1, segs + 1):
        u = i / segs
        nx = lerp(spool_x, kx, u)
        ny = lerp(spool_y, ky, u) - math.sin(u * PI) * sag_amt
        nz = lerp(spool_z, kz, u)
        tube(px, py, pz, nx, ny, nz, r=0.025, color=0xf5f0dc)
        px, py, pz = nx, ny, nz

    # Diamond kite body
    rz = 45.0 + g.k_roll * DEG
    rx = -12.0 + g.k_pitch * DEG
    ry = g.k_roll * 20.0
    cube(kx, ky, kz, sx=1.65, sy=1.65, sz=0.08, color=0xff3b5c, rx=rx, ry=ry, rz=rz)
    cube(kx, ky, kz + 0.02, sx=0.95, sy=0.95, sz=0.09, color=0xffd166, rx=rx, ry=ry, rz=rz)
    # Cross spars
    tube(kx - 1.16, ky, kz - 0.04, kx + 1.16, ky, kz - 0.04, r=0.035, color=0x6b4423)
    tube(kx, ky - 1.16, kz - 0.04, kx, ky + 1.16, kz - 0.04, r=0.035, color=0x6b4423)

    # Waving kite tail (tube segments + bows)
    tx, ty, tz = kx, ky - 1.12, kz
    wave_spd = 4.5 + g.fan_rpm * 7.5
    for i in range(1, 8):
        u = i / 7.0
        nx = kx + math.sin(t() * wave_spd - i * 0.65) * (0.28 + u * 0.65) + g.gust_x * 0.12 * u
        ny = ky - 1.12 - i * 0.42 + math.cos(t() * wave_spd * 0.8 - i * 0.5) * 0.14
        nz = kz - i * 0.18
        col = 0xffd166 if (i % 2 == 0) else 0x3ad6ff
        tube(tx, ty, tz, nx, ny, nz, r=0.045, color=col)
        if i % 2 == 0:
            cube(nx, ny, nz, sx=0.26, sy=0.12, sz=0.08, color=0xff3b5c, rz=math.sin(t() * 6.0 + i) * 28.0)
        tx, ty, tz = nx, ny, nz

def draw_fan_and_bikes():
    fz = 12.6
    # Giant 3D box fan shroud
    cube(-2.7, 2.7, fz, sx=0.45, sy=5.4, sz=1.5, color=0x384354)
    cube(2.7, 2.7, fz, sx=0.45, sy=5.4, sz=1.5, color=0x384354)
    cube(0.0, 5.2, fz, sx=5.85, sy=0.45, sz=1.5, color=0x384354)
    cube(0.0, 0.25, fz, sx=5.85, sy=0.5, sz=1.7, color=0x2a3340)
    # Protective grille slats
    for gx in (-1.6, -0.8, 0.0, 0.8, 1.6):
        tube(gx, 0.5, fz - 0.72, gx, 5.0, fz - 0.72, r=0.04, color=0x5f6d82)
    # Center motor hub & spinning blades
    cube(0.0, 2.7, fz, sx=0.8, sy=0.8, sz=0.9, color=0x222834, rz=g.fan_angle * DEG)
    for bi in range(4):
        ang = g.fan_angle + bi * (PI * 0.5)
        cube(math.cos(ang) * 1.25, 2.7 + math.sin(ang) * 1.25, fz,
             sx=2.1, sy=0.52, sz=0.12, color=0x90a4bd, ry=20.0, rz=ang * DEG)

    # Power cables from bikes to fan + stationary bikes + 3 workers
    for w in g.workers:
        bx, bz = w.bx, w.bz
        # Cable along grass
        tube(bx, 0.06, bz + 0.6, bx * 0.45, 0.06, fz - 0.7, r=0.05, color=0x22252a)
        # Stationary bike frame
        cube(bx, 0.35, bz, sx=0.35, sy=0.22, sz=1.45, color=0x48586e)
        # Flywheel
        cyl(bx, 0.15, bz + 0.55, r=0.38, h=0.14, color=0x8092ab)
        # Seat post + handlebars
        cyl(bx, 0.45, bz - 0.45, r=0.06, h=0.48, color=0x2c3440)
        cube(bx, 0.94, bz - 0.45, sx=0.34, sy=0.10, sz=0.32, color=0x1d222b)
        cyl(bx, 0.45, bz + 0.48, r=0.05, h=0.65, color=0x2c3440)
        cube(bx, 1.12, bz + 0.48, sx=0.68, sy=0.08, sz=0.12, color=0x1d222b)

        if w.state == "escaped":
            continue

        # Worker body
        if w.state == "pedal":
            bob = abs(math.sin(w.pedal_phase)) * 0.06
            # Torso leaning slightly toward fan (+Z)
            cube(bx, 1.32 + bob, bz - 0.15, sx=0.55, sy=0.68, sz=0.38, color=w.shirt, rx=14.0)
            # Head & cap
            cube(bx, 1.84 + bob, bz - 0.05, sx=0.38, sy=0.38, sz=0.38, color=0xf2c6a0)
            cube(bx, 2.04 + bob, bz - 0.02, sx=0.42, sy=0.12, sz=0.46, color=0x2e4a7d)
            # Pumping legs
            l_off = math.sin(w.pedal_phase) * 0.22
            r_off = -l_off
            cube(bx - 0.2, 0.75 + l_off, bz - 0.15, sx=0.16, sy=0.48, sz=0.18, color=0x2b3a55)
            cube(bx + 0.2, 0.75 + r_off, bz - 0.15, sx=0.16, sy=0.48, sz=0.18, color=0x2b3a55)
            # Arms on handlebars
            tube(bx - 0.28, 1.48 + bob, bz - 0.1, bx - 0.28, 1.12, bz + 0.46, r=0.07, color=0xf2c6a0)
            tube(bx + 0.28, 1.48 + bob, bz - 0.1, bx + 0.28, 1.12, bz + 0.46, r=0.07, color=0xf2c6a0)

            # Energy bar above every worker so player can see who needs whipping
            bar_w = 0.65
            cube(bx, 2.38, bz, sx=bar_w + 0.06, sy=0.13, sz=0.08, color=0x161c26)
            if w.energy > 0.45:
                bar_col = 0x49db6e
            elif w.energy > 0.22:
                bar_col = 0xffc23b
            else:
                bar_col = 0xff2e4c if (int(t() * 10) % 2 == 0) else 0xffaa00
            fill_w = max(0.06, bar_w * w.energy)
            cube(bx - (bar_w - fill_w) * 0.5, 2.38, bz - 0.02, sx=fill_w, sy=0.09, sz=0.08, color=bar_col)
        else:
            # Fleeing or returning worker running across the field
            hop = abs(math.sin(w.pedal_phase)) * 0.18
            face_ry = 0.0 if w.state == "flee" else 180.0
            cube(w.x, 1.12 + hop, w.z, sx=0.55, sy=0.68, sz=0.38, color=w.shirt, ry=face_ry)
            cube(w.x, 1.66 + hop, w.z, sx=0.38, sy=0.38, sz=0.38, color=0xf2c6a0, ry=face_ry)
            # Flailing arms
            arm_ang = math.sin(w.pedal_phase) * 50.0
            cube(w.x - 0.38, 1.25 + hop + math.sin(w.pedal_phase) * 0.16, w.z, sx=0.16, sy=0.48, sz=0.16, color=0xf2c6a0, rx=arm_ang)
            cube(w.x + 0.38, 1.25 + hop - math.sin(w.pedal_phase) * 0.16, w.z, sx=0.16, sy=0.48, sz=0.16, color=0xf2c6a0, rx=-arm_ang)
            # Running legs
            leg_s = math.sin(w.pedal_phase) * 0.28
            cube(w.x - 0.16, 0.45 + hop, w.z + leg_s, sx=0.18, sy=0.55, sz=0.18, color=0x2b3a55)
            cube(w.x + 0.16, 0.45 + hop, w.z - leg_s, sx=0.18, sy=0.55, sz=0.18, color=0x2b3a55)
            # Bright exclamation beacon above fleeing worker
            if w.state == "flee":
                b_col = 0xff2e4c if (int(t() * 10) % 2 == 0) else 0xffe047
                cube(w.x, 2.35 + hop, w.z, sx=0.18, sy=0.52, sz=0.18, color=b_col)
                cube(w.x, 1.95 + hop, w.z, sx=0.18, sy=0.16, sz=0.18, color=b_col)

def draw_whip_stand():
    # Wooden stump/stand holding the coiled whip on the back-left side (player's right when facing back)
    sx, sy, sz = WHIP_STAND_X, WHIP_STAND_Y, WHIP_STAND_Z
    cyl(sx, 0.0, sz, r=0.34, h=sy, color=0x6b4423)
    cyl(sx, sy - 0.04, sz, r=0.36, h=0.06, color=0x8c5c32)
    if not g.has_whip:
        # Coiled leather whip + wooden handle resting on stump
        pulse = 0.5 + 0.5 * math.sin(t() * 6.5)
        for i in range(10):
            a0 = i * (TAU / 10.0)
            a1 = (i + 1) * (TAU / 10.0)
            tube(
                sx + math.cos(a0) * 0.20, sy + 0.06, sz + math.sin(a0) * 0.20,
                sx + math.cos(a1) * 0.20, sy + 0.06, sz + math.sin(a1) * 0.20,
                r=0.045, color=0x5a3218
            )
        # Wooden whip handle sticking up for easy spotting
        tube(sx - 0.06, sy + 0.05, sz + 0.05, sx + 0.14, sy + 0.42, sz - 0.08, r=0.045, color=0xc98a42)
        # Pulsing golden pickup beacon above whip
        beacon_y = sy + 0.62 + pulse * 0.12
        cube(sx, beacon_y, sz, sx=0.16, sy=0.16, sz=0.16, color=0xffe047, ry=t() * 120.0, rz=45.0)

def draw_whip(hand_x, hand_y, hand_z):
    if not g.has_whip:
        return
    # Draw held whip handle in hand when equipped
    lift = 1.0 - (g.whip_pickup_t / 0.22) if g.whip_pickup_t > 0.0 else 1.0
    hy = hand_y - (1.0 - lift) * 0.45
    fwd_x = math.sin(g.yaw)
    fwd_z = -math.cos(g.yaw)
    if g.whip_t <= 0.0:
        # Held ready in hand (handle + hanging leather loop)
        tip_x = hand_x + fwd_x * 0.28
        tip_z = hand_z + fwd_z * 0.28
        tube(hand_x, hy - 0.14, hand_z, tip_x, hy + 0.12, tip_z, r=0.04, color=0xb87634)
        tube(tip_x, hy + 0.12, tip_z, tip_x + fwd_x * 0.16, hy - 0.18, tip_z + fwd_z * 0.16, r=0.032, color=0x4a2a14)
        return
    prog = 1.0 - (g.whip_t / 0.24)
    # Curved whip lash reaching out toward g.whip_hit_x, g.whip_hit_z
    px, py, pz = hand_x, hy, hand_z
    segs = 6
    for i in range(1, segs + 1):
        u = i / segs
        reach = clamp(prog * 1.45, 0.1, 1.0)
        uu = u * reach
        nx = lerp(hand_x, g.whip_hit_x, uu) + math.sin(u * PI * 1.5 + prog * 9.0) * 0.55 * (1.0 - u)
        ny = lerp(hy, 1.35, uu) + math.sin(u * PI) * (1.1 - prog * 0.9)
        nz = lerp(hand_z, g.whip_hit_z, uu)
        tube(px, py, pz, nx, ny, nz, r=0.055 * (1.0 - u * 0.55), color=0x4a2a14)
        px, py, pz = nx, ny, nz
    if prog > 0.45:
        sphere(px, py, pz, r=0.22 * (1.0 - prog * 0.5), color=0xffe680)

def draw_hud():
    facing_cos = math.cos(g.yaw)
    facing_front = facing_cos > 0.35
    facing_back = facing_cos < -0.35

    # Top bar backing
    rect(0, 0, 320, 26, 0x880a101c)

    # Altitude bar (top-left)
    alt_pct = clamp((g.ky - 1.15) / 14.35, 0.0, 1.0)
    alt_col = 0xff3b4d if alt_pct < 0.22 else (0xffc845 if alt_pct < 0.42 else 0x52e078)
    rtext("ALT", 6, 4, 0xd8e6ff, small=True)
    rect(24, 5, 56, 6, 0xff1c2536)
    rect(24, 5, int(56 * alt_pct), 6, alt_col)

    # Fan RPM bar
    fan_pct = clamp(g.fan_rpm / 1.2, 0.0, 1.0)
    rtext("FAN", 6, 15, 0xd8e6ff, small=True)
    rect(24, 16, 56, 6, 0xff1c2536)
    rect(24, 16, int(56 * fan_pct), 6, 0x45caff)

    # Crew status pips (top-center)
    ctext("CREW", 3, 0xa8b8d0, small=True)
    for i in range(3):
        w = g.workers[i]
        px = 141 + i * 14
        py = 13
        if w.state == "escaped":
            rect(px, py, 10, 9, 0xff2a2a35)
            text("X", px + 3, py + 1, 0xff4d5e, small=True)
        elif w.state == "flee":
            col = 0xffff2e4c if (int(t() * 10) % 2 == 0) else 0xffffcc33
            rect(px, py, 10, 9, col)
            text("!", px + 3, py + 1, 0xff10141c, small=True)
        elif w.state == "return":
            rect(px, py, 10, 9, 0xff38d6ff)
            text("<", px + 3, py + 1, 0xff10141c, small=True)
        else:
            col = 0xff49db6e if w.energy > 0.42 else (0xffffc23b if w.energy > 0.18 else 0xffff5252)
            rect(px, py, 10, 9, col)
            text(str(i + 1), px + 3, py + 1, 0xff10141c, small=True)

    # Score & Time (top-right)
    rtext(f"SCORE {g.score}", 238, 4, 0xffe066, small=True)
    rtext(f"TIME  {g.timer:.1f}S", 238, 15, 0xffffff, small=True)

    # Directional warning banners when looking away from urgent trouble
    any_fleeing = False
    for w in g.workers:
        if w.state == "flee":
            any_fleeing = True
            break

    if any_fleeing and not facing_back:
        if int(t() * 8) % 2 == 0:
            rect(68, 30, 184, 14, 0xcc8c1420)
            ctext("<< WORKER FLEEING! TURN BACK >>", 33, 0xffe96b, small=True)
    elif g.ky < 4.3 and not facing_front:
        if int(t() * 8) % 2 == 0:
            rect(74, 30, 172, 14, 0xcc8c1420)
            ctext("<< KITE DIVING! LOOK FRONT >>", 33, 0xffe96b, small=True)
    elif g.alert_timer > 0.0 and g.alert_msg:
        rect(86, 30, 148, 13, 0x99121c2d)
        ctext(g.alert_msg, 33, 0x80f0ff, small=True)

    # Aim reticle or whip pickup prompt when facing back
    if facing_back:
        if g.has_whip:
            rect(157, 119, 6, 2, 0xccffe680)
            rect(159, 117, 2, 6, 0xccffe680)
        elif g.whip_sx > 10 and g.whip_sx < 310 and g.whip_sy > 20 and g.whip_sy < 220:
            wx_s = int(clamp(g.whip_sx, 44, 276))
            wy_s = int(clamp(g.whip_sy - 22, 46, 202))
            pcol = 0xffffe047 if (int(t() * 6) % 2 == 0) else 0xffff9f43
            rect(wx_s - 42, wy_s - 3, 84, 14, 0xcc141a28)
            rect(wx_s - 42, wy_s - 3, 84, 1, pcol)
            rect(wx_s - 42, wy_s + 10, 84, 1, pcol)
            rtext("[E / CLICK] WHIP", wx_s - 32, wy_s + 1, pcol, small=True)

    # Bottom control hint bar
    rect(0, 226, 320, 14, 0x990a101c)
    if facing_front:
        ctext("FRONT: W/S STEER KITE | A/D TURN | TAB FLIP", 229, 0xd9ecff, small=True)
    elif facing_back:
        if g.has_whip:
            ctext("WHIP READY: SPACE/CLICK WORKERS! | TAB FLIP", 229, 0x6ef28d, small=True)
        else:
            ctext("BACK: E OR CLICK WHIP TO PICK UP! | TAB FLIP", 229, 0xffe27a, small=True)
    else:
        ctext("TURNING... A/D TURN | FRONT=KITE  BACK=WHIP", 229, 0xb8c8dc, small=True)

def _draw():
    cls(0x6ec3f7)
    fog(0x9ed9ff, 22, 58)
    light(-0.45, 0.85, -0.35, ambient=0.45)

    # Camera setup
    shx = (rnd(0.22) - 0.11) if g.shake > 0.0 else 0.0
    shy = (rnd(0.22) - 0.11) if g.shake > 0.0 else 0.0

    if g.state == "title":
        ang = math.sin(t() * 0.35) * 0.38
        cx = math.sin(ang) * 4.5
        cz = 2.0
        cam(cx, 2.3, cz, g.kx * 0.4, 5.2, -14.0, fov=62)
    elif g.state == "cutscene":
        # Pan from workers/fan (+Z) smoothly around to the kite (-Z)
        u = clamp(g.cut_t / 1.9, 0.0, 1.0)
        s = u * u * (3.0 - 2.0 * u)
        cyaw = lerp(PI, 0.0, s)
        tx = math.sin(cyaw) * 10.0
        tz = -math.cos(cyaw) * 10.0
        ty = lerp(1.6, 4.6, s)
        cam(0.0, 1.75, 0.0, tx, ty, tz, fov=62)
    else:
        front_w = clamp(math.cos(g.yaw), 0.0, 1.0)
        tx = math.sin(g.yaw) * 12.0
        tz = -math.cos(g.yaw) * 12.0
        ty = lerp(1.55, clamp(g.ky * 0.48, 1.8, 6.2), front_w)
        cam(shx, 1.7 + shy, 0.0, tx, ty, tz, fov=62)

    draw_scene_env()

    # Player's kite spool held in lower view
    spool_yaw = g.yaw + 0.32 if g.state == "play" else 0.32
    spool_x = math.sin(spool_yaw) * 0.95
    spool_z = -math.cos(spool_yaw) * 0.95
    spool_y = 1.25
    cyl(spool_x, spool_y - 0.12, spool_z, r=0.14, h=0.24, color=0xd69349)

    draw_kite_and_string(spool_x, spool_y, spool_z)
    draw_fan_and_bikes()
    draw_whip_stand()

    hand_yaw = g.yaw - 0.32
    draw_whip(math.sin(hand_yaw) * 0.85, 1.35, -math.cos(hand_yaw) * 0.85)

    if g.state == "title":
        rect(42, 26, 236, 48, 0x990c1626)
        ctext("KITE", 34, 0xffe066)
        ctext("PEDAL-FAN KITE SURVIVAL", 56, 0x9fe6ff, small=True)

        rect(22, 160, 276, 58, 0xaa0c1626)
        ctext("FRONT: STEER KITE IN WIND (W/S)", 166, 0xffffff, small=True)
        ctext("BACK:  GRAB WHIP (E/CLICK) & WHIP OFTEN!", 177, 0xffd166, small=True)
        ctext("TURN AROUND: A/D OR ARROWS OR TAB", 188, 0x9fe6ff, small=True)
        p_col = 0x6ef28d if (int(t() * 3) % 2 == 0) else 0xffe066
        ctext("PRESS SPACE OR CLICK TO FLY", 202, p_col, small=True)
        return

    if g.state == "verb":
        ui_verb_flash("FLY IT!", "KEEP FAN SPINNING & KITE ALOFT", g.verb_t / 0.9)
        return

    if g.state == "cutscene":
        rect(60, 198, 200, 22, 0x990c1626)
        ctext("KEEP THE FAN SPINNING!", 202, 0xffe066, small=True)
        ctext("SPACE / CLICK TO SKIP", 211, 0xc2d4eb, small=True)
        return

    draw_hud()

    if g.state == "over":
        rect(46, 56, 228, 124, 0xd80b111d)
        ctext(g.fail_reason, 66, 0xff5263)
        ctext(f"SCORE: {g.score}", 92, 0xffe066)
        ctext(f"TIME ALOFT: {g.timer:.1f}S", 110, 0xffffff, small=True)
        ctext(f"BEST: {g.best}", 124, 0x7ae5ff, small=True)
        if not challenge_mode():
            r_col = 0x6ef28d if (int(t() * 3) % 2 == 0) else 0xffe066
            ctext("PRESS SPACE / R / CLICK TO RETRY", 154, r_col, small=True)
