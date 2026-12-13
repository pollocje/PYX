# MECHANIC
import math
from pyx_ui import ui_verb_flash
from pyx_score import quick_score, fmt_detail

class Obj:
    pass

g = Obj()
g.best = 0

SECS = [
    ("FL WHEEL",   -1.25, 1.55),
    ("ENGINE",      0.00, 1.55),
    ("FR WHEEL",    1.25, 1.55),
    ("EXHAUST",    -0.95, 0.00),
    ("DRIVESHAFT",  0.00, 0.00),
    ("OIL PAN",     0.95, 0.00),
    ("RL BRAKES",  -1.25, -1.55),
    ("GAS TANK",    0.00, -1.55),
    ("TAILPIPE",    0.95, -1.55),
]

ISSUES = [
    [("CHICKEN IN TIRE", "REMOVED 1 ANGRY HEN"),
     ("PINK GUM WAD", "SCRAPED OFF MEGA-CHEW"),
     ("TINY TRICYCLE", "EVICTED TODDLER RIDE")],
    [("SPAGHETTI RADIATOR", "DRAINED AL DENTE PASTA"),
     ("SQUIRREL STASH", "RELOCATED 48 ACORNS"),
     ("TOASTER ENGINE", "UNPLUGGED BREAKFAST")],
    [("PIZZA IN CALIPER", "EXTRACTED PEPPERONI SLICE"),
     ("SOCK MONSTER NEST", "CLEARED LAUNDRY DAY"),
     ("BEEHIVE HUBCAP", "REHOMED BUZZY TENANTS")],
    [("CLOWN IN EXHAUST", "HONK-EJECTED BOZO"),
     ("RACCOON NAPPING", "WOKE TRASH PANDA"),
     ("SAXOPHONE MUFFLER", "REPLACED SMOOTH JAZZ")],
    [("MINT DENTAL FLOSS", "UNWOUND 40FT OF FLOSS"),
     ("SNAKE COIL", "REMOVED SLITHERY BELT"),
     ("JUMP ROPE TANGLE", "UNTANGLED RECESS GEAR")],
    [("RAINBOW FLUID", "FLUSHED DISCO COOLANT"),
     ("MAPLE SYRUP LEAK", "CAPPED PANCAKE DRIP"),
     ("SODA FOUNTAIN", "DE-FIZZED ROOT BEER")],
    [("BAGUETTE PADS", "SWAPPED CRUSTY LOAVES"),
     ("FLIP-FLOP PADS", "RETURNED BEACHWEAR"),
     ("CHEESE ROTOR", "REPLACED AGED CHEDDAR")],
    [("TINY DISCO BALL", "REMOVED 70S GROOVE"),
     ("GOLDFISH TANK", "RESCUED MR. BUBBLES"),
     ("PIGGY BANK AXLE", "CASHED OUT REAR END")],
    [("BANANA TAILPIPE", "UNPLUGGED CLASSIC GAG"),
     ("POTATO CANNON", "REMOVED BAKED SPUD"),
     ("PARTY HORN PIPE", "SILENCED KAZOO EXHAUST")],
]

CAR_COLORS = [0xd93838, 0x2d8fd5, 0xe2a829, 0x3eb368, 0x9b4dca, 0xe8682c]

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)

def lerp(a, b, f):
    return a + (b - a) * f

def hypot(a, b):
    return math.sqrt(a * a + b * b)

def norm3(x, y, z):
    m = math.sqrt(x * x + y * y + z * z)
    if m < 1e-6:
        return 0.0, 0.0, 1.0
    return x / m, y / m, z / m

def cross3(ax, ay, az, bx, by, bz):
    return ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx

def project(wx, wy, wz, cx, cy, cz, tx, ty, tz, fov):
    fx, fy, fz = norm3(tx - cx, ty - cy, tz - cz)
    rx, ry, rz = norm3(*cross3(fx, fy, fz, 0.0, 1.0, 0.0))
    ux, uy, uz = cross3(rx, ry, rz, fx, fy, fz)
    dx, dy, dz = wx - cx, wy - cy, wz - cz
    vx = dx * rx + dy * ry + dz * rz
    vy = dx * ux + dy * uy + dz * uz
    vz = dx * fx + dy * fy + dz * fz
    if vz <= 0.1:
        return -999.0, -999.0
    f = 1.0 / math.tan(fov * math.pi / 360.0)
    ndc_x = (vx / vz) * (f / (320.0 / 240.0))
    ndc_y = (vy / vz) * f
    return (ndc_x + 1.0) * 160.0, (1.0 - ndc_y) * 120.0

def ctext(s, y, col, small=False):
    cw = 4 if small else 7
    x = int(160 - len(s) * cw * 0.5)
    text(s, x + 1, y + 1, 0x060810, small=small)
    text(s, x, y, col, small=small)

def stext(s, x, y, col, small=False):
    text(s, x + 1, y + 1, 0x060810, small=small)
    text(s, x, y, col, small=small)

def pick_car():
    g.peek = -1
    g.sel = 4
    g.car_timer = 0.0
    g.car_wrong = 0
    g.flash_msg = ""
    g.flash_t = 0.0
    g.car_col = CAR_COLORS[int(rnd(len(CAR_COLORS))) % len(CAR_COLORS)]
    g.issue_sec = int(rnd(9)) % 9
    g.issue_var = int(rnd(3)) % 3
    g.cam_x, g.cam_y, g.cam_z = 0.0, -2.35, 0.75
    g.tgt_x, g.tgt_y, g.tgt_z = 0.0, 1.70, -0.10
    g.fov = 68.0

def start_run():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "inspect"
    g.submitted = False
    g.score = 0
    g.over_t = 0.0
    g.car_idx = 0
    g.total_time = 0.0
    g.wrong_total = 0
    g.fixes = []
    pick_car()
    sfx("click", 0.7)

def fmt1(v):
    t10 = int(v * 10.0)
    return str(t10 // 10) + "." + str(t10 % 10)

def end_run():
    g.state = "over"
    g.over_t = t()
    g.score = quick_score(g.score / 6000.0)
    if g.score > g.best:
        g.best = g.score
    if not g.submitted:
        g.submitted = True
        detail = fmt_detail(f"3/3 {fmt1(g.total_time)}S {g.wrong_total}M")
        challenge_submit(g.score, detail)

def _init():
    psx(1, 1)
    g.state = "title"
    g.verb_t = 0.0
    g.over_t = 0.0
    g.submitted = False
    g.score = 0
    g.car_idx = 0
    g.total_time = 0.0
    g.wrong_total = 0
    g.fixes = []
    g.peek = -1
    g.sel = 4
    g.hover = -1
    g.flash_msg = ""
    g.flash_t = 0.0
    g.cam_x, g.cam_y, g.cam_z = 0.0, -2.35, 0.75
    g.tgt_x, g.tgt_y, g.tgt_z = 0.0, 1.70, -0.10
    g.fov = 68.0
    g.cut_t = 0.0
    g.boom_played = False
    g.rev_played = False
    g.car_col = CAR_COLORS[0]
    g.issue_sec = 0
    g.issue_var = 0
    if challenge_mode():
        start_run()
        g.state = "verb"
        g.verb_t = 0.0

def get_cam_goal():
    if g.peek < 0:
        return 0.0, -2.35, 0.75, 0.0, 1.70, -0.10, 68.0
    _, ax, az = SECS[g.peek]
    return ax * 0.85, -0.10, az + 0.38, ax, 1.55, az - 0.05, 58.0

def fix_current():
    title, sub = ISSUES[g.issue_sec][g.issue_var]
    pts = max(150, int(1000 + max(0, 1000 - g.car_timer * 35.0) - g.car_wrong * 150))
    g.score += pts
    g.fixes.append(title)
    g.fix_title = title
    g.fix_sub = sub
    g.fix_pts = pts
    g.fix_t = 0.0
    g.state = "fix_msg"
    sfx("wrench", 0.9)

def trigger_wrong(msg):
    g.car_wrong += 1
    g.wrong_total += 1
    g.flash_msg = msg
    g.flash_t = 0.95
    sfx("wrong", 0.75)

def update_inspect(d):
    g.car_timer += d
    g.total_time += d
    if g.flash_t > 0:
        g.flash_t = max(0.0, g.flash_t - d)

    gx, gy, gz, tx, ty, tz, gfov = get_cam_goal()
    f = clamp(d * 10.0, 0.0, 1.0)
    g.cam_x = lerp(g.cam_x, gx, f)
    g.cam_y = lerp(g.cam_y, gy, f)
    g.cam_z = lerp(g.cam_z, gz, f)
    g.tgt_x = lerp(g.tgt_x, tx, f)
    g.tgt_y = lerp(g.tgt_y, ty, f)
    g.tgt_z = lerp(g.tgt_z, tz, f)
    g.fov = lerp(g.fov, gfov, f)

    mx, my = mouse_x(), mouse_y()

    if g.peek < 0:
        # Keyboard grid navigation + 1-9 shortcuts
        for i in range(9):
            if keyp(str(i + 1)):
                g.peek = i
                g.sel = i
                sfx("click", 0.65)
                return
        col = g.sel % 3
        row = g.sel // 3
        moved = False
        if btnp(0):
            col = (col - 1) % 3
            moved = True
        if btnp(1):
            col = (col + 1) % 3
            moved = True
        if btnp(2):
            row = (row - 1) % 3
            moved = True
        if btnp(3):
            row = (row + 1) % 3
            moved = True
        if moved:
            g.sel = row * 3 + col

        # Find closest projected section under mouse
        best_i = -1
        best_d = 46.0
        for i in range(9):
            _, ax, az = SECS[i]
            sx, sy = project(ax, 1.55, az, g.cam_x, g.cam_y, g.cam_z, g.tgt_x, g.tgt_y, g.tgt_z, g.fov)
            dist = hypot(mx - sx, my - sy)
            if dist < best_d:
                best_d = dist
                best_i = i
        g.hover = best_i
        if mouse_btnp(0) and g.hover >= 0:
            g.peek = g.hover
            g.sel = g.hover
            sfx("click", 0.65)
            return
        if btnp(4) or keyp("enter"):
            g.peek = g.sel
            sfx("click", 0.65)
            return
    else:
        # In peek mode
        back_hover = (mx >= 6 and mx <= 86 and my >= 210 and my <= 234)
        if mouse_btnp(1) or keyp("escape") or keyp("s") or keyp("down"):
            g.peek = -1
            sfx("click", 0.5)
            return
        if mouse_btnp(0) and back_hover:
            g.peek = -1
            sfx("click", 0.5)
            return

        _, ax, az = SECS[g.peek]
        sx, sy = project(ax, 1.48, az, g.cam_x, g.cam_y, g.cam_z, g.tgt_x, g.tgt_y, g.tgt_z, g.fov)
        near_obj = hypot(mx - sx, my - sy) < 62.0
        if mouse_btnp(0):
            if g.peek == g.issue_sec and near_obj:
                fix_current()
            elif g.peek == g.issue_sec:
                fix_current()
            else:
                trigger_wrong("LOOKS NORMAL!")
        elif btnp(4) or keyp("enter"):
            if g.peek == g.issue_sec:
                fix_current()
            else:
                trigger_wrong("LOOKS NORMAL!")

def update_cutscene(d):
    g.cut_t += d
    if g.cut_t > 0.6 and not g.rev_played:
        g.rev_played = True
        sfx("rev", 0.85)
    if g.cut_t > 3.7 and not g.boom_played:
        g.boom_played = True
        sfx("boom", 0.95)
    if g.cut_t > 4.9 or (g.cut_t > 1.4 and (btnp(4) or mouse_btnp(0) or keyp("space"))):
        g.car_idx += 1
        if g.car_idx >= 3:
            end_run()
        else:
            g.state = "inspect"
            pick_car()
            sfx("click", 0.6)

def _update():
    d = min(dt(), 0.05)
    if g.state == "title":
        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            start_run()
        return
    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "inspect"
        return
    if g.state == "inspect":
        update_inspect(d)
        return
    if g.state == "fix_msg":
        g.fix_t += d
        if g.fix_t >= 1.15 or (g.fix_t > 0.3 and (btnp(4) or mouse_btnp(0))):
            g.state = "cutscene"
            g.cut_t = 0.0
            g.rev_played = False
            g.boom_played = False
        return
    if g.state == "cutscene":
        update_cutscene(d)
        return
    if g.state == "over":
        if not challenge_mode() and (t() - g.over_t) > 0.55:
            if btnp(4) or mouse_btnp(0) or keyp("r") or keyp("space") or keyp("enter"):
                start_run()
        return

def draw_wheel(wx, wy, wz, col_tire=0x1b1e24, spin=0.0):
    tube(wx - 0.22, wy, wz, wx + 0.22, wy, wz, r=0.44, color=col_tire)
    tube(wx - 0.25, wy, wz, wx + 0.25, wy, wz, r=0.22, color=0x9aa4b2)
    sx = 0.0 if wx < 0 else -0.18
    if wx < 0:
        sx = 0.18
    tube(wx + sx - 0.05, wy, wz, wx + sx + 0.05, wy, wz, r=0.28, color=0xb4bcc8)
    # Rotating lug bar for spin visual
    ox = math.sin(spin) * 0.12
    oy = math.cos(spin) * 0.12
    tube(wx - 0.26, wy + ox, wz + oy, wx + 0.26, wy + ox, wz + oy, r=0.04, color=0x525a66)

def draw_issue(sec, var, ax, ay, az, tn):
    # Subtle animated bobbing/rotation for comic visibility
    bob = math.sin(tn * 5.0) * 0.04
    if sec == 0:
        if var == 0:
            # Chicken in tire
            sphere(ax, ay - 0.05 + bob, az, 0.22, 0xf8f6ee)
            sphere(ax, ay - 0.22 + bob, az + 0.16, 0.12, 0xf8f6ee)
            cube(ax, ay - 0.34 + bob, az + 0.18, 0.06, 0.09, 0.10, 0xe82828)
            cube(ax, ay - 0.22 + bob, az + 0.29, 0.07, 0.05, 0.09, 0xf59e0b)
            w = math.sin(tn * 14.0) * 0.08
            cube(ax - 0.20, ay - 0.04 + w, az, 0.10, 0.14, 0.20, 0xeae4d0)
            cube(ax + 0.20, ay - 0.04 - w, az, 0.10, 0.14, 0.20, 0xeae4d0)
        elif var == 1:
            # Pink gum wad
            for ox, oy, oz, rr in [(0,0,0,0.20), (-0.14,-0.08,0.08,0.14), (0.12,-0.10,-0.06,0.15), (0.04,-0.22,0.02,0.11)]:
                sphere(ax + ox, ay + oy + bob * 0.5, az + oz, rr, 0xff66b2)
            tube(ax, ay, az, ax + 0.15, ay - 0.32, az + 0.05, 0.04, 0xff85c2)
        else:
            # Tiny tricycle
            tube(ax - 0.18, ay - 0.08, az - 0.15, ax + 0.18, ay - 0.08, az + 0.15, 0.04, 0xe63232)
            tube(ax + 0.12, ay - 0.08, az + 0.12, ax + 0.12, ay - 0.34, az + 0.12, 0.03, 0xd8dce4)
            tube(ax + 0.02, ay - 0.34, az + 0.12, ax + 0.22, ay - 0.34, az + 0.12, 0.025, 0x22262e)
            for wx, wz in [(-0.18, -0.15), (-0.18, 0.05), (0.18, 0.15)]:
                sphere(ax + wx, ay - 0.02, az + wz, 0.11, 0x20242c)
    elif sec == 1:
        if var == 0:
            # Spaghetti in radiator
            for k in range(5):
                ang = tn * 2.0 + k * 1.2
                tube(ax - 0.22, ay - 0.05 + k * 0.03, az + math.sin(ang) * 0.14,
                     ax + 0.22, ay - 0.25 + k * 0.03, az + math.cos(ang) * 0.14, 0.03, 0xf7d046)
            sphere(ax - 0.08, ay - 0.18 + bob, az + 0.06, 0.10, 0x8b3a1e)
            sphere(ax + 0.12, ay - 0.14 - bob, az - 0.05, 0.10, 0x8b3a1e)
            sphere(ax, ay - 0.10, az, 0.14, 0xd92b2b)
        elif var == 1:
            # Squirrel acorn stash
            for ox, oz in [(-0.14,0.06), (0.08,0.10), (-0.04,-0.10), (0.16,-0.04), (0.02,0.02)]:
                sphere(ax + ox, ay - 0.08, az + oz, 0.08, 0xb87333)
                sphere(ax + ox, ay - 0.04, az + oz, 0.07, 0x5c3618)
            sphere(ax - 0.18, ay - 0.16 + bob, az, 0.14, 0x8c5832)
            tube(ax - 0.26, ay - 0.12, az - 0.05, ax - 0.34, ay - 0.32 + bob, az - 0.12, 0.08, 0xa0683c)
        else:
            # Toaster engine
            cube(ax, ay - 0.12, az, 0.36, 0.28, 0.24, 0xd0d8e0)
            pop = abs(math.sin(tn * 3.5)) * 0.14
            cube(ax - 0.07, ay - 0.28 - pop, az, 0.14, 0.16, 0.04, 0xd99b43)
            cube(ax + 0.07, ay - 0.28 - pop, az, 0.14, 0.16, 0.04, 0xc98732)
    elif sec == 2:
        if var == 0:
            # Pizza in caliper
            cube(ax, ay - 0.10 + bob, az, 0.34, 0.06, 0.34, 0xf2c14e, ry=0.4)
            cube(ax, ay - 0.10 + bob, az + 0.16, 0.36, 0.08, 0.08, 0xc87d32, ry=0.4)
            for ox, oz in [(-0.07,0.02), (0.08,-0.04), (0.0,-0.09)]:
                sphere(ax + ox, ay - 0.14 + bob, az + oz, 0.06, 0xd62828)
        elif var == 1:
            # Sock monster nest
            tube(ax - 0.22, ay - 0.05, az - 0.10, ax + 0.12, ay - 0.24 + bob, az + 0.14, 0.09, 0x38bdf8)
            tube(ax + 0.20, ay - 0.06, az - 0.12, ax - 0.08, ay - 0.22 - bob, az + 0.10, 0.09, 0xf43f5e)
            sphere(ax, ay - 0.20 + bob, az + 0.12, 0.06, 0xffffff)
            sphere(ax + 0.08, ay - 0.20 + bob, az + 0.14, 0.06, 0xffffff)
            sphere(ax, ay - 0.23 + bob, az + 0.16, 0.03, 0x111111)
            sphere(ax + 0.08, ay - 0.23 + bob, az + 0.18, 0.03, 0x111111)
        else:
            # Beehive hubcap
            for i in range(3):
                sphere(ax, ay - 0.06 - i * 0.10, az, 0.22 - i * 0.04, 0xf5b700 if i % 2 == 0 else 0xd99b00)
            for b in range(4):
                ba = tn * 6.0 + b * 1.57
                cube(ax + math.cos(ba) * 0.28, ay - 0.16 + math.sin(ba * 2) * 0.06, az + math.sin(ba) * 0.28, 0.06, 0.05, 0.08, 0xfacc15)
    elif sec == 3:
        if var == 0:
            # Clown in exhaust
            sphere(ax, ay - 0.16 + bob, az + 0.16, 0.18, 0xfce0c8)
            sphere(ax, ay - 0.16 + bob, az + 0.34, 0.08, 0xef233c)
            sphere(ax - 0.18, ay - 0.18 + bob, az + 0.10, 0.12, 0xff4d6d)
            sphere(ax + 0.18, ay - 0.18 + bob, az + 0.10, 0.12, 0x3a86ff)
            cube(ax - 0.10, ay - 0.22, az - 0.20, 0.12, 0.10, 0.26, 0xfacc15)
            cube(ax + 0.10, ay - 0.22, az - 0.20, 0.12, 0.10, 0.26, 0xfacc15)
        elif var == 1:
            # Raccoon napping
            sphere(ax, ay - 0.12 + bob * 0.5, az, 0.22, 0x6c757d)
            sphere(ax, ay - 0.14 + bob * 0.5, az + 0.20, 0.14, 0xadb5bd)
            cube(ax, ay - 0.15 + bob * 0.5, az + 0.27, 0.22, 0.07, 0.08, 0x161a1d)
            for t in range(4):
                sphere(ax - 0.10 - t * 0.08, ay - 0.14, az - 0.16 - t * 0.08, 0.08, 0x212529 if t % 2 == 0 else 0xadb5bd)
        else:
            # Saxophone muffler
            tube(ax, ay - 0.08, az - 0.15, ax, ay - 0.32, az + 0.10, 0.06, 0xfbbf24)
            tube(ax, ay - 0.32, az + 0.10, ax + 0.18, ay - 0.18, az + 0.24, 0.11, 0xf59e0b)
            sphere(ax + 0.18, ay - 0.16 + bob, az + 0.24, 0.13, 0xfde047)
    elif sec == 4:
        if var == 0:
            # Mint dental floss
            for k in range(6):
                zoff = -0.22 + k * 0.09
                tube(ax - 0.14, ay - 0.05, az + zoff, ax + 0.14, ay - 0.22, az + zoff + 0.04, 0.025, 0x5eead4)
            cube(ax + 0.20, ay - 0.26 + bob, az + 0.10, 0.16, 0.18, 0.10, 0xf0fdf4)
        elif var == 1:
            # Snake coil
            for k in range(8):
                ang = tn * 3.0 + k * 0.8
                sphere(ax + math.cos(ang) * 0.16, ay - 0.08 - k * 0.03, az - 0.20 + k * 0.06, 0.08, 0x22c55e if k % 2 == 0 else 0x16a34a)
            cube(ax, ay - 0.32, az + 0.28, 0.03, 0.02, 0.14, 0xef4444)
        else:
            # Jump rope tangle
            for k in range(5):
                ang = tn * 4.0 + k * 1.1
                tube(ax - 0.18, ay - 0.04, az + math.sin(ang) * 0.2, ax + 0.18, ay - 0.26, az + math.cos(ang) * 0.2, 0.03, 0xf472b6)
            tube(ax - 0.24, ay - 0.24 + bob, az + 0.18, ax - 0.24, ay - 0.42 + bob, az + 0.18, 0.045, 0xef4444)
            tube(ax + 0.24, ay - 0.24 - bob, az - 0.18, ax + 0.24, ay - 0.42 - bob, az - 0.18, 0.045, 0xef4444)
    elif sec == 5:
        if var == 0:
            # Rainbow party fluid
            cols = [0xff3b30, 0xff9500, 0xffcc00, 0x34c759, 0x00c7be, 0xaf52de]
            for i in range(6):
                drop = ((tn * 1.6 + i * 0.22) % 1.0) * 0.55
                sphere(ax + (i - 2.5) * 0.09, ay - 0.05 - drop, az + math.sin(i) * 0.08, 0.065, cols[i])
        elif var == 1:
            # Maple syrup leak
            cyl(ax, ay - 0.36, az, 0.14, 0.28, 0xb45309)
            cube(ax, ay - 0.38, az, 0.08, 0.08, 0.08, 0xef4444)
            drop = (tn * 1.2) % 1.0
            sphere(ax + 0.04, ay - 0.12 - drop * 0.4, az + 0.04, 0.07, 0xf59e0b)
        else:
            # Soda fountain
            cyl(ax, ay - 0.32, az, 0.14, 0.28, 0xe11d48)
            tube(ax + 0.04, ay - 0.32, az, ax + 0.12, ay - 0.46, az + 0.08, 0.025, 0xffffff)
            for b in range(5):
                ba = tn * 5.0 + b
                sphere(ax + math.cos(ba) * 0.12, ay - 0.10 - ((tn * 1.8 + b * 0.2) % 0.35), az + math.sin(ba) * 0.12, 0.06, 0x92400e)
    elif sec == 6:
        if var == 0:
            # Baguette brake pads
            tube(ax - 0.18, ay - 0.14 + bob, az - 0.28, ax - 0.18, ay - 0.14 + bob, az + 0.28, 0.09, 0xd99b43)
            tube(ax + 0.18, ay - 0.14 - bob, az - 0.28, ax + 0.18, ay - 0.14 - bob, az + 0.28, 0.09, 0xc8842c)
        elif var == 1:
            # Flip-flop pads
            cube(ax, ay - 0.16 + bob, az, 0.22, 0.06, 0.42, 0x14b8a6, ry=0.2)
            tube(ax - 0.08, ay - 0.20 + bob, az, ax, ay - 0.24 + bob, az + 0.14, 0.025, 0xf43f5e)
            tube(ax + 0.08, ay - 0.20 + bob, az, ax, ay - 0.24 + bob, az + 0.14, 0.025, 0xf43f5e)
        else:
            # Cheese wheel rotor
            tube(ax - 0.10, ay - 0.12, az, ax + 0.10, ay - 0.12, az, 0.34, 0xfbbf24)
            for ox, oz in [(-0.08,0.14), (0.06,-0.12), (0.12,0.08)]:
                sphere(ax + ox, ay - 0.12, az + oz, 0.07, 0xd97706)
    elif sec == 7:
        if var == 0:
            # Tiny disco ball
            sphere(ax, ay - 0.18 + bob, az, 0.24, 0xe2e8f0)
            cols = [0xff00aa, 0x00e5ff, 0xffe600, 0x76ff03]
            for i in range(4):
                a = tn * 4.5 + i * 1.57
                cube(ax + math.cos(a) * 0.34, ay - 0.18 + math.sin(a * 2) * 0.1, az + math.sin(a) * 0.34, 0.07, 0.07, 0.07, cols[i], ry=a)
        elif var == 1:
            # Goldfish bowl tank
            sphere(ax, ay - 0.16, az, 0.26, 0x38bdf8)
            fa = tn * 3.5
            sphere(ax + math.cos(fa) * 0.12, ay - 0.18, az + math.sin(fa) * 0.12, 0.07, 0xf97316)
            sphere(ax + math.cos(fa - 0.4) * 0.12, ay - 0.18, az + math.sin(fa - 0.4) * 0.12, 0.04, 0xfb923c)
        else:
            # Piggy bank axle
            sphere(ax, ay - 0.16 + bob, az, 0.24, 0xf472b6)
            tube(ax, ay - 0.16 + bob, az + 0.18, ax, ay - 0.16 + bob, az + 0.30, 0.09, 0xf9a8d4)
            cube(ax, ay - 0.39 + bob, az, 0.04, 0.04, 0.14, 0x111827)
            cube(ax - 0.12, ay - 0.34 + bob, az + 0.10, 0.07, 0.09, 0.05, 0xec4899)
            cube(ax + 0.12, ay - 0.34 + bob, az + 0.10, 0.07, 0.09, 0.05, 0xec4899)
    else:
        if var == 0:
            # Banana in tailpipe
            tube(ax, ay - 0.12, az - 0.05, ax + 0.05, ay - 0.22 + bob, az - 0.28, 0.09, 0xfacc15)
            tube(ax + 0.05, ay - 0.22 + bob, az - 0.28, ax + 0.14, ay - 0.14 + bob, az - 0.46, 0.07, 0xeab308)
        elif var == 1:
            # Potato cannon
            sphere(ax, ay - 0.12, az - 0.18, 0.18, 0xa16207)
            sphere(ax + 0.04, ay - 0.14, az - 0.30, 0.14, 0x854d0e)
            puff = ((tn * 1.4) % 1.0) * 0.3
            sphere(ax, ay - 0.16 - puff, az - 0.42 - puff, 0.08, 0xe5e7eb)
        else:
            # Party horn pipe
            tube(ax, ay - 0.12, az - 0.05, ax, ay - 0.16, az - 0.45 - abs(math.sin(tn * 6.0)) * 0.2, 0.08, 0xec4899)
            for i in range(4):
                a = tn * 5.0 + i * 1.5
                cube(ax + math.cos(a) * 0.20, ay - 0.16 + math.sin(a) * 0.20, az - 0.48, 0.06, 0.06, 0.02, 0x22d3ee if i % 2 == 0 else 0xfacc15)

def draw_car(cx, cy, cz, col, spin=0.0, pitch=0.0, show_issue=False):
    # Main upper body (moves with pitch/pos during cliff dive)
    sp = math.sin(pitch)
    cp = math.cos(pitch)
    pitch_deg = pitch * 57.2958
    # Underbody frame & floorpan
    cube(cx, cy + 0.22, cz, 2.2, 0.20, 4.0, 0x222630, rx=pitch_deg)
    cube(cx, cy + 0.65, cz, 2.35, 0.72, 4.2, col, rx=pitch_deg)
    # Cabin roof
    cube(cx, cy + 1.25 - sp * 0.3, cz - 0.25 * cp, 1.95, 0.58, 2.0, col, rx=pitch_deg)
    cube(cx, cy + 1.22 - sp * 0.3, cz + 0.76 * cp, 1.82, 0.44, 0.14, 0x67a8d6, rx=pitch_deg)
    # Headlights & taillights
    cube(cx - 0.78, cy + 0.65, cz + 2.11, 0.36, 0.22, 0.08, 0xfef08a, rx=pitch_deg)
    cube(cx + 0.78, cy + 0.65, cz + 2.11, 0.36, 0.22, 0.08, 0xfef08a, rx=pitch_deg)
    cube(cx - 0.78, cy + 0.65, cz - 2.11, 0.36, 0.20, 0.08, 0xef4444, rx=pitch_deg)
    cube(cx + 0.78, cy + 0.65, cz - 2.11, 0.36, 0.20, 0.08, 0xef4444, rx=pitch_deg)

    # Underbody mechanical parts
    uy = cy + 0.08
    # 4 wheels
    for wx, wz in [(-1.25, 1.55), (1.25, 1.55), (-1.25, -1.55), (1.25, -1.55)]:
        draw_wheel(cx + wx, uy, cz + wz, spin=spin)
    # Engine & radiator
    cube(cx, uy + 0.06, cz + 1.55, 0.95, 0.45, 0.75, 0x525a68)
    cube(cx, uy + 0.02, cz + 1.95, 1.05, 0.38, 0.12, 0x7c8594)
    # Left exhaust & muffler
    tube(cx - 0.85, uy, cz + 1.2, cx - 0.95, uy, cz - 1.6, 0.06, 0x7f8894)
    tube(cx - 0.95, uy, cz + 0.35, cx - 0.95, uy, cz - 0.35, 0.16, 0x9aa4b0)
    # Driveshaft & transmission
    tube(cx, uy + 0.04, cz + 1.1, cx, uy + 0.04, cz - 1.3, 0.09, 0x8b95a5)
    cube(cx, uy + 0.08, cz + 0.7, 0.55, 0.32, 0.65, 0x626b7a)
    # Oil pan
    cube(cx + 0.85, uy + 0.04, cz, 0.58, 0.24, 0.78, 0x3b4250)
    tube(cx + 0.75, uy, cz + 1.1, cx + 0.85, uy, cz - 0.8, 0.03, 0x64748b)
    # Gas tank & rear axle
    cube(cx, uy + 0.06, cz - 1.55, 1.10, 0.28, 0.72, 0x475569)
    tube(cx - 1.1, uy + 0.02, cz - 1.55, cx + 1.1, uy + 0.02, cz - 1.55, 0.08, 0x64748b)
    # Tailpipe
    tube(cx + 0.85, uy, cz - 0.8, cx + 0.95, uy, cz - 2.05, 0.08, 0x94a3b8)

    if show_issue:
        _, ax, az = SECS[g.issue_sec]
        draw_issue(g.issue_sec, g.issue_var, cx + ax, uy - 0.04, cz + az, t())

def draw_garage(hoist_y, bay_open=0.0):
    # Concrete floor
    plane(0.0, -0.5, -0.95, 13.0, 11.4, 0x454d5b, tex=True, uv=4)
    # Walls (ending cleanly at doorway z = 4.6 so exterior camera is never blocked)
    cube(-6.2, 2.5, -0.95, 0.4, 6.5, 11.1, 0x525b6b)
    cube(6.2, 2.5, -0.95, 0.4, 6.5, 11.1, 0x525b6b)
    cube(0.0, 2.5, -6.5, 12.8, 6.5, 0.4, 0x475060)
    # Overhead shop light bars
    cube(-2.2, 4.9, -1.0, 0.35, 0.12, 4.2, 0xf8fafc)
    cube(2.2, 4.9, -1.0, 0.35, 0.12, 4.2, 0xf8fafc)
    # Twin-post hydraulic hoist outside car width with swing arms
    for side in (-1.75, 1.75):
        cyl(side, -0.5, 0.0, 0.16, max(0.2, hoist_y + 0.6), 0xb91c1c)
        if hoist_y > 0.2:
            ix = side * 0.48
            tube(side, hoist_y + 0.05, 0.0, ix, hoist_y + 0.05, 1.05, 0.05, 0xdc2626)
            tube(side, hoist_y + 0.05, 0.0, ix, hoist_y + 0.05, -1.05, 0.05, 0xdc2626)
    # Garage bay doorway at z = 4.6
    cube(-4.2, 2.5, 4.6, 4.0, 6.0, 0.4, 0x525b6b)
    cube(4.2, 2.5, 4.6, 4.0, 6.0, 0.4, 0x525b6b)
    cube(0.0, 4.8, 4.6, 12.8, 1.8, 0.4, 0x525b6b)
    # Roll-up door
    door_y = 2.0 + bay_open * 3.1
    cube(0.0, door_y, 4.5, 4.2, 3.6, 0.16, 0x94a3b8)

def draw_flashlight_overlay(mx, my):
    # Coarse 16x12 tile darkness overlay around mouse flashlight
    tw, th = 20, 20
    for r in range(12):
        cy = r * th + 10
        for c in range(16):
            cx = c * tw + 10
            dist = hypot(cx - mx, cy - my)
            if dist < 40.0:
                continue
            elif dist < 56.0:
                col = 0x5004060c
            elif dist < 74.0:
                col = 0x9804060c
            else:
                col = 0xc804060c
            rect(c * tw, r * th, tw, th, col)

def draw_inspect_scene(tn):
    cls(0x06080e)
    fog(0x06080e, 5.0, 15.0)
    mx, my = mouse_x(), mouse_y()
    lx = (mx - 160.0) / 160.0
    lz = -(my - 120.0) / 120.0
    light(lx * 0.7, 0.85, lz * 0.7, 0.22)
    cam(g.cam_x, g.cam_y, g.cam_z, g.tgt_x, g.tgt_y, g.tgt_z, g.fov)

    draw_garage(1.45, bay_open=0.0)
    draw_car(0.0, 1.48, 0.0, g.car_col, spin=0.0, pitch=0.0, show_issue=True)

    draw_flashlight_overlay(mx, my)

    # Flashlight soft aim ring
    rect(int(mx) - 2, int(my) - 2, 4, 4, 0xfff3b0)

    # HUD & highlighted quadrants (no text names)
    if g.peek < 0:
        for i in range(9):
            _, ax, az = SECS[i]
            sx, sy = project(ax, 1.55, az, g.cam_x, g.cam_y, g.cam_z, g.tgt_x, g.tgt_y, g.tgt_z, g.fov)
            if sx < 0 or sx > 320:
                continue
            is_hi = (i == g.hover) or (g.hover < 0 and i == g.sel)
            bw, bh = 46, 30
            bx, by = int(sx - bw * 0.5), int(sy - bh * 0.5)
            if is_hi:
                # Bright highlighted quadrant with corner brackets
                rect(bx, by, bw, bh, 0x3cfacc15)
                bcol = 0xfffacc15
                rect(bx, by, bw, 2, bcol)
                rect(bx, by + bh - 2, bw, 2, bcol)
                rect(bx, by, 2, bh, bcol)
                rect(bx + bw - 2, by, 2, bh, bcol)
                # Crisp corner accent ticks
                rect(bx - 2, by - 2, 7, 2, 0xfffef08a)
                rect(bx - 2, by - 2, 2, 7, 0xfffef08a)
                rect(bx + bw - 5, by - 2, 7, 2, 0xfffef08a)
                rect(bx + bw, by - 2, 2, 7, 0xfffef08a)
                rect(bx - 2, by + bh, 7, 2, 0xfffef08a)
                rect(bx - 2, by + bh - 5, 2, 7, 0xfffef08a)
                rect(bx + bw - 5, by + bh, 7, 2, 0xfffef08a)
                rect(bx + bw, by + bh - 5, 2, 7, 0xfffef08a)
            else:
                # Subtle translucent quadrant outline
                rect(bx, by, bw, bh, 0x1864748b)
                ocol = 0x7094a3b8
                rect(bx, by, bw, 1, ocol)
                rect(bx, by + bh - 1, bw, 1, ocol)
                rect(bx, by, 1, bh, ocol)
                rect(bx + bw - 1, by, 1, bh, ocol)
    else:
        _, ax, az = SECS[g.peek]
        # Back button
        back_hi = (mx >= 6 and mx <= 86 and my >= 210 and my <= 234)
        rect(6, 210, 82, 22, 0xfacc15 if back_hi else 0x475569)
        rect(8, 212, 78, 18, 0x1e293b)
        stext("BACK [RMB/S]", 13, 217, 0xffffff, small=True)

        # Fix prompt (no compartment name label)
        if g.peek == g.issue_sec:
            sx, sy = project(ax, 1.48, az, g.cam_x, g.cam_y, g.cam_z, g.tgt_x, g.tgt_y, g.tgt_z, g.fov)
            if hypot(mx - sx, my - sy) < 62.0:
                ctext("CLICK TO FIX IT!", 215, 0x4ade80, small=False)
            else:
                ctext("SHINE LIGHT & CLICK ANOMALY", 218, 0x94a3b8, small=True)
        else:
            ctext("LOOKS NORMAL HERE", 218, 0x94a3b8, small=True)

    # Top bar
    rect(0, 0, 320, 18, 0xb00a0e18)
    stext(f"CAR {g.car_idx + 1}/3", 6, 5, 0xfacc15, small=True)
    stext(f"SCORE:{g.score}", 112, 5, 0xffffff, small=True)
    stext(f"TIME:{fmt1(g.car_timer)}s", 242, 5, 0x38bdf8, small=True)

    if g.peek < 0:
        rect(0, 226, 320, 14, 0xb00a0e18)
        ctext("MOUSE/1-9: PEEK COMPARTMENT - FIND THE WEIRD ISSUE", 229, 0xcbd5e1, small=True)

    if g.flash_t > 0:
        rect(70, 108, 180, 24, 0xd07f1d1d)
        ctext(g.flash_msg, 114, 0xfef2f2, small=False)

def draw_flaming_hell(tn):
    # Jagged volcanic cliff face with glowing magma fissures
    cube(0.0, -10.5, 7.0, 28.0, 20.0, 7.8, 0x26181c)
    cube(-9.5, -10.0, 9.5, 9.0, 19.0, 5.0, 0x1f1316, ry=14.0)
    cube(9.5, -10.0, 9.5, 9.0, 19.0, 5.0, 0x1f1316, ry=-14.0)
    # Glowing lava cracks running down cliff face
    for cx, cy_off, h in ((-4.2, -7.0, 11.0), (0.8, -9.5, 13.5), (4.6, -6.5, 10.0)):
        cube(cx, cy_off, 10.95, 0.35, h, 0.16, 0xff5500, rz=cx * 2.2)
        cube(cx, cy_off, 11.02, 0.14, h * 0.9, 0.12, 0xffcc22, rz=cx * 2.2)

    # Vast molten lava sea far below
    plane(0.0, -19.2, 26.0, 96.0, 70.0, 0xc82208, tex=False)
    # Glowing animated lava rivers / magma pools across the hell pit
    for i in range(6):
        lz = 13.5 + i * 5.2
        wave = math.sin(tn * 2.4 + i * 1.1) * 1.6
        cube(wave, -19.05, lz, 26.0 - i * 1.5, 0.18, 1.8, 0xff5e00)
        cube(-wave * 0.7, -18.95, lz + 0.4, 18.0 - i * 1.2, 0.14, 0.8, 0xffb703)

    # Jagged obsidian & brimstone spires rising out of the lava
    spires = [
        (-11.0, 16.5, 3.8, 10.5),
        (-5.8, 22.0, 3.0, 8.8),
        (6.4, 20.5, 3.4, 9.5),
        (11.8, 17.0, 4.2, 11.2),
        (-2.5, 29.5, 4.5, 12.5),
        (4.5, 31.0, 3.8, 10.8),
        (-13.5, 26.0, 5.0, 13.0),
        (14.0, 25.0, 4.8, 12.0),
    ]
    for sx, sz, sw, sh in spires:
        shape("cone", sx, -19.2 + sh * 0.5, sz, sw, sh, sw, 0x1c1115)
        # Molten glow collar at the base of each spire
        cyl(sx, -19.1, sz, sw * 0.58, 0.45, 0xff4d00)

    # Roaring layered flames across the hell pit
    flame_spots = [
        (-7.5, 15.0, 1.3), (-3.2, 16.8, 1.5), (0.5, 15.5, 1.7),
        (4.2, 16.2, 1.4), (8.2, 15.8, 1.2), (-5.5, 21.0, 1.6),
        (0.0, 21.5, 1.9), (5.5, 22.5, 1.5), (-1.8, 26.0, 1.8), (3.4, 25.5, 1.6),
    ]
    for idx, spot in enumerate(flame_spots):
        fx, fz, sc = spot
        flicker = 0.78 + 0.32 * math.sin(tn * 9.0 + idx * 1.7)
        sway = math.sin(tn * 6.5 + idx * 2.1) * 0.35
        fh = 3.8 * sc * flicker
        shape("cone", fx + sway * 0.4, -19.0 + fh * 0.5, fz, 1.8 * sc, fh, 1.8 * sc, 0xe82800)
        shape("cone", fx + sway * 0.7, -19.0 + fh * 0.42, fz, 1.2 * sc, fh * 0.78, 1.2 * sc, 0xff7b00)
        shape("cone", fx + sway, -19.0 + fh * 0.30, fz, 0.65 * sc, fh * 0.52, 0.65 * sc, 0xffe047)

    # Rising fiery embers drifting upward from the abyss past the cliff edge
    for i in range(18):
        prog = (tn * (0.28 + (i % 5) * 0.06) + i * 0.17) % 1.0
        ex = math.sin(i * 2.3 + tn * 1.4) * 9.5
        ey = lerp(-18.5, 3.5, prog)
        ez = 11.8 + (i % 6) * 2.4 + math.cos(tn * 2.0 + i) * 0.7
        ecol = 0xffe066 if (i % 3 == 0) else (0xff7b00 if (i % 3 == 1) else 0xff3b1f)
        cube(ex, ey, ez, 0.22, 0.22, 0.22, ecol, rx=tn * 90.0 + i * 20.0, ry=tn * 110.0)

def draw_cutscene(tn):
    ct = g.cut_t
    # Fiery hell-dusk sky & infernal underglow haze
    cls(0x4a1614)
    fog(0x6e2012, 24.0, 92.0)
    light(0.35, 0.90, 0.40, 0.58)

    # Hoist drop (0..0.85s), drive forward (0.85..2.9s), cliff fall (2.9..3.8s), boom (3.7+)
    hoist_y = clamp(1.45 * (1.0 - ct / 0.85), 0.0, 1.45)
    bay_open = clamp((ct - 0.15) / 0.70, 0.0, 1.0)
    car_z = 0.0
    car_y = hoist_y - 0.06
    pitch = 0.0
    spin = 0.0
    if ct > 0.85:
        drive_t = ct - 0.85
        car_z = drive_t * 6.0
        spin = drive_t * 14.0
        if car_z > 10.6:
            fall_t = (car_z - 10.6) / 6.0
            car_y = -0.06 - 0.5 * 22.0 * fall_t * fall_t
            pitch = clamp(fall_t * 1.45, 0.0, 1.35)

    # Smooth camera: starts inside brightly lit garage so lowered car is 100% visible,
    # then pulls out past the open bay doorway to watch the car plunge into flaming hell!
    if ct < 1.05:
        u = clamp(ct / 1.05, 0.0, 1.0)
        s = u * u * (3.0 - 2.0 * u)
        cam_x = lerp(3.4, 3.9, s)
        cam_y = lerp(2.1, 2.3, s)
        cam_z = lerp(3.6, 4.3, s)
        cam(cam_x, cam_y, cam_z, 0.0, car_y + 0.65, car_z, 62.0)
    else:
        u = clamp((ct - 1.05) / 1.45, 0.0, 1.0)
        s = u * u * (3.0 - 2.0 * u)
        cam_x = lerp(3.9, 8.2, s)
        cam_y = lerp(2.3, 4.6, s)
        cam_z = lerp(4.3, 13.6, s)
        look_y = max(-11.5, car_y + 0.5)
        look_z = clamp(car_z, 0.0, 17.5)
        cam(cam_x, cam_y, cam_z, 0.0, look_y, look_z, 62.0)

    draw_garage(hoist_y, bay_open=bay_open)

    # Outdoor road apron up to cliff edge (z = 4.6 .. 10.8)
    plane(0.0, -0.5, 7.7, 10.0, 6.2, 0x475569, tex=True, uv=2)
    # Flaming hell pit below the cliff!
    draw_flaming_hell(tn)
    # Scorched cliff warning sign
    cyl(2.2, -0.5, 10.2, 0.06, 1.4, 0x64748b)
    cube(2.2, 0.9, 10.2, 0.8, 0.8, 0.1, 0xfacc15, rz=45.0)

    if ct < 3.9:
        draw_car(0.0, car_y, car_z, g.car_col, spin=spin, pitch=pitch, show_issue=False)
    else:
        # Massive hellfire lava splash & fireball explosion!
        bt = ct - 3.9
        rad = clamp(0.8 + bt * 5.2, 0.8, 5.2)
        cols = [0xff2a00, 0xff7b00, 0xffe047, 0xfff5b8]
        # Rising lava geyser column
        shape("cone", 0.0, -18.5 + bt * 6.0, 16.0, 3.2 - bt * 0.8, 6.0 + bt * 9.0, 3.2 - bt * 0.8, 0xff5500)
        for i in range(12):
            a = i * 0.523 + bt * 2.4
            sphere(math.cos(a) * rad * 0.75, -16.0 + bt * 4.5 + math.sin(i * 1.3) * 1.4, 16.0 + math.sin(a) * rad * 0.75,
                   max(0.35, 1.9 - bt * 0.95), cols[i % 4])

    rect(0, 0, 320, 22, 0xa00f172a)
    if ct < 2.6:
        ctext("ALL FIXED! READY FOR PICKUP!", 5, 0x4ade80, small=False)
    elif ct < 3.8:
        ctext("WATCH OUT FOR THAT--", 5, 0xfacc15, small=False)
    else:
        ctext("CUSTOMER SATISFIED! NEXT CAR!", 5, 0xf97316, small=False)

def _draw():
    tn = t()
    if g.state == "title":
        cls(0x06080e)
        fog(0x06080e, 5.0, 15.0)
        sweep_x = math.sin(tn * 1.6) * 0.7
        sweep_z = math.cos(tn * 1.1) * 0.5
        light(sweep_x, 0.85, sweep_z, 0.24)
        cam(0.0, -2.3, 0.8, 0.0, 1.65, -0.1, 66.0)
        draw_garage(1.45, bay_open=0.0)
        draw_car(0.0, 1.48, 0.0, 0xd93838, spin=0.0, pitch=0.0, show_issue=False)
        fx = 160.0 + math.sin(tn * 1.6) * 85.0
        fy = 120.0 + math.cos(tn * 1.1) * 45.0
        draw_flashlight_overlay(fx, fy)
        rect(0, 18, 320, 52, 0xc0090d16)
        ctext("MECHANIC", 26, 0xfacc15, small=False)
        ctext("INSPECT UNDER THE HOIST. FIX THE GAG.", 46, 0x38bdf8, small=True)
        ctext("SEND THE CUSTOMER STRAIGHT OFF A CLIFF!", 56, 0xf87171, small=True)
        rect(30, 166, 260, 56, 0xc8090d16)
        ctext("MOUSE: AIM LIGHT & CLICK TO PEEK / FIX", 174, 0xe2e8f0, small=True)
        ctext("1-9 / WASD: SELECT   -   RMB / S: BACK", 186, 0x94a3b8, small=True)
        if g.best > 0:
            ctext(f"BEST SCORE: {g.best}", 198, 0x4ade80, small=True)
        if int(tn * 2.5) % 2 == 0:
            ctext("CLICK OR PRESS SPACE TO START", 210, 0xfacc15, small=False)
        return

    if g.state == "verb":
        cls(0x06080e)
        fog(0x06080e, 5.0, 15.0)
        light(0.0, 0.85, 0.5, 0.35)
        cam(g.cam_x, g.cam_y, g.cam_z, g.tgt_x, g.tgt_y, g.tgt_z, g.fov)
        draw_garage(1.45, bay_open=0.0)
        draw_car(0.0, 1.48, 0.0, g.car_col, spin=0.0, pitch=0.0, show_issue=True)
        ui_verb_flash("FIX IT!", "FIND THE WEIRD ISSUE UNDER EACH CAR", g.verb_t / 0.9)
        return

    if g.state == "inspect":
        draw_inspect_scene(tn)
        return

    if g.state == "fix_msg":
        draw_inspect_scene(tn)
        rect(28, 72, 264, 92, 0xe80f172a)
        rect(30, 74, 260, 88, 0xe81e293b)
        ctext("FIXED!", 82, 0x4ade80, small=False)
        ctext(g.fix_title, 100, 0xfacc15, small=False)
        ctext(g.fix_sub, 120, 0xe2e8f0, small=True)
        ctext(f"+{g.fix_pts} PTS", 138, 0x38bdf8, small=False)
        return

    if g.state == "cutscene":
        draw_cutscene(tn)
        return

    if g.state == "over":
        cls(0x0c1322)
        rect(24, 18, 272, 182, 0xe0162033)
        ctext("SHIFT COMPLETE!", 28, 0xfacc15, small=False)
        ctext(f"FINAL SCORE: {g.score}", 52, 0x4ade80, small=False)
        ctext(f"BEST: {g.best}   TIME: {fmt1(g.total_time)}s   MISSES: {g.wrong_total}", 72, 0x94a3b8, small=True)
        ctext("TODAY'S ABSURD REPAIRS:", 94, 0x38bdf8, small=True)
        for i in range(len(g.fixes)):
            ctext(f"CAR {i+1}: {g.fixes[i]}", 110 + i * 16, 0xf8fafc, small=True)
        if not challenge_mode() and int(tn * 2.5) % 2 == 0:
            ctext("SPACE / R / CLICK TO PLAY AGAIN", 178, 0xfacc15, small=False)
