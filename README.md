# The Owner Equation — Cloud Video Editing Pipeline

Automated, zero-local-load YouTube post-production pipeline for **The Owner Equation** (`16:9`, `1080p`, `30fps`, English, **Clean Minimalist Finance** style).

## How It Works

1. **Script:** Drafted via ChatGPT or Claude web handoff (see [script-prompt.md](.agents/skills/owner-equation-editor/references/script-prompt.md)) and saved to `episodes/<slug>/inputs/script.txt`.
2. **Voiceover & Alignment (`prepare.yml` on GitHub Actions):** Synthesizes English neural audio with **Edge-TTS** (`en-US-ChristopherNeural`) and exact word-level timestamps — or cleans supplied `voiceover.*` and aligns via SRT/`faster-whisper`.
3. **3D Minimalist Images (local):** Generated in Antigravity via `image-generator` (dark matte glass, brushed gold `#D4A853`, `#0B0D10` studio bg, zero text) into `episodes/<slug>/inputs/broll/`.
4. **Strict Storyboard Gate:** Full cut sheet (`storyboard.md`), automated checks, and visual inspection of every generated image before rendering.
5. **Render, Thumbnail & QA (`render.yml` on GitHub Actions):** Validates storyboard strictly, renders dot-grid minimalist cards, assembles `1080p` `30fps` MP4 with `0.25s` dissolve/slide transitions, burned-in gold-highlight captions, auto-ducked music, SFX, `-14 LUFS` master, `1280x720` Pillow thumbnail, and QA report + spot-check frames.

> Raw media and rendered MP4s never enter git history (`.gitignore` excludes `episodes/*`). Heavy files transfer via ephemeral GitHub Releases (`ep-<slug>`) and Actions Artifacts.

## Folder Structure

- `.agents/skills/owner-equation-editor/` — Skill runbook, `brand.json`, schema, references, and Python scripts
- `.github/workflows/` — `prepare.yml` and `render.yml`
- `assets/` — Shared music, SFX, and optional custom fonts (keep individual files `< 50 MB`)
- `episodes/_template/` — Episode directory layout (`inputs/`, `work/`, `outputs/`)
