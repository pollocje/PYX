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


def solve_arm(shoulder, elbow, wrist, target, aim=None, up=None, elbow_out=1, seed=1):
    """Angles for arm (rx, ry, rz), forearm (rx, 0, 0) and hand (rx, ry, rz) so the wrist reaches `target`,
    the hand's -Y points along `aim` and its -Z along `up` (both optional), elbow kept down and out.
    Pivots are the rest-pose joint positions."""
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
        return c

    best, bc = None, 1e9
    for _ in range(300):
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
    return (r[0], r[1], r[2]), (r[3], 0, 0), (r[4], r[5], r[6]), err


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
    m.group("hips", (0, 0.95, 0))
    m.box(0, 0.95, 0, 0.36, 0.18, 0.22, JEANS, "hips")
    m.box(0, 1.03, 0, 0.37, 0.05, 0.23, BOOT, "hips")  # belt
    # legs: thigh -> shin (knee), boots
    for side, sx in (("r", 0.1), ("l", -0.1)):
        m.group("thigh_" + side, (sx, 0.92, 0), "hips")
        m.group("shin_" + side, (sx, 0.5, 0), "thigh_" + side)
        m.box(sx, 0.71, 0, 0.16, 0.44, 0.18, JEANS, "thigh_" + side)
        m.box(sx, 0.29, 0, 0.14, 0.42, 0.16, JEANS_D, "shin_" + side)
        m.box(sx, 0.06, -0.035, 0.15, 0.12, 0.27, BOOT, "shin_" + side)
    # torso: jacket over a shirt, collar, backpack
    m.group("torso", (0, 1.02, 0), "hips")
    m.box(0, 1.27, 0, 0.42, 0.5, 0.24, JACKET, "torso")
    m.box(0, 1.08, 0, 0.4, 0.12, 0.23, JACKET_D, "torso")          # jacket hem
    m.box(0, 1.31, -0.121, 0.12, 0.34, 0.01, SHIRT, "torso")       # open front
    m.box(0, 1.5, 0.01, 0.3, 0.06, 0.24, JACKET_D, "torso")        # collar
    m.box(0, 1.27, 0.19, 0.32, 0.42, 0.14, PACK, "torso")          # backpack
    m.box(0, 1.14, 0.27, 0.28, 0.12, 0.04, STRAP, "torso")         # pack pocket
    m.pair(0.12, 1.3, -0.125, 0.05, 0.42, 0.01, STRAP, group="torso")  # straps (front)
    # head
    m.group("head", (0, 1.52, 0), "torso")
    m.box(0, 1.55, 0, 0.1, 0.08, 0.1, SKIN, "head")                # neck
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
        m.box(sx, 1.31, 0, 0.13, 0.31, 0.15, JACKET, "arm_" + side)
        m.box(sx, 1.03, 0, 0.12, 0.27, 0.13, JACKET, "forearm_" + side)
        m.box(sx, 0.9, 0, 0.125, 0.04, 0.135, JACKET_D, "forearm_" + side)  # cuff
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
            a, f, h, err = solve_arm(sh, el, wr, spec["at"], spec.get("aim"), spec.get("up"),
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
    m.save("survivor")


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


if __name__ == "__main__":
    survivor()
    pistol()
    rifle()
    print("wrote", sorted(os.listdir(OUT)))
