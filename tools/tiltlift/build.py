# Builds TILT LIFT's models and sounds (discs/tiltlift). Run: python tools/tiltlift/build.py
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DISC = os.path.join(HERE, "..", "..", "discs", "tiltlift")


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="\n") as f:
        f.write(text)


# ---------------------------------------------------------------- models
# A hole in the board: a white rim (tinted when drawn) round a black well. Its axis points out of the board (+z).
write(os.path.join(DISC, "models", "hole.txt"), "pyxmodel 1\n"
      "part cyl 0 0 0.012 1.08 0.024 1.08 90 0 0 ffffff - -\n"
      "part cyl 0 0 0.026 0.86 0.03 0.86 90 0 0 040406 - -\n")
# the ball return cup at the bottom right
write(os.path.join(DISC, "models", "lever.txt"), "pyxmodel 1\n"
      "part cyl 0 0.35 0 0.09 0.7 0.09 0 0 0 9aa0aa - -\n"
      "part ball 0 0.78 0 0.26 0.26 0.26 0 0 0 ffffff - -\n")


# ---------------------------------------------------------------- sounds
def sound(name, synth, steps, bpm, notes):
    text = "pyxsound 1\nsynth %s\npattern %d %d\n" % (synth, steps, bpm)
    for n in notes:
        text += "note %d %d %d\n" % n
    write(os.path.join(DISC, "sounds", name + ".txt"), text)


sound("tick", "noise 0.10 0 0.02 0 0.02 0 0.6", 2, 600, [(0, 90, 1)])                 # the ball rolling
sound("motor", "saw 0.07 0 0.06 0.3 0.04 0 0.3", 2, 600, [(0, 31, 1)])               # a lift motor
sound("clack", "noise 0.35 0 0.05 0 0.04 0 0.7", 2, 600, [(0, 60, 1)])               # ball hits the end stop
sound("drop", "square 0.25 0 0.08 0 0.06 0 0.5", 4, 500, [(0, 48, 1), (1, 40, 1)])   # ball out of the return
sound("good", "pulse 0.3 0.003 0.1 0.2 0.18 0.1 0.9", 16, 420,
      [(0, 72, 2), (2, 76, 2), (4, 79, 2), (6, 84, 6)])
sound("bad", "saw 0.3 0 0.3 0.2 0.3 0.1 0.6", 16, 300, [(0, 55, 2), (2, 50, 2), (4, 43, 6)])
sound("plunk", "sine 0.4 0 0.12 0 0.1 0 1", 4, 400, [(0, 40, 1), (1, 33, 2)])        # down a hole
sound("bonus", "square 0.06 0 0.02 0 0.02 0 0.4", 2, 800, [(0, 88, 1)])
sound("start", "pulse 0.25 0.003 0.08 0.2 0.1 0.1 0.8", 16, 360,
      [(0, 60, 2), (2, 64, 2), (4, 67, 2), (6, 72, 2), (8, 67, 2), (10, 72, 6)])
sound("over", "tri 0.35 0.01 0.4 0.3 0.4 0.1 0.6", 16, 200, [(0, 60, 3), (4, 56, 3), (8, 53, 3), (12, 48, 4)])
sound("win", "pulse 0.3 0.003 0.1 0.3 0.2 0.1 0.9", 32, 420,
      [(0, 72, 2), (2, 76, 2), (4, 79, 2), (6, 84, 4), (12, 79, 2), (14, 84, 2), (16, 88, 8)])
sound("hum", "saw 0.05 0.5 0.3 1 0.5 0 0.06", 16, 60, [(0, 36, 16), (0, 43, 16)])    # the cabinet, idling
print("built", os.path.normpath(DISC))
