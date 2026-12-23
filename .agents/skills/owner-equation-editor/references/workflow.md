# Detailed Workflow & Edge-Case Rules

This reference expands the cloud-first runbook in [SKILL.md](../SKILL.md). Heavy steps (`preflight.py`, `prepare_audio.py`, `align_transcript.py`, `probe_broll.py`, `validate_storyboard.py`, `render_cards.py`, `assemble_video.py`, `make_thumbnail.py`, `qa_check.py`) execute exclusively on **GitHub Actions** (`prepare.yml` and `render.yml`), never on the user's local PC.

## 0. Cloud Transfer Contract (Release Assets + Artifacts)

- **Inputs -> GitHub**: Pack `episodes/<slug>/inputs/` into uncompressed `inputs.tar` (`tar.exe -cf inputs.tar -C episodes/<slug>/inputs .`) and upload to ephemeral GitHub Release tag `ep-<slug>` (`gh release create/upload`). Supports up to `2 GB` per file with zero git history bloat.
- **`prepare.yml` outputs**:
  - `prepared-work.tar` uploaded to Release `ep-<slug>` (`voiceover_clean.wav` + metadata) so `render.yml` skips re-cleaning/re-transcribing.
  - `prepare-meta-<slug>` Artifact (tiny JSON/SRT/ASS files only) downloaded locally to `episodes/<slug>/work/` for storyboard authoring.
- **`render.yml` inputs & outputs**:
  - Downloads `inputs.tar`, `prepared-work.tar`, approved `storyboard.json`, and `packaging.md` from Release `ep-<slug>`.
  - Uploads `render-outputs-<slug>` Artifact containing `final.mp4`, `thumbnail.png`, `packaging.md`, `qa_report.json`, `storyboard.md`, and `qa_frames/frame_01..05.jpg`.
  - Optional `cleanup_release: true` deletes the ephemeral Release tag after artifact upload succeeds.

## 1. Input Discovery (`episodes/<slug>/inputs/`)

| Input | Required | Accepted Formats | Notes |
| --- | --- | --- | --- |
| Voiceover | Yes | `.wav`, `.mp3`, `.m4a`, `.flac`, `.aac` | First audio file matching `voiceover*` (or sole root audio file). Never modified in place. |
| B-roll / AI clips | No | `.mp4`, `.mov`, `.mkv`, `.webm`, `.png`, `.jpg`, `.jpeg`, `.webp` | Placed in `inputs/broll/`. If empty or partial, gaps become editorial cards. |
| Script | No | `script.txt`, `script.md` | Used for context, spelling accuracy, card stats/copy, and packaging. |
| Supplied captions | No | `captions.srt`, `transcript.srt`, `transcript.json` | Used only if duration matches `work/voiceover_clean.wav` within `0.5s`; otherwise warn and run local STT on cleaned audio. |
| Episode music | No | `inputs/music/*.{mp3,wav,m4a,flac}` | Overrides shared `assets/music/`. |
| Episode SFX | No | `inputs/sfx/*.{mp3,wav,m4a,flac}` | Supplements/overrides shared `assets/sfx/`. |

## 2. Audio Cleanup Before Alignment (Anti-Drift Rule)

Trimming silences *after* transcription breaks every caption and B-roll cut. Therefore:

1. `prepare_audio.py` converts raw VO to PCM `48kHz`, mono, `16-bit` WAV.
2. Applies high-pass filter (`80Hz`) to cut rumble, gentle silence removal (`silenceremove`) only for dead air longer than `0.55s` (leaving ~`0.18s` natural breathing gap so pacing stays human and doesn't sound robotic).
3. Writes `work/voiceover_clean.wav` and `work/audio_prep_report.json` recording raw duration, cleaned duration, and seconds removed.
4. `align_transcript.py` **always** measures against `work/voiceover_clean.wav`.
   - If a supplied SRT/JSON exists: check max end timestamp vs cleaned duration. If `abs(end - clean_dur) > 0.5s` (typical when SRT was timed to raw VO), log a `DRIFT_WARNING`, ignore the drifted timestamps for rendering (keep the text as glossary/reference), and run local Whisper (`faster-whisper` preferred, `openai-whisper` fallback) on `work/voiceover_clean.wav`.
   - Optional flag `--skip-trim` copies raw VO to `work/voiceover_clean.wav` without removing dead air if the user explicitly wants to keep supplied SRT timing verbatim.

## 3. Pacing & Timeline Construction (`work/storyboard.json`)

- **Target beat length**: `3.0s` to `6.0s`. Short hook beats may be `2.0s–3.0s`; complex chart cards may be up to `7.5s` only if flagged with `"pace_override": true` and approved at the gate.
- **Zero gaps, zero overlaps**: Segment `0` starts at `0.00`; each segment `i` has `start == prev.end` (tolerance `0.02s`); final segment ends at `voiceover_clean.wav` duration (tolerance `0.05s`).
- **Selecting visuals per beat**:
  1. Match voiceover line meaning to filenames/descriptions in `inputs/broll/`.
  2. Probe clip duration (`ffprobe`) and dimensions.
  3. **Aspect ratio mismatch** (`abs(w/h - 16/9) > 0.08`, e.g., `9:16`, `4:3`, `1:1`):
     - Set `"aspect_mode": "blur_pillarbox"`.
     - Renderer places a scaled, cropped, heavily blurred darkened copy filling `1920x1080` behind the sharp centered clip (fitted inside `1920x1080` without distortion).
  4. **Short clip** (`clip_usable_duration < beat_duration`):
     - Never freeze-frame and never slow-mo.
     - Trim the `broll` segment to `clip_usable_duration` (leaving a small `0.05s` safety margin if needed) and add a `card` segment immediately after for the remaining time.
     - Exception: if remaining gap `< 1.0s`, prefer either pulling the cut earlier onto the preceding card or replacing the whole beat with a card rather than flashing a sub-1-second card.
  5. **No matching clip**:
     - Create a `card` segment choosing the most informative layout: `title` (chapter/section opener), `stat` (single bold number/percentage/dollar amount), `chart` (bar comparison / growth line), `quote` (punchy principle/takeaway), or `list` (2–4 crisp bullets).
     - Keep on-screen text scannable (max ~12 words on `stat`/`title`, ~22 words on `quote`).
  6. **Still images** (`.png`, `.jpg`, `.jpeg`, `.webp`):
     - Allowed as `type: "image"` with subtle slow zoom (`motion: "zoom_in"` or `"zoom_out"`).
- **Audio & SFX cues**:
  - Choose background music path from `inputs/music/` first, else `assets/music/`. Put filename or relative path in `music.track`; leave `null` if none exists.
  - Auto-ducking: sidechain compressor drops music volume smoothly when voiceover speaks and swells gently during short pauses.
  - SFX cues (`whoosh`, `hit`, `riser`, `click`, `tick`) resolve from `inputs/sfx/` then `assets/sfx/`; missing SFX files emit a warning and are skipped without failing the render.

## 4. Approval Gate Checklist

Before stopping at Phase 3, verify:

- `validate_storyboard.py` returned exit code `0`.
- `work/storyboard.md` clearly lists:
  - Total cleaned VO duration vs raw duration
  - Segment count, average cut length, B-roll vs Card ratio
  - Every `blur_pillarbox` clip
  - Every short-clip split
  - Every card's type and headline text
  - Chapter timestamps
  - Music/SFX resolved paths or missing-asset warnings
  - Validation warnings (if any)

Wait for explicit user sign-off (`approved`, `looks good`, `render`, or requested edits). Apply requested edits, re-run `validate_storyboard.py`, and re-confirm only if the user asks to review again.

## 5. Audio Mastering Target

`assemble_video.py` runs two-pass FFmpeg `loudnorm` on the final mixed stereo `48kHz` track:
- Integrated loudness (`I`): `-14.0 LUFS`
- True peak (`TP`): `-1.0 dBTP`
- Loudness range (`LRA`): `11.0`
- Final encode: `AAC-LC`, `192k` bitrate, `48000 Hz`, stereo.

## 6. QA Thresholds (`outputs/qa_report.json`)

| Check | Pass | Warn | Fail |
| --- | --- | --- | --- |
| Resolution | `1920x1080` | — | Anything else |
| Frame rate | `30.0 fps` (`±0.05`) | — | Anything else |
| Video codec / pix_fmt | `h264` / `yuv420p` | — | Anything else |
| Audio codec / rate | `aac` / `48000 Hz` | — | Missing or wrong |
| Duration vs clean VO | `<= 0.5s` delta | `0.5s–1.5s` | `> 1.5s` |
| Loudness (integrated) | `-15.0` to `-13.0 LUFS` | `-16.0` to `-12.0` | Outside |
| True peak | `<= -0.5 dBTP` | `-0.5` to `0.0` | `> 0.0 dBTP` |
| Freeze / black frames | None (`> 1.5s`) | 1 short hit | `>= 2` or long black |
| Music / SFX | Present | Missing (soft-fail) | — |
| Thumbnail | `outputs/thumbnail.png` `1280x720` | Missing | — |
| Packaging | `outputs/packaging.md` non-empty | Missing | — |
