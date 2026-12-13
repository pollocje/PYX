"""Automated PYX Disc Contract Validator & Smoke Tester.

Usage:
  python tools/validate_discs.py                   # Validate all discs
  python tools/validate_discs.py discs/puck-defense
  python tools/validate_discs.py discs/puck-defense --smoke
"""
import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path


def parse_disc_txt(path: Path) -> dict:
    meta = {}
    if not path.exists():
        return meta
    for raw in path.read_text(errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = re.split(r"[\s=:]+", line, maxsplit=1)
        if len(parts) == 2:
            meta[parts[0].lower()] = parts[1].strip()
    return meta


def validate_disc(disc_dir: Path, run_smoke: bool, pyx_exe: Path):
    errors = []
    warnings = []
    name = disc_dir.name
    main_py = disc_dir / "main.py"
    disc_txt = disc_dir / "disc.txt"
    disc_png = disc_dir / "textures" / "disc.png"

    if not main_py.exists():
        return [f"missing main.py"], []
    if not disc_txt.exists():
        errors.append("missing disc.txt")
    if not disc_png.exists() or disc_png.stat().st_size == 0:
        errors.append("missing or empty textures/disc.png")

    meta = parse_disc_txt(disc_txt)
    if "creator" not in meta:
        errors.append("disc.txt missing creator")
    hs = meta.get("highscore", "").lower() in ("true", "1", "yes", "on")
    if "highscore" not in meta:
        errors.append("disc.txt missing highscore")
    if hs and meta.get("challenge_type", "") not in ("quick", "endurance"):
        errors.append(f"disc.txt highscore=true requires challenge_type quick|endurance (got '{meta.get('challenge_type','')}')")

    code = main_py.read_text(errors="ignore")
    lines = code.splitlines()
    if not lines or not lines[0].startswith("#"):
        errors.append("main.py line 1 must be '# DISPLAY TITLE'")
    else:
        title = lines[0].lstrip("#").strip()
        if not title or len(title) > 24:
            errors.append(f"main.py line 1 title must be 1..24 chars (got {len(title)})")

    for fn in ("_init", "_update", "_draw"):
        if not re.search(rf"^def {fn}\b", code, re.M):
            errors.append(f"missing def {fn}()")

    # Typography / UI checks
    if re.search(r"\bcrisp_text\s*\(", code):
        errors.append("uses crisp_text() (banned in PSX games; use text(..., scale=2) or pyx_ui)")

    # PSX aesthetic check
    if re.search(r"\bpsx\s*\(\s*(warp\s*=\s*)?0\s*,\s*(wobble\s*=\s*)?0\s*\)", code):
        warnings.append("calls psx(0, 0) (disables PSX warp/wobble)")

    # dt() clamp check
    uses_loop = "pyx_loop" in code or "clamp_dt" in code
    if "dt()" in code and not uses_loop:
        if not re.search(r"min\s*\([^)]*dt\(\)|dt\(\)[^)]*\)|clamp\s*\([^)]*dt\(\)", code):
            warnings.append("dt() appears unclamped (should clamp <= 0.05)")

    # High-score contract checks
    if hs:
        uses_score = "pyx_score" in code or uses_loop
        if "challenge_submit(" not in code and not uses_score:
            errors.append("highscore=true but never calls challenge_submit()")
        if "challenge_seed(" not in code and not uses_loop and "fixed_seed" not in code:
            warnings.append("highscore=true without challenge_seed()")
        if not uses_loop and not re.search(r"not\s+challenge_mode\s*\(\s*\)", code):
            warnings.append("highscore=true without 'not challenge_mode()' restart/prompt guard")

    # Optional headless smoke test
    if run_smoke and not errors:
        if not pyx_exe.exists():
            errors.append(f"PYX binary not found at {pyx_exe}")
        else:
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
                shot_path = tf.name
            try:
                proc = subprocess.run(
                    [str(pyx_exe), f"discs/{name}", "--run", "--shot", shot_path, "--frames", "30"],
                    cwd=str(disc_dir.parent.parent),
                    capture_output=True,
                    text=True,
                    timeout=15,
                )
                if proc.returncode != 0 or not os.path.exists(shot_path) or os.path.getsize(shot_path) == 0:
                    msg = (proc.stderr or proc.stdout).strip().splitlines()
                    tail = msg[-1] if msg else f"exit={proc.returncode}"
                    errors.append(f"smoke test failed ({tail})")
            except Exception as e:
                errors.append(f"smoke test exception: {e}")
            finally:
                if os.path.exists(shot_path):
                    os.remove(shot_path)

    return errors, warnings


def main():
    ap = argparse.ArgumentParser(description="Validate PYX discs against standardization contract.")
    ap.add_argument("targets", nargs="*", help="Specific disc paths (default: all discs/*)")
    ap.add_argument("--smoke", action="store_true", help="Run headless PYX.exe screenshot smoke test")
    args = ap.parse_args()

    repo = Path(__file__).resolve().parent.parent
    pyx_exe = repo / "build" / "PYX.exe"
    if args.targets:
        dirs = [Path(t).resolve() for t in args.targets]
    else:
        dirs = sorted(p for p in (repo / "discs").iterdir() if p.is_dir())

    total_err = 0
    total_warn = 0
    clean = 0
    for d in dirs:
        errs, warns = validate_disc(d, args.smoke, pyx_exe)
        total_err += len(errs)
        total_warn += len(warns)
        if not errs and not warns:
            clean += 1
            if args.targets:
                print(f"[PASS] {d.name}")
        else:
            tag = "FAIL" if errs else "WARN"
            print(f"[{tag}] {d.name}")
            for e in errs:
                print(f"  ERROR: {e}")
            for w in warns:
                print(f"  WARN:  {w}")

    print(f"\nValidated {len(dirs)} disc(s): {clean} clean, {total_err} error(s), {total_warn} warning(s).")
    sys.exit(1 if total_err else 0)


if __name__ == "__main__":
    main()
