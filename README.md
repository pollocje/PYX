<p align="center">
  <img src="docs/images/logo.png" width="160" alt="PYX logo: a CD with a pixel pupil">
</p>
<h1 align="center">PYX</h1>
<p align="center"><b>A tiny PSX-style 3D fantasy console.</b><br>
Make low-poly 3D games in Python, with every tool built in.</p>
<p align="center"><a href="docs/GUIDE.md">User Guide</a> · <a href="#build--run">Build &amp; run</a> · <a href="#python-api">Python API</a></p>

<p align="center"><img src="docs/images/tiltlift.png" width="49%" alt="Tilt Lift: a ball on a steel bar below numbered holes"> <img src="docs/images/huntnpeck.png" width="49%" alt="Hunt n Peck: a frog on a retro keyboard in front of a CRT"></p>

## What is it?

PYX is a small game engine inspired by [PICO-8](https://www.lexaloffle.com/pico-8.php), but in 3D and with the look of
the original PlayStation era: 320x240, wobbling vertices, warped textures, dithering and fog. The code editor, map editor,
model editor, animator, sound editor, texture painter and particle editor all live in one small program.
Games are called **discs**: plain folders you can share as a single `.pyxdisc` file.

The games above come with it, **Tilt Lift** (two levers, one ball, twelve holes) and **Hunt n Peck** (a frog pecking out words on a giant keyboard), along with 50+ more in `discs/` (see [The discs](#the-discs)).

## What can it do?

| | |
|---|---|
| **PSX rendering** | vertex snapping, affine textures, gouraud lighting, fog, 15-bit dithered color |
| **Python scripting** | `_init`, `_update`, `_draw`, with hot reload; errors jump to the failing line |
| **Physics** | rigid boxes, balls and characters, joints, raycasts, explosions |
| **Animation** | keyframed low-poly models made from simple shapes |
| **Sound** | a synth and piano roll for effects and music |
| **Particles** | adjustable effects with presets and a live preview |
| **Input** | keyboard and gamepad |
| **Sharing** | export or drag in a `.pyxdisc`; builds for Mac and Windows |

A whole program:

```python
def _draw():
    cls(0x1c2238)
    cam(0, 3, 6)
    plane(0, 0, 0, 12, 12, 0x3a8f5a)
    cube(0, 1, 0, color=0xe2463a, ry=t() * 60)
    text("HELLO PYX", 8, 8, 0xffffff)
```

## The disc case

Your games live in a zip-up CD wallet that holds four discs to a spread, two on each page. Flip through the
pages, pull one out and play it, or switch to **LIST VIEW** for an A to Z list you can search. A disc's label is
made from its textures, or paint your own.

<p align="center"><img src="docs/images/disc-case.png" width="49%" alt="The CD wallet open, four discs in a 2x2 spread"> <img src="docs/images/disc.png" width="49%" alt="A disc taken out of its sleeve, with PLAY, EDIT, MOVE and PUT BACK"></p>
<p align="center"><img src="docs/images/splash.gif" width="49%" alt="The notilt studios intro that plays when PYX opens"> <img src="docs/images/boot.gif" width="49%" alt="The boot screen: a spinning disc becomes an eye, blinks, and PYX appears"></p>
<p align="center">The <b>notilt</b> studio intro when PYX opens, and the boot screen when a disc goes in.</p>

## The discs

Every game here was made in PYX, and every one opens in the editors, so you can read and change how it works.

| | |
|---|---|
| **Loon Game**: steer a floppy loon with the mouse, dive for fish, number go up. Buy upgrades, call other loons<br><img src="docs/images/loongame.png" alt="Loon Game title screen: a loon on a lake"> | **Only Growth**: a first-person heist shooter. Pick a contract, a loadout, and crash the penthouse party in a tower built on what's left of Honest Ed's<br><img src="docs/images/onlygrowth.png" alt="Only Growth: a dark tower over the city"> |
| **Make Pile**: dig up your plot, sell ore and gems, buy bigger tools, build the biggest dirt pile<br><img src="docs/images/makepile.png" alt="Make Pile: a shovel in a grassy yard"> | **Gridlock** by Dingle: run a downtown grid of traffic lights before the cars back up<br><img src="docs/images/gridlock.png" alt="Gridlock: a city grid of intersections from above"> |
| **Outbreak**: zombie survival on real streets around Bloor & Kipling, Etobicoke<br><img src="docs/images/outbreak.png" alt="Outbreak: a survivor with a bat on Kipling Ave"> | **Fresh Ink**: run a tattoo parlor, trace stencils onto 3D skin, grow the shop<br><img src="docs/images/freshink.png" alt="Fresh Ink: the tattoo parlor"> |
| **Kerrysim**: a telekinetic prom-night sandbox<br><img src="docs/images/kerrysim.png" alt="Kerrysim: the prom stage"> | **Operator**: guide runners through a city of falling green code to a ringing phone<br><img src="docs/images/operator.png" alt="Operator: falling green code"> |

Make Pile, Only Growth, Outbreak and Loon Game save your progress between plays.

**More discs**: Prawn Punch (mantis shrimp boxing) · Shadow.sh (stealth hacking roguelike) ·
Cheat (copy answers without getting caught) · Get Fryin (line cook) ·
Man Fisher (you're the fish) · Kangamilk Delivery (lunar kangaroo milk run) · Octocentre (8 ears, 1 arm, a call centre) ·
Beard Trimmer · Lobes · Tangled · Watch-ing · Spork · Spot the Odd One ·
Glorp Flush · Puck Defense · Package Man · Neighbor Sucks · Hole Punch Hero · Hang the Painting · Attic Path ·
King of the Block · Easy Ladder · and quick games: Airplane, Bench, Blow It, Bottom Feeder, Candle Race,
Claw Machine, Clothes Ninja, Coaster, Eggs, Elephant, Foreign Flush, Itch, Kicking the Ball, Kite, Laundry,
Lineup, Mechanic, Pop, Roid Rage, Rorschach, Shoe, Vorx Bee, Zipper.

## The editors

| | |
|---|---|
| **Code**: a full Python editor<br><img src="docs/images/code.png" alt="Code editor"> | **Map**: build levels from brushes, then fly around in 3D<br><img src="docs/images/map.png" alt="Map editor"> |
| **Model**: low-poly models from simple parts, with animation<br><img src="docs/images/model.png" alt="Model editor"> | **Sound**: piano roll and synth<br><img src="docs/images/sound.png" alt="Sound editor"> |
| **Paint**: pixel-art textures with a live 3D preview<br><img src="docs/images/paint.png" alt="Texture painter"> | **FX**: adjustable particle effects<br><img src="docs/images/fx.png" alt="Particle editor"> |

## Build & run

    cmake -S . -B build && cmake --build build -j
    ./build/pyx discs/baseball

raylib is downloaded and built into PYX on the first build, so nothing needs to be installed to run it.

## Shortcuts

PYX opens in the editor. `--run` starts the game directly.

**Editor** (Cmd or Ctrl): `R` save + run · `S` save all · `1-6` switch tab (Code / Map / Model / Sound / Paint / FX) · `O` open another disc
**Code**: `Z` undo · `Shift+Z`/`Y` redo · `C X V` clipboard · `A` select all · `/` toggle comment ·
`Tab`/`Shift+Tab` indent · `Alt+←→` word jump · `Cmd+←→↑↓` line/file ends · double-click selects a word
**Game**: `Ctrl+Q` quit (asks first) · `Cmd+R` restart. Errors jump to the failing line.
`F11` fullscreen anywhere. `F10` (or **RES** in the sidebar) switches the editor between 480x360 and 1280x960 (with a bigger window). `F9` (or **DISCS**) opens the disc case: pick a disc by flipping through a CD wallet. Editing `main.py` in an external editor also works (hot reload).

## Sharing discs

Disc menu (`Cmd+O`) → **EXPORT** writes `<disc>.pyxdisc` (one file, everything in the disc) to the Desktop.
Drag a `.pyxdisc` onto the PYX window to import it (never overwrites; paths are checked to stay inside the
discs folder). Older `.pyxcart` files still import. Format: `src/discfile.cpp`.

## Sharing (Mac + Windows)

    tools/package.sh          # both; or: tools/package.sh mac / windows

- `dist/PYX-mac.zip`: `PYX.app` for Apple Silicon and Intel Macs. On first launch it copies the
  example discs to `~/Documents/PYX/discs` and edits them there.
- `dist/PYX-windows.zip`: a `PYX` folder with `PYX.exe` and `discs/` (edited in place).
  Cross-compiled on the Mac; needs `brew install mingw-w64`.

Both are unsigned, so the first launch needs one extra click:
- **Mac**: right-click PYX.app, choose Open, then Open again (or System Settings > Privacy & Security > Open Anyway).
- **Windows**: on the "Windows protected your PC" screen click More info, then Run anyway.

The Windows build hasn't been tested on a real PC yet.

## Your own Mac app (for the Dock)

    tools/dev-app.sh

Builds `build-mac/PYX.app`, which always opens this project's `discs/` folder, so whatever you edit in it
is the project itself. Re-run after engine changes (quit PYX first). Keep this one in your Dock.

## Python API

A disc is a folder with a `main.py`. Define any of `_init()`, `_update()`, `_draw()`.
Everything below is available without importing. Colors are hex ints (`0xff8800`).

| Function | |
|---|---|
| `cls(color)` | background color |
| `cam(x,y,z, tx=0,ty=0,tz=0, fov=60)` | camera position / look-at target |
| `fog(color, near=10, far=40)` | distance fog |
| `psx(warp=1, wobble=1)` | how PSX it looks: `warp=0` stops textures bending as you turn (perspective-correct), `wobble=0` stops vertices snapping to the pixel grid. Set once, in `_init` |
| `light(dx,dy,dz, ambient=0.35)` | directional light |
| `cube(x,y,z, sx=1,sy=1,sz=1, color, rx=0,ry=0,rz=0, tex=False)` | box (rotations in degrees) |
| `sphere(x,y,z, r=0.5, color, tex=False)` | sphere |
| `cyl(x,y,z, r=0.5, h=1, color, tex=False)` | cylinder (base at y) |
| `plane(x,y,z, w=10, d=10, color, tex=True)` | flat ground |
| `model(name, x,y,z, s=1, ry=0, color, anim=None, t=0)` | a model from the MODEL tab (`models/<name>.txt`), posed at time `t` of animation `anim`; or an .obj/.gltf file path |
| `anim_length(model, anim)` | length in seconds (for one-shot animations) |
| `sfx(name, vol=1)` / `music(name=None, vol=0.6)` / `stop_sounds()` | play a sound from the SOUND tab once / loop it as music / stop everything |
| `burst(name, x,y,z, s=1, yaw=0)` / `emit(...)` / `clear_fx()` | particle effect from the FX tab once / continuously (call every frame) / remove all |
| `box_body(...)` / `ball_body(...)` / `char_body(...)` / `draw_bodies()` | physics bodies (also `joint`, `explode`, `raycast`, `gravity`) |
| `rect(x,y,w,h, color)` / `text(s, x,y, color)` | 2D overlay (320x240) |
| `circ(x,y,r, color)` / `line(x1,y1,x2,y2, color, thick=1)` / `tri(...)` | more 2D shapes |
| `crisp_text(s, x,y, color, size=8, center=False)` / `image(tex, x,y, ...)` | sharp text at any size / a picture from `textures/` |
| `shape(kind, x,y,z, ...)` / `tube(x1,y1,z1, x2,y2,z2, r=0.1)` | a single model-part shape / a round tube between two points |
| `save(data, name="game")` / `load(name="game")` | keep progress between plays (`load` gives `None` if nothing is saved). Define `_quit()` to save when the game is left |
| `mouse_x()` / `mouse_y()` / `mouse_btn(i)` / `mouse_btnp(i)` / `mouse_lock()` | mouse position and buttons; lock it for mouse-look (`mouse_dx()`, `mouse_dy()`) |
| `ground(w, d, ...)` / `ground_dig(...)` / `ground_dump(...)` | diggable, sliding dirt terrain (Make Pile uses it) |
| `canvas(name, w, h)` / `paint(name, x, y, r, color)` | a texture your game paints while it runs |
| `btn(i)` / `btnp(i)` | held / just pressed: 0← 1→ 2↑ 3↓ 4=Z 5=X (also WASD/JK, gamepad) |
| `key_chars()` | text typed this frame (ASCII), for an in-game keyboard (a terminal, a name entry screen) |
| `key(name)` / `keyp(name)` | held / just pressed (auto-repeats) for `enter return backspace delete tab space left right up down home end` |
| `t()` / `dt()` / `rnd(n)` | time, frame delta, random float |
| `map_draw()` | draw the disc's map (also applies its sky/fog/sun) |
| `map_things(type=None)` / `map_thing(name_or_type)` | things placed in the map: `.type .name .x .y .z .yaw .pitch` |
| `map_floor(x, z, y=1000)` | height of the solid floor under a point (or `None`) |
| `map_blocked(x, y, z, r=0.4, h=1.6)` | would a cylinder here hit a solid brush? |
| `cam_thing(thing, fov=60)` | look through a `camera` thing placed in the map |

That's the short version. Every function, with all its options, is in the [User Guide](docs/GUIDE.md#10-python-reference).

`tex=` takes `True`/`False` or a texture name: `cube(..., tex="brick")` uses `textures/brick.png`.
Directions: forward is **-Z**, right is +X, up is +Y. Yaw 0 faces forward, 90 faces right.
Every `ry=` turns clockwise seen from above, same as a thing's yaw, so `model("x", ..., ry=thing.yaw)` just works.

## Map editor (MAP tab)

The level is saved as `map.txt` in the disc (plain text, safe to hand-edit).

- **Brushes** are boxes: floors, walls, platforms. Each has color, texture (`textures/*.png`), and a SOLID flag.
- **Things** are markers your code interprets: `player_start`, `camera`, `coin`, or any type you invent.

Tools: `V` select · `B` brush (drag a box on the grid) · `T` thing (click to place).
`Tab` top/3D view · `G` grid size · arrows nudge (`Shift+↑↓` up/down) · `Del` delete ·
`Cmd+D` duplicate · `Cmd+Z` undo · `F` focus selection. Top view: wheel zoom, right-drag pan.
3D view: hold right mouse + `WASD`/`QE` to fly, click to select. Number fields: drag sideways or scroll.
Select a `camera` thing and press VIEW to see exactly what it sees.

## Model editor (MODEL tab)

Models are built from parts: `box`, `wedge`, `cyl`, `cone`, `pyr`, `ball`, each with position, size,
rotation, color, and texture. Saved as `models/<name>.txt`. Models face -Z (the green arrow).

Toolbar: `< >` switch model · click the name to rename (Enter) · `NEW` · `GRID`.
Click a part to select, drag to move (`Shift`-drag up/down), drag empty space or right-drag to orbit,
`Shift`+right-drag pan, wheel zoom. `M` mirrored copy · `Cmd+D` copy · `Del` delete · arrows nudge ·
`F` frame · `Cmd+Z` undo. New shapes stack on top of the selected part.

### Animation (ANIMATE mode)

1. In BUILD, select a part and press **NEW GROUP** (pivot starts at the top of the part - a shoulder/hip).
   Use the GROUP `< >` picker to put more parts in the same group.
2. Switch to **ANIMATE**. Pick a group (click a part, or the list). Rename it, adjust its PIVOT,
   and set a PARENT if it should follow another group (arms follow the body).
3. **NEW** makes an animation. Scrub the timeline, then drag the TURN/MOVE values: that creates a
   key at the playhead. PYX blends between keys; looping animations blend from the last key back to the first.
   `Space` play/stop · `←/→` step · `Del` delete key here.

    model("player", x, y, z, ry=face, anim="walk" if moving else "idle", t=t())

For one-shot animations use your own timer: `t=t() - attack_start`, done when it passes `anim_length("player", "attack")`.

To use a model in a level: place things (e.g. type `tree`) in the MAP tab, then in `_draw()`:

    for th in map_things("tree"):
        model("tree", th.x, th.y, th.z, ry=th.yaw)

## Sound editor (SOUND tab)

Piano roll + one synth voice per sound (square/pulse/tri/saw/sine/noise, ADSR, vibrato, brightness).
Saved as `sounds/<name>.txt`. Click to add notes, drag to lengthen/move, right-click delete, `Space` play,
`L` loop. Full details in the [User Guide](docs/GUIDE.md#8-sound-editor).

## Texture painter (PAINT tab)

Pixel editor for `textures/*.png`: pen/erase(transparent)/fill/line/rect/pick, mirror, tile view, 32-color
palette + RGB, live PSX preview. Saving reloads textures everywhere. Details in the
[User Guide](docs/GUIDE.md#9-texture-painter).

## Particle editor (FX tab)

Adjustable effects with presets and a live preview, saved as `particles/<name>.txt`. Details in the
[User Guide](docs/GUIDE.md#15-particle-effects).

## Physics

Rigid-body boxes, balls and characters; or turn on PHYSICS for a brush in the MAP tab. See the
[User Guide](docs/GUIDE.md#16-physics).

## Layout

    src/main.cpp        app shell: sidebar, run/stop, error jump, hot reload
    src/code_editor.*   in-engine Python editor
    src/map.*           map data, file format, brush meshes, collision
    src/map_editor.*    map editor (top + 3D views)
    src/shapes.*        low-poly unit shapes for model parts
    src/model.*         model data + file format
    src/model_editor.*  model editor
    src/widgets.*       shared editor widgets (fields, swatches, pickers)
    src/audio.*         software mixer (raylib audio stream)
    src/sound.*         sound format + synth (renders note patterns to samples)
    src/sound_editor.*  sound editor (piano roll + synth controls)
    src/paint_editor.*  texture painter
    src/particles.*     particle effect format + simulation
    src/fx_editor.*     particle editor
    src/physics.*       rigid-body physics
    src/ground.*        diggable dirt terrain (ground_* API)
    src/highscore.*     high score hub and challenge screens
    src/disc_meta.*     disc.txt metadata and CD labels
    src/profile.*       per-user settings (Documents/PYX/profiles, never committed)
    src/disc_case.*     the CD wallet (disc picker)
    src/boot.*          boot screen and logo
    src/splash.*        studio splash when PYX opens (image: tools/make_splash.py)
    src/discfile.*      .pyxdisc export/import
    src/ui.*            palette, monospace text, pixel scaling
    src/renderer.*      PSX renderer (320x240, vertex snap, affine UVs, dither, fog)
    src/script.*        Python API bindings
    third_party/        pocketpy v2.2.0 (vendored)
    discs/              example games

## Credits

- [raylib](https://www.raylib.com/) (zlib license), [pocketpy](https://github.com/pocketpy/pocketpy) (MIT)
- UI and in-game font: [ProggyClean](https://github.com/bluescan/proggyfonts) by Tristan Grimmer (MIT),
  embedded from `third_party/proggyclean/`. License texts ship in the zips' `licenses/` folder.
