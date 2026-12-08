# PYX 13-Game Batch Execution Plan (Token-Optimized Subagent Orchestration)

This document is self-contained. A single **Coordinator** agent can read **only this file** and spawn `flash` subagents to build all 13 games in parallel waves without having subagents re-read `src/`, `docs/GUIDE.md`, or unrelated discs.

---

## 1. Recommended Model & Cost Strategy

- **Coordinator (Parent Agent):** `Gemini 4 Hydrogen (High)` (or `pro` / `flash` if simply dispatching). Needs minimal context: read this file, dispatch waves, verify outputs, fix/retry any failures.
- **Builder Subagents (13 workers):** **`Model: "flash"`** via `invoke_subagent`.
  - Why `flash`: Each disc is a self-contained 300–650 line Python file (`discs/<slug>/main.py`) + tiny `.txt` sound/metadata files. `flash` is fast, cheap, and accurate when given the verified API and exact spec below.
  - Avoid `flash_lite` for game logic (struggles with 3D coordinate math, ray/circle collisions, and multi-state HUDs).
  - **Escalation rule:** Only re-run an individual failed/buggy game on `pro` or `inherit` if `flash` fails verification after 2 attempts.
- **Workspace mode:** `Workspace: "inherit"` for all subagents because each worker writes strictly inside its own `discs/<slug>/` directory (zero file overlap).

### Token-Reduction Rules (CRITICAL — Pass to Every Subagent)
1. **No codebase exploration:** Subagents must NOT read `src/*`, `docs/GUIDE.md`, `README.md`, or other `discs/*` (exception: `eggs` reads only the listed line ranges of `discs/getfryin/main.py`). Everything needed is in Section 2 & 3 below.
2. **Inline 3D primitives over heavy asset files:** Use `cube`, `sphere`, `cyl`, `plane`, `rect`, `text` in `main.py` instead of authoring large `map.txt` or `models/*.txt` files unless a small 3–6 part `models/*.txt` helps.
3. **Minimal sound set:** Create 3–5 tiny `sounds/*.txt` files per game using the 4-line template in Section 2.4 (or reuse a compact pattern). Skip custom `particles/*.txt` and `textures/*.png` unless trivial.
4. **One verification pass:** Run `PYX.exe` headless screenshot smoke test once (Section 4) after writing files; only inspect the screenshot if errors occur or for quick final visual sanity.
5. **Batching:** Run in **3 parallel waves** (Wave 1: 5 games, Wave 2: 4 games, Wave 3: 4 games) so the coordinator manages 4–5 concurrent `invoke_subagent` calls cleanly.

---

## 2. Verified PYX Engine Reference (From `src/script.cpp` & `src/disc_meta.cpp`)

> **Important:** Do NOT use `init()`/`update(dt)`/`draw()` or `pyx.submit_score` (those are outdated docs). Use the exact globals below (already imported via `from pyx import *` automatically).

### 2.1 Disc Structure & `disc.txt`
- Folder: `discs/<slug>/`
- Line 1 of `main.py`: `# DISPLAY TITLE` (uppercase, <= 24 chars — shown in disc case & hub).
- `discs/<slug>/disc.txt`:
  ```ini
  creator dingle
  highscore true
  challenge_type quick
  ```
  (`challenge_type`: `quick` for <45s burst games, `endurance` for survival/score games, `simple` for casual/gimmick; set `highscore false` on unwinnable `vorx-bee`).

### 2.2 Lifecycle & PocketPy Rules
- `_init()` — called once at start and on restart (`Ctrl+R`).
- `_update()` — called at 60 FPS before `_draw()`. Use `dt()` (float seconds, clamp `min(dt(), 0.05)` for physics stability) and `t()` (elapsed seconds).
- `_draw()` — called every frame after `_update()`.
- **PocketPy v2.2.0 notes:** `import math` is preloaded. `math.hypot` is **not** always present — define `def hypot(a, b): return math.sqrt(a * a + b * b)` if needed. Standard Python 3 classes, lists, dicts, f-strings, and `rnd(n=1)` / `seed_rnd(seed)` work.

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
  - `cam(x, y, z, tx=0, ty=0, tz=0, fov=60)` (Forward is `-Z`, Right `+X`, Up `+Y`, `ry=` rotates clockwise seen from above).
  - `fog(color, near=10, far=40)`
  - `psx(warp=1, wobble=1)` (call once in `_init()`; set `psx(0, 0)` for crisp 2D/UI-heavy 3D or keep `psx(1, 1)` for retro wobble).
  - `light(dx, dy, dz, ambient=0.35)`
  - `cube(x, y, z, sx=1, sy=1, sz=1, color=0xffffff, rx=0, ry=0, rz=0, tex=False)`
  - `sphere(x, y, z, r=0.5, color=0xffffff, tex=False)`
  - `cyl(x, y, z, r=0.5, h=1, color=0xffffff, tex=False)` (base at `y`, height `h`)
  - `plane(x, y, z, w=10, d=10, color=0xffffff, tex=True, uv=2)`
  - `model(path, x=0, y=0, z=0, s=1, ry=0, color=0xffffff, anim=None, t=0)`
- **2D Overlay (drawn after 3D in `_draw()`):**
  - `rect(x, y, w, h, color=0xffffff)`
  - `text(s, x=0, y=0, color=0xffffff, small=False)` (`small=False` char width ~7px, height ~12px; `small=True` char width ~4px, height ~8px).
- **Audio:**
  - `sfx(name, vol=1)` — plays `sounds/<name>.txt` once.
  - `music(name=None, vol=0.6)` — loops `sounds/<name>.txt` (`music(None)` stops).
  - `stop_sounds()`
- **High Score Challenge:**
  - `challenge_mode()` -> `bool`
  - `challenge_seed()` -> `int` (use `seed_rnd(challenge_seed())` when `challenge_mode()` is True)
  - `challenge_submit(score, detail='')` -> call once when a run ends (guard with a `submitted` bool!).

### 2.4 Sound File Format (`sounds/<name>.txt`)
```text
pyxsound 1
synth <wave> <vol> <attack> <decay> <sustain> <release> <vib> <bright>
pattern <steps> <bpm>
note <step> <midi_note> <len_steps>
```
Waves: `square`, `pulse`, `tri`, `saw`, `sine`, `noise`. Example good chime:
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
    # init run state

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
    # play update

def _draw():
    cls(0x101420)
    # 3D scene first, then 2D HUD, then title/over overlay
```

---

## 3. The 13 Game Specifications & Wave Plan

### Wave 1 (5 Subagents in Parallel)

1. **`clothes-ninja`** (`discs/clothes-ninja`, `# CLOTHES NINJA`, `highscore true`, `challenge_type endurance`)
   - **Concept:** Kid hiding from Mom (and Dad after 20s) in a 3D clothing store (isometric / steep top-down fixed camera, e.g. `cam(0, 14, 11, 0, 0, 0, 48)`).
   - **Mechanics:**
     - Grid/arena of 8–10 clothing racks (each rack has hanging clothes curtain/center hiding zone + 4 walkable sides).
     - `WASD`/Arrows to run; step into the center of a rack to hide inside.
     - **Giggle/Moan meter:** Hiding in the same rack fills a noise meter; above threshold you giggle/moan (`sfx("giggle")`, comic `"TEEHEE!"` bubble), alerting parents toward that rack! Switching racks resets/cools the meter.
     - **Parents AI:** Mom patrols racks with a visible **vision cone** (floor wedge/dots). Looking directly at you outside a rack = caught (instant lose). At `t >= 20s`, Dad enters from store entrance, splitting patrol coverage!
     - **Peek-out dodge (must require skill, not mindless running):** When a parent reaches a rack, they pause for **0.55s** with a `"!"` peek-windup before checking inside. Scooting out the **opposite side** during that 0.55s hides you behind the rack — *however*, running blindly triggers **footstep/rustle noise** and if you exit into their wide side-glance / the other parent's sightline or bump another rack too fast, you're spotted! Add a subtle **dash/scoot (`Space`)** vs **creep (`Shift`)** or **tag-snatch bonus points** + survival score so staying hidden and dodging smartly pays off.

2. **`vents`** (`discs/vents`, `# VENTS`, `highscore true`, `challenge_type endurance`)
   - **Concept:** Side-view 3D cutaway of a 2-story house (4–6 rooms: Attic, Bedroom, Bath, Kitchen, Living, Basement) connected by visible HVAC ducts from a central furnace/AC unit.
   - **Mechanics:**
     - Goal: Keep every room as close to **22°C** as possible (safe range 16°C–28°C; if any room hits <=5°C or >=40°C for 4s, fail).
     - **Controls:** Click (or `1`-`6` keys) on duct **flippers/dampers** at junctions to open/close airflow into specific rooms; click/press `Q`/`E` or `Space` (or HUD buttons) to switch central HVAC mode: **HEAT**, **COOL**, or **OFF**.
     - **Random Hazards:** Fires (rapidly heats room + smoke cubes), Ice Storms / cracked window (rapidly freezes room + blue wind lines), Spilled Water (cools + dampens heating efficiency / steam). Surviving longer spawns faster overlapping hazards. Score = survival time + temperature stability bonus.

3. **`bottom-feeder`** (`discs/bottom-feeder`, `# BOTTOM FEEDER`, `highscore true`, `challenge_type quick`)
   - **Concept:** First-person mouth-POV simulator where a handless nail-biter leans over to bite their own toenails cleanly without letting their lips touch the toe skin.
   - **Mechanics:**
     - View looks out from inside/between upper & lower **lips + teeth** toward a close-up 3D foot & target toe (progress through 5–10 toes).
     - Controls: `WASD` / Mouse aims toe alignment (`x, y`), `W`/`Up` or Hold `Space` slowly leans/pulls toe toward teeth, `S`/`Down` pulls back.
     - **Speed & Precision:** Moving too fast causes wobble & overshoot -> **LIP CONTACT** ("EW! SKIN!") = instant strike/fail (3 strikes or 1 nasty fail). Must ease gently until **only the white/yellow nail edge** is centered inside the teeth zone, then tap `X`/`Click` (`CHOMP!`) to clip it cleanly! Toes twitch slightly on later toes. Score = clipped nails + precision speed bonus.

4. **`not-racing`** (`discs/not-racing`, `# NOT RACING`, `highscore true`, `challenge_type quick`)
   - **Concept:** Trackside emergency rescue speedrun.
   - **State 1 (Top-Down Intro, ~3s):** High top-down view of an oval/loop racetrack with AI race cars zooming around. Suddenly one car spins out and crashes in a fireball!
   - **State 2 (Zoom In -> Drive):** Camera swoops/zooms into the infield center where your **rescue truck** sits in 3rd-person view. `WASD`/Arrows drive fast over to the burning wreck (don't crash straight into the wreck itself).
   - **State 3 (3rd-Person Hose):** Hop out near the wreck (`E`/`Space` or auto-exit on arrival). Aim hose (`Mouse` or `A`/`D` + `W`/`S`) and hold `Left Click` / `Space` to spray water arcs/particles onto the flames until fire intensity hits 0%.
   - **State 4 (Extraction):** Walk up to the driver side door and rapidly tap/hold `Space`/`Click` to pull the dazed driver out to safety! Total time from crash to extraction determines speedrun score.

5. **`blow-it`** (`discs/blow-it`, `# BLOW IT`, `highscore true`, `challenge_type quick`)
   - **Concept:** Close-up face blowing-nose simulator.
   - **Mechanics:**
     - Close-up 3D face centered on a chunky snotty nose with two visible nostrils (dripping green/yellow snot blobs + a clear **Left/Right Snot Remaining** gauge) and a white tissue hovering below.
     - **Controls:** Hold `Space` to blow; hold `A` to pinch/close Left nostril; hold `D` or `Right` to pinch/close Right nostril (pinching one forces pressurized air out the open side; pinching BOTH swells your head/ears dangerously; holding neither spreads weak airflow). Mouse or `W`/`S` shifts tissue position to catch snot cleanly!
     - **Nose Hurt / Redness:** Blowing continuously heats/reddens the nose color from skin-tone to bright inflamed red + shakes screen. If redness/pain hits 100% -> nosebleed fail! Pause briefly to let nose cool down between blows. Clear 100% of snot from both nostrils as fast as possible without blowing your nose off.

---

### Wave 2 (4 Subagents in Parallel)

6. **`pop`** (`discs/pop`, `# POP`, `highscore true`, `challenge_type quick`)
   - **Concept:** Pimple popper where the goal is to blast as much pus directly into your *own* eye as possible.
   - **Mechanics:**
     - Mirror/close-up view: a giant angry pimple on the cheek/chin area and your blinking/twitching eye positioned across from it (or aimable head/eye alignment).
     - **Controls:** Hold `Space` or `Left Click` + `WASD`/Mouse to squeeze & angle the pimple's eruption vector while using `Arrow keys` or Mouse-steady to hold your eye centered in the target reticle (eye flinches and drifts as pressure builds!).
     - **Pop Cutscene ("little video"):** Once pressure hits 100% (or sweet-spot trigger), switch to a dramatic **slow-motion side/close-up scripted animation** (~2.5s): a string of gooey spheres arcs across the screen and splats right into the eyeball/pupil (or misses onto eyelid/cheek depending on alignment & timing), with eyelid twitch & goo drip! Score = % of pus payload landed directly in the eye.

7. **`claw-machine`** (`discs/claw-machine`, `# CLAW MACHINE`, `highscore true`, `challenge_type quick`)
   - **Concept:** 30-second theater etiquette policing with an absurd kitchen-blender twist.
   - **View:** High top-back view behind rows of 3D moviegoers facing a large illuminated theater screen.
   - **Movie Screen (3 Random Animated Scenes):** Pick 1 of 3 at `start_run()`:
     1) **Giraffe Neck Wash:** 3D/pixel giraffes sliding through spinning brushes at a drive-through neck cleaner.
     2) **Cheese Rolling:** Giant yellow cheese wheel tumbling down a steep green hill with dramatic zoom-in cuts.
     3) **Chaos Soccer:** Little blocky soccer players kicking a ball who suddenly pull out blasters and start shooting each other.
   - **Gameplay (30s):** Audience members randomly start misbehaving (talking `"BLAH"`, glowing phone screen, legs propped up on front seat). Click them (`mouse_btnp(0)`) -> a 3D claw drops from above, grabs the offender, and yanks them up out of frame!
     - Audience Happiness drops each second bad viewers go unpunished (and drops if you mistakenly claw a quiet viewer).
   - **Kitchen Smoothie Finale:** At `t = 30s`, camera pulls back / transitions into a **kitchen** where a giant blender sits on the counter. Every person you clawed drops into the blender, it whirs (`sfx`), blends into a colored smoothie based on your haul, a cup tilts up for a sip, and your score is announced as a **Smoothie Taste Rating** derived from Audience Happiness!

8. **`itch`** (`discs/itch`, `# ITCH`, `highscore true`, `challenge_type quick`)
   - **Concept:** Scratch a gross shirtless stranger's back following his confusing shouting.
   - **Intro (~2.5s):** 3D street scene walking past blocky pedestrians when a hunched, lumpy shirtless guy shuffles right up to the camera: `"HEY PAL... SCRATCH MY BACK!"`
   - **Gameplay:** Zooms in tightly onto his disgusting bumpy back (freckles, hairs, red patches, scabs). There are **3 separate hidden itch spots** (one active at a time, or 3 distinct spots to soothe).
   - Move your scratcher hand (`Mouse` + hold `Left Click` to scratch, or `WASD` + `Space`).
   - **Confusing Voice/Text Cues:** Speech bubbles react dynamically with hilarious mixed/ambiguous cues (`"UP! NO MY OTHER UP!"`, `"LEFT! WAIT—EAST!"`, `"DEEPER! NO NOT THE MOLE!"`, `"OH YEAH RIGHT THERE"`). Scratching near the true hotspot triggers relief `"AAAAH"` and fills that spot's relief bar; scratching a gross scab/mole hurts his tolerance! Soothe all 3 spots fast for high score.

9. **`airplane`** (`discs/airplane`, `# AIRPLANE`, `highscore true`, `challenge_type quick`)
   - **Concept:** Flight attendant duct-taping an unruly thrashing passenger to his economy seat.
   - **Mechanics:**
     - 3D aisle/seat view of an angry passenger flailing arms, kicking legs, and lunging torso inside an airplane seat.
     - **Freeform Duct-Tape Drawing:** Hold `Left Click` and drag across the passenger/seat to draw silver duct-tape ribbons (sampled point-to-point segments rendered as 3D/screen strips wrapping torso, left arm, right arm, legs, and seatback anchors).
     - **Thrashing Physics:** The passenger periodically surges/pulls against whichever body zone isn't wrapped enough. A single thin strip snaps under a surge (`sfx("rip")`), while cross-braced / multi-layered strips across torso + arms + legs hold him down! Manage remaining tape roll length & passenger chaos meter to fully immobilize him (`100% SECURED`).

---

### Wave 3 (4 Subagents in Parallel)

10. **`fountain`** (`discs/fountain`, `# FOUNTAIN`, `highscore true`, `challenge_type quick`)
    - **Concept:** You are the Water Fountain Butler: operate the foot pedal AND hold a customer's mouth open with both hands.
    - **Mechanics:**
      - 3rd-person side/3-quarter view of a chrome water fountain and a thirsty patron leaning in (camera zooms dynamically between wide posture view and close-up mouth-arc view!).
      - **Controls:**
        - Hold `Space` (Foot Pedal) -> controls water pressure/arc height (too low = falls short, too high = blasts forehead/nose!).
        - Hold `A` / `Left` (Left Hand) and `D` / `Right` (Right Hand) or mouse-pull to pry & keep their upper/lower jaw stretched open while tilting/steadying their head (jaw tries to snap shut or gag if water misses!).
      - Fill their Hydration Gauge to 100% without drowning/spraying their face (`Dignity` meter).

11. **`vorx-bee`** (`discs/vorx-bee`, `# VORX BEE`, `highscore false`, `challenge_type simple`)
    - **Concept:** Unwinnable alien-language spelling bee comedy game.
    - **Intro:** Auditorium stage! Camera zooms dramatically onto the **Alien Proctor** — a bizarre 3D composite of **a bee (stripes, wings, stinger), a hippo (wide snout, ears, chubby body), and a tree (bark trunk, leafy branches sticking out of its head)** — who buzz-bellows an alien word. Lights flash (`sfx`), camera swings behind YOU in 3rd-person under a bright spotlight looking out at silhouettes of the alien audience.
    - **Useless Helper Buttons:** Click/press `1` **HEAR WORD** (plays garbled alien synth noise + gibberish subtitle), `2` **SENTENCE** (prints unreadable alien glyphs), `3` **DEFINITION** (prints nonsense alien glyph glossary). Zero English clues!
    - **Alien Keyboard (10 glyphs × 3 diacritics):** Click/select from 10 bizarre alien base symbols (`2D` pixel-drawn geometric/cursed shapes via `rect`), then pick 1 of 3 modifiers for that letter: **top-left dot**, **diagonal slash**, or **little triangle on top**.
    - **Guaranteed Loss:** Submit your spelling -> dramatic pause -> loud wrong-answer buzzer (`sfx("buzz")`), trapdoor/spotlight shame, and a comedic score/title (`"0/1 SPELLING - DISGRACE TO SECTOR 9"`) based purely on how many hints you desperately clicked before submitting. (`highscore false` so it doesn't break competitive 3-game challenges, or `simple`).

12. **`eggs`** (`discs/eggs`, `# EGGS`, `highscore true`, `challenge_type endurance`)
    - **CRITICAL REUSE:** Subagent MUST read ONLY these sections of `discs/getfryin/main.py`:
      - Lines `102-170` (`make_pan_basis`, `pan_to_world`, `pan_rot_y_euler`, `pan_rot_xyz_euler`)
      - Lines `466-492` (`step_pan_tilt`)
      - Lines `1084-1250` (`draw_pan_body`, `draw_pan_handle`, `draw_pan_eggs`, `draw_tilted_pan`)
    - **Mechanics:**
      - Left hand (`WASD`) tilts/moves the 3D frying pan over the stove burner (adapted from `getfryin`).
      - Right hand (`Mouse`) moves a 3D **spatula** over/inside the pan.
      - Orders request **FRIED**, **OVER EASY**, or **SCRAMBLED** eggs (press `Space` or `E` to crack egg into pan).
      - **Exact Spatula Controls:**
        - Hold **Left Click (`mouse_btn(0)`)**: press spatula blade down onto pan surface. While held down, dragging mouse pushes/slides the egg (for Fried/Over Easy) or agitates/scrambles it (for Scrambled) proportional to mouse velocity/force!
        - While Left Click is down & spatula touches an egg, hold **Right Click (`mouse_btn(1)`)**: scoop underneath the egg onto the spatula blade.
        - Releasing **Right Click** (while Left still down): drops the egg cleanly onto the pan at current position.
        - Releasing **BOTH** mouse buttons while holding an egg: **flips/tosses** the egg into the air (land back in pan to cook the other side for Over Easy!).
      - **Realistic Break/Cook Physics:** Track egg `setness` (raw -> white setting -> firm -> burnt) per side. Scooping *too soon* (while white is still liquid) or slamming/moving spatula *too fast* ruptures the yolk (`yolk_broken = True`, yellow runs across pan — fails Fried/Over Easy, though fine for Scrambled!). Score orders served cleanly.

13. **`foreign-flush`** (`discs/foreign-flush`, `# FOREIGN FLUSH`, `highscore true`, `challenge_type quick`)
    - **Concept:** 30-second bathroom deduction puzzle (Zebra / Einstein riddle) on a hyper-complicated 20-button foreign toilet.
    - **Intro (~2s):** Camera starts standing up from the toilet, tilts down to show a comical big brown swirl poo in the bowl, then zooms out to reveal an absurd control console with **20 distinct labeled/symbolized buttons** (4 rows × 5 cols or 5×4 with colors, icons, numbers, symbols) + **instruction plaques/notes** on the bathroom wall!
    - **Zebra / Logic Puzzle Generator:** Each run generates a solvable logic puzzle across 20 buttons (e.g., 4 colors × 5 symbols, or 4 rows × 5 columns) with **4–5 concise readable clues** displayed on a crisp wall/manual overlay (toggleable or pinned beside the panel, e.g.: `"1. FLUSH IS NOT IN RED ROW"`, `"2. STAR SYMBOL IS LEFT OF BIDET"`, `"3. ONLY PRIME NUMBERS DRAIN"`, `"4. NOT ADJACENT TO EJECT"`), uniquely narrowing down 1 true Flush button!
    - **Wrong Button Disasters & Door Banger:**
      - Pressing a wrong button triggers its hazard: e.g., **Water Splash** (soaks screen), **Bidet Fountain**, **Music Jingle**, or **POO EJECT** (launches poo bouncing all over the room walls!).
      - Outside the bathroom door, someone is **banging every few seconds** (`"HEY HURRY UP!"` with screen thumps).
      - If **30 seconds** expire -> they kick the door down and yell at you (Fail).
      - If you trigger **Poo Eject** -> they **immediately** kick the door down screaming `"WHAT THE HELL DID YOU DO?!"` and freak out (Instant Fail).
      - Press the deduced true Flush button -> clean swirl & flush victory, scored by time remaining!

---

## 4. Subagent Prompt Template (Copy-Paste per Subagent)

When invoking each subagent (`invoke_subagent`, `TypeName: "general"` or `"self"`? Use `"self"` — note only `"self"`, `"research"`, `"browser"`, `"image-generator"` are built-in unless you define a custom write-enabled subagent first! See Section 5), give this concise prompt:

```text
Build the PYX disc `discs/<slug>/` per `docs/NEW_GAMES_EXECUTION_PLAN.md` (read ONLY Sections 2 and your game entry in Section 3; do NOT explore `src/`, `docs/GUIDE.md`, or other discs unless you are `eggs` reading the listed lines of `discs/getfryin/main.py`).

Requirements:
1. Create `discs/<slug>/disc.txt` and `discs/<slug>/main.py` (line 1: `# <TITLE>` <= 24 chars), plus 3-5 short `discs/<slug>/sounds/*.txt` files.
2. Implement full title -> play -> game over loop, HUD with clear control hints, sound effects, and `challenge_submit(score, detail)` on run end (when `highscore true`).
3. Verify by running:
   `.\build\PYX.exe discs/<slug> --run --shot ..\..\build\shot_<slug>.png --frames 90`
   Ensure exit code 0, NO `script error` in output, and `build\shot_<slug>.png` exists (never leave shot PNGs inside `discs/<slug>/`).
4. Report created files, controls, and verification output.
```

---

## 5. Coordinator Execution Checklist

1. **Optional:** Define a lightweight write-enabled subagent via `define_subagent` (or use `self` with `Model: "flash"` — note `self` has full write & command tools and inherits the workspace).
2. **Wave 1:** Invoke 5 parallel `flash` subagents: `clothes-ninja`, `vents`, `bottom-feeder`, `not-racing`, `blow-it`. Wait for all 5 messages.
3. **Wave 2:** Invoke 4 parallel `flash` subagents: `pop`, `claw-machine`, `itch`, `airplane`. Wait for all 4 messages.
4. **Wave 3:** Invoke 4 parallel `flash` subagents: `fountain`, `vorx-bee`, `eggs`, `foreign-flush`. Wait for all 4 messages.
5. **Final Batch Check (Coordinator):**
   - Run a single PowerShell loop verifying all 13 `discs/<slug>/main.py` + `disc.txt` exist and running `--shot` on any game whose subagent needed a retry, then delete temporary `build/shot_*.png` files (`Remove-Item build/shot_*.png`).
   - Never modify `src/*` or `highscores.txt`.
