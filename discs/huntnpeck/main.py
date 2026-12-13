# HUNT N PECK
# You are a tiny frog on a retro keyboard in front of an old-school CRT!
# Mash Arrow Keys (or WASD/Pad) one hop at a time, press SPACE to peck a key,
# then hop to ENTER to submit the word before the red bar fills the screen!
# Built by dingle
import math
from pyx_ui import ui_verb_flash
from pyx_score import endurance_score, fmt_detail

# ------------------------------------------------------------------ config
CRT_SCALE = 1.12
CRT_Z = -1.55
CRT_Y = 0.04

# Exact local bounds of the CRT screen glass opening in models/crt.txt
CRT_GL_X = 1.93 * CRT_SCALE
CRT_GL_BOT = CRT_Y + 0.73 * CRT_SCALE
CRT_GL_TOP = CRT_Y + 2.51 * CRT_SCALE
CRT_GL_Z = CRT_Z + 0.135 * CRT_SCALE

# Playable QWERTY rows: (label, action, x_center, width)
# Row 0: Q..P + BS (Backspace)
# Row 1: A..L + ENT (Enter)
# Row 2: Z..M
KEY_PITCH = 0.52
ROW_Z = [0.36, 0.92, 1.48]
ROW_Y = [0.42, 0.36, 0.30]

ROW_SPECS = [
    [(ch, ch, -2.72 + i * KEY_PITCH, 0.45) for i, ch in enumerate("QWERTYUIOP")]
    + [("BS", "BS", 2.58, 0.66)],
    [(ch, ch, -2.54 + i * KEY_PITCH, 0.45) for i, ch in enumerate("ASDFGHJKL")]
    + [("ENT", "ENTER", 2.42, 0.98)],
    [(ch, ch, -2.28 + i * KEY_PITCH, 0.45) for i, ch in enumerate("ZXCVBNM")],
]

# Decorative outer/modifier keys so the keyboard looks like a complete 90s beige board
DECO_KEYS = [
    # (x, y_top, z, w, d, col)
    (-3.04, ROW_Y[1], ROW_Z[1], 0.44, 0.45, 0xbab29e),  # CAPS
    (-2.90, ROW_Y[2], ROW_Z[2], 0.66, 0.45, 0xbab29e),  # L-SHIFT
    (1.36, ROW_Y[2], ROW_Z[2], 0.45, 0.45, 0xc8c0ac),   # ,
    (1.88, ROW_Y[2], ROW_Z[2], 0.45, 0.45, 0xc8c0ac),   # .
    (2.55, ROW_Y[2], ROW_Z[2], 0.76, 0.45, 0xbab29e),   # R-SHIFT
    (-2.86, 0.24, 2.02, 0.62, 0.44, 0xbab29e),          # L-CTRL
    (-2.12, 0.24, 2.02, 0.56, 0.44, 0xbab29e),          # L-ALT
    (0.00, 0.24, 2.02, 3.05, 0.44, 0xd4ccb8),           # SPACEBAR
    (2.04, 0.24, 2.02, 0.56, 0.44, 0xbab29e),           # R-ALT
    (2.74, 0.24, 2.02, 0.62, 0.44, 0xbab29e),           # R-CTRL
]

# Curated word tiers: gets longer and harder as you progress!
WORD_TIERS = [
    # Tier 0: 3 letters
    [
        "HOP", "BUG", "FLY", "BOG", "PAD", "LOG", "MUD", "NET",
        "RED", "CRT", "KEY", "DOT", "FOX", "JAM", "ZIP", "CAT",
        "DOG", "SUN", "TAP", "CUP", "ANT", "OWL", "BEE", "WEB",
    ],
    # Tier 1: 4 letters
    [
        "FROG", "TOAD", "POND", "LILY", "JUMP", "PECK", "HUNT", "TYPE",
        "BYTE", "DISK", "GLOW", "BEEP", "BOOT", "CODE", "DATA", "MASH",
        "FAST", "LEAP", "MOSS", "REED", "WORM", "CHIP", "TUBE", "SCAN",
    ],
    # Tier 2: 5 letters
    [
        "CROAK", "SWAMP", "MARSH", "ENTER", "SHIFT", "SPACE", "PIXEL", "RETRO",
        "LASER", "BYTES", "SHELL", "CLICK", "CLACK", "GREEN", "PULSE", "DRIVE",
        "AUDIO", "INPUT", "LOGIC", "CLOCK", "CRASH", "TURBO", "SLIME", "CREEK",
    ],
    # Tier 3: 6 letters
    [
        "RIBBIT", "FLOPPY", "CURSOR", "SCREEN", "BUFFER", "TYPING", "PUDDLE", "TONGUE",
        "HOPPER", "BUTTON", "SIGNAL", "MEMORY", "SYSTEM", "BINARY", "KERNEL", "QWERTY",
        "SOCKET", "SWITCH", "SPRING", "MATRIX", "VECTOR", "RENDER", "OUTPUT", "GLITCH",
    ],
    # Tier 4: 7 letters
    [
        "TADPOLE", "MONITOR", "CONSOLE", "CIRCUIT", "VOLTAGE", "COMPILE", "SCANNER", "DESKTOP",
        "NETWORK", "DISPLAY", "COMMAND", "DIGITAL", "VIRTUAL", "BOOTING", "LOADING", "PROGRAM",
        "CAPTURE", "JUMPING", "PECKING", "WETLAND", "CRICKET", "FLICKER", "MODULAR", "POINTER",
    ],
    # Tier 5: 8 letters
    [
        "KEYBOARD", "BULLFROG", "PHOSPHOR", "TERMINAL", "COMPUTER", "HARDWARE", "SOFTWARE", "PROTOCOL",
        "SCANLINE", "OVERFLOW", "DOWNLOAD", "REGISTER", "COMPILER", "DEBUGGER", "DATABASE", "DOCUMENT",
        "MAGNETIC", "SPELLING", "TELETYPE", "JOYSTICK", "GRAPHICS", "SPECTRUM", "ASSEMBLY", "FUNCTION",
    ],
    # Tier 6: 9 letters
    [
        "AMPHIBIAN", "MAINFRAME", "KEYSTROKE", "BACKSPACE", "PROCESSOR", "BANDWIDTH", "ALGORITHM", "EMULATION",
        "INTERFACE", "CLIPBOARD", "MICROCHIP", "OVERCLOCK", "FIREWALLS", "HYPERLINK", "BYTECODES", "MEGABYTES",
        "LIGHTNING", "CARTESIAN", "TERMINALS", "KEYBOARDS", "CLOCKWORK", "TELEMETRY", "SUBSYSTEM", "INTERLOCK",
    ],
    # Tier 7: 10 letters
    [
        "MECHANICAL", "PERIPHERAL", "TYPEWRITER", "EXECUTABLE", "SUBROUTINE", "TERMINATOR", "RESOLUTION", "ENCRYPTION",
        "CONVERSION", "HYPERDRIVE", "SCREENSHOT", "CONTROLLER", "TELEVISION", "SUPERSONIC", "FRAMEWORKS", "OSCILLATOR",
        "TRANSDUCER", "BIOSYSTEMS", "CATHODERAY", "MICROPHONE",
    ],
    # Tier 8: 11-13 letters (endless endgame!)
    [
        "MOTHERBOARD", "PROGRAMMING", "ELECTRICITY", "COMPUTATION", "DEVELOPMENT", "PERFORMANCE", "SYNCHRONIZE",
        "COMPRESSION", "DIAGNOSTICS", "MICROSECOND", "TRANSMITTER", "CYBERNETICS", "MULTITASKING", "OVERCLOCKING",
        "SUPERCOMPUTER", "DEFRAGMENTING", "TROUBLESHOOT", "INTERCONNECT", "ACCELERATION", "MICROPROCESSOR",
    ],
]

# Crisp 5x7 pixel-art bitmap font for big glowing CRT monitor letters!
FONT_5X7 = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


class Obj:
    pass


g = Obj()
g.best_words = 0
g.best_score = 0


# ------------------------------------------------------------------ math helpers
def clamp(v, lo, hi):
    if v < lo:
        return lo
    if v > hi:
        return hi
    return v


def lerp(a, b, f):
    return a + (b - a) * f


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


def mix_col(c1, c2, f):
    f = clamp(f, 0.0, 1.0)
    r1, g1, b1 = (c1 >> 16) & 255, (c1 >> 8) & 255, c1 & 255
    r2, g2, b2 = (c2 >> 16) & 255, (c2 >> 8) & 255, c2 & 255
    r = int(r1 + (r2 - r1) * f)
    gr = int(g1 + (g2 - g1) * f)
    b = int(b1 + (b2 - b1) * f)
    return (r << 16) | (gr << 8) | b


# ------------------------------------------------------------------ keyboard build
def build_keys():
    rows = []
    for r_idx, spec in enumerate(ROW_SPECS):
        row = []
        for c_idx, item in enumerate(spec):
            label, action, x, w = item
            k = Obj()
            k.row = r_idx
            k.col = c_idx
            k.label = label
            k.action = action
            k.x = x
            k.y = ROW_Y[r_idx]
            k.z = ROW_Z[r_idx]
            k.w = w
            k.d = 0.45
            k.press = 0.0        # 0..1 physical depression
            k.flash = 0.0        # 0..1 glow timer
            k.flash_col = 0x7cff96
            row.append(k)
        rows.append(row)
    return rows


def cur_key():
    return g.keys[g.row][g.col]


# ------------------------------------------------------------------ word generator
def tier_for_word_num(n):
    # Every 2 words steps up a length: W1-2=3L, W3-4=4L, W5-6=5L ... W17+=11-14L!
    return min(n // 2, len(WORD_TIERS) - 1)


def pick_next_word():
    tier = tier_for_word_num(g.words_done)
    pool = WORD_TIERS[tier]
    # Avoid repeating recent words
    candidates = [w for w in pool if w not in g.used_words]
    if not candidates:
        candidates = pool
    word = candidates[int(rnd(len(candidates)))]
    g.used_words.append(word)
    if len(g.used_words) > 20:
        g.used_words.pop(0)
    g.target = word
    g.typed = ""
    # Tight red-bar fill time: brisk from word 1, and gets much tighter as words grow longer!
    base = 6.2 + len(word) * 0.65
    scale = max(0.38, 1.0 - g.words_done * 0.028)
    g.fill_duration = max(4.2, base * scale)
    g.word_appear_t = t()


# ------------------------------------------------------------------ lifecycle
def _init():
    clear_fx()
    stop_sounds()
    g.crt = map_thing("crt")
    g.lamp = map_thing("lamp")
    g.mug = map_thing("mug")
    g.floppies = map_thing("floppies")

    g.keys = build_keys()
    g.state = "title"
    g.cam_pos = (0.0, 3.65, 5.15)
    g.cam_tgt = (0.0, 1.15, -0.35)
    g.cam_fov = 48.0

    # Frog position (start on 'G', dead center of home row!)
    g.row = 1
    g.col = 4
    k = cur_key()
    g.fx = k.x
    g.fy = k.y
    g.fz = k.z
    g.hop_from = (k.x, k.y, k.z)
    g.hop_to = (k.x, k.y, k.z)
    g.hop_t = 1.0
    g.hop_dur = 0.11
    g.face = 0.0
    g.target_face = 0.0
    g.frog_anim = "idle"
    g.frog_anim_t = 0.0

    # Game progress
    g.words_done = 0
    g.score = 0
    g.streak = 0
    g.longest = ""
    g.used_words = []
    g.target = "FROG"
    g.typed = ""
    g.fill = 0.0
    g.fill_duration = 14.0
    g.draining = False
    g.drain_from = 0.0
    g.drain_t = 0.0

    # Feedback timers
    g.shake = 0.0
    g.crt_flash = 0.0
    g.crt_flash_col = 0x7cff96
    g.status_msg = ""
    g.status_col = 0x7cff96
    g.status_t = -10.0
    g.popup_msg = ""
    g.popup_t = -10.0
    g.alarm_next = 0.0
    g.over_t = 0.0
    g.verb_t = 0.0
    g.word_appear_t = t()
    g.title_hop_t = t() + 0.9

    music("bgm", 0.55)
    if challenge_mode():
        start_game()
        g.state = "verb"
        g.verb_t = 0.0


def start_game():
    if challenge_mode():
        seed_rnd(challenge_seed())
    clear_fx()
    g.state = "play"
    g.words_done = 0
    g.score = 0
    g.streak = 0
    g.longest = ""
    g.used_words = []
    g.fill = 0.0
    g.draining = False
    g.shake = 0.0
    g.crt_flash = 0.25
    g.crt_flash_col = 0x7cff96
    g.status_msg = "MASH ARROWS + SPACE!"
    g.status_col = 0x7cff96
    g.status_t = t()
    g.popup_t = -10.0
    g.alarm_next = 0.0

    # Reset keys & frog to center 'G'
    for row in g.keys:
        for k in row:
            k.press = 0.0
            k.flash = 0.0
    g.row = 1
    g.col = 4
    k = cur_key()
    g.fx, g.fy, g.fz = k.x, k.y, k.z
    g.hop_from = (k.x, k.y, k.z)
    g.hop_to = (k.x, k.y, k.z)
    g.hop_t = 1.0
    g.face = 0.0
    g.target_face = 0.0
    g.frog_anim = "idle"
    g.frog_anim_t = t()

    pick_next_word()
    sfx("word_clear", 0.72)
    music("bgm", 0.62)


def show_status(msg, col=0x7cff96):
    g.status_msg = msg
    g.status_col = col
    g.status_t = t()


# ------------------------------------------------------------------ frog movement
def hop_to(nr, nc):
    k_old = cur_key()
    g.row = nr
    g.col = nc
    k_new = cur_key()

    g.hop_from = (g.fx, g.fy, g.fz)
    g.hop_to = (k_new.x, k_new.y, k_new.z)
    g.hop_t = 0.0
    g.hop_dur = 0.105

    dx = k_new.x - k_old.x
    dz = k_new.z - k_old.z
    if abs(dx) > 0.01 or abs(dz) > 0.01:
        # Turn gently toward hop direction while staying mostly facing the CRT (-Z)
        g.target_face = clamp(math.degrees(math.atan2(dx, -dz)) * 0.45, -48.0, 48.0)

    g.frog_anim = "hop"
    g.frog_anim_t = t()
    sfx("hop", 0.62)
    burst("hop_dust", k_old.x, k_old.y + 0.04, k_old.z, 0.75)


def try_move(dr, dc):
    if dr == 0:
        nc = g.col + dc
        if 0 <= nc < len(g.keys[g.row]):
            hop_to(g.row, nc)
            return
    else:
        nr = g.row + dr
        if 0 <= nr < len(g.keys):
            cur_x = cur_key().x
            best_c = -1
            best_d = 999.0
            for c_idx, cand in enumerate(g.keys[nr]):
                d = abs(cand.x - cur_x)
                if d < best_d:
                    best_d = d
                    best_c = c_idx
            # Only hop vertically to an adjacent key (prevents teleporting from ENT to M)
            if best_c >= 0 and best_d <= 1.25:
                hop_to(nr, best_c)
                return
    # Edge bump feedback
    sfx("bump", 0.50)
    g.shake = max(g.shake, 0.04)


def peck_current_key():
    k = cur_key()
    # Snap frog cleanly onto keycap if mid-hop so stomping feels ultra-crisp!
    g.fx, g.fy, g.fz = k.x, k.y, k.z
    g.hop_t = 1.0
    g.target_face = 0.0
    k.press = 1.0
    g.frog_anim = "peck"
    g.frog_anim_t = t()

    act = k.action
    if act == "BS":
        sfx("clack", 0.78)
        sfx("bs", 0.68)
        k.flash = 1.0
        k.flash_col = 0xffc850
        if len(g.typed) > 0:
            g.typed = g.typed[:-1]
            burst("hop_dust", k.x, k.y + 0.06, k.z, 0.9)
            show_status("BACKSPACE", 0xffd060)
        return

    if act == "ENTER":
        sfx("enter", 0.95)
        if g.typed == g.target:
            # WORD COMPLETE! Drain red loading bar all the way back down to the bottom!
            g.words_done += 1
            g.streak += 1
            if len(g.target) > len(g.longest):
                g.longest = g.target
            speed_bonus = int((1.0 - g.fill) * 100.0)
            pts = len(g.target) * 50 + speed_bonus + g.streak * 15
            g.score += pts
            if g.words_done > g.best_words:
                g.best_words = g.words_done
            if g.score > g.best_score:
                g.best_score = g.score

            k.flash = 1.0
            k.flash_col = 0x7cff96
            g.crt_flash = 0.42
            g.crt_flash_col = 0x7cff96
            g.shake = 0.14
            g.frog_anim = "celebrate"
            g.frog_anim_t = t()

            # Smooth fast drain back to 0.0!
            g.draining = True
            g.drain_from = g.fill
            g.drain_t = 0.0

            sfx("word_clear", 0.88)
            burst("word_win", k.x, k.y + 0.12, k.z, 1.0)
            burst("word_win", 0.0, CRT_GL_BOT + 0.4, CRT_GL_Z + 0.25, 1.15)
            g.popup_msg = "+" + str(pts) + "  RESET!"
            g.popup_t = t()
            show_status("WORD #" + str(g.words_done) + " CLEARED!", 0x7cff96)
            pick_next_word()
        else:
            # Wrong or incomplete submission
            k.flash = 1.0
            k.flash_col = 0xff5252
            g.crt_flash = 0.28
            g.crt_flash_col = 0xff4444
            g.shake = 0.20
            g.streak = 0
            sfx("buzz", 0.85)
            burst("key_bad", k.x, k.y + 0.08, k.z, 1.0)

            # Trim mismatched suffix back to last valid prefix so recovery is crisp
            good_len = 0
            for i in range(min(len(g.typed), len(g.target))):
                if g.typed[i] == g.target[i]:
                    good_len += 1
                else:
                    break
            if len(g.typed) < len(g.target) and good_len == len(g.typed):
                show_status("FINISH THE WORD!", 0xffb848)
            else:
                g.typed = g.typed[:good_len]
                show_status("TYPO CLEARED!", 0xff6464)
        return

    # Letter key A-Z
    sfx("clack", 0.85)
    if len(g.typed) >= len(g.target) + 2:
        sfx("buzz", 0.65)
        k.flash = 1.0
        k.flash_col = 0xff5252
        show_status("TOO LONG! USE BS", 0xff6464)
        return

    idx = len(g.typed)
    is_right = (idx < len(g.target)) and (g.typed == g.target[:idx]) and (act == g.target[idx])
    g.typed += act

    if is_right:
        k.flash = 1.0
        k.flash_col = 0x7cff96
        sfx("clack_ok", 0.72)
        burst("key_spark", k.x, k.y + 0.08, k.z, 0.9)
        if g.typed == g.target:
            show_status("NOW HOP TO ENTER!", 0x7cff96)
    else:
        k.flash = 1.0
        k.flash_col = 0xff5a4a
        g.shake = max(g.shake, 0.09)
        sfx("clack_bad", 0.75)
        burst("key_bad", k.x, k.y + 0.08, k.z, 0.9)
        show_status("OOPS! HOP TO BS", 0xffb848)


# ------------------------------------------------------------------ update
def _update():
    d = min(dt(), 0.05)

    # Cozy mug steam
    if g.mug is not None:
        emit("steam", g.mug.x, g.mug.y + 0.68, g.mug.z, 0.75)

    # Decay key depressions and flashes
    for row in g.keys:
        for k in row:
            if k.press > 0.0:
                k.press = max(0.0, k.press - d * 7.5)
            if k.flash > 0.0:
                k.flash = max(0.0, k.flash - d * 3.6)

    if g.shake > 0.0:
        g.shake = max(0.0, g.shake - d * 1.4)
    if g.crt_flash > 0.0:
        g.crt_flash = max(0.0, g.crt_flash - d * 2.2)

    # Smooth frog hop interpolation
    if g.hop_t < 1.0:
        g.hop_t = min(1.0, g.hop_t + d / g.hop_dur)
        f = g.hop_t
        arc = math.sin(f * math.pi) * 0.34
        g.fx = lerp(g.hop_from[0], g.hop_to[0], f)
        g.fy = lerp(g.hop_from[1], g.hop_to[1], f) + arc
        g.fz = lerp(g.hop_from[2], g.hop_to[2], f)
    else:
        k = cur_key()
        g.fx = k.x
        g.fy = k.y - k.press * 0.065
        g.fz = k.z

    # Gently turn frog facing
    g.face = lerp(g.face, g.target_face, clamp(d * 14.0, 0.0, 1.0))

    # Return one-shot animations to idle/panic when done
    if g.frog_anim in ("hop", "peck", "celebrate"):
        dur = anim_length("frog", g.frog_anim)
        if t() - g.frog_anim_t >= dur:
            g.frog_anim = "panic" if (g.state == "play" and g.fill >= 0.74) else "idle"
            g.frog_anim_t = t()
    elif g.state == "play":
        want = "panic" if g.fill >= 0.74 else "idle"
        if g.frog_anim != want:
            g.frog_anim = want
            g.frog_anim_t = t()

    # ---------------- VERB FLASH STATE ----------------
    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            g.state = "play"
        return

    # ---------------- TITLE STATE ----------------
    if g.state == "title":
        # Cute idle frog randomly hops around the keyboard on the title screen
        if t() >= g.title_hop_t:
            g.title_hop_t = t() + 0.65 + rnd(0.85)
            dirs = [(0, -1), (0, 1), (-1, 0), (1, 0)]
            dr, dc = dirs[int(rnd(4))]
            nr = g.row + dr
            if dr == 0:
                nc = g.col + dc
                if 0 <= nc < len(g.keys[g.row]):
                    hop_to(g.row, nc)
            elif 0 <= nr < len(g.keys):
                cur_x = cur_key().x
                best_c = 0
                best_d = 999.0
                for idx_c, cand in enumerate(g.keys[nr]):
                    dc_x = abs(cand.x - cur_x)
                    if dc_x < best_d:
                        best_d = dc_x
                        best_c = idx_c
                if best_d <= 1.25:
                    hop_to(nr, best_c)

        # Demo red bar slowly breathing on CRT
        g.fill = 0.25 + 0.18 * (0.5 + 0.5 * math.sin(t() * 1.4))

        if btnp(4) or keyp("enter"):
            start_game()
        return

    # ---------------- GAME OVER STATE ----------------
    if g.state == "over":
        g.fill = 1.0
        if not challenge_mode() and t() - g.over_t > 0.55 and (btnp(4) or keyp("enter")):
            start_game()
        return

    # ---------------- PLAY STATE ----------------
    # Strictly one move per key press (btnp has NO auto-repeat, so you must mash!)
    if btnp(0):
        try_move(0, -1)
    elif btnp(1):
        try_move(0, 1)
    elif btnp(2):
        try_move(-1, 0)
    elif btnp(3):
        try_move(1, 0)

    # Space / Z / Pad-A selects/pecks the key under the frog
    if btnp(4):
        peck_current_key()

    # Red loading bar: drains rapidly to bottom on word clear, otherwise climbs steadily!
    if g.draining:
        g.drain_t += d * 4.4
        if g.drain_t >= 1.0:
            g.fill = 0.0
            g.draining = False
        else:
            e = 1.0 - (1.0 - g.drain_t) * (1.0 - g.drain_t)
            g.fill = lerp(g.drain_from, 0.0, e)
    else:
        g.fill += d / g.fill_duration
        if g.fill >= 0.74 and t() >= g.alarm_next:
            interval = 0.58 if g.fill < 0.88 else 0.34
            g.alarm_next = t() + interval
            sfx("alarm", 0.45 if g.fill < 0.88 else 0.65)

        if g.fill >= 1.0:
            g.fill = 1.0
            g.state = "over"
            g.over_t = t()
            g.shake = 0.36
            g.crt_flash = 0.60
            g.crt_flash_col = 0xff2828
            g.frog_anim = "panic"
            g.frog_anim_t = t()
            music(None)
            sfx("gameover", 0.90)
            burst("key_bad", 0.0, CRT_GL_BOT + 0.9, CRT_GL_Z + 0.2, 1.5)
            if challenge_mode():
                sc = endurance_score(g.score, 6200)
                challenge_submit(sc, fmt_detail(str(g.words_done) + " WORDS"))


# ------------------------------------------------------------------ 3D draw helpers
def draw_keyboard_3d():
    # Chunky retro beige mechanical keyboard chassis (sloped slightly toward player)
    cube(0.0, 0.14, 1.18, 6.72, 0.24, 2.52, color=0xc8bfa8, rx=4.5, tex="beige")
    # Dark inner key-well plate
    cube(0.0, 0.26, 1.15, 6.32, 0.05, 2.18, color=0x383a40, rx=4.5)
    # Top status bezel ridge with little retro keyboard LEDs
    cube(0.0, 0.32, -0.02, 6.72, 0.14, 0.34, color=0xd4ccb8, rx=4.5, tex="beige")
    led_col = 0x52ff72 if g.fill < 0.72 else (0xff3a3a if int(t() * 8) % 2 == 0 else 0x581818)
    cube(2.35, 0.39, -0.02, 0.14, 0.05, 0.08, color=led_col)
    cube(2.62, 0.39, -0.02, 0.14, 0.05, 0.08, color=0x44c862)
    cube(2.89, 0.39, -0.02, 0.14, 0.05, 0.08, color=0x2c4a34)

    # Decorative modifier keys + spacebar
    for x, yt, z, w, d, col in DECO_KEYS:
        cube(x, yt - 0.06, z, w, 0.12, d, color=col, rx=4.5, tex="keycap")

    # Playable letter + BS + ENTER keys
    for r_idx, row in enumerate(g.keys):
        for c_idx, k in enumerate(row):
            is_cur = (r_idx == g.row and c_idx == g.col)
            dep = k.press * 0.065

            if k.action == "ENTER":
                # Iconic retro green ENTER key; pulses bright lime once the word is ready!
                word_ready = (g.state == "play" and g.typed == g.target)
                if word_ready and int(t() * 7) % 2 == 0:
                    col = 0x7cff8a
                else:
                    col = 0x54bc64
            elif k.action == "BS":
                col = 0xd8886c
            else:
                col = 0xede6d4

            if is_cur:
                col = mix_col(col, 0xfff078, 0.55)
            if k.flash > 0.01:
                col = mix_col(col, k.flash_col, k.flash * 0.85)

            # Key stem shadow + sculpted keycap
            cube(k.x, k.y - 0.06 - dep, k.z, k.w, 0.13, k.d, color=col, rx=4.5, tex="keycap")
            # Bright frog-cursor rim under the frog's current key
            if is_cur:
                pulse = 0.02 + 0.015 * math.sin(t() * 10.0)
                cube(k.x, k.y + 0.008 - dep, k.z, k.w + pulse, 0.018, k.d + pulse, color=0xffe860, rx=4.5)


def draw_crt_3d():
    cx = g.crt.x if g.crt else 0.0
    cy = g.crt.y if g.crt else CRT_Y
    cz = g.crt.z if g.crt else CRT_Z
    model("crt", cx, cy, cz, s=CRT_SCALE, ry=0)

    # Power LED on bottom-right corner of CRT bezel
    led_x = cx + 1.44 * CRT_SCALE
    led_y = cy + 0.46 * CRT_SCALE
    led_z = cz + 0.39 * CRT_SCALE
    if g.state == "over":
        lcol = 0xff2424 if int(t() * 6) % 2 == 0 else 0x501010
    elif g.fill >= 0.72:
        lcol = 0xff3838 if int(t() * 10) % 2 == 0 else 0x701818
    else:
        lcol = 0x48ff70
    cube(led_x, led_y, led_z, 0.11, 0.07, 0.04, color=lcol)

    # 3D CRT screen phosphor backdrop + rising red fill right inside the monitor glass!
    gl_w = CRT_GL_X * 2.0
    gl_h = CRT_GL_TOP - CRT_GL_BOT
    gl_cy = (CRT_GL_BOT + CRT_GL_TOP) * 0.5

    bg_col = 0x0e2218
    if g.crt_flash > 0.01:
        bg_col = mix_col(bg_col, g.crt_flash_col, g.crt_flash * 0.55)
    cube(cx, gl_cy, CRT_GL_Z - 0.015, gl_w, gl_h, 0.02, color=bg_col, tex="crt_bg")

    # Rising red bar in 3D space (matches exact 2D CRT bar!)
    if g.fill > 0.002:
        fh = gl_h * clamp(g.fill, 0.0, 1.0)
        red_col = 0xc8222a
        if g.fill > 0.75:
            p = 0.5 + 0.5 * math.sin(t() * 16.0)
            red_col = mix_col(0xc8222a, 0xff3b3b, p * 0.45)
        cube(cx, CRT_GL_BOT + fh * 0.5, CRT_GL_Z, gl_w - 0.04, fh, 0.02, color=red_col)
        # Bright glowing meniscus line at the top edge of the rising red wave
        cube(cx, CRT_GL_BOT + fh, CRT_GL_Z + 0.008, gl_w - 0.04, 0.045, 0.02, color=0xff6e6e)


# ------------------------------------------------------------------ 2D draw helpers
def draw_text_shadow(s, x, y, col, sh=0x0b1210):
    text(s, x + 1, y + 1, sh)
    text(s, x, y, col)


def draw_text_center(s, cx, y, col, sh=0x0b1210):
    x = int(cx - len(s) * 3.5)
    draw_text_shadow(s, x, y, col, sh)


def draw_big_char(ch, x, y, scale, col, sh=0x08100c):
    rows = FONT_5X7.get(ch, FONT_5X7[" "])
    for ry, bits in enumerate(rows):
        py = y + ry * scale
        for rx, b in enumerate(bits):
            if b == "1":
                px = x + rx * scale
                rect(px + 1, py + 1, scale, scale, sh)
                rect(px, py, scale, scale, col)


def draw_crt_2d():
    # Project the exact 3D CRT glass corners so the 2D display stays locked to the monitor!
    tl = world_to_screen(-CRT_GL_X, CRT_GL_TOP, CRT_GL_Z)
    tr = world_to_screen(CRT_GL_X, CRT_GL_TOP, CRT_GL_Z)
    bl = world_to_screen(-CRT_GL_X, CRT_GL_BOT, CRT_GL_Z)
    br = world_to_screen(CRT_GL_X, CRT_GL_BOT, CRT_GL_Z)
    if not (tl and tr and bl and br):
        return

    # Safe inner CRT screen box inside the perspective trapezoid
    sx0 = int(max(tl[0], bl[0])) + 2
    sx1 = int(min(tr[0], br[0])) - 2
    sy0 = int(max(tl[1], tr[1])) + 2
    sy1 = int(min(bl[1], br[1])) - 2
    sw = sx1 - sx0
    sh = sy1 - sy0
    cx = (sx0 + sx1) * 0.5
    if sw < 40 or sh < 30:
        return

    # Crisp dark phosphor CRT screen interior + solid rising red loading bar!
    scr_bg = 0x0b1c13
    if g.crt_flash > 0.01:
        scr_bg = mix_col(scr_bg, g.crt_flash_col, g.crt_flash * 0.45)
    rect(sx0, sy0, sw, sh, scr_bg)

    fill_h = int(sh * clamp(g.fill, 0.0, 1.0))
    if fill_h > 0:
        fy = sy1 - fill_h
        red_body = 0xb81e28
        if g.fill > 0.74:
            p = 0.5 + 0.5 * math.sin(t() * 14.0)
            red_body = mix_col(0xb81e28, 0xe82c34, p * 0.65)
        rect(sx0, fy, sw, fill_h, red_body)
        # Retro segmented loading-bar lines across the red fill
        y_line = sy1 - 4
        while y_line > fy + 2:
            rect(sx0 + 1, y_line, sw - 2, 1, 0x86121a)
            y_line -= 5
        # Bright pulsing red crest line at top of the rising fill
        crest_col = 0xff8282 if int(t() * 10) % 2 == 0 else 0xff4848
        rect(sx0, fy, sw, 2, crest_col)

    # Faint horizontal CRT scanlines in the un-filled green region
    scan_y = sy0 + 2
    scan_end = sy1 - fill_h - 1
    while scan_y < scan_end:
        rect(sx0, scan_y, sw, 1, 0x07130d)
        scan_y += 4

    # Subtle glossy inner bezel border
    rect(sx0, sy0, sw, 1, 0x1d3b29)
    rect(sx0, sy1 - 1, sw, 1, 0x1a1414)

    # ---------------- TITLE SCREEN ON CRT ----------------
    if g.state == "title":
        title = "HUNT N PECK"
        scale = 2
        adv = 12
        tw = (len(title) - 1) * adv + 5 * scale
        tx = int(cx - tw * 0.5)
        ty = sy0 + 8
        for i, ch in enumerate(title):
            bob = int(math.sin(t() * 4.5 + i * 0.45) * 1.4)
            c = 0x7cff96 if i < 4 else (0xffe066 if i == 5 else 0x8ef8b0)
            draw_big_char(ch, tx + i * adv, ty + bob, scale, c)

        draw_text_center("ARROWS:HOP  SPACE:PECK", cx, sy0 + 29, 0xd8ffe4)
        draw_text_center("SPELL WORD -> HIT ENT", cx, sy0 + 42, 0xffe070)
        p_col = 0xffffff if int(t() * 3.0) % 2 == 0 else 0x7cff96
        draw_text_center("[ SPACE TO START ]", cx, sy1 - 15, p_col)
        return

    # ---------------- GAME OVER SCREEN ON CRT ----------------
    if g.state == "over":
        # Static red overflow flash
        draw_text_center("!! SCREEN OVERFLOW !!", cx, sy0 + 6, 0xfff088)
        w1 = "WORDS: " + str(g.words_done) + ("" if challenge_mode() else "   BEST: " + str(g.best_words))
        w2 = "SCORE: " + str(g.score)
        draw_text_center(w1, cx, sy0 + 22, 0xffffff)
        draw_text_center(w2, cx, sy0 + 35, 0xffe078)
        if len(g.longest) > 0:
            draw_text_center("LONGEST: " + g.longest, cx, sy0 + 48, 0xc8ffd8)
        if not challenge_mode() and t() - g.over_t > 0.55 and int(t() * 3.0) % 2 == 0:
            draw_text_center("[ SPACE TO PLAY AGAIN ]", cx, sy1 - 13, 0xffffff)
        return

    # ---------------- ACTIVE PLAY CRT DISPLAY ----------------
    # Top CRT header bar: word number + red fill %
    pct = int(clamp(g.fill, 0.0, 1.0) * 100.0)
    hdr_l = "W" + str(g.words_done + 1) + " (" + str(len(g.target)) + "L)"
    hdr_r = "RED:" + str(pct) + "%"
    draw_text_shadow(hdr_l, sx0 + 4, sy0 + 2, 0x8ef4a8)
    r_col = 0xffe066 if pct < 75 else 0xffffff
    draw_text_shadow(hdr_r, sx1 - len(hdr_r) * 7 - 3, sy0 + 2, r_col)

    # Big target word right in the heart of the CRT!
    word = g.target
    n = len(word)
    # Use chunky 2x pixel letters for up to 11 chars, compact 1x+spacing or ProggyClean for 12+
    if n <= 11:
        scale = 2
        adv = 12 if n <= 10 else 11
        tw = (n - 1) * adv + 5 * scale
        tx = int(cx - tw * 0.5)
        ty = sy0 + 18
        for i, ch in enumerate(word):
            if i < len(g.typed):
                if g.typed[i] == ch and g.typed[:i] == word[:i]:
                    col = 0x7cff96   # matched phosphor green!
                else:
                    col = 0xffd048   # mismatch warning
            elif i == len(g.typed) and g.typed == word[:i]:
                col = 0xffffff       # next letter highlighted crisp white
            else:
                col = 0xd6ffe0       # upcoming letter
            draw_big_char(ch, tx + i * adv, ty, scale, col)
            # Subtle underline under the current letter slot to type
            if i == len(g.typed) and g.typed == word[:i]:
                rect(tx + i * adv, ty + 16, 10, 2, 0x7cff96)
    else:
        # 12-13 letter endgame monster words: crisp spaced terminal font with dark box
        adv = 10
        tw = (n - 1) * adv + 7
        tx = int(cx - tw * 0.5)
        ty = sy0 + 20
        rect(tx - 4, ty - 3, tw + 8, 16, 0x0c1812)
        for i, ch in enumerate(word):
            if i < len(g.typed):
                col = 0x7cff96 if (g.typed[i] == ch and g.typed[:i] == word[:i]) else 0xffd048
            elif i == len(g.typed) and g.typed == word[:i]:
                col = 0xffffff
            else:
                col = 0xd6ffe0
            draw_text_shadow(ch, tx + i * adv, ty, col)
            if i == len(g.typed) and g.typed == word[:i]:
                rect(tx + i * adv, ty + 12, 7, 2, 0x7cff96)

    # Typed input prompt box right beneath the target word
    prompt_y = sy0 + 42
    rect(sx0 + 6, prompt_y - 2, sw - 12, 14, 0x0b1710)
    rect(sx0 + 6, prompt_y - 2, sw - 12, 1, 0x2a563c)
    cursor_ch = "_" if int(t() * 4.5) % 2 == 0 else " "
    typed_disp = "> " + g.typed + cursor_ch
    is_prefix_ok = (len(g.typed) <= len(g.target) and g.typed == g.target[:len(g.typed)])
    in_col = 0x7cff96 if g.typed == g.target else (0xdcffea if is_prefix_ok else 0xffb848)
    draw_text_shadow(typed_disp, sx0 + 10, prompt_y, in_col)

    # Bottom CRT line: blinking ENTER callout when ready, or status feedback
    bot_y = sy1 - 14
    if g.typed == g.target:
        if int(t() * 6.5) % 2 == 0:
            rect(sx0 + 14, bot_y - 1, sw - 28, 13, 0x164a24)
            draw_text_center(">> HOP TO ENTER! <<", cx, bot_y, 0x98ffaa)
        else:
            draw_text_center(">> HOP TO ENTER! <<", cx, bot_y, 0xffffff)
    elif not is_prefix_ok:
        draw_text_center("TYPO! HOP TO [BS]", cx, bot_y, 0xffe066)
    elif t() - g.status_t < 1.35 and g.status_msg:
        draw_text_center(g.status_msg, cx, bot_y, g.status_col)
    else:
        k = cur_key()
        draw_text_center("ON KEY: [" + k.label + "]", cx, bot_y, 0x98d8a8)


def draw_key_labels_2d():
    # Project crisp keycap legends right onto the front lip of every 3D keycap!
    for r_idx, row in enumerate(g.keys):
        for c_idx, k in enumerate(row):
            is_cur = (r_idx == g.row and c_idx == g.col)
            dep = k.press * 0.065
            # Front-center of the keycap so the legend stays readable even near the frog!
            p = world_to_screen(k.x, k.y + 0.015 - dep, k.z + 0.09)
            if not p:
                continue
            lbl = k.label
            lx = int(p[0] - len(lbl) * 3.5)
            ly = int(p[1] - 5)

            if is_cur:
                # Subtle dark pill right on the front lip of the frog's active key
                pw = len(lbl) * 7 + 4
                rect(lx - 2, ly + 1, pw, 10, 0x18261c)
                text(lbl, lx, ly, 0xffe866)
            else:
                if k.action == "ENTER":
                    col = 0x0c2410
                elif k.action == "BS":
                    col = 0x2c100c
                else:
                    col = 0x262830
                text(lbl, lx, ly, col)


def draw_hud_2d():
    # Clean slim top strip above the CRT bezel (y = 0..14)
    rect(0, 0, 320, 14, 0x0e131c)
    rect(0, 14, 320, 1, 0x263244)

    if g.state == "title":
        draw_text_shadow("HUNT N PECK", 6, 2, 0x7cff96)
        draw_text_shadow("BY DINGLE", 250, 2, 0xb8c8dc)
        return

    draw_text_shadow("SCORE " + str(g.score), 6, 2, 0xffe070)
    draw_text_center("WORDS " + str(g.words_done), 160, 2, 0x7cff96)
    best_s = "BEST " + str(g.best_words)
    draw_text_shadow(best_s, 314 - len(best_s) * 7, 2, 0xa8c0dc)

    # Floating word-clear score popup near top of CRT
    if t() - g.popup_t < 1.15 and g.popup_msg:
        age = t() - g.popup_t
        py = int(26 - age * 12)
        draw_text_center(g.popup_msg, 160, py, 0x98ffaa)


# ------------------------------------------------------------------ draw
def _draw():
    # Camera with subtle tactile shake & gentle title drift
    shx = (rnd(2.0) - 1.0) * g.shake * 0.25 if g.shake > 0.005 else 0.0
    shy = (rnd(2.0) - 1.0) * g.shake * 0.20 if g.shake > 0.005 else 0.0

    if g.state == "title":
        sway = math.sin(t() * 0.65) * 0.24
        g.cam_pos = (sway + shx, 3.62 + shy, 5.18)
        g.cam_tgt = (0.0, 1.15, -0.35)
    else:
        g.cam_pos = (shx, 3.65 + shy, 5.15)
        g.cam_tgt = (0.0, 1.15, -0.35)
    g.cam_fov = 48.0

    cam(g.cam_pos[0], g.cam_pos[1], g.cam_pos[2],
        g.cam_tgt[0], g.cam_tgt[1], g.cam_tgt[2], g.cam_fov)

    map_draw()

    # Dynamic moody red desk lighting tint as the CRT fills with red!
    if g.state == "play" and g.fill > 0.55:
        d_f = (g.fill - 0.55) / 0.45
        fog(mix_col(0x121622, 0x361016, d_f * 0.8), 10, 34)
        cls(mix_col(0x121622, 0x260c12, d_f * 0.7))

    # Desk props
    if g.lamp:
        model("lamp", g.lamp.x, g.lamp.y, g.lamp.z, s=1.0, ry=g.lamp.yaw)
    if g.mug:
        model("mug", g.mug.x, g.mug.y, g.mug.z, s=1.0, ry=g.mug.yaw)
    if g.floppies:
        model("floppies", g.floppies.x, g.floppies.y, g.floppies.z, s=1.0, ry=g.floppies.yaw)

    # CRT monitor + rising red 3D screen
    draw_crt_3d()

    # Retro mechanical keyboard
    draw_keyboard_3d()

    # Our tiny heroic frog sitting right on top of the active keycap!
    at = t() - g.frog_anim_t
    model("frog", g.fx, g.fy + 0.015, g.fz - 0.03, s=0.92, ry=g.face, anim=g.frog_anim, t=at)

    # Crisp 2D CRT display, keycap legends, and slim top HUD
    draw_crt_2d()
    draw_key_labels_2d()
    draw_hud_2d()
    if g.state == "verb":
        ui_verb_flash("TYPE IT!", "HOP KEYS & HIT ENT TO TYPE!", g.verb_t / 0.9, 0xffe058)
