# Builds the outbreak disc's character and weapon models (discs/outbreak/models/*.txt).
#
#   python tools/outbreak/build_models.py
#
# Writing them from a script keeps mirrored limbs, pivots and animation keys consistent and easy to tweak;
# the results open in the MODEL tab like any hand-made model.
#
# Conventions (same as the MODEL tab): models face -Z, feet at y = 0, the character's right is +X.
# Turning a hanging limb by +X swings it forward.
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "discs", "outbreak", "models")


class Model:
    def __init__(self):
        self.parts, self.groups, self.anims = [], [], []

    def box(self, x, y, z, w, h, d, color, group="-", shape="box", rot=(0, 0, 0), tex="-"):
        self.parts.append((shape, x, y, z, w, h, d, rot, color, tex, group))

    def pair(self, x, *a, group="-", sided=False, **k):
        """The same part on both sides (x is the right-hand, +X, one). sided=True puts them in group_r / group_l."""
        self.box(x, *a, group=group + "_r" if sided else group, **k)
        self.box(-x, *a, group=group + "_l" if sided else group, **k)

    def group(self, name, pivot, parent="-"):
        self.groups.append((name, pivot, parent))

    def anim(self, name, length, loop, keys):
        """keys: {group: [(time, (rx, ry, rz), (ox, oy, oz)), ...]}"""
        self.anims.append((name, length, loop, keys))

    def save(self, name):
        lines = ["pyxmodel 1"]
        for s, x, y, z, w, h, d, r, c, t, g in self.parts:
            lines.append(f"part {s} {x:g} {y:g} {z:g} {w:g} {h:g} {d:g} {r[0]:g} {r[1]:g} {r[2]:g} {c:06x} {t} {g}")
        for n, p, par in self.groups:
            lines.append(f"group {n} {p[0]:g} {p[1]:g} {p[2]:g} {par}")
        for n, length, loop, keys in self.anims:
            lines.append(f"anim {n} {length:g} {1 if loop else 0}")
            for g, ks in keys.items():
                for k in ks:
                    t, r = k[0], k[1]
                    o = k[2] if len(k) > 2 else (0, 0, 0)
                    lines.append(f"key {n} {g} {t:g} {r[0]:g} {r[1]:g} {r[2]:g} {o[0]:g} {o[1]:g} {o[2]:g}")
        os.makedirs(OUT, exist_ok=True)
        with open(os.path.join(OUT, name + ".txt"), "w", newline="\n") as f:
            f.write("\n".join(lines) + "\n")


# ---- forward kinematics, matching raymath (row vectors: v' = v * M, chains apply left to right) ----
import math, random


def mat_mul(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def mat_translate(x, y, z):
    return [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [x, y, z, 1]]


def mat_rotate_xyz(rx, ry, rz):  # degrees; a straight port of raymath's MatrixRotateXYZ
    cz, sz = math.cos(-math.radians(rz)), math.sin(-math.radians(rz))
    cy, sy = math.cos(-math.radians(ry)), math.sin(-math.radians(ry))
    cx, sx = math.cos(-math.radians(rx)), math.sin(-math.radians(rx))
    m = [0.0] * 16
    m[0], m[1], m[2] = cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx
    m[4], m[5], m[6] = sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx
    m[8], m[9], m[10] = -sy, cy * sx, cy * cx
    m[15] = 1
    return [[m[0], m[1], m[2], 0], [m[4], m[5], m[6], 0], [m[8], m[9], m[10], 0], [0, 0, 0, 1]]


def apply(v, M, w=1):
    return tuple(v[0] * M[0][j] + v[1] * M[1][j] + v[2] * M[2][j] + w * M[3][j] for j in range(3))


def local(pivot, rot):
    return mat_mul(mat_mul(mat_translate(-pivot[0], -pivot[1], -pivot[2]), mat_rotate_xyz(*rot)), mat_translate(*pivot))


def solve_arm(shoulder, elbow, wrist, target, aim=None, up=None, elbow_out=1, seed=1, near=None):
    """Angles for arm (rx, ry, rz), forearm (rx, 0, 0) and hand (rx, ry, rz) so the wrist reaches `target`,
    the hand's -Y points along `aim` and its -Z along `up` (both optional), elbow kept down and out.
    Pivots are the rest-pose joint positions. near: a previous solution (the 7 angles) to stay close to, so
    a run of solves along a path moves smoothly instead of jumping between different ways to reach."""
    rnd = random.Random(seed)

    def chain(v):
        a, f, h = (v[0], v[1], v[2]), (v[3], 0, 0), (v[4], v[5], v[6])
        Ma, Mf, Mh = local(shoulder, a), local(elbow, f), local(wrist, h)
        M_f = mat_mul(Mf, Ma)
        M_h = mat_mul(Mh, M_f)
        return apply(elbow, Ma), apply(wrist, M_f), M_h

    def cost(v):
        e, w, Mh = chain(v)
        c = sum((w[i] - target[i]) ** 2 for i in range(3)) * 400
        c += max(0, e[1] - (shoulder[1] - 0.12)) * 30            # elbow below the shoulder
        c += max(0, -(e[0] - shoulder[0] * 0.6) * elbow_out) * 20  # and out to the side
        if aim:
            d = apply((0, -1, 0), Mh, 0)
            c += (1 - sum(d[i] * aim[i] for i in range(3))) * 4
        if up:
            d = apply((0, 0, -1), Mh, 0)
            c += (1 - sum(d[i] * up[i] for i in range(3))) * 2
        c += sum(x * x for x in v) * 1e-6
        if near:
            c += sum((v[i] - near[i]) ** 2 for i in range(7)) * 2e-4
        return c

    best, bc = None, 1e9
    if near:
        best, bc = list(near), cost(near)
    for _ in range(0 if near else 300):
        v = [rnd.uniform(-40, 120), rnd.uniform(-60, 60), rnd.uniform(-60, 60), rnd.uniform(0, 130),
             rnd.uniform(-90, 90), rnd.uniform(-90, 90), rnd.uniform(-90, 90)]
        c = cost(v)
        if c < bc:
            best, bc = v, c
    step = 16.0
    while step > 0.05:
        improved = False
        for i in range(7):
            for dlt in (step, -step):
                v = best[:]
                v[i] += dlt
                c = cost(v)
                if c < bc:
                    best, bc, improved = v, c, True
        if not improved:
            step /= 2
    e, w, _ = chain(best)
    err = math.dist(w, target)
    r = [round(x, 1) for x in best]
    return (r[0], r[1], r[2]), (r[3], 0, 0), (r[4], r[5], r[6]), err, best


def lr(keys):
    """Expand {"thigh": ...} into thigh_r and thigh_l, where a value is (right keys, left keys)."""
    out = {}
    for g, v in keys.items():
        if isinstance(v, tuple):
            out[g + "_r"], out[g + "_l"] = v
        else:
            out[g] = v
    return out


# ------------------------------------------------------------------------------------- the survivor
def survivor():
    m = Model()
    SKIN, HAIR = 0xc8946c, 0x3a2a20
    JACKET, JACKET_D = 0x56603e, 0x434b30
    SHIRT, JEANS, JEANS_D = 0x8c8478, 0x3c4a62, 0x313d52
    BOOT, PACK, STRAP = 0x3a2e26, 0x6a5038, 0x4a3828

    # hips: the root everything hangs off
    # The body is bare (skin and underwear, boots and the backpack): what's worn is drawn on top of it, as the
    # clothing models from clothes() attached to these groups.
    UNDIES = 0x5a6274
    m.group("hips", (0, 0.95, 0))
    m.box(0, 0.95, 0, 0.35, 0.17, 0.21, UNDIES, "hips")
    # legs: thigh -> shin (knee), boots
    for side, sx in (("r", 0.1), ("l", -0.1)):
        m.group("thigh_" + side, (sx, 0.92, 0), "hips")
        m.group("shin_" + side, (sx, 0.5, 0), "thigh_" + side)
        m.box(sx, 0.71, 0, 0.14, 0.42, 0.16, SKIN, "thigh_" + side)
        m.box(sx, 0.29, 0, 0.12, 0.42, 0.14, SKIN, "shin_" + side)
        m.box(sx, 0.06, -0.035, 0.15, 0.12, 0.27, BOOT, "shin_" + side)
    # torso. Kept inside every garment's box on all sides (clothes are drawn over it, and a face level with
    # the cloth's would show through). Backpacks are worn things too (clothes(): daypack, pack30, pack60).
    m.group("torso", (0, 1.02, 0), "hips")
    m.box(0, 1.26, 0, 0.4, 0.46, 0.22, SKIN, "torso")
    # head
    m.group("head", (0, 1.52, 0), "torso")
    m.box(0, 1.53, 0, 0.1, 0.12, 0.1, SKIN, "head")                # neck
    m.box(0, 1.68, -0.005, 0.22, 0.25, 0.23, SKIN, "head")
    m.box(0, 1.8, 0.015, 0.24, 0.07, 0.25, HAIR, "head")           # hair on top
    m.box(0, 1.7, 0.11, 0.24, 0.2, 0.04, HAIR, "head")             # back of the hair
    m.pair(0.115, 1.72, 0.03, 0.02, 0.12, 0.17, HAIR, group="head")      # sides
    m.pair(0.05, 1.69, -0.118, 0.04, 0.025, 0.01, 0x202020, group="head")  # eyes
    m.box(0, 1.65, -0.125, 0.035, 0.05, 0.03, 0xb88460, "head")    # nose
    m.box(0, 1.585, -0.118, 0.08, 0.015, 0.01, 0x8a5a48, "head")   # mouth
    # arms: upper -> forearm -> hand (hand_r holds weapons)
    for side, sx in (("r", 0.27), ("l", -0.27)):
        m.group("arm_" + side, (sx, 1.45, 0), "torso")
        m.group("forearm_" + side, (sx, 1.16, 0), "arm_" + side)
        m.group("hand_" + side, (sx, 0.88, 0), "forearm_" + side)
        m.box(sx, 1.3, 0, 0.11, 0.28, 0.12, SKIN, "arm_" + side)
        m.box(sx, 1.02, 0, 0.1, 0.27, 0.11, SKIN, "forearm_" + side)
        m.box(sx, 0.83, 0, 0.09, 0.1, 0.1, SKIN, "hand_" + side)

    # --- animations ---------------------------------------------------------------------
    m.anim("idle", 3.0, True, lr({
        "torso": [(0, (0, 0, 0)), (1.5, (-2, 0, 0), (0, 0.006, 0))],
        "head": [(0, (0, 0, 0)), (1.5, (2, 4, 0))],
        "arm": ([(0, (4, 0, 4))], [(0, (4, 0, -4))]),
        "forearm": ([(0, (12, 0, 0))], [(0, (12, 0, 0))]),
    }))
    # walk: 0.9 s per two steps; knees bend as the leg passes under the body
    T = 0.9
    m.anim("walk", T, True, lr({
        "hips": [(0, (0, 0, 0)), (T / 4, (0, 0, 0), (0, 0.025, 0)), (T / 2, (0, 0, 0)), (3 * T / 4, (0, 0, 0), (0, 0.025, 0))],
        "thigh": ([(0, (26, 0, 0)), (T / 2, (-24, 0, 0))], [(0, (-24, 0, 0)), (T / 2, (26, 0, 0))]),
        "shin": ([(0, (-6, 0, 0)), (T / 4, (-4, 0, 0)), (T / 2, (-10, 0, 0)), (3 * T / 4, (-42, 0, 0))],
                 [(0, (-10, 0, 0)), (T / 4, (-42, 0, 0)), (T / 2, (-6, 0, 0)), (3 * T / 4, (-4, 0, 0))]),
        "torso": [(0, (3, 4, 0)), (T / 2, (3, -4, 0))],
        "arm": ([(0, (-22, 0, 4)), (T / 2, (24, 0, 4))], [(0, (24, 0, -4)), (T / 2, (-22, 0, -4))]),
        "forearm": ([(0, (10, 0, 0)), (T / 2, (30, 0, 0))], [(0, (30, 0, 0)), (T / 2, (10, 0, 0))]),
    }))
    # run: longer strides, more knee, leaning in
    T = 0.6
    m.anim("run", T, True, lr({
        "hips": [(0, (0, 0, 0)), (T / 4, (0, 0, 0), (0, 0.06, 0)), (T / 2, (0, 0, 0)), (3 * T / 4, (0, 0, 0), (0, 0.06, 0))],
        "thigh": ([(0, (48, 0, 0)), (T / 2, (-36, 0, 0))], [(0, (-36, 0, 0)), (T / 2, (48, 0, 0))]),
        "shin": ([(0, (-20, 0, 0)), (T / 4, (-10, 0, 0)), (T / 2, (-30, 0, 0)), (3 * T / 4, (-90, 0, 0))],
                 [(0, (-30, 0, 0)), (T / 4, (-90, 0, 0)), (T / 2, (-20, 0, 0)), (3 * T / 4, (-10, 0, 0))]),
        "torso": [(0, (12, 7, 0)), (T / 2, (12, -7, 0))],
        "head": [(0, (-8, 0, 0))],
        "arm": ([(0, (-40, 0, 6)), (T / 2, (45, 0, 6))], [(0, (45, 0, -6)), (T / 2, (-40, 0, -6))]),
        "forearm": ([(0, (60, 0, 0)), (T / 2, (80, 0, 0))], [(0, (80, 0, 0)), (T / 2, (60, 0, 0))]),
    }))
    # --- upper-body poses, played as a layer over idle/walk/run -----------------------------
    # Solved from where the hands should be (see solve_arm). Joints at rest: shoulder, elbow, wrist.
    R_SH, R_EL, R_WR = (0.27, 1.45, 0), (0.27, 1.16, 0), (0.27, 0.88, 0)
    L_SH, L_EL, L_WR = (-0.27, 1.45, 0), (-0.27, 1.16, 0), (-0.27, 0.88, 0)
    FWD, UP = (0, 0, -1), (0, 1, 0)

    def pose(name, right, left, head=(0, 0, 0)):
        keys = {"head": [(0, head)]}
        for side, (sh, el, wr), spec in (("r", (R_SH, R_EL, R_WR), right), ("l", (L_SH, L_EL, L_WR), left)):
            a, f, h, err, _ = solve_arm(sh, el, wr, spec["at"], spec.get("aim"), spec.get("up"),
                                        elbow_out=1 if side == "r" else -1)
            if err > 0.03:
                print(f"  {name} {side}: hand misses by {err:.2f} m")
            keys["arm_" + side] = [(0, a)]
            keys["forearm_" + side] = [(0, f)]
            keys["hand_" + side] = [(0, h)]
        m.anim(name, 1, True, keys)

    # rifle: right hand on the grip under the cheek, stock in the shoulder, left hand under the handguard
    pose("aim_rifle", {"at": (0.14, 1.36, -0.24), "aim": FWD, "up": UP},
         {"at": (0.05, 1.31, -0.42)}, head=(6, 0, 0))
    # pistol: both arms out at eye level, left hand cupping the right
    pose("aim_pistol", {"at": (0.06, 1.44, -0.5), "aim": FWD, "up": UP},
         {"at": (0.0, 1.4, -0.46)})
    # carrying: muzzle down and forward, relaxed
    down = (0, -0.6, -0.8)
    pose("carry_rifle", {"at": (0.18, 1.12, -0.2), "aim": down, "up": (0, 0.8, -0.6)},
         {"at": (-0.02, 1.06, -0.32)})
    pose("carry_pistol", {"at": (0.24, 1.0, -0.16), "aim": (0, -0.7, -0.7), "up": (0, 0.7, -0.7)},
         {"at": (-0.27, 0.92, -0.04)})

    # --- two-handed melee (bat, axe, crowbar all share these) ---------------------------------
    # The weapon hangs off the right hand along its "aim"; the left hand holds the handle just below it,
    # towards the knob. "up" is where the weapon's -Z (an axe's blade) faces.
    def norm(v):
        L = math.sqrt(sum(x * x for x in v))
        return tuple(x / L for x in v)

    def two_hand(at, aim, up, grip=0.11):
        aim = norm(aim)
        left = tuple(at[i] - aim[i] * grip for i in range(3))
        return {"at": at, "aim": aim, "up": norm(up)}, {"at": left}

    def solve_keys(name, spec, seed=1, near=None):
        out, raw = [], []
        for i, (side, (sh, el, wr), sp) in enumerate((("r", (R_SH, R_EL, R_WR), spec[0]),
                                                       ("l", (L_SH, L_EL, L_WR), spec[1]))):
            a, f, h, err, v = solve_arm(sh, el, wr, sp["at"], sp.get("aim"), sp.get("up"),
                                        elbow_out=1 if side == "r" else -1, seed=seed, near=near[i] if near else None)
            if err > 0.04:
                print(f"  {name} {side}: hand misses by {err:.2f} m")
            out.append((a, f, h))
            raw.append(v)
        return out, raw

    MELEE_CARRY = two_hand((0.17, 1.2, -0.27), (0.12, 0.85, 0.5), (0, 0.5, -0.85))
    (r, l), carry_raw = solve_keys("carry_melee", MELEE_CARRY)
    m.anim("carry_melee", 1, True, {"arm_r": [(0, r[0])], "forearm_r": [(0, r[1])], "hand_r": [(0, r[2])],
                                    "arm_l": [(0, l[0])], "forearm_l": [(0, l[1])], "hand_l": [(0, l[2])]})
    # the swing: wind up over the right shoulder, sweep across at head height, follow through to the left.
    # Hands are given in the torso's own frame; the torso's twist (ry) carries them round the body.
    SWING = [
        # time, hands (right at, weapon aim, blade faces), torso (rx, ry, rz), head
        (0.0, MELEE_CARRY, (0, 0, 0), (0, 0, 0)),
        (0.2, two_hand((0.24, 1.5, 0.04), (0.45, 0.55, 0.7), (0.3, 0.6, -0.75)), (4, -38, 4), (0, 30, 0)),
        (0.3, two_hand((0.26, 1.38, -0.28), (0.85, 0.1, -0.5), (-0.5, 0.0, -0.85)), (-4, -16, 0), (0, 14, 0)),
        (0.36, two_hand((0.1, 1.32, -0.44), (0.1, 0.05, -1), (-1, 0, -0.1)), (-8, 8, -2), (0, -6, 0)),
        (0.46, two_hand((-0.12, 1.28, -0.36), (-0.8, -0.05, -0.6), (-0.6, 0, 0.8)), (-8, 34, -4), (0, -26, 0)),
        (0.58, two_hand((-0.16, 1.2, -0.26), (-0.9, -0.3, -0.1), (0, 0, 1)), (-4, 40, -4), (0, -26, 0)),
        (0.85, MELEE_CARRY, (0, 0, 0), (0, 0, 0)),
    ]
    # Solved every 1/40 s along the way (hand positions and directions blended between the keys above), each
    # solve starting from the last, so the joints turn smoothly rather than flipping between solutions.
    def lerp(a, b, k):
        return tuple(a[i] + (b[i] - a[i]) * k for i in range(len(a)))

    keys = {}
    near = carry_raw
    STEP = 0.025
    n = int(round(SWING[-1][0] / STEP))
    for j in range(n + 1):
        tk = j * STEP
        i = 0
        while i < len(SWING) - 2 and SWING[i + 1][0] <= tk:
            i += 1
        (t0, s0, to0, h0), (t1, s1, to1, h1) = SWING[i], SWING[i + 1]
        k = min(1.0, max(0.0, (tk - t0) / (t1 - t0)))
        k = k * k * (3 - 2 * k)  # ease in and out of each key
        right = {"at": lerp(s0[0]["at"], s1[0]["at"], k), "aim": norm(lerp(s0[0]["aim"], s1[0]["aim"], k)),
                 "up": norm(lerp(s0[0]["up"], s1[0]["up"], k))}
        spec = (right, {"at": tuple(right["at"][q] - right["aim"][q] * 0.11 for q in range(3))})
        (r, l), near = solve_keys("swing_melee@%.3f" % tk, spec, near=near)
        for g, v in (("arm_r", r[0]), ("forearm_r", r[1]), ("hand_r", r[2]), ("arm_l", l[0]), ("forearm_l", l[1]),
                     ("hand_l", l[2]), ("torso", lerp(to0, to1, k)), ("head", lerp(h0, h1, k))):
            keys.setdefault(g, []).append((round(tk, 3), v))
    m.anim("swing_melee", SWING[-1][0], False, keys)
    m.save("survivor")


# ------------------------------------------------------------------------------------- zombies
# Same skeleton as the survivor (so the group names match), grey-green skin, torn and bloodied clothes.
# A few outfits, so a crowd isn't all twins.
ZOMBIE_OUTFITS = {
    "zombie_a": (0x7a8a6c, 0x6a3a34, 0x553028, 0x3c4a62, 0x313d52, 0x2e2a26),   # red tee, jeans
    "zombie_b": (0x8a8c78, 0x4a5868, 0x3c4856, 0x5a5048, 0x4a4238, 0x24201c),   # blue hoodie, cords
    "zombie_c": (0x86907a, 0xb8b0a0, 0x9a9280, 0x2c2c30, 0x222226, 0x1c1a18),   # white shirt, black slacks
}


def zombie(name):
    m = Model()
    SKIN, TOP, TOP_D, PANTS, PANTS_D, SHOE = ZOMBIE_OUTFITS[name]
    SKIN_D, BLOOD, BLOOD_D, HAIR = 0x5e6a52, 0x6a1414, 0x420c0c, 0x2a2620

    m.group("hips", (0, 0.95, 0))
    m.box(0, 0.95, 0, 0.36, 0.18, 0.22, PANTS, "hips")
    for side, sx in (("r", 0.1), ("l", -0.1)):
        m.group("thigh_" + side, (sx, 0.92, 0), "hips")
        m.group("shin_" + side, (sx, 0.5, 0), "thigh_" + side)
        m.box(sx, 0.71, 0, 0.16, 0.44, 0.18, PANTS, "thigh_" + side)
        m.box(sx, 0.29, 0, 0.14, 0.42, 0.16, PANTS_D, "shin_" + side)
        m.box(sx, 0.06, -0.035, 0.15, 0.12, 0.27, SHOE, "shin_" + side)
    m.box(0.1, 0.62, -0.091, 0.1, 0.12, 0.01, BLOOD_D, "thigh_r")    # a stain on one knee
    m.box(-0.1, 0.18, -0.081, 0.08, 0.1, 0.01, SKIN_D, "shin_l")     # torn trouser leg

    m.group("torso", (0, 1.02, 0), "hips")
    m.box(0, 1.27, 0, 0.4, 0.5, 0.23, TOP, "torso")
    m.box(0, 1.06, 0.01, 0.38, 0.08, 0.22, TOP_D, "torso")           # ragged hem
    m.box(0.08, 1.33, -0.118, 0.16, 0.2, 0.01, BLOOD, "torso")       # blood down the front
    m.box(0.05, 1.18, -0.118, 0.07, 0.12, 0.01, BLOOD_D, "torso")
    m.box(-0.1, 1.2, 0.118, 0.1, 0.14, 0.01, SKIN_D, "torso")        # a tear in the back

    m.group("head", (0, 1.52, 0), "torso")
    m.box(0, 1.55, 0, 0.1, 0.08, 0.1, SKIN_D, "head")                # neck
    m.box(0, 1.68, -0.005, 0.22, 0.25, 0.23, SKIN, "head")
    m.box(0, 1.8, 0.03, 0.2, 0.05, 0.2, HAIR, "head")                # thin, patchy hair
    m.box(0.06, 1.71, 0.11, 0.1, 0.16, 0.03, HAIR, "head")
    m.pair(0.05, 1.69, -0.118, 0.05, 0.035, 0.01, 0x1a0c0c, group="head")   # sunken eyes
    m.pair(0.05, 1.69, -0.121, 0.015, 0.015, 0.01, 0xc8b860, group="head")  # pale yellow glint
    m.box(0, 1.585, -0.118, 0.1, 0.05, 0.01, 0x2a0a0a, "head")       # gaping mouth
    m.box(0, 1.56, -0.12, 0.06, 0.03, 0.01, BLOOD, "head")           # chin

    for side, sx in (("r", 0.27), ("l", -0.27)):
        m.group("arm_" + side, (sx, 1.45, 0), "torso")
        m.group("forearm_" + side, (sx, 1.16, 0), "arm_" + side)
        m.group("hand_" + side, (sx, 0.88, 0), "forearm_" + side)
        m.box(sx, 1.33, 0, 0.12, 0.26, 0.14, TOP, "arm_" + side)     # short sleeve
        m.box(sx, 1.12, 0, 0.1, 0.18, 0.11, SKIN, "arm_" + side)
        m.box(sx, 1.03, 0, 0.1, 0.27, 0.11, SKIN, "forearm_" + side)
        m.box(sx, 0.83, 0, 0.09, 0.1, 0.1, SKIN_D, "hand_" + side)
    m.box(0.27, 1.0, -0.056, 0.06, 0.1, 0.01, BLOOD_D, "forearm_r")  # a bite

    # --- animations (arms are held out in front, the classic way) -------------------------
    m.anim("idle", 3.2, True, lr({
        "torso": [(0, (-14, 0, 4)), (1.6, (-18, 3, -2), (0, -0.01, 0))],
        "head": [(0, (8, 0, 18)), (1.6, (14, -8, 10))],
        "arm": ([(0, (58, 0, 4)), (1.6, (50, 0, 8))], [(0, (46, 0, -6)), (1.6, (54, 0, -4))]),
        "forearm": ([(0, (14, 0, 0))], [(0, (20, 0, 0))]),
        "hand": ([(0, (20, 0, 0))], [(0, (24, 0, 0))]),
    }))
    # shamble: 1.6 s per two steps, the left foot drags, the body rolls side to side
    T = 1.6
    m.anim("walk", T, True, lr({
        "hips": [(0, (0, 0, 4)), (T / 4, (0, 0, 0), (0, 0.02, 0)), (T / 2, (0, 0, -4)), (3 * T / 4, (0, 0, 0), (0, 0.01, 0))],
        "thigh": ([(0, (22, 0, 0)), (T / 2, (-16, 0, 0))], [(0, (-12, 0, 4)), (T / 2, (12, 0, 4))]),
        "shin": ([(0, (-4, 0, 0)), (T / 4, (-6, 0, 0)), (T / 2, (-10, 0, 0)), (3 * T / 4, (-36, 0, 0))],
                 [(0, (-4, 0, 0)), (T / 4, (-14, 0, 0)), (T / 2, (-2, 0, 0)), (3 * T / 4, (-4, 0, 0))]),
        "torso": [(0, (-18, 6, 6)), (T / 2, (-20, -6, -6))],
        "head": [(0, (10, 0, 16)), (T / 2, (14, 0, 22))],
        "arm": ([(0, (70, 0, 4)), (T / 2, (62, 0, 6))], [(0, (58, 0, -4)), (T / 2, (68, 0, -2))]),
        "forearm": ([(0, (10, 0, 0)), (T / 2, (18, 0, 0))], [(0, (22, 0, 0)), (T / 2, (12, 0, 0))]),
        "hand": ([(0, (16, 0, 0))], [(0, (22, 0, 0))]),
    }))
    # attack: rear back, then lunge and claw down with both hands (the hit lands about 0.45 s in)
    T = 1.0
    m.anim("attack", T, False, lr({
        "torso": [(0, (-18, 0, 0)), (0.3, (6, -12, 0)), (0.45, (-34, 10, 0)), (0.7, (-26, 6, 0)), (T, (-18, 0, 0))],
        "head": [(0, (10, 0, 16)), (0.3, (-6, 0, 4)), (0.45, (16, 0, 8)), (T, (10, 0, 16))],
        "arm": ([(0, (66, 0, 4)), (0.3, (150, 0, 18)), (0.45, (50, 0, -10)), (0.7, (30, 0, 0)), (T, (66, 0, 4))],
                [(0, (60, 0, -4)), (0.3, (140, 0, -18)), (0.45, (60, 0, 10)), (0.7, (36, 0, 0)), (T, (60, 0, -4))]),
        "forearm": ([(0, (14, 0, 0)), (0.3, (40, 0, 0)), (0.45, (6, 0, 0)), (T, (14, 0, 0))],
                    [(0, (20, 0, 0)), (0.3, (46, 0, 0)), (0.45, (10, 0, 0)), (T, (20, 0, 0))]),
        "thigh": ([(0, (0, 0, 0)), (0.4, (18, 0, 0)), (T, (0, 0, 0))], [(0, (0, 0, 0)), (0.4, (-10, 0, 0)), (T, (0, 0, 0))]),
        "shin": ([(0, (0, 0, 0)), (0.4, (-10, 0, 0)), (T, (0, 0, 0))], [(0, (0, 0, 0))]),
    }))
    # die: knees go, then it topples onto its back and lies still
    T = 1.1
    m.anim("die", T, False, lr({
        "hips": [(0, (0, 0, 0)), (0.35, (8, 0, 6), (0, -0.25, 0)), (0.8, (84, 0, 10), (0, -0.78, 0.25)),
                 (0.95, (90, 0, 10), (0, -0.82, 0.28)), (T, (88, 0, 10), (0, -0.8, 0.28))],
        "thigh": ([(0, (0, 0, 0)), (0.35, (40, 0, 0)), (0.8, (-60, 0, 8)), (T, (-72, 0, 10))],
                  [(0, (0, 0, 0)), (0.35, (30, 0, 0)), (0.8, (-74, 0, -8)), (T, (-82, 0, -14))]),
        "shin": ([(0, (0, 0, 0)), (0.35, (-70, 0, 0)), (0.8, (-30, 0, 0)), (T, (-6, 0, 0))],
                 [(0, (0, 0, 0)), (0.35, (-60, 0, 0)), (0.8, (-14, 0, 0)), (T, (-4, 0, 0))]),
        "torso": [(0, (-18, 0, 0)), (0.35, (-30, 0, 8)), (0.8, (4, 0, 0)), (T, (2, 0, 0))],
        "head": [(0, (10, 0, 16)), (0.8, (-20, 30, 0)), (0.95, (-6, 50, 0)), (T, (-10, 46, 0))],
        "arm": ([(0, (60, 0, 4)), (0.5, (120, 0, 30)), (0.9, (150, 0, 70)), (T, (160, 0, 76))],
                [(0, (56, 0, -4)), (0.5, (100, 0, -20)), (0.9, (40, 0, -60)), (T, (30, 0, -70))]),
        "forearm": ([(0, (14, 0, 0)), (T, (30, 0, 0))], [(0, (20, 0, 0)), (T, (50, 0, 0))]),
    }))
    m.save(name)


# ------------------------------------------------------------------------------------- weapons
# Weapons are built in the hand's rest frame: the origin is the palm, the barrel runs along -Y (down the
# arm when it hangs), the sights face -Z and the grip goes +Z. Raising the arm forward then points the
# barrel forward.
def pistol():
    m = Model()
    STEEL, DARK, GRIP = 0x2a2c30, 0x1a1b1e, 0x3a3028
    m.box(0, -0.07, -0.02, 0.035, 0.2, 0.05, STEEL)         # slide / barrel
    m.box(0, -0.02, 0.02, 0.032, 0.12, 0.04, DARK)          # frame
    m.box(0, 0.0, 0.07, 0.03, 0.05, 0.1, GRIP, rot=(-15, 0, 0))  # grip
    m.box(0, -0.17, -0.02, 0.02, 0.02, 0.02, 0x101010)      # muzzle
    m.save("pistol")


def rifle():
    m = Model()
    STEEL, DARK, WOOD = 0x2e3034, 0x1c1d20, 0x6a4a30
    m.box(0, -0.3, -0.02, 0.05, 0.45, 0.07, DARK)           # receiver + handguard
    m.box(0, -0.62, -0.03, 0.025, 0.22, 0.025, STEEL)       # barrel
    m.box(0, 0.16, 0.0, 0.05, 0.3, 0.08, WOOD)              # stock (runs back up the arm)
    m.box(0, -0.02, 0.06, 0.035, 0.05, 0.09, DARK, rot=(-15, 0, 0))  # pistol grip
    m.box(0, -0.18, 0.07, 0.04, 0.08, 0.12, DARK)           # magazine
    m.box(0, -0.25, -0.08, 0.02, 0.12, 0.03, STEEL)         # sight rail
    m.save("rifle")


def revolver():  # a .357: round barrel, the cylinder over the trigger, wooden grip
    m = Model()
    STEEL, DARK, WOOD = 0x3a3c42, 0x1e1f22, 0x5a3a24
    m.box(0, -0.105, -0.025, 0.024, 0.15, 0.024, STEEL)       # barrel
    m.box(0, -0.105, -0.008, 0.016, 0.15, 0.012, STEEL)       # ejector rod housing under it
    m.box(0, -0.005, -0.02, 0.042, 0.055, 0.045, STEEL)       # cylinder
    m.box(0, 0.025, -0.02, 0.03, 0.03, 0.05, DARK)            # frame behind it
    m.box(0, 0.035, -0.05, 0.012, 0.025, 0.015, DARK, rot=(30, 0, 0))  # hammer
    m.box(0, 0.02, 0.06, 0.032, 0.05, 0.1, WOOD, rot=(-18, 0, 0))     # grip
    m.box(0, -0.178, -0.04, 0.008, 0.008, 0.012, DARK)        # front sight
    m.save("revolver")


def shotgun():  # double barrel, side by side: wooden stock and fore-end
    m = Model()
    STEEL, DARK, WOOD, WOOD_D = 0x34363c, 0x1c1d20, 0x7a5434, 0x5c3e26
    for x in (-0.013, 0.013):
        m.box(x, -0.46, -0.035, 0.024, 0.6, 0.024, STEEL)     # the barrels
    m.box(0, -0.3, -0.008, 0.05, 0.24, 0.035, WOOD)           # fore-end
    m.box(0, -0.09, -0.02, 0.048, 0.16, 0.06, STEEL)          # action
    m.box(0, 0.03, 0.04, 0.04, 0.1, 0.06, WOOD_D, rot=(-15, 0, 0))  # wrist
    m.box(0, 0.2, 0.03, 0.045, 0.28, 0.09, WOOD)              # stock
    m.box(0, 0.345, 0.03, 0.047, 0.02, 0.095, DARK)           # butt pad
    m.save("shotgun")


def carbine():  # an M1 carbine: short, all wood, a 15-round magazine under it
    m = Model()
    STEEL, DARK, WOOD = 0x3a3c40, 0x1c1d20, 0x8a5c36
    m.box(0, -0.2, 0.0, 0.05, 0.4, 0.055, WOOD)               # stock forward of the grip
    m.box(0, 0.17, 0.025, 0.045, 0.3, 0.08, WOOD)             # butt
    m.box(0, -0.05, -0.04, 0.034, 0.2, 0.03, STEEL)           # receiver
    m.box(0, -0.25, -0.035, 0.03, 0.08, 0.03, WOOD)           # handguard over the barrel
    m.box(0, -0.48, -0.033, 0.02, 0.22, 0.02, STEEL)          # barrel
    m.box(0, -0.25, -0.012, 0.055, 0.02, 0.06, STEEL)         # barrel band
    m.box(0, -0.08, 0.06, 0.032, 0.05, 0.07, DARK)            # magazine
    m.box(0, -0.58, -0.05, 0.01, 0.012, 0.012, DARK)          # front sight
    m.save("carbine")


def hunting_rifle():  # bolt action .308 with a scope
    m = Model()
    STEEL, DARK, WOOD, WOOD_L = 0x34363a, 0x18191c, 0x6e4628, 0x8a5c36
    m.box(0, -0.24, 0.0, 0.05, 0.44, 0.055, WOOD)             # fore-stock
    m.box(0, 0.19, 0.025, 0.048, 0.32, 0.09, WOOD_L)          # butt
    m.box(0, -0.04, -0.035, 0.04, 0.22, 0.04, STEEL)          # receiver
    m.box(0, -0.6, -0.033, 0.022, 0.44, 0.022, STEEL)         # long barrel
    m.box(0, -0.07, -0.085, 0.032, 0.26, 0.032, DARK)         # scope tube
    m.box(0, -0.19, -0.085, 0.042, 0.04, 0.042, DARK)         # objective bell
    m.box(0, -0.07, -0.058, 0.02, 0.1, 0.02, DARK)            # mounts
    m.box(0.035, 0.03, -0.03, 0.04, 0.014, 0.014, STEEL)      # bolt handle
    m.save("hunting")


# ------------------------------------------------------------------------------------- clothes
# Each piece of clothing is a few models, one per body group it covers, named <kind>_<group> (tshirt_torso,
# tshirt_arm_r, ...). The game attaches them to the survivor's groups, so they bend with the body. They're
# built in the body's space and saved relative to the group's pivot (where attach puts a model's origin).
PIVOTS = {"hips": (0, 0.95, 0), "torso": (0, 1.02, 0), "arm_r": (0.27, 1.45, 0), "arm_l": (-0.27, 1.45, 0),
          "forearm_r": (0.27, 1.16, 0), "forearm_l": (-0.27, 1.16, 0), "thigh_r": (0.1, 0.92, 0),
          "thigh_l": (-0.1, 0.92, 0), "shin_r": (0.1, 0.5, 0), "shin_l": (-0.1, 0.5, 0)}


def garment(kind, boxes):
    """boxes: {group: [(x, y, z, w, h, d, color), ...]} in body space; sided groups list the right one only
    (x > 0) and get mirrored to _l."""
    out = {}
    for g, bs in boxes.items():
        out[g] = bs
        if g.endswith("_r"):
            out[g[:-2] + "_l"] = [(-b[0],) + tuple(b[1:]) for b in bs]
    for g, bs in out.items():
        m = Model()
        px, py, pz = PIVOTS[g]
        for x, y, z, w, h, d, c in bs:
            m.box(round(x - px, 4), round(y - py, 4), round(z - pz, 4), w, h, d, c)
        m.save(kind + "_" + g)
    return sorted(out)


def tshirt(kind, body, dark):
    return garment(kind, {
        "torso": [(0, 1.27, 0, 0.42, 0.5, 0.24, body), (0, 1.03, 0, 0.415, 0.05, 0.235, dark),     # hem
                  (0, 1.505, -0.01, 0.2, 0.025, 0.2, dark)],                                       # neckline
        "arm_r": [(0.27, 1.375, 0, 0.14, 0.19, 0.15, body), (0.27, 1.29, 0, 0.142, 0.025, 0.152, dark)],
    })


def clothes():
    tshirt("tshirt", 0xc43430, 0x8c1e1e)
    tshirt("tshirt_white", 0xe6e4de, 0xb8b6b0)
    B, D = 0x46607e, 0x2e3f56
    garment("hoodie", {
        "torso": [(0, 1.265, 0, 0.43, 0.52, 0.25, B), (0, 1.12, -0.127, 0.24, 0.1, 0.01, D),       # front pocket
                  (0, 1.5, 0.09, 0.3, 0.12, 0.13, D),                                              # the hood, down
                  (0.04, 1.42, -0.128, 0.012, 0.09, 0.01, 0xe0e0e0),                               # drawstrings
                  (-0.04, 1.42, -0.128, 0.012, 0.09, 0.01, 0xe0e0e0)],
        "arm_r": [(0.27, 1.31, 0, 0.13, 0.31, 0.15, B)],
        "forearm_r": [(0.27, 1.03, 0, 0.12, 0.27, 0.13, B), (0.27, 0.9, 0, 0.125, 0.04, 0.135, D)],  # cuff
    })
    # backpacks: on the torso, over whatever's worn; straps down the front and over the shoulders
    def pack(kind, parts, strap):
        garment(kind, {"torso": parts + [(0.11, 1.3, -0.137, 0.045, 0.4, 0.012, strap),
                                         (-0.11, 1.3, -0.137, 0.045, 0.4, 0.012, strap),
                                         (0.11, 1.535, -0.005, 0.045, 0.02, 0.27, strap),
                                         (-0.11, 1.535, -0.005, 0.045, 0.02, 0.27, strap)]})
    pack("daypack", [(0, 1.31, 0.19, 0.28, 0.34, 0.12, 0x34506e), (0, 1.2, 0.255, 0.22, 0.12, 0.025, 0x283e56),
                     (0, 1.47, 0.19, 0.2, 0.03, 0.125, 0x283e56)], 0x22303e)
    pack("pack30", [(0, 1.27, 0.2, 0.32, 0.44, 0.15, 0x6a5038), (0, 1.5, 0.2, 0.3, 0.06, 0.16, 0x543e2a),
                    (0, 1.14, 0.29, 0.28, 0.12, 0.04, 0x4a3828), (0.17, 1.25, 0.2, 0.03, 0.2, 0.1, 0x543e2a),
                    (-0.17, 1.25, 0.2, 0.03, 0.2, 0.1, 0x543e2a)], 0x3a2c20)
    pack("pack60", [(0, 1.35, 0.22, 0.36, 0.62, 0.2, 0xa8402e), (0, 1.69, 0.22, 0.34, 0.08, 0.21, 0x7a2c20),
                    (0, 1.77, 0.23, 0.44, 0.1, 0.1, 0x4a6a3a),                                   # bedroll on top
                    (0, 1.25, 0.33, 0.26, 0.2, 0.04, 0x7a2c20),                                  # front pocket
                    (0, 1.06, 0.06, 0.4, 0.07, 0.27, 0x2a2a2e)], 0x2a2a2e)                       # hip belt
    J, JD, BELT = 0x3c4a62, 0x313d52, 0x3a2e26
    garment("jeans", {
        "hips": [(0, 0.95, 0, 0.37, 0.19, 0.23, J), (0, 1.03, 0, 0.38, 0.05, 0.24, BELT)],
        "thigh_r": [(0.1, 0.71, 0, 0.16, 0.44, 0.18, J)],
        "shin_r": [(0.1, 0.3, 0, 0.14, 0.4, 0.16, JD)],
    })


def bat():
    m = Model()
    WOOD, DARK, TAPE = 0xb08a58, 0x8a6a40, 0x2a2a2e
    m.box(0, 0.15, 0, 0.055, 0.025, 0.055, DARK)            # knob
    m.box(0, -0.03, 0, 0.034, 0.34, 0.034, TAPE)            # taped handle
    m.box(0, -0.28, 0, 0.045, 0.18, 0.045, WOOD)            # taper
    m.box(0, -0.52, 0, 0.064, 0.32, 0.064, WOOD)            # barrel
    m.box(0, -0.52, -0.02, 0.066, 0.3, 0.02, 0xc09a68)      # a lighter streak of grain
    m.save("bat")


def axe():
    m = Model()
    HAFT, HAFT_D, RED, STEEL = 0xd8b030, 0xb08c20, 0xb02a22, 0xb8bcc4
    m.box(0, -0.27, 0, 0.035, 0.86, 0.045, HAFT)            # fibreglass haft, y +0.16 .. -0.7
    m.box(0, 0.1, 0, 0.04, 0.12, 0.05, 0x2a2a2e)            # rubber grip at the end
    m.box(0, -0.64, -0.06, 0.03, 0.12, 0.13, RED)           # head, blade side (-Z)
    m.box(0, -0.64, -0.155, 0.022, 0.17, 0.06, STEEL)       # the edge, flaring wider
    m.box(0, -0.64, 0.07, 0.03, 0.06, 0.12, RED)            # the pick on the back (+Z)
    m.box(0, -0.64, 0.14, 0.02, 0.03, 0.04, STEEL)          # its point
    m.box(0, -0.4, 0, 0.037, 0.04, 0.047, HAFT_D)           # a band on the haft
    m.save("axe")


def crowbar():
    m = Model()
    RED, STEEL = 0x8c2420, 0x5a5e66
    m.box(0, -0.2, 0, 0.026, 0.7, 0.026, RED)               # the bar, y +0.15 .. -0.55
    m.box(0, 0.16, -0.012, 0.024, 0.05, 0.03, STEEL, rot=(-20, 0, 0))  # flat chisel end
    m.box(0, -0.58, 0.02, 0.026, 0.08, 0.026, RED, rot=(40, 0, 0))     # the hook bends round...
    m.box(0, -0.6, 0.07, 0.026, 0.026, 0.07, RED)                      # ...and back
    m.box(0, -0.58, 0.11, 0.018, 0.04, 0.02, STEEL)                    # the split claw
    m.save("crowbar")


if __name__ == "__main__":
    survivor()
    for z in ZOMBIE_OUTFITS:
        zombie(z)
    pistol()
    rifle()
    revolver()
    shotgun()
    carbine()
    hunting_rifle()
    clothes()
    bat()
    axe()
    crowbar()
    print("wrote", sorted(os.listdir(OUT)))
