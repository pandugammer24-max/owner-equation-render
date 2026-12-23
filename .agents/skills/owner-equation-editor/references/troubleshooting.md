# Troubleshooting & Recovery

## GitHub Actions `HTTP 403` / Release Upload / Artifact Download Errors
- **Symptom**: `gh release upload` or `gh workflow run` fails with `403`, or `gh run download` fails with a `blob.core.windows.net` error.
- **Fix**:
  - Verify auth: `& $GH auth status` (ensure `repo` and `workflow` scopes are active; re-authenticate in **Plugins → GitHub → Accounts** if needed).
  - If `gh run download` hits a sandbox block on `blob.core.windows.net`, rerun that download command outside the sandbox.
  - Ensure workflow `permissions: contents: write` stays enabled in `.github/workflows/prepare.yml` and `render.yml`.

## `inputs.tar` missing or empty inside GitHub runner
- **Symptom**: `prepare.yml` fails at `gh release download` or `preflight.py` says `No voiceover audio found`.
- **Fix**: Verify `tar.exe -cf inputs.tar -C episodes/<slug>/inputs .` was run from inside `inputs/` (not wrapping an extra top-level folder), confirm the release tag matches `ep-<slug>`, and verify `voiceover.*` exists at the root of `inputs/`.

## `ffmpeg` / `ffprobe` missing from `PATH` (only relevant for local runs)
- **Symptom**: `preflight.py` reports `ffmpeg: MISSING` or `ffprobe: MISSING`.
- **Fix**: Default mode runs on GitHub Actions (`ubuntu-latest`) where FFmpeg is installed automatically in CI. For optional local testing on Windows: `winget install Gyan.FFmpeg`.

## `faster-whisper` / `whisper` not installed (no supplied SRT)
- **Symptom**: `align_transcript.py` exits reporting no local STT package.
- **Fix**:
  - Recommended fast local option: `pip install faster-whisper`
  - Alternative: `pip install openai-whisper`
  - Or supply `inputs/captions.srt` timed to the audio (with `--skip-trim` if timed to raw VO).
- **Note**: First run downloads the Whisper model weights (`small.en` or `base.en`).

## Supplied SRT duration does not match cleaned VO (`DRIFT_WARNING`)
- **Cause**: `inputs/captions.srt` was timed to raw VO before dead-air trimming.
- **Fix**:
  - Preferred: let `align_transcript.py` re-align locally against `work/voiceover_clean.wav` so cuts and captions stay locked.
  - Alternative: re-run `prepare_audio.py --skip-trim` only if you want zero silence removal and verbatim raw-VO timing.

## `Pillow` font not found / ugly fallback font
- **Symptom**: `preflight.py` warns brand font path does not exist, or cards render with tiny bitmap font.
- **Fix**:
  - Place `.ttf`/`.otf` fonts into `assets/fonts/` and update `fonts` in `resources/brand.json`.
  - Default Windows fonts (`segoeuib.ttf`, `segoeui.ttf`, `arialbd.ttf`) work out of the box once verified by `preflight.py`.

## FFmpeg `ass` filter path escaping error on Windows
- **Cause**: Windows drive letters (`F:\...`) and spaces break unescaped `ass='...'` filter strings.
- **Fix**: `assemble_video.py` escapes paths (`\` -> `/`, `:` -> `\:`, `'` -> `\'`) and runs with `cwd` set to the episode `work/` folder using a simple relative filename `captions.ass`. Never manually inline unescaped Windows paths into `-vf ass=`.

## Card text overlaps burned-in captions
- **Cause**: Card content exceeds safe zone or `caption_safe_bottom_px` in `brand.json` was lowered.
- **Fix**: Keep card text within word limits (`title` <= 12 words, `quote` <= 22 words, `list` <= 4 items), keep `layout.caption_safe_bottom_px >= 220`, and re-run `render_cards.py`.

## Loudness outside `-14 ± 1.0 LUFS`
- **Cause**: Very dynamic VO or heavy music stem throwing off single-pass normalization.
- **Fix**: `assemble_video.py` uses two-pass `loudnorm`. Re-check `qa_report.json` measured values, confirm `music.volume` in `brand.json`, and adjust `music_duck_threshold` / `gain_db` if voiceover peaks clip.
