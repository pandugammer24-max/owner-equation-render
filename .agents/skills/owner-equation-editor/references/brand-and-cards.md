# Brand Visual System, Cards, 3D Images & Captions

All concrete colors, dot-grid settings, transition timings, font fallback lists, TTS voice defaults, and audio targets live in [brand.json](../resources/brand.json). Edit `brand.json`—never hardcode colors in scripts.

## Aesthetic Direction: Clean Minimalist Finance

Modern dark SaaS / Ali Abdaal editorial vibe: **crisp subtle dot grid**, generous whitespace, sharp sans-serif hierarchy, clean simple charts, warm gold accents, and smooth `0.25s` dissolve + subtle slide-in motion. Zero neon clutter, zero chaotic viral flashing.

### Palette (`brand.json`)

| Token | Hex | Role |
| --- | --- | --- |
| `bg` | `#0B0D10` | Deep charcoal canvas |
| `surface` | `#141820` | Elevated card/panel fill |
| `border` | `#262C36` | Hairline rules, grid edges |
| `grid_dot` | `#1E2530` | Subtle dot grid matrix (`48px` spacing) |
| `text_primary` | `#F5F3EE` | Crisp off-white headlines & captions |
| `text_secondary` | `#9AA3B2` | Muted slate labels, kickers, sources |
| `accent` | `#D4A853` | Brushed gold highlights, key stats, active caption word |
| `positive` | `#5DA67F` | Muted green for upside / profit bars |
| `negative` | `#D1665A` | Muted red for downside / loss bars |

## Locally Generated Images (`image-generator`)

Generated **locally** during Phase 3 into `episodes/<slug>/inputs/broll/` and verified visually before uploading to GitHub:

- **Style**: **Sleek 3D minimalist conceptual** (`16:9`)
- **Materials & lighting**: Dark matte smoked glass, brushed gold accents (`#D4A853`), deep charcoal studio background (`#0B0D10`), soft directional rim lighting, crisp geometric finance/ownership metaphors (scales, stacked blocks, vault doors, compounding spheres, architectural bridges).
- **Strict negative rule**: **Zero text, no letters, no numbers, no logos, no watermarks** baked into generated images.
- Append `image_style.prompt_suffix` from `brand.json` to every image brief.

## Card Layouts (`render_cards.py`)

All cards render at `1920x1080` PNG over the subtle dot-grid canvas with **`220px` bottom clearance** for burned-in captions:

1. **`title`**: Uppercase gold kicker + bold headline (1–3 lines) + gold hairline rule + optional subtext.
2. **`stat`**: Huge condensed hero metric (`#D4A853`) + concise label + optional delta pill + footnote source.
3. **`chart`**: Clean horizontal comparison bars with semantic colors (`accent`, `neutral`, `positive`, `negative`), crisp labels, zero chartjunk.
4. **`quote`**: Oversized gold opening quote mark + serif headline statement (`<= 22` words) + attribution.
5. **`list`**: Title + 2–4 clean numbered rounded rows inside `surface` panels.

## Transitions & Motion (`assemble_video.py`)

- **Cut style**: `dissolve_slide` (`0.25s` total) — smooth charcoal dip-dissolve (`0.125s` out / `0.125s` in) on every cut + ease-out horizontal slide-in (`28px` -> `0px` over `0.25s`) on cards and generated 3D images.
- **Zero cumulative drift**: Transition happens strictly inside each segment's exact `[start, end]` window so total runtime stays locked to `voiceover_clean.wav` even across 150+ cuts.
- **Still motion**: Subtle `2x`-supersampled Ken Burns (`zoom_in`, `zoom_out`, or `pan_up`) keeps frames alive smoothly.

## Burned-In Captions (ASS Style)

- **Style**: **Clean bottom subtitle + active word gold highlight**.
- **Grouping**: `3–6` words per cue, max `2` lines (`~36` chars/line), split cleanly at pauses/punctuation.
- **Readability**: Off-white (`#F5F3EE`) bold sans-serif (`Liberation Sans` on Ubuntu GitHub runner, `Segoe UI` fallback on Windows), dark outline + subtle shadow, `78px` bottom margin.
- **Highlight**: Currently spoken word lights up in brand gold (`#D4A853`) without shifting line layout.

## Wrong-Aspect Clip Treatment (`blur_pillarbox`)

For `9:16`, `1:1`, or `4:3` clips: scaled cropped heavily blurred darkened background filling `1920x1080` behind the sharp centered clip. Never stretch, squash, or hard-crop faces/text.
