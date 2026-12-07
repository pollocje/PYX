# Reusable Multi-Stage Gauntlet Structure for PYX
# Extracted from House Gauntlet (`gauntlet-house-trial`) & Gamer Mode (`gauntlet-gamer-mode`).
#
# Pattern:
#   - Define each stage as a class/object with `reset()`, `update(dt)`, `draw()`,
#     and a `done` / `won` flag (plus optional `right_stat()` string for the HUD).
#   - Wrap them in a top-level state machine:
#       "title" -> "play" <-> "split" -> "over"
#   - Track `total_time`, per-stage `splits[]`, `penalties`, and `score`.
#   - On finish, call `submit_score(score, detail)` for High Score / Challenge support.

import math

MAX_TOTAL_TIME = 240.0

STAGES = [
    {
        "name": "STAGE ONE",
        "short": "STG1",
        "summary": "SHORT DESCRIPTION OF STAGE 1",
        "controls": ("PRIMARY CONTROLS", "SECONDARY CONTROLS"),
    },
    {
        "name": "STAGE TWO",
        "short": "STG2",
        "summary": "SHORT DESCRIPTION OF STAGE 2",
        "controls": ("PRIMARY CONTROLS", "SECONDARY CONTROLS"),
    },
]


class Obj:
    pass


g = Obj()
g.best_score = 0
g.best_time = 999.0


def fmt_time(sec):
    s = max(0.0, sec)
    tenths = int(round(s * 10.0))
    return str(tenths // 10) + "." + str(tenths % 10)


def fmt_mmss(sec):
    s = max(0.0, sec)
    m = int(s // 60)
    rem = s - m * 60.0
    t_str = fmt_time(rem)
    if rem < 10.0:
        t_str = "0" + t_str
    return str(m) + ":" + t_str


def center_x(s, small=False):
    cw = 4 if small else 7
    return int(160 - (len(s) * cw) * 0.5)


def shadow_text(s, x, y, col, small=False):
    text(s, int(x) + 1, int(y) + 1, 0x0a0d14, small=small)
    text(s, int(x), int(y), col, small=small)


def center_text(s, y, col, small=False):
    shadow_text(s, center_x(s, small), y, col, small=small)


def draw_outline(x, y, w, h, col, thick=1):
    for i in range(thick):
        rect(x + i, y + i, w - i * 2, 1, col)
        rect(x + i, y + h - 1 - i, w - i * 2, 1, col)
        rect(x + i, y + i, 1, h - i * 2, col)
        rect(x + w - 1 - i, y + i, 1, h - i * 2, col)


def init_stage(idx):
    g.stage_idx = idx
    g.stage_time = 0.0
    # TODO: reset stage `idx` state here


def start_gauntlet():
    g.state = "play"
    g.total_time = 0.0
    g.stage_time = 0.0
    g.penalties = 0.0
    g.splits = [0.0] * len(STAGES)
    g.won = False
    g.score = 0
    g.end_reason = ""
    g.split_t = 0.0
    g.over_t = 0.0
    init_stage(0)


def advance_stage():
    g.splits[g.stage_idx] = g.stage_time
    if g.stage_idx + 1 >= len(STAGES):
        finish_gauntlet(True, "GAUNTLET COMPLETE!")
    else:
        g.state = "split"
        g.split_t = 0.0


def finish_gauntlet(won, reason):
    mouse_lock(False)
    g.state = "over"
    g.won = won
    g.end_reason = reason
    g.over_t = t()
    if won:
        time_bonus = max(0, int((MAX_TOTAL_TIME - g.total_time) * 25.0))
        g.score = 1000 + time_bonus
        if g.score > g.best_score:
            g.best_score = g.score
        if g.total_time < g.best_time:
            g.best_time = g.total_time
        submit_score(g.score, "CLEAR " + fmt_mmss(g.total_time))
    else:
        g.score = g.stage_idx * 250
        submit_score(g.score, "STAGE " + str(g.stage_idx + 1) + "/" + str(len(STAGES)))


def init():
    g.state = "title"
    g.stage_idx = 0
    g.total_time = 0.0
    g.stage_time = 0.0
    g.penalties = 0.0
    g.splits = [0.0] * len(STAGES)
    g.won = False
    g.score = 0
    g.end_reason = ""
    g.split_t = 0.0
    g.over_t = 0.0


def update(dt):
    d = min(dt, 0.05)
    if g.state == "title":
        if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
            start_gauntlet()
        return

    if g.state == "over":
        if not challenge_mode() and t() - g.over_t > 0.55:
            if btnp(4) or keyp("enter") or keyp("space") or keyp("r") or mouse_btnp(0):
                start_gauntlet()
        return

    if not challenge_mode() and keyp("r"):
        start_gauntlet()
        return

    if g.state == "split":
        g.split_t += d
        if g.split_t >= 1.85 or (g.split_t >= 0.35 and (btnp(4) or keyp("space") or keyp("enter") or mouse_btnp(0))):
            init_stage(g.stage_idx + 1)
            g.state = "play"
        return

    g.total_time += d
    g.stage_time += d
    if g.total_time >= MAX_TOTAL_TIME:
        g.total_time = MAX_TOTAL_TIME
        finish_gauntlet(False, "TIME LIMIT REACHED!")
        return

    # TODO: update active stage `g.stage_idx` and call `advance_stage()` when cleared


def draw_gauntlet_hud():
    n = len(STAGES)
    rect(0, 0, 320, 20, 0xd80b111d)
    rect(0, 19, 320, 1, 0x324b6e)
    shadow_text("S" + str(g.stage_idx + 1) + "/" + str(n) + " " + STAGES[g.stage_idx]["short"], 6, 4, 0x46c8ff)
    center_text("TOTAL " + fmt_mmss(g.total_time), 4, 0xffe058)

    pip_w = max(8, (320 - 4 * n) // n)
    for i in range(n):
        px = 2 + i * (pip_w + 4)
        col = 0x62f29c if i < g.stage_idx else (0xffe058 if i == g.stage_idx else 0x223046)
        rect(px, 18, pip_w, 2, col)

    if g.state == "title":
        rect(0, 0, 320, 240, 0xa8080e18)
        rect(16, 26, 288, 186, 0xee101828)
        center_text("MULTI-STAGE GAUNTLET", 48, 0xffe058)
        for i, st in enumerate(STAGES):
            y = 78 + i * 16
            text(str(i + 1) + ". " + st["name"], 36, y, 0xffffff, small=True)
            text(st["summary"], 144, y, 0x8cb4d8, small=True)
        center_text("CLICK OR SPACE TO START RUN", 174, 0x62f29c)
    elif g.state == "split":
        rect(0, 0, 320, 240, 0xb8080e18)
        rect(24, 34, 272, 168, 0xee101828)
        center_text("STAGE " + str(g.stage_idx + 1) + " CLEAR!", 46, 0x62f29c)
        center_text(STAGES[g.stage_idx]["name"] + " - " + fmt_time(g.splits[g.stage_idx]) + "s", 68, 0xffffff, small=True)
        center_text("TOTAL TIME: " + fmt_mmss(g.total_time), 82, 0xffe058)
    elif g.state == "over":
        rect(0, 0, 320, 240, 0xc2080d16)
        rect(22, 24, 276, 192, 0xf0101828)
        center_text("GAUNTLET COMPLETE!" if g.won else g.end_reason, 34, 0x62f29c if g.won else 0xff5a66)
        center_text("SCORE: " + str(g.score), 54, 0xffe058)
        center_text("TOTAL TIME: " + fmt_mmss(g.total_time), 72, 0xffffff, small=True)


def draw():
    clear(0x0b0f18)
    # TODO: draw active stage `g.stage_idx`
    draw_gauntlet_hud()
