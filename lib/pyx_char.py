# PYX Standardized Character & Face Rig (Tier-1 Parametric Face + Tier-2 Body)
# Modeled on gold-standard rigs from blow-it, beardtrimmer, and lineup.

import math
from pyx import *


def lerp_col(c1, c2, f):
    f = 0.0 if f < 0.0 else (1.0 if f > 1.0 else f)
    r1, g1, b1 = (c1 >> 16) & 255, (c1 >> 8) & 255, c1 & 255
    r2, g2, b2 = (c2 >> 16) & 255, (c2 >> 8) & 255, c2 & 255
    return (int(r1 + (r2 - r1) * f) << 16) | (int(g1 + (g2 - g1) * f) << 8) | int(b1 + (b2 - b1) * f)


def shade_col(c, mul=0.84):
    r = min(255, max(0, int(((c >> 16) & 255) * mul)))
    g = min(255, max(0, int(((c >> 8) & 255) * mul)))
    b = min(255, max(0, int((c & 255) * mul)))
    return (r << 16) | (g << 8) | b


def local_pt(ox, oy, oz, yaw_deg, lx, ly, lz, scale=1.0):
    """Transforms head/body-local (+X right, +Y up, +Z front) by yaw_deg (PYX clockwise)."""
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    wx = ox + (lx * c + lz * s) * scale
    wy = oy + ly * scale
    wz = oz + (-lx * s + lz * c) * scale
    return wx, wy, wz


def auto_blink(time_val=None, period=3.6, offset=0.0):
    tv = (t() if time_val is None else time_val) + offset
    phase = tv % period
    return phase > (period - 0.12)


def draw_face(x, y, z, yaw=0.0, scale=1.0, **kw):
    """Draws a layered, expressive PSX head & face facing +Z (rotated by yaw).
    style: 'organic' (blow-it / lineup) or 'voxel' (beardtrimmer)
    expr:  'neutral' | 'happy' | 'angry' | 'shock' | 'sad' | 'sneeze' | 'strain'
    """
    sc = scale
    style = kw.get("style", "organic")
    expr = kw.get("expr", "neutral")
    skin = kw.get("skin", 0xf2c29b)
    hair = kw.get("hair", 0x4b2e1b)
    hair_style = kw.get("hair_style", "tuft")
    flush = kw.get("flush", 0.0)
    blink = kw.get("blink", None)
    skin_c = lerp_col(skin, 0xe84a42, flush * 0.65)
    skin_dk = shade_col(skin_c, 0.85)
    hair_hi = shade_col(hair, 1.22)
    is_blink = auto_blink() if blink is None else bool(blink)

    # Neck (darker under chin for fake AO)
    p = local_pt(x, y, z, yaw, 0.0, -0.56, -0.02, sc)
    cyl(p[0], p[1], p[2], 0.19 * sc, 0.28 * sc, skin_dk)

    # Cranium + Jaw
    if style == "voxel":
        p = local_pt(x, y, z, yaw, 0.0, 0.02, 0.0, sc)
        cube(p[0], p[1], p[2], 0.64 * sc, 0.72 * sc, 0.56 * sc, skin_c, ry=yaw)
        face_z = 0.28
        ear_x = 0.34
    else:
        p = local_pt(x, y, z, yaw, 0.0, 0.08, -0.02, sc)
        shape("orb", p[0], p[1], p[2], 0.72 * sc, 0.74 * sc, 0.68 * sc, skin_c, ry=yaw)
        p = local_pt(x, y, z, yaw, 0.0, -0.18, 0.09, sc)
        shape("orb", p[0], p[1], p[2], 0.48 * sc, 0.38 * sc, 0.44 * sc, skin_c, ry=yaw)
        face_z = 0.31
        ear_x = 0.36

    # Ears & Cheeks
    puff = 0.04 if expr in ("sneeze", "strain") else (0.02 if expr == "happy" else 0.0)
    for side in (-1.0, 1.0):
        p = local_pt(x, y, z, yaw, side * ear_x, 0.02, -0.02, sc)
        sphere(p[0], p[1], p[2], 0.095 * sc, skin_dk)
        p = local_pt(x, y, z, yaw, side * (0.21 + puff), -0.08, face_z - 0.05 + puff, sc)
        sphere(p[0], p[1], p[2], (0.095 + puff * 0.4) * sc, lerp_col(skin_c, 0xf27d78, 0.28 + flush * 0.45))

    # Multi-part Nose (bridge + tip)
    p = local_pt(x, y, z, yaw, 0.0, 0.02, face_z + 0.02, sc)
    cube(p[0], p[1], p[2], 0.07 * sc, 0.14 * sc, 0.09 * sc, skin_dk, rx=-14, ry=yaw)
    p = local_pt(x, y, z, yaw, 0.0, -0.05, face_z + 0.07, sc)
    sphere(p[0], p[1], p[2], 0.068 * sc, lerp_col(skin_dk, 0xe86b64, 0.15 + flush * 0.4))

    # Eyes (sclera + tracking pupil + catchlight + eyelids/squint)
    lx_off = max(-0.035, min(0.035, kw.get("look_x", 0.0) * 0.035))
    ly_off = max(-0.025, min(0.025, kw.get("look_y", 0.0) * 0.025))
    squint = is_blink or expr in ("sneeze", "strain")
    wide = expr == "shock"

    for side in (-1.0, 1.0):
        p = local_pt(x, y, z, yaw, side * 0.145, 0.10, face_z - 0.01, sc)
        if squint:
            cube(p[0], p[1], p[2] + 0.02 * sc, 0.12 * sc, 0.025 * sc, 0.03 * sc, 0x161a24, ry=yaw)
        elif expr == "happy":
            cube(p[0], p[1] + 0.01 * sc, p[2] + 0.02 * sc, 0.11 * sc, 0.03 * sc, 0.03 * sc, 0x161a24, ry=yaw, rz=side * -14)
        else:
            sphere(p[0], p[1], p[2], (0.082 if wide else 0.068) * sc, 0xfafcff)
            p = local_pt(x, y, z, yaw, side * 0.145 + lx_off, 0.10 + ly_off, face_z + 0.045, sc)
            sphere(p[0], p[1], p[2], (0.028 if wide else 0.038) * sc, 0x161a24)
            p = local_pt(x, y, z, yaw, side * 0.145 + lx_off + 0.018, 0.118 + ly_off, face_z + 0.068, sc)
            sphere(p[0], p[1], p[2], 0.013 * sc, 0xffffff)

        brow_y, brow_rz = 0.21, 0.0
        if expr == "angry": brow_y, brow_rz = 0.185, side * -22.0
        elif expr == "sad": brow_y, brow_rz = 0.205, side * 18.0
        elif expr == "shock": brow_y, brow_rz = 0.245, side * 8.0
        elif expr in ("sneeze", "strain"): brow_y, brow_rz = 0.175, side * -16.0
        elif expr == "happy": brow_y, brow_rz = 0.225, side * 6.0
        p = local_pt(x, y, z, yaw, side * 0.145, brow_y, face_z + 0.02, sc)
        cube(p[0], p[1], p[2], 0.14 * sc, 0.036 * sc, 0.045 * sc, hair, ry=yaw, rz=brow_rz)

    # Glasses accessory
    if kw.get("glasses", False):
        gcol = kw.get("glasses_col", 0x1e2430)
        for side in (-1.0, 1.0):
            p = local_pt(x, y, z, yaw, side * 0.145, 0.10, face_z + 0.06, sc)
            cube(p[0], p[1] + 0.065 * sc, p[2], 0.17 * sc, 0.02 * sc, 0.025 * sc, gcol, ry=yaw)
            cube(p[0], p[1] - 0.065 * sc, p[2], 0.17 * sc, 0.02 * sc, 0.025 * sc, gcol, ry=yaw)
            cube(p[0] - 0.08 * sc, p[1], p[2], 0.02 * sc, 0.14 * sc, 0.025 * sc, gcol, ry=yaw)
            cube(p[0] + 0.08 * sc, p[1], p[2], 0.02 * sc, 0.14 * sc, 0.025 * sc, gcol, ry=yaw)
        p = local_pt(x, y, z, yaw, 0.0, 0.11, face_z + 0.06, sc)
        cube(p[0], p[1], p[2], 0.08 * sc, 0.02 * sc, 0.025 * sc, gcol, ry=yaw)

    # Mustache
    if kw.get("mustache", False):
        p = local_pt(x, y, z, yaw, 0.0, -0.125, face_z + 0.03, sc)
        cube(p[0], p[1], p[2], 0.24 * sc, 0.055 * sc, 0.05 * sc, hair, ry=yaw)

    # Mouth (expression-driven)
    p = local_pt(x, y, z, yaw, 0.0, -0.195, face_z - 0.01, sc)
    if expr == "happy":
        cube(p[0], p[1], p[2], 0.21 * sc, 0.065 * sc, 0.04 * sc, 0xf8f6f0, ry=yaw)
        for side in (-1.0, 1.0):
            p = local_pt(x, y, z, yaw, side * 0.115, -0.17, face_z - 0.01, sc)
            cube(p[0], p[1], p[2], 0.04 * sc, 0.035 * sc, 0.04 * sc, 0x3a1418, ry=yaw)
    elif expr in ("shock", "sneeze"):
        sphere(p[0], p[1] - 0.02 * sc, p[2] + 0.01 * sc, 0.085 * sc, 0x2a0c10)
        cube(p[0], p[1] + 0.025 * sc, p[2] + 0.04 * sc, 0.10 * sc, 0.025 * sc, 0.02 * sc, 0xf8f6f0, ry=yaw)
    elif expr in ("angry", "strain"):
        cube(p[0], p[1], p[2], 0.20 * sc, 0.065 * sc, 0.04 * sc, 0xf8f6f0, ry=yaw)
        cube(p[0], p[1], p[2] + 0.015 * sc, 0.21 * sc, 0.014 * sc, 0.04 * sc, 0x261416, ry=yaw)
    elif expr == "sad":
        cube(p[0], p[1] - 0.01 * sc, p[2], 0.16 * sc, 0.03 * sc, 0.04 * sc, 0x3a181c, ry=yaw)
        for side in (-1.0, 1.0):
            p = local_pt(x, y, z, yaw, side * 0.09, -0.225, face_z - 0.01, sc)
            cube(p[0], p[1], p[2], 0.035 * sc, 0.03 * sc, 0.04 * sc, 0x3a181c, ry=yaw)
    else:
        cube(p[0], p[1], p[2], 0.15 * sc, 0.032 * sc, 0.04 * sc, 0x582428, ry=yaw)

    # Hair crown / hat presets
    if hair_style == "tuft":
        p = local_pt(x, y, z, yaw, 0.0, 0.36, -0.05, sc)
        shape("orb", p[0], p[1], p[2], 0.68 * sc, 0.32 * sc, 0.62 * sc, hair, ry=yaw)
        p = local_pt(x, y, z, yaw, 0.06, 0.34, 0.24, sc)
        cube(p[0], p[1], p[2], 0.34 * sc, 0.14 * sc, 0.18 * sc, hair_hi, rx=12, ry=yaw, rz=-8)
    elif hair_style == "pomp":
        p = local_pt(x, y, z, yaw, 0.0, 0.40, 0.04, sc)
        cube(p[0], p[1], p[2], 0.60 * sc, 0.24 * sc, 0.64 * sc, hair, rx=-8, ry=yaw)
        p = local_pt(x, y, z, yaw, 0.0, 0.44, 0.26, sc)
        cube(p[0], p[1], p[2], 0.48 * sc, 0.14 * sc, 0.24 * sc, hair_hi, rx=-14, ry=yaw)
    elif hair_style == "cap":
        p = local_pt(x, y, z, yaw, 0.0, 0.36, -0.02, sc)
        shape("orb", p[0], p[1], p[2], 0.72 * sc, 0.32 * sc, 0.68 * sc, hair, ry=yaw)
        p = local_pt(x, y, z, yaw, 0.0, 0.28, 0.34, sc)
        cube(p[0], p[1], p[2], 0.52 * sc, 0.05 * sc, 0.28 * sc, hair_hi, ry=yaw)
    elif hair_style == "bald":
        for side in (-1.0, 1.0):
            p = local_pt(x, y, z, yaw, side * 0.32, 0.14, -0.08, sc)
            sphere(p[0], p[1], p[2], 0.11 * sc, hair)
    elif hair_style == "beanie":
        p = local_pt(x, y, z, yaw, 0.0, 0.37, -0.02, sc)
        shape("orb", p[0], p[1], p[2], 0.72 * sc, 0.40 * sc, 0.68 * sc, hair, ry=yaw)
        p = local_pt(x, y, z, yaw, 0.0, 0.24, 0.0, sc)
        cube(p[0], p[1], p[2], 0.70 * sc, 0.10 * sc, 0.64 * sc, hair_hi, ry=yaw)


def draw_person(x, y, z, yaw=0.0, scale=1.0, **kw):
    """Tier-2 full-body character (~1.80u tall at scale=1.0, feet at y) with Tier-1 face.
    Enforces 4-zone color hierarchy and articulated tube limbs.
    arm_pose: optional tuple (l_hand_lx, l_hand_ly, l_hand_lz, r_hand_lx, r_hand_ly, r_hand_lz)
    """
    sc = scale
    walk_t = kw.get("walk_t", 0.0)
    walk_amp = kw.get("walk_amp", 0.0)
    skin = kw.get("skin", 0xf2c29b)
    shirt = kw.get("shirt", 0x3a6ea5)
    pants = kw.get("pants", 0x2d3748)
    shoes = kw.get("shoes", 0x1e2026)
    arm_pose = kw.get("arm_pose", None)
    sw = math.sin(walk_t) * walk_amp
    by = y + abs(math.cos(walk_t)) * 0.05 * walk_amp * sc

    # Legs (articulated hip -> knee -> ankle + shoes)
    for side in (-1.0, 1.0):
        ls = sw * side
        h = local_pt(x, by, z, yaw, side * 0.14, 0.86, 0.0, sc)
        k = local_pt(x, by, z, yaw, side * 0.14, 0.46, ls * 0.18 + 0.03, sc)
        a = local_pt(x, by, z, yaw, side * 0.14, 0.08, ls * 0.28, sc)
        tube(h[0], h[1], h[2], k[0], k[1], k[2], 0.095 * sc, pants)
        tube(k[0], k[1], k[2], a[0], a[1], a[2], 0.082 * sc, shade_col(pants, 0.9))
        f = local_pt(x, by, z, yaw, side * 0.14, 0.06, ls * 0.28 + 0.07, sc)
        cube(f[0], f[1], f[2], 0.15 * sc, 0.11 * sc, 0.26 * sc, shoes, ry=yaw)

    # Pelvis + Belt
    p = local_pt(x, by, z, yaw, 0.0, 0.88, 0.0, sc)
    cube(p[0], p[1], p[2], 0.46 * sc, 0.16 * sc, 0.28 * sc, pants, ry=yaw)
    p = local_pt(x, by, z, yaw, 0.0, 0.96, 0.0, sc)
    cube(p[0], p[1], p[2], 0.48 * sc, 0.06 * sc, 0.30 * sc, 0x201816, ry=yaw)

    # Torso + Collar
    p = local_pt(x, by, z, yaw, 0.0, 1.20, 0.0, sc)
    cube(p[0], p[1], p[2], 0.50 * sc, 0.46 * sc, 0.30 * sc, shirt, ry=yaw)
    p = local_pt(x, by, z, yaw, 0.0, 1.43, 0.03, sc)
    cube(p[0], p[1], p[2], 0.32 * sc, 0.08 * sc, 0.24 * sc, kw.get("collar", 0xf2f4f8), ry=yaw)

    # Arms (shoulder -> elbow -> hand)
    for side in (-1.0, 1.0):
        asw = -sw * side
        s = local_pt(x, by, z, yaw, side * 0.30, 1.37, 0.0, sc)
        sphere(s[0], s[1], s[2], 0.095 * sc, shirt)
        if arm_pose is not None:
            idx = 0 if side < 0 else 3
            hl = (arm_pose[idx], arm_pose[idx + 1], arm_pose[idx + 2])
            el = ((side * 0.30 + hl[0]) * 0.5, (1.37 + hl[1]) * 0.5 - 0.08, hl[2] * 0.5)
        else:
            el = (side * 0.34, 1.12, asw * 0.12 - 0.02)
            hl = (side * 0.32, 0.88, asw * 0.24 + 0.05)
        e = local_pt(x, by, z, yaw, el[0], el[1], el[2], sc)
        h = local_pt(x, by, z, yaw, hl[0], hl[1], hl[2], sc)
        tube(s[0], s[1], s[2], e[0], e[1], e[2], 0.075 * sc, shirt)
        tube(e[0], e[1], e[2], h[0], h[1], h[2], 0.064 * sc, skin)
        sphere(h[0], h[1], h[2], 0.068 * sc, skin)

    # Head mounted at standard socket (y + 1.66)
    p = local_pt(x, by, z, yaw, 0.0, 1.66, 0.0, sc)
    draw_face(
        p[0], p[1], p[2],
        yaw=yaw,
        scale=sc * 0.48,
        style=kw.get("style", "organic"),
        expr=kw.get("expr", "neutral"),
        skin=skin,
        hair=kw.get("hair", 0x4b2e1b),
        hair_style=kw.get("hair_style", "tuft"),
        flush=kw.get("flush", 0.0),
        glasses=kw.get("glasses", False),
        mustache=kw.get("mustache", False),
    )
