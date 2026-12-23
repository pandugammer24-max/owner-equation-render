"""Optional Pexels HD stock video fetcher (activated only when PEXELS_API_KEY env var is set)."""

from __future__ import annotations

import argparse
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path


def fetch_pexels_clip(query: str, out_path: Path, api_key: str, min_duration: int = 5) -> bool:
    url = (
        "https://api.pexels.com/videos/search?"
        + urllib.parse.urlencode({"query": query, "orientation": "landscape", "per_page": 8, "size": "medium"})
    )
    req = urllib.request.Request(url, headers={"Authorization": api_key, "User-Agent": "owner-equation-editor/2.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    for video in data.get("videos", []):
        if video.get("duration", 0) < min_duration:
            continue
        files = sorted(
            [f for f in video.get("video_files", []) if f.get("width", 0) >= 1280 and f.get("file_type") == "video/mp4"],
            key=lambda x: abs(x.get("width", 0) - 1920),
        )
        if not files:
            continue
        mp4_url = files[0]["link"]
        out_path.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(mp4_url, str(out_path))
        print(f"Downloaded Pexels clip '{query}' -> {out_path.name} ({files[0]['width']}x{files[0]['height']})")
        return True
    print(f"[WARN] No Pexels HD clip found for '{query}'.")
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch a free landscape HD stock video from Pexels API.")
    parser.add_argument("--query", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--min-duration", type=int, default=5)
    args = parser.parse_args()

    api_key = os.environ.get("PEXELS_API_KEY", "").strip()
    if not api_key:
        print("PEXELS_API_KEY not set — skipping stock video download.")
        return 0
    fetch_pexels_clip(args.query, Path(args.out), api_key, args.min_duration)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
