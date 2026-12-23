# Shared Workspace Assets

Drop reusable assets here so every episode under `episodes/<slug>/` can pick them up automatically:

- `assets/music/` — Royalty-free dark editorial background tracks (`.mp3`, `.wav`, `.m4a`, `.flac`). Keep files under ~`50 MB` each because shared assets live in git and are pulled automatically by GitHub Actions. Episode-local files in `episodes/<slug>/inputs/music/` take priority. If both folders are empty, the pipeline soft-fails cleanly with a QA warning and renders voiceover-only.
- `assets/sfx/` — Subtle transition/impact sound effects (`.mp3`, `.wav`, `.m4a`, `.flac`), named cleanly (e.g., `whoosh.wav`, `hit.wav`, `riser.wav`, `tick.wav`).
- `assets/fonts/` — Optional custom brand fonts (`.ttf`/`.otf`, e.g., `Inter-Bold.ttf`, `Inter-Regular.ttf`). Update `.agents/skills/owner-equation-editor/resources/brand.json` after adding them.
