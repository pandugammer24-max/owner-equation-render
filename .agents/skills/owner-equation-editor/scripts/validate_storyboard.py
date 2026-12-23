"""Validate work/storyboard.json against pipeline rules and emit work/storyboard.md."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from _common import (
    ensure_cmd,
    find_broll_file,
    find_music,
    find_sfx,
    format_chapter_time,
    is_aspect_mismatch,
    is_finite_number,
    json_load,
    load_brand,
    probe_media,
    resolve_episode,
)

VALID_TYPES = {"broll", "image", "card"}
VALID_ASPECT_MODES = {"native", "blur_pillarbox"}
VALID_CARD_TEMPLATES = {"title", "stat", "chart", "quote", "list"}
VALID_MOTIONS = {"none", "zoom_in", "zoom_out", "pan_up"}


def render_markdown(
    sb: dict[str, Any],
    ep_dir: Path,
    errors: list[str],
    warnings: list[str],
    clip_notes: dict[str, str],
    music_status: str,
    sfx_status: list[str],
) -> str:
    segs = sb.get("segments", [])
    total_dur = float(sb.get("duration_sec", 0.0))
    broll_sec = sum(float(s["end"]) - float(s["start"]) for s in segs if s.get("type") in ("broll", "image"))
    card_sec = sum(float(s["end"]) - float(s["start"]) for s in segs if s.get("type") == "card")
    avg_cut = (total_dur / len(segs)) if segs else 0.0
    broll_pct = (100.0 * broll_sec / total_dur) if total_dur > 0 else 0.0
    card_pct = (100.0 * card_sec / total_dur) if total_dur > 0 else 0.0

    lines = [
        f"# Storyboard & Cut Sheet — {sb.get('title', sb.get('episode', ep_dir.name))}",
        "",
        "## Summary",
        f"- **Episode**: `{sb.get('episode', ep_dir.name)}`",
        f"- **Total runtime (cleaned VO)**: `{total_dur:.2f}s` (`{format_chapter_time(total_dur)}`)",
        f"- **Segments**: `{len(segs)}` (avg cut `{avg_cut:.2f}s`)",
        f"- **Visual mix**: `{broll_pct:.1f}%` B-roll/Image (`{broll_sec:.1f}s`) | `{card_pct:.1f}%` Cards (`{card_sec:.1f}s`)",
        f"- **Music**: {music_status}",
    ]
    if sfx_status:
        lines.append(f"- **SFX**: {', '.join(sfx_status)}")
    lines.append("")

    if errors:
        lines += ["## Errors (Must Fix Before Approval)"] + [f"- {e}" for e in errors] + [""]
    if warnings:
        lines += ["## Warnings"] + [f"- {w}" for w in warnings] + [""]

    chapters = sb.get("chapters") or []
    if chapters:
        lines.append("## Chapters")
        for ch in chapters:
            lines.append(f"- `{format_chapter_time(float(ch['time_sec']))}` — {ch['title']}")
        lines.append("")

    lines += [
        "## Cut Sheet",
        "| # | ID | Time | Dur | Type | Source / Card | Aspect / Motion | SFX | VO Snippet |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for idx, s in enumerate(segs, start=1):
        st = float(s["start"])
        en = float(s["end"])
        dur = en - st
        stype = s.get("type", "?")
        if stype == "card":
            card = s.get("card") or {}
            head = card.get("headline", "").replace("|", "/").replace("\n", " ")
            src_col = f"`{card.get('template', '?')}`: {head[:42]}"
        else:
            src_col = f"`{s.get('source', 'MISSING')}`"
            note = clip_notes.get(s.get("id", ""), "")
            if note:
                src_col += f" ({note})"
        am = f"{s.get('aspect_mode', 'native')} / {s.get('motion', 'none')}"
        sfx_col = s["sfx"]["cue"] if isinstance(s.get("sfx"), dict) and s["sfx"].get("cue") else "—"
        vo = (s.get("vo_text") or "").replace("|", "/").replace("\n", " ")
        if len(vo) > 55:
            vo = vo[:52] + "..."
        lines.append(
            f"| {idx} | `{s.get('id', '?')}` | `{st:.2f}-{en:.2f}s` | `{dur:.2f}s` | "
            f"`{stype}` | {src_col} | `{am}` | `{sfx_col}` | {vo} |"
        )
    lines.append("")
    lines.append("> **Approval Gate:** Reply `approved` to render MP4 + captions + thumbnail + packaging, or specify edits.")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate work/storyboard.json.")
    parser.add_argument("--episode", required=True, help="Episode path or slug.")
    parser.add_argument("--write-md", action="store_true", help="Write work/storyboard.md cut sheet.")
    args = parser.parse_args()

    ep_dir = resolve_episode(args.episode)
    work_dir = ep_dir / "work"
    sb_path = work_dir / "storyboard.json"
    if not sb_path.is_file():
        raise FileNotFoundError(f"Missing {sb_path}")

    brand = load_brand()
    vid = brand["video"]
    pace_min = float(vid.get("pace_min_sec", 3.0))
    pace_max = float(vid.get("pace_max_sec", 6.0))
    ar_tol = float(vid.get("aspect_tolerance", 0.08))
    has_ffprobe = ensure_cmd("ffprobe") is not None

    sb = json_load(sb_path)
    errors: list[str] = []
    warnings: list[str] = []
    clip_notes: dict[str, str] = {}

    for key in ("episode", "title", "duration_sec", "segments"):
        if key not in sb:
            errors.append(f"Missing top-level field: '{key}'")

    segs = sb.get("segments")
    if not isinstance(segs, list) or not segs:
        errors.append("'segments' must be a non-empty list.")
        segs = []

    total_dur = float(sb["duration_sec"]) if is_finite_number(sb.get("duration_sec")) else 0.0
    if total_dur <= 0:
        errors.append("'duration_sec' must be > 0.")

    clean_vo = work_dir / "voiceover_clean.wav"
    if clean_vo.is_file() and has_ffprobe:
        vo_dur = probe_media(clean_vo)["duration"]
        if abs(total_dur - vo_dur) > 0.25:
            errors.append(f"storyboard duration_sec ({total_dur:.2f}s) != voiceover_clean.wav ({vo_dur:.2f}s).")
    elif not has_ffprobe:
        warnings.append("ffprobe not installed: skipping media duration and aspect-ratio probing.")

    seen_ids: set[str] = set()
    prev_end = 0.0
    sfx_status: list[str] = []

    for idx, s in enumerate(segs):
        sid = s.get("id")
        if not sid or not isinstance(sid, str):
            errors.append(f"Segment #{idx + 1} missing string 'id'.")
            sid = f"seg_{idx + 1}"
        elif sid in seen_ids:
            errors.append(f"Duplicate segment id: '{sid}'.")
        seen_ids.add(sid)

        st = s.get("start")
        en = s.get("end")
        if not (is_finite_number(st) and is_finite_number(en)):
            errors.append(f"[{sid}] 'start' and 'end' must be numbers.")
            continue
        st_f, en_f = float(st), float(en)
        dur = en_f - st_f
        if dur <= 0:
            errors.append(f"[{sid}] end ({en_f}) must be > start ({st_f}).")
            continue

        if idx == 0 and abs(st_f - 0.0) > 0.05:
            errors.append(f"[{sid}] First segment must start at 0.00s (found {st_f:.2f}s).")
        elif idx > 0:
            gap = st_f - prev_end
            if abs(gap) > 0.05:
                errors.append(f"[{sid}] Timeline gap/overlap of {gap:+.2f}s (prev end {prev_end:.2f}s, start {st_f:.2f}s).")
        prev_end = en_f

        pace_override = bool(s.get("pace_override", False))
        if not pace_override:
            if dur < 1.0:
                warnings.append(f"[{sid}] Very short beat ({dur:.2f}s < 1.0s); avoid sub-second flashes.")
            elif dur < pace_min and idx > 0:
                warnings.append(f"[{sid}] Beat shorter than pace target ({dur:.2f}s < {pace_min:.1f}s).")
            elif dur > pace_max:
                warnings.append(f"[{sid}] Beat exceeds pace target ({dur:.2f}s > {pace_max:.1f}s); set pace_override or split.")

        stype = s.get("type")
        if stype not in VALID_TYPES:
            errors.append(f"[{sid}] Invalid type '{stype}' (expected {sorted(VALID_TYPES)}).")
            continue

        am = s.get("aspect_mode", "native")
        if am not in VALID_ASPECT_MODES:
            errors.append(f"[{sid}] Invalid aspect_mode '{am}'.")

        motion = s.get("motion", "none")
        if motion not in VALID_MOTIONS:
            errors.append(f"[{sid}] Invalid motion '{motion}'.")

        if stype in ("broll", "image"):
            src = s.get("source")
            if not src:
                errors.append(f"[{sid}] '{stype}' segment missing 'source'.")
            else:
                src_path = find_broll_file(ep_dir, src)
                if not src_path:
                    errors.append(f"[{sid}] Source media not found: '{src}'.")
                elif has_ffprobe:
                    info = probe_media(src_path)
                    if is_aspect_mismatch(info["width"], info["height"], vid["width"], vid["height"], ar_tol):
                        clip_notes[sid] = f"{info['width']}x{info['height']} -> blur_pillarbox"
                        if am != "blur_pillarbox":
                            errors.append(
                                f"[{sid}] Clip '{src}' is {info['width']}x{info['height']} (non-16:9). "
                                "Set aspect_mode='blur_pillarbox'."
                            )
                    if stype == "broll":
                        src_start = float(s.get("source_start", 0.0))
                        avail = info["duration"] - src_start
                        if avail + 0.05 < dur:
                            errors.append(
                                f"[{sid}] Clip '{src}' too short ({avail:.2f}s usable from {src_start:.2f}s for {dur:.2f}s slot). "
                                "Trim slot and fill remainder with a card (no freeze/slow-mo)."
                            )
        elif stype == "card":
            card = s.get("card")
            if not isinstance(card, dict):
                errors.append(f"[{sid}] 'card' segment missing 'card' object.")
            else:
                tmpl = card.get("template")
                if tmpl not in VALID_CARD_TEMPLATES:
                    errors.append(f"[{sid}] Invalid card template '{tmpl}'.")
                headline = (card.get("headline") or "").strip()
                if not headline:
                    errors.append(f"[{sid}] Card missing non-empty 'headline'.")
                wc = len(headline.split())
                if tmpl in ("title", "stat") and wc > 14:
                    warnings.append(f"[{sid}] Card headline is long ({wc} words); aim for <= 12 words.")
                if tmpl == "quote" and wc > 24:
                    warnings.append(f"[{sid}] Quote card is long ({wc} words); aim for <= 22 words.")
                if tmpl == "list":
                    items = card.get("items") or []
                    if not (1 <= len(items) <= 4):
                        warnings.append(f"[{sid}] List card has {len(items)} items (recommended 2–4).")
                if tmpl == "chart":
                    vals = card.get("chart_values") or []
                    if len(vals) < 2:
                        errors.append(f"[{sid}] Chart card requires at least 2 'chart_values'.")

        sfx = s.get("sfx")
        if isinstance(sfx, dict) and sfx.get("cue"):
            cue = sfx["cue"]
            found = find_sfx(ep_dir, cue)
            if found:
                sfx_status.append(f"{cue}->{found.name}")
            else:
                msg = f"[{sid}] SFX cue '{cue}' not found in inputs/sfx/ or assets/sfx/ (will skip softly)."
                warnings.append(msg)
                sfx_status.append(f"{cue}->MISSING")

    if segs and abs(prev_end - total_dur) > 0.1:
        errors.append(f"Final segment ends at {prev_end:.2f}s, expected {total_dur:.2f}s.")

    # Chapters check (YouTube requires start at 00:00, >=3 chapters, >=10s apart)
    chapters = sb.get("chapters") or []
    if chapters:
        if float(chapters[0].get("time_sec", -1)) > 0.5:
            warnings.append("First YouTube chapter should start at 00:00.")
        if len(chapters) < 3:
            warnings.append(f"Only {len(chapters)} chapter(s); YouTube requires at least 3.")
        for i in range(1, len(chapters)):
            gap = float(chapters[i]["time_sec"]) - float(chapters[i - 1]["time_sec"])
            if gap < 10.0:
                warnings.append(f"Chapter '{chapters[i]['title']}' is only {gap:.1f}s after previous (< 10s YouTube min).")

    music_spec = (sb.get("music") or {}).get("track") if isinstance(sb.get("music"), dict) else None
    music_path = find_music(ep_dir, music_spec)
    if music_path:
        music_status = f"`{music_path.name}` ({music_path})"
    else:
        music_status = "None found (soft-fail: will render voiceover-only and warn in QA)"
        warnings.append("No background music track found in inputs/music/ or assets/music/ (will render VO-only).")

    if args.write_md:
        md_text = render_markdown(sb, ep_dir, errors, warnings, clip_notes, music_status, sfx_status)
        md_path = work_dir / "storyboard.md"
        md_path.write_text(md_text, encoding="utf-8")
        print(f"Wrote cut sheet: {md_path}")

    for w in warnings:
        print(f"[WARN] {w}")
    for e in errors:
        print(f"[ERROR] {e}")

    if errors:
        print(f"\nStoryboard validation FAILED ({len(errors)} error(s), {len(warnings)} warning(s)).")
        return 1
    print(f"\nStoryboard validation PASSED ({len(warnings)} warning(s)).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
