"""Initialize a new episode folder under episodes/<slug>/."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from _common import EPISODES_DIR


def slugify(text: str) -> str:
    slug = text.strip().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug).strip("-")
    if not slug:
        raise ValueError(f"Could not derive a valid slug from: {text!r}")
    return slug


def main() -> int:
    parser = argparse.ArgumentParser(description="Scaffold a new Owner Equation episode directory.")
    parser.add_argument("slug", help="Episode slug (e.g., ep01-cash-flow-trap).")
    args = parser.parse_args()

    slug = slugify(args.slug)
    ep_dir = EPISODES_DIR / slug
    subdirs = [
        ep_dir / "inputs" / "broll",
        ep_dir / "inputs" / "music",
        ep_dir / "inputs" / "sfx",
        ep_dir / "work" / "cards",
        ep_dir / "work" / "segments",
        ep_dir / "outputs",
    ]
    for d in subdirs:
        d.mkdir(parents=True, exist_ok=True)

    notes = ep_dir / "inputs" / "NOTES.md"
    if not notes.exists():
        notes.write_text(
            f"# Episode: {slug}\n\n"
            "Drop files into `inputs/`:\n"
            "- `voiceover.wav` (or `.mp3`, `.m4a`, `.flac`, `.aac`) — required\n"
            "- `broll/` — video clips and/or images\n"
            "- `script.txt` — optional reference script\n"
            "- `captions.srt` — optional supplied timestamps\n"
            "- `music/` — optional episode music track\n"
            "- `sfx/` — optional episode SFX\n",
            encoding="utf-8",
        )

    print(f"Episode ready: {ep_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
