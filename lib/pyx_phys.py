# PYX Physics & World Scale Helpers (1 unit ~= 1 meter, GRAVITY = 20.0)

import math
from pyx import *

GRAVITY = 20.0


def init_world(g=20.0):
    clear_bodies()
    gravity(g)


def clamp_arena_circle(x, z, max_r):
    d2 = x * x + z * z
    if d2 > max_r * max_r and d2 > 1e-8:
        inv = max_r / math.sqrt(d2)
        return x * inv, z * inv
    return x, z


def clamp_arena_box(x, z, half_x, half_z):
    nx = -half_x if x < -half_x else (half_x if x > half_x else x)
    nz = -half_z if z < -half_z else (half_z if z > half_z else z)
    return nx, nz
