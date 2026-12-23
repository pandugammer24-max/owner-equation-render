# The Owner Equation — Remotion v2.0 Cloud Video Pipeline

Upgraded **Remotion + React + TypeScript** automated YouTube post-production pipeline for **The Owner Equation** (`1920x1080`, `30fps`, `H.264`, `-14 LUFS`).

## What Changed in v2.0
- **Real Motion Graphics (`remotion/`):** Replaced flat static Pillow PNG cards with **Remotion v4** spring-animated React scenes, `@remotion/google-fonts` (**`Poppins ExtraBold`** + **`Inter`**), live counting numbers (`$0 → $884,000`), growing comparison bar charts, staggered slide-in lists, and drifting ambient depth backgrounds.
- **Photorealistic Cinema B-Roll:** Replaced repetitive 3D gold-glass metaphors with authentic 35mm cinema documentary stills + optional Pexels HD stock video support (`scripts/fetch_pexels.py` via `PEXELS_API_KEY`).
- **CapCut-Style Single-Line Pill Captions:** Crisp frosted dark glass pill (`2–4` words max, single line, `Poppins ExtraBold` with gold active-word pop) — **automatically hidden on every motion graphic card** to eliminate duplicate text clutter.
- **Lush Dark-Ambient Cinematic Music:** Pure-Python warm stereo evolving pad generator (`scripts/generate_ambient_music.py`) used automatically whenever `assets/music/` is empty — auto-ducked smoothly underneath the voiceover and mastered to **`-14.0 LUFS` / `-1.0 dBTP`**.
- **Clean Caption-Free Thumbnails:** `make_thumbnail.py` now pulls directly from clean `inputs/broll/` hero imagery via `--image` (never grabbing frames with burned-in captions).

## Render Architecture
- **Local:** Script, visuals/images, storyboard verification (plus local Edge-TTS once Python 3.11 is installed locally).
- **GitHub Actions (`render.yml`):** Remotion Chromium rendering + FFmpeg audio mastering + clean thumbnail + automated QA + 5 spot-check frames.
