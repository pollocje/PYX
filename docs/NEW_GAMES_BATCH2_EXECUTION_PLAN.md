# PYX 14-Game Batch 2 Execution Plan (Token-Optimized Parallel Subagent Orchestration)

This document is self-contained. When the user says **"run `docs/NEW_GAMES_BATCH2_EXECUTION_PLAN.md`"** (or "run that file"), a single **Coordinator** agent reads **only this file** and dispatches `flash` subagents in **3 parallel waves** (5 + 5 + 4 = 14 games) without any subagent exploring `src/`, `docs/GUIDE.md`, or unrelated discs.

---

## 1. Model, Parallelism & Token-Cost Strategy

- **Coordinator (Parent Agent):** Current model (or any standard model). Reads **only this file**, launches parallel waves via `invoke_subagent`, collects results, and runs one final verification loop.
- **Builder Subagents (14 workers):** **`Model: "flash"`**, **`TypeName: "self"`**, **`Workspace: "inherit"`**.
  - Why `flash`: Each disc is a self-contained 350–700 line Python script (`discs/<slug>/main.py`) + `disc.txt` + 3–5 tiny `sounds/*.txt` files. `flash` is fast, low-cost, and reliable when given the verified API and exact spec below.
  - Avoid `flash_lite` (struggles with 3D projection/camera math, AI, and physics).
  - **Escalation rule:** Only retry an individual failed game on `inherit` or `pro` if `flash` fails verification twice.
  - **Zero file conflicts:** Every subagent writes strictly inside its own `discs/<slug>/` directory, so `Workspace: "inherit"` allows full parallelism with zero merge overhead.

### Token-Reduction Rules (CRITICAL — Include in Every Subagent Prompt)
1. **No codebase exploration:** Subagents must NOT read `src/*`, `docs/GUIDE.md`, `README.md`, or other `discs/*`.
   - *Sole exception:* `lineup` reads **ONLY** `discs/blow-it/main.py` lines `732-909` (`draw_face`) to match its expressive 3D face style.
2. **Inline primitives & procedural `canvas` over heavy assets:** Use `cube`, `sphere`, `cyl`, `plane`, `shape`, `tube`, `rect`, `text`, `crisp_text`, and `canvas`/`paint`+`image` in `main.py` instead of authoring large `map.txt` or `models/*.txt` files.
3. **Minimal sound set:** Create 3–5 tiny `sounds/*.txt` files per game using the 4-line template in Section 2.4. Skip `particles/*.txt` and `textures/*.png`.
4. **One smoke test pass:** Run `PYX.exe` headless screenshot verification once (Section 4) after writing files. Do not read the PNG unless debugging a rendering bug.
5. **Parallel waves:** Run in **3 waves** (Wave 1: 5 games, Wave 2: 5 games, Wave 3: 4 games). Launch all subagents in a wave in a single turn, then stop calling tools and wait for their completion messages before starting the next wave.

---

## 2. Verified PYX Engine Reference (From `src/script.cpp`)

> **Important:** Do NOT use `init()`/`update(dt)`/`draw()` or `pyx.submit_score`. Use the exact globals below (already imported via `from pyx import *`).

### 2.1 Disc Structure & `disc.txt`
- Folder: `discs/<slug>/`
- Line 1 of `main.py`: `# DISPLAY TITLE` (uppercase, <= 24 chars — shown in disc case & hub).
- `discs/<slug>/disc.txt`:
  ```ini
  creator dingle
  highscore true
  challenge_type quick
  ```
  (`challenge_type`: `quick` for <60s games, `endurance` for survival/score games, `simple` for casual/gimmick).

### 2.2 Lifecycle & PocketPy Rules
- `_init()` — called once at start and on restart (`Ctrl+R`).
- `_update()` — called at 60 FPS before `_draw()`. Use `dt()` (clamp `min(dt(), 0.05)`) and `t()` (elapsed seconds).
- `_draw()` — called every frame after `_update()`.
- **PocketPy v2.2.0 notes:** `import math` is preloaded. `math.hypot` may not exist — define `def hypot(a, b): return math.sqrt(a * a + b * b)` if needed. Standard Python 3 classes, lists, dicts, f-strings, `rnd(n=1)` (float `[0, n)`), and `seed_rnd(seed)` work.

### 2.3 Exact `pyx` API Cheat Sheet
- **Screen:** Fixed `320x240` virtual resolution. Colors are `0xRRGGBB` ints (or `0xAARRGGBB` for `rect` alpha, e.g., `0x80000000`).
- **Input:**
  - `btn(i)` / `btnp(i)`: `0`=Left/A, `1`=Right/D, `2`=Up/W, `3`=Down/S, `4`=Z/J/Space, `5`=X/K.
  - `key(name)` / `keyp(name)`: `"a"`..`"z"`, `"0"`..`"9"`, `"space"`, `"enter"`, `"shift"`, `"ctrl"`, `"alt"`, `"left"`, `"right"`, `"up"`, `"down"`, `"escape"`, `"tab"`.
  - `mouse_x()`, `mouse_y()` -> float in `[0..320]`, `[0..240]`.
  - `mouse_btn(i=0)` / `mouse_btnp(i=0)` -> `0`=Left, `1`=Right, `2`=Middle.
  - `mouse_wheel()`, `mouse_lock(on=True)`, `mouse_locked()`, `mouse_dx()`, `mouse_dy()`.
- **3D & Camera (call in `_draw()`):**
  - `cls(color=0)`
  - `cam(x, y, z, tx=0, ty=0, tz=0, fov=60)` (Forward `-Z`, Right `+X`, Up `+Y`, `ry=` rotates clockwise seen from above).
  - `fog(color, near=10, far=40)`
  - `psx(warp=1, wobble=1)` (call in `_init()`; use `psx(0, 0)` for crisp 2D/UI-heavy games or `psx(1, 1)` for retro wobble).
  - `light(dx, dy, dz, ambient=0.35)`
  - `cube(x, y, z, sx=1, sy=1, sz=1, color=0xffffff, rx=0, ry=0, rz=0, tex=False)`
  - `sphere(x, y, z, r=0.5, color=0xffffff, tex=False)`
  - `cyl(x, y, z, r=0.5, h=1, color=0xffffff, tex=False)` (base at `y`, height `h`)
  - `plane(x, y, z, w=10, d=10, color=0xffffff, tex=True, uv=2)`
  - `shape(kind, x, y, z, sx=1, sy=1, sz=1, color=0xffffff, rx=0, ry=0, rz=0, tex=False)`
  - `tube(x1, y1, z1, x2, y2, z2, r=0.1, color=0xffffff, tex=False, ux=0, uy=1, uz=0)` (great for noodles, limbs, tentacles, IV lines, kite string, cactus spines, pipes!)
- **Procedural 2D Canvas & Overlay (drawn after 3D in `_draw()`):**
  - `canvas(name, w, h, color=0xffffff)` — creates/clears an in-memory texture named `name`.
  - `paint(name, x, y, r=1, color=0)` — paints a circle of radius `r` onto canvas `name`.
  - `image(tex, x, y, w=0, h=0, sx=0, sy=0, sw=0, sh=0, color=0xffffff)` — draws a canvas/texture in 2D screen space.
  - `rect(x, y, w, h, color=0xffffff)`
  - `text(s, x=0, y=0, color=0xffffff, small=False)` (`small=False`: ~7×12px; `small=True`: ~4×8px).
  - `crisp_text(s, x=0, y=0, color=0xffffff, size=8, center=False)`
- **Audio:**
  - `sfx(name, vol=1)` — plays `sounds/<name>.txt` once.
  - `music(name=None, vol=0.6)` — loops `sounds/<name>.txt` (`music(None)` stops).
  - `stop_sounds()`
- **High Score Challenge:**
  - `challenge_mode()` -> `bool`
  - `challenge_seed()` -> `int` (call `seed_rnd(challenge_seed())` when `challenge_mode()` is True)
  - `challenge_submit(score, detail='')` -> call **once** when a run ends (guard with `g.submitted`).

### 2.4 Sound File Format (`sounds/<name>.txt`)
```text
pyxsound 1
synth <wave> <vol> <attack> <decay> <sustain> <release> <vib> <bright>
pattern <steps> <bpm>
note <step> <midi_note> <len_steps>
```
Waves: `square`, `pulse`, `tri`, `saw`, `sine`, `noise`.
Example chime:
```text
pyxsound 1
synth pulse 0.25 0.005 0.08 0.3 0.15 0.0 0.8
pattern 8 360
note 0 72 2
note 2 79 4
```
Example buzz/fail:
```text
pyxsound 1
synth saw 0.3 0.005 0.15 0.2 0.2 0.1 0.5
pattern 8 240
note 0 43 4
note 4 38 4
```

### 2.5 Minimal `main.py` Skeleton (Copy & Adapt)
```python
# GAME TITLE
import math

class Obj:
    pass

g = Obj()
g.best = 0

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)

def lerp(a, b, f):
    return a + (b - a) * f

def hypot(a, b):
    return math.sqrt(a * a + b * b)

def ctext(s, y, col, small=False):
    cw = 4 if small else 7
    x = int(160 - len(s) * cw * 0.5)
    text(s, x + 1, y + 1, 0x080a10, small=small)
    text(s, x, y, col, small=small)

def start_run():
    if challenge_mode():
        seed_rnd(challenge_seed())
    g.state = "play"
    g.submitted = False
    g.score = 0
    g.timer = 0.0

def end_run(score, detail):
    g.state = "over"
    g.score = int(score)
    if g.score > g.best:
        g.best = g.score
    if not g.submitted:
        g.submitted = True
        challenge_submit(g.score, detail)

def _init():
    psx(1, 1)
    g.state = "title"
    g.submitted = False

def _update():
    d = min(dt(), 0.05)
    if g.state == "title":
        if btnp(4) or mouse_btnp(0) or keyp("space") or keyp("enter"):
            start_run()
        return
    if g.state == "over":
        if btnp(4) or keyp("r") or keyp("space"):
            start_run()
        return

def _draw():
    cls(0x101420)
```

---

## 3. The 14 Game Specifications & 3-Wave Plan

### Wave 1 (5 Subagents in Parallel)

1. **`noodle-heist`** (`discs/noodle-heist`, `# NOODLE HEIST`, `highscore true`, `challenge_type quick`)
   - **Concept:** You're a masked bank robber breaking into the First National Noodle Bank — a bank that stores the world's best noodles.
   - **Phase 1 — Opening Cinematic (~3s, skippable with Space):** First-person sprint down a grand marble bank lobby past teller windows, velvet ropes, and panicked guards directly up to the massive steel vault door (`"NOODLE RESERVE"`). Camera halts right outside the vault.
   - **Phase 2 — Unlock the Vault:** Interactive combination/dial lock on the giant circular vault door. Rotate the dial (`A`/`D` or mouse drag/wheel) to hit 3 secret sweet-spot notches (audio click + dial tremble/glow as you approach each number; press `Space`/Click to lock each tumbler in). Faster unlock = more time left before SWAT arrives!
   - **Phase 3 — Vault Opens & Noodle Feast:** Heavy steel vault door swings open revealing golden glowing racks of steaming noodle bowls, mountains of ramen/spaghetti, and chopsticks! Red alarm lights flash as a countdown timer ticks down (~15–20s).
     - Rapidly grab/slurp noodles (`Click` bowls / hold `Space` or alternate `A`/`D` to shovel & slurp long yellow `tube` noodle strands directly into the bottom-of-screen robber mouth!).
     - Different noodle types (golden ramen, mega udon, spicy chili noodles) give bonus points; eating too fast without a quick breath/chew briefly makes you choke/cough.
   - **Score:** Total noodle bowls eaten before SWAT busts in (`challenge_submit(score, f"{bowls} BOWLS")`).

2. **`kicking-the-ball`** (`discs/kicking-the-ball`, `# KICKING THE BALL`, `highscore true`, `challenge_type quick`)
   - **Concept:** Super-basic isometric 3v3 FIFA-style soccer where every player is **just a set of legs from the hips down** (shorts/pelvis + two animated running/kicking legs + cleats, zero upper body). First goal wins!
   - **Camera:** Isometric/angled 3rd-person FIFA view tracking the ball/controlled legs over a crisp green striped pitch with two goals.
   - **Controls & Golf-Putt Kick Meter:**
     - `WASD` / Arrows: run around & dribble (when touching ball, ball loosely sticks in front of your feet).
     - **Hold `Space` (or Left Click):** slows movement and displays a **golf-putt-style power meter + aiming arrow directly on the grass** in front of your legs! While holding, turn left/right (`A`/`D` or mouse) to aim your kick direction as the power bar charges up; release to **KICK**!
     - **Switching Legs:** When you kick the ball, you **keep controlling the same legs** you just controlled — UNLESS another set of your team's legs gains possession, in which case control automatically switches to them. When your team does **not** have the ball, press `X` / `Q` / `Tab` / Right Click to switch to the nearest/next friendly set of legs.
   - **3v3 AI:** 2 friendly AI leg-pairs (get open for passes, defend) + 3 enemy AI leg-pairs (chase/intercept ball, pass to open teammates, shoot toward your goal when in range).
   - **Win/Lose:** First goal wins! Scoring gives a win score (`1000 + speed_bonus`); conceding ends the run (`0` or consolation score).

3. **`lineup`** (`discs/lineup`, `# LINEUP`, `highscore true`, `challenge_type quick`)
   - **CRITICAL REUSE:** Subagent MUST read **ONLY** `discs/blow-it/main.py` lines `732-909` (`draw_face`) to adopt its expressive chunky 3D face style (head sphere, cheeks, eyes, brows, nose, mouth).
   - **Procedural Suspect Pool (5 suspects per lineup, 3 rounds):**
     - **10 different faces** (distinct eye shapes, eyebrows, noses, mouths, mustaches, glasses, buck teeth, freckles, etc.)
     - **10 wacky skin colors** (**NO black, brown, or yellow** — strictly wacky: e.g., neon magenta `0xff44cc`, electric cyan `0x33eeff`, lime green `0x66ff44`, lavender `0xbb77ff`, hot coral `0xff6655`, mint `0x66ffcc`, sky blue `0x5599ff`, neon pink `0xff88cc`, seafoam `0x44ddaa`, violet `0x8855ff`)
     - **10 different hats** (top hat, baseball cap, beanie, cowboy hat, cone, crown, beret, helmet, prop beanie, bucket hat — plus **some suspects wear NO hat**)
     - **20 different shirts** (varied colors + stripe/polka/tie/vest/logo styles — plus **some suspects wear NO shirt**)
     - **20 different pants** (varied colors + shorts/stripes/cuffs/suspenders)
     - **10 back tattoos** & **10 hand tattoos** (distinct icon motifs: skull, heart, star, bolt, anchor, eye, spiral, snake, crown, flame — rendered clearly when revealed!)
   - **Clues & Inspection:**
     - Display 2 clear clues on the HUD/clipboard guaranteed to **uniquely identify exactly 1** of the 5 suspects (e.g., `"CLUE 1: HAS A STAR BACK TATTOO"`, `"CLUE 2: LIME SKIN & NO HAT"`).
     - **Click body parts on any suspect** to inspect them:
       - Click **Head** -> takes off hat (if wearing one) to reveal hair/forehead/baldness.
       - Click **Torso** -> takes off shirt (if wearing one) and spins around to show their **back tattoo**!
       - Click **Hands/Arms** -> holds both hands up toward camera to show their **hand tattoos**!
     - Click a suspect's **SELECT** tag (or press `1`-`5` + `Enter`) to pick them as the target.
   - **Octopus & Trapdoor Cutscene:**
     - On selection, a **giant 3D octopus** (big purple/pink dome head, angry eyes, 8 waving `tube` tentacles) walks into the lineup room, wraps its tentacles around the selected person, and drags them off-screen!
     - Then trapdoors open and all 4 remaining suspects **fall through the floor**, followed by the next 5 suspects **dropping in from the ceiling** with 2 fresh clues!
   - **3 Rounds:** Score = correct picks × 500 + time bonus.

4. **`bench`** (`discs/bench`, `# BENCH`, `highscore true`, `challenge_type quick`)
   - **Concept:** A bench made entirely of spiky cactus — you must sit where there are the fewest barbs!
   - **Opening Cinematic (~4s, skippable):**
     1. Close-up of the guy's expressive 3D face looking down with a deeply furrowed, confused brow (`"WAIT... WHAT?"`).
     2. Camera tilts/cuts down to show the green ribbed **cactus bench** bristling with uneven clusters of sharp white/yellow barbs (`tube`/`cube` needles).
     3. Cut back to the guy — he shrugs and **turns around** (showing he is completely naked except for a **pixelated censor mosaic** over his nether region!).
     4. Camera zooms into his **butt** and rotates to an over-the-butt downward angle looking right at the cactus bench below.
   - **Gameplay:**
     - A clear **butt outline / shadow** is projected directly onto the cactus bench showing exactly where his cheeks will land.
     - Shift left and right (`A`/`D` or `Mouse X`) along the bench to eyeball the sparsest patch of needles (camera sways slightly; 3D cactus ribs + dense/sparse needle clusters).
     - Press `Space` / Left Click to **SIT DOWN!**
   - **Result & Scoring:**
     - Butt slams onto the cactus (`sfx`), guy yelps, and the camera shows the exact needles embedded in his cheeks (counting them up!).
     - Run consists of 3 increasingly dense cactus benches (or 1 scored sit per round × 3). Fewer total needles = higher score (`max(0, 1000 - needles * 45)` per round).

5. **`shoe`** (`discs/shoe`, `# SHOE`, `highscore true`, `challenge_type quick`)
   - **Concept:** Weird-foot shoemaker! Memorize a procedurally deformed foot for 5 seconds, then click-and-drag to mold a shoe to fit it (like Mario Party *Face Lift*).
   - **Randomized 50-Point Foot Outline:**
     - Define a base foot polygon of **50 perimeter vertices** (heel, outer edge, 5 toes with bumpy joints, inner arch).
     - Each round randomizes joint/region expansion & contraction within weird-but-foot-like bounds (e.g., giant bunion, long middle toe, tiny pinky, wide splayed heel, pinched arch), smoothly interpolated across the 50 points.
     - Render cleanly in 2D/top-down (using `canvas`/`paint` or filled `rect` scanlines + crisp outline segments) on a cobbler's workbench.
   - **Phase 1 — Memorize (5.0 seconds):** Display the weird foot clearly with a big 5-second countdown timer.
   - **Phase 2 — Mold the Shoe:** Foot vanishes! A neutral 50-point leather shoe outline appears.
     - **Click & drag** anywhere on/near the shoe outline to pull or push vertices smoothly (Gaussian radius falloff so it feels just like Mario Party *Face Lift*!). Show grab cursor & stitch marks.
     - Press `DONE` button or `Space`/`Enter` when finished (or when 20s cobbler timer expires).
   - **Phase 3 — Try-On & Fit Score:** The memorized foot slides into your molded shoe! Visually highlight tight pinches (red) vs loose gaps (yellow) vs snug fit (green) across all 50 points, computing a `0-100%` Fit Score. Play 3 weird feet per run (`challenge_submit(total_score, f"AVG {avg}%")`).

---

### Wave 2 (5 Subagents in Parallel)

6. **`laundry`** (`discs/laundry`, `# LAUNDRY`, `highscore true`, `challenge_type quick`)
   - **Concept:** Judge a washing machine's load size & dirtiness, scoop the exact right number of detergent scoops (1, 2, or 3), and watch the shirt cannon verdict!
   - **Machine & Load Generation (5 loads per run):**
     - Each load randomly spawns either a **Front-Load** (round glass porthole) or **Top-Load** (open top lid looking down into drum) 3D washing machine.
     - **Load Fullness:** Empty-ish (small), Medium, or Stuffed Full (visible tumbled colorful cloth cubes/spheres inside).
     - **Dirtiness:** Clean-ish vs Muddy/Stained (brown mud blotches + rising green stink puffs).
     - **Target Scoops:** Small & clean = `1` scoop; Medium or Small+Dirty / Full+Clean = `2` scoops; Very Full & Dirty = `3` scoops.
   - **Scooper Gameplay:**
     - The **mouse cursor IS a 3D/2D detergent scooper**!
     - Click inside the open **Detergent Tub** (beside the machine) to fill the scoop with blue/white powder (`sfx("scoop")`).
     - Move over the washing machine's drum/dispenser and click to dump the scoop in (`sfx("pour")`, powder particles fall in, scoop counter increments). You can dump 1, 2, 3, or even 4+ scoops!
     - Click the **`DONE / WASH`** button (or press `Space`).
   - **Wash & Shirt Cannon Finale:**
     - Lid/door slams shut, machine violently shakes & spins with soap bubbles for ~1.5s, then pops open and **fires clothes out like a cannon directly at the camera!**
     - A big 2D/3D **T-shirt splats onto the screen and slides slowly down** like a wet rag, looking AND labeled according to accuracy:
       - Exact match -> sparkling white shirt with **`CLEAN`** (+300 pts)
       - Off by 1 under -> slightly dingy grey shirt with **`SORTA CLEAN`** (+120 pts)
       - Way under (0 or 2+ short) -> brown muddy shirt with **`DIRTY`** (+0 pts)
       - Over-detergented (too many scoops) -> blotchy blue/neon bleached shirt with **`STAINED`** (+0 pts)

7. **`mechanic`** (`discs/mechanic`, `# MECHANIC`, `highscore true`, `challenge_type quick`)
   - **Concept:** First-person flashlight inspection under a car on a hydraulic hoist — find the absurd joke problem, fix it, then watch the car drive straight off a cliff!
   - **Underbody & 9 Inspectable Sections:**
     - First-person view standing beneath a 3D car raised on a garage hoist. Mouse aims your **flashlight cone** (dark ambient underbody, bright spotlight circle where you aim).
     - **9 distinct clickable sections** arranged in a 3×3 under-car layout:
       1) Front-Left Tire/Wheelwell, 2) Engine/Radiator, 3) Front-Right Tire/Wheelwell,
       4) Left Exhaust/Muffler, 5) Driveshaft/Transmission, 6) Oil Pan/Fluid Lines,
       7) Rear-Left Tire/Brakes, 8) Gas Tank/Axle, 9) Rear-Right Tailpipe.
     - Click a section to **peek your head right into that compartment** (close-up camera + flashlight); click **`BACK`** (or Right-Click / `S`) to pull back to full under-car view.
   - **27 Joke Issues (3 possible jokes per section!):**
     - Implement a data table of 9 × 3 = 27 distinct gag problems rendered with recognizable 3D primitives & funny labels on fix (e.g., *Chicken stuck in tire*, *Giant wad of pink gum in wheel*, *Mint dental floss tangled on driveshaft*, *Leaking rainbow party fluid*, *Clown wedged in exhaust pipe*, *Raccoon napping on catalytic converter*, *Baguettes instead of brake pads*, *Tiny disco ball in differential*, *Spaghetti in radiator*, etc.).
     - Each car has 1 active joke issue in 1 of the 9 sections (other 8 sections look normal). Click directly on the joke anomaly while peeking in to **FIX IT** (`sfx("wrench")`)!
   - **Cliff Drive-Off Cutscene:**
     - Car lowers off the hoist, engine revs, drives cheerfully out the garage bay doors... and **immediately launches off a sheer cliff** right outside the shop, exploding in a tiny distant puff! Next car rolls onto the lift (3 cars per run, scored by speed & wrong clicks).

8. **`candle-race`** (`discs/candle-race`, `# CANDLE RACE`, `highscore true`, `challenge_type quick`)
   - **Concept:** 5 weird candles on a wooden table — pick which one will burn down the fastest within 7 seconds!
   - **Inspection & Hidden Back-Side Jokes:**
     - 5 3D candles lined up on a table with varying heights, thicknesses, wax colors, shapes (pillar, skinny taper, lumpy melted, wide jar, twisted), and wick thickness/count (1–3 wicks).
     - **7-second pick timer:** Hovering/selecting a candle with mouse (or `Left`/`Right`) smoothly **zooms & spins it 360° in 3D** so you can glimpse the back!
     - **Hidden Joke Modifiers on the Back** (randomly assigned to 2–3 candles per round, visually modeled on the rear face!):
       - *Dynamite fuse / firecracker taped to back* -> explodes halfway and finishes super fast!
       - *Hollowed-out wax back* -> burns 2× faster than it looks!
       - *Tiny hidden mini-blowtorch* -> melts rapidly!
       - *"100% PLASTIC" sticker* -> barely burns at all (trap)!
       - *Mini ice cube / wet wick on back* -> sputters and burns super slow!
       - *Extra secret wicks on back* -> speeds up burn!
   - **The Burn Race:**
     - Click (or press `Space`) to lock in your pick before 7s runs out (auto-picks hovered candle at 0s).
     - All 5 candles ignite! Fast-forward ~6-second race with flickering 3D flames, melting heights, dripping wax particles, and comedic mid-race triggers (sparks/pop for dynamite, fizzle for wet wick).
     - 3 rounds per run. Score: 1st place = `500`, 2nd = `300`, 3rd = `150`, 4th = `50`, 5th = `0`.

9. **`zipper`** (`discs/zipper`, `# ZIPPER`, `highscore true`, `challenge_type quick`)
   - **Concept:** Fully physics-based jacket zipper simulator — the real boss fight is threading the floppy left pin into the tiny right retainer box!
   - **Physics Simulation (Sub-stepped 2D/2.5D rigid + spring cloth):**
     - Render two hanging jacket halves (colorful retro windbreaker/hoodie) with interlocking metallic teeth along both inner edges, a **retainer box + slider pull** at the bottom-right, and a dangling **insertion pin** at the bottom-left.
     - Both jacket halves sway with gravity, angular momentum, and spring-damper cloth stiffness.
   - **Phase 1 — Thread the Pin (The Hard Part):**
     - Grab the left garment tab near the pin (`Left Click` & drag). Your cursor pulls the pin via a **soft spring** (not instant teleport!), so moving too fast causes overshoot/wobble and colliding with the side of the slider bounces the pin off (`sfx("clink")`).
     - You must align the pin's angle & horizontal position directly above the narrow slider slot and gently slide it straight down into the retainer box until it clicks in (`"CLICK! LOCKED!"`, `sfx("lock")`).
   - **Phase 2 — Zip It Up:**
     - Once seated, grab the zipper pull tab and drag upward along the track. Pulling straight zips teeth smoothly (`sfx("zip")` tick per tooth); pulling crooked or too fast snags on fabric requiring a tiny pull-down to unjam!
   - **3 Garments (Jacket -> Tight Hoodie -> Giant Winter Parka with wobblier cloth):** Score based on total completion time and fewest bounces/snags.

10. **`elephant`** (`discs/elephant`, `# ELEPHANT`, `highscore true`, `challenge_type quick`)
    - **Concept:** 3D Rampage-style destruction — drop an elephant out of a flying airplane onto a bustling 3D city to cause maximum carnage and points!
    - **3D City & Traffic:**
      - Dense 3D city grid of multi-story destructible voxel/block skyscrapers (different heights/colors, windows), roads, moving tiny 3D cars, and scurrying pedestrians.
    - **Phase 1 — Airplane Approach:**
      - Camera follows a chubby 3D cargo plane flying over the city (with open rear ramp showing a chunky grey 3D elephant — trunk, tusks, ears, legs — ready to jump!).
      - Steer plane (`WASD` / Arrows) to line up over high-value skyscrapers, busy intersections, and bonus targets (fuel tankers, golden statue). Press `Space`/Click to **DROP THE ELEPHANT!**
    - **Phase 2 — Fall, Impact & Break-Apart Physics:**
      - Camera switches to dramatic chase-cam following the tumbling elephant down! Slight wind/air-nudge (`WASD`) while falling.
      - On impact: massive shockwave! Elephant smashes through building floors (buildings crumble into falling rubble cubes), crushes cars, and **breaks apart into tumbling limbs/trunk/head/torso chunks with cartoon red blood splatters & gore particles** that keep bouncing and knocking over adjacent buildings for Rampage-style combo multipliers (`"MEGA SPLAT! x4"`).
    - **3 Drops per Run** (city stays wrecked between drops, so aim for fresh blocks!). Score = total destruction points (`challenge_submit(score, f"${score}K DMG")`).

---

### Wave 3 (4 Subagents in Parallel)

11. **`roid-rage`** (`discs/roid-rage`, `# ROID RAGE`, `highscore true`, `challenge_type quick`)
    - **Concept:** Side-view auto-runner smashing through 8 increasingly hard walls powered by a ceiling-mounted steroid IV line — judge your gains purely visually!
    - **The 8 Walls (in order):**
      `1. PAPER` -> `2. CARDBOARD` -> `3. DUCT TAPE` -> `4. WOOD` -> `5. BRICK` -> `6. CEMENT` -> `7. METAL` -> `8. DIAMOND`.
    - **Visual-Only Muscle Scaling (CRITICAL — NO Strength Meter!):**
      - Start as a super skinny stick-like 3D runner facing right.
      - A **ceiling track + IV bag + dangling `tube` IV line** follows him overhead as he continuously runs forward toward the next wall.
      - Press `Space` / Click to pump a dose of glowing green/neon steroids down the IV tube!
      - Each dose physically transforms him: thicker torso, bulging spherical shoulders/biceps/quads, wider neck, redder flushed skin, trembling veins, and heavier footsteps. **NEVER show a numeric strength bar or "enough strength" indicator** — the player must judge purely by how jacked he looks compared to the wall material!
    - **Heart-Explosion Overdose Mechanic:**
      - Track hidden `heart_stress`: injecting too much too quickly (spiking way above his current stage's safe curve) causes audible fast heartbeat thumps, chest bulging/red pulsing, and if pushed too far -> **HEART EXPLODES** in a cartoon burst (Fail!).
      - Hitting a wall without enough muscle -> comical *SPLAT* bounce-back and stop (Fail!).
    - **Victory & Scoring:** Smash through all 8 walls reaching maximum jackedness right at **DIAMOND** without exploding! Score = walls broken × 150 + final efficiency bonus (for surviving Diamond with minimal wasted doses).

12. **`kite`** (`discs/kite`, `# KITE`, `highscore true`, `challenge_type endurance`)
    - **Concept:** Fly a kite powered by a giant fan cranked by pedaling workers — keep turning back and forth to whip them without losing your kite OR letting them run away!
    - **Split-Attention 3D Scene:**
      - First-person / over-shoulder camera standing in a windy field holding a kite spool. Smoothly turn view (`A`/`D` or `Left`/`Right` or `Mouse X` edge/drag) between two directions:
        - **FRONT VIEW (The Kite):** Bright diamond kite with waving tail (`tube` segments) tethered by a visible `tube` string against the sky. Use `W`/`S` or Mouse Y to steer/stabilize the kite in gusts and keep it aloft above the ground/trees!
        - **BACK VIEW (The Fan & Pedalers):** 3 blocky workers pedaling stationary bikes wired to a giant spinning 3D box fan blowing wind toward the kite!
    - **Whip & Escape Mechanics:**
      - While looking at the pedalers, press `Space` / Click to crack a whip (`sfx("whip")`) — boosts their pedaling speed & fan RPM (pushing kite higher!).
      - **The Trade-off:**
        - Stay looking at the pedalers too long -> you can't see/steer the kite, and it drifts/nosedives into the ground (Fail!).
        - Focus on the kite too long -> pedalers slow down, hop off their bikes, and **start running away across the field**! Turn back and whip near them to herd them back onto the bikes before all 3 escape (if all escape -> fan stops -> kite crashes!).
    - **Score:** Survival time + altitude bonus (`challenge_submit(score, f"{secs:.1f}S ALOFT")`).

13. **`coaster`** (`discs/coaster`, `# COASTER`, `highscore true`, `challenge_type endurance`)
    - **Concept:** Anal-retentive party host sweating bullets to get every guest's drink onto a coaster — and back to its exact spot — before the table ruins or the guests snap!
    - **Opening Cutscene (~2.5s, skippable):**
      - Sweating host (beads of sweat particles flying off face) watching a party guest set an icy cup straight onto the bare mahogany table -> dramatic zoom-in on the cup rim dripping a wet condensation ring onto the wood -> host panics and sprints over!
    - **Isometric Table Gameplay:**
      - Single-table isometric view (`cam(0, 12, 11, 0, 0, 0, 44)`) with a neat stack of coasters in the center and 6–8 party guests standing around the perimeter.
      - Guests periodically set sweating drinks directly onto the bare table (each un-coastered drink steadily leaves a growing pale water-ring stain on the table, filling the **Table Stain** meter).
      - **Exact 3-Step Click Flow:**
        1. Click a bare drink to **pick it up** (now held in cursor; a faint ghost ring marks where that guest originally set it!).
        2. Click the **coaster pile** in the middle to attach a coaster under the held drink (or click a free coaster on the table).
        3. Click the table to **set the drink + coaster down**.
      - **Guest Anger:** Putting a drink down far from its original spot (or holding a guest's drink too long) makes that guest shout `"HEY WHERE'D MY DRINK GO?!"` and raises **Guest Anger**.
    - **Two Distinct Lose Cutscenes:**
      1. **Guest Anger hits 100%:** Guests swarm the table and **beat you up** (comic brawl dust cloud + punches + `"JUMPED AT YOUR OWN PARTY"`).
      2. **Table Stain hits 100%:** Host **breaks down crying** (waterfall tears), then pulls out a cartoon blaster/gun and starts wildly shooting up the party room (`"LOST IT OVER A WATER RING"`).
    - **Score:** Drinks properly coastered × 100 + survival seconds × 10.

14. **`rorschach`** (`discs/rorschach`, `# RORSCHACH`, `highscore true`, `challenge_type quick`)
    - **Concept:** Psychological inkblot evaluation where every blot is a confusing visual trick — try to seem sane and don't get sent to jail!
    - **3D Therapist Room + Procedural Inkblot Card:**
      - First-person view across a desk from a stern psychiatrist with glasses and a clipboard (reacts with raised eyebrows, furiously scribbling notes, or pressing a red alarm button).
      - Holds up a large crisp white inkblot card rendered procedurally with `canvas` + `paint` (symmetrical mirrored inkblots with deliberate silhouette ambiguity!).
    - **8–10 Tricky Blot Prompts:**
      - Each blot has a specific deliberately misleading silhouette + **3 answer choices** (click or press `1`/`2`/`3`), **always including at least one violent/unhinged answer**, but **not always actually violent**!
      - Example designs:
        - Triangular jagged blot -> `CHEESE`, `KNIFE`, `CAKE` (looks like cheese/cake wedge at a glance, has subtle handle/serration — tricking you!).
        - Twin-lobed blot -> `BUTTERFLY`, `BLOODIED AXE`, `BOWTIE`.
        - Tall spiky blot -> `PINE TREE`, `CHAINSAW`, `ICE CREAM CONE`.
        - Round blot with drips -> `MELTING SUN`, `SEVERED HEAD`, `PANCAKE`.
        - Plus 6+ more varied tricky prompts!
      - **Sanity / Suspicion Logic:** Each option has hidden sanity impact: picking an obviously violent answer when the blot is benign spikes **Suspicion** (`"WRITE THAT DOWN..."`); conversely, calling an *unmistakably* obvious benign/ambiguous trick something bizarre or overly evasive raises mild suspicion, while picking the clever sane-sounding answer lowers suspicion.
    - **Jail vs Certified Sane Ending:**
      - If Suspicion hits 100% before finishing all rounds -> red/blue sirens flash, **3D iron jail bars slam down** across the screen (`"STRAIGHT TO JAIL"`).
      - Complete all 8 blots without getting jailed -> `"CERTIFIED SANE (MOSTLY)"`! Score = `(100 - suspicion) * 10 + rounds_passed * 50`.

---

## 4. Subagent Prompt Template (Copy-Paste per Subagent)

Launch each subagent with `invoke_subagent(TypeName="self", Model="flash", Workspace="inherit", Role="<Game Name> Builder", Prompt=...)`:

```text
Build the PYX disc `discs/<slug>/` per `docs/NEW_GAMES_BATCH2_EXECUTION_PLAN.md`.
Read ONLY Section 2 and your single game entry (`<slug>`) in Section 3 of `docs/NEW_GAMES_BATCH2_EXECUTION_PLAN.md`.
Do NOT explore `src/`, `docs/GUIDE.md`, or other `discs/*` (exception: `lineup` reads ONLY `discs/blow-it/main.py` lines 732-909).

Requirements:
1. Create `discs/<slug>/disc.txt`, `discs/<slug>/main.py` (line 1: `# <TITLE>` <= 24 chars), and 3-5 tiny `discs/<slug>/sounds/*.txt` files.
2. Implement the full title -> cutscene/play -> game over loop, crisp HUD with control hints, sound effects, and `challenge_submit(score, detail)` once on run end.
3. Verify once by running:
   `.\build\PYX.exe discs/<slug> --run --shot ..\..\build\shot_<slug>.png --frames 90`
   Confirm exit code 0, NO `script error` in output, and `build\shot_<slug>.png` exists (never leave shot PNGs inside `discs/<slug>/`).
4. Reply concisely with created files, controls, and verification status.
```

---

## 5. Coordinator Execution Checklist

1. **Wave 1 (5 parallel `flash` subagents):**
   - `noodle-heist`, `kicking-the-ball`, `lineup`, `bench`, `shoe`
   - Wait for all 5 subagent messages. Retry any failed game (escalate to `inherit` only if `flash` fails twice).
2. **Wave 2 (5 parallel `flash` subagents):**
   - `laundry`, `mechanic`, `candle-race`, `zipper`, `elephant`
   - Wait for all 5 subagent messages.
3. **Wave 3 (4 parallel `flash` subagents):**
   - `roid-rage`, `kite`, `coaster`, `rorschach`
   - Wait for all 4 subagent messages.
4. **Final Batch Verification (Coordinator):**
   - Run one PowerShell verification loop to confirm all 14 `discs/<slug>/main.py` and `disc.txt` exist and re-run `--shot` on any disc that needed fixes:
     ```powershell
     $slugs = @(
       'noodle-heist','kicking-the-ball','lineup','bench','shoe',
       'laundry','mechanic','candle-race','zipper','elephant',
       'roid-rage','kite','coaster','rorschach'
     )
     foreach ($s in $slugs) {
       $ok = (Test-Path "discs\$s\main.py") -and (Test-Path "discs\$s\disc.txt")
       Write-Output "$s : files=$ok"
     }
     Remove-Item build\shot_*.png -ErrorAction SilentlyContinue
     ```
   - Never modify `src/*` or `highscores.txt`.
