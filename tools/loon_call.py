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
    """Realistic Common Loon tremolo ('laugh'): two rapid bursts of asymmetric upward-scooping
    syllables with syrinx formant bloom, airy breath, and a far-shore lake echo."""
    # (start_time, n_syllables, base_freqs, leap_ratio, rate_hz)
    bursts = [
        # Burst 1: eager rising laugh (6 pulses)
        (0.03, [
            (0.112, 930, 1.18, 0.72),
            (0.105, 1020, 1.21, 0.90),
            (0.100, 1100, 1.23, 1.00),
            (0.098, 1140, 1.22, 0.96),
            (0.102, 1120, 1.19, 0.86),
            (0.114, 1040, 1.15, 0.62),
        ]),
        # Burst 2: slightly higher, brighter answering laugh (7 pulses)
        (0.84, [
            (0.104, 1010, 1.20, 0.82),
            (0.096, 1120, 1.24, 0.96),
            (0.094, 1190, 1.25, 1.00),
            (0.094, 1210, 1.23, 0.98),
            (0.098, 1170, 1.21, 0.88),
            (0.106, 1100, 1.17, 0.72),
            (0.125, 990, 1.11, 0.48),
        ]),
    ]
    total_dry = 1.80
    n = int(total_dry * RATE)
    dry = [0.0] * n
    ph = 0.0
    lp_noise = 0.0
    bp_noise = 0.0
    rng = random.Random(19)

    # Precompute syllable intervals with tiny organic jitter
    syls = []
    for t0, items in bursts:
        t = t0
        for idx, (dur, f0, leap, peak_a) in enumerate(items):
            d = dur * (1.0 + rng.uniform(-0.025, 0.025))
            f = f0 * (1.0 + rng.uniform(-0.012, 0.012))
            syls.append((t, t + d, f, leap, peak_a, idx == len(items) - 1))
            t += d * 0.94  # slight overlap so syllables flow continuously like a real syrinx

    # Build continuous pitch/amp/brightness envelopes across dry samples
    s_idx = 0
    for i in range(n):
        t = i / RATE
        while s_idx + 1 < len(syls) and t > syls[s_idx][1]:
            s_idx += 1
        # Evaluate contribution of current (and possibly next overlapping) syllable
        a_tot = 0.0
        f_num = 0.0
        bright_num = 0.0
        for j in (s_idx, s_idx + 1):
            if j >= len(syls):
                break
            st, en, f0, leap, peak_a, is_last = syls[j]
            if st <= t <= en:
                u = (t - st) / (en - st)
                # Crisp laughing syllable envelope: quick rise, bright crest, soft dip
                if u < 0.22:
                    env = smoothstep(u / 0.22)
                elif u < 0.58:
                    env = 1.0 - 0.12 * smoothstep((u - 0.22) / 0.36)
                else:
                    tail_floor = 0.0 if is_last else 0.10
                    env = (0.88 - tail_floor) * (1.0 - smoothstep((u - 0.58) / 0.42)) + tail_floor
                env *= peak_a
                # Asymmetric rapid pitch scoop: jumps up on the "ha!", drops cleanly into trough
                if u < 0.36:
                    scoop = smoothstep(u / 0.36)
                else:
                    scoop = 1.0 - smoothstep((u - 0.36) / 0.64)
                # Subtle pitch glide downward on the final trailing syllable
                end_drop = (1.0 - 0.10 * smoothstep(u)) if is_last else 1.0
                f_cur = f0 * (1.0 + (leap - 1.0) * scoop) * end_drop
                a_tot += env
                f_num += f_cur * env
                bright_num += scoop * env

        if a_tot <= 1e-5:
            continue
        f = f_num / a_tot
        bright = bright_num / a_tot
        # Gentle organic syrinx micro-tremor
        f *= 1.0 + 0.006 * math.sin(2 * math.pi * 24.0 * t)
        ph += 2 * math.pi * f / RATE

        # Hollow flute-like fundamental + tracheal formant bloom on the crest of each syllable
        h2 = 0.14 + 0.24 * bright
        h3 = 0.03 + 0.09 * bright
        h4 = 0.01 + 0.03 * bright
        s = (math.sin(ph)
             + h2 * math.sin(2.0 * ph + 0.3)
             + h3 * math.sin(3.0 * ph + 0.6)
             + h4 * math.sin(4.0 * ph))

        # Band-limited airy syrinx breathiness that peaks at syllable onset
        raw_n = rng.uniform(-1.0, 1.0)
        lp_noise += 0.16 * (raw_n - lp_noise)
        bp_noise += 0.03 * (lp_noise - bp_noise)
        breath = (lp_noise - bp_noise) * (0.14 + 0.16 * bright)

        dry[i] = (s + breath) * min(1.0, a_tot)

    # Subtle water-surface early reflection (~38ms) before the far-shore lake echo
    d_water = int(0.038 * RATE)
    for i in range(n - 1, d_water - 1, -1):
        dry[i] += dry[i - d_water] * 0.14

    return lake(dry, room=0.26, echo_delay=0.38, echo_gain=0.20)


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
