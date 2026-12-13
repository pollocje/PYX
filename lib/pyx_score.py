# PYX Standardized High-Score Normalization & Formatting (0..6,000 universal scale)

import math
from pyx import *

MAX_SCORE = 6000


def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def quick_score(norm_0_to_1, max_score=6000):
    """Linear 0..6,000 score for timed / fixed-goal quick games."""
    n = clamp(float(norm_0_to_1), 0.0, 1.0)
    return int(round(n * max_score))


def endurance_score(raw, k, clear_bonus=0, max_score=6000):
    """Asymptotic 0..6,000 curve for survival/endurance games.
    Choose k so a strong run yields raw ~= k..1.5*k (~3,700..4,500 pts).
    """
    r = max(0.0, float(raw))
    if k <= 0.0:
        return 0
    base = 5800.0 * (1.0 - math.exp(-r / float(k)))
    return int(clamp(round(base + clear_bonus), 0, max_score))


def fmt_detail(s, max_len=12):
    """Uppercase telemetry-dense detail string capped at 12 chars (matches hub results)."""
    clean = str(s).strip().upper()
    if len(clean) > max_len:
        clean = clean[:max_len]
    return clean


def fmt_time(sec):
    s = max(0.0, float(sec))
    tenths = int(round(s * 10.0))
    return str(tenths // 10) + "." + str(tenths % 10)


def fmt_mmss(sec):
    s = max(0.0, float(sec))
    m = int(s // 60)
    rem = s - m * 60.0
    ts = fmt_time(rem)
    if rem < 10.0:
        ts = "0" + ts
    return str(m) + ":" + ts


class ScoreTracker:
    """Once-only score submission guard + local best tracker."""
    def __init__(self):
        self.best = 0
        self.reset()

    def reset(self):
        self.score = 0
        self.detail = ""
        self.submitted = False

    def submit(self, score, detail=""):
        sc = int(clamp(round(score), 0, MAX_SCORE))
        det = fmt_detail(detail)
        self.score = sc
        self.detail = det
        if sc > self.best:
            self.best = sc
        if not self.submitted:
            self.submitted = True
            challenge_submit(sc, det)
        return sc, det
