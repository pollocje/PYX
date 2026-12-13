# SHADOW.SH
# PSX Stealth-Hacking Roguelike by venty
# Arrows/WASD: Move | Hold X/K: Crouch | Z/Space: Jack In / CQC / Knock / Extract
# Tab: Cardboard Box | E/C/RMB: Chaff EMP | In Terminal: Real Linux commands in real time!
import math
from pyx_ui import ui_verb_flash
from pyx_score import endurance_score, fmt_detail

TILE = 2.0
GRID_W = 15
GRID_H = 11
WALL_H = 2.4
COVER_H = 1.05
PLAYER_R = 0.36
MOVE_SPEED = 5.4
CROUCH_MUL = 0.52
BOX_MUL = 0.42
REACH_TERM = 2.25
REACH_CQC = 1.65
REACH_WALL = 1.25
TRACE_LIMIT = 36.0
ALERT_DURATION = 13.0
EVASION_DURATION = 8.0
CAUTION_DURATION = 11.0
MAX_HP = 3
TOTAL_FLOORS = 4

FLOOR_NAMES = [
    "F1: DOCKS INTAKE",
    "F2: SERVER WING",
    "F3: REACTOR LAB",
    "F4: WARHEAD VAULT",
]

FLOOR_THEMES = [
    (0x0e1820, 0x5c7484, 0x768c9c),  # cold docks steel
    (0x0c1424, 0x4c6684, 0x627c98),  # deep server blue
    (0x121a16, 0x587062, 0x708878),  # reactor olive
    (0x1c1218, 0x6a5860, 0x846c74),  # warhead vault slate
]

B64_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"

CODE_WORDS = [
    "FOX", "REX", "RAY", "SHW", "HEX", "SYS", "KRN", "BIN",
    "NET", "SSH", "GPG", "MGS", "COD", "OPS", "SEC", "VLT",
]

DECOY_LOGS = [
    "sshd[412]: Failed password for root from 10.0.4.19",
    "cron[108]: backup job /opt/sync.sh completed ok",
    "kernel: eth0 link up 100Mbps full-duplex",
    "systemd[1]: Started Genome Patrol Beacon.",
    "auditd[219]: badge swipe denied at east bulkhead",
    "sshd[429]: Accepted key for ops from 10.0.1.7",
    "sudo: johnny : TTY=pts/1 ; PWD=/tmp ; USER=root",
    "kernel: thermal sensor bay-3 nominal (38C)",
    "dhcpd: lease 10.0.2.44 renewed for term-ops",
    "secmon[301]: motion sensor calibration ok",
    "ntp[92]: synchronized clock to shadow-moses-01",
    "auditd[244]: camera sweep routine verified",
    "pam_unix: session opened for user otacon",
    "syslog: reminder - rotate temp keys every shift",
    "netwatch: encrypted packet burst on port 14085",
    "cron[112]: purged /tmp/core.* stale dumps",
]

DECOY_NOTES = [
    "08:00 shift change at south corridor.\nRemember to lock the blast doors.",
    "Cardboard boxes keep piling up in storage.\nDid someone leave one in the hall?",
    "Johnny locked himself out of the server room again.\nCheck /var/log if audit complains.",
    "IT NOTICE: Stop leaving plaintext creds in dotfiles!\nUse 'ls -a' to audit your home dirs.",
    "Camera firmware v2.4 runs as a background process.\nInspect running daemons with 'ps'.",
    "Codec freq 140.85 encrypted.\nWatch the radar sweep near bulkhead B.",
]

try:
    mouse_btnp(0)
    HAS_MOUSE = True
except NameError:
    HAS_MOUSE = False


class Obj:
    pass


g = Obj()
g.best_floor = 0
g.best_score = 0


# ------------------------------------------------------------------ math / rng

def clamp_dt():
    return min(dt(), 0.05)


def clamp(v, lo, hi):
    if v < lo:
        return lo
    if v > hi:
        return hi
    return v


def yaw_to(dx, dz):
    return math.degrees(math.atan2(dx, -dz))


def ang_diff(a, b):
    return (a - b + 540.0) % 360.0 - 180.0


def dist2(x1, z1, x2, z2):
    dx = x2 - x1
    dz = z2 - z1
    return dx * dx + dz * dz


def dist(x1, z1, x2, z2):
    return math.sqrt(dist2(x1, z1, x2, z2))


def rint(lo, hi):
    return lo + int(rnd(hi - lo + 1))


def rchoice(seq):
    return seq[int(rnd(len(seq)))]


def rshuffle(seq):
    out = list(seq)
    n = len(out)
    for i in range(n - 1, 0, -1):
        j = int(rnd(i + 1))
        out[i], out[j] = out[j], out[i]
    return out


def grid_to_world(gx, gz):
    wx = (gx - (GRID_W - 1) * 0.5) * TILE
    wz = (gz - (GRID_H - 1) * 0.5) * TILE
    return wx, wz


def world_to_grid(wx, wz):
    gx = int(math.floor(wx / TILE + GRID_W * 0.5))
    gz = int(math.floor(wz / TILE + GRID_H * 0.5))
    return gx, gz


def b64_encode(s):
    bs = [ord(c) for c in s]
    out = []
    i = 0
    while i < len(bs):
        b0 = bs[i]
        b1 = bs[i + 1] if i + 1 < len(bs) else 0
        b2 = bs[i + 2] if i + 2 < len(bs) else 0
        n = (b0 << 16) | (b1 << 8) | b2
        out.append(B64_CHARS[(n >> 18) & 63])
        out.append(B64_CHARS[(n >> 12) & 63])
        out.append(B64_CHARS[(n >> 6) & 63] if i + 1 < len(bs) else "=")
        out.append(B64_CHARS[n & 63] if i + 2 < len(bs) else "=")
        i += 3
    return "".join(out)


def b64_decode(s):
    s = s.strip()
    vals = []
    for ch in s:
        if ch == "=":
            break
        idx = B64_CHARS.find(ch)
        if idx < 0:
            return None
        vals.append(idx)
    if len(vals) < 2:
        return None
    out = []
    i = 0
    while i + 1 < len(vals):
        v0 = vals[i]
        v1 = vals[i + 1]
        out.append(chr(((v0 << 2) | (v1 >> 4)) & 255))
        if i + 2 < len(vals):
            v2 = vals[i + 2]
            out.append(chr((((v1 & 15) << 4) | (v2 >> 2)) & 255))
            if i + 3 < len(vals):
                v3 = vals[i + 3]
                out.append(chr((((v2 & 3) << 6) | v3) & 255))
        i += 4
    return "".join(out)


def hex_encode(s):
    h = "0123456789abcdef"
    out = []
    for c in s:
        v = ord(c)
        out.append(h[(v >> 4) & 15] + h[v & 15])
    return "".join(out)


def hex_decode(s):
    s = s.strip().lower()
    if s.startswith("0x"):
        s = s[2:]
    if len(s) < 2 or len(s) % 2 != 0:
        return None
    h = "0123456789abcdef"
    out = []
    i = 0
    while i < len(s):
        a = h.find(s[i])
        b = h.find(s[i + 1])
        if a < 0 or b < 0:
            return None
        out.append(chr(a * 16 + b))
        i += 2
    return "".join(out)


def glob_match(name, pat):
    # Simple '*' and '?' matcher (case-insensitive)
    s = name.lower()
    p = pat.lower()
    si, pi = 0, 0
    star, mpos = -1, 0
    while si < len(s):
        if pi < len(p) and (p[pi] == "?" or p[pi] == s[si]):
            si += 1
            pi += 1
        elif pi < len(p) and p[pi] == "*":
            star = pi
            mpos = si
            pi += 1
        elif star != -1:
            pi = star + 1
            mpos += 1
            si = mpos
        else:
            return False
    while pi < len(p) and p[pi] == "*":
        pi += 1
    return pi == len(p)


def gen_code():
    w = rchoice(CODE_WORDS)
    d1 = str(rint(1, 9))
    d2 = str(rint(0, 9))
    return w + "-" + d1 + d2


def rpad(s, n):
    s = str(s)
    if len(s) >= n:
        return s
    return s + " " * (n - len(s))


def lpad(s, n):
    s = str(s)
    if len(s) >= n:
        return s
    return " " * (n - len(s)) + s


def last_idx(s, ch, limit=-1):
    end = len(s) if limit < 0 or limit > len(s) else limit
    for i in range(end - 1, -1, -1):
        if s[i] == ch:
            return i
    return -1


# ------------------------------------------------------------------ sound helpers

def play_sfx(name, vol=0.9):
    try:
        sfx(name, vol)
    except Exception:
        pass


def set_bgm(mode):
    if g.bgm_mode == mode:
        return
    g.bgm_mode = mode
    try:
        if mode is None:
            music(None)
        elif mode == "stealth":
            music("stealth_bgm", 0.36)
        elif mode == "alert":
            music("alert_bgm", 0.44)
    except Exception:
        pass


def codec_msg(who, msg, col=0x68f0a4, dur=3.4):
    g.codec_who = who
    g.codec_msg = msg
    g.codec_col = col
    g.codec_t = t()
    g.codec_dur = dur


# ------------------------------------------------------------------ procedural floor generator

def make_empty_grid():
    # 0 = floor, 1 = wall, 2 = low cover crate, 3 = door slot
    grid = []
    for z in range(GRID_H):
        row = []
        for x in range(GRID_W):
            if x == 0 or x == GRID_W - 1 or z == 0 or z == GRID_H - 1:
                row.append(1)
            else:
                row.append(0)
        grid.append(row)
    return grid


def bfs_path(grid, doors_locked, start_cell, goal_cell):
    if start_cell == goal_cell:
        return [start_cell]
    q = [start_cell]
    prev = {start_cell: None}
    qi = 0
    while qi < len(q):
        cx, cz = q[qi]
        qi += 1
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = cx + dx, cz + dz
            if nx < 1 or nx >= GRID_W - 1 or nz < 1 or nz >= GRID_H - 1:
                continue
            if (nx, nz) in prev:
                continue
            cell = grid[nz][nx]
            if cell == 1 or cell == 2:
                continue
            if (nx, nz) in doors_locked:
                continue
            prev[(nx, nz)] = (cx, cz)
            if (nx, nz) == goal_cell:
                path = []
                cur = goal_cell
                while cur is not None:
                    path.append(cur)
                    cur = prev[cur]
                path.reverse()
                return path
            q.append((nx, nz))
    return None


def wing_connected(grid, x0, x1):
    # Check all floor cells in x0..x1 are mutually reachable
    floors = []
    for z in range(1, GRID_H - 1):
        for x in range(x0, x1 + 1):
            if grid[z][x] == 0:
                floors.append((x, z))
    if not floors:
        return False
    seen = {floors[0]}
    q = [floors[0]]
    qi = 0
    while qi < len(q):
        cx, cz = q[qi]
        qi += 1
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = cx + dx, cz + dz
            if x0 <= nx <= x1 and 1 <= nz <= GRID_H - 2:
                if grid[nz][nx] == 0 and (nx, nz) not in seen:
                    seen.add((nx, nz))
                    q.append((nx, nz))
    return len(seen) == len(floors)


def make_terminal_fs(term_id, floor_num, secrets, cam_list, all_doors):
    # secrets: list of dicts {"door": name, "code": code, "method": "grep"|"hidden"|"strings"|"decode"|"split_a"|"split_b"}
    # Build realistic Unix tree
    auth_lines = []
    n_noise = 7 + floor_num * 2
    for i in range(n_noise):
        ts = "Dec 04 0" + str(rint(1, 9)) + ":" + str(rint(10, 59))
        auth_lines.append(ts + " " + rchoice(DECOY_LOGS))

    sys_lines = []
    for i in range(5):
        ts = "Dec 04 0" + str(rint(1, 9)) + ":" + str(rint(10, 59))
        sys_lines.append(ts + " " + rchoice(DECOY_LOGS))

    notes_txt = rchoice(DECOY_NOTES)
    readme_txt = (
        "HOST: " + term_id + " (SHADOW-MOSES-NET)\n" +
        "Security audit active. All commands logged.\n" +
        "Tools: ls cd cat grep find ps kill unlock scan\n" +
        "Tip: Use 'ps' to see active camera daemons."
    )
    bash_hist = "ls -la\ncd /var/log\ncat syslog | grep eth0\nps\n"
    cam_cfg = "# Surveillance Daemon Config\n"
    if cam_list:
        for cm in cam_list:
            cam_cfg += cm["id"] + " pid=" + str(cm["pid"]) + " wing=" + str(cm["wing"] + 1) + "\n"
    else:
        cam_cfg += "# No cameras assigned to this subnet\n"

    env_file = "HOST=" + term_id + "\nSECTOR=F" + str(floor_num) + "\nMODE=ENCRYPTED\n"
    mem_bin = None
    hint_lines = []

    for sec in secrets:
        dname = sec["door"]
        code = sec["code"]
        method = sec["method"]

        if method == "grep":
            pos = rint(2, len(auth_lines) - 1)
            auth_lines.insert(pos, "Dec 04 04:12 auth: " + dname + " override_key=" + code + " [TEMP]")
            hint_lines.append("Audit: " + dname + " temp key leaked in /var/log/auth.log (try grep)")

        elif method == "hidden":
            env_file += dname.upper() + "_PASS=" + code + "\n"
            bash_hist += "cat /home/ops/.env\n"
            hint_lines.append("Ops hid " + dname + " creds in a dotfile in /home/ops (try ls -a)")

        elif method == "strings":
            # Simulated binary memory dump with readable token inside junk
            junk1 = "@#%x9F!00..aZ^7$*!_mem_hdr_0x4F2A"
            junk2 = "~~!@#990xFF..::/dev/null;$$"
            mem_bin = junk1 + "\nBIN_SEG:" + dname + "_KEY=" + code + "\n" + junk2 + "\n\x01\x02dump_end"
            hint_lines.append("Core dump /opt/sec/mem.bin holds " + dname + " key (use 'strings')")

        elif method == "decode":
            use_b64 = (rint(0, 1) == 0)
            enc = b64_encode(code) if use_b64 else hex_encode(code)
            tag = "B64" if use_b64 else "HEX"
            sys_lines.insert(rint(1, len(sys_lines) - 1),
                             "sec-key[" + tag + "] " + dname + "=" + enc)
            hint_lines.append(dname + " token in /var/log/syslog is " + tag + " encoded (use 'decode')")

        elif method == "split_a":
            half = code[:len(code) // 2]
            auth_lines.insert(rint(1, len(auth_lines) - 1),
                              "vaultd: " + dname + " PART1=" + half + " (combine with PART2)")
            hint_lines.append(dname + " key is split! PART1 is in /var/log/auth.log")

        elif method == "split_b":
            half = code[len(code) // 2:]
            env_file += dname.upper() + "_PART2=" + half + "\n"
            hint_lines.append(dname + " PART2 is hidden in /home/ops/.env (use ls -a)")

    if hint_lines:
        notes_txt = notes_txt + "\n---\n" + "\n".join(hint_lines)

    opt_sec = {
        "cams.cfg": cam_cfg,
        "doors.lst": "\n".join([d["id"] + " : " + ("LOCKED" if d["locked"] else "OPEN") for d in all_doors]),
    }
    if mem_bin is not None:
        opt_sec["mem.bin"] = mem_bin

    fs = {
        "home": {
            "ops": {
                "notes.txt": notes_txt,
                "readme.txt": readme_txt,
                ".env": env_file,
                ".bash_history": bash_hist,
            }
        },
        "var": {
            "log": {
                "auth.log": "\n".join(auth_lines),
                "syslog": "\n".join(sys_lines),
            }
        },
        "etc": {
            "motd": "SHADOW MOSES INTRANET // " + term_id.upper() + "\nUnauthorized access triggers trace.",
            "hosts": "10.0.1.1 gateway\n10.0.1.5 " + term_id + "\n10.0.1.99 alarm_relay",
        },
        "opt": {
            "sec": opt_sec,
        },
    }
    return fs


def gen_place_cover(grid, wings, reserved, start_cell, goal_cell):
    for wi, wr in enumerate(wings):
        x0, x1 = wr
        w_span = x1 - x0 + 1
        cands = []
        for z in range(2, GRID_H - 2):
            for x in range(x0, x1 + 1):
                if (x, z) in reserved:
                    continue
                if x == x0 and wi == 0 and z == start_cell[1]:
                    continue
                if x == x1 and wi == len(wings) - 1 and z == goal_cell[1]:
                    continue
                cands.append((x, z))
        cands = rshuffle(cands)
        n_walls = 2 if w_span <= 4 else 4
        n_crates = 3 if w_span <= 4 else 5
        pw, pc = 0, 0
        for cx, cz in cands:
            if pw >= n_walls and pc >= n_crates:
                break
            adj = 0
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if grid[cz + dz][cx + dx] in (1, 2):
                    adj += 1
            if adj >= 2:
                continue
            kind = 1 if pw < n_walls else 2
            grid[cz][cx] = kind
            if wing_connected(grid, x0, x1):
                if kind == 1:
                    pw += 1
                else:
                    pc += 1
            else:
                grid[cz][cx] = 0


def pick_term_spot(grid, reserved, term_cells, x0, x1):
    cands = []
    for z in range(1, GRID_H - 1):
        for x in range(x0, x1 + 1):
            if grid[z][x] != 0 or (x, z) in reserved or (x, z) in term_cells:
                continue
            open_n = 0
            wdir = None
            for dx, dz, fyaw in ((0, -1, 180.0), (0, 1, 0.0), (-1, 0, 90.0), (1, 0, -90.0)):
                c = grid[z + dz][x + dx]
                if c == 0:
                    open_n += 1
                elif c == 1 and wdir is None:
                    wdir = fyaw
            if open_n >= 2:
                sc = (2 if wdir is not None else 0) + int(rnd(3))
                cands.append((sc, x, z, wdir if wdir is not None else 180.0))
    cands.sort(key=lambda it: -it[0])
    if cands:
        _, tx, tz, tyaw = cands[0]
        return tx, tz, tyaw
    for z in range(1, GRID_H - 1):
        for x in range(x0, x1 + 1):
            if grid[z][x] == 0 and (x, z) not in reserved and (x, z) not in term_cells:
                return x, z, 180.0
    return x0, 1, 180.0


def gen_place_terminals(grid, wings, doors, reserved, floor_num):
    terminals = []
    term_cells = set()
    names = ["ops-01", "srv-02", "sec-03", "main-04"]
    for wi in range(len(wings)):
        if wi < len(doors) or (floor_num >= 2 and wi == len(wings) - 1) or (floor_num == 1 and wi == 1):
            x0, x1 = wings[wi]
            tx, tz, tyaw = pick_term_spot(grid, reserved, term_cells, x0, x1)
            wx, wz = grid_to_world(tx, tz)
            tid = names[len(terminals) % len(names)]
            terminals.append({
                "id": tid, "gx": tx, "gz": tz, "x": wx, "z": wz, "yaw": tyaw,
                "wing": wi, "hacked": False, "fs": None, "scanned": (wi == 0),
            })
            term_cells.add((tx, tz))
            reserved.add((tx, tz))
    if floor_num == 4:
        x0, x1 = wings[1]
        tx, tz, tyaw = pick_term_spot(grid, reserved, term_cells, x0, x1)
        wx, wz = grid_to_world(tx, tz)
        terminals.append({
            "id": "aux-02", "gx": tx, "gz": tz, "x": wx, "z": wz, "yaw": tyaw,
            "wing": 1, "hacked": False, "fs": None, "scanned": False,
        })
        term_cells.add((tx, tz))
        reserved.add((tx, tz))
    return terminals, term_cells


def gen_place_cameras(grid, wings, reserved, start_cell, floor_num):
    cameras = []
    cam_count = min(4, floor_num + 1)
    cands = []
    for wi, wr in enumerate(wings):
        x0, x1 = wr
        for z in range(1, GRID_H - 1):
            for x in range(x0, x1 + 1):
                if grid[z][x] != 0 or (x, z) in reserved:
                    continue
                if dist(x, z, start_cell[0], start_cell[1]) < 3.2:
                    continue
                for dx, dz, fyaw in ((0, -1, 180.0), (0, 1, 0.0), (-1, 0, 90.0), (1, 0, -90.0)):
                    if grid[z + dz][x + dx] == 1 and grid[z - dz][x - dx] == 0:
                        cands.append((wi, x, z, dx, dz, fyaw))
                        break
    cands = rshuffle(cands)
    used_w = {}
    for wi, cx, cz, wdx, wdz, fyaw in cands:
        if len(cameras) >= cam_count:
            break
        if used_w.get(wi, 0) >= 2:
            continue
        too_close = False
        for cm in cameras:
            if dist(cx, cz, cm["gx"], cm["gz"]) < 4.0:
                too_close = True
                break
        if too_close:
            continue
        wx, wz = grid_to_world(cx, cz)
        cameras.append({
            "id": "cam_0" + str(len(cameras) + 1),
            "pid": 410 + len(cameras) * 23 + rint(1, 18),
            "gx": cx, "gz": cz,
            "x": wx + wdx * 0.72, "z": wz + wdz * 0.72,
            "base_yaw": fyaw, "yaw": fyaw,
            "sweep": 44.0, "speed": 0.75 + floor_num * 0.12 + rnd(0.2),
            "phase": rnd(6.28), "wing": wi,
            "active": True, "jammed_until": 0.0, "alert_lvl": 0.0,
        })
        used_w[wi] = used_w.get(wi, 0) + 1
    return cameras


def gen_assign_secrets(terminals, doors, cameras, floor_num):
    tsec = {}
    for tm in terminals:
        tsec[tm["id"]] = []
    for d in doors:
        elig = [tm for tm in terminals if tm["wing"] == d["wing"]]
        if not elig:
            elig = [tm for tm in terminals if tm["wing"] <= d["wing"]]
        if not elig:
            elig = [terminals[0]]
        if floor_num == 1:
            tsec[elig[0]["id"]].append({"door": d["id"], "code": d["code"], "method": "grep"})
        elif floor_num == 2:
            m = "grep" if d["wing"] == 0 else "hidden"
            tsec[elig[0]["id"]].append({"door": d["id"], "code": d["code"], "method": m})
        elif floor_num == 3:
            m = "hidden" if d["wing"] == 0 else rchoice(["strings", "decode"])
            tsec[elig[0]["id"]].append({"door": d["id"], "code": d["code"], "method": m})
        else:
            if d["id"] == "vault" and len(elig) >= 2:
                tsec[elig[0]["id"]].append({"door": d["id"], "code": d["code"], "method": "split_a"})
                tsec[elig[1]["id"]].append({"door": d["id"], "code": d["code"], "method": "split_b"})
            else:
                m = "strings" if d["wing"] == 0 else "decode"
                tsec[elig[0]["id"]].append({"door": d["id"], "code": d["code"], "method": m})
    for tm in terminals:
        tm["fs"] = make_terminal_fs(tm["id"], floor_num, tsec[tm["id"]], cameras, doors)


def gen_spawn_guards(grid, wings, doors, term_cells, start_cell, floor_num):
    guards = []
    if floor_num == 1:
        gpw = [1, 1]
    elif floor_num == 2:
        gpw = [1, 1, 1]
    elif floor_num == 3:
        gpw = [1, 2, 1]
    else:
        gpw = [1, 2, 2]
    for wi, wr in enumerate(wings):
        x0, x1 = wr
        want = gpw[wi] if wi < len(gpw) else 1
        wfl = []
        for z in range(1, GRID_H - 1):
            for x in range(x0, x1 + 1):
                if grid[z][x] == 0 and (x, z) not in term_cells:
                    if wi == 0 and dist(x, z, start_cell[0], start_cell[1]) < 3.4:
                        continue
                    wfl.append((x, z))
        wfl = rshuffle(wfl)
        for k in range(want):
            if not wfl:
                break
            wp = [wfl[0]]
            for cand in wfl[1:]:
                if len(wp) >= 3:
                    break
                ok = True
                for p in wp:
                    if dist(cand[0], cand[1], p[0], p[1]) < 2.8:
                        ok = False
                        break
                if ok:
                    wp.append(cand)
            if len(wfl) > 3:
                wfl = wfl[3:] + wfl[:3]
            wx, wz = grid_to_world(wp[0][0], wp[0][1])
            guards.append({
                "id": "g" + str(len(guards) + 1),
                "x": wx, "z": wz, "yaw": 180.0, "wing": wi,
                "waypoints": wp, "wp_idx": 1 % len(wp),
                "state": "patrol", "wait": 0.4 + rnd(1.0), "look_base": 180.0,
                "investigate": None, "path": [], "path_t": 0.0,
                "suspicion": 0.0, "stun_t": 0.0, "shoot_cd": 0.8,
                "anim_t": rnd(2.0), "moving": False,
                "has_intel": (k == 0 and wi < len(doors)),
                "intel_door": doors[wi]["id"] if wi < len(doors) else None,
            })
    return guards


def gen_spawn_pickups(grid, reserved, start_cell, floor_num):
    pickups = []
    cands = []
    for z in range(1, GRID_H - 1):
        for x in range(1, GRID_W - 1):
            if grid[z][x] == 0 and (x, z) not in reserved and dist(x, z, start_cell[0], start_cell[1]) > 3.5:
                cands.append((x, z))
    cands = rshuffle(cands)
    if len(cands) >= 1:
        wx, wz = grid_to_world(cands[0][0], cands[0][1])
        pickups.append({"kind": "emp", "x": wx, "z": wz, "taken": False})
    if len(cands) >= 2 and (floor_num >= 2 or g.hp < MAX_HP):
        wx, wz = grid_to_world(cands[1][0], cands[1][1])
        pickups.append({"kind": "ration", "x": wx, "z": wz, "taken": False})
    return pickups


def generate_floor(floor_num):
    grid = make_empty_grid()
    if floor_num == 1:
        bulkheads = [7]
        wings = [(1, 6), (8, 13)]
        door_names = ["door_a"]
    elif floor_num == 4:
        bulkheads = [5, 10]
        wings = [(1, 4), (6, 9), (11, 13)]
        door_names = ["door_a", "vault"]
    else:
        bulkheads = [5, 10]
        wings = [(1, 4), (6, 9), (11, 13)]
        door_names = ["door_a", "door_b"]

    doors = []
    for bi, bx in enumerate(bulkheads):
        for z in range(1, GRID_H - 1):
            grid[z][bx] = 1
        dz = rint(2, GRID_H - 3)
        grid[dz][bx] = 3
        wx, wz = grid_to_world(bx, dz)
        doors.append({
            "id": door_names[bi], "gx": bx, "gz": dz, "x": wx, "z": wz,
            "code": gen_code(), "locked": True, "open_amt": 0.0, "wing": bi,
        })

    start_cell = (1, rint(2, GRID_H - 3))
    goal_cell = (wings[-1][1], rint(2, GRID_H - 3))
    reserved = {start_cell, goal_cell}
    for d in doors:
        reserved.add((d["gx"], d["gz"]))
        reserved.add((d["gx"] - 1, d["gz"]))
        reserved.add((d["gx"] + 1, d["gz"]))

    gen_place_cover(grid, wings, reserved, start_cell, goal_cell)
    terminals, term_cells = gen_place_terminals(grid, wings, doors, reserved, floor_num)
    cameras = gen_place_cameras(grid, wings, reserved, start_cell, floor_num)
    gen_assign_secrets(terminals, doors, cameras, floor_num)
    guards = gen_spawn_guards(grid, wings, doors, term_cells, start_cell, floor_num)
    pickups = gen_spawn_pickups(grid, reserved, start_cell, floor_num)

    px, pz = grid_to_world(start_cell[0], start_cell[1])
    ex, ez = grid_to_world(goal_cell[0], goal_cell[1])

    g.grid = grid
    g.doors = doors
    g.terminals = terminals
    g.cameras = cameras
    g.guards = guards
    g.pickups = pickups
    g.goal = (ex, ez, goal_cell[0], goal_cell[1])
    g.px = px
    g.pz = pz
    g.face = 90.0
    g.moving = False
    g.in_box = False
    g.crouching = False
    g.cqc_t = -10.0
    g.knock_t = -10.0
    g.step_t = 0.0
    g.hit_flash = 0.0
    g.emp_flash = 0.0
    g.phase = "normal"
    g.phase_t = 0.0
    g.last_seen = None
    g.alarm_pid = 500 + rint(10, 89)
    g.alarm_active = True
    g.near_term = None
    g.near_guard = None
    g.near_wall = False
    g.near_goal = False
    g.cur_term = None
    g.decoy_cd = 0.0
    g.muzzle_fx = []
    g.cam_x = px
    g.cam_z = pz + 6.5

    set_bgm("stealth")
    fname = FLOOR_NAMES[min(floor_num - 1, len(FLOOR_NAMES) - 1)]
    codec_msg("COL", fname + " - Hack terminals!", 0x68f0a4, 4.2)


# ------------------------------------------------------------------ collision & LOS

def is_door_blocking(gx, gz):
    for d in g.doors:
        if d["gx"] == gx and d["gz"] == gz and d["locked"]:
            return True
    return False


def cell_solid(gx, gz, include_cover=True):
    if gx < 0 or gx >= GRID_W or gz < 0 or gz >= GRID_H:
        return True
    c = g.grid[gz][gx]
    if c == 1:
        return True
    if include_cover and c == 2:
        return True
    if c == 3 and is_door_blocking(gx, gz):
        return True
    return False


def point_blocked(wx, wz, r=0.36):
    # Check 4 corners of bounding square against solid cells
    for ox, oz in ((-r, -r), (r, -r), (-r, r), (r, r)):
        gx, gz = world_to_grid(wx + ox, wz + oz)
        if cell_solid(gx, gz, True):
            return True
    return False


def has_los(x1, z1, x2, z2, target_low=False):
    # Ray-march in small increments; low cover blocks sight ONLY if target_low (crouched/boxed)
    d = dist(x1, z1, x2, z2)
    steps = max(4, int(d / 0.35))
    for i in range(1, steps):
        f = i / steps
        rx = x1 + (x2 - x1) * f
        rz = z1 + (z2 - z1) * f
        gx, gz = world_to_grid(rx, rz)
        if cell_solid(gx, gz, target_low):
            return False
    return True


def can_spot_player(sx, sz, syaw, rng, fov, ignore_box=False):
    if g.in_box and not g.moving and not ignore_box:
        # Stationary cardboard box hides you unless guard is right on top of you (<1.35)
        if dist(sx, sz, g.px, g.pz) > 1.35:
            return False
    d = dist(sx, sz, g.px, g.pz)
    eff_rng = rng * (0.58 if g.crouching else 1.0)
    if d > eff_rng:
        return False
    if d > 0.2:
        diff = abs(ang_diff(yaw_to(g.px - sx, g.pz - sz), syaw))
        if diff > fov * 0.5:
            return False
    return has_los(sx, sz, g.px, g.pz, g.crouching or g.in_box)


# ------------------------------------------------------------------ Linux Terminal Shell

def term_add(text_line, col=0xc0d8cc):
    # Wrap cleanly to 32 chars for 320px split-view CRT
    max_w = 32
    s = str(text_line)
    if not s:
        g.term_lines.append(("", col))
        return
    while len(s) > max_w:
        cut = last_idx(s, " ", max_w)
        if cut < 10:
            cut = max_w
        g.term_lines.append((s[:cut], col))
        s = s[cut:].lstrip() if cut < max_w else s[cut:]
    g.term_lines.append((s, col))
    if len(g.term_lines) > 140:
        g.term_lines = g.term_lines[-140:]


def fs_resolve(root, cwd_parts, path_str):
    if not path_str or path_str == ".":
        parts = list(cwd_parts)
    elif path_str == "~":
        parts = ["home", "ops"]
    elif path_str.startswith("~/"):
        parts = ["home", "ops"] + [p for p in path_str[2:].split("/") if p]
    elif path_str.startswith("/"):
        parts = [p for p in path_str.split("/") if p]
    else:
        parts = list(cwd_parts) + [p for p in path_str.split("/") if p]

    clean = []
    for p in parts:
        if p == "." or p == "":
            continue
        elif p == "..":
            if clean:
                clean.pop()
        else:
            clean.append(p)

    node = root
    for p in clean:
        if isinstance(node, dict) and p in node:
            node = node[p]
        else:
            return None, clean
    return node, clean


def fs_walk(node, prefix):
    # Returns list of (path_str, content_str) for all files under node
    out = []
    if isinstance(node, dict):
        for k in sorted(node.keys()):
            sub = prefix + ("/" if prefix != "/" else "") + k
            out.extend(fs_walk(node[k], sub))
    else:
        out.append((prefix, node))
    return out


def fs_expand_args(root, cwd_parts, arg_list):
    # Expands wildcards in current directory or path
    out = []
    for a in arg_list:
        if "*" in a or "?" in a:
            slash = last_idx(a, "/")
            if slash >= 0:
                dir_p = a[:slash] if slash > 0 else "/"
                pat = a[slash + 1:]
            else:
                dir_p = "."
                pat = a
            dnode, dparts = fs_resolve(root, cwd_parts, dir_p)
            if isinstance(dnode, dict):
                matched = False
                for k in sorted(dnode.keys()):
                    if k.startswith(".") and not pat.startswith("."):
                        continue
                    if glob_match(k, pat):
                        full = "/" + "/".join(dparts + [k]) if dparts else "/" + k
                        out.append((full, dnode[k]))
                        matched = True
                if not matched:
                    out.append((a, None))
            else:
                out.append((a, None))
        else:
            node, parts = fs_resolve(root, cwd_parts, a)
            full = "/" + "/".join(parts) if parts else "/"
            out.append((full, node))
    return out


def open_terminal(term):
    g.state = "terminal"
    g.cur_term = term
    g.in_box = False
    g.term_buf = ""
    g.term_cwd = ["home", "ops"]
    g.term_lines = []
    g.term_cmd_hist = []
    g.term_hist_idx = -1
    g.trace = 0.0
    term["scanned"] = True
    play_sfx("access_ok", 0.55)
    term_add("SSH CONNECTED -> " + term["id"].upper(), 0x58d8ff)
    term_add("LIVE FEED ACTIVE. Type 'help'", 0x7a9688)
    term_add("Tip: ls -a, grep, ps, kill, unlock", 0x607c70)


def close_terminal(traced=False, spotted=False):
    g.state = "play"
    g.cur_term = None
    if traced:
        play_sfx("access_err", 0.9)
        trigger_caution(g.px, g.pz)
        codec_msg("OTACON", "Trace maxed out! Guards entering CAUTION!", 0xffb840, 3.6)
    elif spotted:
        codec_msg("SNAKE", "Compromised while jacked in!", 0xff4848, 2.8)


def cmd_ls(fs, cmd, args):
    show_all = (cmd == "la")
    long_fmt = (cmd == "ll")
    path_arg = "."
    for a in args:
        if a.startswith("-"):
            if "a" in a:
                show_all = True
            if "l" in a:
                long_fmt = True
        else:
            path_arg = a
    node, _ = fs_resolve(fs, g.term_cwd, path_arg)
    if node is None:
        return [("ls: not found: " + path_arg, 0xff6858)]
    if not isinstance(node, dict):
        return [(path_arg, 0xc8e4d4)]
    out = []
    for k in sorted(node.keys()):
        if k.startswith(".") and not show_all:
            continue
        is_dir = isinstance(node[k], dict)
        col = 0x58d8ff if is_dir else (0xffe060 if k.startswith(".") else 0xc8e4d4)
        if long_fmt:
            tag = "drwx " if is_dir else "-rw- "
            sz = str(len(node[k])) + ("i" if is_dir else "B")
            out.append((tag + lpad(sz, 5) + " " + k + ("/" if is_dir else ""), col))
        else:
            out.append((k + ("/" if is_dir else ""), col))
    return out if out else [("(empty)", 0x607c70)]


def cmd_cat(fs, cmd, args, stdin_lines):
    if not args and stdin_lines is not None:
        lines = [ln for ln, _ in stdin_lines]
        if cmd == "head":
            lines = lines[:6]
        elif cmd == "tail":
            lines = lines[-6:]
        return [(ln, 0xc8e4d4) for ln in lines]
    if not args:
        return [("usage: " + cmd + " <file>", 0xffb840)]
    out = []
    for name, node in fs_expand_args(fs, g.term_cwd, args):
        if node is None:
            out.append((cmd + ": no such file: " + name, 0xff6858))
        elif isinstance(node, dict):
            out.append((cmd + ": is a directory: " + name, 0xff6858))
        else:
            if name.endswith(".bin"):
                out.append(("[BINARY FILE - try 'strings']", 0xffb840))
            lns = node.split("\n")
            if cmd == "head":
                lns = lns[:6]
            elif cmd == "tail":
                lns = lns[-6:]
            for ln in lns:
                out.append((ln, 0xc8e4d4))
    return out


def cmd_strings(fs, args):
    if not args:
        return [("usage: strings <file>", 0xffb840)]
    node, _ = fs_resolve(fs, g.term_cwd, args[0])
    if node is None or isinstance(node, dict):
        return [("strings: cannot read " + args[0], 0xff6858)]
    out = []
    for ln in node.split("\n"):
        cleaned = ""
        for ch in ln:
            o = ord(ch)
            if (48 <= o <= 57) or (65 <= o <= 90) or (97 <= o <= 122) or ch in "_-=:/. ":
                cleaned += ch
        if len(cleaned) >= 4:
            col = 0xffe060 if ("=" in cleaned or "KEY" in cleaned.upper()) else 0x88f0b8
            out.append((cleaned, col))
    return out if out else [("no printable strings", 0x607c70)]


def cmd_decode(args, stdin_lines):
    tok = None
    for a in args:
        if not a.startswith("-"):
            tok = a
            break
    if tok is None and stdin_lines:
        tok = stdin_lines[0][0].strip()
    if not tok:
        return [("usage: decode <b64_or_hex>", 0xffb840)]
    hx = hex_decode(tok)
    b6 = b64_decode(tok)
    out = []
    if hx and all([32 <= ord(c) < 127 for c in hx]):
        out.append(("HEX -> " + hx, 0xffe060))
    if b6 and all([32 <= ord(c) < 127 for c in b6]):
        out.append(("B64 -> " + b6, 0xffe060))
    if not out:
        return [("decode: invalid hex/base64", 0xff6858)]
    play_sfx("access_ok", 0.5)
    return out


def cmd_grep(fs, args, stdin_lines):
    rec = False
    pos_args = []
    for a in args:
        if a.startswith("-"):
            if "r" in a or "R" in a:
                rec = True
        else:
            pos_args.append(a)
    if not pos_args:
        return [("usage: grep [-r] <pat> [file]", 0xffb840)]
    pat = pos_args[0].lower()
    file_args = pos_args[1:]
    if stdin_lines is not None and not file_args:
        out = [(ln, 0xffe060) for ln, _ in stdin_lines if pat in ln.lower()]
        return out if out else [("grep: no matches", 0x607c70)]
    files_to_scan = []
    if rec or (not file_args):
        if rec:
            sn, sp = fs_resolve(fs, g.term_cwd, file_args[0] if file_args else "/")
            if sn is None:
                return [("grep: path not found", 0xff6858)]
            pref = "/" + "/".join(sp) if sp else "/"
            files_to_scan = fs_walk(sn, pref)
        else:
            cn, _ = fs_resolve(fs, g.term_cwd, ".")
            if isinstance(cn, dict):
                for k in sorted(cn.keys()):
                    if not isinstance(cn[k], dict):
                        files_to_scan.append((k, cn[k]))
    else:
        for name, node in fs_expand_args(fs, g.term_cwd, file_args):
            if node is None:
                return [("grep: no such file: " + name, 0xff6858)]
            elif isinstance(node, dict):
                files_to_scan.extend(fs_walk(node, name))
            else:
                files_to_scan.append((name.split("/")[-1], node))
    out = []
    for fname, content in files_to_scan:
        for ln in content.split("\n"):
            if pat in ln.lower():
                out.append((fname + ": " + ln, 0xffe060))
    return out if out else [("grep: no matches (try -r)", 0x607c70)]


def cmd_find(fs, args):
    pat = "*"
    root_arg = "/"
    i = 0
    while i < len(args):
        if args[i] == "-name" and i + 1 < len(args):
            pat = args[i + 1]
            i += 2
        elif args[i].startswith("/") or args[i].startswith("."):
            root_arg = args[i]
            i += 1
        else:
            pat = "*" + args[i] + "*"
            i += 1
    node, parts_out = fs_resolve(fs, g.term_cwd, root_arg)
    if node is None:
        return [("find: path not found", 0xff6858)]
    pref = "/" + "/".join(parts_out) if parts_out else "/"
    out = []
    for fpath, _ in fs_walk(node, pref):
        base = fpath.split("/")[-1]
        if glob_match(base, pat):
            out.append((fpath, 0xffe060 if base.startswith(".") else 0x88f0b8))
    return out if out else [("find: no matches", 0x607c70)]


def cmd_kill(args):
    target = None
    for a in args:
        if a.startswith("-") or a.lower() in ("off", "stop"):
            continue
        target = a.lower()
        break
    if not target:
        return [("usage: kill <pid|cam_id>", 0xffb840)]
    if target == str(g.alarm_pid) or target in ("alarm", "alarm_d"):
        if not g.alarm_active:
            return [("alarm_d already terminated", 0x7a9688)]
        g.alarm_active = False
        g.trace = max(0.0, g.trace - 8.0)
        if g.phase in ("caution", "evasion"):
            g.phase = "normal"
            g.phase_t = 0.0
            set_bgm("stealth")
        play_sfx("cam_down", 0.7)
        g.score += 120
        return [("KILLED alarm_d (trace slowed!)", 0x58f898)]
    for cm in g.cameras:
        if target == str(cm["pid"]) or target == cm["id"].lower():
            if not cm["active"]:
                return [(cm["id"] + " already offline", 0x7a9688)]
            cm["active"] = False
            play_sfx("cam_down", 0.85)
            burst("spark", cm["x"], 2.1, cm["z"], 1.0, 0)
            g.cams_disabled += 1
            g.score += 150
            codec_msg("OTACON", cm["id"].upper() + " daemon killed! Camera offline.", 0x58d8ff, 3.0)
            return [("KILLED " + cm["id"] + " [PID " + str(cm["pid"]) + "]", 0x58f898)]
    return [("kill: no process '" + target + "'", 0xff6858)]


def cmd_unlock(term, args):
    if not args:
        return [("usage: unlock [door] <code>", 0xffb840)]
    if len(args) == 1:
        door_arg = None
        code_arg = args[0].upper()
    else:
        door_arg = args[0].lower()
        code_arg = args[1].upper()
    matched = None
    for d in g.doors:
        if door_arg is not None and d["id"].lower() != door_arg:
            continue
        if d["code"].upper() == code_arg:
            matched = d
            break
    if matched is not None:
        if not matched["locked"]:
            return [(matched["id"] + " is already open", 0x7a9688)]
        matched["locked"] = False
        term["hacked"] = True
        g.doors_opened += 1
        g.score += 250
        play_sfx("access_ok", 0.85)
        play_sfx("door_open", 0.8)
        burst("spark", matched["x"], 1.4, matched["z"], 1.2, 0)
        codec_msg("OTACON", matched["id"].upper() + " blast door unlocked!", 0x58f898, 3.2)
        return [
            ("ACCESS GRANTED!", 0x58f898),
            ("Blast door " + matched["id"] + " UNLOCKED", 0xffe060),
        ]
    g.trace += 4.5
    play_sfx("access_err", 0.8)
    return [("ACCESS DENIED! (+trace)", 0xff4848)]


def cmd_decoy():
    if g.decoy_cd > 0:
        return [("decoy recharging (" + str(int(g.decoy_cd) + 1) + "s)", 0xffb840)]
    best = None
    best_d = -1.0
    for tm in g.terminals:
        dv = dist(tm["x"], tm["z"], g.px, g.pz)
        if dv > best_d:
            best_d = dv
            best = (tm["x"], tm["z"], tm["id"])
    if best is None or best_d < 3.0:
        tx, tz, tlabel = g.goal[0], g.goal[1], "east speaker"
    else:
        tx, tz, tlabel = best
    g.decoy_cd = 10.0
    lured = lure_guards(tx, tz, 14.0)
    play_sfx("knock", 0.7)
    burst("knock", tx, 1.0, tz, 1.2, 0)
    return [("PING sent -> " + tlabel + " (" + str(lured) + " lured)", 0x58d8ff)]


def exec_single_cmd(parts, stdin_lines):
    if not parts:
        return []
    cmd = parts[0].lower()
    args = parts[1:]
    term = g.cur_term
    fs = term["fs"]

    if cmd in ("exit", "quit", "q", "logout"):
        g.want_term_exit = True
        return [("Disconnecting...", 0x7a9688)]
    if cmd == "clear":
        g.term_lines = []
        return []
    if cmd in ("help", "man", "?"):
        return [
            ("ls [-a] [dir]  list files", 0x88f0b8),
            ("cd <dir> / pwd change dir", 0x88f0b8),
            ("cat <file>     read file", 0x88f0b8),
            ("grep [-r] <w>  search text", 0x88f0b8),
            ("find [pat]     find files", 0x88f0b8),
            ("strings <bin>  dump text", 0x88f0b8),
            ("decode <tok>   b64/hex dec", 0x88f0b8),
            ("ps / kill <id> stop cams!", 0x58d8ff),
            ("unlock [d] <k> open door!", 0xffe060),
            ("scan / decoy   radar/lure", 0x58d8ff),
            ("Pipes work: cat f | grep k", 0x7a9688),
            ("q or RMB: instant bail", 0xff8060),
        ]
    if cmd == "pwd":
        return [("/" + "/".join(g.term_cwd) if g.term_cwd else "/", 0xc8e4d4)]
    if cmd == "cd":
        target = args[0] if args else "~"
        node, pout = fs_resolve(fs, g.term_cwd, target)
        if node is None:
            return [("cd: no such dir: " + target, 0xff6858)]
        if not isinstance(node, dict):
            return [("cd: not a directory: " + target, 0xff6858)]
        g.term_cwd = pout
        return []
    if cmd in ("ls", "ll", "la", "dir"):
        return cmd_ls(fs, cmd, args)
    if cmd in ("cat", "head", "tail"):
        return cmd_cat(fs, cmd, args, stdin_lines)
    if cmd == "strings":
        return cmd_strings(fs, args)
    if cmd in ("decode", "base64"):
        return cmd_decode(args, stdin_lines)
    if cmd == "grep":
        return cmd_grep(fs, args, stdin_lines)
    if cmd == "find":
        return cmd_find(fs, args)
    if cmd == "ps":
        out = [("PID  SERVICE   STATE", 0x58d8ff)]
        for cm in g.cameras:
            st = "ACTIVE" if cm["active"] else "DEAD"
            out.append((rpad(cm["pid"], 5) + rpad(cm["id"], 10) + st,
                        0xff7060 if cm["active"] else 0x587066))
        ast = "ACTIVE" if g.alarm_active else "DEAD"
        out.append((rpad(g.alarm_pid, 5) + "alarm_d   " + ast,
                    0xffb840 if g.alarm_active else 0x587066))
        return out
    if cmd in ("kill", "disable", "cam"):
        return cmd_kill(args)
    if cmd in ("unlock", "login", "open", "auth"):
        return cmd_unlock(term, args)
    if cmd in ("scan", "nmap"):
        for tm in g.terminals:
            tm["scanned"] = True
        play_sfx("access_ok", 0.5)
        out = [("SUBNET MAP UPDATED ON RADAR:", 0x58d8ff)]
        for d in g.doors:
            st = "LOCKED" if d["locked"] else "OPEN"
            out.append(("  " + rpad(d["id"], 8) + st, 0xff7060 if d["locked"] else 0x58f898))
        for cm in g.cameras:
            st = "PID " + str(cm["pid"]) if cm["active"] else "OFFLINE"
            out.append(("  " + rpad(cm["id"], 8) + st, 0xffb840 if cm["active"] else 0x587066))
        return out
    if cmd in ("decoy", "ping"):
        return cmd_decoy()
    return [("sh: unknown cmd '" + cmd + "'", 0xff6858)]


def run_shell_line(line):
    # Support Unix pipes: cmd1 | cmd2
    segments = [s.strip() for s in line.split("|") if s.strip()]
    if not segments:
        return
    g.want_term_exit = False
    cur_out = None
    for seg in segments:
        parts = seg.split()
        cur_out = exec_single_cmd(parts, cur_out)
        if g.want_term_exit:
            break
    if cur_out:
        for txt, col in cur_out:
            term_add(txt, col)


def autocomplete_term():
    buf = g.term_buf
    parts = buf.split(" ")
    prefix = parts[-1]
    cands = []
    if len(parts) <= 1:
        cmds = ["ls", "cd", "pwd", "cat", "grep", "find", "strings", "decode",
                "ps", "kill", "unlock", "scan", "decoy", "clear", "help", "exit"]
        for c in cmds:
            if c.startswith(prefix.lower()):
                cands.append(c)
    else:
        cmd0 = parts[0].lower()
        if cmd0 == "unlock" and len(parts) == 2:
            for d in g.doors:
                if d["id"].startswith(prefix.lower()):
                    cands.append(d["id"])
        elif cmd0 in ("kill", "cam", "disable"):
            for cm in g.cameras:
                if cm["id"].startswith(prefix.lower()):
                    cands.append(cm["id"])
                elif str(cm["pid"]).startswith(prefix):
                    cands.append(str(cm["pid"]))
        else:
            # Complete filename/dirname in cwd or specified dir
            slash = last_idx(prefix, "/")
            if slash >= 0:
                dir_p = prefix[:slash] if slash > 0 else "/"
                base_p = prefix[slash + 1:]
                head_p = prefix[:slash + 1]
            else:
                dir_p = "."
                base_p = prefix
                head_p = ""
            node, _ = fs_resolve(g.cur_term["fs"], g.term_cwd, dir_p)
            if isinstance(node, dict):
                for k in sorted(node.keys()):
                    if k.startswith(".") and not base_p.startswith("."):
                        continue
                    if k.startswith(base_p):
                        suf = "/" if isinstance(node[k], dict) else ""
                        cands.append(head_p + k + suf)
    if len(cands) == 1:
        parts[-1] = cands[0]
        g.term_buf = " ".join(parts)
        play_sfx("keyclick", 0.5)
    elif len(cands) > 1:
        term_add(" ".join(cands[:6]), 0x58d8ff)


def update_terminal():
    chars = key_chars()
    if chars:
        g.term_buf = (g.term_buf + chars)[:30]
        play_sfx("keyclick", 0.35)
    if keyp("backspace") and g.term_buf:
        g.term_buf = g.term_buf[:-1]
        play_sfx("keyclick", 0.25)
    if keyp("tab"):
        autocomplete_term()
    if keyp("up") and g.term_cmd_hist:
        if g.term_hist_idx < 0:
            g.term_hist_idx = len(g.term_cmd_hist) - 1
        elif g.term_hist_idx > 0:
            g.term_hist_idx -= 1
        g.term_buf = g.term_cmd_hist[g.term_hist_idx]
    if keyp("down") and g.term_cmd_hist:
        if g.term_hist_idx >= 0:
            g.term_hist_idx += 1
            if g.term_hist_idx >= len(g.term_cmd_hist):
                g.term_hist_idx = -1
                g.term_buf = ""
            else:
                g.term_buf = g.term_cmd_hist[g.term_hist_idx]

    if keyp("delete") or keyp("end") or (HAS_MOUSE and mouse_btnp(1)):
        close_terminal(False, False)
        return

    if keyp("enter"):
        line = g.term_buf.strip()
        cwd_s = "/" + "/".join(g.term_cwd) if g.term_cwd else "/"
        short_cwd = cwd_s.split("/")[-1] if cwd_s != "/" else "/"
        term_add(short_cwd + "$ " + line, 0x68ff9c)
        if line:
            g.term_cmd_hist.append(line)
            if len(g.term_cmd_hist) > 25:
                g.term_cmd_hist = g.term_cmd_hist[-25:]
            g.term_hist_idx = -1
            run_shell_line(line)
        g.term_buf = ""
        if g.want_term_exit:
            close_terminal(False, False)
            return

    # Real-time trace progression (slower if alarm_d killed)
    trace_mul = 0.62 if not g.alarm_active else (1.35 if g.phase != "normal" else 1.0)
    g.trace += clamp_dt() * trace_mul
    if g.cur_term:
        emit("hack_bits", g.cur_term["x"], 1.35, g.cur_term["z"], 0.8, 0)
    if g.trace >= TRACE_LIMIT:
        close_terminal(True, False)


# ------------------------------------------------------------------ MGS AI, Alerts & Stealth

def trigger_alert(sx, sz, who="GUARD"):
    was_alert = (g.phase == "alert")
    g.phase = "alert"
    g.phase_t = ALERT_DURATION
    g.last_seen = (g.px, g.pz)
    set_bgm("alert")
    if not was_alert:
        g.alerts_triggered += 1
        play_sfx("alert", 0.95)
        burst("alert_fx", sx, 2.0, sz, 1.1, 0)
        codec_msg(who, "! INTRUDER SPOTTED! BREAK LINE OF SIGHT!", 0xff4040, 3.2)
    if g.state == "terminal":
        close_terminal(False, True)
    # Alert nearby guards in same or adjacent wing
    for gd in g.guards:
        if gd["state"] == "stunned":
            continue
        if dist(gd["x"], gd["z"], sx, sz) < 16.0:
            gd["state"] = "alert"
            gd["investigate"] = (g.px, g.pz)
            gd["path"] = []
            gd["wait"] = 0.0


def trigger_caution(tx, tz):
    if g.phase == "alert":
        return
    g.phase = "caution"
    g.phase_t = CAUTION_DURATION
    for gd in g.guards:
        if gd["state"] == "stunned":
            continue
        if dist(gd["x"], gd["z"], tx, tz) < 14.0:
            gd["state"] = "suspicious"
            gd["investigate"] = (tx, tz)
            gd["path"] = []
            gd["wait"] = 0.2


def lure_guards(tx, tz, radius):
    count = 0
    for gd in g.guards:
        if gd["state"] in ("stunned", "alert"):
            continue
        if dist(gd["x"], gd["z"], tx, tz) <= radius:
            gd["state"] = "suspicious"
            gd["investigate"] = (tx, tz)
            gd["path"] = []
            gd["wait"] = 0.25
            count += 1
    if count > 0:
        play_sfx("suspicious", 0.75)
    return count


def move_guard_toward(gd, tx, tz, spd):
    # Grid BFS pathfinding if far or blocked, direct steering if clear
    d = dist(gd["x"], gd["z"], tx, tz)
    if d < 0.2:
        gd["moving"] = False
        return True

    if has_los(gd["x"], gd["z"], tx, tz, True):
        wx, wz = tx, tz
    else:
        gd["path_t"] -= clamp_dt()
        if not gd["path"] or gd["path_t"] <= 0:
            locked_set = set([(dr["gx"], dr["gz"]) for dr in g.doors if dr["locked"]])
            sc = world_to_grid(gd["x"], gd["z"])
            gc = world_to_grid(tx, tz)
            p = bfs_path(g.grid, locked_set, sc, gc)
            gd["path"] = p[1:] if p and len(p) > 1 else []
            gd["path_t"] = 0.45
        if gd["path"]:
            wx, wz = grid_to_world(gd["path"][0][0], gd["path"][0][1])
            if dist(gd["x"], gd["z"], wx, wz) < 0.3:
                gd["path"].pop(0)
                if gd["path"]:
                    wx, wz = grid_to_world(gd["path"][0][0], gd["path"][0][1])
        else:
            wx, wz = tx, tz

    dx = wx - gd["x"]
    dz = wz - gd["z"]
    dd = math.sqrt(dx * dx + dz * dz)
    if dd > 0.01:
        d_now = clamp_dt()
        step = min(dd, spd * d_now)
        nx = gd["x"] + dx / dd * step
        nz = gd["z"] + dz / dd * step
        if not point_blocked(nx, gd["z"], 0.30):
            gd["x"] = nx
        if not point_blocked(gd["x"], nz, 0.30):
            gd["z"] = nz
        target_yaw = yaw_to(dx, dz)
        gd["yaw"] += ang_diff(target_yaw, gd["yaw"]) * min(1.0, d_now * 9.0)
        gd["moving"] = True
    return False


def damage_player():
    if g.hit_flash > 0.45:
        return
    g.hp -= 1
    g.hit_flash = 0.85
    play_sfx("hit", 0.95)
    burst("alert_fx", g.px, 1.1, g.pz, 0.8, 0)
    if g.hp <= 0:
        g.state = "gameover"
        g.over_t = t()
        set_bgm(None)
        play_sfx("access_err", 0.9)
        if challenge_mode():
            sc = endurance_score(g.score, 7200.0)
            challenge_submit(sc, fmt_detail("FLOOR " + str(g.floor)))


def update_cameras():
    now = t()
    d_cam = clamp_dt()
    for cm in g.cameras:
        if not cm["active"]:
            cm["alert_lvl"] = 0.0
            continue
        if now < cm["jammed_until"]:
            cm["alert_lvl"] = 0.0
            if rnd(1.0) < 0.25:
                burst("spark", cm["x"], 2.1, cm["z"], 0.4, 0)
            continue
        cm["yaw"] = cm["base_yaw"] + math.sin(now * cm["speed"] + cm["phase"]) * cm["sweep"]
        if can_spot_player(cm["x"], cm["z"], cm["yaw"], 7.4, 52.0, ignore_box=False):
            cm["alert_lvl"] = min(1.0, cm["alert_lvl"] + d_cam * 1.45)
            if cm["alert_lvl"] >= 1.0:
                cm["alert_lvl"] = 0.0
                trigger_alert(cm["x"], cm["z"], cm["id"].upper())
        else:
            cm["alert_lvl"] = max(0.0, cm["alert_lvl"] - d_cam * 0.9)


def update_guards():
    any_sees = False
    d_gd = clamp_dt()
    for gd in g.guards:
        gd["anim_t"] += d_gd
        if gd["state"] == "stunned":
            gd["moving"] = False
            gd["stun_t"] -= d_gd
            if gd["stun_t"] <= 0:
                gd["state"] = "suspicious"
                gd["investigate"] = (gd["x"], gd["z"])
                gd["wait"] = 1.5
                play_sfx("suspicious", 0.6)
            continue

        # Vision check
        sight_rng = 8.4 if gd["state"] in ("alert", "caution") else 7.4
        sight_fov = 78.0 if gd["state"] == "alert" else 66.0
        sees = can_spot_player(gd["x"], gd["z"], gd["yaw"], sight_rng, sight_fov,
                               ignore_box=(gd["state"] == "alert"))

        # Footstep hearing if player sprints close behind guard
        hears = (g.moving and not g.crouching and not g.in_box and dist(gd["x"], gd["z"], g.px, g.pz) < 3.4)
        if hears and gd["state"] == "patrol":
            gd["state"] = "suspicious"
            gd["investigate"] = (g.px, g.pz)
            gd["path"] = []
            gd["wait"] = 0.25
            play_sfx("suspicious", 0.7)

        if sees:
            any_sees = True
            d_pl = dist(gd["x"], gd["z"], g.px, g.pz)
            rate = 1.85 if d_pl < 4.0 else 1.05
            if gd["state"] == "alert":
                gd["suspicion"] = 1.0
                g.last_seen = (g.px, g.pz)
                g.phase_t = ALERT_DURATION
            else:
                gd["suspicion"] = min(1.0, gd["suspicion"] + d_gd * rate)
                if gd["suspicion"] >= 0.42 and gd["state"] == "patrol":
                    gd["state"] = "suspicious"
                    gd["investigate"] = (g.px, g.pz)
                    gd["path"] = []
                    play_sfx("suspicious", 0.75)
                if gd["suspicion"] >= 1.0:
                    trigger_alert(gd["x"], gd["z"], "GENOME")
        else:
            gd["suspicion"] = max(0.0, gd["suspicion"] - d_gd * 0.55)

        # Behavior by state
        if gd["state"] == "alert":
            target = g.last_seen if g.last_seen else (g.px, g.pz)
            if sees:
                gd["yaw"] = yaw_to(g.px - gd["x"], g.pz - gd["z"])
                d_pl = dist(gd["x"], gd["z"], g.px, g.pz)
                if d_pl > 2.3:
                    move_guard_toward(gd, g.px, g.pz, 4.35)
                else:
                    gd["moving"] = False
                # Fire shot on cooldown if clear LOS
                gd["shoot_cd"] -= d_gd
                if gd["shoot_cd"] <= 0 and d_pl < 7.0:
                    gd["shoot_cd"] = 1.25
                    g.muzzle_fx.append((gd["x"], gd["z"], t() + 0.14))
                    damage_player()
            else:
                arrived = move_guard_toward(gd, target[0], target[1], 4.1)
                if arrived:
                    gd["yaw"] += 95.0 * d_gd
                    if g.phase != "alert":
                        gd["state"] = "suspicious"
                        gd["wait"] = 1.4

        elif gd["state"] == "suspicious":
            if gd["investigate"] is not None:
                arrived = move_guard_toward(gd, gd["investigate"][0], gd["investigate"][1], 3.1)
                if arrived:
                    gd["investigate"] = None
                    gd["wait"] = 2.4
                    gd["look_base"] = gd["yaw"]
            else:
                gd["moving"] = False
                gd["wait"] -= d_gd
                gd["yaw"] = gd["look_base"] + math.sin(gd["wait"] * 2.8) * 58.0
                if gd["wait"] <= 0:
                    gd["state"] = "patrol"

        else:  # patrol
            if gd["wait"] > 0:
                gd["moving"] = False
                gd["wait"] -= d_gd
                gd["yaw"] = gd["look_base"] + math.sin(gd["wait"] * 2.1) * 42.0
            else:
                wp = gd["waypoints"][gd["wp_idx"]]
                tx, tz = grid_to_world(wp[0], wp[1])
                spd = 3.1 if g.phase == "caution" else 2.45
                arrived = move_guard_toward(gd, tx, tz, spd)
                if arrived:
                    gd["wp_idx"] = (gd["wp_idx"] + 1) % len(gd["waypoints"])
                    gd["wait"] = 1.1 if g.phase == "caution" else 1.8
                    gd["look_base"] = gd["yaw"]

    # Update global MGS phase timers
    if g.phase == "alert":
        if not any_sees:
            g.phase_t -= d_gd
            if g.phase_t <= 0:
                g.phase = "evasion"
                g.phase_t = EVASION_DURATION
                codec_msg("OTACON", "Lost visual! Entering EVASION - stay hidden!", 0xffb840, 2.8)
    elif g.phase == "evasion":
        if any_sees:
            g.phase = "alert"
            g.phase_t = ALERT_DURATION
        else:
            g.phase_t -= d_gd
            if g.phase_t <= 0:
                g.phase = "caution"
                g.phase_t = CAUTION_DURATION
                set_bgm("stealth")
                for gd in g.guards:
                    if gd["state"] == "alert":
                        gd["state"] = "patrol"
                codec_msg("COLONEL", "Evasion complete. Guards on CAUTION.", 0xffe060, 2.6)
    elif g.phase == "caution":
        g.phase_t -= d_gd
        if g.phase_t <= 0:
            g.phase = "normal"
            g.phase_t = 0.0


# ------------------------------------------------------------------ Player Update

def trigger_emp():
    if g.emp <= 0:
        codec_msg("SNAKE", "Out of Chaff EMPs!", 0xff8060, 2.0)
        return
    g.emp -= 1
    g.emp_flash = 0.65
    play_sfx("cam_down", 0.9)
    burst("spark", g.px, 1.0, g.pz, 1.5, 0)
    now = t()
    for cm in g.cameras:
        if cm["active"]:
            cm["jammed_until"] = now + 10.0
            burst("spark", cm["x"], 2.1, cm["z"], 0.9, 0)
    for gd in g.guards:
        if gd["state"] != "stunned" and dist(gd["x"], gd["z"], g.px, g.pz) < 6.0:
            gd["state"] = "stunned"
            gd["stun_t"] = 7.0
            burst("stun", gd["x"], 1.5, gd["z"], 0.9, 0)
    codec_msg("OTACON", "CHAFF EMP deployed! Cameras jammed 10s!", 0x58d8ff, 3.0)


def update_play():
    # Toggle Cardboard Box with Tab
    if keyp("tab"):
        g.in_box = not g.in_box
        play_sfx("knock", 0.45)
        if g.in_box:
            codec_msg("SNAKE", "Cardboard box deployed. Stay still to hide.", 0xd4a872, 2.2)

    # Chaff EMP via 'e'/'c' or RMB
    ch = key_chars().lower()
    if ("e" in ch or "c" in ch) or (HAS_MOUSE and mouse_btnp(1)):
        trigger_emp()

    g.crouching = btn(5) and not g.in_box

    mx = (1.0 if btn(1) else 0.0) - (1.0 if btn(0) else 0.0)
    mz = (1.0 if btn(3) else 0.0) - (1.0 if btn(2) else 0.0)
    g.moving = (mx != 0.0 or mz != 0.0)

    if g.moving:
        d_pl = clamp_dt()
        mag = math.sqrt(mx * mx + mz * mz)
        mx /= mag
        mz /= mag
        target_yaw = yaw_to(mx, mz)
        g.face += ang_diff(target_yaw, g.face) * min(1.0, d_pl * 16.0)
        mul = BOX_MUL if g.in_box else (CROUCH_MUL if g.crouching else 1.0)
        spd = MOVE_SPEED * mul * d_pl
        if not point_blocked(g.px + mx * spd, g.pz, PLAYER_R):
            g.px += mx * spd
        if not point_blocked(g.px, g.pz + mz * spd, PLAYER_R):
            g.pz += mz * spd
        # Subtle footstep audio when standing & moving
        if not g.crouching and not g.in_box:
            g.step_t -= d_pl
            if g.step_t <= 0:
                g.step_t = 0.28
                play_sfx("step", 0.32)

    # Collect pickups
    for pk in g.pickups:
        if not pk["taken"] and dist(g.px, g.pz, pk["x"], pk["z"]) < 1.05:
            pk["taken"] = True
            play_sfx("access_ok", 0.7)
            if pk["kind"] == "emp":
                g.emp += 1
                codec_msg("SNAKE", "Picked up CHAFF EMP (+1). Press E or RMB.", 0x58d8ff, 3.0)
            else:
                g.hp = min(MAX_HP, g.hp + 1)
                codec_msg("SNAKE", "Picked up RATION (+1 LIFE).", 0x58f898, 2.8)
            g.score += 75

    # Context targets
    g.near_term = None
    best_td = REACH_TERM
    for tm in g.terminals:
        d = dist(g.px, g.pz, tm["x"], tm["z"])
        if d < best_td:
            best_td = d
            g.near_term = tm

    g.near_guard = None
    for gd in g.guards:
        if gd["state"] in ("stunned", "alert"):
            continue
        d = dist(g.px, g.pz, gd["x"], gd["z"])
        if d < REACH_CQC:
            # Check player is behind or flanking the guard
            to_pl = yaw_to(g.px - gd["x"], g.pz - gd["z"])
            if abs(ang_diff(to_pl, gd["yaw"])) > 70.0:
                g.near_guard = gd
                break

    g.near_goal = (dist(g.px, g.pz, g.goal[0], g.goal[1]) < 1.35)

    # Wall knock check: adjacent wall tile
    g.near_wall = False
    pgx, pgz = world_to_grid(g.px, g.pz)
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        if cell_solid(pgx + dx, pgz + dz, False):
            wx, wz = grid_to_world(pgx + dx, pgz + dz)
            if dist(g.px, g.pz, wx, wz) < 1.85:
                g.near_wall = True
                break

    # Primary action button (Z / Space / J)
    if btnp(4):
        if g.near_guard is not None:
            gd = g.near_guard
            g.in_box = False
            g.cqc_t = t()
            g.face = yaw_to(gd["x"] - g.px, gd["z"] - g.pz)
            gd["state"] = "stunned"
            gd["stun_t"] = 24.0
            gd["suspicion"] = 0.0
            g.guards_stunned += 1
            g.score += 180
            play_sfx("cqc", 0.9)
            burst("stun", gd["x"], 1.5, gd["z"], 1.0, 0)
            if gd["has_intel"] and gd["intel_door"]:
                gd["has_intel"] = False
                for dr in g.doors:
                    if dr["id"] == gd["intel_door"]:
                        codec_msg("INTEL", "Guard pocket note: " + dr["id"] + " code starts '" + dr["code"][:3] + "...'", 0xffe060, 4.5)
                        break
            else:
                codec_msg("SNAKE", "Guard neutralized (24s).", 0x68f0a4, 2.2)

        elif g.near_term is not None:
            open_terminal(g.near_term)

        elif g.near_goal:
            g.score += 400 + (200 if g.alerts_triggered == 0 else 0)
            play_sfx("floor_clear", 0.9)
            if g.floor >= TOTAL_FLOORS:
                g.state = "victory"
                g.over_t = t()
                set_bgm(None)
                if g.score > g.best_score:
                    g.best_score = g.score
                if g.floor > g.best_floor:
                    g.best_floor = g.floor
                if challenge_mode():
                    sc = endurance_score(g.score, 7200.0, clear_bonus=500)
                    challenge_submit(sc, fmt_detail("CLR " + calc_codename()))
            else:
                g.floor += 1
                if g.floor > g.best_floor:
                    g.best_floor = g.floor
                generate_floor(g.floor)

        elif g.near_wall and t() - g.knock_t > 1.2:
            g.knock_t = t()
            play_sfx("knock", 0.95)
            burst("knock", g.px, 1.0, g.pz, 1.0, 0)
            n = lure_guards(g.px, g.pz, 8.2)
            if n > 0:
                codec_msg("SNAKE", "Wall knock! Lured " + str(n) + " guard(s).", 0x58d8ff, 2.2)
            else:
                codec_msg("SNAKE", "*knock knock* (no guards in earshot)", 0x7a9688, 1.8)


# ------------------------------------------------------------------ lifecycle

def start_new_run():
    if challenge_mode():
        seed_rnd(challenge_seed())
    clear_fx()
    g.floor = 1
    g.hp = MAX_HP
    g.emp = 1
    g.score = 0
    g.alerts_triggered = 0
    g.doors_opened = 0
    g.cams_disabled = 0
    g.guards_stunned = 0
    g.run_time = 0.0
    g.over_t = 0.0
    g.state = "play"
    generate_floor(1)


def _init():
    clear_fx()
    stop_sounds()
    g.bgm_mode = None
    g.state = "title"
    g.verb_t = 0.0
    g.over_t = 0.0
    g.floor = 1
    g.hp = MAX_HP
    g.emp = 1
    g.score = 0
    g.alerts_triggered = 0
    g.doors_opened = 0
    g.cams_disabled = 0
    g.guards_stunned = 0
    g.run_time = 0.0
    g.codec_who = ""
    g.codec_msg = ""
    g.codec_col = 0x68f0a4
    g.codec_t = -10.0
    g.codec_dur = 3.0
    if challenge_mode():
        start_new_run()
        g.state = "verb"
        g.verb_t = 0.0
        set_bgm("stealth")
    else:
        generate_floor(1)
        set_bgm("stealth")


def _update():
    d_now = clamp_dt()
    if g.state == "verb":
        g.verb_t += d_now
        if g.verb_t >= 0.9:
            g.state = "play"
        return

    if g.state == "title":
        # Live animated diorama on title screen!
        update_cameras()
        for gd in g.guards:
            gd["anim_t"] += d_now
            if gd["wait"] > 0:
                gd["moving"] = False
                gd["wait"] -= d_now
            else:
                wp = gd["waypoints"][gd["wp_idx"]]
                tx, tz = grid_to_world(wp[0], wp[1])
                if move_guard_toward(gd, tx, tz, 2.2):
                    gd["wp_idx"] = (gd["wp_idx"] + 1) % len(gd["waypoints"])
                    gd["wait"] = 1.4
        if btnp(4) or keyp("enter"):
            start_new_run()
        return

    if g.state in ("gameover", "victory"):
        if not challenge_mode() and t() - g.over_t > 0.55 and (btnp(4) or keyp("enter") or keyp("space") or mouse_btnp(0)):
            start_new_run()
        return

    g.run_time += d_now
    if g.hit_flash > 0:
        g.hit_flash = max(0.0, g.hit_flash - d_now)
    if g.emp_flash > 0:
        g.emp_flash = max(0.0, g.emp_flash - d_now)
    if g.decoy_cd > 0:
        g.decoy_cd = max(0.0, g.decoy_cd - d_now)

    # Smooth blast door opening animation
    for d in g.doors:
        if not d["locked"] and d["open_amt"] < 1.0:
            d["open_amt"] = min(1.0, d["open_amt"] + d_now * 2.4)

    # Real-time AI runs BOTH in play mode AND in terminal mode!
    update_cameras()
    update_guards()
    if g.state == "gameover":
        return

    if g.state == "play":
        update_play()
    elif g.state == "terminal":
        update_terminal()

    # Smooth camera follow
    g.cam_x += (g.px - g.cam_x) * min(1.0, d_now * 7.5)
    g.cam_z += (g.pz - g.cam_z) * min(1.0, d_now * 7.5)


# ------------------------------------------------------------------ 3D Rendering

def draw_vision_fan(ox, oz, yaw_deg, rng, fov_deg, col, low_block=False):
    # Subtle MGS ground vision fan made of thin low tiles along 5 rays
    rays = 5
    for ri in range(rays):
        a = math.radians(yaw_deg + (ri - 2) * (fov_deg * 0.25))
        sx, sz = math.sin(a), -math.cos(a)
        for frac in (0.28, 0.56, 0.84):
            d = rng * frac
            px = ox + sx * d
            pz = oz + sz * d
            if not has_los(ox, oz, px, pz, low_block):
                break
            cube(px, 0.03, pz, 0.22 + frac * 0.16, 0.02, 0.22 + frac * 0.16, col, ry=yaw_deg)


def draw_world_3d():
    sky, floor_col, wall_col = FLOOR_THEMES[(g.floor - 1) % len(FLOOR_THEMES)]
    if g.phase == "alert":
        pulse = 0.5 + 0.5 * math.sin(t() * 8.0)
        sky = 0x200a0e if pulse > 0.5 else 0x12080c
    cls(sky)
    fog(sky, 14, 38)
    light(0.35, -1.0, 0.45, 0.56)

    if g.state == "title":
        ang = t() * 0.28
        cx = math.sin(ang) * 11.5
        cz = math.cos(ang) * 9.5 + 2.0
        cam(cx, 8.8, cz, 0.0, 0.5, 0.0, 56)
    elif g.state == "terminal" and g.cur_term is not None:
        # Dramatic over-the-shoulder live 3D camera behind Snake at the terminal!
        tm = g.cur_term
        cam(g.px + 2.2, 4.6, g.pz + 4.4, tm["x"], 0.9, tm["z"], 58)
    else:
        cam(g.cam_x, 9.6, g.cam_z + 7.2, g.cam_x, 0.4, g.cam_z - 1.2, 56)

    # Tiled industrial floor
    plane(0, 0, 0, GRID_W * TILE, GRID_H * TILE, floor_col, tex="floor")

    # Walls & Low Cover Crates
    for gz in range(GRID_H):
        for gx in range(GRID_W):
            c = g.grid[gz][gx]
            if c == 1:
                wx, wz = grid_to_world(gx, gz)
                cube(wx, WALL_H * 0.5, wz, TILE, WALL_H, TILE, wall_col, tex="wall")
            elif c == 2:
                wx, wz = grid_to_world(gx, gz)
                cube(wx, COVER_H * 0.5, wz, 1.45, COVER_H, 1.45, 0x7a9074, tex="crate")

    # Blast Doors
    for d in g.doors:
        lift = d["open_amt"] * (WALL_H + 0.2)
        if lift < WALL_H:
            dh = WALL_H - lift
            col = 0xd84840 if d["locked"] else 0x48c878
            cube(d["x"], lift + dh * 0.5, d["z"], 0.65, dh, TILE, col, tex="door")
        # Door header status bar
        bar_col = 0xff3838 if d["locked"] else 0x48ff90
        cube(d["x"], WALL_H + 0.08, d["z"], 0.8, 0.16, 1.4, bar_col)

    # Extraction Elevator Pad
    ex, ez, _, _ = g.goal
    cube(ex, 0.04, ez, 1.7, 0.08, 1.7, 0x48e898, tex="elevator")
    # Pulsing extraction beacon pillars
    p_h = 0.25 + 0.12 * math.sin(t() * 4.0)
    cube(ex, p_h, ez, 0.18, 0.18, 0.18, 0x70ffaa, ry=t() * 75.0)

    # Terminals
    for tm in g.terminals:
        tint = 0x90ffb8 if tm["hacked"] else 0xffffff
        model("terminal", tm["x"], 0.0, tm["z"], s=1.0, ry=tm["yaw"], color=tint)
        # Floating green/cyan data indicator when nearby
        if g.near_term == tm and g.state == "play":
            cube(tm["x"], 1.85 + 0.12 * math.sin(t() * 5.0), tm["z"], 0.24, 0.24, 0.24, 0x48f0ff, ry=t() * 90.0)

    # Pickups
    for pk in g.pickups:
        if pk["taken"]:
            continue
        bob = 0.42 + 0.10 * math.sin(t() * 4.5)
        if pk["kind"] == "emp":
            cyl(pk["x"], bob - 0.16, pk["z"], 0.22, 0.38, 0x48c8ff)
        else:
            cube(pk["x"], bob, pk["z"], 0.44, 0.28, 0.34, 0x58e888, ry=t() * 65.0)

    # Cameras
    now = t()
    for cm in g.cameras:
        jammed = (now < cm["jammed_until"])
        anim_name = "active" if (cm["active"] and not jammed) else "dead"
        tint = 0x505c64 if not cm["active"] else (0x60a8ff if jammed else 0xffffff)
        model("camera", cm["x"], 2.15, cm["z"], s=1.0, ry=cm["yaw"], color=tint, anim=anim_name, t=now)
        if cm["active"] and not jammed:
            ccol = 0xff3838 if cm["alert_lvl"] > 0.2 else 0xb83838
            draw_vision_fan(cm["x"], cm["z"], cm["yaw"], 6.6, 48.0, ccol, low_block=False)

    # Guards + Vision Cones + MGS Overhead Status Icons
    for gd in g.guards:
        if gd["state"] != "stunned":
            if gd["state"] == "alert":
                vcol = 0xd83838
            elif gd["state"] == "suspicious" or gd["suspicion"] > 0.2:
                vcol = 0xd8a030
            else:
                vcol = 0x2e6878
            rng = 7.2 if gd["state"] == "alert" else 6.4
            draw_vision_fan(gd["x"], gd["z"], gd["yaw"], rng, 60.0, vcol, low_block=True)

        if gd["state"] == "stunned":
            ganim = "stun"
        elif gd["state"] == "alert":
            ganim = "alert"
        elif gd["moving"]:
            ganim = "walk"
        else:
            ganim = "idle"
        gtint = 0xffb0a8 if gd["state"] == "alert" else 0xffffff
        model("guard", gd["x"], 0.0, gd["z"], s=1.0, ry=gd["yaw"], color=gtint, anim=ganim, t=gd["anim_t"])

        # Classic MGS floating ! / ? / Zzz indicators above guard head
        if gd["state"] == "alert":
            cube(gd["x"], 2.30, gd["z"], 0.14, 0.44, 0.14, 0xff3030)
            cube(gd["x"], 1.92, gd["z"], 0.14, 0.14, 0.14, 0xff3030)
        elif gd["state"] == "suspicious":
            cube(gd["x"], 2.34, gd["z"], 0.24, 0.14, 0.14, 0xffe040)
            cube(gd["x"], 2.16, gd["z"], 0.14, 0.20, 0.14, 0xffe040)
            cube(gd["x"], 1.92, gd["z"], 0.14, 0.14, 0.14, 0xffe040)
        elif gd["state"] == "stunned":
            for si in range(3):
                sa = t() * 4.5 + si * 2.094
                cube(gd["x"] + math.cos(sa) * 0.42, 0.85, gd["z"] + math.sin(sa) * 0.42,
                     0.12, 0.12, 0.12, 0xffe850)

    # Muzzle flashes
    alive_fx = []
    for mx, mz, exp in g.muzzle_fx:
        if now < exp:
            sphere(mx, 1.0, mz, 0.35, 0xffe860)
            alive_fx.append((mx, mz, exp))
    g.muzzle_fx = alive_fx

    # Player (Snake or Cardboard Box!)
    if g.in_box:
        model("box", g.px, 0.0, g.pz, s=1.0, ry=g.face)
    else:
        if t() - g.cqc_t < 0.35:
            panim = "cqc"
            pt = t() - g.cqc_t
        elif g.state == "terminal":
            panim = "hack"
            pt = t()
        elif g.crouching:
            panim = "crouch_walk" if g.moving else "crouch"
            pt = t()
        elif g.moving:
            panim = "walk"
            pt = t()
        else:
            panim = "idle"
            pt = t()
        ptint = 0xff7070 if g.hit_flash > 0.35 else 0xffffff
        model("snake", g.px, 0.0, g.pz, s=1.0, ry=g.face, color=ptint, anim=panim, t=pt)


# ------------------------------------------------------------------ 2D HUD & Soliton Radar

def ctext(s, y, col, shadow=0x080c12):
    x = 160 - len(s) * 7 // 2
    text(s, x + 1, y + 1, shadow)
    text(s, x, y, col)


def draw_soliton_radar(ox, oy, rw, rh):
    # Classic MGS emerald-green Soliton Radar
    jammed = (g.emp_flash > 0 or g.phase == "alert")
    border = 0xff3838 if g.phase == "alert" else (0xffb840 if g.phase in ("evasion", "caution") else 0x38a878)
    rect(ox - 1, oy - 1, rw + 2, rh + 2, border)
    rect(ox, oy, rw, rh, 0x081814)

    # Subtle radar gridlines
    for gx in range(0, rw, 12):
        rect(ox + gx, oy, 1, rh, 0x0f2a22)
    for gy in range(0, rh, 12):
        rect(ox, oy + gy, rw, 1, 0x0f2a22)

    cw = rw / GRID_W
    ch = rh / GRID_H

    # Walls & cover crates
    for gz in range(GRID_H):
        for gx in range(GRID_W):
            c = g.grid[gz][gx]
            if c == 1:
                rect(ox + int(gx * cw), oy + int(gz * ch), max(2, int(cw) + 1), max(2, int(ch) + 1), 0x1e5844)
            elif c == 2:
                rect(ox + int(gx * cw), oy + int(gz * ch), max(2, int(cw)), max(2, int(ch)), 0x26483a)

    # Doors
    for d in g.doors:
        dcol = 0xff4848 if d["locked"] else 0x48ff90
        rect(ox + int(d["gx"] * cw), oy + int(d["gz"] * ch), max(2, int(cw) + 1), max(2, int(ch) + 1), dcol)

    # Extraction pad
    _, _, egx, egz = g.goal
    rect(ox + int(egx * cw), oy + int(egz * ch), max(3, int(cw) + 1), max(3, int(ch) + 1), 0x60ffb0)

    # Terminals
    for tm in g.terminals:
        tcol = 0x58f0ff if not tm["hacked"] else 0x388878
        rect(ox + int(tm["gx"] * cw), oy + int(tm["gz"] * ch), 3, 3, tcol)

    def w2r(wx, wz):
        u = (wx / TILE + GRID_W * 0.5) / GRID_W
        v = (wz / TILE + GRID_H * 0.5) / GRID_H
        return ox + int(clamp(u, 0.0, 0.99) * rw), oy + int(clamp(v, 0.0, 0.99) * rh)

    # Cameras + short radar vision beam
    now = t()
    for cm in g.cameras:
        rx, ry_ = w2r(cm["x"], cm["z"])
        if cm["active"] and now >= cm["jammed_until"]:
            a = math.radians(cm["yaw"])
            for s in (3, 6, 9):
                bx = rx + int(math.sin(a) * s)
                by = ry_ - int(math.cos(a) * s)
                if ox <= bx < ox + rw - 1 and oy <= by < oy + rh - 1:
                    rect(bx, by, 2, 2, 0xc83838)
            rect(rx - 1, ry_ - 1, 3, 3, 0xff4848)
        else:
            rect(rx - 1, ry_ - 1, 2, 2, 0x38584e)

    # Guards + vision cones
    for gd in g.guards:
        rx, ry_ = w2r(gd["x"], gd["z"])
        if gd["state"] == "stunned":
            rect(rx - 1, ry_ - 1, 3, 3, 0x809040)
            continue
        ccol = 0xff4040 if gd["state"] == "alert" else (0xffc040 if gd["state"] == "suspicious" else 0x3088a0)
        for off in (-22.0, 0.0, 22.0):
            a = math.radians(gd["yaw"] + off)
            for s in (4, 8):
                bx = rx + int(math.sin(a) * s)
                by = ry_ - int(math.cos(a) * s)
                if ox <= bx < ox + rw - 1 and oy <= by < oy + rh - 1:
                    rect(bx, by, 2, 2, ccol)
        gcol = 0xff3838 if gd["state"] == "alert" else (0xffe040 if gd["state"] == "suspicious" else 0xff9838)
        rect(rx - 1, ry_ - 1, 3, 3, gcol)

    # Player dot (blinking bright white)
    prx, pry = w2r(g.px, g.pz)
    pcol = 0xffffff if int(t() * 6) % 2 == 0 else 0x60ffb8
    rect(prx - 1, pry - 1, 3, 3, pcol)

    if jammed and int(t() * 8) % 2 == 0:
        text("JAM", ox + 2, oy + 2, 0xff4040)


def draw_play_hud():
    # Top-left tactical info box
    rect(3, 3, 134, 34, 0x081016)
    rect(3, 3, 134, 1, 0x2e6456)
    fname = FLOOR_NAMES[min(g.floor - 1, len(FLOOR_NAMES) - 1)]
    text(fname[:18], 7, 6, 0x70f0b0)

    # LIFE bar + EMP counter
    text("LIFE", 7, 20, 0x8aa89c)
    for i in range(MAX_HP):
        col = 0x48e888 if i < g.hp else 0x1c2c28
        rect(38 + i * 14, 21, 11, 7, col)
    text("EMP:" + str(g.emp), 86, 20, 0x58d8ff)

    # Stance badges
    by = 41
    if g.in_box:
        rect(3, by, 66, 13, 0x281e12)
        text("[BOX]", 7, by + 2, 0xe8b878)
        by += 15
    elif g.crouching:
        rect(3, by, 66, 13, 0x10221c)
        text("CROUCH", 7, by + 2, 0x68f0b0)
        by += 15

    # MGS Phase Banner (Top Center)
    if g.phase != "normal":
        if g.phase == "alert":
            bcol = 0x540c10
            tcol = 0xff4040
            lbl = "ALERT " + str(int(g.phase_t * 10) / 10.0)
        elif g.phase == "evasion":
            bcol = 0x3c2408
            tcol = 0xffb840
            lbl = "EVASION " + str(int(g.phase_t * 10) / 10.0)
        else:
            bcol = 0x2c280a
            tcol = 0xffe060
            lbl = "CAUTION " + str(int(g.phase_t * 10) / 10.0)
        rect(142, 4, 96, 16, bcol)
        text(lbl[:13], 146, 7, tcol)

    # Top-right Soliton Radar
    draw_soliton_radar(242, 4, 74, 54)

    # Objective micro-tracker under radar
    locked_cnt = sum([1 for d in g.doors if d["locked"]])
    cam_cnt = sum([1 for c in g.cameras if c["active"]])
    rect(242, 61, 74, 24, 0x081016)
    text("DOOR:" + str(locked_cnt), 245, 63, 0xff7060 if locked_cnt > 0 else 0x58f898)
    text("CAMS:" + str(cam_cnt), 245, 74, 0xffb840 if cam_cnt > 0 else 0x58f898)

    # Context action prompt
    prompt = None
    pcol = 0x58d8ff
    if g.near_guard is not None:
        prompt = "Z: CQC STUN GUARD"
        pcol = 0xffe060
    elif g.near_term is not None:
        prompt = "Z: JACK IN [" + g.near_term["id"] + "]"
        pcol = 0x58f898
    elif g.near_goal:
        prompt = "Z: EXTRACT TO F" + str(g.floor + 1) if g.floor < TOTAL_FLOORS else "Z: COMPLETE MISSION!"
        pcol = 0x68ff9c
    elif g.near_wall:
        prompt = "Z: KNOCK WALL (LURE)"
        pcol = 0x70c8e8

    if prompt:
        pw = len(prompt) * 7 + 12
        px = 160 - pw // 2
        rect(px, 198, pw, 15, 0x08141c)
        rect(px, 198, pw, 1, pcol)
        text(prompt, px + 6, 200, pcol)

    # Codec / Radio bar at bottom
    if g.codec_msg and t() - g.codec_t < g.codec_dur:
        rect(4, 217, 312, 19, 0x061014)
        rect(4, 217, 312, 1, 0x2e7860)
        line = g.codec_who + ": " + g.codec_msg
        text(line[:43], 8, 221, g.codec_col)
    else:
        rect(4, 224, 312, 13, 0x060c10)
        text("WASD:Move X:Crouch TAB:Box E:EMP Z:Act", 12, 226, 0x567068)

    # Damage / EMP screen border flash
    if g.hit_flash > 0.15:
        rect(0, 0, 320, 4, 0xff3030)
        rect(0, 236, 320, 4, 0xff3030)
    elif g.emp_flash > 0.15:
        rect(0, 0, 320, 3, 0x58d8ff)


def draw_terminal_hud():
    # Live 3D world already rendered behind! Now draw split-screen real-time CRT + Live Soliton Radar!
    # Top header bar
    rect(0, 0, 320, 16, 0x08161a)
    rect(0, 15, 320, 1, 0x38a878)
    cwd_s = "/" + "/".join(g.term_cwd) if g.term_cwd else "/"
    hdr = "root@" + g.cur_term["id"] + ":" + cwd_s
    text(hdr[:24], 5, 3, 0x58f898)

    # Trace meter in top-right of header
    barw = 72
    frac = clamp(g.trace / TRACE_LIMIT, 0.0, 1.0)
    tcol = 0x58e888 if frac < 0.55 else (0xffb840 if frac < 0.82 else 0xff3838)
    text("TRC", 320 - barw - 30, 3, 0x7a9a8c)
    rect(320 - barw - 4, 4, barw, 8, 0x122420)
    rect(320 - barw - 4, 4, int(barw * frac), 8, tcol)

    # Left CRT Terminal panel (x=3..238, y=18..237)
    rect(3, 18, 235, 219, 0x050d0c)
    rect(3, 18, 235, 1, 0x266852)
    rect(3, 236, 235, 1, 0x266852)
    rect(3, 18, 1, 219, 0x266852)
    rect(237, 18, 1, 219, 0x266852)

    y = 22
    for txt, col in g.term_lines[-18:]:
        text(txt[:32], 7, y, col)
        y += 10

    # Active command prompt
    cursor = "_" if int(t() * 2.6) % 2 == 0 else " "
    prompt_s = "$ " + g.term_buf + cursor
    rect(5, 206, 231, 14, 0x0a1e18)
    text(prompt_s[:32], 7, 208, 0x70ffa0)

    # Footer controls reminder
    text("TAB:auto UP:hist q/RMB:bail", 7, 224, 0x466e60)

    # Right Tactical Live Sidebar (x=241..317)
    # 1. LIVE SOLITON RADAR so you watch guards approaching in real time!
    draw_soliton_radar(242, 20, 74, 54)

    # 2. LIVE GUARD PROXIMITY SENSOR
    near_d = 99.0
    max_susp = 0.0
    for gd in g.guards:
        if gd["state"] == "stunned":
            continue
        d = dist(g.px, g.pz, gd["x"], gd["z"])
        if d < near_d:
            near_d = d
        if gd["suspicion"] > max_susp:
            max_susp = gd["suspicion"]

    danger = (near_d < 5.5 or max_susp > 0.25 or g.phase != "normal")
    pbg = 0x380c10 if (danger and int(t() * 5) % 2 == 0) else 0x081418
    rect(242, 78, 74, 34, pbg)
    rect(242, 78, 74, 1, 0xff4040 if danger else 0x266852)
    text("LIVE PROX", 245, 81, 0xff6860 if danger else 0x609884)
    if near_d < 90.0:
        pstr = str(int(near_d * 10) / 10.0) + "m"
        text(pstr, 245, 93, 0xff3838 if near_d < 5.0 else 0xffe060)
    else:
        text("CLEAR", 245, 93, 0x58f898)
    if danger:
        text("WATCH!", 274, 93, 0xff3838)

    # 3. LIVE TARGETS (Doors & Cameras)
    rect(242, 116, 74, 70, 0x081418)
    rect(242, 116, 74, 1, 0x266852)
    text("TARGETS", 245, 119, 0x58d8ff)
    ty = 131
    for d in g.doors:
        st = "LK" if d["locked"] else "OK"
        col = 0xff6858 if d["locked"] else 0x58f898
        text(d["id"][:6] + " " + st, 245, ty, col)
        ty += 10
    for cm in g.cameras[:3]:
        st = str(cm["pid"]) if cm["active"] else "--"
        col = 0xffb840 if cm["active"] else 0x48645c
        cid_short = "c" + cm["id"][-2:]
        text(cid_short + " " + st, 245, ty, col)
        ty += 10

    # 4. Quick Command Card
    rect(242, 190, 74, 47, 0x081418)
    rect(242, 190, 74, 1, 0x266852)
    text("ls -a cd", 245, 194, 0x70a894)
    text("cat grep", 245, 204, 0x70a894)
    text("ps kill", 245, 214, 0x58d8ff)
    text("unlock", 245, 224, 0xffe060)


def draw_title_screen():
    rect(28, 22, 264, 72, 0x061014)
    rect(28, 22, 264, 2, 0x48e898)
    rect(28, 92, 264, 2, 0x48e898)
    ctext("S H A D O W . S H", 34, 0x68ffa8)
    ctext("TACTICAL SHELL ESPIONAGE", 52, 0x58d8ff)
    ctext("ROGUELIKE  //  BY VENTY", 70, 0xffe060)

    rect(24, 112, 272, 82, 0x060e12)
    rect(24, 112, 272, 1, 0x285a4a)
    ctext("HACK LINUX TERMINALS IN REAL TIME", 119, 0xc8e4d4)
    ctext("ls  grep  find  strings  ps  kill", 134, 0x68f0b0)
    ctext("EVADE GENOME GUARDS & CAMERAS", 150, 0xffb840)
    ctext("Arrows:Move X:Crouch TAB:Box Z:Act", 168, 0x7ea096)

    rect(62, 204, 196, 20, 0x0c281e)
    rect(62, 204, 196, 1, 0x48e898)
    if int(t() * 2.5) % 2 == 0:
        ctext("PRESS Z / SPACE TO START", 209, 0x70ffa8)
    else:
        ctext("PRESS Z / SPACE TO START", 209, 0x3ea870)


def calc_codename():
    if g.alerts_triggered == 0 and g.floor >= TOTAL_FLOORS:
        return "FOXHOUND"
    if g.alerts_triggered <= 1:
        return "BIG BOSS"
    if g.guards_stunned >= 4:
        return "VIPER"
    if g.cams_disabled >= 3:
        return "OTACON"
    return "HOUND"


def draw_end_screen(won):
    rect(24, 24, 272, 176, 0x060e12)
    border = 0x58f898 if won else 0xff3838
    rect(24, 24, 272, 2, border)
    rect(24, 198, 272, 2, border)

    if won:
        ctext("MISSION ACCOMPLISHED!", 34, 0x68ffa8)
        ctext("CODENAME: " + calc_codename(), 52, 0xffe060)
    else:
        ctext("SNAKE? SNAKE?! SNAAAKE!!", 34, 0xff4040)
        ctext("MISSION FAILED ON FLOOR " + str(g.floor), 52, 0xffb840)

    ctext("SCORE: " + str(g.score), 76, 0xffffff)
    ctext("DOORS HACKED: " + str(g.doors_opened), 94, 0x88f0b8)
    ctext("CAMS KILLED:  " + str(g.cams_disabled), 108, 0x58d8ff)
    ctext("CQC STUNS:    " + str(g.guards_stunned), 122, 0xffe060)
    ctext("ALERTS:       " + str(g.alerts_triggered), 136, 0xff7060)
    ctext("TIME: " + str(int(g.run_time)) + "s", 150, 0x90b0a4)

    if not challenge_mode() and int(t() * 2.4) % 2 == 0:
        ctext("PRESS Z / ENTER FOR NEW RUN", 174, 0x70ffa8)


def _draw():
    draw_world_3d()
    if g.state == "title":
        draw_title_screen()
    elif g.state == "verb":
        ui_verb_flash("HACK IT!", "INFILTRATE & UNLOCK DOORS!", g.verb_t / 0.9)
    elif g.state == "play":
        draw_play_hud()
    elif g.state == "terminal":
        draw_terminal_hud()
    elif g.state == "gameover":
        draw_end_screen(False)
    elif g.state == "victory":
        draw_end_screen(True)
