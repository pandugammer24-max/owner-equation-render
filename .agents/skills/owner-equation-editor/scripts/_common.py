"""Shared utilities for The Owner Equation video editing pipeline."""

from __future__ import annotations

import json
import math
import shutil
import subprocess
from pathlib import Path
from typing import Any

SKILL_DIR = Path(__file__).resolve().parent.parent
RESOURCES_DIR = SKILL_DIR / "resources"
BRAND_PATH = RESOURCES_DIR / "brand.json"

AUDIO_EXTS = {".wav", ".mp3", ".m4a", ".flac", ".aac", ".ogg"}
VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def find_workspace_root() -> Path:
    """Locate the workspace root containing `.agents/` or `episodes/`."""
    cur = SKILL_DIR
    for parent in [cur, *cur.parents]:
        if (parent / ".agents").is_dir() and (parent / "episodes").is_dir():
            return parent
    # Fallback: .agents/skills/<name> -> 3 levels up
    return SKILL_DIR.parents[2]


WORKSPACE_ROOT = find_workspace_root()
ASSETS_DIR = WORKSPACE_ROOT / "assets"
EPISODES_DIR = WORKSPACE_ROOT / "episodes"


def load_brand() -> dict[str, Any]:
    with BRAND_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def resolve_episode(episode_arg: str) -> Path:
    p = Path(episode_arg)
    if not p.is_absolute():
        candidate = WORKSPACE_ROOT / p
        if candidate.exists():
            p = candidate
        elif (EPISODES_DIR / episode_arg).exists():
            p = EPISODES_DIR / episode_arg
        else:
            p = candidate
    return p.resolve()


def ensure_cmd(name: str) -> str | None:
    return shutil.which(name)


def run_cmd(
    args: list[str],
    cwd: Path | None = None,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(
        args,
        cwd=str(cwd) if cwd else None,
        text=True,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    if check and proc.returncode != 0:
        cmd_str = " ".join(args)
        raise RuntimeError(
            f"Command failed (exit {proc.returncode}): {cmd_str}\n"
            f"STDOUT:\n{proc.stdout[-2000:]}\n"
            f"STDERR:\n{proc.stderr[-3000:]}"
        )
    return proc


def probe_media(path: Path) -> dict[str, Any]:
    """Return structured media metadata via ffprobe."""
    if not ensure_cmd("ffprobe"):
        raise RuntimeError("ffprobe not found on PATH.")
    proc = run_cmd(
        [
            "ffprobe",
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(path),
        ]
    )
    data = json.loads(proc.stdout or "{}")
    fmt = data.get("format", {})
    streams = data.get("streams", [])
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    duration = 0.0
    if fmt.get("duration") is not None:
        try:
            duration = float(fmt["duration"])
        except ValueError:
            duration = 0.0
    elif v_stream and v_stream.get("duration") is not None:
        duration = float(v_stream["duration"])

    fps = 0.0
    if v_stream:
        rate_str = v_stream.get("avg_frame_rate") or v_stream.get("r_frame_rate") or "0/1"
        if "/" in rate_str:
            num_s, den_s = rate_str.split("/", 1)
            num, den = float(num_s), float(den_s)
            fps = num / den if den else 0.0
        else:
            fps = float(rate_str)

    return {
        "path": str(path),
        "duration": duration,
        "has_video": v_stream is not None,
        "has_audio": a_stream is not None,
        "width": int(v_stream.get("width", 0)) if v_stream else 0,
        "height": int(v_stream.get("height", 0)) if v_stream else 0,
        "fps": fps,
        "video_codec": v_stream.get("codec_name") if v_stream else None,
        "pix_fmt": v_stream.get("pix_fmt") if v_stream else None,
        "audio_codec": a_stream.get("codec_name") if a_stream else None,
        "sample_rate": int(a_stream.get("sample_rate", 0)) if a_stream and a_stream.get("sample_rate") else 0,
        "channels": int(a_stream.get("channels", 0)) if a_stream and a_stream.get("channels") else 0,
    }


def find_voiceover(inputs_dir: Path) -> Path | None:
    if not inputs_dir.is_dir():
        return None
    matches = sorted(
        p for p in inputs_dir.iterdir()
        if p.is_file() and p.suffix.lower() in AUDIO_EXTS and p.stem.lower().startswith("voiceover")
    )
    if matches:
        return matches[0]
    root_audio = sorted(
        p for p in inputs_dir.iterdir()
        if p.is_file() and p.suffix.lower() in AUDIO_EXTS
    )
    return root_audio[0] if len(root_audio) == 1 else None


def find_supplied_transcript(inputs_dir: Path) -> Path | None:
    for name in ("captions.srt", "transcript.srt", "transcript.json"):
        p = inputs_dir / name
        if p.is_file():
            return p
    return None


def find_broll_file(ep_dir: Path, source: str) -> Path | None:
    p = Path(source)
    if p.is_absolute() and p.is_file():
        return p
    candidates = [
        ep_dir / "inputs" / "broll" / source,
        ep_dir / "inputs" / source,
        ep_dir / source,
    ]
    for c in candidates:
        if c.is_file():
            return c
    return None


def find_music(ep_dir: Path, specified: str | None = None) -> Path | None:
    if specified:
        p = Path(specified)
        if p.is_absolute() and p.is_file():
            return p
        for base in (ep_dir / "inputs" / "music", ASSETS_DIR / "music", ep_dir):
            cand = base / specified
            if cand.is_file():
                return cand
    for folder in (ep_dir / "inputs" / "music", ASSETS_DIR / "music"):
        if folder.is_dir():
            tracks = sorted(
                f for f in folder.iterdir()
                if f.is_file() and f.suffix.lower() in AUDIO_EXTS
            )
            if tracks:
                return tracks[0]
    return None


def find_sfx(ep_dir: Path, cue: str) -> Path | None:
    cue_l = cue.lower().strip()
    cue_stem = Path(cue_l).stem
    for folder in (ep_dir / "inputs" / "sfx", ASSETS_DIR / "sfx"):
        if not folder.is_dir():
            continue
        files = sorted(
            f for f in folder.iterdir()
            if f.is_file() and f.suffix.lower() in AUDIO_EXTS
        )
        # Exact name or stem match first
        for f in files:
            if f.name.lower() == cue_l or f.stem.lower() == cue_stem:
                return f
        # Prefix match (e.g., whoosh_soft.wav for cue "whoosh")
        for f in files:
            if f.stem.lower().startswith(cue_stem):
                return f
    return None


def hex_to_rgb(hex_str: str) -> tuple[int, int, int]:
    h = hex_str.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def format_chapter_time(sec: float) -> str:
    total = max(0, int(round(sec)))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    if h > 0:
        return f"{h:d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def format_srt_time(sec: float) -> str:
    sec = max(0.0, sec)
    ms_total = int(round(sec * 1000))
    h, rem = divmod(ms_total, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def format_ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    cs_total = int(round(sec * 100))
    h, rem = divmod(cs_total, 360_000)
    m, rem = divmod(rem, 6000)
    s, cs = divmod(rem, 100)
    return f"{h:d}:{m:02d}:{s:02d}.{cs:02d}"


def is_aspect_mismatch(width: int, height: int, target_w: int = 1920, target_h: int = 1080, tol: float = 0.08) -> bool:
    if width <= 0 or height <= 0:
        return False
    src_ar = width / height
    dst_ar = target_w / target_h
    return abs(src_ar - dst_ar) > tol


def font_candidates(brand: dict[str, Any], *roles: str) -> list[str]:
    """Return ordered font file paths across roles, prioritizing workspace assets/fonts/."""
    out: list[str] = []
    fonts_cfg = brand.get("fonts", {})
    for role in roles:
        val = fonts_cfg.get(role)
        if isinstance(val, list):
            for entry in val:
                p = Path(str(entry))
                out.append(str(p if p.is_absolute() else (WORKSPACE_ROOT / p)))
        elif isinstance(val, str) and val:
            p = Path(val)
            out.append(str(p if p.is_absolute() else (WORKSPACE_ROOT / p)))
    return out


def load_pil_font(preferred_paths: list[str], size: int) -> Any:
    from PIL import ImageFont

    for fp in preferred_paths:
        if fp and Path(fp).is_file():
            return ImageFont.truetype(fp, size=size)
    return ImageFont.load_default()


def json_dump(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def json_load(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def is_finite_number(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(val)
