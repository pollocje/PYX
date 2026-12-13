# LINEUP
import math
from pyx_ui import ui_verb_flash, ui_text, ui_ctext
from pyx_score import quick_score, fmt_detail

class Obj:
    pass

g = Obj()
g.best = 0

CAM_X = 0.0
CAM_Y = 1.48
CAM_Z = 6.35
CAM_TX = 0.0
CAM_TY = 1.24
CAM_TZ = 0.0
CAM_FOV = 54.0

SLOT_X = [-2.9, -1.45, 0.0, 1.45, 2.9]

SKINS = [
    ("MAGENTA", 0xff44cc),
    ("CYAN", 0x33eeff),
    ("LIME", 0x66ff44),
    ("LAVENDER", 0xbb77ff),
    ("CORAL", 0xff6655),
    ("MINT", 0x66ffcc),
    ("SKY BLUE", 0x5599ff),
    ("PINK", 0xff88cc),
    ("SEAFOAM", 0x44ddaa),
    ("VIOLET", 0x8855ff),
]

FACES = [
    ("BUCK TEETH", "buck"),
    ("MUSTACHE", "stache"),
    ("GLASSES", "glasses"),
    ("UNIBROW", "unibrow"),
    ("FRECKLES", "freckles"),
    ("SLEEPY EYES", "sleepy"),
    ("BULGE EYES", "bulge"),
    ("FULL BEARD", "beard"),
    ("CAT FACE", "cat"),
    ("CLOWN NOSE", "clown"),
]

HAIRS = [
    ("BALD HEAD", 0x000000),
    ("RED MOHAWK", 0xff2e44),
    ("AFRO HAIR", 0x30223a),
    ("SPIKY HAIR", 0xffcc22),
    ("BLUE HAIR", 0x2266ee),
    ("GREEN PUNK", 0x22cc55),
]

HATS = [
    "TOP HAT",
    "BASEBALL CAP",
    "BEANIE",
    "COWBOY HAT",
    "PARTY CONE",
    "GOLD CROWN",
    "BERET",
    "HELMET",
    "PROPELLER HAT",
    "BUCKET HAT",
]

# (name, base_col, style, accent_col, clue_label)
SHIRTS = [
    ("RED TEE", 0xd83232, "solid", 0xffffff, "RED SHIRT"),
    ("BLUE TEE", 0x2858c8, "solid", 0xffffff, "BLUE SHIRT"),
    ("GREEN TEE", 0x2c9844, "solid", 0xffffff, "GREEN SHIRT"),
    ("ORANGE TEE", 0xe87420, "solid", 0xffffff, "ORANGE SHIRT"),
    ("PURPLE TEE", 0x7a34b8, "solid", 0xffffff, "PURPLE SHIRT"),
    ("NAVY STRIPES", 0x223664, "stripe_h", 0xe8ecf4, "STRIPED SHIRT"),
    ("RED STRIPES", 0xc82c38, "stripe_h", 0xf2f2e8, "STRIPED SHIRT"),
    ("GREEN STRIPES", 0x247a44, "stripe_h", 0xeef4cc, "STRIPED SHIRT"),
    ("BLACK STRIPES", 0x24262e, "stripe_h", 0xf0f0f4, "STRIPED SHIRT"),
    ("BLUE POLKA", 0x2866b8, "polka", 0xffe444, "POLKA SHIRT"),
    ("PINK POLKA", 0xd84888, "polka", 0xffffff, "POLKA SHIRT"),
    ("TEAL POLKA", 0x208c8c, "polka", 0xff8844, "POLKA SHIRT"),
    ("WHITE + TIE", 0xedf0f6, "tie", 0xd8222a, "TIE SHIRT"),
    ("GRAY + TIE", 0x8a92a4, "tie", 0x2444b8, "TIE SHIRT"),
    ("GOLD + TIE", 0xdcb02c, "tie", 0x282430, "TIE SHIRT"),
    ("BROWN VEST", 0x6c4628, "vest", 0xe8e4dc, "VEST SHIRT"),
    ("DENIM VEST", 0x34588c, "vest", 0xf0ece0, "VEST SHIRT"),
    ("CRIMSON VEST", 0x8c1c34, "vest", 0xf4ecec, "VEST SHIRT"),
    ("CHEVRON TEE", 0x283448, "chevron", 0x33ddff, "CHEVRON SHIRT"),
    ("STAR LOGO TEE", 0x202430, "logo", 0xffcc22, "LOGO SHIRT"),
]

# (name, col, style, accent_col, clue_label)
PANTS = [
    ("BLUE JEANS", 0x2e4e88, "long", 0x4872b8, "BLUE PANTS"),
    ("DARK JEANS", 0x20283c, "long", 0x364462, "DARK PANTS"),
    ("KHAKIS", 0xc4ae7c, "long", 0x9c885a, "KHAKI PANTS"),
    ("RED PANTS", 0xb82c34, "long", 0xd84848, "RED PANTS"),
    ("OLIVE PANTS", 0x526e38, "long", 0x3e542a, "GREEN PANTS"),
    ("WHITE PANTS", 0xdcdce6, "long", 0xb8b8c8, "WHITE PANTS"),
    ("PURPLE PANTS", 0x623486, "long", 0x824cb0, "PURPLE PANTS"),
    ("BLUE SHORTS", 0x3464b0, "shorts", 0x5084d4, "SHORTS"),
    ("KHAKI SHORTS", 0xc8b27e, "shorts", 0xa89260, "SHORTS"),
    ("RED SHORTS", 0xc8343c, "shorts", 0xf0f0f0, "SHORTS"),
    ("GREEN SHORTS", 0x308a48, "shorts", 0xe8f0cc, "SHORTS"),
    ("BLACK SHORTS", 0x24262e, "shorts", 0x606878, "SHORTS"),
    ("TRACK PANTS", 0x202430, "stripe", 0xf4f4f8, "STRIPED PANTS"),
    ("RED TRACKS", 0x9c202c, "stripe", 0xffd034, "STRIPED PANTS"),
    ("BLUE TRACKS", 0x204894, "stripe", 0x44ddff, "STRIPED PANTS"),
    ("CUFFED JEANS", 0x325690, "cuff", 0xd8d8e0, "CUFFED PANTS"),
    ("CUFFED CHINOS", 0x84603c, "cuff", 0xe8dcc4, "CUFFED PANTS"),
    ("SUSPENDERS", 0x343844, "susp", 0xd83434, "SUSPENDERS"),
    ("GOLD SUSP", 0x4c3824, "susp", 0xe8b828, "SUSPENDERS"),
    ("TEAL PANTS", 0x22747c, "long", 0x3498a0, "TEAL PANTS"),
]

TATTOOS = [
    "SKULL",
    "HEART",
    "STAR",
    "BOLT",
    "ANCHOR",
    "EYE",
    "SPIRAL",
    "SNAKE",
    "CROWN",
    "FLAME",
]

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)

def lerp(a, b, f):
    return a + (b - a) * f

def lerp_col(c1, c2, f):
    f = clamp(f, 0.0, 1.0)
    r1, g1, b1 = (c1 >> 16) & 255, (c1 >> 8) & 255, c1 & 255
    r2, g2, b2 = (c2 >> 16) & 255, (c2 >> 8) & 255, c2 & 255
    r = int(r1 + (r2 - r1) * f)
    gr = int(g1 + (g2 - g1) * f)
    b = int(b1 + (b2 - b1) * f)
    return (r << 16) | (gr << 8) | b

def hypot(a, b):
    return math.sqrt(a * a + b * b)

def ctext(s, y, col, small=False):
    ui_ctext(s, y, col, small=small)

def stext(s, x, y, col, small=False):
    ui_text(s, x, y, col, small=small)

def _norm3(x, y, z):
    m = math.sqrt(x * x + y * y + z * z)
    if m < 1e-6:
        return (0.0, 0.0, -1.0)
    return (x / m, y / m, z / m)

def _cross(ax, ay, az, bx, by, bz):
    return (ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx)

def project_pt(wx, wy, wz):
    fx, fy, fz = _norm3(CAM_TX - CAM_X, CAM_TY - CAM_Y, CAM_TZ - CAM_Z)
    cx, cy, cz = _cross(fx, fy, fz, 0.0, 1.0, 0.0)
    rx, ry, rz = _norm3(cx, cy, cz)
    ux, uy, uz = _cross(rx, ry, rz, fx, fy, fz)
    dx, dy, dz = wx - CAM_X, wy - CAM_Y, wz - CAM_Z
    vx = dx * rx + dy * ry + dz * rz
    vy = dx * ux + dy * uy + dz * uz
    vz = dx * fx + dy * fy + dz * fz
    if vz < 0.1:
        vz = 0.1
    th = math.tan(CAM_FOV * (math.pi / 180.0) * 0.5)
    ndc_y = vy / (vz * th)
    ndc_x = vx / (vz * th * (320.0 / 240.0))
    sx = (ndc_x * 0.5 + 0.5) * 320.0
    sy = (0.5 - ndc_y * 0.5) * 240.0
    return (sx, sy)

def rpos(sx, sy, sz, spin, lx, ly, lz):
    c = math.cos(spin)
    s = math.sin(spin)
    wx = sx + lx * c - lz * s
    wy = sy + ly
    wz = sz + lx * s + lz * c
    return (wx, wy, wz)

def make_suspect(slot):
    s = Obj()
    s.slot = slot
    s.x = SLOT_X[slot]
    s.y = 0.0
    s.z = 0.0
    s.vy = 0.0
    s.skin_idx = int(rnd(len(SKINS)))
    s.face_idx = int(rnd(len(FACES)))
    s.hair_idx = int(rnd(len(HAIRS)))
    s.hat_idx = -1 if rnd(1.0) < 0.28 else int(rnd(len(HATS)))
    s.shirt_idx = -1 if rnd(1.0) < 0.25 else int(rnd(len(SHIRTS)))
    s.pants_idx = int(rnd(len(PANTS)))
    s.back_tat = int(rnd(len(TATTOOS)))
    s.hand_tat = int(rnd(len(TATTOOS)))
    s.hat_removed = False
    s.torso_inspected = False
    s.hands_inspected = False
    s.spin = 0.0
    s.hands_up = 0.0
    s.hat_pop = 0.0
    s.head_shake = 0.0
    s.blink = 0.0
    s.blink_t = 1.0 + rnd(3.5)
    s.msg = ""
    s.msg_t = 0.0
    s.trap_fall = False
    s.grabbed = False
    return s

def suspect_traits(s):
    d = {}
    d["skin"] = SKINS[s.skin_idx][0] + " SKIN"
    d["face"] = FACES[s.face_idx][0]
    d["hat"] = "NO HAT" if s.hat_idx < 0 else HATS[s.hat_idx]
    d["hair"] = HAIRS[s.hair_idx][0]
    d["shirt"] = "NO SHIRT" if s.shirt_idx < 0 else SHIRTS[s.shirt_idx][4]
    d["pants"] = PANTS[s.pants_idx][4]
    d["back_tat"] = TATTOOS[s.back_tat] + " BACK TAT"
    d["hand_tat"] = TATTOOS[s.hand_tat] + " HAND TAT"
    return d

def find_unique_clues(suspects, target_idx):
    traits = [suspect_traits(s) for s in suspects]
    t_tr = traits[target_idx]
    hidden_keys = ["back_tat", "hand_tat"]
    if suspects[target_idx].hat_idx >= 0:
        hidden_keys.append("hair")
    all_keys = ["back_tat", "hand_tat", "hair", "skin", "face", "hat", "shirt", "pants"]

    best_pair = None
    best_score = -1
    for k1 in hidden_keys:
        v1 = t_tr[k1]
        m1 = [i for i in range(5) if traits[i][k1] == v1]
        for k2 in all_keys:
            if k2 == k1:
                continue
            v2 = t_tr[k2]
            m2 = [i for i in range(5) if traits[i][k2] == v2]
            both = [i for i in m1 if i in m2]
            if len(both) == 1 and both[0] == target_idx:
                sc = 0
                if len(m1) >= 2:
                    sc += 3
                if len(m2) >= 2:
                    sc += 3
                if k2 in hidden_keys:
                    sc += 1
                if sc > best_score:
                    best_score = sc
                    best_pair = (v1, v2)
    return best_pair, best_score

def generate_lineup(drop_from_top=False):
    suspects = [make_suspect(i) for i in range(5)]
    target_idx = int(rnd(5))

    # Ensure variety: at least 1 no-hat and 1 no-shirt in the pool, and remaining have hats/shirts
    if all([s.hat_idx >= 0 for s in suspects]):
        suspects[int(rnd(5))].hat_idx = -1
    if all([s.shirt_idx >= 0 for s in suspects]):
        suspects[int(rnd(5))].shirt_idx = -1

    pair, sc = find_unique_clues(suspects, target_idx)
    if sc < 6:
        # Force clean 2-clue deduction: >=2 match clue1, >=2 match clue2, ONLY target matches both
        t_s = suspects[target_idx]
        other_idxs = [i for i in range(5) if i != target_idx]
        # Pick 1 hidden trait and 1 contrasting trait
        c1_mode = int(rnd(2))
        decoy1 = suspects[other_idxs[0]]
        decoy2 = suspects[other_idxs[1]]
        if c1_mode == 0:
            decoy1.back_tat = t_s.back_tat
            if decoy1.shirt_idx < 0:
                decoy1.shirt_idx = int(rnd(len(SHIRTS)))
        else:
            decoy1.hand_tat = t_s.hand_tat

        # Ensure decoy1 differs from target on skin, and decoy2 matches target on skin while differing on c1
        if decoy1.skin_idx == t_s.skin_idx:
            decoy1.skin_idx = (t_s.skin_idx + 1 + int(rnd(8))) % len(SKINS)
        decoy2.skin_idx = t_s.skin_idx
        if decoy2.back_tat == t_s.back_tat:
            decoy2.back_tat = (t_s.back_tat + 1 + int(rnd(8))) % len(TATTOOS)
        if decoy2.hand_tat == t_s.hand_tat:
            decoy2.hand_tat = (t_s.hand_tat + 1 + int(rnd(8))) % len(TATTOOS)
        for oi in other_idxs[2:]:
            s2 = suspects[oi]
            if s2.skin_idx == t_s.skin_idx and (s2.back_tat == t_s.back_tat or s2.hand_tat == t_s.hand_tat):
                s2.skin_idx = (t_s.skin_idx + 2 + oi) % len(SKINS)
        pair, _ = find_unique_clues(suspects, target_idx)

    if pair is None:
        t_tr = suspect_traits(suspects[target_idx])
        pair = (t_tr["back_tat"], t_tr["skin"])

    if drop_from_top:
        for i in range(5):
            suspects[i].y = 5.5 + i * 0.45
            suspects[i].vy = 0.0

    g.suspects = suspects
    g.target_idx = target_idx
    g.clues = [pair[0], pair[1]]
    g.focus_idx = 0
    g.round_time = 0.0
    g.trap_open = [0.0, 0.0, 0.0, 0.0, 0.0]

def start_run():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "play"
    g.submitted = False
    g.score = 0
    g.over_t = 0.0
    g.correct_count = 0
    g.total_time = 0.0
    g.round = 1
    g.picked_idx = -1
    g.verdict_ok = False
    g.verdict_msg = ""
    g.cut_t = 0.0
    g.octo_x = 7.2
    g.octo_y = 0.0
    g.octo_z = 0.35
    g.grab_amt = 0.0
    generate_lineup(False)

def end_run():
    g.state = "over"
    g.over_t = t()
    g.score = quick_score(g.score / 6000.0)
    if g.score > g.best:
        g.best = g.score
    if not g.submitted:
        g.submitted = True
        detail = fmt_detail(f"{g.correct_count}/3 HIT {int(g.total_time)}S")
        challenge_submit(g.score, detail)

def _init():
    psx(1, 1)
    g.state = "title"
    g.verb_t = 0.0
    g.over_t = 0.0
    g.submitted = False
    g.score = 0
    g.correct_count = 0
    g.total_time = 0.0
    g.round = 1
    g.picked_idx = -1
    g.verdict_ok = False
    g.verdict_msg = ""
    g.cut_t = 0.0
    g.octo_x = 4.25
    g.octo_y = 0.0
    g.octo_z = 0.35
    g.grab_amt = 0.0
    g.trap_open = [0.0, 0.0, 0.0, 0.0, 0.0]
    g.hover_info = None
    generate_lineup(False)
    if challenge_mode():
        start_run()
        g.state = "verb"
        g.verb_t = 0.0

def inspect_part(idx, part):
    s = g.suspects[idx]
    sfx("inspect", 0.85)
    if part == "head":
        if s.hat_idx >= 0:
            s.hat_removed = not s.hat_removed
            s.hat_pop = 1.0
            if s.hat_removed:
                s.msg = HAIRS[s.hair_idx][0]
            else:
                s.msg = HATS[s.hat_idx]
        else:
            s.head_shake = 0.35
            s.msg = "NO HAT!"
        s.msg_t = 1.8
    elif part == "torso":
        s.torso_inspected = not s.torso_inspected
        if s.torso_inspected:
            s.hands_inspected = False
            s.msg = "BACK: " + TATTOOS[s.back_tat]
        else:
            s.msg = "NO SHIRT" if s.shirt_idx < 0 else SHIRTS[s.shirt_idx][4]
        s.msg_t = 2.0
    elif part == "hands":
        s.hands_inspected = not s.hands_inspected
        if s.hands_inspected:
            s.torso_inspected = False
            s.msg = "HAND: " + TATTOOS[s.hand_tat]
        else:
            s.msg = "HANDS DOWN"
        s.msg_t = 2.0

def pick_suspect(idx):
    if g.state != "play":
        return
    g.picked_idx = idx
    g.total_time += g.round_time
    g.verdict_ok = (idx == g.target_idx)
    if g.verdict_ok:
        bonus = max(0, int(750.0 - g.round_time * 30.0))
        pts = 1250 + bonus
        g.score += pts
        g.correct_count += 1
        g.verdict_msg = f"CAUGHT! +{pts} PTS"
    else:
        g.verdict_msg = f"WRONG! CULPRIT WAS #{g.target_idx + 1}"
    g.state = "cut_octo_in"
    g.cut_t = 0.0
    g.octo_x = 6.6
    g.octo_y = 0.0
    g.octo_z = 0.35
    g.grab_amt = 0.0
    sfx("octopus", 0.9)

def hit_test_mouse(mx, my):
    # Check PICK buttons first
    for i in range(5):
        px, py = project_pt(SLOT_X[i], 0.0, 0.0)
        bx = px - 22
        by = py + 8
        if bx <= mx <= bx + 44 and by <= my <= by + 16:
            return (i, "pick")

    # Check suspect body parts
    for i in range(5):
        s = g.suspects[i]
        hx, hy = project_pt(s.x, s.y + 1.92, s.z)
        tx, ty = project_pt(s.x, s.y + 1.05, s.z)
        if abs(mx - hx) < 22 and hy - 26 <= my <= hy + 18:
            return (i, "head")
        # Raised hands check
        if s.hands_up > 0.4:
            lhx, lhy = project_pt(s.x - 0.45, s.y + 1.05, s.z + 0.78)
            rhx, rhy = project_pt(s.x + 0.45, s.y + 1.05, s.z + 0.78)
            if (abs(mx - lhx) < 14 and abs(my - lhy) < 14) or (abs(mx - rhx) < 14 and abs(my - rhy) < 14):
                return (i, "hands")
        if abs(mx - tx) < 13 and ty - 16 <= my <= ty + 20:
            return (i, "torso")
        if 13 <= abs(mx - tx) < 28 and ty - 16 <= my <= ty + 28:
            return (i, "hands")
    return None

def update_suspects(d):
    for s in g.suspects:
        target_spin = math.pi if s.torso_inspected else 0.0
        s.spin = lerp(s.spin, target_spin, min(1.0, d * 11.0))
        target_hands = 1.0 if s.hands_inspected else 0.0
        s.hands_up = lerp(s.hands_up, target_hands, min(1.0, d * 11.0))
        if s.hat_pop > 0.0:
            s.hat_pop = max(0.0, s.hat_pop - d * 3.0)
        if s.head_shake > 0.0:
            s.head_shake = max(0.0, s.head_shake - d)
        if s.msg_t > 0.0:
            s.msg_t = max(0.0, s.msg_t - d)
        s.blink_t -= d
        if s.blink_t <= 0.0:
            s.blink = 0.14
            s.blink_t = 2.0 + rnd(3.2)
        if s.blink > 0.0:
            s.blink = max(0.0, s.blink - d)
        if s.trap_fall:
            s.vy -= 18.0 * d
            s.y += s.vy * d

def _update():
    d = min(dt(), 0.05)

    if g.state == "title":
        update_suspects(d)
        g.octo_x = 3.85 + math.sin(t() * 1.6) * 0.20
        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            start_run()
        return

    if g.state == "verb":
        g.verb_t += d
        update_suspects(d)
        if g.verb_t >= 0.9:
            g.state = "play"
        return

    if g.state == "over":
        if not challenge_mode() and (t() - g.over_t) > 0.55:
            if btnp(4) or keyp("r") or keyp("space") or keyp("enter") or mouse_btnp(0):
                start_run()
        return

    update_suspects(d)

    if g.state == "play":
        g.round_time += d
        mx, my = mouse_x(), mouse_y()
        g.hover_info = hit_test_mouse(mx, my)

        # Keyboard suspect selection 1..5 or Left/Right
        for k in range(5):
            if keyp(str(k + 1)):
                g.focus_idx = k
        if btnp(0):
            g.focus_idx = (g.focus_idx - 1) % 5
        if btnp(1):
            g.focus_idx = (g.focus_idx + 1) % 5

        if keyp("q"):
            inspect_part(g.focus_idx, "head")
        elif keyp("w"):
            inspect_part(g.focus_idx, "torso")
        elif keyp("e"):
            inspect_part(g.focus_idx, "hands")
        elif keyp("space"):
            s = g.suspects[g.focus_idx]
            if not s.torso_inspected:
                inspect_part(g.focus_idx, "torso")
            elif not s.hands_inspected:
                inspect_part(g.focus_idx, "hands")
            else:
                inspect_part(g.focus_idx, "head")
        elif keyp("enter"):
            pick_suspect(g.focus_idx)

        if mouse_btnp(0) and g.hover_info is not None:
            idx, part = g.hover_info
            g.focus_idx = idx
            if part == "pick":
                pick_suspect(idx)
            else:
                inspect_part(idx, part)
        return

    # Cutscenes
    g.cut_t += d
    if g.state == "cut_octo_in":
        p = clamp(g.cut_t / 0.72, 0.0, 1.0)
        target_ox = SLOT_X[g.picked_idx] + 0.85
        g.octo_x = lerp(6.6, target_ox, 1.0 - (1.0 - p) * (1.0 - p))
        g.grab_amt = clamp((p - 0.55) / 0.45, 0.0, 1.0)
        if p >= 1.0:
            g.state = "cut_octo_drag"
            g.cut_t = 0.0
            g.suspects[g.picked_idx].grabbed = True
            sfx("correct" if g.verdict_ok else "wrong", 0.95)
    elif g.state == "cut_octo_drag":
        p = clamp(g.cut_t / 1.15, 0.0, 1.0)
        ease = p * p * (3.0 - 2.0 * p)
        start_x = SLOT_X[g.picked_idx]
        s_x = lerp(start_x, 7.6, ease)
        g.suspects[g.picked_idx].x = s_x
        g.suspects[g.picked_idx].y = 0.22 + abs(math.sin(t() * 14.0)) * 0.14
        g.octo_x = s_x + 0.85
        g.grab_amt = 1.0
        if p >= 1.0:
            g.state = "cut_trapdoor"
            g.cut_t = 0.0
            sfx("trapdoor", 0.9)
            for i in range(5):
                if i != g.picked_idx:
                    g.suspects[i].trap_fall = True
                    g.suspects[i].vy = 0.5
    elif g.state == "cut_trapdoor":
        p = clamp(g.cut_t / 0.85, 0.0, 1.0)
        for i in range(5):
            if i != g.picked_idx:
                g.trap_open[i] = clamp(p * 3.5, 0.0, 1.0)
        if p >= 1.0:
            if g.round >= 3:
                end_run()
            else:
                g.round += 1
                g.state = "cut_drop_in"
                g.cut_t = 0.0
                generate_lineup(True)
    elif g.state == "cut_drop_in":
        p = clamp(g.cut_t / 0.82, 0.0, 1.0)
        for i in range(5):
            g.trap_open[i] = max(0.0, 1.0 - p * 4.0)
            s = g.suspects[i]
            if s.y > 0.0 or s.vy != 0.0:
                s.vy -= 26.0 * d
                s.y += s.vy * d
                if s.y <= 0.0:
                    s.y = 0.0
                    if abs(s.vy) > 3.0:
                        s.vy = -s.vy * 0.25
                    else:
                        s.vy = 0.0
        if p >= 1.0:
            for s in g.suspects:
                s.y = 0.0
                s.vy = 0.0
            g.state = "play"

# --- 3D DRAWING HELPERS ---

def draw_room():
    # Floor around trapdoors
    plane(0.0, -0.02, 1.0, 14.0, 10.0, 0x383c48, True, 4)
    # Back lineup wall
    cube(0.0, 2.2, -1.35, 13.0, 5.2, 0.3, 0xd8dce4)
    # Height chart horizontal bars (3ft..7ft)
    for k in range(5):
        hy = 0.55 + k * 0.52
        col = 0x707888 if (k % 2 == 0) else 0xa4acb8
        cube(0.0, hy, -1.19, 10.5, 0.03, 0.02, col)
    # Vertical slot dividers
    for sx in (-3.65, -2.18, -0.72, 0.72, 2.18, 3.65):
        cube(sx, 1.6, -1.19, 0.03, 3.2, 0.02, 0xb8c0cc)
    # Overhead stage lights
    for lx in (-2.9, 0.0, 2.9):
        cube(lx, 3.5, -0.2, 0.55, 0.14, 0.35, 0x222630)
        sphere(lx, 3.40, -0.2, 0.12, 0xfff2aa)
    # Floor trapdoors under each slot
    for i in range(5):
        sx = SLOT_X[i]
        # Dark pit frame
        cube(sx, -0.03, 0.0, 1.16, 0.04, 1.16, 0x101218)
        op = g.trap_open[i]
        ang = op * 1.45
        # Trapdoor swings down along back edge z = -0.52
        cy = -0.01 - math.sin(ang) * 0.52
        cz = 0.0 - (1.0 - math.cos(ang)) * 0.52
        cube(sx, cy, cz, 1.04, 0.05, 1.04, 0x6c4c34, -ang, 0.0, 0.0)
        # Yellow caution border on front of trapdoor
        if op < 0.15:
            cube(sx, 0.015, 0.52, 1.04, 0.02, 0.06, 0xe8b824)

def draw_tattoo(motif, cx, cy, cz, sc):
    # Drawn directly facing +Z camera at (cx, cy, cz)
    if motif == 0:  # SKULL
        sphere(cx, cy + 0.04 * sc, cz, 0.14 * sc, 0xf4f4f8)
        cube(cx, cy - 0.08 * sc, cz, 0.14 * sc, 0.10 * sc, 0.04, 0xf4f4f8)
        sphere(cx - 0.05 * sc, cy + 0.04 * sc, cz + 0.08 * sc, 0.038 * sc, 0x181822)
        sphere(cx + 0.05 * sc, cy + 0.04 * sc, cz + 0.08 * sc, 0.038 * sc, 0x181822)
        cube(cx, cy - 0.03 * sc, cz + 0.08 * sc, 0.03 * sc, 0.04 * sc, 0.03, 0x181822)
    elif motif == 1:  # HEART
        sphere(cx - 0.07 * sc, cy + 0.05 * sc, cz, 0.095 * sc, 0xff2244)
        sphere(cx + 0.07 * sc, cy + 0.05 * sc, cz, 0.095 * sc, 0xff2244)
        cube(cx, cy - 0.03 * sc, cz, 0.16 * sc, 0.16 * sc, 0.05 * sc, 0xff2244, 0.0, 0.0, 0.78)
    elif motif == 2:  # STAR
        cube(cx, cy, cz, 0.24 * sc, 0.08 * sc, 0.05 * sc, 0xffd822, 0.0, 0.0, 0.0)
        cube(cx, cy, cz, 0.24 * sc, 0.08 * sc, 0.05 * sc, 0xffd822, 0.0, 0.0, 1.05)
        cube(cx, cy, cz, 0.24 * sc, 0.08 * sc, 0.05 * sc, 0xffd822, 0.0, 0.0, -1.05)
        sphere(cx, cy, cz + 0.01, 0.07 * sc, 0xfff499)
    elif motif == 3:  # BOLT
        cube(cx + 0.02 * sc, cy + 0.08 * sc, cz, 0.08 * sc, 0.16 * sc, 0.05 * sc, 0xffee22, 0.0, 0.0, -0.45)
        cube(cx, cy, cz, 0.16 * sc, 0.06 * sc, 0.05 * sc, 0xffee22)
        cube(cx - 0.02 * sc, cy - 0.08 * sc, cz, 0.08 * sc, 0.16 * sc, 0.05 * sc, 0xffee22, 0.0, 0.0, -0.45)
    elif motif == 4:  # ANCHOR
        col = 0x22ddff
        cube(cx, cy, cz, 0.05 * sc, 0.26 * sc, 0.04 * sc, col)
        cube(cx, cy + 0.07 * sc, cz, 0.16 * sc, 0.04 * sc, 0.04 * sc, col)
        cube(cx, cy - 0.10 * sc, cz, 0.22 * sc, 0.05 * sc, 0.04 * sc, col)
        sphere(cx - 0.11 * sc, cy - 0.06 * sc, cz, 0.04 * sc, col)
        sphere(cx + 0.11 * sc, cy - 0.06 * sc, cz, 0.04 * sc, col)
    elif motif == 5:  # EYE
        cube(cx, cy, cz, 0.28 * sc, 0.14 * sc, 0.04 * sc, 0xffffff, 0.0, 0.0, 0.0)
        sphere(cx, cy, cz + 0.02 * sc, 0.07 * sc, 0x2277ff)
        sphere(cx, cy, cz + 0.05 * sc, 0.035 * sc, 0x101018)
    elif motif == 6:  # SPIRAL
        sphere(cx, cy, cz, 0.14 * sc, 0x222244)
        for k in range(6):
            ang = k * 1.05
            rr = (0.03 + k * 0.019) * sc
            sphere(cx + math.cos(ang) * rr, cy + math.sin(ang) * rr, cz + 0.02, 0.032 * sc, 0x44ffcc)
    elif motif == 7:  # SNAKE
        gc = 0x22dd44
        tube(cx - 0.09 * sc, cy - 0.11 * sc, cz, cx + 0.08 * sc, cy - 0.02 * sc, cz, 0.04 * sc, gc)
        tube(cx + 0.08 * sc, cy - 0.02 * sc, cz, cx - 0.07 * sc, cy + 0.07 * sc, cz, 0.04 * sc, gc)
        tube(cx - 0.07 * sc, cy + 0.07 * sc, cz, cx + 0.06 * sc, cy + 0.12 * sc, cz, 0.045 * sc, gc)
        cube(cx + 0.11 * sc, cy + 0.12 * sc, cz, 0.06 * sc, 0.02 * sc, 0.03 * sc, 0xff2233)
    elif motif == 8:  # CROWN
        gold = 0xffcc22
        cube(cx, cy - 0.06 * sc, cz, 0.24 * sc, 0.09 * sc, 0.05 * sc, gold)
        cube(cx - 0.09 * sc, cy + 0.03 * sc, cz, 0.05 * sc, 0.12 * sc, 0.05 * sc, gold)
        cube(cx, cy + 0.05 * sc, cz, 0.06 * sc, 0.15 * sc, 0.05 * sc, gold)
        cube(cx + 0.09 * sc, cy + 0.03 * sc, cz, 0.05 * sc, 0.12 * sc, 0.05 * sc, gold)
        sphere(cx, cy - 0.05 * sc, cz + 0.03, 0.03 * sc, 0xff2244)
    else:  # FLAME
        cube(cx, cy - 0.03 * sc, cz, 0.18 * sc, 0.20 * sc, 0.05 * sc, 0xff5511, 0.0, 0.0, 0.45)
        sphere(cx, cy - 0.05 * sc, cz + 0.01, 0.11 * sc, 0xff6611)
        sphere(cx, cy - 0.04 * sc, cz + 0.03, 0.07 * sc, 0xffee33)
        cube(cx, cy + 0.08 * sc, cz + 0.01, 0.07 * sc, 0.14 * sc, 0.04 * sc, 0xffaa22)

def draw_hat(hat_idx, hx, hy, hz, spin, pop):
    if hat_idx < 0:
        return
    y_off = pop * 0.25
    if hat_idx == 0:  # TOP HAT
        cyl(hx, hy + 0.24 + y_off, hz, 0.44, 0.06, 0x1a1c24)
        cyl(hx, hy + 0.30 + y_off, hz, 0.28, 0.42, 0x1a1c24)
        cyl(hx, hy + 0.31 + y_off, hz, 0.29, 0.07, 0xd82834)
    elif hat_idx == 1:  # BASEBALL CAP
        sphere(hx, hy + 0.22 + y_off, hz, 0.36, 0x2462d8)
        bx, by, bz = rpos(hx, hy + 0.20 + y_off, hz, spin, 0.0, 0.0, 0.36)
        cube(bx, by, bz, 0.44, 0.05, 0.34, 0x1848aa, 0.0, spin, 0.0)
    elif hat_idx == 2:  # BEANIE
        sphere(hx, hy + 0.22 + y_off, hz, 0.36, 0xd83848)
        cyl(hx, hy + 0.18 + y_off, hz, 0.37, 0.10, 0xf2f2f6)
        sphere(hx, hy + 0.58 + y_off, hz, 0.11, 0xffffff)
    elif hat_idx == 3:  # COWBOY HAT
        cyl(hx, hy + 0.24 + y_off, hz, 0.54, 0.05, 0x9c6634)
        cyl(hx, hy + 0.28 + y_off, hz, 0.30, 0.28, 0x865428)
        cyl(hx, hy + 0.29 + y_off, hz, 0.31, 0.05, 0x382010)
    elif hat_idx == 4:  # PARTY CONE
        cyl(hx, hy + 0.24 + y_off, hz, 0.32, 0.16, 0xff44aa)
        cyl(hx, hy + 0.40 + y_off, hz, 0.21, 0.16, 0xffdd22)
        cyl(hx, hy + 0.56 + y_off, hz, 0.11, 0.16, 0x44ddff)
        sphere(hx, hy + 0.74 + y_off, hz, 0.08, 0xffffff)
    elif hat_idx == 5:  # GOLD CROWN
        cyl(hx, hy + 0.24 + y_off, hz, 0.32, 0.12, 0xffcc22)
        for k in range(4):
            ang = k * (math.pi * 0.5)
            px, py, pz = rpos(hx, hy + 0.38 + y_off, hz, spin, math.cos(ang) * 0.24, 0.0, math.sin(ang) * 0.24)
            cube(px, py, pz, 0.10, 0.18, 0.10, 0xffdd44)
        sphere(hx, hy + 0.31 + y_off, hz + 0.30 * math.cos(spin), 0.06, 0xff2244)
    elif hat_idx == 6:  # BERET
        cyl(hx + 0.06, hy + 0.25 + y_off, hz, 0.42, 0.12, 0x222430)
        cube(hx + 0.06, hy + 0.39 + y_off, hz, 0.04, 0.08, 0.04, 0x222430)
    elif hat_idx == 7:  # HELMET
        sphere(hx, hy + 0.20 + y_off, hz, 0.41, 0xe8e8f0)
        cube(hx, hy + 0.24 + y_off, hz, 0.12, 0.42, 0.78, 0xd82828, 0.0, spin, 0.0)
    elif hat_idx == 8:  # PROPELLER HAT
        sphere(hx, hy + 0.22 + y_off, hz, 0.36, 0x33aaee)
        cyl(hx, hy + 0.54 + y_off, hz, 0.04, 0.10, 0x444444)
        cube(hx, hy + 0.63 + y_off, hz, 0.62, 0.03, 0.09, 0xffcc22, 0.0, t() * 14.0, 0.0)
    elif hat_idx == 9:  # BUCKET HAT
        cyl(hx, hy + 0.20 + y_off, hz, 0.46, 0.06, 0x448844)
        cyl(hx, hy + 0.26 + y_off, hz, 0.33, 0.22, 0x55a055)

def draw_hair(hair_idx, hx, hy, hz, spin):
    if hair_idx == 0:  # BALD
        sphere(hx + 0.10, hy + 0.28, hz + 0.10, 0.08, 0xffffff)
        return
    col = HAIRS[hair_idx][1]
    if hair_idx == 1:  # RED MOHAWK
        for k in range(-2, 3):
            px, py, pz = rpos(hx, hy + 0.36, hz, spin, 0.0, 0.05 - abs(k) * 0.03, k * 0.11)
            cube(px, py, pz, 0.10, 0.26, 0.11, col, 0.0, spin, 0.0)
    elif hair_idx == 2:  # AFRO
        sphere(hx, hy + 0.26, hz - 0.04, 0.44, col)
        sphere(hx - 0.24, hy + 0.20, hz, 0.24, col)
        sphere(hx + 0.24, hy + 0.20, hz, 0.24, col)
    elif hair_idx == 3:  # SPIKY
        for lx, ly, rz in ((-0.20, 0.34, 0.35), (0.0, 0.38, 0.0), (0.20, 0.34, -0.35)):
            px, py, pz = rpos(hx, hy, hz, spin, lx, ly, 0.04)
            cube(px, py, pz, 0.13, 0.24, 0.14, col, 0.0, spin, rz)
    elif hair_idx == 4:  # BLUE BOB
        sphere(hx, hy + 0.22, hz - 0.03, 0.39, col)
        for side in (-1, 1):
            px, py, pz = rpos(hx, hy, hz, spin, side * 0.32, 0.02, 0.02)
            cube(px, py, pz, 0.16, 0.36, 0.28, col, 0.0, spin, 0.0)
    elif hair_idx == 5:  # GREEN PUNK
        for k in range(5):
            ang = -0.8 + k * 0.4
            px, py, pz = rpos(hx, hy, hz, spin, math.sin(ang) * 0.24, 0.36, math.cos(ang) * 0.12 - 0.05)
            cube(px, py, pz, 0.11, 0.24, 0.11, col, 0.0, spin, -ang * 0.5)

def draw_face(s, hx, hy, hz, spin):
    skin_col = SKINS[s.skin_idx][1]
    cheek_col = lerp_col(skin_col, 0xff5577, 0.28)
    face_kind = FACES[s.face_idx][1]
    c = math.cos(spin)

    # Head sphere + jaw sphere (blow-it chunky style)
    sphere(hx, hy, hz, 0.36, skin_col)
    jx, jy, jz = rpos(hx, hy, hz, spin, 0.0, -0.17, 0.07)
    sphere(jx, jy, jz, 0.25, skin_col)

    # Ears
    for side in (-1, 1):
        ex, ey, ez = rpos(hx, hy, hz, spin, side * 0.36, 0.0, 0.02)
        sphere(ex, ey, ez, 0.09, skin_col)

    # Hair (always behind/around, full crown when hat removed or no hat)
    if s.hat_idx < 0 or s.hat_removed:
        draw_hair(s.hair_idx, hx, hy, hz, spin)
    if s.hat_idx >= 0 and not s.hat_removed:
        draw_hat(s.hat_idx, hx, hy, hz, spin, s.hat_pop)

    # If turned away, skip front facial features
    if c < -0.15:
        return

    # Cheeks
    for side in (-1, 1):
        ckx, cky, ckz = rpos(hx, hy, hz, spin, side * 0.21, -0.07, 0.25)
        sphere(ckx, cky, ckz, 0.10, cheek_col)
        if face_kind == "freckles":
            for fx_off, fy_off in ((-0.04, 0.02), (0.04, 0.02), (0.0, -0.03)):
                frx, fry, frz = rpos(hx, hy, hz, spin, side * 0.21 + fx_off, -0.06 + fy_off, 0.34)
                sphere(frx, fry, frz, 0.022, 0x6a3018)

    # Expressive Eyes & Brows
    eye_scale = 1.38 if face_kind == "bulge" else 1.0
    for side in (-1, 1):
        ex, ey, ez = rpos(hx, hy, hz, spin, side * 0.14, 0.10, 0.29)
        er = 0.068 * eye_scale
        sphere(ex, ey, ez, er, 0xfafcff)

        px, py, pz = rpos(hx, hy, hz, spin, side * 0.14, 0.09, 0.29 + er * 0.85)
        if face_kind == "cat":
            cube(px, py, pz, 0.026, 0.08, 0.03, 0x10141c)
        else:
            sphere(px, py, pz, 0.034 * (0.75 if face_kind == "bulge" else 1.0), 0x141822)

        # Blink or sleepy eyelids
        lid = 0.0
        if s.blink > 0.0:
            lid = 1.0
        elif face_kind == "sleepy":
            lid = 0.60
        if lid > 0.05:
            lx, ly, lz = rpos(hx, hy, hz, spin, side * 0.14, 0.10 + 0.05 - lid * 0.05, 0.33)
            cube(lx, ly, lz, 0.15, 0.08 * lid, 0.06, skin_col, 0.0, spin, 0.0)

        # Eyebrows
        if face_kind != "unibrow":
            brz = side * (0.20 if s.grabbed else -0.10)
            bx, by, bz = rpos(hx, hy, hz, spin, side * 0.14, 0.20, 0.32)
            cube(bx, by, bz, 0.13, 0.035, 0.04, 0x281c18, 0.0, spin, brz)

    if face_kind == "unibrow":
        bx, by, bz = rpos(hx, hy, hz, spin, 0.0, 0.20, 0.33)
        cube(bx, by, bz, 0.38, 0.055, 0.05, 0x1e1410, 0.0, spin, 0.0)

    if face_kind == "glasses":
        for side in (-1, 1):
            gx, gy, gz = rpos(hx, hy, hz, spin, side * 0.15, 0.10, 0.36)
            cube(gx, gy, gz, 0.17, 0.13, 0.03, 0x181a24, 0.0, spin, 0.0)
            cube(gx, gy, gz + 0.01, 0.12, 0.08, 0.03, 0x88ddff, 0.0, spin, 0.0)
        gx, gy, gz = rpos(hx, hy, hz, spin, 0.0, 0.11, 0.36)
        cube(gx, gy, gz, 0.08, 0.03, 0.03, 0x181a24, 0.0, spin, 0.0)

    # Chunky Nose (blow-it style)
    nx, ny, nz = rpos(hx, hy, hz, spin, 0.0, -0.01, 0.36)
    if face_kind == "clown":
        sphere(nx, ny, nz + 0.03, 0.11, 0xff1c28)
    elif face_kind == "cat":
        cube(nx, ny, nz + 0.02, 0.07, 0.05, 0.05, 0xff5588)
    else:
        nose_col = lerp_col(skin_col, 0xff5566, 0.25)
        cube(nx, ny + 0.04, nz - 0.02, 0.08, 0.12, 0.08, nose_col, -0.2, spin, 0.0)
        sphere(nx, ny - 0.02, nz + 0.03, 0.075, nose_col)

    if face_kind == "cat":
        for side in (-1, 1):
            for wy in (-0.03, -0.07):
                wx, w_y, wz = rpos(hx, hy, hz, spin, side * 0.22, wy, 0.32)
                cube(wx, w_y, wz, 0.16, 0.018, 0.02, 0x181822, 0.0, spin, side * wy * 1.4)

    # Mustache / Beard
    if face_kind == "stache":
        mx, my, mz = rpos(hx, hy, hz, spin, 0.0, -0.10, 0.35)
        cube(mx, my, mz, 0.26, 0.06, 0.06, 0x382012, 0.0, spin, 0.0)
        for side in (-1, 1):
            sx, s_y, sz = rpos(hx, hy, hz, spin, side * 0.15, -0.09, 0.34)
            sphere(sx, s_y, sz, 0.045, 0x382012)
    elif face_kind == "beard":
        bx, by, bz = rpos(hx, hy, hz, spin, 0.0, -0.20, 0.22)
        sphere(bx, by, bz, 0.26, 0x382418)

    # Mouth
    mx, my, mz = rpos(hx, hy, hz, spin, 0.0, -0.17, 0.32)
    if s.grabbed:
        sphere(mx, my, mz + 0.02, 0.075, 0x481018)
    elif face_kind == "buck":
        cube(mx, my, mz + 0.02, 0.14, 0.04, 0.04, 0x58141c, 0.0, spin, 0.0)
        cube(mx - 0.025, my - 0.02, mz + 0.04, 0.035, 0.055, 0.03, 0xffffff, 0.0, spin, 0.0)
        cube(mx + 0.025, my - 0.02, mz + 0.04, 0.035, 0.055, 0.03, 0xffffff, 0.0, spin, 0.0)
    elif face_kind == "clown":
        cube(mx, my, mz + 0.03, 0.22, 0.06, 0.04, 0xff2238, 0.0, spin, 0.0)
        cube(mx, my, mz + 0.04, 0.16, 0.03, 0.04, 0xffffff, 0.0, spin, 0.0)
    else:
        cube(mx, my, mz + 0.02, 0.13, 0.032, 0.04, 0x5c1820, 0.0, spin, 0.0)

def draw_suspect(s):
    sx, sy, sz = s.x, s.y, s.z
    bob = math.sin(t() * 2.5 + s.slot * 1.3) * 0.02 if not s.trap_fall else 0.0
    if s.head_shake > 0.0:
        sx += math.sin(s.head_shake * 40.0) * 0.05
    spin = s.spin
    c = math.cos(spin)
    skin_col = SKINS[s.skin_idx][1]

    # Shoes & Legs / Pants
    p_name, p_col, p_style, p_acc, _ = PANTS[s.pants_idx]
    for side in (-1, 1):
        fx, fy, fz = rpos(sx, sy, sz, spin, side * 0.16, 0.06, 0.05)
        cube(fx, fy, fz, 0.20, 0.12, 0.30, 0x1e2028, 0.0, spin, 0.0)
        if p_style == "shorts":
            # Bare lower leg + shorts upper
            lx, ly, lz = rpos(sx, sy, sz, spin, side * 0.16, 0.28, 0.0)
            cube(lx, ly, lz, 0.16, 0.32, 0.16, skin_col, 0.0, spin, 0.0)
            ux, uy, uz = rpos(sx, sy, sz, spin, side * 0.16, 0.56, 0.0)
            cube(ux, uy, uz, 0.24, 0.30, 0.24, p_col, 0.0, spin, 0.0)
        else:
            lx, ly, lz = rpos(sx, sy, sz, spin, side * 0.16, 0.42, 0.0)
            cube(lx, ly, lz, 0.23, 0.58, 0.23, p_col, 0.0, spin, 0.0)
            if p_style == "stripe":
                stx, sty, stz = rpos(sx, sy, sz, spin, side * 0.28, 0.42, 0.0)
                cube(stx, sty, stz, 0.03, 0.56, 0.08, p_acc, 0.0, spin, 0.0)
            elif p_style == "cuff":
                cfx, cfy, cfz = rpos(sx, sy, sz, spin, side * 0.16, 0.17, 0.0)
                cube(cfx, cfy, cfz, 0.25, 0.09, 0.25, p_acc, 0.0, spin, 0.0)

    # Waist
    wx, wy, wz = rpos(sx, sy, sz, spin, 0.0, 0.72, 0.0)
    cube(wx, wy, wz, 0.62, 0.14, 0.32, p_col, 0.0, spin, 0.0)

    # Torso (bare skin when shirt_idx < 0 OR torso_inspected)
    show_shirt = (s.shirt_idx >= 0) and (not s.torso_inspected)
    torso_col = SHIRTS[s.shirt_idx][1] if show_shirt else skin_col
    tx, ty, tz = rpos(sx, sy, sz, spin, 0.0, 1.07 + bob, 0.0)
    cube(tx, ty, tz, 0.66, 0.64, 0.34, torso_col, 0.0, spin, 0.0)

    if p_style == "susp" and c >= 0.0:
        for side in (-1, 1):
            spx, spy, spz = rpos(sx, sy, sz, spin, side * 0.18, 1.07 + bob, 0.18)
            cube(spx, spy, spz, 0.06, 0.64, 0.03, p_acc, 0.0, spin, 0.0)

    if show_shirt:
        _, _, sh_style, sh_acc, _ = SHIRTS[s.shirt_idx]
        if sh_style == "stripe_h" and c >= 0.0:
            for k in (-1, 0, 1):
                stx, sty, stz = rpos(sx, sy, sz, spin, 0.0, 1.07 + k * 0.18 + bob, 0.18)
                cube(stx, sty, stz, 0.67, 0.06, 0.02, sh_acc, 0.0, spin, 0.0)
        elif sh_style == "polka" and c >= 0.0:
            for px_o, py_o in ((-0.16, 0.14), (0.14, 0.12), (-0.02, -0.02), (-0.18, -0.16), (0.16, -0.15)):
                dx, dy, dz = rpos(sx, sy, sz, spin, px_o, 1.07 + py_o + bob, 0.18)
                sphere(dx, dy, dz, 0.055, sh_acc)
        elif sh_style == "tie" and c >= 0.0:
            dx, dy, dz = rpos(sx, sy, sz, spin, 0.0, 1.06 + bob, 0.18)
            cube(dx, dy, dz, 0.10, 0.42, 0.03, sh_acc, 0.0, spin, 0.0)
        elif sh_style == "vest" and c >= 0.0:
            dx, dy, dz = rpos(sx, sy, sz, spin, 0.0, 1.07 + bob, 0.18)
            cube(dx, dy, dz, 0.22, 0.62, 0.03, sh_acc, 0.0, spin, 0.0)
        elif sh_style == "chevron" and c >= 0.0:
            dx, dy, dz = rpos(sx, sy, sz, spin, 0.0, 1.07 + bob, 0.18)
            cube(dx, dy, dz, 0.42, 0.08, 0.03, sh_acc, 0.0, spin, 0.35)
            cube(dx, dy, dz, 0.42, 0.08, 0.03, sh_acc, 0.0, spin, -0.35)
        elif sh_style == "logo" and c >= 0.0:
            dx, dy, dz = rpos(sx, sy, sz, spin, 0.0, 1.12 + bob, 0.18)
            sphere(dx, dy, dz, 0.12, sh_acc)
    else:
        # Bare front belly button or back tattoo
        if c >= 0.0:
            bx, by, bz = rpos(sx, sy, sz, spin, 0.0, 0.88 + bob, 0.18)
            sphere(bx, by, bz, 0.025, lerp_col(skin_col, 0x000000, 0.35))
        else:
            # Turned around -> Back Tattoo clearly facing +Z camera!
            bx, by, bz = rpos(sx, sy, sz, spin, 0.0, 1.10 + bob, -0.20)
            draw_tattoo(s.back_tat, bx, by, bz, 1.45)

    # Arms & Hands
    sleeve_col = torso_col if show_shirt else skin_col
    for side in (-1, 1):
        shx, shy, shz = rpos(sx, sy, sz, spin, side * 0.43, 1.30 + bob, 0.0)
        if s.grabbed or s.trap_fall:
            # Flailing arms up in panic!
            flail = math.sin(t() * 20.0 + side * 2.0) * 0.15
            hx, hy, hz = rpos(sx, sy, sz, spin, side * 0.62, 1.72 + flail, 0.12)
            tube(shx, shy, shz, hx, hy, hz, 0.09, skin_col)
            sphere(hx, hy, hz, 0.11, skin_col)
        else:
            elx, ely, elz = rpos(sx, sy, sz, spin, side * 0.48, 0.96 + bob, 0.05 + s.hands_up * 0.25)
            hdx, hdy, hdz = rpos(sx, sy, sz, spin,
                                 lerp(side * 0.50, side * 0.42, s.hands_up),
                                 lerp(0.68 + bob, 1.08 + bob, s.hands_up),
                                 lerp(0.06, 0.72, s.hands_up))
            tube(shx, shy, shz, elx, ely, elz, 0.095, sleeve_col)
            tube(elx, ely, elz, hdx, hdy, hdz, 0.085, skin_col)
            if s.hands_up > 0.25 and c >= 0.0:
                # Raised flat palm facing camera with Hand Tattoo!
                cube(hdx, hdy, hdz, 0.26, 0.30, 0.08, skin_col)
                draw_tattoo(s.hand_tat, hdx, hdy, hdz + 0.05, 0.75)
            else:
                sphere(hdx, hdy, hdz, 0.10, skin_col)

    # Neck & Expressive Face
    cyl(sx, sy + 1.36 + bob, sz, 0.13, 0.24, skin_col)
    draw_face(s, sx, sy + 1.88 + bob, sz, spin)

def draw_octopus(ox, oy, oz, gx, gy, gz, grab_amt):
    # Giant purple/pink dome head
    purple = 0x9b30c8
    pink = 0xd654dc
    dark = 0x5c1480
    bob = math.sin(t() * 6.0) * 0.08

    sphere(ox, oy + 1.55 + bob, oz, 0.88, purple)
    sphere(ox + 0.10, oy + 2.02 + bob, oz - 0.12, 0.66, pink)
    sphere(ox, oy + 0.85 + bob, oz, 0.62, dark)

    # Head spots
    for dx, dy, dz, r in ((-0.45, 2.05, 0.35, 0.14), (0.42, 1.95, 0.45, 0.12), (-0.15, 2.38, 0.30, 0.11)):
        sphere(ox + dx, oy + dy + bob, oz + dz, r, 0xf288e8)

    # Angry Eyes
    for side in (-1, 1):
        ex = ox - 0.12 + side * 0.28
        ey = oy + 1.32 + bob
        ez = oz + 0.72
        sphere(ex, ey, ez, 0.19, 0xfff4c2)
        sphere(ex - 0.04, ey - 0.01, ez + 0.15, 0.075, 0x180820)
        cube(ex, ey + 0.18, ez + 0.08, 0.34, 0.09, 0.10, dark, 0.0, 0.0, -side * 0.38)

    # Angry mouth
    cube(ox - 0.10, oy + 0.96 + bob, oz + 0.66, 0.32, 0.09, 0.12, 0x2a0836)

    # 8 waving tube tentacles
    for k in range(8):
        ang = -2.2 + k * 0.62
        ax = ox + math.cos(ang) * 0.48
        ay = oy + 0.62 + bob
        az = oz + math.sin(ang) * 0.36
        if k >= 5 and grab_amt > 0.05:
            # Grabbing tentacles wrap around suspect!
            tx = lerp(ox - 0.9, gx + (k - 6) * 0.12, grab_amt)
            ty = lerp(0.8, gy + 0.95 + (k - 5) * 0.25, grab_amt)
            tz = lerp(oz + 0.2, gz + (0.22 if k != 6 else -0.22), grab_amt)
            mx = (ax + tx) * 0.5
            my = (ay + ty) * 0.5 + math.sin(t() * 10.0 + k) * 0.22
            mz = (az + tz) * 0.5 + 0.25
            tube(ax, ay, az, mx, my, mz, 0.13, purple)
            tube(mx, my, mz, tx, ty, tz, 0.09, pink)
        else:
            phase = t() * 7.5 + k * 0.9
            px, py, pz = ax, ay, az
            for seg in range(1, 4):
                f = seg / 3.0
                nx = ox + math.cos(ang) * (0.65 + f * 0.95) + math.sin(phase + seg) * 0.20
                ny = max(0.08, ay - f * 0.58 + math.cos(phase + seg * 1.2) * 0.14)
                nz = oz + math.sin(ang) * (0.45 + f * 0.70) + math.cos(phase) * 0.12
                tube(px, py, pz, nx, ny, nz, 0.14 - f * 0.08, purple if seg < 3 else pink)
                px, py, pz = nx, ny, nz

# --- HUD & SCREENS ---

def draw_hud():
    # Top Clue Clipboard
    rect(4, 3, 312, 46, 0xe8101624)
    rect(4, 3, 312, 2, 0x4488cc)
    rect(4, 47, 312, 2, 0x4488cc)

    stext(f"ROUND {g.round}/3", 10, 8, 0xffd244, small=True)
    stext(f"SCORE {g.score}", 10, 21, 0x66ff88, small=True)
    stext(f"TIME {int(g.round_time)}S", 10, 34, 0xa8c0dc, small=True)

    # 2 Clues prominently displayed with high contrast
    rect(82, 6, 230, 40, 0x1a243a)
    rect(82, 6, 230, 11, 0x2c4268)
    ui_ctext("CASE FILE - IDENTIFY TARGET", 8, 0xd8ecff, cx=197, small=True, shadow=False)
    ui_text("CLUE 1: " + g.clues[0], 88, 19, 0xffffff, small=False)
    ui_text("CLUE 2: " + g.clues[1], 88, 32, 0xffe066, small=False)

    # Suspect PICK buttons & inspection feedback labels
    for i in range(5):
        s = g.suspects[i]
        px, py = project_pt(SLOT_X[i], 0.0, 0.0)
        bx = int(px - 22)
        by = int(py + 8)
        focused = (i == g.focus_idx) and (g.state == "play")
        hovered = (g.hover_info is not None and g.hover_info[0] == i and g.hover_info[1] == "pick")
        bg = 0xffd828 if hovered else (0x2c68c8 if focused else 0x1e283c)
        fg = 0x101420 if hovered else 0xffffff
        rect(bx, by, 44, 15, bg)
        rect(bx, by, 44, 1, 0x88b8ff)
        ui_ctext(f"PICK #{i + 1}", by + 4, fg, cx=bx + 22, small=True, shadow=not hovered)

        # Floating revealed info above head
        if s.msg_t > 0.0:
            hx, hy = project_pt(s.x, s.y + 2.35, s.z)
            mw = text_width(s.msg, small=True) + 10
            mx = clamp(int(hx - mw * 0.5), 4, 316 - mw)
            my = max(51, int(hy - 15))
            rect(mx, my, mw, 13, 0xf0101420)
            rect(mx, my, mw, 1, 0xffee55)
            ui_ctext(s.msg, my + 3, 0xffee55, cx=mx + mw // 2, small=True)

    # Hover tooltip & bottom hint bar
    if g.state == "play" and g.hover_info is not None:
        idx, part = g.hover_info
        label = {"head": "CLICK: HAT/HAIR", "torso": "CLICK: SHIRT/BACK", "hands": "CLICK: HAND TAT", "pick": f"SELECT #{idx+1}"}[part]
        tw = text_width(label, small=True) + 8
        hx = clamp(int(mouse_x() - tw * 0.5), 4, 316 - tw)
        hy = clamp(int(mouse_y() - 15), 51, 208)
        rect(hx, hy, tw, 12, 0xf00c1018)
        ui_ctext(label, hy + 2, 0x66ffee, cx=hx + tw // 2, small=True)

    rect(0, 224, 320, 16, 0xe80c101a)
    ctext("CLICK HEAD/TORSO/HANDS TO INSPECT - PICK # OR 1-5+ENTER", 228, 0xd8e8ff, small=True)

def _draw():
    cls(0x161b28)
    cam(CAM_X, CAM_Y, CAM_Z, CAM_TX, CAM_TY, CAM_TZ, CAM_FOV)
    light(0.3, 0.8, 0.6, 0.45)

    draw_room()
    for s in g.suspects:
        draw_suspect(s)

    if g.state == "title" or g.state == "cut_octo_in" or g.state == "cut_octo_drag":
        gx = g.suspects[g.picked_idx].x if g.picked_idx >= 0 else 0.0
        gy = g.suspects[g.picked_idx].y if g.picked_idx >= 0 else 0.0
        gz = g.suspects[g.picked_idx].z if g.picked_idx >= 0 else 0.0
        draw_octopus(g.octo_x, g.octo_y, g.octo_z, gx, gy, gz, g.grab_amt)

    if g.state == "title":
        rect(28, 4, 264, 48, 0xd8101422)
        rect(28, 4, 264, 2, 0xffd244)
        rect(28, 50, 264, 2, 0xffd244)
        ctext("LINEUP", 9, 0xffd244)
        ctext("INSPECT SUSPECTS. FIND THE CULPRIT.", 25, 0xe8f0ff, small=True)
        ctext("THE OCTOPUS TAKES WHOEVER YOU PICK!", 36, 0xff88ee, small=True)

        rect(48, 198, 224, 34, 0xd8101422)
        ctext("CLICK OR PRESS SPACE TO START", 204, 0x66ff88, small=True)
        if g.best > 0:
            ctext(f"BEST SCORE: {g.best}", 217, 0xffd244, small=True)
        else:
            ctext("3 ROUNDS - CLICK PARTS TO INSPECT", 217, 0x9ab0d0, small=True)
        return

    if g.state == "verb":
        ui_verb_flash("PICK 'EM!", "INSPECT SUSPECTS & SPOT THE CULPRIT", g.verb_t / 0.9)
        return

    if g.state == "over":
        rect(36, 46, 248, 148, 0xe8101424)
        rect(36, 46, 248, 2, 0xffd244)
        rect(36, 192, 248, 2, 0xffd244)
        ctext("CASE CLOSED!", 58, 0xffd244)
        ctext(f"CULPRITS CAUGHT: {g.correct_count} / 3", 86, 0x66ffee, small=True)
        ctext(f"TOTAL TIME: {int(g.total_time)}S", 102, 0xd0e0f8, small=True)
        ctext(f"FINAL SCORE: {g.score}", 122, 0x66ff88)
        ctext(f"BEST: {g.best}", 144, 0xffcc44, small=True)
        if not challenge_mode():
            ctext("CLICK / SPACE / R TO PLAY AGAIN", 172, 0xffffff, small=True)
        return

    draw_hud()

    if g.state in ("cut_octo_in", "cut_octo_drag", "cut_trapdoor"):
        rect(48, 194, 224, 22, 0xe8101420)
        if g.state == "cut_octo_in":
            ctext("HERE COMES THE OCTOPUS!", 201, 0xff77ee, small=True)
        elif g.state == "cut_octo_drag":
            col = 0x66ff88 if g.verdict_ok else 0xff5555
            ctext(g.verdict_msg, 201, col, small=True)
        else:
            ctext("DROP THE REST!", 201, 0xffd244, small=True)
