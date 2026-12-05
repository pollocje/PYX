# PYX Architecture & Game Creation Guide

PYX is a retro 320x240 fantasy console / mini-game engine built with **C++17**, **Raylib**, and an embedded **Python** scripting runtime. Games are self-contained folders called **discs** under `discs/`.

---

## Repository Layout

- `src/` — C++ engine, editors, and runtime:
  - `main.cpp` — Application entry point, mode switching (`Editor`, `Game`, `Discs`, `Boot`, `Splash`, `Hub`), disc discovery (`findDiscs()`), and CLI flags (`--run`, `--shot`, `--hub`, `--discs`, etc.).
  - `script.cpp` / `script.h` — Embedded Python interpreter and the `pyx` module bindings (3D models, map, physics, audio, particles, 2D/3D drawing, input, challenge/high-score API).
  - `renderer.cpp` / `renderer.h` — 320x240 software/CRT-style renderer, camera, lighting, and 2D/3D draw primitives.
  - `map.cpp` / `map.h` — Voxel/block map loader and renderer (`map.txt`).
  - `model.cpp` / `model.h` — Procedural/voxel 3D model format (`models/*.txt`).
  - `physics.cpp` / `physics.h` — AABB collision, raycasting, and ragdoll/physics helpers.
  - `particles.cpp` / `particles.h` — Particle system (`particles/*.txt`).
  - `sound.cpp` / `sound.h` & `audio.cpp` / `audio.h` — Retro synth sound effects (`sounds/*.txt`).
  - `disc_case.cpp` / `disc_case.h` — 3D CD wallet UI for browsing and launching discs.
  - `disc_meta.cpp` / `disc_meta.h` — Reads `disc.txt` metadata and `main.py` title, and generates/loads CD label textures.
  - `highscore.cpp` / `highscore.h` — Tabletop hub (`HighScoreHub`), 3-game High Score Challenge, and `highscores.txt` persistence.
  - `*_editor.cpp` — Built-in editors (code, map, model, paint, fx).
- `discs/` — Each subdirectory is a playable game/disc.
- `docs/GUIDE.md` — Detailed Python `pyx` API reference.
- `tools/` — Helper scripts for building maps, models, and textures.

---

## Disc Structure

A disc is a folder `discs/<name>/` containing at minimum `main.py`:

```
discs/<name>/
  disc.txt          # Metadata (creator, highscore eligibility, challenge_type)
  main.py           # Game logic (first line `# TITLE` sets display name)
  map.txt           # Optional 3D world map
  models/           # Optional .txt 3D models
  textures/         # Optional .png textures (e.g. disc.png for custom CD label)
  sounds/           # Optional .txt synth sound effects
  particles/        # Optional .txt particle presets
```

### `disc.txt` Format
```ini
# PYX disc metadata
creator dingle
highscore true
challenge_type quick   # quick | endurance | simple (optional)
```

---

## How to Make a New Game

1. **Create the disc folder**:
   Create `discs/<your_game>/` with `disc.txt` and `main.py`.
   Put `# YOUR GAME TITLE` on line 1 of `main.py` (up to 24 chars) so the disc case and hub display a clean title.

2. **Implement `main.py` lifecycle**:
   The engine calls these top-level Python functions if defined:
   - `init()` — Called once when the disc boots. Load models, sounds, map, and initialize state.
   - `update(dt)` — Called every frame with delta time `dt` (seconds). Handle input, physics, and game logic.
   - `draw()` — Called every frame to render 3D/2D visuals and HUD.

3. **Use the `pyx` Python module**:
   Import `pyx` in `main.py`. Common APIs include:
   - **Input**: `pyx.key_down(...)`, `pyx.key_pressed(...)`, `pyx.mouse_delta()`, `pyx.mouse_pressed(...)`
   - **3D / Camera**: `pyx.camera(pos, target, fov)`, `pyx.load_model(path)`, `pyx.draw_model(...)`, `pyx.load_map(path)`
   - **2D / HUD**: `pyx.text(x, y, str, color)`, `pyx.rect(...)`, `pyx.clear(color)`
   - **Audio / FX**: `pyx.load_sound(path)`, `pyx.play_sound(id)`, `pyx.spawn_particles(...)`
   See `docs/GUIDE.md` for the full `pyx` API.

4. **High Score Challenge Integration** (optional):
   If your game supports High Score mode (`highscore true` in `disc.txt`):
   - Check `pyx.is_challenge()` to see if running inside a 3-game High Score Challenge.
   - Use `pyx.challenge_seed()` for deterministic RNG if needed.
   - Call `pyx.submit_score(score, detail)` when the run finishes (e.g., `pyx.submit_score(1250, "12 HITS")`).

5. **Build & Run**:
   ```powershell
   cmake --build build --config Release
   .\build\PYX.exe discs/<your_game> --run
   ```
   Press `Esc` in-game to return to the disc case, or `Tab` to toggle the built-in editor.
