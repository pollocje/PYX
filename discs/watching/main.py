# WATCH-ING
# Crack open broken pocket watches, zoom in with your jeweler's loupe,
# spot the jam or broken gear, click to fix it, and grab the next watch!
# Fix as many watches as you can in 30 seconds!
#
# Controls:
#   Mouse: Move to aim, Left-Click to crack / fix / grab,
#          Hold Right-Click or Scroll Wheel to zoom with the Loupe
#   Keyboard/Pad: Arrows/WASD aim, Hold X/K to zoom Loupe, Z/Space/J crack/fix/grab
import math

SHIFT_TIME = 30.0
WATCH_Y = 0.05
GEAR_Y = 0.25
INNER_R = 1.24

# Watch case finishes for visual variety across watches
CASE_STYLES = [
    ("GOLD HUNTER",   0xf0c454, 0xf8d878),
    ("SILVER SAVON",  0xc8d6e6, 0xe2ecf8),
    ("ROSE CHRONO",   0xe49674, 0xf4b292),
    ("ANTIQUE BRASS", 0xd0a244, 0xe8be62),
    ("COPPER GRAND",  0xd87c52, 0xee9c72),
    ("PLATINUM LUX",  0xd8e2ec, 0xf0f6ff),
]

GEAR_METALS = [0xf2c658, 0xd4e2f0, 0xe49462, 0xe0b44a]

# Detect optional mouse & keyboard APIs cleanly so the disc runs on any PYX build
try:
    mouse_x()
    HAS_MOUSE = True
except NameError:
    HAS_MOUSE = False

try:
    keyp("tab")
    HAS_KEY = True
except NameError:
    HAS_KEY = False


class Obj:
    pass


g = Obj()
g.best_fixed = 0


def clamp(v, lo, hi):
    if v < lo:
        return lo
    if v > hi:
        return hi
    return v


def lerp(a, b, f):
    return a + (b - a) * f


def smoothstep(f):
    f = clamp(f, 0.0, 1.0)
    return f * f * (3.0 - 2.0 * f)


def v_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def v_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def v_norm(v):
    m = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if m < 1e-6:
        return (0.0, 0.0, -1.0)
    return (v[0] / m, v[1] / m, v[2] / m)


def screen_to_plane(sx, sy, plane_y):
    # Analytical ray-plane intersection matching Renderer::flush() perspective camera
    pos = g.cam_pos
    tgt = g.cam_tgt
    fov = g.cam_fov
    fwd = v_norm(v_sub(tgt, pos))
    right = v_norm(v_cross(fwd, (0.0, 1.0, 0.0)))
    up = v_cross(right, fwd)
    ndc_x = (sx / 320.0) * 2.0 - 1.0
    ndc_y = 1.0 - (sy / 240.0) * 2.0
    half_h = math.tan(math.radians(fov) * 0.5)
    half_w = half_h * (320.0 / 240.0)
    dx = fwd[0] + right[0] * (ndc_x * half_w) + up[0] * (ndc_y * half_h)
    dy = fwd[1] + right[1] * (ndc_x * half_w) + up[1] * (ndc_y * half_h)
    dz = fwd[2] + right[2] * (ndc_x * half_w) + up[2] * (ndc_y * half_h)
    if abs(dy) < 1e-5:
        return (tgt[0], tgt[2])
    s = (plane_y - pos[1]) / dy
    if s < 0.0:
        return (tgt[0], tgt[2])
    return (pos[0] + dx * s, pos[2] + dz * s)


def world_to_screen(wx, wy, wz):
    pos = g.cam_pos
    tgt = g.cam_tgt
    fov = g.cam_fov
    fwd = v_norm(v_sub(tgt, pos))
    right = v_norm(v_cross(fwd, (0.0, 1.0, 0.0)))
    up = v_cross(right, fwd)
    rel = (wx - pos[0], wy - pos[1], wz - pos[2])
    z = v_dot(rel, fwd)
    if z <= 0.05:
        return None
    half_h = math.tan(math.radians(fov) * 0.5)
    half_w = half_h * (320.0 / 240.0)
    nx = v_dot(rel, right) / (z * half_w)
    ny = v_dot(rel, up) / (z * half_h)
    return ((nx + 1.0) * 160.0, (1.0 - ny) * 120.0)


def rand_range(a, b):
    return a + rnd(b - a)


def rand_int(lo, hi):
    # inclusive [lo, hi]
    return lo + int(rnd(hi - lo + 1))


def build_watch(watch_num, fixed_demo=False):
    w = Obj()
    style = CASE_STYLES[watch_num % len(CASE_STYLES)]
    w.name = style[0]
    w.case_col = style[1]
    w.lid_col = style[2]
    w.num = watch_num

    # Escalate gear density smoothly as you fix more watches
    if watch_num <= 1:
        target_gears = 6
    elif watch_num <= 3:
        target_gears = 8
    elif watch_num <= 6:
        target_gears = 10
    else:
        target_gears = 12

    gears = []
    # Central mainspring gear
    g0 = Obj()
    g0.x = rand_range(-0.12, 0.12)
    g0.z = rand_range(-0.12, 0.12)
    g0.r = rand_range(0.32, 0.37) if target_gears <= 8 else rand_range(0.28, 0.32)
    g0.y = GEAR_Y
    g0.teeth = 12
    g0.model = "gear_12"
    g0.col = GEAR_METALS[watch_num % len(GEAR_METALS)]
    g0.dir = 1.0 if (watch_num % 2 == 0) else -1.0
    g0.omega = 56.0 * g0.dir
    g0.angle = rnd(360.0)
    g0.fault = None
    g0.fixed = False
    g0.phase = rnd(6.28)
    gears.append(g0)

    # Grow tightly meshing gear train inside INNER_R
    attempts = 0
    while len(gears) < target_gears and attempts < 240:
        attempts += 1
        parent = gears[int(rnd(len(gears)))]
        if len(gears) < 4:
            r = rand_range(0.23, 0.31)
        elif len(gears) < 8:
            r = rand_range(0.18, 0.25)
        else:
            r = rand_range(0.15, 0.21)
        ang = rnd(math.pi * 2.0)
        dist = parent.r + r - 0.025
        nx = parent.x + math.cos(ang) * dist
        nz = parent.z + math.sin(ang) * dist
        if math.sqrt(nx * nx + nz * nz) + r > INNER_R:
            continue
        ok = True
        for other in gears:
            if other is parent:
                continue
            d = math.sqrt((nx - other.x) ** 2 + (nz - other.z) ** 2)
            if d < (r + other.r - 0.015):
                ok = False
                break
        if not ok:
            continue
        ng = Obj()
        ng.x = nx
        ng.z = nz
        ng.r = r
        ng.y = GEAR_Y + (0.018 if (len(gears) % 2 == 1) else 0.0)
        ng.teeth = 12 if r >= 0.24 else 8
        ng.model = "gear_12" if r >= 0.24 else "gear_8"
        ng.col = GEAR_METALS[(len(gears) + watch_num) % len(GEAR_METALS)]
        ng.dir = -parent.dir
        ng.omega = clamp(-parent.omega * (parent.r / r), -135.0, 135.0)
        ng.angle = rnd(360.0)
        ng.fault = None
        ng.fixed = False
        ng.phase = rnd(6.28)
        gears.append(ng)

    w.gears = gears
    w.jam = None
    w.fault_type = "none"
    w.fault_gear = None
    w.fixed = fixed_demo

    if not fixed_demo and len(gears) > 1:
        # Pick culprit gear (prefer non-center on later watches so you sweep the loupe!)
        candidates = gears[1:] if len(gears) >= 4 else gears
        culprit = candidates[int(rnd(len(candidates)))]

        # Choose fault type: jam or broken gear (plus unseated/loose gear from watch 3+)
        roll = rnd(1.0)
        if watch_num <= 2:
            ftype = "jam" if (watch_num % 2 == 1) else "broken"
        else:
            if roll < 0.44:
                ftype = "jam"
            elif roll < 0.82:
                ftype = "broken"
            else:
                ftype = "loose"

        w.fault_type = ftype
        w.fault_gear = culprit
        culprit.fault = ftype

        if ftype == "jam":
            # Place rusty jammed screw right on the toothed rim facing inward/open space
            ja = rnd(math.pi * 2.0)
            jx = culprit.x + math.cos(ja) * culprit.r * 0.82
            jz = culprit.z + math.sin(ja) * culprit.r * 0.82
            if math.sqrt(jx * jx + jz * jz) > INNER_R - 0.12:
                ja += math.pi
                jx = culprit.x + math.cos(ja) * culprit.r * 0.82
                jz = culprit.z + math.sin(ja) * culprit.r * 0.82
            jm = Obj()
            jm.x = jx
            jm.z = jz
            jm.ry = rnd(360.0)
            jm.s = clamp(culprit.r * 0.92, 0.18, 0.27)
            jm.removed = False
            w.jam = jm

    return w


def show_popup(msg, sub, col, dur=0.95):
    g.pop_msg = msg
    g.pop_sub = sub
    g.pop_col = col
    g.pop_t = t()
    g.pop_dur = dur


def _init():
    clear_fx()
    stop_sounds()
    g.state = "title"
    g.lamp = map_thing("lamp")
    g.loupe_rest = map_thing("loupe_rest")
    g.tray_in = map_thing("tray_in")
    g.tray_out = map_thing("tray_out")

    # Cursor in 320x240 screen space (unified mouse + keyboard/gamepad)
    g.cur_x = 160.0
    g.cur_y = 120.0
    g.last_mx = mouse_x() if HAS_MOUSE else 160.0
    g.last_my = mouse_y() if HAS_MOUSE else 120.0
    g.using_mouse = HAS_MOUSE

    # Camera & Loupe state
    g.cam_pos = (0.0, 4.55, 2.45)
    g.cam_tgt = (0.0, 0.20, 0.0)
    g.cam_fov = 46.0
    g.zoom = 0.0          # 0.0 = bench view, 1.0 = full loupe zoom
    g.zoom_toggle = False
    g.was_zoomed = False
    g.pan_x = 0.0
    g.pan_z = 0.0

    # Tool & feedback juice
    g.pinch_t = -10.0
    g.shake = 0.0
    g.flash = 0.0
    g.flash_col = 0xffffff
    g.pop_msg = ""
    g.pop_sub = ""
    g.pop_col = 0xffffff
    g.pop_t = -10.0
    g.pop_dur = 0.9

    # Shift stats
    g.time_left = SHIFT_TIME
    g.fixed_count = 0
    g.fixed_colors = []
    g.watch_num = 1
    g.streak = 0
    g.best_streak = 0
    g.wrong_clicks = 0
    g.fix_hits = 0
    g.over_t = 0.0
    g.tick_acc = 0.0
    g.tick_odd = False
    g.last_sec_beep = 6
    g.spark_acc = 0.0
    g.debug_view = None

    # Showcase open watch on title screen
    g.watch = build_watch(0, fixed_demo=True)
    g.phase = "inspect"
    g.phase_t = 0.0
    g.lid_mode = "open"
    g.lid_t = 1.0
    g.watch_x = 0.0
    g.watch_z = 0.0
    g.watch_y = WATCH_Y
    g.hovered_gear = None
    g.hovered_jam = False
    g.aim_wx = 0.0
    g.aim_wz = 0.0

    music("workshop_bgm", 0.42)


def spawn_next_watch():
    g.watch = build_watch(g.watch_num, fixed_demo=False)
    g.phase = "grab_in"
    g.phase_t = 0.0
    g.lid_mode = "closed"
    g.lid_t = 0.0
    g.zoom_toggle = False
    g.watch_x = -4.1
    g.watch_z = 0.1
    g.watch_y = 0.25
    sfx("grab", 0.85)


def start_shift():
    clear_fx()
    g.state = "play"
    g.time_left = SHIFT_TIME
    g.fixed_count = 0
    g.fixed_colors = []
    g.watch_num = 1
    g.streak = 0
    g.best_streak = 0
    g.wrong_clicks = 0
    g.fix_hits = 0
    g.zoom = 0.0
    g.zoom_toggle = False
    g.was_zoomed = False
    g.pan_x = 0.0
    g.pan_z = 0.0
    g.shake = 0.0
    g.flash = 0.0
    g.last_sec_beep = 6
    g.tick_acc = 0.0
    music("workshop_bgm", 0.50)
    spawn_next_watch()
    show_popup("SHIFT START!", "CRACK OPEN & USE LOUPE", 0xffd858, 1.35)


def crack_watch():
    g.phase = "inspect"
    g.phase_t = 0.0
    g.lid_mode = "open"
    g.lid_t = 0.0
    g.shake = 0.14
    g.pop_t = -10.0  # clear start banner so lens stays unobstructed
    sfx("crack", 0.95)
    sfx("crack_ping", 0.80)
    burst("crack_dust", 0.0, WATCH_Y + 0.42, 0.0)


def fix_current_watch():
    w = g.watch
    w.fixed = True
    if w.fault_gear is not None:
        w.fault_gear.fixed = True
        fx_x = w.fault_gear.x
        fx_z = w.fault_gear.z
    else:
        fx_x, fx_z = 0.0, 0.0

    if w.fault_type == "jam":
        if w.jam is not None:
            w.jam.removed = True
            fx_x, fx_z = w.jam.x, w.jam.z
        sfx("fix_jam", 0.95)
        burst("jam_pop", fx_x, GEAR_Y + 0.12, fx_z)
        burst("fix_gold", fx_x, GEAR_Y + 0.15, fx_z)
        label = "JAM CLEARED!"
    elif w.fault_type == "broken":
        sfx("fix_gear", 0.95)
        burst("fix_gold", fx_x, GEAR_Y + 0.15, fx_z)
        label = "GEAR REPLACED!"
    else:
        sfx("fix_gear", 0.95)
        burst("fix_gold", fx_x, GEAR_Y + 0.15, fx_z)
        label = "PINION SEATED!"

    g.fixed_count += 1
    g.fix_hits += 1
    g.streak += 1
    if g.streak > g.best_streak:
        g.best_streak = g.streak
    if g.fixed_count > g.best_fixed:
        g.best_fixed = g.fixed_count

    g.phase = "fixed_spin"
    g.phase_t = 0.0
    g.zoom_toggle = False
    g.shake = 0.10
    g.flash = 0.18
    g.flash_col = 0xffe066
    sub = "WATCH #" + str(g.fixed_count) + " FIXED!"
    if g.streak >= 3:
        sub = str(g.streak) + "X CLEAN STREAK!"
    show_popup(label, sub, 0x70f098, 0.95)


def register_wrong_click(wx, wz):
    g.wrong_clicks += 1
    g.streak = 0
    g.time_left = max(0.0, g.time_left - 1.5)
    g.shake = 0.24
    g.flash = 0.22
    g.flash_col = 0xe84238
    sfx("wrong", 0.90)
    burst("wrong_spark", wx, GEAR_Y + 0.12, wz)
    show_popup("WRONG GEAR!", "-1.5 SEC PENALTY", 0xff6258, 0.85)


def update_cursor(d):
    # Seamless unified mouse + keyboard/gamepad aiming
    if HAS_MOUSE:
        mx = mouse_x()
        my = mouse_y()
        if abs(mx - g.last_mx) > 0.25 or abs(my - g.last_my) > 0.25:
            g.using_mouse = True
            g.cur_x = clamp(mx, 0.0, 320.0)
            g.cur_y = clamp(my, 0.0, 240.0)
        g.last_mx = mx
        g.last_my = my

    # Keyboard/gamepad arrows smoothly steer the reticle
    kx = (1.0 if btn(1) else 0.0) - (1.0 if btn(0) else 0.0)
    ky = (1.0 if btn(3) else 0.0) - (1.0 if btn(2) else 0.0)
    if kx != 0.0 or ky != 0.0:
        g.using_mouse = False
        spd = 135.0 if g.zoom > 0.4 else 185.0
        g.cur_x = clamp(g.cur_x + kx * spd * d, 12.0, 308.0)
        g.cur_y = clamp(g.cur_y + ky * spd * d, 16.0, 224.0)


def want_loupe():
    if g.state != "play" or g.phase != "inspect":
        return False
    # Hold Right-Click OR Hold X/K OR toggled via wheel/HUD button
    if btn(5):
        return True
    if HAS_MOUSE and mouse_btn(1):
        return True
    return g.zoom_toggle


def update_camera(d):
    if g.state == "title":
        ang = t() * 0.25
        g.cam_pos = (1.75 + math.sin(ang) * 0.45, 3.30, 3.15 + math.cos(ang) * 0.25)
        g.cam_tgt = (0.0, 0.22, -0.05)
        g.cam_fov = 44.0
        return

    if g.state == "over":
        # Glide toward the FIXED tray to admire all repaired watches
        el = min(1.0, (t() - g.over_t) * 0.9)
        f = smoothstep(el)
        g.cam_pos = (lerp(0.0, 2.75, f), lerp(4.55, 3.75, f), lerp(2.45, 3.45, f))
        g.cam_tgt = (lerp(0.0, 2.85, f), 0.24, 0.15)
        g.cam_fov = 46.0
        return

    zoom_on = want_loupe()
    if zoom_on and not g.was_zoomed:
        sfx("loupe_in", 0.72)
    elif not zoom_on and g.was_zoomed:
        sfx("loupe_out", 0.60)
    g.was_zoomed = zoom_on

    target_z = 1.0 if zoom_on else 0.0
    g.zoom = lerp(g.zoom, target_z, min(1.0, d * 13.0))

    # Pan loupe smoothly across the open watch face based on cursor position
    if g.zoom > 0.02:
        nx = clamp((g.cur_x - 160.0) / 115.0, -1.0, 1.0)
        nz = clamp((g.cur_y - 120.0) / 92.0, -1.0, 1.0)
        tgt_px = nx * 1.24
        tgt_pz = nz * 1.24
    else:
        tgt_px = 0.0
        tgt_pz = 0.0
    g.pan_x = lerp(g.pan_x, tgt_px, min(1.0, d * 14.0))
    g.pan_z = lerp(g.pan_z, tgt_pz, min(1.0, d * 14.0))

    zf = smoothstep(g.zoom)
    # Pull back gracefully when grabbing/stacking watches so both trays are visible!
    wide = 1.0 if g.phase in ("need_grab", "slide_out", "grab_in") else 0.0
    if not hasattr(g, "wide_cam"):
        g.wide_cam = 0.0
    g.wide_cam = lerp(g.wide_cam, wide, min(1.0, d * 8.0))
    wf = smoothstep(g.wide_cam)

    # Bench view vs wide tray view vs tight 2.5X Loupe inspection view
    bx = 0.0
    by = lerp(4.65, 5.85, wf)
    bz = lerp(2.35, 4.35, wf)
    btx, bty, btz = 0.0, 0.18, lerp(0.05, 0.12, wf)
    bfov = lerp(46.0, 56.0, wf)

    lx = g.pan_x
    ly = 2.65
    lz = g.pan_z + 0.44
    ltx = g.pan_x
    lty = GEAR_Y
    ltz = g.pan_z
    lfov = 27.5

    sx = 0.0
    sy = 0.0
    if g.shake > 0.0:
        sx = (rnd(2.0) - 1.0) * g.shake * 0.25
        sy = (rnd(2.0) - 1.0) * g.shake * 0.18

    g.cam_pos = (lerp(bx, lx, zf) + sx, lerp(by, ly, zf) + sy, lerp(bz, lz, zf))
    g.cam_tgt = (lerp(btx, ltx, zf) + sx * 0.4, lerp(bty, lty, zf), lerp(btz, ltz, zf))
    g.cam_fov = lerp(bfov, lfov, zf)


def update_gears(d):
    w = g.watch
    if w is None:
        return
    now = t()
    for gr in w.gears:
        if w.fixed:
            # Smooth gleaming synchronized rotation!
            gr.angle += gr.omega * 1.55 * d
        elif w.fault_type == "jam":
            # Whole movement strains & buzzes against the jam!
            buzz = math.sin(now * 44.0 + gr.phase * 0.2) * 2.2
            gr.angle += buzz * d * 2.0
        elif w.fault_type == "broken":
            if gr.fault == "broken":
                # Broken gear slips and kicks erratically!
                if math.sin(now * 8.5) > 0.25:
                    gr.angle += gr.omega * 0.35 * d
                else:
                    gr.angle -= gr.omega * 0.20 * d
            else:
                # Healthy gears stutter unevenly as they lose engagement
                stutter = 0.55 + 0.45 * math.sin(now * 8.5)
                gr.angle += gr.omega * stutter * d
        elif w.fault_type == "loose":
            if gr.fault == "loose":
                # Unseated gear spins chaotically fast & rattles
                gr.angle += gr.omega * 1.8 * d
            else:
                gr.angle += gr.omega * 0.45 * d

    # Emit subtle friction sparks on the faulty part during inspection
    if g.state == "play" and g.phase == "inspect" and not w.fixed:
        g.spark_acc += d
        interval = 0.28 if g.zoom > 0.4 else 0.72
        if g.spark_acc >= interval:
            g.spark_acc = 0.0
            if w.fault_type == "jam" and w.jam is not None:
                burst("friction_spark", w.jam.x, GEAR_Y + 0.14, w.jam.z)
            elif w.fault_gear is not None:
                burst("friction_spark", w.fault_gear.x, GEAR_Y + 0.12, w.fault_gear.z)


def find_hover_target(wx, wz):
    w = g.watch
    if w is None or g.phase != "inspect":
        return (None, False)
    # Check jam first if present
    if w.fault_type == "jam" and w.jam is not None and not w.jam.removed:
        dj = math.sqrt((wx - w.jam.x) ** 2 + (wz - w.jam.z) ** 2)
        if dj <= 0.30:
            return (w.fault_gear, True)
    best = None
    best_d = 999.0
    for gr in w.gears:
        d = math.sqrt((wx - gr.x) ** 2 + (wz - gr.z) ** 2)
        hit_r = max(gr.r * 1.12, 0.22)
        if d <= hit_r and d < best_d:
            best_d = d
            best = gr
    return (best, False)


def on_loupe_hud_btn(sx, sy):
    return sx >= 238 and sx <= 314 and sy >= 216 and sy <= 235


def handle_click():
    g.pinch_t = t()
    sx, sy = g.cur_x, g.cur_y

    if g.state == "title":
        start_shift()
        return

    if g.state == "over":
        if t() - g.over_t > 0.55:
            start_shift()
        return

    # Clicking the HUD LOUPE toggle button during inspect
    if g.phase == "inspect" and g.using_mouse and on_loupe_hud_btn(sx, sy):
        g.zoom_toggle = not g.zoom_toggle
        return

    if g.phase == "need_grab":
        # Grab the next watch from the incoming tray!
        g.watch_num += 1
        spawn_next_watch()
        return

    if g.phase == "closed":
        # Crack open the pocket watch lid!
        crack_watch()
        return

    if g.phase == "inspect":
        # Check if clicking on the physical 3D loupe resting on the mat while unzoomed
        if g.zoom < 0.2 and g.loupe_rest is not None:
            dl = math.sqrt((g.aim_wx - g.loupe_rest.x) ** 2 + (g.aim_wz - g.loupe_rest.z) ** 2)
            if dl < 0.72:
                g.zoom_toggle = True
                return

        w = g.watch
        wx, wz = g.aim_wx, g.aim_wz

        # Generous check for jam or faulty gear!
        if w.fault_type == "jam" and w.jam is not None and not w.jam.removed:
            dj = math.sqrt((wx - w.jam.x) ** 2 + (wz - w.jam.z) ** 2)
            dg = math.sqrt((wx - w.fault_gear.x) ** 2 + (wz - w.fault_gear.z) ** 2)
            if dj <= 0.34 or dg <= max(w.fault_gear.r * 1.15, 0.26):
                fix_current_watch()
                return

        if w.fault_gear is not None and w.fault_type in ("broken", "loose"):
            dg = math.sqrt((wx - w.fault_gear.x) ** 2 + (wz - w.fault_gear.z) ** 2)
            if dg <= max(w.fault_gear.r * 1.18, 0.26):
                fix_current_watch()
                return

        # Otherwise, did they click a DIFFERENT (healthy) gear inside the watch?
        if g.hovered_gear is not None:
            register_wrong_click(g.hovered_gear.x, g.hovered_gear.z)
        else:
            # Clicked empty watch metal or outside: tiny gentle clink, hint to zoom if unzoomed
            sfx("tick", 0.55)
            if g.zoom < 0.3 and math.sqrt(wx * wx + wz * wz) < 1.6:
                hint = "RIGHT-CLICK / X TO ZOOM" if HAS_MOUSE else ("HOLD X OR TAB TO ZOOM" if HAS_KEY else "HOLD X / K TO ZOOM")
                show_popup("USE LOUPE!", hint, 0xffd858, 0.85)


def _update():
    d = min(dt(), 0.05)
    g.shake = max(0.0, g.shake - d * 1.5)
    g.flash = max(0.0, g.flash - d * 1.2)

    update_cursor(d)

    # Mouse scroll wheel or TAB key toggles loupe zoom cleanly
    if g.state == "play" and g.phase == "inspect":
        if HAS_MOUSE:
            wh = mouse_wheel()
            if wh > 0.1:
                g.zoom_toggle = True
            elif wh < -0.1:
                g.zoom_toggle = False
        if HAS_KEY and keyp("tab"):
            g.zoom_toggle = not g.zoom_toggle

    # Update camera first so aim raycast matches this frame's view
    update_camera(d)
    if g.zoom > 0.35 and g.phase == "inspect":
        # When peering through the loupe, the optical center crosshair IS your surgical aim!
        g.aim_wx, g.aim_wz = g.pan_x, g.pan_z
    else:
        g.aim_wx, g.aim_wz = screen_to_plane(g.cur_x, g.cur_y, GEAR_Y)
    g.hovered_gear, g.hovered_jam = find_hover_target(g.aim_wx, g.aim_wz)

    # Trigger action via Left-Click or Z/Space/J
    clicked = btnp(4) or (HAS_MOUSE and mouse_btnp(0))
    if clicked:
        handle_click()

    # Animate lid timer
    if g.lid_mode in ("open", "close"):
        g.lid_t += d

    # Update watch phases during active 30-second shift
    if g.state == "play":
        g.time_left = max(0.0, g.time_left - d)

        # Mechanical ticking heartbeat + final 5-second urgency beep
        g.tick_acc += d
        tick_step = 0.25 if g.time_left <= 5.0 else 0.50
        if g.tick_acc >= tick_step:
            g.tick_acc -= tick_step
            g.tick_odd = not g.tick_odd
            if g.phase == "inspect" and not g.watch.fixed:
                sfx("tick" if g.tick_odd else "tock", 0.38 if g.zoom > 0.4 else 0.22)

        sec_rem = int(math.ceil(g.time_left))
        if sec_rem <= 5 and sec_rem >= 1 and sec_rem < g.last_sec_beep:
            g.last_sec_beep = sec_rem
            sfx("urgent", 0.72)

        g.phase_t += d
        if g.phase == "grab_in":
            f = smoothstep(g.phase_t / 0.24)
            g.watch_x = lerp(-4.1, 0.0, f)
            g.watch_z = lerp(0.1, 0.0, f)
            g.watch_y = WATCH_Y + math.sin(f * math.pi) * 0.65
            if g.phase_t >= 0.24:
                g.watch_x, g.watch_y, g.watch_z = 0.0, WATCH_Y, 0.0
                g.phase = "closed"
                g.phase_t = 0.0
        elif g.phase == "fixed_spin":
            if g.phase_t >= 0.38:
                g.phase = "slide_out"
                g.phase_t = 0.0
                g.lid_mode = "close"
                g.lid_t = 0.0
                sfx("snap_shut", 0.85)
        elif g.phase == "slide_out":
            f = smoothstep(g.phase_t / 0.26)
            g.watch_x = lerp(0.0, 4.1, f)
            g.watch_z = lerp(0.0, 0.1, f)
            g.watch_y = WATCH_Y + math.sin(f * math.pi) * 0.60
            if g.phase_t >= 0.26:
                g.fixed_colors.append(g.watch.case_col)
                g.phase = "need_grab"
                g.phase_t = 0.0

        if g.time_left <= 0.0:
            g.state = "over"
            g.over_t = t()
            g.zoom = 0.0
            g.zoom_toggle = False
            music(None)
            sfx("bell", 0.95)

    update_gears(d)


def draw_watch_interior(w, ox, oy, oz):
    # Subtle brass bridge bar across top-left edge for horological detail
    cube(ox - 0.55, oy + 0.145, oz - 0.82, 0.95, 0.04, 0.22, 0xc8a454, ry=-24, tex="brass")
    cube(ox + 0.68, oy + 0.145, oz + 0.78, 0.78, 0.04, 0.20, 0xb8964c, ry=-32, tex="brass")

    # Draw every gear in the movement
    now = t()
    for gr in w.gears:
        gx = ox + gr.x
        gy = oy + gr.y
        gz = oz + gr.z
        col = gr.col

        # Is this the currently faulty gear?
        if not w.fixed and gr.fault == "broken":
            # Broken/cracked gear with missing teeth & fracture!
            wob = math.sin(now * 26.0) * 0.012
            model("gear_broken", gx + wob, gy, gz, s=gr.r, ry=gr.angle, color=0xd8c4b0)
        elif not w.fixed and gr.fault == "loose":
            # Unseated/crooked gear popped upward off its ruby pin & rattling in a tight wobble!
            wx_off = math.cos(now * 22.0) * 0.055
            wz_off = math.sin(now * 22.0) * 0.055
            # Exposed empty ruby jewel post underneath!
            cyl(gx, gy - 0.02, gz, 0.055, 0.11, 0xe0284c)
            model(gr.model, gx + wx_off, gy + 0.10, gz + wz_off, s=gr.r, ry=gr.angle, color=col)
            # Small metallic ring gleam on top of unseated hub
            cyl(gx + wx_off, gy + 0.15, gz + wz_off, gr.r * 0.18, 0.04, 0x262a34)
        else:
            # Healthy gear (or already fixed!)
            model(gr.model, gx, gy, gz, s=gr.r, ry=gr.angle, color=col)
            # Authentic Swiss crimson ruby jewel bearing at the axle!
            cyl(gx, gy + 0.06, gz, clamp(gr.r * 0.20, 0.038, 0.072), 0.055, 0xd8284c)

    # Draw the wedged rusty screw JAM if present!
    if w.fault_type == "jam" and w.jam is not None and not w.jam.removed:
        jm = w.jam
        jiggle = math.sin(now * 48.0) * 2.5
        model("jam_debris", ox + jm.x, oy + GEAR_Y - 0.02, oz + jm.z, s=jm.s, ry=jm.ry + jiggle, color=0xffffff)


def draw_trays():
    # Left INCOMING tray: stack of broken pocket watches waiting to be grabbed!
    if g.tray_in is not None:
        tx, ty, tz = g.tray_in.x, g.tray_in.y, g.tray_in.z
        slots = [
            (-0.35, -0.58, 12),
            (0.32, -0.35, -18),
            (-0.28, 0.42, 24),
            (0.30, 0.62, -10),
            (0.0, 0.02, 5),
        ]
        for idx, sl in enumerate(slots):
            dx, dz, yaw = sl
            st = CASE_STYLES[(g.watch_num + idx) % len(CASE_STYLES)]
            bob = 0.0
            if g.state == "play" and g.phase == "need_grab" and idx == 4:
                bob = 0.14 + math.sin(t() * 10.0) * 0.08
            ly = ty + (0.20 if idx == 4 else 0.0) + bob
            model("watch_mini", tx + dx, ly, tz + dz, s=0.86, ry=yaw, color=st[1])

    # Right FIXED tray: stack of EVERY watch you repaired this shift!
    if g.tray_out is not None:
        tx, ty, tz = g.tray_out.x, g.tray_out.y, g.tray_out.z
        for idx, col in enumerate(g.fixed_colors):
            col_i = idx % 2
            row_i = (idx // 2) % 3
            layer = idx // 6
            dx = -0.38 + col_i * 0.76 + (layer * 0.06)
            dz = -0.72 + row_i * 0.72
            ly = ty + layer * 0.22
            model("watch_mini", tx + dx, ly, tz + dz, s=0.82, ry=(idx * 27) % 360, color=col)


def draw_loupe_vignette():
    # Crisp 2D brass circular jeweler's loupe aperture (smooth 2px scanlines!)
    if g.zoom < 0.05:
        return
    zf = smoothstep(g.zoom)
    r_inner = lerp(210.0, 92.0, zf)
    r_outer = r_inner + 9.0
    cx = 160.0
    cy = 120.0
    step = 2
    for y in range(0, 240, step):
        dy = (y + 1.0) - cy
        if abs(dy) >= r_outer:
            rect(0, y, 320, step, 0x0b0e16)
        else:
            dx_out = math.sqrt(max(0.0, r_outer * r_outer - dy * dy))
            x_lo = int(cx - dx_out)
            x_ro = int(cx + dx_out)
            if x_lo > 0:
                rect(0, y, x_lo, step, 0x0b0e16)
            if x_ro < 320:
                rect(x_ro, y, 320 - x_ro, step, 0x0b0e16)

            # Smooth vertical antique-brass shading across the bezel ring
            if dy < -52.0:
                rim_l, rim_r = 0xf4d274, 0xd8ae4e
            elif dy < -10.0:
                rim_l, rim_r = 0xe4ba58, 0xc2923c
            elif dy < 44.0:
                rim_l, rim_r = 0xc6943c, 0xa27428
            else:
                rim_l, rim_r = 0xa27428, 0x825a1c

            if abs(dy) >= r_inner:
                rect(max(0, x_lo), y, min(320, x_ro) - max(0, x_lo), step, rim_l)
            else:
                dx_in = math.sqrt(max(0.0, r_inner * r_inner - dy * dy))
                x_li = int(cx - dx_in)
                x_ri = int(cx + dx_in)
                rect(max(0, x_lo), y, max(1, x_li - max(0, x_lo)), step, rim_l)
                rect(x_ri, y, max(1, min(320, x_ro) - x_ri), step, rim_r)
                # Crisp dark machined inner bezel lip
                rect(x_li, y, 2, step, 0x241a10)
                rect(x_ri - 2, y, 2, step, 0x241a10)

    if zf > 0.55:
        # Center optical crosshair (your surgical click point while zoomed!)
        rect(152, 119, 6, 2, 0x80dcff)
        rect(163, 119, 6, 2, 0x80dcff)
        rect(159, 112, 2, 6, 0x80dcff)
        rect(159, 123, 2, 6, 0x80dcff)
        rect(159, 119, 2, 2, 0xffe066)
        # Subtle lens glint arc top-left
        rect(104, 54, 14, 2, 0x98e4ff)
        rect(98, 58, 8, 2, 0x98e4ff)
        text("LOUPE 2.5X", 125, 224, 0xf2ca62)


def draw_cursor_and_brackets():
    if g.state != "play":
        return

    # Neutral targeting brackets around whichever gear/jam is under your aim
    # (never reveals whether it is faulty — YOU decide by inspecting!)
    if g.phase == "inspect":
        target_pt = None
        if g.hovered_jam and g.watch.jam is not None:
            target_pt = world_to_screen(g.watch.jam.x, GEAR_Y + 0.08, g.watch.jam.z)
        elif g.hovered_gear is not None:
            target_pt = world_to_screen(g.hovered_gear.x, GEAR_Y + 0.08, g.hovered_gear.z)
        if target_pt is not None:
            bx = int(target_pt[0])
            by = int(target_pt[1])
            s = 14 if g.zoom > 0.4 else 8
            col = 0xfff0a0
            rect(bx - s, by - s, 4, 1, col)
            rect(bx - s, by - s, 1, 4, col)
            rect(bx + s - 3, by - s, 4, 1, col)
            rect(bx + s, by - s, 1, 4, col)
            rect(bx - s, by + s, 4, 1, col)
            rect(bx - s, by + s - 3, 1, 4, col)
            rect(bx + s - 3, by + s, 4, 1, col)
            rect(bx + s, by + s - 3, 1, 4, col)

    # Only draw floating cursor crosshair when NOT in full loupe lens (in loupe mode, center reticle is your aim!)
    if g.zoom <= 0.35 or g.phase != "inspect":
        cx = int(g.cur_x)
        cy = int(g.cur_y)
        rect(cx - 5, cy, 3, 1, 0xffffff)
        rect(cx + 3, cy, 3, 1, 0xffffff)
        rect(cx, cy - 5, 1, 3, 0xffffff)
        rect(cx, cy + 3, 1, 3, 0xffffff)
        rect(cx, cy, 1, 1, 0xffd040)


def draw_centered_text(s, y, col, shadow=True):
    x = 160 - len(s) * 7 // 2
    if shadow:
        text(s, x + 1, y + 1, 0x0a0c12)
    text(s, x, y, col)


def draw_hud():
    if g.state == "title":
        rect(38, 16, 244, 52, 0x10141e)
        rect(38, 16, 244, 2, 0xe8bc52)
        rect(38, 66, 244, 2, 0xe8bc52)
        draw_centered_text("W A T C H - I N G", 24, 0xffe066)
        draw_centered_text("30-SECOND WATCHMAKER RUSH", 44, 0xd8e2f0)

        rect(26, 152, 268, 74, 0x10141e)
        rect(26, 152, 268, 1, 0x6c7c98)
        draw_centered_text("CRACK WATCH  ->  ZOOM LOUPE  ->  FIX!", 160, 0x70f098)
        if HAS_MOUSE:
            draw_centered_text("L-CLICK: CRACK / FIX / GRAB NEXT", 177, 0xd8dce6)
            draw_centered_text("R-CLICK or WHEEL (or X): LOUPE ZOOM", 192, 0x8cd4f8)
        else:
            draw_centered_text("ARROWS/WASD: AIM   X/K: LOUPE ZOOM", 177, 0x8cd4f8)
            draw_centered_text("SPACE / Z: CRACK / FIX / GRAB NEXT", 192, 0xd8dce6)
        if int(t() * 2.5) % 2 == 0:
            draw_centered_text("CLICK OR PRESS SPACE TO START", 209, 0xffe066)
        if g.best_fixed > 0:
            draw_centered_text("BEST SHIFT: " + str(g.best_fixed) + " WATCHES", 76, 0xffe066)
        return

    if g.state == "play":
        # Top HUD bar: fixed count (left), 30s countdown timer (center), streak (right)
        rect(4, 4, 92, 22, 0x10141e)
        rect(4, 4, 92, 1, 0xc89a42)
        text("FIXED: " + str(g.fixed_count), 10, 9, 0xffe066)

        # Big 30-second countdown timer box
        urgent = g.time_left <= 5.0
        t_col = 0xff5a52 if (urgent and int(t() * 8.0) % 2 == 0) else (0xff8a70 if urgent else 0xffffff)
        rect(114, 3, 92, 24, 0x10141e)
        rect(114, 3, 92, 1, 0xff5a52 if urgent else 0xc89a42)
        secs = int(g.time_left)
        tenths = int((g.time_left - secs) * 10)
        t_str = ("0" if secs < 10 else "") + str(secs) + "." + str(tenths) + "s"
        draw_centered_text(t_str, 7, t_col)
        # Shrinking time bar inside timer box
        bar_w = int(84 * clamp(g.time_left / SHIFT_TIME, 0.0, 1.0))
        rect(118, 22, 84, 3, 0x262c3a)
        if bar_w > 0:
            rect(118, 22, bar_w, 3, 0xff524a if urgent else 0x58d888)

        # Right status box: watch name / streak
        rect(218, 4, 98, 22, 0x10141e)
        rect(218, 4, 98, 1, 0xc89a42)
        if g.streak >= 2:
            text("STREAK x" + str(g.streak), 224, 9, 0x70f098)
        else:
            text("WATCH #" + str(g.watch_num), 224, 9, 0xd8e2f0)

        # Phase-specific action prompt at bottom
        if g.phase == "closed":
            rect(56, 206, 208, 24, 0x10141e)
            rect(56, 206, 208, 1, 0xffe066)
            prompt = "CLICK WATCH TO CRACK OPEN!" if HAS_MOUSE else "SPACE / Z TO CRACK OPEN!"
            draw_centered_text(prompt, 212, 0xffe066)
        elif g.phase == "need_grab":
            rect(44, 204, 232, 26, 0x14261c)
            rect(44, 204, 232, 2, 0x70f098)
            prompt = "CLICK / SPACE: GRAB NEXT WATCH!" if HAS_MOUSE else "SPACE / Z: GRAB NEXT WATCH!"
            draw_centered_text(prompt, 211, 0x70f098)
        elif g.phase == "inspect" and g.zoom < 0.35:
            rect(6, 216, 222, 19, 0x10141e)
            text("FIND JAM OR BROKEN GEAR!", 12, 219, 0xd8e2f0)
            # Clickable LOUPE toggle pill on bottom right
            rect(238, 216, 76, 19, 0x2c425c)
            rect(238, 216, 76, 1, 0x8cd4f8)
            text("LOUPE [R]" if HAS_MOUSE else "LOUPE [X]", 244, 219, 0xffe066)
        elif g.phase == "inspect" and g.zoom >= 0.35:
            # Clickable EXIT LOUPE pill
            rect(238, 216, 76, 19, 0x463218)
            rect(238, 216, 76, 1, 0xffe066)
            text("OUT  [R]" if HAS_MOUSE else "OUT  [X]", 246, 219, 0xffe066)

        # Center popup feedback (JAM CLEARED / GEAR REPLACED / WRONG GEAR)
        pop_age = t() - g.pop_t
        if pop_age < g.pop_dur and g.pop_msg:
            rect(68, 34, 184, 32, 0x10141e)
            rect(68, 34, 184, 2, g.pop_col)
            draw_centered_text(g.pop_msg, 38, g.pop_col)
            draw_centered_text(g.pop_sub, 52, 0xd8dce6)
        return

    if g.state == "over":
        rect(36, 24, 248, 178, 0x10141e)
        rect(36, 24, 248, 2, 0xffe066)
        rect(36, 200, 248, 2, 0xffe066)
        draw_centered_text("TIME'S UP! SHIFT OVER", 34, 0xffe066)

        draw_centered_text("WATCHES FIXED: " + str(g.fixed_count), 60, 0x70f098)
        draw_centered_text("BEST RECORD: " + str(g.best_fixed), 78, 0xd8e2f0)

        total_clicks = g.fix_hits + g.wrong_clicks
        acc = int(round(100.0 * g.fix_hits / total_clicks)) if total_clicks > 0 else 100
        avg_s = (SHIFT_TIME / g.fixed_count) if g.fixed_count > 0 else 0.0
        avg_txt = (str(int(avg_s * 10) / 10.0) + "s") if g.fixed_count > 0 else "--"
        draw_centered_text("ACCURACY: " + str(acc) + "%   AVG: " + avg_txt, 102, 0x8cd4f8)
        draw_centered_text("BEST STREAK: " + str(g.best_streak) + "   MISSES: " + str(g.wrong_clicks), 118, 0xc0c8d8)

        if g.fixed_count >= 10:
            rank = "RANK: TIME LORD"
            rcol = 0xffe066
        elif g.fixed_count >= 7:
            rank = "RANK: MASTER HOROLOGIST"
            rcol = 0x70f098
        elif g.fixed_count >= 5:
            rank = "RANK: CLOCKSMITH"
            rcol = 0x8cd4f8
        elif g.fixed_count >= 3:
            rank = "RANK: WATCH TINKERER"
            rcol = 0xf4b266
        else:
            rank = "RANK: APPRENTICE"
            rcol = 0xd8dce6
        draw_centered_text(rank, 144, rcol)

        if t() - g.over_t > 0.55 and int(t() * 2.5) % 2 == 0:
            prompt = "CLICK OR SPACE FOR NEW SHIFT" if HAS_MOUSE else "PRESS SPACE FOR NEW SHIFT"
            draw_centered_text(prompt, 174, 0xffe066)


def _draw():
    cls(0x161a26)
    cam(g.cam_pos[0], g.cam_pos[1], g.cam_pos[2],
        g.cam_tgt[0], g.cam_tgt[1], g.cam_tgt[2], g.cam_fov)

    map_draw()
    # Warm watchmaker desk lamp lighting from top-left
    light(-0.42, -1.0, 0.28, ambient=0.46)

    # Desk props: green banker's lamp & watchmaker's trays
    if g.lamp is not None:
        model("lamp", g.lamp.x, g.lamp.y, g.lamp.z, s=1.0, ry=g.lamp.yaw)

    # Soft dark watchmaker's leather cushion ring in center of cutting mat
    cyl(0.0, WATCH_Y, 0.0, 1.85, 0.05, 0x26202a)
    cyl(0.0, WATCH_Y + 0.04, 0.0, 1.68, 0.03, 0x3a2a32)

    draw_trays()

    # Physical 3D Loupe resting on mat (lifts up smoothly when you zoom in!)
    if g.loupe_rest is not None and g.zoom < 0.85:
        lift = smoothstep(g.zoom) * 2.4
        model("loupe", g.loupe_rest.x, g.loupe_rest.y + lift, g.loupe_rest.z,
              s=0.95, ry=g.loupe_rest.yaw + g.zoom * 40.0)

    # Current active pocket watch on the bench (or flying in/out)
    if g.watch is not None and g.phase != "need_grab":
        w = g.watch
        ox, oy, oz = g.watch_x, g.watch_y, g.watch_z
        # Subtle rattle when closed & broken so it begs to be cracked open!
        if g.state == "play" and g.phase == "closed":
            ox += math.sin(t() * 34.0) * 0.018
        model("watch_case", ox, oy, oz, s=1.0, ry=0.0, color=w.case_col)

        # Draw interior gears whenever watch is open or opening/closing
        if g.lid_mode != "closed":
            draw_watch_interior(w, ox, oy, oz)

        # Hinged caseback lid
        if g.lid_mode == "closed":
            model("watch_lid", ox, oy, oz, s=1.0, ry=0.0, color=w.lid_col)
            # Pulsing crack highlight ring on the lid catch
            if g.state == "play" and int(t() * 5.0) % 2 == 0:
                cube(ox + 1.66, oy + 0.48, oz, 0.16, 0.06, 0.42, 0xffe870)
        elif g.lid_mode == "open":
            model("watch_lid", ox, oy, oz, s=1.0, ry=0.0, color=w.lid_col, anim="open", t=g.lid_t)
        elif g.lid_mode == "close":
            model("watch_lid", ox, oy, oz, s=1.0, ry=0.0, color=w.lid_col, anim="close", t=g.lid_t)

    # Precision watchmaker tweezers following your 3D aim point during play!
    if g.state == "play" and g.phase in ("closed", "inspect"):
        pinch_age = t() - g.pinch_t
        tz_y = (WATCH_Y + 0.54) if g.phase == "closed" else (GEAR_Y + 0.14)
        tz_s = 0.62 if g.zoom > 0.45 else 0.92
        if pinch_age < 0.16:
            model("tweezers", g.aim_wx, tz_y, g.aim_wz, s=tz_s, ry=0.0, anim="pinch", t=pinch_age)
        else:
            model("tweezers", g.aim_wx, tz_y, g.aim_wz, s=tz_s, ry=0.0)

    # 2D Loupe optical vignette + reticle + HUD
    draw_loupe_vignette()
    draw_cursor_and_brackets()

    # Screen flash border on fix / wrong click
    if g.flash > 0.02:
        t_b = int(3 + g.flash * 10)
        rect(0, 0, 320, t_b, g.flash_col)
        rect(0, 240 - t_b, 320, t_b, g.flash_col)
        rect(0, 0, t_b, 240, g.flash_col)
        rect(320 - t_b, 0, t_b, 240, g.flash_col)

    draw_hud()
