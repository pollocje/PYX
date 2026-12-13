# PYX Architecture & Game Creation Guide

PYX is a retro 320×240 PlayStation 1–style fantasy console / mini-game engine built with **C++17**, **Raylib**, and an embedded **PocketPy** scripting runtime. Games are self-contained folders called **discs** under `discs/`.

---

## Repository Layout

- `src/` — C++ engine, editors, and runtime:
  - `main.cpp` — Application entry point, mode switching (`Editor`, `Game`, `Discs`, `Boot`, `Splash`, `Hub`), disc discovery (`findDiscs()`), and CLI flags (`--run`, `--shot`, `--hub`, `--discs`, etc.).
  - `script.cpp` / `script.h` — Embedded PocketPy interpreter, `pyx` API bindings (3D, map, physics, audio, particles, 2D/3D drawing, input, `screen_ray`, `world_to_screen`, challenge/high-score API), shared `lib/` import resolver, and `lib/sounds/` fallback loader.
  - `renderer.cpp` / `renderer.h` — 320×240 PSX-style renderer (`psx(warp, wobble)`), camera, lighting, fog, and 2D/3D draw primitives (`text` with integer `scale`, `center`, `shadow`).
  - `map.cpp` / `model.cpp` / `physics.cpp` / `particles.cpp` / `sound.cpp` / `audio.cpp` — World maps, procedural models (`models/*.txt`), rigid-body/ragdoll physics, particles, and synth audio.
  - `disc_case.cpp` / `disc_meta.cpp` / `highscore.cpp` — 3D CD wallet UI, `disc.txt` metadata & label loader, and High Score Hub.
- `lib/` — Shared Python Standard Library importable by every disc (`import pyx_ui`, `import pyx_loop`, `import pyx_char`, `import pyx_cam`, `import pyx_score`, `import pyx_phys`) + `lib/sounds/` fallback SFX.
- `discs/` — Playable discs (`QUICK` high-score microgames & `REAL GAMES` larger projects).
- `docs/GUIDE.md` — Detailed Python `pyx` API reference.
- `tools/` — Scaffolding (`new_disc.py`), linting (`validate_discs.py`), and shared disc art (`disc_art_lib.py`).

---

## Disc Structure

```text
discs/<slug>/
  disc.txt          # Metadata (creator, highscore, challenge_type, verb, tagline, created)
  main.py           # Game logic (line 1 `# DISPLAY TITLE` <= 24 chars)
  textures/disc.png # Required 64x64 pixel-art CD label
  map.txt           # Optional 3D world map
  models/           # Optional .txt 3D models
  sounds/           # Optional .txt synth SFX (falls back to lib/sounds/*.txt)
  particles/        # Optional .txt particle presets
```

### `disc.txt` Format
```ini
# PYX disc metadata
creator dingle
highscore true
challenge_type quick   # quick | endurance
archetype tabletop     # fps | 3p | side | tabletop
verb BLOW IT!          # WarioWare verb flash in challenge_mode()
tagline Short back-of-box blurb for Hub 2.0
created 2026-12-11
```

---

## How to Make a New Standardized Game

1. **Scaffold a new disc**:
   ```powershell
   python tools/new_disc.py my-game --title "MY GAME" --archetype tabletop --type quick --verb "DO IT!"
   ```
   This creates `disc.txt`, a starter `textures/disc.png`, and `main.py` wired to `lib/pyx_*`.

2. **Implement `_init()`, `_update()`, `_draw()`**:
   All `pyx` globals are pre-imported automatically (`from pyx import *`). Use `lib/pyx_*` modules for standard scaffolding:
   - **`pyx_loop.RunLoop`** — Canonical `title` → `verb` (0.9s WarioWare flash in `challenge_mode()`) → `play` → `over` state machine with `dt()` clamping, `challenge_seed()`, and `challenge_mode()` restart guards.
   - **`pyx_ui`** — PSX-native 320×240 typography (`ui_title`, `ui_text`, `ui_ctext`, `ui_rtext`), `ui_topbar`, `ui_bar`, `ui_button`, `ui_hint_bar`, `ui_edge_flash`, `ui_title_screen`, `ui_game_over_modal`. Never use `crisp_text()` in gameplay discs.
   - **`pyx_score`** — Universal `0..6,000` score normalization (`quick_score`, `endurance_score`) and `<= 12`-char uppercase `detail` formatting (`fmt_detail`).
   - **`pyx_char`** — Parametric Tier-1 expressive faces (`draw_face`, `style="organic"` or `"voxel"`) and Tier-2 articulated full-body characters (`draw_person`).
   - **`pyx_cam`** — Canonical `FPSCam`, `ThirdPersonCam`, `SideViewCam`, and `TabletopCam` (powered by engine `screen_ray()`).
   - **`pyx_phys`** — Standard gravity (`20.0`) and arena helpers.

3. **Validate & Run**:
   ```powershell
   python tools/validate_discs.py discs/my-game
   cmake --build build --config Release
   .\build\PYX.exe discs/my-game --run
   ```
   Press `Ctrl+Q` in-game to quit back to the editor/hub, or `Ctrl+R` to restart.
