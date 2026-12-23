# Packaging & Thumbnail Specification

Every completed episode writes two packaging deliverables into `episodes/<slug>/outputs/`:

1. `outputs/thumbnail.png` — `1280x720` PNG generated locally by [make_thumbnail.py](../scripts/make_thumbnail.py) using Pillow + the best sharp/high-contrast video frame (or dark editorial backdrop if preferred).
2. `outputs/packaging.md` — structured metadata pack ready to paste into YouTube Studio (plus a detailed AI thumbnail prompt if the creator wants to generate a cinematic background externally).

## Thumbnail Design Rules (Pillow + Best Frame)

- **Canvas**: `1280x720`, PNG, crisp editorial dark grade.
- **Text**: `2–4` punchy words max (`headline`), optional tiny uppercase `kicker` pill above. Never duplicate the video title word-for-word.
- **Layout**: Strong dark gradient scrim on the left (`rgba(11,13,16,0.92)` fading right) so headline text reads instantly even at mobile size (`168px` wide preview); focal frame sits cleanly on the right.
- **Palette**: Strictly match `brand.json` (`#F5F3EE` white, `#D4A853` gold accent word/pill, `#0B0D10` dark scrim).
- **Frame selection**: `make_thumbnail.py` samples candidate frames from `outputs/final.mp4` (avoiding blank/fade edges and caption-heavy moments), picks the highest sharpness/contrast frame automatically (or uses `--frame-time <sec>` if you want an exact moment).

## `outputs/packaging.md` Required Sections

```markdown
# Packaging — <Episode Title>

## 1. Title Options (5)
1. ... (curiosity / contrarian angle)
2. ... (specific number / equation angle)
3. ... (mistake / cost angle)
4. ... (direct breakdown angle)
5. ... (short punchy angle)

## 2. Thumbnail Hook Text Options (3–5)
- `HOOK 1` (used in `outputs/thumbnail.png`)
- `HOOK 2`
- `HOOK 3`

## 3. AI Thumbnail Prompt (for Kling AI / Image Generator)
- **Aspect ratio**: 16:9 (`1280x720`+)
- **Visual prompt**: <Detailed dark editorial composition matching brand palette, clear negative space on left for 2–4 word gold/white headline, no baked-in gibberish text, photorealistic high-contrast lighting>
- **Negative prompt / avoid**: <Clutter, stock-photo smiles, neon colors, unreadable text, watermarks>

## 4. YouTube Description
<2-line strong hook matching the intro>

<Short 2–3 sentence summary of what the viewer learns>

### Chapters
00:00 Intro
MM:SS <Chapter from storyboard.json>
...

## 5. Tags (10–15)
<comma-separated relevant keywords>

## 6. Pinned Comment
<Open-ended question tied to the episode's core equation to spark comments>
```

## Chapter Rules

- First chapter **must** start at `00:00`.
- Minimum 3 chapters; each chapter at least `10s` long (YouTube requirement).
- Derive timestamps strictly from `work/storyboard.json` chapter markers (after audio cleanup!).
