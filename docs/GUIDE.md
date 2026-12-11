# PYX User Guide

PYX is a tiny fantasy console for making **PlayStation 1–style 3D games**. Everything lives in one app:
you write your game in **Python**, build levels in the **map editor**, make characters and props in the
**model editor**, animate them, make sound effects and music in the **sound editor**, paint textures in the
**texture painter**, and press **Run**.

---

## Contents

1. [Getting started](#1-getting-started)
2. [The editor window](#2-the-editor-window)
3. [Your first game](#3-your-first-game)
4. [Code editor](#4-code-editor)
5. [Map editor](#5-map-editor)
6. [Model editor](#6-model-editor)
7. [Animation](#7-animation)
8. [Sound editor](#8-sound-editor)
9. [Texture painter](#9-texture-painter)
10. [Python reference](#10-python-reference)
11. [Recipes](#11-recipes)
12. [Discs and files](#12-discs-and-files)
13. [Sharing PYX](#13-sharing-pyx)
14. [Troubleshooting](#14-troubleshooting)
15. [Particle effects](#15-particle-effects)
16. [Physics](#16-physics)

> **About shortcuts:** **Cmd** means **Cmd** on a Mac and **Ctrl** on Windows. (Ctrl also works on a Mac.)

---

## 1. Getting started

### Opening PYX

| Platform | How to open |
|---|---|
| **Mac** | Unzip `PYX-mac.zip` and double-click **PYX.app**. The first time, macOS may block it because it isn't signed: right-click the app, choose **Open**, then **Open** again. (Or go to System Settings → Privacy & Security → **Open Anyway**.) |
| **Windows** | Unzip `PYX-windows.zip` and double-click **PYX/PYX.exe**. If you see "Windows protected your PC", click **More info**, then **Run anyway**. |

PYX opens the first game in its discs folder in the editor. Press **Cmd+R** (or click the green **RUN** button) to play it.
Press **Ctrl+Q** and answer **YES** to come back to the editor.

### Where your work is saved

| Platform | Location |
|---|---|
| Mac | `Documents/PYX/discs/<game>` (copied there the first time PYX opens) |
| Windows | the `discs/<game>` folder next to `PYX.exe` |

Saving happens with **Cmd+S**, and automatically every time you press **Run**.

---

## 2. The editor window

```
┌────────┬─────────────────────────────────────────┐
│  PYX   │                                         │
│ ▶ RUN  │                                         │
│        │         the selected tool               │
│ CODE 1 │       (code, map, model, ...)           │
│ MAP  2 │                                         │
│ MODEL 3│                                         │
│ SOUND 4│                                         │
│ PAINT 5│                                         │
│ FX   6 │                                         │
│        │                                         │
│ DRIVE  │                                         │
│ demo   │                                         │
└────────┴─────────────────────────────────────────┘
```

| Shortcut | What it does |
|---|---|
| **Cmd+R** | Save everything and run the game |
| **Ctrl+Q** (in game) | Ask "Would you like to quit this game?": **YES** returns to the editor, **NO** carries on. The game is paused (time, sound) while it asks. Pick with the mouse, **←/→** and **Enter**, or **Y**/**N** |
| **Cmd+R** (in game) | Restart the game |
| **Cmd+S** | Save everything (code, map, current model, current sound) |
| **Cmd+1 … Cmd+6** | Switch to Code / Map / Model / Sound / Paint / FX |
| **Cmd+O** (or click **DRIVE** in the sidebar) | Open a different disc |
| **F9** (or click **DISCS** in the sidebar) | Open the disc case: flip through your games in a CD wallet (see [Discs and files](#12-discs-and-files)) |
| **F10** (or click **RES** in the sidebar) | Switch the editor between 1X (480x360, big pixels) and 2X (1280x960, finer text, more room and a bigger window). Remembered next time; games always render at 320x240, shown larger in the bigger window |
| **F11** | Toggle fullscreen |

- If you try to close PYX with unsaved changes, it warns you first. Close again to discard them.
- If your game crashes, PYX jumps back to the **Code** tab with the broken line **highlighted in red** and
  the error message at the bottom.

---

## 3. Your first game

A game is a Python file (`main.py`) with up to three special functions:

```python
def _init():      # runs once when the game starts
    ...

def _update():    # runs 60 times a second: move things, read buttons
    ...

def _draw():      # runs after _update: draw the frame
    ...
```

Here's a complete game: a cube you can move around.

```python
def _init():
    global x, z
    x, z = 0, 0

def _update():
    global x, z
    if btn(0): x -= 0.1   # left
    if btn(1): x += 0.1   # right
    if btn(2): z -= 0.1   # up (forward)
    if btn(3): z += 0.1   # down (back)

def _draw():
    cls(0x203040)                     # sky color
    cam(0, 5, 8, 0, 0, 0)             # camera at (0,5,8) looking at (0,0,0)
    plane(0, 0, 0, 20, 20, 0x7a9a6a)  # the ground
    cube(x, 0.5, z, color=0xff8800)   # the player
```

Things to know:

- **Variables that live between frames** must be declared with `global` inside the function that changes them.
- **Colors** are hex numbers: `0xRRGGBB`. For example `0xff0000` is red and `0xffffff` is white.
- **The screen** is 320×240 pixels. `text()` and `rect()` use those coordinates, with (0,0) at the top left.
- **Directions in 3D:**
  - **forward is −Z**, right is +X, up is +Y.
  - A **yaw** of 0 faces forward, 90 faces right, 180 faces back and 270 faces left.
  - Every `ry=` in PYX uses the same turning direction (clockwise, seen from above).

---

## 4. Code editor

The **CODE** tab edits your disc's `main.py`. It has Python syntax colors, line numbers and a status bar
(file name, line and column).

### Editing

| Keys | Action |
|---|---|
| **Cmd+Z** / **Cmd+Shift+Z** (or **Cmd+Y**) | Undo / redo |
| **Cmd+C / Cmd+X / Cmd+V** | Copy / cut / paste |
| **Cmd+A** | Select all |
| **Cmd+/** | Comment / uncomment the selected lines |
| **Tab** / **Shift+Tab** | Indent / unindent (works on several selected lines) |
| **Enter** | New line, keeping your indent (adds a level after a `:`) |
| **Backspace** | In leading spaces, removes a whole indent level (4 spaces) |
| **Alt+Backspace** / **Cmd+Backspace** | Delete the previous word / to the start of the line |

### Moving around

| Keys / mouse | Action |
|---|---|
| Arrow keys | Move (hold **Shift** to select) |
| **Alt+←/→** | Jump by word |
| **Cmd+←/→** | Start / end of line |
| **Cmd+↑/↓** | Start / end of file |
| **Home** | First non-space character (press again for column 0) |
| **Page Up/Down** | Scroll a page |
| Click / drag / double-click | Place the cursor / select / select a word |
| Mouse wheel | Scroll |

You can also edit `main.py` in another editor (VS Code etc.). When the file changes on disk, PYX reloads it
in the editor and, if the game is running, restarts it.

---

## 5. Map editor

The **MAP** tab builds the level for your game. A map has two kinds of things in it:

- **Brushes:** boxes used for floors, walls, platforms and stairs. Each has a color, an optional
  **texture**, and a **SOLID** switch (solid brushes block the player and can be stood on).
- **Things:** markers that your code reads, such as where the player starts, a camera, or a coin. They're
  invisible in the game unless your code draws something for them.

The map is saved as `map.txt` in your disc.

### Layout

```
┌ toolbar: SELECT BRUSH THING │ TOP 3D │ GRID ─────────────┐
│                                         │ OBJECTS         │
│          view (top-down or 3D)          │  box 24x24      │
│                                         │  player_start   │
│                                         │  coin ...       │
├─────────────────────────────────────────┤                 │
│ properties of what's selected           │                 │
└─────────────────────────────────────────┴─────────────────┘
```

### Tools

| Key | Tool | How to use |
|---|---|---|
| **V** | Select | Click a box or thing to select it. Drag it to move it. Drag a box's **edge** (yellow handles) to resize it. |
| **B** | Brush | Drag a rectangle on the grid to create a box. Its bottom height, height, color and texture come from the panel below (**NEW BRUSH**). |
| **T** | Thing | Click to place a thing. Pick its type in the panel first. |

### Views

- **TOP** (default): looking straight down. Up on the screen is **forward (−Z)**.
  Scroll to zoom; drag with the right or middle mouse button to pan.
- **3D**: a live preview using the real game renderer, so it looks exactly like the game.
  Hold the **right mouse button** and use **W A S D** to fly, **Q / E** to go down / up, and **Shift** to go faster.
  Scroll to move forward or back. Click to select.
- **Tab** switches between the two views.

### Other shortcuts

| Keys | Action |
|---|---|
| Arrow keys | Nudge the selection by one grid step |
| **Shift+↑/↓** (or Page Up/Down) | Move the selection up / down |
| **G** | Change grid size (0.25 / 0.5 / 1 / 2) |
| **F** | Focus the view on the selection |
| **Delete** / **Backspace** | Delete the selection |
| **Cmd+D** | Duplicate |
| **Cmd+Z** / **Cmd+Shift+Z** | Undo / redo |
| **Esc** | Deselect and go back to the Select tool |

Clicking a name in the **OBJECTS** list selects that object and moves the view to it.

### The properties panel

**Number fields:** drag sideways on a field to change it, or hover over it and use the mouse wheel.

| Selected | What you can edit |
|---|---|
| A box | Texture (`< >`), **SOLID**, position **X Y Z** (bottom corner), size **W H D**, color |
| A thing | **TYPE**, **NAME** (click and type, Enter to finish), type presets, position, **YAW** (facing), **PITCH** (looking up/down). Cameras have a **VIEW** button that shows what they see. |
| Nothing | **World settings:** sky color (also the fog color), fog start and end distance, **AMBIENT** light, and the sun's direction (**SUN YAW / SUN PITCH**) |

Handy sizes: a floor is usually **Y −1, H 1** (its top at 0). A wall is **Y 0, H 3**.

### Things and what they mean

PYX doesn't give things built-in behavior. **Your code decides what each type does.** Some conventions:

| Type | Typical use |
|---|---|
| `player_start` | Where the player spawns, and which way they face (yaw) |
| `camera` | A fixed camera view. Use `cam_thing()` in Python to look through it. |
| `coin`, `enemy`, `tree`, `door`… | Anything you like. Find them with `map_things("coin")`. |

Give a thing a **NAME** if you need to find one specific thing, for example a camera named `overview`.

### Textures

Paint textures in the **PAINT** tab (see [Texture painter](#9-texture-painter)), or put PNG images in your
disc's `textures/` folder yourself, for example `textures/brick.png`. They show up in the texture
pickers automatically, called by their file name (`brick`). Small images look best: 32×32 or 64×64.
A texture repeats every 2 world units on map boxes. `checker` is built in.

---

## 6. Model editor

The **MODEL** tab builds 3D models out of simple **parts**. Each part is one of eight shapes:

| Shape | Looks like |
|---|---|
| `box` | a cube / brick |
| `wedge` | a ramp (tall at the back, sloping down to the front) |
| `cyl` | a cylinder (8 sides) |
| `cone` | a cone |
| `pyr` | a square pyramid |
| `ball` | a low-poly sphere |
| `tube` | a smooth round cylinder (24 sides, soft shading): good for arms, legs and pipes |
| `orb` | a smooth round ball (soft shading): good for heads, bodies and anything that shouldn't look blocky |

Every part has a position, size, rotation, color, texture and (optionally) a **group** for animation.
Each model is saved as `models/<name>.txt`.

### The toolbar

| Control | What it does |
|---|---|
| `<` `>` | Switch between the disc's models (the current one is saved first) |
| Name box | Click, type a new name, press **Enter** to rename |
| `*` | Shows when the model has unsaved changes |
| **NEW** | Make a new model |
| **GRID** | Snap size (0.0625 / 0.125 / 0.25 / 0.5) |
| **BUILD / ANIMATE** | Switch between building and [animating](#7-animation) |

### Building (BUILD mode)

| Mouse / keys | Action |
|---|---|
| Click a shape button on the right (**BOX, WEDGE…**) | Add a part. It stacks on top of the selected part. |
| Click a part | Select it |
| Drag a part | Move it along the ground |
| **Shift**+drag a part | Move it up / down |
| Drag empty space, or right-drag | Orbit the camera |
| **Shift**+right-drag, or middle-drag | Pan |
| Mouse wheel | Zoom |
| **F** | Frame the whole model |
| Arrow keys / **Shift+↑↓** | Nudge the selected part |
| **M** | **Mirrored copy** on the other side (great for arms, legs, eyes) |
| **Cmd+D** | Copy |
| **Delete** | Delete the part |
| **Cmd+Z** / **Cmd+Shift+Z** | Undo / redo |

The panel below lets you change the selected part's **SHAPE** (click to cycle), texture, **X Y Z** position,
**W H D** size, **RX RY RZ** rotation (degrees), color and **GROUP**.

### Tips

- **Models face −Z.** That's the **green arrow** on the ground. Build your character facing the arrow.
- **Put the feet at Y = 0.** The model's origin is where `model()` places it, so a character standing on
  the ground should have its lowest part sitting on the grid.
- The red line is the X axis; the blue line is the Z axis.
- On model parts, a texture covers each face once (on map boxes it repeats every 2 units).

### Using a model in your game

```python
model("tree", 4, 0, -3)                 # draw "tree" at (4, 0, -3)
model("player", px, py, pz, ry=face)    # turned to face a direction
model("rock", 0, 0, 0, s=2)             # twice as big
model("ghost", x, y, z, color=0x8888ff) # tinted
```

To place models in a level, put **things** in the map (for example type `tree`) and draw a model at each one:

```python
for th in map_things("tree"):
    model("tree", th.x, th.y, th.z, ry=th.yaw)
```

---

## 7. Animation

Animation works like Blockbench: you put parts into **groups**, then make **keyframes** that turn or move those
groups over time.

### Step 1: make groups (BUILD mode)

1. Select a part, for example the left arm.
2. Click **NEW GROUP** in the panel. The group's **pivot** (the point it rotates around) starts at the
   **top** of the part, which is right for shoulders and hips.
3. To add more parts to that group, select them and use the **GROUP `< >`** picker.

Name groups ending in `_l` / `_r` (like `arm_l`, `arm_r`). When you mirror a part with **M**, the copy
automatically goes into the matching group.

### Step 2: set up groups (ANIMATE mode)

Click **ANIMATE** in the toolbar. Click a part in the view, or a name in the **GROUPS** list, to pick its group.

- **GROUP:** rename it (type, then **Enter**).
- **PIVOT:** the point it rotates around, shown as a small red/green/blue cross.
- **PARENT:** click to cycle. A group follows its parent's movement. For example, make `arm_l` and `head`
  children of `body` so they move when the body bobs.

### Step 3: make an animation

1. Click **NEW** next to **ANIM** and rename it (e.g. `walk`).
2. Set **LEN** (length in seconds) and **LOOP** (on for walking, off for one-shot moves like a jump).
3. Click or drag on the **timeline** to move the red playhead.
4. Drag the **TURN X/Y/Z** (degrees) or **MOVE X/Y/Z** values. This **creates a keyframe** for the selected
   group at the playhead (a yellow mark on the timeline).
5. Move the playhead and pose again. PYX blends smoothly between keyframes.

| Keys | Action |
|---|---|
| **Space** | Play / stop |
| **← / →** | Step the playhead by 0.05 s |
| **Delete** | Delete the selected group's key at the playhead (or click **DEL KEY**) |
| **Esc** | Deselect the group |

For a looping animation you only need the "out" keys. PYX blends from the last key back to the first.
A walk cycle can be just two keys per limb: arm forward at 0.0 s, arm back at 0.3 s, length 0.6 s.

**Turning directions** (for a part hanging down, like an arm or leg):
- **TURN X** swings it forward/back.
- **TURN Z** swings it out to the side.
- **TURN Y** twists it.

Try a value and watch which way it goes.

### Step 4: play it in your game

```python
model("player", px, py, pz, ry=face, anim="walk", t=t())
```

`t` is the time in seconds within the animation. Looping animations wrap around; others stop on their last frame.

Switching between animations:

```python
anim = "walk" if moving else "idle"
model("player", px, py, pz, ry=face, anim=anim, t=t())
```

One-shot animations (start them yourself, and check when they're done):

```python
def _update():
    global attack_start
    if btnp(5):
        attack_start = t()

def _draw():
    since = t() - attack_start
    if since < anim_length("player", "attack"):
        model("player", px, py, pz, ry=face, anim="attack", t=since)
    else:
        model("player", px, py, pz, ry=face, anim="idle", t=t())
```

### Mixing animations, posing and holding things

Three extras let one model do several things at once:

- **`layer=`** plays a second animation on top of `anim`. It only takes over the groups it has keys for. So
  make an `aim` animation that keys just the arms, and the legs keep walking underneath it.
- **`pose=`** turns groups a bit more, on top of whatever the animations do. It takes a dict of
  `"group": (rx, ry, rz)` in degrees. Use it for things worked out in code, like tipping the body to aim up and down.
- **`attach=`** draws another model at a group's pivot, so it moves with that group. It takes a dict of
  `"group": "model"`, such as a gun in a hand. Build the held model around its own origin, which lands on the pivot.
  The value can also be a list of model names, all drawn on that group: `{"torso": ["shirt_torso", "jacket_torso"]}`
  puts on layers of clothing.

```python
model("player", px, py, pz, ry=face,
      anim="walk", t=t(),                  # legs walk...
      layer="aim", layer_t=t(),            # ...arms aim
      pose={"spine": (-look_up, 0, 0)},    # bend at the waist to aim up or down
      attach={"hand_r": "pistol"})         # the pistol model follows the hand
```

---

## 8. Sound editor

The **SOUND** tab makes sound effects and music. A **sound** is a short pattern of notes played by one
simple synthesizer voice, like a tiny tracker. Each sound is saved as `sounds/<name>.txt`.

### The piano roll

```
┌ < name > NEW │ PLAY LOOP ───────────────────────────┐
│ ▐keys▌│  ▬▬    ▬▬▬▬        ▬▬                       │  ← pitch goes up
│ ▐    ▌│      ▬▬      ▬▬▬▬      ▬▬                   │
│ ▐ C4 ▌│                                             │
│       └─ steps (time) go across → ──────────────────┤
├─ WAVE / ENVELOPE / PATTERN controls ────────────────┤
└─────────────────────────────────────────────────────┘
```

| Mouse / keys | Action |
|---|---|
| Click an empty square | Add a note (you hear it). Keep holding and drag right to make it longer. |
| Drag a note | Move it (left/right = time, up/down = pitch) |
| Drag a note's right end | Change its length |
| Right-click a note | Delete it |
| Click the keyboard on the left | Hear that pitch |
| Mouse wheel | Scroll up / down through the pitches (C1 to C7) |
| **Space** | Play / stop (a red line shows where it's playing) |
| **L** | Toggle **LOOP** (play it over and over, like music) |
| Arrow keys | Move the selected note (**Shift+↑/↓** = an octave) |
| **Delete** | Delete the selected note |
| **Cmd+Z** / **Cmd+Shift+Z** | Undo / redo |

Vertical lines mark steps; brighter lines mark every 4 steps (a beat) and every 16 (a bar).
You can put several notes on the same step to play chords. Changes you make while it's playing are heard
as soon as you let go of the mouse.

### Synth controls

**Number fields:** drag sideways or use the mouse wheel.

| Control | What it does |
|---|---|
| **WAVE** | The basic tone. **SQR** (square) and **PULSE** are classic game beeps, **TRI** is soft and flute-like, **SAW** is buzzy, **SINE** is pure, **NOISE** is hiss for explosions, hits and drums (higher notes = brighter hiss). |
| **ATK** (attack) | Seconds to fade in. 0 = instant, which is good for most game sounds. |
| **DEC** (decay) | Seconds to fall from full volume to the sustain level |
| **SUS** (sustain) | Volume (0 to 1) while the note is held |
| **REL** (release) | Seconds to fade out after the note ends |
| **VIBRATO** | Wobbles the pitch (0 = none) |
| **BRIGHT** | 1 = full sound, lower = more muffled (a low-pass filter) |
| **VOL** | Volume of this sound |
| **STEPS** | How long the pattern is, in steps (1–64) |
| **BPM** | Speed. A step is a quarter of a beat, so at 120 BPM a step is 0.125 s. The total length is shown next to it. |

The small graph on the right shows the envelope shape (Attack, Decay, Sustain, Release).

### Ideas

| Sound | Try |
|---|---|
| Coin / pickup | SQR, two quick high notes going up, BPM ~480, ATK 0, short REL |
| Jump | PULSE, 3–4 notes rising fast |
| Hit / explosion | NOISE, one low note, ATK 0, DEC ~0.3, SUS 0 |
| Music | TRI or PULSE, 32 or 64 steps, BPM 90–140, LOOP on. Put a melody up high and a bass line low in the same sound. |

### Playing sounds in your game

```python
sfx("coin")             # play once (several can play at the same time)
sfx("hit", vol=0.5)     # quieter
music("theme")          # loop in the background (replaces any music already playing)
music(None)             # stop the music
stop_sounds()           # stop everything
```

Sounds stop when you quit the game with **Ctrl+Q**.

---

## 9. Texture painter

The **PAINT** tab is a pixel-art editor for the textures in your disc's `textures/` folder: the images used
by map boxes, model parts and `tex="..."` in code.

### Layout

- **Left:** the zoomed canvas. A grey checkerboard shows through **transparent** pixels.
- **Right:** tools, the current color, a 32-color palette, exact **R G B** values, and a live **PREVIEW**: a
  spinning cube on a tiled floor, drawn with the real PSX renderer, so you see exactly how the texture will
  look and tile in the game.
- **Toolbar:** `< >` switch textures · name box (type + **Enter** to rename) · **NEW** · size for new
  textures (16×16 / 32×32 / 64×64, click to change) · `*` = unsaved changes.

### Tools

| Key | Tool | Use |
|---|---|---|
| **P** | Pen | Click or drag to draw |
| **E** | Erase | Makes pixels **transparent**. Transparent parts are see-through in the game, which is good for leaves, fences and grates. |
| **F** | Fill | Fills the connected area of the same color |
| **L** | Line | Drag from start to end |
| **R** | Rect | Drag to draw a rectangle outline |
| **I** | Pick | Click a pixel to take its color (or **right-click** with any tool, or **Alt+click**) |
| **G** | Grid | Show/hide pixel grid lines |
| **M** | Mirror | Everything you draw is copied to the other half (a blue line marks the middle). Great for faces, symbols, windows. |
| **T** | Tile | Shows the texture repeated 3×3 so you can check the edges join up seamlessly (you can draw in any copy) |
| **Cmd+Z** / **Cmd+Shift+Z** | | Undo / redo |

Click a palette swatch to pick a color, or drag the **R G B** fields for an exact one.

### Saving

**Cmd+S** (or **Run**) saves the texture as a PNG. The map editor, model editor and your game use the new
pixels straight away.

Renaming a texture doesn't update boxes or parts that used the old name; re-pick it in their **TEX** picker.

### Tips

- 32×32 is the sweet spot for the PSX look. Use 16×16 for small details and 64×64 for big hero surfaces.
- Map boxes repeat a texture every 2 units, so make wall/floor textures tile (check with **T**).
- On models each face shows the whole texture once, so a 32×32 face texture can be a little picture
  (a window, a control panel, a face).

---

## 10. Python reference

Everything below is available in `main.py` without importing anything. PYX uses **pocketpy**, a small
version of Python 3. Normal Python works (functions, classes, lists, dicts, f-strings, `import math`,
`import random`), but you can't install packages with pip.

### Game loop

| Function | Called |
|---|---|
| `_init()` | once, when the game starts (and on every restart) |
| `_update()` | every frame (60 per second), before drawing |
| `_draw()` | every frame, after `_update()` |
| `_quit()` | once, when the game is left: stopped, restarted, switched away from, or PYX closing (a good place to save) |

### Input

| Function | Returns |
|---|---|
| `btn(i)` | `True` while button `i` is held |
| `btnp(i)` | `True` only on the frame button `i` was pressed |

| `i` | Keyboard | Gamepad |
|---|---|---|
| 0 | ← or A | D-pad left |
| 1 | → or D | D-pad right |
| 2 | ↑ or W | D-pad up |
| 3 | ↓ or S | D-pad down |
| 4 | Z, J or Space | bottom face button (A / ✕) |
| 5 | X or K | right face button (B / ◯) |

For games that need more keys than the 6 buttons:

| Function | Returns |
|---|---|
| `key(name)` | `True` while that key is held |
| `keyp(name)` | `True` on the frame it was pressed, and again as it auto-repeats while held (like typing) |
| `key_chars()` | the text typed this frame, for name entry or an in-game terminal |

`name` is a letter (`"e"`), a digit (`"3"`), `"shift"`, `"ctrl"`, `"alt"`, `"space"`, `"enter"`, `"tab"`,
`"backspace"`, `"delete"`, `"escape"`, the arrows `"left"` `"right"` `"up"` `"down"`, `"home"` or `"end"`.
Esc is the game's to use (closing a menu, say); quitting is **Ctrl+Q**, which games never see.

### Mouse

| Function | Returns / does |
|---|---|
| `mouse_x()`, `mouse_y()` | where the cursor is, in screen pixels (320×240) |
| `mouse_btn(i=0)` | `True` while a button is held: 0 = left, 1 = right, 2 = middle |
| `mouse_btnp(i=0)` | `True` only on the frame that button was pressed |
| `mouse_wheel()` | how far the wheel turned this frame (up is positive) |
| `mouse_lock(on=True)` | hides the cursor and keeps it in the window, for mouse-look. `mouse_lock(False)` gives it back. |
| `mouse_locked()` | `True` while the mouse is locked |
| `mouse_dx()`, `mouse_dy()` | how far the mouse moved this frame, in screen pixels (only while locked) |

A good habit is to lock on a click, so the player chooses when the game grabs the mouse:

```python
if mouse_btnp(0) and not mouse_locked():
    mouse_lock()
yaw -= mouse_dx() * 0.3   # degrees per pixel
```

The lock is dropped whenever the game stops or restarts, and Esc always gets the cursor back (the game still sees the key).

### Time and random

| Function | Returns |
|---|---|
| `t()` | seconds since PYX started |
| `dt()` | seconds since the last frame (about 0.0167). Multiply speeds by it for smooth movement. |
| `rnd(n=1)` | a random float from 0 up to (not including) `n` |

### Scene settings (call in `_draw`)

| Function | Does |
|---|---|
| `cls(color=0)` | background color |
| `cam(x, y, z, tx=0, ty=0, tz=0, fov=60, roll=0)` | camera at `(x,y,z)` looking at `(tx,ty,tz)`; `fov` = zoom in degrees; `roll` tips the view sideways (degrees), e.g. leaning into a wall run |
| `fog(color, near=10, far=40)` | fog starts at `near` and is solid at `far` (match `color` to `cls` for a PSX look) |
| `unlit(on=True)` | shapes drawn after it (until `unlit(False)` or the end of the frame) ignore the light and show at full brightness: lamps, neon, glowing windows at night |
| `sky(top, horizon, glow=0, sun=0, sun_yaw=0, sun_h=5, sun_r=0)` | a gradient sky for this frame, from `top` overhead down to `horizon` (give `fog()` the same colour), warmed toward `glow` on the sun's side. `sun_r` > 0 draws a sun disc that size (degrees) at `sun_yaw` (0 = -Z, 90 = +X), `sun_h` degrees above the horizon. Call it every frame, like `cls()` |
| `psx(warp=1, wobble=1)` | how PSX it looks: `warp=0` stops textures bending as you turn (perspective-correct), `wobble=0` stops vertices snapping to the pixel grid. Set once, in `_init` |
| `light(dx, dy, dz, ambient=0.35)` | sun direction (e.g. `-0.4, -1, -0.3` = from above) and how bright shadows are (0 to 1) |

### 3D shapes

| Function | Notes |
|---|---|
| `cube(x, y, z, sx=1, sy=1, sz=1, color=0xffffff, rx=0, ry=0, rz=0, tex=False)` | centered on `(x,y,z)`; size `sx,sy,sz`; rotations in degrees |
| `sphere(x, y, z, r=0.5, color=0xffffff, tex=False)` | centered |
| `cyl(x, y, z, r=0.5, h=1, color=0xffffff, tex=False)` | **base** at `y`, height `h` |
| `shape(kind, x, y, z, sx=1, sy=1, sz=1, color=0xffffff, rx=0, ry=0, rz=0, tex=False)` | one MODEL-tab shape on its own (`"box"`, `"wedge"`, `"cyl"`, `"cone"`, `"pyr"`, `"ball"`, `"tube"`, `"orb"`), centered, sized `sx, sy, sz` and turned like a model part. `shape("orb", 0, 1.7, 0, 0.22, 0.26, 0.24)` is a smooth egg-shaped head. |
| `tube(x1, y1, z1, x2, y2, z2, r=0.1, color=0xffffff, tex=False, ux=0, uy=1, uz=0)` | a smooth round tube from one point to another: arms, legs, ropes, pipes, in any direction. Its texture runs along it (left edge at the first point) and wraps around it, with the middle of the texture facing toward `(ux, uy, uz)`. |
| `plane(x, y, z, w=10, d=10, color=0xffffff, tex=True, uv=2)` | flat ground, `w` wide and `d` deep. `tex` can be a texture name. The texture repeats every `uv` units, so set `uv` to `w` to stretch one picture over the whole plane. |
| `model(name, x=0, y=0, z=0, s=1, ry=0, color=0xffffff, anim=None, t=0, layer=None, layer_t=0, pose=None, attach=None)` | a model from the MODEL tab; `s` = scale; `color` tints it. `layer`, `pose` and `attach` are covered in [Animation](#7-animation). Also accepts a file path like `"ship.obj"` (.obj / .gltf / .iqm in the disc folder). |
| `anim_length(model, anim)` | the animation's length in seconds |

`tex=` can be `True` (the built-in checker), `False` (no texture), or a texture name like `tex="brick"`
(from `textures/brick.png`).

### 2D overlay (drawn on top of the 3D scene)

| Function | Notes |
|---|---|
| `rect(x, y, w, h, color=0xffffff)` | filled rectangle in screen pixels (screen is 320×240). Give the color as `0xAARRGGBB` to make it see-through: `0x80000000` is half-dark, good behind menus. |
| `circ(x, y, r, color=0xffffff)` | filled circle, centre and radius in screen pixels (fractions are fine). |
| `line(x1, y1, x2, y2, color=0xffffff, thick=1)` | a line; lines thicker than 2 get round ends, so chained ones make smooth strokes (necks, tails, reeds). |
| `tri(x1, y1, x2, y2, x3, y3, color=0xffffff)` | filled triangle; the corners can be in any order. |
| `text(s, x=0, y=0, color=0xffffff, small=False)` | text in the ProggyClean font: each character is 7 px wide and lines are 13 px tall; `s` can be any value (it's converted with `str()`). `small=True` uses a tiny 3x5 pixel font instead (4 px a character, 6 px lines, capitals only: lower case comes out as capitals), for HUD labels |
| `canvas(name, w, h, color=0xffffff)` | makes a texture called `name` that your game paints while it runs (up to 1024×1024), filled with `color`; calling it again with the same size clears it. Use the name like any texture: `tex="name"` on shapes, or `image("name", ...)` on screen. Canvases are gone when the game restarts. |
| `paint(name, x, y, r=1, color=0)` | paints a round dot of radius `r` (in the canvas's pixels) on a canvas at `x, y`. `r=0.5` at the middle of a pixel (`x + 0.5`) paints just that pixel. `0xAARRGGBB` paints see-through. Good for drawing games, tattoos, graffiti, footprints, maps that fill in. |
| `image(tex, x, y, w=0, h=0, sx=0, sy=0, sw=0, sh=0, color=0xffffff)` | draws a picture from `textures/` (by name, like `"map"`) on screen at `x, y`. On its own it draws the whole picture at its own size; `w, h` stretch it to that size on screen, and `sx, sy, sw, sh` pick just a part of it (in the picture's pixels), which is how you zoom in on a big picture or cut sprites out of a sheet. A negative `sw` or `sh` flips it. `color` tints it, and `0xAARRGGBB` fades it. |

### Map

| Function | Returns / does |
|---|---|
| `map_draw()` | draws all the map's boxes, and sets the sky, fog and sun from the map's world settings. Call `cls()`/`fog()`/`light()` **after** it to override them. |
| `map_things(type=None)` | a list of things, optionally only those of one type |
| `map_thing(key)` | the first thing whose **name** is `key`, or else whose **type** is `key`; `None` if none |
| `map_floor(x, z, y=1000)` | the height of the highest solid floor under `(x, z)` that's no more than a small step above `y`; `None` if there's nothing below |
| `map_blocked(x, y, z, r=0.4, h=1.6)` | `True` if a body of radius `r` and height `h` standing at `(x,y,z)` would hit a solid box. Ledges up to 0.35 high don't block, so you can walk up small steps. |
| `map_boxes()` | every brush as `(x0, y0, z0, x1, y1, z1, solid, tex, index, color)`, for games that do their own collision |
| `map_show(i, on=True)` | shows or hides brush number `i` (its line among the `brush` lines of `map.txt`, counting from 0). A hidden brush isn't drawn and nothing collides with it: not `map_blocked()`, `map_floor()`, `raycast()` or physics bodies. Use it for doors that open, glass that breaks, walls that get knocked through. Every brush is shown again each time the game starts. |
| `cam_thing(thing, fov=60)` | puts the camera at a `camera` thing, looking where it points |

A **thing** has these fields: `.type`, `.name`, `.x`, `.y`, `.z`, `.yaw`, `.pitch`.

### Sound

| Function | Does |
|---|---|
| `sfx(name, vol=1)` | plays a sound from the SOUND tab once |
| `music(name=None, vol=0.6, layer=None)` | loops a sound as music. Give a `layer` number to play several loops together, in step: each new layer joins on the beat, and starting a layer replaces only that layer. `music(None)` stops all music; `music(None, layer=2)` stops one layer |
| `music_vol(vol, layer=0)` | fades a music layer to `vol` (in about 0.12 s): bring drums in when the player moves, out when they stop |
| `music_time()` | seconds since the current music started |
| `stop_sounds()` | stops all sounds and music |

### Particles

| Function | Does |
|---|---|
| `burst(name, x, y, z, s=1, yaw=0)` | plays an effect from the FX tab once; `s` = scale, `yaw` turns effects that aren't aimed straight up |
| `emit(name, x, y, z, s=1, yaw=0)` | keeps an effect going; call it **every frame** (torches, smoke, rain) |
| `clear_fx()` | removes every live particle |

### Saving

A game can keep things between plays. Saves live on your computer in your profile
(`Documents/PYX/profiles/default/saves/<disc>/`), never inside the disc, so they aren't shared with it.

| Function | What it does |
|---|---|
| `save(data, name='game')` | keeps `data`: numbers, strings, `True`/`False`/`None`, and lists, tuples and dicts of them (dict keys can be numbers or tuples too). Returns `True` if it was written. The old save is only replaced once the new one is complete. |
| `load(name='game')` | what `save()` kept under that name, or `None` if there's nothing (or it can't be read) |
| `save_exists(name='game')` | `True` if there's a save by that name |
| `save_delete(name='game')` | removes it (and a `ground_save()` of the same name) |

Names are letters, digits, `_` and `-`. A typical game saves every minute or so and in `_quit()`, and shows
CONTINUE / NEW GAME at the start when `save_exists()`.

```python
def _quit():
    save({"x": x, "z": z, "money": money, "items": items})

def _init():
    global x, z, money, items
    d = load()
    if d:
        x, z, money, items = d["x"], d["z"], d["money"], d["items"]
```

### Ground (digging and dirt piles)

A big diggable heightfield: solid earth with loose dirt on top. Loose dirt slides until no slope is steeper
than its angle of repose, so dumped dirt makes real cones and slumps into holes; solid earth stays where it
is. It settles by itself every frame. One ground per game.

| Function | What it does |
|---|---|
| `ground(w, d, cell=0.25, x=0, z=0, h=0, floor=-30, angle=34)` | makes a `w` x `d` cell ground, `cell` metres each, its corner at (`x`, `z`), flat at height `h`. Nothing digs below `floor`; `angle` is the loose dirt's slope in degrees |
| `ground_colors(top, loose)` | colour of untouched ground (grass) and of loose dirt |
| `ground_layer(depth, color)` | solid earth from `depth` m below the surface down is this colour (call it for each band) |
| `ground_draw(tex=False)` | draws it (`tex` multiplies over the colours, e.g. a speckle texture) |
| `ground_h(x, z)` | the surface height there |
| `ground_solid(x, z)`, `ground_loose(x, z)` | that spot's solid earth height, and the loose dirt depth on it |
| `ground_dig(x, y, z, r=0.3, vol=0.05)` | scoops up to `vol` m³ from a ball of radius `r`, loose dirt first. Returns `(solid, loose)` m³ taken |
| `ground_dump(x, z, vol, r=0.3)` | drops `vol` m³ of loose dirt in a heap of radius `r` |
| `ground_settle(steps=8)` | lets it slide some more right now; returns how many cells moved |
| `ground_ray(x, y, z, dx, dy, dz, dist=50)` | where a ray first meets the ground, `(x, y, z)`, or `None` |
| `ground_pile(min=0.1)` | the biggest mound above the original surface: `(height, x, z, width, volume)` |
| `ground_hole()` | `(deepest, volume dug)` below the original surface |
| `ground_slides()` | where dirt slid since last asked: a list of `(x, y, z, dx, dz, amount)`, handy for drawing crumbs |
| `ground_save(name='game')`, `ground_load(name='game')` | write / read the whole ground alongside your saves; `True` if it worked |

### Printing

`print(...)` writes to the terminal (only visible if you started PYX from a terminal). To see values while
playing, draw them with `text()`.

---

## 11. Recipes

### Walking with collision, gravity and jumping

```python
def _init():
    global px, py, pz, vy
    s = map_thing("player_start")
    px, py, pz, vy = s.x, s.y, s.z, 0.0

def _update():
    global px, py, pz, vy
    spd = 6 * dt()
    mx = (1 if btn(1) else 0) - (1 if btn(0) else 0)
    mz = (1 if btn(3) else 0) - (1 if btn(2) else 0)
    # move one axis at a time so you slide along walls
    if not map_blocked(px + mx * spd, py, pz): px += mx * spd
    if not map_blocked(px, py, pz + mz * spd): pz += mz * spd

    ground = map_floor(px, pz, py)
    if ground is None: ground = -50          # nothing below: fall
    if btnp(4) and py <= ground + 0.01:
        vy = 7                               # jump
    vy -= 20 * dt()                          # gravity
    py += vy * dt()
    if py <= ground:
        py, vy = ground, 0
```

### A camera that follows the player

```python
cam(px, py + 4, pz + 6, px, py + 0.5, pz)   # behind and above, looking at the player
```

### Facing the direction you move

```python
import math
if mx != 0 or mz != 0:
    face = math.degrees(math.atan2(mx, -mz))   # 0 = forward, 90 = right
model("player", px, py, pz, ry=face)
```

### Collecting things

```python
def _init():
    global coins, got
    coins = [[c.x, c.y, c.z, True] for c in map_things("coin")]
    got = 0

def _update():
    global got
    for c in coins:
        if c[3] and (c[0] - px) ** 2 + (c[2] - pz) ** 2 < 1:
            c[3] = False
            got += 1

def _draw():
    for c in coins:
        if c[3]:
            cube(c[0], c[1] + 0.6, c[2], 0.5, 0.5, 0.1, 0xffd040, ry=t() * 180)
    text("COINS " + str(got), 8, 6, 0xffd040)
```

### Switching to a camera placed in the map

```python
if overview:
    cam_thing(map_thing("overview"))
```

### A simple HUD box

```python
rect(4, 4, 80, 14, 0x000000)
text("SCORE " + str(score), 8, 6, 0xffffff)
```

---

## 12. Discs and files

A **disc** is a folder that holds one game:

```
demo/
├── main.py          your code            (CODE tab)
├── map.txt          the level            (MAP tab)
├── models/
│   ├── player.txt   a model + its animations   (MODEL tab)
│   └── tree.txt
├── sounds/
│   ├── coin.txt     sound effects and music    (SOUND tab)
│   └── theme.txt
├── particles/
│   └── dust.txt     particle effects           (FX tab)
└── textures/
    ├── brick.png    textures for boxes and parts
    └── grass.png
```

- All the files are plain text (except textures), so you can open them in any text editor, copy them
  between discs, or send them to a friend.
- To copy a model into another disc, copy its `models/<name>.txt` and any textures it uses.
- **The disc case:** press **F9** or click **DISCS** to open a CD wallet with all your games, four to a spread (two per page).
  Flip pages by dragging, scrolling, or with **←/→**; **↑/↓** pick the top or bottom disc; **Space** (or a click) takes a disc out, then **Space** plays it, **E** opens it
  in the editor, **M** moves it and **Esc** puts it back. A gamepad works too. Playing a disc shows the
  PYX boot screen first (any button skips it, **Esc** goes back). Quitting a game started this way (**Ctrl+Q**, **YES**) returns to the case.
  Each disc's title is the first line of `main.py` if that's a short comment (24 characters or fewer), else the folder
  name. To make your own label, paint a texture named `disc` (save it before opening the case).
- **Putting discs in your own order:** take a disc out and choose **MOVE** (or press **M**). It hovers over the pockets;
  move it with the arrow keys, **Page Up/Down**, the wheel or by pointing, and the other discs shift along to make room
  (the order runs top left, bottom left, top right, bottom right, then on to the next pages). **Space**, **Enter** or a
  click puts it there; **Esc** puts everything back. The order is saved in your profile,
  `Documents/PYX/profiles/default/discs.txt`, on your computer only: it isn't part of any disc or the project. New
  discs go after the ones you've placed, in A–Z order.
- **Switching discs:** click **DRIVE** at the bottom of the sidebar (or press **Cmd+O**) to see every disc
  in the same `discs` folder and open one. Your current work is saved first.
- **Exporting a disc:** open the disc menu and click **EXPORT**. The whole disc (code, map, models,
  sounds, textures) is packed into one `<name>.pyxdisc` file on your **Desktop**, and Finder / Explorer
  opens to show it. Send that one file to anyone with PYX.
- **Importing a disc:** **drag a `.pyxdisc` file onto the PYX window** (while in the editor). It's unpacked
  into your discs folder and opened. If you already have a disc with that name, the new one is called
  `name-2` and nothing is overwritten. Imports can only create files inside the discs folder.
- **Older versions** called discs "carts". Old `.pyxcart` files still import. On a Mac, `Documents/PYX/carts` is renamed
  to `discs` by itself; on Windows, copy your games from the old `carts` folder into `discs`.
- **Making a new game:** copy a disc folder (e.g. `baseball`) inside the `discs` folder, rename it, and open it
  from the disc menu.
- **Included discs:** `baseball` (a Home Run Derby: Space to swing) and many more.
  `baseball/main.py` is a good example of a complete game: states, timing, physics, cameras, animation and sound.

---

## 13. Sharing PYX

From the project folder on a Mac:

```
tools/package.sh
```

This builds two zips in `dist/`:

| File | Contains |
|---|---|
| `PYX-mac.zip` | `PYX.app` (Apple Silicon + Intel Macs) and this guide |
| `PYX-windows.zip` | `PYX/PYX.exe`, the discs and this guide |

For your **own** Mac, run `tools/dev-app.sh` instead. It builds `build-mac/PYX.app`, which opens the
project's `discs/` folder directly (handy to keep in the Dock). Quit PYX before rebuilding it.

Building the Windows version needs the MinGW compiler (`brew install mingw-w64`). Nothing needs to be
installed to **run** PYX on either platform.

---

## 14. Troubleshooting

| Problem | Fix |
|---|---|
| The game jumped back to the code with a red line | That's a Python error. Read the message at the bottom, fix the line, press **Cmd+R**. |
| `no model named 'x'` | The name in `model("x", ...)` must match a model in the MODEL tab exactly (case matters). |
| `model 'x' has no animation 'y'` | Check the animation name in ANIMATE mode. |
| `no sound named 'x'` | The name in `sfx("x")` / `music("x")` must match a sound in the SOUND tab exactly. |
| I can't hear anything | Check your computer's volume, the sound's **VOL**, and that its notes aren't all very low or very high. In the editor, press **Space** to play. |
| `'NoneType' object has no attribute 'x'` | `map_thing(...)` found nothing. Check the thing's type/name in the map. |
| My variable resets every frame | Declare it with `global` inside the function that changes it, and give it a starting value in `_init()`. |
| I fall through the floor | Make sure the floor box has **SOLID** on, and that you use `map_floor()` for landing. |
| My model is facing backwards | Models should face the green arrow (−Z) in the model editor. Rotate the parts, or add 180 to `ry=`. |
| Nothing shows up / everything is dark | Check `cam()` is looking at your scene, and `fog()` isn't too close. |
| Mac says the app "can't be opened" | Right-click **PYX.app**, choose **Open**, then **Open** again. |
| Windows says "Windows protected your PC" | Click **More info**, then **Run anyway**. |

---

## 15. Particle effects

The **FX** tab (**Cmd+6**) makes particle effects: sparks, dust, fire, smoke, explosions, snow.
Pick a **START FROM** preset, then drag (or scroll on) the numbers while the preview plays.

| Setting | What it does |
|---|---|
| **COUNT** / **RATE** | particles per `burst()` / particles per second with `emit()` |
| **LIFE**, **VARY** | seconds each one lasts; how random life, speed and size are (0 to 1) |
| **SPEED**, **CONE**, **AIM** | how fast, how wide a spray (180 = every direction), and which way (90 up, 0 forward, -90 down) |
| **DRAG**, **GRAV** | slows them down; pulls them down (negative floats up) |
| **AREA**, **SPIN** | radius of the circle they start in; turning speed in degrees per second |
| **HIT** + number | land on the map's solid floors, and how bouncy they are (0 to 1) |
| **SIZE**, **TO** | size at the start and at the end |
| shape button | square, round, spark (a streak along its path), cube |
| **GLOW**, **FADE** | adds light like fire and magic; dissolves near the end |
| **COLOR** | click the start, middle or end color, then pick a swatch or set R G B |
| **TEX** | draw a texture from the PAINT tab on each particle |

**BURST / STREAM** (or **E**) switches the preview between `burst()` and `emit()`. **Space** plays it again,
drag orbits, wheel zooms, **Cmd+Z** undoes. Effects are saved as `particles/<name>.txt`.

```python
burst("coin", c.x, c.y, c.z)        # once, e.g. on a pickup
emit("fire", torch.x, torch.y, torch.z)   # every frame, in _update()
```

Particles move and draw by themselves. At most 1024 are alive at once; extra ones are skipped.
HIT only lands on map floors, not on shapes your code draws.

---

## 16. Physics

Bodies fall, tumble, bounce, stack and push each other, and they hit the map's solid boxes.

### Without code

In the **MAP** tab, select a brush and turn on **PHYSICS**. In the game it becomes a loose object
(set its **MASS**; a 1x1x1 crate starts at 1). `map_draw()` draws it wherever it ends up.
`map_floor()` and `map_blocked()` ignore physics objects, so use a `char_body` for a player that should
push and stand on them.

### Making bodies

| Function | Makes |
|---|---|
| `box_body(x, y, z, sx=1, sy=1, sz=1, mass=1, color=0xffffff, tex=None, model=None, bounce=0.2, friction=0.6)` | a box, centered on `(x,y,z)` |
| `ball_body(x, y, z, r=0.5, mass=1, color=0xffffff, tex=None, model=None, bounce=0.5, friction=0.6)` | a ball |
| `char_body(x, y, z, r=0.4, h=1.6, mass=1, color=0xffffff, model=None)` | an upright character; `(x,y,z)` is its **feet** |
| `draw_bodies()` | draws boxes and balls; characters only if they have a `model` (otherwise draw your own at `b.x, b.y, b.z`) |
| `bodies()` / `map_bodies()` | all bodies / only the map's PHYSICS brushes |
| `clear_bodies()` | removes all bodies and puts the PHYSICS brushes back; call it in `_init()` if you restart your game that way |

`mass=0` makes a body that never falls or gets pushed: a wall, or a moving platform (use `follow`).
`model="crate"` draws a MODEL tab model instead of a plain shape. At most 512 bodies.

### Using a body

| | |
|---|---|
| `b.x b.y b.z` | position; setting it teleports |
| `b.vx b.vy b.vz` | velocity |
| `b.wx b.wy b.wz` | spin, degrees per second |
| `b.yaw`, `b.up` | which way it faces; its up direction `(x, y, z)` |
| `b.bounce`, `b.friction`, `b.mass` | bounce 0 to 1; mass can't be changed |
| `b.on_ground`, `b.asleep`, `b.alive` | standing on something / at rest / not removed |
| `b.hits` | new impacts since last frame: a list of `(other, speed)`, where `other` is a body or `None` for the map |
| `b.push(x, y, z, at=None)` | a shove; heavier bodies move less. `at=(x,y,z)` pushes on one spot, so it spins |
| `b.move(x, y, z)` / `b.follow(x, y, z)` | jump there / glide there this frame, pushing things (call every frame) |
| `b.stop()`, `b.color(c)`, `b.draw()`, `b.remove()` | |

You can also store your own values on a body: `b.health = 3`.

A ragdoll `r` has `r.x r.y r.z` (its root group's box), `r.asleep`, `r.alive`, `r.bodies`, `r.push(x, y, z, at=None)`
(on the part nearest `at`), `r.draw(color=0xffffff)` (call it every frame, like `model()`) and `r.remove()`.

```python
# a character dies: it goes limp from its current pose, knocked back the way the shot went
r = ragdoll("guard", g.x, g.y, g.z, ry=g.yaw, anim="walk", t=g.walk_t, stiff=["shin_l", "shin_r"])
r.push(dx * 40, 10, dz * 40, at=(g.x, g.y + 1.2, g.z))
```

### The world

| Function | Does |
|---|---|
| `gravity(g=20)` | how strongly things fall |
| `explode(x, y, z, radius=5, power=10)` | throws bodies outward |
| `joint(a, b, x, y, z)` / `unjoint(j)` | pins two bodies together at a point (`b=None` pins to the world): chains, doors, pendulums |
| `ragdoll(model, x, y, z, s=1, ry=0, anim=None, t=0, mass=70, vx=0, vy=0, vz=0, stiff=None)` | turns a MODEL tab model, posed like `model()` would draw it, into a limp body: one box per group, pinned to its parent at the pivot (hands and other small groups ride on their parent). `stiff=["shin_l", ...]` names groups that stay rigid on their parent, so knees and elbows don't fold. Its boxes don't collide with each other |
| `ragdoll_of(body)` | the ragdoll a body (from a `raycast`, say) belongs to, or `0` |
| `raycast(x, y, z, dx, dy, dz, dist=100, skip=None)` | the first thing a line hits, or `None`. Has `.body` (`None` = map) `.x .y .z .dist` and the surface direction `.nx .ny .nz` |

```python
def _init():
    global me
    clear_bodies()
    me = char_body(0, 0, 0)

def _update():
    me.vx = ((1 if btn(1) else 0) - (1 if btn(0) else 0)) * 6
    me.vz = ((1 if btn(3) else 0) - (1 if btn(2) else 0)) * 6
    if btnp(4) and me.on_ground:
        me.vy = 8

def _draw():
    map_draw()
    cam(me.x, me.y + 5, me.z + 8, me.x, me.y, me.z)
    draw_bodies()
    cyl(me.x, me.y, me.z, 0.4, 1.6, 0x40a0ff)
```
