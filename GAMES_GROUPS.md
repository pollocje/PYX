# PYX — Grouped Mini-Game Build Plan

> **Agent Execution Rules (Parallel-Safe / No-Worktree Mode):**
> 1. **Read minimal context:** Read `ARCHITECTURE.md` (84 lines), your assigned Group section below, `CONTENT_PACKS.md` (only if referenced), `docs/GUIDE.md` (only for `pyx` API lookup), and ONE simple existing disc (e.g. `discs/spotodd/disc.txt` + `discs/spotodd/main.py`). Do NOT scan `src/` or unrelated discs.
> 2. **Engine & Runtime:** PYX is a **320x240** retro fantasy console using **C++17 + Raylib + PocketPy (embedded Python)**. Games live in `discs/<game-id>/` with `disc.txt` and `main.py` (`init()`, `update(dt)`, `draw()`).
> 3. **Auto-Discovery:** `findDiscs()` in `src/main.cpp` automatically discovers every folder in `discs/`. **Do NOT edit `src/`, `CMakeLists.txt`, or any other disc.**
> 4. **Visuals & Audio:** Use `pyx` 2D primitives (`pyx.clear`, `pyx.rect`, `pyx.circle`, `pyx.line`, `pyx.text`), `pyx` 3D primitives (`pyx.camera`, `pyx.cube`, `pyx.draw_model`, `pyx.load_map`), and `pyx` synth sounds (`sounds/*.txt` or procedural `pyx` audio). Zero external image/audio files required.
> 5. **High Score Support:** In `disc.txt`, set `highscore true` and `challenge_type quick` (or `endurance` / `simple`). Call `pyx.submit_score(score, detail)` when a run finishes.
> 6. **Verify:** Run `.\PYX.exe discs/<game-id> --run` (or `--shot` if headless) to confirm no Python syntax/runtime errors.
> 7. **Finish:** Output a brief list of created `discs/<game-id>/` paths and stop.

---

## GROUP 1: Fast 2D Reflex & Grid (3 Games)

### 1. Ordinary Cross (`ordinary-cross`)
* **`disc.txt`:** `creator dingle`, `simple true`, `highscore true`, `challenge_type quick`
* **Tech:** 2D `pyx` Grid (320x240)
* **Controls:** Click/tap to fill cell; right-click or toggle mode to mark X.
* **Core Loop:** Procedural mini picture-cross / nonogram sized to be immediately readable and solvable in ≤30 seconds (4x4 or 5x5 guaranteed-unique-solution puzzle).
* **Win/Lose:** Complete the grid correctly before time runs out.
* **Scoring:** Base completion points + speed bonus (under 30s).

### 2. Spork (`spork`)
* **`disc.txt`:** `creator dingle`, `simple true`, `highscore true`, `challenge_type quick`
* **Tech:** 2D `pyx`
* **Controls:** Left Arrow / `A` / click left = Spoon; Right Arrow / `D` / click right = Fork.
* **Core Loop:** Spoon on left, fork on right. Present 30 foods one at a time; pick the right utensil.
* **Content Pool (30 Foods):**
  * **15 Spoon:** Tomato soup, cereal, oatmeal, yogurt, ice cream, pudding, ramen broth, chili, applesauce, mashed potatoes, risotto, clam chowder, stew, sorbet, jello.
  * **15 Fork:** Steak, spaghetti, french fries, salad, pancakes, chicken breast, sausage, lasagna, meatballs, broccoli, bacon, pierogies, ravioli, pork chop, roasted potatoes.
* **Win/Lose:** Clear all 30 foods (or 3 strikes = fail).
* **Scoring:** Correct answers × streak multiplier + speed bonus.

### 3. Motion Sensor (`motion-sensor`)
* **`disc.txt`:** `creator dingle`, `simple true`, `highscore true`, `challenge_type endurance`
* **Tech:** 2D Top-Down `pyx`
* **Controls:** Keys `1–5` or click each of the 5 sink stations to toggle water ON/OFF.
* **Core Loop:** Top-down view of a long sink with 5 hand-washing stations. Hands appear/disappear unpredictably. Turn water on when hands appear and off when they leave. Include slight activation/deactivation lag (doesn't start or stop instantly).
* **Win/Lose:** Lose when cumulative wasted time (hands waiting with water off + water running with no hands) exceeds threshold.
* **Scoring:** Time survived / satisfied hand-washers.

---

## GROUP 2: Content-Pack 2D Games (3 Games)

### 4. Bad News Doctor (`bad-news-doctor`)
* **`disc.txt`:** `creator dingle`, `simple true`, `highscore true`, `challenge_type quick`
* **Tech:** 2D `pyx` Dialogue UI (wrap text cleanly for 320x240)
* **Content:** Read section `1. Bad News Doctor` in `CONTENT_PACKS.md`.
* **Controls:** Click or keys `1–3` to pick dialogue responses.
* **Core Loop:** Present absurd medical diagnoses; player must choose the funniest, most tactless delivery across all 8 patients.
* **Win/Lose:** Complete all 8 patients.
* **Scoring:** Total "Terrible Delivery" points (3 pts worst, 2 pts awkward, 0 pts professional).

### 5. Octocentre (`octocentre`)
* **`disc.txt`:** `creator dingle`, `highscore true`, `challenge_type endurance`
* **Tech:** 2D `pyx`
* **Content:** Read section `2. Octocentre` in `CONTENT_PACKS.md`.
* **Controls:** Keys `1–8` or click to grab one of 8 ear lines (you only have **one arm**), then click the matching department button (`1–8`).
* **Core Loop:** Octo-ear operator handling up to 8 simultaneous calls. Active calls show 3 words + target person name. Patch them to the right department before patience drains.
* **Win/Lose:** Survive the shift without dropping 3 callers.
* **Scoring:** Successful transfers + speed bonus.

### 6. Keep Santa Out of Your Chimney (`keep-santa-out`)
* **`disc.txt`:** `creator dingle`, `highscore true`, `challenge_type quick`
* **Tech:** 2D Side-View Cutaway `pyx`
* **Content:** Read section `3. Keep Santa Out` in `CONTENT_PACKS.md`.
* **Controls:** Drag-and-drop tools into the chimney during the **20-second setup phase**.
* **Core Loop:** Place silly traps during setup; when timer ends, Santa descends and tries to reach the fireplace.
* **Win/Lose:** Block/stop Santa from reaching the bottom.
* **Scoring:** Base win bonus minus tool cost (**fewer tools used = higher score**).

---

## GROUP 3: 2D Action & Physics (3 Games)

### 7. Package Man (`package-man`)
* **`disc.txt`:** `creator dingle`, `highscore true`, `challenge_type quick`
* **Tech:** 2D Top-Down `pyx` (single fixed overhead camera on a 5-house cul-de-sac)
* **Controls:** `WASD`/Arrows to drive; `Q`/`E` (or Left/Right click) to fire package cannon out left/right side of car; `F`/`Space` to exit/enter car and pick up missed packages.
* **Core Loop:** Drive the cul-de-sac and shoot heavy packages (e.g., cat food bags) onto 5 porches. If you miss, stop, exit the car, pick it up, and **walk slowly** to carry it to the porch.
* **Win/Lose:** Deliver all 5 packages before timer runs out.
* **Scoring:** Time remaining + accuracy bonus (zero on-foot deliveries = max bonus).

### 8. Glorp Flush (`glorp-flush`)
* **`disc.txt`:** `creator dingle`, `highscore true`, `challenge_type endurance`
* **Tech:** 2D Top-Down `pyx` (toilet bowl view)
* **Controls:** Mouse/arrows to aim a **10-degree arc** along the rim; hold Click/`Space` to spray water from that segment.
* **Core Loop:** Purple glorp/poop sticks to the bowl across waves of flushes. Spray the 10° rim section to slowly erode stuck stains while conserving water.
* **Win/Lose:** Clean waves until water tank runs dry (or finish X flushes).
* **Scoring:** `Poops Cleaned / Total Water Used` (efficiency score).

### 9. Lobes (`lobes`)
* **`disc.txt`:** `creator dingle`, `highscore true`, `challenge_type quick`
* **Tech:** 2D `pyx` (Verlet / spring-chain soft-body physics)
* **Controls:** Click and drag inside the client's ear lobe to stretch/pull it like hand-pulled noodles; release to measure.
* **Core Loop:** Clients request a specific stretched length. Floppy physics-based lobes—pulling too hard/fast snaps or stretches unevenly. Submit when length matches target.
* **Win/Lose:** Complete 5 clients without snapping a lobe.
* **Scoring:** Cumulative accuracy to requested lengths.

---

## GROUP 4: House Gauntlet — Part 1: Inside the House (3 Games)

### 10A. House Key (`house-key`)
* **`disc.txt`:** `creator dingle`, `simple true`, `highscore true`, `challenge_type quick`
* **Tech:** 2D Interactive `pyx`
* **Controls:** Click/scroll to cycle keys on a keyring, click lock to test.
* **Core Loop:** Inspect visual cues (key head shape + notch pattern) against the lock diagram to pick the matching key.
* **Scoring:** Speed-based (penalties for wrong key attempts).

### 10B. Attic Path (`house-furniture`)
* **`disc.txt`:** `creator dingle`, `highscore true`, `challenge_type quick`
* **Tech:** 2D Top-Down / 2.5D Physics `pyx`
* **Controls:** `WASD` to move, Click/drag or `Space` to grab/shove goofy physics furniture.
* **Core Loop:** Shove couches, tables, and lamps out of the way to clear a path and run upstairs to the attic ladder.
* **Scoring:** Speed-based.

### 10C. Hang the Painting (`house-painting`)
* **`disc.txt`:** `creator dingle`, `highscore true`, `challenge_type quick`
* **Tech:** 2D Interactive `pyx`
* **Controls:** Click/`Space` to hammer nail into wall, then `A/D` or mouse to tilt-balance the painting until level.
* **Core Loop:** Drive the nail straight, hang the frame, and stabilize it within the green level zone for 2 seconds.
* **Scoring:** Speed + level accuracy.

---

## GROUP 5: House Gauntlet — Part 2: Roof & Time Trial Wrapper (2 Games + Wrapper)
> *Dependency: Run after Group 4 finishes.*

### 10D. Shingles (`shingles`)
* **`disc.txt`:** `creator dingle`, `simple true`, `highscore true`, `challenge_type quick`
* **Tech:** 2D Interactive `pyx`
* **Controls:** Click slot to lay shingle → click shingle to zoom in → click top-left nail → click top-right nail → press Back (`Esc` / `Space` / UI button) to zoom out.
* **Core Loop:** 2 rows, 10 shingles total (5 per row). Player can lay all shingles first and nail later, or lay and nail as they go.
* **Win/Lose:** All 10 shingles laid and nailed on both top corners.
* **Scoring:** Speed-based (small penalty for misclicks/bent nails).

### 10E. Get Off My Roof (`get-off-my-roof`)
* **`disc.txt`:** `creator dingle`, `highscore true`, `challenge_type quick`
* **Tech:** 2D Side-View `pyx`
* **Controls:** Phase 1: `A/D` to walk roof, `Space` to drop ladder. Phase 2: QWOP-style limb keys (`Q/W` left/right hand, `O/P` left/right foot) to climb down rung by rung.
* **Core Loop:** Position ladder safely on roof, then survive the awkward physics-based ladder descent.
* **Win/Lose:** Reach the ground safely (or score based on distance before falling).
* **Scoring:** Points per rung/milestone + large completion bonus.

### 10F. House & Roof Time Trial Wrapper (`gauntlet-house-trial`)
* **`disc.txt`:** `creator dingle`, `highscore true`, `challenge_type quick`
* **Core Loop:** Continuous 5-stage time trial chaining: `house-key` → `house-furniture` → `house-painting` → `shingles` → `get-off-my-roof` (can import/run each stage's logic or implement a unified state machine).
* **Scoring:** Cumulative total time (faster = higher score).

---

## GROUP 6: 3D First-Person Comedy & Stealth (2 Games)

### 11. Cheat (`cheat`)
* **`disc.txt`:** `creator dingle`, `highscore true`, `challenge_type quick`
* **Tech:** 3D First-Person (`pyx.camera`, `pyx.cube` / `pyx.draw_model`)
* **Controls:** Mouse to turn head, `A/D` or `Q/E` to lean toward classmates' desks, hold `Space`/Click to copy answers.
* **Core Loop:** First-person classroom test. Lean and look at nearby papers to fill exam progress while the teacher patrols and looks up. Snap back before entering the teacher's vision cone.
* **Win/Lose:** Hit 100% progress before time expires; instant fail if caught.
* **Scoring:** Completion speed + stealth bonus.

### 12. Puck Defense (`puck-defense`)
* **`disc.txt`:** `creator dingle`, `highscore true`, `challenge_type endurance`
* **Tech:** 3D First-Person (`pyx.camera`, `pyx.cube` / `pyx.draw_model`)
* **Controls:** `WASD` / Mouse to slide around the bottom of the urinal.
* **Core Loop:** First-person view **as a urinal puck** looking straight up at a giant silhouetted person peeing. Keep the puck centered under the wandering stream.
* **Win/Lose:** Survive the full stream duration without letting the miss/splash meter fill.
* **Scoring:** Percentage of stream caught × streak multiplier.

---

## GROUP 7: 3D Third-Person Physics (2 Games)

### 13. Kangamilk Delivery (`kangamilk-delivery`)
* **`disc.txt`:** `creator dingle`, `highscore true`, `challenge_type quick`
* **Tech:** 3D (`pyx.camera`, `pyx.cube` / `pyx.draw_model`) + zoomed-in 2D/3D crate balance view
* **Controls:** `A/D` to turn, hold `Space` to charge jump. Mid-air: `WASD`/Arrows to keep the milk crate level.
* **Core Loop:** Third-person kangaroo on the moon delivering milk jugs across craters. Jumping zooms into the milk crate; short jumps need ~2s of light balancing, max jumps need ~10s of heavy sway correction.
* **Win/Lose:** Reach the house with milk left before timer expires.
* **Scoring:** `Remaining Milk × Time Left`.

### 14. Neighbor Sucks (`neighbor-sucks`)
* **`disc.txt`:** `creator dingle`, `highscore true`, `challenge_type quick`
* **Tech:** 3D / 2.5D Third-Person Zoomed-Out (`pyx.camera` + `pyx.cube`)
* **Controls:** `WASD` to move (blocked from crossing onto neighbor's driveway), `Space` to scoop, hold/release `Space` (power meter) to throw snow.
* **Core Loop:** Throw first scoop onto neighbor's driveway → quick zoom-in on him glaring through window → countdown starts. His house visibly **shakes with every step** as he stomps to the front door. Fling as much snow as possible onto his driveway before he opens the door.
* **Win/Lose:** Ends when he reaches the door.
* **Scoring:** Total snow landed on his driveway.

---

## GROUP 8: Gamer Mode — Parts 1 & 2 (2 3D Action Games)

### 15A. Pool Noodle Souls (`gamer-souls`)
* **`disc.txt`:** `creator dingle`, `highscore true`, `challenge_type quick`
* **Tech:** 3D Third-Person (`pyx.camera`, `pyx.cube` / `pyx.draw_model`)
* **Controls:** `WASD` to move (auto-locked onto Dad), `Space` dodge roll, Left-Click light pool-noodle swing, Right-Click heavy swing.
* **Core Loop:** Elden Ring-style boss fight. You are a kid carrying an **ant hill on your back** fighting **Dad** (short brown hair, glasses) who telegraphs grab/hug/tickle attacks. Deplete Dad's HP bar.

### 15B. Nerf Street FPS (`gamer-nerf-fps`)
* **`disc.txt`:** `creator dingle`, `highscore true`, `challenge_type quick`
* **Tech:** 3D First-Person (`pyx.camera`, `pyx.cube` / `pyx.draw_model`)
* **Controls:** Mouse aim + Left-Click shoot, `WASD` move/strafe down street.
* **Core Loop:** Counter-Strike-style skill aim shooter. Grab the Nerf gun from Dad and traverse down the street clicking heads on peeking neighborhood kids.

---

## GROUP 9: Gamer Mode Finale — Ant RTS + Wrapper (1 Game + Playlist)
> *Dependency: Run after Group 8 finishes.*

### 15C. Ant Hill RTS (`gamer-ant-rts`)
* **`disc.txt`:** `creator dingle`, `highscore true`, `challenge_type quick`
* **Tech:** 2D/2.5D Top-Down `pyx`
* **Controls:** Click/drag box-select ants, Right-Click to send workers to food or soldiers to attack. Hotkeys `1`/`2` to spawn Worker/Soldier from Queen.
* **Core Loop:** StarCraft-lite at the giant ant hill. Workers gather food for the Queen → spend food to spawn soldier ants → destroy the rival ant colony.

### 15D. Gamer Mode Wrapper (`gauntlet-gamer-mode`)
* **`disc.txt`:** `creator dingle`, `highscore true`, `challenge_type quick`
* **Core Loop:** Continuous 3-stage story mode chaining: `gamer-souls` → `gamer-nerf-fps` → `gamer-ant-rts`.
* **Scoring:** Combined speed + health/accuracy/unit efficiency across all 3 stages.

---

## Commands to Run Batches

### Wave 1 (Run in parallel in separate chats)
* **Batch 1:** `Follow the Agent Execution Rules at the top of GAMES_GROUPS.md and implement GROUP 1.`
* **Batch 2:** `Follow the Agent Execution Rules at the top of GAMES_GROUPS.md and implement GROUP 2.`
* **Batch 3:** `Follow the Agent Execution Rules at the top of GAMES_GROUPS.md and implement GROUP 3.`
* **Batch 4:** `Follow the Agent Execution Rules at the top of GAMES_GROUPS.md and implement GROUP 4.`
* **Batch 6:** `Follow the Agent Execution Rules at the top of GAMES_GROUPS.md and implement GROUP 6.`
* **Batch 7:** `Follow the Agent Execution Rules at the top of GAMES_GROUPS.md and implement GROUP 7.`
* **Batch 8:** `Follow the Agent Execution Rules at the top of GAMES_GROUPS.md and implement GROUP 8.`

### Wave 2 (Run in parallel once Batch 4 & Batch 8 finish)
* **Batch 5:** `Follow the Agent Execution Rules at the top of GAMES_GROUPS.md and implement GROUP 5.`
* **Batch 9:** `Follow the Agent Execution Rules at the top of GAMES_GROUPS.md and implement GROUP 9.`

### Wave 3 (Final Verification — 1 fresh chat after all 9 finish)
* **Batch 10:** `Verify all newly created discs in discs/ from GAMES_GROUPS.md (Groups 1–9) launch cleanly with .\PYX.exe discs/<game-id> --run (or --shot) and fix any Python errors.`
