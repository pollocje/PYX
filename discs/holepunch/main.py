# HOLE PUNCH HERO
# Punch the target marks on sliding sheets of paper to the beat of the music!
#   SPACE / Z / X (or Gamepad A/B): PUNCH!
#   LEFT / RIGHT arrows: nudge audio sync (+/- 10ms) if using Bluetooth audio
# Miss 3 hole punches and your shift is over!
import math
from pyx_ui import ui_verb_flash
from pyx_score import endurance_score, fmt_detail

MAX_MISSES = 3
PAPER_Y = 0.295
PAPER_Z = 0.42
PAPER_D = 1.45
SPEED = 2.4           # world units per beat
SPAWN_AHEAD = 4.5     # beats ahead to spawn incoming sheets

PERF_WIN = 0.068      # seconds: dead-center PERFECT window
GOOD_WIN = 0.148      # seconds: GOOD hit window
EARLY_MISS = 0.300    # seconds: clicking earlier than GOOD_WIN but inside this ruins the target

# Tempos chosen so 64 steps (16 beats = 4 bars) divide 44100 Hz with ZERO sample remainder:
#   112 BPM -> 378000 samples, 126 BPM -> 336000 samples, 140 BPM -> 302400 samples
SHIFTS = [
    ("SHIFT 1: INTERN",   112.0, "groove1", 0),
    ("SHIFT 2: RUSH HR",  126.0, "groove2", 14),
    ("SHIFT 3: OVERTIME", 140.0, "groove3", 34),
]

# Each shift has 4 bars (index 0..3) locked 1-to-1 to the 4 bars of groove1/2/3.txt!
# Every target beat matches a chord/melody accent in the corresponding sound file.
PATTERNS_1 = [
    # Bar 0: backbeat snare hits (beats 2 & 4 -> offsets 1.0, 3.0)
    [(0xf7f3e8, [1.0], False), (0xf7f3e8, [3.0], False)],
    # Bar 1: backbeat snare hits
    [(0xf9ec9a, [1.0], False), (0xf7f3e8, [3.0], False)],
    # Bar 2: rising 3-chord riff -> 3-hole binder sheet! (beats 2, 3, 4)
    [(0xf9ec9a, [1.0, 2.0, 3.0], False)],
    # Bar 3: backbeat cadence
    [(0xf7f3e8, [1.0], False), (0xffdf70, [3.0], True)],
]

PATTERNS_2 = [
    # Bar 0: double-hole (beats 2, 3) + single (beat 4)
    [(0xdceeff, [1.0, 2.0], False), (0xf7f3e8, [3.0], False)],
    # Bar 1: single (beat 2) + syncopated double-tap matching melody (beats 3.5, 4)
    [(0xf7f3e8, [1.0], False), (0xffdcd6, [2.5, 3.0], False)],
    # Bar 2: 3-hole binder sheet (beats 2, 3, 4)
    [(0xf9ec9a, [1.0, 2.0, 3.0], False)],
    # Bar 3: 4-on-the-floor power run (beats 1, 2, 3, 4)
    [(0xdceeff, [0.0, 1.0], False), (0xffdf70, [2.0, 3.0], True)],
]

PATTERNS_3 = [
    # Bar 0: quick 3-hole riff (beats 2, 2.5, 3) + single (beat 4)
    [(0xdceeff, [1.0, 1.5, 2.0], False), (0xf7f3e8, [3.0], False)],
    # Bar 1: driving double + double (beats 1, 2 and 3, 4)
    [(0xffdcd6, [0.0, 1.0], False), (0xf9ec9a, [2.0, 3.0], False)],
    # Bar 2: VIP 3-hole binder (beats 2, 3, 4)
    [(0xffdf70, [1.0, 2.0, 3.0], True)],
    # Bar 3: big overtime finale (beats 1, 2 + quick 3, 3.5, 4)
    [(0xf7f3e8, [0.0, 1.0], False), (0xffdf70, [2.0, 2.5, 3.0], True)],
]


class Obj:
    pass


g = Obj()
g.best_score = 0
g.audio_offset = 0.045   # 45ms audio buffer compensation (Left/Right arrows adjust live)


def _init():
    clear_fx()
    stop_sounds()
    g.state = "title"
    g.puncher = map_thing("puncher")
    g.lamp = map_thing("lamp")
    g.mug = map_thing("mug")
    g.punch_t = -10.0
    g.beat_anim_t = -10.0
    g.kick = 0.0
    g.shake = 0.0
    g.flash = 0.0
    g.flash_col = 0xffffff
    g.judge = ""
    g.judge_sub = ""
    g.judge_col = 0xffffff
    g.judge_t = -10.0
    g.banner = ""
    g.banner_col = 0xffd040
    g.banner_t = -10.0
    g.last_err = 0.0
    g.last_err_t = -10.0
    g.sync_msg_t = -10.0
    g.over_t = 0.0
    g.verb_t = 0.0

    # game state
    g.shift_idx = 0
    g.bpm = SHIFTS[0][1]
    g.phase_start = t()
    g.phase_beat = 0.0
    g.beat = 0.0
    g.last_rel_eighth = -1
    g.next_bar_beat = 4.0
    g.pending_shift = -1

    g.sheets = []
    g.score = 0
    g.punched = 0
    g.perfects = 0
    g.goods = 0
    g.misses = 0
    g.combo = 0
    g.best_combo = 0
    g.done_sheets = 0

    music("groove1", 0.72)
    if challenge_mode():
        seed_rnd(challenge_seed())
        g.state = "verb"
        g.verb_t = 0.0


def start_game():
    if challenge_mode():
        seed_rnd(challenge_seed())
    clear_fx()
    g.state = "play"
    g.shift_idx = 0
    g.bpm = SHIFTS[0][1]
    g.phase_start = t()
    g.phase_beat = 0.0
    g.beat = cur_beat()
    g.last_rel_eighth = 0      # fire beat-0 kick right now alongside music()
    g.next_bar_beat = 4.0      # Bar 0 (beats 0..3) is a clean 4-beat count-in
    g.pending_shift = -1

    g.sheets = []
    g.score = 0
    g.punched = 0
    g.perfects = 0
    g.goods = 0
    g.misses = 0
    g.combo = 0
    g.best_combo = 0
    g.done_sheets = 0

    g.punch_t = -10.0
    g.beat_anim_t = t()
    g.kick = 0.0
    g.shake = 0.0
    g.flash = 0.0
    g.judge = "4"
    g.judge_sub = "FEEL THE BEAT"
    g.judge_col = 0xc0cbdc
    g.judge_t = t()
    g.last_err_t = -10.0
    show_banner("SHIFT 1: GET READY!", 0xffd040)
    music("groove1", 0.90)
    sfx("kick", 0.88)


def audio_beat():
    # Un-offset beat matching the exact moment samples enter the audio stream
    return g.phase_beat + (t() - g.phase_start) * (g.bpm / 60.0)


def cur_beat():
    # Compensated beat matching the exact moment the audio reaches your ears
    return g.phase_beat + ((t() - g.phase_start) - g.audio_offset) * (g.bpm / 60.0)


def beat_to_sec(db):
    return db * (60.0 / g.bpm)


def show_judge(msg, sub, col):
    g.judge = msg
    g.judge_sub = sub
    g.judge_col = col
    g.judge_t = t()


def show_banner(msg, col=0xffd040):
    g.banner = msg
    g.banner_col = col
    g.banner_t = t()


def play_god_punch(is_perfect):
    # 3-layer mechanical hole punch: crisp cardstock shear + steel die thump + spring clack
    sfx("punch_snap", 1.0)
    sfx("punch_thud", 0.95)
    sfx("punch_click", 0.60)
    if is_perfect:
        sfx("perfect", 0.48)


def spawn_bar(bar_beat):
    if g.shift_idx == 0:
        pool = PATTERNS_1
    elif g.shift_idx == 1:
        pool = PATTERNS_2
    else:
        pool = PATTERNS_3

    # Lock directly to the exact bar (0..3) playing in groove1/2/3.txt!
    bar_in_loop = int(round((bar_beat - g.phase_beat) / 4.0)) % 4
    items = pool[bar_in_loop]

    for col, offsets, vip in items:
        s = Obj()
        s.color = col
        s.vip = vip
        s.holes = []
        for off in offsets:
            h = Obj()
            h.beat = bar_beat + off
            h.state = "wait"   # wait / perfect / good / miss_early / miss_late
            h.hit_dx = 0.0
            s.holes.append(h)
        s.first_beat = s.holes[0].beat
        s.last_beat = s.holes[-1].beat
        s.center_beat = (s.first_beat + s.last_beat) * 0.5
        s.width = (s.last_beat - s.first_beat) * SPEED + 1.55
        s.cued = False
        s.counted_done = False
        s.had_miss = False
        g.sheets.append(s)

    return bar_beat + 4.0


def register_miss(reason, h=None, sheet=None, dx=0.0):
    g.misses += 1
    g.combo = 0
    g.shake = 0.26
    g.flash = 0.20
    g.flash_col = 0xe2463a
    sfx("miss", 0.85)
    burst("miss_puff", 0.0, PAPER_Y + 0.15, 0.0)
    if h is not None:
        h.hit_dx = dx
    if sheet is not None:
        sheet.had_miss = True
    left = MAX_MISSES - g.misses
    if left > 0:
        show_judge(reason, str(left) + (" TRY LEFT" if left == 1 else " TRIES LEFT"), 0xff5a52)
    else:
        show_judge("SHIFT OVER!", "3 MISSED PUNCHES", 0xff5a52)
        g.state = "over"
        g.over_t = t()
        if g.score > g.best_score:
            g.best_score = g.score
        music(None)
        sfx("gameover", 0.85)
        if challenge_mode():
            sc = endurance_score(g.score, 18000)
            challenge_submit(sc, fmt_detail(str(g.punched) + " HOLES"))


def trigger_punch():
    g.punch_t = t()
    now_b = g.beat

    # Find the closest unpunched hole to the puncher
    best_h = None
    best_s = None
    best_abs = 999.0
    best_err = 0.0
    for s in g.sheets:
        for h in s.holes:
            if h.state != "wait":
                continue
            err_sec = beat_to_sec(now_b - h.beat)  # < 0 early, > 0 late
            if abs(err_sec) < best_abs:
                best_abs = abs(err_sec)
                best_err = err_sec
                best_h = h
                best_s = s

    if best_h is not None and best_abs <= GOOD_WIN:
        is_perf = best_abs <= PERF_WIN
        best_h.state = "perfect" if is_perf else "good"
        # Show the physical hole where you actually punched it on the sheet
        best_h.hit_dx = (best_h.beat - now_b) * SPEED
        g.punched += 1
        g.combo += 1
        if g.combo > g.best_combo:
            g.best_combo = g.combo
        mult = 1 + min(4, g.combo // 8)
        if best_s.vip:
            mult *= 2
        pts = (100 if is_perf else 50) * mult
        g.score += pts
        if g.score > g.best_score:
            g.best_score = g.score

        if is_perf:
            g.perfects += 1
        else:
            g.goods += 1

        g.kick = 0.16 if is_perf else 0.10
        g.flash = 0.18 if is_perf else 0.10
        g.flash_col = 0xffd040 if is_perf else 0x70e090
        g.last_err = best_err
        g.last_err_t = t()

        play_god_punch(is_perf)
        burst("chad", 0.0, PAPER_Y + 0.06, 0.0, s=1.15 if is_perf else 0.9)
        if is_perf:
            burst("spark", 0.0, PAPER_Y + 0.18, 0.0, s=1.0)
            label = "VIP PERFECT!" if best_s.vip else "PERFECT!"
            show_judge(label, "+" + str(pts), 0xffd040)
        else:
            tag = "EARLY" if best_err < 0 else "LATE"
            show_judge("GOOD (" + tag + ")", "+" + str(pts), 0x76e896)

        # Check if we earned the next shift tempo!
        if g.shift_idx + 1 < len(SHIFTS) and g.pending_shift < 0:
            if g.punched >= SHIFTS[g.shift_idx + 1][3]:
                g.pending_shift = g.shift_idx + 1
    elif best_h is not None and -EARLY_MISS <= best_err and best_err < -GOOD_WIN:
        # Punched way too early on an approaching target!
        best_h.state = "miss_early"
        g.last_err = best_err
        g.last_err_t = t()
        sfx("punch_click", 0.45)
        register_miss("TOO EARLY!", best_h, best_s, (best_h.beat - now_b) * SPEED)
    else:
        # Dry mechanical click in empty air between sheets (doesn't unfairly kill you)
        sfx("punch_empty", 0.65)
        g.kick = 0.05


def _update():
    d = min(dt(), 0.05)
    g.kick = max(0.0, g.kick - d * 1.6)
    g.shake = max(0.0, g.shake - d * 1.8)
    g.flash = max(0.0, g.flash - d * 1.4)

    # Optional live audio sync nudge with Left/Right arrows (+/- 10ms)
    if btnp(0):
        g.audio_offset = max(-0.05, g.audio_offset - 0.01)
        g.sync_msg_t = t()
    elif btnp(1):
        g.audio_offset = min(0.20, g.audio_offset + 0.01)
        g.sync_msg_t = t()

    punch_pressed = btnp(4) or btnp(5)

    if g.state == "verb":
        g.verb_t += d
        if g.verb_t >= 0.9:
            start_game()
        return

    if g.state == "title":
        rel_eighth = int(math.floor((audio_beat() - g.phase_beat) * 2.0))
        if rel_eighth > g.last_rel_eighth:
            g.last_rel_eighth = rel_eighth
            if rel_eighth % 2 == 0:
                g.beat_anim_t = t()
        if punch_pressed:
            play_god_punch(True)
            start_game()
        return

    if g.state == "over":
        if not challenge_mode() and punch_pressed and t() - g.over_t > 0.55:
            play_god_punch(False)
            start_game()
        return

    # Playing state
    g.beat = cur_beat()
    ab = audio_beat()

    # Check bar-boundary tempo shift once current queued sheets have cleared
    if g.pending_shift >= 0 and ab >= g.next_bar_beat - 0.02:
        all_done = True
        for s in g.sheets:
            for h in s.holes:
                if h.state == "wait":
                    all_done = False
                    break
        if all_done:
            g.shift_idx = g.pending_shift
            g.pending_shift = -1
            name, new_bpm, track, _ = SHIFTS[g.shift_idx]
            g.phase_beat = g.next_bar_beat
            g.phase_start = t()
            g.bpm = new_bpm
            g.beat = cur_beat()
            ab = audio_beat()
            g.last_rel_eighth = 0
            g.next_bar_beat = g.phase_beat + 4.0   # 1-bar breather to feel the new BPM!
            music(track, 0.90)
            sfx("kick", 0.88)
            sfx("speedup", 0.80)
            g.beat_anim_t = t()
            show_banner(name + " (" + str(int(new_bpm)) + " BPM!)", 0x70f0ff)

    # Beat-synced percussion layer (driven by audio_beat so drums stay sample-locked to music!)
    rel_eighth = int(math.floor((ab - g.phase_beat) * 2.0))
    if rel_eighth > g.last_rel_eighth:
        g.last_rel_eighth = rel_eighth
        step_in_bar = rel_eighth % 8
        if step_in_bar == 0 or step_in_bar == 4:
            sfx("kick", 0.88)
            g.beat_anim_t = t()
        elif step_in_bar == 2 or step_in_bar == 6:
            sfx("snare", 0.76)
            g.beat_anim_t = t()
        else:
            sfx("hat", 0.65)

        # Count-in cues during the first 4 beats of a shift
        rel_beat = ab - g.phase_beat
        if rel_beat < 4.0 and step_in_bar % 2 == 0:
            n = 4 - (step_in_bar // 2)
            if n == 1:
                show_judge("GO!", "PUNCH ON THE SNARE!", 0xffd040)
            elif n > 1:
                show_judge(str(n), "FEEL THE BEAT", 0xc0cbdc)

    # Spawn upcoming bars (pause spawning right before a tempo shift so old sheets clear cleanly)
    if g.pending_shift < 0:
        while g.next_bar_beat <= g.beat + SPAWN_AHEAD:
            g.next_bar_beat = spawn_bar(g.next_bar_beat)
    else:
        while g.next_bar_beat < ab:
            g.next_bar_beat += 4.0

    # Paper slide-in sound cue (on-beat 2 beats before first punch)
    for s in g.sheets:
        if not s.cued and s.first_beat - ab <= 2.0:
            s.cued = True
            sfx("paper_slide", 0.50)

    # Handle player punch input
    if punch_pressed:
        trigger_punch()
        if g.state != "play":
            return

    # Check for late missed targets that slid past the punch window
    for s in g.sheets:
        for h in s.holes:
            if h.state == "wait" and beat_to_sec(g.beat - h.beat) > GOOD_WIN:
                h.state = "miss_late"
                g.last_err = GOOD_WIN + 0.04
                g.last_err_t = t()
                register_miss("MISSED!", h, s, 0.0)
                if g.state != "play":
                    return

    # Count sheets that finished sliding into the OUTBOX stack & cull old ones
    keep = []
    for s in g.sheets:
        cx = (s.center_beat - g.beat) * SPEED
        if not s.counted_done and cx < -5.8:
            s.counted_done = True
            if not s.had_miss:
                g.done_sheets += 1
        if cx > -10.5:
            keep.append(s)
    g.sheets = keep


# ---------------------------------------------------------------- draw

def ctext(s, y, col):
    x = 160 - len(s) * 7 // 2
    text(s, x + 1, y + 1, 0x10141f)
    text(s, x, y, col)


def banner_box(s, y, col):
    w = len(s) * 7 + 22
    rect(160 - w // 2, y - 4, w, 20, 0x141926)
    rect(160 - w // 2, y + 15, w, 2, col)
    ctext(s, y, col)


def draw_stacks():
    # Inbox stack of blank sheets (right back tray)
    cube(5.8, 0.52, -3.85, 2.2, 0.58, 1.45, 0xf2eee2, tex="paper")
    cube(5.82, 0.83, -3.84, 2.18, 0.04, 1.44, 0xf9f6ec, ry=2, tex="paper")

    # Outbox stack of punched papers (left back tray) - grows with every completed sheet!
    if g.done_sheets > 0:
        h = min(1.4, 0.06 + g.done_sheets * 0.045)
        cube(-7.2, 0.23 + h * 0.5, -3.85, 2.2, h, 1.45, 0xeae5d6, ry=-2, tex="paper")
        cyl(-7.2, 0.23 + h + 0.005, -4.2, 0.14, 0.012, 0x161c28)

    # Colorful sticky notes on the corkboard behind the desk
    cube(-0.9, 2.45, -5.76, 0.55, 0.55, 0.02, 0xffe46b, rz=4)
    cube(0.1, 2.25, -5.76, 0.55, 0.55, 0.02, 0xff94a2, rz=-6)
    cube(0.85, 2.55, -5.76, 0.62, 0.48, 0.02, 0x8ce2ff, rz=2)
    cube(-0.35, 1.75, -5.76, 0.72, 0.42, 0.02, 0xf4f0e4, rz=-2)


def draw_alignment_guides(beat_frac):
    # Pulsing alignment rail at x = 0 so the sweet spot is super easy to read
    pulse = max(0.0, 1.0 - beat_frac * 3.5)
    glow_col = 0xffd040 if pulse > 0.35 else 0x6f7f99
    if g.flash > 0.02:
        glow_col = g.flash_col
    sz = 0.16 + pulse * 0.06
    cube(0.0, 0.075, 1.42, sz, 0.05, 0.34, glow_col)
    cube(0.0, 0.075, -0.58, sz, 0.05, 0.22, glow_col)
    cube(0.0, 0.065, 0.42, 0.06, 0.015, 1.9, glow_col)


def draw_sheets(beat_frac):
    now_b = g.beat
    pulse = max(0.0, 1.0 - beat_frac * 3.0)
    for s in g.sheets:
        cx = (s.center_beat - now_b) * SPEED
        if cx > 13.0 or cx < -11.0:
            continue
        col = 0xf2b4b0 if s.had_miss else s.color
        lift = max(0.0, (cx - 8.0) * 0.06)
        py = PAPER_Y + lift
        cube(cx, py, PAPER_Z, s.width, 0.026, PAPER_D, col, tex="paper")
        if s.vip:
            cube(cx, py + 0.016, PAPER_Z + 0.56, s.width - 0.12, 0.008, 0.10, 0xe8a020)

        for h in s.holes:
            hx = (h.beat - now_b) * SPEED
            if h.state == "wait":
                err_sec = abs(beat_to_sec(now_b - h.beat))
                in_perf = err_sec <= PERF_WIN
                in_good = err_sec <= GOOD_WIN
                if in_perf:
                    ring_col = 0xffd040
                    r_outer = 0.25
                elif in_good:
                    ring_col = 0x5ae88a
                    r_outer = 0.23
                else:
                    ring_col = 0xe2463a
                    r_outer = 0.20 + pulse * 0.025
                cyl(hx, py + 0.014, 0.0, r_outer, 0.008, ring_col)
                cyl(hx, py + 0.019, 0.0, 0.13, 0.008, col)
                cyl(hx, py + 0.024, 0.0, 0.068, 0.008, 0x1c2238 if in_perf else 0xe2463a)
            elif h.state == "perfect" or h.state == "good":
                px = hx + h.hit_dx
                rim = 0xffd040 if h.state == "perfect" else 0x8b9bb4
                cyl(px, py + 0.014, 0.0, 0.19, 0.006, rim)
                cyl(px, py + 0.018, 0.0, 0.145, 0.010, 0x121622)
            elif h.state == "miss_early":
                cyl(hx + h.hit_dx, py + 0.016, 0.0, 0.13, 0.009, 0x2a1418)
                cube(hx, py + 0.022, 0.0, 0.34, 0.012, 0.08, 0xe2463a, ry=45)
                cube(hx, py + 0.022, 0.0, 0.34, 0.012, 0.08, 0xe2463a, ry=-45)
            else:
                cube(hx, py + 0.022, 0.0, 0.36, 0.012, 0.09, 0xe2463a, ry=45)
                cube(hx, py + 0.022, 0.0, 0.36, 0.012, 0.09, 0xe2463a, ry=-45)


def draw_hud(beat_frac):
    # Top-left: Score & Combo
    rect(4, 4, 138, 28, 0x141926)
    rect(4, 31, 138, 2, 0xffd040 if g.combo >= 8 else 0x4a5a78)
    text("SCORE " + str(g.score), 9, 6, 0xffd040)
    combo_col = 0x70f0ff if g.combo >= 8 else 0xc0cbdc
    text("COMBO " + str(g.combo) + "   " + str(int(g.bpm)) + "BPM", 9, 18, combo_col)

    # Top-right: 3-Miss Strike Meter ([O] [O] [O] -> red [X])
    rect(210, 4, 106, 28, 0x141926)
    rect(210, 31, 106, 2, 0xe2463a if g.misses > 0 else 0x5ae88a)
    text("MISSES", 216, 6, 0xc0cbdc)
    for i in range(MAX_MISSES):
        bx = 264 + i * 16
        by = 8
        if i < g.misses:
            rect(bx, by, 12, 16, 0x7a2028)
            text("X", bx + 3, by + 2, 0xff6b63)
        else:
            rect(bx, by, 12, 16, 0x223044)
            text("O", bx + 3, by + 2, 0x6ee898)

    # Bottom timing gauge + beat pulse
    rect(96, 222, 128, 14, 0x141926)
    rect(146, 226, 28, 6, 0x3b7a52)
    rect(157, 223, 6, 12, 0xffd040)
    rect(159, 223, 2, 12, 0xffffff)
    pulse = max(0.0, 1.0 - beat_frac * 3.0)
    dot_col = 0xffd040 if pulse > 0.35 else 0x465266
    rect(100, 226, 6, 6, dot_col)
    rect(214, 226, 6, 6, dot_col)

    if t() - g.last_err_t < 0.85:
        off = max(-1.0, min(1.0, g.last_err / 0.18))
        tx = int(160 + off * 46)
        tcol = 0xffd040 if abs(g.last_err) <= PERF_WIN else (0x76e896 if abs(g.last_err) <= GOOD_WIN else 0xff5a52)
        rect(tx - 1, 221, 3, 16, tcol)

    text("SPACE: PUNCH", 6, 225, 0x8b9bb4)
    text("HOLES " + str(g.punched), 248, 225, 0x8b9bb4)

    if t() - g.sync_msg_t < 1.5:
        ms = int(round(g.audio_offset * 1000))
        ctext("AUDIO SYNC: " + str(ms) + "ms", 206, 0x70f0ff)

    if g.judge and t() - g.judge_t < 0.75:
        ctext(g.judge, 54, g.judge_col)
        if g.judge_sub:
            ctext(g.judge_sub, 68, 0xffffff)

    if g.banner and t() - g.banner_t < 2.2:
        banner_box(g.banner, 94, g.banner_col)


def _draw():
    map_draw()

    b = cur_beat()
    beat_frac = b - math.floor(b)

    if g.state == "title":
        sway = math.sin(t() * 0.7) * 0.45
        cam(1.4 + sway, 3.25, 4.95, 0.0, 0.45, 0.0, 56)
    else:
        sx = (rnd(1) - 0.5) * g.shake * 0.65
        ky = -g.kick * 0.45
        cam(0.55 + sx, 3.85 + ky, 5.45, 0.15 + sx * 0.3, 0.38, 0.05, 56)

    draw_stacks()
    draw_alignment_guides(beat_frac)
    draw_sheets(beat_frac)

    since_beat = t() - g.beat_anim_t
    if g.lamp is not None:
        if since_beat < 0.25:
            model("lamp", g.lamp.x, g.lamp.y, g.lamp.z, ry=g.lamp.yaw, anim="bob", t=since_beat)
        else:
            model("lamp", g.lamp.x, g.lamp.y, g.lamp.z, ry=g.lamp.yaw, anim="idle", t=t())
    if g.mug is not None:
        if since_beat < 0.22:
            model("mug", g.mug.x, g.mug.y, g.mug.z, ry=g.mug.yaw, anim="bob", t=since_beat)
        else:
            model("mug", g.mug.x, g.mug.y, g.mug.z, ry=g.mug.yaw)

    p = g.puncher
    since_punch = t() - g.punch_t
    if since_punch < 0.18:
        model("puncher", p.x, p.y, p.z, ry=p.yaw, anim="punch", t=since_punch)
    else:
        model("puncher", p.x, p.y, p.z, ry=p.yaw, anim="idle", t=t())

    # Title screen overlay (framed cleanly around the 3D hole puncher)
    if g.state == "title":
        banner_box("HOLE PUNCH HERO", 22, 0xffd040)
        rect(14, 166, 292, 64, 0x10141f)
        rect(14, 166, 292, 2, 0xffd040)
        ctext("punch paper targets to the beat!", 174, 0xffffff)
        ctext("SPACE / Z / X to punch  (3 misses = out)", 190, 0x76e896)
        if g.best_score > 0:
            ctext("BEST SCORE: " + str(g.best_score), 150, 0x70f0ff)
        if int(t() * 2.4) % 2 == 0:
            ctext("press SPACE to start your shift", 210, 0xffd040)
        return

    if g.state == "verb":
        ui_verb_flash("PUNCH IT!", "PUNCH PAPER TARGETS ON THE BEAT!", g.verb_t / 0.9, 0xffe058)
        return

    draw_hud(beat_frac)

    if g.state == "over":
        rect(54, 48, 212, 132, 0x10141f)
        rect(54, 48, 212, 2, 0xe2463a)
        rect(54, 178, 212, 2, 0xe2463a)
        ctext("YOU'RE FIRED!", 58, 0xff5a52)
        ctext("SCORE: " + str(g.score), 82, 0xffd040)
        ctext("HOLES PUNCHED: " + str(g.punched), 98, 0xffffff)
        ctext("PERFECTS: " + str(g.perfects) + "   BEST COMBO: " + str(g.best_combo), 114, 0x76e896)
        if not challenge_mode():
            ctext("HIGH SCORE: " + str(g.best_score), 132, 0x70f0ff)
            if t() - g.over_t > 0.55 and int(t() * 2.4) % 2 == 0:
                ctext("press SPACE to clock back in", 156, 0xffd040)
