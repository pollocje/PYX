"""Scaffold a new standardized PYX disc wired to lib/pyx_*.

Usage:
  python tools/new_disc.py my-game --title "MY GAME" --archetype tabletop --type quick --verb "DO IT!"
"""
import argparse
import datetime
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from disc_art_lib import make_starter_disc_art

TEMPLATES = {
    "tabletop": '''# {title}
import math
from pyx_ui import *
from pyx_loop import RunLoop
from pyx_score import quick_score, fmt_time
from pyx_cam import TabletopCam
from pyx_char import draw_face

ROUND_TIME = 30.0
loop = RunLoop(verb="{verb}", verb_sub="CLICK TARGETS!", verb_col=COL_GOLD)
tcam = TabletopCam(0.0, 5.5, 5.0, 0.0, 0.4, 0.0, fov=52.0)

class State:
    pass

g = State()


def start_run():
    g.time_left = ROUND_TIME
    g.hits = 0
    g.flash_t = 0.0
    g.tx = (rnd(1.0) - 0.5) * 3.0
    g.tz = (rnd(1.0) - 0.5) * 2.0
    sfx("start", 0.7)


def _init():
    psx(1, 1)
    loop.boot(start_run)


def _update():
    d, playing = loop.step(start_run)
    tcam.update_cursor(d)
    if g.flash_t > 0.0:
        g.flash_t = max(0.0, g.flash_t - d)
    if not playing:
        return
    g.time_left -= d
    if mouse_btnp(0) or btnp(4):
        hit = tcam.plane_point_y(0.5)
        if hit and math.hypot(hit[0] - g.tx, hit[2] - g.tz) < 0.9:
            g.hits += 1
            g.flash_t = 0.14
            g.tx = (rnd(1.0) - 0.5) * 3.2
            g.tz = (rnd(1.0) - 0.5) * 2.2
            sfx("good", 0.75)
        else:
            sfx("bad", 0.5)
    if g.time_left <= 0.0:
        sc = quick_score(g.hits / 20.0)
        sfx("win" if sc >= 2500 else "fail", 0.75)
        loop.finish(sc, f"{{g.hits}} HITS", "TIME UP!")


def _draw():
    cls(0x1a2234)
    fog(0x1a2234, 8, 24)
    light(-0.4, -1.0, -0.3, 0.48)
    tcam.apply()
    plane(0, 0, 0, 10, 10, 0x3b4d6b, tex=False)
    draw_face(g.tx, 0.65, g.tz, yaw=0.0, scale=0.75, expr="happy" if g.flash_t > 0 else "neutral")
    # Cursor crosshair
    rect(int(tcam.cx) - 4, int(tcam.cy), 9, 1, COL_GOLD)
    rect(int(tcam.cx), int(tcam.cy) - 4, 1, 9, COL_GOLD)
    if g.flash_t > 0.0:
        ui_edge_flash(COL_GREEN, 3)
    if loop.state == "title":
        ui_title_screen("{title}", "{tagline}", "MOUSE / ARROWS + CLICK")
    elif loop.state == "verb":
        loop.draw_verb()
    elif loop.state == "play":
        ui_topbar(f"HITS {{g.hits}}", fmt_time(g.time_left), "TARGET 20",
                  progress=g.time_left / ROUND_TIME, urgent=g.time_left < 5.0)
        ui_hint_bar("CLICK THE TARGETS!")
    elif loop.state == "over":
        ui_game_over_modal(loop.headline, loop.scores.score, loop.scores.detail,
                           [("HITS", g.hits)], best=loop.scores.best)
''',
    "fps": '''# {title}
import math
from pyx_ui import *
from pyx_loop import RunLoop
from pyx_score import quick_score, fmt_time
from pyx_cam import FPSCam
from pyx_char import draw_person

ROUND_TIME = 30.0
loop = RunLoop(verb="{verb}", verb_sub="AIM & CLICK!", verb_col=COL_GOLD)
fcam = FPSCam(0.0, 1.65, 5.0, yaw=0.0, pitch=0.0, fov=68.0)

class State:
    pass

g = State()


def start_run():
    g.time_left = ROUND_TIME
    g.hits = 0
    fcam.x, fcam.y, fcam.z = 0.0, 1.65, 5.0
    fcam.yaw, fcam.pitch = 0.0, 0.0
    g.tx = (rnd(1.0) - 0.5) * 6.0
    g.tz = -3.0 - rnd(3.0)
    sfx("start", 0.7)


def _init():
    psx(1, 1)
    loop.boot(start_run)


def _update():
    d, playing = loop.step(start_run)
    if not playing:
        return
    if fcam.ensure_lock_on_click():
        return
    fcam.update_look(d)
    g.time_left -= d
    if mouse_btnp(0) or btnp(4):
        fx, fy, fz = fcam.forward()
        dx, dy, dz = g.tx - fcam.x, 1.2 - fcam.y, g.tz - fcam.z
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)
        if dist > 0.1 and (dx * fx + dy * fy + dz * fz) / dist > 0.96:
            g.hits += 1
            g.tx = (rnd(1.0) - 0.5) * 6.0
            g.tz = -3.0 - rnd(3.0)
            sfx("good", 0.75)
        else:
            sfx("bad", 0.45)
    if g.time_left <= 0.0:
        sc = quick_score(g.hits / 15.0)
        sfx("win" if sc >= 2500 else "fail", 0.75)
        loop.finish(sc, f"{{g.hits}} HITS", "TIME UP!")


def _draw():
    cls(0x1b2438)
    fog(0x1b2438, 8, 28)
    light(-0.4, -1.0, -0.3, 0.48)
    fcam.apply()
    plane(0, 0, 0, 24, 24, 0x3b4d3e, tex=False)
    draw_person(g.tx, 0.0, g.tz, yaw=0.0, expr="shock")
    if loop.state == "title":
        ui_title_screen("{title}", "{tagline}", "CLICK TO LOCK MOUSE + SHOOT")
    elif loop.state == "verb":
        loop.draw_verb()
    elif loop.state == "play":
        rect(157, 120, 7, 1, COL_GOLD)
        rect(160, 117, 1, 7, COL_GOLD)
        ui_topbar(f"HITS {{g.hits}}", fmt_time(g.time_left), "",
                  progress=g.time_left / ROUND_TIME, urgent=g.time_left < 5.0)
        ui_hint_bar("MOUSE: AIM  CLICK: FIRE")
    elif loop.state == "over":
        ui_game_over_modal(loop.headline, loop.scores.score, loop.scores.detail,
                           [("HITS", g.hits)], best=loop.scores.best)
''',
    "3p": '''# {title}
import math
from pyx_ui import *
from pyx_loop import RunLoop
from pyx_score import endurance_score, fmt_time
from pyx_cam import ThirdPersonCam, lerp_angle
from pyx_char import draw_person
from pyx_phys import clamp_arena_circle

loop = RunLoop(verb="{verb}", verb_sub="COLLECT & SURVIVE!", verb_col=COL_GREEN)
pcam = ThirdPersonCam(0.0, 5.0, 8.0, 0.0, 1.0, 0.0, fov=58.0)

class State:
    pass

g = State()


def start_run():
    g.px, g.pz, g.pyaw = 0.0, 0.0, 0.0
    g.walk_t = 0.0
    g.coins = 0
    g.cx, g.cz = 3.0, -2.0
    g.time_left = 35.0
    sfx("start", 0.7)


def _init():
    psx(1, 1)
    loop.boot(start_run)


def _update():
    d, playing = loop.step(start_run)
    if not playing:
        return
    g.time_left -= d
    mx = (1.0 if btn(1) else 0.0) - (1.0 if btn(0) else 0.0)
    mz = (1.0 if btn(3) else 0.0) - (1.0 if btn(2) else 0.0)
    spd = math.hypot(mx, mz)
    if spd > 0.01:
        mx, mz = mx / spd, mz / spd
        g.px, g.pz = clamp_arena_circle(g.px + mx * 5.2 * d, g.pz + mz * 5.2 * d, 8.0)
        g.pyaw = lerp_angle(g.pyaw, math.degrees(math.atan2(mx, mz)), min(1.0, d * 12.0))
        g.walk_t += d * 10.0
    if math.hypot(g.px - g.cx, g.pz - g.cz) < 1.0:
        g.coins += 1
        ang = rnd(math.tau)
        rad = 2.0 + rnd(5.0)
        g.cx, g.cz = math.cos(ang) * rad, math.sin(ang) * rad
        sfx("good", 0.75)
    pcam.follow(d, (g.px, 4.8, g.pz + 6.8), (g.px, 1.0, g.pz))
    if g.time_left <= 0.0:
        sc = endurance_score(g.coins, 12.0)
        sfx("win" if sc >= 2500 else "fail", 0.75)
        loop.finish(sc, f"{{g.coins}} COINS", "TIME UP!")


def _draw():
    cls(0x1f2d42)
    fog(0x1f2d42, 10, 30)
    light(-0.4, -1.0, -0.3, 0.48)
    pcam.apply()
    plane(0, 0, 0, 20, 20, 0x456e4b, tex=False)
    draw_person(g.px, 0.0, g.pz, yaw=g.pyaw, walk_t=g.walk_t, walk_amp=1.0)
    sphere(g.cx, 0.6 + math.sin(t() * 5.0) * 0.12, g.cz, 0.35, COL_GOLD)
    if loop.state == "title":
        ui_title_screen("{title}", "{tagline}", "WASD / ARROWS TO MOVE")
    elif loop.state == "verb":
        loop.draw_verb()
    elif loop.state == "play":
        ui_topbar(f"COINS {{g.coins}}", fmt_time(g.time_left), "",
                  progress=g.time_left / 35.0, urgent=g.time_left < 5.0)
        ui_hint_bar("WASD: MOVE")
    elif loop.state == "over":
        ui_game_over_modal(loop.headline, loop.scores.score, loop.scores.detail,
                           [("COINS", g.coins)], best=loop.scores.best)
''',
    "side": '''# {title}
import math
from pyx_ui import *
from pyx_loop import RunLoop
from pyx_score import endurance_score, fmt_time
from pyx_cam import SideViewCam
from pyx_char import draw_person

loop = RunLoop(verb="{verb}", verb_sub="JUMP THE HURDLES!", verb_col=COL_CYAN)
scam = SideViewCam(0.0, 2.4, 9.5, ty=1.5, fov=55.0)

class State:
    pass

g = State()


def start_run():
    g.px, g.py, g.vy = 0.0, 0.0, 0.0
    g.walk_t = 0.0
    g.dist = 0.0
    g.hurdle_x = 8.0
    sfx("start", 0.7)


def _init():
    psx(1, 1)
    loop.boot(start_run)


def _update():
    d, playing = loop.step(start_run)
    if not playing:
        return
    g.px += 5.5 * d
    g.dist += 5.5 * d
    g.walk_t += d * 12.0
    if g.py <= 0.001 and (btnp(4) or keyp("space") or mouse_btnp(0)):
        g.vy = 8.5
        sfx("ui_click", 0.6)
    g.vy -= 20.0 * d
    g.py = max(0.0, g.py + g.vy * d)
    if g.py <= 0.0:
        g.vy = 0.0
    if abs(g.px - g.hurdle_x) < 0.45 and g.py < 0.75:
        sc = endurance_score(g.dist, 55.0)
        sfx("fail", 0.75)
        loop.finish(sc, f"{{int(g.dist)}}M RUN", "TRIPPED!")
        return
    if g.hurdle_x < g.px - 4.0:
        g.hurdle_x = g.px + 7.0 + rnd(5.0)
        sfx("good", 0.5)
    scam.track(d, g.px, lead_x=1.5)


def _draw():
    cls(0x202b40)
    fog(0x202b40, 12, 32)
    light(-0.4, -1.0, -0.3, 0.48)
    scam.apply()
    plane(g.px, 0, 0, 40, 6, 0x5c4a3e, tex=False)
    draw_person(g.px, g.py, 0.0, yaw=90.0, walk_t=g.walk_t, walk_amp=1.0)
    cube(g.hurdle_x, 0.45, 0.0, 0.35, 0.9, 1.4, COL_RED)
    if loop.state == "title":
        ui_title_screen("{title}", "{tagline}", "SPACE / CLICK TO JUMP")
    elif loop.state == "verb":
        loop.draw_verb()
    elif loop.state == "play":
        ui_topbar(f"{{int(g.dist)}}M", "", fmt_time(loop.run_t))
        ui_hint_bar("SPACE / CLICK: JUMP")
    elif loop.state == "over":
        ui_game_over_modal(loop.headline, loop.scores.score, loop.scores.detail,
                           [("DISTANCE", f"{{int(g.dist)}}M")], best=loop.scores.best)
''',
}


def main():
    ap = argparse.ArgumentParser(description="Scaffold a new standardized PYX disc.")
    ap.add_argument("slug", help="Folder name under discs/ (lowercase, hyphens)")
    ap.add_argument("--title", default=None, help="Display title (<= 24 chars)")
    ap.add_argument("--creator", default="dingle", help="Creator name")
    ap.add_argument("--archetype", choices=["tabletop", "fps", "3p", "side"], default="tabletop")
    ap.add_argument("--type", dest="ctype", choices=["quick", "endurance"], default="quick")
    ap.add_argument("--verb", default="PLAY!", help="WarioWare verb flash text")
    ap.add_argument("--tagline", default="A PYX HIGH-SCORE MICROGAME", help="Short back-of-box tagline")
    ap.add_argument("--force", action="store_true", help="Overwrite if folder exists")
    args = ap.parse_args()

    repo = Path(__file__).resolve().parent.parent
    disc_dir = repo / "discs" / args.slug
    if disc_dir.exists() and not args.force:
        print(f"ERROR: {disc_dir} already exists (pass --force to overwrite).")
        sys.exit(1)

    title = (args.title or args.slug.replace("-", " ")).upper()[:24]
    today = datetime.date.today().isoformat()
    (disc_dir / "textures").mkdir(parents=True, exist_ok=True)
    (disc_dir / "sounds").mkdir(parents=True, exist_ok=True)

    disc_txt = (
        "# PYX disc metadata\n"
        f"creator {args.creator}\n"
        "highscore true\n"
        f"challenge_type {args.ctype}\n"
        f"archetype {args.archetype}\n"
        f"verb {args.verb.upper()}\n"
        f"tagline {args.tagline}\n"
        f"created {today}\n"
    )
    (disc_dir / "disc.txt").write_text(disc_txt, encoding="utf-8")
    code = TEMPLATES[args.archetype].format(
        title=title,
        verb=args.verb.upper(),
        tagline=args.tagline.upper(),
    )
    (disc_dir / "main.py").write_text(code, encoding="utf-8")
    make_starter_disc_art(args.slug, str(disc_dir / "textures" / "disc.png"))
    print(f"Created standardized disc at {disc_dir}")


if __name__ == "__main__":
    main()
