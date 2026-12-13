# PYX Canonical Camera & Control Rigs (FPS, 3P, Side-View 2.5D, Tabletop/Cursor)

import math
from pyx import *


def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def lerp(a, b, f):
    return a + (b - a) * f


def smoothstep(edge0, edge1, x):
    t0 = clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t0 * t0 * (3.0 - 2.0 * t0)


def lerp_angle(a, b, f):
    diff = ((b - a + 180.0) % 360.0) - 180.0
    return a + diff * f


def ray_plane_y(sx, sy, plane_y=0.0):
    """Intersects engine screen_ray(sx, sy) with horizontal plane y = plane_y."""
    ox, oy, oz, dx, dy, dz = screen_ray(sx, sy)
    if abs(dy) < 1e-5:
        return None
    dist = (plane_y - oy) / dy
    if dist < 0.0:
        return None
    return (ox + dx * dist, plane_y, oz + dz * dist)


def ray_plane_z(sx, sy, plane_z=0.0):
    """Intersects engine screen_ray(sx, sy) with vertical plane z = plane_z."""
    ox, oy, oz, dx, dy, dz = screen_ray(sx, sy)
    if abs(dz) < 1e-5:
        return None
    dist = (plane_z - oz) / dz
    if dist < 0.0:
        return None
    return (ox + dx * dist, oy + dy * dist, plane_z)


class FPSCam:
    """Standard First-Person camera (degrees, SENS=0.20, was_locked click-eat guard)."""
    def __init__(self, x=0.0, y=1.65, z=0.0, yaw=0.0, pitch=0.0, fov=68.0,
                 sens=0.20, pitch_min=-80.0, pitch_max=80.0, yaw_limit=None):
        self.x, self.y, self.z = x, y, z
        self.yaw, self.pitch = yaw, pitch
        self.fov = fov
        self.sens = sens
        self.pitch_min = pitch_min
        self.pitch_max = pitch_max
        self.yaw_limit = yaw_limit
        self.bob_t = 0.0
        self.was_locked = False

    def ensure_lock_on_click(self):
        """Returns True if click was consumed to lock the mouse (do not fire on lock click)."""
        self.was_locked = mouse_locked()
        if not self.was_locked and mouse_btnp(0):
            mouse_lock(True)
            return True
        return False

    def update_look(self, d, key_turn_speed=110.0):
        if mouse_locked():
            self.yaw += mouse_dx() * self.sens
            self.pitch -= mouse_dy() * self.sens
        else:
            if key("left"):
                self.yaw -= key_turn_speed * d
            if key("right"):
                self.yaw += key_turn_speed * d
        if self.yaw_limit is not None:
            self.yaw = clamp(self.yaw, -self.yaw_limit, self.yaw_limit)
        else:
            self.yaw = self.yaw % 360.0
        self.pitch = clamp(self.pitch, self.pitch_min, self.pitch_max)

    def forward(self):
        yr = math.radians(self.yaw)
        pr = math.radians(self.pitch)
        cp = math.cos(pr)
        return (math.sin(yr) * cp, math.sin(pr), -math.cos(yr) * cp)

    def apply(self, bob_amp=0.0):
        fx, fy, fz = self.forward()
        by = math.sin(self.bob_t) * bob_amp
        cam(self.x, self.y + by, self.z, self.x + fx, self.y + by + fy, self.z + fz, self.fov)


class ThirdPersonCam:
    """Damped third-person chase/arena camera with optional raycast wall pull-in."""
    def __init__(self, x=0.0, y=4.0, z=6.0, tx=0.0, ty=1.0, tz=0.0, fov=60.0):
        self.x, self.y, self.z = x, y, z
        self.tx, self.ty, self.tz = tx, ty, tz
        self.fov = fov

    def follow(self, d, desired_pos, desired_tgt, desired_fov=60.0, smooth=8.0, wall_pull=False):
        dx, dy, dz = desired_pos
        ttx, tty, ttz = desired_tgt
        if wall_pull:
            vx, vy, vz = dx - ttx, dy - tty, dz - ttz
            dist = math.sqrt(vx * vx + vy * vy + vz * vz)
            if dist > 0.2:
                hit = raycast(ttx, tty, ttz, vx / dist, vy / dist, vz / dist, dist + 0.25)
                if hit is not None:
                    pull = max(0.6, hit.dist - 0.3) / dist
                    dx, dy, dz = ttx + vx * pull, tty + vy * pull, ttz + vz * pull
        k = clamp(d * smooth, 0.0, 1.0)
        self.x = lerp(self.x, dx, k)
        self.y = lerp(self.y, dy, k)
        self.z = lerp(self.z, dz, k)
        self.tx = lerp(self.tx, ttx, k)
        self.ty = lerp(self.ty, tty, k)
        self.tz = lerp(self.tz, ttz, k)
        self.fov = lerp(self.fov, desired_fov, k)

    def apply(self, shake_x=0.0, shake_y=0.0):
        cam(self.x + shake_x, self.y + shake_y, self.z, self.tx, self.ty, self.tz, self.fov)


class SideViewCam:
    """2.5D side-view tracking camera with smooth lead & shake."""
    def __init__(self, x=0.0, y=2.4, z=9.5, ty=1.8, fov=55.0):
        self.x, self.y, self.z = x, y, z
        self.ty = ty
        self.fov = fov

    def track(self, d, target_x, lead_x=0.3, smooth=7.0):
        self.x = lerp(self.x, target_x + lead_x, clamp(d * smooth, 0.0, 1.0))

    def apply(self, shake_x=0.0, shake_y=0.0):
        cam(self.x + shake_x, self.y + shake_y, self.z, self.x, self.ty, 0.0, self.fov)


class TabletopCam:
    """Fixed/zoomable tabletop camera with screen_ray() + keyboard cursor fallback."""
    def __init__(self, x=0.0, y=6.0, z=5.0, tx=0.0, ty=0.0, tz=0.0, fov=52.0):
        self.x, self.y, self.z = x, y, z
        self.tx, self.ty, self.tz = tx, ty, tz
        self.fov = fov
        self.cx = 160.0
        self.cy = 120.0
        self._last_mx = -1.0
        self._last_my = -1.0

    def update_cursor(self, d, key_speed=160.0):
        mx, my = mouse_x(), mouse_y()
        if abs(mx - self._last_mx) > 0.25 or abs(my - self._last_my) > 0.25:
            self.cx, self.cy = clamp(mx, 0.0, 320.0), clamp(my, 0.0, 240.0)
            self._last_mx, self._last_my = mx, my
        else:
            if btn(0):
                self.cx -= key_speed * d
            if btn(1):
                self.cx += key_speed * d
            if btn(2):
                self.cy -= key_speed * d
            if btn(3):
                self.cy += key_speed * d
            self.cx = clamp(self.cx, 0.0, 320.0)
            self.cy = clamp(self.cy, 0.0, 240.0)
        return self.cx, self.cy

    def apply(self):
        cam(self.x, self.y, self.z, self.tx, self.ty, self.tz, self.fov)

    def plane_point_y(self, plane_y=0.0):
        return ray_plane_y(self.cx, self.cy, plane_y)

    def plane_point_z(self, plane_z=0.0):
        return ray_plane_z(self.cx, self.cy, plane_z)
