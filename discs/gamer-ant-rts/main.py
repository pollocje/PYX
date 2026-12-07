# ANT HILL RTS
# Gamer Mode Pt 3: Command your ant colony in a StarCraft-lite backyard war!
#   Left-Click / Drag: Select / Box-Select ants (double-click selects type)
#   Right-Click: Gather food (workers), Attack enemies/hill, or Move
#   1 / 2 (or HUD buttons): Train Worker (50F) / Soldier (75F) from Queen
#   3 / A: Select All Soldiers  |  4 / Q: Select Workers  |  Space: Charge Hill
import math

SCREEN_W = 320
SCREEN_H = 240
TOP_H = 16
BOT_Y = 202
PLAY_TOP = TOP_H
PLAY_BOT = BOT_Y

HILL_MAX_HP = 420
TIME_LIMIT = 180.0
MAX_POP = 18

WORKER_COST = 50
SOLDIER_COST = 75
WORKER_TIME = 1.45
SOLDIER_TIME = 2.05

MY_HILL_X = 40.0
MY_HILL_Y = 109.0
EN_HILL_X = 280.0
EN_HILL_Y = 109.0


class State:
    pass


g = State()
g.best_score = 0


# ============================================================================
# MATH, TEXT & AUDIO HELPERS
# ============================================================================

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def lerp(a, b, k):
    return a + (b - a) * k


def dist2(x1, y1, x2, y2):
    dx = x2 - x1
    dy = y2 - y1
    return dx * dx + dy * dy


def dist(x1, y1, x2, y2):
    return math.sqrt(dist2(x1, y1, x2, y2))


def fmt_time(sec):
    s = max(0.0, sec)
    tenths = int(round(s * 10.0))
    return str(tenths // 10) + "." + str(tenths % 10)


def center_x(s, small=False):
    cw = 4 if small else 7
    return int(160 - (len(s) * cw) * 0.5)


def shadow_text(s, x, y, col, small=False):
    text(s, int(x) + 1, int(y) + 1, 0x0a0d12, small=small)
    text(s, int(x), int(y), col, small=small)


def center_text(s, y, col, small=False):
    shadow_text(s, center_x(s, small), y, col, small=small)


def safe_sfx(name, vol=0.8):
    try:
        sfx(name, vol)
    except Exception:
        pass


def submit_highscore(score, detail):
    if challenge_mode():
        challenge_submit(int(score), detail)


def add_popup(msg, x, y, col, life=0.85):
    g.popups.append([msg, float(x), float(y), col, 0.0, life])


def add_ping(x, y, col, label=""):
    g.pings.append([float(x), float(y), col, 0.0, 0.55, label])


def add_spark(x, y, col, count=5, spd=34.0, life=0.32):
    for _ in range(count):
        ang = rnd(6.283)
        sp = spd * (0.35 + rnd(0.85))
        g.sparks.append([
            float(x), float(y),
            math.cos(ang) * sp, math.sin(ang) * sp,
            col, 0.0, life * (0.7 + rnd(0.5))
        ])


def show_banner(msg, col=0xffdf48, dur=1.4):
    g.banner_msg = msg
    g.banner_col = col
    g.banner_t = dur


# ============================================================================
# STATIC TERRAIN & UNIT FACTORY
# ============================================================================

def build_terrain():
    # Subtle grass patches, pebbles, dirt path dots (deterministic aesthetic)
    g.grass_patches = [
        (16, 22, 54, 32, 0x458b3a),
        (106, 24, 62, 28, 0x4b9640),
        (196, 22, 68, 30, 0x458b3a),
        (26, 152, 64, 38, 0x4b9640),
        (124, 148, 72, 40, 0x458b3a),
        (224, 150, 74, 36, 0x4b9640),
        (134, 78, 52, 56, 0x54a046),
    ]
    g.pebbles = [
        (92, 108, 4, 3, 0x7a8078),
        (124, 64, 3, 3, 0x868c82),
        (196, 148, 4, 3, 0x767c74),
        (228, 108, 4, 3, 0x828880),
        (160, 38, 5, 3, 0x7e847a),
        (158, 180, 4, 3, 0x787e76),
    ]
    g.tufts = [
        (18, 58), (24, 162), (66, 28), (114, 182), (144, 52),
        (184, 168), (212, 34), (254, 182), (298, 54), (294, 164),
        (108, 134), (210, 78),
    ]


def build_foods():
    # 5 picnic food patches across the clearing
    g.foods = [
        {"id": 0, "x": 86.0,  "y": 46.0,  "kind": "sugar",  "amt": 150, "max": 150},
        {"id": 1, "x": 80.0,  "y": 172.0, "kind": "cookie", "amt": 150, "max": 150},
        {"id": 2, "x": 160.0, "y": 108.0, "kind": "melon",  "amt": 270, "max": 270},
        {"id": 3, "x": 234.0, "y": 48.0,  "kind": "donut",  "amt": 150, "max": 150},
        {"id": 4, "x": 238.0, "y": 172.0, "kind": "sugar",  "amt": 150, "max": 150},
    ]


def spawn_ant(team, kind, x, y):
    g.next_uid += 1
    is_s = (kind == "soldier")
    u = {
        "id": g.next_uid,
        "team": team,          # 0 = player (blue), 1 = rival (red)
        "kind": kind,          # "worker" or "soldier"
        "x": float(x),
        "y": float(y),
        "ang": 0.0 if team == 0 else 3.14159,
        "hp": 88 if is_s else 42,
        "max_hp": 88 if is_s else 42,
        "spd": 50.0 if is_s else 44.0,
        "dmg": 15 if is_s else 5,
        "atk_cd": 0.0,
        "atk_rate": 0.56 if is_s else 0.78,
        "bite_t": 0.0,
        "flash": 0.0,
        "sel": False,
        "order": "idle",       # idle, move, amove, gather, return, attack_unit, attack_hill
        "tx": float(x),
        "ty": float(y),
        "food_id": -1,
        "target_id": -1,
        "carry": 0,
        "harvest_t": 0.0,
        "walk_t": rnd(6.28),
        "alive": True,
    }
    g.units.append(u)
    return u


def count_team(team, kind=None):
    n = 0
    for u in g.units:
        if u["alive"] and u["team"] == team:
            if kind is None or u["kind"] == kind:
                n += 1
    return n


def nearest_food(x, y):
    best = None
    best_d = 1e9
    for f in g.foods:
        if f["amt"] > 0:
            dd = dist2(x, y, f["x"], f["y"])
            if dd < best_d:
                best_d = dd
                best = f
    return best


def unit_by_id(uid):
    for u in g.units:
        if u["id"] == uid and u["alive"]:
            return u
    return None


def hill_pos(team):
    return (MY_HILL_X, MY_HILL_Y) if team == 0 else (EN_HILL_X, EN_HILL_Y)


# ============================================================================
# MODULAR GAME LIFECYCLE (reusable by Gamer Mode Gauntlet)
# ============================================================================

def reset_match():
    g.elapsed = 0.0
    g.score = 0
    g.won = False
    g.over_t = 0.0
    g.next_uid = 0

    g.my_hill_hp = HILL_MAX_HP
    g.en_hill_hp = HILL_MAX_HP
    g.my_hill_flash = 0.0
    g.en_hill_flash = 0.0
    g.my_food = 100
    g.en_food = 85

    # Production queues: list of ("worker"|"soldier", remaining_time, total_time)
    g.my_queue = []
    g.en_queue = []

    # Stats for efficiency scoring
    g.food_gathered = 0
    g.units_trained = 0
    g.units_lost = 0
    g.enemies_killed = 0
    g.first_order_given = False
    g.under_attack_cd = 0.0

    # Rival AI timers
    g.ai_think_t = 0.8
    g.ai_wave_t = 13.0
    g.ai_wave_num = 0

    # Selection & input state
    g.dragging = False
    g.drag_x0 = 0
    g.drag_y0 = 0
    g.drag_x1 = 0
    g.drag_y1 = 0
    g.last_click_t = -9.0
    g.last_click_kind = ""
    g.prev_k1 = False
    g.prev_k2 = False
    g.prev_k3 = False
    g.prev_k4 = False
    g.prev_ka = False
    g.prev_kq = False
    g.prev_sp = False
    g.shake = 0.0

    # Effects
    g.units = []
    g.pings = []
    g.sparks = []
    g.popups = []
    g.banner_msg = ""
    g.banner_col = 0xffdf48
    g.banner_t = 0.0

    build_terrain()
    build_foods()

    # Player starting ants: 3 Workers + 1 Scout Soldier (1 worker auto-gathering!)
    w0 = spawn_ant(0, "worker", MY_HILL_X + 26, MY_HILL_Y - 18)
    w0["order"] = "gather"
    w0["food_id"] = 0
    w1 = spawn_ant(0, "worker", MY_HILL_X + 28, MY_HILL_Y + 4)
    w2 = spawn_ant(0, "worker", MY_HILL_X + 24, MY_HILL_Y + 22)
    s0 = spawn_ant(0, "soldier", MY_HILL_X + 42, MY_HILL_Y - 2)
    # Pre-select the 2 idle workers so first-time players see green rings right away!
    w1["sel"] = True
    w2["sel"] = True

    # Rival starting ants: 2 Workers harvesting + 1 Defender Soldier
    ew0 = spawn_ant(1, "worker", EN_HILL_X - 26, EN_HILL_Y - 16)
    ew0["order"] = "gather"
    ew0["food_id"] = 3
    ew1 = spawn_ant(1, "worker", EN_HILL_X - 26, EN_HILL_Y + 18)
    ew1["order"] = "gather"
    ew1["food_id"] = 4
    es0 = spawn_ant(1, "soldier", EN_HILL_X - 40, EN_HILL_Y + 2)
    es0["order"] = "amove"
    es0["tx"] = EN_HILL_X - 44
    es0["ty"] = EN_HILL_Y


def init_game():
    clear_fx()
    stop_sounds()
    mouse_lock(False)
    g.mode = "title"
    reset_match()


def start_run():
    if challenge_mode():
        seed_rnd(challenge_seed())
    mouse_lock(False)
    g.mode = "play"
    reset_match()
    show_banner("GATHER FOOD! CRUSH THE RED COLONY!", 0x52f2ff, 2.2)
    safe_sfx("spawn", 0.8)


def compute_score(won):
    eff = clamp((g.enemies_killed * 120) - (g.units_lost * 35), 0, 2200)
    econ = min(900, g.food_gathered)
    hill_dmg = int(((HILL_MAX_HP - g.en_hill_hp) / float(HILL_MAX_HP)) * 1100.0)
    if won:
        speed = max(0, int((150.0 - g.elapsed) * 26.0))
        hp_b = int(g.my_hill_hp * 3.0)
        return 2600 + speed + hp_b + eff + econ
    return hill_dmg + eff // 2 + econ // 2


def finish_run(won):
    g.mode = "over"
    g.won = won
    g.over_t = t()
    g.dragging = False
    g.score = compute_score(won)
    if g.score > g.best_score:
        g.best_score = g.score
    if won:
        safe_sfx("victory", 0.9)
        add_spark(EN_HILL_X, EN_HILL_Y, 0xffdf48, 22, 68.0, 0.75)
        add_spark(EN_HILL_X, EN_HILL_Y, 0xc8743a, 16, 54.0, 0.65)
        detail = "WIN " + fmt_time(g.elapsed) + "s"
    else:
        safe_sfx("defeat", 0.9)
        add_spark(MY_HILL_X, MY_HILL_Y, 0xff5258, 20, 62.0, 0.7)
        pct = int(round((HILL_MAX_HP - g.en_hill_hp) * 100.0 / HILL_MAX_HP))
        detail = str(pct) + "% HILL"
    submit_highscore(g.score, detail)


# ============================================================================
# PRODUCTION & COMMANDS
# ============================================================================

def queue_unit(team, kind):
    cost = WORKER_COST if kind == "worker" else SOLDIER_COST
    ttime = WORKER_TIME if kind == "worker" else SOLDIER_TIME
    q = g.my_queue if team == 0 else g.en_queue
    food = g.my_food if team == 0 else g.en_food
    pop = count_team(team) + len(q)

    if len(q) >= 5:
        if team == 0:
            safe_sfx("error", 0.65)
            add_popup("QUEUE FULL!", MY_HILL_X + 18, MY_HILL_Y - 24, 0xff8848, 0.75)
        return False
    if pop >= MAX_POP:
        if team == 0:
            safe_sfx("error", 0.65)
            add_popup("MAX POP 18!", MY_HILL_X + 18, MY_HILL_Y - 24, 0xff8848, 0.75)
        return False
    if food < cost:
        if team == 0:
            safe_sfx("error", 0.65)
            add_popup("NEED " + str(cost) + " FOOD", MY_HILL_X + 20, MY_HILL_Y - 24, 0xff5862, 0.75)
        return False

    if team == 0:
        g.my_food -= cost
        safe_sfx("select", 0.72)
        add_popup("-" + str(cost) + "F", MY_HILL_X + 8, MY_HILL_Y - 24, 0xffdf48, 0.65)
    else:
        g.en_food -= cost
    q.append([kind, ttime, ttime])
    return True


def update_queues(d):
    for team in (0, 1):
        q = g.my_queue if team == 0 else g.en_queue
        if len(q) == 0:
            continue
        q[0][1] -= d
        if q[0][1] <= 0.0:
            kind = q[0][0]
            q.pop(0)
            hx, hy = hill_pos(team)
            ang = (rnd(1.8) - 0.9) + (0.0 if team == 0 else 3.14159)
            sx = clamp(hx + math.cos(ang) * 26.0, 12.0, SCREEN_W - 12.0)
            sy = clamp(hy + math.sin(ang) * 24.0, PLAY_TOP + 10.0, PLAY_BOT - 10.0)
            u = spawn_ant(team, kind, sx, sy)
            if team == 0:
                g.units_trained += 1
                safe_sfx("spawn", 0.78)
                add_spark(sx, sy, 0x52f2ff if kind == "soldier" else 0xffdf48, 6, 30.0, 0.32)
                if kind == "worker":
                    # Auto-rally new worker to nearest food!
                    nf = nearest_food(hx, hy)
                    if nf is not None:
                        u["order"] = "gather"
                        u["food_id"] = nf["id"]
                else:
                    # Rally newly trained soldiers just outside hill
                    u["order"] = "amove"
                    u["tx"] = MY_HILL_X + 54.0 + (rnd(18.0) - 9.0)
                    u["ty"] = MY_HILL_Y + (rnd(44.0) - 22.0)
            else:
                if kind == "worker":
                    nf = nearest_food(hx, hy)
                    if nf is not None:
                        u["order"] = "gather"
                        u["food_id"] = nf["id"]
                else:
                    u["order"] = "amove"
                    u["tx"] = EN_HILL_X - 46.0 + (rnd(16.0) - 8.0)
                    u["ty"] = EN_HILL_Y + (rnd(46.0) - 23.0)


def select_by_kind(kind, idle_only=False):
    picked = 0
    for u in g.units:
        if u["alive"] and u["team"] == 0:
            ok = (u["kind"] == kind) and (not idle_only or u["order"] == "idle")
            u["sel"] = ok
            if ok:
                picked += 1
    if picked == 0 and idle_only:
        return select_by_kind(kind, False)
    if picked > 0:
        safe_sfx("select", 0.72)
    return picked


def selected_units():
    res = []
    for u in g.units:
        if u["alive"] and u["team"] == 0 and u["sel"]:
            res.append(u)
    return res


def issue_right_click(mx, my):
    sel = selected_units()
    if len(sel) == 0:
        return

    g.first_order_given = True
    safe_sfx("order", 0.78)

    # 1. Check food node click
    hit_food = None
    for f in g.foods:
        if f["amt"] > 0 and dist(mx, my, f["x"], f["y"]) <= 18.0:
            hit_food = f
            break
    if hit_food is not None:
        add_ping(hit_food["x"], hit_food["y"], 0xffdf48, "GATHER")
        for i, u in enumerate(sel):
            if u["kind"] == "worker":
                u["order"] = "gather"
                u["food_id"] = hit_food["id"]
                u["target_id"] = -1
            else:
                ang = (i / float(max(1, len(sel)))) * 6.283
                u["order"] = "amove"
                u["tx"] = clamp(hit_food["x"] + math.cos(ang) * 16.0, 10.0, SCREEN_W - 10.0)
                u["ty"] = clamp(hit_food["y"] + math.sin(ang) * 16.0, PLAY_TOP + 8.0, PLAY_BOT - 8.0)
                u["target_id"] = -1
        return

    # 2. Check rival ant hill click
    if dist(mx, my, EN_HILL_X, EN_HILL_Y) <= 26.0:
        add_ping(EN_HILL_X, EN_HILL_Y, 0xff4858, "ATTACK!")
        for u in sel:
            u["order"] = "attack_hill"
            u["target_id"] = -1
        return

    # 3. Check enemy ant click
    hit_en = None
    best_d = 15.0
    for u in g.units:
        if u["alive"] and u["team"] == 1:
            dd = dist(mx, my, u["x"], u["y"])
            if dd < best_d:
                best_d = dd
                hit_en = u
    if hit_en is not None:
        add_ping(hit_en["x"], hit_en["y"], 0xff4858, "ATTACK")
        for u in sel:
            u["order"] = "attack_unit"
            u["target_id"] = hit_en["id"]
        return

    # 4. Open ground: spread formation so ants look like a real army!
    add_ping(mx, my, 0x62f29c, "MOVE")
    n = len(sel)
    cols = max(1, int(math.ceil(math.sqrt(n))))
    for i, u in enumerate(sel):
        ox = ((i % cols) - (cols - 1) * 0.5) * 12.0
        oy = ((i // cols) - ((n - 1) // cols) * 0.5) * 12.0
        u["tx"] = clamp(mx + ox, 10.0, SCREEN_W - 10.0)
        u["ty"] = clamp(my + oy, PLAY_TOP + 8.0, PLAY_BOT - 8.0)
        u["target_id"] = -1
        u["order"] = "amove" if u["kind"] == "soldier" else "move"


def handle_player_input():
    mx = mouse_x()
    my = mouse_y()

    # Edge-detected hotkeys
    k1 = key("1")
    k2 = key("2")
    k3 = key("3")
    k4 = key("4")
    ka = key("a")
    kq = key("q")
    sp = key("space")

    if k1 and not g.prev_k1:
        queue_unit(0, "worker")
    if k2 and not g.prev_k2:
        queue_unit(0, "soldier")
    if (k3 and not g.prev_k3) or (ka and not g.prev_ka):
        select_by_kind("soldier")
    if (k4 and not g.prev_k4) or (kq and not g.prev_kq):
        select_by_kind("worker", idle_only=True)
    if sp and not g.prev_sp:
        # Quick charge rival colony!
        sel = selected_units()
        if len(sel) == 0:
            select_by_kind("soldier")
            sel = selected_units()
        if len(sel) > 0:
            g.first_order_given = True
            safe_sfx("order", 0.8)
            add_ping(EN_HILL_X, EN_HILL_Y, 0xff4858, "CHARGE!")
            for u in sel:
                u["order"] = "attack_hill"
                u["target_id"] = -1

    g.prev_k1, g.prev_k2, g.prev_k3, g.prev_k4 = k1, k2, k3, k4
    g.prev_ka, g.prev_kq, g.prev_sp = ka, kq, sp

    # Left-click handling
    if mouse_btnp(0):
        # Bottom StarCraft command buttons?
        if my >= BOT_Y:
            if 96 <= mx < 164 and 206 <= my <= 236:
                queue_unit(0, "worker")
            elif 168 <= mx < 236 and 206 <= my <= 236:
                queue_unit(0, "soldier")
            elif 240 <= mx < 278 and 206 <= my <= 236:
                select_by_kind("soldier")
            elif 280 <= mx < 316 and 206 <= my <= 236:
                select_by_kind("worker", idle_only=True)
            return

        if PLAY_TOP <= my < PLAY_BOT:
            g.dragging = True
            g.drag_x0 = mx
            g.drag_y0 = my
            g.drag_x1 = mx
            g.drag_y1 = my

    if g.dragging:
        g.drag_x1 = clamp(mx, 0, SCREEN_W - 1)
        g.drag_y1 = clamp(my, PLAY_TOP, PLAY_BOT - 1)
        if not mouse_btn(0):
            g.dragging = False
            x0 = min(g.drag_x0, g.drag_x1)
            x1 = max(g.drag_x0, g.drag_x1)
            y0 = min(g.drag_y0, g.drag_y1)
            y1 = max(g.drag_y0, g.drag_y1)
            shift = key("shift")
            if (x1 - x0) + (y1 - y0) >= 8:
                # Box select!
                got = 0
                for u in g.units:
                    if u["alive"] and u["team"] == 0:
                        inside = (x0 <= u["x"] <= x1) and (y0 <= u["y"] <= y1)
                        if inside:
                            u["sel"] = True
                            got += 1
                        elif not shift:
                            u["sel"] = False
                if got > 0:
                    safe_sfx("select", 0.72)
            else:
                # Single click select (or double-click same type!)
                hit = None
                best_d = 14.0
                for u in g.units:
                    if u["alive"] and u["team"] == 0:
                        dd = dist(mx, my, u["x"], u["y"])
                        if dd < best_d:
                            best_d = dd
                            hit = u
                if not shift:
                    for u in g.units:
                        if u["team"] == 0:
                            u["sel"] = False
                if hit is not None:
                    now = t()
                    if now - g.last_click_t < 0.35 and g.last_click_kind == hit["kind"]:
                        select_by_kind(hit["kind"])
                    else:
                        hit["sel"] = True
                        safe_sfx("select", 0.72)
                    g.last_click_t = now
                    g.last_click_kind = hit["kind"]

    # Right-click orders
    if mouse_btnp(1) and PLAY_TOP <= my < PLAY_BOT:
        issue_right_click(mx, my)


# ============================================================================
# UNIT AI, COMBAT & RIVAL COLONY BRAIN
# ============================================================================

def move_toward(u, tx, ty, d, stop_r=3.0):
    dx = tx - u["x"]
    dy = ty - u["y"]
    dd = math.sqrt(dx * dx + dy * dy)
    if dd <= stop_r:
        return True
    step = min(dd, u["spd"] * d)
    u["x"] += (dx / dd) * step
    u["y"] += (dy / dd) * step
    u["ang"] = math.atan2(dy, dx)
    u["walk_t"] += d * 15.0
    return False


def find_nearest_enemy(u, max_r):
    best = None
    best_d = max_r * max_r
    for o in g.units:
        if o["alive"] and o["team"] != u["team"]:
            dd = dist2(u["x"], u["y"], o["x"], o["y"])
            if dd < best_d:
                best_d = dd
                best = o
    return best


def damage_unit(attacker, victim):
    attacker["atk_cd"] = attacker["atk_rate"]
    attacker["bite_t"] = 0.16
    victim["hp"] -= attacker["dmg"]
    victim["flash"] = 0.14
    add_spark(victim["x"], victim["y"], 0xffdf48 if attacker["team"] == 0 else 0xff5258, 4, 28.0, 0.25)
    safe_sfx("bite", 0.48)
    if victim["hp"] <= 0:
        victim["alive"] = False
        victim["sel"] = False
        add_spark(victim["x"], victim["y"], 0x48b8ff if victim["team"] == 0 else 0xff5248, 8, 42.0, 0.38)
        if victim["team"] == 0:
            g.units_lost += 1
        else:
            g.enemies_killed += 1


def damage_hill(attacker, target_team):
    attacker["atk_cd"] = attacker["atk_rate"]
    attacker["bite_t"] = 0.16
    hx, hy = hill_pos(target_team)
    add_spark(hx + (rnd(14) - 7), hy + (rnd(14) - 7), 0xd88848, 5, 36.0, 0.30)
    safe_sfx("hillhit", 0.58)
    if target_team == 1:
        g.en_hill_hp = max(0, g.en_hill_hp - attacker["dmg"])
        g.en_hill_flash = 0.16
        g.shake = max(g.shake, 0.14)
        if g.en_hill_hp <= 0:
            finish_run(True)
    else:
        g.my_hill_hp = max(0, g.my_hill_hp - attacker["dmg"])
        g.my_hill_flash = 0.18
        g.shake = max(g.shake, 0.22)
        if g.under_attack_cd <= 0.0:
            g.under_attack_cd = 4.5
            show_banner("YOUR ANT HILL IS UNDER ATTACK!", 0xff4858, 1.8)
        if g.my_hill_hp <= 0:
            finish_run(False)


def update_units(d):
    for u in g.units:
        if not u["alive"]:
            continue
        u["atk_cd"] = max(0.0, u["atk_cd"] - d)
        u["bite_t"] = max(0.0, u["bite_t"] - d)
        u["flash"] = max(0.0, u["flash"] - d)

        opp_team = 1 - u["team"]
        ohx, ohy = hill_pos(opp_team)
        mhx, mhy = hill_pos(u["team"])
        order = u["order"]

        # --- WORKER HARVESTING LOOP ---
        if u["kind"] == "worker" and order == "gather":
            fnode = None
            if 0 <= u["food_id"] < len(g.foods) and g.foods[u["food_id"]]["amt"] > 0:
                fnode = g.foods[u["food_id"]]
            else:
                fnode = nearest_food(u["x"], u["y"])
                if fnode is not None:
                    u["food_id"] = fnode["id"]
                else:
                    u["order"] = "idle"
                    continue
            if move_toward(u, fnode["x"], fnode["y"], d, stop_r=11.0):
                u["harvest_t"] += d
                u["walk_t"] += d * 9.0
                if u["harvest_t"] >= 1.05:
                    u["harvest_t"] = 0.0
                    take = min(15, fnode["amt"])
                    fnode["amt"] -= take
                    u["carry"] = take
                    u["order"] = "return"
            continue

        if u["kind"] == "worker" and order == "return":
            if move_toward(u, mhx, mhy, d, stop_r=17.0):
                if u["carry"] > 0:
                    if u["team"] == 0:
                        g.my_food += u["carry"]
                        g.food_gathered += u["carry"]
                        add_popup("+" + str(u["carry"]), mhx + (rnd(14) - 7), mhy - 18, 0xffdf48, 0.75)
                        safe_sfx("gather", 0.55)
                    else:
                        g.en_food += u["carry"]
                    u["carry"] = 0
                u["order"] = "gather"
            continue

        # --- EXPLICIT ATTACK UNIT ---
        if order == "attack_unit":
            tgt = unit_by_id(u["target_id"])
            if tgt is None:
                u["order"] = "amove" if u["kind"] == "soldier" else "idle"
                u["tx"], u["ty"] = u["x"], u["y"]
            else:
                if dist(u["x"], u["y"], tgt["x"], tgt["y"]) <= 12.5:
                    u["ang"] = math.atan2(tgt["y"] - u["y"], tgt["x"] - u["x"])
                    if u["atk_cd"] <= 0.0:
                        damage_unit(u, tgt)
                else:
                    move_toward(u, tgt["x"], tgt["y"], d, stop_r=10.5)
            continue

        # --- ATTACK RIVAL HILL (engages defending enemies in melee range too!) ---
        if order == "attack_hill":
            close_en = find_nearest_enemy(u, 36.0 if u["kind"] == "soldier" else 16.0)
            if close_en is not None and dist(u["x"], u["y"], ohx, ohy) > 34.0:
                if dist(u["x"], u["y"], close_en["x"], close_en["y"]) <= 12.5:
                    u["ang"] = math.atan2(close_en["y"] - u["y"], close_en["x"] - u["x"])
                    if u["atk_cd"] <= 0.0:
                        damage_unit(u, close_en)
                else:
                    move_toward(u, close_en["x"], close_en["y"], d, stop_r=10.5)
            else:
                if dist(u["x"], u["y"], ohx, ohy) <= 24.0:
                    u["ang"] = math.atan2(ohy - u["y"], ohx - u["x"])
                    if u["atk_cd"] <= 0.0:
                        damage_hill(u, opp_team)
                else:
                    move_toward(u, ohx, ohy, d, stop_r=22.0)
            continue

        # --- MOVE (pure move) ---
        if order == "move":
            if move_toward(u, u["tx"], u["ty"], d, stop_r=4.0):
                u["order"] = "idle"
            continue

        # --- ATTACK-MOVE OR IDLE AUTO-ENGAGE ---
        aggro_r = 46.0 if u["kind"] == "soldier" else 16.0
        en = find_nearest_enemy(u, aggro_r)
        if en is not None:
            if dist(u["x"], u["y"], en["x"], en["y"]) <= 12.5:
                u["ang"] = math.atan2(en["y"] - u["y"], en["x"] - u["x"])
                if u["atk_cd"] <= 0.0:
                    damage_unit(u, en)
            else:
                move_toward(u, en["x"], en["y"], d, stop_r=10.5)
            continue

        # Soldiers near enemy hill naturally bite it!
        if u["kind"] == "soldier" and dist(u["x"], u["y"], ohx, ohy) <= 44.0:
            if dist(u["x"], u["y"], ohx, ohy) <= 24.0:
                u["ang"] = math.atan2(ohy - u["y"], ohx - u["x"])
                if u["atk_cd"] <= 0.0:
                    damage_hill(u, opp_team)
            else:
                move_toward(u, ohx, ohy, d, stop_r=22.0)
            continue

        if order == "amove":
            if move_toward(u, u["tx"], u["ty"], d, stop_r=5.0):
                u["order"] = "idle"

    # Soft unit-to-unit separation + arena clamp
    alive = [u for u in g.units if u["alive"]]
    n = len(alive)
    for i in range(n):
        a = alive[i]
        for j in range(i + 1, n):
            b = alive[j]
            dx = b["x"] - a["x"]
            dy = b["y"] - a["y"]
            d2 = dx * dx + dy * dy
            min_d = 9.0
            if 0.01 < d2 < min_d * min_d:
                dd = math.sqrt(d2)
                push = (min_d - dd) * 0.35
                nx = (dx / dd) * push
                ny = (dy / dd) * push
                a["x"] -= nx
                a["y"] -= ny
                b["x"] += nx
                b["y"] += ny
        a["x"] = clamp(a["x"], 8.0, SCREEN_W - 8.0)
        a["y"] = clamp(a["y"], PLAY_TOP + 7.0, PLAY_BOT - 7.0)
    g.units = alive


def update_rival_ai(d):
    g.ai_think_t -= d
    g.ai_wave_t -= d

    # 1. Economy & production brain
    if g.ai_think_t <= 0.0:
        g.ai_think_t = 1.65
        en_w = count_team(1, "worker")
        en_s = count_team(1, "soldier")
        # Keep 3-4 workers gathering
        for u in g.units:
            if u["alive"] and u["team"] == 1 and u["kind"] == "worker" and u["order"] == "idle":
                nf = nearest_food(EN_HILL_X, EN_HILL_Y)
                if nf is not None:
                    u["order"] = "gather"
                    u["food_id"] = nf["id"]
        if en_w < 3 and g.en_food >= WORKER_COST and len(g.en_queue) < 2:
            queue_unit(1, "worker")
        elif en_s < 9 and g.en_food >= SOLDIER_COST and len(g.en_queue) < 2:
            queue_unit(1, "soldier")
        elif en_w < 4 and g.en_food >= WORKER_COST + 50 and len(g.en_queue) == 0:
            queue_unit(1, "worker")

        # Recall idle defenders if player is attacking enemy hill!
        threat = None
        for u in g.units:
            if u["alive"] and u["team"] == 0 and dist(u["x"], u["y"], EN_HILL_X, EN_HILL_Y) < 76.0:
                threat = u
                break
        if threat is not None:
            for u in g.units:
                if u["alive"] and u["team"] == 1 and u["kind"] == "soldier" and u["order"] != "attack_unit":
                    u["order"] = "amove"
                    u["tx"] = threat["x"]
                    u["ty"] = threat["y"]

    # 2. Periodic attack waves to keep RTS action tense!
    if g.ai_wave_t <= 0.0:
        g.ai_wave_num += 1
        g.ai_wave_t = max(12.5, 20.0 - g.ai_wave_num * 1.1)
        soldiers = [u for u in g.units if u["alive"] and u["team"] == 1 and u["kind"] == "soldier"]
        min_wave = 2 if g.ai_wave_num <= 2 else 3
        if len(soldiers) >= min_wave:
            # Keep 1 defender at home if possible, send rest!
            send = soldiers[1:] if len(soldiers) > 2 else soldiers
            for u in send:
                if g.ai_wave_num == 1 and g.foods[2]["amt"] > 0:
                    # First skirmish contests the middle watermelon!
                    u["order"] = "amove"
                    u["tx"] = 160.0 + (rnd(24.0) - 12.0)
                    u["ty"] = 108.0 + (rnd(24.0) - 12.0)
                else:
                    u["order"] = "attack_hill"
            if g.ai_wave_num >= 2:
                show_banner("RED ANT RAID INCOMING!", 0xff7048, 1.5)


def update_fx(d):
    alive_p = []
    for p in g.pings:
        p[3] += d
        if p[3] < p[4]:
            alive_p.append(p)
    g.pings = alive_p

    alive_s = []
    for s in g.sparks:
        s[5] += d
        if s[5] < s[6]:
            s[0] += s[2] * d
            s[1] += s[3] * d
            s[2] *= max(0.0, 1.0 - d * 3.5)
            s[3] *= max(0.0, 1.0 - d * 3.5)
            alive_s.append(s)
    g.sparks = alive_s

    alive_pop = []
    for p in g.popups:
        p[4] += d
        p[2] -= d * 18.0
        if p[4] < p[5]:
            alive_pop.append(p)
    g.popups = alive_pop


def update_game(d):
    g.shake = max(0.0, g.shake - d * 2.5)
    g.my_hill_flash = max(0.0, g.my_hill_flash - d)
    g.en_hill_flash = max(0.0, g.en_hill_flash - d)
    g.under_attack_cd = max(0.0, g.under_attack_cd - d)
    if g.banner_t > 0.0:
        g.banner_t = max(0.0, g.banner_t - d)

    update_fx(d)

    if g.mode == "title":
        # Live ant colony bustling in background!
        update_units(d * 0.65)
        if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
            start_run()
        return

    if g.mode == "over":
        if not challenge_mode() and t() - g.over_t > 0.65:
            if btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0):
                start_run()
        return

    g.elapsed += d
    if g.elapsed >= TIME_LIMIT:
        finish_run(False)
        return

    handle_player_input()
    update_queues(d)
    update_rival_ai(d)
    update_units(d)


# ============================================================================
# 2D / 2.5D TOP-DOWN RENDERING (PIXEL-CRISP 320x240)
# ============================================================================

def draw_outline_rect(x, y, w, h, col):
    x, y, w, h = int(x), int(y), int(w), int(h)
    if w <= 0 or h <= 0:
        return
    rect(x, y, w, 1, col)
    rect(x, y + h - 1, w, 1, col)
    rect(x, y, 1, h, col)
    rect(x + w - 1, y, 1, h, col)


def draw_battlefield(ox, oy):
    # Lush backyard clearing grass base
    rect(0, PLAY_TOP, SCREEN_W, PLAY_BOT - PLAY_TOP, 0x4f9b42)
    for gx, gy, gw, gh, gc in g.grass_patches:
        rect(gx + ox, gy + oy, gw, gh, gc)

    # Subtle worn dirt ant-trails linking hills & food
    trails = [
        (40, 109, 86, 46), (40, 109, 80, 172), (40, 109, 160, 108),
        (280, 109, 234, 48), (280, 109, 238, 172), (280, 109, 160, 108),
    ]
    for x0, y0, x1, y1 in trails:
        steps = 11
        for i in range(1, steps):
            k = i / float(steps)
            px = int(lerp(x0, x1, k)) + ox
            py = int(lerp(y0, y1, k)) + oy
            rect(px - 4, py - 3, 8, 6, 0x6c8e42)
            rect(px - 2, py - 1, 4, 3, 0x7d8a48)

    # Pebbles & grass tufts
    for px, py, pw, ph, pc in g.pebbles:
        rect(px + ox + 1, py + oy + 1, pw, ph, 0x325828)
        rect(px + ox, py + oy, pw, ph, pc)
    for tx, ty in g.tufts:
        rect(tx + ox, ty + oy, 1, 3, 0x35742c)
        rect(tx + ox + 2, ty + oy - 1, 1, 4, 0x62b850)
        rect(tx + ox + 4, ty + oy, 1, 3, 0x35742c)


def draw_anthill(team, ox, oy):
    hx, hy = hill_pos(team)
    x = int(hx) + ox
    y = int(hy) + oy
    hp = g.my_hill_hp if team == 0 else g.en_hill_hp
    fl = g.my_hill_flash if team == 0 else g.en_hill_flash
    q = g.my_queue if team == 0 else g.en_queue
    now = t()

    # 2.5D layered giant ant mound (drop shadow + 4 terraced dirt tiers!)
    rect(x - 24, y - 18, 50, 42, 0x2c5624)
    c0 = 0xffffff if fl > 0.0 else (0x7a4e2a if team == 0 else 0x6a3828)
    c1 = 0xffe8c8 if fl > 0.0 else (0x926036 if team == 0 else 0x824632)
    c2 = 0xffffff if fl > 0.0 else (0xaa7444 if team == 0 else 0x98543c)
    c3 = 0x26140a

    rect(x - 23, y - 20, 46, 40, c0)
    rect(x - 19, y - 16, 38, 32, c1)
    rect(x - 14, y - 12, 28, 24, c2)
    # Dark crater entrance
    rect(x - 7, y - 6, 14, 12, c3)
    rect(x - 5, y - 4, 10, 8, 0x120905)

    # Royal Queen Ant visible at the top of the mound!
    qbob = int(round(math.sin(now * 4.0 + team * 2.0)))
    qcol = 0x2898ff if team == 0 else 0xff3c38
    qdark = 0x164a96 if team == 0 else 0x9c1818
    # Queen abdomen + thorax + crown
    rect(x - 4, y - 14 + qbob, 8, 6, qdark)
    rect(x - 3, y - 10 + qbob, 6, 4, qcol)
    rect(x - 3, y - 16 + qbob, 6, 2, 0xffdf48)  # Tiny golden Queen crown!
    rect(x - 3, y - 17 + qbob, 1, 1, 0xffdf48)
    rect(x, y - 17 + qbob, 1, 1, 0xffdf48)
    rect(x + 2, y - 17 + qbob, 1, 1, 0xffdf48)

    # Colony banner pennant on side
    bx = x - 18 if team == 0 else x + 15
    rect(bx, y - 24, 2, 14, 0xd8c8a8)
    rect(bx + 2, y - 24, 7, 5, qcol)

    # Hill HP bar
    bw = 38
    frac = clamp(hp / float(HILL_MAX_HP), 0.0, 1.0)
    rect(x - bw // 2 - 1, y + 22, bw + 2, 5, 0x0a0d12)
    rect(x - bw // 2, y + 23, bw, 3, 0x2a1c1c)
    bar_c = 0x42c8ff if team == 0 else 0xff4c48
    if frac > 0.0:
        rect(x - bw // 2, y + 23, int(bw * frac), 3, bar_c)

    # Training progress bar under player's Queen!
    if team == 0 and len(q) > 0:
        prog = clamp(1.0 - q[0][1] / q[0][2], 0.0, 1.0)
        rect(x - 19, y + 28, 38, 4, 0x0a0d12)
        rect(x - 18, y + 29, int(36 * prog), 2, 0xffdf48)
        lbl = ("W" if q[0][0] == "worker" else "S") + "x" + str(len(q))
        shadow_text(lbl, x - 20, y - 31, 0xffdf48, small=True)


def draw_foods(ox, oy):
    for f in g.foods:
        if f["amt"] <= 0:
            # Tiny depleted crumb mark
            rect(int(f["x"]) + ox - 4, int(f["y"]) + oy - 2, 8, 4, 0x3d7a32)
            continue
        x = int(f["x"]) + ox
        y = int(f["y"]) + oy
        frac = f["amt"] / float(f["max"])
        kind = f["kind"]

        # Ground shadow
        rect(x - 10, y - 5, 22, 14, 0x306828)

        if kind == "melon":
            # Iconic big contested watermelon slice in center!
            rect(x - 13, y + 2, 26, 6, 0x268838)
            rect(x - 11, y + 1, 22, 2, 0xb8f098)
            rect(x - 11, y - 7, 22, 9, 0xff4668)
            rect(x - 8, y - 10, 16, 4, 0xff627e)
            # Black watermelon seeds
            rect(x - 6, y - 4, 2, 2, 0x1a1418)
            rect(x, y - 6, 2, 2, 0x1a1418)
            rect(x + 5, y - 3, 2, 2, 0x1a1418)
        elif kind == "sugar":
            # Sparkling white sugar cubes (fewer as mined!)
            rect(x - 8, y - 6, 8, 8, 0xeef6ff)
            rect(x - 7, y - 5, 6, 3, 0xffffff)
            if frac > 0.35:
                rect(x + 1, y - 4, 8, 8, 0xdce8f8)
                rect(x + 2, y - 3, 6, 3, 0xffffff)
            if frac > 0.65:
                rect(x - 4, y + 1, 7, 7, 0xe8f2ff)
        elif kind == "cookie":
            # Chocolate chip cookie crumb
            rect(x - 9, y - 7, 18, 14, 0xd89c52)
            rect(x - 7, y - 9, 14, 18, 0xe4aa60)
            rect(x - 5, y - 4, 3, 3, 0x422414)
            rect(x + 2, y - 5, 3, 3, 0x422414)
            rect(x - 1, y + 2, 3, 3, 0x422414)
        else:
            # Frosted pink donut crumb
            rect(x - 9, y - 7, 18, 14, 0xdca058)
            rect(x - 8, y - 6, 16, 10, 0xff78b8)
            rect(x - 3, y - 3, 6, 5, 0x4f9b42)
            rect(x - 5, y - 4, 2, 1, 0xffe858)
            rect(x + 3, y - 3, 2, 1, 0x52f2ff)

        # Tiny readable food count
        amt_s = str(f["amt"])
        shadow_text(amt_s, x - len(amt_s) * 2, y + 10, 0xffe888, small=True)

    # First-order onboarding helper arrow on nearest sugar cube!
    if g.mode == "play" and not g.first_order_given and g.foods[0]["amt"] > 0:
        bob = int(math.sin(t() * 7.0) * 2.5)
        fx = int(g.foods[0]["x"]) + ox
        fy = int(g.foods[0]["y"]) + oy - 19 + bob
        rect(fx - 26, fy - 2, 52, 9, 0xcc0a121c)
        shadow_text("R-CLICK FOOD", fx - 24, fy, 0xffdf48, small=True)


def draw_ant(u, ox, oy):
    x = int(u["x"]) + ox
    y = int(u["y"]) + oy
    is_s = (u["kind"] == "soldier")
    ca = math.cos(u["ang"])
    sa = math.sin(u["ang"])
    rx, ry = -sa, ca
    wig = math.sin(u["walk_t"]) * 1.6

    # Green StarCraft selection brackets under selected player ants!
    if u["sel"]:
        r = 7 if is_s else 5
        draw_outline_rect(x - r, y - r, r * 2 + 1, r * 2 + 1, 0x52ff78)

    # 2.5D shadow
    rect(x - 3, y, 7, 4, 0x2c5c26)

    # Colors by team + hit flash
    if u["flash"] > 0.0:
        c_abd, c_tho, c_hd = 0xffffff, 0xffffff, 0xffffff
    elif u["team"] == 0:
        if is_s:
            c_abd, c_tho, c_hd = 0x164c9e, 0x2890ff, 0x62e2ff
        else:
            c_abd, c_tho, c_hd = 0x3b2c20, 0x2674d8, 0x4c9cff
    else:
        if is_s:
            c_abd, c_tho, c_hd = 0x8e1418, 0xe82e28, 0xff8038
        else:
            c_abd, c_tho, c_hd = 0x421c18, 0xc8322c, 0xf05848

    # 6 tiny animated legs
    leg_c = 0x181414
    for sgn in (-1, 1):
        lx1 = int(x + rx * sgn * (4.2 if is_s else 3.2) + ca * wig * sgn)
        ly1 = int(y + ry * sgn * (4.2 if is_s else 3.2) + sa * wig * sgn)
        lx2 = int(x + rx * sgn * (4.0 if is_s else 3.0) - ca * (1.8 + wig * sgn * 0.6))
        ly2 = int(y + ry * sgn * (4.0 if is_s else 3.0) - sa * (1.8 + wig * sgn * 0.6))
        rect(lx1, ly1, 1, 1, leg_c)
        rect(lx2, ly2, 1, 1, leg_c)

    # 3-segment ant body (abdomen behind, thorax center, head forward)
    sp = 3.6 if is_s else 2.8
    ax, ay = int(x - ca * sp), int(y - sa * sp)
    hx, hy = int(x + ca * sp), int(y + sa * sp)

    if is_s:
        rect(ax - 2, ay - 2, 5, 5, c_abd)
        rect(x - 2, y - 2, 5, 5, c_tho)
        rect(hx - 2, hy - 2, 4, 4, c_hd)
        # Soldier pincers (lunge forward on bite!)
        reach = 3.4 if u["bite_t"] > 0.0 else 2.2
        p1x = int(hx + ca * reach + rx * 1.4)
        p1y = int(hy + sa * reach + ry * 1.4)
        p2x = int(hx + ca * reach - rx * 1.4)
        p2y = int(hy + sa * reach - ry * 1.4)
        pcol = 0xfff078 if u["bite_t"] > 0.0 else 0xe8eef8
        rect(p1x, p1y, 2, 2, pcol)
        rect(p2x, p2y, 2, 2, pcol)
    else:
        rect(ax - 2, ay - 1, 4, 3, c_abd)
        rect(x - 1, y - 1, 3, 3, c_tho)
        rect(hx - 1, hy - 1, 3, 3, c_hd)
        # Carried glowing food crumb in mandibles!
        if u["carry"] > 0:
            cx = int(hx + ca * 2.6)
            cy = int(hy + sa * 2.6)
            rect(cx - 1, cy - 1, 3, 3, 0xffdf48)
            rect(cx, cy, 1, 1, 0xffffff)

    # Health bar if damaged or selected
    if u["hp"] < u["max_hp"] or u["sel"]:
        bw = 10 if is_s else 8
        hf = clamp(u["hp"] / float(u["max_hp"]), 0.0, 1.0)
        bx = x - bw // 2
        by = y - (10 if is_s else 8)
        rect(bx, by, bw, 2, 0x0a0d12)
        hcol = 0x52ff78 if hf > 0.5 else (0xffdf48 if hf > 0.25 else 0xff4858)
        if u["team"] == 1:
            hcol = 0xff5848
        rect(bx, by, max(1, int(bw * hf)), 2, hcol)


def draw_effects(ox, oy):
    # Ground command pings (MOVE / GATHER / ATTACK)
    for p in g.pings:
        px, py, col, age, life, lbl = p
        prog = age / life
        r = int(3 + prog * 11)
        draw_outline_rect(int(px) + ox - r, int(py) + oy - r, r * 2, r * 2, col)
        if lbl and prog < 0.7:
            shadow_text(lbl, int(px) + ox - len(lbl) * 2, int(py) + oy - r - 7, col, small=True)

    # Sparks
    for s in g.sparks:
        rect(int(s[0]) + ox, int(s[1]) + oy, 2, 2, s[4])

    # Floating popups
    for p in g.popups:
        msg, px, py, col, age, life = p
        shadow_text(msg, int(px - len(msg) * 2), int(py), col, small=True)

    # Box-select green marquee!
    if g.dragging:
        x0 = min(g.drag_x0, g.drag_x1)
        x1 = max(g.drag_x0, g.drag_x1)
        y0 = min(g.drag_y0, g.drag_y1)
        y1 = max(g.drag_y0, g.drag_y1)
        if (x1 - x0) + (y1 - y0) >= 6:
            rect(x0, y0, x1 - x0, y1 - y0, 0x3340ff78)
            draw_outline_rect(x0, y0, x1 - x0, y1 - y0, 0x62ff90)


def draw_hud():
    now = t()

    if g.mode == "title":
        rect(0, 0, SCREEN_W, SCREEN_H, 0x44081014)
        rect(22, 12, 276, 52, 0xe00c141c)
        rect(22, 12, 276, 3, 0x52ff78)
        rect(22, 62, 276, 2, 0x2e5840)
        center_text("GAMER MODE - PART 3 FINALE", 18, 0x52f2ff, small=True)
        ttl = "ANT HILL RTS"
        tx = center_x(ttl)
        text(ttl, tx + 1, 30, 0x101820)
        text(ttl, tx, 29, 0xffdf48)
        center_text("STARCRAFT-LITE AT THE GIANT ANT HILL!", 48, 0xd8f0d8, small=True)

        rect(14, 162, 292, 68, 0xe80c141c)
        rect(14, 162, 292, 2, 0xffdf48)
        rect(14, 228, 292, 2, 0x365068)
        center_text("L-DRAG: BOX-SELECT   R-CLICK: GATHER / ATTACK", 169, 0xe8f4e8, small=True)
        center_text("KEYS (1) WORKER 50F  (2) SOLDIER 75F  (A) ARMY", 179, 0x80e8ff, small=True)
        center_text("DESTROY THE RIVAL RED ANT COLONY!", 189, 0xff7868, small=True)
        pulse = (int(now * 3.0) % 2) == 0
        center_text("CLICK OR PRESS SPACE TO COMMAND", 203, 0xffdf48 if pulse else 0xc89a24)
        if g.best_score > 0:
            center_text("BEST: " + str(g.best_score), 219, 0x62f29c, small=True)
        return

    # --- TOP RESOURCE & STATUS BAR (y = 0..16) ---
    rect(0, 0, SCREEN_W, TOP_H, 0x101620)
    rect(0, TOP_H - 1, SCREEN_W, 1, 0x2c4054)

    # Food & Population
    rect(5, 4, 6, 6, 0xffdf48)
    shadow_text("FOOD:" + str(g.my_food), 14, 5, 0xffdf48, small=True)
    pop = count_team(0) + len(g.my_queue)
    pcol = 0xff626c if pop >= MAX_POP else 0x80e8ff
    shadow_text("POP:" + str(pop) + "/" + str(MAX_POP), 74, 5, pcol, small=True)

    # Enemy Hill HP Bar
    shadow_text("RED HILL", 136, 5, 0xff6862, small=True)
    rect(172, 4, 68, 7, 0x241418)
    efrac = clamp(g.en_hill_hp / float(HILL_MAX_HP), 0.0, 1.0)
    if efrac > 0.0:
        rect(173, 5, int(66 * efrac), 5, 0xe83838)
    draw_outline_rect(172, 4, 68, 7, 0x583034)

    # Timer
    shadow_text(fmt_time(g.elapsed) + "s", 272, 5, 0xe0ecf8, small=True)

    # --- BOTTOM STARCRAFT COMMAND CONSOLE (y = 202..240) ---
    rect(0, BOT_Y, SCREEN_W, SCREEN_H - BOT_Y, 0x101620)
    rect(0, BOT_Y, SCREEN_W, 2, 0x365068)

    # Left panel: Selection status
    rect(4, 206, 88, 30, 0x182230)
    draw_outline_rect(4, 206, 88, 30, 0x2e465c)
    sel = selected_units()
    sw = 0
    ss = 0
    for u in sel:
        if u["kind"] == "worker":
            sw += 1
        else:
            ss += 1
    if len(sel) == 0:
        shadow_text("BLUE QUEEN", 9, 210, 0x62d8ff, small=True)
        shadow_text("HP:" + str(g.my_hill_hp) + "/" + str(HILL_MAX_HP), 9, 219, 0x80f0a0, small=True)
        shadow_text("DRAG TO SELECT", 9, 228, 0x8ca0b8, small=True)
    else:
        shadow_text("SELECTED: " + str(len(sel)), 9, 210, 0x62ff90, small=True)
        shadow_text("WRK:" + str(sw) + "  SLD:" + str(ss), 9, 219, 0xe0eef8, small=True)
        shadow_text("R-CLICK ORDER", 9, 228, 0xffdf48, small=True)

    # Button 1: WORKER (50F)
    can_w = g.my_food >= WORKER_COST and pop < MAX_POP
    rect(96, 206, 68, 30, 0x1b3044 if can_w else 0x181c24)
    draw_outline_rect(96, 206, 68, 30, 0x4ca8ff if can_w else 0x343c48)
    shadow_text("1: WORKER", 101, 210, 0xffffff if can_w else 0x6a7482, small=True)
    shadow_text("50 FOOD", 101, 219, 0xffdf48 if can_w else 0x7a5050, small=True)
    shadow_text("OWN:" + str(count_team(0, "worker")), 101, 228, 0x80d8ff, small=True)

    # Button 2: SOLDIER (75F)
    can_s = g.my_food >= SOLDIER_COST and pop < MAX_POP
    rect(168, 206, 68, 30, 0x243448 if can_s else 0x181c24)
    draw_outline_rect(168, 206, 68, 30, 0x62f29c if can_s else 0x343c48)
    shadow_text("2: SOLDIER", 172, 210, 0xffffff if can_s else 0x6a7482, small=True)
    shadow_text("75 FOOD", 172, 219, 0xffdf48 if can_s else 0x7a5050, small=True)
    shadow_text("OWN:" + str(count_team(0, "soldier")), 172, 228, 0x62ff90, small=True)

    # Button (A) ARMY
    rect(240, 206, 37, 30, 0x262438)
    draw_outline_rect(240, 206, 37, 30, 0xff8048)
    shadow_text("(A)", 252, 211, 0xffdf48, small=True)
    shadow_text("ARMY", 250, 221, 0xffffff, small=True)

    # Button (Q) WORK
    rect(280, 206, 36, 30, 0x202c38)
    draw_outline_rect(280, 206, 36, 30, 0x52c8ff)
    shadow_text("(Q)", 292, 211, 0x52f2ff, small=True)
    shadow_text("WORK", 290, 221, 0xffffff, small=True)

    # Center event banner
    if g.banner_t > 0.0 and g.mode == "play":
        bw = min(286, len(g.banner_msg) * 4 + 18)
        bx = int(160 - bw * 0.5)
        rect(bx, 20, bw, 12, 0xd00c121c)
        rect(bx, 20, bw, 2, g.banner_col)
        center_text(g.banner_msg, 24, g.banner_col, small=True)

    # End screen
    if g.mode == "over":
        rect(0, 0, SCREEN_W, SCREEN_H, 0x99060a10)
        rect(22, 42, 276, 148, 0xec0c1420)
        bcol = 0x62f29c if g.won else 0xff4858
        rect(22, 42, 276, 3, bcol)
        rect(22, 188, 276, 2, bcol)
        center_text("COLONY VICTORIOUS!" if g.won else "COLONY FALLEN!", 52, bcol)
        center_text("SCORE: " + str(g.score), 76, 0xffdf48)
        center_text("TIME: " + fmt_time(g.elapsed) + "s   QUEEN HP: " + str(g.my_hill_hp), 97, 0xffffff, small=True)
        center_text("KILLS: " + str(g.enemies_killed) + "   LOST: " + str(g.units_lost) + "   FOOD: " + str(g.food_gathered), 110, 0x52f2ff, small=True)
        if g.won:
            center_text("THE GIANT ANT HILL IS YOURS!", 128, 0x62f29c, small=True)
        if not challenge_mode():
            pulse = (int(now * 3.0) % 2) == 0
            center_text("CLICK OR SPACE TO PLAY AGAIN", 156, 0x62f29c if pulse else 0x38a864)


def draw_game():
    cls(0x101620)
    ox = int((rnd(2.0) - 1.0) * g.shake * 5.0) if g.shake > 0.01 else 0
    oy = int((rnd(2.0) - 1.0) * g.shake * 4.0) if g.shake > 0.01 else 0

    draw_battlefield(ox, oy)
    draw_foods(ox, oy)
    draw_anthill(0, ox, oy)
    draw_anthill(1, ox, oy)

    # Draw ants sorted by Y for crisp 2.5D depth
    for u in sorted(g.units, key=lambda a: a["y"]):
        if u["alive"]:
            draw_ant(u, ox, oy)

    draw_effects(ox, oy)
    draw_hud()


# ============================================================================
# PYX ENTRY POINTS
# ============================================================================

def _init():
    init_game()


def _update():
    update_game(min(dt(), 0.05))


def _draw():
    draw_game()
