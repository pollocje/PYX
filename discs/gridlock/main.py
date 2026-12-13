# GRIDLOCK
# City traffic light controller — by dingle!
#   ARROWS / WASD:  Select an intersection (2x2 downtown grid)
#   SPACE / Z:      Flip its traffic light (E/W <-> N/S)
#   Sync green waves, escort ambulances & buses, don't back up 5 cars off-screen!
import math
from pyx_ui import ui_verb_flash
from pyx_score import endurance_score, fmt_detail

SCREEN_W = 320
SCREEN_H = 240

# 2x2 Downtown Grid (2 Avenues x 2 Streets = 4 tightly coupled intersections)
COLS = [-5.2, 5.2]
ROWS = [-4.2, 4.2]
COL_NAMES = ["1ST AVE", "2ND AVE"]
ROW_NAMES = ["NORTH ST", "MAIN ST"]

ROAD_HALF = 1.40
LANE_OFF = 0.68
STOP_DIST = 1.62
EXIT_DIST = 1.45

# Visible screen-edge bounds for the 8 entry approaches
EDGE_WEST = -13.2
EDGE_EAST = 13.2
EDGE_NORTH = -11.4
EDGE_SOUTH = 10.2
EXIT_LEN = 7.5

# Directions
DIR_E = 0   # +X
DIR_W = 1   # -X
DIR_S = 2   # +Z
DIR_N = 3   # -Z

DIR_DX = (1.0, -1.0, 0.0, 0.0)
DIR_DZ = (0.0, 0.0, 1.0, -1.0)
DIR_YAW = (90.0, -90.0, 180.0, 0.0)
DIR_AXIS = (0, 0, 1, 1)  # 0 = E/W, 1 = N/S
DIR_RIGHT = (DIR_S, DIR_N, DIR_W, DIR_E)
DIR_LEFT = (DIR_N, DIR_S, DIR_E, DIR_W)
DIR_OPP = (DIR_W, DIR_E, DIR_N, DIR_S)

# Gameplay rules
MAX_OFFSCREEN = 5
YELLOW_TIME = 0.32
GRIDLOCK_GRACE = 0.35

# Vehicle specs: (model, half_len, max_speed, accel, use_tint)
CAR_COLORS = [
    0xe24a42,  # cherry red
    0x448ce0,  # cobalt blue
    0x48b88a,  # mint teal
    0xee8a38,  # tangerine
    0xdce2ec,  # pearl white
    0x9b6ed8,  # city lavender
    0x56a8d8,  # sky blue
    0xd85c7e,  # berry
]

VEH_SPECS = {
    "sedan":     ("car_sedan",     0.68, 5.20, 7.4, True),
    "taxi":      ("car_taxi",      0.69, 5.65, 8.2, False),
    "coupe":     ("car_coupe",     0.66, 6.10, 9.0, True),
    "van":       ("car_van",       0.84, 4.40, 5.6, False),
    "bus":       ("car_bus",       1.12, 3.80, 3.9, False),
    "ambulance": ("car_ambulance", 0.85, 6.50, 10.0, False),
}

# Snappy arcade escalation curve (reaches NIGHTFALL at 1:15):
# (start_time, name, sky_hex, fog_hex, ambient, light_dir, headlights, base_spawn_rate, turn_chance)
PHASES = [
    (0.0,  "MORNING",   0x6ea0d4, 0x7cb0e0, 0.50, (-0.35, -1.0, -0.30), False, 1.35, 0.22),
    (14.0, "MIDDAY",    0x78b2e2, 0x8cc0ea, 0.54, (-0.20, -1.0, -0.25), False, 1.75, 0.28),
    (32.0, "BUS HOUR",  0xd49a68, 0xdca474, 0.46, (-0.55, -0.85, -0.35), False, 2.20, 0.32),
    (52.0, "RUSH HOUR", 0xc86a4c, 0xba5e4a, 0.40, (-0.70, -0.68, -0.40), True,  2.65, 0.36),
    (75.0, "NIGHTFALL", 0x1a223c, 0x1c2644, 0.32, (-0.30, -0.90, -0.30), True,  3.15, 0.38),
]

CAM_POS = (0.0, 22.8, 11.0)
CAM_TGT = (0.0, 0.0, 0.55)
CAM_FOV = 46.0


def clamp(v, lo, hi):
    if v < lo:
        return lo
    if v > hi:
        return hi
    return v


def lerp(a, b, f):
    return a + (b - a) * f


def mix_hex(c1, c2, f):
    f = clamp(f, 0.0, 1.0)
    r1, g1, b1 = (c1 >> 16) & 255, (c1 >> 8) & 255, c1 & 255
    r2, g2, b2 = (c2 >> 16) & 255, (c2 >> 8) & 255, c2 & 255
    r = int(r1 + (r2 - r1) * f)
    gr = int(g1 + (g2 - g1) * f)
    b = int(b1 + (b2 - b1) * f)
    return (r << 16) | (gr << 8) | b


def rnd_int(n):
    i = int(rnd(n))
    if i >= n:
        i = n - 1
    if i < 0:
        i = 0
    return i


def rnd_choice(seq):
    return seq[rnd_int(len(seq))]


def fmt_time(sec):
    s = int(sec)
    if s < 0:
        s = 0
    m = s // 60
    r = s % 60
    ms = str(m) if m >= 10 else "0" + str(m)
    rs = str(r) if r >= 10 else "0" + str(r)
    return ms + ":" + rs


class Obj:
    pass


g = Obj()
g.best_time = 0.0
g.best_cleared = 0
g.trees = []


class Intersection:
    def __init__(self, col, row):
        self.col = col
        self.row = row
        self.x = COLS[col]
        self.z = ROWS[row]
        # 0 = EW green / NS red, 1 = NS green / EW red
        self.axis = (col + row) % 2
        self.yellow = 0.0
        self.flash = 0.0
        self.occ_axis = -1
        self.occ_count = 0
        self.occ_dirs = {}

    def flip(self, play_fx=True):
        if play_fx and self.yellow > 0.0:
            # Don't eat mid-amber switch; just let amber finish cleanly
            return False
        self.axis = 1 - self.axis
        self.yellow = YELLOW_TIME
        self.flash = 0.32
        if play_fx:
            sfx("switch", 0.72)
            burst("switch_spark", self.x, 1.45, self.z, s=0.9)
        return True


class Segment:
    def __init__(self, sid, direction, x0, z0, x1, z1, from_inter, to_inter, is_entry=False, is_exit=False, label=""):
        self.id = sid
        self.dir = direction
        self.axis = DIR_AXIS[direction]
        self.dx = DIR_DX[direction]
        self.dz = DIR_DZ[direction]
        self.yaw = DIR_YAW[direction]
        self.x0 = x0
        self.z0 = z0
        self.x1 = x1
        self.z1 = z1
        self.length = abs(x1 - x0) + abs(z1 - z0)
        self.from_inter = from_inter
        self.to_inter = to_inter
        self.is_entry = is_entry
        self.is_exit = is_exit
        self.label = label
        self.offscreen = []
        self.grace_timer = 0.0
        self.warn_cd = 0.0
        self.tide_boost = 0.0
        self.last_overflow = 0

    def pos_at(self, s):
        return (self.x0 + self.dx * s, self.z0 + self.dz * s)


class Car:
    def __init__(self, cid, kind, color, seg):
        self.id = cid
        self.kind = kind
        spec = VEH_SPECS[kind]
        self.model = spec[0]
        self.half_len = spec[1]
        self.max_speed = spec[2] * (0.95 + rnd(0.10))
        self.accel = spec[3]
        self.color = color

        self.state = 0  # 0 = lane, 1 = crossing/turning intersection
        self.seg = seg
        self.s = self.half_len + 0.05
        self.speed = self.max_speed * 0.78
        self.braking = False
        self.ever_stopped = False

        self.x, self.z = seg.pos_at(self.s)
        self.yaw = seg.yaw

        # Planned turn at seg.to_inter: -1 left, 0 straight, +1 right
        self.next_turn = 0
        self.choose_turn()

        # Intersection curve fields
        self.inter = None
        self.to_seg = None
        self.p0 = (0.0, 0.0)
        self.p1 = (0.0, 0.0)
        self.p2 = (0.0, 0.0)
        self.curve_len = 3.0
        self.curve_u = 0.0
        self.cross_axis = 0
        self.cross_dir = 0

        # Personality / polish
        self.wait_time = 0.0
        self.honk_cd = 1.6 + rnd(2.4)
        self.exhaust_cd = 0.5 + rnd(0.8)
        self.bob_phase = rnd(6.28)
        self.removed = False

    def choose_turn(self):
        if self.seg.to_inter is None or self.kind == "ambulance":
            self.next_turn = 0
            return
        tc = g.cur_turn_chance
        if self.kind == "bus":
            tc *= 0.45
        elif self.kind == "van":
            tc *= 0.75
        r = rnd(1.0)
        if r < tc * 0.68:
            self.next_turn = 1   # right turn
        elif r < tc:
            self.next_turn = -1  # left turn
        else:
            self.next_turn = 0   # straight


def build_network():
    g.inters = [[Intersection(c, r) for c in range(2)] for r in range(2)]
    g.segments = []
    g.entries = []
    g.out_map = {}  # (col, row, dir) -> Segment

    def add_seg(d, x0, z0, x1, z1, fi, ti, is_entry=False, is_exit=False, label=""):
        seg = Segment(len(g.segments), d, x0, z0, x1, z1, fi, ti, is_entry, is_exit, label)
        g.segments.append(seg)
        if fi is not None:
            g.out_map[(fi.col, fi.row, d)] = seg
        if is_entry:
            g.entries.append(seg)
        return seg

    # Eastbound & Westbound along each of the 2 streets
    for r in range(2):
        rz = ROWS[r]
        rname = ROW_NAMES[r]
        # Eastbound (+X, lane z = rz + LANE_OFF)
        ze = rz + LANE_OFF
        add_seg(DIR_E, EDGE_WEST, ze, COLS[0] - STOP_DIST, ze, None, g.inters[r][0],
                is_entry=True, label=rname + " (W)")
        add_seg(DIR_E, COLS[0] + EXIT_DIST, ze, COLS[1] - STOP_DIST, ze, g.inters[r][0], g.inters[r][1])
        add_seg(DIR_E, COLS[1] + EXIT_DIST, ze, COLS[1] + EXIT_DIST + EXIT_LEN, ze, g.inters[r][1], None, is_exit=True)

        # Westbound (-X, lane z = rz - LANE_OFF)
        zw = rz - LANE_OFF
        add_seg(DIR_W, EDGE_EAST, zw, COLS[1] + STOP_DIST, zw, None, g.inters[r][1],
                is_entry=True, label=rname + " (E)")
        add_seg(DIR_W, COLS[1] - EXIT_DIST, zw, COLS[0] + STOP_DIST, zw, g.inters[r][1], g.inters[r][0])
        add_seg(DIR_W, COLS[0] - EXIT_DIST, zw, COLS[0] - EXIT_DIST - EXIT_LEN, zw, g.inters[r][0], None, is_exit=True)

    # Southbound & Northbound along each of the 2 avenues
    for c in range(2):
        cx = COLS[c]
        cname = COL_NAMES[c]
        # Southbound (+Z, lane x = cx - LANE_OFF)
        xs = cx - LANE_OFF
        add_seg(DIR_S, xs, EDGE_NORTH, xs, ROWS[0] - STOP_DIST, None, g.inters[0][c],
                is_entry=True, label=cname + " (N)")
        add_seg(DIR_S, xs, ROWS[0] + EXIT_DIST, xs, ROWS[1] - STOP_DIST, g.inters[0][c], g.inters[1][c])
        add_seg(DIR_S, xs, ROWS[1] + EXIT_DIST, xs, ROWS[1] + EXIT_DIST + EXIT_LEN, g.inters[1][c], None, is_exit=True)

        # Northbound (-Z, lane x = cx + LANE_OFF)
        xn = cx + LANE_OFF
        add_seg(DIR_N, xn, EDGE_SOUTH, xn, ROWS[1] + STOP_DIST, None, g.inters[1][c],
                is_entry=True, label=cname + " (S)")
        add_seg(DIR_N, xn, ROWS[1] - EXIT_DIST, xn, ROWS[0] + STOP_DIST, g.inters[1][c], g.inters[0][c])
        add_seg(DIR_N, xn, ROWS[0] - EXIT_DIST, xn, ROWS[0] - EXIT_DIST - EXIT_LEN, g.inters[0][c], None, is_exit=True)


def reset_game(mode="play"):
    if mode in ("play", "verb") and challenge_mode():
        seed_rnd(challenge_seed())
    clear_fx()
    build_network()
    g.mode = mode  # "title", "play", "gameover"
    g.sim_time = 0.0
    g.cleared = 0
    g.flow_streak = 0
    g.cars = []
    g.next_car_id = 1
    g.sel_col = 0
    g.sel_row = 0
    g.cursor_x = COLS[0]
    g.cursor_z = ROWS[0]
    g.cursor_pulse = 0.0

    g.phase_idx = 0
    g.cur_turn_chance = PHASES[0][8]
    g.spawn_acc = 0.0
    g.horn_global_cd = 0.0
    g.warn_global_cd = 0.0

    # Tidal flow & convoy system (gives the city readable ebb & flow!)
    g.tide_timer = 8.0
    g.active_tide_segs = []
    g.platoon_seg = None
    g.platoon_left = 0

    # Express Ambulance system (proactive green-wave reward!)
    g.amb_timer = 10.0

    # Banners (phase shifts / express bonuses)
    g.banner_text = ""
    g.banner_col = 0xfff4a8
    g.banner_border = 0xffd040
    g.banner_t = 0.0

    # Game over state
    g.fail_seg = None
    g.fail_time = 0.0
    g.new_best = False

    # Camera state
    g.cam_pos = [CAM_POS[0], CAM_POS[1], CAM_POS[2]]
    g.cam_tgt = [CAM_TGT[0], CAM_TGT[1], CAM_TGT[2]]
    g.cam_fov = CAM_FOV
    g.shake = 0.0

    # AI auto-flipper for live title screen demo
    g.demo_flip_t = 2.4

    # Seed a lively opening flow so traffic is moving immediately
    for i in range(6):
        seg = g.entries[rnd_int(len(g.entries))]
        kind, col = pick_vehicle(0.0)
        if seg_entry_free(seg, VEH_SPECS[kind][1]):
            c = Car(g.next_car_id, kind, col, seg)
            g.next_car_id += 1
            c.s = clamp(1.0 + rnd(seg.length - 2.2), c.half_len + 0.2, seg.length - c.half_len - 0.5)
            c.x, c.z = seg.pos_at(c.s)
            g.cars.append(c)


def show_banner(msg, txt_col=0xfff4a8, border_col=0xffd040, dur=2.2):
    g.banner_text = msg
    g.banner_col = txt_col
    g.banner_border = border_col
    g.banner_t = dur


def pick_vehicle(sim_time):
    r = rnd(1.0)
    if sim_time >= 28.0 and r < 0.13:
        return ("bus", 0xffffff)
    if sim_time >= 12.0 and r < 0.28:
        return ("van", 0xffffff)
    if r < 0.46:
        return ("taxi", 0xffffff)
    if r < 0.62:
        return ("coupe", rnd_choice(CAR_COLORS))
    return ("sedan", rnd_choice(CAR_COLORS))


def seg_entry_free(seg, half_len, margin=0.45):
    need = half_len * 2.0 + margin
    for c in g.cars:
        if c.state == 0 and c.seg is seg:
            if (c.s - c.half_len) < need:
                return False
        elif c.state == 1 and c.to_seg is seg:
            if c.curve_u > 0.65:
                return False
    return True


def seg_space_for_turn(seg, half_len):
    need = half_len * 2.0 + 0.28
    for c in g.cars:
        if c.state == 0 and c.seg is seg:
            if (c.s - c.half_len) < need:
                return False
        elif c.state == 1 and c.to_seg is seg:
            return False
    return True


def get_phase_blend(sim_t):
    idx = 0
    for i in range(len(PHASES)):
        if sim_t >= PHASES[i][0]:
            idx = i
    p0 = PHASES[idx]
    if idx + 1 < len(PHASES):
        p1 = PHASES[idx + 1]
        span = p1[0] - p0[0]
        blend = clamp((sim_t - (p1[0] - 8.0)) / 8.0, 0.0, 1.0)
        sky = mix_hex(p0[2], p1[2], blend)
        fg = mix_hex(p0[3], p1[3], blend)
        amb = lerp(p0[4], p1[4], blend)
        ld = (
            lerp(p0[5][0], p1[5][0], blend),
            lerp(p0[5][1], p1[5][1], blend),
            lerp(p0[5][2], p1[5][2], blend),
        )
        hl = p0[6] or (blend > 0.45 and p1[6])
        rate = lerp(p0[7], p1[7], clamp((sim_t - p0[0]) / max(span, 1.0), 0.0, 1.0))
        tc = lerp(p0[8], p1[8], clamp((sim_t - p0[0]) / max(span, 1.0), 0.0, 1.0))
        return idx, p0[1], sky, fg, amb, ld, hl, rate, tc
    # Fast endless ramp after NIGHTFALL
    extra = (sim_t - p0[0]) / 30.0
    rate = p0[7] + extra * 0.42
    return idx, p0[1], p0[2], p0[3], p0[4], p0[5], p0[6], rate, p0[8]


def shift_tide():
    # Shift city commuter tide so 2 corridors flow heavy while others breathe!
    for s in g.active_tide_segs:
        s.tide_boost = 0.0
    g.active_tide_segs = []

    ew = [s for s in g.entries if s.axis == 0]
    ns = [s for s in g.entries if s.axis == 1]
    mode = rnd_int(3)
    if mode == 0:
        # Cross-town diagonal tide (1 E/W + 1 N/S)
        s1 = rnd_choice(ew)
        s2 = rnd_choice(ns)
        s1.tide_boost = 1.7
        s2.tide_boost = 1.7
        g.active_tide_segs = [s1, s2]
    elif mode == 1:
        # East-West express commute tide
        for s in ew:
            s.tide_boost = 1.15
        g.active_tide_segs = list(ew)
    else:
        # North-South avenue commute tide
        for s in ns:
            s.tide_boost = 1.15
        g.active_tide_segs = list(ns)


def spawn_ambulance():
    # Pick a relatively clear entry lane so the player can spot & green-wave it!
    cands = [s for s in g.entries if len(s.offscreen) == 0 and seg_entry_free(s, 0.85, 0.45)]
    if not cands:
        return False
    seg = rnd_choice(cands)
    car = Car(g.next_car_id, "ambulance", 0xffffff, seg)
    g.next_car_id += 1
    g.cars.append(car)
    sfx("siren", 0.50)
    show_banner("AMBULANCE! CLEAR A GREEN WAVE!", 0xffffff, 0xff4048, 2.2)
    return True


def spawn_traffic(d, spawn_rate):
    # Natural city breathing rhythm
    wave = 1.0 + 0.16 * math.sin(g.sim_time * 0.30)
    g.spawn_acc += d * spawn_rate * wave

    if g.mode == "play":
        g.tide_timer -= d
        if g.tide_timer <= 0.0:
            shift_tide()
            g.tide_timer = 9.0 + rnd(3.5)

        g.amb_timer -= d
        if g.amb_timer <= 0.0:
            if spawn_ambulance():
                g.amb_timer = 15.0 + rnd(5.0)
            else:
                g.amb_timer = 3.0

    while g.spawn_acc >= 1.0:
        g.spawn_acc -= 1.0

        # Occasional 2-car convoys so green-wave syncing pays off
        if g.mode == "play" and g.platoon_left > 0 and g.platoon_seg is not None:
            chosen = g.platoon_seg
            g.platoon_left -= 1
        else:
            total_w = 0.0
            weights = []
            for seg in g.entries:
                w = 1.0 + seg.tide_boost
                if g.mode == "title" and len(seg.offscreen) >= 2:
                    w = 0.1
                # Slight fairness damper if one lane is already at 4/5 so spikes feel earned
                if len(seg.offscreen) >= 4:
                    w *= 0.65
                weights.append(w)
                total_w += w
            pick = rnd(total_w)
            chosen = g.entries[0]
            acc = 0.0
            for i in range(len(g.entries)):
                acc += weights[i]
                if pick <= acc:
                    chosen = g.entries[i]
                    break
            if g.mode == "play" and rnd(1.0) < 0.30:
                g.platoon_seg = chosen
                g.platoon_left = 1

        kind, col = pick_vehicle(g.sim_time)
        half_len = VEH_SPECS[kind][1]
        if len(chosen.offscreen) == 0 and seg_entry_free(chosen, half_len, 0.35):
            car = Car(g.next_car_id, kind, col, chosen)
            g.next_car_id += 1
            g.cars.append(car)
        else:
            if g.mode == "play":
                chosen.offscreen.append((kind, col))
            elif len(chosen.offscreen) < 2:
                chosen.offscreen.append((kind, col))

    # Roll queued off-screen cars onto screen immediately as space clears
    for seg in g.entries:
        if len(seg.offscreen) > 0:
            nxt_kind, nxt_col = seg.offscreen[0]
            if seg_entry_free(seg, VEH_SPECS[nxt_kind][1], 0.35):
                seg.offscreen.pop(0)
                car = Car(g.next_car_id, nxt_kind, nxt_col, seg)
                g.next_car_id += 1
                car.speed = car.max_speed * 0.50
                g.cars.append(car)


def update_intersections(d):
    for r in range(2):
        for c in range(2):
            inter = g.inters[r][c]
            if inter.yellow > 0.0:
                inter.yellow = max(0.0, inter.yellow - d)
            if inter.flash > 0.0:
                inter.flash = max(0.0, inter.flash - d)
            inter.occ_axis = -1
            inter.occ_count = 0
            inter.occ_dirs = {}

    for car in g.cars:
        if car.state == 1 and car.inter is not None:
            inter = car.inter
            inter.occ_axis = car.cross_axis
            inter.occ_count += 1
            inter.occ_dirs[car.cross_dir] = inter.occ_dirs.get(car.cross_dir, 0) + 1


def can_enter_inter(car, inter):
    if inter.yellow > 0.0:
        return False
    if inter.axis != car.seg.axis:
        return False
    if inter.occ_axis != -1 and inter.occ_axis != car.seg.axis:
        return False

    d0 = car.seg.dir
    if car.next_turn == 1:
        d2 = DIR_RIGHT[d0]
    elif car.next_turn == -1:
        d2 = DIR_LEFT[d0]
    else:
        d2 = d0

    to_seg = g.out_map.get((inter.col, inter.row, d2))
    if to_seg is None:
        return False

    if not seg_space_for_turn(to_seg, car.half_len):
        return False

    # Left turn yields briefly if an opposing car is inside or entering the box
    if car.next_turn == -1:
        opp = DIR_OPP[d0]
        if inter.occ_dirs.get(opp, 0) > 0:
            return False
        for other in g.cars:
            if other.state == 0 and other.seg.to_inter is inter and other.seg.dir == opp:
                if (other.seg.length - other.s) < 2.2 and other.speed > 0.5:
                    return False

    if car.next_turn == 0:
        opp = DIR_OPP[d0]
        for other in g.cars:
            if other.state == 1 and other.inter is inter and other.cross_dir == opp and other.next_turn == -1:
                return False

    for other in g.cars:
        if other.state == 1 and other.inter is inter and other.to_seg is to_seg:
            if other.curve_u < 0.45:
                return False

    return True


def begin_crossing(car, inter):
    d0 = car.seg.dir
    if car.next_turn == 1:
        d2 = DIR_RIGHT[d0]
    elif car.next_turn == -1:
        d2 = DIR_LEFT[d0]
    else:
        d2 = d0

    to_seg = g.out_map[(inter.col, inter.row, d2)]
    p0 = (car.x, car.z)
    p2 = (to_seg.x0 + to_seg.dx * (car.half_len * 0.4), to_seg.z0 + to_seg.dz * (car.half_len * 0.4))

    if d0 == d2:
        p1 = ((p0[0] + p2[0]) * 0.5, (p0[1] + p2[1]) * 0.5)
        clen = math.sqrt((p2[0] - p0[0]) ** 2 + (p2[1] - p0[1]) ** 2)
    else:
        if car.seg.axis == 0:
            p1 = (p2[0], p0[1])
        else:
            p1 = (p0[0], p2[1])
        l1 = math.sqrt((p1[0] - p0[0]) ** 2 + (p1[1] - p0[1]) ** 2)
        l2 = math.sqrt((p2[0] - p1[0]) ** 2 + (p2[1] - p1[1]) ** 2)
        chord = math.sqrt((p2[0] - p0[0]) ** 2 + (p2[1] - p0[1]) ** 2)
        clen = (chord + l1 + l2) * 0.5

    # Reward nonstop green-wave crossings!
    if g.mode == "play":
        if car.speed > car.max_speed * 0.60:
            g.flow_streak += 1
        else:
            g.flow_streak = 0

    car.state = 1
    car.inter = inter
    car.to_seg = to_seg
    car.p0 = p0
    car.p1 = p1
    car.p2 = p2
    car.curve_len = max(1.2, clen)
    car.curve_u = 0.0
    car.cross_axis = car.seg.axis
    car.cross_dir = d0
    inter.occ_axis = car.cross_axis
    inter.occ_count += 1
    inter.occ_dirs[d0] = inter.occ_dirs.get(d0, 0) + 1


def update_cars(d):
    seg_cars = {}
    for car in g.cars:
        if car.state == 0:
            sid = car.seg.id
            if sid not in seg_cars:
                seg_cars[sid] = []
            seg_cars[sid].append(car)

    for sid in seg_cars:
        seg_cars[sid].sort(key=lambda c: c.s)

    for car in g.cars:
        if car.state == 0:
            seg = car.seg
            lst = seg_cars.get(seg.id, [])
            limit_s = seg.length + 5.0
            has_ahead = False
            for other in lst:
                if other.s > car.s:
                    gap = other.s - other.half_len - car.half_len - 0.34
                    if gap < limit_s:
                        limit_s = gap
                        has_ahead = True
                    break

            must_stop_light = False
            stop_s = seg.length - car.half_len
            if seg.to_inter is not None:
                if not can_enter_inter(car, seg.to_inter):
                    if stop_s < limit_s:
                        limit_s = stop_s
                        must_stop_light = True

            dist_avail = limit_s - car.s
            if dist_avail <= 0.05:
                target_spd = 0.0
            elif dist_avail < 1.8:
                target_spd = car.max_speed * clamp(dist_avail / 1.8, 0.0, 1.0)
            else:
                target_spd = car.max_speed

            if car.next_turn != 0 and seg.to_inter is not None and (seg.length - car.s) < 2.2:
                target_spd = min(target_spd, car.max_speed * 0.76)

            if car.speed < target_spd:
                car.speed = min(target_spd, car.speed + car.accel * d)
                car.braking = False
            else:
                car.speed = max(target_spd, car.speed - 18.0 * d)
                car.braking = (car.speed < 0.8 or target_spd < car.speed - 0.25)

            car.s += car.speed * d
            if car.s > limit_s:
                car.s = limit_s
                if must_stop_light or has_ahead:
                    car.speed = 0.0
                    car.braking = True

            car.x, car.z = seg.pos_at(car.s)
            car.yaw = seg.yaw

            if car.speed < 0.20:
                car.ever_stopped = True
                car.wait_time += d
                car.exhaust_cd -= d
                if car.exhaust_cd <= 0.0:
                    car.exhaust_cd = 0.85 + rnd(0.85)
                    ex = car.x - seg.dx * (car.half_len + 0.15)
                    ez = car.z - seg.dz * (car.half_len + 0.15)
                    burst("exhaust", ex, 0.22, ez, s=0.45)

                if car.wait_time > 4.0:
                    car.honk_cd -= d
                    if car.honk_cd <= 0.0:
                        car.honk_cd = 3.2 + rnd(3.2)
                        if g.mode == "play" and g.horn_global_cd <= 0.0:
                            g.horn_global_cd = 1.15
                            if car.kind == "ambulance":
                                sfx("siren", 0.38)
                            elif car.kind in ("bus", "van"):
                                sfx("horn2", 0.34)
                            else:
                                sfx("horn1", 0.30)
                            burst("honk_puff", car.x, 0.95, car.z, s=0.65)
            else:
                car.wait_time = max(0.0, car.wait_time - d * 2.0)

            if seg.to_inter is not None:
                if car.s >= stop_s - 0.06 and can_enter_inter(car, seg.to_inter):
                    begin_crossing(car, seg.to_inter)
            elif seg.is_exit:
                if car.s >= seg.length:
                    car.removed = True
                    if g.mode == "play":
                        if car.kind == "ambulance" and not car.ever_stopped:
                            g.cleared += 5
                            sfx("bonus", 0.78)
                            show_banner("EXPRESS AMBULANCE! +5 CARS!", 0x70ff98, 0x38ff70, 2.2)
                        else:
                            g.cleared += 1
        else:
            turn_spd = car.max_speed * (0.78 if car.next_turn != 0 else 1.0)
            car.speed = min(turn_spd, car.speed + car.accel * d)
            car.braking = False
            car.wait_time = 0.0
            car.curve_u += (car.speed * d) / car.curve_len
            u = clamp(car.curve_u, 0.0, 1.0)
            om = 1.0 - u
            p0, p1, p2 = car.p0, car.p1, car.p2
            car.x = om * om * p0[0] + 2.0 * om * u * p1[0] + u * u * p2[0]
            car.z = om * om * p0[1] + 2.0 * om * u * p1[1] + u * u * p2[1]
            tx = 2.0 * om * (p1[0] - p0[0]) + 2.0 * u * (p2[0] - p1[0])
            tz = 2.0 * om * (p1[1] - p0[1]) + 2.0 * u * (p2[1] - p1[1])
            if abs(tx) + abs(tz) > 1e-4:
                car.yaw = math.degrees(math.atan2(tx, -tz))

            if car.curve_u >= 1.0:
                car.state = 0
                car.seg = car.to_seg
                car.s = car.half_len * 0.4
                car.inter = None
                car.to_seg = None
                car.x, car.z = car.seg.pos_at(car.s)
                car.yaw = car.seg.yaw
                car.choose_turn()

    g.cars = [c for c in g.cars if not c.removed]


def check_gridlock(d):
    if g.mode != "play":
        return

    for seg in g.entries:
        ov = len(seg.offscreen)
        if ov >= 3 and ov > seg.last_overflow and g.warn_global_cd <= 0.0:
            sfx("warn", 0.55 if ov >= 4 else 0.36)
            g.warn_global_cd = 0.70
        seg.last_overflow = ov

        if ov >= 4:
            seg.warn_cd -= d
            if seg.warn_cd <= 0.0:
                seg.warn_cd = 1.05
                if g.warn_global_cd <= 0.0:
                    sfx("warn", 0.55)
                    g.warn_global_cd = 0.60

        if ov >= MAX_OFFSCREEN:
            seg.grace_timer += d
            if seg.grace_timer >= GRIDLOCK_GRACE:
                trigger_gameover(seg)
                return
        else:
            seg.grace_timer = max(0.0, seg.grace_timer - d * 2.0)


def trigger_gameover(seg):
    g.mode = "gameover"
    g.fail_seg = seg
    g.fail_time = 0.0
    g.shake = 0.65
    music(None)
    sfx("gameover", 0.85)
    g.new_best = False
    if g.sim_time > g.best_time:
        g.best_time = g.sim_time
        g.new_best = True
    if g.cleared > g.best_cleared:
        g.best_cleared = g.cleared
    if challenge_mode():
        raw = g.sim_time * 12.0 + g.cleared * 8.0
        sc = endurance_score(raw, 5200)
        mins = int(g.sim_time) // 60
        secs = int(g.sim_time) % 60
        detail = fmt_detail(str(mins) + ":" + ("0" + str(secs) if secs < 10 else str(secs)) + " " + str(g.cleared) + "C")
        challenge_submit(sc, detail)


def update_demo_ai(d):
    g.demo_flip_t -= d
    if g.demo_flip_t <= 0.0:
        g.demo_flip_t = 2.2 + rnd(1.3)
        r = rnd_int(2)
        c = rnd_int(2)
        g.inters[r][c].flip(play_fx=False)


def _init():
    g.trees = map_things("tree")
    g.verb_t = 0.0
    if challenge_mode():
        reset_game("verb")
        music("city_bgm", 0.34)
    else:
        reset_game("title")


def _update():
    d = min(dt(), 0.05)
    g.cursor_pulse += d
    if g.horn_global_cd > 0.0:
        g.horn_global_cd -= d
    if g.warn_global_cd > 0.0:
        g.warn_global_cd -= d
    if g.banner_t > 0.0:
        g.banner_t -= d
    if g.shake > 0.0:
        g.shake = max(0.0, g.shake - d * 1.6)

    if g.mode == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.mode = "play"
        return

    if g.mode == "title":
        g.sim_time += d
        update_demo_ai(d)
        update_intersections(d)
        spawn_traffic(d, 0.85)
        update_cars(d)
        ang = math.sin(t() * 0.22) * 0.22
        g.cam_pos[0] = math.sin(ang) * 12.0
        g.cam_pos[1] = 21.5 + math.sin(t() * 0.35) * 0.7
        g.cam_pos[2] = 11.4 + math.cos(ang) * 1.2
        g.cam_tgt[0] = 0.0
        g.cam_tgt[1] = 0.0
        g.cam_tgt[2] = 0.4
        g.cam_fov = 46.0
        if btnp(4) or keyp("enter"):
            sfx("switch", 0.85)
            reset_game("play")
            music("city_bgm", 0.34)
        return

    if g.mode == "gameover":
        g.fail_time += d
        if g.fail_seg is not None:
            tx = clamp(g.fail_seg.x0 * 0.38, -4.5, 4.5)
            tz = clamp(g.fail_seg.z0 * 0.38, -3.2, 3.2)
            g.cam_pos[0] = lerp(g.cam_pos[0], tx, d * 2.5)
            g.cam_pos[1] = lerp(g.cam_pos[1], 18.0, d * 2.2)
            g.cam_pos[2] = lerp(g.cam_pos[2], tz + 9.2, d * 2.5)
            g.cam_tgt[0] = lerp(g.cam_tgt[0], tx, d * 2.5)
            g.cam_tgt[2] = lerp(g.cam_tgt[2], tz, d * 2.5)
        if not challenge_mode() and g.fail_time > 0.75 and (btnp(4) or keyp("enter")):
            sfx("switch", 0.85)
            reset_game("play")
            music("city_bgm", 0.34)
        return

    # --- PLAYING MODE ---
    g.sim_time += d

    # Instant 2x2 intersection selection
    moved = False
    if btnp(0) and g.sel_col > 0:
        g.sel_col = 0
        moved = True
    if btnp(1) and g.sel_col < 1:
        g.sel_col = 1
        moved = True
    if btnp(2) and g.sel_row > 0:
        g.sel_row = 0
        moved = True
    if btnp(3) and g.sel_row < 1:
        g.sel_row = 1
        moved = True
    if moved:
        sfx("cursor", 0.55)

    if btnp(4):
        g.inters[g.sel_row][g.sel_col].flip(play_fx=True)

    g.cursor_x = lerp(g.cursor_x, COLS[g.sel_col], min(1.0, d * 24.0))
    g.cursor_z = lerp(g.cursor_z, ROWS[g.sel_row], min(1.0, d * 24.0))

    # Subtle camera lean toward selected intersection
    g.cam_pos[0] = lerp(g.cam_pos[0], CAM_POS[0] + COLS[g.sel_col] * 0.06, d * 4.5)
    g.cam_pos[1] = lerp(g.cam_pos[1], CAM_POS[1], d * 4.5)
    g.cam_pos[2] = lerp(g.cam_pos[2], CAM_POS[2] + ROWS[g.sel_row] * 0.05, d * 4.5)
    g.cam_tgt[0] = lerp(g.cam_tgt[0], CAM_TGT[0] + COLS[g.sel_col] * 0.04, d * 4.5)
    g.cam_tgt[2] = lerp(g.cam_tgt[2], CAM_TGT[2] + ROWS[g.sel_row] * 0.04, d * 4.5)

    # Phase progression
    pidx, pname, sky, fg, amb, ld, hl, spawn_rate, tc = get_phase_blend(g.sim_time)
    if pidx > g.phase_idx:
        g.phase_idx = pidx
        show_banner(pname + " BEGINS!", 0xfff4a8, 0xffa838, 2.6)
        sfx("surge", 0.62)
    g.cur_turn_chance = tc

    update_intersections(d)
    spawn_traffic(d, spawn_rate)
    update_cars(d)
    check_gridlock(d)


# ---------- 3D -> 2D Screen Projection ----------

def project_world(wx, wy, wz):
    cx, cy, cz = g.cam_pos[0], g.cam_pos[1], g.cam_pos[2]
    tx, ty, tz = g.cam_tgt[0], g.cam_tgt[1], g.cam_tgt[2]
    fx, fy, fz = tx - cx, ty - cy, tz - cz
    fl = math.sqrt(fx * fx + fy * fy + fz * fz)
    if fl < 1e-5:
        return None
    fx /= fl
    fy /= fl
    fz /= fl
    rx, ry, rz = -fz, 0.0, fx
    rl = math.sqrt(rx * rx + rz * rz)
    if rl < 1e-5:
        rx, rz = 1.0, 0.0
    else:
        rx /= rl
        rz /= rl
    ux = ry * fz - rz * fy
    uy = rz * fx - rx * fz
    uz = rx * fy - ry * fx

    vx, vy, vz = wx - cx, wy - cy, wz - cz
    depth = vx * fx + vy * fy + vz * fz
    if depth <= 0.1:
        return None
    px = vx * rx + vy * ry + vz * rz
    py = vx * ux + vy * uy + vz * uz
    f = 1.0 / math.tan(math.radians(g.cam_fov) * 0.5)
    aspect = float(SCREEN_W) / float(SCREEN_H)
    ndc_x = (px * f / aspect) / depth
    ndc_y = (py * f) / depth
    sx = (ndc_x * 0.5 + 0.5) * SCREEN_W
    sy = (0.5 - ndc_y * 0.5) * SCREEN_H
    return (sx, sy)


# ---------- 3D Rendering ----------

def draw_road_markings():
    y = 0.055
    yel = 0xe8be38
    wht = 0xdce0ea

    # Double yellow centerlines along E/W streets
    for r in range(2):
        rz = ROWS[r]
        spans = [(-20.0, COLS[0] - 1.75), (COLS[0] + 1.75, COLS[1] - 1.75), (COLS[1] + 1.75, 20.0)]
        for x0, x1 in spans:
            xm = (x0 + x1) * 0.5
            w = x1 - x0
            cube(xm, y, rz - 0.08, w, 0.04, 0.08, yel)
            cube(xm, y, rz + 0.08, w, 0.04, 0.08, yel)

    # Double yellow centerlines along N/S avenues
    for c in range(2):
        cx = COLS[c]
        spans = [(-17.0, ROWS[0] - 1.75), (ROWS[0] + 1.75, ROWS[1] - 1.75), (ROWS[1] + 1.75, 16.0)]
        for z0, z1 in spans:
            zm = (z0 + z1) * 0.5
            d = z1 - z0
            cube(cx - 0.08, y, zm, 0.08, 0.04, d, yel)
            cube(cx + 0.08, y, zm, 0.08, 0.04, d, yel)

    # Crosswalks around each of the 4 intersections
    for r in range(2):
        rz = ROWS[r]
        for c in range(2):
            cx = COLS[c]
            cube(cx, 0.03, rz, 2.75, 0.03, 2.75, 0x363a46)
            for k in (-0.95, -0.48, 0.0, 0.48, 0.95):
                cube(cx - 1.50, y, rz + k, 0.34, 0.04, 0.22, wht)
                cube(cx + 1.50, y, rz + k, 0.34, 0.04, 0.22, wht)
                cube(cx + k, y, rz - 1.50, 0.22, 0.04, 0.34, wht)
                cube(cx + k, y, rz + 1.50, 0.22, 0.04, 0.34, wht)


def draw_traffic_lights():
    green_col = 0x38ff70
    red_col = 0xff3038
    yel_col = 0xffcc28
    pole_col = 0x2c303c

    for r in range(2):
        for c in range(2):
            inter = g.inters[r][c]
            ix, iz = inter.x, inter.z
            is_sel = (g.mode == "play" and r == g.sel_row and c == g.sel_col)

            if inter.yellow > 0.0:
                ew_c = yel_col if inter.axis == 1 else red_col
                ns_c = yel_col if inter.axis == 0 else red_col
            else:
                ew_c = green_col if inter.axis == 0 else red_col
                ns_c = green_col if inter.axis == 1 else red_col

            bar_h = 0.075
            cube(ix - 1.74, bar_h, iz + LANE_OFF, 0.26, 0.06, 1.20, ew_c)
            cube(ix + 1.74, bar_h, iz - LANE_OFF, 0.26, 0.06, 1.20, ew_c)
            cube(ix - LANE_OFF, bar_h, iz - 1.74, 1.20, 0.06, 0.26, ns_c)
            cube(ix + LANE_OFF, bar_h, iz + 1.74, 1.20, 0.06, 0.26, ns_c)

            corners = (
                (ix - 1.58, iz - 1.58, ns_c),
                (ix + 1.58, iz + 1.58, ns_c),
                (ix + 1.58, iz - 1.58, ew_c),
                (ix - 1.58, iz + 1.58, ew_c),
            )
            for px, pz, lc in corners:
                cyl(px, 0.0, pz, 0.10, 1.42, pole_col)
                cube(px, 1.48, pz, 0.42, 0.42, 0.42, 0x1a1e28)
                lamp_s = 0.34 if not is_sel else 0.40
                if inter.flash > 0.0:
                    lamp_s += 0.09
                cube(px, 1.54, pz, lamp_s, lamp_s, lamp_s, lc)

            # Center overhead flow bar
            if inter.yellow <= 0.0:
                if inter.axis == 0:
                    cube(ix, 1.80, iz, 1.35, 0.14, 0.34, 0x1a1e28)
                    cube(ix, 1.88, iz, 1.24, 0.12, 0.22, green_col)
                else:
                    cube(ix, 1.80, iz, 0.34, 0.14, 1.35, 0x1a1e28)
                    cube(ix, 1.88, iz, 0.22, 0.12, 1.24, green_col)
            else:
                cube(ix, 1.82, iz, 0.68, 0.16, 0.68, 0x1a1e28)
                cube(ix, 1.90, iz, 0.56, 0.14, 0.56, yel_col)


def draw_selection_cursor():
    if g.mode != "play":
        return
    cx = g.cursor_x
    cz = g.cursor_z
    pulse = 0.5 + 0.5 * math.sin(g.cursor_pulse * 8.0)
    col = mix_hex(0xffe030, 0xffffff, pulse)
    rad = 2.26 + pulse * 0.14
    arm = 1.05
    th = 0.24
    y = 0.28 + pulse * 0.08

    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            bx = cx + sx * rad
            bz = cz + sz * rad
            cube(bx - sx * (arm * 0.5), y, bz, arm, 0.14, th, col)
            cube(bx, y, bz - sz * (arm * 0.5), th, 0.14, arm, col)
            cube(bx, 0.72 + pulse * 0.22, bz, 0.22, 1.25, 0.22, col)


def draw_edge_danger_3d():
    blink = (int(t() * 8.0) % 2) == 0
    for seg in g.entries:
        ov = len(seg.offscreen)
        if ov <= 0:
            continue
        if ov >= 4:
            col = 0xff2830 if blink else 0xffa830
        elif ov >= 2:
            col = 0xff7828 if blink else 0xffcc38
        else:
            col = 0xffcc38
        px, pz = seg.pos_at(0.65)
        w = 1.15 if seg.axis == 1 else 0.45
        d = 0.45 if seg.axis == 1 else 1.15
        cube(px, 0.06, pz, w, 0.06, d, col)


def draw_cars(headlights_on):
    blink_on = (int(t() * 5.0) % 2) == 0
    siren_flip = (int(t() * 10.0) % 2) == 0
    for car in g.cars:
        bob = 0.0
        if car.speed < 0.2:
            bob = 0.012 * math.sin(t() * 18.0 + car.bob_phase)
        model(car.model, car.x, bob + 0.03, car.z, s=1.10, ry=car.yaw, color=car.color)

        yr = math.radians(car.yaw)
        fx = math.sin(yr)
        fz = -math.cos(yr)
        rx = math.cos(yr)
        rz = math.sin(yr)
        hl = car.half_len

        # Flashing ambulance roof siren lightbar!
        if car.kind == "ambulance":
            sx = car.x + fx * 0.22
            sz = car.z + fz * 0.22
            c_left = 0xff2430 if siren_flip else 0x38e0ff
            c_right = 0x38e0ff if siren_flip else 0xff2430
            cube(sx - rx * 0.16, 0.94, sz - rz * 0.16, 0.24, 0.16, 0.20, c_left, ry=car.yaw)
            cube(sx + rx * 0.16, 0.94, sz + rz * 0.16, 0.24, 0.16, 0.20, c_right, ry=car.yaw)

        # Red brake lights
        if car.braking:
            bx = car.x - fx * (hl + 0.02)
            bz = car.z - fz * (hl + 0.02)
            for side in (-0.26, 0.26):
                cube(bx + rx * side, 0.26, bz + rz * side, 0.14, 0.10, 0.10, 0xff2428, ry=car.yaw)

        # Headlights during dusk / night (and always on ambulances!)
        if headlights_on or car.kind == "ambulance":
            hx = car.x + fx * (hl + 0.02)
            hz = car.z + fz * (hl + 0.02)
            for side in (-0.25, 0.25):
                cube(hx + rx * side, 0.24, hz + rz * side, 0.14, 0.10, 0.10, 0xfff4a8, ry=car.yaw)
            if headlights_on:
                gx = car.x + fx * (hl + 0.55)
                gz = car.z + fz * (hl + 0.55)
                cube(gx, 0.02, gz, 0.72, 0.015, 0.95, 0x48ffe89a, ry=car.yaw)

        # Flashing amber turn-signal blinker
        show_blinker = False
        if car.next_turn != 0:
            if car.state == 1:
                show_blinker = True
            elif car.seg.to_inter is not None and (car.seg.length - car.s) < 4.5:
                show_blinker = True
        if show_blinker and blink_on:
            side = 0.38 if car.next_turn == 1 else -0.38
            tx = car.x + fx * (hl - 0.05) + rx * side
            tz = car.z + fz * (hl - 0.05) + rz * side
            cube(tx, 0.36, tz, 0.20, 0.15, 0.20, 0xffb820, ry=car.yaw)


def draw_trees():
    for th in g.trees:
        model("tree", th.x, th.y, th.z, s=1.0, ry=th.yaw)


# ---------- 2D HUD & Screens ----------

def draw_panel(x, y, w, h, bg=0xc8121624, border=0x8090b0):
    rect(x, y, w, h, bg)
    rect(x, y, w, 1, border)
    rect(x, y + h - 1, w, 1, border)
    rect(x, y, 1, h, border)
    rect(x + w - 1, y, 1, h, border)


def draw_centered(s, y, col, cx=160):
    w = len(s) * 7
    text(s, cx - w // 2, y, col)


def draw_edge_warnings():
    blink = (int(t() * 8.0) % 2) == 0
    for seg in g.entries:
        ov = len(seg.offscreen)
        if ov <= 0:
            continue

        proj = project_world(seg.x0, 0.4, seg.z0)
        if proj is None:
            continue
        sx, sy = int(proj[0]), int(proj[1])

        bw = 40
        bh = 19
        bx = int(clamp(sx - bw // 2, 4, SCREEN_W - bw - 4))
        by = int(clamp(sy - bh // 2, 21, SCREEN_H - bh - 16))

        if ov >= 4:
            border = 0xff3038 if blink else 0xffe048
            bg = 0xe8480e16 if blink else 0xd8201018
            txt_c = 0xffffff if blink else 0xff7070
        elif ov >= 2:
            border = 0xff9430
            bg = 0xd8241812
            txt_c = 0xffc860
        else:
            border = 0xffd848
            bg = 0xc8181a24
            txt_c = 0xffe880

        draw_panel(bx, by, bw, bh, bg, border)
        label = "!" + str(ov) + "/" + str(MAX_OFFSCREEN)
        text(label, bx + 6, by + 2, txt_c)

        for p in range(MAX_OFFSCREEN):
            px = bx + 5 + p * 6
            py = by + 13
            if p < ov:
                pc = 0xff3038 if ov >= 4 else (0xff9030 if ov >= 2 else 0xffd848)
            else:
                pc = 0x363a48
            rect(px, py, 5, 3, pc)


def draw_hud(phase_name):
    rect(0, 0, SCREEN_W, 18, 0xd4101420)
    rect(0, 18, SCREEN_W, 1, 0x3a4664)

    text("TIME " + fmt_time(g.sim_time), 4, 4, 0xffffff)

    pcol = 0x90d0ff
    if g.phase_idx == 2:
        pcol = 0xffc868
    elif g.phase_idx == 3:
        pcol = 0xff8050
    elif g.phase_idx >= 4:
        pcol = 0xb8a0ff
    draw_centered(phase_name, 4, pcol, 138)

    text("CARS " + str(g.cleared), 192, 4, 0x70f098)
    if g.best_time > 0.5:
        text("HI " + fmt_time(g.best_time), 260, 4, 0xffe066)

    # Center-park announcement banner (phase shift / ambulance / bonus)
    if g.banner_t > 0.0:
        bw = min(312, len(g.banner_text) * 7 + 16)
        bx = (SCREEN_W - bw) // 2
        draw_panel(bx, 106, bw, 16, 0xe0161826, g.banner_border)
        draw_centered(g.banner_text, 109, g.banner_col)

    draw_edge_warnings()

    # Bottom control & selected intersection bar
    rect(0, SCREEN_H - 14, SCREEN_W, 14, 0xc8101420)
    rect(0, SCREEN_H - 15, SCREEN_W, 1, 0x323c56)
    inter = g.inters[g.sel_row][g.sel_col]
    short_col = ("1ST", "2ND")[g.sel_col]
    short_row = ("NORTH", "MAIN")[g.sel_row]
    text(short_col + " & " + short_row, 4, SCREEN_H - 12, 0x70e8ff)
    if inter.yellow > 0.0:
        sig_str = "AMBER"
        sig_col = 0xffd040
    else:
        sig_str = "E/W GO" if inter.axis == 0 else "N/S GO"
        sig_col = 0x50ff88
    text(sig_str, 106, SCREEN_H - 12, sig_col)
    if g.flow_streak >= 4:
        text("WAVE x" + str(g.flow_streak), 166, SCREEN_H - 12, 0xffe458)
    else:
        text("WASD:SEL SPACE:FLIP", 180, SCREEN_H - 12, 0xb8c2d8)


def draw_title():
    draw_panel(36, 16, 248, 56, 0xd8101624, 0x58c8ff)
    for lx in (48, 264):
        rect(lx, 25, 8, 28, 0x1e222e)
        rect(lx + 2, 27, 4, 6, 0xff3838)
        rect(lx + 2, 36, 4, 6, 0xffcc28)
        rect(lx + 2, 45, 4, 6, 0x38ff70)

    draw_centered("G R I D L O C K", 24, 0xffe458)
    draw_centered("CITY TRAFFIC CONTROL", 40, 0x9ad8ff)
    draw_centered("BY DINGLE", 55, 0x8094b8)

    draw_panel(16, 148, 288, 76, 0xd8101624, 0x4a5878)
    draw_centered("ARROWS/WASD: SELECT INTERSECTION", 156, 0xe4ecfc)
    draw_centered("SPACE / Z  : FLIP TRAFFIC LIGHT", 170, 0x60ff90)
    draw_centered("DON'T BACK UP 5 CARS OFF-SCREEN!", 186, 0xff9860)

    blink = (int(t() * 3.2) % 2) == 0
    if blink:
        draw_centered(">> PRESS SPACE TO START <<", 206, 0xffe858)
    else:
        draw_centered("   PRESS SPACE TO START   ", 206, 0xb8a840)


def draw_gameover():
    draw_edge_warnings()

    draw_panel(28, 44, 264, 148, 0xe816101a, 0xff3c44)
    rect(29, 45, 262, 22, 0x80ff2028)
    draw_centered("G R I D L O C K !", 51, 0xffffff)

    if g.fail_seg is not None:
        msg = g.fail_seg.label + " BACKED UP!"
        draw_centered(msg, 76, 0xff9870)

    draw_centered("SURVIVED:     " + fmt_time(g.sim_time), 98, 0xffe868)
    draw_centered("CARS CLEARED: " + str(g.cleared), 112, 0x78f4a0)
    if not challenge_mode():
        draw_centered("BEST TIME:    " + fmt_time(g.best_time), 126, 0x9ad4ff)
        if g.new_best:
            blink_b = (int(t() * 6.0) % 2) == 0
            draw_centered("* NEW RECORD! *", 143, 0xffe850 if blink_b else 0xff9830)

    if not challenge_mode() and g.fail_time > 0.75:
        blink = (int(t() * 3.5) % 2) == 0
        draw_centered(">> PRESS SPACE TO RETRY <<" if blink else "   PRESS SPACE TO RETRY   ",
                      168, 0xffffff if blink else 0xa8b0c4)


def _draw():
    pidx, phase_name, sky, fg, amb, ld, hl, _, _ = get_phase_blend(g.sim_time if g.mode != "title" else 10.0)
    cls(sky)
    fog(fg, 30, 74)
    light(ld[0], ld[1], ld[2], amb)

    sx = (rnd(2.0) - 1.0) * g.shake * 0.45 if g.shake > 0.0 else 0.0
    sz = (rnd(2.0) - 1.0) * g.shake * 0.45 if g.shake > 0.0 else 0.0
    cam(g.cam_pos[0] + sx, g.cam_pos[1], g.cam_pos[2] + sz,
        g.cam_tgt[0], g.cam_tgt[1], g.cam_tgt[2], g.cam_fov)

    map_draw()
    draw_road_markings()
    draw_edge_danger_3d()
    draw_traffic_lights()
    draw_selection_cursor()
    draw_cars(hl)
    draw_trees()

    if g.mode == "title":
        draw_title()
    elif g.mode == "verb":
        ui_verb_flash("UNJAM IT!", "FLIP LIGHTS - KEEP TRAFFIC FLOWING!", g.verb_t / 0.9, 0xffe058)
    elif g.mode == "play":
        draw_hud(phase_name)
    elif g.mode == "gameover":
        draw_gameover()
