---
name: owner-equation-editor
description: >-
  Cloud-first automated YouTube video editing and post-production runbook for
  "The Owner Equation" (16:9, 1080p, 30fps, English, Clean Minimalist Finance).
  Uses ChatGPT/Claude web prompt handoff for scripts, generates Sleek 3D
  minimalist conceptual images locally via `image-generator`, synthesizes
  voiceover (Edge-TTS) and renders final MP4 + captions + cards + thumbnail + QA
  exclusively on GitHub Actions, enforces strict storyboard verification before
  rendering, and downloads final outputs via `gh run download`.
---

# Owner Equation Editor (Hybrid Local 3D Images + GitHub Cloud Voice & Render)

Automated long-form YouTube runbook for **The Owner Equation** (`1920x1080`, `30fps`, `H.264` MP4, English, **Clean Minimalist Finance** style with subtle dot grids, clean charts, `0.25s` smooth dissolve/slide transitions, bottom subtitles with active gold word highlight, and `-14 LUFS` master).

> **Split Execution Rule:**
> - **Here (local):** Script prompt handoff ([script-prompt.md](./references/script-prompt.md)), **Sleek 3D minimalist conceptual image generation** (`image-generator` subagent -> `inputs/broll/`), strict storyboard authoring & visual verification, `tar.exe` packing, `gh` orchestration, and final artifact presentation.
> - **GitHub Actions (`pandugammer24-max/owner-equation-render`):** **Edge-TTS voiceover generation** (`en-US-ChristopherNeural` default), audio cleanup, exact word-level alignment (Edge-TTS boundaries or `faster-whisper` fallback), B-roll probing, card rendering, FFmpeg assembly, burned-in ASS captions, `-14 LUFS` mastering, `1280x720` Pillow thumbnail, and automated QA. **NEVER run FFmpeg/Whisper/Python rendering locally.**

## Hard Contract (Never Violate)

1. **Zero local heavy load.** Never install or run FFmpeg, Whisper, or MP4 rendering on the user's PC.
2. **Never commit episode media to git.** Transfer `inputs.tar`, `prepared-work.tar`, `storyboard.json`, and `packaging.md` via ephemeral GitHub **Release assets** (`ep-<slug>`, up to `2 GB`/file). `.gitignore` ignores `episodes/*` (except `_template/`).
3. **Clean audio / exact TTS timing first.** If `inputs/script.txt` is supplied without `voiceover.*`, `prepare.yml` runs **Edge-TTS** and preserves exact word boundaries (`--skip-trim`). If raw `voiceover.*` is supplied, it trims dead air/breaths first, then aligns against `voiceover_clean.wav` (re-aligning via Whisper if supplied SRT drifts `> 0.5s`).
4. **Images generated HERE before approval.** Generate all planned **Sleek 3D minimalist conceptual** `16:9` images via `image-generator` (dark matte smoked glass, brushed gold `#D4A853`, `#0B0D10` studio background, zero text/letters/numbers/watermarks), save into `episodes/<slug>/inputs/broll/`, and inspect every image with `read_file`.
5. **Mandatory strict storyboard verification gate.** STOP **once** before `render.yml`. Present `work/storyboard.md`, verification checklist, and previews/links for **every** generated 3D image. Wait for explicit approval before dispatching `render.yml`.
6. **No freeze-frames, no slow-mo, no stretched clips.**
   - Non-16:9 clips (e.g., `9:16`) -> `aspect_mode: "blur_pillarbox"`.
   - Short clips -> trim to natural length and cover remainder with a Clean Minimalist Finance card (`title`, `stat`, `chart`, `quote`, or `list`).
   - Missing B-roll -> use a locally generated 3D conceptual image or Clean Minimalist Finance card.
7. **Dynamic pacing.** Visual change every **3–6 seconds** (override only with `pace_override: true` approved at the gate).
8. **Soft-fail missing music/SFX.** Check `inputs/` then shared `assets/music/` and `assets/sfx/`. If empty, render voiceover-only and record a warning in `outputs/qa_report.json`.
9. **Public-repo notice.** `pandugammer24-max/owner-equation-render` is **public** (unlimited free minutes, 4-core runner). Remind the user before uploading any private footage and offer `cleanup_release: true` to delete the ephemeral release after outputs download.

## Local Folder Layout

```text
episodes/<slug>/
├── inputs/    # script.txt (for Edge-TTS) and/or voiceover.*, broll/ (incl. local 3D PNGs), captions.srt, music/, sfx/
├── work/      # downloaded prepare-meta, inputs.tar, storyboard.json, storyboard.md
└── outputs/   # downloaded render artifact: final.mp4, thumbnail.png, packaging.md, qa_report.json, storyboard.md, qa_frames/
```

## GitHub CLI Invocation (Windows)

```powershell
$GH = "C:\Users\Azhar arshad\.gemini\config\plugins\github\skills\github\scripts\gh.cmd"
$REPO = "pandugammer24-max/owner-equation-render"
```
Confirm auth via `& $GH auth status`. Before running visible GitHub writes (`gh release create/upload`, `gh workflow run`, `gh release delete`), tell the user what you are about to run.

## Runbook Steps

### Phase 1 — Script Handoff & Initial Upload

1. If the user doesn't have a script yet, give them the tuned prompt from [script-prompt.md](./references/script-prompt.md) so they can generate it on **chatgpt.com** or **claude.ai** (zero API cost) and save it to `episodes/<slug>/inputs/script.txt`.
2. Scaffold `episodes/<slug>/inputs/{broll,music,sfx}`, `work/`, and `outputs/`.
3. Pack `inputs/` without recompression and upload to ephemeral release `ep-<slug>`:
   ```powershell
   tar.exe -cf "episodes\<slug>\work\inputs.tar" -C "episodes\<slug>\inputs" .
   & $GH release create "ep-<slug>" "episodes\<slug>\work\inputs.tar" -R $REPO --title "Episode <slug> inputs" --notes "Temporary render inputs for <slug>"
   ```

### Phase 2 — Cloud Voice + Audio Prep + Probe (`prepare.yml`)

1. Dispatch `prepare.yml` (generates Edge-TTS voiceover if no `voiceover.*` supplied, cleans audio, aligns word-level timestamps, probes B-roll):
   ```powershell
   & $GH workflow run prepare.yml -R $REPO `
     -f episode="<slug>" `
     -f tts_voice="en-US-ChristopherNeural" `
     -f tts_rate="+0%"
   ```
2. Watch the run (`& $GH run list -R $REPO --workflow prepare.yml --limit 3`, then `& $GH run watch <run-id> -R $REPO`). On failure, inspect `--log-failed`.
3. Download **only the tiny metadata artifact**:
   ```powershell
   & $GH run download <run-id> -R $REPO -n "prepare-meta-<slug>" -D "episodes\<slug>\work"
   ```

### Phase 3 — Local 3D Image Generation + Strict Storyboard Verification -> APPROVAL GATE

1. Read `work/audio_prep_report.json`, `work/transcript.json`, and `work/media_manifest.json`.
2. Draft `episodes/<slug>/work/storyboard.json` following [storyboard.schema.json](./resources/storyboard.schema.json), [workflow.md](./references/workflow.md), and [brand-and-cards.md](./references/brand-and-cards.md):
   - Exact continuous coverage `0.00s` -> cleaned VO duration (`<= 0.05s` gap/overlap tolerance).
   - Dynamic `3–6s` beats mixing: Clean Minimalist Finance cards (`title`, `stat`, `chart`, `quote`, `list`), supplied B-roll (`blur_pillarbox` if non-16:9), and planned **Sleek 3D minimalist conceptual** images.
   - Never freeze or slow-mo short clips; split excess time onto a card or generated 3D image.
3. **Generate planned 3D images right here** using the `image-generator` subagent:
   - Append the `image_style.prompt_suffix` from [brand.json](./resources/brand.json) to every brief (dark matte smoked glass, brushed gold `#D4A853`, `#0B0D10` studio background, `16:9`, zero text/letters/numbers/logos).
   - Copy/save final PNGs into `episodes/<slug>/inputs/broll/<seg_id>.png`.
   - **Visually inspect every generated PNG with `read_file`** — regenerate any image that contains garbled text, neon clutter, wrong mood, or bad framing!
4. Write `episodes/<slug>/work/storyboard.md` and run a **strict verification checklist**:
   - Exact timeline coverage (`0.00s` -> `duration_sec`), zero gaps/overlaps
   - Beat pacing (`3–6s` average, every exception explicitly listed)
   - Zero short B-roll clips exceeding natural `duration_sec`
   - Every non-16:9 clip explicitly marked `blur_pillarbox`
   - Card word counts scannable (safe `220px` bottom clearance for captions)
   - Chapters start at `00:00`, `>= 3` chapters, `>= 10s` spacing
   - Every generated 3D image inspected & free of baked-in text/glitches
   - Music/SFX availability or explicit soft-fail warning
   - Proposed thumbnail `headline` (2–4 words) + `kicker`
5. **STOP HERE.** Present `work/storyboard.md` + verification checklist + generated 3D image previews/links and wait for explicit user approval.

### Phase 4 — Refresh `inputs.tar` & Cloud Render (`render.yml`)

After explicit approval, run straight through:

1. Repack `inputs/` (so all newly generated local 3D PNGs are included!) into `work/inputs.tar`.
2. Draft `episodes/<slug>/outputs/packaging.md` using [packaging.md](./references/packaging.md) (5 titles, hook text options, AI thumbnail prompt, description + exact chapters from `storyboard.json`, tags, pinned comment).
3. Upload refreshed `inputs.tar`, approved `storyboard.json`, and `packaging.md` to release `ep-<slug>`:
   ```powershell
   & $GH release upload "ep-<slug>" "episodes\<slug>\work\inputs.tar" "episodes\<slug>\work\storyboard.json" "episodes\<slug>\outputs\packaging.md" -R $REPO --clobber
   ```
4. Dispatch `render.yml`:
   ```powershell
   & $GH workflow run render.yml -R $REPO `
     -f episode="<slug>" `
     -f thumb_headline="<HOOK>" `
     -f thumb_kicker="<KICKER>" `
     -f cleanup_release=false
   ```
   (`render.yml` runs `validate_storyboard.py` FIRST and aborts before rendering if anything fails strict verification.)
5. Watch the run via `& $GH run watch <run-id> -R $REPO`.

### Phase 5 — Download Outputs & Verify Visually Here

1. Download the rendered outputs artifact:
   ```powershell
   & $GH run download <run-id> -R $REPO -n "render-outputs-<slug>" -D "episodes\<slug>\outputs"
   ```
2. Read `outputs/qa_report.json` and visually inspect `outputs/thumbnail.png` + `outputs/qa_frames/*.jpg` via `read_file`.
3. Present clickable links to `final.mp4`, `thumbnail.png`, `packaging.md`, `qa_report.json`, and `storyboard.md`, summarize QA checks/warnings, and ask whether to delete the public ephemeral release `ep-<slug>`.

## References

- ChatGPT / Claude scriptwriting prompt: [script-prompt.md](./references/script-prompt.md)
- Detailed workflow, sync & QA thresholds: [workflow.md](./references/workflow.md)
- Clean Minimalist Finance visual system, dot grids, 3D images & captions: [brand-and-cards.md](./references/brand-and-cards.md)
- Packaging, chapters & thumbnail spec: [packaging.md](./references/packaging.md)
- Troubleshooting & recovery: [troubleshooting.md](./references/troubleshooting.md)
