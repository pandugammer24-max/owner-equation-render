"""Probe all media files in episodes/<slug>/inputs/broll/ and write work/media_manifest.json."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from _common import (
    IMAGE_EXTS,
    VIDEO_EXTS,
    ensure_cmd,
    is_aspect_mismatch,
    json_dump,
    load_brand,
    probe_media,
    resolve_episode,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Probe episode B-roll clips and images.")
    parser.add_argument("--episode", required=True, help="Episode path or slug.")
    args = parser.parse_args()

    if not ensure_cmd("ffprobe"):
        raise RuntimeError("ffprobe not found on PATH.")

    ep_dir = resolve_episode(args.episode)
    broll_dir = ep_dir / "inputs" / "broll"
    work_dir = ep_dir / "work"
    brand = load_brand()
    vid = brand["video"]
    tw, th = int(vid["width"]), int(vid["height"])
    ar_tol = float(vid.get("aspect_tolerance", 0.08))

    items: list[dict[str, Any]] = []
    if broll_dir.is_dir():
        for p in sorted(broll_dir.iterdir()):
            if not p.is_file():
                continue
            ext = p.suffix.lower()
            if ext not in (VIDEO_EXTS | IMAGE_EXTS):
                continue
            kind = "image" if ext in IMAGE_EXTS else "broll"
            info = probe_media(p)
            mismatch = is_aspect_mismatch(info["width"], info["height"], tw, th, ar_tol)
            items.append(
                {
                    "filename": p.name,
                    "kind": kind,
                    "width": info["width"],
                    "height": info["height"],
                    "duration_sec": round(info["duration"], 3) if kind == "broll" else None,
                    "fps": round(info["fps"], 3) if kind == "broll" else None,
                    "video_codec": info["video_codec"],
                    "has_audio": info["has_audio"],
                    "aspect_mismatch": mismatch,
                    "recommended_aspect_mode": "blur_pillarbox" if mismatch else "native",
                }
            )

    manifest = {
        "episode": ep_dir.name,
        "target_resolution": f"{tw}x{th}",
        "aspect_tolerance": ar_tol,
        "count": len(items),
        "items": items,
    }
    out_path = work_dir / "media_manifest.json"
    json_dump(out_path, manifest)
    print(f"Probed {len(items)} B-roll/image asset(s) -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
