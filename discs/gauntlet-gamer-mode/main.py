# GAMER MODE GAUNTLET
# Continuous 3-Stage Story Mode:
#   Act 1: Pool Noodle Souls (Backyard Boss vs Dad)
#   Act 2: Nerf Street FPS (Click Heads Down Maple Street)
#   Act 3: Ant Hill RTS (StarCraft-lite Giant Ant Hill Finale)
import math


# ============================================================================
# SHARED HELPERS
# ============================================================================

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def lerp(a, b, k):
    return a + (b - a) * k


def lerp_angle(a, b, k):
    d = ((b - a + 180.0) % 360.0) - 180.0
    return a + d * k


def dist2(x1, y1, x2, y2):
    dx = x2 - x1
    dy = y2 - y1
    return dx * dx + dy * dy


def dist2d(x1, y1, x2, y2):
    return math.sqrt(dist2(x1, y1, x2, y2))


def fmt_time(sec):
    s = max(0.0, sec)
    tenths = int(round(s * 10.0))
    return str(tenths // 10) + "." + str(tenths % 10)


def center_x(s, small=False):
    cw = 4 if small else 7
    return int(160 - (len(s) * cw) * 0.5)


def shadow_text(s, x, y, col, small=False):
    text(s, int(x) + 1, int(y) + 1, 0x0a0d14, small=small)
    text(s, int(x), int(y), col, small=small)


def center_text(s, y, col, small=False):
    shadow_text(s, center_x(s, small), y, col, small=small)


def draw_outline_rect(x, y, w, h, col):
    x, y, w, h = int(x), int(y), int(w), int(h)
    if w <= 0 or h <= 0:
        return
    rect(x, y, w, 1, col)
    rect(x, y + h - 1, w, 1, col)
    rect(x, y, 1, h, col)
    rect(x + w - 1, y, 1, h, col)


def draw_bar(x, y, w, h, val, disp, vmax, col, bg=0xcc10141c, trail=0xffe060):
    x, y, w, h = int(x), int(y), int(w), int(h)
    rect(x - 1, y - 1, w + 2, h + 2, 0xe0080a10)
    rect(x, y, w, h, bg)
    df = clamp(disp / float(vmax), 0.0, 1.0)
    vf = clamp(val / float(vmax), 0.0, 1.0)
    if df > vf:
        rect(x, y, int(w * df), h, trail)
    if vf > 0.0:
        rect(x, y, int(w * vf), h, col)


def safe_sfx(name, vol=0.8):
    try:
        sfx(name, vol)
    except Exception:
        pass


def local_to_world(ox, oy, oz, yaw_deg, lx, ly, lz):
    r = math.radians(yaw_deg)
    c = math.cos(r)
    s = math.sin(r)
    return ox + lx * c - lz * s, oy + ly, oz + lx * s + lz * c


def lcube(ox, oy, oz, yw, lx, ly, lz, sx, sy, sz, col, rx=0.0, rz=0.0):
    wx, wy, wz = local_to_world(ox, oy, oz, yw, lx, ly, lz)
    cube(wx, wy, wz, sx, sy, sz, col, rx=rx, ry=yw, rz=rz)


def lsphere(ox, oy, oz, yw, lx, ly, lz, rad, col):
    wx, wy, wz = local_to_world(ox, oy, oz, yw, lx, ly, lz)
    sphere(wx, wy, wz, rad, col)


# ============================================================================
# ACT 1: POOL NOODLE SOULS
# ============================================================================

SOULS_ARENA_R = 11.2
SOULS_P_HP = 100
SOULS_P_STAM = 100.0
SOULS_B_HP = 340
SOULS_B_POISE = 100.0
SOULS_TIME_LIMIT = 120.0


class SoulsStage:
    def reset(self):
        mouse_lock(False)
        self.done = False
        self.won = False
        self.score = 0
        self.elapsed = 0.0
        self.shake = 0.0
        self.hitstop = 0.0
        self.hurt_flash = 0.0
        self.banner_msg = "DAD, LORD OF THE LAWN"
        self.banner_col = 0xffdf48
        self.banner_t = 1.8

        self.px, self.py, self.pz = 0.0, 0.0, 5.2
        self.p_yaw = 0.0
        self.p_hp = SOULS_P_HP
        self.p_hp_disp = float(SOULS_P_HP)
        self.p_stam = SOULS_P_STAM
        self.p_stam_delay = 0.0
        self.p_juice = 2
        self.p_state = "idle"
        self.p_state_t = 0.0
        self.p_state_len = 0.0
        self.p_roll_dx = 0.0
        self.p_roll_dz = -1.0
        self.p_iframe = 0.0
        self.p_combo = 0
        self.p_hit_done = False
        self.p_walk_t = 0.0
        self.p_moving = False
        self.p_dodge_rewarded = False
        self.perfect_dodges = 0
        self.hits_landed = 0

        self.bx, self.by, self.bz = 0.0, 0.0, -4.0
        self.b_yaw = 180.0
        self.b_hp = SOULS_B_HP
        self.b_hp_disp = float(SOULS_B_HP)
        self.b_poise = 0.0
        self.b_phase = 1
        self.b_state = "stalk"
        self.b_state_t = 0.0
        self.b_state_len = 0.0
        self.b_atk = ""
        self.b_atk_cd = 1.15
        self.b_last_atk = ""
        self.b_hit_id = 0
        self.b_last_hit_id = -1
        self.b_swipe_idx = 0
        self.b_lunge_dx = 0.0
        self.b_lunge_dz = 1.0
        self.b_flash = 0.0
        self.b_walk_t = 0.0
        self.b_strafe_dir = 1.0
        self.b_strafe_t = 1.4
        self.b_crit_ready = False

        self.cx, self.cy, self.cz = 0.6, 3.0, 9.8
        self.tx, self.ty, self.tz = 0.0, 1.3, -1.0

        self.fx = []
        self.rings = []
        self.popups = []

        self.prev_q = False
        self.prev_r = False
        self.prev_shift = False
        self.prev_e = False
        safe_sfx("telegraph", 0.75)

    def show_banner(self, msg, col=0xffdf48, dur=1.2):
        self.banner_msg = msg
        self.banner_col = col
        self.banner_t = dur

    def add_popup(self, msg, x, y, col, life=0.9):
        self.popups.append([msg, float(x), float(y), col, 0.0, life])

    def spawn_fx(self, x, y, z, col, count=8, spd=3.5, size=0.14, life=0.45):
        for _ in range(count):
            ang = rnd(6.283)
            up = 1.2 + rnd(spd)
            hr = 0.5 + rnd(spd)
            self.fx.append([
                x, y, z, math.cos(ang) * hr, up, math.sin(ang) * hr,
                col, size * (0.7 + rnd(0.6)), 0.0, life * (0.7 + rnd(0.5))
            ])

    def spawn_ring(self, x, z, r0, r1, col, life=0.35):
        self.rings.append([x, z, r0, r1, col, 0.0, life])

    def vec_to_boss(self):
        dx = self.bx - self.px
        dz = self.bz - self.pz
        dd = math.sqrt(dx * dx + dz * dz)
        if dd < 0.001:
            return 0.0, -1.0, 0.001
        return dx / dd, dz / dd, dd

    def clamp_arena(self, x, z, pad=0.75):
        r = math.sqrt(x * x + z * z)
        lim = SOULS_ARENA_R - pad
        if r > lim and r > 0.001:
            s = lim / r
            return x * s, z * s
        return x, z

    def compute_score(self, won):
        if won:
            speed_b = max(0, int((90.0 - self.elapsed) * 32.0))
            hp_b = int(self.p_hp * 12)
            dodge_b = self.perfect_dodges * 150
            return 2500 + speed_b + hp_b + dodge_b
        dmg_pct = clamp((SOULS_B_HP - self.b_hp) / float(SOULS_B_HP), 0.0, 1.0)
        return int(dmg_pct * 900.0) + self.perfect_dodges * 60

    def finish(self, won):
        if self.done:
            return
        self.done = True
        self.won = won
        self.score = self.compute_score(won)
        if won:
            self.b_state = "dead"
            self.b_state_t = 0.0
            safe_sfx("victory", 0.85)
        else:
            safe_sfx("defeat", 0.85)

    def damage_boss(self, dmg, poise_dmg, heavy=False):
        if self.done or self.b_state == "dead":
            return
        crit = False
        if self.b_state == "stagger" and self.b_crit_ready:
            dmg = int(dmg * 1.55)
            self.b_crit_ready = False
            crit = True
        self.b_hp = max(0, self.b_hp - dmg)
        self.b_flash = 0.16
        self.hits_landed += 1
        self.shake = max(self.shake, 0.42 if (heavy or crit) else 0.22)
        self.hitstop = 0.055 if (heavy or crit) else 0.025
        safe_sfx("bonk", 0.95 if (heavy or crit) else 0.8)

        col = 0xffdf48 if crit else (0x52f2ff if heavy else 0x80ff88)
        self.spawn_fx(self.bx, 1.4, self.bz, col, 12 if heavy else 7, 4.2, 0.16, 0.42)
        lbl = ("CRIT BONK! -" if crit else ("BONK! -" if heavy else "-")) + str(dmg)
        self.add_popup(lbl, 160 + (rnd(28) - 14), 86, col, 0.8)

        if self.b_hp <= 0:
            self.spawn_fx(self.bx, 1.3, self.bz, 0xffdf48, 20, 5.5, 0.2, 0.85)
            self.spawn_ring(self.bx, self.bz, 0.5, 5.0, 0xffdf48, 0.55)
            self.finish(True)
            return

        if self.b_phase == 1 and self.b_hp <= SOULS_B_HP * 0.5:
            self.b_phase = 2
            self.b_state = "phase2"
            self.b_state_t = 0.0
            self.b_state_len = 0.92
            self.b_poise = 0.0
            self.shake = 0.5
            self.show_banner("PHASE 2: FULL DAD MODE!", 0xff8838, 1.7)
            self.spawn_ring(self.bx, self.bz, 0.4, 5.2, 0xff8838, 0.5)
            safe_sfx("stagger", 0.9)
            return

        if self.b_state not in ("stagger", "phase2"):
            self.b_poise += poise_dmg
            if self.b_poise >= SOULS_B_POISE:
                self.b_poise = 0.0
                self.b_state = "stagger"
                self.b_state_t = 0.0
                self.b_state_len = 1.65
                self.b_crit_ready = True
                self.show_banner("DAD STAGGERED! HEAVY BONK!", 0x52f2ff, 1.4)
                self.spawn_fx(self.bx, 2.0, self.bz, 0xffdf48, 12, 3.8, 0.14, 0.6)
                safe_sfx("stagger", 0.9)

    def try_hit_player(self, dmg, hit_id, msg):
        if self.done or self.b_last_hit_id == hit_id:
            return
        if self.p_iframe > 0.0:
            if not self.p_dodge_rewarded:
                self.p_dodge_rewarded = True
                self.perfect_dodges += 1
                self.p_stam = min(SOULS_P_STAM, self.p_stam + 26.0)
                safe_sfx("dodge", 0.82)
                self.add_popup("NICE ROLL! +150", 160, 148, 0x62f29c, 0.85)
                self.spawn_fx(self.px, 0.7, self.pz, 0x62f29c, 8, 3.2, 0.12, 0.35)
            return

        self.b_last_hit_id = hit_id
        self.p_hp = max(0, self.p_hp - dmg)
        self.hurt_flash = 0.32
        self.shake = 0.48
        self.hitstop = 0.045
        safe_sfx("hurt", 0.92)
        self.add_popup(msg + " -" + str(dmg), 160, 128, 0xff5262, 0.9)
        self.spawn_fx(self.px, 1.0, self.pz, 0xff5262, 10, 3.8, 0.14, 0.45)

        fx, fz, _ = self.vec_to_boss()
        self.p_roll_dx, self.p_roll_dz = -fx, -fz
        self.p_state = "hurt"
        self.p_state_t = 0.0
        self.p_state_len = 0.34
        self.p_iframe = 0.42
        if self.p_hp <= 0:
            self.finish(False)

    def update_player(self, d):
        fx, fz, _ = self.vec_to_boss()
        rx, rz = -fz, fx

        q_now = key("q")
        r_now = key("r")
        sh_now = key("shift")
        e_now = key("e")
        q_p = q_now and not self.prev_q
        r_p = r_now and not self.prev_r
        sh_p = sh_now and not self.prev_shift
        e_p = e_now and not self.prev_e
        self.prev_q, self.prev_r, self.prev_shift, self.prev_e = q_now, r_now, sh_now, e_now

        in_r = (1.0 if (key("d") or key("right")) else 0.0) - (1.0 if (key("a") or key("left")) else 0.0)
        in_f = (1.0 if (key("w") or key("up")) else 0.0) - (1.0 if (key("s") or key("down")) else 0.0)
        mv_x = fx * in_f + rx * in_r
        mv_z = fz * in_f + rz * in_r
        mv_len = math.sqrt(mv_x * mv_x + mv_z * mv_z)
        if mv_len > 0.001:
            mv_x /= mv_len
            mv_z /= mv_len

        roll_p = btnp(4) or sh_p
        light_p = mouse_btnp(0) or keyp("z") or keyp("j")
        heavy_p = mouse_btnp(1) or btnp(5) or e_p
        sip_p = q_p or r_p

        self.p_iframe = max(0.0, self.p_iframe - d)
        if self.p_stam_delay > 0.0:
            self.p_stam_delay -= d
        elif self.p_state == "idle":
            self.p_stam = min(SOULS_P_STAM, self.p_stam + 34.0 * d)

        if self.p_state == "idle":
            if roll_p and self.p_stam >= 20.0:
                self.p_stam = max(0.0, self.p_stam - 24.0)
                self.p_stam_delay = 0.42
                self.p_state = "roll"
                self.p_state_t = 0.0
                self.p_state_len = 0.40
                self.p_iframe = 0.30
                self.p_dodge_rewarded = False
                if mv_len > 0.01:
                    self.p_roll_dx, self.p_roll_dz = mv_x, mv_z
                else:
                    self.p_roll_dx, self.p_roll_dz = rx, rz
                self.p_yaw = math.degrees(math.atan2(self.p_roll_dx, -self.p_roll_dz))
                safe_sfx("roll", 0.72)
                self.spawn_fx(self.px, 0.15, self.pz, 0xc8d8a8, 5, 2.2, 0.12, 0.3)
            elif heavy_p and self.p_stam >= 26.0:
                self.p_stam = max(0.0, self.p_stam - 32.0)
                self.p_stam_delay = 0.62
                self.p_state = "heavy"
                self.p_state_t = 0.0
                self.p_state_len = 0.64
                self.p_hit_done = False
                safe_sfx("heavy", 0.85)
            elif light_p and self.p_stam >= 12.0:
                self.p_stam = max(0.0, self.p_stam - 15.0)
                self.p_stam_delay = 0.42
                self.p_state = "light"
                self.p_state_t = 0.0
                self.p_state_len = 0.36
                self.p_combo = 1 - self.p_combo
                self.p_hit_done = False
                safe_sfx("whoosh", 0.78)
            elif sip_p and self.p_juice > 0 and self.p_hp < SOULS_P_HP:
                self.p_juice -= 1
                self.p_state = "sip"
                self.p_state_t = 0.0
                self.p_state_len = 0.48
                self.p_hit_done = False
                safe_sfx("dodge", 0.7)

        self.p_moving = False
        if self.p_state == "idle":
            spd = 5.2
            if mv_len > 0.01:
                self.px += mv_x * spd * d
                self.pz += mv_z * spd * d
                self.p_walk_t += d * 8.5
                self.p_moving = True
            tyaw = math.degrees(math.atan2(fx, -fz))
            self.p_yaw = lerp_angle(self.p_yaw, tyaw, min(1.0, d * 14.0))
        elif self.p_state == "roll":
            self.p_state_t += d
            prog = self.p_state_t / self.p_state_len
            r_spd = 9.8 if prog < 0.72 else 4.2
            self.px += self.p_roll_dx * r_spd * d
            self.pz += self.p_roll_dz * r_spd * d
            if self.p_state_t >= self.p_state_len:
                self.p_state = "idle"
        elif self.p_state == "light":
            self.p_state_t += d
            tyaw = math.degrees(math.atan2(fx, -fz))
            self.p_yaw = lerp_angle(self.p_yaw, tyaw, min(1.0, d * 18.0))
            if self.p_state_t < 0.14:
                self.px += fx * 2.2 * d
                self.pz += fz * 2.2 * d
            if not self.p_hit_done and self.p_state_t >= 0.13:
                self.p_hit_done = True
                _, _, nd = self.vec_to_boss()
                if nd <= 3.15:
                    self.damage_boss(18, 17.0, False)
            if self.p_state_t >= self.p_state_len:
                self.p_state = "idle"
        elif self.p_state == "heavy":
            self.p_state_t += d
            tyaw = math.degrees(math.atan2(fx, -fz))
            self.p_yaw = lerp_angle(self.p_yaw, tyaw, min(1.0, d * 14.0))
            if 0.18 < self.p_state_t < 0.36:
                self.px += fx * 3.8 * d
                self.pz += fz * 3.8 * d
            if not self.p_hit_done and self.p_state_t >= 0.33:
                self.p_hit_done = True
                _, _, nd = self.vec_to_boss()
                if nd <= 3.55:
                    self.damage_boss(42, 44.0, True)
            if self.p_state_t >= self.p_state_len:
                self.p_state = "idle"
        elif self.p_state == "sip":
            self.p_state_t += d
            if not self.p_hit_done and self.p_state_t >= 0.24:
                self.p_hit_done = True
                heal = min(40, SOULS_P_HP - self.p_hp)
                self.p_hp += heal
                self.add_popup("JUICE! +" + str(heal), 160, 145, 0x62f29c, 0.9)
                self.spawn_fx(self.px, 1.0, self.pz, 0x62f29c, 8, 3.0, 0.12, 0.45)
            if self.p_state_t >= self.p_state_len:
                self.p_state = "idle"
        elif self.p_state == "hurt":
            self.p_state_t += d
            fac = 1.0 - self.p_state_t / self.p_state_len
            self.px += self.p_roll_dx * 5.2 * fac * d
            self.pz += self.p_roll_dz * 5.2 * fac * d
            if self.p_state_t >= self.p_state_len:
                self.p_state = "idle"

        self.px, self.pz = self.clamp_arena(self.px, self.pz, 0.7)
        if self.p_state != "roll":
            dx = self.px - self.bx
            dz = self.pz - self.bz
            dd = math.sqrt(dx * dx + dz * dz)
            if 0.001 < dd < 1.25:
                push = (1.25 - dd) / dd
                self.px, self.pz = self.clamp_arena(self.px + dx * push, self.pz + dz * push, 0.7)

    def start_boss_attack(self, atk):
        p2 = (self.b_phase == 2)
        self.b_atk = atk
        self.b_state = "windup"
        self.b_state_t = 0.0
        self.b_swipe_idx = 0
        safe_sfx("telegraph", 0.82)
        if atk == "bear_hug":
            self.b_state_len = 0.62 if p2 else 0.76
            self.show_banner("BEAR HUG!", 0xff6b48, 0.85)
        elif atk == "tickle_flurry":
            self.b_state_len = 0.50 if p2 else 0.62
            self.show_banner("TICKLE FURY!", 0xffdf48, 0.85)
        else:
            self.b_state_len = 0.72 if p2 else 0.86
            self.show_banner("BIG HUG SLAM!", 0xff4878, 0.9)

    def update_boss(self, d):
        if self.b_state == "dead":
            self.b_state_t += d
            return
        self.b_flash = max(0.0, self.b_flash - d)
        dx = self.px - self.bx
        dz = self.pz - self.bz
        dd = math.sqrt(dx * dx + dz * dz)
        ux = dx / dd if dd > 0.001 else 0.0
        uz = dz / dd if dd > 0.001 else 1.0
        tyaw = math.degrees(math.atan2(ux, -uz))
        p2 = (self.b_phase == 2)

        if self.b_state == "phase2":
            self.b_state_t += d
            self.b_yaw = lerp_angle(self.b_yaw, tyaw, min(1.0, d * 8.0))
            if self.b_state_t >= self.b_state_len:
                self.b_state = "stalk"
                self.b_atk_cd = 0.45
            return

        if self.b_state == "stagger":
            self.b_state_t += d
            if self.b_state_t >= self.b_state_len:
                self.b_state = "stalk"
                self.b_atk_cd = 0.55
                self.b_crit_ready = False
            return

        if self.b_state == "stalk":
            self.b_yaw = lerp_angle(self.b_yaw, tyaw, min(1.0, d * 7.0))
            self.b_atk_cd -= d
            self.b_strafe_t -= d
            if self.b_strafe_t <= 0.0:
                self.b_strafe_t = 1.1 + rnd(1.0)
                self.b_strafe_dir = -self.b_strafe_dir
            spd = 3.55 if p2 else 2.85
            if dd > 2.8:
                self.bx += ux * spd * d
                self.bz += uz * spd * d
                self.b_walk_t += d * (7.2 if p2 else 5.8)
            else:
                self.bx += (-uz * self.b_strafe_dir) * (spd * 0.55) * d
                self.bz += (ux * self.b_strafe_dir) * (spd * 0.55) * d
                self.b_walk_t += d * 4.5
            self.bx, self.bz = self.clamp_arena(self.bx, self.bz, 1.0)
            if self.b_atk_cd <= 0.0 and dd < 9.5:
                choices = ["tickle_flurry", "patio_slam", "bear_hug"] if dd < 4.0 else (["bear_hug", "patio_slam", "tickle_flurry"] if dd < 7.2 else ["bear_hug", "bear_hug", "patio_slam"])
                atk = choices[int(rnd(len(choices))) % len(choices)]
                if atk == self.b_last_atk and rnd(1.0) < 0.65:
                    atk = choices[(choices.index(atk) + 1) % len(choices)]
                self.b_last_atk = atk
                self.start_boss_attack(atk)

        elif self.b_state == "windup":
            self.b_state_t += d
            if self.b_state_t < self.b_state_len * 0.72:
                self.b_yaw = lerp_angle(self.b_yaw, tyaw, min(1.0, d * 10.0))
                self.b_lunge_dx, self.b_lunge_dz = ux, uz
            if self.b_state_t >= self.b_state_len:
                self.b_state = "active"
                self.b_state_t = 0.0
                self.b_hit_id += 1
                if self.b_atk == "bear_hug":
                    self.b_state_len = 0.36
                    safe_sfx("whoosh", 0.85)
                elif self.b_atk == "tickle_flurry":
                    self.b_state_len = 0.88 if p2 else 0.64
                    self.b_swipe_idx = 0
                    safe_sfx("whoosh", 0.8)
                else:
                    self.b_state_len = 0.24
                    self.shake = max(self.shake, 0.35)
                    self.spawn_ring(self.bx, self.bz, 0.6, 3.65, 0xff8040, 0.35)
                    self.spawn_fx(self.bx, 0.25, self.bz, 0xffe060, 12, 4.5, 0.16, 0.45)
                    safe_sfx("heavy", 0.92)

        elif self.b_state == "active":
            self.b_state_t += d
            if self.b_atk == "bear_hug":
                l_spd = 13.5 if p2 else 11.5
                self.bx, self.bz = self.clamp_arena(self.bx + self.b_lunge_dx * l_spd * d, self.bz + self.b_lunge_dz * l_spd * d, 1.0)
                hx = self.bx + self.b_lunge_dx * 0.9
                hz = self.bz + self.b_lunge_dz * 0.9
                if dist2d(self.px, self.pz, hx, hz) < 1.65:
                    self.try_hit_player(28, self.b_hit_id, "BEAR HUGGED!")
            elif self.b_atk == "tickle_flurry":
                n_sw = 3 if p2 else 2
                slen = self.b_state_len / n_sw
                idx = min(n_sw - 1, int(self.b_state_t / slen))
                if idx != self.b_swipe_idx:
                    self.b_swipe_idx = idx
                    self.b_hit_id += 1
                    self.b_lunge_dx, self.b_lunge_dz = ux, uz
                    self.b_yaw = tyaw
                    safe_sfx("whoosh", 0.78)
                if (self.b_state_t - idx * slen) < slen * 0.55:
                    sp = 5.2 if p2 else 4.2
                    self.bx, self.bz = self.clamp_arena(self.bx + self.b_lunge_dx * sp * d, self.bz + self.b_lunge_dz * sp * d, 1.0)
                    hx = self.bx + self.b_lunge_dx * 1.15
                    hz = self.bz + self.b_lunge_dz * 1.15
                    if dist2d(self.px, self.pz, hx, hz) < 1.75:
                        self.try_hit_player(20, self.b_hit_id, "TICKLED!")
            elif self.b_atk == "patio_slam":
                if self.b_state_t < 0.16 and dd < 3.65:
                    self.try_hit_player(32, self.b_hit_id, "PATIO SLAM!")

            if self.b_state_t >= self.b_state_len:
                self.b_state = "recover"
                self.b_state_t = 0.0
                if self.b_atk == "patio_slam":
                    self.b_state_len = 0.72 if p2 else 0.88
                elif self.b_atk == "bear_hug":
                    self.b_state_len = 0.58 if p2 else 0.74
                else:
                    self.b_state_len = 0.52 if p2 else 0.66

        elif self.b_state == "recover":
            self.b_state_t += d
            if self.b_state_t >= self.b_state_len:
                self.b_state = "stalk"
                self.b_atk_cd = (0.55 + rnd(0.45)) if p2 else (0.85 + rnd(0.55))

    def update(self, d, preview=False):
        self.shake = max(0.0, self.shake - d * 2.3)
        self.hurt_flash = max(0.0, self.hurt_flash - d)
        if self.banner_t > 0.0:
            self.banner_t = max(0.0, self.banner_t - d)
        self.b_hp_disp = lerp(self.b_hp_disp, float(self.b_hp), min(1.0, d * 4.5))
        self.p_hp_disp = lerp(self.p_hp_disp, float(self.p_hp), min(1.0, d * 6.0))

        # Update particles & rings
        self.fx = [p for p in self.fx if self._step_fx(p, d)]
        self.rings = [r for r in self.rings if self._step_ring(r, d)]
        self.popups = [p for p in self.popups if self._step_pop(p, d)]

        if preview:
            ang = 0.55 + math.sin(t() * 0.45) * 0.35
            self.cx = math.sin(ang) * 11.0
            self.cy = 3.2
            self.cz = math.cos(ang) * 11.0 + 1.2
            self.tx, self.ty, self.tz = 0.0, 1.25, 0.8
            return

        if self.done:
            return
        if self.hitstop > 0.0:
            self.hitstop -= d
            self._update_cam(d)
            return

        self.elapsed += d
        if self.elapsed >= SOULS_TIME_LIMIT:
            self.finish(False)
            return

        self.update_player(d)
        self.update_boss(d)
        self._update_cam(d)

    def _step_fx(self, p, d):
        p[8] += d
        if p[8] >= p[9]:
            return False
        p[0] += p[3] * d
        p[1] += p[4] * d
        p[2] += p[5] * d
        p[4] -= 11.0 * d
        if p[1] < 0.06:
            p[1] = 0.06
            p[4] *= -0.25
        return True

    def _step_ring(self, r, d):
        r[5] += d
        return r[5] < r[6]

    def _step_pop(self, p, d):
        p[4] += d
        p[2] -= d * 24.0
        return p[4] < p[5]

    def _update_cam(self, d):
        fx, fz, dd = self.vec_to_boss()
        rx, rz = -fz, fx
        back = clamp(4.6 + dd * 0.08, 4.4, 5.8)
        dcx, dcz = self.clamp_arena(self.px - fx * back + rx * 0.75, self.pz - fz * back + rz * 0.75, -1.2)
        dcy = 2.75 + dd * 0.05
        dtx = self.px * 0.36 + self.bx * 0.64
        dtz = self.pz * 0.36 + self.bz * 0.64
        k = min(1.0, d * 8.5)
        self.cx = lerp(self.cx, dcx, k)
        self.cy = lerp(self.cy, dcy, k)
        self.cz = lerp(self.cz, dcz, k)
        self.tx = lerp(self.tx, dtx, k)
        self.ty = lerp(self.ty, 1.28, k)
        self.tz = lerp(self.tz, dtz, k)

    def draw_scene(self):
        shx = (rnd(2.0) - 1.0) * self.shake * 0.25 if self.shake > 0.01 else 0.0
        shy = (rnd(2.0) - 1.0) * self.shake * 0.20 if self.shake > 0.01 else 0.0
        cam(self.cx + shx, self.cy + shy, self.cz, self.tx + shx * 0.4, self.ty + shy * 0.4, self.tz, 60)

        # Arena
        cls(0x6eb8e8)
        fog(0x88c8ec, 20.0, 48.0)
        light(-0.35, -1.0, -0.45, 0.48)
        plane(0, 0, 0, 42, 42, 0x4ca648, tex=False)
        for i in range(-5, 6):
            if i % 2 == 0:
                cube(i * 2.2, 0.01, 0, 1.1, 0.02, 23.0, 0x56b650)
        cyl(0, 0.0, 0, 2.6, 0.03, 0x62be58)

        n_seg = 16
        for i in range(n_seg):
            a0 = (i / float(n_seg)) * 6.283185
            a1 = ((i + 1) / float(n_seg)) * 6.283185
            am = (a0 + a1) * 0.5
            fx = math.sin(am) * (SOULS_ARENA_R + 0.35)
            fz = math.cos(am) * (SOULS_ARENA_R + 0.35)
            seg_w = 2.0 * (SOULS_ARENA_R + 0.35) * math.sin(3.14159 / n_seg) + 0.22
            cube(fx, 1.05, fz, seg_w, 2.1, 0.18, 0x9c6a3e if i % 2 == 0 else 0x8e5f36, ry=-math.degrees(am))
            cube(math.sin(a0) * (SOULS_ARENA_R + 0.32), 1.18, math.cos(a0) * (SOULS_ARENA_R + 0.32), 0.28, 2.36, 0.28, 0x6b4424)

        # House + patio + grill + trees
        cube(0, 3.6, -16.0, 18.0, 7.2, 5.0, 0xe2d4b8)
        cube(0, 7.6, -16.0, 19.2, 1.4, 6.2, 0x6c4a3a)
        cube(0, 2.2, -13.45, 3.6, 3.0, 0.15, 0x8cc8e8)
        cube(0, 0.35, -12.6, 9.0, 0.7, 2.8, 0x8a5832)
        cyl(-3.0, 0.7, -12.2, 0.55, 0.9, 0x22262e)
        sphere(-3.0, 1.62, -12.2, 0.55, 0x2d323c)
        cyl(10.2, 0.02, -5.2, 1.55, 0.38, 0x2ea2e8)
        cyl(10.2, 0.05, -5.2, 1.38, 0.30, 0x70d8ff)
        for tx, tz, th, col in [(-13.8, -8.0, 4.4, 0x2e7d34), (14.0, -7.5, 4.6, 0x2b7632), (-9.5, 13.5, 3.9, 0x308236), (9.2, 13.8, 4.2, 0x2b7632)]:
            cyl(tx, 0.0, tz, 0.38, th * 0.52, 0x6b4528)
            sphere(tx, th * 0.68, tz, 1.75, col)

        self._draw_player()
        self._draw_boss()
        for p in self.fx:
            s = p[7] * (1.0 - p[8] / p[9])
            if s > 0.02:
                cube(p[0], p[1], p[2], s, s, s, p[6], ry=p[8] * 240.0)
        for r in self.rings:
            prog = r[5] / r[6]
            rad = lerp(r[2], r[3], prog)
            for i in range(14):
                a = (i / 14.0) * 6.283185
                cube(r[0] + math.cos(a) * rad, 0.10, r[1] + math.sin(a) * rad, 0.34 * (1.0 - prog * 0.5), 0.12, 0.18, r[4], ry=-math.degrees(a))

    def _draw_player(self):
        ox, oy, oz, yw = self.px, self.py, self.pz, self.p_yaw
        now = t()
        bob = math.sin(self.p_walk_t) * 0.05 if self.p_moving else math.sin(now * 3.0) * 0.02
        cyl(ox, 0.02, oz, 0.42, 0.02, 0x2d6b2a)
        if self.p_state == "roll":
            prog = self.p_state_t / self.p_state_len
            oy += math.sin(prog * 3.14159) * 0.45
            cube(ox, oy + 0.52, oz, 0.62, 0.56, 0.62, 0x80ffbe if self.p_iframe > 0.0 else 0xf2b028, rx=-prog * 360.0, ry=yw)
            lsphere(ox, oy + 0.62, oz, yw, 0.0, 0.18, 0.22, 0.34, 0x7c4a24)
            return

        leg_sw = math.sin(self.p_walk_t) * 0.16 if self.p_moving else 0.0
        for side in (-1, 1):
            sw = leg_sw * side
            lcube(ox, oy, oz, yw, side * 0.14, 0.22, sw, 0.17, 0.42, 0.18, 0x3058a8)
            lcube(ox, oy, oz, yw, side * 0.14, 0.07, sw - 0.04, 0.19, 0.14, 0.26, 0xee4438)

        shirt = 0xff6262 if self.p_state == "hurt" else 0xf4b628
        lcube(ox, oy, oz, yw, 0.0, 0.72 + bob, 0.0, 0.46, 0.52, 0.30, shirt)
        # Iconic ant hill backpack
        lcube(ox, oy, oz, yw, 0.0, 0.60 + bob, 0.36, 0.62, 0.24, 0.44, 0x7d4c26)
        lcube(ox, oy, oz, yw, 0.0, 0.80 + bob, 0.36, 0.46, 0.22, 0.34, 0x8f592e)
        lcube(ox, oy, oz, yw, 0.0, 0.97 + bob, 0.36, 0.28, 0.18, 0.22, 0x6a3d1c)
        for ai in range(4):
            ang = now * (3.2 + ai * 0.6) + ai * 1.5
            lcube(ox, oy, oz, yw, math.cos(ang) * 0.24, 0.68 + bob + math.sin(ang * 1.5) * 0.20, 0.38 + math.sin(ang) * 0.14, 0.06, 0.05, 0.06, 0x161210)
        # Head + red cap
        lcube(ox, oy, oz, yw, 0.0, 1.18 + bob, 0.0, 0.38, 0.38, 0.38, 0xf2c29b)
        lcube(ox, oy, oz, yw, 0.0, 1.34 + bob, 0.02, 0.41, 0.14, 0.42, 0xd83232)
        lcube(ox, oy, oz, yw, -0.30, 0.72 + bob, -0.05, 0.14, 0.40, 0.14, 0xf2c29b)

        # Pool noodle swing
        noodle_col = 0x26e8ff
        swing_ang, pitch_ang = -25.0, 18.0
        if self.p_state == "light":
            p = self.p_state_t / self.p_state_len
            swing_ang = lerp(75.0, -105.0, clamp(p * 1.45, 0.0, 1.0)) if self.p_combo == 0 else lerp(-105.0, 75.0, clamp(p * 1.45, 0.0, 1.0))
            pitch_ang = 85.0
        elif self.p_state == "heavy":
            p = self.p_state_t / self.p_state_len
            swing_ang = 0.0
            if p < 0.42:
                pitch_ang = lerp(15.0, -45.0, p / 0.42)
            elif p < 0.65:
                pitch_ang = lerp(-45.0, 108.0, (p - 0.42) / 0.23)
                noodle_col = 0xffe448
            else:
                pitch_ang = lerp(108.0, 20.0, (p - 0.65) / 0.35)

        rax, ray, raz = local_to_world(ox, oy, oz, yw, 0.30, 0.78 + bob, -0.12)
        cube(rax, ray, raz, 0.14, 0.36, 0.14, 0xf2c29b, ry=yw)
        syr = math.radians(yw + swing_ang)
        spr = math.radians(pitch_ang)
        nfx, nfz = math.sin(syr) * math.sin(spr), -math.cos(syr) * math.sin(spr)
        dy = math.cos(spr)
        sw_on = self.p_state in ("light", "heavy")
        for seg in range(6):
            ds = 0.18 + seg * 0.24
            bend = 0.032 * seg * seg if sw_on else 0.01 * seg
            cube(rax + nfx * ds, ray + dy * ds - bend, raz + nfz * ds, 0.16, 0.30, 0.16, 0x90ffff if (seg == 5 and sw_on) else noodle_col, rx=pitch_ang, ry=yw + swing_ang)

    def _draw_boss(self):
        ox, oy, oz, yw = self.bx, self.by, self.bz, self.b_yaw
        now = t()
        hit_f = self.b_flash > 0.0
        p2 = (self.b_phase == 2)

        if self.b_state == "dead":
            cyl(ox, 0.02, oz, 1.1, 0.02, 0x2d6b2a)
            cube(ox, 0.32, oz, 1.0, 0.55, 1.6, 0x2e6f9e, ry=yw)
            return

        cyl(ox, 0.02, oz, 0.88, 0.02, 0x2d6b2a)
        if self.b_state == "windup":
            pulse = 0.5 + 0.5 * math.sin(now * 28.0)
            if self.b_atk == "patio_slam":
                col = 0xff4048 if pulse > 0.5 else 0xffa838
                for i in range(14):
                    a = (i / 14.0) * 6.283185 + now * 1.4
                    cube(ox + math.cos(a) * 3.65, 0.06, oz + math.sin(a) * 3.65, 0.45, 0.06, 0.16, col, ry=-math.degrees(a))
            elif self.b_atk == "bear_hug":
                col = 0xff5238 if pulse > 0.5 else 0xffc838
                for k in range(1, 5):
                    cube(ox + self.b_lunge_dx * (k * 1.15), 0.05, oz + self.b_lunge_dz * (k * 1.15), 1.35, 0.05, 0.35, col, ry=yw)

        bob = math.sin(self.b_walk_t) * 0.07 if self.b_state == "stalk" else math.sin(now * 3.5) * 0.03
        kneel, tilt = 0.0, 0.0
        if self.b_state == "stagger":
            kneel, tilt = -0.45, 22.0
        elif self.b_state == "recover":
            kneel, tilt = -0.18, 14.0
        elif self.b_state == "windup" and self.b_atk == "patio_slam":
            oy += math.sin((self.b_state_t / max(0.01, self.b_state_len)) * 3.14159) * 1.15

        leg_sw = math.sin(self.b_walk_t) * 0.24 if self.b_state == "stalk" else 0.0
        for side in (-1, 1):
            sw = leg_sw * side
            lcube(ox, oy, oz, yw, side * 0.28, 0.11, sw - 0.08, 0.28, 0.22, 0.46, 0xeeeeee)
            lcube(ox, oy, oz, yw, side * 0.28, 0.40, sw, 0.22, 0.36, 0.22, 0xf2c29b)
            lcube(ox, oy, oz, yw, side * 0.28, 0.80 + kneel * 0.5, sw * 0.5, 0.34, 0.48, 0.36, 0xffffff if hit_f else 0xc8ae82)

        polo = 0xffffff if hit_f else (0xd84638 if p2 else 0x2c74a8)
        skin = 0xffffff if hit_f else 0xf2c098
        ty = 1.42 + bob + kneel
        lcube(ox, oy, oz, yw, 0.0, ty, 0.0, 0.94, 0.92, 0.58, polo, rx=tilt)
        lcube(ox, oy, oz, yw, 0.0, ty + 0.08, 0.0, 0.96, 0.14, 0.60, 0xffe060 if p2 else 0x4ca0d8, rx=tilt)

        # Head + short brown hair + glasses
        hy = 2.18 + bob + kneel
        lcube(ox, oy, oz, yw, 0.0, hy, 0.0, 0.56, 0.56, 0.54, skin)
        lcube(ox, oy, oz, yw, 0.0, hy + 0.26, 0.01, 0.60, 0.17, 0.58, 0x5c3820)
        lcube(ox, oy, oz, yw, 0.0, hy + 0.06, 0.24, 0.58, 0.34, 0.12, 0x5c3820)
        glint = (self.b_state == "windup") or p2
        lens = 0xfff078 if (glint and int(now * 16) % 2 == 0) else 0xc8f4ff
        for side in (-1, 1):
            lcube(ox, oy, oz, yw, side * 0.14, hy + 0.03, -0.29, 0.21, 0.15, 0.05, 0x181a20)
            lcube(ox, oy, oz, yw, side * 0.14, hy + 0.03, -0.31, 0.15, 0.09, 0.04, lens)
        lcube(ox, oy, oz, yw, 0.0, hy - 0.12, -0.28, 0.24, 0.07, 0.05, 0x5c3820)

        # Arms
        for side in (-1, 1):
            ax, ay, az, arx, arz = side * 0.62, 1.48 + bob + kneel, -0.05, 0.0, 0.0
            hcol = skin
            if self.b_state == "windup":
                if self.b_atk == "bear_hug":
                    ax, ay, az, arz, hcol = side * 1.05, 1.62 + bob, -0.18, side * 78.0, 0xff7048
                elif self.b_atk == "tickle_flurry":
                    ax, ay, az, arx, hcol = side * 0.68, 2.12 + math.sin(now * 38.0 + side) * 0.16, -0.42, -125.0, 0xffe048
                else:
                    ax, ay, az, arx, hcol = side * 0.56, 2.38 + bob, -0.10, -165.0, 0xff4878
            elif self.b_state == "active":
                if self.b_atk == "bear_hug":
                    ax, ay, az, arx, hcol = side * 0.42, 1.46, -0.78, -88.0, 0xff5238
                elif self.b_atk == "tickle_flurry":
                    ax, ay, az, arx, hcol = side * 0.52, 1.42, -0.70 - math.sin(now * 26.0 + side * 3.14) * 0.22, -85.0, 0xffe048
                else:
                    ax, ay, az, arx, hcol = side * 0.62, 0.85, -0.48, -35.0, 0xff4878
            lcube(ox, oy, oz, yw, ax, ay, az, 0.24, 0.66, 0.24, polo if ay > 1.7 else skin, rx=arx, rz=arz)
            lsphere(ox, oy, oz, yw, ax, ay - 0.16, az - 0.18, 0.17, hcol)

    def draw_hud(self):
        if self.hurt_flash > 0.0:
            rect(0, 0, 320, 6, 0xddff3244)
            rect(0, 234, 320, 6, 0xddff3244)
            rect(0, 0, 6, 240, 0xddff3244)
            rect(314, 0, 6, 240, 0xddff3244)

        rect(6, 6, 118, 34, 0xb00a0e18)
        shadow_text("HP", 10, 9, 0xff626c, small=True)
        draw_bar(24, 9, 94, 7, self.p_hp, self.p_hp_disp, SOULS_P_HP, 0xd83242)
        shadow_text("ST", 10, 20, 0x62f29c, small=True)
        draw_bar(24, 20, 94, 6, self.p_stam, self.p_stam, SOULS_P_STAM, 0x38c868)
        shadow_text("JUICE(Q):" + str(self.p_juice), 10, 30, 0x52f2ff if self.p_juice > 0 else 0x6a7688, small=True)

        rect(236, 6, 78, 24, 0xb00a0e18)
        shadow_text("TIME " + fmt_time(self.elapsed) + "s", 242, 9, 0xffffff, small=True)
        shadow_text("ROLLS:" + str(self.perfect_dodges), 242, 19, 0x62f29c, small=True)

        if self.banner_t > 0.0:
            bw = min(280, len(self.banner_msg) * 7 + 22)
            bx = int(160 - bw * 0.5)
            rect(bx, 46, bw, 18, 0xc80e1018)
            rect(bx, 46, bw, 2, self.banner_col)
            center_text(self.banner_msg, 49, self.banner_col)

        bname = "DAD, LORD OF THE LAWN" if self.b_phase == 1 else "DAD, FULL PATIO FURY"
        shadow_text(bname, 26, 206, 0xffe8a8, small=True)
        draw_bar(26, 214, 268, 3, self.b_poise, self.b_poise, SOULS_B_POISE, 0x52f2ff, bg=0x88101420)
        draw_bar(26, 219, 268, 9, self.b_hp, self.b_hp_disp, SOULS_B_HP, 0xc8242e)
        center_text("LMB:LIGHT  RMB:HEAVY  SPACE:ROLL", 232, 0xa8bac8, small=True)

        for p in self.popups:
            shadow_text(p[0], int(p[1] - len(p[0]) * 3.5), int(p[2]), p[3])

    def draw(self, show_hud=True):
        self.draw_scene()
        if show_hud:
            self.draw_hud()


# ============================================================================
# ACT 2: NERF STREET FPS
# ============================================================================

NERF_EYE_Y = 1.50
NERF_MAG = 12
NERF_RELOAD = 0.92
NERF_FIRE_CD = 0.20
NERF_HP = 100
NERF_TIME_LIMIT = 90.0
NERF_SENS = 0.24
NERF_Z_MIN = -108.0
NERF_Z_MAX = 4.0
NERF_X_LIM = 6.6

NERF_NAMES = (
    "TIMMY", "KYLE", "BRAD", "ZACH", "CODY",
    "CHAD", "TYLER", "DYLAN", "MASON", "JAKE",
    "BRYCE", "LOGAN", "DEVON", "ETHAN", "CAPTAIN MAX"
)


def ray_aabb(ox, oy, oz, dx, dy, dz, x0, y0, z0, x1, y1, z1, max_t):
    tmin, tmax = 0.0, max_t
    for o, d, lo, hi in ((ox, dx, x0, x1), (oy, dy, y0, y1), (oz, dz, z0, z1)):
        if abs(d) < 1e-6:
            if o < lo or o > hi:
                return None
        else:
            inv = 1.0 / d
            t1, t2 = (lo - o) * inv, (hi - o) * inv
            if t1 > t2:
                t1, t2 = t2, t1
            if t1 > tmin:
                tmin = t1
            if t2 < tmax:
                tmax = t2
            if tmin > tmax:
                return None
    return tmin if tmin >= 0.0 else None


def ray_sphere(ox, oy, oz, dx, dy, dz, cx, cy, cz, rad, max_t):
    vx, vy, vz = ox - cx, oy - cy, oz - cz
    b = vx * dx + vy * dy + vz * dz
    c = vx * vx + vy * vy + vz * vz - rad * rad
    disc = b * b - c
    if disc < 0.0:
        return None
    sq = math.sqrt(disc)
    t1 = -b - sq
    if 0.0 <= t1 <= max_t:
        return t1
    t2 = -b + sq
    if 0.0 <= t2 <= max_t:
        return t2
    return None


def look_dir(yaw_deg, pitch_deg):
    yr = math.radians(yaw_deg)
    pr = math.radians(pitch_deg)
    cp = math.cos(pr)
    return math.sin(yr) * cp, math.sin(pr), -math.cos(yr) * cp


class NerfStage:
    def reset(self):
        self.done = False
        self.won = False
        self.score = 0
        self.elapsed = 0.0
        self.time_left = NERF_TIME_LIMIT
        self.px, self.py, self.pz = 0.0, 0.0, 1.5
        self.yaw = 0.0
        self.pitch = -1.5
        self.hp = NERF_HP
        self.ammo = NERF_MAG
        self.reload_t = 0.0
        self.fire_cd = 0.0
        self.equip_t = 0.40
        self.recoil = 0.0
        self.muzzle_t = 0.0
        self.walk_t = 0.0
        self.move_spd = 0.0
        self.hurt_flash = 0.0
        self.shake = 0.0

        self.shots = 0
        self.hits = 0
        self.kills = 0
        self.headshots = 0
        self.hs_streak = 0
        self.hitmarker_t = 0.0
        self.hitmarker_hs = False
        self.banner_msg = "SNATCHED DAD'S NERF GUN! CLICK HEADS!"
        self.banner_col = 0x52f2ff
        self.banner_t = 1.9

        self.tracers = []
        self.edarts = []
        self.fx = []
        self.popups = []
        self.killfeed = []
        self.prev_r = False

        self._build_street()
        mouse_lock(True)
        safe_sfx("reload", 0.85)

    def _build_street(self):
        self.covers = [
            {"kind": "car", "x": -3.1, "y": 0.0, "z": -14.0, "sx": 2.1, "sy": 1.42, "sz": 4.2, "col": 0xd83838},
            {"kind": "fence", "x": 3.8, "y": 0.0, "z": -19.5, "sx": 2.6, "sy": 1.25, "sz": 0.35, "col": 0xeae4d8},
            {"kind": "bins", "x": -4.6, "y": 0.0, "z": -25.0, "sx": 1.3, "sy": 1.15, "sz": 1.2, "col": 0x2c6eb8},
            {"kind": "car", "x": 2.8, "y": 0.0, "z": -29.0, "sx": 2.1, "sy": 1.45, "sz": 4.2, "col": 0x3884d8},
            {"kind": "crate", "x": -0.6, "y": 0.0, "z": -38.5, "sx": 1.7, "sy": 1.15, "sz": 1.5, "col": 0xb88244},
            {"kind": "car", "x": -3.5, "y": 0.0, "z": -45.0, "sx": 2.2, "sy": 1.52, "sz": 4.5, "col": 0x38a258},
            {"kind": "fence", "x": 4.1, "y": 0.0, "z": -49.5, "sx": 2.8, "sy": 1.28, "sz": 0.35, "col": 0xeae4d8},
            {"kind": "car", "x": 2.7, "y": 0.0, "z": -56.5, "sx": 2.1, "sy": 1.44, "sz": 4.3, "col": 0xe8b82e},
            {"kind": "car", "x": -0.4, "y": 0.0, "z": -66.5, "sx": 2.3, "sy": 1.55, "sz": 4.5, "col": 0x8a96a8},
            {"kind": "bins", "x": -4.7, "y": 0.0, "z": -71.5, "sx": 1.4, "sy": 1.15, "sz": 1.3, "col": 0x2d8a4e},
            {"kind": "crate", "x": 4.2, "y": 0.0, "z": -75.5, "sx": 1.7, "sy": 1.20, "sz": 1.6, "col": 0xb88244},
            {"kind": "car", "x": -3.1, "y": 0.0, "z": -82.5, "sx": 2.1, "sy": 1.46, "sz": 4.2, "col": 0xc84672},
            {"kind": "fence", "x": -3.4, "y": 0.0, "z": -92.0, "sx": 2.7, "sy": 1.25, "sz": 0.35, "col": 0xeae4d8},
            {"kind": "car", "x": 3.1, "y": 0.0, "z": -95.0, "sx": 2.2, "sy": 1.50, "sz": 4.4, "col": 0x3c5eb8},
            {"kind": "crate", "x": 0.0, "y": 0.0, "z": -102.0, "sx": 2.4, "sy": 1.18, "sz": 1.4, "col": 0xb88244},
        ]
        house_cols = (0xe8d8a8, 0xc2e2cc, 0xc4d8ee, 0xe8c4b8, 0xeee4d0, 0xd8cce8)
        roof_cols = (0x6e4838, 0x4a5260, 0x7c3e34, 0x525c4a)
        self.houses = []
        for i in range(7):
            hz = -8.0 - i * 16.0
            for side in (-1, 1):
                c_i = (i * 2 + (0 if side < 0 else 1)) % len(house_cols)
                r_i = (i + (0 if side < 0 else 2)) % len(roof_cols)
                self.houses.append((side * 12.2, hz, house_cols[c_i], roof_cols[r_i], side))

        # 12 Peeking Neighborhood Kids paced crisply for the 3-stage gauntlet!
        kid_specs = [
            (-3.0, -16.8,  1.65, 0.0, 0xe04848, 0xffd238, False),
            ( 3.8, -20.5,  0.00, 0.42, 0x3898e8, 0xff6238, False),
            (-4.5, -26.2,  1.45, 0.0, 0x42b862, 0x38d8ff, False),
            ( 2.8, -31.8, -1.60, 0.0, 0xe8882e, 0xe03868, False),
            (-0.6, -39.8,  0.00, 0.44, 0x8e52d8, 0xffe048, False),
            (-3.5, -47.8,  1.75, 0.0, 0x2ca8a8, 0xff5252, False),
            ( 4.1, -50.6, -1.55, 0.0, 0xd84688, 0x52f29c, False),
            ( 2.7, -59.2, -1.65, 0.0, 0x4878e0, 0xffa828, False),
            (-0.4, -69.4,  1.75, 0.0, 0xe05838, 0x58e0ff, False),
            ( 4.2, -76.9, -1.45, 0.0, 0xa852c8, 0xff6890, False),
            (-3.1, -85.2,  1.70, 0.0, 0xe04040, 0xffffff, False),
            ( 0.0, -103.5, 0.00, 0.46, 0xff2838, 0xffdf48, True),
        ]
        self.kids = []
        for i, sp in enumerate(kid_specs):
            hx, hz, pdx, pdy, scol, ccol, boss = sp
            self.kids.append({
                "id": i, "name": NERF_NAMES[i % len(NERF_NAMES)],
                "hx": hx, "hz": hz, "pdx": pdx, "pdy": pdy,
                "x": hx, "y": 0.0, "z": hz,
                "shirt": scol, "cap": ccol, "boss": boss,
                "hp": 150 if boss else 100, "alive": True, "fall_t": 0.0,
                "flash": 0.0, "peek": 0.0, "ai": "hide",
                "ai_t": 0.25 + rnd(0.85), "fired": False,
            })

    def accuracy(self):
        return int(round(self.hits * 100.0 / max(1, self.shots)))

    def hs_pct(self):
        return int(round(self.headshots * 100.0 / max(1, self.kills)))

    def compute_score(self, won):
        acc = (self.hits * 100.0 / self.shots) if self.shots > 0 else 0.0
        base = self.kills * 170 + self.headshots * 230 + int(acc * 9.0)
        if won:
            return base + 1500 + max(0, int(self.time_left * 34.0)) + self.hp * 8
        return base

    def finish(self, won):
        if self.done:
            return
        self.done = True
        self.won = won
        mouse_lock(False)
        self.score = self.compute_score(won)
        safe_sfx("victory" if won else "defeat", 0.85)

    def spawn_fx(self, x, y, z, col, count=8, spd=3.5, size=0.11, life=0.45):
        for _ in range(count):
            ang = rnd(6.283)
            up = 1.4 + rnd(spd)
            hr = 0.5 + rnd(spd)
            self.fx.append([
                x, y, z, math.cos(ang) * hr, up, math.sin(ang) * hr,
                col, size * (0.7 + rnd(0.6)), 0.0, life * (0.7 + rnd(0.5))
            ])

    def start_reload(self):
        if self.reload_t > 0.0 or self.ammo >= NERF_MAG:
            return
        self.reload_t = NERF_RELOAD
        safe_sfx("reload", 0.8)

    def fire_nerf(self):
        if self.equip_t > 0.0 or self.reload_t > 0.0 or self.fire_cd > 0.0:
            return
        if self.ammo <= 0:
            safe_sfx("empty", 0.7)
            self.start_reload()
            return

        self.ammo -= 1
        self.shots += 1
        self.fire_cd = NERF_FIRE_CD
        self.recoil = 1.0
        self.muzzle_t = 0.065
        safe_sfx("shoot", 0.85)

        spread = 0.0 if self.move_spd < 0.4 else 0.75
        dx, dy, dz = look_dir(self.yaw + (rnd(2.0) - 1.0) * spread, self.pitch + (rnd(2.0) - 1.0) * spread)
        ox, oy, oz = self.px, NERF_EYE_Y, self.pz
        best_cov = 95.0
        for cv in self.covers:
            hx, hz = cv["sx"] * 0.5, cv["sz"] * 0.5
            ht = ray_aabb(ox, oy, oz, dx, dy, dz, cv["x"] - hx, cv["y"], cv["z"] - hz, cv["x"] + hx, cv["y"] + cv["sy"], cv["z"] + hz, best_cov)
            if ht is not None and ht < best_cov:
                best_cov = ht
        if dy < -1e-4:
            gt = -oy / dy
            if 0.0 < gt < best_cov:
                best_cov = gt

        hit_kid, hit_hs, best_t = None, False, best_cov
        for k in self.kids:
            if not k["alive"]:
                continue
            kx, ky, kz = k["x"], k["y"], k["z"]
            sc = 1.12 if k["boss"] else 1.0
            ht = ray_sphere(ox, oy, oz, dx, dy, dz, kx, ky + 1.24 * sc, kz, 0.35 * sc, best_t)
            if ht is not None and ht < best_t:
                best_t, hit_kid, hit_hs = ht, k, True
                continue
            bt = ray_aabb(ox, oy, oz, dx, dy, dz, kx - 0.33 * sc, ky, kz - 0.33 * sc, kx + 0.33 * sc, ky + 1.02 * sc, kz + 0.33 * sc, best_t)
            if bt is not None and bt < best_t:
                best_t, hit_kid, hit_hs = bt, k, False

        ix, iy, iz = ox + dx * best_t, oy + dy * best_t, oz + dz * best_t
        yr = math.radians(self.yaw)
        mx, my, mz = ox + dx * 0.45 + math.cos(yr) * 0.22, oy + dy * 0.45 - 0.16, oz + dz * 0.45 + math.sin(yr) * 0.22
        self.tracers.append([mx, my, mz, ix, iy, iz, 0xff7818, 0.0, 0.10])

        if hit_kid is not None:
            self.hits += 1
            self.hitmarker_t = 0.20
            self.hitmarker_hs = hit_hs
            hit_kid["flash"] = 0.14
            if hit_hs:
                hit_kid["hp"] = 0
                self.headshots += 1
                self.hs_streak += 1
                safe_sfx("headshot", 0.95)
                self.spawn_fx(ix, iy, iz, 0xffdf48, 10, 4.4, 0.12, 0.5)
                msg = "HEADSHOT! x" + str(self.hs_streak) if self.hs_streak >= 2 else "HEADSHOT!"
                self.popups.append([msg, 160.0, 96.0, 0xffdf48, 0.0, 0.85])
            else:
                hit_kid["hp"] -= 55
                self.hs_streak = 0
                safe_sfx("bodyhit", 0.82)
                self.spawn_fx(ix, iy, iz, 0xff8828, 6, 3.0, 0.10, 0.35)
                self.popups.append(["TAG!", 160.0, 102.0, 0xffffff, 0.0, 0.55])

            if hit_kid["hp"] <= 0:
                hit_kid["alive"] = False
                self.kills += 1
                tag = "HS: " if hit_hs else "TAG: "
                self.killfeed.insert(0, [tag + hit_kid["name"], 0xffdf48 if hit_hs else 0x80e8ff, 3.2])
                if len(self.killfeed) > 4:
                    self.killfeed.pop()
                if self.kills >= len(self.kids):
                    self.finish(True)
        else:
            self.spawn_fx(ix, iy, iz, 0xff8c24, 4, 2.2, 0.08, 0.28)

        self.pitch = clamp(self.pitch + 0.9, -45.0, 45.0)
        if self.ammo == 0:
            self.start_reload()

    def _blocked(self, x, z, rad=0.45):
        if x < -NERF_X_LIM or x > NERF_X_LIM or z > NERF_Z_MAX or z < NERF_Z_MIN:
            return True
        for cv in self.covers:
            if abs(x - cv["x"]) < cv["sx"] * 0.5 + rad and abs(z - cv["z"]) < cv["sz"] * 0.5 + rad:
                return True
        return False

    def update(self, d):
        self.shake = max(0.0, self.shake - d * 2.5)
        self.hurt_flash = max(0.0, self.hurt_flash - d)
        self.hitmarker_t = max(0.0, self.hitmarker_t - d)
        if self.banner_t > 0.0:
            self.banner_t = max(0.0, self.banner_t - d)
        if self.done:
            return

        self.elapsed += d
        self.time_left = max(0.0, NERF_TIME_LIMIT - self.elapsed)
        if self.time_left <= 0.0:
            self.finish(False)
            return

        # Player
        self.fire_cd = max(0.0, self.fire_cd - d)
        self.equip_t = max(0.0, self.equip_t - d)
        self.recoil = max(0.0, self.recoil - d * 6.5)
        self.muzzle_t = max(0.0, self.muzzle_t - d)
        if self.reload_t > 0.0:
            self.reload_t -= d
            if self.reload_t <= 0.0:
                self.reload_t = 0.0
                self.ammo = NERF_MAG

        clicked = mouse_btnp(0)
        if clicked and not mouse_locked():
            mouse_lock(True)
            clicked = False
        if mouse_locked():
            self.yaw += mouse_dx() * NERF_SENS
            self.pitch = clamp(self.pitch - mouse_dy() * NERF_SENS, -45.0, 45.0)

        tspd = 105.0 * d
        if key("left"):
            self.yaw -= tspd
        if key("right"):
            self.yaw += tspd
        if key("up"):
            self.pitch = clamp(self.pitch + 70.0 * d, -45.0, 45.0)
        if key("down"):
            self.pitch = clamp(self.pitch - 70.0 * d, -45.0, 45.0)

        in_f = (1.0 if key("w") else 0.0) - (1.0 if key("s") else 0.0)
        in_r = (1.0 if key("d") else 0.0) - (1.0 if key("a") else 0.0)
        yr = math.radians(self.yaw)
        mx = math.sin(yr) * in_f + math.cos(yr) * in_r
        mz = -math.cos(yr) * in_f + math.sin(yr) * in_r
        ml = math.sqrt(mx * mx + mz * mz)
        if ml > 0.01:
            mx, mz = (mx / ml) * 7.2, (mz / ml) * 7.2
            self.move_spd = 7.2
            self.walk_t += d * 10.5
            if not self._blocked(self.px + mx * d, self.pz):
                self.px += mx * d
            if not self._blocked(self.px, self.pz + mz * d):
                self.pz += mz * d
        else:
            self.move_spd = 0.0

        r_now = key("r")
        if (r_now and not self.prev_r) or mouse_btnp(1):
            self.start_reload()
        self.prev_r = r_now

        if clicked or keyp("space") or btnp(4):
            self.fire_nerf()

        # Kids AI
        for k in self.kids:
            k["flash"] = max(0.0, k["flash"] - d)
            if not k["alive"]:
                k["fall_t"] = min(1.0, k["fall_t"] + d * 2.8)
                continue
            dd = dist2d(k["hx"], k["hz"], self.px, self.pz)
            if dd > 40.0:
                k["peek"] = max(0.0, k["peek"] - d * 2.0)
                k["x"] = k["hx"] + k["pdx"] * k["peek"]
                k["y"] = -0.50 * (1.0 - k["peek"]) if k["pdy"] > 0.0 else 0.0
                continue
            k["ai_t"] -= d
            if k["ai"] == "hide":
                k["peek"] = max(0.0, k["peek"] - d * 3.8)
                if k["ai_t"] <= 0.0:
                    k["ai"], k["ai_t"], k["fired"] = "out", 0.45, False
            elif k["ai"] == "out":
                k["peek"] = min(1.0, k["peek"] + d * 3.2)
                if k["peek"] >= 0.99 or k["ai_t"] <= 0.0:
                    k["peek"], k["ai"] = 1.0, "aim"
                    k["ai_t"] = (1.10 if k["boss"] else 1.45) + rnd(0.45)
            elif k["ai"] == "aim":
                if not k["fired"] and k["ai_t"] < 0.55 and dd < 34.0:
                    k["fired"] = True
                    sx, sy, sz = k["x"], k["y"] + 1.05, k["z"]
                    vx, vy, vz = self.px - sx, (NERF_EYE_Y - 0.25) - sy, self.pz - sz
                    vl = math.sqrt(vx * vx + vy * vy + vz * vz)
                    if vl > 0.5:
                        sp = 17.0 if k["boss"] else 14.0
                        dx = vx / vl + (rnd(2.0) - 1.0) * 0.045
                        dz = vz / vl + (rnd(2.0) - 1.0) * 0.045
                        self.edarts.append([sx, sy, sz, dx * sp, (vy / vl) * sp, dz * sp, 0.0])
                if k["ai_t"] <= 0.0:
                    k["ai"], k["ai_t"] = "in", 0.40
            elif k["ai"] == "in":
                k["peek"] = max(0.0, k["peek"] - d * 3.5)
                if k["peek"] <= 0.01 or k["ai_t"] <= 0.0:
                    k["peek"], k["ai"] = 0.0, "hide"
                    k["ai_t"] = (0.65 if k["boss"] else 0.95) + rnd(0.85)
            k["x"] = k["hx"] + k["pdx"] * k["peek"]
            k["y"] = -0.50 * (1.0 - k["peek"]) if k["pdy"] > 0.0 else 0.0
            k["z"] = k["hz"]

        # Projectiles & FX
        self.tracers = [tr for tr in self.tracers if self._step_tr(tr, d)]
        alive_ed = []
        for ed in self.edarts:
            ed[6] += d
            if ed[6] > 3.2:
                continue
            nx, ny, nz = ed[0] + ed[3] * d, ed[1] + ed[4] * d, ed[2] + ed[5] * d
            hit_c = False
            for cv in self.covers:
                if abs(nx - cv["x"]) < cv["sx"] * 0.5 and abs(nz - cv["z"]) < cv["sz"] * 0.5 and cv["y"] <= ny <= cv["y"] + cv["sy"]:
                    hit_c = True
                    break
            if hit_c or ny <= 0.05:
                continue
            if dist2d(nx, nz, self.px, self.pz) < 0.62 and 0.2 <= ny <= 1.9:
                self.hp = max(0, self.hp - 20)
                self.hurt_flash = 0.28
                self.shake = 0.35
                safe_sfx("hurt", 0.85)
                self.popups.append(["NERFED! -20", 160.0, 148.0, 0xff5262, 0.0, 0.75])
                if self.hp <= 0:
                    self.finish(False)
                continue
            ed[0], ed[1], ed[2] = nx, ny, nz
            alive_ed.append(ed)
        self.edarts = alive_ed

        self.fx = [p for p in self.fx if self._step_fx(p, d)]
        self.popups = [p for p in self.popups if self._step_pop(p, d)]
        self.killfeed = [kf for kf in self.killfeed if self._step_kf(kf, d)]

    def _step_tr(self, tr, d):
        tr[7] += d
        return tr[7] < tr[8]

    def _step_fx(self, p, d):
        p[8] += d
        if p[8] >= p[9]:
            return False
        p[0] += p[3] * d
        p[1] += p[4] * d
        p[2] += p[5] * d
        p[4] -= 10.5 * d
        return True

    def _step_pop(self, p, d):
        p[4] += d
        p[2] -= d * 24.0
        return p[4] < p[5]

    def _step_kf(self, kf, d):
        kf[2] -= d
        return kf[2] > 0.0

    def draw(self):
        bob_y = abs(math.sin(self.walk_t)) * 0.05 if self.move_spd > 0.5 else 0.0
        shx = (rnd(2.0) - 1.0) * self.shake * 0.14 if self.shake > 0.01 else 0.0
        shy = (rnd(2.0) - 1.0) * self.shake * 0.14 if self.shake > 0.01 else 0.0
        dx, dy, dz = look_dir(self.yaw, self.pitch)
        ex, ey, ez = self.px + shx, NERF_EYE_Y + bob_y + shy, self.pz
        cam(ex, ey, ez, ex + dx * 10.0, ey + dy * 10.0, ez + dz * 10.0, 65)

        # Environment
        cls(0x64b6f0)
        fog(0x88ccf6, 36.0, 92.0)
        light(-0.32, -1.0, -0.45, 0.50)
        plane(0, -0.02, -54, 44, 134, 0x4ea84a, tex=False)
        cube(0, 0.0, -54, 9.2, 0.06, 128, 0x3b404c)
        for side in (-1, 1):
            cube(side * 5.8, 0.07, -54, 2.4, 0.14, 128, 0xb8bec6)
            cube(side * 4.65, 0.09, -54, 0.22, 0.18, 128, 0xd0d6de)
        for i in range(28):
            dz_m = -i * 4.0
            if abs(dz_m - self.pz) < 62.0:
                cube(0, 0.04, dz_m, 0.18, 0.02, 2.0, 0xf2c832)

        # Giant Ant Hill visible ahead at the end of the cul-de-sac!
        if self.pz < -35.0:
            cube(0, 1.0, -112.0, 9.0, 2.0, 7.0, 0x82542e)
            cube(0, 2.6, -112.0, 6.2, 1.6, 5.0, 0x966238)
            cube(0, 3.8, -112.0, 3.6, 1.0, 3.0, 0x724624)

        for hx, hz, hcol, rcol, side in self.houses:
            if abs(hz - self.pz) > 74.0:
                continue
            cube(hx, 2.5, hz, 6.2, 5.0, 7.6, hcol)
            cube(hx, 5.6, hz, 6.8, 1.4, 8.2, rcol)
            fx = hx - side * 3.12
            cube(fx, 1.15, hz, 0.14, 2.2, 1.15, 0x6b3e24)
            cube(fx, 1.6, hz - 2.2, 0.14, 1.25, 1.25, 0x8cd4f8)
            cyl(side * 8.2, 0.0, hz - 7.8, 0.28, 2.2, 0x6b4528)
            sphere(side * 8.2, 2.9, hz - 7.8, 1.35, 0x328a3a)

        # Covers
        for cv in self.covers:
            if abs(cv["z"] - self.pz) > 68.0:
                continue
            x, y, z, sx, sy, sz, col, kind = cv["x"], cv["y"], cv["z"], cv["sx"], cv["sy"], cv["sz"], cv["col"], cv["kind"]
            if kind == "car":
                cube(x, y + 0.50, z, sx, 0.72, sz, col)
                cube(x, y + 1.10, z + 0.15, sx * 0.86, 0.56, sz * 0.54, col)
                cube(x, y + 1.10, z + 0.15, sx * 0.88, 0.36, sz * 0.46, 0x7ec8e8)
            elif kind == "fence":
                cube(x, y + sy * 0.5, z, sx, sy, 0.16, col)
            elif kind == "bins":
                cube(x - 0.32, y + sy * 0.5, z, 0.56, sy, 0.62, col)
                cube(x + 0.32, y + sy * 0.45, z + 0.1, 0.54, sy * 0.9, 0.58, 0x3c9a4c)
            else:
                cube(x, y + sy * 0.5, z, sx, sy, sz, col)

        # Kids
        now = t()
        for k in self.kids:
            if abs(k["z"] - self.pz) > 68.0:
                continue
            x, y, z = k["x"], k["y"], k["z"]
            sc = 1.12 if k["boss"] else 1.0
            if not k["alive"]:
                cube(x, 0.22, z, 0.55 * sc, 0.30 * sc, 0.85 * sc, k["shirt"])
                continue
            hf = k["flash"] > 0.0
            shirt = 0xffffff if hf else k["shirt"]
            skin = 0xffffff if hf else 0xf2c29b
            cap = 0xffffff if hf else k["cap"]
            cube(x - 0.14 * sc, y + 0.25 * sc, z, 0.18 * sc, 0.50 * sc, 0.20 * sc, 0x324668)
            cube(x + 0.14 * sc, y + 0.25 * sc, z, 0.18 * sc, 0.50 * sc, 0.20 * sc, 0x324668)
            cube(x, y + 0.74 * sc, z, 0.54 * sc, 0.52 * sc, 0.34 * sc, shirt)
            hy = y + 1.24 * sc
            cube(x, hy, z, 0.44 * sc, 0.44 * sc, 0.42 * sc, skin)
            cube(x, hy + 0.20 * sc, z, 0.48 * sc, 0.16 * sc, 0.48 * sc, cap)
            cube(x, hy + 0.13 * sc, z + 0.26 * sc, 0.36 * sc, 0.06 * sc, 0.20 * sc, cap)
            cube(x - 0.10 * sc, hy + 0.02 * sc, z + 0.22 * sc, 0.08 * sc, 0.08 * sc, 0.04, 0x181a20)
            cube(x + 0.10 * sc, hy + 0.02 * sc, z + 0.22 * sc, 0.08 * sc, 0.08 * sc, 0.04, 0x181a20)
            aiming = (k["ai"] == "aim")
            tcol = 0xfff058 if (aiming and int(now * 16) % 2 == 0) else 0xff7818
            cube(x + 0.34 * sc, y + 0.86 * sc, z + 0.28 * sc, 0.14 * sc, 0.16 * sc, 0.48 * sc, 0x2068d8)
            cube(x + 0.34 * sc, y + 0.88 * sc, z + 0.54 * sc, 0.16 * sc, 0.16 * sc, 0.14 * sc, tcol)

        # Projectiles & FX
        for tr in self.tracers:
            p = clamp(tr[7] / tr[8], 0.0, 1.0)
            cube(lerp(tr[0], tr[3], p), lerp(tr[1], tr[4], p), lerp(tr[2], tr[5], p), 0.08, 0.08, 0.45, tr[6], ry=self.yaw)
        for ed in self.edarts:
            cube(ed[0], ed[1], ed[2], 0.12, 0.12, 0.38, 0x2478e8)
            cube(ed[0], ed[1], ed[2] + 0.20, 0.14, 0.14, 0.14, 0xff6818)
        for p in self.fx:
            s = p[7] * (1.0 - p[8] / p[9])
            if s > 0.02:
                cube(p[0], p[1], p[2], s, s, s, p[6], ry=p[8] * 260.0)

        # 2D HUD + Viewmodel + Crosshair
        if self.hurt_flash > 0.0:
            rect(0, 0, 320, 6, 0xddff3244)
            rect(0, 234, 320, 6, 0xddff3244)
            rect(0, 0, 6, 240, 0xddff3244)
            rect(314, 0, 6, 240, 0xddff3244)

        # Viewmodel
        bob_x = math.sin(self.walk_t) * 4.0 if self.move_spd > 0.5 else 0.0
        bob_v = abs(math.cos(self.walk_t)) * 3.5 if self.move_spd > 0.5 else math.sin(now * 2.5)
        rel_y = math.sin((1.0 - self.reload_t / NERF_RELOAD) * 3.14159) * 34.0 if self.reload_t > 0.0 else 0.0
        bx = int(206 + bob_x + self.recoil * 7.0)
        by = int(156 + bob_v + self.recoil * 9.0 + rel_y + (self.equip_t / 0.40) * 52.0)
        if self.muzzle_t > 0.0:
            rect(bx - 16, by - 14, 22, 22, 0xfff060)
            rect(bx - 11, by - 9, 12, 12, 0xff7818)
        rect(bx - 10, by + 2, 20, 14, 0xff6e14)
        rect(bx + 8, by - 4, 72, 28, 0x1d5ec8)
        rect(bx + 10, by - 2, 68, 8, 0x3b84f0)
        rect(bx + 14, by + 10, 52, 6, 0xffd228)
        rect(bx + 22, by - 10, 34, 7, 0xff7818)
        rect(bx + 24, by + 24 + int(rel_y * 0.7), 18, 24, 0xff6e14)
        rect(bx + 54, by + 24, 20, 38, 0x222834)
        rect(bx + 48, by + 28, 26, 20, 0xf2c29b)

        # Crosshair + Hitmarker
        cx, cy = 160, 120
        gap = 4 + int(self.recoil * 5.0) + (3 if self.move_spd > 0.5 else 0)
        rect(cx - gap - 5, cy, 5, 1, 0x52ff72)
        rect(cx + gap + 1, cy, 5, 1, 0x52ff72)
        rect(cx, cy - gap - 5, 1, 5, 0x52ff72)
        rect(cx, cy + gap + 1, 1, 5, 0x52ff72)
        rect(cx, cy, 1, 1, 0xffffff)
        if self.hitmarker_t > 0.0:
            hc = 0xffdf48 if self.hitmarker_hs else 0xffffff
            for off in (3, 4, 5, 6):
                rect(cx - off, cy - off, 2, 2, hc)
                rect(cx + off - 1, cy - off, 2, 2, hc)
                rect(cx - off, cy + off - 1, 2, 2, hc)
                rect(cx + off - 1, cy + off - 1, 2, 2, hc)

        # Top-left HUD
        rect(4, 4, 148, 26, 0xba0a101a)
        rect(4, 4, 148, 2, 0xff7818)
        shadow_text("HP " + str(self.hp), 8, 8, 0x62f29c if self.hp > 40 else 0xff4858, small=True)
        rem = len(self.kids) - self.kills
        shadow_text("KIDS:" + str(rem) + "/" + str(len(self.kids)), 50, 8, 0xffdf48, small=True)
        shadow_text(fmt_time(self.time_left) + "s", 114, 8, 0xff4858 if self.time_left <= 15.0 else 0xffffff, small=True)
        shadow_text("HS:" + str(self.headshots) + " ACC:" + str(self.accuracy()) + "%", 8, 19, 0x52f2ff, small=True)

        # Killfeed
        ky = 6
        for kf in self.killfeed:
            bw = len(kf[0]) * 4 + 8
            rect(316 - bw, ky, bw, 10, 0xaa0a101a)
            shadow_text(kf[0], 320 - bw, ky + 2, kf[1], small=True)
            ky += 12

        if not mouse_locked():
            rect(94, 34, 132, 11, 0xbb0a101a)
            center_text("CLICK SCREEN TO LOCK AIM", 37, 0xffdf48, small=True)

        if self.banner_t > 0.0:
            bw = min(296, len(self.banner_msg) * 4 + 20)
            bx_b = int(160 - bw * 0.5)
            rect(bx_b, 50, bw, 13, 0xcc0a101c)
            rect(bx_b, 50, bw, 2, self.banner_col)
            center_text(self.banner_msg, 54, self.banner_col, small=True)

        # Ammo
        rect(6, 210, 104, 24, 0xba0a101a)
        rect(6, 210, 104, 2, 0x2478e8)
        if self.reload_t > 0.0:
            shadow_text("RELOADING...", 12, 216, 0xffdf48, small=True)
            rect(12, 225, int(90 * (1.0 - self.reload_t / NERF_RELOAD)), 4, 0xff7818)
        else:
            shadow_text("DARTS " + str(self.ammo) + "/" + str(NERF_MAG), 10, 215, 0xff5258 if self.ammo <= 3 else 0xffffff, small=True)
            for i in range(NERF_MAG):
                rect(10 + i * 8, 224, 5, 6, 0xff7818 if i < self.ammo else 0x2a3444)

        for p in self.popups:
            shadow_text(p[0], int(p[1] - len(p[0]) * 3.5), int(p[2]), p[3])


# ============================================================================
# ACT 3: ANT HILL RTS
# ============================================================================

RTS_TOP_H = 16
RTS_BOT_Y = 202
RTS_HILL_HP = 400
RTS_TIME_LIMIT = 180.0
RTS_MAX_POP = 18
RTS_W_COST = 50
RTS_S_COST = 75
RTS_W_TIME = 1.45
RTS_S_TIME = 2.05
RTS_MY_X, RTS_MY_Y = 40.0, 109.0
RTS_EN_X, RTS_EN_Y = 280.0, 109.0


class RtsStage:
    def reset(self):
        mouse_lock(False)
        self.done = False
        self.won = False
        self.score = 0
        self.elapsed = 0.0
        self.next_uid = 0

        self.my_hill_hp = RTS_HILL_HP
        self.en_hill_hp = RTS_HILL_HP
        self.my_hill_flash = 0.0
        self.en_hill_flash = 0.0
        self.my_food = 100
        self.en_food = 85
        self.my_queue = []
        self.en_queue = []

        self.food_gathered = 0
        self.units_trained = 0
        self.units_lost = 0
        self.enemies_killed = 0
        self.first_order_given = False
        self.under_attack_cd = 0.0

        self.ai_think_t = 0.8
        self.ai_wave_t = 13.0
        self.ai_wave_num = 0

        self.dragging = False
        self.drag_x0 = 0
        self.drag_y0 = 0
        self.drag_x1 = 0
        self.drag_y1 = 0
        self.last_click_t = -9.0
        self.last_click_kind = ""
        self.prev_k1 = False
        self.prev_k2 = False
        self.prev_k3 = False
        self.prev_k4 = False
        self.prev_ka = False
        self.prev_kq = False
        self.prev_sp = False
        self.shake = 0.0

        self.units = []
        self.pings = []
        self.sparks = []
        self.popups = []
        self.banner_msg = "GATHER FOOD! CRUSH THE RED COLONY!"
        self.banner_col = 0x52f2ff
        self.banner_t = 2.0

        self.grass_patches = [
            (16, 22, 54, 32, 0x458b3a), (106, 24, 62, 28, 0x4b9640),
            (196, 22, 68, 30, 0x458b3a), (26, 152, 64, 38, 0x4b9640),
            (124, 148, 72, 40, 0x458b3a), (224, 150, 74, 36, 0x4b9640),
            (134, 78, 52, 56, 0x54a046),
        ]
        self.foods = [
            {"id": 0, "x": 86.0, "y": 46.0, "kind": "sugar", "amt": 150, "max": 150},
            {"id": 1, "x": 80.0, "y": 172.0, "kind": "cookie", "amt": 150, "max": 150},
            {"id": 2, "x": 160.0, "y": 108.0, "kind": "melon", "amt": 270, "max": 270},
            {"id": 3, "x": 234.0, "y": 48.0, "kind": "donut", "amt": 150, "max": 150},
            {"id": 4, "x": 238.0, "y": 172.0, "kind": "sugar", "amt": 150, "max": 150},
        ]

        w0 = self.spawn_ant(0, "worker", RTS_MY_X + 26, RTS_MY_Y - 18)
        w0["order"], w0["food_id"] = "gather", 0
        w1 = self.spawn_ant(0, "worker", RTS_MY_X + 28, RTS_MY_Y + 4)
        w2 = self.spawn_ant(0, "worker", RTS_MY_X + 24, RTS_MY_Y + 22)
        self.spawn_ant(0, "soldier", RTS_MY_X + 42, RTS_MY_Y - 2)
        w1["sel"] = True
        w2["sel"] = True

        ew0 = self.spawn_ant(1, "worker", RTS_EN_X - 26, RTS_EN_Y - 16)
        ew0["order"], ew0["food_id"] = "gather", 3
        ew1 = self.spawn_ant(1, "worker", RTS_EN_X - 26, RTS_EN_Y + 18)
        ew1["order"], ew1["food_id"] = "gather", 4
        es0 = self.spawn_ant(1, "soldier", RTS_EN_X - 40, RTS_EN_Y + 2)
        es0["order"], es0["tx"], es0["ty"] = "amove", RTS_EN_X - 44, RTS_EN_Y
        safe_sfx("spawn", 0.8)

    def spawn_ant(self, team, kind, x, y):
        self.next_uid += 1
        is_s = (kind == "soldier")
        u = {
            "id": self.next_uid, "team": team, "kind": kind,
            "x": float(x), "y": float(y),
            "ang": 0.0 if team == 0 else 3.14159,
            "hp": 88 if is_s else 42, "max_hp": 88 if is_s else 42,
            "spd": 50.0 if is_s else 44.0, "dmg": 15 if is_s else 5,
            "atk_cd": 0.0, "atk_rate": 0.56 if is_s else 0.78,
            "bite_t": 0.0, "flash": 0.0, "sel": False,
            "order": "idle", "tx": float(x), "ty": float(y),
            "food_id": -1, "target_id": -1, "carry": 0, "harvest_t": 0.0,
            "walk_t": rnd(6.28), "alive": True,
        }
        self.units.append(u)
        return u

    def hill_pos(self, team):
        return (RTS_MY_X, RTS_MY_Y) if team == 0 else (RTS_EN_X, RTS_EN_Y)

    def count_team(self, team, kind=None):
        n = 0
        for u in self.units:
            if u["alive"] and u["team"] == team:
                if kind is None or u["kind"] == kind:
                    n += 1
        return n

    def nearest_food(self, x, y):
        best, bd = None, 1e9
        for f in self.foods:
            if f["amt"] > 0:
                dd = dist2(x, y, f["x"], f["y"])
                if dd < bd:
                    bd, best = dd, f
        return best

    def unit_by_id(self, uid):
        for u in self.units:
            if u["id"] == uid and u["alive"]:
                return u
        return None

    def selected_units(self):
        return [u for u in self.units if u["alive"] and u["team"] == 0 and u["sel"]]

    def efficiency_pct(self):
        tot = max(1, self.enemies_killed + self.units_lost)
        return int(round(self.enemies_killed * 100.0 / tot))

    def compute_score(self, won):
        eff = clamp(self.enemies_killed * 120 - self.units_lost * 35, 0, 2200)
        econ = min(900, self.food_gathered)
        hdmg = int(((RTS_HILL_HP - self.en_hill_hp) / float(RTS_HILL_HP)) * 1100.0)
        if won:
            return 2600 + max(0, int((150.0 - self.elapsed) * 26.0)) + int(self.my_hill_hp * 3.0) + eff + econ
        return hdmg + eff // 2 + econ // 2

    def finish(self, won):
        if self.done:
            return
        self.done = True
        self.won = won
        self.dragging = False
        self.score = self.compute_score(won)
        safe_sfx("victory" if won else "defeat", 0.9)

    def add_spark(self, x, y, col, count=5, spd=34.0, life=0.32):
        for _ in range(count):
            ang = rnd(6.283)
            sp = spd * (0.35 + rnd(0.85))
            self.sparks.append([float(x), float(y), math.cos(ang) * sp, math.sin(ang) * sp, col, 0.0, life * (0.7 + rnd(0.5))])

    def queue_unit(self, team, kind):
        cost = RTS_W_COST if kind == "worker" else RTS_S_COST
        ttime = RTS_W_TIME if kind == "worker" else RTS_S_TIME
        q = self.my_queue if team == 0 else self.en_queue
        food = self.my_food if team == 0 else self.en_food
        pop = self.count_team(team) + len(q)
        if len(q) >= 5 or pop >= RTS_MAX_POP or food < cost:
            if team == 0:
                safe_sfx("error", 0.65)
            return False
        if team == 0:
            self.my_food -= cost
            safe_sfx("select", 0.72)
            self.popups.append(["-" + str(cost) + "F", RTS_MY_X + 8, RTS_MY_Y - 24, 0xffdf48, 0.0, 0.65])
        else:
            self.en_food -= cost
        q.append([kind, ttime, ttime])
        return True

    def select_by_kind(self, kind, idle_only=False):
        picked = 0
        for u in self.units:
            if u["alive"] and u["team"] == 0:
                ok = (u["kind"] == kind) and (not idle_only or u["order"] == "idle")
                u["sel"] = ok
                if ok:
                    picked += 1
        if picked == 0 and idle_only:
            return self.select_by_kind(kind, False)
        if picked > 0:
            safe_sfx("select", 0.72)
        return picked

    def issue_right_click(self, mx, my):
        sel = self.selected_units()
        if len(sel) == 0:
            return
        self.first_order_given = True
        safe_sfx("order", 0.78)

        for f in self.foods:
            if f["amt"] > 0 and dist2d(mx, my, f["x"], f["y"]) <= 18.0:
                self.pings.append([f["x"], f["y"], 0xffdf48, 0.0, 0.55, "GATHER"])
                for i, u in enumerate(sel):
                    if u["kind"] == "worker":
                        u["order"], u["food_id"], u["target_id"] = "gather", f["id"], -1
                    else:
                        ang = (i / float(max(1, len(sel)))) * 6.283
                        u["order"], u["target_id"] = "amove", -1
                        u["tx"] = clamp(f["x"] + math.cos(ang) * 16.0, 10.0, 310.0)
                        u["ty"] = clamp(f["y"] + math.sin(ang) * 16.0, RTS_TOP_H + 8.0, RTS_BOT_Y - 8.0)
                return

        if dist2d(mx, my, RTS_EN_X, RTS_EN_Y) <= 26.0:
            self.pings.append([RTS_EN_X, RTS_EN_Y, 0xff4858, 0.0, 0.55, "ATTACK!"])
            for u in sel:
                u["order"], u["target_id"] = "attack_hill", -1
            return

        hit_en, best_d = None, 15.0
        for u in self.units:
            if u["alive"] and u["team"] == 1:
                dd = dist2d(mx, my, u["x"], u["y"])
                if dd < best_d:
                    best_d, hit_en = dd, u
        if hit_en is not None:
            self.pings.append([hit_en["x"], hit_en["y"], 0xff4858, 0.0, 0.55, "ATTACK"])
            for u in sel:
                u["order"], u["target_id"] = "attack_unit", hit_en["id"]
            return

        self.pings.append([float(mx), float(my), 0x62f29c, 0.0, 0.55, "MOVE"])
        n = len(sel)
        cols = max(1, int(math.ceil(math.sqrt(n))))
        for i, u in enumerate(sel):
            ox = ((i % cols) - (cols - 1) * 0.5) * 12.0
            oy = ((i // cols) - ((n - 1) // cols) * 0.5) * 12.0
            u["tx"] = clamp(mx + ox, 10.0, 310.0)
            u["ty"] = clamp(my + oy, RTS_TOP_H + 8.0, RTS_BOT_Y - 8.0)
            u["target_id"] = -1
            u["order"] = "amove" if u["kind"] == "soldier" else "move"

    def _move_toward(self, u, tx, ty, d, stop_r=3.0):
        dx, dy = tx - u["x"], ty - u["y"]
        dd = math.sqrt(dx * dx + dy * dy)
        if dd <= stop_r:
            return True
        step = min(dd, u["spd"] * d)
        u["x"] += (dx / dd) * step
        u["y"] += (dy / dd) * step
        u["ang"] = math.atan2(dy, dx)
        u["walk_t"] += d * 15.0
        return False

    def _nearest_enemy(self, u, max_r):
        best, bd = None, max_r * max_r
        for o in self.units:
            if o["alive"] and o["team"] != u["team"]:
                dd = dist2(u["x"], u["y"], o["x"], o["y"])
                if dd < bd:
                    bd, best = dd, o
        return best

    def _damage_unit(self, atk, vic):
        atk["atk_cd"], atk["bite_t"] = atk["atk_rate"], 0.16
        vic["hp"] -= atk["dmg"]
        vic["flash"] = 0.14
        self.add_spark(vic["x"], vic["y"], 0xffdf48 if atk["team"] == 0 else 0xff5258, 4, 28.0, 0.25)
        safe_sfx("bite", 0.48)
        if vic["hp"] <= 0:
            vic["alive"], vic["sel"] = False, False
            self.add_spark(vic["x"], vic["y"], 0x48b8ff if vic["team"] == 0 else 0xff5248, 7, 40.0, 0.36)
            if vic["team"] == 0:
                self.units_lost += 1
            else:
                self.enemies_killed += 1

    def _damage_hill(self, atk, tgt_team):
        atk["atk_cd"], atk["bite_t"] = atk["atk_rate"], 0.16
        hx, hy = self.hill_pos(tgt_team)
        self.add_spark(hx + (rnd(14) - 7), hy + (rnd(14) - 7), 0xd88848, 5, 36.0, 0.30)
        safe_sfx("hillhit", 0.58)
        if tgt_team == 1:
            self.en_hill_hp = max(0, self.en_hill_hp - atk["dmg"])
            self.en_hill_flash = 0.16
            self.shake = max(self.shake, 0.14)
            if self.en_hill_hp <= 0:
                self.finish(True)
        else:
            self.my_hill_hp = max(0, self.my_hill_hp - atk["dmg"])
            self.my_hill_flash = 0.18
            self.shake = max(self.shake, 0.22)
            if self.under_attack_cd <= 0.0:
                self.under_attack_cd = 4.5
                self.banner_msg, self.banner_col, self.banner_t = "YOUR ANT HILL IS UNDER ATTACK!", 0xff4858, 1.8
            if self.my_hill_hp <= 0:
                self.finish(False)

    def update(self, d):
        self.shake = max(0.0, self.shake - d * 2.5)
        self.my_hill_flash = max(0.0, self.my_hill_flash - d)
        self.en_hill_flash = max(0.0, self.en_hill_flash - d)
        self.under_attack_cd = max(0.0, self.under_attack_cd - d)
        if self.banner_t > 0.0:
            self.banner_t = max(0.0, self.banner_t - d)
        if self.done:
            return

        self.elapsed += d
        if self.elapsed >= RTS_TIME_LIMIT:
            self.finish(False)
            return

        # Input
        mx, my = mouse_x(), mouse_y()
        k1, k2, k3, k4 = key("1"), key("2"), key("3"), key("4")
        ka, kq, sp = key("a"), key("q"), key("space")
        if k1 and not self.prev_k1:
            self.queue_unit(0, "worker")
        if k2 and not self.prev_k2:
            self.queue_unit(0, "soldier")
        if (k3 and not self.prev_k3) or (ka and not self.prev_ka):
            self.select_by_kind("soldier")
        if (k4 and not self.prev_k4) or (kq and not self.prev_kq):
            self.select_by_kind("worker", idle_only=True)
        if sp and not self.prev_sp:
            sel = self.selected_units()
            if len(sel) == 0:
                self.select_by_kind("soldier")
                sel = self.selected_units()
            if len(sel) > 0:
                self.first_order_given = True
                safe_sfx("order", 0.8)
                self.pings.append([RTS_EN_X, RTS_EN_Y, 0xff4858, 0.0, 0.55, "CHARGE!"])
                for u in sel:
                    u["order"], u["target_id"] = "attack_hill", -1
        self.prev_k1, self.prev_k2, self.prev_k3, self.prev_k4 = k1, k2, k3, k4
        self.prev_ka, self.prev_kq, self.prev_sp = ka, kq, sp

        if mouse_btnp(0):
            if my >= RTS_BOT_Y:
                if 96 <= mx < 164 and 206 <= my <= 236:
                    self.queue_unit(0, "worker")
                elif 168 <= mx < 236 and 206 <= my <= 236:
                    self.queue_unit(0, "soldier")
                elif 240 <= mx < 278 and 206 <= my <= 236:
                    self.select_by_kind("soldier")
                elif 280 <= mx < 316 and 206 <= my <= 236:
                    self.select_by_kind("worker", idle_only=True)
            elif RTS_TOP_H <= my < RTS_BOT_Y:
                self.dragging = True
                self.drag_x0, self.drag_y0 = mx, my
                self.drag_x1, self.drag_y1 = mx, my

        if self.dragging:
            self.drag_x1 = clamp(mx, 0, 319)
            self.drag_y1 = clamp(my, RTS_TOP_H, RTS_BOT_Y - 1)
            if not mouse_btn(0):
                self.dragging = False
                x0, x1 = min(self.drag_x0, self.drag_x1), max(self.drag_x0, self.drag_x1)
                y0, y1 = min(self.drag_y0, self.drag_y1), max(self.drag_y0, self.drag_y1)
                shift = key("shift")
                if (x1 - x0) + (y1 - y0) >= 8:
                    got = 0
                    for u in self.units:
                        if u["alive"] and u["team"] == 0:
                            if x0 <= u["x"] <= x1 and y0 <= u["y"] <= y1:
                                u["sel"] = True
                                got += 1
                            elif not shift:
                                u["sel"] = False
                    if got > 0:
                        safe_sfx("select", 0.72)
                else:
                    hit, bd = None, 14.0
                    for u in self.units:
                        if u["alive"] and u["team"] == 0:
                            dd = dist2d(mx, my, u["x"], u["y"])
                            if dd < bd:
                                bd, hit = dd, u
                    if not shift:
                        for u in self.units:
                            if u["team"] == 0:
                                u["sel"] = False
                    if hit is not None:
                        now = t()
                        if now - self.last_click_t < 0.35 and self.last_click_kind == hit["kind"]:
                            self.select_by_kind(hit["kind"])
                        else:
                            hit["sel"] = True
                            safe_sfx("select", 0.72)
                        self.last_click_t, self.last_click_kind = now, hit["kind"]

        if mouse_btnp(1) and RTS_TOP_H <= my < RTS_BOT_Y:
            self.issue_right_click(mx, my)

        # Queues
        for team in (0, 1):
            q = self.my_queue if team == 0 else self.en_queue
            if len(q) == 0:
                continue
            q[0][1] -= d
            if q[0][1] <= 0.0:
                kind = q[0][0]
                q.pop(0)
                hx, hy = self.hill_pos(team)
                ang = (rnd(1.8) - 0.9) + (0.0 if team == 0 else 3.14159)
                sx = clamp(hx + math.cos(ang) * 26.0, 12.0, 308.0)
                sy = clamp(hy + math.sin(ang) * 24.0, RTS_TOP_H + 10.0, RTS_BOT_Y - 10.0)
                u = self.spawn_ant(team, kind, sx, sy)
                if team == 0:
                    self.units_trained += 1
                    safe_sfx("spawn", 0.78)
                    if kind == "worker":
                        nf = self.nearest_food(hx, hy)
                        if nf is not None:
                            u["order"], u["food_id"] = "gather", nf["id"]
                    else:
                        u["order"], u["tx"], u["ty"] = "amove", RTS_MY_X + 54.0 + rnd(18) - 9, RTS_MY_Y + rnd(44) - 22
                else:
                    if kind == "worker":
                        nf = self.nearest_food(hx, hy)
                        if nf is not None:
                            u["order"], u["food_id"] = "gather", nf["id"]
                    else:
                        u["order"], u["tx"], u["ty"] = "amove", RTS_EN_X - 46.0 + rnd(16) - 8, RTS_EN_Y + rnd(46) - 23

        # Rival AI
        self.ai_think_t -= d
        self.ai_wave_t -= d
        if self.ai_think_t <= 0.0:
            self.ai_think_t = 1.65
            en_w = self.count_team(1, "worker")
            en_s = self.count_team(1, "soldier")
            for u in self.units:
                if u["alive"] and u["team"] == 1 and u["kind"] == "worker" and u["order"] == "idle":
                    nf = self.nearest_food(RTS_EN_X, RTS_EN_Y)
                    if nf is not None:
                        u["order"], u["food_id"] = "gather", nf["id"]
            if en_w < 3 and self.en_food >= RTS_W_COST and len(self.en_queue) < 2:
                self.queue_unit(1, "worker")
            elif en_s < 9 and self.en_food >= RTS_S_COST and len(self.en_queue) < 2:
                self.queue_unit(1, "soldier")
            threat = None
            for u in self.units:
                if u["alive"] and u["team"] == 0 and dist2d(u["x"], u["y"], RTS_EN_X, RTS_EN_Y) < 76.0:
                    threat = u
                    break
            if threat is not None:
                for u in self.units:
                    if u["alive"] and u["team"] == 1 and u["kind"] == "soldier" and u["order"] != "attack_unit":
                        u["order"], u["tx"], u["ty"] = "amove", threat["x"], threat["y"]

        if self.ai_wave_t <= 0.0:
            self.ai_wave_num += 1
            self.ai_wave_t = max(12.5, 20.0 - self.ai_wave_num * 1.1)
            solds = [u for u in self.units if u["alive"] and u["team"] == 1 and u["kind"] == "soldier"]
            if len(solds) >= (2 if self.ai_wave_num <= 2 else 3):
                send = solds[1:] if len(solds) > 2 else solds
                for u in send:
                    if self.ai_wave_num == 1 and self.foods[2]["amt"] > 0:
                        u["order"], u["tx"], u["ty"] = "amove", 160.0 + rnd(24) - 12, 108.0 + rnd(24) - 12
                    else:
                        u["order"] = "attack_hill"
                if self.ai_wave_num >= 2:
                    self.banner_msg, self.banner_col, self.banner_t = "RED ANT RAID INCOMING!", 0xff7048, 1.5

        # Units update
        for u in self.units:
            if not u["alive"]:
                continue
            u["atk_cd"] = max(0.0, u["atk_cd"] - d)
            u["bite_t"] = max(0.0, u["bite_t"] - d)
            u["flash"] = max(0.0, u["flash"] - d)
            opp = 1 - u["team"]
            ohx, ohy = self.hill_pos(opp)
            mhx, mhy = self.hill_pos(u["team"])
            ord_s = u["order"]

            if u["kind"] == "worker" and ord_s == "gather":
                fn = self.foods[u["food_id"]] if (0 <= u["food_id"] < len(self.foods) and self.foods[u["food_id"]]["amt"] > 0) else self.nearest_food(u["x"], u["y"])
                if fn is None:
                    u["order"] = "idle"
                    continue
                u["food_id"] = fn["id"]
                if self._move_toward(u, fn["x"], fn["y"], d, 11.0):
                    u["harvest_t"] += d
                    u["walk_t"] += d * 9.0
                    if u["harvest_t"] >= 1.05:
                        u["harvest_t"] = 0.0
                        take = min(15, fn["amt"])
                        fn["amt"] -= take
                        u["carry"], u["order"] = take, "return"
                continue
            if u["kind"] == "worker" and ord_s == "return":
                if self._move_toward(u, mhx, mhy, d, 17.0):
                    if u["carry"] > 0:
                        if u["team"] == 0:
                            self.my_food += u["carry"]
                            self.food_gathered += u["carry"]
                            self.popups.append(["+" + str(u["carry"]), mhx + rnd(14) - 7, mhy - 18, 0xffdf48, 0.0, 0.75])
                            safe_sfx("gather", 0.55)
                        else:
                            self.en_food += u["carry"]
                        u["carry"] = 0
                    u["order"] = "gather"
                continue
            if ord_s == "attack_unit":
                tgt = self.unit_by_id(u["target_id"])
                if tgt is None:
                    u["order"], u["tx"], u["ty"] = ("amove" if u["kind"] == "soldier" else "idle"), u["x"], u["y"]
                elif dist2d(u["x"], u["y"], tgt["x"], tgt["y"]) <= 12.5:
                    u["ang"] = math.atan2(tgt["y"] - u["y"], tgt["x"] - u["x"])
                    if u["atk_cd"] <= 0.0:
                        self._damage_unit(u, tgt)
                else:
                    self._move_toward(u, tgt["x"], tgt["y"], d, 10.5)
                continue
            if ord_s == "attack_hill":
                ce = self._nearest_enemy(u, 36.0 if u["kind"] == "soldier" else 16.0)
                if ce is not None and dist2d(u["x"], u["y"], ohx, ohy) > 34.0:
                    if dist2d(u["x"], u["y"], ce["x"], ce["y"]) <= 12.5:
                        u["ang"] = math.atan2(ce["y"] - u["y"], ce["x"] - u["x"])
                        if u["atk_cd"] <= 0.0:
                            self._damage_unit(u, ce)
                    else:
                        self._move_toward(u, ce["x"], ce["y"], d, 10.5)
                elif dist2d(u["x"], u["y"], ohx, ohy) <= 24.0:
                    u["ang"] = math.atan2(ohy - u["y"], ohx - u["x"])
                    if u["atk_cd"] <= 0.0:
                        self._damage_hill(u, opp)
                else:
                    self._move_toward(u, ohx, ohy, d, 22.0)
                continue
            if ord_s == "move":
                if self._move_toward(u, u["tx"], u["ty"], d, 4.0):
                    u["order"] = "idle"
                continue

            en = self._nearest_enemy(u, 46.0 if u["kind"] == "soldier" else 16.0)
            if en is not None:
                if dist2d(u["x"], u["y"], en["x"], en["y"]) <= 12.5:
                    u["ang"] = math.atan2(en["y"] - u["y"], en["x"] - u["x"])
                    if u["atk_cd"] <= 0.0:
                        self._damage_unit(u, en)
                else:
                    self._move_toward(u, en["x"], en["y"], d, 10.5)
                continue
            if u["kind"] == "soldier" and dist2d(u["x"], u["y"], ohx, ohy) <= 44.0:
                if dist2d(u["x"], u["y"], ohx, ohy) <= 24.0:
                    u["ang"] = math.atan2(ohy - u["y"], ohx - u["x"])
                    if u["atk_cd"] <= 0.0:
                        self._damage_hill(u, opp)
                else:
                    self._move_toward(u, ohx, ohy, d, 22.0)
                continue
            if ord_s == "amove":
                if self._move_toward(u, u["tx"], u["ty"], d, 5.0):
                    u["order"] = "idle"

        # Separation
        alive = [u for u in self.units if u["alive"]]
        n = len(alive)
        for i in range(n):
            a = alive[i]
            for j in range(i + 1, n):
                b = alive[j]
                dx, dy = b["x"] - a["x"], b["y"] - a["y"]
                d2 = dx * dx + dy * dy
                if 0.01 < d2 < 81.0:
                    dd = math.sqrt(d2)
                    push = (9.0 - dd) * 0.35
                    a["x"] -= (dx / dd) * push
                    a["y"] -= (dy / dd) * push
                    b["x"] += (dx / dd) * push
                    b["y"] += (dy / dd) * push
            a["x"] = clamp(a["x"], 8.0, 312.0)
            a["y"] = clamp(a["y"], RTS_TOP_H + 7.0, RTS_BOT_Y - 7.0)
        self.units = alive

        # FX
        self.pings = [p for p in self.pings if self._step_ping(p, d)]
        self.sparks = [s for s in self.sparks if self._step_spark(s, d)]
        self.popups = [p for p in self.popups if self._step_pop(p, d)]

    def _step_ping(self, p, d):
        p[3] += d
        return p[3] < p[4]

    def _step_spark(self, s, d):
        s[5] += d
        if s[5] >= s[6]:
            return False
        s[0] += s[2] * d
        s[1] += s[3] * d
        return True

    def _step_pop(self, p, d):
        p[4] += d
        p[2] -= d * 18.0
        return p[4] < p[5]

    def draw(self):
        cls(0x101620)
        ox = int((rnd(2.0) - 1.0) * self.shake * 5.0) if self.shake > 0.01 else 0
        oy = int((rnd(2.0) - 1.0) * self.shake * 4.0) if self.shake > 0.01 else 0

        # Battlefield
        rect(0, RTS_TOP_H, 320, RTS_BOT_Y - RTS_TOP_H, 0x4f9b42)
        for gx, gy, gw, gh, gc in self.grass_patches:
            rect(gx + ox, gy + oy, gw, gh, gc)
        for x0, y0, x1, y1 in ((40, 109, 86, 46), (40, 109, 80, 172), (40, 109, 160, 108), (280, 109, 234, 48), (280, 109, 238, 172), (280, 109, 160, 108)):
            for i in range(1, 11):
                k = i / 11.0
                px, py = int(lerp(x0, x1, k)) + ox, int(lerp(y0, y1, k)) + oy
                rect(px - 4, py - 3, 8, 6, 0x6c8e42)

        # Foods
        for f in self.foods:
            x, y = int(f["x"]) + ox, int(f["y"]) + oy
            if f["amt"] <= 0:
                rect(x - 4, y - 2, 8, 4, 0x3d7a32)
                continue
            rect(x - 10, y - 5, 22, 14, 0x306828)
            if f["kind"] == "melon":
                rect(x - 13, y + 2, 26, 6, 0x268838)
                rect(x - 11, y - 7, 22, 9, 0xff4668)
                rect(x - 8, y - 10, 16, 4, 0xff627e)
                rect(x - 6, y - 4, 2, 2, 0x1a1418)
                rect(x, y - 6, 2, 2, 0x1a1418)
                rect(x + 5, y - 3, 2, 2, 0x1a1418)
            elif f["kind"] == "sugar":
                rect(x - 8, y - 6, 8, 8, 0xeef6ff)
                rect(x + 1, y - 4, 8, 8, 0xdce8f8)
            elif f["kind"] == "cookie":
                rect(x - 9, y - 7, 18, 14, 0xd89c52)
                rect(x - 5, y - 4, 3, 3, 0x422414)
                rect(x + 2, y - 5, 3, 3, 0x422414)
                rect(x - 1, y + 2, 3, 3, 0x422414)
            else:
                rect(x - 9, y - 7, 18, 14, 0xdca058)
                rect(x - 8, y - 6, 16, 10, 0xff78b8)
                rect(x - 3, y - 3, 6, 5, 0x4f9b42)
            amts = str(f["amt"])
            shadow_text(amts, x - len(amts) * 2, y + 10, 0xffe888, small=True)

        if not self.first_order_given and self.foods[0]["amt"] > 0:
            bob = int(math.sin(t() * 7.0) * 2.5)
            fx, fy = int(self.foods[0]["x"]) + ox, int(self.foods[0]["y"]) + oy - 19 + bob
            rect(fx - 26, fy - 2, 52, 9, 0xcc0a121c)
            shadow_text("R-CLICK FOOD", fx - 24, fy, 0xffdf48, small=True)

        # Ant Hills
        now = t()
        for team in (0, 1):
            hx, hy = self.hill_pos(team)
            x, y = int(hx) + ox, int(hy) + oy
            hp = self.my_hill_hp if team == 0 else self.en_hill_hp
            fl = self.my_hill_flash if team == 0 else self.en_hill_flash
            rect(x - 24, y - 18, 50, 42, 0x2c5624)
            rect(x - 23, y - 20, 46, 40, 0xffffff if fl > 0.0 else (0x7a4e2a if team == 0 else 0x6a3828))
            rect(x - 19, y - 16, 38, 32, 0xffe8c8 if fl > 0.0 else (0x926036 if team == 0 else 0x824632))
            rect(x - 14, y - 12, 28, 24, 0xffffff if fl > 0.0 else (0xaa7444 if team == 0 else 0x98543c))
            rect(x - 7, y - 6, 14, 12, 0x26140a)
            qbob = int(round(math.sin(now * 4.0 + team * 2.0)))
            qcol = 0x2898ff if team == 0 else 0xff3c38
            rect(x - 4, y - 14 + qbob, 8, 6, 0x164a96 if team == 0 else 0x9c1818)
            rect(x - 3, y - 10 + qbob, 6, 4, qcol)
            rect(x - 3, y - 16 + qbob, 6, 2, 0xffdf48)
            bx = x - 18 if team == 0 else x + 15
            rect(bx, y - 24, 2, 14, 0xd8c8a8)
            rect(bx + 2, y - 24, 7, 5, qcol)
            rect(x - 20, y + 22, 40, 5, 0x0a0d12)
            frac = clamp(hp / float(RTS_HILL_HP), 0.0, 1.0)
            if frac > 0.0:
                rect(x - 19, y + 23, int(38 * frac), 3, 0x42c8ff if team == 0 else 0xff4c48)
            if team == 0 and len(self.my_queue) > 0:
                prog = clamp(1.0 - self.my_queue[0][1] / self.my_queue[0][2], 0.0, 1.0)
                rect(x - 19, y + 28, 38, 4, 0x0a0d12)
                rect(x - 18, y + 29, int(36 * prog), 2, 0xffdf48)

        # Ants
        for u in sorted(self.units, key=lambda a: a["y"]):
            if not u["alive"]:
                continue
            x, y = int(u["x"]) + ox, int(u["y"]) + oy
            is_s = (u["kind"] == "soldier")
            ca, sa = math.cos(u["ang"]), math.sin(u["ang"])
            rx, ry = -sa, ca
            if u["sel"]:
                r = 7 if is_s else 5
                draw_outline_rect(x - r, y - r, r * 2 + 1, r * 2 + 1, 0x52ff78)
            rect(x - 3, y, 7, 4, 0x2c5c26)
            if u["flash"] > 0.0:
                c1, c2, c3 = 0xffffff, 0xffffff, 0xffffff
            elif u["team"] == 0:
                c1, c2, c3 = (0x164c9e, 0x2890ff, 0x62e2ff) if is_s else (0x3b2c20, 0x2674d8, 0x4c9cff)
            else:
                c1, c2, c3 = (0x8e1418, 0xe82e28, 0xff8038) if is_s else (0x421c18, 0xc8322c, 0xf05848)
            sp = 3.6 if is_s else 2.8
            ax, ay, hx, hy = int(x - ca * sp), int(y - sa * sp), int(x + ca * sp), int(y + sa * sp)
            if is_s:
                rect(ax - 2, ay - 2, 5, 5, c1)
                rect(x - 2, y - 2, 5, 5, c2)
                rect(hx - 2, hy - 2, 4, 4, c3)
                reach = 3.4 if u["bite_t"] > 0.0 else 2.2
                pc = 0xfff078 if u["bite_t"] > 0.0 else 0xe8eef8
                rect(int(hx + ca * reach + rx * 1.4), int(hy + sa * reach + ry * 1.4), 2, 2, pc)
                rect(int(hx + ca * reach - rx * 1.4), int(hy + sa * reach - ry * 1.4), 2, 2, pc)
            else:
                rect(ax - 2, ay - 1, 4, 3, c1)
                rect(x - 1, y - 1, 3, 3, c2)
                rect(hx - 1, hy - 1, 3, 3, c3)
                if u["carry"] > 0:
                    rect(int(hx + ca * 2.6) - 1, int(hy + sa * 2.6) - 1, 3, 3, 0xffdf48)
            if u["hp"] < u["max_hp"] or u["sel"]:
                bw = 10 if is_s else 8
                hf = clamp(u["hp"] / float(u["max_hp"]), 0.0, 1.0)
                rect(x - bw // 2, y - (10 if is_s else 8), bw, 2, 0x0a0d12)
                rect(x - bw // 2, y - (10 if is_s else 8), max(1, int(bw * hf)), 2, 0x52ff78 if u["team"] == 0 else 0xff5848)

        # Effects & Marquee
        for p in self.pings:
            r = int(3 + (p[3] / p[4]) * 11)
            draw_outline_rect(int(p[0]) + ox - r, int(p[1]) + oy - r, r * 2, r * 2, p[2])
        for s in self.sparks:
            rect(int(s[0]) + ox, int(s[1]) + oy, 2, 2, s[4])
        for p in self.popups:
            shadow_text(p[0], int(p[1] - len(p[0]) * 2), int(p[2]), p[3], small=True)
        if self.dragging:
            x0, x1 = min(self.drag_x0, self.drag_x1), max(self.drag_x0, self.drag_x1)
            y0, y1 = min(self.drag_y0, self.drag_y1), max(self.drag_y0, self.drag_y1)
            if (x1 - x0) + (y1 - y0) >= 6:
                rect(x0, y0, x1 - x0, y1 - y0, 0x3340ff78)
                draw_outline_rect(x0, y0, x1 - x0, y1 - y0, 0x62ff90)

        # Top HUD Bar
        rect(0, 0, 320, RTS_TOP_H, 0x101620)
        rect(0, RTS_TOP_H - 1, 320, 1, 0x2c4054)
        rect(5, 4, 6, 6, 0xffdf48)
        shadow_text("FOOD:" + str(self.my_food), 14, 5, 0xffdf48, small=True)
        pop = self.count_team(0) + len(self.my_queue)
        shadow_text("POP:" + str(pop) + "/" + str(RTS_MAX_POP), 70, 5, 0xff626c if pop >= RTS_MAX_POP else 0x80e8ff, small=True)
        shadow_text("RED", 128, 5, 0xff6862, small=True)
        rect(144, 4, 58, 7, 0x241418)
        efrac = clamp(self.en_hill_hp / float(RTS_HILL_HP), 0.0, 1.0)
        if efrac > 0.0:
            rect(145, 5, int(56 * efrac), 5, 0xe83838)
        draw_outline_rect(144, 4, 58, 7, 0x583034)
        shadow_text("ACT 3/3  " + fmt_time(self.elapsed) + "s", 214, 5, 0x62f29c, small=True)

        # Bottom Command Bar
        rect(0, RTS_BOT_Y, 320, 240 - RTS_BOT_Y, 0x101620)
        rect(0, RTS_BOT_Y, 320, 2, 0x365068)
        rect(4, 206, 88, 30, 0x182230)
        draw_outline_rect(4, 206, 88, 30, 0x2e465c)
        sel = self.selected_units()
        sw, ss = 0, 0
        for u in sel:
            if u["kind"] == "worker":
                sw += 1
            else:
                ss += 1
        if len(sel) == 0:
            shadow_text("BLUE QUEEN", 9, 210, 0x62d8ff, small=True)
            shadow_text("HP:" + str(self.my_hill_hp) + "/" + str(RTS_HILL_HP), 9, 219, 0x80f0a0, small=True)
            shadow_text("DRAG TO SELECT", 9, 228, 0x8ca0b8, small=True)
        else:
            shadow_text("SELECTED: " + str(len(sel)), 9, 210, 0x62ff90, small=True)
            shadow_text("WRK:" + str(sw) + "  SLD:" + str(ss), 9, 219, 0xe0eef8, small=True)
            shadow_text("R-CLICK ORDER", 9, 228, 0xffdf48, small=True)

        can_w = self.my_food >= RTS_W_COST and pop < RTS_MAX_POP
        rect(96, 206, 68, 30, 0x1b3044 if can_w else 0x181c24)
        draw_outline_rect(96, 206, 68, 30, 0x4ca8ff if can_w else 0x343c48)
        shadow_text("1: WORKER", 101, 210, 0xffffff if can_w else 0x6a7482, small=True)
        shadow_text("50 FOOD", 101, 219, 0xffdf48 if can_w else 0x7a5050, small=True)
        shadow_text("OWN:" + str(self.count_team(0, "worker")), 101, 228, 0x80d8ff, small=True)

        can_s = self.my_food >= RTS_S_COST and pop < RTS_MAX_POP
        rect(168, 206, 68, 30, 0x243448 if can_s else 0x181c24)
        draw_outline_rect(168, 206, 68, 30, 0x62f29c if can_s else 0x343c48)
        shadow_text("2: SOLDIER", 172, 210, 0xffffff if can_s else 0x6a7482, small=True)
        shadow_text("75 FOOD", 172, 219, 0xffdf48 if can_s else 0x7a5050, small=True)
        shadow_text("OWN:" + str(self.count_team(0, "soldier")), 172, 228, 0x62ff90, small=True)

        rect(240, 206, 37, 30, 0x262438)
        draw_outline_rect(240, 206, 37, 30, 0xff8048)
        shadow_text("(A)", 252, 211, 0xffdf48, small=True)
        shadow_text("ARMY", 250, 221, 0xffffff, small=True)

        rect(280, 206, 36, 30, 0x202c38)
        draw_outline_rect(280, 206, 36, 30, 0x52c8ff)
        shadow_text("(Q)", 292, 211, 0x52f2ff, small=True)
        shadow_text("WORK", 290, 221, 0xffffff, small=True)

        if self.banner_t > 0.0:
            bw = min(286, len(self.banner_msg) * 4 + 18)
            bx = int(160 - bw * 0.5)
            rect(bx, 20, bw, 12, 0xd00c121c)
            rect(bx, 20, bw, 2, self.banner_col)
            center_text(self.banner_msg, 24, self.banner_col, small=True)


# ============================================================================
# GAMER MODE GAUNTLET COORDINATOR (3-STAGE STORY MODE)
# ============================================================================

class Gauntlet:
    def __init__(self):
        self.best_score = 0
        self.souls = SoulsStage()
        self.nerf = NerfStage()
        self.rts = RtsStage()
        self.reset_to_title()

    def reset_to_title(self):
        clear_fx()
        stop_sounds()
        mouse_lock(False)
        self.mode = "title"     # title, intro_1, play_1, intro_2, play_2, intro_3, play_3, stage_fail, victory, over
        self.state_t = 0.0
        self.retries = 0
        self.stage_stats = [None, None, None]
        self.total_time = 0.0
        self.total_score = 0
        self.failed_act = 1
        self.souls.reset()

    def begin_campaign(self):
        if challenge_mode():
            seed_rnd(challenge_seed())
        self.retries = 0
        self.stage_stats = [None, None, None]
        self.total_time = 0.0
        self.total_score = 0
        self.enter_intro(1)

    def enter_intro(self, act):
        mouse_lock(False)
        self.mode = "intro_" + str(act)
        self.state_t = 0.0
        safe_sfx("order", 0.78)

    def launch_act(self, act):
        self.state_t = 0.0
        if act == 1:
            self.souls.reset()
            self.mode = "play_1"
        elif act == 2:
            self.nerf.reset()
            self.mode = "play_2"
        else:
            self.rts.reset()
            self.mode = "play_3"

    def finalize_gauntlet(self, won):
        mouse_lock(False)
        self.state_t = 0.0
        s_sum = 0
        t_sum = 0.0
        cleared = 0
        for st in self.stage_stats:
            if st is not None:
                s_sum += st["score"]
                t_sum += st["time"]
                if st["won"]:
                    cleared += 1
        self.total_time = t_sum
        if won:
            speed_b = max(0, int((260.0 - t_sum) * 16.0))
            self.total_score = max(1000, s_sum + 2500 + speed_b - self.retries * 350)
            self.mode = "victory"
            safe_sfx("victory", 0.95)
            detail = "3/3 " + fmt_time(t_sum) + "s"
        else:
            self.total_score = max(0, s_sum - self.retries * 200)
            self.mode = "over"
            safe_sfx("defeat", 0.9)
            detail = str(cleared) + "/3 ACT" + str(self.failed_act)
        if self.total_score > self.best_score:
            self.best_score = self.total_score
        if challenge_mode():
            challenge_submit(int(self.total_score), detail)

    def grade(self):
        sc = self.total_score
        if sc >= 16500:
            return "S+"
        if sc >= 14000:
            return "S"
        if sc >= 11500:
            return "A"
        if sc >= 9000:
            return "B"
        return "C"

    def _continue_pressed(self):
        return self.state_t > 0.45 and (btnp(4) or keyp("space") or keyp("enter") or mouse_btnp(0))

    def update(self, d):
        self.state_t += d

        if self.mode == "title":
            self.souls.update(d, preview=True)
            if self._continue_pressed():
                self.begin_campaign()
            return

        if self.mode == "intro_1":
            if self._continue_pressed():
                self.launch_act(1)
            return
        if self.mode == "intro_2":
            if self._continue_pressed():
                self.launch_act(2)
            return
        if self.mode == "intro_3":
            if self._continue_pressed():
                self.launch_act(3)
            return

        if self.mode == "play_1":
            self.souls.update(d)
            if self.souls.done:
                self.stage_stats[0] = {
                    "won": self.souls.won, "time": self.souls.elapsed,
                    "score": self.souls.score, "hp": self.souls.p_hp,
                    "rolls": self.souls.perfect_dodges,
                }
                if self.souls.won:
                    self.enter_intro(2)
                else:
                    self.failed_act = 1
                    if challenge_mode():
                        self.finalize_gauntlet(False)
                    else:
                        self.mode = "stage_fail"
                        self.state_t = 0.0
            return

        if self.mode == "play_2":
            self.nerf.update(d)
            if self.nerf.done:
                self.stage_stats[1] = {
                    "won": self.nerf.won, "time": self.nerf.elapsed,
                    "score": self.nerf.score, "hp": self.nerf.hp,
                    "acc": self.nerf.accuracy(), "hs": self.nerf.hs_pct(),
                    "kills": self.nerf.kills,
                }
                if self.nerf.won:
                    self.enter_intro(3)
                else:
                    self.failed_act = 2
                    if challenge_mode():
                        self.finalize_gauntlet(False)
                    else:
                        self.mode = "stage_fail"
                        self.state_t = 0.0
            return

        if self.mode == "play_3":
            self.rts.update(d)
            if self.rts.done:
                self.stage_stats[2] = {
                    "won": self.rts.won, "time": self.rts.elapsed,
                    "score": self.rts.score, "hp": self.rts.my_hill_hp,
                    "eff": self.rts.efficiency_pct(), "kills": self.rts.enemies_killed,
                }
                if self.rts.won:
                    self.finalize_gauntlet(True)
                else:
                    self.failed_act = 3
                    if challenge_mode():
                        self.finalize_gauntlet(False)
                    else:
                        self.mode = "stage_fail"
                        self.state_t = 0.0
            return

        if self.mode == "stage_fail":
            if self.state_t > 0.45:
                if btnp(4) or keyp("space") or keyp("enter") or mouse_btnp(0):
                    self.retries += 1
                    self.launch_act(self.failed_act)
                elif keyp("r"):
                    self.begin_campaign()
            return

        if self.mode in ("victory", "over"):
            if not challenge_mode() and self.state_t > 0.7:
                if btnp(4) or keyp("space") or keyp("enter") or mouse_btnp(0):
                    self.begin_campaign()

    def _draw_story_card(self, act):
        cls(0x0b101a)
        now = t()
        # Subtle animated background grid lines
        for i in range(0, 320, 20):
            rect(i, 0, 1, 240, 0x121c2c)
        for j in range(0, 240, 20):
            rect(0, j, 320, 1, 0x121c2c)

        # Header card
        col = 0xffdf48 if act == 1 else (0xff7818 if act == 2 else 0x52ff78)
        rect(16, 12, 288, 38, 0xe8101828)
        rect(16, 12, 288, 3, col)
        draw_outline_rect(16, 12, 288, 38, 0x2c425e)
        center_text("GAMER MODE STORY - ACT " + str(act) + " OF 3", 19, 0x52f2ff, small=True)

        if act == 1:
            center_text("ACT 1: POOL NOODLE SOULS", 30, 0xffdf48)
            # Mini pixel diorama: Ant-Hill Kid vs Dad!
            rect(28, 58, 264, 56, 0x182638)
            draw_outline_rect(28, 58, 264, 56, 0x385878)
            rect(30, 96, 260, 16, 0x469844)
            # Kid + ant hill backpack + cyan noodle
            bob = int(math.sin(now * 5.0) * 2)
            rect(88, 76 + bob, 14, 18, 0xf4b628)
            rect(74, 78 + bob, 14, 14, 0x84522a)
            rect(90, 66 + bob, 10, 10, 0xf2c29b)
            rect(89, 64 + bob, 12, 4, 0xd83232)
            rect(104, 72 + bob, 26, 4, 0x26e8ff)
            # Dad with brown hair & gleaming glasses
            rect(206, 68, 20, 26, 0x2c74a8)
            rect(208, 56, 16, 14, 0xf2c098)
            rect(207, 54, 18, 5, 0x5c3820)
            rect(206, 61, 6, 4, 0xfff078 if int(now * 6) % 2 == 0 else 0xc8f4ff)
            rect(214, 61, 6, 4, 0xfff078 if int(now * 6) % 2 == 0 else 0xc8f4ff)
            shadow_text("VS", 152, 74, 0xff5258)

            rect(16, 122, 288, 68, 0xe8101828)
            draw_outline_rect(16, 122, 288, 68, 0x2c425e)
            center_text("YOUR ANT HILL BACKPACK IS STRAPPED TIGHT.", 130, 0xe4eef8, small=True)
            center_text("DAD BLOCKS THE GATE WITH TICKLE FURY!", 141, 0xe4eef8, small=True)
            center_text("BONK HIM WITH THE POOL NOODLE TO CLAIM HIS BLASTER.", 152, 0xffdf48, small=True)
            center_text("WASD: MOVE   SPACE: ROLL   LMB: LIGHT   RMB: HEAVY", 170, 0x62f29c, small=True)

        elif act == 2:
            center_text("ACT 2: NERF STREET FPS", 30, 0xff8c28)
            st1 = self.stage_stats[0]
            # Act 1 Clear stamp + recap
            rect(24, 56, 272, 34, 0x162434)
            draw_outline_rect(24, 56, 272, 34, 0x52ff78)
            center_text("ACT 1 CLEAR!  DAD DROPPED HIS NERF BLASTER!", 62, 0x62f29c, small=True)
            if st1 is not None:
                rec = "TIME " + fmt_time(st1["time"]) + "s   HP " + str(st1["hp"]) + "   SCORE +" + str(st1["score"])
                center_text(rec, 75, 0xffdf48, small=True)

            # Story & controls card
            rect(16, 98, 288, 92, 0xe8101828)
            draw_outline_rect(16, 98, 288, 92, 0x2c425e)
            # Mini blue/orange Nerf blaster icon
            rect(128, 108, 54, 14, 0x1d5ec8)
            rect(116, 111, 14, 8, 0xff6e14)
            rect(136, 115, 36, 4, 0xffd228)
            rect(144, 122, 10, 12, 0xff6e14)

            center_text("SPRINT DOWN MAPLE STREET TO THE GIANT ANT HILL!", 140, 0xe4eef8, small=True)
            center_text("NEIGHBORHOOD KIDS ARE PEEKING BEHIND EVERY CAR.", 151, 0xe4eef8, small=True)
            center_text("CLICK HEADS FOR 1-TAP HEADSHOTS!", 162, 0xffdf48, small=True)
            center_text("MOUSE: AIM  WASD: MOVE  LMB: SHOOT  R/RMB: RELOAD", 176, 0x52f2ff, small=True)

        else:
            center_text("ACT 3: ANT HILL RTS FINALE", 30, 0x62ff90)
            st2 = self.stage_stats[1]
            rect(24, 56, 272, 34, 0x162434)
            draw_outline_rect(24, 56, 272, 34, 0x52ff78)
            center_text("ACT 2 CLEAR!  MAPLE STREET CONQUERED!", 62, 0x62f29c, small=True)
            if st2 is not None:
                rec = "TIME " + fmt_time(st2["time"]) + "s  ACC " + str(st2["acc"]) + "%  HS " + str(st2["hs"]) + "%  +" + str(st2["score"])
                center_text(rec, 75, 0xffdf48, small=True)

            rect(16, 98, 288, 92, 0xe8101828)
            draw_outline_rect(16, 98, 288, 92, 0x2c425e)
            # Mini Blue Hill vs Watermelon vs Red Hill icon
            rect(56, 112, 26, 18, 0x8a5832)
            rect(65, 106, 8, 6, 0x2898ff)
            rect(150, 114, 20, 12, 0xff4668)
            rect(150, 124, 20, 4, 0x268838)
            rect(238, 112, 26, 18, 0x7a4230)
            rect(247, 106, 8, 6, 0xff3c38)

            center_text("YOU REACHED THE GIANT ANT HILL JUST IN TIME!", 138, 0xe4eef8, small=True)
            center_text("RIVAL RED ANTS ARE SWARMING YOUR QUEEN.", 149, 0xe4eef8, small=True)
            center_text("GATHER FOOD, SPAWN SOLDIERS, DESTROY THE RED HILL!", 160, 0xffdf48, small=True)
            center_text("L-DRAG: BOX-SELECT  R-CLICK: ORDER  1/2: SPAWN", 175, 0x52f2ff, small=True)

        pulse = (int(now * 3.0) % 2) == 0
        ready = self.state_t > 0.45
        p_col = (0xffdf48 if pulse else 0xc89a24) if ready else 0x586678
        center_text("CLICK OR PRESS SPACE TO BEGIN ACT " + str(act), 208, p_col)

    def draw(self):
        now = t()

        if self.mode == "title":
            self.souls.draw(show_hud=False)
            rect(0, 0, 320, 240, 0x50080e18)
            rect(18, 10, 284, 56, 0xe80c1422)
            rect(18, 10, 284, 3, 0xffdf48)
            rect(18, 64, 284, 2, 0x52f2ff)
            center_text("3-STAGE CONTINUOUS STORY MODE", 16, 0x52f2ff, small=True)
            ttl = "GAMER MODE GAUNTLET"
            tx = center_x(ttl)
            text(ttl, tx + 1, 28, 0x101622)
            text(ttl, tx, 27, 0xffdf48)
            center_text("BACKYARD SOULS -> STREET FPS -> ANT HILL RTS", 49, 0xe4eef8, small=True)

            # 3 Act roadmap badges
            acts = (
                ("ACT 1", "POOL NOODLE", "SOULS", 0x52f2ff),
                ("ACT 2", "NERF STREET", "FPS", 0xff8c28),
                ("ACT 3", "ANT HILL", "RTS", 0x62ff90),
            )
            for i, a in enumerate(acts):
                ax = 18 + i * 98
                rect(ax, 122, 88, 38, 0xd80c1422)
                rect(ax, 122, 88, 2, a[3])
                draw_outline_rect(ax, 122, 88, 38, 0x2e4662)
                shadow_text(a[0], ax + 28, 128, a[3], small=True)
                shadow_text(a[1], ax + 44 - len(a[1]) * 2, 138, 0xffffff, small=True)
                shadow_text(a[2], ax + 44 - len(a[2]) * 2, 148, 0xffdf48, small=True)

            rect(18, 170, 284, 58, 0xe80c1422)
            rect(18, 170, 284, 2, 0xffdf48)
            center_text("SCORED ON SPEED + HP + ACCURACY + EFFICIENCY", 178, 0xc8def4, small=True)
            pulse = (int(now * 3.0) % 2) == 0
            center_text("CLICK OR PRESS SPACE TO START", 194, 0xffdf48 if pulse else 0xc89a24)
            if self.best_score > 0:
                center_text("BEST GAUNTLET: " + str(self.best_score), 213, 0x62f29c, small=True)
            return

        if self.mode == "intro_1":
            self._draw_story_card(1)
            return
        if self.mode == "intro_2":
            self._draw_story_card(2)
            return
        if self.mode == "intro_3":
            self._draw_story_card(3)
            return

        if self.mode == "play_1":
            self.souls.draw(show_hud=True)
            rect(130, 6, 62, 12, 0xb80a101c)
            draw_outline_rect(130, 6, 62, 12, 0x52f2ff)
            center_text("ACT 1/3", 9, 0xffdf48, small=True)
            return

        if self.mode == "play_2":
            self.nerf.draw()
            rect(158, 4, 62, 12, 0xb80a101c)
            draw_outline_rect(158, 4, 62, 12, 0xff8c28)
            shadow_text("ACT 2/3", 174, 7, 0xffdf48, small=True)
            return

        if self.mode == "play_3":
            self.rts.draw()
            return

        if self.mode == "stage_fail":
            cls(0x0b0e16)
            rect(24, 42, 272, 152, 0xec101624)
            rect(24, 42, 272, 3, 0xff4858)
            draw_outline_rect(24, 42, 272, 152, 0x4c2430)
            center_text("ACT " + str(self.failed_act) + " FAILED!", 56, 0xff5262)
            names = ("POOL NOODLE SOULS", "NERF STREET FPS", "ANT HILL RTS")
            center_text(names[self.failed_act - 1], 76, 0xffdf48, small=True)
            center_text("DON'T GIVE UP ON THE GIANT ANT HILL!", 98, 0xd8e8f8, small=True)
            pulse = (int(now * 3.0) % 2) == 0
            center_text("SPACE / CLICK: RETRY ACT (-350)", 126, 0x62f29c if pulse else 0x3aa868)
            center_text("PRESS R: RESTART FULL GAUNTLET", 154, 0x80d8ff, small=True)
            return

        # Victory or Challenge Over scorecard
        cls(0x0a101a)
        for i in range(0, 320, 24):
            rect(i, 0, 1, 240, 0x121c2c)
        won = (self.mode == "victory")
        bcol = 0xffdf48 if won else 0xff4858
        rect(14, 14, 292, 212, 0xf00e1624)
        rect(14, 14, 292, 3, bcol)
        draw_outline_rect(14, 14, 292, 212, 0x304868)

        if won:
            center_text("GAMER MODE COMPLETE!", 24, 0xffdf48)
            center_text("RANK " + self.grade() + "   TOTAL SCORE: " + str(self.total_score), 42, 0x62ff90)
        else:
            center_text("GAUNTLET RUN ENDED", 24, 0xff5262)
            center_text("SCORE: " + str(self.total_score), 42, 0xffdf48)

        center_text("TOTAL TIME: " + fmt_time(self.total_time) + "s   RETRIES: " + str(self.retries), 59, 0x80e8ff, small=True)

        # Per-Act Breakdown
        labels = ("ACT 1 SOULS", "ACT 2 NERF", "ACT 3 RTS")
        for i in range(3):
            ry = 76 + i * 32
            rect(24, ry, 272, 26, 0x162234)
            st = self.stage_stats[i]
            ac = 0x52ff78 if (st is not None and st["won"]) else 0x586878
            draw_outline_rect(24, ry, 272, 26, ac)
            shadow_text(labels[i], 30, ry + 4, 0xffdf48 if st is not None else 0x6a7888, small=True)
            if st is None:
                shadow_text("NOT REACHED", 140, ry + 10, 0x6a7888, small=True)
            else:
                shadow_text(fmt_time(st["time"]) + "s", 112, ry + 4, 0xffffff, small=True)
                shadow_text("+" + str(st["score"]) + " PTS", 224, ry + 4, 0x62ff90 if st["won"] else 0xff8068, small=True)
                if i == 0:
                    sub = "HP LEFT: " + str(st["hp"]) + "   PERFECT ROLLS: " + str(st["rolls"])
                elif i == 1:
                    sub = "ACC: " + str(st["acc"]) + "%   HS: " + str(st["hs"]) + "%   KIDS: " + str(st["kills"])
                else:
                    sub = "QUEEN HP: " + str(st["hp"]) + "   EFF: " + str(st["eff"]) + "%   KILLS: " + str(st["kills"])
                shadow_text(sub, 30, ry + 15, 0xa8c8e8, small=True)

        if won:
            center_text("DAD BONKED. STREET CLEARED. COLONY CROWNED!", 178, 0x62f29c, small=True)
        if not challenge_mode():
            pulse = (int(now * 3.0) % 2) == 0
            center_text("CLICK OR SPACE TO PLAY AGAIN", 196, 0xffdf48 if pulse else 0xc89a24)


# ============================================================================
# PYX ENTRY POINTS
# ============================================================================

gauntlet = None


def _init():
    global gauntlet
    gauntlet = Gauntlet()


def _update():
    if gauntlet is not None:
        gauntlet.update(min(dt(), 0.05))


def _draw():
    if gauntlet is not None:
        gauntlet.draw()
