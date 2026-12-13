# PYX Canonical WarioWare / High-Score Game Loop State Machine
# Handles: title -> verb_flash (0.9s in challenge_mode) -> play -> over,
# dt clamping, challenge_seed(), restart guards, and game-over debounce.

from pyx import *
from pyx_score import ScoreTracker
from pyx_ui import ui_verb_flash, COL_GOLD


def clamp_dt(max_dt=0.05):
    d = dt()
    return max_dt if d > max_dt else (0.0 if d < 0.0 else d)


class RunLoop:
    def __init__(self, verb="PLAY!", verb_sub="", verb_dur=0.9, verb_col=0xffe058, fixed_seed=False):
        self.verb = verb
        self.verb_sub = verb_sub
        self.verb_dur = verb_dur
        self.verb_col = verb_col
        self.fixed_seed = fixed_seed
        self.scores = ScoreTracker()
        self.state = "title"
        self.verb_t = 0.0
        self.over_t = 0.0
        self.run_t = 0.0
        self.headline = "RUN COMPLETE"

    def boot(self, on_start):
        """Call inside _init(). Skips title into WarioWare verb flash in challenge_mode()."""
        self.scores.reset()
        self.over_t = 0.0
        self.run_t = 0.0
        if challenge_mode():
            self.begin_run(on_start, show_verb=True)
        else:
            self.state = "title"

    def begin_run(self, on_start, show_verb=False):
        if challenge_mode() and not self.fixed_seed:
            seed_rnd(challenge_seed())
        self.scores.reset()
        self.run_t = 0.0
        self.over_t = 0.0
        on_start()
        if show_verb and self.verb_dur > 0.0:
            self.state = "verb"
            self.verb_t = 0.0
        else:
            self.state = "play"

    def finish(self, score, detail="", headline="RUN COMPLETE"):
        if self.state == "over":
            return
        mouse_lock(False)
        self.state = "over"
        self.over_t = t()
        self.headline = headline
        self.scores.submit(score, detail)

    def step(self, on_start):
        """Call at top of _update(). Returns (d, active_play_bool)."""
        d = clamp_dt()
        if self.state == "title":
            if btnp(4) or keyp("space") or keyp("enter") or mouse_btnp(0):
                self.begin_run(on_start, show_verb=False)
            return d, False

        if self.state == "verb":
            self.verb_t += d
            if self.verb_t >= self.verb_dur:
                self.state = "play"
            return d, False

        if self.state == "over":
            if not challenge_mode() and (t() - self.over_t) > 0.55:
                if btnp(4) or keyp("space") or keyp("enter") or keyp("r") or mouse_btnp(0):
                    self.begin_run(on_start, show_verb=False)
            return d, False

        # Active gameplay
        if not challenge_mode() and keyp("r"):
            self.begin_run(on_start, show_verb=False)
            return d, False

        self.run_t += d
        return d, True

    def draw_verb(self):
        if self.state == "verb":
            p = self.verb_t / max(0.01, self.verb_dur)
            ui_verb_flash(self.verb, self.verb_sub, p, self.verb_col)
