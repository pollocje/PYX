"""Synthesizes loon calls as WAV files (plain Python, no numpy).

    python tools/loon_call.py <out folder>

Writes loon_wail.wav, loon_tremolo.wav and loon_yodel.wav. Each call is a voice whose pitch follows a
smooth contour (glides between notes), with a slow vibrato, a few soft overtones for the hollow tone,
a little breath, and the lake: an echo off the far shore plus a reverb tail.
"""
import math
import random
import struct
import sys
import wave

RATE = 44100
random.seed(7)


def smoothstep(t):
    t = 0.0 if t < 0 else (1.0 if t > 1 else t)
    return t * t * (3 - 2 * t)


def contour(keys, t):
    # keys: [(time, value)], eased between them
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t < t1:
            return v0 + (v1 - v0) * smoothstep((t - t0) / (t1 - t0))
    return keys[-1][1]


def voice(length, pitch, amp, vib_rate=5.2, vib_depth=0.006, fm=None, am=None, harm=(1.0, 0.22, 0.10, 0.04),
          breath=0.025):
    """pitch(t) Hz, amp(t) 0..1; fm/am(t) extra pitch factor / amplitude factor (the tremolo's wobble)."""
    n = int(length * RATE)
    out = [0.0] * n
    ph = 0.0
    lp = 0.0
    for i in range(n):
        t = i / RATE
        f = pitch(t)
        # vibrato grows into a held note
        f *= 1 + vib_depth * math.sin(2 * math.pi * vib_rate * t) * min(1.0, t / 0.6)
        if fm:
            f *= fm(t)
        ph += 2 * math.pi * f / RATE
        s = 0.0
        for k, h in enumerate(harm):
            s += h * math.sin(ph * (k + 1))
        # breath: low-passed noise, a touch louder at the start of the call
        lp += 0.08 * (random.uniform(-1, 1) - lp)
        s += lp * breath * 6
        a = amp(t)
        if am:
            a *= am(t)
        out[i] = s * a
    return out


def lake(dry, room=0.32, echo_delay=0.42, echo_gain=0.22):
    """Add the lake: the far shore's echo (darker, later) and a soft reverb tail."""
    tail = int(2.2 * RATE)
    n = len(dry) + tail
    x = dry + [0.0] * tail
    # far shore echo, low-passed
    d = int(echo_delay * RATE)
    echo = [0.0] * n
    lp = 0.0
    for i in range(d, n):
        lp += 0.25 * (x[i - d] - lp)
        echo[i] = lp * echo_gain
    # Schroeder reverb: parallel combs then allpasses
    rev = [0.0] * n
    for delay, fb in ((1557, 0.84), (1617, 0.83), (1491, 0.85), (1422, 0.86)):
        buf = [0.0] * delay
        j = 0
        damp = 0.0
        for i in range(n):
            y = buf[j]
            damp += 0.35 * (y - damp)
            buf[j] = x[i] + damp * fb
            j = (j + 1) % delay
            rev[i] += y * 0.25
    for delay, g in ((225, 0.5), (556, 0.5)):
        buf = [0.0] * delay
        j = 0
        for i in range(n):
            b = buf[j]
            y = -g * rev[i] + b
            buf[j] = rev[i] + g * y
            j = (j + 1) % delay
            rev[i] = y
    return [x[i] + echo[i] + rev[i] * room for i in range(n)]


def write(path, samples, peak=0.85):
    m = max(abs(s) for s in samples) or 1.0
    k = peak / m
    # fade the very end so the tail never clicks
    fade = int(0.3 * RATE)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        frames = bytearray()
        n = len(samples)
        for i, s in enumerate(samples):
            if i > n - fade:
                s *= (n - i) / fade
            frames += struct.pack("<h", int(max(-1.0, min(1.0, s * k)) * 32767))
        w.writeframes(bytes(frames))


def wail():
    # the classic wail: a low note, a long glide up to a higher one, a small rise, then a falling fade
    keys = [(0.0, 560), (0.28, 690), (1.15, 720), (1.45, 1010), (2.6, 1050), (2.85, 1180), (3.9, 1200), (4.4, 1080)]
    amp = [(0.0, 0.0), (0.18, 0.75), (1.1, 0.9), (1.3, 0.7), (1.55, 1.0), (2.7, 0.95), (2.9, 0.85),
           (3.7, 0.8), (4.4, 0.0)]
    dry = voice(4.4, lambda t: contour(keys, t), lambda t: contour(amp, t))
    return lake(dry)


def tremolo():
    # the "laugh": a quivering note that wobbles fast in pitch and loudness, two bursts
    keys = [(0.0, 1050), (0.25, 1180), (1.0, 1230), (1.35, 1150), (1.6, 1200), (2.4, 1240), (2.7, 1120)]
    amp = [(0.0, 0.0), (0.06, 0.9), (1.1, 0.85), (1.3, 0.0), (1.45, 0.0), (1.52, 0.9), (2.5, 0.8), (2.7, 0.0)]

    def rate(t):
        return 9.5 + 1.5 * math.sin(t * 2.1)

    def fm(t):
        return 1 + 0.07 * math.sin(2 * math.pi * rate(t) * t)

    def am(t):
        return 0.55 + 0.45 * (0.5 + 0.5 * math.sin(2 * math.pi * rate(t) * t + 0.6)) ** 1.5

    dry = voice(2.7, lambda t: contour(keys, t), lambda t: contour(amp, t), vib_depth=0.0, fm=fm, am=am,
                harm=(1.0, 0.3, 0.12, 0.05))
    return lake(dry, room=0.28)


def yodel():
    # the male's territorial yodel: rising intro notes, then repeated "oo-AH-lee" phrases
    keys = [(0.0, 600), (0.3, 760), (0.7, 780), (0.85, 700), (1.0, 640), (1.3, 860), (1.75, 880), (1.9, 760),
            (2.05, 700)]
    amp = [(0.0, 0.0), (0.12, 0.8), (0.7, 0.8), (0.95, 0.2), (1.05, 0.2), (1.2, 0.9), (1.75, 0.9), (2.0, 0.25)]
    t = 2.05
    for rep in range(3):
        lo = 760 - rep * 10
        hi = 1300 + rep * 15
        mid = 1040
        keys += [(t + 0.12, hi), (t + 0.42, hi + 20), (t + 0.55, mid), (t + 0.78, mid - 20), (t + 0.9, lo)]
        amp += [(t + 0.1, 1.0), (t + 0.45, 0.95), (t + 0.52, 0.6), (t + 0.58, 0.85), (t + 0.8, 0.75),
                (t + 0.92, 0.3)]
        t += 0.92
    amp += [(t + 0.25, 0.0)]
    end = t + 0.25
    dry = voice(end, lambda x: contour(keys, x), lambda x: contour(amp, x), vib_rate=5.8, vib_depth=0.005)
    return lake(dry)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    for name, make in (("loon_wail", wail), ("loon_tremolo", tremolo), ("loon_yodel", yodel)):
        write(out + "/" + name + ".wav", make())
        print("wrote", name)
