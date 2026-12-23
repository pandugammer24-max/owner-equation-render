"""Preflight environment and episode input checker for owner-equation-editor."""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

from _common import (
    ASSETS_DIR,
    AUDIO_EXTS,
    IMAGE_EXTS,
    VIDEO_EXTS,
    ensure_cmd,
    find_supplied_transcript,
    find_voiceover,
    font_candidates,
    load_brand,
    resolve_episode,
    run_cmd,
)


def has_module(mod: str) -> bool:
    return importlib.util.find_spec(mod) is not None


def check_tool_version(name: str) -> tuple[bool, str]:
    path = ensure_cmd(name)
    if not path:
        return False, "MISSING from PATH"
    proc = run_cmd([name, "-version"], check=False)
    first_line = (proc.stdout or proc.stderr or "").splitlines()
    ver = first_line[0] if first_line else path
    return True, f"{path} ({ver})"


def main() -> int:
    parser = argparse.ArgumentParser(description="Preflight check for The Owner Equation pipeline.")
    parser.add_argument("--episode", help="Episode folder path or slug (optional).")
    args = parser.parse_args()

    blockers: list[str] = []
    warnings: list[str] = []

    print("=== Environment Checks ===")
    py_exe = sys.executable
    py_ver = sys.version.split()[0]
    print(f"Python: {py_ver} ({py_exe})")
    if "windowsapps" in py_exe.lower():
        warnings.append("Python appears to run from WindowsApps alias; verify a real Python 3.10+ install.")
    if sys.version_info < (3, 10):
        blockers.append(f"Python >= 3.10 required, found {py_ver}.")

    for tool in ("ffmpeg", "ffprobe"):
        ok, info = check_tool_version(tool)
        print(f"{tool}: {'OK' if ok else 'MISSING'} — {info}")
        if not ok:
            blockers.append(f"{tool} missing from PATH (Windows: winget install Gyan.FFmpeg).")

    pil_ok = has_module("PIL")
    tts_ok = has_module("edge_tts")
    fw_ok = has_module("faster_whisper")
    ow_ok = has_module("whisper")
    print(f"Pillow (PIL): {'OK' if pil_ok else 'MISSING'}")
    print(f"edge-tts: {'OK' if tts_ok else 'missing (required if no voiceover audio supplied)'}")
    print(f"faster-whisper: {'OK' if fw_ok else 'missing (optional if SRT or Edge-TTS used)'}")
    print(f"openai-whisper: {'OK' if ow_ok else 'missing (optional fallback)'}")
    if not pil_ok:
        blockers.append("Pillow not installed (pip install Pillow).")

    brand = load_brand()
    print("\n=== Brand Fonts ===")
    for role in brand.get("fonts", {}):
        if role == "ass_font_name":
            continue
        cands = font_candidates(brand, role)
        found = next((c for c in cands if Path(c).is_file()), None)
        print(f"  {role}: {'OK' if found else 'MISSING'} — {found or cands}")
        if not found:
            warnings.append(f"No brand font file found for '{role}' (checked {len(cands)} candidate(s)).")

    print("\n=== Shared Assets ===")
    for sub in ("music", "sfx"):
        folder = ASSETS_DIR / sub
        count = sum(1 for p in folder.iterdir() if p.is_file() and p.suffix.lower() in AUDIO_EXTS) if folder.is_dir() else 0
        print(f"  assets/{sub}: {count} file(s)")
        if count == 0:
            warnings.append(f"Shared assets/{sub}/ is empty (soft-fail allowed unless episode supplies {sub}).")

    if args.episode:
        ep_dir = resolve_episode(args.episode)
        inputs_dir = ep_dir / "inputs"
        print(f"\n=== Episode Inputs: {ep_dir} ===")
        if not inputs_dir.is_dir():
            blockers.append(f"Episode inputs directory not found: {inputs_dir}")
        else:
            vo = find_voiceover(inputs_dir)
            script_found = any((inputs_dir / n).is_file() for n in ("script.txt", "script.md"))
            print(f"  voiceover: {vo.name if vo else 'none (will generate via Edge-TTS if script present)'}")
            print(f"  script: {'present' if script_found else 'none'}")
            if not vo and not script_found:
                blockers.append(
                    f"Neither voiceover.* nor script.txt/script.md found in {inputs_dir}."
                )
            elif not vo and script_found and not tts_ok:
                blockers.append("Script found without voiceover.*, but edge-tts is not installed.")

            broll_dir = inputs_dir / "broll"
            broll_files = (
                [p for p in broll_dir.iterdir() if p.is_file() and p.suffix.lower() in (VIDEO_EXTS | IMAGE_EXTS)]
                if broll_dir.is_dir()
                else []
            )
            print(f"  broll clips/images: {len(broll_files)}")
            if not broll_files:
                warnings.append("inputs/broll/ is empty — visuals will use 3D generated images / minimalist cards.")

            supplied_tr = find_supplied_transcript(inputs_dir)
            print(f"  supplied transcript/SRT: {supplied_tr.name if supplied_tr else 'none'}")
            if vo and not supplied_tr and not (fw_ok or ow_ok):
                blockers.append(
                    "Supplied voiceover has no SRT/JSON transcript and neither faster-whisper nor openai-whisper is installed."
                )
            elif vo and supplied_tr and not (fw_ok or ow_ok):
                warnings.append(
                    "No local Whisper installed: if supplied SRT drifts from cleaned VO, use --skip-trim or install faster-whisper."
                )

            for sub in ("music", "sfx"):
                ep_sub = inputs_dir / sub
                cnt = sum(1 for p in ep_sub.iterdir() if p.is_file() and p.suffix.lower() in AUDIO_EXTS) if ep_sub.is_dir() else 0
                print(f"  episode {sub}: {cnt} file(s)")

    print("\n=== Summary ===")
    if warnings:
        for w in warnings:
            print(f"  [WARN] {w}")
    if blockers:
        for b in blockers:
            print(f"  [BLOCKER] {b}")
        print("\nPreflight FAILED.")
        return 1

    print("Preflight PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
