# Episode Folder Template

Duplicate this folder (or run `init_episode.py <slug>`) for each episode:

- `inputs/`
  - `voiceover.wav` (or `.mp3`, `.m4a`, `.flac`, `.aac`) — required, never edited in place
  - `broll/` — video clips (`.mp4`, `.mov`, `.mkv`, `.webm`) and/or stills (`.png`, `.jpg`, `.webp`)
  - `script.txt` — optional script for spelling/context/cards
  - `captions.srt` — optional supplied timestamps (verified against cleaned VO; re-aligned if drifted)
  - `music/` — optional episode-specific music track (overrides `assets/music/`)
  - `sfx/` — optional episode-specific SFX (overrides `assets/sfx/`)
- `work/` — generated intermediates (`voiceover_clean.wav`, `transcript.json`, `storyboard.json`, `storyboard.md`, `captions.ass`, `cards/`, `segments/`)
- `outputs/` — final deliverables (`final.mp4`, `thumbnail.png`, `packaging.md`, `qa_report.json`)
