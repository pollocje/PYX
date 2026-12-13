"""Zero-dependency pure-Python 64x64 pixel-art disc label generator for PYX."""
import hashlib
import math
import os
import struct
import zlib


def write_png_rgb(path, w, h, rgb_bytes):
    def chunk(tag, data):
        c = tag + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xffffffff)

    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw.extend(rgb_bytes[y * stride:(y + 1) * stride])

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


class Canvas:
    def __init__(self, w=64, h=64, bg=(20, 24, 38)):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill(bg)

    def fill(self, col):
        r, g, b = col
        for i in range(0, len(self.px), 3):
            self.px[i] = r
            self.px[i + 1] = g
            self.px[i + 2] = b

    def pset(self, x, y, col):
        ix, iy = int(x), int(y)
        if 0 <= ix < self.w and 0 <= iy < self.h:
            i = (iy * self.w + ix) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = col

    def rect(self, x, y, w, h, col):
        for yy in range(int(y), int(y + h)):
            for xx in range(int(x), int(x + w)):
                self.pset(xx, yy, col)

    def circle(self, cx, cy, r, col):
        r2 = r * r
        for yy in range(int(cy - r - 1), int(cy + r + 2)):
            for xx in range(int(cx - r - 1), int(cx + r + 2)):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r2:
                    self.pset(xx, yy, col)

    def finish_disc_rim(self):
        """Draws clean CD outer rim and 10px center hub deadzone."""
        cx, cy = self.w * 0.5, self.h * 0.5
        for y in range(self.h):
            for x in range(self.w):
                d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
                if d > self.w * 0.48:
                    self.pset(x, y, (18, 22, 30))
                elif d < 10.0:
                    self.pset(x, y, (195, 202, 214) if d > 6.5 else (32, 36, 44))

    def save(self, path):
        write_png_rgb(path, self.w, self.h, self.px)


def make_starter_disc_art(slug, out_path):
    """Generates a deterministic, high-contrast starter 64x64 CD label."""
    h = int(hashlib.md5(slug.encode("utf-8")).hexdigest()[:8], 16)
    palettes = [
        ((32, 46, 86), (255, 212, 72), (92, 216, 255)),
        ((76, 26, 48), (255, 118, 92), (255, 228, 128)),
        ((24, 68, 56), (98, 242, 156), (242, 232, 108)),
        ((58, 34, 88), (224, 122, 255), (104, 228, 255)),
        ((82, 44, 24), (255, 182, 72), (248, 240, 220)),
    ]
    bg, c1, c2 = palettes[h % len(palettes)]
    cv = Canvas(64, 64, bg)
    # Sunburst / stripes
    for y in range(64):
        for x in range(64):
            ang = math.atan2(y - 31.5, x - 31.5)
            if int((ang + math.pi) / (math.pi / 6)) % 2 == 0:
                cv.pset(x, y, (min(255, bg[0] + 18), min(255, bg[1] + 18), min(255, bg[2] + 22)))
    cv.circle(32, 32, 24, c1)
    cv.circle(32, 32, 19, bg)
    cv.rect(10, 27, 44, 10, c2)
    cv.finish_disc_rim()
    cv.save(out_path)
